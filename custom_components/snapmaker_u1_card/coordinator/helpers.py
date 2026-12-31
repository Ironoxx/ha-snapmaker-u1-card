"""Constants and pure helper functions used by the coordinator mixins."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from ..i18n import decimal, tr

_LOGGER = logging.getLogger(__name__)


STORE_VERSION = 1
POLL_S = 3  # poll interval while shutting down
EARLY_PHOTO_DELAY_S = 2  # result photo: file position runs ahead of the motion
PHOTO_WAIT_S = 15  # result photo: wait at most this long for the head to clear the part
PHOTO_MARGIN_MM = 25  # head this far outside the parts' outline = part visible
PHOTO_NOTIFY_WAIT_S = 20  # "print finished" waits this long for the result photo
PHOTO_BED_DROP_MM = 15  # bed already this far down: take the photo anyway
FILES_PRINTING_S = 600  # file list interval during a print
BOOT_POLL_S = 5  # poll interval while booting
AUTO_OFF_RESULTS = ("complete", "cancelled")

RESULT_TEXT = {
    "complete": "Druck fertig",
    "cancelled": "Druck abgebrochen",
    "error": "Druckfehler",
    "paused": "Druck pausiert",
    "queue": "Nächster Auftrag wartet",
    "alert": "Meldung vom Drucker",
    "first_layer": "Erste Schicht fertig",
    "almost_done": "Gleich fertig",
    "last_layers": "Letzte Schichten",
    "spool_low": "Filament reicht nicht",
    "spool_runout": "Spule läuft gleich leer",
    "bed_cool": "Teil entnehmbar",
    "chamber_ready": "Kammer ist warm",
    "cancel_confirm": "Druck abbrechen?",
    "maintenance": "Wartung fällig",
    "idle_off": "Wird gleich ausgeschaltet",
    "smoke": "Rauchmelder-Alarm",
}
RESULT_TEXT_EN = {
    "complete": "Print finished",
    "cancelled": "Print cancelled",
    "error": "Print error",
    "paused": "Print paused",
    "queue": "Next job waiting",
    "alert": "Printer message",
    "first_layer": "First layer done",
    "almost_done": "Almost done",
    "last_layers": "Last layers",
    "spool_low": "Not enough filament",
    "spool_runout": "Spool about to run out",
    "bed_cool": "Part ready to remove",
    "chamber_ready": "Chamber is warm",
    "cancel_confirm": "Cancel print?",
    "maintenance": "Maintenance due",
    "idle_off": "Switching off soon",
    "smoke": "Smoke alarm",
}



def _write(target: Path, blob: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_bytes(blob)
    tmp.replace(target)



def head_index(name: Any) -> int | None:
    """'extruder' -> 0, 'extruder2' -> 2; otherwise None."""
    if not isinstance(name, str) or not name.startswith("extruder"):
        return None
    rest = name[len("extruder"):]
    if rest == "":
        return 0
    return int(rest) if rest.isdigit() else None


def _position(vsd: dict[str, Any], meta: dict[str, Any] | None) -> int | None:
    """File position; if it does not match the file (different version), use the progress."""
    pos, progress = vsd.get("file_position"), vsd.get("progress")
    size = (meta or {}).get("size")
    if isinstance(pos, (int, float)) and (not size or 0 <= pos <= size):
        return int(pos)
    if isinstance(progress, (int, float)) and size:
        return int(progress * size)
    return None


_RELEASE = re.compile(r"Release firmware version v?(\d+\.\d+(?:\.\d+)?)", re.IGNORECASE)


def version_tuple(text: str | None) -> tuple[int, ...]:
    """Numeric part of a version string for comparisons ("v1.6.0-12" -> (1, 6, 0))."""
    m = re.search(r"(\d+(?:\.\d+)+)", text or "")
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def latest_release(commits: Any) -> dict[str, Any] | None:
    """Newest "Release firmware version x.y.z" commit from a GitHub commit list."""
    best = None
    for c in commits if isinstance(commits, list) else []:
        msg = ((c.get("commit") or {}).get("message") or "").splitlines()[0] if isinstance(c, dict) else ""
        m = _RELEASE.search(msg)
        if not m:
            continue
        item = {"version": m.group(1), "url": c.get("html_url"),
                "date": ((c.get("commit") or {}).get("committer") or {}).get("date")}
        if best is None or version_tuple(item["version"]) > version_tuple(best["version"]):
            best = item
    return best


def _takeover(slots: list[dict[str, Any]], head: int, ptc: dict[str, Any]) -> int | None:
    """Head the firmware refills from automatically when a spool runs empty (or None)."""
    if not ptc.get("auto_replenish_filament", True):
        return None
    me = next((s for s in slots if s.get("index") == head), None)
    if not me or not me.get("type"):
        return None
    ignore_color = bool(ptc.get("replenish_ignore_color"))
    for slot in slots:
        if slot.get("index") == head or not slot.get("loaded"):
            continue
        if slot.get("type") != me.get("type"):
            continue
        if not ignore_color and (slot.get("color") or "").upper() != (me.get("color") or "").upper():
            continue
        return slot["index"]
    return None


def remaining_seconds(duration: Any, progress: Any) -> float | None:
    """Remaining time from elapsed time and file progress (rough, from 5 %)."""
    if not isinstance(duration, (int, float)) or not isinstance(progress, (int, float)):
        return None
    if not 0.05 <= progress < 1 or duration <= 0:
        return None
    return duration * (1 - progress) / progress


# 2.7: result events whose notification carries the print's name in the title
RESULT_EVENTS = ("complete", "cancelled", "error")
# 2.7 (#41): status bar symbol of all notifications (Android companion app)
NOTIFY_ICON = "mdi:printer-3d-nozzle"
NAME_MAX = 40


# 2.7: why the firmware paused (print_stats.message) – keywords, German, English.
# Snapmaker writes e.g. "detected dirty bed" after the bed check at the print start.
PAUSE_REASONS = (
    (("dirty bed", "clean_bed", "clean bed", "foreign"), "Fremdkörper auf dem Bett", "Foreign object on the bed"),
    # 2.7.2 (#51): the firmware calls it "noodle"
    (("spaghetti", "noodle"), "Spaghetti erkannt", "Spaghetti detected"),
    (("dirty nozzle",), "Verschmutzte Düse erkannt", "Dirty nozzle detected"),
    (("wraphead",), "Filament um den Druckkopf gewickelt", "Filament wrapped around the print head"),
    (("residue",), "Rückstände im Druck", "Residue in the print"),
    (("runout", "run out"), "Filament leer", "Filament ran out"),
    (("tangle",), "Filament verheddert", "Filament tangled"),
    (("plate",), "Druckplatte prüfen", "Check the build plate"),
)


def pause_reason(message: str | None, lang: Any = "de") -> str | None:
    """Readable pause reason from the firmware message; unknown ones as they are."""
    if not message or not str(message).strip():
        return None
    text = str(message).strip()
    low = text.lower()
    if low in ("paused", "pause", "print paused"):
        return None  # says nothing more than the title
    for keys, de_text, en_text in PAUSE_REASONS:
        if any(k in low for k in keys):
            return tr(lang, de_text, en_text)
    return short_name(text[:1].upper() + text[1:], 60)


def short_name(name: str, limit: int = NAME_MAX) -> str:
    """A long file name shortened for the notification title ("Sehr langer Na…")."""
    name = name.strip()
    return name if len(name) <= limit else name[: limit - 1].rstrip(" _-.") + "…"


def event_title(event: str, lang: Any = "de") -> str:
    """Title of an event ("Print finished"); unknown ones as they are."""
    return tr(lang, RESULT_TEXT[event], RESULT_TEXT_EN[event]) if event in RESULT_TEXT else event


def notify_message(info: dict[str, Any], lang: Any = "de", currency: str = "€") -> str:
    """Short text for the notification."""
    def t(de: str, en: str, **values: Any) -> str:
        return tr(lang, de, en, **values)

    name = str(info.get("name") or info.get("file") or t("Druck", "Print"))
    if info.get("text"):
        # 2.5.0b2: scheduled-job texts carry the name themselves ("{name} · 07:30: …")
        return info["text"] if info.get("named") else f"{info['text']}\n{name}"
    if info.get("runout"):
        r = info["runout"]
        text = t("Kopf {head}: Spule in etwa {min} min leer.", "Head {head}: spool empty in about {min} min.",
                 head=r["head"], min=r["minutes"])
        after = (t("Kopf {head} (gleiches Filament) übernimmt automatisch.",
                   "Head {head} (same filament) takes over automatically.", head=r["takeover"]) if r.get("takeover")
                 else t("Ohne gleiches Filament auf einem anderen Kopf pausiert der Druck.",
                        "Without the same filament on another head the print will pause."))
        return f"{text} {after}\n{name}"
    if info.get("bed") is not None:
        return t("{name} – Bett {bed} °C, Teil kann runter.", "{name} – bed {bed} °C, part can be removed.",
                 name=name, bed=info["bed"])
    if info.get("chamber") is not None:
        c = info["chamber"]
        return t("{device}: {temp} °C erreicht (Soll {target} °C).", "{device}: {temp} °C reached (target {target} °C).",
                 device=c["device"], temp=c["temp"], target=c["target"])
    if info.get("total") and info.get("layer"):
        # 2.4.2 (#20): last layers
        return t("{name} – Schicht {layer} von {total}", "{name} – layer {layer} of {total}",
                 name=name, layer=info["layer"], total=info["total"])
    if info.get("left_min"):
        return t("{name} – noch etwa {min} min", "{name} – about {min} min left", name=name, min=info["left_min"])
    if info.get("short"):
        rows = [
            t("Kopf {head}: braucht {need} g, Spule hat {rest} g", "Head {head}: needs {need} g, spool has {rest} g",
              head=s["head"], need=s["need"], rest=s["rest"])
            for s in info["short"]
        ]
        return f"{name}\n" + "\n".join(rows)
    if info.get("queue"):
        return t("{name} – Druckbett räumen und in der Karte starten ({count} in der Warteschlange).",
                 "{name} – clear the bed and start it from the card ({count} queued).",
                 name=info.get("name"), count=info["queue"])
    # 2.7: with name_in_title the name is in the title already – only the figures here
    parts = [] if info.get("name_in_title") else [str(info.get("name") or info.get("file") or t("Druck", "Print"))]
    duration = info.get("duration")
    if duration:
        hours, rest = divmod(int(duration), 3600)
        parts.append(f"{hours} h {rest // 60} min" if hours else f"{rest // 60} min")
    if info.get("filament_g") is not None:
        parts.append(f"{info['filament_g']:.0f} g")
    if info.get("energy") is not None:
        parts.append(decimal(lang, f"{info['energy']:.2f} kWh"))
    if info.get("total_cost") is not None:
        parts.append(decimal(lang, f"{info['total_cost']:.2f}") + f" {currency}")
    # One pick of the only head is no change worth mentioning
    if (info.get("switches") or 0) > 1:
        parts.append(t("{count} Kopfwechsel", "{count} tool changes", count=info["switches"]))
    if not parts:
        # no figures (e.g. cancelled right away): the full name, the text must not be empty
        return str(info.get("name") or info.get("file") or t("Druck", "Print"))
    return " · ".join(parts)


def _prune_dir(folder: Path, keep: set[str]) -> None:
    """Delete all files in ``folder`` that are not in ``keep`` (blocking)."""
    if not folder.is_dir():
        return
    for item in folder.iterdir():
        if item.is_file() and item.name not in keep:
            item.unlink(missing_ok=True)


PAXX_RE = re.compile(r"\d+\.\d+\.\d+-paxx12-\d+(?:-[0-9a-f]+)?", re.IGNORECASE)


def paxx_version_tuple(text: str | None) -> tuple[int, ...]:
    """Base version plus paxx12 build for comparisons ("2.0.0-paxx12-24-0de1a77" -> (2, 0, 0, 24))."""
    m = re.search(r"(\d+(?:\.\d+)+)-paxx12-(\d+)", text or "", re.IGNORECASE)
    return (*(int(x) for x in m.group(1).split(".")), int(m.group(2))) if m else ()


def parse_paxx_health(status: Any) -> dict[str, Any]:
    """2.3: WLAN signal and eMMC wear from paxx12's /firmware-config/api/status.

    Labels from its status functions (02_status_wlan, 04_status_mmc): "Signal"
    in the "WLAN Network" section (dBm), "eMMC Life Time" ("10% / 20%", the two
    wear areas; the higher one counts) and "eMMC Pre-EOL" (Normal / Warning / Urgent).
    """
    out: dict[str, Any] = {}
    for section in status.values() if isinstance(status, dict) else []:
        if not isinstance(section, dict):
            continue
        title = str(section.get("title") or "").lower()
        for item in section.get("items") or []:
            if not isinstance(item, dict):
                continue
            label = str(item.get("label") or "").strip().lower()
            value = str(item.get("value") or "").strip()
            if not value:
                continue
            if label == "signal" and "wlan" in title:
                m = re.search(r"-?\d+", value)
                if m:
                    out["wifi_signal"] = int(m.group(0))
            elif label == "emmc life time":
                used = [int(x) for x in re.findall(r"(\d+)\s*%", value)]
                if used:
                    out["emmc_life_used"] = max(used)
                elif ">100%" in value.replace(" ", ""):
                    out["emmc_life_used"] = 100
            elif label == "emmc pre-eol":
                low = value.lower()
                out["emmc_pre_eol"] = "normal" if low.startswith("normal") else "warning" if low.startswith("warning") \
                    else "urgent" if low.startswith("urgent") else None
    return {k: v for k, v in out.items() if v is not None}


def parse_paxx_settings(data: Any) -> list[dict[str, Any]]:
    """2.4: paxx12's settings as groups [{label, items: [{id, label, value, description}]}] (read only).

    /firmware-config/api/settings: {group: {label, items: [{id, label, description,
    current, hidden, options: {key: {label}}}]}}; the value is the label of the
    current option, hidden settings are left out.
    """
    out: list[dict[str, Any]] = []
    for group in data.values() if isinstance(data, dict) else []:
        if not isinstance(group, dict):
            continue
        items = []
        for item in group.get("items") or []:
            if not isinstance(item, dict) or item.get("hidden"):
                continue
            current = str(item.get("current") or "")
            opt = (item.get("options") or {}).get(current) if isinstance(item.get("options"), dict) else None
            value = opt.get("label") if isinstance(opt, dict) and opt.get("label") else current
            items.append({"id": str(item.get("id") or ""), "label": str(item.get("label") or item.get("id") or ""),
                          "value": value, "description": item.get("description") or ""})
        if items:
            out.append({"label": str(group.get("label") or ""), "items": items})
    return out


def parse_firmware_config(status: Any) -> dict[str, Any]:
    """paxx12 Extended Firmware: values of /firmware-config/api/status.

    The page groups everything as {key: {title, items: [{label, value}]}}; the
    labels are matched loosely (Version, Base, Profile, Active Firmware), the
    paxx12 version also by its pattern ("2.0.0-paxx12-24-0de1a77").
    """
    out: dict[str, Any] = {"variant": "paxx12"}
    items: dict[str, str] = {}
    for section in status.values() if isinstance(status, dict) else []:
        if not isinstance(section, dict):
            continue
        for item in section.get("items") or []:
            if isinstance(item, dict) and item.get("label") is not None and item.get("value") not in (None, ""):
                items.setdefault(str(item["label"]).strip().lower(), str(item["value"]).strip())
    for value in items.values():
        m = PAXX_RE.search(value)
        if m:
            out["version"] = m.group(0)
            break
    if "version" not in out and items.get("version"):
        out["version"] = items["version"]
    for key, label in (("base", "base"), ("profile", "profile"), ("slot", "active firmware")):
        if items.get(label):
            out[key] = items[label]
    return out


def host_of(value: Any) -> str:
    """Bare host name of an address ("http://192.168.1.5:7125/" → "192.168.1.5"), lower case."""
    text = str(value or "").strip().lower()
    if "://" in text:
        text = text.split("://", 1)[1]
    text = text.split("/", 1)[0]
    if text.startswith("["):  # [IPv6]:port
        return text[1:].split("]", 1)[0]
    return text.rsplit(":", 1)[0] if text.count(":") == 1 else text


def moonraker_entries_for(hass: Any, host: str) -> list[Any]:
    """2.5.0b3 (#23): config entries of the Moonraker integration that point to this printer.

    The Moonraker integration keeps the address in ``url`` (sometimes ``host``); other
    Klipper printers in it never count. Only compares stored addresses – no lookups.
    """
    own = host_of(host)
    return [e for e in hass.config_entries.async_entries("moonraker")
            if own and host_of(e.data.get("url") or e.data.get("host")) == own]
