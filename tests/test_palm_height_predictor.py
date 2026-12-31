"""Tests for the Samudrika Biometric Hand-Length to Height Predictor Engine.

Verifies 100% exact parity with every row of the client's authoritative whiteboard
chart (`New Resources/WhatsApp Image 2026-11-30 at 10.21.16 AM.jpeg`) plus edge-case
resilience, 3D MediaPipe landmark extraction, and pipeline integration.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from app.api.v1.palm_reading import (
    _safe_float,
    height_chart,
    height_prediction,
    height_reverse_check,
)
from app.schemas.palm_reading import (
    HeightPredictionRequest,
    HeightReverseCheckRequest,
    PalmScanResponse,
)
from app.services.palm_cv.height_predictor import (
    build_reference_chart,
    classify_hand_size_band,
    estimate_hand_length_cm_from_landmarks,
    expected_hand_length_from_height,
    normalize_gender,
    parse_safe_hand_length_cm,
    parse_safe_sample_count,
    predict_height_for_gender,
    predict_height_from_hand,
    refine_anatomical_hand_span,
    snap_half_cm,
)
from app.services.palm_cv.pipeline import execute_scan

EXPECTED_FEMALE_CHART: list[tuple[float, str]] = [
    (17.0, '5ft 0" – 5ft 1"'),
    (17.5, '5ft 2" – 5ft 3"'),
    (18.0, '5ft 4" – 5ft 5"'),
    (18.5, '5ft 6" – 5ft 7"'),
    (19.0, '5ft 8" – 5ft 9"'),
    (19.5, '5ft 10" – 5ft 11"'),
    (20.0, '6ft 0" – 6ft 1"'),
    (20.5, '6ft 2" – 6ft 3"'),
]

EXPECTED_MALE_CHART: list[tuple[float, str]] = [
    (18.0, '5ft 0" – 5ft 1"'),
    (18.5, '5ft 2" – 5ft 3"'),
    (19.0, '5ft 4" – 5ft 5"'),
    (19.5, '5ft 6" – 5ft 7"'),
    (20.0, '5ft 8" – 5ft 9"'),
    (20.5, '5ft 10" – 5ft 11"'),
    (21.0, '6ft 0" – 6ft 1"'),
    (21.5, '6ft 2" – 6ft 3"'),
    (22.0, '6ft 4" – 6ft 5"'),
    (22.5, '6ft 6" – 6ft 7"'),
]


@pytest.mark.parametrize("cm,expected_range", EXPECTED_FEMALE_CHART)
def test_female_whiteboard_chart_exact(cm: float, expected_range: str) -> None:
    pred = predict_height_for_gender(cm, "female")
    assert pred["height_range_ft_in"] == expected_range
    assert pred["within_chart_bounds"] is True
    assert pred["chart_status"] == "within_chart"
    assert pred["snapped_chart_cm"] == cm


@pytest.mark.parametrize("cm,expected_range", EXPECTED_MALE_CHART)
def test_male_whiteboard_chart_exact(cm: float, expected_range: str) -> None:
    pred = predict_height_for_gender(cm, "male")
    assert pred["height_range_ft_in"] == expected_range
    assert pred["within_chart_bounds"] is True
    assert pred["chart_status"] == "within_chart"
    assert pred["snapped_chart_cm"] == cm


def test_reference_chart_completeness() -> None:
    chart = build_reference_chart()
    assert len(chart["female"]) == 8
    assert len(chart["male"]) == 10
    assert chart["female"][0]["height_range_ft_in"] == '5ft 0" – 5ft 1"'
    assert chart["male"][-1]["height_range_ft_in"] == '6ft 6" – 6ft 7"'


def test_half_cm_snapping_and_intermediate_continuity() -> None:
    assert snap_half_cm(18.2) == 18.0
    assert snap_half_cm(18.25) == 18.5
    assert snap_half_cm(18.3) == 18.5
    assert snap_half_cm(18.74) == 18.5
    assert snap_half_cm(18.75) == 19.0

    pred = predict_height_for_gender(18.3, "male")
    assert pred["snapped_chart_cm"] == 18.5
    assert pred["height_range_ft_in"] == '5ft 2" – 5ft 3"'
    assert pred["continuous_height_in"] > 61.0


def test_out_of_chart_extrapolation_and_safety_bounds() -> None:
    below = predict_height_for_gender(16.0, "female")
    assert below["chart_status"] == "below_chart"
    assert below["within_chart_bounds"] is False
    assert below["height_range_ft_in"] == '4ft 8" – 4ft 9"'

    above = predict_height_for_gender(23.5, "male")
    assert above["chart_status"] == "above_chart"
    assert above["within_chart_bounds"] is False
    assert above["height_range_ft_in"] == '6ft 10" – 6ft 11"'


def test_malformed_inputs_never_crash() -> None:
    assert parse_safe_hand_length_cm(None) is None
    assert parse_safe_hand_length_cm(True) is None
    assert parse_safe_hand_length_cm(False) is None
    assert parse_safe_hand_length_cm(float("nan")) is None
    assert parse_safe_hand_length_cm(float("inf")) is None
    assert parse_safe_hand_length_cm(-5) is None
    assert parse_safe_hand_length_cm("not-a-number") is None
    assert parse_safe_hand_length_cm("19.5") == 19.5
    assert parse_safe_hand_length_cm(500.0) == 26.0
    assert parse_safe_hand_length_cm(2.0) == 12.0

    assert normalize_gender("F") == "female"
    assert normalize_gender("Male") == "male"
    assert normalize_gender("undisclosed") is None
    assert normalize_gender(None) is None

    empty = predict_height_from_hand()
    assert empty["available"] is False
    assert empty["measurement_source"] == "unavailable"
    assert len(empty["chart_reference"]["male"]) == 10


def test_world_landmarks_estimation_and_guards() -> None:
    assert estimate_hand_length_cm_from_landmarks(None) is None
    assert estimate_hand_length_cm_from_landmarks([]) is None
    assert estimate_hand_length_cm_from_landmarks([[0.0, 0.0, 0.0]] * 21) is None

    bad_nan = [[0.0, 0.0, 0.0]] * 21
    bad_nan[12] = [float("nan"), 10.0, 0.0]
    assert estimate_hand_length_cm_from_landmarks(bad_nan) is None

    # Synthetic 19.0 cm (190 mm) vertical hand chain
    pts = [[0.0, 0.0, 0.0]] * 21
    pts[0] = [0.0, 0.0, 0.0]
    pts[9] = [0.0, -95.0, 0.0]
    pts[10] = [0.0, -135.0, 0.0]
    pts[11] = [0.0, -165.0, 0.0]
    pts[12] = [0.0, -190.0, 0.0]
    cm = estimate_hand_length_cm_from_landmarks(pts)
    assert cm == 19.0

    res = predict_height_from_hand(gender="male", world_landmarks_mm=pts)
    assert res["available"] is True
    assert res["measurement_source"] == "cv_estimated_3d"
    assert res["primary_prediction"]["height_range_ft_in"] == '5ft 4" – 5ft 5"'


def test_pipeline_scan_populates_height_prediction() -> None:
    fixture = Path(__file__).resolve().parent / "fixtures" / "palm.jpg"
    raw = fixture.read_bytes()

    # 1. Auto 3D CV estimation without gender
    res_auto = execute_scan(raw, include_images=False)
    assert res_auto.status == "ok"
    hp_auto = res_auto.height_prediction
    assert hp_auto["available"] is True
    assert hp_auto["measurement_source"] == "cv_estimated_3d"
    assert hp_auto["cv_estimated_hand_length_cm"] is not None
    assert "female" in hp_auto["predictions_by_gender"]
    assert "male" in hp_auto["predictions_by_gender"]
    assert hp_auto["primary_prediction"] is None

    # 2. Manual ruler-calibrated override with gender
    res_cal = execute_scan(
        raw,
        include_images=False,
        birth_details={"gender": "female", "hand_length_cm": 19.0},
    )
    assert res_cal.status == "ok"
    hp_cal = res_cal.height_prediction
    assert hp_cal["measurement_source"] == "manual_calibrated"
    assert hp_cal["hand_length_cm"] == 19.0
    assert hp_cal["selected_gender"] == "female"
    assert hp_cal["primary_prediction"]["height_range_ft_in"] == '5ft 8" – 5ft 9"'
    assert math.isclose(res_cal.measurements["estimated_hand_length_cm"], 19.0)

    # 3. Validate PalmScanResponse serialization includes height_prediction cleanly
    model_payload = PalmScanResponse(
        scan_id=res_cal.scan_id,
        status="ok",
        height_prediction=hp_cal,
    )
    assert (
        model_payload.height_prediction["primary_prediction"]["height_range_ft_in"]
        == '5ft 8" – 5ft 9"'
    )


@pytest.mark.asyncio
async def test_height_prediction_endpoints_and_validation() -> None:
    req = HeightPredictionRequest(hand_length_cm=20.0, gender="male")
    res = await height_prediction(req)
    assert res.data["available"] is True
    assert res.data["primary_prediction"]["height_range_ft_in"] == '5ft 8" – 5ft 9"'

    chart_res = await height_chart()
    assert len(chart_res.data["female"]) == 8
    assert len(chart_res.data["male"]) == 10

    with pytest.raises(ValidationError):
        HeightPredictionRequest(hand_length_cm=5.0, gender="male")
    with pytest.raises(ValidationError):
        HeightPredictionRequest(hand_length_cm=45.0, gender="female")


def test_safe_float_payload_guards() -> None:
    assert _safe_float("22.5726", 1.0) == 22.5726
    assert _safe_float("invalid", 5.5) == 5.5
    assert _safe_float(None, 5.5) == 5.5
    assert _safe_float(float("nan"), 5.5) == 5.5
    assert _safe_float(float("inf"), 5.5) == 5.5
    assert parse_safe_sample_count("9") == 9
    assert parse_safe_sample_count("-4") is None
    assert parse_safe_sample_count("abc") is None


def test_boundary_refinement_and_size_band_classification() -> None:
    # Without image/landmarks -> neutral factor 1.0 and None pins
    empty_ref = refine_anatomical_hand_span(None, None)
    assert empty_ref["boundary_refinement_factor"] == 1.0
    assert empty_ref["wrist_pin_norm"] is None
    assert empty_ref["knuckle_pin_norm"] is None
    assert empty_ref["middle_tip_pin_norm"] is None

    # Synthetic dark background with skin-toned hand strip from y=40..190
    img = np.zeros((240, 240, 3), dtype=np.uint8)
    img[40:190, 95:145] = [215, 168, 140]  # RGB skin tone
    lm = [[120.0, 180.0]] * 21
    lm[9] = [120.0, 115.0]
    lm[12] = [120.0, 52.0]
    ref = refine_anatomical_hand_span(img, lm)
    assert 1.0 <= ref["boundary_refinement_factor"] <= 1.025
    for key in ("wrist_pin_norm", "knuckle_pin_norm", "middle_tip_pin_norm"):
        x, y = ref[key]
        assert 0.01 <= x <= 0.99
        assert 0.01 <= y <= 0.99

    assert classify_hand_size_band(17.5, "female") == "petite"
    assert classify_hand_size_band(18.5, "female") == "balanced_medium"
    assert classify_hand_size_band(20.0, "female") == "tall_broad"
    assert classify_hand_size_band(18.0, "male") == "petite"
    assert classify_hand_size_band(20.0, "male") == "balanced_medium"
    assert classify_hand_size_band(22.0, "male") == "tall_broad"


def test_burst_averaging_precedence_and_reverse_check() -> None:
    # When burst_sample_count >= 3, burst_hand_length_cm wins over single-frame 3D
    pred_burst = predict_height_from_hand(
        gender="female",
        burst_hand_length_cm=18.5,
        burst_sample_count=10,
    )
    assert pred_burst["available"] is True
    assert pred_burst["measurement_source"] == "cv_burst_3d"
    assert pred_burst["burst_sample_count"] == 10
    assert pred_burst["hand_length_cm"] == 18.5
    assert pred_burst["primary_prediction"]["size_band"] == "balanced_medium"

    # Explicit screen_dpi_calibrated source wins over burst
    pred_dpi = predict_height_from_hand(
        hand_length_cm=19.2,
        gender="female",
        burst_hand_length_cm=18.5,
        burst_sample_count=10,
        measurement_source_override="screen_dpi_calibrated",
    )
    assert pred_dpi["measurement_source"] == "screen_dpi_calibrated"
    assert pred_dpi["hand_length_cm"] == 19.2

    rev = expected_hand_length_from_height(5, 8, "female")
    assert rev["expected_hand_length_cm"] == 19.0
    assert rev["nearest_chart_step_cm"] == 19.0


@pytest.mark.asyncio
async def test_height_reverse_check_endpoint_and_pipeline_pins() -> None:
    req = HeightReverseCheckRequest(
        height_ft=5,
        height_in=8,
        gender="male",
        scanned_hand_length_cm=20.4,
    )
    res = await height_reverse_check(req)
    assert res.data["expected_hand_length_cm"] == 20.0
    assert math.isclose(res.data["delta_cm"], 0.4)

    cal_req = HeightPredictionRequest(
        hand_length_cm=19.5,
        gender="female",
        measurement_source="screen_dpi_calibrated",
    )
    cal_res = await height_prediction(cal_req)
    assert cal_res.data["measurement_source"] == "screen_dpi_calibrated"

    fixture = Path(__file__).resolve().parent / "fixtures" / "palm.jpg"
    raw = fixture.read_bytes()
    res_burst = execute_scan(
        raw,
        include_images=False,
        birth_details={
            "gender": "male",
            "burst_hand_length_cm": 19.5,
            "burst_sample_count": 9,
        },
    )
    assert res_burst.status == "ok"
    hp = res_burst.height_prediction
    assert hp["measurement_source"] == "cv_burst_3d"
    assert 1.0 <= hp["boundary_refinement_factor"] <= 1.025
    assert len(hp["wrist_pin_norm"]) == 2
    assert len(hp["middle_tip_pin_norm"]) == 2


def test_camera_estimate_admits_its_margin() -> None:
    est = predict_height_from_hand(gender="male", burst_hand_length_cm=19.5, burst_sample_count=9)
    assert est["is_estimate"] is True
    pred = est["primary_prediction"]
    assert pred["height_range_ft_in"] == '5ft 6" – 5ft 7"'
    assert pred["likely_range_ft_in"] == '5ft 2" – 5ft 11"'

    measured = predict_height_from_hand(gender="male", hand_length_cm=19.5)
    assert measured["is_estimate"] is False
    assert "likely_range_ft_in" not in measured["primary_prediction"]


def test_no_height_from_an_unbelievable_or_cropped_hand() -> None:
    tiny = predict_height_from_hand(gender="male", burst_hand_length_cm=14.4, burst_sample_count=9)
    assert tiny["available"] is False
    assert tiny["unavailable_reason"] == "unclear_size"
    assert tiny["primary_prediction"] is None

    img = np.zeros((240, 240, 3), dtype=np.uint8)
    lm = [[120.0, 180.0]] * 21
    lm[12] = [120.0, -20.0]
    cropped = {"landmarks_px": lm, "image_rgb": img, "gender": "male"}
    cut = predict_height_from_hand(burst_hand_length_cm=19.5, burst_sample_count=9, **cropped)
    assert cut["available"] is False
    assert cut["unavailable_reason"] == "hand_cut_off"
    # A length the person measured does not depend on the photo.
    assert predict_height_from_hand(hand_length_cm=19.5, **cropped)["available"] is True
    for lang in ("en", "bn", "hi"):
        assert cut[f"calibration_note_{lang}"]


@pytest.mark.parametrize("gender", ["female", "male"])
def test_known_height_lands_on_the_chart_row_that_covers_it(gender: str) -> None:
    for total in range(48, 89):
        row = expected_hand_length_from_height(total // 12, total % 12, gender)
        height = predict_height_for_gender(row["nearest_chart_step_cm"], gender)
        assert height["height_min_total_in"] <= total <= height["height_max_total_in"]
