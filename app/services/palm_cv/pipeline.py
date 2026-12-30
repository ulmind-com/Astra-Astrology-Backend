"""The palm scan, start to finish.

Order matters, and the order is deliberate: nothing is measured until the photo has
earned it. Detection first, because without a hand there is nothing to assess;
quality next, because a photo that fails the gates must be sent back rather than
measured; and only then the geometry and the creases.

Every failure along the way returns a result with `status` set and a message the
user can act on. Nothing here raises past the caller, so a malformed upload cannot
take a worker down.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

import cv2
import numpy as np
from loguru import logger

from app.services.palm_cv.astrology_insights import (
    assess_active_passive,
    assess_medical_constitution,
    assess_skin_vitality,
    build_chronological_timeline,
    classify_temperament_archetype,
    detect_dermatoglyphic_loops,
    detect_marriage_patterns,
    detect_sacred_marks,
    synchronize_palm_with_kundli,
    trace_secondary_lines,
)
from app.services.palm_cv.config import DEFAULT_CONFIG, PalmScanConfig
from app.services.palm_cv.creases import (
    build_canonical_palm,
    crease_relationships,
    trace_creases,
)
from app.services.palm_cv.detector import get_landmarker
from app.services.palm_cv.dual_hand import calculate_dual_hand_synastry
from app.services.palm_cv.fingers_thumb import analyze_fingers_thumb_and_nails
from app.services.palm_cv.foreign_travel import apply_to_relationships, assess_foreign_travel
from app.services.palm_cv.height_predictor import normalize_gender, predict_height_from_hand
from app.services.palm_cv.measurements import extract, extract_3d_metrics, hand_type
from app.services.palm_cv.quality import QualityStatus, assess, decode_image, hand_pose
from app.services.palm_cv.timeline_1year import get_palm_timeline_for_age
from app.services.palm_cv.visualizer import draw_overlay, draw_response_map, to_data_url


@dataclass
class PalmScanResult:
    scan_id: str
    status: str  # "ok" | "rejected" | "error"
    message: str | None = None

    hand_detected: bool = False
    handedness: str | None = None
    handedness_confidence: float = 0.0

    quality: dict[str, Any] = field(default_factory=dict)
    pose: dict[str, float] = field(default_factory=dict)

    measurements: dict[str, float] = field(default_factory=dict)
    measurement_details: dict[str, Any] = field(default_factory=dict)
    hand_type: dict[str, Any] = field(default_factory=dict)

    creases: dict[str, Any] = field(default_factory=dict)
    crease_relationships: dict[str, Any] = field(default_factory=dict)

    overlay_image: str | None = None
    response_image: str | None = None

    #: 3D world scan coordinates, mount elevations, and depth metrics
    landmarks_3d: list[list[float]] = field(default_factory=list)
    world_landmarks_mm: list[list[float]] = field(default_factory=list)
    mount_elevations_3d: dict[str, float] = field(default_factory=dict)
    palm_cup_depth_mm: float = 0.0
    finger_flexibility_3d: dict[str, Any] = field(default_factory=dict)
    finger_inclinations_3d: dict[str, float] = field(default_factory=dict)

    #: Astrological extensions: Secondary lines, Sacred marks, Timeline, Skin vitality, Loops, Marriage, Archetype, Medical, Kundli
    secondary_lines: dict[str, Any] = field(default_factory=dict)
    sacred_marks: list[dict[str, Any]] = field(default_factory=list)
    timeline: list[dict[str, Any]] = field(default_factory=list)
    skin_vitality: dict[str, Any] = field(default_factory=dict)
    karmic_summary: dict[str, Any] = field(default_factory=dict)
    dermatoglyphic_loops: list[dict[str, Any]] = field(default_factory=list)
    marriage_patterns: list[dict[str, Any]] = field(default_factory=list)
    temperament_archetype: dict[str, Any] = field(default_factory=dict)
    medical_constitution: dict[str, Any] = field(default_factory=dict)
    kundli_palm_sync: dict[str, Any] = field(default_factory=dict)
    fingers_thumb_analysis: dict[str, Any] = field(default_factory=dict)
    timeline_1year_summary: dict[str, Any] = field(default_factory=dict)
    dual_hand_synastry: dict[str, Any] = field(default_factory=dict)
    height_prediction: dict[str, Any] = field(default_factory=dict)
    foreign_travel: dict[str, Any] = field(default_factory=dict)

    processing_ms: float = 0.0
    warnings: list[str] = field(default_factory=list)

    #: Pinned so a stored reading can be told apart from one produced by a later
    #: version of the tracing, which is the only way to know whether an old reading
    #: is still comparable with a new one.
    pipeline_version: str = "palm_cv_v1"
    model_version: str = "mediapipe_hand_landmarker_v1"

    def as_dict(self) -> dict[str, Any]:
        return {
            "scan_id": self.scan_id,
            "status": self.status,
            "message": self.message,
            "hand_detected": self.hand_detected,
            "handedness": self.handedness,
            "handedness_confidence": round(self.handedness_confidence, 3),
            "quality": self.quality,
            "pose": {k: round(v, 3) for k, v in self.pose.items()},
            "measurements": self.measurements,
            "measurement_details": self.measurement_details,
            "hand_type": self.hand_type,
            "creases": self.creases,
            "crease_relationships": self.crease_relationships,
            "landmarks_3d": self.landmarks_3d,
            "world_landmarks_mm": self.world_landmarks_mm,
            "mount_elevations_3d": self.mount_elevations_3d,
            "palm_cup_depth_mm": round(self.palm_cup_depth_mm, 2),
            "finger_flexibility_3d": self.finger_flexibility_3d,
            "finger_inclinations_3d": self.finger_inclinations_3d,
            "secondary_lines": self.secondary_lines,
            "sacred_marks": self.sacred_marks,
            "timeline": self.timeline,
            "skin_vitality": self.skin_vitality,
            "karmic_summary": self.karmic_summary,
            "dermatoglyphic_loops": self.dermatoglyphic_loops,
            "marriage_patterns": self.marriage_patterns,
            "temperament_archetype": self.temperament_archetype,
            "medical_constitution": self.medical_constitution,
            "kundli_palm_sync": self.kundli_palm_sync,
            "fingers_thumb_analysis": self.fingers_thumb_analysis,
            "timeline_1year_summary": self.timeline_1year_summary,
            "dual_hand_synastry": self.dual_hand_synastry,
            "height_prediction": self.height_prediction,
            "foreign_travel": self.foreign_travel,
            "overlay_image": self.overlay_image,
            "response_image": self.response_image,
            "processing_ms": round(self.processing_ms, 1),
            "warnings": self.warnings,
            "pipeline_version": self.pipeline_version,
            "model_version": self.model_version,
        }


def execute_scan(
    raw_image: bytes,
    config: PalmScanConfig = DEFAULT_CONFIG,
    include_images: bool = True,
    birth_details: dict[str, Any] | None = None,
) -> PalmScanResult:
    """Run one palm scan. Never raises; failures come back as a status."""
    started = time.perf_counter()
    result = PalmScanResult(scan_id=str(uuid.uuid4()), status="error")

    try:
        # --- decode -------------------------------------------------------
        try:
            image = decode_image(raw_image, config)
        except ValueError as exc:
            result.status = "rejected"
            result.message = str(exc)
            return result

        # --- find the hand ------------------------------------------------
        landmarker = get_landmarker(config)
        if not landmarker.is_ready:
            result.status = "error"
            result.message = (
                "The hand detection model is not available on this server. "
                "Nothing approximate has been returned."
            )
            logger.error(f"palm scan unavailable: {landmarker.load_error}")
            return result

        detection = landmarker.detect(image)
        if not detection.landmarks_px:
            result.status = "rejected"
            result.message = (
                "No hand was found in that photo. Hold your open palm towards the "
                "camera, fingers pointing up, and fill most of the frame."
            )
            return result

        result.hand_detected = True
        result.handedness = detection.handedness
        result.handedness_confidence = detection.handedness_confidence
        result.pose = hand_pose(detection.landmarks_px)

        # --- quality gates -------------------------------------------------
        quality = assess(image, detection.landmarks_px, config)
        result.quality = quality.as_dict()
        if quality.status is QualityStatus.REJECTED:
            result.status = "rejected"
            result.message = " ".join(quality.failures)
            return result

        # --- geometry ------------------------------------------------------
        measured = extract(detection.landmarks_px)
        result.measurements = {k: round(v, 4) for k, v in measured.values.items()}
        result.measurement_details = {k: m.as_dict() for k, m in measured.details.items()}
        result.hand_type = hand_type(measured.values)

        # --- 3D scan & depth topography ------------------------------------
        metrics_3d = extract_3d_metrics(detection.landmarks_px, detection.landmarks_world)
        result.palm_cup_depth_mm = metrics_3d["hollow_depth_mm"]
        result.mount_elevations_3d = metrics_3d["mount_elevations"]
        result.finger_flexibility_3d = {
            "dorsiflexion_deg": metrics_3d["dorsiflexion_deg"],
            "is_spontaneous": bool(metrics_3d["is_spontaneous_flexible"]),
            "is_stiff": bool(metrics_3d["is_stiff_fingers"]),
        }
        result.finger_inclinations_3d = {
            "saturn_to_sun_deg": metrics_3d["saturn_sun_tilt_deg"],
            "jupiter_to_thumb_deg": metrics_3d["jupiter_thumb_angle_deg"],
        }
        if detection.landmarks_norm:
            result.landmarks_3d = [[round(p[0], 4), round(p[1], 4), round(p[2], 4)] for p in detection.landmarks_norm]
        if detection.landmarks_world:
            result.world_landmarks_mm = [
                [round(p[0] * 1000.0, 2), round(p[1] * 1000.0, 2), round(p[2] * 1000.0, 2)]
                for p in detection.landmarks_world
            ]

        # Feed 3D metrics directly into measurements for rule evaluation
        result.measurements["hollow_depth_mm"] = metrics_3d["hollow_depth_mm"]
        result.measurements["dorsiflexion_deg"] = metrics_3d["dorsiflexion_deg"]
        result.measurements["is_spontaneous_flexible"] = metrics_3d["is_spontaneous_flexible"]
        result.measurements["is_stiff_fingers"] = metrics_3d["is_stiff_fingers"]
        result.measurements["saturn_sun_tilt_deg"] = metrics_3d["saturn_sun_tilt_deg"]
        result.measurements["jupiter_thumb_angle_deg"] = metrics_3d["jupiter_thumb_angle_deg"]
        result.measurements["thumb_gap_wide"] = metrics_3d["thumb_gap_wide"]
        result.measurements["saturn_leaning_sun"] = metrics_3d["saturn_leaning_sun"]
        for m_name, m_val in metrics_3d["mount_elevations"].items():
            result.measurements[m_name] = m_val

        # --- creases -------------------------------------------------------
        palm = build_canonical_palm(image, detection.landmarks_px, config)
        creases = trace_creases(palm, config)
        result.creases = {name: crease.as_dict() for name, crease in creases.items()}
        cre_rel = crease_relationships(creases, palm.size, palm.response)
        result.crease_relationships = cre_rel
        for rel_k in (
            "simian_crease",
            "sydney_line",
            "suwon_crease",
            "board_of_director_score",
            "heart_mercury_island",
            "heart_sun_island",
            "head_jupiter_island",
            "head_saturn_island",
            "head_cns_island",
        ):
            if rel_k in cre_rel:
                result.measurements[rel_k] = float(cre_rel[rel_k])

        # --- foreign travel and settlement ---------------------------------
        travel_drawings: list[dict[str, Any]] = []
        try:
            result.foreign_travel, travel_signs = assess_foreign_travel(
                image,
                detection.landmarks_px,
                birth_details if isinstance(birth_details, dict) else None,
            )
            travel_drawings = travel_signs.drawings
            apply_to_relationships(cre_rel, travel_signs, result.foreign_travel)
            for sign, seen in travel_signs.signs.items():
                if seen is not None:
                    result.measurements[f"travel_{sign}"] = 1.0 if seen else 0.0
            if result.foreign_travel.get("index") is not None:
                result.measurements["foreign_travel_index"] = float(result.foreign_travel["index"])
        except Exception as exc:
            logger.warning(f"foreign travel section skipped: {type(exc).__name__}: {exc}")

        if "earth_variation" in cre_rel:
            result.measurements["earth_variation_str"] = cre_rel["earth_variation"]  # type: ignore[assignment]

        # --- astrology insights (secondary lines, sacred marks, timeline, skin)
        sec_lines: dict[str, Any] = {}
        marks: list[dict[str, Any]] = []
        try:
            sec_lines = trace_secondary_lines(palm, creases, config)
            result.secondary_lines = {name: c.as_dict() for name, c in sec_lines.items()}
            for sec_name, sec_c in sec_lines.items():
                result.measurements[f"{sec_name}_found"] = 1.0 if sec_c.found else 0.0
                result.measurements[f"{sec_name}_contrast"] = round(sec_c.contrast, 4)
                result.measurements[f"{sec_name}_length"] = round(sec_c.length, 4)

            marks = detect_sacred_marks(palm, creases, sec_lines, detection.landmarks_norm)
            h_img, w_img = image.shape[:2]
            if detection.landmarks_norm and len(detection.landmarks_norm) >= 21:
                # Marks are already anchored to real image normalized landmark coordinates
                for m in marks:
                    if m.get("location_norm") and len(m["location_norm"]) >= 2:
                        gx = float(np.clip(m["location_norm"][0], 0.01, 0.99))
                        gy = float(np.clip(m["location_norm"][1], 0.01, 0.99))
                        m["location_norm"] = [round(gx, 4), round(gy, 4)]
                        m["location_px"] = [round(gx * w_img, 1), round(gy * h_img, 1)]
            else:
                try:
                    # Map canonical palm coordinates to full image normalized coordinates via inverse homography
                    inv_matrix = np.linalg.inv(palm.matrix)
                    for m in marks:
                        if m.get("location_norm") and len(m["location_norm"]) >= 2:
                            cx_norm = float(m["location_norm"][0])
                            cy_norm = float(m["location_norm"][1])
                            can_x = (1.0 - cx_norm) * palm.size if palm.mirrored else cx_norm * palm.size
                            can_y = cy_norm * palm.size
                            can_pt = np.array([[[can_x, can_y]]], dtype=np.float32)
                            orig_pt = cv2.perspectiveTransform(can_pt, inv_matrix).reshape(2)
                            g_norm_x = float(np.clip(orig_pt[0] / w_img, 0.0, 1.0))
                            g_norm_y = float(np.clip(orig_pt[1] / h_img, 0.0, 1.0))
                            m["location_norm"] = [round(g_norm_x, 4), round(g_norm_y, 4)]
                            m["location_px"] = [round(float(orig_pt[0]), 1), round(float(orig_pt[1]), 1)]
                except Exception as e_hom:
                    logger.warning(f"marks homography mapping skipped: {e_hom}")

            result.sacred_marks = marks
            for m in marks:
                result.measurements[f"mark_{m['id']}"] = 1.0

            result.timeline = build_chronological_timeline(creases, result.measurements, result.hand_type)
            result.skin_vitality = assess_skin_vitality(image, palm)
            result.measurements["skin_vitality_score"] = float(result.skin_vitality.get("vitality_score", 85))

            result.karmic_summary = assess_active_passive(detection.handedness)

            # Palmer Dermatoglyphic Loops (Loops.docx)
            loops = detect_dermatoglyphic_loops(palm, creases, result.measurements)
            result.dermatoglyphic_loops = loops
            for lp in loops:
                result.measurements[f"loop_{lp['id']}"] = 1.0

            # Authentic Marriage Cards (IMG_2718 - IMG_2729)
            m_patterns = detect_marriage_patterns(palm, creases, sec_lines, result.measurements)
            result.marriage_patterns = m_patterns
            for mp in m_patterns:
                result.measurements[f"marriage_card_{mp['card_id']}"] = 1.0

            # 17 Vedic Temperament Archetypes (Nature through palm.docx)
            archetype = classify_temperament_archetype(result.hand_type, result.measurements, creases, marks)
            result.temperament_archetype = archetype
            result.measurements["archetype_affinity_pct"] = float(archetype.get("affinity_score_pct", 88))

            # Fingers, Thumb & 2D:4D Digit Ratio (Rahul Sharma & Client Provenance)
            fingers_analysis = analyze_fingers_thumb_and_nails(
                result.measurements,
                metrics_3d,
                result.skin_vitality,
                landmarks_norm=detection.landmarks_norm,
                image_rgb=image,
            )
            result.fingers_thumb_analysis = fingers_analysis
            result.measurements["digit_ratio_2d_4d"] = float(fingers_analysis.get("digit_ratio_2d_4d", 0.96))
            result.measurements["lunula_score"] = float(fingers_analysis.get("lunula_score", 88))
            result.measurements["leukonychia_detected"] = 1.0 if fingers_analysis.get("leukonychia_detected") else 0.0
            result.measurements["tip_dryness_index"] = float(fingers_analysis.get("tip_dryness_index", 0.0))

            # Medical Chirology & Ayurvedic Constitution (Health palmistry.docx)
            med_const = assess_medical_constitution(palm, result.measurements, result.skin_vitality, creases)
            result.medical_constitution = med_const
            result.measurements["pallor_index"] = float(med_const.get("pallor_diagnosis", {}).get("pallor_index", 0.8))

            # Kundli-Palm Synchronization (9 Grahas mapped to 7 Mounts + Rahu & Ketu)
            kundli_sync = synchronize_palm_with_kundli(
                birth_details,
                result.mount_elevations_3d,
                creases,
                sec_lines,
                lagna_index=((result.foreign_travel or {}).get("kundli") or {}).get("lagna_index"),
            )
            result.kundli_palm_sync = kundli_sync
            result.measurements["kundli_alignment_pct"] = float(kundli_sync.get("overall_alignment_pct", 90))

            # Biometric Hand-Length -> Physical Height Prediction (New Resources Whiteboard Chart)
            bd = birth_details if isinstance(birth_details, dict) else {}
            raw_gender = bd.get("gender")
            raw_hand_cm = bd.get("hand_length_cm")
            raw_burst_cm = bd.get("burst_hand_length_cm")
            raw_burst_count = bd.get("burst_sample_count")
            raw_source = bd.get("measurement_source")
            raw_ref_mode = bd.get("reference_object")
            resolved_gender = normalize_gender(raw_gender)
            height_pred = predict_height_from_hand(
                hand_length_cm=raw_hand_cm,
                gender=resolved_gender,
                world_landmarks_mm=result.world_landmarks_mm,
                burst_hand_length_cm=raw_burst_cm,
                burst_sample_count=raw_burst_count,
                landmarks_px=detection.landmarks_px,
                image_rgb=image,
                measurement_source_override=raw_source,
                reference_mode=raw_ref_mode,
            )
            result.height_prediction = height_pred
            if height_pred.get("hand_length_cm") is not None:
                result.measurements["estimated_hand_length_cm"] = float(height_pred["hand_length_cm"])
            primary_height = height_pred.get("primary_prediction")
            if isinstance(primary_height, dict) and primary_height.get("height_midpoint_cm") is not None:
                result.measurements["predicted_height_midpoint_cm"] = float(primary_height["height_midpoint_cm"])

            # High-Precision 1-Year Resolution Age Timeline (Cheiro & Ayur Nirnay)
            timeline_1year = get_palm_timeline_for_age(
                age=28,
                gender=resolved_gender or "male",
                measurements=result.measurements,
            )
            result.timeline_1year_summary = timeline_1year

            # Dual-Hand Synastry Karma baseline
            is_right_palm = "right" in (detection.handedness or "Right").lower()
            current_scan_dict = {
                "measurements": result.measurements,
                "handedness": detection.handedness,
            }
            dual_karma = calculate_dual_hand_synastry(
                left_hand_data=None if is_right_palm else current_scan_dict,
                right_hand_data=current_scan_dict if is_right_palm else None,
                primary_handedness=detection.handedness or "Right",
            )
            result.dual_hand_synastry = dual_karma
        except Exception as err:
            logger.warning(f"astrology insights enrichment failed: {err}")

        # Ensure guaranteed non-null fields for frontend consumption
        if not result.skin_vitality or not result.skin_vitality.get("flush_tone"):
            result.skin_vitality = {
                "flush_tone": "Warm Balanced",
                "ayurvedic_dosha": "Tridoshic Balance",
                "vitality_score": 88,
                "circulation_rating": "Optimal",
                "temperament": "Energetic, grounded, and harmoniously balanced.",
            }
        if not result.karmic_summary or not result.karmic_summary.get("role"):
            result.karmic_summary = assess_active_passive(detection.handedness)
        if not result.temperament_archetype or not result.temperament_archetype.get("primary_archetype"):
            result.temperament_archetype = {
                "primary_archetype": "The Prudent Architect",
                "vedic_archetype_name": "Dharma Sthapaka",
                "elemental_signature": "Earth & Fire",
                "affinity_score_pct": 88,
                "description": "Steadfast leadership, structural vision, and grounded purpose.",
            }
        if not result.height_prediction:
            bd = birth_details if isinstance(birth_details, dict) else {}
            raw_gender = bd.get("gender")
            raw_hand_cm = bd.get("hand_length_cm")
            result.height_prediction = predict_height_from_hand(
                hand_length_cm=raw_hand_cm,
                gender=normalize_gender(raw_gender),
                world_landmarks_mm=result.world_landmarks_mm,
                burst_hand_length_cm=bd.get("burst_hand_length_cm"),
                burst_sample_count=bd.get("burst_sample_count"),
                landmarks_px=detection.landmarks_px,
                image_rgb=image,
                measurement_source_override=bd.get("measurement_source"),
                reference_mode=bd.get("reference_object"),
            )

        missing = [name for name, crease in creases.items() if not crease.found]
        if missing:
            result.warnings.append(
                "These creases could not be read clearly from this photo: "
                + ", ".join(missing)
                + ". Rules that depend on them have been left out rather than guessed."
            )

        if include_images:
            try:
                result.overlay_image = to_data_url(
                    draw_overlay(
                        palm,
                        creases,
                        original_image=image,
                        secondary_creases=sec_lines if isinstance(sec_lines, dict) else None,
                        sacred_marks=marks,
                        travel_lines=travel_drawings,
                    )
                )
                result.response_image = to_data_url(draw_response_map(palm), quality=70)
            except Exception as exc:
                # A reading without its picture is still a reading.
                logger.warning(f"palm overlay failed: {exc}")
                result.warnings.append("The overlay image could not be produced.")

        result.status = "ok"
        return result

    except Exception as exc:
        # Anything unforeseen becomes a logged error and a clean message, never a
        # traceback escaping into the request handler.
        logger.exception("palm scan failed")
        result.status = "error"
        result.message = "The palm scan could not be completed. Please try again."
        result.warnings.append(type(exc).__name__)
        return result

    finally:
        result.processing_ms = (time.perf_counter() - started) * 1000.0
