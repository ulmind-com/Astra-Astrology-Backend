"""100% In-House Daily Horoscope (দৈনিক রাশিফল) calculation service.

Calculated strictly using:
1. the NASA JPL DE440 ephemeris astronomical sidereal positions (Lahiri Ayanamsha).
2. Classical Vedic Moon Transit (গোচর / Gochar) principles across the 12 Bhavas.
3. Client's Rashi classification rules (client_rules.py, rashi_rules.py, panchang.py).
4. ZERO third-party APIs. 100% accurate, private, and deterministic.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any, Literal
from loguru import logger

from app.schemas.astrology import (
    DailyHoroscopeRequest,
    DailyHoroscopeResponse,
    DailyPanchangSummary,
    DailySignHoroscope,
    HoraItem,
    PersonalizedNakshatraProfile,
    TaraBalaSummary,
    ChoghadiyaItem,
    PlanetaryDrishtiItem,
    PanchakStatus,
    AshtakavargaTransitPoints,
    NumerologyDailySynergy,
    BiorhythmHour,
    DualTransitInsight,
)
import app.services.astrology.client_rules as client_rules
from app.services.astrology.calculator import (
    EphemerisUnavailable,
    HAS_SWISSEPH,
    _require_swisseph,
    swe,
)
from app.services.astrology.bnn_natal_engine import (
    _compute_age_cycle_progressions as compute_bnn_age_cycles,
)
from app.services.astrology.client_nakshatra_rules import (
    CLASSICAL_TECHNIQUES_19_27,
    TECHNIQUES as CLIENT_NAKSHATRA_TECHNIQUES,
)
from app.services.astrology.gochar import (
    HOUSE_THEMES as GOCHAR_HOUSE_THEMES,
    NO_VEDHA,
    PLANET_NAMES as GOCHAR_PLANET_NAMES,
    VEDHA as GOCHAR_VEDHA,
    ashtakavarga as compute_gochar_ashtakavarga,
)
from app.services.astrology.graha_drishti import ASPECT_HOUSES
from app.services.astrology.lal_kitab_data import (
    get_combination as get_lal_kitab_combination,
)
from app.services.astrology.moon_times import in_panchak, panchak_begins
from app.services.astrology.muhurat_rules import MERCURY_COMBUST_DEG
from app.services.astrology.muhurat_engine import (
    GULIKA_PARTS,
    MILESTONES_CANON,
    RAHU_KAAL_PARTS,
    YAMAGANDA_PARTS,
    evaluate_milestone_compatibility,
    localize_choghadiya_list,
)
from app.services.astrology.nakshatra_rules import (
    NAKSHATRAS_MASTER,
    TARABALA_DEFINITIONS,
)
from app.services.astrology.panchang import (
    calculate_karana,
    calculate_tithi,
    calculate_yoga,
)
from app.services.astrology.panchang_day import (
    PanchangDay,
    bengali_to_devanagari,
    ceremony_block,
    durmuhurta_windows,
)
from app.services.astrology.rashi_rules import (
    DASHA_LORDS_ORDER,
    DASHA_YEARS,
)
from app.services.astrology.siddh_sutras import evaluate_lagna_gochar_overlays
from app.services.astrology.siddh_sutras_data import RETROGRADE_SUTRAS

Lang = Literal["en", "bn", "hi"]

_NTH_BN = ("", "১ম", "২য়", "৩য়", "৪র্থ", "৫ম", "৬ষ্ঠ", "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ")
_NTH_HI = (
    "", "पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे",
    "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें",
)  # fmt: skip


def _nth(house: Any, lang: str) -> str:
    """The ordinal of a house as the reader's language says it ("4th", "৪র্থ", "चौथे")."""
    try:
        n = int(house)
    except (TypeError, ValueError):
        return ""
    if not 1 <= n <= 12:
        return str(n)
    if lang == "bn":
        return _NTH_BN[n]
    if lang == "hi":
        return _NTH_HI[n]
    return str(n) + {1: "st", 2: "nd", 3: "rd"}.get(n, "th")

# -----------------------------------------------------------------------------
# 12 Rashi Metadata & Sanskrit Names
# -----------------------------------------------------------------------------
SIGN_NAMES_ORDERED = [
    {"en": "Aries", "bn": "মেষ", "hi": "मेष", "sa": "Mesha", "symbol": "♈", "lord": "Mars", "element": "Fire", "dir": "East", "dir_bn": "পূর্ব", "dir_hi": "पूर्व"},
    {"en": "Taurus", "bn": "বৃষ", "hi": "वृष", "sa": "Vrishabha", "symbol": "♉", "lord": "Venus", "element": "Earth", "dir": "South", "dir_bn": "দক্ষিণ", "dir_hi": "दक्षिण"},
    {"en": "Gemini", "bn": "মিথুন", "hi": "मिथुन", "sa": "Mithuna", "symbol": "♊", "lord": "Mercury", "element": "Air", "dir": "West", "dir_bn": "পশ্চিম", "dir_hi": "पश्चिम"},
    {"en": "Cancer", "bn": "কর্কট", "hi": "कर्क", "sa": "Karka", "symbol": "♋", "lord": "Moon", "element": "Water", "dir": "North", "dir_bn": "উত্তর", "dir_hi": "उत्तर"},
    {"en": "Leo", "bn": "সিংহ", "hi": "सिंह", "sa": "Simha", "symbol": "♌", "lord": "Sun", "element": "Fire", "dir": "East", "dir_bn": "পূর্ব", "dir_hi": "पूर्व"},
    {"en": "Virgo", "bn": "কন্যা", "hi": "कन्या", "sa": "Kanya", "symbol": "♍", "lord": "Mercury", "element": "Earth", "dir": "South", "dir_bn": "দক্ষিণ", "dir_hi": "दक्षिण"},
    {"en": "Libra", "bn": "তুলা", "hi": "तुला", "sa": "Tula", "symbol": "♎", "lord": "Venus", "element": "Air", "dir": "West", "dir_bn": "পশ্চিম", "dir_hi": "पश्चिम"},
    {"en": "Scorpio", "bn": "বৃশ্চিক", "hi": "वृश्चिक", "sa": "Vrishchika", "symbol": "♏", "lord": "Mars", "element": "Water", "dir": "North", "dir_bn": "উত্তর", "dir_hi": "उत्तर"},
    {"en": "Sagittarius", "bn": "ধনু", "hi": "धनु", "sa": "Dhanu", "symbol": "♐", "lord": "Jupiter", "element": "Fire", "dir": "East", "dir_bn": "পূর্ব", "dir_hi": "पूर्व"},
    {"en": "Capricorn", "bn": "মকর", "hi": "मकर", "sa": "Makara", "symbol": "♑", "lord": "Saturn", "element": "Earth", "dir": "South", "dir_bn": "দক্ষিণ", "dir_hi": "दक्षिण"},
    {"en": "Aquarius", "bn": "কুম্ভ", "hi": "कुम्भ", "sa": "Kumbha", "symbol": "♒", "lord": "Saturn", "element": "Air", "dir": "West", "dir_bn": "পশ্চিম", "dir_hi": "पश्चिम"},
    {"en": "Pisces", "bn": "মীন", "hi": "मीन", "sa": "Meena", "symbol": "♓", "lord": "Jupiter", "element": "Water", "dir": "North", "dir_bn": "উত্তর", "dir_hi": "उत्तर"},
]

VARA_INFO = [
    {"en": "Sunday", "bn": "রবিবার", "hi": "रविवार", "lord": "Sun"},
    {"en": "Monday", "bn": "সোমবার", "hi": "सोमवार", "lord": "Moon"},
    {"en": "Tuesday", "bn": "মঙ্গলবার", "hi": "मंगलवार", "lord": "Mars"},
    {"en": "Wednesday", "bn": "বুধবার", "hi": "बुधवार", "lord": "Mercury"},
    {"en": "Thursday", "bn": "বৃহস্পতিবার", "hi": "गुरुवार", "lord": "Jupiter"},
    {"en": "Friday", "bn": "শুক্রবার", "hi": "शुक्रवार", "lord": "Venus"},
    {"en": "Saturday", "bn": "শনিবার", "hi": "शनिवार", "lord": "Saturn"},
]

# -----------------------------------------------------------------------------
# Classical Vedic Transit Predictions by House (1 to 12)
# -----------------------------------------------------------------------------
HOUSE_GOCHAR_TEMPLATES: dict[int, dict[str, dict[str, str]]] = {
    1: {
        "en": {
            "name": "1st House (Janma Rashi)",
            "verdict": "Self-Reflection & Vitality",
            "summary": "The Moon transits your Janma Rashi today. Your vitality and mental sensitivity are high. Direct your focus towards constructive initiatives and avoid impulsive hasty decisions.",
            "career": "Leadership initiative is rewarded. Good day for creative presentations, but avoid ego clashes with colleagues.",
            "love": "Emotional warmth in relationships. Express your feelings with sincerity and patience.",
            "finance": "Moderate day for money. Avoid spontaneous luxury shopping or emotional spending.",
            "health": "High mental energy; ensure adequate hydration and take short mindfulness breaks.",
        },
        "bn": {
            "name": "১ম ভাব (জন্ম রাশি)",
            "verdict": "আত্মবিশ্বাস ও মানসিক সংবেদনশীলতা",
            "summary": "চন্দ্র আজ আপনার রাশিতেই অবস্থান করছে। মানসিক সংবেদনশীলতা ও আত্মবল বৃদ্ধি পাবে। যেকোনো নতুন উদ্যোগে স্থির সিদ্ধান্ত নিন এবং হঠকারী রাগ পরিহার করুন।",
            "career": "কর্মক্ষেত্রে আপনার উদ্যম প্রশংসিত হবে। সহকর্মীদের সাথে শান্তভাবে কাজ করলে সাফল্য আসবে।",
            "love": "সম্পর্কে আন্তরিকতা বজায় থাকবে। সঙ্গীর মানসিক অনুভূতির মূল্যায়ন করুন।",
            "finance": "অর্থ ভাগ্য স্বাভাবিক। অহেতুক আবেগতাড়িত হয়ে অতিরিক্ত ব্যয় এড়িয়ে চলুন।",
            "health": "শারীরিক শক্তি ভালো থাকবে; প্রচুর জল পান করুন এবং মানসিক চাপমুক্ত থাকুন।",
        },
        "hi": {
            "name": "प्रथम भाव (जन्म राशि)",
            "verdict": "आत्मविश्वास और मानसिक सक्रियता",
            "summary": "चंद्रमा आज आपकी ही राशि में गोचर कर रहा है। आत्मविश्वास और संवेदनशीलता में वृद्धि होगी। रचनात्मक कार्यों में मन लगाएं और जल्दबाजी में निर्णय न लें।",
            "career": "कार्यक्षेत्र में आपकी पहल की सराहना होगी। सहयोगियों से तालमेल बनाकर रखें।",
            "love": "पारिवारिक रिश्तों में मधुरता रहेगी। साथी की भावनाओं का सम्मान करें।",
            "finance": "वित्तीय स्थिति सामान्य रहेगी। अनावश्यक खर्चों पर नियंत्रण रखें।",
            "health": "ऊर्जा का स्तर अच्छा रहेगा; समय पर भोजन और विश्राम करें।",
        },
    },
    2: {
        "en": {
            "name": "2nd House (Dhana Bhava)",
            "verdict": "Financial Focus & Family",
            "summary": "Moon transits your 2nd house of wealth and family. Financial calculations, family discussions, and sweet communication will bring fruitful results.",
            "career": "Excellent day for commercial negotiations, accounting, and closing sales discussions.",
            "love": "Harmonious family gatherings. Sweet and thoughtful words deepen emotional trust.",
            "finance": "Positive financial inflow. Past pending payments or family gains are indicated.",
            "health": "Care for throat and dietary habits; avoid excessively spicy or stale food.",
        },
        "bn": {
            "name": "২য় ভাব (ধন ও পরিবার ভাব)",
            "verdict": "আর্থিক সমৃদ্ধি ও পারিবারিক আলোচনা",
            "summary": "চন্দ্র আজ আপনার দ্বিতীয় ধন ভাবে অবস্থান করছে। পারিবারিক আলোচনা ও অর্থ সংক্রান্ত পরিকল্পনার জন্য দিনটি শুভ। মিষ্টি বাক্যালাপ লাভজনক ফলাফল দেবে।",
            "career": "বাণিজ্যিক লেনদেন ও হিসেব-নিকেশের কাজে শুভ ফল পাবেন। বসের সাথে ইতিবাচক আলোচনা হতে পারে।",
            "love": "পরিবারে আনন্দময় পরিবেশ বজায় থাকবে। প্রিয়জনের সাথে বোঝাপড়া মজবুত হবে।",
            "finance": "অর্থপ্রাপ্তির সম্ভাবনা রয়েছে। পাওনা টাকা আদায় হতে পারে।",
            "health": "গলা ও খাদ্যাভ্যাসের দিকে নজর দিন; অতিরিক্ত তেল-মশলাযুক্ত খাবার পরিহার করুন।",
        },
        "hi": {
            "name": "द्वितीय भाव (धन एवं कुटुंब)",
            "verdict": "आर्थिक लाभ और पारिवारिक सामंजस्य",
            "summary": "चंद्रमा आपके धन भाव में गोचर कर रहा है। वित्तीय योजना और पारिवारिक निर्णयों के लिए दिन उत्तम है। मीठी वाणी से कार्य सिद्ध होंगे।",
            "career": "व्यावसायिक बातचीत और लेन-देन में सफलता मिलेगी। कार्यशैली की प्रशंसा होगी।",
            "love": "पारिवारिक जीवन में सुख-शांति रहेगी। जीवनसाथी का सहयोग प्राप्त होगा।",
            "finance": "अचानक धन लाभ या रुका हुआ धन वापस मिलने के योग हैं।",
            "health": "खान-पान का विशेष ध्यान रखें; पर्याप्त नींद लें।",
        },
    },
    3: {
        "en": {
            "name": "3rd House (Parakrama Bhava)",
            "verdict": "High Courage & Success (Shubha Gochar)",
            "summary": "Moon transits the 3rd house of courage and initiatives. A highly auspicious transit bringing valor, support from associates, and success in short travels.",
            "career": "Dynamic momentum at work. New contracts, client outreach, and teamwork yield breakthroughs.",
            "love": "Playful and supportive interactions with partners and younger siblings.",
            "finance": "Gains through communication, trade, and media ventures. Wise investments flourish.",
            "health": "High physical stamina and mental optimism; great day for fitness or outdoor work.",
        },
        "bn": {
            "name": "৩য় ভাব (পরাক্রম ও সাহস ভাব - অতি শুভ গোচর)",
            "verdict": "অদম্য সাহস ও সর্বক্ষেত্রে সাফল্য",
            "summary": "চন্দ্র আজ তৃতীয় পরাক্রম ভাবে অবস্থান করছে। এটি অত্যন্ত শুভ গোচর। আপনার আত্মবিশ্বাস বৃদ্ধি পাবে, অনুজ ও বন্ধুদের সহায়তা পাবেন এবং যোগাযোগে বড় সাফল্য আসবে।",
            "career": "কর্মক্ষেত্রে প্রবল অগ্রগতি ও নতুন প্রকল্পের সুযোগ আসবে। দলগত কাজে বিশেষ সাফল্য লাভ করবেন।",
            "love": "সঙ্গীর সাথে সম্পর্কের দূরত্ব ঘুচে যাবে। ভ্রমণ বা মনোরম সময় কাটানোর সুযোগ হতে পারে।",
            "finance": "যোগাযোগ ও ব্যবসার মাধ্যমে আর্থিক লাভ নিশ্চিত হবে। নতুন বিনিয়োগে শুভ ফল।",
            "health": "শারীরিক উদ্যম চমৎকার থাকবে; মন প্রফুল্ল ও ইতিবাচক থাকবে।",
        },
        "hi": {
            "name": "तृतीय भाव (पराक्रम एवं पुरुषार्थ - शुभ गोचर)",
            "verdict": "साहस और सफलता का दिन",
            "summary": "चंद्रमा तीसरे भाव में गोचर कर रहा है, जो अत्यंत शुभ है। आत्मविश्वास और पराक्रम में वृद्धि होगी। मित्रों और सहयोगियों से पूरा सहयोग मिलेगा।",
            "career": "कार्यों में गति आएगी। नई योजनाओं और अनुबंधों के लिए दिन बहुत अनुकूल है।",
            "love": "प्रेम संबंधों में मधुरता और आपसी विश्वास बढ़ेगा।",
            "finance": "व्यापार और संचार माध्यमों से लाभ के नए अवसर प्राप्त होंगे।",
            "health": "स्वास्थ्य उत्तम रहेगा; मानसिक ताजगी और स्फूर्ति बनी रहेगी।",
        },
    },
    4: {
        "en": {
            "name": "4th House (Sukha Bhava)",
            "verdict": "Domestic Affairs & Emotional Care",
            "summary": "Moon transits your 4th house of home, mother, and mental peace. Emotional sensitivity is elevated; prioritize domestic comfort and avoid unnecessary mental overthinking.",
            "career": "Maintain focus on routine tasks. Postpone critical real estate or heavy asset purchases.",
            "love": "Seek solace in your home sanctuary. Listen with empathy to family members.",
            "finance": "Keep a steady hand on household expenses. Avoid impulsive home decor spending.",
            "health": "Restful sleep and soothing music or meditation are recommended to relax the mind.",
        },
        "bn": {
            "name": "৪র্থ ভাব (সুখ ও মানসিক শান্তি ভাব)",
            "verdict": "গৃহস্থালী ও মানসিক ভারসাম্যের প্রতি যত্ন",
            "summary": "চন্দ্র আজ চতুর্থ সুখ ভাবে অবস্থান করছে। মানসিক সংবেদনশীলতা একটু বেশি থাকতে পারে। পারিবারিক বিষয়ে ধৈর্য ধরুন এবং অতিরিক্ত দুশ্চিন্তা এড়িয়ে চলুন।",
            "career": "কর্মক্ষেত্রে দৈনন্দিন রুটিন মেনে চলুন। বড় কোনো রদবদল বা জমি-বাড়ির সিদ্ধান্ত ধীরেসুস্থে নিন।",
            "love": "গৃহপরিবেশে প্রিয়জনের সাথে সময় কাটান। মায়ের আশীর্বাদ ও পরামর্শে শান্তি মিলবে।",
            "finance": "গার্হস্থ্য কাজে কিছু ব্যয় হতে পারে। আয়ের সাথে ব্যয়ের ভারসাম্য বজায় রাখুন।",
            "health": "পর্যাপ্ত বিশ্রাম নিন; মানসিক প্রশান্তির জন্য ধ্যান বা হালকা হাঁটা উপকারী।",
        },
        "hi": {
            "name": "चतुर्थ भाव (सुख एवं माता भाव)",
            "verdict": "पारिवारिक शांति और मानसिक संतुलन",
            "summary": "चंद्रमा चौथे भाव में गोचर कर रहा है। मन में कुछ भावुकता रह सकती है। घरेलू मामलों में धैर्य रखें और सकारात्मक दृष्टिकोण अपनाएं।",
            "career": "कार्यक्षेत्र में सामान्य गति से कार्य करें। किसी विवाद में पड़ने से बचें।",
            "love": "परिजनों और जीवनसाथी के साथ समय बिताने से मन शांत रहेगा।",
            "finance": "घरेलू आवश्यकताओं पर व्यय हो सकता है। बजट का ध्यान रखें।",
            "health": "मानसिक शांति के लिए प्राणायाम और ध्यान करें; पर्याप्त नींद लें।",
        },
    },
    5: {
        "en": {
            "name": "5th House (Putra & Buddhi)",
            "verdict": "Creativity, Intellect & Romance",
            "summary": "Moon transits your 5th house of intelligence, children, and romance. A vibrant day for strategic problem-solving, intellectual pursuits, and heartfelt romance.",
            "career": "Creative innovations and analytical strategy set you apart. Great for examinations and design.",
            "love": "Sparkling romantic chemistry. Joyful conversations bring partners closer.",
            "finance": "Calculated investments look promising. Rely on disciplined analysis rather than pure luck.",
            "health": "Good digestive vitality; engage in hobbies or arts that bring pure joy.",
        },
        "bn": {
            "name": "৫ম ভাব (বুদ্ধি, সন্তান ও প্রেম ভাব)",
            "verdict": "সৃজনশীল প্রতিভা ও রোমান্টিক আনন্দ",
            "summary": "চন্দ্র আজ পঞ্চম বুদ্ধি ও জ্ঞান ভাবে অবস্থান করছে। সৃজনশীল চিন্তা ও কৌশলগত কাজে বিশেষ অগ্রগতি হবে। বুদ্ধিমত্তার প্রয়োগে জটিল সমস্যা সমাধান হবে।",
            "career": "কর্মে অভিনব আইডিয়া প্রশংসিত হবে। পড়াশোনা, গবেষণা ও আইটি কাজে চমৎকার দিন।",
            "love": "দাম্পত্য ও প্রণয় সম্পর্কে রোমাঞ্চকর আনন্দ থাকবে। সঙ্গীর মুখে হাসি ফুটবে।",
            "finance": "বুদ্ধিদীপ্ত পরিকল্পনায় অর্থ লাভ। ঝুঁকিপূর্ণ ফাটকা এড়িয়ে বিশ্লেষণধর্মী বিনিয়োগ করুন।",
            "health": "হৃদয় ও পেটের যত্ন নিন; পছন্দের সৃজনশীল কাজে মন রাখুন।",
        },
        "hi": {
            "name": "पंचम भाव (बुद्धि, संतान एवं प्रेम)",
            "verdict": "रचनात्मकता और बौद्धिक सफलता",
            "summary": "चंद्रमा पंचम भाव में गोचर कर रहा है। आपकी बुद्धि और रचनात्मकता चरम पर रहेगी। निर्णय लेने में आपकी दूरदर्शिता लाभकारी सिद्ध होगी।",
            "career": "नई योजनाओं और रणनीतियों में सफलता मिलेगी। विद्यार्थियों और शोधकर्ताओं के लिए उत्तम दिन है।",
            "love": "प्रेम संबंधों में प्रगाढ़ता आएगी। साथी के साथ मधुर समय बीतेगा।",
            "finance": "वित्तीय स्थिति मजबूत होगी। समझदारी से किए गए निवेश लाभ देंगे।",
            "health": "स्वास्थ्य अच्छा रहेगा; मन में उत्साह और प्रसन्नता बनी रहेगी।",
        },
    },
    6: {
        "en": {
            "name": "6th House (Ripu & Roga - Shubha Gochar)",
            "verdict": "Victory Over Hurdles & Efficiency",
            "summary": "Moon in the 6th house brings classical victory over obstacles (Shatru Vijaya). Your analytical discipline and competitive resilience defeat difficulties.",
            "career": "Exceptional productivity. You solve pending backlogs and win over professional rivals.",
            "love": "Pragmatic support between partners. Practical teamwork strengthens the bond.",
            "finance": "Recovery of debts and resolution of disputed bills. Prudent budgeting wins.",
            "health": "Health regimen shows improvement. Beneficial day to begin a disciplined detox or workout.",
        },
        "bn": {
            "name": "৬ষ্ঠ ভাব (শত্রু ও রোগ জয় ভাব - শুভ গোচর)",
            "verdict": "বাধা দূরীকরণ ও কর্মদক্ষতা",
            "summary": "চন্দ্র আজ ষষ্ঠ শত্রু ও বাধা জয়ী ভাবে অবস্থান করছে। বৈদিক শাস্ত্রে এটি অতি শুভ গোচর। কর্মক্ষেত্রে প্রতিদ্বন্দ্বীদের উপর জয়লাভ করবেন এবং পুরনো সমস্যা মিটে যাবে।",
            "career": "কাজে দারুণ কর্মদক্ষতা দেখাবেন। বকেয়া কাজ শেষ হবে এবং দায়িত্ব সফলভাবে পালন করবেন।",
            "love": "সম্পর্কে পারস্পরিক সহযোগিতার মনোভাব বজায় থাকবে। বাস্তববাদী চিন্তায় বন্ধন দৃঢ় হবে।",
            "finance": "ঋণমুক্তি বা আটকে থাকা অর্থ প্রাপ্তির সম্ভাবনা। হিসেব বজায় রাখলে সঞ্চয় বাড়বে।",
            "health": "পুরনো কোনো শারীরিক অস্বস্তি থেকে উপশম মিলবে। যোগব্যায়ামে শুভ ফল।",
        },
        "hi": {
            "name": "षष्ठ भाव (शत्रु एवं रोग विजय - शुभ गोचर)",
            "verdict": "बाधाओं पर विजय और कार्यकुशलता",
            "summary": "चंद्रमा छठे भाव में गोचर कर रहा है, जो अत्यंत फलदायी है। विरोधियों पर विजय मिलेगी और पुरानी समस्याओं का समाधान होगा।",
            "career": "कार्यक्षेत्र में आपकी कार्यकुशलता की प्रशंसा होगी। रुके हुए कार्य पूरे होंगे।",
            "love": "जीवनसाथी का व्यावहारिक सहयोग मिलेगा। मतभेद दूर होंगे।",
            "finance": "कर्ज से मुक्ति और रुके हुए धन की प्राप्ति के शुभ योग हैं।",
            "health": "स्वास्थ्य में सुधार होगा; पुरानी व्याधियों से राहत मिलेगी।",
        },
    },
    7: {
        "en": {
            "name": "7th House (Kalatra & Partnership)",
            "verdict": "Harmony, Public Dealings & Union",
            "summary": "Moon in the 7th house brings social charm, public rapport, and marital harmony. Collaborative partnerships flourish under this bright transit.",
            "career": "Outstanding day for client negotiations, business partnerships, and public PR.",
            "love": "Deep romantic harmony and mutual admiration. Excellent for marriage discussions.",
            "finance": "Joint ventures and spousal fortunes bring favorable financial stability.",
            "health": "Feelings of lightness and radiance; maintain balance in work and leisure.",
        },
        "bn": {
            "name": "৭ম ভাব (দাম্পত্য ও অংশীদারি ভাব - শুভ গোচর)",
            "verdict": "দাম্পত্য সুখ ও ব্যবসায়িক অংশীদারিত্ব",
            "summary": "চন্দ্র আজ সপ্তম জায়া ও অংশীদারি ভাবে অবস্থান করছে। সামাজিক গ্রহণযোগ্যতা বৃদ্ধি পাবে এবং দাম্পত্য জীবনে পারস্পরিক সৌহার্দ্য ও আনন্দ বজায় থাকবে।",
            "career": "ব্যবসায়িক অংশীদার ও ক্লায়েন্টদের সাথে ফলপ্রসূ চুক্তি হতে পারে। অংশীদারি কাজে লাভ।",
            "love": "দাম্পত্যে মধুর সম্প্রীতি। অবিবাহিতদের বিবাহের পাকা কথা এগোতে পারে।",
            "finance": "যৌথ ব্যবসা বা অংশীদারিত্বের মাধ্যমে আর্থিক মুনাফার শুভ যোগ।",
            "health": "শারীরিক ও মানসিক প্রশান্তি বজায় থাকবে; সুষম খাবার গ্রহণ করুন।",
        },
        "hi": {
            "name": "सप्तम भाव (दाम्पत्य एवं साझेदारी - शुभ गोचर)",
            "verdict": "दाम्पत्य सुख और व्यापारिक सफलता",
            "summary": "चंद्रमा सप्तम भाव में गोचर कर रहा है। सामाजिक मान-सम्मान और साझेदारी के कार्यों में उत्तम सफलता मिलेगी।",
            "career": "व्यापार में नए साझेदार और बड़े ग्राहकों से लाभ होगा। सार्वजनिक संबंध सुधरेंगे।",
            "love": "दाम्पत्य जीवन में प्रेम और सामंजस्य बढ़ेगा। अविवाहितों के रिश्ते तय हो सकते हैं।",
            "finance": "व्यापारिक यात्राओं और साझेदारों के माध्यम से धन लाभ होगा।",
            "health": "स्वास्थ्य उत्तम रहेगा; चेहरे पर तेज और मन में उत्साह रहेगा।",
        },
    },
    8: {
        "en": {
            "name": "8th House (Ashtama Chandra)",
            "verdict": "Caution, Deep Research & Mindfulness",
            "summary": "Moon transits your 8th house (Ashtama Chandra). Practice discretion, avoid unnecessary arguments, postpone high-risk gambles, and focus on inner meditation.",
            "career": "Stick to documented facts and quiet research. Avoid confrontation with managers.",
            "love": "Practice patience and emotional empathy. Avoid raising sensitive past grievances.",
            "finance": "Guard against sudden unexpected expenditures. Keep personal credentials secure.",
            "health": "Prioritize mental calm; avoid over-exhaustion, driving in haste, or skipping meals.",
        },
        "bn": {
            "name": "৮ম ভাব (অষ্টম চন্দ্র - সতর্ক গোচর)",
            "verdict": "সতর্কতা, ধৈর্য ও আত্মানুসন্ধান",
            "summary": "চন্দ্র আজ অষ্টম ঘরে (অষ্টম চন্দ্র) অবস্থান করছে। বৈদিক নিয়মে এই সময় তাড়াহুড়ো না করে শান্ত ও সতর্ক থাকা শ্রেয়। বিতর্ক এড়িয়ে ধ্যান ও গবেষণায় মন দিন।",
            "career": "কর্মক্ষেত্রে অতিরিক্ত ঝুঁকি নেবেন না। নথিপত্র সতর্কতার সাথে যাচাই করে স্বাক্ষর করুন।",
            "love": "সঙ্গীর সাথে কথা বলার সময় সংবেদনশীল হোন। পুরনো অপ্রিয় কথা তোলা থেকে বিরত থাকুন।",
            "finance": "হঠাৎ অপ্রত্যাশিত খরচ দেখা দিতে পারে। ঋণ দেওয়া বা নেওয়া থেকে বিরত থাকুন।",
            "health": "যানবাহন চালানোর সময় সাবধানতা অবলম্বন করুন; অতিরিক্ত মানসিক চাপ পরিহার করুন।",
        },
        "hi": {
            "name": "अष्टम भाव (अष्टम चंद्रमा - सावधानी का दिन)",
            "verdict": "धैर्य, शोध और सावधानी आवश्यक",
            "summary": "चंद्रमा अष्टम भाव में गोचर कर रहा है। आज के दिन सतर्कता और संयम बरतना अत्यंत आवश्यक है। वाद-विवाद से बचें और शांति बनाए रखें।",
            "career": "कार्यों में जल्दबाजी न करें। वरिष्ठ अधिकारियों से बातचीत में सावधानी बरतें।",
            "love": "रिश्तों में गलतफहमी से बचें। धैर्यपूर्वक साथी की बात सुनें।",
            "finance": "जोखिम भरे निवेश से बचें और अनावश्यक खर्चों पर रोक लगाएं।",
            "health": "वाहन सावधानी से चलाएं और मानसिक तनाव से दूर रहने के लिए ध्यान करें।",
        },
    },
    9: {
        "en": {
            "name": "9th House (Bhagya & Dharma)",
            "verdict": "Fortune, Higher Wisdom & Grace",
            "summary": "Moon in the 9th house of fortune (Bhagya) elevates spiritual clarity, brings blessings from mentors, and turns favorable tides in long-term goals.",
            "career": "Fortunate support from mentors and supervisors. Excellent day for publishing and law.",
            "love": "Shared spiritual values and intellectual conversations inspire deep bonding.",
            "finance": "Favorable fortune brings long-term wealth growth. Wise investments flourish.",
            "health": "Optimistic mental outlook promotes restorative healing and physical vitality.",
        },
        "bn": {
            "name": "৯ম ভাব (ভাগ্য ও ধর্ম ভাব)",
            "verdict": "ভাগ্যোন্নতি, গুরুকৃপা ও আধ্যাত্মিক শুভফল",
            "summary": "চন্দ্র আজ নবম ভাগ্য ভাবে অবস্থান করছে। ভাগ্য আপনার সহায় হতে পারে, গুরুজনদের আশীর্বাদ লাভ করবেন এবং দীর্ঘমেয়াদী পরিকল্পনায় সাফল্য আসবে।",
            "career": "উচ্চপদস্থ কর্মকর্তাদের সমর্থন পাবেন। নতুন সুযোগের দ্বার উন্মুক্ত হবে।",
            "love": "সম্পর্কে আধ্যাত্মিক প্রশান্তি ও পারস্পরিক শ্রদ্ধা বৃদ্ধি পাবে। শুভ ভ্রমণ হতে পারে।",
            "finance": "ভাগ্যের অনুকূলতায় আর্থিক সমৃদ্ধি ঘটবে। পূর্বে আটকে থাকা অর্থ পেতে পারেন।",
            "health": "মন শান্ত ও আনন্দিত থাকবে; স্বাস্থ্য সবল ও ইতিবাচক থাকবে।",
        },
        "hi": {
            "name": "नवम भाव (भाग्य एवं धर्म)",
            "verdict": "भाग्योदय और आध्यात्मिक उन्नति",
            "summary": "चंद्रमा नवम भाव में गोचर कर रहा है, जिससे भाग्य का साथ मिल सकता है। धार्मिक और मांगलिक कार्यों में रुचि बढ़ेगी। वरिष्ठों का आशीर्वाद प्राप्त होगा।",
            "career": "कार्यक्षेत्र में प्रतिष्ठा और प्रभाव बढ़ेगा। नई उपलब्धियों के योग बन रहे हैं।",
            "love": "पारस्परिक विश्वास और आत्मीयता में वृद्धि होगी। तीर्थ यात्रा का योग बन सकता है।",
            "finance": "आर्थिक दृष्टि से दिन लाभकारी है। रुके हुए कार्य भाग्यवश पूर्ण होंगे।",
            "health": "स्वास्थ्य उत्तम रहेगा; मन में शांति और संतोष का अनुभव होगा।",
        },
    },
    10: {
        "en": {
            "name": "10th House (Karma Bhava - Auspicious)",
            "verdict": "Career Triumph & Authority",
            "summary": "Moon illuminates your 10th house of career and professional status. Superior performance, executive recognition, and authority shine today.",
            "career": "Stellar achievements at work. Superiors notice your dedication and reward excellence.",
            "love": "Partner respects your professional drive. Balanced time together brings mutual pride.",
            "finance": "Strong professional earnings and commercial gains. Strategic decisions pay off.",
            "health": "High stamina, but avoid skipping lunch due to busy executive schedules.",
        },
        "bn": {
            "name": "১০ম ভাব (কর্ম ভাব - অতি শুভ গোচর)",
            "verdict": "কর্মসাফল্য, প্রতিপত্তি ও সম্মান",
            "summary": "চন্দ্র আজ দশম কর্ম ভাবে অবস্থান করছে। কর্মক্ষেত্রে আপনার কর্তৃত্ব ও সম্মান বৃদ্ধি পাবে। ঊর্ধ্বতন কর্তৃপক্ষের সহযোগিতা পাবেন এবং কর্মক্ষেত্রে বড় সাফল্য অর্জিত হবে।",
            "career": "পেশাগত জীবনে দারুণ সম্মান ও পদোন্নতির অনুকূল পরিবেশ তৈরি হবে। নতুন প্রজেক্ট সফল হবে।",
            "love": "আপনার কর্মনিষ্ঠা সঙ্গীকে অনুপ্রাণিত করবে। পরিবারে আপনার মর্যাদা বৃদ্ধি পাবে।",
            "finance": "কাজের সূত্রে আর্থিক লাভ ও সম্মানীয় ইনকাম বৃদ্ধি পাবে। ব্যবসা সম্প্রসারণের সুযোগ।",
            "health": "কাজের চাপে খাওয়া-দাওয়ায় অনিয়ম করবেন না; শারীরিক শক্তি অটুট থাকবে।",
        },
        "hi": {
            "name": "दशम भाव (कर्म एवं यश - अत्यंत शुभ गोचर)",
            "verdict": "कार्यक्षेत्र में सफलता और मान-सम्मान",
            "summary": "चंद्रमा दशम भाव में गोचर कर रहा है। कार्यक्षेत्र में आपके वर्चस्व और सम्मान में वृद्धि होगी। उच्च अधिकारियों का पूर्ण सहयोग प्राप्त होगा।",
            "career": "पदोन्नति और नई जिम्मेदारियां मिलने के प्रबल योग हैं। व्यावसायिक योजनाएं सफल होंगी।",
            "love": "पारिवारिक प्रतिष्ठा में वृद्धि होगी। जीवनसाथी आपकी सफलता पर गर्व करेगा।",
            "finance": "आर्थिक लाभ और व्यापारिक विस्तार के उत्तम अवसर मिलेंगे।",
            "health": "स्वास्थ्य अच्छा रहेगा; कार्यव्यस्तता के बीच भी स्फूर्ति बनी रहेगी।",
        },
    },
    11: {
        "en": {
            "name": "11th House (Labha Bhava - Supreme)",
            "verdict": "Highest Gains, Wealth & Fulfilment",
            "summary": "Moon in the 11th house of gains (Labha) is the supreme transit in classical Vedic astrology. Incoming profits, fulfillment of wishes, and influential networking prevail.",
            "career": "Projects complete successfully with outstanding applause. Great day for team bonuses.",
            "love": "Social circles and romantic friendships bring immense happiness and shared laughter.",
            "finance": "Peak financial inflow. Multiple income channels open and profits exceed projections.",
            "health": "Vibrant vitality and mental cheer; feel revitalized and enthusiastic.",
        },
        "bn": {
            "name": "১১শ ভাব (লাভ ভাব - সর্বশ্রেষ্ঠ শুভ গোচর)",
            "verdict": "সর্বাধিক লাভ, অর্থাগমন ও ইচ্ছা পূরণ",
            "summary": "চন্দ্র আজ একাদশ লাভ ভাবে অবস্থান করছে। বৈদিক জ্যোতিষ অনুযায়ী এটি সর্বশ্রেষ্ঠ শুভ গোচর। মনের ইচ্ছা পূরণ হবে, বন্ধুদের সহায়তা পাবেন এবং আর্থিক মুনাফা তুঙ্গে থাকবে।",
            "career": "প্রকল্পের আশাতীত সাফল্য ও কর্মক্ষেত্রে সবার সাথে সৌহার্দ্যপূর্ণ লাভজনক সম্পর্ক তৈরি হবে।",
            "love": "সামাজিক মেলামেশা ও প্রণয় সম্পর্কের দারুণ সুন্দর সময়। বন্ধুদের মাধ্যমে শুভ যোগাযোগ।",
            "finance": "চমৎকার অর্থপ্রাপ্তি। একাধিক উৎস থেকে অর্থ আসার সম্ভাবনা ও ব্যবসায় বিপুল লাভ।",
            "health": "দেহ ও মন অত্যন্ত প্রফুল্ল থাকবে; শারীরিক সক্ষমতা তুঙ্গে থাকবে।",
        },
        "hi": {
            "name": "एकादश भाव (लाभ एवं आय - सर्वश्रेष्ठ गोचर)",
            "verdict": "प्रचुर धन लाभ और मनोकामना सिद्धि",
            "summary": "चंद्रमा एकादश भाव में गोचर कर रहा है, जो सभी गोचरों में सर्वश्रेष्ठ माना जाता है। सभी इच्छाएं पूर्ण होंगी और आय के नए स्रोत बनेंगे।",
            "career": "व्यापार और नौकरी में अभूतपूर्व सफलता मिलेगी। वरिष्ठों और मित्रों का पूरा सहयोग रहेगा।",
            "love": "सामाजिक और पारिवारिक जीवन में उत्सव जैसा माहौल रहेगा। प्रेम संबंध मजबूत होंगे।",
            "finance": "धन आगमन के प्रबल योग हैं। आर्थिक स्थिति अत्यंत सुदृढ़ होगी।",
            "health": "स्वास्थ्य उत्तम और ऊर्जावान रहेगा; मानसिक प्रसन्नता बनी रहेगी।",
        },
    },
    12: {
        "en": {
            "name": "12th House (Vyaya Bhava)",
            "verdict": "Foreign Ventures, Expenditures & Rest",
            "summary": "Moon transits your 12th house of expenditures, foreign affairs, and subconscious rest. Manage spending prudently, avoid late-night stress, and pursue spiritual reflection.",
            "career": "Good for overseas clients, multinational liaison, and solitary creative writing.",
            "love": "Cherish quiet, intimate moments together away from external distractions.",
            "finance": "Keep a careful watch on expenses; direct funds toward charitable or spiritual deeds.",
            "health": "Prioritize restful sleep and reduce screen exposure before bedtime.",
        },
        "bn": {
            "name": "১২শ ভাব (ব্যয় ও বিদেশ ভাব)",
            "verdict": "ব্যয় নিয়ন্ত্রণ, আত্মবিশ্লেষণ ও আধ্যাত্মিক বিশ্রাম",
            "summary": "চন্দ্র আজ দ্বাদশ ব্যয় ও মোক্ষ ভাবে অবস্থান করছে। দূরপাল্লার যোগাযোগ বা বিদেশ সংক্রান্ত বিষয়ে লাভ হলেও ব্যয়ের দিকে সতর্ক নজর দেওয়া প্রয়োজন। পর্যাপ্ত ঘুম ও বিশ্রাম নিন।",
            "career": "আন্তর্জাতিক ক্লায়েন্ট বা দূরবর্তী কাজের সাথে যুক্তদের জন্য শুভ। শান্তভাবে কাজ করুন।",
            "love": "শান্ত ও নিরিবিলি পরিবেশে সঙ্গীর সাথে সময় কাটান। অপ্রয়োজনীয় ভুল বোঝাবুঝি এড়িয়ে চলুন।",
            "finance": "হঠাৎ বাড়তি ব্যয়ের সম্ভাবনা রয়েছে; বাজেট কঠোরভাবে নিয়ন্ত্রণ করুন এবং সৎকাজে দান করুন।",
            "health": "চোখ ও ঘুমের দিকে নজর দিন; রাতে ঘুমানোর আগে মোবাইল বা স্ক্রিনের ব্যবহার কমান।",
        },
        "hi": {
            "name": "द्वादश भाव (व्यय एवं विदेश भाव)",
            "verdict": "व्यय नियंत्रण और आध्यात्मिक विश्राम",
            "summary": "चंद्रमा द्वादश भाव में गोचर कर रहा है। आज खर्चों पर नियंत्रण रखना आवश्यक है। विदेश या दूरस्थ स्थानों से जुड़े कार्यों में लाभ के संकेत हैं।",
            "career": "गुप्त शत्रुओं से सतर्क रहें। अपने कार्य में एकाग्रता बनाए रखें।",
            "love": "साथी के साथ धैर्य और समझदारी से पेश आएं। शांतिपूर्ण वार्तालाप हितकर रहेगा।",
            "finance": "अचानक खर्चे बढ़ सकते हैं, इसलिए वित्तीय अनुशासन बनाए रखें।",
            "health": "पर्याप्त नींद लें और आंखों की देखभाल करें; योग-ध्यान से मानसिक शांति मिलेगी।",
        },
    },
}

# Base Scores by Transit House (1 to 12)
HOUSE_BASE_SCORES: dict[int, dict[str, int]] = {
    1: {"overall": 76, "career": 78, "love": 72, "finance": 70, "health": 82},
    2: {"overall": 72, "career": 70, "love": 70, "finance": 80, "health": 70},
    3: {"overall": 88, "career": 90, "love": 82, "finance": 86, "health": 88},
    4: {"overall": 66, "career": 68, "love": 70, "finance": 65, "health": 64},
    5: {"overall": 72, "career": 74, "love": 80, "finance": 70, "health": 72},
    6: {"overall": 86, "career": 88, "love": 76, "finance": 85, "health": 86},
    7: {"overall": 85, "career": 82, "love": 92, "finance": 80, "health": 84},
    8: {"overall": 58, "career": 60, "love": 56, "finance": 52, "health": 55},
    9: {"overall": 73, "career": 74, "love": 74, "finance": 76, "health": 74},
    10: {"overall": 92, "career": 96, "love": 82, "finance": 90, "health": 88},
    11: {"overall": 96, "career": 94, "love": 90, "finance": 98, "health": 92},
    12: {"overall": 62, "career": 66, "love": 62, "finance": 54, "health": 60},
}

# The Moon is neither strong nor weak here (Chandra Bala: 1, 3, 6, 7, 10 and 11 are good, 4, 8 and 12 are not).
MODERATE_MOON_HOUSES = (2, 5, 9)
MODERATE_MOON_NOTE: dict[str, str] = {
    "en": " The Moon's strength is moderate in this house, so weigh big decisions with care.",
    "bn": " এই ঘরে চন্দ্রবল মধ্যম, তাই বড় সিদ্ধান্ত ভেবেচিন্তে নিন।",
    "hi": " इस भाव में चंद्रबल मध्यम रहता है, इसलिए बड़े फ़ैसले सोच-समझकर लें।",
}


def _calculate_julian_day(date_obj: datetime, hour_utc: float) -> float:
    """Computes exact Julian Day using NASA JPL ephemeris."""
    return float(swe.julday(date_obj.year, date_obj.month, date_obj.day, hour_utc))


# -----------------------------------------------------------------------------
# Classical Vedic Horas, Disha Shoola, Gochar Vedha & Planetary Data
# -----------------------------------------------------------------------------
CHALDEAN_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]

HORA_PLANETS_DATA: dict[str, dict[str, Any]] = {
    "Sun": {
        "planet_bn": "সূর্য", "planet_hi": "सूर्य", "planet_sa": "Surya",
        "category": "Tejaswi / Shubh", "category_bn": "তেজস্বী / শুভ", "category_hi": "तेजस्वी / शुभ",
        "is_auspicious": True,
        "verdict": "Leadership & Administration",
        "verdict_bn": "নেতৃত্ব ও প্রশাসনিক সাফল্য",
        "verdict_hi": "नेतृत्व और प्रशासनिक सफलता",
        "best_activities": "Meeting superiors, government paperwork, high-level planning, leadership initiatives.",
        "best_activities_bn": "ঊর্ধ্বতন কর্তৃপক্ষের সাথে সাক্ষাৎ, সরকারি কাগজপত্র জমা, নতুন দায়িত্ব গ্রহণ ও নেতৃত্বদান।",
        "best_activities_hi": "वरिष्ठ अधिकारियों से भेंट, सरकारी कार्य, नई जिम्मेदारियां और प्रशासनिक योजनाएं।",
    },
    "Venus": {
        "planet_bn": "শুক্র", "planet_hi": "शुक्र", "planet_sa": "Shukra",
        "category": "Amrit / Supreme", "category_bn": "অমৃত / অতীব শুভ", "category_hi": "अमृत / अत्यंत शुभ",
        "is_auspicious": True,
        "verdict": "Arts, Romance & Prosperity",
        "verdict_bn": "শিল্প, প্রণয় ও সমৃদ্ধি",
        "verdict_hi": "कला, प्रेम और समृद्धि",
        "best_activities": "Creative arts, purchasing luxury items, jewellery, romance, music, beauty treatments.",
        "best_activities_bn": "শিল্পচর্চা, নতুন পোশাক বা অলংকার ক্রয়, প্রণয় নিবেদন, রূপচর্চা ও সামাজিক আনন্দানুষ্ঠান।",
        "best_activities_hi": "कला, आभूषण और नए वस्त्र क्रय, सौंदर्य प्रसाधन और प्रेम प्रसंग।",
    },
    "Mercury": {
        "planet_bn": "বুধ", "planet_hi": "बुध", "planet_sa": "Budha",
        "category": "Shubh / Chara", "category_bn": "শুভ / চলমান", "category_hi": "शुभ / गतिशील",
        "is_auspicious": True,
        "verdict": "Commerce, Media & Learning",
        "verdict_bn": "বাণিজ্য, হিসেব-নিকাশ ও বিদ্যাচর্চা",
        "verdict_hi": "व्यापार, संचार और विद्या",
        "best_activities": "Signing contracts, accounting, trading, writing, marketing, studying, tech tasks.",
        "best_activities_bn": "ব্যবসা-বাণিজ্য, হিসাবরক্ষণ, চুক্তিপত্র স্বাক্ষর, লেখালেখি, শেয়ার বা ব্যাংকিং লেনদেন।",
        "best_activities_hi": "व्यापारिक लेन-देन, अनुबंध हस्ताक्षर, लेखन, अध्ययन और संचार।",
    },
    "Moon": {
        "planet_bn": "চন্দ্র", "planet_hi": "चन्द्र", "planet_sa": "Chandra",
        "category": "Chara / Shubh", "category_bn": "চল / শুভ", "category_hi": "गतिशील / शुभ",
        "is_auspicious": True,
        "verdict": "Peace, Travel & Domestic Joy",
        "verdict_bn": "ভ্রমণ, মানসিক শান্তি ও গৃহসুখ",
        "verdict_hi": "यात्रा, मानसिक शांति और गृहसुख",
        "best_activities": "Short journeys, meeting family, water-related trade, gardening, peace meditation.",
        "best_activities_bn": "স্বল্প দূরত্বের ভ্রমণ, পরিবারের সাথে সময় কাটানো, খাদ্য ও জল সংক্রান্ত ব্যবসা, মনের প্রশান্তি।",
        "best_activities_hi": "यात्रा, पारिवारिक मिलन, जल-संबंधित व्यापार और ध्यान।",
    },
    "Saturn": {
        "planet_bn": "শনি", "planet_hi": "शनि", "planet_sa": "Shani",
        "category": "Manda / Kaal", "category_bn": "মন্থর / সতর্ক হোরা", "category_hi": "मंद / सावधानी",
        "is_auspicious": False,
        "verdict": "Discipline, Labor & Deep Focus",
        "verdict_bn": "কঠিন শ্রম, গবেষণা ও সংযম",
        "verdict_hi": "कठिन श्रम, शोध और अनुशासन",
        "best_activities": "Deep technical research, routine repair, agricultural work, meditation, discipline. Avoid starting celebratory events.",
        "best_activities_bn": "গবেষণা, বকেয়া কাজ শেষ করা, কৃষিকাজ, মাটির কাজ ও ধ্যান। নতুন মাঙ্গলিক কাজ পরিহার্য।",
        "best_activities_hi": "गहन तकनीकी कार्य, मरम्मत, कृषि और ध्यान। मांगलिक कार्यों से बचें।",
    },
    "Jupiter": {
        "planet_bn": "বৃহস্পতি", "planet_hi": "गुरु", "planet_sa": "Brihaspati",
        "category": "Amrit / Supreme", "category_bn": "অমৃত / পরম শুভ", "category_hi": "अमृत / सर्वोत्तम",
        "is_auspicious": True,
        "verdict": "Wisdom, Finance & Dharma",
        "verdict_bn": "জ্ঞানচর্চা, আধ্যাত্মিকতা ও ধনলাভ",
        "verdict_hi": "ज्ञान, अध्यात्म और धन लाभ",
        "best_activities": "Starting auspicious ventures, higher education, banking investments, religious ceremonies, meeting mentors.",
        "best_activities_bn": "যেকোনো নতুন কাজের সূচনা, গুরুকৃপা লাভ, বড় আর্থিক বিনিয়োগ, পুজো-অর্চনা ও শিক্ষা।",
        "best_activities_hi": "नए शुभ कार्य, धार्मिक अनुष्ठान, निवेश और गुरुओं से मार्गदर्शन।",
    },
    "Mars": {
        "planet_bn": "মঙ্গল", "planet_hi": "मंगल", "planet_sa": "Mangala",
        "category": "Ugra / Teekshna", "category_bn": "উগ্র / শৌর্য হোরা", "category_hi": "उग्र / साहसिक",
        "is_auspicious": False,
        "verdict": "Courage, Sports & Technical Execution",
        "verdict_bn": "সাহস, খেলাধুলা ও যান্ত্রিক কাজ",
        "verdict_hi": "साहस, खेलकूद और तकनीकी कार्य",
        "best_activities": "Sports competition, police/military tasks, surgery, legal debates, heavy engineering. Avoid calm negotiations.",
        "best_activities_bn": "খেলাধুলা, প্রতিযোগিতামূলক পরীক্ষা, জমিজমা সংক্রান্ত সমীক্ষা ও প্রযুক্তিগত কাজ। বিতর্ক এড়িয়ে চলুন।",
        "best_activities_hi": "प्रतियोगिता, भूमि कार्य, शल्य चिकित्सा और तकनीकी कार्य। विवाद से बचें।",
    },
}

DISHA_SHOOLA_DATA: dict[str, dict[str, str]] = {
    "Sunday": {
        "dir": "West", "dir_bn": "পশ্চিম", "dir_hi": "पश्चिम",
        "remedy": "Consume pan (betel leaf) or sesame seeds before journey.",
        "remedy_bn": "যাত্রার পূর্বে পান বা সাদা তিল মুখে দিয়ে যাত্রা শুভ।",
        "remedy_hi": "यात्रा से पूर्व पान या तिल खाकर निकलें।",
    },
    "Monday": {
        "dir": "East", "dir_bn": "পূর্ব", "dir_hi": "पूर्व",
        "remedy": "Look into a mirror (darpan) before journey.",
        "remedy_bn": "যাত্রার পূর্বে আয়নায় নিজের মুখ দর্শন করে যাত্রা করুন।",
        "remedy_hi": "यात्रा से पूर्व दर्पण देखकर निकलें।",
    },
    "Tuesday": {
        "dir": "North", "dir_bn": "উত্তর", "dir_hi": "उत्तर",
        "remedy": "Consume jaggery or coriander seeds before journey.",
        "remedy_bn": "যাত্রার পূর্বে গুড় বা ধনে মুখে দেওয়া কল্যাণকর।",
        "remedy_hi": "यात्रा से पूर्व थोड़ा गुड़ या धनिया खाकर निकलें।",
    },
    "Wednesday": {
        "dir": "North", "dir_bn": "উত্তর", "dir_hi": "उत्तर",
        "remedy": "Consume green coriander or sesame seeds.",
        "remedy_bn": "যাত্রার পূর্বে ধনে বা তিল গ্রহণ করা শুভ।",
        "remedy_hi": "यात्रा से पूर्व धनिया या तिल ग्रहण करें।",
    },
    "Thursday": {
        "dir": "South", "dir_bn": "দক্ষিণ", "dir_hi": "दक्षिण",
        "remedy": "Consume fresh curd or cumin seeds.",
        "remedy_bn": "যাত্রার পূর্বে খাঁটি দই বা সামান্য জিরা মুখে দেওয়া বিধেয়।",
        "remedy_hi": "यात्रा से पूर्व दही या जीरा खाकर निकलें।",
    },
    "Friday": {
        "dir": "West", "dir_bn": "পশ্চিম", "dir_hi": "पश्चिम",
        "remedy": "Consume barley or mustard seeds before journey.",
        "remedy_bn": "যাত্রার পূর্বে যব বা সাদা সর্ষে মুখে দিয়ে যাত্রা করুন।",
        "remedy_hi": "यात्रा से पूर्व जौ या सरसों खाकर निकलें।",
    },
    "Saturday": {
        "dir": "East", "dir_bn": "পূর্ব", "dir_hi": "पूर्व",
        "remedy": "Consume ginger or black urad grains before journey.",
        "remedy_bn": "যাত্রার পূর্বে সামান্য আদা বা কালো বিউলি ডাল মুখে দেওয়া শুভ।",
        "remedy_hi": "यात्रा से पूर्व अदरक या उड़द खाकर निकलें।",
    },
}

RASHI_CLASSICAL_EXTRAS: list[dict[str, Any]] = [
    {
        "sign_idx": 0,
        "beej_mantra": "ॐ ক্রাং ক্রীং ক্রৌং সঃ ভৌমায় নমঃ",
        "beej_mantra_hi": "ॐ क्रां क्रीं क्रौं सः भौमाय नमः",
        "beej_mantra_en": "Om Kraam Kreem Kroum Sah Bhaumaya Namah",
        "charity_en": "Donate red lentils (masoor dal), copper vessels, or red cloth to needy.",
        "charity_bn": "লাল মসুর ডাল, তামার পাত্র বা লাল বস্ত্র অভাবী মানুষকে দান করুন।",
        "charity_hi": "लाल मसूर दाल, तांबे का बर्तन या लाल वस्त्र दान करें।",
        "favorable_rashis": ["Leo", "Sagittarius", "Cancer"],
        "favorable_rashis_bn": ["সিংহ", "ধনু", "কর্কট"],
    },
    {
        "sign_idx": 1,
        "beej_mantra": "ॐ দ্রাং দ্রীং দ্রৌং সঃ শুক্রায় নমঃ",
        "beej_mantra_hi": "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः",
        "beej_mantra_en": "Om Draam Dreem Droum Sah Shukraya Namah",
        "charity_en": "Donate white rice, sugar, curd, milk or perfumed items.",
        "charity_bn": "সুগন্ধি আতর, চাল, চিনি, দুধ বা সাদা মিষ্টান্ন দান করুন।",
        "charity_hi": "चावल, चीनी, दूध, दही या इत्र दान करें।",
        "favorable_rashis": ["Virgo", "Capricorn", "Libra"],
        "favorable_rashis_bn": ["কন্যা", "মকর", "তুলা"],
    },
    {
        "sign_idx": 2,
        "beej_mantra": "ॐ ব্রাং ব্রীং ব্রৌং সঃ বুধায় নমঃ",
        "beej_mantra_hi": "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः",
        "beej_mantra_en": "Om Braam Breem Broum Sah Budhaya Namah",
        "charity_en": "Donate green moong dal, educational books, or green vegetables to cows.",
        "charity_bn": "সবুজ মুগ ডাল, ছাত্রছাত্রীদের বই বা গোরুকে সবুজ ঘাস/শাকসবজি দান।",
        "charity_hi": "हरी मूंग दाल, पुस्तकें या गाय को हरा चारा खिलाएं।",
        "favorable_rashis": ["Libra", "Aquarius", "Aries"],
        "favorable_rashis_bn": ["তুলা", "কুম্ভ", "মেষ"],
    },
    {
        "sign_idx": 3,
        "beej_mantra": "ॐ শ্রাং শ্রীং শ্রৌং সঃ চন্দ্রায় নমঃ",
        "beej_mantra_hi": "ॐ श्रां श्रीं श्रौं सः चन्द्राय नमः",
        "beej_mantra_en": "Om Shraam Shreem Shroum Sah Chandraya Namah",
        "charity_en": "Donate milk, silver, rice, white flowers, or drinking water facility.",
        "charity_bn": "দুধ, রূপা, চাল, সাদা ফুল অথবা তৃষ্ণার্তকে সুপেয় জল দান।",
        "charity_hi": "दूध, चांदी, चावल, सफेद फूल या जल सेवा करें।",
        "favorable_rashis": ["Scorpio", "Pisces", "Taurus"],
        "favorable_rashis_bn": ["বৃশ্চিক", "মীন", "বৃষ"],
    },
    {
        "sign_idx": 4,
        "beej_mantra": "ॐ হ্রাং হ্রীং হ্রৌং সঃ সূর্যায় নমঃ",
        "beej_mantra_hi": "ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः",
        "beej_mantra_en": "Om Hraam Hreem Hroum Sah Suryaya Namah",
        "charity_en": "Offer water to the rising Sun; donate wheat, jaggery, or ruby red items.",
        "charity_bn": "উদীয়মান সূর্যকে তামার ঘটিতে অর্ঘ্য প্রদান; গম, গুড় বা কেশর দান করুন।",
        "charity_hi": "सूर्य को अर्घ्य दें; गेहूं, गुड़ या तांबे का दान करें।",
        "favorable_rashis": ["Aries", "Sagittarius", "Gemini"],
        "favorable_rashis_bn": ["মেষ", "ধনু", "মিথুন"],
    },
    {
        "sign_idx": 5,
        "beej_mantra": "ॐ বুং বুধায় নমঃ",
        "beej_mantra_hi": "ॐ बुं बुधाय नमः",
        "beej_mantra_en": "Om Bum Budhaya Namah",
        "charity_en": "Water the Tulsi plant; donate green apparel, notebooks, or pens.",
        "charity_bn": "তুলসী গাছে জল সিঞ্চন; সবুজ বস্ত্র, খাতা বা কলম অভাবী পড়ুয়াকে দান।",
        "charity_hi": "तुलसी में जल दें; हरी वस्तुएं, स्टेशनरी या किताबें दान करें।",
        "favorable_rashis": ["Taurus", "Capricorn", "Cancer"],
        "favorable_rashis_bn": ["বৃষ", "মকর", "কর্কট"],
    },
    {
        "sign_idx": 6,
        "beej_mantra": "ॐ শুং শুক্রায় নমঃ",
        "beej_mantra_hi": "ॐ शुं शुक्राय नमः",
        "beej_mantra_en": "Om Shum Shukraya Namah",
        "charity_en": "Donate white silks, sandalwood, cosmetics, or sweets made of khoya.",
        "charity_bn": "সাদা রেশমি বস্ত্র, চন্দন, সুগন্ধি বা ক্ষীরের মিষ্টি দান করুন।",
        "charity_hi": "सफेद रेशमी वस्त्र, चंदन, सौंदर्य सामग्री या खीर दान करें।",
        "favorable_rashis": ["Gemini", "Aquarius", "Leo"],
        "favorable_rashis_bn": ["মিথুন", "কুম্ভ", "সিংহ"],
    },
    {
        "sign_idx": 7,
        "beej_mantra": "ॐ ভৌং ভৌমায় নমঃ",
        "beej_mantra_hi": "ॐ भौं भौमाय नमः",
        "beej_mantra_en": "Om Bhoum Bhaumaya Namah",
        "charity_en": "Recite Hanuman Chalisa; donate jaggery, sweets, or red coral items.",
        "charity_bn": "হনুমান চালিসা পাঠ; লাল মিষ্টি, গুড় বা রক্তচন্দন দান করুন।",
        "charity_hi": "हनुमान चालीसा पाठ करें; लाल मिठाई, गुड़ या सिंदूर दान करें।",
        "favorable_rashis": ["Cancer", "Pisces", "Virgo"],
        "favorable_rashis_bn": ["কর্কট", "মীন", "কন্যা"],
    },
    {
        "sign_idx": 8,
        "beej_mantra": "ॐ গ্রাং গ্রীং গ্রৌং সঃ গুরবে নমঃ",
        "beej_mantra_hi": "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः",
        "beej_mantra_en": "Om Graam Greem Groum Sah Gurave Namah",
        "charity_en": "Donate chana dal, yellow bananas, turmeric, or spiritual scriptures.",
        "charity_bn": "ছোলার ডাল, পাকা কলা, হলুদ গুঁড়ো বা ধর্মীয় গ্রন্থ দান করুন।",
        "charity_hi": "चने की दाल, पीले केले, हल्दी या धार्मिक ग्रंथ दान करें।",
        "favorable_rashis": ["Aries", "Leo", "Libra"],
        "favorable_rashis_bn": ["মেষ", "সিংহ", "তুলা"],
    },
    {
        "sign_idx": 9,
        "beej_mantra": "ॐ প্রাং প্রীং প্রৌং সঃ শনৈশ্চরায় নমঃ",
        "beej_mantra_hi": "ॐ प्रां प्रीं प्रौं सः शनैश्चराय नमः",
        "beej_mantra_en": "Om Praam Preem Proum Sah Shanaishcharaya Namah",
        "charity_en": "Donate sesame oil, black umbrella, leather shoes, or black blankets.",
        "charity_bn": "তিল তেল, কালো ছাতা, চামড়ার জুতো বা কালো কম্বল দরিদ্রকে দান।",
        "charity_hi": "तिल का तेल, काला छाता, जूते या काला कंबल दान करें।",
        "favorable_rashis": ["Taurus", "Virgo", "Scorpio"],
        "favorable_rashis_bn": ["বৃষ", "কন্যা", "বৃশ্চিক"],
    },
    {
        "sign_idx": 10,
        "beej_mantra": "ॐ শং শনৈশ্চরায় নমঃ",
        "beej_mantra_hi": "ॐ शं शनैश्चराय नमः",
        "beej_mantra_en": "Om Sham Shanaishcharaya Namah",
        "charity_en": "Light a mustard oil lamp under Peepal tree; serve visually impaired elders.",
        "charity_bn": "অশ্বত্থ তলায় সর্ষের তেলের প্রদীপ প্রজ্জ্বলন ও প্রবীণ/অসহায় মানুষকে সেবা।",
        "charity_hi": "पीपल के नीचे सरसों के तेल का दीपक जलाएं; असहायों की सेवा करें।",
        "favorable_rashis": ["Gemini", "Libra", "Sagittarius"],
        "favorable_rashis_bn": ["মিথুন", "তুলা", "ধনু"],
    },
    {
        "sign_idx": 11,
        "beej_mantra": "ॐ বৃহস্পতয়ে নমঃ",
        "beej_mantra_hi": "ॐ बृहस्पतये नमः",
        "beej_mantra_en": "Om Brihaspataye Namah",
        "charity_en": "Feed cows yellow fruits; donate saffron sweets, books, or yellow cloth.",
        "charity_bn": "গোরুকে পাকা কলা খাওয়ান; কেশর মিষ্টান্ন, পুজোসামগ্রী বা হলুদ কাপড় দান।",
        "charity_hi": "गाय को केले खिलाएं; केसरिया मिठाई या पीले वस्त्र दान करें।",
        "favorable_rashis": ["Cancer", "Scorpio", "Capricorn"],
        "favorable_rashis_bn": ["কর্কট", "বৃশ্চিক", "মকর"],
    },
]

# Classical Gochar Vedha Pairs for Moon's Auspicious Houses (Phaladeepika ch. 26)
MOON_VEDHA_PAIRS: dict[int, int] = dict(GOCHAR_VEDHA["Moon"])


def _fmt_time_str(h_float: float) -> str:
    """Formats float hour (0-24) into standard 12-hour AM/PM string rounded to nearest minute."""
    total_mins = int(round((h_float % 24.0) * 60.0)) % 1440
    h_int = total_mins // 60
    m_int = total_mins % 60
    period = "AM" if h_int < 12 else "PM"
    disp_h = h_int if h_int <= 12 else h_int - 12
    if disp_h == 0:
        disp_h = 12
    return f"{disp_h:02d}:{m_int:02d} {period}"


def _calculate_24_horas(
    sunrise_h: float,
    sunset_h: float,
    next_sunrise_h: float,
    vara_lord: str,
) -> list[HoraItem]:
    """Calculates all 24 planetary horas starting from local sunrise."""
    day_span = (sunset_h - sunrise_h) if sunset_h > sunrise_h else (sunset_h + 24.0 - sunrise_h)
    day_dur = day_span / 12.0

    night_span = (next_sunrise_h - sunset_h) if next_sunrise_h > sunset_h else (next_sunrise_h + 24.0 - sunset_h)
    night_dur = night_span / 12.0

    try:
        start_idx = CHALDEAN_ORDER.index(vara_lord)
    except ValueError:
        start_idx = 3  # default Sun

    horas: list[HoraItem] = []

    # 12 Daytime Horas
    for i in range(12):
        s_time = (sunrise_h + i * day_dur) % 24.0
        e_time = (sunrise_h + (i + 1) * day_dur) % 24.0
        p_name = CHALDEAN_ORDER[(start_idx + i) % 7]
        p_meta = HORA_PLANETS_DATA.get(p_name, HORA_PLANETS_DATA["Sun"])

        horas.append(
            HoraItem(
                hora_index=i + 1,
                hora_number=i + 1,
                is_day=True,
                start_time=_fmt_time_str(s_time),
                end_time=_fmt_time_str(e_time),
                planet=p_name,
                planet_bn=p_meta["planet_bn"],
                planet_hi=p_meta["planet_hi"],
                planet_sa=p_meta["planet_sa"],
                is_auspicious=p_meta["is_auspicious"],
                category=p_meta["category"],
                category_bn=p_meta["category_bn"],
                category_hi=p_meta["category_hi"],
                verdict=p_meta["verdict"],
                verdict_bn=p_meta["verdict_bn"],
                verdict_hi=p_meta["verdict_hi"],
                best_activities=p_meta["best_activities"],
                best_activities_bn=p_meta["best_activities_bn"],
                best_activities_hi=p_meta["best_activities_hi"],
            )
        )

    # 12 Nighttime Horas
    for j in range(12):
        total_idx = 12 + j
        s_time = (sunset_h + j * night_dur) % 24.0
        e_time = (sunset_h + (j + 1) * night_dur) % 24.0
        p_name = CHALDEAN_ORDER[(start_idx + total_idx) % 7]
        p_meta = HORA_PLANETS_DATA.get(p_name, HORA_PLANETS_DATA["Sun"])

        horas.append(
            HoraItem(
                hora_index=total_idx + 1,
                hora_number=j + 1,
                is_day=False,
                start_time=_fmt_time_str(s_time),
                end_time=_fmt_time_str(e_time),
                planet=p_name,
                planet_bn=p_meta["planet_bn"],
                planet_hi=p_meta["planet_hi"],
                planet_sa=p_meta["planet_sa"],
                is_auspicious=p_meta["is_auspicious"],
                category=p_meta["category"],
                category_bn=p_meta["category_bn"],
                category_hi=p_meta["category_hi"],
                verdict=p_meta["verdict"],
                verdict_bn=p_meta["verdict_bn"],
                verdict_hi=p_meta["verdict_hi"],
                best_activities=p_meta["best_activities"],
                best_activities_bn=p_meta["best_activities_bn"],
                best_activities_hi=p_meta["best_activities_hi"],
            )
        )

    return horas


PLANET_DISPLAY_NAMES: dict[str, dict[str, str]] = {
    "Sun": {"bn": "সূর্য", "hi": "सूर्य", "sa": "Surya"},
    "Moon": {"bn": "চন্দ্র", "hi": "चन्द्र", "sa": "Chandra"},
    "Mars": {"bn": "মঙ্গল", "hi": "मंगल", "sa": "Mangala"},
    "Mercury": {"bn": "বুধ", "hi": "बुध", "sa": "Budha"},
    "Jupiter": {"bn": "বৃহস্পতি", "hi": "गुरु", "sa": "Brihaspati"},
    "Venus": {"bn": "শুক্র", "hi": "शुक्र", "sa": "Shukra"},
    "Saturn": {"bn": "শনি", "hi": "शनि", "sa": "Shani"},
    "Rahu": {"bn": "রাহু", "hi": "राहु", "sa": "Rahu"},
    "Ketu": {"bn": "কেতু", "hi": "केतु", "sa": "Ketu"},
}



# -----------------------------------------------------------------------------
# Vedic Choghadiya Data & Calculation (Amrit, Shubh, Labh, Char, Rog, Kaal, Udveg)
# -----------------------------------------------------------------------------
CHOGHADIYA_METADATA: dict[str, dict[str, Any]] = {
    "Amrit": {
        "bn": "অমৃত", "hi": "अमृत", "ruler": "Moon", "status": "auspicious",
        "guidance_en": "Supreme nectar muhurat. Highly auspicious for starting major ventures, signing agreements, ceremonies, and travel.",
        "guidance_bn": "অমৃত মুহূর্ত। নতুন কার্যারম্ভ, গৃহপ্রবেশ, চুক্তি স্বাক্ষর ও শুভ কাজের জন্য সর্বোত্তম।",
        "guidance_hi": "अमृत मुहूर्त। सभी प्रकार के शुभ कार्य, नवीन उद्यम, यात्रा और समझौते के लिए सर्वोत्तम।",
    },
    "Shubh": {
        "bn": "শুভ", "hi": "शुभ", "ruler": "Jupiter", "status": "auspicious",
        "guidance_en": "Highly propitious period ruled by Guru. Favorable for education, religious rites, investments, and medical healing.",
        "guidance_bn": "শুভ মুহূর্ত। বৃহস্পতির প্রভাবে পুজো-অর্চনা, বিদ্যালাভ, নতুন বিনিয়োগ ও মাঙ্গলিক অনুষ্ঠানের জন্য প্রশস্ত।",
        "guidance_hi": "शुभ मुहूर्त। धार्मिक अनुष्ठान, शिक्षा, नवीन निवेश और मांगलिक कार्यों हेतु अत्यंत अनुकूल।",
    },
    "Labh": {
        "bn": "লাভ", "hi": "लाभ", "ruler": "Mercury", "status": "auspicious",
        "guidance_en": "Dynamic wealth & commercial window ruled by Budha. Ideal for business, trading, tech, and negotiation.",
        "guidance_bn": "লাভ মুহূর্ত। বুধের কৃপায় ব্যবসা-বাণিজ্য, শেয়ার লেনদেন, নতুন চুক্তি ও আর্থিক লাভের জন্য শ্রেষ্ঠ।",
        "guidance_hi": "लाभ मुहूर्त। व्यापार, नए वित्तीय अनुबंध, संचार और लाभ प्राप्ति हेतु श्रेष्ठ समय।",
    },
    "Char": {
        "bn": "চল", "hi": "चर", "ruler": "Venus", "status": "auspicious",
        "guidance_en": "Movable/dynamic period ruled by Shukra. Favorable for journeys, vehicle purchases, arts, and dynamic movements.",
        "guidance_bn": "চল মুহূর্ত। শুক্রের অধীন। যাত্রা, গাড়ি কেনা, স্থান পরিবর্তন, শিল্পচর্চা ও সক্রিয় কাজের জন্য শুভ।",
        "guidance_hi": "चर मुहूर्त। यात्रा, वाहन क्रय, कलात्मक कार्य और गतिशील गतिविधियों के लिए शुभ।",
    },
    "Rog": {
        "bn": "রোগ", "hi": "रोग", "ruler": "Mars", "status": "inauspicious",
        "guidance_en": "Adverse window ruled by Mars. Avoid beginning treatment or celebrating; suitable only for fierce/technical tasks.",
        "guidance_bn": "রোগ মুহূর্ত। মঙ্গলের প্রভাব। নতুন চিকিৎসা বা মাঙ্গলিক কাজ পরিহার করুন। শত্রু দমন বা শ্রমসাধ্য কাজ চলে।",
        "guidance_hi": "रोग मुहूर्त। मांगलिक कार्यों व नए उपचार से बचें। केवल साहसिक व तकनीकी कार्यों हेतु उपयुक्त।",
    },
    "Kaal": {
        "bn": "কাল", "hi": "काल", "ruler": "Saturn", "status": "inauspicious",
        "guidance_en": "Strict/obstructive period ruled by Saturn. Delay important meetings, loans, and celebrations. Keep a low profile.",
        "guidance_bn": "কাল মুহূর্ত। শনির প্রভাব। ঋণ গ্রহণ, বড় চুক্তি বা শুভ উৎসব স্থগিত রাখা বিধেয়। সংযম পালন করুন।",
        "guidance_hi": "काल मुहूर्त। शनि की कठोर ऊर्जा। महत्वपूर्ण बैठकें और वित्तीय निर्णय टालें।",
    },
    "Udveg": {
        "bn": "উদ্বেগ", "hi": "उद्वेग", "ruler": "Sun", "status": "inauspicious",
        "guidance_en": "Agitated/tense window ruled by Sun. Avoid government disputes, confrontations, and stressful commitments.",
        "guidance_bn": "উদ্বেগ মুহূর্ত। রবির উগ্রতা। সরকারি বিরোধ, বিবাদ বা মানসিক চাপ তৈরি করে এমন বিষয় এড়িয়ে চলুন।",
        "guidance_hi": "उद्वेग मुहूर्त। कलह और विवाद से दूर रहें। शांति बनाए रखें और तनावपूर्ण कार्य टालें।",
    },
}

CHOGHADIYA_DAY_SEQS: list[list[str]] = [
    ["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg"],         # Sunday
    ["Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit"],         # Monday
    ["Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"],           # Tuesday
    ["Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh"],         # Wednesday
    ["Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh"],         # Thursday
    ["Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char"],           # Friday
    ["Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal"],         # Saturday
]

CHOGHADIYA_NIGHT_SEQS: list[list[str]] = [
    ["Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh"],         # Sunday night
    ["Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char"],         # Monday night
    ["Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal"],         # Tuesday night
    ["Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg"],         # Wednesday night
    ["Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit"],         # Thursday night
    ["Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog"],           # Friday night
    ["Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh"],         # Saturday night
]


def _calculate_16_choghadiya(
    sunrise_h: float,
    sunset_h: float,
    next_sunrise_h: float,
    vara_idx: int,
    lang: Lang,
) -> list[ChoghadiyaItem]:
    """Computes all 16 Vedic Choghadiyas (8 Day + 8 Night) using Vedic Vara index (0=Sun..6=Sat)."""
    items: list[ChoghadiyaItem] = []
    day_span = (sunset_h - sunrise_h) if sunset_h > sunrise_h else (sunset_h + 24.0 - sunrise_h)
    day_span = max(day_span, 1.0)
    day_slot = day_span / 8.0

    day_seq = CHOGHADIYA_DAY_SEQS[vara_idx % 7]
    for i in range(8):
        s_h = (sunrise_h + i * day_slot) % 24.0
        e_h = (sunrise_h + (i + 1) * day_slot) % 24.0
        name_en = day_seq[i]
        meta = CHOGHADIYA_METADATA.get(name_en, {})
        items.append(
            ChoghadiyaItem(
                period_index=i,
                is_day=True,
                name=name_en,
                name_bn=meta.get("bn", name_en),
                name_hi=meta.get("hi", name_en),
                ruler_planet=meta.get("ruler", "Sun"),
                start_time=_fmt_time_str(s_h),
                end_time=_fmt_time_str(e_h),
                status=meta.get("status", "neutral"),
                guidance=meta.get(f"guidance_{lang}", meta.get("guidance_en", "")),
                guidance_bn=meta.get("guidance_bn", ""),
                guidance_hi=meta.get("guidance_hi", ""),
            )
        )

    night_span = (next_sunrise_h - sunset_h) if next_sunrise_h > sunset_h else (next_sunrise_h + 24.0 - sunset_h)
    night_span = max(night_span, 1.0)
    night_slot = night_span / 8.0
    night_seq = CHOGHADIYA_NIGHT_SEQS[vara_idx % 7]
    for j in range(8):
        s_fmt = (sunset_h + j * night_slot) % 24.0
        e_fmt = (sunset_h + (j + 1) * night_slot) % 24.0
        name_en = night_seq[j]
        meta = CHOGHADIYA_METADATA.get(name_en, {})
        items.append(
            ChoghadiyaItem(
                period_index=8 + j,
                is_day=False,
                name=name_en,
                name_bn=meta.get("bn", name_en),
                name_hi=meta.get("hi", name_en),
                ruler_planet=meta.get("ruler", "Sun"),
                start_time=_fmt_time_str(s_fmt),
                end_time=_fmt_time_str(e_fmt),
                status=meta.get("status", "neutral"),
                guidance=meta.get(f"guidance_{lang}", meta.get("guidance_en", "")),
                guidance_bn=meta.get("guidance_bn", ""),
                guidance_hi=meta.get("guidance_hi", ""),
            )
        )
    return items


# -----------------------------------------------------------------------------
# Vedic Panchak Engine (Dhanishta 3rd pada to Revati)
# -----------------------------------------------------------------------------
def _calculate_panchak(moon_lon: float, vara_idx: int, lang: Lang) -> PanchakStatus:
    """Panchak for a Moon position; `vara_idx` (0=Sun..6=Sat) is the weekday on which that Panchak began."""
    is_active = in_panchak(moon_lon)
    if not is_active:
        return PanchakStatus(
            is_panchak=False,
            panchak_type="None",
            panchak_type_bn="পঞ্চক মুক্ত",
            panchak_type_hi="पंचक रहित",
            severity="none",
            description="Moon is free from Panchak dosha. All auspicious sanskars are unobstructed.",
            description_bn="চন্দ্র পঞ্চক মুক্ত। গৃহনির্মাণ, ছাদ ঢালাই ও শুভ কাজ নির্বিঘ্নে সম্পন্ন করা যাবে।",
            description_hi="चन्द्रमा पंचक से मुक्त है। सभी शुभ कार्य और गृह निर्माण निर्बाध रूप से किए जा सकते हैं।",
            prohibited_activities=[],
        )

    panchak_catalog = {
        0: ("Rog Panchak", "রোগ পঞ্চক", "रोग पंचक", "high",
            "Panchak on Sunday induces physical weakness or ailments. Avoid commencing new treatments or starting major physical endeavors.",
            "রবিবার পঞ্চক শারীরিক দুর্বলতা বা রোগ বৃদ্ধি করতে পারে। নতুন চিকিৎসা শুরু করা এড়িয়ে চলুন।",
            "रविवार को पंचक शारीरिक कष्ट दे सकता है। नए उपचार व अत्यधिक श्रम से बचें।",
            {
                "en": "Avoid starting new medical treatments; offer water to Surya.",
                "bn": "নতুন চিকিৎসা বা ভারী শারীরিক পরিশ্রম বর্জন করুন; সূর্যদেবে অর্ঘ্য দিন।",
                "hi": "नए उपचार और अत्यधिक श्रम टालें; सूर्य को जल अर्पित करें।",
            }),
        1: ("Raj Panchak", "রাজ পঞ্চক", "राज पंचक", "low",
            "Panchak on Monday is royal and highly auspicious for state affairs, property acquisition, and careers.",
            "সোমবার পঞ্চক অত্যন্ত শুভ 'রাজ পঞ্চক'। সরকারি কাজ, সম্পত্তি ক্রয় ও পেশাগত সাফল্যের জন্য অনুকূল।",
            "सोमवार को राज पंचक होता है जो संपत्ति व सरकारी कार्यों के लिए बहुत शुभ है।",
            {
                "en": "No major prohibitions; highly favorable for governance and real estate.",
                "bn": "বড় কোনো বাধা নেই; সরকারি ও সম্পত্তি সংক্রান্ত কাজে শুভ।",
                "hi": "कोई बड़ा निषेध नहीं; सरकारी व संपत्ति कार्यों हेतु शुभ।",
            }),
        2: ("Agni Panchak", "অগ্নি পঞ্চক", "अग्नि पंचक", "medium",
            "Panchak on Tuesday carries fire and dispute risks. Strictly avoid electrical work, furnace setup, or heated debates.",
            "মঙ্গলবার অগ্নি পঞ্চক অগ্নিকাণ্ড ও বিবাদের ঝুঁকি বাড়ায়। ইলেকট্রিক্যাল কাজ ও বিতর্ক এড়িয়ে চলুন।",
            "मंगलवार को अग्नि पंचक में आग, औजार और विवादों से दूर रहना चाहिए।",
            {
                "en": "Strictly avoid electrical equipment work, fire installations, or heated confrontations.",
                "bn": "বৈদ্যুতিক কাজ, অগ্নি-সংক্রান্ত যন্ত্রপাতি ও বিবাদ কঠোরভাবে এড়িয়ে চলুন।",
                "hi": "विद्युत कार्य, अग्नि-यंत्र और वाद-विवाद से पूर्णतः बचें।",
            }),
        3: ("Laghu Panchak", "লঘু পঞ্চক", "लघु पंचक", "low",
            "Panchak on Wednesday brings mild effects; routine work proceeds smoothly.",
            "বুধবার লঘু পঞ্চক মৃদু প্রভাব ফেলে; সাধারণ কাজ নির্দ্বিধায় সম্পন্ন করা যায়।",
            "बुधवार को लघु पंचक सामान्य फल देता है।",
            {
                "en": "Avoid financial speculation.",
                "bn": "ঝুঁকিপূর্ণ আর্থিক ফটকা এড়িয়ে চলুন।",
                "hi": "जोखिम भरे वित्तीय सट्टे से बचें।",
            }),
        4: ("Laghu Panchak", "লঘু পঞ্চক", "लघु पंचक", "low",
            "Panchak on Thursday is mild and shielded by Guru's wisdom.",
            "বৃহস্পতিবার লঘু পঞ্চক গুরুর প্রভাবে সুরক্ষিত থাকে।",
            "गुरुवार को लघु पंचक में गुरु कृपा से सुरक्षा रहती है।",
            {
                "en": "Avoid southern direction journeys.",
                "bn": "দক্ষিণ দিকে দূরযাত্রা স্থগিত রাখুন।",
                "hi": "दक्षिण दिशा की यात्रा से बचें।",
            }),
        5: ("Chor Panchak", "চোর পঞ্চক", "चोर पंचक", "medium",
            "Panchak on Friday warns of theft, monetary negligence, and impulsive luxury spending. Avoid starting major travel.",
            "শুক্রবার চোর পঞ্চক আর্থিক ক্ষতি বা চুরির আশঙ্কা বাড়ায়। মূল্যবান জিনিস সামলান ও দক্ষিণমুখী যাত্রা বর্জন করুন।",
            "शुक्रवार को चोर पंचक में धन हानि और चोरी से सावधान रहें। दक्षिण दिशा की यात्रा से बचें।",
            {
                "en": "Avoid travel towards south, unsecured money transactions, or leaving valuables unattended.",
                "bn": "দক্ষিণ যাত্রা, অনিরাপদ নগদ লেনদেন ও মূল্যবান সামগ্রী অসাবধানে রাখা এড়িয়ে চলুন।",
                "hi": "दक्षिण यात्रा, असुरक्षित धन लेनदेन और कीमती वस्तुओं की लापरवाही से बचें।",
            }),
        6: ("Mrityu Panchak", "মৃত্যু পঞ্চক", "मृत्यु पंचक", "high",
            "Panchak on Saturday carries severe obstructive energy. Strictly avoid roof casting, south travel, cot making, or high-risk tasks.",
            "শনিবার মৃত্যু পঞ্চক অত্যন্ত সংবেদনশীল। ছাদ ঢালাই, দক্ষিণ যাত্রা ও ঝুঁকিপূর্ণ সিদ্ধান্ত বর্জন করুন।",
            "शनिवार को मृत्यु पंचक में छत ढलाई, दक्षिण दिशा में यात्रा और जोखिम भरे कार्यों से बचना आवश्यक है।",
            {
                "en": "Strictly prohibit roof casting (chad dhalai), traveling South, making wooden beds/cots, or wood gathering.",
                "bn": "ছাদ ঢালাই, দক্ষিণমুখী যাত্রা, কাঠের খাট তৈরি বা ঝুঁকিপূর্ণ নির্মাণ কাজ সম্পূর্ণ বর্জনীয়।",
                "hi": "छत ढलाई, दक्षिण दिशा की यात्रा, पलंग निर्माण और जोखिम भरे कार्य पूर्णतः वर्जित हैं।",
            }),
    }

    info = panchak_catalog.get(vara_idx % 7, panchak_catalog[3])
    prohibited_local = info[7].get(lang, info[7]["en"])
    return PanchakStatus(
        is_panchak=True,
        panchak_type=info[0],
        panchak_type_bn=info[1],
        panchak_type_hi=info[2],
        severity=info[3],
        description=info[4],
        description_bn=info[5],
        description_hi=info[6],
        prohibited_activities=[prohibited_local],
    )


# -----------------------------------------------------------------------------
# Real-Time Planetary Drishti & Transit Yoga Matrix
# -----------------------------------------------------------------------------
def _calculate_planetary_drishti(
    planet_longitudes: dict[str, float],
    moon_sign_idx: int,
    moon_deg_in_sign: float,
    lang: Lang,
) -> list[PlanetaryDrishtiItem]:
    """Calculates classical Parashari aspects and transit conjunction yogas onto the Transit Moon."""
    drishtis: list[PlanetaryDrishtiItem] = []
    moon_total_lon = moon_sign_idx * 30.0 + moon_deg_in_sign

    # 1. Gajakesari Yoga Gochar (Jupiter in Kendra from Moon: 1st, 4th, 7th, 10th)
    if "Jupiter" in planet_longitudes:
        jup_lon = planet_longitudes["Jupiter"]
        jup_sign = int(jup_lon / 30.0) % 12
        house_diff = ((jup_sign - moon_sign_idx) % 12) + 1
        if house_diff in [1, 4, 7, 10]:
            drishtis.append(
                PlanetaryDrishtiItem(
                    aspecting_planet="Jupiter",
                    aspect_type=f"Kendra Sambandha ({_nth(house_diff, 'en')} House)",
                    yoga_name="Gajakesari Gochar Yoga",
                    yoga_name_bn="গজকেশরী গোচর যোগ",
                    yoga_name_hi="गजकेसरी गोचर योग",
                    is_positive=True,
                    impact="Gajakesari Gochar active! Bestows exceptional mental clarity, mentor blessings, diplomatic triumph, and financial stability today.",
                    impact_bn="গজকেশরী গোচর সক্রিয়! মানসিক স্থৈর্য, গুরুর আশীর্বাদ, কর্মে পদোন্নতি ও আর্থিক সুরক্ষার মহা শুভ যোগ।",
                    impact_hi="गजकेसरी गोचर सक्रिय! मानसिक शांति, गुरु का आशीर्वाद, मान-सम्मान और वित्तीय समृद्धि का योग।",
                    classical_remedy="Offer yellow flowers or bananas to Lord Vishnu or Guru.",
                    classical_remedy_bn="ভগবান বিষ্ণু অথবা বৃহস্পতি দেবের উদ্দেশ্যে হলুদ ফুল বা ফল নিবেদন করুন।",
                    classical_remedy_hi="भगवान विष्णु को पीले फूल और फल अर्पित करें।",
                )
            )

    # 2. Chandra-Mangala Gochar (Moon conjunct Mars)
    if "Mars" in planet_longitudes:
        mars_lon = planet_longitudes["Mars"]
        mars_sign = int(mars_lon / 30.0) % 12
        if mars_sign == moon_sign_idx:
            drishtis.append(
                PlanetaryDrishtiItem(
                    aspecting_planet="Mars",
                    aspect_type="Yuti (Conjunction)",
                    yoga_name="Chandra-Mangala Yoga",
                    yoga_name_bn="চন্দ্র-মঙ্গল ধন যোগ",
                    yoga_name_hi="चन्द्र-मंगल धन योग",
                    is_positive=True,
                    impact="Chandra-Mangala Yoga! Supercharges entrepreneurial drive, land deals, and decisive financial courage.",
                    impact_bn="চন্দ্র-মঙ্গল গোচর যোগ! উদ্যম বৃদ্ধি, জমিজমা সংক্রান্ত সিদ্ধান্ত ও আর্থিক লেনদেনে দারুণ আত্মবিশ্বাস পাবেন।",
                    impact_hi="चन्द्र-मंगल योग! अदम्य साहस, भूमि संबंधित लाभ और त्वरित व्यापारिक निर्णयों के लिए फलदायी।",
                    classical_remedy="Chant Hanuman Chalisa and donate jaggery.",
                    classical_remedy_bn="হনুমান চালিসা পাঠ করুন এবং গুড় বা মিষ্টি দান করুন।",
                    classical_remedy_hi="हनुमान चालीसा का पाठ करें और गुड़ का दान करें।",
                )
            )
        elif ((moon_sign_idx - mars_sign) % 12) + 1 in ASPECT_HOUSES["Mars"]:
            drishtis.append(
                PlanetaryDrishtiItem(
                    aspecting_planet="Mars",
                    aspect_type="Special Drishti (4th/7th/8th Aspect)",
                    yoga_name="Mangala Drishti",
                    yoga_name_bn="মঙ্গলের দৃষ্টি প্রভাব",
                    yoga_name_hi="मंगल की दृष्टि प्रभाव",
                    is_positive=False,
                    impact="Mars casts drishti on Moon. Guard against temperamental outbursts, driving haste, or blood pressure fluctuations.",
                    impact_bn="মঙ্গলের দৃষ্টির প্রভাব। রাগ নিয়ন্ত্রণ করুন, গাড়ি সাবধানে চালান এবং তাড়াহুড়ো করে সিদ্ধান্ত নেবেন না।",
                    impact_hi="मंगल की दृष्टि से मन में उत्तेजना रह सकती है। वाहन संभलकर चलाएं और वाद-विवाद से बचें।",
                    classical_remedy="Drink water from a silver cup and avoid arguments.",
                    classical_remedy_bn="রুপোর পাত্রে জল পান করুন এবং বিতর্ক থেকে বিরত থাকুন।",
                    classical_remedy_hi="चांदी के पात्र में जल पिएं और वाद-विवाद से बचें।",
                )
            )

    # 3. Visha Yoga / Saturn Drishti (Moon with or aspected by Saturn)
    if "Saturn" in planet_longitudes:
        sat_lon = planet_longitudes["Saturn"]
        sat_sign = int(sat_lon / 30.0) % 12
        house_diff = ((sat_sign - moon_sign_idx) % 12) + 1
        if house_diff == 1:
            drishtis.append(
                PlanetaryDrishtiItem(
                    aspecting_planet="Saturn",
                    aspect_type="Visha Yoga (Moon + Saturn Conjunction)",
                    yoga_name="Visha Yoga Gochar",
                    yoga_name_bn="বিষ যোগ গোচর",
                    yoga_name_hi="विष योग गोचर",
                    is_positive=False,
                    impact="Visha Yoga transit window. May cause melancholic thoughts or delay. Engage in meditation and avoid rash choices.",
                    impact_bn="বিষ যোগ গোচর। মন বিষাদগ্রস্ত হতে পারে বা কাজে কিছুটা বিলম্ব হবে। শিব আরাধনা ও ধ্যান শুভ।",
                    impact_hi="विष योग प्रभाव। मानसिक अवसाद या कार्य में देरी संभव है। धैर्य रखें और ॐ नमः शिवाय का जप करें।",
                    classical_remedy="Perform Shiva Jalabhishekam with raw milk.",
                    classical_remedy_bn="শিবলিঙ্গে কাঁচা দুধ ও গঙ্গাজল অর্পণ করুন।",
                    classical_remedy_hi="शिवलिंग पर कच्चा दूध और जल अर्पित करें।",
                )
            )
        elif (from_saturn := ((moon_sign_idx - sat_sign) % 12) + 1) in ASPECT_HOUSES["Saturn"]:
            drishtis.append(
                PlanetaryDrishtiItem(
                    aspecting_planet="Saturn",
                    aspect_type=f"Saturn Aspect ({_nth(from_saturn, 'en')} Drishti)",
                    yoga_name="Shani Drishti",
                    yoga_name_bn="শনির দৃষ্টি প্রভাব",
                    yoga_name_hi="शनि दृष्टि प्रभाव",
                    is_positive=False,
                    impact="Saturn's sobering aspect demands discipline, meticulous record-keeping, and emotional detachment.",
                    impact_bn="শনির দৃষ্টির কারণে কাজে নিষ্ঠা ও অধ্যবসায়ের প্রয়োজন। আবেগ পরিহার করে বাস্তবমুখী থাকুন।",
                    impact_hi="शनि की दृष्टि कार्य में अनुशासन और धैर्य की मांग करती है। जल्दबाजी न करें।",
                    classical_remedy="Light a mustard oil lamp under a Peepal tree in the evening.",
                    classical_remedy_bn="সন্ধ্যাবেলায় অশ্বত্থ গাছের তলায় সর্ষের তেলের প্রদীপ প্রজ্বলন করুন।",
                    classical_remedy_hi="संध्या समय पीपल के वृक्ष के नीचे सरसों के तेल का दीपक जलाएं।",
                )
            )

    # 4. Venus Harmony (Shukra-Chandra Trine / Kendra)
    if "Venus" in planet_longitudes:
        ven_lon = planet_longitudes["Venus"]
        ven_sign = int(ven_lon / 30.0) % 12
        diff = ((ven_sign - moon_sign_idx) % 12) + 1
        if diff in [1, 5, 9]:
            drishtis.append(
                PlanetaryDrishtiItem(
                    aspecting_planet="Venus",
                    aspect_type="Trikona / Shubh Sambandha",
                    yoga_name="Chandra-Shukra Sambandha",
                    yoga_name_bn="চন্দ্র-শুক্র শুভ সম্বন্ধ",
                    yoga_name_hi="चन्द्र-शुक्र शुभ संबंध",
                    is_positive=True,
                    impact="Chandra-Shukra harmony! Enhances creative magnetism, artistic taste, romantic harmony, and public relations.",
                    impact_bn="চন্দ্র-শুক্রের শুভ সম্বন্ধ! শিল্পকর্ম, প্রণয় সম্পর্ক, ফ্যাশন ও পারিবারিক আনন্দে চমৎকার সময়।",
                    impact_hi="चन्द्र-शुक्र योग! कलात्मक कार्यों, दांपत्य सुख और सामाजिक संबंधों के लिए अत्यंत सुखद।",
                    classical_remedy="Chant Mahalakshmi Ashtakam and donate white rice.",
                    classical_remedy_bn="মহালক্ষ্মী অষ্টকম পাঠ করুন এবং আতপ চাল বা চিনি দান করুন।",
                    classical_remedy_hi="महालक्ष्मी अष्टकम का पाठ करें व सफेद चावल दान करें।",
                )
            )

    return drishtis


# -----------------------------------------------------------------------------
# Ashtakavarga Transit Engine (Parashara SAV & BAV Point Multipliers)
# -----------------------------------------------------------------------------

def _calculate_ashtakavarga(
    sign_idx: int,
    lang: Lang,
    *,
    moon_sign_idx: int,
    natal_av: dict[str, Any],
) -> AshtakavargaTransitPoints:
    """Sarvashtakavarga and Moon points, from the birth chart, in the sign the Moon is crossing."""
    sav = int(natal_av["sarvashtakavarga"][moon_sign_idx % 12])
    bav = int(natal_av["bhinnashtakavarga"]["Moon"][moon_sign_idx % 12])

    if sav >= 30 and bav >= 5:
        grade_en = "Maha Shubh (Very Strong)"
        grade_bn = "মহা শুভ (পরম সুরক্ষা)"
        grade_hi = "महा शुभ (अत्यधिक बलवान)"
        multiplier = 1.15
    elif sav >= 28 and bav >= 4:
        grade_en = "Shubh (Auspicious)"
        grade_bn = "শুভ (অনুকূল)"
        grade_hi = "शुभ (अनुकूल)"
        multiplier = 1.05
    else:
        grade_en = "Madhyam / Alpaphala (Caution)"
        grade_bn = "মধ্যম / সাবধানী (কম বল)"
        grade_hi = "मध्यम / सतर्कता (कम बल)"
        multiplier = 0.90

    return AshtakavargaTransitPoints(
        sign_index=sign_idx,
        sarvashtakavarga_points=sav,
        moon_bhinnashtakavarga_points=bav,
        strength_grade=grade_bn if lang == "bn" else (grade_hi if lang == "hi" else grade_en),
        strength_grade_bn=grade_bn,
        strength_grade_hi=grade_hi,
        score_multiplier=multiplier,
        is_natal_chart_based=True,
    )


# -----------------------------------------------------------------------------
# Client's NEW NUMRO.docx §3.5 Daily Numerology Synergy Engine
# -----------------------------------------------------------------------------
def _calculate_numerology_synergy(
    birth_date_str: str | None,
    vara_idx: int,
    lang: Lang,
) -> NumerologyDailySynergy | None:
    """Calculates Mulank & Bhagyank and pairs both with reigning Sunrise Day Lord (vara_idx: 0=Sun..6=Sat)."""
    if not birth_date_str:
        return None

    try:
        parts = birth_date_str.strip().split("-")
        y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
    except Exception:
        return None

    def reduce_sum(n: int) -> int:
        while n > 9:
            n = sum(int(ch) for ch in str(n))
        return n

    mulank = reduce_sum(d)
    digits_total = sum(int(ch) for ch in f"{y:04d}{m:02d}{d:02d}")
    bhagyank = reduce_sum(digits_total)

    # Sunday=0->1, Monday=1->2, Tuesday=2->9, Wednesday=3->5, Thursday=4->3, Friday=5->6, Saturday=6->8
    day_lords = [1, 2, 9, 5, 3, 6, 8]
    day_lord_num = day_lords[vara_idx % 7]

    planet_names = {
        1: "Sun", 2: "Moon", 3: "Jupiter", 4: "Rahu",
        5: "Mercury", 6: "Venus", 7: "Ketu", 8: "Saturn", 9: "Mars",
    }
    ruling_planet = planet_names.get(mulank, "Sun")

    friendship_table = {
        1: {"friends": [2, 3, 9], "neutrals": [5], "enemies": [4, 6, 7, 8]},
        2: {"friends": [1, 5], "neutrals": [3, 6, 8], "enemies": [4, 7, 9]},
        3: {"friends": [1, 2, 9], "neutrals": [5, 8], "enemies": [4, 6, 7]},
        4: {"friends": [5, 6, 8], "neutrals": [7, 3], "enemies": [1, 2, 9]},
        5: {"friends": [1, 6], "neutrals": [3, 8, 9], "enemies": [2, 4, 7]},
        6: {"friends": [5, 8], "neutrals": [3, 4, 7], "enemies": [1, 2, 9]},
        7: {"friends": [6, 8], "neutrals": [3, 5], "enemies": [1, 2, 4, 9]},
        8: {"friends": [4, 5, 6, 7], "neutrals": [3], "enemies": [1, 2, 9]},
        9: {"friends": [1, 2, 3], "neutrals": [5], "enemies": [4, 6, 7, 8]},
    }

    def _pair_score(num: int) -> tuple[str, str, str, int]:
        entry = friendship_table.get(num, {"friends": [], "neutrals": [], "enemies": []})
        if day_lord_num == num:
            return ("Self / Royal Resonance", "আত্মীয় / রাজকীয় সম্পর্ক", "स्व-संबंध / राजयोग", 96)
        if day_lord_num in entry["friends"]:
            return ("Friendly (Mitra)", "মিত্র সম্পর্ক (পরম শুভ)", "मित्र संबंध (शुभ)", 88)
        if day_lord_num in entry["neutrals"]:
            return ("Neutral (Sama)", "সম সম্পর্ক (মধ্যম)", "सम संबंध (मध्यम)", 70)
        return ("Enemy (Shatru)", "শত্রু সম্পর্ক (সতর্কতা)", "शत्रु संबंध (सतर्कता)", 52)

    rel, rel_bn, rel_hi, m_score = _pair_score(mulank)
    _, _, _, b_score = _pair_score(bhagyank)
    score = int(round(m_score * 0.70 + b_score * 0.30))

    advice_en = (
        f"Mulank {mulank} ({rel}) & Bhagyank {bhagyank} resonate with today's Day Lord {day_lord_num} "
        f"at {score}% harmony."
    )
    advice_bn = (
        f"আপনার মূলাঙ্ক {mulank} ({rel_bn}) ও ভাগ্যাঙ্ক {bhagyank}-এর সাথে আজকের বার-অধিপতি সংখ্যা "
        f"{day_lord_num}-এর সম্মিলিত সুরসংগতি সূচক {score}%।"
    )
    advice_hi = (
        f"आपके मूलांक {mulank} ({rel_hi}) व भाग्यांक {bhagyank} का आज के वार-स्वामी अंक {day_lord_num} "
        f"के साथ संयुक्त सामंजस्य स्कोर {score}% है।"
    )

    return NumerologyDailySynergy(
        mulank=mulank,
        bhagyank=bhagyank,
        ruling_planet=ruling_planet,
        day_relationship=rel,
        day_relationship_bn=rel_bn,
        day_relationship_hi=rel_hi,
        synergy_score_pct=score,
        advice=advice_bn if lang == "bn" else (advice_hi if lang == "hi" else advice_en),
        advice_bn=advice_bn,
        advice_hi=advice_hi,
    )


# -----------------------------------------------------------------------------
# 24-Hour Cosmic Biorhythm Energy Engine
# -----------------------------------------------------------------------------
def _hour_in_window(t: float, start: float | None, end: float | None) -> bool:
    """Checks if float hour `t` lies inside [start, end), supporting midnight wrap-around."""
    if start is None or end is None:
        return False
    s = start % 24.0
    e = end % 24.0
    x = t % 24.0
    if abs(e - s) < 1e-6:
        return False
    if s < e:
        return s <= x < e
    return x >= s or x < e


def _calculate_24h_biorhythm(
    horas_24: list[HoraItem],
    choghadiyas_16: list[ChoghadiyaItem],
    ashtakavarga_pts: int = 28,
    panchak_active: bool = False,
    sunrise_h: float = 6.0,
    sunset_h: float = 18.0,
    next_sunrise_h: float = 6.0,
    rahu_start: float | None = None,
    rahu_end: float | None = None,
    yama_start: float | None = None,
    yama_end: float | None = None,
    abhijit_start: float | None = None,
    abhijit_end: float | None = None,
) -> list[BiorhythmHour]:
    """Generates a clock-aligned hour-by-hour cosmic energy index (0-100) from reigning Hora, Choghadiya, Rahu/Yamaganda/Abhijit & SAV."""
    biorhythm: list[BiorhythmHour] = []

    choghadiya_scores = {
        "Amrit": 95,
        "Shubh": 88,
        "Labh": 82,
        "Char": 75,
        "Rog": 42,
        "Kaal": 35,
        "Udveg": 40,
    }

    hora_planet_scores = {
        "Jupiter": 92,
        "Venus": 88,
        "Mercury": 80,
        "Moon": 78,
        "Sun": 76,
        "Mars": 55,
        "Saturn": 48,
    }

    day_span = (sunset_h - sunrise_h) if sunset_h > sunrise_h else (sunset_h + 24.0 - sunrise_h)
    night_span = (next_sunrise_h - sunset_h) if next_sunrise_h > sunset_h else (next_sunrise_h + 24.0 - sunset_h)
    day_span = max(day_span, 1.0)
    night_span = max(night_span, 1.0)

    for h in range(24):
        mid_t = h + 0.5
        is_daytime = sunrise_h <= mid_t < sunset_h if sunset_h > sunrise_h else (mid_t >= sunrise_h or mid_t < sunset_h)
        if is_daytime:
            elapsed = (mid_t - sunrise_h) if mid_t >= sunrise_h else (mid_t + 24.0 - sunrise_h)
            h_idx = min(11, max(0, int((elapsed / day_span) * 12)))
            c_idx = min(7, max(0, int((elapsed / day_span) * 8)))
        else:
            elapsed = (mid_t - sunset_h) if mid_t >= sunset_h else (mid_t + 24.0 - sunset_h)
            h_idx = 12 + min(11, max(0, int((elapsed / night_span) * 12)))
            c_idx = 8 + min(7, max(0, int((elapsed / night_span) * 8)))

        active_hora = horas_24[h_idx] if h_idx < len(horas_24) else horas_24[0]
        h_score = hora_planet_scores.get(active_hora.planet, 70)

        active_c = choghadiyas_16[c_idx] if c_idx < len(choghadiyas_16) else choghadiyas_16[0]
        c_score = choghadiya_scores.get(active_c.name, 70)

        sav_mod = (ashtakavarga_pts - 28) * 1.5
        panchak_mod = -4 if panchak_active else 0
        rahu_mod = -10 if _hour_in_window(mid_t, rahu_start, rahu_end) else 0
        yama_mod = -5 if _hour_in_window(mid_t, yama_start, yama_end) else 0
        abhijit_mod = 6 if _hour_in_window(mid_t, abhijit_start, abhijit_end) else 0

        total_idx = int(max(20, min(99, (h_score * 0.55 + c_score * 0.45) + sav_mod + panchak_mod + rahu_mod + yama_mod + abhijit_mod)))

        if total_idx >= 80:
            phase_en = "Peak Focus & Victory"
            phase_bn = "শীর্ষ উদ্যম ও শুভকাল"
            phase_hi = "सर्वोत्तम ऊर्जा व सफलता"
        elif total_idx >= 65:
            phase_en = "Favorable Action"
            phase_bn = "অনুকূল কর্মপ্রবাহ"
            phase_hi = "अनुकूल कार्य समय"
        elif total_idx >= 50:
            phase_en = "Moderate / Routine"
            phase_bn = "সাধারণ গতি"
            phase_hi = "सामान्य कार्य"
        else:
            phase_en = "Introspective / Caution"
            phase_bn = "ধীরস্থির ও সতর্কতা"
            phase_hi = "धैर्य व सावधानी"

        biorhythm.append(
            BiorhythmHour(
                hour=h,
                time_label=f"{h:02d}:00 - {(h+1)%24:02d}:00",
                energy_score=total_idx,
                dominant_graha=active_hora.planet,
                status=phase_en,
                status_bn=phase_bn,
                status_hi=phase_hi,
            )
        )
    return biorhythm


# -----------------------------------------------------------------------------
# Dual Transit Engine (Moon Gochar for Mind + Lagna Gochar for Physical Reality)
# -----------------------------------------------------------------------------
def _calculate_dual_transit(
    moon_house_transit: int,
    lagna_house_transit: int | None,
    sign_name_en: str,
    lang: Lang,
) -> DualTransitInsight | None:
    """Combines Moon Gochar (Internal emotional state) with Lagna Gochar (External worldly manifestations)."""
    if lagna_house_transit is None:
        return None

    house_keywords = {
        1: ("Vitality & Self-Transformation", "আত্মবিশ্বাস ও শারীরিক তেজ", "आत्मबल व नई शुरुआत"),
        2: ("Wealth Accumulation & Speech", "আর্থিক সঞ্চয় ও বাচনভঙ্গি", "धन संचय व वाणी"),
        3: ("Courage, Siblings & Initiatives", "সাহসিক পদক্ষেপ ও ভ্রাতৃসুখ", "पराक्रम व नवीन प्रयास"),
        4: ("Domestic Bliss, Property & Mother", "গৃহসুখ, যানবাহন ও মানসিক শান্তি", "गृहसुख व वाहन"),
        5: ("Intelligence, Romance & Speculation", "বুদ্ধিদীপ্ত সিদ্ধান্ত ও সৃষ্টিশীলতা", "ज्ञान, संतान व निवेश"),
        6: ("Victory over Debt, Disease & Rivals", "ঋণমুক্তি, রোগারোগ্য ও বিজয়", "शत्रु विजय व स्वास्थ्य"),
        7: ("Partnerships, Spouse & Public Deals", "অংশীদারি বাণিজ্য ও দাম্পত্য সুখ", "साझेदारी व दांपत्य"),
        8: ("Transformation, Research & Secrets", "গভীর গবেষণা ও অপ্রত্যাশিত পরিবর্তন", "गूढ़ अनुसंधान व परिवर्तन"),
        9: ("Dharma, Fortune & Higher Mentorship", "ভাগ্যোদয়, তীর্থভ্রমণ ও গুরুকৃপা", "भाग्योदय व तीर्थाटन"),
        10: ("Career Zenith, Authority & Prestige", "পেশাগত উন্নতি, প্রতিষ্ঠা ও কর্তৃত্ব", "कर्मक्षेत्र व पदोन्नति"),
        11: ("Fulfillment of Desires & Profit", "সর্বার্থসিদ্ধি ও বৃহৎ আর্থিক লাভ", "प्रचुर लाभ व मित्र सहयोग"),
        12: ("Expenditure, Foreign Realms & Rest", "বিদেশ সংযোগ, আধ্যাত্মিক ব্যয় ও বিশ্রাম", "व्यय, विदेश गमन व मोक्ष"),
    }

    m_info = house_keywords.get(moon_house_transit, ("General Influence", "সাধারণ প্রভাব", "सामान्य प्रभाव"))
    l_info = house_keywords.get(lagna_house_transit, ("General Influence", "সাধারণ প্রভাব", "सामान्य प्रभाव"))

    synthesis_en = (
        f"Your Moon transit through Bhava {moon_house_transit} governs mental perception ({m_info[0]}), "
        f"while your Lagna transit through Bhava {lagna_house_transit} manifests tangible physical events ({l_info[0]})."
    )
    synthesis_bn = (
        f"চন্দ্র গোচর {_nth(moon_house_transit, 'bn')} ভাবে মানসিক উপলব্ধি ({m_info[1]}) পরিচালনা করছে, "
        f"এবং লগ্ন গোচর {_nth(lagna_house_transit, 'bn')} ভাবে বাস্তব জাগতিক সাফল্য ({l_info[1]}) প্রকাশ ঘটাচ্ছে।"
    )
    synthesis_hi = (
        f"चन्द्र गोचर {_nth(moon_house_transit, 'hi')} भाव में मानसिक स्थिति ({m_info[2]}) को दर्शाता है, "
        f"जबकि लग्न गोचर {_nth(lagna_house_transit, 'hi')} भाव में वास्तविक घटनाओं ({l_info[2]}) को रूप देता है।"
    )

    harmony_score = 85 if (moon_house_transit in [1, 3, 5, 9, 10, 11] and lagna_house_transit in [1, 3, 5, 9, 10, 11]) else 70

    return DualTransitInsight(
        moon_transit_house=moon_house_transit,
        lagna_transit_house=lagna_house_transit,
        lagna_sign_name=sign_name_en,
        emotional_outlook=m_info[0],
        emotional_outlook_bn=m_info[1],
        emotional_outlook_hi=m_info[2],
        physical_event_outlook=l_info[0],
        physical_event_outlook_bn=l_info[1],
        physical_event_outlook_hi=l_info[2],
        synthesis_verdict=synthesis_en,
        synthesis_verdict_bn=synthesis_bn,
        synthesis_verdict_hi=synthesis_hi,
        dual_harmony_score=harmony_score,
    )


# -----------------------------------------------------------------------------
# KP Nakshatra Sub-Lord Precision Calculator
# -----------------------------------------------------------------------------
KP_LORDS_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
KP_DASHA_YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17]


def _calculate_kp_sublord(moon_lon: float, lang: Lang) -> dict[str, Any]:
    """Computes exact KP Nakshatra Lord, Sub-Lord and sub-arc degrees using Krishnamurti Paddhati rules."""
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_lon / nak_span)
    nak_deg = moon_lon - (nak_idx * nak_span)

    nak_ruler_idx = nak_idx % 9
    nak_lord = KP_LORDS_ORDER[nak_ruler_idx]

    start_sub_idx = nak_ruler_idx
    sub_lord = nak_lord

    accumulated_deg = 0.0
    for step in range(9):
        curr_sub_idx = (start_sub_idx + step) % 9
        span_sub = (KP_DASHA_YEARS[curr_sub_idx] / 120.0) * nak_span
        if accumulated_deg + span_sub >= nak_deg:
            sub_lord = KP_LORDS_ORDER[curr_sub_idx]
            break
        accumulated_deg += span_sub

    return {
        "nakshatra_lord": nak_lord,
        "kp_sub_lord": sub_lord,
        "exact_arc": round(nak_deg, 4),
    }


def _calculate_gochar_vedha(
    moon_sign_idx: int,
    sign_idx: int,
    transit_house: int,
    planet_signs: dict[str, int],
    lang: Lang,
) -> tuple[bool, str | None, str | None]:
    """Detects if an auspicious transit house of the Moon is obstructed by Vedha (respecting NO_VEDHA pairs)."""
    if transit_house not in MOON_VEDHA_PAIRS:
        return False, None, None

    vedha_house = MOON_VEDHA_PAIRS[transit_house]
    target_sign_idx = (sign_idx + vedha_house - 1) % 12

    # Check planets in Vedha sign excluding Moon itself and NO_VEDHA exempt pairs (Moon-Mercury)
    obstructing_planets: list[str] = [
        p for p, s_idx in planet_signs.items()
        if s_idx == target_sign_idx and p != "Moon" and frozenset(["Moon", p]) not in NO_VEDHA
    ]

    if not obstructing_planets:
        return False, None, None

    chosen_p = obstructing_planets[0]
    p_meta = PLANET_DISPLAY_NAMES.get(chosen_p, {"bn": chosen_p, "hi": chosen_p})

    if lang == "bn":
        desc = (
            f"চন্দ্র {_nth(transit_house, 'bn')} ভাবে অবস্থান করায় শুভ হলেও, {_nth(vedha_house, 'bn')} ভাবে "
            f"{p_meta['bn']}-এর গোচর বেধ (বাধা) রয়েছে। ফলে ফললাভে সামান্য বিলম্ব বা যোগাযোগে অতিরিক্ত ধৈর্য বজায় রাখা আবশ্যক।"
        )
    elif lang == "hi":
        desc = (
            f"चंद्रमा के {_nth(transit_house, 'hi')} भाव में शुभ गोचर पर {_nth(vedha_house, 'hi')} भाव में स्थित "
            f"{p_meta['hi']} का गोचर वेध है। इसलिए कार्यों में थोड़ा धैर्य और सावधानी आवश्यक है।"
        )
    else:
        desc = (
            f"While Moon in house {transit_house} is auspicious, {chosen_p}'s presence in house {vedha_house} "
            f"creates classical Gochar Vedha (obstruction), advising calm patience."
        )

    return True, chosen_p, desc


def _find_boundary_transition_time(
    start_jd: float,
    tz_offset: float,
    mode: Literal["moon_sign", "nakshatra", "tithi"],
    lang: Lang,
) -> str:
    """Computes exact local end time for today's Moon Sign, Nakshatra, or Tithi (within 60h)."""
    def _val_at(j: float) -> float:
        m_lon = float(swe.calc_ut(j, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)[0][0]) % 360.0
        if mode == "tithi":
            s_lon = float(swe.calc_ut(j, swe.SUN, swe.FLG_SIDEREAL | swe.FLG_SPEED)[0][0]) % 360.0
            return (m_lon - s_lon) % 360.0
        return m_lon

    step_deg = 30.0 if mode == "moon_sign" else (360.0 / 27.0) if mode == "nakshatra" else 12.0
    v0 = _val_at(start_jd)
    cur_idx = int(v0 / step_deg)
    target = ((cur_idx + 1) * step_deg) % 360.0

    # Forward scan in 2h increments up to 64h
    t_low = start_jd
    t_high = None
    prev_delta = (v0 - target + 180.0) % 360.0 - 180.0
    for step_h in range(2, 66, 2):
        j_test = start_jd + step_h / 24.0
        v_test = _val_at(j_test)
        delta = (v_test - target + 180.0) % 360.0 - 180.0
        if prev_delta < 0.0 <= delta:
            t_low = start_jd + (step_h - 2) / 24.0
            t_high = j_test
            break
        prev_delta = delta
        t_low = j_test

    if t_high is None:
        return ""

    # Binary search to <1 minute precision
    for _ in range(12):
        mid = (t_low + t_high) / 2.0
        vm = _val_at(mid)
        dm = (vm - target + 180.0) % 360.0 - 180.0
        if dm < 0.0:
            t_low = mid
        else:
            t_high = mid

    return _fmt_end_time(start_jd, (t_low + t_high) / 2.0, tz_offset, lang)


def _fmt_end_time(start_jd: float, end_jd: float, tz_offset: float, lang: Lang) -> str:
    """The local clock time of an ending, with a note when it falls after midnight."""
    local_jd_start = start_jd + tz_offset / 24.0
    local_jd_end = end_jd + tz_offset / 24.0
    y0, m0, d0, _ = swe.revjul(local_jd_start)
    y1, m1, d1, h1 = swe.revjul(local_jd_end)
    time_str = _fmt_time_str(h1)

    if (y1, m1, d1) == (y0, m0, d0):
        return time_str
    day_diff = (datetime(y1, m1, d1) - datetime(y0, m0, d0)).days
    if day_diff == 1:
        suffix = " (আগামীকাল)" if lang == "bn" else " (अगले दिन)" if lang == "hi" else " (Next Day)"
        return f"{time_str}{suffix}"
    return f"{d1:02d}-{m1:02d} {time_str}"


def _pick_safe_lucky_time(
    overall_sc: int,
    abhijit_str: str,
    midday_h: float,
    muhurat_len: float,
    rahu_start: float,
    rahu_end: float,
    yama_start: float,
    yama_end: float,
    sunrise_h: float,
    sunset_h: float,
    vara_idx: int,
    sign_idx: int,
    transit_house: int,
) -> str:
    """Selects an auspicious daytime window guaranteed NOT to overlap Rahu Kaal or Yamaganda."""
    def _overlaps(s1: float, e1: float, s2: float, e2: float) -> bool:
        return max(s1, s2) < min(e1, e2) - 0.01

    ab_start = (midday_h - muhurat_len / 2.0) % 24.0
    ab_end = (midday_h + muhurat_len / 2.0) % 24.0
    abhijit_safe = not _overlaps(ab_start, ab_end, rahu_start, rahu_end) and not _overlaps(ab_start, ab_end, yama_start, yama_end)
    if overall_sc >= 75 and abhijit_safe and vara_idx != 3:  # Wed (vara_idx == 3) Abhijit avoided classically
        return abhijit_str

    day_span = (sunset_h - sunrise_h) if sunset_h > sunrise_h else (sunset_h + 24.0 - sunrise_h)
    day_span = max(day_span, 1.0)
    day_slot = day_span / 8.0
    day_seq = CHOGHADIYA_DAY_SEQS[vara_idx % 7]  # CHOGHADIYA_DAY_SEQS uses 0=Sun..6=Sat
    safe_slots: list[str] = []
    for i in range(8):
        if day_seq[i] in ("Amrit", "Shubh", "Labh", "Char"):
            s_h = (sunrise_h + i * day_slot) % 24.0
            e_h = (sunrise_h + (i + 1) * day_slot) % 24.0
            if not _overlaps(s_h, e_h, rahu_start, rahu_end) and not _overlaps(s_h, e_h, yama_start, yama_end):
                safe_slots.append(f"{_fmt_time_str(s_h)} – {_fmt_time_str(e_h)}")

    if safe_slots:
        return safe_slots[(sign_idx + transit_house) % len(safe_slots)]
    return abhijit_str if abhijit_safe else f"{_fmt_time_str(sunrise_h)} – {_fmt_time_str((sunrise_h + day_slot) % 24.0)}"


def _angular_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return 360.0 - d if d > 180.0 else d


def _is_combust_vedic(planet: str, planet_lon: float, sun_lon: float, is_retro: bool) -> bool:
    """Classical Surya Astha (Combustion) orbs in Vedic astrology."""
    orbs = {
        "Moon": 12.0,
        "Mars": 17.0,
        "Mercury": 12.0 if is_retro else 14.0,
        "Jupiter": 11.0,
        "Venus": 8.0 if is_retro else 10.0,
        "Saturn": 15.0,
    }
    orb = orbs.get(planet)
    if orb is None:
        return False
    return _angular_diff(planet_lon, sun_lon) <= orb


def _compute_panchang_karma_verdict(
    tithi_idx: int,
    yoga_idx: int,
    nak_idx: int,
    lang: Lang,
    bhadra_kaal: str = "",
) -> tuple[str, bool]:
    """Computes classical Tithi group (Nanda/Bhadra/Jaya/Rikta/Purna), Yoga quality, Bhadra & Gandamoola.

    ``bhadra_kaal`` is when Bhadra runs during the day, empty when it does not.
    """
    # Tithi 1..30 -> 1..15 within paksha
    within = ((tithi_idx - 1) % 15) + 1
    if within in (1, 6, 11):
        t_grp = ("Nanda (Joy & New Beginnings)", "নন্দা তিথি (আনন্দ ও নবসূচনা)", "नंदा तिथि (आनंद व नई शुरुआत)")
    elif within in (2, 7, 12):
        t_grp = ("Bhadra (Prosperity & Diplomacy)", "ভদ্রা তিথি (সমৃদ্ধি ও সুসম্পর্ক)", "भद्रा तिथि (समृद्धि व सौहार्द)")
    elif within in (3, 8, 13):
        t_grp = ("Jaya (Victory & Courage)", "জয়া তিথি (বিজয় ও সাফল্য)", "जया तिथि (विजय व सफलता)")
    elif within in (4, 9, 14):
        t_grp = ("Rikta (Caution on New Contracts; Routine Work)", "রিক্তা তিথি (নতুন চুক্তি বর্জনীয়; নিয়মিত কাজ শুভ)", "रिक्ता तिथि (नए बड़े समझौते टालें; नियमित कार्य शुभ)")
    else:
        t_grp = ("Purna (Fulfillment & Completion)", "পূর্ণা তিথি (পূর্ণতা ও কার্যসিদ্ধি)", "पूर्णा तिथि (पूर्णता व कार्य सिद्धि)")

    # Challenging Nithya Yogas (1-indexed: Vishkambha=1, Atiganda=6, Shula=9, Ganda=10, Vyaghata=13, Vajra=15, Vyatipata=17, Parigha=19, Vaidhriti=27)
    inauspicious_yogas = {1, 6, 9, 10, 13, 15, 17, 19, 27}
    if yoga_idx in inauspicious_yogas:
        y_note = (
            "Caution on Yoga: verify terms carefully",
            "যোগ সতর্কতা: চুক্তি বা সিদ্ধান্ত যাচাই করে নিন",
            "योग सावधानी: महत्वपूर्ण निर्णय जांचकर लें",
        )
    else:
        y_note = (
            "Yoga supports auspicious progress",
            "নিত্যযোগ শুভ কার্যসিদ্ধির সহায়ক",
            "नित्ययोग शुभ प्रगति में सहायक",
        )

    bhadra_when = f" ({bhadra_kaal})" if bhadra_kaal else ""
    b_note = (
        (f"Bhadra (Vishti Karana){bhadra_when} — defer ceremonies", f"ভদ্রা (বিষ্টি করণ){bhadra_when} — মাঙ্গলিক কাজ স্থগিত রাখুন", f"भद्रा (विष्टि करण){bhadra_when} — मांगलिक कार्य टालें")
        if bhadra_kaal
        else ("Karana supports steady Karma", "করণ দৈনন্দিন কর্মের অনুকূল", "करण नियमित कर्म के अनुकूल")
    )

    is_gandamoola = nak_idx in (0, 8, 9, 17, 18, 26)
    g_note = (
        (" · Gandamoola Nakshatra (mantra & Ganesha seva advised)", " · গণ্ডমূল নক্ষত্র (গণেশ বন্দনা ও শান্তি পাঠ বিধেয়)", " · गंडमूल नक्षत्र (गणेश पूजा व शांति पाठ श्रेयस्कर)")
        if is_gandamoola
        else ("", "", "")
    )

    i = 1 if lang == "bn" else 2 if lang == "hi" else 0
    return f"{t_grp[i]} · {y_note[i]} · {b_note[i]}{g_note[i]}", is_gandamoola


def _compute_multi_planet_gochar(
    sign_idx: int,
    planet_signs: dict[str, int],
    planet_longitudes: dict[str, float],
    planet_retrogrades: dict[str, bool],
    natal_av: dict[str, Any] | None,
    natal_lagna_idx: int | None,
    lang: Lang,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Evaluates all 9 Vedic planets' transit from Janma Rashi & Birth Lagna with Vedha, NO_VEDHA, retrograde, combustion & BAV strength."""
    houses_from_moon = {p: ((planet_signs[p] - sign_idx) % 12) + 1 for p in GOCHAR_VEDHA if p in planet_signs}
    sun_lon = planet_longitudes.get("Sun", 0.0)
    items: list[dict[str, Any]] = []
    mods = {"overall": 0, "career": 0, "love": 0, "finance": 0, "health": 0}

    planet_weights = {
        "Jupiter": 3, "Saturn": 3, "Rahu": 2, "Ketu": 2,
        "Mars": 2, "Venus": 2, "Sun": 2, "Mercury": 1, "Moon": 0,
    }

    for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        if p not in houses_from_moon:
            continue
        hm = houses_from_moon[p]
        t_sign_idx = planet_signs[p]
        h_lagna = ((t_sign_idx - natal_lagna_idx) % 12) + 1 if natal_lagna_idx is not None else None
        good_map = GOCHAR_VEDHA[p]
        vedha_by: list[str] = []
        if hm in good_map:
            vh = good_map[hm]
            vedha_by = [
                q for q, q_h in houses_from_moon.items()
                if q != p and q_h == vh and frozenset([p, q]) not in NO_VEDHA
            ]
        status = (
            "favourable" if hm in good_map and not vedha_by
            else "obstructed" if hm in good_map
            else "unfavourable"
        )
        p_tri = GOCHAR_PLANET_NAMES[p]
        p_local = p_tri[1] if lang == "bn" else p_tri[2] if lang == "hi" else p_tri[0]
        t_meta = SIGN_NAMES_ORDERED[t_sign_idx]
        s_local = t_meta.get(lang, t_meta["en"])
        theme_tri = GOCHAR_HOUSE_THEMES[hm]
        theme_local = theme_tri[1] if lang == "bn" else theme_tri[2] if lang == "hi" else theme_tri[0]
        vedha_local = [
            (GOCHAR_PLANET_NAMES[q][1] if lang == "bn" else GOCHAR_PLANET_NAMES[q][2] if lang == "hi" else GOCHAR_PLANET_NAMES[q][0])
            for q in vedha_by
        ]
        is_retro = planet_retrogrades.get(p, False)
        is_combust = _is_combust_vedic(p, planet_longitudes.get(p, 0.0), sun_lon, is_retro)

        bav_val: int | None = None
        bav_grade = ""
        if natal_av and p in natal_av.get("bhinnashtakavarga", {}):
            bav_val = int(natal_av["bhinnashtakavarga"][p][t_sign_idx])
            if bav_val >= 5:
                bav_grade = "বলবান" if lang == "bn" else "बलवान" if lang == "hi" else "Strong"
            elif bav_val == 4:
                bav_grade = "মধ্যম" if lang == "bn" else "मध्यम" if lang == "hi" else "Average"
            else:
                bav_grade = "দুর্বল" if lang == "bn" else "दुर्बल" if lang == "hi" else "Weak"

        state_tags: list[str] = []
        if is_retro:
            state_tags.append("বক্রী" if lang == "bn" else "वक्री" if lang == "hi" else "Retrograde")
        if is_combust:
            state_tags.append("অস্ত" if lang == "bn" else "अस्त" if lang == "hi" else "Combust")
        if bav_grade:
            state_tags.append(f"BAV {bav_val}/8 ({bav_grade})")
        if h_lagna is not None:
            state_tags.append(
                f"লগ্ন থেকে {_nth(h_lagna, 'bn')}" if lang == "bn" else f"लग्न से {_nth(h_lagna, 'hi')}" if lang == "hi" else f"Lagna H{h_lagna}"
            )
        state_suffix = f" [{', '.join(state_tags)}]" if state_tags else ""

        if status == "favourable":
            note = (
                f"{_nth(hm, 'bn')} ভাবে {p_local} শুভ ({theme_local}){state_suffix}" if lang == "bn"
                else f"{_nth(hm, 'hi')} भाव में {p_local} शुभ ({theme_local}){state_suffix}" if lang == "hi"
                else f"{p} in {_nth(hm, 'en')} house: favourable ({theme_local}){state_suffix}"
            )
            w = planet_weights.get(p, 1)
            mods["overall"] += w
            if p in ("Sun", "Jupiter", "Saturn", "Mercury"):
                mods["career"] += w
            if p in ("Venus", "Jupiter", "Moon"):
                mods["love"] += w
            if p in ("Jupiter", "Venus", "Mercury"):
                mods["finance"] += w
            if p in ("Sun", "Mars", "Saturn"):
                mods["health"] += 1
        elif status == "obstructed":
            v_str = ", ".join(vedha_local)
            note = (
                f"{_nth(hm, 'bn')} ভাবে {p_local} বেধযুক্ত ({v_str}-এর দ্বারা){state_suffix}" if lang == "bn"
                else f"{_nth(hm, 'hi')} भाव में {p_local} वेधग्रस्त ({v_str}){state_suffix}" if lang == "hi"
                else f"{p} in {_nth(hm, 'en')} obstructed by Vedha ({v_str}){state_suffix}"
            )
        else:
            note = (
                f"{_nth(hm, 'bn')} ভাবে {p_local}: সংযম ও ধৈর্য প্রয়োজন ({theme_local}){state_suffix}" if lang == "bn"
                else f"{_nth(hm, 'hi')} भाव में {p_local}: धैर्य आवश्यक ({theme_local}){state_suffix}" if lang == "hi"
                else f"{p} in {_nth(hm, 'en')}: calls for restraint ({theme_local}){state_suffix}"
            )
            w = max(1, planet_weights.get(p, 1) // 2)
            mods["overall"] -= w
            if p in ("Saturn", "Rahu", "Mars"):
                mods["health"] -= 1

        items.append({
            "planet": p,
            "planet_local": p_local,
            "sign_index": t_sign_idx,
            "sign_local": s_local,
            "house_from_moon": hm,
            "house_from_lagna": h_lagna,
            "is_retrograde": is_retro,
            "is_combust": is_combust,
            "status": status,
            "vedha_by": vedha_by,
            "vedha_by_local": vedha_local,
            "bav_bindus": bav_val,
            "bav_grade": bav_grade,
            "note": note,
        })

    return items, mods


def _compute_transit_nakshatra_and_sutra_insights(
    nak_idx: int,
    pada: int,
    transit_house: int,
    sat_diff: int,
    jup_diff: int,
    vara_lord: str,
    vara_lord_house: int,
    planet_retrogrades: dict[str, bool],
    is_panchak: bool,
    is_gandamoola: bool,
    lang: Lang,
) -> tuple[str, str, str]:
    """Extracts 1952 Lal Kitab multi-trigger upay (Day Lord + Moon + Saturn + Nakshatra), verified Siddh Sutras, and Saptarishis guidance."""
    # 1. 1952 Lal Kitab Daily Multi-Trigger Upay: Day Lord + Challenged Moon + Saturn Sade Sati/Dhaiya + Gandamoola/Panchak
    upay_parts: list[str] = []
    vara_lk = get_lal_kitab_combination(vara_lord.lower(), vara_lord_house, lang)
    vara_rem = (vara_lk.get("remedies") or [""])[0]
    vara_prec = (vara_lk.get("precautions") or [""])[0]
    day_loc = GOCHAR_PLANET_NAMES.get(vara_lord, (vara_lord, vara_lord, vara_lord))[1 if lang == "bn" else 2 if lang == "hi" else 0]
    if vara_rem:
        hdr = f"{day_loc} ({_nth(vara_lord_house, 'bn')} ভাব)" if lang == "bn" else f"{day_loc} (भाव {vara_lord_house})" if lang == "hi" else f"{vara_lord} (H{vara_lord_house})"
        upay_parts.append(f"[{hdr}] {vara_rem}")

    moon_lk = get_lal_kitab_combination("moon", transit_house, lang)
    moon_rem = (moon_lk.get("remedies") or [""])[0]
    if transit_house in (4, 8, 12) and moon_rem:
        m_lbl = "চন্দ্র শান্তি:" if lang == "bn" else "चंद्र शांति:" if lang == "hi" else "Moon Upay:"
        upay_parts.append(f"{m_lbl} {moon_rem}")
    elif vara_prec:
        p_lbl = "সতর্কতা:" if lang == "bn" else "सावधानी:" if lang == "hi" else "Precaution:"
        upay_parts.append(f"{p_lbl} {vara_prec}")

    if sat_diff in (12, 1, 2, 4, 8):
        sat_lk = get_lal_kitab_combination("saturn", sat_diff, lang)
        sat_rem = (sat_lk.get("remedies") or [""])[0]
        if sat_rem:
            s_lbl = "শনি প্রতিকার:" if lang == "bn" else "शनि उपाय:" if lang == "hi" else "Saturn Upay:"
            upay_parts.append(f"{s_lbl} {sat_rem}")

    if is_gandamoola or is_panchak:
        extra_shanti = {
            "en": "Nakshatra Shanti: offer durva grass to Lord Ganesha & avoid rushed commitments.",
            "bn": "নক্ষত্র শান্তি: শ্রীগণেশকে দূর্বা অর্পণ ও তাড়াহুড়োর সিদ্ধান্ত বর্জন করুন।",
            "hi": "नक्षत्र शांति: श्रीगणेश को दूर्वा अर्पित करें व जल्दबाजी से बचें।",
        }[lang]
        upay_parts.append(extra_shanti)

    # The same remedy can answer two causes; say it once
    said: set[str] = set()
    unique_parts: list[str] = []
    for part in upay_parts:
        remedy = part.split("] ", 1)[-1].split(": ", 1)[-1].strip()
        if remedy not in said:
            said.add(remedy)
            unique_parts.append(part)
    lk_upay = " · ".join(unique_parts)

    # 2. Saptarishis Nakshatra / Classical rule + Pada Navamsha & Akshara
    nak_master = NAKSHATRAS_MASTER[nak_idx % len(NAKSHATRAS_MASTER)]
    nak_name = nak_master.get(f"name_{lang}", nak_master["name_en"])
    deity = nak_master.get(f"deity_{lang}", nak_master["deity_en"])
    pada_info = (nak_master.get("padas") or [{}])[min(max(pada - 1, 0), 3)]
    nav_raw = pada_info.get("navamsha", "")
    nav_sign = nav_raw
    if nav_raw:
        nav_match = next((s for s in SIGN_NAMES_ORDERED if s["en"].lower() == nav_raw.lower()), None)
        if nav_match:
            nav_sign = nav_match.get(lang, nav_raw)
    akshara = pada_info.get(f"namakshar_{lang}", pada_info.get("namakshar_en", ""))
    pool = [t for t in CLIENT_NAKSHATRA_TECHNIQUES if t["nak"] == nak_idx]
    if not pool:
        pool = [t for t in CLASSICAL_TECHNIQUES_19_27 if t["nak"] == nak_idx]
    rule_snippet = ""
    if pool:
        picked = pool[(transit_house + pada - 1) % len(pool)]
        rule_snippet = picked["rule"].get(lang) or picked["rule"]["en"]
    if lang == "bn":
        nak_insight = f"{nak_name} (পাদ {pada} · নবাংশ: {nav_sign} · অক্ষর: {akshara}, দেবতা: {deity})" + (f" — {rule_snippet}" if rule_snippet else "")
    elif lang == "hi":
        nak_insight = f"{nak_name} (पाद {pada} · नवांश: {nav_sign} · अक्षर: {akshara}, देवता: {deity})" + (f" — {rule_snippet}" if rule_snippet else "")
    else:
        nak_insight = f"{nak_name} (Pada {pada} · Navamsha: {nav_sign} · Syllable: {akshara}, Deity: {deity})" + (f" — {rule_snippet}" if rule_snippet else "")

    # 3. Verified Siddh Jyotish Sutra (#1-#704 & #1104-#1130 canon)
    sutra_parts: list[str] = []
    retro_hits = [p for p in ("Saturn", "Jupiter", "Mars", "Mercury", "Venus") if planet_retrogrades.get(p) and p in RETROGRADE_SUTRAS]
    if transit_house in (6, 8, 10, 12):
        sutra_parts.append({
            "en": "Siddh Sutra #1113-1123 & #67, #660: Drink morning water from a silver glass, prevent water leaks, stay well hydrated, and offer Monday Shiva jalabhishekam.",
            "bn": "সিদ্ধ সূত্র #১১১৩-১১২৩, #৬৭: সকালে রুপোর গ্লাসে জল পান ও জল-অপচয় রোধ করুন; ৬ষ্ঠ/১০ম চন্দ্রে রাতে ঠান্ডা দুধ এড়িয়ে পর্যাপ্ত জল পান করুন।",
            "hi": "सिद्ध सूत्र #1113-1123, #67: सुबह चांदी के गिलास में जल पिएँ, जल अपव्यय रोकें व पर्याप्त हाइड्रेशन बनाए रखें (6ठे/10वें चंद्र में रात को ठंडे दूध से बचें)।",
        }[lang])
    if sat_diff in (12, 1, 2, 4, 8) or planet_retrogrades.get("Saturn"):
        sutra_parts.append({
            "en": "Siddh Sutra #626, #1128-1130: Keep footwear clean and offer selfless temple/Gurudwara shoe seva during sensitive Saturn transit.",
            "bn": "সিদ্ধ সূত্র #৬২৬, #১১২৮-১১৩০: শনি গোচরে ব্যক্তিগত জুতো পরিচ্ছন্ন রাখুন ও মন্দির/গুরুদ্বারে জুতো সেবার সৎকর্ম করুন।",
            "hi": "सिद्ध सूत्र #626, #1128-1130: शनि गोचर में अपने जूते स्वच्छ रखें और मंदिर/गुरुद्वारे में निःस्वार्थ जूता सेवा करें।",
        }[lang])
    elif transit_house in (3, 12):
        sutra_parts.append({
            "en": "Siddh Sutra #1124-1127: Retain wealth steadily via a 43-day West-facing clay piggy bank habit and gifts to young children.",
            "bn": "সিদ্ধ সূত্র #১১২৪-১১২৭: ধন সঞ্চয়ে পশ্চিম দিকে ৪৩ দিন মাটির ভাঁড়ে অল্প সঞ্চয় ও শিশুদের উপহার দিন।",
            "hi": "सिद्ध सूत्र #1124-1127: धन संचय हेतु घर की पश्चिम दिशा में 43 दिन मिट्टी के गुल्लक का नियमित नियम निभाएँ।",
        }[lang])
    elif retro_hits:
        _, ref, _, desc_tri = RETROGRADE_SUTRAS[retro_hits[0]]
        txt = desc_tri[1] if lang == "bn" else desc_tri[2] if lang == "hi" else desc_tri[0]
        sutra_parts.append(f"{ref}: {txt}")
    else:
        sutra_parts.append({
            "en": "Siddh Sutra #523, #546 & #31: Keep clean drinking water in the North-East for Jupiter & wealth flow, and maintain dedicated bathroom slippers to calm Rahu.",
            "bn": "সিদ্ধ সূত্র #৫২৩, #৫৪৬, #৩১: বৃহস্পতি ও ধনপ্রবাহের জন্য ঈশান কোণে বিশুদ্ধ জল রাখুন ও বাথরুমে আলাদা চপ্পল ব্যবহার করে রাহু শান্ত রাখুন।",
            "hi": "सिद्ध सूत्र #523, #546, #31: गुरु व धन प्रवाह हेतु ईशान कोण में स्वच्छ जल रखें तथा राहु संतुलन हेतु बाथरूम में अलग स्लिपर उपयोग करें।",
        }[lang])

    return lk_upay, nak_insight, " | ".join(sutra_parts)


def _compute_active_dasha_at(
    birth_jd: float,
    birth_dt: datetime,
    b_moon_lon: float,
    target_date: datetime,
    planet_signs: dict[str, int],
    natal_av: dict[str, Any] | None,
    natal_moon_sign_idx: int,
    lang: Lang,
) -> tuple[str, str, str, str, int, str]:
    """Calculates 3-level running Vimshottari Mahadasha + Antardasha + Pratyantardasha on `target_date` and scores Dasha × Gochar synergy."""
    nak_span = 360.0 / 27.0
    nak_idx = int(b_moon_lon / nak_span) % 27
    start_lord_idx = nak_idx % 9
    frac_rem = 1.0 - ((b_moon_lon % nak_span) / nak_span)

    target_d = target_date.date()
    curr = birth_dt.replace(tzinfo=None)
    md_lord = DASHA_LORDS_ORDER[start_lord_idx]
    ad_lord = md_lord
    pd_lord = ad_lord
    end_str = ""

    found = False
    for i in range(9):
        idx = (start_lord_idx + i) % 9
        lord = DASHA_LORDS_ORDER[idx]
        total_years = DASHA_YEARS[lord]
        full_days = total_years * 365.2425
        dur_days = full_days * frac_rem if i == 0 else full_days
        md_end = curr + timedelta(days=dur_days)

        if md_end.date() >= target_d:
            md_lord = lord
            md_true_start = md_end - timedelta(days=full_days)
            ad_curr = md_true_start
            for j in range(9):
                a_idx = (idx + j) % 9
                a_lord = DASHA_LORDS_ORDER[a_idx]
                ad_days = full_days * (DASHA_YEARS[a_lord] / 120.0)
                ad_end = ad_curr + timedelta(days=ad_days)
                if ad_end.date() >= target_d:
                    ad_lord = a_lord
                    pd_curr = ad_curr
                    for k in range(9):
                        p_idx = (a_idx + k) % 9
                        p_lord = DASHA_LORDS_ORDER[p_idx]
                        pd_days = ad_days * (DASHA_YEARS[p_lord] / 120.0)
                        pd_end = pd_curr + timedelta(days=pd_days)
                        if pd_end.date() >= target_d:
                            pd_lord = p_lord
                            end_str = pd_end.strftime("%d-%m-%Y")
                            found = True
                            break
                        pd_curr = pd_end
                    if not found:
                        end_str = ad_end.strftime("%d-%m-%Y")
                        found = True
                    break
                ad_curr = ad_end
            if not found:
                end_str = md_end.strftime("%d-%m-%Y")
                found = True
            break
        curr = md_end

    md_sign = planet_signs.get(md_lord, 0)
    ad_sign = planet_signs.get(ad_lord, 0)
    pd_sign = planet_signs.get(pd_lord, 0)
    moon_t_sign = planet_signs.get("Moon", natal_moon_sign_idx)

    md_h = ((md_sign - natal_moon_sign_idx) % 12) + 1
    ad_h = ((ad_sign - natal_moon_sign_idx) % 12) + 1
    pd_h = ((pd_sign - natal_moon_sign_idx) % 12) + 1

    # Today's Moon geometric relation to active MD & AD transits + BAV strength
    def _moon_rel_mod(lord_sign: int) -> int:
        d = ((moon_t_sign - lord_sign) % 12) + 1
        if d in (1, 5, 9, 11):
            return 10
        if d in (2, 3, 4, 7, 10):
            return 4
        return -8

    synergy_score = 72 + _moon_rel_mod(md_sign) + (_moon_rel_mod(ad_sign) // 2) + (_moon_rel_mod(pd_sign) // 3)
    if natal_av and md_lord in natal_av.get("bhinnashtakavarga", {}):
        bav_md = int(natal_av["bhinnashtakavarga"][md_lord][md_sign])
        if bav_md >= 5:
            synergy_score += 5
        elif bav_md <= 3:
            synergy_score -= 5
    synergy_score = int(max(35, min(98, synergy_score)))

    def _pl(name: str) -> str:
        t = GOCHAR_PLANET_NAMES.get(name, (name, name, name))
        return t[1] if lang == "bn" else t[2] if lang == "hi" else t[0]

    md_name, ad_name, pd_name = _pl(md_lord), _pl(ad_lord), _pl(pd_lord)
    md_sign_name = SIGN_NAMES_ORDERED[md_sign].get(lang, SIGN_NAMES_ORDERED[md_sign]["en"])
    ad_sign_name = SIGN_NAMES_ORDERED[ad_sign].get(lang, SIGN_NAMES_ORDERED[ad_sign]["en"])
    pd_sign_name = SIGN_NAMES_ORDERED[pd_sign].get(lang, SIGN_NAMES_ORDERED[pd_sign]["en"])

    if lang == "bn":
        transit_summary = (
            f"চলমান {md_name} মহাদশা / {ad_name} অন্তর্দশা / {pd_name} প্রত্যন্তর্দশা ({end_str} পর্যন্ত, সমন্বয়: {synergy_score}%): "
            f"{md_name} {md_sign_name} রাশিতে ({_nth(md_h, 'bn')} ভাবে), {ad_name} {ad_sign_name} রাশিতে ({_nth(ad_h, 'bn')} ভাবে) ও {pd_name} {pd_sign_name} রাশিতে ({_nth(pd_h, 'bn')} ভাবে) গোচর করছে।"
        )
    elif lang == "hi":
        transit_summary = (
            f"वर्तमान {md_name} महादशा / {ad_name} अंतर्दशा / {pd_name} प्रत्यंतर ({end_str} तक, तालमेल: {synergy_score}%): "
            f"{md_name} {md_sign_name} में ({_nth(md_h, 'hi')} भाव में), {ad_name} {ad_sign_name} में ({_nth(ad_h, 'hi')} भाव में) और {pd_name} {pd_sign_name} में ({_nth(pd_h, 'hi')} भाव में) गोचररत हैं।"
        )
    else:
        transit_summary = (
            f"Active {md_lord} MD / {ad_lord} AD / {pd_lord} PD (until {end_str}, Dasha×Gochar {synergy_score}%): "
            f"{md_lord} in {md_sign_name} (H{md_h}), {ad_lord} in {ad_sign_name} (H{ad_h}), {pd_lord} in {pd_sign_name} (H{pd_h})."
        )

    return md_name, ad_name, pd_name, end_str, synergy_score, transit_summary


def _calculate_saturn_gochar(sign_idx: int, saturn_sign_idx: int, lang: Lang) -> str:
    """Calculates Saturn Sade Sati & Dhaiya status from Janma Rashi."""
    diff = (saturn_sign_idx - sign_idx) % 12 + 1
    if diff == 12:
        return "সাড়ে সাতি - ১ম পর্যায় (ব্যয় ও স্বাস্থ্য সতর্কতা)" if lang == "bn" else "साढ़े साती - प्रथम चरण (आरंभिक)" if lang == "hi" else "Sade Sati - Rising Phase (12th House)"
    elif diff == 1:
        return "সাড়ে সাতি - ২য় পর্যায় (কন্টক শনি / মধ্য পর্যায়)" if lang == "bn" else "साढ़े साती - द्वितीय चरण (मध्य / कंटक)" if lang == "hi" else "Sade Sati - Peak Phase (Janma Shani)"
    elif diff == 2:
        return "সাড়ে সাতি - ৩য় পর্যায় (নিস্তার / অবতরণ পর্ব)" if lang == "bn" else "साढ़े साती - तृतीय चरण (अंतिम)" if lang == "hi" else "Sade Sati - Setting Phase (2nd House)"
    elif diff == 4:
        return "কন্টক শনি ঢাইয়া (৪র্থ ভাব)" if lang == "bn" else "कंटक शनि ढैया (चतुर्थ भाव)" if lang == "hi" else "Kantaka Shani Dhaiya (4th House)"
    elif diff == 8:
        return "অষ্টম শনি ঢাইয়া (৮ম ভাব - অতি সতর্ক)" if lang == "bn" else "अष्टम शनि ढैया (अष्टम भाव - सतर्कता)" if lang == "hi" else "Ashtama Shani Dhaiya (8th House)"
    else:
        return "সাড়ে সাতি বা ঢাইয়া মুক্ত (সম্পূর্ণ শুভ)" if lang == "bn" else "साढ़े साती / ढैया मुक्त (शुभ)" if lang == "hi" else "Sade Sati / Dhaiya Free (Auspicious)"


def _calculate_jupiter_gochar(sign_idx: int, jupiter_sign_idx: int, lang: Lang) -> str:
    """Calculates Jupiter transit blessing or neutrality from Janma Rashi."""
    diff = (jupiter_sign_idx - sign_idx) % 12 + 1
    if diff in (2, 5, 7, 9, 11):
        return f"বৃহস্পতি অনুকূল গোচর ({_nth(diff, 'bn')} ভাব - গুরুকৃপা)" if lang == "bn" else f"बृहस्पति शुभ गोचर ({_nth(diff, 'hi')} भाव - कृपा)" if lang == "hi" else f"Jupiter Auspicious Transit ({_nth(diff, 'en')} House)"
    else:
        return f"বৃহস্পতি সাধারণ গোচর ({_nth(diff, 'bn')} ভাব)" if lang == "bn" else f"बृहस्पति सामान्य गोचर (भाव {diff})" if lang == "hi" else f"Jupiter Neutral Transit ({_nth(diff, 'en')} House)"


def _calculate_tara_bala(transit_nak_idx: int, birth_nak_idx: int) -> TaraBalaSummary:
    """Calculates classical 9-Tara Navatara Bala for any birth nakshatra against transit nakshatra."""
    count = ((transit_nak_idx - birth_nak_idx) % 27) + 1
    tara_idx = ((count - 1) % 9) + 1
    defn = TARABALA_DEFINITIONS[tara_idx - 1]

    score_map = {
        1: 65,  # Janma
        2: 95,  # Sampat
        3: 42,  # Vipat
        4: 90,  # Kshema
        5: 45,  # Pratyak
        6: 95,  # Sadhana
        7: 35,  # Naidhana / Vadha
        8: 92,  # Mitra
        9: 98,  # Param Mitra
    }

    verdict_map = {
        1: {"en": "Body & Self-Care", "bn": "শারীরিক সত্ত্বা ও আত্মরক্ষা", "hi": "शरीर और स्वास्थ्य का ध्यान"},
        2: {"en": "Great Wealth & Prosperity", "bn": "ধনসম্পদ, সমৃদ্ধি ও আর্থিক লাভ", "hi": "धन लाभ और संपन्नता"},
        3: {"en": "Hazard & Impediment", "bn": "বাধা, ক্ষতি ও সতর্কতা", "hi": "बाधा और अड़चनें"},
        4: {"en": "Well-Being & Protection", "bn": "শান্তি, মঙ্গল ও পরিবার কল্যাণ", "hi": "कल्याण, आरोग्य और सुरक्षा"},
        5: {"en": "Opposition & Enmity", "bn": "বিরোধ, বিলম্ব ও ধৈর্য", "hi": "विरोध और असफलता"},
        6: {"en": "Achievement & Mastery", "bn": "লক্ষ্যসাধন, পরীক্ষা ও সর্বসিদ্ধি", "hi": "सिद्धि और महान सफलता"},
        7: {"en": "Crisis & Danger", "bn": "সংকট, বিনাশ ও চরম সতর্কতা", "hi": "गंभीर संकट - सतर्कता आवश्यक"},
        8: {"en": "Friendship & Alliance", "bn": "বন্ধুত্ব, সৌহার্দ্য ও সহযোগিতা", "hi": "मित्रता और शुभ संबंध"},
        9: {"en": "Supreme Ally & Fortune", "bn": "পরম মিত্র, উচ্চ প্রাপ্তি ও সৌভাগ্য", "hi": "परम सौभाग्य और मनोकामना पूर्ति"},
    }

    return TaraBalaSummary(
        tara_index=tara_idx,
        tara_name=defn["name_en"],
        tara_name_bn=defn["name_bn"],
        tara_name_hi=defn["name_hi"],
        is_auspicious=defn["is_auspicious"],
        score_percent=score_map.get(tara_idx, 75),
        verdict=verdict_map[tara_idx]["en"],
        verdict_bn=verdict_map[tara_idx]["bn"],
        verdict_hi=verdict_map[tara_idx]["hi"],
        guidance=defn["significance_en"],
        guidance_bn=defn["significance_bn"],
        guidance_hi=defn["significance_hi"],
    )


_BENGALI_SOLAR_MONTHS = (
    ("Boishakh", "বৈশাখ", "वैशाख"),
    ("Joishtho", "জ্যৈষ্ঠ", "ज्येष्ठ"),
    ("Asharh", "আষাঢ়", "आषाढ़"),
    ("Shrabon", "শ্রাবণ", "श्रावण"),
    ("Bhadro", "ভাদ্র", "भाद्रपद"),
    ("Ashwin", "আশ্বিন", "आश्विन"),
    ("Kartik", "কার্তিক", "कार्तिक"),
    ("Ogrohayon", "অগ্রহায়ণ", "मार्गशीर्ष"),
    ("Poush", "পৌষ", "पौष"),
    ("Magh", "মাঘ", "माघ"),
    ("Falgun", "ফাল্গুন", "फाल्गुन"),
    ("Choitro", "চৈত্র", "चैत्र"),
)


def _compute_solar_sankranti_day(
    jd_sunrise: float,
    sun_lon: float,
    sun_sign_idx: int,
    lang: Lang,
) -> str:
    """Computes exact Nirayana solar month and day count since Sankranti."""
    deg_in_sign = sun_lon % 30.0
    target_deg = (sun_sign_idx * 30.0) % 360.0

    def _signed_diff(lon_val: float) -> float:
        d = (lon_val - target_deg + 180.0) % 360.0 - 180.0
        return d

    lo = jd_sunrise - max(1.0, (deg_in_sign / 0.96) + 2.0)
    hi = jd_sunrise
    ingress_jd = jd_sunrise - (deg_in_sign / 0.9856)
    try:
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            s_lon = float(swe.calc_ut(mid, swe.SUN, swe.FLG_SIDEREAL)[0][0]) % 360.0
            if _signed_diff(s_lon) >= 0.0:
                hi = mid
            else:
                lo = mid
        ingress_jd = 0.5 * (lo + hi)
    except Exception:
        pass

    solar_day = max(1, min(32, int(math.floor(jd_sunrise - ingress_jd)) + 1))
    lang_i = 1 if lang == "bn" else 2 if lang == "hi" else 0
    m_name = _BENGALI_SOLAR_MONTHS[sun_sign_idx % 12][lang_i]
    return f"{m_name} {solar_day}"


def _calculate_12_lagna_timings(
    jd_sunrise: float,
    lat: float,
    lon: float,
    tz_offset: float,
    lang: Lang,
) -> list[dict[str, Any]]:
    """Computes sunrise-to-next-sunrise 12 Udaya Lagna Pravesh intervals at observer coords."""
    try:
        if abs(float(lat)) >= 66.5:
            return []
        t0 = jd_sunrise
        _, ascmc0 = swe.houses_ex(t0, lat, lon, b"W", swe.FLG_SIDEREAL)
        curr_sign = int((float(ascmc0[0]) % 360.0) / 30.0) % 12
    except Exception:
        return []

    def _asc_sign(t_jd: float) -> int:
        _, asc_arr = swe.houses_ex(t_jd, lat, lon, b"W", swe.FLG_SIDEREAL)
        return int((float(asc_arr[0]) % 360.0) / 30.0) % 12

    results: list[dict[str, Any]] = []
    start_jd = jd_sunrise
    prev_t = jd_sunrise
    prev_s = curr_sign
    step = 1.0 / 96.0  # 15 minutes
    max_jd = jd_sunrise + 1.05
    t = jd_sunrise + step

    while t <= max_jd and len(results) < 12:
        try:
            s_now = _asc_sign(t)
        except Exception:
            break
        if s_now != prev_s:
            lo, hi = prev_t, t
            for _ in range(12):
                mid = 0.5 * (lo + hi)
                if _asc_sign(mid) == prev_s:
                    lo = mid
                else:
                    hi = mid
            cross_jd = 0.5 * (lo + hi)
            _, _, _, sh = swe.revjul(start_jd + tz_offset / 24.0)
            _, _, _, eh = swe.revjul(cross_jd + tz_offset / 24.0)
            sign_meta = SIGN_NAMES_ORDERED[prev_s % 12]
            lord_en = sign_meta["lord"]
            lang_i = 1 if lang == "bn" else 2 if lang == "hi" else 0
            lord_loc = GOCHAR_PLANET_NAMES.get(lord_en, (lord_en, lord_en, lord_en))[lang_i]
            results.append({
                "sign_index": prev_s % 12,
                "sign_name": sign_meta.get(lang, sign_meta["en"]),
                "lord": lord_loc,
                "start_time": _fmt_time_str(sh),
                "end_time": _fmt_time_str(eh),
                "is_udaya_lagna": len(results) == 0,
            })
            start_jd = cross_jd
            prev_s = s_now
        prev_t = t
        t += step

    return results


# Keyed by amanta month, so a dark-half name is the one the purnimanta calendar gives the
# month after: the dark half of amanta Margashirsha holds Pausha's Saphala Ekadashi.
_EKADASHI_NAMES: dict[tuple[int, bool], tuple[str, str, str]] = {
    (0, True): ("Kamada Ekadashi", "কামদা একাদশী ব্রত", "कामदा एकादशी व्रत"),
    (0, False): ("Varuthini Ekadashi", "বরূথিনী একাদশী ব্রত", "वरूथिनी एकादशी व्रत"),
    (1, True): ("Mohini Ekadashi", "মোহিনী একাদশী ব্রত", "मोहिनी एकादशी व्रत"),
    (1, False): ("Apara Ekadashi", "অপরা একাদশী ব্রত", "अपरा एकादशी व्रत"),
    (2, True): ("Nirjala Ekadashi", "নির্জলা (ভীম) একাদশী ব্রত", "निर्जला एकादशी व्रत"),
    (2, False): ("Yogini Ekadashi", "যোগিনী একাদশী ব্রত", "योगिनी एकादशी व्रत"),
    (3, True): ("Devshayani Ekadashi", "দেবশয়নী একাদশী ব্রত", "देवशयनी एकादशी व्रत"),
    (3, False): ("Kamika Ekadashi", "কামিকা একাদশী ব্রত", "कामिका एकादशी व्रत"),
    (4, True): ("Shravana Putrada Ekadashi", "পবিত্রা (পুত্রদা) একাদশী ব্রত", "श्रावण पुत्रदा एकादशी व्रत"),
    (4, False): ("Aja Ekadashi", "অজা একাদশী ব্রত", "अजा एकादशी व्रत"),
    (5, True): ("Parivartini (Parsva) Ekadashi", "পার্শ্ব পরিবর্তিনী একাদশী ব্রত", "परिवर्तिनी एकादशी व्रत"),
    (5, False): ("Indira Ekadashi", "ইন্দিরা একাদশী ব্রত", "इंदिरा एकादशी व्रत"),
    (6, True): ("Papankusha Ekadashi", "পাশাঙ্কুশা একাদশী ব্রত", "पापांकुशा एकादशी व्रत"),
    (6, False): ("Rama Ekadashi", "রমা একাদশী ব্রত", "रमा एकादशी व्रत"),
    (7, True): ("Devutthana Ekadashi", "দেবউত্থান (প্রবোধিনী) একাদশী ব্রত", "देवउत्थान (प्रबोधिनी) एकादशी व्रत"),
    (7, False): ("Utpanna Ekadashi", "উৎপন্না একাদশী ব্রত", "उत्पन्ना एकादशी व्रत"),
    (8, True): ("Mokshada Ekadashi", "মোক্ষদা একাদশী ব্রত", "मोक्षदा एकादशी व्रत"),
    (8, False): ("Saphala Ekadashi", "সফলা একাদশী ব্রত", "सफला एकादशी व्रत"),
    (9, True): ("Pausha Putrada Ekadashi", "পৌষ পুত্রদা একাদশী ব্রত", "पौष पुत्रदा एकादशी व्रत"),
    (9, False): ("Shattila Ekadashi", "ষট্তিলা একাদশী ব্রত", "षटतिला एकादशी व्रत"),
    (10, True): ("Jaya Ekadashi", "জয়া (ভৈমী) একাদশী ব্রত", "जया एकादशी व्रत"),
    (10, False): ("Vijaya Ekadashi", "বিজয়া একাদশী ব্রত", "विजया एकादशी व्रत"),
    (11, True): ("Amalaki Ekadashi", "আমলকী একাদশী ব্রত", "आमलकी एकादशी व्रत"),
    (11, False): ("Papamochani Ekadashi", "পাপমোচনী একাদশী ব্রত", "पापमोचनी एकादशी व्रत"),
}


def _build_daily_vrat_and_festivals(
    cal_yr: int,
    target_date_dt: Any,
    sun_deg_in_sign: float,
    tithi_idx_int: int,
    within_t: int,
    amanta_idx: int,
    sunrise_h: float,
    sunset_h: float,
    midday_h: float,
    next_sunrise_h: float,
    moonrise_time: str,
    tithi_name: str,
    paksha_name: str,
    lang: Lang,
    latitude: float,
    longitude: float,
    tz_offset: float,
    ayanamsa: str,
) -> tuple[str, dict[str, Any] | None, list[dict[str, str]]]:
    """Builds today's festival/vrat/Ekadashi Parana + Puja Vidhi + next 5 upcoming festivals."""
    from app.services.astrology.festival_calculator import (
        calculate_festivals_for_year,
        get_upcoming_festivals,
        offset_zone_name,
    )

    # Sunset, moonrise and Nishita belong to the reader's own place, and so do the festivals' times.
    place = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone_name": offset_zone_name(tz_offset),
        "ayanamsa": ayanamsa,
    }
    daily_vrat_str = ""
    details: dict[str, Any] | None = None
    upcoming_list: list[dict[str, str]] = []
    calendar_read = False

    try:
        todays_fests = [
            f for f in calculate_festivals_for_year(cal_yr, target_date_dt, **place)
            if f.date == target_date_dt.isoformat()
        ]
        calendar_read = True
        if todays_fests:
            f0 = todays_fests[0]
            daily_vrat_str = " · ".join(f.name.get(lang, f.name.get("en", "")) for f in todays_fests)
            details = {
                "name": f0.name.get(lang, f0.name.get("en", "")),
                "category": f0.category or "festival",
                "tithi_desc": f0.tithi.get(lang, f0.tithi.get("en", "")) or tithi_name,
                "muhurat": f0.muhurat.get(lang, f0.muhurat.get("en", "")),
                "parana_time": f0.parana.get(lang, f0.parana.get("en", "")),
                "shloka": f0.shloka or "",
                "desc": f0.desc.get(lang, f0.desc.get("en", "")),
                "rituals": f0.rituals.get(lang, f0.rituals.get("en", []))[:5],
            }
        else:
            for up in get_upcoming_festivals(target_date_dt, limit=5, **place):
                if up.days_remaining == 0 and not todays_fests:
                    continue
                upcoming_list.append({
                    "id": up.id,
                    "name": up.name.get(lang, up.name.get("en", "")),
                    "date": up.date,
                    "date_formatted": up.date_formatted.get(lang, up.date),
                    "tithi": up.tithi.get(lang, up.tithi.get("en", "")),
                    "category": up.category or "festival",
                    "days_remaining": str(up.days_remaining),
                })
        if todays_fests:
            for up in get_upcoming_festivals(target_date_dt, limit=5, **place):
                upcoming_list.append({
                    "id": up.id,
                    "name": up.name.get(lang, up.name.get("en", "")),
                    "date": up.date,
                    "date_formatted": up.date_formatted.get(lang, up.date),
                    "tithi": up.tithi.get(lang, up.tithi.get("en", "")),
                    "category": up.category or "festival",
                    "days_remaining": str(up.days_remaining),
                })
    except Exception as exc:
        logger.debug(f"Festival lookup skipped in panchang: {exc}")

    # The calendar holds every Ekadashi, Pradosh, Chaturthi, Shivaratri and Sankranti on its proper
    # day. Reading the sunrise tithi again would show the same vrat a second time, the day after.
    if details is None and not calendar_read:
        if within_t == 11:
            is_shukla_ek = tithi_idx_int <= 15
            ek_tri = _EKADASHI_NAMES.get(
                (amanta_idx % 12, is_shukla_ek),
                ("Ekadashi Vrat", "একাদশী ব্রত", "एकादशी व्रत"),
            )
            ek_i = 1 if lang == "bn" else 2 if lang == "hi" else 0
            daily_vrat_str = ek_tri[ek_i]
            parana_win = f"{_fmt_time_str(next_sunrise_h)} – {_fmt_time_str(next_sunrise_h + 2.4)}"
            details = {
                "name": f"{daily_vrat_str} ({paksha_name})",
                "category": "ekadashi",
                "tithi_desc": f"{paksha_name} · {tithi_name}",
                "muhurat": f"{_fmt_time_str(sunrise_h)} – {_fmt_time_str(sunrise_h + 2.0)}",
                "parana_time": {
                    "en": f"Next Day Dwadashi Parana: {parana_win}",
                    "bn": f"পরদিন দ্বাদশী পারণ: {parana_win}",
                    "hi": f"अगले दिन द्वादशी पारण: {parana_win}",
                }[lang],
                "shloka": "॥ ॐ नमो भगवते वासुदेवाय ॥",
                "desc": {
                    "en": "Sacred day dedicated to Lord Vishnu; grain-free fasting & Tulsi worship purify karma.",
                    "bn": "ভগবান বিষ্ণুর পরম পবিত্র উপবাস তিথি; অন্ন বর্জন ও তুলসী অর্চনায় সর্বপাপ ক্ষয় হয়।",
                    "hi": "भगवान विष्णु को समर्पित पावन व्रत; अन्न त्याग एवं तुलसी पूजन से पुण्य फल प्राप्त होता है।",
                }[lang],
                "rituals": {
                    "en": [
                        "Bathe early before sunrise and take Vrat Sankalpa remembering Lord Hari",
                        "Offer yellow flowers, Tulsi leaves, Panchamrit and fruit to Lord Vishnu",
                        "Abstain from rice, grains and tamasic food; chant Vishnu Sahasranama",
                        f"Break fast peacefully during Dwadashi Parana ({parana_win}) after morning charity",
                    ],
                    "bn": [
                        "প্রাতঃস্নান সেরে শুদ্ধ চিত্তে শ্রীহরির উদ্দেশ্যে একাদশী ব্রত সংকল্প গ্রহণ করুন",
                        "ভগবান বিষ্ণুকে তুলসীপত্র, পঞ্চামৃত, হলুদ ফুল ও ফল-নৈবেদ্য অর্পণ করুন",
                        "সমস্ত অন্ন (চাল-গম) ও তামসিক খাদ্য বর্জন করে হরিনাম ও গীতাপাঠ করুন",
                        f"পরদিন দ্বাদশী পারণ সময়ে ({parana_win}) ব্রাহ্মণ বা দুঃস্থকে দান করে উপবাস ভঙ্গ করুন",
                    ],
                    "hi": [
                        "प्रातः स्नान कर श्रीहरि का स्मरण करते हुए एकादशी व्रत का संकल्प लें",
                        "भगवान विष्णु को तुलसी दल, पंचामृत, पीले पुष्प और फल अर्पित करें",
                        "चावल व अन्न का त्याग करें तथा विष्णु सहस्रनाम या भगवद्गीता का पाठ करें",
                        f"अगले दिन द्वादशी पारण समय ({parana_win}) में दान देकर व्रत का पारण करें",
                    ],
                }[lang],
            }
        elif within_t == 13:
            daily_vrat_str = {"en": "Pradosh Vrat", "bn": "প্রদোষ ব্রত", "hi": "प्रदोष व्रत"}[lang]
            pradosh_win = f"{_fmt_time_str(sunset_h - 0.75)} – {_fmt_time_str(sunset_h + 0.75)}"
            details = {
                "name": f"{daily_vrat_str} ({paksha_name})",
                "category": "pradosh",
                "tithi_desc": f"{paksha_name} · {tithi_name}",
                "muhurat": pradosh_win,
                "parana_time": "",
                "shloka": "॥ ॐ नमः शिवाय ॥ कर्पूरगौरं करुणावतारं संसारसारं भुजगेन्द्रहारम् ॥",
                "desc": {
                    "en": "Twilight worship of Lord Shiva & Goddess Parvati during Pradosh Kaal removes chronic obstacles.",
                    "bn": "সন্ধ্যাকালীন প্রদোষ মুহূর্তে শিব-পার্বতীর আরাধনায় দীর্ঘদিনের বাধা, ঋণ ও রোগমুক্তি হয়।",
                    "hi": "संध्या प्रदोष काल में भगवान शिव व माता पार्वती के पूजन से संकट, ऋण और दोषों का नाश होता है।",
                }[lang],
                "rituals": {
                    "en": [
                        "Fast calmly or take satvik fruit diet through the daytime",
                        f"Perform Shiva Abhishekam with Belpatra, raw milk & Ganga jal in Pradosh Kaal ({pradosh_win})",
                        "Light a pure cow-ghee lamp and recite Shiva Chalisa or Maha Mrityunjaya Mantra",
                    ],
                    "bn": [
                        "সাত্ত্বিক সংযম ও ফলাহার সহ দিন অতিবাহিত করুন",
                        f"সন্ধ্যা প্রদোষ কালে ({pradosh_win}) শিবলিঙ্গে বিল্বপত্র, কাঁচা দুধ ও জলাভিষেক করুন",
                        "শুদ্ধ ঘিয়ের প্রদীপ জ্বালিয়ে মহামৃত্যুঞ্জয় মন্ত্র ও শিবস্তোত্র পাঠ করুন",
                    ],
                    "hi": [
                        "दिन भर सात्विक नियम और फलाहार का पालन करें",
                        f"प्रदोष काल ({pradosh_win}) में शिवलिंग पर बेलपत्र, कच्चा दूध व जल चढ़ाएं",
                        "शुद्ध घी का दीपक जलाकर शिव चालीसा या महामृत्युंजय मंत्र का जप करें",
                    ],
                }[lang],
            }
        elif within_t == 4:
            is_sankashti = tithi_idx_int > 15
            daily_vrat_str = (
                {"en": "Sankashti Chaturthi Vrat", "bn": "সংকষ্টী চতুর্থী ব্রত", "hi": "संकष्टी चतुर्थी व्रत"}[lang]
                if is_sankashti
                else {"en": "Vinayaka Chaturthi Vrat", "bn": "বিনায়ক চতুর্থী ব্রত", "hi": "विनायक चतुर्थी व्रत"}[lang]
            )
            moonrise_word = {"en": "Moonrise", "bn": "চন্দ্রোদয়", "hi": "चंद्रोदय"}[lang]
            moon_note = f" · {moonrise_word}: {moonrise_time}" if (is_sankashti and moonrise_time) else ""
            details = {
                "name": daily_vrat_str,
                "category": "chaturthi",
                "tithi_desc": f"{paksha_name} · {tithi_name}{moon_note}",
                "muhurat": moonrise_time if (is_sankashti and moonrise_time) else f"{_fmt_time_str(midday_h - 1.0)} – {_fmt_time_str(midday_h + 1.0)}",
                "parana_time": "",
                "shloka": "॥ वक्रतुण्ड महाकाय सूर्यकोटि समप्रभ । निर्विघ्नं कुरु मे देव सर्वकार्येषु सर्वदा ॥",
                "desc": {
                    "en": "Sacred day of Lord Ganesha; removes financial, legal and career hurdles.",
                    "bn": "বিঘ্নহর্তা শ্রীগণেশের ব্রত; কর্ম ও অর্থনৈতিক বাধা দূর করতে অত্যন্ত ফলদায়ক।",
                    "hi": "विघ्नहर्ता श्री गणेश की विशेष तिथि; कार्य, धन व जीवन की बाधाओं को दूर करती है।",
                }[lang],
                "rituals": {
                    "en": [
                        "Offer 21 Durva grass blades, red hibiscus & Modak/besan laddu to Lord Ganesha",
                        "Recite Sankatanashan Ganesha Stotram",
                        "Offer Arghya to the rising Moon (for Sankashti) with milk and Akshat before evening meal" if is_sankashti else "Seek Ganesha's blessings at midday for new initiatives",
                    ],
                    "bn": [
                        "শ্রীগণেশকে ২১টি দূর্বা, রক্তজবা ফুল ও মোদক/লাড্ডু অর্পণ করুন",
                        "সংকটনাশন গণেশ স্তোত্র পাঠ করুন",
                        "সন্ধ্যায় চন্দ্রোদয়ের পর চন্দ্রকে অর্ঘ্য দান করে প্রসাদ গ্রহণ করুন" if is_sankashti else "মধ্যাহ্নে গণেশ পূজা করে শুভ কাজের সংকল্প নিন",
                    ],
                    "hi": [
                        "श्री गणेश जी को 21 दूर्वा, लाल पुष्प और मोदक/लड्डू अर्पित करें",
                        "संकटनाशन गणेश स्तोत्र का पाठ करें",
                        "रात्रि में चंद्रोदय के पश्चात चंद्रमा को अर्घ्य देकर व्रत खोलें" if is_sankashti else "मध्याह्न काल में गणेश पूजन कर नए कार्य का संकल्प लें",
                    ],
                }[lang],
            }
        elif tithi_idx_int == 29:
            daily_vrat_str = {"en": "Masik Shivaratri", "bn": "মাসিক শিবরাত্রি", "hi": "मासिक शिवरात्रि"}[lang]
            nishita_win = f"{_fmt_time_str((midday_h + 11.6) % 24.0)} – {_fmt_time_str((midday_h + 12.4) % 24.0)}"
            details = {
                "name": daily_vrat_str,
                "category": "shivaratri",
                "tithi_desc": f"{paksha_name} · {tithi_name}",
                "muhurat": nishita_win,
                "parana_time": "",
                "shloka": "॥ ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम् ॥",
                "desc": {
                    "en": "Krishna Chaturdashi sacred night dedicated to Shiva meditation & Nishita Puja.",
                    "bn": "কৃষ্ণ চতুর্দশীর পবিত্র শিবরাত্রি তিথি — নিশীথ কালে শিব আরাধনায় মানসিক শান্তি ও পুণ্য লাভ।",
                    "hi": "कृष्ण चतुर्दशी की पावन रात्रि — निशीथ काल में शिव पूजन से मानसिक शांति व सिद्धि प्राप्त होती है।",
                }[lang],
                "rituals": {
                    "en": [
                        f"Observe evening prayer & Nishita Kaal Shivling Abhishekam ({nishita_win})",
                        "Offer Bilva leaves, honey and pure water while chanting Om Namah Shivaya",
                    ],
                    "bn": [
                        f"সন্ধ্যায় ও নিশীথ কালে ({nishita_win}) শিবলিঙ্গে বিল্বপত্র ও জলাভিষেক করুন",
                        "পঞ্চাক্ষর মন্ত্র 'ওঁ নমঃ শিবায়' ১০৮ বার জপ করুন",
                    ],
                    "hi": [
                        f"संध्या व निशीथ काल ({nishita_win}) में शिवलिंग पर बेलपत्र और जल अर्पित करें",
                        "'ॐ नमः शिवाय' पंचाक्षरी मंत्र की एक माला जप करें",
                    ],
                }[lang],
            }
        elif sun_deg_in_sign < 1.0:
            daily_vrat_str = {"en": "Solar Sankranti Punya Kaal", "bn": "সৌর সংক্রান্তি পুণ্যকাল", "hi": "सौर संक्रांति पुण्य काल"}[lang]
            details = {
                "name": daily_vrat_str,
                "category": "sankranti",
                "tithi_desc": tithi_name,
                "muhurat": f"{_fmt_time_str(sunrise_h)} – {_fmt_time_str(sunset_h)}",
                "parana_time": "",
                "shloka": "॥ ॐ घृणि सूर्याय नमः ॥",
                "desc": {
                    "en": "Auspicious Surya Rashi transition day; charity, holy bath and Surya Arghya carry 100x merit.",
                    "bn": "সূর্যের নতুন রাশিতে গমনকাল (সংক্রান্তি); পুণ্যস্নান, তিল-অন্ন দান ও সূর্য অর্ঘ্য বিশেষ ফলপ্রদ।",
                    "hi": "सूर्य के राशि परिवर्तन का पावन दिन; पुण्य स्नान, सूर्य अर्घ्य व दान अक्षय पुण्य देता है।",
                }[lang],
                "rituals": {
                    "en": [
                        "Offer morning water (Arghya) to rising Sun in a copper vessel",
                        "Donate sesame seeds, grains or seasonal food to the needy",
                    ],
                    "bn": [
                        "তামার পাত্রে সূর্যদেবকে অর্ঘ্য দান ও গায়ত্রী জপ করুন",
                        "তিল, শস্য বা সাত্ত্বিক খাদ্য দুঃস্থদের দান করুন",
                    ],
                    "hi": [
                        "तांबे के लोटे से उगते सूर्य को अर्घ्य अर्पित करें",
                        "तिल, अन्न व वस्त्र का यथाशक्ति दान करें",
                    ],
                }[lang],
            }
        elif tithi_idx_int in (15, 30):
            is_purnima = tithi_idx_int == 15
            daily_vrat_str = (
                {"en": "Purnima Vrat & Satyanarayana Puja", "bn": "পূর্ণিমা ব্রত ও সত্যনারায়ণ পূজা", "hi": "पूर्णिमा व्रत एवं सत्यनारायण पूजा"}[lang]
                if is_purnima
                else {"en": "Amavasya Pitru Tarpan", "bn": "অমাবস্যা ও পিতৃতর্পণ", "hi": "अमावस्या एवं पितृ तर्पण"}[lang]
            )
            details = {
                "name": daily_vrat_str,
                "category": "purnima" if is_purnima else "amavasya",
                "tithi_desc": f"{paksha_name} · {tithi_name}",
                "muhurat": f"{_fmt_time_str(sunrise_h)} – {_fmt_time_str(midday_h)}",
                "parana_time": "",
                "shloka": "॥ ॐ नमो भगवते वासुदेवाय ॥" if is_purnima else "॥ ॐ पितृभ्यः स्वधायिभ्यः स्वधा नमः ॥",
                "desc": {
                    "en": "Full Moon auspiciousness ideal for Satyanarayana Katha, moon meditation & charity." if is_purnima else "Sacred New Moon dedicated to ancestor tarpan, black sesame charity and reflection.",
                    "bn": "পূর্ণিমার পূর্ণ চন্দ্রবলে সত্যনারায়ণ পূজা ও ব্রত অত্যন্ত শুভ।" if is_purnima else "অমাবস্যা তিথিতে পিতৃতর্পণ, তিল-জল দান ও শান্তির জন্য বিশেষ উপযোগী।",
                    "hi": "पूर्णिमा के पूर्ण चंद्र बल में सत्यनारायण कथा व दान अत्यंत कल्याणकारी है।" if is_purnima else "अमावस्या तिथि पितृ तर्पण, तिल-दान और पूर्वजों के स्मरण के लिए पावन है।",
                }[lang],
                "rituals": {
                    "en": (
                        ["Perform Satyanarayana Puja & read Katha", "Offer Kheer prasad & Chandra Arghya at moonrise"]
                        if is_purnima
                        else ["Offer water with black sesame facing South remembering ancestors", "Light mustard oil lamp beneath a Peepal tree in the evening"]
                    ),
                    "bn": (
                        ["সত্যনারায়ণ পূজা ও সিন্নি/পঞ্চামৃত নিবেদন করুন", "সন্ধ্যায় চন্দ্রোদয়ের পর অর্ঘ্য ও প্রদীপ দান করুন"]
                        if is_purnima
                        else ["দক্ষিণমুখী হয়ে কালো তিলসহ পিতৃপুরুষদের উদ্দেশ্যে জল তর্পণ করুন", "সন্ধ্যায় অশ্বত্থ গাছের নিচে সরিষার তেলের প্রদীপ জ্বালান"]
                    ),
                    "hi": (
                        ["सत्यनारायण भगवान का पूजन व कथा श्रवण करें", "रात्रि में चंद्रमा को अर्घ्य देकर खीर का प्रसाद अर्पित करें"]
                        if is_purnima
                        else ["दक्षिण दिशा की ओर मुख कर काले तिल व जल से पितृ तर्पण करें", "संध्या के समय पीपल वृक्ष के नीचे सरसों के तेल का दीपक जलाएं"]
                    ),
                }[lang],
            }

    return daily_vrat_str, details, upcoming_list


def _build_milestone_compatibility(
    weekday_en: str,
    weekday_local: str,
    tithi_name: str,
    within_t: int,
    tithi_idx_int: int,
    nak_name: str,
    nak_name_en: str,
    is_bhadra: bool,
    is_panchak: bool,
    is_gandamoola: bool,
    guru_asta: bool,
    shukra_asta: bool,
    budha_asta: bool,
    lang: Lang,
    sun_lon: float,
    moon_lon: float,
    bhadra_kaal: str = "",
) -> list[dict[str, Any]]:
    """Evaluates today's compatibility across key life ceremonies via shared muhurat evaluator."""
    out: list[dict[str, Any]] = []
    for m in MILESTONES_CANON:
        m_name = m["name"].get(lang, m["name"]["en"])
        compat, reason_tri = evaluate_milestone_compatibility(
            milestone=m,
            weekday_en=weekday_en,
            weekday_local=weekday_local,
            tithi_name=tithi_name,
            tithi_within=within_t,
            tithi_idx=tithi_idx_int,
            nak_name=nak_name,
            nak_name_en=nak_name_en,
            is_bhadra=is_bhadra,
            is_panchak=is_panchak,
            is_gandamoola=is_gandamoola,
            guru_asta=guru_asta,
            shukra_asta=shukra_asta,
            budha_asta=budha_asta,
            season=ceremony_block(str(m["id"]), sun_lon, moon_lon),
            bhadra_kaal=bhadra_kaal,
            lang=lang,
        )
        out.append({
            "id": m["id"],
            "name": m_name,
            "today_compatibility": compat,
            "today_reason": reason_tri[lang],
            "best_choghadiya": localize_choghadiya_list(m.get("best_choghadiya", ""), lang),
            "shloka": m.get("shloka", ""),
        })
    return out


def _build_personalized_panchang(
    birth_nak_idx: int | None,
    birth_rashi_idx: int | None,
    today_nak_idx: int,
    today_moon_sign_idx: int,
    weekday_idx: int,
    tithi_idx: int,
    today_nak_name: str,
    today_moon_sign_name: str,
    amanta_idx: int,
    lang: Lang,
) -> dict[str, Any] | None:
    """Computes Personalised Tarabala, Chandrabala, and Ghataka Chakra for user's Janma Nakshatra / Janma Rashi."""
    if birth_nak_idx is None and birth_rashi_idx is None:
        return None

    inferred_rashi_idx = birth_rashi_idx
    if inferred_rashi_idx is None and birth_nak_idx is not None:
        bm = NAKSHATRAS_MASTER[birth_nak_idx % len(NAKSHATRAS_MASTER)]
        padas = bm.get("padas") or []
        if padas and padas[0].get("rashi_idx") is not None:
            inferred_rashi_idx = int(padas[0]["rashi_idx"]) % 12

    tarabala_data: dict[str, Any] | None = None
    if birth_nak_idx is not None and 0 <= birth_nak_idx < len(NAKSHATRAS_MASTER):
        t_res = _calculate_tara_bala(today_nak_idx, birth_nak_idx)
        bm = NAKSHATRAS_MASTER[birth_nak_idx]
        tarabala_data = {
            "birth_nakshatra": bm.get(f"name_{lang}", bm["name_en"]),
            "today_nakshatra": today_nak_name,
            "tara_number": t_res.tara_index,
            "tara_name": t_res.tara_name_bn if lang == "bn" else t_res.tara_name_hi if lang == "hi" else t_res.tara_name,
            "is_auspicious": t_res.is_auspicious,
            "score_percent": t_res.score_percent,
            "verdict": t_res.verdict_bn if lang == "bn" else t_res.verdict_hi if lang == "hi" else t_res.verdict,
            "guidance": t_res.guidance_bn if lang == "bn" else t_res.guidance_hi if lang == "hi" else t_res.guidance,
        }

    chandrabala_data: dict[str, Any] | None = None
    ghataka_data: dict[str, Any] | None = None
    if inferred_rashi_idx is not None:
        house_from_janma = ((today_moon_sign_idx - inferred_rashi_idx) % 12) + 1
        is_fav_cb = house_from_janma in (1, 3, 6, 7, 10, 11)
        is_candrashtama = house_from_janma == 8
        birth_rashi_meta = SIGN_NAMES_ORDERED[inferred_rashi_idx % 12]
        birth_rashi_loc = birth_rashi_meta.get(lang, birth_rashi_meta["en"])
        if is_candrashtama:
            cb_verdict = {
                "en": f"Chandrashtama Alert (Moon in 8th from {birth_rashi_loc}): Avoid risky travel, arguments & new commitments today.",
                "bn": f"চন্দ্রাষ্টম সতর্কতা ({birth_rashi_loc} থেকে ৮ নম্বর ঘরে চন্দ্র): আজ ঝুঁকিপূর্ণ যাত্রা, বিবাদ ও বড় সিদ্ধান্ত এড়িয়ে চলুন।",
                "hi": f"चंद्राष्टम चेतावनी ({birth_rashi_loc} से 8 नंबर भाव में चंद्र): आज जोखिम भरे निर्णय, विवाद व नई शुरुआत से बचें।",
            }[lang]
        elif is_fav_cb:
            cb_verdict = {
                "en": f"Strong Chandrabala (House {house_from_janma} from {birth_rashi_loc}): Supportive lunar strength for decisions & travel.",
                "bn": f"শুভ চন্দ্রবল ({birth_rashi_loc} থেকে {house_from_janma} নম্বর ঘরে চন্দ্র): সিদ্ধান্ত, কাজ ও যাত্রার জন্য চমৎকার অনুকূল দিন।",
                "hi": f"उत्तम चंद्रबल ({birth_rashi_loc} से {house_from_janma} नंबर भाव में चंद्र): नए कार्य, यात्रा व निर्णयों के लिए शुभ दिन।",
            }[lang]
        else:
            cb_verdict = {
                "en": f"Moderate Chandrabala (House {house_from_janma} from {birth_rashi_loc}): Proceed steadily during auspicious Hora/Choghadiya.",
                "bn": f"মধ্যম চন্দ্রবল ({birth_rashi_loc} থেকে {house_from_janma} নম্বর ঘরে চন্দ্র): শুভ হোরা বা অভিজিৎ মুহূর্তে কাজ করুন।",
                "hi": f"मध्यम चंद्रबल ({birth_rashi_loc} से {house_from_janma} नंबर भाव में चंद्र): शुभ होरा या अभिजित मुहूर्त में कार्य करें।",
            }[lang]

        chandrabala_data = {
            "birth_rashi": birth_rashi_loc,
            "today_moon_rashi": today_moon_sign_name,
            "house_from_janma": house_from_janma,
            "is_favorable": is_fav_cb,
            "is_chandrashtama": is_candrashtama,
            "verdict": cb_verdict,
        }

        from app.services.astrology.vedic_advanced_charts import calculate_ghat_chakra, ghataka_active

        ghat = calculate_ghat_chakra(inferred_rashi_idx, lang=lang)

        def pick3(en: str, bn: str, hi: str) -> str:
            return bn if lang == "bn" else hi if lang == "hi" else en

        ghataka_names = {
            "vara": pick3("Ghataka Vara", "ঘাতক বার", "घातक वार"),
            "tithi": pick3("Ghataka Tithi", "ঘাতক তিথি", "घातक तिथि"),
            "nakshatra": pick3("Ghataka Nakshatra", "ঘাতক নক্ষত্র", "घातक नक्षत्र"),
            "chandra": pick3("Ghataka Chandra", "ঘাতক চন্দ্র", "घातक चंद्र"),
            "maasa": pick3("Ghataka Maasa", "ঘাতক মাস", "घातक मास"),
        }
        active_keys = ghataka_active(
            inferred_rashi_idx,
            weekday=weekday_idx,
            tithi=tithi_idx,
            nakshatra=today_nak_idx,
            moon_sign=today_moon_sign_idx,
            amanta_month=amanta_idx,
        )
        active_triggers = [f"{ghataka_names[key]} ({ghat[key]})" for key in active_keys]

        ghataka_data = {
            **ghat,
            "active_keys": active_keys,
            "active_triggers": active_triggers,
            "is_ghataka_today": len(active_triggers) > 0,
        }

    return {
        "tarabala": tarabala_data,
        "chandrabala": chandrabala_data,
        "ghataka_chakra": ghataka_data,
    }


from app.core.lru import TTLLRUCache

_DAILY_HOROSCOPE_CACHE: TTLLRUCache[str, DailyHoroscopeResponse] = TTLLRUCache(
    maxsize=24, ttl_seconds=300.0
)


def _planet_in(name: str, lang: str) -> str:
    if name == "Lagna":
        return "লগ্ন" if lang == "bn" else "लग्न" if lang == "hi" else "Lagna"
    names = GOCHAR_PLANET_NAMES.get(name, (name, name, name))
    return names[1] if lang == "bn" else names[2] if lang == "hi" else names[0]


def _sanskrit_in(text: str, lang: str) -> str:
    """A mantra stored in Bengali letters, in Devanagari for every other reader."""
    return text if lang == "bn" else bengali_to_devanagari(text)


def _sign_stars(sign_idx: int, transit_nak_idx: int, lang: str) -> list[dict[str, Any]]:
    """The two or three birth stars of a sign, each with its own Tara today and its share in quarters."""
    stars: list[dict[str, Any]] = []
    for pada in range(sign_idx * 9, sign_idx * 9 + 9):
        nak = pada // 4
        if stars and stars[-1]["nakshatra_index"] == nak:
            stars[-1]["padas"] += 1
            continue
        tara = _calculate_tara_bala(transit_nak_idx, nak)
        master = NAKSHATRAS_MASTER[nak]
        stars.append({
            "nakshatra_index": nak,
            "name": master.get(f"name_{lang}", master["name_en"]),
            "padas": 1,
            "tara_index": tara.tara_index,
            "tara_name": getattr(tara, f"tara_name_{lang}", tara.tara_name),
            "verdict": getattr(tara, f"verdict_{lang}", tara.verdict),
            "is_auspicious": tara.is_auspicious,
            "score_percent": tara.score_percent,
        })
    return stars


def _tara_points(tara_index: int) -> int:
    """What a Tara adds to or takes from the day's score."""
    if tara_index in (2, 6, 9):
        return 5
    if tara_index in (4, 8):
        return 3
    if tara_index in (3, 5):
        return -5
    return -8 if tara_index == 7 else 0


def calculate_daily_horoscope(payload: DailyHoroscopeRequest) -> DailyHoroscopeResponse:
    """Computes complete 100% in-house Daily Horoscope with Vedic Horas, Gochar Vedha, & Personalization."""
    _require_swisseph()

    lang: Lang = payload.language or "en"
    tz_offset = payload.timezone if payload.timezone is not None else 5.5

    # Determine target date (and enforce Sunrise-to-Sunrise Vedic Vara when requesting "right now" without explicit date)
    has_explicit_date = bool(payload.date and payload.date.strip())
    if has_explicit_date:
        try:
            target_date = datetime.strptime(payload.date.strip(), "%Y-%m-%d")
        except ValueError:
            has_explicit_date = False
            target_date = datetime.now(timezone(timedelta(hours=tz_offset)))
    else:
        target_date = datetime.now(timezone(timedelta(hours=tz_offset)))

    if not has_explicit_date:
        try:
            geopos_chk = (payload.longitude, payload.latitude, 0.0)
            jd_cal_mid = swe.julday(target_date.year, target_date.month, target_date.day, 0.0) - (tz_offset / 24.0)
            rise_chk = swe.rise_trans(jd_cal_mid, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, geopos_chk)
            cal_rise_ut = float(rise_chk[1][0])
            now_utc = target_date.astimezone(timezone.utc) if target_date.tzinfo else (target_date - timedelta(hours=tz_offset))
            now_jd = swe.julday(
                now_utc.year, now_utc.month, now_utc.day,
                now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0,
            )
            if now_jd < cal_rise_ut:
                target_date = target_date - timedelta(days=1)
        except Exception:
            pass

    ayan_key = getattr(payload, "ayanamsa", "lahiri") or "lahiri"
    target_date_str = target_date.strftime("%Y-%m-%d")
    cache_key = (
        f"{target_date_str}:{lang}:{ayan_key}:{round(payload.latitude or 22.5726, 2)}:{round(payload.longitude or 88.3639, 2)}:{round(tz_offset, 2)}:"
        f"{payload.sign}:{payload.birth_nakshatra_index}:{payload.birth_date}:{payload.birth_time}:"
        f"{payload.birth_latitude}:{payload.birth_longitude}:{payload.birth_timezone}:"
        f"{payload.birth_rashi_index}:{payload.birth_lagna_index}:{payload.gender}"
    )
    cached_dh = _DAILY_HOROSCOPE_CACHE.get(cache_key)
    if cached_dh is not None:
        return cached_dh.model_copy()

    try:
        # Set requested Sidereal Ayanamsha mode (always reset in finally)
        ayan_mode_map = {
            "lahiri": swe.SIDM_LAHIRI,
            "krishnamurti": swe.SIDM_KRISHNAMURTI,
            "bv_raman": swe.SIDM_RAMAN,
            "yukteshwar": swe.SIDM_YUKTESHWAR,
            "true_pushya": getattr(swe, "SIDM_TRUE_PUSHYA", 29),
        }
        swe.set_sid_mode(ayan_mode_map.get(ayan_key, swe.SIDM_LAHIRI))

        # Weekday determination (0=Mon..6=Sun; Vedic vara_idx: 0=Sun..6=Sat)
        weekday_idx = target_date.weekday()
        vara_idx = (weekday_idx + 1) % 7
        vara_data = VARA_INFO[vara_idx]
        weekday_en = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][weekday_idx]

        # Astronomical Sunrise & Sunset anchored strictly to local midnight (converted to UT)
        geopos = (payload.longitude, payload.latitude, 0.0)
        jd_local_midnight = swe.julday(target_date.year, target_date.month, target_date.day, 0.0) - (tz_offset / 24.0)

        rise_ut: float | None = None
        try:
            rise_res = swe.rise_trans(jd_local_midnight, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, geopos)
            rise_ut = float(rise_res[1][0])
            _, _, _, sunrise_h = swe.revjul(rise_ut + tz_offset / 24.0)
        except Exception:
            sunrise_h = 5.75

        try:
            set_res = swe.rise_trans(jd_local_midnight, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, geopos)
            set_ut = float(set_res[1][0])
            _, _, _, sunset_h = swe.revjul(set_ut + tz_offset / 24.0)
        except Exception:
            sunset_h = 17.5

        next_rise_ut = 0.0
        try:
            next_rise_res = swe.rise_trans(jd_local_midnight + 1.0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, geopos)
            next_rise_ut = float(next_rise_res[1][0])
            _, _, _, next_sunrise_h = swe.revjul(next_rise_ut + tz_offset / 24.0)
        except Exception:
            next_sunrise_h = sunrise_h

        # Astronomical Moonrise & Moonset anchored to local midnight
        moonrise_time = ""
        moonset_time = ""
        try:
            mr_res = swe.rise_trans(jd_local_midnight, swe.MOON, swe.CALC_RISE | swe.BIT_DISC_CENTER, geopos)
            mr_ut = float(mr_res[1][0])
            if jd_local_midnight <= mr_ut < jd_local_midnight + 1.0:
                _, _, _, mr_h = swe.revjul(mr_ut + tz_offset / 24.0)
                moonrise_time = _fmt_time_str(mr_h)
        except Exception:
            moonrise_time = ""
        try:
            ms_res = swe.rise_trans(jd_local_midnight, swe.MOON, swe.CALC_SET | swe.BIT_DISC_CENTER, geopos)
            ms_ut = float(ms_res[1][0])
            if jd_local_midnight <= ms_ut < jd_local_midnight + 1.0:
                _, _, _, ms_h = swe.revjul(ms_ut + tz_offset / 24.0)
                moonset_time = _fmt_time_str(ms_h)
        except Exception:
            moonset_time = ""

        # Evaluate Udaya Panchang & Gochar at local Sunrise JD (standard Vedic Panchang)
        jd = rise_ut if rise_ut is not None else (jd_local_midnight + sunrise_h / 24.0)

        # Calculate astronomical Moon and Sun positions
        moon_res, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        sun_res, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL | swe.FLG_SPEED)

        moon_lon = float(moon_res[0]) % 360.0
        sun_lon = float(sun_res[0]) % 360.0

        moon_sign_idx = int(moon_lon / 30.0) % 12
        sun_sign_idx = int(sun_lon / 30.0) % 12
        deg_in_sign = moon_lon % 30.0

        # Multi-planet positions using TRUE_NODE (consistent with gochar.py & kundli_service.py)
        planets_to_calc = [
            ("Sun", swe.SUN),
            ("Moon", swe.MOON),
            ("Mars", swe.MARS),
            ("Mercury", swe.MERCURY),
            ("Jupiter", swe.JUPITER),
            ("Venus", swe.VENUS),
            ("Saturn", swe.SATURN),
            ("Rahu", swe.TRUE_NODE),
        ]
        planet_signs: dict[str, int] = {}
        planet_longitudes: dict[str, float] = {}
        planet_retrogrades: dict[str, bool] = {}
        for p_name, p_code in planets_to_calc:
            p_res, _ = swe.calc_ut(jd, p_code, swe.FLG_SIDEREAL | swe.FLG_SPEED)
            p_lon = float(p_res[0]) % 360.0
            p_speed = float(p_res[3]) if len(p_res) > 3 else 0.0
            planet_signs[p_name] = int(p_lon / 30.0) % 12
            planet_longitudes[p_name] = p_lon
            planet_retrogrades[p_name] = (p_speed < 0.0) and (p_name not in ("Sun", "Moon", "Rahu"))

        ketu_lon_deg = (planet_longitudes["Rahu"] + 180.0) % 360.0
        planet_signs["Ketu"] = int(ketu_lon_deg / 30.0) % 12
        planet_longitudes["Ketu"] = ketu_lon_deg
        planet_retrogrades["Ketu"] = False

        # Nakshatra calculation: 27 nakshatras in 360 degrees
        span = 360.0 / 27.0
        nak_idx = int(moon_lon / span) % 27
        offset_in_nak = moon_lon % span
        pada = int(offset_in_nak / (span / 4.0)) + 1

        # Calculate Panchang Elements & exact transition end times
        tithi_data = calculate_tithi(sun_lon, moon_lon, lang)
        yoga_data = calculate_yoga(sun_lon, moon_lon, lang)
        karana_data = calculate_karana(sun_lon, moon_lon, lang)

        moon_sign_end_str = _find_boundary_transition_time(jd, tz_offset, "moon_sign", lang)
        nak_end_str = _find_boundary_transition_time(jd, tz_offset, "nakshatra", lang)
        tithi_end_str = _find_boundary_transition_time(jd, tz_offset, "tithi", lang)

        # What takes over from each limb before the next sunrise
        day = PanchangDay(jd, next_rise_ut if next_rise_ut > jd else jd + 1.0, jd_local_midnight)
        limb_timeline = day.limbs(lang)

        def _limb_end_str(kind: str) -> str:
            end_jd = jd_local_midnight + limb_timeline[kind][0]["end_min"] / 1440.0
            return _fmt_end_time(jd, end_jd, tz_offset, lang)

        def _spans_text(spans: list[tuple[float, float]]) -> str:
            return ", ".join(
                " – ".join(_fmt_time_str(swe.revjul(t + tz_offset / 24.0)[3]) for t in span) for span in spans
            )

        sunrise_time = _fmt_time_str(sunrise_h)
        sunset_time = _fmt_time_str(sunset_h)
        bhadra_spans = day.bhadra()
        bhadra_kaal_str = _spans_text(bhadra_spans)
        # Bhadra rules the day's ceremonies when any of it falls in daylight
        sunset_jd = jd_local_midnight + (sunset_h if sunset_h > sunrise_h else sunset_h + 24.0) / 24.0
        is_bhadra = any(start < sunset_jd for start, _ in bhadra_spans)

        # Classical Dinamana-based Muhurats & Kaals (1/15th Abhijit, 1/8th Rahu/Yamaganda/Gulika)
        day_span = (sunset_h - sunrise_h) if sunset_h > sunrise_h else (sunset_h + 24.0 - sunrise_h)
        day_span = max(day_span, 1.0)
        day_part = day_span / 8.0
        muhurat_len = day_span / 15.0

        midday_h = (sunrise_h + day_span / 2.0) % 24.0
        abhijit_str = f"{_fmt_time_str(midday_h - muhurat_len / 2.0)} – {_fmt_time_str(midday_h + muhurat_len / 2.0)}"

        rahu_part = RAHU_KAAL_PARTS[weekday_idx % 7]
        r_start = (sunrise_h + (rahu_part - 1) * day_part) % 24.0
        r_end = (sunrise_h + rahu_part * day_part) % 24.0
        rahu_kaal_str = f"{_fmt_time_str(r_start)} – {_fmt_time_str(r_end)}"

        yama_part = YAMAGANDA_PARTS[weekday_idx % 7]
        y_start = (sunrise_h + (yama_part - 1) * day_part) % 24.0
        y_end = (sunrise_h + yama_part * day_part) % 24.0
        yamaganda_str = f"{_fmt_time_str(y_start)} – {_fmt_time_str(y_end)}"

        guli_part = GULIKA_PARTS[weekday_idx % 7]
        g_start = (sunrise_h + (guli_part - 1) * day_part) % 24.0
        g_end = (sunrise_h + guli_part * day_part) % 24.0
        gulika_str = f"{_fmt_time_str(g_start)} – {_fmt_time_str(g_end)}"

        # Midday Abhijit, Brahma, Vijaya, Godhuli & Durmuhurat windows
        ab_start = (midday_h - muhurat_len / 2.0) % 24.0
        ab_end = (midday_h + muhurat_len / 2.0) % 24.0
        night_span = (next_sunrise_h - sunset_h) if next_sunrise_h > sunset_h else (next_sunrise_h + 24.0 - sunset_h)
        night_span = max(night_span, 1.0)
        night_muhurat_len = night_span / 15.0
        brahma_str = f"{_fmt_time_str(sunrise_h - 2.0 * night_muhurat_len)} – {_fmt_time_str(sunrise_h - 1.0 * night_muhurat_len)}"
        vijaya_str = f"{_fmt_time_str(sunrise_h + 10.0 * muhurat_len)} – {_fmt_time_str(sunrise_h + 11.0 * muhurat_len)}"
        godhuli_str = f"{_fmt_time_str(sunset_h - 0.4)} – {_fmt_time_str(sunset_h + 0.4)}"
        dur_str = ", ".join(
            f"{_fmt_time_str(d_start)} – {_fmt_time_str(d_end)}"
            for _, d_start, d_end in durmuhurta_windows(weekday_idx, sunrise_h, sunset_h, next_sunrise_h)
        )

        # 24 Planetary Horas Calculation
        horas_list = _calculate_24_horas(sunrise_h, sunset_h, next_sunrise_h, vara_data["lord"])

        # Disha Shoola & Remedies
        disha_info = DISHA_SHOOLA_DATA.get(weekday_en, DISHA_SHOOLA_DATA["Sunday"])
        disha_shoola_text = disha_info[f"dir_{lang}"] if f"dir_{lang}" in disha_info else disha_info["dir"]
        disha_remedy_text = disha_info[f"remedy_{lang}"] if f"remedy_{lang}" in disha_info else disha_info["remedy"]

        # 16 Vedic Choghadiyas (8 Day + 8 Night) using Vedic Vara index (0=Sun..6=Sat)
        choghadiyas_16 = _calculate_16_choghadiya(sunrise_h, sunset_h, next_sunrise_h, vara_idx, lang)

        # Panchak takes its kind from the weekday it began on, not from today's
        panchak_vara = panchak_begins(swe, jd, tz_offset)[1] if in_panchak(moon_lon) else vara_idx
        panchak_info = _calculate_panchak(moon_lon, panchak_vara, lang)

        # Real-time Planetary Drishtis on Moon
        drishtis_on_moon = _calculate_planetary_drishti(planet_longitudes, moon_sign_idx, deg_in_sign, lang)

        # KP Sub-Lord
        kp_info = _calculate_kp_sublord(moon_lon, lang)

        # Chandra Bala Favorable Signs (Moon transits houses 1, 3, 6, 7, 10, 11)
        favorable_rashis_indices = [
            (moon_sign_idx - (h - 1)) % 12 for h in [1, 3, 6, 7, 10, 11]
        ]
        favorable_rashis_names = [
            SIGN_NAMES_ORDERED[idx].get(lang, SIGN_NAMES_ORDERED[idx]["en"])
            for idx in favorable_rashis_indices
        ]

        nak_master_today = NAKSHATRAS_MASTER[nak_idx % len(NAKSHATRAS_MASTER)]
        pada_info_today = (nak_master_today.get("padas") or [{}])[min(max(pada - 1, 0), 3)]
        navamsha_raw_today = pada_info_today.get("navamsha", "")
        navamsha_today = navamsha_raw_today
        if navamsha_raw_today:
            nav_m = next((s for s in SIGN_NAMES_ORDERED if s["en"].lower() == navamsha_raw_today.lower()), None)
            if nav_m:
                navamsha_today = nav_m.get(lang, navamsha_raw_today)
        akshara_today = pada_info_today.get(f"namakshar_{lang}", pada_info_today.get("namakshar_en", ""))
        nak_deity_today = nak_master_today.get(f"deity_{lang}", nak_master_today.get("deity_en", ""))
        nak_gana_today = nak_master_today.get(f"gana_{lang}", nak_master_today.get("gana_en", ""))
        nak_nadi_today = nak_master_today.get(f"nadi_{lang}", nak_master_today.get("nadi_en", ""))

        chandrashtama_rashi_idx = (moon_sign_idx - 7) % 12
        chandrashtama_rashi_name = SIGN_NAMES_ORDERED[chandrashtama_rashi_idx].get(lang, SIGN_NAMES_ORDERED[chandrashtama_rashi_idx]["en"])
        tithi_idx_int = int(tithi_data.get("index", 1))
        within_t = ((tithi_idx_int - 1) % 15) + 1
        if within_t in (1, 6, 11):
            t_grp_str = {"en": "Nanda", "bn": "নন্দা তিথি", "hi": "नंदा तिथि"}[lang]
        elif within_t in (2, 7, 12):
            t_grp_str = {"en": "Bhadra", "bn": "ভদ্রা তিথি", "hi": "भद्रा तिथि"}[lang]
        elif within_t in (3, 8, 13):
            t_grp_str = {"en": "Jaya", "bn": "জয়া তিথি", "hi": "जया तिथि"}[lang]
        elif within_t in (4, 9, 14):
            t_grp_str = {"en": "Rikta", "bn": "রিক্তা তিথি", "hi": "रिक्ता तिथि"}[lang]
        else:
            t_grp_str = {"en": "Purna", "bn": "পূর্ণা তিথি", "hi": "पूर्णा तिथि"}[lang]

        panchang_karma, is_gandamoola = _compute_panchang_karma_verdict(
            tithi_idx_int,
            int(yoga_data.get("index", 1)),
            nak_idx,
            lang,
            bhadra_kaal_str,
        )

        # Classical Hindu Lunar Months (Amanta & Purnimanta), Samvat, বঙ্গাব্দ, Ritu & Ayana
        elongation_deg = (moon_lon - sun_lon) % 360.0
        est_nm_jd = jd - (elongation_deg / 12.19075)
        nm_sun_res, _ = swe.calc_ut(est_nm_jd, swe.SUN, swe.FLG_SIDEREAL)
        nm_sun_sign = int((float(nm_sun_res[0]) % 360.0) / 30.0) % 12
        amanta_idx = (nm_sun_sign + 1) % 12  # Sun in Pisces (11) -> Chaitra (0)
        purnimanta_idx = amanta_idx if tithi_idx_int <= 15 else (amanta_idx + 1) % 12
        hindu_months = [
            ("Chaitra", "চৈত্র", "चैत्र"), ("Vaishakha", "বৈশাখ", "वैशाख"),
            ("Jyeshtha", "জ্যৈষ্ঠ", "ज्येष्ठ"), ("Ashadha", "আষাঢ়", "आषाढ़"),
            ("Shravana", "শ্রাবণ", "श्रावण"), ("Bhadrapada", "ভাদ্র", "भाद्रपद"),
            ("Ashvina", "আশ্বিন", "आश्विन"), ("Kartika", "কার্তিক", "कार्तिक"),
            ("Margashirsha", "অগ্রহায়ণ", "मार्गशीर्ष"), ("Pausha", "পৌষ", "पौष"),
            ("Magha", "মাঘ", "माघ"), ("Phalguna", "ফাল্গুন", "फाल्गुन"),
        ]
        lang_i = 1 if lang == "bn" else 2 if lang == "hi" else 0
        hindu_month_amanta = hindu_months[amanta_idx][lang_i]
        hindu_month_purnimanta = hindu_months[purnimanta_idx][lang_i]

        cal_yr = target_date.year
        before_chaitra = (target_date.month <= 3 and amanta_idx >= 9)
        vikram_samvat = (cal_yr + 56) if before_chaitra else (cal_yr + 57)
        shaka_samvat = (cal_yr - 79) if before_chaitra else (cal_yr - 78)
        before_boishakh = (target_date.month <= 3) or (target_date.month == 4 and sun_sign_idx == 11)
        bengali_year = (cal_yr - 594) if before_boishakh else (cal_yr - 593)

        ritus = [
            ("Vasanta (Spring)", "বসন্ত ঋতু", "वसंत ऋतु"),
            ("Grishma (Summer)", "গ্রীষ্ম ঋতু", "ग्रीष्म ऋतु"),
            ("Varsha (Monsoon)", "বর্ষা ঋতু", "वर्षा ऋतु"),
            ("Sharad (Autumn)", "শরৎ ঋতু", "शरद ऋतु"),
            ("Hemanta (Pre-Winter)", "হেমন্ত ঋতু", "हेमंत ऋतु"),
            ("Shishira (Winter)", "শীত ঋতু", "शिशिर ऋतु"),
        ]
        ritu_idx = ((sun_sign_idx + 1) % 12) // 2
        ritu_str = ritus[ritu_idx][lang_i]
        ayana_str = (
            ("Uttarayan", "উত্তরায়ণ", "उत्तरायण")[lang_i]
            if sun_sign_idx in (9, 10, 11, 0, 1, 2)
            else ("Dakshinayan", "দক্ষিণায়ন", "दक्षिणायन")[lang_i]
        )

        kaliyuga_year = vikram_samvat + 3044
        bengali_solar_month = _compute_solar_sankranti_day(jd, sun_lon, sun_sign_idx, lang)
        amrit_kaal_str = _spans_text(day.amrit_kaal())

        # Classical Siddhi Yogas (Vara x Nakshatra x Tithi)
        special_yogas: list[str] = []
        special_yoga_details: list[dict[str, str]] = []

        def _add_sy(name_tri: dict[str, str], eff_tri: dict[str, str]) -> None:
            nm = name_tri[lang]
            special_yogas.append(nm)
            special_yoga_details.append({"name": nm, "effect": eff_tri[lang]})

        sarvartha_map = {
            0: {0, 7, 11, 12, 18, 20, 25},
            1: {3, 4, 6, 7, 21},
            2: {0, 2, 8, 20},
            3: {2, 3, 4, 12, 16},
            4: {0, 6, 7, 16, 26},
            5: {0, 16, 21, 26},
            6: {3, 14, 21},
        }
        amrit_map = {(0, 12), (1, 4), (1, 21), (2, 0), (3, 16), (4, 7), (5, 26), (6, 3)}
        if vara_idx == 4 and nak_idx == 7:
            _add_sy(
                {"en": "Guru Pushya Yoga", "bn": "গুরু পুষ্যা যোগ", "hi": "गुरु पुष्य योग"},
                {"en": "Supreme for gold purchase, education, Mantra Diksha & business.", "bn": "সোনা ক্রয়, বিদ্যা, দীক্ষা ও নতুন ব্যবসা শুরুর সর্বশ্রেষ্ঠ যোগ।", "hi": "स्वर्ण क्रय, शिक्षा, दीक्षा व व्यापार आरंभ हेतु सर्वश्रेष्ठ योग।"},
            )
        if vara_idx == 0 and nak_idx == 7:
            _add_sy(
                {"en": "Ravi Pushya Yoga", "bn": "রবি পুষ্যা যোগ", "hi": "रवि पुष्य योग"},
                {"en": "Auspicious for healing herbs, leadership, yantras & remedies.", "bn": "ভেষজ ঔষধ, যন্ত্র-সিদ্ধি ও রাজকার্যের জন্য অতি শুভ যোগ।", "hi": "औषधि सेवन, यंत्र सिद्धि व राजकीय कार्यों के लिए शुभ योग।"},
            )
        if (vara_idx, nak_idx) in amrit_map:
            _add_sy(
                {"en": "Amrit Siddhi Yoga", "bn": "অমৃত সিদ্ধি যোগ", "hi": "अमृत सिद्धि योग"},
                {"en": "Nectar alignment bringing steady success & divine protection.", "bn": "অমৃতময় শুভ সংযোগ যা কর্মে স্থায়ী সাফল্য ও রক্ষা প্রদান করে।", "hi": "कार्यों में स्थायी सफलता व सिद्धि देने वाला पावन योग।"},
            )
        if nak_idx in sarvartha_map.get(vara_idx, set()):
            _add_sy(
                {"en": "Sarvartha Siddhi Yoga", "bn": "সর্বার্থ সিদ্ধি যোগ", "hi": "सर्वार्थ सिद्धि योग"},
                {"en": "Fulfills desires across travel, property, career & worship.", "bn": "যাত্রা, সম্পত্তি ক্রয়, চাকরি ও পূজা-অর্চনায় সর্বসিদ্ধিদায়ক যোগ।", "hi": "यात्रा, संपत्ति क्रय, करियर व पूजन में सर्वकार्य सिद्धि योग।"},
            )
        if vara_idx in (0, 2, 6) and within_t in (2, 7, 12) and nak_idx in (2, 6, 11, 15, 20, 24):
            _add_sy(
                {"en": "Tripushkara Yoga", "bn": "ত্রিপুষ্কর যোগ", "hi": "त्रिपुष्कर योग"},
                {"en": "Good charitable deeds yield threefold merit; avoid negative acts.", "bn": "দান-পুণ্য ও সঞ্চয় তিনগুণ বৃদ্ধি পায়; অশুভ/ক্ষতিকর কাজ বর্জনীয়।", "hi": "शुभ कार्य व दान का फल तीन गुना बढ़ता है; अशुभ कार्य टालें।"},
            )
        elif vara_idx in (0, 2, 6) and within_t in (2, 7, 12) and nak_idx in (4, 13, 22):
            _add_sy(
                {"en": "Dwipushkara Yoga", "bn": "দ্বিপুষ্কর যোগ", "hi": "द्विपुष्कर योग"},
                {"en": "Multiplies auspicious financial & learning outcomes twofold.", "bn": "শুভ আর্থিক ও বিদ্যার্জন কর্মের ফল দ্বিগুণ বৃদ্ধি করে।", "hi": "शुभ आर्थिक व शैक्षणिक प्रयासों का फल दोगुना करता है।"},
            )

        sun_deg_in_sign = sun_lon % 30.0
        daily_vrat_str, daily_vrat_details, upcoming_festivals = _build_daily_vrat_and_festivals(
            cal_yr=cal_yr,
            target_date_dt=target_date.date(),
            sun_deg_in_sign=sun_deg_in_sign,
            tithi_idx_int=tithi_idx_int,
            within_t=within_t,
            amanta_idx=amanta_idx,
            sunrise_h=sunrise_h,
            sunset_h=sunset_h,
            midday_h=midday_h,
            next_sunrise_h=next_sunrise_h,
            moonrise_time=moonrise_time,
            tithi_name=tithi_data.get("name", ""),
            paksha_name=tithi_data.get("paksha", ""),
            lang=lang,
            latitude=payload.latitude,
            longitude=payload.longitude,
            tz_offset=tz_offset,
            ayanamsa=ayan_key,
        )

        lagna_timings_list = _calculate_12_lagna_timings(
            jd_sunrise=jd,
            lat=payload.latitude,
            lon=payload.longitude,
            tz_offset=tz_offset,
            lang=lang,
        )

        jup_lon_today = planet_longitudes.get("Jupiter", 0.0)
        ven_lon_today = planet_longitudes.get("Venus", 0.0)
        mer_lon_today = planet_longitudes.get("Mercury", 0.0)
        budha_asta_today = abs(((mer_lon_today - sun_lon) + 180.0) % 360.0 - 180.0) < MERCURY_COMBUST_DEG
        guru_asta_today = abs(((jup_lon_today - sun_lon) + 180.0) % 360.0 - 180.0) < 11.0
        shukra_asta_today = abs(((ven_lon_today - sun_lon) + 180.0) % 360.0 - 180.0) < 9.0

        milestone_muhurats_list = _build_milestone_compatibility(
            weekday_en=weekday_en,
            weekday_local=vara_data.get(lang, vara_data["en"]),
            tithi_name=tithi_data.get("name", ""),
            within_t=within_t,
            tithi_idx_int=tithi_idx_int,
            nak_name=nak_master_today.get(f"name_{lang}", nak_master_today["name_en"]),
            nak_name_en=nak_master_today["name_en"],
            is_bhadra=is_bhadra,
            is_panchak=panchak_info.is_panchak,
            is_gandamoola=is_gandamoola,
            guru_asta=guru_asta_today,
            shukra_asta=shukra_asta_today,
            budha_asta=budha_asta_today,
            lang=lang,
            sun_lon=sun_lon,
            moon_lon=moon_lon,
            bhadra_kaal=bhadra_kaal_str,
        )

        # Daily Siddh Sutra + 1952 Lal Kitab + Sacred Tree & Beej Mantra daily message
        vara_lord_str_p = vara_data["lord"]
        vara_lord_h_p = ((planet_signs.get(vara_lord_str_p, moon_sign_idx) - moon_sign_idx) % 12) + 1
        sat_diff_p = ((planet_signs.get("Saturn", moon_sign_idx) - moon_sign_idx) % 12) + 1
        jup_diff_p = ((planet_signs.get("Jupiter", moon_sign_idx) - moon_sign_idx) % 12) + 1
        lk_daily_p, _, siddh_note_p = _compute_transit_nakshatra_and_sutra_insights(
            nak_idx=nak_idx,
            pada=pada,
            transit_house=1,
            sat_diff=sat_diff_p,
            jup_diff=jup_diff_p,
            vara_lord=vara_lord_str_p,
            vara_lord_house=vara_lord_h_p,
            planet_retrogrades=planet_retrogrades,
            is_panchak=panchak_info.is_panchak,
            is_gandamoola=is_gandamoola,
            lang=lang,
        )
        nak_tree_today = nak_master_today.get(f"sacred_tree_{lang}", nak_master_today.get("sacred_tree_en", ""))
        # Kept in Bengali letters, the first one with its English reading in brackets
        nak_mantra_today = nak_master_today.get("beej_mantra", "").split(" (")[0]
        if lang != "bn":
            nak_mantra_today = bengali_to_devanagari(nak_mantra_today)
        day_msg = {
            "en": f"Today is {vara_data['en']} under {t_grp_str} ({tithi_data.get('name', '')}) and {nak_master_today['name_en']} Nakshatra (Deity: {nak_deity_today}). {panchang_karma}",
            "bn": f"আজ {vara_data['bn']}, {t_grp_str} ({tithi_data.get('name', '')}) ও {nak_master_today['name_bn']} নক্ষত্র (দেবতা: {nak_deity_today})। {panchang_karma}",
            "hi": f"आज {vara_data['hi']}, {t_grp_str} ({tithi_data.get('name', '')}) एवं {nak_master_today['name_hi']} नक्षत्र (देवता: {nak_deity_today}) है। {panchang_karma}",
        }[lang]
        daily_scriptural_guidance = {
            "daily_message": day_msg,
            "lal_kitab_daily_upay": lk_daily_p,
            "siddh_sutra_note": siddh_note_p.replace(
                "Siddh Sutra", {"en": "Siddh Sutra", "bn": "সিদ্ধ সূত্র", "hi": "सिद्ध सूत्र"}[lang]
            ),
            "vastu_caution": f"{disha_shoola_text} — {disha_remedy_text}" if disha_remedy_text else disha_shoola_text,
            "nakshatra_tree": nak_tree_today,
            "nakshatra_mantra": nak_mantra_today,
        }

        panchang_summary = DailyPanchangSummary(
            tithi=tithi_data.get("name", ""),
            paksha=tithi_data.get("paksha", ""),
            nakshatra=nak_master_today.get(f"name_{lang}", nak_master_today["name_en"]),
            nakshatra_name_en=nak_master_today["name_en"],
            nakshatra_pada=pada,
            yoga=yoga_data.get("name", ""),
            karana=karana_data.get("name", ""),
            vara=vara_data.get(lang, vara_data["en"]),
            sunrise=sunrise_time,
            sunset=sunset_time,
            moonrise=moonrise_time,
            moonset=moonset_time,
            abhijit_muhurat=abhijit_str,
            rahu_kaal=rahu_kaal_str,
            yamaganda=yamaganda_str,
            gulika_kaal=gulika_str,
            brahma_muhurat=brahma_str,
            vijaya_muhurat=vijaya_str,
            godhuli_muhurat=godhuli_str,
            durmuhurat=dur_str,
            amrit_kaal=amrit_kaal_str,
            moon_sign_end_time=moon_sign_end_str,
            nakshatra_end_time=nak_end_str,
            tithi_end_time=tithi_end_str,
            yoga_end_time=_limb_end_str("yoga"),
            karana_end_time=_limb_end_str("karana"),
            limb_timeline=limb_timeline,
            bhadra_kaal=bhadra_kaal_str,
            nakshatra_navamsha=navamsha_today,
            nakshatra_akshara=akshara_today,
            nakshatra_deity=nak_deity_today,
            nakshatra_gana=nak_gana_today,
            nakshatra_nadi=nak_nadi_today,
            tithi_group=t_grp_str,
            chandrashtama_rashi=chandrashtama_rashi_name,
            panchang_karma_verdict=panchang_karma,
            hindu_month_amanta=hindu_month_amanta,
            hindu_month_purnimanta=hindu_month_purnimanta,
            vikram_samvat=vikram_samvat,
            shaka_samvat=shaka_samvat,
            bengali_year=bengali_year,
            kaliyuga_year=kaliyuga_year,
            bengali_solar_month=bengali_solar_month,
            ritu=ritu_str,
            ayana=ayana_str,
            special_yogas=special_yogas,
            special_yoga_details=special_yoga_details,
            daily_vrat_festival=daily_vrat_str,
            daily_vrat_details=daily_vrat_details,
            upcoming_festivals=upcoming_festivals,
            lagna_timings=lagna_timings_list,
            milestone_muhurats=milestone_muhurats_list,
            daily_scriptural_guidance=daily_scriptural_guidance,
            is_gandamoola_nakshatra=is_gandamoola,
            is_bhadra_karana=is_bhadra,
            disha_shoola=disha_shoola_text,
            disha_remedy=disha_remedy_text,
            favorable_chandra_rashis=favorable_rashis_names,
            horas=horas_list,
            choghadiya=choghadiyas_16,
            panchak=panchak_info,
        )

        # Format Moon degree string
        deg_in_sign = moon_lon % 30.0
        deg_int = int(deg_in_sign)
        deg_min = int((deg_in_sign - deg_int) * 60)
        moon_deg_formatted = f"{deg_int}° {deg_min:02d}'"

        moon_sign_meta = SIGN_NAMES_ORDERED[moon_sign_idx]
        sun_sign_meta = SIGN_NAMES_ORDERED[sun_sign_idx]

        # Personalized Profile & Natal Chart (Ashtakavarga + Dasha + BNN Overlays)
        personalized_profile: PersonalizedNakshatraProfile | None = None
        target_birth_nak_idx: int | None = payload.birth_nakshatra_index
        natal_av: dict[str, Any] | None = None
        natal_moon_sign_idx: int | None = payload.birth_rashi_index
        natal_lagna_idx: int | None = payload.birth_lagna_index
        b_nak_pada = 1
        running_md = ""
        running_ad = ""
        running_pd = ""
        dasha_end = ""
        dasha_synergy_score = 75
        dasha_transit_note = ""
        bnn_triggers: list[dict[str, str]] = []
        bnn_age_cycle: dict[str, Any] | None = None

        if payload.birth_date:
            try:
                b_date = datetime.strptime(payload.birth_date.strip(), "%Y-%m-%d")
                b_hour = 12.0
                if payload.birth_time:
                    try:
                        parts = payload.birth_time.strip().split(":")
                        b_hour = float(parts[0]) + float(parts[1]) / 60.0
                    except Exception:
                        b_hour = 12.0
                b_tz = payload.birth_timezone if payload.birth_timezone is not None else tz_offset
                b_lat = payload.birth_latitude if payload.birth_latitude is not None else payload.latitude
                b_lon = payload.birth_longitude if payload.birth_longitude is not None else payload.longitude

                b_local_dt = datetime(b_date.year, b_date.month, b_date.day) + timedelta(hours=b_hour)
                b_utc_dt = b_local_dt - timedelta(hours=b_tz)
                b_jd = swe.julday(
                    b_utc_dt.year, b_utc_dt.month, b_utc_dt.day,
                    b_utc_dt.hour + b_utc_dt.minute / 60.0 + b_utc_dt.second / 3600.0,
                )

                natal_signs_1_12: dict[str, int] = {}
                d1_nodes: list[Any] = []
                b_moon_lon = 0.0
                for np_name, np_code in [
                    ("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS),
                    ("Mercury", swe.MERCURY), ("Jupiter", swe.JUPITER),
                    ("Venus", swe.VENUS), ("Saturn", swe.SATURN), ("Rahu", swe.TRUE_NODE),
                ]:
                    np_res, _ = swe.calc_ut(b_jd, np_code, swe.FLG_SIDEREAL | swe.FLG_SPEED)
                    np_lon = float(np_res[0]) % 360.0
                    if np_name == "Moon":
                        b_moon_lon = np_lon
                    s_1_12 = int(np_lon / 30.0) % 12 + 1
                    natal_signs_1_12[np_name] = s_1_12
                    d1_nodes.append(SimpleNamespace(name=np_name, sign_num=s_1_12))
                ketu_s = ((natal_signs_1_12["Rahu"] - 1 + 6) % 12) + 1
                natal_signs_1_12["Ketu"] = ketu_s
                d1_nodes.append(SimpleNamespace(name="Ketu", sign_num=ketu_s))

                b_moon_idx = int(b_moon_lon / 30.0) % 12
                # With a birth time the chart decides the Moon sign, not the sign being read
                if natal_moon_sign_idx is None or payload.birth_time:
                    natal_moon_sign_idx = b_moon_idx
                if target_birth_nak_idx is None:
                    target_birth_nak_idx = int(b_moon_lon / span) % 27
                b_nak_pada = int((b_moon_lon % span) / (span / 4.0)) + 1

                # Natal Ascendant for Ashtakavarga & BNN
                if natal_lagna_idx is not None:
                    asc_1_12 = natal_lagna_idx + 1
                elif payload.birth_time:
                    _, ascmc = swe.houses_ex(b_jd, b_lat, b_lon, b"W", swe.FLG_SIDEREAL)
                    asc_1_12 = int((float(ascmc[0]) % 360.0) / 30.0) % 12 + 1
                    natal_lagna_idx = asc_1_12 - 1
                else:
                    asc_1_12 = b_moon_idx + 1

                natal_signs_1_12["Asc"] = asc_1_12
                d1_nodes.append(SimpleNamespace(name="Asc", sign_num=asc_1_12))

                # Real BPHS 337-bindu Ashtakavarga!
                natal_av = compute_gochar_ashtakavarga(natal_signs_1_12)

                # Real 3-Level Running Vimshottari Dasha + Transit!
                running_md, running_ad, running_pd, dasha_end, dasha_synergy_score, dasha_transit_note = _compute_active_dasha_at(
                    b_jd, b_local_dt, b_moon_lon, target_date, planet_signs, natal_av, b_moon_idx, lang
                )

                # Real BNN (Bhrigu Nandi Nadi) Transit Overlays + Age Cycle Progressions!
                t_pos = {p: {"sign_num": (planet_signs[p] % 12) + 1} for p in planet_signs}
                bnn_res = evaluate_lagna_gochar_overlays(
                    d1_planets=d1_nodes,
                    transit_positions=t_pos,
                    gender=payload.gender,
                    language=lang,
                )
                seen_desc: set[str] = set()
                for ev in bnn_res.get("event_triggers", [])[:5]:
                    desc_s = ev.get("description", "")
                    seen_desc.add(desc_s)
                    bnn_triggers.append({
                        "type": ev.get("event", ""),
                        "link": ev.get("trigger", ""),
                        "description": desc_s,
                    })
                for ov in bnn_res.get("primary_overlays", [])[:6]:
                    desc_s = ov.get("effect", "")
                    if desc_s in seen_desc:
                        continue
                    seen_desc.add(desc_s)
                    bnn_triggers.append({
                        "type": f"{ov.get('strength_label', '')} · {ov.get('relation_label', '')}".strip(" ·"),
                        "link": f"{_planet_in(ov.get('transit_planet', ''), lang)} → {_planet_in(ov.get('natal_planet', ''), lang)}",
                        "description": desc_s,
                    })
                    if len(bnn_triggers) >= 8:
                        break

                age_yrs = max(0, (target_date.date() - b_date.date()).days // 365)
                bnn_age_cycle = compute_bnn_age_cycles(natal_signs_1_12, age_years=age_yrs, lang=lang)
            except Exception as e:
                logger.warning(f"Could not compute natal chart from birth_date: {e}")

        if target_birth_nak_idx is not None and 0 <= target_birth_nak_idx < len(NAKSHATRAS_MASTER):
            b_nak_master = NAKSHATRAS_MASTER[target_birth_nak_idx]
            tara_summary = _calculate_tara_bala(nak_idx, target_birth_nak_idx)
            personalized_profile = PersonalizedNakshatraProfile(
                birth_nakshatra_index=target_birth_nak_idx,
                birth_nakshatra_name=b_nak_master["name_en"],
                birth_nakshatra_name_bn=b_nak_master["name_bn"],
                birth_nakshatra_name_hi=b_nak_master["name_hi"],
                birth_nakshatra_lord=b_nak_master["lord"],
                birth_nakshatra_deity=b_nak_master.get(f"deity_{lang}", b_nak_master["deity_en"]),
                sacred_tree=b_nak_master.get(f"sacred_tree_{lang}", b_nak_master["sacred_tree_en"]),
                beej_mantra=_sanskrit_in(b_nak_master["beej_mantra"], lang),
                tara_bala=tara_summary,
                birth_nakshatra_pada=b_nak_pada,
                running_mahadasha=running_md,
                running_antardasha=running_ad,
                running_pratyantardasha=running_pd,
                active_dasha_end_date=dasha_end,
                dasha_gochar_synergy_score=dasha_synergy_score,
                running_dasha_lord_transit=dasha_transit_note,
                bnn_daily_triggers=bnn_triggers,
                bnn_age_cycle=bnn_age_cycle,
            )

        if target_birth_nak_idx is not None or natal_moon_sign_idx is not None:
            panchang_summary.personalized_panchang = _build_personalized_panchang(
                birth_nak_idx=target_birth_nak_idx,
                birth_rashi_idx=natal_moon_sign_idx,
                today_nak_idx=nak_idx,
                today_moon_sign_idx=moon_sign_idx,
                weekday_idx=weekday_idx,
                tithi_idx=tithi_idx_int,
                today_nak_name=nak_master_today.get(f"name_{lang}", nak_master_today["name_en"]),
                today_moon_sign_name=moon_sign_meta.get(lang, moon_sign_meta["en"]),
                amanta_idx=amanta_idx,
                lang=lang,
            )

        # The sign or signs the reader's own details belong to
        own_signs: set[int] = set()
        if natal_moon_sign_idx is not None:
            own_signs = {natal_moon_sign_idx}
        elif target_birth_nak_idx is not None:
            own_signs = {(target_birth_nak_idx * 4 + quarter) // 9 for quarter in range(4)}

        # Target sign filtering
        target_signs = list(range(12))
        if payload.sign:
            req_sign = payload.sign.strip().lower()
            matched = None
            for idx, s in enumerate(SIGN_NAMES_ORDERED):
                if req_sign in (s["en"].lower(), s["bn"].lower(), s["hi"].lower(), s["sa"].lower(), str(idx)):
                    matched = idx
                    break
            if matched is not None:
                target_signs = [matched]

        # Compute Daily Horoscope for each target sign
        sign_horoscopes: list[DailySignHoroscope] = []

        for sign_idx in target_signs:
            sign_meta = SIGN_NAMES_ORDERED[sign_idx]
            rashi_extra = RASHI_CLASSICAL_EXTRAS[sign_idx] if sign_idx < len(RASHI_CLASSICAL_EXTRAS) else {}

            # Transit house = (Moon sign - Rashi sign) % 12 + 1
            transit_house = (moon_sign_idx - sign_idx) % 12 + 1

            # Fetch template for this house and language
            house_templates = HOUSE_GOCHAR_TEMPLATES.get(transit_house, HOUSE_GOCHAR_TEMPLATES[1])
            lang_template = house_templates.get(lang, house_templates["en"])

            # Base scores
            base_scores = HOUSE_BASE_SCORES.get(transit_house, HOUSE_BASE_SCORES[1])
            moon_note = MODERATE_MOON_NOTE[lang] if transit_house in MODERATE_MOON_HOUSES else ""

            # Minor harmonic variance based on day's lord vs sign lord
            is_favorable_day = (vara_data["lord"] == sign_meta["lord"])
            day_bonus = 3 if is_favorable_day else 0

            # Chandrashtama detection (Moon transiting 8th house)
            is_chandrashtama = (transit_house == 8)
            chandrashtama_adv: str | None = None
            if is_chandrashtama:
                if lang == "bn":
                    chandrashtama_adv = (
                        "আজ আপনার রাশিতে চন্দ্রাষ্টম চলছে। এটি শাস্ত্রীয়ভাবে অত্যন্ত সংবেদনশীল গোচর। "
                        "এই সময় নতুন কোনো ঝুঁকিপূর্ণ আর্থিক চুক্তি স্বাক্ষর, ঋণ লেনদেন, দীর্ঘ দূরত্বের বিপজ্জনক যাত্রা ও বিতর্ক "
                        "সম্পূর্ণরূপে পরিহার করুন। মানসিক প্রশান্তির জন্য 'ॐ সোঁ সোমায় নমঃ' জপ করুন এবং সাদা মিষ্টি বা দুধ দান করুন।"
                    )
                elif lang == "hi":
                    chandrashtama_adv = (
                        "आज आपकी राशि में चंद्राष्टम गोचर चल रहा है। यह अत्यंत संवेदनशील समय है। कोई भी नया जोखिम भरा "
                        "निवेश या विवाद से बचें। शांति हेतु 'ॐ सों सोमाय नमः' का जाप करें और सफेद वस्तुएं दान करें।"
                    )
                else:
                    chandrashtama_adv = (
                        "Today your sign is experiencing Chandrashtama (Moon transiting 8th house). Practice deep discretion, "
                        "postpone critical financial contracts, avoid heated debates, and recite 'Om Som Somaya Namah'."
                    )

            # Classical Gochar Vedha check (with 1->5 and NO_VEDHA fix)
            vedha_active, vedha_planet, vedha_desc = _calculate_gochar_vedha(
                moon_sign_idx, sign_idx, transit_house, planet_signs, lang
            )

            # Full 9-Planet Multi-Planet Gochar analysis (reusing gochar.py canon + Combustion + Lagna view)
            eff_lagna_for_sign = natal_lagna_idx if natal_lagna_idx is not None else payload.birth_lagna_index
            multi_planet_items, mp_mods = _compute_multi_planet_gochar(
                sign_idx, planet_signs, planet_longitudes, planet_retrogrades, natal_av, eff_lagna_for_sign, lang
            )

            # Saturn Sade Sati & Dhaiya status
            sat_sign = planet_signs.get("Saturn", 11)
            jup_sign = planet_signs.get("Jupiter", 3)
            sade_sati_status = _calculate_saturn_gochar(sign_idx, sat_sign, lang)
            guru_status = _calculate_jupiter_gochar(sign_idx, jup_sign, lang)

            sat_diff = (sat_sign - sign_idx) % 12 + 1
            jup_diff = (jup_sign - sign_idx) % 12 + 1

            # The reader's own star and chart speak only for the reader's own sign. Every other
            # sign is read for all the birth stars it holds, each weighted by its quarters.
            is_own_sign = sign_idx in own_signs
            sign_stars = _sign_stars(sign_idx, nak_idx, lang)
            if is_own_sign and target_birth_nak_idx is not None:
                sign_tara_bala = _calculate_tara_bala(nak_idx, target_birth_nak_idx)
                tara_adj = _tara_points(sign_tara_bala.tara_index)
            else:
                sign_tara_bala = _calculate_tara_bala(nak_idx, int(sign_idx * 2.25))
                tara_adj = round(sum(_tara_points(star["tara_index"]) * star["padas"] for star in sign_stars) / 9)

            # Ashtakavarga exists only for a birth chart; without one there is nothing to show
            sign_av = (
                _calculate_ashtakavarga(sign_idx, lang, moon_sign_idx=moon_sign_idx, natal_av=natal_av)
                if natal_av is not None and is_own_sign
                else None
            )
            sav_points = sign_av.sarvashtakavarga_points if sign_av else None

            vedha_adj = -4 if vedha_active else 0
            chandrashtama_adj = -6 if is_chandrashtama else 0
            sav_adj = 0 if sav_points is None else 2 if sav_points >= 30 else -2 if sav_points <= 25 else 0
            guru_adj = 3 if jup_diff in (2, 5, 7, 9, 11) else 0
            shani_adj = -3 if sat_diff in (1, 8, 12) else (2 if sat_diff in (3, 6, 11) else 0)
            panchak_health_adj = -3 if (panchak_info.is_panchak and panchak_info.severity == "high") else 0

            overall_sc = min(98, max(40, base_scores["overall"] + day_bonus + tara_adj + vedha_adj + chandrashtama_adj + mp_mods["overall"] // 2 + sav_adj + (guru_adj + shani_adj) // 2))
            career_sc = min(98, max(38, base_scores["career"] + day_bonus + (tara_adj // 2) + vedha_adj + mp_mods["career"] + guru_adj // 2 + shani_adj // 2))
            love_sc = min(98, max(38, base_scores["love"] + day_bonus + (tara_adj // 2) + mp_mods["love"] + (2 if jup_diff in (5, 7, 9) else 0)))
            finance_sc = min(98, max(38, base_scores["finance"] + day_bonus + tara_adj + vedha_adj + mp_mods["finance"] + sav_adj + guru_adj))
            health_sc = min(98, max(38, base_scores["health"] + day_bonus + (tara_adj // 2) + chandrashtama_adj + mp_mods["health"] + shani_adj + panchak_health_adj))

            # Canonical Vedic Rashi-Lord harmonic number (no non-client rashi_rules lucky_numbers)
            lord_num_table = {
                "Sun": [1, 10], "Moon": [2, 11], "Jupiter": [3, 12],
                "Mercury": [5, 14], "Venus": [6, 15], "Saturn": [8, 17], "Mars": [9, 18],
            }
            rashi_lord_nums = lord_num_table.get(sign_meta["lord"], [sign_idx + 1])
            chosen_lucky_num = rashi_lord_nums[(transit_house + vara_idx) % len(rashi_lord_nums)]

            # Authoritative Lucky color from client_rules.COLOURS (localized EN/BN/HI)
            client_colour_entry = client_rules.COLOURS[sign_idx % len(client_rules.COLOURS)]
            chosen_color_text = client_colour_entry.get(lang, client_colour_entry["en"])

            # Safe Auspicious window (never overlaps Rahu Kaal or Yamaganda!)
            lucky_time_window = _pick_safe_lucky_time(
                overall_sc, abhijit_str, midday_h, muhurat_len,
                r_start, r_end, y_start, y_end, sunrise_h, sunset_h,
                vara_idx, sign_idx, transit_house,
            )

            # Authentic 1952 Lal Kitab multi-trigger daily upay + Saptarishis Nakshatra + Verified Siddh Sutras
            vara_lord_str = vara_data["lord"]
            vara_lord_h = ((planet_signs.get(vara_lord_str, moon_sign_idx) - sign_idx) % 12) + 1
            lk_daily_upay, transit_nak_insight, siddh_note = _compute_transit_nakshatra_and_sutra_insights(
                nak_idx,
                pada,
                transit_house,
                sat_diff,
                jup_diff,
                vara_lord_str,
                vara_lord_h,
                planet_retrogrades,
                panchak_info.is_panchak,
                is_gandamoola,
                lang,
            )

            if lang == "hi":
                beej_mantra = rashi_extra.get("beej_mantra_hi") or rashi_extra.get("beej_mantra", "")
            elif lang == "bn":
                beej_mantra = rashi_extra.get("beej_mantra", "")
            else:
                beej_mantra = rashi_extra.get("beej_mantra_en") or rashi_extra.get("beej_mantra_hi") or rashi_extra.get("beej_mantra", "")
            charity_dana = rashi_extra.get(f"charity_{lang}", rashi_extra.get("charity_en", ""))

            # Localized remedy prioritizing Lal Kitab daily upay + Dana (eliminating English leak)
            remedy_text = lk_daily_upay or charity_dana

            # Dynamic Gochar enrichment across ALL 4 life sectors (zero static repetition)
            fav_planets = [mp["planet_local"] for mp in multi_planet_items if mp["status"] == "favourable" and mp["planet"] != "Moon"][:3]
            if fav_planets:
                fav_join = ", ".join(fav_planets)
                gochar_highlight = {
                    "en": f" Key supportive transits today: {fav_join}.",
                    "bn": f" আজ বিশেষ অনুকূল গ্রহের গোচর: {fav_join}।",
                    "hi": f" आज सहायक ग्रह गोचर: {fav_join}।",
                }[lang]
            else:
                gochar_highlight = ""

            nak_today_tag = {
                "en": f" Moon in {nak_master_today['name_en']} Pada {pada} ({tithi_data.get('name', '')}).",
                "bn": f" আজ {nak_master_today['name_bn']} নক্ষত্র পাদ {pada} ও {tithi_data.get('name', '')} চলমান।",
                "hi": f" आज {nak_master_today['name_hi']} नक्षत्र पाद {pada} व {tithi_data.get('name', '')} प्रभावी है।",
            }[lang]

            mp_by_planet = {mp["planet"]: mp for mp in multi_planet_items}
            venus_mp = mp_by_planet.get("Venus", {})
            jupiter_mp = mp_by_planet.get("Jupiter", {})
            mercury_mp = mp_by_planet.get("Mercury", {})
            mars_mp = mp_by_planet.get("Mars", {})
            saturn_mp = mp_by_planet.get("Saturn", {})

            if venus_mp.get("is_combust") or venus_mp.get("is_retrograde"):
                love_dyn = {
                    "en": f" Venus in {venus_mp.get('sign_local', '')} advises gentle patience in romance and avoiding ego misunderstandings.",
                    "bn": f" শুক্র {venus_mp.get('sign_local', '')}-এ থাকায় সম্পর্কে কোমল ধৈর্য রাখুন ও ভুল বোঝাবুঝি এড়িয়ে চলুন।",
                    "hi": f" शुक्र {venus_mp.get('sign_local', '')} में संवेदनशील होने से रिश्तों में मधुर धैर्य बनाए रखें।",
                }[lang]
            elif venus_mp.get("status") == "favourable" or jup_diff in (5, 7, 9, 11):
                love_dyn = {
                    "en": f" Venus in H{venus_mp.get('house_from_moon', '')} ({venus_mp.get('sign_local', '')}) deepens warmth, trust, and mutual affection.",
                    "bn": f" শুক্র {_nth(venus_mp.get('house_from_moon'), 'bn')} ভাবে ({venus_mp.get('sign_local', '')}) থাকায় দাম্পত্য ও সম্পর্কে উষ্ণতা বাড়বে।",
                    "hi": f" शुक्र {_nth(venus_mp.get('house_from_moon'), 'hi')} भाव ({venus_mp.get('sign_local', '')}) में होने से प्रेम व सौहार्द बढ़ेगा।",
                }[lang]
            else:
                love_dyn = ""

            if sav_points is not None and sav_points >= 30 and (jupiter_mp.get("status") == "favourable" or mercury_mp.get("status") == "favourable"):
                fin_dyn = {
                    "en": f" Strong SAV ({sav_points}/56) with supportive Jupiter/Mercury favours smart gains.",
                    "bn": f" সর্বাষ্টকবর্গ ({sav_points}/৫৬) ও বৃহস্পতি/বুধের অনুকূল গোচর আর্থিক লাভের সহায়ক।",
                    "hi": f" सशक्त सर्वाष्टकवर्ग ({sav_points}/56) व गुरु/बुध गोचर आर्थिक लाभ में सहायक है।",
                }[lang]
            elif sat_diff in (1, 8, 12) or venus_mp.get("status") == "unfavourable":
                fin_dyn = {
                    "en": f" Mercury H{mercury_mp.get('house_from_moon', '')} & Saturn transit counsel careful budgeting over speculative risks.",
                    "bn": f" বুধ ({_nth(mercury_mp.get('house_from_moon'), 'bn')} ভাবে) ও শনির গোচরে ঝুঁকিপূর্ণ বিনিয়োগের বদলে বাজেট সংযম শ্রেয়।",
                    "hi": f" बुध ({_nth(mercury_mp.get('house_from_moon'), 'hi')} भाव में) व शनि गोचर में सट्टेबाजी की बजाय बजट अनुशासन उत्तम रहेगा।",
                }[lang]
            else:
                fin_dyn = ""

            if panchak_info.is_panchak or is_gandamoola or mars_mp.get("status") == "unfavourable" or saturn_mp.get("is_combust"):
                health_dyn = {
                    "en": f" With Mars in {mars_mp.get('sign_local', '')} and today's {nak_master_today['name_en']} transit, prioritize hydration, rest, and steady routine.",
                    "bn": f" মঙ্গল {mars_mp.get('sign_local', '')} রাশিতে ও আজকের {nak_master_today['name_bn']} নক্ষত্র গোচরে পর্যাপ্ত বিশ্রাম ও জলপানে মনোযোগ দিন।",
                    "hi": f" मंगल {mars_mp.get('sign_local', '')} व {nak_master_today['name_hi']} नक्षत्र गोचर में विश्राम और जल-सेवन पर ध्यान दें।",
                }[lang]
            else:
                health_dyn = {
                    "en": f" Balanced vitality under {nak_master_today['name_en']} Pada {pada}; keep calm breathwork.",
                    "bn": f" আজ {nak_master_today['name_bn']} নক্ষত্রে শারীরিক ছন্দ স্থিতিশীল থাকবে; প্রাণায়াম উপকারী।",
                    "hi": f" आज {nak_master_today['name_hi']} नक्षत्र में स्वास्थ्य संतुलित रहेगा; प्राणायाम लाभकारी है।",
                }[lang]

            sign_horoscopes.append(
                DailySignHoroscope(
                    sign_index=sign_idx,
                    sign_name=sign_meta.get(lang, sign_meta["en"]),
                    sign_name_sanskrit=sign_meta["sa"],
                    symbol=sign_meta["symbol"],
                    transit_house=transit_house,
                    transit_house_name=lang_template["name"],
                    gochar_verdict=lang_template["verdict"],
                    overall_score=overall_sc,
                    career_score=career_sc,
                    love_score=love_sc,
                    finance_score=finance_sc,
                    health_score=health_sc,
                    summary=f"{lang_template['summary']}{moon_note}{nak_today_tag}{gochar_highlight}",
                    career_prediction=f"{lang_template['career']}{gochar_highlight}",
                    love_prediction=f"{lang_template['love']}{love_dyn}",
                    finance_prediction=f"{lang_template['finance']}{fin_dyn}",
                    health_prediction=f"{lang_template['health']}{health_dyn}",
                    lucky_number=chosen_lucky_num,
                    lucky_color=chosen_color_text,
                    lucky_time=lucky_time_window,
                    remedy=remedy_text,
                    favorable_direction=sign_meta.get(f"dir_{lang}", sign_meta["dir"]),
                    is_chandrashtama=is_chandrashtama,
                    chandrashtama_advice=chandrashtama_adv,
                    vedha_active=vedha_active,
                    vedha_planet=vedha_planet,
                    vedha_description=vedha_desc,
                    sade_sati_status=sade_sati_status,
                    guru_gochar_verdict=guru_status,
                    beej_mantra=beej_mantra,
                    charity_dana=charity_dana,
                    tara_bala=sign_tara_bala,
                    ashtakavarga=sign_av,
                    birth_stars=sign_stars,
                    is_own_sign=is_own_sign,
                    client_classifications=client_rules.get_sign_profile(sign_idx, lang),
                    nakshatra_pada_shift=kp_info,
                    planetary_drishtis=drishtis_on_moon,
                    multi_planet_gochar=multi_planet_items,
                    lal_kitab_daily_upay=lk_daily_upay,
                    siddh_sutra_note=siddh_note,
                    transit_nakshatra_insight=transit_nak_insight,
                )
            )

        # Compute dynamic SAV for 24h Biorhythm (the reader's own SAV when known, else the average of 28)
        bio_sav = next((h.ashtakavarga.sarvashtakavarga_points for h in sign_horoscopes if h.ashtakavarga), 28)

        biorhythm_timeline = _calculate_24h_biorhythm(
            horas_list,
            choghadiyas_16,
            ashtakavarga_pts=bio_sav,
            panchak_active=panchak_info.is_panchak,
            sunrise_h=sunrise_h,
            sunset_h=sunset_h,
            next_sunrise_h=next_sunrise_h,
            rahu_start=r_start,
            rahu_end=r_end,
            yama_start=y_start,
            yama_end=y_end,
            abhijit_start=ab_start,
            abhijit_end=ab_end,
        )

        # Daily Numerology Synergy using Sunrise Vara (0=Sun..6=Sat)
        num_synergy = _calculate_numerology_synergy(payload.birth_date, vara_idx, lang)

        # Dual Transit Insight (Moon vs Lagna)
        dual_insight = None
        eff_lagna = natal_lagna_idx if natal_lagna_idx is not None else payload.birth_lagna_index
        if eff_lagna is not None and 0 <= eff_lagna < 12:
            lagna_transit_house = (moon_sign_idx - eff_lagna) % 12 + 1
            ref_rashi = natal_moon_sign_idx if natal_moon_sign_idx is not None else moon_sign_idx
            m_house = (moon_sign_idx - ref_rashi) % 12 + 1
            lagna_meta = SIGN_NAMES_ORDERED[eff_lagna]
            dual_insight = _calculate_dual_transit(m_house, lagna_transit_house, lagna_meta.get(lang, lagna_meta["en"]), lang)

        calc_method = {
            "en": "Vedic Gochar (9-Planet Transit, Vedha w/ NO_VEDHA, Real Ashtakavarga, BNN & 1952 Lal Kitab)",
            "bn": "দৈনিক রাশিফল ও বৈদিক গোচর (৯-গ্রহ গোচর, বেধ ও ব্যতিক্রম, অষ্টকবর্গ, BNN ও ১৯৫২ লাল কিতাব উপায়)",
            "hi": "दैनिक राशिफल एवं वैदिक गोचर (9-ग्रह गोचर, वेध नियम, अष्टकवर्ग, BNN एवं 1952 लाल किताब उपाय)",
        }[lang]
        meta_engine = {
            "en": "NASA JPL DE440",
            "bn": "NASA JPL DE440 (খগোল গণনা)",
            "hi": "NASA JPL DE440 (खगोल गणना)",
        }[lang]
        ayan_labels = {
            "lahiri": {
                "en": "Lahiri (Chitra Paksha)",
                "bn": "লাহিড়ী (চিত্রপক্ষ অয়নাংশ)",
                "hi": "लाहिड़ी (चित्रा पक्ष अयनांश)",
            },
            "krishnamurti": {
                "en": "KP (Krishnamurti)",
                "bn": "কেপি (কৃষ্ণমূর্তি অয়নাংশ)",
                "hi": "केपी (कृष्णमूर्ति अयनांश)",
            },
            "bv_raman": {
                "en": "BV Raman",
                "bn": "বি. ভি. রমন অয়নাংশ",
                "hi": "बी. वी. रमन अयनांश",
            },
            "yukteshwar": {
                "en": "Sri Yukteshwar",
                "bn": "শ্রীযুক্তেশ্বর অয়নাংশ",
                "hi": "श्री युक्तेश्वर अयनांश",
            },
            "true_pushya": {
                "en": "True Pushya (Siddhanta)",
                "bn": "ট্রু পুষ্যা অয়নাংশ",
                "hi": "ट्रू पुष्य अयनांश",
            },
        }
        meta_ayan = ayan_labels.get(ayan_key, ayan_labels["lahiri"])[lang]
        meta_prec = {
            "en": "Astronomical sub-second arc accuracy",
            "bn": "আর্ক-সেকেন্ড সূক্ষ্ম জ্যোতির্বৈজ্ঞানিক নির্ভুলতা",
            "hi": "आर्क-सेकंड सूक्ष्म खगोलीय सटीकता",
        }[lang]

        response = DailyHoroscopeResponse(
            date=target_date.strftime("%Y-%m-%d"),
            day_of_week=vara_data.get(lang, vara_data["en"]),
            vara_lord=vara_data["lord"],
            moon_sign=moon_sign_meta.get(lang, moon_sign_meta["en"]),
            moon_sign_sanskrit=moon_sign_meta["sa"],
            moon_degree=moon_deg_formatted,
            sun_sign=sun_sign_meta.get(lang, sun_sign_meta["en"]),
            panchang=panchang_summary,
            signs=sign_horoscopes,
            personalized_profile=personalized_profile,
            numerology_synergy=num_synergy,
            biorhythm_timeline=biorhythm_timeline,
            dual_transit=dual_insight,
            calculation_meta={
                "engine": meta_engine,
                "ayanamsha": meta_ayan,
                "calculation_method": calc_method,
                "precision": meta_prec,
                "observer_coordinates": f"{payload.latitude}°N, {payload.longitude}°E",
                "is_natal_chart_based": natal_av is not None,
            },
        )

        _DAILY_HOROSCOPE_CACHE.set(cache_key, response)

        return response.model_copy()
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
