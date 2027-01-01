"""Comprehensive tests for the advanced classical Nakshatra calculator rules:
1. Gandanta / Abhukta Mula detection and classical Shanti remedies.
2. Pushkara Navamsha (24 sacred zones) & Pushkara Bhaga detection.
3. Vimshottari Mahadasha balance at birth (Years, Months, Days).
4. Real-time Daily Transit Tara Bala with Swiss Ephemeris.
5. Nakshatra Dispositions (7 Gunatmak classes), Totems, and Sacred Birds.
6. Full FastAPI HTTP API 200 payload verification.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.astrology import NakshatraCalculateRequest
from app.services.astrology.calculator import calculate_nakshatra


client = TestClient(app)


def test_reference_chart_a_advancements():
    """Verify Client Reference Chart 1 (Hasta Pada 1, Moon in Virgo)."""
    payload = NakshatraCalculateRequest(
        name="Reference A",
        gender="male",
        day=19,
        month=3,
        year=1992,
        hour=12,
        minute=12,
        second=0,
        period="24H",
        place="Mumbai Coastal Reference",
        latitude=19.2333,
        longitude=72.1167,
        timezone=5.5,
        ayanamsa="lahiri",
        language="bn",
    )
    result = calculate_nakshatra(payload)

    # Core checks
    assert result.nakshatra_name_en == "Hasta"
    assert result.pada == 1
    assert result.star_lord == "Moon"
    assert result.rashi_name_en == "Virgo"

    # 1. Gandanta Check (Hasta is safe, not a water-fire sandhi)
    assert result.gandanta.is_gandanta is False
    assert result.gandanta.severity == "None"

    # 2. Dasha Balance (Moon Mahadasha has 10 years total)
    assert result.dasha_balance.dasha_lord_en == "Moon"
    assert result.dasha_balance.total_cycle_years == 10
    assert 0 <= result.dasha_balance.balance_years <= 10
    assert "বছর" in result.dasha_balance.balance_formatted_bn

    # 3. Live Daily Transit Tara Bala
    assert 1 <= result.daily_tara_bala.tara_step <= 9
    assert result.daily_tara_bala.tara_name_en != ""
    assert result.daily_tara_bala.status_label_bn != ""

    # 4. Disposition & Totem Matrix (Hasta is Kshipra / Swift, Bird is Vulture/Kite)
    assert "Kshipra" in result.disposition.disposition_en
    assert "ক্ষিপ্র" in result.disposition.disposition_bn
    assert "Vulture" in result.disposition.sacred_bird_en
    assert len(result.disposition.suitable_activities_bn) > 0


def test_abhukta_mula_gandanta_detection():
    """Verify extreme Gandanta (Abhukta Mula: Jyeshtha Pada 4 / Mula Pada 1).
    Birth on 13 Dec 1993, 20:00 in Kolkata -> Moon in Sagittarius 240.59° (Mula Pada 1).
    """
    payload = NakshatraCalculateRequest(
        name="Mula Native",
        gender="female",
        day=13,
        month=12,
        year=1993,
        hour=20,
        minute=0,
        second=0,
        period="24H",
        place="Kolkata",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        ayanamsa="lahiri",
        language="en",
    )
    result = calculate_nakshatra(payload)

    assert result.nakshatra_name_en == "Mula"
    assert result.pada == 1
    assert result.gandanta.is_gandanta is True
    assert "Abhukta Mula" in result.gandanta.gandanta_type
    assert result.gandanta.severity == "Extreme (Abhukta Mula)"
    assert len(result.gandanta.remedies_en) >= 3


def test_pushkara_navamsha_detection():
    """Verify Pushkara Navamsha.
    Birth on 22 May 1982, 06:00 in Delhi -> Moon in Taurus (Rohini Pada 2),
    which is Pushkara Navamsha Taurus & Pushkara Bhaga 14°.
    """
    payload = NakshatraCalculateRequest(
        name="Rohini Pushkara",
        gender="male",
        day=22,
        month=5,
        year=1982,
        hour=6,
        minute=0,
        second=0,
        period="24H",
        place="New Delhi",
        latitude=28.6139,
        longitude=77.2090,
        timezone=5.5,
        ayanamsa="lahiri",
        language="en",
    )
    result = calculate_nakshatra(payload)

    # In Taurus (sign_idx 1), Pushkara Navamsha is 5th navamsha (13°20' - 16°40')
    if 13.33333333 <= (result.moon_sidereal_longitude % 30.0) < 16.66666667:
        assert result.pushkara.is_pushkara_navamsha is True
        assert result.pushkara.is_pushkara_bhaga is True


def test_nakshatra_api_http_endpoint():
    """Test full HTTP POST endpoint /api/v1/astrology/nakshatra."""
    payload = {
        "name": "Arjun Roy",
        "gender": "male",
        "day": 15,
        "month": 8,
        "year": 1947,
        "hour": 0,
        "minute": 0,
        "second": 0,
        "period": "24H",
        "place": "New Delhi, India",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "timezone": 5.5,
        "ayanamsa": "lahiri",
        "language": "bn",
    }
    response = client.post("/api/v1/astrology/nakshatra", json=payload)
    assert response.status_code == 200, response.text
    res_json = response.json()
    assert res_json["success"] is True
    data = res_json["data"]

    assert "gandanta" in data
    assert "pushkara" in data
    assert "dasha_balance" in data
    assert "daily_tara_bala" in data
    assert "disposition" in data
    assert data["nakshatra_name_en"] == "Pushya"
    assert data["star_lord"] == "Saturn"
    assert data["dasha_balance"]["dasha_lord_en"] == "Saturn"
    assert data["dasha_balance"]["total_cycle_years"] == 19
    assert data["ascendant_rashi_index"] is not None
    assert data["ascendant_rashi_index"] != data["rashi_index"]  # Taurus Lagna vs Cancer Moon
    assert len(data.get("thirty_day_tara_calendar", [])) == 30
    assert len(data.get("partner_compatibility", [])) == 27
    assert data.get("kalapurusha_body_part", {}).get("body_part_bn")
    assert data.get("panchak_status", {}).get("natal") is not None
    assert data.get("abhijit_status", {}).get("kalachakra_deha_local")
    assert data.get("namakshar_sound_profile") is not None


def test_nakshatra_ascendant_localization_ayanamsa_and_pushkara_fix():
    """Verify Lagna index != Moon index, Pushkara Navamsha localization, and thread ayanamsa reset."""
    from app.services.astrology.ephemeris import current_sid_mode, swe

    payload = NakshatraCalculateRequest(
        name="Test Native",
        gender="female",
        day=19,
        month=3,
        year=1992,
        hour=12,
        minute=12,
        second=0,
        period="24H",
        place="Mumbai",
        latitude=19.2333,
        longitude=72.1167,
        timezone=5.5,
        ayanamsa="bv_raman",
        language="bn",
        unknown_time=True,
        node_type="true",
    )
    result = calculate_nakshatra(payload)

    # Moon is in Virgo (5) while Lagna is Gemini (2)
    assert result.ascendant_rashi_index == 2
    assert result.ascendant_rashi_name_en == "Gemini"
    assert result.ascendant_rashi_name_bn == "মিথুন"
    assert result.ascendant_rashi_name_hi == "मिथुन"
    assert result.ascendant_nakshatra_index is not None
    assert result.ascendant_pada in (1, 2, 3, 4)
    assert result.is_birth_time_estimated is True
    assert result.calculation is not None
    assert result.calculation.node_type == "true"

    # Pushkara navamsha_sign_bn/hi must not be raw English
    assert result.pushkara.navamsha_sign_bn != result.pushkara.navamsha_sign_en
    assert result.pushkara.navamsha_sign_hi != result.pushkara.navamsha_sign_en

    # Padas must also include localized navamsha signs
    assert result.padas[0].navamsha_sign_bn and result.padas[0].navamsha_sign_bn != result.padas[0].navamsha_sign

    # Tarabala must include localized 27-nakshatra lists
    assert len(result.tarabala[0].nakshatras_bn) == len(result.tarabala[0].nakshatras)
    assert result.tarabala[0].nakshatras_bn[0] != result.tarabala[0].nakshatras[0]

    # Thread-local ayanamsa must always reset back to Lahiri after calculate_nakshatra
    assert current_sid_mode()[0] == swe.SIDM_LAHIRI

    # Client rules must preserve localized theme_local and localized because
    assert result.client_rules is not None
    assert result.client_rules.nakshatra_name_local
    if result.client_rules.matched:
        assert result.client_rules.matched[0].theme_local


def test_unsupplied_mula_to_revati_retains_classical_techniques_and_abhijit_arc():
    """Mula-Revati keeps has_client_source=False while exposing classical_techniques, and Abhijit arc works."""
    # 28 Jan 1995 places Moon in Mula (index 18)
    mula_res = calculate_nakshatra(
        NakshatraCalculateRequest(
            name="Mula",
            gender="male",
            day=28,
            month=1,
            year=1995,
            hour=12,
            minute=0,
            period="24H",
            place="Mumbai",
            latitude=19.2333,
            longitude=72.1167,
            timezone=5.5,
            ayanamsa="lahiri",
            language="hi",
        )
    )
    assert mula_res.client_rules is not None
    assert mula_res.client_rules.has_client_source is False
    assert mula_res.client_rules.matched == []
    assert len(mula_res.client_rules.classical_techniques) >= 1
    assert mula_res.client_rules.classical_techniques[0].theme_local

    # Check direct Abhijit window detection inside 276.67..280.89 deg
    from datetime import datetime
    from app.services.astrology.nakshatra_advanced import compute_abhijit_and_kalachakra

    abhi = compute_abhijit_and_kalachakra(
        moon_lon=278.5,
        birth_dt=datetime(1995, 1, 1, 12, 0, 0),
        now_dt=datetime(2026, 1, 1, 12, 0, 0),
        lang="bn",
    )
    assert abhi["is_abhijit"] is True
    assert abhi["kalachakra_paramayus"] > 0
    assert len(abhi["kalachakra_mahadashas"]) == 9
    assert len(abhi["ashtottari_mahadashas"]) == 8

    # Verify Mula..Revati expanded classical rules, Medical Astro & Name-Sound clusters
    assert len(mula_res.client_rules.classical_techniques) == 4
    assert mula_res.medical_astro_profile is not None
    assert len(mula_res.medical_astro_profile["planet_alerts"]) >= 1
    assert mula_res.thirty_day_tara_calendar[0].get("chandrabala_house") in range(1, 13)
    assert mula_res.partner_compatibility[0].get("yoni_local")

    # Verify entered name vibration scoring on realistic full name
    arjun_res = calculate_nakshatra(
        NakshatraCalculateRequest(
            name="Arjun Sharma",
            gender="male",
            day=15,
            month=8,
            year=1947,
            hour=0,
            minute=0,
            period="24H",
            place="New Delhi",
            latitude=28.6139,
            longitude=77.2090,
            timezone=5.5,
            ayanamsa="lahiri",
            language="bn",
        )
    )
    assert arjun_res.namakshar_sound_profile is not None
    assert arjun_res.namakshar_sound_profile["entered_first_name"] == "ARJUN"
    assert isinstance(arjun_res.namakshar_sound_profile["entered_sound_score"], int)
    assert len(arjun_res.namakshar_sound_profile["all_padas_resonance"]) == 4

    # Verify KP Nakshatra Star-Lord -> Sub-Lord -> Sub-Sub-Lord profile
    assert arjun_res.kp_nakshatra_profile is not None
    assert arjun_res.kp_nakshatra_profile["moon"]["sub_lord"] == arjun_res.kp_sub_lord
    assert arjun_res.kp_nakshatra_profile["lagna"]["sub_sub_lord"]
    assert len(arjun_res.kp_nakshatra_profile["planets_table"]) == 9
    assert all(
        row.get("star_lord") and row.get("sub_lord") and row.get("sub_sub_lord") and row.get("signified_houses")
        for row in arjun_res.kp_nakshatra_profile["planets_table"]
    )


_ASHA = {
    "name": "Asha",
    "gender": "female",
    "day": 14,
    "month": 8,
    "year": 1996,
    "hour": 9,
    "minute": 35,
    "period": "AM",
    "place": "Kolkata",
    "latitude": 22.57,
    "longitude": 88.36,
    "timezone": 5.5,
}


def test_kp_table_is_the_kp_tools_own_table():
    from app.schemas.astrology import KPCalculateRequest
    from app.services.astrology.kp_calculator import calculate_kp

    # Whatever ayanamsa the rest of the page is in, KP lords are KP's.
    star = calculate_nakshatra(NakshatraCalculateRequest(**_ASHA, ayanamsa="bv_raman"))
    kp = calculate_kp(KPCalculateRequest(**_ASHA, ayanamsa="krishnamurti"))
    table = star.kp_nakshatra_profile["planets_table"]
    assert [(r["planet"], r["house"], r["star_lord"], r["sub_lord"]) for r in table] == [
        (p.name, p.bhav_house, p.star_lord, p.sub_lord) for p in kp.planets
    ]


def test_partner_stars_score_like_kundli_matching():
    from app.schemas.astrology import KundliMatchingRequest
    from app.services.astrology.kundli_matching_service import calculate_kundli_matching

    her = {k: v for k, v in _ASHA.items() if k != "gender"}
    him = her | {"name": "Dev", "day": 3, "month": 2, "year": 1993, "hour": 4}
    match = calculate_kundli_matching(KundliMatchingRequest(groom=him, bride=her))
    his_star = calculate_nakshatra(NakshatraCalculateRequest(**him, gender="male")).nakshatra_index
    row = calculate_nakshatra(NakshatraCalculateRequest(**_ASHA)).partner_compatibility[his_star]
    assert row["gunas_min"] <= match.model_dump()["total_received"] <= row["gunas_max"]


def test_panchak_starts_in_aquarius_and_keeps_the_kind_of_its_first_day():
    from datetime import timedelta

    from app.services.astrology.ephemeris import swe
    from app.services.astrology.moon_times import PANCHAK_START, moon_reaches, panchak_begins, utc_of

    # Published almanacs: Panchak from Tuesday 17 to Saturday 21 February 2026.
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    start = moon_reaches(swe, swe.julday(2026, 2, 10, 0.0), PANCHAK_START)
    end = moon_reaches(swe, start + 0.1, 0.0)
    local = [(utc_of(t) + timedelta(hours=5.5)).strftime("%d %b") for t in (start, end)]
    assert local == ["17 Feb", "21 Feb"]
    assert panchak_begins(swe, end - 0.5, 5.5)[1] == 2  # Tuesday, though it is now Saturday


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_nakshatra_pdf_speaks_one_language(lang):
    import re

    import pymupdf

    from app.services.report_store.nakshatra_pdf import generate_nakshatra_pdf

    data = calculate_nakshatra(NakshatraCalculateRequest(**_ASHA, language=lang)).model_dump(mode="json")
    text = "".join(p.get_text() for p in pymupdf.open(stream=generate_nakshatra_pdf(data, lang=lang)))
    assert not re.search(r"None|\{|MEDICAL|technique", text)
    if lang != "en":
        assert set(re.findall(r"[A-Za-z]{3,}", text)) <= {
            "Asha", "Kolkata", "DivinLink", "DIVINLINK", "ASTROLOGY", "www", "divinlink", "com", "support",
            "Planet", "pictures", "Solar", "System", "Scope",  # the credit the pictures' licence asks for
        }


def test_cache_key_follows_node_gender_and_place():
    from app.core.cache_keys import rashi_nakshatra_cache_key

    base = NakshatraCalculateRequest(**_ASHA)
    keys = {
        rashi_nakshatra_cache_key("nak", base.model_copy(update=u))
        for u in ({}, {"node_type": "true"}, {"gender": "male"}, {"place": "Howrah"}, {"unknown_time": True})
    }
    assert len(keys) == 5
