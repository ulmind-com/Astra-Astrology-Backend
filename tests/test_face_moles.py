"""Mole (til) detection and readings.

Covers the rule table taken from the client's moleology document (MOL), the
golden cases that document works through, mirroring and the side rule, and the
detector on a real portrait: a clean face must yield no confident mole, and a
mole painted at a known spot must be found there and read correctly.

The old detector reported four "moles" on every face it was shown (the darkest
pixel in nine fixed circles, which included the nostrils and the lip line).
"""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.services.face_cv import mole_rules as R
from app.services.face_cv import moles as M

FIXTURE = Path(__file__).parent / "fixtures" / "face_portrait.png"


# ---------------------------------------------------------------- rule table


def test_every_location_is_complete_in_three_languages():
    assert len(R.MOLE_ZONES) == 43
    for zid, z in R.MOLE_ZONES.items():
        for lang in ("en", "bn", "hi"):
            assert z["name"][lang].strip(), (zid, lang)
            assert z["male"][lang].strip(), (zid, lang)
            assert z["female"][lang].strip(), (zid, lang)
        assert z["side"] in ("right", "left", "center")
        assert z["source"].startswith("MOL p.")
        assert z["anchors"], zid


def test_mirror_pairs_are_symmetric_and_side_correct():
    for a, b in R.MIRROR.items():
        assert R.MIRROR[b] == a
        assert {R.MOLE_ZONES[a]["side"], R.MOLE_ZONES[b]["side"]} == {"right", "left"}
    # every sided location has a counterpart
    for zid, z in R.MOLE_ZONES.items():
        if z["side"] != "center":
            assert zid in R.MIRROR, zid


def test_ears_are_tap_only():
    assert {z for z, d in R.MOLE_ZONES.items() if not d["auto"]} == {
        "ear_right",
        "ear_left",
        "earlobe",
        "behind_ear",
    }


@pytest.mark.parametrize(
    "side,gender,expected",
    [
        ("right", "male", "favourable"),
        ("left", "male", "mixed"),
        ("left", "female", "favourable"),
        ("right", "female", "mixed"),
        ("center", "male", "neutral"),
        ("center", "female", "neutral"),
    ],
)
def test_side_rule(side, gender, expected):
    assert R.polarity_for(side, gender) == expected


# -------------------------------------------- golden cases (MOL pp. 7–8)


def test_case_c1_man_raised_brown_right_cheek():
    r = R.interpret("cheek_right", "male", colour="brown")
    assert "Confidence and influence at work" in r["interpretation_en"]
    assert "balance and practicality" in r["interpretation_en"]
    assert r["polarity"] == "favourable"


def test_case_c2_woman_upper_lip_and_earlobe():
    lip = R.interpret("upper_lip", "female")["interpretation_en"]
    lobe = R.interpret("earlobe", "female")["interpretation_en"]
    assert "Sociable" in lip
    assert "Good fortune" in lobe


def test_case_c3_round_black_between_brows():
    r = R.interpret("between_brows", "male", colour="black")
    assert "Concentration, intelligence" in r["interpretation_en"]
    assert "resolve and courage" in r["interpretation_en"]


def test_case_q1_woman_hairline_and_right_forehead():
    assert "Settling away" in R.interpret("forehead_hairline", "female")["interpretation_en"]
    assert (
        "early start to career success"
        in R.interpret("forehead_right", "female")["interpretation_en"]
    )


def test_case_q2_man_nose_tip_is_expenses_not_windfall():
    r = R.interpret("nose_tip", "male")
    assert "expenses" in r["interpretation_en"]
    assert "windfall" not in r["interpretation_en"].lower()


def test_case_q3_under_eye_reads_emotion():
    assert "sensitive" in R.interpret("under_eye_right", "female")["interpretation_en"]
    assert "soft heart" in R.interpret("under_eye_left", "male")["interpretation_en"]


def test_case_q4_irregular_mark_gets_medical_note_not_a_reading():
    r = R.interpret("cheek_left", "male", colour="black", medical_flag=True)
    assert r["readable"] is False
    assert "dermatologist" in r["interpretation_en"]
    assert r["is_auspicious"] is False


def test_case_q5_twin_moles():
    r = R.interpret("chin_center", "female", twin=True)
    assert "mixed and later" in r["interpretation_en"]


def test_mirrored_photo_swaps_side():
    r = R.interpret("cheek_right", "male", mirrored=True)
    assert r["zone_id"] == "cheek_left"
    assert r["polarity"] == "mixed"


def test_bindi_is_not_read():
    r = R.interpret("between_brows", "female", cosmetic_suspect=True)
    assert r["readable"] is False
    assert "bindi" in r["interpretation_en"]


def test_unknown_zone():
    assert R.interpret("elbow", "male") is None


# ------------------------------------------------------------------ detector


@pytest.fixture(scope="module")
def portrait():
    pytest.importorskip("mediapipe")
    from app.services.face_cv.detector import get_landmarker

    lm = get_landmarker()
    img = cv2.cvtColor(cv2.imread(str(FIXTURE)), cv2.COLOR_BGR2RGB)
    det = lm.detect(img)
    if not det.landmarks_px:
        pytest.skip("landmarker unavailable")
    pts = np.asarray(det.landmarks_px, float)
    f = 380.0 / np.linalg.norm(pts[234] - pts[454])  # a typical live-scan face width
    img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
    det = lm.detect(img)
    return img, det.landmarks_px


def _paint(img, x, y, d_px, rgb=(92, 60, 45)):
    out = img.astype(np.float32).copy()
    yy, xx = np.ogrid[: img.shape[0], : img.shape[1]]
    r = d_px / 2
    dist = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    a = np.clip((r - dist) / max(1.0, r * 0.35) + 0.5, 0, 1)[..., None] * 0.92
    out = out * (1 - a) + np.array(rgb, np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


def test_clean_face_has_no_confident_mole(portrait):
    img, lmk = portrait
    moles, meta = M.detect_and_interpret(img, lmk, "male")
    assert meta["status"] == "ok"
    assert [m for m in moles if m["preselected"]] == []


@pytest.mark.parametrize("zone", ["nose_tip", "cheek_right", "chin_left", "forehead_center"])
def test_painted_mole_is_found_in_its_zone(portrait, zone):
    img, lmk = portrait
    pts = np.asarray(lmk, float)[:, :2]
    u, v, fw = M._axes(pts)
    x, y = M._anchor_point(pts, R.MOLE_ZONES[zone]["anchors"][0], u, v, fw)
    painted = _paint(img, x, y, 3.0 * fw / M.FACE_WIDTH_MM)
    moles, _ = M.detect_and_interpret(painted, lmk, "female")
    hits = [m for m in moles if math.hypot(m["x"] - x, m["y"] - y) <= 6]
    assert hits, f"mole at {zone} not found"
    assert hits[0]["zone_id"] == zone
    assert hits[0]["detection"] == "likely"
    assert hits[0]["gender_used"] == "female"


def test_small_face_is_not_scanned(portrait):
    img, lmk = portrait
    small = cv2.resize(img, None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA)
    pts = (np.asarray(lmk, float) * 0.4).tolist()
    moles, meta = M.detect_and_interpret(small, pts, "male")
    assert meta["status"] == "low_resolution"
    assert moles == []


def test_anchors_cover_every_location(portrait):
    img, lmk = portrait
    h, w = img.shape[:2]
    zones = {a["zone_id"] for a in M.mole_anchors(lmk, w, h)}
    assert zones == set(R.MOLE_ZONES)


def test_sides_follow_the_person_not_the_image(portrait):
    """In an unmirrored photo the person's right is on the image's left."""
    img, lmk = portrait
    h, w = img.shape[:2]
    a = {x["zone_id"]: x for x in M.mole_anchors(lmk, w, h)}
    assert a["cheek_right"]["x_norm"] < a["cheek_left"]["x_norm"]
    assert a["eyebrow_right"]["x_norm"] < a["eyebrow_left"]["x_norm"]


@pytest.mark.parametrize("skin", [(224, 180, 150), (150, 100, 70)])
@pytest.mark.parametrize(
    "rgb,expected",
    [
        ((92, 60, 45), "brown"),
        ((150, 105, 80), "brown"),
        ((70, 45, 35), "brown"),
        ((42, 30, 28), "black"),
        ((55, 52, 50), "black"),
        ((185, 40, 50), "red"),
        ((110, 25, 35), "red"),
    ],
)
def test_colour_on_fair_and_dark_skin(skin, rgb, expected):
    """Brown stays brown even when it is darker than the skin; black is the neutral one."""

    def lab(c):
        return cv2.cvtColor(np.uint8([[c]]), cv2.COLOR_RGB2LAB)[0, 0].astype(float)

    assert M._colour(lab(rgb), lab(skin)) == expected


@pytest.mark.parametrize(
    "zone,colour,redness,d_mm,expected",
    [
        ("between_brows", "black", 0.0, 3.1, True),  # red bindi in dim light reads as black
        ("between_brows", "red", 12.0, 4.0, True),
        ("between_brows", "brown", 1.0, 3.0, False),  # a brown mole stays a mole
        ("between_brows", "black", 0.0, 2.0, False),  # too small for a bindi
        ("forehead_lower", "red", 8.0, 3.0, True),
        ("forehead_lower", "black", 0.0, 3.0, False),
        ("cheek_left", "red", 20.0, 4.0, False),  # not on the brow line
    ],
)
def test_bindi_rule(zone, colour, redness, d_mm, expected):
    assert M._looks_like_bindi(zone, colour, redness, d_mm) is expected


def test_beard_zones_need_more_confidence():
    assert M.LIKELY_CONFIDENCE_HAIR_ZONE > M.LIKELY_CONFIDENCE
    assert {"upper_lip", "below_lip", "chin_center", "jaw"} <= M.HAIR_ZONES


def test_older_page_without_gender_gets_only_confident_moles():
    from app.api.v1.face_reading import _moles_for_client

    moles = [
        {"zone_id": "cheek_right", "preselected": True},
        {"zone_id": "upper_lip", "preselected": False},  # "possible"
        {"zone_id": "between_brows", "preselected": False},  # bindi
    ]
    legacy = _moles_for_client(moles, None)
    assert [m["zone_id"] for m in legacy] == ["cheek_right"]
    assert legacy[0]["planet"] == "—"
    assert _moles_for_client(moles, "female") == moles
