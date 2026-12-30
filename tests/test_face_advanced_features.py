import pytest
from app.services.face_cv.depth_volumetric import calculate_3d_volumetric_measurements
from app.services.face_cv.timeline_100 import get_timeline_forecast_for_age
from app.services.face_cv.ayurveda import analyze_ayurvedic_prakriti
from app.services.face_cv.birth_rectification import evaluate_birth_time_rectification
from app.services.face_cv.couple_matching import calculate_couple_face_compatibility


def test_3d_volumetric_measurements():
    # 478 mock 3d landmarks
    mock_3d = [[0.5, 0.5, -0.05 * (i % 10)] for i in range(478)]
    res = calculate_3d_volumetric_measurements(mock_3d)
    assert "forehead_inclination_3d" in res
    assert "nose_projection_3d" in res
    assert "cheek_prominence_3d" in res
    assert "chin_projection_3d" in res
    assert "volumetric_convexity_3d" in res


def test_timeline_100():
    for age in [14, 28, 35, 48, 65]:
        forecast = get_timeline_forecast_for_age(age, {})
        assert forecast["age"] == age
        assert len(forecast["epoch_name_en"]) > 0
        assert len(forecast["epoch_name_bn"]) > 0
        assert len(forecast["prediction_en"]) > 0
        assert 0.0 <= forecast["norm_x"] <= 1.0
        assert 0.0 <= forecast["norm_y"] <= 1.0


# Keys the scanner actually produces. The old tests used names it never
# produces (face_ratio, lip_fullness, ...), so every engine fell back to its
# defaults and returned nearly the same answer for every face.
# AVERAGE is the median of the 98 calibration faces, as the scanner measures them.
AVERAGE = {
    "wh_ratio": 0.864, "jaw_cheek": 0.799, "forehead_h": 0.205, "lip_thick": 0.368,
    "cheek_full": 0.895, "eye_open": 0.332, "eye_size": 0.205, "nose_w": 0.270,
}
LONG_LEAN = {**AVERAGE, "wh_ratio": 0.77, "lip_thick": 0.24, "cheek_full": 0.862,
             "eye_size": 0.182, "jaw_cheek": 0.76}
BROAD_FULL = {**AVERAGE, "wh_ratio": 0.96, "lip_thick": 0.47, "cheek_full": 0.930,
              "eye_size": 0.224, "jaw_cheek": 0.835}


def test_ayurvedic_prakriti_follows_the_face():
    lean = analyze_ayurvedic_prakriti(LONG_LEAN)
    broad = analyze_ayurvedic_prakriti(BROAD_FULL)
    assert lean["dominant_dosha"] == "Vata"
    assert broad["dominant_dosha"] == "Kapha"
    assert round(lean["vata_percentage"] + lean["pitta_percentage"] + lean["kapha_percentage"]) == 100
    assert lean["ojas_score"] is None  # a photo cannot measure it
    assert len(lean["diet_advice_bn"]) > 0
    assert "pulse" in lean["basis_note_en"]


def test_medium_face_is_pitta_and_leans_to_neither_side():
    # Pitta is the medium build; a face medium in everything is neither lean
    # (Vata) nor full (Kapha), and those two must come out level.
    a = analyze_ayurvedic_prakriti(AVERAGE)
    assert a["dominant_dosha"] == "Pitta"
    assert abs(a["vata_percentage"] - a["kapha_percentage"]) < 5


def test_ayurveda_without_measurements_gives_nothing():
    assert analyze_ayurvedic_prakriti({"face_ratio": 1.45}) == {}


def test_birth_rectification_uses_the_face():
    # a long, lean, thin-lipped face fits Saturn, not Venus
    sat = evaluate_birth_time_rectification("Capricorn", "Saturn", LONG_LEAN, ascendant_degree=10)
    ven = evaluate_birth_time_rectification("Taurus", "Venus", LONG_LEAN, ascendant_degree=10)
    assert sat["is_exact_match"] is True
    assert ven["is_exact_match"] is False
    assert sat["match_confidence_pct"] > ven["match_confidence_pct"]
    assert "cannot prove" in sat["rectification_guidance_en"]
    assert len(sat["rectification_guidance_bn"]) > 0


def test_birth_rectification_minutes_come_from_the_ascendant_degree():
    # Pisces lagna (Jupiter) at 25°; Aries (Mars) rises 5° = ~20 min later
    m = {**AVERAGE, "jaw_cheek": 0.89, "cheek_full": 0.88, "lip_thick": 0.16,
         "forehead_h": 0.14, "nose_w": 0.25}
    r = evaluate_birth_time_rectification("Pisces", "Jupiter", m, ascendant_degree=25)
    assert r["is_exact_match"] is False
    assert r["suggested_lagna"] == "Aries"
    assert r["suggested_offset_minutes"] == 20


def test_birth_rectification_without_data_gives_nothing():
    assert evaluate_birth_time_rectification("Aries", "Mars", {"jaw_width_ratio": 0.78}) is None


def test_couple_face_compatibility_depends_on_both_faces():
    same = calculate_couple_face_compatibility(AVERAGE, AVERAGE)
    apart = calculate_couple_face_compatibility(LONG_LEAN, BROAD_FULL)
    assert same["overall_compatibility_score"] != apart["overall_compatibility_score"]
    assert apart["communication_harmony_score"] < same["communication_harmony_score"]
    assert apart["challenges_en"]
    assert len(same["strengths_bn"]) > 0
    assert len(same["harmonizing_advice_bn"]) > 0


def test_couple_face_compatibility_refuses_a_missing_face():
    with pytest.raises(ValueError):
        calculate_couple_face_compatibility(AVERAGE, {})
