"""When the Moon reaches a point of the zodiac, and the Panchak it runs through on the way."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

PANCHAK_START = 300.0  # third quarter of Dhanishta; it ends with Revati, at 360 degrees
_MEAN_SPEED = 13.17636  # degrees a day


def moon_longitude(swe: Any, jd: float) -> float:
    return float(swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)[0][0]) % 360.0


def moon_reaches(swe: Any, jd: float, target: float, *, before: bool = False) -> float:
    """Julian day of the Moon's next arrival at `target` (its last one with `before`).

    Works in whichever ayanamsa is set, and is good to about a second.
    """
    lon = moon_longitude(swe, jd)
    gap = -((lon - target) % 360.0) if before else (target - lon) % 360.0
    at = jd + gap / _MEAN_SPEED
    for _ in range(6):
        pos = swe.calc_ut(at, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)[0]
        off = (target - float(pos[0]) + 180.0) % 360.0 - 180.0
        at += off / (float(pos[3]) or _MEAN_SPEED)
        if abs(off) < 1e-6:
            break
    return at


def utc_of(jd: float) -> datetime:
    return datetime(1970, 1, 1, tzinfo=UTC) + timedelta(days=jd - 2440587.5)


def iso_utc(jd: float) -> str:
    return utc_of(jd).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def in_panchak(moon_lon: float) -> bool:
    return moon_lon % 360.0 >= PANCHAK_START


def panchak_begins(swe: Any, jd: float, tz_offset_hours: float) -> tuple[float, int]:
    """The start of the Panchak running at `jd`, and its weekday (0 = Sunday), which gives its kind."""
    start = moon_reaches(swe, jd, PANCHAK_START, before=True)
    return start, ((utc_of(start) + timedelta(hours=tz_offset_hours)).weekday() + 1) % 7
