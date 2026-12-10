"""Gochar (planetary transit) engine.

Everything here is computed from the Swiss Ephemeris with the same settings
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
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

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
        raise RuntimeError("Swiss Ephemeris is not available on this server.")


def _set_ayanamsa(ayanamsa: str) -> None:
    code = (ayanamsa or "lahiri").lower()
    mode = {
        "lahiri": swe.SIDM_LAHIRI,
        "krishnamurti": swe.SIDM_KRISHNAMURTI,
        "raman": swe.SIDM_RAMAN,
        "bv_raman": swe.SIDM_RAMAN,
        "yukteshwar": getattr(swe, "SIDM_YUKTESHWAR", swe.SIDM_KRISHNAMURTI),
        "suryasiddhanta": getattr(swe, "SIDM_SURYASIDDHANTA", swe.SIDM_KRISHNAMURTI),
        # True Pushya requires external Swiss Ephemeris .se1 files in Moshier builds; fall back cleanly to Lahiri
        "true_pushya": swe.SIDM_LAHIRI,
    }.get(code, swe.SIDM_LAHIRI)
    swe.set_sid_mode(mode)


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
    _require()
    _set_ayanamsa(ayanamsa)
    jd = _jd(dt)
    out: dict[str, dict[str, Any]] = {}
    for p in TRANSIT_ORDER:
        lon, speed = _longitude(jd, p)
        out[p] = {
            "longitude": round(lon, 4),
            "sign_num": int(lon // 30) + 1,
            "degree_in_sign": round(lon % 30, 2),
            "speed_deg_per_day": round(speed, 4),
            # the nodes always move backwards; only flag the real planets
            "is_retrograde": speed < 0 and p not in ("Rahu", "Ketu"),
        }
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
) -> dict[str, Any]:
    """The transit at `at` (default now) read against a birth chart."""
    at = at or datetime.now(UTC)
    pos = positions_at(at, ayanamsa)
    houses_from_moon = {p: _house(natal_moon_sign, d["sign_num"]) for p, d in pos.items()}
    av = ashtakavarga(natal_signs) if natal_signs and all(k in natal_signs for k in SEVEN + ["Asc"]) else None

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
        result = (
            "favourable" if hm in good_houses and not vedha_by
            else "obstructed" if hm in good_houses
            else "unfavourable"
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
        "saturn_status": saturn_status(natal_moon_sign, pos["Saturn"]["sign_num"]),
    }


def _describe(e: dict[str, Any]) -> dict[str, str]:
    p_en, p_bn, p_hi = PLANET_NAMES[e["name"]]
    h = e["house_from_moon"]
    t_en, t_bn, t_hi = HOUSE_THEMES[h]
    if e["result"] == "favourable":
        en = f"{p_en} in the {h}th from your Moon sign: favourable for {t_en}."
        bn = f"জন্মরাশি থেকে {h}ম ভাবে {p_bn}: {t_bn} বিষয়ে শুভ।"
        hi = f"जन्म राशि से {h}वें भाव में {p_hi}: {t_hi} के लिए शुभ।"
    elif e["result"] == "obstructed":
        by_en = ", ".join(e["vedha_by"])
        by_bn = ", ".join(PLANET_NAMES[q][1] for q in e["vedha_by"])
        by_hi = ", ".join(PLANET_NAMES[q][2] for q in e["vedha_by"])
        en = f"{p_en} in the {h}th from your Moon sign would help {t_en}, but {by_en} blocks it (Vedha)."
        bn = f"জন্মরাশি থেকে {h}ম ভাবে {p_bn} {t_bn} বিষয়ে শুভ হত, কিন্তু {by_bn}-এর বেধে ফল আটকে আছে।"
        hi = f"जन्म राशि से {h}वें भाव में {p_hi} {t_hi} के लिए शुभ होता, पर {by_hi} के वेध से फल रुका है।"
    else:
        en = f"{p_en} in the {h}th from your Moon sign: take care in matters of {t_en}."
        bn = f"জন্মরাশি থেকে {h}ম ভাবে {p_bn}: {t_bn} বিষয়ে সাবধান থাকুন।"
        hi = f"जन्म राशि से {h}वें भाव में {p_hi}: {t_hi} के विषय में सावधानी रखें।"
    if e.get("bav_bindus") is not None:
        b = e["bav_bindus"]
        en += f" Ashtakavarga: {b}/8 bindus ({e['strength']})."
        bn += f" অষ্টকবর্গ: {b}/৮ বিন্দু।"
        hi += f" अष्टकवर्ग: {b}/8 बिंदु।"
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


def saturn_status(natal_moon_sign: int, saturn_sign: int) -> dict[str, Any]:
    h = _house(natal_moon_sign, saturn_sign)
    code, en, bn, hi = SATURN_STATUS.get(
        h, ("free", "No Sade Sati or Dhaiya now", "এখন সাড়ে সাতি বা ঢাইয়া নেই", "अभी साढ़े साती या ढैया नहीं")
    )
    return {"code": code, "house_from_moon": h, "label_en": en, "label_bn": bn, "label_hi": hi}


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
    _require()
    _set_ayanamsa(ayanamsa)
    jd, jd_end = _jd(start), _jd(end)
    prev = _sign_on(jd, planet)
    out: list[dict[str, Any]] = []
    while jd < jd_end:
        nxt = min(jd + step_days, jd_end)
        s = _sign_on(nxt, planet)
        if s != prev:
            t = _refine(jd, nxt, planet, prev)
            speed = _longitude(t, planet)[1]
            out.append({
                "planet": planet,
                "at": _jd_to_dt(t),
                "from_sign": prev,
                "to_sign": s,
                "is_retrograde": speed < 0 and planet not in ("Rahu", "Ketu"),
            })
            prev = s
        jd = nxt
    return out


INGRESS_PLANETS = ["Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def ingresses(
    start: datetime, end: datetime, *, natal_asc_sign: int, natal_moon_sign: int,
    ayanamsa: str = "lahiri", planets: list[str] | None = None,
) -> list[dict[str, Any]]:
    """All sign changes in the window, in time order, with their houses."""
    rows: list[dict[str, Any]] = []
    for p in planets or INGRESS_PLANETS:
        for c in sign_changes(p, start, end, ayanamsa):
            s = c["to_sign"]
            hm = _house(natal_moon_sign, s)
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
            })
    rows.sort(key=lambda r: r["at"])
    return rows


# --------------------------------------------------------- Saturn periods


def saturn_periods(
    natal_moon_sign: int, start: datetime, end: datetime, ayanamsa: str = "lahiri"
) -> dict[str, list[dict[str, Any]]]:
    """Sade Sati and Dhaiya spans between `start` and `end`, with real dates.

    Saturn can retrograde back for a few months; a span is counted from its
    first entry to its final exit, which is how almanacs give it.
    """
    _require()
    _set_ayanamsa(ayanamsa)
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
            res.append({
                "start": s["_start"].isoformat(),
                "end": s["_end"].isoformat(),
                "starts_before_window": s["_start"] <= start,
                "ends_after_window": s["_end"] >= end,
                "phases": [
                    {"house_from_moon": h, "sign": SIGNS_EN[((natal_moon_sign - 1) + h - 1) % 12],
                     "start": a.isoformat(), "end": b.isoformat()}
                    for h, a, b in s["_parts"]
                ],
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


def calculate_gochar_report(payload: Any) -> Any:
    """Computes complete live Gochar (Planetary Transit) report aligned with natal Kundli."""
    from app.schemas.astrology import (
        GocharCalculateResponse,
        GocharEventTriggerItem,
        GocharIngressItem,
        GocharLagnaOverlayItem,
        GocharPlanetItem,
        GocharSaturnPeriodPhase,
        GocharSaturnPeriodSpan,
        GocharSaturnStatus,
        KundliCalculateRequest,
        KundliChartPlanet,
    )
    from app.services.astrology.kundli_service import calculate_kundli
    from app.services.astrology.siddh_sutras import evaluate_lagna_gochar_overlays

    kundli_req = KundliCalculateRequest(
        name=payload.name,
        gender=payload.gender,
        day=payload.day,
        month=payload.month,
        year=payload.year,
        hour=payload.hour,
        minute=payload.minute,
        second=payload.second,
        period=payload.period,
        place=payload.place,
        latitude=payload.latitude,
        longitude=payload.longitude,
        timezone=payload.timezone,
        timezone_name=payload.timezone_name,
        ayanamsa=payload.ayanamsa,
        house_system=payload.house_system,
        chart_style=payload.chart_style,
        language=payload.language,
    )
    natal = calculate_kundli(kundli_req)

    natal_asc_sign = natal.d1_asc_sign
    natal_moon_sign = next(
        (p.sign_num for p in natal.d1_planets if p.name == "Moon"),
        natal.moon_chart_asc_sign,
    )
    natal_signs: dict[str, int] = {"Asc": natal_asc_sign}
    for p in natal.d1_planets:
        if p.name in SEVEN:
            natal_signs[p.name] = p.sign_num

    tz_fallback = getattr(natal.personal_details, "timezone_name", None) or "Asia/Kolkata"
    at_utc, display_tz = _resolve_transit_instant(payload, tz_fallback)

    chart = transit_chart(
        natal_asc_sign=natal_asc_sign,
        natal_moon_sign=natal_moon_sign,
        natal_signs=natal_signs,
        at=at_utc,
        ayanamsa=payload.ayanamsa,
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
        deg_int = int(round(e["degree_in_sign"])) % 30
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

    # Upcoming sign ingresses
    ingress_days = getattr(payload, "ingress_days", 180) or 180
    raw_ingresses = ingresses(
        at_utc,
        at_utc + timedelta(days=ingress_days),
        natal_asc_sign=natal_asc_sign,
        natal_moon_sign=natal_moon_sign,
        ayanamsa=payload.ayanamsa,
    )
    ingress_items = [
        GocharIngressItem(
            **{
                **row,
                "local_date": local_date(row["at"], display_tz),
            }
        )
        for row in raw_ingresses
    ]

    # Scan ±11 years (22-year window) so active/nearby ~7.5-year Sade Sati
    # spans overlapping [at_utc - 2y, at_utc + 3y] never get truncated.
    disp_start = at_utc - timedelta(days=365 * 2)
    disp_end = at_utc + timedelta(days=365 * 3)
    raw_sat = saturn_periods(
        natal_moon_sign,
        at_utc - timedelta(days=365 * 11),
        at_utc + timedelta(days=365 * 11),
        ayanamsa=payload.ayanamsa,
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

    planet_items = [GocharPlanetItem(**p) for p in chart["planets"]]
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

    # Bhrigu Nandi Nadi transit overlays on natal Lagna-chart planets & event triggers
    transit_pos_map = {e["name"]: {"sign_num": e["sign_num"]} for e in chart["planets"]}
    overlay_data = evaluate_lagna_gochar_overlays(
        d1_planets=natal.d1_planets,
        transit_positions=transit_pos_map,
        gender=payload.gender,
        language=payload.language,
    )
    lagna_overlays = [GocharLagnaOverlayItem(**ov) for ov in overlay_data["all_overlays"]]
    event_triggers = [GocharEventTriggerItem(**ev) for ev in overlay_data["event_triggers"]]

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
        saturn_status=GocharSaturnStatus(**chart["saturn_status"]),
        saturn_periods=sat_periods_out,
        ingresses=ingress_items,
        lagna_overlays=lagna_overlays,
        event_triggers=event_triggers,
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
) -> Any:
    """Computes live Swiss Ephemeris Gochar positions, exact DMS, Nakshatra/Pada,
    and optional Rashi-relative Phaladeepika transit results & Sade Sati status.
    """
    from app.schemas.astrology import (
        GocharSaturnStatus,
        KundliChartPlanet,
        LiveGocharIngressItem,
        LiveGocharPlanetItem,
        LiveGocharResponse,
    )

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

    planet_items: list[LiveGocharPlanetItem] = []
    for p_name in TRANSIT_ORDER:
        info = pos[p_name]
        s_idx = info["sign_num"] - 1
        deg_in_sign = info["longitude"] % 30.0
        nak_en, nak_bn, nak_hi, pada, lord = _nakshatra_from_lon(info["longitude"])
        en_name, bn_name, hi_name = PLANET_NAMES[p_name]
        c_entry = by_name.get(p_name)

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
                sign=SIGNS_EN[s_idx],
                sign_bn=SIGNS_BN[s_idx],
                sign_hi=SIGNS_HI[s_idx],
                nakshatra=nak_en,
                nakshatra_bn=nak_bn,
                nakshatra_hi=nak_hi,
                nakshatra_pada=pada,
                nakshatra_lord=lord,
                house_from_rashi=c_entry["house_from_moon"] if c_entry else None,
                result=c_entry["result"] if c_entry else None,
                vedha_by=c_entry["vedha_by"] if c_entry else [],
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
                degree=int(round(info["degree_in_sign"])) % 30,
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
            )
        )

    sat_status_obj = (
        GocharSaturnStatus(**chart_data["saturn_status"])
        if chart_data
        else None
    )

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
        ingresses=ingress_items,
    )
