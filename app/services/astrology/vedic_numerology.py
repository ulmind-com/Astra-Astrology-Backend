"""Vedic Numerology Grid (3-1-9 / 6-7-5 / 2-8-4), Yogas, Remedies & 45-Year Dasha Engine.

Implements the classical Indian Vedic Numerology system:
- 3x3 Vedic Grid:
    Row 1 (Mental Plane):    3 (Jupiter, NE) | 1 (Sun, E)     | 9 (Mars, SE)
    Row 2 (Emotional Plane): 6 (Venus, N)    | 7 (Ketu, Ctr)  | 5 (Mercury, S)
    Row 3 (Practical Plane): 2 (Moon, NW)    | 8 (Saturn, W)  | 4 (Rahu, SW)
- Digits filled: all non-zero digits from DOB (DDMMYYYY) + Mulank + Bhagyank.
- 6 Vedic Yogas (3 Horizontal Planes + 3 Vertical Columns).
- Per-number frequency analysis (0, 1, 2, 3+ occurrences) + Vastu/remedies.
- 45-Year Sequential Mahadasha Cycle (1..9 years) with Antardashas & Friendship Synergy.
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.services.astrology import numerology_digits as nd

VEDIC_GRID_ORDER: list[int] = [3, 1, 9, 6, 7, 5, 2, 8, 4]

VEDIC_CELL_META: dict[int, dict[str, Any]] = {
    3: {
        "planet_en": "Jupiter", "planet_bn": "বৃহস্পতি", "planet_hi": "गुरु",
        "dir_en": "North-East", "dir_bn": "ঈশান", "dir_hi": "ईशान",
        "trait_en": "Wisdom, Knowledge", "trait_bn": "জ্ঞান, প্রজ্ঞা ও শিক্ষা", "trait_hi": "ज्ञान, बुद्धि और आशावाद",
    },
    1: {
        "planet_en": "Sun", "planet_bn": "সূর্য", "planet_hi": "सूर्य",
        "dir_en": "East", "dir_bn": "পূর্ব", "dir_hi": "पूर्व",
        "trait_en": "Leadership, Soul, Ego", "trait_bn": "নেতৃত্ব, আত্মা ও সম্মান", "trait_hi": "नेतृत्व, अहंकार और अभिव्यक्ति",
    },
    9: {
        "planet_en": "Mars", "planet_bn": "মঙ্গল", "planet_hi": "मंगल",
        "dir_en": "South-East", "dir_bn": "আগ্নেয়", "dir_hi": "आग्नेय",
        "trait_en": "Energy, Courage, Action", "trait_bn": "শক্তি, সাহস ও পরাক্রম", "trait_hi": "ऊर्जा, साहस, पराक्रम",
    },
    6: {
        "planet_en": "Venus", "planet_bn": "শুক্র", "planet_hi": "शुक्र",
        "dir_en": "North", "dir_bn": "উত্তর", "dir_hi": "उत्तर",
        "trait_en": "Luxury, Harmony, Art", "trait_bn": "বৈভব, প্রেম ও শিল্প", "trait_hi": "लग्ज़री, प्रेम और कला",
    },
    7: {
        "planet_en": "Ketu", "planet_bn": "কেতু", "planet_hi": "केतु",
        "dir_en": "Center (Brahma)", "dir_bn": "কেন্দ্র (ব্রহ্মস্থান)", "dir_hi": "केंद्र (ब्रह्मस्थान)",
        "trait_en": "Intuition, Spirituality", "trait_bn": "অন্তর্দৃষ্টি, গবেষণা ও আধ্যাত্মিকতা", "trait_hi": "अध्यात्म, शोध और अंतर्ज्ञान",
    },
    5: {
        "planet_en": "Mercury", "planet_bn": "বুধ", "planet_hi": "बुध",
        "dir_en": "South", "dir_bn": "দক্ষিণ", "dir_hi": "दक्षिण",
        "trait_en": "Intellect, Communication", "trait_bn": "বুদ্ধি, বাণী ও ভারসাম্য", "trait_hi": "संतुलन, बुद्धि और संवाद",
    },
    2: {
        "planet_en": "Moon", "planet_bn": "চন্দ্র", "planet_hi": "चंद्र",
        "dir_en": "North-West", "dir_bn": "বায়ব্য", "dir_hi": "वायव्य",
        "trait_en": "Emotions, Mind", "trait_bn": "মন, আবেগ ও সংবেদনশীলতা", "trait_hi": "मन, भावनाएं और संवेदनशीलता",
    },
    8: {
        "planet_en": "Saturn", "planet_bn": "শনি", "planet_hi": "शनि",
        "dir_en": "West", "dir_bn": "পশ্চিম", "dir_hi": "पश्चिम",
        "trait_en": "Discipline, Hard Work", "trait_bn": "কর্ম, শৃঙ্খলা ও ন্যায়", "trait_hi": "कर्म, अनुशासन और धैर्य",
    },
    4: {
        "planet_en": "Rahu", "planet_bn": "রাহু", "planet_hi": "राहु",
        "dir_en": "South-West", "dir_bn": "নৈঋত", "dir_hi": "नैऋत्य",
        "trait_en": "Illusion, Ambition, Vision", "trait_bn": "প্রযুক্তি, বাস্তবতা ও উচ্চাকাঙ্ক্ষা", "trait_hi": "तकनीक, व्यावहारिकता और महत्वाकांक्षा",
    },
}

VEDIC_YOGAS_DEF: list[dict[str, Any]] = [
    {
        "code": "mental_plane",
        "digits": [3, 1, 9],
        "type": "plane",
        "name_en": "Mental & Intellectual Raj Yoga (3-1-9)",
        "name_bn": "মানসিক ও বৌদ্ধিক রাজযোগ (৩-১-৯)",
        "name_hi": "मानसिक एवं बौद्धिक राजयोग (3-1-9)",
        "desc_en": "Strong leadership, sharp intellect, foresight, and administrative/management talent.",
        "desc_bn": "দৃঢ় নেতৃত্ব, তীক্ষ্ণ বুদ্ধিমত্তা, দূরদর্শিতা এবং শিক্ষা ও প্রশাসনে দক্ষতা।",
        "desc_hi": "प्रबल विचार शक्ति, नेतृत्व क्षमता, दूरदर्शिता और प्रबंधन कौशल।",
    },
    {
        "code": "emotional_plane",
        "digits": [6, 7, 5],
        "type": "plane",
        "name_en": "Emotional & Spiritual Balance Yoga (6-7-5)",
        "name_bn": "ভাবনা ও আধ্যাত্মিক সন্তুলন যোগ (৬-৭-৫)",
        "name_hi": "भावनात्मक एवं आध्यात्मिक संतुलन योग (6-7-5)",
        "desc_en": "Artistic sensitivity, intuition, expressive communication, and inner spiritual calm.",
        "desc_bn": "শিল্পানুরাগ, প্রখর অন্তর্দৃষ্টি, সুন্দর বাগ্মিতা এবং মানসিক প্রশান্তি।",
        "desc_hi": "कलात्मक अभिरुचि, अंतर्ज्ञान, संवाद कौशल और आध्यात्मिक संतुलन।",
    },
    {
        "code": "practical_plane",
        "digits": [2, 8, 4],
        "type": "plane",
        "name_en": "Practical & Wealth Raj Yoga (2-8-4)",
        "name_bn": "কর্ম ও ধন রাজযোগ (২-৮-৪)",
        "name_hi": "कर्म एवं व्यावहारिक धन राजयोग (2-8-4)",
        "desc_en": "Grounded execution, endurance, real estate/business acumen, and steady wealth building.",
        "desc_bn": "বাস্তববাদী কর্মদক্ষতা, ধৈর্য, ব্যবসা ও রিয়েল এস্টেটে স্থায়ী সাফল্য।",
        "desc_hi": "व्यावहारिक सोच, परिश्रम, धैर्य और व्यापार/संपत्ति में स्थायी सफलता।",
    },
    {
        "code": "will_column",
        "digits": [3, 6, 2],
        "type": "column",
        "name_en": "Iccha / Desire Column (3-6-2)",
        "name_bn": "ইচ্ছা স্তম্ভ (৩-৬-২)",
        "name_hi": "इच्छा स्तंभ (3-6-2)",
        "desc_en": "Clarity of desires, emotional priorities, and purposeful goal setting.",
        "desc_bn": "জীবনের লক্ষ্য ও আকাঙ্ক্ষার স্পষ্টতা এবং মানসিক অগ্রাধিকারের সচেতনতা।",
        "desc_hi": "इच्छाओं, प्राथमिकताओं और जीवन लक्ष्यों के प्रति स्पष्ट जागरूकता।",
    },
    {
        "code": "willpower_column",
        "digits": [1, 7, 8],
        "type": "column",
        "name_en": "Icchashakti / Willpower Column (1-7-8)",
        "name_bn": "ইচ্ছাশক্তি স্তম্ভ (১-৭-৮)",
        "name_hi": "इच्छाशक्ति स्तंभ (1-7-8)",
        "desc_en": "Unwavering determination, resilience under pressure, and staying power.",
        "desc_bn": "দৃঢ় সংকল্প, প্রতিকূল পরিস্থিতিতে অটল মনোবল এবং ধৈর্যশক্তি।",
        "desc_hi": "दृढ़ संकल्प, आत्मबल और कठिन परिस्थितियों में लक्ष्य पर टिके रहने की शक्ति।",
    },
    {
        "code": "action_column",
        "digits": [9, 5, 4],
        "type": "column",
        "name_en": "Kriyanvayan / Action Column (9-5-4)",
        "name_bn": "ক্রিয়ান্বয়ন স্তম্ভ (৯-৫-৪)",
        "name_hi": "क्रियान्वयन स्तंभ (9-5-4)",
        "desc_en": "Turning ideas into organized action through courage, planning, and technical skill.",
        "desc_bn": "চিন্তাকে দ্রুত ও সুশৃঙ্খলভাবে বাস্তবে রূপান্তর করার কর্মক্ষমতা।",
        "desc_hi": "विचारों को कार्यरूप देने की सक्रिय क्षमता और व्यावहारिक क्रियान्वयन।",
    },
]

# Planetary friendship table for Vedic Numerology (pages 18-19)
VEDIC_FRIENDSHIP: dict[int, dict[str, set[int]]] = {
    1: {"friend": {2, 3, 5, 9}, "neutral": {4, 7}, "enemy": {6, 8}},
    2: {"friend": {1, 3, 5}, "neutral": {4, 7, 8, 9}, "enemy": {6}},
    3: {"friend": {1, 2, 9}, "neutral": {5, 7, 8}, "enemy": {4, 6}},
    4: {"friend": {5, 6, 7, 8}, "neutral": {1, 2}, "enemy": {3, 9}},
    5: {"friend": {1, 2, 3, 6, 7}, "neutral": {4, 8, 9}, "enemy": set()},
    6: {"friend": {4, 5, 7, 8}, "neutral": {9}, "enemy": {1, 2, 3}},
    7: {"friend": {1, 3, 4, 5, 6}, "neutral": {2, 8}, "enemy": {9}},
    8: {"friend": {4, 5, 6, 7}, "neutral": {3, 9}, "enemy": {1, 2}},
    9: {"friend": {1, 2, 3}, "neutral": {6, 7, 8}, "enemy": {4, 5}},
}


def _synergy_label(md: int, ad: int) -> tuple[str, str, str]:
    rel_set = VEDIC_FRIENDSHIP.get(md, {})
    if ad == md or ad in rel_set.get("friend", set()):
        return ("Great Synergy (Friendly)", "মিত্র যোগ (অতি শুভ)", "मित्र योग (अति शुभ)")
    if ad in rel_set.get("neutral", set()):
        return ("Good Synergy (Neutral)", "সম যোগ (শুভ)", "सम योग (अच्छा)")
    return ("Mixed / Effort Needed (Inimical)", "শত্রু/মিশ্র যোগ (সতর্কতা)", "शत्रु/मिश्रित योग (सावधानी)")


def _anniversary(birth: date, years: int) -> date:
    """The birthday `years` after birth. 29 February falls on the 28th in common years."""
    year = birth.year + years
    last_day = calendar.monthrange(year, birth.month)[1]
    return date(year, birth.month, min(birth.day, last_day))


def calculate_vedic_numerology(
    birth_date_str: str,
    mulank: int,
    bhagyank: int,
    today: date | None = None,
) -> dict[str, Any]:
    """Computes the 3x3 Vedic Numerology Grid, Yogas, Remedies, and 45-Year Dasha."""
    parts = birth_date_str.split("-")
    b_year, b_month, b_day = int(parts[0]), int(parts[1]), int(parts[2])
    dob_digits = [int(ch) for ch in f"{b_day:02d}{b_month:02d}{b_year:04d}" if ch.isdigit() and ch != "0"]
    all_digits = dob_digits + [mulank, bhagyank]

    counts: dict[int, int] = dict.fromkeys(range(1, 10), 0)
    for d in all_digits:
        if 1 <= d <= 9:
            counts[d] += 1

    grid_cells = []
    missing_numbers = []
    for d in VEDIC_GRID_ORDER:
        meta = VEDIC_CELL_META[d]
        cnt = counts[d]
        verdict, work, health, remedy = nd.reading(d, cnt), nd.WORK[d], nd.HEALTH[d], nd.REMEDY[d]
        if cnt == 0:
            missing_numbers.append({
                "digit": d,
                "planet_en": meta["planet_en"],
                "planet_bn": meta["planet_bn"],
                "planet_hi": meta["planet_hi"],
                "direction_en": meta["dir_en"],
                "direction_bn": meta["dir_bn"],
                "direction_hi": meta["dir_hi"],
                "remedy_en": remedy[0],
                "remedy_bn": remedy[1],
                "remedy_hi": remedy[2],
            })
        grid_cells.append({
            "digit": d,
            "count": cnt,
            "repeated": str(d) * cnt if cnt > 0 else "",
            "planet_en": meta["planet_en"],
            "planet_bn": meta["planet_bn"],
            "planet_hi": meta["planet_hi"],
            "direction_en": meta["dir_en"],
            "direction_bn": meta["dir_bn"],
            "direction_hi": meta["dir_hi"],
            "trait_en": meta["trait_en"],
            "trait_bn": meta["trait_bn"],
            "trait_hi": meta["trait_hi"],
            "verdict_en": verdict[0],
            "verdict_bn": verdict[1],
            "verdict_hi": verdict[2],
            "work_en": work[0],
            "work_bn": work[1],
            "work_hi": work[2],
            "health_en": health[0],
            "health_bn": health[1],
            "health_hi": health[2],
            "remedy_en": remedy[0],
            "remedy_bn": remedy[1],
            "remedy_hi": remedy[2],
        })

    yogas = []
    for yg in VEDIC_YOGAS_DEF:
        present = [d for d in yg["digits"] if counts[d] > 0]
        missing = [d for d in yg["digits"] if counts[d] == 0]
        empty = nd.EMPTY_ROW.get(yg["code"], ("", "", "")) if not present else ("", "", "")
        yogas.append({
            "code": yg["code"],
            "type": yg["type"],
            "digits": yg["digits"],
            "is_active": len(missing) == 0,
            "completion_pct": round((len(present) / len(yg["digits"])) * 100),
            "present_digits": present,
            "missing_digits": missing,
            "name_en": yg["name_en"],
            "name_bn": yg["name_bn"],
            "name_hi": yg["name_hi"],
            "desc_en": yg["desc_en"],
            "desc_bn": yg["desc_bn"],
            "desc_hi": yg["desc_hi"],
            "empty_en": empty[0],
            "empty_bn": empty[1],
            "empty_hi": empty[2],
        })

    # 45-Year Vedic Numerology Dasha Cycle (2 cycles = 90 years from birth)
    ref_today = today or datetime.now(ZoneInfo("Asia/Kolkata")).date()
    birth_dt = date(b_year, b_month, b_day)
    dashas = []
    cur_start = birth_dt
    cur_num = mulank
    elapsed_years = 0
    for _ in range(18):  # 2 x 45 = 90 years
        dur_yrs = cur_num
        elapsed_years += dur_yrs
        # Each boundary is measured from birth, never chained from the previous one,
        # so the birth day (29th-31st included) is kept for all 90 years.
        cur_end = _anniversary(birth_dt, elapsed_years)
        is_cur_md = cur_start <= ref_today < cur_end
        meta = VEDIC_CELL_META[cur_num]

        # Antardashas run through all nine numbers (1+...+9 = 45), each taking
        # number/45 of the mahadasha. Boundaries come from the running total, so
        # rounding never builds up across the nine.
        antardashas = []
        ad_start = cur_start
        ad_num = cur_num
        total_md_days = (cur_end - cur_start).days
        ad_elapsed = 0
        for i in range(9):
            ad_elapsed += ad_num
            ad_end = (
                cur_end
                if i == 8
                else cur_start + timedelta(days=round(total_md_days * ad_elapsed / 45))
            )
            ad_meta = VEDIC_CELL_META[ad_num]
            syn_en, syn_bn, syn_hi = _synergy_label(cur_num, ad_num)
            antardashas.append({
                "number": ad_num,
                "planet_en": ad_meta["planet_en"],
                "planet_bn": ad_meta["planet_bn"],
                "planet_hi": ad_meta["planet_hi"],
                "start_date": ad_start.isoformat(),
                "end_date": ad_end.isoformat(),
                "is_current": is_cur_md and (ad_start <= ref_today < ad_end),
                "synergy_en": syn_en,
                "synergy_bn": syn_bn,
                "synergy_hi": syn_hi,
            })
            ad_start = ad_end
            ad_num = (ad_num % 9) + 1

        dashas.append({
            "number": cur_num,
            "planet_en": meta["planet_en"],
            "planet_bn": meta["planet_bn"],
            "planet_hi": meta["planet_hi"],
            "duration_years": dur_yrs,
            "start_date": cur_start.isoformat(),
            "end_date": cur_end.isoformat(),
            "is_current": is_cur_md,
            "antardashas": antardashas,
        })
        cur_start = cur_end
        cur_num = (cur_num % 9) + 1

    return {
        "grid_sequence": "3-1-9 / 6-7-5 / 2-8-4",
        "grid_cells": grid_cells,
        "yogas": yogas,
        "missing_numbers": missing_numbers,
        "dasha_cycle": dashas,
    }
