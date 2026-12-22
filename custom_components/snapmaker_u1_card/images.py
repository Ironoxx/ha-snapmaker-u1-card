"""2.7: access protection for the stored images (previews, result photos, timelapse posters).

Up to 2.7.0b2 they were a static path that Home Assistant serves without a login –
whoever had the full address of a result photo could open it from outside, for good.
Now every request needs one of these, like Home Assistant's own camera images:

- a Home Assistant login (the companion app sends it with notification images),
- a signed link (``authSig``, notifications),
- the printer's image token (``?token=``), which the sensors put into the image
  addresses in their attributes – an ``<img>`` in the card cannot send a login.
  It changes daily and with every restart; the previous one stays valid until the
  next change, so open dashboards keep their images.

Stored records (.storage) keep the plain path, the token is only added on the way out.
"""

from __future__ import annotations

import logging
import secrets
import time
from collections import deque
from datetime import timedelta
from pathlib import Path
from typing import Any

from aiohttp import hdrs, web
from homeassistant.components.http import KEY_AUTHENTICATED, KEY_HASS, HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN, THUMB_URL

_LOGGER = logging.getLogger(__name__)

TOKEN_CHANGE_S = 24 * 3600
# signed links in notifications: long enough for a phone that was off overnight
SIGNED_VALID = timedelta(hours=24)
_PREFIX = f"{THUMB_URL}/"


class ImageTokens:
    """The current and the previous image token of one printer (memory only)."""

    def __init__(self) -> None:
        self._tokens: deque[str] = deque(maxlen=2)
        self._changed = 0.0

    @property
    def current(self) -> str:
        now = time.monotonic()
        if not self._tokens or now - self._changed >= TOKEN_CHANGE_S:
            self._tokens.append(secrets.token_urlsafe(24))
            self._changed = now
        return self._tokens[-1]

    def valid(self, token: str | None) -> bool:
        return bool(token) and any(secrets.compare_digest(t.encode(), token.encode()) for t in self._tokens)

    def add(self, value: Any) -> Any:
        """Copy of ``value`` with the token in every image address (dicts and lists too)."""
        if isinstance(value, str):
            return f"{value}?token={self.current}" if value.startswith(_PREFIX) and "?" not in value else value
        if isinstance(value, dict):
            return {k: self.add(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.add(v) for v in value]
        return value


def signed(hass: HomeAssistant, path: str) -> str:
    """Signed link for a notification; anything but the integration's images as it is."""
    if not path.startswith(_PREFIX) or "?" in path:
        return path
    from homeassistant.components.http.auth import async_sign_path

    return async_sign_path(hass, path, SIGNED_VALID, use_content_user=True)


class ThumbView(HomeAssistantView):
    """GET /snapmaker_u1_card/thumbs/<entry_id>/<file> – same addresses as before, now protected."""

    url = THUMB_URL + "/{entry_id}/{path:.+}"
    name = f"{DOMAIN}:thumbs"
    requires_auth = False  # checked below: login, signed link or image token

    async def get(self, request: web.Request, entry_id: str, path: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        entry = hass.config_entries.async_get_entry(entry_id)
        coordinator = getattr(entry, "runtime_data", None) if entry and entry.domain == DOMAIN else None
        if not request[KEY_AUTHENTICATED] and not (
            coordinator is not None and coordinator.images.valid(request.query.get("token"))
        ):
            if hdrs.AUTHORIZATION in request.headers:
                raise web.HTTPUnauthorized  # wrong login: counts for Home Assistant's IP ban
            raise web.HTTPForbidden  # outdated link: no failed login
        if coordinator is None:
            raise web.HTTPNotFound
        root = Path(hass.data[DOMAIN]["thumb_dir"]) / entry_id

        def _find() -> Path | None:
            target = (root / path).resolve()
            return target if target.is_relative_to(root.resolve()) and target.is_file() else None

        target = await hass.async_add_executor_job(_find)
        if target is None:
            raise web.HTTPNotFound
        # private: only the viewer's own browser may keep it, no proxy in between
        return web.FileResponse(target, headers={"Cache-Control": "private, max-age=86400"})
