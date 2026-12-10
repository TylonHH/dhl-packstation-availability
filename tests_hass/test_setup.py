"""Exercise setup with Home Assistant 2026.2.3 and its real config entries."""

from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, call

from aiohttp import ClientResponseError
import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.dhl_packstation_availability import config_flow
from custom_components.dhl_packstation_availability.const import BASE_URL, DOMAIN, SCAN_INTERVAL


@pytest.fixture
def dhl_session(monkeypatch):
    """Mock the HTTP session for both config flow and coordinator requests."""
    session = MagicMock()
    monkeypatch.setattr(config_flow, "async_get_clientsession", lambda hass: session)
    monkeypatch.setattr(f"custom_components.{DOMAIN}.async_get_clientsession", lambda hass: session)
    return session


def mock_station(
    session, station_id, location_type, postal_code, station_number, accessibility_codes=None,
    *, include_live_status=True, http_status=200, capacity=None, source_timestamp=None, free_s=0,
):
    payload = {
        "primaryKeyPF": station_id,
        "locationType": location_type,
        "zipCode": postal_code,
        "primaryKeyZipRegion": station_number,
        "liveStatus": {
            "freeCompartmentsS": free_s,
            "freeCompartmentsM": 2,
            "freeCompartmentsL": 3,
            "freeCompartmentsXl": 4,
        },
    }
    if accessibility_codes is not None:
        payload["pfAccessibilitytypes"] = accessibility_codes
    if capacity is not None:
        payload["pfOtherinfos"] = [{"type": "capacity", "content": str(capacity)}]
    if source_timestamp is not None:
        payload["liveStatus"]["sourceTimestamp"] = source_timestamp
    if not include_live_status:
        del payload["liveStatus"]
    response = MagicMock()
    response.status = http_status
    if http_status >= 400:
        response.raise_for_status.side_effect = ClientResponseError(
            request_info=MagicMock(real_url=BASE_URL + station_id),
            history=(),
            status=http_status,
        )
    response.json = AsyncMock(return_value=payload)
    session.get.return_value.__aenter__.return_value = response


def assert_sensors(hass, entry, station_id, *, available=True):
    assert entry.state is ConfigEntryState.LOADED
    registry = er.async_get(hass)
    for size, expected in {"s": "0", "m": "2", "l": "3", "xl": "4", "total": "9"}.items():
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{station_id}_{size}")
        assert entity_id is not None
        state = hass.states.get(entity_id)
        assert state is not None
        assert state.state == (expected if available else "unavailable")


def assert_accessibility(hass, station_id, access, operation):
    registry = er.async_get(hass)
    total_id = registry.async_get_entity_id("sensor", DOMAIN, f"{station_id}_total")
    assert total_id is not None
    device_id = registry.async_get(total_id).device_id
    assert device_id is not None
    for attribute, expected in (("barrier_free_access", access), ("barrier_free_operation", operation)):
        entity_id = registry.async_get_entity_id("binary_sensor", DOMAIN, f"{station_id}_{attribute}")
        assert entity_id is not None
        assert registry.async_get(entity_id).device_id == device_id
        state = hass.states.get(entity_id)
        assert state is not None
        assert state.state == expected
        if expected == "on":
            assert state.attributes["accessibility_description"] == "confirmed"
        elif expected != "unavailable":
            assert "accessibility_description" not in state.attributes


@pytest.mark.parametrize(
    ("location_type", "postal_code", "station_number", "station_id", "title", "codes", "accessibility"),
    [
        ("PACKSTATION", "01067", "003", "1-1067003", "Packstation 003 (01067)",
         ["ACCESS", "OPERATION"], ("on", "on")),
        ("DEIN_FACH", "83022", "601", "13-83022601", "DeinFach 601 (83022)",
         ["ACCESS", "OPERATION_UNKNOWN"], ("on", "unknown")),
        ("PACKSTATION", "45472", "157", "1-45472157", "Packstation 157 (45472)",
         [], ("off", "off")),
    ],
)
async def test_config_flow_sets_up_sensors(
    hass, enable_custom_integrations, dhl_session,
    location_type, postal_code, station_number, station_id, title, codes, accessibility,
):
    mock_station(dhl_session, station_id, location_type, postal_code, station_number, codes)
    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert form["type"] is FlowResultType.FORM
    data = {"location_type": location_type, "postal_code": postal_code, "station_number": station_number}
    result = await hass.config_entries.flow.async_configure(form["flow_id"], data)
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == title
    entry = result["result"]
    assert entry.unique_id == station_id
    assert entry.data == {"station_id": station_id, **data}
    assert_sensors(hass, entry, station_id)
    assert_accessibility(hass, station_id, *accessibility)
    assert dhl_session.get.call_args_list == [call(BASE_URL + station_id, timeout=15)] * 2


async def test_existing_packstation_refreshes_both_platforms(hass, enable_custom_integrations, dhl_session):
    station_id = "1-1067003"
    mock_station(dhl_session, station_id, "PACKSTATION", "01067", "003")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Packstation 003 (01067)",
        data={"station_id": station_id, "postal_code": "01067", "station_number": "003"},
        unique_id=station_id,
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert_sensors(hass, entry, station_id)
    assert_accessibility(hass, station_id, "unknown", "unknown")
    dhl_session.get.assert_called_once_with(BASE_URL + station_id, timeout=15)

    next_poll = SCAN_INTERVAL + timedelta(seconds=1)
    failed_poll = dt_util.utcnow() + next_poll
    mock_station(dhl_session, station_id, "PACKSTATION", "01067", "003", http_status=503)
    async_fire_time_changed(hass, failed_poll)
    await hass.async_block_till_done()
    assert_accessibility(hass, station_id, "unavailable", "unavailable")
    assert_sensors(hass, entry, station_id, available=False)

    refresh_at = failed_poll + next_poll
    mock_station(
        dhl_session, station_id, "PACKSTATION", "01067", "003", ["ACCESS"], include_live_status=False,
    )
    async_fire_time_changed(hass, refresh_at)
    await hass.async_block_till_done()
    assert_accessibility(hass, station_id, "on", "off")
    assert_sensors(hass, entry, station_id, available=False)

    mock_station(dhl_session, station_id, "PACKSTATION", "01067", "003")
    async_fire_time_changed(hass, refresh_at + next_poll)
    await hass.async_block_till_done()
    assert_sensors(hass, entry, station_id)
    assert_accessibility(hass, station_id, "unknown", "unknown")
    assert dhl_session.get.call_args_list == [call(BASE_URL + station_id, timeout=15)] * 4

    translations = await async_get_translations(hass, "de", "entity", [DOMAIN])
    access = f"component.{DOMAIN}.entity.binary_sensor.barrier_free_access"
    assert translations[f"{access}.state.on"] == "Ja"
    assert translations[f"{access}.state_attributes.accessibility_description.state.confirmed"] == (
        "Stufenloser Zugang mit breitem Weg"
    )


async def test_capacity_and_probable_activity_survive_reload(hass, enable_custom_integrations, dhl_session):
    station_id = "1-23611202"
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Packstation 202 (23611)",
        data={"station_id": station_id, "postal_code": "23611", "station_number": "202"},
        unique_id=station_id,
    )
    entry.add_to_hass(hass)
    mock_station(dhl_session, station_id, "PACKSTATION", "23611", "202",
                 capacity=69, source_timestamp="2026-12-07T10:00:00+0100")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    capacity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{station_id}_capacity")
    last_id = registry.async_get_entity_id("sensor", DOMAIN, f"{station_id}_last_probable_emptying")
    monday_id = registry.async_get_entity_id("sensor", DOMAIN, f"{station_id}_average_monday")
    filling_id = registry.async_get_entity_id("sensor", DOMAIN, f"{station_id}_last_probable_filling")
    filling_monday_id = registry.async_get_entity_id("sensor", DOMAIN, f"{station_id}_filling_average_monday")
    assert hass.states.get(capacity_id).state == "69"
    assert hass.states.get(last_id).state == "unknown"
    assert hass.states.get(monday_id).state == "unknown"
    assert hass.states.get(filling_id).state == "unknown"
    assert hass.states.get(filling_monday_id).state == "unknown"

    mock_station(dhl_session, station_id, "PACKSTATION", "23611", "202",
                 capacity=69, source_timestamp="2026-12-07T10:15:00+0100", free_s=8)
    first_poll = dt_util.utcnow() + SCAN_INTERVAL + timedelta(seconds=1)
    async_fire_time_changed(hass, first_poll)
    await hass.async_block_till_done()
    assert hass.states.get(monday_id).state == "10:15"
    assert hass.states.get(monday_id).attributes["samples"] == 1
    assert hass.states.get(last_id).state.startswith("2026-12-07T09:15:00")

    mock_station(dhl_session, station_id, "PACKSTATION", "23611", "202",
                 capacity=69, source_timestamp="2026-12-07T10:30:00+0100", free_s=0)
    async_fire_time_changed(hass, first_poll + SCAN_INTERVAL + timedelta(seconds=1))
    await hass.async_block_till_done()
    assert hass.states.get(filling_monday_id).state == "10:30"
    assert hass.states.get(filling_monday_id).attributes["samples"] == 1
    assert hass.states.get(filling_id).state.startswith("2026-12-07T09:30:00")

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(monday_id).state == "10:15"
    assert hass.states.get(monday_id).attributes["samples"] == 1
    assert hass.states.get(filling_monday_id).state == "10:30"
    assert hass.states.get(filling_monday_id).attributes["samples"] == 1
