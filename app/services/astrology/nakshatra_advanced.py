"""Advanced Nakshatra intelligence built from client resources & existing repo engines.

Reuses:
  - `vedic_advanced_charts.calculate_tarabala_and_milan` (27-star Partner Matching)
  - `vedic_advanced_charts.calculate_kalachakra_dasha` (108-Pada Deha/Jeeva & Paramayus)
  - `vedic_advanced_charts.calculate_ashtottari_dasha` (28-Nakshatra w/ Abhijit)
  - `daily_horoscope._calculate_panchak` (5-type Vedic Panchak engine)
  - `face_reading_kundli.KALPURUSH_FACE_NAKSHATRAS` (Facial Prana Bindu alignment)
  - `name_vibration_i18n.LETTER_CANON_I18N` (Pada Namakshar Vedic Sound Resonance)
  - `client_nakshatra_rules.evaluate_techniques` (Ascendant & other planet star insights)
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Literal

from app.services.astrology import client_nakshatra_rules
from app.services.astrology.daily_horoscope import _calculate_panchak
from app.services.astrology.name_vibration_i18n import LETTER_CANON_I18N
from app.services.astrology.nakshatra_rules import (
    NAKSHATRAS_MASTER,
    TARA_NAMES,
)
from app.services.astrology.rashi_rules import NAKSHATRAS_DATA
from app.services.astrology.vedic_advanced_charts import (
    calculate_ashtottari_dasha,
    calculate_kalachakra_dasha,
    calculate_tarabala_and_milan,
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


def _pick_lang(en: str, bn: str, hi: str, lang: str) -> str:
    if lang == "bn":
        return bn or en
    if lang == "hi":
        return hi or en
    return en


# Classical 27-Nakshatra Kalapurusha Body Part & Medical Seat Mapping
# Stars 1-10 directly align with face_reading_kundli.KALPURUSH_FACE_NAKSHATRAS;
# Stars 11-27 complete the head-to-foot Samudrik & Kaal Purusha anatomical descent.
_KALAPURUSHA_BODY_MAP: list[dict[str, str]] = [
    # 0 Ashwini -> 9 Magha (Facial/Cranial zones synchronized with Samudrik / Face Canon)
    {
        "part_en": "Crown of Head & Upper Knees",
        "part_bn": "মাথা / মস্তক ও হাঁটুর উপরিভাগ",
        "part_hi": "सिर का ऊपरी भाग व घुटने",
        "care_en": "Protect from migraines, headaches, sudden head injuries, and vata fatigue; regular scalp oil massage balances prana.",
        "care_bn": "মাথাব্যথা, মাইগ্রেন, চোট-আঘাত ও বায়ুজনিত ক্লান্তি থেকে সাবধান থাকুন; নিয়মিত মস্তকে তেল মর্দন অত্যন্ত শুভ।",
        "care_hi": "सिरदर्द, माइग्रेन व आकस्मिक चोट से बचाव रखें; सिर पर नियमित तेल मालिश प्राणशक्ति संतुलित करती है।",
    },
    {
        "part_en": "Forehead, Eyes & Lower Foot / Ankles",
        "part_bn": "কপাল, চোখ ও পায়ের নিম্নাংশ / গোড়ালি",
        "part_hi": "माथा, आंखें व निचला पैर / टखना",
        "care_en": "Avoid prolonged screen strain; watch ankle sprains and reproductive/pelvic sensitivity (Bharani Appendix rule).",
        "care_bn": "চোখ ও কপালের চাপ কমান এবং পায়ের গোড়ালি মচকানো বা সংবেদনশীলতার বিষয়ে সচেতন থাকুন।",
        "care_hi": "आंखों व माथे का तनाव कम रखें और टखने की मोच या संवेदनशीलता से सतर्क रहें।",
    },
    {
        "part_en": "Eyebrows, Head & Pelvis / Digestive Fire",
        "part_bn": "ভ্রু, মস্তিষ্ক ও পরিপাক অগ্নি (পিত্ত)",
        "part_hi": "भौहें, मस्तक व जठराग्नि (पित्त)",
        "care_en": "Guard against excess pitta heat, acidity, eye inflammation, and sharp objects or burns.",
        "care_bn": "অতিরিক্ত পিত্ত-তাপ, অ্যাসিডিটি, চোখের প্রদাহ এবং আগুন বা ধারালো বস্তু থেকে সতর্ক থাকুন।",
        "care_hi": "अत्यधिक पित्त, एसिडिटी, नेत्र जलन और अग्नि या धारदार वस्तुओं से सावधान रहें।",
    },
    {
        "part_en": "Eyes, Calves & Shins",
        "part_bn": "চোখ ও পায়ের নলা (জঙ্ঘা)",
        "part_hi": "आंखें व पिंडलियां",
        "care_en": "Watch throat mucus, neck stiffness, blood pressure balance, and fluid retention.",
        "care_bn": "গলায় কফ জমা, ঘাড় শক্ত হওয়া ও রক্তচাপ-জল ভারসাম্যের দিকে নজর রাখুন।",
        "care_hi": "गले में कफ, गर्दन की जकड़न व रक्तचाप संतुलन का ध्यान रखें।",
    },
    {
        "part_en": "Nose, Eyebrows & Vocal Chords",
        "part_bn": "নাক, ভ্রু ও কণ্ঠনালী",
        "part_hi": "नाक, भौहें व स्वरयंत्र",
        "care_en": "Prone to sinus sensitivity, nasal allergies, and throat dryness; pranayama strengthens respiratory resistance.",
        "care_bn": "সাইনাস, নাসিকার অ্যালার্জি ও গলার সংবেদনশীলতা হতে পারে; নিয়মিত প্রাণায়াম শ্বাসযন্ত্র সবল রাখে।",
        "care_hi": "साइनस, नाक की एलर्जी और गले की संवेदनशीलता से बचें; प्राणायाम श्वसन तंत्र को बल देता है।",
    },
    {
        "part_en": "Ears, Forehead & Back of Eyes",
        "part_bn": "কান ও চক্ষু-পশ্চাৎ স্নায়ু",
        "part_hi": "कान व नेत्रों के पीछे की नसें",
        "care_en": "Avoid emotional exhaustion, ear-sinus congestion, and erratic sleep cycles; practice grounding breathwork.",
        "care_bn": "মানসিক অবসাদ, কানের সংক্রমণ ও অনিয়মিত ঘুম এড়িয়ে চলুন; গভীর শ্বাস-প্রশ্বাস অনুশীলন করুন।",
        "care_hi": "मानसिक थकान, कान व साइनस संक्रमण और अनियमित नींद से बचें; प्राणायाम करें।",
    },
    {
        "part_en": "Cheeks, Nose Tip, Fingers & Chest",
        "part_bn": "গাল, নাসিকাগ্র, আঙুল ও বক্ষস্থল",
        "part_hi": "गाल, नाक का सिरा, अंगुलियां व वक्ष",
        "care_en": "Nourish lungs, liver wellness, and finger dexterity; balanced warm satvik meals keep kapha harmony.",
        "care_bn": "ফুসফুস, লিভার ও আঙুলের কর্মক্ষমতার যত্ন নিন; সুষম সাত্ত্বিক আহার কফ-দোষ শান্ত রাখে।",
        "care_hi": "फेफड़ों, यकृत व अंगुलियों की देखभाल करें; संतुलित सात्विक भोजन कफ को शांत रखता है।",
    },
    {
        "part_en": "Lips, Philtrum, Mouth & Thorax",
        "part_bn": "ঠোঁট, মুখগহ্বর ও বক্ষ",
        "part_hi": "होंठ, मुख व छाती",
        "care_en": "Care for bronchial sensitivity, hydration of lips/skin, and emotional chest tightness.",
        "care_bn": "শ্বাসনালী, ঠোঁট-ত্বকের আর্দ্রতা ও বক্ষস্থলের যত্ন নিন।",
        "care_hi": "श्वसन तंत्र, होंठों-त्वचा की नमी व हृदय-वक्ष क्षेत्र की देखभाल करें।",
    },
    {
        "part_en": "Chin, Nails, Joints & Lower Spine",
        "part_bn": "চিবুক, নখ ও সন্ধিস্থল",
        "part_hi": "ठुड्डी, नाखून व जोड़",
        "care_en": "Sensitive to toxic foods, allergies, nerve tension, and joint stiffness; keep diet clean and light.",
        "care_bn": "খাবারে অ্যালার্জি, স্নায়বিক চাপ ও গাঁটের ব্যথা থেকে দূরে থাকুন; পরিষ্কার সতেজ খাদ্য গ্রহণ করুন।",
        "care_hi": "भोजन की एलर्जी, नसों के तनाव और जोड़ों के दर्द से सावधान रहें; शुद्ध आहार लें।",
    },
    {
        "part_en": "Neck, Nose & Spine",
        "part_bn": "ঘাড় ও মেরুদণ্ড",
        "part_hi": "गर्दन व मेरुदंड (रीढ़)",
        "care_en": "Maintain upright posture to avoid cervical strain, heart palpitations, and spine tightness.",
        "care_bn": "সোজা ভঙ্গিতে বসে ঘাড় ও মেরুদণ্ডের টান এড়িয়ে চলুন এবং হৃদযন্ত্রের নিয়মিত যত্ন নিন।",
        "care_hi": "सीधी मुद्रा में बैठें ताकि गर्दन व रीढ़ में खिंचाव न हो; हृदय की नियमित देखभाल करें।",
    },
    {
        "part_en": "Right Hand, Forearm & Lips",
        "part_bn": "ডান হাত, বাহু ও ওষ্ঠাধর",
        "part_hi": "दायां हाथ, भुजा व होंठ",
        "care_en": "Avoid excessive cardiac stress, wrist fatigue, and over-indulgence in sweets/stimulants.",
        "care_bn": "হৃদযন্ত্রের ওপর অতিরিক্ত চাপ ও কব্জির ক্লান্তি এড়ান; মিষ্টি ও উত্তেজক খাদ্য পরিমিত নিন।",
        "care_hi": "हृदय पर अतिरिक्त दबाव, कलाई की थकान व अधिक मीठे से बचें।",
    },
    {
        "part_en": "Left Hand, Digestive Tract & Intestines",
        "part_bn": "বাঁ হাত, পাকস্থলী ও অন্ত্র",
        "part_hi": "बायां हाथ, पाचन तंत्र व आंतें",
        "care_en": "Guard lower abdomen, bowel regularity, and left-arm tendon strain.",
        "care_bn": "পেট ও অন্ত্রের সুস্থতা এবং বাঁ হাতের পেশীর যত্ন নিন।",
        "care_hi": "पेट, आंतों के स्वास्थ्य व बाएं हाथ की मांसपेशियों की देखभाल करें।",
    },
    {
        "part_en": "Palms, Hands & Fingers",
        "part_bn": "হাতের তালু, করতল ও আঙুল",
        "part_hi": "हथेली, हाथ व अंगुलियां",
        "care_en": "Watch nervous tremor, hand/wrist repetitive strain, and skin irritation.",
        "care_bn": "স্নায়বিক অস্থিরতা, হাত-কব্জির একটানা পরিশ্রম ও ত্বকের অ্যালার্জি থেকে সতর্ক থাকুন।",
        "care_hi": "हाथों व कलाई की थकान, नसों की कमजोरी और त्वचा की एलर्जी से सावधान रहें।",
    },
    {
        "part_en": "Forehead, Kidneys & Lower Abdomen",
        "part_bn": "কপাল, বৃক্ক (কিডনি) ও তলপেট",
        "part_hi": "मस्तक, गुर्दे व निचला पेट",
        "care_en": "Stay well hydrated for kidney wellness; avoid ulcer-inducing spicy foods and fever spikes.",
        "care_bn": "কিডনি সুস্থ রাখতে পর্যাপ্ত জল পান করুন এবং অতিরিক্ত মশলাদার খাদ্য এড়িয়ে চলুন।",
        "care_hi": "गुर्दों के स्वास्थ्य हेतु पर्याप्त जल पिएं और अत्यधिक मसालेदार भोजन से बचें।",
    },
    {
        "part_en": "Chest Heart, Skin & Respiratory Prana",
        "part_bn": "হৃৎপিণ্ড, ত্বক ও শ্বাসপ্রশ্বাস (প্রাণবায়ু)",
        "part_hi": "हृदय, त्वचा व प्राणवायु (श्वसन)",
        "care_en": "Daily Pranayama (deep breathing) is the prime Swati remedy for lung, skin, and digestive equilibrium.",
        "care_bn": "নিয়মিত প্রাণায়াম স্বাতী নক্ষত্রের শ্রেষ্ঠ প্রতিকার — এটি ফুসফুস, ত্বক ও শ্বাসপ্রশ্বাস সুস্থ রাখে।",
        "care_hi": "नियमित प्राणायाम स्वाति नक्षत्र का सर्वोत्तम उपाय है — यह फेफड़ों व त्वचा को स्वस्थ रखता है।",
    },
    {
        "part_en": "Lower Belly, Breasts & Upper Arms",
        "part_bn": "নাভির নিম্নভাগ, বক্ষ ও বাহুমূল",
        "part_hi": "नाभि का निचला भाग, वक्ष व बांहें",
        "care_en": "Care for pelvic/reproductive health, adrenal exhaustion, and suppressed anger.",
        "care_bn": "তলপেট, হরমোন ভারসাম্য ও চাপা মানসিক উত্তেজনা নিয়ন্ত্রণে রাখুন।",
        "care_hi": "निचले पेट, हार्मोन संतुलन व दबाए गए क्रोध को शांत रखें।",
    },
    {
        "part_en": "Heart, Chest, Stomach & Bowels",
        "part_bn": "হৃৎপিণ্ড, উদর ও পরিপাক অঙ্গ",
        "part_hi": "हृदय, उदर व पाचन अंग",
        "care_en": "Maintain emotional calm to prevent gastric acidity, palpitations, and irregular appetite.",
        "care_bn": "মানসিক শান্তি বজায় রাখলে অম্লতা, বুক ধড়ফড় ও পরিপাক গোলযোগ দূর থাকে।",
        "care_hi": "मानसिक शांति बनाए रखने से एसिडिटी, घबराहट व पाचन गड़बड़ी दूर रहती है।",
    },
    {
        "part_en": "Neck, Reproductive Region & Middle Finger",
        "part_bn": "ঘাড়, প্রজনন অঙ্গ ও মধ্যমা আঙুল",
        "part_hi": "गर्दन, प्रजनन अंग व मध्यमा अंगुली",
        "care_en": "Be mindful of muscular sprains, reproductive checkups, and injuries to middle finger/hands.",
        "care_bn": "পেশীর টান, মধ্যমা আঙুলে চোট এবং প্রজনন স্বাস্থ্যের নিয়মিত যত্ন নিন।",
        "care_hi": "मांसपेशियों में खिंचाव, मध्यमा अंगुली की चोट व प्रजनन स्वास्थ्य पर ध्यान दें।",
    },
    {
        "part_en": "Feet, Hips & Sciatic Nerves",
        "part_bn": "পায়ের পাতা, নিতম্ব ও সায়াটিক স্নায়ু",
        "part_hi": "पैर, कूल्हे व साइटिका नस",
        "care_en": "Prevent lower-back pain, sciatica, numbness in thighs/feet, and damp cold exposure.",
        "care_bn": "কোমরের নিচের ব্যথা, সায়াটিকা ও পায়ের অবশ ভাব এড়াতে ঠান্ডা-স্যাঁতসেঁতে পরিবেশ এড়িয়ে চলুন।",
        "care_hi": "कमर के निचले हिस्से में दर्द, साइटिका व पैरों में सुन्नपन से बचाव रखें।",
    },
    {
        "part_en": "Thighs, Pelvic Joints & Circulation",
        "part_bn": "উরু, শ্রোণী ও রক্তসঞ্চালন",
        "part_hi": "जंघा, श्रोणि व रक्तसंचार",
        "care_en": "Care for sciatic flexibility, fluid retention in thighs/hips, and restful hydration.",
        "care_bn": "উরু ও কোমরের নমনীয়তা বজায় রাখুন এবং শরীরে জল জমার প্রবণতা রোধ করুন।",
        "care_hi": "जंघाओं की लचक बनाए रखें और शरीर में जल संचय न होने दें।",
    },
    {
        "part_en": "Thighs, Knees & Bone Density",
        "part_bn": "উরু, হাঁটু ও অস্থিমজ্জা",
        "part_hi": "जंघा, घुटने व अस्थियां",
        "care_en": "Prioritize calcium/vitamin-D, knee alignment, and gentle bone-strengthening walks.",
        "care_bn": "হাড় ও হাঁটুর শক্তি বাড়াতে ক্যালসিয়াম, রোদ ও নিয়মিত হাঁটার অভ্যাস রাখুন।",
        "care_hi": "हड्डियों व घुटनों की मजबूती के लिए धूप, कैल्शियम व नियमित सैर अपनाएं।",
    },
    {
        "part_en": "Ears, Gait & Knees / Ankles",
        "part_bn": "শ্রবণেন্দ্রিয় (কান), হাঁটু ও গোড়ালি",
        "part_hi": "कान, घुटने व टखने",
        "care_en": "Protect hearing from loud noise, watch skin sensitivity around knees, and practice sound meditation.",
        "care_bn": "উচ্চ শব্দ থেকে কান রক্ষা করুন, হাঁটু-ত্বকের যত্ন নিন এবং মন্ত্র/নাদ ধ্যান করুন।",
        "care_hi": "तेज शोर से कानों की रक्षा करें, घुटनों-त्वचा की देखभाल व नाद ध्यान करें।",
    },
    {
        "part_en": "Backbone, Knee Joints & Ankles",
        "part_bn": "মেরুদণ্ড, হাঁটুর সন্ধি ও পায়ের গাঁট",
        "part_hi": "रीढ़, घुटनों व पैरों के जोड़",
        "care_en": "Guard against ankle swelling, high blood pressure spikes, and iron/circulation fatigue.",
        "care_bn": "পায়ের গাঁট ফোলা, রক্তচাপ বৃদ্ধি ও রক্তাল্পতা থেকে সাবধান থাকুন।",
        "care_hi": "टखनों की सूजन, रक्तचाप व रक्त की कमी (एनीमिया) से सावधान रहें।",
    },
    {
        "part_en": "Right Thigh, Chin & Circulatory Vessels",
        "part_bn": "ডান উরু, চিবুক ও ধমনী-স্নায়ু",
        "part_hi": "दायीं जंघा, ठुड्डी व रक्तवाहिनियां",
        "care_en": "Prioritize cardiovascular recovery, pure herbal detox, restorative sleep, and calm nervous rhythm.",
        "care_bn": "হৃৎ-ধমনী সুস্থ রাখতে পরিমিত ঘুম, ভেষজ ডিটক্স ও স্নায়ুর বিশ্রাম অত্যন্ত জরুরি।",
        "care_hi": "हृदय व नसों के स्वास्थ्य हेतु पूरी नींद, आयुर्वेदिक शुद्धिकरण व मानसिक विश्राम आवश्यक है।",
    },
    {
        "part_en": "Ribs, Sides of Body & Left Thigh / Ankles",
        "part_bn": "পাঁজর, পার্শ্বদেশ ও বাঁ উরু/গোড়ালি",
        "part_hi": "पसलियां, शरीर के पार्श्व भाग व बायीं जंघा",
        "care_en": "Watch ankle swelling, liver heat, cold extremities, and blood-sugar balance.",
        "care_bn": "গোড়ালি ফোলা, লিভারের তাপ, হাত-পা ঠান্ডা হওয়া ও রক্তে শর্করার মাত্রা নজরে রাখুন।",
        "care_hi": "टखनों की सूजन, लिवर की गर्मी, हाथ-पैर ठंडे होना व मधुमेह नियंत्रण पर ध्यान दें।",
    },
    {
        "part_en": "Sides of Ribs, Shins & Feet",
        "part_bn": "পাঁজরের পাশ, জঙ্ঘা ও পদতল",
        "part_hi": "पसलियां, पिंडलियां व पैर के तलवे",
        "care_en": "Guard against fluid retention, varicose sensitivity, hernias, and sleep fatigue.",
        "care_bn": "পায়ে জল জমা, শিরা-উপশিরার চাপ ও অনিদ্রাজনিত ক্লান্তি এড়িয়ে চলুন।",
        "care_hi": "पैरों में सूजन, नसों के दबाव व अनिद्रा की थकान से बचाव रखें।",
    },
    {
        "part_en": "Feet, Toes, Abdomen & Lymphatic Immunity",
        "part_bn": "পায়ের পাতা, আঙুল ও রোগপ্রতিরোধ ক্ষমতা",
        "part_hi": "पैर, पंजों व रोग प्रतिरोधक क्षमता",
        "care_en": "Protect delicate feet/toes, wear supportive footwear, and keep lymphatic circulation active.",
        "care_bn": "পায়ের পাতা ও আঙুলের চোট এড়াতে আরামদায়ক জুতো পরুন এবং লিম্ফ্যাটিক সঞ্চালন সক্রিয় রাখুন।",
        "care_hi": "पैरों व पंजों की सुरक्षा के लिए आरामदायक जूते पहनें और रोग प्रतिरोधक क्षमता बढ़ाएं।",
    },
]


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


def compute_panchak_pair(
    birth_moon_lon: float,
    birth_weekday_idx: int,  # Sunday = 0 .. Saturday = 6
    transit_moon_lon: float,
    transit_weekday_idx: int,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute both Natal Moon Panchak and Today's Transit Panchak reusing daily_horoscope._calculate_panchak."""
    natal_obj = _calculate_panchak(birth_moon_lon % 360.0, birth_weekday_idx % 7, lang)  # type: ignore[arg-type]
    today_obj = _calculate_panchak(transit_moon_lon % 360.0, transit_weekday_idx % 7, lang)  # type: ignore[arg-type]
    natal = natal_obj.model_dump()
    today = today_obj.model_dump()
    natal["panchak_type_local"] = (
        natal["panchak_type_bn"] if lang == "bn" else natal["panchak_type_hi"] if lang == "hi" else natal["panchak_type"]
    )
    natal["description_local"] = (
        natal["description_bn"] if lang == "bn" else natal["description_hi"] if lang == "hi" else natal["description"]
    )
    today["panchak_type_local"] = (
        today["panchak_type_bn"] if lang == "bn" else today["panchak_type_hi"] if lang == "hi" else today["panchak_type"]
    )
    today["description_local"] = (
        today["description_bn"] if lang == "bn" else today["description_hi"] if lang == "hi" else today["description"]
    )
    return {"natal": natal, "today": today}


def compute_abhijit_and_kalachakra(
    *,
    moon_lon: float,
    birth_dt: datetime,
    now_dt: datetime,
    lang: str = "en",
) -> dict[str, Any]:
    """Compute 28-Star Abhijit check, 108y Ashtottari Dasha balance & BPHS Kalachakra Deha/Jeeva."""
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
        "abhijit_span_label": "276°40' – 280°53'20\" (Capricorn / Makara)",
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
        "ashtottari_balance_planet": ash.get("balance_planet_local") or ash.get("balance_planet"),
        "ashtottari_balance_text": ash["balance_text"],
        "ashtottari_active_lord": active_ash["lord_local"] if active_ash else ash.get("balance_planet_local"),
    }


def compute_30_day_tara_calendar(
    swe_module: Any,
    sidm_constant: int,
    birth_nak_idx: int,
    now_utc: datetime,
    tz_offset_hours: float,
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Compute next 30 days' Moon Nakshatra, Tara Bala (1-9), and Panchak status in selected ayanamsa."""
    rows: list[dict[str, Any]] = []
    nak_span = 360.0 / 27.0
    calc_flags = swe_module.FLG_SIDEREAL | swe_module.FLG_SPEED

    prev_mode = swe_module.current_sid_mode()[0] if hasattr(swe_module, "current_sid_mode") else swe_module.SIDM_LAHIRI
    try:
        swe_module.set_sid_mode(sidm_constant)
        # Step day 0..29 around local midday (12:00 local -> subtract tz_offset_hours for UT)
        local_today = (now_utc + timedelta(hours=tz_offset_hours)).date()
        for day_offset in range(30):
            target_date = local_today + timedelta(days=day_offset)
            # Python weekday(): Monday=0..Sunday=6 -> Sunday=0..Saturday=6
            weekday_sun0 = (target_date.weekday() + 1) % 7
            noon_utc_hour = 12.0 - tz_offset_hours
            # Handle wrap cleanly via timedelta on datetime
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
            step = ((c_nak - birth_nak_idx) % 9) + 1
            t_info = TARA_NAMES[step - 1]
            c_meta = NAKSHATRAS_MASTER[c_nak]

            panchak = _calculate_panchak(m_lon, weekday_sun0, lang)  # type: ignore[arg-type]
            wd = _WEEKDAY_NAMES[weekday_sun0]

            rows.append({
                "date_iso": target_date.strftime("%Y-%m-%d"),
                "date_label": target_date.strftime("%d %b"),
                "weekday_en": wd[0],
                "weekday_bn": wd[1],
                "weekday_hi": wd[2],
                "moon_nakshatra_index": c_nak,
                "moon_nakshatra_en": c_meta["name_en"],
                "moon_nakshatra_bn": c_meta["name_bn"],
                "moon_nakshatra_hi": c_meta["name_hi"],
                "tara_step": step,
                "tara_name_en": t_info["name_en"],
                "tara_name_bn": t_info["name_bn"],
                "tara_name_hi": t_info["name_hi"],
                "is_auspicious": bool(t_info["is_auspicious"]),
                "is_panchak": panchak.is_panchak,
                "panchak_type_en": panchak.panchak_type,
                "panchak_type_bn": panchak.panchak_type_bn,
                "panchak_type_hi": panchak.panchak_type_hi,
            })
    finally:
        swe_module.set_sid_mode(prev_mode)

    return rows


def compute_namakshar_sound_insight(namakshar_en: str, lang: str = "en") -> dict[str, Any] | None:
    """Connect the native's Pada Namakshar initial syllable to the Vedic Name-Sound canon."""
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
    return {
        "syllable": raw,
        "initial_letter": first_alpha,
        "ruling_graha_en": data_en.get("ruling_graha", ""),
        "ruling_graha_bn": data_bn.get("ruling_graha", ""),
        "ruling_graha_hi": data_hi.get("ruling_graha", ""),
        "sound_element_en": data_en.get("sound_element", ""),
        "sound_element_bn": data_bn.get("sound_element", ""),
        "sound_element_hi": data_hi.get("sound_element", ""),
        "direction_affinity_en": data_en.get("direction_affinity", ""),
        "direction_affinity_bn": data_bn.get("direction_affinity", ""),
        "direction_affinity_hi": data_hi.get("direction_affinity", ""),
        "archetype_title_en": data_en.get("archetype_title", ""),
        "archetype_title_bn": data_bn.get("archetype_title", ""),
        "archetype_title_hi": data_hi.get("archetype_title", ""),
        "vastu_tip_en": data_en.get("vastu_bedroom_rule", ""),
        "vastu_tip_bn": data_bn.get("vastu_bedroom_rule", ""),
        "vastu_tip_hi": data_hi.get("vastu_bedroom_rule", ""),
        "ruling_graha_local": active.get("ruling_graha", ""),
        "sound_element_local": active.get("sound_element", ""),
        "archetype_title_local": active.get("archetype_title", ""),
        "vastu_tip_local": active.get("vastu_bedroom_rule", ""),
    }


def compute_other_planet_nakshatras(
    *,
    asc_nak_idx: int,
    facts: dict[str, Any],
    moon_nak_idx: int,
    lang: str = "en",
) -> list[dict[str, Any]]:
    """Evaluate client Saptarishis & classical techniques for Ascendant & other occupied Nakshatras."""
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
            "techniques": rules_list[:4],
        })

    return results
