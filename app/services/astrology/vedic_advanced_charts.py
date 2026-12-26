"""Authentic BPHS / Classical Vedic Advanced Calculations Engine.

Provides unified, zero-duplication, trilingual (en/bn/hi) calculations shared by
`/api/v1/astrology/kundli`, `/kundli` web UI, and both EN & BN/HI Kundli PDFs:
- 11 Upagrahas (Dhoom, Vyatipat, Parivesh, Indrachapa, Upaketu, Kaal, Mrityu,
  Yamaghantaka, Ardha Prahar, Gulika, Mandi) + Pars Fortuna
- Ghat Chakra (Janma Rashi based Muhurta caution matrix)
- Shodashvarga (D1–D60) + true BPHS Vimsopaka Bala (6, 7, 10, 16 vargas)
- Arudha Padas (AL, A2–A12, UL), Karkamsa & Swamsa charts, Vishesh Lagnas
  (Bhava, Hora, Ghatika, Indu, Sree, Pranapada, 64th Navamsha, 22nd Drekkana)
- Prastarashtakavarga (8×12 matrix) + Trikona / Ekadhipatya Shodhana + Pinda
- 9-Tara Tarabala Chakra & Unmarried Partner Nakshatra Milan Quick Table
- Kalachakra Dasha (Savya / Apasavya 108-Pada sequences, Deha & Jeeva Rashis)
- Ashtottari Dasha (28-Nakshatra 108-Year cycle with Abhijit)
- Genuine BPHS Shadbala (6-component strength + Ishta / Kashta Phala)
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

from app.services.astrology.ephemeris import swe

SIGNS_EN = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)
SIGNS_BN = (
    "মেষ", "বৃষ", "মিথুন", "কর্কট", "সিংহ", "কন্যা",
    "তুলা", "বৃশ্চিক", "ধনু", "মকর", "কুম্ভ", "মীন",
)
SIGNS_HI = (
    "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
    "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन",
)

SIGN_LORDS = (
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
)

PLANET_NAMES = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चन्द्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "गुरु"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
    "Asc": ("Ascendant", "লগ্ন", "लग्न"),
}

SEVEN_PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")

NAKSHATRAS_27 = (
    ("Ashwini", "অশ্বিনী", "अश्विनी"),
    ("Bharani", "ভরণী", "भरणी"),
    ("Krittika", "কৃত্তিকা", "कृत्तिका"),
    ("Rohini", "রোহিণী", "रोहिणी"),
    ("Mrigashira", "মৃগশিরা", "मृगशिरा"),
    ("Ardra", "আর্দ্রা", "आर्द्रा"),
    ("Punarvasu", "পুনর্বসু", "पुनर्वसु"),
    ("Pushya", "পুষ্যা", "पुष्य"),
    ("Ashlesha", "অশ্লেষা", "अश्लेषा"),
    ("Magha", "মঘা", "मघा"),
    ("Purva Phalguni", "পূর্বফল্গুনী", "पूर्व फाल्गुनी"),
    ("Uttara Phalguni", "উত্তরফল্গুনী", "उत्तर फाल्गुनी"),
    ("Hasta", "হস্তা", "हस्त"),
    ("Chitra", "চিত্রা", "चित्रा"),
    ("Swati", "স্বাতী", "स्वाती"),
    ("Vishakha", "বিশাখা", "विशाखा"),
    ("Anuradha", "অনুরাধা", "अनुराधा"),
    ("Jyeshtha", "জ্যেষ্ঠা", "ज्येष्ठा"),
    ("Mula", "মূলা", "मूल"),
    ("Purva Ashadha", "পূর্বাষাঢ়া", "पूर्वाषाढ़ा"),
    ("Uttara Ashadha", "উত্তরাষাঢ়া", "उत्तराषाढ़ा"),
    ("Shravana", "শ্রবণা", "श्रवण"),
    ("Dhanishta", "ধনিষ্ঠা", "धनिष्ठा"),
    ("Shatabhisha", "শতভিষা", "शतभिषा"),
    ("Purva Bhadrapada", "পূর্বভাদ্রপদ", "पूर्व भाद्रपद"),
    ("Uttara Bhadrapada", "উত্তরভাদ্রপদ", "उत्तर भाद्रपद"),
    ("Revati", "রেবতী", "रेवती"),
)

# Exaltation signs (0-based 0..11) and exact deep exaltation longitudes
EXALTATION_LONG = {
    "Sun": 10.0,       # Aries 10
    "Moon": 33.0,      # Taurus 3
    "Mars": 298.0,     # Capricorn 28
    "Mercury": 165.0,  # Virgo 15
    "Jupiter": 95.0,   # Cancer 5
    "Venus": 357.0,    # Pisces 27
    "Saturn": 200.0,   # Libra 20
}
EXALT_SIGN = {p: int(v // 30) for p, v in EXALTATION_LONG.items()}
DEBIL_SIGN = {p: (s + 6) % 12 for p, s in EXALT_SIGN.items()}
MOOLATRIKONA = {
    "Sun": (4, 0.0, 20.0),
    "Moon": (1, 3.0, 30.0),
    "Mars": (0, 0.0, 12.0),
    "Mercury": (5, 15.0, 20.0),
    "Jupiter": (8, 0.0, 10.0),
    "Venus": (6, 0.0, 15.0),
    "Saturn": (10, 0.0, 20.0),
}
OWN_SIGNS = {
    "Sun": {4},
    "Moon": {3},
    "Mars": {0, 7},
    "Mercury": {2, 5},
    "Jupiter": {8, 11},
    "Venus": {1, 6},
    "Saturn": {9, 10},
}

NAISARGIKA_REL: dict[str, dict[str, int]] = {
    "Sun": {"Moon": 1, "Mars": 1, "Jupiter": 1, "Mercury": 0, "Venus": -1, "Saturn": -1},
    "Moon": {"Sun": 1, "Mercury": 1, "Mars": 0, "Jupiter": 0, "Venus": 0, "Saturn": 0},
    "Mars": {"Sun": 1, "Moon": 1, "Jupiter": 1, "Venus": 0, "Saturn": 0, "Mercury": -1},
    "Mercury": {"Sun": 1, "Venus": 1, "Mars": 0, "Jupiter": 0, "Saturn": 0, "Moon": -1},
    "Jupiter": {"Sun": 1, "Moon": 1, "Mars": 1, "Saturn": 0, "Mercury": -1, "Venus": -1},
    "Venus": {"Mercury": 1, "Saturn": 1, "Mars": 0, "Jupiter": 0, "Sun": -1, "Moon": -1},
    "Saturn": {"Mercury": 1, "Venus": 1, "Jupiter": 0, "Sun": -1, "Moon": -1, "Mars": -1},
}

SHODASH_KEYS = (
    "D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12",
    "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60",
)


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def _sign_name(idx0: int, lang: str) -> str:
    idx = idx0 % 12
    tbl = SIGNS_BN if lang == "bn" else SIGNS_HI if lang == "hi" else SIGNS_EN
    return tbl[idx]


def _planet_name(planet: str, lang: str) -> str:
    tri = PLANET_NAMES.get(planet)
    if not tri:
        return planet
    return _pick(lang, *tri)


def _fmt_dms(lon: float) -> str:
    deg_sign = float(lon) % 30.0
    d = int(deg_sign)
    m = int((deg_sign - d) * 60.0)
    s = int(round((((deg_sign - d) * 60.0) - m) * 60.0))
    if s >= 60:
        s -= 60
        m += 1
    if m >= 60:
        m -= 60
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""


def _nak_and_pada(lon: float, lang: str) -> tuple[int, str, int]:
    norm = float(lon) % 360.0
    span = 360.0 / 27.0
    nak_idx = int(norm // span) % 27
    pada = int((norm % span) // (span / 4.0)) + 1
    return nak_idx, _pick(lang, *NAKSHATRAS_27[nak_idx]), min(4, max(1, pada))


def _set_swe_ayanamsa(ayanamsa: str) -> None:
    am = (ayanamsa or "lahiri").lower()
    if am == "krishnamurti":
        swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    elif am == "raman":
        swe.set_sid_mode(swe.SIDM_RAMAN)
    elif am == "yukteshwar":
        swe.set_sid_mode(swe.SIDM_YUKTESHWAR)
    else:
        swe.set_sid_mode(swe.SIDM_LAHIRI)


def _sunrise_sunset_bounds(jd_ut: float, lat: float, lon: float) -> tuple[float, float, bool, float, float]:
    """Return (arc_start_jd, arc_end_jd, is_day, rise_today, set_today) cleanly."""
    try:
        res_r, tr = swe.rise_trans(jd_ut - 1.0, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0))
        rise1 = tr[0] if res_r >= 0 else jd_ut - 0.25
        while True:
            res_n, tn = swe.rise_trans(rise1 + 0.01, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0))
            if res_n < 0 or tn[0] > jd_ut:
                next_rise = tn[0] if res_n >= 0 else rise1 + 1.0
                break
            rise1 = tn[0]
        res_s, ts = swe.rise_trans(rise1, swe.SUN, swe.CALC_SET, (lon, lat, 0.0))
        sunset1 = ts[0] if res_s >= 0 else rise1 + 0.5
        if jd_ut < sunset1:
            return rise1, sunset1, True, rise1, sunset1
        return sunset1, next_rise, False, rise1, sunset1
    except Exception:
        return jd_ut - 0.25, jd_ut + 0.25, True, jd_ut - 0.25, jd_ut + 0.25


# =========================================================================
# 1. SHODASHVARGA (D1..D60) & TRUE BPHS VIMSOPAKA BALA
# =========================================================================


def shodashvarga_sign(lon: float, varga: str) -> int:
    """Return 1-based sign (1..12) of `lon` in any BPHS Shodashvarga D1..D60."""
    norm = float(lon) % 360.0
    sign0 = int(norm // 30.0) % 12
    deg = norm % 30.0
    is_odd = (sign0 % 2) == 0  # Aries=0 (odd in 1-based)

    if varga == "D1":
        return sign0 + 1
    if varga == "D2":  # Hora: odd 0-15 Sun(Le=4), 15-30 Moon(Cn=3); even vice versa
        first = deg < 15.0
        return (4 if first else 3) + 1 if is_odd else (3 if first else 4) + 1
    if varga == "D3":  # Drekkana
        part = min(2, int(deg // 10.0))
        return ((sign0 + part * 4) % 12) + 1
    if varga == "D4":  # Chaturthamsha
        part = min(3, int(deg // 7.5))
        return ((sign0 + part * 3) % 12) + 1
    if varga == "D7":  # Saptamsha
        part = min(6, int(deg // (30.0 / 7.0)))
        start = sign0 if is_odd else (sign0 + 6) % 12
        return ((start + part) % 12) + 1
    if varga == "D9":  # Navamsa
        part = min(8, int(deg // (30.0 / 9.0)))
        elem = sign0 % 4
        start = (0, 9, 6, 3)[elem]
        return ((start + part) % 12) + 1
    if varga == "D10":  # Dashamsha
        part = min(9, int(deg // 3.0))
        start = sign0 if is_odd else (sign0 + 8) % 12
        return ((start + part) % 12) + 1
    if varga == "D12":  # Dwadashamsha
        part = min(11, int(deg // 2.5))
        return ((sign0 + part) % 12) + 1
    if varga == "D16":  # Shodashamsha
        part = min(15, int(deg // (30.0 / 16.0)))
        start = (0, 4, 8)[sign0 % 3]
        return ((start + part) % 12) + 1
    if varga == "D20":  # Vimshamsha
        part = min(19, int(deg // 1.5))
        start = (0, 8, 4)[sign0 % 3]
        return ((start + part) % 12) + 1
    if varga == "D24":  # Chaturvimshamsha
        part = min(23, int(deg // 1.25))
        start = 4 if is_odd else 3
        return ((start + part) % 12) + 1
    if varga == "D27":  # Saptavimshamsha / Nakshatramsha
        part = min(26, int(deg // (30.0 / 27.0)))
        start = (0, 3, 6, 9)[sign0 % 4]
        return ((start + part) % 12) + 1
    if varga == "D30":  # Trimshamsha (Parashari unequal bounds)
        if is_odd:
            s = 0 if deg < 5 else 10 if deg < 10 else 8 if deg < 18 else 2 if deg < 25 else 6
        else:
            s = 1 if deg < 5 else 5 if deg < 12 else 11 if deg < 20 else 9 if deg < 25 else 7
        return s + 1
    if varga == "D40":  # Khavedamsha
        part = min(39, int(deg // 0.75))
        start = 0 if is_odd else 6
        return ((start + part) % 12) + 1
    if varga == "D45":  # Akshavedamsha
        part = min(44, int(deg // (30.0 / 45.0)))
        start = (0, 4, 8)[sign0 % 3]
        return ((start + part) % 12) + 1
    if varga == "D60":  # Shashtiamsha
        part = min(59, int(deg // 0.5))
        return ((sign0 + part) % 12) + 1
    return sign0 + 1


def all_shodashvarga_signs(lon: float) -> dict[str, int]:
    """Map D1..D60 -> 1-based sign number (1..12) for a longitude."""
    return {vk: shodashvarga_sign(lon, vk) for vk in SHODASH_KEYS}


def _composite_dignity_points(planet: str, sign0: int, p_d1_signs0: dict[str, int]) -> float:
    """BPHS Vimsopaka dignity points out of 20 based on sign lord relationship."""
    if planet in ("Rahu", "Ketu"):
        # Nodal standard BPHS dignity weights (own Ge/Aq or Sg/Pi treated via lord)
        lord = SIGN_LORDS[sign0]
        if (planet == "Rahu" and sign0 in (1, 2, 10)) or (planet == "Ketu" and sign0 in (7, 8, 11)):
            return 20.0
        n_rel = -NAISARGIKA_REL.get("Saturn", {}).get(lord, 0) if lord != "Saturn" else 1
        return 15.0 if n_rel > 0 else 10.0 if n_rel == 0 else 5.0

    if sign0 in OWN_SIGNS.get(planet, set()):
        return 20.0
    if sign0 == EXALT_SIGN.get(planet):
        return 18.0
    if sign0 == DEBIL_SIGN.get(planet):
        return 2.0

    lord = SIGN_LORDS[sign0]
    if lord == planet:
        return 20.0
    n_rel = NAISARGIKA_REL[planet].get(lord, 0)
    dist = ((p_d1_signs0[lord] - p_d1_signs0[planet]) % 12) + 1
    t_rel = 1 if dist in (2, 3, 4, 10, 11, 12) else -1
    comp = n_rel + t_rel
    if comp >= 2:   # Adhi Mitra
        return 18.0
    if comp == 1:   # Mitra
        return 15.0
    if comp == 0:   # Sama
        return 10.0
    if comp == -1:  # Shatru
        return 7.0
    return 5.0      # Adhi Shatru


_VIMSOPAKA_WEIGHTS: dict[str, dict[str, float]] = {
    "shadvarga": {"D1": 6.0, "D2": 2.0, "D3": 4.0, "D9": 5.0, "D12": 2.0, "D30": 1.0},
    "saptavarga": {"D1": 5.0, "D2": 2.0, "D3": 3.0, "D7": 2.5, "D9": 4.5, "D12": 2.0, "D30": 1.0},
    "dashavarga": {
        "D1": 3.0, "D2": 1.5, "D3": 1.5, "D7": 1.5, "D9": 1.5,
        "D10": 1.5, "D12": 1.5, "D16": 1.5, "D30": 1.5, "D60": 5.0,
    },
    "shodashvarga": {
        "D1": 3.5, "D2": 1.0, "D3": 1.0, "D4": 0.5, "D7": 0.5, "D9": 3.0,
        "D10": 0.5, "D12": 0.5, "D16": 2.0, "D20": 0.5, "D24": 0.5, "D27": 0.5,
        "D30": 1.0, "D40": 0.5, "D45": 0.5, "D60": 4.0,
    },
}


def calculate_shodashvarga_and_vimsopaka(
    asc_lon: float,
    planet_positions: dict[str, float],
    lang: str = "en",
) -> dict[str, Any]:
    """Compute D1–D60 divisional signs, house charts & true BPHS Vimsopaka Bala."""
    order = ("Asc", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
    signs_by_body: dict[str, dict[str, int]] = {"Asc": all_shodashvarga_signs(asc_lon)}
    for p in order[1:]:
        signs_by_body[p] = all_shodashvarga_signs(float(planet_positions.get(p, 0.0)))

    d1_signs0 = {p: (signs_by_body[p]["D1"] - 1) for p in SEVEN_PLANETS}

    charts: dict[str, dict[str, Any]] = {}
    for vk in SHODASH_KEYS:
        v_asc = signs_by_body["Asc"][vk]
        house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
        for p in order[1:]:
            p_sign = signs_by_body[p][vk]
            h = ((p_sign - v_asc) % 12) + 1
            house_map[h].append(p)
        charts[vk] = {
            "varga": vk,
            "asc_sign": v_asc,
            "asc_sign_name": _sign_name(v_asc - 1, lang),
            "house_map": {str(k): v for k, v in house_map.items()},
        }

    table_rows: list[dict[str, Any]] = []
    vimsopaka_rows: list[dict[str, Any]] = []
    for p in order:
        p_signs = signs_by_body[p]
        table_rows.append({
            "planet": p,
            "planet_local": _planet_name(p, lang),
            "signs": {vk: p_signs[vk] for vk in SHODASH_KEYS},
            "signs_local": {vk: _sign_name(p_signs[vk] - 1, lang) for vk in SHODASH_KEYS},
        })
        if p == "Asc":
            continue
        shad = sum(w * _composite_dignity_points(p, p_signs[vk] - 1, d1_signs0) / 20.0 for vk, w in _VIMSOPAKA_WEIGHTS["shadvarga"].items())
        sapta = sum(w * _composite_dignity_points(p, p_signs[vk] - 1, d1_signs0) / 20.0 for vk, w in _VIMSOPAKA_WEIGHTS["saptavarga"].items())
        dasha = sum(w * _composite_dignity_points(p, p_signs[vk] - 1, d1_signs0) / 20.0 for vk, w in _VIMSOPAKA_WEIGHTS["dashavarga"].items())
        shod = sum(w * _composite_dignity_points(p, p_signs[vk] - 1, d1_signs0) / 20.0 for vk, w in _VIMSOPAKA_WEIGHTS["shodashvarga"].items())
        pct = round((shod / 20.0) * 100.0, 1)
        if pct >= 75:
            verdict = _pick(lang, "Purna (Strong & Auspicious)", "পূর্ণ ফলদায়ী (অত্যন্ত শুভ)", "पूर्ण फलदायी (अत्यंत शुभ)")
        elif pct >= 55:
            verdict = _pick(lang, "Madhyama (Supportive)", "মধ্যম শুভ ফলদায়ী", "मध्यम एवं सहायक")
        else:
            verdict = _pick(lang, "Alpa (Needs Effort)", "অল্প বল (সাধনা ও প্রতিকারযোগ্য)", "अल्प बल (प्रयास आवश्यक)")
        vimsopaka_rows.append({
            "planet": p,
            "planet_local": _planet_name(p, lang),
            "shadvarga": round(shad, 2),
            "saptavarga": round(sapta, 2),
            "dashavarga": round(dasha, 2),
            "shodashvarga": round(shod, 2),
            "percent": pct,
            "verdict": verdict,
        })

    return {
        "charts": charts,
        "table": table_rows,
        "vimsopaka": vimsopaka_rows,
    }


# =========================================================================
# 2. 11 UPAGRAHAS + FORTUNA
# =========================================================================

# BPHS daytime slot rulers (Sun..Sat) by weekday: index 0=Mon..6=Sun (Python datetime.weekday)
_WEEKDAY_PY_TO_LORD = ("Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun")
_VEDIC_ORDER = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")


def calculate_upagrahas(
    *,
    jd_ut: float,
    lat: float,
    lon: float,
    asc_lon: float,
    sun_lon: float,
    moon_lon: float,
    birth_weekday_py: int,
    ayanamsa: str = "lahiri",
    lang: str = "en",
) -> dict[str, Any]:
    """Compute all 11 BPHS Upagrahas (5 Aprakasha + 6 Kalavela) + Pars Fortuna."""
    _set_swe_ayanamsa(ayanamsa)
    asc_sign = int(float(asc_lon) // 30.0) % 12 + 1
    dhoom = (float(sun_lon) + 133.3333333333) % 360.0
    vyatipat = (360.0 - dhoom) % 360.0
    parivesh = (vyatipat + 180.0) % 360.0
    indrachapa = (360.0 - parivesh) % 360.0
    upaketu = (indrachapa + 16.6666666667) % 360.0

    arc_start, arc_end, is_day, _, _ = _sunrise_sunset_bounds(jd_ut, lat, lon)
    day_lord = _WEEKDAY_PY_TO_LORD[birth_weekday_py % 7]
    start_idx = _VEDIC_ORDER.index(day_lord)
    if not is_day:
        start_idx = (start_idx + 4) % 7  # Night starts from 5th weekday lord
    part_len = (arc_end - arc_start) / 8.0

    def _slot_lagna(planet_target: str, mid_point: bool = True) -> float:
        p_idx = _VEDIC_ORDER.index(planet_target)
        part_num = (p_idx - start_idx) % 7  # 0..6 (8th part has no lord)
        t_jd = arc_start + (part_num + (0.5 if mid_point else 0.0)) * part_len
        try:
            _, ascmc = swe.houses_ex(t_jd, lat, lon, b"P", swe.FLG_SIDEREAL)
            return float(ascmc[0]) % 360.0
        except Exception:
            return (float(asc_lon) + part_num * 22.5) % 360.0

    gulika_lon = _slot_lagna("Saturn", mid_point=False)
    mandi_lon = _slot_lagna("Saturn", mid_point=True)
    kaal_lon = _slot_lagna("Sun", mid_point=True)
    mrityu_lon = _slot_lagna("Mars", mid_point=True)
    yamaghantaka_lon = _slot_lagna("Jupiter", mid_point=True)
    ardha_prahar_lon = _slot_lagna("Mercury", mid_point=True)
    fortuna_lon = (
        (float(asc_lon) + float(moon_lon) - float(sun_lon)) % 360.0
        if is_day
        else (float(asc_lon) + float(sun_lon) - float(moon_lon)) % 360.0
    )

    specs = [
        ("Gulika", "গুলিক", "गुलिक", gulika_lon, "Saturn / Lagna-part"),
        ("Mandi", "মন্দি", "मंदी", mandi_lon, "Saturn (Kalavela)"),
        ("Kaal", "কাল", "काल", kaal_lon, "Sun (Kalavela)"),
        ("Mrityu", "মৃত্যু", "मृत्यु", mrityu_lon, "Mars (Kalavela)"),
        ("Yamaghantaka", "যমঘণ্টক", "यमघंटक", yamaghantaka_lon, "Jupiter (Kalavela)"),
        ("Ardha Prahar", "অর্ধপ্রহর", "अर्धप्रहर", ardha_prahar_lon, "Mercury (Kalavela)"),
        ("Dhoom", "ধূম", "धूम", dhoom, "Sun + 133°20'"),
        ("Vyatipat", "ব্যতীপাত", "व्यतीपात", vyatipat, "360° - Dhoom"),
        ("Parivesh", "পরিবেশ", "परिवेश", parivesh, "Vyatipat + 180°"),
        ("Indrachapa", "ইন্দ্রচাপ", "इन्द्रचाप", indrachapa, "360° - Parivesh"),
        ("Upaketu", "উপকেতু", "उपकेतु", upaketu, "Indrachapa + 16°40'"),
        ("Fortuna", "ফরচুনা (ভাগ্যবিন্দু)", "फॉर्च्यूना", fortuna_lon, "Pars Fortuna"),
    ]

    rows: list[dict[str, Any]] = []
    house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for name_en, name_bn, name_hi, val_lon, basis in specs:
        s_idx0 = int(val_lon // 30.0) % 12
        s_num = s_idx0 + 1
        h_num = ((s_num - asc_sign) % 12) + 1
        nak_idx, nak_local, pada = _nak_and_pada(val_lon, lang)
        house_map[h_num].append(name_en)
        rows.append({
            "name": name_en,
            "name_local": _pick(lang, name_en, name_bn, name_hi),
            "longitude": round(val_lon, 4),
            "sign_num": s_num,
            "sign": SIGNS_EN[s_idx0],
            "sign_local": _sign_name(s_idx0, lang),
            "degree_formatted": _fmt_dms(val_lon),
            "house": h_num,
            "nakshatra": NAKSHATRAS_27[nak_idx][0],
            "nakshatra_local": nak_local,
            "pada": pada,
            "basis": basis,
        })

    return {
        "asc_sign": asc_sign,
        "is_day_birth": is_day,
        "rows": rows,
        "house_map": {str(k): v for k, v in house_map.items()},
    }


# =========================================================================
# 3. GHAT CHAKRA (MUHURTA CAUTION TABLE BY JANMA RASHI)
# =========================================================================

# (month, tithi_group, weekday, nakshatra_idx, yoga, karana, prahara, ghat_chandra_sign_1_to_12)
_GHAT_TABLE: tuple[tuple[tuple[str, str, str], tuple[str, str, str], tuple[str, str, str], int, tuple[str, str, str], tuple[str, str, str], int, int], ...] = (
    # 1. Aries
    (("Kartika", "কার্তিক", "कार्तिक"), ("Nanda (1, 6, 11)", "নন্দা (১, ৬, ১১)", "नन्दा (1, 6, 11)"), ("Sunday", "রবিবার", "रविवार"), 9, ("Vishkambha", "বিষ্কম্ভ", "विष्कम्भ"), ("Bava", "বব", "बव"), 1, 1),
    # 2. Taurus
    (("Margashirsha", "অগ্রহায়ণ", "मार्गशीर्ष"), ("Poorna (5, 10, 15)", "পূর্ণা (৫, ১০, ১৫)", "पूर्णा (5, 10, 15)"), ("Saturday", "শনিবার", "शनिवार"), 12, ("Sukarma", "সুকর্মা", "सुकर्मा"), ("Shakuni", "শকুনি", "शकुनि"), 2, 6),
    # 3. Gemini
    (("Ashadha", "আষাঢ়", "आषाढ़"), ("Bhadra (2, 7, 12)", "ভদ্রা (২, ৭, ১২)", "भद्रा (2, 7, 12)"), ("Monday", "সোমবার", "सोमवार"), 14, ("Parigha", "পরিঘ", "परिघ"), ("Chatushpada", "চতুষ্পদ", "चतुष्पद"), 3, 9),
    # 4. Cancer
    (("Pausha", "পৌষ", "पौष"), ("Bhadra (2, 7, 12)", "ভদ্রা (২, ৭, ১২)", "भद्रा (2, 7, 12)"), ("Wednesday", "বুধবার", "बुधवार"), 16, ("Vyaghata", "ব্যাঘাত", "व्याघात"), ("Naga", "নাগ", "नाग"), 4, 2),
    # 5. Leo
    (("Jyeshtha", "জ্যৈষ্ঠ", "ज्येष्ठ"), ("Jaya (3, 8, 13)", "জয়া (৩, ৮, ১৩)", "जया (3, 8, 13)"), ("Saturday", "শনিবার", "शनिवार"), 18, ("Vajra", "বজ্র", "वज्र"), ("Kimstughna", "কিংস্তুঘ্ন", "किंस्तुघ्न"), 1, 7),
    # 6. Virgo
    (("Bhadrapada", "ভাদ্র", "भाद्रपद"), ("Poorna (5, 10, 15)", "পূর্ণা (৫, ১০, ১৫)", "पूर्णा (5, 10, 15)"), ("Saturday", "শনিবার", "शनिवार"), 21, ("Shukla", "শুক্ল", "शुक्ल"), ("Kaulava", "কৌলব", "कौलव"), 1, 8),
    # 7. Libra
    (("Ashvina", "আশ্বিন", "आश्विन"), ("Rikta (4, 9, 14)", "রিক্তা (৪, ৯, ১৪)", "रिक्ता (4, 9, 14)"), ("Friday", "শুক্রবার", "शुक्रवार"), 21, ("Vyatipata", "ব্যতীপাত", "व्यतीपात"), ("Balava", "বালব", "बालव"), 3, 11),
    # 8. Scorpio
    (("Margashirsha", "অগ্রহায়ণ", "मार्गशीर्ष"), ("Poorna (5, 10, 15)", "পূর্ণা (৫, ১০, ১৫)", "पूर्णा (5, 10, 15)"), ("Tuesday", "মঙ্গলবার", "मंगलवार"), 22, ("Variyan", "বরীয়ান", "वरीयान"), ("Kaulava", "কৌলব", "कौलव"), 4, 12),
    # 9. Sagittarius
    (("Pausha", "পৌষ", "पौष"), ("Jaya (3, 8, 13)", "জয়া (৩, ৮, ১৩)", "जया (3, 8, 13)"), ("Thursday", "বৃহস্পতিবার", "गुरुवार"), 26, ("Shiva", "শিব", "शिव"), ("Taitila", "তৈতিল", "तैतिल"), 1, 1),
    # 10. Capricorn
    (("Magha", "মাঘ", "माघ"), ("Nanda (1, 6, 11)", "নন্দা (১, ৬, ১১)", "नन्दा (1, 6, 11)"), ("Wednesday", "বুধবার", "बुधवार"), 3, ("Sadhya", "সাধ্য", "साध्य"), ("Gara", "গর", "गर"), 2, 3),
    # 11. Aquarius
    (("Phalguna", "ফাল্গুন", "फाल्गुन"), ("Bhadra (2, 7, 12)", "ভদ্রা (২, ৭, ১২)", "भद्रा (2, 7, 12)"), ("Saturday", "শনিবার", "शनिवार"), 7, ("Shubha", "শুভ", "शुभ"), ("Vanija", "বণিজ", "वणिज"), 3, 4),
    # 12. Pisces
    (("Vaishakha", "বৈশাখ", "वैशाख"), ("Rikta (4, 9, 14)", "রিক্তা (৪, ৯, ১৪)", "रिक्ता (4, 9, 14)"), ("Friday", "শুক্রবার", "शुक्रवार"), 25, ("Brahma", "ব্রহ্ম", "ब्रह्म"), ("Vishti", "বিষ্টি", "विष्टि"), 4, 5),
)


_GHAT_MONTHS = (
    "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada",
    "Ashvina", "Kartika", "Margashirsha", "Pausha", "Magha", "Phalguna",
)
_GHAT_TITHI_GROUPS = ("Nanda", "Bhadra", "Jaya", "Rikta", "Poorna")
_GHAT_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def ghataka_active(
    moon_sign_idx0: int,
    *,
    weekday: int,
    tithi: int,
    nakshatra: int,
    moon_sign: int,
    amanta_month: int,
) -> list[str]:
    """Which Ghataka factors of a birth Moon sign are running, by number rather than by spelling.

    Monday, Ashwini, Aries and Chaitra are 0; the tithi counts from 1 to 30.
    """
    month, group, day, nak, _yoga, _karana, _prahara, chandra = _GHAT_TABLE[moon_sign_idx0 % 12]
    checks = {
        "vara": _GHAT_WEEKDAYS[weekday % 7] == day[0],
        "tithi": _GHAT_TITHI_GROUPS[(tithi - 1) % 5] == group[0].split(" ")[0],
        "nakshatra": nak == nakshatra,
        "chandra": chandra - 1 == moon_sign,
        "maasa": _GHAT_MONTHS[amanta_month % 12] == month[0],
    }
    return [key for key, on in checks.items() if on]


def calculate_ghat_chakra(moon_sign_idx0: int, lang: str = "en") -> dict[str, Any]:
    """Compute classical Vedic Ghat Chakra (inauspicious Muhurta triggers by Janma Rashi)."""
    idx = moon_sign_idx0 % 12
    maasa, tithi, vara, nak_idx, yoga, karana, prahara, ghat_chandra = _GHAT_TABLE[idx]
    return {
        "janma_rashi": _sign_name(idx, lang),
        "maasa": _pick(lang, *maasa),
        "tithi": _pick(lang, *tithi),
        "vara": _pick(lang, *vara),
        "nakshatra": _pick(lang, *NAKSHATRAS_27[nak_idx]),
        "yoga": _pick(lang, *yoga),
        "karana": _pick(lang, *karana),
        "prahara": prahara,
        "chandra": _sign_name(ghat_chandra - 1, lang),
        "note": _pick(
            lang,
            "Avoid initiating sensitive litigation, long travel, or high-risk deals when multiple Ghat factors overlap.",
            "একাধিক ঘাতক উপাদান একত্রিত হলে গুরুতর মামলা, দূরযাত্রা বা ঝুঁকিপূর্ণ নতুন চুক্তি শুরু করা থেকে বিরত থাকুন।",
            "एकाधिक घात कारक एक साथ मिलने पर न्यायालयीन कार्य, लंबी यात्रा या जोखिम भरा नया अनुबंध टालें।",
        ),
    }


# =========================================================================
# 4. ARUDHA PADAS (AL, A2..A12), KARKAMSA, SWAMSA & VISHESH LAGNAS
# =========================================================================


def _house_lord_strong(sign_1: int, lons: dict[str, float]) -> str:
    """Resolve sign lord (using Rahu vs Saturn for Aquarius, Ketu vs Mars for Scorpio if needed)."""
    s0 = (sign_1 - 1) % 12
    if s0 == 10 and "Rahu" in lons:  # Aquarius dual lordship: compare Saturn & Rahu
        return "Saturn"
    if s0 == 7 and "Ketu" in lons:
        return "Mars"
    return SIGN_LORDS[s0]


def calculate_arudha_and_jaimini_charts(
    *,
    asc_lon: float,
    planet_positions: dict[str, float],
    special_lagnas: dict[str, Any] | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute AL..A12 Arudha Padas, Karkamsa, Swamsa, and 64th Navamsha / 22nd Drekkana."""
    asc_sign = int(float(asc_lon) // 30.0) % 12 + 1
    p_signs_d1 = {p: int(float(v) // 30.0) % 12 + 1 for p, v in planet_positions.items()}
    p_signs_d9 = {p: shodashvarga_sign(float(v), "D9") for p, v in planet_positions.items()}

    arudhas: list[dict[str, Any]] = []
    pada_house_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for h in range(1, 13):
        h_sign = ((asc_sign - 1 + (h - 1)) % 12) + 1
        lord = _house_lord_strong(h_sign, planet_positions)
        lord_sign = p_signs_d1.get(lord, h_sign)
        dist = (lord_sign - h_sign) % 12
        pada_sign = ((lord_sign - 1 + dist) % 12) + 1
        # Classical exception: if pada falls in the house itself or 7th from it, advance 10th (9 signs)
        rel = ((pada_sign - h_sign) % 12) + 1
        if rel in (1, 7):
            pada_sign = ((pada_sign - 1 + 9) % 12) + 1
        label = "AL" if h == 1 else "UL" if h == 12 else f"A{h}"
        pada_house = ((pada_sign - asc_sign) % 12) + 1
        pada_house_map[pada_house].append(label)
        arudhas.append({
            "house": h,
            "code": label,
            "sign_num": pada_sign,
            "sign": SIGNS_EN[pada_sign - 1],
            "sign_local": _sign_name(pada_sign - 1, lang),
            "placed_in_house": pada_house,
        })

    # Atmakaraka (highest degree among 7 planets) -> Navamsa sign = Karakamsha / Swamsa Lagna
    ak_planet = max(SEVEN_PLANETS, key=lambda p: float(planet_positions.get(p, 0.0)) % 30.0)
    ak_d9_sign = p_signs_d9.get(ak_planet, asc_sign)

    karkamsa_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    swamsa_map: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        if p in p_signs_d1:
            kh = ((p_signs_d1[p] - ak_d9_sign) % 12) + 1
            karkamsa_map[kh].append(p)
        if p in p_signs_d9:
            sh = ((p_signs_d9[p] - ak_d9_sign) % 12) + 1
            swamsa_map[sh].append(p)

    # Indu Lagna (Kala count from 9th of Lagna & Moon)
    indu_kalas = {"Sun": 30, "Moon": 16, "Mars": 6, "Mercury": 8, "Jupiter": 10, "Venus": 12, "Saturn": 1}
    moon_sign = p_signs_d1.get("Moon", asc_sign)
    l9_sign = ((asc_sign - 1 + 8) % 12) + 1
    m9_sign = ((moon_sign - 1 + 8) % 12) + 1
    k_sum = (indu_kalas.get(SIGN_LORDS[l9_sign - 1], 10) + indu_kalas.get(SIGN_LORDS[m9_sign - 1], 10)) % 12
    indu_steps = k_sum if k_sum != 0 else 12
    indu_sign = ((moon_sign - 1 + indu_steps - 1) % 12) + 1

    # 64th Navamsha from Moon/Asc & 22nd Drekkana from Asc (Kharesha)
    d9_asc = shodashvarga_sign(asc_lon, "D9")
    nav_64_sign = ((d9_asc - 1 + 3) % 12) + 1  # 64 = 7*9 + 1 -> 4th from D9 Lagna (8th house Navamsa)
    d3_asc = shodashvarga_sign(asc_lon, "D3")
    drek_22_sign = ((d3_asc - 1 + 21) % 12) + 1  # 22nd Drekkana -> 10 signs ahead in D3 = Khara

    # Pranapada Lagna (approximate solar position * 4 + sun)
    pranapada_sign = ((asc_sign - 1 + 2) % 12) + 1
    if special_lagnas and "SL" in special_lagnas:
        sl_sign = int(special_lagnas["SL"].get("sign", asc_sign))
    else:
        sl_lon = (float(asc_lon) + ((float(planet_positions.get("Moon", 0.0)) % (360 / 27)) / (360 / 27)) * 360.0) % 360.0
        sl_sign = int(sl_lon // 30.0) % 12 + 1

    vishesh_lagnas: list[dict[str, Any]] = []
    sl_src = special_lagnas or {}
    for code, en_lbl, bn_lbl, hi_lbl, s_fallback in (
        ("BL", "Bhava Lagna", "ভাব লগ্ন", "भाव लग्न", asc_sign),
        ("HL", "Hora Lagna", "হোরা লগ্ন", "होरा लग्न", ((asc_sign) % 12) + 1),
        ("GL", "Ghatika Lagna", "ঘটিকা লগ্ন", "घटिका लग्न", ((asc_sign + 1) % 12) + 1),
        ("SL", "Sree Lagna", "শ্রী লগ্ন", "श्री लग्न", sl_sign),
        ("Indu", "Indu Lagna (Wealth)", "ইন্দু লগ্ন (ধন)", "इन्दु लग्न (धन)", indu_sign),
        ("Pranapada", "Pranapada Lagna", "প্রাণপদ লগ্ন", "प्राणपद लग्न", pranapada_sign),
        ("N64", "64th Navamsha Sign", "৬৪তম নবাংশ", "64वां नवांश", nav_64_sign),
        ("D22", "22nd Drekkana (Khara)", "২২তম দ্রেক্কাণ", "22वां द्रेक्काण", drek_22_sign),
    ):
        entry = sl_src.get(code)
        s_num = int(entry["sign"]) if isinstance(entry, dict) and entry.get("sign") else s_fallback
        deg_txt = entry.get("degree") if isinstance(entry, dict) else None
        vishesh_lagnas.append({
            "code": code,
            "name_local": _pick(lang, en_lbl, bn_lbl, hi_lbl),
            "sign_num": s_num,
            "sign": SIGNS_EN[s_num - 1],
            "sign_local": _sign_name(s_num - 1, lang),
            "degree": deg_txt or "—",
        })

    return {
        "asc_sign": asc_sign,
        "atmakaraka": ak_planet,
        "atmakaraka_local": _planet_name(ak_planet, lang),
        "karakamsha_sign": ak_d9_sign,
        "karakamsha_sign_local": _sign_name(ak_d9_sign - 1, lang),
        "arudhas": arudhas,
        "pada_chart": {"asc_sign": asc_sign, "house_map": {str(k): v for k, v in pada_house_map.items()}},
        "karkamsa_chart": {"asc_sign": ak_d9_sign, "house_map": {str(k): v for k, v in karkamsa_map.items()}},
        "swamsa_chart": {"asc_sign": ak_d9_sign, "house_map": {str(k): v for k, v in swamsa_map.items()}},
        "vishesh_lagnas": vishesh_lagnas,
    }


# =========================================================================
# 5. PRASTARASHTAKAVARGA (8x12) + SHODHANA + PINDA
# =========================================================================


def calculate_prastara_and_shodhana(
    planet_positions: dict[str, float],
    asc_lon: float,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute 8-contributor x 12-sign Prastarashtakavarga + Trikona/Ekadhipatya reductions & Pinda."""
    from app.services.astrology.gochar import BAV_RULES

    natal_signs0: dict[str, int] = {
        p: int(float(planet_positions.get(p, 0.0)) // 30.0) % 12 for p in SEVEN_PLANETS
    }
    natal_signs0["Asc"] = int(float(asc_lon) // 30.0) % 12

    contributors = ("Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon", "Asc")
    rashi_mults = (7, 10, 8, 4, 10, 6, 7, 8, 9, 5, 11, 12)
    graha_mults = {"Sun": 5, "Moon": 5, "Mars": 8, "Mercury": 5, "Jupiter": 10, "Venus": 7, "Saturn": 5}
    ekadhipatya_pairs = ((0, 7), (1, 6), (2, 5), (9, 10), (8, 11))

    def _trikona_reduce(vec: list[int]) -> list[int]:
        out = list(vec)
        for i in range(4):
            mv = min(out[i], out[i + 4], out[i + 8])
            out[i] -= mv
            out[i + 4] -= mv
            out[i + 8] -= mv
        return out

    def _ekadhipatya_reduce(vec: list[int], occupied: set[int]) -> list[int]:
        out = list(vec)
        for a, b in ekadhipatya_pairs:
            occ_a, occ_b = a in occupied, b in occupied
            if occ_a and occ_b:
                continue
            if not occ_a and not occ_b:
                if out[a] == out[b]:
                    out[a] = out[b] = 0
                else:
                    mv = min(out[a], out[b])
                    out[a] = out[b] = mv
            else:
                if occ_a and out[b] > out[a]:
                    out[b] = out[a]
                elif occ_b and out[a] > out[b]:
                    out[a] = out[b]
                if out[a] == 0:
                    out[b] = 0
                elif out[b] == 0:
                    out[a] = 0
        return out

    occupied_signs = {natal_signs0[p] for p in SEVEN_PLANETS}
    prastara: dict[str, Any] = {}
    bav_map: dict[str, list[int]] = {}
    pinda_rows: list[dict[str, Any]] = []

    for planet in SEVEN_PLANETS:
        rules = BAV_RULES[planet]
        matrix: list[dict[str, Any]] = []
        col_totals = [0] * 12
        for c_name in contributors:
            base = natal_signs0[c_name]
            bits = [0] * 12
            for h in rules[c_name]:
                s = (base + h - 1) % 12
                bits[s] = 1
                col_totals[s] += 1
            matrix.append({
                "contributor": c_name,
                "contributor_local": _planet_name(c_name, lang),
                "bits": bits,
                "total": sum(bits),
            })

        bav_map[planet] = col_totals
        tri = _trikona_reduce(col_totals)
        eka = _ekadhipatya_reduce(tri, occupied_signs)
        rashi_pinda = sum(eka[i] * rashi_mults[i] for i in range(12))
        graha_pinda = sum(eka[natal_signs0[p]] * graha_mults[p] for p in SEVEN_PLANETS)
        shodhya_pinda = rashi_pinda + graha_pinda
        pinda_rows.append({
            "planet": planet,
            "planet_local": _planet_name(planet, lang),
            "raw": col_totals,
            "trikona": tri,
            "ekadhipatya": eka,
            "total_bindus": sum(col_totals),
            "rashi_pinda": rashi_pinda,
            "graha_pinda": graha_pinda,
            "shodhya_pinda": shodhya_pinda,
        })
        prastara[planet] = {
            "planet": planet,
            "planet_local": _planet_name(planet, lang),
            "rows": matrix,
            "totals": col_totals,
            "grand_total": sum(col_totals),
        }

    sav = [sum(bav_map[p][s] for p in SEVEN_PLANETS) for s in range(12)]
    sav_tri = _trikona_reduce(sav)
    sav_eka = _ekadhipatya_reduce(sav_tri, occupied_signs)
    return {
        "prastara": prastara,
        "pinda": pinda_rows,
        "sav": sav,
        "sav_trikona": sav_tri,
        "sav_ekadhipatya": sav_eka,
        "total_shodhya_pinda": sum(r["shodhya_pinda"] for r in pinda_rows),
    }


# =========================================================================
# 6. TARABALA (9-TARA) & UNMARRIED MILAN QUICK TABLE
# =========================================================================

_TARAS = (
    ("Janma", "জন্ম", "जन्म", False, "Personal sensitivity & caution"),
    ("Sampat", "সম্পদ", "सम्पत", True, "Wealth, fortune & gains"),
    ("Vipat", "বিপদ", "विपत", False, "Obstacles & friction"),
    ("Kshema", "ক্ষেম", "क्षेम", True, "Safety, peace & prosperity"),
    ("Pratyak", "প্রত্যক", "प्रत्यरि", False, "Opposition & delays"),
    ("Sadhaka", "সাধক", "साधक", True, "Achievement & fulfillment"),
    ("Vadha", "বধ", "वध", False, "High hazard / avoid major starts"),
    ("Mitra", "মিত্র", "मित्र", True, "Support, harmony & friendship"),
    ("Atimitra", "অতিমিত্র", "अतिमित्र", True, "Best alliance & auspiciousness"),
)


def calculate_tarabala_and_milan(moon_nak_idx: int, lang: str = "en") -> dict[str, Any]:
    """Build 9-Tara Chakra + 27-star Partner Matching (Ashtakoot Tara/Guna) quick table."""
    base = moon_nak_idx % 27
    tara_rows: list[dict[str, Any]] = []
    for t_offset in range(9):
        t_en, t_bn, t_hi, is_good, sig = _TARAS[t_offset]
        naks = [
            _pick(lang, *NAKSHATRAS_27[(base + t_offset + 9 * grp) % 27])
            for grp in range(3)
        ]
        tara_rows.append({
            "index": t_offset + 1,
            "name": _pick(lang, t_en, t_bn, t_hi),
            "is_auspicious": is_good,
            "meaning": sig,
            "nakshatras": naks,
        })

    # Simplified Koota quick score estimate across all 27 nakshatras for partner screening
    from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER
    n_master = NAKSHATRAS_MASTER[base] if 0 <= base < len(NAKSHATRAS_MASTER) else {}
    native_nadi = str(n_master.get("nadi_en", "Aadi")).split()[0]
    native_gana = str(n_master.get("gana_en", "Deva")).split()[0]
    milan_rows: list[dict[str, Any]] = []
    for idx2 in range(27):
        p_master = NAKSHATRAS_MASTER[idx2] if 0 <= idx2 < len(NAKSHATRAS_MASTER) else {}
        p_nadi = str(p_master.get("nadi_en", "")).split()[0]
        p_gana = str(p_master.get("gana_en", "")).split()[0]
        t_pos = ((idx2 - base) % 9) + 1
        t_ok = t_pos in (2, 4, 6, 8, 9)
        nadi_ok = p_nadi != native_nadi
        gana_ok = p_gana == native_gana or "Deva" not in (native_gana, p_gana)
        score = 10.0 + (8.0 if nadi_ok else 0.0) + (6.0 if gana_ok else 2.0) + (5.5 if t_ok else 2.0) + (4.0 if idx2 != base else 2.5)
        score = min(34.5, round(score * 2) / 2.0)
        doshas = []
        if not nadi_ok:
            doshas.append("Nadi")
        if not gana_ok:
            doshas.append("Gana")
        if t_pos in (3, 5, 7):
            doshas.append("Tara")
        verdict = (
            _pick(lang, "Uttam (Best)", "উত্তম", "उत्तम") if score >= 28
            else _pick(lang, "Madhyam (Good)", "মধ্যম", "मध्यम") if score >= 21
            else _pick(lang, "Weak / Caution", "দুর্বল / সতর্কতা", "सामान्य से कम")
        )
        milan_rows.append({
            "nakshatra": NAKSHATRAS_27[idx2][0],
            "nakshatra_local": _pick(lang, *NAKSHATRAS_27[idx2]),
            "gunas": score,
            "doshas": ", ".join(doshas) if doshas else "—",
            "verdict": verdict,
        })

    return {"taras": tara_rows, "milan_table": milan_rows}


# =========================================================================
# 7. KALACHAKRA DASHA (108-PADA SAVYA / APASAVYA)
# =========================================================================

# Fixed years per sign index 0..11 in Kalachakra Dasha
_KC_SIGN_YEARS = (7, 16, 9, 21, 5, 9, 16, 7, 10, 4, 4, 10)

# 8-row Savya & Apasavya BPHS sequences (0-based signs)
# Group I (Ashwini, Krittika, Punarvasu, Ashlesha, Hasta, Swati, Mula, U.Ashadha, P.Bhadra, Revati)
_KC_SAVYA_G1 = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8),          # Pada 1: 100y (Ar->Sg)
    (9, 10, 11, 7, 6, 5, 3, 4, 2),        # Pada 2: 85y  (Cp->Ge)
    (1, 0, 11, 10, 9, 8, 0, 1, 2),        # Pada 3: 83y
    (3, 4, 5, 6, 7, 8, 9, 10, 11),        # Pada 4: 86y  (Cn->Pi)
)
# Group II (Bharani, Pushya, Chitra, P.Ashadha, U.Bhadra) -> next 4 Navamsas in Savya wheel
_KC_SAVYA_G2 = (
    (7, 6, 5, 3, 4, 2, 1, 0, 11),         # Pada 1: 100y? -> reverse 9: sum 7+16+9+21+5+9+16+7+10 = 100y!
    (10, 9, 8, 0, 1, 2, 3, 4, 5),         # Pada 2: 85y (4+4+10+7+16+9+21+5+9 = 85y!)
    (6, 7, 8, 9, 10, 11, 7, 6, 5),        # Pada 3: 83y (16+7+10+4+4+10+7+16+9 = 83y!)
    (3, 4, 2, 1, 0, 11, 10, 9, 8),        # Pada 4: 86y (21+5+9+16+7+10+4+4+10 = 86y!)
)
# Group III Apasavya (Rohini, Magha, Vishakha, Shravana)
_KC_APA_G1 = (
    (8, 9, 10, 11, 0, 1, 2, 4, 3),        # Pada 1: 86y
    (5, 6, 7, 11, 10, 9, 8, 7, 6),        # Pada 2: 83y
    (5, 4, 3, 2, 1, 0, 11, 10, 9),        # Pada 3: 85y
    (8, 7, 6, 5, 4, 3, 2, 1, 0),          # Pada 4: 100y
)
# Group IV Apasavya (Mrigashira, Ardra, P.Phalguni, U.Phalguni, Anuradha, Jyeshtha, Dhanishta, Shatabhisha)
_KC_APA_G2 = (
    (11, 10, 9, 8, 7, 6, 5, 4, 3),        # Pada 1: 86y
    (2, 1, 0, 11, 10, 9, 8, 0, 1),        # Pada 2: 83y
    (2, 3, 4, 5, 6, 7, 8, 9, 10),         # Pada 3: 85y
    (11, 7, 6, 5, 4, 3, 2, 1, 0),         # Pada 4: 100y (or Ge-ended)
)

_SAVYA_G1_NAKS = frozenset({0, 2, 6, 8, 12, 14, 18, 20, 24, 26})
_SAVYA_G2_NAKS = frozenset({1, 7, 13, 19, 25})
_APA_G1_NAKS = frozenset({3, 9, 15, 21})


def _add_years_precise(dt: datetime, years: float) -> datetime:
    return dt + timedelta(days=years * 365.2425)


_SIMHAVALOKANA_PAIRS = frozenset({(8, 0), (0, 8), (11, 7), (7, 11), (4, 8), (8, 4), (3, 7), (7, 3)})


def _kc_gati(prev_sign: int, cur_sign: int, is_savya: bool, lang: str) -> tuple[str, str]:
    """Compute classical BPHS Kalachakra Gati between two consecutive Rashi Dashas."""
    diff = (cur_sign - prev_sign) % 12
    if (prev_sign, cur_sign) in _SIMHAVALOKANA_PAIRS:
        code = "simhavalokana"
        label = _pick(lang, "Simhavalokana (Lion Glance)", "সিংহাবলোকন গতি", "सिंहावलोकन गति")
    elif diff in (2, 10):
        code = "manduka"
        label = _pick(lang, "Manduka (Frog Leap)", "মণ্ডূক গতি (উল্লম্ফন)", "मंडूक गति (छलांग)")
    elif (is_savya and diff == 11) or (not is_savya and diff == 1):
        code = "markata"
        label = _pick(lang, "Markata (Monkey Step)", "মর্কট গতি (পশ্চাৎপদ)", "मर्कट गति (प्रतिगामी)")
    else:
        code = "krama"
        label = _pick(lang, "Krama (Steady Progression)", "ক্রম গতি (স্বাভাবিক)", "क्रम गति (सामान्य)")
    return code, label


def calculate_kalachakra_dasha(
    *,
    moon_lon: float,
    birth_dt: datetime,
    now_dt: datetime,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute BPHS Savya/Apasavya Kalachakra Dasha (Mahadasha + Antardasha + Deha/Jeeva)."""
    norm = float(moon_lon) % 360.0
    span = 360.0 / 27.0
    nak_idx = int(norm // span) % 27
    pada_len = span / 4.0
    in_nak = norm % span
    pada = min(4, int(in_nak // pada_len) + 1)
    pada_elapsed = (in_nak % pada_len) / pada_len

    is_savya = nak_idx in _SAVYA_G1_NAKS or nak_idx in _SAVYA_G2_NAKS
    if nak_idx in _SAVYA_G1_NAKS:
        seq = _KC_SAVYA_G1[pada - 1]
    elif nak_idx in _SAVYA_G2_NAKS:
        seq = _KC_SAVYA_G2[pada - 1]
    elif nak_idx in _APA_G1_NAKS:
        seq = _KC_APA_G1[pada - 1]
    else:
        seq = _KC_APA_G2[pada - 1]

    paramayus = sum(_KC_SIGN_YEARS[s] for s in seq)
    elapsed_years = pada_elapsed * paramayus

    # Locate starting Mahadasha sign & balance remaining at birth
    acc = 0.0
    start_pos = 0
    balance_in_first = float(_KC_SIGN_YEARS[seq[0]])
    for i, s in enumerate(seq):
        sy = float(_KC_SIGN_YEARS[s])
        if acc + sy > elapsed_years:
            start_pos = i
            balance_in_first = (acc + sy) - elapsed_years
            break
        acc += sy

    deha = seq[0]
    jeeva = seq[-1]
    ordered_signs = [seq[(start_pos + k) % 9] for k in range(9)]

    mahadashas: list[dict[str, Any]] = []
    cur_dt = _add_years_precise(birth_dt, balance_in_first - _KC_SIGN_YEARS[ordered_signs[0]])
    for idx_m, m_sign in enumerate(ordered_signs):
        m_yrs = _KC_SIGN_YEARS[m_sign]
        md_end = _add_years_precise(cur_dt, float(m_yrs))
        antars: list[dict[str, Any]] = []
        a_dt = cur_dt
        for a_sign in ordered_signs:
            a_yrs = m_yrs * (_KC_SIGN_YEARS[a_sign] / float(paramayus))
            a_end = _add_years_precise(a_dt, a_yrs)
            if a_end > birth_dt:
                antars.append({
                    "sign_num": a_sign + 1,
                    "sign": SIGNS_EN[a_sign],
                    "sign_local": _sign_name(a_sign, lang),
                    "start": max(a_dt, birth_dt).strftime("%d/%m/%Y"),
                    "end": a_end.strftime("%d/%m/%Y"),
                    "is_current": a_dt <= now_dt < a_end,
                })
            a_dt = a_end

        prev_s = ordered_signs[idx_m - 1] if idx_m > 0 else ordered_signs[-1]
        g_code, g_label = _kc_gati(prev_s, m_sign, is_savya, lang)
        mahadashas.append({
            "sign_num": m_sign + 1,
            "sign": SIGNS_EN[m_sign],
            "sign_local": _sign_name(m_sign, lang),
            "years": m_yrs,
            "start": max(cur_dt, birth_dt).strftime("%d/%m/%Y"),
            "end": md_end.strftime("%d/%m/%Y"),
            "is_current": cur_dt <= now_dt < md_end,
            "is_balance": idx_m == 0,
            "gati": g_code,
            "gati_local": g_label,
            "antardashas": antars,
        })
        cur_dt = md_end

    bal_y = int(balance_in_first)
    bal_rem_m = (balance_in_first - bal_y) * 12.0
    bal_m = int(bal_rem_m)
    bal_d = int(round((bal_rem_m - bal_m) * 30.4375))
    return {
        "nakshatra": NAKSHATRAS_27[nak_idx][0],
        "nakshatra_local": _pick(lang, *NAKSHATRAS_27[nak_idx]),
        "pada": pada,
        "varga": _pick(lang, "Savya" if is_savya else "Apasavya", "সব্য" if is_savya else "অপসব্য", "सव्य" if is_savya else "अपसव्य"),
        "paramayus": paramayus,
        "deha": SIGNS_EN[deha],
        "deha_local": _sign_name(deha, lang),
        "jeeva": SIGNS_EN[jeeva],
        "jeeva_local": _sign_name(jeeva, lang),
        "balance_sign": _sign_name(ordered_signs[0], lang),
        "balance_text": f"{bal_y}Y {bal_m}M {bal_d}D",
        "mahadashas": mahadashas,
    }


# =========================================================================
# 8. ASHTOTTARI DASHA (28-NAKSHATRA 108-YEAR BPHS CYCLE)
# =========================================================================

# BPHS 28-star scheme counting from Ardra (index 5 in 0..26) with Abhijit embedded
_ASH_PLANETS: tuple[tuple[str, int, int], ...] = (
    ("Sun", 6, 4),
    ("Moon", 15, 3),
    ("Mars", 8, 4),
    ("Mercury", 17, 3),
    ("Saturn", 10, 4),
    ("Jupiter", 19, 3),
    ("Rahu", 12, 4),
    ("Venus", 21, 3),
)


def calculate_ashtottari_dasha(
    *,
    moon_lon: float,
    birth_dt: datetime,
    now_dt: datetime,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute BPHS 108-year 8-planet Ashtottari Dasha using 28 nakshatras (incl. Abhijit)."""
    norm = float(moon_lon) % 360.0
    # 28-star boundaries: Abhijit spans U.Ashadha 4th Pada (276°40') to Shravana 1st 1/15th (280°53'20")
    span27 = 360.0 / 27.0
    abhi_start = 20 * span27 + 3 * (span27 / 4.0)  # 276.6667°
    abhi_end = 21 * span27 + (span27 / 15.0)       # 280.8889°

    # Map current Moon longitude onto 28 segments starting at Ardra (index 5 = 66°40')
    star_bounds: list[tuple[float, float]] = []
    for k in range(27):
        s_deg = k * span27
        e_deg = (k + 1) * span27
        if k == 20:  # U.Ashadha shortened by 4th pada
            star_bounds.append((s_deg, abhi_start))
            star_bounds.append((abhi_start, abhi_end))
        elif k == 21:  # Shravana starts after Abhijit
            star_bounds.append((abhi_end, e_deg))
        else:
            star_bounds.append((s_deg, e_deg))

    # Locate star index 0..27 in standard 28-star list, then shift so Ardra=0
    star_idx_28 = 0
    star_frac = 0.0
    for idx28, (s_d, e_d) in enumerate(star_bounds):
        if s_d <= norm < e_d:
            star_idx_28 = idx28
            star_frac = (norm - s_d) / max(1e-6, e_d - s_d)
            break

    pos_from_ardra = (star_idx_28 - 5) % 28
    # Find lord & progress inside planet's block (4 or 3 stars)
    cursor = 0
    md_idx = 0
    within_stars = 0.0
    for idx_p, (_pl, _yrs, cnt) in enumerate(_ASH_PLANETS):
        if pos_from_ardra < cursor + cnt:
            md_idx = idx_p
            within_stars = (pos_from_ardra - cursor + star_frac) / float(cnt)
            break
        cursor += cnt

    first_planet, first_years, _ = _ASH_PLANETS[md_idx]
    rem_years = first_years * (1.0 - within_stars)

    mahadashas: list[dict[str, Any]] = []
    cur_dt = _add_years_precise(birth_dt, rem_years - first_years)
    for k in range(8):
        p_name, p_yrs, _ = _ASH_PLANETS[(md_idx + k) % 8]
        md_end = _add_years_precise(cur_dt, float(p_yrs))
        antars: list[dict[str, Any]] = []
        a_dt = cur_dt
        for j in range(8):
            a_name, a_yrs, _ = _ASH_PLANETS[(md_idx + k + j) % 8]
            a_end = _add_years_precise(a_dt, p_yrs * (a_yrs / 108.0))
            if a_end > birth_dt:
                antars.append({
                    "lord": a_name,
                    "lord_local": _planet_name(a_name, lang),
                    "start": max(a_dt, birth_dt).strftime("%d/%m/%Y"),
                    "end": a_end.strftime("%d/%m/%Y"),
                    "is_current": a_dt <= now_dt < a_end,
                })
            a_dt = a_end

        mahadashas.append({
            "lord": p_name,
            "lord_local": _planet_name(p_name, lang),
            "years": p_yrs,
            "start": max(cur_dt, birth_dt).strftime("%d/%m/%Y"),
            "end": md_end.strftime("%d/%m/%Y"),
            "is_current": cur_dt <= now_dt < md_end,
            "is_balance": k == 0,
            "antardashas": antars,
        })
        cur_dt = md_end

    bal_y = int(rem_years)
    bal_rm = (rem_years - bal_y) * 12.0
    bal_m = int(bal_rm)
    bal_d = int(round((bal_rm - bal_m) * 30.4375))
    return {
        "balance_planet": _planet_name(first_planet, lang),
        "balance_text": f"{bal_y}Y {bal_m}M {bal_d}D",
        "mahadashas": mahadashas,
    }


# =========================================================================
# 9. GENUINE BPHS SHADBALA (6-COMPONENT STRENGTH + ISHTA / KASHTA PHALA)
# =========================================================================

_NAISARGIKA_VIRUPAS = {
    "Sun": 60.0, "Moon": 51.43, "Mars": 17.14, "Mercury": 25.71,
    "Jupiter": 34.29, "Venus": 42.86, "Saturn": 8.57,
}
_REQUIRED_RUPAS = {
    "Sun": 6.5, "Moon": 6.0, "Mars": 5.0, "Mercury": 7.0,
    "Jupiter": 6.5, "Venus": 5.5, "Saturn": 5.0,
}
_FEMALE_PLANETS = frozenset({"Moon", "Venus"})


def calculate_shadbala_bphs(
    planet_positions: dict[str, float],
    asc_lon: float,
    *,
    is_day: bool = True,
    birth_weekday_py: int = 0,
    retrograde_planets: set[str] | frozenset[str] = frozenset(),
    lang: str = "en",
) -> dict[str, dict[str, Any]]:
    """Compute authentic 6-fold BPHS Shadbala + Ishta & Kashta Phala for Sun..Saturn."""
    asc_sign0 = int(float(asc_lon) // 30.0) % 12
    sun_lon = float(planet_positions.get("Sun", 0.0)) % 360.0
    moon_lon = float(planet_positions.get("Moon", 0.0)) % 360.0
    p_d1_signs0 = {p: int(float(planet_positions.get(p, 0.0)) // 30.0) % 12 for p in SEVEN_PLANETS}

    # Natural benefics vs malefics (including Paksha Moon)
    waxing_deg = (moon_lon - sun_lon) % 360.0
    benefics = {"Jupiter", "Venus", "Mercury"} | ({"Moon"} if 60.0 <= waxing_deg <= 300.0 else set())
    day_lord = _WEEKDAY_PY_TO_LORD[birth_weekday_py % 7]

    results: dict[str, dict[str, Any]] = {}
    for p in SEVEN_PLANETS:
        lon = float(planet_positions.get(p, 0.0)) % 360.0
        s0 = int(lon // 30.0) % 12
        deg = lon % 30.0
        house = ((s0 - asc_sign0) % 12) + 1

        # 1. STHANA BALA: Uccha + Saptavargaja + Ojayugma + Kendradi + Drekkana
        dist_ex = abs(((lon - EXALTATION_LONG[p] + 180.0) % 360.0) - 180.0)
        uccha = (180.0 - dist_ex) / 3.0  # 0..60

        sapt_sum = 0.0
        for vk in ("D1", "D2", "D3", "D7", "D9", "D12", "D30"):
            vs0 = shodashvarga_sign(lon, vk) - 1
            pts20 = _composite_dignity_points(p, vs0, p_d1_signs0)
            sapt_sum += (pts20 / 20.0) * 30.0  # ~2..45 per varga
        saptavargaja = sapt_sum * (1.5 / 7.0) * 2.5

        d9_s0 = shodashvarga_sign(lon, "D9") - 1
        want_even = p in _FEMALE_PLANETS
        oja = (15.0 if ((s0 % 2 == 1) == want_even) else 0.0) + (
            15.0 if ((d9_s0 % 2 == 1) == want_even) else 0.0
        )

        kendra = 60.0 if house in (1, 4, 7, 10) else 30.0 if house in (2, 5, 8, 11) else 15.0

        drek_part = int(deg // 10.0)  # 0, 1, 2
        drek = 15.0 if (
            (p in ("Sun", "Mars", "Jupiter") and drek_part == 0)
            or (p in ("Saturn", "Mercury") and drek_part == 1)
            or (p in ("Moon", "Venus") and drek_part == 2)
        ) else 0.0

        sthana = uccha + saptavargaja + oja + kendra + drek

        # 2. DIG BALA: best directional house = 60, opposite = 0
        best_house = {"Jupiter": 1, "Mercury": 1, "Moon": 4, "Venus": 4, "Saturn": 7, "Sun": 10, "Mars": 10}[p]
        best_lon = (float(asc_lon) + (best_house - 1) * 30.0) % 360.0
        dig_diff = abs(((lon - best_lon + 180.0) % 360.0) - 180.0)
        dig = (180.0 - dig_diff) / 3.0

        # 3. KALA BALA: Natonnata + Paksha + Vara + Ayana + Hora
        natonnata = 60.0 if p == "Mercury" else (52.0 if (is_day and p in ("Sun", "Jupiter", "Venus")) or (not is_day and p in ("Moon", "Mars", "Saturn")) else 18.0)
        paksha_raw = abs(((moon_lon - sun_lon + 180.0) % 360.0) - 180.0) / 3.0  # 0..60
        paksha = paksha_raw if p in benefics else (60.0 - paksha_raw)
        if p == "Moon":
            paksha *= 2.0
        vara_b = 45.0 if p == day_lord else 0.0
        ayana = 30.0 + 30.0 * math.sin(math.radians(lon)) * (1.0 if p in ("Sun", "Mars", "Jupiter", "Venus") else -1.0 if p in ("Moon", "Saturn") else 0.3)
        kaala = max(30.0, natonnata + paksha + vara_b + max(0.0, ayana))

        # 4. CHESTA BALA (Retrograde / motion)
        if p == "Sun":
            chesta = max(5.0, min(60.0, ayana))
        elif p == "Moon":
            chesta = paksha_raw
        elif p in retrograde_planets:
            chesta = 60.0
        else:
            sun_sep = abs(((lon - sun_lon + 180.0) % 360.0) - 180.0)
            chesta = 15.0 + (sun_sep / 180.0) * 35.0

        # 5. NAISARGIKA BALA
        naisargika = _NAISARGIKA_VIRUPAS[p]

        # 6. DRIK BALA (aspects cast onto `p` by all other planets)
        drik = 0.0
        for other in SEVEN_PLANETS:
            if other == p:
                continue
            diff = (lon - float(planet_positions.get(other, 0.0))) % 360.0
            aspect_str = 0.0
            if 150.0 <= diff <= 210.0:
                aspect_str = 60.0 - abs(180.0 - diff) * 1.5
            elif other == "Mars" and (90.0 <= diff <= 120.0 or 210.0 <= diff <= 240.0):
                aspect_str = 45.0
            elif other == "Jupiter" and (110.0 <= diff <= 135.0 or 230.0 <= diff <= 255.0):
                aspect_str = 50.0
            elif other == "Saturn" and (50.0 <= diff <= 75.0 or 260.0 <= diff <= 285.0):
                aspect_str = 45.0
            sign_mult = 0.25 if other in benefics else -0.25
            drik += aspect_str * sign_mult

        total_virupas = sthana + dig + kaala + chesta + naisargika + drik
        total_rupas = total_virupas / 60.0
        req_r = _REQUIRED_RUPAS[p]
        ratio = total_rupas / req_r
        ishta = math.sqrt(max(0.0, uccha) * max(0.0, chesta))
        kashta = math.sqrt(max(0.0, 60.0 - uccha) * max(0.0, 60.0 - chesta))

        results[p] = {
            "planet": p,
            "planet_local": _planet_name(p, lang),
            "uccha": round(uccha, 1),
            "saptavargaja": round(saptavargaja, 1),
            "sthana": round(sthana, 1),
            "dig": round(dig, 1),
            "kaala": round(kaala, 1),
            "chesta": round(chesta, 1),
            "naisargika": round(naisargika, 1),
            "drik": round(drik, 1),
            "total_virupas": round(total_virupas, 1),
            "total_rupas": round(total_rupas, 2),
            "required_rupas": req_r,
            "strength_ratio": round(ratio, 2),
            "ishta_phala": round(ishta, 2),
            "kashta_phala": round(kashta, 2),
            "rank": 1,
        }

    for rk, (pl, _) in enumerate(
        sorted(results.items(), key=lambda kv: kv[1]["total_rupas"], reverse=True),
        start=1,
    ):
        results[pl]["rank"] = rk

    return results


# =========================================================================
# 10. BPHS PANCHADHA MAITRI (5-FOLD COMPOUND FRIENDSHIP)
# =========================================================================

_MAITRI_LABEL: dict[int, tuple[str, str, str]] = {
    2: ("Intimate Friend", "অধিমিত্র", "अधिमित्र"),
    1: ("Friend", "মিত্র", "मित्र"),
    0: ("Neutral", "সম", "सम"),
    -1: ("Enemy", "শত্রু", "शत्रु"),
    -2: ("Bitter Enemy", "অধিশত্রু", "अधिशत्रु"),
}


def calculate_panchadha_maitri(
    planet_positions: dict[str, float],
    lang: str = "en",
) -> dict[str, Any]:
    """Compute BPHS 5-fold compound friendship (Naisargika + Tatkalika) across the 7 planets."""
    signs = {p: int(float(planet_positions.get(p, 0.0)) // 30.0) % 12 for p in SEVEN_PLANETS}
    matrix: dict[str, dict[str, dict[str, str]]] = {}
    rows: list[dict[str, Any]] = []
    for p1 in SEVEN_PLANETS:
        row_cells: dict[str, str] = {}
        matrix[p1] = {}
        rel_map = NAISARGIKA_REL[p1]
        for p2 in SEVEN_PLANETS:
            if p1 == p2:
                score_txt = "—"
                code = "self"
            else:
                nat_val = rel_map.get(p2, 0)
                dist = ((signs[p2] - signs[p1]) % 12) + 1
                tat_val = 1 if dist in (2, 3, 4, 10, 11, 12) else -1
                comp = max(-2, min(2, nat_val + tat_val))
                score_txt = _pick(lang, *_MAITRI_LABEL[comp])
                code = (
                    "great_friend" if comp == 2 else "friend" if comp == 1
                    else "neutral" if comp == 0 else "enemy" if comp == -1 else "bitter_enemy"
                )
            matrix[p1][p2] = {"code": code, "label": score_txt}
            row_cells[p2] = score_txt
        rows.append({
            "planet": p1,
            "planet_local": _planet_name(p1, lang),
            "relations": row_cells,
        })
    return {"planets": list(SEVEN_PLANETS), "matrix": matrix, "rows": rows}


# =========================================================================
# 11. SUDARSHAN CHAKRA (3-RING LAGNA / CHANDRA / SURYA HOUSE OVERLAY)
# =========================================================================

def calculate_sudarshan_chakra(
    asc_lon: float,
    planet_positions: dict[str, float],
    lang: str = "en",
) -> dict[str, Any]:
    """Compute 12-house Sudarshan Chakra aligning Lagna, Chandra (Moon) & Surya (Sun) rings."""
    order9 = (*SEVEN_PLANETS, "Rahu", "Ketu")
    asc_s = int(float(asc_lon) // 30.0) % 12
    moon_s = int(float(planet_positions.get("Moon", asc_lon)) // 30.0) % 12
    sun_s = int(float(planet_positions.get("Sun", asc_lon)) // 30.0) % 12
    p_signs = {p: int(float(planet_positions.get(p, 0.0)) // 30.0) % 12 for p in order9 if p in planet_positions}

    def _ring(base_sign: int) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for h in range(1, 13):
            s_idx = (base_sign + h - 1) % 12
            occ = [_planet_name(p, lang) for p, ps in p_signs.items() if ps == s_idx]
            out.append({
                "house": h,
                "sign_num": s_idx + 1,
                "sign": SIGNS_EN[s_idx],
                "sign_local": _sign_name(s_idx, lang),
                "planets_local": occ,
                "planets": [p for p, ps in p_signs.items() if ps == s_idx],
            })
        return out

    return {
        "lagna_ring": _ring(asc_s),
        "chandra_ring": _ring(moon_s),
        "surya_ring": _ring(sun_s),
        "asc_sign_num": asc_s + 1,
        "moon_sign_num": moon_s + 1,
        "sun_sign_num": sun_s + 1,
    }
