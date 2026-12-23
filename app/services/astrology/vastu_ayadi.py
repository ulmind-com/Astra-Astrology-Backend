"""Ayadi Shadvarga / Nava Varga for a plot or plinth, from the client's book.

Source: *Essentials of Vastu* (Resource Documents, vastu-606123a3cc7abcd8),
pages 11-13 and 31-34.

* Kshetraphala (K.P.) is length x breadth. The book's worked example uses yards
  (11 x 13 yards = 143), so dimensions are converted to yards first.
* The nine vargas use the Vishwakarma Prakashika multipliers the book spells
  out in words (nava = 9, naga = 8, adri = 7, anga = 6, gaja = 8, surya = 12,
  vahni = 3, asta = 8, bha = 27, tithi = 30, sagara = 4, kha-bhanam = 120):

  ========  =================  ===============================
  Varga     Formula            Good remainders (book)
  ========  =================  ===============================
  Aaya      K.P. x 9 mod 8     1, 3, 5, 7 (odd); 0 counts as 8
  Vara      K.P. x 9 mod 7     all but Sunday and Tuesday
  Amsa      K.P. x 6 mod 9     2, 3, 7, 8, 9; evil 1, 4, 5, 6
  Dhana     K.P. x 8 mod 12    Dhana must exceed Rina
  Rina      K.P. x 3 mod 8
  Nakshatra K.P. x 8 mod 27    Ardra, Punarvasu, Pushya, Ashlesha, Magha,
                               Purva Phalguni, Shatabhisha, Purva and
                               Uttara Bhadrapada; else Tara from the owner's
  Tithi     K.P. x 8 mod 30    Amavasya, Shukla Pratipada evil; Rikta poor
  Yoga      K.P. x 4 mod 27    Vyatipata and Vaidhriti evil
  Ayu       K.P. x 8 mod 120   60 years or more is auspicious
  Dikpati   K.P. x 9 mod 8     (Kalamruta) Indra, Varuna, Kubera, Siva good
  ========  =================  ===============================

The book's example (K.P. 143, Magha house asterism, Gaja aaya) gives Gaja,
Magha, Amsa 3 (wealth) and Rina above Dhana: "4 out of 6 vargas are good".
"""

from __future__ import annotations

import math
from typing import Any

from app.schemas.vastu import AyadiCalculationResponse, AyadiDimensionOption, AyadiVargaCheck

Lang = str
T3 = tuple[str, str, str]  # (en, bn, hi)
_IDX = {"en": 0, "bn": 1, "hi": 2}

FEET_PER_UNIT = {"feet": 1.0, "meter": 3.28084, "hasta": 1.5, "yard": 3.0}


def _p(t: T3, lang: Lang) -> str:
    return t[_IDX.get(lang, 1)]


_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _n(x: float, lang: Lang) -> str:
    """A number written with Bengali digits in Bengali text."""
    txt = f"{x:g}"
    return txt.translate(_BN_DIGITS) if lang == "bn" else txt


def norm_lang(language: str | None) -> Lang:
    lang = (language or "bn").lower().strip()
    return lang if lang in _IDX else "bn"


# --------------------------------------------------------------------------- tables

AAYA: dict[int, dict[str, Any]] = {
    1: {
        "name": "Dhwaja",
        "good": True,
        "label": ("Dhwaja Aaya (1)", "ধ্বজ আয় (১)", "ध्वज आय (1)"),
        "meaning": (
            "Dhwaja aaya is good. The book links it to Brahmins (teaching, knowledge work) with a West entrance.",
            "ধ্বজ আয় শুভ। বই অনুযায়ী এটি ব্রাহ্মণ বর্ণের (শিক্ষা ও জ্ঞানচর্চা) জন্য পশ্চিমমুখী প্রবেশদ্বারে শুভ।",
            "ध्वज आय शुभ है। पुस्तक के अनुसार यह ब्राह्मण वर्ण (शिक्षा व ज्ञान कार्य) के लिए पश्चिममुखी प्रवेश द्वार के साथ शुभ है।",
        ),
        "entrance": ("West", "পশ্চিম", "पश्चिम"),
    },
    2: {
        "name": "Dhuma",
        "good": False,
        "label": ("Dhuma Aaya (2)", "ধূম্র আয় (২)", "धूम्र आय (2)"),
        "meaning": (
            "Dhuma aaya is an even-numbered aaya, which the book calls evil.",
            "ধূম্র আয় জোড় সংখ্যার আয়, বই অনুযায়ী অশুভ।",
            "धूम्र आय सम संख्या का आय है, पुस्तक के अनुसार अशुभ।",
        ),
        "entrance": None,
    },
    3: {
        "name": "Simha",
        "good": True,
        "label": ("Simha Aaya (3)", "সিংহ আয় (৩)", "सिंह आय (3)"),
        "meaning": (
            "Simha aaya is good. The book links it to Kshatriyas (administration, protection) with a North entrance, and notes it can bring fewer children.",
            "সিংহ আয় শুভ। বই অনুযায়ী এটি ক্ষত্রিয় বর্ণের (প্রশাসন ও সুরক্ষা) জন্য উত্তরমুখী প্রবেশদ্বারে শুভ; তবে বইয়ে বলা আছে এতে সন্তান কম হতে পারে।",
            "सिंह आय शुभ है। पुस्तक के अनुसार यह क्षत्रिय वर्ण (प्रशासन व सुरक्षा) के लिए उत्तरमुखी प्रवेश द्वार के साथ शुभ है; पुस्तक कहती है इससे संतान कम हो सकती है।",
        ),
        "entrance": ("North", "উত্তর", "उत्तर"),
    },
    4: {
        "name": "Shwana",
        "good": False,
        "label": ("Shwana Aaya (4)", "শ্বান আয় (৪)", "श्वान आय (4)"),
        "meaning": (
            "Shwana aaya is an even-numbered aaya, which the book calls evil.",
            "শ্বান আয় জোড় সংখ্যার আয়, বই অনুযায়ী অশুভ।",
            "श्वान आय सम संख्या का आय है, पुस्तक के अनुसार अशुभ।",
        ),
        "entrance": None,
    },
    5: {
        "name": "Vrishabha",
        "good": True,
        "label": ("Vrishabha Aaya (5)", "বৃষভ আয় (৫)", "वृषभ आय (5)"),
        "meaning": (
            "Vrishabha aaya is good. The book links it to Vaishyas (trade, business) with an East entrance.",
            "বৃষভ আয় শুভ। বই অনুযায়ী এটি বৈশ্য বর্ণের (ব্যবসা-বাণিজ্য) জন্য পূর্বমুখী প্রবেশদ্বারে শুভ।",
            "वृषभ आय शुभ है। पुस्तक के अनुसार यह वैश्य वर्ण (व्यापार) के लिए पूर्वमुखी प्रवेश द्वार के साथ शुभ है।",
        ),
        "entrance": ("East", "পূর্ব", "पूर्व"),
    },
    6: {
        "name": "Khara",
        "good": False,
        "label": ("Khara Aaya (6)", "খর আয় (৬)", "खर आय (6)"),
        "meaning": (
            "Khara aaya is an even-numbered aaya, which the book calls evil.",
            "খর আয় জোড় সংখ্যার আয়, বই অনুযায়ী অশুভ।",
            "खर आय सम संख्या का आय है, पुस्तक के अनुसार अशुभ।",
        ),
        "entrance": None,
    },
    7: {
        "name": "Gaja",
        "good": True,
        "label": ("Gaja Aaya (7)", "গজ আয় (৭)", "गज आय (7)"),
        "meaning": (
            "Gaja aaya is good; the book says Simha, Vrishabha and Gaja aayas are always preferable.",
            "গজ আয় শুভ; বই অনুযায়ী সিংহ, বৃষভ ও গজ আয় সর্বদা গ্রহণযোগ্য।",
            "गज आय शुभ है; पुस्तक के अनुसार सिंह, वृषभ और गज आय सदा श्रेष्ठ हैं।",
        ),
        "entrance": None,
    },
    8: {
        "name": "Kaka",
        "good": False,
        "label": ("Kaka Aaya (8)", "কাক আয় (৮)", "काक आय (8)"),
        "meaning": (
            "Kaka aaya is an even-numbered aaya, which the book calls evil.",
            "কাক আয় জোড় সংখ্যার আয়, বই অনুযায়ী অশুভ।",
            "काक आय सम संख्या का आय है, पुस्तक के अनुसार अशुभ।",
        ),
        "entrance": None,
    },
}

# Yoni carries the aaya's name and its classical direction.
YONI_DIRECTION: dict[int, T3] = {
    1: ("East", "পূর্ব (East)", "पूर्व (East)"),
    2: ("South-East", "দক্ষিণ-পূর্ব (SE)", "दक्षिण-पूर्व (SE)"),
    3: ("South", "দক্ষিণ (South)", "दक्षिण (South)"),
    4: ("South-West", "দক্ষিণ-পশ্চিম (SW)", "दक्षिण-पश्चिम (SW)"),
    5: ("West", "পশ্চিম (West)", "पश्चिम (West)"),
    6: ("North-West", "উত্তর-পশ্চিম (NW)", "उत्तर-पश्चिम (NW)"),
    7: ("North", "উত্তর (North)", "उत्तर (North)"),
    8: ("North-East", "উত্তর-পূর্ব (NE)", "उत्तर-पूर्व (NE)"),
}

# Varna suited to the aaya (book p.30-31).
VARNA_BY_AAYA: dict[int, tuple[str, T3, T3]] = {
    1: (
        "Brahmin",
        ("Brahmin", "ব্রাহ্মণ", "ब्राह्मण"),
        (
            "Dhwaja aaya with a West entrance suits teachers, priests and knowledge work.",
            "পশ্চিমমুখী প্রবেশদ্বারসহ ধ্বজ আয় শিক্ষক, পুরোহিত ও জ্ঞানচর্চার কাজে উপযুক্ত।",
            "पश्चिमी प्रवेश द्वार के साथ ध्वज आय शिक्षक, पुरोहित व ज्ञान कार्य के लिए उपयुक्त है।",
        ),
    ),
    3: (
        "Kshatriya",
        ("Kshatriya", "ক্ষত্রিয়", "क्षत्रिय"),
        (
            "Simha aaya with a North entrance suits administration, defence and leadership.",
            "উত্তরমুখী প্রবেশদ্বারসহ সিংহ আয় প্রশাসন, প্রতিরক্ষা ও নেতৃত্বের কাজে উপযুক্ত।",
            "उत्तरी प्रवेश द्वार के साथ सिंह आय प्रशासन, रक्षा व नेतृत्व के लिए उपयुक्त है।",
        ),
    ),
    5: (
        "Vaishya",
        ("Vaishya", "বৈশ্য", "वैश्य"),
        (
            "Vrishabha aaya with an East entrance suits trade and business.",
            "পূর্বমুখী প্রবেশদ্বারসহ বৃষভ আয় ব্যবসা-বাণিজ্যে উপযুক্ত।",
            "पूर्वी प्रवेश द्वार के साथ वृषभ आय व्यापार के लिए उपयुक्त है।",
        ),
    ),
    7: (
        "All",
        ("All", "সকলের জন্য", "सभी के लिए"),
        (
            "The book calls Gaja aaya always preferable, whatever the profession.",
            "বই অনুযায়ী গজ আয় যেকোনো পেশার জন্যই সর্বদা গ্রহণযোগ্য।",
            "पुस्तक के अनुसार गज आय किसी भी पेशे के लिए सदा श्रेष्ठ है।",
        ),
    ),
}
VARNA_NONE: tuple[str, T3, T3] = (
    "None",
    ("Not recommended", "প্রস্তাবিত নয়", "अनुशंसित नहीं"),
    (
        "An even-numbered aaya is not recommended for any profession; change the measurement.",
        "জোড় সংখ্যার আয় কোনো পেশার জন্যই প্রস্তাবিত নয়; পরিমাপ পরিবর্তন করুন।",
        "सम संख्या का आय किसी भी पेशे के लिए अनुशंसित नहीं है; माप बदलें।",
    ),
)

NAKSHATRA: list[T3] = [
    ("Ashwini", "অশ্বিনী", "अश्विनी"),
    ("Bharani", "ভরণী", "भरणी"),
    ("Krittika", "কৃত্তিকা", "कृत्तिका"),
    ("Rohini", "রোহিণী", "रोहिणी"),
    ("Mrigashira", "মৃগশিরা", "मृगशिरा"),
    ("Ardra", "আর্দ্রা", "आर्द्रा"),
    ("Punarvasu", "পুনর্বসু", "पुनर्वसु"),
    ("Pushya", "পুষ্যা", "पुष्य"),
    ("Ashlesha", "অশ্লেষা", "आश्लेषा"),
    ("Magha", "মঘা", "मघा"),
    ("Purva Phalguni", "পূর্বফল্গুনী", "पूर्वा फाल्गुनी"),
    ("Uttara Phalguni", "উত্তরফল্গুনী", "उत्तरा फाल्गुनी"),
    ("Hasta", "হস্তা", "हस्त"),
    ("Chitra", "চিত্রা", "चित्रा"),
    ("Swati", "স্বাতী", "स्वाति"),
    ("Vishakha", "বিশাখা", "विशाखा"),
    ("Anuradha", "অনুরাধা", "अनुराधा"),
    ("Jyeshtha", "জ্যেষ্ঠা", "ज्येष्ठा"),
    ("Mula", "মূলা", "मूल"),
    ("Purva Ashadha", "পূর্বাষাঢ়া", "पूर्वाषाढ़ा"),
    ("Uttara Ashadha", "উত্তরাষাঢ়া", "उत्तराषाढ़ा"),
    ("Shravana", "শ্রবণা", "श्रवण"),
    ("Dhanishta", "ধনিষ্ঠা", "धनिष्ठा"),
    ("Shatabhisha", "শতভিষা", "शतभिषा"),
    ("Purva Bhadrapada", "পূর্ব ভাদ্রপদ", "पूर्वा भाद्रपद"),
    ("Uttara Bhadrapada", "উত্তর ভাদ্রপদ", "उत्तरा भाद्रपद"),
    ("Revati", "রেবতী", "रेवती"),
]
# 1-based numbers of the nine asterisms the book calls auspicious for a house.
AUSPICIOUS_HOUSE_NAKSHATRAS = {6, 7, 8, 9, 10, 11, 24, 25, 26}

VARA: dict[int, T3] = {
    1: ("Sunday", "রবিবার", "रविवार"),
    2: ("Monday", "সোমবার", "सोमवार"),
    3: ("Tuesday", "মঙ্গলবার", "मंगलवार"),
    4: ("Wednesday", "বুধবার", "बुधवार"),
    5: ("Thursday", "বৃহস্পতিবার", "गुरुवार"),
    6: ("Friday", "শুক্রবার", "शुक्रवार"),
    7: ("Saturday", "শনিবার", "शनिवार"),
}
EVIL_VARA = {1, 3}  # Sunday and Tuesday: fire threat (book)

_TITHI_BASE: list[T3] = [
    ("Pratipada", "প্রতিপদ", "प्रतिपदा"),
    ("Dvitiya", "দ্বিতীয়া", "द्वितीया"),
    ("Tritiya", "তৃতীয়া", "तृतीया"),
    ("Chaturthi", "চতুর্থী", "चतुर्थी"),
    ("Panchami", "পঞ্চমী", "पंचमी"),
    ("Shashthi", "ষষ্ঠী", "षष्ठी"),
    ("Saptami", "সপ্তমী", "सप्तमी"),
    ("Ashtami", "অষ্টমী", "अष्टमी"),
    ("Navami", "নবমী", "नवमी"),
    ("Dashami", "দশমী", "दशमी"),
    ("Ekadashi", "একাদশী", "एकादशी"),
    ("Dvadashi", "দ্বাদশী", "द्वादशी"),
    ("Trayodashi", "ত্রয়োদশী", "त्रयोदशी"),
    ("Chaturdashi", "চতুর্দশী", "चतुर्दशी"),
]
TITHI: list[T3] = (
    [(f"Shukla {e}", f"শুক্ল {b}", f"शुक्ल {h}") for e, b, h in _TITHI_BASE]
    + [("Purnima", "পূর্ণিমা", "पूर्णिमा")]
    + [(f"Krishna {e}", f"কৃষ্ণ {b}", f"कृष्ण {h}") for e, b, h in _TITHI_BASE]
    + [("Amavasya", "অমাবস্যা", "अमावस्या")]
)
RIKTA_TITHIS = {4, 9, 14, 19, 24, 29}

YOGA: list[T3] = [
    ("Vishkambha", "বিষ্কম্ভ", "विष्कंभ"),
    ("Priti", "প্রীতি", "प्रीति"),
    ("Ayushman", "আয়ুষ্মান", "आयुष्मान"),
    ("Saubhagya", "সৌভাগ্য", "सौभाग्य"),
    ("Shobhana", "শোভন", "शोभन"),
    ("Atiganda", "অতিগণ্ড", "अतिगंड"),
    ("Sukarma", "সুকর্মা", "सुकर्मा"),
    ("Dhriti", "ধৃতি", "धृति"),
    ("Shula", "শূল", "शूल"),
    ("Ganda", "গণ্ড", "गंड"),
    ("Vriddhi", "বৃদ্ধি", "वृद्धि"),
    ("Dhruva", "ধ্রুব", "ध्रुव"),
    ("Vyaghata", "ব্যাঘাত", "व्याघात"),
    ("Harshana", "হর্ষণ", "हर्षण"),
    ("Vajra", "বজ্র", "वज्र"),
    ("Siddhi", "সিদ্ধি", "सिद्धि"),
    ("Vyatipata", "ব্যতীপাত", "व्यतीपात"),
    ("Variyan", "বরীয়ান", "वरीयान"),
    ("Parigha", "পরিঘ", "परिघ"),
    ("Shiva", "শিব", "शिव"),
    ("Siddha", "সিদ্ধ", "सिद्ध"),
    ("Sadhya", "সাধ্য", "साध्य"),
    ("Shubha", "শুভ", "शुभ"),
    ("Shukla", "শুক্ল", "शुक्ल"),
    ("Brahma", "ব্রহ্ম", "ब्रह्म"),
    ("Indra", "ইন্দ্র", "इंद्र"),
    ("Vaidhriti", "বৈধৃতি", "वैधृति"),
]
EVIL_YOGAS = {17, 27}  # Vyatipata (fear of death), Vaidhriti (all sorts of losses)

AMSA_MEANING: dict[int, T3] = {
    2: ("prosperity", "সমৃদ্ধি", "समृद्धि"),
    3: ("wealth", "ধনসম্পদ", "धन-संपदा"),
    7: ("progeny", "সন্তানসুখ", "संतान सुख"),
    8: ("cattle wealth", "গবাদি ও স্থাবর সম্পদ", "पशुधन व स्थावर संपदा"),
    9: ("fulfilment of desires", "মনোবাঞ্ছা পূরণ", "मनोकामना पूर्ति"),
}
GOOD_AMSA = set(AMSA_MEANING)

DIKPATI: dict[int, tuple[T3, T3, bool]] = {
    1: (("Indra", "ইন্দ্র", "इंद्र"), ("good for women", "নারীদের জন্য শুভ", "स्त्रियों के लिए शुभ"), True),
    2: (("Agni", "অগ্নি", "अग्नि"), ("threat from fire", "অগ্নিভয়", "अग्नि भय"), False),
    3: (("Yama", "যম", "यम"), ("inauspicious", "অশুভ", "अशुभ"), False),
    4: (("Nirriti", "নৈঋত", "नैऋत"), ("fear from enemies", "শত্রুভয়", "शत्रु भय"), False),
    5: (
        ("Varuna", "বরুণ", "वरुण"),
        ("increase of cattle and fields", "গবাদি ও জমির বৃদ্ধি", "पशु व भूमि की वृद्धि"),
        True,
    ),
    6: (("Vayu", "বায়ু", "वायु"), ("unsteadiness", "অস্থিরতা", "अस्थिरता"), False),
    7: (("Kubera", "কুবের", "कुबेर"), ("increase of gains", "লাভ বৃদ্ধি", "लाभ वृद्धि"), True),
    8: (("Siva", "শিব", "शिव"), ("auspicious", "শুভ", "शुभ"), True),
}

VARGA_LABEL: dict[str, T3] = {
    "aaya": ("Aaya", "আয়", "आय"),
    "dhana": ("Dhana (income)", "ধন (আয়)", "धन (आय)"),
    "rina": ("Rina (debt)", "ঋণ", "ऋण"),
    "vara": ("Vara (weekday)", "বার", "वार"),
    "nakshatra": ("House nakshatra", "গৃহ নক্ষত্র", "गृह नक्षत्र"),
    "amsa": ("Amsa", "অংশ", "अंश"),
    "tithi": ("Tithi", "তিথি", "तिथि"),
    "yoga": ("Yoga", "যোগ", "योग"),
    "ayu": ("Ayu (life span)", "আয়ু", "आयु"),
    "dikpati": ("Dikpati", "দিকপতি", "दिक्पति"),
}
SHADVARGA = ("aaya", "dhana", "rina", "vara", "nakshatra", "amsa")


# --------------------------------------------------------------------------- core maths


def kshetraphala_from(length: float, width: float, unit: str) -> tuple[float, int]:
    """Area in square yards, and the whole-number Kshetraphala the vargas use."""
    f = FEET_PER_UNIT.get(unit, 1.0)
    sq_yd = (length * f / 3.0) * (width * f / 3.0)
    # Half-up rounding (40.5 -> 41), the same as the web and App fallback.
    return sq_yd, max(math.floor(sq_yd + 0.5), 1)


def vargas(kp: int, owner_nakshatra: int | None = None) -> dict[str, Any]:
    """The nine vargas plus Dikpati for a whole-number Kshetraphala."""
    aaya = (kp * 9) % 8 or 8
    vara = (kp * 9) % 7 or 7
    amsa = (kp * 6) % 9 or 9
    dhana = (kp * 8) % 12 or 12
    rina = (kp * 3) % 8 or 8
    nak = (kp * 8) % 27 or 27
    tithi = (kp * 8) % 30 or 30
    yoga = (kp * 4) % 27 or 27
    ayu = (kp * 8) % 120  # 0 is "not good" in the book
    dik = (kp * 9) % 8 or 8

    tara = None
    tara_good = None
    if owner_nakshatra:
        count = (nak - owner_nakshatra) % 27 + 1  # counted inclusively from the owner's asterism
        tara = count % 9 or 9
        tara_good = tara in (2, 4, 6, 8, 9) and nak != owner_nakshatra

    if nak in AUSPICIOUS_HOUSE_NAKSHATRAS and (owner_nakshatra is None or nak != owner_nakshatra):
        nak_state = "good"
    elif tara_good is not None:
        nak_state = "good" if tara_good else "bad"
    else:
        nak_state = "neutral"

    dhana_ok = dhana > rina
    state = {
        "aaya": "good" if AAYA[aaya]["good"] else "bad",
        "dhana": "good" if dhana_ok else "bad",
        "rina": "good" if dhana_ok else "bad",
        "vara": "bad" if vara in EVIL_VARA else "good",
        "nakshatra": nak_state,
        "amsa": "good" if amsa in GOOD_AMSA else "bad",
        "tithi": "bad" if tithi in (1, 30) or tithi in RIKTA_TITHIS else "good",
        "yoga": "bad" if yoga in EVIL_YOGAS else "good",
        "ayu": "good" if ayu >= 60 else "bad",
        "dikpati": "good" if DIKPATI[dik][2] else "bad",
    }
    return {
        "aaya": aaya,
        "vara": vara,
        "amsa": amsa,
        "dhana": dhana,
        "rina": rina,
        "nakshatra": nak,
        "tithi": tithi,
        "yoga": yoga,
        "ayu": ayu,
        "dikpati": dik,
        "tara": tara,
        "state": state,
    }


def _points(state: dict[str, str], keys: tuple[str, ...]) -> float:
    return sum(1.0 if state[k] == "good" else 0.5 if state[k] == "neutral" else 0.0 for k in keys)


def _candidates(length: float, width: float, unit: str) -> list[tuple[float, float]]:
    step, span = {"feet": (1.0, 4), "meter": (0.25, 5), "hasta": (0.5, 6), "yard": (0.5, 4)}.get(
        unit, (1.0, 4)
    )
    out = []
    for i in range(-span, span + 1):
        for j in range(-span, span + 1):
            if i == 0 and j == 0:
                continue
            nl, nw = round(length + i * step, 2), round(width + j * step, 2)
            if nl > 0 and nw > 0:
                out.append((nl, nw))
    return out


# --------------------------------------------------------------------------- text


def _check_detail(key: str, v: dict[str, Any], lang: Lang) -> str:
    s = v["state"][key]
    if key == "aaya":
        return _p(AAYA[v["aaya"]]["label"], lang)
    if key in ("dhana", "rina"):
        return _p(
            (
                f"Dhana {v['dhana']} vs Rina {v['rina']}",
                f"ধন {v['dhana']} বনাম ঋণ {v['rina']}",
                f"धन {v['dhana']} बनाम ऋण {v['rina']}",
            ),
            lang,
        )
    if key == "vara":
        note = (
            (
                "; Sunday and Tuesday bring a threat of fire",
                "; রবি ও মঙ্গলবার অগ্নিভয় আনে",
                "; रवि व मंगलवार अग्नि भय लाते हैं",
            )
            if s == "bad"
            else ("", "", "")
        )
        return _p(VARA[v["vara"]], lang) + _p(note, lang)
    if key == "nakshatra":
        name = _p(NAKSHATRA[v["nakshatra"] - 1], lang)
        if v["nakshatra"] in AUSPICIOUS_HOUSE_NAKSHATRAS:
            return name + _p(
                (
                    " (one of the book's 9 auspicious house asterisms)",
                    " (বইয়ের ৯টি শুভ গৃহ-নক্ষত্রের একটি)",
                    " (पुस्तक के 9 शुभ गृह नक्षत्रों में से एक)",
                ),
                lang,
            )
        if v["tara"] is not None:
            return name + _p(
                (
                    f" (Tara {v['tara']} from the owner's nakshatra)",
                    f" (মালিকের নক্ষত্র থেকে তারা {v['tara']})",
                    f" (स्वामी के नक्षत्र से तारा {v['tara']})",
                ),
                lang,
            )
        return name + _p(
            (
                " (check it against the owner's nakshatra)",
                " (মালিকের নক্ষত্রের সাথে মিলিয়ে দেখুন)",
                " (स्वामी के नक्षत्र से मिलान करें)",
            ),
            lang,
        )
    if key == "amsa":
        m = AMSA_MEANING.get(v["amsa"])
        return f"{v['amsa']}" + (f" — {_p(m, lang)}" if m else "")
    if key == "tithi":
        name = _p(TITHI[v["tithi"] - 1], lang)
        if v["tithi"] == 30:
            name += _p((" (causes illness)", " (রোগ সৃষ্টি করে)", " (रोग देती है)"), lang)
        elif v["tithi"] in RIKTA_TITHIS:
            name += _p(
                (" (Rikta tithi: poverty)", " (রিক্তা তিথি: দারিদ্র্য)", " (रिक्ता तिथि: दरिद्रता)"), lang
            )
        return name
    if key == "yoga":
        return _p(YOGA[v["yoga"] - 1], lang)
    if key == "ayu":
        return _p((f"{v['ayu']} years", f"{v['ayu']} বছর", f"{v['ayu']} वर्ष"), lang)
    deity, meaning, _ = DIKPATI[v["dikpati"]]
    return f"{_p(deity, lang)} — {_p(meaning, lang)}"


def _option_text(
    nl: float, nw: float, unit: str, v: dict[str, Any], good6: float, lang: Lang
) -> str:
    u = {
        "feet": ("ft", "ফুট", "फुट"),
        "meter": ("m", "মিটার", "मीटर"),
        "hasta": ("hasta", "হাত", "हाथ"),
        "yard": ("yd", "গজ", "गज"),
    }[unit]
    return _p(
        (
            f"{nl:g} × {nw:g} {u[0]}: {_p(AAYA[v['aaya']]['label'], 'en')}, {good6:g}/6 vargas good",
            f"{_n(nl, 'bn')} × {_n(nw, 'bn')} {u[1]}: {_p(AAYA[v['aaya']]['label'], 'bn')}, ৬টির মধ্যে {_n(good6, 'bn')}টি বর্গ শুভ",
            f"{nl:g} × {nw:g} {u[2]}: {_p(AAYA[v['aaya']]['label'], 'hi')}, 6 में से {good6:g} वर्ग शुभ",
        ),
        lang,
    )


def calculate(
    length: float,
    width: float,
    unit: str = "feet",
    language: str = "bn",
    owner_nakshatra: int | None = None,
) -> AyadiCalculationResponse:
    lang = norm_lang(language)
    unit = (unit or "feet").lower().strip()
    if unit in ("hand", "cubit"):
        unit = "hasta"
    if unit in ("metre", "m"):
        unit = "meter"
    if unit in ("ft", "foot"):
        unit = "feet"
    if unit not in FEET_PER_UNIT:
        unit = "feet"

    f = FEET_PER_UNIT[unit]
    length_ft, width_ft = length * f, width * f
    area_sqft = round(length_ft * width_ft, 2)
    sq_yd, kp = kshetraphala_from(length, width, unit)
    v = vargas(kp, owner_nakshatra)
    st = v["state"]

    checks = [
        AyadiVargaCheck(
            key=k, label=_p(VARGA_LABEL[k], lang), value=_check_detail(k, v, lang), status=st[k]
        )
        for k in (
            "aaya",
            "dhana",
            "rina",
            "vara",
            "nakshatra",
            "amsa",
            "tithi",
            "yoga",
            "ayu",
            "dikpati",
        )
    ]
    good6 = _points(st, SHADVARGA)
    good_all = _points(st, tuple(VARGA_LABEL))
    score = int(round(good6 / 6 * 70 + (good_all - good6) / 4 * 30))

    if score >= 85:
        grade = _p(("A+ (most auspicious)", "A+ (পরম শুভ)", "A+ (परम शुभ)"), lang)
    elif score >= 70:
        grade = _p(("A (good)", "A (উত্তম)", "A (उत्तम)"), lang)
    elif score >= 50:
        grade = _p(("B (average)", "B (মধ্যম)", "B (मध्यम)"), lang)
    else:
        grade = _p(
            ("C (change the measurement)", "C (পরিমাপ সংশোধন প্রয়োজন)", "C (माप सुधार आवश्यक)"), lang
        )

    aaya = AAYA[v["aaya"]]
    verdict = _p(
        (
            f"Kshetraphala {kp} (square yards): {_p(aaya['label'], 'en')}. {good6:g} of the 6 main vargas are good.",
            f"ক্ষেত্রফল {_n(kp, 'bn')} (বর্গগজ): {_p(aaya['label'], 'bn')}। ছয়টি প্রধান বর্গের মধ্যে {_n(good6, 'bn')}টি শুভ।",
            f"क्षेत्रफल {kp} (वर्ग गज): {_p(aaya['label'], 'hi')}। छह मुख्य वर्गों में से {good6:g} शुभ हैं।",
        ),
        lang,
    )
    if st["dhana"] == "bad" and v["amsa"] in (2, 3):
        verdict += " " + _p(
            (
                "Rina is not below Dhana, but the book says a wealth-giving Amsa covers this.",
                "ঋণ ধনের চেয়ে কম নয়, তবে বই অনুযায়ী ধনদায়ক অংশ এই দোষ ঢেকে দেয়।",
                "ऋण धन से कम नहीं है, पर पुस्तक के अनुसार धनदायक अंश यह दोष ढक देता है।",
            ),
            lang,
        )

    # Nearby measurements that score better (same unit, small steps).
    options: list[tuple[float, int, float, float, dict[str, Any]]] = []
    for nl, nw in _candidates(length, width, unit):
        _, nkp = kshetraphala_from(nl, nw, unit)
        nv = vargas(nkp, owner_nakshatra)
        g6 = _points(nv["state"], SHADVARGA)
        if g6 > good6 and AAYA[nv["aaya"]]["good"]:
            change = abs(nl - length) + abs(nw - width)
            options.append((-g6, round(change, 2), nl, nw, nv))
    options.sort(key=lambda o: (o[0], o[1]))
    seen: set[tuple[float, float]] = set()
    better: list[AyadiDimensionOption] = []
    for neg, _, nl, nw, nv in options:
        if (nl, nw) in seen:
            continue
        seen.add((nl, nw))
        _, nkp = kshetraphala_from(nl, nw, unit)
        better.append(
            AyadiDimensionOption(
                length=nl,
                width=nw,
                kshetraphala=nkp,
                aaya_number=nv["aaya"],
                good_vargas=-neg,
                text=_option_text(nl, nw, unit, nv, -neg, lang),
            )
        )
        if len(better) == 3:
            break

    rect: list[str] = []
    if not aaya["good"]:
        rect.append(
            _p(
                (
                    "The aaya is even-numbered (evil). Change the length or breadth slightly to reach Dhwaja, Simha, Vrishabha or Gaja aaya.",
                    "আয় জোড় সংখ্যার (অশুভ)। দৈর্ঘ্য বা প্রস্থ সামান্য বদলে ধ্বজ, সিংহ, বৃষভ বা গজ আয় আনুন।",
                    "आय सम संख्या का (अशुभ) है। लंबाई या चौड़ाई थोड़ी बदलकर ध्वज, सिंह, वृषभ या गज आय लाएँ।",
                ),
                lang,
            )
        )
    if st["dhana"] == "bad":
        rect.append(
            _p(
                (
                    f"Rina ({v['rina']}) is not below Dhana ({v['dhana']}); the book wants Dhana to exceed Rina.",
                    f"ঋণ ({v['rina']}) ধন ({v['dhana']})-এর চেয়ে কম নয়; বই অনুযায়ী ধন ঋণের চেয়ে বেশি হওয়া উচিত।",
                    f"ऋण ({v['rina']}) धन ({v['dhana']}) से कम नहीं है; पुस्तक के अनुसार धन ऋण से अधिक होना चाहिए।",
                ),
                lang,
            )
        )
    if st["ayu"] == "bad":
        rect.append(
            _p(
                (
                    "The building's life span is under 60 years, which the book calls inauspicious.",
                    "ভবনের আয়ু ৬০ বছরের কম, বই অনুযায়ী যা অশুভ।",
                    "भवन की आयु 60 वर्ष से कम है, पुस्तक के अनुसार अशुभ।",
                ),
                lang,
            )
        )
    for o in better:
        rect.append(
            _p(("Better nearby measurement: ", "কাছাকাছি উত্তম পরিমাপ: ", "निकट का बेहतर माप: "), lang)
            + o.text
        )
    rect.append(
        _p(
            (
                "The book prefers a square plot; in a rectangle the North-South length should exceed the East-West (Chandra viddha), not the reverse (Surya viddha).",
                "বই অনুযায়ী বর্গাকার প্লট শ্রেষ্ঠ; আয়তাকার হলে উত্তর-দক্ষিণ দৈর্ঘ্য পূর্ব-পশ্চিমের চেয়ে বেশি রাখুন (চন্দ্র বিদ্ধ), উল্টো নয় (সূর্য বিদ্ধ)।",
                "पुस्तक के अनुसार वर्गाकार भूखंड श्रेष्ठ है; आयताकार हो तो उत्तर-दक्षिण लंबाई पूर्व-पश्चिम से अधिक रखें (चंद्र विद्ध), उल्टा नहीं (सूर्य विद्ध)।",
            ),
            lang,
        )
    )

    entrance = aaya["entrance"]
    best_dirs = [_p(entrance, lang)] if entrance else []
    if not best_dirs:
        best_dirs = [
            _p(
                (
                    "No fixed entrance in the book for this aaya",
                    "এই আয়ের জন্য বইয়ে নির্দিষ্ট প্রবেশদিক নেই",
                    "इस आय के लिए पुस्तक में निश्चित प्रवेश दिशा नहीं",
                ),
                lang,
            )
        ]

    varna_key, varna_name, varna_sig = VARNA_BY_AAYA.get(v["aaya"], VARNA_NONE)
    ayu_years = v["ayu"]
    ayu_text = _p(
        (
            f"{ayu_years} years — {'auspicious (60 or more)' if ayu_years >= 60 else 'inauspicious (under 60)'}",
            f"{ayu_years} বছর — {'শুভ (৬০ বা তার বেশি)' if ayu_years >= 60 else 'অশুভ (৬০-এর কম)'}",
            f"{ayu_years} वर्ष — {'शुभ (60 या अधिक)' if ayu_years >= 60 else 'अशुभ (60 से कम)'}",
        ),
        lang,
    )
    dik_deity, dik_meaning, _ = DIKPATI[v["dikpati"]]

    return AyadiCalculationResponse(
        length=round(length, 2),
        width=round(width, 2),
        unit=unit,
        area_sqft=area_sqft,
        area_hasta=round(area_sqft / 2.25, 2),
        area_sq_yards=round(sq_yd, 2),
        kshetraphala=kp,
        perimeter_ft=round(2.0 * (length_ft + width_ft), 2),
        perimeter_hasta=round(2.0 * (length_ft + width_ft) / 1.5, 2),
        aaya_number=v["aaya"],
        aaya_name=f"{aaya['name']} Aaya",
        aaya_name_bn=_p(aaya["label"], lang),
        is_auspicious=aaya["good"],
        aaya_significance_bn=_p(aaya["meaning"], lang),
        dhana_score=v["dhana"],
        rina_score=v["rina"],
        vyaya_score=v["rina"],
        is_dhana_dominant=v["dhana"] > v["rina"],
        yoni_number=v["aaya"],
        yoni_name=aaya["name"],
        yoni_name_bn=_p(aaya["label"], lang).replace(
            _p(("Aaya", "আয়", "आय"), lang), _p(("Yoni", "যোনি", "योनि"), lang)
        ),
        yoni_direction=_p(YONI_DIRECTION[v["aaya"]], lang),
        yoni_significance_bn=_p(aaya["meaning"], lang),
        varna_name=varna_key,
        varna_name_bn=_p(varna_name, lang),
        varna_significance_bn=_p(varna_sig, lang),
        building_nakshatra_number=v["nakshatra"],
        building_nakshatra_name=NAKSHATRA[v["nakshatra"] - 1][0],
        building_nakshatra_name_bn=_p(NAKSHATRA[v["nakshatra"] - 1], lang),
        is_nakshatra_auspicious=st["nakshatra"] == "good",
        tithi_number=v["tithi"],
        tithi_name=TITHI[v["tithi"] - 1][0],
        tithi_name_bn=_p(TITHI[v["tithi"] - 1], lang),
        vara_number=v["vara"],
        vara_name=VARA[v["vara"]][0],
        vara_name_bn=_p(VARA[v["vara"]], lang),
        amsa_number=v["amsa"],
        amsa_meaning=_p(AMSA_MEANING[v["amsa"]], lang)
        if v["amsa"] in AMSA_MEANING
        else _p(("evil amsa", "অশুভ অংশ", "अशुभ अंश"), lang),
        is_amsa_auspicious=st["amsa"] == "good",
        yoga_number=v["yoga"],
        yoga_name=_p(YOGA[v["yoga"] - 1], lang),
        dikpati_number=v["dikpati"],
        dikpati_name=_p(dik_deity, lang),
        dikpati_meaning=_p(dik_meaning, lang),
        tara_number=v["tara"],
        structure_longevity_years=ayu_years,
        longevity_verdict_bn=ayu_text,
        varga_checks=checks,
        shadvarga_good_count=good6,
        shadvarga_score=score,
        shadvarga_grade=grade,
        shadvarga_verdict_bn=verdict,
        best_facing_directions_bn=best_dirs,
        better_dimensions=better,
        rectification_suggestions_bn=rect,
        language=lang,
    )
