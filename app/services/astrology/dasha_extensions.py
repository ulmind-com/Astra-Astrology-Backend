"""Multi-canon Dasha extensions unifying all client resources for /dasha-calculator.

Reuses existing canonical modules without duplicating formulas:
1. KP Astrology DBA Significators, Sub-Lord Promise & Ruling Planets Match
2. Jaimini Chara Dasha, 12 Antardashas & 7 Chara Karakas (jaimini.py)
3. BPHS Kalachakra Dasha with Genuine Gati (Simhavalokana/Manduka/Markata), Deha & Jeeva (vedic_advanced_charts.py)
4. Ashtottari Dasha 28-Star incl. Abhijit + Antardashas & BPHS applicability (vedic_advanced_charts.py)
5. Tajika Mudda Annual Dasha (mudda_dasha.py)
6. 1952 Lal Kitab 35-Year Cycle, Chart Kinds, Dormancy (Soya) & Annual House Remedies (lal_kitab_engine.py)
7. Vedic Numerology 4-Tier 45-Year Dasha & Friend/Neutral/Enemy Bands (vedic_numerology.py)
8. BNN Dasha-Lord x Live Transit Overlays, Gender-Aware Vakri Past Karma & MEDICAL ASTRO 1 Organ Watch + Siddh Sutras
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.services.astrology.ephemeris import swe
from app.services.astrology.gochar import SIGNS_BN as SIGN_BN
from app.services.astrology.gochar import SIGNS_EN as SIGN_EN
from app.services.astrology.gochar import SIGNS_HI as SIGN_HI
from app.services.astrology.gochar import house_name
from app.services.astrology.jaimini import chara_dasha, compute_jaimini_chara_karakas
from app.services.astrology.lal_kitab_engine import (
    MAX_TABLE_AGE,
    analyse as lk_analyse,
    annual_houses as lk_annual_houses,
    cycle_35,
    debts,
    planet_table as lk_planet_table,
    running_year as lk_running_year,
)
from app.services.astrology.mudda_dasha import lord_at, mudda_dasha
from app.services.astrology.numerology_engine import calculate_bhagyank, calculate_mulank
from app.services.astrology.siddh_sutras import (
    evaluate_kundli_siddh_sutras,
    evaluate_lagna_gochar_overlays,
)
from app.services.astrology.tajika import solar_return_jd
from app.services.astrology.vedic_advanced_charts import (
    calculate_ashtottari_dasha,
    calculate_kalachakra_dasha,
)
from app.services.astrology.vedic_numerology import calculate_vedic_numerology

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

SIGN_LORDS = (
    "Mars",
    "Venus",
    "Mercury",
    "Moon",
    "Sun",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Saturn",
    "Jupiter",
)

# Authentic Vedic Tantrokta Beej Mantras & Weekday Remedies per Graha
PLANET_REMEDY_DATA: dict[str, dict[str, Any]] = {
    "Sun": {
        "mantra_dev": "ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः",
        "mantra_bn": "ওঁ হ্রাং হ্রীং হ্রৌং সঃ সূর্যায় নমঃ",
        "mantra_en": "Om Hraam Hreem Hraum Sah Suryaya Namah",
        "day": ("Sunday", "রবিবার", "रविवार"),
        "charity": (
            "Offer Arghya to rising Sun in a copper vessel and donate wheat/jaggery on Sundays.",
            "রবিবার সকালে তামার পাত্রে সূর্যার্ঘ্য ও গম/গুড় দান করুন।",
            "रविवार को तांबे के लोटे से सूर्य को अर्घ्य दें तथा गेहूं व गुड़ का दान करें।",
        ),
        "organ": (
            "Digestion, large intestine, right eye (M) / left eye (F), migraine, fever, BP & acidity",
            "হজমশক্তি, বৃহদন্ত্র, ডান চোখ (পুরুষ) / বাঁ চোখ (নারী), মাইগ্রেন, জ্বর, রক্তচাপ ও অ্যাসিডিটি",
            "पाचन तंत्र, बड़ी आंत, दायाँ नेत्र (पुरुष) / बायाँ नेत्र (स्त्री), सिरदर्द, माइग्रेन, बुखार व एसिडिटी",
        ),
    },
    "Moon": {
        "mantra_dev": "ॐ श्रां श्रीं श्रौं सः चन्द्रमसे नमः",
        "mantra_bn": "ওঁ শ্রাং শ্রীং শ্রৌং সঃ চন্দ্রমসে নমঃ",
        "mantra_en": "Om Shraam Shreem Shraum Sah Chandramase Namah",
        "day": ("Monday", "সোমবার", "सोमवार"),
        "charity": (
            "Offer raw milk/water on Shiva Lingam and donate rice or white sweets on Mondays.",
            "সোমবার শিবলিঙ্গে জল-দুধ অর্পণ ও চাল বা সাদা মিষ্টান্ন দান করুন।",
            "सोमवार को शिवलिंग पर जल व कच्चा दूध अर्पित करें तथा चावल दान करें।",
        ),
        "organ": (
            "Mind/sleep rhythm, chest/lungs, tonsils, cold/kapha, face spots & emotional anxiety",
            "মন ও ঘুম, বক্ষ-ফুসফুস, টনসিল, ঠান্ডা-কফ ও মানসিক অস্থিরতা",
            "मन व नींद, वक्ष-फेफड़े, टॉन्सिल, कफ-जुकाम व मानसिक चिंता",
        ),
    },
    "Mars": {
        "mantra_dev": "ॐ क्रां क्रीं क्रौं सः भौमाय नमः",
        "mantra_bn": "ওঁ ক্রাং ক্রীং ক্রৌং সঃ ভৌমায় নমঃ",
        "mantra_en": "Om Kraam Kreem Kraum Sah Bhaumaya Namah",
        "day": ("Tuesday", "মঙ্গলবার", "मंगलवार"),
        "charity": (
            "Recite Hanuman Chalisa and donate red masoor dal or sweet jaggery cakes on Tuesdays.",
            "মঙ্গলবার হনুমান চালীসা পাঠ এবং মুসুর ডাল বা মিষ্টি গুড়-রুটি দান করুন।",
            "मंगलवार को हनुमान चालीसा पाठ करें व मसूर दाल या गुड़-मीठी रोटी दान करें।",
        ),
        "organ": (
            "Blood purity, high BP, joint aches, boils/skin heat, cuts/injuries, kidney stone & PCOD (F)",
            "রক্ত, উচ্চ রক্তচাপ, গাঁটের ব্যথা, চর্ম-ফোড়া, চোট-আঘাত, কিডনি স্টোন ও PCOD (নারী)",
            "रक्त विकार, उच्च रक्तचाप, जोड़ों का दर्द, फोड़े-फुंसी, चोट-कट, किडनी स्टोन व PCOD",
        ),
    },
    "Mercury": {
        "mantra_dev": "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः",
        "mantra_bn": "ওঁ ব্রাং ব্রীং ব্রৌং সঃ বুধায় নমঃ",
        "mantra_en": "Om Braam Breem Braum Sah Budhaya Namah",
        "day": ("Wednesday", "বুধবার", "बुधवार"),
        "charity": (
            "Feed green fodder to cows or donate green moong dal and books on Wednesdays.",
            "বুধবার সবুজ শাকসবজি/মুগ ডাল বা শিক্ষাসামগ্রী দান করুন এবং বিষ্ণু সহস্রনাম শুনুন।",
            "बुधवार को गौमाता को हरा चारा खिलाएं तथा हरी मूंग व पुस्तकें दान करें।",
        ),
        "organ": (
            "Nervous fatigue/anxiety, hair fall, ulcers, dental/gum sensitivity & focus",
            "স্নায়বিক চাপ, চুল পড়া, আলসার, দাঁত/মাড়ির সমস্যা ও স্মৃতি-মনোযোগ",
            "नर्वस कमजोरी, बाल झड़ना, अल्सर, दांतों की समस्या व एकाग्रता",
        ),
    },
    "Jupiter": {
        "mantra_dev": "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः",
        "mantra_bn": "ওঁ গ্রাং গ্রীং গ্রৌং সঃ গুরবে নমঃ",
        "mantra_en": "Om Graam Greem Graum Sah Gurave Namah",
        "day": ("Thursday", "বৃহস্পতিবার", "गुरुवार"),
        "charity": (
            "Apply saffron/turmeric tilak and donate chana dal, bananas or yellow sweets on Thursdays.",
            "বৃহস্পতিবার হলুদ/কেশর তিলক ধারণ এবং ছোলার ডাল, কলা বা হলুদ বস্ত্র দান করুন।",
            "गुरुवार को केसर/हल्दी का तिलक लगाएं व चने की दाल, केले या पीले वस्त्र दान करें।",
        ),
        "organ": (
            "Liver & bladder, breathing/asthma, lungs, neck/back pain, nose care & metabolic weight",
            "লিভার ও মূত্রাশয়, শ্বাসকষ্ট/অ্যাজমা, ফুসফুস, ঘাড়-পিঠের ব্যথা ও মেদবৃদ্ধি",
            "लिवर व मूत्राशय, श्वास/अस्थमा, फेफड़े, गर्दन-पीठ दर्द व वजन संतुलन",
        ),
    },
    "Venus": {
        "mantra_dev": "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः",
        "mantra_bn": "ওঁ দ্রাং দ্রীং দ্রৌং সঃ শুক্রায় নমঃ",
        "mantra_en": "Om Draam Dreem Draum Sah Shukraya Namah",
        "day": ("Friday", "শুক্রবার", "शुक्रवार"),
        "charity": (
            "Respect women, keep personal space fragrant/clean, and donate rice/curd/white clothes on Fridays.",
            "শুক্রবার পরিচ্ছন্ন থাকুন, নারীদের সম্মান করুন এবং সাদা চাল, দই বা ঘি দান করুন।",
            "शुक्रवार को स्वच्छ रहें, स्त्रियों का सम्मान करें व चावल, दही या श्वेत वस्त्र दान करें।",
        ),
        "organ": (
            "Kidneys, gall bladder/kidney stones, hormonal/cycle balance, thumb ache & reproductive health",
            "কিডনি, পিত্ত/কিডনি স্টোন, হরমোন/পিরিয়ড ভারসাম্য, বুড়ো আঙুলে ব্যথা ও প্রজনন স্বাস্থ্য",
            "गुर्दे (किडनी), पथरी, हार्मोन/मासिक संतुलन, अंगूठे में दर्द व प्रजनन स्वास्थ्य",
        ),
    },
    "Saturn": {
        "mantra_dev": "ॐ प्रां प्रीं प्रौं सः शनैश्चराय नमः",
        "mantra_bn": "ওঁ প্রাং প্রীং প্রৌং সঃ শনৈশ্চরায় নমঃ",
        "mantra_en": "Om Praam Preem Praum Sah Shanaischaraya Namah",
        "day": ("Saturday", "শনিবার", "शनिवार"),
        "charity": (
            "Light a mustard-oil lamp under Peepal tree on Saturdays and serve elderly/working poor.",
            "শনিবার সন্ধ্যায় অশ্বত্থ গাছে সরিষার তেলের প্রদীপ ও শ্রমজীবীদের সহায়তা করুন।",
            "शनिवार को पीपल के नीचे सरसों के तेल का दीपक जलाएं व श्रमिकों की सेवा करें।",
        ),
        "organ": (
            "Bones, knees/joints; alone causes pain, conjunct another graha makes that illness chronic",
            "হাড়, হাঁটু ও অস্থিসন্ধির ব্যথা; একা ব্যথা দেয় এবং অন্য গ্রহের সাথে মিশলে সেই রোগ দীর্ঘায়িত করে",
            "हड्डियां व जोड़ों का दर्द; अकेला केवल दर्द देता है पर किसी ग्रह से मिले तो उस रोग को लंबा करता है",
        ),
    },
    "Rahu": {
        "mantra_dev": "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः",
        "mantra_bn": "ওঁ ভ্রাং ভ্রীং ভ্রৌং সঃ রাহবে নমঃ",
        "mantra_en": "Om Bhraam Bhreem Bhraum Sah Rahave Namah",
        "day": ("Saturday", "শনিবার", "शनिवार"),
        "charity": (
            "Keep silver square/ball, serve stray dogs and avoid clutter around sleeping space.",
            "রূপার চৌকো টুকরো সঙ্গে রাখুন, শোবার ঘর পরিপাটি রাখুন ও কুকুরকে খাওয়ান।",
            "चांदी का चौकोर टुकड़ा पास रखें, शयन कक्ष साफ रखें व श्वान को भोजन दें।",
        ),
        "organ": (
            "Allergies, depression/overthinking, sleep disorder; afflicts Devta grahas it conjoins",
            "অ্যালার্জি, অবসাদ/অতিরিক্ত দুশ্চিন্তা, অনিদ্রা; যে শুভ গ্রহের সাথে থাকে তার অঙ্গে পীড়া বাড়ায়",
            "एलर्जी, डिप्रेशन/मानसिक भ्रम, अनिद्रा; जिस शुभ ग्रह के साथ जुड़े उसके रोग बढ़ाता है",
        ),
    },
    "Ketu": {
        "mantra_dev": "ॐ स्रां स्रीं स्रौं सः केतवे नमः",
        "mantra_bn": "ওঁ স্রাং স্রীং স্রৌং সঃ কেতবে নমঃ",
        "mantra_en": "Om Sraam Sreem Sraum Sah Ketave Namah",
        "day": ("Tuesday", "মঙ্গলবার", "मंगलवार"),
        "charity": (
            "Feed two-colored dog, recite Ganesha Atharvashirsha and donate black-white sesame.",
            "সাদা-কালো কুকুরকে খাওয়ান, গণেশ স্তোত্র পাঠ ও তিল-কম্বল দান করুন।",
            "दो रंगे कुत्ते को रोटी दें, गणेश स्तोत्र पाठ करें व काले-सफेद तिल दान करें।",
        ),
        "organ": (
            "Blockage, hair fall, nerve disorders, hernia/urinary trouble & breathing care",
            "শরীরে ব্লকেজ, চুল পড়া, স্নায়বিক সমস্যা, হার্নিয়া/মূত্রকষ্ট ও শ্বাসযন্ত্রের যত্ন",
            "ब्लॉकेज, बाल झड़ना, नसों के विकार, हर्निया/मूत्र परेशानी व श्वास सावधानी",
        ),
    },
}

# MEDICAL ASTRO 1.pdf: Exact trigger houses & enemy conjunctions per planet
_MEDICAL_TRIGGERS: dict[str, tuple[set[int], set[str]]] = {
    "Sun": ({6, 7, 8}, {"Rahu", "Ketu", "Saturn"}),
    "Moon": ({6, 8, 9, 12}, {"Rahu", "Ketu", "Saturn"}),
    "Mars": ({4, 6, 8}, {"Rahu", "Ketu", "Saturn"}),
    "Mercury": ({6, 8, 12}, {"Rahu", "Ketu", "Moon"}),
    "Jupiter": ({1, 6, 8}, set()),
    "Venus": ({6, 8}, set()),
    "Saturn": ({6, 8}, {"Sun", "Moon", "Mars", "Jupiter", "Venus", "Mercury", "Rahu", "Ketu"}),
    "Rahu": ({2, 6, 9, 12}, {"Sun", "Moon", "Mars", "Jupiter", "Venus", "Mercury"}),
    "Ketu": ({1, 6, 8}, set()),
}

# MEDICAL ASTRO 1.pdf: All 12 Rashis anatomical & lifestyle guidance (sign index 0..11)
_RASHI_MEDICAL_ZONES: dict[int, tuple[str, str, str]] = {
    0: ("Brain, head, face, upper jaw, migraine & mental stress", "মস্তিষ্ক, মাথা, মুখমণ্ডল, মাথাব্যথা ও মানসিক চাপ", "मस्तिष्क, सिर, चेहरा, माइग्रेन व मानसिक तनाव"),
    1: ("Throat, neck, food pipe, thyroid & blood sugar vigilance", "গলা, ঘাড়, খাদ্যনালী, থাইরয়েড ও সুগার নিয়ন্ত্রণ", "गला, गर्दन, भोजन नली, थायरॉइड व मधुमेह सावधानी"),
    2: ("Lungs, arms/shoulders, skin/nerves & eat on regular timings", "ফুসফুস, বাহু-কাঁধ, ত্বক-স্নায়ু; নিয়মিত সময়ে আহার জরুরি", "फेफड़े, बांहें-कंधे, त्वचा व नसें; समय पर भोजन आवश्यक"),
    3: ("Stomach, chest/lungs, hydration & gentle digestion care", "পাকস্থলী, বক্ষ, জলশূন্যতা রোধ ও হজমের যত্ন", "पेट, वक्ष-फेफड़े, पानी की कमी से बचाव व पाचन देखभाल"),
    4: ("Heart, blood sugar, allergies & avoid hurried eating", "হৃৎপিণ্ড, ব্লাড সুগার ও অ্যালার্জি; তাড়াহুড়ো করে খাবেন না", "हृदय, शुगर, एलर्जी व जल्दी-जल्दी भोजन न करें"),
    5: ("Hands/fingers, nerve compression, lower spine & gut infection", "আঙুল, স্নায়ুর চাপ, কোমরের নিচের মেরুদণ্ড ও ইনফেকশন", "हाथ-उंगलियां, नस दबना, निचली रीढ़ व संक्रमण"),
    6: ("Kidneys, uric acid, lower back/skin & timely meal discipline", "কিডনি, ইউরিক অ্যাসিড, ত্বক ও সঠিক সময়ে আহার", "किडनी, यूरिक एसिड, त्वचा व समय पर भोजन"),
    7: ("Pelvic/appendix, nose, piles & eat light smaller portions", "পেলভিক/অ্যাপেন্ডিক্স, নাক ও অর্শ; হালকা ও পরিমিত আহার", "अपेंडिक्स, नाक, बवासीर; हल्का और कम मात्रा में भोजन"),
    8: ("Hips, sciatic nerves, joint swelling & avoid stimulants", "নিতম্ব, স্নায়ু ও গাঁটের ফোলাভাব; নেশাদ্রব্য বর্জনীয়", "कूल्हे, नसें व जोड़ों की सूजन; व्यसन से बचें"),
    9: ("Knees, all joints, acidity, cold limbs & calm mind", "হাঁটু, অস্থিসন্ধি, অ্যাসিডিটি ও হাত-পায়ে ঠান্ডা ভাব", "घुटने, जोड़, एसिडिटी, हाथ-पैर ठंडे पड़ना व तनाव"),
    10: ("Blood circulation, legs/ankles, limit excess tea/coffee", "রক্ত সঞ্চালন, পা-গোড়ালি; অতিরিক্ত চা-কফি কমান", "रक्त संचार, पैर-एड़ी; अत्यधिक चाय-कॉफी सीमित करें"),
    11: ("Joint aches, legs/feet & lower-back posture support", "গাঁটের ব্যথা, পা ও কোমরের নিচের অংশের যত্ন", "जोड़ों का दर्द, पैर व कमर दर्द की सावधानी"),
}

# rules.txt: Gender-aware BNN Retrograde Past Karma rules
_RETRO_KARMA_BNN: dict[str, tuple[str, str, str]] = {
    "Mars": (
        "Retrograde Mars activates pending sibling, land/property or anger-control karma — verify deeds calmly.",
        "বক্রী মঙ্গল ছোট ভাইবোন, জমি-সম্পত্তি ও রাগ-নিয়ন্ত্রণের বকেয়া কর্ম জাগায় — নথিপত্র শান্তভাবে যাচাই করুন।",
        "वक्री मंगल छोटे भाई-बहन, भूमि/संपत्ति व क्रोध नियंत्रण से जुड़े पुराने अधूरे कर्म सक्रिय करता है।",
    ),
    "Saturn": (
        "Retrograde Saturn brings back pending elder-sibling/workplace duties; rewards ripen after patient persistence.",
        "বক্রী শনি কর্মক্ষেত্র ও বড় ভাই-বোনের বকেয়া দায়িত্ব ফেরায়; ধৈর্য ও সততায় দেরিতে হলেও স্থায়ী ফল মেলে।",
        "वक्री शनि बड़े भाई व कार्यक्षेत्र के अधूरे दायित्व सामने लाता है; धैर्य और अनुशासन से स्थायी सफलता मिलती है।",
    ),
    "Jupiter": (
        "Retrograde Jupiter reconnects past teachers/fathers, paused studies & male-child/wisdom responsibilities.",
        "বক্রী বৃহস্পতি পুরোনো গুরু, পিতা বা অসম্পূর্ণ শিক্ষা ও সন্তানের দায়িত্ব পুনরায় সামনে আনে।",
        "वक्री गुरु पुराने शिक्षक/पिता, अधूरे अध्ययन व संतान संबंधी पुराने कर्मों को पुनः सक्रिय करता है।",
    ),
    "Venus": (
        "Retrograde Venus resurfaces old relationship/spouse expectations and calls for balanced luxury/respect.",
        "বক্রী শুক্র পুরোনো প্রেম, দাম্পত্য প্রত্যাশা ও বিলাসব্যয়ের হিসাব সামনে আনে; সম্পর্কে সম্মান বজায় রাখুন।",
        "वक्री शुक्र पुराने प्रेम/दांपत्य अपेक्षाओं व विलासिता व्यय की परीक्षा लेता है; रिश्तों में सम्मान रखें।",
    ),
    "Mercury": (
        "Retrograde Mercury revives past clients/agreements; education path & profession often diverge — double-check paperwork.",
        "বক্রী বুধ পুরোনো ব্যবসা-চুক্তি ও ক্লায়েন্ট ফেরায় (অনেক সময় পড়াশোনার চেয়ে ভিন্ন পেশা দেয়); নথি দু-বার দেখুন।",
        "वक्री बुध पुराने व्यापारिक समझौते व क्लाइंट लौटाता है (शिक्षा से भिन्न क्षेत्र भी देता है); दस्तावेज दो बार जांचें।",
    ),
}

_AYANAMSA_SWE_MAP: dict[str, int] = {
    "krishnamurti": swe.SIDM_KRISHNAMURTI,
    "kp_new": swe.SIDM_KRISHNAMURTI,
    "lahiri": swe.SIDM_LAHIRI,
    "bv_raman": swe.SIDM_RAMAN,
    "yukteshwar": swe.SIDM_YUKTESHWAR,
    "suryasiddhanta": swe.SIDM_SURYASIDDHANTA,
    "true_pushya": getattr(swe, "SIDM_TRUE_PUSHYA", swe.SIDM_LAHIRI),
}


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def _pl(name: str, lang: str) -> str:
    row = PLANET_LOC.get(name)
    return _pick(lang, *row) if row else name


def _sign_name(sign_num_1_to_12: int, lang: str) -> str:
    idx = (sign_num_1_to_12 - 1) % 12
    return {"bn": SIGN_BN[idx], "hi": SIGN_HI[idx]}.get(lang, SIGN_EN[idx])


def _in_house_hi(house: int) -> str:
    """ "दूसरे भाव में": the ordinal bends before "में"."""
    words = ("", "पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे", "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें")
    return f"{words[house]} भाव में"


def _varsha_pravesh(natal_sun: float, year: int, birth: datetime, ayanamsa: str) -> datetime:
    """The moment the sidereal Sun comes back to its birth degree in `year`, on the birth place's clock."""
    try:
        swe.set_sid_mode(_AYANAMSA_SWE_MAP.get(ayanamsa, swe.SIDM_LAHIRI))
        jd = solar_return_jd(natal_sun, year, birth.month, birth.day)
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
    y, m, d, hours = swe.revjul(jd, swe.GREG_CAL)
    moment = datetime(y, m, d, tzinfo=UTC) + timedelta(hours=hours)
    return moment.astimezone(birth.tzinfo)


def _live_transit_positions(eval_dt: datetime, ayanamsa: str) -> dict[str, dict[str, Any]]:
    """Compute sidereal transit sign numbers at `eval_dt` cleanly via thread-safe `ephemeris.swe`."""
    out: dict[str, dict[str, Any]] = {}
    eval_dt = eval_dt.astimezone(UTC)
    jd = swe.julday(
        eval_dt.year,
        eval_dt.month,
        eval_dt.day,
        eval_dt.hour + eval_dt.minute / 60.0 + eval_dt.second / 3600.0,
    )
    swe_mode = _AYANAMSA_SWE_MAP.get(ayanamsa, swe.SIDM_LAHIRI)
    bodies = {
        "Jupiter": swe.JUPITER,
        "Saturn": swe.SATURN,
        "Mars": swe.MARS,
        "Venus": swe.VENUS,
        "Rahu": swe.TRUE_NODE,
    }
    try:
        swe.set_sid_mode(swe_mode)
        for name, pid in bodies.items():
            pos, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL | swe.FLG_SPEED)
            lon = float(pos[0]) % 360.0
            out[name] = {"sign_num": int(lon / 30.0) + 1, "longitude": lon}
        ketu_lon = (out["Rahu"]["longitude"] + 180.0) % 360.0
        out["Ketu"] = {"sign_num": int(ketu_lon / 30.0) + 1, "longitude": ketu_lon}
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
    return out


def _kp_dba_activation(kp_res: Any, running: Any, lang: str) -> dict[str, Any]:
    """Derive KP Dasha-Bhukti-Antara (DBA) active houses, Sub-Lord promise & Ruling Planets match."""
    md = running.mahadasha
    ad = running.antardasha
    pd = running.pratyantardasha

    p_map = {p.name: p for p in (kp_res.planets or [])}
    untenanted = {p.name for p in (kp_res.planets or []) if getattr(p, "is_untenanted", False)}

    sig_map: dict[str, dict[str, Any]] = {}
    for ps in kp_res.planet_significators or []:
        pobj = p_map.get(ps.planet)
        sig_map[ps.planet] = {
            "all": sorted({int(h) for h in (ps.all_signified_houses or [])}),
            "strong": sorted({int(h) for h in (*(ps.level_a or []), *(ps.level_b or []))}),
            "star": getattr(pobj, "star_lord", "") if pobj else "",
            "sub": getattr(pobj, "sub_lord", "") if pobj else "",
        }

    rp_dob = set(getattr(getattr(kp_res, "ruling_planets_dob", None), "fruitful_planets", None) or [])
    rp_cast = set(getattr(getattr(kp_res, "ruling_planets_casting", None), "fruitful_planets", None) or [])

    combined: set[int] = set()
    strong_combined: set[int] = set()
    rp_matched: list[str] = []
    roles: list[dict[str, Any]] = []

    for lvl_en, lvl_bn, lvl_hi, pname in (
        ("Mahadasha", "মহাদশা", "महादशा", md),
        ("Antardasha", "অন্তর্দশা", "अंतर्दशा", ad),
        ("Pratyantardasha", "প্রত্যন্তর্দশা", "प्रत्यंतर्दशा", pd),
    ):
        info = sig_map.get(pname, {"all": [], "strong": [], "star": "", "sub": ""})
        combined.update(info["all"])
        strong_combined.update(info["strong"])
        pobj = p_map.get(pname)
        is_retro = bool(getattr(pobj, "is_retrograde", False))
        star_l = info["star"]
        sub_l = info["sub"]
        star_retro = bool(getattr(p_map.get(star_l), "is_retrograde", False)) if star_l else False

        sub_houses = sig_map.get(sub_l, {}).get("all", []) if sub_l else []
        good_sub = len(set(sub_houses) & {1, 2, 5, 6, 9, 10, 11})
        bad_sub = len(set(sub_houses) & {8, 12})
        sub_verdict = (
            _pick(lang, "Supportive Sub-Lord", "সহায়ক সাব-লর্ড", "सहायक सब-लॉर्ड")
            if good_sub > bad_sub
            else (
                _pick(lang, "Obstructive Sub-Lord (8/12)", "বাধাদায়ী সাব-লর্ড (৮/১২)", "अवरोधक सब-लॉर्ड (8/12)")
                if bad_sub > good_sub
                else _pick(lang, "Mixed Sub-Lord", "মিশ্র সাব-লর্ড", "मिश्रित सब-लॉर्ड")
            )
        )

        in_dob = pname in rp_dob
        in_cast = pname in rp_cast
        if (in_dob or in_cast) and pname not in rp_matched:
            rp_matched.append(pname)

        roles.append(
            {
                "level": _pick(lang, lvl_en, lvl_bn, lvl_hi),
                "planet": _pl(pname, lang),
                "planet_key": pname,
                "houses": info["all"],
                "strong_houses": info["strong"],
                "star_lord": _pl(star_l, lang) if star_l else "",
                "sub_lord": _pl(sub_l, lang) if sub_l else "",
                "sub_lord_houses": sub_houses,
                "sub_verdict": sub_verdict,
                "in_rp": bool(in_dob or in_cast),
                "is_untenanted": pname in untenanted,
                "is_retrograde": is_retro,
                "star_lord_retrograde": star_retro,
            }
        )

    rp_matched_local = [_pl(p, lang) for p in rp_matched]
    rp_verdict = (
        _pick(
            lang,
            f"The ruling planets confirm this timing: {', '.join(rp_matched_local)} is among them.",
            f"শাসক গ্রহরা এই সময়কে সমর্থন করছে: তাদের মধ্যে {', '.join(rp_matched_local)} আছে।",
            f"शासक ग्रह इस समय की पुष्टि करते हैं: उनमें {', '.join(rp_matched_local)} शामिल है।",
        )
        if rp_matched_local
        else _pick(
            lang,
            "The running dasha lords are not among the ruling planets, so look for exact timing in a later Pratyantardasha.",
            "চলমান দশাপতিরা শাসক গ্রহদের মধ্যে নেই, তাই সঠিক সময় পরের কোনো প্রত্যন্তর্দশায় মিলিয়ে দেখুন।",
            "चल रहे दशा स्वामी शासक ग्रहों में नहीं हैं, इसलिए सटीक समय आगे की किसी प्रत्यंतर्दशा में देखें।",
        )
    )

    event_rules = [
        ("Marriage & Partnership", "বিবাহ ও অংশীদারিত্ব", "विवाह एवं साझेदारी", {2, 7, 11}, {1, 6, 10, 12}),
        ("Career, Job & Promotion", "চাকরি, কর্ম ও পদোন্নতি", "नौकरी, करियर व पदोन्नति", {2, 6, 10, 11}, {5, 8, 12}),
        ("Business & Wealth Gains", "ব্যবসা ও অর্থলাভ", "व्यापार एवं धन लाभ", {2, 7, 10, 11}, {6, 8, 12}),
        ("Education & Progeny", "উচ্চশিক্ষা ও সন্তান", "शिक्षा एवं संतान", {4, 5, 9, 11}, {6, 8, 12}),
        ("Property & Vehicle", "বাড়ি, জমি ও যানবাহন", "संपत्ति व वाहन", {4, 11, 12}, {3, 8}),
        ("Foreign Travel / PR", "বিদেশ যাত্রা ও প্রবাস", "विदेश यात्रा व प्रवास", {3, 9, 12}, {4, 6}),
        ("Health & Litigation Guard", "স্বাস্থ্য ও আইনি সতর্কতা", "स्वास्थ्य व कानूनी सावधानी", {6, 8, 12}, set()),
    ]

    active_events: list[dict[str, Any]] = []
    for t_en, t_bn, t_hi, pos_set, deny_set in event_rules:
        pos_hits = sorted(pos_set & combined)
        neg_hits = sorted(deny_set & combined)
        if t_en.startswith("Health"):
            status = (
                _pick(lang, "Vigilance Advised", "সতর্কতা কাম্য", "सावधानी रखें")
                if len(pos_hits) >= 2
                else _pick(lang, "Stable / Low Stress", "স্থিতিশীল", "संतुलित / सामान्य")
            )
            tone = "caution" if len(pos_hits) >= 2 else "positive"
        elif len(pos_hits) >= 2 and len(pos_hits) >= len(neg_hits):
            status = _pick(lang, "Strongly Activated", "প্রবলভাবে সক্রিয়", "प्रबल सक्रिय")
            tone = "positive"
        elif pos_hits:
            status = _pick(lang, "Moderate / Mixed", "মধ্যম / মিশ্র", "मध्यम / मिश्रित")
            tone = "neutral"
        else:
            status = _pick(lang, "Dormant This Window", "সুপ্ত পর্যায়", "सुप्त अवधि")
            tone = "neutral"
        active_events.append(
            {
                "domain": _pick(lang, t_en, t_bn, t_hi),
                "status": status,
                "tone": tone,
                "matched_houses": pos_hits,
                "caution_houses": neg_hits,
            }
        )

    retro_flags = [r["planet"] for r in roles if r["is_retrograde"] or r["star_lord_retrograde"]]
    retro_note = (
        _pick(
            lang,
            f"{', '.join(retro_flags)} is retrograde, or in the star of a retrograde planet, so results may come a little late.",
            f"{', '.join(retro_flags)} বক্রী বা বক্রী গ্রহের নক্ষত্রে থাকায় ফল কিছুটা দেরিতে আসতে পারে।",
            f"{', '.join(retro_flags)} के वक्री होने या वक्री ग्रह के नक्षत्र में होने से परिणाम कुछ विलंब से मिल सकते हैं।",
        )
        if retro_flags
        else _pick(
            lang,
            "None of the three running dasha lords is held back by retrogression, so results move steadily.",
            "মহাদশা, অন্তর্দশা ও প্রত্যন্তর্দশা তিনটির অধিপতিই বক্রী বাধা থেকে মুক্ত, তাই ফলের গতি স্পষ্ট ও মসৃণ।",
            "महादशा, अंतर्दशा व प्रत्यंतर्दशा तीनों के स्वामी वक्री अवरोध से मुक्त हैं, इसलिए परिणाम गतिशील रहेंगे।",
        )
    )

    return {
        "roles": roles,
        "joint_houses": sorted(combined),
        "strong_houses": sorted(strong_combined),
        "retrograde_note": retro_note,
        "rp_verdict": rp_verdict,
        "rp_matched": rp_matched_local,
        "dob_fruitful": [_pl(x, lang) for x in (getattr(getattr(kp_res, "ruling_planets_dob", None), "fruitful_planets", None) or [])],
        "casting_fruitful": [_pl(x, lang) for x in (getattr(getattr(kp_res, "ruling_planets_casting", None), "fruitful_planets", None) or [])],
        "events": active_events,
    }


def _remedy_for_active_dasha(running: Any, lang: str, asc_sign: int, houses_map: dict[str, int]) -> dict[str, Any]:
    md = running.mahadasha
    ad = running.antardasha
    md_meta = PLANET_REMEDY_DATA.get(md, PLANET_REMEDY_DATA["Jupiter"])
    ad_meta = PLANET_REMEDY_DATA.get(ad, PLANET_REMEDY_DATA["Mercury"])

    script_key = "mantra_bn" if lang == "bn" else ("mantra_dev" if lang == "hi" else "mantra_en")
    lk_debts = debts(houses_map, lang)

    return {
        "md_planet": _pl(md, lang),
        "md_beej_mantra": md_meta[script_key],
        "md_day": _pick(lang, *md_meta["day"]),
        "md_charity": _pick(lang, *md_meta["charity"]),
        "md_organ_focus": _pick(lang, *md_meta["organ"]),
        "ad_planet": _pl(ad, lang),
        "ad_beej_mantra": ad_meta[script_key],
        "ad_day": _pick(lang, *ad_meta["day"]),
        "ad_charity": _pick(lang, *ad_meta["charity"]),
        "ad_organ_focus": _pick(lang, *ad_meta["organ"]),
        "lal_kitab_debts": [{"name": d["name"], "remedy": d["remedy"], "source": d["source"]} for d in lk_debts],
        "asc_sign_name": _sign_name(asc_sign + 1, lang),
    }


def _medical_organ_watch(
    planet_name: str,
    p_info_map: dict[str, dict[str, Any]],
    gender: str,
    lang: str,
) -> dict[str, Any]:
    """Build exact MEDICAL ASTRO 1.pdf trigger status for a Dasha lord."""
    info = p_info_map.get(planet_name, {})
    house_num = int(info.get("house_num", 1) or 1)
    sign_idx = (int(info.get("sign_num", 1) or 1) - 1) % 12
    co_tenants = [p for p, d in p_info_map.items() if p != planet_name and int(d.get("house_num", 0)) == house_num]

    risk_houses, trigger_enemies = _MEDICAL_TRIGGERS.get(planet_name, ({6, 8}, set()))
    in_risk_house = house_num in risk_houses
    enemy_hits = [c for c in co_tenants if c in trigger_enemies]
    elevated = in_risk_house or bool(enemy_hits)

    meta = PLANET_REMEDY_DATA.get(planet_name, PLANET_REMEDY_DATA["Jupiter"])
    organ_focus = _pick(lang, *meta["organ"])
    sign_anatomy = _pick(lang, *_RASHI_MEDICAL_ZONES.get(sign_idx, _RASHI_MEDICAL_ZONES[0]))

    reasons: list[str] = []
    if in_risk_house:
        reasons.append(
            _pick(
                lang,
                f"Placed in the {house_name(house_num, 'en')}, a sensitive one for health",
                f"স্বাস্থ্যের পক্ষে সংবেদনশীল {house_name(house_num, 'bn')}ে আছে",
                f"स्वास्थ्य हेतु संवेदनशील {_in_house_hi(house_num)} है",
            )
        )
    if enemy_hits:
        hits_str = ", ".join(_pl(c, lang) for c in enemy_hits)
        reasons.append(
            _pick(
                lang,
                f"Co-joined with {hits_str}",
                f"{hits_str}-এর সাথে যুক্ত",
                f"{hits_str} के साथ युति",
            )
        )
    if "Saturn" in co_tenants and planet_name != "Saturn":
        reasons.append(
            _pick(
                lang,
                "Saturn's company can make recovery slow, so keep up regular care",
                "শনির সাথে যুতির ফলে রোগ দীর্ঘস্থায়ী হতে পারে — নিয়মিত যত্ন নিন",
                "शनि युति के कारण रोग लंबा चल सकता है — नियमित उपचार रखें",
            )
        )
    if not reasons:
        reasons.append(
            _pick(
                lang,
                "Not in primary affliction house — preventive care suffices",
                "প্রবল রোগ-স্থানে নেই — সাধারণ প্রতিরোধমূলক যত্নই যথেষ্ট",
                "मुख्य रोग भाव में नहीं — सामान्य सावधानी पर्याप्त है",
            )
        )

    return {
        "planet": _pl(planet_name, lang),
        "sign": _sign_name(sign_idx + 1, lang),
        "house": house_num,
        "status": _pick(lang, "Elevated Watch", "বিশেষ সতর্কতা", "विशेष सावधानी") if elevated else _pick(lang, "Preventive", "প্রতিরোধমূলক", "निवारक"),
        "elevated": elevated,
        "organ_focus": organ_focus,
        "sign_anatomy": sign_anatomy,
        "reasons": reasons,
    }


def build_dasha_canon_bundle(
    *,
    kp_res: Any,
    birth_dt: datetime,
    eval_dt: datetime,
    moon_lon: float,
    asc_sign_index: int,
    payload: Any,
    lang: str,
) -> dict[str, Any]:
    """Build multi-canon Dasha bundle unifying Jaimini, Kalachakra, Ashtottari, Mudda, Lal Kitab, Numerology & BNN."""
    running = kp_res.current_running_dasha
    lons: dict[str, float] = {}
    houses_map: dict[str, int] = {}
    d1_chart_planets: list[dict[str, Any]] = []
    p_info_map: dict[str, dict[str, Any]] = {}
    retro_list: list[str] = []

    for p in kp_res.planets or []:
        lons[p.name] = float(p.longitude)
        s_num = int(p.sign_index) + 1
        # Sign by sign from the Lagna, as the Kundli and Lal Kitab pages count them; the KP
        # part above keeps its own cuspal houses.
        h_num = ((int(p.sign_index) - asc_sign_index) % 12) + 1
        if p.name != "Asc":
            houses_map[p.name.lower()] = h_num
            p_info_map[p.name] = {"house_num": h_num, "sign_num": s_num}
        if getattr(p, "is_retrograde", False) and p.name != "Asc":
            retro_list.append(p.name)
        d1_chart_planets.append(
            {
                "name": p.name,
                "sign_num": s_num,
                "house_num": h_num,
                "is_retrograde": bool(getattr(p, "is_retrograde", False)),
            }
        )

    for lk_p in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"):
        houses_map.setdefault(lk_p, 1)

    age_years = max(0.0, (eval_dt - birth_dt).total_seconds() / (365.25 * 86400.0))

    # 1. KP DBA Activation + Sub-Lord Promise + Ruling Planets Match
    kp_dba = _kp_dba_activation(kp_res, running, lang) if running else {}

    # 2. Jaimini Chara Dasha + 7 Chara Karakas + 12 Antardashas
    chara_res: dict[str, Any] = {}
    try:
        birth_naive = birth_dt.replace(tzinfo=None)
        eval_naive = eval_dt.replace(tzinfo=None)
        raw_chara = chara_dasha(asc_sign=asc_sign_index + 1, lons=lons, birth=birth_naive, now=eval_naive)
        karakas = compute_jaimini_chara_karakas(lons, lang=lang)
        curr_md_ch = next((p for p in raw_chara["periods"] if p["is_current"]), raw_chara["periods"][0] if raw_chara["periods"] else None)
        curr_ads_ch = (curr_md_ch or {}).get("antardashas") or []
        curr_ad_ch = next((a for a in curr_ads_ch if a["is_current"]), curr_ads_ch[0] if curr_ads_ch else None)

        dir_raw = str(raw_chara["direction"]).lower()
        is_direct = ("zodiacal" in dir_raw and "anti" not in dir_raw) or "direct" in dir_raw or "savya" in dir_raw
        dir_loc = (
            _pick(lang, "Direct (Savya)", "সম্মুখ (সব্য)", "प्रत्यक्ष (सव्य)")
            if is_direct
            else _pick(lang, "Reverse (Apasavya)", "বিপরীত (অপসব্য)", "विपरीत (अपसव्य)")
        )
        cur_md_sign_en = SIGN_EN[(curr_md_ch["sign"] - 1) % 12] if curr_md_ch else ""
        cur_ad_sign_en = SIGN_EN[(curr_ad_ch["sign"] - 1) % 12] if curr_ad_ch else ""
        active_karakas = [
            {
                "abbr": abbr,
                "karaka_name": kd["karaka_name"],
                "planet": kd["planet_local"],
                "sign": kd["sign_local"],
                "degree": kd["degree_str"],
                "role": kd["role"],
                "in_active_md_or_ad": kd["sign"] in (cur_md_sign_en, cur_ad_sign_en),
            }
            for abbr, kd in karakas.items()
        ]
        chara_res = {
            "direction": dir_loc,
            "current_sign": _sign_name(curr_md_ch["sign"], lang) if curr_md_ch else "-",
            "current_lord": _pl(curr_md_ch["lord"], lang) if curr_md_ch else "-",
            "current_antar_sign": _sign_name(curr_ad_ch["sign"], lang) if curr_ad_ch else "-",
            "karakas": active_karakas,
            "active_antardashas": [
                {
                    "sign": _sign_name(a["sign"], lang),
                    "lord": _pl(SIGN_LORDS[(a["sign"] - 1) % 12], lang),
                    "start_date": a["start"].strftime("%d-%m-%Y"),
                    "end_date": a["end"].strftime("%d-%m-%Y"),
                    "is_current": bool(a["is_current"]),
                }
                for a in curr_ads_ch
            ],
            "periods": [
                {
                    "sign": _sign_name(p["sign"], lang),
                    "lord": _pl(p["lord"], lang),
                    "years": p["years"],
                    "start_date": p["start"].strftime("%d-%m-%Y"),
                    "end_date": p["end"].strftime("%d-%m-%Y"),
                    "is_current": bool(p["is_current"]),
                }
                for p in raw_chara["periods"][:14]
            ],
        }
    except Exception:
        chara_res = {}

    # 3. Kalachakra Dasha with Genuine BPHS Gati, Deha, Jeeva & Antardashas
    kc_res: dict[str, Any] = {}
    try:
        raw_kc = calculate_kalachakra_dasha(moon_lon=moon_lon, birth_dt=birth_dt, now_dt=eval_dt, lang=lang)
        kc_maha = raw_kc.get("mahadashas", [])
        kc_cur_md = next((m for m in kc_maha if m.get("is_current")), kc_maha[0] if kc_maha else None)
        kc_antars = (kc_cur_md or {}).get("antardashas", [])
        kc_cur_ad = next((a for a in kc_antars if a.get("is_current")), kc_antars[0] if kc_antars else None)
        kc_res = {
            "direction": raw_kc.get("varga") or "",
            "deha": raw_kc.get("deha_local") or raw_kc.get("deha") or "",
            "jeeva": raw_kc.get("jeeva_local") or raw_kc.get("jeeva") or "",
            "gati": (kc_cur_md or {}).get("gati_local") or "",
            "nakshatra": raw_kc.get("nakshatra_local") or raw_kc.get("nakshatra") or "",
            "pada": raw_kc.get("pada"),
            "paramayus": raw_kc.get("paramayus"),
            "balance_text": raw_kc.get("balance_text") or "",
            "current_md": (kc_cur_md or {}).get("sign_local") or (kc_cur_md or {}).get("sign") or raw_kc.get("balance_sign") or "",
            "current_ad": (kc_cur_ad or {}).get("sign_local") or (kc_cur_ad or {}).get("sign") or "",
            "active_antardashas": kc_antars,
            "periods": kc_maha,
        }
    except Exception:
        kc_res = {}

    # 4. Ashtottari Dasha (28 Stars incl. Abhijit + Antardashas + Rahu applicability hint)
    ash_res: dict[str, Any] = {}
    try:
        raw_ash = calculate_ashtottari_dasha(moon_lon=moon_lon, birth_dt=birth_dt, now_dt=eval_dt, lang=lang)
        ash_maha = raw_ash.get("mahadashas", [])
        ash_cur_md = next((m for m in ash_maha if m.get("is_current")), ash_maha[0] if ash_maha else None)
        ash_antars = (ash_cur_md or {}).get("antardashas", [])
        ash_cur_ad = next((a for a in ash_antars if a.get("is_current")), ash_antars[0] if ash_antars else None)
        rahu_house = houses_map.get("rahu", 1)
        lagna_lord_house = houses_map.get(SIGN_LORDS[asc_sign_index % 12].lower(), 1)
        rahu_from_lord = ((rahu_house - lagna_lord_house) % 12) + 1
        # BPHS: Rahu outside the Lagna and in a kendra or trikona from the Lagna lord.
        ash_applies = rahu_house != 1 and rahu_from_lord in (1, 4, 5, 7, 9, 10)
        rahu_at = house_name(rahu_house, lang)
        from_lord = house_name(rahu_from_lord, lang)
        ash_res = {
            "balance_planet": raw_ash.get("balance_planet") or "",
            "balance_text": raw_ash.get("balance_text") or "",
            "applies": ash_applies,
            "applicability": (
                _pick(
                    lang,
                    f"It applies to you: Rahu is in the {rahu_at}, outside the Lagna, and in the {from_lord} from the Lagna lord.",
                    f"আপনার ক্ষেত্রে প্রযোজ্য: রাহু লগ্নের বাইরে {rahu_at}ে এবং লগ্নপতি থেকে {from_lord}ে আছে।",
                    f"आपके लिए उपयुक्त: राहु लग्न से बाहर {_in_house_hi(rahu_house)} और लग्नेश से {_in_house_hi(rahu_from_lord)} है।",
                )
                if ash_applies
                else _pick(
                    lang,
                    "For comparison only: Rahu is in the Lagna, so read this beside Vimshottari."
                    if rahu_house == 1
                    else f"For comparison only: Rahu is in the {from_lord} from the Lagna lord, not in a kendra or trikona, so Vimshottari comes first.",
                    "শুধু তুলনার জন্য: রাহু লগ্নে থাকায় এটি বিংশোত্তরীর সঙ্গে মিলিয়ে দেখুন।"
                    if rahu_house == 1
                    else f"শুধু তুলনার জন্য: রাহু লগ্নপতি থেকে {from_lord}ে আছে, কেন্দ্র বা ত্রিকোণে নয়, তাই বিংশোত্তরীই প্রধান।",
                    "केवल तुलना हेतु: राहु लग्न में होने से इसे विंशोत्तरी के साथ मिलाकर देखें।"
                    if rahu_house == 1
                    else f"केवल तुलना हेतु: राहु लग्नेश से {_in_house_hi(rahu_from_lord)} है, केंद्र या त्रिकोण में नहीं, इसलिए विंशोत्तरी ही मुख्य है।",
                )
            ),
            "current_md": (ash_cur_md or {}).get("lord_local") or (ash_cur_md or {}).get("lord") or raw_ash.get("balance_planet") or "",
            "current_ad": (ash_cur_ad or {}).get("lord_local") or (ash_cur_ad or {}).get("lord") or "",
            "active_antardashas": ash_antars,
            "periods": ash_maha,
        }
    except Exception:
        ash_res = {}

    # 5. Mudda Dasha (Current solar birthday -> next birthday)
    mudda_res: dict[str, Any] = {}
    try:
        ay = getattr(payload, "ayanamsa", "krishnamurti") or "krishnamurti"
        natal_sun = lons["Sun"]
        year = eval_dt.year + 1
        v_start = _varsha_pravesh(natal_sun, year, birth_dt, ay)
        while v_start > eval_dt and year > birth_dt.year:
            year -= 1
            v_start = _varsha_pravesh(natal_sun, year, birth_dt, ay)
        completed_yrs = max(0, year - birth_dt.year)
        v_end = _varsha_pravesh(natal_sun, year + 1, birth_dt, ay)
        m_rows = mudda_dasha(moon_lon, completed_yrs, v_start, v_end)
        active_m = lord_at(m_rows, eval_dt) or (m_rows[0]["lord"] if m_rows else "Sun")
        mudda_res = {
            "varsha_year": completed_yrs + 1,
            "year_start": v_start.strftime("%d-%m-%Y"),
            "year_start_time": v_start.strftime("%H:%M"),
            "year_end": v_end.strftime("%d-%m-%Y"),
            "current_lord": _pl(active_m, lang),
            "periods": [
                {
                    "lord": _pl(row["lord"], lang),
                    "units": row["units"],
                    "start_date": row["start"].strftime("%d-%m-%Y"),
                    "end_date": row["end"].strftime("%d-%m-%Y"),
                    "is_current": row["start"] <= eval_dt < row["end"],
                }
                for row in m_rows
            ],
        }
    except Exception:
        mudda_res = {}

    # 6. 1952 Lal Kitab 35-Year Cycle + Dormant/Blind/Dharmi + MD/AD Canonical Upay + Varshphal Year
    lk_cycle: dict[str, Any] = {}
    try:
        c35 = cycle_35(age_years)
        lk_analysis = lk_analyse(houses_map, lang, natal=True, with_top_remedies=True)
        yr_no = min(MAX_TABLE_AGE, max(1, lk_running_year(birth_dt.date(), eval_dt.date())))
        ann_h = lk_annual_houses(houses_map, yr_no)
        ann_tbl = {row["planet"]: row for row in lk_planet_table(ann_h, lang)}
        natal_tbl = {row["planet"]: row for row in lk_analysis.get("planets", [])}

        md_key = (running.mahadasha if running else "Jupiter").lower()
        ad_key = (running.antardasha if running else "Mercury").lower()
        md_nat = natal_tbl.get(md_key, {})
        md_ann = ann_tbl.get(md_key, {})
        ad_nat = natal_tbl.get(ad_key, {})
        ad_ann = ann_tbl.get(ad_key, {})

        def _pack_lk_planet(nat_row: dict[str, Any], ann_row: dict[str, Any]) -> dict[str, Any]:
            if not nat_row:
                return {}
            return {
                "name": nat_row.get("name", ""),
                "natal_house": nat_row.get("house"),
                "annual_house": ann_row.get("house"),
                "pakka_ghar": nat_row.get("pakka_ghar"),
                "dormant": bool(nat_row.get("dormant")),
                "dormant_reasons": nat_row.get("dormant_reasons", []),
                "dignity_name": nat_row.get("dignity_name"),
                "nature": nat_row.get("nature"),
                "title": nat_row.get("title"),
                "precautions": (nat_row.get("precautions") or [])[:3],
                "remedies": (nat_row.get("remedies") or [])[:3],
                "annual_remedies": (ann_row.get("remedies") or [])[:2],
            }

        lk_cycle = {
            "active_planet": _pl(c35["planet"].title(), lang),
            "round": c35["round"],
            "from_age": c35["from_age"],
            "to_age": c35["to_age"],
            "sequence": [{"planet": _pl(x["planet"].title(), lang), "years": x["years"]} for x in c35["sequence"]],
            "varshphal_year_no": yr_no,
            "chart_kinds": lk_analysis.get("chart_kinds", []),
            "md_planet_lk": _pack_lk_planet(md_nat, md_ann),
            "ad_planet_lk": _pack_lk_planet(ad_nat, ad_ann),
            "top_remedies": (lk_analysis.get("top_remedies") or [])[:5],
        }
    except Exception:
        lk_cycle = {}

    # 7. Vedic Numerology 4-Tier Dasha + Relationship Band
    num_dasha: dict[str, Any] = {}
    try:
        dob_str = f"{payload.year:04d}-{payload.month:02d}-{payload.day:02d}"
        mulank = calculate_mulank(payload.day)
        bhagyank = calculate_bhagyank(dob_str)
        vn = calculate_vedic_numerology(dob_str, mulank, bhagyank, today=eval_dt.date())
        cycle = vn.get("dasha_cycle") or []
        cur_md_n = next((m for m in cycle if m.get("is_current")), cycle[0] if cycle else None)
        antars_n = (cur_md_n or {}).get("antardashas") or []
        cur_ad_n = next((a for a in antars_n if a.get("is_current")), antars_n[0] if antars_n else None)
        p_key = f"planet_{lang}" if lang in ("en", "bn", "hi") else "planet_en"
        s_key = f"synergy_{lang}" if lang in ("en", "bn", "hi") else "synergy_en"

        pd_num = None
        sd_num = None
        if cur_ad_n:
            try:
                ad_s = datetime.fromisoformat(cur_ad_n["start_date"]).date()
                ad_e = datetime.fromisoformat(cur_ad_n["end_date"]).date()
                total_ad_d = max(1, (ad_e - ad_s).days)
                cursor_d = 0
                prev_cursor_d = 0
                pd_n = cur_ad_n["number"]
                ev_d = eval_dt.date()
                pd_start_d = ad_s
                pd_end_d = ad_e
                for idx_p in range(9):
                    prev_cursor_d = cursor_d
                    cursor_d += pd_n
                    seg_s = ad_s + timedelta(days=round(total_ad_d * prev_cursor_d / 45))
                    seg_e = ad_e if idx_p == 8 else (ad_s + timedelta(days=round(total_ad_d * cursor_d / 45)))
                    if ev_d <= seg_e or idx_p == 8:
                        pd_num = pd_n
                        pd_start_d = seg_s
                        pd_end_d = seg_e
                        break
                    pd_n = (pd_n % 9) + 1
                if pd_num is not None:
                    total_pd_d = max(1, (pd_end_d - pd_start_d).days)
                    sd_cursor = 0
                    sd_n = pd_num
                    for idx_s in range(9):
                        sd_cursor += sd_n
                        sd_e = pd_end_d if idx_s == 8 else (pd_start_d + timedelta(days=round(total_pd_d * sd_cursor / 45)))
                        if ev_d <= sd_e or idx_s == 8:
                            sd_num = sd_n
                            break
                        sd_n = (sd_n % 9) + 1
            except Exception:
                pd_num = None
                sd_num = None

        syn_en = str((cur_ad_n or {}).get("synergy_en", "")).lower()
        band = (
            _pick(lang, "Friend", "মিত্র", "मित्र")
            if "friend" in syn_en or "ally" in syn_en or "harmon" in syn_en or "support" in syn_en
            else (
                _pick(lang, "Enemy / Challenging", "শত্রু / সংগ্রাম", "शत्रु / चुनौती")
                if "enemy" in syn_en or "challeng" in syn_en or "friction" in syn_en
                else _pick(lang, "Neutral", "সম", "सम")
            )
        )

        num_dasha = {
            "mulank": mulank,
            "bhagyank": bhagyank,
            "md": (cur_md_n or {}).get("number"),
            "ad": (cur_ad_n or {}).get("number"),
            "pd": pd_num,
            "sd": sd_num if sd_num is not None else bhagyank,
            "md_planet": (cur_md_n or {}).get(p_key) or (cur_md_n or {}).get("planet_en", ""),
            "ad_planet": (cur_ad_n or {}).get(p_key) or (cur_ad_n or {}).get("planet_en", ""),
            "synergy_label": (cur_ad_n or {}).get(s_key) or (cur_ad_n or {}).get("synergy_en", ""),
            "relationship_band": band,
            "timeline": [
                {
                    "number": m.get("number"),
                    "planet": m.get(p_key) or m.get("planet_en", ""),
                    "duration_years": m.get("duration_years"),
                    "start_date": m.get("start_date"),
                    "end_date": m.get("end_date"),
                    "is_current": bool(m.get("is_current")),
                }
                for m in cycle[:10]
            ],
        }
    except Exception:
        num_dasha = {}

    # 8. BNN Dasha-Lord x Live Transit Overlays + Full Retrograde Karma + MEDICAL ASTRO 1 + Siddh Sutras
    bnn_medical: dict[str, Any] = {}
    try:
        md_name = running.mahadasha if running else "Jupiter"
        ad_name = running.antardasha if running else "Mercury"
        pd_name = running.pratyantardasha if running else ""
        active_lords = {md_name, ad_name, pd_name} - {""}
        gender = getattr(payload, "gender", "male") or "male"

        # Gender & role aware retrograde karma alerts across ALL natal retro planets (MD/AD highlighted first)
        ordered_retro = [p for p in (md_name, ad_name) if p in retro_list] + [
            p for p in retro_list if p not in (md_name, ad_name)
        ]
        retro_alerts: list[str] = []
        seen_retro: set[str] = set()
        for pname in ordered_retro:
            if pname in seen_retro or pname not in _RETRO_KARMA_BNN:
                continue
            seen_retro.add(pname)
            base_msg = _pick(lang, *_RETRO_KARMA_BNN[pname])
            tag = (
                _pick(lang, f"[{_pl(pname, lang)} - ACTIVE IN DASHA] ", f"[{_pl(pname, lang)} - চলমান দশায় সক্রিয়] ", f"[{_pl(pname, lang)} - दशा में सक्रिय] ")
                if pname in (md_name, ad_name)
                else f"[{_pl(pname, lang)}] "
            )
            extra_gender = ""
            if pname == "Mars" and gender == "female":
                extra_gender = _pick(
                    lang,
                    " (Female Chart BNN Note: extra harmony & health sensitivity with husband/Mangal Karaka.)",
                    " (নারী কুণ্ডলী BNN সূত্র: জীবনসঙ্গীর সাথে বোঝাপড়া ও স্বাস্থ্যে বাড়তি যত্ন আবশ্যক।)",
                    " (स्त्री कुंडली BNN सूत्र: पति के साथ सामंजस्य एवं स्वास्थ्य पर विशेष ध्यान दें।)",
                )
            elif pname == "Venus" and gender == "male":
                extra_gender = _pick(
                    lang,
                    " (Male Chart BNN Note: practice patience & respect in marriage/Venus karma.)",
                    " (পুরুষ কুণ্ডলী BNN সূত্র: দাম্পত্য জীবনে শ্রদ্ধা, সম্মান ও ধৈর্য বজায় রাখা শুভ।)",
                    " (पुरुष कुंडली BNN सूत्र: दांपत्य जीवन में सम्मान और धैर्य बनाए रखें।)",
                )
            retro_alerts.append(f"{tag}{base_msg}{extra_gender}")

        # Live BNN Dasha-Lord x Transit Overlays reusing evaluate_lagna_gochar_overlays
        ayanamsa_code = getattr(payload, "ayanamsa", "krishnamurti") or "krishnamurti"
        transit_pos = _live_transit_positions(eval_dt, ayanamsa_code)

        class _SimplePlanet:
            def __init__(self, row: dict[str, Any]) -> None:
                self.name = row["name"]
                self.sign_num = row["sign_num"]
                self.house_num = row["house_num"]
                self.is_retrograde = row["is_retrograde"]

        gochar_bnn = evaluate_lagna_gochar_overlays(
            d1_planets=[_SimplePlanet(row) for row in d1_chart_planets],
            transit_positions=transit_pos,
            gender=gender,
            language=lang,
        )
        dasha_overlays = [
            {
                "transit_planet": _pl(ov["transit_planet"], lang),
                "natal_planet": _pl(ov["natal_planet"], lang),
                "relation_label": ov["relation_label"],
                "strength": ov["strength"],
                "strength_label": ov["strength_label"],
                "source": ov["source"],
                "effect": f"{ov['effect']} {ov['natal_context']}".strip(),
                "touches_md": ov["natal_planet"] == md_name,
                "touches_ad": ov["natal_planet"] == ad_name,
            }
            for ov in gochar_bnn.get("all_overlays", [])
            if ov.get("natal_planet") in active_lords
        ][:12]

        guru_round = max(1, int(age_years // 12) + 1)
        siddh_out = evaluate_kundli_siddh_sutras(
            d1_asc_sign=asc_sign_index + 1,
            d1_planets=d1_chart_planets,
            gender=gender,
            language=lang,
            birth_hour=getattr(payload, "hour", None),
            native_name=getattr(payload, "name", "Native"),
        )
        matched_sutras = [
            {"title": s.get("title", ""), "description": s.get("description", ""), "rule_ref": s.get("rule_ref", "")}
            for s in (siddh_out.get("sutras") or [])
            if md_name.lower() in str(s.get("id", "")).lower()
            or ad_name.lower() in str(s.get("id", "")).lower()
            or "lagna_" in str(s.get("id", "")).lower()
        ][:6]

        bnn_medical = {
            "guru_round": guru_round,
            "retrograde_karma_alerts": retro_alerts,
            "dasha_transit_overlays": dasha_overlays,
            "bnn_event_triggers": (gochar_bnn.get("event_triggers") or [])[:6],
            "medical_organ_watch": [
                _medical_organ_watch(md_name, p_info_map, gender, lang),
                _medical_organ_watch(ad_name, p_info_map, gender, lang),
            ],
            "medical_yogas": (siddh_out.get("medical_yogas") or [])[:5],
            "astro_vastu": (siddh_out.get("astro_vastu") or [])[:4],
            "siddh_sutras": matched_sutras,
        }
    except Exception:
        bnn_medical = {}

    remedies = _remedy_for_active_dasha(running, lang, asc_sign_index, houses_map) if running else {}

    return {
        "evaluated_date": eval_dt.strftime("%d-%m-%Y"),
        "kp_dba_activation": kp_dba,
        "chara_dasha": chara_res,
        "kalachakra_dasha": kc_res,
        "ashtottari_dasha": ash_res,
        "mudda_dasha": mudda_res,
        "lal_kitab_cycle_35": lk_cycle,
        "numerology_dasha": num_dasha,
        "bnn_and_medical": bnn_medical,
        "dynamic_remedies": remedies,
    }
