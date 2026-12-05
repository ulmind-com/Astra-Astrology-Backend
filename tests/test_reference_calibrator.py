"""Accuracy & adversarial resilience tests for ISO Card and Coin reference calibration."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

from app.services.palm_cv.height_predictor import predict_height_from_hand
from app.services.palm_cv.pipeline import execute_scan
from app.services.palm_cv.reference_calibrator import (
    detect_reference_object_calibration,
    normalize_reference_mode,
)


def _make_synthetic_landmarks(
    wrist_xy: tuple[float, float],
    tip_xy: tuple[float, float],
) -> list[list[float]]:
    """Build 21 anatomically plausible pixel landmarks between wrist and middle tip."""
    wx, wy = wrist_xy
    tx, ty = tip_xy
    dx, dy = tx - wx, ty - wy
    span = math.hypot(dx, dy)
    ux, uy = dx / span, dy / span
    px, py = -uy, ux  # perpendicular across palm width

    lm = [[wx, wy] for _ in range(21)]
    lm[0] = [wx, wy]
    lm[5] = [wx + ux * span * 0.50 - px * span * 0.16, wy + uy * span * 0.50 - py * span * 0.16]
    lm[9] = [wx + ux * span * 0.52, wy + uy * span * 0.52]
    lm[10] = [wx + ux * span * 0.72, wy + uy * span * 0.72]
    lm[11] = [wx + ux * span * 0.87, wy + uy * span * 0.87]
    lm[12] = [tx, ty]
    lm[13] = [wx + ux * span * 0.50 + px * span * 0.13, wy + uy * span * 0.50 + py * span * 0.13]
    lm[17] = [wx + ux * span * 0.45 + px * span * 0.25, wy + uy * span * 0.45 + py * span * 0.25]
    lm[4] = [wx + ux * span * 0.42 - px * span * 0.34, wy + uy * span * 0.42 - py * span * 0.34]
    lm[8] = [wx + ux * span * 0.92 - px * span * 0.15, wy + uy * span * 0.92 - py * span * 0.15]
    lm[16] = [wx + ux * span * 0.93 + px * span * 0.13, wy + uy * span * 0.93 + py * span * 0.13]
    lm[20] = [wx + ux * span * 0.80 + px * span * 0.24, wy + uy * span * 0.80 + py * span * 0.24]
    return lm


def test_normalize_reference_mode_aliases() -> None:
    assert normalize_reference_mode(None) == "auto"
    assert normalize_reference_mode("card") == "iso_card"
    assert normalize_reference_mode("ATM_CARD") == "iso_card"
    assert normalize_reference_mode("coin_10") == "coin_inr_10"
    assert normalize_reference_mode("coin_5") == "coin_inr_5"
    assert normalize_reference_mode("off") == "none"


def test_iso_card_calibration_recovers_exact_20cm_5ft8_male() -> None:
    # Canvas 920x1000, px_per_cm = 30.0 -> 20.0 cm hand = 600 px vertical span
    h, w = 920, 1000
    px_per_cm = 30.0
    img = np.full((h, w, 3), (45, 38, 34), dtype=np.uint8)

    wrist = (320.0, 760.0)
    tip = (320.0, 160.0)  # 600 px == 20.0 cm
    lm = _make_synthetic_landmarks(wrist, tip)

    # Paint simple skin palm strip so boundary refinement sees sharp dark background
    cv2.rectangle(img, (250, 160), (390, 760), (218, 172, 145), -1)

    # Paint ISO ID-1 card (8.56 x 5.398 cm = 256.8 x 161.9 px), rotated +10 deg on right side
    card_w = int(round(8.56 * px_per_cm))
    card_h = int(round(5.398 * px_per_cm))
    box = cv2.boxPoints(((760.0, 520.0), (float(card_w), float(card_h)), 10.0)).astype(np.int32)
    cv2.fillConvexPoly(img, box, (238, 240, 245))
    cv2.polylines(img, [box], True, (25, 30, 40), 2)

    ref = detect_reference_object_calibration(img, lm, reference_mode="auto")
    assert ref["detected"] is True
    assert ref["type"] == "iso_card"
    assert abs(ref["calibrated_hand_length_cm"] - 20.0) <= 0.35
    assert ref["quad_norm"] is not None and len(ref["quad_norm"]) == 4

    pred = predict_height_from_hand(
        gender="male",
        landmarks_px=lm,
        image_rgb=img,
        reference_mode="auto",
    )
    assert pred["measurement_source"] == "reference_card_calibrated"
    assert pred["primary_prediction"]["height_range_ft_in"] == '5ft 8" – 5ft 9"'


def test_inr10_coin_calibration_recovers_exact_19cm_female() -> None:
    h, w = 900, 960
    px_per_cm = 32.0
    img = np.full((h, w, 3), (38, 42, 48), dtype=np.uint8)

    wrist = (280.0, 740.0)
    tip = (280.0, 132.0)  # 608 px == 19.0 cm
    lm = _make_synthetic_landmarks(wrist, tip)
    cv2.rectangle(img, (220, 132), (340, 740), (218, 172, 145), -1)

    # INR Rs 10 coin diameter = 2.70 cm => r = 1.35 * 32 = 43.2 px
    coin_r = int(round(1.35 * px_per_cm))
    cv2.circle(img, (720, 480), coin_r, (205, 198, 170), -1)
    cv2.circle(img, (720, 480), coin_r, (120, 110, 85), 2)
    cv2.circle(img, (720, 480), int(coin_r * 0.68), (175, 165, 130), 2)

    ref = detect_reference_object_calibration(img, lm, reference_mode="coin_inr_10")
    assert ref["detected"] is True
    assert ref["type"] == "coin_inr_10"
    assert abs(ref["calibrated_hand_length_cm"] - 19.0) <= 0.35
    assert ref["center_norm"] is not None

    # Auto mode also auto-detects the strict bimetallic INR Rs 10 coin without button click
    ref_auto = detect_reference_object_calibration(img, lm, reference_mode="auto")
    assert ref_auto["detected"] is True
    assert ref_auto["type"] == "coin_inr_10"

    pred = predict_height_from_hand(
        gender="female",
        landmarks_px=lm,
        image_rgb=img,
        reference_mode="coin_inr_10",
    )
    assert pred["measurement_source"] == "reference_coin_calibrated"
    assert pred["primary_prediction"]["height_range_ft_in"] == '5ft 8" – 5ft 9"'


def test_adversarial_false_positive_rejection_and_fixture_safety() -> None:
    h, w = 900, 900
    img = np.full((h, w, 3), (40, 40, 40), dtype=np.uint8)
    wrist = (450.0, 720.0)
    tip = (450.0, 220.0)
    lm = _make_synthetic_landmarks(wrist, tip)

    # 1. Watch strap / white card INSIDE the wrist zone -> must be masked out!
    cv2.rectangle(img, (405, 720), (495, 780), (240, 240, 240), -1)
    # 2. Wrong aspect giant rectangle (1.586 but implying hand = 6 cm) -> must reject!
    cv2.rectangle(img, (20, 20), (735, 470), (230, 230, 230), -1)
    assert detect_reference_object_calibration(img, lm, reference_mode="auto")["detected"] is False

    # 3. Real palm.jpg has NO reference card on its wood table -> must NOT false-trigger!
    raw = Path(__file__).resolve().parent / "fixtures" / "palm.jpg"
    res = execute_scan(raw.read_bytes(), include_images=False, birth_details={"gender": "male"})
    assert res.status == "ok"
    hp = res.height_prediction
    assert hp["measurement_source"] == "cv_estimated_3d"
    assert hp["reference_object"]["detected"] is False
    assert 1.0 <= hp["boundary_refinement_factor"] <= 1.025

    # 4. Malformed inputs never crash
    assert detect_reference_object_calibration(None, None)["detected"] is False
    tiny = np.zeros((12, 12, 3), dtype=np.uint8)
    assert detect_reference_object_calibration(tiny, lm)["detected"] is False
    bad_lm = [[float("nan"), float("nan")]] * 21
    assert detect_reference_object_calibration(img, bad_lm)["detected"] is False
