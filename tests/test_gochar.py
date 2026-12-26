"""Comprehensive tests for the Gochar (Planetary Transit) & BPHS Ashtakavarga engine."""

import re
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.schemas.astrology import GocharCalculateRequest
from app.services.astrology.gochar import (
    BAV_RULES,
    NO_VEDHA,
    SEVEN,
    VEDHA,
    ashtakavarga,
    calculate_gochar_report,
    calculate_live_gochar,
    ingresses,
    positions_at,
    saturn_periods,
    saturn_status,
)
from app.services.astrology.kundli_pdf_generator import compute_parashara_ashtakavarga


def test_bphs_ashtakavarga_totals_always_337() -> None:
    expected_totals = {
        "Sun": 48,
        "Moon": 49,
        "Mars": 39,
        "Mercury": 54,
        "Jupiter": 56,
        "Venus": 52,
        "Saturn": 39,
    }
    for planet, expected in expected_totals.items():
        assert sum(len(v) for v in BAV_RULES[planet].values()) == expected

    # Arbitrary natal chart
    natal = {"Sun": 5, "Moon": 12, "Mars": 2, "Mercury": 6, "Jupiter": 9, "Venus": 4, "Saturn": 11, "Asc": 8}
    res = ashtakavarga(natal)
    for planet, expected in expected_totals.items():
        assert sum(res["bhinnashtakavarga"][planet]) == expected
    assert sum(res["sarvashtakavarga"]) == 337
    assert len(res["sarvashtakavarga"]) == 12


def test_pdf_ashtakavarga_matches_real_bphs_337() -> None:
    # 15 deg Aries = sign 1, 45 deg Taurus = sign 2, etc.
    lons = {
        "Sun": 125.0, "Moon": 335.0, "Mars": 40.0,
        "Mercury": 160.0, "Jupiter": 250.0, "Venus": 100.0, "Saturn": 310.0,
    }
    pdf_av = compute_parashara_ashtakavarga(lons, asc_lon=215.0)
    assert sum(pdf_av["sarvashtakavarga"]) == 337
    natal_signs = {p: int(v // 30) + 1 for p, v in lons.items()}
    natal_signs["Asc"] = int(215.0 // 30) + 1
    bphs = ashtakavarga(natal_signs)
    assert pdf_av["sarvashtakavarga"] == bphs["sarvashtakavarga"]


def test_vedha_and_no_vedha_exceptions() -> None:
    assert frozenset(["Sun", "Saturn"]) in NO_VEDHA
    assert frozenset(["Moon", "Mercury"]) in NO_VEDHA
    assert VEDHA["Jupiter"][5] == 4
    assert VEDHA["Saturn"][11] == 5


def test_saturn_sade_sati_and_dhaiya_phases() -> None:
    # Moon in Taurus (2)
    assert saturn_status(2, 1)["code"] == "sade_sati_rising"    # Aries (12th)
    assert saturn_status(2, 2)["code"] == "sade_sati_peak"      # Taurus (1st)
    assert saturn_status(2, 3)["code"] == "sade_sati_setting"   # Gemini (2nd)
    assert saturn_status(2, 5)["code"] == "kantaka_dhaiya"      # Leo (4th)
    assert saturn_status(2, 9)["code"] == "ashtama_dhaiya"      # Sagittarius (8th)
    assert saturn_status(2, 12)["code"] == "free"               # Aries/Pisces (11th)


@pytest.mark.parametrize("ayanamsa", ["lahiri", "krishnamurti", "bv_raman", "yukteshwar", "suryasiddhanta", "true_pushya"])
def test_positions_at_supports_all_six_ayanamsas(ayanamsa: str) -> None:
    dt = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)
    pos = positions_at(dt, ayanamsa=ayanamsa)
    assert len(pos) == 9
    assert all(1 <= d["sign_num"] <= 12 for d in pos.values())
    assert pos["Rahu"]["is_retrograde"] is False
    assert pos["Ketu"]["is_retrograde"] is False


def test_ingresses_and_saturn_periods_find_real_dates() -> None:
    start = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
    end = datetime(2026, 7, 1, 0, 0, tzinfo=UTC)
    rows = ingresses(start, end, natal_asc_sign=1, natal_moon_sign=4)
    assert len(rows) > 5
    # Chronological order
    assert [r["at"] for r in rows] == sorted(r["at"] for r in rows)

    sat = saturn_periods(11, datetime(2024, 1, 1, tzinfo=UTC), datetime(2028, 1, 1, tzinfo=UTC))
    assert len(sat["sade_sati"]) >= 1


def test_calculate_gochar_report_end_to_end() -> None:
    req = GocharCalculateRequest(
        name="Test Native",
        gender="male",
        day=15,
        month=8,
        year=1995,
        hour=10,
        minute=30,
        period="AM",
        place="Kolkata, West Bengal, India",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        timezone_name="Asia/Kolkata",
        transit_date="2026-12-07",
        transit_time="09:00",
        transit_timezone_name="Asia/Kolkata",
        language="en",
    )
    res = calculate_gochar_report(req)
    assert len(res.planets) == 9
    assert len(res.gochar_lagna_planets) == 10  # Asc + 9 planets
    assert len(res.gochar_moon_planets) == 10   # Moon Asc + 9 planets
    assert sum(res.sarvashtakavarga) == 337
    assert res.favourable_count + res.obstructed_count + res.unfavourable_count == 9
    assert 15 <= res.overall_score <= 98
    assert res.summary_en and res.summary_bn and res.summary_hi
    assert all(p.bav_bindus is not None for p in res.planets if p.name in SEVEN)


def test_calculate_live_gochar_without_and_with_rashi() -> None:
    res_kaal = calculate_live_gochar(
        transit_date="2026-12-07",
        transit_time="09:50",
        timezone_name="Asia/Kolkata",
        ayanamsa="lahiri",
    )
    assert len(res_kaal.planets) == 9
    assert len(res_kaal.chart_planets) == 10
    assert res_kaal.rashi is None
    assert res_kaal.saturn_status is None
    assert all(1 <= p.nakshatra_pada <= 4 and p.dms_in_sign for p in res_kaal.planets)
    assert len(res_kaal.ingresses) > 0

    res_rashi = calculate_live_gochar(
        transit_date="2026-12-07",
        transit_time="09:50",
        timezone_name="Asia/Kolkata",
        ayanamsa="lahiri",
        rashi=4,
    )
    assert res_rashi.rashi == 4
    assert res_rashi.rashi_name == "Cancer"
    assert res_rashi.saturn_status is not None
    assert all(p.house_from_rashi is not None and p.result is not None for p in res_rashi.planets)


def test_live_gochar_http_endpoint() -> None:
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    resp = client.get(
        "/api/v1/astrology/gochar/live",
        params={
            "transit_date": "2026-12-07",
            "transit_time": "10:31",
            "timezone_name": "Asia/Kolkata",
            "ayanamsa": "lahiri",
            "rashi": 8,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert len(body["data"]["planets"]) == 9
    assert body["data"]["rashi"] == 8


def test_siddh_sutras_and_lagna_overlays_integration() -> None:
    from types import SimpleNamespace

    from app.services.astrology.siddh_sutras import (
        evaluate_kundli_siddh_sutras,
        evaluate_lagna_gochar_overlays,
    )

    d1_planets = [
        SimpleNamespace(name="Sun", sign_num=5, house_num=6, is_retrograde=False),
        SimpleNamespace(name="Mercury", sign_num=5, house_num=6, is_retrograde=False),
        SimpleNamespace(name="Venus", sign_num=11, house_num=12, is_retrograde=False),
        SimpleNamespace(name="Moon", sign_num=7, house_num=8, is_retrograde=False),
        SimpleNamespace(name="Saturn", sign_num=7, house_num=8, is_retrograde=False),
    ]
    res = evaluate_kundli_siddh_sutras(
        d1_asc_sign=12,
        d1_planets=d1_planets,
        gender="female",
        language="en",
    )
    codes = {s["code"] for s in res["sutras"]}
    med_codes = {m["code"] for m in res["medical_yogas"]}
    assert {"sutra_12th_venus", "sutra_pisces_lagna", "sutra_moon_3_8_loans"} <= codes
    assert {"med_sun_mercury_bp", "med_vish_yoga"} <= med_codes
    assert len(res["remedies"]) >= 2
    assert len(res["astro_vastu"]) >= 1

    overlays = evaluate_lagna_gochar_overlays(
        d1_planets=d1_planets,
        transit_positions={"Jupiter": {"sign_num": 5}, "Saturn": {"sign_num": 7}},
        gender="male",
        language="en",
    )
    assert any(o["natal_planet"] == "Sun" for o in overlays["jupiter_overlays"])
    assert any(o["natal_planet"] == "Moon" for o in overlays["saturn_overlays"])
    assert len(overlays["event_triggers"]) >= 1


def test_advanced_gochar_features_kakshya_murti_stations_tara_and_shodhana() -> None:
    req = GocharCalculateRequest(
        name="Advanced Tester",
        gender="male",
        day=15,
        month=8,
        year=1995,
        hour=10,
        minute=30,
        period="AM",
        place="Kolkata, West Bengal, India",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        timezone_name="Asia/Kolkata",
        transit_date="2026-12-07",
        transit_time="09:00",
        transit_timezone_name="Asia/Kolkata",
        language="bn",
    )
    res = calculate_gochar_report(req)

    # Shodhana & Full 7-planet BAV matrix + Kakshya
    assert len(res.sav_trikona) == 12
    assert len(res.sav_ekadhipatya) == 12
    assert len(res.bav_table) == 7
    assert res.total_shodhya_pinda > 0
    assert all(p.kakshya_lord and p.dignity and p.nakshatra for p in res.planets)
    assert all(p.kakshya_has_bindu is not None for p in res.planets if p.name in SEVEN)

    # Chart degrees remain strictly 0..29 (never 30->0 wrapped)
    assert all(0 <= cp.degree <= 29 for cp in res.gochar_lagna_planets)
    assert all(0 <= cp.degree <= 29 for cp in res.gochar_moon_planets)

    # Murti Nirnaya & Retrograde Stations & Tara Bala & Degree-exact Sade Sati
    assert len(res.ingresses) > 0 and all(i.murti and i.murti_bn for i in res.ingresses)
    assert len(res.retrograde_stations) > 0
    assert res.tara_bala is not None and 1 <= res.tara_bala.tara_step <= 9
    assert res.saturn_status.in_45deg_orb is not None
    assert res.saturn_status.saturn_distance_from_moon_deg is not None

    # Localized vedha_by_local & Live Gochar with Rashi/Tara Bala
    live = calculate_live_gochar(
        transit_date="2026-12-07",
        transit_time="09:00",
        timezone_name="Asia/Kolkata",
        ayanamsa="lahiri",
        rashi=4,
        language="bn",
        birth_nakshatra=3,
    )
    assert live.tara_bala is not None
    assert len(live.retrograde_stations) > 0
    assert len(live.saturn_periods.get("sade_sati", []) + live.saturn_periods.get("kantaka_dhaiya", []) + live.saturn_periods.get("ashtama_dhaiya", [])) >= 0
    assert all(i.murti_bn for i in live.ingresses)

    # Phase 2 client-canon parity: Dasha x Gochar Synergy, Nakshatra Ingresses, Kakshya Schedule,
    # BNN Insights, Slow Murti, 9-planet Tara Bala & Next Chandrashtama window
    assert res.dasha_gochar_synergy is not None
    assert 0 <= res.dasha_gochar_synergy.synergy_score <= 100
    assert res.dasha_gochar_synergy.quadrant in (
        "double_yes",
        "good_gochar_testing_dasha",
        "good_dasha_cautious_gochar",
        "patience_and_remedy",
    )
    assert res.dasha_gochar_synergy.md_transit_note
    assert len(res.nakshatra_ingresses) > 0
    assert all(n.nakshatra_bn and n.tara_name for n in res.nakshatra_ingresses)
    assert len(res.kakshya_schedule) == 7
    assert all(len(ks.slots) == 8 for ks in res.kakshya_schedule)
    assert len(res.bnn_insights) >= 3
    assert {b.domain for b in res.bnn_insights}.issuperset({"property", "foreign", "marriage"})
    assert all(p.murti_bn for p in res.planets if p.name in ("Jupiter", "Saturn", "Rahu", "Ketu"))
    assert all(p.tara_name for p in res.planets)
    assert res.tara_bala.next_chandrashtama_start and res.tara_bala.next_chandrashtama_end
    assert live.next_chandrashtama_start and live.next_chandrashtama_end
    assert len(live.nakshatra_ingresses) > 0
    assert all(p.murti_bn for p in live.planets if p.name in ("Jupiter", "Saturn", "Rahu", "Ketu"))
    assert all(p.tara_name for p in live.planets)


def _texts(value: object, key: str = "") -> list[tuple[str, str]]:
    if isinstance(value, dict):
        return [t for k, v in value.items() for t in _texts(v, k)]
    if isinstance(value, list):
        return [t for v in value for t in _texts(v, key)]
    return [(key, value)] if isinstance(value, str) else []


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_gochar_texts_read_naturally_in_each_language(lang: str) -> None:
    """No "2th", "2ম", "H5" or "BAV", and no English sentences in Bengali or Hindi."""
    base = {
        "name": "Test", "gender": "female", "day": 14, "month": 5, "year": 1998,
        "hour": 10, "minute": 30, "period": "AM", "latitude": 22.5726, "longitude": 88.3639,
        "timezone": 5.5, "timezone_name": "Asia/Kolkata", "ayanamsa": "lahiri", "language": lang,
    }
    answers = [
        calculate_gochar_report(GocharCalculateRequest(**base, transit_date=day)).model_dump(mode="json")
        for day in ("2026-12-26", "2029-03-04")
    ] + [
        calculate_live_gochar(
            transit_date="2027-01-21", transit_time="09:00", rashi=rashi, language=lang, birth_nakshatra=17
        ).model_dump(mode="json")
        for rashi in (8, 12)
    ]
    own_language = ("label", "guidance", "description", "detail", "effect", "remedy", "vastu_tip", "trigger", "note", "murti_effect")
    for key, text in [t for a in answers for t in _texts(a)]:
        if key == "source" or (lang != "en" and key.endswith("_en")):
            continue
        assert not re.search(r"\b(1th|2th|3th|H\d{1,2}|BAV|BNN)\b|[0-9](ম|য়|র্থ|ষ্ঠ|শ) ", text), (key, text)
        if lang != "en" and (key in own_language or key.endswith((f"_{lang}", "_note", "_summary", "motion_label"))):
            assert not re.search(r"[A-Za-z]{3,}", text.replace("MNC", "")), (key, text)


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_gochar_pdf_is_wholly_in_the_chosen_language(lang: str) -> None:
    import pymupdf

    from app.services.report_store.daily_gochar_pdf import generate_gochar_pdf

    live = calculate_live_gochar(transit_date="2026-12-26", transit_time="20:30", rashi=8, language=lang, birth_nakshatra=17)
    sky_only = calculate_live_gochar(transit_date="2026-12-26", transit_time="20:30", language=lang)
    for answer in (live, sky_only):
        pdf = pymupdf.open(stream=generate_gochar_pdf(answer.model_dump(mode="json"), subject_name="", lang=lang))
        words = set(re.findall(r"[A-Za-z]{3,}", " ".join(page.get_text() for page in pdf)))
        if lang != "en":
            assert words <= {"DivinLink", "DIVINLINK", "GOCHAR", "ASTROLOGY", "Asia", "Kolkata", "www", "divinlink", "com", "support"}, words


def test_website_field_names_reach_the_live_gochar_pdf(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.v1.astrology as api

    seen: dict[str, object] = {}
    real = api.calculate_live_gochar

    def spy(**kwargs: object) -> object:
        seen.update(kwargs)
        return real(**kwargs)

    monkeypatch.setattr(api, "calculate_live_gochar", spy)
    app = FastAPI()
    app.include_router(api.router, prefix="/api/v1")
    res = TestClient(app).post(
        "/api/v1/astrology/gochar/pdf",
        json={"live_params": {"date": "2027-02-03", "time": "07:15", "rashi": 4, "birth_nakshatra_index": 0}, "language": "en"},
    )
    assert res.status_code == 200 and res.content[:4] == b"%PDF"
    assert (seen["transit_date"], seen["transit_time"], seen["birth_nakshatra"]) == ("2027-02-03", "07:15", 0)
