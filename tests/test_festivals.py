"""Tests for Drik-Panchang Vedic Festival Calendar calculation service and endpoints."""

from datetime import date

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services.astrology.festival_calculator import (
    calculate_festivals_for_year,
    get_festival_calendar,
    get_upcoming_festivals,
)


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
    assert by_id["maha-sashthi"].date == "2026-10-16"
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
