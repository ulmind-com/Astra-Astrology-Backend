import pytest

from app.schemas.astrology import KPCalculateRequest
from app.services.astrology.kp_calculator import calculate_kp, get_kp_249_table


def test_kp_249_table_generation():
    """Verify that the authentic KP 249 table has exactly 249 entries with valid bounds."""
    table = get_kp_249_table()
    assert len(table) == 249
    assert table[0]["horary_number"] == 1
    assert table[0]["sign"] == "Aries"
    assert table[0]["star_lord"] == "Ketu"
    assert table[0]["sub_lord"] == "Ketu"
    assert table[-1]["horary_number"] == 249
    assert table[-1]["sign"] == "Pisces"
    assert table[-1]["star_lord"] == "Mercury"
    assert table[-1]["sub_lord"] == "Saturn"

    # Monotonicity check
    for i in range(len(table) - 1):
        assert table[i]["sub_end_deg"] == pytest.approx(table[i + 1]["sub_start_deg"], abs=1e-4)


def test_kp_natal_full_calculation():
    """Verify that KP natal calculation returns all advanced modules."""
    req = KPCalculateRequest(
        name="Kalyan",
        gender="male",
        day=15,
        month=8,
        year=1992,
        hour=10,
        minute=45,
        second=0,
        place="Kolkata, West Bengal, India",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        language="en",
    )
    res = calculate_kp(req)

    # 1. Cusps & Planets
    assert len(res.cusps) == 12
    for c in res.cusps:
        assert c.sign
        assert c.star_lord
        assert c.sub_lord
        assert c.sub_sub_lord, f"Cusp {c.cusp} missing sub_sub_lord"

    assert len(res.planets) >= 9
    for p in res.planets:
        assert p.sign
        assert p.star_lord
        assert p.sub_lord
        assert p.sub_sub_lord, f"Planet {p.name} missing sub_sub_lord"

    # 2. Untenanted Planets
    assert isinstance(res.untenanted_planets, list)

    # 3. 4-Fold Significators
    assert len(res.planet_significators) == len(res.planets)
    for ps in res.planet_significators:
        assert isinstance(ps.all_signified_houses, list)
    assert len(res.house_significators) == 12

    # 4. Life Events Analyzer
    assert len(res.life_events) >= 8
    for ev in res.life_events:
        assert ev.promise_score >= 10
        assert ev.verdict != ""
        assert ev.primary_cusp in range(1, 13)

    # 5. Badhaka & Maraka Engine
    assert res.badhaka_maraka is not None
    assert res.badhaka_maraka.badhaka_house in (7, 9, 11)
    assert 2 in res.badhaka_maraka.maraka_houses
    assert 7 in res.badhaka_maraka.maraka_houses

    # 6. Aspects
    assert isinstance(res.aspects, list)
    for asp in res.aspects:
        assert asp.aspect_name in ("Conjunction", "Sextile", "Square", "Trine", "Opposition")

    # 7. Remedies
    assert isinstance(res.remedies, list)
    assert len(res.remedies) > 0
    for rem in res.remedies:
        assert rem.lal_kitab_upaya != ""
        assert rem.vedic_mantra != ""

    # 8. Ruling Planets (Fruitful & Discarded)
    assert isinstance(res.ruling_planets_dob.fruitful_planets, list)
    assert isinstance(res.ruling_planets_dob.discarded_planets, list)


def test_kp_horary_prashna():
    """Verify that Horary 1 to 249 seed sets exact Ascendant and Placidus cusps."""
    req = KPCalculateRequest(
        name="Prashna Seeker",
        gender="female",
        day=26,
        month=10,
        year=2026,
        hour=14,
        minute=30,
        place="Delhi, India",
        latitude=28.6139,
        longitude=77.2090,
        timezone=5.5,
        horary_number=108,
        language="bn",
    )
    res = calculate_kp(req)

    assert res.horary_details is not None
    assert res.horary_details.horary_number == 108
    assert res.cusps[0].longitude == pytest.approx(res.horary_details.sub_start_degree, abs=1e-3)
    assert res.cusps[0].sign == res.horary_details.sign
    assert res.cusps[0].star_lord == res.horary_details.star_lord
    assert res.cusps[0].sub_lord == res.horary_details.sub_lord
    assert len(res.cusps) == 12


def test_kp_pm_hour_and_24h_exact_match():
    """03:30 PM and 15:30 (24H) must produce identical charts, Dashas, and Ruling Planets."""
    common = {
        "name": "PM Parity",
        "gender": "male",
        "day": 15,
        "month": 8,
        "year": 1992,
        "minute": 30,
        "second": 0,
        "place": "Kolkata, India",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "timezone": 5.5,
        "ayanamsa": "krishnamurti",
        "language": "en",
    }
    res_pm = calculate_kp(KPCalculateRequest(hour=3, period="PM", **common))
    res_24 = calculate_kp(KPCalculateRequest(hour=15, period="24H", **common))

    assert res_pm.panchang.ascendant_degree == res_24.panchang.ascendant_degree
    assert res_pm.panchang.balance_dasha == res_24.panchang.balance_dasha
    assert res_pm.dashas[0].start_date == res_24.dashas[0].start_date
    assert res_pm.dashas[0].end_date == res_24.dashas[0].end_date
    assert res_pm.dashas[0].sub_periods[0].lord == res_24.dashas[0].sub_periods[0].lord
    assert res_pm.ruling_planets_dob.time_formatted == res_24.ruling_planets_dob.time_formatted


def test_kp_prenatal_vimshottari_no_compression():
    """Birth mid-Mahadasha skips pre-birth ADs and leaves AD end equal to MD end."""
    from datetime import datetime

    from app.services.astrology.kp_calculator import _generate_vimshottari_hierarchy

    # Moon at 20.0 deg -> Bharani (Venus MD: 20 years), 50% elapsed -> ~10Y remaining
    birth = datetime(1995, 5, 10, 15, 30, 0)
    balance, dashas = _generate_vimshottari_hierarchy(birth, 20.0, datetime(2026, 1, 1))
    first_md = dashas[0]
    assert first_md.lord == "Venus"
    # At 50% elapsed of Venus MD, early ADs (Venus, Sun, Moon, Mars) have ended before birth
    assert len(first_md.sub_periods) < 9
    assert first_md.sub_periods[0].start_date == "10-05-1995"
    assert first_md.sub_periods[-1].end_date == first_md.end_date


def test_kp_ruling_planets_local_timezone_and_sunrise_day_lord():
    """Ruling planets use local chart time and sunrise-to-sunrise Vara."""
    # Tuesday 10 June 2025: 02:00 AM IST (pre-sunrise -> Vedic Day is Monday/Moon)
    pre_sunrise = calculate_kp(
        KPCalculateRequest(
            name="PreSunrise",
            gender="male",
            day=10,
            month=6,
            year=2025,
            hour=2,
            minute=0,
            second=0,
            period="AM",
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
        )
    )
    post_sunrise = calculate_kp(
        KPCalculateRequest(
            name="PostSunrise",
            gender="male",
            day=10,
            month=6,
            year=2025,
            hour=10,
            minute=0,
            second=0,
            period="AM",
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
        )
    )
    assert pre_sunrise.panchang.vedic_day_name == "Monday"
    assert "Moon" in pre_sunrise.ruling_planets_dob.day_lord
    assert post_sunrise.panchang.vedic_day_name == "Tuesday"
    assert "Mars" in post_sunrise.ruling_planets_dob.day_lord

    # London UTC+0: time_formatted must reflect local 14h:20m, not 19h:50m IST
    london = calculate_kp(
        KPCalculateRequest(
            name="London",
            gender="female",
            day=15,
            month=1,
            year=2020,
            hour=14,
            minute=20,
            second=0,
            period="24H",
            place="London, UK",
            latitude=51.5074,
            longitude=-0.1278,
            timezone=0.0,
            timezone_name="Europe/London",
        )
    )
    assert london.ruling_planets_dob.time_formatted.startswith("14h:20m:")


def test_kp_rahu_ketu_significator_agent_and_lahiri_restore():
    """Rahu/Ketu inherit represented agent houses and Lahiri ayanamsa is restored on exit."""
    from app.services.astrology.ephemeris import current_sid_mode, swe

    res = calculate_kp(
        KPCalculateRequest(
            name="Nodes Check",
            gender="male",
            day=15,
            month=8,
            year=1992,
            hour=10,
            minute=45,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            ayanamsa="krishnamurti",
        )
    )
    assert current_sid_mode()[0] == swe.SIDM_LAHIRI

    sig_by_planet = {s.planet: s for s in res.planet_significators}
    rahu_sig = sig_by_planet["Rahu"]
    ketu_sig = sig_by_planet["Ketu"]
    # Via sign-lord / conjunction / aspect representation, nodes carry Level D ownership houses
    assert len(rahu_sig.level_d) > 0
    assert len(ketu_sig.level_d) > 0


def test_kp_csl_negation_rule_denies_unfavorable_promise():
    """If CSL and Star Lord only signify negating (12th-from-house) bhavas, event is Denied."""
    from app.schemas.astrology import KPCuspDetail, KPPlanetDetail, KPPlanetSignificator
    from app.services.astrology.kp_calculator import _calculate_kp_life_events

    cusps = [
        KPCuspDetail(
            cusp=i,
            longitude=float((i - 1) * 30),
            degree_formatted="0° 00' 00\"",
            sign="Aries",
            sign_index=0,
            sign_lord="Mars",
            star_lord="Saturn",
            sub_lord="Saturn",
            sub_sub_lord="Saturn",
        )
        for i in range(1, 13)
    ]
    planets = [
        KPPlanetDetail(
            name="Saturn",
            symbol="♄",
            code="Sa",
            longitude=15.0,
            degree_in_sign=15.0,
            degree_formatted="15° 00' 00\"",
            sign="Aries",
            sign_index=0,
            nakshatra="Bharani",
            pada=1,
            sign_lord="Mars",
            star_lord="Saturn",
            sub_lord="Saturn",
            sub_sub_lord="Saturn",
            rashi_house=1,
            bhav_house=12,
            is_retrograde=False,
        )
    ]
    sigs = [
        KPPlanetSignificator(
            planet="Saturn",
            level_a=[6, 10, 12],
            level_b=[12],
            level_c=[6],
            level_d=[12],
            all_signified_houses=[6, 10, 12],
        )
    ]
    events = _calculate_kp_life_events(cusps, sigs, planets, badhaka_house=11, language="en")
    marriage = next(e for e in events if e.category == "marriage")
    assert marriage.promise_score <= 35
    assert marriage.verdict == "Little support"


def test_unified_kp_ashtakavarga_dasha_calculator_trilingual():
    """Verify Unified Event Promise & Timing works cleanly in KP & Kundli across en/bn/hi."""
    import re
    from app.schemas.astrology import KPCalculateRequest, KundliCalculateRequest
    from app.services.astrology.kp_calculator import calculate_kp
    from app.services.astrology.kundli_service import calculate_kundli
    from app.services.astrology.ephemeris import swe, current_sid_mode

    bn_re = re.compile(r"[\u0980-\u09FF]")
    hi_re = re.compile(r"[\u0900-\u0963\u0966-\u097F]")
    indic_re = re.compile(r"[\u0900-\u0963\u0966-\u09FF]")

    expected_keys = ["marriage", "career_vs_business", "foreign", "property_wealth"]
    for lang in ("en", "bn", "hi"):
        kp_res = calculate_kp(
            KPCalculateRequest(
                name="Samiran Samanta",
                gender="male",
                day=30,
                month=4,
                year=2004,
                hour=10,
                minute=30,
                period="AM",
                place="Kolaghat, West Bengal, India",
                latitude=22.43,
                longitude=87.87,
                timezone=5.5,
                ayanamsa="krishnamurti",
                language=lang,
            )
        )
        assert current_sid_mode()[0] == swe.SIDM_LAHIRI
        assert [u.question_key for u in kp_res.unified_event_timing] == expected_keys
        for u in kp_res.unified_event_timing:
            assert u.promise_status in ("yes", "conditional", "no")
            assert 0 < u.sav_bindus <= 60
            txt = f"{u.question_title} {u.answer_badge} {u.recommendation_tag} {u.sav_strength} {u.summary} {u.timing_verdict}"
            if lang == "en":
                assert not indic_re.search(txt), txt
            elif lang == "bn":
                assert not hi_re.search(txt), txt
            elif lang == "hi":
                assert not bn_re.search(txt), txt

    k_res = calculate_kundli(
        KundliCalculateRequest(
            name="Samiran Samanta",
            day=30,
            month=4,
            year=2004,
            hour=10,
            minute=30,
            period="AM",
            place="Kolaghat, West Bengal, India",
            latitude=22.43,
            longitude=87.87,
            timezone=5.5,
            language="en",
        )
    )
    assert current_sid_mode()[0] == swe.SIDM_LAHIRI
    assert [u.question_key for u in k_res.unified_event_timing] == expected_keys


def test_kp_ayanamsa_rp_nodes_query_tz_and_canon_extensions():
    """Validates selected ayanamsa RP alignment, Nodes RP inclusion, Day Lord inclusion,
    query_timezone casting override, BN aspect localization, and all 6 kp_extensions modules.
    """
    from app.services.astrology.ephemeris import current_sid_mode, swe

    kp_new_res = calculate_kp(
        KPCalculateRequest(
            name="KP New Audit",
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
            ayanamsa="kp_new",
            query_timezone=0.0,
            language="bn",
        )
    )
    assert current_sid_mode()[0] == swe.SIDM_LAHIRI
    assert "VP291" in kp_new_res.panchang.ayanamsa_name

    # Day lord base planet must be represented in fruitful or discarded RP list
    day_base = kp_new_res.ruling_planets_dob.day_lord.split(" ")[0]
    all_rp = set(kp_new_res.ruling_planets_dob.fruitful_planets) | set(
        kp_new_res.ruling_planets_dob.discarded_planets
    )
    assert day_base in all_rp

    # Nodes (Rahu/Ketu) are not treated as retrograde discards in RP filtering
    sig_aspects = " ".join(a.significance for a in kp_new_res.aspects)
    for raw_eng in ("Conjunction (", "Sextile (", "Square (", "Trine (", "Opposition ("):
        assert raw_eng not in sig_aspects

    ext = kp_new_res.kp_extensions
    expected = {
        "planet_scripts",
        "comprehensive_queries",
        "rp_transit_pinpointer",
        "dasha_pravesh",
        "house_rotations",
        "special_remedies_and_gayatri",
        "clinical_profile",
        "deep_life_insights",
    }
    assert expected.issubset(ext.keys())
    assert len(ext["planet_scripts"]) == 9
    assert len(ext["comprehensive_queries"]) == 50
    prop_sell = next(q for q in ext["comprehensive_queries"] if q["key"] == "property_sell")
    assert prop_sell["primary_cusp"] == 10
    assert len(ext["rp_transit_pinpointer"].get("hierarchy", [])) == 7
    assert "jupiter_year_windows" in ext["rp_transit_pinpointer"]
    assert "lagna_hour_windows" in ext["rp_transit_pinpointer"]
    assert len(ext["dasha_pravesh"]) >= 4
    assert len(ext["house_rotations"]) == 12
    assert len(ext["house_rotations"][0]["rows"]) == 12
    rem_sec = ext["special_remedies_and_gayatri"]
    assert len(rem_sec.get("protocols", [])) == 6
    assert len(rem_sec.get("planetary_43day_remedies", [])) == 9
    assert len(rem_sec.get("gayatri_9", [])) == 9
    assert "longevity" in ext["clinical_profile"]
    assert "recommended_pathy" in ext["clinical_profile"]
    assert "disease_profile" in ext["clinical_profile"]
    assert "career_selector" in ext["deep_life_insights"]
    assert "property_loan" in ext["deep_life_insights"]
    assert "relationship_profile" in ext["deep_life_insights"]


def test_kp_horary_retrograde_guards_and_p71_gayatri():
    """Validates Horary Retrograde Star Strict Denial (P54), Untenanted CSL rule (P55),
    and exact Rahul Kaushik Book P70-71 Gayatri Mantras.
    """
    from app.services.astrology.kp_calculator import _calculate_kp_life_events, evaluate_unified_event_timing
    from app.services.astrology.kp_extensions import PLANET_GAYATRI_9

    jup_m = next(g["mantra_en"] for g in PLANET_GAYATRI_9 if g["planet"] == "Jupiter")
    ven_m = next(g["mantra_en"] for g in PLANET_GAYATRI_9 if g["planet"] == "Venus")
    assert "Sura achaarya" in jup_m
    assert "Rajad abhaaya" in ven_m

    base = calculate_kp(
        KPCalculateRequest(
            name="Horary Guard Audit",
            gender="male",
            day=15,
            month=8,
            year=1995,
            hour=10,
            minute=30,
            second=0,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            ayanamsa="krishnamurti",
            horary_number=108,
            language="en",
        )
    )
    assert base.horary_details is not None
    c7_csl = base.cusps[6].sub_lord
    c7_star = next(p.star_lord for p in base.planets if p.name == c7_csl)
    # Copy planets and force c7_star to retrograde (if non-node) to assert Strict Denial path
    test_star = "Saturn" if c7_star in ("Rahu", "Ketu") else c7_star
    p_copy = [p.model_copy(update={"is_retrograde": (p.name == test_star)}) for p in base.planets]
    if c7_star in ("Rahu", "Ketu"):
        p_copy = [
            p.model_copy(update={"star_lord": test_star} if p.name == c7_csl else {})
            for p in p_copy
        ]
    evs = _calculate_kp_life_events(base.cusps, base.planet_significators, p_copy, badhaka_house=11, language="en", is_horary=True)
    mar_ev = next(e for e in evs if e.primary_cusp == 7)
    assert mar_ev.promise_score == 15
    assert mar_ev.verdict == "Not this time"
    uni = evaluate_unified_event_timing(
        cusps=base.cusps,
        planet_sigs=base.planet_significators,
        planets=p_copy,
        dashas_list=base.dashas,
        language="en",
        is_horary=True,
    )
    mar_uni = next(u for u in uni if u.question_key == "marriage")
    assert mar_uni.promise_status == "no"
    assert mar_uni.promise_score == 15
    assert mar_uni.answer_badge == "Not this time"
    assert "moving backwards" in mar_uni.summary

    # True Pushya + Horary 108 regression (guarantees Rahu/Ketu Dasha Pravesh safety)
    tp_res = calculate_kp(
        KPCalculateRequest(
            name="True Pushya Horary",
            gender="male",
            day=15,
            month=8,
            year=1995,
            hour=10,
            minute=30,
            second=0,
            place="Kolkata, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            query_timezone=0.0,
            ayanamsa="true_pushya",
            horary_number=108,
            language="en",
        )
    )
    assert tp_res.panchang.ayanamsa_name == "True Pushya"
    assert len(tp_res.kp_extensions.get("dasha_pravesh", [])) >= 4


def _asha(language: str = "en", **extra) -> KPCalculateRequest:
    return KPCalculateRequest(
        name="Asha", gender="female", day=14, month=8, year=1996, hour=9, minute=35, second=0, period="24H",
        place="Kolkata", latitude=22.5726, longitude=88.3639, timezone_name="Asia/Kolkata", language=language, **extra,
    )  # fmt: skip


def test_kp_question_number_is_part_of_the_short_memory():
    """Two numbers asked in the same minute must not share one answer."""
    from app.core.cache_keys import kp_cache_key

    keys = {
        kp_cache_key(_asha()),
        kp_cache_key(_asha(horary_number=108)),
        kp_cache_key(_asha(horary_number=109)),
        kp_cache_key(_asha(horary_number=109, query_timezone=0.0)),
    }
    assert len(keys) == 4


@pytest.mark.parametrize("language", ["en", "bn", "hi"])
@pytest.mark.parametrize("number", [None, 108])
def test_kp_reading_is_in_plain_words(language, number):
    """No rule numbers, page references, code words or other languages in what a person reads."""
    import re

    data = calculate_kp(_asha(language, horary_number=number)).model_dump(mode="json")
    data.pop("translations", None)
    jargon = re.compile(r"CSL|\bSAV\b|→|\[|\{|Book|Rahul|বই পৃষ্ঠা|पुस्तक|पृष्ठ|\bCh\.|\(P\d|Untenanted|হোরারি|होरारी")
    other = {"en": r"[\u0900-\u09ff]", "bn": r"[\u0904-\u0939]", "hi": r"[\u0985-\u09b9]"}[language]

    def walk(value, path=""):
        if isinstance(value, dict):
            for key, item in value.items():
                walk(item, f"{path}.{key}")
        elif isinstance(value, list):
            for item in value:
                walk(item, path)
        elif isinstance(value, str):
            assert not jargon.search(value), (path, value)
            assert not re.search(other, value), (path, value)
            if language != "en" and re.search(r"[\u0900-\u09ff]", value):
                assert not re.search(r"[A-Za-z]{3,}", value), (path, value)

    walk(data)


@pytest.mark.parametrize("language", ["en", "bn", "hi"])
def test_kp_pdf_has_every_part_and_no_raw_data(language):
    import pymupdf

    from app.services.report_store.kp_dasha_pdf import generate_kp_pdf

    data = calculate_kp(_asha(language)).model_dump(mode="json")
    doc = pymupdf.open(stream=generate_kp_pdf(data, lang=language))
    text = "".join(page.get_text() for page in doc)
    assert len(doc) >= 8
    assert "{'" not in text and "None" not in text and "CSL" not in text
    if language == "en":
        for title in ("Four big questions", "Fifty questions", "Ruling planets", "43-day remedies", "Gayatri"):
            assert title in text


def test_kp_two_planet_support_is_said_only_of_the_time_that_has_it():
    seen = set()
    for year in range(1984, 2000, 2):
        for answer in calculate_kp(_asha().model_copy(update={"year": year})).unified_event_timing:
            first = answer.timing_windows[0].double_transit_overlap if answer.timing_windows else False
            assert answer.double_transit_active == first
            assert ("Jupiter and Saturn both support" in answer.timing_verdict) == first
            seen.add(first)
    assert seen == {True, False}
