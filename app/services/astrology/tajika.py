"""Tajika Varshaphala (annual horoscope) core values, computed from the real solar return.

What is computed, and how (Tajika Neelakanthi as commonly taught):

* Varsha Pravesh: the moment the sidereal Sun returns to its natal longitude in
  the target year (same ayanamsa as the birth chart), and the Varsha Lagna at
  the birth place at that moment.
* Day or night return: the Sun is above the horizon when it lies in the half of
  the zodiac from the Descendant to the Ascendant (houses 7-12).
* Muntha: natal Lagna sign advanced one sign per completed year of age. Its
  house is counted from the Varsha Lagna. Houses 1, 2, 3, 5, 9, 10, 11 are
  favourable; 4, 6, 7, 8, 12 are not.
* Punya Saham: by day Moon - Sun + Ascendant, by night Sun - Moon + Ascendant;
  one sign (30 deg) is added when the Ascendant does not fall between the
  subtracted and the added point (counted forward from the subtracted one).
* Five office-bearers (Pancha-adhikari): Janma Lagna lord, Varsha Lagna lord,
  Muntha lord, Tri-rashi pati and Dina-ratri pati (lord of the Sun's sign by day,
  of the Moon's sign by night).
* Year Lord (Varshesha): the strongest office-bearer that aspects the Varsha
  Lagna by a Tajika aspect (3/5/9/11 friendly, 1/4/7/10 inimical; 2/6/8/12 give
  none). Strength is Pancha-vargiya bala. If none aspects the Lagna, the
  office-bearer holding the most offices, then the strongest, is taken.
* Pancha-vargiya bala: Kshetra (30), Uccha (20), Hadda (15), Drekkana (10) and
  Navamsa (5); a division in the planet's own sign scores in full, a friend's
  3/4, a neutral's 1/2 and an enemy's 1/4 (natural friendship, BPHS). Uccha bala
  falls linearly from 20 at the deep exaltation point to 0 at debilitation. Hadda
  uses the Egyptian terms, Drekkana the Parashari (1-5-9) decans. The total is
  quartered to a scale of 20.

Schools differ on the friendship grading and the Hadda and Drekkana tables, so
the method is returned with the result and printed with it.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.services.astrology.house_utils import sidereal_houses
from app.services.astrology.calculator import HAS_SWISSEPH

try:  # pragma: no cover - exercised wherever pyswisseph is installed
    from app.services.astrology.ephemeris import swe
except ImportError:  # pragma: no cover
    swe = None

SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]
SIGN_LORDS = [
    "Mars",
    "Venus",
    "Mercury",
    "Moon",
    "Sun",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Saturn",
    "Jupiter",
]
SEVEN = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")

# BPHS natural friendship.
FRIENDS: dict[str, tuple[set[str], set[str]]] = {
    "Sun": ({"Moon", "Mars", "Jupiter"}, {"Venus", "Saturn"}),
    "Moon": ({"Sun", "Mercury"}, set()),
    "Mars": ({"Sun", "Moon", "Jupiter"}, {"Mercury"}),
    "Mercury": ({"Sun", "Venus"}, {"Moon"}),
    "Jupiter": ({"Sun", "Moon", "Mars"}, {"Mercury", "Venus"}),
    "Venus": ({"Mercury", "Saturn"}, {"Sun", "Moon"}),
    "Saturn": ({"Mercury", "Venus"}, {"Sun", "Moon", "Mars"}),
}

# Deep exaltation longitudes (sidereal degrees).
EXALTATION = {
    "Sun": 10.0,
    "Moon": 33.0,
    "Mars": 298.0,
    "Mercury": 165.0,
    "Jupiter": 95.0,
    "Venus": 357.0,
    "Saturn": 200.0,
}

# Egyptian terms: (end degree, lord) for each sign.
HADDA: list[list[tuple[float, str]]] = [
    [(6, "Jupiter"), (12, "Venus"), (20, "Mercury"), (25, "Mars"), (30, "Saturn")],
    [(8, "Venus"), (14, "Mercury"), (22, "Jupiter"), (27, "Saturn"), (30, "Mars")],
    [(6, "Mercury"), (12, "Jupiter"), (17, "Venus"), (24, "Mars"), (30, "Saturn")],
    [(7, "Mars"), (13, "Venus"), (19, "Mercury"), (26, "Jupiter"), (30, "Saturn")],
    [(6, "Jupiter"), (11, "Venus"), (18, "Saturn"), (24, "Mercury"), (30, "Mars")],
    [(7, "Mercury"), (17, "Venus"), (21, "Jupiter"), (28, "Mars"), (30, "Saturn")],
    [(6, "Saturn"), (14, "Mercury"), (21, "Jupiter"), (28, "Venus"), (30, "Mars")],
    [(7, "Mars"), (11, "Venus"), (19, "Mercury"), (24, "Jupiter"), (30, "Saturn")],
    [(12, "Jupiter"), (17, "Venus"), (21, "Mercury"), (26, "Saturn"), (30, "Mars")],
    [(7, "Mercury"), (14, "Jupiter"), (22, "Venus"), (26, "Saturn"), (30, "Mars")],
    [(7, "Mercury"), (13, "Venus"), (20, "Jupiter"), (25, "Mars"), (30, "Saturn")],
    [(12, "Venus"), (16, "Jupiter"), (19, "Mercury"), (28, "Mars"), (30, "Saturn")],
]

# Tri-rashi pati by Varsha Lagna sign: (day, night).
TRI_RASHI_PATI: list[tuple[str, str]] = [
    ("Sun", "Jupiter"),
    ("Venus", "Moon"),
    ("Saturn", "Mercury"),
    ("Venus", "Mars"),
    ("Jupiter", "Sun"),
    ("Moon", "Venus"),
    ("Mercury", "Saturn"),
    ("Mars", "Venus"),
    ("Saturn", "Saturn"),
    ("Mars", "Mars"),
    ("Jupiter", "Jupiter"),
    ("Moon", "Moon"),
]

MUNTHA_GOOD_HOUSES = frozenset({1, 2, 3, 5, 9, 10, 11})
TAJIKA_FRIENDLY = frozenset({3, 5, 9, 11})
TAJIKA_INIMICAL = frozenset({1, 4, 7, 10})

RELATION_FACTOR = {"own": 1.0, "friend": 0.75, "neutral": 0.5, "enemy": 0.25}

AYANAMSA_MODES = {
    "lahiri": "SIDM_LAHIRI",
    "krishnamurti": "SIDM_KRISHNAMURTI",
    "bv_raman": "SIDM_RAMAN",
    "raman": "SIDM_RAMAN",
    "yukteshwar": "SIDM_YUKTESHWAR",
    "suryasiddhanta": "SIDM_SURYASIDDHANTA",
    "true_pushya": "SIDM_TRUE_PUSHYA",
}

METHOD_NOTE = (
    "Year Lord = strongest of the five office-bearers that aspects the Varsha Lagna "
    "(Tajika aspects 1/3/4/5/7/9/10/11). Strength = Pancha-vargiya bala graded by natural "
    "friendship (own 1, friend 3/4, neutral 1/2, enemy 1/4), Egyptian Hadda, Parashari Drekkana."
)


def sign_index(lon: float) -> int:
    return int((lon % 360.0) // 30) % 12


def format_lon(lon: float) -> str:
    lon %= 360.0
    deg_in = lon % 30.0
    d = int(deg_in)
    m = int(round((deg_in - d) * 60))
    if m == 60:
        d, m = d + 1, 0
    if d == 30:  # rounding reached the next sign
        return f"{SIGNS[(sign_index(lon) + 1) % 12]} 0° 00'"
    return f"{SIGNS[sign_index(lon)]} {d}° {m:02d}'"


def relation(planet: str, lord: str) -> str:
    if planet == lord:
        return "own"
    friends, enemies = FRIENDS[planet]
    if lord in friends:
        return "friend"
    if lord in enemies:
        return "enemy"
    return "neutral"


def hadda_lord(lon: float) -> str:
    deg = lon % 30.0
    for end, lord in HADDA[sign_index(lon)]:
        if deg < end:
            return lord
    return HADDA[sign_index(lon)][-1][1]


def drekkana_lord(lon: float) -> str:
    part = int((lon % 30.0) // 10)  # 0, 1, 2 -> same sign, 5th, 9th
    return SIGN_LORDS[(sign_index(lon) + 4 * part) % 12]


def navamsa_lord(lon: float) -> str:
    # lon * 3 / 10 is the navamsa count from 0 Aries; avoids 30/9 rounding at boundaries.
    return SIGN_LORDS[int((lon % 360.0) * 3.0 // 10.0) % 12]


def uccha_bala(planet: str, lon: float) -> float:
    distance = abs((lon - EXALTATION[planet] + 180.0) % 360.0 - 180.0)  # 0..180
    return 20.0 * (180.0 - distance) / 180.0


def pancha_vargiya_components(planet: str, lon: float) -> dict[str, float]:
    kshetra = round(30.0 * RELATION_FACTOR[relation(planet, SIGN_LORDS[sign_index(lon)])], 2)
    uccha = round(uccha_bala(planet, lon), 2)
    hadda = round(15.0 * RELATION_FACTOR[relation(planet, hadda_lord(lon))], 2)
    drekkana = round(10.0 * RELATION_FACTOR[relation(planet, drekkana_lord(lon))], 2)
    navamsa = round(5.0 * RELATION_FACTOR[relation(planet, navamsa_lord(lon))], 2)
    total = round(kshetra + uccha + hadda + drekkana + navamsa, 2)
    return {
        "kshetra": kshetra,
        "uccha": uccha,
        "hadda": hadda,
        "drekkana": drekkana,
        "navamsa": navamsa,
        "total": total,
        "bala": round(total / 4.0, 2),
    }


def pancha_vargiya_bala(planet: str, lon: float) -> float:
    return pancha_vargiya_components(planet, lon)["bala"]


# Exaltation signs (0-based) & Harsha sthana houses (Tajika Neelakanthi)
_EXALT_SIGNS = {
    "Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6
}
_HARSHA_HOUSES = {
    "Sun": 9, "Moon": 3, "Mars": 6, "Mercury": 1, "Jupiter": 11, "Venus": 5, "Saturn": 12
}
_OWN_SIGNS = {
    "Sun": {4}, "Moon": {3}, "Mars": {0, 7}, "Mercury": {2, 5}, "Jupiter": {8, 11}, "Venus": {1, 6}, "Saturn": {9, 10}
}


def calculate_harsha_bala(
    varsha_asc: float,
    positions: dict[str, float],
    is_day: bool,
) -> list[dict[str, Any]]:
    """Compute Tajika 4-part Harsha Bala (Sthana, Uccha, Stri-Purusha, Dina-Ratri; max 20)."""
    v_lagna = sign_index(varsha_asc)
    female_planets = {"Moon", "Venus"}
    night_planets = {"Moon", "Mars", "Venus"}
    rows: list[dict[str, Any]] = []
    for p in SEVEN:
        lon = float(positions.get(p, 0.0))
        s_idx = sign_index(lon)
        house = house_from(v_lagna, s_idx)
        sthana = 5.0 if house == _HARSHA_HOUSES[p] else 0.0
        uccha = 5.0 if (s_idx in _OWN_SIGNS[p] or s_idx == _EXALT_SIGNS[p]) else 0.0
        is_odd_sign = (s_idx % 2) == 0  # 0=Aries(odd), 1=Taurus(even)
        stri_purusha = 5.0 if ((p not in female_planets and is_odd_sign) or (p in female_planets and not is_odd_sign)) else 0.0
        dina_ratri = 5.0 if ((is_day and p not in night_planets) or (not is_day and p in night_planets)) else 0.0
        total = sthana + uccha + stri_purusha + dina_ratri
        status = "Full" if total >= 15 else ("Medium" if total >= 10 else "Weak")
        rows.append({
            "planet": p,
            "sthana": int(sthana),
            "uccha": int(uccha),
            "stri_purusha": int(stri_purusha),
            "dina_ratri": int(dina_ratri),
            "total": int(total),
            "status": status,
        })
    return rows


def _saham_calc(a: float, b: float, c: float) -> float:
    """Classical Tajika A - B + C rule: add 30 deg if C does not lie forward from B to A."""
    val = (a - b + c) % 360.0
    if not ((c - b) % 360.0 <= (a - b) % 360.0):
        val = (val + 30.0) % 360.0
    return val


def calculate_40_sahams(
    asc: float,
    positions: dict[str, float],
    is_day: bool,
    *,
    muntha_sign: int = 0,
) -> list[dict[str, Any]]:
    """Compute classical 40 Tajika Sahams (Tajika Neelakanthi) with exact cusp/sign/lord."""
    sun = float(positions.get("Sun", 0.0))
    moon = float(positions.get("Moon", 0.0))
    mars = float(positions.get("Mars", 0.0))
    merc = float(positions.get("Mercury", 0.0))
    jup = float(positions.get("Jupiter", 0.0))
    ven = float(positions.get("Venus", 0.0))
    sat = float(positions.get("Saturn", 0.0))
    rahu = float(positions.get("Rahu", 0.0))

    c8 = (asc + 210.0) % 360.0
    c9 = (asc + 240.0) % 360.0
    c10 = (asc + 270.0) % 360.0
    c4 = (asc + 90.0) % 360.0
    c6 = (asc + 150.0) % 360.0
    c11 = (asc + 300.0) % 360.0
    c12 = (asc + 330.0) % 360.0
    c2 = (asc + 30.0) % 360.0

    l_asc = float(positions.get(SIGN_LORDS[sign_index(asc)], asc))
    l_9 = float(positions.get(SIGN_LORDS[sign_index(c9)], c9))
    l_10 = float(positions.get(SIGN_LORDS[sign_index(c10)], c10))
    l_2 = float(positions.get(SIGN_LORDS[sign_index(c2)], c2))
    l_4 = float(positions.get(SIGN_LORDS[sign_index(c4)], c4))
    l_11 = float(positions.get(SIGN_LORDS[sign_index(c11)], c11))
    l_12 = float(positions.get(SIGN_LORDS[sign_index(c12)], c12))
    m_deg = (muntha_sign * 30.0 + 15.0) % 360.0

    # (Key, Name, Day(A, B, C), Night(A, B, C), Significance)
    specs: tuple[tuple[str, str, tuple[float, float, float], tuple[float, float, float], str], ...] = (
        ("punya", "Punya Saham", (moon, sun, asc), (sun, moon, asc), "Fortune, merit & overall auspiciousness"),
        ("vidya", "Vidya Saham", (sun, moon, asc), (moon, sun, asc), "Learning, wisdom & academic mastery"),
        ("yashas", "Yashas Saham", (jup, punya_saham(asc, sun, moon, is_day), asc), (punya_saham(asc, sun, moon, is_day), jup, asc), "Fame, public honour & recognition"),
        ("mitra", "Mitra Saham", (jup, punya_saham(asc, sun, moon, is_day), ven), (punya_saham(asc, sun, moon, is_day), jup, ven), "Allies, supportive friends & social circle"),
        ("mahatmya", "Mahatmya Saham", (punya_saham(asc, sun, moon, is_day), mars, asc), (mars, punya_saham(asc, sun, moon, is_day), asc), "Eminence, dignity & magnanimity"),
        ("asha", "Asha Saham", (sat, mars, asc), (mars, sat, asc), "Fulfillment of hopes & ambitions"),
        ("samartha", "Samartha Saham", (mars, l_asc, asc), (l_asc, mars, asc), "Capacity, enterprise & execution skill"),
        ("bhratri", "Bhratri Saham", (jup, sat, asc), (jup, sat, asc), "Siblings, courage & collaborative support"),
        ("gaurava", "Gaurava Saham", (jup, moon, sun), (moon, jup, sun), "Respect, prestige & elder blessings"),
        ("pitri", "Pitri Saham", (sat, sun, asc), (sun, sat, asc), "Father, paternal heritage & authority"),
        ("rajya", "Rajya Saham", (sat, sun, asc), (sun, sat, asc), "Government favour, leadership & status"),
        ("matri", "Matri Saham", (moon, ven, asc), (ven, moon, asc), "Mother, comfort & domestic nurturing"),
        ("putra", "Putra Saham", (jup, moon, asc), (jup, moon, asc), "Children, creativity & progeny fortune"),
        ("jeeva", "Jeeva Saham", (sat, jup, asc), (jup, sat, asc), "Vitality, longevity & life resilience"),
        ("karma", "Karma Saham", (mars, merc, asc), (merc, mars, asc), "Career action, work & profession"),
        ("roga", "Roga Saham", (asc, moon, asc), (moon, asc, asc), "Health vulnerabilities & recovery"),
        ("kali", "Kali Saham", (jup, mars, asc), (mars, jup, asc), "Strife, crisis or bold breakthroughs"),
        ("shastra", "Shastra Saham", (jup, sat, merc), (sat, jup, merc), "Scriptural mastery & technical depth"),
        ("bandhu", "Bandhu Saham", (merc, moon, asc), (moon, merc, asc), "Relatives, family warmth & assets"),
        ("mrityu", "Mrityu Saham", (c8, moon, asc), (c8, moon, asc), "Critical transitions & crisis caution"),
        ("paradesha", "Paradesha Saham", (c9, l_9, asc), (c9, l_9, asc), "Foreign travel, migration & long journeys"),
        ("artha", "Artha Saham", (c2, l_2, asc), (c2, l_2, asc), "Financial accumulation & liquid wealth"),
        ("paradar", "Paradar Saham", (ven, sun, asc), (ven, sun, asc), "Romantic attraction & relationships"),
        ("vanik", "Vanik Saham", (moon, merc, asc), (merc, moon, asc), "Trade, commerce & negotiation"),
        ("karya_siddhi", "Karya Siddhi Saham", (sat, sun, l_asc), (sat, moon, l_asc), "Project completion & success rate"),
        ("vivaha", "Vivaha Saham", (ven, sat, asc), (ven, sat, asc), "Marriage, partnership & union"),
        ("santap", "Santap Saham", (sat, moon, c6), (moon, sat, c6), "Mental worry, stress & endurance"),
        ("shraddha", "Shraddha Saham", (ven, mars, asc), (mars, ven, asc), "Devotion, faith & inner conviction"),
        ("preeti", "Preeti Saham", (sh := punya_saham(asc, sun, moon, is_day), asc, c11), (asc, sh, c11), "Affection, joy & goodwill"),
        ("jadya", "Jadya Saham", (mars, sat, merc), (sat, mars, merc), "Inertia, chronic fatigue & slowness"),
        ("vyapara", "Vyapara Saham", (mars, sat, asc), (mars, sat, asc), "Business expansion & partnerships"),
        ("shatru", "Shatru Saham", (mars, sat, c6), (sat, mars, c6), "Competitors, rivals & litigation"),
        ("jalpath", "Jalpath Saham", (c4, sat, asc), (sat, c4, asc), "Sea/water journeys & real estate flows"),
        ("bandhana", "Bandhana Saham", (sh, sat, asc), (sat, sh, asc), "Restrictions, confinement & obligations"),
        ("apamrityu", "Apamrityu Saham", (c8, mars, asc), (mars, c8, asc), "Sudden hazards & accident vigilance"),
        ("labha", "Labha Saham", (c11, l_11, asc), (c11, l_11, asc), "Windfalls, gains & realized rewards"),
        ("guru", "Guru Saham", (jup, c9, asc), (c9, jup, asc), "Mentor guidance & dharmic elevation"),
        ("sukh", "Sukha Saham", (c4, l_4, asc), (c4, l_4, asc), "Home, vehicles & emotional peace"),
        ("mana", "Mana Saham", (c10, l_10, asc), (c10, l_10, asc), "Authority, public stature & rank"),
        ("vyaya", "Vyaya Saham", (c12, l_12, rahu), (c12, l_12, m_deg), "Expenditure, charity & foreign outflow"),
    )

    out: list[dict[str, Any]] = []
    for key, name, d_abc, n_abc, meaning in specs:
        a, b, c = d_abc if is_day else n_abc
        lon = punya_saham(asc, sun, moon, is_day) if key == "punya" else _saham_calc(a, b, c)
        s_idx = sign_index(lon)
        deg_in = lon % 30.0
        out.append({
            "key": key,
            "name": name,
            "longitude": round(lon, 4),
            "position": format_lon(lon),
            "sign": SIGNS[s_idx],
            "sign_num": s_idx + 1,
            "deg_in_sign": round(deg_in, 2),
            "lord": SIGN_LORDS[s_idx],
            "significance": meaning,
        })
    return out


def calculate_tripataki_chakra(
    *,
    varsha_asc: float,
    positions: dict[str, float],
) -> dict[str, Any]:
    """Build Tajika Tripataki Chakra: 4-arm directional house placement & Vedha onto Moon/Asc."""
    v_lagna = sign_index(varsha_asc)
    moon_sign = sign_index(float(positions.get("Moon", 0.0)))
    # Classical Tripataki arms map houses into cardinal directional rays around Moon/Asc
    # 4-sign/6-sign Vedha pairs on the 3-step Tripataki wheel (12 houses mapped onto 3x4 arms)
    arms = {
        "East (Purva)": [1, 5, 9],
        "South (Dakshina)": [4, 8, 12],
        "West (Paschima)": [7, 11, 3],
        "North (Uttara)": [10, 2, 6],
    }
    benefics = {"Jupiter", "Venus", "Mercury", "Moon"}
    vedhas: list[dict[str, Any]] = []
    lagna_vedha: list[str] = []
    for p in (*SEVEN, "Rahu", "Ketu"):
        if p not in positions:
            continue
        p_sign = sign_index(float(positions[p]))
        h = house_from(v_lagna, p_sign)
        h_from_moon = house_from(moon_sign, p_sign)
        is_vedha_asc = h in (1, 4, 7, 10, 5, 9)
        nature = "Benefic" if p in benefics else "Malefic"
        if is_vedha_asc:
            lagna_vedha.append(f"{p} ({nature})")
        vedhas.append({
            "planet": p,
            "house_from_varsha_lagna": h,
            "house_from_moon": h_from_moon,
            "sign": SIGNS[p_sign],
            "nature": nature,
            "strikes_varsha_lagna": is_vedha_asc,
            "arm": next((k for k, hs in arms.items() if h in hs), "East (Purva)"),
        })
    benefic_count = sum(1 for v in vedhas if v["strikes_varsha_lagna"] and v["nature"] == "Benefic")
    malefic_count = sum(1 for v in vedhas if v["strikes_varsha_lagna"] and v["nature"] == "Malefic")
    summary = (
        f"Tripataki Vedha shows {benefic_count} benefic vs {malefic_count} malefic rays striking Varsha Lagna; "
        + ("year sustains constructive growth." if benefic_count >= malefic_count else "cautious pacing advised under Saturn/Rahu/Mars pressure.")
    )
    return {
        "arms": arms,
        "planet_vedhas": vedhas,
        "benefic_vedha_count": benefic_count,
        "malefic_vedha_count": malefic_count,
        "summary": summary,
    }


def _varsha_navamsa_sign(lon: float) -> int:
    return int((lon % 360.0) * 3.0 // 10.0) % 12


def varsha_division_charts(varsha_asc: float, positions: dict[str, float]) -> dict[str, Any]:
    """Compute Varsha Lagna, Varsha Moon (Chandra), and Varsha Navamsa (D9) placements."""
    v_lagna = sign_index(varsha_asc)
    moon_lon = float(positions.get("Moon", varsha_asc))
    v_moon_lagna = sign_index(moon_lon)
    v_d9_lagna = _varsha_navamsa_sign(varsha_asc)

    lagna_list: list[dict[str, Any]] = []
    moon_list: list[dict[str, Any]] = []
    navamsa_list: list[dict[str, Any]] = []
    for p in (*SEVEN, "Rahu", "Ketu"):
        if p not in positions:
            continue
        lon = float(positions[p])
        s_idx = sign_index(lon)
        d9_idx = _varsha_navamsa_sign(lon)
        lagna_list.append({"planet": p, "sign": SIGNS[s_idx], "sign_num": s_idx + 1, "house": house_from(v_lagna, s_idx)})
        moon_list.append({"planet": p, "sign": SIGNS[s_idx], "sign_num": s_idx + 1, "house": house_from(v_moon_lagna, s_idx)})
        navamsa_list.append({"planet": p, "sign": SIGNS[d9_idx], "sign_num": d9_idx + 1, "house": house_from(v_d9_lagna, d9_idx)})
    return {
        "varsha_lagna": {"asc_sign": SIGNS[v_lagna], "asc_sign_num": v_lagna + 1, "planets": lagna_list},
        "varsha_chandra": {"asc_sign": SIGNS[v_moon_lagna], "asc_sign_num": v_moon_lagna + 1, "planets": moon_list},
        "varsha_navamsa": {"asc_sign": SIGNS[v_d9_lagna], "asc_sign_num": v_d9_lagna + 1, "planets": navamsa_list},
    }


def house_from(lagna_sign: int, sign: int) -> int:
    return (sign - lagna_sign) % 12 + 1


def tajika_aspect(house: int) -> str | None:
    if house in TAJIKA_FRIENDLY:
        return "friendly"
    if house in TAJIKA_INIMICAL:
        return "inimical"
    return None


def punya_saham(asc: float, sun: float, moon: float, is_day: bool) -> float:
    minuend, subtrahend = (moon, sun) if is_day else (sun, moon)
    saham = (minuend - subtrahend + asc) % 360.0
    # Lagna between the subtracted and the added point, counting forward.
    if not (asc - subtrahend) % 360.0 <= (minuend - subtrahend) % 360.0:
        saham = (saham + 30.0) % 360.0
    return saham


def is_day_chart(asc: float, sun: float) -> bool:
    return (sun - asc) % 360.0 >= 180.0


def select_year_lord(
    office_bearers: list[dict[str, Any]],
) -> tuple[str, str]:
    """Return (planet, reason) from office-bearer rows (planet, aspect, bala, offices)."""
    by_planet: dict[str, dict[str, Any]] = {}
    for row in office_bearers:
        entry = by_planet.setdefault(row["planet"], {**row, "offices": 0})
        entry["offices"] += 1
    aspecting = [p for p in by_planet.values() if p["aspect"]]
    if aspecting:
        best = max(aspecting, key=lambda p: (p["bala"], p["offices"]))
        return best["planet"], "strongest office-bearer aspecting the Varsha Lagna"
    best = max(by_planet.values(), key=lambda p: (p["offices"], p["bala"]))
    return best["planet"], "no office-bearer aspects the Varsha Lagna; most offices held"


def compose_varshaphala(
    *,
    natal_asc_sign: int,
    age_years: int,
    varsha_asc: float,
    positions: dict[str, float],
) -> dict[str, Any]:
    """Tajika values from the Varsha Pravesh chart (pure; no ephemeris)."""
    v_lagna = sign_index(varsha_asc)
    is_day = is_day_chart(varsha_asc, positions["Sun"])

    muntha_sign = (natal_asc_sign - 1 + age_years) % 12
    muntha_house = house_from(v_lagna, muntha_sign)

    def bearer(role: str, planet: str) -> dict[str, Any]:
        house = house_from(v_lagna, sign_index(positions[planet]))
        return {
            "role": role,
            "planet": planet,
            "house": house,
            "aspect": tajika_aspect(house),
            "bala": pancha_vargiya_bala(planet, positions[planet]),
        }

    day_night_lord = SIGN_LORDS[sign_index(positions["Sun" if is_day else "Moon"])]
    office_bearers = [
        bearer("Janma Lagna lord", SIGN_LORDS[(natal_asc_sign - 1) % 12]),
        bearer("Varsha Lagna lord", SIGN_LORDS[v_lagna]),
        bearer("Muntha lord", SIGN_LORDS[muntha_sign]),
        bearer("Tri-rashi pati", TRI_RASHI_PATI[v_lagna][0 if is_day else 1]),
        bearer("Dina-ratri pati", day_night_lord),
    ]
    year_lord, reason = select_year_lord(office_bearers)
    saham = punya_saham(varsha_asc, positions["Sun"], positions["Moon"], is_day)

    planets = [
        {
            "planet": p,
            "longitude": positions[p],
            "position": format_lon(positions[p]),
            "house": house_from(v_lagna, sign_index(positions[p])),
        }
        for p in (*SEVEN, "Rahu", "Ketu")
        if p in positions
    ]
    panchavargiya_table = [
        {"planet": p, **pancha_vargiya_components(p, float(positions.get(p, 0.0)))}
        for p in SEVEN
        if p in positions
    ]
    harsha_bala = calculate_harsha_bala(varsha_asc, positions, is_day)
    sahams = calculate_40_sahams(varsha_asc, positions, is_day, muntha_sign=muntha_sign)
    tripataki_chakra = calculate_tripataki_chakra(varsha_asc=varsha_asc, positions=positions)
    varsha_charts = varsha_division_charts(varsha_asc, positions)

    return {
        "varsha_lagna_sign": SIGNS[v_lagna],
        "varsha_lagna": format_lon(varsha_asc),
        "is_day": is_day,
        "age_years": age_years,
        "muntha_sign": SIGNS[muntha_sign],
        "muntha_house": muntha_house,
        "muntha_lord": SIGN_LORDS[muntha_sign],
        "muntha_favourable": muntha_house in MUNTHA_GOOD_HOUSES,
        "office_bearers": office_bearers,
        "year_lord": year_lord,
        "year_lord_reason": reason,
        "punya_saham": format_lon(saham),
        "punya_saham_longitude": saham,
        "planets": planets,
        "panchavargiya_table": panchavargiya_table,
        "harsha_bala": harsha_bala,
        "sahams": sahams,
        "tripataki_chakra": tripataki_chakra,
        "varsha_charts": varsha_charts,
        "method": METHOD_NOTE,
    }


def _set_ayanamsa(code: str | None) -> None:
    name = AYANAMSA_MODES.get((code or "lahiri").lower(), "SIDM_LAHIRI")
    swe.set_sid_mode(getattr(swe, name, swe.SIDM_LAHIRI))


def _sun_lon(jd: float) -> float:
    return swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0


def solar_return_jd(natal_sun: float, target_year: int, birth_month: int, birth_day: int) -> float:
    """Julian day (UT) when the sidereal Sun returns to natal_sun in target_year."""
    day = min(birth_day, 28) if birth_month == 2 else birth_day
    jd = swe.julday(target_year, birth_month, day, 12.0)
    for _ in range(12):
        diff = (natal_sun - _sun_lon(jd) + 180.0) % 360.0 - 180.0
        if abs(diff) < 1e-7:
            break
        jd += diff / 0.98564736
    return jd


def calculate_varshaphala(
    *,
    natal_sun: float,
    natal_asc_sign: int,
    birth_year: int,
    birth_month: int,
    birth_day: int,
    target_year: int,
    latitude: float,
    longitude: float,
    tz_offset: float,
    ayanamsa: str | None = "lahiri",
) -> dict[str, Any] | None:
    """Varshaphala for the solar year starting in target_year, or None without ephemeris."""
    if not HAS_SWISSEPH or swe is None or target_year < birth_year:
        return None
    try:
        _set_ayanamsa(ayanamsa)
        jd = solar_return_jd(natal_sun, target_year, birth_month, birth_day)
        _, ascmc = sidereal_houses(jd, latitude, longitude, b"P")
        varsha_asc = ascmc[0] % 360.0

        codes = {
            "Sun": swe.SUN,
            "Moon": swe.MOON,
            "Mars": swe.MARS,
            "Mercury": swe.MERCURY,
            "Jupiter": swe.JUPITER,
            "Venus": swe.VENUS,
            "Saturn": swe.SATURN,
            "Rahu": swe.MEAN_NODE,
        }
        positions = {p: swe.calc_ut(jd, c, swe.FLG_SIDEREAL)[0][0] % 360.0 for p, c in codes.items()}
        positions["Ketu"] = (positions["Rahu"] + 180.0) % 360.0
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)

    y, m, d, hours = swe.revjul(jd, swe.GREG_CAL)
    pravesh_utc = datetime(y, m, d, tzinfo=UTC) + timedelta(hours=hours)
    pravesh_local = pravesh_utc + timedelta(hours=tz_offset)

    result = compose_varshaphala(
        natal_asc_sign=natal_asc_sign,
        age_years=target_year - birth_year,
        varsha_asc=varsha_asc,
        positions=positions,
    )
    sign = "+" if tz_offset >= 0 else "-"
    tz_h, tz_m = divmod(round(abs(tz_offset) * 60), 60)
    result["target_year"] = target_year
    result["varsha_pravesh"] = (
        pravesh_local.strftime("%d %b %Y, %H:%M") + f" (UTC{sign}{tz_h}:{tz_m:02d})"
    )
    return result
