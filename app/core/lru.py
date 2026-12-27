"""Thread-safe bounded TTL + LRU in-memory cache."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict


class TTLLRUCache[K, V]:
    """Thread-safe O(1) LRU cache with per-entry TTL and zero full-flush cliffs."""

    def __init__(self, maxsize: int = 128, ttl_seconds: float | None = 60.0) -> None:
        if maxsize <= 0:
            raise ValueError("maxsize must be > 0")
        self.maxsize = int(maxsize)
        self.ttl_seconds = ttl_seconds
        self._data: OrderedDict[K, tuple[float, V]] = OrderedDict()
        self._lock = threading.RLock()

    def get(self, key: K, *, now: float | None = None) -> V | None:
        ts_now = time.monotonic() if now is None else now
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None
            ts, value = entry
            if self.ttl_seconds is not None and (ts_now - ts) >= self.ttl_seconds:
                del self._data[key]
                return None
            self._data.move_to_end(key)
            return value

    def set(self, key: K, value: V, *, now: float | None = None) -> None:
        ts_now = time.monotonic() if now is None else now
        with self._lock:
            if key in self._data:
                self._data[key] = (ts_now, value)
                self._data.move_to_end(key)
                return
            self._data[key] = (ts_now, value)
            while len(self._data) > self.maxsize:
                self._data.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)

    def __contains__(self, key: object) -> bool:
        with self._lock:
            return key in self._data
