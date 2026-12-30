"""2.7.1 (#47): notifications to Discord, Telegram and other notify entities."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.exceptions import HomeAssistantError  # noqa: E402
from homeassistant.helpers import entity_registry as er  # noqa: E402
from pytest_homeassistant_custom_component.common import MockConfigEntry  # noqa: E402

from custom_components.snapmaker_u1_card.chat_push import chat_calls, chat_entities, is_chat  # noqa: E402
from tests.test_browser import _jpeg  # noqa: E402
from tests.test_init import mock_client  # noqa: E402,F401
from tests.test_power import _refresh, _setup, _status, auto_enable, notifications  # noqa: E402,F401


@pytest.fixture
def chats(hass: HomeAssistant, tmp_path):
    """Discord channel, Telegram chat and an ntfy topic with their actions; records the calls."""
    hass.config.media_dirs = {"local": str(tmp_path / "media")}
    reg = er.async_get(hass)
    discord = MockConfigEntry(domain="discord", data={"name": "Home Assistant", "api_token": "x"})
    discord.add_to_hass(hass)
    reg.async_get_or_create("notify", "discord", f"{discord.entry_id}_123456789", config_entry=discord,
                            suggested_object_id="drucker")
    reg.async_get_or_create("notify", "telegram_bot", "bot_1", suggested_object_id="thomas")
    reg.async_get_or_create("notify", "ntfy", "topic_1", suggested_object_id="ntfy_u1")
    reg.async_get_or_create("notify", "mobile_app", "phone_1", suggested_object_id="pixel")
    hass.states.async_set("notify.thomas", "unknown", {"supported_features": 1})
    hass.states.async_set("notify.ntfy_u1", "unknown", {"supported_features": 1})
    hass.states.async_set("notify.drucker", "unknown", {"supported_features": 0})
    sent: list = []

    def record(name, fail=False):
        async def handle(call):
            files = [*(call.data.get("data") or {}).get("images", []), *([call.data["file"]] if "file" in call.data else [])]
            sent.append((name, dict(call.data), [Path(f).read_bytes()[:2] for f in files]))
            if name in sent_fail:
                raise HomeAssistantError("no")
        return handle

    sent_fail: set[str] = set()
    hass.services.async_register("notify", "home_assistant", record("discord_bot"))
    hass.services.async_register("notify", "send_message", record("entity"))
    hass.services.async_register("telegram_bot", "send_photo", record("photo"))
    hass.services.async_register("telegram_bot", "send_message", record("telegram"))
    return sent, sent_fail, tmp_path / "media"


def test_targets(hass: HomeAssistant, chats) -> None:
    assert chat_entities(hass) == ["notify.drucker", "notify.ntfy_u1", "notify.thomas"]
    assert is_chat(hass, "notify.drucker") and is_chat(hass, "ntfy_u1")
    assert not is_chat(hass, "notify.pixel") and not is_chat(hass, "notify.nobody")
    # an action of the same name (e.g. a notify group) stays what it was
    hass.services.async_register("notify", "ntfy_u1", AsyncMock())
    assert not is_chat(hass, "notify.ntfy_u1")


async def test_chat_notifications(hass: HomeAssistant, mock_client, notifications, chats) -> None:
    sent, _, media = chats
    entry = await _setup(hass, notify_targets=["notify.mobile_app_handy", "notify.drucker", "notify.thomas", "notify.ntfy_u1"],
                         notify_events=["paused"], camera="camera.drucker")
    hass.config.language = "de"
    from custom_components.snapmaker_u1_card.config_flow import _notify_services, _validate_options
    assert {"notify.drucker", "notify.thomas"} <= set(_notify_services(hass))
    assert "notify.pixel" not in _notify_services(hass)
    assert await _validate_options(hass, {"notify_targets": ["notify.drucker"]}) is None
    assert await _validate_options(hass, {"notify_targets": ["notify.gibtsnicht"]}) == "unknown_notify"
    _status(mock_client, "printing", "box.gcode")
    await _refresh(hass, entry)
    sent.clear()
    image = type("I", (), {"content": _jpeg()})()
    with patch("homeassistant.components.camera.async_get_image", AsyncMock(return_value=image)):
        _status(mock_client, "paused", "box.gcode", message="detected dirty bed")
        await _refresh(hass, entry)
        await hass.async_block_till_done()
    by = {name: (data, files) for name, data, files in sent}
    assert set(by) == {"discord_bot", "photo", "entity"} and len(sent) == 3
    data, files = by["discord_bot"]
    assert data["target"] == ["123456789"] and files == [b"\xff\xd8"]
    assert data["message"].startswith("Druck pausiert: Fremdkörper auf dem Bett\n"), "Discord shows no title"
    data, files = by["photo"]
    assert data["entity_id"] == ["notify.thomas"] and data["parse_mode"] == "plain_text" and files == [b"\xff\xd8"]
    data, _ = by["entity"]
    assert data["entity_id"] == "notify.ntfy_u1" and data["title"].startswith("Druck pausiert")
    assert not list(media.iterdir()), "picture deleted after sending"
    # never the progress notification
    assert not {"drucker", "thomas", "ntfy_u1"} & set(entry.runtime_data._live_targets())


async def test_falls_back_to_text(hass: HomeAssistant, mock_client, notifications, chats) -> None:
    from custom_components.snapmaker_u1_card import chat_push
    sent, fail, media = chats
    fail.update({"discord_bot", "photo", "telegram"})
    await chat_push.send(hass, [("drucker", {"title": "T", "message": "M"}), ("thomas", {"title": "T", "message": "M"})], _jpeg())
    assert [n for n, _, _ in sent] == ["discord_bot", "entity", "photo", "telegram", "entity"]
    assert sent[1][1] == {"entity_id": "notify.drucker", "message": "T\nM"}
    assert sent[4][1] == {"entity_id": "notify.thomas", "title": "T", "message": "M"}
    assert not list(media.iterdir())
    # without a picture Discord goes over its entity right away
    assert [c[1] for c in chat_calls(hass, "drucker", "T", "M", None)] == ["send_message"]
    # media folder not writable: text only
    sent.clear()
    with patch.object(chat_push, "write_picture", side_effect=OSError("ro")):
        await chat_push.send(hass, [("drucker", {"title": "T", "message": "M"})], _jpeg())
    assert [n for n, _, _ in sent] == ["entity"]
