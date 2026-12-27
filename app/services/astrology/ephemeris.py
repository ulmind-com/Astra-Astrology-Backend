"""Thread-safe access to the ephemeris, with the `swisseph` call shapes.

Positions come from `ephem_engine` (NASA JPL DE440 through jplephem/skyfield),
which replaced Swiss Ephemeris and its AGPL/paid licence. Callers keep using
the names they always did: `swe.calc_ut`, `swe.set_sid_mode`, `swe.SIDM_LAHIRI`.

Import `swe` from here. It behaves like the old module, but:

* `set_sid_mode` records the ayanamsa for the calling thread only, so a KP
  request (Krishnamurti) in one worker thread cannot shift a Lahiri kundli
  being built in another;
* every other ephemeris call runs under one process-wide lock with the calling
  thread's ayanamsa (Lahiri until the thread sets one).

Pure date helpers skip the lock. Constants and the Error class pass through.

Importing this module fails (ImportError) when the DE440 file is missing, so
callers that guard the import report "ephemeris unavailable" (HTTP 503)
instead of silently falling back to approximate values.
"""

from __future__ import annotations

import threading
from functools import lru_cache
from typing import Any

from app.services.astrology import ephem_engine as _engine

try:
    _engine._ephemeris()
except Exception as exc:  # pragma: no cover - deployment problem
    raise ImportError(f"JPL ephemeris unavailable: {exc}") from exc

DEFAULT_SID_MODE: tuple[int, float, float] = (_engine.SIDM_LAHIRI, 0.0, 0.0)

_LOCK = threading.RLock()
_local = threading.local()

# Functions with no dependence on ephemeris state.
_PURE = frozenset({"julday", "revjul"})
# Functions whose result depends on the selected ayanamsa.
_SIDEREAL = frozenset({"calc_ut", "get_ayanamsa_ut", "houses_ex"})


@lru_cache(maxsize=8192)
def _cached_calc_ut(
    jd_ut: float, body: int, flags: int, sid_mode: int
) -> tuple[tuple[float, float, float, float, float, float], int]:
    with _LOCK:
        return _engine.calc_ut(jd_ut, body, flags, sid_mode=sid_mode)


@lru_cache(maxsize=4096)
def _cached_get_ayanamsa_ut(jd_ut: float, sid_mode: int) -> float:
    with _LOCK:
        return _engine.get_ayanamsa_ut(jd_ut, sid_mode=sid_mode)


@lru_cache(maxsize=2048)
def _cached_houses_ex(
    jd_ut: float, lat: float, lon: float, hsys: bytes, flags: int, sid_mode: int
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    with _LOCK:
        return _engine.houses_ex(jd_ut, lat, lon, hsys, flags, sid_mode=sid_mode)


@lru_cache(maxsize=2048)
def _cached_rise_trans(
    jd_ut: float,
    body: int,
    rsmi: int,
    geopos: tuple[float, ...],
    atpress: float,
    attemp: float,
    flags: int,
) -> tuple[int, tuple[float, ...]]:
    with _LOCK:
        return _engine.rise_trans(jd_ut, body, rsmi, geopos, atpress, attemp, flags)


def _swe_calc_ut(
    jd_ut: float, body: int, flags: int = _engine.FLG_SWIEPH
) -> tuple[tuple[float, float, float, float, float, float], int]:
    f = int(flags)
    sid = current_sid_mode()[0] if (f & _engine.FLG_SIDEREAL) else _engine.SIDM_LAHIRI
    return _cached_calc_ut(float(jd_ut), int(body), f, sid)


_swe_calc_ut.cache_info = _cached_calc_ut.cache_info  # type: ignore[attr-defined]
_swe_calc_ut.cache_clear = _cached_calc_ut.cache_clear  # type: ignore[attr-defined]


def _swe_get_ayanamsa_ut(jd_ut: float) -> float:
    return _cached_get_ayanamsa_ut(float(jd_ut), current_sid_mode()[0])


_swe_get_ayanamsa_ut.cache_info = _cached_get_ayanamsa_ut.cache_info  # type: ignore[attr-defined]
_swe_get_ayanamsa_ut.cache_clear = _cached_get_ayanamsa_ut.cache_clear  # type: ignore[attr-defined]


def _swe_houses_ex(
    jd_ut: float,
    lat: float,
    lon: float,
    hsys: bytes = b"P",
    flags: int = 0,
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    f = int(flags)
    sid = current_sid_mode()[0] if (f & _engine.FLG_SIDEREAL) else _engine.SIDM_LAHIRI
    return _cached_houses_ex(float(jd_ut), float(lat), float(lon), hsys, f, sid)


_swe_houses_ex.cache_info = _cached_houses_ex.cache_info  # type: ignore[attr-defined]
_swe_houses_ex.cache_clear = _cached_houses_ex.cache_clear  # type: ignore[attr-defined]


def _swe_rise_trans(
    jd_ut: float,
    body: int,
    rsmi: int,
    geopos: Any,
    atpress: float = 0.0,
    attemp: float = 0.0,
    flags: int = 0,
) -> tuple[int, tuple[float, ...]]:
    geo = tuple(float(v) for v in geopos)
    return _cached_rise_trans(
        float(jd_ut), int(body), int(rsmi), geo, float(atpress), float(attemp), int(flags)
    )


_swe_rise_trans.cache_info = _cached_rise_trans.cache_info  # type: ignore[attr-defined]
_swe_rise_trans.cache_clear = _cached_rise_trans.cache_clear  # type: ignore[attr-defined]

_FAST_CACHED: dict[str, Any] = {
    "calc_ut": _swe_calc_ut,
    "get_ayanamsa_ut": _swe_get_ayanamsa_ut,
    "houses_ex": _swe_houses_ex,
    "rise_trans": _swe_rise_trans,
}


def clear_ephemeris_caches() -> None:
    """Clears all process-wide ephemeris primitive LRU caches."""
    _cached_calc_ut.cache_clear()
    _cached_get_ayanamsa_ut.cache_clear()
    _cached_houses_ex.cache_clear()
    _cached_rise_trans.cache_clear()


def current_sid_mode() -> tuple[int, float, float]:
    """The ayanamsa the calling thread has selected."""
    return getattr(_local, "mode", DEFAULT_SID_MODE)


class _ThreadSafeSwe:
    """Drop-in stand-in for the `swisseph` module."""

    def __init__(self) -> None:
        self._wrapped: dict[str, Any] = {}

    def set_sid_mode(self, mode: int, t0: float = 0.0, ayan_t0: float = 0.0) -> None:
        if mode not in _engine._AYANAMSA_OFFSET_ARCSEC and mode not in _engine._STAR_AYANAMSA:
            raise _engine.Error(f"unsupported ayanamsa mode {mode}")
        _local.mode = (mode, t0, ayan_t0)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        cached_fn = _FAST_CACHED.get(name)
        if cached_fn is not None:
            return cached_fn
        attr = getattr(_engine, name)  # AttributeError for unknown names, like the module
        if not callable(attr) or isinstance(attr, type) or name in _PURE:
            return attr
        wrapped = self._wrapped.get(name)
        if wrapped is None:
            if name in _SIDEREAL:

                def wrapped(*args: Any, _fn: Any = attr, **kwargs: Any) -> Any:
                    kwargs["sid_mode"] = current_sid_mode()[0]
                    with _LOCK:
                        return _fn(*args, **kwargs)

            else:

                def wrapped(*args: Any, _fn: Any = attr, **kwargs: Any) -> Any:
                    with _LOCK:
                        return _fn(*args, **kwargs)

            wrapped.__name__ = name
            self._wrapped[name] = wrapped
        return wrapped


swe = _ThreadSafeSwe()
