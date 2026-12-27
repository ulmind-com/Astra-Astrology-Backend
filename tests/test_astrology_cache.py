"""Comprehensive safety, quota, stampede, and billing-isolation tests for L1/L2 caching."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.core import cache_keys
from app.core import redis as redis_mod
from app.core.redis import cached_fetch, clear_l1_cache, get_cache_stats
from app.schemas.astrology import (
    DailyHoroscopeRequest,
    KundliCalculateRequest,
    MuhuratRequest,
)


@pytest.fixture(autouse=True)
def _reset_cache_state(monkeypatch: pytest.MonkeyPatch):
    clear_l1_cache()
    monkeypatch.setattr(redis_mod, "_l2_cmd_day", "")
    monkeypatch.setattr(redis_mod, "_l2_cmd_count", 0)
    monkeypatch.setattr(redis_mod, "_l2_quota_warned_day", "")
    yield
    clear_l1_cache()


class _FakeRedis:
    def __init__(self, *, fail_get: bool = False, fail_set: bool = False):
        self.store: dict[str, str] = {}
        self.gets = 0
        self.sets = 0
        self.fail_get = fail_get
        self.fail_set = fail_set

    async def get(self, key: str):
        self.gets += 1
        if self.fail_get:
            raise TimeoutError("Redis GET timed out")
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None):
        self.sets += 1
        if self.fail_set:
            raise RuntimeError("Redis SET failed")
        self.store[key] = value
        return True

    async def delete(self, key: str):
        self.store.pop(key, None)
        return 1


@pytest.mark.asyncio
async def test_l1_byte_bound_true_lru_eviction(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(redis_mod, "_MAX_L1_BYTES", 2048)
    monkeypatch.setattr(redis_mod, "_MAX_L1_KEYS", 10)
    monkeypatch.setattr(redis_mod, "_redis_client", None)

    async def _make(payload: str):
        return {"data": payload}

    with patch("app.core.redis.get_redis", return_value=None):
        await cached_fetch("k1", lambda: _make("a" * 500), ttl_seconds=60, l1_ttl_seconds=60)
        await cached_fetch("k2", lambda: _make("b" * 500), ttl_seconds=60, l1_ttl_seconds=60)
        # Access k1 again so k2 becomes least-recently-used
        await cached_fetch("k1", lambda: _make("fail"), ttl_seconds=60, l1_ttl_seconds=60)
        # Adding k3 (~650 bytes) exceeds 2048 only when pushing past; add another to force eviction
        await cached_fetch("k3", lambda: _make("c" * 700), ttl_seconds=60, l1_ttl_seconds=60)
        await cached_fetch("k4", lambda: _make("d" * 700), ttl_seconds=60, l1_ttl_seconds=60)

    stats = get_cache_stats()
    assert stats["l1_bytes"] <= 2048
    assert "k1" in redis_mod._l1_cache or "k4" in redis_mod._l1_cache
    assert "k2" not in redis_mod._l1_cache


@pytest.mark.asyncio
async def test_l2_gzip_pydantic_roundtrip_and_l1_zero_commands():
    from app.services.astrology.muhurat_engine import calculate_muhurat_report

    fake = _FakeRedis()
    req = MuhuratRequest(
        date="2026-12-27", latitude=22.5726, longitude=88.3639, timezone=5.5, language="en"
    )
    key = cache_keys.muhurat_cache_key(req)
    computes = 0

    async def _compute():
        nonlocal computes
        computes += 1
        return calculate_muhurat_report(req)

    from app.schemas.astrology import MuhuratResponse

    with patch("app.core.redis.get_redis", return_value=fake):
        r1 = await cached_fetch(
            key, _compute, ttl_seconds=600, l1_ttl_seconds=60, model_cls=MuhuratResponse
        )
        assert computes == 1
        assert fake.gets == 1 and fake.sets == 1
        stored = fake.store[key]
        assert isinstance(stored, str) and stored.startswith("__gz__:")
        # Ensure compressed payload is far smaller than raw ~95KB JSON
        assert len(stored) < 30_000

        # Warm L1 hit: zero Redis commands
        r2 = await cached_fetch(
            key, _compute, ttl_seconds=600, l1_ttl_seconds=60, model_cls=MuhuratResponse
        )
        assert computes == 1
        assert fake.gets == 1 and fake.sets == 1
        assert r2.date == r1.date

        # Cold L1 + Warm L2 hit: deserializes BaseModel cleanly without recomputing
        clear_l1_cache()
        r3 = await cached_fetch(
            key, _compute, ttl_seconds=600, l1_ttl_seconds=60, model_cls=MuhuratResponse
        )
        assert computes == 1
        assert fake.gets == 2 and fake.sets == 1
        assert isinstance(r3, MuhuratResponse)
        assert r3.sunrise == r1.sunrise


@pytest.mark.asyncio
async def test_singleflight_stampede_protection():
    computes = 0

    async def _slow():
        nonlocal computes
        computes += 1
        await asyncio.sleep(0.03)
        return {"ok": True, "n": computes}

    with patch("app.core.redis.get_redis", return_value=None):
        results = await asyncio.gather(
            *(
                cached_fetch("stampede:test", _slow, ttl_seconds=60, l1_ttl_seconds=60)
                for _ in range(50)
            )
        )

    assert computes == 1
    assert all(r["n"] == 1 for r in results)


@pytest.mark.asyncio
async def test_daily_l2_quota_shield_and_fail_open(monkeypatch: pytest.MonkeyPatch):
    fake = _FakeRedis()
    monkeypatch.setattr(redis_mod, "_L2_DAILY_CMD_BUDGET", 2)

    calls = 0

    async def _fetch(v: int):
        nonlocal calls
        calls += 1
        return {"v": v}

    with patch("app.core.redis.get_redis", return_value=fake):
        # 1st miss uses 1 GET + 1 SET = 2 commands (reaches budget)
        res1 = await cached_fetch("q:1", lambda: _fetch(1), ttl_seconds=60, l1_ttl_seconds=60)
        assert res1["v"] == 1
        assert fake.gets == 1 and fake.sets == 1

        # 2nd miss hits budget guard: zero additional Redis commands, computes cleanly
        res2 = await cached_fetch("q:2", lambda: _fetch(2), ttl_seconds=60, l1_ttl_seconds=60)
        assert res2["v"] == 2
        assert fake.gets == 1 and fake.sets == 1

    # Timeout/error fail-open test
    broken = _FakeRedis(fail_get=True, fail_set=True)
    monkeypatch.setattr(redis_mod, "_L2_DAILY_CMD_BUDGET", 100)
    with patch("app.core.redis.get_redis", return_value=broken):
        res3 = await cached_fetch("q:3", lambda: _fetch(3), ttl_seconds=60, l1_ttl_seconds=60)
        assert res3["v"] == 3


@pytest.mark.asyncio
async def test_muhurat_live_flags_refresh_without_mutating_cache():
    from datetime import datetime

    from app.services.astrology.muhurat_engine import calculate_muhurat_report

    req = MuhuratRequest(
        date="2026-12-27", latitude=22.5726, longitude=88.3639, timezone=5.5, language="en"
    )
    base = calculate_muhurat_report(req)

    # Simulate 11:35 AM IST -> Abhijit Muhurat (11:16-11:59 AM) active, Brahma Muhurat inactive
    with patch("app.core.cache_keys.datetime") as mock_dt:
        mock_dt.now.return_value = datetime(2026, 12, 27, 6, 5, 0)  # 06:05 UTC = 11:35 IST
        mock_dt.strptime = datetime.strptime
        mock_dt.combine = datetime.combine
        mock_dt.min = datetime.min
        refreshed_noon = cache_keys.refresh_muhurat_live_flags(base, 5.5)

    # Simulate 04:45 AM IST -> Brahma Muhurat active, Abhijit inactive
    with patch("app.core.cache_keys.datetime") as mock_dt:
        mock_dt.now.return_value = datetime(2026, 12, 26, 23, 15, 0)  # 23:15 UTC = 04:45 IST
        mock_dt.strptime = datetime.strptime
        mock_dt.combine = datetime.combine
        mock_dt.min = datetime.min
        refreshed_dawn = cache_keys.refresh_muhurat_live_flags(base, 5.5)

    assert refreshed_noon.abhijit.is_active is True
    assert refreshed_noon.brahma_muhurat.is_active is False
    assert refreshed_dawn.abhijit.is_active is False
    assert refreshed_dawn.brahma_muhurat.is_active is True


@pytest.mark.asyncio
async def test_daily_horoscope_public_vs_personalized_l2_policy():
    pub = DailyHoroscopeRequest(
        date="2026-12-27", latitude=22.5726, longitude=88.3639, timezone=5.5, language="en"
    )
    pers = DailyHoroscopeRequest(
        date="2026-12-27",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        language="en",
        birth_nakshatra_index=5,
    )
    k_pub, use_l2_pub = cache_keys.daily_horoscope_cache_spec(pub)
    k_pers, use_l2_pers = cache_keys.daily_horoscope_cache_spec(pers)
    assert use_l2_pub is True
    assert use_l2_pers is False
    assert k_pub != k_pers


@pytest.mark.asyncio
async def test_kundli_preview_never_poisons_unlock_and_reuses_cache():
    from app.api.v1 import astrology as ast_api
    from app.services import preview_gate
    from app.services.astrology.kundli_service import calculate_kundli

    req = KundliCalculateRequest(
        name="Test Native",
        year=1998,
        month=5,
        day=14,
        hour=8,
        minute=30,
        second=0,
        period="AM",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        timezone_name="Asia/Kolkata",
        language="en",
        preview_mode=True,
    )

    compute_calls = 0
    real_fn = calculate_kundli

    def _counting_kundli(p):
        nonlocal compute_calls
        compute_calls += 1
        return real_fn(p)

    fake_platform = SimpleNamespace(
        kundli_enabled=True,
        kundli_coins=50,
        kundli_pdf_coins=50,
        kundli_topic_enabled=False,
        kundli_topic_coins=0,
        preview_lock_enabled=True,
        guest_preview_limit_per_hour=5,
    )
    fake_user = SimpleNamespace(id="user_test_123")
    tok = preview_gate._FORCE_GATE_IN_TESTS.set(True)
    try:
        with (
            patch("app.core.redis.get_redis", return_value=None),
            patch.object(ast_api, "calculate_kundli", _counting_kundli),
            patch("app.services.settings.get_settings", return_value=fake_platform),
            patch("app.services.wallet._existing_transaction", return_value=None),
            patch("app.services.feature_billing.check_feature_access", return_value=50),
            patch("app.services.feature_billing.debit_feature", return_value=150),
        ):
            # 1. Guest preview -> redacted, computed once
            preview_resp = await ast_api.get_kundli(req, user=None, req=None)
            assert preview_resp.data.is_locked is True
            assert preview_resp.data.is_preview is True
            assert len(preview_resp.data.d10_planets) == 0
            assert compute_calls == 1

            # 2. Paid unlock -> full unredacted data, served from pure L1 cache (NO second compute!)
            unlock_resp = await ast_api.unlock_kundli(req, user=fake_user)
            assert unlock_resp.data.is_locked is False
            assert unlock_resp.data.is_preview is False
            assert len(unlock_resp.data.d10_planets) > 0
            assert unlock_resp.data.coins_spent == 50
            assert compute_calls == 1

            # 3. Another guest after unlock still gets redacted preview (no paid data leak!)
            preview_resp2 = await ast_api.get_kundli(req, user=None, req=None)
            assert preview_resp2.data.is_locked is True
            assert len(preview_resp2.data.d10_planets) == 0
            assert compute_calls == 1
    finally:
        preview_gate._FORCE_GATE_IN_TESTS.reset(tok)


def test_ttllru_cache_evicts_only_lru_and_expires_by_ttl():
    from app.core.lru import TTLLRUCache

    cache: TTLLRUCache[str, int] = TTLLRUCache(maxsize=3, ttl_seconds=10.0)
    cache.set("a", 1, now=100.0)
    cache.set("b", 2, now=100.0)
    cache.set("c", 3, now=100.0)
    assert cache.get("a", now=101.0) == 1  # promotes "a"; "b" becomes LRU

    cache.set("d", 4, now=102.0)  # evicts ONLY "b", no full clear
    assert len(cache) == 3
    assert cache.get("b", now=102.0) is None
    assert cache.get("a", now=102.0) == 1
    assert cache.get("c", now=102.0) == 3
    assert cache.get("d", now=102.0) == 4

    # Entry expired after TTL
    assert cache.get("a", now=111.0) is None
    assert cache.get("d", now=112.0) is None


def test_ephemeris_lru_equivalence_and_hits():
    from app.schemas.astrology import KPCalculateRequest
    from app.services.astrology import ephem_engine, ephemeris
    from app.services.astrology.daily_horoscope import (
        _DAILY_HOROSCOPE_CACHE,
        calculate_daily_horoscope,
    )
    from app.services.astrology.kp_calculator import calculate_kp
    from app.services.astrology.kundli_service import calculate_kundli
    from app.services.astrology.muhurat_engine import calculate_muhurat_report

    ephemeris.clear_ephemeris_caches()
    _DAILY_HOROSCOPE_CACHE.clear()

    kundli_req = KundliCalculateRequest(
        name="Equiv Native",
        year=1994,
        month=7,
        day=19,
        hour=10,
        minute=15,
        second=0,
        period="AM",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        timezone_name="Asia/Kolkata",
        language="en",
        preview_mode=False,
    )
    kp_req = KPCalculateRequest(
        year=1994,
        month=7,
        day=19,
        hour=10,
        minute=15,
        second=0,
        period="AM",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        timezone_name="Asia/Kolkata",
        language="en",
    )
    muh_req = MuhuratRequest(
        date="2026-12-27", latitude=22.5726, longitude=88.3639, timezone=5.5, language="en"
    )
    dh_req = DailyHoroscopeRequest(
        date="2026-12-27", latitude=22.5726, longitude=88.3639, timezone=5.5, language="en"
    )

    k1 = calculate_kundli(kundli_req)
    kp1 = calculate_kp(kp_req)
    m1 = calculate_muhurat_report(muh_req)
    _DAILY_HOROSCOPE_CACHE.clear()
    d1 = calculate_daily_horoscope(dh_req)

    # Re-run with populated ephemeris caches (clear DH cache so calculate_daily_horoscope executes)
    _DAILY_HOROSCOPE_CACHE.clear()
    k2 = calculate_kundli(kundli_req)
    kp2 = calculate_kp(kp_req)
    m2 = calculate_muhurat_report(muh_req)
    _DAILY_HOROSCOPE_CACHE.clear()
    d2 = calculate_daily_horoscope(dh_req)

    assert k1.d1_asc_sign == k2.d1_asc_sign
    assert k1.d1_planets[0].degree == k2.d1_planets[0].degree
    assert abs(kp1.cusps[0].longitude - kp2.cusps[0].longitude) < 1e-7
    assert abs(kp1.planets[0].longitude - kp2.planets[0].longitude) < 1e-7
    assert m1.sunrise == m2.sunrise and m1.sunset == m2.sunset
    assert d1.panchang.tithi == d2.panchang.tithi
    assert d1.panchang.nakshatra == d2.panchang.nakshatra

    assert ephemeris.swe.calc_ut.cache_info().hits > 0
    assert ephemeris.swe.get_ayanamsa_ut.cache_info().hits > 0
    assert ephemeris.swe.houses_ex.cache_info().hits > 0
    assert ephemeris.swe.rise_trans.cache_info().hits > 0

    # Verify raw ephem_engine matches cached swe.calc_ut + houses_ex in Krishnamurti mode
    jd = ephem_engine.julday(1994, 7, 19, 4.75)
    ephemeris.swe.set_sid_mode(ephemeris.swe.SIDM_KRISHNAMURTI)
    try:
        cached_sun, _ = ephemeris.swe.calc_ut(jd, ephemeris.swe.SUN, ephemeris.swe.FLG_SIDEREAL)
        raw_sun, _ = ephem_engine.calc_ut(
            jd,
            ephemeris.swe.SUN,
            ephemeris.swe.FLG_SIDEREAL,
            sid_mode=ephemeris.swe.SIDM_KRISHNAMURTI,
        )
        assert abs(cached_sun[0] - raw_sun[0]) < 1e-9
    finally:
        ephemeris.swe.set_sid_mode(ephemeris.swe.SIDM_LAHIRI)


def test_ephemeris_multithread_ayanamsa_isolation():
    from concurrent.futures import ThreadPoolExecutor

    from app.services.astrology import ephem_engine, ephemeris

    ephemeris.clear_ephemeris_caches()
    jd = ephem_engine.julday(2001, 3, 15, 6.25)
    expected_lahiri = ephem_engine.calc_ut(
        jd, ephemeris.swe.MOON, ephemeris.swe.FLG_SIDEREAL, sid_mode=ephemeris.swe.SIDM_LAHIRI
    )[0][0]
    expected_kp = ephem_engine.calc_ut(
        jd, ephemeris.swe.MOON, ephemeris.swe.FLG_SIDEREAL, sid_mode=ephemeris.swe.SIDM_KRISHNAMURTI
    )[0][0]
    assert abs(expected_lahiri - expected_kp) > 0.01

    def _worker(idx: int) -> bool:
        mode = ephemeris.swe.SIDM_LAHIRI if idx % 2 == 0 else ephemeris.swe.SIDM_KRISHNAMURTI
        target = expected_lahiri if idx % 2 == 0 else expected_kp
        ephemeris.swe.set_sid_mode(mode)
        try:
            pos, _ = ephemeris.swe.calc_ut(jd, ephemeris.swe.MOON, ephemeris.swe.FLG_SIDEREAL)
            return abs(pos[0] - target) < 1e-9
        finally:
            ephemeris.swe.set_sid_mode(ephemeris.swe.SIDM_LAHIRI)

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(_worker, range(60)))
    assert all(results)


@pytest.mark.asyncio
async def test_edge_cache_control_headers_across_public_and_personalized():
    from datetime import datetime, timedelta, timezone

    from httpx import ASGITransport, AsyncClient

    from app.api.dependencies import get_optional_user
    from app.main import app

    fake_user = SimpleNamespace(id="user_edge_test")
    today_ist = datetime.now(timezone(timedelta(hours=5.5))).date().isoformat()
    transport = ASGITransport(app=app)

    try:
        with patch("app.core.redis.get_redis", return_value=None):
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                # 1. Muhurat: past/future date -> 12h edge cache; today -> 60s edge cache
                r_past = await client.get(
                    "/api/v1/astrology/muhurat", params={"date": "2020-01-15"}
                )
                assert r_past.status_code == 200
                assert "s-maxage=43200" in r_past.headers["cache-control"]

                r_today = await client.get(
                    "/api/v1/astrology/muhurat", params={"date": today_ist}
                )
                assert r_today.status_code == 200
                assert "s-maxage=60" in r_today.headers["cache-control"]

                # 2. Panchang daily: public -> s-maxage=1800; personalized -> private, no-store
                r_pan_pub = await client.get(
                    "/api/v1/astrology/panchang/daily", params={"date": "2026-12-27"}
                )
                assert r_pan_pub.status_code == 200
                assert "s-maxage=1800" in r_pan_pub.headers["cache-control"]

                r_pan_pers = await client.get(
                    "/api/v1/astrology/panchang/daily",
                    params={"date": "2026-12-27", "birth_nakshatra_index": 4},
                )
                assert r_pan_pers.status_code == 200
                assert r_pan_pers.headers["cache-control"] == "private, no-store"

                # 3. Daily Horoscope GET (guest) & Live Gochar & static catalogs
                r_dh_guest = await client.get(
                    "/api/v1/astrology/horoscope/daily", params={"date": "2026-12-27"}
                )
                assert r_dh_guest.status_code == 200
                assert "s-maxage=1800" in r_dh_guest.headers["cache-control"]

                r_gochar_fixed = await client.get(
                    "/api/v1/astrology/gochar/live",
                    params={"transit_date": "2026-12-27", "transit_time": "12:00"},
                )
                assert r_gochar_fixed.status_code == 200
                assert "s-maxage=21600" in r_gochar_fixed.headers["cache-control"]

                r_gochar_now = await client.get("/api/v1/astrology/gochar/live")
                assert r_gochar_now.status_code == 200
                assert "s-maxage=60" in r_gochar_now.headers["cache-control"]

                r_rashis = await client.get("/api/v1/astrology/rashis")
                assert r_rashis.status_code == 200
                assert "s-maxage=86400" in r_rashis.headers["cache-control"]

                r_zones = await client.get("/api/v1/vastu/zones", params={"language": "en"})
                assert r_zones.status_code == 200
                assert "s-maxage=86400" in r_zones.headers["cache-control"]

                # 4. Authenticated user -> private, no-store on all user-aware GETs
                app.dependency_overrides[get_optional_user] = lambda: fake_user
                r_muh_auth = await client.get("/api/v1/astrology/muhurat")
                assert r_muh_auth.status_code == 200
                assert r_muh_auth.headers["cache-control"] == "private, no-store"

                r_dh_auth = await client.get(
                    "/api/v1/astrology/horoscope/daily", params={"date": "2026-12-27"}
                )
                assert r_dh_auth.status_code == 200
                assert r_dh_auth.headers["cache-control"] == "private, no-store"
    finally:
        app.dependency_overrides.pop(get_optional_user, None)

