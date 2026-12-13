from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.services.astrology.geocoder import _RAW_CACHE, geocode_place


@pytest.mark.asyncio
async def test_geocode_deulia():
    results = await geocode_place("Deulia")
    assert len(results) > 0
    first = results[0]
    assert "Deulia" in first["place"]
    assert first["timezone_name"] == "Asia/Kolkata"
    assert first["timezone"] == 5.5
    assert first["latitude"] > 20.0
    assert first["longitude"] > 85.0


@pytest.mark.asyncio
async def test_geocode_kolaghat():
    results = await geocode_place("Kolaghat")
    assert len(results) > 0
    first = results[0]
    assert "Kolaghat" in first["place"]
    assert first["timezone_name"] == "Asia/Kolkata"
    assert first["timezone"] == 5.5


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "expected_country", "expected_tz_name", "expected_offset"),
    [
        ("Sydney", "Australia", "Australia/Sydney", None),
        ("Sydney, Australia", "Australia", "Australia/Sydney", None),
        ("Melbourne VIC", "Australia", "Australia/Melbourne", None),
        ("Rockdale", "Australia", "Australia/Sydney", None),
        ("Parramatta", "Australia", "Australia/Sydney", None),
        ("Brisbane", "Australia", "Australia/Brisbane", 10.0),
        ("Perth", "Australia", "Australia/Perth", 8.0),
        ("Kathmandu", "Nepal", "Asia/Kathmandu", 5.75),
        ("Pokhara", "Nepal", "Asia/Kathmandu", 5.75),
        ("Chitwan", "Nepal", "Asia/Kathmandu", 5.75),
        ("Bharatpur, Nepal", "Nepal", "Asia/Kathmandu", 5.75),
        ("Birgunj", "Nepal", "Asia/Kathmandu", 5.75),
        ("Damak", "Nepal", "Asia/Kathmandu", 5.75),
        ("Bhaktapur", "Nepal", "Asia/Kathmandu", 5.75),
        ("Itahari", "Nepal", "Asia/Kathmandu", 5.75),
        ("কাঠমান্ডু", "Nepal", "Asia/Kathmandu", 5.75),
        ("সিডনি", "Australia", "Australia/Sydney", None),
    ],
)
async def test_international_locations_resolve_offline(
    query: str,
    expected_country: str,
    expected_tz_name: str,
    expected_offset: float | None,
):
    """Major international cities/suburbs resolve instantaneously without network calls."""
    _RAW_CACHE.clear()
    with (
        patch("app.services.astrology.geocoder._fetch_open_meteo", AsyncMock(return_value=[])),
        patch("app.services.astrology.geocoder._fetch_photon", AsyncMock(return_value=[])),
        patch("app.services.astrology.geocoder._fetch_nominatim", AsyncMock(return_value=[])),
    ):
        results = await geocode_place(query, year=1995, month=7, day=15)

    assert len(results) > 0, f"No results for {query!r}"
    first = results[0]
    assert first["country"] == expected_country, f"Expected {expected_country}, got {first}"
    assert first["timezone_name"] == expected_tz_name
    if expected_offset is not None:
        assert first["timezone"] == expected_offset


@pytest.mark.asyncio
async def test_sydney_dst_varies_by_birth_date():
    """Date-independent raw cache must still compute summer (+11) vs winter (+10) DST offsets."""
    _RAW_CACHE.clear()
    summer = await geocode_place("Sydney", year=1995, month=1, day=15)
    winter = await geocode_place("Sydney", year=1995, month=7, day=15)
    assert summer[0]["timezone"] == 11.0
    assert summer[0]["is_dst"] is True
    assert winter[0]["timezone"] == 10.0
    assert winter[0]["is_dst"] is False


@pytest.mark.asyncio
async def test_geo_search_api_endpoint(client: AsyncClient):
    resp = await client.get("/api/v1/astrology/geo-search", params={"q": "Deulia"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert len(data) > 0
    assert any("Deulia" in item["place"] for item in data)

    resp_au = await client.get(
        "/api/v1/astrology/geo-search",
        params={"q": "Sydney, Australia", "year": 1995, "month": 1, "day": 15},
    )
    assert resp_au.status_code == 200
    au_data = resp_au.json()["data"]
    assert au_data and au_data[0]["country"] == "Australia"
    assert au_data[0]["timezone"] == 11.0


@pytest.mark.asyncio
async def test_ambiguous_small_town_fans_out_for_all_state_matches():
    """Small towns with <5 offline hits (e.g. Anandpur) must also include remote state matches."""
    _RAW_CACHE.clear()
    mock_open_meteo = AsyncMock(
        return_value=[
            {
                "display_name": "Anandpur, Madhya Pradesh, India",
                "place": "Anandpur",
                "city": "Anandpur",
                "state": "Madhya Pradesh",
                "country": "India",
                "country_code": "IN",
                "population": 12000,
                "latitude": 24.16,
                "longitude": 77.31,
                "_source": "open_meteo",
            }
        ]
    )
    with (
        patch("app.services.astrology.geocoder._read_redis_geo", AsyncMock(return_value=None)),
        patch("app.services.astrology.geocoder._write_redis_geo", AsyncMock(return_value=None)),
        patch("app.services.astrology.geocoder._fetch_open_meteo", mock_open_meteo),
        patch("app.services.astrology.geocoder._fetch_photon", AsyncMock(return_value=[])),
        patch("app.services.astrology.geocoder._fetch_nominatim", AsyncMock(return_value=[])),
    ):
        results = await geocode_place("anandpur")

    states = {r.get("state") for r in results}
    assert "Odisha" in states
    assert "Punjab" in states
    assert "Madhya Pradesh" in states
    assert mock_open_meteo.await_count == 1
