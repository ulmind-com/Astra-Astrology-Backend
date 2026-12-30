"""Advanced Dasha Calculation Engine.

Based on client resource documents:
- Rahul Pandat PDFs/Kusthi Rules/matching-pdf-english.pdf (4-level Vimshottari Dasha with exact timestamps)
- Astrology Data and API Solutions - Google Gemini.pdf (self-hosted ephemeris, exact Moon degrees)
- Basics of Kundali Reading Explained.pdf (Functional benefic/malefic, Yogakaraka, Maraka, house placements)
- Rahul Kaushik - KP Astrology: The Hidden Secrets.pdf (Ch. 9 remedies, Dasha balance & Sub-lord interactions)

Provides:
1. True Pre-natal Inception Vimshottari hierarchy (eliminating Antardasha compression bug)
2. 5-Tier Vimshottari micro-timing (Mahadasha, Antar, Pratyantar, Sookshma, Pran Dasha down to exact minute)
3. Current running Dasha snapshot with live remaining days and countdown metrics
4. Dasha Sandhi & Chidra Dasha warning detector
5. Personalized Kundli-Aware Dasha Phala (Lagna-specific Yogakaraka, Maraka, house placement, dignity)
6. Yogini Dasha (36-year cycle, 8 Yoginis from Janma Nakshatra with Antar-Yogini breakdown)
7. Live Dasha-Gochar (Transit Overlay) synergy engine with Saturn's Sade Sati phase detection
8. Interactive Life Timeline Bar segments from birth to 100+ years
"""

from datetime import UTC, datetime, timedelta, timezone, tzinfo
from typing import Any
from zoneinfo import ZoneInfo
from loguru import logger

from app.schemas.astrology import (
    CurrentRunningDashaInfo,
    DashaSandhiChidraInfo,
    DashaTimelineSegment,
    DashaTransitSynergy,
    KPCalculateRequest,
    KPCalculateResponse,
    KPDashaPeriod,
    PersonalizedDashaPhalaItem,
    YoginiDashaSystem,
    YoginiPeriodItem,
)
from app.services.astrology.badhak import badhak_lord, never_wear
from app.services.astrology.dasha_extensions import build_dasha_canon_bundle
from app.services.astrology.dasha_insights_i18n import dasha_insight
from app.services.astrology.gochar import house_name
from app.services.astrology.kp_calculator import (
    DASHA_INSIGHTS,
    DASHA_LORDS_ORDER,
    DASHA_YEARS,
    NAKSHATRAS_DATA,
    RASHIS_DATA,
    TOTAL_DASHA_YEARS,
    calculate_kp,
)
from app.services.astrology.timezone_resolver import resolve as resolve_timezone

# NASA JPL ephemeris for real-time transit calculation
try:
    from app.services.astrology.ephemeris import swe

    HAS_SWISSEPH = True
except (ImportError, Exception) as exc:
    swe = None  # type: ignore
    HAS_SWISSEPH = False
    logger.warning(f"NASA JPL ephemeris not available in dasha_calculator: {exc}")

# Yogini Dasha definitions (36-year cycle)
YOGINI_NAMES = [
    "Mangala",
    "Pingala",
    "Dhanya",
    "Bhramari",
    "Bhadrika",
    "Ulka",
    "Siddha",
    "Sankata",
]
YOGINI_YEARS = {
    "Mangala": 1,
    "Pingala": 2,
    "Dhanya": 3,
    "Bhramari": 4,
    "Bhadrika": 5,
    "Ulka": 6,
    "Siddha": 7,
    "Sankata": 8,
}
YOGINI_RULERS = {
    "Mangala": "Moon",
    "Pingala": "Sun",
    "Dhanya": "Jupiter",
    "Bhramari": "Mars",
    "Bhadrika": "Mercury",
    "Ulka": "Saturn",
    "Siddha": "Venus",
    "Sankata": "Rahu",
}
YOGINI_NATURES = {
    "Mangala": "Benefic",
    "Pingala": "Neutral",
    "Dhanya": "Benefic",
    "Bhramari": "Challenging",
    "Bhadrika": "Benefic",
    "Ulka": "Challenging",
    "Siddha": "Benefic",
    "Sankata": "Challenging",
}
TOTAL_YOGINI_YEARS = 36

# Classical Planetary Dignity Signs
EXALTATION_SIGNS = {
    "Sun": 0,  # Aries
    "Moon": 1,  # Taurus
    "Mars": 9,  # Capricorn
    "Mercury": 5,  # Virgo
    "Jupiter": 3,  # Cancer
    "Venus": 11,  # Pisces
    "Saturn": 6,  # Libra
    "Rahu": 2,  # Gemini / Taurus
    "Ketu": 8,  # Sagittarius / Scorpio
}
DEBILITATION_SIGNS = {
    "Sun": 6,  # Libra
    "Moon": 7,  # Scorpio
    "Mars": 3,  # Cancer
    "Mercury": 11,  # Pisces
    "Jupiter": 9,  # Capricorn
    "Venus": 5,  # Virgo
    "Saturn": 0,  # Aries
    "Rahu": 8,  # Sagittarius
    "Ketu": 2,  # Gemini
}
OWN_SIGNS = {
    "Sun": [4],  # Leo
    "Moon": [3],  # Cancer
    "Mars": [0, 7],  # Aries, Scorpio
    "Mercury": [2, 5],  # Gemini, Virgo
    "Jupiter": [8, 11],  # Sagittarius, Pisces
    "Venus": [1, 6],  # Taurus, Libra
    "Saturn": [9, 10],  # Capricorn, Aquarius
    "Rahu": [10],  # Co-rules Aquarius
    "Ketu": [7],  # Co-rules Scorpio
}

# Lagna Functional Nature Matrix based on Parashara Hora Shastra & Basics of Kundali Reading Explained
LAGNA_FUNCTIONAL_RULES: dict[int, dict[str, str]] = {
    # 0: Aries
    0: {
        "Mars": "Functional Benefic (Lagna Lord)",
        "Sun": "Functional Benefic (5th Lord - Trikona)",
        "Jupiter": "Functional Benefic (9th Lord - Bhagyadhipati)",
        "Moon": "Neutral (4th Lord)",
        "Venus": "Maraka (2nd & 7th Lord)",
        "Mercury": "Functional Malefic (3rd & 6th Lord)",
        "Saturn": "Badhaka & Upachaya (10th & 11th Lord)",
        "Rahu": "Functional Malefic",
        "Ketu": "Neutral / Mokshakaraka",
    },
    # 1: Taurus
    1: {
        "Saturn": "Yogakaraka (9th & 10th Lord - Supreme Kendra/Trikona)",
        "Mercury": "Functional Benefic (2nd & 5th Lord)",
        "Venus": "Functional Benefic (Lagna & 6th Lord)",
        "Sun": "Neutral (4th Lord)",
        "Moon": "Exalted Friend (3rd Lord)",
        "Mars": "Maraka & Malefic (7th & 12th Lord)",
        "Jupiter": "Functional Malefic (8th & 11th Lord)",
        "Rahu": "Functional Benefic (Exalted friend of Venus)",
        "Ketu": "Functional Malefic",
    },
    # 2: Gemini
    2: {
        "Mercury": "Functional Benefic (Lagna & 4th Lord)",
        "Venus": "Functional Benefic (5th & 12th Lord)",
        "Saturn": "Functional Benefic (8th & 9th Lord - Bhagyadhipati)",
        "Sun": "Neutral (3rd Lord)",
        "Moon": "Maraka (2nd Lord)",
        "Jupiter": "Maraka & Kendradhipati Dosha (7th & 10th Lord)",
        "Mars": "Functional Malefic (6th & 11th Lord)",
        "Rahu": "Functional Benefic (Exalted)",
        "Ketu": "Functional Malefic (Debilitated)",
    },
    # 3: Cancer
    3: {
        "Mars": "Yogakaraka (5th & 10th Lord - Supreme Benefic)",
        "Moon": "Functional Benefic (Lagna Lord)",
        "Jupiter": "Functional Benefic (6th & 9th Lord - Bhagyadhipati)",
        "Sun": "Neutral Benefic (2nd Lord)",
        "Saturn": "Maraka & Dusthana (7th & 8th Lord)",
        "Mercury": "Functional Malefic (3rd & 12th Lord)",
        "Venus": "Badhaka & Malefic (4th & 11th Lord)",
        "Rahu": "Functional Malefic",
        "Ketu": "Neutral",
    },
    # 4: Leo
    4: {
        "Mars": "Yogakaraka (4th & 9th Lord - Supreme Benefic)",
        "Sun": "Functional Benefic (Lagna Lord)",
        "Jupiter": "Functional Benefic (5th & 8th Lord)",
        "Moon": "Neutral (12th Lord)",
        "Mercury": "Neutral (2nd & 11th Lord)",
        "Venus": "Functional Malefic (3rd & 10th Lord)",
        "Saturn": "Maraka & Malefic (6th & 7th Lord)",
        "Rahu": "Functional Malefic",
        "Ketu": "Neutral",
    },
    # 5: Virgo
    5: {
        "Mercury": "Functional Benefic (Lagna & 10th Lord)",
        "Venus": "Functional Benefic (2nd & 9th Lord - Bhagyadhipati)",
        "Saturn": "Functional Benefic (5th & 6th Lord)",
        "Sun": "Neutral (12th Lord)",
        "Moon": "Neutral (11th Lord)",
        "Jupiter": "Maraka & Kendradhipati Dosha (4th & 7th Lord)",
        "Mars": "Functional Malefic (3rd & 8th Lord)",
        "Rahu": "Functional Benefic",
        "Ketu": "Functional Malefic",
    },
    # 6: Libra
    6: {
        "Saturn": "Yogakaraka (4th & 5th Lord - Supreme Benefic)",
        "Mercury": "Functional Benefic (9th & 12th Lord - Bhagyadhipati)",
        "Venus": "Functional Benefic (Lagna & 8th Lord)",
        "Moon": "Functional Benefic (10th Lord)",
        "Sun": "Badhaka (11th Lord)",
        "Mars": "Maraka (2nd & 7th Lord)",
        "Jupiter": "Functional Malefic (3rd & 6th Lord)",
        "Rahu": "Functional Benefic",
        "Ketu": "Functional Malefic",
    },
    # 7: Scorpio
    7: {
        "Jupiter": "Functional Benefic (2nd & 5th Lord)",
        "Moon": "Functional Benefic (9th Lord - Bhagyadhipati)",
        "Mars": "Functional Benefic (Lagna & 6th Lord)",
        "Sun": "Functional Benefic (10th Lord - Karma)",
        "Venus": "Maraka (7th & 12th Lord)",
        "Saturn": "Neutral / Malefic (3rd & 4th Lord)",
        "Mercury": "Functional Malefic (8th & 11th Lord)",
        "Rahu": "Functional Malefic",
        "Ketu": "Functional Benefic (Exalted co-ruler)",
    },
    # 8: Sagittarius
    8: {
        "Jupiter": "Functional Benefic (Lagna & 4th Lord)",
        "Sun": "Functional Benefic (9th Lord - Bhagyadhipati)",
        "Mars": "Functional Benefic (5th & 12th Lord)",
        "Moon": "Neutral (8th Lord)",
        "Mercury": "Maraka & Kendradhipati (7th & 10th Lord)",
        "Saturn": "Maraka (2nd & 3rd Lord)",
        "Venus": "Functional Malefic (6th & 11th Lord)",
        "Rahu": "Functional Malefic",
        "Ketu": "Functional Benefic (Exalted)",
    },
    # 9: Capricorn
    9: {
        "Venus": "Yogakaraka (5th & 10th Lord - Supreme Benefic)",
        "Mercury": "Functional Benefic (6th & 9th Lord - Bhagyadhipati)",
        "Saturn": "Functional Benefic (Lagna & 2nd Lord)",
        "Sun": "Neutral (8th Lord)",
        "Moon": "Maraka (7th Lord)",
        "Mars": "Badhaka (4th & 11th Lord)",
        "Jupiter": "Functional Malefic (3rd & 12th Lord)",
        "Rahu": "Functional Benefic",
        "Ketu": "Neutral",
    },
    # 10: Aquarius
    10: {
        "Venus": "Yogakaraka (4th & 9th Lord - Supreme Benefic)",
        "Saturn": "Functional Benefic (Lagna & 12th Lord)",
        "Mercury": "Functional Benefic (5th & 8th Lord)",
        "Sun": "Maraka (7th Lord)",
        "Moon": "Functional Malefic (6th Lord)",
        "Mars": "Neutral Malefic (3rd & 10th Lord)",
        "Jupiter": "Maraka & Malefic (2nd & 11th Lord)",
        "Rahu": "Functional Benefic (Co-ruler)",
        "Ketu": "Neutral",
    },
    # 11: Pisces
    11: {
        "Moon": "Functional Benefic (5th Lord - Trikona)",
        "Mars": "Functional Benefic (2nd & 9th Lord - Bhagyadhipati)",
        "Jupiter": "Functional Benefic (Lagna & 10th Lord)",
        "Sun": "Neutral (6th Lord)",
        "Mercury": "Maraka & Kendradhipati (4th & 7th Lord)",
        "Venus": "Functional Malefic (3rd & 8th Lord)",
        "Saturn": "Maraka & Malefic (11th & 12th Lord)",
        "Rahu": "Functional Malefic",
        "Ketu": "Functional Benefic (Exalted)",
    },
}

# Chidra Dasha Specific Alerts (9th and final Antardasha of Mahadasha)
CHIDRA_DASHA_ALERTS = {
    (
        "Ketu",
        "Mercury",
    ): "Final phase of Ketu Mahadasha. Transitioning to 20-year Venus period. Mental restlessness, skin sensitivity, and major spiritual closure.",
    (
        "Venus",
        "Ketu",
    ): "Final phase of Venus Mahadasha. Moving into Sun Mahadasha. Detachment from luxury, relationship reassessment, and sudden career shifts.",
    (
        "Sun",
        "Venus",
    ): "Final phase of Sun Mahadasha. Preparing for 10-year Moon Mahadasha. Ego softening, domestic focus, and health recovery.",
    (
        "Moon",
        "Sun",
    ): "Final phase of Moon Mahadasha. Transitioning to Mars Mahadasha. Emotional assertiveness, property matters, and vitality surges.",
    (
        "Mars",
        "Moon",
    ): "Final phase of Mars Mahadasha. Moving into 18-year Rahu Mahadasha. Volatile energy, sudden travel, and career disruption. Extreme care advised.",
    (
        "Rahu",
        "Mars",
    ): "Final phase of Rahu Mahadasha. Moving into 16-year Jupiter Mahadasha. Major relief from Rahu turmoil, sudden settlement, and spiritual alignment.",
    (
        "Jupiter",
        "Rahu",
    ): "Final phase of Jupiter Mahadasha. Moving into 19-year Saturn Mahadasha. Shifting from expansion to disciplined responsibility. Financial caution required.",
    (
        "Saturn",
        "Jupiter",
    ): "Final phase of Saturn Mahadasha. Moving into 17-year Mercury Mahadasha. Resolution of long karma, relief from heavy burdens, and business opportunities.",
    (
        "Mercury",
        "Saturn",
    ): "Final phase of Mercury Mahadasha. Moving into Ketu Mahadasha. Career fatigue, nervous strain, and deep desire for solitude and higher knowledge.",
}

CHIDRA_DASHA_ALERTS_LOCALIZED = {
    "en": CHIDRA_DASHA_ALERTS,
    "bn": {
        (
            "Ketu",
            "Mercury",
        ): "কেতু মহাদশার সমাপনী পর্যায়। ২০ বছরের শুক্র মহাদশার প্রস্তুতি শুরু হচ্ছে। মানসিক অস্থিরতা, ত্বক ও স্নায়ুর সংবেদনশীলতা এবং আত্মিক রূপান্তরের সময়।",
        (
            "Venus",
            "Ketu",
        ): "শুক্র মহাদশার সমাপনী পর্ব। এরপরে সূর্য মহাদশার সূচনা। বিলাসবহুল আসক্তি হ্রাস, সম্পর্কের পুনর্বিবেচনা ও আকস্মিক কর্মক্ষেত্রে পরিবর্তন।",
        (
            "Sun",
            "Venus",
        ): "সূর্য মহাদশার চূড়ান্ত পর্যায়। ১০ বছরের চন্দ্র মহাদশার প্রস্তুতি। অহংকার ত্যাগ, পারিবারিক জীবনের দিকে মনোযোগ ও স্বাস্থ্যের উন্নতি।",
        (
            "Moon",
            "Sun",
        ): "চন্দ্র মহাদশার শেষ অন্তর্দশা। এরপরে মঙ্গল মহাদশা শুরু হবে। মানসিক সিদ্ধান্ত গ্রহণে দৃঢ়তা, ভূমি-সম্পত্তি সংক্রান্ত বিষয় ও শারীরিক তেজ বৃদ্ধি।",
        (
            "Mars",
            "Moon",
        ): "মঙ্গল মহাদশার সমাপনী ছিদ্র দশা। সামনে ১৮ বছরের রাহু মহাদশা। অস্থির মানসিক শক্তি, আকস্মিক স্থানান্তর ও সতর্কতার সাথে সিদ্ধান্ত নেওয়া প্রয়োজন।",
        (
            "Rahu",
            "Mars",
        ): "রাহু মহাদশার চরম সমাপনী মুহূর্ত। ১৬ বছরের শুভ বৃহস্পতি মহাদশার দ্বারপ্রান্তে। মানসিক বিভ্রান্তির অবসান, দীর্ঘদিনের ঝামেলার নিষ্পত্তি ও আত্মিক শান্তি লাভ।",
        (
            "Jupiter",
            "Rahu",
        ): "বৃহস্পতি মহাদশার অন্তিম পর্যায়। এরপর ১৯ বছরের শনি মহাদশার শুরু। আত্মতুষ্টি পরিহার করে শৃঙ্খলাপরায়ণ কর্ম ও সতর্ক অর্থ ব্যয়ের সময়।",
        (
            "Saturn",
            "Jupiter",
        ): "শনি মহাদশার চূড়ান্ত সমাপ্তি। ১৭ বছরের বুধ মহাদশার আগমন। দীর্ঘ কর্মফল পরিশোধের স্বস্তি, ভারমুক্ত মন ও নতুন ব্যবসার শুভ সুযোগ।",
        (
            "Mercury",
            "Saturn",
        ): "বুধ মহাদশার সমাপনী ছিদ্র দশা। ৭ বছরের কেতু মহাদশার প্রাক্কালে কর্মক্ষেত্রে মানসিক ক্লান্তি ও গভীর আধ্যাত্মিক অনুসন্ধানের তাগিদ।",
    },
    "hi": {
        (
            "Ketu",
            "Mercury",
        ): "केतु महादशा का अंतिम चरण। 20 वर्षीय शुक्र महादशा की तैयारी। मानसिक चंचलता, त्वचा संवेदनशीलता और आध्यात्मिक परिवर्तन का समय।",
        (
            "Venus",
            "Ketu",
        ): "शुक्र महादशा का समापन। इसके बाद सूर्य महादशा प्रारंभ होगी। विलासिता से वैराग्य, संबंधों का पुनर्मूल्यांकन एवं करियर में अप्रत्याशित बदलाव।",
        (
            "Sun",
            "Venus",
        ): "सूर्य महादशा का अंतिम चरण। 10 वर्षीय चंद्र महादशा की ओर प्रस्थान। अहंकार का शमन, पारिवारिक संतुलन एवं स्वास्थ्य सुधार।",
        (
            "Moon",
            "Sun",
        ): "चंद्र महादशा की अंतिम अंतर्दशा। मंगल महादशा की तैयारी। मानसिक दृढ़ता, संपत्ति से जुड़े कार्य एवं ऊर्जा में वृद्धि।",
        (
            "Mars",
            "Moon",
        ): "मंगल महादशा का समापन छिद्र दशा। आगामी 18 वर्षीय राहु महादशा। अस्थिर ऊर्जा एवं यात्राएं; अत्यंत सावधानी बरतने की सलाह।",
        (
            "Rahu",
            "Mars",
        ): "राहु महादशा का अंतिम समय। 16 वर्षीय देवगुरु बृहस्पति महादशा का आगमन। मानसिक भटकाव से मुक्ति एवं आध्यात्मिक शांति।",
        (
            "Jupiter",
            "Rahu",
        ): "बृहस्पति महादशा का समापन। इसके बाद 19 वर्षीय शनि महादशा की शुरुआत। अनुशासन, कर्तव्यनिष्ठा एवं वित्तीय सतर्कता आवश्यक।",
        (
            "Saturn",
            "Jupiter",
        ): "शनि महादशा का अंतिम चरण। 17 वर्षीय बुध महादशा का प्रारंभ। पुराने भार से मुक्ति, बौद्धिक प्रगति एवं व्यापारिक अवसर।",
        (
            "Mercury",
            "Saturn",
        ): "बुध महादशा का अंतिम दौर। आगामी केतु महादशा। कार्यक्षेत्र में थकान एवं गहन आध्यात्मिक ज्ञान की ओर आकर्षण।",
    },
}


def _format_datetime(dt: datetime) -> str:
    return dt.strftime("%d-%m-%Y %H:%M")


def _format_date(dt: datetime) -> str:
    return dt.strftime("%d-%m-%Y")


def _format_ymd(years_float: float) -> tuple[int, int, int, str]:
    """Converts fractional years into normalized (Y, M, D, label) with day/month carry."""
    # Counted in days of a 365.25-day year, so that 20 years is "20 Y 0 M 0 D" and not 5 days more.
    total_days = max(0, int(round(years_float * 365.25)))
    years = int((total_days + 0.5) // 365.25)
    rem_days = max(0.0, total_days - years * 365.25)
    months = int((rem_days + 0.5) // 30.4375)
    days = max(0, int(round(rem_days - months * 30.4375)))
    if days >= 30:
        days -= 30
        months += 1
    if months >= 12:
        months -= 12
        years += 1
    return years, months, days, f"{years} Y {months} M {days} D"


def _loc_yogini_nature(nature: str, language: str) -> str:
    if language == "bn":
        return {"Benefic": "শুভ", "Challenging": "প্রতিকূল / সংগ্রামমূলক", "Neutral": "মিশ্র / মধ্যম"}.get(nature, nature)
    if language == "hi":
        return {"Benefic": "शुभ", "Challenging": "चुनौतीपूर्ण", "Neutral": "सामान्य / मिश्रित"}.get(nature, nature)
    return nature


def _loc_transit_nature(nature: str, language: str) -> str:
    if language == "bn":
        return {
            "Favorable Upachaya House": "শুভ উপচয় ভাব",
            "Challenging Dusthana": "সতর্কতামূলক দুস্থান",
            "Neutral Transit": "স্বাভাবিক গোচর",
        }.get(nature, nature)
    if language == "hi":
        return {
            "Favorable Upachaya House": "शुभ उपचय भाव",
            "Challenging Dusthana": "सावधानीपूर्ण दुस्थान",
            "Neutral Transit": "सामान्य गोचर",
        }.get(nature, nature)
    return nature


def _loc_func_nature(func_nature: str, language: str) -> str:
    if language == "en":
        return func_nature
    head = func_nature.split(" (", 1)[0].strip()
    if language == "bn":
        bn_map = {
            "Yogakaraka": "যোগকারক (সর্বোচ্চ শুভফলদায়ী)",
            "Functional Benefic": "কার্যকরী শুভ গ্রহ",
            "Maraka & Malefic": "মারক ও অশুভ কারক",
            "Maraka & Kendradhipati Dosha": "মারক ও কেন্দ্রাধিপতি দোষযুক্ত",
            "Maraka & Dusthana": "মারক ও দুস্থান অধিপতি",
            "Maraka": "মারক কারক",
            "Badhaka & Upachaya": "বাধক ও উপচয় কারক",
            "Badhaka & Malefic": "বাধক ও অশুভ কারক",
            "Badhaka": "বাধক কারক",
            "Functional Malefic": "কার্যকরী অশুভ গ্রহ",
            "Exalted Friend": "তুঙ্গী মিত্র",
            "Neutral Benefic": "নিরপেক্ষ শুভ",
            "Neutral Malefic": "নিরপেক্ষ, কিছুটা অশুভ",
            "Neutral / Malefic": "নিরপেক্ষ, কিছুটা অশুভ",
            "Neutral / Mokshakaraka": "নিরপেক্ষ ও মোক্ষকারক",
            "Maraka & Kendradhipati": "মারক ও কেন্দ্রাধিপতি",
            "Neutral": "নিরপেক্ষ",
        }
        return bn_map.get(head, head)
    if language == "hi":
        hi_map = {
            "Yogakaraka": "योगकारक (अत्यंत शुभ)",
            "Functional Benefic": "कारक शुभ ग्रह",
            "Maraka & Malefic": "मारक एवं अशुभ कारक",
            "Maraka & Kendradhipati Dosha": "मारक एवं केंद्राधिपति दोष",
            "Maraka & Dusthana": "मारक एवं दुस्थान स्वामी",
            "Maraka": "मारक कारक",
            "Badhaka & Upachaya": "बाधक एवं उपचय कारक",
            "Badhaka & Malefic": "बाधक एवं अशुभ कारक",
            "Badhaka": "बाधक कारक",
            "Functional Malefic": "कारक अशुभ ग्रह",
            "Exalted Friend": "उच्च मित्र",
            "Neutral Benefic": "तटस्थ शुभ",
            "Neutral Malefic": "तटस्थ, कुछ अशुभ",
            "Neutral / Malefic": "तटस्थ, कुछ अशुभ",
            "Neutral / Mokshakaraka": "तटस्थ एवं मोक्षकारक",
            "Maraka & Kendradhipati": "मारक एवं केंद्राधिपति",
            "Neutral": "तटस्थ",
        }
        return hi_map.get(head, head)
    return func_nature


def _loc_dignity(dignity: str, language: str) -> str:
    if language == "bn":
        return {
            "Exalted": "তুঙ্গস্থ (উচ্চ)",
            "Debilitated": "নীচস্থ",
            "Own Sign": "স্বক্ষেত্রী",
            "Kendra Strong": "কেন্দ্র বলবান",
            "Trikona Auspicious": "ত্রিকোণ শুভ",
            "Neutral": "নিরপেক্ষ",
        }.get(dignity, dignity)
    if language == "hi":
        return {
            "Exalted": "उच्च",
            "Debilitated": "नीच",
            "Own Sign": "स्वराशि",
            "Kendra Strong": "केंद्र बलवान",
            "Trikona Auspicious": "त्रिकोण शुभ",
            "Neutral": "सामान्य",
        }.get(dignity, dignity)
    return dignity


def _loc_planet(lord: str, language: str) -> str:
    if language == "bn":
        return {
            "Sun": "সূর্য", "Moon": "চন্দ্র", "Mars": "মঙ্গল", "Mercury": "বুধ",
            "Jupiter": "বৃহস্পতি", "Venus": "শুক্র", "Saturn": "শনি", "Rahu": "রাহু", "Ketu": "কেতু",
        }.get(lord, lord)
    if language == "hi":
        return {
            "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
            "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु",
        }.get(lord, lord)
    return lord


_YOGINI_LOCAL = {
    "Mangala": ("মঙ্গলা", "मंगला"),
    "Pingala": ("পিঙ্গলা", "पिंगला"),
    "Dhanya": ("ধান্যা", "धान्या"),
    "Bhramari": ("ভ্রামরী", "भ्रामरी"),
    "Bhadrika": ("ভদ্রিকা", "भद्रिका"),
    "Ulka": ("উল্কা", "उल्का"),
    "Siddha": ("সিদ্ধা", "सिद्धा"),
    "Sankata": ("সঙ্কটা", "संकटा"),
}
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _loc_yogini(name: str, language: str) -> str:
    row = _YOGINI_LOCAL.get(name)
    return row[0 if language == "bn" else 1] if row and language in ("bn", "hi") else name


def _num(value: int, language: str) -> str:
    return str(value).translate(_BN_DIGITS) if language == "bn" else str(value)


def _of(lord: str, language: str) -> str:
    """A planet's possessive: "শনির", "শুক্রের", "शनि के", "Saturn's"."""
    name = _loc_planet(lord, language)
    if language == "bn":
        return name + ("র" if name[-1] in "ািীুূেৈোৌ" else "ের")
    return f"{name} के" if language == "hi" else f"{name}'s"


def _loc_sade_sati(phase: str, language: str) -> str:
    """The Sade Sati phase in the reader's words; the stored code itself stays English."""
    words = {
        "None": ("not running", "চলছে না", "नहीं चल रही"),
        "Rising Phase (12th House)": ("rising phase", "আরোহণ পর্যায়", "आरंभिक चरण"),
        "Peak Phase (1st House - Janma Shani)": ("peak phase", "চূড়া পর্যায়", "शिखर चरण"),
        "Setting Phase (2nd House)": ("setting phase", "অবতরণ পর্যায়", "अंतिम चरण"),
        "Kantaka Shani (4th House)": ("Kantaka Shani", "কণ্টক শনি", "कंटक शनि"),
        "Ashtama Shani (8th House)": ("Ashtama Shani", "অষ্টম শনি", "अष्टम शनि"),
    }.get(phase)
    return words[{"bn": 1, "hi": 2}.get(language, 0)] if words else phase


def _calculate_uncompressed_vimshottari(
    birth_dt: datetime,
    moon_lon: float,
    current_dt: datetime,
    local_tz: tzinfo = UTC,
) -> tuple[str, list[KPDashaPeriod], CurrentRunningDashaInfo]:
    """Calculates authentic, uncompressed Vimshottari Dasha with theoretical pre-natal inception.

    The periods are worked out in UTC; `local_tz` is the clock their dates and
    times are written on, which for a reader is that of the birth place.
    """

    def _day(moment: datetime) -> str:
        return _format_date(moment.astimezone(local_tz))

    def _clock(moment: datetime) -> str:
        return moment.astimezone(local_tz).strftime("%H:%M")

    nak_span = 360.0 / 27.0
    nak_idx = int(moon_lon / nak_span) % 27
    offset_in_nak = moon_lon % nak_span

    nak_lord = NAKSHATRAS_DATA[nak_idx]["lord"]
    elapsed_fraction = offset_in_nak / nak_span
    rem_fraction = 1.0 - elapsed_fraction
    nak_lord_total_years = DASHA_YEARS[nak_lord]

    # Normalized balance string at birth
    _, _, _, balance_str = _format_ymd(rem_fraction * nak_lord_total_years)

    # Theoretical start of birth Mahadasha before birth moment
    elapsed_days = (elapsed_fraction * nak_lord_total_years) * 365.25
    theoretical_first_md_start = birth_dt - timedelta(days=elapsed_days)

    start_idx = DASHA_LORDS_ORDER.index(nak_lord)
    dashas_result: list[KPDashaPeriod] = []

    # Running tracking + exact float timestamps (prevents midnight-UTC rounding drift)
    active_md_period: KPDashaPeriod | None = None
    active_ad_period: KPDashaPeriod | None = None
    active_pd_period: KPDashaPeriod | None = None
    active_sd_period: KPDashaPeriod | None = None
    active_pran_period: KPDashaPeriod | None = None

    active_md_span: tuple[datetime, datetime] | None = None
    active_ad_span: tuple[datetime, datetime] | None = None
    # Exact start and end of every running level, for a countdown to the second.
    exact: dict[str, tuple[datetime, datetime]] = {}

    running_sookshma_list: list[KPDashaPeriod] = []
    running_pran_list: list[KPDashaPeriod] = []

    md_start = theoretical_first_md_start

    # Nine Mahadashas are at most 120 years; a longer life goes on into the next cycle.
    for i in range(18):
        if i >= 9 and md_start > current_dt:
            break
        current_md_lord = DASHA_LORDS_ORDER[(start_idx + i) % 9]
        md_years = DASHA_YEARS[current_md_lord]
        md_full_days = md_years * 365.25
        md_end = md_start + timedelta(days=md_full_days)

        is_first_md = i == 0
        display_md_start = birth_dt if is_first_md else md_start
        is_md_current = display_md_start <= current_dt < md_end

        md_duration_str = balance_str if is_first_md else f"{md_years} Years"

        antardashas: list[KPDashaPeriod] = []
        ad_start_idx = DASHA_LORDS_ORDER.index(current_md_lord)
        ad_start = md_start

        for j in range(9):
            ad_lord = DASHA_LORDS_ORDER[(ad_start_idx + j) % 9]
            ad_years = DASHA_YEARS[ad_lord]
            ad_days = (md_years * ad_years * 365.25) / TOTAL_DASHA_YEARS
            ad_end = ad_start + timedelta(days=ad_days)

            if is_first_md and ad_end <= birth_dt:
                ad_start = ad_end
                continue

            display_ad_start = birth_dt if (is_first_md and ad_start < birth_dt) else ad_start
            is_ad_current = display_ad_start <= current_dt < ad_end

            ad_eff_years = ((ad_end - display_ad_start).total_seconds() / 86400.0) / 365.25
            ad_y, ad_m, ad_d, _ = _format_ymd(ad_eff_years)
            ad_duration_str = f"{ad_y} Y {ad_m} M {ad_d} D" if ad_y > 0 else f"{ad_m} M {ad_d} D"

            pratyantardashas: list[KPDashaPeriod] = []
            pad_start_idx = DASHA_LORDS_ORDER.index(ad_lord)
            pad_start = ad_start

            for k in range(9):
                pad_lord = DASHA_LORDS_ORDER[(pad_start_idx + k) % 9]
                pad_years = DASHA_YEARS[pad_lord]
                pad_days = (ad_days * pad_years) / TOTAL_DASHA_YEARS
                pad_end = pad_start + timedelta(days=pad_days)

                if is_first_md and pad_end <= birth_dt:
                    pad_start = pad_end
                    continue

                display_pad_start = (
                    birth_dt if (is_first_md and pad_start < birth_dt) else pad_start
                )
                is_pad_current = display_pad_start <= current_dt < pad_end

                pad_eff_days = (pad_end - display_pad_start).total_seconds() / 86400.0
                pad_m = int(pad_eff_days // 30.4375)
                pad_d = int(round(pad_eff_days % 30.4375))
                if pad_d >= 30:
                    pad_d -= 30
                    pad_m += 1
                pad_duration_str = f"{pad_m} M {pad_d} D" if pad_m > 0 else f"{int(round(pad_eff_days))} D"

                pad_period = KPDashaPeriod(
                    lord=pad_lord,
                    level=3,
                    start_date=_day(display_pad_start),
                    end_date=_day(pad_end),
                    duration=pad_duration_str,
                    is_current=is_pad_current,
                    start_time=_clock(display_pad_start),
                    end_time=_clock(pad_end),
                    sub_periods=[],
                )
                pratyantardashas.append(pad_period)

                if is_pad_current:
                    active_pd_period = pad_period
                    exact["pd"] = (display_pad_start, pad_end)

                    # Generate Sookshma Dashas (Level 4) starting from theoretical pad_start
                    sookshma_start_idx = DASHA_LORDS_ORDER.index(pad_lord)
                    sookshma_start = pad_start
                    for s in range(9):
                        sd_lord = DASHA_LORDS_ORDER[(sookshma_start_idx + s) % 9]
                        sd_years = DASHA_YEARS[sd_lord]
                        sd_days = (pad_days * sd_years) / TOTAL_DASHA_YEARS
                        sd_end = sookshma_start + timedelta(days=sd_days)

                        if is_first_md and sd_end <= birth_dt:
                            sookshma_start = sd_end
                            continue

                        display_sd_start = birth_dt if (is_first_md and sookshma_start < birth_dt) else sookshma_start
                        is_sd_current = display_sd_start <= current_dt < sd_end

                        sd_eff_days = (sd_end - display_sd_start).total_seconds() / 86400.0
                        sd_hours = int(round(sd_eff_days * 24.0))

                        # Generate all 9 Pran Dashas (Level 5) nested under each Sookshma for interactive click drilldown
                        sd_prans: list[KPDashaPeriod] = []
                        pran_start_idx = DASHA_LORDS_ORDER.index(sd_lord)
                        pran_start = sookshma_start
                        for p in range(9):
                            pr_lord = DASHA_LORDS_ORDER[(pran_start_idx + p) % 9]
                            pr_years = DASHA_YEARS[pr_lord]
                            pr_days = (sd_days * pr_years) / TOTAL_DASHA_YEARS
                            pr_end = pran_start + timedelta(days=pr_days)

                            if is_first_md and pr_end <= birth_dt:
                                pran_start = pr_end
                                continue

                            display_pr_start = birth_dt if (is_first_md and pran_start < birth_dt) else pran_start
                            is_pr_current = display_pr_start <= current_dt < pr_end

                            pr_eff_mins = int(round(((pr_end - display_pr_start).total_seconds()) / 60.0))
                            pr_period = KPDashaPeriod(
                                lord=pr_lord,
                                level=5,
                                start_date=_day(display_pr_start),
                                end_date=_day(pr_end),
                                duration=f"{pr_eff_mins // 60} H {pr_eff_mins % 60} M",
                                is_current=is_pr_current,
                                start_time=_clock(display_pr_start),
                                end_time=_clock(pr_end),
                                sub_periods=[],
                            )
                            sd_prans.append(pr_period)
                            if is_sd_current:
                                running_pran_list.append(pr_period)
                                if is_pr_current:
                                    active_pran_period = pr_period
                                    exact["pran"] = (display_pr_start, pr_end)

                            pran_start = pr_end

                        sd_period = KPDashaPeriod(
                            lord=sd_lord,
                            level=4,
                            start_date=_day(display_sd_start),
                            end_date=_day(sd_end),
                            duration=f"{sd_hours // 24} D {sd_hours % 24} H"
                            if sd_hours >= 24
                            else f"{sd_hours} Hours",
                            is_current=is_sd_current,
                            start_time=_clock(display_sd_start),
                            end_time=_clock(sd_end),
                            sub_periods=sd_prans,
                        )
                        running_sookshma_list.append(sd_period)

                        if is_sd_current:
                            active_sd_period = sd_period
                            exact["sd"] = (display_sd_start, sd_end)

                        sookshma_start = sd_end

                pad_start = pad_end

            ad_period = KPDashaPeriod(
                lord=ad_lord,
                level=2,
                start_date=_day(display_ad_start),
                end_date=_day(ad_end),
                duration=ad_duration_str,
                is_current=is_ad_current,
                start_time=_clock(display_ad_start),
                end_time=_clock(ad_end),
                insight=DASHA_INSIGHTS.get(ad_lord),
                sub_periods=pratyantardashas,
            )
            antardashas.append(ad_period)

            if is_ad_current:
                active_ad_period = ad_period
                active_ad_span = (display_ad_start, ad_end)
                exact["ad"] = active_ad_span

            ad_start = ad_end

        md_period = KPDashaPeriod(
            lord=current_md_lord,
            level=1,
            start_date=_day(display_md_start),
            end_date=_day(md_end),
            duration=md_duration_str,
            is_current=is_md_current,
            start_time=_clock(display_md_start),
            end_time=_clock(md_end),
            insight=DASHA_INSIGHTS.get(current_md_lord),
            sub_periods=antardashas,
        )
        dashas_result.append(md_period)

        if is_md_current:
            active_md_period = md_period
            active_md_span = (display_md_start, md_end)
            exact["md"] = active_md_span

        md_start = md_end

    # Fallbacks if current date is outside or on edge
    if not active_md_period and dashas_result:
        active_md_period = dashas_result[0]
    if not active_ad_period and active_md_period and active_md_period.sub_periods:
        active_ad_period = active_md_period.sub_periods[0]
    if not active_pd_period and active_ad_period and active_ad_period.sub_periods:
        active_pd_period = active_ad_period.sub_periods[0]
    if not active_sd_period and running_sookshma_list:
        active_sd_period = running_sookshma_list[0]
    if not active_pran_period and running_pran_list:
        active_pran_period = running_pran_list[0]

    # Exact timestamp remaining days and percentages
    rem_days_ad = 0
    rem_days_md = 0
    pct_ad = 50.0
    pct_md = 50.0

    if active_ad_span is not None:
        ad_s_dt, ad_e_dt = active_ad_span
        tot_ad_span = max((ad_e_dt - ad_s_dt).total_seconds(), 1.0)
        elapsed_ad = max((current_dt - ad_s_dt).total_seconds(), 0.0)
        rem_days_ad = max(int((ad_e_dt - current_dt).total_seconds() // 86400), 0)
        pct_ad = min(max(round((elapsed_ad / tot_ad_span) * 100.0, 1), 0.0), 100.0)

    if active_md_span is not None:
        md_s_dt, md_e_dt = active_md_span
        tot_md_span = max((md_e_dt - md_s_dt).total_seconds(), 1.0)
        elapsed_md = max((current_dt - md_s_dt).total_seconds(), 0.0)
        rem_days_md = max(int((md_e_dt - current_dt).total_seconds() // 86400), 0)
        pct_md = min(max(round((elapsed_md / tot_md_span) * 100.0, 1), 0.0), 100.0)

    active_path = (
        f"{active_md_period.lord if active_md_period else ''} > "
        f"{active_ad_period.lord if active_ad_period else ''} > "
        f"{active_pd_period.lord if active_pd_period else ''} > "
        f"{active_sd_period.lord if active_sd_period else ''} > "
        f"{active_pran_period.lord if active_pran_period else ''}"
    )

    running_info = CurrentRunningDashaInfo(
        mahadasha=active_md_period.lord if active_md_period else "Sun",
        antardasha=active_ad_period.lord if active_ad_period else "Sun",
        pratyantardasha=active_pd_period.lord if active_pd_period else "Sun",
        sookshma_dasha=active_sd_period.lord if active_sd_period else "Sun",
        pran_dasha=active_pran_period.lord if active_pran_period else "Sun",
        active_path=active_path,
        md_start=active_md_period.start_date if active_md_period else "",
        md_end=active_md_period.end_date if active_md_period else "",
        ad_start=active_ad_period.start_date if active_ad_period else "",
        ad_end=active_ad_period.end_date if active_ad_period else "",
        pd_start=active_pd_period.start_date if active_pd_period else "",
        pd_end=active_pd_period.end_date if active_pd_period else "",
        sd_start=active_sd_period.start_date if active_sd_period else "",
        sd_end=active_sd_period.end_date if active_sd_period else "",
        pran_start=active_pran_period.start_date if active_pran_period else "",
        pran_end=active_pran_period.end_date if active_pran_period else "",
        remaining_days_ad=rem_days_ad,
        remaining_days_md=rem_days_md,
        percentage_completed_ad=pct_ad,
        percentage_completed_md=pct_md,
        sookshma_periods=running_sookshma_list,
        pran_periods=running_pran_list,
        **{
            f"{level}_{edge}_at": moment.isoformat(timespec="seconds")
            for level, span in exact.items()
            for edge, moment in zip(("start", "end"), span, strict=True)
        },
    )

    return balance_str, dashas_result, running_info


def running_vimshottari(
    birth_dt: datetime,
    moon_longitude: float,
    current_dt: datetime | None = None,
) -> CurrentRunningDashaInfo:
    """The Vimshottari period running at `current_dt`, and nothing else.

    The full engine above returns the whole hierarchy, which callers that only
    need "what is running now" would have to pick apart. `birth_dt` must be
    the birth instant in UTC and `moon_longitude` its sidereal Moon.
    """
    _, _, running = _calculate_uncompressed_vimshottari(
        birth_dt=birth_dt,
        moon_lon=moon_longitude,
        current_dt=current_dt or datetime.now(UTC),
    )
    return running


SANDHI_DAYS = 180


def _calculate_dasha_sandhi_and_chidra(
    running_info: CurrentRunningDashaInfo,
    dashas: list[KPDashaPeriod],
    current_dt: datetime,
    language: str = "en",
) -> DashaSandhiChidraInfo:
    """Detects Chidra Dasha (final Antardasha) and Dasha Sandhi transition boundaries."""
    md, ad = running_info.mahadasha, running_info.antardasha
    md_idx = next((i for i, row in enumerate(dashas) if row.is_current), None)
    if md_idx is None:
        return DashaSandhiChidraInfo(current_md_lord=md)
    curr_md = dashas[md_idx]
    next_md = DASHA_LORDS_ORDER[(DASHA_LORDS_ORDER.index(md) + 1) % 9]
    prev_md = DASHA_LORDS_ORDER[(DASHA_LORDS_ORDER.index(md) - 1) % 9]

    def say(en: str, bn: str, hi: str) -> str:
        return {"bn": bn, "hi": hi}.get(language, en)

    now_l, next_l, prev_l = (_loc_planet(p, language) for p in (md, next_md, prev_md))
    ad_l = _loc_planet(ad, language)
    severity = "none"
    chidra_msg = sandhi_msg = sandhi_phase = ""
    precautions: list[str] = []
    remedies: list[str] = []

    # The last Antardasha of the Mahadasha
    is_chidra = bool(curr_md.sub_periods) and curr_md.sub_periods[-1].lord == ad
    if is_chidra:
        severity = "warning"
        alerts = CHIDRA_DASHA_ALERTS_LOCALIZED.get(language, CHIDRA_DASHA_ALERTS)
        chidra_msg = alerts.get((md, ad)) or say(
            f"This is the Chidra Dasha ({md}-{ad}), the closing chapter of the {md} Mahadasha. Prepare for {next_md}.",
            f"এখন ছিদ্র দশা ({now_l}-{ad_l}) চলছে, {now_l} মহাদশার শেষ অধ্যায়। {next_l} মহাদশার প্রস্তুতি নিন।",
            f"अभी छिद्र दशा ({now_l}-{ad_l}) चल रही है, {now_l} महादशा का अंतिम चरण। {next_l} महादशा की तैयारी करें।",
        )
        precautions += [
            say(
                "Avoid signing major irrevocable contracts without double-checking.",
                "অভিজ্ঞদের পরামর্শ ব্যতীত কোনো বড় ও স্থায়ী চুক্তিতে স্বাক্ষর করা পরিহার করুন।",
                "उचित परामर्श के बिना किसी बड़े एवं स्थायी अनुबंध पर हस्ताक्षर करने से बचें।",
            ),
            say(
                "Postpone high-risk speculations or emotional real estate transactions.",
                "উচ্চ ঝুঁকিপূর্ণ ফটকা কারবার বা আবেগতাড়িত আর্থিক লেনদেন পিছিয়ে দিন।",
                "जोखिम भरे सट्टा निवेश अथवा जल्दबाजी में वित्तीय निर्णयों को टालें।",
            ),
            say(
                "Take care of your health and peace of mind while the ruling planet changes.",
                "গ্রহ-শাসক বদলের এই সময়ে স্বাস্থ্য ও মানসিক শান্তির বিশেষ যত্ন নিন।",
                "ग्रह-स्वामी के परिवर्तन के इस समय स्वास्थ्य एवं मानसिक शांति का ध्यान रखें।",
            ),
        ]
        remedies.append(
            say(
                f"Chant the Gayatri Mantra daily to ease the passage from {md} to {next_md}.",
                f"{now_l} থেকে {next_l} মহাদশায় যাওয়ার সময়টি সহজ করতে প্রতিদিন গায়ত্রী মন্ত্র জপ করুন।",
                f"{now_l} से {next_l} महादशा में प्रवेश को सहज बनाने हेतु प्रतिदिन गायत्री मंत्र का जप करें।",
            )
        )

    # Within 180 days before the change to come, or after the one that was
    starts, ends = datetime.fromisoformat(running_info.md_start_at), datetime.fromisoformat(running_info.md_end_at)
    days_left = max(0, int(round((ends - current_dt).total_seconds() / 86400.0)))
    days_since = max(0, int(round((current_dt - starts).total_seconds() / 86400.0)))
    if days_left <= SANDHI_DAYS:
        sandhi_phase = "approaching"
        severity = "critical" if days_left <= 60 else "warning"
        d = _num(days_left, language)
        sandhi_msg = say(
            f"Active Dasha Sandhi: {d} days remain until the {next_md} Mahadasha begins. The influence of both planets is felt together.",
            f"সক্রিয় দশা সন্ধি: {next_l} মহাদশা শুরু হতে আর {d} দিন বাকি। এখন দুই গ্রহের প্রভাব একসঙ্গে মিশে থাকে।",
            f"सक्रिय दशा संधि: {next_l} महादशा प्रारंभ होने में {d} दिन शेष हैं। अभी दोनों ग्रहों का प्रभाव एक साथ रहता है।",
        )
        precautions.append(
            say(
                f"A major change from {md} to {next_md} is near. Stay patient and composed.",
                f"{now_l} থেকে {next_l} মহাদশায় বড় পরিবর্তন আসন্ন। মানসিক ধৈর্য বজায় রাখুন।",
                f"{now_l} से {next_l} महादशा में बड़ा परिवर्तन निकट है। मानसिक संतुलन बनाए रखें।",
            )
        )
    elif md_idx > 0 and days_since <= SANDHI_DAYS:
        # The Mahadasha running at birth was not entered from another one.
        sandhi_phase = "fresh"
        severity = "warning"
        d = _num(days_since, language)
        sandhi_msg = say(
            f"Fresh Dasha Sandhi: the {md} Mahadasha began {d} days ago, after {prev_md}. The new ruling planet is still settling.",
            f"নবীন দশা সন্ধি: {prev_l} মহাদশার পর {d} দিন আগে {now_l} মহাদশা শুরু হয়েছে। নতুন শাসক গ্রহের প্রভাব এখনও স্থিতিশীল হচ্ছে।",
            f"नवीन दशा संधि: {prev_l} महादशा के बाद {d} दिन पहले {now_l} महादशा प्रारंभ हुई है। नए ग्रह का प्रभाव अभी स्थिर हो रहा है।",
        )
        precautions.append(
            say(
                f"The change from {prev_md} to {md} is recent. Give new decisions a little time.",
                f"{prev_l} থেকে {now_l} মহাদশায় পরিবর্তন সদ্য হয়েছে। নতুন সিদ্ধান্তে একটু সময় নিন।",
                f"{prev_l} से {now_l} महादशा में परिवर्तन अभी हुआ है। नए निर्णयों को थोड़ा समय दें।",
            )
        )

    return DashaSandhiChidraInfo(
        is_in_chidra_dasha=is_chidra,
        is_in_dasha_sandhi=bool(sandhi_phase),
        sandhi_phase=sandhi_phase,
        chidra_message=chidra_msg,
        sandhi_message=sandhi_msg,
        current_md_lord=md,
        next_md_lord=next_md,
        transition_date=curr_md.end_date,
        days_to_transition=days_left,
        days_since_transition=days_since if md_idx > 0 else None,
        alert_severity=severity,
        precautions=precautions,
        remedial_measures=remedies,
    )


def _get_rashi_name(idx: int, language: str = "en") -> str:
    r = RASHIS_DATA[idx % 12]
    if language == "bn":
        return r.get("name_bn") or r.get("name_en") or "মেষ"
    elif language == "hi":
        return r.get("name_hi") or r.get("name_en") or "मेष"
    return r.get("name_en") or r.get("name") or "Aries"


def _in_house_hi(house: int) -> str:
    """ "दूसरे भाव में": the ordinal bends before "में"."""
    words = ("", "पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे", "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें")
    return f"{words[house]} भाव में"


def _join_houses(houses: list[int], language: str) -> str:
    """ "4th and 11th house", "৪র্থ ও ১১শ ভাব" or "चौथे व ग्यारहवें भाव"."""
    if language == "hi":
        names = [_in_house_hi(h).split(" ", 1)[0] for h in houses]
        return " व ".join(names) + " भाव" if names else ""
    names = [house_name(h, language).rsplit(" ", 1)[0] for h in houses]
    if not names:
        return ""
    if language == "bn":
        return " ও ".join(names) + " ভাব"
    return " and ".join(names) + (" houses" if len(names) > 1 else " house")


def _gem_reasons(func_nature: str, owned: list[int], placed: int, dignity: str, language: str) -> str:
    """Why this planet's gemstone needs advice first, or "" when it is a clear friend of the Lagna.

    A gemstone strengthens whatever its planet does, so it suits only a functional
    benefic that is neither fallen nor in a difficult house.
    """
    at = {"bn": 1, "hi": 2}.get(language, 0)
    rules = _join_houses(owned, language)
    found: list[tuple[str, str, str]] = []
    if "Maraka" in func_nature:
        found.append((f"it is a maraka, ruling the {rules}", f"এটি {rules}ের অধিপতি হিসেবে মারক", f"यह {rules} का स्वामी होकर मारक है"))
    elif "Badhaka" in func_nature:
        found.append((f"it is a badhaka, ruling the {rules}", f"এটি {rules}ের অধিপতি হিসেবে বাধক", f"यह {rules} का स्वामी होकर बाधक है"))
    elif "Malefic" in func_nature:
        found.append(("it is a functional malefic for your Lagna", "এটি আপনার লগ্নের জন্য কার্যকরী অশুভ গ্রহ", "यह आपके लग्न हेतु अशुभ ग्रह है"))
    elif "Benefic" not in func_nature and "Yogakaraka" not in func_nature:
        found.append(("it is neutral for your Lagna", "এটি আপনার লগ্নের জন্য নিরপেক্ষ", "यह आपके लग्न हेतु तटस्थ है"))
    if placed in (6, 8, 12):
        found.append((f"it sits in the {house_name(placed, 'en')}", f"এটি {house_name(placed, 'bn')}ে আছে", f"यह {_in_house_hi(placed)} है"))
    if dignity == "Debilitated":
        found.append(("it is debilitated", "এটি নীচস্থ", "यह नीच राशि में है"))
    return {"bn": " এবং ", "hi": " और "}.get(language, " and ").join(row[at] for row in found)


def _calculate_personalized_dasha_phala(
    asc_sign_index: int,
    planets: list[Any],
    language: str = "en",
) -> list[PersonalizedDashaPhalaItem]:
    """Generates personalized, Lagna-aware predictions for each planet."""
    asc_name = _get_rashi_name(asc_sign_index, language)
    functional_map = LAGNA_FUNCTIONAL_RULES.get(asc_sign_index, {})

    # Map planet locations
    planet_locs: dict[str, Any] = {}
    for p in planets:
        name = getattr(p, "name", "")
        if name:
            planet_locs[name] = p

    phala_list: list[PersonalizedDashaPhalaItem] = []

    for lord in DASHA_LORDS_ORDER:
        func_nature = functional_map.get(lord, "Neutral")
        p_obj = planet_locs.get(lord)

        sign_idx = getattr(p_obj, "sign_index", asc_sign_index) if p_obj else asc_sign_index
        # Counted sign by sign from the Lagna, as lordship is and as the chart is drawn.
        house_placed = ((sign_idx - asc_sign_index) % 12) + 1
        sign_name = _get_rashi_name(sign_idx, language)
        is_retro = getattr(p_obj, "is_retrograde", False) if p_obj else False

        # Determine Dignity
        dignity = "Neutral"
        if sign_idx == EXALTATION_SIGNS.get(lord):
            dignity = "Exalted"
        elif sign_idx == DEBILITATION_SIGNS.get(lord):
            dignity = "Debilitated"
        elif sign_idx in OWN_SIGNS.get(lord, []):
            dignity = "Own Sign"
        elif house_placed in [1, 4, 7, 10]:
            dignity = "Kendra Strong"
        elif house_placed in [5, 9]:
            dignity = "Trikona Auspicious"

        # Calculate Favorability Score
        score = 50
        if "Yogakaraka" in func_nature:
            score += 35
        elif "Benefic" in func_nature:
            score += 25
        elif "Maraka" in func_nature:
            score -= 20
        elif "Malefic" in func_nature:
            score -= 25

        if dignity == "Exalted":
            score += 20
        elif dignity == "Own Sign":
            score += 15
        elif dignity == "Debilitated":
            score -= 25
        elif dignity in ["Kendra Strong", "Trikona Auspicious"]:
            score += 10

        if house_placed in [6, 8, 12]:
            score -= 15

        score = min(max(score, 10), 98)

        # Dynamic Life Domain Impacts
        houses_owned = [
            h for h in range(1, 13) if RASHIS_DATA[(asc_sign_index + h - 1) % 12]["lord"] == lord
        ]

        place = house_name(house_placed, language)
        owned = _join_houses(houses_owned, language)
        nature_l = _loc_func_nature(func_nature, language)
        role = nature_l.split(" (", 1)[0] if language == "en" else nature_l
        gem_reasons = _gem_reasons(func_nature, houses_owned, house_placed, dignity, language)

        if language == "bn":
            career_text = (
                f"{place}ে ({sign_name}) থাকায় কর্মজীবনে উল্লেখযোগ্য প্রসার, পদমর্যাদা বৃদ্ধি ও স্বীকৃতি অর্জিত হবে।"
                if score >= 60
                else f"{place}ে অবস্থানের কারণে কর্মক্ষেত্রে শৃঙ্খলা ও ধৈর্য বজায় রাখা প্রয়োজন; বিরোধ এড়িয়ে চলুন।"
            )
            wealth_text = (
                "সুশৃঙ্খল উপার্জন, সম্পদ বৃদ্ধি ও সময়োপযোগী লাভজনক বিনিয়োগের মাধ্যমে আর্থিক স্থিতি দৃঢ় থাকবে।"
                if score >= 55
                else "অপ্রত্যাশিত খরচের চাপ থাকতে পারে; পর্যাপ্ত তরল তহবিল রাখুন এবং ঝুঁকিপূর্ণ ফটকা এড়িয়ে চলুন।"
            )
            relationship_text = (
                "পারিবারিক জীবনে সৌহার্দ্যপূর্ণ আনন্দ, অভিভাবকদের সমর্থন ও পারস্পরিক চমৎকার বোঝাপড়া বজায় থাকবে।"
                if score >= 50
                else "কথাবার্তায় সংবেদনশীলতা দেখা দিতে পারে; পারস্পরিক যোগাযোগে ধৈর্য ও সহনশীলতা অবলম্বন করুন।"
            )
            health_text = (
                "উত্তম জীবনীশক্তি, মজবুত রোগপ্রতিরোধ ক্ষমতা ও দৈনন্দিন কাজে ইতিবাচক উদ্যম বজায় থাকবে।"
                if score >= 55
                else "হজম বা স্নায়ুতন্ত্রের সংবেদনশীলতা দেখা দিতে পারে; পরিমিত আহার ও পর্যাপ্ত বিশ্রাম প্রয়োজন।"
            )
            gemstone_warn = (
                f"সতর্কতা: জ্যোতিষীর পরামর্শ ছাড়া {_of(lord, 'bn')} রত্ন ধারণ করবেন না, কারণ {gem_reasons}।"
                if gem_reasons
                else f"{_of(lord, 'bn')} দশা-অন্তর্দশায় এর রত্ন বা ধাতু ধারণ আপনার লগ্নের পক্ষে সহায়ক।"
            )
            remedy_text = f"নিয়মিত {_of(lord, 'bn')} বীজ মন্ত্র জপ করুন এবং এর নির্ধারিত দিনে দান-ধ্যান সম্পন্ন করুন।"
            overall_impact_text = (
                f"{_loc_planet(lord, 'bn')} {place}ে, {sign_name} রাশিতে আছে"
                + (f" এবং {owned}ের অধিপতি" if owned else "")
                + f"। আপনার লগ্নের জন্য ভূমিকা: {role}।"
            )
        elif language == "hi":
            career_text = (
                f"{_in_house_hi(house_placed)} ({sign_name}) अनुकूल स्थिति से कार्यक्षेत्र में प्रतिष्ठा, पदोन्नति एवं प्रयासों की मान्यता प्राप्त होगी।"
                if score >= 60
                else f"{_in_house_hi(house_placed)} स्थिति के कारण कार्यक्षेत्र में संयम बरतें; वरिष्ठों के साथ वाद-विवाद से बचें।"
            )
            wealth_text = (
                "संरचित आय, संपत्ति में वृद्धि एवं बुद्धिमत्तापूर्ण निवेश से वित्तीय स्थिति सुदृढ़ रहेगी।"
                if score >= 55
                else "अनावश्यक व्यय का दबाव हो सकता है; पर्याप्त नकदी संचित रखें और जोखिम भरे निवेश से बचें।"
            )
            relationship_text = (
                "पारिवारिक सौहार्द, बुजुर्गों का आशीर्वाद एवं मधुर संबंधों का लाभ मिलेगा।"
                if score >= 50
                else "संवाद में संवेदनशीलता रह सकती है; संयम एवं आपसी समझ बनाए रखें।"
            )
            health_text = (
                "उत्तम जीवन ऊर्जा, सुदृढ़ प्रतिरोधक क्षमता एवं दैनिक कार्यों में नई स्फूर्ति रहेगी।"
                if score >= 55
                else "पाचन तंत्र अथवा मौसमी संवेदनशीलता का ध्यान रखें; संतुलित आहार एवं नियमित दिनचर्या आवश्यक है।"
            )
            lord_local = _loc_planet(lord, "hi")
            gemstone_warn = (
                f"सावधानी: ज्योतिषी के परामर्श के बिना {lord_local} का रत्न धारण न करें, क्योंकि {gem_reasons}।"
                if gem_reasons
                else f"{lord_local} की दशा-अंतर्दशा में इसका रत्न धारण करना आपके लग्न हेतु सहायक है।"
            )
            remedy_text = f"प्रतिदिन {lord_local} के बीज मंत्र का जप करें एवं इसके संबंधित वार को दान करें।"
            overall_impact_text = (
                f"{lord_local} {_in_house_hi(house_placed)}, {sign_name} राशि में है"
                + (f" और {owned} का स्वामी है" if owned else "")
                + f"। आपके लग्न हेतु भूमिका: {role}।"
            )
        else:
            career_text = (
                f"Placed in the {place} ({sign_name}), career brings notable expansion, authority, and recognized efforts."
                if score >= 60
                else f"Placed in the {place}, career demands disciplined patience, avoiding sudden job leaps or conflicts with superiors."
            )
            wealth_text = (
                f"Financial stability is bolstered through structured earnings, assets, and timely investment growth."
                if score >= 55
                else f"Expenditure pressures may arise; maintain strict liquid cash reserves and avoid speculative investments."
            )
            relationship_text = (
                "Harmonious domestic bliss, support from mentors, and rewarding mutual understanding."
                if score >= 50
                else "Sensitivities in communication may emerge; cultivate patience and clear boundaries."
            )
            health_text = (
                "Robust vitality, strong immunity, and high energy for daily pursuits."
                if score >= 55
                else "Energy fluctuations or vulnerability in digestion/nervous system; maintain adequate sleep and balanced diet."
            )
            gemstone_warn = (
                f"Caution: do not wear the gemstone of {lord} without an astrologer's advice, because {gem_reasons}."
                if gem_reasons
                else f"The gemstone of {lord} is supportive for your Lagna during its periods."
            )
            remedy_text = f"Regular chanting of {lord}'s mantra and charitable donation on its designated weekday."
            overall_impact_text = (
                f"{lord} is in the {place}, in {sign_name}"
                + (f", and rules the {owned}" if owned else "")
                + f". Its role for your Lagna: {role}."
            )

        if lord == badhak_lord(asc_sign_index):
            gemstone_warn = never_wear(lord)[{"bn": 1, "hi": 2}.get(language, 0)]

        phala_list.append(
            PersonalizedDashaPhalaItem(
                planet=lord,
                lagna=asc_name,
                functional_nature=nature_l,
                houses_owned=houses_owned,
                house_placed=house_placed,
                sign_placed=sign_name,
                dignity=_loc_dignity(dignity, language),
                is_retrograde=is_retro,
                favorability_score=score,
                overall_impact=overall_impact_text,
                career_impact=career_text,
                wealth_impact=wealth_text,
                relationship_impact=relationship_text,
                health_impact=health_text,
                gemstone_warning=gemstone_warn,
                recommended_remedy=remedy_text,
            )
        )

    return phala_list


def _calculate_yogini_dasha(
    birth_dt: datetime,
    moon_lon: float,
    current_dt: datetime,
    language: str = "en",
    local_tz: tzinfo = UTC,
) -> YoginiDashaSystem:
    """Calculates the 36-year Yogini Dasha cycle with 8 Yoginis and Antar-Yoginis."""
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_lon / nak_span) % 27
    offset_in_nak = moon_lon % nak_span
    nak_name = NAKSHATRAS_DATA[nak_idx]["name"]

    elapsed_fraction = offset_in_nak / nak_span
    rem_fraction = 1.0 - elapsed_fraction

    # Parashara Yogini formula: (Nakshatra 1-based + 3) mod 8
    nak_number = nak_idx + 1
    yogini_idx_1based = (nak_number + 3) % 8
    if yogini_idx_1based == 0:
        yogini_idx_1based = 8
    start_yogini_idx = yogini_idx_1based - 1

    first_yogini_name = YOGINI_NAMES[start_yogini_idx]
    first_yogini_total_years = YOGINI_YEARS[first_yogini_name]

    balance_years_float = rem_fraction * first_yogini_total_years
    _, _, _, balance_str = _format_ymd(balance_years_float)

    # Pre-natal start of first Yogini
    elapsed_days = (elapsed_fraction * first_yogini_total_years) * 365.25
    theo_start = birth_dt - timedelta(days=elapsed_days)

    all_periods: list[YoginiPeriodItem] = []
    current_yogini = first_yogini_name
    current_sub_yogini = first_yogini_name
    current_cycle_num = 1

    y_start = theo_start

    # Generate 3 cycles of 36 years (108 years total)
    for cycle in range(3):
        for idx in range(8):
            y_idx = (start_yogini_idx + idx) % 8
            y_name = YOGINI_NAMES[y_idx]
            y_years = YOGINI_YEARS[y_name]
            y_days = y_years * 365.25
            y_end = y_start + timedelta(days=y_days)

            is_first_period = cycle == 0 and idx == 0
            display_start = birth_dt if is_first_period else y_start

            is_curr = display_start <= current_dt < y_end
            if is_curr:
                current_yogini = y_name
                current_cycle_num = cycle + 1

            # Generate 8 Antar-Yoginis
            sub_periods: list[YoginiPeriodItem] = []
            sub_start = y_start
            for s_idx in range(8):
                sub_y_idx = (y_idx + s_idx) % 8
                sub_name = YOGINI_NAMES[sub_y_idx]
                sub_years = YOGINI_YEARS[sub_name]
                sub_days = (y_years * sub_years * 365.25) / TOTAL_YOGINI_YEARS
                sub_end = sub_start + timedelta(days=sub_days)

                display_sub_start = (
                    birth_dt if (is_first_period and sub_start < birth_dt) else sub_start
                )
                if is_first_period and sub_end <= birth_dt:
                    sub_start = sub_end
                    continue

                is_sub_curr = display_sub_start <= current_dt < sub_end
                if is_sub_curr:
                    current_sub_yogini = sub_name

                if language == "bn":
                    sub_sig = f"{_loc_yogini(y_name, 'bn')} দশার অধীনে {_loc_yogini(sub_name, 'bn')} অন্তর্দশা।"
                elif language == "hi":
                    sub_sig = f"{_loc_yogini(y_name, 'hi')} दशा के अंतर्गत {_loc_yogini(sub_name, 'hi')} अंतर्दशा।"
                else:
                    sub_sig = f"Sub-period of {sub_name} under {y_name}."

                sub_periods.append(
                    YoginiPeriodItem(
                        name=sub_name,
                        ruler_planet=YOGINI_RULERS[sub_name],
                        duration_years=sub_years,
                        start_date=_format_date(display_sub_start.astimezone(local_tz)),
                        end_date=_format_date(sub_end.astimezone(local_tz)),
                        is_current=is_sub_curr,
                        nature=YOGINI_NATURES[sub_name],
                        significance=sub_sig,
                        sub_periods=[],
                    )
                )
                sub_start = sub_end

            if language == "bn":
                major_sig = f"{_loc_yogini(y_name, 'bn')} ({_loc_planet(YOGINI_RULERS[y_name], 'bn')}) - {_loc_yogini_nature(YOGINI_NATURES[y_name], 'bn')} প্রভাব।"
            elif language == "hi":
                major_sig = f"{_loc_yogini(y_name, 'hi')} ({_loc_planet(YOGINI_RULERS[y_name], 'hi')}) - {_loc_yogini_nature(YOGINI_NATURES[y_name], 'hi')} प्रभाव।"
            else:
                major_sig = (
                    f"{y_name} ({YOGINI_RULERS[y_name]}) - {YOGINI_NATURES[y_name]} vibration."
                )

            all_periods.append(
                YoginiPeriodItem(
                    name=y_name,
                    ruler_planet=YOGINI_RULERS[y_name],
                    duration_years=y_years,
                    start_date=_format_date(display_start.astimezone(local_tz)),
                    end_date=_format_date(y_end.astimezone(local_tz)),
                    is_current=is_curr,
                    nature=YOGINI_NATURES[y_name],
                    significance=major_sig,
                    sub_periods=sub_periods,
                )
            )
            y_start = y_end

    ruler = YOGINI_RULERS[current_yogini]
    nature = YOGINI_NATURES[current_yogini]
    if language == "bn":
        verdict = (
            f"এখন {_num(current_cycle_num, 'bn')} নম্বর চক্রে {_loc_yogini(current_yogini, 'bn')} যোগিনী দশা "
            f"(অধিপতি {_loc_planet(ruler, 'bn')}) এবং তার মধ্যে {_loc_yogini(current_sub_yogini, 'bn')} অন্তর্দশা চলছে। "
            f"সামগ্রিক প্রভাব: {_loc_yogini_nature(nature, 'bn')}।"
        )
    elif language == "hi":
        verdict = (
            f"अभी चक्र {current_cycle_num} में {_loc_yogini(current_yogini, 'hi')} योगिनी दशा "
            f"(स्वामी {_loc_planet(ruler, 'hi')}) और उसमें {_loc_yogini(current_sub_yogini, 'hi')} अंतर्दशा चल रही है। "
            f"समग्र प्रभाव: {_loc_yogini_nature(nature, 'hi')}।"
        )
    else:
        verdict = (
            f"Currently running {current_yogini} Yogini (ruled by {YOGINI_RULERS.get(current_yogini, '')}) "
            f"with {current_sub_yogini} sub-period in Cycle {current_cycle_num}. "
            f"Vibration is {YOGINI_NATURES.get(current_yogini, 'Neutral')}."
        )

    return YoginiDashaSystem(
        birth_nakshatra=nak_name,
        starting_yogini=first_yogini_name,
        balance_str=balance_str,
        current_yogini=current_yogini,
        current_sub_yogini=current_sub_yogini,
        current_cycle_number=current_cycle_num,
        periods=all_periods,
        verdict=verdict,
    )


def _calculate_dasha_transit_synergy(
    natal_moon_sign_idx: int,
    running_info: CurrentRunningDashaInfo,
    current_dt: datetime,
    language: str = "en",
    ayanamsa: str = "krishnamurti",
) -> DashaTransitSynergy:
    """Calculates live transit positions of MD/AD lords and detects Sade Sati status."""
    md_lord = running_info.mahadasha
    ad_lord = running_info.antardasha

    md_transit_sign_idx = 10
    ad_transit_sign_idx = 1
    saturn_transit_sign_idx = 10

    if HAS_SWISSEPH and swe is not None:
        try:
            ut_hour = current_dt.hour + current_dt.minute / 60.0 + current_dt.second / 3600.0
            jd = swe.julday(current_dt.year, current_dt.month, current_dt.day, ut_hour)
            ay_str = str(ayanamsa or "krishnamurti").lower()
            if ay_str == "lahiri":
                swe.set_sid_mode(swe.SIDM_LAHIRI)
            elif ay_str in ("bv_raman", "raman"):
                swe.set_sid_mode(swe.SIDM_RAMAN)
            elif ay_str == "yukteshwar":
                swe.set_sid_mode(getattr(swe, "SIDM_YUKTESHWAR", swe.SIDM_KRISHNAMURTI))
            elif ay_str == "suryasiddhanta":
                swe.set_sid_mode(getattr(swe, "SIDM_SURYASIDDHANTA", swe.SIDM_KRISHNAMURTI))
            elif ay_str == "true_pushya":
                swe.set_sid_mode(getattr(swe, "SIDM_TRUE_PUSHYA", swe.SIDM_KRISHNAMURTI))
            else:
                swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)

            code_map = {
                "Sun": swe.SUN,
                "Moon": swe.MOON,
                "Mars": swe.MARS,
                "Mercury": swe.MERCURY,
                "Jupiter": swe.JUPITER,
                "Venus": swe.VENUS,
                "Saturn": swe.SATURN,
                "Rahu": swe.MEAN_NODE,
                "Ketu": swe.MEAN_NODE,
            }

            if "Saturn" in code_map:
                res, _ = swe.calc_ut(jd, code_map["Saturn"], swe.FLG_SIDEREAL)
                saturn_transit_sign_idx = int(res[0] / 30.0) % 12

            if md_lord in code_map:
                res, _ = swe.calc_ut(jd, code_map[md_lord], swe.FLG_SIDEREAL)
                if md_lord == "Ketu":
                    md_transit_sign_idx = int((res[0] + 180.0) % 360.0 / 30.0) % 12
                else:
                    md_transit_sign_idx = int(res[0] / 30.0) % 12

            if ad_lord in code_map:
                res, _ = swe.calc_ut(jd, code_map[ad_lord], swe.FLG_SIDEREAL)
                if ad_lord == "Ketu":
                    ad_transit_sign_idx = int((res[0] + 180.0) % 360.0 / 30.0) % 12
                else:
                    ad_transit_sign_idx = int(res[0] / 30.0) % 12
        except Exception as exc:
            logger.warning(f"Live transit calculation error: {exc}")
        finally:
            swe.set_sid_mode(swe.SIDM_LAHIRI)

    # Distance from Natal Moon (1 to 12)
    md_house_from_moon = ((md_transit_sign_idx - natal_moon_sign_idx) % 12) + 1
    ad_house_from_moon = ((ad_transit_sign_idx - natal_moon_sign_idx) % 12) + 1

    md_nature = (
        "Favorable Upachaya House"
        if md_house_from_moon in [3, 6, 10, 11]
        else ("Challenging Dusthana" if md_house_from_moon in [8, 12] else "Neutral Transit")
    )
    ad_nature = (
        "Favorable Upachaya House"
        if ad_house_from_moon in [3, 6, 10, 11]
        else ("Challenging Dusthana" if ad_house_from_moon in [8, 12] else "Neutral Transit")
    )

    # Detect Sade Sati / Kantaka Shani
    saturn_diff = (saturn_transit_sign_idx - natal_moon_sign_idx) % 12
    sade_sati_active = False
    sade_sati_phase = "None"

    if saturn_diff == 11:
        sade_sati_active = True
        sade_sati_phase = "Rising Phase (12th House)"
        if language == "bn":
            sade_sati_desc = "শনি আপনার জন্ম রাশি থেকে দ্বাদশ ভাবে গোচর করছে (আরোহণ পর্যায়)। চোখের যত্ন, পর্যাপ্ত ঘুম ও ব্যয়ের ক্ষেত্রে সতর্কতা প্রয়োজন।"
        elif language == "hi":
            sade_sati_desc = "शनि आपकी जन्म राशि से द्वादश भाव में गोचर कर रहा है (उदय चरण)। व्यय, अनिद्रा एवं स्वास्थ्य पर विशेष ध्यान दें।"
        else:
            sade_sati_desc = "Saturn is transiting the 12th house from your natal Moon sign. Eye strain, sleep patterns, and expenditures require vigilance."
    elif saturn_diff == 0:
        sade_sati_active = True
        sade_sati_phase = "Peak Phase (1st House - Janma Shani)"
        if language == "bn":
            sade_sati_desc = "শনি সরাসরি আপনার জন্ম রাশিতে গোচর করছে (চূড়া পর্যায় - জন্ম শনি)। ধৈর্য, সততা ও গভীর আত্মবিশ্লেষণ দীর্ঘমেয়াদী পরিপক্বতা আনে।"
        elif language == "hi":
            sade_sati_desc = "शनि आपकी जन्म राशि पर गोचर कर रहा है (शिखर चरण - जन्म शनि)। धैर्य एवं संयम से आत्म-विकास और परिपक्वता प्राप्त होगी।"
        else:
            sade_sati_desc = "Saturn is transiting directly over your Janma Rashi. Deep psychological introspection and steady patience bring maturity."
    elif saturn_diff == 1:
        sade_sati_active = True
        sade_sati_phase = "Setting Phase (2nd House)"
        if language == "bn":
            sade_sati_desc = "শনি আপনার চন্দ্র রাশি থেকে দ্বিতীয় ভাবে রয়েছে (অবতরণ পর্যায়)। আর্থিক ব্যবস্থাপনা ও পারিবারিক শান্তি বজায় রাখলে শুভ ফল মিলবে।"
        elif language == "hi":
            sade_sati_desc = "शनि आपकी चंद्र राशि से द्वितीय भाव में है (अस्त चरण)। वित्तीय पुनर्गठन एवं पारिवारिक शांति को प्राथमिकता दें।"
        else:
            sade_sati_desc = "Saturn is in the 2nd house from your Moon sign. Financial restructuring and family diplomacy are rewarded."
    elif saturn_diff == 3:
        sade_sati_phase = "Kantaka Shani (4th House)"
        if language == "bn":
            sade_sati_desc = "শনি জন্ম রাশি থেকে চতুর্থ ভাবে গোচর করছে (কণ্টক শনি)। গৃহস্থালী সুখ ও মাতার স্বাস্থ্যের বিশেষ যত্ন নিন।"
        elif language == "hi":
            sade_sati_desc = (
                "शनि चंद्र राशि से चतुर्थ भाव में है (कंटक शनि)। घरेलू सुख एवं माता के स्वास्थ्य का ध्यान रखें।"
            )
        else:
            sade_sati_desc = "Saturn transits the 4th house from natal Moon. Domestic adjustments and mother's well-being need care."
    elif saturn_diff == 7:
        sade_sati_phase = "Ashtama Shani (8th House)"
        if language == "bn":
            sade_sati_desc = "শনি জন্ম রাশি থেকে অষ্টম ভাবে গোচর করছে (অষ্টম শনি)। ঝুঁকিপূর্ণ কাজ এড়িয়ে চলুন এবং শৃঙ্খলাপরায়ণ থাকুন।"
        elif language == "hi":
            sade_sati_desc = (
                "शनि चंद्र राशि से अष्टम भाव में है (अष्टम शनि)। जोखिम भरे कार्यों से बचें एवं नियमित दिनचर्या रखें।"
            )
        else:
            sade_sati_desc = "Saturn transits the 8th house from natal Moon. Avoid reckless adventures and maintain steady discipline."
    else:
        if language == "bn":
            sade_sati_desc = "বর্তমানে শনির সাড়ে সাতির কোনো বড় বাধা বা প্রতিকূল প্রভাব নেই।"
        elif language == "hi":
            sade_sati_desc = "वर्तमान में शनि की साढ़े साती का कोई प्रतिकूल प्रभाव नहीं है।"
        else:
            sade_sati_desc = "No major Saturn Sade Sati obstruction at present."

    # Synergy Score
    syn_score = 50
    if md_house_from_moon in [3, 6, 10, 11]:
        syn_score += 15
    elif md_house_from_moon in [8, 12]:
        syn_score -= 15

    if ad_house_from_moon in [3, 6, 10, 11]:
        syn_score += 15
    elif ad_house_from_moon in [8, 12]:
        syn_score -= 15

    if sade_sati_active:
        syn_score -= 10

    syn_score = min(max(syn_score, 15), 95)

    md_sign_name = _get_rashi_name(md_transit_sign_idx, language)
    ad_sign_name = _get_rashi_name(ad_transit_sign_idx, language)

    phase_l = _loc_sade_sati(sade_sati_phase, language)
    md_at, ad_at = house_name(md_house_from_moon, language), house_name(ad_house_from_moon, language)
    if language == "bn":
        verdict = (
            f"মহাদশাপতি {_loc_planet(md_lord, 'bn')} এখন {md_sign_name} রাশিতে (চন্দ্র থেকে {md_at} - {_loc_transit_nature(md_nature, 'bn')})। "
            f"অন্তর্দশাপতি {_loc_planet(ad_lord, 'bn')} {ad_sign_name} রাশিতে (চন্দ্র থেকে {ad_at} - {_loc_transit_nature(ad_nature, 'bn')})। "
            f"শনির সাড়ে সাতি: {phase_l}। সব মিলিয়ে দশা ও গোচর {_num(syn_score, 'bn')}% অনুকূল।"
        )
    elif language == "hi":
        verdict = (
            f"महादशा स्वामी {_loc_planet(md_lord, 'hi')} अभी {md_sign_name} राशि में है (चंद्र से {md_at} - {_loc_transit_nature(md_nature, 'hi')})। "
            f"अंतर्दशा स्वामी {_loc_planet(ad_lord, 'hi')} {ad_sign_name} राशि में है (चंद्र से {ad_at} - {_loc_transit_nature(ad_nature, 'hi')})। "
            f"शनि की साढ़े साती: {phase_l}। कुल मिलाकर दशा व गोचर {syn_score}% अनुकूल हैं।"
        )
    else:
        verdict = (
            f"The Mahadasha lord {md_lord} is now in {md_sign_name} ({md_at} from the Moon - {md_nature}). "
            f"The Antardasha lord {ad_lord} is in {ad_sign_name} ({ad_at} from the Moon - {ad_nature}). "
            f"Saturn's Sade Sati: {phase_l}. Overall, dasha and transit are {syn_score}% in your favour."
        )

    return DashaTransitSynergy(
        md_lord=md_lord,
        md_transit_sign=md_sign_name,
        md_transit_house_from_moon=md_house_from_moon,
        md_transit_nature=md_nature,
        ad_lord=ad_lord,
        ad_transit_sign=ad_sign_name,
        ad_transit_house_from_moon=ad_house_from_moon,
        ad_transit_nature=ad_nature,
        sade_sati_active=sade_sati_active,
        sade_sati_phase=sade_sati_phase,
        sade_sati_description=sade_sati_desc,
        synergy_verdict=verdict,
        synergy_score=syn_score,
    )


def _calculate_dasha_life_timeline(
    dashas: list[KPDashaPeriod],
    phala_map: dict[str, PersonalizedDashaPhalaItem],
    birth_year: int,
    language: str = "en",
    birth_dt: datetime | None = None,
) -> list[DashaTimelineSegment]:
    """Generates visual life timeline bar segments for all Mahadashas."""
    segments: list[DashaTimelineSegment] = []
    accum_age_float = 0.0

    for md in dashas:
        p_item = phala_map.get(md.lord)
        score = p_item.favorability_score if p_item else 50

        nature = "favorable" if score >= 65 else ("challenging" if score <= 40 else "neutral")

        # Continuous exact age calculation from start/end dates & birth_dt
        dur_years = float(DASHA_YEARS.get(md.lord, 10))
        try:
            s_dt = datetime.strptime(md.start_date, "%d-%m-%Y").replace(tzinfo=UTC)
            e_dt = datetime.strptime(md.end_date, "%d-%m-%Y").replace(tzinfo=UTC)
            dur_years = max(round((e_dt - s_dt).total_seconds() / (365.25 * 86400.0), 2), 0.1)
            if birth_dt is not None:
                age_start_f = max(0.0, (s_dt - birth_dt).total_seconds() / (365.25 * 86400.0))
                age_end_f = max(age_start_f, (e_dt - birth_dt).total_seconds() / (365.25 * 86400.0))
                age_start = int(round(age_start_f))
                age_end = int(round(age_end_f))
            else:
                age_start = int(round(accum_age_float))
                accum_age_float += dur_years
                age_end = int(round(accum_age_float))
        except Exception:
            age_start = int(round(accum_age_float))
            accum_age_float += dur_years
            age_end = int(round(accum_age_float))

        if language == "bn":
            theme_text = (
                "অসাধারণ সাফল্য, ক্ষমতায়ন ও সর্বাঙ্গীন অগ্রগতির একটি অত্যন্ত শুভ সময়।"
                if score >= 65
                else (
                    "ধৈর্য, আধ্যাত্মিক চর্চা ও সতর্ক পদক্ষেপ দাবি করে এমন রূপান্তরমূলক সময়।"
                    if score <= 40
                    else "ধারাবাহিক অধ্যবসায় ও শৃঙ্খলার মাধ্যমে জীবনের ভারসাম্যপূর্ণ বিকাশ।"
                )
            )
        elif language == "hi":
            theme_text = (
                "सफलता, अधिकार एवं सर्वांगीण प्रगति का अत्यंत फलदायी काल।"
                if score >= 65
                else (
                    "धैर्य, आध्यात्मिक साधना एवं सतर्कता से आगे बढ़ने का परिवर्तन काल।"
                    if score <= 40
                    else "सतत प्रयास एवं अनुशासन द्वारा संतुलित जीवन विकास का समय।"
                )
            )
        else:
            theme_text = (
                f"Period of major empowerment, progress, and fruitful outcomes."
                if score >= 65
                else (
                    f"Transformative period demanding patience and cautious navigation."
                    if score <= 40
                    else "Balanced growth through steady perseverance."
                )
            )

        segments.append(
            DashaTimelineSegment(
                lord=md.lord,
                start_date=md.start_date,
                end_date=md.end_date,
                age_start=age_start,
                age_end=age_end,
                duration_years=dur_years,
                nature=nature,
                favorability_score=score,
                theme=theme_text,
                is_current=md.is_current,
            )
        )

    return segments


def calculate_advanced_dasha(payload: KPCalculateRequest) -> KPCalculateResponse:
    """Master entry point for full-fledged Advanced Dasha calculation.

    Delegates to KP calculator core for astronomical coordinates, then enriches with
    uncompressed Vimshottari hierarchy, 5-tier running metrics, Sandhi/Chidra alerts,
    Personalized Kundli-aware Phala, Yogini Dasha, Live Transit synergy, and Life Timeline.
    """
    # 1. Obtain baseline KP astrological output
    res: KPCalculateResponse = calculate_kp(payload, include_kp_extensions=False)
    lang = getattr(payload, "language", "en") or "en"

    # Determine birth moment in UTC (respecting 12h AM/PM and resolved timezone) and current UTC moment
    raw_hour = getattr(payload, "hour", 12)
    period = getattr(payload, "period", "PM") or "PM"
    hour_24 = raw_hour if raw_hour is not None else 12
    if period == "PM" and hour_24 < 12:
        hour_24 += 12
    elif period == "AM" and hour_24 == 12:
        hour_24 = 0
    tz_off = res.timezone if res.timezone is not None else 5.5
    birth_local_naive = datetime(
        payload.year,
        payload.month,
        payload.day,
        hour_24,
        payload.minute or 0,
        payload.second or 0,
    )
    birth_dt = (birth_local_naive - timedelta(hours=tz_off)).replace(tzinfo=UTC)
    current_dt = datetime.now(UTC)
    raw_td = getattr(payload, "target_date", None)
    if raw_td:
        try:
            td_parsed = datetime.strptime(str(raw_td).strip()[:10], "%Y-%m-%d")
            current_dt = (td_parsed.replace(hour=12, minute=0) - timedelta(hours=tz_off)).replace(tzinfo=UTC)
        except ValueError:
            pass
    if current_dt < birth_dt:
        current_dt = birth_dt

    # Every date and time is written on the birth place's own clock.
    zone_name = resolve_timezone(
        year=payload.year,
        month=payload.month,
        day=payload.day,
        hour=hour_24,
        minute=payload.minute or 0,
        second=payload.second or 0,
        latitude=payload.latitude,
        longitude=payload.longitude,
        zone_name=getattr(payload, "timezone_name", None),
        fallback_offset_hours=payload.timezone,
    ).zone_name
    local_tz: tzinfo = timezone(timedelta(hours=tz_off))
    if zone_name:
        try:
            local_tz = ZoneInfo(zone_name)
        except (KeyError, ValueError, OSError):
            logger.warning("No clock for zone {}; using the birth offset", zone_name)

    # Locate natal Moon longitude and Ascendant sign
    moon_lon = 0.0
    for p in res.planets:
        if p.name == "Moon":
            moon_lon = p.longitude
            break

    asc_sign_index = 0
    for p in res.planets:
        if p.name == "Asc":
            asc_sign_index = p.sign_index
            break
    if asc_sign_index == 0 and res.cusps:
        asc_sign_index = res.cusps[0].sign_index

    natal_moon_sign_idx = int(moon_lon / 30.0) % 12

    # 2. Authentic Uncompressed Vimshottari Dasha Hierarchy
    balance_str, uncompressed_dashas, running_info = _calculate_uncompressed_vimshottari(
        birth_dt=birth_dt,
        moon_lon=moon_lon,
        current_dt=current_dt,
        local_tz=local_tz,
    )
    if res.panchang is not None:
        res.panchang.balance_dasha = balance_str
    for md in uncompressed_dashas:
        md.insight = dasha_insight(md.lord, lang)
        # An Antardasha's lord has a Mahadasha of its own in this list, with the same reading.
        for ad in md.sub_periods:
            ad.insight = None
    res.dashas = uncompressed_dashas
    res.current_running_dasha = running_info
    res.evaluated_at = current_dt.isoformat(timespec="seconds")
    res.timezone_name = zone_name

    # 3. Dasha Sandhi & Chidra Alert Detector
    res.dasha_sandhi_chidra = _calculate_dasha_sandhi_and_chidra(
        running_info=running_info,
        dashas=uncompressed_dashas,
        current_dt=current_dt,
        language=lang,
    )

    # 4. Personalized Kundli-Aware Dasha Phala
    phala_list = _calculate_personalized_dasha_phala(
        asc_sign_index=asc_sign_index,
        planets=res.planets,
        language=lang,
    )
    res.personalized_dasha_phala = phala_list
    phala_map = {item.planet: item for item in phala_list}

    # 5. Yogini Dasha (36-Year Cycle)
    res.yogini_dasha = _calculate_yogini_dasha(
        birth_dt=birth_dt,
        moon_lon=moon_lon,
        current_dt=current_dt,
        language=lang,
        local_tz=local_tz,
    )

    # 6. Live Dasha-Transit Synergy & Sade Sati (respecting payload.ayanamsa)
    res.dasha_transit_synergy = _calculate_dasha_transit_synergy(
        natal_moon_sign_idx=natal_moon_sign_idx,
        running_info=running_info,
        current_dt=current_dt,
        language=lang,
        ayanamsa=getattr(payload, "ayanamsa", "krishnamurti") or "krishnamurti",
    )

    # 7. Life Timeline Bar Segments
    res.dasha_life_timeline = _calculate_dasha_life_timeline(
        dashas=uncompressed_dashas,
        phala_map=phala_map,
        birth_year=payload.year,
        language=lang,
        birth_dt=birth_dt,
    )

    # 8. Multi-Canon Extensions (KP DBA, Chara, Kalachakra, Ashtottari, Mudda, Lal Kitab 35yr, Numerology, BNN/Medical/Siddh)
    res.dasha_extensions = build_dasha_canon_bundle(
        kp_res=res,
        birth_dt=birth_dt.astimezone(local_tz),
        eval_dt=current_dt.astimezone(local_tz),
        moon_lon=moon_lon,
        asc_sign_index=asc_sign_index,
        payload=payload,
        lang=lang,
    )

    return res
