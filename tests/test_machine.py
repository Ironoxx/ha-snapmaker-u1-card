"""Machine controls: flow, bed mesh, top cover, picking/parking heads and the G-code console."""

import contextlib
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.snapmaker_u1_card.machine import (
    move_gcode,
    blocked_while_printing,
    command_word,
    console_lines,
    console_responses,
    filament_batch_gcode,
    filament_gcode,
    flow_gcode,
    mesh_csv,
    mesh_log_add,
    park_gcode,
    parse_bed_mesh,
    parse_flow,
    parse_head_states,
    parse_purifier,
    pick_gcode,
    purifier_gcode,
    purifier_mode_gcode,
)

# Shapes as reported by u1-klipper (bed_mesh.get_status, purifier.get_status, extruder park detector)
MESH = {"profile_name": "default", "mesh_min": [5.0, 5.0], "mesh_max": [265.0, 265.0],
        "probed_matrix": [[0.1, 0.05, -0.02], [0.0, -0.04, -0.1], [0.08, 0.02, -0.06]]}
PURIFIER = {"power_detected": True, "power_det_value": 1.2, "mode": 1, "desired_chamber_temp": 42.0,
            "critical_chamber_temp": 43.0, "inner_fan_work_time": 7200.0, "inner_fan_rpm": 2410.7,
            "exhaust_fan": {"speed": 0.6, "delay": 180, "speed_threshold": 0},
            "inner_fan": {"speed": 0.0, "delay": 180, "speed_threshold": 0}}


# ── Pure helpers ────────────────────────────────────────────────────────────
def test_flow() -> None:
    assert parse_flow({"extrude_factor": 0.95}) == 95.0
    assert parse_flow({"extrude_factor": True}) is None
    assert parse_flow(None) is None
    assert flow_gcode(97.4) == "M221 S97"
    for bad in (49, 151, "x", float("nan")):
        with pytest.raises(ValueError):
            flow_gcode(bad)


def test_bed_mesh() -> None:
    mesh = parse_bed_mesh(MESH)
    assert mesh["rows"] == 3 and mesh["cols"] == 3
    assert mesh["min"] == -0.1 and mesh["max"] == 0.1 and mesh["range"] == 0.2
    assert mesh["profile"] == "default" and mesh["mesh_min"] == [5.0, 5.0]
    # No mesh loaded: Klipper reports [[]]
    assert parse_bed_mesh({"profile_name": "", "probed_matrix": [[]]}) is None
    assert parse_bed_mesh({"probed_matrix": [[0.1, 0.2], [0.1]]}) is None  # not rectangular
    assert parse_bed_mesh({"probed_matrix": [[0.1, None], [0.1, 0.2]]}) is None
    assert parse_bed_mesh(None) is None


def test_mesh_log() -> None:
    """2.7: a measurement = a changed matrix; at most 20, newest first; CSV per point."""
    log: list = []
    mesh = parse_bed_mesh(MESH)
    assert mesh_log_add(log, mesh, "2026-12-16T11:00:00+01:00") and log[0]["first"] is True
    assert not mesh_log_add(log, dict(mesh), "2026-12-16T12:00:00+01:00"), "same mesh again (restart)"
    assert not mesh_log_add(log, None, "x")
    for i in range(25):
        m = parse_bed_mesh({**MESH, "probed_matrix": [[0.1, 0.05, i / 100], [0.0, -0.04, -0.1], [0.08, 0.02, -0.06]]})
        assert mesh_log_add(log, m, f"2026-12-17T10:{i:02d}:00+01:00")
    assert len(log) == 20 and log[0]["at"] == "2026-12-17T10:24:00+01:00" and "first" not in log[0]
    # an older mesh loaded again (saved profile after a boot) is no new measurement
    assert not mesh_log_add(log, dict(log[5]), "2026-12-18T08:00:00+01:00") and len(log) == 20
    csv = mesh_csv(log[:1]).splitlines()
    assert csv[0] == "measured_at,profile,x_index,y_index,x_mm,y_mm,z_mm"
    assert len(csv) == 1 + 9
    assert csv[1] == '2026-12-17T10:24:00+01:00,"default",1,1,5.0,5.0,0.100'
    assert csv[3] == '2026-12-17T10:24:00+01:00,"default",3,1,265.0,5.0,0.240'
    assert csv[-1].endswith(",3,3,265.0,265.0,-0.060")


def test_purifier() -> None:
    p = parse_purifier(PURIFIER)
    assert p == {"present": True, "mode": "cool", "exhaust": 60, "inner": 0, "inner_rpm": 2411,
                 "filter_hours": 2.0, "desired_temp": 42.0}
    absent = parse_purifier({"power_detected": False, "mode": 0, "desired_chamber_temp": 0})
    assert absent["present"] is False and absent["mode"] == "idle" and absent["desired_temp"] is None
    assert parse_purifier(None) is None and parse_purifier({}) is None
    assert purifier_gcode("exhaust", 60) == "SET_PURIFIER FAN=exhaust SPEED=0.60"
    with pytest.raises(ValueError):
        purifier_gcode("cavity", 50)
    with pytest.raises(ValueError):
        purifier_gcode("inner", 101)


def test_heads() -> None:
    status = {"extruder": {"state": "PARKED"}, "extruder1": {"state": "ACTIVATE"},
              "extruder2": {"state": "UNKNOWN"}, "extruder3": {}}
    assert parse_head_states(status) == ["parked", "active", "unknown", None]
    assert pick_gcode(2) == "T2 A0"  # A0: physical head, no filament mapping; classic command, no "="
    assert park_gcode(0) == "PARK_EXTRUDER" and park_gcode(3) == "PARK_EXTRUDER3"
    with pytest.raises(ValueError):
        pick_gcode(4)
    # same steps as the firmware's own unload after a print (SM_PRINT_END_AUTO_UNLOAD_FILAMENT)
    assert filament_gcode(1, "unload") == ["AUTO_FEEDING EXTRUDER=1 UNLOAD=1 STAGE=prepare",
                                           "AUTO_FEEDING EXTRUDER=1 UNLOAD=1 STAGE=doing"]
    assert filament_gcode(3, "load") == ["AUTO_FEEDING EXTRUDER=3 LOAD=1"]
    for bad in ((4, "load"), (0, "purge")):
        with pytest.raises(ValueError):
            filament_gcode(*bad)


def test_console_rules() -> None:
    assert console_lines("  M221 S95 \n; comment\n\nSET_FAN_SPEED FAN=cavity_fan SPEED=0.5") == [
        "M221 S95", "SET_FAN_SPEED FAN=cavity_fan SPEED=0.5"]
    for bad in ("", "  \n; only a comment", "G1 X1\n" * 21, "M117 " + "x" * 2000):
        with pytest.raises(ValueError):
            console_lines(bad)
    assert command_word("set_fan_speed FAN=x") == "SET_FAN_SPEED"
    assert command_word("M104 T1 S200") == "M104"
    # During a print: tuning and queries yes, motion/homing/heads no
    ok = ["M104 T0 S215", "M221 S98", "SET_GCODE_OFFSET Z_ADJUST=-0.02", "GET_POSITION", "QUERY_PARK_STA NAME=e0"]
    assert blocked_while_printing(ok) == []
    assert blocked_while_printing(["G28", "G1 X10", "T1 A0", "PARK_EXTRUDER", "G28"]) == [
        "G28", "G1", "T1", "PARK_EXTRUDER"]


def test_console_responses() -> None:
    store = [
        {"type": "command", "message": "M115", "time": 1},
        {"type": "response", "message": "old", "time": 1},
        {"type": "command", "message": "M105\nM114", "time": 2},
        {"type": "command", "message": "M105\nM114", "time": 2},
        {"type": "response", "message": "ok T:21.0", "time": 2},
        {"type": "response", "message": "X:0 Y:0", "time": 2},
        {"type": "command", "message": "G28", "time": 3},  # someone else
        {"type": "response", "message": "not ours", "time": 3},
    ]
    assert console_responses(store, "M105\nM114") == ["ok T:21.0", "X:0 Y:0"]
    assert console_responses(store, "M999") == []
    assert console_responses(None, "M105") == []


# ── In Home Assistant ───────────────────────────────────────────────────────
pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError  # noqa: E402

from tests.test_init import API, DOMAIN, mock_client  # noqa: E402, F401
from tests.test_power import _refresh, _setup, _status, auto_enable, notifications  # noqa: E402, F401


def _machine(mock_client, purifier=None) -> dict:
    st = mock_client["query"].return_value
    st["gcode_move"] = {"extrude_factor": 1.0}
    st["bed_mesh"] = MESH
    st["extruder"]["state"] = "ACTIVATE"
    for n in ("extruder1", "extruder2", "extruder3"):
        st[n]["state"] = "PARKED"
    if purifier is not None:
        st["purifier"] = purifier
    return st


async def test_flow_and_mesh_entities(hass: HomeAssistant, hass_client, mock_client, notifications) -> None:
    _machine(mock_client)
    entry = await _setup(hass)
    flow = hass.states.get("number.snapmaker_u1_card_flow")
    assert flow.state == "100.0"
    mesh = hass.states.get("sensor.snapmaker_u1_card_bed_mesh_spread")
    assert float(mesh.state) == 0.2 and mesh.attributes["cols"] == 3
    # 2.7: date/time of the measurement, history and download as CSV/JSON
    assert mesh.attributes["measured_at"] and mesh.attributes["measured_first"] is True
    assert len(mesh.attributes["history"]) == 1
    client = await hass_client()
    resp = await client.get(f"/api/{DOMAIN}/mesh/{entry.entry_id}/csv")
    assert resp.status == 200 and resp.headers["Content-Disposition"].startswith('attachment; filename="u1-bed-mesh-')
    assert (await resp.text()).startswith("measured_at,profile,")
    resp = await client.get(f"/api/{DOMAIN}/mesh/{entry.entry_id}/json")
    body = await resp.json()
    assert body["unit"] == "mm" and body["measurements"][0]["matrix"][0] == [0.1, 0.05, -0.02]
    assert (await client.get(f"/api/{DOMAIN}/mesh/{entry.entry_id}/xml")).status == 404
    # a new mesh is a new measurement (and is saved)
    st = mock_client["query"].return_value
    st["bed_mesh"] = {**MESH, "probed_matrix": [[0.0, 0.0, 0.0], [0.0, 0.01, 0.0], [0.0, 0.0, 0.02]]}
    await _refresh(hass, entry)
    mesh = hass.states.get("sensor.snapmaker_u1_card_bed_mesh_spread")
    assert len(mesh.attributes["history"]) == 2 and "measured_first" not in mesh.attributes
    assert entry.runtime_data._stored()["mesh_log"][0]["range"] == 0.02
    fil = hass.states.get("sensor.snapmaker_u1_card_filaments")
    assert fil.attributes["head_states"] == ["active", "parked", "parked", "parked"]
    # No cover plugged in: no top cover entities at all
    assert hass.states.get("sensor.snapmaker_u1_card_top_cover") is None

    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        _status(mock_client, "printing", "a.gcode")  # flow is meant for running prints
        await _refresh(hass, entry)
        await hass.services.async_call("number", "set_value",
                                       {"entity_id": "number.snapmaker_u1_card_flow", "value": 95}, blocking=True)
        gcode.assert_awaited_with("M221 S95")


async def test_top_cover_added_when_detected(hass: HomeAssistant, mock_client, notifications) -> None:
    st = _machine(mock_client, {**PURIFIER, "power_detected": False})
    entry = await _setup(hass)
    assert hass.states.get("sensor.snapmaker_u1_card_top_cover") is None
    st["purifier"] = PURIFIER
    await _refresh(hass, entry)
    cover = hass.states.get("sensor.snapmaker_u1_card_top_cover")
    assert cover.state == "cool" and cover.attributes["filter_hours"] == 2.0
    assert hass.states.get("number.snapmaker_u1_card_top_cover_exhaust_fan").state == "60"
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await hass.services.async_call("number", "set_value",
                                       {"entity_id": "number.snapmaker_u1_card_top_cover_circulation_fan",
                                        "value": 40}, blocking=True)
        gcode.assert_awaited_with("SET_PURIFIER FAN=inner SPEED=0.40")
    # Cover unplugged: entities stay, but unavailable
    st["purifier"] = {**PURIFIER, "power_detected": False}
    await _refresh(hass, entry)
    assert hass.states.get("sensor.snapmaker_u1_card_top_cover").state == "unavailable"


def test_purifier_mode_gcode() -> None:
    assert purifier_mode_gcode("idle", 50) == "SET_PURIFIER_MODE MODE=0"
    assert purifier_mode_gcode("cool") == "SET_PURIFIER_MODE MODE=1"
    assert purifier_mode_gcode("preheat", 45.4) == "SET_PURIFIER_MODE MODE=2 DESIRE_TEMP=45"
    assert purifier_mode_gcode("hot", 60) == "SET_PURIFIER_MODE MODE=3 DESIRE_TEMP=60"
    for bad in (("boost", None), ("hot", 90), ("hot", "x"), ("cool", float("nan"))):
        with pytest.raises(ValueError):
            purifier_mode_gcode(*bad)


async def test_top_cover_mode_and_chamber_ready(hass: HomeAssistant, mock_client, notifications) -> None:
    """Mode select and chamber target; push once the chamber is warm (top cover in preheat)."""
    st = _machine(mock_client, PURIFIER)
    st["temperature_sensor cavity"] = {"temperature": 30.0}
    mock_client["objects"].return_value = [*mock_client["objects"].return_value, "temperature_sensor cavity"]
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"],
                         notify_events=["complete", "chamber_ready"])
    coord = entry.runtime_data
    coord._objects = mock_client["objects"].return_value
    await _refresh(hass, entry)
    mode = hass.states.get("select.snapmaker_u1_card_top_cover_mode")
    assert mode.state == "cool" and "preheat" in mode.attributes["options"]
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await hass.services.async_call("select", "select_option", {"entity_id": mode.entity_id, "option": "preheat"},
                                       blocking=True)
        gcode.assert_awaited_with("SET_PURIFIER_MODE MODE=2 DESIRE_TEMP=42")  # keeps the current target
        target = hass.states.get("number.snapmaker_u1_card_top_cover_chamber_target")
        await hass.services.async_call("number", "set_value", {"entity_id": target.entity_id, "value": 50},
                                       blocking=True)
        gcode.assert_awaited_with("SET_PURIFIER_MODE MODE=1 DESIRE_TEMP=50")
    # preheating to 45 °C: cold first, then warm -> one push
    st["purifier"] = {**PURIFIER, "mode": 2, "desired_chamber_temp": 45.0}
    await _refresh(hass, entry)
    st["temperature_sensor cavity"] = {"temperature": 44.5}
    await _refresh(hass, entry)
    await _refresh(hass, entry)
    sent = [c for c in notifications if "Kammer" in c.data["title"] or "Chamber" in c.data["title"]]
    assert len(sent) == 1 and "45" in sent[0].data["message"]


async def test_tool_change(hass: HomeAssistant, mock_client, notifications) -> None:
    _machine(mock_client)
    entry = await _setup(hass)
    coord = entry.runtime_data
    with patch(f"{API}.gcode", AsyncMock()) as gcode, \
         patch.object(type(coord), "_head_state", AsyncMock(side_effect=["active", "parked", "parked"])):
        await hass.services.async_call(DOMAIN, "tool_change", {"head": 3}, blocking=True)
        assert gcode.await_args.args[0] == "T2 A0"
        assert gcode.await_args.kwargs["timeout"] >= 120
        await hass.services.async_call(DOMAIN, "tool_change", {"head": 1, "action": "park"}, blocking=True)
        assert gcode.await_args.args[0] == "PARK_EXTRUDER"  # head 1 is on the carriage
        # 2.2: checked afterwards – head still in the dock -> error instead of silent success
        with pytest.raises(HomeAssistantError, match="not picked|nicht aufgenommen"):
            await hass.services.async_call(DOMAIN, "tool_change", {"head": 2}, blocking=True)
        _status(mock_client, "printing", "a.gcode")
        await _refresh(hass, entry)
        calls = gcode.await_count
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(DOMAIN, "tool_change", {"head": 2}, blocking=True)
        assert gcode.await_count == calls


async def test_filament(hass: HomeAssistant, mock_client, notifications) -> None:
    _machine(mock_client)
    entry = await _setup(hass)
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        await hass.services.async_call(DOMAIN, "filament", {"head": 2, "action": "unload"}, blocking=True)
        assert [c.args[0] for c in gcode.await_args_list] == [
            "AUTO_FEEDING EXTRUDER=1 UNLOAD=1 STAGE=prepare", "AUTO_FEEDING EXTRUDER=1 UNLOAD=1 STAGE=doing"]
        assert all(c.kwargs["timeout"] >= 300 for c in gcode.await_args_list), "heating takes minutes"
        await hass.services.async_call(DOMAIN, "filament", {"head": 4, "action": "load"}, blocking=True)
        assert gcode.await_args.args[0] == "AUTO_FEEDING EXTRUDER=3 LOAD=1"
        _status(mock_client, "printing", "a.gcode")
        await _refresh(hass, entry)
        calls = gcode.await_count
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(DOMAIN, "filament", {"head": 1, "action": "unload"}, blocking=True)
        assert gcode.await_count == calls


async def test_filament_checks_before_and_after(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.2: load/unload only when it can work, and the result is checked."""
    _machine(mock_client)
    entry = await _setup(hass)
    coord = entry.runtime_data
    loaded = {"module": True, "at_feeder": True, "auto": True, "state": "load_finish", "error": "ok", "in_head": True}
    empty = {"module": True, "at_feeder": False, "auto": True, "state": "wait_insert", "error": "ok", "in_head": False}
    coord.data.machine = {**coord.data.machine, "filament_feed": {"0": loaded, "1": empty}}
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        with pytest.raises(ServiceValidationError, match="already filament|schon Filament"):
            await hass.services.async_call(DOMAIN, "filament", {"head": 1, "action": "load"}, blocking=True)
        with pytest.raises(ServiceValidationError, match="no filament in the head|kein Filament"):
            await hass.services.async_call(DOMAIN, "filament", {"head": 2, "action": "unload"}, blocking=True)
        with pytest.raises(ServiceValidationError, match="no filament at the feeder|kein Filament"):
            await hass.services.async_call(DOMAIN, "filament", {"head": 2, "action": "load"}, blocking=True)
        gcode.assert_not_awaited()
        # unload sent, but the sensor still sees filament -> error
        with patch.object(type(coord), "_feed_now", AsyncMock(return_value={**loaded})), \
             pytest.raises(HomeAssistantError, match="still in the head|noch im Kopf"):
            await hass.services.async_call(DOMAIN, "filament", {"head": 1, "action": "unload"}, blocking=True)
        assert gcode.await_count == 2
        with patch.object(type(coord), "_feed_now", AsyncMock(return_value={**empty})):
            await hass.services.async_call(DOMAIN, "filament", {"head": 1, "action": "unload"}, blocking=True)
        # 2.7.0b6: still at the head sensor, but the firmware says it is done
        with patch.object(type(coord), "_feed_now", AsyncMock(return_value={**loaded, "state": "unload_finish"})):
            await hass.services.async_call(DOMAIN, "filament", {"head": 1, "action": "unload"}, blocking=True)


LOADED = {"module": True, "at_feeder": True, "auto": True, "state": "load_finish", "error": "ok", "in_head": True}
# 2.7.0b6: what a real U1 reports after unloading – the filament is still at the head sensor
UNLOADED = {**LOADED, "state": "unload_finish"}
EMPTY = {"module": True, "at_feeder": True, "auto": True, "state": "preload_finish", "error": "ok", "in_head": False}


def _feeds(coord, mock_client, feeds, soft=()):
    """Feeder state per head and the heads with soft filament."""
    coord.data.machine = {**coord.data.machine, "filament_feed": {str(i): f for i, f in enumerate(feeds)}}
    coord.data.slots = [{**s, "soft": s["index"] in soft} for s in coord.data.slots]


def test_filament_batch_gcode() -> None:
    assert filament_batch_gcode(0, 2, "unload") == "AUTO_FEEDING_BATCH ACTION=DOING EXTRUDER=0 NEXT_EXTRUDER=2 UNLOAD=1"
    assert filament_batch_gcode(3, None, "load") == "AUTO_FEEDING_BATCH ACTION=DOING EXTRUDER=3 LOAD=1"
    for bad in ((4, None, "load"), (0, 7, "load"), (0, None, "eject")):
        with pytest.raises(ValueError):
            filament_batch_gcode(*bad)


async def test_filament_several_heads(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7: several heads with the firmware's own macro; TPU and empty heads are skipped."""
    _machine(mock_client)
    entry = await _setup(hass)
    coord = entry.runtime_data
    coord._objects = ["gcode_macro AUTO_FEEDING_BATCH"]
    _feeds(coord, mock_client, [LOADED, LOADED, EMPTY, LOADED], soft=(1,))
    states = []

    async def send(script, timeout=30):
        states.append((script, [h["state"] for h in coord.filament_job["heads"]]))

    with patch(f"{API}.gcode", AsyncMock(side_effect=send)), \
         patch.object(type(coord), "async_request_refresh", AsyncMock()), \
         patch.object(type(coord), "_feed_now", AsyncMock(return_value=UNLOADED)):
        await hass.services.async_call(DOMAIN, "filament", {"heads": [4, 1, 2, 3, 1], "action": "unload"}, blocking=True)
    assert [s for s, _ in states] == [
        "AUTO_FEEDING_BATCH ACTION=START",
        "AUTO_FEEDING_BATCH ACTION=DOING EXTRUDER=0 NEXT_EXTRUDER=3 UNLOAD=1",
        "AUTO_FEEDING_BATCH ACTION=DOING EXTRUDER=3 UNLOAD=1",
        "AUTO_FEEDING_BATCH ACTION=END"]
    assert states[1][1] == ["running", "skipped", "skipped", "waiting"]
    assert states[2][1] == ["done", "skipped", "skipped", "running"]
    job = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["filament_job"]
    assert [h["state"] for h in job["heads"]] == ["done", "skipped", "skipped", "done"]
    assert [h["reason"] for h in job["heads"]] == [None, "soft", "empty", None]
    assert job["running"] is False and job["error"] is None
    assert not coord._print_state.get("filament_batch") and not coord.filament_running


async def test_filament_batch_ends_after_an_error(hass: HomeAssistant, mock_client, notifications) -> None:
    """An error stops the batch, but the firmware's batch is always closed (it blocks prints otherwise)."""
    from custom_components.snapmaker_u1_card.api import MoonrakerError
    _machine(mock_client)
    entry = await _setup(hass)
    coord = entry.runtime_data
    coord._objects = ["gcode_macro AUTO_FEEDING_BATCH"]
    _feeds(coord, mock_client, [EMPTY] * 4)
    sent, fail = [], {"DOING", "END"}

    async def send(script, timeout=30):
        sent.append(script)
        if any(f"ACTION={f}" in script for f in fail):
            raise MoonrakerError("no")

    with patch(f"{API}.gcode", AsyncMock(side_effect=send)):
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(DOMAIN, "filament", {"heads": [1, 2], "action": "load"}, blocking=True)
        assert sent[-1] == "AUTO_FEEDING_BATCH ACTION=END" and sum("DOING" in s for s in sent) == 1
        assert [h["state"] for h in coord.filament_job["heads"]] == ["error", "stopped"]
        # the end got lost: again with the next poll, then never more
        assert coord._print_state["filament_batch"] is True
        fail.clear()
        sent.clear()
        coord.data.machine = {**coord.data.machine, "machine_state": "auto_unload"}
        await coord._check_open_batch()
        assert sent == [], "not while the printer is still working on a head"
        await _refresh(hass, entry)
        await _refresh(hass, entry)
        assert sent == ["AUTO_FEEDING_BATCH ACTION=END"]


async def test_filament_batch_stop_and_locks(hass: HomeAssistant, mock_client, notifications) -> None:
    """Stop after the current head; nothing else in between; goes on when the caller is gone."""
    import asyncio
    _machine(mock_client)
    entry = await _setup(hass)
    coord = entry.runtime_data
    coord._objects = []  # older firmware without the macro: one by one
    _feeds(coord, mock_client, [LOADED] * 4)
    go, sent = asyncio.Event(), []

    async def send(script, timeout=30):
        sent.append(script)
        await go.wait()

    with patch(f"{API}.gcode", AsyncMock(side_effect=send)), \
         patch.object(type(coord), "async_request_refresh", AsyncMock()), \
         patch.object(type(coord), "_feed_now", AsyncMock(return_value=EMPTY)):
        with pytest.raises(HomeAssistantError, match="right now|gerade kein"):
            await hass.services.async_call(DOMAIN, "filament", {"action": "stop"}, blocking=True)
        call = hass.async_create_task(coord.async_filament_batch([0, 1, 2], "unload"))
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        assert coord.filament_running
        for data in ({"head": 4, "action": "unload"}, {"heads": [4], "action": "unload"}):
            with pytest.raises(HomeAssistantError, match="already being|schon Filament"):
                await hass.services.async_call(DOMAIN, "filament", data, blocking=True)
        call.cancel()  # card closed
        await asyncio.sleep(0)
        assert coord.filament_running, "goes on"
        await hass.services.async_call(DOMAIN, "filament", {"action": "stop"}, blocking=True)
        go.set()
        await asyncio.wait([coord._filament_task])
    assert sent == ["AUTO_FEEDING EXTRUDER=0 UNLOAD=1 STAGE=prepare", "AUTO_FEEDING EXTRUDER=0 UNLOAD=1 STAGE=doing"]
    assert [h["state"] for h in coord.filament_job["heads"]] == ["done", "stopped", "stopped"]


async def test_filament_batch_unloaded(hass: HomeAssistant, mock_client, notifications) -> None:
    """Integration reloaded in the middle: the end is still sent."""
    import asyncio
    _machine(mock_client)
    entry = await _setup(hass)
    coord = entry.runtime_data
    coord._objects = ["gcode_macro AUTO_FEEDING_BATCH"]
    _feeds(coord, mock_client, [LOADED] * 4)
    sent = []

    async def send(script, timeout=30):
        sent.append(script)
        if "DOING" in script:
            await asyncio.sleep(3600)

    with patch(f"{API}.gcode", AsyncMock(side_effect=send)), \
         patch.object(type(coord), "async_request_refresh", AsyncMock()):
        call = hass.async_create_task(coord.async_filament_batch([0, 1], "unload"))
        for _ in range(5):
            await asyncio.sleep(0)
        assert "DOING" in sent[-1]
        assert await hass.config_entries.async_unload(entry.entry_id)
        assert sent[-1] == "AUTO_FEEDING_BATCH ACTION=END"
        assert [h["state"] for h in coord.filament_job["heads"]] == ["error", "stopped"]
        with contextlib.suppress(asyncio.CancelledError):
            await call


async def test_soft_filament_is_not_unloaded(hass: HomeAssistant, mock_client, notifications) -> None:
    """TPU: the display does not offer it, the firmware would not refuse – the integration does."""
    _machine(mock_client)["print_task_config"] = {**mock_client["query"].return_value["print_task_config"],
                                                  "filament_soft": [True, False, False, False]}
    entry = await _setup(hass)
    coord = entry.runtime_data
    assert [s["soft"] for s in coord.data.slots] == [True, False, False, False]
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        for data in ({"head": 1}, {"heads": [1]}):
            with pytest.raises(ServiceValidationError, match="TPU"):
                await hass.services.async_call(DOMAIN, "filament", {**data, "action": "unload"}, blocking=True)
        gcode.assert_not_awaited()
        await hass.services.async_call(DOMAIN, "filament", {"head": 1, "action": "load"}, blocking=True)
        with pytest.raises(ServiceValidationError):
            await hass.services.async_call(DOMAIN, "filament", {"action": "load"}, blocking=True)


async def test_send_gcode(hass: HomeAssistant, mock_client, notifications) -> None:
    _machine(mock_client)
    entry = await _setup(hass)
    store = [{"type": "command", "message": "M105", "time": 1},
             {"type": "response", "message": "ok T0:21.0 /0.0", "time": 1}]
    with patch(f"{API}.gcode", AsyncMock()) as gcode, patch(f"{API}.gcode_store", AsyncMock(return_value=store)):
        result = await hass.services.async_call(DOMAIN, "send_gcode", {"script": "M105"},
                                                blocking=True, return_response=True)
        assert result == {"script": "M105", "ok": True, "error": None, "responses": ["ok T0:21.0 /0.0"]}
        # Firmware refusal is part of the answer
        from custom_components.snapmaker_u1_card.api import MoonrakerError
        gcode.side_effect = MoonrakerError("Unknown command:\"FOO\"")
        result = await hass.services.async_call(DOMAIN, "send_gcode", {"script": "FOO"},
                                                blocking=True, return_response=True)
        assert result["ok"] is False and "FOO" in result["error"]
        gcode.side_effect = None
        # During a print only tuning commands
        _status(mock_client, "printing", "a.gcode")
        await _refresh(hass, entry)
        with pytest.raises(ServiceValidationError, match="G28"):
            await hass.services.async_call(DOMAIN, "send_gcode", {"script": "M221 S95\nG28"},
                                           blocking=True, return_response=True)
        await hass.services.async_call(DOMAIN, "send_gcode", {"script": "M221 S95"},
                                       blocking=True, return_response=True)
        gcode.assert_awaited_with("M221 S95", timeout=180)


# ── Nozzles (1.6.0b4) ───────────────────────────────────────────────────────
def test_nozzles() -> None:
    from custom_components.snapmaker_u1_card.machine import parse_nozzles
    status = {"extruder": {"nozzle_diameter": 0.4, "nozzle_volume_type": "standard"},
              "extruder1": {"nozzle_diameter": 0.6, "nozzle_volume_type": "high_flow"},
              "extruder2": {"nozzle_diameter": 0.0}, "extruder3": {}}
    heads = parse_nozzles(status)
    assert heads == [{"diameter": 0.4, "type": "standard"}, {"diameter": 0.6, "type": "high_flow"}, None, None]


def test_file_nozzle_from_metadata() -> None:
    from custom_components.snapmaker_u1_card.parsing import parse_file_filaments
    fils = parse_file_filaments({"filament_type": "PLA;PETG", "nozzle_diameter_list": [0.4, 0.6]})
    assert [f["nozzle"] for f in fils] == [0.4, 0.6]
    fils = parse_file_filaments({"filament_type": "PLA;PETG", "nozzle_diameter": 0.4})
    assert [f["nozzle"] for f in fils] == [0.4, 0.4]
    assert parse_file_filaments({"filament_type": "PLA"})[0]["nozzle"] is None


async def test_slot_nozzle_attribute(hass: HomeAssistant, mock_client, notifications) -> None:
    st = _machine(mock_client)
    st["extruder"]["nozzle_diameter"] = 0.4
    st["extruder"]["nozzle_volume_type"] = "standard"
    await _setup(hass)
    slots = hass.states.get("sensor.snapmaker_u1_card_filaments").attributes["slots"]
    assert slots[0]["nozzle"] == {"diameter": 0.4, "type": "standard"}
    assert slots[1]["nozzle"] is None


# ── Maintenance push (1.6.0b4) ──────────────────────────────────────────────
async def test_maintenance_due_push(hass: HomeAssistant, mock_client, notifications) -> None:
    import time as _t
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["maintenance"])
    coord = entry.runtime_data
    # Pretend the monthly items were last done 40 days ago
    for key in ("rails", "belts", "carbon_rods"):
        coord.maintenance.done[key] = {"hours": 0.0, "at": _t.time() - 40 * 86400}
    await _refresh(hass, entry)
    await hass.async_block_till_done()
    maint = [c for c in notifications if "Wartung" in c.data["title"] or "Maintenance" in c.data["title"]]
    assert len(maint) == 1
    assert "X-Carbonstangen" in maint[0].data["message"] or "carbon" in maint[0].data["message"]
    assert "image" not in maint[0].data["data"]
    # 2.5.0b2: button "Guide" opens Snapmaker's maintenance guide (companion app URI action)
    act = maint[0].data["data"]["actions"][0]
    assert act["action"] == "URI" and act["uri"].endswith("/snapmaker_u1/troubleshooting/Core_Components_Maintenance_Guide")
    assert "wiki.snapmaker.com/en/" in act["uri"]
    # Not again on the next poll
    await _refresh(hass, entry)
    await hass.async_block_till_done()
    assert len([c for c in notifications if "Wartung" in c.data["title"] or "Maintenance" in c.data["title"]]) == 1
    # Done -> may notify again later
    await hass.services.async_call(DOMAIN, "maintenance_done", {"item": "rails"}, blocking=True)
    await _refresh(hass, entry)
    assert "rails" not in coord._maint_notified


# ── Chamber heater (1.6.0b4) ────────────────────────────────────────────────
def test_chamber_helpers() -> None:
    from custom_components.snapmaker_u1_card.machine import (
        chamber_filter_gcode, chamber_gcode, find_chamber_heater, parse_chamber)
    assert find_chamber_heater(["extruder", "heater_bed"]) is None
    db = find_chamber_heater(["heater_generic dragonbreath", "output_pin dragonbreath_filter"])
    assert db["name"] == "dragonbreath" and db["filter"] == "dragonbreath_filter" and db["max"] == 75
    pb = find_chamber_heater(["heater_generic panda_breath"])
    assert pb["name"] == "panda_breath" and pb["filter"] is None and pb["min"] == 15
    status = {"heater_generic dragonbreath": {"temperature": 41.27, "target": 50.0, "power": 0.62},
              "output_pin dragonbreath_filter": {"value": 1.0}}
    assert parse_chamber(status, db) == {"name": "dragonbreath", "label": "DragonBreath", "min": 0, "max": 75,
                                         "temperature": 41.3, "target": 50.0, "power": 62, "filter": True}
    assert chamber_gcode(db, 55) == "SET_HEATER_TEMPERATURE HEATER=dragonbreath TARGET=55"
    assert chamber_gcode(pb, 0) == "SET_HEATER_TEMPERATURE HEATER=panda_breath TARGET=0"
    for bad in (10, 90, -1):  # Panda Breath: 0 or 15-80
        with pytest.raises(ValueError):
            chamber_gcode(pb, bad)
    assert chamber_filter_gcode(db, True) == "SET_PIN PIN=dragonbreath_filter VALUE=1"
    with pytest.raises(ValueError):
        chamber_filter_gcode(pb, True)


async def test_chamber_entities(hass: HomeAssistant, mock_client, notifications) -> None:
    mock_client["objects"].return_value = ["print_task_config", "heater_generic dragonbreath",
                                           "output_pin dragonbreath_filter"]
    st = mock_client["query"].return_value
    st["heater_generic dragonbreath"] = {"temperature": 38.0, "target": 0.0, "power": 0.0}
    st["output_pin dragonbreath_filter"] = {"value": 0.0}
    entry = await _setup(hass)
    await _refresh(hass, entry)
    assert hass.states.get("sensor.snapmaker_u1_card_chamber_heater").state == "38.0"
    assert hass.states.get("switch.snapmaker_u1_card_chamber_heater_filter").state == "off"
    target = hass.states.get("number.snapmaker_u1_card_chamber_heater_target")
    assert target.state == "0.0" and target.attributes["max"] == 75
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        _status(mock_client, "printing", "abs.gcode")  # allowed during a print
        await _refresh(hass, entry)
        await hass.services.async_call("number", "set_value", {"entity_id": target.entity_id, "value": 55},
                                       blocking=True)
        gcode.assert_awaited_with("SET_HEATER_TEMPERATURE HEATER=dragonbreath TARGET=55")
        await hass.services.async_call("switch", "turn_on",
                                       {"entity_id": "switch.snapmaker_u1_card_chamber_heater_filter"}, blocking=True)
        gcode.assert_awaited_with("SET_PIN PIN=dragonbreath_filter VALUE=1")


async def test_chamber_limits_from_the_printer(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7: Bespok3d's Panda Breath allows 60 °C, paxx12's 80 °C – the printer's configuration decides."""
    from custom_components.snapmaker_u1_card.machine import heater_limits
    assert heater_limits(None) == {} and heater_limits({"heater_generic panda_breath": {"min_temp": 15}}) == {}
    assert heater_limits({"heater_generic panda_breath": {"min_temp": 15.0, "max_temp": 60.0}}) == {"panda_breath": (15, 60)}
    mock_client["objects"].return_value = ["print_task_config", "heater_generic panda_breath"]
    st = mock_client["query"].return_value
    st["heater_generic panda_breath"] = {"temperature": 30.0, "target": 0.0, "power": 0.0}
    st["configfile"] = {"settings": {"printer": {"max_velocity": 500},
                                     "heater_generic panda_breath": {"min_temp": 15.0, "max_temp": 60.0}}}
    entry = await _setup(hass)
    await _refresh(hass, entry)
    target = hass.states.get("number.snapmaker_u1_card_chamber_heater_target")
    assert target.attributes["max"] == 60 and entry.runtime_data.data.chamber["max"] == 60
    with patch(f"{API}.gcode", AsyncMock()) as gcode:
        with pytest.raises(HomeAssistantError, match="15-60"):
            await entry.runtime_data.async_set_chamber(70)
        gcode.assert_not_awaited()


async def test_no_chamber_no_entities(hass: HomeAssistant, mock_client, notifications) -> None:
    await _setup(hass)
    assert hass.states.get("sensor.snapmaker_u1_card_chamber_heater") is None
    assert hass.states.get("number.snapmaker_u1_card_chamber_heater_target") is None


def test_move_gcode() -> None:
    """2.3: hand moves stay over the plate, in their own G-code state."""
    pos = [100.0, 100.0, 5.0, 0.0]
    g = move_gcode(pos, "xyz", "x", 10)
    assert g.splitlines() == ["SAVE_GCODE_STATE NAME=SU1_MOVE", "G90", "G1 X110.00 F6000",
                              "RESTORE_GCODE_STATE NAME=SU1_MOVE"]
    assert "G1 Y270.00" in move_gcode(pos, "xyz", "y", 500), "clamped before the dock zone"
    assert "G1 Z1.00 F600" in move_gcode(pos, "xyz", "z", -50), "1 mm off the plate"
    with pytest.raises(ValueError, match="limit"):
        move_gcode([0.0, 100.0, 5.0], "xyz", "x", -1)
    with pytest.raises(ValueError, match="not_homed"):
        move_gcode(pos, "xy", "z", 1)
    with pytest.raises(ValueError, match="dock"):
        move_gcode([100.0, 300.0, 5.0], "xyz", "x", 1)
    with pytest.raises(ValueError, match="invalid"):
        move_gcode(pos, "xyz", "e", 1)
    # fixed position: first up to 30 mm, then over
    lines = move_gcode(pos, "xyz", preset="center").splitlines()
    assert lines[2:4] == ["G1 Z30.00 F600", "G1 X135.00 Y135.00 F6000"]
    assert "G1 Z" not in move_gcode([10.0, 10.0, 80.0], "xyz", preset="front")
    with pytest.raises(ValueError, match="not_homed"):
        move_gcode(pos, "", preset="front")


async def test_move_service(hass: HomeAssistant, mock_client, notifications) -> None:
    _machine(mock_client)
    entry = await _setup(hass)
    coord = entry.runtime_data
    th = {"toolhead": {"position": [100.0, 100.0, 5.0, 0.0], "homed_axes": "xyz"}}
    with patch(f"{API}.gcode", AsyncMock()) as gcode, \
         patch(f"{API}.query_objects", AsyncMock(return_value=th)):
        await hass.services.async_call(DOMAIN, "move", {"axis": "x", "distance": -10}, blocking=True)
        assert "G1 X90.00 F6000" in gcode.await_args.args[0]
        await hass.services.async_call(DOMAIN, "move", {"position": "front"}, blocking=True)
        assert "G1 X135.00 Y20.00" in gcode.await_args.args[0]
        th["toolhead"]["homed_axes"] = ""
        with pytest.raises(ServiceValidationError, match="Home the axes|Referenzfahrt"):
            await hass.services.async_call(DOMAIN, "move", {"axis": "y", "distance": 1}, blocking=True)
        coord.data.machine = {**coord.data.machine, "machine_state": "bed_leveling"}
        with pytest.raises(ServiceValidationError, match="busy|beschäftigt"):
            await hass.services.async_call(DOMAIN, "move", {"axis": "y", "distance": 1}, blocking=True)


async def test_temperature_entities_stay_calm(hass: HomeAssistant, mock_client) -> None:
    """2.7.1 (#49): the control wobble is not written every second; the card's values stay exact."""
    from custom_components.snapmaker_u1_card import machine_entities as me

    entry = await _setup(hass)
    coord = entry.runtime_data
    writes: list = []
    clock = [1000.0]

    def show(value, target=220):
        coord.data.machine = {**coord.data.machine, "extruder_temperature": value, "extruder_target": target}
        coord.data.active_head = 0
        coord.async_update_listeners()

    entity = me.TemperatureSensor(coord, "extruder")
    active = me.ActiveNozzleSensor(coord)
    entity.async_write_ha_state = lambda: writes.append(entity.native_value)
    active_writes: list = []
    active.async_write_ha_state = lambda: active_writes.append((active.native_value, active.extra_state_attributes["target"]))
    coord.async_add_listener(entity._handle_coordinator_update)
    coord.async_add_listener(active._handle_coordinator_update)
    with patch.object(me.time, "monotonic", lambda: clock[0]):
        for value in (220.0, 220.1, 219.8, 220.3, 220.4):  # wobble within 30 s: one write
            show(value)
            clock[0] += 1
        assert writes == [220.0]
        assert coord.data.machine["extruder_temperature"] == 220.4, "the card's source is exact"
        show(220.5)  # half a degree: at once
        assert writes == [220.0, 220.5]
        show(220.7)
        clock[0] += me.TEMP_REST_S
        show(220.7)  # smaller, but 30 s later
        assert writes == [220.0, 220.5, 220.7]
        for value in (230, 240, 250):  # heating: every step
            clock[0] += 1
            show(value)
        assert writes[-3:] == [230, 240, 250]
        show(None)
        assert writes[-1] is None, "unknown at once"
        show(250.0)
        before = len(active_writes)
        show(250.0, target=0)  # new target: at once, the temperature entity itself has none
        assert len(active_writes) == before + 1 and active_writes[-1] == (250.0, 0)
        coord.data.online = False
        n = len(writes)
        coord.async_update_listeners()
        assert len(writes) == n + 1, "unavailable at once"
