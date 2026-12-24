"""Foreign travel and settlement in the birth chart.

Implements the house rules of the client's reference "Abroad Travel and Settlement"
(Vedic astrology): the 4th house is the birthplace, the 7th, 9th and 12th are
journeys, distant lands and living away, the 10th is the work that takes one there
and the 5th is study. All wording lives in app/data/foreign_travel_text.py.

Only the calculation is here. Every rule returns True or False from the chart
itself; nothing is assumed when the birth time is missing, because the houses
cannot be known without it.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from app.services.astrology.gochar import _SIGN_LORDS, _ayanamsa_guard, _jd, positions_at
from app.services.astrology.gochar import _longitude as sidereal_longitude
from app.services.astrology.graha_drishti import ASPECT_HOUSES
from app.services.astrology.house_utils import sidereal_houses

PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
_MALEFICS = ("Saturn", "Mars", "Rahu", "Ketu")
_MOVABLE = {1, 4, 7, 10}
_KENDRA = {1, 4, 7, 10}

#: Points each rule adds to the chart index.
RULE_POINTS: dict[str, int] = {
    "exchange_4_12": 16,
    "career_abroad": 14,
    "lord4_dusthana": 10,
    "lord9_in_12": 10,
    "home_afflicted": 10,
    "moon_travel": 10,
    "study_abroad": 9,
    "home_away_bond": 8,
    "nodes_12": 8,
    "marriage_abroad": 8,
    "nodes_4": 7,
    "movable_kendra": 7,
    "dispositor_link": 5,
}


class Chart:
    def __init__(self, signs: dict[str, int], lagna: int, moon_longitude: float) -> None:
        self.signs = signs
        self.lagna = lagna
        self.moon_longitude = moon_longitude

    def house(self, planet: str, base: int | None = None) -> int:
        return (self.signs[planet] - (base or self.lagna)) % 12 + 1

    def lord(self, house: int, base: int | None = None) -> str:
        return _SIGN_LORDS[((base or self.lagna) + house - 2) % 12 + 1]

    def aspects(self, planet: str, house: int, base: int | None = None) -> bool:
        """Whether the planet's drishti falls on the house. Nodes are given none."""
        if planet in ("Rahu", "Ketu"):
            return False
        own = self.house(planet, base)
        return any((own + n - 2) % 12 + 1 == house for n in ASPECT_HOUSES[planet])

    def linked(self, a: str, b: str) -> bool:
        """The classical bonds: same lord, together, exchange of signs, mutual aspect."""
        if a == b or self.signs[a] == self.signs[b]:
            return True
        if _SIGN_LORDS[self.signs[a]] == b and _SIGN_LORDS[self.signs[b]] == a:
            return True
        return self.aspects(a, self.house(b)) and self.aspects(b, self.house(a))

    @property
    def pada_lagna(self) -> int:
        lord_sign = self.signs[self.lord(1)]
        distance = (lord_sign - self.lagna) % 12
        pada = (lord_sign + distance - 1) % 12 + 1
        # Jaimini's exception: the pada cannot fall in the 1st or 7th itself.
        if (pada - self.lagna) % 12 in (0, 6):
            pada = (pada + 8) % 12 + 1
        return pada


def cast(birth_utc: datetime, latitude: float, longitude: float) -> Chart:
    positions = positions_at(birth_utc)
    with _ayanamsa_guard("lahiri"):
        _cusps, angles = sidereal_houses(_jd(birth_utc), latitude, longitude, b"W")
    return Chart(
        signs={p: int(positions[p]["sign_num"]) for p in PLANETS},
        lagna=int(float(angles[0]) % 360 // 30) + 1,
        moon_longitude=float(positions["Moon"]["longitude"]),
    )


def rules(chart: Chart) -> dict[str, bool]:
    c = chart
    lord = {h: c.lord(h) for h in range(1, 13)}
    moon_sign = c.signs["Moon"]
    bases = (c.lagna, moon_sign, c.pada_lagna)

    def tied(a: int, b: int) -> bool:
        return (
            c.house(lord[a]) == b
            or c.house(lord[b]) == a
            or (lord[a] != lord[b] and c.linked(lord[a], lord[b]))
        )

    def joined(a: int, b: int) -> bool:
        """As tied(), and also when one planet rules both houses."""
        return lord[a] == lord[b] or tied(a, b)

    exchange = lord[4] != lord[12] and c.house(lord[4]) == 12 and c.house(lord[12]) == 4

    def afflicted(base: int) -> bool:
        hits = sum(1 for p in _MALEFICS if c.house(p, base) == 4 or c.aspects(p, 4, base))
        return hits >= 2

    moon_house = c.house("Moon")
    dispositor = _SIGN_LORDS[moon_sign]
    in_movable_kendra = sum(1 for p in PLANETS if c.signs[p] in _MOVABLE and c.house(p) in _KENDRA)
    return {
        "exchange_4_12": exchange,
        "career_abroad": c.linked(lord[4], lord[10]) and c.linked(lord[12], lord[10]),
        "lord4_dusthana": c.house(lord[4]) in (6, 8, 12),
        "lord9_in_12": c.house(lord[9]) == 12,
        # The reference asks for the affliction to be seen from Lagna, Moon and Pada
        # Lagna; from Lagna plus one more is taken as confirmed.
        "home_afflicted": afflicted(bases[0]) and (afflicted(bases[1]) or afflicted(bases[2])),
        "moon_travel": moon_house == 9
        or (moon_sign in (2, 4, 12) and moon_house in (1, 4, 7, 8, 9, 10, 12)),
        # 5th with 12th directly, or the 5th-9th-12th chain through a shared lord.
        "study_abroad": tied(5, 12) or (tied(5, 9) and (joined(5, 12) or joined(9, 12))),
        "home_away_bond": not exchange and lord[4] != lord[12] and c.linked(lord[4], lord[12]),
        "nodes_12": c.house("Rahu") in (6, 12),
        "marriage_abroad": tied(7, 12) or c.house(lord[7]) == 9,
        "nodes_4": "Rahu" in _with(c, lord[4])
        or "Ketu" in _with(c, lord[4])
        or c.house("Rahu") in (4, 10),
        "movable_kendra": in_movable_kendra >= 5,
        "dispositor_link": c.house(dispositor) in (9, 12)
        or (dispositor not in ("Moon", lord[12]) and c.linked(dispositor, lord[12])),
    }


def _with(chart: Chart, planet: str) -> set[str]:
    return {p for p in PLANETS if p != planet and chart.signs[p] == chart.signs[planet]}


def travel_strength(chart: Chart, planet: str) -> int:
    """How directly a planet speaks for distant lands: 0 none, 1 weak, 2 clear, 3 strong."""
    owns = {h for h in (3, 7, 9, 12) if chart.lord(h) == planet}
    sits = chart.house(planet)
    score = 0
    if 12 in owns or sits == 12:
        score += 2
    if 9 in owns or sits == 9:
        score += 1
    if 7 in owns or sits == 7 or 3 in owns or sits == 3:
        score += 1
    if planet in ("Rahu", "Ketu"):  # a node gives the result of its sign lord
        lord = _SIGN_LORDS[chart.signs[planet]]
        if chart.lord(12) == lord or chart.house(lord) == 12:
            score += 1
    return min(score, 3)


def dasha_windows(
    chart: Chart, birth_utc: datetime, now: datetime, years: int = 15
) -> list[dict[str, Any]]:
    """Antardashas in which both ruling planets are tied to foreign lands."""
    from app.services.astrology.dasha_calculator import _calculate_uncompressed_vimshottari

    _balance, periods, _running = _calculate_uncompressed_vimshottari(
        birth_dt=birth_utc, moon_lon=chart.moon_longitude, current_dt=now
    )
    horizon = now + timedelta(days=365.25 * years)
    found: list[dict[str, Any]] = []
    for major in periods:
        major_score = travel_strength(chart, major.lord)
        for minor in major.sub_periods:
            start, end = _date(minor.start_date), _date(minor.end_date)
            if start is None or end is None or end <= now or start >= horizon:
                continue
            minor_score = travel_strength(chart, minor.lord)
            if minor_score == 0 or major_score + minor_score < 3:
                continue
            found.append(
                {
                    "major": major.lord,
                    "minor": minor.lord,
                    "start": max(start, now),
                    "end": end,
                    "score": major_score + minor_score,
                }
            )
    return found


def _date(text: str) -> datetime | None:
    for pattern in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d %b %Y"):
        try:
            return datetime.strptime(text, pattern).replace(tzinfo=UTC)
        except (TypeError, ValueError):
            continue
    return None


def double_transits(
    chart: Chart, now: datetime, years: int = 15
) -> list[tuple[datetime, datetime]]:
    """Months in which Saturn and Jupiter both touch the 12th house from Lagna."""
    spans: list[tuple[datetime, datetime]] = []
    start: datetime | None = None
    step = timedelta(days=30.4375)
    with _ayanamsa_guard("lahiri"):
        for index in range(int(years * 12) + 1):
            when = now + step * index
            jd = _jd(when)
            both = True
            for planet in ("Saturn", "Jupiter"):
                sign = int(sidereal_longitude(jd, planet)[0] // 30) + 1
                house = (sign - chart.lagna) % 12 + 1
                if house != 12 and not any(
                    (house + n - 2) % 12 + 1 == 12 for n in ASPECT_HOUSES[planet]
                ):
                    both = False
                    break
            if both and start is None:
                start = when
            elif not both and start is not None:
                spans.append((start, when))
                start = None
    if start is not None:
        spans.append((start, now + step * int(years * 12)))
    return spans


def analyse(birth: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """The chart half of the foreign-travel reading, without wording.

    status: "ok", "needs_birth_date", "needs_birth_time" or "needs_birth_place".
    """
    if not birth.get("birth_date"):
        return {"status": "needs_birth_date"}
    if birth.get("birth_time_known") is False or not birth.get("birth_time"):
        return {"status": "needs_birth_time"}
    if (
        birth.get("birth_place_known") is False
        or birth.get("latitude") is None
        or birth.get("longitude") is None
    ):
        return {"status": "needs_birth_place"}
    try:
        day = str(birth["birth_date"])[:10]
        clock = str(birth["birth_time"])[:5]
        local = datetime.strptime(f"{day} {clock}", "%Y-%m-%d %H:%M")
        offset = float(birth.get("timezone_offset", 5.5))
        latitude, longitude = float(birth["latitude"]), float(birth["longitude"])
    except (TypeError, ValueError):
        return {"status": "needs_birth_date"}
    if not (
        1800 <= local.year <= 2100
        and -14 <= offset <= 14
        and abs(latitude) <= 90
        and abs(longitude) <= 180
    ):
        return {"status": "needs_birth_date"}
    birth_utc = local.replace(tzinfo=timezone(timedelta(hours=offset))).astimezone(UTC)
    now = now or datetime.now(UTC)
    chart = cast(birth_utc, latitude, longitude)
    fired = rules(chart)
    transits = double_transits(chart, now)
    windows = dasha_windows(chart, birth_utc, now)
    for window in windows:
        window["transit"] = any(a < window["end"] and b > window["start"] for a, b in transits)
    # The three clearest, then put back in time order.
    best = sorted(windows, key=lambda w: (-(w["score"] + (1 if w["transit"] else 0)), w["start"]))[
        :3
    ]
    return {
        "status": "ok",
        "lagna": chart.lagna,
        "moon_sign": chart.signs["Moon"],
        "index": min(100, sum(RULE_POINTS[k] for k, on in fired.items() if on)),
        "rules": fired,
        "windows": sorted(best, key=lambda w: w["start"]),
        "lord_12": chart.lord(12),
        "lord_4": chart.lord(4),
    }
