"""Sidereal house cusps that never fail at high latitudes.

Placidus and Koch cusps do not exist inside the polar circles, where Swiss
Ephemeris raises an error. The Ascendant and MC are still defined there, so
Equal houses from the Ascendant are used instead (the same fallback as
calculator._build_cusps), and a warning is logged.
"""

from __future__ import annotations

from typing import Any

from loguru import logger

try:  # pragma: no cover
    from app.services.astrology.ephemeris import swe
except ImportError:  # pragma: no cover
    swe = None


def sidereal_houses(jd_ut: float, lat: float, lon: float, hsys: bytes = b"P") -> tuple[Any, Any]:
    """swe.houses_ex(..., FLG_SIDEREAL), falling back to Equal houses where hsys is undefined."""
    try:
        return swe.houses_ex(jd_ut, lat, lon, hsys, swe.FLG_SIDEREAL)
    except swe.Error:
        if hsys == b"E":
            raise
        logger.warning(
            "House system {} undefined at latitude {:.2f}; using Equal houses", hsys.decode(), lat
        )
        return swe.houses_ex(jd_ut, lat, lon, b"E", swe.FLG_SIDEREAL)
