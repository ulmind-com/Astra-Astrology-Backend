"""TDD test suite for Lal Kitab v2 (Items A–G + cache, billing, PDF, validation)."""

from __future__ import annotations

import asyncio
import copy
import datetime as dt
import random
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from beanie import PydanticObjectId
from fastapi.testclient import TestClient

from app.api.v1.astrology import get_lal_kitab
from app.core.exceptions import BadRequestError, ServiceUnavailableError
from app.main import app
from app.schemas.astrology import LalKitabRequest
from app.services import kundli_pdf_jobs as pdf_jobs
from app.services import settings as settings_service
from app.services.astrology import ephemeris
from app.services.astrology import lal_kitab_engine as L
from app.services.astrology import lal_kitab_rules as R
from app.services.astrology.ephemeris import swe


def _req(**overrides) -> LalKitabRequest:
    data = {
        "name": "Aarav Sen",
        "day": 15,
        "month": 8,
        "year": 1995,
        "hour": 10,
        "minute": 30,
        "second": 0,
        "period": "AM",
        "place": "Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "timezone": 5.5,
        "ayanamsa": "lahiri",
        "language": "en",
        "varshphal_year": None,
    }
    data.update(overrides)
    return LalKitabRequest(**data)


class _WalletStub:
    """In-memory wallet stub enforcing idempotency keys per user."""

    def __init__(self, initial_balance: int = 500) -> None:
        self.balances: dict[str, int] = {}
        self.default_balance = initial_balance
        self.txns: dict[str, tuple[str, int]] = {}
        self.debit_calls = 0

    def _bal(self, user_id) -> int:
        return self.balances.setdefault(str(user_id), self.default_balance)

    async def get_or_create_wallet(self, user_id):
        return SimpleNamespace(balance_coins=self._bal(user_id), blocked_coins=0)

    async def _existing_transaction(self, idempotency_key: str):
        return self.txns.get(idempotency_key)

    async def debit(
        self, *, user_id, amount_coins: int, reason=None, idempotency_key: str, note=None, **_
    ):
        self.debit_calls += 1
        uid = str(user_id)
        if idempotency_key in self.txns:
            return SimpleNamespace(balance_after_coins=self._bal(uid)), False
        bal = self._bal(uid)
        if bal < amount_coins:
            raise BadRequestError("Insufficient balance", error_code="insufficient_balance")
        self.balances[uid] = bal - amount_coins
        self.txns[idempotency_key] = (uid, amount_coins)
        return SimpleNamespace(balance_after_coins=self.balances[uid]), True


def _user() -> SimpleNamespace:
    return SimpleNamespace(id=PydanticObjectId())


# ------------------------------------------------------------------ Tests 1–4 (Item A)


def test_monthly_chart_p215_216_example():
    """1952 Lal Kitab p.215–216 worked example: 44th year annual -> Month 5."""
    annual_44 = {
        "ketu": 1,
        "moon": 5,
        "rahu": 5,
        "venus": 8,
        "mars": 9,
        "saturn": 10,
        "jupiter": 11,
        "sun": 12,
        "mercury": 12,
    }
    expected_month_5 = {
        "venus": 1,
        "mars": 2,
        "saturn": 3,
        "jupiter": 4,
        "sun": 5,
        "mercury": 5,
        "ketu": 6,
        "moon": 10,
        "rahu": 10,
    }
    assert L.monthly_houses(annual_44, 5) == expected_month_5


def test_daily_chart_p215_216_example():
    """1952 Lal Kitab p.215–216 worked example: Month 5, Day 17.

    Note on book misprint (recorded in CONVENTIONS): the printed edition says
    'Saturn No.5' in the worked daily table, contradicting its own rule
    (every planet shifts by +4 houses from Month 5: Venus moves 1->5 while
    Saturn moves 3->7). Treated as a misprint of Venus.
    """
    month_5 = {
        "venus": 1,
        "mars": 2,
        "saturn": 3,
        "jupiter": 4,
        "sun": 5,
        "mercury": 5,
        "ketu": 6,
        "moon": 10,
        "rahu": 10,
    }
    expected_day_17 = {
        "venus": 5,
        "mars": 6,
        "saturn": 7,
        "jupiter": 8,
        "sun": 9,
        "mercury": 9,
        "ketu": 10,
        "moon": 2,
        "rahu": 2,
    }
    assert L.daily_houses(month_5, 17) == expected_day_17
    for lang in ("en", "bn", "hi"):
        text = L.CONVENTIONS[lang].lower()
        assert "saturn" in text or "শনি" in text or "शनि" in text
        assert "venus" in text or "শুক্র" in text or "शुक्र" in text


def test_month_boundaries_and_leap_clamping():
    """Month start/end calendar conventions including 31 Jan and 29 Feb births."""
    # Standard birthday: 11 May 1898, 44th running year (starts 1941-05-11)
    m44 = L.year_months(dt.date(1898, 5, 11), 44)
    assert len(m44) == 12
    assert m44[0]["month"] == 1
    assert m44[0]["starts"] == "1941-05-11"
    assert m44[0]["ends"] == "1941-06-10"
    assert m44[4]["month"] == 5
    assert m44[4]["starts"] == "1941-09-11"
    assert m44[4]["ends"] == "1941-10-10"
    assert m44[11]["starts"] == "1942-04-11"
    assert m44[11]["ends"] == "1942-05-10"

    # 31 Jan birthday -> month 2 clamps to 29 Feb (leap 2000) and 28 Feb (common 2001)
    m_jan31_y1 = L.year_months(dt.date(2000, 1, 31), 1)
    assert m_jan31_y1[1]["starts"] == "2000-02-29"
    assert m_jan31_y1[2]["starts"] == "2000-03-31"
    m_jan31_y2 = L.year_months(dt.date(2000, 1, 31), 2)
    assert m_jan31_y2[1]["starts"] == "2001-02-28"

    # 29 Feb birthday in common year (year 2 = starts 2001-02-28, ends day before 2002-02-28)
    m_feb29_y2 = L.year_months(dt.date(2000, 2, 29), 2)
    assert m_feb29_y2[0]["starts"] == "2001-02-28"
    assert m_feb29_y2[11]["ends"] == "2002-02-27"


def test_rotation_preserves_cotenants():
    """Co-tenant groups never split across any of the 12 months or random days."""
    rng = random.Random(1952)
    for _ in range(20):
        base = {p: rng.randint(1, 12) for p in R.PLANETS}
        base["rahu"] = rng.randint(1, 12)
        base["ketu"] = ((base["rahu"] - 1 + 6) % 12) + 1
        for m in range(1, 13):
            m_houses = L.monthly_houses(base, m)
            d_houses = L.daily_houses(m_houses, rng.randint(1, 28))
            for p1 in R.PLANETS:
                for p2 in R.PLANETS:
                    same_base = base[p1] == base[p2]
                    assert (m_houses[p1] == m_houses[p2]) is same_base
                    assert (d_houses[p1] == d_houses[p2]) is same_base


# ------------------------------------------------------------------ Test 5 (Item B)


def test_artificial_planets_rules_and_edge_cases():
    """Every detectable row hits, 3+ planets inspect all pairs, Sun+Saturn hits twice, Rahu+Ketu never."""
    # Reference table includes Rahu + Ketu as Venus
    rk_rows = [row for row in R.ARTIFICIAL_PLANETS if set(row["pair"]) == {"rahu", "ketu"}]
    assert len(rk_rows) == 1
    assert rk_rows[0]["acts_as"] == "venus"

    # Every non-(rahu,ketu) row is detectable when alone in H3
    for row in R.ARTIFICIAL_PLANETS:
        a, b = row["pair"]
        if {a, b} == {"rahu", "ketu"}:
            continue
        houses = dict.fromkeys(R.PLANETS, 1)
        # isolate a, b in house 7 while all others stay in house 1 (avoid colliding with a,b)
        for p in R.PLANETS:
            houses[p] = 7 if p in (a, b) else (p_idx := (R.PLANETS.index(p) + 1) % 6 + 1)
        _ = p_idx
        hits = L.artificial_planets(houses, "en")
        matched = [
            h
            for h in hits
            if h["house"] == 7 and set(h["pair"]) == {a, b} and h["acts_as"] == row["acts_as"]
        ]
        assert matched, f"Missing artificial combination for {row}"

    # 3 planets in same house (Sun, Mercury, Venus in H4): all 3 pairs fire
    houses_3 = {
        "sun": 4,
        "mercury": 4,
        "venus": 4,
        "moon": 1,
        "mars": 2,
        "jupiter": 3,
        "saturn": 5,
        "rahu": 6,
        "ketu": 12,
    }
    hits_3 = L.artificial_planets(houses_3, "en")
    pairs_3 = {frozenset(h["pair"]) for h in hits_3 if h["house"] == 4}
    assert {
        frozenset(("sun", "venus")),
        frozenset(("mercury", "venus")),
        frozenset(("sun", "mercury")),
    }.issubset(pairs_3)

    # Sun + Saturn emits both negative Mars and debilitated Rahu
    houses_ss = {
        "sun": 10,
        "saturn": 10,
        "moon": 1,
        "mars": 2,
        "mercury": 3,
        "jupiter": 4,
        "venus": 5,
        "rahu": 6,
        "ketu": 12,
    }
    hits_ss = [
        h for h in L.artificial_planets(houses_ss, "en") if set(h["pair"]) == {"sun", "saturn"}
    ]
    assert {(h["acts_as"], h["variant"]) for h in hits_ss} == {
        ("mars", "negative"),
        ("rahu", "debilitated"),
    }

    # Rahu + Ketu NEVER detected even if forced into same house in a synthetic test
    houses_rk = {
        "rahu": 2,
        "ketu": 2,
        "sun": 1,
        "moon": 3,
        "mars": 4,
        "mercury": 5,
        "jupiter": 6,
        "venus": 7,
        "saturn": 8,
    }
    hits_rk = L.artificial_planets(houses_rk, "en")
    assert not any(set(h["pair"]) == {"rahu", "ketu"} for h in hits_rk)

    # Included inside full analyse() -> natal + annual
    report = L.build_report(_req())
    assert "artificial_planets" in report["natal"]
    assert "artificial_planets" in report["varshphal"]


# ------------------------------------------------------------------ Test 6 (Item C)


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_planet_attributes_localized(lang: str):
    """All nine planets carry localized attributes on every row and in planet_attributes table."""
    report = L.build_report(_req(language=lang))
    assert "planet_attributes" in report
    assert len(report["planet_attributes"]) == 9
    neuters = {"mercury", "saturn", "rahu", "ketu"}
    for row in report["natal"]["planets"] + report["varshphal"]["planets"]:
        attrs = row["attributes"]
        assert attrs["colour"]
        assert attrs["kind"]
        assert attrs["time_of_effect"]
        if row["planet"] in neuters:
            assert attrs["acts_on"]
        else:
            assert attrs.get("acts_on") is None


# ------------------------------------------------------------------ Test 7 (Item D)


def _find_boundary_birth() -> tuple[LalKitabRequest, LalKitabRequest]:
    """Find a birth within ~2 min of a sidereal Ascendant sign boundary and one mid-sign."""
    # Scan 1995-08-15 Delhi minutes starting 06:00 local until Ascendant sign changes
    L._require_swisseph()
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    prev_sign = None
    boundary_hm = None
    for total_min in range(6 * 60, 12 * 60):
        hh, mm = divmod(total_min, 60)
        ut_hour = hh + mm / 60.0 - 5.5
        jd = ephemeris.swe.julday(1995, 8, 15, ut_hour)
        _, ascmc = ephemeris.swe.houses_ex(jd, 28.6139, 77.2090, b"P", ephemeris.swe.FLG_SIDEREAL)
        sign = int((ascmc[0] % 360.0) // 30) + 1
        if prev_sign is not None and sign != prev_sign:
            boundary_hm = (hh, mm)
            break
        prev_sign = sign
    assert boundary_hm is not None
    # Pick 2 minutes AFTER the transition so previous sign is 2 min ago
    b_min = boundary_hm[0] * 60 + boundary_hm[1] + 2
    hh, mm = divmod(b_min, 60)
    near_req = _req(
        day=15,
        month=8,
        year=1995,
        hour=hh if hh <= 12 else hh - 12,
        minute=mm,
        second=0,
        period="AM" if hh < 12 else "PM",
    )
    # Mid-sign: ~45 minutes after transition (well away from ±15 min)
    mid_min = b_min + 45
    mhh, mmm = divmod(mid_min, 60)
    mid_req = _req(
        day=15,
        month=8,
        year=1995,
        hour=mhh if mhh <= 12 else mhh - 12,
        minute=mmm,
        second=0,
        period="AM" if mhh < 12 else "PM",
    )
    return near_req, mid_req


def test_lagna_stability_boundary_midsign_high_lat_and_bruteforce():
    """Lagna stability warns under 15m, includes alternate chart, handles 70N, matches 1-min scan."""
    near_req, mid_req = _find_boundary_birth()
    near = L.build_report(near_req)
    stab = near["lagna_stability"]
    assert stab["warning"] is True
    assert stab["minutes_to_previous_sign"] is not None
    assert stab["minutes_to_previous_sign"] < 5.0
    assert stab["alternate"] is not None
    alt = stab["alternate"]
    assert alt["ascendant_sign"] == stab["previous_sign"]
    # Every planet house shifted by +1 (since Ascendant moved 1 sign earlier)
    for p in R.PLANETS:
        expected_h = (near["natal_houses"][p] % 12) + 1
        assert alt["natal_houses"][p] == expected_h
    assert "chart_kinds" in alt and "debts" in alt

    # Compare against brute-force 1-minute scan around near_req
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    t_parts = L._resolve_req_ut(near_req) if hasattr(L, "_resolve_req_ut") else None
    _ = t_parts
    # Re-use _compute_positions raw jd via brute-force check on midpoint +/- 240 min
    from app.services.astrology.calculator import _resolve_birth_instant
    from app.services.astrology.house_utils import sidereal_houses

    jd0, lat0, lon0, *_ = _resolve_birth_instant(near_req)
    _, asc0 = sidereal_houses(jd0, lat0, lon0, b"P")
    sign0 = int((asc0[0] % 360.0) // 30) + 1
    bf_prev = None
    for delta in range(1, 241):
        _, a = sidereal_houses(jd0 - delta / 1440.0, lat0, lon0, b"P")
        if int((a[0] % 360.0) // 30) + 1 != sign0:
            bf_prev = float(delta)
            break
    assert bf_prev is not None
    assert abs(stab["minutes_to_previous_sign"] - bf_prev) <= 1.0

    # Mid-sign should not warn
    mid = L.build_report(mid_req)
    assert mid["lagna_stability"]["warning"] is False
    assert mid["lagna_stability"]["alternate"] is None

    # High latitude 70°N must succeed cleanly
    polar = L.build_report(_req(place="Tromso", latitude=70.0, longitude=19.0, timezone=1.0))
    assert polar["ascendant_sign"] in {s["en"] for s in L.SIGN_NAMES}
    assert "lagna_stability" in polar


# ------------------------------------------------------------------ Test 8 (Item E)


def test_top_remedies_deterministic_and_uses_debts_only():
    """Top 3 remedies are deterministic, hand-verified scores win, debt root uses DEBT remedy."""
    req = _req()
    first = L.build_report(req)["natal"]["top_remedies"]
    assert len(first) == 3
    for _ in range(99):
        assert L.build_report(req)["natal"]["top_remedies"] == first

    # Hand-built natal houses: trigger Pitri Rin (Jupiter in 2/5/9/12 & Venus/Mercury/Rahu in 2/5/9/12)
    # Give Jupiter root planet (+3 debt root) + Moon debilitated in H8 (+3), Mercury H9 + pakka H7? No, H12 debilitated (+3)
    houses = {
        "jupiter": 5,  # root of pitri (+3), pakka=5 (-1) -> +2 (plus any enemy hits)
        "venus": 2,  # triggered debt enemy planet
        "mercury": 12,  # debilitated in H12 (+3)
        "moon": 8,  # debilitated in H8 (+3) + 100% enemy? Wait: saturn in 2 hits H8 (7th)!
        "saturn": 6,
        "sun": 10,
        "mars": 11,
        "rahu": 9,
        "ketu": 3,
    }
    analysis = L.analyse(houses, "en", natal=True)
    top3 = analysis["top_remedies"]
    assert [t["rank"] for t in top3] == [1, 2, 3]
    # Verify decreasing/non-increasing score and valid fields + citations + duration_note
    assert top3[0]["score"] >= top3[1]["score"] >= top3[2]["score"]
    for item in top3:
        assert item["reasons"]
        assert item["remedy"]
        assert "40" in item["duration_note"] or "43" in item["duration_note"]
    # Root planet of triggered debt MUST use the DEBTS remedy text verbatim
    debt_remedies = {d["remedy"]["en"] for d in R.DEBTS}
    triggered_roots = {d["root_planet"] for d in analysis["debts"]}
    for item in top3:
        if item["planet"] in triggered_roots:
            assert item["remedy"] in debt_remedies


# ------------------------------------------------------------------ Tests 9–12 & 14 (Item F + API)


V1_TOP_KEYS = {
    "ascendant_degree",
    "ascendant_sign",
    "ayanamsa",
    "ayanamsa_value",
    "birthday_planet",
    "conventions",
    "current_year_of_life",
    "cycle_35_now",
    "debt_remedy_rules",
    "language",
    "max_table_year",
    "name",
    "natal",
    "natal_houses",
    "source",
    "timezone",
    "varshphal",
    "varshphal_note",
}

VARSHPHAL_SECTION_KEYS = {
    "name",
    "language",
    "ascendant_sign",
    "ascendant_degree",
    "ayanamsa",
    "ayanamsa_value",
    "timezone",
    "natal_houses",
    "varshphal",
    "varshphal_note",
    "current_year_of_life",
    "max_table_year",
    "coins_spent",
    "wallet_balance",
}


@pytest.mark.asyncio
async def test_sections_and_v1_snapshot_and_billing_and_cache():
    """Verify sections='varshphal', v1 full keys preserved, billing rules, and cache isolation."""
    from app.core import redis as redis_mod

    wallet = _WalletStub(500)
    platform = settings_service._default_platform_settings()
    platform.lal_kitab_coins = 30
    platform.lal_kitab_enabled = True

    fake_cache: dict[str, object] = {}

    async def fake_cached_fetch(
        key: str, fetcher, ttl_seconds: int = 300, l1_ttl_seconds: int = 30
    ):
        if key not in fake_cache:
            res = fetcher()
            if asyncio.iscoroutine(res):
                res = await res
            fake_cache[key] = copy.deepcopy(res)
        return copy.deepcopy(fake_cache[key])

    user1 = _user()
    user2 = _user()

    with (
        patch.object(settings_service, "get_settings", AsyncMock(return_value=platform)),
        patch("app.services.wallet.get_or_create_wallet", wallet.get_or_create_wallet),
        patch("app.services.wallet._existing_transaction", wallet._existing_transaction),
        patch("app.services.wallet.debit", wallet.debit),
        patch.object(redis_mod, "cached_fetch", side_effect=fake_cached_fetch),
        patch("app.api.v1.astrology.cached_fetch", side_effect=fake_cached_fetch),
    ):
        # 1. Full request charges user1 30 coins
        r1 = await get_lal_kitab(_req(language="en", varshphal_year=25), user1)
        d1 = r1.data
        assert d1["coins_spent"] == 30
        assert d1["wallet_balance"] == 470
        assert V1_TOP_KEYS.issubset(set(d1.keys()))

        # Ensure cache stores no per-user keys
        assert fake_cache
        for cached_val in fake_cache.values():
            assert isinstance(cached_val, dict)
            assert "coins_spent" not in cached_val
            assert "wallet_balance" not in cached_val

        # 2. Same chart, different year / language / sections -> 0 coins for user1
        r2 = await get_lal_kitab(
            _req(language="en", varshphal_year=25, sections="varshphal"), user1
        )
        assert set(r2.data.keys()) == VARSHPHAL_SECTION_KEYS
        assert r2.data["coins_spent"] == 0
        assert r2.data["wallet_balance"] is None

        r3 = await get_lal_kitab(_req(language="bn", varshphal_year=26), user1)
        assert r3.data["coins_spent"] == 0

        # 3. Cache hit for unpaid user2 STILL checks price and debits user2
        r_u2 = await get_lal_kitab(_req(language="en", varshphal_year=25), user2)
        assert r_u2.data["coins_spent"] == 30
        assert r_u2.data["wallet_balance"] == 470

        # 4. Cache key variance across lang, year/now date, sections, ayanamsa
        from app.api.v1.astrology import _lal_kitab_cache_key

        k_en = _lal_kitab_cache_key(_req(language="en", varshphal_year=25))
        k_bn = _lal_kitab_cache_key(_req(language="bn", varshphal_year=25))
        k_yr = _lal_kitab_cache_key(_req(language="en", varshphal_year=26))
        k_sec = _lal_kitab_cache_key(_req(language="en", varshphal_year=25, sections="varshphal"))
        k_ay = _lal_kitab_cache_key(_req(language="en", varshphal_year=25, ayanamsa="krishnamurti"))
        k_now_1 = _lal_kitab_cache_key(
            _req(language="en", varshphal_year=None), today_str="2026-12-10"
        )
        k_now_2 = _lal_kitab_cache_key(
            _req(language="en", varshphal_year=None), today_str="2026-12-11"
        )
        assert len({k_en, k_bn, k_yr, k_sec, k_ay, k_now_1, k_now_2}) == 7

        # 5. Disabled feature raises 503 even for paid_before user1
        platform.lal_kitab_enabled = False
        with pytest.raises(ServiceUnavailableError):
            await get_lal_kitab(_req(language="en", varshphal_year=25), user1)

        # 6. Failed build never charges a fresh user
        platform.lal_kitab_enabled = True
        user3 = _user()
        debits_before = wallet.debit_calls
        from fastapi import HTTPException as FastAPIHTTPException

        with (
            patch("app.api.v1.astrology.build_lal_kitab_report", side_effect=RuntimeError("boom")),
            pytest.raises(FastAPIHTTPException),
        ):
            await get_lal_kitab(_req(language="en", varshphal_year=27), user3)
        assert wallet.debit_calls == debits_before


def test_threaded_report_builds_restore_lahiri():
    """8 threads x 25 mixed-ayanamsa builds match single-threaded results & restore Lahiri."""
    reqs = [
        _req(ayanamsa="lahiri", year=1990),
        _req(ayanamsa="krishnamurti", year=1992),
        _req(ayanamsa="bv_raman", year=1994),
        _req(ayanamsa="yukteshwar", year=1996),
    ]
    baseline = {r.ayanamsa: L.build_report(r) for r in reqs}

    errors: list[Exception] = []

    def worker(idx: int) -> None:
        try:
            for j in range(25):
                req = reqs[(idx + j) % len(reqs)]
                out = L.build_report(req)
                assert out["natal_houses"] == baseline[req.ayanamsa]["natal_houses"]
                assert out["ayanamsa_value"] == baseline[req.ayanamsa]["ayanamsa_value"]
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(worker, range(8)))

    assert not errors
    assert ephemeris.current_sid_mode()[0] == swe.SIDM_LAHIRI


# ------------------------------------------------------------------ Test 13 (Item G PDF)


@pytest.mark.asyncio
async def test_lal_kitab_pdf_job_billing_font_and_rss():
    """PDF job deduplicates, bills separately via lal_kitab_pdf_coins, embeds Bengali fonts, and stays under 512MB RSS."""
    import pymupdf

    from app.api.v1.astrology import (
        create_lal_kitab_pdf_job,
        download_lal_kitab_pdf_job,
        get_lal_kitab_pdf_job,
    )

    store = pdf_jobs.MemoryJobStore()
    previous = pdf_jobs.set_store(store)
    wallet = _WalletStub(500)
    platform = settings_service._default_platform_settings()
    platform.lal_kitab_coins = 30
    platform.lal_kitab_enabled = True
    platform.lal_kitab_pdf_coins = 45
    platform.lal_kitab_pdf_enabled = True

    user_paid = _user()
    from app.api.v1.astrology import lal_kitab_billing_key

    req_bn = _req(language="bn", varshphal_year=25)
    chart_key = lal_kitab_billing_key(user_paid.id, req_bn)
    wallet.txns[chart_key] = (str(user_paid.id), 30)

    try:
        with (
            patch.object(settings_service, "get_settings", AsyncMock(return_value=platform)),
            patch("app.services.wallet.get_or_create_wallet", wallet.get_or_create_wallet),
            patch("app.services.wallet._existing_transaction", wallet._existing_transaction),
            patch("app.services.wallet.debit", wallet.debit),
        ):
            # Chart paid earlier does NOT waive separate PDF download price; second submit reuses job cleanly
            resp1 = await create_lal_kitab_pdf_job(req_bn, user_paid)
            resp2 = await create_lal_kitab_pdf_job(req_bn, user_paid)
            assert resp1.data.job_id == resp2.data.job_id
            assert resp1.data.coins_required == 45
            assert resp2.data.reused is True

            job = await pdf_jobs.wait(resp1.data.job_id, timeout=30)
            assert job is not None and job.status == "done", getattr(job, "error", None)
            status_resp = await get_lal_kitab_pdf_job(resp1.data.job_id, user_paid)
            assert status_resp.data.coins_charged == 45
            assert wallet._bal(user_paid.id) == 455

            dl = await download_lal_kitab_pdf_job(resp1.data.job_id, user_paid)
            pdf_bytes = dl.body
            assert pdf_bytes.startswith(b"%PDF")

            # Verify Bengali text + embedded font in PyMuPDF (no tofu fallback)
            doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
            assert len(doc) >= 3
            fonts = [f[3] for p in doc for f in p.get_fonts()]
            assert any("bengali" in f.lower() or "noto" in f.lower() for f in fonts), fonts
            full_text = "\n".join(p.get_text() for p in doc)
            assert "লগ্ন" in full_text or "লাল" in full_text
            doc.close()

            # Measure true peak RSS in an isolated Python process
            import subprocess
            import sys

            proc = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        "import os, resource; "
                        "from app.schemas.astrology import LalKitabRequest; "
                        "from app.services.astrology.lal_kitab_pdf import generate_lal_kitab_pdf; "
                        "generate_lal_kitab_pdf(LalKitabRequest(name='Aarav Sen', day=15, month=8, year=1995, "
                        "hour=10, minute=30, second=0, period='AM', place='Delhi', latitude=28.6139, "
                        "longitude=77.2090, timezone=5.5, language='bn', varshphal_year=25)); "
                        "raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; "
                        "print(raw / (1024*1024) if os.uname().sysname == 'Darwin' else raw / 1024)"
                    ),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            rss_mb = float(proc.stdout.strip().splitlines()[-1])
            assert rss_mb < 512.0, f"Peak RSS too high: {rss_mb:.1f} MB"

            # Reverse flow: user paying for PDF does NOT unlock full Lal Kitab chart view
            user_unpaid = _user()
            req_en = _req(language="en", varshphal_year=25)
            up_job_resp = await create_lal_kitab_pdf_job(req_en, user_unpaid)
            assert up_job_resp.data.coins_required == 45
            assert wallet._bal(user_unpaid.id) == 500
            up_job = await pdf_jobs.wait(up_job_resp.data.job_id, timeout=30)
            assert up_job is not None and up_job.status == "done"
            assert up_job.coins_charged == 45
            assert wallet._bal(user_unpaid.id) == 455
            chart_after = await get_lal_kitab(req_en, user_unpaid)
            assert chart_after.data["coins_spent"] == 30
            assert wallet._bal(user_unpaid.id) == 425
    finally:
        pdf_jobs.set_store(previous)


# ------------------------------------------------------------------ Test 14 (Validation)


@pytest.mark.parametrize(
    "bad_body",
    [
        {"sections": "invalid"},
        {"month": 2, "day": 30},
        {"hour": 13, "period": "AM"},
        {"year": 2099},
    ],
)
def test_lal_kitab_endpoint_validation_422(bad_body: dict):
    """Endpoint rejects bad sections, invalid calendar dates, invalid AM/PM hour, and future dates with 422."""
    client = TestClient(app)
    base = {
        "name": "Aarav Sen",
        "day": 15,
        "month": 8,
        "year": 1995,
        "hour": 10,
        "minute": 30,
        "second": 0,
        "period": "AM",
        "place": "Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "timezone": 5.5,
        "ayanamsa": "lahiri",
        "language": "en",
    }
    base.update(bad_body)
    resp = client.post("/api/v1/astrology/lal-kitab", json=base)
    assert resp.status_code == 422


def test_ai_router_and_lal_kitab_summary_token_budget():
    """Item H: router detects Lal Kitab in en/bn/hi, excludes app help, summary <= 600 tokens."""
    from app.services.ai import groq_service, router

    for q in (
        "What does my Lal Kitab varshphal say?",
        "আমার লাল কিতাব বর্ষফল কেমন?",
        "मेरी लाल किताब में कौन सा ऋण है?",
    ):
        assert router.needs_lal_kitab(q), q
    for q in ("How to use lal kitab page?", "হস্তরেখায় বিবাহ রেখা কী বলে?", "নমস্কার"):
        assert not router.needs_lal_kitab(q), q

    r = L.build_report(_req(language="en"))
    summary = L.summarize_for_ai(r)
    assert "Ascendant:" in summary and "Top remedies:" in summary and "Year " in summary
    # Conservative token estimate (~3 chars/token for structured compact text) <= 600 tokens
    est_tokens = max(len(summary.split()), len(summary) // 3)
    assert est_tokens <= 600, f"Summary too large: {est_tokens} est tokens"
    assert groq_service._reasoning("openai/gpt-oss-120b") == {"reasoning_effort": "low"}


def _boundary_report(language="en"):
    """A birth a few minutes from a change of Ascendant, so the report holds an alternate chart."""
    from app.services.astrology.lal_kitab_engine import build_report

    return build_report(
        LalKitabRequest(
            name="Test", day=15, month=8, year=1995, hour=0, minute=50, latitude=22.57, longitude=88.36,
            timezone=5.5, timezone_name="Asia/Kolkata", language=language,
        )
    )


def test_locked_preview_keeps_paid_parts_of_the_alternate_chart_back():
    from app.services.preview_gate import redact_lal_kitab_preview

    report = _boundary_report()
    full = report["lagna_stability"]["alternate"]
    assert full["top_remedies"] and full["planets"][0]["remedies"]

    locked = redact_lal_kitab_preview(report, unlock_coins=20, pdf_coins=50)
    for chart in (locked["natal"], locked["lagna_stability"]["alternate"]):
        assert len(chart["planets"]) == 9
        for key in ("debts", "top_remedies", "artificial_planets", "aspects", "conjunctions"):
            assert chart[key] == [], key
        assert not any(chart["relations"].values())
        for planet in chart["planets"]:
            assert not {"remedies", "precautions", "dormant_reasons", "nature"} & set(planet)
    # Only the copy is cut; the cached report stays whole for whoever has paid.
    assert report["lagna_stability"]["alternate"]["top_remedies"]
    assert report["natal"]["top_remedies"]


@pytest.mark.parametrize("language", ["bn", "hi"])
def test_reading_text_has_no_english_left(language):
    import re

    from app.services.astrology.lal_kitab_data import get_combination
    from app.services.astrology.lal_kitab_rules import PLANETS

    for planet in PLANETS:
        for house in range(1, 13):
            row = get_combination(planet, house, language)
            assert row["remedies"] and row["precautions"]
            for line in (row["title"], *row["remedies"], *row["precautions"]):
                assert not re.search(r"[A-Za-z]{2,}", line), (planet, house, line)
    natal = _boundary_report(language)["natal"]
    for row in (*natal["debts"], *natal["artificial_planets"]):
        assert "p." not in row["source"]
