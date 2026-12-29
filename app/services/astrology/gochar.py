"""Gochar (planetary transit) engine.

Everything here is computed from the NASA JPL ephemeris with the same settings
as the natal chart in `kundli_service` (sidereal, chosen ayanamsa, true node
for Rahu), so a transit and a birth chart always line up.

What it gives:

* **Transit chart at any moment** — each planet's sign, degree and
  retrograde state, its house from the natal Lagna and from the natal Moon
  (Janma Rashi), and the classical result of that transit.
* **Classical result** (Phaladeepika ch. 26, the usual Gochara rules): a
  planet gives good results only in certain houses from the Moon, and that
  good result is cancelled (Vedha) when another planet occupies the paired
  Vedha house. Sun–Saturn and Moon–Mercury never obstruct each other.
* **Ashtakavarga** (Brihat Parashara Hora Shastra, benefic points). The
  bindus of a planet's own Bhinnashtakavarga in the sign it transits grade
  the transit: 0–3 weak, 4 average, 5–8 strong. The chart totals 337.
* **Sign changes (ingress)** between two dates, to the minute.
* **Saturn periods** from the Moon: Sade Sati (12th, 1st, 2nd) with its three
  phases, and the two Dhaiyas (4th Kantaka, 8th Ashtama), with real dates.
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

try:
    from app.services.astrology.ephemeris import swe

    HAS_SWISSEPH = True
except Exception:  # pragma: no cover - exercised only without the library
    swe = None
    HAS_SWISSEPH = False

SIGNS_EN = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
SIGNS_BN = ["মেষ", "বৃষ", "মিথুন", "কর্কট", "সিংহ", "কন্যা", "তুলা", "বৃশ্চিক", "ধনু", "মকর", "কুম্ভ", "মীন"]
SIGNS_HI = ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"]

PLANET_NAMES = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "बृहस्पति"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
}
TRANSIT_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

# ------------------------------------------------------------------ Gochara
# favourable house from the Moon -> its Vedha house (Phaladeepika 26)
VEDHA: dict[str, dict[int, int]] = {
    "Sun": {3: 9, 6: 12, 10: 4, 11: 5},
    "Moon": {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5},
    "Mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    "Jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 6, 12: 3},
    "Saturn": {3: 12, 6: 9, 11: 5},
    "Rahu": {3: 12, 6: 9, 11: 5},
    "Ketu": {3: 12, 6: 9, 11: 5},
}
# pairs that never cause Vedha to each other (father and son)
NO_VEDHA = {frozenset(["Sun", "Saturn"]), frozenset(["Moon", "Mercury"])}

HOUSE_THEMES = {
    1: ("body, health and self", "দেহ, স্বাস্থ্য ও নিজের অবস্থা", "शरीर, स्वास्थ्य और स्वयं"),
    2: ("money, family and speech", "অর্থ, পরিবার ও বাক্য", "धन, परिवार और वाणी"),
    3: ("courage, effort and siblings", "সাহস, উদ্যোগ ও ভাইবোন", "साहस, प्रयास और भाई-बहन"),
    4: ("home, mother, comfort and vehicles", "গৃহ, মা, সুখ ও যানবাহন", "घर, माता, सुख और वाहन"),
    5: ("children, learning and judgement", "সন্তান, বিদ্যা ও বুদ্ধি", "संतान, विद्या और बुद्धि"),
    6: ("enemies, debts, illness and competition", "শত্রু, ঋণ, রোগ ও প্রতিযোগিতা", "शत्रु, ऋण, रोग और प्रतियोगिता"),
    7: ("partner, marriage and dealings", "জীবনসঙ্গী, বিবাহ ও লেনদেন", "जीवनसाथी, विवाह और लेन-देन"),
    8: ("obstacles, sudden events and longevity", "বাধা, আকস্মিক ঘটনা ও আয়ু", "बाधा, आकस्मिक घटनाएँ और आयु"),
    9: ("fortune, father, faith and long travel", "ভাগ্য, পিতা, ধর্ম ও দূরযাত্রা", "भाग्य, पिता, धर्म और लंबी यात्रा"),
    10: ("work, status and authority", "কর্ম, পদমর্যাদা ও কর্তৃত্ব", "कर्म, पद और अधिकार"),
    11: ("gains, income and wishes", "লাভ, আয় ও ইচ্ছাপূরণ", "लाभ, आय और इच्छापूर्ति"),
    12: ("expenses, losses, sleep and distant places", "ব্যয়, ক্ষতি, ঘুম ও দূরদেশ", "व्यय, हानि, नींद और दूर स्थान"),
}

# ------------------------------------------------------------ Ashtakavarga
# BPHS benefic points: for each planet's Bhinnashtakavarga, the houses
# (counted from each contributor, 1 = the contributor's own sign) that get a
# bindu. Totals: Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52,
# Saturn 39 = 337.
BAV_RULES: dict[str, dict[str, tuple[int, ...]]] = {
    "Sun": {
        "Sun": (1, 2, 4, 7, 8, 9, 10, 11), "Moon": (3, 6, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11), "Mercury": (3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (5, 6, 9, 11), "Venus": (6, 7, 12),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11), "Asc": (3, 4, 6, 10, 11, 12),
    },
    "Moon": {
        "Sun": (3, 6, 7, 8, 10, 11), "Moon": (1, 3, 6, 7, 10, 11),
        "Mars": (2, 3, 5, 6, 9, 10, 11), "Mercury": (1, 3, 4, 5, 7, 8, 10, 11),
        "Jupiter": (1, 4, 7, 8, 10, 11, 12), "Venus": (3, 4, 5, 7, 9, 10, 11),
        "Saturn": (3, 5, 6, 11), "Asc": (3, 6, 10, 11),
    },
    "Mars": {
        "Sun": (3, 5, 6, 10, 11), "Moon": (3, 6, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11), "Mercury": (3, 5, 6, 11),
        "Jupiter": (6, 10, 11, 12), "Venus": (6, 8, 11, 12),
        "Saturn": (1, 4, 7, 8, 9, 10, 11), "Asc": (1, 3, 6, 10, 11),
    },
    "Mercury": {
        "Sun": (5, 6, 9, 11, 12), "Moon": (2, 4, 6, 8, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11), "Mercury": (1, 3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (6, 8, 11, 12), "Venus": (1, 2, 3, 4, 5, 8, 9, 11),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11), "Asc": (1, 2, 4, 6, 8, 10, 11),
    },
    "Jupiter": {
        "Sun": (1, 2, 3, 4, 7, 8, 9, 10, 11), "Moon": (2, 5, 7, 9, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11), "Mercury": (1, 2, 4, 5, 6, 9, 10, 11),
        "Jupiter": (1, 2, 3, 4, 7, 8, 10, 11), "Venus": (2, 5, 6, 9, 10, 11),
        "Saturn": (3, 5, 6, 12), "Asc": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    "Venus": {
        "Sun": (8, 11, 12), "Moon": (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Mars": (3, 5, 6, 9, 11, 12), "Mercury": (3, 5, 6, 9, 11),
        "Jupiter": (5, 8, 9, 10, 11), "Venus": (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Saturn": (3, 4, 5, 8, 9, 10, 11), "Asc": (1, 2, 3, 4, 5, 8, 9, 11),
    },
    "Saturn": {
        "Sun": (1, 2, 4, 7, 8, 10, 11), "Moon": (3, 6, 11),
        "Mars": (3, 5, 6, 10, 11, 12), "Mercury": (6, 8, 9, 10, 11, 12),
        "Jupiter": (5, 6, 11, 12), "Venus": (6, 11, 12),
        "Saturn": (3, 5, 6, 11), "Asc": (1, 3, 4, 6, 10, 11),
    },
}
SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]


def ashtakavarga(natal_signs: dict[str, int]) -> dict[str, Any]:
    """Bhinnashtakavarga of the seven planets and the Sarvashtakavarga.

    `natal_signs` maps Sun..Saturn and "Asc" to sign numbers 1..12. Returns
    lists indexed by sign (0 = Aries).
    """
    bav: dict[str, list[int]] = {}
    for planet, contributors in BAV_RULES.items():
        row = [0] * 12
        for contributor, houses in contributors.items():
            base = natal_signs[contributor] - 1
            for h in houses:
                row[(base + h - 1) % 12] += 1
        bav[planet] = row
    sav = [sum(bav[p][s] for p in SEVEN) for s in range(12)]
    return {"bhinnashtakavarga": bav, "sarvashtakavarga": sav}


# ------------------------------------------------------------- ephemeris


def _require() -> None:
    if not HAS_SWISSEPH or swe is None:
        raise RuntimeError("NASA JPL ephemeris is not available on this server.")


def _set_ayanamsa(ayanamsa: str) -> None:
    code = (ayanamsa or "lahiri").lower()
    mode = {
        "lahiri": swe.SIDM_LAHIRI,
        "krishnamurti": swe.SIDM_KRISHNAMURTI,
        "raman": swe.SIDM_RAMAN,
        "bv_raman": swe.SIDM_RAMAN,
        "yukteshwar": getattr(swe, "SIDM_YUKTESHWAR", swe.SIDM_KRISHNAMURTI),
        "suryasiddhanta": getattr(swe, "SIDM_SURYASIDDHANTA", swe.SIDM_KRISHNAMURTI),
        "true_pushya": swe.SIDM_TRUE_PUSHYA,
    }.get(code, swe.SIDM_LAHIRI)
    swe.set_sid_mode(mode)


@contextlib.contextmanager
def _ayanamsa_guard(ayanamsa: str):
    """Set sidereal ayanamsa safely and restore previous thread-local mode on exit."""
    _require()
    prev_mode = (
        swe.current_sid_mode()[0]
        if hasattr(swe, "current_sid_mode")
        else swe.SIDM_LAHIRI
    )
    _set_ayanamsa(ayanamsa)
    try:
        yield
    finally:
        with contextlib.suppress(Exception):
            swe.set_sid_mode(prev_mode)


KAKSHYA_LORDS: tuple[str, ...] = (
    "Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon", "Asc"
)
_KAKSHYA_LABELS: dict[str, tuple[str, str, str]] = {
    **PLANET_NAMES,
    "Asc": ("Lagna", "লগ্ন", "लग्न"),
}

_SIGN_LORDS: dict[int, str] = {
    1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
    7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
}
_PLANET_META: dict[str, dict[str, Any]] = {
    "Sun": {"exalt": 1, "debil": 7, "moola": 5, "own": {5}, "combust_orb": 0.0, "friends": {"Moon", "Mars", "Jupiter"}, "enemies": {"Venus", "Saturn"}},
    "Moon": {"exalt": 2, "debil": 8, "moola": 2, "own": {4}, "combust_orb": 12.0, "friends": {"Sun", "Mercury"}, "enemies": set()},
    "Mars": {"exalt": 10, "debil": 4, "moola": 1, "own": {1, 8}, "combust_orb": 17.0, "friends": {"Sun", "Moon", "Jupiter"}, "enemies": {"Mercury"}},
    "Mercury": {"exalt": 6, "debil": 12, "moola": 6, "own": {3, 6}, "combust_orb": 14.0, "friends": {"Sun", "Venus"}, "enemies": {"Moon"}},
    "Jupiter": {"exalt": 4, "debil": 10, "moola": 9, "own": {9, 12}, "combust_orb": 11.0, "friends": {"Sun", "Moon", "Mars"}, "enemies": {"Mercury", "Venus"}},
    "Venus": {"exalt": 12, "debil": 6, "moola": 7, "own": {2, 7}, "combust_orb": 10.0, "friends": {"Mercury", "Saturn"}, "enemies": {"Sun", "Moon"}},
    "Saturn": {"exalt": 7, "debil": 1, "moola": 11, "own": {10, 11}, "combust_orb": 15.0, "friends": {"Mercury", "Venus"}, "enemies": {"Sun", "Moon", "Mars"}},
    "Rahu": {"exalt": 2, "debil": 8, "moola": 3, "own": {11}, "combust_orb": 0.0, "friends": {"Mercury", "Venus", "Saturn"}, "enemies": {"Sun", "Moon", "Mars"}},
    "Ketu": {"exalt": 8, "debil": 2, "moola": 9, "own": {8}, "combust_orb": 0.0, "friends": {"Mars", "Venus", "Saturn"}, "enemies": {"Sun", "Moon"}},
}


def _dignity_and_combustion(
    planet: str, sign_num: int, lon: float, sun_lon: float
) -> tuple[tuple[str, str, str], bool, float | None]:
    meta = _PLANET_META.get(planet, {})
    if sign_num == meta.get("exalt"):
        dig = ("Exalted", "তুঙ্গী (উচ্চ)", "उच्च")
    elif sign_num == meta.get("debil"):
        dig = ("Debilitated", "নীচস্থ", "नीच")
    elif sign_num == meta.get("moola"):
        dig = ("Moolatrikona", "মূলত্রিকোণ", "मूलत्रिकोण")
    elif sign_num in meta.get("own", set()):
        dig = ("Own Sign", "স্বক্ষেত্র", "स्वक्षेत्र")
    else:
        lord = _SIGN_LORDS.get(sign_num, "")
        if lord in meta.get("friends", set()):
            dig = ("Friendly Sign", "মিত্র ক্ষেত্র", "मित्र राशि")
        elif lord in meta.get("enemies", set()):
            dig = ("Enemy Sign", "শত্রু ক্ষেত্র", "शत्रु राशि")
        else:
            dig = ("Neutral Sign", "সম ক্ষেত্র", "सम राशि")

    orb = float(meta.get("combust_orb", 0.0) or 0.0)
    if orb <= 0.0 or planet == "Sun":
        return dig, False, None
    diff = abs(((lon - sun_lon + 180.0) % 360.0) - 180.0)
    return dig, diff <= orb, round(diff, 2)


def _kakshya_info(
    planet: str, sign_num: int, deg_in_sign: float, prastara: dict[str, Any] | None = None
) -> tuple[str, str, str, bool | None]:
    idx = max(0, min(7, int(deg_in_sign / 3.75)))
    lord = KAKSHYA_LORDS[idx]
    en, bn, hi = _KAKSHYA_LABELS[lord]
    has_bindu: bool | None = None
    if prastara and planet in prastara:
        rows = prastara[planet].get("rows") or []
        if idx < len(rows):
            bits = rows[idx].get("bits") or []
            if 0 <= sign_num - 1 < len(bits):
                has_bindu = bool(bits[sign_num - 1])
    return en, bn, hi, has_bindu


# What the metal of a transit's entry means, keyed by the English sentence it is stored under.
_MURTI_EFFECTS = {
    "Gold Murti amplifies auspicious results, wealth & honours.": (
        "স্বর্ণ পাদ শুভ ফল, ধন ও সম্মান বাড়ায়।",
        "स्वर्ण पाद शुभ फल, धन और सम्मान बढ़ाता है।",
    ),
    "Silver Murti supports smooth financial progress and harmony.": (
        "রৌপ্য পাদ আর্থিক উন্নতি ও সম্প্রীতি সহজ করে।",
        "रजत पाद आर्थिक उन्नति और सामंजस्य को सहज बनाता है।",
    ),
    "Copper Murti gives balanced gains with steady hard work.": (
        "তাম্র পাদ নিয়মিত পরিশ্রমে মাঝারি লাভ দেয়।",
        "ताम्र पाद नियमित परिश्रम से मध्यम लाभ देता है।",
    ),
    "Iron Murti advises patience, health discipline & careful decisions.": (
        "লৌহ পাদ ধৈর্য, স্বাস্থ্যের যত্ন ও ভেবে সিদ্ধান্ত নিতে বলে।",
        "लौह पाद धैर्य, स्वास्थ्य की देखभाल और सोच-समझकर निर्णय लेने की सलाह देता है।",
    ),
}


def _murti_nirnaya(natal_moon_sign: int, moon_sign_at_ingress: int) -> tuple[str, str, str, str]:
    hm = _house(natal_moon_sign, moon_sign_at_ingress)
    if hm in (1, 6, 11):
        return (
            "Gold (Swarna)",
            "স্বর্ণ পাদ (অতি শুভ)",
            "स्वर्ण पाद (अति शुभ)",
            "Gold Murti amplifies auspicious results, wealth & honours.",
        )
    if hm in (2, 5, 9):
        return (
            "Silver (Rajata)",
            "রৌপ্য পাদ (শুভ)",
            "रजत पाद (शुभ)",
            "Silver Murti supports smooth financial progress and harmony.",
        )
    if hm in (3, 7, 10):
        return (
            "Copper (Tamra)",
            "তাম্র পাদ (মিশ্র)",
            "ताम्र पाद (मिश्रित)",
            "Copper Murti gives balanced gains with steady hard work.",
        )
    return (
        "Iron (Loha)",
        "লৌহ পাদ (সতর্কতা)",
        "लौह पाद (सावधानी)",
        "Iron Murti advises patience, health discipline & careful decisions.",
    )


def _jd(dt: datetime) -> float:
    u = dt.astimezone(UTC)
    return swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60.0 + u.second / 3600.0)


_CODES = {
    "Sun": "SUN", "Moon": "MOON", "Mars": "MARS", "Mercury": "MERCURY",
    "Jupiter": "JUPITER", "Venus": "VENUS", "Saturn": "SATURN", "Rahu": "TRUE_NODE",
}


def _longitude(jd: float, planet: str) -> tuple[float, float]:
    """Sidereal longitude and daily speed. Ketu is opposite Rahu."""
    code = getattr(swe, _CODES["Rahu" if planet == "Ketu" else planet])
    res, _ = swe.calc_ut(jd, code, swe.FLG_SIDEREAL | swe.FLG_SPEED)
    lon, speed = res[0] % 360.0, res[3]
    if planet == "Ketu":
        lon = (lon + 180.0) % 360.0
    return lon, speed


def positions_at(dt: datetime, ayanamsa: str = "lahiri") -> dict[str, dict[str, Any]]:
    """Sign (1..12), degree in sign, longitude, daily speed and retrograde state of each planet."""
    with _ayanamsa_guard(ayanamsa):
        jd = _jd(dt)
        out: dict[str, dict[str, Any]] = {}
        for p in TRANSIT_ORDER:
            lon, speed = _longitude(jd, p)
            s_num = int(lon // 30) + 1
            deg = lon % 30.0
            nak_en, nak_bn, nak_hi, pada, lord = _nakshatra_from_lon(lon)
            l_en, l_bn, l_hi = PLANET_NAMES[lord]
            out[p] = {
                "longitude": round(lon, 4),
                "sign_num": s_num,
                "degree_in_sign": round(deg, 2),
                "dms_in_sign": _format_dms(deg),
                "speed_deg_per_day": round(speed, 4),
                # the nodes always move backwards; only flag the real planets
                "is_retrograde": speed < 0 and p not in ("Rahu", "Ketu"),
                "nakshatra": nak_en,
                "nakshatra_bn": nak_bn,
                "nakshatra_hi": nak_hi,
                "nakshatra_pada": pada,
                "nakshatra_lord": l_en,
                "nakshatra_lord_bn": l_bn,
                "nakshatra_lord_hi": l_hi,
            }
        sun_lon = out["Sun"]["longitude"]
        for p, d in out.items():
            (d_en, d_bn, d_hi), is_comb, sun_dist = _dignity_and_combustion(
                p, d["sign_num"], d["longitude"], sun_lon
            )
            d["dignity"] = d_en
            d["dignity_bn"] = d_bn
            d["dignity_hi"] = d_hi
            d["is_combust"] = is_comb
            d["sun_distance_deg"] = sun_dist
        return out


def _house(from_sign: int, sign: int) -> int:
    return (sign - from_sign) % 12 + 1


def _strength(bindus: int) -> str:
    return "weak" if bindus <= 3 else "average" if bindus == 4 else "strong"


def transit_chart(
    *,
    natal_asc_sign: int,
    natal_moon_sign: int,
    natal_signs: dict[str, int] | None = None,
    at: datetime | None = None,
    ayanamsa: str = "lahiri",
    prastara: dict[str, Any] | None = None,
    natal_moon_lon: float | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """The transit at `at` (default now) read against a birth chart."""
    at = at or datetime.now(UTC)
    pos = positions_at(at, ayanamsa)
    houses_from_moon = {p: _house(natal_moon_sign, d["sign_num"]) for p, d in pos.items()}
    av = ashtakavarga(natal_signs) if natal_signs and all(k in natal_signs for k in SEVEN + ["Asc"]) else None

    li = 1 if lang == "bn" else 2 if lang == "hi" else 0
    planets: list[dict[str, Any]] = []
    for p in TRANSIT_ORDER:
        d = pos[p]
        hm = houses_from_moon[p]
        good_houses = VEDHA[p]
        vedha_by: list[str] = []
        if hm in good_houses:
            vh = good_houses[hm]
            vedha_by = [
                q for q, h in houses_from_moon.items()
                if q != p and h == vh and frozenset([p, q]) not in NO_VEDHA
            ]
        vedha_by_local = [PLANET_NAMES[q][li] for q in vedha_by]
        result = (
            "favourable" if hm in good_houses and not vedha_by
            else "obstructed" if hm in good_houses
            else "unfavourable"
        )
        k_en, k_bn, k_hi, k_bindu = _kakshya_info(
            p, d["sign_num"], float(d["degree_in_sign"]), prastara
        )
        entry: dict[str, Any] = {
            "name": p,
            "name_bn": PLANET_NAMES[p][1],
            "name_hi": PLANET_NAMES[p][2],
            **d,
            "sign": SIGNS_EN[d["sign_num"] - 1],
            "sign_bn": SIGNS_BN[d["sign_num"] - 1],
            "sign_hi": SIGNS_HI[d["sign_num"] - 1],
            "house_from_lagna": _house(natal_asc_sign, d["sign_num"]),
            "house_from_moon": hm,
            "result": result,
            "vedha_by": vedha_by,
            "vedha_by_local": vedha_by_local,
            "kakshya_lord": k_en,
            "kakshya_lord_bn": k_bn,
            "kakshya_lord_hi": k_hi,
            "kakshya_has_bindu": k_bindu,
            "bav_bindus": None,
            "strength": None,
        }
        if av and p in av["bhinnashtakavarga"]:
            b = av["bhinnashtakavarga"][p][d["sign_num"] - 1]
            entry["bav_bindus"] = b
            entry["strength"] = _strength(b)
        entry.update(_describe(entry))
        planets.append(entry)

    house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for e in planets:
        house_map[e["house_from_lagna"]].append(f"{e['name']}(R)" if e["is_retrograde"] else e["name"])

    return {
        "at": at.astimezone(UTC).isoformat(),
        "ayanamsa": ayanamsa,
        "natal_asc_sign": natal_asc_sign,
        "natal_moon_sign": natal_moon_sign,
        "planets": planets,
        "house_map": house_map,
        "sarvashtakavarga": av["sarvashtakavarga"] if av else None,
        "saturn_status": saturn_status(
            natal_moon_sign,
            pos["Saturn"]["sign_num"],
            natal_moon_lon=natal_moon_lon,
            saturn_lon=pos["Saturn"]["longitude"],
            lang=lang,
        ),
    }


_ORDINALS = {
    "en": ("", "1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th", "11th", "12th"),
    "bn": ("", "১ম", "২য়", "৩য়", "৪র্থ", "৫ম", "৬ষ্ঠ", "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ"),
    "hi": ("", "पहला", "दूसरा", "तीसरा", "चौथा", "पाँचवाँ", "छठा", "सातवाँ", "आठवाँ", "नौवाँ", "दसवाँ", "ग्यारहवाँ", "बारहवाँ"),
}  # fmt: skip
# Hindi bends the ordinal before "में": "दूसरे भाव में", "पाँचवें भाव में".
_ORDINALS_HI_IN = (
    "", "पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे",
    "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें",
)  # fmt: skip
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_BINDU_WORDS = {
    "strong": ("strong", "শক্তিশালী", "बलवान"),
    "average": ("average", "মাঝারি", "मध्यम"),
    "weak": ("weak", "দুর্বল", "कमज़ोर"),
}


def house_ordinal(house: int, lang: str) -> str:
    """"4th", "৪র্থ" or "चौथा", as the reader's language says it."""
    names = _ORDINALS.get(lang, _ORDINALS["en"])
    return names[house] if 1 <= house <= 12 else str(house)


def house_name(house: int, lang: str) -> str:
    """"4th house", "৪র্থ ভাব" or "चौथा भाव"."""
    return f"{house_ordinal(house, lang)} {'ভাব' if lang == 'bn' else 'भाव' if lang == 'hi' else 'house'}"


def _of_bn(name: str) -> str:
    """The Bengali possessive: শনির, রাহুর, শুক্রের."""
    return name + ("র" if name[-1] in "ািীুূৃেৈোৌ" else "ের")


def _describe(e: dict[str, Any]) -> dict[str, str]:
    p_en, p_bn, p_hi = PLANET_NAMES[e["name"]]
    h = e["house_from_moon"]
    t_en, t_bn, t_hi = HOUSE_THEMES[h]
    h_en, h_bn, h_hi = _ORDINALS["en"][h], _ORDINALS["bn"][h], _ORDINALS_HI_IN[h]
    if e["result"] == "favourable":
        en = f"{p_en} in the {h_en} house from your Moon sign: supportive in matters of {t_en}."
        bn = f"জন্মরাশি থেকে {h_bn} ভাবে {p_bn}: {t_bn} বিষয়ে শুভ।"
        hi = f"जन्म राशि से {h_hi} भाव में {p_hi}: {t_hi} के विषय में शुभ।"
    elif e["result"] == "obstructed":
        by_en = " and ".join(e["vedha_by"])
        by_bn = " ও ".join(_of_bn(PLANET_NAMES[q][1]) for q in e["vedha_by"])
        by_hi = " और ".join(PLANET_NAMES[q][2] for q in e["vedha_by"])
        blocks = "block" if len(e["vedha_by"]) > 1 else "blocks"
        en = (
            f"{p_en} in the {h_en} house from your Moon sign would support matters of {t_en}, "
            f"but {by_en} {blocks} it (Vedha)."
        )
        bn = f"জন্মরাশি থেকে {h_bn} ভাবে {p_bn} {t_bn} বিষয়ে শুভ হত, কিন্তু {by_bn} বেধে ফল আটকে আছে।"
        hi = f"जन्म राशि से {h_hi} भाव में {p_hi} {t_hi} के विषय में शुभ होता, पर {by_hi} के वेध से फल रुका है।"
    else:
        en = f"{p_en} in the {h_en} house from your Moon sign: take care in matters of {t_en}."
        bn = f"জন্মরাশি থেকে {h_bn} ভাবে {p_bn}: {t_bn} বিষয়ে সাবধান থাকুন।"
        hi = f"जन्म राशि से {h_hi} भाव में {p_hi}: {t_hi} के विषय में सावधानी रखें।"
    if e.get("bav_bindus") is not None:
        b = e["bav_bindus"]
        w_en, w_bn, w_hi = _BINDU_WORDS.get(e.get("strength") or "", ("", "", ""))
        en += f" Ashtakavarga: {b}/8 points" + (f" ({w_en})." if w_en else ".")
        bn += f" অষ্টকবর্গ: {b}/8 বিন্দু".translate(_BN_DIGITS) + (f" ({w_bn})।" if w_bn else "।")
        hi += f" अष्टकवर्ग: {b}/8 बिंदु" + (f" ({w_hi})।" if w_hi else "।")
    if e.get("is_combust"):
        en += " Combust (weakened near the Sun)."
        bn += " অস্তমিত (সূর্যের সান্নিধ্যে বলহীন)।"
        hi += " अस्त (सूर्य के समीप होने से बलहीन)।"
    return {"effect_en": en, "effect_bn": bn, "effect_hi": hi}


# ---------------------------------------------------------- Saturn status

SATURN_STATUS = {
    12: ("sade_sati_rising", "Sade Sati — first phase (12th from Moon)",
         "সাড়ে সাতি — প্রথম পর্যায় (চন্দ্র থেকে ১২শ)", "साढ़े साती — प्रथम चरण (चंद्र से 12वाँ)"),
    1: ("sade_sati_peak", "Sade Sati — peak phase (over the Moon)",
        "সাড়ে সাতি — মধ্য পর্যায় (জন্মরাশিতে)", "साढ़े साती — मध्य चरण (जन्म राशि पर)"),
    2: ("sade_sati_setting", "Sade Sati — last phase (2nd from Moon)",
        "সাড়ে সাতি — শেষ পর্যায় (চন্দ্র থেকে ২য়)", "साढ़े साती — अंतिम चरण (चंद्र से दूसरा)"),
    4: ("kantaka_dhaiya", "Kantaka Shani Dhaiya (4th from Moon)",
        "কণ্টক শনি ঢাইয়া (চন্দ্র থেকে ৪র্থ)", "कंटक शनि ढैया (चंद्र से चौथा)"),
    8: ("ashtama_dhaiya", "Ashtama Shani Dhaiya (8th from Moon)",
        "অষ্টম শনি ঢাইয়া (চন্দ্র থেকে ৮ম)", "अष्टम शनि ढैया (चंद्र से आठवाँ)"),
}


def saturn_status(
    natal_moon_sign: int,
    saturn_sign: int,
    *,
    natal_moon_lon: float | None = None,
    saturn_lon: float | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    h = _house(natal_moon_sign, saturn_sign)
    code, en, bn, hi = SATURN_STATUS.get(
        h, ("free", "No Sade Sati or Dhaiya now", "এখন সাড়ে সাতি বা ঢাইয়া নেই", "अभी साढ़े साती या ढैया नहीं")
    )
    out: dict[str, Any] = {"code": code, "house_from_moon": h, "label_en": en, "label_bn": bn, "label_hi": hi}
    if natal_moon_lon is not None and saturn_lon is not None:
        m_lon = round(natal_moon_lon % 360.0, 2)
        s_lon = round(saturn_lon % 360.0, 2)
        orb_start = round((m_lon - 45.0) % 360.0, 2)
        orb_end = round((m_lon + 45.0) % 360.0, 2)
        signed_diff = ((s_lon - m_lon + 180.0) % 360.0) - 180.0
        in_orb = abs(signed_diff) <= 45.0
        orb_txt = (
            _tri_pick(
                lang,
                f"Active within exact ±45° Moon orb ({abs(signed_diff):.1f}° from natal Moon).",
                f"চন্দ্র ডিগ্রির সঠিক ±৪৫° অর্বের মধ্যে সক্রিয় (জন্ম-চন্দ্র থেকে {abs(signed_diff):.1f}° ব্যবধান)।".translate(_BN_DIGITS),
                f"जन्म चंद्र के सटीक ±45° ऑर्ब के भीतर सक्रिय (जन्म चंद्र से {abs(signed_diff):.1f}° दूरी)।",
            )
            if in_orb
            else _tri_pick(
                lang,
                f"Outside ±45° degree-exact Sade Sati orb ({abs(signed_diff):.1f}° from natal Moon).",
                f"জন্ম-চন্দ্রের ±৪৫° ডিগ্রি-নির্ভর সাড়ে সাতি অর্বের বাইরে ({abs(signed_diff):.1f}° ব্যবধান)।".translate(_BN_DIGITS),
                f"जन्म चंद्र के ±45° डिग्री साढ़े साती ऑर्ब से बाहर ({abs(signed_diff):.1f}° दूरी)।",
            )
        )
        out.update({
            "natal_moon_longitude": m_lon,
            "saturn_longitude": s_lon,
            "orb_start_deg": orb_start,
            "orb_end_deg": orb_end,
            "in_45deg_orb": in_orb,
            "saturn_distance_from_moon_deg": round(signed_diff, 2),
            "degree_note": orb_txt,
        })
    return out


# ------------------------------------------------------------- ingresses


def _sign_on(jd: float, planet: str) -> int:
    return int(_longitude(jd, planet)[0] // 30) + 1


def _refine(jd_a: float, jd_b: float, planet: str, sign_a: int) -> float:
    """Bisect to within one second the moment the sign changes.

    A one-minute tolerance let the printed minute drift by one depending on
    where the scan started (i.e. on the time the report was generated).
    """
    while jd_b - jd_a > 1.0 / 86400.0:
        mid = (jd_a + jd_b) / 2.0
        if _sign_on(mid, planet) == sign_a:
            jd_a = mid
        else:
            jd_b = mid
    return jd_b


def _jd_to_dt(jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd)
    return datetime(y, m, d, tzinfo=UTC) + timedelta(hours=h)


def sign_changes(
    planet: str, start: datetime, end: datetime, ayanamsa: str = "lahiri", step_days: float = 1.0
) -> list[dict[str, Any]]:
    """Every sign change of `planet` between `start` and `end` (UTC instants)."""
    with _ayanamsa_guard(ayanamsa):
        jd, jd_end = _jd(start), _jd(end)
        prev = _sign_on(jd, planet)
        out: list[dict[str, Any]] = []
        while jd < jd_end:
            nxt = min(jd + step_days, jd_end)
            s = _sign_on(nxt, planet)
            if s != prev:
                t = _refine(jd, nxt, planet, prev)
                speed = _longitude(t, planet)[1]
                moon_sign = _sign_on(t, "Moon")
                out.append({
                    "planet": planet,
                    "at": _jd_to_dt(t),
                    "from_sign": prev,
                    "to_sign": s,
                    "is_retrograde": speed < 0 and planet not in ("Rahu", "Ketu"),
                    "moon_sign_at_ingress": moon_sign,
                })
                prev = s
            jd = nxt
        return out


INGRESS_PLANETS = ["Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def ingresses(
    start: datetime, end: datetime, *, natal_asc_sign: int, natal_moon_sign: int,
    ayanamsa: str = "lahiri", planets: list[str] | None = None, lang: str = "en",
) -> list[dict[str, Any]]:
    """All sign changes in the window, in time order, with their houses & Murti Nirnaya."""
    rows: list[dict[str, Any]] = []
    for p in planets or INGRESS_PLANETS:
        for c in sign_changes(p, start, end, ayanamsa):
            s = c["to_sign"]
            hm = _house(natal_moon_sign, s)
            m_en, m_bn, m_hi, m_eff = _murti_nirnaya(
                natal_moon_sign, int(c.get("moon_sign_at_ingress") or natal_moon_sign)
            )
            rows.append({
                **c,
                "at": c["at"].isoformat(),
                "planet_bn": PLANET_NAMES[p][1],
                "planet_hi": PLANET_NAMES[p][2],
                "to_sign_name": SIGNS_EN[s - 1],
                "to_sign_bn": SIGNS_BN[s - 1],
                "to_sign_hi": SIGNS_HI[s - 1],
                "house_from_lagna": _house(natal_asc_sign, s),
                "house_from_moon": hm,
                "favourable": hm in VEDHA[p],
                "murti": m_en,
                "murti_bn": m_bn,
                "murti_hi": m_hi,
                "murti_effect": _tri_pick(lang, m_eff, *_MURTI_EFFECTS.get(m_eff, (m_eff, m_eff))),
            })
    rows.sort(key=lambda r: r["at"])
    return rows


STATION_PLANETS = ["Mercury", "Venus", "Mars", "Jupiter", "Saturn"]


def retrograde_stations(
    start: datetime,
    end: datetime,
    *,
    natal_asc_sign: int | None = None,
    natal_moon_sign: int | None = None,
    ayanamsa: str = "lahiri",
    display_tz: str = "Asia/Kolkata",
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Retrograde (Vakri) and Direct (Margi) station dates between start and end."""
    with _ayanamsa_guard(ayanamsa):
        jd0, jd_end = _jd(start), _jd(end)
        out: list[dict[str, Any]] = []
        for p in STATION_PLANETS:
            jd = jd0
            prev_sp = _longitude(jd, p)[1]
            while jd < jd_end:
                nxt = min(jd + 3.0, jd_end)
                sp = _longitude(nxt, p)[1]
                if (prev_sp >= 0 and sp < 0) or (prev_sp < 0 and sp >= 0):
                    a, b, sa = jd, nxt, prev_sp
                    while b - a > 60.0 / 86400.0:
                        mid = (a + b) / 2.0
                        ms = _longitude(mid, p)[1]
                        if (ms >= 0) == (sa >= 0):
                            a = mid
                        else:
                            b = mid
                    lon_s, _ = _longitude(b, p)
                    s_num = int(lon_s // 30) + 1
                    deg = round(lon_s % 30.0, 2)
                    motion = "retrograde" if sp < 0 else "direct"
                    m_lbl = (
                        _tri_pick(lang, "Turns retrograde", "বক্রী গতি শুরু", "वक्री गति शुरू")
                        if motion == "retrograde"
                        else _tri_pick(lang, "Turns direct", "মার্গী গতি শুরু", "मार्गी गति शुरू")
                    )
                    iso = _jd_to_dt(b).isoformat()
                    out.append({
                        "planet": p,
                        "planet_bn": PLANET_NAMES[p][1],
                        "planet_hi": PLANET_NAMES[p][2],
                        "motion": motion,
                        "motion_label": m_lbl,
                        "at": iso,
                        "local_date": local_date(iso, display_tz)[:10],
                        "sign_num": s_num,
                        "sign_name": SIGNS_EN[s_num - 1],
                        "sign_bn": SIGNS_BN[s_num - 1],
                        "sign_hi": SIGNS_HI[s_num - 1],
                        "degree_in_sign": deg,
                        "house_from_lagna": _house(natal_asc_sign, s_num) if natal_asc_sign else None,
                        "house_from_moon": _house(natal_moon_sign, s_num) if natal_moon_sign else None,
                    })
                prev_sp = sp
                jd = nxt
        out.sort(key=lambda r: r["at"])
        return out


# --------------------------------------------------------- Saturn periods


_PHASE_LABELS: dict[int, tuple[str, str, str]] = {
    12: ("Rising (12th)", "উদয় পর্ব (১২শ)", "उदय चरण (12वाँ)"),
    1: ("Peak (1st)", "মধ্য পর্ব (১ম)", "शिखर चरण (प्रथम)"),
    2: ("Setting (2nd)", "অস্ত পর্ব (২য়)", "अस्त चरण (दूसरा)"),
    4: ("Kantaka Dhaiya (4th)", "কণ্টক ঢাইয়া (৪র্থ)", "कंटक ढैया (चौथा)"),
    8: ("Ashtama Dhaiya (8th)", "অষ্টম ঢাইয়া (৮ম)", "अष्टम ढैया (आठवाँ)"),
}


def saturn_periods(
    natal_moon_sign: int,
    start: datetime,
    end: datetime,
    ayanamsa: str = "lahiri",
    display_tz: str = "Asia/Kolkata",
    lang: str = "en",
) -> dict[str, list[dict[str, Any]]]:
    """Sade Sati and Dhaiya spans between `start` and `end`, with real dates."""
    with _ayanamsa_guard(ayanamsa):
        jd_start = _jd(start)
        first = _sign_on(jd_start, "Saturn")
        changes = sign_changes("Saturn", start, end, ayanamsa, step_days=10.0)
        # (sign, from, to) segments covering the whole window
        segs: list[tuple[int, datetime, datetime]] = []
        cur_sign, cur_from = first, start
        for c in changes:
            segs.append((cur_sign, cur_from, c["at"]))
            cur_sign, cur_from = c["to_sign"], c["at"]
        segs.append((cur_sign, cur_from, end))

        def spans(houses: set[int]) -> list[dict[str, Any]]:
            out: list[dict[str, Any]] = []
            for sign, a, b in segs:
                h = _house(natal_moon_sign, sign)
                if h not in houses:
                    continue
                if out and (a - out[-1]["_end"]).days < 400:
                    out[-1]["_end"] = b
                    out[-1]["_parts"].append((h, a, b))
                else:
                    out.append({"_start": a, "_end": b, "_parts": [(h, a, b)]})
            res = []
            for s in out:
                phases = []
                for h, a, b in s["_parts"]:
                    s_idx = ((natal_moon_sign - 1) + h - 1) % 12
                    a_iso, b_iso = a.isoformat(), b.isoformat()
                    phases.append({
                        "house_from_moon": h,
                        "sign": SIGNS_EN[s_idx],
                        "sign_local": _sign_loc(s_idx + 1, lang),
                        "phase_label": _tri_pick(lang, *_PHASE_LABELS[h]),
                        "start": a_iso,
                        "end": b_iso,
                        "start_local": local_date(a_iso, display_tz)[:10],
                        "end_local": local_date(b_iso, display_tz)[:10],
                    })
                res.append({
                    "start": s["_start"].isoformat(),
                    "end": s["_end"].isoformat(),
                    "starts_before_window": s["_start"] <= start,
                    "ends_after_window": s["_end"] >= end,
                    "phases": phases,
                })
            return res

        return {
            "sade_sati": spans({12, 1, 2}),
            "kantaka_dhaiya": spans({4}),
            "ashtama_dhaiya": spans({8}),
        }


def local_date(iso: str, tz: str = "Asia/Kolkata") -> str:
    """YYYY-MM-DD HH:MM of a UTC ISO instant in the given zone."""
    try:
        zone = ZoneInfo(tz)
    except Exception:
        zone = ZoneInfo("Asia/Kolkata")
    return datetime.fromisoformat(iso).astimezone(zone).strftime("%Y-%m-%d %H:%M")


def describe_saturn_span(
    span: dict[str, Any], lang: str = "en", tz: str = "Asia/Kolkata",
) -> tuple[str, str, str]:
    """(phase line, start date, end date) of a saturn_periods span, for reports.

    The phase line lists the signs Saturn moves through in order, with the house
    from the natal Moon, e.g. "Aquarius (12) → Pisces (1) → Aries (2)"; retrograde
    re-entries into a sign already listed are folded into one step.
    """
    names = SIGNS_BN if lang == "bn" else (SIGNS_HI if lang == "hi" else SIGNS_EN)
    steps: list[str] = []
    seen: set[str] = set()
    for ph in span.get("phases") or []:
        sign = str(ph.get("sign", ""))
        if sign in seen:
            continue
        seen.add(sign)
        label = names[SIGNS_EN.index(sign)] if sign in SIGNS_EN else sign
        steps.append(f"{label} ({ph.get('house_from_moon', '-')})")

    def _day(local_key: str, iso_key: str) -> str:
        if span.get(local_key):
            return str(span[local_key])[:10]
        iso = span.get(iso_key)
        return local_date(str(iso), tz)[:10] if iso else "-"

    return " → ".join(steps) or "-", _day("start_local", "start"), _day("end_local", "end")


def dasha_at(dashas_grid: list[dict[str, Any]] | None, when: datetime) -> tuple[str, str] | None:
    """(Mahadasha lord, Antardasha lord) running on `when`, from the kundli dasha grid.

    Antardasha rows carry only an end date (DD-MM-YYYY, or "-" before birth), so
    the running one is the first whose end date is on or after `when`.
    """
    day = when.date()
    for card in dashas_grid or []:
        for ad in card.get("antardashas") or []:
            end = str(ad.get("end_date") or "")
            if not end or end == "-":
                continue
            try:
                if datetime.strptime(end, "%d-%m-%Y").date() >= day:
                    return str(card.get("lord", "")), str(ad.get("lord", ""))
            except ValueError:
                continue
    return None


_BNN_CAT_LABELS: dict[str, tuple[str, str, str]] = {
    "marriage": ("Marriage & Relationship", "বিবাহ ও সম্পর্ক", "विवाह एवं संबंध"),
    "career": ("Job & Promotion", "চাকরি ও পদোন্নতি", "नौकरी और पदोन्नति"),
    "property": ("Property & Vehicle", "বাড়ি, জমি ও বাহন", "संपत्ति, घर व वाहन"),
    "childbirth": ("Childbirth & Education", "সন্তান ও বিদ্যা", "संतान एवं शिक्षा"),
    "wealth": ("Income & Wealth", "আয় ও ধনলাভ", "आय एवं धन लाभ"),
    "health": ("Health & Surgery Care", "স্বাস্থ্য ও অস্ত্রোপচার সতর্কতা", "स्वास्थ्य एवं सर्जरी सावधानी"),
    "foreign": ("Foreign Travel & Visa", "বিদেশ যাত্রা ও ভিসা", "विदेश यात्रा एवं वीज़ा"),
    "legal": ("Legal Relief & Protection", "আইনি সুরক্ষা ও নিষ্পত্তি", "कानूनी राहत एवं सुरक्षा"),
}

_DOUBLE_TRANSIT_HOUSES: dict[int, tuple[str, tuple[str, str, str], tuple[str, str, str]]] = {
    7: (
        "marriage",
        ("7th House (Marriage)", "৭ম ভাব (বিবাহ ও সঙ্গী)", "सातवाँ भाव (विवाह व साझेदारी)"),
        (
            "Jupiter & Saturn simultaneously activate your 7th house (Double Transit): a decisive Parashari window for marriage, engagement, or partnership stability.",
            "বৃহস্পতি ও শনি একযোগে আপনার ৭ম ভাব সক্রিয় করছে (ডাবল-ট্রানজিট): বিবাহ, আশীর্বাদ বা দাম্পত্য স্থিতিশীলতার শক্তিশালী পরাশরী যোগ।",
            "गुरु और शनि एक साथ आपके 7वें भाव को सक्रिय कर रहे हैं (डबल-ट्रांजिट): विवाह, सगाई या दांपत्य स्थिरता का प्रबल पाराशरी योग।",
        ),
    ),
    10: (
        "career",
        ("10th House (Career)", "১০ম ভাব (কর্ম ও পদোন্নতি)", "दसवाँ भाव (करियर व पदोन्नति)"),
        (
            "Jupiter & Saturn Double Transit on your 10th house: high-conviction phase for job promotion, authority, or a lasting career elevation.",
            "১০ম কর্মভাবে বৃহস্পতি-শনির ডাবল-ট্রানজিট: পদোন্নতি, উচ্চ দায়িত্ব বা কর্মজীবনে স্থায়ী উন্নতির বিশেষ সময়।",
            "10वें कर्म भाव पर गुरु-शनि का डबल-ट्रांजिट: पदोन्नति, उच्च पद या करियर में स्थायी उन्नति का प्रबल समय।",
        ),
    ),
    4: (
        "property",
        ("4th House (Home & Vehicle)", "৪র্থ ভাব (গৃহ, জমি ও বাহন)", "चौथा भाव (गृह, भूमि व वाहन)"),
        (
            "Jupiter & Saturn Double Transit on your 4th house: auspicious alignment for home purchase, land registration, renovation, or a new vehicle.",
            "৪র্থ সুখভাবে বৃহস্পতি-শনির ডাবল-ট্রানজিট: বাড়ি বা জমি কেনা, গৃহনির্মাণ বা নতুন বাহন লাভের শুভ যোগ।",
            "चौथे सुख भाव पर गुरु-शनि का डबल-ट्रांजिट: घर, भूमि, निर्माण या नए वाहन की प्राप्ति का शुभ योग।",
        ),
    ),
    5: (
        "childbirth",
        ("5th House (Childbirth & Learning)", "৫ম ভাব (সন্তান ও বিদ্যা)", "पाँचवाँ भाव (संतान व विद्या)"),
        (
            "Jupiter & Saturn Double Transit on your 5th house: strong support for childbirth blessings, higher study, or creative fruition.",
            "৫ম ভাবে বৃহস্পতি-শনির ডাবল-ট্রানজিট: সন্তানযোগ, উচ্চশিক্ষা বা মেধাগত সাফল্যের অনুকূল কাল।",
            "5वें भाव पर गुरु-शनि का डबल-ट्रांजिट: संतान सुख, उच्च शिक्षा या रचनात्मक सिद्धि का उत्तम समय।",
        ),
    ),
    11: (
        "wealth",
        ("11th House (Income & Gains)", "১১শ ভাব (আয় ও ধনলাভ)", "ग्यारहवाँ भाव (आय व लाभ)"),
        (
            "Jupiter & Saturn Double Transit on your 11th house: steady expansion of income streams, bonuses, and fulfillment of long-term financial goals.",
            "১১শ লাভভাবে বৃহস্পতি-শনির ডাবল-ট্রানজিট: আয় বৃদ্ধি, বকেয়া লাভ ও দীর্ঘমেয়াদি আর্থিক লক্ষ্য পূরণের যোগ।",
            "11वें लाभ भाव पर गुरु-शनि का डबल-ट्रांजिट: आय वृद्धि, लाभ और दीर्घकालिक आर्थिक लक्ष्य पूर्ति का योग।",
        ),
    ),
}


def _tri_pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def _sign_loc(sign_num: int, lang: str) -> str:
    idx = (sign_num - 1) % 12
    return SIGNS_BN[idx] if lang == "bn" else SIGNS_HI[idx] if lang == "hi" else SIGNS_EN[idx]


def _planet_loc(planet: str, lang: str) -> str:
    li = 1 if lang == "bn" else 2 if lang == "hi" else 0
    return PLANET_NAMES.get(planet, (planet, planet, planet))[li]


def _double_transit_houses(jup_sign: int, sat_sign: int, asc_sign: int) -> list[int]:
    """Houses among {7, 10, 4, 5, 11} simultaneously touched by Jupiter (1,5,7,9) & Saturn (1,3,7,10)."""
    active: list[int] = []
    if not (1 <= jup_sign <= 12 and 1 <= sat_sign <= 12 and 1 <= asc_sign <= 12):
        return active
    for h in (7, 10, 4, 5, 11):
        h_sign = (asc_sign - 1 + (h - 1)) % 12 + 1
        j_dist = (h_sign - jup_sign) % 12 + 1
        s_dist = (h_sign - sat_sign) % 12 + 1
        if j_dist in (1, 5, 7, 9) and s_dist in (1, 3, 7, 10):
            active.append(h)
    return active


def _distinct_triggers(triggers: Iterable[str]) -> list[str]:
    """Each link once: "Jupiter → Natal Saturn" goes when "... (conjunction, Vakri Karma)" is there."""
    unique = list(dict.fromkeys(triggers))
    return [t for t in unique if not any(o != t and o.startswith(f"{t} (") for o in unique)]


def _star_windows(
    planet: str, targets: dict[int, str], start: datetime, end: datetime, ayanamsa: str
) -> list[tuple[str, datetime, datetime]]:
    """(rule, from, to) for each stay of `planet` in one of the watched nakshatras, to the day."""
    if not targets:
        return []

    def star(jd: float) -> int:
        return int(_longitude(jd, planet)[0] / (360.0 / 27.0)) % 27

    out: list[tuple[str, datetime, datetime]] = []
    with _ayanamsa_guard(ayanamsa):
        jd, jd_end = _jd(start), _jd(end)
        here, since = star(jd), jd
        while jd < jd_end:
            nxt = min(jd + 10.0, jd_end)
            now = star(nxt)
            if now != here:
                a, b = jd, nxt
                while b - a > 0.5:
                    mid = (a + b) / 2
                    a, b = (mid, b) if star(mid) == here else (a, mid)
                if here in targets:
                    out.append((targets[here], _jd_to_dt(since), _jd_to_dt(b)))
                here, since = now, b
            jd = nxt
        if here in targets:
            out.append((targets[here], _jd_to_dt(since), _jd_to_dt(jd_end)))
    return out


def bnn_5year_event_timeline(
    start: datetime,
    *,
    natal_asc_sign: int,
    d1_planets: list[Any],
    dashas_grid: list[dict[str, Any]] | None = None,
    gender: str = "male",
    language: str = "en",
    years: int = 5,
    ayanamsa: str = "lahiri",
    display_tz: str = "Asia/Kolkata",
) -> dict[str, list[dict[str, Any]]]:
    """5-year BNN + Parashari Double-Transit (Jupiter & Saturn) life-event windows & yearly roadmap."""
    from app.services.astrology.siddh_sutras import (
        SATURN_NATAL_PLANET_EFFECTS,
    )
    from app.services.astrology.bnn_transit import (
        CARE_EVENTS,
        CATEGORY_HOUSES,
        EVENT_CATEGORY,
        STRONG,
        BirthChart,
        natal_label,
        rate_window,
        relation_tag,
        star_event,
        star_targets,
        strength_of,
        touches,
        transit_events,
    )

    _require()
    lang = language if language in ("en", "bn", "hi") else "en"
    horizon_days = max(365, min(365 * max(1, years) + 2, 365 * 6))
    end = start + timedelta(days=horizon_days)

    try:
        tz = ZoneInfo(display_tz)
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
        display_tz = "Asia/Kolkata"

    birth = BirthChart(d1_planets, gender, natal_asc_sign)
    seven = {**birth.signs, "Asc": natal_asc_sign}
    sav = (
        ashtakavarga(seven)["sarvashtakavarga"]
        if all(seven.get(k) for k in [*SEVEN, "Asc"])
        else None
    )

    # Collect piecewise-constant slow-planet boundaries across the 5-year window
    change_dts: list[datetime] = [start]
    with _ayanamsa_guard(ayanamsa):
        for p in ("Jupiter", "Saturn", "Rahu"):
            for ch in sign_changes(p, start, end, ayanamsa=ayanamsa, step_days=10.0):
                dt_ch = ch["at"]
                if start < dt_ch < end:
                    change_dts.append(dt_ch)
        change_dts.append(end)
        change_dts = sorted({dt for dt in change_dts})

        intervals: list[dict[str, Any]] = []
        for idx in range(len(change_dts) - 1):
            t_a, t_b = change_dts[idx], change_dts[idx + 1]
            if (t_b - t_a).total_seconds() < 86400:
                continue
            mid = t_a + (t_b - t_a) / 2
            jd_mid = _jd(mid)
            j_lon, j_spd = _longitude(jd_mid, "Jupiter")
            s_lon, s_spd = _longitude(jd_mid, "Saturn")
            r_lon, _ = _longitude(jd_mid, "Rahu")
            k_lon = (r_lon + 180.0) % 360.0
            signs = {
                "Jupiter": int(j_lon // 30) + 1,
                "Saturn": int(s_lon // 30) + 1,
                "Rahu": int(r_lon // 30) + 1,
                "Ketu": int(k_lon // 30) + 1,
            }
            pos_meta = {
                "Jupiter": {"sign_num": signs["Jupiter"], "degree_in_sign": round(j_lon % 30.0, 2), "is_retrograde": j_spd < 0},
                "Saturn": {"sign_num": signs["Saturn"], "degree_in_sign": round(s_lon % 30.0, 2), "is_retrograde": s_spd < 0},
                "Rahu": {"sign_num": signs["Rahu"], "degree_in_sign": round(r_lon % 30.0, 2), "is_retrograde": False},
                "Ketu": {"sign_num": signs["Ketu"], "degree_in_sign": round(k_lon % 30.0, 2), "is_retrograde": False},
            }
            intervals.append({"start": t_a, "end": t_b, "mid": mid, "signs": signs, "pos_meta": pos_meta})

    # What this chart meets in each interval. Support and care are kept apart, so a warning
    # never counts as a point in favour. Same hits in adjoining intervals become one window.
    raw_hits: list[dict[str, Any]] = []
    for iv in intervals:
        signs = iv["signs"]
        bucket: dict[tuple[str, bool], list[dict[str, Any]]] = {}

        def put(category: str, trigger: str, desc: str, weight: int, *, care: bool = False, dt: bool = False) -> None:
            bucket.setdefault((category, care), []).append(
                {"trigger": trigger, "desc": desc, "weight": weight, "dt": dt}
            )

        for ev in transit_events(birth, iv["pos_meta"], lang, stars=False):
            put(ev["category"], ev["trigger"], ev["description"], ev["weight"], care=ev["care"])

        # Saturn on the natal planets of work and property (client's Saturn list and property guide)
        saturn_rules = [
            ("Jupiter", "career", _tri_pick(lang, *SATURN_NATAL_PLANET_EFFECTS["Jupiter"])),
            ("Sun", "career", _tri_pick(lang, *SATURN_NATAL_PLANET_EFFECTS["Sun"])),
            ("Venus", "property", _tri_pick(lang, *SATURN_NATAL_PLANET_EFFECTS["Venus"])),
            ("Mars", "property", _tri_pick(
                lang,
                "Building work, land development or a long-term purchase can begin.",
                "গৃহনির্মাণ, জমি উন্নয়ন বা দীর্ঘমেয়াদি ক্রয় শুরু হতে পারে।",
                "निर्माण कार्य, भूमि विकास या दीर्घकालिक खरीद शुरू हो सकती है।",
            )),
        ]
        for nat_p, cat, words in saturn_rules:
            d = birth.link(signs["Saturn"], nat_p, STRONG)
            if d:
                put(
                    cat, f"{_planet_loc('Saturn', lang)} → {natal_label(nat_p, lang)} ({relation_tag(d, lang)})",
                    f"{touches(birth, 'Saturn', [(nat_p, d)], lang)}: {words}", 2 if d == 1 else 1,
                )
        if birth.link(signs["Rahu"], "Mars", frozenset({1})):
            put(
                "property", f"{_planet_loc('Rahu', lang)} → {natal_label('Mars', lang)}",
                touches(birth, "Rahu", [("Mars", 1)], lang) + ": " + _tri_pick(
                    lang,
                    "a sale, exchange or major renovation can move; check the title papers.",
                    "বিক্রি, অদলবদল বা বড় সংস্কারের কাজ এগোতে পারে; দলিল যাচাই করুন।",
                    "विक्रय, अदला-बदली या बड़ा नवीनीकरण आगे बढ़ सकता है; दस्तावेज़ जांचें।",
                ), 2,
            )

        # Jupiter and Saturn on the same house (double transit)
        for h in _double_transit_houses(signs["Jupiter"], signs["Saturn"], natal_asc_sign):
            cat, _, h_desc = _DOUBLE_TRANSIT_HOUSES[h]
            put(
                cat,
                f"{_planet_loc('Jupiter', lang)} ({_sign_loc(signs['Jupiter'], lang)}) + "
                f"{_planet_loc('Saturn', lang)} ({_sign_loc(signs['Saturn'], lang)}) → "
                f"{house_name(h, lang)} ({_sign_loc(birth.sign_of_house(h), lang)})",
                _tri_pick(lang, *h_desc), 2, dt=True,
            )

        for (cat, care), hits in bucket.items():
            raw_hits.append({
                "category": cat,
                "care": care,
                "hits": hits,
                "jupiter": signs["Jupiter"],
                "start_dt": iv["start"],
                "end_dt": iv["end"],
            })

    for planet in ("Saturn", "Rahu"):
        for key, since, until in _star_windows(planet, star_targets(birth), start, end, ayanamsa):
            ev = star_event(key, planet, lang)
            raw_hits.append({
                "category": EVENT_CATEGORY[key],
                "care": key in CARE_EVENTS,
                "hits": [{"trigger": ev["trigger"], "desc": ev["description"], "weight": 4, "dt": False}],
                "jupiter": 0,
                "start_dt": since,
                "end_dt": until,
            })

    by_key: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for item in raw_hits:
        same = (item["category"], item["care"], item["jupiter"] and bool(birth.link(
            item["jupiter"], birth.lord(CATEGORY_HOUSES[item["category"]][0]))),
            tuple(sorted(h["trigger"] for h in item["hits"])))
        by_key.setdefault(same, []).append(item)
    merged_windows: list[dict[str, Any]] = []
    for items in by_key.values():
        items.sort(key=lambda x: x["start_dt"])
        cur = dict(items[0])
        for nxt in items[1:]:
            if (nxt["start_dt"] - cur["end_dt"]).total_seconds() <= 2 * 86400:
                cur["end_dt"] = nxt["end_dt"]
            else:
                merged_windows.append(cur)
                cur = dict(nxt)
        merged_windows.append(cur)

    # Rate each window on this chart, and leave out the passing and the unsupported ones.
    rated: list[dict[str, Any]] = []
    for w in merged_windows:
        hits = sorted(w["hits"], key=lambda h: (not h["dt"], -h["weight"]))
        has_dt = any(h["dt"] for h in hits)
        running = dasha_at(dashas_grid, w["start_dt"] + (w["end_dt"] - w["start_dt"]) / 2)
        score, why = rate_window(
            birth, w["category"], care=w["care"], weights=[h["weight"] for h in hits if not h["dt"]],
            double_transit=has_dt, jupiter_sign=w["jupiter"], sav=sav, dasha=running, lang=lang,
        )
        if (w["end_dt"] - w["start_dt"]).days < (7 if w["start_dt"] <= start else 21):
            continue
        if score < (3 if w["care"] else 4) and not has_dt:
            continue
        method = (
            "double_transit_plus_bnn" if has_dt and len(hits) > sum(h["dt"] for h in hits)
            else "double_transit" if has_dt else "bnn_transit"
        )
        cat_lbl = _tri_pick(lang, *_BNN_CAT_LABELS[w["category"]])
        note = (
            _tri_pick(lang, "take care", "সতর্কতা", "सावधानी")
            if w["care"] and w["category"] != "health"
            else _tri_pick(lang, "Double transit", "ডাবল-ট্রানজিট", "डबल-ट्रांजिट") if has_dt else ""
        )
        rated.append({
            **w,
            "score": score,
            "short": hits[0]["trigger"],
            "out": {
                "category": w["category"],
                "category_label": cat_lbl,
                "title": f"{cat_lbl} ({note})" if note else cat_lbl,
                "start_date": w["start_dt"].astimezone(tz).strftime("%Y-%m-%d"),
                "end_date": w["end_dt"].astimezone(tz).strftime("%Y-%m-%d"),
                "method": method,
                "double_transit": has_dt,
                "strength": strength_of(score),
                "trigger": " + ".join(_distinct_triggers(h["trigger"] for h in hits)),
                "dasha_context": (
                    f"{_planet_loc(running[0], lang)} / {_planet_loc(running[1], lang)}"
                    if running and running[0] else ""
                ),
                "description": " ".join([*dict.fromkeys(h["desc"] for h in hits if h["desc"]), why]).strip(),
            },
        })
    # One best window per area and year (support and care apart), and every double transit:
    # a list of all passing links would name nearly every area in every year for everybody.
    def years_of(w: dict[str, Any]) -> range:
        return range(w["start_dt"].astimezone(tz).year, w["end_dt"].astimezone(tz).year + 1)

    leading: dict[tuple[str, bool, int], dict[str, Any]] = {}
    for w in rated:
        for yr in years_of(w):
            key = (w["category"], w["care"], yr)
            if key not in leading or w["score"] > leading[key]["score"]:
                leading[key] = w
    kept = {id(w) for w in leading.values()}
    rated = [w for w in rated if id(w) in kept or w["out"]["double_transit"]]
    rated.sort(key=lambda w: (w["start_dt"], -w["score"]))
    event_windows_out = [w["out"] for w in rated]

    # Build Year-by-Year Roadmap across the spanned calendar years (5+ years horizon)
    start_yr = start.astimezone(tz).year
    end_yr = end.astimezone(tz).year
    yearly_out: list[dict[str, Any]] = []
    for yr in range(start_yr, end_yr + 1):
        y_start = max(start, datetime(yr, 1, 1, 0, 0, tzinfo=tz).astimezone(UTC))
        y_end = min(end, datetime(yr, 12, 31, 23, 59, tzinfo=tz).astimezone(UTC))
        if y_end <= y_start:
            continue

        j_signs: list[str] = []
        s_signs: list[str] = []
        rk_axes: list[str] = []
        dt_labels: list[str] = []
        for iv in intervals:
            if iv["end"] <= y_start or iv["start"] >= y_end:
                continue
            sg = iv["signs"]
            j_s = _sign_loc(sg["Jupiter"], lang)
            s_s = _sign_loc(sg["Saturn"], lang)
            rk_s = f"{_planet_loc('Rahu', lang)}: {_sign_loc(sg['Rahu'], lang)} / {_planet_loc('Ketu', lang)}: {_sign_loc(sg['Ketu'], lang)}"
            if j_s not in j_signs:
                j_signs.append(j_s)
            if s_s not in s_signs:
                s_signs.append(s_s)
            if rk_s not in rk_axes:
                rk_axes.append(rk_s)
            for h in _double_transit_houses(sg["Jupiter"], sg["Saturn"], natal_asc_sign):
                _, h_lbl_tri, _ = _DOUBLE_TRANSIT_HOUSES[h]
                h_sign = (natal_asc_sign - 1 + (h - 1)) % 12 + 1
                lbl = f"{_tri_pick(lang, *h_lbl_tri)} · {_sign_loc(h_sign, lang)}"
                if lbl not in dt_labels:
                    dt_labels.append(lbl)

        # The best window of each area in this year; at most four, and only truly backed ones.
        best: dict[str, dict[str, Any]] = {}
        for w in rated:
            days = (min(w["end_dt"], y_end) - max(w["start_dt"], y_start)).days
            if days < min(30, (w["end_dt"] - w["start_dt"]).days, (y_end - y_start).days):
                continue
            if w["category"] not in best or w["score"] > best[w["category"]]["score"]:
                best[w["category"]] = w
        top = sorted(best.values(), key=lambda w: -w["score"])
        backed = [w for w in top if w["out"]["strength"] != "moderate"]
        chosen = (backed or top[:2])[:4]
        yr_highlights = [
            {
                "category": w["category"],
                "category_label": w["out"]["category_label"],
                "window_dates": f"{w['out']['start_date']} → {w['out']['end_date']}",
                "trigger": w["out"]["trigger"],
                "double_transit": w["out"]["double_transit"],
                "strength": w["out"]["strength"],
                "summary": w["out"]["description"],
            }
            for w in chosen
        ]
        yr_cats = [w["category"] for w in chosen]

        mid_yr_dt = y_start + (y_end - y_start) / 2
        running_yr = dasha_at(dashas_grid, mid_yr_dt)
        dasha_yr = (
            f"{_planet_loc(running_yr[0], lang)} / {_planet_loc(running_yr[1], lang)}"
            if running_yr and running_yr[0]
            else ""
        )

        j_txt = ", ".join(j_signs) or "-"
        s_txt = ", ".join(s_signs) or "-"
        hl_names = "; ".join(f"{w['out']['title']}: {w['short']}" for w in chosen)
        dt_txt = "; ".join(dt_labels[:3])
        if lang == "bn":
            y_sum = f"{yr}".translate(_BN_DIGITS) + f" সালে বৃহস্পতি ({j_txt}) এবং শনি ({s_txt}) গোচর করছে।"
            if dt_txt:
                y_sum += f" ডাবল-ট্রানজিট সক্রিয়: {dt_txt}।"
            if hl_names:
                y_sum += f" আপনার প্রধান যোগ: {hl_names}।"
            if dasha_yr:
                y_sum += f" মধ্য-বর্ষে চলমান দশা: {dasha_yr}।"
        elif lang == "hi":
            y_sum = f"वर्ष {yr} में गुरु ({j_txt}) और शनि ({s_txt}) का गोचर रहेगा।"
            if dt_txt:
                y_sum += f" सक्रिय डबल-ट्रांजिट भाव: {dt_txt}।"
            if hl_names:
                y_sum += f" आपके प्रमुख योग: {hl_names}।"
            if dasha_yr:
                y_sum += f" वर्ष-मध्य सक्रिय दशा: {dasha_yr}।"
        else:
            y_sum = f"In {yr}, Jupiter transits {j_txt} while Saturn moves through {s_txt}."
            if dt_txt:
                y_sum += f" Double-Transit houses activated: {dt_txt}."
            if hl_names:
                y_sum += f" Strongest for you: {hl_names}."
            if dasha_yr:
                y_sum += f" Running Dasha: {dasha_yr}."

        yearly_out.append({
            "year": yr,
            "period_label": f"{y_start.astimezone(tz).strftime('%b %Y')} – {y_end.astimezone(tz).strftime('%b %Y')}",
            "jupiter_signs": j_signs,
            "saturn_signs": s_signs,
            "rahu_ketu_axis": rk_axes[0] if rk_axes else "",
            "double_transit_houses": dt_labels,
            "active_categories": yr_cats,
            "highlight_events": yr_highlights,
            "dasha_running": dasha_yr,
            "year_summary": y_sum,
        })

    return {"event_windows": event_windows_out, "yearly_timeline": yearly_out}


def transit_timeline(
    start: datetime,
    *,
    natal_asc_sign: int,
    natal_moon_sign: int,
    bhinnashtakavarga: dict[str, list[int]] | None = None,
    dashas_grid: list[dict[str, Any]] | None = None,
    days: int = 365,
    ayanamsa: str = "lahiri",
    display_tz: str = "Asia/Kolkata",
) -> list[dict[str, Any]]:
    """Every sign change of the slow and fast grahas (Moon excepted) over `days`.

    Each row adds to the ingress: the local date, the planet's own Ashtakavarga
    bindus in the sign it enters (None for Rahu/Ketu, which have no BAV) and the
    Vimshottari Mahadasha/Antardasha running on that date.
    """
    rows = ingresses(
        start, start + timedelta(days=days),
        natal_asc_sign=natal_asc_sign, natal_moon_sign=natal_moon_sign, ayanamsa=ayanamsa,
    )
    bav = bhinnashtakavarga or {}
    out: list[dict[str, Any]] = []
    for r in rows:
        bindus = bav[r["planet"]][r["to_sign"] - 1] if r["planet"] in bav else None
        running = dasha_at(dashas_grid, datetime.fromisoformat(r["at"]))
        out.append({
            **r,
            "local_date": local_date(r["at"], display_tz),
            "bav_bindus": bindus,
            "strength": _strength(bindus) if bindus is not None else None,
            "mahadasha": running[0] if running else None,
            "antardasha": running[1] if running else None,
        })
    return out


PLANET_SHORT_CODES = {
    "Sun": ("Su", "☉"),
    "Moon": ("Mo", "☽"),
    "Mars": ("Ma", "♂"),
    "Mercury": ("Me", "☿"),
    "Jupiter": ("Ju", "♃"),
    "Venus": ("Ve", "♀"),
    "Saturn": ("Sa", "♄"),
    "Rahu": ("Ra", "☊"),
    "Ketu": ("Ke", "☋"),
}


def _resolve_transit_instant(payload: Any, fallback_tz: str) -> tuple[datetime, str]:
    """Resolves target transit date/time in UTC along with display timezone name."""
    tz_name = getattr(payload, "transit_timezone_name", None) or getattr(payload, "timezone_name", None) or fallback_tz
    try:
        zone = ZoneInfo(tz_name)
    except Exception:
        zone = ZoneInfo("Asia/Kolkata")
        tz_name = "Asia/Kolkata"

    t_date = (getattr(payload, "transit_date", None) or "").strip()
    t_time = (getattr(payload, "transit_time", None) or "").strip()
    if not t_date:
        return datetime.now(UTC), tz_name

    now_local = datetime.now(zone)
    try:
        y, m, d = (int(x) for x in t_date.split("-"))
        hh, mm = now_local.hour, now_local.minute
        if t_time:
            parts = t_time.split(":")
            hh = int(parts[0])
            mm = int(parts[1]) if len(parts) > 1 else 0
        local_dt = datetime(y, m, d, hh, mm, 0, tzinfo=zone)
        return local_dt.astimezone(UTC), tz_name
    except Exception:
        return datetime.now(UTC), tz_name


_SIGN_ANATOMY_ALERT: dict[int, tuple[str, str, str]] = {
    1: ("Head, migraine & facial nerves", "মাথা, মাইগ্রেন ও মুখমণ্ডল", "सिर, माइग्रेन व चेहरे की नसें"),
    2: ("Throat, thyroid & neck stiffness", "গলা, থাইরয়েড ও ঘাড়ের ব্যথা", "गला, थायरॉइड व गर्दन में जकड़न"),
    3: ("Lungs, shoulders, hands & skin sensitivity", "ফুসফুস, কাঁধ, হাত ও ত্বক", "फेफड़े, कंधे, हाथ व त्वचा"),
    4: ("Stomach digestion, chest & hydration balance", "পাকস্থলী, হজম ও বুক-জল ভারসাম্য", "पेट, पाचन, वक्ष व जल संतुलन"),
    5: ("Heart rhythm, BP & gastric acidity", "হৃৎপিণ্ড, রক্তচাপ ও অ্যাসিডিটি", "हृदय, रक्तचाप व एसिडिटी"),
    6: ("Intestines, lower spine & nerve strain", "অন্ত্র, নিচের মেরুদণ্ড ও স্নায়ু চাপ", "आंतें, निचली रीढ़ व तंत्रिका तनाव"),
    7: ("Kidneys, uric acid & reproductive balance", "কিডনি, ইউরিক অ্যাসিড ও প্রজনন স্বাস্থ্য", "किडनी, यूरिक एसिड व प्रजनन स्वास्थ्य"),
    8: ("Lower pelvis, piles & stress vigilance", "নিচের পেট, পাইলস ও স্ট্রেস সতর্কতা", "निचला पेट, बवासीर व तनाव सावधानी"),
    9: ("Hips, joints, sciatica & weight care", "নিতম্ব, গাঁট, সায়াটিকা ও ওজন", "कूल्हे, जोड़, साइटिका व वजन"),
    10: ("Knees, joints, arthritis & cold sensitivity", "হাঁটু, গাঁট ও আর্থ্রাইটিস", "घुटने, जोड़ व गठिया"),
    11: ("Leg circulation, ankles & blood count", "পা, গোড়ালি ও রক্ত সঞ্চালন", "पैर, टखने व रक्त संचार"),
    12: ("Foot soles, lower back & sleep rhythm", "পায়ের পাতা, কোমর ও ঘুমের ছন্দ", "पैर के तलवे, कमर व नींद"),
}


def _evaluate_gochar_medical_and_remedies(
    *,
    planets: list[dict[str, Any]],
    saturn_status_obj: dict[str, Any] | None,
    chandrashtama: bool,
    natal_moon_sign: int | None,
    natal_signs: dict[str, int] | None = None,
    gender: str | None = None,
    lang: str,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Generate trilingual Medical Astro watches & Siddh Sutra / Lal Kitab Gochar remedies."""
    li = 1 if lang == "bn" else 2 if lang == "hi" else 0
    watches: list[dict[str, str]] = []
    remedies: list[dict[str, str]] = []
    by_p = {p["name"]: p for p in planets}

    sat = by_p.get("Saturn")
    rahu = by_p.get("Rahu")
    mars = by_p.get("Mars")
    jup = by_p.get("Jupiter")
    ven = by_p.get("Venus")

    def spot(p: dict[str, Any] | None, lagna: tuple[int, ...], moon_houses: tuple[int, ...]) -> str:
        """Where this transit falls in the person's own chart, "" when it is on none of the watched
        houses. The sign alone is the same for everybody and never raises an alert."""
        if not p:
            return ""
        out = []
        for house, watched, name in (
            (p.get("house_from_lagna"), lagna, ("Lagna", "লগ্ন", "लग्न")),
            (p.get("house_from_moon"), moon_houses, ("Moon", "চন্দ্র", "चंद्र")),
        ):
            if house in watched:
                out.append(_tri_pick(
                    lang, f"{house_ordinal(house, 'en')} from {name[0]}", f"{name[1]} থেকে {house_ordinal(house, 'bn')}",
                    f"{name[2]} से {house_ordinal(house, 'hi')}",
                ))
        return ", ".join(out)

    def where(p: dict[str, Any], reason: str) -> str:
        return f"{_planet_loc(p['name'], lang)} → {_sign_loc(p['sign_num'], lang)} ({reason})"

    # 1. Health watches, each tied to a house of this chart
    sat_spot = spot(sat, (1, 10, 11), (1, 4, 8, 12))
    if sat and sat_spot:
        s_anat = _SIGN_ANATOMY_ALERT[sat["sign_num"]][li]
        watches.append({
            "title": _tri_pick(lang, "Saturn Chronic Organ Care", "শনির দীর্ঘমেয়াদি স্বাস্থ্য সতর্কতা", "शनि दीर्घकालिक स्वास्थ्य सावधानी"),
            "trigger": where(sat, sat_spot),
            "guidance": _tri_pick(
                lang,
                f"Saturn transit in {_sign_loc(sat['sign_num'], 'en')}: look after the {s_anat[0].lower()}{s_anat[1:]}. Avoid cold-stale food & keep daily stretching regular.",
                f"{_sign_loc(sat['sign_num'], 'bn')} রাশিতে শনির গোচর। খেয়াল রাখুন: {s_anat}। বাসি-ঠান্ডা খাবার এড়িয়ে নিয়মিত শরীরচর্চা করুন।",
                f"{_sign_loc(sat['sign_num'], 'hi')} में शनि गोचर: {s_anat} का ध्यान रखें। बासी-ठंडे भोजन से बचें व नियमित व्यायाम करें।",
            ),
        })

    rahu_spot = spot(rahu, (1,), (1, 6, 8, 12))
    if rahu and rahu_spot:
        r_anat = _SIGN_ANATOMY_ALERT[rahu["sign_num"]][li]
        watches.append({
            "title": _tri_pick(lang, "Rahu Sudden Health & Checkup Alert", "রাহু আকস্মিক স্বাস্থ্য ও পরীক্ষা সতর্কতা", "राहु आकस्मिक स्वास्थ्य व जांच सावधानी"),
            "trigger": where(rahu, rahu_spot),
            "guidance": _tri_pick(
                lang,
                f"Rahu sensitizes {r_anat}: double-check prescriptions/allergies, guard sleep calm, and avoid skipping routine diagnostics.",
                f"রাহু {r_anat}-কে সংবেদনশীল করছে: ওষুধের পার্শ্বপ্রতিক্রিয়া, অ্যালার্জি ও ঘুমের যত্ন নিন এবং নিয়মিত মেডিকেল চেক-আপ করান।",
                f"राहु {r_anat} को संवेदनशील बना रहा है: दवा/एलर्जी में सावधानी रखें, नींद सुधारें व नियमित जांच न टालें।",
            ),
        })

    # Mars with Rahu in the sky counts here only on a sensitive point of this chart.
    angarak = spot(mars, (1, 6, 8), (1, 8)) if mars and rahu and mars["sign_num"] == rahu["sign_num"] else ""
    if mars and angarak:
        female = gender == "female"
        watches.append({
            "title": _tri_pick(lang, "Mars-Rahu Transit (Angarak) Caution", "মঙ্গল-রাহু (অঙ্গারক) গোচর সতর্কতা", "मंगल-राहु (अंगारक) गोचर सावधानी"),
            "trigger": f"{_planet_loc('Mars', lang)} + {_planet_loc('Rahu', lang)} → {_sign_loc(mars['sign_num'], lang)} ({angarak})",
            "guidance": _tri_pick(
                lang,
                "Watch blood pressure, boils and swelling, and do not drive in a hurry" + ("; look after hormonal health too." if female else "."),
                "রক্তচাপ, ফোঁড়া-প্রদাহ ও তাড়াহুড়ো করে গাড়ি চালানোয় সতর্ক থাকুন" + ("; হরমোনের স্বাস্থ্যেরও যত্ন নিন।" if female else "।"),
                "रक्तचाप, सूजन, फोड़े और वाहन चलाने में सावधानी रखें" + ("; हार्मोनल स्वास्थ्य का भी ध्यान रखें।" if female else "।"),
            ),
        })

    jup_spot = spot(jup, (1, 6, 8), (1, 6, 8))
    if jup and jup_spot:
        j_anat = _SIGN_ANATOMY_ALERT[jup["sign_num"]][li]
        watches.append({
            "title": _tri_pick(lang, "Jupiter Metabolic & Liver Balance", "বৃহস্পতি লিভার ও মেটাবলিজম সতর্কতা", "गुरु लिवर व मेटाबॉलिज्म सावधानी"),
            "trigger": where(jup, jup_spot),
            "guidance": _tri_pick(
                lang,
                f"Jupiter here highlights liver, sugar, cholesterol & weight care ({j_anat}). Prefer light sattvic meals.",
                f"এখানে বৃহস্পতি থাকায় লিভার, সুগার, কোলেস্টেরল ও ওজন নিয়ন্ত্রণ করুন ({j_anat})। হালকা সাত্ত্বিক খাবার শ্রেয়।",
                f"यहाँ गुरु होने से लिवर, शुगर, कोलेस्ट्रॉल व वजन का ध्यान रखें ({j_anat})। हल्का सात्विक भोजन लें।",
            ),
        })

    moon = by_p.get("Moon")
    moon_spot = spot(moon, (6, 8, 12), (8,))
    if moon and moon_spot:
        m_anat = _SIGN_ANATOMY_ALERT[moon["sign_num"]][li]
        watches.append({
            "title": _tri_pick(lang, "Moon Fluid, Cold & Mind Care", "চন্দ্র মানসিক চাপ, ঠান্ডা ও জল-ভারসাম্য", "चंद्र मानसिक शांति, कफ व जल संतुलन"),
            "trigger": where(moon, moon_spot),
            "guidance": _tri_pick(
                lang,
                f"The Moon here sensitizes hydration, cough/sinus & sleep rhythm ({m_anat}); hydrate with warm water.",
                f"এখানে চন্দ্র থাকায় ঘুম, ঠান্ডা-সর্দি ও জল ভারসাম্যের যত্ন নিন ({m_anat}); কুসুম গরম জল পান করুন।",
                f"यहाँ चंद्र होने से नींद, कफ-सर्दी व जल संतुलन का ध्यान रखें ({m_anat}); गुनगुना पानी पिएं।",
            ),
        })

    ketu = by_p.get("Ketu")
    ketu_on_merc = bool(ketu and natal_signs and natal_signs.get("Mercury") == ketu.get("sign_num"))
    ketu_spot = ", ".join(x for x in (
        _tri_pick(lang, "over Natal Mercury", "জন্ম বুধের ওপর", "जन्म बुध पर") if ketu_on_merc else "",
        spot(ketu, (1, 6, 8), (1, 6, 8)),
    ) if x)
    if ketu and ketu_spot:
        k_anat = _SIGN_ANATOMY_ALERT[ketu["sign_num"]][li]
        watches.append({
            "title": _tri_pick(lang, "Ketu Nerve & Allergy Vigilance", "কেতু স্নায়ু ও অ্যালার্জি সতর্কতা", "केतु तंत्रिका व एलर्जी सावधानी"),
            "trigger": where(ketu, ketu_spot),
            "guidance": _tri_pick(
                lang,
                f"Ketu sensitizes subtle nerves, skin allergy or hard-to-spot infection ({k_anat}). Keep hygiene & calm routine.",
                f"কেতু স্নায়ু, ত্বকের অ্যালার্জি বা সূক্ষ্ম সংক্রমণ বাড়াতে পারে ({k_anat})। পরিচ্ছন্নতা ও নিয়মিত বিশ্রাম রাখুন।",
                f"केतु नसों, त्वचा एलर्जी या सूक्ष्म संक्रमण बढ़ा सकता है ({k_anat})। स्वच्छता व शांत दिनचर्या रखें।",
            ),
        })

    if (jup and jup.get("is_combust")) or (ven and ven.get("is_combust")):
        comb_names = [
            _planet_loc(n, lang)
            for n, pl in (("Jupiter", jup), ("Venus", ven))
            if pl and pl.get("is_combust")
        ]
        watches.append({
            "title": _tri_pick(lang, "Benefic Combustion (Tara/Guru Asta)", "শুভ গ্রহ অস্ত (গুরু/শুক্র অস্ত)", "शुभ ग्रह अस्त (गुरु/शुक्र अस्त)"),
            "trigger": ", ".join(comb_names),
            "guidance": _tri_pick(
                lang,
                "Avoid rushing brand-new marriage, Griha Pravesh, or high-value property registrations until the combust benefic separates from Sun.",
                "গুরু বা শুক্র অস্ত থাকাকালীন বিবাহ, গৃহপ্রবেশ বা বড় সম্পত্তি রেজিস্ট্রির মতো বড় মাঙ্গলিক কাজ শুরু করার আগে শুভদিন যাচাই করুন।",
                "गुरु या शुक्र के अस्त रहने तक विवाह, गृहप्रवेश या बड़ी संपत्ति पंजीकरण जैसे मांगलिक निर्णय टालना श्रेष्ठ रहता है।",
            ),
        })

    # 2. Siddh Sutra + Lal Kitab + Astro-Vastu Gochar Remedies
    sat_code = (saturn_status_obj or {}).get("code", "free")
    if sat_code != "free":
        remedies.append({
            "title": _tri_pick(lang, "Shani Sade Sati / Dhaiya Stabilization", "শনি সাড়ে সাতি / ঢাইয়া শান্তি উপায়", "शनि साढ़े साती / ढैया शांति उपाय"),
            "trigger": (saturn_status_obj or {}).get(
                "label_bn" if lang == "bn" else "label_hi" if lang == "hi" else "label_en", ""
            ),
            "remedy": _tri_pick(
                lang,
                "Offer mustard-oil lamp under a Peepal tree on Saturday evening, recite Hanuman Chalisa, and donate black sesame or leather/iron aid to workers.",
                "শনিবার সন্ধ্যায় অশ্বত্থ (পিপ্পল) গাছের নিচে সরষের তেলের প্রদীপ জ্বালান, হনুমান চালিশা পাঠ করুন এবং শ্রমজীবীদের কালো তিল বা সাহায্য দান করুন।",
                "शनिवार शाम पीपल के नीचे सरसों के तेल का दीपक जलाएं, हनुमान चालीसा का पाठ करें और श्रमिकों को काले तिल या सहायता दान करें।",
            ),
            "vastu_tip": _tri_pick(
                lang,
                "Astro-Vastu: Keep the West zone clean & clutter-free; avoid stagnant junk or broken iron near West wall.",
                "অ্যাস্ট্রো-বাস্তু: ঘরের পশ্চিম দিক পরিষ্কার ও জঞ্জালমুক্ত রাখুন; ভাঙা লোহা জমাবেন না।",
                "एस्ट्रो-वास्तु: घर की पश्चिम दिशा स्वच्छ रखें; कबाड़ या टूटा लोहा न जमा करें।",
            ),
            "source": "Lal Kitab & Siddh Jyotish Sutra",
        })

    if chandrashtama:
        remedies.append({
            "title": _tri_pick(lang, "Chandrashtama (8th Moon) Mind Shield", "চন্দ্রাষ্টম (৮ম চন্দ্র) মন-শান্তি উপায়", "चंद्राष्टम (8वाँ चंद्र) शांति उपाय"),
            "trigger": _tri_pick(lang, "Transit Moon in 8th from Janma Rashi", "জন্মরাশি থেকে ৮ম ভাবে চন্দ্র", "जन्म राशि से 8वें भाव में चंद्र"),
            "remedy": _tri_pick(
                lang,
                "Drink water in a silver/clean glass, offer raw milk/water to Lord Shiva (Om Namah Shivaya), and postpone heated confrontations today.",
                "রুপোর বা পরিষ্কার পাত্রে জল পান করুন, শিবলিঙ্গে কাঁচা দুধ/জল অর্পণ করুন ('ওঁ নমঃ শিবায়') এবং আজ বড় বিতর্ক বা ঝুঁকি এড়িয়ে চলুন।",
                "चांदी या स्वच्छ पात्र में जल पिएं, शिवलिंग पर जल/कच्चा दूध अर्पित करें ('ॐ नमः शिवाय') और आज बड़े विवाद या जोखिम टालें।",
            ),
            "vastu_tip": _tri_pick(
                lang,
                "Astro-Vastu: Keep the North-West (Moon) corner airy and avoid leaking taps.",
                "অ্যাস্ট্রো-বাস্তু: উত্তর-পশ্চিম কোণ হালকা ও শুষ্ক রাখুন; কল থেকে জল পড়া বন্ধ করুন।",
                "एस्ट्रो-वास्तु: उत्तर-पश्चिम कोण स्वच्छ व हवादार रखें और टपकते नल ठीक कराएं।",
            ),
            "source": "Siddh Sutra #441 & Panchang",
        })

    if rahu and (rahu.get("result") == "unfavourable" or rahu.get("house_from_lagna") == 1):
        remedies.append({
            "title": _tri_pick(lang, "Rahu Clarity & Grounding Upay", "রাহু বিভ্রান্তি ও স্বাস্থ্য রক্ষা উপায়", "राहु भ्रम व स्वास्थ्य रक्षा उपाय"),
            "trigger": f"{_planet_loc('Rahu', lang)} → {house_name(int(rahu.get('house_from_moon') or 0), lang)} ({_sign_loc(rahu['sign_num'], lang)})",
            "remedy": _tri_pick(
                lang,
                "Keep a small square piece of silver in pocket/wallet (Lal Kitab), feed stray dogs or birds weekly, and avoid eating on bed.",
                "লাল কিতাব উপায়: পকেটে বা মানিব্যাগে একটি ছোট চারকোনা রুপোর টুকরো রাখুন, পাখি/কুকুরকে খাবার দিন এবং বিছানায় বসে খাবার খাবেন না।",
                "लाल किताब उपाय: जेब/पर्स में चांदी का एक छोटा चौकोर टुकड़ा रखें, पक्षियों/श्वान को भोजन दें और बिस्तर पर बैठकर भोजन न करें।",
            ),
            "vastu_tip": _tri_pick(
                lang,
                "Keep South-West clutter-free and avoid cracked mirrors in the bedroom.",
                "নৈর্ঋত (দক্ষিণ-পশ্চিম) কোণ সুশৃঙ্খল রাখুন এবং শোবার ঘরে ফাটা আয়না রাখবেন না।",
                "दक्षिण-पश्चिम (नैऋत्य) कोण व्यवस्थित रखें और शयनकक्ष में टूटा दर्पण न रखें।",
            ),
            "source": "1952 Lal Kitab & BNN Rules",
        })

    if jup and jup.get("result") == "obstructed":
        ved_loc = ", ".join(jup.get("vedha_by_local") or jup.get("vedha_by") or [])
        remedies.append({
            "title": _tri_pick(lang, "Unblock Jupiter Vedha (Thursday Upay)", "বৃহস্পতির বেধ কাটাতে বৃহস্পতিবার উপায়", "गुरु वेध निवारण (बृहस्पतिवार उपाय)"),
            "trigger": f"{_planet_loc('Jupiter', lang)} ({_tri_pick(lang, 'Vedha:', 'বেধ:', 'वेध:')} {ved_loc})",
            "remedy": _tri_pick(
                lang,
                "Apply saffron/turmeric tilak on forehead on Thursday morning and offer chana dal or yellow sweets at a temple / to elders.",
                "বৃহস্পতিবার সকালে কপালে হালকা হলুদ/কেশরের তিলক পরুন এবং গুরুজন বা মন্দিরে ছোলার ডাল ও হলুদ মিষ্টি দান করুন।",
                "गुरुवार प्रातः माथे पर केसर/हल्दी का तिलक लगाएं और मंदिर या बुजुर्गों को चना दाल व पीली मिठाई दान करें।",
            ),
            "vastu_tip": _tri_pick(
                lang,
                "Keep the North-East (Ishan) zone bright, clean, and filled with fresh water or sacred books.",
                "ঈশান কোণ (উত্তর-পূর্ব) পরিষ্কার ও আলোকিত রাখুন; সেখানে পবিত্র গ্রন্থ বা তাজা জল রাখুন।",
                "ईशान कोण (उत्तर-पूर्व) साफ व उजला रखें; वहां पवित्र पुस्तकें व शुद्ध जल रखें।",
            ),
            "source": "Phaladeepika & Lal Kitab 1952",
        })

    return watches, remedies


def _planet_tara_name(
    lon: float, birth_nak_idx: int | None, lang: str
) -> tuple[str, bool | None]:
    """Computes Janma..Paramamitra Tara name & auspiciousness for any planet's longitude."""
    if birth_nak_idx is None or not (0 <= birth_nak_idx <= 26):
        return "", None
    from app.services.astrology.nakshatra_rules import TARA_NAMES

    nak_idx = int((lon % 360.0) / (360.0 / 27.0)) % 27
    step = ((nak_idx - birth_nak_idx) % 27) % 9 + 1
    info = TARA_NAMES[step - 1]
    suf = "bn" if lang == "bn" else "hi" if lang == "hi" else "en"
    return str(info[f"name_{suf}"]), bool(info["is_auspicious"])


def _current_slow_murti_map(
    at_utc: datetime, natal_moon_sign: int | None, ayanamsa: str = "lahiri"
) -> dict[str, tuple[str, str, str]]:
    """Finds the most recent sign entry Moon position & Murti Nirnaya for Jupiter, Saturn, Rahu, Ketu."""
    if natal_moon_sign is None or not HAS_SWISSEPH:
        return {}
    out: dict[str, tuple[str, str, str]] = {}
    with _ayanamsa_guard(ayanamsa):
        jd_now = _jd(at_utc)
        for p in ("Jupiter", "Saturn", "Rahu", "Ketu"):
            cur_sign = _sign_on(jd_now, p)
            jd_probe = jd_now
            found_ingress = False
            for _ in range(175):
                jd_prev = jd_probe - 7.0
                if _sign_on(jd_prev, p) != cur_sign:
                    t_ing = _refine(jd_prev, jd_probe, p, _sign_on(jd_prev, p))
                    moon_at_ing = _sign_on(t_ing, "Moon")
                    m_en, m_bn, m_hi, _ = _murti_nirnaya(natal_moon_sign, moon_at_ing)
                    out[p] = (m_en, m_bn, m_hi)
                    found_ingress = True
                    break
                jd_probe = jd_prev
            if not found_ingress:
                moon_at_ing = _sign_on(jd_now, "Moon")
                m_en, m_bn, m_hi, _ = _murti_nirnaya(natal_moon_sign, moon_at_ing)
                out[p] = (m_en, m_bn, m_hi)
    return out


def nakshatra_ingresses(
    start: datetime,
    end: datetime,
    *,
    birth_nak_idx: int | None = None,
    ayanamsa: str = "lahiri",
    display_tz: str = "Asia/Kolkata",
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Upcoming Nakshatra changes for Sun..Ketu in [start, end] with Tara Bala tag."""
    if not HAS_SWISSEPH:
        return []
    fast_planets = {"Sun", "Mars", "Mercury", "Venus"}
    rows: list[dict[str, Any]] = []
    with _ayanamsa_guard(ayanamsa):
        jd_start, jd_end = _jd(start), _jd(end)
        for p in INGRESS_PLANETS:
            step = 0.5 if p in fast_planets else 2.0
            jd = jd_start
            prev_nak = int((_longitude(jd, p)[0] % 360.0) / (360.0 / 27.0)) % 27
            while jd < jd_end:
                nxt = min(jd + step, jd_end)
                cur_nak = int((_longitude(nxt, p)[0] % 360.0) / (360.0 / 27.0)) % 27
                if cur_nak != prev_nak:
                    a, b = jd, nxt
                    while b - a > 1.0 / 1440.0:
                        mid = (a + b) / 2.0
                        if (int((_longitude(mid, p)[0] % 360.0) / (360.0 / 27.0)) % 27) == prev_nak:
                            a = mid
                        else:
                            b = mid
                    lon_exact, _ = _longitude(b, p)
                    s_num = int(lon_exact // 30) + 1
                    nak_en, nak_bn, nak_hi, pada, lord = _nakshatra_from_lon(lon_exact)
                    nak_idx = int((lon_exact % 360.0) / (360.0 / 27.0)) % 27
                    p_en, p_bn, p_hi = PLANET_NAMES[p]
                    tara_lbl, tara_ok = _planet_tara_name(lon_exact, birth_nak_idx, lang)
                    iso = _jd_to_dt(b).isoformat()
                    loc_full = local_date(iso, display_tz)
                    rows.append({
                        "planet": p_en,
                        "planet_bn": p_bn,
                        "planet_hi": p_hi,
                        "at": iso,
                        "local_date": loc_full[:10],
                        "local_time": loc_full[11:16],
                        "sign_num": s_num,
                        "sign_local": _sign_loc(s_num, lang),
                        "nakshatra_idx": nak_idx,
                        "nakshatra": nak_en,
                        "nakshatra_bn": nak_bn,
                        "nakshatra_hi": nak_hi,
                        "nakshatra_lord_local": _planet_loc(lord, lang),
                        "pada": pada,
                        "tara_name": tara_lbl,
                        "tara_auspicious": tara_ok,
                    })
                    prev_nak = cur_nak
                jd = nxt
    rows.sort(key=lambda r: r["at"])
    return rows[:32]


def next_chandrashtama_window(
    start: datetime,
    natal_moon_sign: int | None,
    ayanamsa: str = "lahiri",
    display_tz: str = "Asia/Kolkata",
) -> tuple[str, str]:
    """Finds the active or upcoming ~2.25-day Chandrashtama (Moon in 8th from Janma Rashi) window."""
    if natal_moon_sign is None or not HAS_SWISSEPH:
        return "", ""
    target_sign = ((natal_moon_sign - 1 + 7) % 12) + 1
    changes = sign_changes(
        "Moon",
        start - timedelta(days=3),
        start + timedelta(days=33),
        ayanamsa=ayanamsa,
        step_days=0.25,
    )
    entry_dt: datetime | None = None
    for ch in changes:
        if ch["to_sign"] == target_sign:
            entry_dt = ch["at"]
        elif entry_dt is not None and ch["from_sign"] == target_sign:
            exit_dt = ch["at"]
            if exit_dt >= start:
                return (
                    local_date(entry_dt.isoformat(), display_tz),
                    local_date(exit_dt.isoformat(), display_tz),
                )
            entry_dt = None
    return "", ""


def _build_kakshya_schedule(
    planets: list[dict[str, Any]], prastara: dict[str, Any], lang: str
) -> list[dict[str, Any]]:
    """Builds 8-slot Prastara Kakshya schedules for transit planets covered in Ashtakavarga."""
    by_p = {p["name"]: p for p in planets}
    out: list[dict[str, Any]] = []
    for p_name in ("Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"):
        p = by_p.get(p_name)
        if not p:
            continue
        sign_num = int(p["sign_num"])
        deg = float(p.get("degree_in_sign", 0.0) or 0.0)
        cur_idx = max(0, min(7, int(deg / 3.75)))
        rows = (prastara.get(p_name) or {}).get("rows") or []
        slots: list[dict[str, Any]] = []
        cur_has_bindu: bool | None = None
        for idx, lord in enumerate(KAKSHYA_LORDS):
            en_l, bn_l, hi_l = _KAKSHYA_LABELS[lord]
            l_loc = bn_l if lang == "bn" else hi_l if lang == "hi" else en_l
            has_b: bool | None = None
            if idx < len(rows):
                bits = rows[idx].get("bits") or []
                if 0 <= sign_num - 1 < len(bits):
                    has_b = bool(bits[sign_num - 1])
            if idx == cur_idx:
                cur_has_bindu = has_b
            slots.append({
                "kakshya_idx": idx,
                "lord": en_l,
                "lord_local": l_loc,
                "degree_range": f"{idx * 3.75:g}°–{(idx + 1) * 3.75:g}°",
                "has_bindu": has_b,
                "is_current": idx == cur_idx,
            })
        out.append({
            "planet": p_name,
            "planet_local": _planet_loc(p_name, lang),
            "sign_local": _sign_loc(sign_num, lang),
            "degree_in_sign": round(deg, 2),
            "current_kakshya_lord": p.get("kakshya_lord") or "",
            "current_has_bindu": cur_has_bindu,
            "slots": slots,
        })
    return out


def _build_dasha_gochar_synergy(
    at_utc: datetime,
    natal: Any,
    dashas_grid: list[dict[str, Any]],
    chart_planets: list[dict[str, Any]],
    gochar_score: int,
    lang: str,
) -> dict[str, Any] | None:
    """Combines active Mahadasha/Antardasha with live Gochar position & Ashtakavarga strength."""
    running = dasha_at(dashas_grid, at_utc)
    if running:
        md_lord, ad_lord = running
    else:
        cd = getattr(natal, "current_dasha", None)
        if not cd:
            return None
        md_lord = getattr(cd, "mahadasha_lord", "") or ""
        ad_lord = getattr(cd, "antardasha_lord", "") or ""
    if not md_lord:
        return None

    by_p = {p["name"]: p for p in chart_planets}
    md_p = by_p.get(md_lord)
    ad_p = by_p.get(ad_lord)
    natal_d1 = {getattr(p, "name", ""): p for p in (getattr(natal, "d1_planets", None) or [])}

    def _lord_score(p_name: str, tr_p: dict[str, Any] | None) -> int:
        sc = 54
        nat = natal_d1.get(p_name)
        if nat:
            h_nat = int(getattr(nat, "house_num", 0) or 0)
            if h_nat in (1, 4, 5, 7, 9, 10, 11):
                sc += 12
            elif h_nat in (6, 8, 12):
                sc -= 10
        if tr_p:
            res = tr_p.get("result")
            if res == "favourable":
                sc += 18
            elif res == "obstructed":
                sc += 4
            else:
                sc -= 10
            bav = tr_p.get("bav_bindus")
            if bav is not None:
                sc += (int(bav) - 4) * 3
        return max(15, min(96, sc))

    md_sc = _lord_score(md_lord, md_p)
    ad_sc = _lord_score(ad_lord, ad_p) if ad_lord else md_sc
    dasha_score = int(round(md_sc * 0.55 + ad_sc * 0.45))
    synergy_score = int(round((dasha_score + gochar_score) / 2.0))

    if dasha_score >= 58 and gochar_score >= 58:
        quadrant = "double_yes"
        q_lbl = _tri_pick(
            lang,
            "Double Green Light (Supportive Dasha + Strong Gochar)",
            "ডাবল গ্রিন লাইট (শুভ দশা + অনুকূল গোচর)",
            "डबल ग्रीन लाइट (शुभ दशा + अनुकूल गोचर)",
        )
        v_sum = _tri_pick(
            lang,
            "Both Dasha lords and Gochar transits reinforce growth—ideal window to launch key career, financial or family milestones.",
            "দশা ও গোচর উভয়ই অনুকূলে রয়েছে—নতুন পেশাগত উদ্যোগ, বিনিয়োগ বা পারিবারিক শুভ কাজের উপযুক্ত সময়।",
            "दशा और गोचर दोनों अनुकूल हैं—करियर, वित्त या पारिवारिक शुभ कार्यों की शुरुआत के लिए श्रेष्ठ समय।",
        )
    elif gochar_score >= 58 and dasha_score < 58:
        quadrant = "good_gochar_testing_dasha"
        q_lbl = _tri_pick(
            lang,
            "Helpful Gochar, Selective Dasha (Measured Action)",
            "গোচর অনুকূল, দশা পরিশ্রমী (পরিকল্পিত পদক্ষেপ)",
            "गोचर अनुकूल, दशा परिश्रमी (सुविचारित कदम)",
        )
        v_sum = _tri_pick(
            lang,
            "Current transits open short-term opportunities, though Dasha demands steady effort and careful documentation.",
            "বর্তমান গোচর স্বল্পমেয়াদী সুযোগ আনছে, তবে দশার কারণে ধৈর্য ও কাগজপত্রে সতর্কতা বজায় রাখুন।",
            "वर्तमान गोचर अल्पकालिक अवसर ला रहा है, परंतु दशा के कारण धैर्य और सतर्कता बनाए रखें।",
        )
    elif dasha_score >= 58 and gochar_score < 58:
        quadrant = "good_dasha_cautious_gochar"
        q_lbl = _tri_pick(
            lang,
            "Strong Dasha Foundation, Mixed Gochar (Wait on Timing)",
            "মজবুত দশা, সতর্ক গোচর (সঠিক মুহূর্তে পদক্ষেপ)",
            "मजबूत दशा, सावधान गोचर (सही मुहूर्त चुनें)",
        )
        v_sum = _tri_pick(
            lang,
            "Your Dasha promises underlying support; let temporary transit Vedha pass before locking irreversible commitments.",
            "আপনার মূল দশা শক্তিশালী; তবে সাময়িক গোচর বাধা কাটতে দিন, তারপর বড় সিদ্ধান্ত চূড়ান্ত করুন।",
            "आपकी मूल दशा मजबूत है; अस्थायी गोचर वेध समाप्त होने पर बड़े निर्णय लेना श्रेष्ठ होगा।",
        )
    else:
        quadrant = "patience_and_remedy"
        q_lbl = _tri_pick(
            lang,
            "Consolidation Phase (Patience & Upay)",
            "সংযম ও সাধনার সময় (ধৈর্য ও উপায়)",
            "संयम एवं उपाय काल (धैर्य व संतुलन)",
        )
        v_sum = _tri_pick(
            lang,
            "Both Dasha and transit call for disciplined risk control, steady health care, and targeted remedies.",
            "দশা ও গোচর উভয়ই এখন ঝুঁকি নিয়ন্ত্রণ, স্বাস্থ্যরক্ষা এবং নিয়মিত উপায় পালনের পরামর্শ দিচ্ছে।",
            "दशा और गोचर दोनों इस समय जोखिम नियंत्रण, स्वास्थ्य देखभाल और नियमित उपाय करने का संकेत देते हैं।",
        )

    def _note(lord_name: str, tr: dict[str, Any] | None, role_en: str, role_bn: str, role_hi: str) -> str:
        if not lord_name:
            return ""
        p_l = _planet_loc(lord_name, lang)
        if not tr:
            return p_l
        hm = int(tr.get("house_from_moon") or 0)
        sig = _sign_loc(int(tr["sign_num"]), lang)
        bav = tr.get("bav_bindus")
        where = ""
        if hm:
            where = _tri_pick(
                lang,
                f"{house_ordinal(hm, 'en')} house from the Moon",
                f"চন্দ্র থেকে {house_ordinal(hm, 'bn')} ভাব",
                f"चंद्र से {house_ordinal(hm, 'hi')} भाव",
            )
        points = ""
        if bav is not None:
            points = _tri_pick(
                lang,
                f"{bav}/8 Ashtakavarga points",
                f"অষ্টকবর্গ {bav}/8 বিন্দু".translate(_BN_DIGITS),
                f"अष्टकवर्ग {bav}/8 बिंदु",
            )
        detail = ", ".join(x for x in (where, points) if x)
        detail = f" ({detail})" if detail else ""
        return _tri_pick(
            lang,
            f"{role_en} lord {p_l} is moving through {sig}{detail}.",
            f"{role_bn}র অধিপতি {p_l} এখন {sig} রাশিতে{detail}।",
            f"{role_hi} स्वामी {p_l} अभी {sig} राशि में{detail}।",
        )

    return {
        "mahadasha_lord": md_lord,
        "mahadasha_lord_local": _planet_loc(md_lord, lang),
        "antardasha_lord": ad_lord,
        "antardasha_lord_local": _planet_loc(ad_lord, lang) if ad_lord else "",
        "md_gochar_house": md_p.get("house_from_moon") if md_p else None,
        "md_gochar_result": md_p.get("result", "") if md_p else "",
        "md_bav_bindus": md_p.get("bav_bindus") if md_p else None,
        "ad_gochar_house": ad_p.get("house_from_moon") if ad_p else None,
        "ad_gochar_result": ad_p.get("result", "") if ad_p else "",
        "ad_bav_bindus": ad_p.get("bav_bindus") if ad_p else None,
        "dasha_score": dasha_score,
        "gochar_score": gochar_score,
        "synergy_score": synergy_score,
        "quadrant": quadrant,
        "quadrant_label": q_lbl,
        "verdict_summary": v_sum,
        "md_transit_note": _note(md_lord, md_p, "Mahadasha", "মহাদশা", "महादशा"),
        "ad_transit_note": _note(ad_lord, ad_p, "Antardasha", "অন্তর্দশা", "अंतर्दशा"),
    }


def _fast_natal_for_gochar(payload: Any) -> Any:
    """Lightweight natal chart + Vimshottari grid (~3-4x faster than full 16-Varga calculate_kundli)."""
    from types import SimpleNamespace
    from app.schemas.astrology import KundliChartPlanet
    from app.services.astrology.house_utils import sidereal_houses
    from app.services.astrology.kundli_service import (
        DASHA_LORDS_ORDER,
        DASHA_YEARS,
        TOTAL_DASHA_YEARS,
        _add_calendar_years,
    )
    from app.services.astrology.timezone_resolver import resolve as resolve_timezone

    lat = payload.latitude if payload.latitude is not None else 22.5726
    lon = payload.longitude if payload.longitude is not None else 88.3639
    hour = payload.hour if getattr(payload, "hour", None) is not None else 12
    minute = getattr(payload, "minute", None) or 0
    second = getattr(payload, "second", None) or 0
    period = getattr(payload, "period", "PM") or "PM"

    hour_24 = hour
    if period == "PM" and hour_24 < 12:
        hour_24 += 12
    elif period == "AM" and hour_24 == 12:
        hour_24 = 0

    resolved = resolve_timezone(
        year=payload.year,
        month=payload.month,
        day=payload.day,
        hour=hour_24,
        minute=minute,
        second=second,
        latitude=lat,
        longitude=lon,
        zone_name=getattr(payload, "timezone_name", None),
        fallback_offset_hours=payload.timezone,
    )
    local_dec = hour_24 + minute / 60.0 + second / 3600.0
    moment = datetime(payload.year, payload.month, payload.day, tzinfo=UTC) + timedelta(
        hours=local_dec - resolved.offset_hours
    )
    birth_dt = datetime(payload.year, payload.month, payload.day, hour_24, minute, second)

    if HAS_SWISSEPH and swe is not None:
        jd_dob = swe.julday(
            moment.year,
            moment.month,
            moment.day,
            moment.hour + moment.minute / 60.0 + moment.second / 3600.0 + moment.microsecond / 3_600_000_000.0,
        )
        with _ayanamsa_guard(getattr(payload, "ayanamsa", "lahiri") or "lahiri"):
            _, ascmc = sidereal_houses(jd_dob, lat, lon, b"P")
            asc_lon = ascmc[0] % 360.0
            raw_lons: dict[str, tuple[float, bool]] = {}
            for p_name in TRANSIT_ORDER:
                p_lon, p_spd = _longitude(jd_dob, p_name)
                is_ret = True if p_name in ("Rahu", "Ketu") else (p_spd < 0)
                raw_lons[p_name] = (p_lon, is_ret)
    else:
        asc_lon = 141.5987
        raw_lons = {
            "Sun": (74.8089, False),
            "Moon": (222.4456, False),
            "Mercury": (87.7706, False),
            "Venus": (45.7097, False),
            "Mars": (100.0633, False),
            "Jupiter": (139.3228, False),
            "Saturn": (81.8119, False),
            "Rahu": (14.1911, True),
            "Ketu": (194.1911, True),
        }

    asc_sign_idx = int(asc_lon / 30.0) % 12
    asc_sign_num = asc_sign_idx + 1
    d9_asc_idx = int(asc_lon / (360.0 / 108.0)) % 12
    d1_planets: list[Any] = [
        SimpleNamespace(
            name="Asc",
            symbol="Asc",
            code="Asc",
            degree=int(asc_lon % 30.0),
            degree_in_sign=asc_lon % 30.0,
            full_longitude=asc_lon,
            sign_num=asc_sign_num,
            house_num=1,
            d9_sign_num=d9_asc_idx + 1,
            d9_house_num=1,
            is_retrograde=False,
        )
    ]
    for p_name in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu"):
        p_lon, is_ret = raw_lons[p_name]
        s_idx = int(p_lon / 30.0) % 12
        deg_in_s = p_lon % 30.0
        nav_idx = int(p_lon / (360.0 / 108.0)) % 12
        code, sym = PLANET_SHORT_CODES[p_name]
        d1_planets.append(
            SimpleNamespace(
                name=p_name,
                symbol=sym,
                code=code,
                degree=int(deg_in_s),
                degree_in_sign=deg_in_s,
                full_longitude=p_lon,
                sign_num=s_idx + 1,
                house_num=((s_idx - asc_sign_idx) % 12) + 1,
                d9_sign_num=nav_idx + 1,
                d9_house_num=((nav_idx - d9_asc_idx) % 12) + 1,
                is_retrograde=is_ret,
            )
        )

    moon_lon = raw_lons["Moon"][0]
    moon_sign_num = (int(moon_lon / 30.0) % 12) + 1
    nak_span = 360.0 / 27.0
    rem_fraction = 1.0 - ((moon_lon % nak_span) / nak_span)
    birth_md_lord = _NAKSHATRAS[int(moon_lon // nak_span) % 27][3]
    start_lord_idx = DASHA_LORDS_ORDER.index(birth_md_lord)
    birth_md_days = DASHA_YEARS[birth_md_lord] * 365.25
    md_true_start = birth_dt - timedelta(days=(1.0 - rem_fraction) * birth_md_days)
    md_end = birth_dt + timedelta(days=rem_fraction * birth_md_days)

    def _antars(md_l: str, m_start: datetime, m_end: datetime) -> list[dict[str, str]]:
        md_y = DASHA_YEARS[md_l]
        ad_idx = DASHA_LORDS_ORDER.index(md_l)
        cur = m_start
        rows: list[dict[str, str]] = []
        for j in range(9):
            ad_l = DASHA_LORDS_ORDER[(ad_idx + j) % 9]
            ad_days = md_y * DASHA_YEARS[ad_l] * 365.25 / TOTAL_DASHA_YEARS
            ad_end = m_end if j == 8 else cur + timedelta(days=ad_days)
            if ad_end <= birth_dt:
                rows.append({"lord": ad_l, "start_date": "-", "end_date": "-"})
            else:
                rows.append({"lord": ad_l, "start_date": cur.strftime("%d-%m-%Y"), "end_date": ad_end.strftime("%d-%m-%Y")})
            cur = ad_end
        return rows

    dashas_grid: list[dict[str, Any]] = [
        {"lord": birth_md_lord, "start_date": birth_dt.strftime("%d-%m-%Y"), "end_date": md_end.strftime("%d-%m-%Y"), "antardashas": _antars(birth_md_lord, md_true_start, md_end)}
    ]
    prev_end = md_end
    for i in range(1, 9):
        ml = DASHA_LORDS_ORDER[(start_lord_idx + i) % 9]
        ms = prev_end
        me = _add_calendar_years(ms, DASHA_YEARS[ml])
        dashas_grid.append({"lord": ml, "start_date": ms.strftime("%d-%m-%Y"), "end_date": me.strftime("%d-%m-%Y"), "antardashas": _antars(ml, ms, me)})
        prev_end = me

    return SimpleNamespace(
        d1_asc_sign=asc_sign_num,
        moon_chart_asc_sign=moon_sign_num,
        d1_planets=d1_planets,
        personal_details=SimpleNamespace(timezone_name=resolved.zone_name),
        dashas_grid=dashas_grid,
        current_dasha=None,
    )


def calculate_gochar_report(payload: Any) -> Any:
    """Computes complete live Gochar (Planetary Transit) report aligned with natal Kundli."""
    from app.schemas.astrology import (
        GocharBavRow,
        GocharBnnEventWindow,
        GocharBnnInsightItem,
        GocharCalculateResponse,
        GocharDashaSynergyInfo,
        GocharEventTriggerItem,
        GocharIngressItem,
        GocharKakshyaScheduleItem,
        GocharLagnaOverlayItem,
        GocharMedicalWatchItem,
        GocharNakshatraIngressItem,
        GocharPlanetItem,
        GocharRemedyItem,
        GocharRetrogradeStationItem,
        GocharSaturnPeriodPhase,
        GocharSaturnPeriodSpan,
        GocharSaturnStatus,
        GocharTaraBalaInfo,
        GocharYearlyTimelineItem,
        KundliChartPlanet,
    )
    from app.services.astrology.ephemeris import swe as _swe
    from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER, calculate_daily_tara_bala
    from app.services.astrology.bnn_transit import BirthChart, guidance_cards
    from app.services.astrology.siddh_sutras import evaluate_lagna_gochar_overlays
    from app.services.astrology.vedic_advanced_charts import calculate_prastara_and_shodhana

    lang = payload.language if getattr(payload, "language", "en") in ("en", "bn", "hi") else "en"
    natal = _fast_natal_for_gochar(payload)

    natal_asc_sign = natal.d1_asc_sign
    natal_moon_sign = next(
        (p.sign_num for p in natal.d1_planets if p.name == "Moon"),
        natal.moon_chart_asc_sign,
    )
    natal_signs: dict[str, int] = {"Asc": natal_asc_sign}
    natal_lons: dict[str, float] = {}
    natal_moon_lon: float | None = None
    natal_asc_lon = float((natal_asc_sign - 1) * 30.0)
    for p in natal.d1_planets:
        lon_val = getattr(p, "full_longitude", None)
        if lon_val is None:
            lon_val = float((p.sign_num - 1) * 30.0 + float(getattr(p, "degree_in_sign", 0.0) or 0.0))
        if p.name == "Asc":
            natal_asc_lon = float(lon_val)
        elif p.name in SEVEN:
            natal_signs[p.name] = p.sign_num
            natal_lons[p.name] = float(lon_val)
            if p.name == "Moon":
                natal_moon_lon = float(lon_val)

    prastara_data = calculate_prastara_and_shodhana(natal_lons, natal_asc_lon, lang=lang)
    bav_rows = [
        GocharBavRow(
            planet=r["planet"],
            planet_local=r["planet_local"],
            bindus=r["raw"],
            trikona=r["trikona"],
            ekadhipatya=r["ekadhipatya"],
            total_bindus=r["total_bindus"],
            shodhya_pinda=r["shodhya_pinda"],
        )
        for r in prastara_data.get("pinda", [])
    ]

    tz_fallback = getattr(natal.personal_details, "timezone_name", None) or "Asia/Kolkata"
    at_utc, display_tz = _resolve_transit_instant(payload, tz_fallback)

    chart = transit_chart(
        natal_asc_sign=natal_asc_sign,
        natal_moon_sign=natal_moon_sign,
        natal_signs=natal_signs,
        at=at_utc,
        ayanamsa=payload.ayanamsa,
        prastara=prastara_data.get("prastara"),
        natal_moon_lon=natal_moon_lon,
        lang=lang,
    )

    # Build chart-ready planet lists for Lagna Gochar & Chandra (Moon) Gochar Diamond Charts
    lagna_planets = [
        KundliChartPlanet(
            name="Asc",
            symbol="Asc",
            code="Asc",
            degree=0,
            sign_num=natal_asc_sign,
            house_num=1,
            d9_sign_num=natal_asc_sign,
            d9_house_num=1,
            is_retrograde=False,
        )
    ]
    moon_planets = [
        KundliChartPlanet(
            name="Asc",
            symbol="☽",
            code="Asc",
            degree=0,
            sign_num=natal_moon_sign,
            house_num=1,
            d9_sign_num=natal_moon_sign,
            d9_house_num=1,
            is_retrograde=False,
        )
    ]
    for e in chart["planets"]:
        code, sym = PLANET_SHORT_CODES[e["name"]]
        deg_int = max(0, min(29, int(e["degree_in_sign"])))
        lagna_planets.append(
            KundliChartPlanet(
                name=e["name"],
                symbol=sym,
                code=code,
                degree=deg_int,
                sign_num=e["sign_num"],
                house_num=e["house_from_lagna"],
                d9_sign_num=e["sign_num"],
                d9_house_num=e["house_from_lagna"],
                is_retrograde=e["is_retrograde"],
            )
        )
        moon_planets.append(
            KundliChartPlanet(
                name=e["name"],
                symbol=sym,
                code=code,
                degree=deg_int,
                sign_num=e["sign_num"],
                house_num=e["house_from_moon"],
                d9_sign_num=e["sign_num"],
                d9_house_num=e["house_from_moon"],
                is_retrograde=e["is_retrograde"],
            )
        )

    # Upcoming sign ingresses (with Murti Nirnaya)
    ingress_days = getattr(payload, "ingress_days", 180) or 180
    raw_ingresses = ingresses(
        at_utc,
        at_utc + timedelta(days=ingress_days),
        natal_asc_sign=natal_asc_sign,
        natal_moon_sign=natal_moon_sign,
        ayanamsa=payload.ayanamsa,
        lang=lang,
    )
    ingress_items = [
        GocharIngressItem(
            **{
                **{k: v for k, v in row.items() if k != "moon_sign_at_ingress"},
                "local_date": local_date(row["at"], display_tz),
            }
        )
        for row in raw_ingresses
    ]

    # Retrograde / Direct stations over the next 365 days
    raw_stations = retrograde_stations(
        at_utc,
        at_utc + timedelta(days=365),
        natal_asc_sign=natal_asc_sign,
        natal_moon_sign=natal_moon_sign,
        ayanamsa=payload.ayanamsa,
        display_tz=display_tz,
        lang=lang,
    )
    station_items = [GocharRetrogradeStationItem(**s) for s in raw_stations]

    # Scan ±11 years (22-year window) so active/nearby ~7.5-year Sade Sati
    # spans overlapping [at_utc - 2y, at_utc + 3y] never get truncated.
    disp_start = at_utc - timedelta(days=365 * 2)
    disp_end = at_utc + timedelta(days=365 * 3)
    raw_sat = saturn_periods(
        natal_moon_sign,
        at_utc - timedelta(days=365 * 11),
        at_utc + timedelta(days=365 * 11),
        ayanamsa=payload.ayanamsa,
        display_tz=display_tz,
        lang=lang,
    )

    def _overlaps_display(s: dict[str, Any]) -> bool:
        s_dt = datetime.fromisoformat(s["start"])
        e_dt = datetime.fromisoformat(s["end"])
        return e_dt >= disp_start and s_dt <= disp_end

    def _convert_spans(items: list[dict[str, Any]]) -> list[GocharSaturnPeriodSpan]:
        return [
            GocharSaturnPeriodSpan(
                start=s["start"],
                end=s["end"],
                start_local=local_date(s["start"], display_tz),
                end_local=local_date(s["end"], display_tz),
                starts_before_window=s["starts_before_window"],
                ends_after_window=s["ends_after_window"],
                phases=[GocharSaturnPeriodPhase(**ph) for ph in s["phases"]],
            )
            for s in items
            if _overlaps_display(s)
        ]

    sat_periods_out = {
        "sade_sati": _convert_spans(raw_sat["sade_sati"]),
        "kantaka_dhaiya": _convert_spans(raw_sat["kantaka_dhaiya"]),
        "ashtama_dhaiya": _convert_spans(raw_sat["ashtama_dhaiya"]),
    }

    birth_nak_idx: int | None = (
        int((natal_moon_lon % 360.0) / (360.0 / 27.0)) % 27
        if natal_moon_lon is not None
        else None
    )
    murti_map = _current_slow_murti_map(at_utc, natal_moon_sign, payload.ayanamsa)
    enriched_planets: list[dict[str, Any]] = []
    for p in chart["planets"]:
        m_en, m_bn, m_hi = murti_map.get(p["name"], ("", "", ""))
        t_lbl, t_ok = _planet_tara_name(float(p["longitude"]), birth_nak_idx, lang)
        enriched_planets.append({
            **p,
            "murti": m_en,
            "murti_bn": m_bn,
            "murti_hi": m_hi,
            "tara_name": t_lbl,
            "tara_auspicious": t_ok,
        })
    planet_items = [GocharPlanetItem(**p) for p in enriched_planets]
    fav_count = sum(1 for p in planet_items if p.result == "favourable")
    obs_count = sum(1 for p in planet_items if p.result == "obstructed")
    unfav_count = sum(1 for p in planet_items if p.result == "unfavourable")

    # Weighted transit score (0..100) using classical result + BPHS Ashtakavarga strength
    total_pts = 0.0
    max_pts = float(len(planet_items) * 10)
    for p in planet_items:
        base = 8.0 if p.result == "favourable" else (5.0 if p.result == "obstructed" else 2.5)
        if p.bav_bindus is not None:
            base = base * 0.65 + (p.bav_bindus / 8.0) * 10.0 * 0.35
        total_pts += base
    overall_score = max(15, min(98, int(round((total_pts / max_pts) * 100))))

    if overall_score >= 68:
        sum_en = "Strong & Supportive Planetary Gochar: Favorable transits dominate with constructive Ashtakavarga strength."
        sum_bn = "শুভ ও সহায়ক গ্রহ গোচর: জন্মরাশি ও অষ্টকবর্গের অনুকূল বিন্দু বর্তমানে সৃজনশীল ও উন্নতিমূলক ফল দিচ্ছে।"
        sum_hi = "शुभ एवं सहायक ग्रह गोचर: जन्म राशि व अष्टकवर्ग के अनुकूल बिंदु वर्तमान में प्रगतिशील परिणाम दे रहे हैं।"
    elif overall_score >= 48:
        sum_en = "Balanced Gochar with Mixed Vedha: Combine steady effort with patience in obstructed houses."
        sum_bn = "মিশ্র গোচর প্রভাব: কিছু শুভ গ্রহে বেধ বা সতর্কতা থাকায় ধৈর্য ও পরিকল্পিত কর্মপন্থা শ্রেয়।"
        sum_hi = "मिश्रित गोचर प्रभाव: कुछ शुभ ग्रहों पर वेध होने से धैर्य और सुविचारित निर्णय लाभकारी रहेंगे।"
    else:
        sum_en = "Reflective & Karmic Gochar Phase: Prioritize discipline, prudence, and planetary balance."
        sum_bn = "সংযম ও সতর্কতার গোচর কাল: বড় ঝুঁকি এড়িয়ে নিয়মিত সাধনা ও শৃঙ্খলা বজায় রাখা শুভ।"
        sum_hi = "संयम एवं सतर्कता का गोचर काल: बड़े जोखिम से बचें और अनुशासन व शांति बनाए रखें।"

    # Tara Bala & Chandrashtama
    tara_obj: GocharTaraBalaInfo | None = None
    moon_transit = next((p for p in chart["planets"] if p["name"] == "Moon"), None)
    is_chandrashtama = bool(moon_transit and moon_transit.get("house_from_moon") == 8)
    if natal_moon_lon is not None and _swe is not None:
        birth_nak_idx = int((natal_moon_lon % 360.0) / (360.0 / 27.0)) % 27
        sidm_const = {
            "lahiri": _swe.SIDM_LAHIRI,
            "krishnamurti": _swe.SIDM_KRISHNAMURTI,
            "raman": _swe.SIDM_RAMAN,
            "bv_raman": _swe.SIDM_RAMAN,
            "yukteshwar": getattr(_swe, "SIDM_YUKTESHWAR", _swe.SIDM_KRISHNAMURTI),
            "suryasiddhanta": getattr(_swe, "SIDM_SURYASIDDHANTA", _swe.SIDM_KRISHNAMURTI),
            "true_pushya": _swe.SIDM_TRUE_PUSHYA,
        }.get((payload.ayanamsa or "lahiri").lower(), _swe.SIDM_LAHIRI)
        tb = calculate_daily_tara_bala(_swe, _jd(at_utc), birth_nak_idx, sidm_constant=sidm_const)
        b_meta = NAKSHATRAS_MASTER[birth_nak_idx]
        suf = "bn" if lang == "bn" else "hi" if lang == "hi" else "en"
        ch_note = (
            _tri_pick(
                lang,
                "Chandrashtama Active (Moon in 8th from Janma Rashi): avoid major commitments or risky travel today.",
                "চন্দ্রাষ্টম সক্রিয় (জন্মরাশি থেকে ৮ম ভাবে চন্দ্র): আজ নতুন চুক্তি, বিতর্ক বা ঝুঁকিপূর্ণ যাত্রা এড়িয়ে চলুন।",
                "चंद्राष्टम सक्रिय (जन्म राशि से 8वें भाव में चंद्र): आज बड़े समझौते, विवाद या जोखिम भरी यात्रा से बचें।",
            )
            if is_chandrashtama
            else ""
        )
        next_cs_start, next_cs_end = next_chandrashtama_window(
            at_utc, natal_moon_sign, payload.ayanamsa, display_tz
        )
        tara_obj = GocharTaraBalaInfo(
            birth_nakshatra_idx=birth_nak_idx,
            birth_nakshatra_name=b_meta[f"name_{suf}"],
            current_moon_nakshatra_idx=tb["current_moon_nakshatra_index"],
            current_moon_nakshatra_name=tb[f"current_moon_nakshatra_name_{suf}"],
            tara_step=tb["tara_step"],
            tara_name=tb[f"tara_name_{suf}"],
            is_auspicious=tb["is_auspicious"],
            status_label=tb[f"status_label_{suf}"],
            guidance=tb[f"guidance_{suf}"],
            chandrashtama=is_chandrashtama,
            chandrashtama_note=ch_note,
            next_chandrashtama_start=next_cs_start,
            next_chandrashtama_end=next_cs_end,
        )

    # Bhrigu Nandi Nadi transit overlays on natal Lagna-chart planets & event triggers
    transit_pos_map = {
        e["name"]: {
            "sign_num": e["sign_num"],
            "degree_in_sign": float(e.get("degree_in_sign", 0.0) or 0.0),
            "is_retrograde": bool(e.get("is_retrograde", False)),
        }
        for e in chart["planets"]
    }
    overlay_data = evaluate_lagna_gochar_overlays(
        d1_planets=natal.d1_planets,
        transit_positions=transit_pos_map,
        gender=payload.gender,
        language=lang,
    )
    lagna_overlays = [GocharLagnaOverlayItem(**ov) for ov in overlay_data["primary_overlays"]]
    event_triggers = [GocharEventTriggerItem(**ev) for ev in overlay_data["event_triggers"]]

    med_raw, rem_raw = _evaluate_gochar_medical_and_remedies(
        planets=chart["planets"],
        saturn_status_obj=chart["saturn_status"],
        chandrashtama=is_chandrashtama,
        natal_moon_sign=natal_moon_sign,
        natal_signs=natal_signs,
        gender=payload.gender,
        lang=lang,
    )
    medical_watches = [GocharMedicalWatchItem(**m) for m in med_raw]
    remedies = [GocharRemedyItem(**r) for r in rem_raw]

    # Nakshatra ingresses (next ~60 days), 8-slot Kakshya schedule, Dasha x Gochar Synergy & BNN Insights
    raw_nak_ing = nakshatra_ingresses(
        at_utc,
        at_utc + timedelta(days=60),
        birth_nak_idx=birth_nak_idx,
        ayanamsa=payload.ayanamsa,
        display_tz=display_tz,
        lang=lang,
    )
    nak_ingress_items = [GocharNakshatraIngressItem(**n) for n in raw_nak_ing]
    kakshya_items = [
        GocharKakshyaScheduleItem(**k)
        for k in _build_kakshya_schedule(chart["planets"], prastara_data.get("prastara") or {}, lang)
    ]

    # 5-year BNN + Parashari Double-Transit Year-by-Year Life-Event Timeline
    natal_dashas_raw = [
        d.model_dump() if hasattr(d, "model_dump") else dict(d)
        for d in (getattr(natal, "dashas_grid", None) or [])
    ]
    try:
        bnn_5y = bnn_5year_event_timeline(
            at_utc,
            natal_asc_sign=natal_asc_sign,
            d1_planets=natal.d1_planets,
            dashas_grid=natal_dashas_raw,
            gender=payload.gender,
            language=lang,
            years=5,
            ayanamsa=payload.ayanamsa,
            display_tz=display_tz,
        )
    except Exception as exc:
        logger.warning("bnn_5year_event_timeline failed: %s", exc)
        bnn_5y = {"event_windows": [], "yearly_timeline": []}

    bnn_event_windows = [GocharBnnEventWindow(**w) for w in bnn_5y["event_windows"]]
    bnn_yearly_timeline = [GocharYearlyTimelineItem(**y) for y in bnn_5y["yearly_timeline"]]

    synergy_raw = _build_dasha_gochar_synergy(
        at_utc, natal, natal_dashas_raw, chart["planets"], overall_score, lang
    )
    synergy_obj = GocharDashaSynergyInfo(**synergy_raw) if synergy_raw else None
    bnn_insight_items = [
        GocharBnnInsightItem(**bi)
        for bi in guidance_cards(BirthChart(natal.d1_planets, payload.gender, natal_asc_sign), transit_pos_map, lang)
    ]

    return GocharCalculateResponse(
        at=chart["at"],
        local_at=local_date(chart["at"], display_tz),
        timezone_name=display_tz,
        ayanamsa=payload.ayanamsa,
        natal_asc_sign=natal_asc_sign,
        natal_asc_name=SIGNS_EN[natal_asc_sign - 1],
        natal_asc_name_bn=SIGNS_BN[natal_asc_sign - 1],
        natal_asc_name_hi=SIGNS_HI[natal_asc_sign - 1],
        natal_moon_sign=natal_moon_sign,
        natal_moon_name=SIGNS_EN[natal_moon_sign - 1],
        natal_moon_name_bn=SIGNS_BN[natal_moon_sign - 1],
        natal_moon_name_hi=SIGNS_HI[natal_moon_sign - 1],
        planets=planet_items,
        gochar_lagna_planets=lagna_planets,
        gochar_moon_planets=moon_planets,
        sarvashtakavarga=chart["sarvashtakavarga"] or [],
        sav_trikona=prastara_data.get("sav_trikona", []),
        sav_ekadhipatya=prastara_data.get("sav_ekadhipatya", []),
        total_shodhya_pinda=int(prastara_data.get("total_shodhya_pinda", 0) or 0),
        bav_table=bav_rows,
        saturn_status=GocharSaturnStatus(**chart["saturn_status"]),
        saturn_periods=sat_periods_out,
        ingresses=ingress_items,
        nakshatra_ingresses=nak_ingress_items,
        retrograde_stations=station_items,
        kakshya_schedule=kakshya_items,
        tara_bala=tara_obj,
        dasha_gochar_synergy=synergy_obj,
        bnn_insights=bnn_insight_items,
        lagna_overlays=lagna_overlays,
        event_triggers=event_triggers,
        medical_watches=medical_watches,
        remedies=remedies,
        bnn_event_windows=bnn_event_windows,
        bnn_yearly_timeline=bnn_yearly_timeline,
        favourable_count=fav_count,
        obstructed_count=obs_count,
        unfavourable_count=unfav_count,
        overall_score=overall_score,
        summary_en=sum_en,
        summary_bn=sum_bn,
        summary_hi=sum_hi,
    )


_NAKSHATRAS: list[tuple[str, str, str, str]] = [
    ("Ashwini", "অশ্বিনী", "अश्विनी", "Ketu"),
    ("Bharani", "ভরণী", "भरणी", "Venus"),
    ("Krittika", "কৃত্তিকা", "कृत्तिका", "Sun"),
    ("Rohini", "রোহিণী", "रोहिणी", "Moon"),
    ("Mrigashira", "মৃগশিরা", "मृगशिरा", "Mars"),
    ("Ardra", "আর্দ্রা", "आर्द्रा", "Rahu"),
    ("Punarvasu", "পুনর্বসু", "पुनर्वसु", "Jupiter"),
    ("Pushya", "পুষ্যা", "पुष्य", "Saturn"),
    ("Ashlesha", "অশ্লেষা", "आश्लेषा", "Mercury"),
    ("Magha", "মঘা", "मघा", "Ketu"),
    ("Purva Phalguni", "পূর্বফল্গুনী", "पूर्व फाल्गुनी", "Venus"),
    ("Uttara Phalguni", "উত্তরফল্গুনী", "उत्तर फाल्गुनी", "Sun"),
    ("Hasta", "হস্তা", "हस्त", "Moon"),
    ("Chitra", "চিত্রা", "चित्रा", "Mars"),
    ("Swati", "স্বাতী", "स्वाति", "Rahu"),
    ("Vishakha", "বিশাখা", "विशाखा", "Jupiter"),
    ("Anuradha", "অনুরাধা", "अनुराधा", "Saturn"),
    ("Jyeshtha", "জ্যেষ্ঠা", "ज्येष्ठा", "Mercury"),
    ("Mula", "মূলা", "मूल", "Ketu"),
    ("Purva Ashadha", "পূর্বাষাঢ়া", "पूर्वाषाढ़ा", "Venus"),
    ("Uttara Ashadha", "উত্তরাষাঢ়া", "उत्तराषाढ़ा", "Sun"),
    ("Shravana", "শ্রবণা", "श्रवण", "Moon"),
    ("Dhanishta", "ধনিষ্ঠা", "धनिष्ठा", "Mars"),
    ("Shatabhisha", "শতভিষা", "शतभिषा", "Rahu"),
    ("Purva Bhadrapada", "পূর্বভাদ্রপদ", "पूर्वभाद्रपद", "Jupiter"),
    ("Uttara Bhadrapada", "উত্তরভাদ্রপদ", "उत्तरभाद्रपद", "Saturn"),
    ("Revati", "রেবতী", "रेवती", "Mercury"),
]


def _format_dms(deg: float) -> str:
    d = int(deg)
    rem_m = (deg - d) * 60.0
    m = int(rem_m)
    s = int(round((rem_m - m) * 60.0))
    if s >= 60:
        s -= 60
        m += 1
    if m >= 60:
        m -= 60
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""


def _nakshatra_from_lon(lon: float) -> tuple[str, str, str, int, str]:
    span = 360.0 / 27.0
    idx = int(lon // span) % 27
    pada = int((lon % span) // (span / 4.0)) + 1
    en, bn, hi, lord = _NAKSHATRAS[idx]
    return en, bn, hi, pada, lord


def calculate_live_gochar(
    *,
    transit_date: str | None = None,
    transit_time: str | None = None,
    timezone_name: str = "Asia/Kolkata",
    ayanamsa: str = "lahiri",
    rashi: int | None = None,
    ingress_days: int = 180,
    language: str = "en",
    birth_nakshatra: int | None = None,
) -> Any:
    """Computes live NASA JPL ephemeris Gochar positions, exact DMS, Nakshatra/Pada,
    and optional Rashi-relative Phaladeepika transit results, Sade Sati, Murti, Stations & Remedies.
    """
    from app.schemas.astrology import (
        GocharNakshatraIngressItem,
        GocharRemedyItem,
        GocharRetrogradeStationItem,
        GocharSaturnPeriodPhase,
        GocharSaturnPeriodSpan,
        GocharSaturnStatus,
        GocharTaraBalaInfo,
        KundliChartPlanet,
        LiveGocharIngressItem,
        LiveGocharPlanetItem,
        LiveGocharResponse,
    )
    from app.services.astrology.ephemeris import swe as _swe
    from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER, calculate_daily_tara_bala

    lang = language if language in ("en", "bn", "hi") else "en"
    try:
        tz = ZoneInfo(timezone_name)
        tz_name = timezone_name
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
        tz_name = "Asia/Kolkata"

    now_local = datetime.now(tz)
    target_date = now_local.date()
    if transit_date:
        with contextlib.suppress(ValueError):
            target_date = datetime.strptime(transit_date.strip(), "%Y-%m-%d").date()

    target_time = now_local.time().replace(microsecond=0)
    if transit_time:
        for fmt in ("%H:%M:%S", "%H:%M"):
            try:
                target_time = datetime.strptime(transit_time.strip(), fmt).time()
                break
            except ValueError:
                continue

    local_dt = datetime.combine(target_date, target_time, tzinfo=tz)
    at_utc = local_dt.astimezone(UTC)

    pos = positions_at(at_utc, ayanamsa=ayanamsa)
    ref_rashi = rashi if rashi is not None and 1 <= rashi <= 12 else None

    chart_data = (
        transit_chart(
            natal_asc_sign=ref_rashi,
            natal_moon_sign=ref_rashi,
            natal_signs={},
            at=at_utc,
            ayanamsa=ayanamsa,
            lang=lang,
        )
        if ref_rashi is not None
        else None
    )
    by_name = {e["name"]: e for e in chart_data["planets"]} if chart_data else {}

    chart_asc = ref_rashi or 1
    chart_planets: list[KundliChartPlanet] = [
        KundliChartPlanet(
            name="Asc",
            symbol="☽" if ref_rashi else "Asc",
            code="Asc",
            degree=0,
            sign_num=chart_asc,
            house_num=1,
            d9_sign_num=chart_asc,
            d9_house_num=1,
            is_retrograde=False,
        )
    ]

    murti_live = _current_slow_murti_map(at_utc, ref_rashi, ayanamsa)
    live_birth_nak = birth_nakshatra if (birth_nakshatra is not None and 0 <= birth_nakshatra <= 26) else None

    planet_items: list[LiveGocharPlanetItem] = []
    for p_name in TRANSIT_ORDER:
        info = pos[p_name]
        s_idx = info["sign_num"] - 1
        deg_in_sign = info["longitude"] % 30.0
        nak_en, nak_bn, nak_hi, pada, lord = _nakshatra_from_lon(info["longitude"])
        k_en, k_bn, k_hi, _ = _kakshya_info(p_name, info["sign_num"], deg_in_sign)
        en_name, bn_name, hi_name = PLANET_NAMES[p_name]
        l_en, l_bn, l_hi = PLANET_NAMES[lord]
        c_entry = by_name.get(p_name)
        m_en, m_bn, m_hi = murti_live.get(p_name, ("", "", ""))
        t_lbl, t_ok = _planet_tara_name(float(info["longitude"]), live_birth_nak, lang)

        planet_items.append(
            LiveGocharPlanetItem(
                name=en_name,
                name_bn=bn_name,
                name_hi=hi_name,
                longitude=info["longitude"],
                sign_num=info["sign_num"],
                degree_in_sign=info["degree_in_sign"],
                dms_in_sign=_format_dms(deg_in_sign),
                speed_deg_per_day=info["speed_deg_per_day"],
                is_retrograde=info["is_retrograde"],
                is_combust=bool(info.get("is_combust", False)),
                sun_distance_deg=info.get("sun_distance_deg"),
                dignity=str(info.get("dignity", "")),
                dignity_bn=str(info.get("dignity_bn", "")),
                dignity_hi=str(info.get("dignity_hi", "")),
                kakshya_lord=k_en,
                kakshya_lord_bn=k_bn,
                kakshya_lord_hi=k_hi,
                murti=m_en,
                murti_bn=m_bn,
                murti_hi=m_hi,
                tara_name=t_lbl,
                tara_auspicious=t_ok,
                sign=SIGNS_EN[s_idx],
                sign_bn=SIGNS_BN[s_idx],
                sign_hi=SIGNS_HI[s_idx],
                nakshatra=nak_en,
                nakshatra_bn=nak_bn,
                nakshatra_hi=nak_hi,
                nakshatra_pada=pada,
                nakshatra_lord=l_en,
                nakshatra_lord_bn=l_bn,
                nakshatra_lord_hi=l_hi,
                house_from_rashi=c_entry["house_from_moon"] if c_entry else None,
                result=c_entry["result"] if c_entry else None,
                vedha_by=c_entry["vedha_by"] if c_entry else [],
                vedha_by_local=c_entry.get("vedha_by_local", []) if c_entry else [],
                effect_en=c_entry["effect_en"] if c_entry else None,
                effect_bn=c_entry["effect_bn"] if c_entry else None,
                effect_hi=c_entry["effect_hi"] if c_entry else None,
            )
        )

        code, sym = PLANET_SHORT_CODES[p_name]
        house_num = _house(chart_asc, info["sign_num"])
        chart_planets.append(
            KundliChartPlanet(
                name=p_name,
                symbol=sym,
                code=code,
                degree=max(0, min(29, int(info["degree_in_sign"]))),
                sign_num=info["sign_num"],
                house_num=house_num,
                d9_sign_num=info["sign_num"],
                d9_house_num=house_num,
                is_retrograde=info["is_retrograde"],
            )
        )

    raw_ingresses = ingresses(
        at_utc,
        at_utc + timedelta(days=max(30, min(365, ingress_days))),
        natal_asc_sign=chart_asc,
        natal_moon_sign=chart_asc,
        ayanamsa=ayanamsa,
        lang=lang,
    )
    ingress_items: list[LiveGocharIngressItem] = []
    for ing in raw_ingresses:
        ing_dt = datetime.fromisoformat(ing["at"]).astimezone(tz)
        p_en, p_bn, p_hi = PLANET_NAMES[ing["planet"]]
        to_idx = ing["to_sign"] - 1
        ingress_items.append(
            LiveGocharIngressItem(
                planet=p_en,
                planet_bn=p_bn,
                planet_hi=p_hi,
                at=ing["at"],
                local_date=ing_dt.strftime("%Y-%m-%d"),
                local_time=ing_dt.strftime("%H:%M"),
                from_sign=ing["from_sign"],
                to_sign=ing["to_sign"],
                to_sign_name=SIGNS_EN[to_idx],
                to_sign_bn=SIGNS_BN[to_idx],
                to_sign_hi=SIGNS_HI[to_idx],
                is_retrograde=ing["is_retrograde"],
                house_from_rashi=ing["house_from_moon"] if ref_rashi else None,
                favourable=ing["favourable"] if ref_rashi else None,
                murti=ing.get("murti", "") if ref_rashi else "",
                murti_bn=ing.get("murti_bn", "") if ref_rashi else "",
                murti_hi=ing.get("murti_hi", "") if ref_rashi else "",
            )
        )

    raw_stations = retrograde_stations(
        at_utc,
        at_utc + timedelta(days=365),
        natal_asc_sign=ref_rashi,
        natal_moon_sign=ref_rashi,
        ayanamsa=ayanamsa,
        display_tz=tz_name,
        lang=lang,
    )
    station_items = [GocharRetrogradeStationItem(**s) for s in raw_stations]

    sat_status_obj = (
        GocharSaturnStatus(**chart_data["saturn_status"])
        if chart_data
        else None
    )

    sat_periods_out: dict[str, list[GocharSaturnPeriodSpan]] = {}
    if ref_rashi is not None:
        disp_start = at_utc - timedelta(days=365 * 2)
        disp_end = at_utc + timedelta(days=365 * 3)
        raw_sat = saturn_periods(
            ref_rashi,
            at_utc - timedelta(days=365 * 11),
            at_utc + timedelta(days=365 * 11),
            ayanamsa=ayanamsa,
            display_tz=tz_name,
            lang=lang,
        )

        def _conv(items: list[dict[str, Any]]) -> list[GocharSaturnPeriodSpan]:
            out_sp: list[GocharSaturnPeriodSpan] = []
            for s in items:
                s_dt = datetime.fromisoformat(s["start"])
                e_dt = datetime.fromisoformat(s["end"])
                if e_dt < disp_start or s_dt > disp_end:
                    continue
                out_sp.append(
                    GocharSaturnPeriodSpan(
                        start=s["start"],
                        end=s["end"],
                        start_local=local_date(s["start"], tz_name),
                        end_local=local_date(s["end"], tz_name),
                        starts_before_window=s["starts_before_window"],
                        ends_after_window=s["ends_after_window"],
                        phases=[GocharSaturnPeriodPhase(**ph) for ph in s["phases"]],
                    )
                )
            return out_sp

        sat_periods_out = {
            "sade_sati": _conv(raw_sat["sade_sati"]),
            "kantaka_dhaiya": _conv(raw_sat["kantaka_dhaiya"]),
            "ashtama_dhaiya": _conv(raw_sat["ashtama_dhaiya"]),
        }

    moon_h = by_name["Moon"]["house_from_moon"] if "Moon" in by_name else None
    is_chandrashtama = bool(ref_rashi and moon_h == 8)
    ch_note = (
        _tri_pick(
            lang,
            "Chandrashtama Active (Transit Moon in 8th from your Janma Rashi): stay calm and avoid big risks today.",
            "চন্দ্রাষ্টম সক্রিয় (আপনার জন্মরাশি থেকে ৮ম ভাবে চন্দ্র): আজ ধৈর্য ধরুন ও বড় ঝুঁকি এড়িয়ে চলুন।",
            "चंद्राष्टम सक्रिय (आपकी जन्म राशि से 8वें भाव में चंद्र): आज शांत रहें और बड़े जोखिम से बचें।",
        )
        if is_chandrashtama
        else ""
    )

    next_cs_start, next_cs_end = next_chandrashtama_window(
        at_utc, ref_rashi, ayanamsa, tz_name
    )

    tara_obj: GocharTaraBalaInfo | None = None
    if birth_nakshatra is not None and 0 <= birth_nakshatra <= 26 and _swe is not None:
        sidm_const = {
            "lahiri": _swe.SIDM_LAHIRI,
            "krishnamurti": _swe.SIDM_KRISHNAMURTI,
            "raman": _swe.SIDM_RAMAN,
            "bv_raman": _swe.SIDM_RAMAN,
            "yukteshwar": getattr(_swe, "SIDM_YUKTESHWAR", _swe.SIDM_KRISHNAMURTI),
            "suryasiddhanta": getattr(_swe, "SIDM_SURYASIDDHANTA", _swe.SIDM_KRISHNAMURTI),
            "true_pushya": _swe.SIDM_TRUE_PUSHYA,
        }.get((ayanamsa or "lahiri").lower(), _swe.SIDM_LAHIRI)
        tb = calculate_daily_tara_bala(_swe, _jd(at_utc), birth_nakshatra, sidm_constant=sidm_const)
        b_meta = NAKSHATRAS_MASTER[birth_nakshatra]
        suf = "bn" if lang == "bn" else "hi" if lang == "hi" else "en"
        tara_obj = GocharTaraBalaInfo(
            birth_nakshatra_idx=birth_nakshatra,
            birth_nakshatra_name=b_meta[f"name_{suf}"],
            current_moon_nakshatra_idx=tb["current_moon_nakshatra_index"],
            current_moon_nakshatra_name=tb[f"current_moon_nakshatra_name_{suf}"],
            tara_step=tb["tara_step"],
            tara_name=tb[f"tara_name_{suf}"],
            is_auspicious=tb["is_auspicious"],
            status_label=tb[f"status_label_{suf}"],
            guidance=tb[f"guidance_{suf}"],
            chandrashtama=is_chandrashtama,
            chandrashtama_note=ch_note,
            next_chandrashtama_start=next_cs_start,
            next_chandrashtama_end=next_cs_end,
        )

    raw_live_nak = nakshatra_ingresses(
        at_utc,
        at_utc + timedelta(days=60),
        birth_nak_idx=live_birth_nak,
        ayanamsa=ayanamsa,
        display_tz=tz_name,
        lang=lang,
    )
    live_nak_items = [GocharNakshatraIngressItem(**n) for n in raw_live_nak]

    remedies_out: list[GocharRemedyItem] = []
    if ref_rashi is not None and chart_data:
        _, rem_raw = _evaluate_gochar_medical_and_remedies(
            planets=chart_data["planets"],
            saturn_status_obj=chart_data["saturn_status"],
            chandrashtama=is_chandrashtama,
            natal_moon_sign=ref_rashi,
            lang=lang,
        )
        remedies_out = [GocharRemedyItem(**r) for r in rem_raw]

    return LiveGocharResponse(
        at=at_utc.isoformat(),
        local_at=local_dt.strftime("%Y-%m-%d %H:%M"),
        local_time=local_dt.strftime("%H:%M:%S"),
        timezone_name=tz_name,
        ayanamsa=ayanamsa,
        rashi=ref_rashi,
        rashi_name=SIGNS_EN[ref_rashi - 1] if ref_rashi else None,
        rashi_name_bn=SIGNS_BN[ref_rashi - 1] if ref_rashi else None,
        rashi_name_hi=SIGNS_HI[ref_rashi - 1] if ref_rashi else None,
        planets=planet_items,
        chart_planets=chart_planets,
        saturn_status=sat_status_obj,
        saturn_periods=sat_periods_out,
        ingresses=ingress_items,
        nakshatra_ingresses=live_nak_items,
        retrograde_stations=station_items,
        tara_bala=tara_obj,
        remedies=remedies_out,
        chandrashtama=is_chandrashtama,
        chandrashtama_note=ch_note,
        next_chandrashtama_start=next_cs_start,
        next_chandrashtama_end=next_cs_end,
    )
