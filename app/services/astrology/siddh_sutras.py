"""Siddh Jyotish Sutra & Upay Engine (सिद्ध ज्योतिष सूत्र एवं उपाय).

Deterministic, chart-verified predictive sutras, medical astrology yogas,
Astro-Vastu correlations, classical Lal Kitab remedies, and Lagna-chart
Jupiter/Saturn transit overlays derived from the client's 80-page canon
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


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def _aspect_relation(transit_sign: int, natal_sign: int) -> str | None:
    """Returns 'conjunction', '1/7', or '5/9' if transit_sign aligns with natal_sign."""
    diff = (transit_sign - natal_sign) % 12 + 1
    if diff == 1:
        return "conjunction"
    if diff == 7:
        return "1/7"
    if diff in (5, 9):
        return "5/9"
    return None


def evaluate_kundli_siddh_sutras(
    *,
    d1_asc_sign: int,
    d1_planets: list[Any],
    gender: str = "male",
    language: str = "en",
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

    def same_house(p1: str, p2: str) -> bool:
        h1, h2 = house_of(p1), house_of(p2)
        return bool(h1 and h2 and h1 == h2)

    sutras: list[dict[str, str]] = []
    medical_yogas: list[dict[str, str]] = []
    remedies: list[dict[str, str]] = []
    astro_vastu: list[dict[str, str]] = []

    def add_sutra(code: str, title: tuple[str, str, str], desc: tuple[str, str, str]) -> None:
        sutras.append({
            "code": code,
            "title": _pick(lang, *title),
            "description": _pick(lang, *desc),
        })

    def add_med(code: str, title: tuple[str, str, str], desc: tuple[str, str, str]) -> None:
        medical_yogas.append({
            "code": code,
            "title": _pick(lang, *title),
            "description": _pick(lang, *desc),
        })

    def add_remedy(code: str, planet: str, title: tuple[str, str, str], desc: tuple[str, str, str]) -> None:
        remedies.append({
            "code": code,
            "planet": planet,
            "title": _pick(lang, *title),
            "description": _pick(lang, *desc),
        })

    # --- 1. Core House & Lagna Sutras ---
    if house_of("Venus") == 12:
        add_sutra(
            "sutra_12th_venus",
            ("12th House Venus — Comfort Balance", "দ্বাদশ শুক্র — ব্যয় ও সুখ সমতা", "द्वादश शुक्र — व्यय और सुख संतुलन"),
            (
                "Avoid excessive miserliness with 12th Venus; spending on healthy comforts prevents money from draining into medical or unexpected expenses.",
                "দ্বাদশ ভাবে শুক্র থাকলে অতিরিক্ত কৃপণতা এড়ান; নিজের সুখ-স্বাচ্ছন্দ্যে খরচ করলে অযাচিত চিকিৎসা বা হঠাৎ খরচ কমে।",
                "द्वादश भाव में शुक्र होने पर अत्यधिक कंजूसी न करें; सुख-सुविधा पर खर्च करने से अस्पताल या अनचाहे खर्च टलते हैं।",
            ),
        )
    if d1_asc_sign == 12:
        add_sutra(
            "sutra_pisces_lagna",
            ("Pisces Lagna — Analytical 7th House", "মীন লগ্ন — সপ্তম ভাবের বিশ্লেষণ প্রবণতা", "मीन लग्न — सप्तम भाव की विश्लेषण प्रवृत्ति"),
            (
                "With Virgo as your 7th house, avoid nitpicking minor flaws in your partner; practice appreciation for harmony.",
                "সপ্তম ভাব কন্যা রাশি হওয়ায় সঙ্গীর ছোটখাটো খুঁত ধরা এড়িয়ে প্রশংসার অভ্যাস গড়ুন।",
                "सप्तम भाव में कन्या राशि होने से जीवनसाथी में छोटी कमियाँ ढूँढने से बचें और सराहना अपनाएँ।",
            ),
        )
    if d1_asc_sign == 3:
        add_sutra(
            "sutra_gemini_lagna",
            ("Gemini Lagna — Cashflow Velocity", "মিথুন লগ্ন — অর্থ সঞ্চয় ও প্রবাহ", "मिथुन लग्न — धन प्रवाह संतुलन"),
            (
                "Keep money circulating constructively in productive assets rather than stagnant cash.",
                "টাকা অলসভাবে আটকে না রেখে উৎপাদনশীল কাজে প্রবাহিত রাখলে শুভ ফল মেলে।",
                "पैसा अनावश्यक रूप से रोककर रखने के बजाय सही निवेश या उपयोग में प्रवाहित रखें।",
            ),
        )
    if d1_asc_sign == 7:
        add_sutra(
            "sutra_libra_lagna",
            ("Libra Lagna — Speech Discipline", "তুলা লগ্ন — বাণীর সংযম", "तुला लग्न — वाणी पर नियंत्रण"),
            (
                "Measured, calm speech protects key relationships and business opportunities.",
                "সংযত ও মধুর বাণী আপনার গুরুত্বপূর্ণ সম্পর্ক এবং ব্যবসায়িক সুযোগ রক্ষা করবে।",
                "तुला लग्न वालों के लिए अपनी वाणी पर नियंत्रण रखना संबंधों और सफलता के लिए अत्यंत आवश्यक है।",
            ),
        )
    if house_of("Ketu") == 7:
        add_sutra(
            "sutra_7th_ketu",
            ("7th House Ketu — Emotional Detachment", "সপ্তম কেতু — সম্পর্কে বিচ্ছিন্নতা বোধ", "सप्तम केतु — रिश्तों में अलगाव भाव"),
            (
                "Conscious communication bridges the sense of emotional distance or detachment in partnership.",
                "সঙ্গীর সাথে খোলামেলা সংযোগ বজায় রাখলে সম্পর্কে দূরত্ব বা একাকীত্বের অনুভূতি দূর হয়।",
                "जीवनसाथी के साथ संवाद बनाए रखें ताकि रिश्ते में अलगाव या कटाव की भावना न आए।",
            ),
        )
    if house_of("Mars") == 7:
        add_sutra(
            "sutra_7th_mars",
            ("7th House Mars — Partnership Patience", "সপ্তম মঙ্গল — দাম্পত্য ধৈর্য", "सप्तम मंगल — वैवाहिक धैर्य"),
            (
                "Channel high energy calmly during marriage milestones and partner discussions to avoid friction.",
                "বিবাহ ও দাম্পত্য আলোচনায় রাগ ও তাড়াহুড়ো নিয়ন্ত্রণ করলে সম্পর্ক দৃঢ় হয়।",
                "विवाह व साझेदारी के निर्णयों में क्रोध और जल्दबाजी से बचें।",
            ),
        )
    if gender == "female" and "Mars" in by_name and sign_of("Mars") == 4 and getattr(by_name["Mars"], "is_retrograde", False):
        add_sutra(
            "sutra_cancer_retro_mars_female",
            ("Retrograde Mars in Cancer (Female Chart)", "কর্কটে বক্রী মঙ্গল (স্ত্রী কুণ্ডলি)", "कर्क में वक्री मंगल (स्त्री कुंडली)"),
            (
                "Indicates a softer-natured or health-sensitive partner; mutual encouragement and Mars remedies help.",
                "সঙ্গীর স্বভাবে নম্রতা বা স্বাস্থ্যে ওঠানামা থাকতে পারে; পারস্পরিক উৎসাহ ও মঙ্গলের উপায় শুভ।",
                "पति का स्वभाव अपेक्षाकृत शांत या स्वास्थ्य उतार-चढ़ाव वाला हो सकता है; मंगल के उपाय लाभकारी हैं।",
            ),
        )
    if house_of("Moon") in (3, 8):
        add_sutra(
            "sutra_moon_3_8_loans",
            ("3rd/8th Moon — Loan & Debt Caution", "৩য়/৮ম চন্দ্র — ঋণ ও লোন সতর্কতা", "तीसरे/आठवें चंद्रमा — कर्ज व लोन सावधानी"),
            (
                "Plan borrowing conservatively; avoid unnecessary or recurring loans.",
                "অপ্রয়োজনীয় বা অতিরিক্ত ঋণ নেওয়া থেকে বিরত থাকুন এবং সঞ্চয়ে জোর দিন।",
                "अनावश्यक कर्ज और लोन के बोझ से बचने के लिए वित्तीय योजना मजबूत रखें।",
            ),
        )
    if house_of("Saturn") == 1:
        add_sutra(
            "sutra_1st_saturn",
            ("1st House Saturn — Self-Reliant Rise", "লগ্নে শনি — আত্মনির্ভরশীল উত্থান", "लग्न में शनि — आत्मनिर्भर सफलता"),
            (
                "Tough phases build deep self-reliance; steady discipline ensures lasting respect.",
                "কঠিন সময়ে নিজেকেই নিজের ভরসা হতে হয়; নিয়মিত শৃঙ্খলা স্থায়ী সাফল্য এনে দেয়।",
                "कठिन समय में आत्मनिर्भरता और अनुशासन ही आपको स्थायी सफलता दिलाता है।",
            ),
        )
    if house_of("Saturn") == 11:
        add_sutra(
            "sutra_11th_saturn",
            ("11th House Saturn — Lending Caution", "একাদশ শনি — নগদ ধার সতর্কতা", "एकादश शनि — उधार सावधानी"),
            (
                "Cash lent out without documentation recovers slowly; keep financial dealings formal.",
                "কাউকে নগদ টাকা ধার দিলে ফেরত পেতে দেরি হতে পারে; লিখিত হিসাব বজায় রাখুন।",
                "दिया गया नकद पैसा आसानी से वापस नहीं मिलता; लेन-देन लिखित और स्पष्ट रखें।",
            ),
        )
    if house_of("Venus") == 7:
        add_sutra(
            "sutra_7th_venus",
            ("7th House Venus — Charming Partnership", "সপ্তম শুক্র — আকর্ষণীয় জীবনসঙ্গী", "सप्तम शुक्र — आकर्षक जीवनसाथी"),
            (
                "Blesses with an attractive, graceful spouse and harmony when mutual respect is nurtured.",
                "সুন্দর, রুচিশীল জীবনসঙ্গী ও দাম্পত্য মাধুর্যের যোগ নির্দেশ করে।",
                "जीवनसाथी सुंदर व आकर्षक होता है और आपसी सम्मान से सुख बढ़ता है।",
            ),
        )
    if house_of("Ketu") == 1 and d1_asc_sign in (1, 5, 9):
        add_sutra(
            "sutra_ketu_fire_lagna",
            ("Ketu in Fire Sign Lagna", "অগ্নি রাশির লগ্নে কেতু", "अग्नि राशि लग्न में केतु"),
            (
                "May give thinner hair or scalp sensitivity; regular scalp care and cooling foods help.",
                "চুল পাতলা হওয়ার প্রবণতা থাকতে পারে; মাথার ত্বকের যত্ন ও শীতল খাবার উপকারী।",
                "बाल कम होने या सिर की संवेदनशीलता की संभावना; नियमित देखभाल लाभकारी है।",
            ),
        )
    if same_house("Venus", "Ketu") or same_house("Mars", "Ketu"):
        add_sutra(
            "sutra_ketu_relationship_trust",
            ("Venus/Mars–Ketu — Trust & Clarity", "শুক্র/মঙ্গল-কেতু — সম্পর্কে বিশ্বাস", "शुक्र/मंगल-केतु — रिश्ते में विश्वास"),
            (
                "Guard against baseless suspicion toward your spouse; prioritize transparent communication.",
                "সঙ্গীর প্রতি অকারণ সন্দেহ এড়িয়ে স্বচ্ছ ও শান্তিপূর্ণ আলোচনা বজায় রাখুন।",
                "जीवनसाथी पर अनावश्यक शक करने से बचें और स्पष्ट संवाद बनाए रखें।",
            ),
        )

    # --- 2. Medical Astrology / Disease Yogas (Preventive Care) ---
    if house_of("Rahu") in (1, 5, 7, 9):
        add_med(
            "med_rahu_1579",
            ("Rahu in Kendra/Trikona — Diagnosis Care", "১/৫/৭/৯-এ রাহু — রোগ নির্ণয়ে সতর্কতা", "1/5/7/9 में राहु — रोग निदान सावधानी"),
            (
                "Health issues may get diagnosed late; seek thorough diagnostics and second opinions if symptoms persist.",
                "কোনো শারীরিক সমস্যা দেরিতে ধরা পড়তে পারে; উপসর্গ থাকলে ভালোভাবে পরীক্ষা করান।",
                "बीमारी देर से पकड़ में आ सकती है; लक्षण बने रहने पर पूरी जाँच और दूसरी राय लें।",
            ),
        )
    if same_house("Sun", "Mercury"):
        add_med(
            "med_sun_mercury_bp",
            ("Sun + Mercury — Blood Pressure Care", "সূর্য + বুধ — রক্তচাপ (B.P.) যত্ন", "सूर्य + बुध — ब्लड प्रेशर (B.P.) सावधानी"),
            (
                "Monitor blood pressure and stress levels periodically.",
                "নিয়মিত রক্তচাপ (B.P.) ও মানসিক চাপের ভারসাম্য বজায় রাখুন।",
                "रक्तचाप (B.P.) और तनाव के स्तर की नियमित जांच व संतुलन बनाए रखें।",
            ),
        )
    if same_house("Sun", "Saturn"):
        add_med(
            "med_sun_saturn_spine",
            ("Sun + Saturn — Cervical & Spine Care", "সূর্য + শনি — সার্ভাইকাল ও মেরুদণ্ডের যত্ন", "सूर्य + शनि — सर्वाइकल व रीढ़ की देखभाल"),
            (
                "Maintain good posture and neck/spine ergonomics (especially if Ketu joins).",
                "বসার ভঙ্গি ও ঘাড়-মেরুদণ্ডের (সার্ভাইকাল) যত্ন নিন এবং নিয়মিত স্ট্রেচিং করুন।",
                "सही मुद्रा और गर्दन/रीढ़ (सर्वाइकल/डिस्क) की देखभाल व नियमित व्यायाम करें।",
            ),
        )
    if same_house("Saturn", "Moon"):
        add_med(
            "med_vish_yoga",
            ("Saturn + Moon (Vish Yoga) — Mental Balance", "শনি + চন্দ্র (বিষ যোগ) — মানসিক প্রশান্তি", "शनि + चंद्र (विष योग) — मानसिक संतुलन"),
            (
                "Life brings emotional ups and downs; meditation, hydration, and light-hearted routines keep the mind steady.",
                "মনে অস্থিরতা বা ওঠানামা থাকতে পারে; ধ্যান, পর্যাপ্ত জলপান ও আনন্দময় রুটিন মন স্থির রাখে।",
                "मन में उतार-चढ़ाव या चिंता रह सकती है; ध्यान, पर्याप्त जल और सकारात्मक दिनचर्या लाभकारी है।",
            ),
        )
    if same_house("Jupiter", "Venus"):
        add_med(
            "med_jupiter_venus_sugar",
            ("Jupiter + Venus — Metabolic & Sugar Care", "গুরু + শুক্র — সুগার ও বিপাক যত্ন", "गुरु + शुक्र — शुगर व मेटाबॉलिक सावधानी"),
            (
                "Keep blood sugar and rich-sweet intake balanced.",
                "রক্তে শর্করা (ডায়াবেটিস) ও মিষ্টি/অতিরিক্ত চর্বিযুক্ত খাবার নিয়ন্ত্রণে রাখুন।",
                "शुगर (डायबिटीज) और मीठे/तले भोजन पर संतुलन बनाए रखें।",
            ),
        )
    if house_of("Jupiter") == 6 or same_house("Jupiter", "Rahu") or same_house("Jupiter", "Ketu"):
        add_med(
            "med_jupiter_liver",
            ("Jupiter 6th / Rahu-Ketu — Liver & Weight Care", "৬ষ্ঠ গুরু / গুরু-রাহু-কেতু — লিভার ও ওজন", "छठे गुरु / गुरु-राहु-केतु — लिवर व वजन"),
            (
                "Support liver wellness and balanced body weight with clean diet.",
                "লিভারের সুস্থতা ও সঠিক ওজন বজায় রাখতে হালকা ও পরিচ্ছন্ন খাবার খান।",
                "लिवर स्वास्थ्य और वजन संतुलन के लिए सात्विक व हल्का आहार लें।",
            ),
        )
    if same_house("Mercury", "Moon"):
        add_med(
            "med_mercury_moon_thyroid",
            ("Mercury + Moon — Thyroid Care", "বুধ + চন্দ্র — থাইরয়েড যত্ন", "बुध + चंद्र — थायरॉइड सावधानी"),
            (
                "Keep thyroid health and sleep rhythm checked.",
                "থাইরয়েড স্বাস্থ্য ও ঘুমের নিয়মানুবর্তিতার দিকে নজর রাখুন।",
                "थायरॉइड स्वास्थ्य और नींद की नियमितता का ध्यान रखें।",
            ),
        )
    if same_house("Mars", "Rahu"):
        add_med(
            "med_mars_rahu_blood",
            ("Mars + Rahu — Blood & Immunity Care", "মঙ্গল + রাহু — রক্ত ও রোগপ্রতিরোধ", "मंगल + राहु — रक्त संबंधी सावधानी"),
            (
                "Watch blood parameters and avoid impulsive physical risks.",
                "রক্ত-সংক্রান্ত পরীক্ষা ও শারীরিক নিরাপত্তার বিষয়ে সচেতন থাকুন।",
                "रक्त स्वास्थ्य की जांच और शारीरिक सुरक्षा का ध्यान रखें।",
            ),
        )

    # --- 3. Targeted Classical Remedies ---
    if house_of("Sun") in (6, 8, 12) or same_house("Sun", "Saturn") or same_house("Sun", "Rahu"):
        add_remedy(
            "rem_sun_arghya_43",
            "Sun",
            ("Sun 43-Day Copper Arghya (Career/Govt)", "সূর্য ৪৩ দিনের তাম্র অর্ঘ্য (কর্ম ও পদোন্নতি)", "सूर्य 43-दिवसीय ताम्र अर्घ्य (प्रमोशन/सरकारी कार्य)"),
            (
                "Offer water in a copper vessel mixed with whole rice (akshat) and a little jaggery to the rising Sun for 43 consecutive days.",
                "টানা ৪৩ দিন তামার ঘটিতে বিশুদ্ধ জল, গোটা চাল (অক্ষত) ও সামান্য গুড় মিশিয়ে উদিত সূর্যকে অর্ঘ্য দিন।",
                "लगातार 43 दिनों तक तांबे के लोटे में जल, साबुत चावल (अक्षत) और थोड़ा गुड़ मिलाकर उगते सूर्य को अर्घ्य दें।",
            ),
        )
    if house_of("Mars") in (1, 4, 7, 8, 12) or sign_of("Mars") == 4:
        add_remedy(
            "rem_mars_kitchen_exercise",
            "Mars",
            ("Mars Grounding & Hanuman Seva", "মঙ্গল শান্তি ও হনুমান সেবা", "मंगल सुधार व हनुमान जी उपाय"),
            (
                "Eat warm meals seated on the floor in the kitchen, do regular physical exercise/gym, and offer jasmine-oil orange sindoor to Hanuman ji on Tuesdays.",
                "রান্নাঘরে মাটিতে বসে গরম খাবার খান, নিয়মিত শরীরচর্চা করুন এবং মঙ্গলবার হনুমানজিকে সিঁদুর-জুঁই তেল ও গুড়-ছোলা অর্পণ করুন।",
                "रसोई में जमीन पर बैठकर गरम भोजन करें, नियमित व्यायाम/जिम करें और मंगलवार को हनुमान जी को सिंदूर-चोला चढ़ाएँ।",
            ),
        )
    if house_of("Moon") in (6, 8, 10, 12) or same_house("Saturn", "Moon") or same_house("Moon", "Rahu"):
        add_remedy(
            "rem_moon_silver_water",
            "Moon",
            ("Moon Soothing Remedies (Silver Glass & Shiva Puja)", "চন্দ্র শান্তির উপায় (রুপোর গ্লাস ও শিব পূজা)", "चंद्रमा शांति उपाय (चांदी का गिलास व शिव पूजा)"),
            (
                "Drink morning water from a silver glass, conserve household water (fix leaking taps), serve mother/elderly women, and offer raw milk + water to Shiva on Mondays. Avoid cold milk at night if Moon is in 6th/10th.",
                "সকালে রুপোর গ্লাসে জল পান করুন, বাড়িতে জলের অপচয় রোধ করুন, মায়ের আশীর্বাদ নিন ও সোমবার শিবলিঙ্গে কাঁচা দুধ-জল দিন (৬ষ্ঠ/১০ম চন্দ্রে রাতে ঠান্ডা দুধ এড়ান)।",
                "सुबह चांदी के गिलास में पानी पिएँ, जल की बर्बादी रोकें, माता की सेवा करें और सोमवार को शिवलिंग पर कच्चा दूध व जल चढ़ाएँ (6ठे/10वें चंद्र में रात को दूध से बचें)।",
            ),
        )
    if house_of("Saturn") in (1, 3, 6, 8, 11, 12) or same_house("Saturn", "Moon"):
        add_remedy(
            "rem_saturn_footwear_seva",
            "Saturn",
            ("Saturn Footwear Seva (Nishkam Seva)", "শনি শান্তি — মন্দির/গুরুদ্বারে জুতো সেবা", "शनि उपाय — मंदिर/गुरुद्वारे में जूता सेवा"),
            (
                "Perform selfless service arranging/cleaning devotees' footwear at a Gurudwara or temple.",
                "গুরুদ্বার বা মন্দিরে ভক্তদের জুতো পরিষ্কার ও গুছিয়ে রাখার নিঃস্বার্থ সেবা করুন।",
                "किसी गुरुद्वारे या मंदिर में श्रद्धालुओं के जूतों को व्यवस्थित व साफ करने की निष्काम सेवा करें।",
            ),
        )
    if house_of("Saturn") in (2, 11, 12) or house_of("Moon") in (3, 8, 12) or house_of("Venus") == 12:
        add_remedy(
            "rem_wealth_west_piggybank",
            "Wealth",
            ("Wealth Retention — 43-Day West Clay Piggy Bank", "ধন সঞ্চয় — পশ্চিম দিকে ৪৩ দিনের মাটির ভাঁড়", "धन संचय — पश्चिम दिशा मिट्टी गुल्लक उपाय"),
            (
                "Keep a clay piggy bank in the West zone of your home, save a small amount daily for 43 days, then gift sweets/useful items to young children or help your sister.",
                "ঘরের পশ্চিম দিকে একটি মাটির ভাঁড় রেখে টানা ৪৩ দিন অল্প করে টাকা জমান এবং পরে তা দিয়ে ছোট শিশুদের মিষ্টি/উপহার দিন বা বোনকে সাহায্য করুন।",
                "घर की पश्चिम दिशा में मिट्टी का गुल्लक रखकर 43 दिन तक प्रतिदिन कुछ धन डालें, फिर उससे छोटे बच्चों को मिठाई/उपहार दें या बहन की सहायता करें।",
            ),
        )

    # --- 4. Universal Astro-Vastu Correlates ---
    astro_vastu.append({
        "code": "vastu_ne_jupiter",
        "title": _pick(
            lang,
            "North-East (Ishan Kon) = Jupiter & Health Purity",
            "ঈশান কোণ (North-East) = বৃহস্পতি ও স্বাস্থ্যের শুদ্ধতা",
            "ईशान कोण (North-East) = गुरु और स्वास्थ्य शुद्धता",
        ),
        "description": _pick(
            lang,
            "Keep clean drinking water/purifier in the North-East to support Jupiter & wealth flow; never store medicines or first-aid kits in the North-East (move daily medicines to North-West).",
            "ঈশান কোণে পরিষ্কার পানীয় জল/পিউরিফায়ার রাখলে বৃহস্পতি ও ধনপ্রবাহ বাড়ে; কিন্তু ঈশান কোণে কখনোই ওষুধ বা ফার্স্ট-এড রাখবেন না (দৈনিক ওষুধ উত্তর-পশ্চিমে রাখুন)।",
            "ईशान कोण में स्वच्छ जल/प्यूरीफायर रखने से गुरु व धन प्रवाह बढ़ता है; ईशान कोण में दवाइयाँ बिल्कुल न रखें (दवाइयाँ उत्तर-पश्चिम दिशा में रखें)।",
        ),
    })
    if same_house("Saturn", "Moon"):
        astro_vastu.append({
            "code": "vastu_saturn_moon_damp",
            "title": _pick(
                lang,
                "Saturn–Moon Conjunction — Check Wall Dampness",
                "শনি-চন্দ্র যুতি — ঘরের ড্যাম্প/সিলন পরীক্ষা",
                "शनि-चंद्र युति — घर में सीलन की जांच",
            ),
            "description": _pick(
                lang,
                "Saturn-Moon conjunction often mirrors dampness/seepage in walls; repair water leaks promptly.",
                "শনি-চন্দ্র যুতির প্রভাবে ঘরের দেওয়ালে সিলন বা ড্যাম্প দেখা দিতে পারে; লিকেজ দ্রুত মেরামত করুন।",
                "शनि-चंद्रमा युति होने पर घर की दीवारों में सीलन रह सकती है; रिसाव को तुरंत ठीक करवाएँ।",
            ),
        })

    return {
        "sutras": sutras,
        "medical_yogas": medical_yogas,
        "remedies": remedies,
        "astro_vastu": astro_vastu,
    }


def evaluate_lagna_gochar_overlays(
    *,
    d1_planets: list[Any],
    transit_positions: dict[str, dict[str, Any]],
    gender: str = "male",
    language: str = "en",
) -> dict[str, Any]:
    """Evaluates Jupiter & Saturn transits over natal Lagna-chart planets
    (conjunction 1/1, opposition 1/7, and trine 5/9) plus Life-Event triggers.
    """
    lang = language if language in ("en", "bn", "hi") else "en"
    jup_sign = int((transit_positions.get("Jupiter") or {}).get("sign_num", 0) or 0)
    sat_sign = int((transit_positions.get("Saturn") or {}).get("sign_num", 0) or 0)
    rahu_sign = int((transit_positions.get("Rahu") or {}).get("sign_num", 0) or 0)
    ketu_sign = int((transit_positions.get("Ketu") or {}).get("sign_num", 0) or 0)

    jupiter_overlays: list[dict[str, str]] = []
    saturn_overlays: list[dict[str, str]] = []
    event_triggers: list[dict[str, str]] = []

    natal_by_name: dict[str, int] = {}
    for p in d1_planets:
        name = getattr(p, "name", "")
        s_num = int(getattr(p, "sign_num", 0) or 0)
        if name and name != "Asc" and 1 <= s_num <= 12:
            natal_by_name[name] = s_num

    for natal_planet, n_sign in natal_by_name.items():
        if jup_sign and natal_planet in JUPITER_NATAL_PLANET_EFFECTS:
            rel = _aspect_relation(jup_sign, n_sign)
            if rel:
                jupiter_overlays.append({
                    "transit_planet": "Jupiter",
                    "natal_planet": natal_planet,
                    "relation": rel,
                    "effect": _pick(lang, *JUPITER_NATAL_PLANET_EFFECTS[natal_planet]),
                })
        if sat_sign and natal_planet in SATURN_NATAL_PLANET_EFFECTS:
            rel = _aspect_relation(sat_sign, n_sign)
            if rel:
                saturn_overlays.append({
                    "transit_planet": "Saturn",
                    "natal_planet": natal_planet,
                    "relation": rel,
                    "effect": _pick(lang, *SATURN_NATAL_PLANET_EFFECTS[natal_planet]),
                })

    # Event Triggers
    marriage_target = "Mars" if gender == "female" else "Venus"
    if jup_sign and marriage_target in natal_by_name and _aspect_relation(jup_sign, natal_by_name[marriage_target]):
        event_triggers.append({
            "event": _pick(lang, "Marriage / Relationship", "বিবাহ ও সম্পর্ক", "विवाह एवं संबंध"),
            "trigger": f"Jupiter -> Natal {marriage_target}",
            "description": _pick(
                lang,
                f"Jupiter transits in harmony ({_aspect_relation(jup_sign, natal_by_name[marriage_target])}) with natal {marriage_target}, activating marriage/relationship milestones.",
                f"বৃহস্পতির গোচর জন্মকালীন {marriage_target}-এর সাথে শুভ সংযোগে থাকায় বিবাহ ও সম্পর্কের যোগ সক্রিয় রয়েছে।",
                f"गुरु का गोचर जन्मकालीन {marriage_target} पर होने से विवाह और संबंधों का प्रबल योग सक्रिय है।",
            ),
        })

    if jup_sign and ("Jupiter" in natal_by_name and _aspect_relation(jup_sign, natal_by_name["Jupiter"]) or jup_sign == 5):
        event_triggers.append({
            "event": _pick(lang, "Childbirth / Family Growth", "সন্তান ও পরিবার বৃদ্ধি", "संतान प्राप्ति एवं परिवार"),
            "trigger": "Jupiter -> Natal Jupiter / Leo",
            "description": _pick(
                lang,
                "Jupiter aligns with natal Jupiter or Leo Rashi, supporting family expansion & children's milestones.",
                "বৃহস্পতির এই অবস্থান সন্তান ও পরিবারের উন্নতি এবং শুভ মাঙ্গলিক কাজের সহায়ক।",
                "गुरु का यह गोचर संतान प्राप्ति एवं पारिवारिक शुभ कार्यों के लिए सहायक है।",
            ),
        })

    if (sat_sign and "Saturn" in natal_by_name and _aspect_relation(sat_sign, natal_by_name["Saturn"])) or (
        jup_sign and "Sun" in natal_by_name and _aspect_relation(jup_sign, natal_by_name["Sun"])
    ):
        event_triggers.append({
            "event": _pick(lang, "Job & Promotion", "চাকরি ও পদোন্নতি", "नौकरी और पदोन्नति"),
            "trigger": "Saturn/Jupiter -> Natal Saturn/Sun",
            "description": _pick(
                lang,
                "Active transit alignment with natal Saturn/Sun indicates career restructuring, role shift, or promotion.",
                "জন্মকালীন শনি বা সূর্যের ওপর গোচর সংযোগে কর্মক্ষেত্রে পদোন্নতি বা পেশাগত পরিবর্তনের যোগ রয়েছে।",
                "जन्मकालीन शनि या सूर्य पर गोचर से करियर बदलाव, नौकरी या पदोन्नति के योग बन रहे हैं।",
            ),
        })

    if rahu_sign and (
        ("Rahu" in natal_by_name and _aspect_relation(rahu_sign, natal_by_name["Rahu"]))
        or ("Asc" in natal_by_name and _aspect_relation(rahu_sign, natal_by_name["Asc"]))
    ) or (ketu_sign and "Ketu" in natal_by_name and _aspect_relation(ketu_sign, natal_by_name["Ketu"])):
        event_triggers.append({
            "event": _pick(lang, "Health & Joint Care", "স্বাস্থ্য ও স্নায়ু সতর্কতা", "स्वास्थ्य और सावधानी"),
            "trigger": "Rahu/Ketu Transit",
            "description": _pick(
                lang,
                "Nodal transit advises extra care with diagnostics, medication reactions, and joint/nerve rest.",
                "রাহু/কেতু গোচরের কারণে স্বাস্থ্য পরীক্ষা, ওষুধের ব্যবহার ও গাঁটের যত্নে বাড়তি সতর্কতা রাখুন।",
                "राहु/केतु गोचर के कारण स्वास्थ्य जांच, दवा के रिएक्शन और जोड़ों की देखभाल में सावधानी रखें।",
            ),
        })

    return {
        "jupiter_overlays": jupiter_overlays,
        "saturn_overlays": saturn_overlays,
        "event_triggers": event_triggers,
    }
