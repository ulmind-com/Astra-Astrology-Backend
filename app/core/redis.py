"""Upstash Redis Client & Bandwidth-Optimized L1/L2 Cache Layer.

Database: charming-coyote-227576
Region: ap-south-1 (AWS Mumbai)

Bandwidth, Memory & Quota Guard:
- Upstash Free Tier offers 10GB/month bandwidth & 10,000 commands/day.
- To support high DAU inside the 1.5 GB EC2 container without hitting quotas:
  1. Byte-bounded True LRU L1 In-Memory Cache (<= 450 keys AND <= 48 MB RAM):
     L1 hits consume 0 Redis commands and 0 bytes bandwidth.
  2. Transparent Gzip L2 Compression ("__gz__:" prefix for JSON >= 2 KB):
     Cuts 371 KB Kundli / 292 KB Horoscope payloads by ~84-88%.
  3. Per-Key Singleflight Lock (bounded per event loop):
     Coalesces concurrent cache misses so 50 parallel hits compute once.
  4. Daily L2 Command Budget Guard (default 7,500 cmds/day):
     Leaves >= 2,500 cmds/day headroom for auth, rate limits, CMS & guest previews.
  5. Fail-Open Architecture with strict network timeouts:
     If Redis is unavailable, slow, or over budget, requests compute cleanly.
"""

from __future__ import annotations

import asyncio
import base64
import copy
import gzip
import json
import sys
import time
from collections import OrderedDict
from collections.abc import Callable, Coroutine
from datetime import UTC, datetime
from typing import Any, TypeVar
from weakref import WeakKeyDictionary

from loguru import logger
from pydantic import BaseModel
from upstash_redis.asyncio import Redis as AsyncRedis

from app.core.config import settings

T = TypeVar("T")

_GZ_PREFIX = "__gz__:"
_MAX_L1_KEYS = 450
_MAX_L1_BYTES = 48 * 1024 * 1024  # 48 MB hard ceiling for L1 RAM cache
_L2_GET_TIMEOUT = 0.65
_L2_SET_TIMEOUT = 1.0
_L2_DAILY_CMD_BUDGET = 7500  # Preserves 25% of Upstash 10k/day limit for auth & locks

_redis_client: AsyncRedis | None = None

# key -> (expires_at_monotonic, value, estimated_bytes)
_l1_cache: OrderedDict[str, tuple[float, Any, int]] = OrderedDict()
_l1_total_bytes: int = 0

# Loop-scoped singleflight locks so cross-test event loop changes never collide
_loop_locks: WeakKeyDictionary[asyncio.AbstractEventLoop, OrderedDict[str, asyncio.Lock]] = (
    WeakKeyDictionary()
)

# Daily L2 command budget tracker (UTC day)
_l2_cmd_day: str = ""
_l2_cmd_count: int = 0
_l2_quota_warned_day: str = ""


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


def _estimate_bytes(val: Any) -> int:
    """Fast memory footprint estimate to keep L1 bounded inside container RAM."""
    if val is None:
        return 64
    if isinstance(val, (bytes, bytearray)):
        return len(val) + 64
    if isinstance(val, str):
        return len(val.encode("utf-8", errors="ignore")) + 64
    if isinstance(val, BaseModel):
        try:
            return len(val.model_dump_json()) + 256
        except Exception:
            return sys.getsizeof(val)
    if isinstance(val, (dict, list)):
        try:
            return len(json.dumps(val, separators=(",", ":"), default=str)) + 128
        except Exception:
            return sys.getsizeof(val)
    return sys.getsizeof(val)


def _evict_l1_entry(key: str) -> None:
    global _l1_total_bytes
    removed = _l1_cache.pop(key, None)
    if removed is not None:
        _l1_total_bytes = max(0, _l1_total_bytes - removed[2])


def _get_from_l1(key: str) -> Any | None:
    entry = _l1_cache.get(key)
    if entry is None:
        return None
    expires_at, val, _ = entry
    if time.monotonic() > expires_at:
        _evict_l1_entry(key)
        return None
    _l1_cache.move_to_end(key)
    return val


def _set_to_l1(key: str, val: Any, ttl_seconds: float, est_bytes: int | None = None) -> None:
    global _l1_total_bytes
    if ttl_seconds <= 0:
        return
    size = est_bytes if est_bytes is not None else _estimate_bytes(val)
    # Never let a single giant outlier blow the L1 RAM ceiling
    if size > _MAX_L1_BYTES // 4:
        return
    if key in _l1_cache:
        _evict_l1_entry(key)
    while _l1_cache and (len(_l1_cache) >= _MAX_L1_KEYS or _l1_total_bytes + size > _MAX_L1_BYTES):
        _, (_, _, evicted_size) = _l1_cache.popitem(last=False)
        _l1_total_bytes = max(0, _l1_total_bytes - evicted_size)
    _l1_cache[key] = (time.monotonic() + ttl_seconds, val, size)
    _l1_total_bytes += size


def invalidate_l1(pattern_or_key: str) -> None:
    """Invalidates matching L1 cache keys."""
    if pattern_or_key in _l1_cache:
        _evict_l1_entry(pattern_or_key)
    else:
        to_del = [k for k in _l1_cache if pattern_or_key in k]
        for k in to_del:
            _evict_l1_entry(k)


def clear_l1_cache() -> None:
    """Clears all in-memory L1 cache entries and resets byte accounting."""
    global _l1_total_bytes
    _l1_cache.clear()
    _l1_total_bytes = 0


def get_cache_stats() -> dict[str, Any]:
    """Returns non-PII L1 & L2 quota metrics for diagnostics."""
    today = datetime.now(UTC).date().isoformat()
    used_today = _l2_cmd_count if _l2_cmd_day == today else 0
    return {
        "l1_keys": len(_l1_cache),
        "l1_max_keys": _MAX_L1_KEYS,
        "l1_bytes": _l1_total_bytes,
        "l1_max_bytes": _MAX_L1_BYTES,
        "l2_day_utc": today,
        "l2_cmds_today": used_today,
        "l2_daily_budget": _L2_DAILY_CMD_BUDGET,
    }


def _allow_l2_command() -> bool:
    """Checks and records an L2 cache command against the daily quota shield."""
    global _l2_cmd_day, _l2_cmd_count, _l2_quota_warned_day
    today = datetime.now(UTC).date().isoformat()
    if _l2_cmd_day != today:
        _l2_cmd_day = today
        _l2_cmd_count = 0
    if _l2_cmd_count >= _L2_DAILY_CMD_BUDGET:
        if _l2_quota_warned_day != today:
            _l2_quota_warned_day = today
            logger.warning(
                "L2 Redis cache daily command shield triggered ({}/{} on {}). "
                "Failing open to L1 + compute until next UTC day.",
                _l2_cmd_count,
                _L2_DAILY_CMD_BUDGET,
                today,
            )
        return False
    _l2_cmd_count += 1
    return True


def _get_singleflight_lock(key: str) -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    table = _loop_locks.get(loop)
    if table is None:
        table = OrderedDict()
        _loop_locks[loop] = table
    lock = table.get(key)
    if lock is not None:
        table.move_to_end(key)
        return lock
    lock = asyncio.Lock()
    table[key] = lock
    if len(table) > 1024:
        for k in list(table.keys()):
            if not table[k].locked():
                table.pop(k, None)
                if len(table) <= 768:
                    break
    return lock


def _encode_l2_payload(value: Any, compress_threshold: int) -> tuple[str, int]:
    """Serializes BaseModel/dict/list/primitive to compact string (gzipped when large)."""
    if isinstance(value, BaseModel):
        raw_str = value.model_dump_json()
        raw_bytes = raw_str.encode("utf-8")
    elif isinstance(value, (dict, list)):
        raw_str = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
        raw_bytes = raw_str.encode("utf-8")
    else:
        raw_str = str(value)
        raw_bytes = raw_str.encode("utf-8")

    est_bytes = len(raw_bytes) + 128
    if compress_threshold > 0 and len(raw_bytes) >= compress_threshold:
        gz = gzip.compress(raw_bytes, compresslevel=6)
        b64 = _GZ_PREFIX + base64.b64encode(gz).decode("ascii")
        if len(b64) < len(raw_str):
            return b64, est_bytes
    return raw_str, est_bytes


def _decode_l2_payload(raw: Any) -> Any:
    """Decodes plain JSON, primitives, or gzipped L2 payloads."""
    if isinstance(raw, (dict, list, int, float, bool)):
        return raw
    if not isinstance(raw, str):
        return raw
    if raw.startswith(_GZ_PREFIX):
        compressed = base64.b64decode(raw[len(_GZ_PREFIX) :].encode("ascii"))
        raw = gzip.decompress(compressed).decode("utf-8")
    try:
        return json.loads(raw)
    except Exception:
        return raw


def _isolate_return(val: Any, model_cls: type[Any] | None, isolate: bool) -> Any:
    if model_cls is not None:
        if isinstance(val, model_cls):
            return val.model_copy()
        return model_cls.model_validate(val)
    if isolate and isinstance(val, (dict, list)):
        return copy.deepcopy(val)
    return val


async def cached_fetch[T](
    key: str,
    fetcher: Callable[[], Coroutine[Any, Any, T]],
    ttl_seconds: int = 300,
    l1_ttl_seconds: int = 30,
    *,
    use_l2: bool = True,
    model_cls: type[Any] | None = None,
    compress_threshold: int = 2048,
    isolate: bool = True,
) -> T:
    """Multi-tier cache: L1 (LRU RAM) -> L2 (Gzipped Upstash Redis) -> Singleflight Compute.

    Zero Redis commands and zero bandwidth are used on L1 hits or when `use_l2=False`.
    """
    # 1. Fast L1 hit (zero lock contention)
    l1_hit = _get_from_l1(key)
    if l1_hit is not None:
        return _isolate_return(l1_hit, model_cls, isolate)

    lock = _get_singleflight_lock(key)
    async with lock:
        # 2. Re-check L1 after acquiring singleflight lock
        l1_hit = _get_from_l1(key)
        if l1_hit is not None:
            return _isolate_return(l1_hit, model_cls, isolate)

        # 3. Check L2 Upstash Redis (when enabled and within daily quota)
        client = get_redis() if (use_l2 and ttl_seconds > 0) else None
        if client is not None and _allow_l2_command():
            try:
                raw = await asyncio.wait_for(client.get(key), timeout=_L2_GET_TIMEOUT)
                if raw is not None:
                    decoded = _decode_l2_payload(raw)
                    cached_obj = (
                        model_cls.model_validate(decoded) if model_cls is not None else decoded
                    )
                    _set_to_l1(key, cached_obj, l1_ttl_seconds)
                    return _isolate_return(cached_obj, model_cls, isolate)
            except Exception as exc:
                logger.debug("Upstash Redis get error on {}: {}", key, exc)

        # 4. Singleflight compute from primary engine / DB
        result = await fetcher()

        # 5. Store in L1 and compressed L2
        if result is not None:
            if model_cls is not None and not isinstance(result, model_cls):
                cached_obj = model_cls.model_validate(result)
            else:
                cached_obj = result
            if client is not None and ttl_seconds > 0 and _allow_l2_command():
                try:
                    payload, est_bytes = _encode_l2_payload(cached_obj, compress_threshold)
                    _set_to_l1(key, cached_obj, l1_ttl_seconds, est_bytes=est_bytes)
                    await asyncio.wait_for(
                        client.set(key, payload, ex=ttl_seconds), timeout=_L2_SET_TIMEOUT
                    )
                except Exception as exc:
                    _set_to_l1(key, cached_obj, l1_ttl_seconds)
                    logger.debug("Upstash Redis set error on {}: {}", key, exc)
            else:
                _set_to_l1(key, cached_obj, l1_ttl_seconds)
            return _isolate_return(cached_obj, model_cls, isolate)

        return result


async def invalidate_cache(key: str) -> None:
    """Evicts a key from both L1 memory and Upstash Redis."""
    invalidate_l1(key)
    client = get_redis()
    if client is not None:
        try:
            await asyncio.wait_for(client.delete(key), timeout=_L2_GET_TIMEOUT)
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
