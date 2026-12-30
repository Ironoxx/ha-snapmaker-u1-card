"""2.7.1: every backend text in all nine languages, with the same placeholders."""

from __future__ import annotations

import ast
import string
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from custom_components.snapmaker_u1_card import calendar, errors, i18n, stats, voice  # noqa: E402
from custom_components.snapmaker_u1_card.coordinator import helpers, jobs, machine  # noqa: E402
from custom_components.snapmaker_u1_card.errors_i18n import HEAD  # noqa: E402
from custom_components.snapmaker_u1_card.errors_i18n import TEXTS as ERRORS  # noqa: E402
from custom_components.snapmaker_u1_card.texts import LANGS, TEXTS  # noqa: E402

BASE = Path(i18n.__file__).parent


def _fields(text: str) -> list[str]:
    return sorted(f for _, f, _, _ in string.Formatter().parse(text) if f)


def _pairs() -> list[tuple[str, str]]:
    """(German, English) of every tr()/t() call with fixed texts, plus the tables."""
    out: list[tuple[str, str]] = []
    for path in [*BASE.glob("*.py"), *(BASE / "coordinator").glob("*.py")]:
        if path.name == "i18n.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("tr", "t")):
                continue
            args = node.args[-2:]
            # an f-string or a joined text could never be found in the table
            assert not any(isinstance(a, (ast.JoinedStr, ast.BinOp, ast.IfExp)) for a in args), (path.name, node.lineno)
            if len(args) == 2 and all(isinstance(a, ast.Constant) for a in args):
                out.append((args[0].value, args[1].value))
    assert len(out) > 150
    out += [(helpers.RESULT_TEXT[k], helpers.RESULT_TEXT_EN[k]) for k in helpers.RESULT_TEXT]
    out += [(de, en) for _, de, en in helpers.PAUSE_REASONS]
    out += [(de, en) for en, de in i18n.KNOWN_ERRORS.items()]
    for table in (machine.FILAMENT_REASONS, machine.MOVE_REASONS, stats.MAINTENANCE_LABELS, jobs.SCHED_TEXTS,
                  calendar.RESULTS):
        out += list(table.values())
    return out


def test_every_text_in_every_language() -> None:
    pairs = _pairs()
    missing = sorted({en for _, en in pairs if en not in TEXTS})
    assert not missing, missing
    assert not sorted(set(TEXTS) - {en for _, en in pairs}), "texts nobody uses"
    for de, en in pairs:
        assert _fields(de) == _fields(en), en
    for en, row in TEXTS.items():
        assert len(row) == len(LANGS), en
        for text in row:
            assert text.strip() and _fields(text) == _fields(en), (en, text)


def test_no_german_english_switch_left() -> None:
    """No text picked with "if de else" any more (whats_new.py keeps its old announcements)."""
    for path in [*BASE.glob("*.py"), *(BASE / "coordinator").glob("*.py")]:
        if path.name not in ("whats_new.py", "layers.py"):
            assert "if de else" not in path.read_text(encoding="utf-8"), path.name


def test_printer_errors_and_voice_complete() -> None:
    assert set(ERRORS) == set(HEAD) == set(LANGS)
    wanted = {t for _, en, _, hint in errors.CATALOG.values() for t in (en, hint) if t} | {en for _, en in errors.MODULES.values()}
    for lang, table in ERRORS.items():
        assert not wanted - set(table), (lang, wanted - set(table))
    assert set(voice.T) == set(voice.STATE_WORDS) == {"de", "en", *LANGS}
    for lang, table in voice.T.items():
        assert set(table) == set(voice.T["en"]), lang
        assert all(_fields(table[k]) == _fields(voice.T["en"][k]) for k in table), lang
        assert set(voice.STATE_WORDS[lang]) == set(voice.STATE_WORDS["en"])
    assert {k.split("-")[0] for k in voice.SENTENCES} == {"de", "en", *LANGS}


def test_language_choice() -> None:
    code = i18n.lang_code
    assert [code(x) for x in ("de-CH", "es", "pt-BR", "zh-Hans", "zh", "zh-CN")] == ["de", "es", "pt", "zh", "zh", "zh"]
    assert [code(x) for x in ("zh-Hant", "zh-TW", "sv", "", None)] == ["en"] * 5
    assert i18n.tr("fr", "Kopf {head} unbekannt.", "Unknown head {head}.", head=3) == "Tête 3 inconnue."
    # a value with braces is no placeholder
    assert i18n.tr("en", "Drucker lehnt ab: {err}", "Printer refused: {err}", err="{x}") == "Printer refused: {x}"
    assert i18n.decimal("es", "1.25") == "1,25" and i18n.decimal("zh", "1.25") == "1.25"


def test_notification_texts() -> None:
    info = {"name": "Box", "duration": 5400, "filament_g": 12, "energy": 0.5, "total_cost": 1.25, "switches": 4}
    assert helpers.event_title("complete", "es") == "Impresión terminada"
    assert helpers.notify_message(info, "it") == "Box · 1 h 30 min · 12 g · 0,50 kWh · 1,25 € · 4 cambi testina"
    assert helpers.notify_message(info, "zh").endswith("0.50 kWh · 1.25 € · 换头 4 次")
    assert helpers.pause_reason("detected dirty bed", "nl") == "Vreemd voorwerp op het bed"
    assert "Kafa 2" in helpers.notify_message({"runout": {"head": 2, "minutes": 9}}, "tr")
    from custom_components.snapmaker_u1_card.push_image import overlay_lines
    figures = {"progress": 0.5, "layer": 3, "total_layers": 9}
    assert overlay_lines({}, figures, "fr") == ["50 % · Couche 3/9"]
    # Pillow's font has neither accents nor Chinese characters: no text may need them
    from PIL import ImageFont
    font = ImageFont.load_default(size=30)
    box = bytes(font.getmask("\uffff"))
    figures_all = {**figures, "active_head": 1, "remaining": 5000, "eta": 1.8e9, "next_pause": {"in_s": 60, "layer": 5}}
    status = {"heater_bed": {"temperature": 60, "target": 60}}
    for lang in ("de", "en", *LANGS):
        for state in ("printing", "paused"):
            for line in overlay_lines(status, {**figures_all, "state": state}, lang):
                assert not [c for c in line if c != " " and bytes(font.getmask(c)) == box], (lang, line)
    assert overlay_lines(status, {**figures_all, "state": "paused"}, "fr")[1].startswith("Tete 2")
    assert overlay_lines({}, figures, "zh-Hans") == ["50 % · Layer 3/9"]
