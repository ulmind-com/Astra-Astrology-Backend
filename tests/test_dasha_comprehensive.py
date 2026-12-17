"""Comprehensive test suite for Advanced Dasha Calculator."""

import pytest
from app.schemas.astrology import KPCalculateRequest
from app.services.astrology.dasha_calculator import calculate_advanced_dasha


def test_dasha_calculation_comprehensive():
    """Validates complete 5-tier Vimshottari, Yogini, Sandhi/Chidra, Phala, Transit, and Timeline."""
    payload = KPCalculateRequest(
        name="Arjun Mukherjee",
        gender="male",
        day=15,
        month=8,
        year=1995,
        hour=14,
        minute=30,
        second=0,
        place="Kolkata, India",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        ayanamsa="krishnamurti",
        language="en",
    )

    res = calculate_advanced_dasha(payload)

    # 1. Basic properties
    assert res.name == "Arjun Mukherjee"
    assert len(res.planets) == 9  # 9 classical planets
    assert len(res.cusps) == 12

    # 2. Vimshottari Dasha Hierarchy
    assert len(res.dashas) == 9
    first_md = res.dashas[0]
    assert len(first_md.sub_periods) > 0

    # 3. Running Dasha 5-Tier Snapshot
    assert res.current_running_dasha is not None
    running = res.current_running_dasha
    assert running.mahadasha != ""
    assert running.antardasha != ""
    assert running.pratyantardasha != ""
    assert running.sookshma_dasha != ""
    assert running.pran_dasha != ""
    assert ">" in running.active_path
    assert len(running.sookshma_periods) == 9
    assert len(running.pran_periods) == 9

    # 4. Dasha Sandhi & Chidra
    assert res.dasha_sandhi_chidra is not None
    sandhi = res.dasha_sandhi_chidra
    assert sandhi.current_md_lord == running.mahadasha
    assert sandhi.next_md_lord != ""

    # 5. Personalized Lagna-Aware Phala
    assert len(res.personalized_dasha_phala) == 9
    phala_planets = [item.planet for item in res.personalized_dasha_phala]
    assert "Sun" in phala_planets
    assert "Venus" in phala_planets
    assert "Saturn" in phala_planets
    for p in res.personalized_dasha_phala:
        assert p.functional_nature != ""
        assert 10 <= p.favorability_score <= 100
        assert p.career_impact != ""
        assert p.wealth_impact != ""

    # 6. Yogini Dasha System
    assert res.yogini_dasha is not None
    yogini = res.yogini_dasha
    assert yogini.birth_nakshatra != ""
    assert yogini.starting_yogini in [
        "Mangala", "Pingala", "Dhanya", "Bhramari",
        "Bhadrika", "Ulka", "Siddha", "Sankata",
    ]
    assert len(yogini.periods) >= 8
    assert yogini.current_yogini != ""

    # 7. Dasha-Transit Synergy & Sade Sati
    assert res.dasha_transit_synergy is not None
    transit = res.dasha_transit_synergy
    assert transit.md_lord == running.mahadasha
    assert transit.ad_lord == running.antardasha
    assert transit.md_transit_sign != ""
    assert 1 <= transit.md_transit_house_from_moon <= 12
    assert transit.sade_sati_phase != ""

    # 8. Life Timeline Bar Segments
    assert len(res.dasha_life_timeline) == 9
    for seg in res.dasha_life_timeline:
        assert seg.duration_years > 0
        assert seg.nature in ["favorable", "neutral", "challenging"]
        assert 10 <= seg.favorability_score <= 100


def test_dasha_api_endpoint():
    """Ensures POST /api/v1/astrology/dasha returns 200 with rich dasha modules."""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    payload = {
        "name": "Kavita Sen",
        "gender": "female",
        "day": 20,
        "month": 11,
        "year": 1990,
        "hour": 8,
        "minute": 15,
        "second": 0,
        "place": "Delhi, India",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "timezone": 5.5,
        "ayanamsa": "lahiri",
        "language": "en",
    }
    resp = client.post("/api/v1/astrology/dasha", json=payload)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "Kavita Sen"
    assert "current_running_dasha" in data
    assert data["current_running_dasha"]["mahadasha"] != ""
    assert "yogini_dasha" in data
    assert "dasha_sandhi_chidra" in data
    assert "dasha_transit_synergy" in data
    assert len(data["personalized_dasha_phala"]) == 9
    assert len(data["dasha_life_timeline"]) == 9


def test_dasha_calculation_multilingual():
    """Validates Bengali and Hindi localization of Dasha calculation."""
    for lang in ("bn", "hi"):
        payload = KPCalculateRequest(
            name="Test Native",
            gender="female",
            day=1,
            month=1,
            year=1992,
            hour=10,
            minute=0,
            second=0,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            ayanamsa="krishnamurti",
            language=lang,
        )
        res = calculate_advanced_dasha(payload)
        assert res.dasha_sandhi_chidra is not None
        assert res.yogini_dasha is not None
        assert res.dasha_transit_synergy is not None
        assert len(res.personalized_dasha_phala) == 9
        first_phala = res.personalized_dasha_phala[0]
        assert first_phala.career_impact != ""
        assert first_phala.wealth_impact != ""
        assert first_phala.recommended_remedy != ""
        assert len(res.dasha_life_timeline) == 9
        assert res.dasha_life_timeline[0].theme != ""

        # Verify zero raw English leakage in BN/HI verdicts
        combined_text = " ".join(
            [
                res.yogini_dasha.verdict,
                res.dasha_transit_synergy.synergy_verdict,
                " ".join(p.functional_nature for p in res.personalized_dasha_phala),
            ]
        )
        for leaked in ("Yogakaraka", "Favorable Upachaya", "Challenging Dusthana", "Neutral Transit", "Benefic"):
            assert leaked not in combined_text


def test_dasha_bv_raman_target_date_and_extensions():
    """Validates BV Raman support, sidereal reset, target_date, 5th-tier Pran drilldown, and 9 dasha_extensions."""
    base_lahiri = calculate_advanced_dasha(
        KPCalculateRequest(
            name="Target Test",
            gender="male",
            day=15,
            month=8,
            year=1995,
            hour=14,
            minute=30,
            second=0,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            ayanamsa="lahiri",
            language="en",
            target_date="2026-01-15",
        )
    )
    raman_res = calculate_advanced_dasha(
        KPCalculateRequest(
            name="Target Test",
            gender="male",
            day=15,
            month=8,
            year=1995,
            hour=14,
            minute=30,
            second=0,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            ayanamsa="bv_raman",
            language="en",
            target_date="2035-06-15",
        )
    )
    # Subsequent Lahiri call must match baseline exactly (no leaked sidereal mode from BV Raman)
    after_lahiri = calculate_advanced_dasha(
        KPCalculateRequest(
            name="Target Test",
            gender="male",
            day=15,
            month=8,
            year=1995,
            hour=14,
            minute=30,
            second=0,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            ayanamsa="lahiri",
            language="en",
            target_date="2026-01-15",
        )
    )
    assert after_lahiri.current_running_dasha.mahadasha == base_lahiri.current_running_dasha.mahadasha
    assert after_lahiri.current_running_dasha.antardasha == base_lahiri.current_running_dasha.antardasha
    assert after_lahiri.dasha_transit_synergy.md_transit_sign == base_lahiri.dasha_transit_synergy.md_transit_sign

    # Verify target_date updates evaluated_date and dasha_extensions keys
    ext = raman_res.dasha_extensions
    assert ext.get("evaluated_date") == "15-06-2035"
    expected_keys = {
        "evaluated_date",
        "kp_dba_activation",
        "chara_dasha",
        "kalachakra_dasha",
        "ashtottari_dasha",
        "mudda_dasha",
        "lal_kitab_cycle_35",
        "numerology_dasha",
        "bnn_and_medical",
        "dynamic_remedies",
    }
    assert expected_keys.issubset(ext.keys())
    assert len(ext["kp_dba_activation"].get("roles", [])) == 3
    assert ext["kp_dba_activation"].get("rp_verdict") != ""
    assert ext["kp_dba_activation"]["roles"][0].get("sub_lord") != ""
    assert len(ext["kp_dba_activation"].get("events", [])) >= 6
    assert len(ext["chara_dasha"].get("periods", [])) >= 12
    assert len(ext["chara_dasha"].get("karakas", [])) == 7
    assert len(ext["chara_dasha"].get("active_antardashas", [])) == 12
    assert len(ext["kalachakra_dasha"].get("periods", [])) > 0
    assert ext["kalachakra_dasha"].get("gati") != ""
    assert ext["kalachakra_dasha"].get("paramayus") is not None
    assert len(ext["ashtottari_dasha"].get("periods", [])) == 8
    assert ext["ashtottari_dasha"].get("applicability") != ""
    assert ext["kalachakra_dasha"].get("current_md")
    assert ext["ashtottari_dasha"].get("current_md")
    assert len(ext["mudda_dasha"].get("periods", [])) >= 9
    assert len(ext["lal_kitab_cycle_35"].get("sequence", [])) == 9
    assert ext["lal_kitab_cycle_35"].get("md_planet_lk", {}).get("natal_house") is not None
    assert ext["lal_kitab_cycle_35"].get("varshphal_year_no") is not None
    assert ext["numerology_dasha"].get("mulank") is not None
    assert ext["numerology_dasha"].get("md") is not None
    assert ext["numerology_dasha"].get("ad") is not None
    assert ext["numerology_dasha"].get("relationship_band") != ""
    assert len(ext["numerology_dasha"].get("timeline", [])) >= 9
    assert len(ext["bnn_and_medical"].get("medical_organ_watch", [])) == 2
    assert ext["dynamic_remedies"].get("md_beej_mantra") != ""

    # Verify 5th-tier Pran drilldown under each Sookshma
    sookshmas = raman_res.current_running_dasha.sookshma_periods
    assert len(sookshmas) > 0
    assert len(sookshmas[0].sub_periods) > 0


def test_dasha_newborn_birth_pd_sookshma_alignment():
    """Evaluated on birth date, newborn inside birth PD has valid non-shifted Sookshma & Pran spans."""
    res = calculate_advanced_dasha(
        KPCalculateRequest(
            name="Newborn Native",
            gender="female",
            day=10,
            month=5,
            year=2025,
            hour=9,
            minute=20,
            second=0,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            ayanamsa="lahiri",
            language="en",
            target_date="2025-05-10",
        )
    )
    rd = res.current_running_dasha
    assert rd is not None
    assert len(rd.sookshma_periods) >= 1
    assert len(rd.sookshma_periods) <= 9
    assert len(rd.pran_periods) >= 1
    assert len(rd.pran_periods) <= 9



