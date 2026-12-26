"""Bhrigu Nandi Nadi (BNN) Natal & Medical Astrology Deterministic Engine.

Implements all verified BNN natal combinations, directional house links
(1-5-9 trine, 2nd next, 12th previous, 7th opposite, 3/11 support, Paap-Kartari,
Rahu-Ketu axis placement), retrograde past-karma rules, and planet/sign medical
diagnostics codified in `Resource Documents/BNN-NAADI-CANON.md` across all 8
domains in English (`en`), Bengali (`bn`), and Hindi (`hi`).
"""

from __future__ import annotations

import contextlib
from typing import Any

SIGNS_EN = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
SIGNS_BN = [
    "মেষ", "বৃষ", "মিথুন", "কর্কট", "সিংহ", "কন্যা",
    "তুলা", "বৃশ্চিক", "ধনু", "মকর", "কুম্ভ", "মীন",
]
SIGNS_HI = [
    "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
    "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन",
]

PLANET_EN_TO_BN = {
    "Sun": "সূর্য", "Moon": "চন্দ্র", "Mars": "মঙ্গল", "Mercury": "বুধ",
    "Jupiter": "বৃহস্পতি", "Venus": "শুক্র", "Saturn": "শনি",
    "Rahu": "রাহু", "Ketu": "কেতু",
}
PLANET_EN_TO_HI = {
    "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
    "Jupiter": "गुरु", "Venus": "शुक्र", "Saturn": "शनि",
    "Rahu": "राहु", "Ketu": "केतु",
}

DUAL_SIGNS = frozenset({3, 6, 9, 12})       # Gemini, Virgo, Sagittarius, Pisces
MOVABLE_SIGNS = frozenset({1, 4, 7, 10})   # Aries, Cancer, Libra, Capricorn
MALEFICS = ("Saturn", "Rahu", "Ketu", "Sun", "Mars")
MEDICAL_CRITICAL_HOUSES: dict[str, tuple[int, ...]] = {
    "Sun": (6, 7, 8),
    "Moon": (6, 8, 9, 12),
    "Mars": (4, 6, 8),
    "Mercury": (6, 8, 12),
    "Jupiter": (1, 6, 8),
    "Venus": (6, 8),
    "Saturn": (6, 8),
    "Rahu": (2, 6, 9, 12),
    "Ketu": (1, 6, 8),
}


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    if lang == "bn":
        return bn
    if lang == "hi":
        return hi
    return en


def _p(name: str, lang: str) -> str:
    if lang == "bn":
        return PLANET_EN_TO_BN.get(name, name)
    if lang == "hi":
        return PLANET_EN_TO_HI.get(name, name)
    return name


def _s(sign_num: int, lang: str) -> str:
    idx = (sign_num - 1) % 12
    if lang == "bn":
        return SIGNS_BN[idx]
    if lang == "hi":
        return SIGNS_HI[idx]
    return SIGNS_EN[idx]


def _rel(ref_sign: int, target_sign: int) -> int:
    """1-based zodiacal house distance from ref_sign to target_sign (1..12)."""
    return ((target_sign - ref_sign) % 12) + 1


def _trine(a: int, b: int) -> bool:
    return _rel(a, b) in (1, 5, 9)


def _bnn_strong(a: int, b: int) -> bool:
    return _rel(a, b) in (1, 5, 7, 9)


def _bnn_connected(a: int, b: int) -> bool:
    return _rel(a, b) in (1, 2, 5, 7, 9, 12)


def _progeny_connected(a: int, b: int) -> bool:
    return _rel(a, b) in (1, 2, 3, 5, 7, 9, 11)


def _paap_kartari(target: str, signs: dict[str, int]) -> tuple[list[str], list[str]]:
    """Checks if malefics hem `target` in both 12th and 2nd signs from it."""
    t_sign = signs.get(target)
    if not t_sign:
        return [], []
    prev_sign = ((t_sign - 2) % 12) + 1
    next_sign = (t_sign % 12) + 1
    prev_m = [m for m in MALEFICS if m != target and signs.get(m) == prev_sign]
    next_m = [m for m in MALEFICS if m != target and signs.get(m) == next_sign]
    return (prev_m, next_m) if (prev_m and next_m) else ([], [])


def _extract_chart_maps(
    d1_planets: list[Any],
    raw_planets: dict[str, Any] | None,
) -> tuple[dict[str, int], dict[str, int], dict[str, float], set[str]]:
    signs: dict[str, int] = {}
    houses: dict[str, int] = {}
    lons: dict[str, float] = {}
    retro: set[str] = set()

    for p in d1_planets or []:
        name = p.get("name", "") if isinstance(p, dict) else getattr(p, "name", "")
        if not name or name == "Asc":
            continue
        s_num = p.get("sign_num", 0) if isinstance(p, dict) else getattr(p, "sign_num", 0)
        h_num = p.get("house_num", 0) if isinstance(p, dict) else getattr(p, "house_num", 0)
        is_ret = p.get("is_retrograde", False) if isinstance(p, dict) else getattr(p, "is_retrograde", False)
        raw_lon = (
            p.get("longitude") if isinstance(p, dict) else getattr(p, "longitude", None)
        )
        raw_deg = (
            (p.get("degree_in_sign") or p.get("degree") or p.get("deg"))
            if isinstance(p, dict)
            else (
                getattr(p, "degree_in_sign", None)
                or getattr(p, "degree", None)
                or getattr(p, "deg", None)
            )
        )
        try:
            s_i = int(s_num)
            h_i = int(h_num)
        except (TypeError, ValueError):
            continue
        if 1 <= s_i <= 12:
            signs[name] = s_i
            if raw_lon is not None:
                with contextlib.suppress(TypeError, ValueError):
                    lons[name] = float(raw_lon) % 360.0
            elif raw_deg is not None:
                with contextlib.suppress(TypeError, ValueError):
                    lons[name] = ((s_i - 1) * 30.0 + float(raw_deg)) % 360.0
        if 1 <= h_i <= 12:
            houses[name] = h_i
        if is_ret:
            retro.add(name)

    if raw_planets:
        for name, pdata in raw_planets.items():
            if not isinstance(pdata, dict):
                continue
            if "lon" in pdata:
                with contextlib.suppress(TypeError, ValueError):
                    lons[name] = float(pdata["lon"]) % 360.0
            if pdata.get("is_retrograde"):
                retro.add(name)

    return signs, houses, lons, retro


# ---------------------------------------------------------------------------
# Sign-wise medical profiles (MEDICAL ASTRO 1.pdf)
# ---------------------------------------------------------------------------
_MEDICAL_SIGNS: dict[int, tuple[str, str, str]] = {
    1: (
        "Aries: Brain, face, upper jaw, head injury sensitivity, headaches & mental stress.",
        "মেষ: মস্তিষ্ক, মুখমণ্ডল, ওপরের চোয়াল, মাথায় চোটের প্রবণতা, মাথাব্যথা ও মানসিক চাপ।",
        "मेष: मस्तिष्क, चेहरा, ऊपरी जबड़ा, सिर की चोट की आशंका, सिरदर्द व मानसिक तनाव।",
    ),
    2: (
        "Taurus: Throat, voice, lips, neck, food pipe, thyroid, immunity & blood sugar care.",
        "বৃষ: গলা, কণ্ঠস্বর, ঠোঁট, ঘাড়, খাদ্যনালী, থাইরয়েড, রোগপ্রতিরোধ ও ডায়াবেটিস সতর্কতা।",
        "वृषभ: गला, कंठ, होंठ, गर्दन, आहार-नली, थायरॉइड, रोग-प्रतिरोधक क्षमता व मधुमेह सावधानी।",
    ),
    3: (
        "Gemini: Lungs, hands & arms, skin, nervous system, shoulder bones; eat on schedule & moderate spicy food.",
        "মিথুন: ফুসফুস, দুই হাত ও বাহু, ত্বক, স্নায়ুতন্ত্র, কাঁধের হাড়; সময়মতো খাবার ও ঝাল-মশলা নিয়ন্ত্রণ রাখুন।",
        "मिथुन: फेफड़े, दोनों हाथ व भुजाएं, त्वचा, तंत्रिका तंत्र, कंधे; समय पर भोजन व मसालेदार भोजन से बचें।",
    ),
    4: (
        "Cancer: Stomach, chest/breast, hydration balance, skin rashes, digestion & emotional cravings.",
        "কর্কট: পাকস্থলী, বুক, জলের অভাব (হাইড্রেশন), ত্বকের র‍্যাশ, হজম ও আবেগজনিত আসক্তি নিয়ন্ত্রণ।",
        "कर्क: पेट, वक्ष/छाती, जल की कमी, त्वचा संबंधी समस्याएं, पाचन शक्ति व मानसिक आसक्ति सावधानी।",
    ),
    5: (
        "Leo: Heart, blood sugar, allergies; avoid eating too fast or drinking excess water immediately with Saturn link.",
        "সিংহ: হৃৎপিণ্ড, রক্তে শর্করা, অ্যালার্জি; তাড়াহুড়ো করে খাওয়া বা শনির প্রভাবে অতিরিক্ত জলপান নিয়ন্ত্রণ।",
        "सिंह: हृदय, शुगर, एलर्जी; जल्दी-जल्दी भोजन न करें व शनि योग होने पर पानी-खानपान संतुलित रखें।",
    ),
    6: (
        "Virgo: Fingers, nerve compression, lower spinal cord, digestive/thyroid infections.",
        "কন্যা: হাতের আঙুল, স্নায়ু চাপা পড়া, নিচের মেরুদণ্ড, হজম ও থাইরয়েড সংক্রমণ সতর্কতা।",
        "कन्या: हाथ की उंगलियां, नसों का दबना, निचली रीढ़, पाचन व संक्रमण संबंधी सावधानी।",
    ),
    7: (
        "Libra: Kidneys, skin, lower belly discomfort, uric acid, legs & reproductive balance; keep regular meal timings.",
        "তুলা: কিডনি, ত্বক, পেটের নিচের অংশ, ইউরিক অ্যাসিড, পা ও প্রজনন স্বাস্থ্য; নিয়মিত সময়ে আহার করুন।",
        "तुला: किडनी, त्वचा, पेट दर्द, यूरिक एसिड, पैर व प्रजनन स्वास्थ्य; भोजन सही समय पर करें।",
    ),
    8: (
        "Scorpio: Appendix, nose, reproductive organs, piles, stress & boils; seniors should eat light small meals and avoid addictions.",
        "বৃশ্চিক: অ্যাপেন্ডিক্স, নাক, গোপন অঙ্গ, পাইলস, স্ট্রেস ও ফোঁড়া; প্রবীণরা অল্প করে সহজপাচ্য আহার করুন।",
        "वृश्चिक: अपेंडिक्स, नाक, गुप्त अंग, बवासीर, तनाव व फोड़े; बुजुर्ग थोड़ा-थोड़ा भोजन लें व व्यसन से बचें।",
    ),
    9: (
        "Sagittarius: Hips, nerves, joint swelling, arthritis, lungs/overweight & food pipe care.",
        "ধনু: নিতম্ব (Hips), স্নায়ু, গাঁটে ফোলা, আর্থ্রাইটিস, শ্বাসযন্ত্র, ওজন ও খাদ্যনালীর যত্ন।",
        "धनु: कूल्हे, नसें, जोड़ों की सूजन, गठिया, श्वसन तंत्र, वजन व आहार-नली की देखभाल।",
    ),
    10: (
        "Capricorn: Knees, joints, mood/fatigue, acidity, arthritis, hair/nails & cold extremities.",
        "মকর: হাঁটু, সমস্ত গাঁট (Joints), অবসাদ, অ্যাসিডিটি, আর্থ্রাইটিস, চুল/নখ ও হাত-পায়ে ঠান্ডা অনুভব।",
        "मकर: घुटने, सभी जोड़, अवसाद/कमजोरी, एसिडिटी, गठिया, बाल/नाखून व हाथ-पैर ठंडे पड़ना।",
    ),
    11: (
        "Aquarius: Blood circulation, red/white blood count, ankle/heel injuries; moderate tea/coffee intake.",
        "কুম্ভ: রক্ত সঞ্চালন, রক্তকণিকার ভারসাম্য, গোড়ালি/পায়ে চোট ও অতিরিক্ত চা-কফি পানের প্রবণতা।",
        "कुंभ: रक्त संचार, रक्त कोशिका संतुलन, पैर/एड़ी में चोट व अत्यधिक चाय-कॉफी की आदत नियंत्रण।",
    ),
    12: (
        "Pisces: Joint ache, feet/leg disorders & lower-back/waist pain vigilance.",
        "মীন: গাঁটের ব্যথা, পা ও পায়ের পাতার সমস্যা এবং কোমরের নিচের ব্যথা থেকে সতর্কতা।",
        "मीन: जोड़ों का दर्द, पैरों के विकार व कमर दर्द से विशेष सावधानी।",
    ),
}

_MEDICAL_PLANETS: dict[str, tuple[str, str, str]] = {
    "Sun": (
        "Sun medical vigilance (H6/7/8 or Saturn/Rahu/Ketu link): monitor digestion, stomach/intestine acidity, BP stability, immunity, migraine & eye care.",
        "সূর্যের চিকিৎসা সতর্কতা (৬/৭/৮ ভাব বা শনি/রাহু/কেতু যোগ): হজম, পাকস্থলী-অ্যাসিডিটি, রক্তচাপ, রোগপ্রতিরোধ, মাইগ্রেন ও চোখের যত্ন নিন।",
        "सूर्य चिकित्सा सावधानी (6/7/8 भाव या शनि/राहु/केतु योग): पाचन, पेट-एसिडिटी, बीपी, रोग-प्रतिरोधक क्षमता, माइग्रेन व नेत्र का ध्यान रखें।",
    ),
    "Moon": (
        "Moon medical vigilance (H6/8/9/12 or Saturn/Rahu/Ketu link): guard sleep rhythm, chest/lungs/phlegm sensitivity, fearfulness & emotional calm.",
        "চন্দ্রের চিকিৎসা সতর্কতা (৬/৮/৯/১২ ভাব বা শনি/রাহু/কেতু যোগ): ঘুমের ছন্দ, বুক-ফুসফুস-কফ প্রবণতা, ভয় ও মানসিক প্রশান্তির যত্ন নিন।",
        "चंद्र चिकित्सा सावधानी (6/8/9/12 भाव या शनि/राहु/केतु योग): नींद, छाती/फेफड़े/कफ, डर व मानसिक शांति का विशेष ध्यान रखें।",
    ),
    "Mars": (
        "Mars medical vigilance (H4/6/8 or Saturn/Rahu/Ketu link): monitor blood pressure, inflammation/boils, injury safety, kidney stone & joint stiffness (PCOD care for women).",
        "মঙ্গলের চিকিৎসা সতর্কতা (৪/৬/৮ ভাব বা শনি/রাহু/কেতু যোগ): রক্তচাপ, ত্বক/ফোঁড়া, চোট-আঘাত, কিডনি স্টোন ও গাঁটের ব্যথা (নারীদের হরমোন/PCOD) সামলে চলুন।",
        "मंगल चिकित्सा सावधानी (4/6/8 भाव या शनि/राहु/केतु योग): रक्तचाप, फोड़े-फुंसी, चोट, किडनी स्टोन व जोड़ों के दर्द (महिलाओं में PCOD) से सावधान रहें।",
    ),
    "Mercury": (
        "Mercury medical vigilance (H6/8/12 or Rahu/Ketu/Moon link): protect nerves against burnout, hair fall, dental care, ulcers & olfactory clarity.",
        "বুধের চিকিৎসা সতর্কতা (৬/৮/১২ ভাব বা রাহু/কেতু/চন্দ্র যোগ): স্নায়বিক চাপ, চুল পড়া, দাঁতের যত্ন ও গ্যাস্ট্রিক আলসার প্রতিরোধ করুন।",
        "बुध चिकित्सा सावधानी (6/8/12 भाव या राहु/केतु/चंद्र योग): नर्वस ब्रेकडाउन/तनाव, बाल झड़ना, दांत व अल्सर से बचाव रखें।",
    ),
    "Jupiter": (
        "Jupiter medical vigilance (H1/6/8): guard breathing/lungs, liver & bladder function, neck/back posture & metabolic weight.",
        "বৃহস্পতির চিকিৎসা সতর্কতা (১/৬/৮ ভাব): শ্বাসযন্ত্র-ফুসফুস, লিভার ও মূত্রথলি, ঘাড়-পিঠের ব্যথা ও ওজন নিয়ন্ত্রণে রাখুন।",
        "गुरु चिकित्सा सावधानी (1/6/8 भाव): श्वसन/फेफड़े, लिवर व मूत्राशय, गर्दन-पीठ दर्द व वजन नियंत्रण पर ध्यान दें।",
    ),
    "Venus": (
        "Venus medical vigilance (H6/8): monitor kidneys, gallbladder stones, reproductive vitality, period regularity & thumb joint pain.",
        "শুক্রের চিকিৎসা সতর্কতা (৬/৮ ভাব): কিডনি, পিত্তথলির পাথর (GB stone), প্রজনন স্বাস্থ্য, ঋতুচক্রের ভারসাম্য ও বুড়ো আঙুলের ব্যথার যত্ন নিন।",
        "शुक्र चिकित्सा सावधानी (6/8 भाव): किडनी, गॉलब्लैडर स्टोन, प्रजनन स्वास्थ्य, मासिक धर्म व अंगूठे के दर्द की देखभाल करें।",
    ),
    "Saturn": (
        "Saturn chronic-prolongation rule: Saturn alone only causes aches, but in H6/8 conjunct another planet it prolongs that planet's recovery — stay patient and consistent with treatment.",
        "শনির দীর্ঘস্থায়ী প্রভাব সূত্র: একা শনি কেবল শরীরের ব্যথা দেয়, তবে ৬ষ্ঠ/৮ম ভাবে অন্য গ্রহের সাথে যুক্ত হলে সেই রোগ দীর্ঘায়িত করে — তাই চিকিৎসায় নিয়মিত থাকুন।",
        "शनि दीर्घकालिक नियम: अकेला शनि केवल दर्द देता है, पर 6/8वें भाव में किसी ग्रह के साथ मिलने पर उस रोग को लंबा खींचता है — उपचार नियमित रखें।",
    ),
    "Rahu": (
        "Rahu medical vigilance (H2/6/9/12 or conjunct benefic): watch sudden allergies, anxiety/sleep issues and protect any conjunct planet's organ.",
        "রাহুর চিকিৎসা সতর্কতা (২/৬/৯/১২ ভাব বা শুভগ্রহ যুতি): অ্যালার্জি, অবসাদ-ঘুমের সমস্যা ও সাথে থাকা গ্রহের অঙ্গের অতিরিক্ত যত্ন নিন।",
        "राहु चिकित्सा सावधानी (2/6/9/12 भाव या देव-ग्रह युति): एलर्जी, डिप्रेशन/नींद की समस्या व युत ग्रह के अंग की रक्षा करें।",
    ),
    "Ketu": (
        "Ketu medical vigilance (H1/6/8): monitor blockages, hair fall, nerve tingling, hernia/urinary comfort & breathing ease.",
        "কেতুর চিকিৎসা সতর্কতা (১/৬/৮ ভাব): শরীরে ব্লকেজ, চুল পড়া, স্নায়বিক দুর্বলতা, মূত্রনালী/হার্নিয়া ও শ্বাসপ্রশ্বাসের যত্ন নিন।",
        "केतु चिकित्सा सावधानी (1/6/8 भाव): ब्लॉकेज, बाल झड़ना, नसों के विकार, हर्निया/मूत्र मार्ग व सांस की तकलीफ से सावधान रहें।",
    ),
}

_DIRECTION_MAP = {
    1: ("East (Australia / Japan / Singapore / East Wing)", "পূর্ব দিক (অস্ট্রেলিয়া / জাপান / সিঙ্গাপুর)", "पूर्व दिशा (ऑस्ट्रेलिया / जापान / सिंगापुर)"),
    5: ("East (Australia / Japan / Singapore / East Wing)", "পূর্ব দিক (অস্ট্রেলিয়া / জাপান / সিঙ্গাপুর)", "पूर्व दिशा (ऑस्ट्रेलिया / जापान / सिंगापुर)"),
    9: ("East (Australia / Japan / Singapore / East Wing)", "পূর্ব দিক (অস্ট্রেলিয়া / জাপান / सिंगापुर)", "पूर्व दिशा (ऑस्ट्रेलिया / जापान / सिंगापुर)"),
    3: ("West (USA / UK / Canada / West Wing)", "পশ্চিম দিক (USA / UK / কানাডা)", "पश्चिम दिशा (USA / UK / कनाडा)"),
    7: ("West (USA / UK / Canada / West Wing)", "পশ্চিম দিক (USA / UK / কানাডা)", "पश्चिम दिशा (USA / UK / कनाडा)"),
    11: ("West (USA / UK / Canada / West Wing)", "পশ্চিম দিক (USA / UK / কানাডা)", "पश्चिम दिशा (USA / UK / कनाडा)"),
    4: ("North (Northern Europe / Scandinavia / Russia / North Wing)", "উত্তর দিক (উত্তর ইউরোপ / রাশিয়া)", "उत्तर दिशा (उत्तरी यूरोप / रूस)"),
    8: ("North (Northern Europe / Scandinavia / Russia / North Wing)", "উত্তর দিক (উত্তর ইউরোপ / রাশিয়া)", "उत्तर दिशा (उत्तरी यूरोप / रूस)"),
    12: ("North (Northern Europe / Scandinavia / Russia / North Wing)", "উত্তর দিক (উত্তর ইউরোপ / রাশিয়া)", "उत्तर दिशा (उत्तरी यूरोप / रूस)"),
    2: ("South / Southern Industrial Hubs", "দক্ষিণ দিক / দক্ষিণ বাণিজ্য কেন্দ্র", "दक्षिण दिशा / दक्षिणी केंद्र"),
    6: ("South / Southern Industrial Hubs", "দক্ষিণ দিক / দক্ষিণ বাণিজ্য কেন্দ্র", "दक्षिण दिशा / दक्षिणी केंद्र"),
    10: ("South / Southern Industrial Hubs", "দক্ষিণ দিক / দক্ষিণ বাণিজ্য কেন্দ্র", "दक्षिण दिशा / दक्षिणी केंद्र"),
}

_PROP_SIGN_DIR = {
    1: ("East", "পূর্ব", "पूर्व"), 5: ("East", "পূর্ব", "पूर्व"), 9: ("East", "পূর্ব", "पूर्व"),
    2: ("South", "দক্ষিণ", "दक्षिण"), 6: ("South", "দক্ষিণ", "दक्षिण"), 10: ("South", "দক্ষিণ", "दक्षिण"),
    3: ("West", "পশ্চিম", "पश्चिम"), 7: ("West", "পশ্চিম", "पश्चिम"), 11: ("West", "পশ্চিম", "पश्चिम"),
    4: ("North", "উত্তর", "उत्तर"),
    8: ("North", "উত্তর", "उत्तर"),
    12: ("North", "উত্তর", "उत्तर"),
}


_SIGN_LORD_NUM: dict[int, str] = {
    1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
    7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
}
_OWN_SIGNS_SEVEN: dict[str, tuple[int, ...]] = {
    "Sun": (5,), "Moon": (4,), "Mars": (1, 8), "Mercury": (3, 6),
    "Jupiter": (9, 12), "Venus": (2, 7), "Saturn": (10, 11),
}


def _compute_degree_and_parivartana(
    signs: dict[str, int],
    lons: dict[str, float],
    retro: set[str],
    lang: str,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Build BNN same-sign/zodiac degree order (Behind / Forward) and Rashi Parivartana list."""
    by_sign: dict[int, list[tuple[float, str]]] = {}
    for pl, sg in signs.items():
        deg_in = (lons[pl] % 30.0) if pl in lons else 15.0
        by_sign.setdefault(sg, []).append((deg_in, pl))

    deg_rows: list[dict[str, Any]] = []
    for pl in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        sg = signs.get(pl, 0)
        if not sg:
            continue
        deg_val = round((lons[pl] % 30.0) if pl in lons else 15.0, 2)
        group = sorted(by_sign.get(sg, []), key=lambda x: x[0])
        names_sorted = [g[1] for g in group]
        idx_in = names_sorted.index(pl) if pl in names_sorted else -1
        behind = names_sorted[idx_in - 1] if idx_in > 0 else ""
        forward = names_sorted[idx_in + 1] if 0 <= idx_in < len(names_sorted) - 1 else ""
        prev_sign_pls = [g[1] for g in sorted(by_sign.get(((sg - 2) % 12) + 1, []), key=lambda x: -x[0])]
        next_sign_pls = [g[1] for g in sorted(by_sign.get((sg % 12) + 1, []), key=lambda x: x[0])]
        behind_eff = behind or (prev_sign_pls[0] if prev_sign_pls else "")
        forward_eff = forward or (next_sign_pls[0] if next_sign_pls else "")
        deg_rows.append({
            "planet": pl,
            "planet_local": _p(pl, lang),
            "sign_num": sg,
            "sign_local": _s(sg, lang),
            "degree_in_sign": deg_val,
            "is_retrograde": pl in retro,
            "behind_planet": behind_eff,
            "behind_planet_local": _p(behind_eff, lang) if behind_eff else "—",
            "forward_planet": forward_eff,
            "forward_planet_local": _p(forward_eff, lang) if forward_eff else "—",
            "direction_note": _pick(
                lang,
                f"Retrograde link turns backward toward {behind_eff or 'earlier karma'}" if (pl in retro) else f"Advances toward {forward_eff or 'next sign'}",
                f"বক্রী গতিতে {(_p(behind_eff, 'bn') if behind_eff else 'পূর্ববর্তী')} ভাবের কর্ম সক্রিয়" if (pl in retro) else f"অগ্রগামী গতিতে {(_p(forward_eff, 'bn') if forward_eff else 'পরবর্তী')} ভাবের ফল দিচ্ছে",
                f"वक्री होने से पीछे {(_p(behind_eff, 'hi') if behind_eff else 'पूर्व')} कर्म सक्रिय" if (pl in retro) else f"अग्रगामी दिशा में {(_p(forward_eff, 'hi') if forward_eff else 'अगले')} ग्रह से जुड़ता है",
            ),
        })

    parivartanas: list[dict[str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for p1 in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        s1 = signs.get(p1, 0)
        if not s1:
            continue
        l1 = _SIGN_LORD_NUM.get(s1, "")
        if not l1 or l1 == p1:
            continue
        s2 = signs.get(l1, 0)
        if s2 and _SIGN_LORD_NUM.get(s2) == p1:
            pair = tuple(sorted((p1, l1)))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            parivartanas.append({
                "planets": f"{pair[0]} <-> {pair[1]}",
                "planets_local": f"{_p(pair[0], lang)} <-> {_p(pair[1], lang)}",
                "signs_local": f"{_s(signs[pair[0]], lang)} <-> {_s(signs[pair[1]], lang)}",
                "effect": _pick(
                    lang,
                    f"Mutual Rashi Parivartana between {pair[0]} and {pair[1]} blends and strengthens both planetary significations in BNN reading.",
                    f"{_p(pair[0], 'bn')} ও {_p(pair[1], 'bn')}-এর মধ্যে রাশি পরিবর্তন যোগ থাকায় উভয় গ্রহের ফলাফল পরস্পরকে শক্তিশালী করে।",
                    f"{_p(pair[0], 'hi')} और {_p(pair[1], 'hi')} के बीच राशि परिवर्तन होने से दोनों ग्रह एक-दूसरे के भाव व फल को बल देते हैं।",
                ),
            })
    return deg_rows, parivartanas


def _compute_age_cycle_progressions(
    signs: dict[str, int],
    *,
    age_years: int | None,
    lang: str,
) -> dict[str, Any]:
    """Compute BNN 12-Year Jupiter Progression Cycles & 30-Year Saturn Karma Cycles."""
    jup_sign = signs.get("Jupiter", 0)
    sat_sign = signs.get("Saturn", 0)
    age = max(0, int(age_years)) if age_years is not None else 25

    jup_rounds: list[dict[str, Any]] = []
    if 1 <= jup_sign <= 12:
        for rnd in range(6):
            start_a = rnd * 12
            end_a = start_a + 12
            is_cur = start_a <= age < end_a
            in_round_offset = (age - start_a) if is_cur else 0
            prog_sign = ((jup_sign - 1 + (age if is_cur else start_a)) % 12) + 1
            touched = [
                _p(p, lang) for p, sg in signs.items()
                if sg and p != "Asc" and _rel(prog_sign, sg) in (1, 5, 7, 9, 2)
            ]
            jup_rounds.append({
                "round": rnd + 1,
                "age_range": f"{start_a}–{end_a}y",
                "progressed_sign": _s(prog_sign, lang),
                "is_current": is_cur,
                "current_year_offset": in_round_offset,
                "activated_planets_local": ", ".join(touched) if touched else "—",
                "theme": _pick(
                    lang,
                    ("Foundation & learning" if rnd == 0 else "Education & early romance/work" if rnd == 1 else "Marriage, prime career & family rise" if rnd == 2 else "Peak consolidation & leadership" if rnd == 3 else "Advisory status, asset maturity & mentors" if rnd == 4 else "Wisdom legacy & spiritual peace"),
                    ("শৈশব ও ভিত্তি গঠন" if rnd == 0 else "শিক্ষা ও প্রারম্ভিক কর্ম-প্রেম" if rnd == 1 else "বিবাহ, মুখ্য কর্মোন্নতি ও পরিবার বৃদ্ধি" if rnd == 2 else "শীর্ষ প্রতিষ্ঠা ও নেতৃত্ব" if rnd == 3 else "পরামর্শদাতা মর্যাদা ও সম্পদ স্থায়িত্ব" if rnd == 4 else "জ্ঞান, ভক্তি ও প্রজ্ঞাময় প্রশান্তি"),
                    ("बचपन व आधार निर्माण" if rnd == 0 else "शिक्षा व प्रारंभिक करियर/प्रेम" if rnd == 1 else "विवाह, मुख्य करियर उत्थान व परिवार" if rnd == 2 else "शिखर प्रतिष्ठा व नेतृत्व" if rnd == 3 else "सलाहकार भूमिका व संपत्ति स्थायित्व" if rnd == 4 else "ज्ञान, आध्यात्मिक शांति व सम्मान"),
                ),
            })

    sat_rounds: list[dict[str, Any]] = []
    if 1 <= sat_sign <= 12:
        for rnd in range(3):
            start_a = rnd * 30
            end_a = start_a + 30
            step = int(((age if start_a <= age < end_a else start_a) - start_a) / 2.5)
            prog_s = ((sat_sign - 1 + step) % 12) + 1
            sat_rounds.append({
                "round": rnd + 1,
                "age_range": f"{start_a}–{end_a}y",
                "progressed_sign": _s(prog_s, lang),
                "is_current": start_a <= age < end_a,
                "theme": _pick(
                    lang,
                    ("Skill building & karmic discipline" if rnd == 0 else "Career harvest, heavy responsibility & peak endurance" if rnd == 1 else "Elder stewardship & karmic resolution"),
                    ("দক্ষতা নির্মাণ ও কর্মশৃঙ্খলা" if rnd == 0 else "কর্মফল প্রাপ্তি ও প্রধান দায়িত্বভার" if rnd == 1 else "প্রাজ্ঞ নেতৃত্ব ও কর্ম-সমাপ্তি"),
                    ("कौशल निर्माण व कर्म अनुशासन" if rnd == 0 else "मुख्य करियर फल व भारी जिम्मेदारी" if rnd == 1 else "वरिष्ठ मार्गदर्शन व कर्म पूर्णता"),
                ),
            })

    return {
        "evaluated_age_years": age,
        "jupiter_12y_cycles": jup_rounds,
        "saturn_30y_cycles": sat_rounds,
    }


def evaluate_bnn_natal_analysis(
    *,
    d1_planets: list[Any],
    d1_asc_sign: int,
    raw_planets: dict[str, Any] | None = None,
    gender: str = "male",
    language: str = "en",
    age_years: int | None = None,
) -> dict[str, Any]:
    """Evaluates all 8 BNN domains deterministically from natal D1 longitudes & signs."""
    lang = language if language in ("en", "bn", "hi") else "en"
    sex = (gender or "male").strip().lower()
    if sex not in ("male", "female"):
        sex = "other"

    signs, houses, lons, retro = _extract_chart_maps(d1_planets, raw_planets)
    jup = signs.get("Jupiter", 0)
    ven = signs.get("Venus", 0)
    mar = signs.get("Mars", 0)
    sat = signs.get("Saturn", 0)
    sun = signs.get("Sun", 0)
    moo = signs.get("Moon", 0)
    mer = signs.get("Mercury", 0)
    rah = signs.get("Rahu", 0)
    ket = signs.get("Ketu", 0)

    moon_sign = moo or d1_asc_sign

    domains: list[dict[str, Any]] = []

    def add_domain(
        key: str,
        title: tuple[str, str, str],
        subtitle: tuple[str, str, str],
        insights: list[dict[str, str]],
    ) -> None:
        if not insights:
            return
        domains.append({
            "key": key,
            "title": _pick(lang, *title),
            "subtitle": _pick(lang, *subtitle),
            "insights": insights,
        })

    def item(
        badge: tuple[str, str, str],
        headline: tuple[str, str, str],
        detail: tuple[str, str, str],
        tone: str = "neutral",
    ) -> dict[str, str]:
        return {
            "badge": _pick(lang, *badge),
            "headline": _pick(lang, *headline),
            "detail": _pick(lang, *detail),
            "tone": tone,
        }

    # ------------------------------------------------------------------
    # 1. Core Karma & Retrograde (Vakri) Pending Karma Rules (rules.docx)
    # ------------------------------------------------------------------
    retro_insights: list[dict[str, str]] = []
    if "Mars" in retro:
        extra_en = " In a female chart, examine husband harmony and physical vitality carefully." if sex == "female" else ""
        extra_bn = " নারী কুণ্ডলীতে স্বামীর সাথে সম্পর্ক ও স্বাস্থ্যের যত্ন জরুরি।" if sex == "female" else ""
        extra_hi = " महिला कुंडली में पति के साथ सामंजस्य व स्वास्थ्य की विशेष देखभाल करें।" if sex == "female" else ""
        retro_insights.append(item(
            ("Retrograde Mars", "বক্রী মঙ্গল", "वक्री मंगल"),
            ("Sibling & Land Past Karma (Vakri Mangal)", "ভ্রাতা ও ভূমি সংক্রান্ত পূর্বকর্ম", "छोटे भाई व भूमि का लंबित कर्म"),
            (
                "Pending karma around younger siblings, courage, anger control, and unresolved property/land matters; patience avoids impulsiveness." + extra_en,
                "ছোট ভাই-বোনের দায়িত্ব, সাহস, রাগ নিয়ন্ত্রণ ও পুরনো জমি/সম্পত্তি বিষয়ক অসমাপ্ত কর্ম ফিরে আসতে পারে।" + extra_bn,
                "छोटे भाई-बहन, साहस, क्रोध नियंत्रण और पुराने भूमि/संपत्ति विवाद के अधूरे विषय पुनः सक्रिय हो सकते हैं।" + extra_hi,
            ),
            "caution",
        ))
    if "Saturn" in retro:
        retro_insights.append(item(
            ("Retrograde Saturn", "বক্রী শনি", "वक्री शनि"),
            ("Delayed Full Career Reward & Elder-Sibling Duty", "কর্মে বিলম্বিত পূর্ণফল ও জ্যেষ্ঠ ভ্রাতার দায়িত্ব", "कर्म का हिसाब व बड़े भाई की जिम्मेदारी"),
            (
                "Pending duties toward elder brother, old bosses/colleagues, and workplace endurance; career recognition comes after sustained perseverance rather than instant shortcuts.",
                "বড় ভাই, পুরনো কর্মক্ষেত্র বা সহকর্মীদের অসমাপ্ত দায়িত্ব সামনে আসে; ধৈর্য ও পরিশ্রমের পরে পূর্ণ কর্মফল মেলে।",
                "बड़े भाई, पुराने अधिकारी या अधूरे कार्य दायित्व पुनः आते हैं; मेहनत का पूर्ण फल धैर्य व अनुशासन के बाद मिलता है।",
            ),
            "caution",
        ))
    if "Jupiter" in retro:
        retro_insights.append(item(
            ("Retrograde Jupiter", "বক্রী বৃহস্পতি", "वक्री गुरु"),
            ("Guru, Father & Interrupted Wisdom Karma", "গুরু, পিতা ও অসমাপ্ত শিক্ষাকর্ম", "गुरु, पिता एवं ज्ञान का पूर्वकर्म"),
            (
                "Indicates reconnecting with mentors, restarting incomplete education, high self-learning before guiding others, and attentive care toward father & progeny (especially son).",
                "পুরনো শিক্ষক/গুরুর সাথে পুনরায় যোগাযোগ, অসমাপ্ত শিক্ষা সমাপ্তি, পিতার ও পুত্র-সন্তানের বিশেষ যত্ন নির্দেশ করে।",
                "पुराने गुरु से संपर्क, अधूरी शिक्षा पूर्ण करना, पिता व पुत्र संतान के प्रति विशेष दायित्व दर्शाता है।",
            ),
            "caution",
        ))
    if "Venus" in retro:
        retro_insights.append(item(
            ("Retrograde Venus", "বক্রী শুক্র", "वक्री शुक्र"),
            ("Past Love / Ex-Relationship & Marital Expectations", "পুরনো প্রেম/দাম্পত্য ও সম্মানবোধের পরীক্ষা", "पुराना प्रेम संबंध एवं दांपत्य पुनर्मूल्यांकन"),
            (
                "BNN flags old romance resurfacing, revisiting marriage expectations, financial luxury discipline, and practicing deep mutual respect in partnerships.",
                "পুরনো ভালোবাসা বা প্রাক্তন সম্পর্কের স্মৃতি ফিরে আসা, দাম্পত্য প্রত্যাশা পুনর্বিবেচনা ও নারী-সম্মান রক্ষার বার্তা দেয়।",
                "पुराने प्रेम संबंध का लौटना, दांपत्य अपेक्षाओं की समीक्षा और रिश्तों में सम्मान व संतुलन का पाठ दर्शाता है।",
            ),
            "caution",
        ))
    if "Mercury" in retro:
        retro_insights.append(item(
            ("Retrograde Mercury", "বক্রী বুধ", "वक्री बुध"),
            ("Education–Profession Pivot & Past Clients", "শিক্ষার সাথে কর্মের ভিন্নতা ও পুরনো চুক্তি", "शिक्षा-व्यवसाय भिन्नता व पुराने समझौते"),
            (
                "Often brings work in a field different from formal schooling (studied X, works in Y), old clients/business partners returning, and need to verify documents cleanly.",
                "প্রায়শই পড়াশোনার বিষয়ের চেয়ে ভিন্ন পেশায় কাজ, পুরনো ক্লায়েন্ট/পার্টনারের প্রত্যাবর্তন এবং কাগজপত্র যাচাইয়ের প্রয়োজন দেখায়।",
                "प्रायः पढ़ाई से अलग व्यवसाय, पुराने क्लाइंट/साझेदार की वापसी व दस्तावेजों को दोबारा जांचने का संकेत देता है।",
            ),
            "caution",
        ))
    if not retro_insights:
        retro_insights.append(item(
            ("Direct Motion Flow", "সরল গ্রহগতি", "मार्गी ग्रह प्रवाह"),
            ("Minimal Retrograde Karma Bottleneck", "বক্রী কর্মবাধা সীমিত", "वक्री कर्म बाधा न्यूनतम"),
            (
                "None of Mars, Saturn, Jupiter, Venus or Mercury are retrograde natally — BNN projects cleaner forward momentum across family and profession.",
                "মঙ্গল, শনি, বৃহস্পতি, শুক্র বা বুধ কেউই জন্মছকে বক্রী নয় — ফলে সম্পর্কের ও কর্মের গতি তুলনামূলকভাবে সরল ও সাবলীল।",
                "मंगल, शनि, गुरु, शुक्र और बुध में से कोई वक्री नहीं है — जीवन के कर्म और निर्णय सीधे आगे बढ़ते हैं।",
            ),
            "positive",
        ))
    add_domain(
        "retrograde_karma",
        ("Retrograde Pending Karma (BNN)", "বক্রী গ্রহের পূর্বকর্ম ও নাড়ী সূত্র", "वक्री ग्रह एवं लंबित कर्म (BNN)"),
        ("Unfinished lessons, Ex-return & work-reward timing", "অসমাপ্ত কর্ম, প্রাক্তন সংযোগ ও কর্মফলের ধারা", "अधूरे दायित्व, पुराने संबंध व कर्म-संतुलन"),
        retro_insights,
    )

    # ------------------------------------------------------------------
    # 2. Marriage & Relationships (29 FAQs)
    # ------------------------------------------------------------------
    karaka_name = "Mars" if sex == "female" else "Venus"
    karaka_sign = mar if sex == "female" else ven
    k_loc = _p(karaka_name, lang)
    marriage_insights: list[dict[str, str]] = []

    if karaka_sign and jup:
        rel_jk = _rel(jup, karaka_sign)
        trine_jk = rel_jk in (1, 5, 7, 9, 2)
        if trine_jk:
            marriage_insights.append(item(
                ("Promise & Timing", "বিবাহ যোগ ও সময়", "विवाह योग एवं समय"),
                (f"Strong Jupiter -> {karaka_name} Link (R{rel_jk})", f"বৃহস্পতি → {k_loc} শুভ সংযোগ (স্থান {rel_jk})", f"गुरु → {k_loc} शुभ योग (भाव {rel_jk})"),
                (
                    f"Jiva Karaka Jupiter links cleanly with spouse Karaka {karaka_name} in BNN ({_s(karaka_sign, 'en')}), supporting cultured/honorable marriage; first Jupiter return triggers ages 13–24, primary mature cycle ages 25–36.",
                    f"জীবকারক বৃহস্পতির সাথে বিবাহকারক {k_loc}-এর শুভ নাড়ী সংযোগ রয়েছে — যা সৎ ও সুসংস্কৃত জীবনসঙ্গীর ইঙ্গিত দেয়। বৃহস্পতির ১২-বর্ষীয় চক্রে ১৩–২৪ বা মূলত ২৫–৩৬ বয়সে বিবাহযোগ প্রবল।",
                    f"जीवकारक गुरु का विवाह कारक {k_loc} से शुभ संबंध है — सुसंस्कृत जीवनसाथी मिलता है। गुरु के 12-वर्षीय चक्र (13–24 या मुख्यतः 25–36 वर्ष) में विवाह योग प्रबल होता है।",
                ),
                "positive",
            ))
        else:
            marriage_insights.append(item(
                ("Timing Trigger", "গোচর নির্ভর সময়", "गोचर आधारित समय"),
                (f"Spouse Karaka {karaka_name} Awaits Transit Jupiter", f"বিবাহকারক {k_loc} বৃহস্পতি গোচরের অপেক্ষায়", f"विवाह कारक {k_loc} को गुरु गोचर की प्रतीक्षा"),
                (
                    f"Since Jupiter sits at house offset {rel_jk} from natal {karaka_name}, marriage materializes strongly when transit Jupiter connects 1/5/7/9 with {_s(karaka_sign, 'en')}.",
                    f"জন্মছকে বৃহস্পতি ও {k_loc}-এর দূরত্ব {rel_jk} হওয়ায় গোচরের বৃহস্পতি {_s(karaka_sign, 'bn')} বা তার ত্রিকোণে এলেই বিবাহ নিশ্চিত হয়।",
                    f"जन्म कुंडली में गुरु व {k_loc} का अंतर {rel_jk} होने से गोचर गुरु के {_s(karaka_sign, 'hi')} (1/5/7/9) में आते ही विवाह योग फलित होता है।",
                ),
            ))

    if karaka_sign:
        delay_sources = []
        if sat and (_bnn_strong(sat, karaka_sign) or _rel(karaka_sign, sat) in (2, 12)):
            delay_sources.append(_p("Saturn", lang))
        if ket and _bnn_strong(ket, karaka_sign):
            delay_sources.append(_p("Ketu", lang))
        pm, nm = _paap_kartari(karaka_name, signs)
        if pm and nm:
            delay_sources.append(_pick(lang, "Paap-Kartari", "পাপ-কর্তরী", "पाप-कर्तरी"))
        if delay_sources:
            src_str = ", ".join(delay_sources)
            marriage_insights.append(item(
                ("Delay & Maturity", "বিলম্ব ও পরিণতি", "विलंब एवं परिपक्वता"),
                (f"{src_str} Influencing {k_loc}", f"{k_loc}-তে {src_str}-এর প্রভাব", f"{k_loc} पर {src_str} का प्रभाव"),
                (
                    f"BNN indicates thoughtful delay or age-gap maturity before finalizing marriage ({src_str}); patience avoids mismatched commitments.",
                    f"বিবাহকারক {k_loc}-এর ওপর {src_str}-এর প্রভাব থাকায় স্থায়ী বিবাহে কিছুটা বিলম্ব বা বয়সের পরিপক্বতা দেখা যায়; তাড়াহুড়ো এড়ানো শুভ।",
                    f"विवाह कारक {k_loc} पर {src_str} के प्रभाव से विवाह में थोड़ा विलंब या परिपक्व/बड़ी उम्र के साथी का योग बनता है।",
                ),
                "caution",
            ))

        # Love vs Arrange / Inter-caste / Foreign spouse
        love_sig = _trine(ven, mar) and ((mer and _trine(karaka_sign, mer)) or (rah and _trine(karaka_sign, rah)))
        inter_sig = bool(rah and (_trine(karaka_sign, rah) or _rel(karaka_sign, rah) == 2))
        if love_sig or inter_sig:
            marriage_insights.append(item(
                ("Love / Cross-Culture", "প্রেম ও আধুনিক বিবাহ", "प्रेम / अंतर-सांस्कृतिक विवाह"),
                (
                    "Love / Inter-Cultural or Unconventional Marriage Signature",
                    "প্রেম, ভিন্-সংস্কৃতি বা আধুনিক বিবাহের যোগ",
                    "प्रेम, अंतर-जातीय या आधुनिक विवाह योग",
                ),
                (
                    "Rahu/Mercury linking with Venus-Mars indicates self-chosen relationship, inter-community/inter-city bond, or non-traditional courtship (and Nadi emphasizes Rahu/Ketu over strict Manglik alone).",
                    "শুক্র-মঙ্গলের সাথে রাহু বা বুধের সংযোগ প্রেমজ বিবাহ, ভিন্ন সংস্কৃতি বা দূরবর্তী/আধুনিক জীবনসঙ্গীর সম্ভাবনা নির্দেশ করে।",
                    "शुक्र-मंगल के साथ राहु या बुध का त्रिकोण संबंध प्रेम विवाह, अंतर-सांस्कृतिक या विदेशी/आधुनिक जीवनसाथी की ओर संकेत करता है।",
                ),
                "positive",
            ))

        # Post-marriage fortune (2nd from Karaka)
        next_k_sign = (karaka_sign % 12) + 1
        in_next_k = [pl for pl, sg in signs.items() if sg == next_k_sign and pl != karaka_name]
        if in_next_k:
            pl_str = ", ".join(_p(pl, lang) for pl in in_next_k)
            marriage_insights.append(item(
                ("Post-Marriage Fortune", "বিবাহ-পরবর্তী ভাগ্য", "विवाह के बाद भाग्योदय"),
                (
                    f"2nd From {k_loc}: {pl_str} in {_s(next_k_sign, 'en')}",
                    f"{k_loc}-এর ২য় স্থানে ({_s(next_k_sign, 'bn')}): {pl_str}",
                    f"{k_loc} से द्वितीय भाव ({_s(next_k_sign, 'hi')}): {pl_str}",
                ),
                (
                    f"In BNN, planets in the 2nd house from {k_loc} reveal post-marriage gains: {pl_str} activates spouse wealth, home expansion, or family dynamics.",
                    f"{k_loc}-এর পরবর্তী (২য়) রাশিতে {pl_str} থাকায় বিবাহের পর অর্থ, সম্পত্তি ও পারিবারিক রূপান্তরের ফল এই গ্রহের কারকত্ব অনুসারে ঘটে।",
                    f"{k_loc} से दूसरे घर में स्थित {pl_str} विवाह के बाद धन, घर-संपत्ति और पारिवारिक समृद्धि की दिशा तय करता है।",
                ),
            ))
        if karaka_sign in DUAL_SIGNS or (mer and _trine(karaka_sign, mer)):
            marriage_insights.append(item(
                ("BNN Dual-Sign Note", "দ্বৈত রাশি নোট", "द्विस्वभाव राशि संकेत"),
                (
                    "Dual Sign / Mercury Link — Communication & Clarity Key",
                    "দ্বৈত রাশি / বুধ সংযোগ — স্পষ্ট কথোপকথন জরুরি",
                    "द्विस्वभाव / बुध संबंध — स्पष्ट संवाद आवश्यक",
                ),
                (
                    "Dual signs (Gemini/Virgo/Sagittarius/Pisces) or Mercury touching the marriage Karaka indicate either deep intellectual companionship or dual romantic choices requiring clear commitment.",
                    "মিথুন/কন্যা/ধনু/মীন রাশি বা বুধের সংযোগ বুদ্ধিবৃত্তিক সঙ্গ দেয়, তবে দ্বিধা এড়াতে প্রতিশ্রুতি স্পষ্ট রাখা প্রয়োজন।",
                    "द्विस्वभाव राशि या बुध का संबंध बौद्धिक सामंजस्य देता है, परंतु निर्णयों में द्वंद्व से बचकर स्पष्ट प्रतिबद्धता रखें।",
                ),
            ))

    add_domain(
        "marriage_relationship",
        ("BNN Marriage & Spouse Profile", "ভৃগু নন্দী নাড়ী বিবাহ ও জীবনসঙ্গী বিচার", "भृगु नंदी नाड़ी विवाह एवं जीवनसाथी विश्लेषण"),
        ("Karaka links, timing cycles & post-marriage fortune", "বিবাহ কারক, ১২-বর্ষীয় চক্র ও বিবাহ-পরবর্তী ভাগ্য", "विवाह कारक, गुरु चक्र व विवाह उपरांत भाग्य"),
        marriage_insights,
    )

    # ------------------------------------------------------------------
    # 3. Love, Loyalty & Ex-Reconciliation
    # ------------------------------------------------------------------
    love_insights: list[dict[str, str]] = []
    if ven and mer and (_trine(ven, mer) or _rel(ven, mer) == 2):
        love_insights.append(item(
            ("Crush & Romance", "আকর্ষণ ও প্রেম", "आकर्षण एवं प्रेम"),
            ("Venus + Mercury Romantic Spark", "শুক্র + বুধের মধুর আকর্ষণ যোগ", "शुक्र + बुध का आकर्षण योग"),
            (
                "Venus linked with Mercury in 1-5-9 or 2nd produces natural charm, playful dialogue, youthfulness & mutual crush magnetism.",
                "শুক্র ও বুধের ত্রিকোণ বা ২য় সংযোগ আকর্ষণীয় ব্যক্তিত্ব, মিষ্টি কথা ও দ্রুত প্রেম-আকর্ষণ তৈরি করে।",
                "शुक्र व बुध का त्रिकोण या द्वितीय संबंध आकर्षण, संवाद कौशल व प्रेम संबंध की प्रबल ऊर्जा देता है।",
            ),
            "positive",
        ))
    if karaka_sign and ((ven in (ven,) and "Venus" in retro and sex != "female") or (mar and "Mars" in retro and sex == "female")):
        love_insights.append(item(
            ("Ex-Return / Patch-Up", "প্রাক্তন প্রত্যাবর্তন", "पुराने संबंध की वापसी"),
            ("Retrograde Spouse Karaka — Past Bond Returns", "বক্রী বিবাহকারক — পুরনো প্রেম ফিরে আসার যোগ", "वक्री कारक — एक्स-पार्टनर से सुलह का योग"),
            (
                "BNN retrograde relationship rule: past misunderstandings can reopen for closure or reconciliation once Jupiter transits favor.",
                "নাড়ী সূত্র মতে জন্মছকে বিবাহকারক বক্রী হলে পুরনো সম্পর্ক বা ভুল বোঝাবুঝি মিটিয়ে পুনর্মিলনের সুযোগ আসে।",
                "नाड़ी नियम के अनुसार कारक के वक्री होने पर पुराने प्रेमी या अतीत के संबंध से पुनः जुड़ाव व पैच-अप का अवसर बनता है।",
            ),
        ))
    if karaka_sign and jup and sun and _bnn_connected(karaka_sign, jup) and _bnn_connected(karaka_sign, sun):
        love_insights.append(item(
            ("Loyalty Shield", "বিশ্বস্ততা ও নৈতিক বল", "निष्ठा एवं ईमानदारी"),
            ("Jupiter + Sun Integrity Shield", "বৃহস্পতি + সূর্যের উচ্চ বিশ্বস্ততা যোগ", "गुरु + सूर्य का निष्ठा कवच"),
            (
                "Venus/Mars aligned with both Jupiter and Sun signifies high dharmic integrity, loyalty, and honorable commitment.",
                "বিবাহকারকের সাথে বৃহস্পতি ও সূর্যের সংযোগ সম্পর্কে গভীর সততা, দায়িত্বশীলতা ও ১০০% বিশ্বস্ততা নির্দেশ করে।",
                "विवाह कारक के साथ गुरु और सूर्य का संबंध रिश्ते में उच्च नैतिकता, समर्पण व निष्ठा का प्रमाण है।",
            ),
            "positive",
        ))
    if karaka_sign and rah and mer and _trine(karaka_sign, rah) and _trine(karaka_sign, mer) and not _trine(karaka_sign, jup):
        love_insights.append(item(
            ("Temptation Guard", "গোপন আকর্ষণ সতর্কতা", "गोपनीय आकर्षण सावधानी"),
            ("Rahu + Mercury Near Marriage Karaka", "কারকের সাথে রাহু + বুধের গোপন প্রভাব", "कारक के साथ राहु + बुध संयोग"),
            (
                "Without strong Jupiter oversight, Rahu + Mercury can create secretive texting, dual flirting or confusion — clear boundaries protect trust.",
                "বৃহস্পতির দৃষ্টি ছাড়া রাহু + বুধ একাধিক যোগাযোগ বা গোপন আকর্ষণের বিভ্রান্তি তৈরি করতে পারে; স্বচ্ছতা বজায় রাখা জরুরি।",
                "गुरु के बिना राहु + बुध भ्रम या गोपनीय आकर्षण दे सकते हैं; संबंध में पारदर्शिता रखना लाभकारी है।",
            ),
            "caution",
        ))
    if moo and karaka_sign and (_rel(karaka_sign, moo) == 2 or (rah and _rel(karaka_sign, rah) == 2)):
        survived = bool(jup and _bnn_connected(karaka_sign, jup))
        love_insights.append(item(
            ("Long Distance", "দূরত্বের সম্পর্ক", "लॉन्ग-डिस्टेंस संबंध"),
            (
                "Long-Distance Resilience With Jupiter" if survived else "Distance Requires Active Communication",
                "বৃহস্পতির সহায়তায় দূরত্বের সম্পর্ক টিকে থাকে" if survived else "দূরত্বের সম্পর্কে সচেতন যত্ন প্রয়োজন",
                "गुरु की कृपा से लॉन्ग-डिस्टेंस संबंध सफल" if survived else "दूरी वाले रिश्ते में संवाद आवश्यक",
            ),
            (
                "Moon/Rahu next to the love Karaka signifies long-distance phases; Jupiter support preserves loyalty across miles."
                if survived
                else "Moon/Rahu next to the Karaka warns distance or travel gaps need patience against Saturn/Ketu cooling.",
                "চন্দ্র বা রাহু ২য় স্থানে থাকলে দূরত্বের সম্পর্ক তৈরি হয়; বৃহস্পতির সংযোগ থাকলে তা টিকে থাকে।"
                if survived
                else "দূরত্ব বা কর্মস্থলের আলাদা শহরের কারণে সম্পর্কে শীতলতা এড়াতে নিয়মিত যোগাযোগ রাখুন।",
                "चंद्र या राहु के दूसरे स्थान में होने से लॉन्ग-डिस्टेंस योग बनता है; गुरु का साथ संबंध को टिकाऊ बनाता है।"
                if survived
                else "दूरी के कारण आने वाली गलतफहमी से बचने के लिए धैर्य व नियमित संवाद रखें।",
            ),
        ))
    add_domain(
        "love_loyalty",
        ("Love, Loyalty & Reconciliation (BNN)", "প্রেম, বিশ্বস্ততা ও পুনর্মিলন সূত্র", "प्रेम, निष्ठा एवं सुलह सूत्र (BNN)"),
        ("Attraction, long-distance resilience & Ex patch-up", "আকর্ষণ, দূরত্বের সম্পর্ক ও পুনর্মিলন বিচার", "आकर्षण, लॉन्ग-डिस्टेंस व पुराने संबंध का योग"),
        love_insights,
    )

    # ------------------------------------------------------------------
    # 4. Marital Disputes, Legal Resolution, Alimony & Custody (29 FAQs)
    # ------------------------------------------------------------------
    legal_insights: list[dict[str, str]] = []
    if karaka_sign:
        next_sign = (karaka_sign % 12) + 1
        if ket == next_sign or (ket and _trine(karaka_sign, ket)):
            mediation = bool((jup and (_trine(ket, jup) or _rel(ket, jup) == 2)) or (mer and _rel(ket, mer) == 2))
            legal_insights.append(item(
                ("Bhava-Viccheda Check", "বিচ্ছেদ ও মধ্যস্থতা", "विच्छेद एवं मध्यस्थता"),
                (
                    "Ketu Near Karaka Balanced by Jupiter/Mercury Mediation" if mediation else "Ketu Detachment Tendency Without Protective Jupiter",
                    "কেতুর প্রভাবেও বৃহস্পতি/বুধের মধ্যস্থতায় মীমাংসা" if mediation else "কেতুর বিচ্ছেদ-প্রবণতা (ধৈর্য ও পরামর্শ জরুরি)",
                    "केतु प्रभाव के बावजूद गुरु/बुध से मध्यस्थता योग" if mediation else "केतु का अलगाव संकेत (धैर्य व परामर्श आवश्यक)",
                ),
                (
                    "Although Ketu near the spouse Karaka indicates sharp coldness or separation triggers, a following/trining Jupiter or Mercury enables compromise, counseling & saving the union."
                    if mediation
                    else "BNN notes Ketu in 1-5-9 or 2nd from marriage Karaka can cause abrupt detachment unless conscious dialogue & transit Jupiter intervention are welcomed.",
                    "২য় স্থানে বা ত্রিকোণে কেতু হঠাৎ মানসিক দূরত্ব আনলেও বৃহস্পতি/বুধের শুভ সংযোগ আলোচনার মাধ্যমে সম্পর্ক রক্ষা করে।"
                    if mediation
                    else "বিবাহকারক থেকে ২য় বা ত্রিকোণে কেতু থাকলে সাময়িক অভিমান বা দূরত্ব হতে পারে; গোচর বৃহস্পতির সময়ে শান্তভাবে সিদ্ধান্ত নিন।",
                    "केतु अलगाव या तनाव दे सकता है, किंतु गुरु/बुध का अनुसरण या त्रिकोण संबंध समझौते व मध्यस्थता से विवाह बचा लेता है।"
                    if mediation
                    else "विवाह कारक से द्वितीय या त्रिकोण में केतु अचानक दूरी दे सकता है; गुरु गोचर तक बड़े निर्णयों में संयम रखें।",
                ),
                "positive" if mediation else "caution",
            ))

        # Mercury helping Saturn-Mars tension -> out-of-court settlement
        if sat and mar and mer and _bnn_connected(mer, sat) and _bnn_connected(mer, mar):
            legal_insights.append(item(
                ("Out-of-Court Resolution", "আদালতের বাইরে মীমাংসা", "कोर्ट के बाहर समझौता"),
                ("Mercury Bridging Saturn & Mars", "শনি ও মঙ্গলের মাঝে বুধের মধ্যস্থতা যোগ", "शनि और मंगल के बीच बुध का समझौता योग"),
                (
                    "Whenever Mercury links with both Saturn and Mars in disputes, BNN strongly favors out-of-court negotiated settlement and balanced closure.",
                    "শনি ও মঙ্গলের মাঝে বুধের সেতুবন্ধন থাকলে যেকোনো দাম্পত্য বা আইনি বিবাদ আদালতের বাইরে আলোচনাতেই মিটে যায়।",
                    "विवादों में शनि व मंगल के मध्य बुध का संबंध कोर्ट के बाहर आपसी समझौते से समाधान दिलाता है।",
                ),
                "positive",
            ))

        # Alimony / Financial settlement indicator
        if (sex != "female" and ven and rah and sat and _trine(ven, rah) and _bnn_connected(ven, sat)) or (
            sex == "female" and mar and rah and _trine(mar, rah)
        ):
            legal_insights.append(item(
                ("Financial Settlement", "আর্থিক নিষ্পত্তি", "आर्थिक निपटान"),
                ("BNN Alimony / High Financial Settlement Signature", "নাড়ী আর্থিক নিষ্পত্তি বা ভরণপোষণ সংকেত", "नाड़ी एलिमनी / आर्थिक समझौता संकेत"),
                (
                    "Protect joint finances, maintain clean bank records & written settlements whenever Venus+Rahu+Saturn (male) or Mars+Rahu (female) align.",
                    "শুক্র+রাহু+শনি (পুরুষ) বা মঙ্গল+রাহু (নারী) যোগে যৌথ অর্থ ও কাগজপত্র পরিষ্কার রাখা ভবিষ্যতের আইনি জটিলতা কমায়।",
                    "शुक्र+राहु+शनि (पुरुष) या मंगल+राहु (महिला) योग में वित्तीय लेन-देन व समझौते स्पष्ट लिखित रखना हितकर होता है।",
                ),
                "caution",
            ))

        # Child Custody nearest degree from Jupiter
        if jup and lons.get("Jupiter") is not None and lons.get("Mercury") is not None and lons.get("Ketu") is not None:
            j_lon = lons["Jupiter"]
            d_mer = min(abs(j_lon - lons["Mercury"]), 360.0 - abs(j_lon - lons["Mercury"]))
            d_ket = min(abs(j_lon - lons["Ketu"]), 360.0 - abs(j_lon - lons["Ketu"]))
            cust_winner = _p("Mercury", lang) if d_mer <= d_ket else _p("Ketu", lang)
            legal_insights.append(item(
                ("Child Custody & Care", "সন্তান অভিভাবকত্ব", "संतान कस्टडी संकेत"),
                (
                    f"Nearest Planet to Jupiter ({round(min(d_mer, d_ket), 1)}°): {cust_winner}",
                    f"বৃহস্পতির নিকটতম ডিগ্রি গ্রহ ({round(min(d_mer, d_ket), 1)}°): {cust_winner}",
                    f"गुरु से निकटतम अंश ग्रह ({round(min(d_mer, d_ket), 1)}°): {cust_winner}",
                ),
                (
                    "In custody evaluations, BNN compares angular closeness of Mercury vs Ketu to Jiva (Jupiter); Mercury favors maternal/child continuity while elders (Jupiter+Sun+Saturn) act as protective shield.",
                    "সন্তানের অভিভাবকত্ব বা দায়িত্ব নির্ধারণে বৃহস্পতি থেকে বুধ বনাম কেতুর কৌণিক দূরত্ব গুরুত্বপূর্ণ ভূমিকা রাখে।",
                    "संतान कस्टडी विचार में गुरु से बुध व केतु की अंशात्मक दूरी देखी जाती है; बड़ों (गुरु+सूर्य+शनि) का मार्गदर्शन सुरक्षा कवच बनता है।",
                ),
            ))

    if jup and sun and sat and _trine(jup, sun) and _bnn_connected(jup, sat):
        legal_insights.append(item(
            ("Elders' Shield", "গুরুজন সুরক্ষা কবচ", "बड़ों का सुरक्षा कवच"),
            ("Jupiter + Sun + Saturn Elders Protection", "বৃহস্পতি + সূর্য + শনির পারিবারিক সুরক্ষা", "गुरु + सूर्य + शनि संरक्षण योग"),
            (
                "Elders, principled advisors & dignified conduct shield the native against false accusations or prolonged litigation.",
                "পরিবারের প্রবীণ ও সৎ পরামর্শদাতাদের সহায়তায় যেকোনো অপবাদ বা মামলা থেকে মর্যাদার সাথে উত্তরণ ঘটে।",
                "परिवार के बुजुर्गों और सत्य के समर्थन से झूठे आरोपों व कानूनी विवादों में रक्षा होती है।",
            ),
            "positive",
        ))

    add_domain(
        "disputes_legal",
        ("Marital Harmony, Legal & Custody Shield (BNN)", "দাম্পত্য বিরোধ, আইনি মীমাংসা ও সুরক্ষা সূত্র", "विवाह विवाद, कोर्ट व समझौता विश्लेषण (BNN)"),
        ("Bhava-Viccheda, mediation & elders protection", "ভাব-বিচ্ছেদ, মধ্যস্থতা ও সুরক্ষা বিচার", "भाव-विच्छेद, मध्यस्थता व कानूनी सुरक्षा"),
        legal_insights,
    )

    # ------------------------------------------------------------------
    # 5. Foreign Travel, Study, Career & PR (30 FAQs + Rules)
    # ------------------------------------------------------------------
    foreign_insights: list[dict[str, str]] = []
    if jup and moo and _bnn_connected(jup, moo):
        foreign_insights.append(item(
            ("Foreign Travel Base", "বিদেশ যাত্রার মূল যোগ", "विदेश यात्रा आधार योग"),
            ("Jupiter + Moon Travel Combination Active", "বৃহস্পতি + চন্দ্র ভ্রমণ ও প্রবাস যোগ", "गुरु + चंद्र यात्रा संयोग"),
            (
                "Core BNN travel foundation (Jupiter + Moon) is active; Rahu linkage stretches journeys overseas while Ketu favors shorter/pilgrimage trips.",
                "নাড়ী জ্যোতিষের মূল ভ্রমণ যোগ (বৃহস্পতি + চন্দ্র) সক্রিয়; রাহুর প্রভাবে দীর্ঘ দূরত্ব বা বিদেশযাত্রা ও কেতুর প্রভাবে স্বল্প/তীর্থযাত্রা হয়।",
                "मुख्य नाड़ी यात्रा योग (गुरु + चंद्र) सक्रिय है; राहु इसे विदेश/लंबी दूरी तथा केतु छोटी व तीर्थ यात्रा में बदलता है।",
            ),
            "positive",
        ))

    if (jup == 10) or (moo == 9) or (moo == 2) or (jup and moo and ((jup == 12 and moo == 4) or (moo == 12 and jup == 4))):
        foreign_insights.append(item(
            ("Special Foreign Yoga", "বিশেষ বিদেশ যোগ", "विशेष विदेश योग"),
            ("Classical Nadi Overseas Earnings / Travel Placement", "শাস্ত্রীয় নাড়ী বিদেশ আয় ও ঘনঘন যাত্রা যোগ", "शास्त्रीय नाड़ी विदेश आय एवं यात्रा योग"),
            (
                "Triggers classical BNN foreign markers (Jupiter in Capricorn, Moon in Sagittarius, Exalted Moon in Taurus, or Moon-Jupiter mutual dignity) blessing overseas income & repeated journeys.",
                "মকরে বৃহস্পতি, ধনুতে চন্দ্র, বৃষে তুঙ্গী চন্দ্র বা বৃহস্পতি-চন্দ্র বিনিময়ের মতো বিশেষ বিদেশী অর্থ ও ভ্রমণ যোগ বিদ্যমান।",
                "मकर में गुरु, धनु में चंद्र, वृषभ में उच्च चंद्र या गुरु-चंद्र संबंध जैसे विशेष विदेश धन व यात्रा योग सक्रिय हैं।",
            ),
            "positive",
        ))

    # Saturn outside Rahu-Ketu axis check (using true longitudes if available)
    if lons.get("Saturn") is not None and lons.get("Rahu") is not None and lons.get("Ketu") is not None:
        s_l = lons["Saturn"]
        r_l = lons["Rahu"]
        k_l = lons["Ketu"]
        # Direct zodiacal arc Rahu -> Ketu vs Ketu -> Rahu (~180 deg)
        # In Nadi, if Saturn falls outside the Ketu->Rahu occupied arc (or vice versa), settlement abroad strengthens.
        in_kr = (s_l - k_l) % 360.0 < (r_l - k_l) % 360.0
        if not in_kr:
            foreign_insights.append(item(
                ("Overseas Residence", "বিদেশে স্থায়ী বসবাস", "विदेश निवास योग"),
                ("Saturn Positioned Outside Ketu -> Rahu Nodal Arc", "কেতু→রাহু অক্ষের বাইরে শনির অবস্থান", "केतु→राहु अक्ष से बाहर शनि स्थिति"),
                (
                    "Nadi foreign-settlement indicator: Saturn outside the primary nodal arc supports working and residing away from birthplace.",
                    "নাড়ী সূত্র মতে রাহু-কেতু অক্ষের বাইরে শনির অবস্থান জন্মভূমির বাইরে বা বিদেশে কর্মসংস্থান ও বসবাসের প্রবল সহায়ক।",
                    "नाड़ी सूत्र के अनुसार राहु-केतु अक्ष के बाहर शनि की स्थिति जन्मस्थान से दूर या विदेश में निवास व करियर के लिए अत्यंत सहायक है।",
                ),
                "positive",
            ))

    # Travel companion from Moon conjunction or 2nd house
    companions_map: dict[str, tuple[str, str, str]] = {
        "Saturn": ("Co-workers / official seniors / service team", "সহকর্মী, কর্মস্থলের সিনিয়র বা অফিসিয়াল দল", "सहकर्मी, वरिष्ठ या कार्यक्षेत्र के साथी"),
        "Sun": ("Father, government officials or respected authorities", "পিতা, সরকারি আধিকারিক বা উচ্চপদস্থ ব্যক্তি", "पिता, सरकारी अधिकारी या प्रतिष्ठित व्यक्ति"),
        "Mars": ("Brother, male colleagues or (for women) spouse", "ভাই, সহকর্মী বা (নারীদের ক্ষেত্রে) স্বামী", "भाई, सहकर्मी या (महिलाओं हेतु) पति"),
        "Mercury": ("Friends, classmates or business associates", "বন্ধু, সহপাঠী বা ব্যবসায়িক অংশীদার", "मित्र, सहपाठी या व्यापारिक साझेदार"),
        "Jupiter": ("Mentors, religious companions or auspicious guides", "গুরুজন, ধার্মিক সঙ্গী বা সৌভাগ্যবর্ধক সঙ্গ", "गुरुजन, धार्मिक साथी या सौभाग्यशाली सहयात्री"),
        "Venus": ("Spouse, romantic partner or joyful leisure circle", "জীবনসঙ্গী, প্রেমিক/প্রেমিকা বা আনন্দময় সঙ্গী", "जीवनसाथी या आनंदमय सहयात्री"),
        "Rahu": ("Unconventional co-traveler or empty/quiet adjacent seat", "ভিন্-ভাষী সহযাত্রী অথবা পাশের ফাঁকা আসন", "अपरिचित सहयात्री अथवा खाली बगल की सीट"),
        "Ketu": ("Quiet solo seat / introspective solitary journey", "নিরিবিলি একাকী যাত্রা বা পাশের ফাঁকা আসন", "शांत एकाकी यात्रा या खाली सीट"),
    }
    if moon_sign:
        next_moon_sign = (moon_sign % 12) + 1
        moon_companions = [
            pl for pl, sg in signs.items()
            if pl != "Moon" and sg in (moon_sign, next_moon_sign) and pl in companions_map
        ]
        if moon_companions:
            c_en = "; ".join(f"{pl} ({companions_map[pl][0]})" for pl in moon_companions)
            c_bn = "; ".join(f"{_p(pl, 'bn')} ({companions_map[pl][1]})" for pl in moon_companions)
            c_hi = "; ".join(f"{_p(pl, 'hi')} ({companions_map[pl][2]})" for pl in moon_companions)
            foreign_insights.append(item(
                ("Travel Companions", "ভ্রমণ সহযাত্রী", "यात्रा सहयात्री"),
                ("Who Sits Beside You (Moon Conjunction / 2nd House)", "চন্দ্রের সাথে/২য়ে থাকা গ্রহ অনুযায়ী সহযাত্রী", "चंद्र के साथ/द्वितीय ग्रह से सहयात्री"),
                (c_en, c_bn, c_hi),
            ))

    # Foreign Job / Study / PR / Directions
    if sat and rah and (_bnn_connected(sat, rah)):
        prof_bits_en, prof_bits_bn, prof_bits_hi = [], [], []
        if mer and _bnn_connected(sat, mer):
            prof_bits_en.append("IT / Software / Engineering")
            prof_bits_bn.append("IT / সফটওয়্যার / ইঞ্জিনিয়ারিং")
            prof_bits_hi.append("IT / सॉफ्टवेयर / इंजीनियरिंग")
        if ven and _bnn_connected(sat, ven):
            prof_bits_en.append("Hospitality / Design / Luxury")
            prof_bits_bn.append("হোটেল / ডিজাইন / লাক্সারি")
            prof_bits_hi.append("होटल / डिज़ाइन / लक्ज़री")
        if sun and _bnn_connected(sat, sun):
            prof_bits_en.append("MNC Transfer / Corporate Leadership")
            prof_bits_bn.append("MNC ট্রান্সফার / কর্পোরেট নেতৃত্ব")
            prof_bits_hi.append("MNC ट्रांसफर / कॉर्पोरेट नेतृत्व")
        foreign_insights.append(item(
            ("Foreign Career", "বিদেশ কর্মসংস্থান", "विदेश करियर"),
            ("Saturn + Rahu Global Work Yoga", "শনি + রাহু বিদেশ কর্মযোগ", "शनि + राहु विदेश नौकरी योग"),
            (
                "Saturn linked with Rahu opens overseas jobs, global clients & remote income"
                + (f" — especially in {', '.join(prof_bits_en)}." if prof_bits_en else "."),
                "শনি ও রাহুর সংযোগ বিদেশে চাকরি, গ্লোবাল ক্লায়েন্ট ও বৈদেশিক আয়ের দরজা খোলে"
                + (f" — বিশেষত {', '.join(prof_bits_bn)} ক্ষেত্রে।" if prof_bits_bn else "।"),
                "शनि व राहु का संबंध विदेश में नौकरी, ग्लोबल क्लाइंट व विदेशी आय देता है"
                + (f" — विशेषतः {', '.join(prof_bits_hi)} में।" if prof_bits_hi else "।"),
            ),
            "positive",
        ))

    if mer and rah:
        dir_ref_sign = mer if _trine(rah, mer) else (rah or moon_sign)
        d_tup = _DIRECTION_MAP.get(dir_ref_sign, _DIRECTION_MAP[1])
        study_ok = _bnn_connected(mer, jup or mer) and _bnn_connected(mer, rah)
        pr_ok = bool(sun and _bnn_connected(sun, rah))
        foreign_insights.append(item(
            ("Study, PR & Direction", "উচ্চশিক্ষা, PR ও দিকনির্দেশ", "उच्च शिक्षा, PR व दिशा"),
            ("Foreign Education / Country Direction / PR Timing", "বিদেশ শিক্ষা, দেশ-দিক ও PR সময়সীমা", "विदेश शिक्षा, देश-दिशा एवं PR योग"),
            (
                f"Favorable overseas direction by sign group: {d_tup[0]}. "
                + ("Mercury+Jupiter+Rahu favors foreign degrees/scholarships. " if study_ok else "")
                + ("Sun+Rahu activates PR/visa approval cycles prominently around ages 22–24 and 27–30; balance documents cleanly if Mars/Ketu also touches Sun." if pr_ok else "Double-check visa paperwork during Rahu-Mercury sub-periods."),
                f"রাশিচক্র অনুযায়ী শুভ বিদেশী দিক: {d_tup[1]}। "
                + ("বুধ+বৃহস্পতি+রাহু যোগ বিদেশে উচ্চশিক্ষা ও বৃত্তিতে সহায়ক। " if study_ok else "")
                + ("সূর্য+রাহু ২২–২৪ ও ২৭–৩০ বছর বয়সে PR/ভিসা অনুমোদন ত্বরান্বিত করে; মঙ্গল/কেতুর প্রভাব থাকলে নথি যাচাই জরুরি।" if pr_ok else "রাহু-বুধ দশায় ভিসা নথিপত্র নিখুঁত রাখা শুভ।"),
                f"राशि समूह से शुभ विदेश दिशा: {d_tup[2]}। "
                + ("बुध+गुरु+राहु उच्च शिक्षा व छात्रवृत्ति में सहायक है। " if study_ok else "")
                + ("सूर्य+राहु 22–24 व 27–30 वर्ष में PR/वीज़ा स्वीकृति देता है; मंगल/केतु संपर्क में कागजात की जांच रखें।" if pr_ok else "राहु-बुध अवधि में वीज़ा दस्तावेज भली-भांति जांचें।"),
            ),
        ))

    add_domain(
        "foreign_travel",
        ("Foreign Travel, Study, PR & Global Career (BNN)", "বিদেশ যাত্রা, উচ্চশিক্ষা, PR ও প্রবাস যোগ (BNN)", "विदेश यात्रा, शिक्षा, PR एवं करियर (BNN)"),
        ("Jupiter+Moon, companions, IT/MNC & country directions", "বৃহস্পতি+চন্দ্র, সহযাত্রী, কর্মক্ষেত্র ও দেশ-দিক", "गुरु+चंद्र, सहयात्री, नौकरी व दिशा निर्णय"),
        foreign_insights,
    )

    # ------------------------------------------------------------------
    # 6. Childbirth & Progeny Notes (bnn_childbirth_notes.pdf)
    # ------------------------------------------------------------------
    child_insights: list[dict[str, str]] = []
    if jup:
        son_promise = bool(sun and _progeny_connected(jup, sun))
        daughter_promise = bool(ven and _progeny_connected(jup, ven))
        # Count favorable planets in Jupiter trine (1,5,9)
        trine_count = sum(1 for pl in ("Sun", "Moon", "Mercury", "Venus", "Mars") if signs.get(pl) and _trine(jup, signs[pl]))
        p_note_en = f"{'Sun (Son)' if son_promise else ''}{' & ' if (son_promise and daughter_promise) else ''}{'Venus (Daughter)' if daughter_promise else ''}"
        p_note_bn = f"{'সূর্য (পুত্র)' if son_promise else ''}{' ও ' if (son_promise and daughter_promise) else ''}{'শুক্র (কন্যা)' if daughter_promise else ''}"
        p_note_hi = f"{'सूर्य (पुत्र)' if son_promise else ''}{' एवं ' if (son_promise and daughter_promise) else ''}{'शुक्र (पुत्री)' if daughter_promise else ''}"
        if son_promise or daughter_promise:
            child_insights.append(item(
                ("Progeny Promise", "সন্তান যোগ", "संतान योग"),
                (f"Promise Confirmed via {p_note_en}", f"সন্তান যোগ নিশ্চিত: {p_note_bn}", f"संतान प्रॉमिस सक्रिय: {p_note_hi}"),
                (
                    f"Evaluating Sun (1st son), Venus (1st daughter), Mars (2nd son) & Mercury (2nd daughter / 3rd child) in 1/2/3/5/7/9/11 from Jiva Jupiter ({trine_count} supportive planet(s) in Jupiter's trine); retrograde/8th Jupiter tilts toward more daughters.",
                    f"বৃহস্পতি থেকে ১/২/৩/৫/৭/৯/১১ ভাবে {p_note_bn} অবস্থিত (গুরুর ত্রিকোণে {trine_count}টি অনুকূল গ্রহ)। প্রয়োজনে ২য় পুত্র মঙ্গল ও ২য় কন্যা/৩য় সন্তান বুধ থেকে বিচার্য।",
                    f"गुरु से 1/2/3/5/7/9/11वें भाव में {p_note_hi} स्थित हैं (गुरु के त्रिकोण में {trine_count} अनुकूल ग्रह); दूसरा पुत्र मंगल व दूसरी पुत्री/तीसरी संतान बुध से देखी जाती है।",
                ),
                "positive",
            ))

        # Delay vs Medical care flags
        no_ssj = not (
            (sun and _bnn_connected(sun, jup))
            or (sat and _bnn_connected(sat, jup))
            or (sun and sat and _bnn_connected(sun, sat))
        )
        if no_ssj:
            child_insights.append(item(
                ("Timing Caution", "সময় সতর্কতা", "विलंब संकेत"),
                ("No Direct Sun–Saturn–Jupiter Chain (Longer Wait Window)", "সূর্য-শনি-বৃহস্পতির সরাসরি সংযোগ অনুপস্থিত", "सूर्य-शनि-गुरु प्रत्यक्ष संबंध का अभाव"),
                (
                    "BNN notes that when Sun, Saturn and Jupiter lack mutual link, childbirth can take extra years until transit Jupiter bridges them.",
                    "সূর্য, শনি ও বৃহস্পতির পারস্পরিক সংযোগ না থাকলে সন্তান লাভে কিছুটা দীর্ঘ বিলম্ব হতে পারে; গোচর বৃহস্পতি সেতুবন্ধন করলে যোগ সক্রিয় হয়।",
                    "सूर्य, शनि व गुरु के बीच संबंध न होने पर संतान प्राप्ति में विलंब संभव है; गोचर गुरु संबंध बनाते ही संतान सुख मिलता है।",
                ),
                "caution",
            ))

        # Special situations: Adoption / IVF / C-Section / Twins
        fifth_from_jup = ((jup + 4 - 1) % 12) + 1
        spec_flags_en, spec_flags_bn, spec_flags_hi = [], [], []
        if moo == fifth_from_jup or fifth_from_jup == 4:
            spec_flags_en.append("Adoption/foster care affinity (Moon/Cancer 5th from Jupiter)")
            spec_flags_bn.append("দত্তক বা পালন-সন্তান যোগ (বৃহস্পতির ৫মে চন্দ্র/কর্কট)")
            spec_flags_hi.append("गोद लेने का योग (गुरु से 5वें भाव में चंद्र/कर्क)")
        if (moo == fifth_from_jup and mar == fifth_from_jup) or (_bnn_connected(jup, mar) and sat and _bnn_connected(jup, sat)):
            spec_flags_en.append("Assisted conception / IVF friendliness (Mars linking Moon/Jupiter)")
            spec_flags_bn.append("আধুনিক চিকিৎসা / IVF সহায়ক যোগ (মঙ্গল-চন্দ্র-বৃহস্পতি)")
            spec_flags_hi.append("IVF / आधुनिक चिकित्सा सहायता योग (मंगल-चंद्र-गुरु)")
        if mar and _bnn_strong(jup, mar):
            spec_flags_en.append("Cesarean / surgical delivery readiness (direct Jupiter–Mars link)")
            spec_flags_bn.append("সিজারিয়ান বা অস্ত্রোপচারের মাধ্যমে সন্তান প্রসবের সম্ভাবনা (বৃহস্পতি-মঙ্গল সংযোগ)")
            spec_flags_hi.append("सीजेरियन (C-Section) डिलीवरी संकेत (गुरु-मंगल सीधा संबंध)")
        if sun and rah and sun == rah:
            spec_flags_en.append("Sun+Rahu note: twins/two-son potential alongside extra prenatal medical monitoring")
            spec_flags_bn.append("সূর্য+রাহু যুতি: যমজ সন্তান বা বিশেষ প্রসবকালীন চিকিৎসা যত্নের নির্দেশ")
            spec_flags_hi.append("सूर्य+राहु युति: जुड़वां संतान या गर्भावस्था में विशेष चिकित्सकीय देखभाल का संकेत")
        if spec_flags_en:
            child_insights.append(item(
                ("Special Childbirth Notes", "বিশেষ প্রসব ও চিকিৎসা সূত্র", "विशेष प्रसव व चिकित्सा संकेत"),
                ("Delivery Mode, IVF / Twins & Prenatal Care", "প্রসবের ধরন, যমজ বা চিকিৎসা পরামর্শ", "डिलीवरी, IVF / जुड़वां व स्वास्थ्य निर्देश"),
                ("; ".join(spec_flags_en) + ".", "। ".join(spec_flags_bn) + "।", "। ".join(spec_flags_hi) + "।"),
            ))

    add_domain(
        "childbirth_progeny",
        ("Childbirth & Progeny Forecast (BNN)", "সন্তান যোগ, সময় ও বিশেষ চিকিৎসা সূত্র (BNN)", "संतान प्राप्ति, समय एवं चिकित्सा सूत्र (BNN)"),
        ("Sun/Venus/Mars/Mercury progeny sequence & care notes", "সূর্য/শুক্র/মঙ্গল/বুধ সন্তানক্রম ও প্রসব যত্ন", "सूर्य/शुक्र/मंगल/बुध संतान क्रम व सावधानियाँ"),
        child_insights,
    )

    # ------------------------------------------------------------------
    # 7. Property, Real Estate, Rental & Disputes (25 FAQs)
    # ------------------------------------------------------------------
    prop_insights: list[dict[str, str]] = []
    if jup and mar and ven:
        owns_home = _trine(jup, mar) or _trine(jup, ven) or _rel(jup, mar) == 2 or _rel(jup, ven) == 2
        prop_insights.append(item(
            ("Own Home vs Rent", "নিজস্ব গৃহ বনাম ভাড়া", "स्वयं का घर या किराया"),
            (
                "Strong Own-Home Ownership Yoga (Jupiter -> Mars/Venus)" if owns_home else "Real Estate Requires Spouse/Family Alignment or Strong Transit",
                "নিজস্ব বাড়ি ও স্থায়ী সম্পত্তি যোগ প্রবল" if owns_home else "গোচর বা পরিবার/জীবনসঙ্গীর নামে সম্পত্তি ক্রয় শুভ",
                "स्वयं का मकान व स्थायी संपत्ति योग प्रबल" if owns_home else "गोचर या जीवनसाथी/संतान के नाम पर संपत्ति खरीद लाभकारी",
            ),
            (
                "Jiva Jupiter connects cleanly with land Karaka Mars or home Karaka Venus, assuring owned real estate; best purchase years occur when transit Jupiter activates natal Mars/Venus."
                if owns_home
                else "Weak direct link between natal Jupiter and Mars favors buying during strong Jupiter/Saturn transits or registering jointly in spouse/children's name.",
                "জীবকারক বৃহস্পতির সাথে ভূমি-কারক মঙ্গল বা গৃহ-কারক শুক্রের সংযোগ থাকায় নিজস্ব বাড়ি/সম্পত্তি নিশ্চিত হয়।"
                if owns_home
                else "জন্মছকে নিজস্ব মঙ্গলের বল কম হলে জীবনসঙ্গী বা সন্তানের নামে সম্পত্তি নিবন্ধন পরিবারের জন্য বিশেষ শুভ।",
                "जीवकारक गुरु का भूमि कारक मंगल या गृह कारक शुक्र से संबंध होने पर अपना मकान निश्चित बनता है।"
                if owns_home
                else "मंगल कमजोर होने पर शुक्र/बुध (जीवनसाथी या संतान) के नाम संपत्ति लेना अत्यंत समृद्धिकारक होता है।",
            ),
            "positive" if owns_home else "neutral",
        ))

    if mar:
        types_en, types_bn, types_hi = [], [], []
        if ven and rah and _bnn_connected(mar, ven) and _bnn_connected(mar, rah):
            types_en.append("Luxury Bungalow/Penthouse (Mars+Venus+Rahu)")
            types_bn.append("আধুনিক বিলাসবহুল ফ্ল্যাট/বাংলো (মঙ্গল+শুক্র+রাহু)")
            types_hi.append("आलीशान बंगला/पेंटहाउस (मंगल+शुक्र+राहु)")
        if mer and _bnn_connected(mar, mer):
            types_en.append("Multiple properties & commercial shops (Mars+Mercury)")
            types_bn.append("একাধিক সম্পত্তি ও বাণিজ্যিক দোকান (মঙ্গল+বুধ)")
            types_hi.append("एक से अधिक संपत्ति व कमर्शियल दुकान (मंगल+बुध)")
        if mer and ven and _trine(mar, mer) and _trine(mar, ven):
            types_en.append("Regular lifetime rental income (Mars+Mercury+Venus)")
            types_bn.append("নিয়মিত ভাড়া/রেন্টাল ইনকাম যোগ (মঙ্গল+বুধ+শুক্র)")
            types_hi.append("नियमित किराया/रेंटल आय योग (मंगल+बुध+शुक्र)")
        if sat and _bnn_connected(mar, sat):
            types_en.append("Constructed/ancestral/agri land & EMI-backed home (Saturn+Mars)")
            types_bn.append("কৃষিজমি, নির্মাণ বা ঋণ/EMI সহ বাড়ি (শনি+মঙ্গল)")
            types_hi.append("कृषि भूमि, निर्माण कार्य व होम लोन से संपत्ति (शनि+मंगल)")
        p_dir = _PROP_SIGN_DIR.get(mar, _PROP_SIGN_DIR[1])
        prop_insights.append(item(
            ("Asset Profile & Direction", "সম্পত্তির ধরন ও দিক", "संपत्ति प्रकार एवं दिशा"),
            (
                f"Favorable Real Estate Direction: {p_dir[0]} ({_s(mar, 'en')})",
                f"শুভ সম্পত্তি দিক: {p_dir[1]} দিক ({_s(mar, 'bn')})",
                f"संपत्ति की शुभ दिशा: {p_dir[2]} दिशा ({_s(mar, 'hi')})",
            ),
            (
                (", ".join(types_en) + ". " if types_en else "Independent open plot / constructed home favored by Mars. ")
                + ("Watch title deeds, tax notices & sibling alignment closely before buying." if (ket and _bnn_connected(mar, ket)) or (rah and _bnn_connected(mar, rah)) else "Clean legal title outlook with steady appreciation."),
                (", ".join(types_bn) + "। " if types_bn else "মঙ্গলের প্রভাবে স্বাধীন জমি বা গৃহ যোগ। ")
                + ("মঙ্গল+কেতু/রাহু সংযোগ থাকলে কেনার আগে কাগজপত্র ও ভাই-বোনদের সাথে স্পষ্টতা রাখুন।" if (ket and _bnn_connected(mar, ket)) or (rah and _bnn_connected(mar, rah)) else "পরিষ্কার মালিকানা ও দীর্ঘমেয়াদী মূল্যবৃদ্ধির যোগ।"),
                (", ".join(types_hi) + "। " if types_hi else "मंगल के अनुसार स्वतंत्र प्लॉट या मकान शुभ। ")
                + ("मंगल+केतु/राहु प्रभाव होने पर रजिस्ट्री व टाइटल डीड की जांच अवश्य करें।" if (ket and _bnn_connected(mar, ket)) or (rah and _bnn_connected(mar, rah)) else "स्वच्छ स्वामित्व व निरंतर संपत्ति वृद्धि का योग।"),
            ),
        ))

    add_domain(
        "property_vehicle",
        ("Property, Real Estate, Rental & Legal Safety (BNN)", "গৃহ, জমি, রেন্টাল ইনকাম ও সম্পত্তি নিরাপত্তা (BNN)", "संपत्ति, मकान, किराया एवं सुरक्षा सूत्र (BNN)"),
        ("Self home vs rent, directions, EMI & title deeds", "নিজস্ব গৃহ, শুভ দিক, লোন ও দলিল সুরক্ষা", "अपना मकान, शुभ दिशा, लोन व कानूनी सुरक्षा"),
        prop_insights,
    )

    # ------------------------------------------------------------------
    # 8. Medical Astrology — Planets + Lagna & Moon Rashis (MEDICAL ASTRO 1)
    # ------------------------------------------------------------------
    med_insights: list[dict[str, str]] = []
    # Check Lagna Rashi & Moon Rashi organ maps
    if 1 <= d1_asc_sign <= 12:
        t_asc = _MEDICAL_SIGNS[d1_asc_sign]
        med_insights.append(item(
            ("Lagna Rashi Body Map", "লগ্ন রাশি স্বাস্থ্য মানচিত্র", "लग्न राशि स्वास्थ्य संकेत"),
            (f"Ascendant in {_s(d1_asc_sign, 'en')}", f"লগ্ন রাশি: {_s(d1_asc_sign, 'bn')}", f"लग्न राशि: {_s(d1_asc_sign, 'hi')}"),
            t_asc,
        ))
    if 1 <= moon_sign <= 12 and moon_sign != d1_asc_sign:
        t_moon = _MEDICAL_SIGNS[moon_sign]
        med_insights.append(item(
            ("Moon Rashi Body Map", "চন্দ্র রাশি স্বাস্থ্য মানচিত্র", "चंद्र राशि स्वास्थ्य संकेत"),
            (f"Moon Rashi in {_s(moon_sign, 'en')}", f"চন্দ্র রাশি: {_s(moon_sign, 'bn')}", f"चंद्र राशि: {_s(moon_sign, 'hi')}"),
            t_moon,
        ))

    # Evaluate planetary triggers per MEDICAL ASTRO 1.pdf
    for pl_name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        h_val = houses.get(pl_name, 0)
        s_val = signs.get(pl_name, 0)
        if not h_val and not s_val:
            continue
        crit_h = h_val in MEDICAL_CRITICAL_HOUSES[pl_name]
        # Malefic conjunct/same-sign check
        conj_enemies: list[str] = []
        if s_val:
            if pl_name in ("Sun", "Moon", "Mars"):
                conj_enemies = [e for e in ("Rahu", "Ketu", "Saturn") if signs.get(e) == s_val]
            elif pl_name == "Mercury":
                conj_enemies = [e for e in ("Rahu", "Ketu", "Moon") if signs.get(e) == s_val]
            elif pl_name in ("Jupiter", "Rahu", "Saturn"):
                conj_enemies = [p for p, sg in signs.items() if p != pl_name and sg == s_val]
        if crit_h or (pl_name != "Saturn" and conj_enemies and pl_name != "Jupiter") or (pl_name == "Saturn" and crit_h and conj_enemies):
            triggers_en = ([f"House {h_val}"] if crit_h else []) + ([f"with {'+'.join(conj_enemies)}"] if conj_enemies else [])
            triggers_bn = ([f"{h_val}-ম ভাব"] if crit_h else []) + ([f"{'+'.join(_p(x, 'bn') for x in conj_enemies)}-এর সাথে"] if conj_enemies else [])
            triggers_hi = ([f"{h_val}वाँ भाव"] if crit_h else []) + ([f"{'+'.join(_p(x, 'hi') for x in conj_enemies)} के साथ"] if conj_enemies else [])
            med_insights.append(item(
                ("Medical Trigger", "চিকিৎসা সতর্কতা", "चिकित्सा संकेत"),
                (
                    f"{pl_name} ({', '.join(triggers_en)})",
                    f"{_p(pl_name, 'bn')} ({', '.join(triggers_bn)})",
                    f"{_p(pl_name, 'hi')} ({', '.join(triggers_hi)})",
                ),
                _MEDICAL_PLANETS[pl_name],
                "caution",
            ))

    add_domain(
        "medical_astrology",
        ("Medical Astrology — Organ & Graha Preventive Map", "মেডিকেল জ্যোতিষ — রাশি ও গ্রহভিত্তিক স্বাস্থ্য মানচিত্র", "मेडिकल ज्योतिष — राशि एवं ग्रह स्वास्थ्य मानचित्र"),
        ("9-planet house triggers & 12-rashi anatomical guidance", "নবগ্রহ ভাব-যোগ ও ১২ রাশির শারীরিক সতর্কতা", "नवग्रह भाव योग व 12 राशियों की स्वास्थ्य सावधानियाँ"),
        med_insights,
    )

    degree_sequence, parivartana_yogas = _compute_degree_and_parivartana(signs, lons, retro, lang)
    age_cycle_progressions = _compute_age_cycle_progressions(signs, age_years=age_years, lang=lang)
    total_insights = sum(len(d["insights"]) for d in domains)
    return {
        "system": "Bhrigu Nandi Nadi (BNN)",
        "gender_context": sex,
        "marriage_karaka": karaka_name,
        "marriage_karaka_local": _p(karaka_name, lang),
        "retrograde_planets": sorted(retro),
        "total_insights": total_insights,
        "domains": domains,
        "degree_sequence": degree_sequence,
        "parivartana_yogas": parivartana_yogas,
        "age_cycle_progressions": age_cycle_progressions,
    }
