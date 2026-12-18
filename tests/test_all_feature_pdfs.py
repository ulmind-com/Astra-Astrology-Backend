"""Comprehensive automated tests for all 14 feature-specific A4 PDF dossiers and endpoints."""

from __future__ import annotations

from types import SimpleNamespace

import pymupdf
import pytest
from beanie import PydanticObjectId
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.api.v1.ai_astrologer import router as ai_router
from app.api.v1.astrology import router as astrology_router
from app.api.v1.face_reading import router as face_router
from app.api.v1.palm_reading import router as palm_router
from app.api.v1.tarot import router as tarot_router
from app.api.v1.vastu import router as vastu_router
from app.services.report_store.ai_chat_pdf import generate_ai_chat_pdf
from app.services.report_store.face_pdf import generate_couple_face_pdf
from app.services.report_store.palm_pdf import generate_dual_palm_pdf

LANGS = ("en", "bn", "hi")


def _build_test_client() -> TestClient:
    app = FastAPI()
    app.include_router(astrology_router, prefix="/api/v1")
    app.include_router(vastu_router, prefix="/api/v1")
    app.include_router(tarot_router, prefix="/api/v1")
    app.include_router(ai_router, prefix="/api/v1")
    app.include_router(palm_router, prefix="/api/v1")
    app.include_router(face_router, prefix="/api/v1")
    user = SimpleNamespace(id=PydanticObjectId(), full_name="Arjun Roy", is_active=True)
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


_CLIENT = _build_test_client()


def _assert_pdf(resp, min_pages: int = 1) -> str:
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    with pymupdf.open("pdf", resp.content) as doc:
        assert len(doc) >= min_pages
        return "".join(p.get_text() for p in doc)


_BIRTH_REQ = {
    "name": "Arjun Roy",
    "gender": "male",
    "day": 15,
    "month": 8,
    "year": 1995,
    "hour": 10,
    "minute": 30,
    "period": "AM",
    "place": "Kolkata, India",
    "latitude": 22.5726,
    "longitude": 88.3639,
    "timezone": 5.5,
    "timezone_name": "Asia/Kolkata",
}


@pytest.mark.parametrize("lang", LANGS)
def test_vastu_and_tarot_pdfs_all_languages(lang: str) -> None:
    vastu_resp = _CLIENT.post(
        "/api/v1/vastu/pdf",
        json={
            "subject_name": "Arjun Roy",
            "language": lang,
            "audit_request": {
                "property_type": "residential",
                "main_entrance_degree": 45.0,
                "placements": {"kitchen": "SE", "master_bed": "SW", "toilet": "NW", "pooja": "NE"},
                "language": lang,
            },
            "ayadi_request": {"length": 40, "width": 30, "unit": "feet", "language": lang},
        },
    )
    txt_v = _assert_pdf(vastu_resp, min_pages=2)
    assert "Arjun Roy" in txt_v

    tarot_resp = _CLIENT.post(
        "/api/v1/tarot/pdf",
        json={
            "subject_name": "Arjun Roy",
            "language": lang,
            "draw_request": {
                "spread_id": "past_present_future",
                "category": "career",
                "language": lang,
                "question": "Will my new venture succeed?",
            },
        },
    )
    txt_t = _assert_pdf(tarot_resp, min_pages=2)
    assert "Arjun Roy" in txt_t


@pytest.mark.parametrize("lang", LANGS)
def test_kp_dasha_nakshatra_rashi_pdfs(lang: str) -> None:
    for path in (
        "/api/v1/astrology/kp/pdf",
        "/api/v1/astrology/dasha/pdf",
        "/api/v1/astrology/nakshatra/pdf",
        "/api/v1/astrology/rashi/pdf",
    ):
        resp = _CLIENT.post(
            path,
            json={"request": {**_BIRTH_REQ, "language": lang}, "language": lang},
        )
        txt = _assert_pdf(resp, min_pages=2)
        assert "Arjun Roy" in txt


@pytest.mark.parametrize("lang", LANGS)
def test_daily_panchang_festivals_muhurat_gochar_pdfs(lang: str) -> None:
    r_daily = _CLIENT.post(
        "/api/v1/astrology/horoscope/daily/pdf",
        json={
            "request": {
                "date": "2026-10-15",
                "latitude": 22.5726,
                "longitude": 88.3639,
                "timezone": 5.5,
                "language": lang,
            },
            "sign_index": 0,
            "subject_name": "Arjun Roy",
            "language": lang,
        },
    )
    _assert_pdf(r_daily, min_pages=2)

    r_panchang = _CLIENT.post(
        "/api/v1/astrology/panchang/pdf",
        json={"date": "2026-10-15", "city": "Kolkata, India", "language": lang},
    )
    _assert_pdf(r_panchang, min_pages=2)

    r_fest = _CLIENT.post(
        "/api/v1/astrology/festivals/pdf",
        json={"year": 2026, "city": "Kolkata, India", "category": "major", "language": lang},
    )
    _assert_pdf(r_fest, min_pages=2)

    r_muh = _CLIENT.post(
        "/api/v1/astrology/muhurat/pdf",
        json={"date": "2026-10-15", "city": "Kolkata, India", "language": lang},
    )
    _assert_pdf(r_muh, min_pages=2)

    r_gochar = _CLIENT.post(
        "/api/v1/astrology/gochar/pdf",
        json={"request": {**_BIRTH_REQ, "language": lang}, "language": lang},
    )
    _assert_pdf(r_gochar, min_pages=2)

    r_gochar_live = _CLIENT.post(
        "/api/v1/astrology/gochar/pdf",
        json={"live_params": {"rashi": 1, "timezone_name": "Asia/Kolkata"}, "language": lang},
    )
    _assert_pdf(r_gochar_live, min_pages=2)


@pytest.mark.parametrize("lang", LANGS)
def test_ai_chat_dual_palm_and_couple_face_pdfs(lang: str) -> None:
    chat_resp = _CLIENT.post(
        "/api/v1/ai-astrologer/pdf",
        json={
            "subject_name": "Arjun Roy",
            "language": lang,
            "session_data": {
                "session_id": "sess-1",
                "title": "Career & Marriage Consultation",
                "messages": [
                    {
                        "role": "user",
                        "content": "When will my Jupiter Mahadasha bring career growth?",
                    },
                    {
                        "role": "assistant",
                        "content": "Jupiter in 10th house indicates promotion in late 2026.",
                        "tools_called": ["get_dasha"],
                    },
                ],
            },
        },
    )
    assert "Arjun Roy" in _assert_pdf(chat_resp, min_pages=1)

    dual_resp = _CLIENT.post(
        "/api/v1/palm-reading/dual-match/pdf",
        json={
            "subject_name": "Arjun Roy",
            "language": lang,
            "dual_data": {
                "karma_evolution_score": 84,
                "prarabdha_score": 76,
                "purushartha_score": 88,
                "dominant_hand": "Right",
                "prarabdha_summary_en": "Strong baseline luck line.",
                "purushartha_summary_en": "Consistent self-effort uplifted career mount.",
                "transformation_strengths_en": ["Expanded Mount of Jupiter", "Clear Sun line"],
                "karma_advice_en": "Maintain Thursday charity.",
            },
        },
    )
    assert "Arjun Roy" in _assert_pdf(dual_resp, min_pages=1)

    couple_resp = _CLIENT.post(
        "/api/v1/face-reading/couple-match/pdf",
        json={
            "partner_a_name": "Arjun",
            "partner_b_name": "Meera",
            "language": lang,
            "match_data": {
                "overall_compatibility_score": 86.5,
                "is_harmonious": True,
                "communication_harmony_score": 89.0,
                "destiny_alignment_score": 84.0,
                "partner_a_element": "Agni",
                "partner_b_element": "Jala",
                "strengths_en": ["Balanced jaw alignment", "High empathy symmetry"],
                "challenges_en": ["Pace decision-making jointly"],
                "harmonizing_advice_en": "Keep calm communication during Mars transits.",
            },
        },
    )
    txt_c = _assert_pdf(couple_resp, min_pages=1)
    assert "Arjun" in txt_c and "Meera" in txt_c

    # Direct builder sanity
    assert generate_ai_chat_pdf(
        {"messages": [{"role": "user", "content": "Om"}]}, lang=lang
    ).startswith(b"%PDF")
    assert generate_dual_palm_pdf(
        {
            "karma_evolution_score": 80,
            "prarabdha_score": 70,
            "purushartha_score": 85,
            "karma_advice_en": "Stay steady",
        },
        lang=lang,
    ).startswith(b"%PDF")
    assert generate_couple_face_pdf(
        {
            "overall_compatibility_score": 80,
            "is_harmonious": True,
            "communication_harmony_score": 80,
            "destiny_alignment_score": 80,
        },
        lang=lang,
    ).startswith(b"%PDF")
