"""Serve timelapse videos and previews through Home Assistant.

The browser never talks to the printer directly: this works via Nabu
Casa/VPN and without mixed-content problems. The video player needs Range
requests for seeking; Range and the matching response headers are passed
through 1:1. The card fetches a signed URL via ``auth/sign_path`` because a
<video> element cannot send an Authorization header.

Only files in the current timelapse list are served.
"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import TYPE_CHECKING
from urllib.parse import quote

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.util import dt as dt_util

from .api import MoonrakerError
from .const import DOMAIN, DOWNLOAD_URL, GCODE_URL, MESH_URL, PUSH_IMAGE_URL, VIDEO_URL
from .machine import mesh_csv

if TYPE_CHECKING:
    from .coordinator import U1Coordinator

_LOGGER = logging.getLogger(__name__)

PASS_REQUEST = ("Range", "If-Range")
PASS_RESPONSE = ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges",
                 "Last-Modified", "ETag")


def dl_token(text: str) -> str:
    """2.7: short ASCII id of a video for the download link.

    The Android companion app hands downloads to the system download manager, outside
    the WebView. A path with spaces, # or umlauts can come back re-encoded there, the
    signature no longer matches and the download fails ("<Unnamed> – download failed").
    An id of letters and digits cannot be re-encoded.
    """
    return hashlib.sha1(text.encode(), usedforsecurity=False).hexdigest()[:16]


def attachment(name: str) -> str:
    """Content-Disposition for a download: ASCII fallback plus the real UTF-8 name."""
    ascii_name = name.encode("ascii", "replace").decode().replace("?", "_").replace('"', "_")
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}"


def allowed(coordinator: U1Coordinator, root: str, path: str) -> bool:
    """Whether ``root/path`` is a timelapse the integration currently lists."""
    data = coordinator.data
    for item in (data.timelapses if data else []):
        if item.get("root") == root and path in (item.get("path"), item.get("poster")):
            return True
    return False


def reachable(coordinator: U1Coordinator) -> bool:
    """Do not even connect while the printer is off or unreachable.

    A hanging request blocks one of the few browser connections.
    """
    data = coordinator.data
    return not coordinator.power_is_off() and data is not None and data.online


class TimelapseView(HomeAssistantView):
    """Authenticated proxy for timelapse videos and images."""
    url = VIDEO_URL + "/{entry_id}/{root}/{path:.+}"
    name = f"api:{DOMAIN}:video"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str, root: str, path: str) -> web.StreamResponse:
        """Stream a timelapse file from the printer, passing Range through."""
        hass = request.app["hass"]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or not hasattr(entry, "runtime_data"):
            return web.Response(status=404)
        coordinator: U1Coordinator = entry.runtime_data
        if not allowed(coordinator, root, path):
            return web.Response(status=404)
        if not reachable(coordinator):
            return web.Response(status=503, text="Printer is off or not reachable")

        headers = {k: request.headers[k] for k in PASS_REQUEST if k in request.headers}
        try:
            upstream = await coordinator.client.open_file(root, path, headers)
        except MoonrakerError as err:
            _LOGGER.debug("Timelapse %s/%s not available: %s", root, path, err)
            return web.Response(status=502)

        response: web.StreamResponse | None = None
        try:
            if upstream.status >= 400:
                return web.Response(status=upstream.status)
            response = web.StreamResponse(status=upstream.status)
            for key in PASS_RESPONSE:
                if key in upstream.headers:
                    response.headers[key] = upstream.headers[key]
            response.headers["Cache-Control"] = "private, max-age=3600"
            await response.prepare(request)
            async for chunk in upstream.content.iter_chunked(64 * 1024):
                await response.write(chunk)
            await response.write_eof()
            return response
        except (ConnectionResetError, OSError):
            # The player aborted (seeking, dialog closed): normal.
            return response if response is not None else web.Response(status=499)
        finally:
            upstream.release()


def gcode_allowed(coordinator: U1Coordinator, path: str) -> bool:
    """Whether ``path`` is a print file the integration currently lists."""
    data = coordinator.data
    if data is None:
        return False
    return any(f.get("path") == path for f in (data.all_files or [])) or any(
        f.get("path") == path for f in (data.files or []))


class GcodeView(HomeAssistantView):
    """Authenticated download of a print file (card: file dialog -> download)."""
    url = GCODE_URL + "/{entry_id}/{path:.+}"
    name = f"api:{DOMAIN}:gcode"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str, path: str) -> web.StreamResponse:
        """Stream the file from the printer as an attachment."""
        hass = request.app["hass"]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or not hasattr(entry, "runtime_data"):
            return web.Response(status=404)
        coordinator: U1Coordinator = entry.runtime_data
        if not gcode_allowed(coordinator, path):
            return web.Response(status=404)
        if not reachable(coordinator):
            return web.Response(status=503, text="Printer is off or not reachable")
        try:
            upstream = await coordinator.client.open_file("gcodes", path, {})
        except MoonrakerError as err:
            _LOGGER.debug("G-code %s not available: %s", path, err)
            return web.Response(status=502)

        response: web.StreamResponse | None = None
        try:
            if upstream.status >= 400:
                return web.Response(status=upstream.status)
            response = web.StreamResponse(status=200)
            for key in ("Content-Length", "Last-Modified"):
                if key in upstream.headers:
                    response.headers[key] = upstream.headers[key]
            name = path.rsplit("/", 1)[-1]
            response.headers["Content-Type"] = "application/octet-stream"
            response.headers["Content-Disposition"] = attachment(name)
            response.headers["Cache-Control"] = "no-store"
            await response.prepare(request)
            async for chunk in upstream.content.iter_chunked(64 * 1024):
                await response.write(chunk)
            await response.write_eof()
            return response
        except (ConnectionResetError, OSError):
            return response if response is not None else web.Response(status=499)
        finally:
            upstream.release()


class DownloadView(HomeAssistantView):
    """2.7: download of a timelapse (printer) or a backed-up video (media folder).

    Plain ASCII path with an id instead of the file name and ``Content-Disposition:
    attachment`` – what the system download manager of the companion app needs to
    save the file under its real name. Signed like the other views (``auth/sign_path``).
    """
    url = DOWNLOAD_URL + "/{entry_id}/{kind}/{token}"
    name = f"api:{DOMAIN}:download"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str, kind: str, token: str) -> web.StreamResponse:
        hass = request.app["hass"]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or not hasattr(entry, "runtime_data"):
            return web.Response(status=404)
        coordinator: U1Coordinator = entry.runtime_data
        if kind == "ar":
            return await self._archive(coordinator, token)
        if kind != "tl":
            return web.Response(status=404)
        item = next((v for v in (coordinator.data.timelapses if coordinator.data else [])
                     if dl_token(f"{v.get('root')}/{v.get('path')}") == token), None)
        if item is None:
            return web.Response(status=404)
        name = item["path"].rsplit("/", 1)[-1]
        if not reachable(coordinator):
            # printer off: the backed-up copy in the media folder, if there is one
            if coordinator.archive is not None and any(v.get("file") == name for v in coordinator._archive_list):
                return await self._archive(coordinator, dl_token(name))
            return web.Response(status=503, text="Printer is off or not reachable")
        try:
            upstream = await coordinator.client.open_file(item["root"], item["path"], {})
        except MoonrakerError as err:
            _LOGGER.debug("Timelapse download %s not available: %s", item.get("path"), err)
            return web.Response(status=502)
        response: web.StreamResponse | None = None
        try:
            if upstream.status >= 400:
                return web.Response(status=upstream.status)
            response = web.StreamResponse(status=200)
            for key in ("Content-Length", "Last-Modified", "Content-Type"):
                if key in upstream.headers:
                    response.headers[key] = upstream.headers[key]
            response.headers["Content-Disposition"] = attachment(name)
            response.headers["Cache-Control"] = "no-store"
            await response.prepare(request)
            async for chunk in upstream.content.iter_chunked(64 * 1024):
                await response.write(chunk)
            await response.write_eof()
            return response
        except (ConnectionResetError, OSError):
            return response if response is not None else web.Response(status=499)
        finally:
            upstream.release()

    @staticmethod
    async def _archive(coordinator: U1Coordinator, token: str) -> web.StreamResponse:
        """A backed-up video from the media folder (works with the printer off)."""
        if coordinator.archive is None:
            return web.Response(status=404)
        item = next((v for v in coordinator._archive_list if dl_token(v.get("file", "")) == token), None)
        if item is None:
            return web.Response(status=404)
        path = coordinator.archive.folder / item["file"]
        if not path.is_file():
            return web.Response(status=404)
        return web.FileResponse(path, headers={"Content-Disposition": attachment(item["file"]),
                                               "Cache-Control": "no-store"})


class MeshView(HomeAssistantView):
    """2.7: the stored bed meshes with date/time as CSV or JSON (``/api/<domain>/mesh/{entry_id}/csv|json``).

    From the history the coordinator keeps anyway – no request to the printer.
    """
    url = MESH_URL + "/{entry_id}/{fmt}"
    name = f"api:{DOMAIN}:mesh"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str, fmt: str) -> web.Response:
        hass = request.app["hass"]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or not hasattr(entry, "runtime_data") or fmt not in ("csv", "json"):
            return web.Response(status=404)
        log = entry.runtime_data.mesh_log
        if not log:
            return web.Response(status=404, text="No bed mesh measured yet")
        stamp = dt_util.now().strftime("%Y%m%d-%H%M")
        if fmt == "csv":
            body, ctype = mesh_csv(log), "text/csv"
        else:
            body, ctype = json.dumps({"printer": entry.title, "exported_at": dt_util.now().isoformat(timespec="seconds"),
                                      "unit": "mm", "measurements": log}, ensure_ascii=False, indent=1), "application/json"
        return web.Response(text=body, content_type=ctype, charset="utf-8", headers={
            "Content-Disposition": attachment(f"u1-bed-mesh-{stamp}.{fmt}"), "Cache-Control": "no-store"})


class PushImageView(HomeAssistantView):
    """2.7: camera image of a notification with the print's figures (push_image.py).

    Kept in memory for the last few notifications; the companion app loads it
    with its login like ``/api/camera_proxy``.
    """
    url = PUSH_IMAGE_URL + "/{entry_id}/{token}.jpg"
    name = f"api:{DOMAIN}:push_image"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str, token: str) -> web.Response:
        hass = request.app["hass"]
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or not hasattr(entry, "runtime_data"):
            return web.Response(status=404)
        jpeg = (getattr(entry.runtime_data, "push_images", None) or {}).get(token)
        if jpeg is None:
            return web.Response(status=404)
        return web.Response(body=jpeg, content_type="image/jpeg", headers={"Cache-Control": "private, max-age=600"})
