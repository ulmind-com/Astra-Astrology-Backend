"""100% In-House Vedic Muhurat & Kaal Calculation Engine via NASA JPL ephemeris.

Calculates:
1. Astronomical Sunrise, Sunset, Next Sunrise & Solar Noon for exact geographic coordinates.
2. Exact Core Kaal Windows based on classical 1/8th and 1/15th divisions:
   - Abhijit Muhurat (universal midday victory window)
   - Brahma Muhurat (pre-dawn spiritual awakening window)
   - Rahu Kaal (inauspicious 1/8th planetary shadow window)
   - Yamaganda / Yamaghanta (inauspicious 1/8th window)
   - Gulika Kaal (neutral/steadfast 1/8th window)
   - Vijaya Muhurat (afternoon victory window)
   - Godhuli Muhurat (twilight transition window)
   - Amrit Kaal & Durmuhurats
3. 16 Vedic Choghadiyas (8 Day + 8 Night) with active slot detection.
4. 24 Planetary Horas (12 Day + 12 Night) with active hora detection.
5. Milestone Auspicious Activity Guidance (Vivah, Griha Pravesh, Vahan, Vyapar, Gold, Vidya, Yatra, Namakaran).
6. Daily Panchang summary (Tithi, Nakshatra, Yoga, Karana, Vara).
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from loguru import logger

from app.schemas.astrology import (
    MuhuratBestTime,
    MuhuratChoghadiyaSlot,
    MuhuratHoraSlot,
    MuhuratMilestoneItem,
    MuhuratRequest,
    MuhuratResponse,
    MuhuratTimingWindow,
)
from app.services.astrology import muhurat_rules as rules
from app.services.astrology.calculator import (
    _require_swisseph,
    swe,
)
from app.services.astrology.moon_times import in_panchak
from app.services.astrology.panchang import (
    calculate_karana,
    calculate_tithi,
    calculate_yoga,
)
from app.services.astrology.panchang_day import (
    PanchangDay,
    ceremony_block,
    durmuhurta_windows,
)

Lang = Literal["en", "bn", "hi"]

# 7 Weekdays Master Data (0 = Monday, 6 = Sunday)
WEEKDAY_LORDS = [
    "Moon",     # Mon
    "Mars",     # Tue
    "Mercury",  # Wed
    "Jupiter",  # Thu
    "Venus",    # Fri
    "Saturn",   # Sat
    "Sun",      # Sun
]

WEEKDAY_NAMES: list[dict[str, str]] = [
    {"en": "Monday", "bn": "সোমবার", "hi": "सोमवार", "lord": "Moon"},
    {"en": "Tuesday", "bn": "মঙ্গলবার", "hi": "मंगलवार", "lord": "Mars"},
    {"en": "Wednesday", "bn": "বুধবার", "hi": "बुधवार", "lord": "Mercury"},
    {"en": "Thursday", "bn": "বৃহস্পতিবার", "hi": "गुरुवार", "lord": "Jupiter"},
    {"en": "Friday", "bn": "শুক্রবার", "hi": "शुक्रवार", "lord": "Venus"},
    {"en": "Saturday", "bn": "শনিবার", "hi": "शनिवार", "lord": "Saturn"},
    {"en": "Sunday", "bn": "রবিবার", "hi": "रविवार", "lord": "Sun"},
]

# 1/8th Daytime Division Orders (1-indexed segment 1..8)
# Monday=0, Tuesday=1, Wednesday=2, Thursday=3, Friday=4, Saturday=5, Sunday=6
RAHU_KAAL_PARTS = [2, 7, 5, 6, 4, 3, 8]
YAMAGANDA_PARTS = [4, 3, 2, 1, 7, 6, 5]
GULIKA_PARTS = [6, 5, 4, 3, 2, 1, 7]

# Choghadiya Sequence (Day)
DAY_CHOGHADIYA_ORDER = [
    ["amrit", "kaal", "shubh", "rog", "udveg", "char", "labh", "amrit"],  # Mon (0)
    ["rog", "udveg", "char", "labh", "amrit", "kaal", "shubh", "rog"],    # Tue (1)
    ["labh", "amrit", "kaal", "shubh", "rog", "udveg", "char", "labh"],    # Wed (2)
    ["shubh", "rog", "udveg", "char", "labh", "amrit", "kaal", "shubh"],  # Thu (3)
    ["char", "labh", "amrit", "kaal", "shubh", "rog", "udveg", "char"],    # Fri (4)
    ["kaal", "shubh", "rog", "udveg", "char", "labh", "amrit", "kaal"],    # Sat (5)
    ["udveg", "char", "labh", "amrit", "kaal", "shubh", "rog", "udveg"],  # Sun (6)
]

# Choghadiya Sequence (Night)
NIGHT_CHOGHADIYA_ORDER = [
    ["char", "rog", "kaal", "labh", "udveg", "shubh", "amrit", "char"],  # Mon
    ["kaal", "labh", "udveg", "shubh", "amrit", "char", "rog", "kaal"],  # Tue
    ["udveg", "shubh", "amrit", "char", "rog", "kaal", "labh", "udveg"],  # Wed
    ["amrit", "char", "rog", "kaal", "labh", "udveg", "shubh", "amrit"],  # Thu
    ["rog", "kaal", "labh", "udveg", "shubh", "amrit", "char", "rog"],    # Fri
    ["labh", "udveg", "shubh", "amrit", "char", "rog", "kaal", "labh"],  # Sat
    ["shubh", "amrit", "char", "rog", "kaal", "labh", "udveg", "shubh"],  # Sun
]

CHOGHADIYA_META: dict[str, dict[str, Any]] = {
    "amrit": {
        "en": "Amrit (Nectar)",
        "bn": "অমৃত (সর্বোত্তম শুভ)",
        "hi": "अमृत (सर्वोत्तम शुभ)",
        "quality": "super_auspicious",
        "lord": "Moon",
        "desc_en": "Supreme auspicious window for all spiritual and milestone commencements.",
        "desc_bn": "সর্বপ্রকার শুভ সংস্কার, পূজা ও গুরুত্বপূর্ণ চুক্তি স্বাক্ষরের শ্রেষ্ঠ সময়।",
        "desc_hi": "सर्वश्रेष्ठ शुभ मुहूर्त, नए कार्य एवं मंगल अनुष्ठानों हेतु उपयुक्त।",
    },
    "shubh": {
        "en": "Shubh (Auspicious)",
        "bn": "শুভ (মঙ্গলময়)",
        "hi": "शुभ (मंगलकारी)",
        "quality": "auspicious",
        "lord": "Jupiter",
        "desc_en": "Highly auspicious for ceremonies, purchases, weddings, and investments.",
        "desc_bn": "বিবাহ, গৃহপ্রবেশ, স্বর্ণক্রয় ও নতুন বিনিয়োগের জন্য বিশেষ অনুকূল।",
        "desc_hi": "विवाह, गृहप्रवेश एवं शुभ मांगलिक कार्यों हेतु उत्तम।",
    },
    "labh": {
        "en": "Labh (Gain/Profit)",
        "bn": "লাভ (সমৃদ্ধি)",
        "hi": "लाभ (उन्नति)",
        "quality": "auspicious",
        "lord": "Mercury",
        "desc_en": "Excellent for commerce, business expansion, signing deals, and education.",
        "desc_bn": "বাণিজ্য আরম্ভ, নতুন ব্যবসা, চুক্তি স্বাক্ষর ও অর্থাগমের পক্ষে প্রশস্ত।",
        "desc_hi": "व्यापार, आर्थिक लेनदेन और लाभप्रद कार्य आरंभ करने हेतु शुभ।",
    },
    "char": {
        "en": "Char (Motion/Dynamic)",
        "bn": "চর (চলনশীল)",
        "hi": "चर (गतिशील)",
        "quality": "neutral",
        "lord": "Venus",
        "desc_en": "Ideal for travel, journey start, vehicle purchase, and dynamic actions.",
        "desc_bn": "ভ্রমণ, যানবাহন ক্রয় ও গতিশীল কাজের জন্য অনুকূল, স্থাবর কাজের জন্য সাধারণ।",
        "desc_hi": "यात्रा, वाहन क्रय एवं गतिशीलता से जुड़े कार्यों हेतु श्रेष्ठ।",
    },
    "udveg": {
        "en": "Udveg (Anxiety/Sun)",
        "bn": "উদ্বেগ (বর্জনীয়)",
        "hi": "उद्वेग (त्याज्य)",
        "quality": "inauspicious",
        "lord": "Sun",
        "desc_en": "Avoid commencing new ventures; government work may be done cautiously.",
        "desc_bn": "মানসিক অস্থিরতা ও বাধার সৃষ্টি হতে পারে; নতুন উদ্যোগ পরিহার করুন।",
        "desc_hi": "मानसिक चिंता व कलह की संभावना, नए कार्यों से बचें।",
    },
    "kaal": {
        "en": "Kaal (Loss/Saturn)",
        "bn": "কাল (অশুভ)",
        "hi": "काल (अशुभ)",
        "quality": "inauspicious",
        "lord": "Saturn",
        "desc_en": "Inauspicious window ruled by Saturn. Strictly avoid auspicious beginnings.",
        "desc_bn": "শনির প্রভাবযুক্ত অশুভ কাল; শুভ কর্ম ও আর্থিক লেনদেন বর্জনীয়।",
        "desc_hi": "शनि शासित अशुभ समय, शुभ कार्य आरंभ न करें।",
    },
    "rog": {
        "en": "Rog (Illness/Mars)",
        "bn": "রোগ (পীড়াদায়ক)",
        "hi": "रोग (अशुभ)",
        "quality": "inauspicious",
        "lord": "Mars",
        "desc_en": "Afflicted period ruled by Mars. Avoid medical treatments or dispute initiation.",
        "desc_bn": "বিবাদ, দ্বন্দ্ব ও অসুস্থতার ঝুঁকি থাকে; বিতর্ক ও শুভ সূচনা বর্জনীয়।",
        "desc_hi": "विवाद एवं रोगकारक प्रभाव, शांति व संयम बनाए रखें।",
    },
}

_WINDOW_NAMES: dict[str, dict[str, str]] = {
    "abhijit": {"en": "Abhijit", "bn": "অভিজিৎ", "hi": "अभिजित"},
    "godhuli": {"en": "Godhuli", "bn": "গোধূলি", "hi": "गोधूलि"},
}

# Chaldean planetary hora sequence
CHALDEAN_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]

HORA_DESCRIPTIONS: dict[str, dict[str, Any]] = {
    "Sun": {
        "activities_en": "Meeting officials, leadership roles, gold dealings, administrative tasks.",
        "activities_bn": "প্রশাসনিক কাজ, উচ্চপদস্থ ব্যক্তির সাক্ষাৎ, স্বর্ণ ক্রয় ও নেতৃত্বের সূচনা।",
        "activities_hi": "सरकारी कार्य, उच्चाधिकारियों से भेंट, पदभार ग्रहण।",
    },
    "Moon": {
        "activities_en": "Starting journeys, public relations, gardening, food, silver purchases.",
        "activities_bn": "জলীয় কাজ, রৌপ্য ক্রয়, খাদ্যসামগ্রী বাণিজ্য, গৃহস্থালি ও ভ্রমণ।",
        "activities_hi": "यात्रा, जनसंपर्क, जल सम्बन्धी कार्य एवं गृहस्थी की शुरुआत।",
    },
    "Mars": {
        "activities_en": "Physical competition, surgery, real estate litigation, technical repairs.",
        "activities_bn": "অস্ত্রোপচার, প্রযুক্তিগত কাজ, শারীরিক ব্যায়াম ও আইনি প্রতিরক্ষা।",
        "activities_hi": "शस्त्र, चिकित्सा, तकनीकी कार्य एवं प्रतिस्पर्धा।",
    },
    "Mercury": {
        "activities_en": "Signing contracts, publishing, accounts, trade, learning new skills.",
        "activities_bn": "চুক্তি স্বাক্ষর, নতুন ব্যবসা, হিসাবনিকাশ, লেখালেখি ও বিদ্যাচর্চা।",
        "activities_hi": "व्यापार, लेखा-जोखा, विद्यारम्भ, लेखन एवं नवीन अनुबंध।",
    },
    "Jupiter": {
        "activities_en": "Religious ceremonies, investing, approaching mentors, wedding prep.",
        "activities_bn": "ধর্মীয় আচার, গুরুদর্শন, দীক্ষা গ্রহণ, অর্থ বিনিয়োগ ও বিদ্যালাভ।",
        "activities_hi": "यज्ञ, पूजन, गुरु कृपा, धार्मिक कार्य एवं बड़े निवेश।",
    },
    "Venus": {
        "activities_en": "Artistic work, buying luxury items, jewellery, music, romantic meetings.",
        "activities_bn": "শিল্পকলা, অলংকার ক্রয়, সংগীত, গৃহসজ্জা ও রোমান্টিক মিলন।",
        "activities_hi": "कला, सौंदर्य प्रसाधन, आभूषण क्रय एवं प्रेम संबंध।",
    },
    "Saturn": {
        "activities_en": "Iron/oil deals, deep meditation, labor management, laying foundations.",
        "activities_bn": "ভিত্তিস্থাপন, লোহার কাজ, তেল বাণিজ্য, সাধনা ও কঠোর শ্রম।",
        "activities_hi": "नींव डालना, तेल व लोहे का कार्य, गहन साधना।",
    },
}

MILESTONES_CANON: list[dict[str, Any]] = [
    {
        "id": "vivah",
        "name": {"en": "Marriage (Vivah)", "bn": "শুভ বিবাহ মুহূর্ত", "hi": "शुभ विवाह मुहूर्त"},
        "tagline": {
            "en": "Sacred bond of seven vows under divine celestial witness",
            "bn": "সপ্তপদী ও অগ্নিসাক্ষী রেখে আজীবন সৌহার্দ্য বন্ধন",
            "hi": "अग्नि साक्षी एवं सप्तपदी द्वारा आजीवन पावन परिणय सूत्र",
        },
        "desc": {
            "en": "Optimal planetary alignments ensuring everlasting marital fidelity and family harmony.",
            "bn": "আজীবন দাম্পত্য সুখ, সৌহার্দ্য ও বংশবৃদ্ধির জন্য শাস্ত্রীয় গ্রহ-নক্ষত্র ও লগ্ন বিচার।",
            "hi": "सुखी दांपत्य जीवन, वंश वृद्धि और पारिवारिक सौहार्द हेतु सर्वश्रेष्ठ लग्न व ग्रह स्थिति।",
        },
        "shloka": "॥ धर्मे च अर्थे च कामे च नातिचरामि ॥",
        "shloka_meaning": {
            "en": "“In righteous duty, prosperity, and love, I shall remain devoted forever.”",
            "bn": "“ধর্ম, অর্থ ও কামে আমি আজীবন তোমার প্রতি নিষ্ঠাবান থাকিব।”",
            "hi": "“धर्म, अर्थ और काम में मैं सदैव तुम्हारा साथ निभाऊँगा।”",
        },
        "best_nakshatras": "Rohini, Mrigashira, Magha, Uttara Phalguni, Hasta, Swati, Anuradha, Mula, Uttara Ashadha, Uttara Bhadrapada, Revati",
        "best_tithis": "Shukla Dvitiya, Tritiya, Panchami, Saptami, Dashami, Ekadashi, Trayodashi",
        "best_vara": "Monday, Wednesday, Thursday, Friday",
        "best_choghadiya": "Amrit, Shubh, Labh (Day & Godhuli Kaal)",
        "caution": "Strictly avoid combustion of Jupiter or Venus, Bhadra Vishti Karana, Chaturmasya, and solar/lunar eclipses.",
        "scripture_ref": "Muhurat Chintamani · Vivah Prakarana (Sl. 12-24)",
    },
    {
        "id": "griha",
        "name": {"en": "Griha Pravesh", "bn": "গৃহপ্রবেশ মুহূর্ত", "hi": "गृह प्रवेश मुहूर्त"},
        "tagline": {
            "en": "Consecrating home soil with Mangal Kalash & Vastu Purusha blessings",
            "bn": "মঙ্গল কলশ স্থাপন ও বাস্তু পুরুষের আশীর্বাদে শান্তি লাভ",
            "hi": "मंगल कलश एवं वास्तु पुरुष कृपा से सुख-समृद्धि वास",
        },
        "desc": {
            "en": "Auspicious solar transitions for new dwelling entry to ensure generational peace.",
            "bn": "নতুন বাস্তুতে পরিবারের সুখ, শান্তি ও ধনবৃদ্ধির জন্য শাস্ত্রীয় গৃহপ্রবেশ লগ্ন।",
            "hi": "नए घर में वास करने पर वंश वृद्धि, सकारात्मक ऊर्जा और धन प्रवाह सुनिश्चित करने हेतु।",
        },
        "shloka": "॥ ॐ वास्तुपुरुषाय नमः सर्वविघ्नविनाशाय सर्वसौख्यप्रदायिने ॥",
        "shloka_meaning": {
            "en": "“Salutations to Vastu Purusha, remover of obstacles and bestowal of supreme felicity.”",
            "bn": "“বাস্তু পুরুষকে প্রণাম, যিনি সর্ব বিঘ্ন হরণকারী এবং সর্ব সৌখ্য প্রদানকারী।”",
            "hi": "“वास्तु पुरुष को प्रणाम, जो समस्त विघ्नों के नाशक और परम सुख के प्रदाता हैं।”",
        },
        "best_nakshatras": "Rohini, Mrigashira, Pushya, Uttara Phalguni, Hasta, Chitra, Anuradha, Uttara Ashadha, Uttara Bhadrapada, Revati",
        "best_tithis": "Shukla Paksha Dvitiya, Tritiya, Panchami, Saptami, Dashami, Ekadashi, Trayodashi",
        "best_vara": "Monday, Wednesday, Thursday, Friday",
        "best_choghadiya": "Amrit, Shubh, Labh (Morning to Midday)",
        "caution": "Avoid Tuesday, Sunday, Amavasya, Rikta Tithis (4th, 9th, 14th), and when the female head is in advanced pregnancy.",
        "scripture_ref": "Brihat Samhita · Vastu Vidya (Adhyaya 53)",
    },
    {
        "id": "vehicle",
        "name": {"en": "Vehicle Purchase (Vahan)", "bn": "যানবাহন ক্রয় মুহূর্ত", "hi": "वाहन क्रय मुहूर्त"},
        "tagline": {
            "en": "Protection on every journey under the chariot wheel of Surya",
            "bn": "পথের সুরক্ষায় ও নিরাপদ যাত্রায় নতুন গাড়ি ক্রয়ের ক্ষণ",
            "hi": "मार्ग रक्षा एवं दुर्घटना मुक्त यात्रा हेतु शुभ वाहन मुहूर्त",
        },
        "desc": {
            "en": "Fortunate planetary periods for purchasing, taking delivery, and inaugural drives.",
            "bn": "নিরাপদ ভ্রমণ, দীর্ঘস্থায়িত্ব ও দুর্ঘটনা রোধের উদ্দেশ্যে নতুন যান ক্রয়ের সঠিক ক্ষণ।",
            "hi": "सुरक्षित यात्रा, दीर्घायु और सुखद सफर सुनिश्चित करने के लिए वाहन डिलीवरी का समय।",
        },
        "shloka": "॥ भद्रं कर्णेभिः शृणुयाम देवा भद्रं पश्येमाक्षभिर्यजत्राः ॥",
        "shloka_meaning": {
            "en": "“May we hear and behold only what is auspicious through every turn of our journey.”",
            "bn": "“আমাদের পথের প্রতিটি পদক্ষেপে শুভ ও কল্যাণ বর্ষিত হোক।”",
            "hi": "“हमारी हर यात्रा में शुभता, सुरक्षा एवं मंगलमय दर्शन प्राप्त हों।”",
        },
        "best_nakshatras": "Ashwini, Rohini, Punarvasu, Pushya, Hasta, Swati, Shravana, Dhanishta, Shatabhisha",
        "best_tithis": "Pratipada, Tritiya, Panchami, Shashthi, Dashami, Ekadashi, Purnima",
        "best_vara": "Wednesday, Thursday, Friday, Sunday",
        "best_choghadiya": "Amrit, Shubh, Char (Moving energy)",
        "caution": "Avoid taking delivery during Rahu Kaal, Yamaghanta, Saturdays, and Tuesdays for private passenger cars.",
        "scripture_ref": "Muhurat Ganapati · Vahan Prakarana",
    },
    {
        "id": "business",
        "name": {"en": "Business Start (Vyapar)", "bn": "ব্যবসা ও বাণিজ্য আরম্ভ", "hi": "व्यापार एवं प्रतिष्ठान आरम्भ"},
        "tagline": {
            "en": "Invoking Mahalakshmi & Kuber for thriving commerce and profit",
            "bn": "মা লক্ষ্মী ও কুবেরের কৃপায় লাভজনক বাণিজ্যের সূচনা",
            "hi": "महालक्ष्मी व कुबेर कृपा से धन-धान्य एवं व्यापार वृद्धि",
        },
        "desc": {
            "en": "Optimal celestial configurations for opening commercial shops and signing contracts.",
            "bn": "নতুন দোকান, স্টার্টআপ বা বাণিজ্যিক চুক্তির মাধ্যমে নিরবচ্ছিন্ন ধনপ্রাপ্তির যোগ।",
            "hi": "दुकान उद्घाटन, नई फर्म स्थापना या बड़े व्यावसायिक अनुबंध हस्ताक्षर का श्रेष्ठ समय।",
        },
        "shloka": "॥ ॐ श्रीं ह्रीं क्लीं त्रिभुवन महालक्ष्म्यै अस्माकं दारिद्र्यं नाशय नाशय ॥",
        "shloka_meaning": {
            "en": "“O Divine Empress Lakshmi of the three realms, dissipate all lack and grant enduring prosperity.”",
            "bn": "“হে ত্রিভুবন জননী মহালক্ষ্মী, আমাদের সর্বপ্রকার দারিদ্র্য বিনাশ করিয়া চিরসমৃদ্ধি প্রদান করুন।”",
            "hi": "“हे त्रिभुवन व्यापिनी महालक्ष्मी, हमारे समस्त अभावों का नाश कर अक्षय धन वैभव प्रदान करें।”",
        },
        "best_nakshatras": "Ashwini, Rohini, Pushya, Uttara Phalguni, Hasta, Chitra, Anuradha, Revati",
        "best_tithis": "Shukla Pratipada, Dvitiya, Tritiya, Panchami, Saptami, Dashami, Ekadashi, Trayodashi",
        "best_vara": "Wednesday, Thursday, Friday",
        "best_choghadiya": "Labh (Profit), Amrit (Permanence), Shubh (Growth)",
        "caution": "Never begin under Rikta Tithis (4th, 9th, 14th) or during combust Mercury (Budha Astha).",
        "scripture_ref": "Muhurta Chintamani · Vyapar Prakarana",
    },
    {
        "id": "gold",
        "name": {"en": "Gold & Jewellery (Suvarna)", "bn": "স্বর্ণ ও রত্ন ক্রয় মুহূর্ত", "hi": "स्वर्ण एवं आभूषण क्रय"},
        "tagline": {
            "en": "Preserving Lakshmi in pure yellow metal under Pushya & Ravi Yoga",
            "bn": "পবিত্র পুখ্য নক্ষত্র ও রবিযোগে লক্ষ্মী স্বরূপ স্বর্ণ সঞ্চয়",
            "hi": "पुष्य नक्षत्र व रवि योग में अक्षय लक्ष्मी स्वरूप स्वर्ण अर्जन",
        },
        "desc": {
            "en": "Fortuitous muhurats for buying bullion, ornamental jewellery, and consecrated gemstones.",
            "bn": "ধাতব সম্পদ বৃদ্ধি এবং জ্যোতিষীয় রত্ন ধারণের জন্য সর্বশ্রেষ্ঠ পুণ্য সময়।",
            "hi": "सोने-चांदी के सिक्के, जेवर अथवा ज्योतिषी रत्नों की खरीद हेतु परम कल्याणकारी मुहूर्त।",
        },
        "shloka": "॥ ॐ हिरण्यगर्भाय नमः हिरण्यवर्णायै देव्यै नमोऽस्तु ते ॥",
        "shloka_meaning": {
            "en": "“Salutations to the golden primordial source and the golden-complexioned Divine Mother.”",
            "bn": "“হিরণ্যগর্ভ ও সুবর্ণবর্ণা দেবী মহালক্ষ্মীকে শত কোটি প্রণাম।”",
            "hi": "“सुवर्ण स्वरूप हिरण्यगर्भ एवं सुवर्णमयी भगवती को बारंबार नमन।”",
        },
        "best_nakshatras": "Pushya, Rohini, Hasta, Swati, Anuradha, Shravana, Shatabhisha",
        "best_tithis": "Dvitiya, Tritiya, Panchami, Saptami, Dashami, Ekadashi, Trayodashi, Purnima",
        "best_vara": "Thursday (Guru), Sunday (Surya), Friday",
        "best_choghadiya": "Amrit, Shubh, Labh",
        "caution": "Avoid purchase during Bhadra and solar eclipses; consecrated gemstone rings should be set in daylight hours.",
        "scripture_ref": "Skanda Purana · Suvarna Mahatmya",
    },
    {
        "id": "education",
        "name": {"en": "Education & Vidya (Akshararambha)", "bn": "বিদ্যারম্ভ ও দীক্ষা", "hi": "विद्यारम्भ एवं शिक्षा"},
        "tagline": {
            "en": "Invoking Devi Saraswati for wisdom, sharpness of intellect, and rhetoric",
            "bn": "দেবী সরস্বতীর চরণে জ্ঞান, বাগ্মিতা ও একাগ্রতা অর্জনের পবিত্র ক্ষণ",
            "hi": "माँ सरस्वती के पावन सानिध्य में ज्ञानार्जन व एकाग्रता का शुभारंभ",
        },
        "desc": {
            "en": "Golden hours for enrolling in universities, starting new courses, competitive exam prep, and Vedic initiation.",
            "bn": "নতুন শিক্ষাবর্ষ, উচ্চশিক্ষা, গবেষণাপত্র প্রকাশ ও আধ্যাত্মিক দীক্ষার জন্য প্রশস্ত।",
            "hi": "नवीन पाठ्यक्रम, उच्च शिक्षा, कोचिंग प्रवेश एवं परीक्षा की तैयारी हेतु शुभ मुहूर्त।",
        },
        "shloka": "॥ सरस्वति नमस्तुभ्यं वरदे कामरूपिणि विद्यारम्भं करिष्यामि सिद्धिर्भवतु मे सदा ॥",
        "shloka_meaning": {
            "en": "“O Goddess Saraswati, granter of boons, I begin my studies; may I always achieve success.”",
            "bn": "“হে বরদায়িনী দেবী সরস্বতী, আমি বিদ্যাচর্চা আরম্ভ করিতেছি; আমার সর্বদা সাফল্য হউক।”",
            "hi": "“हे वरदायिनी माँ सरस्वती, मैं विद्या आरम्भ कर रहा हूँ; मुझे सदा सफलता प्राप्त हो।”",
        },
        "best_nakshatras": "Ashwini, Rohini, Mrigashira, Punarvasu, Pushya, Hasta, Chitra, Swati, Anuradha, Shravana, Dhanishta, Shatabhisha, Revati",
        "best_tithis": "Shukla Dvitiya, Tritiya, Panchami (Vasant Panchami), Dashami, Ekadashi, Trayodashi",
        "best_vara": "Wednesday (Budha - Intellect), Thursday (Guru - Wisdom), Sunday",
        "best_choghadiya": "Labh (Absorption), Amrit (Permanence), Shubh (Wisdom)",
        "caution": "Avoid Amavasya, Ashtami, and combust Jupiter/Mercury.",
        "scripture_ref": "Brihat Jyotisha · Vidya Prakarana",
    },
    {
        "id": "yatra",
        "name": {"en": "Travel & Expedition (Yatra)", "bn": "যাত্রা ও ভ্রমণ মুহূর্ত", "hi": "यात्रा एवं गमन मुहूर्त"},
        "tagline": {
            "en": "Harmonizing planetary hora and Disha Shoola for effortless triumph",
            "bn": "দিকশূল বর্জন ও গ্রহের অনুকূলতায় কার্য সিদ্ধির নিরাপদ পথচলা",
            "hi": "दिशाशूल परिहार पूर्वक सुरक्षित व सफल यात्रा का पावन योग",
        },
        "desc": {
            "en": "Vedic criteria to avoid directional affliction (Disha Shoola) and travel in harmony with the ruling planetary hora.",
            "bn": "দূরপাল্লার সফর, বিদেশে চাকরি বা তীর্থযাত্রার প্রাক্কালে শুভ ক্ষণ ও দিক নির্ণয়।",
            "hi": "तीर्थ यात्रा, विदेश गमन अथवा महत्वपूर्ण व्यापारिक यात्रा हेतु सर्वोत्तम समय।",
        },
        "shloka": "॥ यात्राकाले शुभाः सर्वे ग्रहाः सन्तु प्रसन्नाः सुखदाः शिवाः ॥",
        "shloka_meaning": {
            "en": "“May all nine planets be peaceful, gentle, and auspicious during my expedition.”",
            "bn": "“যাত্রাকালে নবগ্রহ প্রসন্ন হয়ে পথকে নির্বিঘ্ন ও সুখদায়ক করুক।”",
            "hi": "“यात्रा काल में सभी ग्रह शुभ, शांत एवं कल्याणकारी फल प्रदान करें।”",
        },
        "best_nakshatras": "Ashwini, Mrigashira, Punarvasu, Pushya, Hasta, Anuradha, Shravana, Dhanishta, Revati",
        "best_tithis": "Shukla Dvitiya, Tritiya, Panchami, Saptami, Dashami, Trayodashi",
        "best_vara": "Wednesday, Thursday, Friday",
        "best_choghadiya": "Char (Motion), Labh (Gain), Amrit (Protection)",
        "caution": "Never embark toward a direction burdened by active Disha Shoola without scriptural remedy, nor during Rahu Kaal.",
        "scripture_ref": "Brihat Samhita · Yatra Adhyaya",
    },
    {
        "id": "namakaran",
        "name": {"en": "Namakaran Sanskar", "bn": "নামকরণ সংস্কার", "hi": "नामकरण संस्कार"},
        "tagline": {
            "en": "Imbuing the newborn with their Nakshatra syllable and lifelong fortune",
            "bn": "নবজাতকের জন্ম নক্ষত্র অনুযায়ী শুভ নাম ও পরমায়ু প্রার্থনা",
            "hi": "शिशु के जन्म नक्षत्र व चंद्र राशि के अनुसार सौभाग्यशाली नामकरण",
        },
        "desc": {
            "en": "Sacred Vedic sacrament held on the 10th, 11th, 12th, or 16th day after birth.",
            "bn": "শিশুর দীর্ঘায়ু, যশ ও সৌভাগ্য বৃদ্ধির উদ্দেশ্যে শাস্ত্রীয় নিয়মে শুভ নাম প্রদান।",
            "hi": "नवजात शिशु के दीर्घायु, यश और तेज की वृद्धि हेतु वैदिक नामकरण का पावन समय।",
        },
        "shloka": "॥ आयुष्यं वर्चस्वं पुष्टिं यशः कीर्तिं च वर्धताम् ॥",
        "shloka_meaning": {
            "en": "“May this child flourish with long life, spiritual radiance, strength, and honorable fame.”",
            "bn": "“এই শিশু পরমায়ু, প্রজ্ঞা, শারীরিক পুষ্টি ও নির্মল যশ লাভ করুক।”",
            "hi": "“यह शिशु दीर्घायु, आध्यात्मिक तेज, बल और उच्च कीर्ति प्राप्त करे।”",
        },
        "best_nakshatras": "Rohini, Uttara Phalguni, Uttara Ashadha, Uttara Bhadrapada, Hasta, Chitra, Anuradha, Revati",
        "best_tithis": "Shukla Dvitiya, Tritiya, Panchami, Saptami, Dashami, Trayodashi",
        "best_vara": "Monday, Wednesday, Thursday, Friday",
        "best_choghadiya": "Amrit, Shubh",
        "caution": "Avoid Amavasya, Rikta Tithis (4th, 9th, 14th), and Janma Nakshatra if unafflicted options are available.",
        "scripture_ref": "Parashara Grihya Sutra · Namakaran Vidhana",
    },
    {
        "id": "mundan",
        "name": {"en": "Mundan Sanskar", "bn": "মুণ্ডন ও চূড়াকরণ সংস্কার", "hi": "मुंडन (चूड़ाकर्म) संस्कार"},
        "tagline": {
            "en": "First sacred tonsure for child's longevity, brilliance & sattvic purity",
            "bn": "শিশুর দীর্ঘায়ু, বুদ্ধিবিকাশ ও সাত্ত্বিক পবিত্রতার জন্য প্রথম চূড়াকরণ",
            "hi": "शिशु के दीर्घायु, तेजस्विता एवं शुद्धता हेतु प्रथम केश-छेदन संस्कार",
        },
        "desc": {
            "en": "Performed during Uttarayan and bright lunar fortnights under gentle Nakshatras.",
            "bn": "উত্তরায়ণ ও শুক্লপক্ষে কোমল নক্ষত্রে শিশুর মঙ্গল কামনায় অনুষ্ঠিত হয়।",
            "hi": "उत्तरायण एवं शुक्ल पक्ष के मृदु-क्षिप्र नक्षत्रों में संपन्न किया जाता है।",
        },
        "shloka": "॥ येन आवपत् सविता क्षुरेण सोमस्य राज्ञो वरुणस्य विद्वान् ॥",
        "shloka_meaning": {
            "en": "“May Lord Savita bless this child with auspicious vitality and clarity of mind.”",
            "bn": "“ভগবান সবিতা এই শিশুর আয়ু, তেজ ও প্রজ্ঞা বৃদ্ধি করুন।”",
            "hi": "“भगवान सविता इस शिशु को दीर्घ आयु, तेज और मेधा प्रदान करें।”",
        },
        "best_nakshatras": "Ashwini, Mrigashira, Punarvasu, Pushya, Hasta, Chitra, Swati, Jyeshtha, Shravana, Dhanishta, Shatabhisha, Revati",
        "best_tithis": "Dvitiya, Tritiya, Panchami, Saptami, Dashami, Ekadashi, Trayodashi",
        "best_vara": "Monday, Wednesday, Thursday, Friday",
        "best_choghadiya": "Amrit, Shubh, Labh",
        "caution": "Avoid Amavasya, Rikta Tithis, combustion of Jupiter/Venus (Tara/Guru Asta), and Chaturmasya.",
        "scripture_ref": "Ashvalayana Grihya Sutra · Chudakarana",
    },
]


SEASON_BLOCKS: dict[str, dict[str, str]] = {
    "kharmas": {
        "en": "Kharmas is running (the Sun is in Sagittarius or Pisces)",
        "bn": "এখন খরমাস চলছে (সূর্য ধনু বা মীন রাশিতে)",
        "hi": "अभी खरमास चल रहा है (सूर्य धनु या मीन राशि में)",
    },
    "chaturmas": {
        "en": "Chaturmas is running (from Devshayani to Devutthana Ekadashi)",
        "bn": "এখন চাতুর্মাস্য চলছে (শয়ন একাদশী থেকে উত্থান একাদশী)",
        "hi": "अभी चातुर्मास चल रहा है (देवशयनी से देवउठनी एकादशी तक)",
    },
}

_CHOGHADIYA_WORDS: dict[str, tuple[tuple[str, str], ...]] = {
    "bn": (
        ("Day & Godhuli Kaal", "দিনে ও গোধূলিতে"), ("Morning to Midday", "সকাল থেকে দুপুর"),
        ("Moving energy", "গতিশীল"), ("Profit", "মুনাফা"), ("Permanence", "স্থায়িত্ব"),
        ("Growth", "বৃদ্ধি"), ("Absorption", "আয়ত্ত"), ("Wisdom", "জ্ঞান"), ("Motion", "গতি"),
        ("Gain", "প্রাপ্তি"), ("Protection", "সুরক্ষা"),
        ("Amrit", "অমৃত"), ("Shubh", "শুভ"), ("Labh", "লাভ"), ("Char", "চর"),
    ),
    "hi": (
        ("Day & Godhuli Kaal", "दिन व गोधूलि में"), ("Morning to Midday", "सुबह से दोपहर"),
        ("Moving energy", "गतिशील"), ("Profit", "मुनाफ़ा"), ("Permanence", "स्थायित्व"),
        ("Growth", "वृद्धि"), ("Absorption", "ग्रहण"), ("Wisdom", "ज्ञान"), ("Motion", "गति"),
        ("Gain", "प्राप्ति"), ("Protection", "सुरक्षा"),
        ("Amrit", "अमृत"), ("Shubh", "शुभ"), ("Labh", "लाभ"), ("Char", "चर"),
    ),
}


def localize_choghadiya_list(text: str, lang: Lang) -> str:
    """The canon keeps its best-choghadiya notes in English."""
    for en, local in _CHOGHADIYA_WORDS.get(lang, ()):
        text = text.replace(en, local)
    return text


def evaluate_milestone_compatibility(
    *,
    milestone: dict[str, Any],
    weekday_en: str,
    weekday_local: str,
    tithi_name: str,
    tithi_within: int,
    tithi_idx: int,
    nak_name: str,
    nak_name_en: str,
    is_bhadra: bool,
    is_panchak: bool = False,
    is_gandamoola: bool = False,
    guru_asta: bool = False,
    shukra_asta: bool = False,
    budha_asta: bool = False,
    season: str = "",
    bhadra_kaal: str = "",
    lang: Lang = "en",
) -> tuple[str, dict[str, str]]:
    """Shared Panchang milestone compatibility evaluator (Vara, Tithi, Nakshatra, Bhadra, Panchak, Gandamoola, Combustion)."""
    m_id = str(milestone.get("id", ""))
    m_names = milestone.get("name", {})
    is_rikta = tithi_within in (4, 9, 14)
    is_amavasya = tithi_idx == 30
    when = f" {bhadra_kaal}" if bhadra_kaal else ""
    weekday_idx = next(i for i, d in enumerate(WEEKDAY_NAMES) if d["en"] == weekday_en)
    is_vara_fav = weekday_idx in rules.BEST_VARAS[m_id]
    is_nak_fav = rules.nakshatra_fits(m_id, rules.nakshatra_index(nak_name_en))
    is_tithi_fav = rules.tithi_fits(m_id, tithi_idx)

    # Classical Guru/Shukra Combustion (Tara-Asta) blocks major Samskaras & Vivah/Griha
    if (guru_asta or shukra_asta) and m_id in rules.ASTA_AVOID:
        asta_en = "Jupiter" if guru_asta else "Venus"
        asta_bn = "বৃহস্পতি" if guru_asta else "শুক্র"
        asta_hi = "गुरु" if guru_asta else "शुक्र"
        return "Avoid", {
            "en": f"Caution: {asta_en} is Combust (Asta). Postpone {m_names.get('en', m_id)} ceremonies per Muhurat Chintamani.",
            "bn": f"সতর্কতা: বর্তমানে {asta_bn} অস্তমিত (মৌঢ্য দোষ)। {m_names.get('bn', m_id)} স্থগিত রাখা শাস্ত্রসম্মত।",
            "hi": f"सावधानी: वर्तमान में {asta_hi} अस्त (मौढ्य दोष) है। {m_names.get('hi', m_id)} टालना शास्त्रसम्मत है।",
        }

    if season:
        why = SEASON_BLOCKS[season]
        return "Avoid", {
            "en": f"Caution: {why['en']}. {m_names.get('en', m_id)} waits until it ends.",
            "bn": f"সতর্কতা: {why['bn']}। এটি শেষ না হওয়া পর্যন্ত {m_names.get('bn', m_id)} স্থগিত রাখুন।",
            "hi": f"सावधानी: {why['hi']}। इसके समाप्त होने तक {m_names.get('hi', m_id)} टालें।",
        }

    is_amavasya = is_amavasya and m_id in rules.AMAVASYA_AVOID
    if is_amavasya or (is_bhadra and m_id in rules.BHADRA_AVOID):
        return "Avoid", {
            "en": f"Caution: Today has {'Amavasya' if is_amavasya else 'Bhadra (Vishti Karana)' + when}. Postpone {m_names.get('en', m_id)} ceremonies.",
            "bn": f"সতর্কতা: আজ {'অমাবস্যা' if is_amavasya else 'ভদ্রা (বিষ্টি করণ)' + when} চলমান। {m_names.get('bn', m_id)} স্থগিত রাখা শ্রেয়।",
            "hi": f"सावधानी: आज {'अमावस्या' if is_amavasya else 'भद्रा (विष्टि करण)' + when} होने से {m_names.get('hi', m_id)} टालना श्रेयस्कर है।",
        }

    if is_panchak and m_id in rules.PANCHAK_AVOID:
        return "Avoid", {
            "en": f"Caution: Active Panchak ({nak_name_en}) advises postponing {m_names.get('en', m_id)} / South-ward construction.",
            "bn": f"সতর্কতা: আজ পঞ্চক দোষ ({nak_name}) চলায় {m_names.get('bn', m_id)} ও নির্মাণ/যাত্রা এড়িয়ে চলাই শ্রেয়।",
            "hi": f"सावधानी: आज पंचक दोष ({nak_name}) प्रभावी होने से {m_names.get('hi', m_id)} टालना श्रेयस्कर है।",
        }

    if is_gandamoola and m_id in rules.GANDAMOOLA_CARE:
        return "Moderate", {
            "en": f"Gandamoola Nakshatra ({nak_name_en}): consult peaceful Muhurat / perform Shanti before {m_names.get('en', m_id)}.",
            "bn": f"গণ্ডমূল নক্ষত্র ({nak_name}): {m_names.get('bn', m_id)}-এর আগে নক্ষত্র শান্তি ও শুভক্ষণ যাচাই আবশ্যক।",
            "hi": f"गंडमूल नक्षत्र ({nak_name}): {m_names.get('hi', m_id)} से पूर्व गंडमूल शांति एवं मुहूर्त विचार आवश्यक है।",
        }

    if is_rikta and m_id in rules.RIKTA_CARE:
        return "Moderate", {
            "en": f"Today falls on a Rikta Tithi ({tithi_name}). Proceed only in Abhijit or Amrit/Shubh window with prayer.",
            "bn": f"আজ রিক্তা তিথি ({tithi_name})। জরুরি হলে কেবল অভিজিৎ বা অমৃত/শুভ মুহূর্তে সম্পন্ন করুন।",
            "hi": f"आज रिक्ता तिथि ({tithi_name}) है। अति आवश्यक होने पर केवल अभिजित या अमृत चौघड़िया में करें।",
        }

    if tithi_within == 8 and m_id == "education":
        return "Moderate", {
            "en": f"Today is Ashtami ({tithi_name}), which its canon sets aside for beginning studies. Another day is better.",
            "bn": f"আজ অষ্টমী ({tithi_name}), শাস্ত্রে এই তিথিতে বিদ্যারম্ভ বারণ। অন্য দিন বেছে নেওয়া ভালো।",
            "hi": f"आज अष्टमी ({tithi_name}) है, शास्त्र में इस तिथि पर विद्यारंभ वर्जित है। दूसरा दिन चुनना अच्छा है।",
        }

    dim = "Jupiter" if guru_asta and m_id in rules.GURU_ASTA_CARE else "Mercury" if budha_asta and m_id in rules.BUDHA_ASTA_CARE else ""
    if dim:
        planet = rules.PLANETS[dim]
        return "Moderate", {
            "en": f"{planet['en']} is combust, close to the Sun. {m_names.get('en', m_id)} is stronger once it rises again.",
            "bn": f"{planet['bn']} এখন সূর্যের কাছে অস্ত। {planet['bn']} উদিত হওয়ার পর {m_names.get('bn', m_id)} বেশি শুভ।",
            "hi": f"{planet['hi']} अभी सूर्य के निकट अस्त है। {planet['hi']} के उदय के बाद {m_names.get('hi', m_id)} अधिक शुभ है।",
        }

    if weekday_idx in rules.CAUTION_VARAS.get(m_id, ()):
        return "Moderate", {
            "en": f"{weekday_en} is not advised for {m_names.get('en', m_id)}. If it cannot wait, use an Amrit or Shubh Choghadiya.",
            "bn": f"{m_names.get('bn', m_id)}-এর জন্য {weekday_local} প্রশস্ত নয়। অপেক্ষা করা না গেলে অমৃত বা শুভ চোঘড়িয়ায় করুন।",
            "hi": f"{m_names.get('hi', m_id)} के लिए {weekday_local} उचित नहीं है। रुकना संभव न हो तो अमृत या शुभ चौघड़िया में करें।",
        }

    # The star comes first: without it a good weekday or tithi alone does not make the day
    if is_nak_fav and is_vara_fav and is_tithi_fav:
        return "Favorable", {
            "en": f"Highly auspicious: {weekday_en}, {tithi_name} and {nak_name_en} Nakshatra all suit {m_names.get('en', m_id)}.",
            "bn": f"অতি শুভ সংযোগ: {weekday_local}, {tithi_name} ও {nak_name} নক্ষত্র, তিনটিই {m_names.get('bn', m_id)}-এর অনুকূল।",
            "hi": f"अति शुभ संयोग: {weekday_local}, {tithi_name} और {nak_name} नक्षत्र, तीनों {m_names.get('hi', m_id)} के अनुकूल हैं।",
        }

    if is_nak_fav and (is_vara_fav or is_tithi_fav):
        second = (
            (weekday_en, weekday_local, weekday_local) if is_vara_fav
            else (tithi_name, tithi_name, tithi_name)
        )
        return "Favorable", {
            "en": f"{nak_name_en} Nakshatra and {second[0]} both suit {m_names.get('en', m_id)}.",
            "bn": f"{nak_name} নক্ষত্র ও {second[1]} দুটিই {m_names.get('bn', m_id)}-এর অনুকূল।",
            "hi": f"{nak_name} नक्षत्र और {second[2]} दोनों {m_names.get('hi', m_id)} के अनुकूल हैं।",
        }

    if is_nak_fav:
        return "Moderate", {
            "en": f"{nak_name_en} Nakshatra suits {m_names.get('en', m_id)}, but neither {weekday_en} nor {tithi_name} is among its best. Use an auspicious Choghadiya.",
            "bn": f"{nak_name} নক্ষত্র {m_names.get('bn', m_id)}-এর অনুকূল, তবে {weekday_local} বা {tithi_name} সেরা দিনের তালিকায় নেই। শুভ চোঘড়িয়া বেছে নিন।",
            "hi": f"{nak_name} नक्षत्र {m_names.get('hi', m_id)} के अनुकूल है, पर {weekday_local} या {tithi_name} श्रेष्ठ सूची में नहीं हैं। शुभ चौघड़िया चुनें।",
        }

    return "Moderate", {
        "en": f"{nak_name_en} is not among the best Nakshatras for {m_names.get('en', m_id)}. If it cannot wait, use an auspicious Choghadiya or Abhijit.",
        "bn": f"{nak_name} নক্ষত্র {m_names.get('bn', m_id)}-এর সেরা নক্ষত্রের মধ্যে নেই। অপেক্ষা করা না গেলে শুভ চোঘড়িয়া বা অভিজিৎ মুহূর্ত বেছে নিন।",
        "hi": f"{nak_name} नक्षत्र {m_names.get('hi', m_id)} के श्रेष्ठ नक्षत्रों में नहीं है। रुकना संभव न हो तो शुभ चौघड़िया या अभिजित मुहूर्त चुनें।",
    }


def _fmt_time(dec_hour: float) -> str:
    """Converts decimal hour [0, 24) to 'hh:mm AM/PM'."""
    dec_hour = dec_hour % 24.0
    h = int(dec_hour)
    m = int(round((dec_hour - h) * 60))
    if m >= 60:
        h = (h + 1) % 24
        m = 0
    period = "AM" if h < 12 else "PM"
    display_h = 12 if h in (0, 12) else h % 12
    return f"{display_h:02d}:{m:02d} {period}"


def _is_active_window(start_dec: float, end_dec: float, now_dec: float) -> bool:
    """Checks if current decimal hour falls within [start_dec, end_dec], handling midnight wrap."""
    start_dec = start_dec % 24.0
    end_dec = end_dec % 24.0
    if start_dec < end_dec:
        return start_dec <= now_dec < end_dec
    else:  # Spans across midnight
        return now_dec >= start_dec or now_dec < end_dec


def calculate_muhurat_report(payload: MuhuratRequest) -> MuhuratResponse:
    """Calculates comprehensive Vedic Muhurat report with astronomical precision."""
    _require_swisseph()

    # The reader's own today: in India the date turns five and a half hours before UTC's
    tz_offset = payload.timezone
    local_now = datetime.now(timezone.utc) + timedelta(hours=tz_offset)
    target_date = local_now.date()
    if payload.date:
        try:
            target_date = datetime.strptime(payload.date.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass

    lat = payload.latitude
    lon = payload.longitude
    lang: Lang = payload.language if payload.language in ("en", "bn", "hi") else "en"

    # Julian day for local midnight converted to UT (consistent with daily_horoscope & panchang)
    geopos = (lon, lat, 0.0)
    jd_day_start = swe.julday(target_date.year, target_date.month, target_date.day, 0.0) - (tz_offset / 24.0)

    # 1. Astronomical Sunrise & Sunset using NASA JPL ephemeris
    rise_ut_jd: float | None = None
    try:
        rise_res = swe.rise_trans(jd_day_start, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, geopos)
        rise_ut_jd = float(rise_res[1][0])
        _, _, _, sunrise_h = swe.revjul(rise_ut_jd + tz_offset / 24.0)
    except Exception as exc:
        logger.warning(f"NASA JPL ephemeris sunrise calculation fallback: {exc}")
        sunrise_h = 5.75  # 05:45 AM fallback

    try:
        set_res = swe.rise_trans(jd_day_start, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, geopos)
        set_ut_jd = float(set_res[1][0])
        _, _, _, sunset_h = swe.revjul(set_ut_jd + tz_offset / 24.0)
    except Exception as exc:
        logger.warning(f"NASA JPL ephemeris sunset calculation fallback: {exc}")
        sunset_h = 17.5  # 05:30 PM fallback

    next_rise_ut_jd: float | None = None
    try:
        next_rise_res = swe.rise_trans(jd_day_start + 1.0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, geopos)
        next_rise_ut_jd = float(next_rise_res[1][0])
        _, _, _, next_sunrise_h = swe.revjul(next_rise_ut_jd + tz_offset / 24.0)
    except Exception:
        next_sunrise_h = sunrise_h

    # Durations
    day_duration = (sunset_h - sunrise_h) if sunset_h > sunrise_h else (sunset_h + 24.0 - sunrise_h)
    night_duration = (next_sunrise_h + 24.0 - sunset_h) % 24.0
    if night_duration <= 0.0:
        night_duration = 24.0 - day_duration

    # Hours since the local midnight of the date asked for. A window is running only inside that
    # day, from its sunrise to the next; on any other date nothing is (nan compares false).
    clock_h = (local_now.replace(tzinfo=None) - datetime.combine(target_date, datetime.min.time())).total_seconds() / 3600.0
    in_day = sunrise_h <= clock_h < 24.0 + next_sunrise_h
    current_user_hour_dec = clock_h % 24.0 if in_day else math.nan
    before_dawn_h = clock_h if 0.0 <= clock_h < sunrise_h else math.nan

    # Midday (Solar Noon)
    midday_h = (sunrise_h + day_duration / 2.0) % 24.0

    # Weekday determination
    weekday_idx = target_date.weekday()  # Mon = 0, Sun = 6
    weekday_meta = WEEKDAY_NAMES[weekday_idx]
    weekday_lord = WEEKDAY_LORDS[weekday_idx]

    # Daytime 1/8th division length
    day_part = day_duration / 8.0

    # 2. Core Kaal Windows
    # A. Abhijit Muhurat: 8th of 15 daytime muhurats
    muhurat_len = day_duration / 15.0
    abhijit_start = (sunrise_h + 7.0 * muhurat_len) % 24.0
    abhijit_end = (sunrise_h + 8.0 * muhurat_len) % 24.0
    is_abhijit_active = _is_active_window(abhijit_start, abhijit_end, current_user_hour_dec)

    abhijit_desc = {
        "en": "Midday victory window capable of counteracting a myriad of minor flaws. Supreme for major undertakings.",
        "bn": "দিনের অপরাজেয় ক্ষণ — যে কোনো জরুরি শুভ কর্ম নিষ্পত্তির শ্রেষ্ঠ সময়।",
        "hi": "दिन का सबसे शक्तिशाली विजय मुहूर्त — किसी भी महत्वपूर्ण शुभ कार्य हेतु सर्वश्रेष्ठ।",
    }
    if weekday_idx == 2:  # Wednesday special note
        abhijit_desc["en"] += " (Note: On Wednesdays, Abhijit is tainted by Mercury-Rahu interaction; perform with caution)."
        abhijit_desc["bn"] += " (বিশেষ জ্ঞাতব্য: বুধবারে রাহুর প্রভাবে কিছুটা প্রশমিত)।"
        abhijit_desc["hi"] += " (बुधवार को विशेष सावधानी अपेक्षित है)।"

    abhijit_win = MuhuratTimingWindow(
        id="abhijit",
        name={"en": "Abhijit Muhurat", "bn": "অভিজিৎ মুহূর্ত", "hi": "अभिजित मुहूर्त"},
        start_time=_fmt_time(abhijit_start),
        end_time=_fmt_time(abhijit_end),
        formatted=f"{_fmt_time(abhijit_start)} – {_fmt_time(abhijit_end)}",
        quality="super_auspicious",
        is_active=is_abhijit_active,
        description=abhijit_desc,
        **rules.window_works("abhijit", lang),
    )

    # B. Brahma Muhurat (approx 96m to 48m before sunrise)
    night_muhurat_len = night_duration / 15.0
    brahma_start = (sunrise_h - 2.0 * night_muhurat_len) % 24.0
    brahma_end = (sunrise_h - 1.0 * night_muhurat_len) % 24.0
    brahma_win = MuhuratTimingWindow(
        id="brahma",
        name={"en": "Brahma Muhurat", "bn": "ব্রহ্ম মুহূর্ত", "hi": "ब्रह्म मुहूर्त"},
        start_time=_fmt_time(brahma_start),
        end_time=_fmt_time(brahma_end),
        formatted=f"{_fmt_time(brahma_start)} – {_fmt_time(brahma_end)}",
        quality="super_auspicious",
        is_active=_is_active_window(brahma_start, brahma_end, before_dawn_h),
        description={
            "en": "Sacred pre-dawn window of maximum spiritual sattva. Best for meditation, yoga, and deep study.",
            "bn": "সর্বোচ্চ সত্ত্বগুণসম্পন্ন সময়। ঈশ্বর আরাধনা, ধ্যান, বিদ্যাভ্যাস ও যোগাসনের জন্য শ্রেষ্ঠ।",
            "hi": "अमृत वेला, ध्यान, योग, साधना एवं आत्मचिंतन हेतु सर्वाधिक पवित्र समय।",
        },
        **rules.window_works("brahma", lang),
    )

    # C. Rahu Kaal (1/8th daytime)
    rahu_part = RAHU_KAAL_PARTS[weekday_idx]
    rahu_start = (sunrise_h + (rahu_part - 1) * day_part) % 24.0
    rahu_end = (sunrise_h + rahu_part * day_part) % 24.0
    rahu_win = MuhuratTimingWindow(
        id="rahu_kaal",
        name={"en": "Rahu Kaal", "bn": "রাহুকাল", "hi": "राहुकाल"},
        start_time=_fmt_time(rahu_start),
        end_time=_fmt_time(rahu_end),
        formatted=f"{_fmt_time(rahu_start)} – {_fmt_time(rahu_end)}",
        quality="inauspicious",
        is_active=_is_active_window(rahu_start, rahu_end, current_user_hour_dec),
        description={
            "en": "Afflicted planetary shadow window. Strictly avoid embarking on new journeys, contracts, or purchases.",
            "bn": "রাহুর তীব্র দৃষ্টির সময়। নতুন চুক্তি, যাত্রা, কেনাকাটা ও শুভ সংস্কার বর্জন করুন।",
            "hi": "राहु की कुदृष्टि का समय। कोई भी नया अनुबंध, खरीद या यात्रा टालें।",
        },
        **rules.window_works("rahu_kaal", lang),
    )

    # D. Yamaganda / Yamaghanta (1/8th daytime)
    yama_part = YAMAGANDA_PARTS[weekday_idx]
    yama_start = (sunrise_h + (yama_part - 1) * day_part) % 24.0
    yama_end = (sunrise_h + yama_part * day_part) % 24.0
    yama_win = MuhuratTimingWindow(
        id="yamaganda",
        name={"en": "Yamaganda Kaal", "bn": "যমঘণ্ট কাল", "hi": "यमगण्ड काल"},
        start_time=_fmt_time(yama_start),
        end_time=_fmt_time(yama_end),
        formatted=f"{_fmt_time(yama_start)} – {_fmt_time(yama_end)}",
        quality="inauspicious",
        is_active=_is_active_window(yama_start, yama_end, current_user_hour_dec),
        description={
            "en": "Son of Saturn / Yama window. Inauspicious for commencement; activities may encounter severe hurdles.",
            "bn": "মৃত্যুঞ্জয় ও যমদেব সম্পর্কিত ক্ষণ; নতুন যাত্রা ও চিকিৎসা আরম্ভে বর্জনীয়।",
            "hi": "विघ्न एवं विलंबकारी समय, महत्वपूर्ण मांगलिक कार्य आरंभ न करें।",
        },
        **rules.window_works("yamaganda", lang),
    )

    # E. Gulika Kaal (1/8th daytime)
    guli_part = GULIKA_PARTS[weekday_idx]
    guli_start = (sunrise_h + (guli_part - 1) * day_part) % 24.0
    guli_end = (sunrise_h + guli_part * day_part) % 24.0
    guli_win = MuhuratTimingWindow(
        id="gulika",
        name={"en": "Gulika Kaal", "bn": "গুলিকা কাল", "hi": "गुलिक काल"},
        start_time=_fmt_time(guli_start),
        end_time=_fmt_time(guli_end),
        formatted=f"{_fmt_time(guli_start)} – {_fmt_time(guli_end)}",
        quality="remedial",
        is_active=_is_active_window(guli_start, guli_end, current_user_hour_dec),
        description={
            "en": "Son of Saturn window. Whatever is done during Gulika repeats itself; favorable for steady asset building.",
            "bn": "স্থায়ী সম্পদ ক্রয়ের জন্য প্রশমিত শুভ। তবে ঋণ গ্রহণ করবেন না, কারণ তা বারবার হতে পারে।",
            "hi": "स्थायी संपत्ति क्रय हेतु सामान्य, परंतु ऋण लेने से बचें।",
        },
        **rules.window_works("gulika", lang),
    )

    # F. Vijaya Muhurat (11th muhurat of daytime)
    vijaya_start = (sunrise_h + 10.0 * muhurat_len) % 24.0
    vijaya_end = (sunrise_h + 11.0 * muhurat_len) % 24.0
    vijaya_win = MuhuratTimingWindow(
        id="vijaya",
        name={"en": "Vijaya Muhurat", "bn": "বিজয় মুহূর্ত", "hi": "विजय मुहूर्त"},
        start_time=_fmt_time(vijaya_start),
        end_time=_fmt_time(vijaya_end),
        formatted=f"{_fmt_time(vijaya_start)} – {_fmt_time(vijaya_end)}",
        quality="auspicious",
        is_active=_is_active_window(vijaya_start, vijaya_end, current_user_hour_dec),
        description={
            "en": "Afternoon victory window. Excellent for litigation, disputes settlement, and ambitious challenges.",
            "bn": "বিকেল বেলার বিজয় ক্ষণ। মামলা-মোকদ্দমা নিষ্পত্তি, সমঝোতা ও প্রতিযোগিতার জন্য শুভ।",
            "hi": "अपराह्न का विजय काल, विवाद सुलझाने एवं प्रतियोगिता हेतु फलदायी।",
        },
        **rules.window_works("vijaya", lang),
    )

    # G. Godhuli Muhurat (twilight around sunset: 24 mins before to 24 mins after)
    godhuli_start = (sunset_h - 0.4) % 24.0
    godhuli_end = (sunset_h + 0.4) % 24.0
    godhuli_win = MuhuratTimingWindow(
        id="godhuli",
        name={"en": "Godhuli Muhurat", "bn": "গোধূলি মুহূর্ত", "hi": "गोधूलि मुहूर्त"},
        start_time=_fmt_time(godhuli_start),
        end_time=_fmt_time(godhuli_end),
        formatted=f"{_fmt_time(godhuli_start)} – {_fmt_time(godhuli_end)}",
        quality="auspicious",
        is_active=_is_active_window(godhuli_start, godhuli_end, current_user_hour_dec),
        description={
            "en": "Auspicious sunset window as cows return home. Sanctified for lighting lamps and marriage solemnization.",
            "bn": "সূর্যাস্তকালীন পবিত্র ক্ষণ। সন্ধ্যা আরতি, প্রদীপ প্রজ্জ্বলন ও বিবাহের জন্য শাস্ত্রীয়ভাবে প্রশস্ত।",
            "hi": "सायंकालीन पावन समय, संध्या आरती, विवाह एवं मांगलिक कार्यों हेतु शुभ।",
        },
        **rules.window_works("godhuli", lang),
    )

    # H. Durmuhurat: the inauspicious muhurtas of the weekday
    dur_muhurats: list[MuhuratTimingWindow] = []
    for m_num, d_start, d_end in durmuhurta_windows(weekday_idx, sunrise_h, sunset_h, next_sunrise_h):
        dur_muhurats.append(
            MuhuratTimingWindow(
                id=f"durmuhurat_{m_num}",
                name={"en": f"Durmuhurat ({m_num})", "bn": f"দুর্মুহূর্ত ({m_num})", "hi": f"दुर्मुहूर्त ({m_num})"},
                start_time=_fmt_time(d_start),
                end_time=_fmt_time(d_end),
                formatted=f"{_fmt_time(d_start)} – {_fmt_time(d_end)}",
                quality="inauspicious",
                is_active=_is_active_window(d_start, d_end, current_user_hour_dec),
                description={
                    "en": "Afflicted time segment during which all auspicious commencements are prohibited.",
                    "bn": "অশুভ সময়খণ্ড; এই সময়ে শুভ কার্য আরম্ভ শাস্ত্রানুসারে বর্জনীয়।",
                    "hi": "अशुभ मुहूर्त, इस समय नए मांगलिक कार्यों से बचें।",
                },
                **rules.window_works("durmuhurat", lang),
            )
        )

    # 3. 16 Vedic Choghadiyas (8 Day + 8 Night)
    choghadiyas: list[MuhuratChoghadiyaSlot] = []
    day_slots = DAY_CHOGHADIYA_ORDER[weekday_idx]
    for idx, c_key in enumerate(day_slots):
        slot_start = (sunrise_h + idx * day_part) % 24.0
        slot_end = (sunrise_h + (idx + 1) * day_part) % 24.0
        meta = CHOGHADIYA_META[c_key]
        choghadiyas.append(
            MuhuratChoghadiyaSlot(
                slot_index=idx + 1,
                name=meta["en"],
                name_translations={"en": meta["en"], "bn": meta["bn"], "hi": meta["hi"]},
                period_type="day",
                start_time=_fmt_time(slot_start),
                end_time=_fmt_time(slot_end),
                quality=meta["quality"],
                ruling_planet=meta["lord"],
                description={
                    "en": meta["desc_en"],
                    "bn": meta["desc_bn"],
                    "hi": meta["desc_hi"],
                },
                is_active=_is_active_window(slot_start, slot_end, current_user_hour_dec),
            )
        )

    night_part = night_duration / 8.0
    night_slots = NIGHT_CHOGHADIYA_ORDER[weekday_idx]
    for idx, c_key in enumerate(night_slots):
        slot_start = (sunset_h + idx * night_part) % 24.0
        slot_end = (sunset_h + (idx + 1) * night_part) % 24.0
        meta = CHOGHADIYA_META[c_key]
        choghadiyas.append(
            MuhuratChoghadiyaSlot(
                slot_index=idx + 9,
                name=meta["en"],
                name_translations={"en": meta["en"], "bn": meta["bn"], "hi": meta["hi"]},
                period_type="night",
                start_time=_fmt_time(slot_start),
                end_time=_fmt_time(slot_end),
                quality=meta["quality"],
                ruling_planet=meta["lord"],
                description={
                    "en": meta["desc_en"],
                    "bn": meta["desc_bn"],
                    "hi": meta["desc_hi"],
                },
                is_active=_is_active_window(slot_start, slot_end, current_user_hour_dec),
            )
        )

    # 4. 24 Planetary Horas (12 Day + 12 Night)
    horas: list[MuhuratHoraSlot] = []
    # Starting planet index in Chaldean order
    first_lord = weekday_lord
    chaldean_idx = CHALDEAN_ORDER.index(first_lord)
    day_hora_len = day_duration / 12.0

    for h_idx in range(12):
        p_lord = CHALDEAN_ORDER[(chaldean_idx + h_idx) % 7]
        h_start = (sunrise_h + h_idx * day_hora_len) % 24.0
        h_end = (sunrise_h + (h_idx + 1) * day_hora_len) % 24.0
        h_meta = HORA_DESCRIPTIONS[p_lord]
        horas.append(
            MuhuratHoraSlot(
                hora_index=h_idx + 1,
                start_time=_fmt_time(h_start),
                end_time=_fmt_time(h_end),
                lord=p_lord,
                nature=rules.HORA_NATURES[p_lord][lang],
                is_active=_is_active_window(h_start, h_end, current_user_hour_dec),
                activities=h_meta[f"activities_{lang}"] if f"activities_{lang}" in h_meta else h_meta["activities_en"],
            )
        )

    night_hora_len = night_duration / 12.0
    for h_idx in range(12):
        p_lord = CHALDEAN_ORDER[(chaldean_idx + 12 + h_idx) % 7]
        h_start = (sunset_h + h_idx * night_hora_len) % 24.0
        h_end = (sunset_h + (h_idx + 1) * night_hora_len) % 24.0
        h_meta = HORA_DESCRIPTIONS[p_lord]
        horas.append(
            MuhuratHoraSlot(
                hora_index=h_idx + 13,
                start_time=_fmt_time(h_start),
                end_time=_fmt_time(h_end),
                lord=p_lord,
                nature=rules.HORA_NATURES[p_lord][lang],
                is_active=_is_active_window(h_start, h_end, current_user_hour_dec),
                activities=h_meta[f"activities_{lang}"] if f"activities_{lang}" in h_meta else h_meta["activities_en"],
            )
        )

    # 5. Authentic Udaya Panchang (at local Sunrise JD) + Amrit Kaal + Milestone Evaluation
    from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER

    udaya_jd = rise_ut_jd if rise_ut_jd is not None else (jd_day_start + sunrise_h / 24.0)
    try:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        moon_res, _ = swe.calc_ut(udaya_jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        sun_res, _ = swe.calc_ut(udaya_jd, swe.SUN, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        jup_res, _ = swe.calc_ut(udaya_jd, swe.JUPITER, swe.FLG_SIDEREAL)
        ven_res, _ = swe.calc_ut(udaya_jd, swe.VENUS, swe.FLG_SIDEREAL)
        mer_res, _ = swe.calc_ut(udaya_jd, swe.MERCURY, swe.FLG_SIDEREAL)
        moon_lon = float(moon_res[0]) % 360.0
        sun_lon = float(sun_res[0]) % 360.0
        jup_lon = float(jup_res[0]) % 360.0
        ven_lon = float(ven_res[0]) % 360.0

        def _ang_dist(a: float, b: float) -> float:
            return abs(((a - b) + 180.0) % 360.0 - 180.0)

        guru_asta_today = _ang_dist(jup_lon, sun_lon) < 11.0
        shukra_asta_today = _ang_dist(ven_lon, sun_lon) < 9.0
        budha_asta_today = _ang_dist(float(mer_res[0]) % 360.0, sun_lon) < rules.MERCURY_COMBUST_DEG
        is_panchak_today = in_panchak(moon_lon)

        tithi_info = calculate_tithi(sun_lon, moon_lon, lang)
        yoga_info = calculate_yoga(sun_lon, moon_lon, lang)
        karana_info = calculate_karana(sun_lon, moon_lon, lang)

        span = 360.0 / 27.0
        nak_idx = int(moon_lon / span) % 27
        nak_master = NAKSHATRAS_MASTER[nak_idx]
        nak_name = nak_master.get(f"name_{lang}", nak_master["name_en"])
        nak_name_en = nak_master["name_en"]
        is_gandamoola_today = nak_idx in (0, 8, 9, 17, 18, 26)

        day = PanchangDay(udaya_jd, next_rise_ut_jd or udaya_jd + 1.0, jd_day_start)
        bhadra_spans = day.bhadra()
        limb_timeline = day.limbs(lang)
        amrit_spans = day.amrit_kaal()
        amrit_hours = [
            tuple(swe.revjul(jd + tz_offset / 24.0)[3] for jd in span_jd) for span_jd in amrit_spans
        ]
        amrit_wins = [MuhuratTimingWindow(
            id="amrit_kaal" if n == 0 else f"amrit_kaal_{n + 1}",
            name={"en": "Amrit Kaal", "bn": "অমৃত কাল", "hi": "अमृत काल"},
            start_time=_fmt_time(am_s_h),
            end_time=_fmt_time(am_e_h),
            formatted=f"{_fmt_time(am_s_h)} – {_fmt_time(am_e_h)}",
            quality="super_auspicious",
            is_active=_is_active_window(am_s_h, am_e_h, current_user_hour_dec),
            description={
                "en": f"Classical Amrit Kaal nectar window for {nak_master['name_en']} Nakshatra (supreme for initiating auspicious rites).",
                "bn": f"{nak_master['name_bn']} নক্ষত্রের শাস্ত্রীয় অমৃত কাল — সর্ববিধ শুভ কার্যের পরম প্রশস্ত ক্ষণ।",
                "hi": f"{nak_master['name_hi']} नक्षत्र का शास्त्रीय अमृत काल — शुभ कार्यों हेतु अत्यंत फलदायी।",
            },
            **rules.window_works("amrit_kaal", lang),
        ) for n, (am_s_h, am_e_h) in enumerate(amrit_hours)]
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)

    tithi_idx = int(tithi_info.get("index", 1))
    tithi_within = ((tithi_idx - 1) % 15) + 1
    # Bhadra often starts hours after sunrise; it rules the day's ceremonies when it touches daylight
    sunset_jd = jd_day_start + (sunset_h if sunset_h > sunrise_h else sunset_h + 24.0) / 24.0
    bhadra_day = [b for b in bhadra_spans if b[0] < sunset_jd]
    is_bhadra_today = bool(bhadra_day)
    bhadra_kaal = ", ".join(
        " – ".join(_fmt_time(swe.revjul(jd + tz_offset / 24.0)[3]) for jd in b) for b in bhadra_day
    )

    # Milestone Muhurats Compatibility Evaluation using Vara, Tithi, Nakshatra, Bhadra, Panchak, Gandamoola & Combustion
    milestones: list[MuhuratMilestoneItem] = []
    weekday_name_en = weekday_meta["en"]
    weekday_local_name = weekday_meta.get(lang, weekday_name_en)

    def hours_of(jd: float) -> float:
        return (jd - jd_day_start) * 24.0

    # The day's slots the canon praises, less everything the day itself forbids
    day_choghadiyas = [
        (key, sunrise_h + n * day_part, sunrise_h + (n + 1) * day_part)
        for n, key in enumerate(DAY_CHOGHADIYA_ORDER[weekday_idx])
    ]
    noon = [("abhijit", abhijit_start, abhijit_end)] if weekday_idx != 2 else []
    kaal_spans = [
        (rahu_start, rahu_end),
        (yama_start, yama_end),
        *((a, b) for _, a, b in durmuhurta_windows(weekday_idx, sunrise_h, sunset_h, next_sunrise_h)),
    ]
    bhadra_hours = [(hours_of(a), hours_of(b)) for a, b in bhadra_spans]
    star_hours = [(row["index"] - 1, row["start_min"] / 60.0, row["end_min"] / 60.0) for row in limb_timeline["nakshatra"]]

    def best_times(ceremony: str) -> list[MuhuratBestTime]:
        slots = [c for c in day_choghadiyas if c[0] in rules.BEST_CHOGHADIYAS[ceremony]] + noon
        blocked = kaal_spans + (bhadra_hours if ceremony in rules.BHADRA_AVOID else [])
        if ceremony == "vivah":
            slots.append(("godhuli", sunset_h - 0.4, sunset_h + 0.4))
        out: list[MuhuratBestTime] = []
        for key, a, b in rules.good_spans(slots, blocked):
            name = _WINDOW_NAMES.get(key) or {k: CHOGHADIYA_META[key][k].split(" (")[0] for k in ("en", "bn", "hi")}
            star = next((n for n, s0, s1 in star_hours if s0 <= (a + b) / 2 < s1), nak_idx)
            star_fits = rules.nakshatra_fits(ceremony, star)
            last = out[-1] if out else None
            if last and round(a * 60) < last.end_min:  # Abhijit lies across two slots
                last.name = f"{last.name} · {name[lang]}"
                last.end_min = max(last.end_min, round(b * 60))
                last.end_time = _fmt_time(last.end_min / 60)
                last.star_fits = last.star_fits and star_fits
                continue
            out.append(MuhuratBestTime(
                id=key,
                name=name[lang],
                start_min=round(a * 60),
                end_min=round(b * 60),
                start_time=_fmt_time(a),
                end_time=_fmt_time(b),
                star_fits=star_fits,
            ))
        return out

    star_lord = str(nak_master["lord"])
    for m in MILESTONES_CANON:
        m_id = str(m["id"])
        season = ceremony_block(m_id, sun_lon, moon_lon)
        compat, reason = evaluate_milestone_compatibility(
            milestone=m,
            weekday_en=weekday_name_en,
            weekday_local=weekday_local_name,
            tithi_name=tithi_info["name"],
            tithi_within=tithi_within,
            tithi_idx=tithi_idx,
            nak_name=nak_name,
            nak_name_en=nak_name_en,
            is_bhadra=is_bhadra_today,
            is_panchak=is_panchak_today,
            is_gandamoola=is_gandamoola_today,
            guru_asta=guru_asta_today,
            shukra_asta=shukra_asta_today,
            budha_asta=budha_asta_today,
            season=season,
            bhadra_kaal=bhadra_kaal,
            lang=lang,
        )
        note = ""
        if m_id == "griha" and star_lord in rules.FOUNDATION_LORDS:
            note = rules.FOUNDATION_NOTE[lang].format(lord=rules.PLANETS[star_lord][lang])

        milestones.append(
            MuhuratMilestoneItem(
                id=m_id,
                name=m["name"],
                tagline=m["tagline"],
                desc=m["desc"],
                shloka=m["shloka"],
                shloka_meaning=m["shloka_meaning"],
                best_nakshatras=rules.say_nakshatras(m_id, lang),
                best_tithis=rules.say_tithis(m_id, lang),
                best_vara=rules.say_varas(m_id, lang),
                best_choghadiya=localize_choghadiya_list(m["best_choghadiya"], lang),
                caution=rules.CAUTIONS[m_id][lang],
                scripture_ref=rules.SCRIPTURES[m_id][lang],
                today_compatibility=compat,
                today_reason=reason,
                checks=rules.day_checks(
                    m_id,
                    lang,
                    weekday_idx=weekday_idx,
                    nak_idx=nak_idx,
                    nak_name=nak_name,
                    tithi_idx=tithi_idx,
                    tithi_name=tithi_info["name"],
                    bhadra_kaal=bhadra_kaal,
                    is_panchak=is_panchak_today,
                    guru_asta=guru_asta_today,
                    shukra_asta=shukra_asta_today,
                    budha_asta=budha_asta_today,
                    season=season,
                ),
                # A day the ceremony should skip has no good hour in it
                best_times=[] if compat == "Avoid" else best_times(m_id),
                note=note,
            )
        )

    from app.services.astrology.daily_horoscope import DISHA_SHOOLA_DATA

    disha = DISHA_SHOOLA_DATA[weekday_name_en]
    suffix = "" if lang == "en" else f"_{lang}"

    panchang_summary = {
        "tithi": tithi_info["name"],
        "nakshatra": nak_name,
        "yoga": yoga_info["name"],
        "karana": karana_info["name"],
        "vara": weekday_meta[lang],
    }

    core_windows = [
        abhijit_win,
        brahma_win,
        *amrit_wins,
        rahu_win,
        yama_win,
        guli_win,
        vijaya_win,
        godhuli_win,
    ]

    return MuhuratResponse(
        date=target_date.isoformat(),
        weekday=weekday_meta,
        sunrise=_fmt_time(sunrise_h),
        sunset=_fmt_time(sunset_h),
        solar_noon=_fmt_time(midday_h),
        next_sunrise=_fmt_time(next_sunrise_h),
        day_duration_hours=round(day_duration, 2),
        night_duration_hours=round(night_duration, 2),
        core_windows=core_windows,
        abhijit=abhijit_win,
        brahma_muhurat=brahma_win,
        rahu_kaal=rahu_win,
        yamaganda=yama_win,
        gulika_kaal=guli_win,
        durmuhurat=dur_muhurats,
        amrit_kaal=amrit_wins[0] if amrit_wins else None,
        vijaya_muhurat=vijaya_win,
        godhuli_muhurat=godhuli_win,
        choghadiyas=choghadiyas,
        horas=horas,
        milestone_muhurats=milestones,
        panchang_summary=panchang_summary,
        disha_shoola={"id": disha["dir"].lower(), "name": disha[f"dir{suffix}"], "remedy": disha[f"remedy{suffix}"]},
        limb_timeline=limb_timeline,
        engine="NASA JPL DE440",
        calculated_at=datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC"),
    )
