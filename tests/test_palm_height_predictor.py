"""Tests for the Samudrika Biometric Hand-Length to Height Predictor Engine.

Verifies 100% exact parity with every row of the client's authoritative whiteboard
chart (`New Resources/WhatsApp Image 2026-11-30 at 10.21.16 AM.jpeg`) plus edge-case
resilience, 3D MediaPipe landmark extraction, and pipeline integration.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.api.v1.palm_reading import _safe_float, height_chart, height_prediction
from app.schemas.palm_reading import HeightPredictionRequest, PalmScanResponse
from app.services.palm_cv.height_predictor import (
    build_reference_chart,
    estimate_hand_length_cm_from_landmarks,
    normalize_gender,
    parse_safe_hand_length_cm,
    predict_height_for_gender,
    predict_height_from_hand,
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
