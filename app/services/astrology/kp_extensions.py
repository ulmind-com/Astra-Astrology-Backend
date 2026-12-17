"""Extended KP Astrology Canon Modules implementing client resources completely.

Covers all remaining teachings from:
- Rahul Kaushik: KP Astrology - The Hidden Secrets (72 pp)
  * 3-Tier Planet Script (Source -> Star Lord -> Sub Lord) + Untenanted CSL & Horary Retrograde Rejection (P53-55)
  * Natural Karaka Linkage Verification (Rule 4, P54)
  * 5-Tier Ruling Planets Hierarchy & Nodes Inclusion (P56)
  * Ruling Planets Sun (Month) & Moon (Day) Transit Pinpointer (P58-60)
  * Dasha Pravesh Paddhati on Antardasha Entry Signs (P61-65)
  * Ch. 9 Problem-Specific 43-Day Remedies + 9 Planetary Gayatri Mantras (P66-71)
- KP Astrology Basics and Rules (P9-15):
  * 24 Comprehensive Life/Horary House-Grouping Query Evaluators
  * Relative House Rotation (Spouse 7th, Progeny 5th, Father 9th, Career 10th)
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.services.astrology.ephemeris import swe
from app.services.astrology.gochar import SIGNS_BN as SIGN_BN
from app.services.astrology.gochar import SIGNS_EN as SIGN_EN
from app.services.astrology.gochar import SIGNS_HI as SIGN_HI
from app.services.astrology.rashi_rules import NAKSHATRAS_DATA, RASHIS_DATA

PLANET_LOC: dict[str, tuple[str, str, str]] = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "गुरु"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
}

PLANET_PID: dict[str, int] = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
    "Rahu": swe.TRUE_NODE,
}

AYANAMSA_SWE_MAP: dict[str, tuple[int, str]] = {
    "lahiri": (swe.SIDM_LAHIRI, "Lahiri (Chitra Paksha)"),
    "bv_raman": (swe.SIDM_RAMAN, "B.V. Raman"),
    "raman": (swe.SIDM_RAMAN, "B.V. Raman"),
    "kp_new": (getattr(swe, "SIDM_KRISHNAMURTI_VP291", swe.SIDM_KRISHNAMURTI), "KP New Ayanamsa (VP291)"),
    "kp_vp291": (getattr(swe, "SIDM_KRISHNAMURTI_VP291", swe.SIDM_KRISHNAMURTI), "KP New Ayanamsa (VP291)"),
    "yukteshwar": (getattr(swe, "SIDM_YUKTESHWAR", swe.SIDM_KRISHNAMURTI), "Sri Yukteshwar"),
    "suryasiddhanta": (getattr(swe, "SIDM_SURYASIDDHANTA", swe.SIDM_KRISHNAMURTI), "Surya Siddhanta"),
    "true_pushya": (getattr(swe, "SIDM_TRUE_PUSHYA", swe.SIDM_KRISHNAMURTI), "True Pushya"),
    "krishnamurti": (swe.SIDM_KRISHNAMURTI, "Krishnamurti (KP Original)"),
}

PLANET_GAYATRI_9: list[dict[str, str]] = [
    {
        "planet": "Sun",
        "mantra_en": "Om Asva Dhvajaya Vidmahe, Pasha Hastaya Dhimahi, Tanno Suryah Prachodayat.",
        "mantra_bn": "ওঁ অশ্বধ্বজায় বিদ্মহে পাশহস্তায় ধীমহি তন্নঃ সূর্যঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ अश्वध्वजाय विद्महे पाशहस्ताय धीमहि तन्नः सूर्यः प्रचोदयात्॥",
    },
    {
        "planet": "Moon",
        "mantra_en": "Om Nisa Karaya Vidmahe, Kalanathaya Dhimahi, Tanno Somah Prachodayat.",
        "mantra_bn": "ওঁ নিশাকরায় বিদ্মহে কলানাথায় ধীমহি তন্নঃ সোমঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ निशाकराय विद्महे कलानाथाय धीमहि तन्नः सोमः प्रचोदयात्॥",
    },
    {
        "planet": "Mars",
        "mantra_en": "Om Angarkaya Vidmahe, Bhoomi Palaya Dhimahi, Tanno Kujah Prachodayat.",
        "mantra_bn": "ওঁ অঙ্গারকায় বিদ্মহে ভূমিপালায় ধীমহি তন্নঃ কুজঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ अङ्गारकाय विद्महे भूमिपालाय धीमहि तन्नः कुजः प्रचोदयात्॥",
    },
    {
        "planet": "Mercury",
        "mantra_en": "Om Budha Grahaya Vidmahe, Indu Putraya Dhimahi, Tanno Saumyah Prachodayat.",
        "mantra_bn": "ওঁ বুধগ্রহায় বিদ্মহে ইন্দুপুত্রায় ধীমহি তন্নঃ সৌম্যঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ बुधग्रहाय विद्महे इन्दुपुत्राय धीमहि तन्नः सौम्यः प्रचोदयात्॥",
    },
    {
        "planet": "Jupiter",
        "mantra_en": "Om Vrishabhadhvajaya Vidmahe, Kruni Hastaya Dhimahi, Tanno Guruh Prachodayat.",
        "mantra_bn": "ওঁ বৃষভধ্বজায় বিদ্মহে কৃণিহস্তায় ধীমহি তন্নো গুরুঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ वृषभध्वजाय विद्महे कृणिहस्ताय धीमहि तन्नो गुरुः प्रचोदयात्॥",
    },
    {
        "planet": "Venus",
        "mantra_en": "Om Asva Dhvajaya Vidmahe, Dhanur Hastaya Dhimahi, Tanno Shukrah Prachodayat.",
        "mantra_bn": "ওঁ অশ্বধ্বজায় বিদ্মহে ধনুর্হস্তায় ধীমহি তন্নঃ শুক্রঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ अश्वध्वजाय विद्महे धनुर्हस्ताय धीमहि तन्नः शुक्रः प्रचोदयात्॥",
    },
    {
        "planet": "Saturn",
        "mantra_en": "Om Kakadhvajaya Vidmahe, Khadga Hastaya Dhimahi, Tanno Mandah Prachodayat.",
        "mantra_bn": "ওঁ কাকধ্বজায় বিদ্মহে খড়্গহস্তায় ধীমহি তন্নো মন্দঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ काकध्वजाय विद्महे खड्गहस्ताय धीमहि तन्नो मन्दः प्रचोदयात्॥",
    },
    {
        "planet": "Rahu",
        "mantra_en": "Om Sookadantaya Vidmahe, Ugraroopaya Dhimahi, Tanno Rahuh Prachodayat.",
        "mantra_bn": "ওঁ সূকদন্তায় বিদ্মহে উগ্ররূপায় ধীমহি তন্নো রাহুঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ सूकदन्ताय विद्महे उग्ररूपाय धीमहि तन्नो राहुः प्रचोदयात्॥",
    },
    {
        "planet": "Ketu",
        "mantra_en": "Om Chitravarnaya Vidmahe, Sarpamoortaye Dhimahi, Tanno Ketuh Prachodayat.",
        "mantra_bn": "ওঁ চিত্রবর্ণায় বিদ্মহে সর্পমূর্তয়ে ধীমহি তন্নঃ কেতুঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ चित्रवर्णाय विद्महे सर्पमूर्तये धीमहि तन्नो केतुः प्रचोदयात्॥",
    },
]

SPECIAL_KP_PROTOCOLS: list[dict[str, tuple[str, str, str]]] = [
    {
        "key": ("priority", "Priority Rule (Mercury & Rahu)", "সর্বপ্রথম বুধ ও রাহু প্রতিকার", "प्रथम नियम (बुध व राहु)"),
        "desc": (
            "Per KP Ch. 9 (P70): In acute/multi-front hurdles, pacify Mercury (intellect/contracts) and Rahu (confusion/obstacles) first, then treat active MAP (Dasha/Antardasha) lords.",
            "কেপি অধ্যায় ৯ (পৃষ্ঠা ৭০): জটিল সমস্যার ক্ষেত্রে সর্বপ্রথম বুধ (সিদ্ধান্ত/চুক্তি) ও রাহু (বাধা/বিভ্রান্তি) শান্ত করে তারপর চলমান দশা অধিপতির প্রতিকার করুন।",
            "केपी अध्याय 9 (पृष्ठ 70): अत्यंत कठिन परिस्थिति में सर्वप्रथम बुध व राहु का उपाय करें, फिर सक्रिय दशा स्वामी का उपचार करें।",
        ),
    },
    {
        "key": ("litigation", "Litigation & Court Cases", "মামলা-মোকদ্দমা ও আইনি জট", "मुकदमा व कानूनी विवाद"),
        "desc": (
            "Take 4 dry coconuts, 4 kg lead pieces and 10 kg barley; combine and float in running water to neutralize 6th/8th/12th litigation obstacles.",
            "আইনি ঝামেলা বা মামলা প্রশমনে ৪টি শুকনো নারকেল, ৪ কেজি সীসা ও ১০ কেজি যব একসাথে প্রবাহিত জলে বিসর্জন দিন (৪৩ দিনের বিধি অনুযায়ী)।",
            "कानूनी विवाद शांति हेतु 4 सूखे नारियल, 4 किलो सीसा व 10 किलो जौ मिलाकर बहते जल में प्रवाहित करें।",
        ),
    },
    {
        "key": ("police", "Police / Official Notice Relief", "পুলিশি বা প্রশাসনিক ঝামেলা", "पुलिस / सरकारी विवाद"),
        "desc": (
            "Fill a clean tin container with green fennel seeds (saunf), close the lid firmly and keep inside your kitchen.",
            "প্রশাসনিক ঝামেলা বা বারবার কেসের চাপ কমাতে একটি টিনের কৌটায় সবুজ মৌরি ভরে ঢাকনা দিয়ে রান্নাঘরে রাখুন।",
            "पुलिस या सरकारी परेशानी से बचाव हेतु एक टिन के डिब्बे में हरी सौंफ भरकर ढक्कन बंद कर रसोई में रखें।",
        ),
    },
    {
        "key": ("finance", "Continuous Financial Drain", "ধারাবাহিক আর্থিক সংকট", "निरंतर आर्थिक संकट"),
        "desc": (
            "Keep pure raw Basmati rice in a pure silver pot inside your kitchen to stabilize 2nd/11th wealth flow.",
            "টানা আর্থিক টানাপোড়েন কাটাতে খাঁটি রূপার পাত্রে বাসমতি চাল ভরে রান্নাঘরে সংরক্ষণ করুন।",
            "लगातार आर्थिक तनाव दूर करने हेतु शुद्ध चांदी के बर्तन में बासमती चावल भरकर रसोई में रखें।",
        ),
    },
    {
        "key": ("icu", "Critical Health / Hospitalization", "গুরুতর অসুস্থতা / ICU সুরক্ষা", "गंभीर स्वास्थ्य / आईसीयू"),
        "desc": (
            "Take barley equal to the patient's body weight, mix with milk equal to one-fourth of that barley weight, and immerse in flowing water.",
            "গুরুতর রোগ বা হাসপাতালে ভর্তির ক্ষেত্রে রোগীর ওজনের সমান যব নিয়ে তার এক-চতুর্থাংশ দুধ মিশিয়ে প্রবাহিত জলে বিসর্জন দিন।",
            "गंभीर बीमारी या अस्पताल की स्थिति में रोगी के भार के बराबर जौ में 1/4 भाग दूध मिलाकर बहते जल में प्रवाहित करें।",
        ),
    },
]


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def _pl(name: str, lang: str) -> str:
    row = PLANET_LOC.get(name)
    return _pick(lang, *row) if row else name


def _sign_name(idx_0_11: int, lang: str) -> str:
    i = idx_0_11 % 12
    return {"bn": SIGN_BN[i], "hi": SIGN_HI[i]}.get(lang, SIGN_EN[i])


def _nak_name_and_lord(lon_deg: float) -> tuple[str, str]:
    idx = int((lon_deg % 360.0) / (360.0 / 27.0)) % 27
    n = NAKSHATRAS_DATA[idx]
    return n["name"], n["lord"]


def _build_planet_scripts(
    planets: list[Any],
    sig_map: dict[str, Any],
    node_agents_fn: Any,
    lang: str,
) -> list[dict[str, Any]]:
    """Rule 1 (P53): Planet [Source] -> Star Lord [Results] -> Sub Lord [Final Approval/Quality]."""
    p_map = {p.name: p for p in planets}
    scripts: list[dict[str, Any]] = []
    for p in planets:
        ps = sig_map.get(p.name)
        all_h = list(getattr(ps, "all_signified_houses", []) or [])
        star_l = p.star_lord
        sub_l = p.sub_lord
        star_ps = sig_map.get(star_l)
        sub_ps = sig_map.get(sub_l)
        star_h = sorted({int(h) for h in (*(getattr(star_ps, "level_b", []) or []), *(getattr(star_ps, "level_d", []) or []))}) if star_ps else []
        sub_h = list(getattr(sub_ps, "all_signified_houses", []) or []) if sub_ps else []

        sub_pos = len(set(sub_h) & {1, 2, 5, 6, 9, 10, 11})
        sub_neg = len(set(sub_h) & {8, 12})
        if sub_pos > sub_neg:
            quality = _pick(lang, "Approves / Favorable", "অনুমোদন দেয় / শুভ", "स्वीकृति / शुभ")
            tone = "positive"
        elif sub_neg > sub_pos:
            quality = _pick(lang, "Restrictive / 8-12 Guard", "বাধা দেয় (৮/১২ সতর্কতা)", "अवरोधक (8/12 सावधानी)")
            tone = "caution"
        else:
            quality = _pick(lang, "Mixed / Conditional", "মিশ্র / শর্তসাপেক্ষ", "मिश्रित / सशर्त")
            tone = "neutral"

        agents = node_agents_fn(p, planets) if p.name in ("Rahu", "Ketu") else []
        scripts.append(
            {
                "planet": _pl(p.name, lang),
                "planet_key": p.name,
                "bhav_house": p.bhav_house,
                "rashi_house": p.rashi_house,
                "star_lord": _pl(star_l, lang),
                "star_houses": star_h,
                "sub_lord": _pl(sub_l, lang),
                "sub_houses": sub_h,
                "sub_quality": quality,
                "tone": tone,
                "all_houses": all_h,
                "is_untenanted": bool(getattr(p, "is_untenanted", False)),
                "is_retrograde": bool(getattr(p, "is_retrograde", False)) and p.name not in ("Rahu", "Ketu"),
                "star_lord_retrograde": bool(getattr(p_map.get(star_l), "is_retrograde", False)) and star_l not in ("Rahu", "Ketu"),
                "node_agents": [_pl(a, lang) for a in agents],
            }
        )
    return scripts


def _build_comprehensive_queries(
    *,
    cusps: list[Any],
    planets: list[Any],
    sig_map: dict[str, Any],
    badhaka_house: int,
    is_horary: bool,
    lang: str,
) -> list[dict[str, Any]]:
    """24 Client Book (KP Basics P9-15 & Hidden Secrets P54-55) Queries."""
    p_map = {p.name: p for p in planets}

    def houses_of(pl: str) -> list[int]:
        ps = sig_map.get(pl)
        return list(getattr(ps, "all_signified_houses", []) or []) if ps else []

    specs = [
        ("job_steady", "Employment & Steady Career", "চাকরি ও স্থায়ী কর্মসংস্থান", "नौकरी एवं स्थायी करियर", 10, [2, 6, 10, 11], [5, 8, 12], "Saturn"),
        ("job_promotion", "Promotion & Rank Elevation", "চাকরিতে পদোন্নতি", "नौकरी में पदोन्नति", 10, [2, 6, 10, 11], [8, 12], "Sun"),
        ("job_transfer", "Job Change / Transfer", "চাকরি পরিবর্তন বা বদলি", "नौकरी परिवर्तन / स्थानांतरण", 3, [3, 10, 11], [4], "Mercury"),
        ("business", "Business & Commercial Profit", "ব্যবসা ও বাণিজ্যিক লাভ", "व्यापार एवं लाभ", 7, [2, 7, 10, 11], [5, 8, 12], "Mercury"),
        ("bank_loan", "Getting Bank Loan / Debt Recovery", "ব্যাংক লোন বা ঋণ প্রাপ্তি", "ऋण प्राप्ति / वसूली", 6, [2, 6, 11], [5, 8, 12], "Jupiter"),
        ("marriage", "Marriage & Partner Union", "বিবাহ ও জীবনসঙ্গী প্রাপ্তি", "विवाह एवं जीवनसाथी", 7, [2, 7, 11], [1, 6, 10, 12], "Venus"),
        ("love_marriage", "Love Marriage Culmination", "প্রেম বিবাহের সাফল্য", "प्रेम विवाह योग", 5, [5, 7, 11], [4, 6, 12], "Venus"),
        ("second_marriage", "Second Marriage Promise", "দ্বিতীয় বিবাহ যোগ", "द्वितीय विवाह योग", 9, [2, 7, 9, 11], [1, 6, 10, 12], "Venus"),
        ("divorce_guard", "Marital Harmony vs Separation Risk", "দাম্পত্য স্থায়িত্ব বনাম বিচ্ছেদ", "दांपत्य स्थिरता व अलगाव", 7, [2, 7, 11], [1, 6, 8, 10, 12], "Venus"),
        ("litigation", "Winning Court Case / Competition", "মামলা জয় ও প্রতিযোগিতা", "मुकदमा व प्रतियोगिता विजय", 6, [1, 6, 11], [4, 12], "Mars"),
        ("childbirth", "Childbirth & Progeny", "সন্তান লাভ ও প্রজনন", "संतान सुख", 5, [2, 5, 11], [1, 4, 10], "Jupiter"),
        ("speculation", "Speculation & Sudden Gains", "শেয়ার/ফটকা বা আকস্মিক লাভ", "सट्टा / आकस्मिक लाभ", 5, [2, 6, 11], [5, 8, 12], "Rahu"),
        ("property_buy", "Buying Land / House / Vehicle", "বাড়ি, জমি বা গাড়ি ক্রয়", "संपत्ति / वाहन क्रय", 4, [4, 11, 12], [3, 5, 8], "Mars"),
        ("property_sell", "Selling Property / Assets", "সম্পত্তি বা জমি বিক্রি", "संपत्ति बिक्री", 4, [3, 5, 10], [4, 11], "Mars"),
        ("tenant", "Getting a Good Tenant / Rental", "ভালো ভাড়াটিয়া ও ভাড়া আয়", "किरायेदार प्राप्ति", 6, [4, 6, 11], [3, 12], "Saturn"),
        ("higher_edu", "Higher Education & Scholarship", "উচ্চশিক্ষা ও স্কলারশিপ", "उच्च शिक्षा व छात्रवृत्ति", 9, [4, 9, 11], [3, 8], "Jupiter"),
        ("edu_engineering", "Engineering / Technical Stream", "ইঞ্জিনিয়ারিং ও প্রযুক্তি শিক্ষা", "इंजीनियरिंग / तकनीकी शिक्षा", 4, [4, 10, 11], [3, 8], "Mars"),
        ("edu_medical", "Medical / Healthcare Study", "মেডিকেল বা চিকিৎসা বিদ্যা", "चिकित्सा / मेडिकल शिक्षा", 4, [4, 6, 11], [3, 8], "Sun"),
        ("edu_law", "Law / Judiciary & Finance", "আইন (Law) বা বিচার বিভাগীয় শিক্ষা", "विधि / कानून शिक्षा", 4, [4, 6, 9], [3, 8], "Jupiter"),
        ("edu_arts", "Fine Arts, Media & Design", "চারুকলা, মিডিয়া ও ডিজাইন", "ललित कला व मीडिया", 4, [4, 5, 11], [3, 8], "Venus"),
        ("foreign_pr", "Foreign Travel, Visa & PR", "বিদেশ যাত্রা, ভিসা ও স্থায়ী বসবাস", "विदेश यात्रा, वीजा व प्रवास", 12, [3, 9, 12], [4, 11], "Rahu"),
        ("health_cure", "Good Health & Disease Recovery", "রোগমুক্তি ও সুস্বাস্থ্য", "स्वास्थ्य लाभ व रोगमुक्ति", 1, [1, 5, 11], [6, 8, 12, badhaka_house], "Sun"),
        ("inheritance", "Inheritance & Legacy Receipts", "উত্তরাধিকার বা পৈতৃক সম্পদ", "पैतृक संपत्ति व विरासत", 8, [2, 6, 8, 11], [5, 12], "Saturn"),
        ("lost_recovery", "Recovery of Lost Items / Money", "হারানো জিনিস বা পাওনা টাকা ফেরা", "खोई वस्तु / रुका धन वापसी", 2, [2, 6, 11], [8, 12], "Mercury"),
    ]

    out: list[dict[str, Any]] = []
    for key, t_en, t_bn, t_hi, cusp_n, fav, neg, karaka in specs:
        cusp_obj = cusps[cusp_n - 1]
        csl = cusp_obj.sub_lord
        csl_p = p_map.get(csl)
        csl_star = csl_p.star_lord if csl_p else ""
        csl_sub = csl_p.sub_lord if csl_p else ""

        csl_retro = bool(getattr(csl_p, "is_retrograde", False)) and csl not in ("Rahu", "Ketu")
        star_p = p_map.get(csl_star) if csl_star else None
        star_retro = bool(getattr(star_p, "is_retrograde", False)) and csl_star not in ("Rahu", "Ketu")
        untenanted_csl = bool(getattr(csl_p, "is_untenanted", False))

        combined_h = sorted(set(houses_of(csl)) | set(houses_of(csl_star)) | set(houses_of(csl_sub)))
        fav_hits = [h for h in fav if h in combined_h]
        neg_hits = [h for h in neg if h in combined_h]

        karaka_h = set(houses_of(karaka))
        karaka_linked = (karaka == csl_star) or (karaka == csl) or bool(set(houses_of(csl_star)) & set(fav) & karaka_h)

        # Apply Horary Strict Rules P54 & Untenanted CSL P55
        if is_horary and star_retro:
            status = _pick(lang, "Strict Denial (Horary Star Retro)", "হোরারি অস্বীকার (CSL নক্ষত্র বক্রী)", "होरारी अस्वीकृति (CSL नक्षत्र वक्री)")
            tone = "caution"
        elif is_horary and csl_retro:
            status = _pick(lang, "On Hold Until CSL Direct", "CSL মার্গী হওয়া পর্যন্ত স্থগিত", "CSL मार्गी होने तक प्रतीक्षा")
            tone = "neutral"
        elif len(fav_hits) >= 2 and (len(fav_hits) > len(neg_hits) or untenanted_csl):
            status = _pick(lang, "Promised (Yes)", "শাস্ত্রসম্মত প্রতিশ্রুত (হ্যাঁ)", "पूर्ण वचन (हाँ)")
            tone = "positive"
        elif fav_hits:
            status = _pick(lang, "Conditional / Effort", "শর্তসাপেক্ষ / প্রচেষ্টা", "सशर्त / प्रयास से")
            tone = "neutral"
        else:
            status = _pick(lang, "Weak / Denied", "দুর্বল বা অপ্রতুল যোগ", "दुर्बल / अवरोध")
            tone = "caution"

        out.append(
            {
                "key": key,
                "title": _pick(lang, t_en, t_bn, t_hi),
                "primary_cusp": cusp_n,
                "csl": _pl(csl, lang),
                "csl_star": _pl(csl_star, lang) if csl_star else "—",
                "csl_sub": _pl(csl_sub, lang) if csl_sub else "—",
                "karaka": _pl(karaka, lang),
                "karaka_linked": karaka_linked,
                "untenanted_csl": untenanted_csl,
                "csl_retrograde": csl_retro,
                "star_retrograde": star_retro,
                "fav_hits": fav_hits,
                "neg_hits": neg_hits,
                "status": status,
                "tone": tone,
            }
        )
    return out


def _rp_hierarchy_and_transits(
    *,
    rp_casting: Any,
    ayanamsa_code: str,
    lang: str,
) -> dict[str, Any]:
    """Rank Casting RP in P56 Hierarchy & compute next Sun (Month) and Moon (Day) transit windows (P58-60)."""
    fruitful = list(getattr(rp_casting, "fruitful_planets", None) or [])
    fruitful_set = set(fruitful)

    # P56 hierarchy: Lagna Star > Lagna Lord > Moon Star > Moon Rashi > Day Lord
    raw_slots = [
        ("Lagna Star (Top Rank)", "লগ্ন নক্ষত্র (সর্বোচ্চ)", "लग्न नक्षत्र (शीर्ष)", str(rp_casting.lagna_nakshatra_lord).split(" ")[0]),
        ("Lagna Sign Lord", "লগ্ন রাশি পতি", "लग्न राशि स्वामी", str(rp_casting.lagna_rashi_lord).split(" ")[0]),
        ("Moon Star Lord", "চন্দ্র নক্ষত্র পতি", "चंद्र नक्षत्र स्वामी", str(rp_casting.moon_nakshatra_lord).split(" ")[0]),
        ("Moon Sign Lord", "চন্দ্র রাশি পতি", "चंद्र राशि स्वामी", str(rp_casting.moon_rashi_lord).split(" ")[0]),
        ("Lagna Sub Lord", "লগ্ন সাব লর্ড", "लग्न सब लार्ड", str(rp_casting.lagna_sub_lord).split(" ")[0]),
        ("Moon Sub Lord", "চন্দ্র সাব লর্ড", "चंद्र सब लार्ड", str(rp_casting.moon_sub_lord).split(" ")[0]),
        ("Day Lord (Lowest)", "বার অধিপতি (সর্বনিম্ন)", "वार स्वामी (न्यूनतम)", str(rp_casting.day_lord).split(" ")[0]),
    ]
    hierarchy = [
        {
            "rank": idx + 1,
            "role": _pick(lang, r_en, r_bn, r_hi),
            "planet": _pl(pl, lang),
            "planet_key": pl,
            "is_fruitful": pl in fruitful_set,
        }
        for idx, (r_en, r_bn, r_hi, pl) in enumerate(raw_slots)
    ]

    sun_windows: list[dict[str, str]] = []
    moon_windows: list[dict[str, str]] = []
    if fruitful_set:
        swe_mode = AYANAMSA_SWE_MAP.get(str(ayanamsa_code).lower(), (swe.SIDM_KRISHNAMURTI, ""))[0]
        now_u = datetime.now(UTC)
        try:
            swe.set_sid_mode(swe_mode)
            # Sun Transit over next 365 days (1-day step)
            in_sun = False
            s_start = ""
            s_sign_idx = 0
            s_star_l = ""
            for day_off in range(365):
                dt = now_u + timedelta(days=day_off)
                jd = swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60.0)
                pos, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)
                lon = float(pos[0]) % 360.0
                s_idx = int(lon / 30.0) % 12
                sign_l = RASHIS_DATA[s_idx]["lord"]
                _, star_l = _nak_name_and_lord(lon)
                hit = (sign_l in fruitful_set) and (star_l in fruitful_set)
                if hit and not in_sun:
                    in_sun = True
                    s_start = dt.strftime("%d-%m-%Y")
                    s_sign_idx = s_idx
                    s_star_l = star_l
                elif (not hit or day_off == 364) and in_sun:
                    in_sun = False
                    sun_windows.append(
                        {
                            "start_date": s_start,
                            "end_date": dt.strftime("%d-%m-%Y"),
                            "sign": _sign_name(s_sign_idx, lang),
                            "sign_lord": _pl(RASHIS_DATA[s_sign_idx]["lord"], lang),
                            "star_lord": _pl(s_star_l, lang),
                        }
                    )
                    if len(sun_windows) >= 2:
                        break

            # Moon Transit over next 30 days (6-hour step)
            in_moon = False
            m_start = ""
            m_sign_idx = 0
            m_star_l = ""
            for step in range(120):
                dt = now_u + timedelta(hours=step * 6)
                jd = swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60.0)
                pos, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)
                lon = float(pos[0]) % 360.0
                s_idx = int(lon / 30.0) % 12
                sign_l = RASHIS_DATA[s_idx]["lord"]
                _, star_l = _nak_name_and_lord(lon)
                hit = (sign_l in fruitful_set) and (star_l in fruitful_set)
                if hit and not in_moon:
                    in_moon = True
                    m_start = dt.strftime("%d-%m-%Y")
                    m_sign_idx = s_idx
                    m_star_l = star_l
                elif (not hit or step == 119) and in_moon:
                    in_moon = False
                    moon_windows.append(
                        {
                            "start_date": m_start,
                            "end_date": dt.strftime("%d-%m-%Y"),
                            "sign": _sign_name(m_sign_idx, lang),
                            "sign_lord": _pl(RASHIS_DATA[m_sign_idx]["lord"], lang),
                            "star_lord": _pl(m_star_l, lang),
                        }
                    )
                    if len(moon_windows) >= 3:
                        break
        finally:
            swe.set_sid_mode(swe.SIDM_LAHIRI)

    return {
        "hierarchy": hierarchy,
        "sun_month_windows": sun_windows,
        "moon_day_windows": moon_windows,
        "lagna_hour_rule": _pick(
            lang,
            "Book P60: For events within 24 hours, the event occurs when the rising Ascendant (Lagna) transits the sign & nakshatra ruled by your active Fruitful Ruling Planets.",
            "বই পৃষ্ঠা ৬০: ২৪ ঘণ্টার ভেতর ঘটনা ঘটার সময় নির্ণয়ে বর্তমান লগ্ন (Ascendant) যখন আপনার Fruitful Ruling Planets-এর রাশি ও নক্ষত্রে প্রবেশ করবে, ঠিক তখনই ঘটনা ঘটে।",
            "पुस्तक पृष्ठ 60: एक दिन के भीतर घटना हेतु जब गोचर लग्न सक्रिय Fruitful Ruling Planets की राशि व नक्षत्र में प्रवेश करता है, तब घटना घटती है।",
        ),
    }


def _dasha_pravesh_paddhati(
    *,
    dashas_list: list[Any],
    sig_map: dict[str, Any],
    ayanamsa_code: str,
    lang: str,
) -> list[dict[str, Any]]:
    """Ch. 8 (P61-65): Check AD Lord's sidereal transit sign at exact AD entry date (Pravesh)."""
    cur_md = next((m for m in dashas_list if m.is_current), dashas_list[0] if dashas_list else None)
    if not cur_md or not cur_md.sub_periods:
        return []

    ads = cur_md.sub_periods
    cur_idx = next((i for i, a in enumerate(ads) if a.is_current), 0)
    picked = ads[max(0, cur_idx) : cur_idx + 4]

    swe_mode = AYANAMSA_SWE_MAP.get(str(ayanamsa_code).lower(), (swe.SIDM_KRISHNAMURTI, ""))[0]
    entries: list[dict[str, Any]] = []
    try:
        swe.set_sid_mode(swe_mode)
        for ad in picked:
            try:
                dt = datetime.strptime(ad.start_date, "%d-%m-%Y")
            except ValueError:
                continue
            jd = swe.julday(dt.year, dt.month, dt.day, 12.0)
            if ad.lord == "Ketu":
                pos, _ = swe.calc_ut(jd, swe.TRUE_NODE, swe.FLG_SIDEREAL)
                lon = (float(pos[0]) + 180.0) % 360.0
            else:
                pid = PLANET_PID.get(ad.lord, swe.JUPITER)
                pos, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL)
                lon = float(pos[0]) % 360.0

            s_idx = int(lon / 30.0) % 12
            sign_lord = RASHIS_DATA[s_idx]["lord"]
            nak_name, star_lord = _nak_name_and_lord(lon)
            sl_houses = list(getattr(sig_map.get(sign_lord), "all_signified_houses", []) or [])
            good = len(set(sl_houses) & {1, 2, 4, 5, 6, 9, 10, 11})
            bad = len(set(sl_houses) & {8, 12})
            tone = "positive" if good > bad else ("caution" if bad > good else "neutral")

            verdict = _pick(
                lang,
                f"At {ad.lord} AD entry ({ad.start_date}), {ad.lord} transits {SIGN_EN[s_idx]} (ruled by {sign_lord}) in {nak_name} star — channeling {sign_lord}'s natal houses {sl_houses}.",
                f"{_pl(ad.lord, 'bn')} অন্তর্দশা প্রবেশের দিন ({ad.start_date}) {SIGN_BN[s_idx]} রাশিতে ({_pl(sign_lord, 'bn')}-এর ক্ষেত্র, {_pl(star_lord, 'bn')} নক্ষত্র) অবস্থান করে — ফলে এই পর্বে {_pl(sign_lord, 'bn')}-এর {sl_houses} ভাবের ফল মুখ্য হবে।",
                f"{_pl(ad.lord, 'hi')} अंतर्दशा प्रवेश ({ad.start_date}) पर {SIGN_HI[s_idx]} राशि (स्वामी {_pl(sign_lord, 'hi')}, नक्षत्र {_pl(star_lord, 'hi')}) में रहेगा — इस अवधि में {_pl(sign_lord, 'hi')} के भाव {sl_houses} मुख्य फल देंगे।",
            )
            entries.append(
                {
                    "md_lord": _pl(cur_md.lord, lang),
                    "ad_lord": _pl(ad.lord, lang),
                    "start_date": ad.start_date,
                    "end_date": ad.end_date,
                    "is_current": bool(ad.is_current),
                    "pravesh_sign": _sign_name(s_idx, lang),
                    "pravesh_sign_lord": _pl(sign_lord, lang),
                    "pravesh_star_lord": _pl(star_lord, lang),
                    "natal_houses_activated": sl_houses,
                    "tone": tone,
                    "verdict": verdict,
                }
            )
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
    return entries


def _build_house_rotations(cusps: list[Any], lang: str) -> list[dict[str, Any]]:
    """Precompute relative Lagna rotations for Spouse (7th), Children (5th), Father (9th), Career (10th)."""
    pivots = [
        (7, "Spouse / Partner (7th as Lagna)", "জীবনসঙ্গী / অংশীদার (৭ম লগ্ন)", "जीवनसाथी (7वां लग्न)"),
        (5, "Children / Speculation (5th as Lagna)", "সন্তান / বুদ্ধিমত্তা (৫ম লগ্ন)", "संतान (5वां लग्न)"),
        (9, "Father / Fortune (9th as Lagna)", "পিতা ও ভাগ্য (৯ম লগ্ন)", "पिता व भाग्य (9वां लग्न)"),
        (10, "Profession / Status (10th as Lagna)", "কর্ম ও প্রতিষ্ঠা (১০ম লগ্ন)", "कर्म व पद (10वां लग्न)"),
    ]
    cusp_map = {c.cusp: c for c in cusps}
    rotations: list[dict[str, Any]] = []
    for base_h, t_en, t_bn, t_hi in pivots:
        rows = []
        for rel in (1, 2, 4, 6, 7, 10, 11, 12):
            natal_h = ((base_h - 1) + (rel - 1)) % 12 + 1
            c_obj = cusp_map.get(natal_h)
            rows.append(
                {
                    "relative_house": rel,
                    "natal_house": natal_h,
                    "csl": _pl(c_obj.sub_lord, lang) if c_obj else "—",
                }
            )
        rotations.append(
            {
                "pivot_house": base_h,
                "title": _pick(lang, t_en, t_bn, t_hi),
                "rows": rows,
            }
        )
    return rotations


def build_kp_canon_bundle(
    *,
    cusps: list[Any],
    planets: list[Any],
    planet_sigs: list[Any],
    rp_casting: Any,
    dashas_list: list[Any],
    badhaka_house: int,
    node_agents_fn: Any,
    ayanamsa_code: str,
    is_horary: bool,
    lang: str,
) -> dict[str, Any]:
    """Assemble full KP Hidden Secrets + KP Basics canon bundle for Web & Mobile UI."""
    sig_map = {ps.planet: ps for ps in planet_sigs}
    mantra_key = "mantra_bn" if lang == "bn" else ("mantra_hi" if lang == "hi" else "mantra_en")

    return {
        "planet_scripts": _build_planet_scripts(planets, sig_map, node_agents_fn, lang),
        "comprehensive_queries": _build_comprehensive_queries(
            cusps=cusps,
            planets=planets,
            sig_map=sig_map,
            badhaka_house=badhaka_house,
            is_horary=is_horary,
            lang=lang,
        ),
        "rp_transit_pinpointer": _rp_hierarchy_and_transits(
            rp_casting=rp_casting,
            ayanamsa_code=ayanamsa_code,
            lang=lang,
        ),
        "dasha_pravesh": _dasha_pravesh_paddhati(
            dashas_list=dashas_list,
            sig_map=sig_map,
            ayanamsa_code=ayanamsa_code,
            lang=lang,
        ),
        "house_rotations": _build_house_rotations(cusps, lang),
        "special_remedies_and_gayatri": {
            "protocols": [
                {
                    "id": p["key"][0],
                    "title": _pick(lang, p["key"][1], p["key"][2], p["key"][3]),
                    "description": _pick(lang, *p["desc"]),
                }
                for p in SPECIAL_KP_PROTOCOLS
            ],
            "gayatri_9": [
                {
                    "planet": _pl(g["planet"], lang),
                    "mantra": g[mantra_key],
                }
                for g in PLANET_GAYATRI_9
            ],
        },
    }
