"""Backend texts that reach the user (errors, notifications, self test, calendar, lists).

The card and the config flow are translated through the frontend. Messages created in
Python follow the Home Assistant language instead. German and English stand where the
message is made; the other languages come from ``texts.py``, looked up by the English
text (2.7.1). Any other Home Assistant language gets English.

Values go in as ``{name}`` placeholders, never as an f-string: the English text with its
placeholders is the key. ``tests/test_i18n.py`` checks that every text has all languages.
"""

from __future__ import annotations

from typing import Any

from .texts import LANGS, TEXTS


def lang_code(source: Any) -> str:
    """Language ("de", "en", "es" …) from hass, a language tag ("zh-Hans") or True/False (German/English)."""
    if isinstance(source, bool):
        return "de" if source else "en"
    if not isinstance(source, str):
        source = getattr(getattr(source, "config", None), "language", None) or "en"
    base, *variant = str(source).lower().replace("_", "-").split("-")
    if base == "zh" and set(variant) & {"hant", "tw", "hk", "mo"}:
        return "en"  # Traditional Chinese: English, like the card
    return base if base in ("de", *LANGS) else "en"


def tr(source: Any, de: str, en: str, **values: Any) -> str:
    """The message in the language of ``source`` (hass or a language), placeholders filled in."""
    lang = lang_code(source)
    if lang == "de":
        text = de
    elif lang == "en":
        text = en
    else:
        row = TEXTS.get(en)
        text = row[LANGS.index(lang)] if row else en
    return text.format(**values) if values else text


def decimal(source: Any, text: str) -> str:
    """"1.25" with the decimal comma where the language uses one."""
    return text if lang_code(source) in ("en", "zh") else text.replace(".", ",")


# Reasons raised as ValueError by the pure helpers (layers.py, jobs.py, machine.py)
KNOWN_ERRORS = {
    "No layer changes found in the file.": "Keine Schichtwechsel in der Datei gefunden.",
    "No layer changes found in the file (slicer comments missing).":
        "Keine Schichtwechsel in der Datei gefunden (Slicer-Kommentare fehlen).",
    "No valid layer given.": "Keine gültige Schicht angegeben.",
    "This chamber heater has no filter fan": "Diese Kammerheizung hat keinen Filterlüfter",
}


def tr_error(source: Any, err: Any) -> str:
    """Text of an exception, translated if it is one of ours."""
    en = str(err)
    return tr(source, KNOWN_ERRORS[en], en) if en in KNOWN_ERRORS else en
