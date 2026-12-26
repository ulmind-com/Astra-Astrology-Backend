"""Unit & Integration Tests for 1-Year Annual Horoscope & Lal Kitab Varshphal Engine."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services.astrology.annual_horoscope_engine import generate_annual_lal_kitab_report
from app.services.astrology.lal_kitab_data import (
    get_combination,
    get_special_remedy,
    get_gomti_chakra_remedies,
    LAL_KITAB_COMBINATIONS,
    SPECIAL_MAHAUPAY,
)


def test_lal_kitab_combinations_count():
    """Verify that all 108 Graha-House combinations and 8 special sections exist."""
    assert len(LAL_KITAB_COMBINATIONS) == 108
    assert len(SPECIAL_MAHAUPAY) == 8


def test_lal_kitab_multilingual_remedies():
    """Verify authentic Lal Kitab remedies retrieve correctly in Bengali, Hindi, and English."""
    comb_bn = get_combination("sun", 1, "bn")
    assert comb_bn["planet"] == "sun"
    assert comb_bn["house"] == 1
    assert "সূর্য" in comb_bn["title"]
    assert len(comb_bn["precautions"]) >= 1
    assert len(comb_bn["remedies"]) >= 1

    comb_hi = get_combination("saturn", 8, "hi")
    assert "शनि" in comb_hi["title"]
    assert len(comb_hi["precautions"]) >= 1
    assert len(comb_hi["remedies"]) >= 1

    comb_en = get_combination("jupiter", 11, "en")
    assert "Jupiter" in comb_en["title"]
    assert len(comb_en["remedies"]) >= 1


def test_gomti_chakra_8_remedies():
    """Verify all 8 Gomti chakra remedies are present with problem-remedy pairs."""
    for lang in ["bn", "hi", "en"]:
        gomti = get_gomti_chakra_remedies(lang)
        assert len(gomti) == 8
        for item in gomti:
            assert "problem" in item and len(item["problem"]) > 0
            assert "remedy" in item and len(item["remedy"]) > 0


def test_special_mahaupay_categories():
    """Verify specialized life concern remedies exist with instructions."""
    categories = [
        "debt_removal",
        "blocked_money",
        "relationship_harmony",
        "health_protection",
        "childbirth_progeny",
        "memory_focus",
        "exam_success",
        "gomti_chakra",
    ]
    for cat in categories:
        remedy = get_special_remedy(cat, "bn")
        assert remedy is not None
        assert "title" in remedy and len(remedy["title"]) > 0
        assert len(remedy["items"]) >= 1


def test_annual_horoscope_engine_generation():
    """Verify complete report generation with 6 pillars, 4 quarters, and digital seal."""
    report = generate_annual_lal_kitab_report(
        date_of_birth="1995-05-15",
        time_of_birth="14:30",
        latitude=22.5726,
        longitude=88.3639,
        timezone_offset=5.5,
        city_name="Kolkata",
        client_name="Test Seeker",
        target_year=2026,
        language="bn",
        primary_focus="finance",
    )

    assert report["report_id"].startswith("ASTRA-LK-2026-")
    assert report["target_year"] == 2026
    assert report["language"] == "bn"
    assert 5 <= report["overall_score"] <= 95

    # 6 Life Pillars
    assert len(report["pillars"]) == 6
    pillar_ids = [p["id"] for p in report["pillars"]]
    assert "career" in pillar_ids
    assert "finance" in pillar_ids
    assert "health" in pillar_ids
    assert "love" in pillar_ids
    assert "family" in pillar_ids
    assert "luck" in pillar_ids

    # 4 Quarters
    assert len(report["quarters"]) == 4

    # Varshphal 9 Planets
    assert len(report["varshphal_planets"]) == 9

    # Shubh and Ashubh Phal
    natures = [p["nature"] for p in report["varshphal_planets"]]
    assert len(report["shubh_phal"]) == natures.count("shubh")
    assert len(report["ashubh_phal"]) == natures.count("ashubh")

    # Primary Mahaupay & Gomti Chakra
    assert report["primary_mahaupay"] is not None
    assert len(report["gomti_chakra_remedies"]) == 8

    # Royal Digital Seal
    assert "report_id" in report["digital_seal"]
    assert "seal_motto" in report["digital_seal"]
    assert "authenticity_hash" in report["digital_seal"]


@pytest.mark.asyncio
async def test_annual_horoscope_api_endpoint():
    """Verify the POST /api/v1/astrology/horoscope/annual-lal-kitab endpoint works."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "date_of_birth": "1992-08-18",
            "time_of_birth": "10:15",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone": 5.5,
            "city_name": "New Delhi",
            "target_year": 2026,
            "language": "hi",
            "primary_focus": "career",
        }
        resp = await client.post("/api/v1/astrology/horoscope/annual-lal-kitab", json=payload)
        assert resp.status_code == 200, f"Failed: {resp.text}"
        data = resp.json()["data"]
        assert data["target_year"] == 2026
        assert data["language"] == "hi"
        assert len(data["pillars"]) == 6
        assert len(data["gomti_chakra_remedies"]) == 8



@pytest.mark.parametrize("language", ["en", "bn", "hi"])
def test_annual_certificate_is_solar_return_on_the_live_site(language, monkeypatch):
    """The certificate is a Tajika Solar Return, not the 1952 Lal Kitab Varshphal,
    and its QR code must open the live site, not the retired Vercel domain."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "FRONTEND_URL", "https://divinlink.com/")
    report = generate_annual_lal_kitab_report(
        date_of_birth="1995-05-15",
        time_of_birth="14:30",
        latitude=22.5726,
        longitude=88.3639,
        timezone_offset=5.5,
        city_name="Kolkata",
        client_name="Test Seeker",
        target_year=2026,
        language=language,
        primary_focus="finance",
    )
    seal = report["digital_seal"]
    assert seal["verification_url"] == (
        f"https://divinlink.com/verify/annual-report/{seal['report_id']}"
    )
    assert "vercel.app" not in seal["verification_url"]
    for lal_kitab in ("Lal Kitab", "लाल किताब", "লাল কিতাব"):
        assert lal_kitab not in seal["seal_title"]


# ------------------------------------------------- the year is worked out per person


def _report(**over):
    args = {
        "date_of_birth": "1995-08-15",
        "time_of_birth": "10:30",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "timezone_offset": 5.5,
        "target_year": 2027,
        "language": "en",
        **over,
    }
    return generate_annual_lal_kitab_report(**args)


def test_year_matches_the_paid_varshphal_report():
    """The screen and the paid PDF must never name a different Year Lord or month."""
    from app.models.report_store import ReportPerson
    from app.services.report_store.varshphal_pdf import build_varshphal_data

    person = ReportPerson(
        name="A", day=15, month=8, year=1995, hour=10, minute=30,
        latitude=22.5726, longitude=88.3639, timezone=5.5, timezone_name="Asia/Kolkata",
    )  # fmt: skip
    paid = build_varshphal_data(person, 2027, "en")
    chart = paid["varshas"][-1]["chart"]
    year = _report()["year_ahead"]
    assert year["year_lord"]["planet"] == chart["year_lord"]
    assert year["muntha"]["house"] == chart["muntha_house"]
    assert [m["tone"] for m in year["months"]] == [m["band"] for m in paid["months"]]
    assert [m["lords"] for m in year["months"]] == [m["lords"] for m in paid["months"]]


def test_periods_cover_the_year_without_gap_or_overlap():
    from datetime import date, timedelta

    year = _report()["year_ahead"]
    periods = year["periods"]
    for a, b in zip(periods, periods[1:], strict=False):
        assert date.fromisoformat(b["start"]) == date.fromisoformat(a["end"]) + timedelta(days=1)
    assert periods[0]["start"] <= "2027-01-01"
    assert periods[-1]["end"] >= "2027-12-31"


def test_good_and_careful_days_follow_moon_and_star():
    """Rechecked here from the ephemeris, not from the engine's own tables."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from app.services.astrology import gochar

    report = _report()
    ist = ZoneInfo("Asia/Kolkata")
    birth = gochar.positions_at(datetime(1995, 8, 15, 10, 30, tzinfo=ist))["Moon"]["longitude"]
    for month in report["year_ahead"]["months"]:
        assert not set(month["good_days"]) & set(month["care_days"])
        for kind in ("good_days", "care_days"):
            for day in month[kind]:
                when = datetime(2027, month["month"], day, 12, tzinfo=ist)
                moon = gochar.positions_at(when)["Moon"]["longitude"]
                house = (int(moon // 30) - int(birth // 30)) % 12 + 1
                star = int(moon * 27 // 360) - int(birth * 27 // 360)
                tara = star % 27 % 9 + 1
                if kind == "good_days":
                    assert house in (1, 3, 6, 7, 10, 11) and tara in (2, 4, 6, 8, 9)
                else:
                    assert house in (4, 8, 12) and tara in (3, 5, 7)


def test_two_people_get_two_different_years():
    a, b = _report(), _report(date_of_birth="1988-02-29", time_of_birth="23:50")
    assert a["annual_summary"] != b["annual_summary"]
    assert [p["analysis"] for p in a["pillars"]] != [p["analysis"] for p in b["pillars"]]
    assert [q["favorable_dates"] for q in a["quarters"]] != [q["favorable_dates"] for q in b["quarters"]]
    assert [p["score"] for p in a["pillars"]] != [p["score"] for p in b["pillars"]]


@pytest.mark.parametrize("language", ["bn", "hi"])
def test_year_text_is_fully_in_the_chosen_language(language):
    """No Latin letters may be left in what the person reads."""
    import re

    report = _report(language=language)
    year = report["year_ahead"]
    shown = [report["annual_summary"], *report["shubh_phal"], *report["ashubh_phal"]]
    shown += [p[k] for p in report["pillars"] for k in ("title", "status", "analysis", "key_months")]
    shown += [
        q[k]
        for q in report["quarters"]
        for k in ("title", "dates", "theme", "guidance", "favorable_dates", "caution_dates")
    ]
    shown += [m[k] for m in year["months"] for k in ("name", "tone_label", "text")]
    shown += [p[k] for p in year["periods"] for k in ("planet", "tone_label", "meaning", "house_theme")]
    shown += [s[k] for s in year["sahams"] for k in ("label", "sign", "lord", "tone_label")]
    shown += [b[k] for b in year["office_bearers"] for k in ("role", "planet")]
    shown += [p["title"] for p in report["varshphal_planets"]]
    latin = [text for text in shown if re.search(r"[A-Za-z]", text)]
    assert latin == []
    if language == "bn":
        assert not [t for t in shown if re.search(r"[0-9]", t)]


@pytest.mark.parametrize(
    "over",
    [
        {"date_of_birth": "2027-03-10"},  # born in the year asked for
        {"date_of_birth": "2000-02-29"},
        {"latitude": 51.5, "longitude": -0.12, "timezone_offset": 1.0},
        {"latitude": -33.87, "longitude": 151.2, "timezone_offset": 10.0, "time_of_birth": "00:00"},
    ],
)
def test_unusual_births_still_give_a_full_year(over):
    report = _report(**over)
    assert len(report["year_ahead"]["months"]) == 12
    assert len(report["quarters"]) == 4
    assert all(5 <= p["score"] <= 95 for p in report["pillars"])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "over", [{"target_year": 1980}, {"date_of_birth": "1995-02-30"}, {"time_of_birth": "25:10"}]
)
async def test_impossible_details_are_refused(over):
    payload = {"date_of_birth": "1995-08-15", "time_of_birth": "10:30", "target_year": 2027, **over}
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/astrology/horoscope/annual-lal-kitab", json=payload)
    assert resp.status_code == 422
