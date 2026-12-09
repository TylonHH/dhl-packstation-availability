"""Check station entities without a running Home Assistant instance."""

import importlib.util
import sys
import types
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from test_api import ROOT


class SensorEntity:
    @property
    def state_class(self):
        return self._attr_state_class

    @property
    def suggested_display_precision(self):
        return self._attr_suggested_display_precision


class CoordinatorEntity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success


sensor_base = types.ModuleType("homeassistant.components.sensor")
sensor_base.SensorEntity = SensorEntity
sensor_base.SensorStateClass = types.SimpleNamespace(MEASUREMENT="measurement")
sensor_base.SensorDeviceClass = types.SimpleNamespace(TIMESTAMP="timestamp")
binary_sensor_base = types.ModuleType("homeassistant.components.binary_sensor")
binary_sensor_base.BinarySensorEntity = object
entity_base = types.ModuleType("homeassistant.helpers.entity")
entity_base.DeviceInfo = dict
coordinator_base = types.ModuleType("homeassistant.helpers.update_coordinator")
coordinator_base.CoordinatorEntity = CoordinatorEntity
spec = importlib.util.spec_from_file_location("packstation_test.sensor", ROOT / "sensor.py")
sensor_module = importlib.util.module_from_spec(spec)
binary_spec = importlib.util.spec_from_file_location("packstation_test.binary_sensor", ROOT / "binary_sensor.py")
binary_sensor_module = importlib.util.module_from_spec(binary_spec)
stubs = (sensor_base, binary_sensor_base, entity_base, coordinator_base)
with patch.dict(sys.modules, {module.__name__: module for module in stubs}):
    spec.loader.exec_module(sensor_module)
    binary_spec.loader.exec_module(binary_sensor_module)


class SensorTest(unittest.TestCase):
    def setUp(self):
        self.coordinator = types.SimpleNamespace(
            data={"name": "Example", "counts": {"s": 0, "m": 2, "l": 3, "xl": 1}},
            last_update_success=True,
        )

    def test_all_five_counts_are_measurements_with_integer_display(self):
        for size, value in (("s", 0), ("m", 2), ("l", 3), ("xl", 1), ("total", 6)):
            with self.subTest(size=size):
                sensor = sensor_module.PackstationSensor(self.coordinator, "1-23611202", size)
                self.assertEqual(sensor.state_class, "measurement")
                self.assertEqual(sensor.suggested_display_precision, 0)
                self.assertIs(type(sensor.native_value), int)
                self.assertEqual(sensor.native_value, value)
                self.assertTrue(sensor.available)
                self.assertEqual(sensor._attr_unique_id, f"1-23611202_{size}")
                self.assertEqual(sensor._attr_device_info["configuration_url"],
                                 "https://www.dhl.de/de/privatkunden/dhl-standorte-finden.html?primaryKeyPF=1-23611202")

    def test_device_name_and_model_follow_the_station_type(self):
        sensor = sensor_module.PackstationSensor(self.coordinator, "1-23611202", "total")
        self.assertEqual(sensor._attr_device_info["name"], "DHL Packstation Example")
        self.assertEqual(sensor._attr_device_info["model"], "Packstation")

        self.coordinator.data.update(location_type="DEIN_FACH", name="DeinFach 101")
        sensor = sensor_module.PackstationSensor(self.coordinator, "13-12345101", "total")
        self.assertEqual(sensor._attr_device_info["name"], "DHL DeinFach 101")
        self.assertEqual(sensor._attr_device_info["model"], "DeinFach")

    def test_each_station_has_its_own_public_link(self):
        for station_id in ("1-23611202", "1-1067103", "1-1067240"):
            with self.subTest(station_id=station_id):
                sensor = sensor_module.PackstationSensor(self.coordinator, station_id, "total")
                url = urlsplit(sensor._attr_device_info["configuration_url"])
                self.assertEqual((url.scheme, url.netloc, url.path),
                                 ("https", "www.dhl.de", "/de/privatkunden/dhl-standorte-finden.html"))
                self.assertEqual(parse_qs(url.query), {"primaryKeyPF": [station_id]})

    def test_missing_counts_and_update_failures_remain_unavailable(self):
        self.coordinator.data["counts"]["s"] = None
        for size in ("s", "total"):
            sensor = sensor_module.PackstationSensor(self.coordinator, "1-23611202", size)
            self.assertIsNone(sensor.native_value)
            self.assertFalse(sensor.available)
        self.coordinator.last_update_success = False
        sensor = sensor_module.PackstationSensor(self.coordinator, "1-23611202", "m")
        self.assertFalse(sensor.available)

    def test_capacity_and_estimated_times_share_station_device(self):
        from datetime import datetime, timezone

        event = datetime(2026, 12, 7, 9, 15, tzinfo=timezone.utc)
        self.coordinator.data.update(capacity=69, estimated_emptying={
            "last": event, "averages": {day: {"time": "10:15" if day == 0 else None,
                                         "samples": 1 if day == 0 else 0} for day in range(7)},
        }, estimated_filling={
            "last": event, "averages": {day: {"time": "10:30" if day == 0 else None,
                                         "samples": 1 if day == 0 else 0} for day in range(7)},
        })
        station_id = "1-23611202"
        capacity = sensor_module.StationInfoSensor(self.coordinator, station_id, "capacity")
        last = sensor_module.StationInfoSensor(self.coordinator, station_id, "last_probable_emptying")
        monday = sensor_module.StationInfoSensor(self.coordinator, station_id, "average_monday", 0)
        tuesday = sensor_module.StationInfoSensor(self.coordinator, station_id, "average_tuesday", 1)
        filling = sensor_module.StationInfoSensor(self.coordinator, station_id, "last_probable_filling")
        filling_monday = sensor_module.StationInfoSensor(self.coordinator, station_id, "filling_average_monday", 0)
        self.assertEqual(capacity.native_value, 69)
        self.assertEqual(last.native_value, event)
        self.assertEqual(last._attr_device_class, "timestamp")
        self.assertEqual(monday.native_value, "10:15")
        self.assertEqual(monday.extra_state_attributes, {"samples": 1, "window_days": 90})
        self.assertIsNone(tuesday.native_value)
        self.assertEqual(filling.native_value, event)
        self.assertEqual(filling._attr_device_class, "timestamp")
        self.assertEqual(filling_monday.native_value, "10:30")
        self.assertEqual(filling_monday.extra_state_attributes, {"samples": 1, "window_days": 90})
        self.assertEqual(capacity._attr_device_info, last._attr_device_info)
        self.assertEqual(last._attr_unique_id, f"{station_id}_last_probable_emptying")


class AccessibilitySensorTest(unittest.IsolatedAsyncioTestCase):
    async def test_setup_shares_device_and_preserves_unknown(self):
        station_id = "13-83022601"
        coordinator = types.SimpleNamespace(data={
            "location_type": "DEIN_FACH",
            "accessibility": {"barrier_free_access": True, "barrier_free_operation": None},
        }, last_update_success=True)
        hass = types.SimpleNamespace(data={binary_sensor_module.DOMAIN: {"entry": coordinator}})
        entry = types.SimpleNamespace(entry_id="entry", data={"station_id": station_id})

        entities = []
        await binary_sensor_module.async_setup_entry(hass, entry, entities.extend)
        access, operation = entities

        self.assertEqual(access._attr_unique_id, f"{station_id}_barrier_free_access")
        self.assertEqual(operation._attr_unique_id, f"{station_id}_barrier_free_operation")
        total = sensor_module.PackstationSensor(coordinator, station_id, "total")
        self.assertEqual(access._attr_device_info, total._attr_device_info)
        self.assertEqual(operation._attr_device_info, total._attr_device_info)
        self.assertIs(access.is_on, True)
        self.assertIsNone(operation.is_on)
        self.assertEqual(access.extra_state_attributes, {"accessibility_description": "confirmed"})
        self.assertEqual(operation.extra_state_attributes, {"accessibility_description": None})
