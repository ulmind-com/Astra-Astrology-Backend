"""Unit tests for deep .docx + Arun Pandit PDF Palmistry rules & dynamic diagnostics."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from app.services.palm_cv.astrology_insights import (
    assess_medical_constitution,
    classify_temperament_archetype,
    detect_dermatoglyphic_loops,
    detect_sacred_marks,
    synchronize_palm_with_kundli,
)
from app.services.palm_cv.creases import CanonicalPalm, TracedCrease, crease_relationships
from app.services.palm_cv.fingers_thumb import analyze_fingers_thumb_and_nails
from app.services.palm_cv.measurements import extract_3d_metrics, hand_type
from app.services.palm_cv.pipeline import execute_scan


def _blank_palm(size: int = 256) -> CanonicalPalm:
    return CanonicalPalm(
        image=np.full((size, size, 3), (210, 175, 155), dtype=np.uint8),
        mask=np.full((size, size), 255, dtype=np.uint8),
        response=np.zeros((size, size), dtype=np.float32),
        matrix=np.eye(3, dtype=np.float32),
        mirrored=False,
        knuckles_canonical={
            "index": (0.28, 0.28),
            "middle": (0.50, 0.25),
            "ring": (0.71, 0.30),
            "pinky": (0.90, 0.44),
        },
        thumb_canonical=(0.12, 0.56),
        thumb_base_canonical=(0.20, 0.80),
        size=size,
    )


def test_six_vedic_hand_shapes_and_rahu_ketu_mounts() -> None:
    assert "Nukila" in hand_type(
        {"palm_aspect": 0.85, "finger_palm_ratio": 1.05, "finger_thickness": 0.22}
    )["vedic_shape"]
    assert "Ganthdar" in hand_type(
        {
            "palm_aspect": 0.96,
            "finger_palm_ratio": 0.98,
            "finger_thickness": 0.24,
            "middle_phalange_second": 0.32,
        }
    )["vedic_shape"]
    assert "Kalatmak" in hand_type(
        {"palm_aspect": 0.85, "finger_palm_ratio": 0.97, "finger_thickness": 0.23}
    )["vedic_shape"]
    assert "Vargakar" in hand_type(
        {"palm_aspect": 0.96, "finger_palm_ratio": 0.88, "finger_thickness": 0.27}
    )["vedic_shape"]

    lm = [(float(i * 10), float(100 - i * 4), 0.0) for i in range(21)]
    metrics = extract_3d_metrics(lm)
    assert "rahu_mount_mm" in metrics["mount_elevations"]
    assert "ketu_mount_mm" in metrics["mount_elevations"]


def test_no_fake_unconditional_marks_or_loops_on_blank_palm() -> None:
    palm = _blank_palm()
    creases = {
        "heart": TracedCrease(name="heart", found=True, path=[(0.85, 0.32), (0.35, 0.28)]),
        "head": TracedCrease(name="head", found=True, path=[(0.24, 0.42), (0.70, 0.46)]),
        "life": TracedCrease(
            name="life", found=True, path=[(0.24, 0.44), (0.38, 0.72)], contrast=5.0
        ),
    }
    norm_lm = [(0.5, 0.5, 0.0)] * 21
    marks = detect_sacred_marks(palm, creases, {}, norm_lm)
    # Blank zero-texture response must NOT unconditionally hallucinate Yav/Swastika/Raksha!
    assert len(marks) == 0

    loops = detect_dermatoglyphic_loops(palm, creases, {})
    # Blank texture only emits single calm Lunar Arch fallback, NOT 10 fake loops
    assert len(loops) == 1
    assert loops[0]["id"] == "arch_moon"


def test_crease_relationships_simian_sydney_and_earth_variations() -> None:
    # Simian crease (gap < 0.036)
    simian_creases = {
        "heart": TracedCrease(
            name="heart",
            found=True,
            path=[(x / 20.0, 0.35) for x in range(6, 17)],
        ),
        "head": TracedCrease(
            name="head",
            found=True,
            path=[(x / 20.0, 0.37) for x in range(6, 17)],
            length=0.50,
        ),
    }
    rel_simian = crease_relationships(simian_creases, 256)
    assert rel_simian["simian_crease"] == 1.0

    # Sydney straight long Head line + Earth variation #3 Foreign settlement
    syd_creases = {
        "head": TracedCrease(
            name="head",
            found=True,
            path=[(0.22, 0.44), (0.55, 0.46), (0.88, 0.47)],
            length=0.70,
        ),
        "life": TracedCrease(
            name="life",
            found=True,
            path=[(0.24, 0.45), (0.62, 0.84)],
            start=(0.24, 0.45),
            end=(0.62, 0.84),
            length=0.55,
            contrast=4.0,
        ),
    }
    rel_syd = crease_relationships(syd_creases, 256)
    assert rel_syd["sydney_line"] == 1.0
    assert rel_syd["earth_variation"] == "3_foreign_settlement"


def test_medical_constitution_is_truly_dynamic() -> None:
    palm = _blank_palm()
    creases_calm = {
        "head": TracedCrease(
            name="head", found=True, path=[(0.24, 0.42), (0.72, 0.44)], end=(0.72, 0.44)
        ),
    }
    med_calm = assess_medical_constitution(
        palm,
        {"saturn_sun_tilt_deg": 2.0, "mercury_reach_ratio": 0.90, "lunula_score": 90},
        {"rgb_ratios": {"red": 0.38, "green": 0.33, "blue": 0.29}},
        creases_calm,
    )

    # Now create flushed stressful profile with BP island, ENT island, sloping head + dryness
    creases_risk = {
        "head": TracedCrease(
            name="head", found=True, path=[(0.24, 0.42), (0.80, 0.68)], end=(0.80, 0.68)
        ),
    }
    med_risk = assess_medical_constitution(
        palm,
        {
            "saturn_sun_tilt_deg": 7.8,
            "mercury_reach_ratio": 0.70,
            "simian_crease": 1.0,
            "heart_mercury_island": 0.22,
            "head_jupiter_island": 0.20,
            "leukonychia_detected": 1.0,
            "tip_dryness_index": 0.65,
            "lunula_score": 68,
        },
        {"rgb_ratios": {"red": 0.46, "green": 0.29, "blue": 0.25}},
        creases_risk,
    )

    assert med_calm["organ_sensitivities"] != med_risk["organ_sensitivities"]
    assert med_calm["nail_mineral_diagnostics"] != med_risk["nail_mineral_diagnostics"]
    assert "Serotonin" in med_risk["neuro_serotonin_axis"]["status"]
    assert "Attention Recommended" in med_risk["organ_sensitivities"][0]["status"]


def test_real_fixture_end_to_end_enriched_fields() -> None:
    raw = (Path(__file__).resolve().parent / "fixtures" / "palm.jpg").read_bytes()
    res = execute_scan(raw, include_images=False, birth_details={"gender": "male"})
    assert res.status == "ok"
    assert "vedic_shape" in res.hand_type
    assert "rahu_mount_mm" in res.mount_elevations_3d
    assert "ketu_mount_mm" in res.mount_elevations_3d
    assert len(res.kundli_palm_sync["planets"]) == 9
    assert "phalange_shape_bn" in res.fingers_thumb_analysis

    # Temperament covers Nature through palm.docx #4 Suwon driver
    arch = classify_temperament_archetype(
        {"type": "Fire"},
        {"suwon_crease": 1.0, "saturn_leaning_sun": 1.0},
        {},
        [],
    )
    assert "Suwon" in arch["vedic_archetype_name"] or "Tivra" in arch["vedic_archetype_name"]

    # Kundli dynamic verdict includes computed percentage
    sync = synchronize_palm_with_kundli(
        None,
        {"sun_mount_mm": 2.0, "jupiter_mount_mm": 1.8},
        {"heart": TracedCrease(name="heart", found=True)},
        {},
    )
    assert f"{sync['overall_alignment_pct']}%" in sync["karmic_harmony_verdict"]

    # Fingertip nails analysis handles synthetic image gracefully
    img = np.full((120, 120, 3), (210, 175, 155), dtype=np.uint8)
    cv2.circle(img, (60, 20), 2, (255, 255, 255), -1)
    ft = analyze_fingers_thumb_and_nails(
        {"index_ring_ratio": 0.96, "thumb_length_ratio": 0.68},
        skin_vitality={"flush_tone": "Rosy Pink", "vitality_score": 90},
        landmarks_norm=[(0.5, 0.16, 0.0)] * 21,
        image_rgb=img,
    )
    assert "phalange_shape_en" in ft
