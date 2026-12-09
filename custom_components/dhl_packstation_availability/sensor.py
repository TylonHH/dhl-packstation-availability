"""Free compartment count sensors."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass

from .const import DOMAIN
from .entity import StationEntity

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


async def async_setup_entry(hass, entry, async_add_entities):
    """Create compartment, capacity, and estimated activity sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    station_id = entry.data["station_id"]
    entities = [PackstationSensor(coordinator, station_id, size) for size in ("s", "m", "l", "xl", "total")]
    entities.extend(StationInfoSensor(coordinator, station_id, key)
                    for key in ("capacity", "last_probable_emptying", "last_probable_filling"))
    entities.extend(StationInfoSensor(coordinator, station_id, f"average_{day}", index)
                    for index, day in enumerate(WEEKDAYS))
    entities.extend(StationInfoSensor(coordinator, station_id, f"filling_average_{day}", index)
                    for index, day in enumerate(WEEKDAYS))
    async_add_entities(entities)


class PackstationSensor(StationEntity, SensorEntity):
    """One free compartment count."""

    _attr_icon = "mdi:package-variant"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator, station_id, size):
        super().__init__(coordinator, station_id)
        self._size = size
        self._attr_unique_id = f"{station_id}_{size}"
        self._attr_translation_key = f"free_{size}"

    @property
    def native_value(self):
        """Return a size count, or total only when every size is known."""
        counts = self.coordinator.data["counts"]
        if self._size == "total":
            return sum(counts.values()) if all(value is not None for value in counts.values()) else None
        return counts[self._size]

    @property
    def available(self):
        """Missing counts must not look like zero."""
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self):
        """Expose source time and station address."""
        data = self.coordinator.data
        return {"source_timestamp": data["updated"].isoformat() if data["updated"] else None, "address": data["address"]}


class StationInfoSensor(StationEntity, SensorEntity):
    """DHL capacity or a locally estimated activity time."""

    def __init__(self, coordinator, station_id, key, weekday=None):
        super().__init__(coordinator, station_id)
        self._key = key
        self._weekday = weekday
        self._attr_unique_id = f"{station_id}_{key}"
        self._attr_translation_key = key
        self._attr_icon = "mdi:package-variant-closed" if key == "capacity" else "mdi:clock-outline"
        if key in ("last_probable_emptying", "last_probable_filling"):
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        """Return a DHL value or an estimate, or unknown until observed."""
        data = self.coordinator.data
        if self._key == "capacity":
            return data["capacity"]
        estimate = data["estimated_filling" if "filling" in self._key else "estimated_emptying"]
        if self._weekday is None:
            return estimate["last"]
        return estimate["averages"][self._weekday]["time"]

    @property
    def extra_state_attributes(self):
        """Show how many observations support a weekday estimate."""
        if self._weekday is None:
            return None
        kind = "estimated_filling" if "filling" in self._key else "estimated_emptying"
        return {"samples": self.coordinator.data[kind]["averages"][self._weekday]["samples"],
                "window_days": 90}

