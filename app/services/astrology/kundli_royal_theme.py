"""Shared Royal Maroon-Gold Kundli PDF Theme (Cover Page + Inner Palette) for EN / BN / HI.

Provides:
1. Astronomical cover metadata (`compute_royal_cover_metadata`): lunar month (Maas),
   birth Prahar, Janmakshara (Namakshar), Avakhada & Panchang details in EN/BN/HI.
2. Vector ornament & scalloped North Indian Kundli chart drawing for both
   PyMuPDF (`bn` / `hi`) and ReportLab (`en`) so all 3 languages share an identical,
   print-grade traditional Panjika aesthetic.
"""

from __future__ import annotations

import html
import io
import math
import os
from datetime import datetime
from typing import Any

import pymupdf
from reportlab.lib import colors
from reportlab.platypus import Flowable

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/kundli_template")
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/fonts")

ROYAL_COVER_BG_PATH = os.path.join(ASSET_DIR, "royal_cover_bg.jpg")
ROYAL_INNER_BG_PATH = os.path.join(ASSET_DIR, "royal_inner_bg.jpg")
ROYAL_GANESHA_PATH = os.path.join(ASSET_DIR, "royal_ganesha.png")
ROYAL_SARASWATI_PATH = os.path.join(ASSET_DIR, "royal_saraswati.png")
ROYAL_OM_PATH = os.path.join(ASSET_DIR, "royal_om.png")
ROYAL_OM_GOLD_PATH = os.path.join(ASSET_DIR, "royal_om_gold.png")
ROYAL_SWASTIKA_PATH = os.path.join(ASSET_DIR, "royal_swastika.png")
DIVINLINK_LOGO_PATH = os.path.join(ASSET_DIR, "divinlink_logo.png")

# Palette constants (RGB 0..1 for PyMuPDF, Hex for CSS / ReportLab)
MAROON_HEX = "#6E1515"
MAROON_DARK_HEX = "#4E1212"
GOLD_DARK_HEX = "#8B5A00"
GOLD_MED_HEX = "#B6862C"
GOLD_LIGHT_HEX = "#FBF2DC"
PARCHMENT_HEX = "#FBF5E6"
INK_HEX = "#2A1510"

MAROON_RGB = (110 / 255.0, 21 / 255.0, 21 / 255.0)
MAROON_DARK_RGB = (78 / 255.0, 18 / 255.0, 18 / 255.0)
GOLD_DARK_RGB = (156 / 255.0, 107 / 255.0, 25 / 255.0)
GOLD_MED_RGB = (196 / 255.0, 150 / 255.0, 59 / 255.0)
CREAM_FILL_RGB = (252 / 255.0, 246 / 255.0, 231 / 255.0)
CARD_FILL_RGB = (250 / 255.0, 240 / 255.0, 216 / 255.0)
INK_RGB = (42 / 255.0, 21 / 255.0, 16 / 255.0)

_HINDU_MONTHS = [
    {"en": "Chaitra", "bn": "চৈত্র", "hi": "चैत्र"},
    {"en": "Vaishakha", "bn": "বৈশাখ", "hi": "वैशाख"},
    {"en": "Jyeshtha", "bn": "জ্যৈষ্ঠ", "hi": "ज्येष्ठ"},
    {"en": "Ashadha", "bn": "আষাঢ়", "hi": "आषाढ़"},
    {"en": "Shravana", "bn": "শ্রাবণ", "hi": "श्रावण"},
    {"en": "Bhadrapada", "bn": "ভাদ্র", "hi": "भाद्रपद"},
    {"en": "Ashvina", "bn": "আশ্বিন", "hi": "अश्विन"},
    {"en": "Kartika", "bn": "কার্তিক", "hi": "कार्तिक"},
    {"en": "Margashirsha", "bn": "অগ্রহায়ণ", "hi": "मार्गशीर्ष"},
    {"en": "Pausha", "bn": "পৌষ", "hi": "पौष"},
    {"en": "Magha", "bn": "মাঘ", "hi": "माघ"},
    {"en": "Phalguna", "bn": "ফাল্গুন", "hi": "फाल्गुन"},
]

_RASHI_TRI = [
    {"en": "Aries (Mesha)", "bn": "মেষ", "hi": "मेष"},
    {"en": "Taurus (Vrishabha)", "bn": "বৃষ", "hi": "वृषभ"},
    {"en": "Gemini (Mithuna)", "bn": "মিথুন", "hi": "मिथुन"},
    {"en": "Cancer (Karka)", "bn": "কর্কট", "hi": "कर्क"},
    {"en": "Leo (Simha)", "bn": "সিংহ", "hi": "सिंह"},
    {"en": "Virgo (Kanya)", "bn": "কন্যা", "hi": "कन्या"},
    {"en": "Libra (Tula)", "bn": "তুলা", "hi": "तुला"},
    {"en": "Scorpio (Vrishchika)", "bn": "বৃশ্চিক", "hi": "वृश्चिक"},
    {"en": "Sagittarius (Dhanu)", "bn": "ধনু", "hi": "धनु"},
    {"en": "Capricorn (Makara)", "bn": "মকর", "hi": "मकर"},
    {"en": "Aquarius (Kumbha)", "bn": "কুম্ভ", "hi": "कुंभ"},
    {"en": "Pisces (Meena)", "bn": "মীন", "hi": "मीन"},
]

_PLANET_TRI = {
    "Sun": {"en": "Sun (Surya)", "bn": "সূর্য", "hi": "सूर्य"},
    "Moon": {"en": "Moon (Chandra)", "bn": "চন্দ্র", "hi": "चन्द्र"},
    "Mars": {"en": "Mars (Mangal)", "bn": "মঙ্গল", "hi": "मंगल"},
    "Mercury": {"en": "Mercury (Budha)", "bn": "বুধ", "hi": "बुध"},
    "Jupiter": {"en": "Jupiter (Guru)", "bn": "বৃহস্পতি", "hi": "बृहस्पति"},
    "Venus": {"en": "Venus (Shukra)", "bn": "শুক্র", "hi": "शुक्र"},
    "Saturn": {"en": "Saturn (Shani)", "bn": "শনি", "hi": "शनि"},
    "Rahu": {"en": "Rahu", "bn": "রাহু", "hi": "राहु"},
    "Ketu": {"en": "Ketu", "bn": "কেতু", "hi": "केतु"},
}

_PLANET_SHORT_EN = {
    "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me",
    "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke",
}

_PLANET_SHORT_BN = {
    "Sun": "সূর্য", "Moon": "চন্দ্র", "Mars": "মঙ্গল", "Mercury": "বুধ",
    "Jupiter": "বৃহ", "Venus": "শুক্র", "Saturn": "শনি", "Rahu": "রাহু", "Ketu": "কেতু",
}

_PLANET_SHORT_HI = {
    "Sun": "सूर्य", "Moon": "चन्द्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु",
}

_WEEKDAY_TRI = {
    0: {"en": "Monday", "bn": "সোমবার", "hi": "सोमवार"},
    1: {"en": "Tuesday", "bn": "মঙ্গলবার", "hi": "मंगलवार"},
    2: {"en": "Wednesday", "bn": "বুধবার", "hi": "बुधवार"},
    3: {"en": "Thursday", "bn": "বৃহস্পতিবার", "hi": "गुरुवार"},
    4: {"en": "Friday", "bn": "শুক্রবার", "hi": "शुक्रवार"},
    5: {"en": "Saturday", "bn": "শনিবার", "hi": "शनिवार"},
    6: {"en": "Sunday", "bn": "রবিবার", "hi": "रविवार"},
}

_WEEKDAY_EN_MAP = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}


def loc_digits(val: Any, lang: str) -> str:
    s = str(val)
    if lang == "bn":
        return s.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    if lang == "hi":
        return s.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
    return s


def _parse_hms_minutes(hms: str | None, fallback_min: float) -> float:
    if not hms:
        return fallback_min
    try:
        parts = [int(p) for p in str(hms).strip().split(":")[:3]]
        h = parts[0] if len(parts) >= 1 else 0
        m = parts[1] if len(parts) >= 2 else 0
        s = parts[2] if len(parts) >= 3 else 0
        return h * 60.0 + m + s / 60.0
    except Exception:
        return fallback_min


def compute_prahar(birth_tm_str: str, sunrise_str: str | None, sunset_str: str | None, lang: str) -> str:
    """Compute Vedic 8-Prahar period (1..4 Day / 1..4 Night) from birth time and sunrise/sunset."""
    sr = _parse_hms_minutes(sunrise_str, 6 * 60.0)
    ss = _parse_hms_minutes(sunset_str, 18 * 60.0)
    if ss <= sr:
        ss = sr + 12 * 60.0
    bt = _parse_hms_minutes(birth_tm_str, 12 * 60.0)

    if sr <= bt < ss:
        day_len = max(60.0, ss - sr)
        idx = min(4, int((bt - sr) / (day_len / 4.0)) + 1)
        if lang == "bn":
            return f"{loc_digits(idx, lang)}ম প্রহর (দিন)"
        if lang == "hi":
            return f"{loc_digits(idx, lang)} प्रहर (दिन)"
        return f"Prahar {idx} (Day)"

    night_len = max(60.0, 24 * 60.0 - (ss - sr))
    elapsed = (bt - ss) if bt >= ss else (bt + 24 * 60.0 - ss)
    idx = min(4, int(elapsed / (night_len / 4.0)) + 1)
    if lang == "bn":
        return f"{loc_digits(idx, lang)}ম প্রহর (রাত্রি)"
    if lang == "hi":
        return f"{loc_digits(idx, lang)} प्रहर (रात्रि)"
    return f"Prahar {idx} (Night)"


def compute_lunar_maas(
    payload: Any,
    sun_lon: float,
    moon_lon: float,
    lang: str,
) -> str:
    """Compute Amanta Hindu lunar month name cleanly from sidereal ephemeris or sun-moon phase."""
    try:
        from app.services.astrology.ephemeris import swe

        y = int(getattr(payload, "year", 2000))
        m = int(getattr(payload, "month", 1))
        d = int(getattr(payload, "day", 1))
        h = int(getattr(payload, "hour", 12) or 12)
        mi = int(getattr(payload, "minute", 0) or 0)
        tz = float(getattr(payload, "timezone", 5.5) or 5.5)
        jd_birth = swe.julday(y, m, d, h + mi / 60.0 - tz)
        swe.set_sid_mode(swe.SIDM_LAHIRI)

        def _diff(jd_v: float) -> float:
            s_l = swe.calc_ut(jd_v, swe.SUN, swe.FLG_SIDEREAL)[0][0]
            m_l = swe.calc_ut(jd_v, swe.MOON, swe.FLG_SIDEREAL)[0][0]
            return (m_l - s_l) % 360.0

        def _refine_nm(jd_est: float) -> float:
            lo, hi = jd_est - 2.0, jd_est + 2.0
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                if _diff(mid) > 180.0:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)

        phase = _diff(jd_birth)
        nm_prev = _refine_nm(jd_birth - phase / 12.19075)
        nm_next = _refine_nm(jd_birth + ((360.0 - phase) % 360.0) / 12.19075)
        sun_prev = swe.calc_ut(nm_prev, swe.SUN, swe.FLG_SIDEREAL)[0][0]
        sun_next = swe.calc_ut(nm_next, swe.SUN, swe.FLG_SIDEREAL)[0][0]
        # Amanta month containing `jd_birth` takes its name from the solar rashi at its ending New Moon;
        # an Adhika (intercalary) month has two New Moons in the same sign and borrows the upcoming Nija month.
        amanta_idx = int(sun_next / 30.0) % 12
        is_adhika = (int(sun_prev / 30.0) % 12) == amanta_idx and abs(nm_next - nm_prev) > 25.0
        month_idx = (amanta_idx + 1) % 12 if is_adhika else amanta_idx
        base = _HINDU_MONTHS[month_idx][lang if lang in ("en", "bn", "hi") else "en"]
        if is_adhika:
            pref = {"en": "Adhika ", "bn": "অধিক ", "hi": "अधिक "}[lang]
            return f"{pref}{base}"
        return base
    except Exception:
        # Fast geometric approximation from sidereal Sun & Moon longitudes
        phase = (moon_lon - sun_lon) % 360.0
        days_to_nm = (360.0 - phase) / 12.19075
        sun_at_nm = (sun_lon + days_to_nm * 0.9856) % 360.0
        idx = int(sun_at_nm / 30.0) % 12
        return _HINDU_MONTHS[idx][lang if lang in ("en", "bn", "hi") else "en"]


def compute_royal_cover_metadata(
    *,
    payload: Any,
    kd: dict[str, Any],
    c_name: str,
    birth_dt_str: str,
    birth_tm_str: str,
    planet_positions: dict[str, float],
    d1_asc_sign: int,
    moon_sign: int,
    lang: str,
    tr_nak_fn: Any = None,
    tr_tithi_fn: Any = None,
    tr_avakhada_fn: Any = None,
) -> dict[str, str]:
    """Assemble all localized Cover Page fields matching the reference Kundli template."""
    l_key = lang if lang in ("en", "bn", "hi") else "en"
    pi = kd.get("planetary_info", {}) or {}
    pos = kd.get("astro_positions", {}) or {}
    pd = kd.get("personal_details", {}) or {}
    ai = kd.get("astronomical_info", {}) or {}
    av = kd.get("avakhada_chakra", {}) or {}

    # Date formatting DD-MM-YYYY
    try:
        dt_obj = datetime(int(payload.year), int(payload.month), int(payload.day))
        date_fmt = loc_digits(dt_obj.strftime("%d-%m-%Y"), l_key)
        wday_idx = dt_obj.weekday()
    except Exception:
        date_fmt = loc_digits(birth_dt_str, l_key)
        w_str = str(pd.get("vedic_day", "")).strip().lower()
        wday_idx = _WEEKDAY_EN_MAP.get(w_str, 0)

    vara_val = _WEEKDAY_TRI.get(wday_idx, _WEEKDAY_TRI[0])[l_key]

    # Time formatting cleanly with Hr / Min label or AM/PM
    try:
        hh = int(getattr(payload, "hour", 12) or 0)
        mm = int(getattr(payload, "minute", 0) or 0)
        per = str(getattr(payload, "period", "") or "").upper()
        if per == "PM" and hh < 12:
            hh_24 = hh + 12
        elif per == "AM" and hh == 12:
            hh_24 = 0
        else:
            hh_24 = hh
        ampm = "PM" if hh_24 >= 12 else "AM"
        hh_12 = hh_24 % 12 or 12
        if l_key == "bn":
            if 4 <= hh_24 < 6:
                bn_part = "ভোর"
            elif 6 <= hh_24 < 12:
                bn_part = "পূর্বাহ্ণ"
            elif 12 <= hh_24 < 17:
                bn_part = "অপরাহ্ণ"
            elif 17 <= hh_24 < 19:
                bn_part = "সন্ধ্যা"
            else:
                bn_part = "রাত্রি"
            time_fmt = f"{loc_digits(f'{hh_12:02d}', l_key)} ঘ. {loc_digits(f'{mm:02d}', l_key)} মি. ({bn_part})"
        elif l_key == "hi":
            if 4 <= hh_24 < 12:
                hi_part = "प्रातः"
            elif 12 <= hh_24 < 17:
                hi_part = "अपराह्न"
            elif 17 <= hh_24 < 19:
                hi_part = "सायं"
            else:
                hi_part = "रात्रि"
            time_fmt = f"{loc_digits(f'{hh_12:02d}', l_key)} तास {loc_digits(f'{mm:02d}', l_key)} मिनिट ({hi_part})"
        else:
            time_fmt = f"{hh_12:02d}:{mm:02d} {ampm} (Local)"
    except Exception:
        time_fmt = loc_digits(birth_tm_str, l_key)

    sun_lon = float(planet_positions.get("Sun", 45.0))
    moon_lon = float(planet_positions.get("Moon", 45.0))
    maas_val = compute_lunar_maas(payload, sun_lon, moon_lon, l_key)
    prahar_val = compute_prahar(birth_tm_str, pos.get("sunrise"), pos.get("sunset"), l_key)

    raw_tithi = str(pos.get("tithi") or "Shukla Dashami")
    tithi_val = tr_tithi_fn(raw_tithi) if tr_tithi_fn else raw_tithi

    raw_nak = str(pi.get("nakshatra") or "Ashwini")
    nak_val = tr_nak_fn(raw_nak) if tr_nak_fn else raw_nak

    pada_num = av.get("pada") or pi.get("pada") or 1
    pada_val = loc_digits(pada_num, l_key)

    # Birth Akshar (Namakshar)
    namakshar = str(av.get("name_alphabet") or pi.get("name_alphabet") or "").strip()
    if not namakshar:
        try:
            from app.services.astrology.kundli_enrichment import NAKSHATRAS_MASTER

            n_idx = int(moon_lon / (360.0 / 27.0)) % 27
            p_i = max(0, min(3, int(pada_num) - 1))
            namakshar = NAKSHATRAS_MASTER[n_idx]["padas"][p_i].get(
                f"namakshar_{l_key}",
                NAKSHATRAS_MASTER[n_idx]["padas"][p_i].get("namakshar_en", "A"),
            )
        except Exception:
            namakshar = "—"

    rashi_val = _RASHI_TRI[(moon_sign - 1) % 12][l_key]
    lagna_val = _RASHI_TRI[(d1_asc_sign - 1) % 12][l_key]

    raw_rl = str(pi.get("rasi_lord") or "").split("(")[0].strip()
    rashi_swami_val = _PLANET_TRI.get(raw_rl, {}).get(l_key, raw_rl or "—")

    raw_nadi = str(av.get("nadi") or pi.get("nadi") or "Madhya")
    raw_gana = str(av.get("gana") or pi.get("gana") or "Deva")
    nadi_val = tr_avakhada_fn(raw_nadi) if tr_avakhada_fn else raw_nadi
    gana_val = tr_avakhada_fn(raw_gana) if tr_avakhada_fn else raw_gana

    place_val = str(getattr(payload, "place", "") or "").strip() or (
        "কলকাতা, ভারত" if l_key == "bn" else ("कोलकाता, भारत" if l_key == "hi" else "Kolkata, India")
    )
    ayan_raw = str(ai.get("ayan_type") or "Lahiri (23°51'02\")")
    if l_key == "bn":
        ayan_val = "লাহিড়ী / চিত্রপক্ষ" if "lahiri" in ayan_raw.lower() or "23" in ayan_raw else ayan_raw
    elif l_key == "hi":
        ayan_val = "लाहिड़ी / चित्रा पक्ष" if "lahiri" in ayan_raw.lower() or "23" in ayan_raw else ayan_raw
    else:
        ayan_val = f"Lahiri ({ayan_raw})" if "lahiri" not in ayan_raw.lower() else ayan_raw

    return {
        "name": c_name,
        "birth_date": date_fmt,
        "vara": vara_val,
        "birth_time": time_fmt,
        "prahar": prahar_val,
        "maas": maas_val,
        "tithi": tithi_val,
        "place": place_val,
        "ayanamsa": ayan_val,
        "nakshatra": nak_val,
        "pada": pada_val,
        "janmakshara": namakshar,
        "lagna": lagna_val,
        "rashi": rashi_val,
        "rashi_swami": rashi_swami_val,
        "nadi": nadi_val,
        "gana": gana_val,
    }


def _cover_strings(lang: str) -> dict[str, Any]:
    if lang == "bn":
        return {
            "invocation": "শ্রী গণেশায় নমঃ",
            "title": "জন্ম কুষ্ঠি",
            "subtitle": "সম্পূর্ণ বৈদিক জন্মপত্রিকা ও মহাগ্রন্থ",
            "lbl_name": "নাম :",
            "lbl_dob": "জন্মতারিখ :",
            "lbl_day": "বার :",
            "lbl_time": "জন্মসময় :",
            "lbl_prahar": "প্রহর :",
            "lbl_maas": "মাস :",
            "lbl_tithi": "তিথি :",
            "lbl_place": "জন্মস্থান :",
            "lbl_ayan": "অয়নাংশ :",
            "chart_caption": "লগ্ন কুষ্ঠি (D1)",
            "sutras": "॥ যদা পিণ্ডে তথা ব্রহ্মাণ্ডে ॥     ॥ গ্রহাঃ শুভাঃ ফলন্তি ॥     ॥ জ্যোতিষং বেদস্য চক্ষুঃ ॥     ॥ কর্মণা জায়তে জন্তুঃ ॥",
            "astro_hdr": "জ্যোতিষশাস্ত্রীয় তথ্য",
            "lbl_nak": "নক্ষত্র :",
            "lbl_charan": "চরণ :",
            "lbl_akshar": "জন্মাক্ষর :",
            "lbl_lagna": "জন্ম লগ্ন :",
            "lbl_rashi": "রাশি :",
            "lbl_swami": "রাশিস্বামী :",
            "lbl_nadi": "নাড়ী :",
            "lbl_gana": "গণ :",
            "navagraha": "ব্রহ্মা মুরারি ত্রিপুরান্তকারী , ভানুঃ শশী ভূমিসুতো বুধশ্চ । গুরুশ্চ শুক্রঃ শনিরাহুকেতবः , সর্বে গ্রহাঃ শান্তিকরা ভবন্তু ॥".replace("ः", "ঃ"),
            "brand_eyebrow": "ডিভিনলিঙ্ক বৈদিক জ্যোতিষশাস্ত্র",
            "brand_title": "ডিভিনলিঙ্ক — সম্পূর্ণ বৈদিক জন্মকুষ্ঠি মহাগ্রন্থ",
            "brand_sub": "নাসা জেপিএল এফিমেরিস • বৃহৎ পরাশর হোরা • জৈমিনি • কেপি • লাল কিতাব",
            "brand_note": "বৈদিক জ্যোতিষ, হস্তরেখা ও কর্মবিজ্ঞান প্ল্যাটফর্ম • সর্বস্বত্ব সংরক্ষিত",
        }
    if lang == "hi":
        return {
            "invocation": "श्री गणेशाय नमः",
            "title": "जन्म कुंडली",
            "subtitle": "सम्पूर्ण वैदिक जन्मपत्रिका एवं महाग्रंथ",
            "lbl_name": "नाम :",
            "lbl_dob": "जन्मतिथि :",
            "lbl_day": "वार :",
            "lbl_time": "जन्मसमय :",
            "lbl_prahar": "प्रहर :",
            "lbl_maas": "मास :",
            "lbl_tithi": "तिथि :",
            "lbl_place": "जन्मस्थान :",
            "lbl_ayan": "अयनांश :",
            "chart_caption": "लग्न कुंडली (D1)",
            "sutras": "॥ यदा पिण्डे तथा ब्रह्माण्डे ॥     ॥ ग्रहाः शुभाः फलन्ति ॥     ॥ ज्योतिषं वेदस्य चक्षुः ॥     ॥ कर्मणा जायते जन्तुः ॥",
            "astro_hdr": "ज्योतिषशास्त्रीय जानकारी",
            "lbl_nak": "नक्षत्र :",
            "lbl_charan": "चरण :",
            "lbl_akshar": "जन्माक्षर :",
            "lbl_lagna": "लग्न :",
            "lbl_rashi": "राशि :",
            "lbl_swami": "राशिस्वामी :",
            "lbl_nadi": "नाड़ी :",
            "lbl_gana": "गण :",
            "navagraha": "ब्रह्मा मुरारि त्रिपुरान्तकारी , भानुः शशी भूमिसुतो बुधश्च । गुरुश्च शुक्रः शनिराहुकेतवः , सर्वे ग्रहाः शान्तिकरा भवन्तु ॥",
            "brand_eyebrow": "डिविन्लिंक वैदिक ज्योतिषशास्त्र",
            "brand_title": "डिविन्लिंक — सम्पूर्ण वैदिक जन्मकुंडली महाग्रंथ",
            "brand_sub": "नासा जेपीएल एफ़ेमेरिस • बृहत् पाराशर होरा • जैमिनी • केपी • लाल किताब",
            "brand_note": "वैदिक ज्योतिष एवं ग्रह विज्ञान मंच • www.divinlink.com",
        }
    return {
        "invocation": "SHREE GANESHAYA NAMAH",
        "title": "JANMA KUNDLI",
        "subtitle": "COMPREHENSIVE VEDIC HOROSCOPE MASTER DOSSIER",
        "lbl_name": "Name :",
        "lbl_dob": "Date of Birth :",
        "lbl_day": "Day :",
        "lbl_time": "Birth Time :",
        "lbl_prahar": "Prahar :",
        "lbl_maas": "Month :",
        "lbl_tithi": "Tithi :",
        "lbl_place": "Birth Place :",
        "lbl_ayan": "Ayanamsa :",
        "chart_caption": "Lagna Kundli (D1)",
        "sutras": "|| Yada Pinde Tatha Brahmande ||    || Grahah Shubhah Phalanti ||    || Jyotisham Vedasya Chakshuh ||    || Karmana Jayate Jantuh ||",
        "astro_hdr": "ASTROLOGICAL INFORMATION",
        "lbl_nak": "Nakshatra :",
        "lbl_charan": "Charan :",
        "lbl_akshar": "Janmakshara :",
        "lbl_lagna": "Lagna :",
        "lbl_rashi": "Rashi :",
        "lbl_swami": "Rashi Lord :",
        "lbl_nadi": "Nadi :",
        "lbl_gana": "Gana :",
        "navagraha": "Brahma Murari Tripurantakari, Bhanuh Shashi Bhumisuto Budhashcha | Gurushcha Shukrah Shani-Rahu-Ketavah, Sarve Grahah Shantikara Bhavantu ||",
        "brand_eyebrow": "DIVINLINK VEDIC ASTROLOGY",
        "brand_title": "DivinLink — Royal Vedic Janma Kundli",
        "brand_sub": "NASA JPL DE440 Ephemeris • BPHS • Jaimini • KP System • Lal Kitab",
        "brand_note": "Verified Vedic Horoscope & Planetary Science Platform",
    }


_OM_WATERMARK_BYTES: bytes | None = None


def _get_soft_om_watermark_bytes() -> bytes | None:
    global _OM_WATERMARK_BYTES
    if _OM_WATERMARK_BYTES is not None:
        return _OM_WATERMARK_BYTES
    if not os.path.exists(ROYAL_OM_GOLD_PATH):
        return None
    from PIL import Image

    with Image.open(ROYAL_OM_GOLD_PATH).convert("RGBA") as im:
        r, g, b, a = im.split()
        a = a.point(lambda v: int(v * 0.14))
        soft = Image.merge("RGBA", (r, g, b, a))
        buf = io.BytesIO()
        soft.save(buf, "PNG")
        _OM_WATERMARK_BYTES = buf.getvalue()
    return _OM_WATERMARK_BYTES


# =============================================================================
# SHARED VECTOR GEOMETRY HELPERS (Ornate Filigree Frames + Scalloped Kundli)
# =============================================================================

def _draw_ornate_box_mupdf(page: pymupdf.Page, rect: pymupdf.Rect, fill: tuple[float, float, float] | None = None) -> None:
    """Draw a double-lined golden ornate scroll frame matching the reference design."""
    x0, y0, x1, y1 = rect.x0, rect.y0, rect.x1, rect.y1
    if fill is not None:
        page.draw_rect(rect, color=None, fill=fill, width=0)
    page.draw_rect(rect, color=GOLD_DARK_RGB, width=1.15)
    inner = pymupdf.Rect(x0 + 3.2, y0 + 3.2, x1 - 3.2, y1 - 3.2)
    page.draw_rect(inner, color=GOLD_MED_RGB, width=0.65)

    # Corner flourish brackets
    c_len = 13.0
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        page.draw_line(
            pymupdf.Point(cx + sx * 5.0, cy + sy * 5.0),
            pymupdf.Point(cx + sx * (5.0 + c_len), cy + sy * 5.0),
            color=GOLD_DARK_RGB,
            width=1.4,
        )
        page.draw_line(
            pymupdf.Point(cx + sx * 5.0, cy + sy * 5.0),
            pymupdf.Point(cx + sx * 5.0, cy + sy * (5.0 + c_len)),
            color=GOLD_DARK_RGB,
            width=1.4,
        )
        page.draw_circle(
            pymupdf.Point(cx + sx * 8.5, cy + sy * 8.5),
            2.1,
            color=GOLD_DARK_RGB,
            fill=GOLD_MED_RGB,
            width=0.7,
        )


def _draw_ornate_kundli_mupdf(
    page: pymupdf.Page,
    cx: float,
    top_y: float,
    w: float,
    h: float,
    asc_sign: int,
    house_planets: dict[int, list[str]],
    lang: str,
    css: str,
    archive: pymupdf.Archive,
) -> None:
    """Draw the signature bracketed/scalloped golden North Indian Kundli with Om watermark."""
    left = cx - w / 2.0
    right = cx + w / 2.0
    bot = top_y + h
    cy = top_y + h / 2.0
    bump = 10.0

    # Subtle curved outer brackets matching reference screenshot
    sh = page.new_shape()
    # Outer scalloped border using gentle bezier mid-notches on 4 edges
    pts_outer = [
        (left, top_y),
        (cx - 18, top_y), (cx, top_y - bump), (cx + 18, top_y),
        (right, top_y),
        (right, cy - 16), (right + bump, cy), (right, cy + 16),
        (right, bot),
        (cx + 18, bot), (cx, bot + bump), (cx - 18, bot),
        (left, bot),
        (left, cy + 16), (left - bump, cy), (left, cy - 16),
        (left, top_y),
    ]
    sh.draw_polyline([pymupdf.Point(px, py) for px, py in pts_outer])
    sh.finish(color=GOLD_DARK_RGB, fill=CREAM_FILL_RGB, width=1.6)
    sh.commit()

    # Inner clean rectangle + traditional North Indian diamond geometry
    pad = 4.5
    il, it, ir, ib = left + pad, top_y + pad, right - pad, bot - pad
    icw = ir - il
    ich = ib - it
    page.draw_rect(pymupdf.Rect(il, it, ir, ib), color=GOLD_DARK_RGB, fill=None, width=1.2)
    page.draw_line(pymupdf.Point(il, it), pymupdf.Point(ir, ib), color=GOLD_MED_RGB, width=1.0)
    page.draw_line(pymupdf.Point(ir, it), pymupdf.Point(il, ib), color=GOLD_MED_RGB, width=1.0)
    page.draw_polyline(
        [
            pymupdf.Point(cx, it),
            pymupdf.Point(ir, cy),
            pymupdf.Point(cx, ib),
            pymupdf.Point(il, cy),
            pymupdf.Point(cx, it),
        ],
        color=GOLD_DARK_RGB,
        width=1.15,
    )

    # Subtle centered Om watermark inside chart
    wm_bytes = _get_soft_om_watermark_bytes()
    if wm_bytes:
        wm_s = min(icw, ich) * 0.44
        wm_rect = pymupdf.Rect(cx - wm_s / 2.0, cy - wm_s / 2.0, cx + wm_s / 2.0, cy + wm_s / 2.0)
        page.insert_image(wm_rect, stream=wm_bytes)

    # Render 12 house Rashi numbers & planet names in HarfBuzz layer
    rashi_coords = {
        1: (cx, it + ich * 0.42),
        2: (il + icw * 0.25, it + ich * 0.19),
        3: (il + icw * 0.17, it + ich * 0.26),
        4: (il + icw * 0.42, cy),
        5: (il + icw * 0.17, it + ich * 0.74),
        6: (il + icw * 0.25, it + ich * 0.81),
        7: (cx, it + ich * 0.58),
        8: (il + icw * 0.75, it + ich * 0.81),
        9: (il + icw * 0.83, it + ich * 0.74),
        10: (il + icw * 0.58, cy),
        11: (il + icw * 0.83, it + ich * 0.26),
        12: (il + icw * 0.75, it + ich * 0.19),
    }
    planet_boxes = {
        1: (cx - icw * 0.15, it + ich * 0.12, icw * 0.30, ich * 0.24),
        2: (il + icw * 0.11, it + ich * 0.02, icw * 0.28, ich * 0.14),
        3: (il + icw * 0.01, it + ich * 0.14, icw * 0.15, ich * 0.22),
        4: (il + icw * 0.09, cy - ich * 0.12, icw * 0.28, ich * 0.24),
        5: (il + icw * 0.01, it + ich * 0.64, icw * 0.15, ich * 0.22),
        6: (il + icw * 0.11, it + ich * 0.84, icw * 0.28, ich * 0.14),
        7: (cx - icw * 0.15, it + ich * 0.64, icw * 0.30, ich * 0.24),
        8: (il + icw * 0.61, it + ich * 0.84, icw * 0.28, ich * 0.14),
        9: (il + icw * 0.84, it + ich * 0.64, icw * 0.15, ich * 0.22),
        10: (il + icw * 0.63, cy - ich * 0.12, icw * 0.28, ich * 0.24),
        11: (il + icw * 0.84, it + ich * 0.14, icw * 0.15, ich * 0.22),
        12: (il + icw * 0.61, it + ich * 0.02, icw * 0.28, ich * 0.14),
    }

    short_map = _PLANET_SHORT_BN if lang == "bn" else _PLANET_SHORT_HI
    retro_sfx = "(ব)" if lang == "bn" else "(व)"

    buf_w = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf_w)
    dev = writer.begin_page(page.rect)

    for h_idx in range(1, 13):
        sign_num = ((asc_sign - 1 + (h_idx - 1)) % 12) + 1
        rx, ry = rashi_coords[h_idx]
        s_txt = loc_digits(sign_num, lang)
        st = pymupdf.Story(
            html=f"<div style='text-align:center;font-size:7.6pt;font-weight:700;color:#8B5A00;line-height:1;'>{s_txt}</div>",
            user_css=css,
            archive=archive,
        )
        r_box = pymupdf.Rect(rx - 12, ry - 7, rx + 12, ry + 7)
        st.place(pymupdf.Rect(0, 0, r_box.width, r_box.height))
        st.draw(device=dev, matrix=pymupdf.Matrix(1, 0, 0, 1, r_box.x0, r_box.y0))

        raw_plist = house_planets.get(h_idx, [])
        if raw_plist:
            spans = []
            for pl in raw_plist[:5]:
                is_r = "(R)" in pl or "®" in pl
                base = pl.replace("(R)", "").replace("®", "").split("(")[0].strip()
                lbl = short_map.get(base, base) + (retro_sfx if is_r else "")
                clr = "#991B1B" if is_r else "#2A1510"
                spans.append(f"<span style='color:{clr};'>{html.escape(lbl)}</span>")
            bx, by, bw, bh = planet_boxes[h_idx]
            p_st = pymupdf.Story(
                html=f"<div style='text-align:center;font-size:7.4pt;font-weight:700;line-height:1.18;'>{' '.join(spans)}</div>",
                user_css=css,
                archive=archive,
            )
            p_st.place(pymupdf.Rect(0, 0, bw, bh))
            p_st.draw(device=dev, matrix=pymupdf.Matrix(1, 0, 0, 1, bx, by))

    writer.end_page()
    writer.close()
    with pymupdf.open("pdf", buf_w.getvalue()) as layer:
        page.show_pdf_page(page.rect, layer, 0)


def render_royal_cover_mupdf(
    page: pymupdf.Page,
    *,
    meta: dict[str, str],
    d1_asc_sign: int,
    d1_house_map: dict[int, list[str]],
    lang: str,
    css: str,
    archive: pymupdf.Archive,
) -> None:
    """Render complete traditional Panjika-style Cover Page onto PyMuPDF Page 1 (`bn` / `hi`)."""
    s = _cover_strings(lang)
    w = page.rect.width  # 595 pt

    # 1. Corner Deities (Ganesha left, Saraswati right)
    if os.path.exists(ROYAL_GANESHA_PATH):
        page.insert_image(pymupdf.Rect(46, 36, 134, 124), filename=ROYAL_GANESHA_PATH, keep_proportion=True)
    if os.path.exists(ROYAL_SARASWATI_PATH):
        page.insert_image(pymupdf.Rect(w - 134, 36, w - 46, 126), filename=ROYAL_SARASWATI_PATH, keep_proportion=True)

    # 2. Top Invocation: Om + Shree Ganeshaya Namah + Swastika
    if os.path.exists(ROYAL_OM_PATH):
        page.insert_image(pymupdf.Rect(168, 42, 191, 65), filename=ROYAL_OM_PATH, keep_proportion=True)
    if os.path.exists(ROYAL_SWASTIKA_PATH):
        page.insert_image(pymupdf.Rect(w - 191, 43, w - 169, 65), filename=ROYAL_SWASTIKA_PATH, keep_proportion=True)

    # Gold divider line with central diamond under invocation
    page.draw_line(pymupdf.Point(175, 72), pymupdf.Point(w - 175, 72), color=GOLD_DARK_RGB, width=0.9)
    cx = w / 2.0
    page.draw_polyline(
        [
            pymupdf.Point(cx, 68.5),
            pymupdf.Point(cx + 4.5, 72),
            pymupdf.Point(cx, 75.5),
            pymupdf.Point(cx - 4.5, 72),
            pymupdf.Point(cx, 68.5),
        ],
        color=GOLD_DARK_RGB,
        fill=MAROON_RGB,
        width=0.7,
    )

    inv_html = f"<div style='text-align:center;font-size:15pt;font-weight:700;color:#4E1212;line-height:1.15;'>{html.escape(s['invocation'])}</div>"
    page.insert_htmlbox(pymupdf.Rect(192, 42, w - 192, 70), inv_html, css=css, archive=archive)

    title_html = f"""
    <div style="text-align:center;">
      <div style="font-size:27pt;font-weight:700;color:#7A4E10;line-height:1.18;">{html.escape(s['title'])}</div>
      <div style="font-size:7.6pt;font-weight:700;color:#6E1515;letter-spacing:0.3pt;margin-top:2pt;">{html.escape(s['subtitle'])}</div>
    </div>
    """
    page.insert_htmlbox(pymupdf.Rect(138, 76, w - 138, 134), title_html, css=css, archive=archive)

    # 3. Box 1: Birth Details Frame
    box1_rect = pymupdf.Rect(54, 140, w - 54, 264)
    _draw_ornate_box_mupdf(page, box1_rect, fill=CREAM_FILL_RGB)
    # Center vertical dashed maroon divider inside Box 1
    page.draw_line(pymupdf.Point(cx, 173), pymupdf.Point(cx, 256), color=MAROON_RGB, width=0.8, dashes="[2 2] 0")

    def _draw_dot_field_mupdf(x0: float, x1: float, top_y: float, lbl: str, val: str) -> None:
        # Draw crisp dotted baseline across full field width, with solid ivory backing under text
        line_y = top_y + 13.5
        page.draw_line(
            pymupdf.Point(x0, line_y),
            pymupdf.Point(x1, line_y),
            color=(122 / 255.0, 81 / 255.0, 20 / 255.0),
            width=0.75,
            dashes="[1.2 2.2] 0",
        )
        snippet = (
            "<div style='font-size:8.6pt;line-height:1.2;white-space:nowrap;'>"
            f"<span style='font-weight:700;color:#4E1212;background-color:#FCF6E7;'>{html.escape(lbl)}&nbsp;</span>"
            f"<span style='font-weight:700;color:#1E1410;background-color:#FCF6E7;padding-right:3pt;'>{html.escape(val)}</span>"
            "</div>"
        )
        page.insert_htmlbox(pymupdf.Rect(x0, top_y, x1, top_y + 17.5), snippet, css=css, archive=archive)

    place_clean = meta["place"]
    if len(place_clean) > 23:
        parts = [p.strip() for p in place_clean.split(",") if p.strip()]
        if len(parts) >= 2 and len(f"{parts[0]}, {parts[1]}") <= 23:
            place_clean = f"{parts[0]}, {parts[1]}"
        elif parts and len(parts[0]) <= 23:
            place_clean = parts[0]
        else:
            place_clean = place_clean[:22].rstrip() + "…"

    _draw_dot_field_mupdf(68, w - 68, 148, s["lbl_name"], meta["name"])
    for r_i, (l_lbl, l_val, r_lbl, r_val) in enumerate([
        (s["lbl_dob"], meta["birth_date"], s["lbl_day"], meta["vara"]),
        (s["lbl_time"], meta["birth_time"], s["lbl_prahar"], meta["prahar"]),
        (s["lbl_maas"], meta["maas"], s["lbl_tithi"], meta["tithi"]),
        (s["lbl_place"], place_clean, s["lbl_ayan"], meta["ayanamsa"]),
    ]):
        ry = 171 + r_i * 21
        _draw_dot_field_mupdf(68, cx - 10, ry, l_lbl, l_val)
        _draw_dot_field_mupdf(cx + 10, w - 68, ry, r_lbl, r_val)

    # 4. Center Ornate Bracketed Lagna Kundli Chart
    _draw_ornate_kundli_mupdf(
        page, cx=cx, top_y=276, w=366, h=208,
        asc_sign=d1_asc_sign, house_planets=d1_house_map,
        lang=lang, css=css, archive=archive,
    )

    # 5. Four Sacred Shloka Strip
    page.insert_htmlbox(
        pymupdf.Rect(42, 496, w - 42, 514),
        f"<div style='text-align:center;font-size:7.6pt;font-weight:700;color:#6E1515;'>{html.escape(s['sutras'])}</div>",
        css=css,
        archive=archive,
    )

    # 6. Box 2: Astrological Details Frame + Top Diamond Wing Header
    box2_rect = pymupdf.Rect(54, 526, w - 54, 656)
    _draw_ornate_box_mupdf(page, box2_rect, fill=CREAM_FILL_RGB)
    page.draw_line(pymupdf.Point(cx, 548), pymupdf.Point(cx, 648), color=MAROON_RGB, width=0.8, dashes="[2 2] 0")

    # Header pill ribbon sitting cleanly on Box 2 top border
    pill_rect = pymupdf.Rect(cx - 106, 517, cx + 106, 536)
    page.draw_rect(pill_rect, color=GOLD_DARK_RGB, fill=CARD_FILL_RGB, width=1.0)
    # Diamond wings
    for dx_sign in (-1, 1):
        wx = cx + dx_sign * 116
        page.draw_polyline(
            [
                pymupdf.Point(wx, 522.5),
                pymupdf.Point(wx + 5.5, 526.5),
                pymupdf.Point(wx, 530.5),
                pymupdf.Point(wx - 5.5, 526.5),
                pymupdf.Point(wx, 522.5),
            ],
            color=GOLD_DARK_RGB,
            fill=GOLD_MED_RGB,
            width=0.7,
        )
    page.insert_htmlbox(
        pill_rect,
        f"<div style='text-align:center;font-size:9.2pt;font-weight:700;color:#4E1212;line-height:1.45;'>{html.escape(s['astro_hdr'])}</div>",
        css=css,
        archive=archive,
    )

    for r_i, (l_lbl, l_val, r_lbl, r_val) in enumerate([
        (s["lbl_nak"], meta["nakshatra"], s["lbl_charan"], meta["pada"]),
        (s["lbl_akshar"], meta["janmakshara"], s["lbl_lagna"], meta["lagna"]),
        (s["lbl_rashi"], meta["rashi"], s["lbl_swami"], meta["rashi_swami"]),
        (s["lbl_nadi"], meta["nadi"], s["lbl_gana"], meta["gana"]),
    ]):
        ry = 550 + r_i * 23
        _draw_dot_field_mupdf(68, cx - 10, ry, l_lbl, l_val)
        _draw_dot_field_mupdf(cx + 10, w - 68, ry, r_lbl, r_val)

    # 7. Navagraha Shanti Mantra Strip
    page.insert_htmlbox(
        pymupdf.Rect(42, 663, w - 42, 684),
        f"<div style='text-align:center;font-size:7.3pt;font-weight:700;color:#3E1A12;'>{html.escape(s['navagraha'])}</div>",
        css=css,
        archive=archive,
    )

    # 8. Bottom Box: DivinLink Royal Branding Card
    box3_rect = pymupdf.Rect(92, 690, w - 92, 792)
    _draw_ornate_box_mupdf(page, box3_rect, fill=CARD_FILL_RGB)
    if os.path.exists(DIVINLINK_LOGO_PATH):
        page.insert_image(pymupdf.Rect(108, 712, 166, 770), filename=DIVINLINK_LOGO_PATH, keep_proportion=True)

    brand_html = f"""
    <div style="text-align:center;">
      <div style="font-size:7.8pt;font-weight:700;color:#8B5A00;letter-spacing:0.4pt;">{html.escape(s['brand_eyebrow'])}</div>
      <div style="font-size:11.8pt;font-weight:700;color:#5A1515;line-height:1.25;margin-top:2pt;">{html.escape(s['brand_title'])}</div>
      <div style="font-size:7.5pt;font-weight:700;color:#4E1212;margin-top:3pt;">{html.escape(s['brand_sub'])}</div>
      <div style="font-size:8.2pt;font-weight:700;color:#6E1515;margin-top:5pt;">
        www.divinlink.com &nbsp;&nbsp;|&nbsp;&nbsp; support@divinlink.com
      </div>
      <div style="font-size:7.0pt;color:#5C3A16;margin-top:3pt;">{html.escape(s['brand_note'])}</div>
    </div>
    """
    txt_left = 172 if os.path.exists(DIVINLINK_LOGO_PATH) else 106
    page.insert_htmlbox(pymupdf.Rect(txt_left, 700, w - 106, 784), brand_html, css=css, archive=archive)


# =============================================================================
# REPORTLAB ENGLISH COVER FLOWABLE (Identical Layout to BN / HI)
# =============================================================================

class RoyalEnglishCoverFlowable(Flowable):
    """Full-page crisp vector + asset Cover Page for English Kundli PDF matching BN/HI."""

    def __init__(
        self,
        *,
        meta: dict[str, str],
        d1_asc_sign: int,
        d1_house_map: dict[int, list[str]],
        page_w: float = 595.27,
        page_h: float = 841.89,
    ) -> None:
        super().__init__()
        self.meta = meta
        self.d1_asc_sign = d1_asc_sign
        self.d1_house_map = d1_house_map
        self.page_w = page_w
        self.page_h = page_h
        # Matches Frame(36, 36, w - 72, h - 72) or sits relative to canvas origin
        self.width = page_w - 72
        self.height = page_h - 72

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        return availWidth, min(availHeight, self.height)

    def draw(self) -> None:
        c = self.canv
        c.saveState()
        # Reset transform to exact A4 page coordinates (0, 0) bottom-left
        c.resetTransforms()
        w, h = self.page_w, self.page_h
        cx = w / 2.0
        s = _cover_strings("en")

        def y_rl(y_top: float) -> float:
            return h - y_top

        maroon = colors.Color(*MAROON_RGB)
        maroon_dark = colors.Color(*MAROON_DARK_RGB)
        gold_dark = colors.Color(*GOLD_DARK_RGB)
        gold_med = colors.Color(*GOLD_MED_RGB)
        cream = colors.Color(*CREAM_FILL_RGB)
        card = colors.Color(*CARD_FILL_RGB)
        ink = colors.Color(*INK_RGB)

        # 1. Corner Deities
        if os.path.exists(ROYAL_GANESHA_PATH):
            c.drawImage(ROYAL_GANESHA_PATH, 46, y_rl(124), width=88, height=88, mask="auto", preserveAspectRatio=True)
        if os.path.exists(ROYAL_SARASWATI_PATH):
            c.drawImage(ROYAL_SARASWATI_PATH, w - 134, y_rl(126), width=88, height=90, mask="auto", preserveAspectRatio=True)

        # 2. Top Invocation + Om + Swastika
        if os.path.exists(ROYAL_OM_PATH):
            c.drawImage(ROYAL_OM_PATH, 166, y_rl(64), width=22, height=22, mask="auto", preserveAspectRatio=True)
        if os.path.exists(ROYAL_SWASTIKA_PATH):
            c.drawImage(ROYAL_SWASTIKA_PATH, w - 188, y_rl(64), width=20, height=20, mask="auto", preserveAspectRatio=True)

        c.setFont("Helvetica-Bold", 13.0)
        c.setFillColor(maroon_dark)
        c.drawCentredString(cx, y_rl(58), s["invocation"])

        # Gold divider + diamond
        c.setStrokeColor(gold_dark)
        c.setLineWidth(0.9)
        c.line(175, y_rl(71), w - 175, y_rl(71))
        p_dia = c.beginPath()
        p_dia.moveTo(cx, y_rl(67.5))
        p_dia.lineTo(cx + 4.5, y_rl(71))
        p_dia.lineTo(cx, y_rl(74.5))
        p_dia.lineTo(cx - 4.5, y_rl(71))
        p_dia.close()
        c.setFillColor(maroon)
        c.drawPath(p_dia, stroke=1, fill=1)

        c.setFont("Helvetica-Bold", 25.5)
        c.setFillColor(colors.HexColor("#7A4E10"))
        c.drawCentredString(cx, y_rl(105), s["title"])
        c.setFont("Helvetica-Bold", 7.8)
        c.setFillColor(maroon)
        c.drawCentredString(cx, y_rl(120), s["subtitle"])

        def draw_ornate_box(x0: float, top_y: float, bw: float, bh: float, fill_col: Any) -> None:
            yb = y_rl(top_y + bh)
            c.setFillColor(fill_col)
            c.setStrokeColor(gold_dark)
            c.setLineWidth(1.15)
            c.rect(x0, yb, bw, bh, stroke=1, fill=1)
            c.setStrokeColor(gold_med)
            c.setLineWidth(0.65)
            c.rect(x0 + 3.2, yb + 3.2, bw - 6.4, bh - 6.4, stroke=1, fill=0)
            c_len = 13.0
            for corner_x, corner_y, sx, sy in (
                (x0, top_y, 1, 1), (x0 + bw, top_y, -1, 1),
                (x0, top_y + bh, 1, -1), (x0 + bw, top_y + bh, -1, -1),
            ):
                c.setStrokeColor(gold_dark)
                c.setLineWidth(1.4)
                c.line(corner_x + sx * 5, y_rl(corner_y + sy * 5), corner_x + sx * (5 + c_len), y_rl(corner_y + sy * 5))
                c.line(corner_x + sx * 5, y_rl(corner_y + sy * 5), corner_x + sx * 5, y_rl(corner_y + sy * (5 + c_len)))
                c.setFillColor(gold_med)
                c.setLineWidth(0.7)
                c.circle(corner_x + sx * 8.5, y_rl(corner_y + sy * 8.5), 2.1, stroke=1, fill=1)

        def draw_dot_field(x_start: float, x_end: float, top_y: float, label: str, val: str) -> None:
            c.setFont("Helvetica-Bold", 8.6)
            c.setFillColor(maroon_dark)
            c.drawString(x_start, y_rl(top_y), label)
            lw = c.stringWidth(label, "Helvetica-Bold", 8.6)
            val_x = x_start + lw + 6.0
            c.setStrokeColor(colors.HexColor("#7A5114"))
            c.setLineWidth(0.75)
            c.setDash([1.2, 2.0], 0)
            c.line(val_x, y_rl(top_y + 2.5), x_end, y_rl(top_y + 2.5))
            c.setDash([], 0)
            c.setFont("Helvetica-Bold", 8.6)
            c.setFillColor(ink)
            c.drawString(val_x + 3.0, y_rl(top_y), val[:38])

        # 3. Box 1: Birth Details
        draw_ornate_box(54, 140, w - 108, 124, cream)
        c.setStrokeColor(maroon)
        c.setLineWidth(0.8)
        c.setDash([2, 2], 0)
        c.line(cx, y_rl(174), cx, y_rl(256))
        c.setDash([], 0)

        place_clean_en = self.meta["place"]
        if len(place_clean_en) > 24:
            parts = [p.strip() for p in place_clean_en.split(",") if p.strip()]
            if len(parts) >= 2 and len(f"{parts[0]}, {parts[1]}") <= 24:
                place_clean_en = f"{parts[0]}, {parts[1]}"
            elif parts and len(parts[0]) <= 24:
                place_clean_en = parts[0]
            else:
                place_clean_en = place_clean_en[:23].rstrip() + "…"

        draw_dot_field(68, w - 68, 162, s["lbl_name"], self.meta["name"])
        for row_i, (l_lbl, l_val, r_lbl, r_val) in enumerate([
            (s["lbl_dob"], self.meta["birth_date"], s["lbl_day"], self.meta["vara"]),
            (s["lbl_time"], self.meta["birth_time"], s["lbl_prahar"], self.meta["prahar"]),
            (s["lbl_maas"], self.meta["maas"], s["lbl_tithi"], self.meta["tithi"]),
            (s["lbl_place"], place_clean_en, s["lbl_ayan"], self.meta["ayanamsa"][:24]),
        ]):
            ry = 185 + row_i * 21
            draw_dot_field(68, cx - 10, ry, l_lbl, l_val)
            draw_dot_field(cx + 10, w - 68, ry, r_lbl, r_val)

        # 4. Center Ornate Scalloped North Indian Chart
        cw_full, ch_full = 366.0, 208.0
        cl = cx - cw_full / 2.0
        cr = cx + cw_full / 2.0
        ct = 276.0
        cb = ct + ch_full
        ccy = ct + ch_full / 2.0
        bump = 10.0

        p_sc = c.beginPath()
        pts_sc = [
            (cl, ct), (cx - 18, ct), (cx, ct - bump), (cx + 18, ct), (cr, ct),
            (cr, ccy - 16), (cr + bump, ccy), (cr, ccy + 16), (cr, cb),
            (cx + 18, cb), (cx, cb + bump), (cx - 18, cb), (cl, cb),
            (cl, ccy + 16), (cl - bump, ccy), (cl, ccy - 16),
        ]
        p_sc.moveTo(pts_sc[0][0], y_rl(pts_sc[0][1]))
        for px, py in pts_sc[1:]:
            p_sc.lineTo(px, y_rl(py))
        p_sc.close()
        c.setFillColor(cream)
        c.setStrokeColor(gold_dark)
        c.setLineWidth(1.6)
        c.drawPath(p_sc, stroke=1, fill=1)

        pad = 4.5
        il, it, ir, ib = cl + pad, ct + pad, cr - pad, cb - pad
        icw, ich = ir - il, ib - it
        c.setStrokeColor(gold_dark)
        c.setLineWidth(1.2)
        c.rect(il, y_rl(ib), icw, ich, stroke=1, fill=0)
        c.setStrokeColor(gold_med)
        c.setLineWidth(1.0)
        c.line(il, y_rl(it), ir, y_rl(ib))
        c.line(ir, y_rl(it), il, y_rl(ib))
        p_in = c.beginPath()
        p_in.moveTo(cx, y_rl(it))
        p_in.lineTo(ir, y_rl(ccy))
        p_in.lineTo(cx, y_rl(ib))
        p_in.lineTo(il, y_rl(ccy))
        p_in.close()
        c.setStrokeColor(gold_dark)
        c.setLineWidth(1.15)
        c.drawPath(p_in, stroke=1, fill=0)

        # Subtle centered Om watermark
        wm_bytes = _get_soft_om_watermark_bytes()
        if wm_bytes:
            from reportlab.lib.utils import ImageReader

            wm_s = min(icw, ich) * 0.44
            c.drawImage(
                ImageReader(io.BytesIO(wm_bytes)),
                cx - wm_s / 2.0,
                y_rl(ccy + wm_s / 2.0),
                width=wm_s,
                height=wm_s,
                mask="auto",
            )

        # 12 Houses Rashi Numbers & Planets
        rashi_coords = {
            1: (cx, it + ich * 0.42), 2: (il + icw * 0.25, it + ich * 0.19),
            3: (il + icw * 0.17, it + ich * 0.26), 4: (il + icw * 0.42, ccy),
            5: (il + icw * 0.17, it + ich * 0.74), 6: (il + icw * 0.25, it + ich * 0.81),
            7: (cx, it + ich * 0.58), 8: (il + icw * 0.75, it + ich * 0.81),
            9: (il + icw * 0.83, it + ich * 0.74), 10: (il + icw * 0.58, ccy),
            11: (il + icw * 0.83, it + ich * 0.26), 12: (il + icw * 0.75, it + ich * 0.19),
        }
        planet_centers = {
            1: (cx, it + ich * 0.24), 2: (il + icw * 0.25, it + ich * 0.09),
            3: (il + icw * 0.085, it + ich * 0.25), 4: (il + icw * 0.23, ccy),
            5: (il + icw * 0.085, it + ich * 0.75), 6: (il + icw * 0.25, it + ich * 0.91),
            7: (cx, it + ich * 0.76), 8: (il + icw * 0.75, it + ich * 0.91),
            9: (il + icw * 0.915, it + ich * 0.75), 10: (il + icw * 0.77, ccy),
            11: (il + icw * 0.915, it + ich * 0.25), 12: (il + icw * 0.75, it + ich * 0.09),
        }
        for h_idx in range(1, 13):
            sign_num = ((self.d1_asc_sign - 1 + (h_idx - 1)) % 12) + 1
            rx, ry = rashi_coords[h_idx]
            c.setFont("Helvetica-Bold", 7.6)
            c.setFillColor(gold_dark)
            c.drawCentredString(rx, y_rl(ry + 2.5), str(sign_num))

            plist = self.d1_house_map.get(h_idx, [])
            if plist:
                px, py = planet_centers[h_idx]
                c.setFont("Helvetica-Bold", 7.5)
                lines: list[str] = []
                for idx_p in range(0, min(len(plist), 6), 2):
                    chunk = []
                    for p in plist[idx_p : idx_p + 2]:
                        is_r = "(R)" in p or "®" in p
                        base = p.replace("(R)", "").replace("®", "").split("(")[0].strip()
                        abbr = _PLANET_SHORT_EN.get(base, base[:2])
                        chunk.append(f"{abbr}(R)" if is_r else abbr)
                    lines.append(" ".join(chunk))
                line_h = 8.8
                start_y = py - ((len(lines) - 1) * line_h) / 2.0
                for li, l_txt in enumerate(lines):
                    c.setFillColor(colors.HexColor("#991B1B") if "(R)" in l_txt else ink)
                    c.drawCentredString(px, y_rl(start_y + li * line_h + 2.5), l_txt)

        # 5. Four Sacred Shloka Strip
        c.setFont("Helvetica-Bold", 7.4)
        c.setFillColor(maroon)
        c.drawCentredString(cx, y_rl(506), s["sutras"])

        # 6. Box 2: Astrological Information
        draw_ornate_box(54, 526, w - 108, 130, cream)
        c.setStrokeColor(maroon)
        c.setLineWidth(0.8)
        c.setDash([2, 2], 0)
        c.line(cx, y_rl(548), cx, y_rl(648))
        c.setDash([], 0)

        # Top center header pill ribbon + diamonds
        c.setFillColor(card)
        c.setStrokeColor(gold_dark)
        c.setLineWidth(1.0)
        c.rect(cx - 106, y_rl(536), 212, 19, stroke=1, fill=1)
        for dx_sign in (-1, 1):
            wx = cx + dx_sign * 116
            pdw = c.beginPath()
            pdw.moveTo(wx, y_rl(522.5))
            pdw.lineTo(wx + 5.5, y_rl(526.5))
            pdw.lineTo(wx, y_rl(530.5))
            pdw.lineTo(wx - 5.5, y_rl(526.5))
            pdw.close()
            c.setFillColor(gold_med)
            c.drawPath(pdw, stroke=1, fill=1)
        c.setFont("Helvetica-Bold", 9.0)
        c.setFillColor(maroon_dark)
        c.drawCentredString(cx, y_rl(529.5), s["astro_hdr"])

        for row_i, (l_lbl, l_val, r_lbl, r_val) in enumerate([
            (s["lbl_nak"], self.meta["nakshatra"], s["lbl_charan"], self.meta["pada"]),
            (s["lbl_akshar"], self.meta["janmakshara"], s["lbl_lagna"], self.meta["lagna"]),
            (s["lbl_rashi"], self.meta["rashi"], s["lbl_swami"], self.meta["rashi_swami"]),
            (s["lbl_nadi"], self.meta["nadi"], s["lbl_gana"], self.meta["gana"]),
        ]):
            ry = 566 + row_i * 22
            draw_dot_field(68, cx - 10, ry, l_lbl, l_val)
            draw_dot_field(cx + 10, w - 68, ry, r_lbl, r_val)

        # 7. Navagraha Shanti Mantra Strip
        c.setFont("Helvetica-Oblique", 7.3)
        c.setFillColor(colors.HexColor("#3E1A12"))
        c.drawCentredString(cx, y_rl(675), s["navagraha"])

        # 8. Bottom Box: DivinLink Royal Branding Card
        draw_ornate_box(92, 690, w - 184, 102, card)
        if os.path.exists(DIVINLINK_LOGO_PATH):
            c.drawImage(DIVINLINK_LOGO_PATH, 108, y_rl(770), width=58, height=58, mask="auto", preserveAspectRatio=True)
            txt_cx = (172 + (w - 104)) / 2.0
        else:
            txt_cx = cx

        c.setFont("Helvetica-Bold", 7.5)
        c.setFillColor(gold_dark)
        c.drawCentredString(txt_cx, y_rl(708), s["brand_eyebrow"])
        c.setFont("Helvetica-Bold", 11.6)
        c.setFillColor(maroon_dark)
        c.drawCentredString(txt_cx, y_rl(726), s["brand_title"])
        c.setFont("Helvetica-Bold", 7.4)
        c.setFillColor(colors.HexColor("#5A1515"))
        c.drawCentredString(txt_cx, y_rl(742), s["brand_sub"])
        c.setFont("Helvetica-Bold", 8.4)
        c.setFillColor(maroon)
        c.drawCentredString(txt_cx, y_rl(761), "www.divinlink.com   |   support@divinlink.com")
        c.setFont("Helvetica", 7.0)
        c.setFillColor(colors.HexColor("#5C3A16"))
        c.drawCentredString(txt_cx, y_rl(776), s["brand_note"])

        c.restoreState()


# =============================================================================
# SHARED ROYAL THEME HELPERS FOR ALL REPORT STORE & TOOL PDFs (PyMuPDF)
# =============================================================================

_INVOCATION_TRI = {
    "en": "SHREE GANESHAYA NAMAH",
    "bn": "শ্রী গণেশায় নমঃ",
    "hi": "श्री गणेशाय नमः",
}

_INNER_HEADER_TRI = {
    "en": "DIVINLINK VEDIC ASTROLOGY & RESEARCH",
    "bn": "ডিভিনলিঙ্ক বৈদিক জ্যোতিষ ও রিসার্চ",
    "hi": "डिविन्लिंक वैदिक ज्योतिष एवं शोध",
}

_BRAND_CARD_SUB_TRI = {
    "en": "Verified Vedic Ephemeris • Samudrika • KP • Lal Kitab • Vastu",
    "bn": "বৈদিক জ্যোতিষ • সামুদ্রিক শাস্ত্র • লাল কিতাব • বাস্তু • সংখ্যাতত্ত্ব",
    "hi": "वैदिक ज्योतिष • सामुद्रिक शास्त्र • लाल किताब • वास्तु • अंक शास्त्र",
}


def apply_royal_page_bg(
    page: pymupdf.Page,
    *,
    is_cover: bool,
    xref_cache: dict[str, int] | None = None,
) -> None:
    """Stamp the royal cover or parchment inner frame behind all page content."""
    bg_path = ROYAL_COVER_BG_PATH if is_cover else ROYAL_INNER_BG_PATH
    if not os.path.exists(bg_path):
        return
    if xref_cache is not None and bg_path in xref_cache:
        page.insert_image(page.rect, xref=xref_cache[bg_path], overlay=False)
        return
    xref = page.insert_image(page.rect, filename=bg_path, overlay=False)
    if xref_cache is not None and xref:
        xref_cache[bg_path] = xref


def _queue_or_insert_html(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    snippet: str,
    css: str,
    archive: pymupdf.Archive | None,
    batch: Any | None = None,
    *,
    fit: bool = False,
) -> None:
    if batch is not None:
        try:
            batch.add(rect, snippet, css, fit=fit)
            return
        except TypeError:
            batch.add(rect, snippet, css)
            return
    kwargs: dict[str, Any] = {"css": css}
    if archive is not None:
        kwargs["archive"] = archive
    page.insert_htmlbox(rect, snippet, **kwargs)


def draw_royal_cover_header(
    page: pymupdf.Page,
    *,
    title: str,
    subtitle: str,
    lang: str,
    css: str,
    archive: pymupdf.Archive | None,
    badge: str = "",
    batch: Any | None = None,
) -> float:
    """Render the signature Ganesha-Saraswati-Om-Swastika royal header and return content start Y."""
    w = page.rect.width
    cx = w / 2.0
    if os.path.exists(ROYAL_GANESHA_PATH):
        page.insert_image(pymupdf.Rect(44, 34, 130, 120), filename=ROYAL_GANESHA_PATH, keep_proportion=True)
    if os.path.exists(ROYAL_SARASWATI_PATH):
        page.insert_image(pymupdf.Rect(w - 130, 34, w - 44, 122), filename=ROYAL_SARASWATI_PATH, keep_proportion=True)
    if os.path.exists(ROYAL_OM_PATH):
        page.insert_image(pymupdf.Rect(166, 40, 188, 62), filename=ROYAL_OM_PATH, keep_proportion=True)
    if os.path.exists(ROYAL_SWASTIKA_PATH):
        page.insert_image(pymupdf.Rect(w - 188, 41, w - 166, 63), filename=ROYAL_SWASTIKA_PATH, keep_proportion=True)

    inv_txt = _INVOCATION_TRI.get(lang, _INVOCATION_TRI["en"])
    inv_size = "11.5pt" if lang == "en" else "14pt"
    inv_html = (
        f"<div style='text-align:center;font-size:{inv_size};font-weight:700;"
        f"color:#4E1212;line-height:1.15;letter-spacing:0.3pt;'>{html.escape(inv_txt)}</div>"
    )
    _queue_or_insert_html(page, pymupdf.Rect(190, 41, w - 190, 66), inv_html, css, archive, batch)

    # Gold divider line with central maroon-filled diamond ornament
    page.draw_line(pymupdf.Point(172, 68), pymupdf.Point(w - 172, 68), color=GOLD_DARK_RGB, width=0.9)
    page.draw_polyline(
        [
            pymupdf.Point(cx, 64.5),
            pymupdf.Point(cx + 4.5, 68),
            pymupdf.Point(cx, 71.5),
            pymupdf.Point(cx - 4.5, 68),
            pymupdf.Point(cx, 64.5),
        ],
        color=GOLD_DARK_RGB,
        fill=MAROON_RGB,
        width=0.7,
    )

    t_len = len(title or "")
    t_pt = "19.5pt" if t_len <= 24 else ("16pt" if t_len <= 42 else "13.8pt")
    badge_html = (
        f"<div style='font-size:6.8pt;font-weight:700;color:#8B5A00;letter-spacing:0.5pt;margin-bottom:1.5pt;'>{html.escape(badge)}</div>"
        if badge
        else ""
    )
    title_html = (
        "<div style='text-align:center;'>"
        + badge_html
        + f"<div style='font-size:{t_pt};font-weight:700;color:#6E1515;line-height:1.14;'>{html.escape(title)}</div>"
        + f"<div style='font-size:7.6pt;font-weight:700;color:#7A4E10;margin-top:2.5pt;line-height:1.22;'>{html.escape(subtitle)}</div>"
        + "</div>"
    )
    _queue_or_insert_html(page, pymupdf.Rect(134, 73, w - 134, 134), title_html, css, archive, batch, fit=True)
    return 138.0


def draw_royal_inner_banner(
    page: pymupdf.Page,
    *,
    title: str,
    subtitle: str,
    css: str,
    archive: pymupdf.Archive | None,
    badge: str = "",
    margin: float = 40.0,
    batch: Any | None = None,
) -> float:
    """Compact ornate section banner for secondary chart pages (Page 2+) inside parchment frame."""
    w = page.rect.width
    rect = pymupdf.Rect(margin, 46, w - margin, 102)
    _draw_ornate_box_mupdf(page, rect, fill=CARD_FILL_RGB)
    badge_html = (
        f"<div style='font-size:6.8pt;font-weight:700;color:#8B5A00;letter-spacing:0.5pt;'>{html.escape(badge)}</div>"
        if badge
        else ""
    )
    inner_html = (
        "<div style='text-align:center;'>"
        + badge_html
        + f"<div style='font-size:14pt;font-weight:700;color:#6E1515;line-height:1.15;'>{html.escape(title)}</div>"
        + f"<div style='font-size:7.8pt;font-weight:700;color:#5C3A16;margin-top:2pt;'>{html.escape(subtitle)}</div>"
        + "</div>"
    )
    _queue_or_insert_html(
        page,
        pymupdf.Rect(margin + 12, 52, w - margin - 12, 98),
        inner_html,
        css,
        archive,
        batch,
        fit=True,
    )
    return 112.0


def draw_royal_cover_brand_card(
    page: pymupdf.Page,
    *,
    lang: str,
    css: str,
    archive: pymupdf.Archive | None,
    subtitle_note: str = "",
    rect: pymupdf.Rect | None = None,
    batch: Any | None = None,
) -> None:
    """Draw the signature bottom DivinLink Royal Branding Card on Page 1."""
    w = page.rect.width
    box = rect if rect is not None else pymupdf.Rect(68, 696, w - 68, 782)
    _draw_ornate_box_mupdf(page, box, fill=CARD_FILL_RGB)

    has_logo = os.path.exists(DIVINLINK_LOGO_PATH)
    if has_logo:
        logo_h = min(52.0, box.height - 20.0)
        ly0 = (box.y0 + box.y1 - logo_h) / 2.0
        page.insert_image(
            pymupdf.Rect(box.x0 + 14, ly0, box.x0 + 14 + logo_h, ly0 + logo_h),
            filename=DIVINLINK_LOGO_PATH,
            keep_proportion=True,
        )
        tx0 = box.x0 + 22 + logo_h
    else:
        tx0 = box.x0 + 12

    sub = subtitle_note or _BRAND_CARD_SUB_TRI.get(lang, _BRAND_CARD_SUB_TRI["en"])
    eyebrow = "DIVINLINK ASTROLOGY"
    brand_title = (
        "DivinLink — বৈদিক জ্যোতিষ ও কর্মবিজ্ঞান"
        if lang == "bn"
        else ("DivinLink — वैदिक ज्योतिष एवं कर्म विज्ञान" if lang == "hi" else "DivinLink — Authentic Vedic Astrology Platform")
    )
    card_html = (
        "<div style='text-align:center;'>"
        f"<div style='font-size:7.2pt;font-weight:700;color:#8B5A00;letter-spacing:0.6pt;'>{html.escape(eyebrow)}</div>"
        f"<div style='font-size:11.2pt;font-weight:700;color:#4E1212;margin-top:2pt;'>{html.escape(brand_title)}</div>"
        f"<div style='font-size:7.2pt;font-weight:700;color:#6E1515;margin-top:2pt;'>{html.escape(sub)}</div>"
        "<div style='font-size:8pt;font-weight:700;color:#6E1515;margin-top:3.5pt;'>www.divinlink.com &nbsp;&nbsp;|&nbsp;&nbsp; support@divinlink.com</div>"
        "</div>"
    )
    _queue_or_insert_html(
        page,
        pymupdf.Rect(tx0, box.y0 + 8, box.x1 - 12, box.y1 - 8),
        card_html,
        css,
        archive,
        batch,
        fit=True,
    )


def stamp_royal_inner_header_footer(
    page: pymupdf.Page,
    *,
    page_num: int,
    total_pages: int,
    footer_text: str,
    lang: str,
    css: str,
    archive: pymupdf.Archive | None,
) -> None:
    """Stamp matching Kundli royal inner running header, footer, and circled page number."""
    w, h = page.rect.width, page.rect.height
    hdr_txt = _INNER_HEADER_TRI.get(lang, _INNER_HEADER_TRI["en"])
    kwargs: dict[str, Any] = {"css": css}
    if archive is not None:
        kwargs["archive"] = archive

    page.insert_htmlbox(
        pymupdf.Rect(45, 22, w - 45, 42),
        f"<div style='text-align:center;font-size:7.8pt;font-weight:700;color:#6E1515;'>{html.escape(hdr_txt)}</div>",
        **kwargs,
    )
    page.insert_htmlbox(
        pymupdf.Rect(45, h - 40, w - 80, h - 22),
        f"<div style='text-align:left;font-size:7.0pt;color:#7A4E10;'>{html.escape(footer_text)}</div>",
        **kwargs,
    )
    page.draw_circle(
        pymupdf.Point(w - 55, h - 32),
        10.5,
        color=GOLD_DARK_RGB,
        fill=CREAM_FILL_RGB,
        width=0.9,
    )
    page.insert_textbox(
        pymupdf.Rect(w - 69, h - 38.5, w - 41, h - 24),
        str(page_num),
        fontsize=7.6,
        fontname="helv",
        color=MAROON_RGB,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

