"""Comprehensive test suite for Advanced Dasha Calculator."""

import re
from datetime import datetime, timedelta
from itertools import pairwise

import pymupdf
import pytest

from app.schemas.astrology import KPCalculateRequest
from app.services.astrology.dasha_calculator import calculate_advanced_dasha
from app.services.report_store.dasha_pdf import generate_dasha_pdf, span_text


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





def _birth(**changes) -> KPCalculateRequest:
    base = {
        "name": "Test Person",
        "gender": "female",
        "day": 14,
        "month": 5,
        "year": 1998,
        "hour": 10,
        "minute": 30,
        "second": 0,
        "period": "AM",
        "place": "Kolkata, India",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "timezone": 5.5,
        "ayanamsa": "lahiri",
        "language": "en",
        "target_date": "2026-12-26",
    }
    return KPCalculateRequest(**{**base, **changes})


def test_periods_are_on_the_birth_places_clock():
    """The first period starts at the birth time itself, not at that moment in UTC."""
    india = calculate_advanced_dasha(_birth())
    assert (india.dashas[0].start_date, india.dashas[0].start_time) == ("14-05-1998", "10:30")
    assert india.timezone_name == "Asia/Kolkata"

    york = calculate_advanced_dasha(
        _birth(place="New York, USA", latitude=40.7128, longitude=-74.006, timezone=-4.0)
    )
    assert (york.dashas[0].start_date, york.dashas[0].start_time) == ("14-05-1998", "10:30")


def test_running_instants_nest_and_hold_the_moment():
    running = calculate_advanced_dasha(_birth()).current_running_dasha
    spans = [
        (getattr(running, f"{k}_start_at"), getattr(running, f"{k}_end_at"))
        for k in ("md", "ad", "pd", "sd", "pran")
    ]
    parsed = [(datetime.fromisoformat(a), datetime.fromisoformat(b)) for a, b in spans]
    for (outer_a, outer_b), (inner_a, inner_b) in pairwise(parsed):
        assert outer_a <= inner_a < inner_b <= outer_b + timedelta(seconds=1)


def test_sandhi_tells_a_fresh_change_from_a_coming_one():
    start = datetime.strptime(calculate_advanced_dasha(_birth()).dashas[3].start_date, "%d-%m-%Y")
    fresh = calculate_advanced_dasha(
        _birth(target_date=(start + timedelta(days=30)).strftime("%Y-%m-%d"))
    ).dasha_sandhi_chidra
    assert fresh.sandhi_phase == "fresh" and 28 <= fresh.days_since_transition <= 31
    coming = calculate_advanced_dasha(
        _birth(target_date=(start - timedelta(days=30)).strftime("%Y-%m-%d"))
    ).dasha_sandhi_chidra
    assert coming.sandhi_phase == "approaching" and 28 <= coming.days_to_transition <= 32
    # The last Antardasha of a Mahadasha is its Chidra period.
    assert coming.is_in_chidra_dasha
    far = calculate_advanced_dasha(
        _birth(target_date=(start + timedelta(days=700)).strftime("%Y-%m-%d"))
    ).dasha_sandhi_chidra
    assert far.sandhi_phase == "" and not far.is_in_dasha_sandhi


def test_mudda_year_starts_at_the_solar_return():
    mudda = calculate_advanced_dasha(_birth()).dasha_extensions["mudda_dasha"]
    assert mudda["year_start"] == mudda["periods"][0]["start_date"]
    assert mudda["year_start"][:5] in ("13-05", "14-05", "15-05")
    assert mudda["year_end"] == mudda["periods"][-1]["end_date"]


@pytest.mark.parametrize("lang", ["bn", "hi"])
def test_readings_have_no_english_in_indian_languages(lang):
    res = calculate_advanced_dasha(_birth(language=lang))
    texts = [res.yogini_dasha.verdict, res.dasha_transit_synergy.synergy_verdict]
    texts += [res.dasha_sandhi_chidra.sandhi_message, *res.dasha_sandhi_chidra.precautions]
    for md in res.dashas:
        i = md.insight
        texts += [i.overview, i.career_and_wealth, i.lucky_day, i.lucky_color, i.deity]
        texts += [i.beej_mantra, i.gayatri_mantra]
        texts += [*i.favorable_actions, *i.cautions_and_pitfalls, *i.remedies]
    for p in res.personalized_dasha_phala:
        texts += [p.overall_impact, p.career_impact, p.wealth_impact, p.relationship_impact]
        texts += [p.health_impact, p.gemstone_warning, p.recommended_remedy]
    assert not [t for t in texts if re.search("[A-Za-z]{2,}", t or "")]


def test_a_gem_is_advised_only_for_a_strong_helpful_planet():
    for p in calculate_advanced_dasha(_birth()).personalized_dasha_phala:
        if not p.gemstone_warning.startswith("Caution"):
            assert p.house_placed not in (6, 8, 12) and p.dignity != "Debilitated"


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_dasha_pdf_holds_every_system_in_the_readers_language(lang):
    data = calculate_advanced_dasha(_birth(language=lang)).model_dump(mode="json")
    pdf = generate_dasha_pdf(data, subject_name="A", lang=lang)
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        text = "\n".join(page.get_text() for page in doc)
        assert len(doc) >= 6
    if lang == "en":
        for title in ("Yogini", "Jaimini Chara", "Kalachakra", "Ashtottari", "Mudda"):
            assert f"{title} Dasha" in text
    else:
        known = {"DIVINLINK", "DASHA", "ASTROLOGY", "DivinLink", "Kolkata", "India"}
        known |= {"www", "divinlink", "com", "support"}
        # The planet pictures' credit, which their licence asks for.
        known |= {"Planet", "pictures", "Solar", "System", "Scope", "CC", "BY"}
        assert not set(re.findall("[A-Za-z]{2,}", text)) - known


def test_dasha_pdf_survives_a_thin_payload():
    assert generate_dasha_pdf({}, lang="bn").startswith(b"%PDF")


def test_span_text_reads_minutes_after_hours():
    assert span_text("11 H 44 M", "en") == "11 hours 44 minutes"
    assert span_text("1 Y 0 M 24 D", "en") == "1 year 24 days"
    assert span_text("16 Years", "bn") == "16 বছর"
    assert span_text("23 Hours", "hi") == "23 घंटे"
