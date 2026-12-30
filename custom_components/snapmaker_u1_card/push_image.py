"""2.7: camera image of a notification with the print's key figures written into it.

Option ``notify_image_info`` (off by default). Only when a notification goes out:
the camera image is fetched once, a dark band with two lines is drawn at the bottom
(progress, layer, end · head, temperatures, next pause) and the JPEG is kept in memory
for a few minutes. The notification then points at ``PUSH_IMAGE_URL/<entry>/<id>.jpg``
instead of ``/api/camera_proxy/…`` – the companion app loads it with its own login,
like the camera image before. Without a camera image or on any error the plain camera
image is used.

Rendering is blocking (Pillow, part of Home Assistant core) and runs in the executor.
"""

from __future__ import annotations

import io
import logging
import unicodedata
from typing import Any

from homeassistant.util import dt as dt_util

from .i18n import lang_code, tr

_LOGGER = logging.getLogger(__name__)

MAX_WIDTH = 1280  # larger frames are scaled down (a notification shows ~ 1000 px at most)
# Images kept in memory, per kind (first letter of the id). Separate, so that the progress
# notification (one image a minute at home) does not push out the image of an event that
# a phone or browser loads hours later.
KEEP = {"p": 3, "e": 20}  # progress, events


def _temp(value: Any, target: Any) -> str | None:
    if not isinstance(value, (int, float)):
        return None
    if isinstance(target, (int, float)) and target > 0:
        return f"{round(value)}/{round(target)} °C"
    return f"{round(value)} °C"


def _span(seconds: float) -> str:
    mins = max(0, round(seconds / 60))
    return f"{mins // 60} h {mins % 60:02d} min" if mins >= 60 else f"{mins} min"


def _plain(text: str) -> str:
    """Letters without accents; "°" and "·" are in the font and stay."""
    text = text.replace("ı", "i").replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def overlay_lines(status: dict[str, Any], info: dict[str, Any], lang: Any) -> list[str]:
    """The two text lines from the poll status and the coordinator's figures.

    ``info``: progress (0–1), layer, total_layers, remaining (s), eta (epoch s),
    active_head (0–3), next_pause ({in_s, layer}), state. Missing values are left out.
    """
    # 2.7.1: the font Pillow brings knows neither accents nor Chinese characters (empty
    # boxes): letters without accents ("Tete 2"), and English instead of Chinese
    code = "en" if lang_code(lang) == "zh" else lang_code(lang)

    def t(de: str, en: str, **values: Any) -> str:
        return _plain(tr(code, de, en, **values))

    first: list[str] = []
    progress = info.get("progress")
    if isinstance(progress, (int, float)):
        first.append(f"{max(0, min(100, int(progress * 100)))} %")
    layer, total = info.get("layer"), info.get("total_layers")
    if isinstance(layer, int) and isinstance(total, int) and total > 0:
        first.append(f"{t('Schicht', 'Layer')} {layer}/{total}")
    if info.get("state") == "paused":
        first.append(t("Pausiert", "Paused"))
    elif isinstance(info.get("remaining"), (int, float)) and isinstance(info.get("eta"), (int, float)):
        end = dt_util.as_local(dt_util.utc_from_timestamp(info["eta"]))  # HA's time zone
        first.append(f"{t('noch {time}', '{time} left', time=_span(info['remaining']))} · {t('fertig ~', 'done ~')}{end:%H:%M}")
    second: list[str] = []
    head = info.get("active_head")
    if isinstance(head, int):
        name = "extruder" if head == 0 else f"extruder{head}"
        ext = status.get(name) or {}
        nozzle = _temp(ext.get("temperature"), ext.get("target"))
        second.append(f"{t('Kopf', 'Head')} {head + 1}" + (f" {nozzle}" if nozzle else ""))
    bed = status.get("heater_bed") or {}
    bed_t = _temp(bed.get("temperature"), bed.get("target"))
    if bed_t:
        second.append(f"{t('Bett', 'Bed')} {bed_t}")
    pause = info.get("next_pause")
    if isinstance(pause, dict) and isinstance(pause.get("in_s"), (int, float)):
        second.append(f"{t('Pause in', 'Pause in')} {_span(pause['in_s'])}"
                      + (f" ({t('Schicht', 'Layer')} {pause['layer']})" if pause.get("layer") else ""))
    return [" · ".join(x) for x in (first, second) if x]


def render_overlay(jpeg: bytes, lines: list[str]) -> bytes:
    """Draw ``lines`` on a dark band at the bottom of the image; returns a JPEG (blocking)."""
    from PIL import Image, ImageDraw, ImageFont

    with Image.open(io.BytesIO(jpeg)) as src:
        img = src.convert("RGB")
    if img.width > MAX_WIDTH:
        img = img.resize((MAX_WIDTH, round(img.height * MAX_WIDTH / img.width)))
    size = max(14, round(img.width / 34))
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:  # Pillow without FreeType: fixed bitmap font
        font = ImageFont.load_default()
    pad = round(size * 0.6)
    line_h = round(size * 1.35)
    band = pad * 2 + line_h * len(lines)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, img.height - band, img.width, img.height), fill=(0, 0, 0, 150))
    y = img.height - band + pad
    for i, text in enumerate(lines):
        # first line brighter: progress and end are what one looks for
        draw.text((pad, y), text, font=font, fill=(255, 255, 255, 255) if i == 0 else (220, 220, 220, 255))
        y += line_h
    out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=82)
    return buf.getvalue()
