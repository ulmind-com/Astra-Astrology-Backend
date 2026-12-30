"""Advanced Nakshatra intelligence built from client resources & existing repo engines.

Reuses:
  - `kundli_matching_service` (Authentic Ashtakoota, Rajju, Yoni, Vedha, Graha Maitri)
  - `vedic_advanced_charts.calculate_kalachakra_dasha` (108-Pada Deha/Jeeva & full timeline)
  - `vedic_advanced_charts.calculate_ashtottari_dasha` (28-Nakshatra 108y w/ Abhijit timeline)
  - `daily_horoscope._calculate_panchak` (5-type Vedic Panchak engine)
  - `face_reading_kundli.KALPURUSH_FACE_NAKSHATRAS` (Facial Prana Bindu alignment)
  - `name_vibration_i18n.LETTER_CANON_I18N` & `numerology_engine.evaluate_sound_vibrations`
  - `client_nakshatra_rules.evaluate_techniques` (Ascendant & all planet star insights)
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Literal

from app.services.astrology import client_nakshatra_rules
from app.services.astrology.daily_horoscope import _calculate_panchak
from app.services.astrology.kundli_matching_service import (
    NAKSHATRAS as MATCH_NAKSHATRAS,
    VEDHA_PAIRS,
    ashtakoot_points,
    moon_rashi,
)
from app.services.astrology.moon_times import (
    PANCHAK_START,
    in_panchak,
    iso_utc,
    moon_longitude,
    moon_reaches,
    panchak_begins,
    utc_of,
)
from app.services.astrology.name_vibration_i18n import LETTER_CANON_I18N
from app.services.astrology.nakshatra_rules import (
    NAKSHATRAS_MASTER,
    TARA_NAMES,
)
from app.services.astrology.numerology_engine import evaluate_sound_vibrations
from app.services.astrology.rashi_rules import RASHIS_DATA
from app.services.astrology.vedic_advanced_charts import (
    calculate_ashtottari_dasha,
    calculate_kalachakra_dasha,
)
from app.services.face_reading_kundli import KALPURUSH_FACE_NAKSHATRAS

Lang = Literal["en", "bn", "hi"]

_WEEKDAY_NAMES: list[tuple[str, str, str]] = [
    ("Sunday", "রবিবার", "रविवार"),
    ("Monday", "সোমবার", "सोमवार"),
    ("Tuesday", "মঙ্গলবার", "मंगलवार"),
    ("Wednesday", "বুধবার", "बुधवार"),
    ("Thursday", "বৃহস্পতিবার", "गुरुवार"),
    ("Friday", "শুক্রবার", "शुक्रवार"),
    ("Saturday", "শনিবার", "शनिवार"),
]

_PLANET_TRI: dict[str, tuple[str, str, str]] = {
    "Sun": ("Sun", "রবি / সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "गुरु / बृहस्पति"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
}

_PROHIBITED_BY_PANCHAK_TYPE: dict[str, dict[str, str]] = {
    "Rog Panchak": {
        "en": "Avoid starting new medical treatments or intense physical exertion.",
        "bn": "নতুন চিকিৎসা শুরু বা অতিরিক্ত শারীরিক পরিশ্রম এড়িয়ে চলুন; সূর্যকে অর্ঘ্য দিন।",
        "hi": "नए उपचार व अत्यधिक शारीरिक श्रम से बचें; सूर्य को अर्घ्य दें।",
    },
    "Raj Panchak": {
        "en": "Royal & auspicious for government work, property deals, and official ceremonies.",
        "bn": "সরকারি কাজ, সম্পত্তি ক্রয় ও শুভ অনুষ্ঠানের জন্য পরম অনুকূল (বড় কোনো নিষেধ নেই)।",
        "hi": "राजकीय कार्य, संपत्ति क्रय और शुभ उपक्रमों के लिए अत्यंत शुभ (कोई बड़ा निषेध नहीं)।",
    },
    "Agni Panchak": {
        "en": "Strictly avoid electrical installations, furnace/fire rituals, metal tool handling, or heated disputes.",
        "bn": "বিদ্যুৎ/যন্ত্রপাতির কাজ, আগুন সংক্রান্ত ঝুঁকি ও তর্ক-বিবাদ কঠোরভাবে বর্জন করুন।",
        "hi": "बिजली उपकरण, अग्नि कार्य, धारदार औजार व वाद-विवाद से सख्ती से बचें।",
    },
    "Laghu Panchak": {
        "en": "Mild Panchak — avoid heavy financial speculation and unnecessary southern travel.",
        "bn": "মৃদু পঞ্চক — বড় আর্থিক ঝুঁকি ও দক্ষিণ দিকের অপ্রয়োজনীয় যাত্রা এড়িয়ে চলুন।",
        "hi": "लघु पंचक — बड़े आर्थिक जोखिम और दक्षिण दिशा की अनावश्यक यात्रा टालें।",
    },
    "Chor Panchak": {
        "en": "Avoid traveling South, unsecured cash deals, or leaving valuables unattended.",
        "bn": "দক্ষিণ যাত্রা, অনিরাপদ নগদ লেনদেন এবং মূল্যবান সামগ্রী অসাবধানে রাখা বর্জন করুন।",
        "hi": "दक्षिण दिशा की यात्रा, असुरक्षित धन लेन-देन व कीमती वस्तुओं की लापरवाही से बचें।",
    },
    "Mrityu Panchak": {
        "en": "Strictly avoid roof casting (chad dhalai), traveling South, cot/bed making, and high-risk tasks.",
        "bn": "ছাদ ঢালাই, দক্ষিণ যাত্রা, কাঠের খাট/পালঙ্ক তৈরি ও ঝুঁকিপূর্ণ কাজ কঠোরভাবে নিষিদ্ধ।",
        "hi": "छत ढलाई, दक्षिण यात्रा, चारपाई निर्माण और जोखिम भरे कार्य सख्ती से वर्जित हैं।",
    },
}

# Classical 27-Nakshatra Kalapurusha Body Part & Medical Seat Mapping (Samudrik + Kaal Purusha + Appendix)
_KALAPURUSHA_BODY_MAP: list[dict[str, str]] = [
    {"part_en": "Crown of Head & Upper Knees", "part_bn": "মাথা / মস্তক ও হাঁটুর উপরিভাগ", "part_hi": "सिर का ऊपरी भाग व घुटने",
     "care_en": "Protect from migraines, headaches, sudden head injuries, and vata fatigue; regular scalp oil massage balances prana.",
     "care_bn": "মাথাব্যথা, মাইগ্রেন, চোট-আঘাত ও বায়ুজনিত ক্লান্তি থেকে সাবধান থাকুন; নিয়মিত মস্তকে তেল মর্দন অত্যন্ত শুভ।",
     "care_hi": "सिरदर्द, माइग्रेन व आकस्मिक चोट से बचाव रखें; सिर पर नियमित तेल मालिश प्राणशक्ति संतुलित करती है।"},
    {"part_en": "Forehead, Eyes & Lower Foot / Ankles", "part_bn": "কপাল, চোখ ও পায়ের নিম্নাংশ / গোড়ালি", "part_hi": "माथा, आंखें व निचला पैर / टखना",
     "care_en": "Avoid prolonged screen strain; watch ankle sprains and pelvic sensitivity.",
     "care_bn": "চোখ ও কপালের চাপ কমান এবং পায়ের গোড়ালি মচকানো বা সংবেদনশীলতার বিষয়ে সচেতন থাকুন।",
     "care_hi": "आंखों व माथे का तनाव कम रखें और टखने की मोच या संवेदनशीलता से सतर्क रहें।"},
    {"part_en": "Eyebrows, Head & Pelvis / Digestive Fire", "part_bn": "ভ্রু, মস্তিষ্ক ও পরিপাক অগ্নি (পিত্ত)", "part_hi": "भौहें, मस्तक व जठराग्नि (पित्त)",
     "care_en": "Guard against excess pitta heat, acidity, eye inflammation, and sharp objects or burns.",
     "care_bn": "অতিরিক্ত পিত্ত-তাপ, অ্যাসিডিটি, চোখের প্রদাহ এবং আগুন বা ধারালো বস্তু থেকে সতর্ক থাকুন।",
     "care_hi": "अत्यधिक पित्त, एसिडिटी, नेत्र जलन और अग्नि या धारदार वस्तुओं से सावधान रहें।"},
    {"part_en": "Eyes, Calves & Shins", "part_bn": "চোখ ও পায়ের নলা (জঙ্ঘা)", "part_hi": "आंखें व पिंडलियां",
     "care_en": "Watch throat mucus, neck stiffness, blood pressure balance, and fluid retention.",
     "care_bn": "গলায় কফ জমা, ঘাড় শক্ত হওয়া ও রক্তচাপ-জল ভারসাম্যের দিকে নজর রাখুন।",
     "care_hi": "गले में कफ, गर्दन की जकड़न व रक्तचाप संतुलन का ध्यान रखें।"},
    {"part_en": "Nose, Eyebrows & Vocal Chords", "part_bn": "নাক, ভ্রু ও কণ্ঠনালী", "part_hi": "नाक, भौहें व स्वरयंत्र",
     "care_en": "Prone to sinus sensitivity, nasal allergies, and throat dryness; pranayama strengthens respiratory resistance.",
     "care_bn": "সাইনাস, নাসিকার অ্যালার্জি ও গলার সংবেদনশীলতা হতে পারে; নিয়মিত প্রাণায়াম শ্বাসযন্ত্র সবল রাখে।",
     "care_hi": "साइनस, नाक की एलर्जी और गले की संवेदनशीलता से बचें; प्राणायाम श्वसन तंत्र को बल देता है।"},
    {"part_en": "Ears, Forehead & Back of Eyes", "part_bn": "কান ও চক্ষু-পশ্চাৎ স্নায়ু", "part_hi": "कान व नेत्रों के पीछे की नसें",
     "care_en": "Avoid emotional exhaustion, ear-sinus congestion, and erratic sleep cycles; practice grounding breathwork.",
     "care_bn": "মানসিক অবসাদ, কানের সংক্রমণ ও অনিয়মিত ঘুম এড়িয়ে চলুন; গভীর শ্বাস-প্রশ্বাস অনুশীলন করুন।",
     "care_hi": "मानसिक थकान, कान व साइनस संक्रमण और अनियमित नींद से बचें; प्राणायाम करें।"},
    {"part_en": "Cheeks, Nose Tip, Fingers & Chest", "part_bn": "গাল, নাসিকাগ্র, আঙুল ও বক্ষস্থল", "part_hi": "गाल, नाक का सिरा, अंगुलियां व वक्ष",
     "care_en": "Nourish lungs, liver wellness, and finger dexterity; balanced warm satvik meals keep kapha harmony.",
     "care_bn": "ফুসফুস, লিভার ও আঙুলের কর্মক্ষমতার যত্ন নিন; সুষম সাত্ত্বিক আহার কফ-দোষ শান্ত রাখে।",
     "care_hi": "फेफड़ों, यकृत व अंगुलियों की देखभाल करें; संतुलित सात्विक भोजन कफ को शांत रखता है।"},
    {"part_en": "Lips, Philtrum, Mouth & Thorax", "part_bn": "ঠোঁট, মুখগহ্বর ও বক্ষ", "part_hi": "होंठ, मुख व छाती",
     "care_en": "Care for bronchial sensitivity, hydration of lips/skin, and emotional chest tightness.",
     "care_bn": "শ্বাসনালী, ঠোঁট-ত্বকের আর্দ্রতা ও বক্ষস্থলের যত্ন নিন।",
     "care_hi": "श्वसन तंत्र, होंठों-त्वचा की नमी व हृदय-वक्ष क्षेत्र की देखभाल करें।"},
    {"part_en": "Chin, Nails, Joints & Lower Spine", "part_bn": "চিবুক, নখ ও সন্ধিস্থল", "part_hi": "ठुड्डी, नाखून व जोड़",
     "care_en": "Sensitive to toxic foods, allergies, nerve tension, and joint stiffness; keep diet clean and light.",
     "care_bn": "খাবারে অ্যালার্জি, স্নায়বিক চাপ ও গাঁটের ব্যথা থেকে দূরে থাকুন; পরিষ্কার সতেজ খাদ্য গ্রহণ করুন।",
     "care_hi": "भोजन की एलर्जी, नसों के तनाव और जोड़ों के दर्द से सावधान रहें; शुद्ध आहार लें।"},
    {"part_en": "Neck, Nose & Spine", "part_bn": "ঘাড় ও মেরুদণ্ড", "part_hi": "गर्दन व मेरुदंड (रीढ़)",
     "care_en": "Maintain upright posture to avoid cervical strain, heart palpitations, and spine tightness.",
     "care_bn": "সোজা ভঙ্গিতে বসে ঘাড় ও মেরুদণ্ডের টান এড়িয়ে চলুন এবং হৃদযন্ত্রের নিয়মিত যত্ন নিন।",
     "care_hi": "सीधी मुद्रा में बैठें ताकि गर्दन व रीढ़ में खिंचाव न हो; हृदय की नियमित देखभाल करें।"},
    {"part_en": "Right Hand, Forearm & Lips", "part_bn": "ডান হাত, বাহু ও ওষ্ঠাধর", "part_hi": "दायां हाथ, भुजा व होंठ",
     "care_en": "Avoid excessive cardiac stress, wrist fatigue, and over-indulgence in sweets/stimulants.",
     "care_bn": "হৃদযন্ত্রের ওপর অতিরিক্ত চাপ ও কব্জির ক্লান্তি এড়ান; মিষ্টি ও উত্তেজক খাদ্য পরিমিত নিন।",
     "care_hi": "हृदय पर अतिरिक्त दबाव, कलाई की थकान व अधिक मीठे से बचें।"},
    {"part_en": "Left Hand, Digestive Tract & Intestines", "part_bn": "বাঁ হাত, পাকস্থলী ও অন্ত্র", "part_hi": "बायां हाथ, पाचन तंत्र व आंतें",
     "care_en": "Guard lower abdomen, bowel regularity, and left-arm tendon strain.",
     "care_bn": "পেট ও অন্ত্রের সুস্থতা এবং বাঁ হাতের পেশীর যত্ন নিন।",
     "care_hi": "पेट, आंतों के स्वास्थ्य व बाएं हाथ की मांसपेशियों की देखभाल करें।"},
    {"part_en": "Palms, Hands & Fingers", "part_bn": "হাতের তালু, করতল ও আঙুল", "part_hi": "हथेली, हाथ व अंगुलियां",
     "care_en": "Watch nervous tremor, hand/wrist repetitive strain, and skin irritation.",
     "care_bn": "স্নায়বিক অস্থিরতা, হাত-কব্জির একটানা পরিশ্রম ও ত্বকের অ্যালার্জি থেকে সতর্ক থাকুন।",
     "care_hi": "हाथों व कलाई की थकान, नसों की कमजोरी और त्वचा की एलर्जी से सावधान रहें।"},
    {"part_en": "Forehead, Kidneys & Lower Abdomen", "part_bn": "কপাল, বৃক্ক (কিডনি) ও তলপেট", "part_hi": "मस्तक, गुर्दे व निचला पेट",
     "care_en": "Stay well hydrated for kidney wellness; avoid ulcer-inducing spicy foods and fever spikes.",
     "care_bn": "কিডনি সুস্থ রাখতে পর্যাপ্ত জল পান করুন এবং অতিরিক্ত মশলাদার খাদ্য এড়িয়ে চলুন।",
     "care_hi": "गुर्दों के स्वास्थ्य हेतु पर्याप्त जल पिएं और अत्यधिक मसालेदार भोजन से बचें।"},
    {"part_en": "Chest Heart, Skin & Respiratory Prana", "part_bn": "হৃৎপিণ্ড, ত্বক ও শ্বাসপ্রশ্বাস (প্রাণবায়ু)", "part_hi": "हृदय, त्वचा व प्राणवायु (श्वसन)",
     "care_en": "Daily Pranayama (deep breathing) is the prime Swati remedy for lung, skin, and digestive equilibrium.",
     "care_bn": "নিয়মিত প্রাণায়াম স্বাতী নক্ষত্রের শ্রেষ্ঠ প্রতিকার — এটি ফুসফুস, ত্বক ও শ্বাসপ্রশ্বাস সুস্থ রাখে।",
     "care_hi": "नियमित प्राणायाम स्वाति नक्षत्र का सर्वोत्तम उपाय है — यह फेफड़ों व त्वचा को स्वस्थ रखता है।"},
    {"part_en": "Lower Belly, Breasts & Upper Arms", "part_bn": "নাভির নিম্নভাগ, বক্ষ ও বাহুমূল", "part_hi": "नाभि का निचला भाग, वक्ष व बांहें",
     "care_en": "Care for pelvic/reproductive health, adrenal exhaustion, and suppressed anger.",
     "care_bn": "তলপেট, হরমোন ভারসাম্য ও চাপা মানসিক উত্তেজনা নিয়ন্ত্রণে রাখুন।",
     "care_hi": "निचले पेट, हार्मोन संतुलन व दबाए गए क्रोध को शांत रखें।"},
    {"part_en": "Heart, Chest, Stomach & Bowels", "part_bn": "হৃৎপিণ্ড, উদর ও পরিপাক অঙ্গ", "part_hi": "हृदय, उदर व पाचन अंग",
     "care_en": "Maintain emotional calm to prevent gastric acidity, palpitations, and irregular appetite.",
     "care_bn": "মানসিক শান্তি বজায় রাখলে অম্লতা, বুক ধড়ফড় ও পরিপাক গোলযোগ দূর থাকে।",
     "care_hi": "मानसिक शांति बनाए रखने से एसिडिटी, घबराहट व पाचन गड़बड़ी दूर रहती है।"},
    {"part_en": "Neck, Reproductive Region & Middle Finger", "part_bn": "ঘাড়, প্রজনন অঙ্গ ও মধ্যমা আঙুল", "part_hi": "गर्दन, प्रजनन अंग व मध्यमा अंगुली",
     "care_en": "Be mindful of muscular sprains, reproductive checkups, and injuries to middle finger/hands.",
     "care_bn": "পেশীর টান, মধ্যমা আঙুলে চোট এবং প্রজনন স্বাস্থ্যের নিয়মিত যত্ন নিন।",
     "care_hi": "मांसपेशियों में खिंचाव, मध्यमा अंगुली की चोट व प्रजनन स्वास्थ्य पर ध्यान दें।"},
    {"part_en": "Feet, Hips & Sciatic Nerves", "part_bn": "পায়ের পাতা, নিতম্ব ও সায়াটিক স্নায়ু", "part_hi": "पैर, कूल्हे व साइटिका नस",
     "care_en": "Prevent lower-back pain, sciatica, numbness in thighs/feet, and damp cold exposure.",
     "care_bn": "কোমরের নিচের ব্যথা, সায়াটিকা ও পায়ের অবশ ভাব এড়াতে ঠান্ডা-স্যাঁতসেঁতে পরিবেশ এড়িয়ে চলুন।",
     "care_hi": "कमर के निचले हिस्से में दर्द, साइटिका व पैरों में सुन्नपन से बचाव रखें।"},
    {"part_en": "Thighs, Pelvic Joints & Circulation", "part_bn": "উরু, শ্রোণী ও রক্তসঞ্চালন", "part_hi": "जंघा, श्रोणि व रक्तसंचार",
     "care_en": "Care for sciatic flexibility, fluid retention in thighs/hips, and restful hydration.",
     "care_bn": "উরু ও কোমরের নমনীয়তা বজায় রাখুন এবং শরীরে জল জমার প্রবণতা রোধ করুন।",
     "care_hi": "जंघाओं की लचक बनाए रखें और शरीर में जल संचय न होने दें।"},
    {"part_en": "Thighs, Knees & Bone Density", "part_bn": "উরু, হাঁটু ও অস্থিমজ্জা", "part_hi": "जंघा, घुटने व अस्थियां",
     "care_en": "Prioritize calcium/vitamin-D, knee alignment, and gentle bone-strengthening walks.",
     "care_bn": "হাড় ও হাঁটুর শক্তি বাড়াতে ক্যালসিয়াম, রোদ ও নিয়মিত হাঁটার অভ্যাস রাখুন।",
     "care_hi": "हड्डियों व घुटनों की मजबूती के लिए धूप, कैल्शियम व नियमित सैर अपनाएं।"},
    {"part_en": "Ears, Gait & Knees / Ankles", "part_bn": "শ্রবণেন্দ্রিয় (কান), হাঁটু ও গোড়ালি", "part_hi": "कान, घुटने व टखने",
     "care_en": "Protect hearing from loud noise, watch skin sensitivity around knees, and practice sound meditation.",
     "care_bn": "উচ্চ শব্দ থেকে কান রক্ষা করুন, হাঁটু-ত্বকের যত্ন নিন এবং মন্ত্র/নাদ ধ্যান করুন।",
     "care_hi": "तेज शोर से कानों की रक्षा करें, घुटनों-त्वचा की देखभाल व नाद ध्यान करें।"},
    {"part_en": "Backbone, Knee Joints & Ankles", "part_bn": "মেরুদণ্ড, হাঁটুর সন্ধি ও পায়ের গাঁট", "part_hi": "रीढ़, घुटनों व पैरों के जोड़",
     "care_en": "Guard against ankle swelling, high blood pressure spikes, and iron/circulation fatigue.",
     "care_bn": "পায়ের গাঁট ফোলা, রক্তচাপ বৃদ্ধি ও রক্তাল্পতা থেকে সাবধান থাকুন।",
     "care_hi": "टखनों की सूजन, रक्तचाप व रक्त की कमी (एनीमिया) से सावधान रहें।"},
    {"part_en": "Right Thigh, Chin & Circulatory Vessels", "part_bn": "ডান উরু, চিবুক ও ধমনী-স্নায়ু", "part_hi": "दायीं जंघा, ठुड्डी व रक्तवाहिनियां",
     "care_en": "Prioritize cardiovascular recovery, pure herbal detox, restorative sleep, and calm nervous rhythm.",
     "care_bn": "হৃৎ-ধমনী সুস্থ রাখতে পরিমিত ঘুম, ভেষজ ডিটক্স ও স্নায়ুর বিশ্রাম অত্যন্ত জরুরি।",
     "care_hi": "हृदय व नसों के स्वास्थ्य हेतु पूरी नींद, आयुर्वेदिक शुद्धिकरण व मानसिक विश्राम आवश्यक है।"},
    {"part_en": "Ribs, Sides of Body & Left Thigh / Ankles", "part_bn": "পাঁজর, পার্শ্বদেশ ও বাঁ উরু/গোড়ালি", "part_hi": "पसलियां, शरीर के पार्श्व भाग व बायीं जंघा",
     "care_en": "Watch ankle swelling, liver heat, cold extremities, and blood-sugar balance.",
     "care_bn": "গোড়ালি ফোলা, লিভারের তাপ, হাত-পা ঠান্ডা হওয়া ও রক্তে শর্করার মাত্রা নজরে রাখুন।",
     "care_hi": "टखनों की सूजन, लिवर की गर्मी, हाथ-पैर ठंडे होना व मधुमेह नियंत्रण पर ध्यान दें।"},
    {"part_en": "Sides of Ribs, Shins & Feet", "part_bn": "পাঁজরের পাশ, জঙ্ঘা ও পদতল", "part_hi": "पसलियां, पिंडलियां व पैर के तलवे",
     "care_en": "Guard against fluid retention, varicose sensitivity, hernias, and sleep fatigue.",
     "care_bn": "পায়ে জল জমা, শিরা-উপশিরার চাপ ও অনিদ্রাজনিত ক্লান্তি এড়িয়ে চলুন।",
     "care_hi": "पैरों में सूजन, नसों के दबाव व अनिद्रा की थकान से बचाव रखें।"},
    {"part_en": "Feet, Toes, Abdomen & Lymphatic Immunity", "part_bn": "পায়ের পাতা, আঙুল ও রোগপ্রতিরোধ ক্ষমতা", "part_hi": "पैर, पंजों व रोग प्रतिरोधक क्षमता",
     "care_en": "Protect delicate feet/toes, wear supportive footwear, and keep lymphatic circulation active.",
     "care_bn": "পায়ের পাতা ও আঙুলের চোট এড়াতে আরামদায়ক জুতো পরুন এবং লিম্ফ্যাটিক সঞ্চালন সক্রিয় রাখুন।",
     "care_hi": "पैरों व पंजों की सुरक्षा के लिए आरामदायक जूते पहनें और रोग प्रतिरोधक क्षमता बढ़ाएं।"},
]

# Client Source: Resource Documents/_extracted/bnn/MEDICAL ASTRO 1.txt (Planet & Rashi Notes)
_BNN_MEDICAL_PLANET_RULES: dict[str, dict[str, Any]] = {
    "Sun": {
        "trigger_houses": {6, 7, 8},
        "afflictors": {"Saturn", "Rahu", "Ketu"},
        "en": "Head/migraine, right eye (M) / left eye (F), large intestine digestion, fever, BP fluctuations, low immunity, acidity & joint warmth.",
        "bn": "মাথা/মাইগ্রেন, ডান/বাঁ চোখের দৃষ্টি, হজম ও বৃহদন্ত্রের সমস্যা, রক্তচাপ ওঠানামা, রোগপ্রতিরোধ দুর্বলতা, অ্যাসিডিটি ও গাঁটের ব্যথা।",
        "hi": "सिरदर्द, माइग्रेन, नेत्र (दायीं पुरुष / बायीं महिला), बड़ी आंत व पाचन, रक्तचाप, कम रोग-प्रतिरोधक क्षमता, एसिडिटी व जोड़ों का दर्द।",
    },
    "Moon": {
        "trigger_houses": {6, 8, 9, 12},
        "afflictors": {"Saturn", "Rahu", "Ketu"},
        "en": "Chest/lungs congestion, tonsils, cold/cough phlegm, irregular sleep, skin spots on face, anxiety & mood vulnerability.",
        "bn": "বক্ষ/ফুসফুসে কফ, টনসিল, ঠান্ডা-সর্দি, অনিদ্রা, মুখমণ্ডলে দাগ ও মানসিক অস্থিরতা বা উৎকণ্ঠা।",
        "hi": "फेफड़ों व सीने में कफ, टॉन्सिल, सर्दी-जुकाम, अनिद्रा, चेहरे पर दाग व मानसिक तनाव/भय।",
    },
    "Mars": {
        "trigger_houses": {4, 6, 8},
        "afflictors": {"Saturn", "Rahu", "Ketu"},
        "en": "Blood pressure & hematologic heat, body aches, boils/rashes, burns/cuts, kidney stones, hormonal PCOD & skin burning.",
        "bn": "রক্তচাপ ও রক্তদোষ, শরীর ব্যথা, ফোঁড়া/ত্বকের জ্বালা, চোট-কাটা, কিডনি স্টোন ও হরমোনাল সংবেদনশীলতা।",
        "hi": "रक्त संबंधी विकार, उच्च रक्तचाप, शरीर दर्द, फोड़े-फुंसी, चोट, किडनी स्टोन व त्वचा जलन।",
    },
    "Mercury": {
        "trigger_houses": {6, 8, 12},
        "afflictors": {"Moon", "Rahu", "Ketu"},
        "en": "Nervous tension, memory fatigue, dental sensitivity, ulcers, hair fall & olfactory sensitivity.",
        "bn": "স্নায়বিক চাপ, স্মৃতি/মনোযোগ ক্লান্তি, দাঁত-মাড়ির সমস্যা, আলসার ও চুল পড়ার প্রবণতা।",
        "hi": "नसों की कमजोरी, मानसिक थकान, दांतों की समस्या, अल्सर व बाल झड़ना।",
    },
    "Jupiter": {
        "trigger_houses": {1, 6, 8},
        "afflictors": {"Saturn", "Rahu", "Ketu", "Venus"},
        "en": "Asthma/respiratory weakness, lung/liver fat accumulation, nasal sensitivity, lower backache & weight gain.",
        "bn": "শ্বাসকষ্ট/হাঁপানি, ফুসফুস-লিভার ও ব্লাডারের চাপ, নাকের সমস্যা, কোমর ব্যথা ও মেদবৃদ্ধি।",
        "hi": "दमा व श्वास कष्ट, फेफड़े, लिवर व पित्ताशय की समस्या, कमर दर्द व मोटापा।",
    },
    "Venus": {
        "trigger_houses": {6, 8},
        "afflictors": {"Saturn", "Rahu", "Ketu"},
        "en": "Hormonal/cycle irregularity, kidney/gallbladder stones, urinary/reproductive sensitivity & thumb joint pain.",
        "bn": "হরমোন ও মূত্রনালীর সংবেদনশীলতা, কিডনি/গলব্লাডার স্টোন ও বুড়ো আঙুলে ব্যথা।",
        "hi": "हार्मोन असंतुलन, किडनी व गॉलब्लैडर स्टोन, गुप्त रोग एवं अंगूठे का दर्द।",
    },
    "Saturn": {
        "trigger_houses": {6, 8},
        "afflictors": {"Sun", "Moon", "Mars", "Rahu", "Ketu"},
        "en": "Prolonged recovery cycles, deep bone/joint pain and chronic persistence of co-placed planets' ailments.",
        "bn": "দীর্ঘস্থায়ী গাঁট/হাড়ের ব্যথা এবং সহাবস্থানকারী গ্রহের রোগ দীর্ঘায়িত হওয়ার প্রবণতা।",
        "hi": "जोड़ों/हड्डियों का दर्द तथा साथ बैठे ग्रह के रोगों को दीर्घकालिक बनाने की प्रवृत्ति।",
    },
    "Rahu": {
        "trigger_houses": {2, 6, 9, 12},
        "afflictors": {"Sun", "Moon", "Saturn", "Ketu"},
        "en": "Allergies, misdiagnosed toxins, disturbed sleep cycles, anxiety/phobias & amplification of co-tenant grahas.",
        "bn": "অ্যালার্জি, অনিদ্রা, মানসিক ভয়/অবসাদ এবং সহাবস্থানকারী গ্রহের স্বাস্থ্য সমস্যার তীব্রতা বৃদ্ধি।",
        "hi": "एलर्जी, नींद न आना, मानसिक भय/अवसाद व साथ बैठे ग्रहों के रोगों में वृद्धि।",
    },
    "Ketu": {
        "trigger_houses": {1, 6, 8},
        "afflictors": {"Sun", "Moon", "Mars", "Rahu"},
        "en": "Nerve/vessel blockages, mysterious hair fall, urinary tract irritation, hernia & breathing shortness.",
        "bn": "স্নায়ু/ধমনী ব্লকেজ, অজ্ঞাত কারণে চুল পড়া, মূত্রনালীর কষ্ট ও শ্বাসটান।",
        "hi": "नसों में अवरोध, बाल झड़ना, मूत्र विकार, हर्निया व श्वास लेने में कठिनाई।",
    },
}

_BNN_MEDICAL_RASHI_RULES: list[dict[str, str]] = [
    {"en": "Aries: Head, facial bones, upper jaw, injury sensitivity, headaches & mental stress.",
     "bn": "মেষ রাশি: মাথা, মুখের হাড় ও উপরের চোয়াল, মাথাব্যথা, চোট ও মানসিক চাপ।",
     "hi": "मेष राशि: मस्तिष्क, चेहरे की हड्डी व ऊपरी जबड़ा, सिरदर्द, चोट व मानसिक तनाव।"},
    {"en": "Taurus: Throat, voice box, tonsils, esophagus, cervical bones, blood sugar & subtle immunity.",
     "bn": "বৃষ রাশি: গলা, কণ্ঠ, খাদ্যনালী, ঘাড়ের হাড়, রোগপ্রতিরোধ ও ডায়াবেটিস সতর্কতা।",
     "hi": "वृषभ राशि: गला, कंठ, भोजन नली, गर्दन की हड्डी, कमजोर इम्यूनिटी व मधुमेह।"},
    {"en": "Gemini: Lungs, both hands/arms/shoulders, skin & nervous system; eat meals on regular timing.",
     "bn": "মিথুন রাশি: ফুসফুস, দুই হাত-বাহু-কাঁধ, ত্বক ও স্নায়ুতন্ত্র — সময়মতো খাবার খাওয়া জরুরি।",
     "hi": "मिथुन राशि: फेफड़े, दोनों हाथ-भुजा-कंधे, त्वचा व नसें — समय पर भोजन आवश्यक।"},
    {"en": "Cancer: Stomach digestion, chest/breast, hydration deficit & emotional sensitivity.",
     "bn": "কর্কট রাশি: পাকস্থলী, বক্ষ, শরীরে জলশূন্যতা ও পরিপাক সংক্রান্ত সংবেদনশীলতা।",
     "hi": "कर्क राशि: पेट-पाचन, छाती/वक्ष, जल की कमी व मानसिक संवेदनशीलता।"},
    {"en": "Leo: Heart rhythm, blood sugar & allergy tendencies (avoid rushing meals).",
     "bn": "সিংহ রাশি: হৃৎপিণ্ড, রক্তে শর্করা ও অ্যালার্জি প্রবণতা (তাড়াহুড়ো করে খাওয়া বর্জনীয়)।",
     "hi": "सिंह राशि: हृदय, शुगर व एलर्जी की प्रवृत्ति (जल्दी-जल्दी भोजन न करें)।"},
    {"en": "Virgo: Finger joints, nerve compression, lower spinal cord, thyroid & gut infections.",
     "bn": "কন্যা রাশি: হাতের আঙুল, স্নায়ু চাপা পড়া, মেরুদণ্ডের নিম্নাংশ, থাইরয়েড ও সংক্রমণ।",
     "hi": "कन्या राशि: अंगुलियां, नस दबना, निचली रीढ़, थायरॉइड व संक्रमण।"},
    {"en": "Libra: Kidneys, skin eruptions/pimples, uric acid, lower abdomen & regular diet timing.",
     "bn": "তুলা রাশি: কিডনি, ত্বকের ব্রণ, ইউরিক অ্যাসিড ও পেট ব্যথা — সময়মতো আহার জরুরি।",
     "hi": "तुला राशि: गुर्दे (किडनी), त्वचा के दाने, यूरिक एसिड व पेट दर्द — समय पर भोजन करें।"},
    {"en": "Scorpio: Appendix, nasal passage, piles, deep stress, ulcers/BP & reactive skin.",
     "bn": "বৃশ্চিক রাশি: অ্যাপেন্ডিক্স, নাসিকা, অর্শ, মানসিক চাপ, রক্তচাপ ও চর্মপ্রদাহ।",
     "hi": "वृश्चिक राशि: अपेंडिक्स, नाक, बवासीर, तनाव, रक्तचाप व त्वचा एलर्जी।"},
    {"en": "Sagittarius: Hips, sciatic nerves, joint swelling/arthritis, liver & balanced meal portions.",
     "bn": "ধনু রাশি: নিতম্ব, সায়াটিকা স্নায়ু, গাঁট ফোলা/বাত ও ওজন নিয়ন্ত্রণ।",
     "hi": "धनु राशि: कूल्हे, नसें, जोड़ों की सूजन/गठिया व वजन नियंत्रण।"},
    {"en": "Capricorn: Knees, all skeletal joints, cold extremities, hair/nails & acidity.",
     "bn": "মকর রাশি: হাঁটু ও সব সন্ধিস্থল, হাত-পা ঠান্ডা হওয়া, অ্যাসিডিটি, চুল ও নখ।",
     "hi": "मकर राशि: घुटने, सभी जोड़, हाथ-पैर ठंडे पड़ना, एसिडिटी, बाल व नाखून।"},
    {"en": "Aquarius: Blood circulation, lower legs/heels injury, blood pressure & caffeine balance.",
     "bn": "কুম্ভ রাশি: রক্তসঞ্চালন, পায়ের নলা-গোড়ালিতে চোট ও অতিরিক্ত চা-কফি নিয়ন্ত্রণ।",
     "hi": "कुंभ राशि: रक्तसंचार, पैर-एड़ी में चोट व चाय-कॉफी की अधिकता पर नियंत्रण।"},
    {"en": "Pisces: Feet, leg joints, ankle/foot disorders & lower back stiffness.",
     "bn": "মীন রাশি: পায়ের পাতা, গাঁটের ব্যথা, কোমরের নিচের ব্যথা ও পায়ের যত্ন।",
     "hi": "मीन राशि: पैर, जोड़ों का दर्द व कमर दर्द से सावधानी।"},
]

_MONTHS: dict[str, tuple[str, ...]] = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "bn": ("জানু", "ফেব্রু", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টে", "অক্টো", "নভে", "ডিসে"),
    "hi": ("जन", "फर", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितं", "अक्टू", "नवं", "दिसं"),
}
_NAK_SPAN = 360.0 / 27.0


def _day_label(day: Any, lang: str) -> str:
    return f"{day.day:02d} {_MONTHS.get(lang, _MONTHS['en'])[day.month - 1]}"


def _own_script(text: Any, lang: str) -> str:
    """Shared tables add the English word in brackets; a Bengali or Hindi reader does not need it."""
    return str(text or "") if lang == "en" else re.sub(r"\s*\([^()]*[A-Za-z][^()]*\)", "", str(text or "")).strip()


def _pick_lang(en: str, bn: str, hi: str, lang: str) -> str:
    if lang == "bn":
        return bn or en
    if lang == "hi":
        return hi or en
    return en


def get_kalapurusha_body_part(nak_idx: int, lang: str = "en") -> dict[str, Any]:
    """Return 27-Nakshatra Kalapurusha body-part and medical/preventive profile."""
    idx = nak_idx % 27
    entry = _KALAPURUSHA_BODY_MAP[idx]
    face_bindu = KALPURUSH_FACE_NAKSHATRAS.get(idx + 1)
    return {
        "nakshatra_number": idx + 1,
        "body_part_en": entry["part_en"],
        "body_part_bn": entry["part_bn"],
        "body_part_hi": entry["part_hi"],
        "body_part_local": _pick_lang(entry["part_en"], entry["part_bn"], entry["part_hi"], lang),
        "health_care_en": entry["care_en"],
        "health_care_bn": entry["care_bn"],
        "health_care_hi": entry["care_hi"],
        "health_care_local": _pick_lang(entry["care_en"], entry["care_bn"], entry["care_hi"], lang),
        "facial_prana_bindu_en": face_bindu["body_part"] if face_bindu else None,
        "facial_prana_bindu_bn": face_bindu["part_bn"] if face_bindu else None,
    }


def compute_medical_astro_profile(
    *,
    star_lord: str,
    moon_rashi_idx: int,
    chart_planets: list[Any],
    lang: str = "en",
) -> dict[str, Any]:
    """The client's health rules, read on the star lord and the Moon of this chart."""
    planet_map: dict[str, Any] = {getattr(p, "name", ""): p for p in chart_planets}
    star_obj = planet_map.get(star_lord)
    moon_obj = planet_map.get("Moon")

    active_alerts: list[dict[str, Any]] = []

    def _eval_graha(g_name: str, g_obj: Any, role_label: tuple[str, str, str]) -> None:
        rule = _BNN_MEDICAL_PLANET_RULES.get(g_name)
        if not rule or not g_obj:
            return
        house = int(getattr(g_obj, "house", 0) or 0)
        sign_idx = int(getattr(g_obj, "sign_index", -1))
        co_tenants = [
            getattr(other, "name", "")
            for other in chart_planets
            if getattr(other, "name", "") != g_name
            and int(getattr(other, "sign_index", -2)) == sign_idx
            and getattr(other, "name", "") in rule["afflictors"]
        ]
        in_trigger_house = house in rule["trigger_houses"]
        is_activated = in_trigger_house or bool(co_tenants)

        t_tri = _PLANET_TRI.get(g_name, (g_name, g_name, g_name))
        co_bn, co_hi = (", ".join(_PLANET_TRI.get(c, (c, c, c))[k] for c in co_tenants) for k in (1, 2))
        reason_en = []
        reason_bn = []
        reason_hi = []
        if in_trigger_house:
            reason_en.append(f"{g_name} sits in house {house}")
            reason_bn.append(f"{t_tri[1]} ভাব {house}-এ")
            reason_hi.append(f"{t_tri[2]} भाव {house} में")
        if co_tenants:
            reason_en.append(f"together with {', '.join(co_tenants)}")
            reason_bn.append(f"{co_bn} একই রাশিতে")
            reason_hi.append(f"{co_hi} उसी राशि में")

        active_alerts.append({
            "planet": g_name,
            "planet_local": _pick_lang(*t_tri, lang),
            "role_local": _pick_lang(*role_label, lang),
            "house": house,
            "is_activated": is_activated,
            "reason_en": "; ".join(reason_en) if reason_en else f"General {g_name} constitution",
            "reason_bn": "; ".join(reason_bn) if reason_bn else f"{t_tri[1]}-র সাধারণ স্বাস্থ্য প্রকৃতি",
            "reason_hi": "; ".join(reason_hi) if reason_hi else f"{t_tri[2]} की सामान्य प्रकृति",
            "summary_en": rule["en"],
            "summary_bn": rule["bn"],
            "summary_hi": rule["hi"],
            "summary_local": _pick_lang(rule["en"], rule["bn"], rule["hi"], lang),
        })

    _eval_graha(star_lord, star_obj, ("Nakshatra Star Lord", "জন্ম নক্ষত্রপতি", "नक्षत्र स्वामी"))
    if star_lord != "Moon":
        _eval_graha("Moon", moon_obj, ("Birth Moon (Mind/Prana)", "জন্ম চন্দ্র (মন/কফ)", "जन्म चंद्र"))

    rashi_note = _BNN_MEDICAL_RASHI_RULES[moon_rashi_idx % 12]
    return {
        "planet_alerts": active_alerts,
        "moon_rashi_medical_en": rashi_note["en"],
        "moon_rashi_medical_bn": rashi_note["bn"],
        "moon_rashi_medical_hi": rashi_note["hi"],
        "moon_rashi_medical_local": _pick_lang(rashi_note["en"], rashi_note["bn"], rashi_note["hi"], lang),
    }


def compute_panchak_pair(
    swe_module: Any,
    birth_jd: float,
    jd_now: float,
    tz_offset_hours: float,
    lang: str = "en",
) -> dict[str, Any]:
    """Panchak at birth and now, and the next one, each with its real start and end. Uses the ayanamsa in force."""

    def _status(moon_lon: float, weekday: int) -> dict[str, Any]:
        entry = _calculate_panchak(moon_lon, weekday, lang).model_dump()  # type: ignore[arg-type]
        kind = entry.get("panchak_type", "None")
        avoid = _PROHIBITED_BY_PANCHAK_TYPE.get(kind)
        entry["panchak_type_local"] = _pick_lang(kind, entry["panchak_type_bn"], entry["panchak_type_hi"], lang)
        entry["description_local"] = _pick_lang(
            entry["description"], entry["description_bn"], entry["description_hi"], lang
        )
        entry["prohibited_local"] = _pick_lang(avoid["en"], avoid["bn"], avoid["hi"], lang) if avoid else None
        return entry

    def _at(jd: float) -> dict[str, Any]:
        lon = moon_longitude(swe_module, jd)
        if not in_panchak(lon):
            return _status(lon, 0) | {"starts_utc": None, "ends_utc": None}
        start, weekday = panchak_begins(swe_module, jd, tz_offset_hours)
        return _status(lon, weekday) | {
            "starts_utc": iso_utc(start),
            "ends_utc": iso_utc(moon_reaches(swe_module, jd, 0.0)),
        }

    upcoming = moon_reaches(swe_module, jd_now, PANCHAK_START)
    over = moon_reaches(swe_module, upcoming + 0.01, 0.0)
    first, last = ((utc_of(jd) + timedelta(hours=tz_offset_hours)) for jd in (upcoming, over))
    kind = _status(PANCHAK_START, (first.weekday() + 1) % 7)
    return {
        "natal": _at(birth_jd),
        "today": _at(jd_now),
        "next_window": {
            "starts_utc": iso_utc(upcoming),
            "ends_utc": iso_utc(over),
            "start_date": _day_label(first, lang),
            "end_date": _day_label(last, lang),
            "start_type_local": kind["panchak_type_local"],
            "prohibited_local": kind["prohibited_local"],
        },
    }


def compute_abhijit_and_kalachakra(
    *,
    moon_lon: float,
    birth_dt: datetime,
    now_dt: datetime,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute 28-Star Abhijit check, full 108y Ashtottari Dasha & full BPHS Kalachakra Dasha."""
    norm = float(moon_lon) % 360.0
    span27 = 360.0 / 27.0
    abhi_start = 20 * span27 + 3 * (span27 / 4.0)  # 276°40' = 276.6667°
    abhi_end = 21 * span27 + (span27 / 15.0)       # 280°53'20" = 280.8889°
    is_abhijit = abhi_start <= norm < abhi_end

    kc = calculate_kalachakra_dasha(moon_lon=norm, birth_dt=birth_dt, now_dt=now_dt, lang=lang)
    ash = calculate_ashtottari_dasha(moon_lon=norm, birth_dt=birth_dt, now_dt=now_dt, lang=lang)

    active_kc = next((m for m in kc["mahadashas"] if m.get("is_current")), kc["mahadashas"][0] if kc["mahadashas"] else None)
    active_ash = next((m for m in ash["mahadashas"] if m.get("is_current")), ash["mahadashas"][0] if ash["mahadashas"] else None)

    return {
        "is_abhijit": is_abhijit,
        "abhijit_span_label": "276°40' – 280°53'20\" "
        + _pick_lang("(Capricorn)", "(মকর)", "(मकर)", lang),
        "abhijit_note_en": (
            "Born inside the rare 28th Victorious Nakshatra Abhijit (ruled by Brahma, spanning U.Ashadha 4th Pada to Shravana 1/15th). Bestows resilience, protective grace, and mastery over obstacles."
            if is_abhijit
            else "Moon lies outside the 28th intercalary Abhijit arc (276°40'–280°53'20\" Makara); standard 27-Nakshatra Vimshottari applies cleanly."
        ),
        "abhijit_note_bn": (
            "আপনার জন্ম বিরল ২৮তম বিজয়ী নক্ষত্র 'অভিজিৎ'-এ (উত্তরাষাঢ়া ৪র্থ পদ থেকে শ্রবণা ১/১৫ অংশ — অধিপতি ব্রহ্মা)। এটি অপরাজেয় সংগ্রামশক্তি ও কঠিন বাধা জয়ের দৈব আশীর্বাদ দেয়।"
            if is_abhijit
            else "আপনার চন্দ্র ২৮তম অভিজিৎ নক্ষত্রের (২৭৬°৪০'–২৮০°৫৩'২০\" মকর) বাইরে অবস্থিত; ২৭-নক্ষত্র বিংশোত্তরী নিয়মই প্রধানভাবে প্রযোজ্য।"
        ),
        "abhijit_note_hi": (
            "आपका जन्म दुर्लभ 28वें विजयी 'अभिजित' नक्षत्र क्षेत्र (276°40'–280°53'20\" मकर) में हुआ है — यह असाधारण संकट-विजय व नेतृत्व शक्ति प्रदान करता है।"
            if is_abhijit
            else "चंद्रमा 28वें अंतर्वर्ती अभिजित क्षेत्र (276°40'–280°53'20\" मकर) से बाहर है; 27-नक्षत्र विंशोत्तरी प्रणाली मुख्य रूप से लागू है।"
        ),
        "kalachakra_varga": kc["varga"],
        "kalachakra_paramayus": kc["paramayus"],
        "kalachakra_deha": kc["deha"],
        "kalachakra_deha_local": kc["deha_local"],
        "kalachakra_jeeva": kc["jeeva"],
        "kalachakra_jeeva_local": kc["jeeva_local"],
        "kalachakra_balance_sign": kc["balance_sign"],
        "kalachakra_balance_text": kc["balance_text"],
        "kalachakra_active_sign": active_kc["sign_local"] if active_kc else kc["balance_sign"],
        "kalachakra_active_gati": active_kc["gati_local"] if active_kc else "",
        "kalachakra_mahadashas": [
            {
                "sign": m["sign"],
                "sign_local": m["sign_local"],
                "years": m["years"],
                "start": m["start"],
                "end": m["end"],
                "is_current": m["is_current"],
                "gati_local": m["gati_local"],
            }
            for m in kc.get("mahadashas", [])
        ],
        "ashtottari_balance_planet": ash.get("balance_planet_local") or ash.get("balance_planet"),
        "ashtottari_balance_text": ash["balance_text"],
        "ashtottari_active_lord": active_ash["lord_local"] if active_ash else ash.get("balance_planet_local"),
        "ashtottari_mahadashas": [
            {
                "lord": m["lord"],
                "lord_local": m["lord_local"],
                "years": m["years"],
                "start": m["start"],
                "end": m["end"],
                "is_current": m["is_current"],
            }
            for m in ash.get("mahadashas", [])
        ],
    }


_PARTNER_VERDICTS: dict[str, tuple[str, str, str]] = {
    "best": ("Very good match", "খুব ভালো মিল", "बहुत अच्छा मेल"),
    "good": ("Good match", "ভালো মিল", "अच्छा मेल"),
    "check": ("Points are fine, check the dosha", "গুণ ঠিক আছে, দোষ মিলিয়ে দেখুন", "गुण ठीक हैं, दोष जाँच लें"),
    "low": ("Few points match", "গুণ কম মেলে", "गुण कम मिलते हैं"),
}


def compute_partner_star_compatibility(
    birth_nak_idx: int,
    birth_pada: int,
    lang: str = "en",
    gender: str = "male",
) -> list[dict[str, Any]]:
    """Every partner star, scored with the same 36-point engine as Kundli Matching.

    A star can lie in two signs and its quarter matters, so all four quarters are scored: `gunas` is the
    usual score and `gunas_min`/`gunas_max` its range. The person's own gender decides who is the groom.
    """

    def middle(nak: int, pada: int) -> dict[str, Any]:
        return moon_rashi(nak * _NAK_SPAN + (pada - 0.5) * _NAK_SPAN / 4.0)

    mine = middle(birth_nak_idx, birth_pada)
    own = MATCH_NAKSHATRAS[birth_nak_idx]
    rows: list[dict[str, Any]] = []
    for idx in range(27):
        meta, star = NAKSHATRAS_MASTER[idx], MATCH_NAKSHATRAS[idx]
        scored: list[tuple[float, dict[str, float]]] = []
        for pada in (1, 2, 3, 4):
            me, them = (mine, birth_nak_idx, birth_pada), (middle(idx, pada), idx, pada)
            points = ashtakoot_points(*them, *me) if gender == "female" else ashtakoot_points(*me, *them)
            scored.append((sum(points.values()), points))
        totals = [total for total, _ in scored]
        # The score most quarters give; the lower one when they are split evenly.
        usual, points = min(scored, key=lambda item: (-totals.count(item[0]), item[0]))
        has_vedha = (birth_nak_idx, idx) in VEDHA_PAIRS
        has_rajju = star["rajjoo"] == own["rajjoo"]
        doshas = [
            _pick_lang(*names, lang)
            for found, names in (
                (points["nadi"] == 0, ("Nadi", "নাড়ী", "नाड़ी")),
                (has_vedha, ("Vedha", "বেধ", "वेध")),
                (has_rajju, ("Rajju", "রজ্জু", "रज्जु")),
                (points["bhakoot"] == 0, ("Bhakoot", "ভকূট", "भकूट")),
                (points["gana"] == 0, ("Gana", "গণ", "गण")),
            )
            if found
        ]
        serious = points["nadi"] == 0 or has_vedha or has_rajju
        key = "low" if usual < 18 else "check" if serious else "best" if usual >= 26 else "good"
        rows.append({
            "nakshatra_index": idx,
            "nakshatra": meta["name_en"],
            "nakshatra_local": meta[f"name_{lang}"],
            "yoni_local": meta[f"yoni_{lang}"],
            "gana_local": meta[f"gana_{lang}"],
            "nadi_local": meta[f"nadi_{lang}"],
            "rajju": star["rajjoo"],
            "has_vedha": has_vedha,
            "has_rajju": has_rajju,
            "gunas": usual,
            "gunas_min": min(totals),
            "gunas_max": max(totals),
            "points": points,
            "doshas": ", ".join(doshas) if doshas else "—",
            "dosha_list": doshas,
            "verdict_key": key,
            "verdict": _pick_lang(*_PARTNER_VERDICTS[key], lang),
        })
    return rows


def compute_30_day_tara_calendar(
    swe_module: Any,
    sidm_constant: int,
    birth_nak_idx: int,
    birth_rashi_idx: int,
    now_utc: datetime,
    tz_offset_hours: float,
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Compute next 30 days' Moon Nakshatra, Tara Bala (1-9), Chandrabala & Panchak in selected ayanamsa."""
    rows: list[dict[str, Any]] = []
    nak_span = 360.0 / 27.0
    calc_flags = swe_module.FLG_SIDEREAL | swe_module.FLG_SPEED

    prev_mode = swe_module.current_sid_mode()[0] if hasattr(swe_module, "current_sid_mode") else swe_module.SIDM_LAHIRI
    try:
        swe_module.set_sid_mode(sidm_constant)
        panchak_day: int | None = None
        local_today = (now_utc + timedelta(hours=tz_offset_hours)).date()
        for day_offset in range(30):
            target_date = local_today + timedelta(days=day_offset)
            weekday_sun0 = (target_date.weekday() + 1) % 7
            dt_noon_local = datetime(target_date.year, target_date.month, target_date.day, 12, 0, 0)
            dt_utc = dt_noon_local - timedelta(hours=tz_offset_hours)
            jd_day = swe_module.julday(
                dt_utc.year,
                dt_utc.month,
                dt_utc.day,
                dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0,
            )
            moon_res, _ = swe_module.calc_ut(jd_day, swe_module.MOON, calc_flags)
            m_lon = moon_res[0] % 360.0
            c_nak = int(m_lon / nak_span) % 27
            c_rashi = int(m_lon / 30.0) % 12
            chandra_house = ((c_rashi - birth_rashi_idx) % 12) + 1
            is_chandra_shuddha = chandra_house not in (4, 8, 12)

            step = ((c_nak - birth_nak_idx) % 9) + 1
            t_info = TARA_NAMES[step - 1]
            c_meta = NAKSHATRAS_MASTER[c_nak]
            r_meta = RASHIS_DATA[c_rashi]

            began = weekday_sun0
            if in_panchak(m_lon):
                panchak_day = panchak_day if panchak_day is not None else panchak_begins(swe_module, jd_day, tz_offset_hours)[1]
                began = panchak_day
            else:
                panchak_day = None
            panchak = _calculate_panchak(m_lon, began, lang)  # type: ignore[arg-type]
            # The star can change during the day: the time, and what follows it.
            change = moon_reaches(swe_module, jd_day - 0.5, (int(moon_longitude(swe_module, jd_day - 0.5) / _NAK_SPAN) + 1) % 27 * _NAK_SPAN)
            changes_today = change < jd_day + 0.5
            first_nak = int(moon_longitude(swe_module, jd_day - 0.5) / _NAK_SPAN) % 27
            last_nak = (first_nak + 1) % 27 if changes_today else first_nak
            stars = [first_nak, last_nak] if changes_today else [first_nak]
            wd = _WEEKDAY_NAMES[weekday_sun0]
            is_tara_good = bool(t_info["is_auspicious"])

            rows.append({
                "date_iso": target_date.strftime("%Y-%m-%d"),
                "date_label": _day_label(target_date, lang),
                "weekday_en": wd[0],
                "weekday_bn": wd[1],
                "weekday_hi": wd[2],
                "moon_nakshatra_index": c_nak,
                "moon_nakshatra_en": c_meta["name_en"],
                "moon_nakshatra_bn": c_meta["name_bn"],
                "moon_nakshatra_hi": c_meta["name_hi"],
                "moon_rashi_en": r_meta["name_en"],
                "moon_rashi_bn": r_meta["name_bn"],
                "moon_rashi_hi": r_meta["name_hi"],
                "chandrabala_house": chandra_house,
                "is_chandra_shuddha": is_chandra_shuddha,
                "tara_step": step,
                "tara_name_en": t_info["name_en"],
                "tara_name_bn": t_info["name_bn"],
                "tara_name_hi": t_info["name_hi"],
                "is_auspicious": is_tara_good,
                "is_sarva_shreshtha": is_tara_good and is_chandra_shuddha and not panchak.is_panchak,
                "star_changes_utc": iso_utc(change) if changes_today else None,
                "stars": [
                    {
                        "nakshatra_index": n,
                        "name_local": NAKSHATRAS_MASTER[n][f"name_{lang}"],
                        "tara_step": (n - birth_nak_idx) % 9 + 1,
                        "tara_name_local": TARA_NAMES[(n - birth_nak_idx) % 9][f"name_{lang}"],
                        "is_auspicious": bool(TARA_NAMES[(n - birth_nak_idx) % 9]["is_auspicious"]),
                    }
                    for n in stars
                ],
                "is_panchak": panchak.is_panchak,
                "panchak_type_en": panchak.panchak_type,
                "panchak_type_bn": panchak.panchak_type_bn,
                "panchak_type_hi": panchak.panchak_type_hi,
            })
    finally:
        swe_module.set_sid_mode(prev_mode)

    return rows


def compute_namakshar_sound_insight(
    namakshar_en: str,
    lang: str = "en",
    *,
    entered_name: str = "",
    all_padas: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """Connect Pada Namakshar, all 4 Padas, and user's entered Full Name to Vedic Name-Sound canon."""
    raw = (namakshar_en or "").strip()
    if not raw:
        return None
    first_alpha = next((ch.upper() for ch in raw if ch.isalpha()), None)
    if not first_alpha:
        return None
    letter_bundle = LETTER_CANON_I18N.get(first_alpha)
    if not letter_bundle:
        return None
    data_en = letter_bundle.get("en", {})
    data_bn = letter_bundle.get("bn", data_en)
    data_hi = letter_bundle.get("hi", data_en)
    active = data_bn if lang == "bn" else data_hi if lang == "hi" else data_en

    # Entered full name sound cluster evaluation (from name sound.docx via numerology_engine)
    clean_first = re.sub(r"[^A-Za-z]", "", (entered_name or "").strip().split(" ")[0]).upper()
    entered_sound_score: int | None = None
    ausp_clusters: list[str] = []
    inausp_clusters: list[str] = []
    name_matches_namakshar: bool | None = None
    if clean_first and clean_first not in ("SEEKER", "NATIVE", "TEST", "USER"):
        ausp_items, inausp_items, score = evaluate_sound_vibrations(clean_first)
        entered_sound_score = score
        ausp_clusters = [item.cluster for item in ausp_items[:4]]
        inausp_clusters = [item.cluster for item in inausp_items[:4]]
        name_matches_namakshar = clean_first.startswith(first_alpha)

    padas_guide: list[dict[str, str]] = []
    for p in (all_padas or []):
        nen = str(p.get("namakshar_en", "")).strip()
        f_ch = next((c.upper() for c in nen if c.isalpha()), "")
        l_info = LETTER_CANON_I18N.get(f_ch, {}).get(lang, LETTER_CANON_I18N.get(f_ch, {}).get("en", {}))
        padas_guide.append({
            "pada": str(p.get("pada", "")),
            "syllable_local": str(p.get(f"namakshar_{lang}") or nen),
            "syllable_en": nen,
            "ruling_graha_local": _own_script(l_info.get("ruling_graha"), lang),
            "sound_element_local": _own_script(l_info.get("sound_element"), lang),
        })

    return {
        "syllable": raw,
        "initial_letter": first_alpha,
        "ruling_graha_en": _own_script(data_en.get("ruling_graha"), "en"),
        "ruling_graha_bn": _own_script(data_bn.get("ruling_graha"), "bn"),
        "ruling_graha_hi": _own_script(data_hi.get("ruling_graha"), "hi"),
        "sound_element_en": _own_script(data_en.get("sound_element"), "en"),
        "sound_element_bn": _own_script(data_bn.get("sound_element"), "bn"),
        "sound_element_hi": _own_script(data_hi.get("sound_element"), "hi"),
        "direction_affinity_en": _own_script(data_en.get("direction_affinity"), "en"),
        "direction_affinity_bn": _own_script(data_bn.get("direction_affinity"), "bn"),
        "direction_affinity_hi": _own_script(data_hi.get("direction_affinity"), "hi"),
        "archetype_title_en": _own_script(data_en.get("archetype_title"), "en"),
        "archetype_title_bn": _own_script(data_bn.get("archetype_title"), "bn"),
        "archetype_title_hi": _own_script(data_hi.get("archetype_title"), "hi"),
        "vastu_tip_en": _own_script(data_en.get("vastu_bedroom_rule"), "en"),
        "vastu_tip_bn": _own_script(data_bn.get("vastu_bedroom_rule"), "bn"),
        "vastu_tip_hi": _own_script(data_hi.get("vastu_bedroom_rule"), "hi"),
        "ruling_graha_local": _own_script(active.get("ruling_graha"), lang),
        "sound_element_local": _own_script(active.get("sound_element"), lang),
        "archetype_title_local": _own_script(active.get("archetype_title"), lang),
        "vastu_tip_local": _own_script(active.get("vastu_bedroom_rule"), lang),
        "entered_first_name": clean_first if entered_sound_score is not None else None,
        "entered_sound_score": entered_sound_score,
        "entered_auspicious_clusters": ausp_clusters,
        "entered_inauspicious_clusters": inausp_clusters,
        "name_matches_namakshar": name_matches_namakshar,
        "all_padas_resonance": padas_guide,
    }


def compute_other_planet_nakshatras(
    *,
    asc_nak_idx: int,
    facts: dict[str, Any],
    moon_nak_idx: int,
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Evaluate ALL client Saptarishis & classical techniques for Ascendant & other planets."""
    results: list[dict[str, Any]] = []
    seen_order: list[int] = []

    if asc_nak_idx != moon_nak_idx:
        seen_order.append(asc_nak_idx)

    for p in facts.get("planets", []):
        n_idx = int(p.get("nakshatra_index", 0))
        if n_idx != moon_nak_idx and n_idx not in seen_order:
            seen_order.append(n_idx)

    for o_idx in seen_order:
        ev = client_nakshatra_rules.evaluate_techniques(o_idx, facts, lang)  # type: ignore[arg-type]
        rules_list = ev["matched"] if ev["has_client_source"] else ev.get("classical_techniques", [])
        if not rules_list:
            continue

        occ_en: list[str] = []
        occ_bn: list[str] = []
        occ_hi: list[str] = []
        if o_idx == asc_nak_idx:
            occ_en.append("Ascendant (Lagna)")
            occ_bn.append("লগ্ন")
            occ_hi.append("लग्न")
        for p in facts.get("by_nakshatra", {}).get(o_idx, []):
            pname = p["name"]
            tri = _PLANET_TRI.get(pname, (pname, pname, pname))
            occ_en.append(tri[0])
            occ_bn.append(tri[1])
            occ_hi.append(tri[2])

        meta = NAKSHATRAS_MASTER[o_idx]
        results.append({
            "nakshatra_index": o_idx,
            "nakshatra_name_en": meta["name_en"],
            "nakshatra_name_bn": meta["name_bn"],
            "nakshatra_name_hi": meta["name_hi"],
            "occupants_en": occ_en,
            "occupants_bn": occ_bn,
            "occupants_hi": occ_hi,
            "occupants_local": occ_bn if lang == "bn" else occ_hi if lang == "hi" else occ_en,
            "has_client_source": ev["has_client_source"],
            "is_afflicted": ev["is_afflicted"],
            "affliction_reasons": ev["affliction_reasons"],
            "techniques": rules_list,
        })

    return results


def _house_list_text(houses: list[int]) -> tuple[str, str, str]:
    if not houses:
        return ("—", "—", "—")
    en = "houses " + ", ".join(str(h) for h in houses)
    bn = "ভাব " + ", ".join(str(h) for h in houses)
    hi = "भाव " + ", ".join(str(h) for h in houses)
    return (en, bn, hi)


def compute_kp_nakshatra_profile(
    cusps: list[float],
    longitudes: dict[str, float],
    retrograde: dict[str, bool],
    lang: str = "en",
) -> dict[str, Any]:
    """Star, sub and sub-sub lords of the Ascendant and the nine planets, as the KP tool gives them.

    `cusps` are Placidus cusps and `longitudes` positions, both in the KP ayanamsa.
    """
    from app.services.astrology.kp_calculator import _calculate_bhav_house, _get_star_sub_and_sub_sub_lord

    owned_by: dict[str, list[int]] = {}
    for h_num, cusp in enumerate(cusps[:12], start=1):
        owned_by.setdefault(client_nakshatra_rules.SIGN_LORDS[int(cusp / 30.0) % 12], []).append(h_num)
    occupied_by = {name: _calculate_bhav_house(lon, cusps) for name, lon in longitudes.items()}
    sign_of_planet = {name: int(lon / 30.0) % 12 for name, lon in longitudes.items()}
    asc_lon, moon_lon = cusps[0], longitudes["Moon"]

    # Houses signified per Graha (Occupied + Owned; Rahu/Ketu represent sign lord + conjuncts)
    planet_sigs: dict[str, list[int]] = {}
    for pname in _PLANET_TRI:
        houses_set: set[int] = set()
        if pname in occupied_by:
            houses_set.add(occupied_by[pname])
        houses_set.update(owned_by.get(pname, []))
        if pname in ("Rahu", "Ketu") and pname in sign_of_planet:
            s_idx = sign_of_planet[pname] % 12
            sign_lord = client_nakshatra_rules.SIGN_LORDS[s_idx]
            if sign_lord in occupied_by:
                houses_set.add(occupied_by[sign_lord])
            houses_set.update(owned_by.get(sign_lord, []))
            for other, other_sign in sign_of_planet.items():
                if other != pname and other_sign == s_idx:
                    houses_set.add(occupied_by[other])
                    houses_set.update(owned_by.get(other, []))
        planet_sigs[pname] = sorted(houses_set)

    def _build_point(lon_deg: float, point_key: str) -> dict[str, Any]:
        _, star_lord, sub_lord, sub_sub_lord, n_idx, pada_num = _get_star_sub_and_sub_sub_lord(
            lon_deg % 360.0
        )
        n_meta = NAKSHATRAS_MASTER[n_idx]
        sl_tri = _PLANET_TRI.get(star_lord, (star_lord, star_lord, star_lord))
        sub_tri = _PLANET_TRI.get(sub_lord, (sub_lord, sub_lord, sub_lord))
        ssl_tri = _PLANET_TRI.get(sub_sub_lord, (sub_sub_lord, sub_sub_lord, sub_sub_lord))

        sl_houses = planet_sigs.get(star_lord, [])
        sub_houses = planet_sigs.get(sub_lord, [])
        sl_txt = _house_list_text(sl_houses)
        sub_txt = _house_list_text(sub_houses)

        prom_en = (
            f"The star lord {sl_tri[0]} brings matters of {sl_txt[0]}. "
            f"The sub lord {sub_tri[0]} decides how they end, through {sub_txt[0]}."
        )
        prom_bn = (
            f"নক্ষত্রপতি {sl_tri[1]} {sl_txt[1]}-এর বিষয় আনে। "
            f"উপপতি {sub_tri[1]} {sub_txt[1]} দিয়ে তার শেষ ফল স্থির করে।"
        )
        prom_hi = (
            f"नक्षत्र स्वामी {sl_tri[2]} {sl_txt[2]} के विषय लाता है। "
            f"उप स्वामी {sub_tri[2]} {sub_txt[2]} से उनका अंतिम फल तय करता है।"
        )

        return {
            "point": point_key,
            "nakshatra_index": n_idx,
            "nakshatra_en": n_meta["name_en"],
            "nakshatra_bn": n_meta["name_bn"],
            "nakshatra_hi": n_meta["name_hi"],
            "nakshatra_local": _pick_lang(n_meta["name_en"], n_meta["name_bn"], n_meta["name_hi"], lang),
            "pada": pada_num,
            "star_lord": star_lord,
            "star_lord_en": sl_tri[0],
            "star_lord_bn": sl_tri[1],
            "star_lord_hi": sl_tri[2],
            "star_lord_local": _pick_lang(*sl_tri, lang),
            "star_lord_houses": sl_houses,
            "sub_lord": sub_lord,
            "sub_lord_en": sub_tri[0],
            "sub_lord_bn": sub_tri[1],
            "sub_lord_hi": sub_tri[2],
            "sub_lord_local": _pick_lang(*sub_tri, lang),
            "sub_lord_houses": sub_houses,
            "sub_sub_lord": sub_sub_lord,
            "sub_sub_lord_en": ssl_tri[0],
            "sub_sub_lord_bn": ssl_tri[1],
            "sub_sub_lord_hi": ssl_tri[2],
            "sub_sub_lord_local": _pick_lang(*ssl_tri, lang),
            "promise_en": prom_en,
            "promise_bn": prom_bn,
            "promise_hi": prom_hi,
            "promise_local": _pick_lang(prom_en, prom_bn, prom_hi, lang),
        }

    planets_rows: list[dict[str, Any]] = []
    for pl_name, lon_val in longitudes.items():
        _, star_lord, sub_lord, sub_sub_lord, n_idx, pada_num = _get_star_sub_and_sub_sub_lord(lon_val)
        n_meta = NAKSHATRAS_MASTER[n_idx]
        s_idx = sign_of_planet[pl_name]
        r_meta = RASHIS_DATA[s_idx]

        p_tri = _PLANET_TRI.get(pl_name, (pl_name, pl_name, pl_name))
        sl_tri = _PLANET_TRI.get(star_lord, (star_lord, star_lord, star_lord))
        sub_tri = _PLANET_TRI.get(sub_lord, (sub_lord, sub_lord, sub_lord))
        ssl_tri = _PLANET_TRI.get(sub_sub_lord, (sub_sub_lord, sub_sub_lord, sub_sub_lord))

        own_h = planet_sigs.get(pl_name, [occupied_by[pl_name]])
        sl_h = planet_sigs.get(star_lord, [])
        sub_h = planet_sigs.get(sub_lord, [])
        sig_combined = sorted(set(own_h) | set(sl_h))

        own_txt = _house_list_text(own_h)
        sl_txt = _house_list_text(sl_h)
        sub_txt = _house_list_text(sub_h)

        script_en = f"Planet {own_txt[0]} → Star {sl_tri[0]} ({sl_txt[0]}) → Sub {sub_tri[0]} ({sub_txt[0]})"
        script_bn = f"গ্রহ ({own_txt[1]}) → নক্ষত্র {sl_tri[1]} ({sl_txt[1]}) → সাব {sub_tri[1]} ({sub_txt[1]})"
        script_hi = f"ग्रह ({own_txt[2]}) → नक्षत्र {sl_tri[2]} ({sl_txt[2]}) → सब {sub_tri[2]} ({sub_txt[2]})"

        deg_in_sign = lon_val % 30.0
        d_int = int(deg_in_sign)
        m_int = int((deg_in_sign - d_int) * 60.0)

        planets_rows.append({
            "planet": pl_name,
            "planet_en": p_tri[0],
            "planet_bn": p_tri[1],
            "planet_hi": p_tri[2],
            "planet_local": _pick_lang(*p_tri, lang),
            "sign_en": r_meta["name_en"],
            "sign_bn": r_meta["name_bn"],
            "sign_hi": r_meta["name_hi"],
            "sign_local": _pick_lang(r_meta["name_en"], r_meta["name_bn"], r_meta["name_hi"], lang),
            "house": occupied_by[pl_name],
            "degree_formatted": f"{d_int}°{m_int:02d}'",
            "is_retrograde": retrograde.get(pl_name, False),
            "nakshatra_index": n_idx,
            "nakshatra_en": n_meta["name_en"],
            "nakshatra_bn": n_meta["name_bn"],
            "nakshatra_hi": n_meta["name_hi"],
            "nakshatra_local": _pick_lang(n_meta["name_en"], n_meta["name_bn"], n_meta["name_hi"], lang),
            "pada": pada_num,
            "star_lord": star_lord,
            "star_lord_en": sl_tri[0],
            "star_lord_bn": sl_tri[1],
            "star_lord_hi": sl_tri[2],
            "star_lord_local": _pick_lang(*sl_tri, lang),
            "star_lord_houses": sl_h,
            "sub_lord": sub_lord,
            "sub_lord_en": sub_tri[0],
            "sub_lord_bn": sub_tri[1],
            "sub_lord_hi": sub_tri[2],
            "sub_lord_local": _pick_lang(*sub_tri, lang),
            "sub_lord_houses": sub_h,
            "sub_sub_lord": sub_sub_lord,
            "sub_sub_lord_en": ssl_tri[0],
            "sub_sub_lord_bn": ssl_tri[1],
            "sub_sub_lord_hi": ssl_tri[2],
            "sub_sub_lord_local": _pick_lang(*ssl_tri, lang),
            "signified_houses": sig_combined,
            "script_en": script_en,
            "script_bn": script_bn,
            "script_hi": script_hi,
            "script_local": _pick_lang(script_en, script_bn, script_hi, lang),
        })

    return {
        "lagna": _build_point(asc_lon, "Ascendant"),
        "moon": _build_point(moon_lon, "Moon"),
        "planets_table": planets_rows,
    }

