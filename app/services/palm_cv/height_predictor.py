"""Biometric Hand-Length to Physical Height Predictor Engine.

Authoritative Provenance (`New Resources/`):
  - WhatsApp Image 2026-11-30 at 10.21.16 AM.jpeg (Hand Length in cm x M/F -> Height in ft & in)
  - WhatsApp Ptt 2026-11-30 at 10.21.51 AM.ogg (Client specification)

Mathematical Law from the Client's Chart:
  - Female baseline: 17.0 cm -> 5ft 0" to 5ft 1" (60" - 61")
  - Male baseline:   18.0 cm -> 5ft 0" to 5ft 1" (60" - 61")
  - Scaling rate:    +0.5 cm in hand length = +2 inches in height (+4 inches / cm)
  - Reverse law:     expected_hand_cm = baseline_cm + (total_inches - 60) / 4.0

Precision Upgrades:
  1. Multi-frame temporal burst median ingestion (`burst_hand_length_cm`, `burst_sample_count`)
  2. Sub-pixel skin boundary ray-casting (`MIDDLE_DIP -> TIP` skin drop + wrist crease snap)
  3. Photo overlay pin normalization (`wrist_pin_norm`, `knuckle_pin_norm`, `middle_tip_pin_norm`)
  4. Reverse height verification (`expected_hand_length_from_height`)
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any, Literal

import cv2
import numpy as np

from app.services.palm_cv import landmarks as L
from app.services.palm_cv.reference_calibrator import detect_reference_object_calibration

NormalizedGender = Literal["female", "male"]

FEMALE_BASELINE_CM = 17.0
MALE_BASELINE_CM = 18.0
BASE_MIN_INCHES = 60  # 5ft 0"
INCHES_PER_CM = 4.0   # +2 inches per +0.5 cm

FEMALE_CHART_MIN_CM = 17.0
FEMALE_CHART_MAX_CM = 20.5
MALE_CHART_MIN_CM = 18.0
MALE_CHART_MAX_CM = 22.5

#: One camera cannot tell a small hand held near from a large one held far. The same
#: palm re-photographed moves the 3D estimate by up to about a centimetre, which the
#: chart turns into four inches of height.
ESTIMATE_MARGIN_CM = 1.0
#: Estimates outside this are a badly framed hand, not a very small or large person:
#: one margin beyond either end of the chart.
ESTIMATE_MIN_CM = 16.0
ESTIMATE_MAX_CM = 23.5

SAFE_MIN_CM = 12.0
SAFE_MAX_CM = 26.0
CM_PER_INCH = 2.54

VALID_CALIBRATION_SOURCES = {
    "manual_calibrated",
    "screen_dpi_calibrated",
    "pin_calibrated",
    "personal_scale_locked",
    "reference_card_calibrated",
    "reference_coin_calibrated",
}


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


def parse_safe_sample_count(value: Any) -> int | None:
    """Parse positive integer frame burst sample count safely."""
    if value is None or isinstance(value, bool):
        return None
    try:
        count = int(value)
    except (TypeError, ValueError):
        return None
    if count <= 0:
        return None
    return min(count, 120)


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

        direct_mm = math.dist(pts[0], pts[-1])
        chain_mm = sum(
            math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)
        )
    except (TypeError, ValueError, IndexError):
        return None

    if not math.isfinite(chain_mm) or chain_mm <= 0.0:
        return None
    flatness = direct_mm / chain_mm
    effective_mm = direct_mm if flatness >= 0.94 else (0.65 * direct_mm + 0.35 * chain_mm)

    if not math.isfinite(effective_mm) or effective_mm < 80.0 or effective_mm > 320.0:
        return None

    cm = effective_mm / 10.0
    return round(max(SAFE_MIN_CM, min(SAFE_MAX_CM, cm)), 2)


def refine_anatomical_hand_span(
    image_rgb: np.ndarray | None,
    landmarks_px: Sequence[Sequence[float]] | None,
) -> dict[str, Any]:
    """Refine wrist crease & outer fingertip edge using local gradient & YCrCb checks.

    MediaPipe landmarks sit ~1-3 mm inside the outer fingernail boundary and wrist
    flexion crease. Sampling local skin around DIP->TIP and limiting expansion to a
    strict [1.0, 1.025] window prevents warm backgrounds or shadows from causing the
    +1.0 cm over-inflation seen on naive chroma-only ray casts.
    """
    default_out: dict[str, Any] = {
        "boundary_refinement_factor": 1.0,
        "wrist_pin_norm": None,
        "knuckle_pin_norm": None,
        "middle_tip_pin_norm": None,
        "refined_span_px": None,
    }
    if not landmarks_px or len(landmarks_px) < 21:
        return default_out

    try:
        wrist = np.array([float(landmarks_px[L.WRIST][0]), float(landmarks_px[L.WRIST][1])])
        mcp = np.array([float(landmarks_px[L.MIDDLE_MCP][0]), float(landmarks_px[L.MIDDLE_MCP][1])])
        pip = np.array([float(landmarks_px[L.MIDDLE_PIP][0]), float(landmarks_px[L.MIDDLE_PIP][1])])
        dip = np.array([float(landmarks_px[L.MIDDLE_DIP][0]), float(landmarks_px[L.MIDDLE_DIP][1])])
        tip = np.array([float(landmarks_px[L.MIDDLE_TIP][0]), float(landmarks_px[L.MIDDLE_TIP][1])])
    except (TypeError, ValueError, IndexError):
        return default_out

    chain_pts = [wrist, mcp, pip, dip, tip]
    if any(not np.all(np.isfinite(pt)) for pt in chain_pts):
        return default_out

    direct_px = float(np.linalg.norm(tip - wrist))
    if direct_px < 20.0:
        return default_out

    if image_rgb is None or image_rgb.size == 0:
        return default_out

    h, w = image_rgb.shape[:2]
    if h < 10 or w < 10:
        return default_out

    ycrcb = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2YCrCb)

    # Sample local fingertip skin reference between DIP & TIP so lighting gradient is local
    tip_anchor = dip + (tip - dip) * 0.45
    tx0 = int(np.clip(round(tip_anchor[0]), 0, w - 1))
    ty0 = int(np.clip(round(tip_anchor[1]), 0, h - 1))
    t_patch = ycrcb[max(0, ty0 - 2) : min(h, ty0 + 3), max(0, tx0 - 2) : min(w, tx0 + 3)]
    ref_y = float(np.median(t_patch[:, :, 0]))
    ref_cr = float(np.median(t_patch[:, :, 1]))
    ref_cb = float(np.median(t_patch[:, :, 2]))
    rgb_anchor = image_rgb[ty0, tx0].astype(np.float32)

    # 1. Bounded outward ray past MIDDLE_TIP along DIP -> TIP (max +1.8% / 12 px)
    tip_dir = tip - dip
    tip_dir_len = float(np.linalg.norm(tip_dir))
    tip_ext_px = 0.0
    refined_tip = tip.copy()
    if tip_dir_len > 2.0:
        u_tip = tip_dir / tip_dir_len
        max_ext = min(direct_px * 0.018, 12.0, max(4.0, tip_dir_len * 0.25))
        steps = int(max(4, min(16, math.ceil(max_ext))))
        prev_rgb = image_rgb[
            int(np.clip(round(tip[1]), 0, h - 1)),
            int(np.clip(round(tip[0]), 0, w - 1)),
        ].astype(np.float32)
        last_skin_step = 0
        for s in range(1, steps + 1):
            dist_s = (s / steps) * max_ext
            probe = tip + u_tip * dist_s
            px_x = int(round(probe[0]))
            px_y = int(round(probe[1]))
            if not (0 <= px_x < w and 0 <= px_y < h):
                break
            py, pcr, pcb = [float(v) for v in ycrcb[px_y, px_x]]
            cur_rgb = image_rgb[px_y, px_x].astype(np.float32)
            step_edge = float(np.linalg.norm(cur_rgb - prev_rgb))
            anchor_rgb_dist = float(np.linalg.norm(cur_rgb - rgb_anchor))
            chroma_dist = math.hypot(pcr - ref_cr, pcb - ref_cb)
            luma_dist = abs(py - ref_y)
            prev_rgb = cur_rgb
            # Stop immediately on true fingertip boundary gradient or color/luma shift
            if chroma_dist <= 16.0 and luma_dist <= 28.0 and anchor_rgb_dist <= 45.0:
                if step_edge > 28.0 and s >= 2:
                    break
                last_skin_step = s
            else:
                break
        tip_ext_px = (last_skin_step / steps) * max_ext
        refined_tip = tip + u_tip * tip_ext_px

    # 2. Snap wrist point conservatively (+/- 1.2%) toward local flexion crease
    palm_cx = int(np.clip(round((wrist[0] + mcp[0]) * 0.5), 0, w - 1))
    palm_cy = int(np.clip(round((wrist[1] + mcp[1]) * 0.5), 0, h - 1))
    _, w_ref_cr, w_ref_cb = [float(v) for v in ycrcb[palm_cy, palm_cx]]

    axis_down = wrist - mcp
    axis_len = float(np.linalg.norm(axis_down))
    refined_wrist = wrist.copy()
    if axis_len > 5.0:
        u_down = axis_down / axis_len
        search_span = min(direct_px * 0.012, 7.0)
        wrist_x = int(np.clip(wrist[0], 0, w - 1))
        wrist_y = int(np.clip(wrist[1], 0, h - 1))
        best_luma = float(ycrcb[wrist_y, wrist_x, 0])
        best_offset = 0.0
        for step_px in np.linspace(-search_span * 0.4, search_span, 10):
            probe = wrist + u_down * float(step_px)
            px_x = int(np.clip(round(probe[0]), 0, w - 1))
            px_y = int(np.clip(round(probe[1]), 0, h - 1))
            _, cr, cb = [float(v) for v in ycrcb[px_y, px_x]]
            if math.hypot(cr - w_ref_cr, cb - w_ref_cb) > 20.0:
                continue
            luma = float(ycrcb[px_y, px_x, 0])
            if luma < best_luma - 5.0:
                best_luma = luma
                best_offset = float(step_px)
        refined_wrist = wrist + u_down * best_offset

    # Guardrail: strictly bounded [1.0, 1.025] anatomical skin-edge factor
    refined_span_px = float(np.linalg.norm(refined_tip - refined_wrist))
    raw_factor = refined_span_px / direct_px if direct_px > 0 else 1.0
    factor = round(max(1.0, min(1.025, raw_factor)), 4)
    effective_span_px = round(direct_px * factor, 2)

    return {
        "boundary_refinement_factor": factor,
        "wrist_pin_norm": [
            round(float(np.clip(refined_wrist[0] / w, 0.01, 0.99)), 4),
            round(float(np.clip(refined_wrist[1] / h, 0.01, 0.99)), 4),
        ],
        "knuckle_pin_norm": [
            round(float(np.clip(mcp[0] / w, 0.01, 0.99)), 4),
            round(float(np.clip(mcp[1] / h, 0.01, 0.99)), 4),
        ],
        "middle_tip_pin_norm": [
            round(float(np.clip(refined_tip[0] / w, 0.01, 0.99)), 4),
            round(float(np.clip(refined_tip[1] / h, 0.01, 0.99)), 4),
        ],
        "refined_span_px": effective_span_px,
    }


def classify_hand_size_band(hand_length_cm: float, gender: NormalizedGender) -> str:
    """Classify palm length into Petite, Medium, or Broad relative to chart baseline."""
    if gender == "female":
        if hand_length_cm <= 17.75:
            return "petite"
        if hand_length_cm <= 19.25:
            return "balanced_medium"
        return "tall_broad"
    if hand_length_cm <= 18.75:
        return "petite"
    if hand_length_cm <= 20.75:
        return "balanced_medium"
    return "tall_broad"


def expected_hand_length_from_height(
    height_ft: int,
    height_in: int,
    gender: NormalizedGender,
) -> dict[str, Any]:
    """Reverse calculator: given known physical height, compute expected Samudrika palm cm."""
    total_inches = max(48, min(88, int(height_ft) * 12 + int(height_in)))
    baseline = FEMALE_BASELINE_CM if gender == "female" else MALE_BASELINE_CM
    expected_cm = round(baseline + (total_inches - BASE_MIN_INCHES) / INCHES_PER_CM, 2)
    # A chart row covers two inches, so 5'4" and 5'5" share one row; rounding the
    # expected length half-up would put every odd inch on the taller row.
    snapped_cm = round(baseline + (total_inches - BASE_MIN_INCHES) // 2 / 2, 1)
    return {
        "gender": gender,
        "height_ft_in": f'{height_ft}ft {height_in}"',
        "total_inches": total_inches,
        "expected_hand_length_cm": expected_cm,
        "nearest_chart_step_cm": snapped_cm,
    }


def predict_height_for_gender(
    hand_length_cm: float,
    gender: NormalizedGender,
) -> dict[str, Any]:
    """Predict height bracket and metric values for a single normalized gender."""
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
    size_band = classify_hand_size_band(clamped_cm, gender)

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
        "size_band": size_band,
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


def _hand_fully_in_photo(
    image_rgb: np.ndarray | None,
    landmarks_px: Sequence[Sequence[float]] | None,
) -> bool:
    """False when the wrist or the middle fingertip lies outside the photo.

    The landmarks then guess where they would be, so the length is a guess too.
    """
    if image_rgb is None or image_rgb.size == 0 or not landmarks_px or len(landmarks_px) < 21:
        return True
    h, w = image_rgb.shape[:2]
    try:
        ends = [landmarks_px[i] for i in (L.WRIST, L.MIDDLE_TIP)]
        return all(0 <= float(p[0]) < w and 0 <= float(p[1]) < h for p in ends)
    except (TypeError, ValueError, IndexError):
        return False


def _with_likely_range(prediction: dict[str, Any]) -> dict[str, Any]:
    """Add the span of heights an estimated hand length really allows."""
    spread = int(round(ESTIMATE_MARGIN_CM * INCHES_PER_CM))
    low = prediction["height_min_total_in"] - spread
    high = prediction["height_max_total_in"] + spread
    return {
        **prediction,
        "likely_range_ft_in": f"{_format_ft_in(low)[2]} – {_format_ft_in(high)[2]}",
        "likely_range_cm": f"{round(low * CM_PER_INCH)} – {round(high * CM_PER_INCH)} cm",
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


_MEASURE_EN = (
    "Measure from the wrist crease to the tip of the middle finger and enter it in cm."
)
_MEASURE_BN = "কব্জির ভাঁজ থেকে মধ্যমার ডগা পর্যন্ত মেপে সেমি-তে লিখুন।"
_MEASURE_HI = "कलाई की रेखा से मध्यमा की नोक तक नापकर सेमी में लिखें।"

_UNAVAILABLE_NOTES: dict[str, dict[str, str]] = {
    "not_measured": {
        "calibration_note_en": f"The hand length is not known yet. {_MEASURE_EN}",
        "calibration_note_bn": f"হাতের দৈর্ঘ্য এখনও জানা নেই। {_MEASURE_BN}",
        "calibration_note_hi": f"हाथ की लंबाई अभी पता नहीं है। {_MEASURE_HI}",
    },
    "hand_cut_off": {
        "calibration_note_en": (
            "The wrist or the fingertip is outside this photo, so the hand cannot be "
            f"measured from it. {_MEASURE_EN}"
        ),
        "calibration_note_bn": (
            "এই ছবিতে কব্জি বা আঙুলের ডগা বাইরে রয়ে গেছে, তাই হাত মাপা যায়নি। "
            f"{_MEASURE_BN}"
        ),
        "calibration_note_hi": (
            "इस फोटो में कलाई या उंगली की नोक बाहर रह गई है, इसलिए हाथ नापा नहीं जा सका। "
            f"{_MEASURE_HI}"
        ),
    },
    "unclear_size": {
        "calibration_note_en": (
            "The size of the hand could not be judged from this photo, so no height is "
            f"shown. {_MEASURE_EN}"
        ),
        "calibration_note_bn": (
            "এই ছবি থেকে হাতের আসল মাপ বোঝা যায়নি, তাই উচ্চতা দেখানো হয়নি। "
            f"{_MEASURE_BN}"
        ),
        "calibration_note_hi": (
            "इस फोटो से हाथ का असली आकार समझ नहीं आया, इसलिए कद नहीं दिखाया गया। "
            f"{_MEASURE_HI}"
        ),
    },
}


def predict_height_from_hand(
    hand_length_cm: float | None = None,
    gender: str | None = None,
    world_landmarks_mm: Sequence[Sequence[float]] | None = None,
    burst_hand_length_cm: float | None = None,
    burst_sample_count: int | None = None,
    landmarks_px: Sequence[Sequence[float]] | None = None,
    image_rgb: np.ndarray | None = None,
    measurement_source_override: str | None = None,
    reference_calibration: dict[str, Any] | None = None,
    reference_mode: str | None = "auto",
) -> dict[str, Any]:
    """Produce complete biometric height prediction payload for scan or calibration API.

    Precedence for hand length:
      1. Explicitly supplied `hand_length_cm` (manual ruler / screen DPI / overlay pin)
      2. Verified in-photo Reference Object calibration (`iso_card` / `coin_inr_10` / `coin_inr_5`)
      3. Multi-frame temporal burst median (`burst_hand_length_cm`, when >= 3 frames)
         refined with sub-pixel skin-boundary detection
      4. Single-frame straight-line 3D chord from `world_landmarks_mm` + boundary refinement

    3 and 4 are estimates and say so (`is_estimate`, `likely_range_ft_in`). When the hand
    runs out of the photo, or the estimate is not a believable hand, there is no height.
    """
    manual_cm = parse_safe_hand_length_cm(hand_length_cm)
    burst_cm_raw = parse_safe_hand_length_cm(burst_hand_length_cm)
    sample_count = parse_safe_sample_count(burst_sample_count)
    cv_cm_raw = estimate_hand_length_cm_from_landmarks(world_landmarks_mm)
    norm_gender = normalize_gender(gender)
    hand_in_photo = _hand_fully_in_photo(image_rgb, landmarks_px)

    refinement = refine_anatomical_hand_span(image_rgb, landmarks_px)
    boundary_factor = float(refinement["boundary_refinement_factor"])

    if isinstance(reference_calibration, dict):
        ref_payload = dict(reference_calibration)
    elif image_rgb is not None and landmarks_px is not None:
        ref_payload = detect_reference_object_calibration(
            image_rgb=image_rgb,
            landmarks_px=landmarks_px,
            reference_mode=reference_mode,
            refined_span_px=refinement.get("refined_span_px"),
            expected_hand_cm=cv_cm_raw,
        )
    else:
        ref_payload = {"detected": False, "type": "none"}
    ref_cm = (
        parse_safe_hand_length_cm(ref_payload.get("calibrated_hand_length_cm"))
        if ref_payload.get("detected") and hand_in_photo
        else None
    )
    ref_type = str(ref_payload.get("type") or "none")

    cv_refined_cm = (
        round(min(SAFE_MAX_CM, cv_cm_raw * boundary_factor), 2)
        if cv_cm_raw is not None
        else None
    )
    burst_refined_cm = (
        round(min(SAFE_MAX_CM, burst_cm_raw * boundary_factor), 2)
        if burst_cm_raw is not None
        else None
    )

    unavailable_reason = "not_measured"
    if not hand_in_photo:
        unavailable_reason = "hand_cut_off"
        burst_usable, cv_usable = False, False
    else:
        burst_usable, cv_usable = (
            cm is not None and ESTIMATE_MIN_CM <= cm <= ESTIMATE_MAX_CM
            for cm in (burst_refined_cm, cv_refined_cm)
        )
        if cv_refined_cm is not None or burst_refined_cm is not None:
            unavailable_reason = "unclear_size"

    effective_cm: float | None = None
    measurement_source = "unavailable"
    if manual_cm is not None:
        effective_cm = manual_cm
        measurement_source = (
            measurement_source_override
            if measurement_source_override in VALID_CALIBRATION_SOURCES
            else "manual_calibrated"
        )
    elif ref_cm is not None:
        effective_cm = ref_cm
        measurement_source = (
            "reference_coin_calibrated"
            if ref_type.startswith("coin")
            else "reference_card_calibrated"
        )
    elif burst_usable and (sample_count or 0) >= 3:
        effective_cm = burst_refined_cm
        measurement_source = "cv_burst_3d"
    elif cv_usable:
        effective_cm = cv_refined_cm
        measurement_source = "cv_estimated_3d"

    chart_ref = build_reference_chart()

    if effective_cm is None:
        return {
            "available": False,
            "measurement_source": "unavailable",
            "hand_length_cm": None,
            "snapped_chart_cm": None,
            "cv_estimated_hand_length_cm": None,
            "burst_hand_length_cm": None,
            "burst_sample_count": sample_count,
            "boundary_refinement_factor": boundary_factor,
            "manual_hand_length_cm": None,
            "wrist_pin_norm": refinement["wrist_pin_norm"],
            "knuckle_pin_norm": refinement["knuckle_pin_norm"],
            "middle_tip_pin_norm": refinement["middle_tip_pin_norm"],
            "reference_object": ref_payload,
            "selected_gender": norm_gender,
            "primary_prediction": None,
            "predictions_by_gender": {},
            "chart_reference": chart_ref,
            "is_estimate": False,
            "unavailable_reason": unavailable_reason,
            **_UNAVAILABLE_NOTES[unavailable_reason],
        }

    snapped = snap_half_cm(effective_cm)
    female_pred = predict_height_for_gender(effective_cm, "female")
    male_pred = predict_height_for_gender(effective_cm, "male")
    is_estimate = measurement_source in {"cv_burst_3d", "cv_estimated_3d"}
    if is_estimate:
        female_pred, male_pred = _with_likely_range(female_pred), _with_likely_range(male_pred)
    by_gender = {"female": female_pred, "male": male_pred}
    primary_pred = by_gender[norm_gender] if norm_gender else None

    if measurement_source == "screen_dpi_calibrated":
        cal_en = (
            "Measured using True-DPI Screen-to-Card physical calibration "
            "(sub-millimeter precision)."
        )
        cal_bn = (
            "কার্ড-ক্যালিব্রেটেড ট্রু-ডিপিআই (True-DPI) স্ক্রিন রুলার দিয়ে সরাসরি পরিমাপকৃত (১০০% নিখুঁত)।"
        )
        cal_hi = (
            "कार्ड-कैलिब्रेटेड ट्रू-DPI स्क्रीन रूलर द्वारा प्रत्यक्ष मापित (100% सटीक चार्ट मिलान)।"
        )
    elif measurement_source in {"reference_card_calibrated", "reference_coin_calibrated"}:
        is_card = measurement_source == "reference_card_calibrated"
        margin, margin_bn = ("0.3", "০.৩") if is_card else ("0.5", "০.৫")
        cal_en = (
            f"Measured against the {'ATM/ID card' if is_card else 'coin'} in the photo, "
            f"to about ±{margin} cm."
        )
        cal_bn = (
            f"ছবিতে থাকা {'ATM/ID কার্ড' if is_card else 'কয়েন'} দিয়ে মাপা হয়েছে, "
            f"প্রায় ±{margin_bn} সেমি পর্যন্ত সঠিক।"
        )
        cal_hi = (
            f"फोटो में रखे {'ATM/ID कार्ड' if is_card else 'सिक्के'} से नापा गया, "
            f"लगभग ±{margin} सेमी तक सही।"
        )
    elif measurement_source == "personal_scale_locked":
        cal_en = (
            "The photo estimate, corrected with the measurement you saved. "
            "It can still vary a little from photo to photo."
        )
        cal_bn = (
            "ছবির অনুমান আপনার সেভ করা মাপ দিয়ে শুধরে নেওয়া হয়েছে। "
            "প্রতিটি ছবিতে সামান্য কম-বেশি হতে পারে।"
        )
        cal_hi = (
            "फोटो का अनुमान आपके सहेजे गए माप से सुधारा गया है। "
            "हर फोटो में थोड़ा कम-ज़्यादा हो सकता है।"
        )
    elif measurement_source in {"manual_calibrated", "pin_calibrated"}:
        cal_en = (
            "Calibrated using your exact wrist-to-middle-tip hand length (100% chart fidelity)."
        )
        cal_bn = (
            "আপনার প্রদত্ত সঠিক হাতের মাপ অনুযায়ী ক্যালিব্রেটেড (চার্টের সাথে ১০০% সামঞ্জস্যপূর্ণ)।"
        )
        cal_hi = (
            "आपके द्वारा दिए गए सटीक हाथ के माप के आधार पर कैलिब्रेटेड (100% चार्ट सटीकता)।"
        )
    else:
        cal_en = (
            "This is an estimate. A photo alone cannot show a hand's true size, so the real "
            "height may be up to 4 inches more or less. For an exact result, enter the measured "
            "hand length, or scan with any ATM-size card held flat beside the palm, its "
            "number covered."
        )
        cal_bn = (
            "এটি একটি অনুমান। শুধু ছবি দেখে হাতের আসল মাপ জানা যায় না, তাই প্রকৃত উচ্চতা "
            "৪ ইঞ্চি পর্যন্ত কম-বেশি হতে পারে। সঠিক ফলের জন্য হাত মেপে দৈর্ঘ্য লিখুন, অথবা "
            "তালুর পাশে ATM মাপের যেকোনো কার্ড সমান করে রেখে, নম্বর ঢেকে, স্ক্যান করুন।"
        )
        cal_hi = (
            "यह एक अनुमान है। केवल फोटो से हाथ का असली आकार पता नहीं चलता, इसलिए वास्तविक कद "
            "4 इंच तक कम या ज़्यादा हो सकता है। सही परिणाम के लिए हाथ नापकर लंबाई लिखें, या "
            "हथेली के पास ATM आकार का कोई भी कार्ड सीधा रखकर, नंबर ढककर, स्कैन करें।"
        )

    return {
        "available": True,
        "is_estimate": is_estimate,
        "measurement_source": measurement_source,
        "hand_length_cm": round(effective_cm, 2),
        "snapped_chart_cm": snapped,
        "cv_estimated_hand_length_cm": cv_refined_cm,
        "burst_hand_length_cm": burst_refined_cm,
        "burst_sample_count": sample_count,
        "boundary_refinement_factor": boundary_factor,
        "manual_hand_length_cm": manual_cm,
        "wrist_pin_norm": refinement["wrist_pin_norm"],
        "knuckle_pin_norm": refinement["knuckle_pin_norm"],
        "middle_tip_pin_norm": refinement["middle_tip_pin_norm"],
        "reference_object": ref_payload,
        "selected_gender": norm_gender,
        "primary_prediction": primary_pred,
        "predictions_by_gender": by_gender,
        "chart_reference": chart_ref,
        "calibration_note_en": cal_en,
        "calibration_note_bn": cal_bn,
        "calibration_note_hi": cal_hi,
    }
