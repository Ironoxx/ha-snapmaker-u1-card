"""2.7: stored images (previews, result photos, posters) need a login, a signed link or the token."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import Context, HomeAssistant  # noqa: E402
from homeassistant.exceptions import Unauthorized  # noqa: E402

from custom_components.snapmaker_u1_card import images  # noqa: E402
from custom_components.snapmaker_u1_card.api import MoonrakerError  # noqa: E402
from tests.test_browser import _jpeg  # noqa: E402
from tests.test_init import API, DOMAIN, mock_client  # noqa: E402,F401
from tests.test_power import _refresh, _setup, _status, auto_enable, notifications  # noqa: E402,F401


async def test_images_are_protected(hass: HomeAssistant, hass_client, hass_client_no_auth, mock_client) -> None:
    entry = await _setup(hass)
    coord = entry.runtime_data
    folder = Path(hass.data[DOMAIN]["thumb_dir"]) / entry.entry_id / "results"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "20261220_134609.jpg").write_bytes(b"JPG")
    (folder.parent.parent / "secret.txt").write_text("x")
    url = f"/{DOMAIN}/thumbs/{entry.entry_id}/results/20261220_134609.jpg"
    anon, user = await hass_client_no_auth(), await hass_client()
    # the plain address from before: closed without a login, open with one (companion app)
    assert (await anon.get(url)).status == 403
    assert (await anon.get(f"{url}?token=wrong")).status == 403
    assert (await anon.get(url, headers={"Authorization": "Bearer wrong"})).status == 401
    assert (await user.get(url)).status == 200
    # with the token from the attributes (card) and with a signed link (notification)
    resp = await anon.get(coord.images.add(url))
    assert resp.status == 200 and await resp.read() == b"JPG"
    assert resp.headers["Cache-Control"].startswith("private")
    assert (await anon.get(images.signed(hass, url))).status == 200
    # a signature is only good for its own image
    assert (await anon.get(images.signed(hass, url).replace("134609", "134610"))).status == 403
    # nothing outside the printer's folder, no listing
    for bad in ("%2e%2e/secret.txt", "..%2fsecret.txt", "results", "results/none.jpg"):
        assert (await user.get(f"/{DOMAIN}/thumbs/{entry.entry_id}/{bad}")).status in (400, 404), bad
    assert (await user.get(f"/{DOMAIN}/thumbs/other/results/20261220_134609.jpg")).status == 404


def test_tokens_change_and_records_stay_plain() -> None:
    clock = [1000.0]
    with patch.object(images.time, "monotonic", lambda: clock[0]):
        t = images.ImageTokens()
        assert not t.valid(None) and not t.valid("")
        rec = {"thumb": f"/{DOMAIN}/thumbs/E/a.png", "name": "x", "list": [{"photo": f"/{DOMAIN}/thumbs/E/r.jpg"}], "n": 1}
        first = t.current
        out = t.add(rec)
        assert out["thumb"].endswith(f"a.png?token={first}") and out["list"][0]["photo"].endswith(first)
        assert out["name"] == "x" and out["n"] == 1 and "?" not in rec["thumb"], "the stored record stays as it is"
        assert t.add(out) == out, "never twice"
        clock[0] += images.TOKEN_CHANGE_S
        second = t.current
        assert second != first and t.valid(first) and t.valid(second)
        clock[0] += images.TOKEN_CHANGE_S
        assert t.current and not t.valid(first) and t.valid(second)


async def test_every_image_in_the_attributes_has_a_token(hass: HomeAssistant, hass_client_no_auth, mock_client) -> None:
    """No entity may hand out an address the card cannot open."""
    entry = await _setup(hass)
    coord = entry.runtime_data
    base = f"/{DOMAIN}/thumbs/{entry.entry_id}"
    coord._print_state["history"] = [{"name": "a", "file": "a.gcode", "result": "complete", "started": 1.0, "ended": 2.0,
                                      "thumb": f"{base}/a.png", "photo": f"{base}/results/a.jpg"}]
    await _refresh(hass, entry)
    found = []

    def walk(value) -> None:
        if isinstance(value, dict):
            for v in value.values():
                walk(v)
        elif isinstance(value, (list, tuple)):
            for v in value:
                walk(v)
        elif isinstance(value, str) and f"/{DOMAIN}/thumbs/" in value:
            found.append(value)
    for state in hass.states.async_all():
        walk(dict(state.attributes))
    assert any("/results/" in u for u in found) and len(found) >= 3
    assert all("?token=" in u for u in found), found
    client = await hass_client_no_auth()
    listed = [u for u in found if "/results/" not in u and "/a.png" not in u]
    assert (await client.get(listed[0])).status == 200
    assert "token=" not in str(coord._stored()), "storage keeps plain paths"


# ── Further fixes from the 2.7 review ────────────────────────────────────────
async def test_event_images_survive_the_progress_images(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], camera="camera.drucker")
    coord = entry.runtime_data
    image = type("I", (), {"content": _jpeg()})()
    with patch("homeassistant.components.camera.async_get_image", AsyncMock(return_value=image)):
        event = await coord._info_image("camera.drucker", None, plain=True)
        for i in range(30):
            await coord._info_image("camera.drucker", {"progress": i / 100}, plain=True)
        assert event.rsplit("/", 1)[-1][:-4] in coord.push_images
        assert len(coord.push_images) == 4
        for _ in range(25):
            await coord._info_image("camera.drucker", None, plain=True)
    assert len(coord.push_images) == 23


async def test_first_queries_are_repeated(hass: HomeAssistant, mock_client) -> None:
    with patch(f"{API}.object_list", AsyncMock(side_effect=MoonrakerError("timeout"))) as objs:
        entry = await _setup(hass)
        coord = entry.runtime_data
        assert objs.await_count == 1 and coord._objects is None and coord._boot_todo == {"objects"}
        await _refresh(hass, entry)
        assert objs.await_count == 1, "not at every poll"
        objs.side_effect, objs.return_value = None, ["print_stats", "bed_mesh"]
        coord._boot_at = 0.0
        await _refresh(hass, entry)
        assert objs.await_count == 2 and coord._objects == ["print_stats", "bed_mesh"] and not coord._boot_todo
        await _refresh(hass, entry)
        assert objs.await_count == 2


async def test_late_pause_reason_updates_the_notification(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"], notify_events=["paused"])
    hass.config.language = "de"
    events = []
    entry.runtime_data.add_event_listener(lambda event, attrs: events.append(event))
    _status(mock_client, "printing", "a.gcode")
    await _refresh(hass, entry)
    _status(mock_client, "paused", "a.gcode")
    await _refresh(hass, entry)
    for _ in range(2):
        _status(mock_client, "paused", "a.gcode", message="detected dirty bed")
        await _refresh(hass, entry)
    sent = [n.data for n in notifications if "pausiert" in n.data.get("title", "")]
    assert [n["title"] for n in sent] == ["Snapmaker U1: Druck pausiert", "Druck pausiert: Fremdkörper auf dem Bett"]
    assert sent[0]["data"]["tag"] == sent[1]["data"]["tag"] and sent[1]["data"]["alert_once"] is True
    assert "alert_once" not in sent[0]["data"] and events.count("paused") == 1


async def test_gcode_admins_only(hass: HomeAssistant, mock_client, hass_read_only_user, hass_admin_user) -> None:
    entry = await _setup(hass)
    with patch.object(type(entry.runtime_data), "async_console", AsyncMock(return_value={"ok": True})) as con:
        with pytest.raises(Unauthorized):
            await hass.services.async_call(DOMAIN, "send_gcode", {"script": "G28"}, blocking=True,
                                           context=Context(user_id=hass_read_only_user.id))
        con.assert_not_awaited()
        res = await hass.services.async_call(DOMAIN, "send_gcode", {"script": "G28"}, blocking=True,
                                             return_response=True, context=Context(user_id=hass_admin_user.id))
        assert res == {"ok": True}
        await hass.services.async_call(DOMAIN, "send_gcode", {"script": "G28"}, blocking=True)  # automation
        assert con.await_count == 2


async def test_progress_time_in_the_zone_of_ha(hass: HomeAssistant, mock_client, notifications) -> None:
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy"])
    await hass.config.async_set_time_zone("Asia/Tokyo")
    entry.runtime_data._live_send(["mobile_app_handy"], {"name": "a"}, "printing", 50, 1797618480.0, 1, 2)
    await hass.async_block_till_done()
    assert "03:28" in notifications[-1].data["message"]  # 18:28 UTC
