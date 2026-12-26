"""What changes inside one Panchang day, from one sunrise to the next.

A Panchang names the tithi, nakshatra, yoga and karana that rule at sunrise, but each of them hands
over to the next one at its own moment. Bhadra, Amrit Kaal and Durmuhurat all depend on those
moments, so the Panchang and the Muhurat pages both take them from here.
"""

from __future__ import annotations

import math
from typing import Any, Literal

from app.services.astrology.ephemeris import swe
from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER
from app.services.astrology.panchang import calculate_karana, calculate_tithi, calculate_yoga

Lang = Literal["en", "bn", "hi"]

NAK_SPAN = 360.0 / 27.0

# Muhurta Chintamani: Sunday Aryaman; Monday Brahma and Rakshasa; Tuesday Pitri and Agni; Wednesday
# Abhijit; Thursday Jala and Rakshasa; Friday Brahma and Pitri; Saturday Isha and Sarpa. The day
# and the night have fifteen muhurtas each; Agni is the seventh of the night. Monday is 0.
DURMUHURTAS: dict[int, tuple[tuple[str, int], ...]] = {
    0: (("day", 9), ("day", 12)),
    1: (("day", 4), ("night", 7)),
    2: (("day", 8),),
    3: (("day", 6), ("day", 12)),
    4: (("day", 4), ("day", 9)),
    5: (("day", 1), ("day", 2)),
    6: (("day", 14),),
}

# Where Amrit Kaal begins in each nakshatra, in sixtieths of the Moon's stay there. It lasts four.
AMRIT_START_GHATIS = (
    42, 48, 54, 52, 38, 35, 54, 44, 56,
    54, 44, 42, 45, 44, 38, 38, 34, 38,
    44, 48, 44, 34, 34, 42, 40, 48, 54,
)

# Vishti (Bhadra) is the seventh of the movable karanas, so it comes round eight times a month.
BHADRA_KARANAS = frozenset(range(8, 58, 7))

# Marriages, house entries and first haircuts wait while the Sun is in Sagittarius or Pisces.
KHARMAS_SIGNS = frozenset({8, 11})


def durmuhurta_windows(
    weekday_idx: int, sunrise_h: float, sunset_h: float, next_sunrise_h: float
) -> list[tuple[int, float, float]]:
    """(muhurta number, start hour, end hour) for the weekday; hours may run past 24."""
    day = (sunset_h - sunrise_h) % 24.0 or 12.0
    night = (next_sunrise_h - sunset_h) % 24.0 or 12.0
    out: list[tuple[int, float, float]] = []
    for part, number in DURMUHURTAS[weekday_idx % 7]:
        start = sunrise_h if part == "day" else sunrise_h + day
        length = (day if part == "day" else night) / 15.0
        out.append((number, start + (number - 1) * length, start + number * length))
    return out


class PanchangDay:
    """The Moon and Sun sampled through one day, in the ayanamsa that is set when it is built."""

    _STEP_H = 3
    _BACK_H = 30  # the Moon can stay in one nakshatra for almost 27 hours
    _AHEAD_H = 57

    def __init__(self, sunrise_jd: float, next_sunrise_jd: float, midnight_jd: float) -> None:
        self.sunrise = sunrise_jd
        self.next_sunrise = next_sunrise_jd
        self.midnight = midnight_jd
        self._t0 = sunrise_jd - self._BACK_H / 24.0
        self._moon: list[float] = []
        self._sun: list[float] = []
        for i in range((self._BACK_H + self._AHEAD_H) // self._STEP_H + 1):
            jd = self._t0 + i * self._STEP_H / 24.0
            for track, body in ((self._moon, swe.MOON), (self._sun, swe.SUN)):
                lon = float(swe.calc_ut(jd, body, swe.FLG_SIDEREAL)[0][0]) % 360.0
                if track:
                    lon = track[-1] + ((lon - track[-1] + 180.0) % 360.0 - 180.0)
                track.append(lon)

    def _at(self, track: list[float], jd: float) -> float:
        """Cubic through the four nearest samples: within a second of arc for the Moon."""
        x = (jd - self._t0) * 24.0 / self._STEP_H
        i = min(max(int(math.floor(x)) - 1, 0), len(track) - 4)
        u = x - i
        a, b, c, d = track[i : i + 4]
        return (
            -a * (u - 1) * (u - 2) * (u - 3) / 6
            + b * u * (u - 2) * (u - 3) / 2
            - c * u * (u - 1) * (u - 3) / 2
            + d * u * (u - 1) * (u - 2) / 6
        )

    def _value(self, kind: str, jd: float) -> float:
        moon = self._at(self._moon, jd)
        if kind == "nakshatra":
            return moon
        sun = self._at(self._sun, jd)
        return moon + sun if kind == "yoga" else moon - sun

    def _spans(self, kind: str) -> list[tuple[int, float, float]]:
        """(index counted from 0, start, end) of everything that rules during the day."""
        width = {"nakshatra": NAK_SPAN, "yoga": NAK_SPAN, "tithi": 12.0, "karana": 6.0}[kind]
        count = {"nakshatra": 27, "yoga": 27, "tithi": 30, "karana": 60}[kind]
        first = math.floor(self._value(kind, self.sunrise) / width)

        def crossing(boundary: int) -> float:
            lo, hi = self._t0, self._t0 + (self._BACK_H + self._AHEAD_H) / 24.0
            for _ in range(24):
                mid = (lo + hi) / 2.0
                if self._value(kind, mid) < boundary * width:
                    lo = mid
                else:
                    hi = mid
            return (lo + hi) / 2.0

        out: list[tuple[int, float, float]] = []
        k = first
        start = crossing(k)
        while start < self.next_sunrise and len(out) < 6:
            end = crossing(k + 1)
            out.append((k % count, start, end))
            k, start = k + 1, end
        return out

    def _minute(self, jd: float) -> int:
        return int(round((jd - self.midnight) * 1440.0))

    def limbs(self, lang: Lang) -> dict[str, list[dict[str, Any]]]:
        """Each limb in the order it rules; minutes count from the local midnight of the date."""

        def name(kind: str, i: int) -> str:
            if kind == "nakshatra":
                star = NAKSHATRAS_MASTER[i]
                return str(star.get(f"name_{lang}") or star["name_en"])
            if kind == "tithi":
                return str(calculate_tithi(0.0, i * 12.0 + 6.0, lang)["name"])
            if kind == "karana":
                return str(calculate_karana(0.0, i * 6.0 + 3.0, lang)["name"])
            return str(calculate_yoga(0.0, (i + 0.5) * NAK_SPAN, lang)["name"])

        return {
            kind: [
                {
                    "index": i + 1,
                    "name": name(kind, i),
                    "start_min": self._minute(start),
                    "end_min": self._minute(end),
                }
                for i, start, end in self._spans(kind)
            ]
            for kind in ("tithi", "nakshatra", "yoga", "karana")
        }

    def bhadra(self) -> list[tuple[float, float]]:
        """When Bhadra runs, cut to this day."""
        return [
            (max(start, self.sunrise), min(end, self.next_sunrise))
            for i, start, end in self._spans("karana")
            if i + 1 in BHADRA_KARANAS
        ]

    def amrit_kaal(self) -> list[tuple[float, float]]:
        """Every Amrit Kaal that begins this day: usually one, sometimes none or two."""
        out: list[tuple[float, float]] = []
        for i, start, end in self._spans("nakshatra"):
            ghati = (end - start) / 60.0
            begins = start + AMRIT_START_GHATIS[i] * ghati
            if self.sunrise <= begins < self.next_sunrise:
                out.append((begins, begins + 4 * ghati))
        return out


def ceremony_block(milestone_id: str, sun_lon: float, moon_lon: float) -> str:
    """"kharmas" or "chaturmas" when the season itself rules a ceremony out, else empty.

    Chaturmas runs from the bright eleventh of Ashadha to the bright eleventh of Kartika and is
    named in the cautions for marriage and the first haircut.
    """
    if milestone_id in ("vivah", "griha", "mundan") and int(sun_lon / 30.0) % 12 in KHARMAS_SIGNS:
        return "kharmas"
    if milestone_id in ("vivah", "mundan"):
        elongation = (moon_lon - sun_lon) % 360.0
        tithi = int(elongation / 12.0) + 1
        new_moon_sun = (sun_lon - elongation / 12.19075 * 0.9856) % 360.0
        month = (int(new_moon_sun / 30.0) + 1) % 12  # Chaitra 0
        if (month == 3 and tithi >= 11) or month in (4, 5, 6) or (month == 7 and tithi < 11):
            return "chaturmas"
    return ""


def bengali_to_devanagari(text: str) -> str:
    """Sanskrit kept in Bengali letters, for readers of Devanagari.

    Bengali writes ba and va with one letter; in these mantras it is ba only before u, ri and ra
    (Budha, Brihaspati, Brahma).
    """
    out: list[str] = []
    for i, ch in enumerate(text):
        if ch == "ব":
            after = text[i + 1 : i + 3]
            out.append("ब" if after[:1] in ("ু", "ৃ") or after == "্র" else "व")
        elif ch in ("য়", "য"):
            out.append("य")
        elif ch == "়":
            continue
        elif "\u0980" <= ch <= "\u09ff":
            out.append(chr(ord(ch) - 0x80))
        else:
            out.append(ch)
    return "".join(out)
