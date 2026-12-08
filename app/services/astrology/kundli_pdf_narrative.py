"""Rich Personalized Story & Web-Parity Content Builder for Kundli PDFs (en/bn/hi).

Transforms deterministic Swiss Ephemeris, BPHS, Dasha, Kaal Purusha, Nakshatra,
Planetary Dignity, and Live Gochar data into engaging, publication-grade story
chapters and tables so the PDF matches 100% of `/kundli` web insights and
delivers a 65-85+ page 'Value for Money' dossier with zero blank filler.
"""

from __future__ import annotations

from typing import Any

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
