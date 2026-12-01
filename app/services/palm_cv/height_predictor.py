"""Biometric Hand-Length to Physical Height Predictor Engine.

Authoritative Provenance (`New Resources/`):
  - WhatsApp Image 2026-11-30 at 10.21.16 AM.jpeg (Hand Length in cm × M/F → Height in ft & in)
  - WhatsApp Ptt 2026-11-30 at 10.21.51 AM.ogg (Client specification)

Mathematical Law from the Client's Chart:
  - Female baseline: 17.0 cm → 5ft 0" to 5ft 1" (60" – 61")
  - Male baseline:   18.0 cm → 5ft 0" to 5ft 1" (60" – 61")
  - Scaling rate:    +0.5 cm in hand length = +2 inches in height (+4 inches / cm)
  - Chart bounds:
      * Female: 17.0 cm – 20.5 cm (5ft 0" to 6ft 3")
      * Male:   18.0 cm – 22.5 cm (5ft 0" to 6ft 7")
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any, Literal

from app.services.palm_cv import landmarks as L

NormalizedGender = Literal["female", "male"]

FEMALE_BASELINE_CM = 17.0
MALE_BASELINE_CM = 18.0
BASE_MIN_INCHES = 60  # 5ft 0"
INCHES_PER_CM = 4.0   # +2 inches per +0.5 cm

FEMALE_CHART_MIN_CM = 17.0
FEMALE_CHART_MAX_CM = 20.5
MALE_CHART_MIN_CM = 18.0
MALE_CHART_MAX_CM = 22.5

SAFE_MIN_CM = 12.0
SAFE_MAX_CM = 26.0
CM_PER_INCH = 2.54


def normalize_gender(gender: str | None) -> NormalizedGender | None:
    """Normalize user or API gender strings cleanly to 'male', 'female', or None."""
    if not isinstance(gender, str):
        return None
    cleaned = gender.strip().lower()
    if cleaned in {"m", "male", "man", "boy"}:
        return "male"
    if cleaned in {"f", "female", "woman", "girl"}:
        return "female"
    return None


def parse_safe_hand_length_cm(value: Any) -> float | None:
    """Parse an arbitrary input into a safe, finite hand length in cm (clamped if needed)."""
    if value is None or isinstance(value, bool):
        return None
    try:
        cm = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(cm) or cm <= 0:
        return None
    return round(max(SAFE_MIN_CM, min(SAFE_MAX_CM, cm)), 2)


def snap_half_cm(cm: float) -> float:
    """Round deterministically half-up to the nearest 0.5 cm chart step."""
    return round(math.floor(cm * 2.0 + 0.5 + 1e-9) / 2.0, 1)


def _format_ft_in(total_inches: int) -> tuple[int, int, str]:
    feet, inches = divmod(total_inches, 12)
    return feet, inches, f'{feet}ft {inches}"'


def estimate_hand_length_cm_from_landmarks(
    world_landmarks_mm: Sequence[Sequence[float]] | None,
) -> float | None:
    """Compute anatomical hand length (cm) from MediaPipe 3D world landmarks (in mm).

    Traces the skeletal chain from Wrist (0) through Middle MCP (9), PIP (10), DIP (11)
    to Middle Tip (12). Returns None if landmarks are missing, malformed, or degenerate.
    """
    if not world_landmarks_mm or len(world_landmarks_mm) < 21:
        return None

    chain_indices = (
        L.WRIST,
        L.MIDDLE_MCP,
        L.MIDDLE_PIP,
        L.MIDDLE_DIP,
        L.MIDDLE_TIP,
    )
    try:
        pts: list[tuple[float, float, float]] = []
        for idx in chain_indices:
            raw_pt = world_landmarks_mm[idx]
            if len(raw_pt) < 3:
                return None
            x, y, z = float(raw_pt[0]), float(raw_pt[1]), float(raw_pt[2])
            if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
                return None
            pts.append((x, y, z))

        chain_mm = sum(
            math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)
        )
    except (TypeError, ValueError, IndexError):
        return None

    if not math.isfinite(chain_mm) or chain_mm < 80.0 or chain_mm > 320.0:
        return None

    cm = chain_mm / 10.0
    return round(max(SAFE_MIN_CM, min(SAFE_MAX_CM, cm)), 2)


def predict_height_for_gender(
    hand_length_cm: float,
    gender: NormalizedGender,
) -> dict[str, Any]:
    """Predict height bracket and metric metrics for a single normalized gender."""
    clamped_cm = max(SAFE_MIN_CM, min(SAFE_MAX_CM, float(hand_length_cm)))
    snapped_cm = snap_half_cm(clamped_cm)

    baseline = FEMALE_BASELINE_CM if gender == "female" else MALE_BASELINE_CM
    chart_min = FEMALE_CHART_MIN_CM if gender == "female" else MALE_CHART_MIN_CM
    chart_max = FEMALE_CHART_MAX_CM if gender == "female" else MALE_CHART_MAX_CM

    if snapped_cm < chart_min:
        chart_status = "below_chart"
    elif snapped_cm > chart_max:
        chart_status = "above_chart"
    else:
        chart_status = "within_chart"

    # Canonical chart bracket uses the snapped 0.5 cm row.
    min_total_in = int(round(BASE_MIN_INCHES + INCHES_PER_CM * (snapped_cm - baseline)))
    max_total_in = min_total_in + 1

    min_ft, min_in, min_label = _format_ft_in(min_total_in)
    max_ft, max_in, max_label = _format_ft_in(max_total_in)
    height_range_ft_in = f"{min_label} – {max_label}"

    # Continuous anthropometric midpoint directly from exact cm measurement.
    continuous_in = round(BASE_MIN_INCHES + 0.5 + INCHES_PER_CM * (clamped_cm - baseline), 1)
    continuous_cm = round(continuous_in * CM_PER_INCH, 1)

    height_min_cm = int(round(min_total_in * CM_PER_INCH))
    height_max_cm = int(round(max_total_in * CM_PER_INCH))
    height_midpoint_in = round((min_total_in + max_total_in) / 2.0, 1)
    height_midpoint_cm = round(height_midpoint_in * CM_PER_INCH, 1)
    height_range_cm = f"{height_min_cm} – {height_max_cm} cm"

    gender_en = "Female" if gender == "female" else "Male"
    gender_bn = "নারী" if gender == "female" else "পুরুষ"
    gender_hi = "महिला" if gender == "female" else "पुरुष"

    range_note_en = ""
    range_note_bn = ""
    range_note_hi = ""
    if chart_status == "below_chart":
        range_note_en = (
            f" Extrapolated smoothly below the standard {chart_min:.1f} cm "
            f"{gender_en.lower()} chart floor."
        )
        range_note_bn = f" ({chart_min:.1f} সেমি চার্ট সীমার নিচে হওয়ায় গাণিতিক সূত্রে অনুমিত)।"
        range_note_hi = f" ({chart_min:.1f} सेमी चार्ट सीमा से नीचे होने के कारण सूत्र से अनुमानित)।"
    elif chart_status == "above_chart":
        range_note_en = (
            f" Extrapolated smoothly above the standard {chart_max:.1f} cm "
            f"{gender_en.lower()} chart ceiling."
        )
        range_note_bn = f" ({chart_max:.1f} সেমি চার্ট সীমার উপরে হওয়ায় গাণিতিক সূত্রে অনুমিত)।"
        range_note_hi = f" ({chart_max:.1f} सेमी चार्ट सीमा से ऊपर होने के कारण सूत्र से अनुमानित)।"

    summary_en = (
        f"For a {gender_en} palm measuring {clamped_cm:.1f} cm (chart step {snapped_cm:.1f} cm), "
        f"Samudrika anthropometric calibration indicates a height between {height_range_ft_in} "
        f"({height_range_cm}).{range_note_en}"
    )
    summary_bn = (
        f"{gender_bn} জাতকের হাতের দৈর্ঘ্য {clamped_cm:.1f} সেমি (চার্ট ধাপ {snapped_cm:.1f} সেমি) "
        f"অনুযায়ী সামুদ্রিক বায়োমেট্রিক বিচারে আনুমানিক উচ্চতা "
        f"{height_range_ft_in} ({height_range_cm})।{range_note_bn}"
    )
    summary_hi = (
        f"{gender_hi} हथेली की लंबाई {clamped_cm:.1f} सेमी (चार्ट चरण {snapped_cm:.1f} सेमी) "
        f"के अनुसार सामुद्रिक बायोमेट्रिक गणना से अनुमानित कद "
        f"{height_range_ft_in} ({height_range_cm}) है।{range_note_hi}"
    )

    return {
        "gender": gender,
        "hand_length_cm": round(clamped_cm, 2),
        "snapped_chart_cm": snapped_cm,
        "chart_status": chart_status,
        "within_chart_bounds": chart_status == "within_chart",
        "height_range_ft_in": height_range_ft_in,
        "height_min_ft": min_ft,
        "height_min_in": min_in,
        "height_max_ft": max_ft,
        "height_max_in": max_in,
        "height_min_total_in": min_total_in,
        "height_max_total_in": max_total_in,
        "height_midpoint_in": height_midpoint_in,
        "height_range_cm": height_range_cm,
        "height_min_cm": height_min_cm,
        "height_max_cm": height_max_cm,
        "height_midpoint_cm": height_midpoint_cm,
        "continuous_height_in": continuous_in,
        "continuous_height_cm": continuous_cm,
        "summary_en": summary_en,
        "summary_bn": summary_bn,
        "summary_hi": summary_hi,
    }


def build_reference_chart() -> dict[str, list[dict[str, Any]]]:
    """Return the complete canonical whiteboard chart rows for both genders."""
    female_steps = [17.0, 17.5, 18.0, 18.5, 19.0, 19.5, 20.0, 20.5]
    male_steps = [18.0, 18.5, 19.0, 19.5, 20.0, 20.5, 21.0, 21.5, 22.0, 22.5]

    def _rows(steps: list[float], gender: NormalizedGender) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for cm in steps:
            pred = predict_height_for_gender(cm, gender)
            out.append(
                {
                    "hand_length_cm": cm,
                    "height_range_ft_in": pred["height_range_ft_in"],
                    "height_range_cm": pred["height_range_cm"],
                }
            )
        return out

    return {
        "female": _rows(female_steps, "female"),
        "male": _rows(male_steps, "male"),
    }


def predict_height_from_hand(
    hand_length_cm: float | None = None,
    gender: str | None = None,
    world_landmarks_mm: Sequence[Sequence[float]] | None = None,
) -> dict[str, Any]:
    """Produce complete biometric height prediction payload for scan or standalone API.

    Precedence for hand length:
      1. Explicitly supplied `hand_length_cm` (ruler calibrated -> `manual_calibrated`)
      2. 3D skeletal chain from MediaPipe `world_landmarks_mm` (`cv_estimated_3d`)
    """
    manual_cm = parse_safe_hand_length_cm(hand_length_cm)
    cv_cm = estimate_hand_length_cm_from_landmarks(world_landmarks_mm)
    norm_gender = normalize_gender(gender)

    effective_cm: float | None = None
    measurement_source = "unavailable"
    if manual_cm is not None:
        effective_cm = manual_cm
        measurement_source = "manual_calibrated"
    elif cv_cm is not None:
        effective_cm = cv_cm
        measurement_source = "cv_estimated_3d"

    chart_ref = build_reference_chart()

    if effective_cm is None:
        return {
            "available": False,
            "measurement_source": "unavailable",
            "hand_length_cm": None,
            "snapped_chart_cm": None,
            "cv_estimated_hand_length_cm": None,
            "manual_hand_length_cm": None,
            "selected_gender": norm_gender,
            "primary_prediction": None,
            "predictions_by_gender": {},
            "chart_reference": chart_ref,
            "calibration_note_en": (
                "Enter your exact hand length (wrist crease to middle finger tip in cm) "
                "to compute height."
            ),
            "calibration_note_bn": (
                "সঠিক উচ্চতা নির্ণয়ের জন্য কব্জির ভাঁজ থেকে মধ্যমা আঙুলের ডগা পর্যন্ত হাতের দৈর্ঘ্য (সেমি) লিখুন।"
            ),
            "calibration_note_hi": (
                "सटीक कद जानने के लिए कलाई की रेखा से मध्यमा उंगली की नोक तक हथेली की लंबाई (सेमी) दर्ज करें।"
            ),
        }

    snapped = snap_half_cm(effective_cm)
    female_pred = predict_height_for_gender(effective_cm, "female")
    male_pred = predict_height_for_gender(effective_cm, "male")
    by_gender = {"female": female_pred, "male": male_pred}

    primary_pred = by_gender[norm_gender] if norm_gender else None

    if measurement_source == "manual_calibrated":
        cal_en = (
            "Calibrated using your exact ruler-measured hand length (100% chart fidelity)."
        )
        cal_bn = (
            "আপনার প্রদত্ত সঠিক হাতের মাপ অনুযায়ী ক্যালিব্রেটেড (চার্টের সাথে ১০০% সামঞ্জস্যপূর্ণ)।"
        )
        cal_hi = (
            "आपके द्वारा दिए गए सटीक हाथ के माप के आधार पर कैलिब्रेटेड (100% चार्ट सटीकता)।"
        )
    else:
        cal_en = (
            "Estimated from 3D skeletal landmarks. Because monocular photos normalize camera "
            "scale, adjust the ruler slider below if you know your exact wrist-to-middle-tip "
            "measurement."
        )
        cal_bn = (
            "৩ডি বায়োমেট্রিক ল্যান্ডমার্ক থেকে অনুমিত। এক-লেন্স ক্যামেরায় দূরত্বভেদে সামান্য পার্থক্য হতে পারে—"
            "সর্বোচ্চ নিখুঁত ফলাফলের জন্য স্কেলে মেপে নিচের ক্যালিব্রেটর দিয়ে মিলিয়ে নিতে পারেন।"
        )
        cal_hi = (
            "3D बायोमेट्रिक लैंडमार्क से अनुमानित। कैमरे की दूरी के कारण हल्का अंतर हो सकता है—"
            "100% सटीक परिणाम के लिए स्केल से मापकर नीचे दिए स्लाइडर से समायोजित कर सकते हैं।"
        )

    return {
        "available": True,
        "measurement_source": measurement_source,
        "hand_length_cm": round(effective_cm, 2),
        "snapped_chart_cm": snapped,
        "cv_estimated_hand_length_cm": cv_cm,
        "manual_hand_length_cm": manual_cm,
        "selected_gender": norm_gender,
        "primary_prediction": primary_pred,
        "predictions_by_gender": by_gender,
        "chart_reference": chart_ref,
        "calibration_note_en": cal_en,
        "calibration_note_bn": cal_bn,
        "calibration_note_hi": cal_hi,
    }
