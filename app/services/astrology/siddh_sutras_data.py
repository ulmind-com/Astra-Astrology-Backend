"""Canonical Siddh Jyotish Sutra tables (Rules #1-#704).

All entries are fresh trilingual formulations (`en`, `bn`, `hi`) capturing
exact chart conditions and rule numbers from `siddh-jyotish-sutra-evam-upay.txt`
without copying copyrighted prose.
"""

from __future__ import annotations

TriText = tuple[str, str, str]

# ---------------------------------------------------------------------------
# Rule #38: Sun house window by birth local clock time (2-hour blocks)
# ---------------------------------------------------------------------------
SUN_BIRTH_TIME_WINDOWS: tuple[tuple[int, int, str, tuple[int, int]], ...] = (
    (6, 8, "06:00 AM - 08:00 AM", (1, 12)),
    (8, 10, "08:00 AM - 10:00 AM", (12, 11)),
    (10, 12, "10:00 AM - 12:00 PM", (11, 10)),
    (12, 14, "12:00 PM - 02:00 PM", (10, 9)),
    (14, 16, "02:00 PM - 04:00 PM", (9, 8)),
    (16, 18, "04:00 PM - 06:00 PM", (8, 7)),
    (18, 20, "06:00 PM - 08:00 PM", (7, 6)),
    (20, 22, "08:00 PM - 10:00 PM", (6, 5)),
    (22, 24, "10:00 PM - 12:00 AM", (5, 4)),
    (0, 2, "12:00 AM - 02:00 AM", (4, 3)),
    (2, 4, "02:00 AM - 04:00 AM", (3, 2)),
    (4, 6, "04:00 AM - 06:00 AM", (2, 1)),
)

# ---------------------------------------------------------------------------
# 12 Lagna Predictive Sutras (keyed 1=Aries .. 12=Pisces)
# Each entry: (code, rule_ref, category, title_tri, desc_tri)
# ---------------------------------------------------------------------------
LAGNA_SUTRAS: dict[int, tuple[tuple[str, str, str, TriText, TriText], ...]] = {
    1: (
        (
            "lagna_aries_impulse",
            "Siddh Sutra #118, #450",
            "lagna",
            ("Aries Lagna — Pioneering Drive & Partnership Test", "মেষ লগ্ন — দ্রুত সিদ্ধান্ত ও অংশীদারি সতর্কতা", "मेष लग्न — तीव्र पहल व साझेदारी सावधानी"),
            (
                "Natural initiative pushes you to lead, yet 7th house Libra and natal Aries zones require patience against hasty promises or unfair exchanges.",
                "সহজাত নেতৃত্বের শক্তি আপনাকে এগিয়ে রাখে, তবে তুলা সপ্তম ও মেষ ভাবে তাড়াহুড়োর সিদ্ধান্ত এড়িয়ে ধৈর্য ধরুন।",
                "सहज नेतृत्व आपको आगे बढ़ाता है, पर सप्तम तुला व मेष राशि वाले क्षेत्रों में जल्दबाजी से बचकर धैर्य रखें।",
            ),
        ),
        (
            "lagna_aries_wedding_notes",
            "Siddh Sutra #677",
            "lagna",
            ("Aries Lagna — Event Weather & Resource Care", "মেষ লগ্ন — শুভ অনুষ্ঠানের ব্যবস্থাপনা", "मेष लग्न — शुभ आयोजन एवं संसाधन प्रबंधन"),
            (
                "Major celebrations such as weddings often face sudden weather shifts or catering surplus; thoughtful buffer planning prevents waste.",
                "বিবাহ বা বড় অনুষ্ঠানে আবহাওয়া বা খাবারের অপচয়ের যোগ থাকতে পারে; পূর্বপরিকল্পনা করলে তা এড়ানো যায়।",
                "विवाह जैसे बड़े आयोजनों में अचानक मौसम बदलाव या भोजन अपव्यय से बचने हेतु व्यवस्थित योजना रखें।",
            ),
        ),
    ),
    2: (
        (
            "lagna_taurus_wealth_arc",
            "Siddh Sutra #446, #585",
            "lagna",
            ("Taurus Lagna — Gradual Wealth & Dharma Anchor", "বৃষ লগ্ন — ক্রমবর্ধমান ধন ও ধর্মীয় ভিত্তি", "वृषभ लग्न — क्रमिक धन वृद्धि व धर्म आधार"),
            (
                "Financial growth builds steadily rather than overnight; ethical discipline and devotional focus unlock career stability (9th seed nourishes 10th).",
                "ধনসম্পদ ধীরে ধীরে স্থায়ীভাবে বাড়ে; সৎ পথ ও আধ্যাত্মিক নিষ্ঠা কর্মজীবনের স্থিতিশীলতা এনে দেয়।",
                "धन और सफलता धीरे-धीरे स्थायी होती है; नैतिक आचरण और धर्म निष्ठा से ही करियर स्थिर होता है।",
            ),
        ),
        (
            "lagna_taurus_family_speech",
            "Siddh Sutra #279, #283, #289",
            "lagna",
            ("Taurus Lagna — Incisive Speech & Night Rest", "বৃষ লগ্ন — প্রভাবশালী বাণী ও নিদ্রা যত্ন", "वृषभ लग्न — प्रभावशाली वाणी व निद्रा विश्राम"),
            (
                "Gemini in the 2nd makes words memorable and sharp; Mars in the 12th causes an overactive mind at bedtime—calm wind-down routines improve sleep.",
                "দ্বিতীয় ভাবে মিথুন কথাকে তীক্ষ্ণ ও স্মরণীয় করে; দ্বাদশে মেষ থাকায় শোবার আগে মন শান্ত রাখার অভ্যাস করুন।",
                "द्वितीय भाव में मिथुन वाणी को प्रभावी बनाता है; द्वादश मेष के कारण सोने से पहले मन को शांत रखना लाभकारी है।",
            ),
        ),
        (
            "lagna_taurus_resolve",
            "Siddh Sutra #280, #444, #678",
            "lagna",
            ("Taurus Lagna — Unyielding Boundaries", "বৃষ লগ্ন — দৃঢ়চেতা সঙ্গী ও স্পষ্ট অবস্থান", "वृषभ लग्न — दृढ़ जीवनसाथी व अटल निर्णय"),
            (
                "Scorpio in the 7th makes the partner resolute and guarded; mutual diplomacy works better than stubborn confrontation.",
                "সপ্তম ভাবে বৃশ্চিক থাকায় সঙ্গী দৃঢ়মনা ও আত্মসম্মানবোধসম্পন্ন হন; জেদের চেয়ে সংলাপ বেশি কার্যকর।",
                "सप्तम भाव में वृश्चिक होने से जीवनसाथी दृढ़ निश्चयी होता है; जिद की बजाय संवाद से सामंजस्य बढ़ता है।",
            ),
        ),
    ),
    3: (
        (
            "sutra_gemini_lagna",
            "Siddh Sutra #586, #681",
            "lagna",
            ("Gemini Lagna — Cashflow Velocity", "মিথুন লগ্ন — অর্থ সঞ্চয় ও প্রবাহ", "मिथुन लग्न — धन प्रवाह संतुलन"),
            (
                "Keep money circulating constructively in productive assets rather than stagnant cash, and avoid unrecorded loans to social acquaintances (#299).",
                "টাকা অলসভাবে আটকে না রেখে উৎপাদনশীল কাজে প্রবাহিত রাখুন এবং বন্ধুদের নগদ ধার দেওয়ায় সতর্ক থাকুন।",
                "पैसा अनावश्यक रोककर रखने के बजाय सही निवेश में प्रवाहित रखें और मित्रों को उधार देने में सावधानी रखें।",
            ),
        ),
        (
            "lagna_gemini_career_progeny",
            "Siddh Sutra #293, #305, #306",
            "lagna",
            ("Gemini Lagna — Dual Career Tracks & First-Child Luck", "মিথুন লগ্ন — দ্বৈত কর্মযোগ ও প্রথম সন্তানে ভাগ্যোদয়", "मिथुन लग्न — दोहरे करियर व प्रथम संतान से भाग्योदय"),
            (
                "Pisces 10th fosters multi-stream careers or shifts; Libra 5th makes the first child an auspicious catalyst for financial and status uplift.",
                "দশমে মীন রাশি একাধিক আয়ের পথ বা কাজের পরিবর্তন আনে; প্রথম সন্তানের আগমনে ভাগ্য ও অর্থের উন্নতি ত্বরান্বিত হয়।",
                "दशम मीन राशि एक से अधिक कार्यक्षेत्र या बदलाव देती है; प्रथम संतान के बाद विशेष भाग्योदय होता है।",
            ),
        ),
    ),
    4: (
        (
            "lagna_cancer_intuition_spouse",
            "Siddh Sutra #309, #316, #338",
            "lagna",
            ("Cancer Lagna — Empathic Depth & Practical Partner", "কর্কট লগ্ন — গভীর সংবেদনশীলতা ও মিতব্যয়ী সঙ্গী", "कर्क लग्न — गहरी संवेदनशीलता व व्यावहारिक साथी"),
            (
                "Beneath a gentle exterior lives sharp emotional intelligence; Saturn-ruled Capricorn 7th brings a pragmatic, budget-conscious spouse.",
                "বাইরে শান্ত স্বভাব হলেও ভেতরে গভীর অন্তর্দৃষ্টি থাকে; মকর সপ্তম ভাব হিসেবি ও বাস্তববাদী জীবনসঙ্গী দেয়।",
                "बाहर से सौम्य दिखने पर भी गहरी समझ होती है; सप्तम मकर व्यावहारिक और मितव्ययी जीवनसाथी देता है।",
            ),
        ),
        (
            "lagna_cancer_sleep_family",
            "Siddh Sutra #315, #319, #337",
            "lagna",
            ("Cancer Lagna — Restful Sleep & Ancestral Tact", "কর্কট লগ্ন — গভীর চিন্তা ও পৈতৃক বিষয়ে কৌশল", "कर्क लग्न — रात्रि चिंतन व पैतृक संपत्ति संयम"),
            (
                "Gemini 12th fuels late-night overthinking; written clarity protects paternal property from misunderstandings (#319) and guard your peace from critical relatives.",
                "দ্বাদশে মিথুন থাকায় রাতে অতিরিক্ত চিন্তা হতে পারে; পৈতৃক সম্পত্তি ও আত্মীয়দের কথায় লিখিত স্পষ্টতা ও সংযম রাখুন।",
                "द्वादश मिथुन से रात में अधिक विचार चलते हैं; पैतृक संपत्ति में स्पष्ट दस्तावेज रखें और रिश्तेदारों की आलोचना से अप्रभावित रहें।",
            ),
        ),
    ),
    5: (
        (
            "lagna_leo_pride_counsel",
            "Siddh Sutra #350, #521, #634",
            "lagna",
            ("Leo Lagna — Royal Self-Respect & Measured Critique", "সিংহ লগ্ন — আত্মসম্মান ও সমালোচনা সংযম", "सिंह लग्न — आत्मसम्मान व वाणी संतुलन"),
            (
                "Self-respect is non-negotiable; with Virgo 2nd, analytical precision in speech is a strength—avoid nitpicking meals or speaking critically behind backs.",
                "আত্মসম্মানে আপস নয়; দ্বিতীয় কন্যা বাণীকে যুক্তিবাদী করে, তবে খাবারের খুঁত ধরা বা পরচর্চা এড়িয়ে চলুন।",
                "आत्मसम्मान सर्वोपरि रहता है; द्वितीय कन्या वाणी को तार्किक बनाती है, पर भोजन में कमी निकालने व पीठ पीछे आलोचना से बचें।",
            ),
        ),
        (
            "lagna_leo_career_father",
            "Siddh Sutra #351, #353, #592",
            "lagna",
            ("Leo Lagna — Steady Career Rise & Father Respect", "সিংহ লগ্ন — ধীর কিন্তু স্থায়ী কেরিয়ার ও পিতৃ-মতামত", "सिंह लग्न — क्रमिक करियर स्थिरता व पिता से वैचारिक संतुलन"),
            (
                "Taurus 10th brings steady rather than instant career anchoring while keeping you in public notice; Aries 9th invites respectful dialogue to bridge father's views.",
                "দশমে বৃষ থাকায় কর্মক্ষেত্রে স্থিতি আসতে সময় লাগে তবে সমাজে আলোচনায় থাকবেন; পিতার সাথে মতপার্থক্য সংলাপে মেটান।",
                "दशम वृषभ करियर को धीरे-धीरे पर मजबूती से जमाता है; पिता के साथ वैचारिक मतभेद शांत संवाद से सुलझाएँ।",
            ),
        ),
    ),
    6: (
        (
            "lagna_virgo_service_proof",
            "Siddh Sutra #364, #368, #370",
            "lagna",
            ("Virgo Lagna — Analytical Healer & Backup Planner", "কন্যা লগ্ন — প্রমাণনিষ্ঠ বিশ্লেষক ও বিকল্প পরিকল্পনা", "कन्या लग्न — तर्कशील विश्लेषक व बैकअप योजना"),
            (
                "You guard personal plans closely, verify claims with evidence, always maintain a backup plan, and thrive in healing, medical, or advisory vocations.",
                "ব্যক্তিগত পরিকল্পনা গোপন রাখেন, প্রমাণ ছাড়া বিশ্বাস করেন না এবং সবসময় ব্যাকআপ প্ল্যান রাখেন; চিকিৎসা বা পরামর্শদানে সাফল্য মেলে।",
                "अपनी योजनाएँ गुप्त रखते हैं, बिना प्रमाण भरोसा नहीं करते व बैकअप प्लान रखते हैं; चिकित्सा, हीलिंग व परामर्श में सफलता मिलती है।",
            ),
        ),
        (
            "lagna_virgo_income_routine",
            "Siddh Sutra #374, #375, #378",
            "lagna",
            ("Virgo Lagna — Cyclical Gains & Balanced Expectations", "কন্যা লগ্ন — ওঠানামাপূর্ণ আয় ও দাম্পত্য বোঝাপড়া", "कन्या लग्न — आय में उतार-चढ़ाव व दाम्पत्य समन्वय"),
            (
                "Cancer 11th brings lunar ebbs and surges in income; Pisces 7th gives a wise spouse—balance practical logic with emotional warmth to prevent daily-routine friction.",
                "একাদশে কর্কট থাকায় আয়ে ওঠানামা থাকে; সপ্তমে মীন রাশি প্রাজ্ঞ সঙ্গী দেয়—যুক্তির সাথে আবেগের মেলবন্ধন বজায় রাখুন।",
                "एकादश कर्क आय में उतार-चढ़ाव लाता है; सप्तम मीन समझदार जीवनसाथी देता है—तर्क व भावना के बीच संतुलन बनाए रखें।",
            ),
        ),
    ),
    7: (
        (
            "sutra_libra_lagna",
            "Siddh Sutra #379, #383, #384",
            "lagna",
            ("Libra Lagna — Tactful Justice & Speech Discipline", "তুলা লগ্ন — ন্যায়বোধ ও বাণীর সংযম", "तुला लग्न — संतुलन व वाणी पर नियंत्रण"),
            (
                "Scorpio in the 2nd makes blunt truth sound sharp; measured diplomacy preserves key alliances, property negotiations (#380), and partnership trust (#656).",
                "দ্বিতীয় বৃশ্চিক সত্য কথাকে কড়া করে তোলে; সংযত কূটনীতি সম্পর্ক, সম্পত্তি ও অংশীদারিত্ব রক্ষা করে।",
                "द्वितीय वृश्चिक सच को भी तीखा बना देता है; संयमित व संतुलित वाणी रिश्तों, संपत्ति व साझेदारी को सुरक्षित रखती है।",
            ),
        ),
        (
            "lagna_libra_mother_love",
            "Siddh Sutra #385, #386, #387",
            "lagna",
            ("Libra Lagna — Disciplined Mother & Serious Romance", "তুলা লগ্ন — শৃঙ্খলাপরায়ণ মাতা ও সংযত প্রেম", "तुला लग्न — अनुशासित माता व गंभीर प्रेम दृष्टिकोण"),
            (
                "Capricorn 4th gives a disciplined, sharp-eyed mother while Aquarius 5th makes love reserved; express affection warmly and guard boundaries with in-laws (#382).",
                "চতুর্থ মকর মাতা ও গৃহপরিবেশে শৃঙ্খলা দেয় এবং পঞ্চম কুম্ভ প্রেমে গাম্ভীর্য আনে; শ্বশুরবাড়ির হস্তক্ষেপ সামলানো জরুরি।",
                "चतुर्थ मकर अनुशासित माता देता है और पंचम कुंभ प्रेम को गंभीर बनाता है; वैवाहिक जीवन में बाहरी हस्तक्षेप से बचें।",
            ),
        ),
    ),
    8: (
        (
            "lagna_scorpio_resilience_karmic",
            "Siddh Sutra #388, #392, #397, #658",
            "lagna",
            ("Scorpio Lagna — Secretive Depth & Karmic Mate", "বৃশ্চিক লগ্ন — গূঢ় অন্তর্দৃষ্টি ও পূর্বজন্মের সঙ্গী", "वृश्चिक लग्न — रहस्यमयी गहराई व कार्मिक जीवनसाथी"),
            (
                "You safeguard privacy tightly and rise through sudden transformations; Taurus 7th paired with 8th-sign intensity denotes a deep past-life bond with your spouse.",
                "গোপনীয়তা বজায় রাখেন এবং সংকট কাটিয়ে ওঠেন; সপ্তম বৃষ ও অষ্টম লগ্নের প্রভাবে জীবনসঙ্গীর সাথে গভীর কর্মিক যোগ থাকে।",
                "निजी बातें गोपनीय रखते हैं और संघर्षों से निखरते हैं; सप्तम वृषभ जीवनसाथी से गहरे पूर्व-जन्म के कार्मिक संबंध का संकेत देता है।",
            ),
        ),
        (
            "lagna_scorpio_speech_food",
            "Siddh Sutra #390, #393",
            "lagna",
            ("Scorpio Lagna — Commanding Voice & Resource Mindfulness", "বৃশ্চিক লগ্ন — প্রভাবশালী বক্তব্য ও অপচয় রোধ", "वृश्चिक लग्न — प्रभावी वाणी व संसाधन संरक्षण"),
            (
                "Listen generously during debates so dominance stays persuasive rather than interrupting, and take conscious care not to waste food.",
                "আলোচনায় অন্যের কথা মন দিয়ে শুনুন ও খাদ্য অপচয় সচেতনভাবে রোধ করুন।",
                "संवाद में दूसरों को बोलने का पूरा अवसर दें और भोजन की बर्बादी रोकने के प्रति सचेत रहें।",
            ),
        ),
    ),
    9: (
        (
            "lagna_sagittarius_mentor_habit",
            "Siddh Sutra #398, #400, #661",
            "lagna",
            ("Sagittarius Lagna — Candid Guide & Pre-Departure Check", "ধনু লগ্ন — স্পষ্টভাষী উপদেষ্টা ও যাত্রা-সতর্কতা", "धनु लग्न — स्पष्ट वक्ता गुरु व यात्रा स्मृति"),
            (
                "Offer guidance chiefly when requested (#398); Capricorn 2nd makes speech direct while Scorpio 12th causes double-checking locks/items at the doorstep (#661).",
                "চাহিদা ছাড়া উপদেশ দেওয়া এড়ান; মকর দ্বিতীয় স্পষ্টভাষী করে এবং যাত্রার আগে বারবার কিছু ভুলে যাওয়ার প্রবণতা থাকতে পারে।",
                "बिना मांगे सलाह देने से बचें; द्वितीय मकर सीधी वाणी देता है और घर से निकलते समय दरवाजे पर दोबारा लौटने की आदत रहती है।",
            ),
        ),
        (
            "lagna_sagittarius_moon_partner",
            "Siddh Sutra #402, #407, #461",
            "lagna",
            ("Sagittarius Lagna — Youthful Partner & Emotional Tides", "ধনু লগ্ন — প্রাণবন্ত সঙ্গী ও আবেগের ওঠানামা", "धनु लग्न — ऊर्जावान साथी व मानसिक उतार-चढ़ाव"),
            (
                "Gemini 7th gives an energetic, youthful spouse, while Cancer 8th (Moon lord) creates emotional waves—calming Moon routines restore poise.",
                "সপ্তম মিথুন প্রাণবন্ত ও চটপটে সঙ্গী দেয়; অষ্টম কর্কটের কারণে মন ও ভাগ্যের ওঠানামা সামলাতে মন শান্ত রাখুন।",
                "सप्तम मिथुन युवा व बहुमुखी जीवनसाथी देता है; अष्टम कर्क मानसिक उतार-चढ़ाव लाता है—चंद्र संतुलन लाभकारी है।",
            ),
        ),
    ),
    10: (
        (
            "lagna_capricorn_slow_steady",
            "Siddh Sutra #408, #412, #413",
            "lagna",
            ("Capricorn Lagna — Durable Peak After 30–36 & Work Ethic", "মকর লগ্ন — ৩০-৩৬ পর স্থায়ী সাফল্য ও কর্মনিষ্ঠা", "मकर लग्न — 30-36 के बाद स्थायी शिखर व कर्मनिष्ठा"),
            (
                "Saturn rewards disciplined stamina—major career consolidation matures after ages 30–36, and the first child often marks a lasting prosperity turn.",
                "শনির আশীর্বাদে কঠিন পরিশ্রমের স্থায়ী ফল ৩০-৩৬ বছরের পর দৃঢ় হয় এবং প্রথম সন্তানের পর জীবনে বড় উন্নতি আসে।",
                "शनि के प्रभाव से 30 से 36 वर्ष की आयु के बाद स्थायी सफलता मिलती है और प्रथम संतान के बाद विशेष उन्नति होती है।",
            ),
        ),
        (
            "lagna_capricorn_caring_mate",
            "Siddh Sutra #409, #410",
            "lagna",
            ("Capricorn Lagna — Protective Spouse & Warmth Balance", "মকর লগ্ন — যত্নশীল সঙ্গী ও আবেগিক ভারসাম্য", "मकर लग्न — सुरक्षात्मक जीवनसाथी व भावनात्मक तालमेल"),
            (
                "Cancer 7th gives a deeply protective spouse; balancing Saturnian practicality with gentle emotional reassurance heals early marital friction.",
                "সপ্তম কর্কট অত্যন্ত যত্নশীল সঙ্গী দেয়; বাস্তববাদের পাশাপাশি আবেগ প্রকাশ করলে দাম্পত্য মধুর হয়।",
                "सप्तम कर्क अत्यंत देखभाल करने वाला जीवनसाथी देता है; व्यावहारिकता के साथ भावनात्मक संवेदनशीलता अपनाएँ।",
            ),
        ),
    ),
    11: (
        (
            "lagna_aquarius_depth_partner",
            "Siddh Sutra #414, #415, #416",
            "lagna",
            ("Aquarius Lagna — Quiet Resolve & Spouse-Home Harmony", "কুম্ভ লগ্ন — গম্ভীর অন্তর্জগৎ ও পারিবারিক সেতুবন্ধন", "कुंभ लग्न — शांत गहराई व पारिवारिक सामंजस्य"),
            (
                "You absorb stress silently before speaking out; Leo 7th brings a proud partner so bridging expectations between mother (Taurus 4th) and spouse preserves peace.",
                "আপনি ধৈর্য ধরে সব সামলান; সপ্তমে সিংহ থাকায় আত্মাভিমানী সঙ্গী মেলে—মা ও সঙ্গীর মধ্যে ভারসাম্য বজায় রাখুন।",
                "धैर्य से सब सहने के बाद ही मन की बात बोलते हैं; सप्तम सिंह स्वाभिमानी साथी देता है—माता व साथी में तालमेल रखें।",
            ),
        ),
        (
            "lagna_aquarius_mind_romance",
            "Siddh Sutra #417, #419",
            "lagna",
            ("Aquarius Lagna — Shifting Interests & Grounded Calm", "কুম্ভ লগ্ন — পরিবর্তনশীল মন ও অজানা দুশ্চিন্তা নিরসন", "कुंभ लग्न — विचार परिवर्तन व अज्ञात भय शांति"),
            (
                "Gemini 5th craves intellectual variety in love, while Virgo 8th breeds over-analysis—mindfulness keeps subconscious fears quiet.",
                "পঞ্চম মিথুন প্রেমে বুদ্ধিদীপ্ত বৈচিত্র্য খোঁজে এবং অষ্টম কন্যা গোপন দুশ্চিন্তা বাড়ায়; ধ্যানে মন স্থির রাখুন।",
                "पंचम मिथुन प्रेम में बौद्धिक विविधता चाहता है और अष्टम कन्या अति-विश्लेषण लाता है; ध्यान से मन शांत रखें।",
            ),
        ),
    ),
    12: (
        (
            "sutra_pisces_lagna",
            "Siddh Sutra #420, #421, #423",
            "lagna",
            ("Pisces Lagna — Compassionate Mentor & 7th House Grace", "মীন লগ্ন — গুরুসুলভ বাণী ও সপ্তম ভাবের সহনশীলতা", "मीन लग्न — मार्गदर्शक वाणी व सप्तम भाव सामंजस्य"),
            (
                "Water-ruled sensitivity makes you an inspiring teacher, yet Virgo in the 7th tempts nitpicking; consciously practice appreciation over fault-finding in partnership.",
                "সংবেদনশীল ও গুরুসুলভ স্বভাব আপনার শক্তি; সপ্তম ভাব কন্যা রাশি হওয়ায় সঙ্গীর ছোটখাটো খুঁত ধরা এড়িয়ে প্রশংসা করুন।",
                "संवेदनशील व शिक्षक जैसी वाणी आपकी शक्ति है; सप्तम कन्या होने से जीवनसाथी में छोटी कमियाँ ढूँढने से बचें।",
            ),
        ),
        (
            "lagna_pisces_water_wealth",
            "Siddh Sutra #424, #425, #426",
            "lagna",
            ("Pisces Lagna — Water Serenity & Impulse Spending", "মীন লগ্ন — জলের সান্নিধ্যে শান্তি ও সঞ্চয় শৃঙ্খলা", "मीन लग्न — जल सान्निध्य से शांति व धन बचत"),
            (
                "Waterfront quietness restores mental peace (#425), while Aries 2nd warns against impulsive generosity or unplanned spending draining savings (#426).",
                "নদী-জলাশয়ের কাছাকাছি বা নির্জনতায় মন শান্ত হয়; দ্বিতীয় মেষের কারণে ঝোঁকের মাথায় অতিরিক্ত দান বা খরচ নিয়ন্ত্রণ করুন।",
                "जल स्रोतों के पास मानसिक शांति मिलती है; द्वितीय मेष के कारण जल्दबाजी में खर्च या अनावश्यक नुकसान से बचें।",
            ),
        ),
    ),
}

# ---------------------------------------------------------------------------
# Kaal Purusha Sign-in-House Sutra Triggers (keyed by D1 Zodiac sign 1..12)
# ---------------------------------------------------------------------------
SIGN_IN_HOUSE_RULES: dict[int, tuple[str, str, TriText, TriText]] = {
    1: (
        "sign_aries_house",
        "Siddh Sutra #450, #617",
        ("Aries Zone (House {h}) — Guard Against Blind Trust", "মেষ রাশির ভাব ({h}-ম ভাব) — তাড়াহুড়ো ও বিশ্বাস সতর্কতা", "मेष राशि भाव ({h}वाँ भाव) — जल्दबाजी व विश्वास सावधानी"),
        (
            "Where Aries falls (House {h}), avoid hasty shortcuts or lopsided expectations so fairness and trust stay intact.",
            "যেভাবে মেষ রাশি ({h}-ম ভাব) পড়েছে, সেখানে তাড়াহুড়ো বা স্বার্থপর প্রত্যাশা এড়িয়ে ন্যায্য ভারসাম্য বজায় রাখুন।",
            "जहाँ मेष राशि ({h}वाँ भाव) स्थित है, वहाँ जल्दबाजी या एकतरफा स्वार्थ से बचकर संबंधों में न्याय रखें।",
        ),
    ),
    5: (
        "sign_leo_house",
        "Siddh Sutra #362, #363, #596, #607",
        ("Leo Zone (House {h}) — Mobility & Ego Softening", "সিংহ রাশির ভাব ({h}-ম ভাব) — অহংবোধ নিয়ন্ত্রণ ও অস্থিরতা", "सिंह राशि भाव ({h}वाँ भाव) — अहंकार संयम व बदलाव क्षेत्र"),
        (
            "House {h} holds Leo's fiery pride: relatives or affairs tied to this house experience movement and churn; humility removes friction.",
            "{h}-ম ভাবে সিংহ রাশি থাকায় এই ভাবের বিষয়ে পরিবর্তন ও অহংয়ের সংঘাত দেখা দিতে পারে; নম্রতা সুফল দেয়।",
            "{h}वें भाव में सिंह राशि होने से इस क्षेत्र में बार-बार बदलाव और अहंकार का टकराव रह सकता है; विनम्रता से शांति मिलेगी।",
        ),
    ),
    6: (
        "sign_virgo_house",
        "Siddh Sutra #427, #445, #635",
        ("Virgo Zone (House {h}) — Over-Analysis vs Control", "কন্যা রাশির ভাব ({h}-ম ভাব) — অতিরিক্ত বিশ্লেষণ ও অনিশ্চয়তা", "कन्या राशि भाव ({h}वाँ भाव) — अति-विश्लेषण व नियंत्रण चुनौती"),
        (
            "Virgo in House {h} resists rigid micromanagement and invites second-guessing; structured checklists calm mental confusion.",
            "{h}-ম ভাবে কন্যা রাশি থাকায় এই ক্ষেত্রে দ্বিধা বা অতিরিক্ত খুঁতখুঁতে ভাব আসে; স্পষ্ট নিয়ম মেনে চলুন।",
            "{h}वें भाव में कन्या राशि होने से इस विषय में भ्रम व पूर्ण नियंत्रण की कमी रह सकती है; अति-चिंतन से बचें।",
        ),
    ),
    7: (
        "sign_libra_house",
        "Siddh Sutra #638, #639",
        ("Libra Zone (House {h}) — Duty & Two-Path Crossroads", "তুলা রাশির ভাব ({h}-ম ভাব) — দায়িত্ব ও দ্বিমুখী সিদ্ধান্ত", "तुला राशि भाव ({h}वाँ भाव) — दायित्व व दो राहों का चुनाव"),
        (
            "Libra in House {h} places formal duties upon you and periodically confronts this area with two competing choices.",
            "{h}-ম ভাবে তুলা রাশি এই ক্ষেত্রে গুরুদায়িত্ব দেয় এবং বারবার দুটি বিকল্পের মাঝে সঠিক পথ বেছে নেওয়ার পরীক্ষা নেয়।",
            "{h}वें भाव में तुला राशि जिम्मेदारी सौंपती है और समय-समय पर दो विकल्पों के बीच निर्णय की परीक्षा लेती है।",
        ),
    ),
    8: (
        "sign_scorpio_house",
        "Siddh Sutra #393, #435, #448, #624",
        ("Scorpio Zone (House {h}) — Criticism & Food Mindfulness", "বৃশ্চিক রাশির ভাব ({h}-ম ভাব) — গোপন সমালোচনা ও খাদ্য সংযম", "वृश्चिक राशि भाव ({h}वाँ भाव) — आलोचना व भोजन संरक्षण"),
        (
            "Scorpio in House {h} can attract sudden controversy or critique around this house's affairs; respect nourishment and avoid food waste here.",
            "{h}-ম ভাবে বৃশ্চিক রাশি থাকায় এই ক্ষেত্র থেকে হঠাৎ সমালোচনা আসতে পারে এবং খাদ্য বা সম্পদের অপচয় রোধ করা জরুরি।",
            "{h}वें भाव में वृश्चिक होने से अचानक आलोचना या विवाद संभव है; यहाँ भोजन और संसाधन की बर्बादी बिल्कुल न होने दें।",
        ),
    ),
    9: (
        "sign_sagittarius_house",
        "Siddh Sutra #438, #460",
        ("Sagittarius Zone (House {h}) — Fortune Activation Door", "ধনু রাশির ভাব ({h}-ম ভাব) — ভাগ্য জাগরণের চাবিকাঠি", "धनु राशि भाव ({h}वाँ भाव) — भाग्योदय का मुख्य द्वार"),
        (
            "Wherever Sagittarius sits (House {h}), performing righteous, ethical action in that domain directly awakens your luck.",
            "কুণ্ডলির {h}-ম ভাবে ধনু রাশি অবস্থিত—এই ভাবের সৎ ও নৈতিক কর্মের মাধ্যমেই আপনার সৌভাগ্য জাগ্রত হবে।",
            "कुंडली के {h}वें भाव में धनु राशि स्थित है—इस भाव से जुड़े नीतिगत कर्म करने से ही आपका भाग्य जागृत होगा।",
        ),
    ),
    11: (
        "sign_aquarius_house",
        "Siddh Sutra #457, #659",
        ("Aquarius Zone (House {h}) — Hidden Layers & Surprises", "কুম্ভ রাশির ভাব ({h}-ম ভাব) — অপ্রকাশিত সত্য ও অপ্রত্যাশিত মোড়", "कुंभ राशि भाव ({h}वाँ भाव) — छिपे पहलू व अप्रत्याशित बदलाव"),
        (
            "Aquarius in House {h} often conceals subtle motives or brings unexpected shifts; wait for complete clarity before judging outcomes.",
            "{h}-ম ভাবে কুম্ভ রাশি থাকায় এই ক্ষেত্রের সম্পূর্ণ সত্য সহজে সামনে আসে না; পুরো বিষয় যাচাই করে তবে সিদ্ধান্ত নিন।",
            "{h}वें भाव में कुंभ होने से इस क्षेत्र की पूरी सच्चाई देर से खुलती है; पूर्ण स्पष्टता के बिना निर्णय न लें।",
        ),
    ),
    12: (
        "sign_pisces_house",
        "Siddh Sutra #430, #431, #443",
        ("Pisces Zone (House {h}) — Let Go of Rigid Attachment", "মীন রাশির ভাব ({h}-ম ভাব) — আসক্তি ত্যাগ ও মানসিক মুক্তি", "मीन राशि भाव ({h}वाँ भाव) — अपेक्षा त्याग व संतोष"),
        (
            "Pisces in House {h} thrives on surrender and service rather than heavy expectation; detaching from perfection restores peace.",
            "{h}-ম ভাবে মীন রাশি থাকায় এই ক্ষেত্রে অতিরিক্ত প্রত্যাশা দুঃখ দেয়; নিঃস্বার্থ দায়িত্ব পালন ও ত্যাগের মনোভাব শান্তি আনবে।",
            "{h}वें भाव में मीन राशि अपेक्षाएँ कम रखने और सहज समर्पण की सीख देती है; ज्यादा चिंता न करने से शांति मिलेगी।",
        ),
    ),
}

# ---------------------------------------------------------------------------
# Planet x House Sutras (keyed by (planet, house_num))
# ---------------------------------------------------------------------------
PLANET_HOUSE_SUTRAS: dict[tuple[str, int], tuple[str, str, TriText, TriText]] = {
    ("Sun", 1): (
        "sutra_1st_sun_spouse_health",
        "Siddh Sutra #73, #623, #636",
        ("1st House Sun — Command & Partner Immunity", "লগ্নে সূর্য — রাজকীয় ব্যক্তিত্ব ও সঙ্গীর স্বাস্থ্য যত্ন", "लग्न में सूर्य — प्रभावी व्यक्तित्व व जीवनसाथी स्वास्थ्य"),
        (
            "Bestows dignified presence (with frontal hair sensitivity—protect scalp hydration) and requires attentive care for your spouse's vitality.",
            "আত্মমর্যাদাশীল চালচলন দেয় (চুলের যত্ন নিন) এবং জীবনসঙ্গীর স্বাস্থ্যের প্রতি নিয়মিত নজর রাখা প্রয়োজন।",
            "प्रभावशाली चाल व व्यक्तित्व देता है (सिर के बालों की देखभाल करें) तथा जीवनसाथी के स्वास्थ्य का विशेष ध्यान रखें।",
        ),
    ),
    ("Sun", 5): (
        "sutra_5th_sun_siblings",
        "Siddh Sutra #462",
        ("5th House Sun — Independent Merit", "পঞ্চমে সূর্য — স্ব-অর্জিত মেধা ও বড় ভাই-বোনের দূরত্ব", "पंचम में सूर्य — स्व-प्रतिभा व बड़े भाई-बहन संबंध"),
        (
            "Strong personal intellect and pride in creativity; support from elder siblings may be limited, encouraging self-made achievement.",
            "তীক্ষ্ণ মেধা ও সৃজনশীলতা দেয়; বড় ভাই বা দিদির সহযোগিতা কম হলেও নিজ যোগ্যতায় প্রতিষ্ঠিত হন।",
            "तीव्र बुद्धि देता है; बड़े भाई-बहन से सहयोग सीमित रह सकता है, जिससे जातक स्व-बल पर आगे बढ़ता है।",
        ),
    ),
    ("Sun", 8): (
        "sutra_8th_sun_privacy",
        "Siddh Sutra #130",
        ("8th House Sun — Guard Household Privacy", "অষ্টম সূর্য — পারিবারিক গোপনীয়তা রক্ষা", "अष्टम सूर्य — पारिवारिक गोपनीयता रक्षा"),
        (
            "Keep intimate domestic decisions private rather than airing them with outsiders so partner peace stays protected (#130).",
            "ঘরের অভ্যন্তরীণ বা ব্যক্তিগত কথা বাইরের লোকের কাছে প্রকাশ না করলে দাম্পত্য শান্তি সুরক্ষিত থাকে (#১৩০)।",
            "घर की निजी बातें बाहर वालों से साझा न करें; पारिवारिक गोपनीयता बनाए रखने से दांपत्य शांति रहती है (#130)।",
        ),
    ),
    ("Sun", 12): (
        "sutra_12th_sun_medicine_credit",
        "Siddh Sutra #28, #552, #672",
        ("12th House Sun — Credit Discipline & Cabinet Purge", "দ্বাদশে সূর্য — ধার শোধ ও পুরনো ওষুধ অপসারণ", "द्वादश में सूर्य — उधार अनुशासन व अतिरिक्त दवा त्याग"),
        (
            "Reconcile debts promptly so delays do not harm reputation (#552), and clear unused or expired medicines from home regularly (#28).",
            "সময়মতো ধার শোধ করুন এবং ঘরে জমে থাকা মেয়াদোত্তীর্ণ বা অপ্রয়োজনীয় ওষুধ সরিয়ে ফেলুন—এতে চোখের ও স্বাস্থ্যের সুরক্ষা হবে।",
            "लिया हुआ उधार समय पर चुकाएँ और घर में अनावश्यक या पुरानी दवाइयाँ जमा न होने दें—इससे नेत्र व स्वास्थ्य सुरक्षित रहते हैं।",
        ),
    ),
    ("Moon", 1): (
        "sutra_1st_moon_sensitive",
        "Siddh Sutra #32, #662",
        ("1st House Moon — Emotional Vitality & Gentle Routine", "লগ্নে চন্দ্র — সংবেদনশীল মন ও নমনীয় রুটিন", "लग्न में चंद्र — संवेदनशील मन व सहज दिनचर्या"),
        (
            "Brings intuitive charm alongside a strong-willed mother; avoid overly rigid self-regimentation—gentle, joyful structure maintains mental balance (#662).",
            "মায়ের স্বভাবে তেজ থাকতে পারে; অতিরিক্ত কঠোর অনুশাসনের বদলে আনন্দময় ও নমনীয় রুটিনে মানসিক ভারসাম্য বজায় থাকে।",
            "माता का स्वभाव तेज हो सकता है; बहुत कठोर अनुशासन से बचें, सहज व प्रसन्न दिनचर्या से मन संतुलित रहता है।",
        ),
    ),
    ("Moon", 2): (
        "sutra_2nd_moon_inlaws_speech",
        "Siddh Sutra #82, #664",
        ("2nd House Moon — Expressive Warmth & Mother-in-Law Dynamics", "দ্বিতীয়ে চন্দ্র — ভাবপ্রকাশ ও শ্বশুরবাড়ির প্রভাব", "द्वितीय चंद्र — भावनात्मक अभिव्यक्ति व ससुराल प्रभाव"),
        (
            "Speak your feelings openly so Moon doesn't feel stifled (#664), and maintain respectful poise in mother-in-law affairs (#82).",
            "মনের কথা চেপে না রেখে মধুরভাবে প্রকাশ করুন এবং শ্বশুরবাড়ির সিদ্ধান্তে ধৈর্যশীল সমন্বয় বজায় রাখুন।",
            "अपनी भावनाएँ स्पष्ट व्यक्त करें और ससुराल पक्ष के महत्वपूर्ण निर्णयों में धैर्य व सम्मान से सामंजस्य रखें।",
        ),
    ),
    ("Moon", 3): (
        "sutra_moon_3_8_loans",
        "Siddh Sutra #614, #665",
        ("3rd House Moon — Loan Caution & Speech Mindfulness", "৩য় চন্দ্র — ঋণ সতর্কতা ও গোপন কথা সংযম", "तीसरे चंद्रमा — कर्ज सावधानी व वाणी संयम"),
        (
            "Plan borrowing conservatively (#614), manage emotional expectations from effort, and avoid repeating others' private remarks (#665).",
            "অপ্রয়োজনীয় ঋণ এড়িয়ে চলুন, পরিশ্রমের ফল নিয়ে আবেগিক অস্থিরতা কমান এবং অন্যের গোপন কথা আলোচনা করা থেকে বিরত থাকুন।",
            "अनावश्यक कर्ज से बचें, प्रयासों से उपजे भावनात्मक उतार-चढ़ाव पर संयम रखें और व्यर्थ की चर्चा/चुगली से दूर रहें।",
        ),
    ),
    ("Moon", 5): (
        "sutra_5th_moon_study_snack",
        "Siddh Sutra #566",
        ("5th House Moon — Imaginative Focus & Mindful Snacking", "পঞ্চমে চন্দ্র — কল্পনাশক্তি ও পড়াশোনার মাঝে স্ন্যাকস অভ্যাস", "पंचम चंद्र — रचनात्मक मन व अध्ययन के समय स्नैकिंग"),
        (
            "Creative, rhythmic mind that tends toward light snacking while studying or thinking (#566)—keep healthy hydration & nuts nearby.",
            "সৃজনশীল ও ভাবুক মন; পড়াশোনা বা গভীর কাজের মাঝে বারবার হালকা খাবার খাওয়ার প্রবণতা থাকে—স্বাস্থ্যকর ফল বা জল কাছে রাখুন।",
            "रचनात्मक बुद्धि रहती है और अध्ययन या गहन सोच के दौरान बार-बार हल्के स्नैक्स लेने की आदत होती है—संतुलित आहार रखें।",
        ),
    ),
    ("Moon", 6): (
        "sutra_6th_moon_cash_water",
        "Siddh Sutra #33, #83, #84, #667, #697",
        ("6th House Moon — EMI Control, Water Care & Digestion", "ষষ্ঠ চন্দ্র — ঋণ/EMI নিয়ন্ত্রণ ও জলের অপচয় রোধ", "छठे चंद्र — EMI नियंत्रण, जल संरक्षण व पाचन देखभाल"),
        (
            "Liquid cash may leak into recurring EMIs unless budgeted tightly (#33); fix leaking household taps (#84), avoid cold milk at night, and support maternal side wellbeing (#83).",
            "হাতের টাকা ঋণ বা EMI-তে বেরিয়ে যাওয়ার প্রবণতা থাকে; বাড়ির কল লিক হতে দেবেন না এবং মায়ের হাঁটু ও পাচনের যত্ন নিন।",
            "नकद धन EMI व ब्याज में जाने की प्रवृत्ति रहती है—बजट सख्त रखें, घर में पानी की बर्बादी रोकें और पाचन व वजन संभालें।",
        ),
    ),
    ("Moon", 7): (
        "sutra_7th_moon_spouse_care",
        "Siddh Sutra #669, #699",
        ("7th House Moon — Relational Sensitivity & Mother's Health", "সপ্তম চন্দ্র — দাম্পত্য সংবেদনশীলতা ও মায়ের স্বাস্থ্য", "सप्तम चंद्र — संबंध संवेदनशीलता व विवाह उपरांत माता का स्वास्थ्य"),
        (
            "Guard against emotional misunderstandings in partnership (#669) and prioritize your mother's health check-ups after marriage milestones (#699).",
            "দাম্পত্য বা অংশীদারিতে ভুল বোঝাবুঝি এড়াতে স্পষ্ট থাকুন এবং বিবাহ পরবর্তী সময়ে মায়ের স্বাস্থ্যের বিশেষ যত্ন নিন।",
            "जीवनसाथी व साझेदारी में भावनात्मक गलतफहमी से बचें और विवाह के बाद माता के स्वास्थ्य की नियमित देखभाल करें।",
        ),
    ),
    ("Moon", 8): (
        "sutra_moon_3_8_loans",
        "Siddh Sutra #34, #459, #558, #700-702",
        ("8th House Moon — Quiet Mind & Ethical Finance", "অষ্টম চন্দ্র — মানসিক প্রশান্তি, ঋণ সতর্কতা ও গৃহ-সীমানা", "आठवें चंद्रमा — मन की शांति, कर्ज सावधानी व पारदर्शिता"),
        (
            "Avoid unnecessary loans, keep household interference out of marital decisions (#34, #459), re-check cash without anxiety, and choose 100% ethical earnings (#702).",
            "অতিরিক্ত ঋণ এড়ান, দাম্পত্য জীবনে তৃতীয় পক্ষের হস্তক্ষেপ দূর রাখুন, মনের অকারণ সন্দেহ কমান এবং সৎ উপার্জনে স্থির থাকুন।",
            "अनावश्यक कर्ज से बचें, दांपत्य जीवन में अनावश्यक हस्तक्षेप व संदेह न आने दें और सदैव ईमानदारी से धन अर्जन करें।",
        ),
    ),
    ("Moon", 9): (
        "sutra_9th_moon_mother_role",
        "Siddh Sutra #35",
        ("9th House Moon — Mother's Guidance & Fortune", "নবম চন্দ্র — গৃহে মায়ের প্রভাব ও ভাগ্যসংযোগ", "नवम चंद्र — घर में माता का प्रमुख स्थान व सौभाग्य"),
        (
            "Your mother holds deep authority and guiding influence over household decisions (#35); her blessings actively strengthen your luck.",
            "বাড়ির বড় সিদ্ধান্তে মায়ের মতামত ও আশীর্বাদ অত্যন্ত গুরুত্বপূর্ণ ভূমিকা নেয়।",
            "घर के प्रमुख निर्णयों में माता की भूमिका व मार्गदर्शन सर्वोपरि रहता है; उनका आशीर्वाद भाग्य वर्धक है।",
        ),
    ),
    ("Moon", 11): (
        "sutra_11th_moon_mother_care",
        "Siddh Sutra #36",
        ("11th House Moon — Supportive Social Flow & Maternal Care", "একাদশ চন্দ্র — সামাজিক লাভ ও মায়ের স্বাস্থ্যের যত্ন", "एकादश चंद्र — मित्र लाभ व माता के स्वास्थ्य की देखभाल"),
        (
            "Strong intuitive network, alongside attentive care for mother's joint health, respiratory comfort, and peace of mind (#36).",
            "সামাজিক যোগাযোগ শুভ হলেও মায়ের হাঁটু, কফ বা মানসিক স্বাস্থ্যের নিয়মিত খেয়াল রাখা উচিত।",
            "सामाजिक सहयोग अच्छा रहता है, साथ ही माता के जोड़ों, कफ व मानसिक शांति की नियमित देखभाल रखें।",
        ),
    ),
    ("Moon", 12): (
        "sutra_12th_moon_digital_sleep",
        "Siddh Sutra #703, #704, #1092",
        ("12th House Moon — Sleep Hygiene & Empathic Heart", "দ্বাদশ চন্দ্র — নিদ্রা-শৃঙ্খলা ও নিঃস্বার্থ মনোভাব", "द्वादश चंद्र — निद्रा स्वच्छता व निस्वार्थ भाव"),
        (
            "Break late-night screen scrolling habits (avoid screens in restrooms #703), keep generosity alive instead of self-centeredness (#704), and invest in rest.",
            "গভীর রাত পর্যন্ত বা টয়লেটে মোবাইল ব্যবহারের অভ্যাস ত্যাগ করুন এবং স্বার্থপরতা কাটিয়ে উদার মন বজায় রাখুন।",
            "अनावश्यक समय (जैसे टॉयलेट) में फोन के प्रयोग से बचें, स्वार्थ से ऊपर उठकर उदारता रखें और विश्राम को महत्व दें।",
        ),
    ),
    ("Mars", 1): (
        "sutra_1st_mars_mark_courage",
        "Siddh Sutra #37",
        ("1st House Mars — Fearless Energy & Head Mark", "লগ্নে মঙ্গল — অসীম সাহস ও কপাল/মুখে চিহ্ন", "लग्न में मंगल — अदम्य साहस व मस्तक चिह्न"),
        (
            "Radiates boldness and physical drive; often leaves an identifiable birthmark, mole, or childhood scar on the face or head (#37).",
            "প্রবল সাহস ও শারীরিক উদ্যম দেয়; কপাল বা মুখে জন্মদাগ, তিল বা ছোটবেলার চোটের চিহ্ন থাকতে পারে।",
            "अत्यधिक साहस व ऊर्जा देता है; चेहरे या सिर पर जन्मजात तिल, मस्सा या चोट का निशान देखने को मिल सकता है।",
        ),
    ),
    ("Mars", 2): (
        "sutra_2nd_mars_speed_speech",
        "Siddh Sutra #39",
        ("2nd House Mars — Brisk Meals & Direct Speech", "দ্বিতীয় মঙ্গল — দ্রুত আহার ও স্পষ্ট-কড়া বাণী", "द्वितीय मंगल — तेज भोजन गति व तीखी वाणी"),
        (
            "Consciously chew food calmly instead of rushing meals, and soften your tone during family discussions (#39).",
            "তাড়াহুড়ো করে না খেয়ে ধীরে খাবার চিবিয়ে খাওয়ার অভ্যাস করুন এবং পারিবারিক কথায় ভাষা মধুর রাখুন।",
            "जल्दबाजी में भोजन करने की आदत सुधारें और परिवार में बात करते समय वाणी को कोमल रखें।",
        ),
    ),
    ("Mars", 3): (
        "sutra_3rd_mars_hands",
        "Siddh Sutra #40",
        ("3rd House Mars — Expressive Hands & Physical Skill", "তৃতীয় মঙ্গল — কর্মঠ হাত ও উদ্যম", "तृतीय मंगल — सक्रिय हाथ व कर्मठता"),
        (
            "Hands are constantly active—gifted in sports, crafts, surgery, typing, or gesturing (#40); channel fiery impulses constructively.",
            "হাতের কাজ, কারিগরি, টাইপিং বা খেলাধুলায় অত্যন্ত দক্ষতা থাকে; কথায় অঙ্গভঙ্গি বেশি এবং রাগে হাত ওঠানো এড়ান।",
            "हस्तकला, खेल, टाइपिंग व सक्रिय कार्यों में निपुणता देता है; आवेश में आकर हाथ चलाने से बचें।",
        ),
    ),
    ("Mars", 7): (
        "sutra_7th_mars",
        "Siddh Sutra #41",
        ("7th House Mars — Partnership Patience", "সপ্তম মঙ্গল — দাম্পত্য ধৈর্য", "सप्तम मंगल — वैवाहिक धैर्य"),
        (
            "Channel high energy calmly during marriage milestones and partner discussions to avoid friction or arguments on key celebration days (#41).",
            "বিবাহ ও দাম্পত্য আলোচনায় রাগ ও তাড়াহুড়ো নিয়ন্ত্রণ করলে সম্পর্ক দৃঢ় হয় এবং শুভদিনের বিতর্ক এড়ানো যায়।",
            "विवाह व साझेदारी के निर्णयों में क्रोध और जल्दबाजी से बचें ताकि शुभ अवसर पर विवाद न हो।",
        ),
    ),
    ("Mars", 8): (
        "sutra_8th_mars_inlaws",
        "Siddh Sutra #187",
        ("8th House Mars — Patience with In-Laws & Joint Resources", "অষ্টম মঙ্গল — শ্বশুরবাড়ির সাথে ধৈর্য ও শান্তি", "अष्टम मंगल — ससुराल पक्ष से धैर्य व शांत संवाद"),
        (
            "Avoid fiery reactions in in-law conversations or joint asset talks (#187); measured calmness prevents unnecessary friction.",
            "শ্বশুরবাড়ি বা যৌথ সম্পত্তির আলোচনায় উত্তেজনা এড়িয়ে শান্তভাবে কথা বললে অযথা মনোমালিন্য হয় না (#১৮৭)।",
            "ससुराल या संयुक्त मामलों में उग्र प्रतिक्रिया से बचें; शांत संवाद से अनावश्यक टकराव टलता है (#187)।",
        ),
    ),
    ("Mercury", 1): (
        "sutra_1st_mercury_unspoken",
        "Siddh Sutra #70",
        ("1st House Mercury — Express Emotions Promptly", "লগ্নে বুধ — মনের অনুভূতি প্রকাশের সাহস", "लग्न में बुध — भावनाएँ व्यक्त करने का साहस"),
        (
            "Clever intellect yet hesitant to voice heartfelt admiration (#70); speak gently and clearly before an opportunity passes.",
            "তীক্ষ্ণ বুদ্ধি থাকলেও মনের ভালোবাসা মুখে প্রকাশ করতে দ্বিধা হতে পারে; সময় থাকতে পরিষ্কারভাবে বলুন।",
            "बुद्धिमान होने पर भी मन का प्रेम बोलने में संकोच हो सकता है; सही समय पर अपनी बात कह दें।",
        ),
    ),
    ("Mercury", 4): (
        "sutra_4th_mercury_kinswomen",
        "Siddh Sutra #85, #86",
        ("4th House Mercury — Maternal/Sister Circle Influence", "চতুর্থ বুধ — গৃহে বোন/পিসি/কন্যাদের প্রভাব", "चतुर्थ बुध — घर में बहन, बुआ व बेटी की सक्रिय भूमिका"),
        (
            "Frequent visits and strong counsel from sisters, aunts, or daughters mark domestic life, and maternal decisions often align with them (#85–86).",
            "বাড়িতে বোন, পিসি বা কন্যাদের যাতায়াত ও প্রভাব বেশি থাকে এবং মায়ের সিদ্ধান্তেও তাঁদের কথা গুরুত্ব পায়।",
            "घर में बहन, बुआ या बेटी का आना-जाना अधिक रहता है और माताजी भी उनकी बातों को प्रमुखता देती हैं।",
        ),
    ),
    ("Mercury", 12): (
        "sutra_12th_mercury_company",
        "Siddh Sutra #87",
        ("12th House Mercury — Collaborative Shopping & Travel", "দ্বাদশ বুধ — সঙ্গীসহ কেনাকাটা ও ভ্রমণ", "द्वादश बुध — खरीदारी व यात्रा में साथी की चाह"),
        (
            "Prefers shopping and travel with trusted companions rather than alone (#87); second opinions also improve purchase quality.",
            "একা কেনাকাটার চেয়ে বিশ্বস্ত সঙ্গী বা বন্ধুর সাথে শপিং করতে স্বাচ্ছন্দ্য বোধ করেন।",
            "अकेले खरीदारी करने की बजाय किसी साथी या परिचित के साथ जाना अधिक पसंद करते हैं।",
        ),
    ),
    ("Jupiter", 5): (
        "sutra_5th_jupiter_grace",
        "Siddh Sutra #49",
        ("5th House Jupiter — Purva Punya & Answered Prayers", "পঞ্চম বৃহস্পতি — পূর্বজন্মের পুণ্য ও দৈবকৃপা", "पंचम गुरु — पूर्व जन्म के पुण्य व ईश्वरीय कृपा"),
        (
            "Backed by past-life merit (#49): sincere prayers, intuition, and mentorship wisdom connect rapidly and uplift children.",
            "পূর্বজন্মের সঞ্চিত পুণ্য ও ঈশ্বরের সাথে গভীর সংযোগ রয়েছে; প্রার্থনা ও প্রজ্ঞা দ্রুত ফল দেয়।",
            "पूर्व जन्म के पुण्य कर्मों से जुड़ाव है; सच्ची प्रार्थना और विवेक से संतान व ज्ञान क्षेत्र में कृपा मिलती है।",
        ),
    ),
    ("Jupiter", 7): (
        "sutra_7th_jupiter_harmony",
        "Siddh Sutra #50",
        ("7th House Jupiter — Dignified Bond & Private Warmth", "সপ্তম বৃহস্পতি — সম্মানজনক বিবাহ ও অন্তরঙ্গ উষ্ণতা", "सप्तम गुरु — आदर्श सम्मान व निजी सामंजस्य"),
        (
            "Appears dignified to society (#50); actively nurture private emotional warmth and shared joy beyond formal responsibilities.",
            "সমাজের চোখে আদর্শ বিবাহ হলেও একান্ত দাম্পত্য জীবনে বন্ধুত্ব, সময় ও অন্তরঙ্গতার চর্চা বজায় রাখা প্রয়োজন।",
            "बाहर से विवाह अत्यंत सम्मानजनक दिखता है; निजी जीवन में भी भावनात्मक निकटता व संवाद को जीवंत रखें।",
        ),
    ),
    ("Jupiter", 8): (
        "sutra_8th_jupiter_ancestors",
        "Siddh Sutra #51, #562",
        ("8th House Jupiter — Ancestral Peace & Patience", "অষ্টম বৃহস্পতি — পিতৃ-শান্তি ও সন্তান যোগে ধৈর্য", "अष्टम गुरु — पितृ शांति व संतान प्राप्ति में धैर्य"),
        (
            "Honoring ancestors (Shraddha/charity) brings sudden grace (#51), while childbirth milestones ask for steady patience (#562).",
            "পিতৃপুরুষের উদ্দেশ্যে তর্পণ বা দানে বিশেষ বাধা দূর হয়; সন্তান প্রাপ্তির ক্ষেত্রে ধৈর্য ও চিকিৎসকের পরামর্শ শুভ।",
            "पितरों के निमित्त तर्पण व दान से अनचाही बाधाएँ शांत होती हैं और संतान प्राप्ति में धैर्य लाभ देता है।",
        ),
    ),
    ("Jupiter", 10): (
        "sutra_10th_jupiter_ethics",
        "Siddh Sutra #683, #684",
        ("10th House Jupiter — Truthful Leadership & Breath Health", "দশম বৃহস্পতি — সত্যনিষ্ঠ কর্ম ও শ্বাস-স্বাস্থ্য যত্ন", "दशम गुरु — सत्यनिष्ठ कर्म व श्वास स्वास्थ्य"),
        (
            "Strictly avoid diplomatic exaggeration at work (#684) and maintain clean air / respiratory care for elders at home (#683).",
            "কর্মক্ষেত্রে অতিরঞ্জিত কথা বা মিথ্যা এড়িয়ে চলুন এবং পরিবারের সদস্যদের শ্বাসযন্ত্রের স্বাস্থ্যের যত্ন নিন।",
            "कार्यक्षेत्र में असत्य या बढ़ा-चढ़ाकर बोलने से बचें और घर में श्वास संबंधी स्वास्थ्य का ध्यान रखें।",
        ),
    ),
    ("Jupiter", 12): (
        "sutra_12th_jupiter_charity",
        "Siddh Sutra #52",
        ("12th House Jupiter — Generous Soul & Secret Giving", "দ্বাদশ বৃহস্পতি — উদার হৃদয় ও গোপন দান", "द्वादश गुरु — दानशीलता व गुप्त सेवा"),
        (
            "Generous spirit who finds lasting spiritual fulfillment through quiet, selfless philanthropy and hospital/temple service (#52).",
            "দয়ালু ও দানশীল স্বভাব—গোপন দান ও মানুষের সেবায় আপনার মানসিক শান্তি ও পুণ্য বৃদ্ধি পায়।",
            "अत्यंत दानी व करुण हृदय—गुप्त दान और निस्वार्थ सेवा से आध्यात्मिक शांति व समृद्धि प्राप्त होती है।",
        ),
    ),
    ("Venus", 1): (
        "sutra_1st_venus_grace",
        "Siddh Sutra #53, #54, #55",
        ("1st House Venus — Radiant Demeanor & Aesthetics", "লগ্নে শুক্র — উজ্জ্বল ব্যক্তিত্ব ও পরিচ্ছন্নতা", "लग्न में शुक्र — आकर्षक व्यक्तित्व व स्वच्छता"),
        (
            "Refined grooming, glowing skin, appreciation for fragrance, and frequent refreshing baths define your magnetic charm (#53–55).",
            "স্বাভাবিক রূপলাবণ্য, পরিচ্ছন্ন পোশাক, সুগন্ধি ও দিনে একাধিকবার স্নান করে সতেজ থাকার প্রবণতা থাকে।",
            "प्राकृतिक आकर्षण, चमकदार त्वचा, स्वच्छ वस्त्र और दिन में दो बार स्नान कर ताजगी पसंद करने की प्रवृत्ति रहती है।",
        ),
    ),
    ("Venus", 2): (
        "sutra_2nd_venus_story_career",
        "Siddh Sutra #56, #57",
        ("2nd House Venus — Narrative Eloquence & Post-Marriage Rise", "দ্বিতীয় শুক্র — গল্পকথার ভঙ্গি ও বিবাহোত্তর উন্নতি", "द्वितीय शुक्र — उदाहरणपूर्ण वाणी व विवाह बाद उत्थान"),
        (
            "Explains ideas brilliantly through stories and examples (#56); career stature noticeably consolidates after marriage (especially men, #57).",
            "উদাহরণ ও গল্পের মাধ্যমে কথা বোঝানোর অসাধারণ ক্ষমতা থাকে; বিবাহের পর কর্মজীবনে বড় স্থায়িত্ব আসে।",
            "उदाहरणों और कहानियों से अपनी बात समझाने में निपुण होते हैं; विवाह के बाद करियर में विशेष स्थिरता आती है।",
        ),
    ),
    ("Venus", 3): (
        "sutra_3rd_venus_sisterhood",
        "Siddh Sutra #58",
        ("3rd House Venus — Supportive Sister & Neighbourly Grace", "তৃতীয় শুক্র — বোন ও প্রতিবেশীদের সাথে সৌহার্দ্য", "तृतीय शुक्र — बहन व महिला पड़ोसियों से मधुर संबंध"),
        (
            "Warm rapport with younger sisters and female neighbors creates helpful social support around your residence (#58).",
            "ছোট বোন বা মহিলা প্রতিবেশীদের সাথে সুসম্পর্ক ও সহায়তা আপনার সামাজিক পরিবেশকে আনন্দময় রাখে।",
            "छोटी बहन और आस-पास के महिला वर्ग से सौहार्दपूर्ण व सहयोगी संबंध बने रहते हैं।",
        ),
    ),
    ("Venus", 4): (
        "sutra_4th_venus_home_decor",
        "Siddh Sutra #59, #60, #61",
        ("4th House Venus — Aesthetic Bedroom & Kitchen Diplomacy", "চতুর্থ শুক্র — সুসজ্জিত শয়নকক্ষ ও পারিবারিক কূটনীতি", "चतुर्थ शुक्र — सुंदर शयनकक्ष व पारिवारिक तालमेल"),
        (
            "Cozy, well-decorated home and bed comforts (#61); separate kitchen responsibilities or calm diplomacy prevents mother-in-law/daughter-in-law clashes (#59–60).",
            "সাজানো শয়নকক্ষ ও আরামদায়ক গৃহসুখ থাকে; শাশুড়ি-বউমার কাজের সীমানা আলাদা রাখলে ও পারিবারিক অনুষ্ঠানে সংযমে শান্তি বজায় থাকে।",
            "शयनकक्ष व घर सुंदर और आरामदायक रहता है; सास-बहू के बीच रसोई व पारिवारिक आयोजनों में आपसी सम्मान बनाए रखें।",
        ),
    ),
    ("Venus", 6): (
        "sutra_6th_venus_commerce_care",
        "Siddh Sutra #62, #78, #79, #631",
        ("6th House Venus — Women's Commerce & Relationship Discretion", "ষষ্ঠ শুক্র — নারী-সংশ্লিষ্ট ব্যবসা ও স্বাস্থ্য-গোপনীয়তা", "छठे शुक्र — महिला उत्पाद लाभ व स्वास्थ्य सावधानी"),
        (
            "Thrives in apparel, cosmetics, or female-oriented trade (#62); balance partner health expenses & privacy of early affections (#78, #631).",
            "পোশাক, প্রসাধনী বা নারীদের প্রয়োজনীয় পণ্যের ব্যবসায় সাফল্য আসে; সঙ্গীর স্বাস্থ্যের যত্ন নিন এবং ব্যক্তিগত সম্পর্ক গোপন রাখুন।",
            "महिलाओं से जुड़े उत्पाद, वस्त्र या कॉस्मेटिक्स के व्यापार में लाभ होता है; जीवनसाथी के स्वास्थ्य व निजी बातों में सावधानी रखें।",
        ),
    ),
    ("Venus", 7): (
        "sutra_7th_venus",
        "Siddh Sutra #698",
        ("7th House Venus — Charming Partnership", "সপ্তম শুক্র — আকর্ষণীয় জীবনসঙ্গী", "सप्तम शुक्र — आकर्षक जीवनसाथी"),
        (
            "Blesses with an attractive, graceful spouse and harmony when mutual respect is nurtured (#698).",
            "সুন্দর, রুচিশীল জীবনসঙ্গী ও দাম্পত্য মাধুর্যের যোগ নির্দেশ করে।",
            "जीवनसाथी सुंदर व आकर्षक होता है और आपसी सम्मान से सुख बढ़ता है।",
        ),
    ),
    ("Venus", 8): (
        "sutra_8th_venus_gentleness",
        "Siddh Sutra #630",
        ("8th House Venus — Emotional Patience in Marriage", "অষ্টম শুক্র — দাম্পত্যে কোমলতা ও ধৈর্য", "अष्टम शुक्र — दांपत्य में धैर्य व शांत संवाद"),
        (
            "Partner can hold unspoken stress that surfaces as irritability (#630); patient listening keeps intimacy warm.",
            "সঙ্গীর মনে চাপা ক্ষোভ থেকে খিটখিটে ভাব আসতে পারে; ধৈর্য ও ভালোবাসায় তা সহজেই প্রশমিত হয়।",
            "जीवनसाथी के भीतर दबे तनाव से चिड़चिड़ापन आ सकता है; धैर्य और स्नेहपूर्ण संवाद रिश्ते को मधुर रखता है।",
        ),
    ),
    ("Venus", 10): (
        "sutra_10th_venus_workplace",
        "Siddh Sutra #455",
        ("10th House Venus — Skillful Workforce Surroundings", "দশম শুক্র — কর্মক্ষেত্রে শ্রমজীবী ও শিল্পী পরিবেশ", "दशम शुक्र — कार्यक्षेत्र के निकट श्रमिक या कला वर्ग"),
        (
            "Career or residence often sits near workshops, trade hubs, or active working-class quarters (#455); fair treatment of staff multiplies gains.",
            "বাড়ি বা কর্মস্থলের কাছাকাছি কারিগর, কর্মী বা বাণিজ্যিক এলাকা থাকতে পারে; কর্মচারীদের সাথে সুব্যবহারে উন্নতি বাড়ে।",
            "घर या कार्यस्थल के पास श्रमिक वर्ग या कारीगर क्षेत्र हो सकता है; सहयोगियों का सम्मान करने से लाभ बढ़ता है।",
        ),
    ),
    ("Venus", 12): (
        "sutra_12th_venus",
        "Siddh Sutra #42, #622",
        ("12th House Venus — Comfort Balance & Exalted Spending", "দ্বাদশ শুক্র — ব্যয় ও সুখ সমতা", "द्वादश शुक्र — व्यय और सुख संतुलन"),
        (
            "Never an excessive miser (#622): spending wisely on quality home comforts and spouse keeps money away from medical/unexpected drains (#42).",
            "দ্বাদশ ভাবে শুক্র থাকলে অতিরিক্ত কৃপণতা এড়ান; নিজের ও সঙ্গীর সুখ-স্বাচ্ছন্দ্যে খরচ করলে অযাচিত চিকিৎসা ব্যয় কমে।",
            "द्वादश भाव में शुक्र होने पर अत्यधिक कंजूसी न करें; सुख-सुविधा पर संतुलित खर्च से अनचाहे चिकित्सा खर्च टलते हैं।",
        ),
    ),
    ("Saturn", 1): (
        "sutra_1st_saturn",
        "Siddh Sutra #685",
        ("1st House Saturn — Self-Reliant Rise", "লগ্নে শনি — আত্মনির্ভরশীল উত্থান", "लग्न में शनि — आत्मनिर्भर सफलता"),
        (
            "Tough phases teach self-reliance since outside help recedes in crises (#685); steady discipline ensures lasting respect.",
            "কঠিন সময়ে নিজেকেই নিজের ভরসা হতে হয়; নিয়মিত শৃঙ্খলা স্থায়ী সাফল্য এনে দেয়।",
            "कठिन समय में आत्मनिर्भरता और अनुशासन ही आपको स्थायी सफलता दिलाता है।",
        ),
    ),
    ("Saturn", 2): (
        "sutra_2nd_saturn_frugal",
        "Siddh Sutra #686",
        ("2nd House Saturn — Deliberate Saver", "দ্বিতীয় শনি — হিসেবি সঞ্চয়", "द्वितीय शनि — सोच-समझकर व्यय"),
        (
            "Counts every rupee carefully before spending (#686); cultivate mindful generosity alongside prudent asset building.",
            "প্রতিটি টাকা খরচ করার আগে গভীরভাবে ভাবেন; মিতব্যয়িতার পাশাপাশি প্রয়োজনীয় দান ও পরিবারের সুখে ভারসাম্য রাখুন।",
            "धन खर्च करने से पहले अत्यंत सोच-विचार करते हैं; बचत के साथ आवश्यक पारिवारिक सुख में भी संतुलन रखें।",
        ),
    ),
    ("Saturn", 3): (
        "sutra_3rd_saturn_siblings_debt",
        "Siddh Sutra #44, #688",
        ("3rd House Saturn — Sibling Patience & Debt Guard", "তৃতীয় শনি — ভাই-বোন সম্পর্ক ও ঋণ সতর্কতা", "तृतीय शनि — भाई-बहन सहयोग व कर्ज सावधानी"),
        (
            "Siblings face delays or distance (#44), and recurring short loans can tempt you (#688)—stay self-funded with disciplined savings.",
            "ছোট ভাই-বোনের জীবনে সংগ্রাম থাকতে পারে এবং ঘনঘন ধার নেওয়ার প্রবণতা থেকে সাবধান থাকা দরকার।",
            "छोटे भाई-बहनों को संघर्ष देखना पड़ सकता है और बार-बार कर्ज लेने की स्थिति से बचने हेतु अनुशासित बचत करें।",
        ),
    ),
    ("Saturn", 4): (
        "sutra_4th_saturn_calm_celebration",
        "Siddh Sutra #45, #46",
        ("4th House Saturn — Modest Celebrations & Gut Health", "চতুর্থ শনি — অনাড়ম্বর উৎসব ও মানসিক শান্তি", "चतुर्थ शनि — सादगी से उत्सव व मानसिक संतुलन"),
        (
            "Celebrate birthdays and happy events with quiet humility rather than lavish display so unexpected sadness does not dampen joy (#45–46).",
            "জন্মদিন বা খুশির অনুষ্ঠান আড়ম্বরহীন ও শান্তভাবে পালন করুন এবং হজমের স্বাস্থ্যের প্রতি যত্নবান হোন।",
            "जन्मदिन व खुशियों को दिखावे के बजाय सादगी व शांति से मनाएँ ताकि उत्साह के बीच मानसिक खिंचाव न आए।",
        ),
    ),
    ("Saturn", 5): (
        "sutra_5th_saturn_property_liquid",
        "Siddh Sutra #47, #77, #441, #689",
        ("5th House Saturn — Paternal Asset & Property Timing", "পঞ্চম শনি — পৈতৃক সম্পত্তি ও সন্তান সুরক্ষা", "पंचम शनि — पैतृक संपत्ति संयम व संतान सुरक्षा"),
        (
            "Protect inherited assets carefully (#47), verify progeny dasha before buying new property (#77), and maintain dignity above money (#689).",
            "পৈতৃক সম্পত্তি সুরক্ষিত রাখুন, নতুন বাড়ি করার আগে সন্তানের অনুকূল সময় দেখুন এবং অর্থের চেয়ে আত্মমর্যাদাকে এগিয়ে রাখুন।",
            "पैतृक संपत्ति व संतान के हितों की रक्षा करें; नया निर्माण सोच-समझकर करें और आत्मसम्मान को धन से ऊपर रखें।",
        ),
    ),
    ("Saturn", 6): (
        "sutra_6th_saturn_thankless_seva",
        "Siddh Sutra #670",
        ("6th House Saturn — Nishkam Karma Triumph", "ষষ্ঠ শনি — নিঃস্বার্থ কর্মের জয়", "छठे शनि — निष्काम कर्म से विजय"),
        (
            "Others may rarely thank you for favors (#670); act selflessly without expectation and your resilience quietly defeats every obstacle.",
            "যতই উপকার করুন, মানুষের কৃতজ্ঞতা কম পেতে পারেন; প্রত্যাশা ছাড়াই নিঃস্বার্থভাবে কাজ করলে শত্রু ও বাধা পরাস্ত হবে।",
            "दूसरों की भलाई करने पर भी धन्यवाद कम मिल सकता है; बिना अपेक्षा के निष्काम सेवा से आप अजेय रहते हैं।",
        ),
    ),
    ("Saturn", 8): (
        "sutra_8th_saturn_reconciliation",
        "Siddh Sutra #671",
        ("8th House Saturn — Quick Reconciliation in Marriage", "অষ্টম শনি — দাম্পত্য মান-অভিমান দ্রুত মেটানো", "आठवें शनि — जीवनसाथी की नाराजगी शीघ्र सुलझाना"),
        (
            "Avoid letting silent sulking linger in marriage (#671)—initiate warm reconciliation promptly rather than waiting.",
            "জীবনসঙ্গীর ওপর অভিমান দীর্ঘস্থায়ী হতে দেবেন না; নিজে থেকেই দ্রুত মিটমাট করে নিন।",
            "जीवनसाथी से नाराजगी को लंबा न खींचें और संवाद के माध्यम से शीघ्र सुलह कर लें।",
        ),
    ),
    ("Saturn", 9): (
        "sutra_9th_saturn_vehicle_name",
        "Siddh Sutra #672",
        ("9th House Saturn — Vehicle Registration Caution", "নবম শনি — যানবাহনের মালিকানা ও গৃহশান্তি", "नवम शनि — वाहन पंजीकरण व पारिवारिक शांति"),
        (
            "Buying vehicles strictly in your own name can stir household disputes (#672); consider auspicious muhurat or joint family registration.",
            "নিজের নামে গাড়ি কিনলে সংসারে মতবিরোধের যোগ থাকতে পারে; পরিবারের অন্য সদস্যের নামে বা শুভ মুহূর্ত দেখে কিনুন।",
            "स्वयं के नाम पर वाहन लेने से घर में विवाद हो सकता है; शुभ मुहूर्त व पारिवारिक सहमति से निर्णय लें।",
        ),
    ),
    ("Saturn", 11): (
        "sutra_11th_saturn",
        "Siddh Sutra #673, #674, #694",
        ("11th House Saturn — Lending Caution & Spouse Trust", "একাদশ শনি — নগদ ধার সতর্কতা ও আস্থা", "एकादश शनि — उधार सावधानी व विश्वास"),
        (
            "Cash lent out without documentation recovers slowly (#694); keep financial dealings formal and guard against groundless suspicion (#673).",
            "কাউকে নগদ টাকা ধার দিলে ফেরত পেতে দেরি হতে পারে; লিখিত হিসাব বজায় রাখুন এবং দাম্পত্যে অকারণ সন্দেহ ত্যাগ করুন।",
            "दिया गया नकद पैसा आसानी से वापस नहीं मिलता; लेन-देन लिखित रखें और जीवनसाथी पर अनावश्यक संदेह न करें।",
        ),
    ),
    ("Saturn", 12): (
        "sutra_12th_saturn_foreign_punctual",
        "Siddh Sutra #48, #675, #695",
        ("12th House Saturn — Foreign Earnings & Punctuality Habit", "দ্বাদশ শনি — বিদেশ থেকে আয় ও সময়ের অনুশাসন", "द्वादश शनि — विदेश से आय व समय पालन"),
        (
            "Strong earning link with MNCs, export, or distant places (#48); start 20 minutes early for social functions since Saturn delays arrivals (#695).",
            "বিদেশ, MNC বা দূরবর্তী স্থান থেকে আয়ের যোগ প্রবল; যেকোনো অনুষ্ঠানে ২০ মিনিট আগে বেরোনো অভ্যাস করুন।",
            "विदेश, MNC या जन्मस्थान से दूर कार्यों से आय के प्रबल योग हैं; हर कार्यक्रम में समय से पहले निकलने की आदत डालें।",
        ),
    ),
    ("Rahu", 1): (
        "sutra_1st_rahu_hair_aura",
        "Siddh Sutra #89",
        ("1st House Rahu — Distinctive Aura & Dense Hair", "লগ্নে রাহু — স্বতন্ত্র ব্যক্তিত্ব ও ঘন-ঢেউখেলানো চুল", "लग्न में राहु — विशिष्ट प्रभाव व घने/लहरदार बाल"),
        (
            "Noticeably thick, wavy, or distinctive hair and an intriguing presence (#89); keep health diagnostics thorough.",
            "ঘন বা ঢেউখেলানো চুল এবং আকর্ষণীয় স্বতন্ত্র উপস্থিতি থাকে; স্বাস্থ্যের পরীক্ষা-নিরীক্ষায় অবহেলা করবেন না।",
            "सिर के बाल सामान्य से घने या लहरदार होते हैं और व्यक्तित्व विशिष्ट दिखता है; स्वास्थ्य जांच समय पर कराएँ।",
        ),
    ),
    ("Rahu", 2): (
        "sutra_2nd_rahu_truth_glasses",
        "Siddh Sutra #88, #449, #666",
        ("2nd House Rahu — Blameless Speech & Eyewear Choice", "দ্বিতীয় রাহু — সত্যবাদিতা, বাণী সংযম ও ছোট ফ্রেমের চশমা", "द्वितीय राहु — वाणी संयम, सत्य व छोटे फ्रेम का चश्मा"),
        (
            "Speak gently and honestly without exaggeration or harsh slang (#88, #666), and choose compact eyewear frames if wearing glasses (#449).",
            "অতি-কড়া বা অসংযত কথা এবং বাড়িয়ে বলা এড়িয়ে চলুন; চশমা পরলে ছোট ফ্রেম ব্যবহার করা শ্রেয়।",
            "तीखी या अतिशयोक्तिपूर्ण भाषा से बचें; यदि चश्मा पहनते हों तो बड़े की बजाय छोटे फ्रेम का चश्मा चुनें।",
        ),
    ),
    ("Rahu", 8): (
        "sutra_8th_rahu_inlaws",
        "Siddh Sutra #74",
        ("8th House Rahu — Measured In-Law Boundaries", "অষ্টম রাহু — শ্বশুরবাড়ির সাথে পরিমিত সম্পর্ক", "आठवें राहु — ससुराल पक्ष के साथ संतुलित दूरी"),
        (
            "Misunderstandings with in-laws arise easily (#74); cordial formality and clear boundaries keep peace intact.",
            "শ্বশুরবাড়ির সাথে মতানৈক্য বা ভুল বোঝাবুঝি এড়াতে সৌজন্যমূলক দূরত্ব ও স্পষ্টতা বজায় রাখুন।",
            "ससुराल पक्ष से गलतफहमी या अनबन की संभावना रहती है; सौहार्दपूर्ण स्पष्टता व मर्यादित सीमा बनाए रखें।",
        ),
    ),
    ("Rahu", 9): (
        "sutra_9th_rahu_horizons",
        "Siddh Sutra #230-231",
        ("9th House Rahu — Unconventional Marriage & Wide Horizons", "নবম রাহু — প্রথার বাইরে বিবাহ ও সুদূর ভাগ্যযোগ", "नवम राहु — सीमाओं से परे विवाह व दूरस्थ भाग्य"),
        (
            "Favors inter-cultural/unconventional alliance or study beyond narrow traditions; broadened global worldview lifts fortune (#231).",
            "ভিন্ন সংস্কৃতি, দূরবর্তী অঞ্চল বা প্রচলিত ছকের বাইরে গিয়ে বিবাহ ও উচ্চশিক্ষায় ভাগ্য খোলার প্রবণতা থাকে (#২৩১)।",
            "अपनी परंपरा/क्षेत्र से भिन्न या दूरस्थ परिवेश में विवाह और उच्च प्रगति का प्रबल योग बनता है (#231)।",
        ),
    ),
    ("Rahu", 12): (
        "sutra_12th_rahu_dental_youth",
        "Siddh Sutra #43",
        ("12th House Rahu — Preventive Dental Hygiene", "দ্বাদশ রাহু — দাঁত ও মৌখিক স্বাস্থ্যের যত্ন", "द्वादश राहु — दंत स्वास्थ्य सावधानी"),
        (
            "Highlights dental sensitivity especially around late teens (ages 17–18) and later rest cycles (#43); maintain consistent oral care.",
            "বিশেষত ১৭-১৮ বছর বয়সে দাঁতের সমস্যা দেখা দিতে পারে; নিয়মিত দন্তপরিচর্যা জরুরি।",
            "विशेषकर 17–18 वर्ष के आसपास दांतों की समस्या का योग बनता है; नियमित दंत देखभाल रखें।",
        ),
    ),
    ("Ketu", 1): (
        "sutra_1st_ketu_mark_mama",
        "Siddh Sutra #452, #609",
        ("1st House Ketu — Forehead Mark & Maternal Uncle Tact", "লগ্নে কেতু — কপালে তিল/দাগ ও মামার বাড়ির সাথে ভারসাম্য", "लग्न में केतु — माथे पर चिह्न व मामा पक्ष से संतुलन"),
        (
            "Often accompanied by a birthmark, mole, or scar near the forehead/eyebrows (#609); maternal uncle's household faces tests (#452).",
            "কপাল বা ভ্রূর কাছে তিল বা পুরনো চোটের দাগ থাকতে পারে; মামার পরিবারের বিষয়ে অতিরিক্ত জড়িয়ে না পড়াই ভালো।",
            "माथे या भौंहों के पास जन्मजात तिल/निशान हो सकता है; मामा पक्ष के विवादों से उचित दूरी शांति देती है।",
        ),
    ),
    ("Ketu", 2): (
        "sutra_2nd_ketu_eating_neck",
        "Siddh Sutra #629, #673",
        ("2nd House Ketu — Small Frequent Meals & Neck Simplicity", "দ্বিতীয় কেতু — অল্প পরিমাণে বারবার আহার ও গলার সরলতা", "द्वितीय केतु — थोड़ा-थोड़ा भोजन व गले में सादगी"),
        (
            "Prefers smaller, frequent portions over heavy single sittings (#629) and feels naturally uneasy with heavy chains around the throat (#673).",
            "একবারে পেট ভরে খাওয়ার বদলে অল্প করে বারবার খেতে ভালোবাসেন এবং গলায় ভারী চেইন বা গয়না পরতে অস্বস্তি বোধ করেন।",
            "एक बार में भरपेट के बजाय थोड़ा-थोड़ा भोजन पसंद करते हैं और गले में आभूषण या चेन पहनना कम भाता है।",
        ),
    ),
    ("Ketu", 4): (
        "sutra_4th_ketu_lobby",
        "Siddh Sutra #668",
        ("4th House Ketu — Lobby Entry Home Layout", "চতুর্থ কেতু — লবি বা খোলা প্রবেশদ্বারযুক্ত গৃহ", "चतुर्थ केतु — लॉबी से प्रवेश वाला घर"),
        (
            "Residences typically feature a distinct foyer, veranda, or lobby before the main living space (#668).",
            "বসবাসের বাড়িতে মূল ঘরের আগে একটি পৃথক লবি, বারান্দা বা প্রবেশপথ থাকার প্রবণতা থাকে।",
            "निवास स्थान में मुख्य कमरे से पहले खुली लॉबी या बरामदे जैसा प्रवेश क्षेत्र पाया जाता है।",
        ),
    ),
    ("Ketu", 7): (
        "sutra_7th_ketu",
        "Siddh Sutra #72",
        ("7th House Ketu — Emotional Detachment", "সপ্তম কেতু — সম্পর্কে বিচ্ছিন্নতা বোধ", "सप्तम केतु — रिश्तों में अलगाव भाव"),
        (
            "Conscious communication bridges periods of emotional distance or detachment in partnership (#72).",
            "সঙ্গীর সাথে খোলামেলা সংযোগ বজায় রাখলে সম্পর্কে দূরত্ব বা একাকীত্বের অনুভূতি দূর হয়।",
            "जीवनसाथी के साथ संवाद बनाए रखें ताकि रिश्ते में अलगाव या कटाव की भावना न आए।",
        ),
    ),
    ("Ketu", 8): (
        "sutra_8th_ketu_inlaws_dogs",
        "Siddh Sutra #395, #621",
        ("8th House Ketu — In-Law Calm & Gentle Care of Dogs", "অষ্টম কেতু — শ্বশুরবাড়ির মনস্তাপ শান্তি ও সারমেয় সতর্কতা", "आठवें केतु — ससुराल तनाव व श्वान सावधानी"),
        (
            "May cause friction with in-laws (#395) and unease around stray dogs (#621); feeding sweet roti to dogs gently appeases Ketu.",
            "শ্বশুরবাড়ি থেকে মানসিক অস্বস্তি ও কুকুরের প্রতি ভয় থাকতে পারে; কুকুরকে মিষ্টি রুটি দিলে কেতু শান্ত হয়।",
            "ससुराल पक्ष से मानसिक तनाव व कुत्तों से घबराहट हो सकती है; कुत्ते को मीठी रोटी खिलाना शुभ उपाय है।",
        ),
    ),
}

# ---------------------------------------------------------------------------
# 11th House Planet -> Spouse Enjoyment Style (Rule #601)
# ---------------------------------------------------------------------------
H11_SPOUSE_PREFERENCE: dict[str, TriText] = {
    "Sun": (
        "Royal ambience, current affairs, classic cinema, heritage culture, and inspiring leadership content (#601).",
        "রাজকীয় পরিবেশ, সংবাদ/রাজনীতি, ক্লাসিক চলচ্চিত্র ও প্রভাবশালী ব্যক্তিদের বিষয়ে আগ্রহ (#601)।",
        "शाही जीवनशैली, राजनीति/न्यूज, क्लासिक फिल्में और प्रतिष्ठित व्यक्तित्वों में रुचि (#601)।",
    ),
    "Moon": (
        "Waterfront travel, culinary art, romantic music, emotional cinema, and heartfelt conversation (#601).",
        "জলাশয়ের ধারে ভ্রমণ, রান্না, রোমান্টিক গান-সিনেমা ও আবেগঘন কথাবার্তা (#601)।",
        "नदी/झरनों की यात्रा, कुकिंग, संगीत, रोमांटिक फिल्में और भावुक संवाद (#601)।",
    ),
    "Mars": (
        "Sports, fitness workouts, adventure drives, action cinema, and lively outdoor competition (#601).",
        "খেলাধুলা, শরীরচর্চা, ড্রাইভিং, অ্যাকশন মুভি ও অ্যাডভেঞ্চার স্পোর্টস (#601)।",
        "खेलकूद, जिम/फिटनेस, ड्राइविंग, एक्शन फिल्में और प्रतिस्पर्धात्मक खेल (#601)।",
    ),
    "Mercury": (
        "Witty banter, comedy shows, reading, gadgets, board games, and lively social conversation (#601).",
        "হাস্যরস ও কমেডি, বই পড়া, গ্যাজেট, ইনডোর গেমস ও আড্ডা (#601)।",
        "कॉमेडी शो, पुस्तकें, गैजेट्स, बोर्ड गेम्स और हल्की-फुल्की गपशप (#601)।",
    ),
    "Jupiter": (
        "Wisdom talks, heritage documentaries, spiritual retreats, mentoring, and uplifting philosophy (#601).",
        "জ্ঞানমূলক আলোচনা, ঐতিহাসিক তথ্যচিত্র, আধ্যাত্মিক ভ্রমণ ও সৎ পরামর্শ (#601)।",
        "प्रेरक व्याख्यान, आध्यात्मिक यात्रा, इतिहास संबंधी कार्यक्रम व ज्ञान चर्चा (#601)।",
    ),
    "Venus": (
        "Modern fashion, concerts, stylish interiors, fine dining, curated shopping, and romantic art (#601).",
        "ফ্যাশন, কনসার্ট, ইন্টিরিয়র সাজসজ্জা, ভালো রেস্তোরাঁ ও শপিং (#601)।",
        "फैशन, संगीत कार्यक्रम, सजावट, लजीज भोजन व आधुनिक शॉपिंग (#601)।",
    ),
    "Saturn": (
        "Vintage classics, history, quiet nature retreats, structured hobbies, and unhurried solitude (#601).",
        "পুরনো দিনের ক্লাসিক গান-সিনেমা, ইতিহাস, শান্ত প্রকৃতি ও নিরিবিলি সময় (#601)।",
        "पुराने क्लासिक गीत/सिनेमा, इतिहास, शांत स्थान और एकांत में रचनात्मक समय (#601)।",
    ),
    "Rahu": (
        "Suspense thrillers, streaming OTT platforms, gaming, global cinema, and cutting-edge tech (#601).",
        "সাসপেন্স থ্রিলার, ওটিটি সিরিজ, গেমিং, বিদেশি সিনেমা ও আধুনিক প্রযুক্তি (#601)।",
        "सस्पेंस-थ्रिलर, ओटीटी प्लेटफॉर्म, गेमिंग, विदेशी संस्कृति और नई तकनीक (#601)।",
    ),
    "Ketu": (
        "Minimal noise, meditative nature walks, puzzles/mysteries, and tranquil spiritual spaces (#601).",
        "কোলাহলমুক্ত প্রকৃতি, ধ্যান, ধাঁধা ও শান্ত আধ্যাত্মিক পরিবেশ (#601)।",
        "शांतिपूर्ण प्रकृति, ध्यान, पहेलियाँ और शांत आध्यात्मिक वातावरण (#601)।",
    ),
}

# ---------------------------------------------------------------------------
# 4th House Planet -> Home & Neighborhood Profile (Rule #584)
# ---------------------------------------------------------------------------
H4_HOME_PROFILE: dict[str, TriText] = {
    "Sun": (
        "East-leaning light-filled dwelling near civic/administrative hubs or temples; keep ego gentle at home (#584).",
        "পূর্বমুখী আলো-বাতাসযুক্ত বাড়ি, সরকারি প্রতিষ্ঠান/মন্দির বা বড় রাস্তার পাশে (#584)।",
        "पूर्व दिशा की ओर खुला प्रकाशमान घर, प्रशासनिक भवन, मुख्य सड़क या मंदिर के समीप (#584)।",
    ),
    "Moon": (
        "North/North-West home near water bodies, wells, or tanks; watch minor wall dampness or periodic relocations (#584).",
        "উত্তর/বায়ব্য দিক বা জলাশয়ের কাছে শান্ত বাড়ি; ঘরের সিলন বা বাসা বদলের যোগ থাকতে পারে (#584)।",
        "उत्तर/वायव्य दिशा या जल स्रोत के पास शांत निवास; सीलन या स्थान बदलाव का ध्यान रखें (#584)।",
    ),
    "Mars": (
        "South-leaning brick/reddish strong structure near police, power, or workshop hubs; manage kitchen fire safety (#584).",
        "দক্ষিণমুখী দৃঢ় ইটের বাড়ি; পুলিশ/বিদ্যুৎ কেন্দ্র বা ওয়ার্কশপের কাছে হতে পারে—অগ্নি ও কলহ সতর্কতা রাখুন (#584)।",
        "दक्षिण दिशा व मजबूत ईंट-पत्थर का मकान; पुलिस, ट्रांसफार्मर या वर्कशॉप के पास संभव—अग्नि व विवाद सावधानी (#584)।",
    ),
    "Mercury": (
        "North-facing home filled with books, greenery, and study warmth near schools, libraries, or markets (#584).",
        "উত্তরমুখী বই-পত্র ও সবুজে ভরা বাড়ি, স্কুল-লাইব্রেরি বা বাজারের কাছাকাছি (#584)।",
        "उत्तर दिशा का पुस्तकों व हरियाली से भरा घर, स्कूल, पुस्तकालय या बाजार क्षेत्र के समीप (#584)।",
    ),
    "Jupiter": (
        "Spacious North-East oriented sanctuary with a serene prayer altar near educational or reputable areas (#584).",
        "ঈশান কোণপ্রধান বড় ও পবিত্র গৃহপরিবেশ, মন্দির বা শিক্ষাপ্রতিষ্ঠানের কাছাকাছি (#584)।",
        "ईशान कोण प्रधान विशाल व पवित्र घर, सुंदर पूजा स्थान तथा प्रतिष्ठित या मंदिर क्षेत्र के निकट (#584)।",
    ),
    "Venus": (
        "South-East accented stylish interior with modern art and comfort near bustling boutiques or markets (#584).",
        "আগ্নেয় কোণপ্রধান সুসজ্জিত আধুনিক গৃহ ও বিলাসবহুল সাজসজ্জা, বাজার বা শিল্পকেন্দ্রের কাছে (#584)।",
        "आग्नेय कोण प्रधान आधुनिक व कलात्मक सजावट वाला घर, मुख्य बाजार या कला केंद्र के समीप (#584)।",
    ),
    "Saturn": (
        "West-oriented older, grounded structure near quiet lanes or industrial/traditional neighborhoods; boost daylight (#584).",
        "পশ্চিমমুখী পুরনো ও মজবুত বাড়ি; ঘরে পর্যাপ্ত আলো ও পরিচ্ছন্নতা বজায় রাখুন (#584)।",
        "पश्चिम दिशा या पुरानी बस्ती/फैक्ट्री क्षेत्र के पास मजबूत पुराना मकान; पर्याप्त रोशनी व साफ-सफाई रखें (#584)।",
    ),
    "Rahu": (
        "South-West expansive or unusual architecture; inspect drainage, ventilation, and sub-floor foundations well (#584).",
        "নৈঋত কোণপ্রধান বড় বা ব্যতিক্রমী নকশার বাড়ি; বায়ু চলাচল ও নিকাশি ব্যবস্থা পরীক্ষা করে নিন (#584)।",
        "नैऋत्य कोण प्रधान बड़ा या अनोखे आकार का मकान; वेंटिलेशन और जल निकासी की नियमित जांच रखें (#584)।",
    ),
    "Ketu": (
        "Corner/compact spiritually quiet home near temples or clinics (#584); keep plumbing clear so dampness stays away.",
        "রাস্তার কোণের বাড়ি বা মন্দির/হাসপাতালের কাছাকাছি শান্ত গৃহ; ড্রেনেজ পরিষ্কার রাখুন (#584)।",
        "गली के कोने का घर या मंदिर/अस्पताल के पास शांत निवास; ड्रेनेज व सीलन साफ रखें (#584)।",
    ),
}

# ---------------------------------------------------------------------------
# Retrograde Planets Sutras (#619, #640-#647, #675)
# ---------------------------------------------------------------------------
RETROGRADE_SUTRAS: dict[str, tuple[str, str, TriText, TriText]] = {
    "Mars": (
        "sutra_retro_mars",
        "Siddh Sutra #641, #642",
        ("Retrograde Mars — Sibling Tact & Karmic Partnership", "বক্রী মঙ্গল — ভাইয়ের সাথে সংযম ও দাম্পত্য ধৈর্য", "वक्री मंगल — भाई-बहन सामंजस्य व कर्मिक दांपत्य"),
        (
            "Internalized Mars calls for conscious harmony with younger siblings and patient grace to resolve deep karmic bonds in marriage (#641–642).",
            "বক্রী মঙ্গলের প্রভাবে ছোট ভাইয়ের সাথে মতপার্থক্য এড়িয়ে চলুন এবং দাম্পত্য জীবনে ধৈর্যশীল সমঝোতা রাখুন।",
            "वक्री मंगल छोटे भाई के साथ वैचारिक दूरी या दांपत्य में कर्मिक परीक्षा लाता है; धैर्य व स्नेह से सामंजस्य बनाएं।",
        ),
    ),
    "Mercury": (
        "sutra_retro_mercury",
        "Siddh Sutra #619, #643",
        ("Retrograde Mercury — Sweet Words for Sisters & Daughters", "বক্রী বুধ — বোন ও কন্যার প্রতি মধুর বাণী", "वक्री बुध — बहन व बेटी के साथ मधुर संवाद"),
        (
            "Keep communication extra affectionate and supportive toward sisters, daughters, or sister-in-law so past-life accounts heal softly (#619, #643).",
            "বোন, মেয়ে বা ননদের সাথে কথায় সর্বদা মাধুর্য ও সহযোগিতা বজায় রাখুন—এতে সম্পর্ক সুরক্ষিত থাকে।",
            "बहन, बेटी या ननद के जीवन की चुनौतियों में संवेदनशील रहें और सदैव मधुर वाणी से रिश्ता निभाएँ।",
        ),
    ),
    "Jupiter": (
        "sutra_retro_jupiter",
        "Siddh Sutra #644, #675",
        ("Retrograde Jupiter — Discerning Wisdom & Caution Against Betrayal", "বক্রী বৃহস্পতি — বিলম্বিত গুরুকৃপা ও অন্ধবিশ্বাস ত্যাগ", "वक्री गुरु — परखकर विश्वास व 30+ के बाद सद्गुरु लाभ"),
        (
            "Tests teachers critically before trusting, often finding an authentic mentor around age 30–32; verify promises carefully to prevent betrayal (#644, #675).",
            "যে কাউকে সহজে বিশ্বাস করবেন না—যাচাই করে সিদ্ধান্ত নিন; ৩০-৩২ বছরের পর প্রকৃত পথপ্রদর্শক ও গুরুকৃপা লাভ হয়।",
            "हर ज्ञान को परखने की प्रवृत्ति होती है और प्रायः 30-32 वर्ष के बाद सच्चा मार्गदर्शन मिलता है; किसी पर अंधा भरोसा न करें।",
        ),
    ),
    "Venus": (
        "sutra_retro_venus",
        "Siddh Sutra #565, #645, #646",
        ("Retrograde Venus — Reconciling Deep Relational Expectations", "বক্রী শুক্র — সম্পর্কের অপ্রকাশিত প্রত্যাশা ও সুস্থতা", "वक्री शुक्र — रिश्तों में संवेदनशील अपेक्षाएँ व स्वास्थ्य"),
        (
            "Turns affection inward, creating high or unspoken relationship expectations; open vulnerability and female solidarity heal strain (#565, #645–646).",
            "সম্পর্কে অতিরিক্ত প্রত্যাশা বা ভুল বোঝাবুঝি এড়াতে মন খুলে কথা বলুন এবং নিজের ও নারীপক্ষের স্বাস্থ্যে যত্ন নিন।",
            "वक्री शुक्र से रिश्तों में अनकही अपेक्षाएँ या असंतोष रह सकता है; स्पष्ट संवाद व पारिवारिक सौहार्द लाभकारी है।",
        ),
    ),
    "Saturn": (
        "sutra_retro_saturn",
        "Siddh Sutra #439, #640, #647",
        ("Retrograde Saturn — Thorough Rework, Elder Sibling & Eldest Child Care", "বক্রী শনি — দ্বিগুণ পরিশ্রম ও বড় সন্তান/দাদার যত্ন", "वक्री शनि — अतिरिक्त कर्म व ज्येष्ठ संतान/बड़े भाई का ध्यान"),
        (
            "Work often requires double review or rework (#647), elder sibling harmony needs patience (#640), and extra support helps the eldest child (#439).",
            "কাজে পুনরাবৃত্তি ও বাড়তি পরিশ্রম হতে পারে; বড় ভাই ও জ্যেষ্ঠ সন্তানের প্রতি ধৈর্য ও সহায়তা বজায় রাখুন।",
            "करियर में कार्यों को दोहराना या अतिरिक्त श्रम करना पड़ सकता है; बड़े भाई व बड़ी संतान का विशेष सहयोग करें।",
        ),
    ),
}

# ---------------------------------------------------------------------------
# 12th from Saturn -> Pending Past-Life Karma Focus (Rule #560, #633)
# ---------------------------------------------------------------------------
PENDING_KARMA_BY_HOUSE: dict[int, TriText] = {
    1: ("self-discipline, humility, and personal health stewardship", "আত্মশৃঙ্খলা, নম্রতা ও নিজ স্বাস্থ্যের যত্ন", "आत्म-अनुशासन, विनम्रता व स्वास्थ्य संरक्षण"),
    2: ("truthful speech, nourishing family bonds, and ethical wealth", "সত্যবাদী বাণী, পারিবারিক ঐক্য ও সৎ উপার্জন", "मधुर व सत्य वाणी, कुटुंब सेवा व नैतिक धन"),
    3: ("courage, honest effort, and reconciling sibling ties", "সৎ সাহস, পরিশ্রম ও ভাই-বোনের সম্পর্ক রক্ষা", "निस्वार्थ पराक्रम व भाई-बहनों का सहयोग"),
    4: ("emotional peace, caring for mother, and keeping a calm home", "মায়ের সেবা, গৃহে শান্তি ও মানসিক প্রশান্তি", "माता की सेवा, गृह शांति व संतोष"),
    5: ("wise parenting, creative integrity, and sincere mantra study", "সন্তানের সঠিক শিক্ষা ও সৎ বুদ্ধির প্রয়োগ", "संतान संस्कार, ज्ञान व शुद्ध रचनात्मकता"),
    6: ("selfless service, debt freedom, and resolving rivalries calmly", "নিঃস্বার্থ সেবা, ঋণমুক্তি ও ক্ষমাশীলতা", "रोग-ऋण सेवा, क्षमा व निष्काम कर्म"),
    7: ("faithful partnership, honoring promises, and balanced compromise", "দাম্পত্য নিষ্ঠা, প্রতিশ্রুতি রক্ষা ও সমতা", "वैवाहिक निष्ठा, वादे निभाना व साझेदारी संतुलन"),
    8: ("overcoming fear, respecting ancestors/in-laws, and inner transformation", "ভয় জয়, পূর্বপুরুষ ও শ্বশুরবাড়ির সম্মান ও আত্মশুদ্ধি", "भय मुक्ति, पितृ सम्मान व आंतरिक रूपांतरण"),
    9: ("respecting gurus/father, pilgrimage, and living by dharma", "গুরু ও পিতার সম্মান এবং ধর্মপথে চলা", "गुरु-पिता का सम्मान, धर्म पालन व उच्च ज्ञान"),
    10: ("ethical career duty, fair authority, and social contribution", "সৎ কর্মনিষ্ঠা, ন্যায়সঙ্গত নেতৃত্ব ও সমাজসেবা", "नैतिक कर्म, कर्तव्य निष्ठा व लोक सेवा"),
    11: ("fulfilling friend commitments cleanly and transparent gains", "বন্ধুত্ব ও ন্যায্য সামাজিক দায়িত্ব রক্ষা", "मित्र धर्म निभाना व पारदर्शी लाभ"),
    12: ("charitable detachment, hospital seva, and spiritual release", "গোপন দান, সেবা ও আধ্যাত্মিক মুক্তি", "गुप्त दान, अस्पताल सेवा व आध्यात्मिक समर्पण"),
}

# ---------------------------------------------------------------------------
# Rahu 5th-from-House (illusory shortcut area) & Rahu-in-Sign deception (#23, #568)
# Ketu-in-Sign detachment (#569), Moon+7th manipulation (#606)
# ---------------------------------------------------------------------------
RAHU_5TH_ILLUSION: dict[int, TriText] = {
    1: ("personal identity, health habits & creative self-expression", "আত্মপরিচয়, সৃষ্টিশীলতা ও সিদ্ধান্ত", "आत्म-पहचान, रचनात्मकता व निर्णय"),
    2: ("unfair speculation or harsh/deceptive words in finance", "অর্থ-সঞ্চয় বা পরিবারে শর্টকাট ও মিথ্যা বর্জন", "कुटुंब, धन संचय व वाणी में छल-कपट से बचाव"),
    3: ("exaggeration in communication, contracts or sibling rivalry", "যোগাযোগ ও চুক্তিপত্রে অতিরঞ্জন ত্যাগ", "संचार, साहस व भाई-बहनों में दिखावे से बचाव"),
    4: ("short-cuts in property, home peace or maternal expectations", "সম্পত্তি, গৃহসুখ ও মায়ের সাথে স্বচ্ছতা", "संपत्ति, माता व वाहन मामलों में स्पष्टता"),
    5: ("illusion in romance, speculation or impulsive offspring plans", "প্রেম, শেয়ার বা উচ্চাভিলাষে মোহ ত্যাগ", "प्रेम, सट्टा व संतान योजनाओं में भ्रम से बचाव"),
    6: ("workplace politics or cutting ethical corners in competition", "কর্মস্থল ও প্রতিযোগিতায় রাজনীতি এড়ানো", "करियर प्रतिस्पर्धा व सेवा में राजनीति से बचाव"),
    7: ("unconventional shortcuts for sudden gains or risky partnerships", "হঠাৎ লাভ বা সম্পর্কে অনৈতিক প্রলোভন ত্যাগ", "अनैतिक संबंधों या त्वरित लाभ के प्रलोभन से बचाव"),
    8: ("secretive spending, hidden risks or overstepping moral bounds", "গোপন খরচ ও আইনি ঝুঁকিতে সংযম", "गुप्त खर्च, कानूनी जोखिम व मर्यादा उल्लंघन से बचाव"),
    9: ("ostentatious religiosity or hollow image-building", "ধর্ম বা ভাগ্যের নামে অহেতুক দেখানোপনা ত্যাগ", "धर्म या प्रतिष्ठा के नाम पर दिखावे से बचाव"),
    10: ("compromising truth for quick status or wealth hoarding", "পদমর্যাদা বা অর্থের লোভে অসত্য বর্জন", "करियर में पद या धन हेतु असत्य से बचाव"),
    11: ("clever manipulation among friends or social-media personas", "বন্ধু ও সোশ্যাল মিডিয়ায় চতুরতা বর্জন", "मित्र समूह व नेटवर्क में चालाकी से बचाव"),
    12: ("evasive illusions regarding home, rest, or quiet obligations", "বিশ্রাম, গৃহশান্তি ও দায়িত্বে অস্পষ্টতা বর্জন", "गृह सुख, माता व गुप्त दायित्वों में भ्रम से बचाव"),
}

KETU_DETACHMENT_BY_SIGN: dict[int, TriText] = {
    1: ("detachment from ego-driven assertion; trust calm inner conviction (#569)", "অহংবোধ থেকে নির্লিপ্ততা ও অন্তরের শান্ত বিশ্বাস (#569)", "अहंकार व जल्दबाजी से वैराग्य; शांत आत्मविश्वास (#569)"),
    2: ("non-attachment to hoarding luxury; focus on soulful value (#569)", "ভৌতিক বিলাসিতা থেকে নির্লিপ্ততা ও সরল সঞ্চয় (#569)", "भौतिक विलासिता से वैराग्य; सात्विक धन दृष्टि (#569)"),
    3: ("selective withdrawal from idle chatter; deep research skill (#569)", "নিরর্থক আড্ডা থেকে দূরত্ব ও গভীর গবেষণা (#569)", "व्यर्थ संवाद से दूरी व गहन अध्ययन की प्रवृत्ति (#569)"),
    4: ("restless longing beyond hometown; peace via meditation (#569)", "জন্মস্থানের বাইরে শান্তি খোঁজা ও ধ্যানে স্থিরতা (#569)", "घर से दूर रहने का भाव; ध्यान से मानसिक शांति (#569)"),
    5: ("detachment from applause or status; authentic quiet dignity (#569)", "প্রদর্শনী ও প্রশংসার মোহ ত্যাগ ও নীরব মর্যাদা (#569)", "नाम-प्रसिद्धि के मोह से दूरी व सहज गरिमा (#569)"),
    6: ("unconventional attitude toward daily routine and service (#569)", "দৈনন্দিন কাজের চিরাচরিত ছক থেকে আলাদা দৃষ্টিভঙ্গি (#569)", "दैनिक दिनचर्या व सेवा में अलग दृष्टिकोण (#569)"),
    7: ("periodic independence inside marriage/business partnerships (#569)", "দাম্পত্য বা অংশীদারিতে মাঝেমধ্যে একাকীত্বের বোধ (#569)", "साझेदारी व दांपत्य में स्वतंत्रता व वैराग्य का भाव (#569)"),
    8: ("intense intuitive pull toward mysticism, occult & healing (#569)", "গূঢ় বিদ্যা, জ্যোতিষ ও আত্মিক অনুসন্ধানে গভীর আকর্ষণ (#569)", "गूढ़ विज्ञान, ज्योतिष व आध्यात्मिक शोध में गहराई (#569)"),
    9: ("questioning dogma to seek personal spiritual truth (#569)", "প্রথাগত অন্ধবিশ্বাসের বদলে গভীর দর্শন অন্বেষণ (#569)", "रूढ़िवादिता से परे सत्य दर्शन की खोज (#569)"),
    10: ("non-attachment to corporate titles; quest for meaningful work (#569)", "কেবল পদমর্যাদার বদলে অর্থবহ কর্মপথে আগ্রহ (#569)", "केवल पद से वैराग्य; सार्थक व स्वतंत्र कर्मपथ (#569)"),
    11: ("feeling inward solitude even in large social circles (#569)", "বড় ভিড়েও অন্তরে নিভৃত চিন্তা ও একাকীত্ব (#569)", "भीड़ में भी आंतरिक एकांत व व्यापक दृष्टि (#569)"),
    12: ("strong attraction toward meditation, dreams & moksha (#569)", "ধ্যান, স্বপ্ন ও আধ্যাত্মিক মুক্তির প্রতি গভীর টান (#569)", "ध्यान, अंतर्ज्ञान और मोक्ष मार्ग की ओर गहरा झुकाव (#569)"),
}

# ---------------------------------------------------------------------------
# First-letter Acoustic / Name-Initial Sutras (#470-#513, #648)
# ---------------------------------------------------------------------------
NAME_INITIAL_SUTRAS: dict[str, tuple[str, TriText, TriText]] = {
    "B": ("Siddh Sutra #477", ("Initial 'B' — Heart-Centered Relationship Arc", "নামের আদ্যক্ষর 'B' — সম্পর্ক ও আবেগকেন্দ্রিক জীবন", "नामाक्षर 'B' — प्रेम और संबंध केंद्रित जीवन"), ("Life choices revolve deeply around affection, loyalty, and family harmony.", "জীবনের বড় সিদ্ধান্ত ভালোবাসা, পরিবার ও সম্পর্কের টানে পরিচালিত হয়।", "जीवन के मुख्य अनुभव प्रेम, जुड़ाव और पारिवारिक संबंधों के इर्द-गिर्द घूमते हैं।")),
    "C": ("Siddh Sutra #489-490", ("Initial 'C' — Resonant Voice & Lunar Mood Tides", "নামের আদ্যক্ষর 'C' — ভারী কণ্ঠস্বর ও আবেগিক ওঠানামা", "नामाक्षर 'C' — प्रभावशाली वाणी व चंद्रमा सम मूड"), ("Distinctive voice resonance with quick shifts between cheerfulness and deep reflection.", "কণ্ঠে স্বতন্ত্র গাম্ভীর্য থাকে এবং আনন্দের পরই গভীর গম্ভীরতা আসে।", "वाणी में विशेष आकर्षण/वजन होता है और मन पल में प्रसन्न व अगले पल गंभीर हो जाता है।")),
    "D": ("Siddh Sutra #482-484", ("Initial 'D' — Retentive Mind & Hairline Wall Checks", "নামের আদ্যক্ষর 'D' — তীক্ষ্ণ স্মৃতি ও দেওয়ালের ফাটল নজর", "नामाक्षर 'D' — तीव्र स्मृति व दीवारों की मरम्मत"), ("Retains past memories vividly and solves problems fast; repair minor wall cracks promptly.", "অতীতের কথা সহজে ভোলেন না ও মস্তিষ্ক দ্রুত কাজ করে; বাড়ির দেওয়ালে ফাটল দ্রুত মেরামত করুন।", "स्मरण शक्ति व विचार गति अत्यंत तीव्र रहती है; घर की दीवारों की दरारें तुरंत ठीक कराएँ।")),
    "E": ("Siddh Sutra #496-498", ("Initial 'E' — Heritage Pride & Autonomous Variety", "নামের আদ্যক্ষর 'E' — সংস্কৃতি-প্রেম ও স্বাধীন কর্মশৈলী", "नामाक्षर 'E' — संस्कृति जुड़ाव व स्वतंत्र कार्यशैली"), ("Respects tradition yet thrives with autonomy and fresh intellectual challenges.", "ঐতিহ্যকে ভালোবাসেন কিন্তু কঠোর নিয়ন্ত্রণের চেয়ে স্বাধীন ও বৈচিত্র্যময় কাজে সাফল্য পান।", "संस्कृति से जुड़ाव रखते हुए स्वतंत्र और विविधतापूर्ण वातावरण में श्रेष्ठ प्रदर्शन करते हैं।")),
    "F": ("Siddh Sutra #510-511", ("Initial 'F' — Pure Intent & Life Balance Quest", "নামের আদ্যক্ষর 'F' — স্বচ্ছ উদ্দেশ্য ও ভারসাম্য সন্ধান", "नामाक्षर 'F' — साफ नीयत व जीवन संतुलन"), ("Well-intentioned and candid, continually balancing responsibility with calm.", "কারো ক্ষতি চান না, স্পষ্ট কথা বলেন এবং সারাজীবন দায়িত্ব ও শান্তির ভারসাম্য খোঁজেন।", "मन से किसी का बुरा नहीं चाहते और जीवन भर जिम्मेदारियों व शांति में संतुलन साधते हैं।")),
    "G": ("Siddh Sutra #495", ("Initial 'G' — Discerning Counsellor (Advise When Invited)", "নামের আদ্যক্ষর 'G' — বিচক্ষণ পরামর্শদাতা (যাচিত উপদেশ)", "नामाक्षर 'G' — निपुण सलाहकार (आमंत्रित परामर्श)"), ("Naturally insightful advisor; reserve guidance for people who genuinely ask and value it.", "পরামর্শদানে অত্যন্ত দক্ষ; কেবল কেউ আন্তরিকভাবে চাইলে তবেই উপদেশ দিলে সম্মান বাড়ে।", "सलाह देने में माहिर होते हैं; केवल मांगे जाने पर ही मार्गदर्शन देने से मान-सम्मान बढ़ता है।")),
    "H": ("Siddh Sutra #499-500", ("Initial 'H' — Clear Blueprint & Commercial Acumen", "নামের আদ্যক্ষর 'H' — স্পষ্ট লক্ষ্য ও ব্যবসায়িক বুদ্ধি", "नामाक्षर 'H' — स्पष्ट लक्ष्य व व्यापारिक समझ"), ("Sets structured goals and understands finance and negotiation instinctively.", "লক্ষ্য সম্পর্কে স্পষ্ট ধারণা ও সহজাত ব্যবসায়িক কৌশল আপনাকে স্বাবলম্বী করে।", "लक्ष्यों को लेकर स्पष्ट रहते हैं और जन्मजात व्यावहारिक व व्यापारिक समझ रखते हैं।")),
    "I": ("Siddh Sutra #472, #474", ("Initial 'I' — Intuitive Privacy & Deep Feeling", "নামের আদ্যক্ষর 'I' — অন্তর্দৃষ্টি ও ব্যক্তিগত পরিসর প্রিয়", "नामाक्षर 'I' — पूर्वाभास क्षमता व एकांत प्रियता"), ("Strong premonition and preference for quiet, autonomous focus; pause before reacting emotionally.", "আসন্ন ঘটনার পূর্বাভাস পান ও একান্তে কাজ করতে ভালোবাসেন; আবেগের মাথায় দ্রুত প্রতিক্রিয়া এড়ান।", "पूर्वाभास (सिक्स्थ सेंस) तेज होता है व प्राइवेसी पसंद करते हैं; भावुक होकर प्रतिक्रिया देने से बचें।")),
    "J": ("Siddh Sutra #475, #488", ("Initial 'J' — Non-Stop Strategist & Gut/Knee Care", "নামের আদ্যক্ষর 'J' — সক্রিয় পরিকল্পনা ও পা/হজমের যত্ন", "नामाक्षर 'J' — निरंतर योजना व पाचन/घुटनों की देखभाल"), ("Active, future-planning mind; support digestion (acidity care) and knee mobility.", "মস্তিষ্কে সবসময় নতুন পরিকল্পনা চলে; গ্যাস-অম্বল ও পায়ের/হাঁটুর যত্ন নিন।", "दिमाग में हमेशा नया प्लान चलता रहता है; पेट/एसिडिटी और घुटनों के स्वास्थ्य का ध्यान रखें।")),
    "K": ("Siddh Sutra #478", ("Initial 'K' — Direct Candor", "নামের আদ্যক্ষর 'K' — সরাসরি স্পষ্টবাদিতা", "नामाक्षर 'K' — सीधी स्पष्टवादिता"), ("Says what feels right immediately without hiding frustration; calm breathing preserves allies.", "রাগ বা বিরক্তি লুকিয়ে না রেখে সরাসরি বলে ফেলেন; শান্তভাবে কথা বললে সম্পর্ক অটুট থাকে।", "नाराजगी छिपाने के बजाय सीधे बोल देते हैं; संयमित संवाद से मित्र व सहयोगी जुड़े रहते हैं।")),
    "M": ("Siddh Sutra #473, #485-487", ("Initial 'M' — Strategic Depth & Upper-Back Relief", "নামের আদ্যক্ষর 'M' — কৌশলী মন ও কাঁধ-মাথার যত্ন", "नामाक्षर 'M' — रणनीतिक बुद्धि व ऊपरी पीठ/माइग्रेन सावधानी"), ("Layered, strategic thinker; stretch neck/upper back regularly and manage screen strain against headaches.", "গভীর কৌশলী মন; মানসিক চাপে ঘাড় বা উপরের পিঠে টান ও মাইগ্রেন এড়াতে স্ট্রেচিং ও বিশ্রাম নিন।", "गहरी रणनीतिक सोच होती है; तनाव बढ़ने पर ऊपरी पीठ/कंधे में जकड़न व माइग्रेन से बचाव हेतु विश्राम करें।")),
    "N": ("Siddh Sutra #473, #501-502", ("Initial 'N' — Fast Learner & Overthinking Check", "নামের আদ্যক্ষর 'N' — দ্রুত শিক্ষার্থী ও চিন্তা-শৃঙ্খলা", "नामाक्षर 'N' — त्वरित सीख व अति-चिंतन नियंत्रण"), ("Picks up skills fast though wisdom matures via experience; avoid migraine-triggering rumination.", "যেকোনো কাজ দ্রুত শিখে নেন; অতিরিক্ত চিন্তা ও মাথাব্যথা কমাতে মেডিটেশন উপকারী।", "कौशल तेजी से सीखते हैं और अनुभव से परिपक्व होते हैं; ओवरथिंकिंग व माइग्रेन से बचाव करें।")),
    "O": ("Siddh Sutra #507-509", ("Initial 'O' — Advisory Voice & Firm Boundaries", "নামের আদ্যক্ষর 'O' — বাচিক প্রভাব ও দৃঢ় সীমারেখা", "नामाक्षर 'O' — प्रभावशाली वाक् शक्ति व स्पष्ट सीमा"), ("Shines in advisory or speaking roles, values work autonomy, and closes doors permanently if betrayed.", "বক্তৃতা বা পরামর্শদানে উজ্জ্বল হন, কাজে হস্তক্ষেপ পছন্দ করেন না এবং বিশ্বাসে আঘাত পেলে সম্পর্ক চুকিয়ে দেন।", "संचार व परामर्श में सफल होते हैं, कार्य में हस्तक्षेप पसंद नहीं करते और आहत होने पर पूरी दूरी बना लेते हैं।")),
    "P": ("Siddh Sutra #29, #512-513", ("Initial 'P' — Resilient Fighter & Calm Dialogue", "নামের আদ্যক্ষর 'P' — লড়াকু মানসিকতা ও বিতর্ক এড়ানো", "नामाक्षर 'P' — जुझारू व्यक्तित्व व बहस से बचाव"), ("Natural fighter with quick wit; skip needless arguments (#29) to keep domestic harmony smooth (#512).", "স্বভাবজাত যোদ্ধা; অযথা তর্ক এড়িয়ে চললে মানসিক চাপ ও দাম্পত্য টানাপোড়েন কমে।", "जन्मजात जुझारू व कर्मठ होते हैं; व्यर्थ बहस से बचने से दांपत्य व मानसिक शांति बनी रहती है।")),
    "R": ("Siddh Sutra #479-480", ("Initial 'R' — Lifelong Learner & Quick-Cool Temper", "নামের আদ্যক্ষর 'R' — আজীবন শিক্ষার্থী ও ক্ষণস্থায়ী রাগ", "नामाक्षर 'R' — आजीवन विद्यार्थी व शीघ्र शांत क्रोध"), ("Always eager to acquire new knowledge; flashes of temper cool just as fast.", "আজীবন নতুন কিছু শিখতে ভালোবাসেন; রাগ দ্রুত এলেও তা বেশিক্ষণ থাকে না।", "उम्र बढ़ने पर भी कुछ नया सीखते रहते हैं; क्रोध जल्दी आने के साथ उतनी ही जल्दी शांत भी हो जाता है।")),
    "S": ("Siddh Sutra #481, #648", ("Initial 'S' — Self-Respect & South-Zone Balance", "নামের আদ্যক্ষর 'S' — দৃঢ় আত্মসম্মান ও দক্ষিণ দিকের ভারসাম্য", "नामाक्षर 'S' — स्वाभिमान व दक्षिण दिशा संतुलन"), ("Refuses servility and upholds dignity; keeping the home's South zone orderly boosts wealth.", "আত্মমর্যাদায় আপস করেন না; বাড়ির দক্ষিণ দিক পরিপাটি রাখলে আর্থিক উন্নতি বাড়ে।", "स्वाभिमान से समझौता नहीं करते; घर की दक्षिण दिशा व्यवस्थित रखने से धन समृद्धि बढ़ती है।")),
    "T": ("Siddh Sutra #491-492", ("Initial 'T' — Chunk Big Goals into Steady Milestones", "নামের আদ্যক্ষর 'T' — বড় লক্ষ্যকে ছোট ধাপে ভাগ করা", "नामाक्षर 'T' — बड़े कार्य को छोटे चरणों में पूर्ण करना"), ("Ambitious visions succeed best when broken into manageable daily steps, alongside gentle relational communication.", "বড় কাজ হাতে নিয়ে ছোট ছোট ধাপে সম্পন্ন করুন এবং সম্পর্কে সংবেদনশীল বোঝাপড়া রাখুন।", "बड़े प्रोजेक्ट्स को छोटे चरणों में बाँटकर पूरा करने से सफलता मिलती है; दांपत्य में संवाद कोमल रखें।")),
    "U": ("Siddh Sutra #503-504", ("Initial 'U' — Healing Magnet for Knowledge & Wealth", "নামের আদ্যক্ষর 'U' — জ্ঞান-ধন আকর্ষণ ও নিরাময় ক্ষমতা", "नामाक्षर 'U' — ज्ञान-धन आकर्षण व हीलर प्रवृत्ति"), ("Naturally attracts wisdom and abundance and excels in healing or problem-solving fields.", "স্বভাবতই জ্ঞান ও সম্পদ সঞ্চয় করেন এবং অন্যের কষ্ট বা সমস্যা দূর করার ক্ষমতা রাখেন।", "ज्ञान व धन स्वाभाविक रूप से संचित होता है तथा दूसरों की पीड़ा दूर करने की अद्भुत क्षमता रहती है।")),
    "V": ("Siddh Sutra #473, #505-506", ("Initial 'V' — Sharp Analyst & Refined Taste", "নামের আদ্যক্ষর 'V' — সূক্ষ্ম বিশ্লেষক ও রুচিশীল ব্যক্তিত্ব", "नामाक्षर 'V' — सूक्ष्म विश्लेषक व परिष्कृत शैली"), ("Scans details sharply with refined taste in attire; guard against over-analysis migraines.", "সূক্ষ্ম বিশ্লেষণ ক্ষমতা ও রুচিশীল পোশাকপ্রিয়তা থাকে; অতিরিক্ত ভাবনায় মাথাব্যথা এড়ান।", "तीव्र विश्लेषणात्मक बुद्धि व आकर्षक पहनावा पसंद होता है; अति-विश्लेषण व माइग्रेन से बचें।")),
    "Y": ("Siddh Sutra #476", ("Initial 'Y' — Weighty Spoken Word (Vaak Siddhi)", "নামের আদ্যক্ষর 'Y' — কথার বিশেষ শক্তি (বাক-সিদ্ধি)", "नामाक्षर 'Y' — वाणी प्रभाव (कही बातें सच होना)"), ("Words carry surprising prophetic weight (#476); consciously bless outcomes and speak constructively.", "আপনার বলা কথা অনেক সময় সত্য হয়ে যায়; তাই সর্বদা ইতিবাচক ও মঙ্গলজনক কথা বলুন।", "आपके कहे शब्द अक्सर सत्य साबित होते हैं; इसलिए सदैव शुभ और सकारात्मक वाणी का प्रयोग करें।")),
}

# ---------------------------------------------------------------------------
# Planetary Conjunction Pair Sutras (Siddh Jyotish Book #1–#704)
# ---------------------------------------------------------------------------
CONJUNCTION_PAIR_SUTRAS: tuple[tuple[str, str, str, str, TriText, TriText], ...] = (
    (
        "Sun",
        "Venus",
        "sutra_conj_sun_venus",
        "Siddh Sutra #228",
        ("Sun + Venus — Familiar Roots & Dignified Alliance", "সূর্য + শুক্র — পরিচিত পরিবেশে বিবাহ ও মর্যাদা", "सूर्य + शुक्र — परिचित परिवेश में विवाह व गरिमा"),
        (
            "Marriage partner often hails from your own hometown, cultural circle, or respected community network (#228).",
            "জীবনসঙ্গী নিজ শহর, সমমর্যাদার পরিবার বা পরিচিত সামাজিক পরিসরের মধ্য থেকে আসার প্রবল সম্ভাবনা থাকে (#২২৮)।",
            "जीवनसाथी अपने ही शहर, समाज या परिचित प्रतिष्ठित परिवेश से मिलने का प्रबल योग बनता है (#228)।",
        ),
    ),
    (
        "Venus",
        "Mercury",
        "sutra_conj_venus_mercury",
        "Siddh Sutra #189",
        ("Venus + Mercury — Playful Friendship in Marriage", "শুক্র + বুধ — হাসি-মজা ও বন্ধুত্বপূর্ণ দাম্পত্য", "शुक्र + बुध — हास्य-विनोद व मित्रवत दांपत्य"),
        (
            "Infuses partnership with wit, conversation, humor, and lively companionship rather than dry formality (#189).",
            "দাম্পত্য জীবন আনুষ্ঠানিকতার বদলে বন্ধুত্ব, রসিকতা ও প্রাণবন্ত কথোপকথনে ভরে থাকে (#১৮৯)।",
            "दांपत्य जीवन में औपचारिकता की जगह मित्रता, हंसी-मजाक और जीवंत संवाद बना रहता है (#189)।",
        ),
    ),
    (
        "Venus",
        "Rahu",
        "sutra_conj_venus_rahu",
        "Siddh Sutra #541",
        ("Venus + Rahu — Magnetic Charm & Aesthetic Appeal", "শুক্র + রাহু — স্বতন্ত্র আকর্ষণ ও আধুনিক রুচি", "शुक्र + राहु — विशिष्ट आकर्षण व सौंदर्य योग"),
        (
            "Gives distinctive facial/smile magnetism (often dimples #541) and modern taste in design, media, or hospitality.",
            "হাসিতে বা অভিব্যক্তিতে এক স্বতন্ত্র আকর্ষণ ও আধুনিক শিল্প-সৌন্দর্যবোধ তৈরি করে (#৫৪১)।",
            "चेहरे या मुस्कान में विशेष आकर्षण (अक्सर डिम्पल #541) और आधुनिक सौंदर्य/कला रुचि देता है।",
        ),
    ),
    (
        "Sun",
        "Saturn",
        "sutra_conj_sun_saturn",
        "Siddh Sutra #80",
        ("Sun + Saturn — Administrative Hub & Structured Authority", "সূর্য + শনি — প্রশাসনিক ক্ষেত্র ও রাজধানী-শহর যোগ", "सूर्य + शनि — प्रशासनिक क्षेत्र व राजधानी नगर योग"),
        (
            "Links career destiny toward state/capital cities, public administration, or major regulatory organizations (#80).",
            "কর্মজীবন রাজধানী শহর, বড় প্রশাসনিক কেন্দ্র বা সুসংগঠিত সরকারি/কর্পোরেট প্রতিষ্ঠানের দিকে টানে (#৮০)।",
            "करियर को राजधानी नगर, प्रशासनिक केंद्र या बड़े संस्थागत कार्यक्षेत्र की ओर प्रेरित करता है (#80)।",
        ),
    ),
    (
        "Saturn",
        "Ketu",
        "sutra_conj_saturn_ketu",
        "Siddh Sutra #90",
        ("Saturn + Ketu — Sacred Fairness Toward Helpers", "শনি + কেতু — অধস্তন ও সেবকদের প্রতি ন্যায়বোধ", "शनि + केतु — सहयोगियों व श्रमिकों के प्रति न्याय"),
        (
            "Treating domestic helpers, staff, and workers with unfailing dignity unlocks hidden protection and karmic grace (#90).",
            "কর্মচারী ও শ্রমজীবীদের প্রতি ন্যায় ও সম্মান বজায় রাখলে অদৃশ্য কর্মিক সুরক্ষা ও আশীর্বাদ মেলে (#৯০)।",
            "सेवकों, कर्मचारियों व श्रमिकों का पूरा सम्मान करने से प्रबल अदृश्य कर्मिक सुरक्षा मिलती है (#90)।",
        ),
    ),
    (
        "Mars",
        "Mercury",
        "sutra_conj_mars_mercury",
        "Siddh Sutra #542",
        ("Mars + Mercury — Fast Technical Wit & Nerve Relief", "মঙ্গল + বুধ — তীক্ষ্ণ যুক্তি ও স্নায়ু-মাংসপেশীর যত্ন", "मंगल + बुध — तीव्र तर्कशक्ति व नस-मांसपेशी देखभाल"),
        (
            "Produces razor-sharp debate, coding/engineering focus, and mechanical wit; pair with stretching for nerves & muscles (#542).",
            "যুক্তি ও প্রযুক্তিগত দক্ষতা প্রবল করে; পাশাপাশি স্নায়ু ও মাংসপেশী সচল রাখতে নিয়মিত স্ট্রেচিং করুন (#৫৪২)।",
            "तीक्ष्ण तर्क व तकनीकी बुद्धि देता है; साथ ही नसों व मांसपेशियों के स्वास्थ्य हेतु नियमित व्यायाम करें (#542)।",
        ),
    ),
    (
        "Sun",
        "Rahu",
        "sutra_conj_sun_rahu",
        "Siddh Sutra #132",
        ("Sun + Rahu — Orderly Workspace Focus", "সূর্য + রাহু — পরিচ্ছন্ন কর্মস্থল ও শৃঙ্খলা", "सूर्य + राहु — स्वच्छ कार्यस्थल व अनुशासन"),
        (
            "Clutter on desks or in rooms drains focus with Sun–Rahu; keeping surroundings visibly crisp immediately clarifies momentum (#132).",
            "টেবিল বা ঘর অগোছালো থাকলে মনোযোগ নষ্ট হয়; কর্মস্থল ও ঘর সর্বদা পরিপাটি রাখলে সাফল্যের পথ খোলে (#১৩২)।",
            "कार्यस्थल या कमरे में बिखराव रहने से प्रगति धीमी होती है; स्वच्छ और व्यवस्थित स्थान रखने से गति आती है (#132)।",
        ),
    ),
)

# ---------------------------------------------------------------------------
# 10th House Career & Business Selection Matrix
# ---------------------------------------------------------------------------
CAREER_FIELD_BY_PLANET: dict[str, TriText] = {
    "Sun": (
        "Government administration, public leadership, medicine, authoritative advisory, or senior executive management.",
        "সরকারি প্রশাসন, উচ্চ নেতৃত্ব, চিকিৎসা, নীতি-নির্ধারণ বা শীর্ষ নির্বাহী ব্যবস্থাপনা।",
        "सरकारी प्रशासन, उच्च नेतृत्व, चिकित्सा, नीति-निर्माण या वरिष्ठ प्रबंधन क्षेत्र।",
    ),
    "Moon": (
        "Hospitality, healthcare/nursing, dairy/liquids, HR/counseling, travel, and public-facing wellness industries.",
        "হসপিটালিটি, স্বাস্থ্যসেবা, তরল/খাদ্য বাণিজ্য, মানবসম্পদ, ভ্রমণ ও জনসংযোগ।",
        "हॉस्पिटैलिटी, स्वास्थ्य सेवा, तरल/खाद्य व्यापार, मानव संसाधन, पर्यटन और परामर्श।",
    ),
    "Mars": (
        "Engineering, software infrastructure, construction/real estate, defense, surgical/dental care, manufacturing, or sports.",
        "ইঞ্জিনিয়ারিং, সফটওয়্যার পরিকাঠামো, নির্মাণ/রিয়েল এস্টেট, প্রতিরক্ষা, শল্যচিকিৎসা বা ক্রীড়া।",
        "इंजीनियरिंग, तकनीकी निर्माण, रियल एस्टेट, रक्षा, सर्जरी, विनिर्माण या खेल जगत।",
    ),
    "Mercury": (
        "Analytics, software/AI engineering, chartered accountancy, commerce/trading, teaching, law, and digital media.",
        "অ্যানালিটিক্স, সফটওয়্যার/আইটি, চার্টার্ড অ্যাকাউন্টেন্সি, ব্যবসা, শিক্ষকতা, আইন ও ডিজিটাল মিডিয়া।",
        "एनालिटिक्स, सॉफ्टवेयर/IT, वित्त व सीए, व्यापार, शिक्षण, कानून एवं डिजिटल मीडिया।",
    ),
    "Jupiter": (
        "Advisory, wealth/banking, higher education, law/judiciary, spiritual/Vedic consulting, and institutional mentoring.",
        "উচ্চশিক্ষা, ব্যাংকিং/অর্থনীতি, আইন/বিচার, পরামর্শদান ও প্রতিষ্ঠান পরিচালনা।",
        "उच्च शिक्षा, बैंकिंग व वित्त, कानून, परामर्श, शिक्षण व संस्थागत मार्गदर्शन।",
    ),
    "Venus": (
        "Luxury retail, architecture/interior design, fashion, media/entertainment, beauty wellness, and automotive trade.",
        "লাক্সারি ব্যবসা, আর্কিটেকচার/ডিজাইন, ফ্যাশন, মিডিয়া-বিনোদন, ওয়েলনেস ও অটোমোবাইল।",
        "लग्जरी व्यापार, वास्तुकला/डिजाइन, फैशन, मीडिया-मनोरंजन, वेलनेस व वाहन व्यवसाय।",
    ),
    "Saturn": (
        "Heavy industry, structured IT systems, civic operations, law/compliance, logistics, and long-horizon asset building.",
        "বৃহৎ শিল্প, সুসংগঠিত আইটি সিস্টেম, আইন/কমপ্লায়েন্স, লজিস্টিকস ও দীর্ঘমেয়াদি সম্পদ নির্মাণ।",
        "उद्योग, सुव्यवस्थित IT सिस्टम, कानून/अनुपालन, लॉजिस्टिक्स एवं दीर्घकालिक निर्माण।",
    ),
    "Rahu": (
        "Global/MNC tech, cross-border digital business, aviation, research, disruptive startups, and specialized niche consulting.",
        "গ্লোবাল/এমএনসি টেক, আন্তর্জাতিক ডিজিটাল ব্যবসা, গবেষণা, স্টার্টআপ ও আধুনিক প্রযুক্তি।",
        "ग्लोबल/MNC टेक, अंतरराष्ट्रीय डिजिटल व्यापार, अनुसंधान, स्टार्टअप व विशेष परामर्श।",
    ),
    "Ketu": (
        "Deep research, astrology/occult sciences, medicine/diagnostics, spiritual teaching, coding architecture, and quality auditing.",
        "গভীর গবেষণা, জ্যোতিষ/আধ্যাত্মিক বিজ্ঞান, ডায়াগনস্টিক চিকিৎসা, অডিটিং ও আর্কিটেকচার।",
        "गहन शोध, ज्योतिष/अध्यात्म विज्ञान, चिकित्सा निदान, ऑडिटिंग व सॉफ्टवेयर आर्किटेक्चर।",
    ),
}

# ---------------------------------------------------------------------------
# Multi-rule (Planet, House) Siddh Sutras (#1–#704 uncovered complementary rules)
# ---------------------------------------------------------------------------
MULTI_PLANET_HOUSE_SUTRAS: dict[tuple[str, int], tuple[tuple[str, str, TriText, TriText], ...]] = {
    ("Sun", 4): (
        (
            "sutra_sun_4_hospitality",
            "Siddh Sutra #205",
            ("Sun in 4th — Wholehearted Hospitality", "চতুর্থে সূর্য — অকৃত্রিম অতিথি সেবা", "चतुर्थ सूर्य — हृदय से अतिथि सत्कार"),
            (
                "Sun in the 4th inspires generous hospitality and pride in feeding and welcoming guests warmly.",
                "চতুর্থ ভাবে সূর্য থাকলে অতিথি ও পরিজনকে যত্ন করে খাওয়াতে এবং আপ্যায়নে আনন্দ পান।",
                "चतुर्थ भाव का सूर्य जातक को अतिथियों का हृदय से स्वागत और भोजन कराने की उदार प्रवृत्ति देता है।",
            ),
        ),
    ),
    ("Sun", 8): (
        (
            "sutra_sun_8_diet_vigilance",
            "Siddh Sutra #210",
            ("Sun in 8th — Digestive Care Until 30", "অষ্টমে সূর্য — তিরিশ বছর বয়স পর্যন্ত আহার সতর্কতা", "अष्टम सूर्य — 30 वर्ष तक खान-पान सावधानी"),
            (
                "Careless eating habits in youth can trigger digestive flare-ups before age 30; structured meal timings stabilize health.",
                "৩০ বছর বয়স পর্যন্ত অনিয়মিত খাদ্যাভ্যাসে পেটের সমস্যা হতে পারে; নিয়মিত ও পরিমিত আহার স্বাস্থ্য সুরক্ষিত রাখে।",
                "अष्टम सूर्य के कारण लगभग 30 वर्ष तक खान-पान की लापरवाही से पेट विकार संभव हैं; संयमित दिनचर्या लाभकारी है।",
            ),
        ),
    ),
    ("Sun", 12): (
        (
            "sutra_sun_12_lasting_legacy",
            "Siddh Sutra #203",
            ("Sun in 12th — Enduring Noble Reputation", "দ্বাদশে সূর্য — পরোপকার ও অমর কীর্তি", "द्वादश सूर्य — परोपकार व स्थायी यश"),
            (
                "Quiet charity, selfless mentorship, and dignified sacrifice build a reputation that outlives temporary setbacks.",
                "নিঃস্বার্থ দান ও জনসেবামূলক কাজ আপনাকে দীর্ঘস্থায়ী সম্মান ও শ্রদ্ধার আসনে প্রতিষ্ঠিত করে।",
                "द्वादश भाव का सूर्य परोपकार व त्याग के द्वारा समाज में दीर्घकालिक यश और सम्मान प्रदान करता है।",
            ),
        ),
    ),
    ("Moon", 1): (
        (
            "sutra_moon_1_travel_joy",
            "Siddh Sutra #10",
            ("Moon in 1st — Travel Restores Clarity", "লগ্নে চন্দ্র — ভ্রমণে মানসিক প্রশান্তি", "लग्न चंद्र — यात्रा से मानसिक प्रसन्नता"),
            (
                "Short journeys and scenic change of air uplift your mood immediately whenever routine feels heavy.",
                "ভ্রমণ ও প্রাকৃতিক পরিবেশে সময় কাটালে মন দ্রুত প্রফুল্ল ও শান্ত হয়ে ওঠে।",
                "लग्न में चंद्रमा होने पर यात्रा या भ्रमण करने से मन अत्यंत प्रसन्न और शांत रहता है।",
            ),
        ),
    ),
    ("Moon", 2): (
        (
            "sutra_moon_2_speech_mood_mother",
            "Siddh Sutra #104, #188",
            ("Moon in 2nd — Shifting Views & Maternal Grace", "দ্বিতীয়ে চন্দ্র — পরিবর্তনশীল মত ও মাতৃসৌন্দর্য", "द्वितीय चंद्र — परिवर्तनशील विचार व मातृ सौंदर्य"),
            (
                "Opinions and promises can fluctuate with mood—write commitments down; this placement also reflects a graceful, affectionate mother.",
                "মেজাজের সাথে কথা ও সিদ্ধান্ত বদলাতে পারে, তাই লিখিত পরিকল্পনা রাখুন; মাতার ব্যক্তিত্বে বিশেষ সৌন্দর্য ও মাধুর্য থাকে।",
                "मूड के अनुसार बात व विचार बदल सकते हैं इसलिए वादों पर स्थिर रहें; माता का व्यक्तित्व आकर्षक व स्नेहमय होता है।",
            ),
        ),
    ),
    ("Moon", 3): (
        (
            "sutra_moon_3_debt_maternal_distance",
            "Siddh Sutra #5, #212",
            ("Moon in 3rd — Debt Caution & Maternal Restraint", "তৃতীয়ে চন্দ্র — অযথা ঋণ সতর্কতা ও মাতৃ-দূরত্ব", "तृतीय चंद्र — अनावश्यक ऋण सावधानी व मातृ दूरी"),
            (
                "Avoid impulsive borrowing or lifestyle loans, and consciously bridge emotional distance in childhood family dynamics.",
                "অযথা ঋণ বা ইএমআই নেওয়া থেকে বিরত থাকুন এবং মায়ের সাথে সম্পর্কের মানসিক দূরত্ব স্নেহে পূর্ণ করুন।",
                "अनावश्यक कर्ज/लोन से बचें और माता के प्रति भावनात्मक दूरी को संवाद व सेवा से दूर करें।",
            ),
        ),
    ),
    ("Moon", 6): (
        (
            "sutra_moon_6_maternal_joints",
            "Siddh Sutra #696",
            ("Moon in 6th — Maternal Joint & Hydration Care", "ষষ্ঠে চন্দ্র — মাতার অস্থিসন্ধি যত্ন ও জলসংরক্ষণ", "षष्ठ चंद्र — माता के जोड़ों व जल संरक्षण की देखभाल"),
            (
                "Monitor your mother's knee/joint comfort and keep household water usage clean and un-wasted.",
                "মায়ের হাঁটু বা গাঁটের ব্যথার প্রতি নিয়মিত যত্ন নিন এবং বাড়িতে জলের অপচয় বন্ধ রাখুন।",
                "माता के जोड़ों व घुटनों की नियमित देखभाल करें तथा घर में जल की बर्बादी बिल्कुल न होने दें।",
            ),
        ),
    ),
    ("Moon", 8): (
        (
            "sutra_moon_8_debt_suspicion",
            "Siddh Sutra #6, #701",
            ("Moon in 8th — Long-Term Loan Guard & Calm Trust", "অষ্টমে চন্দ্র — দীর্ঘমেয়াদি ঋণ ও সংশয় নিয়ন্ত্রণ", "अष्टम चंद्र — ऋण अनुशासन व अनावश्यक संदेह नियंत्रण"),
            (
                "Avoid rolling over long-term debt cycles and guard against over-suspicion in close relationships.",
                "দীর্ঘমেয়াদি ঋণের চক্র এড়িয়ে চলুন এবং প্রিয়জনদের নিয়ে অহেতুক দুশ্চিন্তা বা সন্দেহ মনে ঠাঁই দেবেন না।",
                "दीर्घकालिक कर्ज के चक्र से बचें और छोटी-छोटी बातों पर अनावश्यक संदेह करने की प्रवृत्ति पर संयम रखें।",
            ),
        ),
    ),
    ("Mars", 8): (
        (
            "sutra_mars_8_sudden_fear",
            "Siddh Sutra #214",
            ("Mars in 8th — Sudden Ache & Prudence Care", "অষ্টমে মঙ্গল — আকস্মিক ব্যথা ও ভয় সতর্কতা", "अष्टम मंगल — अचानक पीड़ा व भय से सावधानी"),
            (
                "Guard against sudden physical strains, sharp tools, or over-anxiety; disciplined physical exercise stabilizes Mars.",
                "হঠাৎ শারীরিক চোট বা মানসিক আতঙ্ক থেকে সতর্ক থাকুন; নিয়মিত ব্যায়াম ও হনুমান চালিসা পাঠ উপকারী।",
                "अचानक शारीरिक कष्ट या भय से बचाव हेतु नियमित व्यायाम, संयम व हनुमान जी की उपासना लाभकारी है।",
            ),
        ),
    ),
    ("Jupiter", 9): (
        (
            "sutra_jup_9_sister_wealth",
            "Siddh Sutra #99",
            ("Jupiter in 9th — Honour Sister/Daughter's Share", "নবমে বৃহস্পতি — বোন ও কন্যার প্রাপ্য সম্মান", "नवम गुरु — बहन व पुत्री का धन सम्मान"),
            (
                "Never withhold or exploit money owed to a sister, aunt, or daughter; gifting them preserves spiritual luck.",
                "বোন, পিসি বা কন্যার প্রাপ্য অর্থ কখনো নিজের ভোগে রাখবেন না; বরং তাদের উপহার দিলে ভাগ্য উদয় হয়।",
                "बहन, बुआ या पुत्री का धन न लें; बल्कि उन्हें आदरपूर्वक उपहार व सहयोग देने से भाग्योदय होता है।",
            ),
        ),
    ),
    ("Jupiter", 10): (
        (
            "sutra_jup_10_thankless_help",
            "Siddh Sutra #204",
            ("Jupiter in 10th — Help Selflessly Without Expecting Praise", "দশমে বৃহস্পতি — নিঃস্বার্থ সাহায্য ও প্রশংসা-নিরপেক্ষতা", "दशम गुरु — निस्वार्थ सहयोग व आलोचना सहनशीलता"),
            (
                "Even when you help others sincerely, avoid expecting applause—work in silence and steady dignity brings long-term victory.",
                "অন্যের উপকার করার পরও প্রশংসার প্রত্যাশা রাখবেন না; নীরবে দায়িত্ব পালন করলে উচ্চপদ নিশ্চিত হয়।",
                "निस्वार्थ मदद के बाद भी आलोचना की चिंता न करें; शांत कर्मनिष्ठा से दीर्घकालिक प्रतिष्ठा प्राप्त होती है।",
            ),
        ),
    ),
    ("Venus", 2): (
        (
            "sutra_ven_2_voice_wealth",
            "Siddh Sutra #91",
            ("Venus in 2nd — Sweet Speech Builds Income", "দ্বিতীয়ে শুক্র — মধুর বাণী ও পরামর্শে অর্থলাভ", "द्वितीय शुक्र — मधुर वाणी व परामर्श से धन लाभ"),
            (
                "Polished communication, client consultation, singing, or diplomatic negotiation becomes your strongest wealth engine.",
                "মিষ্টি ও মার্জিত কথাবার্তা, পরামর্শদান, বিপণন বা শিল্পকলার মাধ্যমে আপনার অর্থভাগ্য বিকশিত হয়।",
                "मधुर वाणी, संवाद कौशल, परामर्श या कलात्मक अभिव्यक्ति से धन अर्जन का प्रबल योग बनता है।",
            ),
        ),
    ),
    ("Venus", 4): (
        (
            "sutra_ven_4_home_luxury",
            "Siddh Sutra #92, #179, #180",
            ("Venus in 4th — Continuous Home Decor, Vehicle & Radiance", "চতুর্থে শুক্র — গৃহসজ্জা, বাহন সুখ ও মুখশ্রী", "चतुर्थ शुक्र — गृह सज्जा, वाहन सुख व आभा"),
            (
                "Home upgrades, interior decor, and vehicle comforts recur continually across life along with natural grace and poise.",
                "বাড়িতে সাজসজ্জা বা সংস্কারের কাজ প্রায়ই চলতে থাকে, সুখী গৃহপরিবেশ ও বাহন-বিলাস বজায় থাকে।",
                "घर में साज-सज्जा व नवीनीकरण के कार्य निरंतर चलते रहते हैं तथा सुंदर वाहन व सौंदर्य सुख प्राप्त होता है।",
            ),
        ),
    ),
    ("Saturn", 1): (
        (
            "sutra_sat_1_nasal_sinus",
            "Siddh Sutra #93",
            ("Saturn in 1st — Sinus & Nasal Sensitivity", "লগ্নে শনি — সাইনাস ও নাসিকার যত্ন", "लग्न शनि — साइनस व नाक की संवेदनशीलता"),
            (
                "Protect against chronic sinus congestion, allergies, and cold dust; morning pranayama and cleanliness clear vitality.",
                "নাক বন্ধ হওয়া, সাইনাস বা ধুলোবালির অ্যালার্জি থেকে সুরক্ষায় সকালে প্রাণায়াম ও পরিচ্ছন্নতা বজায় রাখুন।",
                "साइनस, सर्दी व धूल एलर्जी से बचाव हेतु नियमित प्राणायाम व नासिका स्वच्छता विशेष लाभकारी है।",
            ),
        ),
    ),
    ("Saturn", 2): (
        (
            "sutra_sat_2_post_marriage_test",
            "Siddh Sutra #98",
            ("Saturn in 2nd — Wealth Discipline After Marriage", "দ্বিতীয়ে শনি — বিবাহের পর অর্থ ও পারিবারিক পরীক্ষা", "द्वितीय शनि — विवाह के बाद धन व वाणी अनुशासन"),
            (
                "Post-marriage savings discipline and measured family speech transform initial responsibility into durable family wealth.",
                "বিবাহের পর সঞ্চয়ে শৃঙ্খলা ও পরিবারে সংযত বাক্যালাপ বজায় রাখলে ধনসম্পত্তি দৃঢ়ভাবে গড়ে ওঠে।",
                "विवाह के बाद आर्थिक अनुशासन व संयमित पारिवारिक वाणी रखने से स्थायी धन संचय संभव होता है।",
            ),
        ),
    ),
    ("Saturn", 3): (
        (
            "sutra_sat_3_dry_hands",
            "Siddh Sutra #94",
            ("Saturn in 3rd — Palm Hydration & Patient Effort", "তৃতীয়ে শনি — হাতের রুক্ষতা ও ধৈর্যশীল পরাক্রম", "तृतीय शनि — हाथों की रूक्षता व धैर्यशील प्रयास"),
            (
                "Palms and skin can run dry; steady persistence beats impatience in sibling and career outreach.",
                "হাতের তালু শুষ্ক থাকতে পারে; ভাই-বোন ও কর্মপ্রচেষ্টায় তাড়াহুড়োর বদলে ধারাবাহিক পরিশ্রম ফল দেয়।",
                "हाथों व त्वचा में रूखापन रह सकता है; कार्य व संबंधों में निरंतर धैर्य ही सफलता दिलाता है।",
            ),
        ),
    ),
    ("Saturn", 4): (
        (
            "sutra_sat_4_mother_birth_care",
            "Siddh Sutra #100",
            ("Saturn in 4th — Maternal Care & Slow Property Growth", "চতুর্থে শনি — মাতার স্বাস্থ্য যত্ন ও ধীর গৃহসুখ", "चतुर्थ शनि — माता के स्वास्थ्य व गृह सुख की देखभाल"),
            (
                "Honor your mother's health consistently; immovable assets appreciate steadily in mid-to-late life.",
                "মায়ের স্বাস্থ্যের নিয়মিত খোঁজ নিন; স্থাবর সম্পত্তি জীবনে ধীরগতিতে অথচ মজবুতভাবে গড়ে ওঠে।",
                "माता के स्वास्थ्य का विशेष ध्यान रखें; अचल संपत्ति जीवन के मध्य व उत्तरार्ध में स्थायी लाभ देती है।",
            ),
        ),
    ),
    ("Saturn", 6): (
        (
            "sutra_sat_6_service_peace",
            "Siddh Sutra #95",
            ("Saturn in 6th — Structured Career Beats Solo Risk", "ষষ্ঠে শনি — চাকরি বা সুসংগঠিত কর্মে শান্তি", "षष्ठ शनि — संगठित सेवा में शांति व विजय"),
            (
                "Salaried executive leadership or disciplined institutional systems bring far steadier rewards than speculative ventures.",
                "অনুমাননির্ভর ব্যবসার চেয়ে সুসংগঠিত চাকরি বা সিস্টেম-ভিত্তিক কাজে মানসিক শান্তি ও উন্নতি বেশি হয়।",
                "सट्टे या जोखिम वाले व्यापार की अपेक्षा सुव्यवस्थित सेवा या सिस्टम आधारित कार्य में अधिक शांति व सफलता मिलती है।",
            ),
        ),
    ),
    ("Saturn", 12): (
        (
            "sutra_sat_12_seva_peace",
            "Siddh Sutra #211",
            ("Saturn in 12th — Charity & Seva Ease Later Years", "দ্বাদশে শনি — সেবা ও দানে বার্ধক্য সুখ", "द्वादश शनि — सेवा व दान से उत्तरार्ध सुख"),
            (
                "The more generously you mentor, share, and serve elders or workers, the smoother your later decades become.",
                "যত বেশি নিঃস্বার্থ সেবা, দান ও অসহায় মানুষের পাশে দাঁড়াবেন, জীবনের পরবর্তী অধ্যায় ততই প্রশান্ত হবে।",
                "आप जितनी सेवा, दान व सहयोग करेंगे, जीवन का उत्तरार्ध उतना ही सुखमय व शांत रहेगा।",
            ),
        ),
    ),
    ("Rahu", 3): (
        (
            "sutra_rahu_3_premonition",
            "Siddh Sutra #11, #186",
            ("Rahu in 3rd — Sharp Intuition & Dream Signals", "তৃতীয়ে রাহু — প্রবল ষষ্ঠেন্দ্রিয় ও পূর্বানুমান", "तृतीय राहु — तीव्र पूर्वाभास व स्वप्न संकेत"),
            (
                "Strong gut instincts and vivid dreams alert you ahead of major turns; trust measured intuition alongside facts.",
                "স্বপ্ন ও অবচেতন মনে আসন্ন ঘটনার প্রবল আভাস পান; বাস্তব বিচারের সাথে অন্তর্দৃষ্টিকেও গুরুত্ব দিন।",
                "सपनों व अंतर्ज्ञान के माध्यम से आने वाली घटनाओं का पूर्वाभास होता है; विवेक के साथ इस संकेत को समझें।",
            ),
        ),
    ),
    ("Rahu", 5): (
        (
            "sutra_rahu_5_unconventional_romance",
            "Siddh Sutra #226",
            ("Rahu in 5th — Cross-Cultural Romance & Bold Thought", "পঞ্চমে রাহু — প্রথাভাঙা প্রেম ও ব্যতিক্রমী বুদ্ধি", "पंचम राहु — सीमाओं से परे प्रेम व स्वतंत्र बुद्धि"),
            (
                "Attracts cross-cultural or unconventional bonds and creative flair; guard speculation and document promises clearly.",
                "ভিন্ন সংস্কৃতি বা প্রথাভাঙা সম্পর্কের টান তৈরি হয়; সৃজনশীলতা বাড়ে তবে অনুমাননির্ভর বিনিয়োগে সতর্ক থাকুন।",
                "भिन्न पृष्ठभूमि या अनूठे प्रेम संबंधों का योग बनता है; सृजनात्मक बुद्धि तेज होती है पर सट्टे से बचें।",
            ),
        ),
    ),
    ("Ketu", 5): (
        (
            "sutra_ketu_5_keep_counsel",
            "Siddh Sutra #202",
            ("Ketu in 5th — Safeguard Creative & Personal Plans", "পঞ্চমে কেতু — নিজস্ব পরিকল্পনা গোপন রাখুন", "पंचम केतु — अपनी योजनाएँ गोपनीय रखें"),
            (
                "Avoid broadcasting ideas, study plans, or love matters prematurely; quiet execution brings higher yield.",
                "নিজের গুরুত্বপূর্ণ পরিকল্পনা, প্রেম বা পরীক্ষার প্রস্তুতি আগেভাগে সবার কাছে প্রকাশ করবেন না।",
                "अपनी योजनाओं, शिक्षा व व्यक्तिगत विचारों को समय से पहले सार्वजनिक न करें; मौन कर्म श्रेष्ठ फल देता है।",
            ),
        ),
    ),
    ("Ketu", 7): (
        (
            "sutra_ketu_7_detachment_test",
            "Siddh Sutra #3, #233",
            ("Ketu in 7th — Intentional Warmth Sustains Marriage", "সপ্তমে কেতু — সম্পর্কে বিচ্ছিন্নতা কাটাতে সচেতন উষ্ণতা", "सप्तम केतु — दांपत्य में संवाद व आत्मीयता की साधना"),
            (
                "Marriage often arrives smoothly, yet quiet detachment can creep in afterward—scheduled quality time and open warmth bridge the gap.",
                "বিবাহ সহজে সম্পন্ন হলেও পরবর্তী জীবনে মানসিক দূরত্ব এড়াতে নিয়মিত খোলামেলা সময় কাটানো জরুরি।",
                "विवाह होने के बाद रिश्तों में अलगाव या मौन दूरी से बचने हेतु नियमित संवाद और समय देना आवश्यक है।",
            ),
        ),
    ),
    ("Ketu", 8): (
        (
            "sutra_ketu_8_sixth_sense",
            "Siddh Sutra #217",
            ("Ketu in 8th — Deep Sixth Sense & Occult Insight", "অষ্টমে কেতু — তীক্ষ্ণ ষষ্ঠেন্দ্রিয় ও স্বপ্ন-সংকেত", "अष्टम केतु — प्रबल छठी इंद्री व गूढ़ संकेत"),
            (
                "Grants acute research instinct, dream foresight, and spiritual depth; maintain grounded daily health habits.",
                "গভীর গবেষণা শক্তি, স্বপ্ন-সংকেত ও আধ্যাত্মিক অন্তর্দৃষ্টি দেয়; নিয়মিত দৈনন্দিন স্বাস্থ্যচর্চা বজায় রাখুন।",
                "छठी इंद्री, अनुसंधान क्षमता और पूर्व-संकेत की शक्ति प्रबल होती है; नियमित दिनचर्या से स्वास्थ्य संतुलित रखें।",
            ),
        ),
    ),
}

# ---------------------------------------------------------------------------
# Planet in Specific Sign Sutras (#1–#704)
# ---------------------------------------------------------------------------
PLANET_SIGN_SUTRAS: dict[tuple[str, int], tuple[str, str, TriText, TriText]] = {
    ("Sun", 8): (
        "sutra_sun_scorpio_resilience",
        "Siddh Sutra #453",
        ("Sun in Scorpio — Deep Healing Shield", "বৃশ্চিকে সূর্য — সংকটে অদম্য প্রাণশক্তি", "वृश्चिक में सूर्य — गंभीर संकट में रक्षा कवच"),
        (
            "Imparts fierce crisis resilience and protective vitality around acute health or family emergencies.",
            "চরম সংকট বা জটিল অসুস্থতার সময়েও এক অদ্ভুত প্রাণশক্তি ও সুরক্ষা-বলয় কাজ করে।",
            "वृश्चिक का सूर्य कठिन परिस्थितियों व गंभीर स्वास्थ्य संकट में अद्भुत रक्षा शक्ति प्रदान करता है।",
        ),
    ),
    ("Moon", 2): (
        "sutra_exalted_moon_emotional_travel",
        "Siddh Sutra #463, #682",
        ("Exalted Moon in Taurus — Intense Maternal Sensitivity", "বৃষে উচ্চ চন্দ্র — গভীর আবেগ ও মাতৃ-সংবেদনশীলতা", "वृषभ में उच्च चंद्र — भावुक यात्रा व मातृ संवेदनशीलता"),
        (
            "Heightens emotional sensitivity during journeys and family duties; conscious mindfulness converts depth into calm grace.",
            "ভ্রমণ বা পারিবারিক দায়িত্বে আবেগ অত্যন্ত গভীর হয়; মানসিক স্থিরতা অনুশীলন করলে প্রশান্তি মেলে।",
            "यात्राओं व पारिवारिक दायित्वों में संवेदनशीलता अत्यधिक रहती है; मानसिक स्थिरता का अभ्यास लाभकारी है।",
        ),
    ),
    ("Moon", 8): (
        "sutra_moon_scorpio_eating_guard",
        "Siddh Sutra #103",
        ("Moon in Scorpio — Food Hygiene Vigilance", "বৃশ্চিকে চন্দ্র — আহার ও পরিচ্ছন্নতা সতর্কতা", "वृश्चिक में चंद्र — भोजन स्वच्छता व पाचन सावधानी"),
        (
            "Always inspect fresh food and water carefully; mindful digestion protects mental clarity too.",
            "খাবার ও পানীয়ের শুদ্ধতা সবসময় যাচাই করে গ্রহণ করুন; হজমের যত্ন মনকেও সতেজ রাখে।",
            "भोजन और जल की स्वच्छता का विशेष ध्यान रखें; पाचन संतुलित रहने से मन भी प्रसन्न रहता है।",
        ),
    ),
    ("Venus", 1): (
        "sutra_venus_aries_roots",
        "Siddh Sutra #456",
        ("Venus in Aries — Ancestral Town or Village Roots", "মেষে শুক্র — পৈতৃক গ্রাম বা শিকড়ের টান", "मेष में शुक्र — पैतृक स्थान या ग्रामीण जड़ों से जुड़ाव"),
        (
            "Maintains heartfelt ties, land connections, or periodic affection toward your ancestral hometown or countryside.",
            "জীবনে যতই উন্নতি হোক, পৈতৃক ভিটে বা গ্রাম্য পরিবেশের প্রতি এক গভীর টান ও সংযোগ থেকে যায়।",
            "पैतृक ग्राम, मूल निवास या प्राकृतिक परिवेश से जीवन भर विशेष जुड़ाव और सुख बना रहता है।",
        ),
    ),
    ("Mars", 7): (
        "sutra_mars_libra_childbirth_care",
        "Siddh Sutra #627",
        ("Mars in Libra — Surgical / Pelvis & C-Section Care", "তুলায় মঙ্গল — শল্যচিকিৎসা ও প্রসূতি সতর্কতা", "तुला में मंगल — शल्य चिकित्सा व प्रसूति सावधानी"),
        (
            "Linked with surgical precision or C-section childbirth patterns; consult skilled specialists proactively for pelvic health.",
            "চিকিৎসা বা সন্তান প্রসবের ক্ষেত্রে শল্যচিকিৎসা (C-section) প্রবণতা দেখা যায়; নিয়মিত স্বাস্থ্যপরীক্ষা রাখুন।",
            "प्रसूति व चिकित्सा के समय शल्य (C-section) की संभावना बन सकती है; समय पर विशेषज्ञ सलाह लाभकारी है।",
        ),
    ),
    ("Rahu", 7): (
        "sutra_rahu_libra_hormonal_care",
        "Siddh Sutra #628",
        ("Rahu in Libra — Endocrine & Fertility Balance", "তুলায় রাহু — হরমোন ও প্রজনন স্বাস্থ্য যত্ন", "तुला में राहु — हार्मोन व प्रजनन संतुलन"),
        (
            "Requires proactive hormonal, kidney hydration, and reproductive lifestyle care rather than ignoring minor signs.",
            "হরমোন, কিডনি বা প্রজনন স্বাস্থ্যের ছোট সংকেতগুলো অবহেলা না করে সুশৃঙ্খল জীবনযাপন করুন।",
            "हार्मोन, किडनी व प्रजनन स्वास्थ्य के प्रति सजग रहें और संतुलित दिनचर्या अपनाएँ।",
        ),
    ),
}

# ---------------------------------------------------------------------------
# Saturn Distance From Jupiter (Guru–Shani Axis, #105–#114, #227)
# Distance = ((Saturn_house - Jupiter_house) % 12) + 1
# ---------------------------------------------------------------------------
GURU_SHANI_DISTANCE_SUTRAS: dict[int, tuple[str, str, TriText, TriText]] = {
    3: (
        "sutra_sat_3_from_jup_speculation",
        "Siddh Sutra #105, #106",
        ("Saturn 3rd From Jupiter — Finish Works & Guard Speculation", "বৃহস্পতি থেকে তৃতীয়ে শনি — অসম্পূর্ণ কাজ ও ফটকা সতর্কতা", "गुरु से तृतीय शनि — कार्य पूर्णता व शेयर बाजार सावधानी"),
        (
            "Almost-finished projects can stall at the last step, and impulsive stock speculation carries loss risk—finish steadily with safeguards.",
            "প্রায় শেষ হওয়া কাজ শেষ মুহূর্তে আটকাতে পারে এবং ফটকা বিনিয়োগে ক্ষতির ঝুঁকি থাকে—সতর্ক ও ধারাবাহিক থাকুন।",
            "बनता हुआ काम अंतिम चरण में अटक सकता है व शेयर/सट्टे में जोखिम रहता है; धैर्यपूर्वक पूर्ण योजना से चलें।",
        ),
    ),
    4: (
        "sutra_sat_4_from_jup_event_dress",
        "Siddh Sutra #108",
        ("Saturn 4th From Jupiter — Bright Attire in Ceremonies", "বৃহস্পতি থেকে চতুর্থে শনি — শুভ অনুষ্ঠানে উজ্জ্বল পোশাক", "गुरु से चतुर्थ शनि — मांगलिक कार्य में शुभ वस्त्र"),
        (
            "During auspicious ceremonies, puja, or family milestones, prefer bright/yellow/white tones over black attire (#108).",
            "শুভ অনুষ্ঠান বা পূজায় কালো রঙের পোশাক এড়িয়ে সাদা, হলুদ বা উজ্জ্বল রঙ ব্যবহার করলে শুভফল বাড়ে (#১০৮)।",
            "मांगलिक उत्सव या पूजा में काले वस्त्रों से बचकर पीले, श्वेत या उज्ज्वल वस्त्र पहनना अत्यंत शुभ होता है (#108)।",
        ),
    ),
    5: (
        "sutra_sat_5_from_jup_routine_attachment",
        "Siddh Sutra #109, #227",
        ("Saturn 5th From Jupiter — Routine & Objective Decisions", "বৃহস্পতি থেকে পঞ্চমে শনি — রুটিন ও মোহমুক্ত সিদ্ধান্ত", "गुरु से पंचम शनि — दिनचर्या अनुशासन व विवेक"),
        (
            "Daily schedules can turn erratic and blind emotional attachment can cloud judgment—anchor mornings with discipline.",
            "দৈনন্দিন রুটিন এলোমেলো হতে পারে এবং মোহবশত ভুল সিদ্ধান্তের ঝুঁকি থাকে—সকালের নিয়মানুবর্তিতা রক্ষা করুন।",
            "दैनिक दिनचर्या अस्त-व्यस्त रह सकती है व मोह के कारण निर्णय भटक सकते हैं; अनुशासन व विवेक से कार्य करें।",
        ),
    ),
    6: (
        "sutra_sat_6_from_jup_maternal_uncle",
        "Siddh Sutra #111",
        ("Saturn 6th From Jupiter — Service Ethic & Maternal Family", "বৃহস্পতি থেকে ষষ্ঠে শনি — শ্রমসাধ্য সাফল্য ও মাতুলপক্ষ", "गुरु से षष्ठ शनि — संघर्ष से सफलता व मामा पक्ष"),
        (
            "Maternal uncles or close relatives often earn breakthroughs through sustained grit rather than shortcuts (#111).",
            "মামাবাড়ির পক্ষ বা ঘনিষ্ঠ আত্মীয়রা পরিশ্রম ও অধ্যবসায়ের পর সাফল্য অর্জন করেন (#১১১)।",
            "मामा पक्ष में सफलता कड़े संघर्ष के बाद मिलती है; निरंतर परिश्रम ही आपकी भी विजय की कुंजी है (#111)।",
        ),
    ),
    7: (
        "sutra_sat_7_from_jup_lineage_grit",
        "Siddh Sutra #112",
        ("Saturn 7th From Jupiter — Lineage Hard Work & Endurance", "বৃহস্পতি থেকে সপ্তমে শনি — পিতামহ-পরম্পরার শ্রমশীলতা", "गुरु से सप्तम शनि — दादाजी व कुल की कर्मठता"),
        (
            "Paternal grandfather and family elders modeled heavy responsibility and earned respect through persistent work.",
            "পিতামহ ও পূর্বপুরুষদের জীবনে প্রবল কর্মঠতা ও দায়িত্বশীলতার ছাপ আপনার চরিত্রেও প্রতিফলিত হয়।",
            "दादाजी व परिवार के वरिष्ठों का जीवन परिश्रम व जिम्मेदारियों से भरा रहा; यही कर्म-निष्ठा आपको बल देती है।",
        ),
    ),
    10: (
        "sutra_sat_10_from_jup_knees",
        "Siddh Sutra #113",
        ("Saturn 10th From Jupiter — Knee & Joint Protection", "বৃহস্পতি থেকে দশমে শনি — হাঁটু ও অস্থিসন্ধির যত্ন", "गुरु से दशम शनि — घुटनों व जोड़ों की सुरक्षा"),
        (
            "Knee comfort and lower-limb joint lubrication deserve lifelong care through low-impact strength training (#113).",
            "জীবনের বিভিন্ন পর্বে হাঁটুর যত্ন ও নিয়মিত হালকা ব্যায়াম করা অত্যন্ত জরুরি (#১১৩)।",
            "जीवन में घुटनों व जोड़ों के स्वास्थ्य की रक्षा हेतु नियमित हल्का व्यायाम व तेल मालिश लाभकारी है (#113)।",
        ),
    ),
    11: (
        "sutra_sat_11_from_jup_firstborn",
        "Siddh Sutra #114",
        ("Saturn 11th From Jupiter — Patient Mentoring of Firstborn", "বৃহস্পতি থেকে একাদশে শনি — প্রথম সন্তানের প্রতি ধৈর্যশীল যত্ন", "गुरु से एकादश शनि — प्रथम संतान के प्रति धैर्य"),
        (
            "The first child may inspire heightened parental concern or slower early milestones; calm encouragement yields steady pride (#114).",
            "প্রথম সন্তানকে নিয়ে অতিরিক্ত দুশ্চিন্তা না করে ধৈর্যশীল ও স্নেহময় অভিভাবকত্ব বজায় রাখুন (#১১৪)।",
            "प्रथम संतान को लेकर अतिरिक्त चिंता न करें; धैर्य, प्रेम व सही मार्गदर्शन से वे उत्तम प्रगति करते हैं (#114)।",
        ),
    ),
}
