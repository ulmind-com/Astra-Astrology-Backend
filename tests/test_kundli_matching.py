"""Unit & regression tests for Kundli Matching and Marriage Life Forecast."""

from fastapi.testclient import TestClient
from app.main import app
from app.schemas.astrology import KundliMatchingRequest, KundliMatchingPersonInput
from app.services.astrology.kundli_matching_service import calculate_kundli_matching

client = TestClient(app)


def test_kundli_matching_forecast_service():
    req = KundliMatchingRequest(
        groom=KundliMatchingPersonInput(
            name="Rahul Sharma",
            gender="male",
            day=15,
            month=8,
            year=1995,
            hour=14,
            minute=30,
            second=0,
            period="PM",
            place="Kolkata",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
        ),
        bride=KundliMatchingPersonInput(
            name="Priya Patel",
            gender="female",
            day=20,
            month=11,
            year=1997,
            hour=9,
            minute=15,
            second=0,
            period="AM",
            place="Kolkata",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
        ),
        language="bn",
    )

    res = calculate_kundli_matching(req)

    assert res.total_received >= 0
    assert res.total_out_of == 36.0
    assert len(res.kootas) == 8
    assert res.forecast is not None

    # Check 7 core marriage insights
    fc = res.forecast
    assert len(fc.ideal_marriage_age_groom) > 0
    assert len(fc.ideal_marriage_age_bride) > 0
    assert len(fc.auspicious_marriage_years) >= 1
    assert len(fc.auspicious_marriage_years_text) > 0
    assert 0 <= fc.marital_harmony_score <= 100
    assert len(fc.marital_harmony_verdict) > 0
    assert len(fc.marital_harmony_description) > 0
    assert 0 <= fc.children_progeny_score <= 100
    assert len(fc.children_progeny_verdict) > 0
    assert 0 <= fc.conflict_friction_score <= 100
    assert len(fc.conflict_friction_verdict) > 0
    assert 0 <= fc.financial_prosperity_score <= 100
    assert len(fc.financial_prosperity_verdict) > 0
    assert 0 <= fc.future_longevity_score <= 100
    assert len(fc.future_longevity_verdict) > 0
    assert len(fc.remedies_guidance) >= 1


def test_kundli_matching_api():
    payload = {
        "groom": {
            "name": "Amit",
            "gender": "male",
            "day": 10,
            "month": 5,
            "year": 1994,
            "hour": 11,
            "minute": 20,
            "period": "AM",
            "place": "Delhi",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone": 5.5,
        },
        "bride": {
            "name": "Sneha",
            "gender": "female",
            "day": 25,
            "month": 8,
            "year": 1996,
            "hour": 18,
            "minute": 45,
            "period": "PM",
            "place": "Delhi",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone": 5.5,
        },
        "language": "en",
    }
    response = client.post("/api/v1/astrology/kundli-matching", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    res_data = data["data"]
    assert "forecast" in res_data
    assert res_data["forecast"]["ideal_marriage_age_groom"] != ""

    # Verify new features
    assert "dashakoot" in res_data and res_data["dashakoot"] is not None
    assert len(res_data["dashakoot"]["items"]) == 10
    assert res_data["dashakoot"]["total_out_of"] == 36.0

    assert "avakahada_comparison" in res_data
    assert len(res_data["avakahada_comparison"]) >= 15

    assert "cancellations" in res_data
    assert len(res_data["cancellations"]) >= 3

    assert "papasamya" in res_data and res_data["papasamya"] is not None
    assert res_data["papasamya"]["groom_score"]["total_points"] >= 0

    assert "personality" in res_data and res_data["personality"] is not None
    assert len(res_data["personality"]["groom_positive_traits"]) >= 3

    assert "groom_charts" in res_data and res_data["groom_charts"] is not None
    assert len(res_data["groom_charts"]["d9_planets"]) == 10
    assert len(res_data["groom_charts"]["moon_chart_planets"]) == 10


def test_kundli_matching_client_reference_benchmark():
    """Verifies against the client's worked reference sample report:
    Rahul Pandat PDFs / Kusthi Rules / matching-pdf-english.pdf
    Sanjay (19/3/1992 12:12 AM Mumbai 19N14 72E07) &
    Neha (12/1/1995 12:16 PM 19N14 72E14)
    """
    req = KundliMatchingRequest(
        groom=KundliMatchingPersonInput(
            name="SANJAY RAJPOOT",
            gender="male",
            day=19,
            month=3,
            year=1992,
            hour=12,
            minute=12,
            second=0,
            period="PM",
            place="Mumbai",
            latitude=19.2333,
            longitude=72.1167,
            timezone=5.5,
        ),
        bride=KundliMatchingPersonInput(
            name="NEHA SINGH",
            gender="female",
            day=12,
            month=1,
            year=1995,
            hour=12,
            minute=16,
            second=0,
            period="PM",
            place="Mumbai Coords",
            latitude=19.2333,
            longitude=72.2333,
            timezone=5.5,
        ),
        language="en",
    )

    res = calculate_kundli_matching(req)

    # 1. Sanjay Moon: Virgo, Hast; Neha Moon: Taurus, Krittika
    assert res.groom.janam_rasi == "Virgo"
    assert res.groom.janam_nakshatra == "Hasta"
    assert res.bride.janam_rasi == "Taurus"
    assert res.bride.janam_nakshatra == "Krittika"

    # The reference calls Sanjay (10.5%) not Manglik and Neha (16%) "less effective",
    # and its match result says neither is Manglik: "This match is recommended".
    assert res.doshas.manglik_match is True
    assert res.manglik_detail["bride_severity"] in ("none", "mild")

    # 2. Ashtakoot Milan: exactly 21 / 36 points in client reference report!
    assert res.total_received == 21.0
    assert res.total_out_of == 36.0

    # 3. Dashakoot: exactly 19 / 36 points in client reference report!
    assert res.dashakoot is not None
    assert res.dashakoot.total_received == 19.0
    assert res.dashakoot.total_out_of == 36.0

    # 4. Avakahada comparison attributes
    attr_map = {item.attribute: (item.male, item.female) for item in res.avakahada_comparison}
    assert attr_map["Varna"] == ("Vaishya", "Vaishya")
    assert attr_map["Vashya"] == ("Manava", "Chatushpada")
    assert attr_map["Gan"] == ("Deva", "Rakshasa")
    assert attr_map["Nadi"] == ("Adi", "Antya")
    assert attr_map["Tatva"] == ("Earth", "Earth")
    assert attr_map["Name Alphabet"] == ("Poo", "E")  # Krittika pada 4

    # 5. Dosha cancellations: Bhakoot dosha cancelled due to friendly sign lords Mercury & Venus
    bhakoot_canc = next(c for c in res.cancellations if c.dosha_name == "Bhakoot Dosha")
    assert bhakoot_canc.is_present is True
    assert bhakoot_canc.is_cancelled is True

    # 6. Quad Charts present
    assert res.groom_charts is not None
    assert len(res.groom_charts.d1_planets) == 10
    assert len(res.groom_charts.d9_planets) == 10

    # 7. Forecast honors Bhakoot Bhanga (no contradiction between cancellations and forecast)
    assert res.forecast is not None
    assert res.forecast.financial_prosperity_score >= 80
    assert all("Bhakoot Dosha" not in r for r in res.forecast.remedies_guidance)

    # 8. Real Sookshma Dasha, Dasha Sandhi & 4-tier sub-period schedules populated
    assert res.dasha_comparison is not None
    assert res.dasha_comparison.groom_sookshma
    assert res.dasha_comparison.bride_sookshma
    assert res.dasha_comparison.dasha_sandhi_details
    assert len(res.dasha_comparison.groom_dasha.current_antardasha_periods) == 9
    assert len(res.dasha_comparison.groom_dasha.current_pratyantardasha_periods) == 9
    assert len(res.dasha_comparison.groom_dasha.current_sookshma_periods) == 9

    # 9. Advanced multi-canon synastry populated (BNN love/disputes/progeny, KP details, D9 7th lord, Siddh, Lal Kitab, Numerology)
    assert res.advanced_synastry
    for key in ("bnn", "kp", "d9_jaimini", "siddh_sutras", "lal_kitab", "numerology"):
        assert res.advanced_synastry.get(key) is not None
    bnn_s = res.advanced_synastry["bnn"]
    assert len(bnn_s["bride_progeny_insights"]) >= 1
    assert "groom_love_insights" in bnn_s and "groom_disputes_insights" in bnn_s
    assert res.advanced_synastry["kp"]["groom"]["age_difference_note"]
    assert res.advanced_synastry["kp"]["groom"]["partner_profession_note"]
    assert res.advanced_synastry["d9_jaimini"]["groom_d9_7th_lord"]
    assert "astro_vastu_remedies" in res.advanced_synastry["siddh_sutras"]
    assert "stri_or_putra_rin" in res.advanced_synastry["lal_kitab"]
    assert "joint_timing_windows" in bnn_s and "bnn_jupiter_rounds" in bnn_s
    assert bnn_s.get("relationship_nature_tags")
    assert res.advanced_synastry["kp"]["groom"].get("reunion_stability_note")
    assert res.advanced_synastry["d9_jaimini"].get("dk_partner_sync")


def test_rajju_bhanga_neutralizes_rajju_and_graduated_verdict() -> None:
    from app.services.astrology.doshas import assess_manglik
    from app.services.astrology.kundli_matching_service import NAKSHATRAS, _evaluate_dosha_cancellations

    clean_manglik = assess_manglik(
        {"Mars": 2, "Sun": 2, "Saturn": 2, "Rahu": 2, "Ketu": 2, "Venus": 2}, 0, 0
    )
    # Magha (9, Leo/Sun, Antya Nadi, Pada Rajju) vs Moola (18, Sagittarius/Jupiter, Adi Nadi, Pada Rajju):
    # Same Pada Rajju, mutual natural friend lords (Sun <-> Jupiter = 5), different Nadis!
    assert NAKSHATRAS[9]["rajjoo"] == NAKSHATRAS[18]["rajjoo"]
    boy_m = {
        "rashi_info": {"num": 5, "lord": "Sun", "varna": "Kshatriya", "vashya": "Vanachara", "name_en": "Leo"},
        "nak_info": NAKSHATRAS[9],
        "nak_idx": 9,
        "pada": 1,
        "is_manglik": False,
        "manglik": clean_manglik,
    }
    girl_m = {
        "rashi_info": {"num": 9, "lord": "Jupiter", "varna": "Kshatriya", "vashya": "Manava", "name_en": "Sagittarius"},
        "nak_info": NAKSHATRAS[18],
        "nak_idx": 18,
        "pada": 1,
        "is_manglik": False,
        "manglik": clean_manglik,
    }
    cancellations, _, flags = _evaluate_dosha_cancellations(boy_m, girl_m, lang="en")
    rj = next(c for c in cancellations if c.dosha_name == "Rajju Dosha")
    assert rj.is_present is True
    assert rj.is_cancelled is True
    assert flags["rajju_cancelled"] is True


def test_a_cancelled_rajju_is_marked_so_even_in_the_free_preview() -> None:
    from app.services.preview_gate import redact_matching_preview

    kolkata = {
        "place": "Kolkata", "latitude": 22.5726, "longitude": 88.3639,
        "timezone": 5.5, "timezone_name": "Asia/Kolkata",
    }
    # Uttara Bhadrapada and Anuradha share the Kati Rajju; their sign lords Jupiter and Mars are friends.
    full = calculate_kundli_matching(
        KundliMatchingRequest(
            groom={**kolkata, "name": "A", "day": 14, "month": 11, "year": 1994, "hour": 9, "minute": 30, "period": "AM"},
            bride={**kolkata, "name": "B", "day": 22, "month": 5, "year": 1997, "hour": 4, "minute": 15, "period": "PM"},
        )
    )
    preview = redact_matching_preview(full, unlock_coins=50, pdf_coins=50)
    assert preview.doshas.rajjoo_dosha is True
    assert preview.doshas.rajjoo_cancelled is True
    assert preview.is_compatible is True


def test_vedha_three_way_and_degree_aware_vashya() -> None:
    from app.services.astrology.kundli_matching_service import (
        VEDHA_PAIRS,
        _effective_vashya,
        _vashya_koota_score,
    )

    # Mrigashira (4), Chitra (13), Dhanishta (22) form a bidirectional 3-way Vedha triad
    for a, b in ((4, 13), (13, 4), (13, 22), (22, 13), (4, 22), (22, 4)):
        assert (a, b) in VEDHA_PAIRS

    # Sagittarius splits at 15 deg (Manava vs Chatushpada); Capricorn splits at 15 deg (Chatushpada vs Jalachara)
    assert _effective_vashya(8, 10.0, "Manava") == "Manava"
    assert _effective_vashya(8, 22.0, "Manava") == "Chatushpada"
    assert _effective_vashya(9, 10.0, "Jalachara") == "Chatushpada"
    assert _effective_vashya(9, 25.0, "Jalachara") == "Jalachara"
    assert _vashya_koota_score("Chatushpada", "Chatushpada", 9, 10) == 2.0


def test_uncancelled_nadi_and_rajju_block_compatibility_and_exemption_strict() -> None:
    from app.services.astrology.doshas import assess_manglik
    from app.services.astrology.kundli_matching_service import NAKSHATRAS, _evaluate_dosha_cancellations

    clean_manglik = assess_manglik(
        {"Mars": 2, "Sun": 2, "Saturn": 2, "Rahu": 2, "Ketu": 2, "Venus": 2}, 0, 0
    )

    # Same Adi Nadi in Ashwini (0, Aries) vs Punarvasu (6, Gemini): neither is in (Rohini=3, Mrigashira=4, Ardra=5, Hasta=12, Anuradha=16)
    assert NAKSHATRAS[0]["nadi"] == NAKSHATRAS[6]["nadi"]
    boy_mock = {
        "rashi_info": {"num": 1, "lord": "Mars", "varna": "Kshatriya", "vashya": "Chatushpada", "name_en": "Aries"},
        "nak_info": NAKSHATRAS[0],
        "nak_idx": 0,
        "pada": 1,
        "is_manglik": False,
        "manglik": clean_manglik,
    }
    girl_mock = {
        "rashi_info": {"num": 3, "lord": "Mercury", "varna": "Shudra", "vashya": "Manava", "name_en": "Gemini"},
        "nak_info": NAKSHATRAS[6],
        "nak_idx": 6,
        "pada": 1,
        "is_manglik": False,
        "manglik": clean_manglik,
    }

    cancellations, _, flags = _evaluate_dosha_cancellations(boy_mock, girl_mock, lang="en")
    nadi_c = next(c for c in cancellations if c.dosha_name == "Nadi Dosha")
    assert nadi_c.is_present is True
    assert nadi_c.is_cancelled is False
    assert flags["nadi_cancelled"] is False


def test_matching_non_lahiri_and_historical_schema_and_milan_pdf() -> None:
    from app.models.report_store import ReportPerson
    from app.schemas.astrology import KundliMatchingResponse
    from app.services.report_store.milan_pdf import build_milan_data, render_milan_pdf_from_data

    # Non-Lahiri ayanamsa (KP) must compute cleanly and restore Swiss Ephemeris back to Lahiri
    req_kp = KundliMatchingRequest(
        groom=KundliMatchingPersonInput(
            name="Aarav", gender="male", day=15, month=8, year=1994,
            hour=10, minute=30, second=0, period="AM",
            place="Delhi", latitude=28.6139, longitude=77.2090, timezone=5.5,
            ayanamsa="krishnamurti",
        ),
        bride=KundliMatchingPersonInput(
            name="Meera", gender="female", day=20, month=11, year=1996,
            hour=4, minute=15, second=0, period="PM",
            place="Mumbai", latitude=19.0760, longitude=72.8777, timezone=5.5,
            ayanamsa="krishnamurti",
        ),
        language="bn",
    )
    res_bn = calculate_kundli_matching(req_kp)
    assert res_bn.selected_language == "bn"
    assert res_bn.compatibility_grade
    assert res_bn.personality is not None
    assert not res_bn.personality.groom_summary.isascii()

    # Historical ReportOrder snapshot lacking newly added optional fields must still validate cleanly
    raw_dump = res_bn.model_dump()
    raw_dump.pop("advanced_synastry", None)
    raw_dump.pop("compatibility_grade", None)
    if raw_dump.get("dasha_comparison"):
        raw_dump["dasha_comparison"].pop("dasha_sandhi_details", None)
        raw_dump["dasha_comparison"].pop("groom_sookshma", None)
        raw_dump["dasha_comparison"].pop("bride_sookshma", None)
    validated = KundliMatchingResponse.model_validate(raw_dump)
    assert validated.compatibility_grade == ""
    assert validated.advanced_synastry == {}

    # Full Milan PDF rendering across EN, BN, HI
    g_p = ReportPerson(
        name="Sanjay", gender="male", day=4, month=7, year=1992,
        hour=2, minute=43, second=0, period="PM",
        place="Mumbai", latitude=19.0833, longitude=73.0333, timezone=5.5,
    )
    b_p = ReportPerson(
        name="Neha", gender="female", day=12, month=1, year=1995,
        hour=12, minute=16, second=0, period="PM",
        place="Mumbai", latitude=19.2333, longitude=72.2333, timezone=5.5,
    )
    for lang in ("en", "bn", "hi"):
        data = build_milan_data(g_p, b_p, lang)
        pdf_bytes = render_milan_pdf_from_data(g_p, b_p, lang, data)
        assert pdf_bytes.startswith(b"%PDF")
        assert len(pdf_bytes) > 25000




def _person(name: str, d: int, m: int, y: int, h: int, mi: int, **extra: object) -> KundliMatchingPersonInput:
    base: dict[str, object] = dict(
        name=name, day=d, month=m, year=y, hour=h, minute=mi, period="24H",
        place="Kolkata", latitude=22.5726, longitude=88.3639, timezone_name="Asia/Kolkata",
    )
    base.update(extra)
    return KundliMatchingPersonInput(**base)


def test_rajju_follows_the_classical_climb_from_feet_to_head_and_back() -> None:
    from app.services.astrology.kundli_matching_service import NAKSHATRAS

    groups: dict[str, set[str]] = {}
    for nak in NAKSHATRAS:
        groups.setdefault(nak["rajjoo"], set()).add(nak["name"])
    assert groups == {
        "Pada": {"Ashwini", "Ashlesha", "Magha", "Jyeshtha", "Mula", "Revati"},
        "Kati": {"Bharani", "Pushya", "Purva Phalguni", "Anuradha", "Purva Ashadha", "Uttara Bhadrapada"},
        "Udara": {"Krittika", "Punarvasu", "Uttara Phalguni", "Vishakha", "Uttara Ashadha", "Purva Bhadrapada"},
        "Kantha": {"Rohini", "Ardra", "Hasta", "Swati", "Shravana", "Shatabhisha"},
        "Shiro": {"Mrigashira", "Chitra", "Dhanishta"},
    }


def test_karana_matches_the_shared_panchang_rule() -> None:
    from app.services.astrology.kundli_matching_service import _calculate_person_chart
    from app.services.astrology.panchang import calculate_karana

    for day in range(1, 30):
        data = _calculate_person_chart(_person("A", day, 5, 1998, 10, 30))
        expected = calculate_karana(data["sun_lon"], data["moon_lon"])["name_en"]
        assert data["karana"] == expected.replace("Kimstughna", "Kintughna")


def test_guru_bala_years_skip_months_already_gone_and_prefer_joint_years() -> None:
    from datetime import UTC, datetime

    from app.services.astrology.kundli_matching_service import _guru_bala_years

    late = datetime(2026, 12, 27, tzinfo=UTC)
    for boy in range(12):
        for girl in range(12):
            shown, joint = _guru_bala_years(boy, girl, late)
            assert 2026 not in shown
            assert shown == sorted(shown) and len(shown) <= 3
            assert not joint or shown == joint[:3]


def test_verdict_grade_and_remedies_agree_and_texts_stay_in_the_chosen_language() -> None:
    import re

    seen: set[str] = set()
    for i in range(24):
        groom = _person("ক", 1 + i, 1 + i % 12, 1990 + i % 6, 6 + i % 12, 20)
        bride = _person("খ", 28 - i, 12 - i % 12, 1994 + i % 5, 5 + i % 14, 45)
        en = calculate_kundli_matching(KundliMatchingRequest(groom=groom, bride=bride, language="en"))
        seen.add(en.compatibility_grade)
        assert en.is_compatible == (not en.verdict.startswith("Caution"))
        assert en.is_compatible == (not en.compatibility_grade.startswith("Caution"))
        bhakoot = next(c for c in en.cancellations if c.dosha_name == "Bhakoot Dosha")
        assert en.forecast is not None
        # A cancelled Bhakoot is named as cancelled, never as an auspicious position.
        assert ("Bhakoot Cancelled" in en.forecast.financial_prosperity_verdict) == bhakoot.is_cancelled
        for lang in ("bn", "hi"):
            res = calculate_kundli_matching(KundliMatchingRequest(groom=groom, bride=bride, language=lang))
            texts = [res.verdict, res.compatibility_grade, res.classical_recommendation]
            texts += [c.cancellation_reason + c.remedy for c in res.cancellations]
            texts += [i.description for i in res.dashakoot.items]
            assert res.rajju_detail is not None
            texts.append(res.rajju_detail.classical_impact)
            syn = res.advanced_synastry
            assert syn and all(syn[k] for k in ("bnn", "kp", "d9_jaimini", "siddh_sutras", "lal_kitab", "numerology"))
            texts += [w["date_range"] for w in syn["bnn"]["joint_timing_windows"]]
            texts += syn["lal_kitab"]["stri_or_putra_rin"] + [link["detail"] for link in syn["bnn"]["links"]]
            for text in texts:
                assert not re.search(r"[A-Za-z]{3,}", text.replace("BNN", "")), text
    assert len(seen) >= 3


def test_matching_pdf_keeps_the_chosen_ayanamsa_and_seconds() -> None:
    from app.api.v1.astrology import _matching_person_to_report
    from app.services.report_store.milan_pdf import build_milan_data

    groom = _person("A", 14, 11, 1994, 9, 30, second=20, ayanamsa="bv_raman", house_system="whole_sign")
    bride = _person("B", 14, 5, 1998, 10, 30, ayanamsa="bv_raman", house_system="whole_sign")
    screen = calculate_kundli_matching(KundliMatchingRequest(groom=groom, bride=bride))
    pdf = build_milan_data(
        _matching_person_to_report(groom, "male"), _matching_person_to_report(bride, "female"), "en"
    )["matching"]
    assert pdf["total_received"] == screen.total_received
    assert pdf["groom"]["planets_table"] == [r.model_dump(mode="json") for r in screen.groom.planets_table]
    assert pdf["bride"]["planets_table"] == [r.model_dump(mode="json") for r in screen.bride.planets_table]
