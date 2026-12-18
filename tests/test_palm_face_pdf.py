"""Tests for Palmistry & Face Reading A4 PDF dossier generation and API endpoints."""

from __future__ import annotations

import base64
from io import BytesIO
from types import SimpleNamespace

import pymupdf
import pytest
from beanie import PydanticObjectId
from PIL import Image

from app.api.dependencies import get_current_user
from app.services.report_store.face_pdf import generate_face_reading_pdf
from app.services.report_store.palm_pdf import generate_palmistry_pdf

LANGS = ("en", "bn", "hi")


def _sample_png_data_url() -> str:
    img = Image.new("RGB", (64, 64), color=(212, 165, 116))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _sample_palm_reading() -> dict:
    return {
        "hand": "right",
        "quality_score": 0.92,
        "overlay_image": _sample_png_data_url(),
        "hand_type": {
            "type": "fire",
            "title_en": "Fire Hand",
            "title_bn": "অগ্নি করতল",
            "title_hi": "अग्नि करतल",
            "vedic_shape_en": "Karmic Builder",
        },
        "height_prediction": {
            "available": True,
            "hand_length_cm": 18.2,
            "primary_prediction": {
                "height_range_ft_in": "5 ft 8 in - 5 ft 10 in",
                "height_range_cm": "173 - 178 cm",
                "summary_en": "Proportional stature with balanced palm length.",
            },
        },
        "creases": {
            "life": {
                "elemental_name_en": "Life Line (Earth)",
                "found": True,
                "strength": 0.88,
                "continuity": 0.91,
                "notes": ["Deep, unbroken curve around Venus mount."],
            },
            "head": {
                "elemental_name_en": "Head Line (Air)",
                "found": True,
                "strength": 0.84,
                "continuity": 0.87,
                "notes": ["Clear straight analytical span."],
            },
        },
        "secondary_lines": {
            "sun": {
                "elemental_name_en": "Sun Line (Surya)",
                "found": True,
                "strength": 0.78,
                "notes": ["Supports public recognition."],
            }
        },
        "mount_elevations_3d": {"jupiter": 0.82, "sun": 0.79, "venus": 0.86},
        "palm_cup_depth_mm": 6.4,
        "sacred_marks": [
            {
                "name": "Lotus Mark",
                "sanskrit_name": "Padma Chihna",
                "found": True,
                "auspicious": True,
                "rarity": "Rare",
                "significance": "Bestows wisdom and ethical prosperity.",
            }
        ],
        "dermatoglyphic_loops": [
            {
                "name": "Raja Loop",
                "sanskrit_name": "Raja Chakra",
                "found": True,
                "location": "Index Mount",
                "meaning": "Natural leadership temperament.",
            }
        ],
        "marriage_patterns": [
            {
                "vedic_title": "Harmonious Union",
                "found": True,
                "auspicious": True,
                "description": "Strong emotional loyalty.",
                "remedy": "Offer white flowers on Friday.",
            }
        ],
        "fingers_thumb_analysis": {
            "digit_ratio_2d_4d": 0.96,
            "digit_ratio_type_en": "Balanced Assertive",
            "thumb_class_en": "Strong Phalange",
            "willpower_pct": 81,
            "logic_reasoning_pct": 78,
            "nail_health_en": "Healthy pink lunula",
        },
        "medical_constitution": {
            "pallor_diagnosis": {
                "state": "Balanced Vitality",
                "clinical_significance": "Steady circulation.",
                "ayurvedic_remedy": "Warm ginger infusion in morning.",
            }
        },
        "kundli_palm_sync": {
            "overall_alignment_pct": 88,
            "dominant_ruling_graha": "Jupiter",
            "karmic_harmony_verdict": "Strong natal-palm alignment.",
            "planets": [
                {
                    "graha": "Guru",
                    "english_name": "Jupiter",
                    "palm_mount": "Index Mount",
                    "alignment_pct": 90,
                    "gemstone_upaya": "Yellow Sapphire (after chart check)",
                    "vedic_mantra": "Om Brim Brihaspataye Namah",
                }
            ],
        },
        "timeline": [
            {
                "age": 32,
                "age_range": "30-35",
                "phase": "Career Peak",
                "primary_line": "Fate Line",
                "vitality_pct": 86,
                "forecast": "Steady expansion in authority.",
            }
        ],
        "sections": [
            {
                "feature_label": "Mount of Jupiter",
                "label": "Elevated & Balanced",
                "meaning": "High leadership clarity and dharma focus.",
                "because": ["Elevated mound curvature"],
                "source": "Samudrika Tilaka",
            }
        ],
        "skipped": [
            {
                "feature_label": "Bracelet Rings",
                "reason": "Wrist cropped from frame.",
            }
        ],
    }


def _sample_face_reading() -> dict:
    return {
        "subject_name": "Asha Sharma",
        "quality_score": 0.91,
        "visualization_image": _sample_png_data_url(),
        "pancha_mahabhuta": {
            "dominant_element": "Agni (Fire)",
            "element_en": "Agni (Fire Element)",
            "mahapurusha": "Ruchaka & Hamsa Blend",
            "archetype_en": "Visionary Leader",
            "summary_en": "Sharp jawline and luminous forehead indicate executive clarity.",
        },
        "tri_zone_analysis": {
            "ratio_str": "33% : 34% : 33%",
            "dominant_court_en": "Balanced Three Courts",
            "upper_pct": 33.1,
            "middle_pct": 34.0,
            "lower_pct": 32.9,
            "overall_balance_en": "Even progress across youth, mid-life, and mature years.",
        },
        "ayurvedic_prakriti": {
            "prakriti_type": "Pitta-Vata",
            "temperament_en": "Energetic & Analytical",
            "diet_lifestyle_en": "Favor cooling seasonal foods and regular sleep.",
        },
        "sections": [
            {
                "feature": "forehead",
                "feature_label": "Forehead (Lalata)",
                "option": "Broad & Smooth",
                "label": "Broad & Smooth",
                "meaning": "Strong intellectual breadth and favorable Jupiterian merit.",
                "area": "Wisdom & Career",
                "because": ["Upper court ratio >= 0.32"],
            }
        ],
        "forehead_lines_count": 3,
        "forehead_lines_data": [
            {"planet_name": "Jupiter", "prominence": 0.85, "is_continuous": True},
            {"planet_name": "Sun", "prominence": 0.72, "is_continuous": True},
        ],
        "detected_moles": [
            {
                "name_en": "Right Cheek Mole",
                "polarity_label": {"en": "Favourable", "bn": "শুভ", "hi": "शुभ"},
                "interpretation_en": "Supports domestic warmth and artistic appreciation.",
            }
        ],
        "timeline_100_summary": {
            "age": 31,
            "epoch_name_en": "Year of the Eyes (31-35)",
            "governor_planet": "Venus & Sun",
            "prediction_en": "Clarity in relationships and creative output.",
        },
        "kundli_sync": {
            "dominant_planet": "Jupiter",
            "ascendant": "Sagittarius",
            "alignment_pct": 85,
            "synthesis_en": "Facial upper zone harmonizes with Lagna lord Guru.",
        },
        "birth_rectification": {
            "verified_lagna": "Sagittarius",
            "confidence_pct": 84,
        },
        "measurements": {
            "face_width_height_ratio": 0.8421,
            "eye_symmetry_index": 0.9612,
        },
    }


@pytest.mark.parametrize("lang", LANGS)
def test_generate_palmistry_pdf_all_languages(lang: str) -> None:
    pdf_bytes = generate_palmistry_pdf(
        _sample_palm_reading(),
        subject_name="Asha Sharma",
        lang=lang,
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
    with pymupdf.open("pdf", pdf_bytes) as doc:
        assert len(doc) >= 2
        text = "".join(page.get_text() for page in doc)
    assert "Asha Sharma" in text


@pytest.mark.parametrize("lang", LANGS)
def test_generate_face_reading_pdf_all_languages(lang: str) -> None:
    pdf_bytes = generate_face_reading_pdf(
        _sample_face_reading(),
        subject_name="Asha Sharma",
        lang=lang,
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
    with pymupdf.open("pdf", pdf_bytes) as doc:
        assert len(doc) >= 2
        text = "".join(page.get_text() for page in doc)
    assert "Asha Sharma" in text


def test_palm_and_face_pdf_api_routes_work() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.v1.face_reading import router as face_router
    from app.api.v1.palm_reading import router as palm_router

    app = FastAPI()
    app.include_router(palm_router, prefix="/api/v1")
    app.include_router(face_router, prefix="/api/v1")

    user = SimpleNamespace(id=PydanticObjectId(), full_name="Asha Sharma")
    app.dependency_overrides[get_current_user] = lambda: user
    tc = TestClient(app)
    try:
        palm_resp = tc.post(
            "/api/v1/palm-reading/pdf",
            json={
                "scan_data": _sample_palm_reading(),
                "subject_name": "Asha Sharma",
                "language": "en",
            },
        )
        assert palm_resp.status_code == 200
        assert palm_resp.headers["content-type"] == "application/pdf"
        assert palm_resp.content.startswith(b"%PDF")

        face_resp = tc.post(
            "/api/v1/face-reading/pdf",
            json={
                "scan_data": _sample_face_reading(),
                "subject_name": "Asha Sharma",
                "language": "bn",
            },
        )
        assert face_resp.status_code == 200
        assert face_resp.headers["content-type"] == "application/pdf"
        assert face_resp.content.startswith(b"%PDF")
    finally:
        app.dependency_overrides.clear()
