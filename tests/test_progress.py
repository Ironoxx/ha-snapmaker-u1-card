"""1.4.0: remaining time from slicer marks, learning, progress notification budget, result photo timing."""

import time
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.exceptions import HomeAssistantError  # noqa: E402

from pytest_homeassistant_custom_component.common import MockConfigEntry  # noqa: E402

from custom_components.snapmaker_u1_card.coordinator import progress as prog  # noqa: E402
from custom_components.snapmaker_u1_card.layers import (  # noqa: E402
    PRIOR_WEIGHT_S,
    estimate_remaining,
    parse_layers,
    slicer_left,
)
from tests.test_init import API, mock_client  # noqa: E402,F401
from tests.test_power import _refresh, _setup, _status, auto_enable, notifications  # noqa: E402,F401

# Start sequence as layer 0 (SET_PRINT_STATS_INFO), slicer marks M73 R in minutes
GCODE = "\n".join([
    "M73 P0 R10",
    "SET_PRINT_STATS_INFO TOTAL_LAYER=2 CURRENT_LAYER=0",
    "G28", "G1 X10 Y10 Z0.2 F6000", "G1 X60 E5 F1200",
    "M73 P0 R9",
    "SET_PRINT_STATS_INFO TOTAL_LAYER=2 CURRENT_LAYER=1",
    "M83", "G1 X100 Y100 E2 F3000",
    "M73 P50 R5",
    "SET_PRINT_STATS_INFO TOTAL_LAYER=2 CURRENT_LAYER=2",
    "G1 X120 Y100 E2 F3000",
    "M73 P100 R0",
    "PRINT_END",
]) + "\n"


def _meta(tmp_path: Path) -> dict:
    src = tmp_path / "a.gcode"
    src.write_text(GCODE)
    return parse_layers(src, tmp_path / "out.jsonl")


def test_slicer_marks_and_begin(tmp_path) -> None:
    meta = _meta(tmp_path)
    data = GCODE.encode()
    assert meta["begin"] == data.index(b"SET_PRINT_STATS_INFO TOTAL_LAYER=2 CURRENT_LAYER=1")
    assert [v for _, v in meta["slicer"]] == [600, 540, 300, 0]
    mid = (data.index(b"M73 P0 R9") + data.index(b"M73 P50 R5")) // 2
    assert 300 < slicer_left(meta, mid) < 540
    assert slicer_left(meta, 0) == 600 and slicer_left(meta, len(data)) == 0


def test_estimate_uses_slicer_and_measured_speed(tmp_path) -> None:
    meta = _meta(tmp_path)
    data = GCODE.encode()
    begin = meta["begin"]
    at5 = data.index(b"M73 P50 R5")
    # in the start sequence: start time left + slicer time of the print
    s_begin = slicer_left(meta, begin)
    assert estimate_remaining(meta, 10, 60, 600, prep_s=300) == pytest.approx(240 + s_begin)
    assert estimate_remaining(meta, 10, 60, 600) == pytest.approx(s_begin)
    # printing: slicer 540 -> 300 done in 480 s instead of 240 s (half speed)
    done = s_begin - 300
    rem = estimate_remaining(meta, at5, 300 + 2 * done, 600, begin_duration=300)
    f = (PRIOR_WEIGHT_S + 2 * done) / (PRIOR_WEIGHT_S + done)
    assert rem == pytest.approx(300 * f)
    # history factor carries the estimate before measurements count
    assert estimate_remaining(meta, begin, 300, 600, begin_duration=300, factor=0.9) == pytest.approx(s_begin * 0.9)


@pytest.fixture
def gfile():
    async def download_to(self, root, path, target, hass_):
        target.write_text(GCODE)
        return len(GCODE)

    with patch(f"{API}.download_to", download_to):
        yield


async def test_begin_is_recorded_and_learned(hass: HomeAssistant, mock_client, notifications, gfile) -> None:
    entry = await _setup(hass)
    coord = entry.runtime_data
    data = GCODE.encode()
    st = _status(mock_client, "printing", "sub/new.gcode", print_duration=200)
    st["virtual_sdcard"] = {"file_position": 10, "progress": 0.0}
    await _refresh(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    await _refresh(hass, entry)
    assert "begin_s" not in coord._print_state["active"]
    # 2.7: phases of the start sequence (machine_state.action), 100 s each between two polls
    for code in (257, 256, 320, 321, 134):
        st["machine_state_manager"] = {"main_state": 1, "action_code": code}
        await _refresh(hass, entry)
        coord._prep_tick = (coord._prep_tick[0] - 100, *coord._prep_tick[1:])
    st = _status(mock_client, "printing", "sub/new.gcode", print_duration=300)
    st["virtual_sdcard"] = {"file_position": coord.layer_view["meta"]["begin"] + 1, "progress": 0.1}
    await _refresh(hass, entry)
    active = coord._print_state["active"]
    s_print = active["slicer_print_s"]
    assert active["begin_s"] == 300 and 300 < s_print <= 540
    # finished: start time and speed factor go into the history
    st = _status(mock_client, "printing", "sub/new.gcode", print_duration=300 + 0.9 * s_print)
    st["virtual_sdcard"] = {"file_position": len(data) - 5, "progress": 0.99}
    await _refresh(hass, entry)
    _status(mock_client, "complete", "sub/new.gcode", print_duration=300 + 0.9 * s_print)
    await _refresh(hass, entry)
    last = coord._history()[0]
    assert last["prep_s"] == 300 and last["speed_factor"] == pytest.approx(0.9, abs=0.002)
    assert coord._speed_prior() == (pytest.approx(0.9, abs=0.002), 300)
    ph = last["prep_phases"]
    assert ph["leveling"] == pytest.approx(200, abs=1) and ph["flow"] == pytest.approx(200, abs=1)
    assert sorted(ph["flow_heads"]) == [0, 1]
    model = coord.start_model()
    assert model["leveling_s"] == 200 and model["flow_head_s"] == 100
    assert model["base_s"] == 0 and model["factor"] == pytest.approx(0.9, abs=0.002)
    assert model["learned"] == {"base_s": True, "leveling_s": True, "flow_head_s": True}
    files = next(s for s in hass.states.async_all("sensor") if "start_model" in s.attributes)
    assert files.attributes["start_model"]["leveling_s"] == 200


# ── Progress notification ───────────────────────────────────────────────────
def _live(calls):
    return [c for c in calls if (c.data.get("data") or {}).get("tag", "").startswith("snapmaker_u1_card_live")]


async def test_progress_notification_budget(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], live_notify_budget=3)
    coord = entry.runtime_data
    sw = next(s.entity_id for s in hass.states.async_all("switch") if s.entity_id.endswith("live_notify")
              or "fortschritt" in s.entity_id or "progress" in s.entity_id)
    assert hass.states.get(sw).state == "off"
    await hass.services.async_call("switch", "turn_on", {"entity_id": sw}, blocking=True)
    assert coord.live_notify_on

    # the coordinator's own polls see the same print (no stray "print over")
    _status(mock_client, "printing", "a.gcode", print_duration=100)
    await _refresh(hass, entry)
    active = coord._print_state["active"]
    active["begin_s"] = 100
    active["name"] = "Teil"
    clock = [1000.0]
    with patch.object(prog.time, "monotonic", lambda: clock[0]):
        coord._live_tick("printing", active, 0.05, 3600, 3, 100)
        await hass.async_block_till_done()
        first = _live(notifications)
        assert len(first) == 1
        d = first[0].data["data"]
        assert d["progress"] == 5 and d["chronometer"] is True and d["alert_once"] is True
        assert d["importance"] == "low" and d["when"] > time.time()
        # 2.7.1: delivered at once, with normal priority Android held the updates back
        assert d["priority"] == "high" and d["ttl"] == 0
        assert d["group"] == d["tag"], "own group (Android 16 clear bug)"
        # 2.7: removes itself 2 h after the expected end if the clear never arrives
        assert 3600 + prog.LIVE_TIMEOUT_EXTRA_S - 5 <= d["timeout"] <= 3600 + prog.LIVE_TIMEOUT_EXTRA_S
        assert "Schicht 3/100" in first[0].data["message"] or "Layer 3/100" in first[0].data["message"]
        # same step, small drift: nothing
        coord._live_tick("printing", active, 0.08, 3500, 5, 100)
        # new 10 % step but too soon: nothing
        coord._live_tick("printing", active, 0.12, 3300, 9, 100)
        await hass.async_block_till_done()
        assert len(_live(notifications)) == 1
        clock[0] += prog.MIN_GAP_S + 1
        coord._live_tick("printing", active, 0.12, 3300, 9, 100)
        # pause ignores the gap, countdown stops
        coord._live_tick("paused", active, 0.12, 3300, 9, 100)
        await hass.async_block_till_done()
        sent = _live(notifications)
        assert len(sent) == 3 and "chronometer" not in sent[-1].data["data"]
        assert sent[-1].data["data"]["timeout"] == prog.LIVE_TIMEOUT_PAUSED_S
        # budget (3) used up: no further updates today
        clock[0] += prog.MIN_GAP_S + 1
        coord._live_tick("printing", active, 0.5, 1800, 50, 100)
        await hass.async_block_till_done()
        assert len(_live(notifications)) == 3
        assert hass.states.get(sw).attributes.get("sent_today") in (3, None) or coord.live_sent_today() == 3
        # print over: the notification is removed (outside the budget)
        coord._live_tick("standby", None, None, None, None, None)
        await hass.async_block_till_done()
        clears = [c for c in _live(notifications) if c.data["message"] == "clear_notification"]
        assert len(clears) == 1
        # 2.7: delivered at once (Doze held the normal-priority clear back)
        assert clears[0].data["data"]["priority"] == "high" and clears[0].data["data"]["ttl"] == 0
        # 2.7.0b4: before that, a plain one with the same tag takes its place and expires by itself
        end = _live(notifications)[-2].data
        assert _live(notifications)[-1] is clears[0]
        assert end["data"]["tag"] == clears[0].data["data"]["tag"] and end["data"]["timeout"] == prog.LIVE_END_TIMEOUT_S
        assert end["title"] == "Teil" and end["data"]["priority"] == "high"
        assert not {"live_update", "chronometer", "when", "progress", "group", "image", "sticky"} & set(end["data"])


async def test_progress_notification_clear_after_failed_push(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7.0b4: a failed replacement does not keep the clear from being sent, and nothing is raised."""
    entry = await _setup(hass)
    seen = []

    async def broken(call):
        seen.append(call.data["message"])
        if len(seen) == 1:
            raise RuntimeError("relay away")
    hass.services.async_register("notify", "kaputt", broken)
    await entry.runtime_data._live_remove("kaputt", {"message": "a"}, {"message": "b"})
    assert seen == ["a", "b"]


async def test_progress_notification_local_push(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7: phones on the local push channel get every percent, once a minute, outside the budget."""
    MockConfigEntry(domain="mobile_app", data={"device_name": "Handy", "webhook_id": "W1", "os_name": "Android"}).add_to_hass(hass)
    MockConfigEntry(domain="mobile_app", data={"device_name": "Tablet", "webhook_id": "W2", "os_name": "Android"}).add_to_hass(hass)
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy", "notify.mobile_app_tablet"],
                         live_notify_budget=10, live_notify_local=True)
    coord = entry.runtime_data

    async def tablet(call):
        notifications.append(call)
    hass.services.async_register("notify", "mobile_app_tablet", tablet)
    await coord.async_set_live_notify(True)
    hass.data.setdefault("mobile_app", {})["push_channel"] = {"W1": object()}  # only the phone is home
    assert coord.live_status()["local"] == ["notify.mobile_app_handy"]
    # the coordinator's own polls see the same print (no stray "print over" in between)
    _status(mock_client, "printing", "a.gcode", print_duration=100)
    await _refresh(hass, entry)
    active = coord._print_state["active"]
    active["begin_s"] = 60
    active["name"] = "Teil"
    clock = [1000.0]
    to = lambda svc: [c for c in _live(notifications)  # noqa: E731
                      if c.service == svc and c.data["message"] != "clear_notification"]
    with patch.object(prog.time, "monotonic", lambda: clock[0]):
        coord._live_tick("printing", active, 0.05, 3600, 3, 100)
        await hass.async_block_till_done()
        assert len(to("mobile_app_handy")) == 1 and len(to("mobile_app_tablet")) == 1
        assert coord.live_sent_today() == 1, "only the relay push counts"
        # +1 %, after a minute: the local phone only
        clock[0] += prog.LOCAL_GAP_S + 1
        coord._live_tick("printing", active, 0.06, 3540, 4, 100)
        await hass.async_block_till_done()
        assert len(to("mobile_app_handy")) == 2 and len(to("mobile_app_tablet")) == 1
        # same percent: nothing; next percent within the minute: nothing
        coord._live_tick("printing", active, 0.065, 3520, 4, 100)
        clock[0] += 10
        coord._live_tick("printing", active, 0.07, 3500, 4, 100)
        await hass.async_block_till_done()
        assert len(to("mobile_app_handy")) == 2
        for i in range(30):  # far beyond MAX_PER_PRINT for the relay: no cap locally
            clock[0] += prog.LOCAL_GAP_S + 1
            coord._live_tick("printing", active, (8 + i) / 100, 3400 - i * 60, 5 + i, 100)
        await hass.async_block_till_done()
        assert len(to("mobile_app_handy")) == 32
        assert coord.live_sent_today() == len(to("mobile_app_tablet")) < 10, "budget counts the relay pushes only"
        assert coord.live_status()["sent_local"] == 32
    # option off (default): the phone is treated like the others
    with patch.object(type(coord), "_live_local_on", lambda self: False):
        assert coord.live_status()["local"] == []


async def test_progress_notification_last_step(hass: HomeAssistant, mock_client, notifications) -> None:
    """2.7.1: one more update at 95 %, also right after the one at 90 %."""
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"])
    coord = entry.runtime_data
    coord.live_notify_on = True
    _status(mock_client, "printing", "a.gcode", print_duration=100)
    await _refresh(hass, entry)
    active = {**coord._print_state["active"], "begin_s": 100, "name": "Teil"}
    clock = [5000.0]
    notifications.clear()
    with patch.object(prog.time, "monotonic", lambda: clock[0]):
        for pct in (85, 89, 90, 93, 95, 97, 99):
            clock[0] += prog.MIN_GAP_S + 1
            coord._live_tick("printing", active, pct / 100, (100 - pct) * 20, pct, 100)
            await hass.async_block_till_done()
    assert [c.data["data"]["progress"] for c in _live(notifications)] == [85, 90, 95]


async def test_progress_notification_waits_for_start_sequence(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"])
    coord = entry.runtime_data
    await coord.async_set_live_notify(True)
    coord._live_tick("printing", {"file": "a", "started": 1.0}, 0.0, 3600, 0, 10)
    await hass.async_block_till_done()
    assert _live(notifications) == []
    await coord.async_set_live_notify(False)
    coord._live_tick("printing", {"file": "a", "started": 1.0, "begin_s": 50}, 0.1, 3600, 1, 10)
    await hass.async_block_till_done()
    assert _live(notifications) == []


# ── Result photo once the head has left the part ────────────────────────────
async def test_photo_waits_for_head(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, camera="camera.cam")
    coord = entry.runtime_data
    positions = iter([[140, 135, 20, 0], [140, 135, 20, 0], [250, 300, 21, 0]])
    calls = []

    async def query(*objects, fields=None):
        calls.append(objects)
        return {"motion_report": {"live_position": next(positions)}}

    saved = AsyncMock()
    with patch.object(coord.client, "query_objects", query), patch.object(type(coord), "_save_photo", saved), \
         patch("custom_components.snapmaker_u1_card.coordinator.notify.EARLY_PHOTO_DELAY_S", 0), \
         patch("custom_components.snapmaker_u1_card.coordinator.notify.asyncio.sleep", AsyncMock()):
        await coord._photo_when_clear("camera.cam", Path("/tmp/x.jpg"), [98, 94, 180, 176])
    assert len(calls) == 3
    saved.assert_awaited_once()


# ── Exclude object ──────────────────────────────────────────────────────────
def test_exclude_state_labels() -> None:
    from custom_components.snapmaker_u1_card.parsing import exclude_state
    st = exclude_state({"objects": [{"name": "Teil_id_0_copy_0", "polygon": [[0, 0]]},
                                    {"name": "Teil_id_0_copy_1"}, {"name": "Clip"}],
                        "excluded_objects": ["Clip"], "current_object": "Teil_id_0_copy_1"})
    assert [o["label"] for o in st["objects"]] == ["Teil (1)", "Teil (2)", "Clip"]
    assert st["excluded"] == ["Clip"] and st["current"] == "Teil_id_0_copy_1"
    assert exclude_state(None) == {"objects": [], "excluded": [], "current": None}


def test_segments_carry_object(tmp_path) -> None:
    src = tmp_path / "o.gcode"
    src.write_text("\n".join([
        ";LAYER_CHANGE", "M83", "G1 X0 Y0 F3000",
        "EXCLUDE_OBJECT_START NAME=A", "G1 X10 Y0 E1", "EXCLUDE_OBJECT_END NAME=A",
        "EXCLUDE_OBJECT_START NAME=B", "G1 X10 Y10 E1", "EXCLUDE_OBJECT_END NAME=B",
    ]) + "\n")
    from custom_components.snapmaker_u1_card.layers import layer_payload
    meta = parse_layers(src, tmp_path / "o.jsonl")
    segs = layer_payload(meta, tmp_path / "o.jsonl", 1)["segs"]
    assert [s[3] for s in segs] == ["A", "B"]


async def test_exclude_object_service(hass: HomeAssistant, mock_client, notifications) -> None:
    from homeassistant.exceptions import HomeAssistantError
    entry = await _setup(hass)
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    eo = {"exclude_object": {"objects": [{"name": "A"}, {"name": "B"}], "excluded_objects": []}}
    with patch(f"{API}.query_objects", AsyncMock(return_value=eo)), patch(f"{API}.gcode", AsyncMock()) as gc:
        await hass.services.async_call("snapmaker_u1_card", "exclude_object", {"name": "B"}, blocking=True)
        gc.assert_awaited_once_with("EXCLUDE_OBJECT NAME=B")
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call("snapmaker_u1_card", "exclude_object", {"name": "C"}, blocking=True)
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call("snapmaker_u1_card", "exclude_object", {"name": "A B"}, blocking=True)
        eo["exclude_object"]["excluded_objects"] = ["B"]
        with pytest.raises(HomeAssistantError):  # last remaining object
            await hass.services.async_call("snapmaker_u1_card", "exclude_object", {"name": "A"}, blocking=True)
        assert gc.await_count == 1


async def test_progress_notification_link_and_image(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], camera="camera.cam",
                         notify_click_url="/dashboard-drucker/0")
    coord = entry.runtime_data
    await coord.async_set_live_notify(True)
    coord._live_tick("printing", {"file": "a", "started": 1.0, "begin_s": 50}, 0.1, 3600, 1, 10)
    await hass.async_block_till_done()
    d = _live(notifications)[0].data["data"]
    assert d["clickAction"] == "/dashboard-drucker/0"
    assert d["image"].startswith("/api/camera_proxy/camera.cam?ts=")
    # normal notifications open the same link
    coord._notify("complete", {"name": "Teil"})
    await hass.async_block_till_done()
    done = [c for c in notifications if "Fertig" in c.data["title"] or "complete" in c.data["title"].lower()
            or "finished" in c.data["title"].lower()]
    assert done and done[-1].data["data"]["clickAction"] == "/dashboard-drucker/0"


async def test_progress_notification_without_image(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], camera="camera.cam",
                         live_notify_image=False)
    coord = entry.runtime_data
    await coord.async_set_live_notify(True)
    coord._live_tick("printing", {"file": "a", "started": 1.0, "begin_s": 50}, 0.1, 3600, 1, 10)
    await hass.async_block_till_done()
    d = _live(notifications)[0].data["data"]
    assert "image" not in d and "clickAction" not in d


async def test_progress_notification_model_preview(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], camera="camera.cam",
                         live_notify_image="thumbnail")
    coord = entry.runtime_data
    await coord.async_set_live_notify(True)
    coord._print_state["active"] = {"file": "a", "started": 1.0, "begin_s": 50, "thumb": "/snapmaker_u1_card/thumbs/E/a.png"}
    coord._live_tick("printing", coord._print_state["active"], 0.1, 3600, 1, 10)
    await hass.async_block_till_done()
    assert _live(notifications)[0].data["data"]["image"].startswith("/snapmaker_u1_card/thumbs/E/a.png?authSig=")
    # Old stored on/off values still work
    from custom_components.snapmaker_u1_card.config_flow import nest_options
    assert nest_options({"live_notify_image": True})["notify"]["live_notify_image"] == "camera"
    assert nest_options({"live_notify_image": False})["notify"]["live_notify_image"] == "off"


async def test_progress_notification_removed_at_print_end_after_restart(hass: HomeAssistant, mock_client,
                                                                        notifications) -> None:
    """Restart during a print (e.g. an update): the ongoing notification must still go away at the end."""
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["complete"])
    coord = entry.runtime_data
    await coord.async_set_live_notify(True)
    _status(mock_client, "printing", "a.gcode", print_duration=100)
    await _refresh(hass, entry)
    active = coord._print_state["active"]
    active["begin_s"] = 100
    coord._live_tick("printing", active, 0.4, 1800, 40, 100)
    await hass.async_block_till_done()
    assert len(_live(notifications)) == 1
    # state survives the store round trip
    stored = coord._live_stored()
    assert stored["current"]["sent"] == 1
    coord._live_init({"live_notify": stored})
    assert coord._ln.get("sent") == 1
    # simulate a restart with an older version: nothing known about the notification
    coord._ln = {}
    _status(mock_client, "complete", "a.gcode", print_duration=3000)
    await _refresh(hass, entry)
    await hass.async_block_till_done()
    msgs = [c.data["message"] for c in notifications]
    clear = msgs.index("clear_notification")
    done = next(i for i, c in enumerate(notifications) if "fertig" in c.data.get("title", "") or "finished" in c.data.get("title", ""))
    assert clear < done, "removed before the result push"
    # 2.7.0b4: no notification known: only cleared, not replaced by a new one
    assert len([c for c in _live(notifications)]) == 2


# ── 2.7: figures in the camera image of notifications ───────────────────────
def _jpeg(w=640, h=360) -> bytes:
    import io

    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (90, 110, 130)).save(buf, "JPEG")
    return buf.getvalue()


def test_push_image_lines_and_render() -> None:
    import io

    from PIL import Image

    from custom_components.snapmaker_u1_card.push_image import overlay_lines, render_overlay
    status = {"extruder1": {"temperature": 219.4, "target": 220}, "heater_bed": {"temperature": 60.2, "target": 60}}
    info = {"progress": 0.424, "layer": 57, "total_layers": 130, "remaining": 4500, "eta": time.time() + 4500,
            "active_head": 1, "next_pause": {"in_s": 480, "layer": 17}, "state": "printing"}
    lines = overlay_lines(status, info, True)
    assert lines[0].startswith("42 % · Schicht 57/130 · noch 1 h 15 min · fertig ~")
    assert lines[1] == "Kopf 2 219/220 °C · Bett 60/60 °C · Pause in 8 min (Schicht 17)"
    assert overlay_lines({}, {"state": "paused", "progress": 0.5}, False) == ["50 % · Paused"]
    assert overlay_lines({}, {}, True) == []
    out = render_overlay(_jpeg(1920, 1080), lines)
    with Image.open(io.BytesIO(out)) as img:
        assert img.size == (1280, 720), "scaled to MAX_WIDTH"
        # bottom band darker than the top
        assert sum(img.getpixel((5, 715))) < sum(img.getpixel((5, 5)))


async def test_notification_image_with_figures(hass: HomeAssistant, hass_client, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], camera="camera.drucker",
                         notify_image_info=True)
    coord = entry.runtime_data
    _status(mock_client, "printing", "a.gcode", print_duration=100)
    await _refresh(hass, entry)
    image = type("I", (), {"content": _jpeg()})()
    with patch("homeassistant.components.camera.async_get_image", AsyncMock(return_value=image)) as get:
        _status(mock_client, "paused", "a.gcode")
        await _refresh(hass, entry)
        await hass.async_block_till_done()
    get.assert_awaited()
    url = notifications[-1].data["data"]["image"]
    assert url.startswith(f"/api/snapmaker_u1_card/push_image/{entry.entry_id}/") and url.endswith(".jpg")
    client = await hass_client()
    resp = await client.get(url)
    assert resp.status == 200 and resp.headers["Content-Type"] == "image/jpeg"
    assert (await resp.read())[:2] == b"\xff\xd8"
    assert (await client.get(url.replace(url.rsplit("/", 1)[-1], "0000.jpg"))).status == 404
    # camera fails: the plain camera image as before
    with patch("homeassistant.components.camera.async_get_image", AsyncMock(side_effect=HomeAssistantError("x"))):
        coord._notify("paused", {"name": "a"})
        await hass.async_block_till_done()
    assert notifications[-1].data["data"]["image"] == "/api/camera_proxy/camera.drucker"
    assert len(coord.push_images) == 1
