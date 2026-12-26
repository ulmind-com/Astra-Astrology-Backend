"""What each ceremony asks of a day, as data the engine can check and every language can read.

The canon in ``muhurat_engine`` keeps these lists as English prose. Here the same lists are numbers,
so a day is judged by all of them, and the words are written out in the reader's language.
"""

from __future__ import annotations

from typing import Any, Literal

from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER

Lang = Literal["en", "bn", "hi"]
Tri = dict[str, str]


def tri(en: str, bn: str, hi: str) -> Tri:
    return {"en": en, "bn": bn, "hi": hi}


_NAK_INDEX = {str(n["name_en"]): i for i, n in enumerate(NAKSHATRAS_MASTER)}


def _stars(names: str) -> frozenset[int]:
    return frozenset(_NAK_INDEX[n.strip()] for n in names.split(","))


BEST_NAKSHATRAS: dict[str, frozenset[int]] = {
    "vivah": _stars("Rohini, Mrigashira, Magha, Uttara Phalguni, Hasta, Swati, Anuradha, Mula, Uttara Ashadha, Uttara Bhadrapada, Revati"),
    "griha": _stars("Rohini, Mrigashira, Pushya, Uttara Phalguni, Hasta, Chitra, Anuradha, Uttara Ashadha, Uttara Bhadrapada, Revati"),
    "vehicle": _stars("Ashwini, Rohini, Punarvasu, Pushya, Hasta, Swati, Shravana, Dhanishta, Shatabhisha"),
    "business": _stars("Ashwini, Rohini, Pushya, Uttara Phalguni, Hasta, Chitra, Anuradha, Revati"),
    "gold": _stars("Pushya, Rohini, Hasta, Swati, Anuradha, Shravana, Shatabhisha"),
    "education": _stars("Ashwini, Rohini, Mrigashira, Punarvasu, Pushya, Hasta, Chitra, Swati, Anuradha, Shravana, Dhanishta, Shatabhisha, Revati"),
    "yatra": _stars("Ashwini, Mrigashira, Punarvasu, Pushya, Hasta, Anuradha, Shravana, Dhanishta, Revati"),
    "namakaran": _stars("Rohini, Uttara Phalguni, Uttara Ashadha, Uttara Bhadrapada, Hasta, Chitra, Anuradha, Revati"),
    "mundan": _stars("Ashwini, Mrigashira, Punarvasu, Pushya, Hasta, Chitra, Swati, Jyeshtha, Shravana, Dhanishta, Shatabhisha, Revati"),
}

# (tithis counted 1-15, whether only the bright fortnight counts)
BEST_TITHIS: dict[str, tuple[tuple[int, ...], bool]] = {
    "vivah": ((2, 3, 5, 7, 10, 11, 13), True),
    "griha": ((2, 3, 5, 7, 10, 11, 13), True),
    "vehicle": ((1, 3, 5, 6, 10, 11, 15), False),
    "business": ((1, 2, 3, 5, 7, 10, 11, 13), True),
    "gold": ((2, 3, 5, 7, 10, 11, 13, 15), False),
    "education": ((2, 3, 5, 10, 11, 13), True),
    "yatra": ((2, 3, 5, 7, 10, 13), True),
    "namakaran": ((2, 3, 5, 7, 10, 13), True),
    "mundan": ((2, 3, 5, 7, 10, 11, 13), False),
}

# Monday is 0
BEST_VARAS: dict[str, tuple[int, ...]] = {
    "vivah": (0, 2, 3, 4),
    "griha": (0, 2, 3, 4),
    "vehicle": (2, 3, 4, 6),
    "business": (2, 3, 4),
    "gold": (3, 4, 6),
    "education": (2, 3, 6),
    "yatra": (2, 3, 4),
    "namakaran": (0, 2, 3, 4),
    "mundan": (0, 2, 3, 4),
}
CAUTION_VARAS: dict[str, tuple[int, ...]] = {"griha": (1, 6), "vehicle": (1, 5)}

# Which slots the canon names for each ceremony
BEST_CHOGHADIYAS: dict[str, tuple[str, ...]] = {
    "vivah": ("amrit", "shubh", "labh"),
    "griha": ("amrit", "shubh", "labh"),
    "vehicle": ("amrit", "shubh", "char"),
    "business": ("labh", "amrit", "shubh"),
    "gold": ("amrit", "shubh", "labh"),
    "education": ("labh", "amrit", "shubh"),
    "yatra": ("char", "labh", "amrit"),
    "namakaran": ("amrit", "shubh"),
    "mundan": ("amrit", "shubh", "labh"),
}

# Each of these is named in the caution of the ceremonies listed.
AMAVASYA_AVOID = frozenset({"vivah", "griha", "business", "education", "namakaran", "mundan"})
BHADRA_AVOID = frozenset({"vivah", "griha", "business", "gold", "namakaran", "mundan"})
RIKTA_CARE = frozenset({"vivah", "griha", "business", "namakaran", "mundan"})
ASTA_AVOID = frozenset({"vivah", "griha", "namakaran", "mundan"})  # Jupiter or Venus
GURU_ASTA_CARE = frozenset({"education"})
BUDHA_ASTA_CARE = frozenset({"business", "education"})
PANCHAK_AVOID = frozenset({"griha", "yatra"})
GANDAMOOLA_CARE = frozenset({"vivah", "griha", "namakaran", "mundan"})
MERCURY_COMBUST_DEG = 14.0

_TITHI_NAMES: dict[int, Tri] = {
    1: tri("Pratipada", "প্রতিপদ", "प्रतिपदा"),
    2: tri("Dvitiya", "দ্বিতীয়া", "द्वितीया"),
    3: tri("Tritiya", "তৃতীয়া", "तृतीया"),
    5: tri("Panchami", "পঞ্চমী", "पंचमी"),
    6: tri("Shashthi", "ষষ্ঠী", "षष्ठी"),
    7: tri("Saptami", "সপ্তমী", "सप्तमी"),
    10: tri("Dashami", "দশমী", "दशमी"),
    11: tri("Ekadashi", "একাদশী", "एकादशी"),
    13: tri("Trayodashi", "ত্রয়োদশী", "त्रयोदशी"),
    15: tri("Purnima", "পূর্ণিমা", "पूर्णिमा"),
}
_BRIGHT = tri("Bright fortnight", "শুক্লপক্ষ", "शुक्ल पक्ष")
VARA_NAMES: tuple[Tri, ...] = (
    tri("Monday", "সোমবার", "सोमवार"),
    tri("Tuesday", "মঙ্গলবার", "मंगलवार"),
    tri("Wednesday", "বুধবার", "बुधवार"),
    tri("Thursday", "বৃহস্পতিবার", "गुरुवार"),
    tri("Friday", "শুক্রবার", "शुक्रवार"),
    tri("Saturday", "শনিবার", "शनिवार"),
    tri("Sunday", "রবিবার", "रविवार"),
)

CAUTIONS: dict[str, Tri] = {
    "vivah": tri(
        "Strictly avoid combustion of Jupiter or Venus, Bhadra, Chaturmas and solar or lunar eclipses.",
        "বৃহস্পতি বা শুক্র অস্ত থাকলে, ভদ্রায়, চাতুর্মাস্যে এবং সূর্য বা চন্দ্রগ্রহণে বিবাহ একেবারে নয়।",
        "गुरु या शुक्र अस्त हों, भद्रा, चातुर्मास तथा सूर्य या चंद्र ग्रहण में विवाह बिल्कुल न करें।",
    ),
    "griha": tri(
        "Avoid Tuesday, Sunday, Amavasya, the Rikta tithis (4th, 9th, 14th), and the late months of a pregnancy in the family.",
        "মঙ্গলবার, রবিবার, অমাবস্যা, রিক্তা তিথি (চতুর্থী, নবমী, চতুর্দশী) এবং পরিবারে গর্ভাবস্থার শেষ মাসগুলি এড়িয়ে চলুন।",
        "मंगलवार, रविवार, अमावस्या, रिक्ता तिथि (चतुर्थी, नवमी, चतुर्दशी) और परिवार में गर्भावस्था के अंतिम महीनों से बचें।",
    ),
    "vehicle": tri(
        "Do not take delivery during Rahu Kaal or Yamaganda, nor on a Saturday or Tuesday for a private car.",
        "রাহুকাল বা যমঘণ্টে গাড়ি নেবেন না। নিজের গাড়ির জন্য শনিবার ও মঙ্গলবারও এড়িয়ে চলুন।",
        "राहुकाल या यमगण्ड में वाहन न लें। निजी गाड़ी के लिए शनिवार और मंगलवार से भी बचें।",
    ),
    "business": tri(
        "Do not begin on a Rikta tithi (4th, 9th, 14th) or while Mercury is combust.",
        "রিক্তা তিথিতে (চতুর্থী, নবমী, চতুর্দশী) বা বুধ অস্ত থাকলে ব্যবসা শুরু করবেন না।",
        "रिक्ता तिथि (चतुर्थी, नवमी, चतुर्दशी) में या बुध अस्त होने पर व्यापार आरंभ न करें।",
    ),
    "gold": tri(
        "Avoid buying during Bhadra and solar eclipses. Set a consecrated gemstone ring in daylight.",
        "ভদ্রা ও সূর্যগ্রহণে কেনাকাটা এড়িয়ে চলুন। শোধন করা রত্নের আংটি দিনের আলোয় ধারণ করুন।",
        "भद्रा और सूर्य ग्रहण में खरीद से बचें। अभिमंत्रित रत्न की अंगूठी दिन के उजाले में धारण करें।",
    ),
    "education": tri(
        "Avoid Amavasya, Ashtami, and days when Jupiter or Mercury is combust.",
        "অমাবস্যা, অষ্টমী এবং বৃহস্পতি বা বুধ অস্ত থাকার দিন এড়িয়ে চলুন।",
        "अमावस्या, अष्टमी और गुरु या बुध के अस्त होने के दिन से बचें।",
    ),
    "yatra": tri(
        "Do not set out towards the day's Disha Shool without its remedy, nor during Rahu Kaal.",
        "প্রতিকার ছাড়া দিনের দিকশূলের দিকে রওনা হবেন না, রাহুকালেও নয়।",
        "उपाय किए बिना दिन के दिशाशूल की ओर न निकलें, राहुकाल में भी नहीं।",
    ),
    "namakaran": tri(
        "Avoid Amavasya, the Rikta tithis (4th, 9th, 14th), and the child's own birth star when another good day is open.",
        "অমাবস্যা, রিক্তা তিথি (চতুর্থী, নবমী, চতুর্দশী) এবং অন্য শুভ দিন থাকলে শিশুর জন্মনক্ষত্র এড়িয়ে চলুন।",
        "अमावस्या, रिक्ता तिथि (चतुर्थी, नवमी, चतुर्दशी) और दूसरा शुभ दिन मिले तो शिशु के जन्म नक्षत्र से बचें।",
    ),
    "mundan": tri(
        "Avoid Amavasya, the Rikta tithis, combustion of Jupiter or Venus, and Chaturmas.",
        "অমাবস্যা, রিক্তা তিথি, বৃহস্পতি বা শুক্রের অস্তকাল এবং চাতুর্মাস্য এড়িয়ে চলুন।",
        "अमावस्या, रिक्ता तिथि, गुरु या शुक्र के अस्त काल और चातुर्मास से बचें।",
    ),
}

SCRIPTURES: dict[str, Tri] = {
    "vivah": tri("Muhurta Chintamani · Vivaha Prakarana", "মুহূর্ত চিন্তামণি · বিবাহ প্রকরণ", "मुहूर्त चिंतामणि · विवाह प्रकरण"),
    "griha": tri("Brihat Samhita · Vastu Vidya", "বৃহৎ সংহিতা · বাস্তুবিদ্যা", "बृहत् संहिता · वास्तु विद्या"),
    "vehicle": tri("Muhurta Ganapati · Vahana Prakarana", "মুহূর্ত গণপতি · বাহন প্রকরণ", "मुहूर्त गणपति · वाहन प्रकरण"),
    "business": tri("Muhurta Chintamani · Vyapara Prakarana", "মুহূর্ত চিন্তামণি · ব্যাপার প্রকরণ", "मुहूर्त चिंतामणि · व्यापार प्रकरण"),
    "gold": tri("Skanda Purana · Suvarna Mahatmya", "স্কন্দ পুরাণ · সুবর্ণ মাহাত্ম্য", "स्कंद पुराण · सुवर्ण माहात्म्य"),
    "education": tri("Brihat Jyotisha · Vidya Prakarana", "বৃহৎ জ্যোতিষ · বিদ্যা প্রকরণ", "बृहत् ज्योतिष · विद्या प्रकरण"),
    "yatra": tri("Brihat Samhita · Yatra Adhyaya", "বৃহৎ সংহিতা · যাত্রা অধ্যায়", "बृहत् संहिता · यात्रा अध्याय"),
    "namakaran": tri("Paraskara Grihya Sutra · Namakarana", "পারস্কর গৃহ্যসূত্র · নামকরণ", "पारस्कर गृह्यसूत्र · नामकरण"),
    "mundan": tri("Ashvalayana Grihya Sutra · Chudakarana", "আশ্বলায়ন গৃহ্যসূত্র · চূড়াকরণ", "आश्वलायन गृह्यसूत्र · चूड़ाकरण"),
}

# From the client's Siddh Jyotish sutra 517: no building work begins under a star of these three.
FOUNDATION_LORDS = frozenset({"Mars", "Rahu", "Ketu"})
FOUNDATION_NOTE = tri(
    "Today's star belongs to {lord}. Entering a home is a separate matter, but do not begin construction or a foundation puja under it.",
    "আজকের নক্ষত্রের অধিপতি {lord}। গৃহপ্রবেশ আলাদা বিষয়, তবে এই নক্ষত্রে বাড়ি তৈরি বা ভিত পূজা শুরু করবেন না।",
    "आज के नक्षत्र के स्वामी {lord} हैं। गृह प्रवेश अलग बात है, पर इस नक्षत्र में निर्माण या नींव पूजन आरंभ न करें।",
)

PLANETS: dict[str, Tri] = {
    "Sun": tri("Sun", "সূর্য", "सूर्य"),
    "Moon": tri("Moon", "চন্দ্র", "चंद्र"),
    "Mars": tri("Mars", "মঙ্গল", "मंगल"),
    "Mercury": tri("Mercury", "বুধ", "बुध"),
    "Jupiter": tri("Jupiter", "বৃহস্পতি", "गुरु"),
    "Venus": tri("Venus", "শুক্র", "शुक्र"),
    "Saturn": tri("Saturn", "শনি", "शनि"),
    "Rahu": tri("Rahu", "রাহু", "राहु"),
    "Ketu": tri("Ketu", "কেতু", "केतु"),
}

HORA_NATURES: dict[str, Tri] = {
    "Sun": tri("Good for authority, government and leadership", "কর্তৃত্ব, সরকারি কাজ ও নেতৃত্বের জন্য শুভ", "अधिकार, सरकारी कार्य व नेतृत्व के लिए शुभ"),
    "Moon": tri("Good for home, travel and the mind", "গৃহ, ভ্রমণ ও মনের কাজে শুভ", "घर, यात्रा और मन के कार्यों के लिए शुभ"),
    "Mars": tri("Good for courage, sport and surgery; poor for peace", "সাহস, খেলা ও অস্ত্রোপচারে শুভ, শান্তির কাজে নয়", "साहस, खेल व शल्य कार्य में शुभ, शांति के कार्य में नहीं"),
    "Mercury": tri("Very good for trade, writing and study", "ব্যবসা, লেখা ও পড়াশোনায় খুব শুভ", "व्यापार, लेखन व अध्ययन के लिए बहुत शुभ"),
    "Jupiter": tri("The best for wisdom, wealth and worship", "জ্ঞান, ধন ও পূজার জন্য সর্বোত্তম", "ज्ञान, धन व पूजा के लिए सर्वोत्तम"),
    "Venus": tri("Very good for love, art and jewellery", "প্রেম, শিল্প ও অলংকারে খুব শুভ", "प्रेम, कला व आभूषण के लिए बहुत शुभ"),
    "Saturn": tri("Slow and heavy: for iron, oil and meditation", "ধীর ও ভারী: লোহা, তেল ও ধ্যানের জন্য", "धीमा व भारी: लोहा, तेल व साधना के लिए"),
}

# (good for, not for) in each window of the day
WINDOW_WORKS: dict[str, tuple[list[Tri], list[Tri]]] = {
    "abhijit": (
        [tri("Starting a business", "ব্যবসা শুরু", "व्यापार आरंभ"), tri("Signing contracts", "চুক্তি স্বাক্ষর", "अनुबंध पर हस्ताक्षर"), tri("Interviews", "সাক্ষাৎকার", "साक्षात्कार"), tri("Important purchases", "দরকারি কেনাকাটা", "महत्वपूर्ण खरीद")],
        [],
    ),
    "brahma": (
        [tri("Meditation", "ধ্যান", "ध्यान"), tri("Japa", "জপ", "जप"), tri("Pranayama", "প্রাণায়াম", "प्राणायाम"), tri("Deep study", "গভীর পড়াশোনা", "गहन अध्ययन")],
        [tri("Sleeping", "ঘুম", "सोना"), tri("Heavy meals", "ভারী খাবার", "भारी भोजन")],
    ),
    "amrit_kaal": (
        [tri("Beginning ceremonies", "অনুষ্ঠান শুরু", "अनुष्ठान आरंभ"), tri("Long-term agreements", "দীর্ঘমেয়াদি চুক্তি", "दीर्घकालिक अनुबंध"), tri("Important travel", "জরুরি যাত্রা", "महत्वपूर्ण यात्रा")],
        [],
    ),
    "rahu_kaal": (
        [tri("Routine chores", "রোজকার কাজ", "नियमित काम"), tri("Rahu mantra japa", "রাহু মন্ত্র জপ", "राहु मंत्र जप"), tri("Charity", "দান", "दान")],
        [tri("New ventures", "নতুন কাজ শুরু", "नया कार्य आरंभ"), tri("Signing agreements", "চুক্তি স্বাক্ষর", "अनुबंध पर हस्ताक्षर"), tri("Buying a vehicle or gold", "গাড়ি বা সোনা কেনা", "वाहन या सोना खरीदना")],
    ),
    "yamaganda": (
        [tri("Contemplation", "আত্মচিন্তন", "आत्मचिंतन"), tri("Prayers for ancestors", "পিতৃপুরুষের প্রার্থনা", "पितरों की प्रार्थना")],
        [tri("Setting out on a journey", "যাত্রা শুরু", "यात्रा आरंभ"), tri("Planned surgery", "আগে থেকে ঠিক করা অস্ত্রোপচার", "पूर्व नियोजित शल्य क्रिया"), tri("New business", "নতুন ব্যবসা", "नया व्यापार")],
    ),
    "gulika": (
        [tri("Buying land or property", "জমি বা সম্পত্তি কেনা", "भूमि या संपत्ति खरीद"), tri("Long-term savings", "দীর্ঘমেয়াদি সঞ্চয়", "दीर्घकालिक बचत")],
        [tri("Taking loans", "ঋণ নেওয়া", "ऋण लेना"), tri("Leaving hospital", "হাসপাতাল থেকে ছুটি নেওয়া", "अस्पताल से छुट्टी लेना")],
    ),
    "vijaya": (
        [tri("Legal meetings", "আইনি বৈঠক", "कानूनी बैठक"), tri("Competitions", "প্রতিযোগিতা", "प्रतियोगिता"), tri("Filing applications", "আবেদন জমা", "आवेदन जमा करना")],
        [],
    ),
    "godhuli": (
        [tri("Evening prayers", "সন্ধ্যা আরতি", "संध्या आरती"), tri("Lighting lamps", "প্রদীপ জ্বালানো", "दीप प्रज्वलन"), tri("Marriage rites", "বিবাহের আচার", "विवाह संस्कार")],
        [tri("Setting out on a journey", "যাত্রা শুরু", "यात्रा आरंभ"), tri("Cutting hair or nails", "চুল বা নখ কাটা", "बाल या नाखून काटना")],
    ),
    "durmuhurat": ([], [tri("Any auspicious beginning", "যে কোনো শুভ কাজের শুরু", "कोई भी शुभ आरंभ")]),
}


def window_works(window_id: str, lang: Lang) -> dict[str, list[str]]:
    good, bad = WINDOW_WORKS[window_id]
    return {
        "activities_recommended": [w[lang] for w in good],
        "activities_prohibited": [w[lang] for w in bad],
    }


def say_nakshatras(ceremony: str, lang: Lang) -> str:
    return ", ".join(str(NAKSHATRAS_MASTER[i][f"name_{lang}"]) for i in sorted(BEST_NAKSHATRAS[ceremony]))


def say_tithis(ceremony: str, lang: Lang) -> str:
    numbers, bright = BEST_TITHIS[ceremony]
    names = ", ".join(_TITHI_NAMES[n][lang] for n in numbers)
    return f"{_BRIGHT[lang]}: {names}" if bright else names


def say_varas(ceremony: str, lang: Lang) -> str:
    return ", ".join(VARA_NAMES[i][lang] for i in BEST_VARAS[ceremony])


def tithi_fits(ceremony: str, tithi_idx: int) -> bool:
    """``tithi_idx`` runs 1-30 from the first of the bright fortnight."""
    numbers, bright = BEST_TITHIS[ceremony]
    if tithi_idx == 30 or (bright and tithi_idx > 15):
        return False
    return (tithi_idx - 1) % 15 + 1 in numbers


def nakshatra_fits(ceremony: str, nak_idx: int) -> bool:
    return nak_idx in BEST_NAKSHATRAS[ceremony]


def nakshatra_index(name_en: str) -> int:
    return _NAK_INDEX.get(name_en, -1)


CheckState = Literal["good", "plain", "bad"]


def day_checks(
    ceremony: str,
    lang: Lang,
    *,
    weekday_idx: int,
    nak_idx: int,
    nak_name: str,
    tithi_idx: int,
    tithi_name: str,
    bhadra_kaal: str,
    is_panchak: bool,
    guru_asta: bool,
    shukra_asta: bool,
    budha_asta: bool,
    season: str,
) -> list[dict[str, Any]]:
    """Everything the ceremony looks at in this day, good and bad, so the verdict can be seen."""
    within = (tithi_idx - 1) % 15 + 1
    amavasya = tithi_idx == 30

    def row(key: str, label: Tri, value: str, state: CheckState) -> dict[str, Any]:
        return {"id": key, "label": label[lang], "value": value, "state": state}

    vara_state: CheckState = (
        "good" if weekday_idx in BEST_VARAS[ceremony]
        else "bad" if weekday_idx in CAUTION_VARAS.get(ceremony, ())
        else "plain"
    )
    tithi_bad = (
        (amavasya and ceremony in AMAVASYA_AVOID)
        or (within in (4, 9, 14) and ceremony in RIKTA_CARE)
        or (within == 8 and ceremony == "education")
    )
    rows = [
        row("nakshatra", tri("Nakshatra", "নক্ষত্র", "नक्षत्र"), nak_name, "good" if nakshatra_fits(ceremony, nak_idx) else "plain"),
        row("tithi", tri("Tithi", "তিথি", "तिथि"), tithi_name, "bad" if tithi_bad else "good" if tithi_fits(ceremony, tithi_idx) else "plain"),
        row("vara", tri("Weekday", "বার", "वार"), VARA_NAMES[weekday_idx][lang], vara_state),
    ]
    running = tri("Running", "চলছে", "चल रहा है")[lang]
    clear = tri("Clear", "নেই", "नहीं है")[lang]
    if ceremony in ("vivah", "griha", "mundan"):
        label = tri("Kharmas", "খরমাস", "खरमास")
        rows.append(row("kharmas", label, running if season == "kharmas" else clear, "bad" if season == "kharmas" else "good"))
    if ceremony in ("vivah", "mundan"):
        label = tri("Chaturmas", "চাতুর্মাস্য", "चातुर्मास")
        rows.append(row("chaturmas", label, running if season == "chaturmas" else clear, "bad" if season == "chaturmas" else "good"))
    if ceremony in ASTA_AVOID or ceremony in GURU_ASTA_CARE | BUDHA_ASTA_CARE:
        watched = (
            [("Jupiter", guru_asta), ("Venus", shukra_asta)] if ceremony in ASTA_AVOID
            else [("Jupiter", guru_asta), ("Mercury", budha_asta)] if ceremony in GURU_ASTA_CARE
            else [("Mercury", budha_asta)]
        )
        set_ = [PLANETS[p][lang] for p, off in watched if off]
        value = ", ".join(set_) or clear
        rows.append(row("asta", tri("Combust planet", "অস্ত গ্রহ", "अस्त ग्रह"), value, "bad" if set_ else "good"))
    if ceremony in BHADRA_AVOID:
        rows.append(row("bhadra", tri("Bhadra", "ভদ্রা", "भद्रा"), bhadra_kaal or clear, "bad" if bhadra_kaal else "good"))
    if ceremony in PANCHAK_AVOID:
        rows.append(row("panchak", tri("Panchak", "পঞ্চক", "पंचक"), running if is_panchak else clear, "bad" if is_panchak else "good"))
    if ceremony in GANDAMOOLA_CARE and nak_idx in (0, 8, 9, 17, 18, 26):
        rows.append(row("gandamoola", tri("Gandamoola star", "গণ্ডমূল নক্ষত্র", "गंडमूल नक्षत्र"), nak_name, "bad"))
    return rows


def good_spans(
    slots: list[tuple[str, float, float]],
    blocked: list[tuple[float, float]],
    *,
    shortest_h: float = 0.25,
) -> list[tuple[str, float, float]]:
    """The slots with every blocked stretch cut out; crumbs under a quarter hour are dropped."""
    out: list[tuple[str, float, float]] = []
    for name, start, end in slots:
        pieces = [(start, end)]
        for a, b in blocked:
            pieces = [
                piece
                for s, e in pieces
                for piece in ((s, min(e, a)), (max(s, b), e))
                if piece[1] > piece[0]
            ]
        out += [(name, s, e) for s, e in pieces if e - s >= shortest_h]
    return sorted(out, key=lambda p: p[1])
