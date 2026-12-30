"""The client's face-reading course: rules, chart, remedies and languages."""

import re
from types import SimpleNamespace

import pymupdf
import pytest

from app.data.face_course_ask import QUESTIONS
from app.data.face_course_moles import ANCHORS, OFF_FACE_POINTS, POINTS, ZONE_POINT
from app.data.face_rules_legacy import LEGACY
from app.data.face_rules_seed import RULES
from app.services import face_reading as service
from app.services.face_cv import mole_rules
from app.services.face_cv.couple_matching import calculate_couple_face_compatibility
from app.services.face_cv.face_insights import (
    build_insights,
    face_element,
    interpret_traits,
    pair_elements,
    patch_state,
    trait_catalogue,
)
from app.services.face_cv.forehead_analyzer import assign_planets
from app.services.face_cv.timeline_100 import get_timeline_forecast_for_age
from app.services.face_reading_kundli import synchronize_face_with_kundli
from app.services.report_store.face_pdf import generate_couple_face_pdf, generate_face_reading_pdf

MEDIAN = {
    "wh_ratio": 0.864, "jaw_cheek": 0.799, "brow_cheek": 0.728, "forehead_h": 0.205,
    "lip_thick": 0.368, "cheek_full": 0.895, "eye_open": 0.332, "eye_size": 0.205,
    "eye_gap": 1.202, "chin_h": 0.207, "nose_w": 0.27, "brow_gap": 0.943, "lip_corner": 0.0,
}
FIRE = {**MEDIAN, "brow_cheek": 0.68, "jaw_cheek": 0.82, "chin_h": 0.26, "eye_open": 0.40}
WATER = {**MEDIAN, "wh_ratio": 0.92, "jaw_cheek": 0.78, "lip_thick": 0.47, "forehead_h": 0.19}

LATIN = re.compile(r"[A-Za-z]{3,}")
BENGALI = re.compile("[\u0980-\u09ff]")
HINDI = re.compile("[\u0900-\u0963\u0966-\u097f]")


def _language_mixups(value, key: str = "") -> list[str]:
    if isinstance(value, dict):
        return [x for k, v in value.items() for x in _language_mixups(v, str(k))]
    if isinstance(value, (list, tuple)):
        return [x for v in value for x in _language_mixups(v, key)]
    if not isinstance(value, str) or not value:
        return []
    if key.endswith("_bn") or key == "bn":
        bad = LATIN.search(value) or HINDI.search(value)
    elif key.endswith("_hi") or key == "hi":
        bad = LATIN.search(value) or BENGALI.search(value)
    else:
        bad = BENGALI.search(value) or HINDI.search(value)
    return [f"{key}: {value}"] if bad else []


def test_different_faces_get_different_readings():
    a, b, c = (build_insights(m) for m in (MEDIAN, FIRE, WATER))
    ids = [tuple(t["id"] for t in x["traits"]) for x in (a, b, c)]
    assert len(set(ids)) == 3
    assert (face_element(FIRE), face_element(WATER)) == ("fire", "water")
    assert [r["id"] for r in b["remedies"]] != [r["id"] for r in c["remedies"]]


def test_insights_are_in_one_language_each():
    regions = {p: {"dl": -100.0 if i % 2 else 20.0, "da": 0.0, "sd": 1.0}
               for i, p in enumerate(("forehead_top", "forehead_mid", "glabella", "nose_tip", "cheeks", "under_eyes"))}
    lines = [{"planet": p, "is_continuous": p != "mars"} for p in ("saturn", "jupiter", "mars", "sun", "moon")]
    course = {"side_balance": 0.2, "nose_lean": 0.1, "regions": regions,
              "cheek_line_right": 0.2, "cheek_line_left": 0.0}
    out = build_insights(FIRE, course, None, lines)
    assert out["ages"] and out["skin_signs"] and out["health"] and out["chakras"]
    assert {c["id"] for c in out["forehead"]["combos"]} >= {"saturn_mars_wavy", "sun_moon"}
    assert _language_mixups(out) == []
    assert _language_mixups(trait_catalogue()) == []
    side = next(t for t in out["traits"] if t["id"] == "side.right")
    assert side["mirror_text_en"] and side["mirror_text_en"] != side["text_en"]


def test_hair_and_unseen_skin_are_never_read():
    assert patch_state({}, "forehead_top") is None
    hair = {"forehead_top": {"dl": -120.0, "da": 0.0, "sd": 9.0}}
    assert patch_state(hair, "forehead_top") is None
    assert build_insights(MEDIAN)["health"] is None


def _line(y: float, x0: float, x1: float) -> SimpleNamespace:
    return SimpleNamespace(y_center=y, x_start=x0, x_end=x1, width_px=x1 - x0, planet="")


def test_forehead_planet_comes_from_height_not_from_count():
    lm = [(0.0, 0.0, 0.0)] * 478
    lm[10], lm[9], lm[234], lm[454] = (300, 100, 0), (300, 300, 0), (100, 350, 0), (500, 350, 0)
    top = _line(120, 180, 420)
    assign_planets([top], lm)
    assert top.planet == "saturn"
    low = _line(220, 180, 420)
    assign_planets([low], lm)
    assert low.planet == "mars"  # the same single line, lower down
    sun, moon = _line(270, 180, 250), _line(270, 350, 420)
    assign_planets([sun, moon], lm)
    assert (sun.planet, moon.planet) == ("sun", "moon")


def test_mole_chart_reads_by_point_gender_and_photo():
    # every numbered point is either on the photo or asked of the person;
    # 80 and 85 have no mark on the client's chart
    assert set(ANCHORS) | set(OFF_FACE_POINTS) == set(POINTS) - {"80", "85"}
    assert not set(ANCHORS) & set(OFF_FACE_POINTS)
    assert set(ZONE_POINT.values()) <= set(POINTS)
    for point, row in POINTS.items():
        assert "b" in row or {"f", "m"} <= set(row), point
    woman = mole_rules.interpret("upper_lip", gender="female", chart_point="51")
    assert woman["chart_point"] == "51"
    assert woman["chart_en"] and woman["chart_bn"] and woman["chart_hi"]
    off = mole_rules.interpret("upper_lip", gender="female", chart_point="")
    assert off["chart_en"] == "" and off["chart_point"] is None
    warned = mole_rules.interpret("upper_lip", gender="female", chart_point="51", medical_flag=True)
    assert warned["chart_en"] == ""


def test_chosen_traits_are_read_and_unknown_ones_ignored():
    qid, _, _, options = QUESTIONS[0]
    out = interpret_traits({qid: options[0][0], "nonsense": "x"}, ["chest_right", "nowhere"], "female")
    assert [x["id"] for x in out] == [f"{qid}.{options[0][0]}", "mole.chest_right"]
    asked = interpret_traits({}, [m["id"] for m in trait_catalogue()["body_moles"]])
    assert len(asked) == len(trait_catalogue()["body_moles"]) and _language_mixups(asked) == []
    everything = [interpret_traits({q[0]: o[0]}, []) for q in QUESTIONS for o in q[3]]
    assert all(len(x) == 1 for x in everything)
    assert _language_mixups(everything) == []


def test_age_map_follows_the_face():
    young, old = (get_timeline_forecast_for_age(a) for a in (10, 70))
    assert (young["region"], old["region"]) == ("r1", "r7")
    ages = [{"id": "r3", "state": "clear"}]
    clear = get_timeline_forecast_for_age(30, insights={"ages": ages})
    dull = get_timeline_forecast_for_age(30, insights={"ages": [{"id": "r3", "state": "dull"}]})
    assert clear["prediction_en"] != dull["prediction_en"]
    assert get_timeline_forecast_for_age(28)["prediction_en"] != get_timeline_forecast_for_age(38)["prediction_en"]
    for age in range(1, 101):
        assert _language_mixups(get_timeline_forecast_for_age(age)) == []


def test_kundli_link_differs_by_chart_and_face():
    def sync(hour: int, m: dict):
        return synchronize_face_with_kundli(
            birth_data={"dob": "1994-05-12", "tob": f"{hour:02d}:20", "lat": 22.57, "lon": 88.36, "tz": 5.5},
            measurements=m,
        )

    lords = {(s["ascendant_lord"], s["remedies"][0]["upaya_en"]) for s in (sync(h, MEDIAN) for h in range(0, 24, 2))}
    assert len({r for _, r in lords}) == 4
    a, b = sync(7, FIRE), sync(7, WATER)
    notes = [[h["status_note_en"] for h in x["house_correlations"]] for x in (a, b)]
    assert notes[0] != notes[1]
    assert _language_mixups({k: v for k, v in a.items() if k != "physiognomy_traits"}) == []


def test_finer_traits_never_contradict_the_main_cards():
    from app.services.face_cv.face_insights import _agrees

    # The same outline gives the shape on the card and the type of the face.
    assert face_element({"wh_ratio": 0.92, "jaw_cheek": 0.78, "brow_cheek": 0.72}) == "water"
    assert face_element({"wh_ratio": 0.92, "jaw_cheek": 0.83, "brow_cheek": 0.72}) == "earth"
    assert face_element({"wh_ratio": 0.79, "jaw_cheek": 0.80, "brow_cheek": 0.72}) == "wood"
    assert face_element({"wh_ratio": 0.92, "jaw_cheek": 0.78, "brow_cheek": 0.76}) == "metal"
    assert not _agrees("brow_density.light", {"brow_thick": 0.23})
    assert _agrees("brow_density.light", {"brow_thick": 0.19})
    assert not _agrees("nose_size.small", {"nose_len": 0.33})
    assert not _agrees("zone.mental_small", {"forehead_h": 0.23})


def test_element_pair_is_separate_from_the_score():
    earth = {**MEDIAN, "wh_ratio": 0.93, "jaw_cheek": 0.83}
    assert pair_elements(FIRE, WATER)["relation"] == "breaks"
    assert pair_elements(earth, WATER, "female", "male")["couple_en"]
    assert "couple_en" not in pair_elements(earth, WATER)
    assert pair_elements({}, WATER) is None


def test_every_rule_reads_in_three_languages():
    for r in RULES:
        out = service.localize({
            "feature": str(getattr(r["feature"], "value", r["feature"])), "feature_label": "x",
            "option": r["option"], "label": r["label"], "meaning": r["meaning"],
            "area": str(getattr(r.get("area"), "value", r.get("area") or "")),
        })
        assert out["label_bn"] and out["meaning_bn"] and out["label_hi"] and out["meaning_hi"], r["option"]
        assert _language_mixups(out) == []


def test_admin_wording_is_shown_as_written():
    r = RULES[0]
    out = service.localize({
        "feature": str(getattr(r["feature"], "value", r["feature"])), "option": r["option"],
        "label": r["label"], "meaning": "Changed by the astrologer.", "area": "",
    })
    assert out["meaning"] == "Changed by the astrologer."
    assert "meaning_bn" not in out and out["label_bn"]


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_pdf_is_in_the_chosen_language(lang: str):
    sync = synchronize_face_with_kundli(
        birth_data={"dob": "1994-05-12", "tob": "07:20", "lat": 22.57, "lon": 88.36, "tz": 5.5}, measurements=FIRE
    )
    qid, _, _, options = QUESTIONS[0]
    data = {
        "face_insights": build_insights(FIRE, {"regions": {"cheeks": {"dl": 0, "da": 0, "sd": 1}}}, None, []),
        "timeline_100_summary": get_timeline_forecast_for_age(30), "kundli_sync": sync,
        "detected_moles": [mole_rules.interpret("upper_lip", gender="female", chart_point="51")],
        "self_traits": interpret_traits({qid: options[0][0]}, []),
        "quality_score": 0.8,
    }
    pair = calculate_couple_face_compatibility(FIRE, WATER, "Asha", "Ravi")
    pair["element_pair"] = pair_elements(FIRE, WATER, "female", "male")
    for raw in (
        generate_face_reading_pdf(data, subject_name="Asha", lang=lang),
        generate_couple_face_pdf(pair, partner_a_name="Asha", partner_b_name="Ravi", lang=lang),
    ):
        with pymupdf.open("pdf", raw) as doc:
            text = "".join(p.get_text() for p in doc)
        assert "Asha" in text
        words = set(re.findall(r"[A-Za-z]{3,}", text)) if lang != "en" else set()
        brand = {"DivinLink", "divinlink", "DIVINLINK", "ASTROLOGY", "www", "com", "support", "Asha", "Ravi"}
        assert words <= brand
        if lang == "en":
            assert not BENGALI.search(text)


async def test_live_rules_move_once_and_keep_admin_edits(client):
    from app.models.face_reading import Condition, FaceRule

    await FaceRule.delete_all()
    keys = list(LEGACY)
    retired = next(k for k in keys if k.startswith("ears:"))
    seed_keys = {f"{r['feature']}:{r['option']}": r for r in RULES}
    moved, edited = [k for k in keys if k in seed_keys and LEGACY[k]["conditions"]][:2]
    for key in (retired, moved, edited):
        feature, option = key.split(":")
        row = LEGACY[key]
        bands = [Condition(**c) for c in row["conditions"]]
        if key == edited:
            bands = [Condition(metric="wh_ratio", min=0.5, max=0.6)]
        await FaceRule(feature=feature, option=option, label=row["label"], meaning="Admin's own words.",
                       conditions=bands, priority=row["priority"], area="personality").insert()

    first = await service.upgrade_rules()
    assert first["switched_off"] == 1 and first["left"] <= 1
    rows = {f"{r.feature}:{r.option}": r async for r in FaceRule.find_all()}
    assert rows[retired].enabled is False
    assert rows[edited].conditions[0].min == 0.5  # the admin's band stays
    new = [Condition(**c).model_dump() for c in seed_keys[moved]["conditions"]]
    assert [c.model_dump() for c in rows[moved].conditions] == new
    assert all(r.meaning == "Admin's own words." for r in rows.values())
    assert await service.upgrade_rules() == {"moved": 0, "switched_off": 0, "left": 0}


def test_a_partner_without_a_name_is_named_in_each_language():
    from app.services.face_cv.couple_matching import partner_label

    assert partner_label("Partner A", 0) == ("Partner 1", "সঙ্গী ১", "साथी 1")
    assert partner_label(" Asha ", 1) == ("Asha",) * 3
