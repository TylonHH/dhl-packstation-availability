"""Shared device information for DHL station entities."""

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_LOCATION_TYPE, DOMAIN, STATION_NAMES


class StationEntity(CoordinatorEntity):
    """An entity that belongs to a DHL station."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, station_id):
        super().__init__(coordinator)
        location_type = coordinator.data.get("location_type", DEFAULT_LOCATION_TYPE)
        model = STATION_NAMES[location_type]
        name = coordinator.data["name"] if location_type == DEFAULT_LOCATION_TYPE else station_id[-3:]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, station_id)},
            name=f"DHL {model} {name}",
            manufacturer="DHL",
            model=model,
            configuration_url=f"https://www.dhl.de/de/privatkunden/dhl-standorte-finden.html?primaryKeyPF={station_id}",
        )
