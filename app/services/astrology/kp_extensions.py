"""Extended KP Astrology Canon Modules implementing client resources completely.

Covers 100% of teachings verified from client's KP Astrology books:
1. Rahul Kaushik - "KP Astrology: The Hidden Secrets" (72 pp):
   * Ch. 1 (P11-15): Untenanted Fruitful Significators & Positive 6/8/12 Karma Utilization (GST Rule)
   * Ch. 2 (P21-24): Longevity Span (1st CSL), Disease Organ Mapping (6th CSL & BH6), Medical Pathy (5th CSL)
   * Ch. 3 (P25-39): Golden Rule 1 (10th CSL Star House), Job vs Business, MD-to-AD 2nd/12th Rule, Loan Medium
   * Ch. 4 (P40-45): 4th CSL Property/Home Ambience, Purchase Mars/Saturn Rule, Sale (10th CSL), Tenant
   * Ch. 5 (P46-51): Partner Work (4th CSL), Meeting Medium & Age Gap (7th CSL), Marriage/Love/Divorce Rules
   * Ch. 6-7 (P53-60): 3-Tier Planet Scripts, Horary Retrograde Strict Denial, 7-Tier RP Hierarchy + Year (Jupiter) / Month (Sun) / Day (Moon) / Hour (Lagna) Transit Pinpointer
   * Ch. 8 (P61-65): Dasha Pravesh Paddhati across Mahadasha/Antardasha boundaries with Sign & Sub-Lord check
   * Ch. 9 (P66-71): Planetary Disease List, Mars Good/Bad 43-Day Remedies, Crisis Protocols & Exact Book 9 Gayatri Mantras
2. "KP Astrology Basics and Rules" (P9-16):
   * 50 Categorized Life/Horary House-Grouping Query Evaluators + 12-Pivot Relative House Rotation
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.services.astrology.ephemeris import swe
from app.services.astrology.gochar import SIGNS_BN as SIGN_BN
from app.services.astrology.gochar import SIGNS_EN as SIGN_EN
from app.services.astrology.gochar import SIGNS_HI as SIGN_HI
from app.services.astrology.house_utils import sidereal_houses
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

# Exact Rahul Kaushik "The Hidden Secrets" Ch. 9 Pages 70-71 Planetary Gayatri Mantras
PLANET_GAYATRI_9: list[dict[str, str]] = [
    {
        "planet": "Sun",
        "mantra_en": "Om Asva dhvajaya vidmahe, pasha hastaye dhimahi, Tanno Suryah prachodayat!",
        "mantra_bn": "ওঁ অশ্বধ্বজায় বিদ্মহে পাশহস্তায় ধীমহি তন্নঃ সূর্যঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ अश्वध्वजाय विद्महे पाशहस्ताय धीमहि तन्नः सूर्यः प्रचोदयात्॥",
    },
    {
        "planet": "Moon",
        "mantra_en": "Om Nisa karaaya vidmahe, kalanaathaya dhimahi, Tanno Somah prachodayat!",
        "mantra_bn": "ওঁ নিশাকরায় বিদ্মহে কলানাথায় ধীমহি তন্নঃ সোমঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ निशाकराय विद्महे कलानाथाय धीमहि तन्नः सोमः प्रचोदयात्॥",
    },
    {
        "planet": "Mars",
        "mantra_en": "Om Angarkaya vidmahe, bhoomi palaya dhimahi, Tanno Kujah prachodayat!",
        "mantra_bn": "ওঁ অঙ্গারকায় বিদ্মহে ভূমিপালায় ধীমহি তন্নঃ কুজঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ अङ्गारकाय विद्महे भूमिपालाय धीमहि तन्नः कुजः प्रचोदयात्॥",
    },
    {
        "planet": "Mercury",
        "mantra_en": "Om Budha grahaya vidmahe, Indu putraya dhimahi, Tanno somya prachodayat!",
        "mantra_bn": "ওঁ বুধগ্রহায় বিদ্মহে ইন্দুপুত্রায় ধীমহি তন্নঃ সৌম্যঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ बुधग्रहाय विद्महे इन्दुपुत्राय धीमहि तन्नः सौम्यः प्रचोदयात्॥",
    },
    {
        "planet": "Jupiter",
        "mantra_en": "Om Sura achaarya Vidmahe, Sura shreshtaya dhimahi, tanno guruh prachodayat!",
        "mantra_bn": "ওঁ সুরাচার্যায় বিদ্মহে সুরশ্রেষ্ঠায় ধীমহি তন্নো গুরুঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ सुराचार्याय विद्महे सुरश्रेष्ठाय धीमहि तन्नो गुरुः प्रचोदयात्॥",
    },
    {
        "planet": "Venus",
        "mantra_en": "Om Rajad abhaaya vidmahe, Brigu suthaya dhimahi, Tanno sukrah prachodayat!",
        "mantra_bn": "ওঁ রজতাভায় বিদ্মহে ভৃগুসুতায় ধীমহি তন্নঃ শুক্রঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ रजताभाय विद्महे भृगुसुताय धीमहि तन्नः शुक्रः प्रचोदयात्॥",
    },
    {
        "planet": "Saturn",
        "mantra_en": "Om Sanaischaraya vidhamhe, Sooryaputraya dhimahi, Tanno manda prachodayat!",
        "mantra_bn": "ওঁ শনৈশ্চরায় বিদ্মহে সূর্যপুত্রায় ধীমহি তন্নো মন্দঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ शनैश्चराय विद्महे सूर्यपुत्राय धीमहि तन्नो मन्दः प्रचोदयात्॥",
    },
    {
        "planet": "Rahu",
        "mantra_en": "Om Sook dantaya vidmahe, Ugra roopaya dhimahi, Tanno Rahuh Prachodayat!",
        "mantra_bn": "ওঁ সূকদন্তায় বিদ্মহে উগ্ররূপায় ধীমহি তন্নো রাহুঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ सूकदन्ताय विद्महे उग्ररूपाय धीमहि तन्नो राहुः प्रचोदयात्॥",
    },
    {
        "planet": "Ketu",
        "mantra_en": "Om Chitra varnaya vidhmahe, sarparoopaya dhimahi, Tanno Ketu Prachodayat!",
        "mantra_bn": "ওঁ চিত্রবর্ণায় বিদ্মহে সর্পরূপায় ধীমহি তন্নঃ কেতুঃ প্রচোদয়াৎ॥",
        "mantra_hi": "ॐ चित्रवर्णाय विद्महे सर्परूपाय धीमहि तन्नो केतुः प्रचोदयात्॥",
    },
]

SPECIAL_KP_PROTOCOLS: list[dict[str, tuple[str, str, str]]] = [
    {
        "key": ("priority", "Priority Rule (Mercury & Rahu First)", "সর্বপ্রথম বুধ ও রাহু প্রতিকার", "प्रथम नियम (बुध व राहु)"),
        "desc": (
            "Per KP Ch. 9 (P70): In acute/multi-front hurdles, pacify Mercury (intellect/contracts) and Rahu (confusion/obstacles) first, then treat active MAP (Dasha/Antardasha) lords.",
            "কেপি অধ্যায় ৯ (পৃষ্ঠা ৭০): জটিল সমস্যার ক্ষেত্রে সর্বপ্রথম বুধ (সিদ্ধান্ত/চুক্তি) ও রাহু (বাধা/বিভ্রান্তি) শান্ত করে তারপর চলমান দশা অধিপতির প্রতিকার করুন।",
            "केपी अध्याय 9 (पृष्ठ 70): अत्यंत कठिन परिस्थिति में सर्वप्रथम बुध व राहु का उपाय करें, फिर सक्रिय दशा स्वामी का उपचार करें।",
        ),
    },
    {
        "key": ("litigation", "Litigation & Court Cases", "মামলা-মোকদ্দমা ও আইনি জট", "मुकदमा व कानूनी विवाद"),
        "desc": (
            "Take 4 dry coconuts, 4 kg lead pieces and 10 kg barley; mix them and float in flowing water to neutralize 6th/8th/12th litigation hurdles.",
            "আইনি ঝামেলা বা মামলা প্রশমনে ৪টি শুকনো নারকেল, ৪ কেজি সীসা ও ১০ কেজি যব একসাথে প্রবাহিত জলে বিসর্জন দিন।",
            "कानूनी विवाद शांति हेतु 4 सूखे नारियल, 4 किलो सीसा व 10 किलो जौ मिलाकर बहते जल में प्रवाहित करें।",
        ),
    },
    {
        "key": ("police", "Police / Official Notice Relief", "পুলিশি বা প্রশাসনিক ঝামেলা", "पुलिस / सरकारी विवाद"),
        "desc": (
            "Take a tin box, fill it with green fennel seeds (saunf), close the lid tightly and keep inside your kitchen.",
            "প্রশাসনিক ঝামেলা বা কেসের চাপ কমাতে একটি টিনের কৌটায় সবুজ মৌরি ভরে ঢাকনা দিয়ে রান্নাঘরে রাখুন।",
            "पुलिस या सरकारी परेशानी से बचाव हेतु एक टिन के डिब्बे में हरी सौंफ भरकर ढक्कन बंद कर रसोई में रखें।",
        ),
    },
    {
        "key": ("finance", "Continuous Financial Drain", "ধারাবাহিক আর্থিক সংকট", "निरंतर आर्थिक संकट"),
        "desc": (
            "Make a pot of pure silver, fill it with pure raw Basmati rice and keep inside your kitchen to stabilize 2nd/11th wealth flow.",
            "টানা আর্থিক টানাপোড়েন কাটাতে খাঁটি রূপার পাত্রে বাসমতি চাল ভরে রান্নাঘরে সংরক্ষণ করুন।",
            "लगातार आर्थिक तनाव दूर करने हेतु शुद्ध चांदी के बर्तन में बासमती चावल भरकर रसोई में रखें।",
        ),
    },
    {
        "key": ("icu", "Critical Health / ICU Protection", "গুরুতর অসুস্থতা / ICU সুরক্ষা", "गंभीर स्वास्थ्य / आईसीयू"),
        "desc": (
            "Take barley equal to the patient's body weight, mix with milk equal to one-fourth of that barley weight, and immerse in running water.",
            "গুরুতর রোগ বা হাসপাতালে ভর্তির ক্ষেত্রে রোগীর ওজনের সমান যব নিয়ে তার এক-চতুর্থাংশ দুধ মিশিয়ে প্রবাহিত জলে বিসর্জন দিন।",
            "गंभीर बीमारी या अस्पताल की स्थिति में रोगी के भार के बराबर जौ में 1/4 भाग दूध मिलाकर बहते जल में प्रवाहित करें।",
        ),
    },
    {
        "key": ("rahu_weight", "Sweet Pudding Weight-Donation (Rahu Shield)", "রাহু-জনিত বাধা কাটাতে সম-ওজন পায়েস দান", "राहु बाधा शांति हेतु भार तुल्य खीर दान"),
        "desc": (
            "Per Book P69: Donating sweet pudding (kheer/halwa) equivalent to your body weight nullifies heavy Rahu obstacles & sudden calamities.",
            "বই পৃষ্ঠা ৬৯: নিজের ওজনের সমান মিষ্টি পায়েস বা হালুয়া দান করলে রাহু-জনিত হঠাৎ বিপদ ও বড় বাধা প্রশমিত হয়।",
            "पुस्तक पृष्ठ 69: अपने भार के बराबर मीठी खीर/हलवा दान करने से राहु से जुड़े बड़े संकट शांत होते हैं।",
        ),
    },
]

# Exact Book Ch. 9 Pages 66-69 Disease Signature + 43-Day Remedies for All 9 Planets
PLANET_43DAY_BOOK_DATA: list[dict[str, Any]] = [
    {
        "planet": "Sun",
        "diseases": ("Vital fluid, bones, heart issues, weak/non-functioning organ", "হাড়, হৃদযন্ত্র, প্রাণশক্তি ও অঙ্গের দুর্বলতা", "हड्डियाँ, हृदय, प्राण-शक्ति व अंगों की दुर्बलता"),
        "remedy": ("Perform daily for 43 days: Throw jaggery (gur) into flowing water.", "টানা ৪৩ দিন প্রবাহিত জলে গুড় বিসর্জন দিন।", "लगातार 43 दिन बहते जल में गुड़ प्रवाहित करें।"),
    },
    {
        "planet": "Moon",
        "diseases": ("Insomnia, cold, cough, stomach, ovaries, lymphatic, eye trouble", "অনিদ্রা, সর্দি-কাশি, পাকস্থলী, চোখ ও মানসিক অস্থিরতা", "अनिद्रा, सर्दी-खांसी, पेट, नेत्र व मानसिक तनाव"),
        "remedy": ("Keep water or milk near bedside at night and pour at root of thorny/keekar plant in morning (43 days); Sun remedy also aids.", "রাতে মাথার কাছে জল বা দুধ রেখে সকালে কাঁটাযুক্ত/বাবলা গাছের গোড়ায় ঢালুন (৪৩ দিন)।", "रात्रि में सिरहाने जल/दूध रखकर प्रातः कांटेदार/कीकर वृक्ष की जड़ में अर्पित करें (43 दिन)।"),
    },
    {
        "planet": "Mars",
        "diseases": ("Red bone marrow, hemoglobin, fever, accidents, wound injuries, surgery", "রক্ত ও হিমোগ্লোবিন সমস্যা, দুর্ঘটনা, আঘাত বা অস্ত্রোপচার", "रक्त, अस्थिमज्जा, दुर्घटना, चोट व शल्यक्रिया"),
        "remedy": ("Mars Bad (afflicted): Float revadiyan in flowing water. Mars Good (benefic): Float patisha in flowing water (43 days).", "মঙ্গল অশুভ হলে রেবড়ি এবং শুভ হলে পতীশা প্রবাহিত জলে বিসর্জন দিন (৪৩ দিন)।", "मंगल अशुभ हो तो रेवड़ियाँ और शुभ हो तो पतीशा बहते जल में प्रवाहित करें (43 दिन)।"),
    },
    {
        "planet": "Mercury",
        "diseases": ("Smallpox, nervous system, brain, pulmonary/respiratory, teeth, loss of smell", "স্নায়ুতন্ত্র, মস্তিষ্ক, শ্বাসকষ্ট, দাঁত ও ঘ্রাণশক্তি হ্রাস", "मस्तिष्क, स्नायु तंत्र, श्वसन, दांत व सूंघने की क्षमता"),
        "remedy": ("Throw a copper coin with a hole into flowing water for 43 days; also use apamarga.", "ছিদ্রযুক্ত তামার পয়সা টানা ৪৩ দিন প্রবাহিত জলে বিসর্জন দিন ও অপামার্গ ব্যবহার করুন।", "छेद वाला तांबे का सिक्का लगातार 43 दिन बहते जल में प्रवाहित करें व अपामार्ग का प्रयोग करें।"),
    },
    {
        "planet": "Jupiter",
        "diseases": ("Breathing, lungs, liver, jaundice, diabetes/sugar, fatty acids, tumors", "শ্বাসকষ্ট, ফুসফুস, লিভার, জন্ডিস, ডায়াবেটিস বা টিউমার", "श्वास, फेफड़े, यकृत, पीलिया, मधुमेह व गांठ/ट्यूमर"),
        "remedy": ("Apply saffron (kesar) tilak on navel, tongue, and forehead regularly for 43 days.", "টানা ৪৩ দিন নাভি, জিহ্বা ও কপালে কেশরের তিলক ধারণ করুন।", "लगातार 43 दिन नाभि, जीभ व मस्तक पर केसर का तिलक लगाएं।"),
    },
    {
        "planet": "Venus",
        "diseases": ("Skin allergies, throat, kidneys, tonsillitis, potency & reproductive health", "চর্মরোগ, এলার্জি, গলা, কিডনি ও প্রজনন/দাম্পত্য স্বাস্থ্য", "त्वचा रोग, एलर्जी, गला, गुर्दा व प्रजनन स्वास्थ्य"),
        "remedy": ("Feed green fodder to a black cow or donate to gau-shala for 43 days; nose piercing/apamarga root aids skin & potency.", "কালো গরুকে সবুজ ঘাস খাওয়ান (৪৩ দিন); নাক ফোঁড়া বা অপামার্গ মূল ধারণ সহায়ক।", "काली गाय को हरा चारा खिलाएं (43 दिन); नाक छिदवाना व अपामार्ग जड़ लाभकारी।"),
    },
    {
        "planet": "Saturn",
        "diseases": ("Eyesight, chronic cough, asthma, gout/arthritis, gall bladder, phobias", "দৃষ্টিশক্তি, দীর্ঘমেয়াদি কাশি, হাঁপানি, বাত (Arthritis) ও গলব্লাডার", "दृष्टि, पुरानी खांसी, अस्थमा, गठिया व पित्ताशय"),
        "remedy": ("Look at your reflection in mustard oil in a steel bowl and donate on Saturdays; float 7 dry coconuts for 7 Saturdays (P66/69).", "স্টিলের বাটিতে সর্ষের তেলে নিজের ছায়া দেখে শনিবার দান করুন; ৭টি শনিবার ৭টি শুকনো নারকেল বিসর্জন দিন।", "स्टील की कटोरी में सरसों के तेल में छाया देखकर शनिवार को दान करें; 7 शनिवार 7 सूखे नारियल बहाएं।"),
    },
    {
        "planet": "Rahu",
        "diseases": ("High/unknown fever, brain trauma, sudden accidents, sudden misfortune", "অজ্ঞাত জ্বর, মস্তিষ্কের চাপ, আকস্মিক দুর্ঘটনা ও হঠাৎ বিপত্তি", "अज्ञात ज्वर, मस्तिष्क विकार, आकस्मिक दुर्घटना व संकट"),
        "remedy": ("Donate radish or throw wooden coal into flowing water for 43 days; donate sweet pudding equal to body weight (P69).", "৪৩ দিন মূলো দান বা কাঠের কয়লা প্রবাহিত জলে ফেলুন; নিজের ওজনের সমান পায়েস দান করুন।", "43 दिन मूली दान करें या लकड़ी का कोयला बहते जल में डालें; भार तुल्य खीर दान करें।"),
    },
    {
        "planet": "Ketu",
        "diseases": ("Spine, joints, hernia, urinary problems, ulcers, cysts, urogenital infection", "মেরুদণ্ড, জয়েন্ট, হার্নিয়া, মূত্রনালী, আলসার বা সিস্ট", "रीढ़, जोड़, हर्निया, मूत्र रोग, अल्सर व गांठ"),
        "remedy": ("Offer sweet breads (rotis) to street dogs for 43 days; Moon remedies also harmonize Ketu ailments.", "রাস্তার কুকুরকে টানা ৪৩ দিন মিষ্টি রুটি খাওয়ান; চন্দ্রের প্রতিকারও কেতুর রোগে সহায়ক।", "43 दिन गली के कुत्तों को मीठी रोटी खिलाएं; चंद्र का उपाय भी केतु विकार शांत करता है।"),
    },
]

# Book P22 (Disease by Planet Significators) + P24 (Pathy) + P42-44 (4th CSL Property)
DISEASE_PART_P22: dict[str, tuple[str, str, str]] = {
    "Sun": ("heart, bones & vital fluid", "হৃদযন্ত্র, হাড় ও প্রাণশক্তি", "हृदय, हड्डियाँ व जीवन शक्ति"),
    "Moon": ("stomach, fluids, breast, eyes & emotional balance", "পাকস্থলী, তরল, চোখ ও মানসিক প্রশান্তি", "पेट, तरल, नेत्र व मानसिक संतुलन"),
    "Mars": ("blood/hemoglobin, marrow, heat & injury caution", "রক্ত/হিমোগ্লোবিন, আঘাত ও শল্যচিকিৎসা", "रक्त/हीमोग्लोबिन, चोट व शल्य सावधानी"),
    "Mercury": ("respiratory, nervous system, spine & speech/hearing", "শ্বাসতন্ত্র, স্নায়ু ও মেরুদণ্ড", "श्वसन, स्नायु तंत्र व रीढ़"),
    "Jupiter": ("liver, metabolism, sugar & lipid balance", "লিভার, হজম ও সুগার-লিপিড ভারসাম্য", "लिवर, चयापचय व शुगर संतुलन"),
    "Venus": ("throat, kidneys, skin & metabolic sugar", "গলা, কিডনি, ত্বক ও সুগার", "गला, गुर्दा, त्वचा व शुगर"),
    "Saturn": ("joints, knees, gall bladder & chronic slow issues", "সন্ধিবাত, গলব্লাডার ও দীর্ঘস্থায়ী কষ্ট", "जोड़ों, पित्ताशय व दीर्घकालिक रोग"),
    "Rahu": ("sudden fevers, toxins & diagnostic ambiguity", "হঠাৎ জ্বর ও রোগ নির্ণয়ের জটিলতা", "आकस्मिक ज्वर व निदान जटिलता"),
    "Ketu": ("spine, urinary tract, ulcers & subtle nerve pain", "মেরুদণ্ড, মূত্রনালী ও স্নায়ু-ব্যথা", "रीढ़, मूत्र मार्ग व सूक्ष्म पीड़ा"),
}

PATHY_P24: dict[str, tuple[str, str, str]] = {
    "Sun": ("Allopathy / Clinical Modern Medicine", "অ্যালোপ্যাথি (আধুনিক চিকিৎসা)", "एलोपैथी (आधुनिक चिकित्सा)"),
    "Jupiter": ("Ayurveda & Herbal Constitutional Care", "আয়ুর্বেদ ও ভেষজ চিকিৎসা", "आयुर्वेद एवं प्राकृतिक चिकित्सा"),
    "Moon": ("Homeopathy & Gentle Fluid Remedies", "হোমিওপ্যাথি চিকিৎসা", "होम्योपैथी चिकित्सा"),
    "Venus": ("Homeopathy & Holistic Lifestyle Care", "হোমিওপ্যাথি ও সামগ্রিক পরিচর্যা", "होम्योपैथी एवं समग्र उपचार"),
    "Mercury": ("Electropathy / Neuro-Rehabilitative Therapy", "ইলেকট্রোপ্যাথি / স্নায়ু থেরাপি", "इलेक्ट्रोपैथी / न्यूरो थेरेपी"),
    "Rahu": ("Unani / Alternative Integrated Medicine", "ইউনানি বা বিকল্প চিকিৎসা", "यूनानी / वैकल्पिक चिकित्सा"),
    "Ketu": ("Mantra Healing, Yoga & Spiritual Therapy", "মন্ত্র চিকিৎসা, যোগ ও আধ্যাত্মিক থেরাপি", "मंत्र चिकित्सा, योग व आध्यात्मिक उपचार"),
    "Mars": ("Precision Surgery / Orthopedic & Physical Therapy", "সার্জারি বা ফিজিক্যাল থেরাপি", "शल्यक्रिया / फिजियोथेरेपी"),
    "Saturn": ("Chronic Physiotherapy & Long-Term Discipline", "দীর্ঘমেয়াদি ফিজিওথেরাপি ও নিয়মানুবর্তিতা", "दीर्घकालिक फिजियोथेरेपी व नियमित उपचार"),
}

PROPERTY_4CSL_P42_44: dict[str, tuple[str, str, str]] = {
    "Sun": ("Property via inheritance or govt allotment; often near government offices.", "পৈতৃক বা সরকারি সূত্রে প্রাপ্তি; বাড়ির কাছে সরকারি ভবন বা প্রতিষ্ঠানের সান্নিধ্য।", "पैतृक या सरकारी माध्यम से संपत्ति; घर के पास सरकारी भवन होने का योग।"),
    "Moon": ("Property often in mother's name or near a major water body; manage dampness/water.", "মায়ের নামে গৃহ বা জলাশয়ের নিকটবর্তী বসতি; জল/স্যাঁতসেঁতে ভাব সামলে চলা শ্রেয়।", "माता के नाम संपत्ति या जल स्रोत के निकट निवास; जल रिसाव का ध्यान रखें।"),
    "Mars": ("Easy real-estate acquisition, active home energy; keep 8/12 fire/electrical safety sharp.", "দ্রুত গৃহ/ভূমি লাভ; বাড়িতে বৈদ্যুতিক ও অগ্নি-সুরক্ষা বজায় রাখা উচিত।", "शीघ्र भूमि/भवन प्राप्ति; घर में अग्नि व विद्युत सुरक्षा का विशेष ध्यान रखें।"),
    "Mercury": ("Modern home with ample windows/gates, terrace garden or green/hilly surroundings.", "বহু জানালা-দরজা যুক্ত খোলামেলা বাগান-ঘেরা পরিবেশে প্রিয় আবাস।", "कई खिड़की-दरवाजों वाला खुला, हरा-भरा या बाग़ीचे वाला घर पसंद।"),
    "Jupiter": ("Spacious dwelling with peaceful, devotional ambiance & auspicious ceremonies.", "প্রশস্ত ও বৃহৎ গৃহ, শান্তিপূর্ণ আধ্যাত্মিক পরিবেশ ও শুভ অনুষ্ঠানের যোগ।", "विशाल, शांत व आध्यात्मिक वातावरण वाला घर जहाँ मांगलिक कार्य होते रहें।"),
    "Venus": ("Aesthetically decorated luxury home, comfort-filled interiors & easy home loans.", "নান্দনিক সাজসজ্জা, আধুনিক বিলাসবহুল পরিবেশ ও সহজ গৃহঋণের যোগ।", "सुंदर सजावट, सुख-सुविधाओं से परिपूर्ण घर व सरल होम लोन योग।"),
    "Saturn": ("Older/lived-in or rented preference initially; stability & ownership strengthen with maturity.", "প্রবীণদের উপস্থিতি বা পুরোনো/ভাড়া বাড়িতে বসবাস; বয়সের সাথে স্থায়ী গৃহযোগ দৃঢ় হয়।", "बुजुर्गों वाला या किराए/पुराने घर का योग; परिपक्वता के साथ स्थायी संपत्ति लाभ।"),
    "Rahu": ("Verify land title, history & Vastu cleansing thoroughly before purchase; often registered in spouse/family name.", "জমির ইতিহাস, দলিল ও বাস্তুশুদ্ধি ভালোভাবে যাচাই করে পরিবারের নামে কেনা বুদ্ধিমানের কাজ।", "खरीद से पहले जमीन का इतिहास, दस्तावेज व वास्तु जाँच अवश्य करें; परिवार के नाम खरीद शुभ।"),
    "Ketu": ("Early-childhood residence change possible; often a 2- or 3-side open corner property (sign lord refines outcome).", "শৈশবে বাসস্থান পরিবর্তন বা ২-৩ দিক খোলা কর্নার প্লটের যোগ (রাশিপতি চূড়ান্ত ফল দেয়)।", "बाल्यकाल में निवास परिवर्तन या 2-3 तरफ खुली कॉर्नर प्रॉपर्टी (राशि स्वामी फल तय करेगा)।"),
}

KARMA_GST_P15: dict[int, tuple[str, str, str, str]] = {
    6: (
        "6th House Activation",
        "Channel into daily fitness/exercise, competitive exam preparation, structured service & legal discipline.",
        "নিয়মিত শরীরচর্চা, প্রতিযোগিতামূলক পরীক্ষার প্রস্তুতি, সেবামূলক কাজ ও আইনি নিয়মানুবর্তিতায় শক্তি লাগান।",
        "नियमित व्यायाम, प्रतियोगी परीक्षा की तैयारी, सेवा कार्य व अनुशासन से 6ठे भाव की ऊर्जा को शुभ बनाएं।",
    ),
    8: (
        "8th House Activation",
        "Channel into deep research/data/occult astrology, insurance/audit work & periodic blood donation.",
        "গবেষণা, জ্যোতিষ/তথ্য বিশ্লেষণ, বিমা বা অডিট ক্ষেত্র এবং নিয়মিত রক্তদানের মাধ্যমে ৮ম ভাবকে শান্ত রাখুন।",
        "अनुसंधान, ज्योतिष/डेटा विश्लेषण, बीमा/ऑडिट कार्य व नियमित रक्तदान से 8वें भाव की ऊर्जा का सदुपयोग करें।",
    ),
    12: (
        "12th House Activation",
        "Channel into daily meditation, planned investments, export/remote global work & regular charity (avoid sudden nature penalties).",
        "নিয়মিত ধ্যান, পরিকল্পিত বিনিয়োগ, আমদানি-রপ্তানি/বহুজাতিক কাজ ও নিয়মিত দানের মাধ্যমে ১২শ ভাবের ব্যয়কে শুভ পথে চালিত করুন।",
        "ध्यान, सुनियोजित निवेश, एक्सपोर्ट/वैश्विक कार्य व नियमित दान से 12वें भाव के व्यय को सकारात्मक दिशा दें।",
    ),
}

GOLDEN_CAREER_P27: dict[int, tuple[str, str, str]] = {
    1: ("Self-driven consulting, branding, fitness & independent leadership", "স্বাধীন পরামর্শদাতা, ব্র্যান্ডিং ও নিজস্ব নেতৃত্ব", "स्वतंत्र परामर्श, ब्रांडिंग व स्वयं का नेतृत्व"),
    2: ("Banking, finance, wealth advisory, vocal media & jewelry/food", "ব্যাংকিং, অর্থ, বাণী-মাধ্যম ও পারিবারিক ব্যবসা", "बैंकिंग, वित्त, वाणी व पारिवारिक व्यवसाय"),
    3: ("Sales, marketing, IT communications, publishing, media & logistics", "মার্কেটিং, আইটি, প্রকাশনা, মিডিয়া ও যোগাযোগ", "मार्केटिंग, आईटी, मीडिया, प्रकाशन व संचार"),
    4: ("Real estate, construction, automobiles, agriculture & education", "রিয়েল এস্টেট, নির্মাণ, গাড়ি ও শিক্ষাক্ষেত্র", "रियल एस्टेट, निर्माण, वाहन व शिक्षा"),
    5: ("Advisory, astrology/solutions, product design, R&D, arts & sports", "উপদেষ্টা, প্রোডাক্ট ডিজাইন, সৃজনশীলতা, জ্যোতিষ ও শিক্ষা", "सलाहकार, प्रोडक्ट डिजाइन, कला, खेल व शोध"),
    6: ("Corporate/govt salaried service, healthcare, law & client support", "চাকরি, স্বাস্থ্যসেবা, আইন ও ক্লায়েন্ট অপারেশন", "नौकरी, स्वास्थ्य सेवा, कानून व संचालन"),
    7: ("Business, retail/trading, international partnerships & brokerage", "ব্যবসা, খুচরা বাণিজ্য, অংশীদারিত্ব ও আন্তর্জাতিক ডিল", "व्यापार, साझेदारी, रिटेल व क्लाइंट डील"),
    8: ("Deep research, analytics, insurance, metallurgy, surgery & occult", "গবেষণা, বিমা, অডিট, সার্জারি ও গভীর বিশ্লেষণ", "अनुसंधान, बीमा, ऑडिट, शल्य व गहन विश्लेषण"),
    9: ("Higher academia, law/judiciary, govt policy, publishing & travel", "উচ্চশিক্ষা, আইন/বিচার, সরকারি নীতি ও বিদেশ বাণিজ্য", "उच्च शिक्षा, न्याय, सरकारी नीति व विदेश व्यापार"),
    10: ("Executive authority, administration, management & fame/status", "প্রশাসনিক পদ, উচ্চ ব্যবস্থাপনা ও কর্পোরেট নেতৃত্ব", "प्रशासन, उच्च प्रबंधन व नेतृत्व"),
    11: ("Enterprise networks, social platforms, finance syndicates & gains", "বৃহৎ নেটওয়ার্ক, টেক প্ল্যাটফর্ম ও উচ্চ মুনাফা", "बड़े नेटवर्क, टेक प्लेटफॉर्म व लाभकारी उद्यम"),
    12: ("MNCs, hospitals, foreign collaborations, research labs & cloud ops", "বহুজাতিক সংস্থা, হাসপাতাল, রিসার্চ ল্যাব ও বিদেশ-সংযোগ", "बहुराष्ट्रीय कंपनी, अस्पताल, शोध व विदेश कार्य"),
}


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


def _sidereal_lon_safe(jd: float, pid: int, offset: float = 0.0) -> float:
    """Compute sidereal longitude safely across all ayanamsas & Moshier/DE440 backends.

    Workaround for pyswisseph Moshier C quirk where swe.TRUE_NODE + swe.FLG_SIDEREAL
    under SIDM_TRUE_PUSHYA raises `jd -0.001010 outside Moshier planet range`.
    """
    try:
        pos, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL)
        return (float(pos[0]) + offset) % 360.0
    except Exception:
        pos_trop, _ = swe.calc_ut(jd, pid, 0)
        ayan = float(swe.get_ayanamsa_ut(jd))
        return (float(pos_trop[0]) - ayan + offset) % 360.0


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
        star_h = (
            sorted({int(h) for h in (*(getattr(star_ps, "level_b", []) or []), *(getattr(star_ps, "level_d", []) or []))})
            if star_ps
            else []
        )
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
    """50 Categorized Book Evaluators (KP Basics P9-16 & Hidden Secrets Ch. 2-5)."""
    p_map = {p.name: p for p in planets}

    def houses_of(pl: str) -> list[int]:
        ps = sig_map.get(pl)
        return list(getattr(ps, "all_signified_houses", []) or []) if ps else []

    cat_labels: dict[str, tuple[str, str, str]] = {
        "career": ("Career & Business", "কর্ম ও ব্যবসা", "करियर व व्यापार"),
        "wealth": ("Wealth, Loans & Gains", "ধন, লোন ও আয়", "धन, ऋण व लाभ"),
        "marriage": ("Love, Marriage & Progeny", "প্রেম, বিবাহ ও সন্তান", "प्रेम, विवाह व संतान"),
        "property": ("Property & Tenancy", "সম্পত্তি ও ভাড়াটিয়া", "संपत्ति व किरायेदार"),
        "education": ("Education & Research", "শিক্ষা ও গবেষণা", "शिक्षा व शोध"),
        "legal_health": ("Legal, Travel & Health", "আইন, বিদেশ ও স্বাস্থ্য", "कानून, विदेश व स्वास्थ्य"),
    }

    # (key, cat, en, bn, hi, cusp_1_to_12, favorable_houses, negating_houses, natural_karaka)
    specs: list[tuple[str, str, str, str, str, int, list[int], list[int], str]] = [
        # --- Career & Business (12) ---
        ("job_steady", "career", "Salaried Job & Service", "স্থায়ী চাকরি ও কর্মসংস্থান", "नौकरी एवं स्थायी कार्य", 6, [2, 6, 10, 11], [5, 9, 12], "Saturn"),
        ("job_promotion", "career", "Promotion & Rise in Status", "চাকরিতে পদোন্নতি ও সম্মান", "नौकरी में पदोन्नति व मान", 10, [2, 6, 10, 11], [5, 8, 12], "Sun"),
        ("job_transfer", "career", "Transfer / Change of Place", "বদলি ও কর্মস্থল পরিবর্তন", "स्थान परिवर्तन / तबादला", 3, [3, 10, 11], [4], "Mercury"),
        ("job_new_along", "career", "New Job While Holding Current", "বর্তমান চাকরির সাথে নতুন সুযোগ", "वर्तमान नौकरी के साथ नया अवसर", 6, [2, 6, 10, 11], [5, 8], "Mercury"),
        ("job_reinstatement", "career", "Reinstatement After Break", "চাকরিতে পুনর্বহাল বা ফেরা", "नौकरी में पुनः बहाली", 10, [2, 6, 10, 11], [5, 8, 9], "Sun"),
        ("biz_main", "career", "Independent Business & Profit", "স্বাধীন ব্যবসা ও বাণিজ্যিক লাভ", "स्वतंत्र व्यापार एवं लाभ", 7, [2, 7, 10, 11], [5, 8, 12], "Mercury"),
        ("biz_partnership", "career", "Business Partnership", "ব্যবসায়িক অংশীদারিত্ব", "व्यापारिक साझेदारी", 7, [5, 7, 10, 11], [6, 8, 12], "Mercury"),
        ("biz_export", "career", "Export / International Trade", "রপ্তানি ও বৈদেশিক বাণিজ্য", "निर्यात / अंतर्राष्ट्रीय व्यापार", 10, [2, 6, 11, 12], [5, 8], "Rahu"),
        ("prof_it", "career", "IT, Software & Digital Tech", "আইটি, প্রোগ্রামিং ও ডিজিটাল টেক", "आईटी व सॉफ्टवेयर व्यवसाय", 10, [2, 6, 11, 3], [5, 8], "Mercury"),
        ("prof_medical", "career", "Medical / Healthcare Practice", "চিকিৎসা ও স্বাস্থ্যসেবা পেশা", "चिकित्सा एवं स्वास्थ्य सेवा", 6, [2, 6, 10, 11, 8], [5, 12], "Sun"),
        ("prof_legal_teaching", "career", "Teaching, Advisory & Legal Career", "শিক্ষকতা, উপদেষ্টা ও আইন পেশা", "शिक्षण, परामर्श व विधि करियर", 10, [2, 6, 9, 11, 4], [5, 8], "Jupiter"),
        ("prof_politics_media", "career", "Politics, Publication & Public Fame", "রাজনীতি, প্রকাশনা ও জনপরিচিতি", "राजनीति, प्रकाशन व प्रसिद्धि", 9, [2, 6, 10, 11, 3], [8, 12], "Sun"),
        # --- Wealth, Loans & Gains (9) ---
        ("wealth_status", "wealth", "Overall Financial Strength", "সার্বিক অর্থনৈতিক সচ্ছলতা", "आर्थिक स्थिति व धन संचय", 2, [2, 6, 11], [5, 8, 12], "Jupiter"),
        ("bank_loan", "wealth", "Bank Loan / Overdraft Approval", "ব্যাংক লোন ও ঋণ মঞ্জুর", "बैंक ऋण / ओवरड्राफ्ट स्वीकृति", 6, [2, 6, 11], [5, 8, 12], "Jupiter"),
        ("loan_repayment", "wealth", "Paying Back / Closing Debt", "ঋণ পরিশোধ ও দায়মুক্তি", "ऋण चुकाने व कर्ज मुक्ति", 12, [5, 8, 6], [2, 11], "Mars"),
        ("bank_account_jewels", "wealth", "Jewellery, Gold & Bank Deposits", "স্বর্ণালংকার ও ব্যাংক সঞ্চয়", "आभूषण व बैंक जमा पूंजी", 2, [2, 6, 11], [12, 8], "Venus"),
        ("insurance_medical_claim", "wealth", "Insurance & Medical Claims", "বিমা (Insurance) ও মেডিকেল ক্লেম", "बीमा व मेडिकल क्लेम प्राप्ति", 2, [2, 6, 8, 11], [5, 12], "Saturn"),
        ("speculation", "wealth", "Speculation, Stocks & Sudden Gain", "শেয়ার বাজার ও আকস্মিক লাভ", "शेयर व आकस्मिक धन लाभ", 8, [2, 6, 11], [5, 8, 12], "Rahu"),
        ("investment_gain", "wealth", "Profitable Capital Investment", "বিনিয়োগ থেকে নিরাপদ মুনাফা", "निवेश में लाभ प्राप्ति", 12, [2, 6, 11], [5, 8], "Jupiter"),
        ("inheritance", "wealth", "Inheritance, Legacy & Gifts", "উত্তরাধিকার ও পৈতৃক সম্পদ লাভ", "पैतृक संपत्ति व उपहार", 8, [2, 4, 6, 8, 11], [5, 12], "Saturn"),
        ("lost_recovery", "wealth", "Recovery of Lost Money / Articles", "হারানো জিনিস বা পাওনা টাকা ফেরা", "खोई वस्तु / रुका धन वापसी", 8, [2, 6, 11], [5, 8, 12], "Mercury"),
        # --- Marriage, Love & Progeny (8) ---
        ("marriage", "marriage", "Marriage & Partner Union", "বিবাহ ও জীবনসঙ্গী প্রাপ্তি", "विवाह एवं जीवनसाथी", 7, [2, 7, 11], [1, 6, 10, 12], "Venus"),
        ("engagement", "marriage", "Marriage Engagement Timing", "বিবাহের বাগদান ও কথাবার্তা", "सगाई एवं विवाह प्रस्ताव", 7, [3, 9, 11], [6, 12], "Venus"),
        ("love_marriage", "marriage", "Love Marriage Success", "প্রেম বিবাহের সাফল্য", "प्रेम विवाह सफलता", 5, [5, 7, 11], [4, 6, 12], "Venus"),
        ("second_marriage", "marriage", "Remarriage / Second Union", "দ্বিতীয় বিবাহ যোগ", "द्वितीय विवाह योग", 9, [2, 7, 9, 11], [1, 6, 10, 12], "Mercury"),
        ("marital_harmony", "marriage", "Marital Peace vs Separation Guard", "দাম্পত্য সুখ বনাম বিচ্ছেদ সতর্কতা", "दांपत्य सुख व अलगाव सुरक्षा", 7, [2, 7, 11], [1, 6, 8, 10, 12], "Venus"),
        ("childbirth", "marriage", "Pregnancy & First Childbirth", "সন্তান লাভ ও গর্ভধারণ", "संतान प्राप्ति व गर्भधारण", 5, [2, 5, 11], [1, 4, 10], "Jupiter"),
        ("second_child", "marriage", "Second Childbirth Yoga", "দ্বিতীয় সন্তান যোগ", "द्वितीय संतान योग", 7, [2, 7, 11], [6, 10, 12], "Jupiter"),
        ("desire_fulfillment", "marriage", "Fulfillment of Core Wishes", "মনোবাসনা পূরণ ও তৃপ্তি", "मनोकामना पूर्ति व संतोष", 11, [1, 5, 11], [8, 12], "Jupiter"),
        # --- Property & Tenancy (6) ---
        ("property_buy", "property", "Buying Home, Land or Vehicle", "বাড়ি, জমি বা গাড়ি ক্রয়", "भूमि, मकान या वाहन क्रय", 4, [4, 9, 11, 12], [3, 5, 8], "Mars"),
        ("property_sell", "property", "Selling Property / Real Estate", "সম্পত্তি বা জমি বিক্রি (১০ম ভাব)", "संपत्ति बिक्री (10वां भाव)", 10, [3, 5, 10], [4, 11], "Mars"),
        ("flat_possession", "property", "Possession / Moving into New Home", "নতুন ফ্ল্যাট বা গৃহে প্রবেশ", "नए घर / फ्लैट में प्रवेश", 4, [4, 9, 11], [3, 8], "Mars"),
        ("inherited_property", "property", "Inherited Real Estate / Vehicle", "পৈতৃক বাড়ি বা জমি প্রাপ্তি", "पैतृक मकान/वाहन प्राप्ति", 8, [4, 8, 11], [3, 12], "Saturn"),
        ("tenant_get", "property", "Getting a Good Tenant / Rent", "ভালো ভাড়াটিয়া ও ভাড়া আয়", "अच्छे किरायेदार की प्राप्ति", 6, [4, 6, 11], [3, 12], "Saturn"),
        ("tenant_vacate", "property", "Tenant Vacating Premises", "ভাড়াটিয়ার বাড়ি খালি করা", "किरायेदार द्वारा खाली करना", 9, [6, 8], [4, 11], "Mars"),
        # --- Education & Research (7) ---
        ("basic_edu", "education", "School & Foundational Education", "প্রাথমিক ও বুনিয়াদি শিক্ষা", "प्रारंभिक शिक्षा सफलता", 4, [4, 9, 11], [3, 8], "Mercury"),
        ("higher_edu", "education", "Higher Education & Scholarship", "উচ্চশিক্ষা ও স্কলারশিপ", "उच्च शिक्षा व छात्रवृत्ति", 9, [4, 9, 11], [3, 8], "Jupiter"),
        ("edu_engineering", "education", "Engineering & Technical Stream", "ইঞ্জিনিয়ারিং ও প্রযুক্তি বিদ্যা", "इंजीनियरिंग / तकनीकी शिक्षा", 4, [4, 10, 11], [3, 8], "Mars"),
        ("edu_medical", "education", "Medical & Clinical Science", "মেডিকেল বা চিকিৎসা শাস্ত্র", "चिकित्सा विज्ञान शिक्षा", 4, [4, 6, 11], [3, 8], "Sun"),
        ("edu_law", "education", "Law, Judiciary & Finance Study", "আইন (Law) ও অর্থনীতি শিক্ষা", "कानून व वित्त शिक्षा", 4, [4, 6, 9], [3, 8], "Jupiter"),
        ("edu_arts_sports", "education", "Fine Arts, Film & Sports Talent", "চারুকলা, অভিনয় ও ক্রীড়া প্রতিভা", "ललित कला, फिल्म व खेल प्रतिभा", 5, [4, 5, 6, 11], [3, 8], "Venus"),
        ("research_success", "education", "Deep Research, PhD & Invention", "গবেষণা, পিএইচডি ও উদ্ভাবন", "गहन शोध व अनुसंधान सफलता", 12, [6, 8, 11, 12], [5, 10], "Ketu"),
        # --- Legal, Travel & Health (8) ---
        ("contract_sign", "legal_health", "Signing Contracts & Negotiations", "চুক্তি স্বাক্ষর ও সফল সমঝোতা", "अनुबंध हस्ताक्षर व वार्ता", 3, [3, 6, 9, 11], [8, 12], "Mercury"),
        ("litigation", "legal_health", "Winning Litigation & Competition", "মামলা জয় ও প্রতিযোগিতা", "मुकदमा व प्रतियोगिता विजय", 6, [1, 6, 11], [4, 12], "Mars"),
        ("passport_visa", "legal_health", "Passport, Green Card & Visa", "পাসপোর্ট, ভিসা ও গ্রিন কার্ড", "पासपोर्ट, वीजा व ग्रीन कार्ड", 3, [3, 9, 11, 12], [4, 8], "Rahu"),
        ("foreign_pr", "legal_health", "Long Foreign Journey & Settlement", "বিদেশ যাত্রা ও দীর্ঘ প্রবাস", "विदेश यात्रा व स्थायी निवास", 12, [3, 9, 12], [4, 11], "Rahu"),
        ("long_life", "legal_health", "Vitality & Long Life Span", "দীর্ঘায়ু ও জীবনীশক্তি", "दीर्घायु एवं जीवन शक्ति", 1, [1, 5, 9, 11], [2, 7, 12, badhaka_house], "Sun"),
        ("health_cure", "legal_health", "Disease Recovery & Resilience", "রোগমুক্তি ও সুস্বাস্থ্য লাভ", "रोगमुक्ति व स्वास्थ्य लाभ", 6, [1, 5, 11], [6, 8, 12, badhaka_house], "Sun"),
        ("accident_guard", "legal_health", "Injury / Accident Shield Check", "দুর্ঘটনা ও আঘাত থেকে সুরক্ষা", "दुर्घटना व चोट सुरक्षा जांच", 1, [1, 5, 11], [8, 12], "Mars"),
        ("spiritual_discipline", "legal_health", "Spiritual Discipline & Guru Grace", "আধ্যাত্মিক সাধনা ও গুরুকৃপা", "आध्यात्मिक साधना व गुरु कृपा", 9, [5, 6, 9, 11], [3, 8], "Ketu"),
    ]

    out: list[dict[str, Any]] = []
    for key, cat, t_en, t_bn, t_hi, cusp_n, fav, neg, karaka in specs:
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

        book_note = ""
        if key == "property_buy" and not ({"Mars", "Saturn"} & {csl, csl_star, csl_sub}):
            book_note = _pick(
                lang,
                "Book P40: Mars or Saturn linkage in Dasha strengthens property registry.",
                "বই পৃষ্ঠা ৪০: দশায় মঙ্গল বা শনির সংযোগ থাকলে জমি/বাড়ি রেজিস্ট্রি সহজ হয়।",
                "पुस्तक पृष्ठ 40: दशा में मंगल या शनि के जुड़ाव से संपत्ति पंजीकरण पक्का होता है।",
            )
        elif key == "job_transfer" and (csl_retro or star_retro):
            book_note = _pick(
                lang,
                "Book P35: Retrograde CSL/Star indicates transfer name may pause until planet turns direct.",
                "বই পৃষ্ঠা ৩৫: CSL বা তার নক্ষত্র বক্রী থাকলে ট্রান্সফার লিস্টে নাম আসতে বিলম্ব হয়।",
                "पुस्तक पृष्ठ 35: वक्री CSL/नक्षत्र होने पर तबादला सूची में नाम आने में प्रतीक्षा संभव है।",
            )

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

        c_tri = cat_labels.get(cat, (cat, cat, cat))
        out.append(
            {
                "key": key,
                "category": cat,
                "category_label": _pick(lang, *c_tri),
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
                "book_note": book_note,
            }
        )
    return out


def _rp_hierarchy_and_transits(
    *,
    rp_casting: Any,
    ayanamsa_code: str,
    lat: float,
    lon: float,
    tz_offset: float,
    lang: str,
) -> dict[str, Any]:
    """P56-60: 7-Tier RP Hierarchy + Year (Jupiter) / Month (Sun) / Day (Moon) / Hour (Lagna) Pinpointer."""
    fruitful = list(getattr(rp_casting, "fruitful_planets", None) or [])
    fruitful_set = set(fruitful)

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

    jupiter_windows: list[dict[str, str]] = []
    sun_windows: list[dict[str, str]] = []
    moon_windows: list[dict[str, str]] = []
    lagna_windows: list[dict[str, str]] = []

    def _scan_body_windows(
        *,
        body_id: int | None,
        total_steps: int,
        step_hours: float,
        max_windows: int,
        time_fmt: str,
        use_asc: bool = False,
    ) -> list[dict[str, str]]:
        wins: list[dict[str, str]] = []
        now_u = datetime.now(UTC)
        in_win = False
        w_start = ""
        w_s_idx = 0
        w_star_l = ""
        for step in range(total_steps):
            dt_utc = now_u + timedelta(hours=step * step_hours)
            dt_disp = dt_utc + timedelta(hours=tz_offset)
            jd = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, dt_utc.hour + dt_utc.minute / 60.0)
            if use_asc:
                _, ascmc = sidereal_houses(jd, lat, lon, b"P")
                deg = float(ascmc[0]) % 360.0
            else:
                deg = _sidereal_lon_safe(jd, int(body_id or swe.SUN))
            s_idx = int(deg / 30.0) % 12
            sign_l = RASHIS_DATA[s_idx]["lord"]
            _, star_l = _nak_name_and_lord(deg)
            hit = (sign_l in fruitful_set) and (star_l in fruitful_set)
            if hit and not in_win:
                in_win = True
                w_start = dt_disp.strftime(time_fmt)
                w_s_idx = s_idx
                w_star_l = star_l
            elif (not hit or step == total_steps - 1) and in_win:
                in_win = False
                wins.append(
                    {
                        "start_date": w_start,
                        "end_date": dt_disp.strftime(time_fmt),
                        "sign": _sign_name(w_s_idx, lang),
                        "sign_lord": _pl(RASHIS_DATA[w_s_idx]["lord"], lang),
                        "star_lord": _pl(w_star_l, lang),
                    }
                )
                if len(wins) >= max_windows:
                    break
        return wins

    if fruitful_set:
        swe_mode = AYANAMSA_SWE_MAP.get(str(ayanamsa_code).lower(), (swe.SIDM_KRISHNAMURTI, ""))[0]
        try:
            swe.set_sid_mode(swe_mode)
            jupiter_windows = _scan_body_windows(
                body_id=swe.JUPITER, total_steps=180, step_hours=24.0 * 10, max_windows=3, time_fmt="%d-%m-%Y"
            )
            sun_windows = _scan_body_windows(
                body_id=swe.SUN, total_steps=365, step_hours=24.0, max_windows=3, time_fmt="%d-%m-%Y"
            )
            moon_windows = _scan_body_windows(
                body_id=swe.MOON, total_steps=120, step_hours=6.0, max_windows=4, time_fmt="%d-%m-%Y"
            )
            lagna_windows = _scan_body_windows(
                body_id=None, total_steps=96, step_hours=0.25, max_windows=4, time_fmt="%d-%m %H:%M", use_asc=True
            )
        finally:
            swe.set_sid_mode(swe.SIDM_LAHIRI)

    return {
        "hierarchy": hierarchy,
        "jupiter_year_windows": jupiter_windows,
        "sun_month_windows": sun_windows,
        "moon_day_windows": moon_windows,
        "lagna_hour_windows": lagna_windows,
        "lagna_hour_rule": _pick(
            lang,
            "Book P60: For events within 24 hours, watch rising Ascendant (Lagna) transiting a Fruitful RP Sign & Nakshatra.",
            "বই পৃষ্ঠা ৬০: ২৪ ঘণ্টার ভেতর ঘটনা ঘটার সময় নির্ণয়ে বর্তমান লগ্ন যখন আপনার Fruitful Ruling Planets-এর রাশি ও নক্ষত্রে প্রবেশ করে, ঠিক তখনই ঘটনা ঘটে।",
            "पुस्तक पृष्ठ 60: 24 घंटे के भीतर घटना हेतु जब गोचर लग्न सक्रिय Fruitful Ruling Planets की राशि व नक्षत्र में प्रवेश करता है, तब घटना घटती है।",
        ),
    }


def _dasha_pravesh_paddhati(
    *,
    dashas_list: list[Any],
    sig_map: dict[str, Any],
    ayanamsa_code: str,
    lang: str,
) -> list[dict[str, Any]]:
    """Ch. 8 (P61-65): Check AD Lord's sidereal transit sign at AD entry date across MD boundaries."""
    flat_ads: list[tuple[str, Any]] = []
    for md in dashas_list:
        for ad in getattr(md, "sub_periods", []) or []:
            flat_ads.append((md.lord, ad))

    if not flat_ads:
        return []

    cur_idx = next((i for i, (_, a) in enumerate(flat_ads) if getattr(a, "is_current", False)), 0)
    picked = flat_ads[max(0, cur_idx) : cur_idx + 6]

    swe_mode = AYANAMSA_SWE_MAP.get(str(ayanamsa_code).lower(), (swe.SIDM_KRISHNAMURTI, ""))[0]
    entries: list[dict[str, Any]] = []
    try:
        swe.set_sid_mode(swe_mode)
        for md_lord, ad in picked:
            try:
                dt = datetime.strptime(ad.start_date, "%d-%m-%Y")
            except ValueError:
                continue
            jd = swe.julday(dt.year, dt.month, dt.day, 12.0)
            if ad.lord == "Ketu":
                lon = _sidereal_lon_safe(jd, swe.TRUE_NODE, offset=180.0)
            else:
                pid = PLANET_PID.get(ad.lord, swe.JUPITER)
                lon = _sidereal_lon_safe(jd, pid)

            s_idx = int(lon / 30.0) % 12
            sign_lord = RASHIS_DATA[s_idx]["lord"]
            nak_name, star_lord = _nak_name_and_lord(lon)
            sl_houses = list(getattr(sig_map.get(sign_lord), "all_signified_houses", []) or [])
            good = len(set(sl_houses) & {1, 2, 4, 5, 6, 9, 10, 11})
            bad = len(set(sl_houses) & {8, 12})
            tone = "positive" if good > bad else ("caution" if bad > good else "neutral")

            verdict = _pick(
                lang,
                f"At {md_lord}/{ad.lord} AD entry ({ad.start_date}), {ad.lord} transits {SIGN_EN[s_idx]} (Sign Lord: {sign_lord}, Star: {nak_name}) — activating {sign_lord}'s natal houses {sl_houses}.",
                f"{_pl(md_lord, 'bn')}/{_pl(ad.lord, 'bn')} অন্তর্দশা প্রবেশের দিন ({ad.start_date}) {SIGN_BN[s_idx]} রাশিতে ({_pl(sign_lord, 'bn')}-এর ক্ষেত্র, {_pl(star_lord, 'bn')} নক্ষত্র) অবস্থান করে — ফলে {_pl(sign_lord, 'bn')}-এর {sl_houses} ভাবের ফল সক্রিয় হয়।",
                f"{_pl(md_lord, 'hi')}/{_pl(ad.lord, 'hi')} अंतर्दशा प्रवेश ({ad.start_date}) पर {SIGN_HI[s_idx]} राशि (स्वामी {_pl(sign_lord, 'hi')}, नक्षत्र {_pl(star_lord, 'hi')}) में रहेगा — इस अवधि में {_pl(sign_lord, 'hi')} के भाव {sl_houses} मुख्य फल देंगे।",
            )
            entries.append(
                {
                    "md_lord": _pl(md_lord, lang),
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
    """Precompute relative Lagna rotations for all 12 BHAVA pivots (1st Self .. 12th Foreign/Spend)."""
    pivots = [
        (1, "1st Lagna (Self & Vitality)", "১ম লগ্ন (নিজস্ব ও স্বাস্থ্য)", "पहला लग्न (स्वयं व स्वास्थ्य)"),
        (2, "2nd House (Family & Accumulated Wealth)", "২য় ভাব (পরিবার ও সঞ্চয়)", "दूसरा भाव (परिवार व धन)"),
        (3, "3rd House (Younger Sibling & Contracts)", "৩য় ভাব (কনিষ্ঠ সহোদর ও চুক্তি)", "तीसरा भाव (छोटा भाई-बहन)"),
        (4, "4th House (Mother, Home & Property)", "৪র্থ ভাব (মাতা, গৃহ ও সম্পত্তি)", "चौथा भाव (माता, घर व संपत्ति)"),
        (5, "5th House (Children, Romance & Creativity)", "৫ম ভাব (সন্তান ও সৃজনশীলতা)", "पांचवां भाव (संतान व प्रेम)"),
        (6, "6th House (Service, Loans & Litigation)", "৬ষ্ঠ ভাব (চাকরি, ঋণ ও মামলা)", "छठा भाव (नौकरी, ऋण व शत्रु)"),
        (7, "7th House (Spouse & Business Partner)", "৭ম ভাব (জীবনসঙ্গী ও অংশীদার)", "सातवां भाव (जीवनसाथी व साझेदारी)"),
        (8, "8th House (Inheritance & In-Laws Wealth)", "৮ম ভাব (উত্তরাধিকার ও গবেষণা)", "आठवां भाव (पैतृक धन व शोध)"),
        (9, "9th House (Father, Guru & Higher Luck)", "৯ম ভাব (পিতা, গুরু ও ভাগ্য)", "नौवां भाव (पिता, गुरु व भाग्य)"),
        (10, "10th House (Career, Command & Status)", "১০ম ভাব (কর্ম, পদ ও প্রতিষ্ঠা)", "दसवां भाव (कर्म व प्रतिष्ठा)"),
        (11, "11th House (Elder Sibling, Friends & Gains)", "১১শ ভাব (জ্যেষ্ঠ সহোদর ও আয়)", "ग्यारहवां भाव (बड़े भाई-बहन व लाभ)"),
        (12, "12th House (Foreign Land & Secret Expenditure)", "১২শ ভাব (বিদেশ ও ব্যয়)", "बारहवां भाव (विदेश व व्यय)"),
    ]
    cusp_map = {c.cusp: c for c in cusps}
    rotations: list[dict[str, Any]] = []
    for base_h, t_en, t_bn, t_hi in pivots:
        rows = []
        for rel in range(1, 13):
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


def _build_clinical_profile(
    *,
    cusps: list[Any],
    planets: list[Any],
    sig_map: dict[str, Any],
    badhaka_house: int,
    dashas_list: list[Any],
    is_horary: bool,
    lang: str,
) -> dict[str, Any]:
    """Book Ch. 2 (P21-24) Longevity, Medical Pathy, Disease Profile + Ch. 1 (P12-15) GST Utilization."""
    p_map = {p.name: p for p in planets}

    def _csl_chain(house_num: int) -> tuple[str, str, set[int]]:
        csl = cusps[house_num - 1].sub_lord
        cp = p_map.get(csl)
        st = cp.star_lord if cp else ""
        hs = set(getattr(sig_map.get(csl), "all_signified_houses", []) or [])
        if st:
            hs |= set(getattr(sig_map.get(st), "all_signified_houses", []) or [])
        return csl, st, hs

    # 1. Longevity (1st CSL P21)
    csl1, st1, h1 = _csl_chain(1)
    long_hits = sorted(h1 & {1, 5, 9, 11})
    short_hits = sorted(h1 & {2, 7, 12, badhaka_house})
    if len(long_hits) > len(short_hits) or len(long_hits) >= 2:
        long_label = _pick(lang, "Long & Resilient Span", "দীর্ঘ ও স্থিতিশীল আয়ু যোগ", "दीर्घ एवं सुदृढ़ आयु योग")
        long_tone = "positive"
    elif len(short_hits) > len(long_hits):
        long_label = _pick(lang, "Sensitive Vitality (Preventive Care)", "স্বাস্থ্য-সতর্কতা প্রয়োজনীয়", "स्वास्थ्य व सावधानी आवश्यक")
        long_tone = "caution"
    else:
        long_label = _pick(lang, "Balanced Medium Span", "মধ্যম ও ভারসাম্যপূর্ণ আয়ু যোগ", "संतुलित मध्यम आयु योग")
        long_tone = "neutral"

    # 2. Recommended Pathy (5th CSL P24)
    csl5, st5, _ = _csl_chain(5)
    pathy_planet = st5 if st5 in PATHY_P24 else csl5
    pathy_text = _pick(lang, *PATHY_P24.get(pathy_planet, ("Integrated Modern & Holistic Care", "সমন্বিত আধুনিক ও প্রাকৃতিক চিকিৎসা", "एकीकृत आधुनिक व पारंपरिक चिकित्सा")))

    # 3. Disease Organ Signature (6th CSL + Star + Bhava-6 occupants P22-23)
    csl6, st6, h6 = _csl_chain(6)
    bh6_planets = [p.name for p in planets if int(getattr(p, "bhav_house", 0) or 0) == 6]
    vuln_sources = []
    for pl_k in dict.fromkeys([csl6, st6, *bh6_planets]):
        if pl_k in DISEASE_PART_P22:
            vuln_sources.append(f"{_pl(pl_k, lang)}: {_pick(lang, *DISEASE_PART_P22[pl_k])}")
    horary_doctor_note = (
        _pick(
            lang,
            "Horary Rule P23: 6th CSL/Star connects Mercury — consult a second medical opinion or adjust current medicine.",
            "বই পৃষ্ঠা ২৩: ৬ষ্ঠ CSL বা তার নক্ষত্র বুধ যুক্ত হলে ডাক্তার বা বর্তমান ওষুধ পরিবর্তনের পরামর্শ নিতে হয়।",
            "पुस्तक पृष्ठ 23: 6ठा CSL/नक्षत्र बुध से जुड़ा होने पर डॉक्टर या दवा बदलने का परामर्श शुभ रहता है।",
        )
        if is_horary and ("Mercury" in (csl6, st6))
        else ""
    )

    # 4. Active 6/8/12 Karma GST Utilization (P12-15)
    cur_md = next((m for m in dashas_list if m.is_current), dashas_list[0] if dashas_list else None)
    cur_ad = next((a for a in (cur_md.sub_periods if cur_md else []) if a.is_current), None)
    active_lords = [x for x in (cur_md.lord if cur_md else "", cur_ad.lord if cur_ad else "") if x]
    active_houses: set[int] = set()
    for al in active_lords:
        active_houses |= set(getattr(sig_map.get(al), "all_signified_houses", []) or [])
    gst_advice = []
    for h_num in (6, 8, 12):
        if h_num in active_houses and h_num in KARMA_GST_P15:
            t_en, d_en, d_bn, d_hi = KARMA_GST_P15[h_num]
            bn_t = {6: "৬ষ্ঠ ভাব সক্রিয়", 8: "৮ম ভাব সক্রিয়", 12: "১২শ ভাব সক্রিয়"}[h_num]
            hi_t = {6: "6ठा भाव सक्रिय", 8: "8वां भाव सक्रिय", 12: "12वां भाव सक्रिय"}[h_num]
            gst_advice.append(
                {
                    "house": h_num,
                    "title": _pick(lang, t_en, bn_t, hi_t),
                    "guidance": _pick(lang, d_en, d_bn, d_hi),
                }
            )

    return {
        "longevity": {
            "csl": _pl(csl1, lang),
            "star": _pl(st1, lang) if st1 else "—",
            "label": long_label,
            "tone": long_tone,
            "favorable_hits": long_hits,
            "sensitive_hits": short_hits,
        },
        "recommended_pathy": {
            "cusp_csl": _pl(csl5, lang),
            "guiding_planet": _pl(pathy_planet, lang),
            "pathy": pathy_text,
        },
        "disease_profile": {
            "sixth_csl": _pl(csl6, lang),
            "sixth_star": _pl(st6, lang) if st6 else "—",
            "signified": sorted(h6),
            "vulnerabilities": vuln_sources,
            "horary_doctor_note": horary_doctor_note,
        },
        "karma_utilization": gst_advice,
    }


def _build_deep_life_insights(
    *,
    cusps: list[Any],
    planets: list[Any],
    sig_map: dict[str, Any],
    dashas_list: list[Any],
    lang: str,
) -> dict[str, Any]:
    """Ch. 3 (P27-39), Ch. 4 (P41-44) & Ch. 5 (P46-51) Exact Personalized Synthesis."""
    p_map = {p.name: p for p in planets}

    def _h(pl: str) -> set[int]:
        return set(getattr(sig_map.get(pl), "all_signified_houses", []) or [])

    # --- 1. Career: Golden Rule 1 + MD-AD 2nd/12th Relative Spacing (P33) ---
    csl10 = cusps[9].sub_lord
    csl10_p = p_map.get(csl10)
    csl10_star = csl10_p.star_lord if csl10_p else ""
    golden_house = int(getattr(p_map.get(csl10_star), "bhav_house", 0) or 0)
    golden_desc = (
        _pick(lang, *GOLDEN_CAREER_P27[golden_house])
        if golden_house in GOLDEN_CAREER_P27
        else ""
    )

    cur_md = next((m for m in dashas_list if m.is_current), dashas_list[0] if dashas_list else None)
    cur_ad = next((a for a in (cur_md.sub_periods if cur_md else []) if a.is_current), None)
    md_ad_relation = ""
    if cur_md and cur_ad:
        md_p = p_map.get(cur_md.lord)
        ad_p = p_map.get(cur_ad.lord)
        if md_p and ad_p:
            rel_h = ((int(ad_p.bhav_house) - int(md_p.bhav_house)) % 12) + 1
            if rel_h == 2:
                md_ad_relation = _pick(
                    lang,
                    f"Book P33: Active AD {_pl(cur_ad.lord, 'en')} sits 2nd from MD {_pl(cur_md.lord, 'en')} — favorable wealth accumulation flow.",
                    f"বই পৃষ্ঠা ৩৩: বর্তমান অন্তর্দশা {_pl(cur_ad.lord, 'bn')} মহাদশা {_pl(cur_md.lord, 'bn')}-এর ২য় স্থানে থাকায় অর্থ সঞ্চয় ও আয় বৃদ্ধি পাবে।",
                    f"पुस्तक पृष्ठ 33: वर्तमान अंतर्दशा {_pl(cur_ad.lord, 'hi')} महादशा {_pl(cur_md.lord, 'hi')} से दूसरे स्थान में है — धन वृद्धि का योग।",
                )
            elif rel_h == 12:
                md_ad_relation = _pick(
                    lang,
                    f"Book P33: Active AD {_pl(cur_ad.lord, 'en')} sits 12th from MD {_pl(cur_md.lord, 'en')} — control expenditure & unplanned outflows.",
                    f"বই পৃষ্ঠা ৩৩: বর্তমান অন্তর্দশা {_pl(cur_ad.lord, 'bn')} মহাদশা {_pl(cur_md.lord, 'bn')}-এর ১২শ স্থানে থাকায় খরচ ও ক্ষতির বিষয়ে সংযত থাকুন।",
                    f"पुस्तक पृष्ठ 33: वर्तमान अंतर्दशा {_pl(cur_ad.lord, 'hi')} महादशा {_pl(cur_md.lord, 'hi')} से 12वें स्थान में है — अनावश्यक खर्च से बचें।",
                )
            else:
                md_ad_relation = _pick(
                    lang,
                    f"Active AD {_pl(cur_ad.lord, 'en')} sits {rel_h}th from MD {_pl(cur_md.lord, 'en')} in Bhava Chalit.",
                    f"চলতি অন্তর্দশা {_pl(cur_ad.lord, 'bn')} ভব চলিত ছকে মহাদশা {_pl(cur_md.lord, 'bn')} থেকে {rel_h}-ম স্থানে অবস্থিত।",
                    f"सक्रिय अंतर्दशा {_pl(cur_ad.lord, 'hi')} महादशा {_pl(cur_md.lord, 'hi')} से {rel_h}वें भाव में स्थित है।",
                )

    # --- 2. Property Ambience (4th CSL P42-44) & Loan Medium (6th CSL P37-38) ---
    csl4 = cusps[3].sub_lord
    prop_text = _pick(lang, *PROPERTY_4CSL_P42_44.get(csl4, ("Standard residential acquisition dynamics.", "সাধারণ গৃহ/ভূমি ক্রয়ের যোগ।", "सामान्य संपत्ति योग।")))
    benefics = {"Moon", "Venus", "Jupiter", "Mercury"}
    cur_dasha_benefic = bool(cur_ad and cur_ad.lord in benefics)
    ambience_note = (
        _pick(
            lang,
            f"Book P41: Active AD ({_pl(cur_ad.lord, 'en') if cur_ad else ''}) is a natural benefic — property bought now tends to have pleasing aesthetics.",
            f"বই পৃষ্ঠা ৪১: চলতি অন্তর্দশা ({_pl(cur_ad.lord, 'bn') if cur_ad else ''}) শুভ গ্রহ হওয়ায় এই সময়ে কেনা বাড়ি/গাড়ি দৃষ্টিনন্দন ও মনোরম হয়।",
            f"पुस्तक पृष्ठ 41: सक्रिय अंतर्दशा ({_pl(cur_ad.lord, 'hi') if cur_ad else ''}) शुभ ग्रह होने से इस समय खरीदी गई संपत्ति आकर्षक होती है।",
        )
        if cur_dasha_benefic
        else _pick(
            lang,
            f"Book P41: Active AD ({_pl(cur_ad.lord, 'en') if cur_ad else ''}) is a natural malefic — focus on structural quality & paperwork.",
            f"বই পৃষ্ঠা ৪১: চলতি অন্তর্দশা ({_pl(cur_ad.lord, 'bn') if cur_ad else ''}) ক্রূর গ্রহ হওয়ায় সম্পত্তি কেনার সময় কাঠামো ও দলিল যাচাই অগ্রাধিকার দিন।",
            f"पुस्तक पृष्ठ 41: सक्रिय अंतर्दशा ({_pl(cur_ad.lord, 'hi') if cur_ad else ''}) क्रूर ग्रह होने से निर्माण व दस्तावेज पर ध्यान दें।",
        )
    )

    csl6 = cusps[5].sub_lord
    csl6_p = p_map.get(csl6)
    csl6_h = _h(csl6) | (_h(csl6_p.star_lord) if csl6_p else set())
    collateral_notes = []
    if 4 in csl6_h:
        collateral_notes.append(_pick(lang, "Property mortgage (4th)", "সম্পত্তি বন্ধক (৪র্থ)", "संपत्ति गिरवी (चौथा)"))
    if 2 in csl6_h:
        collateral_notes.append(_pick(lang, "Gold / jewelry / savings (2nd)", "স্বর্ণালংকার বা সঞ্চয় (২য়)", "स्वर्ण / बचत (दूसरा)"))
    if 8 in csl6_h:
        collateral_notes.append(_pick(lang, "Insurance / PF / in-laws (8th)", "বিমা বা পলিসি (৮ম)", "बीमा पॉलिसी (आठवां)"))
    if 6 in csl6_h:
        collateral_notes.append(_pick(lang, "Employer / workplace loan (6th)", "কর্মক্ষেত্র বা ব্যাংক (৬ষ্ঠ)", "कार्यस्थल / बैंक ऋण (छठा)"))

    # --- 3. Partner & Relationship Profile (7th CSL & 4th CSL P46-51) ---
    csl7 = cusps[6].sub_lord
    csl7_p = p_map.get(csl7)
    csl7_h = _h(csl7) | (_h(csl7_p.star_lord) if csl7_p else set())
    csl4_h = _h(csl4) | (_h(p_map[csl4].star_lord) if csl4 in p_map else set())
    working_spouse = {4, 8, 12}.issubset(csl4_h) or len(csl4_h & {4, 8, 12}) >= 2

    if csl7 == "Saturn":
        age_gap = _pick(lang, "Larger age difference or mature/older partner tendency (Book P49).", "বয়সের ব্যবধান তুলনামূলক বেশি বা পরিণত জীবনসঙ্গী (বই পৃষ্ঠা ৪৯)।", "आयु अंतर अधिक या परिपक्व जीवनसाथी का योग (पृष्ठ 49)।")
    elif csl7 in ("Rahu", "Ketu"):
        age_gap = _pick(lang, "Unorthodox / inter-caste, cross-cultural or distinctive background match (Book P49).", "ভিন্ন সংস্কৃতি, প্রথা-বহির্ভূত বা দূরবর্তী পটভূমির সঙ্গী (বই পৃষ্ঠা ৪৯)।", "गैर-पारंपरिक या अंतर-सांस्कृतिक विवाह का संकेत (पृष्ठ 49)।")
    else:
        age_gap = _pick(lang, "Normal 2–4 year age balance typical (Book P49).", "স্বাভাবিক ২–৪ বছরের বয়স ব্যবধান (বই পৃষ্ঠা ৪৯)।", "सामान्य 2–4 वर्ष का आयु अंतर (पृष्ठ 49)।")

    how_meet = []
    if 4 in csl7_h:
        how_meet.append(_pick(lang, "Same city or familiar locality (4th house)", "একই শহর বা পরিচিত এলাকা (৪র্থ ভাব)", "समान शहर या परिचित क्षेत्र"))
    if (csl7 == "Mercury" or (csl7_p and csl7_p.star_lord == "Mercury")) and 3 in csl7_h:
        how_meet.append(_pick(lang, "Online portal, social media or news link (Mercury + 3rd)", "অনলাইন পোর্টাল বা যোগাযোগ মাধ্যম (বুধ + ৩য়)", "ऑनलाइन माध्यम / सोशल मीडिया"))
    if (csl7 == "Venus" or (csl7_p and csl7_p.star_lord == "Venus")) and 3 in csl7_h:
        how_meet.append(_pick(lang, "Formal matrimony bureau / Vivah Mandal (Venus + 3rd)", "বিবাহ মণ্ডল বা আনুষ্ঠানিক ঘটকালি (শুক্র + ৩য়)", "विवाह मंडल / पारिवारिक माध्यम"))
    if not how_meet:
        how_meet.append(_pick(lang, "Introduced via extended family / friend network (2/11th)", "পরিবার বা বন্ধুমহলের মাধ্যমে পরিচয় (২/১১শ)", "परिवार व मित्रों के माध्यम से परिचय"))

    return {
        "career_selector": {
            "tenth_csl": _pl(csl10, lang),
            "star_lord": _pl(csl10_star, lang) if csl10_star else "—",
            "golden_house": golden_house or None,
            "golden_domain": golden_desc,
            "md_ad_relation": md_ad_relation,
        },
        "property_loan": {
            "fourth_csl": _pl(csl4, lang),
            "property_profile": prop_text,
            "ambience_note": ambience_note,
            "sixth_csl": _pl(csl6, lang),
            "loan_mediums": collateral_notes or [_pick(lang, "Standard personal/bank documentation", "সাধারণ ব্যাংক নথিপত্র", "सामान्य बैंक दस्तावेज")],
        },
        "relationship_profile": {
            "seventh_csl": _pl(csl7, lang),
            "working_partner": working_spouse,
            "age_difference_note": age_gap,
            "meeting_mediums": how_meet,
        },
    }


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
    lat: float = 22.5726,
    lon: float = 88.3639,
    tz_offset: float = 5.5,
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
            lat=lat,
            lon=lon,
            tz_offset=tz_offset,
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
            "planetary_43day_remedies": [
                {
                    "planet": _pl(item["planet"], lang),
                    "planet_key": item["planet"],
                    "diseases": _pick(lang, *item["diseases"]),
                    "remedy": _pick(lang, *item["remedy"]),
                }
                for item in PLANET_43DAY_BOOK_DATA
            ],
            "gayatri_9": [
                {
                    "planet": _pl(g["planet"], lang),
                    "mantra": g[mantra_key],
                }
                for g in PLANET_GAYATRI_9
            ],
        },
        "clinical_profile": _build_clinical_profile(
            cusps=cusps,
            planets=planets,
            sig_map=sig_map,
            badhaka_house=badhaka_house,
            dashas_list=dashas_list,
            is_horary=is_horary,
            lang=lang,
        ),
        "deep_life_insights": _build_deep_life_insights(
            cusps=cusps,
            planets=planets,
            sig_map=sig_map,
            dashas_list=dashas_list,
            lang=lang,
        ),
    }
