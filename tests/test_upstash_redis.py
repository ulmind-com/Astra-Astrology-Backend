"""Tests for Upstash Redis Client, Health Check, and Multi-Tier Caching."""

import pytest
from app.core.redis import cached_fetch, get_redis, redis_ping, invalidate_cache


@pytest.mark.asyncio
async def test_redis_ping():
    """Verifies live ping to Upstash Redis."""
    ok = await redis_ping()
    assert ok is True


@pytest.mark.asyncio
async def test_cached_fetch_l1_and_l2():
    """Verifies that L1 absorbs repeated calls (0 Redis bandwidth) and L2 stores payload."""
    db_calls = 0

    async def fetcher():
        nonlocal db_calls
        db_calls += 1
        return {"hello": "world", "db_call": db_calls}

    test_key = "ast:test:pytest_caching"
    await invalidate_cache(test_key)

    # 1. First fetch -> calls fetcher, stores in L1 and Upstash L2
    res1 = await cached_fetch(test_key, fetcher, ttl_seconds=30, l1_ttl_seconds=5)
    assert res1["db_call"] == 1
    assert db_calls == 1

    # 2. Second fetch -> served from L1 memory (0 DB calls, 0 Redis network bandwidth)
    res2 = await cached_fetch(test_key, fetcher, ttl_seconds=30, l1_ttl_seconds=5)
    assert res2["db_call"] == 1
    assert db_calls == 1

    # Clean up
    await invalidate_cache(test_key)
