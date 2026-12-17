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
