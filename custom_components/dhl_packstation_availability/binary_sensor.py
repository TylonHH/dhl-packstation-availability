"""Accessibility sensors for DHL stations."""

from homeassistant.components.binary_sensor import BinarySensorEntity

from .const import ACCESSIBILITY_CODES, DOMAIN
from .entity import StationEntity


async def async_setup_entry(hass, entry, async_add_entities):
    """Create one sensor for access and one for operation."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        StationAccessibilitySensor(coordinator, entry.data["station_id"], attribute)
        for attribute in ACCESSIBILITY_CODES
    )


class StationAccessibilitySensor(StationEntity, BinarySensorEntity):
    """Whether DHL reports barrier-free access or operation."""

    def __init__(self, coordinator, station_id, attribute):
        super().__init__(coordinator, station_id)
        self._attr_unique_id = f"{station_id}_{attribute}"
        self._attr_translation_key = attribute

    @property
    def is_on(self) -> bool | None:
        """Return the reported status, or unknown when there is no confirmation."""
        return self.coordinator.data["accessibility"][self._attr_translation_key]

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Expose the description only for confirmed DHL classifications."""
        return {"accessibility_description": "confirmed"} if self.is_on else {}
