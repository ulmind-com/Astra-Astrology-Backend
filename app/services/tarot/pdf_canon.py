"""Canonical rules & multilingual tables from Deepali (Psychdoor) 109-page Tarot Master Course."""

from __future__ import annotations

from collections import Counter
from typing import Any

# ---------------------------------------------------------------------------
# 1. PDF P13-P34 & P44 Exact Yes/No + Reversal Polarity Overrides
# ---------------------------------------------------------------------------
# Values: (upright_label, upright_polarity, reversed_label, reversed_polarity)
# Polarity: +1 = YES, 0 = MAYBE / CONDITIONAL, -1 = NO
PDF_YES_NO_OVERRIDES: dict[str, tuple[str, int, str, int]] = {
    "the_hermit": (
        "NO Card (Solitude & Introspection Required)",
        -1,
        "NO Card (Isolation / Withdrawn)",
        -1,
    ),
    "two_of_wands": (
        "MAYBE Card (Choose Wisely & Plan)",
        0,
        "NO Card (Fear of Unknown / Inaction)",
        -1,
    ),
    "the_magician": (
        "YES Card (Manifestation Power)",
        1,
        "NO Card (Manipulation / Trickery Risk)",
        -1,
    ),
    "justice": (
        "MAYBE Card (Truth & Karmic Balance)",
        0,
        "NO Card (Unfairness / Avoided Accountability)",
        -1,
    ),
    "five_of_wands": (
        "MAYBE Card (Competition / Strong Opinions)",
        0,
        "NO Card (Avoiding Conflict / Tension)",
        -1,
    ),
    "seven_of_cups": (
        "MAYBE Card (Choices & Illusion)",
        0,
        "NO Card (Confusion / Unfocused)",
        -1,
    ),
    "four_of_swords": (
        "MAYBE Card (Rest & Recuperation Needed)",
        0,
        "NO Card (Burnout / Restlessness)",
        -1,
    ),
    "seven_of_swords": (
        "MAYBE Card (Caution Against Deception)",
        0,
        "NO Card (Exposed Secret / Self-Sabotage)",
        -1,
    ),
}


def resolve_card_yes_no(card_dict: dict[str, Any], orientation: str) -> tuple[str, int]:
    """Return (label, polarity [-1, 0, +1]) adhering to the Tarot Master Course PDF."""
    cid = card_dict["id"]
    if cid in PDF_YES_NO_OVERRIDES:
        up_lbl, up_pol, rev_lbl, rev_pol = PDF_YES_NO_OVERRIDES[cid]
        return (rev_lbl, rev_pol) if orientation == "reversed" else (up_lbl, up_pol)

    raw_yn = str(card_dict.get("yes_no") or "YES Card")
    upper = raw_yn.upper()
    if "MAYBE" in upper:
        up_pol = 0
    elif upper.startswith("NO"):
        up_pol = -1
    else:
        up_pol = 1

    if orientation == "reversed":
        if up_pol == -1:
            return "NO Card (Reversed — Inner Blockage / Release)", -1
        return "NO Card (Reversed)", -1
    return raw_yn, up_pol


# ---------------------------------------------------------------------------
# 2. PDF P14-P34: 22 Major Arcana Archetype Titles & Space (Akasha) Element
# ---------------------------------------------------------------------------
MAJOR_ARCHETYPE_TAGS: dict[str, dict[str, str]] = {
    "the_fool": {"en": "NEW BEGINNINGS CARD", "bn": "নতুন সূচনার কার্ড", "hi": "नई शुरुआत कार्ड"},
    "the_magician": {"en": "MANIFESTATION CARD", "bn": "সংকল্প ও প্রকাশের কার্ড", "hi": "सिद्धि व प्रकटीकरण कार्ड"},
    "the_high_priestess": {"en": "INTUITION CARD", "bn": "অন্তর্দৃষ্টি ও জ্ঞানের কার্ড", "hi": "अंतर्ज्ञान कार्ड"},
    "the_empress": {"en": "FERTILITY & ABUNDANCE CARD", "bn": "উর্বরতা ও ঐশ্বর্যের কার্ড", "hi": "सृजन व समृद्धि कार्ड"},
    "the_emperor": {"en": "LEADERSHIP CARD", "bn": "নেতৃত্ব ও শাসনের কার্ড", "hi": "नेतृत्व व सत्ता कार्ड"},
    "the_hierophant": {"en": "TEACHER & TRADITION CARD", "bn": "গুরু ও শাস্ত্রীয় কার্ড", "hi": "गुरु व परंपरा कार्ड"},
    "the_lovers": {"en": "SOULMATE & CHOICE CARD", "bn": "আত্মিক মিলনের কার্ড", "hi": "सोलमेट व चयन कार्ड"},
    "the_chariot": {"en": "TRAVEL & VICTORY CARD", "bn": "যাত্রা ও বিজয়ের কার্ড", "hi": "यात्रा व विजय कार्ड"},
    "strength": {"en": "SPIRITUALITY & COURAGE CARD", "bn": "আত্মবল ও ধৈর্যের কার্ড", "hi": "आत्मबल व साधना कार्ड"},
    "the_hermit": {"en": "SOLITUDE & WISDOM CARD", "bn": "একাকিত্ব ও প্রজ্ঞার কার্ড", "hi": "एकांत व आत्मज्ञान कार्ड"},
    "wheel_of_fortune": {"en": "KARMIC DESTINY CARD", "bn": "কার্মিক ভাগ্যচক্র কার্ড", "hi": "कार्मिक भाग्य कार्ड"},
    "justice": {"en": "BALANCE & KARMA CARD", "bn": "ন্যায় ও ভারসাম্যের কার্ড", "hi": "न्याय व संतुलन कार्ड"},
    "the_hanged_man": {"en": "PATIENCE & SURRENDER CARD", "bn": "ধৈর্য ও সমর্পণের কার্ড", "hi": "धैर्य व समर्पण कार्ड"},
    "death": {"en": "TRANSFORMATION CARD", "bn": "গভীর রূপান্তরের কার্ড", "hi": "महा-रूपांतरण कार्ड"},
    "temperance": {"en": "INTEGRATION & HEALING CARD", "bn": "সমন্বয় ও আরোগ্যের কার্ড", "hi": "सामंजस्य व उपचार कार्ड"},
    "the_devil": {"en": "ADDICTION & BONDAGE CARD", "bn": "মোহ ও আসক্তির কার্ড", "hi": "आसक्ति व बंधन कार्ड"},
    "the_tower": {"en": "DESTRUCTION & AWAKENING CARD", "bn": "ভ্রান্তিভঙ্গ ও জাগরণের কার্ড", "hi": "भ्रम ध्वंस व जागरण कार्ड"},
    "the_star": {"en": "OPTIMISTIC & HOPE CARD", "bn": "আশা ও আশীর্বাদের কার্ড", "hi": "आशा व दिव्य वरदान कार्ड"},
    "the_moon": {"en": "SUBCONSCIOUS & MYSTERY CARD", "bn": "অবচেতন ও রহস্যের কার্ড", "hi": "अवचेतन व रहस्य कार्ड"},
    "the_sun": {"en": "LIFE FORCE & SUCCESS CARD", "bn": "প্রাণশক্তি ও বিজয়ের কার্ড", "hi": "प्राणशक्ति व सफलता कार्ड"},
    "judgement": {"en": "CALLING & REBIRTH CARD", "bn": "দৈব আহ্বান ও নবজন্মের কার্ড", "hi": "दैवीय पुकार व पुनर्जागरण कार्ड"},
    "the_world": {"en": "COMPLETION & MASTERY CARD", "bn": "পূর্ণতা ও বিশ্ববিজয়ের কার্ড", "hi": "पूर्णता व सिद्धि कार्ड"},
}


# Special PDF P14 Reversed Archetype overrides
MAJOR_ARCHETYPE_REVERSED_TAGS: dict[str, dict[str, str]] = {
    "the_magician": {
        "en": "CHEATING / ILLUSION RISK CARD (Reversed)",
        "bn": "প্রতারণা ও বিভ্রম সতর্কতা কার্ড (উল্টো)",
        "hi": "छल व भ्रम चेतावनी कार्ड (उल्टा)",
    },
    "the_high_priestess": {
        "en": "REPRESSED INTUITION / TRUST CAUTION CARD (Reversed)",
        "bn": "অন্তর্দৃষ্টি রুদ্ধ ও অবিশ্বাস সতর্কতা কার্ড (উল্টো)",
        "hi": "अवरुद्ध अंतर्ज्ञान व संदेह कार्ड (उल्टा)",
    },
    "the_lovers": {
        "en": "TRUST & CHOICE FRICTION CARD (Reversed)",
        "bn": "সম্পর্কে আস্থা ও দ্বিধার পরীক্ষা কার্ড (উল্টো)",
        "hi": "संबंध व विश्वास परीक्षा कार्ड (उल्टा)",
    },
}

# Exact Special Life-Event Flags from Deepali's 109-page PDF (P14-P108)
# Keys: (card_id, orientation) -> trilingual signal string
PDF_SPECIAL_LIFE_SIGNALS: dict[tuple[str, str], dict[str, str]] = {
    ("the_high_priestess", "upright"): {
        "en": "PDF P15: Fertility & readiness for spiritual Moksha / wishes.",
        "bn": "PDF P15: উর্বরতা ও আধ্যাত্মিক মোক্ষ/মনোবাঞ্ছা প্রাপ্তির প্রস্তুতি।",
        "hi": "PDF P15: उर्वरता तथा आध्यात्मिक मोक्ष व इच्छा-पूर्ति की तैयारी।",
    },
    ("the_high_priestess", "reversed"): {
        "en": "PDF P15 Alert: Watch out for deceit/hidden motives and reproductive/hormonal care.",
        "bn": "PDF P15 সতর্কতা: গোপন প্রতারণা ও প্রজনন/হরমোনাল স্বাস্থ্যের প্রতি যত্ন নিন।",
        "hi": "PDF P15 सावधानी: गुप्त छल से बचें और प्रजनन/हार्मोनल स्वास्थ्य का ध्यान रखें।",
    },
    ("the_empress", "upright"): {
        "en": "PDF P16: Strong Pregnancy, Fertility & maternal growth indicator.",
        "bn": "PDF P16: গর্ভধারণ, উর্বরতা ও মাতৃত্ব-সমৃদ্ধির প্রবল শুভ সংকেত।",
        "hi": "PDF P16: गर्भधारण, संतान सुख और मातृत्व-समृद्धि का प्रबल संकेत।",
    },
    ("the_empress", "reversed"): {
        "en": "PDF P16 Alert: Delayed returns or extra prenatal/maternal care advised.",
        "bn": "PDF P16 সতর্কতা: ব্যবসা-বিনিয়োগে বিলম্ব বা মাতৃত্ব/গর্ভাবস্থায় বাড়তি যত্ন প্রয়োজন।",
        "hi": "PDF P16 सावधानी: लाभ में देरी या गर्भावस्था/मातृत्व में अतिरिक्त देखभाल जरूरी।",
    },
    ("the_lovers", "upright"): {
        "en": "PDF P19: Soulmate Alignment, Fertility & Growth.",
        "bn": "PDF P19: আত্মিক জীবনসঙ্গী (Soulmate) সংযোগ, উর্বরতা ও বৃদ্ধি।",
        "hi": "PDF P19: सोलमेट मिलन, उर्वरता और आपसी विकास।",
    },
    ("the_lovers", "reversed"): {
        "en": "PDF P19 Alert: Trust & transparency check needed in close bonds.",
        "bn": "PDF P19 সতর্কতা: সম্পর্কে বিশ্বাস ও স্বচ্ছতার পরীক্ষা প্রয়োজন।",
        "hi": "PDF P19 सावधानी: रिश्तों में विश्वास और पारदर्शिता की परीक्षा।",
    },
    ("wheel_of_fortune", "upright"): {
        "en": "PDF P23: Akashic Records karmic ledger active; export/import & travel flourish.",
        "bn": "PDF P23: আকাশিক রেকর্ডস কর্মফল সক্রিয়; রপ্তানি/ভ্রমণ ও হঠাৎ সৌভাগ্যে উন্নতি।",
        "hi": "PDF P23: आकाशिक रिकॉर्ड्स का कर्मफल सक्रिय; व्यापार व यात्रा में भाग्य वृद्धि।",
    },
    ("the_sun", "upright"): {
        "en": "PDF P32: Pregnancy, Marriage Harmony & Business Breakthrough.",
        "bn": "PDF P32: সন্তানসুখ, বিবাহ-মিলন ও ব্যবসায়িক শীর্ষ সাফল্য।",
        "hi": "PDF P32: संतान सुख, विवाह सामंजस्य और व्यापारिक शीर्ष सफलता।",
    },
    ("judgement", "upright"): {
        "en": "PDF P33: 7 Solar Rays Awakening 7 Chakras — Karmic Rebirth.",
        "bn": "PDF P33: সূর্যের ৭ রশ্মিতে ৭ চক্রের জাগরণ ও কার্মিক নবজন্ম।",
        "hi": "PDF P33: सात किरणों से सप्त चक्र जागरण व कार्मिक पुनर्जन्म।",
    },
    ("ace_of_wands", "upright"): {
        "en": "PDF P42-43: Male fertility, new venture, new house & bold beginning.",
        "bn": "PDF P42-43: পুরুষালি উর্বরতা, নতুন কর্মসংস্থান, গৃহ বা প্রকল্প সূচনা।",
        "hi": "PDF P42-43: पुरुष उर्वरता, नई नौकरी, नया घर और साहसी आरंभ।",
    },
    ("four_of_wands", "upright"): {
        "en": "PDF P46: Akashic record access, homecoming & wedding celebration.",
        "bn": "PDF P46: আকাশিক প্রজ্ঞা, গৃহপ্রবেশ ও বিবাহ/পারিবারিক উৎসব।",
        "hi": "PDF P46: आकाशिक ज्ञान, गृह प्रवेश और मांगलिक विवाह उत्सव।",
    },
    ("seven_of_wands", "upright"): {
        "en": "PDF P49: The Teacher / Lecturing & Standing Strong card.",
        "bn": "PDF P49: শিক্ষকতা, প্রভাষকতা ও নিজ অবস্থানে দৃঢ় থাকার কার্ড।",
        "hi": "PDF P49: शिक्षण, मार्गदर्शन व अपने अधिकार पर अटल रहने का कार्ड।",
    },
    ("eight_of_wands", "upright"): {
        "en": "PDF P50: Pure Communication & Travel Card (no figure = wholly your story).",
        "bn": "PDF P50: দ্রুত যোগাযোগ ও ভ্রমণের কার্ড (কার্ডে কোনো ব্যক্তি নেই — সম্পূর্ণ আপনার গল্প)।",
        "hi": "PDF P50: त्वरित संवाद व यात्रा कार्ड (चित्र में कोई व्यक्ति नहीं — यह पूर्णतः आपकी स्थिति है)।",
    },
    ("ace_of_cups", "upright"): {
        "en": "PDF P60-61: Card of Pregnancy / Conception, Soul Star Chakra & Akashic guidance.",
        "bn": "PDF P60-61: গর্ভধারণ/সন্তানযোগ, সোল-স্টার চক্র ও আকাশিক অন্তর্দৃষ্টির প্রবল সংকেত।",
        "hi": "PDF P60-61: गर्भधारण/संतान योग, क्राउन चक्र व आकाशिक मार्गदर्शन का प्रबल संकेत।",
    },
    ("two_of_cups", "upright"): {
        "en": "PDF P62: Soulmate & Sacred Partnership Card.",
        "bn": "PDF P62: আত্মিক জীবনসঙ্গী (Soulmate) ও পবিত্র অংশীদারিত্বের কার্ড।",
        "hi": "PDF P62: सोलमेट व पवित्र साझेदारी का कार्ड।",
    },
    ("nine_of_cups", "upright"): {
        "en": "PDF P69: The Ultimate Wish Fulfilment Card.",
        "bn": "PDF P69: চূড়ান্ত মনোবাঞ্ছা পূরণের ('উইশ কার্ড') শুভ সংকেত।",
        "hi": "PDF P69: परम मनोकामना पूर्ति ('विश कार्ड') का संकेत।",
    },
    ("ten_of_cups", "upright"): {
        "en": "PDF P70: Pregnancy, Family Bliss & Happy Marriage.",
        "bn": "PDF P70: সন্তানলাভ, পারিবারিক আনন্দ ও সুখী দাম্পত্য জীবন।",
        "hi": "PDF P70: संतान योग, पारिवारिक सुख और सुखी वैवाहिक जीवन।",
    },
    ("ten_of_swords", "upright"): {
        "en": "PDF P87: 10 Swords act as Acupuncture Needles — Systematic Chakra Cleansing & Dawn Rebirth.",
        "bn": "PDF P87: দশটি তলোয়ার যেন আকুপাংচার সুচ — পূর্ণ চক্র-শুদ্ধি ও কষ্ট শেষে ভোরের সূর্যোদয়।",
        "hi": "PDF P87: दस तलवारें एक्यूपंक्चर सुई की भाँति चक्र-शुद्धि व कष्टों के बाद नए सवेरे का प्रतीक हैं।",
    },
    ("four_of_pentacles", "upright"): {
        "en": "PDF P98 Alert: Guard against Heart/Crown Chakra blockage via generosity & movement.",
        "bn": "PDF P98 সতর্কতা: হৃদয় ও সহস্রার চক্রের জড়তা কাটাতে উদারতা ও দান চর্চা করুন।",
        "hi": "PDF P98 सावधानी: हृदय व सहस्रार चक्र के अवरोध दूर करने हेतु उदारता व दान अपनाएँ।",
    },
    ("seven_of_pentacles", "upright"): {
        "en": "PDF P101: Card of Long-Term Investment & Patient Harvest.",
        "bn": "PDF P101: দীর্ঘমেয়াদি বিনিয়োগ ও ধৈর্যশীল সাফল্যের কার্ড।",
        "hi": "PDF P101: दीर्घकालिक निवेश और धैर्यपूर्ण लाभ का कार्ड।",
    },
    ("eight_of_pentacles", "upright"): {
        "en": "PDF P102: Card of Craftsmen & Dedicated Hardwork.",
        "bn": "PDF P102: নিখুঁত শিল্পদক্ষতা ও একনিষ্ঠ পরিশ্রমের কার্ড।",
        "hi": "PDF P102: समर्पित परिश्रम और कौशल-सिद्धि का कार्ड।",
    },
}


def get_card_archetype_tag(card_id: str, orientation: str, lang: str) -> str | None:
    if orientation == "reversed" and card_id in MAJOR_ARCHETYPE_REVERSED_TAGS:
        return MAJOR_ARCHETYPE_REVERSED_TAGS[card_id].get(lang, MAJOR_ARCHETYPE_REVERSED_TAGS[card_id]["en"])
    if card_id in MAJOR_ARCHETYPE_TAGS:
        return MAJOR_ARCHETYPE_TAGS[card_id].get(lang, MAJOR_ARCHETYPE_TAGS[card_id]["en"])
    return None


def get_card_special_signal(card_id: str, orientation: str, lang: str) -> str | None:
    sig = PDF_SPECIAL_LIFE_SIGNALS.get((card_id, orientation))
    if sig:
        return sig.get(lang, sig["en"])
    return None


def get_space_element_label(card_dict: dict[str, Any], lang: str) -> str:
    """Major Arcana carries 5th Akasha/Space element alongside primary element (PDF P13-34)."""
    elem = card_dict.get("element", "Earth")
    is_major = card_dict.get("arcana") == "major"
    elem_map = {
        "en": {"Fire": "Fire", "Water": "Water", "Air": "Air", "Earth": "Earth", "Spirit": "Space"},
        "bn": {"Fire": "অগ্নি", "Water": "জল", "Air": "বায়ু", "Earth": "পৃথিবী", "Spirit": "আকাশ"},
        "hi": {"Fire": "अग्नि", "Water": "जल", "Air": "वायु", "Earth": "पृथ्वी", "Spirit": "आकाश"},
    }
    base = elem_map.get(lang, elem_map["en"]).get(elem, elem)
    if not is_major:
        return base
    prefix = {"en": "Space / ", "bn": "আকাশ (ব্যোম) + ", "hi": "आकाश + "}.get(lang, "Space / ")
    return f"{prefix}{base}"


# ---------------------------------------------------------------------------
# 3. PDF P38 & P53-108: Court Card Age, Gender & Temperament Profiles
# ---------------------------------------------------------------------------
COURT_PERSONA_I18N: dict[int, dict[str, str]] = {
    11: {
        "en": "Page (Child / Young Person · Curious beginner, message & spontaneous news)",
        "bn": "পেজ (কিশোর বা তরুণ ব্যক্তিত্ব · কৌতূহলী শিক্ষানবিশ ও নতুন সংবাদবাহক)",
        "hi": "पेज (युवा या किशोर व्यक्ति · जिज्ञासु आरंभ व शुभ संदेशवाहक)",
    },
    12: {
        "en": "Knight (20–35 Years Male / Masculine · Action-driven seeker on a mission)",
        "bn": "নাইট (২০–৩৫ বছর বয়সী পুরুষ বা তেজস্বী ব্যক্তি · দ্রুতগতি ও কর্মনিষ্ঠ)",
        "hi": "नाइट (20–35 वर्षीय पुरुष या कर्मशील व्यक्ति · अभियान व गतिशीलता)",
    },
    13: {
        "en": "Queen (Mature Female / Feminine · Intuitive, receptive & inner mastery)",
        "bn": "কুইন (পরিণত নারী বা মাতৃশক্তি · গভীর অন্তর্দৃষ্টি, মমতা ও স্থির নিয়ন্ত্রণ)",
        "hi": "क्वीन (परिपक्व महिला या स्त्री ऊर्जा · संवेदनशील, पोषक व आंतरिक नियंत्रण)",
    },
    14: {
        "en": "King (Mature Male / Masculine · Authoritative, decisive & established master)",
        "bn": "কিং (পরিণত পুরুষ বা উচ্চপদস্থ কর্তা · সিদ্ধান্তমূলক নেতৃত্ব ও প্রতিষ্ঠিত ক্ষমতা)",
        "hi": "किंग (परिपक्व पुरुष या उच्च अधिकारी · निर्णायक नेतृत्व व स्थापित प्रभुत्व)",
    },
}


# ---------------------------------------------------------------------------
# 4. PDF P8 (Number -> Planet -> Weekday) & P39 (Tarot by Numbers 1..10)
# ---------------------------------------------------------------------------
NUMBER_PLANET_DAY_P8: dict[int, dict[str, dict[str, str]]] = {
    0: {"en": {"planet": "Uranus / Rahu", "day": "Saturday", "core": "Infinite leap & fresh slate"},
        "bn": {"planet": "ইউরেনাস / রাহু", "day": "শনিবার", "core": "অসীম সম্ভাবনা ও নতুন যাত্রা"},
        "hi": {"planet": "यूरेनस / राहु", "day": "शनिवार", "core": "असीम संभावना व नई शुरुआत"}},
    1: {"en": {"planet": "Sun (Surya)", "day": "Sunday", "core": "New beginnings, willpower & identity"},
        "bn": {"planet": "সূর্য (রবি)", "day": "রবিবার", "core": "নতুন সূচনা, আত্মশক্তি ও সুযোগ"},
        "hi": {"planet": "सूर्य", "day": "रविवार", "core": "नई शुरुआत, आत्मबल व अवसर"}},
    2: {"en": {"planet": "Moon (Chandra)", "day": "Monday", "core": "Balance, choice & partnership"},
        "bn": {"planet": "চন্দ্র (সোম)", "day": "সোমবার", "core": "ভারসাম্য, দ্বৈত সিদ্ধান্ত ও অংশীদারিত্ব"},
        "hi": {"planet": "चंद्रमा", "day": "सोमवार", "core": "संतुलन, विकल्प व साझेदारी"}},
    3: {"en": {"planet": "Jupiter (Guru)", "day": "Thursday", "core": "Creativity, growth & collaboration"},
        "bn": {"planet": "বৃহস্পতি (গুরু)", "day": "বৃহস্পতিবার", "core": "সৃজনশীলতা, বিস্তার ও সহযোগিতা"},
        "hi": {"planet": "बृहस्पति (गुरु)", "day": "गुरुवार", "core": "सृजन, विस्तार व सहयोग"}},
    4: {"en": {"planet": "Rahu / Uranus", "day": "Tuesday / Saturday", "core": "Structure, stability & foundation"},
        "bn": {"planet": "রাহু / ইউরেনাস", "day": "মঙ্গলবার / শনিবার", "core": "কাঠামো, স্থায়িত্ব ও মজবুত ভিত্তি"},
        "hi": {"planet": "राहु / यूरेनस", "day": "मंगलवार / शनिवार", "core": "संरचना, स्थिरता व मजबूत नींव"}},
    5: {"en": {"planet": "Mercury (Budha)", "day": "Wednesday", "core": "Change, conflict & adaptability"},
        "bn": {"planet": "বুধ", "day": "বুধবার", "core": "পরিবর্তন, প্রতিযোগিতা ও চ্যালেঞ্জ"},
        "hi": {"planet": "बुध", "day": "बुधवार", "core": "परिवर्तन, संघर्ष व अनुकूलन"}},
    6: {"en": {"planet": "Venus (Shukra)", "day": "Friday", "core": "Harmony, communication & union"},
        "bn": {"planet": "শুক্র", "day": "শুক্রবার", "core": "সম্প্রীতি, সংযোগ ও পারস্পরিক সহযোগিতা"},
        "hi": {"planet": "शुक्र", "day": "शुक्रवार", "core": "सामंजस्य, संवाद व सहयोग"}},
    7: {"en": {"planet": "Ketu / Neptune", "day": "Saturday", "core": "Assessment, inner wisdom & spirituality"},
        "bn": {"planet": "কেতু / নেপচুন", "day": "শনিবার", "core": "আত্মবিশ্লেষণ, জ্ঞান ও আধ্যাত্মিকতা"},
        "hi": {"planet": "केतु / नेपच्यून", "day": "शनिवार", "core": "आत्मचिंतन, ज्ञान व आध्यात्मिकता"}},
    8: {"en": {"planet": "Saturn (Shani)", "day": "Saturday", "core": "Action, karma & accomplishment"},
        "bn": {"planet": "শনি", "day": "শনিবার", "core": "কর্মফল, শৃঙ্খলা ও সাফল্য অর্জন"},
        "hi": {"planet": "शनि", "day": "शनिवार", "core": "कर्म, शक्ति व लक्ष्य सिद्धि"}},
    9: {"en": {"planet": "Mars (Mangal)", "day": "Tuesday", "core": "Fruition, fulfillment & near completion"},
        "bn": {"planet": "মঙ্গল", "day": "মঙ্গলবার", "core": "পরিপক্ব ফল, প্রাপ্তি ও চূড়ান্ত ধাপ"},
        "hi": {"planet": "मंगल", "day": "मंगलवार", "core": "फल प्राप्ति, पूर्णता व अंतिम चरण"}},
}


def _extract_root_number(card_dict: dict[str, Any]) -> int:
    num = int(card_dict.get("number", 0) or 0)
    if num == 0:
        return 0
    while num > 9:
        num = sum(int(d) for d in str(num))
    return num


# ---------------------------------------------------------------------------
# 5. PDF P57 Time Events Table & Elemental Relationships I18N
# ---------------------------------------------------------------------------
SUIT_TIME_EVENTS_P57: dict[str, dict[str, dict[str, str]]] = {
    "wands": {
        "en": {"speed": "Hours to Days", "season": "Summer", "signs": "Aries, Leo, Sagittarius"},
        "bn": {"speed": "ঘণ্টা থেকে কয়েক দিন", "season": "গ্রীষ্মকাল", "signs": "মেষ, সিংহ, ধনু"},
        "hi": {"speed": "घंटों से कुछ दिन", "season": "ग्रीष्म ऋतु", "signs": "मेष, सिंह, धनु"},
    },
    "swords": {
        "en": {"speed": "Days to Weeks", "season": "Spring", "signs": "Aquarius, Gemini, Libra"},
        "bn": {"speed": "কয়েক দিন থেকে সপ্তাহ", "season": "বসন্তকাল", "signs": "কুম্ভ, মিথুন, তুলা"},
        "hi": {"speed": "दिनों से सप्ताह", "season": "वसंत ऋतु", "signs": "कुंभ, मिथुन, तुला"},
    },
    "cups": {
        "en": {"speed": "Weeks to Months", "season": "Autumn", "signs": "Pisces, Cancer, Scorpio"},
        "bn": {"speed": "কয়েক সপ্তাহ থেকে মাস", "season": "শরৎকাল", "signs": "মীন, কর্কট, বৃশ্চিক"},
        "hi": {"speed": "सप्ताह से महीने", "season": "शरद ऋतु", "signs": "मीन, कर्क, वृश्चिक"},
    },
    "pentacles": {
        "en": {"speed": "Months to Years", "season": "Winter", "signs": "Taurus, Virgo, Capricorn"},
        "bn": {"speed": "কয়েক মাস থেকে বছর", "season": "শীতকাল", "signs": "বৃষ, কন্যা, মকর"},
        "hi": {"speed": "महीनों से वर्ष", "season": "शीत ऋतु", "signs": "वृषभ, कन्या, मकर"},
    },
}

ELEMENT_RELATIONSHIPS_I18N: dict[str, dict[str, dict[str, str]]] = {
    "en": {
        "Fire": {
            "Fire": "Intensifying — dynamic passion and rapid catalytic expansion.",
            "Air": "Complementary & Fueling — thoughts instantly ignite inspired action.",
            "Water": "Volatile / Steamy — emotional depth challenges impulsive will.",
            "Earth": "Grounding — stabilizes creative vision into tangible reality.",
            "Spirit": "Divine Spark — transcendent inspiration and soul realization.",
        },
        "Water": {
            "Water": "Deepening — profound emotional resonance and psychic attunement.",
            "Earth": "Fertile & Harmonious — feelings find safety, structure, and nurture.",
            "Air": "Misty — analytical intellect meets intuitive emotion.",
            "Fire": "Steam & Friction — inner tension demanding emotional maturity.",
            "Spirit": "Oceanic Oneness — deep mystical surrender and cosmic compassion.",
        },
        "Air": {
            "Air": "Hyper-intellectual — razor-sharp ideas, needs grounding in physical deed.",
            "Fire": "Dynamic Harmony — visionary ideals find explosive execution.",
            "Earth": "Contrasting — abstract strategy anchored by pragmatic facts.",
            "Water": "Diffusing — intellectual processing of emotional tides.",
            "Spirit": "Cosmic Illumination — mind tuning into divine universal truth.",
        },
        "Earth": {
            "Earth": "Solid & Enduring — immovable foundation, caution against stagnation.",
            "Water": "Flourishing & Nourishing — wealth and emotional growth take root.",
            "Fire": "Tempering — fiery passion is channeled into disciplined craft.",
            "Air": "Pragmatic balance — ideas are rigorously tested against reality.",
            "Spirit": "Sacred Incarnation — spirit materializing into righteous form.",
        },
        "Spirit": {
            "Fire": "Divine Illumination",
            "Water": "Mystic Oceanic Grace",
            "Air": "Transcendent Wisdom",
            "Earth": "Sacred Embodiment",
            "Spirit": "Pure Cosmic Transcendence",
        },
    },
    "bn": {
        "Fire": {
            "Fire": "তীব্র প্রদীপ্তি — প্রবল উদ্যম ও দ্রুত কর্মসফলতা।",
            "Air": "পরিপূরক ও সঞ্চারক — চিন্তা ও বুদ্ধি সরাসরি কর্মশক্তিকে প্রজ্বলিত করে।",
            "Water": "বাষ্প ও আবেগের ঘর্ষণ — আবেগ তাড়াহুড়োকে সংযত করার পরীক্ষা নেয়।",
            "Earth": "বাস্তব রূপদান — সৃজনশীল স্বপ্নকে দৃঢ় বাস্তবতায় প্রতিষ্ঠা করে।",
            "Spirit": "দৈব স্ফুলিঙ্গ — উচ্চতর আধ্যাত্মিক প্রেরণা ও আত্মজাগরণ।",
        },
        "Water": {
            "Water": "গভীর অনুরণন — প্রখর অন্তর্দৃষ্টি ও আবেগের স্বচ্ছ প্রবাহ।",
            "Earth": "উর্বর ও মঙ্গলময় — অনুভূতি সুরক্ষা, স্থায়িত্ব ও সমৃদ্ধির ভিত্তি পায়।",
            "Air": "চিন্তা ও অনুভূতির সংমিশ্রণ — যুক্তি ও মনের সূক্ষ্ম বোঝাপড়া জরুরি।",
            "Fire": "অন্তর্দ্বন্দ্ব — আবেগ ও ধৈর্য ধরে ভারসাম্য রক্ষা করা প্রয়োজন।",
            "Spirit": "সমুদ্রসম প্রশান্তি — দৈব সমর্পণ ও নির্মল করুণা।",
        },
        "Air": {
            "Air": "তীক্ষ্ণ বুদ্ধিমত্তা — প্রখর পরিকল্পনা, তবে বাস্তব পদক্ষেপে রূপান্তর প্রয়োজন।",
            "Fire": "গতিশীল সামঞ্জস্য — দূরদর্শী পরিকল্পনা দ্রুত সফল কর্মে পরিণত হয়।",
            "Earth": "বাস্তববাদী যাচাই — বিমূর্ত ধারণাকে বাস্তব তথ্যের সাথে মিলিয়ে নেওয়া।",
            "Water": "মানসিক প্রশমন — বুদ্ধি দিয়ে আবেগের ঢেউ সামলানোর প্রচেষ্টা।",
            "Spirit": "মহাজাগতিক প্রজ্ঞা — মহাবিশ্বের সত্যের সাথে মনের সংযোগ।",
        },
        "Earth": {
            "Earth": "অটল ও স্থায়ী — দৃঢ় অর্থনৈতিক ও বাস্তব ভিত্তি, একঘেয়েমি এড়িয়ে চলুন।",
            "Water": "ফলপ্রসূ ও পুষ্টিকর — সম্পদ, সম্পর্ক ও সৃজনশীলতার অবিচ্ছিন্ন বৃদ্ধি।",
            "Fire": "সংযত পরিশ্রম — প্রবল উৎসাহ সুশৃঙ্খল কর্মদক্ষতায় রূপ নেয়।",
            "Air": "বাস্তবিক ভারসাম্য — নতুন সিদ্ধান্ত বাস্তবতার নিরিখে পরীক্ষিত হয়।",
            "Spirit": "পবিত্র অবতরণ — উচ্চ আদর্শের বাস্তব জীবনে প্রতিফলন।",
        },
        "Spirit": {
            "Fire": "দৈব আলোকপ্রাপ্তি",
            "Water": "অতীন্দ্রিয় প্রশান্তি",
            "Air": "পরম প্রজ্ঞা",
            "Earth": "পুণ্য কর্মফল",
            "Spirit": "শুদ্ধ মহাজাগতিক চৈতন্য",
        },
    },
    "hi": {
        "Fire": {
            "Fire": "तीव्र ऊर्जा — प्रबल उत्साह और त्वरित कर्म विस्तार।",
            "Air": "पूरक व प्रेरक — विचार तुरंत प्रेरित कर्म को प्रज्वलित करते हैं।",
            "Water": "भाव-संघर्ष — भावनात्मक गहराई आवेगपूर्ण इच्छा को संतुलित करती है।",
            "Earth": "ठोस आधार — रचनात्मक दृष्टि को वास्तविक रूप में स्थिर करता है।",
            "Spirit": "दैवीय स्फुलिंग — उच्चतर आध्यात्मिक प्रेरणा और आत्मबोध।",
        },
        "Water": {
            "Water": "गहन संवेदन — प्रगाढ़ भावनात्मक जुड़ाव और अंतर्ज्ञान।",
            "Earth": "उर्वर व सामंजस्यपूर्ण — भावनाओं को सुरक्षा, स्थिरता और पोषण मिलता है।",
            "Air": "विचार व भाव मिलन — तार्किक बुद्धि और अंतर्ज्ञान का समन्वय।",
            "Fire": "आंतरिक द्वंद्व — भावनात्मक परिपक्वता और धैर्य की आवश्यकता।",
            "Spirit": "सागर सी शांति — आध्यात्मिक समर्पण और करुणा।",
        },
        "Air": {
            "Air": "प्रखर बुद्धि — तेज विचार, जिन्हें ठोस कर्म में उतारना आवश्यक है।",
            "Fire": "गतिशील तालमेल — दूरदर्शी विचार शीघ्र कार्यरूप में बदलते हैं।",
            "Earth": "यथार्थ परीक्षण — अमूर्त रणनीतियों को व्यावहारिक तथ्यों का सहारा।",
            "Water": "मानसिक स्पष्टता — भावनात्मक उतार-चढ़ाव को विवेक से संभालना।",
            "Spirit": "ब्रह्मांडीय प्रज्ञा — उच्च सत्य से मन का जुड़ना।",
        },
        "Earth": {
            "Earth": "सुदृढ़ व स्थायी — अडिग नींव, जड़ता से बचने की सावधानी रखें।",
            "Water": "फलदायी व पोषक — धन, संबंध और प्रगति की स्थिर जड़ें।",
            "Fire": "अनुशासित ऊर्जा — उत्साह को सधे हुए प्रयास में ढालना।",
            "Air": "व्यावहारिक संतुलन — विचारों का वास्तविकता की कसौटी पर खरा उतरना।",
            "Spirit": "पावन अभिव्यक्ति — उच्च आदर्शों का सांसारिक स्वरूप।",
        },
        "Spirit": {
            "Fire": "दिव्य प्रकाश",
            "Water": "गूढ़ आध्यात्मिक कृपा",
            "Air": "परम विवेक",
            "Earth": "सत्कर्म सिद्धि",
            "Spirit": "विशुद्ध ब्रह्मांडीय चेतना",
        },
    },
}


# ---------------------------------------------------------------------------
# 6. Multilingual Rashi & Vedic Graha Normalizer
# ---------------------------------------------------------------------------
SIGN_SYNONYMS: dict[str, tuple[str, ...]] = {
    "aries": ("aries", "mesh", "mesha", "মেষ", "मेष"),
    "taurus": ("taurus", "vrish", "vrishabha", "বৃষ", "বৃষভ", "वृष", "वृषभ"),
    "gemini": ("gemini", "mithun", "mithuna", "মিথুন", "मिथुन"),
    "cancer": ("cancer", "kark", "karkat", "কর্কট", "कर्क"),
    "leo": ("leo", "simha", "singha", "সিংহ", "सिंह"),
    "virgo": ("virgo", "kanya", "কন্যা", "কন্যারাশি", "कन्या"),
    "libra": ("libra", "tula", "তুলা", "तुला"),
    "scorpio": ("scorpio", "vrishchik", "বৃশ্চিক", "वृश्चिक"),
    "sagittarius": ("sagittarius", "dhanu", "dhanus", "ধনু", "धनु"),
    "capricorn": ("capricorn", "makar", "makara", "মকর", "मकर"),
    "aquarius": ("aquarius", "kumbh", "kumbha", "কুম্ভ", "कुंभ", "कुम्भ"),
    "pisces": ("pisces", "meen", "meena", "মীন", "मीन"),
}

GRAHA_SYNONYMS: dict[str, tuple[str, ...]] = {
    "surya": ("surya", "sun", "ravi", "সূর্য", "রবি", "सूर्य", "रवि"),
    "chandra": ("chandra", "moon", "soma", "চন্দ্র", "চাঁদ", "সোম", "चंद्र", "चन्द्र", "चंद्रमा", "सोम"),
    "mangal": ("mangal", "mars", "kuja", "bhauma", "মঙ্গল", "মংগল", "मंगल"),
    "budha": ("budha", "mercury", "budh", "বুধ", "बुध"),
    "guru": ("guru", "jupiter", "brihaspati", "বৃহস্পতি", "গুরু", "गुरु", "बृहस्पति"),
    "shukra": ("shukra", "venus", "শুক্র", "शुक्र"),
    "shani": ("shani", "saturn", "শনি", "शनि"),
    "rahu": ("rahu", "uranus", "north node", "রাহু", "রাগু", "राहु", "यूरेनस"),
    "ketu": ("ketu", "neptune", "pluto", "south node", "কেতু", "কেটু", "केतु"),
}


def normalize_moon_sign(raw: str | None) -> str | None:
    if not raw or not raw.strip():
        return None
    s = raw.strip().lower()
    for canon, aliases in SIGN_SYNONYMS.items():
        if any(a in s for a in aliases):
            return canon
    return s


def normalize_dasha_lord(raw: str | None) -> str | None:
    if not raw or not raw.strip():
        return None
    s = raw.strip().lower()
    for canon, aliases in GRAHA_SYNONYMS.items():
        if any(a in s for a in aliases):
            return canon
    return s


# ---------------------------------------------------------------------------
# 7. Multi-Card Spread Pattern & Weighted Scoring / Timing Engine
# ---------------------------------------------------------------------------
def detect_spread_patterns(drawn_cards: list[Any], lang: str) -> tuple[list[str], list[str]]:
    """Detect recurring PDF P38-P39 number/suit/court clusters across a spread."""
    patterns: list[str] = []
    personas: list[str] = []

    raw_nums = [int(d.card.number) for d in drawn_cards]
    suits = [d.card.suit for d in drawn_cards if d.card.suit]
    majors = [d for d in drawn_cards if d.card.arcana == "major"]
    courts = [d for d in drawn_cards if d.card.arcana == "minor" and 11 <= int(d.card.number) <= 14]

    for d in courts:
        n = int(d.card.number)
        if n in COURT_PERSONA_I18N:
            label = COURT_PERSONA_I18N[n].get(lang, COURT_PERSONA_I18N[n]["en"])
            personas.append(f"{d.position_title}: {label}")

    if len(drawn_cards) >= 3:
        if len(majors) >= max(2, (len(drawn_cards) + 1) // 2):
            patterns.append({
                "en": f"High Major Arcana Cluster ({len(majors)}/{len(drawn_cards)}): Non-negotiable karmic turning points and soul lessons govern this inquiry.",
                "bn": f"উচ্চ মেজর আর্খানা গুচ্ছ ({len(majors)}/{len(drawn_cards)}): অনিবার্য কার্মিক মোড় ও ভাগ্যনির্ধারিত পরিবর্তন এই প্রশ্নকে নিয়ন্ত্রণ করছে।",
                "hi": f"प्रबल मेजर आर्काना समूह ({len(majors)}/{len(drawn_cards)}): यह प्रश्न गहरे कार्मिक मोड़ और प्रारब्ध से संचालित है।",
            }.get(lang, ""))

        suit_counts = Counter(suits)
        for suit, cnt in suit_counts.items():
            if cnt >= 2 and (len(drawn_cards) <= 4 or cnt >= 3):
                suit_msg = {
                    "wands": {
                        "en": f"Dominant Wands ({cnt} cards · Fire): Intense drive, physical action, new job, property/house shift & rapid movement (PDF P41).",
                        "bn": f"প্রবল ওয়ান্ডস স্যুট ({cnt}টি কার্ড · অগ্নি): প্রচণ্ড কর্মচাঞ্চল্য, নতুন চাকরি/ব্যবসা বা নতুন বাড়ি-সংক্রান্ত দ্রুত অগ্রগতি (PDF P41)।",
                        "hi": f"प्रबल वांड्स सूट ({cnt} कार्ड · अग्नि): तीव्र कर्म, नई नौकरी, नए घर और त्वरित प्रगति के संकेत (PDF P41)।",
                    },
                    "cups": {
                        "en": f"Dominant Cups ({cnt} cards · Water): Emotional depth, healing, love bonds, family celebration & intuition.",
                        "bn": f"প্রবল কাপস স্যুট ({cnt}টি কার্ড · জল): গভীর আবেগ, প্রেম-সম্পর্ক, পারিবারিক আনন্দ ও অন্তর্দৃষ্টির প্রাধান্য।",
                        "hi": f"प्रबल कप्स सूट ({cnt} कार्ड · जल): भावनात्मक गहराई, प्रेम, पारिवारिक सुख और अंतर्ज्ञान की प्रधानता।",
                    },
                    "swords": {
                        "en": f"Dominant Swords ({cnt} cards · Air): Sharp mental analysis, contracts/legal clarity, truth-seeking & decisive communication.",
                        "bn": f"প্রবল সোর্ডস স্যুট ({cnt}টি কার্ড · বায়ু): তীক্ষ্ণ চিন্তা, আইনি/চুক্তিপত্র সংক্রান্ত সিদ্ধান্ত, স্পষ্ট কথা ও মানসিক মন্থন।",
                        "hi": f"प्रबल स्वॉर्ड्स सूट ({cnt} कार्ड · वायु): तार्किक निर्णय, कानूनी/अनुबंध स्पष्टता और वैचारिक मंथन।",
                    },
                    "pentacles": {
                        "en": f"Dominant Pentacles ({cnt} cards · Earth): Long-term wealth, stable property, health grounding & steady material harvest.",
                        "bn": f"প্রবল পেন্টাকলস স্যুট ({cnt}টি কার্ড · পৃথিবী): দীর্ঘমেয়াদি অর্থ, স্থায়ী সম্পত্তি, বাস্তব নিরাপত্তা ও ধৈর্যশীল সমৃদ্ধি।",
                        "hi": f"प्रबल पेंटाकल्स सूट ({cnt} कार्ड · पृथ्वी): दीर्घकालीन धन, संपत्ति, स्वास्थ्य और स्थायी भौतिक समृद्धि।",
                    },
                }.get(suit, {})
                if suit_msg:
                    patterns.append(suit_msg.get(lang, suit_msg["en"]))

        num_counts = Counter(raw_nums)
        for num_val, cnt in num_counts.items():
            if cnt >= 2 and 1 <= num_val <= 10:
                p_day = NUMBER_PLANET_DAY_P8.get(num_val if num_val <= 9 else 1, NUMBER_PLANET_DAY_P8[1])
                core = p_day.get(lang, p_day["en"])["core"]
                patterns.append({
                    "en": f"Repeated Number {num_val} ({cnt}x): Amplified theme of {core}.",
                    "bn": f"পুনরাবৃত্ত সংখ্যা {num_val} ({cnt} বার): '{core}' শক্তি বহুগুণে সক্রিয় হয়েছে।",
                    "hi": f"अंक {num_val} की पुनरावृत्ति ({cnt} बार): '{core}' ऊर्जा कई गुना सक्रिय हुई है।",
                }.get(lang, ""))

        if len(courts) >= 2:
            patterns.append({
                "en": f"Multiple Court Cards ({len(courts)}): Key people and external personalities (ages/roles) strongly shape this outcome (PDF P38).",
                "bn": f"একাধিক কোর্ট কার্ড ({len(courts)}টি): বাস্তব জীবনের নির্দিষ্ট বয়স ও স্বভাবের মানুষজন এই পরিস্থিতির ফলাফলে মূল ভূমিকা রাখবে।",
                "hi": f"एकाधिक कोर्ट कार्ड ({len(courts)}): वास्तविक जीवन के विशिष्ट व्यक्तियों का प्रभाव इस परिणाम को आकार देगा।",
            }.get(lang, ""))

    return [p for p in patterns if p], personas


def compute_spread_verdict_and_timing(
    drawn_cards: list[Any],
    lang: str,
    aligned_moon: bool,
    aligned_dasha: bool,
) -> tuple[str, str, int, str, str, dict[str, Any]]:
    """Compute balanced favorable_score, Yes/No verdict & weighted P57 timing across ALL drawn cards."""
    n = len(drawn_cards)
    weighted_sum = 0.0
    total_pos_weight = 0.0
    speed_scores: list[float] = []
    season_weights: dict[str, float] = {}

    speed_rank_map = {
        "Instant / Sudden": 1.0,
        "Lightning-Fast / Sudden": 1.0,
        "Hours to Days": 1.3,
        "Immediate Choice": 1.5,
        "Rapid / Mental": 1.6,
        "Rapid Once Directed": 1.8,
        "Days to Weeks": 2.2,
        "Lunar Cycle (28 Days) / Intuitive": 2.5,
        "Weeks to Months": 3.0,
        "Measured / Institutional": 3.2,
        "Measured / Legal Timing": 3.2,
        "Patient / Contemplative": 3.4,
        "Gestational / Steady": 3.5,
        "Gradual Alchemy": 3.6,
        "Months to Years": 4.0,
        "Enduring / Steady": 4.0,
        "Suspended / Surrender": 3.8,
        "Fluctuating / Tidal": 3.0,
        "Entangled / Chronic": 4.0,
    }

    for i, d in enumerate(drawn_cards):
        pos_w = 1.0
        if i == n - 1 and n > 1:
            pos_w = 1.6  # Outcome position weighs more
        if d.card.arcana == "major":
            pos_w *= 1.15

        _, pol = resolve_card_yes_no(d.card.model_dump(), d.orientation)
        # Reversed reduces favorable score slightly more than upright MAYBE, upright YES = +1
        card_contrib = float(pol)
        if d.orientation == "upright" and pol == 1:
            card_contrib = 1.0
        elif d.orientation == "reversed" and pol == -1:
            card_contrib = -0.85

        weighted_sum += card_contrib * pos_w
        total_pos_weight += pos_w

        sp = d.card.timing_speed or "Days to Weeks"
        speed_scores.append(speed_rank_map.get(sp, 2.5))
        seas = d.card.timing_season or "Spring"
        season_weights[seas] = season_weights.get(seas, 0.0) + pos_w

    norm = (weighted_sum / total_pos_weight) if total_pos_weight > 0 else 0.0  # -1.0 .. +1.0
    score = int(round(52 + norm * 38))
    if aligned_moon:
        score += 3
    if aligned_dasha:
        score += 3
    score = max(14, min(96, score))

    last_card = drawn_cards[-1].card
    last_orient = drawn_cards[-1].orientation
    _, last_pol = resolve_card_yes_no(last_card.model_dump(), last_orient)

    # Determine overall verdict harmoniously from spread score + outcome card
    if score >= 66 and last_pol >= 0:
        verdict_tier = "YES"
    elif score <= 42 or (last_pol == -1 and score < 55):
        verdict_tier = "NO"
    else:
        verdict_tier = "MAYBE"

    # Weighted timing window
    avg_sp = sum(speed_scores) / len(speed_scores) if speed_scores else 2.5
    if n == 1:
        agg_speed_en = last_card.timing_speed or "Days to Weeks"
    elif avg_sp <= 1.7:
        agg_speed_en = "Hours to Days (Rapid)"
    elif avg_sp <= 2.6:
        agg_speed_en = "Days to Weeks"
    elif avg_sp <= 3.4:
        agg_speed_en = "Weeks to Months"
    else:
        agg_speed_en = "Months to Years (Steady)"

    dom_season_en = max(season_weights, key=lambda k: season_weights[k]) if season_weights else (last_card.timing_season or "Spring")
    window_en = last_card.timing_window or "Upcoming Solar Cycle"

    speed_i18n = {
        "bn": {
            "Hours to Days": "ঘণ্টা থেকে কয়েক দিন",
            "Hours to Days (Rapid)": "ঘণ্টা থেকে কয়েক দিন (দ্রুত)",
            "Days to Weeks": "কয়েক দিন থেকে সপ্তাহ",
            "Weeks to Months": "কয়েক সপ্তাহ থেকে মাস",
            "Months to Years": "কয়েক মাস থেকে বছর",
            "Months to Years (Steady)": "কয়েক মাস থেকে বছর (স্থায়ী)",
            "Instant / Sudden": "অবিলম্বে / আকস্মিক",
            "Lightning-Fast / Sudden": "বিদ্যুৎ-গতিতে / আকস্মিক",
            "Lunar Cycle (28 Days) / Intuitive": "এক চন্দ্র মাস (২৮ দিন)",
            "Immediate Choice": "তাৎক্ষণিক সিদ্ধান্ত",
        },
        "hi": {
            "Hours to Days": "घंटों से कुछ दिन",
            "Hours to Days (Rapid)": "घंटों से कुछ दिन (त्वरित)",
            "Days to Weeks": "दिनों से कुछ सप्ताह",
            "Weeks to Months": "सप्ताह से कुछ महीने",
            "Months to Years": "महीनों से वर्ष",
            "Months to Years (Steady)": "महीनों से वर्ष (स्थायी)",
            "Instant / Sudden": "तत्काल / आकस्मिक",
            "Lightning-Fast / Sudden": "बिजली की गति से / अचानक",
            "Lunar Cycle (28 Days) / Intuitive": "एक चंद्र मास (28 दिन)",
            "Immediate Choice": "तत्काल निर्णय",
        },
    }
    season_i18n = {
        "bn": {
            "Summer": "গ্রীষ্মকাল",
            "Spring": "বসন্তকাল",
            "Autumn": "শরৎকাল",
            "Winter": "শীতকাল",
            "Late Winter / Spring": "শেষ শীত / বসন্ত",
            "Summer & Autumn": "গ্রীষ্ম ও শরৎ",
            "Spring & Autumn": "বসন্ত ও শরৎ",
        },
        "hi": {
            "Summer": "ग्रीष्म ऋतु",
            "Spring": "वसंत ऋतु",
            "Autumn": "शरद ऋतु",
            "Winter": "शीत ऋतु",
            "Late Winter / Spring": "शिशिर / वसंत",
            "Summer & Autumn": "ग्रीष्म व शरद",
            "Spring & Autumn": "वसंत व शरद",
        },
    }

    disp_speed = speed_i18n.get(lang, {}).get(agg_speed_en, agg_speed_en)
    disp_season = season_i18n.get(lang, {}).get(dom_season_en, dom_season_en)

    # Number->Planet fallback check (PDF P8) + Lead Graha Day/Color
    lead_graha = drawn_cards[0].card.vedic_graha
    num_root = _extract_root_number(drawn_cards[0].card.model_dump())
    p8_info = NUMBER_PLANET_DAY_P8.get(num_root, NUMBER_PLANET_DAY_P8[1]).get(lang, NUMBER_PLANET_DAY_P8[1]["en"])

    graha_colors = {
        "bn": {
            "Surya": ("রবিবার", "সোনালী / প্রদীপ্ত লাল"),
            "Chandra": ("সোমবার", "দুধসাদা / রূপালী"),
            "Mangal": ("মঙ্গলবার", "উজ্জ্বল রক্তিম / প্রবাল"),
            "Budha": ("বুধবার", "পান্না সবুজ"),
            "Guru": ("বৃহস্পতিবার", "উজ্জ্বল হলুদ / কাঁচা সোনা"),
            "Shukra": ("শুক্রবার", "সিল্ক হোয়াইট / হালকা গোলাপী"),
            "Shani": ("শনিবার", "গাঢ় নীল / আসমানি"),
            "Rahu": ("শনিবার", "ধূসর / গাঢ় বাদামী"),
            "Ketu": ("মঙ্গলবার", "বহুবর্ণ / গৈরিক"),
        },
        "hi": {
            "Surya": ("रविवार", "सुनहरा / लाल"),
            "Chandra": ("सोमवार", "सफेद / चांदी"),
            "Mangal": ("मंगलवार", "लाल / मूंगा"),
            "Budha": ("बुधवार", "पन्ना हरा"),
            "Guru": ("गुरुवार", "पीला / सुनहरा"),
            "Shukra": ("शुक्रवार", "चमकीला सफेद / गुलाबी"),
            "Shani": ("शनिवार", "गहरा नीला / काला"),
            "Rahu": ("शनिवार", "धूम्र वर्ण"),
            "Ketu": ("मंगलवार", "चितकबरा / पीला"),
        },
        "en": {
            "Surya": ("Sunday", "Golden Yellow / Sunburst Orange"),
            "Chandra": ("Monday", "Pearl White / Lunar Silver"),
            "Mangal": ("Tuesday", "Crimson Red / Coral"),
            "Budha": ("Wednesday", "Emerald Green"),
            "Guru": ("Thursday", "Royal Yellow / Radiant Gold"),
            "Shukra": ("Friday", "Diamond White / Rose Pink"),
            "Shani": ("Saturday", "Sapphire Navy / Charcoal"),
            "Rahu": ("Saturday", "Smoky Topaz / Slate"),
            "Ketu": ("Tuesday", "Ochre / Variegated Gold"),
        },
    }
    day, color = graha_colors.get(lang, graha_colors["en"]).get(
        lead_graha, (p8_info["day"], "Royal Gold" if lang == "en" else "সোনালী হলুদ" if lang == "bn" else "पीला सुनहरा")
    )

    if lang == "bn":
        timeframe = f"গতি: {disp_speed} | ঋতু: {disp_season} | কাল: {window_en}"
        if verdict_tier == "NO":
            verdict = f"সতর্কতা / না — বাধা অতিক্রম প্রয়োজন ({score}% অনুকূল)"
        elif verdict_tier == "MAYBE":
            verdict = f"শর্তসাপেক্ষ / অপেক্ষা ও কৌশল — ({score}% অনুকূল)"
        else:
            verdict = f"অত্যন্ত শুভ ও অনুকূল (হ্যাঁ) — ({score}% সামঞ্জস্য)"
    elif lang == "hi":
        timeframe = f"गति: {disp_speed} | ऋतु: {disp_season} | काल: {window_en}"
        if verdict_tier == "NO":
            verdict = f"सावधानी / नहीं — धैर्य व सुधार आवश्यक ({score}% अनुकूल)"
        elif verdict_tier == "MAYBE":
            verdict = f"संभावित / शर्त सहित — सोच-विचार करें ({score}% अनुकूल)"
        else:
            verdict = f"अत्यंत शुभ व सकारात्मक (हाँ) — ({score}% सामंजस्य)"
    else:
        timeframe = f"{disp_speed} | Season: {disp_season} | Window: {window_en}"
        if verdict_tier == "NO":
            verdict = f"Caution / NO — Obstacle Clearing Needed ({score}% Alignment)"
        elif verdict_tier == "MAYBE":
            verdict = f"Conditional / MAYBE — Strategic Choice ({score}% Alignment)"
        else:
            verdict = f"Strongly Favorable / YES ({score}% Alignment)"

    timing_breakdown = {
        "speed": disp_speed,
        "season": disp_season,
        "window": window_en,
        "verdict_card": last_card.name,
        "orientation": last_orient,
        "card_yes_no": verdict_tier,
        "number_planet_day": f"{p8_info['planet']} ({p8_info['day']})",
    }
    return timeframe, verdict, score, day, color, timing_breakdown
