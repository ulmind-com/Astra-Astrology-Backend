"""Advanced Vedic, Mobile (03.pdf), Name (01.pdf), & Dasha Numerology Engines.

Codifies client resource modules previously unbuilt or partially built:
  1. Sepharial 3x3 Mobile Grid 4th Aspects (`Mobile Number Numerology/03.pdf` pp.139-148)
  2. DOB Missing-Digit Mobile Compensation (`02.pdf` p.1 & `03.pdf` p.166)
  3. Mobile / ATM PIN Generator & Auditor (`03.pdf` pp.169-171)
  4. Birth-Date Phone Charging Direction (`03.pdf` p.163) & Last-6/Last-2 Digit Rules (`03.pdf` pp.162, 165)
  5. Avoid Pair (`36/63/49/94/58/85`) & Repetition (`22/44/77/88/99` vs `11/33/55/66`) canon (`01.pdf` & `02.pdf`)
  6. 4-Component Name Harmony (Initials / First / Middle / Surname) + 1..9 Root Rules (`Name Numerology/01.pdf`)
  7. 4th-Tier Vedic Sukshma Dasha (SD hours) + 3-Tier MD/AD/SD Synergy Band + Pair 4-Domain Readings (`vedic-numero.txt`)
  8. Couple / Partner Numerology Compatibility (9x9 Friendship + Mutual Missing-Digit Fulfillment)
  9. Strict EN / BN / HI trilingual localization sharing `numerology_text.py`
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any

from app.services.report_store import numerology_text as nt

Lang = str


def t3(lang: str, en: str, bn: str, hi: str) -> str:
    """Select localized text by language ('en', 'bn', 'hi')."""
    if lang == "en":
        return en
    if lang == "hi":
        return hi
    return bn


def get_lang(raw: str | None) -> str:
    return raw if raw in ("en", "bn", "hi") else "bn"


# ---------------------------------------------------------------------------
# 1. Mobile 4th Aspects (`03.pdf` pp.139-148) & Avoid Combos (`01.pdf`)
# ---------------------------------------------------------------------------

FOURTH_ASPECT_RULES: list[tuple[int, int, str, str, str]] = [
    (
        3,
        8,
        "Deep philosophical / judicial wisdom (good for Judge, Astrologer, Advisor), but brings initial struggle & marital friction.",
        "গভীর বিচারবুদ্ধি ও পরামর্শ ক্ষমতা (বিচারক, জ্যোতিষী বা উপদেষ্টার জন্য শুভ), তবে জীবনে প্রাথমিক সংগ্রাম ও দাম্পত্য টানাপোড়েন থাকতে পারে।",
        "गहरी न्यायिक व सलाहकार क्षमता (न्यायाधीश, ज्योतिषी, सलाहकार के लिए श्रेष्ठ), पर प्रारंभिक संघर्ष एवं दांपत्य तनाव संभव।",
    ),
    (
        6,
        4,
        "Strong attraction/love affairs but reproductive/skin sensitivity; guard relationship discipline carefully.",
        "প্রবল আকর্ষণ ও প্রণয় প্রবণতা, তবে প্রজনন বা ত্বকের সংবেদনশীলতা দেখা দিতে পারে — সম্পর্কে শৃঙ্খলা বজায় রাখুন।",
        "प्रबल आकर्षण व प्रेम संबंध, पर त्वचा या प्रजनन अंगों की संवेदनशीलता संभव — संबंधों में मर्यादा बनाए रखें।",
    ),
    (
        5,
        2,
        "Sharp memory, healing hands, intuition, occult/astrology talent, and strong foreign travel fortune.",
        "তীক্ষ্ণ স্মৃতিশক্তি, নিরাময় ক্ষমতা (Healing), প্রখর অন্তর্দৃষ্টি, জ্যোতিষ প্রতিভা এবং বিদেশ ভ্রমণের যোগ।",
        "तीक्ष्ण स्मरण शक्ति, हीलिंग व अंतर्ज्ञान, ज्योतिष प्रतिभा तथा विदेश यात्रा के प्रबल योग।",
    ),
    (
        9,
        8,
        "Rigid/argumentative temperament & sibling friction; well-suited for Engineers, Doctors, and Advocates.",
        "তর্কপ্রবণ ও জেদি মানসিকতা এবং ভাইদের সাথে মতানৈক্য, তবে ইঞ্জিনিয়ার, ডাক্তার বা আইনজীবীদের জন্য কার্যকর।",
        "तर्कशील व हठी स्वभाव और भाइयों से मतभेद, पर इंजीनियर, चिकित्सक व अधिवक्ताओं के लिए उपयोगी।",
    ),
    (
        1,
        4,
        "Risk of debt, government/tax notices, chronic ailment, and delayed growth; keep tax/legal paperwork clean.",
        "ঋণ, সরকারি বা আয়কর নোটিশ এবং বিলম্বিত উন্নতির ঝুঁকি — আর্থিক ও আইনি কাগজপত্র সর্বদা স্বচ্ছ রাখুন।",
        "ऋण, सरकारी या आयकर नोटिस और विलंबित प्रगति का जोखिम — कर व कानूनी दस्तावेज़ स्वच्छ रखें।",
    ),
    (
        3,
        5,
        "Success blooms away from birthplace & suits online/digital work; guard elder/father-in-law breathing health.",
        "জন্মস্থানের বাইরে ও অনলাইন/ডিজিটাল কাজে দারুণ সাফল্য; গুরুজন বা শ্বশুরের শ্বাসকষ্টজনিত স্বাস্থ্যে নজর রাখুন।",
        "जन्मस्थान से दूर व ऑनलाइन कार्य में सफलता; पिता/ससुर के श्वास स्वास्थ्य का ध्यान रखें।",
    ),
    (
        9,
        6,
        "Excellent event-planning & creative coordination skill, but may trigger sibling-spouse friction or multiple affairs.",
        "দক্ষ ইভেন্ট প্ল্যানার ও সৃজনশীল সমন্বয় ক্ষমতা, তবে পরিবারে স্ত্রী-ভাই মতবিরোধ বা একাধিক সম্পর্কের ঝুঁকি থাকে।",
        "उत्कृष्ट इवेंट प्लानर व रचनात्मक क्षमता, पर भाई-जीवनसाथी मतभेद या एकाधिक संबंधों से सावधानी आवश्यक।",
    ),
    (
        1,
        2,
        "Mind distraction, sharp ups-downs, Pitru Dosha stress, or one major financial reset — followed by rising back up.",
        "মনোযোগের বিক্ষেপ, একবার বড় আর্থিক ধস ও পরে পুনরুত্থান; পিতৃ-শান্তি ও সঞ্চয় শৃঙ্খলা বজায় রাখুন।",
        "ध्यान भटकाव, जीवन में एक बार बड़ा आर्थिक उतार व पुनः उत्थान; पितृ शांति व बचत अनुशासन रखें।",
    ),
]

# `01.pdf` Neutral combos that are ALSO on the strict "Avoid / Don't select" list
AVOID_EXTRA_PAIRS_INFO: dict[str, tuple[str, str, str]] = {
    "36": (
        "High principles & deep knowledge, yet struggles in verbal presentation and education continuity (in 01.pdf Avoid List).",
        "উচ্চ নীতিবোধ ও গভীর জ্ঞান থাকলেও শিক্ষায় বাধা এবং বক্তব্য উপস্থাপনায় জড়তা আসে (০১.পিডিএফ পরিহারযোগ্য তালিকা)।",
        "उच्च सिद्धांत व ज्ञान होने पर भी शिक्षा में बाधा और प्रस्तुति में कठिनाई (01.pdf परिहार्य सूची)।",
    ),
    "63": (
        "Rigid academic principles with communication friction and delayed recognition (in 01.pdf Avoid List).",
        "কঠোর আদর্শবাদী স্বভাব, কিন্তু জনসমক্ষে নিজের যোগ্যতা প্রকাশে বাধা তৈরি করে (০১.পিডিএফ পরিহারযোগ্য তালিকা)।",
        "कठोर आदर्शवादी स्वभाव, पर अपनी बात प्रभावी ढंग से रखने में बाधा (01.pdf परिहार्य सूची)।",
    ),
    "49": (
        "Drawn to high-risk pursuits or uniform services; sudden conflicts & harshness risk (in 01.pdf Avoid List).",
        "ঝুঁকিপূর্ণ কাজ বা ইউনিফর্ম পেশার প্রতি ঝোঁক, তবে আকস্মিক সংঘাত ও বিতর্কের ঝুঁকি থাকে (০১.পিডিএফ পরিহারযোগ্য তালিকা)।",
        "जोखिम भरे कार्य या वर्दी सेवा की ओर झुकाव, पर अचानक विवाद का जोखिम (01.pdf परिहार्य सूची)।",
    ),
    "94": (
        "Daring & impulsive mentality; vulnerable to abrupt conflicts or legal risk (in 01.pdf Avoid List).",
        "দুঃসাহসিক মানসিকতা, তবে অহেতুক সংঘাত ও আইনি বিপত্তির ঝুঁকি বাড়ায় (০১.পিডিএফ পরিহারযোগ্য তালিকা)।",
        "दुस्साहसी मानसिकता, जो अचानक विवाद या कानूनी जोखिम बढ़ाती है (01.pdf परिहार्य सूची)।",
    ),
    "58": (
        "Deals in large monetary sums yet suffers stuck payments & blocked cashflow (in 01.pdf Avoid List).",
        "বড় অঙ্কের আর্থিক লেনদেনে যুক্ত থাকলেও টাকা আটকে যাওয়া বা পেমেন্ট জটের প্রবণতা (০১.পিডিএফ পরিহারযোগ্য তালিকা)।",
        "बड़े पैसों के लेन-देन के बावजूद भुगतान अटकने व नकदी रुकावट का योग (01.pdf परिहार्य सूची)।",
    ),
    "85": (
        "Shrewd financial calculation weighed down by delayed receivables & frozen funds (in 01.pdf Avoid List).",
        "অর্থনৈতিক হিসাব-নিকাশে তীক্ষ্ণ হলেও পাওনা টাকা আদায়ে বিলম্ব ঘটায় (০১.পিডিএফ পরিহারযোগ্য তালিকা)।",
        "तेज़ वित्तीय गणित के बावजूद बकाया धन मिलने में अत्यधिक विलंब (01.pdf परिहार्य सूची)।",
    ),
}

# Explicit repeat symptoms per `01.pdf` and `02.pdf`
MOBILE_REPETITION_RULES: dict[int, tuple[tuple[str, str, str], tuple[str, str, str]]] = {
    # digit: (2x_msg (en, bn, hi), 3plus_msg (en, bn, hi))
    1: (
        (
            "11 (2x): Sharp speech & confident attitude — strong leadership if kept grounded.",
            "১১ (২ বার): আত্মবিশ্বাসী মনোভাব ও দ্রুত বাকপটুতা — সংযত রাখলে নেতৃত্বের শুভ শক্তি।",
            "11 (2 बार): आत्मविश्वासी व तेज़ वाणी — संयम से नेतृत्व की शुभ शक्ति देता है।",
        ),
        (
            "111 (3x+): Highly stubborn & egoistic; tends to ignore wise counsel.",
            "১১১ (৩+ বার): অতিরিক্ত অহংকার ও একগুঁয়েমি — অন্যের শুভ পরামর্শ মানতে চান না।",
            "111 (3+ बार): अत्यधिक हठ व अहंकार; दूसरों की उचित सलाह मानने में कठिनाई।",
        ),
    ),
    2: (
        (
            "22 (2x — Caution): Helps others progress while personal growth stalls; mood swings & BP sensitivity.",
            "২২ (২ বার — সতর্কতা): অন্যদের এগিয়ে দিলেও নিজের উন্নতি আটকে থাকে; মুড সুইং ও রক্তচাপের প্রবণতা।",
            "22 (2 बार — सावधानी): दूसरों को आगे बढ़ाते हैं पर स्वयं की प्रगति रुकती है; मूड स्विंग व बीपी संवेदनशीलता।",
        ),
        (
            "222 (3x+ — Avoid): Hyper-emotional isolation, loneliness & emotional instability.",
            "২২২ (৩+ বার — পরিহারযোগ্য): অতিরিক্ত আবেগপ্রবণতা, একাকিত্ব ও মানসিক অস্থিরতা তৈরি করে।",
            "222 (3+ बार — टालें): अति-भावुकता, अकेलापन और गहरी मानसिक अस्थिरता देता है।",
        ),
    ),
    3: (
        (
            "33 (2x — Auspicious): Blessings of Guru/teachers, wisdom & legal relief.",
            "৩৩ (২ বার — শুভ): গুরু ও শিক্ষকের আশীর্বাদ, প্রজ্ঞা এবং আইনি বিবাদে সুরক্ষা দেয়।",
            "33 (2 बार — शुभ): गुरु व शिक्षकों का आशीर्वाद, ज्ञान और कानूनी मामलों में रक्षा।",
        ),
        (
            "333 (3x+ — Caution): Restless hunger for knowledge lacking practical execution.",
            "৩৩৩ (৩+ বার — সতর্কতা): কেবল জ্ঞানের ক্ষুধা থাকলেও বাস্তব কর্মক্ষেত্রে প্রয়োগের ঘাটতি।",
            "333 (3+ बार — सावधानी): ज्ञान की भूख अधिक पर व्यावहारिक कार्य-निष्ठा की कमी।",
        ),
    ),
    4: (
        (
            "44 (2x — Avoid): Recurring delays, struggle & headaches (avoid 44 at all cost per 02.pdf).",
            "৪৪ (২ বার — বর্জনীয়): অহেতুক বিলম্ব, সংগ্রাম ও মাথাব্যথার কারণ (০২.পিডিএফ মতে ৪৪ বর্জনীয়)।",
            "44 (2 बार — सख्त वर्जित): अनावश्यक देरी, संघर्ष और सिरदर्द (02.pdf अनुसार 44 टालें)।",
        ),
        (
            "444 (3x+ — Avoid): Severe instability, mental fog & unpredictable career shocks.",
            "৪৪৪ (৩+ বার — বর্জনীয়): কর্মক্ষেত্রে চরম অস্থিরতা, বিভ্রান্তি ও আকস্মিক বাধা আনে।",
            "444 (3+ बार — वर्जित): भारी अस्थिरता, मानसिक भ्रम और अचानक बाधाएँ।",
        ),
    ),
    5: (
        (
            "55 (2x — Auspicious): Clever business communication & dynamic liquidity flow.",
            "৫৫ (২ বার — শুভ): চতুর ব্যবসা বুদ্ধি, বাগ্মিতা এবং দ্রুত আর্থিক প্রবাহ বৃদ্ধি করে।",
            "55 (2 बार — शुभ): चतुर व्यापारिक संवाद और निरंतर धन प्रवाह बढ़ाता है।",
        ),
        (
            "555 (3x+ — Caution): Scattered speech control, lethargy & unfocused promises.",
            "৫৫৫ (৩+ বার — সতর্কতা): আলস্য, কথাবার্তায় নিয়ন্ত্রণহীনতা ও বক্তব্য ঠিকমতো বোঝাতে ব্যর্থতা।",
            "555 (3+ बार — सावधानी): आलस्य, वाणी पर नियंत्रण की कमी और बात स्पष्ट न कर पाना।",
        ),
    ),
    6: (
        (
            "66 (2x — Auspicious): Attracts luxury, romance, travel & harmonious lifestyle.",
            "৬৬ (২ বার — শুভ): বিলাসিতা, রোমান্স, ভ্রমণ ও সুখী জীবনযাত্রা আকর্ষণ করে।",
            "66 (2 बार — शुभ): विलासिता, प्रेम, यात्रा और आरामदायक जीवनशैली आकर्षित करता है।",
        ),
        (
            "666 (3x+ — Caution): Relationship strain & inability to enjoy or retain wealth.",
            "৬৬৬ (৩+ বার — সতর্কতা): সম্পর্কের ভাঙন ও সম্পদ থাকা সত্ত্বেও ভোগে বিঘ্ন ঘটায়।",
            "666 (3+ बार — सावधानी): रिश्तों में दरार और सुख-सुविधाओं के उपभोग में बाधा।",
        ),
    ),
    7: (
        (
            "77 (2x — Mixed/Avoid): Deep research/networking intuition, but 01.pdf flags anxiety & mood swings.",
            "৭৭ (২ বার — সতর্কতা): অন্তর্দৃষ্টি ও নেটওয়ার্কিং দিলেও ০১.পিডিএফ মতে মানসিক অস্থিরতা ও উদ্বেগ আনে।",
            "77 (2 बार — सावधानी): आध्यात्मिक अंतर्ज्ञान देता है पर 01.pdf अनुसार चिंता व मूड स्विंग बढ़ाता है।",
        ),
        (
            "777 (3x+ — Caution): Chronic anxiety & disruption of close social circles.",
            "৭৭৭ (৩+ বার — সতর্কতা): অভ্যন্তরীণ উদ্বেগ ও ঘনিষ্ঠ সামাজিক সম্পর্কের ভাঙন তৈরি করে।",
            "777 (3+ बार — सावधानी): मानसिक अशांति और सामाजिक दायरे में बिखराव।",
        ),
    ),
    8: (
        (
            "88 (2x — Avoid): Relentless struggle, karmic delays & slow returns per 01.pdf/02.pdf.",
            "৮৮ (২ বার — বর্জনীয়): ক্রমাগত সংগ্রাম, কাজে বিলম্ব ও বাধাবিপত্তি তৈরি করে।",
            "88 (2 बार — वर्जित): निरंतर संघर्ष, हर कार्य में देरी और बाधाएँ देता है।",
        ),
        (
            "888 (3x+ — Avoid): Heavy Saturnian obstacles, delays & isolation.",
            "৮৮৮ (৩+ বার — বর্জনীয়): শনির প্রবল বাধা, দীর্ঘসূত্রিতা ও আর্থিক চাপ বাড়ায়।",
            "888 (3+ बार — वर्जित): भारी शनि अवरोध, संघर्ष और आर्थिक दबाव।",
        ),
    ),
    9: (
        (
            "99 (2x — Caution): High ambition & fire, yet 01.pdf notes debt, temper & blood sensitivity.",
            "৯৯ (২ বার — সতর্কতা): উচ্চাকাঙ্ক্ষা ও উদ্যম দিলেও ঋণ, রাগ ও রক্তচাপের ঝুঁকি বাড়ায়।",
            "99 (2 बार — सावधानी): उच्च ऊर्जा व महत्वाकांक्षा, पर 01.pdf अनुसार क्रोध, कर्ज व रक्त-विकार का जोखिम।",
        ),
        (
            "999 (3x+ — Avoid): Excessive aggression, legal fights & energy drained in disputes.",
            "৯৯৯ (৩+ বার — বর্জনীয়): অতিরিক্ত ক্রোধ, আইনি ঝামেলা ও অহেতুক বিবাদের ঝুঁকি।",
            "999 (3+ बार — वर्जित): अत्यधिक क्रोध, झगड़े व कानूनी विवाद में ऊर्जा का क्षय।",
        ),
    ),
}

# Charging Direction by Birth Day (1..31) from `03.pdf` p.163
_CHARGING_DIR_GROUPS: list[tuple[set[int], tuple[str, str, str]]] = [
    ({1, 10, 19, 28}, ("North", "উত্তর দিক (North)", "उत्तर दिशा (North)")),
    ({2, 11, 20, 29}, ("South-West", "নৈঋত্য কোণ / দক্ষিণ-পশ্চিম (South-West)", "नैऋत्य कोण / दक्षिण-पश्चिम (South-West)")),
    ({3, 12, 21, 30}, ("East", "পূর্ব দিক (East)", "पूर्व दिशा (East)")),
    ({4, 13, 22, 31}, ("South-East", "আগ্নেয় কোণ / দক্ষিণ-পূর্ব (South-East)", "आग्नेय कोण / दक्षिण-पूर्व (South-East)")),
    ({5, 14, 23}, ("South-West", "নৈঋত্য কোণ / দক্ষিণ-পশ্চিম (South-West)", "नैऋत्य कोण / दक्षिण-पश्चिम (South-West)")),
    ({6, 15, 24}, ("North-West", "বায়ব্য কোণ / উত্তর-পশ্চিম (North-West)", "वायव्य कोण / उत्तर-पश्चिम (North-West)")),
    ({7, 16, 25}, ("West", "পশ্চিম দিক (West)", "पश्चिम दिशा (West)")),
    ({8, 17, 26}, ("North-East", "ঈশান কোণ / উত্তর-পূর্ব (North-East)", "ईशान कोण / उत्तर-पूर्व (North-East)")),
    ({9, 18, 27}, ("South", "দক্ষিণ দিক (South)", "दक्षिण दिशा (South)")),
]

# Enemy PIN totals by BN/Mulank (`03.pdf` p.171)
_ENEMY_PIN_TOTALS: dict[int, set[int]] = {
    1: {8},
    2: {2, 4, 9},
    3: {4, 6},
    4: {2, 4, 9},
    5: {2, 4, 8, 9},
    6: {3},
    7: {9},
    8: {1, 4, 9},
    9: {2, 4, 8},
}

# `03.pdf` pp. 150-151 Complete 19-Profession Internal Combinations
PROFESSION_COMBINATIONS_03: dict[str, dict[str, Any]] = {
    "doctor": {"combos": ["19", "3", "7", "319"], "digits": [1, 3, 7, 9], "label": ("Doctor / Pharma / Medical", "চিকিৎসা / ফার্মা / মেডিকেল", "चिकित्सा / फार्मा / मेडिकल")},
    "medicine": {"combos": ["19", "3", "7", "319"], "digits": [1, 3, 7, 9], "label": ("Doctor / Pharma / Medical", "চিকিৎসা / ফার্মা / মেডিকেল", "चिकित्सा / फार्मा / मेडिकल")},
    "it": {"combos": ["19", "3", "75", "57", "319"], "digits": [1, 3, 5, 7, 9], "label": ("Engineer / IT / Software", "ইঞ্জিনিয়ার / আইটি / সফটওয়্যার", "इंजीनियर / आईटी / सॉफ्टवेयर")},
    "tech": {"combos": ["19", "3", "75", "57", "319"], "digits": [1, 3, 5, 7, 9], "label": ("Engineer / IT / Software", "ইঞ্জিনিয়ার / আইটি / সফটওয়্যার", "इंजीनियर / आईटी / सॉफ्टवेयर")},
    "luxury": {"combos": ["67", "76", "17", "6", "2", "69", "96"], "digits": [6, 7, 1, 2, 9], "label": ("Media / Glamour / Artist / Fashion", "মিডিয়া / গ্ল্যামার / ফ্যাশন ও শিল্প", "मीडिया / ग्लैमर / कला व फैशन")},
    "media": {"combos": ["67", "76", "17", "6", "2", "69", "96"], "digits": [6, 7, 1, 2, 9], "label": ("Media / Glamour / Artist / Fashion", "মিডিয়া / গ্ল্যামার / ফ্যাশন ও শিল্প", "मीडिया / ग्लैमर / कला व फैशन")},
    "education": {"combos": ["31", "75", "33"], "digits": [3, 1, 7, 5], "label": ("Teacher / Professor / Academics", "শিক্ষকতা / অধ্যাপনা ও শিক্ষা", "शिक्षक / प्रोफेसर व शिक्षा")},
    "finance": {"combos": ["75", "55"], "digits": [7, 5], "label": ("Accounts / Banking / Finance", "অ্যাকাউন্টস / ব্যাংকিং ও অর্থ", "अकाउंट्स / बैंकिंग व वित्त")},
    "lawyer": {"combos": ["38", "17", "31"], "digits": [3, 8, 1, 7], "label": ("Lawyer / Judge / Advocacy", "আইনজীবী / বিচারক / ওকালতি", "वकील / न्यायाधीश व कानून")},
    "business": {"combos": ["55", "66"], "digits": [5, 6, 1], "label": ("Business / Trading / Money Flow / Agents", "ব্যবসা / ট্রেডিং ও এজেন্ট", "व्यापार / ट्रेडिंग व मनी फ्लो")},
    "army": {"combos": ["19", "91", "94"], "digits": [1, 9, 4], "label": ("Army / Police / Fire / Defense", "সেনা / পুলিশ / দমকল / প্রতিরক্ষা", "सेना / पुलिस / अग्निशमन व रक्षा")},
    "occult": {"combos": ["371", "75", "57", "25", "52"], "digits": [3, 7, 1, 5, 2], "label": ("Occult Science / Astrology / Vastu", "জ্যোতিষ / বাস্তু ও গুপ্তবিদ্যা", "ज्योतिष / वास्तु व गूढ़ विद्या")},
    "sports": {"combos": ["19", "91", "99", "7", "319", "95", "59"], "digits": [1, 9, 7, 3, 5], "label": ("Sports & Athletics", "ক্রীড়া ও অ্যাথলেটিক্স", "खेल व एथलेटिक्स")},
    "hospital": {"combos": ["54", "13", "17", "9"], "digits": [5, 4, 1, 3, 7, 9], "label": ("Hospital / Court Administration Staff", "হাসপাতাল / আদালত কর্মী", "अस्पताल व न्यायालय स्टाफ")},
    "consultant": {"combos": ["57", "37"], "digits": [5, 7, 3], "label": ("Consultant & Strategic Advisor", "পরামর্শদাতা ও কনসালট্যান্ট", "परामर्शदाता व सलाहकार")},
    "real_estate": {"combos": ["88", "2", "5", "55", "66"], "digits": [8, 2, 5, 6], "label": ("Builders / Real Estate / Land", "বিল্ডার্স / রিয়েল এস্টেট ও জমি", "बिल्डर्स / रियल एस्टेट व भूमि")},
    "healing": {"combos": ["87", "25", "52"], "digits": [8, 7, 2, 5], "label": ("Healing / Wellness / Therapy", "হিলিং ও ওয়েলনেস থেরাপি", "हीलिंग व वेलनेस थेरेपी")},
    "events": {"combos": ["69", "96", "319"], "digits": [6, 9, 3, 1], "label": ("Events & Wedding Planners", "ইভেন্ট ও ওয়েডিং প্ল্যানিং", "इवेंट व वेडिंग प्लानिंग")},
    "politician": {"combos": ["11", "17", "71", "57", "19", "91"], "digits": [1, 7, 5, 9], "label": ("Politicians & Public Leadership", "রাজনীতি ও জননেতৃত্ব", "राजनीति व जननेतृत्व")},
    "travel": {"combos": ["5", "7", "6"], "digits": [5, 7, 6], "label": ("Tour & Travel / Aviation", "ভ্রমণ ও ট্যুরিজম ব্যবসা", "टूर एवं ट्रैवल")},
    "marriage": {"combos": ["2", "5", "6", "15", "51"], "digits": [2, 5, 6, 1], "label": ("Marriage Harmony & Relationships", "দাম্পত্য শান্তি ও বিবাহ", "विवाह सुख व संबंध सामंजस्य")},
    "govt_job": {"combos": ["11", "17", "71", "19", "91"], "digits": [1, 7, 9], "label": ("Government Service / Civil Exams", "সরকারি চাকরি ও প্রশাসন", "सरकारी नौकरी व प्रशासन")},
}

# `03.pdf` pp. 173-176 Purpose-Specific Mobile / ATM PIN Library
PURPOSE_PIN_CATALOG_03: list[dict[str, Any]] = [
    {"purpose": ("Good Married Life", "সুখী দাম্পত্য জীবন", "सुखी दांपत्य जीवन"), "pins": ["5666", "5667"], "root": 5},
    {"purpose": ("Foreign Travel & Visa", "বিদেশ যাত্রা ও ভিসা", "विदेश यात्रा व वीज़ा"), "pins": ["6357", "1113", "3759", "6375"], "root": 3},
    {"purpose": ("Good Health & Vitality", "সুস্বাস্থ্য ও নিরোগ জীবন", "उत्तम स्वास्थ्य व ऊर्जा"), "pins": ["3569"], "root": 5},
    {"purpose": ("Career Promotion", "চাকরিতে পদোন্নতি", "नौकरी में पदोन्नति"), "pins": ["1356"], "root": 6},
    {"purpose": ("Money Attraction & Cashflow", "অর্থ আকর্ষণ ও আয় বৃদ্ধি", "धन आकर्षण व आय वृद्धि"), "pins": ["1356", "1355"], "root": 5},
    {"purpose": ("Business Growth", "ব্যবসায়িক সমৃদ্ধি", "व्यापारिक उन्नति"), "pins": ["5559", "1569"], "root": 3},
    {"purpose": ("Property & House", "বাড়ি ও সম্পত্তি লাভ", "संपत्ति व गृह निर्माण"), "pins": ["2588", "4568"], "root": 5},
    {"purpose": ("Peace of Mind & Harmony", "মানসিক শান্তি ও সম্প্রীতি", "मानसिक शांति व सद्भाव"), "pins": ["5151", "3569"], "root": 3},
]

# `03.pdf` pp. 158-159 Exact 4x+ Repetition Warning Library
EXTREME_REPETITION_4PLUS_03: dict[int, tuple[str, str, str]] = {
    1: (
        "4+ ones (1111+): Mismanagement, short temper, stress, ego friction & heart strain.",
        "৪+ বার ১ (১১১১+): অব্যবস্থাপনা, ক্রোধ, মানসিক চাপ, অহং ও হৃদযন্ত্রের চাপ বাড়ায়।",
        "4+ बार 1 (1111+): अव्यवस्था, क्रोध, अहं विवाद व हृदय पर दबाव।",
    ),
    2: (
        "4+ twos (2222+): Acute mood swings, overthinking, low mood & BP fluctuations.",
        "৪+ বার ২ (২২২২+): তীব্র মুড সুইং, অতিরিক্ত দুশ্চিন্তা ও নিম্ন রক্তচাপ/মানসিক অস্থিরতা।",
        "4+ बार 2 (2222+): तीव्र मूड स्विंग, अति-चिंता व निम्न रक्तचाप।",
    ),
    3: (
        "4+ threes (3333+): Talkativeness, weight sensitivity, strong planning but weak execution.",
        "৪+ বার ৩ (৩৩৩৩+): বাচালতা, ওজন বৃদ্ধি এবং ভালো পরিকল্পনা হলেও বাস্তবায়নের ঘাটতি।",
        "4+ बार 3 (3333+): वाचालता, वजन वृद्धि व योजना के क्रियान्वयन में कमी।",
    ),
    4: (
        "4+ fours (4444+): Illusion, fear, sudden gain/loss, headaches & legal/online fraud vulnerability.",
        "৪+ বার ৪ (৪৪৪৪+): ভ্রম, ভয়, হঠাৎ লাভ-ক্ষতি, মাথাব্যথা ও প্রতারণা বা আইনি ঝুঁকি।",
        "4+ बार 4 (4444+): भ्रम, भय, अचानक लाभ-हानि, सिरदर्द व कानूनी/ऑनलाइन जोखिम।",
    ),
    5: (
        "4+ fives (5555+): Lethargy, illogical promises, payment blocks & scattered focus.",
        "৪+ বার ৫ (৫৫৫৫+): আলস্য, অর্থের ক্ষতি ও মনোযোগহীন কথাবার্তা আনে।",
        "4+ बार 5 (5555+): आलस्य, धन हानि व असंगत संवाद।",
    ),
    6: (
        "4+ sixes (6666+): Excess indulgence, overspending, relationship gossip & reproductive health strain.",
        "৪+ বার ৬ (৬৬৬৬+): অতিরিক্ত ব্যয়, সম্পর্কের জটিলতা ও অপবাদ ঝুঁকি।",
        "4+ बार 6 (6666+): अत्यधिक खर्च, संबंधों में तनाव व अपयश का जोखिम।",
    ),
    7: (
        "4+ sevens (7777+): Indecision, over-analysis, internal restlessness & social detachment.",
        "৪+ বার ৭ (৭৭৭৭+): সিদ্ধান্তহীনতা, অতিরিক্ত বিশ্লেষণ ও সামাজিক বিচ্ছিন্নতা।",
        "4+ बार 7 (7777+): अनिर्णय, अति-विश्लेषण व सामाजिक अलगाव।",
    ),
    8: (
        "4+ eights (8888+): Heavy delays, struggle, property/court stress & exhaustive effort.",
        "৪+ বার ৮ (৮৮৮৮+): দীর্ঘ বাধা, সম্পত্তি বা আইনি জটিলতা ও অক্লান্ত সংগ্রাম।",
        "4+ बार 8 (8888+): भारी विलंब, संपत्ति/कोर्ट तनाव व निरंतर संघर्ष।",
    ),
    9: (
        "4+ nines (9999+): Harsh speech, surgery/injury caution, debts & impulsive anger.",
        "৪+ বার ৯ (৯৯৯৯+): রূঢ় বাণী, রক্তপাত/সার্জারি সতর্কতা ও রাগের প্রবণতা।",
        "4+ बार 9 (9999+): कठोर वाणी, चोट/सर्जरी सावधानी व अत्यधिक क्रोध।",
    ),
}


def compute_mobile_advanced_insights(
    *,
    clean_mob: str,
    digits: list[int],
    digit_counts: dict[int, int],
    mulank: int,
    bhagyank: int,
    birth_date_str: str,
    lang: str,
) -> dict[str, Any]:
    """Computes `03.pdf` 4th aspects, missing DOB compensation, last-6/last-2 rules, charging direction & lucky PINs."""
    has_d = lambda x: digit_counts.get(x, 0) > 0

    # 1. Sepharial 4th Aspects (`03.pdf` pp.139-148)
    fourth_aspects: list[dict[str, Any]] = []
    for d1, d2, en_t, bn_t, hi_t in FOURTH_ASPECT_RULES:
        if has_d(d1) and has_d(d2):
            fourth_aspects.append({
                "pair_code": f"{d1}-{d2}",
                "from_digit": d1,
                "to_digit": d2,
                "meaning": t3(lang, en_t, bn_t, hi_t),
            })

    # 2. Missing DOB Compensation (`02.pdf` p.1 & `03.pdf` p.166)
    dob_present: set[int] = set()
    b_day = 0
    if birth_date_str and "-" in birth_date_str:
        dob_digits = [int(c) for c in birth_date_str if c.isdigit() and c != "0"]
        dob_present = set(dob_digits) | {mulank, bhagyank}
        try:
            b_day = int(birth_date_str.split("-")[2])
        except Exception:
            b_day = 0

    dob_missing = [d for d in range(1, 10) if dob_present and d not in dob_present]
    filled_by_mobile = [d for d in dob_missing if has_d(d)]
    still_missing = [d for d in dob_missing if not has_d(d)]

    if not dob_present:
        comp_summary = t3(
            lang,
            "Provide DOB to check how this mobile fills missing birth-grid digits.",
            "জন্মতারিখ দিলে এই নম্বরটি জন্ম-গ্রিডের কোন অনুপস্থিত অঙ্ক পূরণ করছে তা দেখা যাবে।",
            "जन्म तिथि देने पर यह नंबर कुंडली ग्रिड के किन लुप्त अंकों की पूर्ति करता है, यह दिखेगा।",
        )
    elif filled_by_mobile:
        comp_summary = t3(
            lang,
            f"Mobile compensates {len(filled_by_mobile)} missing DOB digit(s): {', '.join(map(str, filled_by_mobile))}.",
            f"মোবাইল নম্বরটি আপনার জন্ম-গ্রিডের {len(filled_by_mobile)}টি অনুপস্থিত অঙ্ক পূরণ করছে: {', '.join(map(str, filled_by_mobile))}।",
            f"मोबाइल नंबर आपकी जन्म कुंडली ग्रिड के {len(filled_by_mobile)} अनुपस्थित अंकों की पूर्ति करता है: {', '.join(map(str, filled_by_mobile))}।",
        )
    else:
        comp_summary = t3(
            lang,
            "All DOB digits present or none of the missing birth digits are compensated by this number.",
            "জন্ম-গ্রিডের অনুপস্থিত অঙ্কগুলো এই মোবাইল নম্বরে পাওয়া যায়নি।",
            "जन्म ग्रिड के अनुपस्थित अंक इस मोबाइल नंबर से पूरे नहीं हो रहे हैं।",
        )

    # 3. Last 6 Digits Impact & Last 2 Digits Zero Rule (`03.pdf` pp.162, 165)
    last_six = clean_mob[-6:]
    last_two = clean_mob[-2:]
    good_end_zeros = {"10", "30", "50", "60", "90"}
    if last_two == "00" or ("0" in last_two and last_two not in good_end_zeros):
        last_two_alert = t3(
            lang,
            f"Last two digits ({last_two}) contain an unsupported zero — `03.pdf` advises avoiding trailing zeros (only 10, 30, 50, 60, 90 are positive).",
            f"শেষ দুটি অঙ্ক ({last_two})-এ শূন্য রয়েছে — ০৩.পিডিএফ মতে শেষ ২ ডিজিটে দুর্বল শূন্য এড়ানো উচিত (শুধু ১০, ৩০, ৫০, ৬০, ৯০ শুভ)।",
            f"अंतिम दो अंक ({last_two}) में शून्य है — 03.pdf अनुसार अंतिम 2 अंकों में कमज़ोर शून्य टालें (केवल 10, 30, 50, 60, 90 शुभ)।",
        )
    else:
        last_two_alert = t3(
            lang,
            f"Last two digits ({last_two}) pass the zero-safety check (`03.pdf` p.165).",
            f"শেষ দুটি অঙ্ক ({last_two}) শূন্য-সতর্কতা পরীক্ষায় উত্তীর্ণ (০৩.পিডিএফ পৃ.১৬৫)।",
            f"अंतिम दो अंक ({last_two}) शून्य-सुरक्षा नियम में अनुकूल हैं (03.pdf पृ.165)।",
        )

    last_six_summary = t3(
        lang,
        f"High-Impact Last 6 Digits: {last_six} (carries primary daily manifestation weightage vs first 4 digits per 03.pdf p.162).",
        f"সর্বোচ্চ প্রভাবশালী শেষ ৬ ডিজিট: {last_six} (০৩.পিডিএফ পৃ.১৬২ অনুযায়ী প্রথম ৪ ডিজিটের চেয়ে শেষ ৬টির প্রভাব সর্বাধিক)।",
        f"सर्वाधिक प्रभावशाली अंतिम 6 अंक: {last_six} (03.pdf पृ.162 के अनुसार शुरुआती 4 अंकों से अधिक प्रभाव)।",
    )

    # 4. Charging Direction (`03.pdf` p.163)
    charging_dir = t3(lang, "North / East", "উত্তর / পূর্ব দিক", "उत्तर / पूर्व दिशा")
    if b_day:
        for grp, tri in _CHARGING_DIR_GROUPS:
            if b_day in grp:
                charging_dir = t3(lang, *tri)
                break

    # 5. Lucky 4-Digit & 6-Digit Mobile/ATM PIN Suggestions (`03.pdf` pp.169-171)
    lucky_pool = [d for d in (1, 3, 5, 6, 9, 2, 7) if d not in _ENEMY_PIN_TOTALS.get(mulank, set()) and d not in _ENEMY_PIN_TOTALS.get(bhagyank, set())]
    prioritized = [d for d in dob_missing if d not in _ENEMY_PIN_TOTALS.get(mulank, set()) and d not in {4, 8}]
    seed_digits = []
    for d in prioritized + lucky_pool + [1, 3, 5, 6]:
        if d not in seed_digits and d != 0:
            seed_digits.append(d)

    # Find harmonious totals (prefer 1, 3, 5, 6 not in enemy PIN totals)
    allowed_roots = [r for r in (5, 1, 3, 6) if r not in _ENEMY_PIN_TOTALS.get(mulank, set())] or [5]
    lucky_pins: list[dict[str, Any]] = []
    target_root = allowed_roots[0]
    for length in (4, 6):
        base = list((seed_digits * 2)[: length - 1])
        cur_sum = sum(base)
        last_d = next((d for d in seed_digits if ((cur_sum + d - 1) % 9) + 1 in allowed_roots), None)
        if last_d is None:
            needed = (target_root - (cur_sum % 9)) % 9 or 9
            if needed == 4 or needed == 8:
                needed = 5
            last_d = needed
        pin_digits = base + [last_d]
        pin_str = "".join(str(x) for x in pin_digits)
        pin_root = ((sum(pin_digits) - 1) % 9) + 1
        lucky_pins.append({
            "length": length,
            "pin_suggestion": pin_str,
            "root_total": pin_root,
            "missing_dob_included": [d for d in prioritized if d in pin_digits],
            "note": t3(
                lang,
                f"Uses lucky non-inimical digits summing to harmonious root {pin_root}.",
                f"মিত্র ও অনুপস্থিত শুভ অঙ্কের সমন্বয়ে মোট রুট {pin_root}-এ গঠিত।",
                f"मित्र एवं अनुपस्थित शुभ अंकों से निर्मित, कुल योग मूल {pin_root}।",
            ),
        })

    switching_protocol = [
        t3(
            lang,
            "1. Activate Call Forwarding from old number to the new number during transition (03.pdf p.149).",
            "১. নতুন নম্বরে যাওয়ার সময় পুরোনো নম্বর থেকে কল ফরোয়ার্ডিং (Call Forwarding) চালু রাখুন (০৩.পিডিএফ পৃ.১৪৯)।",
            "1. नंबर बदलते समय पुराने से नए नंबर पर कॉल फॉरवर्डिंग चालू रखें (03.pdf पृ.149)।",
        ),
        t3(
            lang,
            "2. Migrate Old WhatsApp -> New WhatsApp & active chats so daily communication shifts cleanly.",
            "২. পুরোনো WhatsApp চ্যাট নতুন নম্বরে স্থানান্তর করুন যাতে প্রতিদিনের যোগাযোগের শক্তি নতুন কম্পনে স্থিত হয়।",
            "2. पुराना WhatsApp नए नंबर पर शिफ्ट करें ताकि दैनिक संवाद की ऊर्जा नए नंबर पर स्थिर हो।",
        ),
        t3(
            lang,
            "3. Update banks, UPI & OTP contacts gradually over 21-43 days before retiring the old SIM.",
            "৩. ২১-৪৩ দিনের মধ্যে ব্যাংক, UPI ও OTP ধাপে ধাপে আপডেট করে পুরোনো সিম বন্ধ করুন যাতে দুই বিপরীত তরঙ্গের সংঘাত না হয়।",
            "3. 21-43 दिनों में बैंक, UPI व OTP अपडेट कर पुराना सिम बंद करें ताकि विपरीत तरंगों का टकराव न हो।",
        ),
    ]

    purpose_pins = [
        {
            "purpose": t3(lang, *item["purpose"]),
            "pins": item["pins"],
            "root": item["root"],
            "friendly_for_mulank": item["root"] not in _ENEMY_PIN_TOTALS.get(mulank, set()),
        }
        for item in PURPOSE_PIN_CATALOG_03
    ]

    dob_unknown_note = (
        t3(
            lang,
            "DOB Unknown Rule (03.pdf p.167): When birth date is unknown, always choose a mobile total reducing to 5 (Mercury — friendly to all 9 planets).",
            "জন্মতারিখ অজানা নিয়ম (০৩.পিডিএফ পৃ.১৬৭): জন্মতারিখ জানা না থাকলে সর্বদা মোট যোগফল ৫ (বুধ — সর্বমিত্র) রাখুন।",
            "अज्ञात जन्म तिथि नियम (03.pdf पृ.167): जन्म तिथि अज्ञात होने पर सदैव मोबाइल कुल योग 5 (बुध — सर्वमित्र) चुनें।",
        )
        if not dob_present
        else None
    )

    return {
        "fourth_aspects": fourth_aspects,
        "missing_dob_compensation": {
            "dob_missing_digits": dob_missing,
            "filled_by_mobile": filled_by_mobile,
            "still_missing": still_missing,
            "summary": comp_summary,
        },
        "charging_direction": charging_dir,
        "lucky_pins": lucky_pins,
        "purpose_pins": purpose_pins,
        "switching_protocol": switching_protocol,
        "dob_unknown_note": dob_unknown_note,
        "last_six_summary": last_six_summary,
        "last_two_digits_alert": last_two_alert,
    }


def audit_mobile_pin(
    *,
    pin: str,
    mulank: int,
    bhagyank: int,
    birth_date_str: str = "",
    lang: str = "bn",
) -> dict[str, Any]:
    """Audits an existing 4-digit or 6-digit Mobile/ATM PIN per `03.pdf` pp. 169-174."""
    lang = get_lang(lang)
    clean_pin = re.sub(r"[^0-9]", "", pin)
    digits = [int(c) for c in clean_pin]
    total = sum(digits)
    root = ((total - 1) % 9) + 1 if total > 0 else 1

    enemy_m = root in _ENEMY_PIN_TOTALS.get(mulank, set())
    enemy_b = root in _ENEMY_PIN_TOTALS.get(bhagyank, set())

    dob_missing: list[int] = []
    if birth_date_str and "-" in birth_date_str:
        dob_present = {int(c) for c in birth_date_str if c.isdigit() and c != "0"} | {mulank, bhagyank}
        dob_missing = [d for d in range(1, 10) if d not in dob_present]

    missing_activated = sorted({d for d in digits if d in dob_missing})
    zero_present = 0 in digits

    if not enemy_m and not enemy_b and not zero_present and len(missing_activated) >= 1:
        status = t3(lang, "Highly Auspicious", "অত্যন্ত শুভ ও উপযোগী", "अत्यंत शुभ व अनुकूल")
        is_auspicious = True
    elif enemy_m or enemy_b:
        status = t3(lang, "Unfavorable Total — Change Recommended", "প্রতিকূল যোগফল — পিন পরিবর্তন শ্রেয়", "प्रतिकूल कुल योग — पिन बदलना उचित")
        is_auspicious = False
    else:
        status = t3(lang, "Acceptable / Balanced", "গ্রহণযোগ্য ও ভারসাম্যপূর্ণ", "स्वीकार्य एवं संतुलित")
        is_auspicious = True

    notes = [
        t3(
            lang,
            f"PIN {clean_pin} totals {total} -> Root {root}. Per 03.pdf pp.172-174, digits 4/8/9/7 are allowed inside PINs and adjacent pairs do not apply.",
            f"পিন {clean_pin}-এর মোট মান {total} → রুট {root}। ০৩.পিডিএফ পৃ.১৭২-১৭৪ মতে পিনের ভেতর ৪/৮/৯/৭ ও জোড়ার নিয়ম প্রযোজ্য নয় — মোট মান ও মিসিং সংখ্যা প্রাধান্য পায়।",
            f"पिन {clean_pin} का कुल योग {total} → मूल {root}। 03.pdf पृ.172-174 अनुसार पिन में 4/8/9/7 मान्य हैं तथा जोड़ों के नियम लागू नहीं होते।",
        ),
        t3(
            lang,
            f"DOB missing digits activated in PIN: {missing_activated or 'None'}.",
            f"জন্ম-গ্রিডের যে অনুপস্থিত অঙ্ক এই পিনে সক্রিয়: {missing_activated or 'একটিও নয়'}।",
            f"इस पिन द्वारा सक्रिय जन्म ग्रिड के लुप्त अंक: {missing_activated or 'कोई नहीं'}।",
        ),
    ]
    if zero_present:
        notes.append(
            t3(
                lang,
                "Avoid digit '0' in PIN where possible (03.pdf p.174 uses digits 1-9).",
                "০৩.পিডিএফ পৃ.১৭৪ অনুযায়ী পিনে ১ থেকে ৯ পর্যন্ত অঙ্ক ব্যবহার করে শূন্য এড়ানো উত্তম।",
                "03.pdf पृ.174 अनुसार पिन में 1-9 अंक ही उपयोग करें, 0 टालें।",
            )
        )

    return {
        "pin": clean_pin,
        "total_sum": total,
        "root_total": root,
        "is_auspicious": is_auspicious,
        "status": status,
        "missing_dob_activated": missing_activated,
        "notes": notes,
    }


# ---------------------------------------------------------------------------
# 2. 4-Component Name Breakdown & Single-Root 1..9 Rules (`Name Numerology/01.pdf`)
# ---------------------------------------------------------------------------

SINGLE_DIGIT_NAME_RULES: dict[int, tuple[str, str, str]] = {
    1: (
        "Root 1 (Sun): Ideal if born on 1, 10, 19, 28 or Destiny 1; brings pioneering authority.",
        "মূল ১ (সূর্য): ১, ১০, ১৯, ২৮ তারিখে জন্ম বা ভাগ্যাঙ্ক ১ হলে পরম শুভ; নেতৃত্ব ও সম্মান দেয়।",
        "मूल 1 (सूर्य): 1, 10, 19, 28 जन्म तिथि या भाग्यांक 1 हो तो श्रेष्ठ; नेतृत्व व प्रतिष्ठा देता है।",
    ),
    2: (
        "Root 2 (Moon): Gentle artistic diplomacy & harmony; shines best with Driver/Destiny 1, 2, 3, or 5.",
        "মূল ২ (চন্দ্র): কোমলতা, কূটনীতি ও সৃজনশীলতা; ১, ২, ৩ বা ৫-এর সাথে দারুণ সামঞ্জস্যপূর্ণ।",
        "मूल 2 (चंद्र): सौम्यता, कूटनीति व कला; मूलांक/भाग्यांक 1, 2, 3 या 5 के साथ अत्यंत शुभ।",
    ),
    3: (
        "Root 3 (Jupiter): Wisdom, teaching, wealth expansion & public respect; guard against over-spending.",
        "মূল ৩ (বৃহস্পতি): প্রজ্ঞা, শিক্ষা, অর্থবৃদ্ধি ও সামাজিক সম্মান প্রদান করে।",
        "मूल 3 (गुरु): ज्ञान, शिक्षा, समृद्धि एवं सामाजिक सम्मान प्रदान करता है।",
    ),
    4: (
        "Root 4 (Rahu): Unconventional breakthroughs & technical mastery, but demands careful compound verification.",
        "মূল ৪ (রাহু): প্রথাবিরোধী সাফল্য ও কারিগরি দক্ষতা, তবে কম্পাউন্ড মান অবশ্যই শুভ হওয়া জরুরি।",
        "मूल 4 (राहु): तकनीकी कौशल व लीक से हटकर सफलता, पर कम्पाउंड अंक का शुभ होना आवश्यक है।",
    ),
    5: (
        "Root 5 (Mercury): Universally agile & commercial — friendly to all 9 planets, ideal for wealth & travel.",
        "মূল ৫ (বুধ): সর্বজনীন ও বাণিজ্যিক শক্তি — কোনো গ্রহের শত্রু নয়, ব্যবসা ও যোগাযোগে শ্রেষ্ঠ।",
        "मूल 5 (बुध): सर्वमान्य व्यापारिक शक्ति — किसी ग्रह का शत्रु नहीं, धन व संवाद हेतु श्रेष्ठ।",
    ),
    6: (
        "Root 6 (Venus): Magnetism, luxury, artistic renown & marital grace.",
        "মূল ৬ (শুক্র): আকর্ষণ শক্তি, বিলাসিতা, শিল্পকলা ও পারিবারিক শান্তি প্রদান করে।",
        "मूल 6 (शुक्र): आकर्षण, वैभव, कला और दांपत्य सुख प्रदान करता है।",
    ),
    7: (
        "Root 7 (Ketu): Spiritual depth, research, healing & intuition; avoid 16 or 43 compounds.",
        "মূল ৭ (কেতু): আধ্যাত্মিক গভীরতা, গবেষণা ও অন্তর্দৃষ্টি; ১৬ বা ৪৩ কম্পাউন্ড এড়িয়ে চলা শ্রেয়।",
        "मूल 7 (केतु): आध्यात्मिक गहराई, शोध व अंतर्ज्ञान; 16 व 43 कम्पाउंड से बचना चाहिए।",
    ),
    8: (
        "Root 8 (Saturn): Karmic endurance & administrative stature, only safe with friendly Driver/Destiny (4, 5, 6, 7).",
        "মূল ৮ (শনি): কর্মঠ ও প্রশাসনিক শক্তি, কেবল ৪, ৫, ৬, ৭ মূলাঙ্ক/ভাগ্যাঙ্কের জন্য নিরাপদ।",
        "मूल 8 (शनि): कर्मठता व प्रशासनिक शक्ति, केवल मूलांक 4, 5, 6, 7 वालों के लिए अनुकूल।",
    ),
    9: (
        "Root 9 (Mars): Courage, leadership & humanitarian victory (best as compound 27, 36, 45, 54, 63; avoid 18).",
        "মূল ৯ (মঙ্গল): সাহস, তেজ ও মানবিক বিজয় (১৮ বাদে ২৭, ৩৬, ৪৫ শুভ)।",
        "मूल 9 (मंगल): साहस, ऊर्जा व मानवीय विजय (18 के अलावा 27, 36, 45 शुभ)।",
    ),
}


def compute_name_components(
    words: list[str],
    chaldean_map: dict[str, int],
    friendship_table: dict[int, dict[str, list[int]]],
    mulank: int,
    bhagyank: int,
    lang: str,
) -> tuple[list[dict[str, Any]], str]:
    """Breaks name into Initials / First / Middle / Last (`Name Numerology/01.pdf` 4-Tier Harmony)."""
    if not words:
        return [], ""

    roles_en = ["First Name", "Middle Name", "Surname / Last Name"]
    roles_bn = ["প্রথম নাম (First)", "মধ্য নাম (Middle)", "পদবি (Surname)"]
    roles_hi = ["प्रथम नाम (First)", "मध्य नाम (Middle)", "उपनाम (Surname)"]

    m_friends = set(friendship_table.get(mulank, {}).get("friends", []))
    m_enemies = set(friendship_table.get(mulank, {}).get("enemies", []))
    b_enemies = set(friendship_table.get(bhagyank, {}).get("enemies", []))

    components: list[dict[str, Any]] = []
    # Initials summary
    initials_str = "".join(w[0] for w in words if w)
    init_val = sum(chaldean_map.get(c, 0) for c in initials_str)
    init_root = ((init_val - 1) % 9) + 1 if init_val > 0 else 0
    if len(words) >= 2 and init_val > 0:
        init_status = (
            t3(lang, "Conflict", "সংঘাত", "संघर्ष")
            if (init_root in m_enemies or init_root in b_enemies)
            else t3(lang, "Aligned", "সামঞ্জস্যপূর্ণ", "अनुकूल")
        )
        components.append({
            "role": t3(lang, "Initials", "আদ্যক্ষরসমূহ (Initials)", "प्रथमाक्षर (Initials)"),
            "text": ".".join(initials_str),
            "compound": init_val,
            "root": init_root,
            "harmony": init_status,
        })

    for idx, w in enumerate(words):
        if len(words) == 1:
            role = t3(lang, roles_en[0], roles_bn[0], roles_hi[0])
        elif len(words) == 2:
            r_idx = 0 if idx == 0 else 2
            role = t3(lang, roles_en[r_idx], roles_bn[r_idx], roles_hi[r_idx])
        else:
            r_idx = 0 if idx == 0 else (2 if idx == len(words) - 1 else 1)
            role = t3(lang, roles_en[r_idx], roles_bn[r_idx], roles_hi[r_idx])

        c_sum = sum(chaldean_map.get(c, 0) for c in w)
        c_root = ((c_sum - 1) % 9) + 1 if c_sum > 0 else 0
        if c_root in m_enemies or c_root in b_enemies:
            h_txt = t3(lang, "Tension", "সংঘাত", "तनाव")
        elif c_root in m_friends:
            h_txt = t3(lang, "Friendly", "মিত্র", "मित्र")
        else:
            h_txt = t3(lang, "Neutral", "সম/নিরপেক্ষ", "सम")
        components.append({
            "role": role,
            "text": w.title(),
            "compound": c_sum,
            "root": c_root,
            "harmony": h_txt,
        })

    # Name 10 + 'D' rule (`name-01.txt` p.2-3), Name 10 component 2/4/8 check, & Name 19 Day/Destiny 1 rule
    full_joined = "".join(words)
    full_sum = sum(chaldean_map.get(c, 0) for c in full_joined)
    full_root = ((full_sum - 1) % 9) + 1 if full_sum > 0 else 0
    eligibility = t3(lang, *SINGLE_DIGIT_NAME_RULES.get(full_root, ("Balanced root vibration.", "সুষম মূল স্পন্দন।", "संतुलित मूल स्पंदन।")))
    if full_sum == 10 and full_joined.startswith("D"):
        eligibility += " · " + t3(
            lang,
            "Caution (01.pdf p.3): Name Number 10 starting with letter 'D' faces avoidable friction.",
            "সতর্কতা (০১.পিডিএফ পৃ.৩): ১০ কম্পাউন্ডের নাম 'D' দিয়ে শুরু হলে অহেতুক বাধা আসতে পারে।",
            "सावधानी (01.pdf पृ.3): 'D' अक्षर से प्रारंभ होने पर अंक 10 में अवरोध संभव।",
        )
    if full_sum == 10:
        afflicted_parts = [c["text"] for c in components[1:] if c.get("root") in (2, 4, 8)]
        if afflicted_parts:
            eligibility += " · " + t3(
                lang,
                f"01.pdf p.2: Name 10 weakened by sub-component(s) in root 2/4/8 ({', '.join(afflicted_parts)}).",
                f"০১.পিডিএফ পৃ.২: নামের অংশ ({', '.join(afflicted_parts)}) ২/৪/৮ মূলে থাকায় ১০ কম্পাউন্ডের বল কিছুটা ক্ষুণ্ণ হয়।",
                f"01.pdf पृ.2: नाम के उप-भाग ({', '.join(afflicted_parts)}) 2/4/8 मूल में होने से अंक 10 कमजोर होता है।",
            )
    if full_sum == 19 and mulank != 1 and bhagyank != 1:
        eligibility += " · " + t3(
            lang,
            "01.pdf p.3: Compound 19 manifests highest grace when Mulank or Bhagyank is 1.",
            "০১.পিডিএফ পৃ.৩: মূলাঙ্ক বা ভাগ্যাঙ্ক ১ হলে ১৯ কম্পাউন্ডের রাজকীয় ফল সর্বাধিক প্রকাশ পায়।",
            "01.pdf पृ.3: मूलांक या भाग्यांक 1 होने पर कम्पाउंड 19 सर्वोत्तम फल देता है।",
        )
    return components, eligibility


# ---------------------------------------------------------------------------
# 3. 4th-Tier Sukshma Dasha (SD) + 3-Tier Synergy Band + Pair 4-Domain (`vedic-numero.txt`)
# ---------------------------------------------------------------------------

_PAIR_FOUR_DOMAIN: dict[tuple[int, int], dict[str, tuple[str, str, str]]] = {
    (1, 6): {
        "title": ("Sun (1) & Venus (6) — Authority vs Luxury", "সূর্য (১) ও শুক্র (৬) — কর্তৃত্ব বনাম বিলাসিতা", "सूर्य (1) व शुक्र (6) — अधिकार बनाम विलासिता"),
        "business": ("Profits in branding, luxury & jewellery; avoid ego clashes in partnerships.", "ব্র্যান্ডিং, লাক্সারি ও গহনা ব্যবসায় লাভ; পার্টনারশিপে আধিপত্য এড়ান।", "ब्रांडिंग, लग्ज़री व ज्वेलरी में लाभ; साझेदारी में अहंकार से बचें।"),
        "relationships": ("Ego friction can strain married life; practice mutual respect.", "অহংকারের কারণে দাম্পত্যে দূরত্ব বা ভুল বোঝাবুঝি হতে পারে।", "अहं के कारण दांपत्य में तनाव या गलतफहमी संभव।"),
        "health": ("Watch eye strain, sugar fluctuations, or skin/BP sensitivity.", "চোখ, ব্লাড সুগার বা রক্তচাপ/ত্বকের প্রতি যত্নশীল হোন।", "आँख, शुगर, त्वचा या रक्तचाप संबंधी सावधानी रखें।"),
        "career": ("Strong role in govt/corporate, requires tact with female colleagues.", "সরকারি বা কর্পোরেট পদে উন্নতি; সহকর্মীদের সাথে কৌশলী আচরণ শুভ।", "सरकारी/कॉर्पोरेट क्षेत्र में पद, महिला सहकर्मियों से तालमेल रखें।"),
    },
    (2, 8): {
        "title": ("Moon (2) & Saturn (8) — Vish Yoga / Patience Test", "চন্দ্র (২) ও শনি (৮) — বিষ যোগ ও ধৈর্যের পরীক্ষা", "चंद्र (2) व शनि (8) — विष योग व धैर्य की परीक्षा"),
        "business": ("Slower cashflow in liquids/transport/trading; avoid reckless credit.", "তরল পদার্থ বা পরিবহন ব্যবসায় মন্থর গতি; ধারবাকি নিয়ন্ত্রণ করুন।", "लिक्विड व ट्रांसपोर्ट व्यापार में धीमापन; उधारी नियंत्रित रखें।"),
        "relationships": ("Guard against emotional isolation or brooding over old grievances.", "মানসিক একাকিত্ব বা পুরোনো ক্ষোভ জমে সম্পর্কে দূরত্ব আসতে দেবেন না।", "अकेलेपन और पुरानी कड़वाहट से संबंधों में दूरी न आने दें।"),
        "health": ("Prioritize restful sleep, calm digestion, and respiratory warmth.", "অনিদ্রা, কফ-সর্দি ও মানসিক অবসাদ থেকে বাঁচতে নিয়মিত বিশ্রাম নিন।", "अनिद्रा, तनाव, कफ व पाचन से बचाव हेतु नियमित विश्राम आवश्यक।"),
        "career": ("Heavy workload with delayed credit; steady persistence wins long term.", "পরিশ্রমের তুলনায় স্বীকৃতিতে বিলম্ব — ধৈর্য রাখলে দীর্ঘমেয়াদে জয়।", "अधिक कार्यभार पर श्रेय में देरी; धैर्य से अंततः सफलता।"),
    },
    (5, 9): {
        "title": ("Mercury (5) & Mars (9) — Swift Execution & Trade", "বুধ (৫) ও মঙ্গল (৯) — দ্রুত সিদ্ধান্ত ও বাণিজ্যিক পরাক্রম", "बुध (5) व मंगल (9) — त्वरित निर्णय व व्यापारिक पराक्रम"),
        "business": ("Peak gains in sales, marketing, real-estate trading & finance.", "সেলস, মার্কেটিং, রিয়েল এস্টেট ও ফিনান্সে রেকর্ড সাফল্য।", "सेल्स, मार्केटिंग, रियल एस्टेट व फाइनेंस में उत्कृष्ट लाभ।"),
        "relationships": ("Speak gently — blunt or hasty remarks can hurt close family.", "তাড়াহুড়োয় রূঢ় কথা বললে প্রিয়জন আঘাত পেতে পারেন; বাণী সংযত রাখুন।", "कठोर या जल्दबाज़ी भरी वाणी से प्रियजनों का दिल न दुखाएं।"),
        "health": ("Manage acidity, heat, skin flare-ups & nervous tension.", "অ্যাসিডিটি, ত্বকের জ্বালা ও স্নায়বিক চাপ নিয়ন্ত্রণে রাখুন।", "एसिडिटी, त्वचा जलन व तंत्रिका तनाव पर नियंत्रण रखें।"),
        "career": ("Strong upward leaps in IT, banking, media & defense consulting.", "আইটি, ব্যাংকিং, মিডিয়া ও কনসাল্টিংয়ে বড় পদোন্নতির সুযোগ।", "आईटी, बैंकिंग, मीडिया व रक्षा परामर्श में बड़ी तरक्की।"),
    },
    (3, 8): {
        "title": ("Jupiter (3) & Saturn (8) — Wisdom, Law & Permanent Rise", "বৃহস্পতি (৩) ও শনি (৮) — ন্যায়, জ্ঞান ও স্থায়ী সাফল্য", "गुरु (3) व शनि (8) — न्याय, ज्ञान व स्थायी सफलता"),
        "business": ("Durable foundations in law, education, construction & logistics.", "আইন, শিক্ষা, নির্মাণ ও লজিস্টিকসে শক্ত ও স্থায়ী ভিত্তি তৈরি হয়।", "कानून, शिक्षा, निर्माण व लॉजिस्टिक्स में स्थायी आधार बनता है।"),
        "relationships": ("Rising maturity, dignity & strong support from family elders.", "সম্পর্কে পরিপক্বতা, সম্মান এবং প্রবীণদের পূর্ণ আশীর্বাদ মেলে।", "संबंधों में परिपक्वता, सम्मान और बड़ों का भरपूर सहयोग।"),
        "health": ("Monitor liver, digestion, weight balance & knee/joint care.", "লিভার, হজম ও হাঁটু-জয়েন্টের যত্ন এবং ওজন নিয়ন্ত্রণ জরুরি।", "लीवर, पाचन, वजन व घुटनों/जोड़ों के स्वास्थ्य का ध्यान रखें।"),
        "career": ("Promotions in judiciary, teaching, research & senior management.", "বিচারব্যবস্থা, অধ্যাপনা, গবেষণা ও উচ্চ ব্যবস্থাপনায় পদোন্নতি।", "न्यायपालिका, शिक्षण, शोध एवं वरिष्ठ प्रबंधन में पदोन्नति।"),
    },
}


def compute_active_dasha_deep_insight(
    *,
    birth_date_str: str,
    mulank: int,
    friendship_table: dict[int, dict[str, list[int]]],
    planet_names_tri: dict[int, tuple[str, str, str]],
    lang: str,
    today_dt: datetime | None = None,
) -> dict[str, Any]:
    """Computes MD -> AD -> PD -> SD (Sukshma Dasha hours), 3-tier synergy band & 4-domain MD-AD pair insight."""
    from app.services.astrology.vedic_numerology import _anniversary

    b_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()
    ref_dt = today_dt or datetime.now()
    ref_date = ref_dt.date()

    # Locate MD
    md_num, md_start_d, elapsed = mulank, b_date, 0
    while True:
        elapsed += md_num
        md_end_d = _anniversary(b_date, elapsed)
        if ref_date < md_end_d:
            break
        md_start_d, md_num = md_end_d, (md_num % 9) + 1

    def _split(start: datetime, end: datetime, first: int, whole_days: bool) -> list[tuple[int, datetime, datetime]]:
        total = end - start
        parts, num, run, cur = [], first, 0, start
        for i in range(9):
            run += num
            if i == 8:
                nxt = end
            elif whole_days:
                nxt = start + timedelta(days=round(total.days * run / 45))
            else:
                nxt = start + total * run / 45
            parts.append((num, cur, nxt))
            cur, num = nxt, (num % 9) + 1
        return parts

    md_s = datetime(md_start_d.year, md_start_d.month, md_start_d.day)
    md_e = datetime(md_end_d.year, md_end_d.month, md_end_d.day)
    ads = _split(md_s, md_e, md_num, whole_days=True)
    ad_num, ad_s, ad_e = next((p for p in ads if p[1] <= ref_dt < p[2]), ads[0])
    pds = _split(ad_s, ad_e, ad_num, whole_days=False)
    pd_num, pd_s, pd_e = next((p for p in pds if p[1] <= ref_dt < p[2]), pds[0])
    sds = _split(pd_s, pd_e, pd_num, whole_days=False)
    sd_num, sd_s, sd_e = next((p for p in sds if p[1] <= ref_dt < p[2]), sds[0])
    sd_hours = round((sd_e - sd_s).total_seconds() / 3600.0, 2)

    def _rel(a: int, b: int) -> str:
        if a == b or b in friendship_table.get(a, {}).get("friends", []):
            return "friend"
        if b in friendship_table.get(a, {}).get("enemies", []):
            return "enemy"
        return "neutral"

    r_md_ad = _rel(md_num, ad_num)
    r_md_sd = _rel(md_num, sd_num)
    if r_md_ad == "friend" and r_md_sd == "friend":
        band_pct, band_lbl = 100, t3(
            lang,
            "Great Synergy (~100% Unobstructed Flow: Friend + Friend + Friend)",
            "উত্তম সমন্বয় (~১০০% নির্বিঘ্ন সাফল্য: মিত্র + মিত্র + মিত্র)",
            "उत्तम समन्वय (~100% निर्बाध सफलता: मित्र + मित्र + मित्र)",
        )
    elif r_md_ad == "neutral" and r_md_sd != "enemy":
        band_pct, band_lbl = 75, t3(
            lang,
            "Good Synergy (70–80% Steady Results: Friend + Neutral)",
            "শুভ সমন্বয় (৭০–৮০% ধারাবাহিক ফল: মিত্র + সম)",
            "अच्छा समन्वय (70–80% क्रमिक परिणाम: मित्र + सम)",
        )
    elif r_md_ad == "enemy" and r_md_sd == "friend":
        band_pct, band_lbl = 55, t3(
            lang,
            "Fluctuating Synergy (~50–55%: AD creates friction, relief arrives inside friendly SD windows)",
            "মিশ্র সমন্বয় (~৫০–৫৫%: অন্তর্দশায় চাপ থাকলেও শুভ সূক্ষ্মদশা ঘণ্টায় স্বস্তি মিলবে)",
            "मिश्रित समन्वय (~50–55%: अंतर्दशा में दबाव, पर मित्र सूक्ष्मदशा में राहत मिलेगी)",
        )
    else:
        band_pct, band_lbl = 45, t3(
            lang,
            "Cautious Synergy (~45%: Practice patience & targeted planetary remedies)",
            "সতর্ক সময় (~৪৫%: ধৈর্য ও সংশ্লিষ্ট গ্রহের প্রতিকার পালন জরুরি)",
            "सावधानी काल (~45%: धैर्य रखें एवं संबंधित ग्रह के उपाय अपनाएं)",
        )

    pair_key = (min(md_num, ad_num), max(md_num, ad_num))
    p_info = _PAIR_FOUR_DOMAIN.get(pair_key)
    md_p = t3(lang, *planet_names_tri[md_num])
    ad_p = t3(lang, *planet_names_tri[ad_num])
    if p_info:
        four_domains = {
            "pair_title": t3(lang, *p_info["title"]),
            "business": t3(lang, *p_info["business"]),
            "relationships": t3(lang, *p_info["relationships"]),
            "health": t3(lang, *p_info["health"]),
            "career": t3(lang, *p_info["career"]),
        }
    else:
        friendly_note = r_md_ad == "friend"
        four_domains = {
            "pair_title": f"{md_p} ({md_num}) & {ad_p} ({ad_num})",
            "business": t3(
                lang,
                f"{md_p} + {ad_p} favors planned execution in aligned ventures." if friendly_note else f"Keep liquidity cautious during {md_p}–{ad_p} transition.",
                f"{md_p} ও {ad_p}-এর যুক্ত প্রভাব পরিকল্পিত ব্যবসায় অনুকূল গতি দেয়।" if friendly_note else f"{md_p}–{ad_p} দশায় আর্থিক বিনিয়োগে সতর্কতা জরুরি।",
                f"{md_p} व {ad_p} की युति सुनियोजित व्यवसाय में सहायक है।" if friendly_note else f"{md_p}–{ad_p} दशा में वित्तीय निवेश में सावधानी रखें।",
            ),
            "relationships": t3(
                lang,
                "Balanced family dialogue nurtures trust." if friendly_note else "Avoid impulsive debates; listen empathetically to partners.",
                "পারিবারিক সংলাপ ও পারস্পরিক শ্রদ্ধা সম্পর্ককে দৃঢ় করে।" if friendly_note else "তর্কের বদলে শান্তভাবে সঙ্গীর কথা শুনুন।",
                "पारिवारिक संवाद से विश्वास बढ़ता है।" if friendly_note else "वाद-विवाद से बचें और धैर्य से सुनें।",
            ),
            "health": t3(
                lang,
                "Maintain steady routine & hydration aligned with your active Mahadasha lord.",
                "চলমান মহাদশা অধিপতির উপযোগী নিয়মিত রুটিন ও আহার বজায় রাখুন।",
                "सक्रिय महादशा स्वामी के अनुसार नियमित दिनचर्या बनाए रखें।",
            ),
            "career": t3(
                lang,
                f"{'Strong upward momentum' if friendly_note else 'Disciplined steady effort needed'} under {md_p} MD / {ad_p} AD.",
                f"{md_p} মহাদশা ও {ad_p} অন্তর্দশায় {'চমৎকার অগ্রগতি' if friendly_note else 'নিষ্ঠাবান পরিশ্রম প্রয়োজন'}।",
                f"{md_p} महादशा व {ad_p} अंतर्दशा में {'प्रबल उन्नति' if friendly_note else 'निष्ठापूर्ण परिश्रम आवश्यक'}।",
            ),
        }

    rel_badge = {
        "friend": t3(lang, "Friend", "মিত্র", "मित्र"),
        "neutral": t3(lang, "Neutral", "সম", "सम"),
        "enemy": t3(lang, "Enemy", "শত্রু", "शत्रु"),
    }
    sd_schedule = [
        {
            "number": n_sd,
            "planet": t3(lang, *planet_names_tri[n_sd]),
            "start_datetime": s_sd.strftime("%Y-%m-%d %H:%M"),
            "end_datetime": e_sd.strftime("%Y-%m-%d %H:%M"),
            "duration_hours": round((e_sd - s_sd).total_seconds() / 3600.0, 2),
            "relation": rel_badge[_rel(md_num, n_sd)],
            "is_current": n_sd == sd_num and s_sd == sd_s,
        }
        for n_sd, s_sd, e_sd in sds
    ]

    sd_p = t3(lang, *planet_names_tri[sd_num])
    return {
        "sd": {
            "level": "SD (Sukshma Dasha)",
            "number": sd_num,
            "planet": sd_p,
            "start_datetime": sd_s.strftime("%Y-%m-%d %H:%M"),
            "end_datetime": sd_e.strftime("%Y-%m-%d %H:%M"),
            "duration_hours": sd_hours,
        },
        "sd_schedule": sd_schedule,
        "synergy_band_pct": band_pct,
        "synergy_band_label": band_lbl,
        "four_domains": four_domains,
    }


# ---------------------------------------------------------------------------
# 4. Partner / Couple Compatibility Numerology ("Synastry")
# ---------------------------------------------------------------------------

def evaluate_couple_numerology(
    *,
    p1_name: str,
    p1_dob: str,
    p2_name: str,
    p2_dob: str,
    friendship_table: dict[int, dict[str, list[int]]],
    planet_names_tri: dict[int, tuple[str, str, str]],
    chaldean_map: dict[str, int],
    lang: str = "bn",
    profession: str | None = None,
) -> dict[str, Any]:
    """Evaluates 9x9 Driver/Destiny friendship + Mutual Vedic Grid Missing-Number Fulfillment."""
    lang = get_lang(lang)

    def _parse(name: str, dob: str) -> dict[str, Any]:
        from app.services.astrology.numerology_engine import _indic_to_latin_phonetic

        y, m, d = [int(x) for x in dob.split("-")]
        mul = ((d - 1) % 9) + 1
        all_d = [int(c) for c in dob if c.isdigit() and c != "0"]
        bha = ((sum(all_d) - 1) % 9) + 1 if all_d else mul
        grid_digits = set(all_d) | {mul, bha}
        clean_n = re.sub(r"[^A-Za-z]", "", name).upper() or _indic_to_latin_phonetic(name)
        n_comp = sum(chaldean_map.get(c, 0) for c in clean_n)
        n_root = ((n_comp - 1) % 9) + 1 if n_comp > 0 else 1
        return {"name": name, "dob": dob, "mulank": mul, "bhagyank": bha, "name_root": n_root, "grid_digits": grid_digits}

    a = _parse(p1_name, p1_dob)
    b = _parse(p2_name, p2_dob)

    def _rel(x: int, y: int) -> str:
        if x == y or y in friendship_table.get(x, {}).get("friends", []):
            return "friend"
        if y in friendship_table.get(x, {}).get("enemies", []):
            return "enemy"
        return "neutral"

    m_rel = _rel(a["mulank"], b["mulank"])
    d_rel = _rel(a["bhagyank"], b["bhagyank"])
    n_rel = _rel(a["name_root"], b["name_root"])

    score = 62
    score += 18 if m_rel == "friend" else (-22 if m_rel == "enemy" else 5)
    score += 12 if d_rel == "friend" else (-14 if d_rel == "enemy" else 4)
    score += 6 if n_rel == "friend" else (-6 if n_rel == "enemy" else 2)

    a_missing = [x for x in range(1, 10) if x not in a["grid_digits"]]
    b_missing = [x for x in range(1, 10) if x not in b["grid_digits"]]
    b_fills_a = [x for x in a_missing if x in b["grid_digits"]]
    a_fills_b = [x for x in b_missing if x in a["grid_digits"]]
    score += min(10, len(b_fills_a) * 2 + len(a_fills_b) * 2)
    score = max(15, min(99, score))

    verdict = (
        t3(lang, "Harmonious & Complementary Bond", "অত্যন্ত সামঞ্জস্যপূর্ণ ও পরিপূরক জুটি", "अत्यंत सामंजस्यपूर्ण एवं पूरक जोड़ी")
        if score >= 75
        else t3(lang, "Challenging Friction — Conscious Balance Needed", "সংঘাতপূর্ণ মিলন — সচেতন ভারসাম্য প্রয়োজন", "तनावपूर्ण मिलान — सचेत संतुलन आवश्यक")
        if score < 50
        else t3(lang, "Balanced Compatibility with Mutual Growth", "ভারসাম্যপূর্ণ সামঞ্জস্য ও পারস্পরিক উন্নতি", "संतुलित अनुकूलता व पारस्परिक विकास")
    )

    rel_labels = {
        "friend": t3(lang, "Friendly (Mitra)", "মিত্র সম্পর্ক", "मित्र"),
        "neutral": t3(lang, "Neutral (Sama)", "সম সম্পর্ক", "सम"),
        "enemy": t3(lang, "Inimical (Shatru)", "শত্রু সম্পর্ক", "शत्रु"),
    }

    profession_note: str | None = None
    if profession and profession.strip():
        p_spec = PROFESSION_COMBINATIONS_03.get(profession.lower().strip())
        if p_spec:
            p_label = t3(lang, *p_spec["label"])
            req_d = set(p_spec["digits"])
            combined_d = set(a["grid_digits"]) | set(b["grid_digits"])
            matched = sorted(req_d & combined_d)
            if len(matched) >= 2:
                profession_note = t3(
                    lang,
                    f"Profession Alignment ({p_label}): Couple's combined chart activates key digits {matched} — supportive partnership for joint ventures.",
                    f"পেশাগত সামঞ্জস্য ({p_label}): যুগল চার্টে সহায়ক অঙ্ক {matched} সক্রিয় রয়েছে — যৌথ কাজে অনুকূল।",
                    f"व्यवसाय तालमेल ({p_label}): दोनों की कुंडली में सहायक अंक {matched} सक्रिय हैं — संयुक्त कार्य हेतु अनुकूल।",
                )
            else:
                profession_note = t3(
                    lang,
                    f"Profession Alignment ({p_label}): Target digits {sorted(req_d)} need boosting via harmonized name/mobile vibrations.",
                    f"পেশাগত সামঞ্জস্য ({p_label}): অনুকূল অঙ্ক {sorted(req_d)} শক্তিশালী করতে নাম বা মোবাইলে সামঞ্জস্য আনুন।",
                    f"व्यवसाय तालमेल ({p_label}): शुभ अंक {sorted(req_d)} को मजबूत करने हेतु नाम या मोबाइल में सुधार करें।",
                )

    return {
        "partner_a": {
            "name": a["name"],
            "mulank": a["mulank"],
            "bhagyank": a["bhagyank"],
            "planet": t3(lang, *planet_names_tri[a["mulank"]]),
            "missing_digits": a_missing,
        },
        "partner_b": {
            "name": b["name"],
            "mulank": b["mulank"],
            "bhagyank": b["bhagyank"],
            "planet": t3(lang, *planet_names_tri[b["mulank"]]),
            "missing_digits": b_missing,
        },
        "compatibility_score": score,
        "verdict": verdict,
        "mulank_relation": rel_labels[m_rel],
        "bhagyank_relation": rel_labels[d_rel],
        "name_relation": rel_labels[n_rel],
        "partner_b_fills_a_missing": b_fills_a,
        "partner_a_fills_b_missing": a_fills_b,
        "profession_note": profession_note,
        "summary": t3(
            lang,
            f"{a['name']} (M:{a['mulank']}/D:{a['bhagyank']}) & {b['name']} (M:{b['mulank']}/D:{b['bhagyank']}) score {score}/100. Partner B brings missing digits {b_fills_a or ['—']} and Partner A brings {a_fills_b or ['—']}.",
            f"{a['name']} (মূলাঙ্ক {a['mulank']}/ভাগ্যাঙ্ক {a['bhagyank']}) ও {b['name']} (মূলাঙ্ক {b['mulank']}/ভাগ্যাঙ্ক {b['bhagyank']})-এর স্কোর {score}/১০০। পারস্পরিক গ্রিডে {b['name']} পূরণ করেন {b_fills_a or ['—']} এবং {a['name']} পূরণ করেন {a_fills_b or ['—']}।",
            f"{a['name']} (मूलांक {a['mulank']}/भाग्यांक {a['bhagyank']}) व {b['name']} (मूलांक {b['mulank']}/भाग्यांक {b['bhagyank']}) का स्कोर {score}/100 है।",
        ),
    }
