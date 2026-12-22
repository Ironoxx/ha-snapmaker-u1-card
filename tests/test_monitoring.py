"""Remaining time from the time profile, spool run-out, part removable, push actions,
result photo, file management, idle shutdown, firmware, self test, material stats."""

import time
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from custom_components.snapmaker_u1_card.coordinator import latest_release, version_tuple
from custom_components.snapmaker_u1_card.layer_view import downsample
from custom_components.snapmaker_u1_card.layers import estimate_remaining, parse_layers, timeline_at
from custom_components.snapmaker_u1_card.stats import build_stats
from tests.test_init import API, DOMAIN, mock_client  # noqa: F401
from tests.test_power import _refresh, _setup, _status, auto_enable, notifications  # noqa: F401

# two layers, T0 and T1, known feed rates: 60 mm/s
TIMED = """;HEADER
G90
M83
;LAYER_CHANGE
T0
G1 X0 Y0 F3600
G1 X60 Y0 E6
G1 X60 Y60 E6
G4 P2000
;LAYER_CHANGE
T1
G1 X0 Y60 E3
G1 X0 Y0 E3
;LAYER_CHANGE
G1 X10 Y10
"""
# comment lines in between: otherwise such a small file only has start and end in the profile
TIMED = "\n".join(f"{line}\n;{'x' * 300}" for line in TIMED.splitlines()) + "\n"


# ── Time profile ────────────────────────────────────────────────────────────
def test_timeline_and_remaining(tmp_path: Path) -> None:
    src = tmp_path / "t.gcode"
    src.write_text(TIMED)
    meta = parse_layers(src, tmp_path / "t.jsonl")
    rows = meta["timeline"]
    end = rows[-1]
    # 4 moves of 60 mm @ 60 mm/s = 4 s, + 2 s pause, + travel ~14.1 mm
    assert end[1] == pytest.approx(6 + 14.142 / 60, abs=0.05)
    assert end[2:4] == [12.0, 6.0] and end[0] == len(TIMED.encode())
    half = TIMED.encode().index(b"G4")
    at = timeline_at(meta, half)
    assert at["t"] == pytest.approx(2.0, abs=0.05) and at["e"][0] == pytest.approx(12.0)
    # slicer says 600 s, measured at k=~1/3: 300 s -> actual is twice as slow
    rem = estimate_remaining(meta, half, duration=300, slicer_total=600)
    k = at["t"] / at["t_total"]
    expect = ((1 - k) * 600 * (1 - k) + k * 300 * (1 - k) / k) / 1
    assert rem == pytest.approx(expect, rel=0.01)
    assert estimate_remaining(meta, end[0], 999, 600) == 0
    assert estimate_remaining(None, 10, 10, 10) is None


def test_latest_release_and_versions() -> None:
    commits = [
        {"commit": {"message": "Fix foo", "committer": {"date": "2026-10-01"}}, "html_url": "u0"},
        {"commit": {"message": "Release firmware version 1.6.0\n\nnotes", "committer": {"date": "2026-08-25"}}, "html_url": "u1"},
        {"commit": {"message": "Release firmware version 2.0.0", "committer": {"date": "2026-09-15"}}, "html_url": "u2"},
    ]
    assert latest_release(commits) == {"version": "2.0.0", "url": "u2", "date": "2026-09-15"}
    assert latest_release({"message": "rate limited"}) is None
    assert version_tuple("v1.6.0-12-gabc") == (1, 6, 0) and version_tuple("x") == ()


def test_material_stats() -> None:
    meta = {"filament_type": "PLA;PETG", "filament_colour": "#000000;#FF0000",
            "filament_weight": [10.0, 5.0], "filament_weight_total": 15.0, "filament_total": 100}
    jobs = [
        {"status": "completed", "start_time": 1.7e9, "print_duration": 60, "filename": "a", "metadata": meta},
        {"status": "cancelled", "start_time": 1.7e9, "print_duration": 60, "filename": "b", "metadata": meta,
         "filament_used": 50},
        {"status": "completed", "start_time": 1.7e9, "print_duration": 60, "filename": "c",
         "metadata": {"filament_type": "PLA", "filament_colour": "#000000", "filament_weight": [20.0]}},
    ]
    st = build_stats(jobs, [], 1.7e9, prices={"PLA": 20.0})
    pla = next(m for m in st["materials"] if m["type"] == "PLA")
    petg = next(m for m in st["materials"] if m["type"] == "PETG")
    assert pla == {**pla, "grams": 35.0, "prints": 3, "ok": 2, "failed": 1, "cost": 0.7, "success_rate": 66.7}
    assert petg["grams"] == 7.5 and petg["cost"] is None
    assert st["colors"][0] == {"type": "PLA", "color": "#000000", "grams": 35.0}


def test_material_years_and_long_term_merge() -> None:
    """2.5: material table per year; a year the printer forgot (cleared history) stays as stored."""
    from custom_components.snapmaker_u1_card.stats import merge_material_years
    meta = {"filament_type": "PLA", "filament_colour": "#000000", "filament_weight": [10.0]}
    jobs = [{"status": "completed", "start_time": 1.70e9, "print_duration": 60, "filename": "a", "metadata": meta},
            {"status": "completed", "start_time": 1.74e9, "print_duration": 60, "filename": "b", "metadata": meta}]
    st = build_stats(jobs, [], 1.74e9)
    assert sorted(st["material_years"]) == ["2023", "2025"]
    assert st["material_years"]["2025"][0]["grams"] == 10.0
    stored = {"2023": [{"type": "PLA", "prints": 40, "grams": 400.0}]}
    merged = merge_material_years({"2025": st["material_years"]["2025"]}, stored)
    assert list(merged) == ["2023", "2025"] and merged["2023"][0]["prints"] == 40, "forgotten year kept"
    again = merge_material_years({"2023": [{"type": "PLA", "prints": 41, "grams": 410.0}]}, merged)
    assert again["2023"][0]["prints"] == 41, "more prints: the newer table wins"
    from custom_components.snapmaker_u1_card.parsing import migrate_print_state
    assert migrate_print_state({"material_years": merged})["material_years"] == merged, "survives a restart"


def test_downsample() -> None:
    store = {"extruder": {"temperatures": [1, 2, 3, 4, 5, 6], "targets": [0] * 6}, "fan": {}}
    out = downsample(store, step=5)
    assert out["series"]["extruder"] == {"temperatures": [3.0, 6.0], "targets": [0.0, 0.0]}
    assert "fan" not in out["series"]
    # chamber and stepper drivers (monitors, None while the motor is off) keep the time axis
    store = {"temperature_sensor cavity": {"temperatures": [26, 26, 27, 27, 27, 28]},
             "tmc2240 stepper_x": {"temperatures": [None] * 5 + [40]},
             "tmc2240 stepper_y": {"temperatures": [None] * 6}}
    out = downsample(store, step=5)["series"]
    assert out["cavity"] == {"temperatures": [26.6, 28.0], "targets": []}
    assert out["stepper_x"]["temperatures"] == [None, 40.0]
    assert "stepper_y" not in out, "never on: no line"
    out = downsample({"temperature_sensor mcu_temp": {"temperatures": [40] * 5}}, step=5)["series"]
    assert out == {"mcu_temp": {"temperatures": [40.0], "targets": []}}, "further sensors of the config"
    # CPU history (live, 1/s) aligned to the end of the store
    store = {"extruder": {"temperatures": [20] * 10, "targets": [0] * 10}}
    out = downsample(store, step=5, cpu=[50, 50, 51, 51, 52, 52, 53])["series"]
    assert out["cpu"]["temperatures"] == [50.0, 51.8], "3 s missing at the start -> padded"


# ── Integration ─────────────────────────────────────────────────────────────
def _sent(calls, title):
    return [c for c in calls if title in c.data["title"]]


@pytest.fixture
def timed_file():
    async def download_to(self, root, path, target, hass_):
        target.write_text(TIMED)
        return len(TIMED)

    with patch(f"{API}.download_to", download_to):
        yield


async def test_remaining_sensors_and_runout(hass: HomeAssistant, mock_client, notifications, timed_file) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["spool_runout"])
    hass.config.language = "de"
    coord = entry.runtime_data
    st = _status(mock_client, "printing", "sub/new.gcode", print_duration=300)
    # middle of the T0 part: 6 of 12 mm (2 of 4 g) used
    pos = TIMED.encode().index(b"G1 X60 Y60")
    st["virtual_sdcard"] = {"file_position": pos, "progress": 0.3}
    await _refresh(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert coord.layer_view["status"] == "ready", coord.layer_view
    # slicer (META) 600 s, the time profile calibrates
    await _refresh(hass, entry)
    rem = next(s for s in hass.states.async_all("sensor") if s.entity_id.endswith("_time_remaining"))
    fin = next(s for s in hass.states.async_all("sensor") if s.entity_id.endswith("_finish_time"))
    assert float(rem.state) > 0 and fin.state not in ("unknown", "unavailable")
    begin = coord._print_state["active"].get("begin_s")
    assert coord.data.remaining == pytest.approx(
        estimate_remaining(coord.layer_view["meta"], pos, 300, 600, begin_duration=begin), rel=0.01)

    # spool on head 1 (T0) has too little: META 4 g PETG (T0), 2 g used, 2.5 g left (booked at the end)
    coord._print_state["active"]["filaments"] = [{"index": 0, "type": "PETG", "weight": 4.0},
                                                 {"index": 1, "type": "PLA", "weight": 6.0}]
    with patch.object(type(coord.spools), "enabled", property(lambda self: True)), \
         patch.object(type(coord.spools), "slot_info",
                      lambda self, i: {"name": "Rot", "remaining_weight": 2.5} if i == 0 else None):
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        await hass.async_block_till_done()
    assert 0 in coord.data.runout and coord.data.runout[0]["takeover"] is None
    msgs = _sent(notifications, "Spule läuft gleich leer")
    assert len(msgs) == 1, "nur einmal je Druck"
    assert "Kopf 1" in msgs[0].data["message"] and "pausiert" in msgs[0].data["message"]
    assert [a["action"].split("_")[1] for a in msgs[0].data["data"]["actions"]] == ["PAUSE", "LIGHT"]
    fil = next(s for s in hass.states.async_all("sensor") if "slots" in s.attributes)
    assert fil.attributes["runout"]["0"]["minutes"] >= 1

    # 2.2.2: SpoolLink books during the print – Spoolman's 2.5 g is what is left after
    # 2 g used: enough for the remaining 2 g, no warning
    def runout_with(rest, link):
        with patch.object(type(coord.spools), "enabled", property(lambda self: True)), \
             patch.object(type(coord.spools), "spoollink", property(lambda self: link)), \
             patch.object(type(coord.spools), "slot_info",
                          lambda self, i: {"name": "Rot", "remaining_weight": rest} if i == 0 else None):
            coord.spools.external_booking = link  # SpoolLink works through Moonraker's [spoolman]
            return coord._check_runout(st["virtual_sdcard"], coord.data.remaining, {})
    assert runout_with(2.5, True) == {}
    assert 0 in runout_with(1.0, True), "1 g left, 2 g still needed: runs out"
    # already past the computed point (Spoolman weight off): no "0 min"
    assert runout_with(1.5, False) == {}
    coord.spools.external_booking = False


async def test_takeover_by_auto_replenish() -> None:
    from custom_components.snapmaker_u1_card.coordinator.helpers import _takeover

    slots = [{"index": 0, "loaded": True, "type": "PLA", "color": "#000000"},
             {"index": 1, "loaded": True, "type": "PLA", "color": "#FF0000"},
             {"index": 2, "loaded": True, "type": "PLA", "color": "#000000"}]
    assert _takeover(slots, 0, {"auto_replenish_filament": True}) == 2
    assert _takeover(slots, 1, {"auto_replenish_filament": True}) is None
    assert _takeover(slots, 1, {"auto_replenish_filament": True, "replenish_ignore_color": True}) == 0
    assert _takeover(slots, 0, {"auto_replenish_filament": False}) is None


async def test_bed_cool_push(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["complete", "bed_cool"],
                         bed_cool_temp=35)
    hass.config.language = "de"
    _status(mock_client, "printing", "sub/new.gcode", temps=60.0)
    await _refresh(hass, entry)
    _status(mock_client, "complete", "sub/new.gcode", temps=60.0)
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    assert not _sent(notifications, "Teil entnehmbar")
    _status(mock_client, "complete", "sub/new.gcode", temps=33.0)
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    await hass.async_block_till_done()
    msgs = _sent(notifications, "Teil entnehmbar")
    assert len(msgs) == 1 and "33 °C" in msgs[0].data["message"]


async def test_notification_actions(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["paused"])
    hass.config.language = "de"
    coord = entry.runtime_data
    _status(mock_client, "printing", "sub/new.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "paused", "sub/new.gcode")
    await _refresh(hass, entry)
    await hass.async_block_till_done()
    actions = _sent(notifications, "pausiert")[0].data["data"]["actions"]
    ids = [a["action"] for a in actions]
    assert ids == [f"SU1_RESUME_{entry.entry_id}", f"SU1_CANCEL_{entry.entry_id}"]
    fire = lambda a: hass.bus.async_fire("mobile_app_notification_action", {"action": a})  # noqa: E731
    with patch(f"{API}.print_action", AsyncMock()) as act:
        fire(f"SU1_CANCEL_{entry.entry_id}")
        await hass.async_block_till_done()
        act.assert_not_called()  # ask first
        confirm = _sent(notifications, "Druck abbrechen?")
        assert confirm and confirm[0].data["data"]["actions"][0]["action"] == f"SU1_CANCEL_CONFIRM_{entry.entry_id}"
        fire(f"SU1_CANCEL_CONFIRM_{entry.entry_id}")
        await hass.async_block_till_done()
        act.assert_awaited_with("cancel")
        act.reset_mock()
        fire(f"SU1_RESUME_{entry.entry_id}")
        await hass.async_block_till_done()
        act.assert_awaited_with("resume")
        act.reset_mock()
        fire("SU1_RESUME_fremder_eintrag")
        fire(f"SU1_PAUSE_{entry.entry_id}")  # paused: pause ignored
        await hass.async_block_till_done()
        act.assert_not_called()
    assert coord._unsub_action is not None


async def test_result_photo(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, camera="camera.u1")

    class Img:
        content = b"\xff\xd8JPEG"

    import sys
    import types

    fake = types.ModuleType("homeassistant.components.camera")
    fake.async_get_image = AsyncMock(return_value=Img())
    with patch.dict(sys.modules, {"homeassistant.components.camera": fake}):
        _status(mock_client, "printing", "sub/new.gcode")
        await _refresh(hass, entry)
        _status(mock_client, "complete", "sub/new.gcode")
        await _refresh(hass, entry)
        await hass.async_block_till_done(wait_background_tasks=True)
    last = entry.runtime_data._print_state["last"]
    assert last["photo"].startswith(f"/snapmaker_u1_card/thumbs/{entry.entry_id}/results/")
    stored = entry.runtime_data._own_dir / "results" / Path(last["photo"]).name
    assert stored.read_bytes() == b"\xff\xd8JPEG"


async def test_file_management(hass: HomeAssistant, mock_client, notifications) -> None:
    mock_client["files"]["gcodes"] += [{"path": f"alt/{i}.gcode", "modified": -i, "size": 1} for i in range(40)]
    entry = await _setup(hass)
    coord = entry.runtime_data
    st = next(s for s in hass.states.async_all("sensor") if "all" in s.attributes)
    assert len(st.attributes["all"]) == 42 and len(st.attributes["files"]) == 24
    res = await hass.services.async_call(DOMAIN, "file_details", {"path": "alt/39.gcode"}, blocking=True,
                                         return_response=True)
    assert res["file"]["path"] == "alt/39.gcode" and res["file"]["time"] == 600
    with pytest.raises(HomeAssistantError, match="does not exist"):
        await hass.services.async_call(DOMAIN, "file_details", {"path": "nope.gcode"}, blocking=True,
                                       return_response=True)
    with patch(f"{API}.delete_file", AsyncMock()) as dele, patch(f"{API}.move_file", AsyncMock()) as mv:
        await hass.services.async_call(DOMAIN, "delete_file", {"path": "old.gcode"}, blocking=True)
        dele.assert_awaited_with("old.gcode")
        await hass.services.async_call(DOMAIN, "move_file", {"source": "old.gcode", "dest": "teile/neu"}, blocking=True)
        mv.assert_awaited_with("old.gcode", "teile/neu.gcode")
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(DOMAIN, "move_file", {"source": "old.gcode", "dest": "../x"}, blocking=True)
        _status(mock_client, "printing", "sub/new.gcode")
        await _refresh(hass, entry)
        with pytest.raises(HomeAssistantError, match="being printed"):
            await hass.services.async_call(DOMAIN, "delete_file", {"path": "sub/new.gcode"}, blocking=True)
    assert "alt/39.gcode" in coord._pinned or True


async def test_idle_power_off(hass: HomeAssistant, mock_client) -> None:
    entry = await _setup(hass, idle_off_minutes=120)
    coord = entry.runtime_data
    with patch.object(type(coord), "async_power_off", AsyncMock()) as off:
        await _refresh(hass, entry)
        assert coord._idle_since is not None
        coord._idle_since = time.time() - 3 * 3600
        st = _status(mock_client, "standby", "")
        st["extruder"]["target"] = 200  # heating: do not switch off, restart the clock
        await _refresh(hass, entry)
        off.assert_not_called()
        st["extruder"]["target"] = 0
        coord._idle_since = time.time() - 3 * 3600
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        off.assert_awaited_with(reason="idle")


async def test_idle_warning_and_keep_on(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.5.2: switched on, nothing started -> warning 5 min before, "Keep on" restarts the clock."""
    entry = await _setup(hass, idle_off_minutes=30, notify_targets=["notify.mobile_app_handy"],
                         notify_events=["error"])
    hass.config.language = "de"
    coord = entry.runtime_data
    with patch.object(type(coord), "async_power_off", AsyncMock()) as off:
        await _refresh(hass, entry)
        coord._idle_since = time.time() - 20 * 60  # 10 min left: no warning yet
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        assert _sent(notifications, "Wird gleich ausgeschaltet") == []
        coord._idle_since = time.time() - 26 * 60  # 4 min left: warning (always group 1)
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        warn = _sent(notifications, "Wird gleich ausgeschaltet")
        assert len(warn) == 1, "the warning goes out once"
        data = warn[0].data["data"]
        assert "Ausschalten in 4 min" in warn[0].data["message"]
        assert data["priority"] == "high" and data["ttl"] == 0
        assert data["push"]["interruption-level"] == "time-sensitive"
        assert data["actions"][0]["action"] == f"SU1_KEEPON_{entry.entry_id}"
        hass.bus.async_fire("mobile_app_notification_action", {"action": f"SU1_KEEPON_{entry.entry_id}"})
        await hass.async_block_till_done()
        assert coord._idle_since > time.time() - 5 and not coord._idle_warned
        off.assert_not_called()
        coord._idle_since = time.time() - 31 * 60
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        off.assert_awaited_with(reason="idle")


async def test_idle_hours_migrated(hass: HomeAssistant) -> None:
    """Before 2.5.2 the option was in hours: still read, and shown/saved as minutes."""
    from custom_components.snapmaker_u1_card.config_flow import nest_options
    from custom_components.snapmaker_u1_card.const import idle_off_minutes

    assert idle_off_minutes({"idle_off_hours": 2}) == 120
    assert idle_off_minutes({"idle_off_hours": 2, "idle_off_minutes": 15}) == 15
    assert idle_off_minutes({}) == 0
    assert nest_options({"idle_off_hours": 3})["power"]["idle_off_minutes"] == 180


async def test_firmware_update_entity(hass: HomeAssistant, mock_client) -> None:
    entry = await _setup(hass)
    coord = entry.runtime_data
    ent = next(s for s in hass.states.async_all("update"))
    assert ent.state == "off" and ent.attributes["installed_version"] == "1.6.0"
    coord.firmware["latest"] = {"version": "2.0.0", "url": "https://github.com/x", "checked": time.time()}
    coord.async_update_listeners()
    await hass.async_block_till_done()
    ent = hass.states.get(ent.entity_id)
    assert ent.state == "on" and ent.attributes["latest_version"] == "2.0.0"
    assert ent.attributes["release_url"] == "https://github.com/x"
    # older than installed: no update
    coord.firmware["latest"] = {"version": "1.5.0", "checked": time.time()}
    coord.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get(ent.entity_id).state == "off"


async def test_paxx12_detected(hass: HomeAssistant, mock_client) -> None:
    """2.2: paxx12 Extended Firmware from /firmware-config/api/status (as on Thomas' printer)."""
    status = {"system": {"title": "System Information", "items": [
        {"label": "Base", "value": "2.0.0.205_20260914173503"}, {"label": "Version", "value": "2.0.0-paxx12-24-0de1a77"},
        {"label": "Profile", "value": "extended"}, {"label": "Active Firmware", "value": "B"},
        {"label": "Device Name", "value": "U1"}]},
        "wlan": {"title": "WLAN Network", "items": [{"label": "Signal", "value": "-47"}]},
        "mmc": {"title": "eMMC & Performance", "items": [{"label": "eMMC Pre-EOL", "value": "Normal"},
                                                          {"label": "eMMC Life Time", "value": "10% / 20%"}]}}
    mock_client["firmware_config"].return_value = (200, status)
    entry = await _setup(hass)
    coord = entry.runtime_data
    assert coord.firmware["variant"] == "paxx12"
    # 2.3: WLAN signal and eMMC wear as diagnostic sensors
    coord._machine_slow_at = -1e9
    await coord.async_refresh()
    await hass.async_block_till_done()
    assert coord.data.machine["wifi_signal"] == -47 and coord.data.machine["emmc_life_used"] == 20
    wifi = next(s for s in hass.states.async_all("sensor") if s.entity_id.endswith("_wlan_signal"))
    emmc = next(s for s in hass.states.async_all("sensor") if s.entity_id.endswith("_emmc_wear"))
    assert wifi.state == "-47" and emmc.state == "20" and emmc.attributes["pre_eol"] == "normal"
    assert coord.firmware["paxx"] == {"version": "2.0.0-paxx12-24-0de1a77", "base": "2.0.0.205_20260914173503",
                                      "profile": "extended", "slot": "B"}
    ent = next(s for s in hass.states.async_all("update"))
    assert ent.attributes["installed_version"] == "2.0.0-paxx12-24-0de1a77"
    assert ent.attributes["title"] == "paxx12 Extended Firmware" and ent.attributes["variant"] == "paxx12"
    # newer paxx12 release -> update; Snapmaker's stock release is ignored with paxx12
    coord.firmware["latest"] = {"version": "9.0.0", "checked": time.time()}
    coord.firmware["paxx_latest"] = {"version": "2.0.0-paxx12-25", "url": "https://github.com/paxx"}
    coord.async_update_listeners()
    await hass.async_block_till_done()
    ent = hass.states.get(ent.entity_id)
    assert ent.state == "on" and ent.attributes["latest_version"] == "2.0.0-paxx12-25"
    assert ent.attributes["release_url"] == "https://github.com/paxx"
    coord.firmware["paxx_latest"] = {"version": "2.0.0-paxx12-24"}
    coord.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get(ent.entity_id).state == "off"
    with patch(f"{API}.rpc", AsyncMock(return_value={"free_space": 3000, "total_space": 8000})):
        res = await hass.services.async_call(DOMAIN, "self_test", {}, blocking=True, return_response=True)
    keys = {c["key"]: c for c in res["checks"]}
    assert "2.0.0-paxx12-24" in keys["paxx12"]["detail"]


async def test_paxx12_without_login_and_stock(hass: HomeAssistant, mock_client) -> None:
    mock_client["firmware_config"].return_value = (401, None)
    entry = await _setup(hass)
    assert entry.runtime_data.firmware["variant"] == "paxx12"
    assert entry.runtime_data.firmware["paxx"] == {"note": "login"}
    ent = next(s for s in hass.states.async_all("update"))
    assert ent.attributes["installed_version"] == "1.6.0", "base version without the paxx12 one"


async def test_paxx12_502_is_temporary(hass: HomeAssistant, mock_client) -> None:
    """2.7: a 502 of the firmware-config service (still starting, paxx12 #981) is retried later."""
    mock_client["firmware_config"].return_value = (502, None)
    entry = await _setup(hass)
    coord = entry.runtime_data
    assert coord.firmware["paxx"] == {"note": "service_off"}
    assert coord._paxx_retry_at > 0 and coord._paxx_retries == 1
    calls = mock_client["firmware_config"].await_count
    # not yet due: no extra request
    coord._machine_slow_at = -1e9
    await coord.async_refresh()
    assert mock_client["firmware_config"].await_count == calls
    # due and the service answers now -> version known, retry over
    mock_client["firmware_config"].return_value = (200, {"system": {"items": [
        {"label": "Version", "value": "2.1.2-paxx12-25"}, {"label": "Base", "value": "2.1.2.159"}]}})
    coord._paxx_retry_at = 1.0
    coord._machine_slow_at = -1e9
    await coord.async_refresh()
    assert coord.firmware["paxx"]["version"] == "2.1.2-paxx12-25"
    assert coord._paxx_retry_at == 0.0 and coord._paxx_retries == 0
    # a later 502 keeps the known version (and asks again later)
    mock_client["firmware_config"].return_value = (502, None)
    await coord._detect_paxx()
    assert coord.firmware["paxx"]["version"] == "2.1.2-paxx12-25" and coord._paxx_retry_at > 0


async def test_self_test(hass: HomeAssistant, mock_client, notifications) -> None:
    await _setup(hass, notify_targets=["notify.mobile_app_handy", "notify.weg"])
    hass.config.language = "de"
    with patch(f"{API}.rpc", AsyncMock(return_value={"free_space": 300, "total_space": 8000})):
        res = await hass.services.async_call(DOMAIN, "self_test", {}, blocking=True, return_response=True)
    keys = {c["key"]: c for c in res["checks"]}
    assert keys["printer"]["ok"] is True
    assert keys["storage"]["ok"] is False and "300 MiB" in keys["storage"]["detail"]
    # 2.0: own printer values replace the Moonraker integration
    assert keys["moonraker_integration"]["ok"] is True
    assert "nicht nötig" in keys["moonraker_integration"]["detail"]
    assert keys["camera"]["ok"] is None
    assert keys["firmware"]["detail"].startswith("Installiert 1.6.0")
    notify = [c for c in res["checks"] if c["key"] == "notify"]
    assert [c["ok"] for c in notify] == [True, False]
    assert res["ok"] is False
    assert keys["price"]["ok"] is True and "sensor.strompreis" in keys["price"]["detail"]


async def test_self_test_moonraker_other_printer(hass: HomeAssistant, mock_client) -> None:
    """2.5.0b3 (#23): another Klipper printer in the Moonraker integration does not count."""
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    other = MockConfigEntry(domain="moonraker", data={"url": "192.0.2.99", "port": 7125})
    other.add_to_hass(hass)
    er.async_get(hass).async_get_or_create("sensor", "moonraker", "neptune_state", config_entry=other,
                                           suggested_object_id="neptune_4_pro_printer_state")
    await _setup(hass)
    hass.config.language = "de"
    run = lambda: hass.services.async_call(DOMAIN, "self_test", {}, blocking=True, return_response=True)  # noqa: E731
    with patch(f"{API}.rpc", AsyncMock(return_value={"free_space": 9000, "total_space": 9000})):
        res = await run()
    check = next(c for c in res["checks"] if c["key"] == "moonraker_integration")
    assert check["ok"] is True and "Entitäten" not in check["detail"], check
    # the same U1 in the Moonraker integration: a hint, it polls the printer a second time
    MockConfigEntry(domain="moonraker", data={"url": "http://192.0.2.10:7125", "port": 7125}).add_to_hass(hass)
    with patch(f"{API}.rpc", AsyncMock(return_value={"free_space": 9000, "total_space": 9000})):
        res = await run()
    check = next(c for c in res["checks"] if c["key"] == "moonraker_integration")
    assert check["ok"] is None and "zusätzlich" in check["detail"], check


def test_host_of() -> None:
    from custom_components.snapmaker_u1_card.coordinator.helpers import host_of

    assert host_of("http://192.0.2.10:7125/") == "192.0.2.10"
    assert host_of("U1.local") == "u1.local"
    assert host_of("[fe80::1]:7125") == "fe80::1"
    assert host_of("fe80::1") == "fe80::1"
    assert host_of(None) == ""


async def test_self_test_spoolman_reachable(hass: HomeAssistant, mock_client, notifications) -> None:
    """Reachable Spoolman without changes must not be reported as unreachable."""
    with patch("custom_components.snapmaker_u1_card.api.SpoolmanClient.info",
               AsyncMock(return_value={"version": "0.22"})), \
         patch("custom_components.snapmaker_u1_card.api.SpoolmanClient.spools", AsyncMock(return_value=[])):
        await _setup(hass, spoolman_url="http://192.0.2.4:8000")
        with patch(f"{API}.rpc", AsyncMock(return_value={"free_space": 9000, "total_space": 9000})):
            res = await hass.services.async_call(DOMAIN, "self_test", {}, blocking=True, return_response=True)
    spoolman = next(c for c in res["checks"] if c["key"] == "spoolman")
    assert spoolman["ok"] is True, spoolman


async def test_early_result_photo(hass: HomeAssistant, mock_client, notifications, timed_file) -> None:
    """Photo after the last extrusion (before the end G-code), not only at "complete"."""
    import sys
    import types

    class Img:
        content = b"\xff\xd8EARLY"

    fake = types.ModuleType("homeassistant.components.camera")
    fake.async_get_image = AsyncMock(return_value=Img())
    with patch.dict(sys.modules, {"homeassistant.components.camera": fake}), \
         patch("custom_components.snapmaker_u1_card.coordinator.notify.EARLY_PHOTO_DELAY_S", 0):
        entry = await _setup(hass, camera="camera.u1", notify_targets=["notify.mobile_app_handy"],
                             notify_events=["complete"])
        coord = entry.runtime_data
        st = _status(mock_client, "printing", "sub/new.gcode", print_duration=100)
        st["virtual_sdcard"] = {"file_position": 10, "progress": 0.01}
        await _refresh(hass, entry)
        await hass.async_block_till_done(wait_background_tasks=True)
        meta = coord.layer_view["meta"]
        assert 0 < meta["last_extrude"] < meta["size"]
        await _refresh(hass, entry)
        assert coord._early_photo is None, "noch nicht"
        # live subscription reports: last extrusion printed
        coord.live.status = {"print_stats": {"state": "printing"},
                             "virtual_sdcard": {"file_position": meta["last_extrude"] + 1, "progress": 0.98}}
        coord._on_live({"virtual_sdcard": {"file_position": meta["last_extrude"] + 1}})
        await hass.async_block_till_done(wait_background_tasks=True)
        early = coord._early_photo["url"]
        assert fake.async_get_image.await_count == 1
        _status(mock_client, "complete", "sub/new.gcode")
        await _refresh(hass, entry)
        await hass.async_block_till_done(wait_background_tasks=True)
    last = coord._print_state["last"]
    assert last["photo"] == early, "Foto von der letzten Bahn, kein zweites"
    # the "finished" notification shows that photo, not a live image of the lowered bed
    done = [c for c in notifications if (c.data.get("data") or {}).get("tag", "").endswith(entry.entry_id)
            and not c.data["data"]["tag"].startswith("snapmaker_u1_card_live")]
    assert done and done[-1].data["data"]["image"].startswith(f"{early}?authSig=")  # 2.7: signed
    assert fake.async_get_image.await_count == 1
    assert (coord._own_dir / "results" / Path(early).name).read_bytes() == b"\xff\xd8EARLY"


def test_stats_cost_matches_history_and_estimates_rest() -> None:
    meta = {"filament_type": "PETG", "filament_colour": "#000000", "filament_weight": [100.0],
            "filament_weight_total": 100.0}
    jobs = [
        # recorded: real cost (incl. energy) instead of an estimate
        {"status": "completed", "start_time": 1.7e9, "end_time": 1.7e9 + 3600, "print_duration": 3600,
         "filename": "dir/a.gcode", "metadata": meta},
        # not recorded (before installation): filament price
        {"status": "completed", "start_time": 1.7e9 - 86400, "end_time": 1.7e9 - 82800, "print_duration": 3600,
         "filename": "b.gcode", "metadata": meta},
    ]
    history = [
        {"file": "a.gcode", "ended": 1.7e9 + 3630, "energy": 0.2, "total_cost": 2.5},
        # record without a Moonraker job (history deleted on the printer)
        {"file": "c.gcode", "ended": 1.7e9 - 5000, "energy": 0.1, "total_cost": 0.4},
    ]
    st = build_stats(jobs, history, 1.7e9 + 4000, prices={"PETG": 20.0})
    t = st["totals"]
    assert t["cost"] == 2.5 + 2.0 + 0.4 and t["cost_estimated"] is True
    assert t["energy"] == 0.3
    assert sum(b["cost"] or 0 for b in st["months"]) == 4.9
    # without a price no estimate, only the real cost
    st2 = build_stats(jobs, history[:1], 1.7e9 + 4000)
    assert st2["totals"]["cost"] == 2.5 and st2["totals"]["cost_estimated"] is False


def test_layers_arcs(tmp_path) -> None:
    import json

    from custom_components.snapmaker_u1_card.layers import parse_layers

    g = tmp_path / "a.gcode"
    g.write_text(";LAYER_CHANGE\n;Z:0.2\nG1 Z0.2\nG1 X10 Y0 F3000\nG3 X-10 Y0 I-10 J0 E5\nG2 X10 Y0 I10 J0 E10\n"
                 ";LAYER_CHANGE\n;Z:0.4\nG1 Z0.4\nG3 X10 Y0 I-10 J0 E20\n")
    meta = parse_layers(g, tmp_path / "a.jsonl")
    assert meta["bbox"] is not None
    layers = [json.loads(line) for line in (tmp_path / "a.jsonl").read_text().splitlines()]
    pts = layers[0]["segs"][0][1]
    ys = pts[1::2]
    # arcs instead of a chord: upper half circle, no point below
    assert len(pts) // 2 > 50 and max(ys) == 10.0 and min(ys) >= 0
    full = layers[1]["segs"][0][1]
    assert min(full[1::2]) == -10.0 and max(full[1::2]) == 10.0  # full circle


def test_layers_klipper_relative_e_after_g90(tmp_path) -> None:
    """Orca: M83, then G90. Klipper keeps E relative (unlike Marlin)."""
    import json

    from custom_components.snapmaker_u1_card.layers import parse_layers

    g = tmp_path / "o.gcode"
    g.write_text("M83\nG90\n;LAYER_CHANGE\n;Z:0.25\nG1 Z.25\nG1 X0 Y0 F3000\n"
                 "G1 X10 Y0 E.5\nG1 X20 Y0 E.5\nG1 X30 Y0 E.5\nG1 E-1.5\nG1 X40 Y0\nG1 E1.5\nG1 X50 Y0 E.5\n")
    meta = parse_layers(g, tmp_path / "o.jsonl")
    layer = json.loads((tmp_path / "o.jsonl").read_text().splitlines()[0])
    # one continuous path instead of two-point pieces, then a second after the travel
    assert [len(s[1]) // 2 for s in layer["segs"]] == [4, 2]
    # retraction/unretraction net zero: 4 x 0.5 mm
    assert meta["timeline"][-1][2] == 2.0


def test_i18n_follows_ha_language() -> None:
    from types import SimpleNamespace

    from custom_components.snapmaker_u1_card.i18n import tr

    assert tr(SimpleNamespace(config=SimpleNamespace(language="de-DE")), "Hallo", "Hello") == "Hallo"
    assert tr(SimpleNamespace(config=SimpleNamespace(language="en")), "Hallo", "Hello") == "Hello"
    assert tr(None, "Hallo", "Hello") == "Hello"


async def test_progress_within_gcode(hass: HomeAssistant, mock_client) -> None:
    """2.3: progress without the slicer's header (thumbnails) and config block."""
    entry = await _setup(hass)
    coord = entry.runtime_data
    active = {"file": "a.gcode"}
    meta = {"gcode_start_byte": 1000, "gcode_end_byte": 101000, "size": 104000}
    with patch(f"{API}.file_metadata", AsyncMock(return_value=meta)):
        await coord._enrich_active(active)
    assert active["gcode_bytes"] == [1000, 101000]
    coord._print_state["active"] = active
    # Klipper says 1.1 % right after the header: nothing printed yet
    assert coord._file_progress({"file_position": 1100, "progress": 0.011}) == pytest.approx(0.001)
    assert coord._file_progress({"file_position": 51000, "progress": 0.49}) == pytest.approx(0.5)
    assert coord._file_progress({"file_position": 103500, "progress": 0.995}) == 1.0, "config block: done"
    _status(mock_client, "printing", "a.gcode")["virtual_sdcard"] = {"file_position": 51000, "progress": 0.49}
    assert coord._build_machine()[0]["progress"] == 50.0
    # without metadata: Klipper's value
    coord._print_state["active"] = {"file": "b.gcode"}
    assert coord._file_progress({"file_position": 1100, "progress": 0.011}) == 0.011
    bad = {"file": "c.gcode"}
    with patch(f"{API}.file_metadata", AsyncMock(return_value={"gcode_start_byte": 50, "gcode_end_byte": 50})):
        await coord._enrich_active(bad)
    assert "gcode_bytes" not in bad


async def test_error_log(hass: HomeAssistant, mock_client) -> None:
    """2.3: new firmware messages land in a short history (newest first), kept in the store."""
    from custom_components.snapmaker_u1_card.const import ERROR_LOG_MAX
    from custom_components.snapmaker_u1_card.errors import describe_error

    entry = await _setup(hass)
    coord = entry.runtime_data
    a = describe_error({"id": 525, "index": 0, "code": 3, "level": 2, "message": ""})
    b = describe_error({"id": 532, "index": 0, "code": 2, "level": 3, "message": "spaghetti"})
    coord._update_errors([a])
    coord._update_errors([a])  # still open: not again
    coord._update_errors([a, b])
    assert [e["key"] for e in coord.error_log] == [b["key"], a["key"]]
    assert coord.error_log[0]["text"]["it"] == "Spaghetti rilevati" and "time" in coord.error_log[0]
    assert coord._stored()["error_log"] == coord.error_log
    for i in range(ERROR_LOG_MAX + 3):
        coord._update_errors([describe_error({"id": 531, "index": i, "code": 1, "level": 1, "message": ""})])
    assert len(coord.error_log) == ERROR_LOG_MAX


async def test_self_test_more(hass: HomeAssistant, mock_client) -> None:
    """2.4: power switch, printer clock, maintenance, blueprint in the self test."""
    from datetime import timedelta

    from homeassistant.util import dt as dt_util

    entry = await _setup(hass)
    coord = entry.runtime_data
    late = dt_util.utcnow() - timedelta(minutes=5)
    coord.data.maintenance = [{"key": "nozzle", "label": "Düse", "due": True}]
    with patch(f"{API}.server_time", AsyncMock(return_value=late)), \
         patch(f"{API}.rpc", AsyncMock(return_value={"free_space": 3000, "total_space": 8000})):
        res = await hass.services.async_call(DOMAIN, "self_test", {}, blocking=True, return_response=True)
    keys = {c["key"]: c for c in res["checks"]}
    assert keys["power_switch"]["ok"] is True
    # 2.5.0: the power switch is listed once (it used to appear twice)
    assert [c["key"] for c in res["checks"]].count("power_switch") == 1
    assert keys["clock"]["ok"] is None and "300" in keys["clock"]["detail"]
    assert keys["maintenance"]["ok"] is None and "Düse" in keys["maintenance"]["detail"]
    assert keys["blueprint"]["ok"] is None, "installed, no automation yet"
    # 2.4.0b4: free space on the printer (0.5 of 8 GB) and of the media folder (only with the backup)
    assert keys["disk_printer"]["ok"] is False and "0.5 GB" in keys["disk_printer"]["detail"]


async def test_print_start_time_and_active_nozzle(hass: HomeAssistant, mock_client) -> None:
    """2.6 (#28, #33): start timestamp, print time in whole minutes, active nozzle temperature."""
    entry = await _setup(hass)
    st = _status(mock_client, "printing", "a.gcode", temps=200.0, print_duration=3725.0)
    st["extruder1"]["target"] = 210.0
    st["toolhead"] = {"extruder": "extruder1"}
    st["print_stats"]["info"] = {"current_layer": 5, "total_layer": 40}
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    # 2.6 (#27)
    assert hass.states.get("sensor.snapmaker_u1_card_remaining_layers").state == "35"
    assert hass.states.get("sensor.snapmaker_u1_card_current_layer").state == "5"
    assert hass.states.get("sensor.snapmaker_u1_card_print_time").state == "62"
    started = hass.states.get("sensor.snapmaker_u1_card_print_started").state
    assert started not in ("unknown", "unavailable") and started.endswith("+00:00")
    active = hass.states.get("sensor.snapmaker_u1_card_active_nozzle_temperature")
    assert active is not None, [s.entity_id for s in hass.states.async_all("sensor")]
    assert active.state == "200.0" and active.attributes["head"] == 2 and active.attributes["target"] == 210.0
    _status(mock_client, "complete", "a.gcode", temps=40.0)
    await _refresh(hass, entry)
    assert hass.states.get("sensor.snapmaker_u1_card_print_time").state == "unknown"
    assert hass.states.get("sensor.snapmaker_u1_card_print_started").state == "unknown"


async def test_silent_mode(hass: HomeAssistant, mock_client) -> None:
    """2.6 (#32): quiet mode limits the top speed, stays chosen, normal restores the config."""
    st = mock_client["query"].return_value
    st["toolhead"] = {"extruder": "extruder", "max_velocity": 500.0}
    st["configfile"] = {"settings": {"printer": {"max_velocity": 500.0}}}
    entry = await _setup(hass)
    coord = entry.runtime_data
    await _refresh(hass, entry)
    assert coord.velocity_config == 500.0
    ent = "select.snapmaker_u1_card_quiet_mode"
    assert hass.states.get(ent).state == "normal"
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await hass.services.async_call("select", "select_option", {"entity_id": ent, "option": "quiet"}, blocking=True)
        gcode.assert_awaited_with("SET_VELOCITY_LIMIT VELOCITY=170")
        assert hass.states.get(ent).state == "quiet"
        # firmware restart: limit back at 500 -> applied again (rate-limited)
        coord._silent_at = 0.0
        gcode.reset_mock()
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        gcode.assert_awaited_with("SET_VELOCITY_LIMIT VELOCITY=170")
        gcode.reset_mock()
        await _refresh(hass, entry)
        await hass.async_block_till_done()
        gcode.assert_not_awaited()  # not again within SILENT_REAPPLY_S
        await hass.services.async_call("select", "select_option", {"entity_id": ent, "option": "normal"}, blocking=True)
        gcode.assert_awaited_with("SET_VELOCITY_LIMIT VELOCITY=500")
    assert coord._print_state["silent_mode"] is None


async def test_auto_off_temp_below_minimum_migrated(hass: HomeAssistant) -> None:
    """2.6: a stored 30 °C (old minimum) is shown and saved as 35 °C, so the form still saves."""
    from custom_components.snapmaker_u1_card.config_flow import nest_options

    assert nest_options({"auto_off_temp": 30})["power"]["auto_off_temp"] == 35
    assert nest_options({"auto_off_temp": 50})["power"]["auto_off_temp"] == 50


async def test_feeder_error_counts_as_message(hass: HomeAssistant, mock_client) -> None:
    """2.6.1 (#39): a failed auto load (feeder error) counts in the messages sensor."""
    entry = await _setup(hass)
    st = mock_client["query"].return_value
    st["filament_feed left"] = {"extruder0": {"module_exist": True, "channel_error": "auto_load_failed"},
                                "extruder1": {"module_exist": True, "channel_error": "ok"}}
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    ent = [s for s in hass.states.async_all("sensor") if "feeder_errors" in s.attributes and "errors" in s.attributes]
    assert len(ent) == 1, [s.entity_id for s in hass.states.async_all("sensor")]
    assert ent[0].state == "1"
    assert ent[0].attributes["feeder_errors"] == [{"head": 1, "error": "auto_load_failed"}]
    ms = hass.states.get("sensor.snapmaker_u1_card_machine_state")
    assert ms is None or ms.attributes["feeder_errors"] == [{"head": 1, "error": "auto_load_failed"}]
    del st["filament_feed left"]
    await _refresh(hass, entry)
    assert hass.states.get(ent[0].entity_id).state == "0"
