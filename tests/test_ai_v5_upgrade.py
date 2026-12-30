"""Verification suite for AI Knowledge Bundle v5 & 5 new deterministic AI Astrologer tools."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from app.services.ai import groq_service, retrieval, router
from app.services.ai.knowledge_service import _CATEGORY_ALIASES


BACKEND_ROOT = Path(__file__).resolve().parents[1]
BUNDLE_PATH = BACKEND_ROOT / "app" / "data" / "ai_knowledge_bundle.json.gz"
VECTORS_PATH = BACKEND_ROOT / "app" / "data" / "ai_knowledge_vectors.npz"

SAMPLE_BIRTH = {
    "name": "Samiran",
    "gender": "male",
    "day": 14,
    "month": 5,
    "year": 1998,
    "hour": 9,
    "minute": 30,
    "place": "Kolkata, India",
    "lat": 22.5726,
    "lon": 88.3639,
    "timezone": 5.5,
}


def test_knowledge_bundle_v5_completeness():
    assert BUNDLE_PATH.exists(), f"Missing bundle: {BUNDLE_PATH}"
    assert VECTORS_PATH.exists(), f"Missing vectors: {VECTORS_PATH}"

    with gzip.open(BUNDLE_PATH, "rt", encoding="utf-8") as fh:
        payload = json.load(fh)

    assert payload.get("version") == 9
    docs = payload.get("docs", [])
    assert len(docs) >= 6400

    sources = {str(d.get("source_file", "")) for d in docs}
    categories = {str(d.get("category", "")) for d in docs}
    assert not any(
        d.get("source_file") == "siddh-jyotish-sutra-evam-upay.txt" and d.get("category") == "general"
        for d in docs
    ), "siddh-jyotish-sutra-evam-upay.txt must not leak into category='general'"

    # Previously missing / excluded client source books must all be ingested
    expected_source_substrings = (
        "lal-kitab-ganesh-book",
        "lal-kitab-for-bopok",
        "palmistry-arun-pandit-ebook",
        "whatsapp-palm-notes-ocr",
        "face-samudrik-ocr",
        "face-aifas-ocr",
        "name-01-ocr",
        "BNN_Complete_Marriage_FAQ_Guide",
        "Bhrigu_Nandi_Nadi_Foreign_Travel_Guide",
        "MEDICAL ASTRO 1",
        "02-Palmistry/client-notes-audio-images",
        "03-Face-Reading-Samudrika/infographics",
        "app/services/astrology/vastu_tips_data.py",
        "app/services/astrology/vastu_zone_effects.py",
        "app/services/astrology/kundli_matching_service.py",
        "app/services/astrology/festival_calculator.py",
        "app/services/astrology/gochar.py",
        "app/services/astrology/muhurat_engine.py",
        "app/data/foreign_travel_text.py",
        "app/services/astrology/kp_extensions.py",
        "app/services/astrology/vastu_compass.py",
        "app/services/astrology/tajika.py",
        "app/services/astrology/dasha_extensions.py",
        "app/services/astrology/name_correction.py",
        "app/services/astrology/badhak_knowledge.py",
        "kundli/badhak-planet.txt",
        "app/services/face_cv/face_knowledge.py",
        "app/services/face_cv/face_knowledge.py#mole",
        "app/services/face_cv/face_knowledge.py#trait",
        "app/services/face_cv/face_knowledge.py#life",
        "app/services/face_cv/face_knowledge.py#full",
        "app/services/face_cv/face_knowledge.py#palace",
    )
    for substr in expected_source_substrings:
        assert any(substr in s for s in sources), f"Missing source containing {substr!r}"

    for cat in ("kundli", "lal_kitab", "bnn_nadi", "nakshatra", "rashi", "vastu", "palmistry", "face_reading", "numerology", "tarot", "matchmaking", "panchang", "festival", "gochar"):
        assert cat in categories, f"Missing category {cat!r}"


def test_category_aliases_and_retrieval_synonyms():
    assert _CATEGORY_ALIASES["muhurat"] == "panchang"
    assert _CATEGORY_ALIASES["ekadashi"] == "festival"
    assert _CATEGORY_ALIASES["sade_sati"] == "gochar"

    for q in (
        "একাদশী পারণ কখন?",
        "चौघड़िया मुहूर्त कब है?",
        "Ashtakavarga SAV points in gochar",
        "Devtas in Brahmasthan Vastu",
        "মুন্থা ও বর্ষেশ ফলাফল কী?",
        "विदेश यात्रा व पीआर के लिए हस्तरेखा चिह्न?",
        "KP 43 day remedy and medical pathy",
        "Best ATM or mobile PIN for money and career",
    ):
        verdict = retrieval.is_answerable(q)
        assert verdict.answerable, f"Rejected valid query: {q} ({verdict})"


def test_router_selects_new_tools_properly():
    assert "calculate_lal_kitab_tool" in router.select_tool_names("লাল কিতাব পিতৃঋণ ও বর্ষফল বলুন")
    assert "calculate_gochar_tool" in router.select_tool_names("শনির সাড়েসাতি গোচর কবে শেষ হবে?")
    assert "calculate_panchang_muhurat_tool" in router.select_tool_names("পরবর্তী একাদশী ও অভিজিৎ মুহূর্ত কখন?")
    vastu_tools = router.select_tool_names("210 degree entrance pada and 40x30 feet ayadi shadvarga vastu")
    assert "calculate_vastu_tool" in vastu_tools
    assert "calculate_kundli_tool" not in vastu_tools
    assert "calculate_kp_tool" in router.select_tool_names("KP 7th cusp sublord for marriage timing")
    assert "calculate_kp_tool" in router.select_tool_names("KP 43 day remedy and medical pathy")
    assert "calculate_numerology_tool" in router.select_tool_names("Best mobile PIN for career promotion")


@pytest.mark.asyncio
async def test_v6_cross_lingual_rag_retrieval():
    from app.services.ai import knowledge_service

    with gzip.open(BUNDLE_PATH, "rt", encoding="utf-8") as fh:
        payload = json.load(fh)
    corpus = [
        knowledge_service._CorpusDoc(
            id=f"v6_{idx}",
            title=d.get("title", ""),
            category=d.get("category", "general"),
            content=d.get("content", ""),
            tags=list(d.get("tags") or []),
            source_file=d.get("source_file", ""),
        )
        for idx, d in enumerate(payload.get("docs", []))
    ]
    snap = knowledge_service._build_corpus_snapshot(corpus)

    for query, expected_cats in (
        ("foreign settlement moon mount fork visa", {"palmistry", "bnn_nadi", "kundli"}),
        ("বিদেশ যাত্রা চন্দ্র পর্বত ভিসা", {"palmistry", "bnn_nadi", "kundli"}),
        ("KP 43 day remedy flowing water jaggery", {"kundli"}),
        ("Tajika Muntha Mudda Dasha Saham", {"kundli"}),
        ("32 entrance pada N3 N4 element color metal", {"vastu"}),
        ("Purpose ATM PIN foreign travel 6357", {"numerology"}),
    ):
        terms = retrieval.expand(retrieval.tokenize(query), bidirectional=True)
        cands = knowledge_service._snapshot_candidates(snap, terms, None)
        assert cands, f"Zero RAG candidates for {query!r}"
        ranked = retrieval.hybrid_rank(query, cands, top_k=5, max_per_source=2)
        assert ranked and any(s.doc.category in expected_cats for s in ranked), (
            f"Expected {expected_cats} for {query!r}, got {[s.doc.category for s in ranked]}"
        )


@pytest.mark.asyncio
async def test_enriched_calculate_kundli_tool():
    raw_json, citations = await groq_service._execute_local_tool(
        "calculate_kundli_tool", dict(SAMPLE_BIRTH), language="en"
    )
    data = json.loads(raw_json)
    assert "error" not in data
    assert data.get("ascendant_sign")
    assert isinstance(data.get("dashas_timeline"), list) and len(data["dashas_timeline"]) >= 2
    assert any(d.get("antardashas") for d in data["dashas_timeline"])
    # KP cusps live in calculate_kp_tool only: a Lahiri copy here could name a
    # different sub-lord than the KP ayanamsa does for the same cusp.
    assert "kp_cusps_sublords" not in data
    assert isinstance(data.get("ashtakavarga_sav"), dict) and len(data["ashtakavarga_sav"]["sav_by_house"]) == 12
    assert citations


@pytest.mark.asyncio
async def test_five_new_local_tools_execute_cleanly():
    # 1. Lal Kitab
    lk_json, lk_cit = await groq_service._execute_local_tool(
        "calculate_lal_kitab_tool", {}, language="bn", user_birth_details=SAMPLE_BIRTH
    )
    lk = json.loads(lk_json)
    assert "error" not in lk and lk.get("digest"), lk
    assert lk_cit and lk_cit[0]["category"] == "lal_kitab"

    # 2. Gochar (natal personalized + live sky)
    gc_json, gc_cit = await groq_service._execute_local_tool(
        "calculate_gochar_tool", {}, language="en", user_birth_details=SAMPLE_BIRTH
    )
    gc = json.loads(gc_json)
    assert gc.get("mode") == "natal_personalized" and len(gc.get("planets", [])) >= 7, gc
    assert gc_cit and gc_cit[0]["category"] == "gochar"

    gc_live_json, _ = await groq_service._execute_local_tool(
        "calculate_gochar_tool", {"rashi": 4, "birth_nakshatra": 8}, language="hi"
    )
    gc_live = json.loads(gc_live_json)
    assert gc_live.get("mode") == "live_sky" and len(gc_live.get("planets", [])) >= 7, gc_live

    # 3. Panchang / Muhurat / Festivals
    pm_json, pm_cit = await groq_service._execute_local_tool(
        "calculate_panchang_muhurat_tool",
        {"date": "2026-12-23", "place": "Kolkata, India", "festival_query": "ekadashi"},
        language="bn",
    )
    pm = json.loads(pm_json)
    assert "error" not in pm and pm.get("sunrise") and pm.get("abhijit") and pm.get("festivals_and_vrats"), pm
    assert pm_cit and pm_cit[0]["category"] == "panchang"

    # 4. Vastu (Pada + Ayadi + Zone + Room)
    va_json, va_cit = await groq_service._execute_local_tool(
        "calculate_vastu_tool",
        {"degree": 52.0, "length": 40, "width": 30, "unit": "feet", "zone": "NE", "room": "kitchen"},
        language="en",
    )
    va = json.loads(va_json)
    assert "error" not in va and va.get("entrance_pada") and va.get("ayadi_shadvarga") and va.get("room_zone_effect"), va
    assert va_cit and va_cit[0]["category"] == "vastu"

    # 5. KP Astrology
    kp_json, kp_cit = await groq_service._execute_local_tool(
        "calculate_kp_tool", {}, language="en", user_birth_details=SAMPLE_BIRTH
    )
    kp = json.loads(kp_json)
    assert "error" not in kp and len(kp.get("cusps", [])) == 12 and len(kp.get("planets", [])) >= 9, kp
    assert kp_cit and kp_cit[0]["category"] == "kp"
