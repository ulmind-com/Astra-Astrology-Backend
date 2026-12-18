"""Comprehensive unit & integration tests for Chrono-Astrological Tarot Engine."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.tarot import (
    ALL_TAROT_CARDS,
    ALL_SPREADS,
    TAROT_DECK_BY_ID,
    SPREADS_BY_ID,
    get_all_cards,
    get_card_by_id,
    get_all_spreads,
    get_spread_by_id,
    draw_tarot_spread,
    get_daily_tarot_card,
)
from app.schemas.tarot import TarotDrawRequest, DailyTarotRequest


def test_deck_completeness_and_canonical_structure():
    """Verify standard 78-card Tarot system (22 Major + 56 Minor)."""
    assert len(ALL_TAROT_CARDS) == 78
    assert len(TAROT_DECK_BY_ID) == 78

    major = [c for c in ALL_TAROT_CARDS if c["arcana"] == "major"]
    minor = [c for c in ALL_TAROT_CARDS if c["arcana"] == "minor"]
    assert len(major) == 22
    assert len(minor) == 56

    suits = {"wands": 0, "cups": 0, "swords": 0, "pentacles": 0}
    for c in minor:
        assert c["suit"] in suits
        suits[c["suit"]] += 1
    assert suits == {"wands": 14, "cups": 14, "swords": 14, "pentacles": 14}

    # Verify each card has both upright and reversed interpretations across all 5 life areas
    for c in ALL_TAROT_CARDS:
        assert "id" in c and len(c["id"]) > 0
        assert "name" in c and len(c["name"]) > 0
        assert "element" in c
        assert "astrology" in c
        assert "vedic_graha" in c
        assert "remedy" in c and len(c["remedy"]) > 10
        assert "affirmation" in c
        # Master Course canon fields
        assert "numerology" in c and len(c["numerology"]) > 0
        assert "timing_window" in c and len(c["timing_window"]) > 0
        assert "timing_season" in c and len(c["timing_season"]) > 0
        assert "timing_speed" in c and len(c["timing_speed"]) > 0
        assert "yes_no" in c and len(c["yes_no"]) > 0
        assert "one_liner" in c and len(c["one_liner"]) > 0
        assert "symbols" in c and len(c["symbols"]) > 0
        assert "professions" in c and len(c["professions"]) > 0

        for orientation in ("upright", "reversed"):
            interp = c[orientation]
            for area in ("general", "love", "career", "finance", "spiritual"):
                assert area in interp and len(interp[area]) > 0
            assert "keywords" in interp and len(interp["keywords"]) > 0


def test_spread_architectures():
    """Verify all 6 authentic spreads and position counts."""
    assert len(ALL_SPREADS) == 6
    expected_spreads = {
        "daily_guidance": 1,
        "past_present_future": 3,
        "two_choices": 4,
        "love_soulmate": 5,
        "career_wealth": 5,
        "celtic_cross": 10,
    }

    for spread in ALL_SPREADS:
        s_id = spread["id"]
        assert s_id in expected_spreads
        expected_count = expected_spreads[s_id]
        assert spread["card_count"] == expected_count
        assert len(spread["positions"]) == expected_count

        # Ensure unique position indices
        indices = [p["index"] for p in spread["positions"]]
        assert len(set(indices)) == expected_count


def test_draw_engine_execution():
    """Verify draw logic across different spreads and life categories."""
    req = TarotDrawRequest(
        spread_id="past_present_future",
        category="career",
        question="Should I accept the senior leadership position?",
        user_moon_sign="Sagittarius",
        active_dasha_lord="Guru",
        intention_seed=4242,
    )
    res = draw_tarot_spread(req)

    assert res.spread_id == "past_present_future"
    assert len(res.drawn_cards) == 3
    assert res.category == "career"
    assert sum(res.elemental_breakdown.values()) == 3
    assert res.dominant_element in ("Fire", "Water", "Air", "Earth", "Spirit")
    assert len(res.karmic_synthesis) > 50
    assert len(res.actionable_guidance) > 20
    assert len(res.prescribed_remedy) > 10
    assert "ॐ" in res.vedic_mantra
    assert res.predicted_timeframe is not None
    assert res.divine_verdict is not None
    assert res.timing_breakdown is not None
    assert "speed" in res.timing_breakdown
    assert "season" in res.timing_breakdown
    assert "window" in res.timing_breakdown
    for c in res.drawn_cards:
        assert c.numerology is not None
        assert len(c.symbols) > 0
        assert len(c.professions) > 0
        assert c.one_liner is not None

    # Test Celtic Cross (10 cards)
    cc_req = TarotDrawRequest(
        spread_id="celtic_cross",
        category="general",
        intention_seed=999,
    )
    cc_res = draw_tarot_spread(cc_req)
    assert len(cc_res.drawn_cards) == 10
    card_names = [c.card.name for c in cc_res.drawn_cards]
    # Verify cards drawn are unique (no duplicates in single spread)
    assert len(set(card_names)) == 10


def test_manual_interactive_card_selection():
    """Verify seeker tactile selection is respected."""
    custom_indices = [0, 1, 2]  # The Fool, The Magician, The High Priestess
    req = TarotDrawRequest(
        spread_id="past_present_future",
        category="love",
        selected_indices=custom_indices,
    )
    res = draw_tarot_spread(req)
    drawn_ids = [c.card.id for c in res.drawn_cards]
    assert drawn_ids == ["the_fool", "the_magician", "the_high_priestess"]


def test_daily_tarot_determinism():
    """Verify daily card returns deterministic reading for same date and moon sign."""
    req1 = DailyTarotRequest(category="spiritual", date_str="2026-11-04", moon_sign="Cancer")
    req2 = DailyTarotRequest(category="spiritual", date_str="2026-11-04", moon_sign="Cancer")

    res1 = get_daily_tarot_card(req1)
    res2 = get_daily_tarot_card(req2)

    assert res1.drawn_cards[0].card.id == res2.drawn_cards[0].card.id
    assert res1.drawn_cards[0].orientation == res2.drawn_cards[0].orientation


def test_tarot_fastapi_endpoints():
    """Integration test with FastAPI TestClient."""
    client = TestClient(app)

    # 1. Deck
    res_deck = client.get("/api/v1/tarot/deck")
    assert res_deck.status_code == 200
    deck_data = res_deck.json()
    assert deck_data["success"] is True
    assert len(deck_data["data"]) == 78

    # Filter major arcana
    res_major = client.get("/api/v1/tarot/deck?arcana=major")
    assert res_major.status_code == 200
    assert len(res_major.json()["data"]) == 22

    # 2. Specific card
    res_card = client.get("/api/v1/tarot/cards/the_fool")
    assert res_card.status_code == 200
    card_data = res_card.json()["data"]
    assert card_data["name"] == "The Fool"
    assert card_data["arcana"] == "major"
    assert card_data["vedic_graha"] == "Rahu"

    # Nonexistent card
    res_404 = client.get("/api/v1/tarot/cards/invalid_card_xyz")
    assert res_404.status_code == 404

    # 3. Spreads
    res_spreads = client.get("/api/v1/tarot/spreads")
    assert res_spreads.status_code == 200
    assert len(res_spreads.json()["data"]) == 6

    res_single_spread = client.get("/api/v1/tarot/spreads/past_present_future")
    assert res_single_spread.status_code == 200
    assert res_single_spread.json()["data"]["card_count"] == 3

    # 4. Draw endpoint
    res_draw = client.post(
        "/api/v1/tarot/draw",
        json={
            "spread_id": "past_present_future",
            "category": "finance",
            "question": "What is the cosmic financial trajectory?",
            "user_moon_sign": "Taurus",
            "active_dasha_lord": "Shukra",
        },
    )
    assert res_draw.status_code == 200
    draw_data = res_draw.json()
    assert draw_data["success"] is True
    assert len(draw_data["data"]["drawn_cards"]) == 3
    assert draw_data["data"]["category"] == "finance"

    # 5. Daily endpoint
    res_daily = client.post(
        "/api/v1/tarot/daily",
        json={
            "category": "career",
            "date_str": "2026-11-04",
        },
    )
    assert res_daily.status_code == 200
    assert res_daily.json()["success"] is True
    assert len(res_daily.json()["data"]["drawn_cards"]) == 1


def test_pdf_canon_accuracy_and_fixes():
    """Verify PDF P13-P108 rules, NO-card scoring fix, health category & BN/HI i18n."""
    # 1. Hermit (P22) is NO Card, Two of Wands (P44) is Maybe Card, Major carries Space element
    hermit = get_card_by_id("the_hermit")
    assert hermit is not None
    assert "NO" in (hermit.yes_no or "").upper()
    assert hermit.archetype_tag and "SOLITUDE" in hermit.archetype_tag
    assert hermit.space_element and "Space" in hermit.space_element
    assert len(hermit.upright.health) > 10

    two_wands = get_card_by_id("two_of_wands")
    assert two_wands is not None
    assert "MAYBE" in (two_wands.yes_no or "").upper()

    # 2. NO-card favorable_score paradox fixed: Death(13), Tower(16), Ten of Swords(59)
    no_req = TarotDrawRequest(
        spread_id="past_present_future",
        category="health",
        language="bn",
        selected_indices=[13, 16, 59],
        user_moon_sign="মেষ",
        active_dasha_lord="বৃহস্পতি",
    )
    no_res = draw_tarot_spread(no_req)
    assert no_res.favorable_score is not None
    assert no_res.favorable_score < 60
    assert no_res.drawn_cards[0].yes_no_polarity == -1
    assert "না" in (no_res.divine_verdict or "")
    # Verify Bengali localization without leaking "Dynamic with next card"
    death_card = get_card_by_id("death")
    assert death_card is not None
    assert death_card.court_persona is None
    assert "Dynamic with next card" not in (no_res.drawn_cards[0].elemental_harmony or "")
    assert len(no_res.drawn_cards[0].relevant_interpretation) > 10

    # 3. Multilingual Moon/Dasha matching works for Bengali/Hindi/English names
    sync_req = TarotDrawRequest(
        spread_id="past_present_future",
        category="career",
        language="hi",
        selected_indices=[10, 4, 19],  # Wheel(Guru/Sagittarius), Emperor(Mangal/Aries), Sun(Surya/Leo)
        user_moon_sign="मेष",
        active_dasha_lord="बृहस्पति",
    )
    sync_res = draw_tarot_spread(sync_req)
    assert sync_res.astrological_resonance["aligned_with_user_moon"] is True
    assert sync_res.astrological_resonance["aligned_with_active_dasha"] is True
    assert sync_res.number_planet_resonance is not None
    assert len(sync_res.spread_patterns) >= 1

    # 4. Daily Tarot determinism invariant across EN/BN/HI
    d_en = get_daily_tarot_card(DailyTarotRequest(category="general", language="en", date_str="2026-12-18", moon_sign="Aries"))
    d_bn = get_daily_tarot_card(DailyTarotRequest(category="general", language="bn", date_str="2026-12-18", moon_sign="মেষ"))
    d_hi = get_daily_tarot_card(DailyTarotRequest(category="general", language="hi", date_str="2026-12-18", moon_sign="मेष"))
    assert d_en.drawn_cards[0].card.id == d_bn.drawn_cards[0].card.id == d_hi.drawn_cards[0].card.id
    assert d_en.drawn_cards[0].orientation == d_bn.drawn_cards[0].orientation == d_hi.drawn_cards[0].orientation

    # 5. Profile resonance auto-attunement & special PDF life signals + localized keywords
    from datetime import date as _date
    from app.services.tarot.engine import resolve_user_cosmic_profile

    class _Birth:
        date_of_birth = _date(1998, 5, 15)
        time_of_birth = "10:30"
        timezone_offset = 5.5

    class _User:
        birth = _Birth()

    prof = resolve_user_cosmic_profile(_User())
    assert prof["has_birth_profile"] is True
    assert prof["moon_sign"] == "Sagittarius"
    assert prof["nakshatra"] == "Mula"
    assert prof["mahadasha"] is not None

    sig_res = draw_tarot_spread(TarotDrawRequest(
        spread_id="past_present_future",
        category="love",
        language="bn",
        selected_indices=[1, 36, 59],
    ))
    assert any(not kw.isascii() for kw in sig_res.drawn_cards[0].keywords)

    # 6. Structured Rider-Waite metadata & /deck filters & /random oracle
    from fastapi.testclient import TestClient as _TC
    c = _TC(app)
    two_w = get_card_by_id("two_of_wands")
    king_w = get_card_by_id("king_of_wands")
    assert two_w is not None and two_w.decan == 1 and two_w.western_dates == "March 21-30"
    assert king_w is not None and king_w.elemental_dignity == "Air of Fire"
    assert two_w.image_url == "/images/tarot/cards/wands_2.webp"
    assert two_w.yes_no_summary is not None

    r_fire_yes = c.get("/api/v1/tarot/deck?element=fire&yes_no=yes")
    assert r_fire_yes.status_code == 200
    assert len(r_fire_yes.json()["data"]) > 0
    assert all(x["element"].lower() == "fire" for x in r_fire_yes.json()["data"])

    r_rand = c.get("/api/v1/tarot/random?category=career&lang=bn")
    assert r_rand.status_code == 200
    assert len(r_rand.json()["data"]["drawn_cards"]) == 1



