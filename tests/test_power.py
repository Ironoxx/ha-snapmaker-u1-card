"""Power switch, energy and cost per print, history, notifications,
auto-on/-off and the timelapse proxy."""

import asyncio
import time
from pathlib import Path
from urllib.parse import quote
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import HomeAssistant, ServiceCall  # noqa: E402
from homeassistant.data_entry_flow import FlowResultType  # noqa: E402
from homeassistant.exceptions import HomeAssistantError  # noqa: E402
from homeassistant.setup import async_setup_component  # noqa: E402
from pytest_homeassistant_custom_component.common import (  # noqa: E402
    MockConfigEntry,
    async_capture_events,
    async_mock_service,
)

from custom_components.snapmaker_u1_card.video import dl_token  # noqa: E402
from tests.test_init import API, DOMAIN, PTC, mock_client  # noqa: E402,F401

COORD = "custom_components.snapmaker_u1_card.coordinator.power"
SWITCH = "input_boolean.drucker_steckdose"
ENERGY = "sensor.drucker_energie"
POWER = "sensor.drucker_leistung"
PRICE = "sensor.strompreis"
OWN_SWITCH = "switch.snapmaker_u1_card_power"


@pytest.fixture(autouse=True)
def auto_enable(enable_custom_integrations, hass, tmp_path):
    hass.config.components.add("frontend")
    hass.config.config_dir = str(tmp_path)
    yield


@pytest.fixture
def notifications(hass):
    calls: list[ServiceCall] = []

    async def handler(call: ServiceCall) -> None:
        calls.append(call)

    hass.services.async_register("notify", "mobile_app_handy", handler)
    return calls


@pytest.fixture
def fast_power():
    with patch(f"{COORD}.POLL_S", 0), patch(f"{COORD}.BOOT_POLL_S", 0), \
         patch(f"{COORD}.SHUTDOWN_SETTLE_S", 0):
        yield


async def _setup(hass: HomeAssistant, switch_on: bool = True, **options) -> MockConfigEntry:
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(
        hass, "input_boolean", {"input_boolean": {"drucker_steckdose": {"initial": switch_on}}}
    )
    hass.states.async_set(ENERGY, "10.0", {"unit_of_measurement": "kWh", "device_class": "energy"})
    hass.states.async_set(POWER, "85", {"unit_of_measurement": "W", "device_class": "power"})
    hass.states.async_set(PRICE, "30", {"unit_of_measurement": "ct/kWh"})
    opts = {
        "power_switch": SWITCH, "power_sensor": POWER, "energy_sensor": ENERGY,
        "energy_price": PRICE, "shutdown_host": True, "auto_on": False, "auto_off": False,
        "auto_off_temp": 50, "auto_off_delay": 0, "files_limit": 24,
        "filament_prices": {"PLA": 20.0, "PETG": 25.0},
        "notify_targets": [], "notify_events": ["complete", "error", "paused"], **options,
    }
    entry = MockConfigEntry(domain=DOMAIN, data={"host": "192.0.2.10", "port": 80},
                            options=opts, unique_id="192.0.2.10")
    entry.add_to_hass(hass)
    with patch("custom_components.snapmaker_u1_card.add_extra_js_url"):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _status(mock_client, state="standby", filename="", temps=20.0, **stats):
    st = mock_client["query"].return_value
    st["print_stats"] = {"state": state, "filename": filename, **stats}
    for name in ("extruder", "extruder1", "extruder2", "extruder3"):
        st[name]["temperature"] = temps
    st["heater_bed"] = {"temperature": temps}
    return st


async def _refresh(hass, entry):
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


# ── Options ─────────────────────────────────────────────────────────────────
async def test_options_flow_sections(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    schema = result["data_schema"].schema
    assert {str(k) for k in schema} == {"power", "notify", "notify_2", "filament", "spoolman", "files", "timelapse", "maintenance"}

    base = {
        "power": {"shutdown_host": True, "auto_on": True, "auto_off": False,
                  "auto_off_temp": 50, "auto_off_delay": 5},
        "notify": {"notify_events": ["complete"]}, "notify_2": {"notify_events_2": ["error"]},
        "filament": {},
        "files": {"files_limit": 10},
        "spoolman": {"spoolman_deduct": True, "spoolman_low": 100}, "timelapse": {"timelapse_archive": False, "timelapse_keep": 5}, "maintenance": {"maint_plate": 30, "maint_nozzle": 100, "maint_rails": 300, "maint_belts": 500, "maint_filter": 0},
    }
    # auto-on without a switch is refused
    result = await hass.config_entries.options.async_configure(result["flow_id"], base)
    assert result["errors"] == {"base": "auto_needs_switch"}
    # unknown notification service
    base["power"]["power_switch"] = SWITCH
    base["notify"]["notify_targets"] = ["notify.gibt_es_nicht"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], base)
    assert result["errors"] == {"base": "unknown_notify"}

    base["notify"]["notify_targets"] = ["notify.mobile_app_handy"]
    base["power"]["energy_price"] = PRICE
    base["filament"] = {"price_pla": 19.99, "price_other": 30}
    result = await hass.config_entries.options.async_configure(result["flow_id"], base)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    opts = entry.options
    assert opts["files_limit"] == 10 and isinstance(opts["auto_off_temp"], int)
    assert opts["filament_prices"] == {"PLA": 19.99, "OTHER": 30.0}
    assert opts["notify_targets"] == ["notify.mobile_app_handy"]
    assert opts["energy_price"] == PRICE
    assert "energy_sensor" not in opts  # removed

    # reopening shows the stored values in the right section
    from custom_components.snapmaker_u1_card.config_flow import nest_options

    nested = nest_options(opts)
    assert nested["filament"] == {"price_pla": 19.99, "price_other": 30.0}
    assert nested["power"]["power_switch"] == SWITCH


# ── On/off ──────────────────────────────────────────────────────────────────
async def test_setup_while_printer_off(hass: HomeAssistant, mock_client) -> None:
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    mock_client["query"].side_effect = MoonrakerConnectionError("aus")
    entry = await _setup(hass, switch_on=False)
    assert entry.state.name == "LOADED"
    sw = hass.states.get(OWN_SWITCH)
    assert sw.state == "off"
    assert sw.attributes["power_sensor"] == POWER
    assert hass.states.get("sensor.snapmaker_u1_card_filaments").state == "unavailable"
    # With the switch off the printer is not even asked
    calls = mock_client["query"].await_count
    await _refresh(hass, entry)
    assert mock_client["query"].await_count == calls

    mock_client["query"].side_effect = None
    await hass.services.async_call("switch", "turn_on", {"entity_id": OWN_SWITCH}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH).state == "on"
    await _refresh(hass, entry)
    assert hass.states.get("sensor.snapmaker_u1_card_filaments").state == "2"


async def test_files_survive_restart_while_off(hass: HomeAssistant, mock_client) -> None:
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    entry = await _setup(hass)
    assert hass.states.get("sensor.snapmaker_u1_card_print_files").state == "2"
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    # Printer off, HA restarts: the last file list stays available for the card
    mock_client["query"].side_effect = MoonrakerConnectionError("aus")
    await hass.services.async_call("input_boolean", "turn_off", {"entity_id": SWITCH}, blocking=True)
    with patch("custom_components.snapmaker_u1_card.add_extra_js_url"):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    files = hass.states.get("sensor.snapmaker_u1_card_print_files")
    assert files.state == "2" and files.attributes["files"][0]["path"] == "sub/new.gcode"


async def test_power_off_blocked_while_printing(hass: HomeAssistant, mock_client) -> None:
    entry = await _setup(hass)
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    with pytest.raises(HomeAssistantError, match="is printing"):
        await hass.services.async_call("switch", "turn_off", {"entity_id": OWN_SWITCH}, blocking=True)
    with pytest.raises(HomeAssistantError, match="is printing"):
        await hass.services.async_call(DOMAIN, "power_off", {}, blocking=True)
    assert hass.states.get(SWITCH).state == "on"


async def test_power_off_waits_until_printer_is_gone(hass: HomeAssistant, mock_client, fast_power) -> None:
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    await _setup(hass)
    seen: list[str] = []
    # The printer answers twice more, then the network is gone.
    mock_client["ready"].side_effect = [True, True, MoonrakerConnectionError("weg")]

    async def turn_off_check(*a, **k):
        seen.append(a[0])

    with patch(f"{API}.rpc", AsyncMock(side_effect=turn_off_check)) as rpc:
        await hass.services.async_call(DOMAIN, "power_off", {}, blocking=True)
        await hass.async_block_till_done()
    assert seen == ["machine.shutdown"]
    rpc.assert_awaited_once()
    assert mock_client["ready"].await_count == 3
    assert hass.states.get(SWITCH).state == "off"
    assert hass.states.get(OWN_SWITCH).attributes["shutting_down"] is False
    assert hass.states.get(OWN_SWITCH).attributes["last_shutdown"] == "clean"


async def test_power_off_when_shutdown_refused(hass: HomeAssistant, mock_client) -> None:
    from custom_components.snapmaker_u1_card.api import MoonrakerError

    await _setup(hass)
    # Refused shutdown: switch off right away without waiting (otherwise a timeout here).
    with patch(f"{API}.rpc", AsyncMock(side_effect=MoonrakerError("sudo: a password is required"))), \
         patch(f"{COORD}.SHUTDOWN_SETTLE_S", 0.01):
        await hass.services.async_call("switch", "turn_off", {"entity_id": OWN_SWITCH}, blocking=True)
        await asyncio.wait_for(hass.async_block_till_done(), 5)
    assert hass.states.get(SWITCH).state == "off"
    assert hass.states.get(OWN_SWITCH).attributes["last_shutdown"].startswith("refused: sudo")
    # 2.5.1: warned once per run, the next refusal only at debug level
    coord = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    assert coord._shutdown_warned
    with patch(f"{API}.rpc", AsyncMock(side_effect=MoonrakerError("sudo: a password is required"))), \
         patch(f"{COORD}.SHUTDOWN_SETTLE_S", 0.01), \
         patch("custom_components.snapmaker_u1_card.coordinator.power._LOGGER") as log:
        await coord._shutdown_host()
    log.warning.assert_not_called()
    log.debug.assert_called_once()
    # Without asking the printer (option off): no shutdown



async def test_auto_on_when_starting_print(hass: HomeAssistant, mock_client, fast_power) -> None:
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    entry = await _setup(hass, switch_on=False, auto_on=True)
    # Without auto-on: a clear refusal
    hass.config_entries.async_update_entry(entry, options={**entry.options, "auto_on": False})
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="switched off"):
        await hass.services.async_call(DOMAIN, "start_print", {"filename": "sub/new.gcode", "mapping": {"0": 0}}, blocking=True)
    mock_client["start_print"].assert_not_awaited()

    hass.config_entries.async_update_entry(entry, options={**entry.options, "auto_on": True})
    await hass.async_block_till_done()
    # Booting: twice unreachable, once Klipper not ready yet, then ready
    mock_client["ready"].side_effect = [MoonrakerConnectionError("boot"), MoonrakerConnectionError("boot"), False, True]
    await hass.services.async_call(DOMAIN, "start_print", {"filename": "sub/new.gcode", "mapping": {"0": 0}}, blocking=True)
    assert hass.states.get(SWITCH).state == "on"
    assert mock_client["ready"].await_count == 4
    mock_client["start_print"].assert_awaited_once()


async def test_auto_on_times_out(hass: HomeAssistant, mock_client, fast_power) -> None:
    await _setup(hass, switch_on=False, auto_on=True)
    mock_client["ready"].return_value = False
    with patch(f"{COORD}.POWER_ON_TIMEOUT_S", 0.05), \
         pytest.raises(HomeAssistantError, match="not ready"):
        await hass.services.async_call(DOMAIN, "start_print", {"filename": "sub/new.gcode"}, blocking=True)
    mock_client["start_print"].assert_not_awaited()


# ── Print: energy, cost, history, notification, auto-off ───────────────────
async def test_full_print_cycle(hass: HomeAssistant, mock_client, notifications, fast_power) -> None:
    entry = await _setup(
        hass, auto_off=True, auto_off_delay=0, auto_off_temp=50,
        notify_targets=["notify.mobile_app_handy"], camera="camera.drucker",
    )
    hass.config.language = "de"  # check the notification texts in German
    events = async_capture_events(hass, f"{DOMAIN}_print_finished")
    _status(mock_client, "printing", "sub/new.gcode", temps=220.0, print_duration=10.0, filament_used=0.0)
    await _refresh(hass, entry)
    # running print: 0.75 kWh at 30 ct, then 0.25 kWh at 10 ct
    hass.states.async_set(ENERGY, "10.75", {"unit_of_measurement": "kWh"})
    await _refresh(hass, entry)
    hass.states.async_set(PRICE, "10", {"unit_of_measurement": "ct/kWh"})
    hass.states.async_set(ENERGY, "11.0", {"unit_of_measurement": "kWh"})
    mock_client["query"].return_value["extruder"]["switch_count"] += 30
    _status(mock_client, "printing", "sub/new.gcode", temps=220.0, print_duration=3540.0, filament_used=900.0)
    await _refresh(hass, entry)
    en = hass.states.get("sensor.snapmaker_u1_card_energy_print")
    assert float(en.state) == pytest.approx(1.0) and en.attributes["in_progress"] is True
    assert float(hass.states.get("sensor.snapmaker_u1_card_cost_print").state) == pytest.approx(0.25)

    # a pause (filament runout) is reported
    _status(mock_client, "paused", "sub/new.gcode", temps=220.0)
    await _refresh(hass, entry)
    assert len(notifications) == 1 and "pausiert" in notifications[0].data["title"]
    assert notifications[0].data["data"]["image"] == "/api/camera_proxy/camera.drucker"

    # finished but still hot: event, history, notification; no switch-off yet
    _status(mock_client, "complete", "sub/new.gcode", temps=180.0)
    await _refresh(hass, entry)
    assert len(events) == 1
    ev = events[0].data
    assert ev["result"] == "complete" and ev["tool_changes"] == 30
    assert ev["energy_kwh"] == pytest.approx(1.0) and ev["energy_cost"] == pytest.approx(0.25)
    # META: PETG 4 g x 25 €/kg + PLA 6 g x 20 €/kg = 0.22 €
    assert ev["filament_g"] == 10.0 and ev["filament_cost"] == pytest.approx(0.22)
    assert ev["total_cost"] == pytest.approx(0.47) and ev["duration_s"] == 3540.0

    hist = hass.states.get("sensor.snapmaker_u1_card_print_history")
    assert hist.state == "1"
    rec = hist.attributes["prints"][0]
    assert rec["name"] == "new" and rec["thumb"].startswith("/snapmaker_u1_card/thumbs/")
    assert rec["materials"] == ["PETG", "PLA"] and rec["started"].endswith("+00:00")

    assert len(notifications) == 2
    msg = notifications[1].data
    # 2.7 (#41): name in the title, figures in the text (two lines with an image on Android)
    assert msg["title"] == "Druck fertig: new"
    assert msg["message"] == "59 min · 10 g · 1,00 kWh · 0,47 € · 30 Kopfwechsel"
    assert msg["data"]["notification_icon"] == "mdi:printer-3d-nozzle"
    assert hass.states.get(OWN_SWITCH).attributes["auto_off_pending"] is True
    assert hass.states.get(SWITCH).state == "on"

    # cooled down: auto-off (the printer stops answering after the shutdown)
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    mock_client["ready"].side_effect = MoonrakerConnectionError("weg")
    _status(mock_client, "complete", "sub/new.gcode", temps=35.0)
    with patch(f"{API}.rpc", AsyncMock()):
        await _refresh(hass, entry)
        await hass.async_block_till_done()
    assert hass.states.get(SWITCH).state == "off"
    # values of the last print stay visible
    cost = hass.states.get("sensor.snapmaker_u1_card_cost_print")
    assert float(cost.state) == pytest.approx(0.47) and cost.attributes["result"] == "complete"
    assert hass.states.get("sensor.snapmaker_u1_card_print_history").state == "1"



async def test_auto_off_cooling_stalled(hass: HomeAssistant, mock_client) -> None:
    """2.6: limit at least 35 °C; nozzles stuck at 36 °C for 30 min count as cooled down."""
    entry = await _setup(hass, auto_off=True, auto_off_delay=0, auto_off_temp=30)
    coord = entry.runtime_data
    _status(mock_client, "printing", "a.gcode", temps=220.0)
    await _refresh(hass, entry)
    _status(mock_client, "complete", "a.gcode", temps=36.0)
    with patch.object(type(coord), "async_power_off", AsyncMock()) as off:
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        assert coord.auto_off_armed is not None and coord._auto_off_logged
        off.assert_not_called()
        coord._cool = (36.0, time.time() - 29 * 60)  # 29 min without dropping: keep waiting
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        off.assert_not_called()
        coord._cool = (36.0, time.time() - 31 * 60)
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        off.assert_awaited_with(reason="auto")
    assert coord.auto_off_armed is None and coord._cool is None


async def test_notify_events_filter(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["error"])
    hass.config.language = "de"
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "complete", "a.gcode")
    await _refresh(hass, entry)
    assert notifications == []
    _status(mock_client, "printing", "b.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "error", "b.gcode")
    await _refresh(hass, entry)
    assert len(notifications) == 1 and notifications[0].data["title"] == "Druckfehler: b"
    assert notifications[0].data["data"]["priority"] == "high"


async def test_auto_off_disarmed_by_new_print(hass: HomeAssistant, mock_client) -> None:
    entry = await _setup(hass, auto_off=True, auto_off_delay=0)
    _status(mock_client, "printing", "a.gcode", temps=200.0)
    await _refresh(hass, entry)
    _status(mock_client, "complete", "a.gcode", temps=200.0)
    await _refresh(hass, entry)
    assert entry.runtime_data.auto_off_armed is not None
    _status(mock_client, "printing", "b.gcode", temps=200.0)
    await _refresh(hass, entry)
    assert entry.runtime_data.auto_off_armed is None


async def test_no_auto_off_after_error(hass: HomeAssistant, mock_client) -> None:
    entry = await _setup(hass, auto_off=True, auto_off_delay=0)
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "error", "a.gcode", temps=20.0)
    await _refresh(hass, entry)
    assert entry.runtime_data.auto_off_armed is None
    assert hass.states.get(SWITCH).state == "on"


# ── Timelapses ──────────────────────────────────────────────────────────────
async def test_timelapses_and_proxy(hass: HomeAssistant, hass_client, mock_client) -> None:
    entry = await _setup(hass)
    tl = hass.states.get("sensor.snapmaker_u1_card_timelapses")
    assert tl.state == "1"
    video = tl.attributes["videos"][0]
    assert video["root"] == "camera" and video["name"] == "Nuss 2 PLA 1h17m"
    assert video["poster"].endswith("_cover.jpg")
    base = tl.attributes["url"]
    assert base == f"/api/{DOMAIN}/video/{entry.entry_id}"

    class Upstream:
        status = 206
        headers = {"Content-Type": "video/mp4", "Content-Range": "bytes 0-3/17019965",
                   "Content-Length": "4", "Accept-Ranges": "bytes"}

        def __init__(self):
            self.released = False

            async def chunks(size):
                yield b"\x00\x00\x00\x18"
            self.content = type("C", (), {"iter_chunked": staticmethod(chunks)})()

        def release(self):
            self.released = True

    up = Upstream()
    client = await hass_client()
    with patch(f"{API}.open_file", AsyncMock(return_value=up)) as op:
        resp = await client.get(f"{base}/camera/{video['path']}", headers={"Range": "bytes=0-3"})
        assert resp.status == 206
        assert resp.headers["Content-Range"] == "bytes 0-3/17019965"
        assert await resp.read() == b"\x00\x00\x00\x18"
        assert op.await_args.args == ("camera", video["path"], {"Range": "bytes=0-3"})
        assert up.released
        # only files from the list: everything else 404, without asking the printer
        op.reset_mock()
        for path in ("config/printer.cfg", "camera/../config/printer.cfg", "logs/klippy.log"):
            resp = await client.get(f"{base}/{path}")
            assert resp.status == 404, path
        op.assert_not_awaited()
        # 2.7: download with an ASCII id and Content-Disposition (Android download manager)
        assert video["dl"] and video["dl"].isalnum()
        up = Upstream()
        op.return_value = up
        resp = await client.get(f"/api/{DOMAIN}/download/{entry.entry_id}/tl/{video['dl']}")
        assert resp.status == 200
        name = video["path"].rsplit("/", 1)[-1]
        assert resp.headers["Content-Disposition"].startswith('attachment; filename="')
        assert quote(name) in resp.headers["Content-Disposition"]
        assert await resp.read() == b"\x00\x00\x00\x18"
        assert op.await_args.args == ("camera", video["path"], {})
        assert up.released
        for bad in ("tl/0000000000000000", "xx/" + video["dl"], "ar/" + video["dl"]):
            resp = await client.get(f"/api/{DOMAIN}/download/{entry.entry_id}/{bad}")
            assert resp.status == 404, bad
    # backed-up video from the media folder (printer not needed)
    coord = entry.runtime_data
    folder = Path(hass.config.path("media")) / "u1-test"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "Nuss 2 – ä.mp4").write_bytes(b"MP4DATA")
    coord.archive = type("A", (), {"folder": folder})()
    coord._archive_list = [{"file": "Nuss 2 – ä.mp4"}]
    resp = await client.get(f"/api/{DOMAIN}/download/{entry.entry_id}/ar/{dl_token('Nuss 2 – ä.mp4')}")
    assert resp.status == 200
    assert await resp.read() == b"MP4DATA"
    cd = resp.headers["Content-Disposition"]
    assert cd.isascii() and "filename*=UTF-8''Nuss%202%20%E2%80%93%20%C3%A4.mp4" in cd
    # printer off: a timelapse that is backed up comes from the media folder
    (folder / video["path"]).write_bytes(b"BACKUP")
    coord._archive_list.append({"file": video["path"]})
    with patch("custom_components.snapmaker_u1_card.video.reachable", return_value=False):
        resp = await client.get(f"/api/{DOMAIN}/download/{entry.entry_id}/tl/{video['dl']}")
        assert resp.status == 200 and await resp.read() == b"BACKUP"
        coord._archive_list.pop()
        resp = await client.get(f"/api/{DOMAIN}/download/{entry.entry_id}/tl/{video['dl']}")
        assert resp.status == 503
    coord.archive = None
    # preview images are stored locally and served statically (not via the proxy)
    assert video["poster_url"].startswith(f"/{DOMAIN}/thumbs/{entry.entry_id}/tl/")
    assert video["thumb_url"].startswith(f"/{DOMAIN}/thumbs/{entry.entry_id}/tl/")
    mock_client["download"].assert_any_await(video["poster"], root="camera")
    resp = await client.get(video["poster_url"])
    assert resp.status == 200
    assert tl.attributes["playable"] is True

    # printer off: the proxy answers immediately without asking the printer
    await hass.services.async_call("input_boolean", "turn_off", {"entity_id": SWITCH}, blocking=True)
    await _refresh(hass, entry)
    assert hass.states.get("sensor.snapmaker_u1_card_timelapses").attributes["playable"] is False
    with patch(f"{API}.open_file", AsyncMock(return_value=up)) as op:
        resp = await client.get(f"{base}/camera/{video['path']}")
        assert resp.status == 503
        op.assert_not_awaited()
    # images stay available while switched off
    resp = await client.get(video["poster_url"])
    assert resp.status == 200

    # no access without authentication
    from aiohttp import ClientSession

    async with ClientSession() as raw:
        resp = await raw.get(str(client.make_url(f"{base}/camera/{video['path']}")))
        assert resp.status == 401


# ── Safeguards from the review ─────────────────────────────────────────────
async def test_power_off_refused_when_printer_drops_out_mid_print(hass: HomeAssistant, mock_client) -> None:
    """A WiFi dropout in the middle of a print must not allow switching off."""
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError

    entry = await _setup(hass)
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    mock_client["query"].side_effect = MoonrakerConnectionError("timeout")
    await _refresh(hass, entry)
    assert entry.runtime_data.data.online is False
    with pytest.raises(HomeAssistantError, match="is printing"):
        await hass.services.async_call("switch", "turn_off", {"entity_id": OWN_SWITCH}, blocking=True)
    with pytest.raises(HomeAssistantError, match="is printing"):
        await hass.services.async_call(DOMAIN, "power_off", {}, blocking=True)
    assert hass.states.get(SWITCH).state == "on"
    # crashed printer: forcing deliberately works
    await hass.services.async_call(DOMAIN, "power_off", {"force": True}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH).state == "off"


async def test_power_off_aborts_if_print_starts_during_shutdown(hass: HomeAssistant, mock_client, fast_power) -> None:
    """Shutdown refused; while waiting somebody starts a print on the display."""
    from custom_components.snapmaker_u1_card.api import MoonrakerError

    entry = await _setup(hass)

    async def refused(*a, **k):
        _status(mock_client, "printing", "display.gcode")
        raise MoonrakerError("sudo: a password is required")

    with patch(f"{API}.rpc", AsyncMock(side_effect=refused)):
        await hass.services.async_call(DOMAIN, "power_off", {}, blocking=True)
        await hass.async_block_till_done()
    assert hass.states.get(SWITCH).state == "on"
    assert entry.runtime_data.last_shutdown == "aborted: print started"


async def test_power_off_aborts_while_heating(hass: HomeAssistant, mock_client, fast_power) -> None:
    await _setup(hass)
    st = _status(mock_client, "standby")
    st["heater_bed"]["target"] = 60.0
    with patch(f"{API}.rpc", AsyncMock(return_value="ok")) as rpc:
        await hass.services.async_call(DOMAIN, "power_off", {}, blocking=True)
        await hass.async_block_till_done()
    rpc.assert_not_awaited()  # no shutdown
    assert hass.states.get(SWITCH).state == "on"


async def test_start_print_refused_while_shutting_down(hass: HomeAssistant, mock_client) -> None:
    entry = await _setup(hass)
    entry.runtime_data.shutting_down = True
    with pytest.raises(HomeAssistantError, match="shutting down"):
        await hass.services.async_call(DOMAIN, "start_print", {"filename": "sub/new.gcode", "mapping": {"0": 0}}, blocking=True)
    mock_client["start_print"].assert_not_awaited()


async def test_power_off_refused_while_powering_on(hass: HomeAssistant, mock_client) -> None:
    entry = await _setup(hass)
    entry.runtime_data.powering_on = True
    with pytest.raises(HomeAssistantError, match="booting"):
        await hass.services.async_call(DOMAIN, "power_off", {"force": True}, blocking=True)


async def test_no_auto_off_while_heaters_have_targets(hass: HomeAssistant, mock_client) -> None:
    """Print started on the display: print_stats still reports 'complete', but it is heating."""
    entry = await _setup(hass, auto_off=True, auto_off_delay=0)
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    st = _status(mock_client, "complete", "a.gcode", temps=20.0)
    st["extruder1"]["target"] = 220.0
    await _refresh(hass, entry)
    assert entry.runtime_data.auto_off_armed is not None
    assert hass.states.get(SWITCH).state == "on"
    st["extruder1"]["target"] = 0.0
    await _refresh(hass, entry)
    await hass.async_block_till_done()
    assert entry.runtime_data.auto_off_armed is None


async def test_no_auto_or_idle_off_during_calibration(hass: HomeAssistant, mock_client) -> None:
    """Calibration after a print (print_stats standby, phases without heater targets):
    Klipper's idle_timeout says "Printing" -> no switch-off, the auto-off delay starts
    again afterwards, the idle clock too (reddit report, stock firmware)."""
    import time as _time
    entry = await _setup(hass, auto_off=True, auto_off_delay=15, idle_off_hours=1)
    coord = entry.runtime_data
    data = coord.data
    busy = {**data.machine, "idle_timeout_state": "Printing"}
    idle = {**data.machine, "idle_timeout_state": "Ready"}
    off = AsyncMock()
    with patch.object(type(coord), "async_power_off", off):
        # auto-off armed long ago, calibration running with all targets 0 and cold nozzles
        coord.auto_off_armed = _time.time() - 3600
        data.machine, data.targets, data.temperatures = busy, [0.0] * 5, [25.0] * 5
        coord._check_auto_off(data)
        assert coord.auto_off_armed > _time.time() - 5, "delay restarts"
        coord._check_auto_off(data)
        data.machine = idle
        coord._check_auto_off(data)  # delay of 15 min not over yet
        await hass.async_block_till_done()
        off.assert_not_called()
        # idle-off: the clock restarts while Klipper is busy
        coord._idle_since = _time.time() - 7200
        data.machine = busy
        coord._check_idle_off(data)
        assert coord._idle_since > _time.time() - 5
        await hass.async_block_till_done()
        off.assert_not_called()
    # last check before cutting the power sees the running calibration
    with patch.object(coord.client, "query_objects", AsyncMock(return_value={
            "print_stats": {"state": "standby"}, "idle_timeout": {"state": "Printing"}})):
        assert await coord._printing_now() is True


async def test_idle_clock_restarts_after_the_plug_was_off(hass: HomeAssistant, mock_client) -> None:
    """2.4.2 (#21): plug off for hours, switched on at its button -> no immediate idle-off."""
    from custom_components.snapmaker_u1_card.api import MoonrakerConnectionError
    import time as _time
    entry = await _setup(hass, idle_off_hours=1)
    coord = entry.runtime_data
    coord._idle_since = _time.time() - 7200  # idle clock from before the plug went off
    off = AsyncMock()
    with patch.object(type(coord), "async_power_off", off):
        await hass.services.async_call("input_boolean", "turn_off", {"entity_id": SWITCH}, blocking=True)
        await _refresh(hass, entry)
        assert coord._idle_since is None, "plug off: the clock is reset"
        # switched on outside the card (button, app, power cut): first poll online again
        await hass.services.async_call("input_boolean", "turn_on", {"entity_id": SWITCH}, blocking=True)
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        off.assert_not_called()
        assert coord._idle_since > _time.time() - 5, "counting starts now"
    # unreachable (Wi-Fi gone) resets it as well
    coord._idle_since = _time.time() - 7200
    mock_client["query"].side_effect = MoonrakerConnectionError("gone")
    await _refresh(hass, entry)
    assert coord._idle_since is None
    mock_client["query"].side_effect = None


async def test_machine_state_busy_and_update_blocks_power_off(hass: HomeAssistant, mock_client) -> None:
    """2.2: Snapmaker's machine state counts as busy; a firmware update blocks every switch-off."""
    entry = await _setup(hass)
    coord = entry.runtime_data
    data = coord.data
    data.machine = {**data.machine, "machine_state": "bed_leveling", "idle_timeout_state": "Ready"}
    assert coord._klipper_busy(data) is True
    data.machine = {**data.machine, "machine_state": "idle"}
    assert coord._klipper_busy(data) is False
    data.machine = {**data.machine, "machine_state": "upgrading"}
    with pytest.raises(HomeAssistantError, match="firmware update|Firmware-Update"):
        await hass.services.async_call(DOMAIN, "power_off", {"force": True}, blocking=True)
    assert hass.states.get(SWITCH).state == "on"


async def test_running_print_is_saved_periodically(hass: HomeAssistant, mock_client) -> None:
    """The debounce must not postpone saving forever during a long print."""
    entry = await _setup(hass)
    coord = entry.runtime_data
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    with patch.object(coord._store, "async_delay_save") as save:
        for _ in range(5):
            await _refresh(hass, entry)
        assert save.call_count == 0  # nothing within a minute
        coord._saved_at -= 61
        await _refresh(hass, entry)
        assert save.call_count == 1
        assert save.call_args.args[1] == 1


async def test_gcode_download(hass: HomeAssistant, hass_client, mock_client) -> None:
    """Listed print files download as an attachment through HA; anything else is 404."""
    entry = await _setup(hass)

    class Upstream:
        status = 200
        headers = {"Content-Length": "7"}

        def __init__(self):
            self.released = False

            async def chunks(size):
                yield b"G28\nM73"
            self.content = type("C", (), {"iter_chunked": staticmethod(chunks)})()

        def release(self):
            self.released = True

    up = Upstream()
    client = await hass_client()
    base = f"/api/{DOMAIN}/gcode/{entry.entry_id}"
    with patch(f"{API}.open_file", AsyncMock(return_value=up)) as op:
        resp = await client.get(f"{base}/sub/new.gcode")
        assert resp.status == 200
        assert "attachment" in resp.headers["Content-Disposition"]
        assert "new.gcode" in resp.headers["Content-Disposition"]
        assert await resp.read() == b"G28\nM73"
        assert op.await_args.args == ("gcodes", "sub/new.gcode", {})
        assert up.released
        op.reset_mock()
        for path in ("notes.txt", "../config/printer.cfg", "missing.gcode"):
            resp = await client.get(f"{base}/{path}")
            assert resp.status == 404, path
        op.assert_not_awaited()


async def test_second_notification_group(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.3 (#15): group 2 with its own targets, events and Android channel."""
    second: list[ServiceCall] = []

    async def handler(call: ServiceCall) -> None:
        second.append(call)

    hass.services.async_register("notify", "mobile_app_tablet", handler)
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["complete", "paused"],
                         notify_targets_2=["notify.mobile_app_tablet", "notify.mobile_app_handy"],
                         notify_events_2=["error", "paused"])
    coord = entry.runtime_data
    # complete: only group 1
    coord._notify("complete", {"name": "Teil"})
    # error: only group 2, both of its targets, own channel
    coord._notify("error", {"name": "Teil"})
    # paused: both groups – the phone only once (group 1 wins, no channel)
    coord._notify("paused", {"name": "Teil"})
    # cancel question: group 1 always, group 2 because it gets "paused"
    coord._notify("cancel_confirm", {"name": "Teil"})
    await hass.async_block_till_done()
    phone = [c.data["title"].split(": ", 1)[1] for c in notifications]
    tablet = [c.data["title"].split(": ", 1)[1] for c in second]
    assert len(phone) == 4 and len(tablet) == 3, (phone, tablet)
    assert [c.data["data"].get("channel") for c in notifications] == [None, "Snapmaker U1 2", None, None]
    assert all(c.data["data"]["channel"] == "Snapmaker U1 2" for c in second)
    # group 2 empty: as before
    hass.config_entries.async_update_entry(entry, options={**entry.options, "notify_targets_2": []})
    assert coord._notify_targets("error") == []
    assert coord._notify_targets("complete") == [("mobile_app_handy", None)]


async def test_print_event_entity(hass: HomeAssistant, mock_client) -> None:
    """2.4: every print event lands on the event entity, also without notifications."""
    entry = await _setup(hass)
    coord = entry.runtime_data
    ent = next(s for s in hass.states.async_all("event") if s.entity_id.endswith("_print_event"))
    assert "complete" in ent.attributes["event_types"] and "spool_runout" in ent.attributes["event_types"]
    coord._notify("complete", {"name": "Teil", "file": "teil.gcode"})
    await hass.async_block_till_done()
    ent = hass.states.get(ent.entity_id)
    assert ent.attributes["event_type"] == "complete"
    assert ent.attributes["name"] == "Teil" and ent.attributes["file"] == "teil.gcode" and ent.attributes["message"]
    coord._notify("queue", {"name": "x"})  # not an event type: ignored
    await hass.async_block_till_done()
    assert hass.states.get(ent.entity_id).attributes["event_type"] == "complete"


async def test_smoke_alarm_switches_off(hass: HomeAssistant, mock_client) -> None:
    """2.6 (#36): smoke -> plug off at once, stays off, switching on is blocked, notification."""
    hass.states.async_set("binary_sensor.rauch", "off", {"device_class": "smoke"})
    sent = async_mock_service(hass, "notify", "mobile_app_handy")
    entry = await _setup(hass, smoke_sensors=["binary_sensor.rauch"],
                         notify_targets=["notify.mobile_app_handy"], notify_events=["error"])
    coord = entry.runtime_data
    assert hass.states.get(SWITCH).state == "on"
    hass.states.async_set("binary_sensor.rauch", "on", {"device_class": "smoke"})
    await hass.async_block_till_done()
    assert coord.smoke_alarm == "binary_sensor.rauch"
    assert hass.states.get(SWITCH).state == "off"
    assert len(sent) == 1 and "Smoke alarm" in sent[0].data["title"]
    with pytest.raises(HomeAssistantError):
        await coord.async_power_on()
    # switched on by hand during the alarm: off again, no second notification
    await hass.services.async_call("input_boolean", "turn_on", {"entity_id": SWITCH}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(SWITCH).state == "off" and len(sent) == 1
    hass.states.async_set("binary_sensor.rauch", "off", {"device_class": "smoke"})
    await hass.async_block_till_done()
    assert coord.smoke_alarm is None
    await coord.async_power_on()
    assert hass.states.get(SWITCH).state == "on"


def test_result_notification_text() -> None:
    """2.7 (#41): long names shortened for the title; without figures the text keeps the name."""
    from custom_components.snapmaker_u1_card.coordinator.helpers import notify_message, short_name
    assert short_name("Nuss") == "Nuss"
    long = "Grosses_Gehaeuse_Unterteil_mit_Deckel_PETG_0.2mm_4h12m"
    assert len(short_name(long)) == 40 and short_name(long).endswith("…")
    assert notify_message({"name": "Box", "name_in_title": True}, True) == "Box"
    assert notify_message({"name": "Box", "name_in_title": True, "duration": 600, "filament_g": 3}, False) == "10 min · 3 g"


def test_pause_reason() -> None:
    """2.7: the firmware's pause message as a readable reason."""
    from custom_components.snapmaker_u1_card.coordinator.helpers import pause_reason
    assert pause_reason("detected dirty bed", True) == "Fremdkörper auf dem Bett"
    assert pause_reason("detected dirty bed", False) == "Foreign object on the bed"
    assert pause_reason("Detected spaghetti", True) == "Spaghetti erkannt"
    assert pause_reason("e1_filament runout", True) == "Filament leer"
    assert pause_reason("custom stop", True) == "Custom stop"
    assert pause_reason("", True) is None and pause_reason(None, True) is None
    assert pause_reason("Paused", True) is None


async def test_paused_notification_with_reason(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["paused"])
    hass.config.language = "de"
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "paused", "a.gcode", message="detected dirty bed")
    await _refresh(hass, entry)
    msg = [n for n in notifications if n.data.get("title", "").startswith("Druck pausiert")][-1].data
    assert msg["title"] == "Druck pausiert: Fremdkörper auf dem Bett"
    assert msg["message"].startswith("a")


async def test_pause_reason_stale_and_late(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7: a message left over from before the pause is no reason; a late one still counts."""
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["paused"])
    hass.config.language = "de"
    coord = entry.runtime_data
    _status(mock_client, "printing", "a.gcode", message="detected dirty bed")  # resumed earlier, message stays
    await _refresh(hass, entry)
    _status(mock_client, "paused", "a.gcode", message="detected dirty bed")  # paused by hand
    await _refresh(hass, entry)
    titles = [n.data["title"] for n in notifications if "Druck pausiert" in n.data.get("title", "")]
    assert titles == ["Snapmaker U1: Druck pausiert"] and coord.pause_msg is None
    # resumed, paused by the firmware; its message comes one poll later
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "paused", "a.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "paused", "a.gcode", message="e0_filament runout")
    await _refresh(hass, entry)
    assert coord.pause_msg == "e0_filament runout"
    fil = next(s for s in hass.states.async_all("sensor") if "pause_message" in s.attributes)
    assert fil.attributes["pause_message"] == "e0_filament runout"
    _status(mock_client, "printing", "a.gcode", message="e0_filament runout")
    await _refresh(hass, entry)
    assert coord.pause_msg is None


NOODLE = {"id": 532, "index": 0, "code": 2, "message": "detected noodle", "level": 2}


async def test_pause_reason_from_exception(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7.2 (#51): AI detection, runout and tangle name the reason only in print_stats.exception."""
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["paused", "alert"])
    hass.config.language = "de"
    coord = entry.runtime_data
    st = _status(mock_client, "printing", "a.gcode", message="", exception={})
    await _refresh(hass, entry)
    logged = len(coord.error_log)
    # seen shortly before the pause (still "printing"), reported once by exception_manager
    st["exception_manager"] = {"exceptions": [NOODLE]}
    _status(mock_client, "printing", "a.gcode", message="", exception=NOODLE)
    await _refresh(hass, entry)
    st["exception_manager"] = {"exceptions": []}
    await _refresh(hass, entry)
    notifications.clear()
    _status(mock_client, "paused", "a.gcode", message="", exception=NOODLE)
    await _refresh(hass, entry)
    sent = [n.data for n in notifications]
    assert [n["title"] for n in sent] == ["Druck pausiert: Spaghetti erkannt"]
    assert sent[0]["message"].startswith("Druck prüfen."), "hint only, the title has the reason"
    assert [e["text"]["en"] for e in coord.data.errors] == ["Spaghetti detected"]
    assert coord.pause_msg == "detected noodle"
    assert len(coord.error_log) == logged + 1, "one event, one entry"
    # resumed: the firmware clears it
    _status(mock_client, "printing", "a.gcode", message="", exception={})
    await _refresh(hass, entry)
    assert coord.pause_msg is None and coord.data.errors == []
    for exc, title in (
        ({"id": 523, "index": 1, "code": 38, "message": "detect filament tangled!", "level": 2}, "Filament verheddert"),
        ({"id": 523, "index": 0, "code": 0, "message": "e0_filament runout", "level": 2}, "Filament leer"),
        ({**NOODLE, "code": 5, "message": "detected wraphead"}, "Filament um den Druckkopf gewickelt"),
    ):
        _status(mock_client, "printing", "a.gcode", message="", exception={})
        await _refresh(hass, entry)
        notifications.clear()
        _status(mock_client, "paused", "a.gcode", message="", exception=exc)
        await _refresh(hass, entry)
        assert [n.data["title"] for n in notifications] == [f"Druck pausiert: {title}"]


async def test_old_exception_is_no_pause_reason(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7.2: a warning from long before, or the firmware's placeholder, does not explain a pause by hand."""
    from custom_components.snapmaker_u1_card.coordinator import monitor
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["paused"])
    hass.config.language = "de"
    coord = entry.runtime_data
    clock = [1000.0]
    with patch.object(monitor.time, "monotonic", lambda: clock[0]):
        _status(mock_client, "printing", "a.gcode", exception={**NOODLE, "code": 3, "message": "detected residue"})
        await _refresh(hass, entry)
        clock[0] += monitor.PAUSE_EXCEPTION_S + 1
        _status(mock_client, "paused", "a.gcode", exception={**NOODLE, "code": 3, "message": "detected residue"})
        for _ in range(2):
            await _refresh(hass, entry)
            assert coord.pause_msg is None and coord.data.errors == []
            clock[0] += 500
        _status(mock_client, "printing", "a.gcode", exception={})
        await _refresh(hass, entry)
        _status(mock_client, "paused", "a.gcode",
                exception={"id": 522, "index": 0, "code": 0, "message": "class CodedException", "level": 3})
        await _refresh(hass, entry)
        assert coord.pause_msg is None and coord.data.errors == []
    titles = [n.data["title"] for n in notifications if "pausiert" in n.data.get("title", "")]
    assert titles == ["Snapmaker U1: Druck pausiert"] * 2
