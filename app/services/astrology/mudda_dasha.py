"""Mudda (Tajika annual Vimshottari) dasha.

The 120-year Vimshottari cycle compressed into one solar year (B.V. Raman,
"Varshaphal"; Tajika Neelakanthi):

- Periods in a 360-unit year: Sun 18, Moon 30, Mars 21, Rahu 54, Jupiter 48,
  Saturn 57, Mercury 51, Ketu 21, Venus 60 (the Vimshottari years x 3).
- First lord: (birth nakshatra number from Ashwini = 1) + (completed years) - 2,
  divided by 9; remainder 1 Sun, 2 Moon, 3 Mars, 4 Rahu, 5 Jupiter, 6 Saturn,
  7 Mercury, 8 Ketu, 0 Venus.
- The first period runs only for the part of the birth nakshatra the Moon had
  still to cover at birth, as in the natal Vimshottari balance.
- The 360 units are spread over the real solar year, from this Varsha Pravesh
  to the next one, so the last period ends exactly at the next birthday chart.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

ORDER = ("Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus")
UNITS = {
    "Sun": 18,
    "Moon": 30,
    "Mars": 21,
    "Rahu": 54,
    "Jupiter": 48,
    "Saturn": 57,
    "Mercury": 51,
    "Ketu": 21,
    "Venus": 60,
}
YEAR_UNITS = 360
NAKSHATRA_SPAN = 360.0 / 27.0
_REMAINDER_LORD = {
    1: "Sun",
    2: "Moon",
    3: "Mars",
    4: "Rahu",
    5: "Jupiter",
    6: "Saturn",
    7: "Mercury",
    8: "Ketu",
    0: "Venus",
}


def first_lord(natal_moon_lon: float, completed_years: int) -> str:
    nakshatra_no = int((natal_moon_lon % 360.0) // NAKSHATRA_SPAN) + 1
    return _REMAINDER_LORD[(nakshatra_no + completed_years - 2) % 9]


def balance_fraction(natal_moon_lon: float) -> float:
    """Share of the birth nakshatra the Moon still had to cover (0 < f <= 1)."""
    done = (natal_moon_lon % 360.0) % NAKSHATRA_SPAN
    return max(1e-9, 1.0 - done / NAKSHATRA_SPAN)


def mudda_dasha(
    natal_moon_lon: float,
    completed_years: int,
    start: datetime,
    end: datetime,
) -> list[dict[str, Any]]:
    """Mudda periods from `start` (Varsha Pravesh) to `end` (next Varsha Pravesh).

    Returns rows of {lord, start, end, units}; together they cover the whole
    year with no gap, the last row ending at `end`.
    """
    if end <= start:
        raise ValueError("Varsha year must end after it starts")
    if completed_years < 0:
        raise ValueError("completed_years cannot be negative")
    per_unit = (end - start) / YEAR_UNITS
    lord = first_lord(natal_moon_lon, completed_years)
    idx = ORDER.index(lord)
    units_left = YEAR_UNITS * 1.0
    rows: list[dict[str, Any]] = []
    cursor = start
    first = True
    while units_left > 1e-9:
        name = ORDER[idx % 9]
        units = UNITS[name] * (balance_fraction(natal_moon_lon) if first else 1.0)
        units = min(units, units_left)
        stop = end if units_left - units <= 1e-9 else cursor + per_unit * units
        rows.append({"lord": name, "start": cursor, "end": stop, "units": round(units, 3)})
        cursor = stop
        units_left -= units
        idx += 1
        first = False
    return rows


def lord_at(rows: list[dict[str, Any]], when: datetime) -> str | None:
    for row in rows:
        if row["start"] <= when < row["end"]:
            return str(row["lord"])
    return None
