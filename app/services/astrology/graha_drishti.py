"""Parashari graha drishti (planetary aspects) on the twelve houses, by whole sign.

Every planet aspects the 7th sign from itself; Mars also the 4th and 8th,
Jupiter the 5th and 9th, Saturn the 3rd and 10th (BPHS). Rahu and Ketu are left
out, as schools disagree on their aspects.

Benefics: Jupiter, Venus, a waxing Moon, and Mercury unless it shares a sign
with a malefic. Malefics: Sun, Mars, Saturn, a waning Moon, and Mercury when it
shares a sign with a malefic (Sun, Mars, Saturn, Rahu, Ketu or a waning Moon).
"""

from __future__ import annotations

from typing import Any

ASPECTING = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
ASPECT_HOUSES: dict[str, tuple[int, ...]] = {
    "Sun": (7,),
    "Moon": (7,),
    "Mars": (4, 7, 8),
    "Mercury": (7,),
    "Jupiter": (5, 7, 9),
    "Venus": (7,),
    "Saturn": (3, 7, 10),
}
SPECIAL = {"Mars": (4, 8), "Jupiter": (5, 9), "Saturn": (3, 10)}


def _sign(lon: float) -> int:
    return int((lon % 360.0) // 30) + 1


def planet_natures(positions: dict[str, float]) -> dict[str, str]:
    """'benefic' or 'malefic' for each of the seven aspecting planets."""
    moon_waxing = (positions["Moon"] - positions["Sun"]) % 360.0 < 180.0
    nature = {
        "Sun": "malefic",
        "Mars": "malefic",
        "Saturn": "malefic",
        "Jupiter": "benefic",
        "Venus": "benefic",
        "Moon": "benefic" if moon_waxing else "malefic",
    }
    malefic_signs = {
        _sign(positions[p]) for p in ("Sun", "Mars", "Saturn", "Rahu", "Ketu") if p in positions
    }
    if not moon_waxing:
        malefic_signs.add(_sign(positions["Moon"]))
    nature["Mercury"] = "malefic" if _sign(positions["Mercury"]) in malefic_signs else "benefic"
    return nature


def aspect_tables(positions: dict[str, float], asc_sign: int) -> dict[str, Any]:
    """Per-planet aspects and per-house aspecting planets (houses counted from asc_sign)."""
    nature = planet_natures(positions)
    planets: list[dict[str, Any]] = []
    houses: dict[int, dict[str, list[str]]] = {
        h: {"benefic": [], "malefic": []} for h in range(1, 13)
    }
    for p in ASPECTING:
        house = (_sign(positions[p]) - asc_sign) % 12 + 1
        aspected = [(house + n - 2) % 12 + 1 for n in ASPECT_HOUSES[p]]
        for h in aspected:
            houses[h][nature[p]].append(p)
        planets.append(
            {
                "planet": p,
                "house": house,
                "nature": nature[p],
                "seventh": (house + 5) % 12 + 1,
                "special": [(house + n - 2) % 12 + 1 for n in SPECIAL.get(p, ())],
            }
        )
    rows = []
    for h in range(1, 13):
        ben, mal = houses[h]["benefic"], houses[h]["malefic"]
        if ben and not mal:
            verdict = "Benefic aspects only"
        elif mal and not ben:
            verdict = "Malefic aspects only"
        elif ben and mal:
            verdict = f"Mixed ({len(ben)} benefic, {len(mal)} malefic)"
        else:
            verdict = "No planetary aspect"
        rows.append({"house": h, "benefic": ben, "malefic": mal, "verdict": verdict})
    return {"planets": planets, "houses": rows}
