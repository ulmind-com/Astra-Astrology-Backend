"""Upstash Redis Client & Bandwidth-Optimized L1/L2 Cache Layer.

Database: charming-coyote-227576
Region: ap-south-1 (AWS Mumbai)

Bandwidth & Quota Guard:
- Upstash Free Tier offers 10GB/month bandwidth & 10,000 commands/day.
- To support 1,000+ daily active users without consuming monthly bandwidth:
  1. L1 In-Memory RAM Cache: 30-60s fast memory cache to absorb repeated concurrent hits.
  2. L2 Upstash Redis Cache: Distributed Redis cache with compact JSON strings and bounded TTLs.
  3. Fail-Open Architecture: If Redis is unavailable, requests execute seamlessly from database.
"""

import asyncio
import json
import time
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from loguru import logger
from upstash_redis.asyncio import Redis as AsyncRedis

from app.core.config import settings

T = TypeVar("T")

_redis_client: AsyncRedis | None = None
_l1_cache: dict[str, tuple[float, Any]] = {}
_MAX_L1_KEYS = 500


def get_redis() -> AsyncRedis | None:
    """Returns singleton async Upstash Redis client or None if unconfigured."""
    global _redis_client
    if _redis_client is not None:
        return _redis_client

    url = getattr(settings, "UPSTASH_REDIS_REST_URL", "")
    token = getattr(settings, "UPSTASH_REDIS_REST_TOKEN", "")

    if not url or not token:
        return None

    try:
        _redis_client = AsyncRedis(url=url, token=token)
        return _redis_client
    except Exception as exc:
        logger.warning("Failed to initialize Upstash Redis client: {}", exc)
        return None


def _get_from_l1(key: str) -> Any | None:
    entry = _l1_cache.get(key)
    if entry is None:
        return None
    expires_at, val = entry
    if time.monotonic() > expires_at:
        _l1_cache.pop(key, None)
        return None
    return val


def _set_to_l1(key: str, val: Any, ttl_seconds: float) -> None:
    if len(_l1_cache) >= _MAX_L1_KEYS:
        # Prune oldest 50 keys
        keys_to_del = list(_l1_cache.keys())[:50]
        for k in keys_to_del:
            _l1_cache.pop(k, None)
    _l1_cache[key] = (time.monotonic() + ttl_seconds, val)


def invalidate_l1(pattern_or_key: str) -> None:
    """Invalidates matching L1 cache keys."""
    if pattern_or_key in _l1_cache:
        _l1_cache.pop(pattern_or_key, None)
    else:
        to_del = [k for k in _l1_cache if pattern_or_key in k]
        for k in to_del:
            _l1_cache.pop(k, None)


async def cached_fetch[T](
    key: str,
    fetcher: Callable[[], Coroutine[Any, Any, T]],
    ttl_seconds: int = 300,
    l1_ttl_seconds: int = 30,
) -> T:
    """Multi-tier cache: L1 (RAM) -> L2 (Upstash Redis) -> DB Fetcher.

    Zero Redis commands and zero bandwidth are used on L1 hits.
    """
    # 1. Check in-memory L1 cache
    l1_hit = _get_from_l1(key)
    if l1_hit is not None:
        return l1_hit

    # 2. Check L2 Upstash Redis
    client = get_redis()
    if client is not None:
        try:
            raw = await client.get(key)
            if raw is not None:
                if isinstance(raw, (dict, list, int, float, bool)):
                    val = raw
                else:
                    try:
                        val = json.loads(raw)
                    except Exception:
                        val = raw
                _set_to_l1(key, val, l1_ttl_seconds)
                return val  # type: ignore[return-value]
        except Exception as exc:
            logger.debug("Upstash Redis get error on {}: {}", key, exc)

    # 3. Fetch from primary source / DB
    result = await fetcher()

    # 4. Store in L1 and L2
    if result is not None:
        _set_to_l1(key, result, l1_ttl_seconds)
        if client is not None:
            try:
                # Store compact JSON
                if isinstance(result, (dict, list)):
                    payload = json.dumps(result, separators=(",", ":"))
                else:
                    payload = str(result)
                await client.set(key, payload, ex=ttl_seconds)
            except Exception as exc:
                logger.debug("Upstash Redis set error on {}: {}", key, exc)

    return result


async def invalidate_cache(key: str) -> None:
    """Evicts a key from both L1 memory and Upstash Redis."""
    invalidate_l1(key)
    client = get_redis()
    if client is not None:
        try:
            await client.delete(key)
        except Exception as exc:
            logger.debug("Failed to delete Redis key {}: {}", key, exc)


async def redis_ping(timeout: float = 5.0) -> bool:
    """Checks Upstash Redis connection health."""
    client = get_redis()
    if client is None:
        return False
    try:
        res = await asyncio.wait_for(client.ping(), timeout=timeout)
        return res in ("PONG", True)
    except Exception as exc:
        logger.warning("Upstash Redis ping failed: {}", exc)
        return False
