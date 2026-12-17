"""Tests for endpoints defined in App and newly implemented in Backend."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_panchang_daily_endpoint(client: AsyncClient):
    params = {
        "date": "2026-10-20",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "timezone": 5.5,
        "language": "bn",
    }
    res = await client.get("/api/v1/astrology/panchang/daily", params=params)
    assert res.status_code == 200
    body = res.json()
    # Must honor the requested ?date=2026-10-20 (Tuesday -> মঙ্গলবার), NOT silently default to today!
    assert "2026-10-20" in body["message"]
    data = body["data"]
    assert data["vara"] == "মঙ্গলবার"
    assert "tithi" in data
    assert "nakshatra" in data
    assert "yoga" in data
    assert "karana" in data
    assert "sunrise" in data
    assert "sunset" in data
    assert "abhijit_muhurat" in data
    assert "rahu_kaal" in data
    assert data["brahma_muhurat"] != ""
    assert data["vijaya_muhurat"] != ""
    assert data["godhuli_muhurat"] != ""
    assert data["durmuhurat"] != ""
    assert data["vikram_samvat"] >= 2080
    assert data["shaka_samvat"] >= 1945
    assert data["bengali_year"] >= 1430
    assert data["hindu_month_amanta"] != ""
    assert data["ritu"] != ""
    assert data["ayana"] != ""


@pytest.mark.asyncio
async def test_purohit_catalog_not_found_clean_404(client: AsyncClient):
    res = await client.get("/api/v1/purohits/non-existent-purohit-12345/catalog")
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_shop_order_track_not_found(client: AsyncClient):
    res = await client.get("/api/v1/shop/orders/NONEXISTENT999/track")
    assert res.status_code == 404
