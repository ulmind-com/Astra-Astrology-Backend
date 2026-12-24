"""A palm reading is wholly in the reader's language: English, Bengali or Hindi.

The engine writes English. Every sentence it can write must have a Bengali and a
Hindi version, and neither may carry English words or the other script.
"""

from __future__ import annotations

import ast
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

import app.services.palm_cv as palm_cv
from app.api.v1.palm_reading import _translated
from app.data import palm_insights_i18n as insights
from app.data.palm_i18n import (
    _FIELD_TABLES,
    add_palm_translations,
    localize_palm_reading,
    localize_section,
    translate_palm_text,
)
from app.data.palm_rules_i18n import translate_because
from app.data.palm_rules_seed import PALM_RULES_SEED
from app.schemas.palm_reading import PalmReadingOut, PalmScanResponse

LANGS = ("bn", "hi")
ENGINE = Path(palm_cv.__file__).parent

#: Short forms people read as they are in every language.
ALLOWED = {"ATM", "3D"}
OTHER_SCRIPT = {"bn": re.compile("[\u0900-\u0963\u0966-\u097f]"), "hi": re.compile("[\u0980-\u09ff]")}


def foreign_words(text: str, lang: str) -> list[str]:
    latin = [w for w in re.findall(r"[A-Za-z]{2,}", text) if w not in ALLOWED]
    return latin + OTHER_SCRIPT[lang].findall(text)


def untranslated_strings(file: str) -> list[tuple[int, str]]:
    """English texts in the engine with neither a table entry nor Bengali beside them."""
    tree = ast.parse((ENGINE / file).read_text())
    covered: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.Module)) and isinstance(node.body[0], ast.Expr):
            covered.add(id(node.body[0].value))  # docstring
        elif isinstance(node, ast.JoinedStr):
            covered |= {id(part) for part in node.values}  # see test_texts_with_numbers
        elif isinstance(node, ast.Assign) and str(getattr(node.targets[0], "id", "")).endswith("_en"):
            covered |= {id(n) for n in ast.walk(node.value)}
        elif isinstance(node, ast.Dict):
            keys = {k.value for k in node.keys if isinstance(k, ast.Constant)}
            for key, value in zip(node.keys, node.values, strict=True):
                name = key.value if isinstance(key, ast.Constant) else ""
                beside = f"{name}_bn" in keys or (name == "significance" and "meaning_bn" in keys)
                if beside or str(name).endswith("_en"):
                    covered |= {id(n) for n in ast.walk(value)}
    fields = ("", "type", "source", *_FIELD_TABLES)
    return [
        (node.lineno, node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in covered
        and re.search(r"[A-Za-z]{3,}", node.value)
        and not re.search("[\u0900-\u09ff]", node.value)
        and not re.fullmatch(r"[a-z0-9_.-]+|[A-Z_]+", node.value)  # keys and codes
        and not any(translate_palm_text(field, node.value) for field in fields)
    ]


@pytest.mark.parametrize("file", ["astrology_insights.py", "timeline_1year.py"])
def test_every_engine_sentence_is_translated(file: str) -> None:
    assert untranslated_strings(file) == []


@pytest.mark.parametrize(
    ("field", "text"),
    [
        ("karmic_harmony", "94% Alignment between innate capacity and active execution"),
        ("contributing_factors", "Saturn finger tilting towards Sun (6.2° tilt — serotonin sensitivity)"),
        ("contributing_factors", "Short Mercury finger (0.71 ratio — pituitary/approval anxiety)"),
        ("nail_moons_lunula", "Vibrant Lunula Vitality (81% — healthy triglyceride & digestive metabolism)"),
        ("nail_moons_lunula", "Reduced Lunula Index (48% — check lipid profile & digestive circulation)"),
        ("dominant_ruling_graha", "Shukra (Venus) & Mangala (Mars)"),
        ("termination_zone", "below Mercury"),
        ("termination_zone", "upper Sun"),
        (
            "master_remedy",
            "Strengthen Shani (Saturn) via Om Pram Preem Proum Sah Shanaischaraya Namah "
            "and align Chandra (Moon) balance cleanly.",
        ),
    ],
)
def test_texts_with_numbers_or_planets(field: str, text: str) -> None:
    pair = translate_palm_text(field, text)
    assert pair is not None
    for lang, words in zip(LANGS, pair, strict=True):
        assert foreign_words(words, lang) == []
        assert re.findall(r"[\d.]+\d|\d+", text) == re.findall(r"[\d.]+\d|\d+", words)


def test_tables_do_not_mix_languages() -> None:
    entries = list(insights.TEXT.items())
    entries += [(rx, (bn, hi)) for rx, bn, hi in insights.PATTERNS]
    entries += [(k, v[1:]) for k, v in (insights.METRIC_LABELS | insights.NAIL_LABELS).items()]
    mixed = [
        (english, lang, words)
        for english, pair in entries
        for lang, text in zip(LANGS, pair, strict=True)
        if not text.strip() or (words := foreign_words(text, lang))
    ]
    assert mixed == []


def test_every_rule_reads_in_one_language() -> None:
    mixed = []
    for rule in PALM_RULES_SEED:
        for lang in LANGS:
            words = localize_section({**rule, "feature_label": "", "because": []}, lang)
            for field in ("feature_label", "label", "meaning", "source"):
                if bad := foreign_words(words[field] or "", lang):
                    mixed.append((rule["feature"], rule["option"], lang, field, bad))
    assert mixed == []


def sample_scan() -> dict[str, Any]:
    from tests.test_palm_face_pdf import _sample_palm_reading

    return _sample_palm_reading()


def mixed_fields(node: Any, path: str = "") -> list[tuple[str, str]]:
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            lang = key[-2:]
            if key.endswith(("_bn", "_hi")):
                for text in value if isinstance(value, list) else [value]:
                    if isinstance(text, str) and foreign_words(text, lang):
                        found.append((f"{path}.{key}", text))
            found += mixed_fields(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, item in enumerate(node):
            found += mixed_fields(item, f"{path}[{i}]")
    return found


def test_a_whole_reading_has_no_mixed_field() -> None:
    assert mixed_fields(add_palm_translations(sample_scan())) == []


def test_translating_twice_changes_nothing() -> None:
    """The website sends an already translated scan back for its PDF."""
    once = add_palm_translations(sample_scan())
    assert add_palm_translations(once) == once


def test_marriage_card_keeps_its_own_remedy() -> None:
    card = {
        "card_id": 7,
        "name": "Raksha Sangam (Enduring Marital Guardian)",
        "description": "",
        "remedy": "Offer gratitude to Kuladevata; wear yellow sapphire or brass for Jupiter's grace.",
        "image_ref": "IMG_2722.jpg",
    }
    out = localize_palm_reading({"marriage_patterns": [card]}, "bn")["marriage_patterns"][0]
    assert out["rem_localized"].startswith("কুলদেবতাকে")
    assert out["image_ref_bn"] == "বিবাহ কার্ড ৭"
    assert out["image_ref"] == "Vivaha Card 7"


def test_a_rejected_photo_is_explained_in_every_language() -> None:
    glare = "There is glare on the palm. Move out of direct light or away from the flash."
    fingers = "Open your fingers. A curled hand hides the upper palm."
    out = _translated(
        PalmScanResponse(
            scan_id="x",
            status="rejected",
            message=f"{glare} {fingers}",
            quality_checks=[
                {"name": "glare", "passed": False, "value": 1, "threshold": 0, "message": glare}
            ],
            warnings=[
                "These creases could not be read clearly from this photo: fate, head. "
                "Rules that depend on them have been left out rather than guessed."
            ],
        )
    )
    assert out.message_bn and out.message_hi and not foreign_words(out.message_bn, "bn")
    assert "ঝলক" in out.message_bn and "আঙুল" in out.message_bn
    assert out.quality_checks[0].message_hi and "चमक" in out.quality_checks[0].message_hi
    assert not foreign_words(out.warnings_bn[0], "bn") and not foreign_words(out.warnings_hi[0], "hi")


def test_quality_messages_are_all_translated() -> None:
    tree = ast.parse((ENGINE / "quality.py").read_text())
    texts = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, str)
        and re.match(r"(The|There|Open|Fill|Hold|That|This) ", n.value)
        and n.value.endswith(".")
        and "\n" not in n.value
    }
    assert texts
    assert [t for t in texts if translate_palm_text("message", t) is None] == []


def test_an_old_saved_reading_is_translated_when_opened() -> None:
    out = _translated(
        PalmReadingOut(
            id="1",
            hand="Right",
            timeline=[{"age_range": "18 - 24 Years", "phase": "Karmic Foundation & Intellectual Awakening"}],
            medical_constitution={
                "organ_sensitivities": [
                    {"organ": "Cardiovascular & Blood Pressure", "status": "Elevated BP Sensitivity"},
                    {"organ": "Gut-Brain & IBS Resilience", "status": "Healthy Digestive Flow"},
                ]
            },
            skipped=[
                {"feature": "heart_line", "feature_label": "Heart line", "requirement": "heart", "reason": "x"}
            ],
            created_at=datetime.now(UTC),
        )
    )
    assert out.timeline[0]["phase_hi"] == "कर्म की नींव और बौद्धिक जागरण"
    organs = out.medical_constitution["organ_sensitivities"]
    assert [o["needs_attention"] for o in organs] == [True, False]
    assert out.skipped[0].feature_label_bn and not foreign_words(out.skipped[0].feature_label_bn, "bn")


def test_the_name_reading_comes_in_all_three_languages() -> None:
    from app.services.astrology.numerology_engine import generate_name_vibration_insight

    insight = generate_name_vibration_insight("Samir", language="bn")
    out = add_palm_translations({"name_vibration_insight": insight})["name_vibration_insight"]
    assert out["archetype_title_en"] == "The Respected Luminary"
    assert mixed_fields(out) == []


async def test_the_single_year_forecast_comes_in_all_three_languages():
    from app.api.v1.palm_reading import timeline_age

    for age in range(1, 91):
        year = (await timeline_age(age=age)).data
        for field in ("governing_mount", "active_line"):
            assert year[f"{field}_bn"] and year[f"{field}_hi"], (age, field)
            assert not re.search("[A-Za-z]", year[f"{field}_bn"] + year[f"{field}_hi"])


def test_every_measured_value_is_named_in_the_reader_language() -> None:
    """`because` lines, for every condition any rule can be matched on."""
    lines: set[str] = set()
    for rule in PALM_RULES_SEED:
        for condition in rule.get("conditions", []):
            name = condition["metric"].replace("_", " ").replace(".", " ")
            wanted = condition.get("value")
            values = wanted if isinstance(wanted, list) else [wanted]
            words = [v for v in values if isinstance(v, str)]
            lines |= {f"{name} is {word}" for word in words} or {f"{name} measured 1.00"}
    for mount in ("Jupiter", "Saturn", "Sun", "Mercury"):
        for height in ("", "upper ", "lower ", "below "):
            lines.add(f"heart line termination zone is {height}{mount}")
    for lang in ("bn", "hi"):
        for line in sorted(lines):
            assert not foreign_words(translate_because([line], lang)[0], lang), line
