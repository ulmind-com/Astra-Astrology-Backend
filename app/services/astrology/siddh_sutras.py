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


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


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

    t_sign = {name: transit_sign(name) for name in PLANET_LOCAL}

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
        if (key, trigger) in seen:
            return
        seen.add((key, trigger))
        event_triggers.append({
            "event": _pick(lang, *event),
            "trigger": trigger,
            "description": _pick(lang, *desc),
        })

    def rel_tag(distance: int) -> str:
        return BNN_RELATIONS[distance][0]

    jup = t_sign["Jupiter"]

    # Marriage: Jupiter over natal Venus (man) / natal Mars (woman), incl. trine & 1/7.
    marriage_targets = ["Mars"] if sex == "female" else ["Venus"] if sex == "male" else ["Venus", "Mars"]
    for target in marriage_targets:
        d = link("Jupiter", target, MARRIAGE_RELATIONS)
        if d:
            add_event(
                "marriage",
                ("Marriage / Relationship", "বিবাহ ও সম্পর্ক", "विवाह एवं संबंध"),
                f"Jupiter -> Natal {target} ({rel_tag(d)})",
                (
                    f"Jupiter is transiting natal {target} ({rel_tag(d)}), the classic window for "
                    "marriage or a committed relationship.",
                    f"গোচরের বৃহস্পতি জন্মকালীন {PLANET_BN_GENITIVE[target]} ওপর ({rel_tag(d)}); "
                    "বিবাহ বা স্থায়ী সম্পর্কের যোগ সক্রিয়।",
                    f"गोचर का गुरु जन्मकालीन {_pick('hi', *PLANET_LOCAL[target])} पर ({rel_tag(d)}); "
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
