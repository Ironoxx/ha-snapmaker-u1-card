"""2.7: notifications to browsers (Home Assistant's HTML5 integration, Web Push).

Since Home Assistant 2026.12 every browser registered with the HTML5 integration
is a notify entity (``notify.<browser>``) and is sent to with ``html5.send_message``
(title, message, icon, image, tag, actions, urgency, ttl, require_interaction,
data.url). Such entities can be picked as notification targets like the companion
app; this module turns the companion-app payload into that call.

Differences to the phone:
- the browser loads pictures without a Home Assistant login → the camera image is
  taken once when the notification goes out (PushImageView, also with the figures
  of ``notify_image_info``) and sent as an absolute, signed URL – as the large image
  and as the small icon ("mini picture");
- buttons (pause, resume, cancel, light, …) come back through the HTML5 integration's
  callback (dispatcher signal ``html5``) and are handled like the app's buttons;
- no progress bar: browsers only get the event notifications, never the progress
  notification (that one stays with Android phones).
"""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)

HTML5 = "html5"
# how long a browser that is not running gets the notification delivered later
BROWSER_TTL = timedelta(hours=12)
# signed picture links stay valid this long (the browser loads them when showing it)
IMAGE_VALID = timedelta(hours=24)
DEFAULT_ICON = "/static/icons/favicon-192x192.png"


def browser_entities(hass: HomeAssistant) -> list[str]:
    """notify entities of the HTML5 integration (one per registered browser)."""
    reg = er.async_get(hass)
    return sorted(e.entity_id for e in reg.entities.values()
                  if e.domain == "notify" and e.platform == HTML5 and not e.disabled)


def is_browser(hass: HomeAssistant, target: str) -> bool:
    """``notify.x`` / ``x`` is a browser (HTML5 notify entity)."""
    entity_id = target if target.startswith("notify.") else f"notify.{target}"
    entry = er.async_get(hass).async_get(entity_id)
    return entry is not None and entry.platform == HTML5


def absolute_signed(hass: HomeAssistant, path: str | None) -> str | None:
    """Absolute URL a browser can load without login (signed); None if not possible."""
    if not path:
        return None
    if path.startswith(("http://", "https://")):
        return path
    from homeassistant.components.http.auth import async_sign_path
    from homeassistant.helpers.network import NoURLAvailableError, get_url

    try:
        base = get_url(hass, prefer_external=True, allow_cloud=True)
    except NoURLAvailableError:
        _LOGGER.debug("No URL of Home Assistant known: browser notification without picture")
        return None
    if "authSig=" in path:  # 2.7: result photo, signed already
        return base.rstrip("/") + path
    return base.rstrip("/") + async_sign_path(hass, path, IMAGE_VALID, use_content_user=True)


def html5_call(entity_id: str, payload: dict[str, Any], image: str | None) -> dict[str, Any]:
    """``html5.send_message`` data from the companion-app payload (title/message/data)."""
    data = payload.get("data") or {}
    call: dict[str, Any] = {
        "entity_id": entity_id,
        "title": str(payload.get("title") or "Snapmaker U1"),
        "message": str(payload.get("message") or ""),
        # the camera image as the small picture next to the text, else Home Assistant's icon
        "icon": image or DEFAULT_ICON,
        "urgency": "high" if data.get("priority") == "high" else "normal",
        "ttl": BROWSER_TTL,
        # a click opens the configured dashboard (Home Assistant's service worker)
        "data": {"url": str(data.get("url") or data.get("clickAction") or "/")},
    }
    if image:
        call["image"] = image  # large picture where the browser shows one (Chrome, Edge)
    if data.get("tag"):
        call["tag"] = str(data["tag"])
    actions = [{"action": str(a["action"]), "title": str(a["title"])}
               for a in data.get("actions") or [] if isinstance(a, dict) and a.get("action") and a.get("title")]
    if actions:
        call["actions"] = actions
        # with buttons (pause, cancel, …) it stays until it is answered or closed
        call["require_interaction"] = True
    return call
