"""Tests for Vedic Muhurat calculation endpoint."""

import re
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.schemas.astrology import MuhuratRequest
from app.services.astrology import muhurat_rules as rules
from app.services.astrology.muhurat_engine import MILESTONES_CANON, calculate_muhurat_report
from app.services.report_store.pdf_helpers import tone_class


@pytest.mark.asyncio
async def test_get_muhurat_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        params = {
            "date": "2026-11-23",
            "latitude": 22.5726,
            "longitude": 88.3639,
            "timezone": 5.5,
            "language": "bn",
        }
        res = await client.get("/api/v1/astrology/muhurat", params=params)
        assert res.status_code == 200
        data = res.json()["data"]

        # Check core attributes
        assert data["date"] == "2026-11-23"
        assert "sunrise" in data
        assert "sunset" in data
        assert "solar_noon" in data
        assert data["day_duration_hours"] > 0
        assert data["night_duration_hours"] > 0

        # Check core windows
        assert data["abhijit"]["quality"] == "super_auspicious"
        assert data["rahu_kaal"]["quality"] == "inauspicious"
        assert data["yamaganda"]["quality"] == "inauspicious"
        assert data["gulika_kaal"]["quality"] == "remedial"
        assert data["brahma_muhurat"]["quality"] == "super_auspicious"

        # Check Choghadiyas (8 day + 8 night = 16)
        assert len(data["choghadiyas"]) == 16
        day_choghadiyas = [c for c in data["choghadiyas"] if c["period_type"] == "day"]
        night_choghadiyas = [c for c in data["choghadiyas"] if c["period_type"] == "night"]
        assert len(day_choghadiyas) == 8
        assert len(night_choghadiyas) == 8

        # Check Horas (24 total)
        assert len(data["horas"]) == 24

        # Check Milestone Guidance + Amrit Kaal + Localized Nakshatra
        assert data["amrit_kaal"] is not None
        assert data["amrit_kaal"]["formatted"] != ""
        assert data["panchang_summary"]["nakshatra"] != ""
        assert len(data["milestone_muhurats"]) >= 8
        vivah = next(m for m in data["milestone_muhurats"] if m["id"] == "vivah")
        assert "name" in vivah
        assert vivah["today_compatibility"] in ("Favorable", "Moderate", "Avoid")


@pytest.mark.asyncio
async def test_post_muhurat_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "date": "2026-04-14",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone": 5.5,
            "language": "hi",
        }
        res = await client.post("/api/v1/astrology/muhurat", json=payload)
        assert res.status_code == 200
        data = res.json()["data"]
        assert data["date"] == "2026-04-14"
        assert len(data["core_windows"]) >= 6


def _day(date: str | None, lang: str = "en", **place):
    return calculate_muhurat_report(MuhuratRequest(date=date, language=lang, **place))


def test_rules_match_the_canon_they_were_taken_from():
    for m in MILESTONES_CANON:
        assert set(rules.say_nakshatras(m["id"], "en").split(", ")) == set(m["best_nakshatras"].split(", "))
        assert all(name in m["best_tithis"] for name in rules.say_tithis(m["id"], "en").split(": ")[-1].split(", "))
        assert all(name in m["best_vara"] for name in rules.say_varas(m["id"], "en").split(", "))
        assert all(slot.title() in m["best_choghadiya"] for slot in rules.BEST_CHOGHADIYAS[m["id"]])


def test_a_good_weekday_alone_does_not_make_the_day():
    seen = set()
    for n in range(60):
        date = (datetime(2027, 1, 16) + timedelta(days=n)).strftime("%Y-%m-%d")
        for m in _day(date).milestone_muhurats:
            states = {c.id: c.state for c in m.checks}
            bad = "bad" in states.values()
            if m.today_compatibility == "Favorable":
                assert states["nakshatra"] == "good" and not bad, (date, m.id)
                assert "good" in (states["vara"], states["tithi"])
            if bad:
                assert m.today_compatibility != "Favorable", (date, m.id)
            seen.add(m.today_compatibility)
    assert seen == {"Favorable", "Moderate", "Avoid"}


def test_best_times_keep_clear_of_what_the_day_forbids():
    def minutes(text: str) -> int:
        t = datetime.strptime(text, "%I:%M %p")
        return t.hour * 60 + t.minute

    offered = 0
    for n in range(40):
        date = (datetime(2027, 2, 10) + timedelta(days=n)).strftime("%Y-%m-%d")
        d = _day(date, latitude=28.61, longitude=77.21)
        blocked = [(minutes(w.start_time), minutes(w.end_time)) for w in (d.rahu_kaal, d.yamaganda)]
        for m in d.milestone_muhurats:
            if m.today_compatibility == "Avoid":
                assert m.best_times == []
            for a, b in zip(m.best_times, m.best_times[1:], strict=False):
                assert a.end_min <= b.start_min
            for t in m.best_times:
                offered += 1
                assert t.end_min - t.start_min >= 14
                assert all(t.end_min <= a + 1 or t.start_min >= b - 1 for a, b in blocked), (date, m.id, t)
    assert offered > 100


def test_nothing_is_running_on_another_day_and_today_is_the_readers():
    now = datetime.now(timezone.utc)
    far = _day((now + timedelta(days=40)).strftime("%Y-%m-%d"))
    assert not any(x.is_active for x in [*far.core_windows, *far.durmuhurat, *far.choghadiyas, *far.horas])
    for zone in (-11.0, 5.5, 13.0):
        assert _day(None, timezone=zone).date == (now + timedelta(hours=zone)).strftime("%Y-%m-%d")
    today, before = _day(None), _day((now + timedelta(hours=5.5, days=-1)).strftime("%Y-%m-%d"))
    assert sum(x.is_active for x in [*today.choghadiyas, *before.choghadiyas]) == 1
    assert sum(x.is_active for x in [*today.horas, *before.horas]) == 1


@pytest.mark.parametrize("lang", ["bn", "hi"])
def test_muhurat_keeps_to_one_language(lang):
    latin = re.compile(r"[A-Za-z]{2,}")
    for date in ("2026-12-26", "2027-02-24", "2027-01-20", "2026-08-10"):
        d = _day(date, lang)
        texts = [d.disha_shoola["name"], d.disha_shoola["remedy"]]
        texts += [x for w in [*d.core_windows, *d.durmuhurat] for x in [*w.activities_recommended, *w.activities_prohibited, w.description[lang]]]
        texts += [x for h in d.horas for x in (h.nature, h.activities)]
        for m in d.milestone_muhurats:
            texts += [m.best_nakshatras, m.best_tithis, m.best_vara, m.best_choghadiya, m.caution, m.scripture_ref, m.note, m.today_reason[lang]]
            texts += [x for c in m.checks for x in (c.label, c.value)] + [t.name for t in m.best_times]
        for text in texts:
            assert not latin.search(re.sub(r"\b[AP]M\b", "", text)), text


def test_an_inauspicious_window_is_not_painted_green():
    assert tone_class("inauspicious") == tone_class("Unfavourable") == "bad"
    assert tone_class("super_auspicious") == "good"
