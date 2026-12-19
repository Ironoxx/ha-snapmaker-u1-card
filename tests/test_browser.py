"""2.7: browser notifications over Home Assistant's HTML5 integration (Web Push)."""

from __future__ import annotations

import io
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.helpers import entity_registry as er  # noqa: E402
from homeassistant.helpers.dispatcher import async_dispatcher_send  # noqa: E402

from custom_components.snapmaker_u1_card.browser_push import html5_call  # noqa: E402
from tests.test_init import API, mock_client  # noqa: E402,F401
from tests.test_power import _refresh, _setup, _status, auto_enable, notifications  # noqa: E402,F401


def _jpeg() -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (320, 180), (90, 110, 130)).save(buf, "JPEG")
    return buf.getvalue()


@pytest.fixture
def browser(hass: HomeAssistant):
    """A browser registered with the HTML5 integration and its send_message action."""
    er.async_get(hass).async_get_or_create("notify", "html5", "E_pc_device", suggested_object_id="chrome_pc")
    sent: list = []

    async def send(call):
        sent.append(call)
    hass.services.async_register("html5", "send_message", send)
    return sent


def test_html5_call_mapping() -> None:
    payload = {"title": "Druck pausiert: Fremdkörper auf dem Bett", "message": "Box",
               "data": {"tag": "t1", "priority": "high", "ttl": 0, "url": "/lovelace/3d", "channel": "x",
                        "actions": [{"action": "SU1_RESUME_E", "title": "Fortsetzen"}, {"bad": 1}],
                        "push": {"interruption-level": "time-sensitive"}}}
    call = html5_call("notify.chrome_pc", payload, "https://ha.example/img.jpg?authSig=X")
    assert call["entity_id"] == "notify.chrome_pc" and call["title"].startswith("Druck pausiert")
    assert call["icon"] == call["image"] == "https://ha.example/img.jpg?authSig=X"
    assert call["urgency"] == "high" and call["ttl"] == timedelta(hours=12) and call["tag"] == "t1"
    assert call["actions"] == [{"action": "SU1_RESUME_E", "title": "Fortsetzen"}]
    assert call["require_interaction"] is True and call["data"] == {"url": "/lovelace/3d"}
    plain = html5_call("notify.chrome_pc", {"title": "T", "message": "M", "data": {}}, None)
    assert "image" not in plain and plain["icon"].startswith("/static/") and plain["urgency"] == "normal"
    assert "actions" not in plain and "require_interaction" not in plain


async def test_browser_notification(hass: HomeAssistant, hass_client_no_auth, mock_client,
                                    notifications, browser) -> None:
    hass.config.external_url = "https://ha.example.com"
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy", "notify.chrome_pc"],
                         notify_events=["paused"], camera="camera.drucker")
    hass.config.language = "de"
    # the browser is offered as a target and passes the validation
    from custom_components.snapmaker_u1_card.config_flow import _notify_services, _validate_options
    assert "notify.chrome_pc" in _notify_services(hass)
    assert await _validate_options(hass, {"notify_targets": ["notify.chrome_pc"]}) is None
    _status(mock_client, "printing", "box.gcode")
    await _refresh(hass, entry)
    image = type("I", (), {"content": _jpeg()})()
    with patch("homeassistant.components.camera.async_get_image", AsyncMock(return_value=image)):
        _status(mock_client, "paused", "box.gcode", message="detected dirty bed")
        await _refresh(hass, entry)
        await hass.async_block_till_done()
    # the phone as before, the browser over html5.send_message
    assert [n.service for n in notifications if "pausiert" in n.data.get("title", "")] == ["mobile_app_handy"]
    assert len(browser) == 1
    call = browser[0].data
    assert call["entity_id"] == "notify.chrome_pc"
    assert call["title"] == "Druck pausiert: Fremdkörper auf dem Bett"
    assert call["image"].startswith(f"https://ha.example.com/api/snapmaker_u1_card/push_image/{entry.entry_id}/")
    assert "authSig=" in call["image"] and call["icon"] == call["image"]
    assert [a["action"] for a in call["actions"]] == [f"SU1_RESUME_{entry.entry_id}", f"SU1_CANCEL_{entry.entry_id}"]
    # the signed picture loads without a login (as the browser's service worker does)
    client = await hass_client_no_auth()
    resp = await client.get(call["image"].removeprefix("https://ha.example.com"))
    assert resp.status == 200 and (await resp.read())[:2] == b"\xff\xd8"
    assert (await client.get(call["image"].split("?")[0].removeprefix("https://ha.example.com"))).status == 401
    # a button in the browser notification works like the app's
    with patch(f"{API}.print_action", AsyncMock()) as act:
        async_dispatcher_send(hass, "html5", "pc", "clicked", {"action": f"SU1_RESUME_{entry.entry_id}"})
        await hass.async_block_till_done()
        act.assert_awaited_with("resume")
        act.reset_mock()
        async_dispatcher_send(hass, "html5", "pc", "closed", {"action": f"SU1_RESUME_{entry.entry_id}"})
        await hass.async_block_till_done()
        act.assert_not_called()
    # never the progress notification (no progress bar in browsers)
    assert "chrome_pc" not in entry.runtime_data._live_targets()
