"""Siddh Jyotish Sutra & Upay Engine (सिद्ध ज्योतिष सूत्र एवं उपाय).

Deterministic, chart-verified predictive sutras, medical astrology yogas,
Astro-Vastu correlations, classical Lal Kitab remedies, and Bhrigu Nandi Nadi
transit overlays on the Lagna chart, derived from the client's 80-page canon
(`Resource Documents/05-Lal-Kitab-and-Varshphal/ॐ श्री गणेशाय नमः.docx`).
"""

from __future__ import annotations

from typing import Any

# Jupiter transit over natal Lagna-chart planets (गुरु गोचर सूत्र)
JUPITER_NATAL_PLANET_EFFECTS: dict[str, tuple[str, str, str]] = {
    "Sun": (
        "Government work, promotion, recognition; obstacles cleared with senior/official support.",
        "সরকারি কাজ, পদোন্নতি ও সম্মান বৃদ্ধি; ঊর্ধ্বতন কর্তৃপক্ষের সহায়তায় বাধা দূর হবে।",
        "सरकारी कार्य, पदोन्नति और यश; वरिष्ठ अधिकारी की मदद से अड़चन दूर होगी।",
    ),
    "Moon": (
        "Change of place or job, travel, daughter blessing, devotion; stay mindful of false blame.",
        "স্থান বা চাকরির পরিবর্তন, ভ্রমণ, কন্যাসন্তান সুখ ও ভক্তিভাব; অযথা অপবাদ থেকে সতর্ক থাকুন।",
        "स्थान/जॉब बदलाव, यात्रा, कन्या संतान व भक्ति; कभी-कभी कलंक या विवाद से सावधान रहें।",
    ),
    "Mars": (
        "Land, construction, technical gains; marriage prospects for women; sibling/spouse progress.",
        "ভূমি, নির্মাণ ও প্রযুক্তিগত লাভ; নারীদের বিবাহযোগ; ভাই বা জীবনসঙ্গীর উন্নতি।",
        "भूमि, निर्माण और तकनीकी लाभ; स्त्री को विवाह योग, भाई/पति की उन्नति।",
    ),
    "Mercury": (
        "Knowledge, exam success, land deals, productive meetings/training, and new connections.",
        "জ্ঞান, পরীক্ষায় সাফল্য, জমি-সংক্রান্ত লেনদেন, সফল মিটিং/ট্রেনিং ও নতুন যোগাযোগ।",
        "ज्ञान, परीक्षा सफलता, भूमि सौदे, सफल मीटिंग/ट्रेनिंग और नए संबंध।",
    ),
    "Jupiter": (
        "Rise of fortune, self-growth, honor, and family/children expansion.",
        "ভাগ্যোদয়, আত্ম-উন্নতি, মান-সম্মান এবং পরিবার ও সন্তান সুখ বৃদ্ধি।",
        "भाग्योदय, आत्म-विकास, मान-सम्मान और संतान/परिवार की वृद्धि।",
    ),
    "Venus": (
        "Wealth, vehicle, home purchase/renovation, daughter blessing; marriage prospects for men.",
        "ধনলাভ, গাড়ি ও বাড়ি ক্রয়/সংস্কার, কন্যাসন্তান সুখ; পুরুষদের বিবাহযোগ।",
        "धन, वाहन, घर खरीद/रिनोवेशन, कन्या संतान; पुरुष के लिए विवाह योग।",
    ),
    "Saturn": (
        "Employment, promotion, or role shift (exercise caution if Mars-Saturn link is active).",
        "কর্মসংস্থান, পদোন্নতি বা কাজের পরিবর্তন (মঙ্গল-শনির প্রভাব থাকলে ধৈর্য ধরুন)।",
        "रोजगार, पदोन्नति या कार्य-परिवर्तन (मंगल-शनि संबंध होने पर सावधानी रखें)।",
    ),
    "Rahu": (
        "New beginning or illusion; monitor health, hospitalization, surgery, or medicine reactions.",
        "নতুন শুরু বা বিভ্রান্তি; স্বাস্থ্য, হাসপাতাল বা ওষুধের পার্শ্বপ্রতিক্রিয়া সম্পর্কে সতর্ক থাকুন।",
        "भ्रम या नई शुरुआत; बीमारी, अस्पताल, सर्जरी या दवा के रिएक्शन से सावधान रहें।",
    ),
    "Ketu": (
        "Slower material gains; strong for yoga, spirituality, or occult study; watch joints/nerves.",
        "ভৌতিক লাভে ধীরগতি; যোগ, আধ্যাত্মিকতা ও গূঢ় বিদ্যার জন্য শুভ; গাঁট/স্নায়ুর যত্ন নিন।",
        "भौतिक लाभ में रुकावट; योग, आध्यात्म व गूढ़ विद्या में उन्नति; जोड़ों/नसों का ध्यान रखें।",
    ),
}

# Saturn transit over natal Lagna-chart planets (शनि गोचर सूत्र)
SATURN_NATAL_PLANET_EFFECTS: dict[str, tuple[str, str, str]] = {
    "Sun": (
        "Career pressure or friction with seniors, alongside govt/ancestral recognition potential.",
        "কর্মক্ষেত্রে চাপ বা ঊর্ধ্বতনদের সাথে মতভেদ; তবে সরকারি বা পৈতৃক সম্মান লাভের যোগ।",
        "करियर तनाव या वरिष्ठों से कष्ट; सरकारी नौकरी या पैतृक/मान्यता लाभ के योग।",
    ),
    "Moon": (
        "Sade Sati phase: restlessness, sleep disturbance, transfer/work shift, expenses, mother's health.",
        "সাড়ে সাতি প্রভাব: অস্থিরতা, ঘুমের ঘাটতি, বদলি/পেশা পরিবর্তন, খরচ ও মায়ের স্বাস্থ্যের যত্ন।",
        "साढ़ेसाती प्रभाव: बेचैनी, नींद की कमी, ट्रांसफर/पेशा बदलाव, खर्च और माता का स्वास्थ्य।",
    ),
    "Mars": (
        "Workplace friction or thoughts of job change; constructive gains in land, factory, or IT.",
        "কর্মস্থলে বিবাদ বা চাকরি বদলের চিন্তা; তবে জমি, কারখানা বা আইটি ক্ষেত্রে লাভ।",
        "कार्यस्थल विवाद या नौकरी बदलने का विचार; भूमि, फैक्ट्री या IT क्षेत्र में लाभ।",
    ),
    "Mercury": (
        "Delayed yet solid education/degree/business success; commercial land & sibling gains.",
        "বিলম্বে হলেও শিক্ষা, ডিগ্রি ও ব্যবসায় সাফল্য; বাণিজ্যিক জমি ও ভাই-বোনদের লাভ।",
        "विलंब के साथ शिक्षा/डिग्री/व्यापार सफलता; कमर्शियल भूमि व भाई-बहनों को लाभ।",
    ),
    "Jupiter": (
        "Career rise, promotion, and life-turning stability; watch gastric/digestive health.",
        "কর্মজীবনে উন্নতি, পদোন্নতি ও জীবনে স্থিতিশীলতা; গ্যাস্ট্রিক বা হজমের যত্ন নিন।",
        "करियर उन्नति, पदोन्नति और जीवन में स्थिरता/टर्निंग पॉइंट; गैस की तकलीफ से बचें।",
    ),
    "Venus": (
        "Wealth, property, home, vehicle, marriage, relationships, and daughter blessing.",
        "ধন, সম্পত্তি, বাড়ি, গাড়ি, বিবাহ, সুসম্পর্ক এবং কন্যাসন্তান লাভের যোগ।",
        "धन, संपत्ति, घर, वाहन, विवाह, संबंध और कन्या संतान की प्राप्ति।",
    ),
    "Saturn": (
        "Heavy workload, slower pace, double effort; guard against gas or nervous exhaustion.",
        "অতিরিক্ত কাজের চাপ, ধীরগতি ও দ্বিগুণ পরিশ্রম; গ্যাস বা স্নায়বিক ক্লান্তি এড়ান।",
        "भारी कार्यभार, धीमी गति और दोगुनी मेहनत; गैस या नर्वस थकान से बचें।",
    ),
    "Rahu": (
        "Foreign travel/work, online/MNC/software or new venture (first-year hurdle), vehicle.",
        "বিদেশ যাত্রা/কাজ, অনলাইন/MNC/সফটওয়্যার বা নতুন উদ্যোগ (প্রথম বছর ধৈর্য প্রয়োজন)।",
        "विदेश यात्रा/काम, ऑनलाइन/MNC/सॉफ्टवेयर या नया काम (प्रथम वर्ष सावधानी), वाहन।",
    ),
    "Ketu": (
        "Work frustration or disputes; avoid financial risk and never resign without an offer letter.",
        "কাজে হতাশা বা বিবাদ ও আর্থিক সতর্কতা; লিখিত অফার লেটার ছাড়া চাকরি ছাড়বেন না।",
        "काम में निराशा/विवाद, आर्थिक हानि से बचें; बिना ऑफर लेटर के जॉब न बदलें।",
    ),
}


from app.services.astrology.siddh_sutras_data import (
    CAREER_FIELD_BY_PLANET,
    CONJUNCTION_PAIR_SUTRAS,
    GURU_SHANI_DISTANCE_SUTRAS,
    H4_HOME_PROFILE,
    H11_SPOUSE_PREFERENCE,
    KETU_DETACHMENT_BY_SIGN,
    LAGNA_SUTRAS,
    MULTI_PLANET_HOUSE_SUTRAS,
    NAME_INITIAL_SUTRAS,
    PENDING_KARMA_BY_HOUSE,
    PLANET_HOUSE_SUTRAS,
    PLANET_SIGN_SUTRAS,
    RAHU_5TH_ILLUSION,
    RETROGRADE_SUTRAS,
    SIGN_IN_HOUSE_RULES,
    SUN_BIRTH_TIME_WINDOWS,
)


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def _evaluate_birth_time_sun_check(
    birth_hour: int | None,
    sun_house: int,
    lang: str,
) -> dict[str, Any] | None:
    """Rule #38: Verify birth clock window against D1 Sun house placement."""
    if birth_hour is None or not sun_house:
        return None
    h = int(birth_hour) % 24
    for start_h, end_h, label, expected in SUN_BIRTH_TIME_WINDOWS:
        if start_h <= h < end_h:
            aligned = sun_house in expected
            exp_txt = " or ".join(str(x) for x in expected)
            if aligned:
                note = _pick(
                    lang,
                    f"Birth window {label} expects Sun in House {exp_txt}; chart shows Sun in House {sun_house} (Aligned).",
                    f"জন্মসময় {label}-এ সূর্য {exp_txt} নং ভাবে থাকার কথা; কুণ্ডলিতে সূর্য {sun_house}-ম ভাবে রয়েছে (সঠিক)।",
                    f"जन्म समय {label} में सूर्य {exp_txt} भाव में होना चाहिए; कुंडली में सूर्य {sun_house}वें भाव में है (सटीक मेल)।",
                )
            else:
                note = _pick(
                    lang,
                    f"Birth window {label} typically places Sun in House {exp_txt}, whereas chart shows House {sun_house} (verify local solar noon / sunrise shift at birth location).",
                    f"জন্মসময় {label}-এ সূর্য সাধারণত {exp_txt} নং ভাবে থাকে; এখানে {sun_house}-ম ভাবে আছে (জন্মস্থানের সূর্যোদয়ের সময়ভেদে যাচাইযোগ্য)।",
                    f"जन्म समय {label} में सामान्यतः सूर्य {exp_txt} भाव में होता है, जबकि यहाँ {sun_house}वें भाव में है (सूर्योदय/देशांतर अंतर से जाँच योग्य)।",
                )
            return {
                "time_window": label,
                "expected_houses": list(expected),
                "actual_sun_house": sun_house,
                "aligned": aligned,
                "note": note,
                "rule_ref": "Siddh Sutra #38",
            }
    return None


def evaluate_kundli_siddh_sutras(
    *,
    d1_asc_sign: int,
    d1_planets: list[Any],
    gender: str = "male",
    language: str = "en",
    birth_hour: int | None = None,
    native_name: str = "",
) -> dict[str, Any]:
    """Evaluates deterministic Siddh Jyotish Sutras, Medical Yogas, Astro-Vastu tips,
    and targeted classical remedies from a native's actual D1 chart.
    """
    lang = language if language in ("en", "bn", "hi") else "en"
    by_name: dict[str, Any] = {getattr(p, "name", ""): p for p in d1_planets}
    by_house: dict[int, list[str]] = {}
    for p in d1_planets:
        h = int(getattr(p, "house_num", 0) or 0)
        n = getattr(p, "name", "")
        if h and n and n != "Asc":
            by_house.setdefault(h, []).append(n)

    def house_of(planet: str) -> int:
        p = by_name.get(planet)
        return int(getattr(p, "house_num", 0) or 0) if p else 0

    def sign_of(planet: str) -> int:
        p = by_name.get(planet)
        return int(getattr(p, "sign_num", 0) or 0) if p else 0

    def is_retro(planet: str) -> bool:
        p = by_name.get(planet)
        return bool(getattr(p, "is_retrograde", False)) if p else False

    def same_house(p1: str, p2: str) -> bool:
        h1, h2 = house_of(p1), house_of(p2)
        return bool(h1 and h2 and h1 == h2)

    def d9_sign_of(planet: str) -> int:
        p = by_name.get(planet)
        return int(getattr(p, "d9_sign_num", 0) or 0) if p else 0

    def d9_house_of(planet: str) -> int:
        p = by_name.get(planet)
        return int(getattr(p, "d9_house_num", 0) or 0) if p else 0

    def in_trine_from(anchor_h: int, target_h: int) -> bool:
        if not anchor_h or not target_h:
            return False
        dist = ((target_h - anchor_h) % 12) + 1
        return dist in (1, 5, 9)

    sutras: list[dict[str, str]] = []
    medical_yogas: list[dict[str, str]] = []
    remedies: list[dict[str, str]] = []
    astro_vastu: list[dict[str, str]] = []
    seen_codes: set[str] = set()

    def add_sutra(
        code: str,
        title: tuple[str, str, str],
        desc: tuple[str, str, str],
        rule_ref: str = "",
        category: str = "planet_house",
    ) -> None:
        if code in seen_codes:
            return
        seen_codes.add(code)
        sutras.append({
            "code": code,
            "title": _pick(lang, *title),
            "description": _pick(lang, *desc),
            "rule_ref": rule_ref,
            "category": category,
        })

    def add_med(
        code: str,
        title: tuple[str, str, str],
        desc: tuple[str, str, str],
        rule_ref: str = "",
    ) -> None:
        if code in seen_codes:
            return
        seen_codes.add(code)
        medical_yogas.append({
            "code": code,
            "title": _pick(lang, *title),
            "description": _pick(lang, *desc),
            "rule_ref": rule_ref,
            "category": "medical",
        })

    def add_remedy(
        code: str,
        planet: str,
        title: tuple[str, str, str],
        desc: tuple[str, str, str],
        rule_ref: str = "",
    ) -> None:
        if code in seen_codes:
            return
        seen_codes.add(code)
        remedies.append({
            "code": code,
            "planet": planet,
            "title": _pick(lang, *title),
            "description": _pick(lang, *desc),
            "rule_ref": rule_ref,
        })

    def add_vastu(
        code: str,
        title: tuple[str, str, str],
        desc: tuple[str, str, str],
        rule_ref: str = "",
    ) -> None:
        if code in seen_codes:
            return
        seen_codes.add(code)
        astro_vastu.append({
            "code": code,
            "title": _pick(lang, *title),
            "description": _pick(lang, *desc),
            "rule_ref": rule_ref,
            "category": "vastu",
        })

    # --- 0. Rule #38: Birth-Time Sun Placement Verification ---
    sun_check = _evaluate_birth_time_sun_check(birth_hour, house_of("Sun"), lang)

    # --- 1. Core 12-Lagna Deep Sutras ---
    for code, rule_ref, category, title, desc in LAGNA_SUTRAS.get(d1_asc_sign, ()):
        add_sutra(code, title, desc, rule_ref=rule_ref, category=category)

    if d1_asc_sign in (5, 11, 4):
        add_sutra(
            "sutra_marriage_compromise_signs",
            ("Relationship Patience — Mutual Adaptation", "সম্পর্কের ভারসাম্য — পারস্পরিক বোঝাপড়া", "वैवाहिक सामंजस्य — आपसी समझौते की कला"),
            (
                "For Leo, Cancer, and Aquarius ascendants, conscious listening and flexible expectations prevent partnership strain (#71).",
                "সিংহ, কর্কট ও কুম্ভ লগ্নে দাম্পত্য জীবনে প্রত্যাশার নমনীয়তা ও পারস্পরিক বোঝাপড়া শান্তি বজায় রাখে (#৭১)।",
                "सिंह, कर्क और कुंभ लग्न में वैवाहिक जीवन को मधुर रखने हेतु आपसी समझ व लचीलापन विशेष लाभकारी है (#71)।",
            ),
            rule_ref="Siddh Sutra #71",
            category="lagna",
        )

    # --- 2. Planet x House Canonical Sutras (preserving legacy codes) ---
    for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        h = house_of(planet)
        entry = PLANET_HOUSE_SUTRAS.get((planet, h))
        if entry:
            code, rule_ref, title, desc = entry
            add_sutra(code, title, desc, rule_ref=rule_ref, category="planet_house")

    if house_of("Ketu") == 1 and d1_asc_sign in (1, 5, 9):
        add_sutra(
            "sutra_ketu_fire_lagna",
            ("Ketu in Fire Sign Lagna", "অগ্নি রাশির লগ্নে কেতু", "अग्नि राशि लग्न में केतु"),
            (
                "May give thinner hair or scalp sensitivity; regular scalp care and cooling foods help (#597).",
                "চুল পাতলা হওয়ার প্রবণতা থাকতে পারে; মাথার ত্বকের যত্ন ও শীতল খাবার উপকারী (#৫৯৭)।",
                "बाल कम होने या सिर की संवेदनशीलता की संभावना; नियमित देखभाल लाभकारी है (#597)।",
            ),
            rule_ref="Siddh Sutra #597",
            category="planet_house",
        )
    if gender == "female" and sign_of("Mars") == 4 and is_retro("Mars"):
        add_sutra(
            "sutra_cancer_retro_mars_female",
            ("Retrograde Mars in Cancer (Female Chart)", "কর্কটে বক্রী মঙ্গল (স্ত্রী কুণ্ডলি)", "कर्क में वक्री मंगल (स्त्री कुंडली)"),
            (
                "Indicates a softer-natured or health-sensitive partner; mutual encouragement and Mars remedies help.",
                "সঙ্গীর স্বভাবে নম্রতা বা স্বাস্থ্যে ওঠানামা থাকতে পারে; পারস্পরিক উৎসাহ ও মঙ্গলের উপায় শুভ।",
                "पति का स्वभाव अपेक्षाकृत शांत या स्वास्थ्य उतार-चढ़ाव वाला हो सकता है; मंगल के उपाय लाभकारी हैं।",
            ),
            rule_ref="Siddh Sutra Canon",
            category="planet_house",
        )
    if same_house("Venus", "Ketu") or same_house("Mars", "Ketu"):
        add_sutra(
            "sutra_ketu_relationship_trust",
            ("Venus/Mars–Ketu — Trust & Clarity", "শুক্র/মঙ্গল-কেতু — সম্পর্কে বিশ্বাস", "शुक्र/मंगल-केतु — रिश्ते में विश्वास"),
            (
                "Guard against baseless suspicion toward your spouse; prioritize transparent communication (#620).",
                "সঙ্গীর প্রতি অকারণ সন্দেহ এড়িয়ে স্বচ্ছ ও শান্তিপূর্ণ আলোচনা বজায় রাখুন (#৬২০)।",
                "जीवनसाथी पर अनावश्यक शक करने से बचें और स्पष्ट संवाद बनाए रखें (#620)।",
            ),
            rule_ref="Siddh Sutra #620",
            category="conjunction",
        )
    if same_house("Saturn", "Venus"):
        add_sutra(
            "sutra_saturn_venus_working_spouse",
            ("Saturn + Venus — Career-Oriented Disciplined Spouse", "শনি + শুক্র — কর্মনিষ্ঠ ও আত্মনির্ভর জীবনসঙ্গী", "शनि + शुक्र — आत्मनिर्भर व अनुशासित जीवनसाथी"),
            (
                "Indicates a practical, career-minded or industrious life partner focused on stability (#81).",
                "জীবনসঙ্গী কর্মঠ, বাস্তববাদী ও নিজ কর্মক্ষেত্রে স্বনির্ভর হওয়ার প্রবল যোগ রয়েছে (#৮১)।",
                "जीवनसाथी कार्यकुशल, व्यावहारिक और अपने क्षेत्र में आत्मनिर्भर होने का प्रबल योग बनता है (#81)।",
            ),
            rule_ref="Siddh Sutra #81",
            category="conjunction",
        )
    if same_house("Mars", "Venus"):
        add_sutra(
            "sutra_mars_venus_bond",
            ("Mars + Venus — Love or Prior-Acquaintance Bond", "মঙ্গল + শুক্র — প্রেম বা পূর্ব-পরিচিত বিবাহযোগ", "मंगल + शुक्र — प्रेम या पूर्व-परिचित विवाह योग"),
            (
                "Strong attraction, deep past-life familiarity, and potential for love or known-circle marriage (#649–650).",
                "প্রবল আকর্ষণ, পূর্বজন্মের টান ও পরিচিত পরিসর বা প্রেমের মাধ্যমে বিবাহের প্রবল সম্ভাবনা (#৬৪৯-৬৫০)।",
                "प्रबल आकर्षण व पूर्व-परिचित व्यक्ति अथवा प्रेम विवाह का सशक्त योग बनता है (#649–650)।",
            ),
            rule_ref="Siddh Sutra #649, #650",
            category="conjunction",
        )
    if same_house("Venus", "Moon"):
        add_sutra(
            "sutra_venus_moon_romance_diplomacy",
            ("Venus + Moon — Romantic Magnetism & In-Law Tact", "শুক্র + চন্দ্র — রোমান্টিক আবেগ ও পারিবারিক কূটনীতি", "शुक्र + चंद्र — पूर्णिमा आकर्षण व पारिवारिक सामंजस्य"),
            (
                "Heightens romantic sensitivity (especially around Purnima #563); nurture diplomatic warmth with mother-in-law (#69).",
                "রোমান্টিক সংবেদনশীলতা প্রবল করে; শাশুড়ি ও গৃহস্থালির সিদ্ধান্তে কৌশলী মাধুর্য বজায় রাখুন (#৬৯, #৫৬৩)।",
                "प्रेम व कोमल भावनाओं को बढ़ाता है; सास के साथ विचारों में सम्मान व तालमेल बनाए रखें (#69, #563)।",
            ),
            rule_ref="Siddh Sutra #69, #563",
            category="conjunction",
        )
    if same_house("Mercury", "Ketu"):
        add_sutra(
            "sutra_mercury_ketu_single_name",
            ("Mercury + Ketu — Compact Identity & Sharp Intuition", "বুধ + কেতু — সংক্ষিপ্ত পরিচয় ও তীক্ষ্ণ মেধা", "बुध + केतु — संक्षिप्त नाम व तीक्ष्ण अंतर्ज्ञान"),
            (
                "Often favours a single memorable name or concise style (#680) alongside analytical spiritual curiosity.",
                "সংক্ষিপ্ত নাম বা সরাসরি প্রকাশভঙ্গি ও গভীর বিশ্লেষণী অন্তর্দৃষ্টি দেয় (#৬৮০)।",
                "अक्सर संक्षिप्त नाम/पहचान पसंद आती है और विश्लेषण व आध्यात्मिक जिज्ञासा प्रबल होती है (#680)।",
            ),
            rule_ref="Siddh Sutra #680",
            category="conjunction",
        )

    for p1, p2, code, rule_ref, title, desc in CONJUNCTION_PAIR_SUTRAS:
        if same_house(p1, p2):
            add_sutra(code, title, desc, rule_ref=rule_ref, category="conjunction")

    # --- 2a. Extended Multi-(Planet, House), (Planet, Sign), Guru–Shani Axis & Combos (#1–#704) ---
    for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        h = house_of(planet)
        s = sign_of(planet)
        for code, rule_ref, title, desc in MULTI_PLANET_HOUSE_SUTRAS.get((planet, h), ()):
            add_sutra(code, title, desc, rule_ref=rule_ref, category="planet_house")
        sign_entry = PLANET_SIGN_SUTRAS.get((planet, s))
        if sign_entry:
            code, rule_ref, title, desc = sign_entry
            add_sutra(code, title, desc, rule_ref=rule_ref, category="planet_sign")

    _j_h, _s_h = house_of("Jupiter"), house_of("Saturn")
    if _j_h and _s_h:
        dist_gs = ((_s_h - _j_h) % 12) + 1
        gs_entry = GURU_SHANI_DISTANCE_SUTRAS.get(dist_gs)
        if gs_entry:
            code, rule_ref, title, desc = gs_entry
            add_sutra(code, title, desc, rule_ref=rule_ref, category="axis")

    if same_house("Saturn", "Moon") and sign_of("Moon") == 2:
        add_sutra(
            "sutra_saturn_exalted_moon",
            ("Saturn + Exalted Moon — Calm Smile, Quiet Depth", "শনি + উচ্চ চন্দ্র — মুখে হাসি, মনে গভীর অনুভূতি", "शनि + उच्च चंद्र — चेहरे पर मुस्कान, मन में संवेदना"),
            (
                "Maintains composed warmth outwardly while processing deep private emotions inwardly (#9); add lemon or turmeric/rock-sugar infusions gently.",
                "বাইরে শান্ত হাসি বজায় রাখলেও মনে গভীর অনুভূতি বহন করেন (#৯); জলে সামান্য লেবু বা মিছরি মিশিয়ে পান করলে প্রশান্তি মেলে।",
                "बाहर से मुस्कान रखते हुए भीतर गहरी संवेदना सहेजते हैं (#9); सादे जल की बजाय नींबू/मिश्री/हल्दी जल लाभकारी है।",
            ),
            rule_ref="Siddh Sutra #9",
            category="conjunction",
        )
    if same_house("Mars", "Rahu"):
        add_sutra(
            "sutra_mars_rahu_tea_impulse",
            ("Mars + Rahu — High Drive & Caffeine Moderation", "মঙ্গল + রাহু — প্রবল উদ্যম ও চা/উত্তেজনা সংযম", "मंगल + राहु — तीव्र ऊर्जा व चाय-कैफीन संयम"),
            (
                "Creates fierce drive and fondness for strong tea or stimulants (#110); channel excess heat into athletics.",
                "প্রবল উদ্যম ও কড়া চা বা উদ্দীপক পানীয়ের প্রতি ঝোঁক থাকে (#১১০); নিয়মিত শরীরচর্চায় অতিরিক্ত তাপ ভারসাম্য পায়।",
                "तीव्र ऊर्जा व चाय/कड़क पेय का शौक रहता है (#110); नियमित व्यायाम से मंगल-राहु ऊर्जा संतुलित रहती है।",
            ),
            rule_ref="Siddh Sutra #110",
            category="conjunction",
        )
    if same_house("Mercury", "Ketu"):
        add_sutra(
            "sutra_mercury_ketu_engagement_care",
            ("Mercury + Ketu — Clear Written Commitments", "বুধ + কেতু — বাগদান বা চুক্তিতে স্পষ্টতা", "बुध + केतु — सगाई व अनुबंध में स्पष्टता"),
            (
                "Finalized proposals or agreements can face abrupt pauses (#220); confirm timelines gently and avoid rushed gossip.",
                "পাকা কথা বা বাগদানের মাঝে হঠাৎ বাধা আসতে পারে (#২২০); তাই সব আলোচনা নম্র ও লিখিত রাখুন।",
                "तय बात या सगाई में अचानक रुकावट आ सकती है (#220); संवाद में धैर्य व स्पष्टता बनाए रखें।",
            ),
            rule_ref="Siddh Sutra #220",
            category="conjunction",
        )
    if same_house("Venus", "Ketu"):
        add_sutra(
            "sutra_venus_ketu_secret_charity",
            ("Venus + Ketu — Silent Charity Multiplies Abundance", "শুক্র + কেতু — গোপন দানে ধনবৃদ্ধি", "शुक्र + केतु — गुप्त दान से समृद्धि"),
            (
                "Setting aside a quiet regular share of earnings for anonymous charity unlocks remarkable prosperity (#182).",
                "আয়ের একটি নির্দিষ্ট অংশ নিঃশব্দে গোপন দানে ব্যয় করলে আর্থিক সমৃদ্ধি বহুগুণ বৃদ্ধি পায় (#১৮২)।",
                "नियमित आय का एक हिस्सा गुप्त रूप से दान करने से धन व सौभाग्य में अद्भुत वृद्धि होती है (#182)।",
            ),
            rule_ref="Siddh Sutra #182",
            category="conjunction",
        )
    if same_house("Mars", "Venus") and same_house("Mars", "Rahu"):
        add_sutra(
            "sutra_mars_rahu_venus_strong_partner",
            ("Mars + Rahu + Venus — Spirited, Assertive Partner", "মঙ্গল + রাহু + শুক্র — প্রবল ব্যক্তিত্বসম্পন্ন সঙ্গী", "मंगल + राहु + शुक्र — प्रभावशाली व दृढ़ जीवनसाथी"),
            (
                "Signals a decisive, strong-willed partner voice at home (#14); shared respect keeps ambition united.",
                "সংসারে জীবনসঙ্গীর সিদ্ধান্ত ও ব্যক্তিত্ব অত্যন্ত প্রবল হয় (#১৪); পারস্পরিক সম্মান সম্পর্ক দৃঢ় রাখে।",
                "घर में जीवनसाथी का प्रभाव और नेतृत्व प्रबल होता है (#14); आपसी सम्मान से सामंजस्य बढ़ता है।",
            ),
            rule_ref="Siddh Sutra #14",
            category="conjunction",
        )

    # --- 2b. Male vs Female Marriage & Relationship Subtle Rules (#1–#704) ---
    is_female = (gender or "male").lower() == "female"
    h_ven, s_ven = house_of("Venus"), sign_of("Venus")
    h_mar, s_mar = house_of("Mars"), sign_of("Mars")
    h_jup = house_of("Jupiter")
    h_sat = house_of("Saturn")
    h_sun = house_of("Sun")
    h_mon, s_mon = house_of("Moon"), sign_of("Moon")
    h_mer, s_mer = house_of("Mercury"), sign_of("Mercury")
    h_rah, h_ket = house_of("Rahu"), house_of("Ketu")

    if not is_female:
        if s_ven == 12:
            add_sutra(
                "sutra_male_venus_pisces",
                ("Exalted Venus in Pisces (Male Chart) — Graceful Rise", "মীন শুক্র (পুরুষ কুণ্ডলি) — সুশীলা সঙ্গী ও বিবাহোত্তর ভাগ্যোদয়", "मीन राशि शुक्र (पुरुष कुंडली) — सुशील जीवनसाथी व भाग्योदय"),
                (
                    "Exalted Venus promises a poised, refined partner and noticeable prosperity acceleration after marriage (#218).",
                    "উচ্চস্থ মীন শুক্র মার্জিত, গুণবতী জীবনসঙ্গী এবং বিবাহের পর ভাগ্য ও সমৃদ্ধির দ্রুত উন্নতি দেয় (#২১৮)।",
                    "उच्च का शुक्र सुशील, सौम्य व गुणी जीवनसाथी तथा विवाह उपरांत विशेष भाग्योदय प्रदान करता है (#218)।",
                ),
                rule_ref="Siddh Sutra #218",
                category="marriage_gender",
            )
        if h_ven == 6:
            add_sutra(
                "sutra_male_venus_6th_spouse_care",
                ("6th House Venus (Male Chart) — Partner Health Care", "ষষ্ঠ শুক্র (পুরুষ কুণ্ডলি) — বিবাহের পর সঙ্গীর স্বাস্থ্য যত্ন", "षष्ठ शुक्र (पुरुष कुंडली) — विवाह उपरांत जीवनसाथी स्वास्थ्य ध्यान"),
                (
                    "Schedule preventive health check-ups and stress-free routines for your wife after marriage (#198).",
                    "বিবাহ পরবর্তী সময়ে জীবনসঙ্গীর নিয়মিত স্বাস্থ্য পরীক্ষা ও মানসিক প্রশান্তির প্রতি যত্নবান হওয়া উচিত (#১৯৮)।",
                    "विवाह के बाद पत्नी के स्वास्थ्य और नियमित जांच पर विशेष ध्यान रखना अत्यंत शुभ होता है (#198)।",
                ),
                rule_ref="Siddh Sutra #198",
                category="marriage_gender",
            )
        if h_ven == 10:
            add_sutra(
                "sutra_male_venus_10th_loyalty",
                ("10th House Venus (Male Chart) — Steadfast Devotion", "দশম শুক্র (পুরুষ কুণ্ডলি) — একনিষ্ঠ দাম্পত্য নিষ্ঠা", "दशम शुक्र (पुरुष कुंडली) — दांपत्य निष्ठा व स्वास्थ्य सुरक्षा"),
                (
                    "Clean relational boundaries directly safeguard domestic peace and your wife's well-being (#139).",
                    "সম্পর্কে সম্পূর্ণ স্বচ্ছতা ও একনিষ্ঠতা বজায় রাখলে গৃহশান্তি ও জীবনসঙ্গীর স্বাস্থ্য অটুট থাকে (#১৩৯)।",
                    "रिश्तों में पूर्ण निष्ठा व स्पष्ट मर्यादा रखने से जीवनसाथी का स्वास्थ्य व गृह शांति सुरक्षित रहती है (#139)।",
                ),
                rule_ref="Siddh Sutra #139",
                category="marriage_gender",
            )
        if in_trine_from(h_ven, h_sat) and in_trine_from(h_ven, h_rah):
            add_sutra(
                "sutra_male_venus_saturn_rahu_trine",
                ("Venus–Saturn–Rahu Trine — Patient Care in Marriage", "শুক্র-শনি-রাহু ত্রিকোণ — দাম্পত্যে ধৈর্য ও যত্ন", "शुक्र-शनि-राहु त्रिकोण — दांपत्य सुख व धैर्य संरक्षण"),
                (
                    "Saturn and Rahu trining Venus bring periodic health sensitivity or emotional distance unless nurtured consistently (#215).",
                    "শুক্রের ত্রিকোণে শনি ও রাহু থাকায় সঙ্গীর স্বাস্থ্য ও পারস্পরিক সময়দানে নিয়মিত যত্নশীল থাকা জরুরি (#২১৫)।",
                    "शुक्र से त्रिकोण में शनि-राहु होने से जीवनसाथी की सेहत और आपसी संवाद का विशेष ध्यान रखें (#215)।",
                ),
                rule_ref="Siddh Sutra #215",
                category="marriage_gender",
            )
    else:
        if s_mon == 2:
            add_sutra(
                "sutra_female_exalted_moon_inlaws",
                ("Exalted Moon (Female Chart) — Warmth with In-Laws", "উচ্চস্থ চন্দ্র (স্ত্রী কুণ্ডলি) — শ্বশুরবাড়ির সাথে কৌশলগত সম্প্রীতি", "उच्च चंद्रमा (स्त्री कुंडली) — ससुराल पक्ष से संवाद संतुलन"),
                (
                    "Avoid letting over-perfectionism spark friction with elders/in-laws; warm appreciation turns differences into harmony (#102).",
                    "খুঁতখুঁতে মনোভাব এড়িয়ে শ্বশুরবাড়ির প্রবীণদের কাজের প্রশংসা করলে ঘরে অপূর্ব শান্তি বজায় থাকে (#১০২)।",
                    "छोटी कमियाँ निकालने की बजाय बड़ों व सास के प्रयासों का सम्मान करने से संबंध अत्यंत मधुर रहते हैं (#102)।",
                ),
                rule_ref="Siddh Sutra #102",
                category="marriage_gender",
            )
        if h_mar and h_sat and (((h_sat - h_mar) % 12) + 1) in (1, 5, 9, 3, 7, 11):
            add_sutra(
                "sutra_female_mars_saturn_enduring",
                ("Mars–Saturn Link (Female Chart) — Mature Enduring Marriage", "মঙ্গল-শনি সংযোগ (স্ত্রী কুণ্ডলি) — বিলম্ব হলেও দৃঢ় দাম্পত্য", "मंगल-शनि योग (स्त्री कुंडली) — परिपक्व एवं स्थायी विवाह"),
                (
                    "May pace marriage slightly later, yet builds a deeply stable, loyal, long-lasting partnership once committed (#200).",
                    "বিবাহ কিছুটা পরিপক্ব বয়সে হলেও দাম্পত্য বন্ধন অত্যন্ত দৃঢ়, দায়িত্বশীল ও দীর্ঘস্থায়ী হয় (#২০০)।",
                    "विवाह में थोड़ा धैर्य/विलंब हो सकता है, लेकिन एक बार जुड़ने पर रिश्ता अत्यंत मजबूत व स्थायी रहता है (#200)।",
                ),
                rule_ref="Siddh Sutra #200",
                category="marriage_gender",
            )
        if in_trine_from(h_mar, h_sun) and in_trine_from(h_mar, h_jup):
            add_sutra(
                "sutra_female_mars_sun_jup_elders",
                ("Sun + Jupiter Trine Mars (Female Chart) — Blessed Match", "মঙ্গলের ত্রিকোণে সূর্য ও বৃহস্পতি — গুরুজনদের আশীর্বাদে বিবাহ", "मंगल से त्रिकोण सूर्य-गुरु — बड़ों के आशीर्वाद से विवाह"),
                (
                    "Marriage aligns cleanly through the counsel, blessings, and goodwill of respected elders (#219).",
                    "পরিবারের গুরুজন ও পিতৃতুল্য ব্যক্তিদের সম্মতি ও আশীর্বাদেই শুভ বিবাহের যোগ সুনিশ্চিত হয় (#২১৯)।",
                    "परिवार के बड़ों और गुरुजनों के आशीर्वाद व सहमति से ही उत्तम वैवाहिक रिश्ता तय होता है (#219)।",
                ),
                rule_ref="Siddh Sutra #219",
                category="marriage_gender",
            )
        if in_trine_from(h_mar, h_mer):
            add_sutra(
                "sutra_female_mercury_mars_trine",
                ("Mercury–Mars Trine (Female Chart) — Trust Guardrails", "বুধ-মঙ্গল ত্রিকোণ (স্ত্রী কুণ্ডলি) — দাম্পত্য বিশ্বাসে স্বচ্ছতা", "बुध-मंगल त्रिकोण (स्त्री कुंडली) — वैवाहिक विश्वास व संवाद"),
                (
                    "Maintain open boundaries, mutual devotion, and calm dialogue so third-party distractions never disturb domestic calm (#234).",
                    "দাম্পত্য সম্পর্কে স্বচ্ছ যোগাযোগ ও পারস্পরিক বিশ্বাসের সীমানা দৃঢ় রাখুন যাতে বাইরের বিভ্রান্তি না আসে (#২৩৪)।",
                    "वैवाहिक जीवन में पूर्ण पारदर्शिता व मधुर संवाद बनाए रखें ताकि किसी बाहरी आकर्षण से तनाव न हो (#234)।",
                ),
                rule_ref="Siddh Sutra #234",
                category="marriage_gender",
            )
        if h_ven and h_jup == ((h_ven % 12) + 1):
            add_sutra(
                "sutra_female_jupiter_2nd_from_venus",
                ("Jupiter 2nd from Venus (Female Chart) — Post-Marriage Rise", "শুক্রের দ্বিতীয়ে বৃহস্পতি — বিবাহের পর সৌভাগ্য উদয়", "शुक्र से द्वितीय गुरु (स्त्री कुंडली) — विवाह पश्चात भाग्योदय"),
                (
                    "Brings steady prosperity, support, and auspicious lifestyle growth after marriage (#193).",
                    "বিবাহের পরপরই আর্থিক সচ্ছলতা, পারিবারিক মর্যাদা ও সৌভাগ্যের দ্রুত উন্নতি ঘটে (#১৯৩)।",
                    "विवाह के पश्चात घर-परिवार में समृद्धि, प्रतिष्ठा और भाग्य में निरंतर उन्नति होती है (#193)।",
                ),
                rule_ref="Siddh Sutra #193",
                category="marriage_gender",
            )
        if s_mar == 4 or h_mar in (6, 8, 12):
            add_sutra(
                "sutra_female_mars_care_ritual",
                ("Challenged Mars (Female Chart) — Physical Vitality & Calm", "মঙ্গল প্রতিকার (স্ত্রী কুণ্ডলি) — শারীরিক উদ্যম ও স্থিরতা", "मंगल संतुलन (स्त्री कुंडली) — ऊर्जा, धैर्य व स्वास्थ्य"),
                (
                    "When Mars sits in tough angles or Cancer, avoid channeling anger inward; steady exercise and quiet grounding uplift vitality (#591).",
                    "মঙ্গল সংবেদনশীল স্থানে থাকলে মানসিক চাপ নিজের ওপর নেবেন না—নিয়মিত শরীরচর্চা ও শান্ত মন তেজ বাড়ায় (#৫৯১)।",
                    "मंगल संवेदनशील स्थिति में होने पर तनाव को मन पर हावी न होने दें—नियमित व्यायाम व धैर्य लाभकारी है (#591)।",
                ),
                rule_ref="Siddh Sutra #591",
                category="marriage_gender",
            )

    if s_ven == 8:
        add_sutra(
            "sutra_venus_scorpio_depth",
            ("Venus in Scorpio — Deep Devotion & Trust Balance", "বৃশ্চিকে শুক্র — গভীর ভালোবাসা ও অধিকারবোধ সংযম", "वृश्चिक में शुक्र — गहरा प्रेम व विश्वास संतुलन"),
            (
                "Creates fierce loyalty and intense affection; replace possessiveness with relaxed mutual trust (#21, #197).",
                "সম্পর্কে গভীর আবেগ ও আনুগত্য দেয়; অতিরিক্ত সন্দেহ বা অধিকারবোধ এড়িয়ে পরস্পরকে বিশ্বাস করলে প্রেম অমর হয় (#২১, #১৯৭)।",
                "रिश्तों में गहरा और तीव्र प्रेम रहता है; अत्यधिक पोजेसिवनेस से बचकर सहज विश्वास रखें (#21, #197)।",
            ),
            rule_ref="Siddh Sutra #21, #197",
            category="marriage_gender",
        )
    if h_jup and h_sun == ((h_jup % 12) + 1):
        add_sutra(
            "sutra_sun_ahead_of_jupiter",
            ("Sun Ahead of Jupiter — Father & Family Fortune Rise", "বৃহস্পতির পরের ভাবে সূর্য — জন্মের পর পরিবারের উত্থান", "बृहस्पति से आगे सूर्य — जन्म के बाद पिता की उन्नति"),
            (
                "Highlights a milestone rise in your father's recognition and family stability beginning shortly after your birth (#29, #196).",
                "আপনার জন্মের পরপরই পিতা ও পরিবারের সামাজিক সম্মান এবং আর্থিক অবস্থার উল্লেখযোগ্য উন্নতি সূচিত হয় (#২৯, #১৯৬)।",
                "आपके जन्म के तुरंत बाद पिता व परिवार के मान-सम्मान और आर्थिक स्थिति में विशेष उन्नति होती है (#29, #196)।",
            ),
            rule_ref="Siddh Sutra #29, #196",
            category="marriage_gender",
        )
    if h_mar and h_ven and h_ket:
        d_mv = (h_ven - h_mar) % 12
        d_mk = (h_ket - h_mar) % 12
        if 0 < d_mk < d_mv <= 5:
            add_sutra(
                "sutra_ketu_between_mars_venus",
                ("Ketu Between Mars & Venus — Conscious Bonding Ritual", "মঙ্গল ও শুক্রের মাঝে কেতু — আন্তরিক সময়দানের প্রয়োজন", "मंगल-शुक्र मध्य केतु — आपसी जुड़ाव हेतु समय दान"),
                (
                    "When Ketu sits along the arc from Mars to Venus, deliberate dates and honest reassurance prevent silent drift (#207).",
                    "মঙ্গল ও শুক্রের মধ্যবর্তী পথে কেতু থাকায় ব্যস্ততার মাঝেও সঙ্গীকে নিয়মিত সময় ও আন্তরিক কথা দেওয়া জরুরি (#২০৭)।",
                    "मंगल और शुक्र के बीच केतु होने से व्यस्तता के बावजूद जीवनसाथी को समय और आत्मीय संवाद अवश्य दें (#207)।",
                ),
                rule_ref="Siddh Sutra #207",
                category="marriage_gender",
            )
    if by_house.get(7):
        h7_p = by_house[7]
        if any(p in h7_p for p in ("Moon", "Mercury", "Venus", "Mars")):
            add_sutra(
                "sutra_7th_partner_temperament_youthful",
                ("7th House Youthful Graha — Lively Partner Demeanor", "সপ্তমে চঞ্চল গ্রহ — প্রাণবন্ত ও তরুণ-মনস্ক সঙ্গী", "सप्तम भाव में चंचल ग्रह — युवा व जीवंत जीवनसाथी"),
                (
                    "Light-natured grahas in the 7th suggest a youthful-spirited, expressive partner who keeps marriage dynamic (#221).",
                    "সপ্তম ভাবে চন্দ্র/বুধ/শুক্র/মঙ্গল থাকায় জীবনসঙ্গীর স্বভাবে চিরতরুণ প্রাণচাঞ্চল্য ও সজীবতা থাকে (#২২১)।",
                    "सप्तम भाव में चंद्र/बुध/शुक्र/मंगल होने से जीवनसाथी युवा, ऊर्जावान व जीवंत स्वभाव का होता है (#221)।",
                ),
                rule_ref="Siddh Sutra #221",
                category="marriage_gender",
            )
        if any(p in h7_p for p in ("Saturn", "Rahu", "Jupiter")):
            add_sutra(
                "sutra_7th_partner_temperament_mature",
                ("7th House Grave Graha — Mature & Grounded Partner", "সপ্তমে গুরুগম্ভীর গ্রহ — পরিপক্ব ও স্থির জীবনসঙ্গী", "सप्तम भाव में गंभीर ग्रह — परिपक्व व जिम्मेदार साथी"),
                (
                    "Grave grahas in the 7th point toward a composed, thoughtful, or age-mature partner with steady commitment (#221).",
                    "সপ্তমে শনি/বৃহস্পতি/রাহু থাকায় জীবনসঙ্গী দায়িত্বশীল, চিন্তাশীল ও পরিণত মানসিকতার হন (#২২১)।",
                    "सप्तम भाव में शनि/गुरु/राहु होने से जीवनसाथी शांत, समझदार व परिपक्व दृष्टिकोण वाला होता है (#221)।",
                ),
                rule_ref="Siddh Sutra #221",
                category="marriage_gender",
            )

    # --- 2c. Classical Navamsa (D9) Vargottama & Spouse/Dharma Synthesis ---
    vargottama = [
        pl for pl in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
        if sign_of(pl) and sign_of(pl) == d9_sign_of(pl)
    ]
    if vargottama:
        v_en = ", ".join(vargottama)
        v_bn = ", ".join(PLANET_LOCAL[p][1] for p in vargottama)
        v_hi = ", ".join(PLANET_LOCAL[p][2] for p in vargottama)
        add_sutra(
            "sutra_d9_vargottama_planets",
            ("Navamsa Vargottama Strength", "নবাংশ (D9) বর্গোত্তম গ্রহ বল", "नवांश (D9) वर्गोत्तम ग्रह बल"),
            (
                f"Vargottama {v_en} (identical sign in D1 & D9) delivers rare authenticity and enduring fruit across its Dasha periods.",
                f"বর্গোত্তম {v_bn} (D1 ও D9 উভয় ছকে এক রাশিতে) নিজ দশা-অন্তর্দশায় স্থায়ী ও গভীর সুফল নিশ্চিত করে।",
                f"वर्गोत्तम {v_hi} (D1 व D9 में समान राशि) अपनी दशा में अत्यंत स्थायी और प्रामाणिक परिणाम देता है।",
            ),
            rule_ref="Classical Navamsa (D9)",
            category="navamsa_d9",
        )
    d9_spouse_p = d9_sign_of("Venus") if not is_female else (d9_sign_of("Jupiter") or d9_sign_of("Mars"))
    d9_spouse_name_tri = PLANET_LOCAL["Venus"] if not is_female else PLANET_LOCAL["Jupiter"]
    d9_7_occupants = [getattr(p, "name", "") for p in d1_planets if d9_house_of(getattr(p, "name", "")) == 7 and getattr(p, "name", "") != "Asc"]
    d9_parts_en: list[str] = []
    d9_parts_bn: list[str] = []
    d9_parts_hi: list[str] = []
    if d9_7_occupants:
        d9_parts_en.append(f"D9 7th house hosts {', '.join(d9_7_occupants)}")
        d9_parts_bn.append(f"নবাংশ সপ্তমে {', '.join(PLANET_LOCAL.get(x, (x, x, x))[1] for x in d9_7_occupants)}")
        d9_parts_hi.append(f"नवांश सप्तम में {', '.join(PLANET_LOCAL.get(x, (x, x, x))[2] for x in d9_7_occupants)}")
    if d9_spouse_p in (2, 7, 12, 4, 9):
        d9_parts_en.append(f"strong {d9_spouse_name_tri[0]} in D9 anchors harmonious post-marriage maturity")
        d9_parts_bn.append(f"D9-এ সবল {d9_spouse_name_tri[1]} বিবাহোত্তর জীবনকে স্থির ও মধুর করে")
        d9_parts_hi.append(f"D9 में बली {d9_spouse_name_tri[2]} विवाह उपरांत जीवन को स्थिर व सुखद बनाता है")
    if not d9_parts_en:
        d9_parts_en.append("D9 planetary maturity emphasizes steady shared dharma in the second half of life")
        d9_parts_bn.append("D9-এর গ্রহাবস্থান জীবনের মধ্যভাগে সহমর্মিতা ও ধৈর্যশীল উন্নতি নির্দেশ করে")
        d9_parts_hi.append("D9 की ग्रह स्थिति मध्य आयु में संतुलित कर्म व दांपत्य परिपक्वता दर्शाती है")
    add_sutra(
        "sutra_d9_marriage_dharma",
        ("Navamsa (D9) Marriage & Maturity Blueprint", "নবাংশ (D9) দাম্পত্য ও পরিণতি", "नवांश (D9) दांपत्य व परिपक्वता"),
        (
            "; ".join(d9_parts_en).capitalize() + ".",
            " — ".join(d9_parts_bn) + "।",
            " — ".join(d9_parts_hi) + "।",
        ),
        rule_ref="Classical Navamsa (D9)",
        category="navamsa_d9",
    )

    # --- 2d. Career & Business Selection Rules (#24, #26, #199, #222, #230, #242, #608) ---
    if h_sat and h_rah == (((h_sat + 9 - 1) % 12) + 1):
        add_sutra(
            "sutra_career_saturn_10th_rahu",
            ("10th Rahu from Saturn — Rise Away from Birthplace", "শনির দশমে রাহু — জন্মস্থানের বাইরে বিশাল উন্নতি", "शनि से दशम राहु — जन्मस्थान से दूर भाग्योदय"),
            (
                "Working in a distant city, multinational network, or abroad triggers rapid career acceleration (#230).",
                "নিজ জন্মস্থানের বাইরে বড় শহর, বহুজাতিক সংস্থা বা বিদেশে কর্মসংস্থান হলে ভাগ্য দ্রুত খুলে যায় (#২৩০)।",
                "जन्मस्थान से दूर बड़े शहर, MNC या विदेश में कार्य करने से करियर में तेज उन्नति होती है (#230)।",
            ),
            rule_ref="Siddh Sutra #230",
            category="career",
        )
    malefics = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
    if all(any(p in malefics for p in by_house.get(hx, [])) for hx in (1, 5, 9)):
        add_sutra(
            "sutra_career_159_malefics_relocate",
            ("1-5-9 Dharma Malefics — Expand Beyond Hometown", "১-৫-৯ ত্রিকোণে কঠোর গ্রহ — বাইরে কর্মক্ষেত্র বিস্তার", "1-5-9 में क्रूर ग्रह — बाहर जाने पर प्रगति"),
            (
                "Venturing beyond hometown horizons converts intense 1-5-9 energy into decisive career authority (#608).",
                "জন্মস্থান বা প্রচলিত গণ্ডির বাইরে গিয়ে নতুন শহরে বা ক্ষেত্রে কাজ করলে দ্রুত প্রতিষ্ঠা মেলে (#৬০৮)।",
                "जन्मभूमि से बाहर नई दिशा या शहर में प्रयास करने से 1-5-9 त्रिकोण की ऊर्जा शिखर पर ले जाती है (#608)।",
            ),
            rule_ref="Siddh Sutra #608",
            category="career",
        )
    if h_sat == 6:
        add_sutra(
            "sutra_career_6th_saturn_nocturnal",
            ("6th House Saturn — Global Shift & Deep Focus Strength", "ষষ্ঠ শনি — আন্তর্জাতিক শিফট ও রাত্রিবলী কর্মক্ষমতা", "षष्ठ शनि — रात्रि/ग्लोबल शिफ्ट कार्य शक्ति"),
            (
                "Shani excels in the 6th through quiet late-evening productivity, global-timezone projects, or structured problem-solving (#199).",
                "সন্ধ্যার পর বা আন্তর্জাতিক টাইমজোন ও গভীর মনোযোগের কাজে ষষ্ঠ শনি অসাধারণ সাফল্য এনে দেয় (#১৯৯)।",
                "छठे भाव का शनि रात्रि/वैश्विक समय क्षेत्र व गहन अनुशासित कार्यशैली में विशेष सफलता दिलाता है (#199)।",
            ),
            rule_ref="Siddh Sutra #199",
            category="career",
        )
    if h_sat == 5 or (h_mon and h_sat and (((h_mon - h_sat) % 12) + 1) in (7, 10)):
        add_sutra(
            "sutra_career_stability_discipline",
            ("Career Continuity — Resist Impulsive Job Switches", "কর্মস্থিরতা সূত্র — হঠকারী চাকরি বদল এড়ান", "करियर स्थिरता — बार-बार बदलाव से बचाव"),
            (
                "Guard professional stability by finishing commitments calmly before switching roles; avoid over-drinking water mid-meal if Saturn sits in the 5th (#24, #26).",
                "হুট করে কাজ না বদলে দীর্ঘমেয়াদি দক্ষতায় স্থির থাকুন; খাওয়ার মাঝে অতিরিক্ত জল পান এড়ালে একাগ্রতা বাড়ে (#২৪, #২৬)।",
                "अधीरता में बार-बार कार्य न बदलें; भोजन के बीच अधिक पानी पीने से बचकर स्थिरता व एकाग्रता बढ़ाएँ (#24, #26)।",
            ),
            rule_ref="Siddh Sutra #24, #26",
            category="career",
        )
    if s_mer == 6 and (same_house("Mercury", "Jupiter") or ((h_jup - h_mer) % 12) == 6):
        add_sutra(
            "sutra_career_vaak_siddhi_yoga",
            ("Vaak Siddhi Yoga — Weighty Advisory Speech", "বাক-সিদ্ধি যোগ — পরামর্শ ও কথার অমোঘ প্রভাব", "वाक् सिद्धि योग — उच्च सलाह व वाणी प्रभाव"),
            (
                "Exalted Mercury touched by Jupiter turns speech and analysis into decisive prophetic clarity—thrives in law, consulting, media, and teaching (#222).",
                "কন্যায় উচ্চস্থ বুধ বৃহস্পতির প্রভাবে বাচিক ও বিশ্লেষণী শক্তির শীর্ষ রূপ দেয়—আইন, পরামর্শ ও শিক্ষায় উজ্জ্বল (#২২২)।",
                "कन्या में उच्च बुध पर गुरु के प्रभाव से वाणी व परामर्श अत्यंत प्रभावी व सत्यसिद्ध होते हैं (#222)।",
            ),
            rule_ref="Siddh Sutra #222",
            category="career",
        )
    h10_sign = ((d1_asc_sign - 1 + 9) % 12) + 1
    if h10_sign == 1:
        add_sutra(
            "sutra_career_10th_aries_ethics",
            ("Aries in 10th — Guard Office Boundaries Calmly", "দশমে মেষ রাশি — কর্মস্থলে পেশাদার সীমারেখা", "दशम में मेष राशि — कार्यस्थल मर्यादा नियम"),
            (
                "High-drive workplace atmospheres can trigger office gossip or romantic drama; clear professionalism protects authority (#242).",
                "কর্মক্ষেত্রে প্রাণবন্ত পরিবেশ থাকলেও পরিষ্কার পেশাদার সীমারেখা বজায় রাখলে সুনাম ও পদোন্নতি সুরক্ষিত থাকে (#২৪২)।",
                "कार्यस्थल में गपशप व व्यर्थ आकर्षण से दूर रहकर स्पष्ट मर्यादा रखना पद और सम्मान की रक्षा करता है (#242)।",
            ),
            rule_ref="Siddh Sutra #242",
            category="career",
        )
    h10_planets = by_house.get(10, [])
    if h10_planets and h10_planets[0] in CAREER_FIELD_BY_PLANET:
        cf_tri = CAREER_FIELD_BY_PLANET[h10_planets[0]]
        add_sutra(
            "sutra_career_10th_house_field",
            ("10th House Career & Business Domain Fit", "দশম ভাব — উপযুক্ত কর্ম ও ব্যবসার ক্ষেত্র", "दशम भाव — उपयुक्त करियर एवं व्यापार क्षेत्र"),
            cf_tri,
            rule_ref="Siddh Career Canon",
            category="career",
        )

    # --- 3. Retrograde Planet Sutras ---
    for p_name, entry in RETROGRADE_SUTRAS.items():
        if is_retro(p_name):
            code, rule_ref, title, desc = entry
            add_sutra(code, title, desc, rule_ref=rule_ref, category="retrograde")

    # --- 4. Foreign Settlement, Past Karma & Subtle House Axis Rules ---
    if sign_of("Jupiter") == 10 or sign_of("Moon") == 9:
        add_sutra(
            "sutra_foreign_wealth_capricorn_sagittarius",
            ("Foreign Income Yoga — Overseas Connections", "বিদেশ থেকে অর্থলাভের প্রবল যোগ", "विदेश से धन व अवसर योग"),
            (
                "Jupiter in Capricorn or Moon in Sagittarius opens revenue and recognition via distant or international channels (#25).",
                "মকরে বৃহস্পতি বা ধনুতে চন্দ্র থাকলে বিদেশ বা দূরবর্তী প্রতিষ্ঠান থেকে আয় ও সুযোগ আসে (#২৫)।",
                "मकर में गुरु या धनु में चंद्र होने से विदेश, सुदूर स्थान या अंतरराष्ट्रीय माध्यम से धन लाभ मिलता है (#25)।",
            ),
            rule_ref="Siddh Sutra #25",
            category="planet_house",
        )

    sat_h = house_of("Saturn")
    if sat_h:
        karma_h = ((sat_h - 2) % 12) + 1
        k_en, k_bn, k_hi = PENDING_KARMA_BY_HOUSE[karma_h]
        add_sutra(
            "sutra_12th_from_saturn_karma",
            ("Past-Life Pending Karma (12th from Saturn)", "শনি থেকে দ্বাদশ — পূর্বকর্মের অবশিষ্ট দায়িত্ব", "शनि से 12वाँ भाव — संचित कर्म दिशा"),
            (
                f"Saturn sits in House {sat_h}; its 12th house (House {karma_h}) highlights resolving karmic duties around {k_en} (#560, #633).",
                f"শনি {sat_h}-ম ভাবে থাকায় তার দ্বাদশ ভাব ({karma_h}-ম ভাব) নির্দেশ করে {k_bn} সংক্রান্ত দায়িত্ব সম্পূর্ণ করতে হবে (#৫৬০, #৬৩৩)।",
                f"शनि {sat_h}वें भाव में होने से उससे 12वाँ ({karma_h}वाँ भाव) {k_hi} के अधूरे कर्म पूर्ण करने का संकेत देता है (#560, #633)।",
            ),
            rule_ref="Siddh Sutra #560, #633",
            category="karak",
        )

    ra_h = house_of("Rahu")
    if ra_h:
        r5_h = ((ra_h + 4 - 1) % 12) + 1
        i_en, i_bn, i_hi = RAHU_5TH_ILLUSION[ra_h]
        add_sutra(
            "sutra_rahu_5th_shortcut_guard",
            ("Rahu's 5th Axis — Avoid Shortcuts in Growth", "রাহু থেকে পঞ্চম ভাব — শর্টকাট ও মোহ সতর্কতা", "राहु से 5वाँ भाव — शॉर्टकट व भ्रम से बचाव"),
            (
                f"Rahu in House {ra_h} activates House {r5_h} as its 5th trine: insist on ethics and patience around {i_en} (#23).",
                f"রাহু {ra_h}-ম ভাবে থাকায় {r5_h}-ম ভাবে শর্টকাট এড়ানো জরুরি: {i_bn} বিষয়ে স্বচ্ছ থাকুন (#২৩)।",
                f"राहु {ra_h}वें भाव में होने से {r5_h}वें भाव में {i_hi} को लेकर शॉर्टकट या दिखावे से बचना शुभ है (#23)।",
            ),
            rule_ref="Siddh Sutra #23",
            category="karak",
        )

    ke_sign = sign_of("Ketu")
    if 1 <= ke_sign <= 12:
        ke_en, ke_bn, ke_hi = KETU_DETACHMENT_BY_SIGN[ke_sign]
        ke_h = house_of("Ketu")
        add_sutra(
            "sutra_ketu_detachment_silence",
            ("Ketu Detachment & Quiet Power", "কেতু প্রভাবে সংযম ও নির্লিপ্ততা", "केतु भाव में मौन व वैराग्य शक्ति"),
            (
                f"With Ketu in House {ke_h} (Sign #{ke_sign}), quiet restraint works best (#561); it fosters {ke_en}.",
                f"কেতু {ke_h}-ম ভাবে থাকায় নীরব ধৈর্য শক্তি বাড়ায় (#৫৬১) এবং {ke_bn} নির্দেশ করে।",
                f"केतु {ke_h}वें भाव में मौन व विनम्रता से बल देता है (#561) तथा {ke_hi} दर्शाता है।",
            ),
            rule_ref="Siddh Sutra #561, #569",
            category="karak",
        )

    h4_planets = by_house.get(4, [])
    if h4_planets:
        p4 = h4_planets[0]
        if p4 in H4_HOME_PROFILE:
            add_sutra(
                "sutra_4th_home_signature",
                ("4th House Dwelling Signature", "চতুর্থ ভাব — গৃহ ও পরিবেশের বৈশিষ্ট্য", "चतुर्थ भाव — निवास व परिवेश संकेत"),
                H4_HOME_PROFILE[p4],
                rule_ref="Siddh Sutra #584",
                category="vastu",
            )
    h11_planets = by_house.get(11, [])
    if h11_planets:
        p11 = h11_planets[0]
        if p11 in H11_SPOUSE_PREFERENCE:
            add_sutra(
                "sutra_11th_spouse_joy",
                ("11th House — Partner's Joy & Leisure Profile", "একাদশ ভাব — সঙ্গীর পছন্দ ও বিনোদন", "एकादश भाव — जीवनसाथी की रुचियाँ व आनंद"),
                H11_SPOUSE_PREFERENCE[p11],
                rule_ref="Siddh Sutra #601",
                category="karak",
            )

    h_mars, h_venus = house_of("Mars"), house_of("Venus")
    if h_mars and h_venus and h_mars != h_venus:
        mars_to_venus = (h_venus - h_mars) % 12
        venus_to_mars = (h_mars - h_venus) % 12
        if mars_to_venus < venus_to_mars:
            p_desc = (
                "Mars reaches Venus sooner by house order: the groom's family side typically initiates the marriage proposal first (#583).",
                "ভাবগত দূরত্বে মঙ্গল আগে শুক্রের দিকে এগোচ্ছে: পাত্রপক্ষ থেকে প্রথম বিবাহের প্রস্তাব আসার সম্ভাবনা বেশি (#৫৮৩)।",
                "भाव दूरी में मंगल शुक्र की ओर पहले पहुँच रहा है: विवाह का पहला प्रस्ताव वर पक्ष की ओर से आने का योग बनता है (#583)।",
            )
        else:
            p_desc = (
                "Venus reaches Mars sooner by house order: the bride's family side typically initiates the marriage proposal first (#583).",
                "ভাবগত দূরত্বে শুক্র আগে মঙ্গলের দিকে এগোচ্ছে: পাত্রীপক্ষ থেকে প্রথম বিবাহের প্রস্তাব আসার সম্ভাবনা বেশি (#৫৮৩)।",
                "भाव दूरी में शुक्र मंगल की ओर पहले पहुँच रहा है: विवाह का पहला प्रस्ताव कन्या पक्ष की ओर से आने का योग बनता है (#583)।",
            )
        add_sutra(
            "sutra_marriage_proposal_initiative",
            ("Venus–Mars Arc — Proposal Initiative", "শুক্র-মঙ্গল দূরত্ব — বিবাহ প্রস্তাবের সূচনা", "शुक्र-मंगल दूरी — विवाह प्रस्ताव की पहल"),
            p_desc,
            rule_ref="Siddh Sutra #583",
            category="karak",
        )

    for h_num in (1, 10, 7, 9, 5, 8, 6):
        sign_num = ((d1_asc_sign - 1 + (h_num - 1)) % 12) + 1
        rule_entry = SIGN_IN_HOUSE_RULES.get(sign_num)
        if rule_entry:
            code_base, rule_ref, t_tri, d_tri = rule_entry
            add_sutra(
                f"{code_base}_h{h_num}",
                tuple(x.format(h=h_num) for x in t_tri),  # type: ignore[arg-type]
                tuple(x.format(h=h_num) for x in d_tri),  # type: ignore[arg-type]
                rule_ref=rule_ref,
                category="sign_house",
            )

    clean_letters = [ch for ch in (native_name or "").upper() if "A" <= ch <= "Z"]
    if clean_letters:
        ch0 = clean_letters[0]
        if ch0 in NAME_INITIAL_SUTRAS:
            n_ref, n_title, n_desc = NAME_INITIAL_SUTRAS[ch0]
            add_sutra(f"sutra_name_init_{ch0}", n_title, n_desc, rule_ref=n_ref, category="name")

    # --- 5. Medical Astrology / Disease Yogas (Preventive Care) ---
    if house_of("Rahu") in (1, 5, 7, 9):
        add_med(
            "med_rahu_1579",
            ("Rahu in Kendra/Trikona — Diagnosis Care", "১/৫/৭/৯-এ রাহু — রোগ নির্ণয়ে সতর্কতা", "1/5/7/9 में राहु — रोग निदान सावधानी"),
            (
                "Health issues may evade early tests (#65, #557); seek thorough diagnostics and second opinions if symptoms persist.",
                "কোনো শারীরিক সমস্যা প্রাথমিক রিপোর্টে ধরা নাও পড়তে পারে; উপসর্গ থাকলে ভালোভাবে পরীক্ষা করান (#৬৫, #৫৫৭)।",
                "बीमारी देर से पकड़ में आ सकती है; लक्षण बने रहने पर पूरी जाँच और दूसरी राय लें (#65, #557)।",
            ),
            rule_ref="Siddh Sutra #65, #557",
        )
    if house_of("Saturn") == 2 or house_of("Rahu") == 2:
        add_med(
            "med_2nd_habits",
            ("2nd House Saturn/Rahu — Clean Habit Discipline", "দ্বিতীয়ে শনি/রাহু — খাদ্যাভ্যাস ও সংযম সতর্কতা", "द्वितीय शनि/राहु — खान-पान व व्यसन सावधानी"),
            (
                "Avoid addictive stimulants or heavy processed food, as the 2nd house links closely to intake habits.",
                "নেশা বা অনিয়মিত খাদ্যাভ্যাস সম্পূর্ণ এড়িয়ে সাত্ত্বিক ও নিয়মিত আহার গ্রহণ করুন।",
                "नशे या अनुचित खान-पान से दूर रहें; द्वितीय भाव में शनि/राहु होने पर शुद्ध सात्विक आहार लाभकारी है।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if same_house("Sun", "Mercury"):
        add_med(
            "med_sun_mercury_bp",
            ("Sun + Mercury — Blood Pressure Care", "সূর্য + বুধ — রক্তচাপ (B.P.) যত্ন", "सूर्य + बुध — ब्लड प्रेशर (B.P.) सावधानी"),
            (
                "Monitor blood pressure and work stress levels periodically.",
                "নিয়মিত রক্তচাপ (B.P.) ও মানসিক চাপের ভারসাম্য বজায় রাখুন।",
                "रक्तचाप (B.P.) और तनाव के स्तर की नियमित जांच व संतुलन बनाए रखें।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if same_house("Sun", "Saturn"):
        add_med(
            "med_sun_saturn_spine",
            ("Sun + Saturn — Cervical & Spine Care", "সূর্য + শনি — সার্ভাইকাল ও মেরুদণ্ডের যত্ন", "सूर्य + शनि — सर्वाइकल व रीढ़ की देखभाल"),
            (
                "Maintain good posture and neck/spine ergonomics (especially if Ketu joins for disc care).",
                "বসার ভঙ্গি ও ঘাড়-মেরুদণ্ডের (সার্ভাইকাল) যত্ন নিন এবং নিয়মিত স্ট্রেচিং করুন।",
                "सही मुद्रा और गर्दन/रीढ़ (सर्वाइकल/डिस्क) की देखभाल व नियमित व्यायाम करें।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if same_house("Saturn", "Moon"):
        add_med(
            "med_vish_yoga",
            ("Saturn + Moon (Vish Yoga) — Mental Balance", "শনি + চন্দ্র (বিষ যোগ) — মানসিক প্রশান্তি", "शनि + चंद्र (विष योग) — मानसिक संतुलन"),
            (
                "Emotional tides require steady routines (#458); meditation, hydration, and light-hearted relaxation keep the mind calm.",
                "মনে অস্থিরতা বা ওঠানামা থাকতে পারে; ধ্যান, পর্যাপ্ত জলপান ও আনন্দময় রুটিন মন স্থির রাখে।",
                "मन में उतार-चढ़ाव या चिंता रह सकती है; ध्यान, पर्याप्त जल और सकारात्मक दिनचर्या लाभकारी है।",
            ),
            rule_ref="Siddh Sutra #458",
        )
    if same_house("Jupiter", "Venus"):
        add_med(
            "med_jupiter_venus_sugar",
            ("Jupiter + Venus — Metabolic & Sugar Care", "গুরু + শুক্র — সুগার ও বিপাক যত্ন", "गुरु + शुक्र — शुगर व मेटाबॉलिक सावधानी"),
            (
                "Keep blood sugar and rich-sweet intake balanced.",
                "রক্তে শর্করা (ডায়াবেটিস) ও মিষ্টি/অতিরিক্ত চর্বিযুক্ত খাবার নিয়ন্ত্রণে রাখুন।",
                "शुगर (डायबिटीज) और मीठे/तले भोजन पर संतुलन बनाए रखें।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if house_of("Jupiter") == 6 or same_house("Jupiter", "Rahu") or same_house("Jupiter", "Ketu"):
        add_med(
            "med_jupiter_liver",
            ("Jupiter 6th / Rahu-Ketu — Liver & Weight Care", "৬ষ্ঠ গুরু / গুরু-রাহু-কেতু — লিভার ও ওজন", "छठे गुरु / गुरु-राहु-केतु — लिवर व वजन"),
            (
                "Support liver wellness and balanced body weight with clean meals and regular walking (#64).",
                "লিভারের সুস্থতা ও সঠিক ওজন বজায় রাখতে হালকা ও পরিচ্ছন্ন খাবার খান (#৬৪)।",
                "लिवर स्वास्थ्य और वजन संतुलन के लिए सात्विक व हल्का आहार लें (#64)।",
            ),
            rule_ref="Siddh Sutra #64",
        )
    if same_house("Mercury", "Moon"):
        add_med(
            "med_mercury_moon_thyroid",
            ("Mercury + Moon — Thyroid Care", "বুধ + চন্দ্র — থাইরয়েড যত্ন", "बुध + चंद्र — थायरॉइड सावधानी"),
            (
                "Keep thyroid panels and sleep rhythm checked periodically.",
                "থাইরয়েড স্বাস্থ্য ও ঘুমের নিয়মানুবর্তিতার দিকে নজর রাখুন।",
                "थायरॉइड स्वास्थ्य और नींद की नियमितता का ध्यान रखें।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if same_house("Mercury", "Rahu"):
        add_med(
            "med_mercury_rahu_navel",
            ("Mercury + Rahu — Core & Gut Comfort", "বুধ + রাহু — নাভি ও হজম যত্ন", "बुध + राहु — नाभि क्षेत्र व पाचन देखभाल"),
            (
                "Support core abdominal comfort with warm, freshly cooked meals and steady hydration.",
                "নাভি ও পেটের সুস্থতার জন্য টাটকা ও সহজপাচ্য খাবার খান।",
                "नाभि व उदर स्वास्थ्य हेतु ताजा व सुपाच्य आहार नियमित रखें।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if same_house("Mars", "Rahu"):
        add_med(
            "med_mars_rahu_blood",
            ("Mars + Rahu — Blood & Immunity Care", "মঙ্গল + রাহু — রক্ত ও রোগপ্রতিরোধ", "मंगल + राहु — रक्त संबंधी सावधानी"),
            (
                "Watch blood parameters and oral alignment (#454), and avoid impulsive physical risks.",
                "রক্ত-সংক্রান্ত পরীক্ষা ও শারীরিক নিরাপত্তার বিষয়ে সচেতন থাকুন।",
                "रक्त स्वास्थ्य की जांच और शारीरिक सुरक्षा का ध्यान रखें।",
            ),
            rule_ref="Siddh Sutra #454",
        )
    if same_house("Mars", "Jupiter"):
        add_med(
            "med_mars_jupiter_surgical",
            ("Mars + Jupiter — Surgical Precision Indicator", "মঙ্গল + বৃহস্পতি — শল্যচিকিৎসা সতর্কতা", "मंगल + गुरु — शल्य चिकित्सा संवेदनशीलता"),
            (
                "Traditional medical astrology links Mars-Jupiter to C-section or surgical interventions (#632); maintain regular preventive checkups.",
                "চিকিৎসা জ্যোতিষে এই যোগ শল্যচিকিৎসা বা সিজারিয়ান প্রসবের সাথে যুক্ত (#৬৩২); নিয়মিত স্বাস্থ্য পরীক্ষা রাখুন।",
                "चिकित्सा ज्योतिष में यह युति शल्यक्रिया या सी-सेक्शन प्रसव का संकेत देती है (#632); नियमित परामर्श लें।",
            ),
            rule_ref="Siddh Sutra #632",
        )
    if house_of("Saturn") == 4:
        add_med(
            "med_saturn_4th_stomach",
            ("4th House Saturn — Stomach & Digestion Care", "চতুর্থ শনি — পেট ও গ্যাসের যত্ন", "चतुर्थ शनि — उदर व पाचन सावधानी"),
            (
                "Avoid heavy, late dinners; warm water and disciplined meal times protect gastric wellness.",
                "রাতে ভারী খাবার এড়িয়ে চলুন ও নির্দিষ্ট সময়ে হালকা আহার গ্রহণ করুন।",
                "रात्रि में भारी भोजन से बचें व समय पर सादा भोजन कर उदर स्वस्थ रखें।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if house_of("Ketu") in (2, 3, 5):
        kh = house_of("Ketu")
        k_area = (
            ("Throat & Early Hair Care", "গলা ও অকালপক্ব চুলের যত্ন", "गले व बालों की देखभाल")
            if kh == 2
            else ("Ear & Skin Hygiene", "কান ও ত্বকের পরিচ্ছন্নতা", "कान व त्वचा स्वास्थ्य")
            if kh == 3
            else ("Maternal & Prenatal Wellness Care", "গর্ভাবস্থায় বিশেষ যত্ন ও পরামর্শ", "मातृ एवं प्रसवपूर्व देखभाल")
        )
        add_med(
            f"med_ketu_{kh}th",
            (f"Ketu House {kh} — {k_area[0]}", f"{kh}-ম কেতু — {k_area[1]}", f"{kh}वें केतु — {k_area[2]}"),
            (
                "Preventive medical vigilance and gentle lifestyle habits support this sensitive area well.",
                "সচেতন স্বাস্থ্যবিধি ও চিকিৎসকের নিয়মিত পরামর্শ এই অংশের সুরক্ষা দেয়।",
                "नियमित स्वास्थ्य जागरूकता और चिकित्सक परामर्श इस क्षेत्र को सुरक्षित रखता है।",
            ),
            rule_ref="Siddh Sutra Canon",
        )
    if house_of("Moon") in (6, 8, 12) or same_house("Moon", "Rahu"):
        add_med(
            "med_moon_hydration_vitamin",
            ("Moon Vulnerability — Hydration & Vitamin Balance", "চন্দ্র দুর্বলতা — জলপান ও ভিটামিন ডি যত্ন", "चंद्र संवेदनशीलता — जल व विटामिन संतुलन"),
            (
                "Keep daily water intake ample and monitor Vitamin D / sleep hygiene (#67, #660).",
                "পর্যাপ্ত পরিমাণে জল পান করুন এবং ভিটামিন ডি ও ঘুমের নিয়মানুবর্তিতা বজায় রাখুন (#৬৭, #৬৬০)।",
                "पर्याप्त पानी पिएँ और विटामिन डी व नींद की नियमितता का ध्यान रखें (#67, #660)।",
            ),
            rule_ref="Siddh Sutra #67, #660",
        )

    # --- 6. Targeted Classical Remedies ---
    if house_of("Sun") in (6, 8, 12) or same_house("Sun", "Saturn") or same_house("Sun", "Rahu") or sign_of("Sun") == 7:
        add_remedy(
            "rem_sun_arghya_43",
            "Sun",
            ("Sun 43-Day Copper Arghya (Career/Govt)", "সূর্য ৪৩ দিনের তাম্র অর্ঘ্য (কর্ম ও পদোন্নতি)", "सूर्य 43-दिवसीय ताम्र अर्घ्य (प्रमोशन/सरकारी कार्य)"),
            (
                "Offer water in a copper vessel mixed with whole rice (akshat) and a little jaggery to the rising Sun for 43 consecutive days.",
                "টানা ৪৩ দিন তামার ঘটিতে বিশুদ্ধ জল, গোটা চাল (অক্ষত) ও সামান্য গুড় মিশিয়ে উদিত সূর্যকে অর্ঘ্য দিন।",
                "लगातार 43 दिनों तक तांबे के लोटे में जल, साबुत चावल (अक्षत) और थोड़ा गुड़ मिलाकर उगते सूर्य को अर्घ्य दें।",
            ),
            rule_ref="Siddh Sutra #1104-1105",
        )
    if house_of("Mars") in (1, 4, 7, 8, 12) or sign_of("Mars") == 4:
        add_remedy(
            "rem_mars_kitchen_exercise",
            "Mars",
            ("Mars Grounding & Hanuman Seva", "মঙ্গল শান্তি ও হনুমান সেবা", "मंगल सुधार व हनुमान जी उपाय"),
            (
                "Eat warm meals seated on the floor in the kitchen, do regular physical exercise/gym, and offer jasmine-oil orange sindoor to Hanuman ji on Tuesdays.",
                "রান্নাঘরে মাটিতে বসে গরম খাবার খান, নিয়মিত শরীরচর্চা করুন এবং মঙ্গলবার হনুমানজিকে সিঁদুর-জুঁই তেল ও গুড়-ছোলা অর্পণ করুন।",
                "रसोई में जमीन पर बैठकर गरम भोजन करें, नियमित व्यायाम/जिम करें और मंगलवार को हनुमान जी को सिंदूर-चोला चढ़ाएँ।",
            ),
            rule_ref="Siddh Sutra #1106-1112",
        )
    if house_of("Moon") in (6, 8, 10, 12) or same_house("Saturn", "Moon") or same_house("Moon", "Rahu"):
        add_remedy(
            "rem_moon_silver_water",
            "Moon",
            ("Moon Soothing Remedies (Silver Glass & Shiva Puja)", "চন্দ্র শান্তির উপায় (রুপোর গ্লাস ও শিব পূজা)", "चंद्रमा शांति उपाय (चांदी का गिलास व शिव पूजा)"),
            (
                "Drink morning water from a silver glass, conserve household water (fix leaking taps), serve mother/elderly women, and offer raw milk + water to Shiva on Mondays. Avoid cold milk at night if Moon is in 6th/10th.",
                "সকালে রুপোর গ্লাসে জল পান করুন, বাড়িতে জলের অপচয় রোধ করুন, মায়ের আশীর্বাদ নিন ও সোমবার শিবলিঙ্গে কাঁচা দুধ-জল দিন (৬ষ্ঠ/১০ম চন্দ্রে রাতে ঠান্ডা দুধ এড়ান)।",
                "सुबह चांदी के गिलास में पानी पिएँ, जल की बर्बादी रोकें, माता की सेवा करें और सोमवार को शिवलिंग पर कच्चा दूध व जल चढ़ाएँ (6ठे/10वें चंद्र में रात को दूध से बचें)।",
            ),
            rule_ref="Siddh Sutra #1113-1123",
        )
    if house_of("Saturn") in (1, 3, 6, 8, 11, 12) or same_house("Saturn", "Moon") or is_retro("Saturn"):
        add_remedy(
            "rem_saturn_footwear_seva",
            "Saturn",
            ("Saturn Footwear Seva & Clean Shoes", "শনি শান্তি — মন্দির/গুরুদ্বারে জুতো সেবা ও পরিচ্ছন্ন জুতো", "शनि उपाय — मंदिर/गुरुद्वारे में जूता सेवा व स्वच्छता"),
            (
                "Keep personal footwear clean (#626) and perform selfless service arranging/cleaning devotees' footwear at a Gurudwara or temple.",
                "নিজের জুতো সর্বদা পরিষ্কার রাখুন (#৬২৬) এবং গুরুদ্বার বা মন্দিরে ভক্তদের জুতো গুছিয়ে রাখার নিঃস্বার্থ সেবা করুন।",
                "अपने जूते-चप्पल साफ व व्यवस्थित रखें (#626) और गुरुद्वारे या मंदिर में श्रद्धालुओं के जूतों की निष्काम सेवा करें।",
            ),
            rule_ref="Siddh Sutra #626, #1128-1130",
        )
    if house_of("Mercury") in (6, 8, 12) or sign_of("Mercury") == 12 or same_house("Mercury", "Rahu"):
        add_remedy(
            "rem_mercury_pen_care",
            "Mercury",
            ("Mercury Protection — Mindful Pen Use & Nasal Purity", "বুধ সুরক্ষা — কলম দান বর্জন ও নাসিকা পরিচ্ছন্নতা", "बुध रक्षा — कलम दान से बचें व नाक साफ रखें"),
            (
                "Avoid gifting or donating pens casually when Mercury is challenged (#27), and keep nasal passages clean for Jupiter-Mercury synergy (#564).",
                "বুধ দুর্বল বা পীড়িত থাকলে কাউকে পেন বা কলম দান করবেন না (#২৭) এবং নাক সর্বদা পরিষ্কার রাখুন (#৫৬৪)।",
                "बुध पीड़ित होने पर किसी को पेन या कलम दान न करें (#27) और नाक सदैव स्वच्छ रखें (#564)।",
            ),
            rule_ref="Siddh Sutra #27, #564",
        )
    if house_of("Saturn") in (2, 11, 12) or house_of("Moon") in (3, 8, 12) or house_of("Venus") == 12 or d1_asc_sign == 12:
        add_remedy(
            "rem_wealth_west_piggybank",
            "Wealth",
            ("Wealth Retention — 43-Day West Clay Piggy Bank", "ধন সঞ্চয় — পশ্চিম দিকে ৪৩ দিনের মাটির ভাঁড়", "धन संचय — पश्चिम दिशा मिट्टी गुल्लक उपाय"),
            (
                "Keep a clay piggy bank in the West zone of your home, save a small amount daily for 43 days, then gift sweets/useful items to young children or help your sister.",
                "ঘরের পশ্চিম দিকে একটি মাটির ভাঁড় রেখে টানা ৪৩ দিন অল্প করে টাকা জমান এবং পরে তা দিয়ে ছোট শিশুদের মিষ্টি/উপহার দিন বা বোনকে সাহায্য করুন।",
                "घर की पश्चिम दिशा में मिट्टी का गुल्लक रखकर 43 दिन तक प्रतिदिन कुछ धन डालें, फिर उससे छोटे बच्चों को मिठाई/उपहार दें या बहन की सहायता करें।",
            ),
            rule_ref="Siddh Sutra #1124-1127",
        )

    # --- 7. Universal & Chart-Triggered Astro-Vastu Correlates ---
    add_vastu(
        "vastu_ne_jupiter",
        ("North-East (Ishan Kon) = Jupiter & Health Purity", "ঈশান কোণ (North-East) = বৃহস্পতি ও স্বাস্থ্যের শুদ্ধতা", "ईशान कोण (North-East) = गुरु और स्वास्थ्य शुद्धता"),
        (
            "Keep clean drinking water/purifier in the North-East to support Jupiter & wealth flow; never store medicines, heavy stairs (#523), or shoes in the North-East.",
            "ঈশান কোণে পরিষ্কার পানীয় জল/পিউরিফায়ার রাখলে বৃহস্পতি ও ধনপ্রবাহ বাড়ে; ঈশান কোণে ওষুধ বা ভারী সিঁড়ি রাখবেন না।",
            "ईशान कोण में स्वच्छ जल रखने से गुरु व धन प्रवाह बढ़ता है; इस कोने में दवाइयाँ, सीढ़ी या भारी सामान न रखें।",
        ),
        rule_ref="Siddh Sutra #523, #546",
    )
    add_vastu(
        "vastu_bedroom_door_cooking",
        ("Bedroom Mirror, Cooking East & Door Threshold", "শয়নকক্ষের আয়না, পূর্বমুখী রান্না ও উঁচু চৌকাঠ", "शयनकक्ष दर्पण, पूर्वमुखी रसोई व ऊँची चौखट"),
        (
            "Face East while cooking (#547), keep mirrors from reflecting the sleeping bed (#528), maintain a slightly raised doorstep (#529), and oil creaking hinges (#530).",
            "রান্না করার সময় পূর্ব দিকে মুখ রাখুন (#৫৪৭), বিছানার সামনে আয়না ঢেকে রাখুন (#৫২৮), উঁচু চৌকাঠ ও শব্দহীন দরজা বজায় রাখুন।",
            "भोजन पकाते समय पूर्व की ओर मुख रखें (#547), बिस्तर के सामने शीशा न हो (#528), चौखट ऊँची रखें व दरवाजे से चूँ-चूँ न हो।",
        ),
        rule_ref="Siddh Sutra #528-530, #547",
    )
    add_vastu(
        "vastu_bathroom_slippers",
        ("Bathroom Hygiene — Dedicated Slippers (Rahu Control)", "বাথরুমে আলাদা চপ্পল — রাহু নিয়ন্ত্রণ", "बाथरूम चप्पल नियम — राहु संतुलन"),
        (
            "Never enter the bathroom barefoot; keeping dedicated bathroom footwear calms Rahu distortions (#31).",
            "কখনো খালি পায়ে বাথরুমে ঢুকবেন না—আলাদা স্লিপার ব্যবহার করলে রাহু দোষ প্রশমিত হয় (#৩১)।",
            "बाथरूम में कभी नंगे पैर न जाएँ; अलग स्लिपर के उपयोग से राहु का अशुभ प्रभाव शांत होता है (#31)।",
        ),
        rule_ref="Siddh Sutra #31",
    )
    if same_house("Saturn", "Moon") or same_house("Moon", "Mars"):
        add_vastu(
            "vastu_saturn_moon_damp",
            ("Saturn/Mars–Moon — Repair Wall Dampness Promptly", "শনি/মঙ্গল-চন্দ্র যুতি — ঘরের ড্যাম্প/সিলন মেরামত", "शनि/मंगल-चंद्र युति — सीलन व रिसाव की मरम्मत"),
            (
                "This conjunction often mirrors wall dampness or pipe seepage; repairing leaks promptly restores domestic tranquility (#76, #458).",
                "এই যুতির প্রভাবে দেওয়ালে ড্যাম্প বা জলের লিকেজ থাকতে পারে; দ্রুত মেরামত করলে শান্তি ও আর্থিক প্রবাহ ফেরে।",
                "इस युति में घर की दीवारों में सीलन रह सकती है; रिसाव को तुरंत ठीक कराने से सुख बढ़ता है।",
            ),
            rule_ref="Siddh Sutra #76, #458",
        )
    if house_of("Rahu") == 2 or same_house("Sun", "Rahu"):
        add_vastu(
            "vastu_rahu_kitchen_declutter",
            ("Kitchen Freshness & Decluttered Workspace", "ফ্রিজ/রান্নাঘরের সতেজতা ও পরিপাটি কর্মস্থল", "रसोई स्वच्छता व व्यवस्थित कार्यस्थान"),
            (
                "Keep your refrigerator free of stale leftovers (#30) and clear clutter around your desk/room (#75) so stagnant Rahu energy cannot stall progress.",
                "ফ্রিজে বাসি খাবার জমতে দেবেন না (#৩০) এবং ঘর ও কাজের টেবিল পরিপাটি রাখুন—এতে আটকে থাকা কাজ গতি পাবে (#৭৫)।",
                "फ्रिज में बासी भोजन न रखें (#30) और काम व रहने की जगह साफ-सुथरी रखें ताकि रुके कार्य गति पकड़ें (#75)।",
            ),
            rule_ref="Siddh Sutra #30, #75",
        )

    return {
        "sutras": sutras,
        "medical_yogas": medical_yogas,
        "remedies": remedies,
        "astro_vastu": astro_vastu,
        "birth_time_sun_check": sun_check,
    }


# ---------------------------------------------------------------------------
# Bhrigu Nandi Nadi (BNN) transit overlays
#
# BNN reads transits sign to sign: a transiting planet "touches" a natal planet
# when it stands in the same sign, a trine (5th/9th), the 7th, the 2nd/12th or
# the 3rd/11th from it. Jupiter and Saturn effects on the strong links come
# word for word from the client's canon (tables above). Mars, Venus, Rahu and
# Ketu, and the weaker 2/12 and 3/11 links, are read from standard BNN
# significations: what the transiting planet does x what the natal planet
# stands for. Life-event triggers below use only the client's own rules.
# ---------------------------------------------------------------------------

TRANSIT_PLANETS: tuple[str, ...] = ("Jupiter", "Saturn", "Mars", "Venus", "Rahu", "Ketu")
NATAL_PLANETS: tuple[str, ...] = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu",
)
NODES = frozenset({"Rahu", "Ketu"})

PLANET_LOCAL: dict[str, tuple[str, str, str]] = {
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

# Bengali possessive ("of Mars" = মঙ্গলের, "of Rahu" = রাহুর).
PLANET_BN_GENITIVE: dict[str, str] = {
    "Sun": "সূর্যের",
    "Moon": "চন্দ্রের",
    "Mars": "মঙ্গলের",
    "Mercury": "বুধের",
    "Jupiter": "বৃহস্পতির",
    "Venus": "শুক্রের",
    "Saturn": "শনির",
    "Rahu": "রাহুর",
    "Ketu": "কেতুর",
}

# Sign distance from the natal planet to the transiting planet (1 = same sign).
# code, strength, label (en, bn, hi), lead-in for the effect (en, bn, hi)
BNN_RELATIONS: dict[int, tuple[str, str, tuple[str, str, str], tuple[str, str, str]]] = {
    1: ("conjunction", "strong", ("Conjunction (1/1)", "যুতি (১/১)", "युति (1/1)"), ("", "", "")),
    5: ("5/9", "strong", ("Trine (5th, 1-5-9)", "ত্রিকোণ (৫ম, ১-৫-৯)", "त्रिकोण (5वाँ, 1-5-9)"), ("", "", "")),
    9: ("5/9", "strong", ("Trine (9th, 1-5-9)", "ত্রিকোণ (৯ম, ১-৫-৯)", "त्रिकोण (9वाँ, 1-5-9)"), ("", "", "")),
    7: ("1/7", "strong", ("Opposition (1/7)", "সম্মুখ (১/৭)", "सम्मुख (1/7)"), ("", "", "")),
    2: (
        "2/12", "moderate",
        ("2nd from natal (ahead)", "জন্মকালীন গ্রহের ২য় (সামনে)", "जन्म ग्रह से 2रा (आगे)"),
        ("Coming phase: ", "আসন্ন পর্যায়: ", "आगामी चरण: "),
    ),
    12: (
        "2/12", "moderate",
        ("12th from natal (behind)", "জন্মকালীন গ্রহের ১২তম (পেছনে)", "जन्म ग्रह से 12वाँ (पीछे)"),
        (
            "From behind (expenses, preparation or work in the background): ",
            "পেছন থেকে (খরচ, প্রস্তুতি বা আড়ালের কাজ): ",
            "पीछे से (खर्च, तैयारी या पर्दे के पीछे का काम): ",
        ),
    ),
    3: (
        "3/11", "mild",
        ("3rd from natal (effort)", "জন্মকালীন গ্রহের ৩য় (উদ্যোগ)", "जन्म ग्रह से 3रा (प्रयास)"),
        ("Through effort and initiative: ", "পরিশ্রম ও উদ্যোগের মাধ্যমে: ", "प्रयास और पहल से: "),
    ),
    11: (
        "3/11", "mild",
        ("11th from natal (gain)", "জন্মকালীন গ্রহের ১১তম (লাভ)", "जन्म ग्रह से 11वाँ (लाभ)"),
        ("Through gains and support: ", "লাভ ও সহায়তার মাধ্যমে: ", "लाभ और सहयोग से: "),
    ),
}
SADE_SATI_DISTANCES = frozenset({12, 1, 2})
STRENGTH_ORDER = {"strong": 0, "moderate": 1, "mild": 2}
STRENGTH_LOCAL = {
    "strong": ("Strong", "প্রবল", "प्रबल"),
    "moderate": ("Moderate", "মধ্যম", "मध्यम"),
    "mild": ("Mild", "মৃদু", "हल्का"),
}

# What each transiting planet does when it touches a natal planet (BNN).
TRANSIT_NATURE: dict[str, tuple[str, str, str]] = {
    "Jupiter": (
        "growth, blessings and good fortune",
        "বৃদ্ধি, আশীর্বাদ ও সৌভাগ্য",
        "वृद्धि, आशीर्वाद और सौभाग्य",
    ),
    "Saturn": (
        "delays, responsibility and hard work that bring lasting results",
        "বিলম্ব, দায়িত্ব ও কঠোর পরিশ্রম, যার ফল স্থায়ী",
        "विलंब, जिम्मेदारी और कड़ी मेहनत, जिसका फल स्थायी होता है",
    ),
    "Mars": (
        "quick action and energy; take care against haste, quarrels, cuts or injury, "
        "blood-related trouble or surgery; land and property matters also move",
        "দ্রুত পদক্ষেপ ও উদ্যম; তাড়াহুড়ো, বিবাদ, কাটা-ছেঁড়া বা চোট, রক্ত-সংক্রান্ত সমস্যা "
        "বা অস্ত্রোপচারে সতর্কতা; জমি ও সম্পত্তির কাজও এগোয়",
        "तेज़ कार्य और ऊर्जा; जल्दबाज़ी, विवाद, चोट या कट, रक्त संबंधी परेशानी या सर्जरी से "
        "सावधान; भूमि और संपत्ति के काम भी आगे बढ़ते हैं",
    ),
    "Venus": (
        "love, attraction, comforts, luxury and money coming in",
        "প্রেম, আকর্ষণ, আরাম, বিলাসিতা ও অর্থাগম",
        "प्रेम, आकर्षण, सुख-सुविधा, विलासिता और धन आगमन",
    ),
    "Rahu": (
        "sudden, unusual or foreign developments; desires grow, and so can confusion or illusion",
        "আকস্মিক, অপ্রচলিত বা বিদেশ-সংক্রান্ত ঘটনা; আকাঙ্ক্ষা বাড়ে, সাথে বিভ্রান্তি বা মোহও",
        "अचानक, असामान्य या विदेश से जुड़ी घटनाएँ; इच्छाएँ बढ़ती हैं, साथ में भ्रम या माया भी",
    ),
    "Ketu": (
        "detachment, separation or loss and a spiritual turn; take care of nerves, joints "
        "or minor surgery",
        "নির্লিপ্ততা, বিচ্ছেদ বা ক্ষতি এবং আধ্যাত্মিক মোড়; স্নায়ু, গাঁট বা ছোট অস্ত্রোপচারে সতর্কতা",
        "वैराग्य, अलगाव या हानि और आध्यात्मिक मोड़; नसों, जोड़ों या छोटी सर्जरी में सावधानी",
    ),
}

# What each natal planet stands for in BNN (karakatva), gender-aware where BNN is.
_KARAKA_BASE: dict[str, tuple[str, str, str]] = {
    "Sun": ("father, authority, government and reputation", "পিতা, কর্তৃত্ব, সরকার ও সুনাম", "पिता, अधिकार, सरकार और प्रतिष्ठा"),
    "Moon": (
        "mother, mind, home, travel or change of place",
        "মাতা, মন, গৃহ, ভ্রমণ বা স্থান পরিবর্তন",
        "माता, मन, घर, यात्रा या स्थान परिवर्तन",
    ),
    "Mars": ("brothers, land and property, courage", "ভাই, জমি ও সম্পত্তি, সাহস", "भाई, भूमि व संपत्ति, साहस"),
    "Mercury": (
        "education, friends, business and communication",
        "শিক্ষা, বন্ধু, ব্যবসা ও যোগাযোগ",
        "शिक्षा, मित्र, व्यापार और संचार",
    ),
    "Jupiter": ("wisdom, children, teachers and fortune", "জ্ঞান, সন্তান, গুরু ও ভাগ্য", "ज्ञान, संतान, गुरु और भाग्य"),
    "Venus": ("wealth, vehicles, comforts and luxury", "ধন, বাহন, আরাম ও বিলাসিতা", "धन, वाहन, सुख-सुविधा और विलासिता"),
    "Saturn": (
        "career and karma, workplace and long-term duties",
        "কর্মজীবন ও কর্ম, কর্মস্থল ও দীর্ঘমেয়াদি দায়িত্ব",
        "करियर और कर्म, कार्यस्थल और दीर्घकालिक दायित्व",
    ),
    "Rahu": (
        "foreign links, ambition, technology and unconventional matters",
        "বিদেশ-যোগ, উচ্চাকাঙ্ক্ষা, প্রযুক্তি ও অপ্রচলিত বিষয়",
        "विदेश संबंध, महत्वाकांक्षा, तकनीक और अपरंपरागत विषय",
    ),
    "Ketu": (
        "spirituality, detachment, past karma and hidden matters",
        "আধ্যাত্মিকতা, নির্লিপ্ততা, পূর্বকর্ম ও গোপন বিষয়",
        "आध्यात्म, वैराग्य, पूर्व कर्म और गुप्त विषय",
    ),
}
# BNN: Jupiter is the native in a man's chart, Venus the wife; in a woman's
# chart Venus is the native and Mars the husband.
_KARAKA_GENDER: dict[tuple[str, str], tuple[str, str, str]] = {
    ("Jupiter", "male"): ("self (jeeva)", "নিজে (জীব)", "स्वयं (जीव)"),
    ("Venus", "male"): ("wife or partner", "স্ত্রী বা সঙ্গী", "पत्नी या जीवनसाथी"),
    ("Venus", "female"): ("self", "নিজে", "स्वयं"),
    ("Mars", "female"): ("husband", "স্বামী", "पति"),
}


def natal_karakas(planet: str, gender: str, lang: str) -> str:
    base = _pick(lang, *_KARAKA_BASE[planet])
    extra = _KARAKA_GENDER.get((planet, gender))
    return f"{_pick(lang, *extra)}, {base}" if extra else base


def bnn_relation(transit_sign: int, natal_sign: int) -> int | None:
    """Sign distance (1-12) from natal to transit when BNN counts it as a link, else None."""
    if not (1 <= transit_sign <= 12 and 1 <= natal_sign <= 12):
        return None
    distance = (transit_sign - natal_sign) % 12 + 1
    return distance if distance in BNN_RELATIONS else None


def _overlay_effect(transit: str, natal: str, distance: int, gender: str, lang: str) -> tuple[str, str]:
    """Effect text and its source for one transit-natal link."""
    code, strength, _, lead_in = BNN_RELATIONS[distance]
    canon = (
        JUPITER_NATAL_PLANET_EFFECTS if transit == "Jupiter"
        else SATURN_NATAL_PLANET_EFFECTS if transit == "Saturn"
        else None
    )
    if transit == "Saturn" and natal == "Moon":
        # The canon labels this entry Sade Sati, which is Saturn in the 12th,
        # 1st or 2nd sign from the natal Moon, and nothing else.
        if distance in SADE_SATI_DISTANCES:
            return _pick(lang, *SATURN_NATAL_PLANET_EFFECTS["Moon"]), "client_canon"
    elif canon is not None and strength == "strong" and natal in canon:
        # Client note under the transit events: "TRINE PAR YA 1/7 PAR BI TRANSIT".
        return _pick(lang, *canon[natal]), "client_canon"

    nature = _pick(lang, *TRANSIT_NATURE[transit])
    karakas = natal_karakas(natal, gender, lang)
    natal_name = _pick(lang, *PLANET_LOCAL[natal])
    prefix = _pick(lang, *lead_in)
    if lang == "bn":
        text = f"{prefix}{nature} — জন্মকালীন {PLANET_BN_GENITIVE[natal]} বিষয়ে: {karakas}।"
    elif lang == "hi":
        text = f"{prefix}{nature} — जन्मकालीन {natal_name} के विषय: {karakas}।"
    else:
        body = nature if prefix else nature[:1].upper() + nature[1:]
        text = f"{prefix}{body}, touching natal {natal_name}: {karakas}."
    return text, "bnn"


# Life events from the client's canon ("EVENT — JUPITER TRANSIT ON LAGAN KUNDALI
# PLANETS" and the transit health rules). Marriage explicitly counts trine and
# 1/7 ("TRINE PAR YA 1/7 PAR BI TRANSIT"); the other events read "over" the
# natal planet, i.e. the same sign.
MARRIAGE_RELATIONS = frozenset({1, 5, 7, 9})
OVER = frozenset({1})


def _house_from(asc_sign: int, sign: int) -> int:
    return (sign - asc_sign) % 12 + 1


def _localize_overlay_trigger(trig: str, lang: str) -> str:
    if lang == "en" or not trig:
        return trig
    out = trig
    for p_en, p_tri in PLANET_LOCAL.items():
        repl = _pick(lang, *p_tri)
        out = out.replace(f"Natal {p_en}", f"{'জন্ম ' if lang == 'bn' else 'जन्म '}{repl}")
        out = out.replace(p_en, repl)
    if lang == "bn":
        out = (
            out.replace("Lagna", "লগ্ন")
            .replace("Leo", "সিংহ")
            .replace("Cancer", "কর্কট")
            .replace("5th house", "৫ম ভাব")
            .replace("10th house", "১০ম ভাব")
            .replace("11th house", "১১শ ভাব")
            .replace("in transit", "গোচরে")
            .replace("(conjunction)", "(যুতি)")
            .replace("(5/9)", "(৫/৯ ত্রিকোণ)")
            .replace("(1/7)", "(১/৭ সমসপ্তম)")
            .replace("(Vakri Karma)", "(বক্রী পূর্ব-কর্ম)")
        )
    else:
        out = (
            out.replace("Lagna", "लग्न")
            .replace("Leo", "सिंह")
            .replace("Cancer", "कर्क")
            .replace("5th house", "5वाँ भाव")
            .replace("10th house", "10वाँ भाव")
            .replace("11th house", "11वाँ भाव")
            .replace("in transit", "गोचर में")
            .replace("(conjunction)", "(युति)")
            .replace("(5/9)", "(5/9 त्रिकोण)")
            .replace("(1/7)", "(1/7 समसप्तक)")
            .replace("(Vakri Karma)", "(वक्री पूर्व-कर्म)")
        )
    return out


def evaluate_lagna_gochar_overlays(
    *,
    d1_planets: list[Any],
    transit_positions: dict[str, dict[str, Any]],
    gender: str = "male",
    language: str = "en",
) -> dict[str, Any]:
    """BNN transit overlays of Jupiter, Saturn, Mars, Venus, Rahu and Ketu on the
    natal Lagna-chart planets (1/1, 1-5-9, 1/7, 2/12, 3/11), plus the client's
    life-event triggers.

    Returns per-planet overlay lists (`jupiter_overlays` ... `ketu_overlays`),
    `all_overlays` (strongest first) and `event_triggers`.
    """
    lang = language if language in ("en", "bn", "hi") else "en"
    sex = gender if gender in ("male", "female") else "other"

    def transit_sign(name: str) -> int:
        try:
            value = int((transit_positions.get(name) or {}).get("sign_num", 0) or 0)
        except (TypeError, ValueError):
            return 0
        return value if 1 <= value <= 12 else 0

    natal: dict[str, int] = {}
    natal_deg: dict[str, float] = {}
    natal_retro: set[str] = set()
    asc_sign = 0
    for p in d1_planets:
        name = getattr(p, "name", "")
        try:
            s_num = int(getattr(p, "sign_num", 0) or 0)
        except (TypeError, ValueError):
            continue
        if not 1 <= s_num <= 12:
            continue
        if name == "Asc":
            asc_sign = s_num
        elif name in NATAL_PLANETS:
            natal[name] = s_num
            deg_v = getattr(p, "degree_in_sign", None)
            if deg_v is None:
                deg_v = getattr(p, "degree", None)
            if deg_v is not None:
                try:
                    natal_deg[name] = float(deg_v) % 30.0
                except (TypeError, ValueError):
                    pass
            if bool(getattr(p, "is_retrograde", False)):
                natal_retro.add(name)

    t_sign = {name: transit_sign(name) for name in PLANET_LOCAL}
    t_deg: dict[str, float] = {}
    for name in PLANET_LOCAL:
        dv = (transit_positions.get(name) or {}).get("degree_in_sign")
        if dv is not None:
            try:
                t_deg[name] = float(dv) % 30.0
            except (TypeError, ValueError):
                pass
    t_retro = {
        name: bool((transit_positions.get(name) or {}).get("is_retrograde", False))
        for name in PLANET_LOCAL
    }

    # ------------------------------------------------------------- overlays
    per_planet: dict[str, list[dict[str, Any]]] = {t: [] for t in TRANSIT_PLANETS}
    for transit in TRANSIT_PLANETS:
        ts = t_sign[transit]
        if not ts:
            continue
        for natal_planet in NATAL_PLANETS:
            if natal_planet not in natal:
                continue
            distance = bnn_relation(ts, natal[natal_planet])
            if distance is None:
                continue
            # Rahu and Ketu are always opposite: a node in 1/7 to a planet means
            # the other node sits on it, which is listed there already. Likewise
            # Ketu's links to the natal nodes mirror Rahu's exactly.
            if transit in NODES and distance == 7:
                continue
            if transit == "Ketu" and natal_planet in NODES:
                continue
            code, strength, label, _ = BNN_RELATIONS[distance]
            effect, source = _overlay_effect(transit, natal_planet, distance, sex, lang)
            deg_orb: float | None = None
            exact_deg = False
            if transit in t_deg and natal_planet in natal_deg:
                deg_orb = round(abs(t_deg[transit] - natal_deg[natal_planet]), 1)
                exact_deg = deg_orb <= 5.0
                if exact_deg:
                    orb_badge = _pick(
                        lang,
                        f" [Exact degree resonance ±{deg_orb:.1f}°]",
                        f" [সঠিক ডিগ্রি যোগ ±{deg_orb:.1f}°]",
                        f" [सटीक अंश योग ±{deg_orb:.1f}°]",
                    )
                    effect = f"{effect}{orb_badge}"
            per_planet[transit].append({
                "transit_planet": transit,
                "natal_planet": natal_planet,
                "relation": code,
                "relation_label": _pick(lang, *label),
                "sign_distance": distance,
                "strength": strength,
                "strength_label": _pick(lang, *STRENGTH_LOCAL[strength]),
                "source": source,
                "effect": effect,
                "degree_orb": deg_orb,
                "exact_degree": exact_deg,
            })

    transit_rank = {t: i for i, t in enumerate(TRANSIT_PLANETS)}
    natal_rank = {n: i for i, n in enumerate(NATAL_PLANETS)}
    all_overlays = sorted(
        (ov for items in per_planet.values() for ov in items),
        key=lambda ov: (
            STRENGTH_ORDER[ov["strength"]],
            transit_rank[ov["transit_planet"]],
            natal_rank[ov["natal_planet"]],
        ),
    )

    # ------------------------------------------------------------- life events
    event_triggers: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def link(transit: str, natal_planet: str, allowed: frozenset[int]) -> int | None:
        ts = t_sign[transit]
        if not ts or natal_planet not in natal:
            return None
        distance = (ts - natal[natal_planet]) % 12 + 1
        return distance if distance in allowed else None

    def add_event(key: str, event: tuple[str, str, str], trigger: str, desc: tuple[str, str, str]) -> None:
        loc_trig = _localize_overlay_trigger(trigger, lang)
        if (key, loc_trig) in seen:
            return
        seen.add((key, loc_trig))
        event_triggers.append({
            "event": _pick(lang, *event),
            "trigger": loc_trig,
            "description": _pick(lang, *desc),
        })

    def rel_tag(distance: int) -> str:
        return BNN_RELATIONS[distance][0]

    def rel_tag_loc(distance: int) -> str:
        return _pick(lang, *BNN_RELATIONS[distance][2])

    jup = t_sign["Jupiter"]

    # Marriage: Jupiter over natal Venus (man) / natal Mars (woman), incl. trine & 1/7.
    marriage_targets = ["Mars"] if sex == "female" else ["Venus"] if sex == "male" else ["Venus", "Mars"]
    for target in marriage_targets:
        d = link("Jupiter", target, MARRIAGE_RELATIONS)
        if d:
            rl = rel_tag_loc(d)
            add_event(
                "marriage",
                ("Marriage / Relationship", "বিবাহ ও সম্পর্ক", "विवाह एवं संबंध"),
                f"Jupiter -> Natal {target} ({rel_tag(d)})",
                (
                    f"Jupiter is transiting natal {target} ({rl}), the classic window for "
                    "marriage or a committed relationship.",
                    f"গোচরের বৃহস্পতি জন্মকালীন {PLANET_BN_GENITIVE[target]} ওপর ({rl}); "
                    "বিবাহ বা স্থায়ী সম্পর্কের যোগ সক্রিয়।",
                    f"गोचर का गुरु जन्मकालीन {_pick('hi', *PLANET_LOCAL[target])} पर ({rl}); "
                    "विवाह या स्थायी संबंध का योग सक्रिय है।",
                ),
            )

    # Childbirth: Jupiter over natal Jupiter or Sun, the 5th house, or Leo.
    child_reasons: list[str] = []
    for target in ("Jupiter", "Sun"):
        if link("Jupiter", target, OVER):
            child_reasons.append(f"Natal {target}")
    if jup and asc_sign and _house_from(asc_sign, jup) == 5:
        child_reasons.append("5th house")
    if jup == 5:
        child_reasons.append("Leo")
    if child_reasons:
        add_event(
            "childbirth",
            ("Childbirth / Family Growth", "সন্তান ও পরিবার বৃদ্ধি", "संतान प्राप्ति एवं परिवार"),
            "Jupiter -> " + " / ".join(child_reasons),
            (
                "Jupiter is over " + ", ".join(child_reasons)
                + ": good news of a child in the family or close relatives.",
                "বৃহস্পতির গোচর সন্তানযোগ সক্রিয় করছে: পরিবারে বা নিকট আত্মীয়দের মধ্যে সন্তানের সুখবর।",
                "गुरु का गोचर संतान योग सक्रिय कर रहा है: परिवार या करीबी रिश्तेदारों में संतान की खुशखबरी।",
            ),
        )

    # Job & promotion: Jupiter over natal Saturn (employment / career change) or Sun (govt job / high post).
    if link("Jupiter", "Saturn", OVER):
        add_event(
            "job",
            ("Job & Promotion", "চাকরি ও পদোন্নতি", "नौकरी और पदोन्नति"),
            "Jupiter -> Natal Saturn",
            (
                "Jupiter over natal Saturn: employment, promotion or a change of role.",
                "জন্মকালীন শনির ওপর বৃহস্পতি: কর্মসংস্থান, পদোন্নতি বা কাজের পরিবর্তন।",
                "जन्मकालीन शनि पर गुरु: रोजगार, पदोन्नति या कार्य-परिवर्तन।",
            ),
        )
    if link("Jupiter", "Sun", OVER):
        add_event(
            "job",
            ("Job & Promotion", "চাকরি ও পদোন্নতি", "नौकरी और पदोन्नति"),
            "Jupiter -> Natal Sun",
            (
                "Jupiter over natal Sun: government job, high post or recognition from authority.",
                "জন্মকালীন সূর্যের ওপর বৃহস্পতি: সরকারি চাকরি, উচ্চ পদ বা কর্তৃপক্ষের স্বীকৃতি।",
                "जन्मकालीन सूर्य पर गुरु: सरकारी नौकरी, उच्च पद या अधिकारियों से मान्यता।",
            ),
        )

    # Property & vehicle: Jupiter over natal Venus (home/vehicle), Mars (construction/land), Mercury (land deals).
    property_rules = {
        "Venus": (
            "Jupiter over natal Venus: buying a home or vehicle.",
            "জন্মকালীন শুক্রের ওপর বৃহস্পতি: বাড়ি বা গাড়ি কেনার যোগ।",
            "जन्मकालीन शुक्र पर गुरु: घर या वाहन खरीद का योग।",
        ),
        "Mars": (
            "Jupiter over natal Mars: construction work or land.",
            "জন্মকালীন মঙ্গলের ওপর বৃহস্পতি: নির্মাণ কাজ বা জমি।",
            "जन्मकालीन मंगल पर गुरु: निर्माण कार्य या भूमि।",
        ),
        "Mercury": (
            "Jupiter over natal Mercury: gains from land deals.",
            "জন্মকালীন বুধের ওপর বৃহস্পতি: জমির লেনদেনে লাভ।",
            "जन्मकालीन बुध पर गुरु: भूमि सौदों से लाभ।",
        ),
    }
    for target, desc in property_rules.items():
        if link("Jupiter", target, OVER):
            add_event(
                "property",
                ("Property & Vehicle", "সম্পত্তি ও বাহন", "संपत्ति एवं वाहन"),
                f"Jupiter -> Natal {target}",
                desc,
            )

    # Sudden wealth (rule 162): Jupiter passing over a natal Venus-Rahu conjunction.
    if "Venus" in natal and natal.get("Rahu") == natal["Venus"] and jup == natal["Venus"]:
        add_event(
            "wealth",
            ("Sudden Wealth Gain", "আকস্মিক ধনলাভ", "अचानक धन लाभ"),
            "Jupiter -> Natal Venus + Rahu",
            (
                "Jupiter is passing over your natal Venus-Rahu conjunction: unexpected money, "
                "large inflows and a quick rise in comforts and luxury.",
                "জন্মকালীন শুক্র-রাহু যুতির ওপর দিয়ে বৃহস্পতি যাচ্ছে: অপ্রত্যাশিত ধনলাভ, বড় অর্থাগম "
                "ও সুখ-স্বাচ্ছন্দ্যে দ্রুত বৃদ্ধি।",
                "जन्मकालीन शुक्र-राहु युति के ऊपर से गुरु गुजर रहा है: अचानक धन लाभ, बड़ा धन आगमन "
                "और सुख-सुविधा में तेज़ वृद्धि।",
            ),
        )

    # Health & surgery.
    health = ("Health & Surgery Care", "স্বাস্থ্য ও অস্ত্রোপচার সতর্কতা", "स्वास्थ्य एवं सर्जरी सावधानी")
    if link("Jupiter", "Rahu", OVER):
        add_event(
            "health", health, "Jupiter -> Natal Rahu",
            (
                "Jupiter over natal Rahu: take care with hospital visits, surgery or medicine reactions.",
                "জন্মকালীন রাহুর ওপর বৃহস্পতি: হাসপাতাল, অস্ত্রোপচার বা ওষুধের প্রতিক্রিয়ায় সতর্ক থাকুন।",
                "जन्मकालीन राहु पर गुरु: अस्पताल, सर्जरी या दवा के रिएक्शन से सावधान रहें।",
            ),
        )
    if link("Jupiter", "Ketu", OVER):
        add_event(
            "health", health, "Jupiter -> Natal Ketu",
            (
                "Jupiter over natal Ketu: joint pain or general weakness needs care.",
                "জন্মকালীন কেতুর ওপর বৃহস্পতি: গাঁটে ব্যথা বা দুর্বলতার যত্ন নিন।",
                "जन्मकालीन केतु पर गुरु: जोड़ों के दर्द या कमजोरी का ध्यान रखें।",
            ),
        )
    rahu = t_sign["Rahu"]
    rahu_points = []
    if rahu and asc_sign and rahu == asc_sign:
        rahu_points.append("Lagna")
    if link("Rahu", "Rahu", OVER):
        rahu_points.append("Natal Rahu")
    if rahu_points:
        add_event(
            "health", health, "Rahu -> " + " / ".join(rahu_points),
            (
                "Rahu is transiting " + " and ".join(rahu_points)
                + ": chance of a hospital visit or admission; do not skip check-ups.",
                "রাহুর গোচর লগ্ন বা জন্মকালীন রাহুর ওপর: হাসপাতালে যাওয়া বা ভর্তির যোগ; পরীক্ষা এড়াবেন না।",
                "राहु का गोचर लग्न या जन्मकालीन राहु पर: अस्पताल जाने या भर्ती होने के योग; जांच न टालें।",
            ),
        )
    if link("Ketu", "Mercury", OVER):
        add_event(
            "health", health, "Ketu -> Natal Mercury",
            (
                "Ketu over natal Mercury (Mercury-Ketu transit): watch for stones, skin or teeth trouble.",
                "জন্মকালীন বুধের ওপর কেতু (বুধ-কেতু গোচর): পাথরি, ত্বক বা দাঁতের সমস্যায় সতর্কতা।",
                "जन्मकालीन बुध पर केतु (बुध-केतु गोचर): पथरी, त्वचा या दाँत की समस्या से सावधान।",
            ),
        )
    sat = t_sign["Saturn"]
    if sat and asc_sign and _house_from(asc_sign, sat) in (10, 11):
        h = _house_from(asc_sign, sat)
        add_event(
            "health", health, f"Saturn -> {h}th house",
            (
                f"Saturn is transiting your {h}th house: minor injuries, boils or scars, and strain "
                "in the legs or knees.",
                f"শনি আপনার {h}তম ভাবে গোচর করছে: ছোটখাটো চোট, ফোঁড়া বা দাগ এবং পা বা হাঁটুতে কষ্ট।",
                f"शनि आपके {h}वें भाव में गोचर कर रहा है: छोटी चोट, फोड़े या दाग और पैरों या घुटनों में कष्ट।",
            ),
        )

    # Mars-Rahu yoga formed by transit: blood-related sensitivity; hormonal care for women.
    mars = t_sign["Mars"]
    mars_rahu = []
    if link("Mars", "Rahu", OVER):
        mars_rahu.append("Mars -> Natal Rahu")
    if link("Rahu", "Mars", OVER):
        mars_rahu.append("Rahu -> Natal Mars")
    if mars and rahu and mars == rahu:
        mars_rahu.append("Mars + Rahu in transit")
    if mars_rahu:
        female = sex == "female"
        add_event(
            "blood", ("Blood & Hormonal Care", "রক্ত ও হরমোন সতর্কতা", "रक्त एवं हार्मोन सावधानी"),
            " / ".join(mars_rahu),
            (
                "A Mars-Rahu link is active in transit: take care of blood-related health"
                + (" and hormonal or uterine health." if female else "."),
                "গোচরে মঙ্গল-রাহু যোগ সক্রিয়: রক্ত-সংক্রান্ত স্বাস্থ্যের"
                + (" এবং হরমোন বা জরায়ুর স্বাস্থ্যের যত্ন নিন।" if female else " যত্ন নিন।"),
                "गोचर में मंगल-राहु योग सक्रिय: रक्त संबंधी स्वास्थ्य"
                + (" और हार्मोनल या गर्भाशय स्वास्थ्य का ध्यान रखें।" if female else " का ध्यान रखें।"),
            ),
        )

    # Foreign Travel & Visa (BNN Foreign Travel Guide Q1-Q30): Jupiter 1/5/9 over natal Rahu or Moon
    foreign_hits: list[str] = []
    for target in ("Rahu", "Moon"):
        if link("Jupiter", target, frozenset({1, 5, 9})):
            foreign_hits.append(f"Natal {target}")
    if foreign_hits:
        add_event(
            "foreign",
            ("Foreign Travel & Visa", "বিদেশ যাত্রা ও ভিসা", "विदेश यात्रा एवं वीज़ा"),
            "Jupiter -> " + " / ".join(foreign_hits),
            (
                "Transit Jupiter aligns with natal Moon/Rahu (1/5/9): auspicious window for overseas travel, onsite work, or visa progress.",
                "গোচরের বৃহস্পতি জন্ম চন্দ্র বা রাহুর (১/৫/৯) সাথে যুক্ত: বিদেশ ভ্রমণ, অনসাইট কাজ বা ভিসা অনুমোদনের শুভ সময়।",
                "गोचर गुरु जन्म चंद्र या राहु (1/5/9) से जुड़ा है: विदेश यात्रा, ऑनसाइट कार्य या वीज़ा प्रगति का अनुकूल समय।",
            ),
        )

    # Legal Relief & Dispute Closure (BNN Disputes Guide Q20-Q29): Jupiter 1/5/7/9 over natal Mars or Rahu
    if link("Jupiter", "Mars", MARRIAGE_RELATIONS) or link("Jupiter", "Rahu", MARRIAGE_RELATIONS):
        legal_targets = [
            f"Natal {t}" for t in ("Mars", "Rahu") if link("Jupiter", t, MARRIAGE_RELATIONS)
        ]
        add_event(
            "legal",
            ("Legal Relief & Protection", "আইনি সুরক্ষা ও নিষ্পত্তি", "कानूनी राहत एवं सुरक्षा"),
            "Jupiter -> " + " / ".join(legal_targets),
            (
                "Jupiter aspects natal Mars/Rahu: protective grace to resolve prolonged disputes, clear false allegations, and restore peace.",
                "বৃহস্পতি জন্ম মঙ্গল/রাহুকে দৃষ্টি দিচ্ছে: দীর্ঘস্থায়ী বিবাদ নিষ্পত্তি, মিথ্যা অভিযোগ থেকে সুরক্ষা ও মীমাংসার যোগ।",
                "गुरु जन्म मंगल/राहु से संबद्ध है: लंबित विवादों के समाधान, झूठे आरोपों से बचाव और समझौते का शुभ योग।",
            ),
        )

    # Home Shifting / Relocation (`rules.docx`): Jupiter over Cancer or Natal Moon
    if jup == 4 or link("Jupiter", "Moon", OVER):
        home_parts = []
        if jup == 4:
            home_parts.append("Cancer")
        if link("Jupiter", "Moon", OVER):
            home_parts.append("Natal Moon")
        add_event(
            "home_shift",
            ("Residence & Home Change", "বাসস্থান পরিবর্তন ও গৃহপ্রবেশ", "निवास परिवर्तन एवं गृह प्रवेश"),
            "Jupiter -> " + " / ".join(home_parts),
            (
                "Jupiter transiting Cancer or natal Moon: strong indicator of shifting home, entering a new residence, or interior upgrade.",
                "কর্কট রাশি বা জন্ম চন্দ্রের ওপর বৃহস্পতির গোচর: নতুন বাসায় ওঠা, গৃহপ্রবেশ বা আবাস পরিবর্তনের প্রবল যোগ।",
                "कर्क राशि या जन्म चंद्र पर गुरु गोचर: घर बदलने, नए मकान में प्रवेश या निवास स्थान उन्नति का प्रबल योग।",
            ),
        )

    # Retrograde (Vakri) Past Karma Reactivation (`rules.docx` + BNN Love Guide):
    love_karma_target = "Mars" if sex == "female" else "Venus"
    transit_love_retro = (
        t_retro.get("Venus") and bool(link("Venus", love_karma_target, MARRIAGE_RELATIONS))
    ) or (
        t_retro.get("Mars") and bool(link("Mars", love_karma_target, MARRIAGE_RELATIONS))
    )
    if (
        love_karma_target in natal_retro
        and (link("Jupiter", love_karma_target, MARRIAGE_RELATIONS) or link("Venus", love_karma_target, MARRIAGE_RELATIONS))
    ) or transit_love_retro:
        add_event(
            "vakri_love",
            ("Unfinished Karma / Ex-Partner", "পূর্ব-কর্ম ও প্রাক্তন সংযোগ", "पूर्व-कर्म एवं पुराने संबंध"),
            f"Natal {love_karma_target} (Vakri Karma)",
            (
                f"Retrograde planet links with {love_karma_target}: unfinished relationship karma, reconciliation talks, or an old bond resurfacing.",
                f"বক্রী গ্রহের সাথে জন্ম {_pick('bn', *PLANET_LOCAL[love_karma_target])}-এর সংযোগ: অসমাপ্ত সম্পর্কের কর্ম, পুরোনো প্রেমের প্রত্যাবর্তন বা মীমাংসার যোগ।",
                f"वक्री ग्रह का जन्म {_pick('hi', *PLANET_LOCAL[love_karma_target])} से संबंध: अधूरे प्रेम-कर्म, पुराने साथी की वापसी या सुलह का योग।",
            ),
        )
    for vk_p in ("Saturn", "Mercury", "Jupiter"):
        if (
            vk_p in natal_retro
            and (link("Jupiter", vk_p, MARRIAGE_RELATIONS) or link("Saturn", vk_p, MARRIAGE_RELATIONS))
        ) or (t_retro.get(vk_p) and bool(link(vk_p, vk_p, MARRIAGE_RELATIONS))):
            add_event(
                f"vakri_{vk_p.lower()}",
                ("Pending Karma Fulfillment", "বকেয়া পূর্ব-কর্ম ফল", "लंबित पूर्व-कर्म फल"),
                f"Natal {vk_p} (Vakri Karma)",
                (
                    f"Retrograde {vk_p} link active in transit: old contracts, pending dues, past colleagues, or interrupted study return for completion.",
                    f"বক্রী {_pick('bn', *PLANET_LOCAL[vk_p])} গোচরে সক্রিয়: বকেয়া চুক্তি, পুরোনো সহকর্মী-ক্লায়েন্ট বা অসমাপ্ত শিক্ষার পুনঃযোগ সক্রিয় হচ্ছে।",
                    f"वक्री {_pick('hi', *PLANET_LOCAL[vk_p])} गोचर में सक्रिय: पुराने अनुबंध, बकाया कार्य, पूर्व सहकर्मी या अधूरी शिक्षा पूर्ण होने का योग।",
                ),
            )

    # Visa & Documentation Boost (`BNN Foreign Travel Guide Q16-30`): Jupiter/Rahu touching Mercury+Sun
    if "Mercury" in natal and "Sun" in natal and (
        (link("Jupiter", "Mercury", MARRIAGE_RELATIONS) and link("Jupiter", "Sun", MARRIAGE_RELATIONS))
        or (link("Rahu", "Mercury", frozenset({1, 5, 9})) and link("Rahu", "Sun", frozenset({1, 5, 9})))
    ):
        add_event(
            "visa_boost",
            ("Foreign Documentation & Visa", "বিদেশি নথি ও ভিসা অনুমোদন", "विदेश दस्तावेज़ व वीज़ा प्रगति"),
            "Jupiter -> Natal Mercury",
            (
                "Transit Jupiter/Rahu blesses both natal Mercury & Sun: favorable momentum for visa approval, international permits, or academic grants.",
                "গোচরের বৃহস্পতি/রাহু জন্ম বুধ ও সূর্যকে স্পর্শ করছে: ভিসা অনুমোদন, বিদেশি অনুমতি বা বৃত্তির অনুকূল সময়।",
                "गोचर गुरु/राहु जन्म बुध व सूर्य से संबद्ध है: वीज़ा स्वीकृति, विदेशी परमिट या छात्रवृत्ति के लिए अनुकूल समय।",
            ),
        )

    return {
        "jupiter_overlays": per_planet["Jupiter"],
        "saturn_overlays": per_planet["Saturn"],
        "mars_overlays": per_planet["Mars"],
        "venus_overlays": per_planet["Venus"],
        "rahu_overlays": per_planet["Rahu"],
        "ketu_overlays": per_planet["Ketu"],
        "all_overlays": all_overlays,
        "event_triggers": event_triggers,
    }
