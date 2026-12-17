"""Multi-canon Dasha extensions unifying all client resources for /dasha-calculator.

Reuses existing canonical modules without duplicating formulas:
1. KP Astrology DBA (Dasha-Bhukti-Antara) House Significators & Untenanted/Retrograde Rules
2. Jaimini Chara Dasha (jaimini.py)
3. Kalachakra Dasha with Deha/Jeeva & Savya/Apasavya (vedic_advanced_charts.py)
4. Ashtottari Dasha 28-Star incl. Abhijit (vedic_advanced_charts.py)
5. Tajika Mudda Annual Dasha (mudda_dasha.py)
6. 1952 Lal Kitab 35-Year Cycle & Dynamic Beej Mantra / Upay (lal_kitab_engine.py)
7. Vedic Numerology 4-Tier 45-Year Dasha (vedic_numerology.py)
8. BNN Retrograde Past Karma, Guru Gochar Rounds & Medical Astrology Organ Map + Siddh Sutras
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from app.services.astrology.gochar import SIGNS_BN as SIGN_BN
from app.services.astrology.gochar import SIGNS_EN as SIGN_EN
from app.services.astrology.gochar import SIGNS_HI as SIGN_HI
from app.services.astrology.jaimini import chara_dasha
from app.services.astrology.lal_kitab_engine import cycle_35, debts
from app.services.astrology.mudda_dasha import lord_at, mudda_dasha
from app.services.astrology.numerology_engine import calculate_bhagyank, calculate_mulank
from app.services.astrology.siddh_sutras import evaluate_kundli_siddh_sutras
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

# Authentic Vedic Tantrokta/Pauranik Beej Mantras & Weekday Remedies per Graha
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
            "Digestion, eyes (R male / L female), acidity, blood pressure & vitality",
            "পাকস্থলী, দৃষ্টিশক্তি, অ্যাসিডিটি, রক্তচাপ ও জীবনীশক্তি",
            "पाचन तंत्र, नेत्र, एसिडिटी, रक्तचाप व प्राण ऊर्जा",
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
            "Mind/sleep rhythm, lungs/chest, cold/kapha & emotional balance",
            "মন ও নিদ্রা, বক্ষ-ফুসফুস, শ্লেষ্মা-সর্দি এবং মানসিক স্থিরতা",
            "मन व नींद, फेफड़े-वक्ष, कफ दोष और भावनात्मक संतुलन",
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
            "Blood purity, blood pressure, joints, injuries/cuts & heat balance",
            "রক্ত, রক্তচাপ, অস্থিসন্ধি, চোট-আঘাত ও দেহের পিত্ত-উত্তাপ",
            "रक्त, रक्तचाप, जोड़, चोट-कट व शरीर की ऊष्मा",
        ),
    },
    "Mercury": {
        "mantra_dev": "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः",
        "mantra_bn": "ওঁ ব্রাং ব্রীং ব্রৌং সঃ বুধায় নমঃ",
        "mantra_en": "Om Braam Breem Braum Sah Budhaya Namah",
        "day": ("Wednesday", "বুধবার", "बुधवार"),
        "charity": (
            "Feed green fodder to cows and offer green moong / Vishnu Sahasranama on Wednesdays.",
            "বুধবার গরুকে সবুজ ঘাস খাওয়ান, সবুজ মুগ দান ও বিষ্ণু সহস্রনাম পাঠ করুন।",
            "बुधवार को गाय को हरा चारा खिलाएं, साबुत हरी मूंग दान व विष्णु सहस्रनाम पाठ करें।",
        ),
        "organ": (
            "Nervous system, skin, speech, throat & mental stamina",
            "স্নায়ুতন্ত্র, ত্বক, বাক্‌শক্তি, গলা এবং মানসিক একাগ্রতা",
            "तंत्रिका तंत्र, त्वचा, वाणी, गला व मानसिक क्षमता",
        ),
    },
    "Jupiter": {
        "mantra_dev": "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः",
        "mantra_bn": "ওঁ গ্রাং গ্রীং গ্রৌং সঃ গুরবে নমঃ",
        "mantra_en": "Om Graam Greem Graum Sah Gurave Namah",
        "day": ("Thursday", "বৃহস্পতিবার", "गुरुवार"),
        "charity": (
            "Apply saffron/turmeric tilak and donate chana dal or bananas on Thursdays.",
            "বৃহস্পতিবার জাফরান/হলুদের তিলক ধারণ ও ছোলার ডাল বা কলা দান করুন।",
            "गुरुवार को केसर/हल्दी का तिलक लगाएं तथा चना दाल व केले दान करें।",
        ),
        "organ": (
            "Liver, gallbladder, respiratory breath, neck/back & metabolic balance",
            "লিভার, শ্বাসযন্ত্র, ঘাড়-কোমর ও শরীরের মেদ-বিপাক ক্রিয়া",
            "लीवर, श्वसन तंत्र, गर्दन-कमर व पाचन संतुलन",
        ),
    },
    "Venus": {
        "mantra_dev": "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः",
        "mantra_bn": "ওঁ দ্রাং দ্রীং দ্রৌং সঃ শুক্রায় নমঃ",
        "mantra_en": "Om Draam Dreem Draum Sah Shukraya Namah",
        "day": ("Friday", "শুক্রবার", "शुक्रवार"),
        "charity": (
            "Offer white flowers/perfume, respect spouse/women, and donate rice or curd on Fridays.",
            "শুক্রবার সাদা ফুল ও সুগন্ধি অর্পণ, নারীর সম্মান রক্ষা ও দই-চাল দান করুন।",
            "शुक्रवार को सफेद पुष्प अर्पित करें, जीवनसाथी का सम्मान करें व चावल/दही दान करें।",
        ),
        "organ": (
            "Kidneys, urinary tract, hormones, eyes & reproductive vitality",
            "কিডনি, মূত্রাশয়, হরমোন, দৃষ্টি ও প্রজনন স্বাস্থ্য",
            "गुर्दे (किडनी), मूत्र तंत्र, हार्मोन व प्रजनन स्वास्थ्य",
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
            "Bones, knees/joints, chronic fatigue, teeth & neurological nerves",
            "হাড়, হাঁটু ও অস্থিসন্ধি, দীর্ঘস্থায়ী ক্লান্তি এবং স্নায়বিক চাপ",
            "हड्डियां, घुटने व जोड़, दीर्घकालिक थकान व नसों की कमजोरी",
        ),
    },
    "Rahu": {
        "mantra_dev": "ॐ भ्रां भ्रीं भ्रौं सः राहवे नमः",
        "mantra_bn": "ওঁ ভ্রাং ভ্রীং ভ্রৌং সঃ রাহবে নমঃ",
        "mantra_en": "Om Bhraam Bhreem Bhraum Sah Rahave Namah",
        "day": ("Saturday", "শনিবার", "शनिवार"),
        "charity": (
            "Keep silver square/ball or serve stray dogs and avoid clutter around sleeping space.",
            "রূপার চৌকো টুকরো সঙ্গে রাখুন, শোবার ঘর পরিপাটি রাখুন ও কুকুরকে খাওয়ান।",
            "चांदी का चौकोर टुकड़ा पास रखें, शयन कक्ष साफ रखें व श्वान को भोजन दें।",
        ),
        "organ": (
            "Allergies, anxiety/overthinking, gut sensitivity & erratic sleep",
            "অ্যালার্জি, দুশ্চিন্তা, পেটের অস্বস্তি ও অনিয়মিত ঘুম",
            "एलर्जी, मानसिक भ्रम/चिंता, पाचन संवेदनशीलता व अनियमित नींद",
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
            "Spine/nerve sensitivity, feet, sudden diagnostic puzzles & urinary care",
            "মেরুদণ্ড-স্নায়ু, পায়ের পাতা, সূক্ষ্ম রোগ ও মূত্রনালীর যত্ন",
            "रीढ़-नसें, पैर, गुप्त स्वास्थ्य लक्षण व मूत्र पथ की सावधानी",
        ),
    },
}

_RETRO_KARMA_BNN: dict[str, tuple[str, str, str]] = {
    "Mars": (
        "Retrograde Mars Dasha activates pending sibling/property disputes and impulsiveness — settle land/contract papers calmly.",
        "বক্রী মঙ্গল দশায় ভাইবোন বা জমি-সম্পত্তি সংক্রান্ত বকেয়া কর্ম ও রাগ নিয়ন্ত্রণ জরুরি।",
        "वक्री मंगल दशा में भाई-बहन या भूमि/संपत्ति के पुराने विवाद और क्रोध नियंत्रण पर ध्यान दें।",
    ),
    "Saturn": (
        "Retrograde Saturn Dasha demands patient endurance; delayed career rewards ripen fully only after disciplined effort.",
        "বক্রী শনি দশায় কাজের ফল কিছুটা দেরিতে এলেও ধৈর্য ও সততায় স্থায়ী প্রতিষ্ঠা মেলে।",
        "वक्री शनि दशा में परिश्रम का पूर्ण फल कुछ विलंब से किंतु स्थायी रूप से प्राप्त होता है।",
    ),
    "Jupiter": (
        "Retrograde Jupiter Dasha reconnects past mentors, resumes paused studies, and calls for practicing wisdom humbly.",
        "বক্রী বৃহস্পতি দশায় পুরোনো গুরু/শিক্ষার সাথে পুনঃসংযোগ ও নম্রভাবে জ্ঞান চর্চা শুভ।",
        "वक्री गुरु दशा में पुराने गुरु/अध्ययन से पुनः जुड़ाव एवं विनम्र आचरण लाभकारी है।",
    ),
    "Venus": (
        "Retrograde Venus Dasha resurfaces unfinished love, marriage expectations, or luxury expenditure lessons.",
        "বক্রী শুক্র দশায় পুরোনো সম্পর্ক, দাম্পত্য প্রত্যাশা বা বিলাসবহুল ব্যয়ের পরীক্ষা আসে।",
        "वक्री शुक्र दशा में पुराने संबंध, दांपत्य अपेक्षाएं अथवा विलासिता व्यय की परीक्षा होती है।",
    ),
    "Mercury": (
        "Retrograde Mercury Dasha brings back old business agreements/clients and favors re-checking paperwork before signing.",
        "বক্রী বুধ দশায় পুরোনো ব্যবসা-চুক্তি ফিরে আসে; যেকোনো কাগজপত্র দু-বার যাচাই করে সই করুন।",
        "वक्री बुध दशा में पुराने व्यापारिक समझौते लौटते हैं; दस्तावेज दो बार जांच कर हस्ताक्षर करें।",
    ),
}


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def _pl(name: str, lang: str) -> str:
    row = PLANET_LOC.get(name)
    return _pick(lang, *row) if row else name


def _sign_name(sign_num_1_to_12: int, lang: str) -> str:
    idx = (sign_num_1_to_12 - 1) % 12
    return {"bn": SIGN_BN[idx], "hi": SIGN_HI[idx]}.get(lang, SIGN_EN[idx])


def _kp_dba_activation(kp_res: Any, running: Any, lang: str) -> dict[str, Any]:
    """Derive KP Dasha-Bhukti-Antara (DBA) active houses & life-event triggers."""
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
        }

    combined: set[int] = set()
    strong_combined: set[int] = set()
    roles: list[dict[str, Any]] = []
    for lvl_en, lvl_bn, lvl_hi, pname in (
        ("Mahadasha", "মহাদশা", "महादशा", md),
        ("Antardasha", "অন্তর্দশা", "अंतर्दशा", ad),
        ("Pratyantardasha", "প্রত্যন্তর্দশা", "प्रत्यंतर्दशा", pd),
    ):
        info = sig_map.get(pname, {"all": [], "strong": [], "star": ""})
        combined.update(info["all"])
        strong_combined.update(info["strong"])
        pobj = p_map.get(pname)
        is_retro = bool(getattr(pobj, "is_retrograde", False))
        star_l = info["star"]
        star_retro = bool(getattr(p_map.get(star_l), "is_retrograde", False)) if star_l else False
        roles.append(
            {
                "level": _pick(lang, lvl_en, lvl_bn, lvl_hi),
                "planet": _pl(pname, lang),
                "planet_key": pname,
                "houses": info["all"],
                "strong_houses": info["strong"],
                "is_untenanted": pname in untenanted,
                "is_retrograde": is_retro,
                "star_lord_retrograde": star_retro,
            }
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

    retro_flags = [
        r["planet"]
        for r in roles
        if r["is_retrograde"] or r["star_lord_retrograde"]
    ]
    retro_note = (
        _pick(
            lang,
            f"KP Retrograde Note: {', '.join(retro_flags)} in retrograde/retro-star influence may postpone exact culmination until direct transit or next PD.",
            f"KP বক্রী সতর্কতা: চলমান DBA চক্রে {', '.join(retro_flags)} বক্রী বা বক্রী-নক্ষত্রে থাকায় ফলাফল সামান্য বিলম্বে পূর্ণতা পেতে পারে।",
            f"KP वक्री संकेत: {', '.join(retro_flags)} के वक्री या वक्री नक्षत्र प्रभाव से परिणाम कुछ विलंब से पूर्ण हो सकते हैं।",
        )
        if retro_flags
        else _pick(
            lang,
            "All three active DBA lords operate free of retrograde stalling — clear execution momentum.",
            "সক্রিয় MD, AD ও PD তিন স্তরেই বক্রী বাধা না থাকায় কর্মফলের গতি স্পষ্ট ও মসৃণ।",
            "सक्रिय MD, AD व PD तीनों स्तर वक्री अवरोध से मुक्त हैं — परिणाम गतिशील रहेंगे।",
        )
    )

    return {
        "roles": roles,
        "joint_houses": sorted(combined),
        "strong_houses": sorted(strong_combined),
        "retrograde_note": retro_note,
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
    """Build multi-canon Dasha bundle reusing Jaimini, Kalachakra, Ashtottari, Mudda, Lal Kitab, Numerology & BNN."""
    running = kp_res.current_running_dasha
    lons: dict[str, float] = {}
    houses_map: dict[str, int] = {}
    d1_chart_planets: list[dict[str, Any]] = []
    retro_set: set[str] = set()

    for p in kp_res.planets or []:
        lons[p.name] = float(p.longitude)
        if p.name != "Asc":
            houses_map[p.name.lower()] = int(getattr(p, "bhav_house", 1))
        if getattr(p, "is_retrograde", False):
            retro_set.add(p.name)
        d1_chart_planets.append(
            {
                "name": p.name,
                "sign_num": int(p.sign_index) + 1,
                "house_num": int(getattr(p, "bhav_house", 1)),
                "is_retrograde": bool(getattr(p, "is_retrograde", False)),
            }
        )

    # Ensure all 9 Lal Kitab planets exist in houses_map
    for lk_p in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"):
        houses_map.setdefault(lk_p, 1)

    age_years = max(0.0, (eval_dt - birth_dt).total_seconds() / (365.25 * 86400.0))

    # 1. KP DBA Activation
    kp_dba = _kp_dba_activation(kp_res, running, lang) if running else {}

    # 2. Jaimini Chara Dasha
    chara_res: dict[str, Any] = {}
    try:
        birth_naive = birth_dt.replace(tzinfo=None)
        eval_naive = eval_dt.replace(tzinfo=None)
        raw_chara = chara_dasha(asc_sign=asc_sign_index + 1, lons=lons, birth=birth_naive, now=eval_naive)
        curr_md_ch = next((p for p in raw_chara["periods"] if p["is_current"]), raw_chara["periods"][0] if raw_chara["periods"] else None)
        curr_ad_ch = (
            next((a for a in curr_md_ch["antardashas"] if a["is_current"]), curr_md_ch["antardashas"][0])
            if curr_md_ch and curr_md_ch.get("antardashas")
            else None
        )
        chara_res = {
            "direction": raw_chara["direction"],
            "current_sign": _sign_name(curr_md_ch["sign"], lang) if curr_md_ch else "-",
            "current_lord": _pl(curr_md_ch["lord"], lang) if curr_md_ch else "-",
            "current_antar_sign": _sign_name(curr_ad_ch["sign"], lang) if curr_ad_ch else "-",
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

    # 3. Kalachakra Dasha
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
            "gati": raw_kc.get("balance_text") or "",
            "current_md": (kc_cur_md or {}).get("sign_local") or (kc_cur_md or {}).get("sign") or raw_kc.get("balance_sign") or "",
            "current_ad": (kc_cur_ad or {}).get("sign_local") or (kc_cur_ad or {}).get("sign") or "",
            "periods": kc_maha,
        }
    except Exception:
        kc_res = {}

    # 4. Ashtottari Dasha
    ash_res: dict[str, Any] = {}
    try:
        raw_ash = calculate_ashtottari_dasha(moon_lon=moon_lon, birth_dt=birth_dt, now_dt=eval_dt, lang=lang)
        ash_maha = raw_ash.get("mahadashas", [])
        ash_cur_md = next((m for m in ash_maha if m.get("is_current")), ash_maha[0] if ash_maha else None)
        ash_antars = (ash_cur_md or {}).get("antardashas", [])
        ash_cur_ad = next((a for a in ash_antars if a.get("is_current")), ash_antars[0] if ash_antars else None)
        ash_res = {
            "current_md": (ash_cur_md or {}).get("lord_local") or (ash_cur_md or {}).get("lord") or raw_ash.get("balance_planet") or "",
            "current_ad": (ash_cur_ad or {}).get("lord_local") or (ash_cur_ad or {}).get("lord") or "",
            "periods": ash_maha,
        }
    except Exception:
        ash_res = {}

    # 5. Mudda Dasha (Current solar birthday -> next birthday)
    mudda_res: dict[str, Any] = {}
    try:
        completed_yrs = max(0, int(age_years))
        v_start = birth_dt + timedelta(days=completed_yrs * 365.2425)
        v_end = birth_dt + timedelta(days=(completed_yrs + 1) * 365.2425)
        m_rows = mudda_dasha(moon_lon, completed_yrs, v_start, v_end)
        active_m = lord_at(m_rows, eval_dt) or (m_rows[0]["lord"] if m_rows else "Sun")
        mudda_res = {
            "varsha_year": completed_yrs + 1,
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

    # 6. 1952 Lal Kitab 35-Year Cycle & Remedies
    lk_cycle: dict[str, Any] = {}
    try:
        c35 = cycle_35(age_years)
        lk_cycle = {
            "active_planet": _pl(c35["planet"].title(), lang),
            "round": c35["round"],
            "from_age": c35["from_age"],
            "to_age": c35["to_age"],
            "sequence": [{"planet": _pl(x["planet"].title(), lang), "years": x["years"]} for x in c35["sequence"]],
        }
    except Exception:
        lk_cycle = {}

    # 7. Vedic Numerology 4-Tier Dasha (Mulank + Bhagyank)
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
        # Compute 3rd-tier Pratyantar number/window inside active Antardasha
        pd_num = None
        if cur_ad_n:
            try:
                ad_s = datetime.fromisoformat(cur_ad_n["start_date"]).date()
                ad_e = datetime.fromisoformat(cur_ad_n["end_date"]).date()
                total_ad_d = max(1, (ad_e - ad_s).days)
                cursor_d = 0
                pd_n = cur_ad_n["number"]
                ev_d = eval_dt.date()
                for _ in range(9):
                    cursor_d += pd_n
                    seg_e = ad_s + timedelta(days=round(total_ad_d * cursor_d / 45))
                    if ev_d <= seg_e or _ == 8:
                        pd_num = pd_n
                        break
                    pd_n = (pd_n % 9) + 1
            except Exception:
                pd_num = None
        num_dasha = {
            "mulank": mulank,
            "bhagyank": bhagyank,
            "md": (cur_md_n or {}).get("number"),
            "ad": (cur_ad_n or {}).get("number"),
            "pd": pd_num,
            "sd": bhagyank,
            "md_planet": (cur_md_n or {}).get(p_key) or (cur_md_n or {}).get("planet_en", ""),
            "ad_planet": (cur_ad_n or {}).get(p_key) or (cur_ad_n or {}).get("planet_en", ""),
            "synergy_label": (cur_ad_n or {}).get(s_key) or (cur_ad_n or {}).get("synergy_en", ""),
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

    # 8. BNN Retrograde Past-Karma + Guru Round + Medical & Siddh Sutras
    bnn_medical: dict[str, Any] = {}
    try:
        md_name = running.mahadasha if running else "Jupiter"
        ad_name = running.antardasha if running else "Mercury"
        retro_alerts: list[str] = []
        for pname in (md_name, ad_name):
            if pname in retro_set and pname in _RETRO_KARMA_BNN:
                retro_alerts.append(_pick(lang, *_RETRO_KARMA_BNN[pname]))

        guru_round = max(1, int(age_years // 12) + 1)
        siddh_out = evaluate_kundli_siddh_sutras(
            d1_asc_sign=asc_sign_index + 1,
            d1_planets=d1_chart_planets,
            gender=getattr(payload, "gender", "male"),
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
