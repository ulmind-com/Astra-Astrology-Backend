"""Rich Personalized Story & Web-Parity Content Builder for Kundli PDFs (en/bn/hi).

Transforms deterministic NASA JPL ephemeris, BPHS, Dasha, Kaal Purusha, Nakshatra,
Planetary Dignity, and Live Gochar data into engaging, publication-grade story
chapters and tables so the PDF matches 100% of `/kundli` web insights and
delivers a 65-85+ page 'Value for Money' dossier with zero blank filler.
"""

from __future__ import annotations

from typing import Any

from app.services.astrology.kundli_house_readings import PLANET_NAMES

RASHI_ARCHETYPES: dict[int, dict[str, tuple[str, str, str]]] = {
    1: {
        "name": ("Aries (Mesha)", "মেষ (Aries)", "मेष (Aries)"),
        "story": (
            "pioneering courage, decisive action, and a natural instinct to lead from the front. You thrive when given autonomy and fresh challenges, though cultivating patience turns raw speed into lasting mastery.",
            "অদম্য সাহস, দ্রুত সিদ্ধান্ত নেওয়ার ক্ষমতা এবং সামনে থেকে নেতৃত্ব দেওয়ার সহজাত প্রবৃত্তি। স্বাধীনভাবে নতুন চ্যালেঞ্জ নিলে আপনি দ্রুত উন্নতি করেন; তবে ধৈর্য ধরে রাখলে সাফল্য আরও স্থায়ী হয়।",
            "अदम्य साहस, निर्णायक नेतृत्व और नई शुरुआत करने की स्वाभाविक ऊर्जा। स्वतंत्र कार्य और चुनौतियों में आप श्रेष्ठ प्रदर्शन करते हैं; धैर्य जोड़ने से सफलता स्थायी होती है।",
        ),
    },
    2: {
        "name": ("Taurus (Vrishabha)", "বৃষ (Taurus)", "वृषभ (Taurus)"),
        "story": (
            "grounded steadiness, refined taste, and remarkable staying power. Once you commit to a goal or relationship, you build it brick by brick with patience, loyalty, and an eye for enduring quality.",
            "স্থিরতা, রুচিশীলতা এবং অসাধারণ ধৈর্যশক্তি। কোনো লক্ষ্য বা সম্পর্কে একবার প্রতিশ্রুতিবদ্ধ হলে আপনি ধাপে ধাপে নিষ্ঠা ও মানের সাথে তা গড়ে তোলেন।",
            "स्थिरता, सुरुचिपूर्ण दृष्टिकोण और अद्भुत धैर्य। एक बार किसी लक्ष्य या रिश्ते में जुड़ने पर आप निष्ठा और गुणवत्ता के साथ उसे स्थायी रूप देते हैं।",
        ),
    },
    3: {
        "name": ("Gemini (Mithuna)", "মিথুন (Gemini)", "मिथुन (Gemini)"),
        "story": (
            "intellectual agility, expressive communication, and curiosity across multiple fields. Your mind connects ideas rapidly, making you persuasive in dialogue, commerce, writing, and strategic networking.",
            "তীক্ষ্ণ বুদ্ধিমত্তা, চমৎকার বাগ্মিতা এবং বহুমুখী কৌতূহল। দ্রুত চিন্তা ও সংযোগ গড়ার ক্ষমতাই আপনাকে লেখালেখি, ব্যবসা, যোগাযোগ ও কৌশলে এগিয়ে রাখে।",
            "तीव्र बुद्धि, प्रभावशाली संवाद और बहुमुखी जिज्ञासा। विचारों को तेजी से जोड़ने की क्षमता आपको संचार, व्यापार और रणनीति में आगे रखती है।",
        ),
    },
    4: {
        "name": ("Cancer (Karka)", "কর্কট (Cancer)", "कर्क (Cancer)"),
        "story": (
            "deep emotional intuition, protective care for loved ones, and strong memory. You sense unspoken moods in any room and flourish when your home, inner peace, and creative instincts are nurtured.",
            "গভীর সংবেদনশীলতা, প্রিয়জনদের প্রতি যত্নশীলতা এবং প্রখর অন্তর্দৃষ্টি। ঘরের শান্তি ও মানসিক নিরাপত্তা বজায় থাকলে আপনার সৃজনশীলতা ও ভাগ্য উজ্জ্বল হয়।",
            "गहरी संवेदनशीलता, अपनों के प्रति सुरक्षा भाव और प्रबल अंतर्ज्ञान। पारिवारिक शांति और भावनात्मक संतुलन आपके उत्कर्ष की कुंजी है।",
        ),
    },
    5: {
        "name": ("Leo (Simha)", "সিংহ (Leo)", "सिंह (Leo)"),
        "story": (
            "royal warmth, natural dignity, and creative self-expression. People notice your presence effortlessly; when you pair confidence with generosity, you inspire loyalty and command respect.",
            "রাজকীয় ব্যক্তিত্ব, আত্মসম্মান এবং সৃজনশীল নেতৃত্ব। আপনার উপস্থিতি সহজেই সবার নজর কাড়ে; আত্মবিশ্বাসের সাথে উদারতা যুক্ত হলে মানুষ আপনার প্রতি অনুগত থাকে।",
            "तेजस्वी व्यक्तित्व, स्वाभिमान और रचनात्मक नेतृत्व। आपकी उपस्थिति स्वतः प्रभाव छोड़ती है; आत्मविश्वास व उदारता से आप बड़ा सम्मान अर्जित करते हैं।",
        ),
    },
    6: {
        "name": ("Virgo (Kanya)", "কন্যা (Virgo)", "कन्या (Virgo)"),
        "story": (
            "analytical precision, craftsmanship, and a desire to refine everything you touch. You spot details others miss, excelling in problem-solving, research, finance, healing, and structured execution.",
            "সূক্ষ্ম বিশ্লেষণী ক্ষমতা, নিখুঁত কাজের ধরন এবং সেবামূলক মনোভাব। অন্যরা যা এড়িয়ে যায় তা আপনি সহজেই ধরতে পারেন, যা আপনাকে গবেষণা, অর্থ ও সমস্যা সমাধানে দক্ষ করে।",
            "सूक्ष्म विश्लेषण क्षमता, कार्यकुशलता और सुव्यवस्थित दृष्टिकोण। बारीकियों को पकड़ने की कला आपको शोध, वित्त और समस्या समाधान में विशिष्ट बनाती है।",
        ),
    },
    7: {
        "name": ("Libra (Tula)", "তুলা (Libra)", "तुला (Libra)"),
        "story": (
            "diplomatic grace, aesthetic balance, and a deep sense of fairness. You naturally harmonize opposing viewpoints and prosper through partnerships, negotiation, design, law, and refined social alliances.",
            "কূটনৈতিক সৌজন্য, সৌন্দর্যবোধ এবং ন্যায়পরায়ণতা। বিপরীত মতকে একসূত্রে গাঁথার ক্ষমতা আপনাকে অংশীদারিত্ব, আলোচনা ও সামাজিক সম্পর্কে সফল করে।",
            "कूटनीतिक सौम्यता, सौंदर्यबोध और न्यायप्रियता। संतुलन बनाने की कला आपको साझेदारी, संवाद और सामाजिक प्रतिष्ठा में सफलता दिलाती है।",
        ),
    },
    8: {
        "name": ("Scorpio (Vrishchika)", "বৃশ্চিক (Scorpio)", "वृश्चिक (Scorpio)"),
        "story": (
            "quiet intensity, psychological depth, and phoenix-like resilience. You rarely settle for surface answers—your strength lies in research, transformation, crisis mastery, and unwavering determination.",
            "গভীর অন্তর্দৃষ্টি, মানসিক দৃঢ়তা এবং সংকট থেকে ফিনিক্সের মতো ঘুরে দাঁড়ানোর শক্তি। ভাসাভাসা উত্তরের বদলে আপনি সবসময় বিষয়ের গভীরে যেতে ভালোবাসেন।",
            "गहन अंतर्दृष्टि, मानसिक दृढ़ता और संकट से पुनः उठ खड़े होने की अद्भुत शक्ति। आप सतही बातों के बजाय सत्य की गहराई तक जाते हैं।",
        ),
    },
    9: {
        "name": ("Sagittarius (Dhanu)", "ধনু (Sagittarius)", "धनु (Sagittarius)"),
        "story": (
            "philosophical optimism, love of higher wisdom, and an expansive worldview. Guided by ethics, mentorship, and long-range vision, you attract fortune through learning, teaching, and purposeful travel.",
            "দার্শনিক আশাবাদ, উচ্চজ্ঞান অর্জনের আগ্রহ এবং বৃহৎ দৃষ্টিভঙ্গি। নৈতিকতা, শিক্ষা ও দূরদর্শিতার মাধ্যমে আপনার জীবনে ভাগ্যোদয় ঘটে।",
            "दार्शनिक आशावाद, उच्च ज्ञान की जिज्ञासा और व्यापक दृष्टिकोण। नैतिकता, शिक्षा और दूरदर्शिता से आपके जीवन में भाग्योदय होता है।",
        ),
    },
    10: {
        "name": ("Capricorn (Makara)", "মকর (Capricorn)", "मकर (Capricorn)"),
        "story": (
            "disciplined ambition, strategic patience, and long-term endurance. Like a mountain climber, you rise steadily over time—building authority, reputation, and tangible achievements that stand the test of years.",
            "শৃঙ্খলাবদ্ধ উচ্চাকাঙ্ক্ষা, বাস্তববাদী ধৈর্য এবং দীর্ঘমেয়াদী পরিশ্রম। সময়ের সাথে সাথে আপনি ধাপে ধাপে দৃঢ় অবস্থান, সম্মান ও স্থায়ী সাফল্য অর্জন করেন।",
            "अनुशासित महत्वाकांक्षा, व्यावहारिक धैर्य और दीर्घकालिक परिश्रम। समय के साथ आप क्रमशः स्थायी पद, प्रतिष्ठा और ठोस सफलता प्राप्त करते हैं।",
        ),
    },
    11: {
        "name": ("Aquarius (Kumbha)", "কুম্ভ (Aquarius)", "कुंभ (Aquarius)"),
        "story": (
            "original thinking, humanitarian vision, and independent spirit. You thrive in forward-looking communities, technology, systems thinking, and unconventional paths that benefit a wider circle.",
            "মৌলিক চিন্তাভাবনা, মানবিক দৃষ্টিভঙ্গি এবং স্বাধীনচেতা মন। প্রযুক্তি, আধুনিক ব্যবস্থা ও বৃহত্তর সমাজের কল্যাণমূলক কাজে আপনি স্বচ্ছন্দ বোধ করেন।",
            "मौलिक सोच, मानवतावादी दृष्टिकोण और स्वतंत्र विचार। तकनीक, नवाचार और व्यापक सामाजिक नेटवर्क में आपकी प्रतिभा निखरती है।",
        ),
    },
    12: {
        "name": ("Pisces (Meena)", "মীন (Pisces)", "मीन (Pisces)"),
        "story": (
            "imaginative empathy, spiritual depth, and intuitive wisdom. You bridge practical reality with inspiration—excelling in creative arts, healing, advisory roles, and compassionate leadership.",
            "কল্পনাশক্তি, আধ্যাত্মিক গভীরতা এবং সহানুভূতিশীল প্রজ্ঞা। সৃজনশীলতা, পরামর্শদান, আরোগ্য ও অন্তর্দৃষ্টির মাধ্যমে আপনি মানুষের জীবনে ইতিবাচক প্রভাব ফেলেন।",
            "कल्पनाशीलता, आध्यात्मिक गहराई और करुणामय प्रज्ञा। कला, परामर्श, उपचार और अंतर्ज्ञान के क्षेत्रों में आप विशेष प्रभाव छोड़ते हैं।",
        ),
    },
}


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def build_life_story_chapters(
    *,
    kd: dict[str, Any],
    gochar: dict[str, Any] | None,
    c_name: str,
    gender: str,
    lang: str,
) -> list[dict[str, str]]:
    """Builds 5 deeply personalized, narrative story chapters for the native."""
    d1_asc = int(kd.get("d1_asc_sign", 1) or 1)
    d9_asc = int(kd.get("d9_asc_sign", 1) or 1)
    p_info = kd.get("planetary_info", {}) or {}
    moon_rasi = str(p_info.get("rasi", "Aries"))
    moon_nak = str(p_info.get("nakshatra", "Ashwini"))
    nak_lord = str(p_info.get("nakshatra_lord", "Ketu"))
    cur_dasha = kd.get("current_dasha") or {}
    md_lord = str(cur_dasha.get("mahadasha_lord", "Jupiter"))
    ad_lord = str(cur_dasha.get("antardasha_lord", "Saturn"))
    d_verdict = (
        cur_dasha.get("verdict_bn" if lang == "bn" else "verdict_hi" if lang == "hi" else "verdict")
        or ""
    )
    d_guidance = (
        cur_dasha.get("guidance_bn" if lang == "bn" else "guidance_hi" if lang == "hi" else "guidance")
        or ""
    )

    asc_meta = RASHI_ARCHETYPES.get(d1_asc, RASHI_ARCHETYPES[1])
    d9_meta = RASHI_ARCHETYPES.get(d9_asc, RASHI_ARCHETYPES[1])
    asc_name = _pick(lang, *asc_meta["name"])
    asc_story = _pick(lang, *asc_meta["story"])
    d9_name = _pick(lang, *d9_meta["name"])

    houses = {
        int(h.get("house_number") or h.get("house", 0)): h
        for h in kd.get("house_predictions", [])
        if isinstance(h, dict)
    }

    def _h_txt(h_num: int, field: str) -> str:
        h = houses.get(h_num, {})
        suf = "_bn" if lang == "bn" else "_hi" if lang == "hi" else ""
        return str(h.get(f"{field}{suf}") or h.get(field) or "")

    # 1. Personality & Soul Blueprint
    p_title = _pick(
        lang,
        f"Chapter I: Who You Are — {c_name}'s Cosmic Personality Story",
        f"অধ্যায় ১: আপনার ব্যক্তিত্বের গল্প — {c_name}-এর জন্মগত স্বভাব ও আত্মপরিচয়",
        f"अध्याय १: आपका व्यक्तित्व — {c_name} की जन्मजात प्रकृति एवं जीवन दृष्टि",
    )
    p_body = _pick(
        lang,
        f"Born under {asc_name} Ascendant, {c_name} carries a core life signature defined by {asc_story} "
        f"While your Lagna shapes how the world experiences you on first meeting, your emotional compass rests in {moon_rasi} Moon Rashi and {moon_nak} Nakshatra (governed by {nak_lord}). "
        f"This Moon-Nakshatra pairing colours your inner instincts, memory patterns, and the kind of environments where you feel genuinely safe and inspired. "
        f"Beneath the surface, your Navamsha (D9) rises in {d9_name}, revealing how your character matures with age—turning early life lessons into quiet wisdom and inner strength. "
        f"{_h_txt(1, 'overview')}",
        f"{asc_name} লগ্নে জন্মগ্রহণ করায় {c_name}-এর মূল জীবনধারার মধ্যে রয়েছে {asc_story} "
        f"লগ্ন যেখানে আপনার বাহ্যিক ব্যক্তিত্ব ও কর্মশক্তি নির্ধারণ করে, সেখানে আপনার মনের গভীর অনুভূতি ও মানসিক প্রতিক্রিয়া পরিচালিত হয় {moon_rasi} রাশি ও {moon_nak} নক্ষত্র (অধিপতি {nak_lord}) দ্বারা। "
        f"বয়স ও অভিজ্ঞতা বাড়ার সাথে সাথে আপনার নবাংশ (D9) লগ্ন {d9_name} আপনার ভেতরের পরিপক্বতা, আত্মবিশ্বাস এবং জীবনের মূল লক্ষ্যকে আরও স্পষ্ট করে তোলে। "
        f"{_h_txt(1, 'overview')}",
        f"{asc_name} लग्न में जन्म लेने के कारण {c_name} के स्वभाव में {asc_story} "
        f"लग्न जहाँ आपके बाहरी व्यक्तित्व और कार्यशैली को आकार देता है, वहीं आपका मन और भावनात्मक संवेदनशीलता {moon_rasi} राशि तथा {moon_nak} नक्षत्र (स्वामी {nak_lord}) से संचालित होती है। "
        f"आयु और अनुभव के साथ आपका नवांश (D9) लग्न {d9_name} आपके भीतर की परिपक्वता और आत्मबल को निखारता है। "
        f"{_h_txt(1, 'overview')}",
    )

    # 2. Career, Ambition & Wealth Story
    c_title = _pick(
        lang,
        "Chapter II: Career Trajectory, Authority & Wealth DNA",
        "অধ্যায় ২: কর্মজীবন, সাফল্যের ধারা ও অর্থভাগ্যের গল্প",
        "अध्याय २: करियर, पद-प्रतिष्ठा एवं धन-समृद्धि का मार्ग",
    )
    c_body = _pick(
        lang,
        f"Your professional journey is anchored by the interplay of your 10th House (Karma), 2nd House (Accumulated Wealth), and 11th House (Gains & Networks). "
        f"{_h_txt(10, 'career_wealth_effect')} {_h_txt(2, 'career_wealth_effect')} {_h_txt(11, 'career_wealth_effect')} "
        f"Rather than chasing short-lived trends, your chart rewards consistent skill-building, ethical alliances, and timing major career moves with supportive planetary Dashas.",
        f"আপনার কর্মজীবন ও আর্থিক উত্থান মূলত দশম ভাব (কর্ম), দ্বিতীয় ভাব (সঞ্চিত ধন) এবং একাদশ ভাবের (আয় ও লাভ) সম্মিলিত শক্তির ওপর দাঁড়িয়ে আছে। "
        f"{_h_txt(10, 'career_wealth_effect')} {_h_txt(2, 'career_wealth_effect')} {_h_txt(11, 'career_wealth_effect')} "
        f"ক্ষুদ্র লাভের পেছনে না ছুটে ধারাবাহিক দক্ষতা বৃদ্ধি, সঠিক মানুষের সাথে সংযোগ এবং শুভ দশাকালের সদ্ব্যবহার করলে আপনার আর্থিক ভিত্তি দীর্ঘমেয়াদে অত্যন্ত দৃঢ় হয়।",
        f"आपका व्यावसायिक उत्थान और आर्थिक समृद्धि दशम भाव (कर्म), द्वितीय भाव (संचित धन) और एकादश भाव (लाभ) के संतुलन पर आधारित है। "
        f"{_h_txt(10, 'career_wealth_effect')} {_h_txt(2, 'career_wealth_effect')} {_h_txt(11, 'career_wealth_effect')} "
        f"निरंतर कौशल विकास, विश्वसनीय सहयोग और अनुकूल दशाओं के समय लिए गए निर्णय आपको स्थायी उन्नति दिलाते हैं।",
    )

    # 3. Love, Marriage & Domestic Harmony
    r_title = _pick(
        lang,
        "Chapter III: Relationships, Marriage & Domestic Sanctuary",
        "অধ্যায় ৩: প্রেম, দাম্পত্য জীবন ও পারিবারিক শান্তির গল্প",
        "अध्याय ३: प्रेम, विवाह, जीवनसाथी एवं पारिवारिक सुख",
    )
    r_body = _pick(
        lang,
        f"In Vedic astrology, the 7th House shows the mirror of partnership while the 4th House reveals the warmth of your home and heart, and the Navamsha (D9) in {d9_name} confirms the deeper bond of marriage. "
        f"{_h_txt(7, 'relationship_family_effect')} {_h_txt(4, 'relationship_family_effect')} "
        f"Open dialogue, mutual respect for personal space, and shared spiritual or family rituals strengthen long-term harmony.",
        f"বৈদিক জ্যোতিষে সপ্তম ভাব জীবনসঙ্গী ও অংশীদারিত্বের প্রতিফলন ঘটায়, চতুর্থ ভাব গৃহসুখ ও মায়ের আশীর্বাদ নির্দেশ করে এবং {d9_name} নবাংশ দাম্পত্যের গভীরতা প্রকাশ করে। "
        f"{_h_txt(7, 'relationship_family_effect')} {_h_txt(4, 'relationship_family_effect')} "
        f"সঙ্গীর সাথে স্বচ্ছ আলোচনা, পারস্পরিক শ্রদ্ধা এবং পরিবারের প্রতি যত্ন আপনার দাম্পত্য ও গৃহজীবনকে সুখময় রাখে।",
        f"वैदिक ज्योतिष में सप्तम भाव जीवनसाथी व साझेदारी का दर्पण है, चतुर्थ भाव गृह सुख दर्शाता है और {d9_name} नवांश विवाह की गहराई स्पष्ट करता है। "
        f"{_h_txt(7, 'relationship_family_effect')} {_h_txt(4, 'relationship_family_effect')} "
        f"आपसी संवाद, सम्मान और पारिवारिक सामंजस्य आपके वैवाहिक जीवन को सुदृढ़ बनाता है।",
    )

    # 4. Health, Energy & Inner Balance
    h_title = _pick(
        lang,
        "Chapter IV: Vitality, Mental Balance & Preventive Care",
        "অধ্যায় ৪: স্বাস্থ্য, প্রাণশক্তি ও প্রতিরোধমূলক জীবনচর্চা",
        "अध्याय ४: स्वास्थ्य, प्राणशक्ति एवं संतुलित जीवनशैली",
    )
    h_body = _pick(
        lang,
        f"Your physical resilience and stress-recovery rhythm are governed by the 1st, 6th, and 8th Houses alongside Moon's strength in {moon_rasi}. "
        f"{_h_txt(6, 'overview')} {_h_txt(8, 'overview')} "
        f"Regular sleep cycles, mindful hydration, morning sunlight, and targeted planetary remedies keep your vitality steady through demanding phases.",
        f"আপনার শারীরিক সক্ষমতা ও মানসিক চাপ সামলানোর শক্তি লগ্ন, ষষ্ঠ ও অষ্টম ভাব এবং {moon_rasi} রাশিতে চন্দ্রের অবস্থানের ওপর নির্ভর করে। "
        f"{_h_txt(6, 'overview')} {_h_txt(8, 'overview')} "
        f"নিয়মিত ঘুম, পর্যাপ্ত জলপান, সকালের রোদ এবং চার্ট-সম্মত ঘরোয়া প্রতিকার আপনার জীবনীশক্তিকে ভারসাম্যপূর্ণ রাখে।",
        f"आपका शारीरिक स्वास्थ्य और मानसिक संतुलन लग्न, षष्ठ व अष्टम भाव तथा {moon_rasi} राशि में चंद्रमा की स्थिति से जुड़ा है। "
        f"{_h_txt(6, 'overview')} {_h_txt(8, 'overview')} "
        f"नियमित निद्रा, पर्याप्त जल, प्रातःकालीन सूर्य प्रकाश और शास्त्रीय उपाय आपकी ऊर्जा को स्थिर रखते हैं।",
    )

    # 5. Current Karmic Chapter: Dasha + Live Gochar
    g_score = gochar.get("overall_score", 60) if gochar else 60
    g_sum = (
        gochar.get("summary_bn" if lang == "bn" else "summary_hi" if lang == "hi" else "summary_en", "")
        if gochar
        else ""
    )
    sat_lbl = ""
    if gochar and isinstance(gochar.get("saturn_status"), dict):
        ss = gochar["saturn_status"]
        sat_lbl = str(ss.get("label_bn" if lang == "bn" else "label_hi" if lang == "hi" else "label_en") or "")

    k_title = _pick(
        lang,
        f"Chapter V: Your Current Chapter — {md_lord} Mahadasha / {ad_lord} Antardasha & Live Gochar",
        f"অধ্যায় ৫: বর্তমান সময়কাল — {md_lord} মহাদশা / {ad_lord} অন্তর্দশা ও লাইভ গোচর",
        f"अध्याय ५: वर्तमान समयचक्र — {md_lord} महादशा / {ad_lord} अंतर्दशा एवं लाइव गोचर",
    )
    k_body = _pick(
        lang,
        f"You are currently walking through {md_lord} Mahadasha and {ad_lord} Antardasha ({cur_dasha.get('start_date', '')} to {cur_dasha.get('end_date', '')}). "
        f"{d_verdict} {d_guidance} "
        f"Overlaying today's live planetary transit (Gochar Score: {g_score}/100; Saturn Phase: {sat_lbl}), {g_sum}",
        f"বর্তমানে আপনার জীবনে {md_lord} মহাদশা ও {ad_lord} অন্তর্দশা চলছে ({cur_dasha.get('start_date', '')} থেকে {cur_dasha.get('end_date', '')})। "
        f"{d_verdict} {d_guidance} "
        f"আজকের লাইভ গোচর অনুযায়ী আপনার গোচর স্কোর {g_score}/১০০ (শনি অবস্থা: {sat_lbl})। {g_sum}",
        f"वर्तमान में आप {md_lord} महादशा और {ad_lord} अंतर्दशा ({cur_dasha.get('start_date', '')} से {cur_dasha.get('end_date', '')}) से गुजर रहे हैं। "
        f"{d_verdict} {d_guidance} "
        f"आज के लाइव गोचर के अनुसार आपका गोचर स्कोर {g_score}/100 (शनि स्थिति: {sat_lbl}) है। {g_sum}",
    )

    # 6. Spiritual Dharma, Rahu-Ketu Karmic Axis & Soul Purpose
    s_title = _pick(
        lang,
        "Chapter VI: Spiritual Dharma, Rahu-Ketu Axis & Soul Purpose",
        "অধ্যায় ৬: আধ্যাত্মিক ধর্ম, রাহু-কেতু কর্মধারা ও আত্মিক উদ্দেশ্য",
        "अध्याय ६: आध्यात्मिक धर्म, राहु-केतु कर्मधारा एवं आत्मिक उद्देश्य",
    )
    s_body = _pick(
        lang,
        f"Your evolutionary compass is shaped by the 9th House of Dharma, the 12th House of liberation, and the Rahu-Ketu nodal axis. "
        f"{_h_txt(9, 'overview')} {_h_txt(12, 'overview')} "
        f"Whenever you align ambition with integrity and service, unseen doors open effortlessly and obstacles dissolve.",
        f"আপনার জীবনের আধ্যাত্মিক দিকনির্দেশনা নবম (ধর্ম) ভাব, দ্বাদশ (মোক্ষ) ভাব এবং রাহু-কেতুর কর্মধারার ওপর প্রতিষ্ঠিত। "
        f"{_h_txt(9, 'overview')} {_h_txt(12, 'overview')} "
        f"যখনই আপনি উচ্চাকাঙ্ক্ষার সাথে সততা ও পরোপকারকে যুক্ত করেন, অদৃশ্য সৌভাগ্যের দরজা আপনার জন্য খুলে যায়।",
        f"आपकी आध्यात्मिक दिशा नवम (धर्म) भाव, द्वादश (मोक्ष) भाव तथा राहु-केतु के कर्म-अक्ष से निर्धारित होती है। "
        f"{_h_txt(9, 'overview')} {_h_txt(12, 'overview')} "
        f"जब आप महत्वाकांक्षा के साथ सत्य और सेवा को जोड़ते हैं, तो जीवन में सहज ही शुभ अवसर प्रकट होते हैं।",
    )

    # 7. Education, Intellect, Social Network & Gains
    e_title = _pick(
        lang,
        "Chapter VII: Intellect, Higher Learning, Friendships & Fulfillment of Desires",
        "অধ্যায় ৭: প্রজ্ঞা, উচ্চশিক্ষা, মিত্রমণ্ডল ও ইচ্ছাপূরণ",
        "अध्याय ७: प्रज्ञा, उच्च शिक्षा, मित्र मंडल एवं इच्छापूर्ति",
    )
    e_body = _pick(
        lang,
        f"Your 5th House of creative intelligence and 11th House of gains and alliances govern how ideas convert into lasting influence. "
        f"{_h_txt(5, 'overview')} {_h_txt(11, 'overview')} "
        f"Cultivating wise mentors and principled collaborations multiplies both intellectual joy and long-term prosperity.",
        f"আপনার পঞ্চম (বিদ্যা ও সৃজনশীলতা) এবং একাদশ (লাভ ও মিত্রমণ্ডল) ভাব নির্ধারণ করে কীভাবে আপনার মেধা স্থায়ী সমৃদ্ধিতে রূপান্তরিত হবে। "
        f"{_h_txt(5, 'overview')} {_h_txt(11, 'overview')} "
        f"সৎ পরামর্শদাতা ও নীতিবান সহযোগীদের সাথে যুক্ত থাকলে আপনার জ্ঞান ও আয় উভয়ই বহুগুণ বৃদ্ধি পায়।",
        f"आपका पंचम (बुद्धि व सृजन) तथा एकादश (लाभ व मित्र) भाव यह तय करता है कि आपके विचार किस प्रकार स्थायी समृद्धि बनेंगे। "
        f"{_h_txt(5, 'overview')} {_h_txt(11, 'overview')} "
        f"श्रेष्ठ गुरुजनों व विश्वसनीय सहयोगियों का साथ आपके ज्ञान और आय दोनों को कई गुना बढ़ाता है।",
    )

    # 8. 12-Month Strategic Action Plan & Daily Alignment
    a_title = _pick(
        lang,
        f"Chapter VIII: Strategic 12-Month Roadmap & Daily Alignment for {c_name}",
        f"অধ্যায় ৮: আগামী ১২ মাসের কৌশলগত পরিকল্পনা ও দৈনন্দিন চর্চা — {c_name}",
        f"अध्याय ८: आगामी १२ माह की रणनीतिक कार्ययोजना एवं दैनिक साधना — {c_name}",
    )
    a_body = _pick(
        lang,
        f"Synthesizing your {asc_name} Ascendant, {md_lord}-{ad_lord} Dasha, and Gochar Score ({g_score}/100): "
        f"prioritize structured mornings, honor commitments made during auspicious planetary hours, and keep your remedies consistent rather than sporadic. "
        f"Your chart rewards steady, ethical compounding over impulsive shortcuts.",
        f"আপনার {asc_name} লগ্ন, {md_lord}-{ad_lord} দশা এবং গোচর স্কোর ({g_score}/১০০) সমন্বয় করে বলা যায়: "
        f"প্রতিদিন সকালে নিয়মিত রুটিন মেনে চলুন, শুভ সময়ে বড় সিদ্ধান্ত নিন এবং হঠাৎ বড় পরিবর্তনের চেয়ে ধারাবাহিক সৎ প্রচেষ্টাকে প্রাধান্য দিন।",
        f"आपकी {asc_name} लग्न, {md_lord}-{ad_lord} दशा और गोचर स्कोर ({g_score}/100) का समन्वित मार्गदर्शन यह है कि "
        f"प्रातःकालीन दिनचर्या को अनुशासित रखें, शुभ समय में निर्णय लें और तात्कालिक शॉर्टकट के बजाय निरंतर धैर्यपूर्ण प्रयास पर विश्वास रखें।",
    )

    return [
        {"title": p_title, "body": p_body.strip()},
        {"title": c_title, "body": c_body.strip()},
        {"title": r_title, "body": r_body.strip()},
        {"title": h_title, "body": h_body.strip()},
        {"title": k_title, "body": k_body.strip()},
        {"title": s_title, "body": s_body.strip()},
        {"title": e_title, "body": e_body.strip()},
        {"title": a_title, "body": a_body.strip()},
    ]


_PLANET_DASHA_THEMES: dict[str, tuple[str, str, str]] = {
    "Sun": (
        "authority, vitality, leadership recognition, fatherly blessings, and career elevation.",
        "আত্মসম্মান, নেতৃত্ব, প্রশাসনিক সাফল্য, পিতৃ-আশীর্বাদ এবং কর্মক্ষেত্রে উচ্চতর স্বীকৃতি।",
        "नेतृत्व क्षमता, राजसम्मान, आत्मविश्वास, पिता का आशीर्वाद और करियर में उन्नति।",
    ),
    "Moon": (
        "emotional intuition, domestic harmony, maternal grace, public popularity, and creative flow.",
        "মানসিক প্রশান্তি, গৃহসুখ, মাতৃ-আশীর্বাদ, জনসংযোগ এবং সৃজনশীল প্রবাহ।",
        "मानसिक शांति, पारिवारिक सुख, मातृ कृपा, लोकप्रियता और रचनात्मक प्रवाह।",
    ),
    "Mars": (
        "courageous initiative, real-estate and technical mastery, decisive breakthroughs, and protective energy.",
        "সাহসী উদ্যোগ, ভূমি ও কারিগরি দক্ষতা, দ্রুত সিদ্ধান্ত এবং কর্মশক্তি বৃদ্ধি।",
        "साहसी पहल, भूमि-भवन व तकनीकी दक्षता, निर्णायक सफलता और ऊर्जा वृद्धि।",
    ),
    "Mercury": (
        "intellect, analytical commerce, eloquence, writing, finance, and strategic adaptability.",
        "তীক্ষ্ণ বুদ্ধি, ব্যবসা-বাণিজ্য, বাগ্মিতা, হিসাবশাস্ত্র এবং কৌশলগত দক্ষতা।",
        "तीव्र बुद्धि, व्यापारिक कौशल, वाक्पटुता, वित्त और रणनीतिक अनुकूलन।",
    ),
    "Jupiter": (
        "dharmic wisdom, wealth expansion, mentorship, family auspiciousness, and protective grace.",
        "ধর্মীয় প্রজ্ঞা, অর্থনৈতিক সমৃদ্ধি, গুরুকৃপা, সন্তান ও পারিবারিক শুভত্ব।",
        "धार्मिक प्रज्ञा, धन-समृद्धि, गुरु कृपा, संतान सुख और सौभाग्य वृद्धि।",
    ),
    "Venus": (
        "refinement, marital harmony, artistic brilliance, comforts, luxury, and diplomatic success.",
        "দাম্পত্য মাধুর্য, শিল্পকলা, ভোগ-বিলাস, সৌন্দর্য এবং কূটনৈতিক সাফল্য।",
        "दांपत्य मधुरता, कलात्मक प्रतिभा, सुख-सुविधाएं और कूटनीतिक सफलता।",
    ),
    "Saturn": (
        "karmic discipline, endurance, structural authority, long-term assets, and mature wisdom.",
        "কর্মশৃঙ্খলা, ধৈর্য, স্থায়ী সম্পদ, প্রবীণ প্রজ্ঞা এবং দীর্ঘমেয়াদী প্রতিষ্ঠা।",
        "कर्म-अनुशासन, धैर्य, स्थायी संपत्ति, परिपक्व प्रज्ञा और दीर्घकालिक प्रतिष्ठा।",
    ),
    "Rahu": (
        "unconventional ambition, foreign connections, technological leaps, and sudden breakthroughs.",
        "অপ্রচলিত উচ্চাকাঙ্ক্ষা, বিদেশ সংযোগ, আধুনিক প্রযুক্তি এবং আকস্মিক সাফল্য।",
        "नवीन महत्वाकांक्षा, विदेश संबंध, आधुनिक तकनीक और आकस्मिक उत्थान।",
    ),
    "Ketu": (
        "spiritual detachment, intuitive mastery, research depth, and karmic purification.",
        "আধ্যাত্মিক অন্বেষণ, গভীর গবেষণা, অন্তর্দৃষ্টি এবং পূর্বকর্মের পরিশোধন।",
        "आध्यात्मिक वैराग्य, गहन शोध, अंतर्ज्ञान और पूर्वकर्म शुद्धि।",
    ),
}


def build_mahadasha_story(lord: str, yrs: Any, start_dt: str, end_dt: str, is_current: bool, lang: str) -> str:
    """Return a concise trilingual narrative explaining a Mahadasha's life themes."""
    theme = _PLANET_DASHA_THEMES.get(lord, _PLANET_DASHA_THEMES["Jupiter"])
    theme_txt = _pick(lang, theme[0], theme[1], theme[2])
    if is_current:
        return _pick(
            lang,
            f"ACTIVE CHAPTER ({start_dt} to {end_dt}, {yrs} Years): {lord} Mahadasha activates {theme_txt} Focus on steady discipline and aligned action.",
            f"বর্তমান সক্রিয় অধ্যায় ({start_dt} থেকে {end_dt}, {yrs} বর্ষ): {lord} মহাদশায় জাগ্রত হয় {theme_txt} নিয়মিত নিষ্ঠা ও সঠিক কর্মপরিকল্পনায় এই সময় অত্যন্ত ফলপ্রসূ হবে।",
            f"वर्तमान सक्रिय चरण ({start_dt} से {end_dt}, {yrs} वर्ष): {lord} महादशा में सक्रिय होता है {theme_txt} अनुशासन व सही प्रयास से यह काल अत्यंत शुभ सिद्ध होगा।",
        )
    return _pick(
        lang,
        f"Period Window ({start_dt} to {end_dt}, {yrs} Years): {lord} Mahadasha emphasizes {theme_txt}",
        f"সময়সীমা ({start_dt} থেকে {end_dt}, {yrs} বর্ষ): {lord} মহাদশার মূল প্রভাব — {theme_txt}",
        f"समयावधि ({start_dt} से {end_dt}, {yrs} वर्ष): {lord} महादशा का मुख्य प्रभाव — {theme_txt}",
    )


_PLANET_LIFE_ROLES: dict[str, tuple[tuple[str, str, str], tuple[str, str, str]]] = {
    "Sun": (
        ("The Royal Light Within — Soul, Authority & Calling", "অন্তরের সূর্যতেজ — আত্মবিশ্বাস, সম্মান ও কর্মদিশা", "आंतरिक सूर्य तेज — आत्मविश्वास, सम्मान एवं नेतृत्व"),
        (
            "governs your core sense of purpose, self-respect, vitality, and how authority figures or government institutions respond to you.",
            "আপনার জীবনের মূল উদ্দেশ্য, আত্মসম্মান, প্রাণশক্তি এবং পিতা বা উচ্চপদস্থ কর্তৃপক্ষের সহযোগিতা নিয়ন্ত্রণ করে।",
            "आपके आत्मविश्वास, सम्मान, जीवन शक्ति और पिता एवं उच्चाधिकारियों के सहयोग का संचालन करता है।",
        ),
    ),
    "Moon": (
        ("The Tidal Mind — Emotion, Intuition & Sanctuary", "মনের চন্দ্রতরঙ্গ — আবেগ, অন্তর্দৃষ্টি ও পারিবারিক শান্তি", "मन का चंद्रमा — भावनाएँ, अंतर्ज्ञान एवं पारिवारिक सुख"),
        (
            "reflects how you process feelings, bond with your mother and domestic world, seek serenity, and intuitively sense unspoken moods.",
            "আপনার আবেগ, মায়ের আশীর্বাদ, মানসিক শান্তি এবং ঘরের পরিবেশের প্রতি সংবেদনশীলতা প্রতিফলিত করে।",
            "आपकी भावनात्मक संवेदनशीलता, माता का आशीर्वाद, मन की शांति और पारिवारिक जुड़ाव को दर्शाता है।",
        ),
    ),
    "Mars": (
        ("The Inner Warrior — Drive, Courage & Physical Protection", "অন্তরের যোদ্ধা — সাহস, উদ্যম ও ভূমিসুখ", "आंतरिक पराक्रम — साहस, ऊर्जा एवं भूमि सुख"),
        (
            "channels ambition into action, shapes relationships with siblings and teammates, builds real property, and defends personal boundaries.",
            "উদ্যমকে বাস্তব কাজে রূপান্তর করে, ভাই-বোনের সম্পর্ক ও স্থাবর সম্পত্তি গড়তে সাহস জোগায়।",
            "साहस को कर्म में बदलता है, भाई-बहन संबंधों व भूमि-संपत्ति निर्माण में निर्णायक ऊर्जा देता है।",
        ),
    ),
    "Mercury": (
        ("The Voice of Intellect — Strategy, Commerce & Communication", "বুদ্ধির দীপ্তি — বাগ্মিতা, বাণিজ্য ও কৌশল", "बुद्धि का प्रकाश — वाणी, व्यापार एवं विश्लेषण"),
        (
            "shapes analytical sharpness, negotiation ability, financial bookkeeping, humor, writing, and adaptability across changing circles.",
            "বিশ্লেষণী দক্ষতা, ব্যবসা-বাণিজ্যের কৌশল, বাগ্মিতা ও পরিবর্তনশীল পরিস্থিতিতে মানিয়ে নেওয়ার ক্ষমতা গড়ে তোলে।",
            "तर्कशक्ति, व्यापारिक कौशल, संवाद शैली और वित्तीय गणना की सूक्ष्म दृष्टि को आकार देता है।",
        ),
    ),
    "Jupiter": (
        ("The Sacred Teacher — Wisdom, Fortune & Moral Shield", "জীবনের গুরুপ্রজ্ঞা — ধর্ম, সৌভাগ্য ও আশীর্বাদ", "जीवन गुरु — प्रज्ञा, सौभाग्य एवं धर्म रक्षा"),
        (
            "expands optimism, mentors, progeny, philosophical ethics, and invisible grace that softens karmic storms at critical turns.",
            "জীবনে সৎ পথ, গুরুকৃপা, সন্তানসুখ এবং সংকটের মুহূর্তে অদৃশ্য সুরক্ষা-কবচ প্রদান করে।",
            "धर्मनिष्ठा, सद्गुरु कृपा, संतान सुख और कठिन मोड़ों पर दैवीय संरक्षण प्रदान करता है।",
        ),
    ),
    "Venus": (
        ("The Heart of Beauty — Affection, Prosperity & Harmony", "শুক্রের মাধুর্য — প্রেম, সমৃদ্ধি ও শিল্পরুচি", "शुक्र का माधुर्य — प्रेम, समृद्धि एवं कला"),
        (
            "governs romantic resonance, artistic taste, comforts, vehicles, financial polish, and the joy shared inside close partnerships.",
            "ভালোবাসা, দাম্পত্য সুখ, আরাম-স্বাচ্ছন্দ্য, যানবাহন ও জীবনসঙ্গীর সাথে আন্তরিক সমন্বয় পরিচালনা করে।",
            "प्रेम, वैवाहिक सामंजस्य, सुख-सुविधा, कला और जीवनसाथी के साथ आत्मीय आनंद का कारक है।",
        ),
    ),
    "Saturn": (
        ("The Master Architect — Endurance, Karma & Lasting Authority", "কর্মফলদাতা শনি — ধৈর্য, শৃঙ্খলা ও স্থায়ী ভিত্তি", "कर्मफलदाता शनि — अनुशासन, धैर्य एवं स्थायी सिद्धि"),
        (
            "tests patience early so every milestone you build—especially past mid-career—endures setbacks with unshakable structure.",
            "শুরুতে ধৈর্যের পরীক্ষা নিলেও নিয়মিত পরিশ্রমের মাধ্যমে দীর্ঘস্থায়ী প্রতিষ্ঠা ও স্থাবর সাফল্য নিশ্চিত করে।",
            "प्रारंभ में धैर्य की परीक्षा लेकर परिपक्व आयु में अडिग सफलता और स्थायी प्रतिष्ठा प्रदान करता है।",
        ),
    ),
    "Rahu": (
        ("The Horizon Seeker — Innovation, Foreign Reach & Desire", "রাহুর দিগন্ত — উদ্ভাবন, বিদেশযোগ ও উচ্চাকাঙ্ক্ষা", "राहु का विस्तार — नवाचार, विदेश एवं महत्वाकांक्षा"),
        (
            "ignites unconventional hunger, cross-cultural breakthroughs, technology fluency, and rapid material leaps when paired with grounded discipline.",
            "প্রথার বাইরে গিয়ে নতুন উদ্ভাবন, বিদেশ সংযোগ ও আধুনিক প্রযুক্তিতে দ্রুত উন্নতির প্রবল তাগিদ তৈরি করে।",
            "परंपरा से हटकर नवाचार, तकनीक और विदेश या बड़े मंचों से आकस्मिक प्रगति का संकेत देता है।",
        ),
    ),
    "Ketu": (
        ("The Mystic Compass — Past Mastery, Insight & Liberation", "কেতুর অন্তর্দৃষ্টি — পূর্বজন্মের দক্ষতা ও আত্মিক মুক্তি", "केतु का वैराग्य — अंतर्ज्ञान, शोध एवं मोक्ष दृष्टि"),
        (
            "points toward effortless innate skill, spiritual intuition, deep research, and detachment from superficial applause.",
            "গূঢ় অন্তর্দৃষ্টি, জন্মগত সহজাত দক্ষতা, গবেষণা ও বাহ্যিক জাঁকজমকের ঊর্ধ্বে আত্মিক প্রশান্তি নির্দেশ করে।",
            "अंतर्ज्ञान, गहन शोध, पूर्व-संचित कौशल और दिखावे से परे आध्यात्मिक शांति की ओर मोड़ता है।",
        ),
    ),
}


def build_planetary_portraits(
    *,
    kd: dict[str, Any],
    chara_karakas: dict[str, dict[str, Any]] | None = None,
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build 9 personalized, narrative-style planetary chapters from real chart data."""
    dig_by_name = {
        str(d.get("planet", "")): d
        for d in kd.get("planetary_dignities", [])
        if isinstance(d, dict)
    }
    table_by_name = {
        str(row.get("name", "")).replace("®", "").replace("(R)", "").strip(): row
        for row in kd.get("planets_table", [])
        if isinstance(row, dict)
    }
    karaka_by_planet: dict[str, str] = {}
    for abbr, info in (chara_karakas or {}).items():
        if isinstance(info, dict) and info.get("planet"):
            karaka_by_planet[str(info["planet"])] = f"{info.get('karaka_name', abbr)} ({abbr})"

    portraits: list[dict[str, str]] = []
    for p_name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        dig = dig_by_name.get(p_name, {})
        tbl = table_by_name.get(p_name, {})
        title_tri, role_tri = _PLANET_LIFE_ROLES[p_name]

        house = dig.get("house") or 1
        sign_loc = (
            dig.get("sign_bn")
            if lang == "bn"
            else dig.get("sign_hi")
            if lang == "hi"
            else dig.get("sign")
        ) or tbl.get("sign", "")
        deg_txt = dig.get("degree_formatted") or tbl.get("longitude_formatted", "")
        dignity_loc = (
            dig.get("dignity_bn")
            if lang == "bn"
            else dig.get("dignity_hi")
            if lang == "hi"
            else dig.get("dignity")
        ) or "Balanced"
        avastha_loc = (
            dig.get("avastha_bn")
            if lang == "bn"
            else dig.get("avastha_hi")
            if lang == "hi"
            else dig.get("avastha")
        ) or "Yuva"
        nak = tbl.get("nakshatra", "")
        sub_l = tbl.get("sub_lord", "")
        is_retro = bool(dig.get("is_retrograde", False))
        is_combust = bool(dig.get("is_combust", False))
        karaka_tag = karaka_by_planet.get(p_name, "")

        mods_en = []
        mods_bn = []
        mods_hi = []
        if is_retro:
            mods_en.append("Retrograde (deeply internalized karmic review)")
            mods_bn.append("বক্রী (অভ্যন্তরীণ গভীর কর্মিক বিশ্লেষণ)")
            mods_hi.append("वक्री (अंतर्मुखी एवं पूर्वकर्म समीक्षा)")
        if is_combust:
            mods_en.append("Combust near Sun (calls for conscious conscious expression)")
            mods_bn.append("অস্তমিত (সচেতনভাবে এর গুণাবলি চর্চা প্রয়োজন)")
            mods_hi.append("अस्त (सचेत प्रयास से इसके गुण निखारें)")
        if karaka_tag:
            mods_en.append(f"Jaimini {karaka_tag}")
            mods_bn.append(f"জৈমিনি {karaka_tag}")
            mods_hi.append(f"जैमिनी {karaka_tag}")

        title = _pick(
            lang,
            f"{p_name}: {title_tri[0]}",
            f"{p_name}: {title_tri[1]}",
            f"{p_name}: {title_tri[2]}",
        )
        d9_p = next((p for p in (kd.get("d9_planets") or []) if isinstance(p, dict) and p.get("name") == p_name), {})
        d9_s_idx = int(d9_p.get("sign_num", 1) or 1)
        d9_s_name = _pick(lang, *RASHI_ARCHETYPES.get(d9_s_idx, RASHI_ARCHETYPES[1])["name"])
        d9_h_num = d9_p.get("house_num", 1)
        body = _pick(
            lang,
            f"In your horoscope, {p_name} occupies House {house} in {sign_loc} ({deg_txt}) within {nak} Nakshatra (KP Sub-Lord: {sub_l}). "
            f"Its dignity stands at {dignity_loc} and Baladi Avastha is {avastha_loc}"
            + (f" [{'; '.join(mods_en)}]" if mods_en else "")
            + f". By classical placement, {p_name} {role_tri[0]} "
            f"In the inner Navamsha (D9) mirror, {p_name} deepens through {d9_s_name} (D9 House {d9_h_num}), maturing your mature years and relationship dharma. Honoring House {house} consciously turns its energy into steady strength.",
            f"আপনার জন্মকুণ্ডলিতে {p_name} অবস্থিত হয়েছে {house}-ম ভাবে, {sign_loc} রাশিতে ({deg_txt}), {nak} নক্ষত্রে (উপ-পতি: {sub_l})। "
            f"গ্রহটির বলাবল অবস্থা '{dignity_loc}' এবং বালাদি অবস্থা '{avastha_loc}'"
            + (f" [{'; '.join(mods_bn)}]" if mods_bn else "")
            + f"। শাস্ত্র মতে {p_name} {role_tri[1]} "
            f"নবাংশ (D9) চক্রে গ্রহটি {d9_s_name} রাশির {d9_h_num}-ম ভাবে অবস্থান করে পরিণত বয়সের সাফল্য ও দাম্পত্য ধর্মকে সমৃদ্ধ করছে। এই ভাবের প্রতি সচেতন যত্ন নিলে পূর্ণ শুভ ফল প্রস্ফুটিত হয়।",
            f"आपकी कुंडली में {p_name} {house}वें भाव, {sign_loc} राशि ({deg_txt}) और {nak} नक्षत्र (उप-स्वामी: {sub_l}) में स्थित हैं। "
            f"इनकी स्थिति '{dignity_loc}' और अवस्था '{avastha_loc}'"
            + (f" [{'; '.join(mods_hi)}]" if mods_hi else "")
            + f" है। शास्त्रीय नियम से {p_name} {role_tri[2]} "
            f"आंतरिक नवमांश (D9) कुंडली में यह {d9_s_name} राशि के {d9_h_num}वें भाव को सक्रिय कर परिपक्व आयु व जीवन दिशा को पुष्ट करता है। इस भाव के शुभ कर्म अपनाने से स्थायी लाभ मिलता है।",
        )
        portraits.append({"planet": p_name, "title": title, "body": body})
    return portraits


def build_domain_deep_narratives(
    *,
    kd: dict[str, Any],
    gochar: dict[str, Any] | None = None,
    jaimini_d: dict[str, Any] | None = None,
    ashtakavarga: dict[str, Any] | None = None,
    c_name: str = "Native",
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build 6 story-driven domain deep-dive narratives (replacing generic filler)."""
    topics = kd.get("topic_reports") or []
    sav = (ashtakavarga or {}).get("sarvashtakavarga") or [28] * 12
    strongest_h = sav.index(max(sav)) + 1 if sav else 10
    weakest_h = sav.index(min(sav)) + 1 if sav else 8
    sl = (jaimini_d or {}).get("special_lagnas") or {}
    al_sign = ((sl.get("arudha_lagna") or {}).get("sign_name")) or "Capricorn"
    ul_sign = ((sl.get("upapada_lagna") or {}).get("sign_name")) or "Pisces"
    kl_sign = ((sl.get("karakamsha") or {}).get("sign_name")) or "Aries"
    sade_lbl = ((gochar or {}).get("saturn_status") or {}).get(
        "label_bn" if lang == "bn" else "label_hi" if lang == "hi" else "label_en", ""
    )
    active_yogas = [
        str(y.get("name", ""))
        for y in kd.get("yogas_status", [])
        if isinstance(y, dict) and y.get("is_present") and y.get("auspicious")
    ]
    yogas_str = ", ".join(active_yogas[:4]) or _pick(lang, "Balanced House Lords", "সুষম ভাবপতি সমন্বয়", "संतुलित भाव स्वामी")

    chapters: list[dict[str, str]] = []
    for t in topics:
        if not isinstance(t, dict):
            continue
        hl_txt = " ".join(f"• {h}" for h in t.get("highlights", [])[:3])
        wo_txt = " ".join(f"• {w}" for w in t.get("watchouts", [])[:2])
        chapters.append({
            "title": f"{t.get('title', '')} ({t.get('strength_score', 70)}/100 — {t.get('strength_label', '')})",
            "subtitle": str(t.get("subtitle", "")),
            "body": _pick(
                lang,
                f"{t.get('summary', '')} Active window: {t.get('timing_window', '')}. Key chart highlights: {hl_txt} Cautions to honor: {wo_txt} Guiding remedy focus: {t.get('remedy_note', '')}",
                f"{t.get('summary', '')} সক্রিয় সময়কাল: {t.get('timing_window', '')}। মূল বৈশিষ্ট্য: {hl_txt} সতর্কতা: {wo_txt} সহায়ক প্রতিকার: {t.get('remedy_note', '')}",
                f"{t.get('summary', '')} सक्रिय समयावधि: {t.get('timing_window', '')}। मुख्य संकेत: {hl_txt} सावधानियाँ: {wo_txt} सहायक उपाय: {t.get('remedy_note', '')}",
            ).strip(),
        })

    # Add two grand synthesis narrative chapters uniting Arudha/Karakamsha, SAV & Sade Sati
    chapters.append({
        "title": _pick(
            lang,
            f"Jaimini Soul Arc, Public Aura ({al_sign}) & Upapada Bond ({ul_sign})",
            f"জৈমিনি আত্মিক প্রবাহ, আরূঢ় লগ্ন ({al_sign}) ও উপপদ বন্ধন ({ul_sign})",
            f"जैमिनी आत्म-मार्ग, आरूढ़ लग्न ({al_sign}) एवं उपपद संबंध ({ul_sign})",
        ),
        "subtitle": _pick(
            lang,
            f"Karakamsha {kl_sign} & Verified Auspicious Yogas ({yogas_str})",
            f"কারকাংশ {kl_sign} ও যাচাইকৃত শুভ যোগ ({yogas_str})",
            f"कारकांश {kl_sign} व प्रमाणित शुभ योग ({yogas_str})",
        ),
        "body": _pick(
            lang,
            f"For {c_name}, Jaimini Arudha Lagna in {al_sign} reveals how society mirrors your achievements, while Karakamsha in {kl_sign} uncovers the silent skillset your soul carries naturally. "
            f"Meanwhile Upapada Lagna ({ul_sign}) deepens the longevity and nourishment of marriage ties. Combined with active yogas ({yogas_str}), consistent integrity turns visibility into lasting trust.",
            f"{c_name}-এর জন্য জৈমিনি আরূঢ় লগ্ন ({al_sign}) সমাজে আপনার ভাবমূর্তি ও স্বীকৃতির পথ দেখায় এবং কারকাংশ ({kl_sign}) জন্মগত সহজাত প্রতিভা প্রকাশ করে। "
            f"উপপদ লগ্ন ({ul_sign}) দাম্পত্যের স্থায়িত্ব নির্দেশ করে। সক্রিয় যোগসমূহ ({yogas_str})-এর সাথে সততা যুক্ত হলে দীর্ঘস্থায়ী সম্মান অর্জন নিশ্চিত হয়।",
            f"{c_name} के लिए जैमिनी आरूढ़ लग्न ({al_sign}) समाज में आपकी छवि व प्रतिष्ठा को दर्शाता है, जबकि कारकांश ({kl_sign}) जन्मजात कौशल व आध्यात्मिक झुकाव प्रकट करता है। "
            f"उपपद लग्न ({ul_sign}) वैवाहिक स्थायित्व को मजबूत करता है और सक्रिय योग ({yogas_str}) जीवन में सम्मान देते हैं।",
        ),
    })
    chapters.append({
        "title": _pick(
            lang,
            f"Ashtakavarga Peaks (House {strongest_h}), Caution Zone (House {weakest_h}) & Saturn Cycle",
            f"অষ্টকবর্গ শীর্ষবল (ভাব {strongest_h}), সতর্ক ক্ষেত্র (ভাব {weakest_h}) ও শনি চক্র",
            f"अष्टकवर्ग सर्वोच्च बल (भाव {strongest_h}), सावधानी क्षेत्र (भाव {weakest_h}) एवं शनि चक्र",
        ),
        "subtitle": _pick(
            lang,
            f"337-Bindu Resource Allocation & Live Shani Status: {sade_lbl or 'Balanced'}",
            f"৩৩৭-বিন্দু শক্তি বণ্টন ও বর্তমান শনির অবস্থান: {sade_lbl or 'ভারসাম্যপূর্ণ'}",
            f"337-बिंदु शक्ति वितरण एवं वर्तमान शनि स्थिति: {sade_lbl or 'संतुलित'}",
        ),
        "body": _pick(
            lang,
            f"Your 337-point Sarvashtakavarga concentrates peak resilience in House {strongest_h} ({max(sav)} bindus)—whenever planets cross this sign, bold initiatives yield reliable returns. "
            f"Conversely, House {weakest_h} holds {min(sav)} bindus, asking for measured patience and conservative margins during heavy transits. Overlaying current Saturn status ({sade_lbl or 'Active Transit'}), steady routines convert pressure into mastery.",
            f"আপনার ৩৩৭-বিন্দু সর্বাষ্টকবর্গে সর্বাধিক শক্তি কেন্দ্রীভূত হয়েছে {strongest_h}-ম ভাবে ({max(sav)} বিন্দু)—এই স্থানে গ্রহ গোচরকালে নতুন উদ্যোগে চমৎকার ফল মেলে। "
            f"অন্যদিকে {weakest_h}-ম ভাবে {min(sav)} বিন্দু থাকায় সেখানে ধৈর্য ও বাড়তি সতর্কতা রাখা বুদ্ধিমানের কাজ। বর্তমান শনি অবস্থান ({sade_lbl or 'সক্রিয়'}) অনুযায়ী নিয়মিত শৃঙ্খলা সাফল্য এনে দেবে।",
            f"आपके 337-बिंदु सर्वाष्टकवर्ग में सर्वाधिक बल {strongest_h}वें भाव ({max(sav)} बिंदु) में केंद्रित है—यहाँ गोचर के समय प्रयास करने पर श्रेष्ठ परिणाम मिलते हैं। "
            f"वहीं {weakest_h}वें भाव में {min(sav)} बिंदु होने से वहाँ धैर्य व संतुलन आवश्यक है। वर्तमान शनि स्थिति ({sade_lbl or 'सक्रिय'}) में नियमित अनुशासन सफलता दिलाएगा।",
        ),
    })
    return chapters


def build_9_dasha_detailed_narratives(
    *,
    kd: dict[str, Any],
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build 9 individualized Mahadasha life-epoch narratives from real chart data."""
    dig_by_name = {
        str(d.get("planet", "")): d
        for d in kd.get("planetary_dignities", [])
        if isinstance(d, dict)
    }
    dashas = kd.get("dashas_grid") or []
    chapters: list[dict[str, str]] = []
    for d in dashas[:9]:
        if not isinstance(d, dict):
            continue
        lord = str(d.get("lord", "Jupiter"))
        yrs = d.get("years", 10)
        s_dt = str(d.get("start_date", ""))
        e_dt = str(d.get("end_date", ""))
        is_cur = bool(d.get("is_current", False))
        dig = dig_by_name.get(lord, {})
        h_num = dig.get("house", 1)
        sign_loc = (
            dig.get("sign_bn")
            if lang == "bn"
            else dig.get("sign_hi")
            if lang == "hi"
            else dig.get("sign")
        ) or ""
        dignity_loc = (
            dig.get("dignity_bn")
            if lang == "bn"
            else dig.get("dignity_hi")
            if lang == "hi"
            else dig.get("dignity")
        ) or "Balanced"

        theme = _PLANET_DASHA_THEMES.get(lord, _PLANET_DASHA_THEMES["Jupiter"])
        theme_txt = _pick(lang, theme[0], theme[1], theme[2])

        antars = [str(a.get("lord", "")) for a in (d.get("antardashas") or [])[:9] if isinstance(a, dict)]
        ant_str = " → ".join(antars) if antars else lord
        cur_badge = _pick(lang, " [ACTIVE NOW]", " [বর্তমান চলমান]", " [वर्तमान सक्रिय]") if is_cur else ""

        chapters.append({
            "lord": lord,
            "is_current": str(is_cur),
            "title": _pick(
                lang,
                f"{lord} Mahadasha ({yrs} Years: {s_dt} to {e_dt}){cur_badge}",
                f"{lord} মহাদশা ({yrs} বর্ষ: {s_dt} – {e_dt}){cur_badge}",
                f"{lord} महादशा ({yrs} वर्ष: {s_dt} से {e_dt}){cur_badge}",
            ),
            "body": _pick(
                lang,
                f"During {lord} Mahadasha, natal {lord} seated in House {h_num} ({sign_loc}, dignity: {dignity_loc}) takes center stage across your ambitions, relationships, and finances. "
                f"Core karmic focus centers on {theme_txt} Its nine Antardasha sub-chapters unfold cleanly along: {ant_str}. "
                f"Plan milestones consciously when benefic sub-lords align with House {h_num} and maintain steady discipline through testing sub-periods.",
                f"{lord} মহাদশায় আপনার জন্মকুণ্ডলির {h_num}-ম ভাবে ({sign_loc}, অবস্থা: {dignity_loc}) অবস্থিত {lord} গ্রহের প্রভাব জীবনে মুখ্য হয়ে ওঠে। "
                f"এই সময়ে মূল কর্মফল কেন্দ্রিত হয় {theme_txt} এর ৯টি অন্তর্দশা পরপর আবর্তিত হয়: {ant_str}। "
                f"{h_num}-ম ভাবের শুভ সমন্বয়ের সময় বড় উদ্যোগ নিন এবং ধৈর্যশীল পরিকল্পনায় স্থায়ী ফল নিশ্চিত করুন।",
                f"{lord} महादशा में आपकी कुंडली के {h_num}वें भाव ({sign_loc}, स्थिति: {dignity_loc}) में स्थित {lord} जीवन के मुख्य विषयों को संचालित करते हैं। "
                f"इस युग में प्रमुख विषय रहता है {theme_txt} इसकी नौ अंतर्दशाएँ इस क्रम में चलती हैं: {ant_str}। "
                f"शुभ अंतर्दशाओं में महत्वपूर्ण निर्णय लें और संयम व नियम के साथ इस अवधि को सफल बनाएं।",
            ),
        })
    return chapters


def build_12_bhava_deep_stories(
    *,
    kd: dict[str, Any],
    ashtakavarga: dict[str, Any] | None = None,
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build 12 House narrative dossiers uniting Bhava predictions and 337-bindu SAV."""
    d1_asc_sign = int(kd.get("d1_asc_sign", 1) or 1)
    hp_by_num = {
        int(h.get("house_number", 0)): h
        for h in kd.get("house_predictions", [])
        if isinstance(h, dict) and h.get("house_number")
    }
    occ_by_h: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for pl in kd.get("d1_planets", []):
        if isinstance(pl, dict) and pl.get("name") not in ("Asc", "", None):
            hn = int(pl.get("house_num", 1) or 1)
            occ_by_h.setdefault(hn, []).append(str(pl["name"]))
    sav_raw = (ashtakavarga or {}).get("sarvashtakavarga") or [28] * 12

    stories: list[dict[str, str]] = []
    for h_num in range(1, 13):
        hp = hp_by_num.get(h_num, {})
        sign_idx = (d1_asc_sign - 1 + (h_num - 1)) % 12
        sav_pts = sav_raw[sign_idx] if len(sav_raw) == 12 else 28
        h_name = (
            hp.get("house_name_bn")
            if lang == "bn"
            else hp.get("house_name_hi")
            if lang == "hi"
            else hp.get("house_name")
        ) or f"House {h_num}"
        sign_n = (
            hp.get("sign_bn")
            if lang == "bn"
            else hp.get("sign_hi")
            if lang == "hi"
            else hp.get("sign")
        ) or _pick(lang, *RASHI_ARCHETYPES[((d1_asc_sign - 1 + (h_num - 1)) % 12) + 1]["name"])
        lord_en = {
            1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
            7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
        }[((d1_asc_sign - 1 + (h_num - 1)) % 12) + 1]
        lord_n = hp.get("lord_bn" if lang == "bn" else "lord_hi" if lang == "hi" else "lord") or lord_en
        ov = hp.get("overview_bn" if lang == "bn" else "overview_hi" if lang == "hi" else "overview_en") or hp.get("overview", "")
        cw = hp.get("career_wealth_effect_bn" if lang == "bn" else "career_wealth_effect_hi" if lang == "hi" else "career_wealth_effect_en") or ""
        rf = hp.get("relationship_family_effect_bn" if lang == "bn" else "relationship_family_effect_hi" if lang == "hi" else "relationship_family_effect_en") or ""
        occ = ", ".join(_pick(lang, *PLANET_NAMES[p]) for p in occ_by_h.get(h_num, []) if p in PLANET_NAMES) or _pick(lang, "Aspect & Lord Ruled (Unoccupied)", "দৃষ্টি ও ভাবপতি প্রভাবিত (শূন্য ভাব)", "दृष्टि व भावेश संचालित")
        sav_note = (
            _pick(lang, f"Exceptional SAV Strength ({sav_pts} bindus >= 30)", f"অত্যন্ত শক্তিশালী অষ্টকবর্গ ({sav_pts} বিন্দু)", f"अत्यंत प्रबल अष्टकवर्ग ({sav_pts} बिंदु)")
            if sav_pts >= 30
            else _pick(lang, f"Healthy Balanced SAV ({sav_pts} bindus)", f"সুষম অষ্টকবর্গ ({sav_pts} বিন্দু)", f"संतुलित अष्टकवर्ग ({sav_pts} बिंदु)")
            if sav_pts >= 25
            else _pick(lang, f"Conservative SAV Margin ({sav_pts} bindus — steady effort shines)", f"পরিমিত অষ্টকবর্গ ({sav_pts} বিন্দু — ধৈর্যে সাফল্য)", f"संतुलित सावधानी ({sav_pts} बिंदु — प्रयास से लाभ)")
        )

        stories.append({
            "house_num": str(h_num),
            "title": _pick(
                lang,
                f"House {h_num}: {h_name} ({sign_n} • Lord: {lord_n})",
                f"ভাব {h_num}: {h_name} ({sign_n} • ভাবপতি: {lord_n})",
                f"भाव {h_num}: {h_name} ({sign_n} • भावेश: {lord_n})",
            ),
            "subtitle": _pick(
                lang,
                f"Occupants: {occ} | {sav_note}",
                f"অবস্থিত গ্রহ: {occ} | {sav_note}",
                f"स्थित ग्रह: {occ} | {sav_note}",
            ),
            "body": f"{ov} {cw} {rf}".strip(),
        })
    return stories


def build_5_year_transit_and_sade_sati_story(
    *,
    kd: dict[str, Any],
    gochar: dict[str, Any] | None = None,
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build narrative portraits for Sade Sati, BNN 6-planet transits & 5-year planning."""
    blocks: list[dict[str, str]] = []
    if not gochar:
        return blocks

    sat_st = gochar.get("saturn_status") or {}
    sat_lbl = sat_st.get("label_bn" if lang == "bn" else "label_hi" if lang == "hi" else "label_en", "")
    sat_desc = sat_st.get("description_bn" if lang == "bn" else "description_hi" if lang == "hi" else "description_en", "")
    g_score = gochar.get("overall_score", 65)
    g_sum = gochar.get("summary_bn" if lang == "bn" else "summary_hi" if lang == "hi" else "summary_en", "")

    blocks.append({
        "title": _pick(
            lang,
            f"Live Shani Sade Sati & Planetary Climate (Gochar Index: {g_score}/100)",
            f"শনি সাড়ে সাতি ও বর্তমান গ্রহ-গোচর প্রবাহ (স্কোর: {g_score}/১০০)",
            f"शनि साढ़ेसाती एवं वर्तमान गोचर प्रभाव (स्कोर: {g_score}/100)",
        ),
        "body": _pick(
            lang,
            f"Saturn Status from your Natal Moon Sign: {sat_lbl}. {sat_desc} Overall transit alignment reads: {g_sum}",
            f"আপনার জন্মচন্দ্র রাশি অনুযায়ী শনির অবস্থান: {sat_lbl}। {sat_desc} সামগ্রিক গোচর বিশ্লেষণ: {g_sum}",
            f"आपकी जन्म चंद्र राशि से शनि की स्थिति: {sat_lbl}। {sat_desc} समग्र गोचर सार: {g_sum}",
        ),
    })

    lo = gochar.get("lagna_overlays") or []
    lo_items = lo.get("all_overlays", []) if isinstance(lo, dict) else (lo if isinstance(lo, list) else [])
    strong_ovs = [
        o for o in lo_items
        if isinstance(o, dict) and o.get("strength") in ("strong", "moderate")
    ]
    if strong_ovs:
        lines = [
            f"• {o.get('transit_planet')} → Natal {o.get('natal_planet')} [{o.get('relation_label') or o.get('relation')}]: {o.get('effect')}"
            for o in strong_ovs[:12]
        ]
        blocks.append({
            "title": _pick(
                lang,
                "Bhrigu Nandi Nadi (BNN) 6-Planet Natal Activation Overlays",
                "ভৃগু নন্দী নাড়ী (BNN) ৬-গ্রহ জন্মকুণ্ডলি সংযোগ",
                "भृगु नंदी नाड़ी (BNN) ६-ग्रह जन्म-कुंडली गोचर प्रभाव",
            ),
            "body": "\n".join(lines),
        })

    ev_tr = (lo.get("event_triggers") if isinstance(lo, dict) else None) or gochar.get("event_triggers") or []
    if ev_tr:
        ev_lines = [
            f"• {ev.get('event')} ({ev.get('trigger')}): {ev.get('description')}"
            for ev in ev_tr[:10]
            if isinstance(ev, dict)
        ]
        blocks.append({
            "title": _pick(
                lang,
                "Active Event Windows — Marriage, Career, Property & Health Signals",
                "সক্রিয় ইভেন্ট সংকেত — বিবাহ, কর্মজীবন, সম্পত্তি ও স্বাস্থ্য",
                "सक्रिय घटना संकेत — विवाह, करियर, संपत्ति एवं स्वास्थ्य",
            ),
            "body": "\n".join(ev_lines),
        })

    dashas = [d for d in (kd.get("dashas_grid") or []) if isinstance(d, dict) and d.get("is_current")]
    cur_md = dashas[0] if dashas else {}
    cur_antars = [a for a in (cur_md.get("antardashas") or []) if isinstance(a, dict)]
    upcoming = [
        f"{a.get('lord')} ({a.get('start_date')} – {a.get('end_date')})"
        for a in cur_antars
        if a.get("is_current") or str(a.get("end_date", "")) >= "2026"
    ][:5]
    blocks.append({
        "title": _pick(
            lang,
            "Strategic Multi-Year Dasha & Transit Timing Window",
            "আসন্ন বহু-বর্ষীয় দশা ও গোচর সময়-নির্দেশিকা",
            "आगामी बहु-वर्षीय दशा एवं गोचर समय-सारणी",
        ),
        "body": _pick(
            lang,
            f"Within your active {cur_md.get('lord', '')} Mahadasha cycle, pivotal Antardasha phases unfold across: {'; '.join(upcoming) or 'Current Sub-Period'}. "
            f"Synchronize career transitions, property registrations, and savings commitments with high-SAV transit months while reserving extra patience during Sade Sati or Nodal conjunct passages.",
            f"আপনার চলমান {cur_md.get('lord', '')} মহাদশার মধ্যে গুরুত্বপূর্ণ অন্তর্দশা পর্যায়গুলি আবর্তিত হচ্ছে: {'; '.join(upcoming) or 'বর্তমান অন্তর্দশা'}। "
            f"উচ্চ অষ্টকবর্গ-বিন্দু যুক্ত মাসে বড় সিদ্ধান্ত নিন এবং শনি-রাহু গোচরকালে ধৈর্য ও নৈতিক শৃঙ্খলা বজায় রাখুন।",
            f"आपकी सक्रिय {cur_md.get('lord', '')} महादशा के भीतर प्रमुख अंतर्दशा चरण इस प्रकार हैं: {'; '.join(upcoming) or 'वर्तमान अंतर्दशा'}। "
            f"उच्च अष्टकवर्ग बिंदु वाले माह में बड़े निर्णय लें और शनि व राहु के संवेदनशील गोचर में धैर्य व अनुशासन बनाए रखें।",
        ),
    })
    return blocks


def build_lal_kitab_and_nakshatra_story(
    *,
    kd: dict[str, Any],
    lang: str = "en",
) -> dict[str, Any]:
    """Compute real Lal Kitab 1952 summary + format Client Nakshatra Techniques cleanly."""
    houses: dict[str, int] = {}
    for pl in kd.get("d1_planets", []):
        if isinstance(pl, dict):
            n = str(pl.get("name", "")).lower()
            if n in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"):
                houses[n] = int(pl.get("house_num", 1) or 1)

    lk_res: dict[str, Any] = {}
    if len(houses) == 9:
        try:
            from app.services.astrology.lal_kitab_engine import analyse, chart_kinds, debts

            lk_res = {
                "kinds": chart_kinds(houses, lang),
                "debts": debts(houses, lang),
                "analysis": analyse(houses, lang, natal=True, with_top_remedies=True),
            }
        except Exception:
            lk_res = {}

    nak_tech = kd.get("client_nakshatra_techniques") or {}
    return {"lal_kitab": lk_res, "nakshatra_techniques": nak_tech}


_VIM_ORDER = ("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury")
_VIM_YEARS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17,
}


def _parse_dmy(date_str: str) -> Any:
    from datetime import datetime
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except Exception:
            continue
    return None


def build_pratyantardasha_roadmap(
    *,
    kd: dict[str, Any],
    lang: str = "en",
) -> list[dict[str, str]]:
    """Compute & narrate Pratyantardasha windows around current & next 2 Mahadashas."""
    from datetime import datetime, timedelta

    dashas = kd.get("dashas_grid") or []
    cur_idx = next((i for i, d in enumerate(dashas) if isinstance(d, dict) and d.get("is_current")), 0)
    target_dashas = [d for d in dashas[cur_idx : cur_idx + 4] if isinstance(d, dict)]
    now = datetime.now()
    out: list[dict[str, str]] = []

    for d in target_dashas:
        md_l = str(d.get("lord", ""))
        for ad in (d.get("antardashas") or []):
            if not isinstance(ad, dict):
                continue
            ad_l = str(ad.get("lord", ""))
            pds = ad.get("pratyantardashas") or []
            if not pds:
                # Compute authentic Vimshottari proportional Pratyantardashas on the fly
                s_dt = _parse_dmy(str(ad.get("start_date", "")))
                e_dt = _parse_dmy(str(ad.get("end_date", "")))
                if s_dt and e_dt and e_dt > s_dt and ad_l in _VIM_YEARS:
                    span_days = (e_dt - s_dt).total_seconds() / 86400.0
                    start_i = _VIM_ORDER.index(ad_l)
                    cur_s = s_dt
                    computed_pds = []
                    for k in range(9):
                        pd_l = _VIM_ORDER[(start_i + k) % 9]
                        pd_e = e_dt if k == 8 else cur_s + timedelta(days=span_days * (_VIM_YEARS[pd_l] / 120.0))
                        computed_pds.append({
                            "lord": pd_l,
                            "start_date": cur_s.strftime("%d-%m-%Y"),
                            "end_date": pd_e.strftime("%d-%m-%Y"),
                            "is_current": cur_s <= now < pd_e,
                        })
                        cur_s = pd_e
                    pds = computed_pds

            if not pds:
                continue
            lines = []
            for pd_item in pds:
                if not isinstance(pd_item, dict):
                    continue
                pl = str(pd_item.get("lord", ""))
                th = _PLANET_DASHA_THEMES.get(pl, _PLANET_DASHA_THEMES["Jupiter"])
                th_txt = _pick(lang, *th)
                tag = _pick(lang, " [ACTIVE NOW]", " [বর্তমান চলমান]", " [वर्तमान सक्रिय]") if pd_item.get("is_current") else ""
                lines.append(f"• {md_l}-{ad_l}-{pl}{tag} ({pd_item.get('start_date', '')} – {pd_item.get('end_date', '')}): {th_txt}")
            if lines:
                out.append({
                    "title": _pick(
                        lang,
                        f"{md_l} / {ad_l} Pratyantardasha Micro-Timeline ({ad.get('start_date', '')} – {ad.get('end_date', '')})",
                        f"{md_l} / {ad_l} প্রত্যন্তর্দশা সূক্ষ্ম সময়সূচি ({ad.get('start_date', '')} – {ad.get('end_date', '')})",
                        f"{md_l} / {ad_l} प्रत्यंतर्दशा सूक्ष्म समय-सारणी ({ad.get('start_date', '')} – {ad.get('end_date', '')})",
                    ),
                    "body": "\n".join(lines),
                })
    return out


_NAK_NAMES_LIST = (
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
    "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
)

_TARA_NAMES: tuple[tuple[str, str, str], ...] = (
    ("Janma Tara (Birth Star — Mind & Self)", "জন্ম তারা (আত্মপরিচয় ও সংযম)", "जन्म तारा (स्वयं एवं संयम)"),
    ("Sampat Tara (Wealth, Prosperity & Gain)", "সম্পদ তারা (ধন, সমৃদ্ধি ও লাভ)", "सम्पत् तारा (धन, वैभव एवं लाभ)"),
    ("Vipat Tara (Caution, Obstacles & Restraint)", "বিপৎ তারা (বাধা ও সতর্কতার দিন)", "विपत् तारा (बाधा व सावधानी दिवस)"),
    ("Kshema Tara (Wellness, Safety & Ease)", "ক্ষেম তারা (স্বাস্থ্য, নিরাপত্তা ও শান্তি)", "क्षेम तारा (स्वास्थ्य, सुरक्षा व शांति)"),
    ("Pratyari Tara (Friction & Patience Test)", "প্রত্যরি তারা (মতভেদ এড়িয়ে ধৈর্য)", "प्रत्यरि तारा (विरोध व धैर्य परीक्षा)"),
    ("Sadhana Tara (Achievement, Study & Success)", "সাধন তারা (সিদ্ধি, বিদ্যা ও কর্মসাফল্য)", "साधन तारा (सिद्धि, कार्य व सफलता)"),
    ("Naidhana / Vadha Tara (Pause Major Risks)", "বধ তারা (বড় ঝুঁকি ও চুক্তি বর্জন)", "निधन / वध तारा (बड़े जोखिम टालें)"),
    ("Mitra Tara (Allies, Teamwork & Warmth)", "মিত্র তারা (মিত্রলাভ ও সহযোগিতা)", "मित्र तारा (मित्र सहयोग व सौहार्द)"),
    ("Parama Mitra Tara (Supreme Grace & Fortune)", "পরম মিত্র তারা (শ্রেষ্ঠ সৌভাগ্য ও কৃপা)", "परम मित्र तारा (परम सौभाग्य व कृपा)"),
)


def build_tarabala_and_nakshatra_deep_guide(
    *,
    moon_nak_idx: int,
    moon_pada: int,
    c_name: str,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute personal 27-Nakshatra Navatara (Tara Bala) table & guidance."""
    rows = []
    for k in range(27):
        n_idx = (moon_nak_idx + k) % 27
        t_idx = k % 9
        t_lbl = _pick(lang, *_TARA_NAMES[t_idx])
        is_fav = t_idx in (1, 3, 5, 7, 8)
        status = _pick(lang, "Auspicious / Proceed", "শুভ — এগিয়ে চলুন", "शुभ — अनुकूल") if is_fav else (
            _pick(lang, "Mindful / Moderate", "মধ্যম — সচেতন থাকুন", "मध्यम — संतुलन रखें") if t_idx == 0 else _pick(lang, "Caution / Postpone Risk", "সতর্কতা — ঝুঁকি এড়ান", "सावधानी — जोखिम टालें")
        )
        rows.append({
            "nakshatra": _NAK_NAMES_LIST[n_idx],
            "tara": t_lbl,
            "verdict": status,
            "favourable": is_fav,
        })
    intro = _pick(
        lang,
        f"For {c_name} (Janma Nakshatra: {_NAK_NAMES_LIST[moon_nak_idx]}, Pada {moon_pada}), Tara Bala groups every lunar day into a 9-star cycle. Schedule contracts, travel, and remedies on Sampat, Kshema, Sadhana, Mitra, and Parama Mitra stars while pausing high-stakes ventures during Vipat, Pratyari, and Vadha days.",
        f"{c_name}-এর জন্ম নক্ষত্র {_NAK_NAMES_LIST[moon_nak_idx]} (পাদ {moon_pada}) অনুসারে নবতারা চক্র প্রতিদিন কোন কর্মে সাফল্য মিলবে তা নির্দেশ করে। সম্পদ, ক্ষেম, সাধন, মিত্র ও পরম মিত্র নক্ষত্রে শুভ কাজ শুরু করুন এবং বিপৎ, প্রত্যরি ও বধ নক্ষত্রে ঝুঁকি এড়িয়ে চলুন।",
        f"{c_name} के जन्म नक्षत्र {_NAK_NAMES_LIST[moon_nak_idx]} (चरण {moon_pada}) के अनुसार नवतारा चक्र दैनिक मुहूर्त शक्ति बताता है। सम्पत्, क्षेम, साधन, मित्र और परम मित्र तारा में शुभ कार्य करें तथा विपत्, प्रत्यरि और वध तारा में जोखिम टालें।",
    )
    return {"intro": intro, "rows": rows}


def build_lal_kitab_annual_cycle_blocks(
    *,
    kd: dict[str, Any],
    birth_year: int,
    birth_month: int,
    birth_day: int,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute real 1952 Lal Kitab Running Year chart, 35-Yr Cycle & 12 Monthly Charts."""
    from datetime import date

    houses: dict[str, int] = {}
    for pl in kd.get("d1_planets", []):
        if isinstance(pl, dict):
            n = str(pl.get("name", "")).lower()
            if n in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"):
                houses[n] = int(pl.get("house_num", 1) or 1)
    if len(houses) != 9:
        return {}
    try:
        from app.services.astrology.lal_kitab_engine import (
            annual_houses,
            cycle_35,
            monthly_houses,
            running_year,
            year_span,
        )

        today = date.today()
        b_dt = date(birth_year, birth_month, birth_day)
        ry = running_year(b_dt, today)
        y_start, y_end = year_span(b_dt, ry)
        ann = annual_houses(houses, ry)
        age_y = max(0.0, (today - b_dt).days / 365.25)
        cyc = cycle_35(age_y)
        months = []
        for m in range(1, 13):
            mh = monthly_houses(ann, m)
            months.append({"month": m, "houses": mh})
        return {
            "running_year": ry,
            "starts": y_start.isoformat(),
            "ends": y_end.isoformat(),
            "annual_houses": ann,
            "cycle_35": cyc,
            "months": months,
        }
    except Exception:
        return {}


_VARGA_META: tuple[tuple[str, tuple[str, str, str], tuple[str, str, str]], ...] = (
    ("D1", ("Rashi / Lagna (Physical Body & Destiny Root)", "রাশি / লগ্ন (শরীর ও মূল ভাগ্য)", "राशि / लग्न (शरीर एवं मूल भाग्य)"), ("defines physical vitality, core temperament, self-identity, and the main stage through which all yogas act.", "শারীরিক গঠন, মূল চরিত্র, আত্মপরিচয় এবং জীবনের প্রধান কর্মক্ষেত্র নির্দেশ করে।", "शारीरिक बल, मूल स्वभाव, आत्म-पहचान और जीवन की मुख्य दिशा तय करता है।")),
    ("D2", ("Hora (Accumulated Wealth & Prosperity)", "হোরা (সঞ্চিত ধন ও সমৃদ্ধি)", "होरा (धन संचय एवं समृद्धि)"), ("maps liquid earnings, resource stewardship, family security, and how effort transforms into savings.", "ধন-সঞ্চয়, পারিবারিক আর্থিক নিরাপত্তা ও উপার্জনের প্রকৃতি নির্ণয় করে।", "धन संचय, पारिवारिक समृद्धि एवं वित्तीय स्थिरता का आकलन करता है।")),
    ("D3", ("Drekkana (Courage, Siblings & Skill)", "দ্রেক্কাণ (সাহস, ভ্রাতৃত্ব ও দক্ষতা)", "द्रेष्काण (पराक्रम, भाई-बहन एवं कौशल)"), ("reveals inner stamina, hand-crafts, communication initiatives, and support shared with siblings.", "সহজাত সাহস, ভ্রাতৃ-সৌহার্দ্য, উদ্যম এবং নিজ দক্ষতা বিকাশের শক্তি দেখায়।", "साहस, भाई-बहनों का सहयोग, हस्त-कौशल और पहल क्षमता प्रकट करता है।")),
    ("D4", ("Chaturthamsha (Home, Property & Inner Peace)", "চতুর্থাংশ (গৃহ, সম্পত্তি ও শান্তি)", "चतुर्थांश (गृह, संपत्ति एवं मन की शांति)"), ("traces real-estate blessings, fixed family assets, geographical roots, and lifelong domestic happiness.", "গৃহসুখ, জমি-বাড়ি প্রাপ্তি, পৈতৃক শিকড় ও মানসিক প্রশান্তির গভীরতা বোঝায়।", "भूमि-भवन प्राप्ति, स्थायी संपत्ति, आवास सुख और घरेलू शांति को दर्शाता है।")),
    ("D7", ("Saptamsha (Children, Legacy & Creative Joy)", "সপ্তাংশ (সন্তান, বংশ ও সৃজনশীলতা)", "सप्तांश (संतान, वंश एवं रचनात्मकता)"), ("illuminates progeny blessings, mentoring joy, enduring legacy, and soulful creativity.", "সন্তানসুখ, সৃজনশীল প্রবাহ, বংশগৌরব ও আনন্দময় উত্তরাধিকার নির্দেশ করে।", "संतान सुख, सृजनात्मक प्रतिभा और वंश परंपरा की शुभता स्पष्ट करता है।")),
    ("D9", ("Navamsha (Dharma, Marriage & Soul Maturity)", "নবাংশ (বিবাহ, ধর্ম ও আত্মিক পরিপক্বতা)", "नवांश (विवाह, धर्म एवं आत्मिक परिपक्वता)"), ("acts as the hidden fruit of the birth chart—confirming spousal harmony, later-life rise, and dharma.", "জন্মকুণ্ডলির প্রকৃত ফলদাতা—দাম্পত্য স্থায়িত্ব, মধ্যবয়সের উত্থান ও ধর্মীয় বল নিশ্চিত করে।", "कुंडली का वास्तविक बल—दांपत्य सामंजस्य, मध्य-आयु में उत्थान व भाग्य सिद्ध करता है।")),
    ("D10", ("Dashamsha (Profession, Authority & Fame)", "দশমাংশ (কর্ম, পদমর্যাদা ও খ্যাতি)", "दशमांश (करियर, पद एवं प्रतिष्ठा)"), ("pinpoints career zeniths, leadership standing, professional switches, and public contribution.", "কর্মজীবনের শীর্ষ সাফল্য, পদোন্নতি, পেশা নির্বাচন ও সামাজিক প্রতিষ্ঠা নির্ধারণ করে।", "करियर की ऊँचाई, पदोन्नति, कार्यक्षेत्र में अधिकार एवं यश का मार्गदर्शन करता है।")),
    ("D12", ("Dwadashamsha (Parents, Lineage & Roots)", "দ্বাদশাংশ (পিতামাতা ও বংশধারা)", "द्वादशांश (माता-पिता एवं वंश परंपरा)"), ("honors parental karma, ancestral gifts, and inherited resilience carried forward.", "পিতামাতার আশীর্বাদ, পৈতৃক ধারা ও পূর্বপুরুষদের থেকে প্রাপ্ত মানসিক শক্তি দেখায়।", "माता-पिता के सुख, पितृ आशीर्वाद व वंश से प्राप्त संस्कारों को दर्शाता है।")),
    ("D16", ("Shodashamsha (Vehicles, Comforts & Delight)", "ষোড়শাংশ (যানবাহন ও ভৌতিক সুখ)", "षोडशांश (वाहन, विलासिता एवं सुख)"), ("measures vehicular safety, aesthetic luxuries, and physical ease enjoyed across life.", "যানবাহন সুখ, আরাম-স্বাচ্ছন্দ্য, সৌন্দর্যবোধ ও নিরাপদ ভ্রমণের যোগ বিচার করে।", "वाहन सुख, भौतिक सुविधाएं, कलात्मक रुचि व यात्रा सुरक्षा को मापता है।")),
    ("D20", ("Vimshamsha (Upasana, Devotion & Inner Grace)", "বিংশাংশ (উপাসনা, ভক্তি ও আধ্যাত্মিক উন্নতি)", "विंशांश (उपासना, भक्ति एवं आध्यात्मिक प्रगति)"), ("traces mantra siddhi, meditation depth, temple/guru affinity, and spiritual serenity.", "মন্ত্রসাধনা, ধ্যান, ভক্তিভাব ও গুরুর প্রতি আন্তরিক সমর্পণের স্তর নির্দেশ করে।", "मंत्र सिद्धि, ध्यान, ईश्वर भक्ति और आध्यात्मिक उन्नति के स्तर को दर्शाता है।")),
    ("D24", ("Chaturvimshamsha (Wisdom, Degrees & Research)", "চতুর্বিংশাংশ (বিদ্যা, ডিগ্রি ও গবেষণা)", "चतुर्विंशांश (उच्च शिक्षा, उपाधि एवं शोध)"), ("reflects academic mastery, shastric inquiry, technical certifications, and continuous learning.", "উচ্চশিক্ষা, প্রাতিষ্ঠানিক ডিগ্রি, গবেষণা ও আজীবন জ্ঞানার্জনের পথ প্রকাশ করে।", "शैक्षणिक सिद्धि, उच्च उपाधियाँ, शोध क्षमता एवं निरंतर विद्यार्जन बताता है।")),
    ("D30", ("Trimshamsha (Resilience & Overcoming Trials)", "ত্রিংশাংশ (সংকট উত্তরণ ও মানসিক দৃঢ়তা)", "त्रिंशांश (कठिनाई विजय एवं धैर्य)"), ("identifies subtle stressors and how discipline, hygiene, and mantra protection neutralize adversity.", "লুকানো বাধা, স্বাস্থ্য-সতর্কতা ও শৃঙ্খলার মাধ্যমে প্রতিকূলতা জয়ের উপায় দেখায়।", "गुप्त चुनौतियों और अनुशासन व मंत्र रक्षा से संकट विजय की क्षमता को दर्शाता है।")),
    ("D60", ("Shashtiamsha (Subtlest Karmic Signature)", "ষষ্ট্যাংশ (সূক্ষ্মতম কর্মফল ও সংস্কার)", "षष्ट्यांश (सूक्ष्म पूर्व-कर्म एवं संस्कार)"), ("reveals deep past-life imprints and explains why two similar birth charts live subtly different destinies.", "পূর্বজন্মের সূক্ষ্মতম কর্মসংস্কার ও জীবনের অদৃশ্য মোড়গুলির প্রকৃত কারণ ব্যাখ্যা করে।", "पूर्व जन्मों के सूक्ष्म संस्कारों और जीवन के विशिष्ट मोड़ों का गूढ़ रहस्य खोलता है।")),
)


_VARGA_SIGN_LORDS = {
    1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
    7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
}


def build_divisional_charts_narrative(
    *,
    all_varga_charts: dict[str, tuple[str, int, dict[int, list[str]]]],
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build personalized story narratives across D1-D60 divisional harmonics."""
    out: list[dict[str, str]] = []
    for vk, name_tri, desc_tri in _VARGA_META:
        v_tuple = all_varga_charts.get(vk)
        if not v_tuple:
            continue
        _t, v_asc, v_hmap = v_tuple
        s_num = ((int(v_asc) - 1) % 12) + 1
        arch = RASHI_ARCHETYPES[s_num]
        sign_name = _pick(lang, *arch["name"])
        lord_n = _VARGA_SIGN_LORDS[s_num]
        h1_occ = ", ".join(v_hmap.get(1, [])) or _pick(lang, "Empty Ascendant (Lord Ruled)", "শূন্য লগ্ন (লগ্নপতি চালিত)", "रिक्त लग्न (लग्नेश संचालित)")
        kendra_occ = []
        for kh in (4, 7, 10):
            if v_hmap.get(kh):
                kendra_occ.append(f"H{kh}: {', '.join(v_hmap[kh])}")
        kendra_txt = " | ".join(kendra_occ) or _pick(lang, "Aspect-activated Kendras", "দৃষ্টি-সক্রিয় কেন্দ্রভাব", "दृष्टि-सक्रिय केंद्र भाव")
        out.append({
            "varga": vk,
            "title": f"{vk} — {_pick(lang, *name_tri)}",
            "body": _pick(
                lang,
                f"In your {vk} chart, {sign_name} rises (Lord: {lord_n}), anchoring the Ascendant with {h1_occ}. Key angular pillars hold: {kendra_txt}. "
                f"Traditionally, this divisional harmonic {_pick(lang, *desc_tri)} Maintaining balance in {lord_n}'s significations strengthens {vk} results across mature years.",
                f"আপনার {vk} চক্রে উদিত রাশি হলো {sign_name} (অধিপতি: {lord_n}) এবং লগ্নে অবস্থান করছে: {h1_occ}। কেন্দ্রভাবসমূহে ({kendra_txt}) বিশেষ শক্তি সক্রিয়। "
                f"শাস্ত্র অনুযায়ী {vk} ছক {_pick(lang, *desc_tri)} {lord_n} গ্রহের শুভ চর্চা এই ভাগের ফল আরও উজ্জ্বল করে।",
                f"आपके {vk} वर्ग चक्र में {sign_name} लग्न उदित है (स्वामी: {lord_n}) और प्रथम भाव में स्थित हैं: {h1_occ}। केंद्र स्थानों में ({kendra_txt}) मुख्य बल सक्रिय है। "
                f"शास्त्रानुसार {vk} वर्ग {_pick(lang, *desc_tri)} {lord_n} से जुड़े शुभ आचरण से इस वर्ग के श्रेष्ठ परिणाम प्राप्त होते हैं।",
            ),
        })
    return out


def build_monthly_gochar_story(
    *,
    tl_data: list[dict[str, Any]],
    c_name: str,
    lang: str = "en",
) -> list[dict[str, str]]:
    """Weave upcoming 12-month NASA JPL ephemeris ingresses into seasonal narrative windows."""
    if not tl_data:
        return []
    quarters: list[tuple[tuple[str, str, str], list[dict[str, Any]]]] = [
        (("Months 1–3: Immediate Transit Currents & Foundation", "আগামী ১–৩ মাস: তাৎক্ষণিক গোচর প্রবাহ", "आगामी १–३ माह: तात्कालिक गोचर प्रवाह"), tl_data[:6]),
        (("Months 4–6: Mid-Term Adjustments & Career Execution", "৪–৬ মাস: মধ্যবর্তী পরিবর্তন ও কর্মসাধন", "४–६ माह: मध्यकालिक प्रगति एवं कर्म"), tl_data[6:12]),
        (("Months 7–9: Consolidation, Travel & Domestic Shifts", "৭–৯ মাস: স্থিতি, ভ্রমণ ও পারিবারিক পদক্ষেপ", "७–९ माह: स्थिरता, यात्रा व पारिवारिक चरण"), tl_data[12:18]),
        (("Months 10–12: Harvest, Long-Term Commitments & Review", "১০–১২ মাস: ফলপ্রাপ্তি ও দীর্ঘমেয়াদি পরিকল্পনা", "१०–१२ माह: फल प्राप्ति एवं दीर्घकालिक समीक्षा"), tl_data[18:24]),
    ]
    blocks: list[dict[str, str]] = []
    for title_tri, items in quarters:
        if not items:
            continue
        lines = []
        fav_count = 0
        for tr in items:
            fav = bool(tr.get("favourable"))
            if fav:
                fav_count += 1
            p_nm = (
                tr.get("planet", "")
                if lang == "en"
                else (tr.get("planet_bn" if lang == "bn" else "planet_hi") or tr.get("planet", ""))
            )
            s_nm = (
                tr.get("to_sign_name", "")
                if lang == "en"
                else (tr.get("to_sign_bn" if lang == "bn" else "to_sign_hi") or tr.get("to_sign_name", ""))
            )
            bav = tr.get("bav_bindus")
            md = tr.get("mahadasha", "")
            ad = tr.get("antardasha", "")
            verdict = _pick(lang, "Supportive", "শুভ", "अनुकूल") if fav else _pick(lang, "Cautious", "সতর্ক", "सावधान")
            bav_s = f"BAV {bav}/8" if bav is not None else "Node Axis"
            arrow = "->" if lang == "en" else "→"
            lines.append(
                f"• {tr.get('local_date', '')}: {p_nm} {arrow} {s_nm} (Lagna H{tr.get('house_from_lagna', '-')}, Moon H{tr.get('house_from_moon', '-')}, {bav_s}, {verdict}"
                + (f", Dasha: {md}-{ad}" if md else "")
                + ")"
            )
        tone = (
            _pick(lang, "Overall window leans constructive for disciplined growth.", "সামগ্রিকভাবে এই সময়কাল নতুন উদ্যোগ ও অগ্রগতির পক্ষে অনুকূল।", "यह चरण नई पहल और प्रगति के लिए अनुकूल संकेत देता है।")
            if fav_count >= max(1, len(items) // 2)
            else _pick(lang, "Overall window urges measured pacing, extra review on agreements, and steady routines.", "এই সময়ে বড় ঝুঁকি এড়িয়ে হিসেবি পদক্ষেপ ও নিয়মিত রুটিন বজায় রাখা শ্রেয়।", "इस अवधि में जोखिम से बचकर धैर्य और अनुशासित कार्यशैली अपनाना श्रेयस्कर है।")
        )
        blocks.append({
            "title": _pick(lang, *title_tri),
            "body": _pick(
                lang,
                f"For {c_name}, key planetary sign transitions mark this phase:\n" + "\n".join(lines) + f"\nSynthesis: {tone}",
                f"{c_name}-এর জন্য এই সময়ের প্রধান গ্রহ রাশি পরিবর্তনসমূহ:\n" + "\n".join(lines) + f"\nসারসংক্ষেপ: {tone}",
                f"{c_name} के लिए इस अवधि के मुख्य ग्रह राशि परिवर्तन:\n" + "\n".join(lines) + f"\nसारांश: {tone}",
            ),
        })
    return blocks


def build_yogini_and_chara_narrative(
    *,
    jaimini_d: dict[str, Any] | None,
    c_name: str,
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build narrative guidance for Jaimini Chara Dasha and 36-year Yogini Dasha."""
    out: list[dict[str, str]] = []
    if not jaimini_d:
        return out
    yogs = jaimini_d.get("yogini_dasha") or []
    cur_y = [y for y in yogs if isinstance(y, dict) and y.get("is_current")]
    if cur_y:
        cy = cur_y[0]
        yn = cy.get("name_bn" if lang == "bn" else "name_hi") or cy.get("name", "")
        out.append({
            "title": _pick(
                lang,
                f"Active Yogini Mahadasha: {cy.get('name', '')} ({cy.get('lord', '')}) — Karmic Rhythm",
                f"চলমান যোগিনী মহাদশা: {yn} ({cy.get('lord', '')}) — কালচক্রের নির্দেশ",
                f"सक्रिय योगिनी महादशा: {yn} ({cy.get('lord', '')}) — कालचक्र संकेत",
            ),
            "body": _pick(
                lang,
                f"{c_name} is guided under {cy.get('name', '')} Yogini ({cy.get('years', '')}-year ruler cycle driven by {cy.get('lord', '')}). "
                f"Aligning weekly decisions on {cy.get('lord', '')}'s weekday and cultivating emotional equanimity deepens the auspiciousness of this 36-year sub-harmonic cycle.",
                f"বর্তমানে {c_name} ৩৬-বর্ষীয় যোগিনী চক্রে {yn} দশার ({cy.get('lord', '')} শাসিত) মধ্য দিয়ে চলেছেন। "
                f"সংশ্লিষ্ট গ্রহের বারে সৎ সংকল্প ও মানসিক স্থিরতা এই অধ্যায়ের শুভ ফলকে বহুলাংশে বাড়িয়ে তোলে।",
                f"वर्तमान में {c_name} ३६-वर्षीय योगिनी चक्र की {yn} दशा ({cy.get('lord', '')} द्वारा शासित) से गुजर रहे हैं। "
                f"संबंधित ग्रह के दिवस पर शुभ कर्म और मानसिक शांति रखने से इस चरण के उत्तम परिणाम प्राप्त होते हैं।",
            ),
        })

    cd = jaimini_d.get("chara_dasha") or {}
    if isinstance(cd, dict) and cd.get("periods"):
        cur_cd = [p for p in cd["periods"] if isinstance(p, dict) and p.get("is_current")]
        active_cd = cur_cd[0] if cur_cd else cd["periods"][0]
        sign_n = active_cd.get("sign_bn" if lang == "bn" else "sign_hi") or active_cd.get("sign", "")
        out.append({
            "title": _pick(
                lang,
                f"Jaimini Chara Dasha Focus: {sign_n} Rashi Period ({active_cd.get('years', '')} Years)",
                f"জৈমিনি চর দশা অধ্যায়: {sign_n} রাশি ({active_cd.get('years', '')} বর্ষ)",
                f"जैमिनी चर दशा चरण: {sign_n} राशि ({active_cd.get('years', '')} वर्ष)",
            ),
            "body": _pick(
                lang,
                f"Under K.N. Rao's Jaimini Chara Dasha ({cd.get('direction', 'Savya')} progression), the {sign_n} Rashi period illuminates the houses counting from {sign_n} to your Atmakaraka, Amatyakaraka, and Darakaraka. "
                f"Watch events tied to property (Arudha/MK), career authority (AmK), and alliances (DK) mature naturally across this cycle.",
                f"জৈমিনি চর দশা প্রবাহ অনুযায়ী বর্তমানে {sign_n} রাশির অধ্যায় সক্রিয় রয়েছে—যা আপনার আত্মকারক, অমাত্যকারক ও দারকারকের সাপেক্ষে কর্ম, গৃহসুখ ও সম্পর্কের গুরুত্বপূর্ণ ফলাফল জাগ্রত করে।",
                f"जैमिनी चर दशा क्रम में {sign_n} राशि की यह अवधि आत्मकारक, अमात्यकारक और दारकारक के आधार पर करियर, संपत्ति और वैवाहिक जीवन के प्रमुख परिणाम प्रकट करती है।",
            ),
        })
    return out


def build_personal_charter_and_routine(
    *,
    kd: dict[str, Any],
    c_name: str,
    lang: str = "en",
) -> list[dict[str, str]]:
    """Build actionable Weekly Planetary Alignment & Daily Ritual Charter."""
    nsync = kd.get("numerology_name_sync") or {}
    rem = kd.get("remedies") or {}
    sun_chk = (kd.get("siddh_sutras") or {}).get("birth_time_sun_check") or {}
    ishta = rem.get("ishta_devata_bn" if lang == "bn" else "ishta_devata_hi" if lang == "hi" else "ishta_devata") or "Shri Vishnu / Shiva"
    rudra = rem.get("rudraksha_recommendation_bn" if lang == "bn" else "rudraksha_recommendation_hi" if lang == "hi" else "rudraksha_recommendation") or "5 Mukhi Rudraksha"
    fav_dir = rem.get("favorable_direction_bn" if lang == "bn" else "favorable_direction_hi" if lang == "hi" else "favorable_direction") or "North-East"
    colors = rem.get("lucky_colors_bn" if lang == "bn" else "lucky_colors_hi" if lang == "hi" else "lucky_colors") or []
    al_days = nsync.get("aligned_days") or []

    return [{
        "title": _pick(
            lang,
            f"Personal Sacred Charter & Daily Alignment Protocol for {c_name}",
            f"{c_name}-এর জন্য ব্যক্তিগত দৈনিক ও সাপ্তাহিক গ্রহ-সমন্বয় বিধি",
            f"{c_name} के लिए व्यक्तिगत दैनिक व साप्ताहिक ग्रह-सामंजस्य आचार संहिता",
        ),
        "body": _pick(
            lang,
            f"Ishta Devata Focus: {ishta}. Protective Rudraksha: {rudra}. Most Supportive Zone & Direction: {fav_dir}. "
            f"Harmonized Colours across Kundli & Numerology: {', '.join(colors[:3]) or 'Gold, Saffron, Cream'}. Priority Weekdays: {', '.join(al_days) or 'Thursday & Sunday'}. "
            + (f"Solar Clock Alignment: {sun_chk.get('note', '')} " if sun_chk else "")
            + "Practice morning gratitude toward elders, maintain clutter-free living spaces, avoid impulsive shortcuts during challenging transits, and keep commitments sacred.",
            f"ইষ্টদেবতা: {ishta}। সহায়ক রুদ্রাক্ষ: {rudra}। শুভ দিক: {fav_dir}। "
            f"কুণ্ডলি ও সংখ্যাতত্ত্বের সমন্বিত শুভ রং: {', '.join(colors[:3]) or 'হলুদ, সোনালি, সাদা'} এবং বিশেষ শুভ দিন: {', '.join(al_days) or 'বৃহস্পতিবার ও রবিবার'}। "
            + (f"সূর্য সময় যাচাই: {sun_chk.get('note', '')} " if sun_chk else "")
            + "প্রতিদিন প্রাতঃকালে সূর্যোদয়ের আলো গ্রহণ করুন, পিতামাতা ও গুরুজনদের আশীর্বাদ নিন, গৃহ পরিচ্ছন্ন রাখুন এবং সৎ পরিশ্রমে অবিচল থাকুন।",
            f"इष्टदेव: {ishta}। शुभ रुद्राक्ष: {rudra}। अनुकूल दिशा: {fav_dir}। "
            f"कुंडली व अंकशास्त्र के समन्वित शुभ रंग: {', '.join(colors[:3]) or 'पीला, सुनहरा, क्रीम'} एवं मुख्य शुभ दिवस: {', '.join(al_days) or 'गुरुवार व रविवार'}। "
            + (f"सूर्य समय जांच: {sun_chk.get('note', '')} " if sun_chk else "")
            + "प्रातःकाल सूर्य अर्घ्य व बड़ों के चरण स्पर्श से दिन आरंभ करें, कार्यस्थल स्वच्छ रखें और सदैव नैतिक पथ का अनुसरण करें।",
        ),
    }]
