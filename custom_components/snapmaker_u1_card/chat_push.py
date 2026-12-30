"""2.7.1 (#47): notifications to chats and other services with a notify entity.

Discord, Telegram, ntfy, Threema, e-mail … create a notify entity per chat, channel or
recipient in Home Assistant. Such an entity can be picked as a notification target like
the companion app; it gets title and text over ``notify.send_message``.

Discord and Telegram also get the picture (result photo or camera image), over the
actions of their integrations. Both want a file in a folder Home Assistant allows, so
the picture goes to the media folder for the moment of sending and is deleted again
(never to ``www``, which anyone could read). If the picture cannot be sent, the text
goes out alone.

Not possible there: buttons, replacing an earlier message, the progress bar.
Browsers (HTML5) have their own way, see ``browser_push``; phones keep the companion
app's action (their notify entity knows no picture, channel or buttons).
"""

from __future__ import annotations

import logging
import secrets
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify

from .archive import media_root

_LOGGER = logging.getLogger(__name__)

DISCORD, TELEGRAM = "discord", "telegram_bot"
WITH_PICTURE = (DISCORD, TELEGRAM)
# entities of these integrations are reached another way (see above)
OTHER_WAY = ("html5", "mobile_app")
FEATURE_TITLE = 1  # NotifyEntityFeature.TITLE


def _entry(hass: HomeAssistant, target: str) -> er.RegistryEntry | None:
    return er.async_get(hass).async_get(target if target.startswith("notify.") else f"notify.{target}")


def chat_entities(hass: HomeAssistant) -> list[str]:
    """notify entities that can be picked as a target."""
    return sorted(e.entity_id for e in er.async_get(hass).entities.values()
                  if e.domain == "notify" and e.platform not in OTHER_WAY and not e.disabled)


def is_chat(hass: HomeAssistant, target: str) -> bool:
    """``notify.x`` / ``x`` is such an entity (an action of the same name comes first, as before 2.7.1)."""
    entry = _entry(hass, target)
    if entry is None or entry.disabled or entry.platform in OTHER_WAY:
        return False
    return entry.platform in WITH_PICTURE or not hass.services.has_service(
        "notify", target.removeprefix("notify."))


def wants_picture(hass: HomeAssistant, target: str) -> bool:
    entry = _entry(hass, target)
    return entry is not None and entry.platform in WITH_PICTURE


def chat_calls(hass: HomeAssistant, target: str, title: str, message: str,
               picture: str | None) -> list[tuple[str, str, dict[str, Any]]]:
    """Calls (domain, action, data) to try in this order; the first that works counts."""
    entry = _entry(hass, target)
    if entry is None:
        return []
    entity_id = entry.entity_id
    text = f"{title}\n{message}" if message else title
    calls: list[tuple[str, str, dict[str, Any]]] = []
    if entry.platform == TELEGRAM:
        # plain text: the bot's default Markdown trips over names like "box_v2_PETG"
        plain = {"entity_id": [entity_id], "parse_mode": "plain_text"}
        if picture:
            calls.append((TELEGRAM, "send_photo", {**plain, "file": picture, "caption": text}))
        calls.append((TELEGRAM, "send_message", {**plain, "title": title, "message": message or title}))
    elif entry.platform == DISCORD and picture:
        # The bot's own action takes files; channel ID from the entity (<config entry>_<channel>)
        config = hass.config_entries.async_get_entry(entry.config_entry_id or "")
        action = slugify(str(config.data.get("name") or "")) if config else ""
        channel = str(entry.unique_id).removeprefix(f"{entry.config_entry_id}_")
        if action and channel.isdigit() and hass.services.has_service("notify", action):
            calls.append(("notify", action, {"message": text, "target": [channel], "data": {"images": [picture]}}))
    state = hass.states.get(entity_id)
    features = (state.attributes.get("supported_features") if state else None) or 0
    if int(features) & FEATURE_TITLE:
        calls.append(("notify", "send_message", {"entity_id": entity_id, "title": title, "message": message or title}))
    else:  # e.g. Discord ignores the title
        calls.append(("notify", "send_message", {"entity_id": entity_id, "message": text}))
    return calls


def write_picture(hass: HomeAssistant, picture: bytes) -> Path:
    """Store the picture for the moment of sending (blocking); hidden in the media browser."""
    folder = media_root(dict(hass.config.media_dirs), hass.config.config_dir)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f".snapmaker_u1_push_{secrets.token_hex(8)}.jpg"
    path.write_bytes(picture)
    return path


async def send(hass: HomeAssistant, targets: list[tuple[str, dict[str, Any]]], picture: bytes | None) -> None:
    """Send the payloads (title, message) to the entities, with the picture where possible."""
    path: Path | None = None
    try:
        if picture and any(wants_picture(hass, target) for target, _ in targets):
            try:
                path = await hass.async_add_executor_job(write_picture, hass, picture)
            except OSError as err:
                _LOGGER.warning("Picture for the notification not stored, sending the text only: %s", err)
        for target, payload in targets:
            error: Exception | None = None
            for domain, action, data in chat_calls(hass, target, str(payload.get("title") or "Snapmaker U1"),
                                                   str(payload.get("message") or ""), str(path) if path else None):
                try:
                    await hass.services.async_call(domain, action, data, blocking=True)
                except Exception as err:  # noqa: BLE001 - other integrations; try the next way
                    _LOGGER.debug("%s.%s for notify.%s failed: %s", domain, action, target, err)
                    error = err
                else:
                    error = None
                    break
            if error is not None:
                _LOGGER.warning("Notification to notify.%s failed: %s", target, error)
    finally:
        if path is not None:
            await hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))
