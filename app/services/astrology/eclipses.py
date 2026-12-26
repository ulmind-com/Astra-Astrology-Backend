"""Solar and lunar eclipses: when they happen and what one place on Earth sees.

Everything comes from the positions of the Sun and Moon in JPL DE440. Penumbral
lunar eclipses are left out: the Moon barely dims and no Sutak is kept for them.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from app.services.astrology.ephemeris import swe

SolarType = Literal["total", "annular", "hybrid", "partial"]

_MIN = 1.0 / 1440.0
# The Sun or Moon counts as up when its upper edge clears the horizon.
_HORIZON_DEG = -0.83


@dataclass(frozen=True)
class Eclipse:
    kind: Literal["solar", "lunar"]
    type: SolarType  # what the best-placed people on Earth see
    maximum: float  # Julian day (UT), as is every other time here
    start: float
    end: float
    # What this place sees. None when it sees nothing at all.
    local_start: float | None = None
    local_end: float | None = None
    local_maximum: float | None = None
    local_type: SolarType | None = None
    magnitude: float = 0.0  # share of the disc's width covered at the local maximum

    @property
    def visible(self) -> bool:
        return self.local_start is not None


def _minimum(f: Callable[[float], float], a: float, b: float) -> float:
    """Where a function with one dip in [a, b] is lowest."""
    g = 0.6180339887498949
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = f(c), f(d)
    while b - a > 0.05 * _MIN:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = f(d)
    return (a + b) / 2.0


def _root(f: Callable[[float], float], inside: float, outside: float) -> float:
    """Where f crosses zero between a time it is negative and a time it is positive."""
    for _ in range(30):
        mid = (inside + outside) / 2.0
        if f(mid) < 0.0:
            inside = mid
        else:
            outside = mid
    return (inside + outside) / 2.0


def _seen(
    start: float, end: float, best: float, altitude: Callable[[float], float]
) -> tuple[float, float, float] | None:
    """The part of [start, end] with the body above the horizon, and its best moment."""
    steps = max(2, int((end - start) / (2 * _MIN)))
    times = [start + (end - start) * i / steps for i in range(steps + 1)]
    up = [altitude(t) > _HORIZON_DEG for t in times]
    if not any(up):
        return None

    def below(t: float) -> float:
        return _HORIZON_DEG - altitude(t)  # negative while it is up

    first, last = up.index(True), steps - up[::-1].index(True)
    a = start if first == 0 else _root(below, times[first], times[first - 1])
    b = end if last == steps else _root(below, times[last], times[last + 1])
    return a, b, min(max(best, a), b)


def solar_eclipse_near(new_moon: float, lat: float, lon: float) -> Eclipse | None:
    """The solar eclipse at this new moon, if there is one anywhere on Earth."""
    top = _minimum(lambda t: swe.moon_shadow_on_earth(t)[0], new_moon - 0.15, new_moon + 0.15)
    gamma, pen, umb, umb_top = swe.moon_shadow_on_earth(top)
    if gamma >= 0.9972 + pen:
        return None

    def off_earth(t: float) -> float:
        g, p, _, _ = swe.moon_shadow_on_earth(t)
        return g - 0.9972 - p

    kind: SolarType = "partial"
    if gamma < 0.9972 + abs(umb):
        kind = "annular" if umb_top > 0 else "hybrid" if umb > 0 else "total"
    start, end = _root(off_earth, top, top - 0.2), _root(off_earth, top, top + 0.2)
    world = {"kind": "solar", "type": kind, "maximum": top, "start": start, "end": end}

    def gap(t: float) -> float:
        sep, rs, rm, _, _ = swe.sun_moon_seen_from(t, lat, lon)
        return sep - rs - rm

    best = _minimum(lambda t: swe.sun_moon_seen_from(t, lat, lon)[0], start, end)
    if gap(best) >= 0.0:
        return Eclipse(**world)
    a, b = _root(gap, best, best - 0.15), _root(gap, best, best + 0.15)
    seen = _seen(a, b, best, lambda t: swe.sun_moon_seen_from(t, lat, lon)[3])
    if seen is None:
        return Eclipse(**world)
    a, b, best = seen
    sep, rs, rm, _, _ = swe.sun_moon_seen_from(best, lat, lon)
    here: SolarType = "partial"
    if sep < abs(rm - rs):
        here = "total" if rm >= rs else "annular"
    return Eclipse(
        **world,
        local_start=a,
        local_end=b,
        local_maximum=best,
        local_type=here,
        magnitude=(rs + rm - sep) / (2.0 * rs),
    )


def lunar_eclipse_near(full_moon: float, lat: float, lon: float) -> Eclipse | None:
    """The partial or total lunar eclipse at this full moon, if there is one."""
    top = _minimum(lambda t: swe.moon_in_earth_shadow(t)[0], full_moon - 0.15, full_moon + 0.15)
    sep, rm, umbra = swe.moon_in_earth_shadow(top)
    if sep >= umbra + rm:
        return None

    def outside(t: float) -> float:
        s, r, u = swe.moon_in_earth_shadow(t)
        return s - u - r

    start, end = _root(outside, top, top - 0.15), _root(outside, top, top + 0.15)
    kind: SolarType = "total" if sep <= umbra - rm else "partial"
    world = {"kind": "lunar", "type": kind, "maximum": top, "start": start, "end": end}
    seen = _seen(start, end, top, lambda t: swe.sun_moon_seen_from(t, lat, lon)[4])
    if seen is None:
        return Eclipse(**world)
    a, b, best = seen
    s, r, u = swe.moon_in_earth_shadow(best)
    return Eclipse(
        **world,
        local_start=a,
        local_end=b,
        local_maximum=best,
        local_type="total" if s <= u - r else "partial",
        magnitude=(u + r - s) / (2.0 * r),
    )
