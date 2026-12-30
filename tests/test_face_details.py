"""The long face reading: complete in three languages, and personal to the face."""

import json
import re

import pymupdf
import pytest

from app.data import face_detail_maps as maps
from app.data.face_detail_life import FACETS
from app.data.face_rule_text import RULE_TEXT
from app.data.face_rules_seed import RULES
from app.services.face_cv.face_details import MEASURED_WITH, build_details, enrich_insights
from app.services.face_cv.face_insights import build_insights
from app.services.face_cv.face_knowledge import passages
from app.services.report_store.face_pdf import generate_face_reading_pdf
from tests.test_face_course import BENGALI, FIRE, HINDI, LATIN, WATER

# The rest of what a real scan measures, near the middle of the range.
REST = {
    "eye_tilt": 0.09, "eye_asym": 0.01, "brow_thick": 0.21, "brow_arch": 0.33, "brow_len": 1.65,
    "nose_len": 0.29, "nostril": 0.9, "nose_dev": 0.01, "mouth_w": 0.41, "lip_asym": 0.02,
}
SKIN = {"regions": {p: {"dl": 0, "da": 0, "sd": 1} for p in ("cheeks", "glabella", "nose_tip", "chin")}}


def _reading(measures: dict, agni: float = 60) -> dict:
    measures = {**REST, **measures}
    insights = build_insights(measures, SKIN, None, [])
    scores = {
        "Agni (Fire)": agni, "Jala (Water)": 100 - agni, "Vayu (Air)": 50, "Akasha (Ether)": 50, "Prithvi (Earth)": 40,
    }
    sections = []
    for rule in RULES:
        feature = getattr(rule["feature"], "value", rule["feature"])
        if f"{feature}:{rule['option']}" in FACETS and feature not in {s["feature"] for s in sections}:
            sections.append({"feature": feature, "option": rule["option"], "label": rule["label"], "meaning": rule["meaning"]})
    return {"measurements": measures, "face_insights": insights, "sections": sections, "pancha_mahabhuta": {"scores": scores}}


def _triples(value):
    if isinstance(value, tuple) and len(value) == 3 and all(isinstance(x, str) for x in value):
        yield value
    elif isinstance(value, dict):
        for x in value.values():
            yield from _triples(x)
    elif isinstance(value, tuple | list):
        for x in value:
            yield from _triples(x)


def test_every_long_text_is_in_its_own_language():
    texts = [t for name in vars(maps) if name.isupper() for t in _triples(getattr(maps, name))]
    texts += list(_triples(FACETS))
    assert len(texts) > 400
    for en, bn, hi in texts:
        assert en.strip() and not BENGALI.search(en) and not HINDI.search(en), en
        assert BENGALI.search(bn) and not HINDI.search(bn) and not LATIN.search(bn), bn
        assert HINDI.search(hi) and not BENGALI.search(hi) and not LATIN.search(hi), hi


def test_feature_readings_are_as_full_in_every_language():
    english = {f"{getattr(r['feature'], 'value', r['feature'])}:{r['option']}": r["meaning"] for r in RULES}
    for key, row in RULE_TEXT.items():
        bn, hi = row["meaning"]
        for text in (bn, hi):
            assert len(text.split()) > 0.5 * len(english[key].split()), key


def test_details_follow_the_face():
    fire, water = (build_details(_reading(m, a), MEASURED_WITH) for m, a in ((FIRE, 80), (WATER, 20)))
    assert fire["planets"] != water["planets"] and fire["measures"] != water["measures"]
    assert fire["topics"] and fire["palaces"]


def test_a_reading_without_the_new_measures_is_safe():
    for data in ({}, {"measurements": {}}, {"face_insights": None, "sections": None}):
        assert isinstance(build_details(data, "older"), dict)
        assert generate_face_reading_pdf(data, subject_name="Asha", lang="bn").startswith(b"%PDF")
    assert not enrich_insights(None)


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_the_pdf_is_long_and_never_leaves_a_heading_alone(lang: str):
    raw = generate_face_reading_pdf(_reading(FIRE), subject_name="Asha", lang=lang)
    with pymupdf.open("pdf", raw) as doc:
        assert len(doc) >= 5
        assert sum(len(p.get_text().split()) for p in doc) > 1500
        for page in list(doc)[1:-1]:
            lines = [
                (span["bbox"][1], span["size"])
                for block in page.get_text("dict")["blocks"]
                for line in block.get("lines", [])
                for span in line["spans"]
                if 60 < span["bbox"][1] < page.rect.height - 60 and span["text"].strip()
            ]
            biggest = max(size for _, size in lines)
            last = max(y for y, _ in lines)
            assert all(y < last for y, size in lines if size == biggest)


def test_the_ai_is_given_the_long_reading():
    rows = passages()
    kinds = {source.rpartition("#")[2] for _, _, source in rows}
    assert {"life", "full", "palace", "planet", "element"} <= kinds
    assert all(len(text) < 950 for _, text, _ in rows)
    assert not re.search(r"destiny ?star|7.day", json.dumps(rows, ensure_ascii=False), re.I)
