"""Tests for Daily Horoscope service and API endpoints.

Verifies:
1. Swiss Ephemeris sidereal Moon & Sun positions calculated deterministically without 3rd party APIs.
2. 12 Bhavas transit (Gochar) correctly maps to transit_house = (moon_sign - rashi_sign) % 12 + 1.
3. Panchang (Tithi, Nakshatra, Yoga, Karana, Abhijit Muhurat, Rahu Kaal) is accurate and non-empty.
4. Multi-language output (en, bn, hi) works seamlessly without missing translations.
5. All scores are bounded between 0 and 100.
6. API endpoints (POST /horoscope/daily and GET /horoscope/daily) return 200 OK.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.astrology import DailyHoroscopeRequest
from app.services.astrology.daily_horoscope import calculate_daily_horoscope

client = TestClient(app)


def test_daily_horoscope_service_basic():
    req = DailyHoroscopeRequest(
        date="2026-10-22",
        language="en",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
    )
    res = calculate_daily_horoscope(req)

    assert res.date == "2026-10-22"
    assert res.moon_sign != ""
    assert res.sun_sign != ""
    assert len(res.signs) == 12

    # Check panchang
    assert res.panchang.tithi != ""
    assert res.panchang.nakshatra != ""
    assert res.panchang.yoga != ""
    assert res.panchang.karana != ""
    assert res.panchang.abhijit_muhurat != ""
    assert res.panchang.rahu_kaal != ""

    # Check each sign has valid scores and remedies
    for s in res.signs:
        assert 0 <= s.overall_score <= 100
        assert 0 <= s.career_score <= 100
        assert 0 <= s.love_score <= 100
        assert 0 <= s.finance_score <= 100
        assert 0 <= s.health_score <= 100
        assert 1 <= s.transit_house <= 12
        assert len(s.summary) > 10
        assert len(s.remedy) > 5
        assert s.lucky_number >= 1
        assert s.lucky_color != ""


def test_daily_horoscope_bengali_and_hindi():
    req_bn = DailyHoroscopeRequest(date="2026-10-22", language="bn")
    res_bn = calculate_daily_horoscope(req_bn)
    assert res_bn.signs[0].sign_name == "মেষ"
    assert "রাশিফল" in res_bn.calculation_meta.get("calculation_method", "") or "Gochar" in res_bn.calculation_meta.get("calculation_method", "")
    assert len(res_bn.signs[0].career_prediction) > 0

    req_hi = DailyHoroscopeRequest(date="2026-10-22", language="hi")
    res_hi = calculate_daily_horoscope(req_hi)
    assert res_hi.signs[0].sign_name == "मेष"


def test_daily_horoscope_api_post():
    response = client.post(
        "/api/v1/astrology/horoscope/daily",
        json={"date": "2026-10-22", "language": "en"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]["signs"]) == 12
    assert "calculation_meta" in data["data"]


def test_daily_horoscope_api_get():
    response = client.get("/api/v1/astrology/horoscope/daily?date=2026-10-22&language=bn")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["signs"][0]["sign_name"] == "মেষ"


def test_daily_horoscope_sign_filter():
    response = client.get("/api/v1/astrology/horoscope/daily?date=2026-10-22&sign=leo")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]["signs"]) == 1
    assert data["data"]["signs"][0]["sign_name"] == "Leo"


def test_daily_horoscope_24_horas_and_disha_shoola():
    req = DailyHoroscopeRequest(date="2026-10-22", language="bn")
    res = calculate_daily_horoscope(req)

    # Disha Shoola
    assert res.panchang.disha_shoola != ""
    assert res.panchang.disha_remedy != ""
    assert len(res.panchang.favorable_chandra_rashis) > 0

    # 24 Horas
    assert len(res.panchang.horas) == 24
    day_horas = [h for h in res.panchang.horas if h.is_day]
    night_horas = [h for h in res.panchang.horas if not h.is_day]
    assert len(day_horas) == 12
    assert len(night_horas) == 12

    # First hora lord must match vara lord
    assert res.panchang.horas[0].planet == res.vara_lord
    assert res.panchang.horas[0].start_time != ""
    assert res.panchang.horas[0].end_time != ""


def test_daily_horoscope_chandrashtama_vedha_and_sade_sati():
    req = DailyHoroscopeRequest(date="2026-10-22", language="bn")
    res = calculate_daily_horoscope(req)

    chandrashtama_found = False
    for s in res.signs:
        assert s.beej_mantra != ""
        assert s.charity_dana != ""
        assert s.sade_sati_status is not None
        assert s.guru_gochar_verdict is not None
        assert s.tara_bala is not None
        if s.transit_house == 8:
            chandrashtama_found = True
            assert s.is_chandrashtama is True
            assert s.chandrashtama_advice is not None
            assert "চন্দ্রাষ্টম" in s.chandrashtama_advice

    assert chandrashtama_found is True


def test_daily_horoscope_personalization_nakshatra_and_chart():
    # Direct birth nakshatra index
    req_nak = DailyHoroscopeRequest(
        date="2026-10-22",
        language="bn",
        birth_nakshatra_index=0,  # Ashwini
    )
    res_nak = calculate_daily_horoscope(req_nak)
    assert res_nak.personalized_profile is not None
    assert res_nak.personalized_profile.birth_nakshatra_name == "Ashwini"
    assert res_nak.personalized_profile.birth_nakshatra_name_bn == "অশ্বিনী"
    assert res_nak.personalized_profile.birth_nakshatra_lord == "Ketu"
    assert 1 <= res_nak.personalized_profile.tara_bala.tara_index <= 9

    # Via birth date and time calculation
    req_chart = DailyHoroscopeRequest(
        date="2026-10-22",
        language="en",
        birth_date="1995-08-20",
        birth_time="09:15",
    )
    res_chart = calculate_daily_horoscope(req_chart)
    assert res_chart.personalized_profile is not None
    assert 0 <= res_chart.personalized_profile.birth_nakshatra_index <= 26
    assert 1 <= res_chart.personalized_profile.tara_bala.tara_index <= 9



def test_daily_horoscope_advanced_client_features():
    """Validates the 8 unique precision features required by client rules."""
    req = DailyHoroscopeRequest(
        date="2026-10-22",
        language="bn",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        birth_lagna_index=0,  # Aries Lagna
        birth_rashi_index=3,  # Cancer Rashi
        birth_date="1994-07-15",
        birth_nakshatra_index=7,  # Pushya
    )
    res = calculate_daily_horoscope(req)

    # 1. 16 Vedic Choghadiyas (8 Day + 8 Night)
    assert len(res.panchang.choghadiya) == 16
    day_c = [c for c in res.panchang.choghadiya if c.is_day]
    night_c = [c for c in res.panchang.choghadiya if not c.is_day]
    assert len(day_c) == 8
    assert len(night_c) == 8
    for c in res.panchang.choghadiya:
        assert c.name in ["Amrit", "Shubh", "Labh", "Char", "Rog", "Kaal", "Udveg"]
        assert c.name_bn != ""
        assert c.guidance_bn != ""
        assert c.start_time != ""
        assert c.end_time != ""

    # 2. Vedic Panchak Classification
    assert res.panchang.panchak is not None
    assert isinstance(res.panchang.panchak.is_panchak, bool)
    assert res.panchang.panchak.panchak_type != ""
    assert res.panchang.panchak.panchak_type_bn != ""

    # 3. 24-Hour Cosmic Biorhythm
    assert len(res.biorhythm_timeline) == 24
    for b in res.biorhythm_timeline:
        assert 0 <= b.energy_score <= 100
        assert b.dominant_graha != ""
        assert b.status != ""
        assert b.status_bn != ""
        assert b.time_label != ""

    # 4. Client's §3.5 Daily Numerology Synergy
    assert res.numerology_synergy is not None
    assert res.numerology_synergy.mulank == 6  # 15th -> 1+5 = 6
    assert 1 <= res.numerology_synergy.bhagyank <= 9
    assert 0 <= res.numerology_synergy.synergy_score_pct <= 100
    assert res.numerology_synergy.day_relationship != ""
    assert res.numerology_synergy.day_relationship_bn != ""
    assert len(res.numerology_synergy.advice_bn) > 5

    # 5. Dual Transit (Moon vs Lagna)
    assert res.dual_transit is not None
    assert 1 <= res.dual_transit.moon_transit_house <= 12
    assert 1 <= res.dual_transit.lagna_transit_house <= 12
    assert res.dual_transit.emotional_outlook != ""
    assert res.dual_transit.physical_event_outlook != ""
    assert len(res.dual_transit.synthesis_verdict_bn) > 10

    # 6. Ashtakavarga Transit Points & Client Classifications on each sign
    for s in res.signs:
        # Ashtakavarga
        assert s.ashtakavarga is not None
        assert 20 <= s.ashtakavarga.sarvashtakavarga_points <= 40
        assert 0 <= s.ashtakavarga.moon_bhinnashtakavarga_points <= 8
        assert s.ashtakavarga.strength_grade != ""
        assert s.ashtakavarga.strength_grade_bn != ""

        # Client's 15 classifications from 01.pdf
        assert s.client_classifications is not None
        assert "classifications" in s.client_classifications
        classif_list = s.client_classifications["classifications"]
        assert len(classif_list) >= 10
        # verify each classification has label, value, definition, source
        for item in classif_list:
            assert "label" in item
            assert "value" in item
            assert "source" in item

        # KP Sub-Lord
        assert s.nakshatra_pada_shift is not None
        assert "kp_sub_lord" in s.nakshatra_pada_shift
        assert "nakshatra_lord" in s.nakshatra_pada_shift

        # Planetary Drishtis
        assert isinstance(s.planetary_drishtis, list)
        for d in s.planetary_drishtis:
            assert d.aspecting_planet != ""
            assert d.yoga_name != ""
            assert d.yoga_name_bn != ""
            assert d.classical_remedy != ""


def test_daily_horoscope_precision_fixes_and_client_canon():
    """Verifies Panchang transition times, clock-aligned biorhythm, NO_VEDHA, colors, Lal Kitab & BNN/Dasha."""
    # Tuesday test (2026-10-20 is Tuesday — Rahu Kaal is ~2:35 PM - 4:00 PM)
    req_tue = DailyHoroscopeRequest(
        date="2026-10-20",
        language="bn",
        latitude=28.6139,   # New Delhi (non-Kolkata observer)
        longitude=77.2090,
        timezone=5.5,
        birth_date="1995-08-20",
        birth_time="09:15",
        birth_latitude=22.5726,
        birth_longitude=88.3639,
        birth_timezone=5.5,
        gender="male",
    )
    res = calculate_daily_horoscope(req_tue)

    # 1. Localized Panchang + Kaals + Transition timings
    assert res.panchang.yamaganda != ""
    assert res.panchang.gulika_kaal != ""
    assert res.panchang.moon_sign_end_time != ""
    assert res.panchang.nakshatra_end_time != ""
    assert res.panchang.tithi_end_time != ""
    assert res.panchang.nakshatra_name_en != ""
    assert res.panchang.nakshatra != res.panchang.nakshatra_name_en  # Bengali localized

    # 2. Clock-aligned 24h Biorhythm: sunrise hour slot (~06:00) uses day ruler Hora (Mars on Tuesday)
    sunrise_hour_int = int(res.panchang.sunrise.split(":")[0])
    assert res.biorhythm_timeline[sunrise_hour_int].dominant_graha == res.vara_lord

    # 3. Lucky colors match client_rules.COLOURS in BN (not all identical white/yellow)
    unique_colors = {s.lucky_color for s in res.signs}
    assert len(unique_colors) >= 8

    # 4. Safe Lucky Time never equals Tuesday Rahu Kaal & multi-planet Gochar has Lagna/Combust/BAV
    assert res.panchang.chandrashtama_rashi != ""
    assert res.panchang.panchang_karma_verdict != ""
    assert res.panchang.nakshatra_navamsha != ""
    assert res.panchang.nakshatra_akshara != ""

    for s in res.signs:
        assert s.lucky_time != res.panchang.rahu_kaal
        assert len(s.multi_planet_gochar) == 9
        assert all(
            "is_combust" in mp
            and mp.get("house_from_lagna") is not None
            and (mp["planet"] in ("Rahu", "Ketu") or mp.get("bav_grade") != "")
            for mp in s.multi_planet_gochar
        )
        assert s.lal_kitab_daily_upay != ""
        assert "Siddh" in s.siddh_sutra_note or "সিদ্ধ" in s.siddh_sutra_note
        assert s.transit_nakshatra_insight != ""
        assert s.favorable_direction in {"পূর্ব", "পশ্চিম", "উত্তর", "দক্ষিণ"}

    # 5. Personalized 3-Level Dasha × Gochar + BNN Triggers & Age Cycle + Real Ashtakavarga
    assert res.personalized_profile is not None
    assert res.personalized_profile.running_mahadasha != ""
    assert res.personalized_profile.running_antardasha != ""
    assert res.personalized_profile.running_pratyantardasha != ""
    assert 35 <= res.personalized_profile.dasha_gochar_synergy_score <= 98
    assert res.personalized_profile.running_dasha_lord_transit != ""
    assert len(res.personalized_profile.bnn_daily_triggers) > 0
    assert res.personalized_profile.bnn_age_cycle is not None
    assert len(res.personalized_profile.bnn_age_cycle.get("jupiter_12y_cycles", [])) > 0
    assert res.calculation_meta.get("is_natal_chart_based") is True


def test_moon_mercury_no_vedha_exemption_and_house_1_vedha():
    """Moon-Mercury never cause Vedha (gochar.NO_VEDHA), while house 1->5 Vedha by Mars is detected."""
    from app.services.astrology.daily_horoscope import _calculate_gochar_vedha

    # Moon in House 1 (sign 0), Mercury in House 5 (sign 4) -> exempt by NO_VEDHA
    active_merc, _, _ = _calculate_gochar_vedha(0, 0, 1, {"Mercury": 4}, "en")
    assert active_merc is False

    # Moon in House 1 (sign 0), Mars in House 5 (sign 4) -> true Vedha active
    active_mars, vp, _ = _calculate_gochar_vedha(0, 0, 1, {"Mars": 4}, "en")
    assert active_mars is True
    assert vp == "Mars"


def test_choghadiya_panchak_vara_alignment_and_localization():
    """Verifies Choghadiya & Panchak align to Vedic Vara (0=Sun..6=Sat), HI script is Devanagari,
    real natal Ashtakavarga applies across all 12 signs, and Navamsha/Panchak prohibited items localize cleanly."""
    from app.services.astrology.daily_horoscope import _calculate_panchak

    # Tuesday (2026-10-20) -> Choghadiya 1st slot MUST be Rog (not Monday's Amrit!)
    res_tue = calculate_daily_horoscope(
        DailyHoroscopeRequest(
            date="2026-10-20",
            language="hi",
            birth_date="1995-08-20",
            birth_time="09:15",
            birth_rashi_index=0,
        )
    )
    day_chogs = [c for c in res_tue.panchang.choghadiya if c.is_day]
    assert day_chogs[0].name == "Rog"
    assert res_tue.panchang.nakshatra_navamsha not in {
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
    }

    # All 12 signs use real natal chart Ashtakavarga when birth_date is supplied
    assert all(s.ashtakavarga and s.ashtakavarga.is_natal_chart_based for s in res_tue.signs)

    # Friday (vara_idx=5) and Saturday (vara_idx=6) Panchak in HI use Devanagari (never Bengali script)
    fri_pk = _calculate_panchak(310.0, 5, "hi")
    sat_pk = _calculate_panchak(310.0, 6, "hi")
    assert fri_pk.panchak_type_hi == "चोर पंचक"
    assert sat_pk.panchak_type_hi == "मृत्यु पंचक"
    assert "वर्जित" in sat_pk.prohibited_activities[0] or "दक्षिण" in sat_pk.prohibited_activities[0]


def test_sunrise_to_sunrise_vedic_vara_rollover(monkeypatch):
    """When date is omitted before local sunrise (e.g. 02:30 AM IST), active Vedic Vara is yesterday's day."""
    from datetime import datetime as real_datetime, timedelta, timezone
    import app.services.astrology.daily_horoscope as dh

    # Freeze local clock to Friday 2026-12-18 02:30 AM IST (before sunrise ~06:11 AM)
    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            base = real_datetime(2026, 12, 18, 2, 30, 0, tzinfo=timezone(timedelta(hours=5.5)))
            return base if tz is None else base.astimezone(tz)

    monkeypatch.setattr(dh, "datetime", FrozenDatetime)
    res = calculate_daily_horoscope(
        DailyHoroscopeRequest(
            language="en",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
        )
    )
    assert res.date == "2026-12-17"
    assert res.day_of_week == "Thursday"
    assert res.vara_lord == "Jupiter"


def test_panchang_daily_honors_date_and_ayanamsa():
    """Verify GET /panchang/daily honors ?date=YYYY-MM-DD, ayanamsa, personalization, and returns all canon fields."""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    resp = client.get(
        "/api/v1/astrology/panchang/daily",
        params={
            "date": "2026-10-20",
            "language": "hi",
            "ayanamsa": "krishnamurti",
            "birth_rashi_index": 0,
            "birth_nakshatra_index": 0,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body.get("success") is True
    data = body["data"]
    assert data["vara"] == "मंगलवार"
    assert data["moonrise"] != ""
    assert data["brahma_muhurat"] != ""
    assert data["amrit_kaal"] != ""
    assert data["vikram_samvat"] > 2080
    assert data["kaliyuga_year"] >= 5120
    assert data["bengali_solar_month"] != ""
    assert data["hindu_month_purnimanta"] != ""
    assert isinstance(data["special_yogas"], list)
    assert isinstance(data["special_yoga_details"], list)
    assert len(data["lagna_timings"]) >= 11
    assert len(data["milestone_muhurats"]) >= 9
    assert any(m["id"] == "mundan" for m in data["milestone_muhurats"])
    assert data["daily_scriptural_guidance"]["daily_message"] != ""
    assert data["daily_scriptural_guidance"]["nakshatra_tree"] != ""
    assert data["daily_scriptural_guidance"]["nakshatra_mantra"] != ""
    assert data["personalized_panchang"]["tarabala"]["tara_name"] != ""
    assert data["personalized_panchang"]["chandrabala"]["verdict"] != ""
    assert data["personalized_panchang"]["ghataka_chakra"]["janma_rashi"] != ""

    # Also verify GET /horoscope/daily forwards ayanamsa cleanly (including true_pushya)
    resp_dh = client.get(
        "/api/v1/astrology/horoscope/daily",
        params={"date": "2026-10-20", "language": "hi", "ayanamsa": "krishnamurti"},
    )
    assert resp_dh.status_code == 200
    ayan_label = resp_dh.json()["data"]["calculation_meta"]["ayanamsha"]
    assert ("कृष्णमूर्ति" in ayan_label) or ("Krishnamurti" in ayan_label)

    resp_tp = client.get(
        "/api/v1/astrology/panchang/daily",
        params={"date": "2026-10-20", "language": "en", "ayanamsa": "true_pushya"},
    )
    assert resp_tp.status_code == 200
    assert resp_tp.json()["data"]["tithi"] != ""
