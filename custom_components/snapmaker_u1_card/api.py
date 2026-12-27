"""Lean Moonraker client for the Snapmaker U1.

Reads go over HTTP. Starting a print with filament mapping goes over JSON-RPC
on the WebSocket: Snapmaker's Moonraker registers
``server.files.start_local_print`` explicitly without HTTP transport
(u1-moonraker/moonraker/components/snapmakercloud.py). This is the same path
Snapmaker Orca uses in LAN mode.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import posixpath
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import aiohttp

HTTP_TIMEOUT = aiohttp.ClientTimeout(total=15)


class MoonrakerError(Exception):
    """Moonraker answered with an error."""


class MoonrakerConnectionError(MoonrakerError):
    """Printer not reachable."""


class MoonrakerClient:
    """HTTP and JSON-RPC access to one Moonraker instance."""
    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int = 80,
        api_key: str | None = None,
    ) -> None:
        self._session = session
        self.host = host
        self.port = port
        self._headers = {"X-Api-Key": api_key} if api_key else {}
        self._ids = itertools.count(1)

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    # ── HTTP ────────────────────────────────────────────────────────────────
    async def _get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """GET a Moonraker endpoint and return its ``result`` payload."""
        try:
            async with self._session.get(
                f"{self.base_url}{path}", params=params,
                headers=self._headers, timeout=HTTP_TIMEOUT,
            ) as resp:
                body = await resp.text()
                if resp.status >= 400:
                    raise MoonrakerError(f"HTTP {resp.status} for {path}: {body[:200]}")
                data = json.loads(body)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(f"{self.host} not reachable: {err}") from err
        except ValueError as err:
            raise MoonrakerError(f"Invalid response from {path}") from err
        if isinstance(data, dict) and "error" in data:
            raise MoonrakerError(str(data["error"]))
        return data.get("result") if isinstance(data, dict) else data

    async def query_objects(
        self, *objects: str, fields: dict[str, tuple[str, ...]] | None = None
    ) -> dict[str, Any]:
        """Query printer objects; ``fields`` limits the fields per object."""
        params = {name: "" for name in objects}
        for name, wanted in (fields or {}).items():
            params[name] = ",".join(wanted)
        result = await self._get_json("/printer/objects/query", params)
        return (result or {}).get("status", {})

    async def list_files(self, root: str = "gcodes") -> list[dict[str, Any]]:
        result = await self._get_json("/server/files/list", {"root": root})
        return result if isinstance(result, list) else []

    async def list_roots(self) -> list[str]:
        result = await self._get_json("/server/files/roots")
        return [r["name"] for r in result or [] if isinstance(r, dict) and r.get("name")]

    async def object_list(self) -> list[str]:
        """Klipper's printer objects (to find optional hardware such as a chamber heater)."""
        result = await self._get_json("/printer/objects/list")
        objs = result.get("objects") if isinstance(result, dict) else None
        return [str(o) for o in objs] if isinstance(objs, list) else []

    async def server_time(self) -> Any:
        """2.4: the printer's clock (HTTP Date header of Moonraker), or None."""
        from email.utils import parsedate_to_datetime

        try:
            async with self._session.get(f"{self.base_url}/server/info", headers=self._headers,
                                         timeout=HTTP_TIMEOUT) as resp:
                date = resp.headers.get("Date")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(f"{self.host} not reachable: {err}") from err
        try:
            return parsedate_to_datetime(date) if date else None
        except (TypeError, ValueError):
            return None

    async def disk_usage(self, root: str = "gcodes") -> dict[str, Any]:
        """2.4.0b4: free space on the printer (Moonraker's ``disk_usage`` of a file root), {} if unknown."""
        result = await self._get_json("/server/files/directory", {"path": root, "extended": "false"})
        usage = result.get("disk_usage") if isinstance(result, dict) else None
        return usage if isinstance(usage, dict) else {}

    async def folders(self, path: str) -> list[str]:
        """2.7: names of the folders directly below ``path`` ("config" = the printer's configuration)."""
        result = await self._get_json("/server/files/directory", {"path": path, "extended": "false"})
        dirs = result.get("dirs") if isinstance(result, dict) else None
        return [str(d.get("dirname")) for d in dirs or [] if isinstance(d, dict)]

    async def spoolman_status(self) -> dict[str, Any]:
        """Moonraker's Spoolman state: ``spool_id`` = the spool it books right now (or None)."""
        result = await self._get_json("/server/spoolman/status")
        return result if isinstance(result, dict) else {}

    async def components(self) -> list[str]:
        """Loaded Moonraker components (``spoolman`` = Moonraker books usage itself)."""
        result = await self._get_json("/server/info")
        comps = result.get("components") if isinstance(result, dict) else None
        return [str(c) for c in comps] if isinstance(comps, list) else []

    async def klippy_ready(self) -> bool:
        """Moonraker reachable and Klipper ready."""
        result = await self._get_json("/server/info")
        return isinstance(result, dict) and result.get("klippy_state") == "ready"

    async def open_file(
        self, root: str, path: str, headers: dict[str, str] | None = None
    ) -> aiohttp.ClientResponse:
        """Open a file as a response stream (video proxy; Range is passed through).

        The caller must close the response.
        """
        url = f"{self.base_url}/server/files/{quote(root)}/{quote(path)}"
        try:
            return await self._session.get(
                url, headers={**self._headers, **(headers or {})},
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=5, sock_read=60),
            )
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    # ── Webcam ──────────────────────────────────────────────────────────────
    def resolve_url(self, url: str | None) -> str | None:
        """Absolute URL for a webcam path from Moonraker (relative or localhost)."""
        if not url:
            return None
        url = str(url).strip()
        if url.startswith("/"):
            return f"http://{self.host}{url}"
        m = re.match(r"^(https?://)(localhost|127\.0\.0\.1|0\.0\.0\.0)(:\d+)?(/.*)?$", url)
        if m:
            return f"{m.group(1)}{self.host}{m.group(3) or ''}{m.group(4) or '/'}"
        if not url.startswith(("http://", "https://")):
            return f"http://{self.host}/{url.lstrip('/')}"
        return url

    async def webcams(self) -> list[dict[str, Any]]:
        """Configured webcams (``/server/webcams/list``); empty if Moonraker has none."""
        try:
            result = await self._get_json("/server/webcams/list")
        except MoonrakerConnectionError:
            raise
        except MoonrakerError:
            return []
        cams = (result or {}).get("webcams") if isinstance(result, dict) else None
        return [c for c in cams or [] if isinstance(c, dict) and c.get("enabled", True)]

    async def webrtc_signal(self, url: str, body: dict[str, Any]) -> Any:
        """One signalling step of camera-streamer's WebRTC protocol (paxx12 v4l2-mpp).

        The printer sends no CORS headers, so the card cannot talk to it from
        the browser; Home Assistant relays the few small JSON messages. The
        video itself then flows directly between the browser and the printer.
        """
        try:
            async with self._session.post(url, json=body, headers=self._headers,
                                          timeout=aiohttp.ClientTimeout(total=10)) as resp:
                text = await resp.text()
                if resp.status >= 400:
                    raise MoonrakerError(f"HTTP {resp.status}: {text[:200]}")
                return json.loads(text) if text.strip() else {}
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(f"{self.host} not reachable: {err}") from err
        except ValueError as err:
            raise MoonrakerError("Invalid WebRTC answer") from err

    async def screen_touch(self, url: str, action: str, x: int, y: int) -> None:
        """One touch on paxx12's display mirror (``POST /screen/touch``, panel pixels)."""
        try:
            async with self._session.post(url, params={"a": action, "x": x, "y": y}, headers=self._headers,
                                          timeout=aiohttp.ClientTimeout(total=3)) as resp:
                if resp.status >= 400:
                    raise MoonrakerError(f"HTTP {resp.status}: {(await resp.text())[:200]}")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(f"{self.host} not reachable: {err}") from err

    async def fetch_image(self, url: str, timeout: float = 5) -> bytes | None:
        """A JPEG/PNG from ``url`` or None (HTTP error, not an image, timeout)."""
        try:
            async with self._session.get(
                url, headers=self._headers, timeout=aiohttp.ClientTimeout(total=timeout)
            ) as resp:
                if resp.status >= 400:
                    return None
                blob = await resp.read()
        except (aiohttp.ClientError, TimeoutError):
            return None
        return blob if blob[:2] == b"\xff\xd8" or blob[:4] == b"\x89PNG" else None

    async def first_mjpeg_frame(self, url: str, timeout: float = 3) -> bytes | None:
        """First JPEG of an MJPEG stream, or None if it is no live stream."""
        try:
            async with self._session.get(
                url, headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=timeout, sock_connect=timeout),
            ) as resp:
                ctype = resp.headers.get("Content-Type", "").lower()
                if resp.status >= 400 or not ctype.startswith("multipart/x-mixed-replace"):
                    return None
                buf = b""
                async for chunk in resp.content.iter_chunked(16 * 1024):
                    buf += chunk
                    start = buf.find(b"\xff\xd8")
                    end = buf.find(b"\xff\xd9", start + 2) if start >= 0 else -1
                    if end > 0:
                        return buf[start:end + 2]
                    if len(buf) > 4 * 1024 * 1024:
                        return None
        except (aiohttp.ClientError, TimeoutError):
            return None
        return None

    async def open_stream(self, url: str) -> aiohttp.ClientResponse:
        """Open an MJPEG stream (the caller closes it)."""
        try:
            return await self._session.get(
                url, headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=5, sock_read=15),
            )
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    async def file_metadata(self, filename: str) -> dict[str, Any]:
        result = await self._get_json("/server/files/metadata", {"filename": filename})
        return result if isinstance(result, dict) else {}

    async def read_tail(self, relative: str, size: int, root: str = "gcodes") -> bytes:
        """The last ``size`` bytes of a file (HTTP Range; without Range support the
        whole file is streamed and only its end is kept)."""
        url = f"{self.base_url}/server/files/{quote(root)}/{quote(relative)}"
        try:
            async with self._session.get(
                url, headers={**self._headers, "Range": f"bytes=-{int(size)}"},
                timeout=aiohttp.ClientTimeout(total=120, sock_connect=10, sock_read=30),
            ) as resp:
                if resp.status >= 400:
                    raise MoonrakerError(f"HTTP {resp.status} for {root}/{relative}")
                if resp.status == 206:
                    return (await resp.read())[-size:]
                tail = bytearray()
                async for chunk in resp.content.iter_chunked(256 * 1024):
                    tail += chunk
                    if len(tail) > 2 * size:
                        del tail[:-size]
                return bytes(tail[-size:])
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    async def download(self, relative: str, root: str = "gcodes") -> bytes:
        """Download a small file completely into memory."""
        url = f"{self.base_url}/server/files/{quote(root)}/{quote(relative)}"
        try:
            async with self._session.get(
                url, headers=self._headers, timeout=HTTP_TIMEOUT
            ) as resp:
                if resp.status >= 400:
                    raise MoonrakerError(f"HTTP {resp.status} for {root}/{relative}")
                return await resp.read()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    async def download_to(self, root: str, relative: str, target: Path, hass: Any) -> int:
        """Stream a large file (video, G-code) to ``target``.

        Writes to ``<target>.part`` first and renames at the end, so an
        aborted download never leaves a half file under the real name.
        """
        url = f"{self.base_url}/server/files/{quote(root)}/{quote(relative)}"
        part = target.with_name(target.name + ".part")
        await hass.async_add_executor_job(lambda: target.parent.mkdir(parents=True, exist_ok=True))
        fh = await hass.async_add_executor_job(part.open, "wb")
        size = 0
        try:
            async with self._session.get(
                url, headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=60),
            ) as resp:
                if resp.status >= 400:
                    raise MoonrakerError(f"HTTP {resp.status} for {root}/{relative}")
                buf = bytearray()
                async for chunk in resp.content.iter_chunked(256 * 1024):
                    buf += chunk
                    if len(buf) >= 4 * 1024 * 1024:
                        await hass.async_add_executor_job(fh.write, bytes(buf))
                        size += len(buf)
                        buf.clear()
                if buf:
                    await hass.async_add_executor_job(fh.write, bytes(buf))
                    size += len(buf)
        except (aiohttp.ClientError, TimeoutError) as err:
            await hass.async_add_executor_job(fh.close)
            await hass.async_add_executor_job(lambda: part.unlink(missing_ok=True))
            raise MoonrakerConnectionError(str(err)) from err
        except BaseException:
            await hass.async_add_executor_job(fh.close)
            await hass.async_add_executor_job(lambda: part.unlink(missing_ok=True))
            raise
        await hass.async_add_executor_job(fh.close)
        await hass.async_add_executor_job(part.replace, target)
        return size

    async def upload(self, source: Path, path: str, root: str = "gcodes") -> dict[str, Any]:
        """Upload a local file to ``root/path`` (missing subfolders are created)."""
        folder, name = posixpath.split(path.lstrip("/"))
        form = aiohttp.FormData()
        form.add_field("root", root)
        if folder:
            form.add_field("path", folder)
        # aiohttp reads file objects in the executor; the file stays open until done.
        fh = await asyncio.get_running_loop().run_in_executor(None, source.open, "rb")
        try:
            form.add_field("file", fh, filename=name, content_type="application/octet-stream")
            async with self._session.post(
                f"{self.base_url}/server/files/upload", data=form, headers=self._headers,
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=120),
            ) as resp:
                body = await resp.text()
                if resp.status >= 400:
                    raise MoonrakerError(f"Upload refused (HTTP {resp.status}): {body[:200]}")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(f"Upload to {self.host}: {err}") from err
        finally:
            await asyncio.get_running_loop().run_in_executor(None, fh.close)
        try:
            data = json.loads(body)
        except ValueError:
            return {}
        return data.get("result", data) if isinstance(data, dict) else {}

    async def move_file(self, source: str, dest: str, root: str = "gcodes") -> None:
        """Rename/move a file; missing target folders are created."""
        folder = posixpath.dirname(dest.lstrip("/"))
        # Moonraker does not create target folders when moving, and only one level at a time
        parts = folder.split("/") if folder else []
        for depth in range(1, len(parts) + 1):
            try:
                async with self._session.post(
                    f"{self.base_url}/server/files/directory", json={"path": f"{root}/{'/'.join(parts[:depth])}"},
                    headers=self._headers, timeout=HTTP_TIMEOUT,
                ):
                    pass  # 400 = already exists
            except (aiohttp.ClientError, TimeoutError) as err:
                raise MoonrakerConnectionError(str(err)) from err
        url = f"{self.base_url}/server/files/move"
        body = {"source": f"{root}/{source.lstrip('/')}", "dest": f"{root}/{dest.lstrip('/')}"}
        try:
            async with self._session.post(url, json=body, headers=self._headers, timeout=HTTP_TIMEOUT) as resp:
                text = await resp.text()
                if resp.status >= 400:
                    raise MoonrakerError(f"Move refused (HTTP {resp.status}): {text[:200]}")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    async def temperature_store(self) -> dict[str, Any]:
        """Temperature history Moonraker keeps anyway (1/s, 20 min)."""
        # monitors: the stepper drivers (tmc2240) report a temperature too
        result = await self._get_json("/server/temperature_store", {"include_monitors": "true"})
        return result if isinstance(result, dict) else {}

    async def delete_file(self, path: str, root: str = "gcodes") -> None:
        """Delete a file below a Moonraker root; a missing file is not an error."""
        url = f"{self.base_url}/server/files/{quote(root)}/{quote(path.lstrip('/'))}"
        try:
            async with self._session.delete(url, headers=self._headers, timeout=HTTP_TIMEOUT) as resp:
                if resp.status >= 400 and resp.status != 404:
                    raise MoonrakerError(f"Delete refused (HTTP {resp.status})")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    async def firmware_version(self) -> str | None:
        """Installed firmware: product_info (Snapmaker Moonraker), else the Klipper version."""
        try:
            result = await self._get_json("/machine/system_info")
            prod = ((result or {}).get("system_info") or {}).get("product_info") or {}
            ver = prod.get("firmware_version") or prod.get("software_version")
            # Real version numbers only; otherwise (e.g. "?") use the Klipper version
            if isinstance(ver, str) and re.search(r"\d+\.\d+", ver) and ver != "0.0.0":
                return ver
        except MoonrakerError:
            pass
        info = await self._get_json("/printer/info")
        ver = (info or {}).get("software_version") if isinstance(info, dict) else None
        return ver if isinstance(ver, str) and ver else None

    async def firmware_settings(self) -> tuple[int, Any]:
        """2.4: paxx12's settings (``/firmware-config/api/settings``), read only: (HTTP status, JSON or None)."""
        url = f"http://{self.host}/firmware-config/api/settings"
        try:
            async with self._session.get(url, headers=self._headers, timeout=HTTP_TIMEOUT) as resp:
                if resp.status != 200:
                    return resp.status, None
                try:
                    return 200, await resp.json(content_type=None)
                except (aiohttp.ContentTypeError, ValueError):
                    return 200, None
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    async def firmware_config(self) -> tuple[int, Any]:
        """paxx12 Extended Firmware's status (``/firmware-config/api/status``): (HTTP status, JSON or None).

        200 = paxx12 with data, 401 = needs a login (Fluidd), 502 = its service is off
        (advanced mode), 404 = not there (stock firmware).
        """
        url = f"http://{self.host}/firmware-config/api/status"
        try:
            async with self._session.get(url, headers=self._headers, timeout=HTTP_TIMEOUT) as resp:
                if resp.status != 200:
                    return resp.status, None
                try:
                    return 200, await resp.json(content_type=None)
                except (aiohttp.ContentTypeError, ValueError):
                    return 200, None
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(str(err)) from err

    async def cpu_count(self) -> int | None:
        """Number of CPU cores (to put the system load into context)."""
        result = await self._get_json("/machine/system_info")
        info = ((result or {}).get("system_info") or {}).get("cpu_info") or {}
        count = info.get("cpu_count")
        return int(count) if isinstance(count, int) and count > 0 else None

    async def history(self, limit: int = 1000) -> list[dict[str, Any]]:
        """Finished jobs from Moonraker's [history], newest first."""
        result = await self._get_json("/server/history/list", {"limit": limit, "order": "desc"})
        jobs = (result or {}).get("jobs") if isinstance(result, dict) else None
        return [j for j in jobs or [] if isinstance(j, dict)]

    async def history_totals(self) -> dict[str, Any]:
        result = await self._get_json("/server/history/totals")
        totals = (result or {}).get("job_totals") if isinstance(result, dict) else None
        return totals if isinstance(totals, dict) else {}

    async def print_action(self, action: str) -> None:
        """pause | resume | cancel via JSON-RPC (Moonraker: printer.print.<action>)."""
        await self.rpc(f"printer.print.{action}", response_timeout=30)

    async def emergency_stop(self) -> None:
        """Klipper's emergency stop (needs a firmware restart afterwards)."""
        await self.rpc("printer.emergency_stop", response_timeout=10)

    async def proc_stats(self) -> dict[str, Any]:
        """Moonraker's process and system statistics (memory, CPU)."""
        result = await self._get_json("/machine/proc_stats")
        return result if isinstance(result, dict) else {}

    async def job_queue_state(self) -> str | None:
        """State of Moonraker's job queue (ready / loading / starting / paused)."""
        result = await self._get_json("/server/job_queue/status")
        state = result.get("queue_state") if isinstance(result, dict) else None
        return str(state) if state else None

    async def gcode(self, script: str, timeout: float = 30) -> None:
        """Run a G-code script (JSON-RPC printer.gcode.script); firmware errors raise."""
        await self.rpc("printer.gcode.script", {"script": script}, response_timeout=timeout)

    async def gcode_store(self, count: int = 100) -> list[dict[str, Any]]:
        """Last commands and printer responses Moonraker keeps (console history)."""
        result = await self._get_json("/server/gcode_store", {"count": count})
        store = (result or {}).get("gcode_store") if isinstance(result, dict) else None
        return store if isinstance(store, list) else []

    async def camera_wake(self) -> None:
        """Ask Snapmaker's camera service to (keep) stream(ing) in LAN mode.

        Same call the Snapmaker app makes (u1-moonraker repeater.py proxies
        camera.start_monitor to the closed camera service). Without it the
        stock firmware stops the camera after a while.
        """
        await self.rpc("camera.start_monitor", {"domain": "lan", "interval": 0, "req_id": next(self._ids)},
                       response_timeout=10)

    def websocket(self) -> Any:
        """Persistent WebSocket connection (context manager) for the live subscription."""
        return self._session.ws_connect(
            f"ws://{self.host}:{self.port}/websocket", headers=self._headers, heartbeat=30,
            timeout=aiohttp.ClientWSTimeout(ws_close=10),
        )

    # ── WebSocket JSON-RPC ──────────────────────────────────────────────────
    async def rpc(self, method: str, params: dict[str, Any] | None = None,
                  response_timeout: float = 60) -> Any:
        """Single JSON-RPC call; the connection is closed afterwards.

        Moonraker keeps sending notify_* messages on the same connection;
        only the response with the matching id counts. No heartbeat: the call is short and
        ``response_timeout`` ends it anyway – and with aiohttp 3.14 (HA 2026.12) a heartbeat
        timer could be re-armed by data arriving while the socket closes and outlive it.
        """
        req_id = next(self._ids)
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}, "id": req_id}
        url = f"ws://{self.host}:{self.port}/websocket"
        try:
            async with self._session.ws_connect(
                url, headers=self._headers,
                timeout=aiohttp.ClientWSTimeout(ws_close=10),
            ) as ws:
                await ws.send_json(payload)
                async with asyncio.timeout(response_timeout):
                    async for msg in ws:
                        if msg.type != aiohttp.WSMsgType.TEXT:
                            if msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                                break
                            continue
                        data = json.loads(msg.data)
                        if data.get("id") != req_id:
                            continue
                        if "error" in data:
                            err = data["error"]
                            text = err.get("message") if isinstance(err, dict) else str(err)
                            raise MoonrakerError(text or "Unknown error")
                        return data.get("result")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(f"WebSocket to {self.host}: {err}") from err
        raise MoonrakerConnectionError("WebSocket closed without a response")

    async def start_print(
        self,
        path: str,
        map_table: str | None = None,
        bed_leveling: bool | None = None,
        flow_calibration: bool | None = None,
        timelapse: bool | None = None,
        plate: int = 1,
    ) -> dict[str, Any]:
        """Start a print the way Snapmaker Orca does.

        The option keys end up upper-cased as parameters of
        SDCARD_PRINT_FILE_WITH_PARAMETERS (klippy_apis.start_print_advanced)
        and are evaluated by SET_PRINT_TASK_PARAMETERS.
        """
        options: dict[str, Any] = {}
        if map_table:
            options["map_table"] = map_table
        if bed_leveling is not None:
            options["bed_level"] = int(bool(bed_leveling))
        if flow_calibration is not None:
            options["flow_calibrate"] = int(bool(flow_calibration))
        if timelapse is not None:
            options["time_lapse_camera"] = int(bool(timelapse))

        params: dict[str, Any] = {"path": path.lstrip("/"), "print_plate": plate}
        if options:
            params["options"] = options
        result = await self.rpc("server.files.start_local_print", params)
        if isinstance(result, dict) and result.get("state") not in (None, "success"):
            raise MoonrakerError(result.get("message") or str(result))
        return result if isinstance(result, dict) else {"state": "success"}


class SpoolmanClient:
    """Minimal Spoolman client (API v1)."""

    def __init__(self, session: aiohttp.ClientSession, url: str) -> None:
        self._session = session
        url = url.strip().rstrip("/")
        if not url.startswith(("http://", "https://")):
            url = f"http://{url}"
        self.url = url.removesuffix("/api/v1")

    async def _request(self, method: str, path: str, timeout: float = 10, **kwargs: Any) -> Any:
        """Call the Spoolman API and return the decoded JSON."""
        try:
            async with self._session.request(
                method, f"{self.url}/api/v1{path}", timeout=aiohttp.ClientTimeout(total=timeout), **kwargs
            ) as resp:
                body = await resp.text()
                if resp.status >= 400:
                    raise MoonrakerError(f"Spoolman HTTP {resp.status}: {body[:200]}")
                return json.loads(body) if body else None
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MoonrakerConnectionError(f"Spoolman not reachable: {err}") from err
        except ValueError as err:
            raise MoonrakerError("Invalid response from Spoolman") from err

    async def info(self) -> dict[str, Any]:
        return await self._request("GET", "/info") or {}

    async def spools(self) -> list[dict[str, Any]]:
        result = await self._request("GET", "/spool", params={"allow_archived": "false"})
        return result if isinstance(result, list) else []

    async def archived_spools(self) -> list[dict[str, Any]]:
        """2.4: only the archived spools (asked for by the card on demand, not polled)."""
        result = await self._request("GET", "/spool", params={"allow_archived": "true"})
        return [s for s in result if isinstance(s, dict) and s.get("archived")] if isinstance(result, list) else []

    async def set_archived(self, spool_id: int, archived: bool) -> dict[str, Any]:
        """2.4: archive a spool (hidden from lists, history kept) or bring it back."""
        return await self._request("PATCH", f"/spool/{int(spool_id)}", json={"archived": bool(archived)})

    async def delete_spool(self, spool_id: int) -> None:
        """2.4: delete a spool for good (Spoolman also drops its usage history)."""
        await self._request("DELETE", f"/spool/{int(spool_id)}")

    async def spool(self, spool_id: int) -> dict[str, Any]:
        """2.4.0b3: one spool with filament and vendor (edit form, on demand)."""
        result = await self._request("GET", f"/spool/{int(spool_id)}")
        if not isinstance(result, dict):
            raise MoonrakerError(f"Spoolman did not return spool {spool_id}")
        return result

    async def fields(self, entity: str) -> list[dict[str, Any]]:
        """2.4.0b3: the user's own extra fields of ``spool``, ``filament`` or ``vendor``."""
        if entity not in ("spool", "filament", "vendor"):
            raise ValueError(entity)
        result = await self._request("GET", f"/field/{entity}")
        return result if isinstance(result, list) else []

    async def count_spools(self, filament_id: int) -> int:
        """2.4.0b3: how many spools (archived too) use this filament – shown before editing it."""
        result = await self._request("GET", "/spool", params={"filament.id": int(filament_id), "allow_archived": "true"})
        return len(result) if isinstance(result, list) else 0

    async def update(self, kind: str, obj_id: int, data: dict[str, Any]) -> dict[str, Any]:
        """2.4.0b3: PATCH a spool or filament with the given fields only."""
        if kind not in ("spool", "filament"):
            raise ValueError(kind)
        result = await self._request("PATCH", f"/{kind}/{int(obj_id)}", json=data)
        return result if isinstance(result, dict) else {}

    async def use_weight(self, spool_id: int, grams: float) -> dict[str, Any]:
        return await self._request("PUT", f"/spool/{int(spool_id)}/use", json={"use_weight": round(grams, 2)})

    async def vendors(self) -> list[dict[str, Any]]:
        result = await self._request("GET", "/vendor")
        return result if isinstance(result, list) else []

    async def filaments(self) -> list[dict[str, Any]]:
        result = await self._request("GET", "/filament")
        return result if isinstance(result, list) else []

    async def external_filaments(self) -> list[dict[str, Any]]:
        """SpoolmanDB catalogue (Spoolman 0.18+); large, so a longer timeout."""
        result = await self._request("GET", "/external/filament", timeout=30)
        return result if isinstance(result, list) else []

    async def create(self, kind: str, data: dict[str, Any]) -> dict[str, Any]:
        """POST /vendor, /filament or /spool; returns the created object."""
        if kind not in ("vendor", "filament", "spool"):
            raise ValueError(kind)
        result = await self._request("POST", f"/{kind}", json=data)
        if not isinstance(result, dict) or not isinstance(result.get("id"), int):
            raise MoonrakerError(f"Spoolman did not return the new {kind}")
        return result

    async def set_remaining(self, spool_id: int, grams: float) -> dict[str, Any]:
        """Set the remaining filament weight of a spool (after weighing it)."""
        return await self._request("PATCH", f"/spool/{int(spool_id)}", json={"remaining_weight": round(grams, 1)})
