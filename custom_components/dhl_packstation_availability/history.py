"""Local estimates of large changes in free compartments."""

from datetime import datetime, timedelta
from math import ceil
from statistics import mean
from zoneinfo import ZoneInfo

LOCAL_TIME = ZoneInfo("Europe/Berlin")
MAX_GAP = timedelta(minutes=30)
WINDOW = timedelta(days=90)


def _read_time(value):
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value)
    except ValueError:
        return None
    return result if result.tzinfo is not None else None


class EmptyingHistory:
    """Keep a bounded history for one station, independent of HA's recorder."""

    def __init__(self, saved=None):
        saved = saved if isinstance(saved, dict) else {}
        self.previous_time = _read_time(saved.get("previous_time"))
        previous_total = saved.get("previous_total")
        self.previous_total = previous_total if type(previous_total) is int and previous_total >= 0 else None
        values = saved.get("events")
        self.events = [event for value in values if (event := _read_time(value))] if isinstance(values, list) else []
        self.events = sorted(self.events)[-90:]
        values = saved.get("filling_events")
        self.filling_events = [event for value in values if (event := _read_time(value))] if isinstance(values, list) else []
        self.filling_events = sorted(self.filling_events)[-90:]

    def as_dict(self):
        """Serialize the baseline and event times for HA storage."""
        return {
            "previous_time": self.previous_time.isoformat() if self.previous_time else None,
            "previous_total": self.previous_total,
            "events": [event.isoformat() for event in self.events],
            "filling_events": [event.isoformat() for event in self.filling_events],
        }

    def observe(self, station):
        """Record one probable event; return whether persistent state changed."""
        source_time = station["updated"]
        if source_time is None or (self.previous_time and source_time <= self.previous_time):
            return False
        self.events = [event for event in self.events if source_time - WINDOW <= event <= source_time]
        self.filling_events = [event for event in self.filling_events if source_time - WINDOW <= event <= source_time]
        counts = station["counts"].values()
        total = sum(counts) if all(type(value) is int and value >= 0 for value in counts) else None
        changed = self.previous_time != source_time or self.previous_total != total
        if total is not None and self.previous_total is not None and self.previous_time is not None:
            gap = source_time - self.previous_time
            capacity = station.get("capacity") or max(total, self.previous_total)
            threshold = max(5, ceil(capacity * 0.1))
            local_day = source_time.astimezone(LOCAL_TIME).date()
            if timedelta(0) < gap <= MAX_GAP:
                delta = total - self.previous_total
                for events, matches in ((self.events, delta >= threshold),
                                        (self.filling_events, delta <= -threshold)):
                    already_seen = any(event.astimezone(LOCAL_TIME).date() == local_day for event in events)
                    if matches and not already_seen:
                        events.append(source_time)
                        del events[:-90]
                        changed = True
        self.previous_time = source_time
        self.previous_total = total
        return changed

    def summary(self):
        """Return estimated emptying times."""
        return self._summarize(self.events)

    def filling_summary(self):
        """Return estimated filling times."""
        return self._summarize(self.filling_events)

    @staticmethod
    def _summarize(events):
        """Return the latest event and weekday averages as local clock times."""
        averages = {}
        for day in range(7):
            minutes = [event.astimezone(LOCAL_TIME).hour * 60 + event.astimezone(LOCAL_TIME).minute
                       for event in events if event.astimezone(LOCAL_TIME).weekday() == day]
            average = round(mean(minutes)) if minutes else None
            averages[day] = {"time": f"{average // 60:02d}:{average % 60:02d}" if average is not None else None,
                             "samples": len(minutes)}
        return {"last": events[-1] if events else None, "averages": averages}
