"""Tests for Drik-Panchang Vedic Festival Calendar calculation service and endpoints."""

from datetime import date

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services.astrology.festival_calculator import (
    calculate_festivals_for_year,
    get_festival_calendar,
)
from app.services.report_store.pdf_helpers import local_times


def test_festival_calculation_2026_drik_accuracy():
    """Verify 2026 Drik dates (fixes Adhika Jyeshtha & Krishna-paksha month shifts)."""
    festivals = calculate_festivals_for_year(2026)
    by_id = {f.id: f for f in festivals}

    assert len(festivals) >= 90
    assert by_id["makar-sankranti"].date == "2026-01-14"
    assert by_id["vasant-panchami"].date == "2026-01-23"
    assert by_id["maha-shivaratri"].date == "2026-02-15"
    assert by_id["holi"].date == "2026-03-03"
    assert by_id["chaitra-navratri"].date == "2026-03-19"
    assert by_id["pohela-boishakh"].date == "2026-04-15"
    assert by_id["jagannath-rath-yatra"].date == "2026-07-16"
    assert by_id["raksha-bandhan"].date == "2026-08-28"
    assert by_id["krishna-janmashtami"].date == "2026-09-04"
    assert by_id["ganesh-chaturthi"].date == "2026-09-14"
    assert by_id["mahalaya"].date == "2026-10-10"
    assert by_id["maha-sashthi"].date == "2026-10-17"
    assert by_id["maha-saptami"].date == "2026-10-18"
    assert by_id["durga-puja"].date == "2026-10-19"
    assert by_id["maha-sashthi"].date < by_id["maha-saptami"].date < by_id["durga-puja"].date <= by_id["maha-navami"].date <= by_id["dussehra-vijayadashami"].date
    assert 0 <= by_id["durga-puja"].nakshatra_index <= 26
    assert 0 <= by_id["durga-puja"].moon_rashi_index <= 11
    assert by_id["makar-sankranti"].calculation_basis == "solar_ingress"
    assert "Sandhi Puja" in by_id["durga-puja"].muhurat["en"]
    assert "Ashtami" in by_id["durga-puja"].parana["en"]
    assert by_id["nil-shashthi"].date == "2026-04-13"
    assert by_id["charak-puja"].date == "2026-04-14"
    assert by_id["vat-savitri"].date == "2026-05-16"
    assert by_id["vipattarini-vrat"].date in ("2026-07-18", "2026-07-21")
    assert by_id["kali-puja"].date == "2026-11-08"
    assert "Nishita Kaal" in by_id["kali-puja"].muhurat["en"]
    assert by_id["diwali"].date == "2026-11-08"
    assert by_id["chhath-puja"].date == "2026-11-15"
    assert by_id["gita-jayanti"].date == "2026-12-20"
    assert "Dwadashi Parana" in by_id["gita-jayanti"].parana["en"]

    # Chronological ordering
    dates = [f.date for f in festivals]
    assert dates == sorted(dates)


def test_festival_calculation_2025_2027_and_ekadashi_eclipse():
    """Verify multi-year accuracy, Ekadashi Parana, Eclipses & Adhika Masa."""
    f2025 = {f.id: f for f in calculate_festivals_for_year(2025)}
    assert f2025["vasant-panchami"].date == "2025-02-02"
    assert f2025["holi"].date == "2025-03-14"
    assert f2025["diwali"].date == "2025-10-20"

    f2027 = {f.id: f for f in calculate_festivals_for_year(2027)}
    assert f2027["vasant-panchami"].date == "2027-02-11"
    assert f2027["holi"].date == "2027-03-22"
    assert f2027["diwali"].date == "2027-10-29"

    ekadashis = [f for f in f2027.values() if f.category == "ekadashi" or f.id == "gita-jayanti"]
    assert len(ekadashis) >= 24
    assert all(e.parana.get("en") for e in ekadashis)
    assert all("Punya Kaal" not in e.muhurat.get("en", "") for e in ekadashis)

    pradoshs = [f for f in f2027.values() if f.category == "pradosh"]
    assert len(pradoshs) >= 24
    assert all("Pradosh Kaal" in p.muhurat.get("en", "") for p in pradoshs)

    sankashtis = [f for f in f2027.values() if f.id.startswith("sankashti-")]
    assert len(sankashtis) >= 11
    assert all("Moonrise" in s.muhurat.get("en", "") for s in sankashtis)

    vinayakas = [f for f in f2027.values() if f.id.startswith("vinayaka-")]
    assert len(vinayakas) >= 11
    assert all("Madhyahna" in v.muhurat.get("en", "") for v in vinayakas)

    masik_shiv = [f for f in f2027.values() if f.id.startswith("shivaratri-")]
    assert len(masik_shiv) >= 11
    assert all("Nishita Kaal" in m.muhurat.get("en", "") for m in masik_shiv)

    purnimas = [
        f for f in f2027.values()
        if f.category == "purnima"
        or f.id in ("hanuman-jayanti", "holi", "guru-purnima", "raksha-bandhan", "kojagari-lakshmi-puja")
    ]
    assert len(purnimas) >= 12
    assert all("lemon" in p.remedy.get("en", "").lower() for p in f2027.values() if p.category == "purnima")

    amavasyas = [
        f for f in f2027.values()
        if f.category == "amavasya"
        or f.id in ("mahalaya", "diwali", "vat-savitri")
    ]
    assert len(amavasyas) >= 12
    assert all("Ashwattha" in a.remedy.get("en", "") for a in f2027.values() if a.category == "amavasya")

    eclipses_2026 = [f for f in calculate_festivals_for_year(2026) if f.category == "eclipse"]
    assert len(eclipses_2026) == 4
    assert all("Sutak" in e.caution.get("en", "") for e in eclipses_2026)


def test_tradition_amanta_vs_purnimanta_and_timezone():
    """Verify Amanta vs Purnimanta month naming and dynamic location Muhurat."""
    am_cal = get_festival_calendar(2026, ref_date=date(2026, 12, 18), tradition="amanta")
    pu_cal = get_festival_calendar(2026, ref_date=date(2026, 12, 18), tradition="purnimanta")

    assert am_cal.next_upcoming is not None
    assert am_cal.next_upcoming.id == "gita-jayanti"
    assert am_cal.next_upcoming.date == "2026-12-20"

    am_diw = next(f for f in am_cal.festivals if f.id == "diwali")
    pu_diw = next(f for f in pu_cal.festivals if f.id == "diwali")
    assert am_diw.date == pu_diw.date == "2026-11-08"
    assert am_diw.hindu_month["en"] == "Ashvina"
    assert pu_diw.hindu_month["en"] == "Kartika"

    london_cal = get_festival_calendar(
        2026, ref_date=date(2026, 12, 18), city="London, UK", latitude=51.5074, longitude=-0.1278, timezone_name="Europe/London"
    )
    lon_diw = next(f for f in london_cal.festivals if f.id == "diwali")
    assert lon_diw.muhurat["en"] != am_diw.muhurat["en"]


@pytest.mark.asyncio
async def test_festivals_api_endpoints():
    """Test public GET /api/v1/astrology/festivals and /festivals/upcoming endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(
            "/api/v1/astrology/festivals?year=2026&ref_date=2026-12-18&tradition=purnimanta"
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["year"] == 2026
        assert data["total_count"] >= 90
        assert data["next_upcoming"]["id"] == "gita-jayanti"
        assert data["next_upcoming"]["date"] == "2026-12-20"

        resp_ek = await client.get("/api/v1/astrology/festivals?year=2026&category=ekadashi")
        assert resp_ek.status_code == 200
        assert resp_ek.json()["data"]["total_count"] >= 24

        resp_pu = await client.get("/api/v1/astrology/festivals?year=2026&category=purnima")
        assert resp_pu.status_code == 200
        assert resp_pu.json()["data"]["total_count"] >= 12

        resp_am = await client.get("/api/v1/astrology/festivals?year=2026&category=amavasya")
        assert resp_am.status_code == 200
        assert resp_am.json()["data"]["total_count"] >= 12

        resp_bn = await client.get("/api/v1/astrology/festivals?year=2026&category=bengali")
        assert resp_bn.status_code == 200
        assert resp_bn.json()["data"]["total_count"] >= 12

        resp_up = await client.get(
            "/api/v1/astrology/festivals/upcoming?ref_date=2026-11-19&limit=5"
        )
        assert resp_up.status_code == 200
        up_data = resp_up.json()["data"]
        assert len(up_data) == 5
        for item in up_data:
            assert date.fromisoformat(item["date"]) >= date(2026, 11, 19)


def _year(year: int, **place) -> dict:
    return {f.id: f for f in calculate_festivals_for_year(year, date(2026, 12, 26), **place)}


DELHI = {"latitude": 28.6139, "longitude": 77.209}


def test_days_that_hang_on_a_finer_rule():
    """Rohini at midnight moves Janmashtami, and a few minutes of Pratipada do not start Navratri."""
    y27 = _year(2027)
    assert y27["krishna-janmashtami"].date == "2027-08-25"
    assert "Rohini" in y27["krishna-janmashtami"].note["en"]
    assert y27["sharad-navratri"].date == "2027-09-30"
    assert y27["durga-puja"].date == "2027-10-08"
    assert "৮ অক্টোবর" in y27["durga-puja"].parana["bn"]
    assert "10 October" in y27["dussehra-vijayadashami"].note["en"]
    assert _year(2025)["krishna-janmashtami"].date == "2025-08-15"


def test_ekadashi_fast_is_broken_inside_dwadashi_and_after_hari_vasara():
    putrada = next(f for f in _year(2027, **DELHI).values() if f.date == "2027-01-18" and f.category == "ekadashi")
    parana = next(t for t in putrada.times if t.id == "parana")
    # Hari Vasara ends about 1 PM that day, so the fast is broken in the afternoon.
    assert parana.start.startswith("2027-01-19T13:3")
    assert parana.end and parana.end.startswith("2027-01-19T15:4")
    assert "19 January" in putrada.note["en"]
    # 2025's well-known split: householders on 1 November, Vaishnavas on the 2nd.
    prabodhini = _year(2025, **DELHI)["devutthana-ekadashi"]
    assert prabodhini.date == "2025-11-01" and "2 November" in prabodhini.note["en"]
    for f in _year(2027).values():
        for t in f.times:
            assert t.end is None or t.end > t.start, (f.id, t)


def test_rakhi_window_and_sankranti_hours():
    y27 = _year(2027)
    rakhi = next(t for t in y27["raksha-bandhan"].times if t.id == "puja")
    assert (rakhi.start[11:16], rakhi.end[11:16]) == ("05:15", "12:59")
    assert not y27["raksha-bandhan"].caution and "16 August" in y27["raksha-bandhan"].note["en"]
    # The Sun enters Capricorn after dark, so the holy hours are the next day's.
    assert y27["makar-sankranti"].date == "2027-01-15"
    kumbha = next(f for f in y27.values() if f.id.startswith("sankranti-10-"))
    assert kumbha.hindu_month["en"] == "Magha"
    assert kumbha.times[0].end == kumbha.times[1].start  # before the entry for a fixed sign


def test_calendar_years_turn_on_their_own_days():
    y27 = _year(2027)
    assert y27["makar-sankranti"].samvat["en"] == "Vikram Samvat 2083 · Shaka 1948 · Bengali year 1433"
    assert y27["chaitra-navratri"].samvat["en"].endswith("Shaka 1949 · Bengali year 1433")
    assert y27["pohela-boishakh"].samvat["en"].endswith("Bengali year 1434")


def test_eclipses_are_for_the_chosen_place():
    kolkata = _year(2027)["surya-grahan-2027-08-02"]
    assert kolkata.eclipse and kolkata.eclipse.type == "total"
    assert kolkata.eclipse.local_type == "partial" and 0.1 < kolkata.eclipse.magnitude < 0.2
    assert "4:15 PM" in kolkata.muhurat["en"] and "Sutak begins at 4:15 AM" in kolkata.caution["en"]
    unseen = _year(2027)["surya-grahan-2027-02-06"]
    assert unseen.eclipse and not unseen.eclipse.visible
    assert "no Sutak" in unseen.caution["en"] and not any(t.id == "sutak" for t in unseen.times)
    luxor = _year(2027, latitude=25.687, longitude=32.639, timezone_name="Africa/Cairo")
    assert luxor["surya-grahan-2027-08-02"].eclipse.local_type == "total"
    types = {i: f.eclipse.type for i, f in _year(2026).items() if f.eclipse}
    assert types == {
        "surya-grahan-2026-02-17": "annular",
        "chandra-grahan-2026-03-03": "total",
        "surya-grahan-2026-08-12": "total",
        "chandra-grahan-2026-08-28": "partial",
    }


def test_no_lunar_eclipse_is_missed_or_made_smaller():
    # Every umbral eclipse of these years; a slow Moon reaches full 15.6 days after new.
    known = {
        "2025-03-14": "total", "2025-09-07": "total", "2026-03-03": "total", "2026-08-28": "partial",
        "2028-01-12": "partial", "2028-07-06": "partial", "2028-12-31": "total",
        "2029-06-26": "total", "2029-12-20": "total",
    }  # fmt: skip
    found = {
        f.date: f.eclipse
        for y in range(2025, 2030)
        for f in _year(y, latitude=22.5726, longitude=88.3639).values()
        if f.eclipse and f.eclipse.kind == "lunar"
    }
    assert {d: e.type for d, e in found.items() if e} == {
        # In India the one of December 2029 falls after midnight.
        ("2029-12-21" if d == "2029-12-20" else d): kind
        for d, kind in known.items()
    }
    whole = found["2025-09-07"]
    assert whole.local_type == "total" and 1.33 < whole.magnitude < 1.39


@pytest.mark.parametrize("year", [1900, 1999, 2029, 2100])
def test_every_year_the_screen_can_ask_for(year):
    for place in ({}, {"latitude": 64.15, "longitude": -21.94, "timezone_name": "Atlantic/Reykjavik"}):
        items = _year(year, **place)
        assert len(items) > 120
        for f in items.values():
            for field in (f.name, f.muhurat, f.samvat, f.hindu_month):
                assert all(field.get(k) for k in ("en", "bn", "hi")), f.id


def test_dark_half_ekadashis_carry_the_right_names():
    names = {f.date: f.name["en"] for f in _year(2027).values() if f.category == "ekadashi"}
    assert names["2027-01-03"] == "Saphala Ekadashi"
    assert names["2027-02-02"] == "Shattila Ekadashi"
    assert names["2027-03-03"] == "Vijaya Ekadashi"
    assert names["2027-11-24"] == "Utpanna Ekadashi"


def test_mantras_reach_the_pdf_in_the_readers_script():
    from app.services.report_store.pdf_helpers import mantra_text

    assert mantra_text("॥ ॐ नमः शिवाय ॥", "bn") == "॥ ওঁ নমঃ শিবায় ॥"
    assert mantra_text("॥ ॐ नमः शिवाय ॥", "en") == "|| Oṃ namaḥ śivāya ||"
    for f in _year(2027).values():
        assert not any("\u0900" <= c <= "\u0963" for c in mantra_text(f.shloka, "bn"))
        assert not any(0x900 <= ord(c) <= 0x9FF for c in mantra_text(f.shloka, "en")), f.shloka


def test_the_websites_kp_name_is_the_kp_ayanamsa():
    def signs(name: str) -> list[str]:
        year = calculate_festivals_for_year(2027, ayanamsa=name)
        return [f.id + f.date for f in year] + [str(f.nakshatra_index) for f in year]

    assert signs("kp") == signs("krishnamurti")


def test_pdf_times_are_said_in_the_readers_language():
    text = "5:02 PM – 12:10 AM (+1d) | 6:15 AM"
    assert local_times(text, "en") == "5:02 PM – 12:10 AM (next day) | 6:15 AM"
    assert local_times(text, "bn") == "বিকেল ৫:০২ – রাত ১২:১০ (পরদিন) | সকাল ৬:১৫"
    assert local_times(text, "hi") == "शाम ५:०२ – रात १२:१० (अगले दिन) | सुबह ६:१५"
