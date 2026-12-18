"""Tests for Internal AI Astrologer live Tarot tools & routing."""

from __future__ import annotations

import json

import pytest

from app.services.ai import router
from app.services.ai.groq_service import ASTRO_TOOLS, _execute_local_tool, _tool_status_label


def test_ai_router_offers_tarot_tools_only_when_tarot_asked():
    # Pure Tarot prompt in EN/BN/HI offers draw_tarot_tool + lookup_tarot_card_tool, skips Kundli
    for q in [
        "Draw a 3-card tarot spread for my career",
        "আমার প্রেমের বিষয়ে ট্যারো কার্ড দেখে বলো",
        "मेरे करियर के लिए टैरो कार्ड निकालें",
    ]:
        names = set(router.select_tool_names(q))
        assert "draw_tarot_tool" in names, q
        assert "lookup_tarot_card_tool" in names, q
        assert "calculate_kundli_tool" not in names, q

    # Hybrid Kundli + Tarot query retains Kundli alongside Tarot
    hybrid_names = set(router.select_tool_names("Does my kundli align with my tarot spread?"))
    assert "calculate_kundli_tool" in hybrid_names
    assert "draw_tarot_tool" in hybrid_names

    # Non-tarot astrology queries keep token budget slim (no tarot schemas)
    for q in ["আমার স্বাস্থ্য কেমন?", "আজকের দিনটা কেমন যাবে?", "what is my life path number"]:
        names = set(router.select_tool_names(q))
        assert "draw_tarot_tool" not in names, q
        assert "lookup_tarot_card_tool" not in names, q

    # Every tool offered by router exists in ASTRO_TOOLS
    known = {t["function"]["name"] for t in ASTRO_TOOLS}
    assert "draw_tarot_tool" in known
    assert "lookup_tarot_card_tool" in known


@pytest.mark.asyncio
async def test_execute_draw_tarot_tool_with_birth_synergy():
    raw, citations = await _execute_local_tool(
        "draw_tarot_tool",
        {
            "spread_id": "past_present_future",
            "category": "career",
            "question": "Will I get promoted this quarter?",
        },
        language="bn",
        user_birth_details={
            "day": 10,
            "month": 5,
            "year": 1992,
            "hour": 14,
            "minute": 20,
            "timezone": 5.5,
        },
    )
    data = json.loads(raw)
    assert len(data["cards"]) == 3
    assert data["language"] == "bn"
    assert data["detected_moon_sign"] is not None
    assert data["detected_dasha_lord"] is not None
    assert data["divine_verdict"]
    assert data["vedic_mantra"]
    assert data["links"]["interactive_tarot"] == "https://divinlink.com/tarot"
    assert any(c["category"] == "tarot" for c in citations)

    # Daily card mode
    daily_raw, _ = await _execute_local_tool(
        "draw_tarot_tool",
        {"daily": True, "category": "general"},
        language="en",
    )
    daily_data = json.loads(daily_raw)
    assert len(daily_data["cards"]) == 1


@pytest.mark.asyncio
async def test_execute_lookup_tarot_card_tool():
    raw, citations = await _execute_local_tool(
        "lookup_tarot_card_tool",
        {"card_query": "The Hermit"},
        language="hi",
    )
    data = json.loads(raw)
    assert data["id"] == "the_hermit"
    assert "no" in data["yes_no"].lower()
    assert data["remedy"]
    assert len(citations) == 1

    # Missing card handled gracefully
    miss_raw, _ = await _execute_local_tool(
        "lookup_tarot_card_tool",
        {"card_query": "Nonexistent Card ZZZ"},
        language="en",
    )
    assert "error" in json.loads(miss_raw)

    assert "Tarot" in _tool_status_label("draw_tarot_tool", "en")
    assert "ট্যারো" in _tool_status_label("lookup_tarot_card_tool", "bn")
    assert "टैरो" in _tool_status_label("draw_tarot_tool", "hi")
