"""Check local clearing estimates without Home Assistant dependencies."""

import importlib.util
import unittest
from datetime import datetime, timedelta, timezone

from test_api import ROOT

spec = importlib.util.spec_from_file_location("packstation_test.history", ROOT / "history.py")
history_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(history_module)


def station(at, total, capacity=50):
    counts = {"s": total, "m": 0, "l": 0, "xl": 0} if total is not None else {"s": None, "m": 0, "l": 0, "xl": 0}
    return {"updated": at, "counts": counts, "capacity": capacity}


class HistoryTest(unittest.TestCase):
    def test_detects_large_increase_and_survives_restart_without_duplicate(self):
        history = history_module.EmptyingHistory()
        start = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)  # Monday, 10:00 Berlin
        self.assertTrue(history.observe(station(start, 5)))
        self.assertIsNone(history.summary()["last"])
        event = start + timedelta(minutes=15)
        self.assertTrue(history.observe(station(event, 10)))
        self.assertEqual(history.summary()["last"], event)
        self.assertEqual(history.summary()["averages"][0], {"time": "10:15", "samples": 1})

        restored = history_module.EmptyingHistory(history.as_dict())
        self.assertFalse(restored.observe(station(event, 10)))
        self.assertEqual(restored.summary(), history.summary())
        self.assertTrue(restored.observe(station(event + timedelta(minutes=15), 20)))
        self.assertEqual(restored.summary()["averages"][0]["samples"], 1)

    def test_missing_stale_and_gapped_samples_do_not_create_events(self):
        history = history_module.EmptyingHistory()
        start = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
        history.observe(station(start, 5))
        self.assertFalse(history.observe(station(start, 30)))
        history.observe(station(start + timedelta(minutes=15), None))
        history.observe(station(start + timedelta(minutes=30), 30))
        history.observe(station(start + timedelta(hours=2), 50))
        self.assertIsNone(history.summary()["last"])

    def test_uses_capacity_threshold_and_weekday_average(self):
        history = history_module.EmptyingHistory()
        monday = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
        history.observe(station(monday, 10, capacity=100))
        history.observe(station(monday + timedelta(minutes=15), 19, capacity=100))
        self.assertIsNone(history.summary()["last"])
        history.observe(station(monday + timedelta(minutes=30), 29, capacity=100))
        next_monday = monday + timedelta(days=7, hours=2, minutes=15)
        history.observe(station(next_monday, 1, capacity=100))
        history.observe(station(next_monday + timedelta(minutes=15), 11, capacity=100))
        self.assertEqual(history.summary()["averages"][0], {"time": "11:30", "samples": 2})

    def test_old_events_expire_and_corrupt_saved_data_is_ignored(self):
        history = history_module.EmptyingHistory({"events": 5, "previous_time": "bad", "previous_total": -1})
        self.assertIsNone(history.summary()["last"])
        start = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
        history.observe(station(start, 1))
        history.observe(station(start + timedelta(minutes=15), 10))
        history.observe(station(start + timedelta(days=91), 1))
        self.assertIsNone(history.summary()["last"])

    def test_summer_time_uses_berlin_clock(self):
        history = history_module.EmptyingHistory()
        summer_monday = datetime(2026, 6, 8, 8, 0, tzinfo=timezone.utc)
        history.observe(station(summer_monday, 0))
        history.observe(station(summer_monday + timedelta(minutes=15), 5))
        self.assertEqual(history.summary()["averages"][0]["time"], "10:15")

    def test_filling_is_independent_and_persists_without_duplicate(self):
        history = history_module.EmptyingHistory()
        start = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
        history.observe(station(start, 20))
        filling = start + timedelta(minutes=15)
        history.observe(station(filling, 14))
        self.assertIsNone(history.summary()["last"])
        self.assertEqual(history.filling_summary()["last"], filling)
        self.assertEqual(history.filling_summary()["averages"][0], {"time": "10:15", "samples": 1})

        history.observe(station(filling + timedelta(minutes=15), 20))
        self.assertIsNotNone(history.summary()["last"])
        history.observe(station(filling + timedelta(minutes=30), 10))
        self.assertEqual(history.filling_summary()["averages"][0]["samples"], 1)

        restored = history_module.EmptyingHistory(history.as_dict())
        self.assertFalse(restored.observe(station(filling + timedelta(minutes=30), 10)))
        self.assertEqual(restored.filling_summary(), history.filling_summary())
        self.assertEqual(restored.summary(), history.summary())

    def test_filling_rejects_missing_stale_and_gapped_samples(self):
        history = history_module.EmptyingHistory()
        start = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
        history.observe(station(start, 20))
        self.assertFalse(history.observe(station(start, 0)))
        history.observe(station(start + timedelta(minutes=15), None))
        history.observe(station(start + timedelta(minutes=30), 5))
        history.observe(station(start + timedelta(hours=2), 0))
        self.assertIsNone(history.filling_summary()["last"])

    def test_old_store_data_still_retains_emptying(self):
        event = datetime(2026, 12, 7, 9, 15, tzinfo=timezone.utc)
        history = history_module.EmptyingHistory({"events": [event.isoformat()]})
        self.assertEqual(history.summary()["last"], event)
        self.assertIsNone(history.filling_summary()["last"])


if __name__ == "__main__":
    unittest.main()
