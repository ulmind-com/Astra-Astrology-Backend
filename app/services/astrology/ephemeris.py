"""Thread-safe access to Swiss Ephemeris.

`swe.set_sid_mode` is process-wide state in the C library. The API runs some
calculations in worker threads (the Kundli PDF via asyncio.to_thread) while the
event loop serves other requests, so a KP request (Krishnamurti ayanamsa) could
switch the mode under a Lahiri kundli, or the other way round, shifting every
sidereal longitude by about 6 arcminutes.

Import `swe` from here instead of `swisseph`. It behaves like the module, but:

* `set_sid_mode` records the ayanamsa for the calling thread only;
* every other ephemeris call runs under one process-wide lock, after applying
  the calling thread's ayanamsa (Lahiri until the thread sets one).

Pure date helpers skip the lock. Constants and exception classes pass through.
"""

from __future__ import annotations

import threading
from typing import Any

import swisseph as _swe

DEFAULT_SID_MODE: tuple[int, float, float] = (_swe.SIDM_LAHIRI, 0.0, 0.0)

_LOCK = threading.RLock()
_local = threading.local()

# Functions with no dependence on ephemeris state.
_PURE = frozenset({"julday", "revjul", "degnorm", "radnorm", "day_of_week", "difdegn", "difdeg2n"})


def current_sid_mode() -> tuple[int, float, float]:
    """The ayanamsa the calling thread has selected."""
    return getattr(_local, "mode", DEFAULT_SID_MODE)


class _ThreadSafeSwe:
    """Drop-in stand-in for the `swisseph` module."""

    def __init__(self) -> None:
        self._wrapped: dict[str, Any] = {}

    def set_sid_mode(self, mode: int, t0: float = 0.0, ayan_t0: float = 0.0) -> None:
        _local.mode = (mode, t0, ayan_t0)

    def __getattr__(self, name: str) -> Any:
        attr = getattr(_swe, name)  # AttributeError for unknown names, like the module
        if not callable(attr) or isinstance(attr, type) or name in _PURE:
            return attr
        wrapped = self._wrapped.get(name)
        if wrapped is None:

            def wrapped(*args: Any, _fn: Any = attr, **kwargs: Any) -> Any:
                mode = current_sid_mode()
                with _LOCK:
                    # Always re-apply: code holding the raw module may have changed it.
                    _swe.set_sid_mode(*mode)
                    return _fn(*args, **kwargs)

            wrapped.__name__ = name
            self._wrapped[name] = wrapped
        return wrapped


swe = _ThreadSafeSwe()
