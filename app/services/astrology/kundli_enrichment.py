"""Unified Kundli Enrichment & Life-Topic Synthesis Engine.

Reuses DivinLink's existing Jaimini, Parashari Graha Drishti, Ashtakavarga,
Avakhada, Client Rashi/Nakshatra rules, Siddh Sutras, and Numerology engines
so `/astrology/kundli` (Web & Mobile) and `/astrology/kundli/pdf` stay 100%
consistent from a single deterministic computation pass.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from app.schemas.astrology import (
    AshtakavargaHouseSummary,
    AshtakavargaPlanetPoints,
    AshtakavargaResult,
    KaalPurushaInsight,
    KundliChartPlanet,
    KundliNumerologySync,
    KundliTopicReportItem,
    NakshatraPredictiveInsight,
)
from app.services.astrology import client_nakshatra_rules, client_rules
from app.services.astrology.badhak import BADHAK_GEMS, badhak_lord
from app.services.astrology.gochar import (
    SEVEN,
    SIGNS_BN,
    SIGNS_EN,
    SIGNS_HI,
    ashtakavarga as compute_bphs_ashtakavarga,
)
from app.services.astrology.graha_drishti import aspect_tables
from app.services.astrology.jaimini import compute_jaimini_chara_karakas, jaimini_report
from app.services.astrology.kundli_house_readings import ChartFacts, pick_lang, topic_points
from app.services.astrology.nakshatra_rules import (
    NAKSHATRAS_MASTER,
    RASHI_TATVA,
    RASHI_VARNA,
    RASHI_VASHYA,
    calculate_paya,
)
from app.services.astrology.numerology_engine import (
    FRIENDSHIP_TABLE,
    calculate_bhagyank,
    calculate_mulank,
    calculate_name_numerology,
)

PLANET_EN_TO_BN: dict[str, str] = {
    "Sun": "সূর্য",
    "Moon": "চন্দ্র",
    "Mars": "মঙ্গল",
    "Mercury": "বুধ",
    "Jupiter": "বৃহস্পতি",
    "Venus": "শুক্র",
    "Saturn": "শনি",
    "Rahu": "রাহু",
    "Ketu": "কেতু",
}

PLANET_EN_TO_HI: dict[str, str] = {
    "Sun": "सूर्य",
    "Moon": "चंद्र",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "गुरु",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु",
}

DIGIT_PLANET_META: dict[int, dict[str, Any]] = {
    1: {
        "planet": "Sun",
        "gem": ("Ruby (Manikya)", "মাণিক্য (Ruby)", "माणिक्य (Ruby)"),
        "color": ("Gold / Copper", "সোনালি / তামাটে", "सुनहरा / तांबा"),
        "day": ("Sunday", "রবিবার", "रविवार"),
        "dir": ("East", "পূর্ব", "पूर्व"),
    },
    2: {
        "planet": "Moon",
        "gem": ("Pearl (Moti)", "মুক্তা (Pearl)", "मोती (Pearl)"),
        "color": ("Milk White / Silver", "সাদা / রুপোলি", "सफेद / चांदी"),
        "day": ("Monday", "সোমবার", "सोमवार"),
        "dir": ("North-West", "উত্তর-পশ্চিম", "उत्तर-पश्चिम"),
    },
    3: {
        "planet": "Jupiter",
        "gem": ("Yellow Sapphire (Pukhraj)", "পোখরাজ (Yellow Sapphire)", "पुखराज (Yellow Sapphire)"),
        "color": ("Yellow / Saffron", "হলুদ / গেরুয়া", "पीला / केसरिया"),
        "day": ("Thursday", "বৃহস্পতিবার", "गुरुवार"),
        "dir": ("North-East", "ঈশান (উত্তর-পূর্ব)", "ईशान (उत्तर-पूर्व)"),
    },
    4: {
        "planet": "Rahu",
        "gem": ("Hessonite (Gomed)", "গোমেদ (Hessonite)", "गोमेद (Hessonite)"),
        "color": ("Smoky Blue", "ধোঁয়াটে নীল", "धूमिल नीला"),
        "day": ("Saturday", "শনিবার", "शनिवार"),
        "dir": ("South-West", "দক্ষিণ-পশ্চিম", "दक्षिण-पश्चिम"),
    },
    5: {
        "planet": "Mercury",
        "gem": ("Emerald (Panna)", "পান্না (Emerald)", "पन्ना (Emerald)"),
        "color": ("Emerald Green", "সবুজ", "हरा"),
        "day": ("Wednesday", "বুধবার", "बुधवार"),
        "dir": ("North", "উত্তর", "उत्तर"),
    },
    6: {
        "planet": "Venus",
        "gem": ("Diamond / White Opal", "হীরা / সাদা ওপাল", "हीरा / सफेद ओपल"),
        "color": ("Cream / Pastel Pink", "ক্রিম / হালকা গোলাপি", "क्रीम / हल्का गुलाबी"),
        "day": ("Friday", "শুক্রবার", "शुक्रवार"),
        "dir": ("South-East", "আগ্নেয় (দক্ষিণ-পূর্ব)", "आग्नेय (दक्षिण-पूर्व)"),
    },
    7: {
        "planet": "Ketu",
        "gem": ("Cat's Eye (Lehsunia)", "বৈদূর্যমণি / ক্যাটস আই", "लहसुनिया"),
        "color": ("Earthy Saffron", "মাটি / গেরুয়া", "गेरुआ / भूरा"),
        "day": ("Tuesday", "মঙ্গলবার", "मंगलवार"),
        "dir": ("North-East", "ঈশান", "ईशान"),
    },
    8: {
        "planet": "Saturn",
        "gem": ("Blue Sapphire (Neelam)", "নীলা (নীলম)", "नीलम (Blue Sapphire)"),
        "color": ("Deep Navy / Royal Blue", "গাঢ় নীল", "गहरा नीला"),
        "day": ("Saturday", "শনিবার", "शनिवार"),
        "dir": ("West", "পশ্চিম", "पश्चिम"),
    },
    9: {
        "planet": "Mars",
        "gem": ("Red Coral (Moonga)", "প্রবাল (Red Coral)", "मूंगा (Red Coral)"),
        "color": ("Coral Red", "লাল / প্রবাল", "लाल / मूंगा"),
        "day": ("Tuesday", "মঙ্গলবার", "मंगलवार"),
        "dir": ("South", "দক্ষিণ", "दक्षिण"),
    },
}

KAAL_PURUSHA_BODY_PARTS: dict[int, tuple[tuple[str, str, str], tuple[str, str, str]]] = {
    1: (("Head, Cranium & Eyes", "মস্তক ও চক্ষু", "मस्तक व नेत्र"), ("Self-identity, vitality & new initiative", "ব্যক্তিত্ব, প্রাণশক্তি ও নব-সূচনা", "व्यक्तित्व, प्राणशक्ति व नई पहल")),
    2: (("Face, Throat & Voice", "মুখমণ্ডল, কণ্ঠ ও বাণী", "मुख, कंठ व वाणी"), ("Accumulated wealth, family & nourishment", "সঞ্চিত ধন, পরিবার ও আহার", "संचित धन, कुटुंब व पोषण")),
    3: (("Shoulders, Arms & Lungs", "কাঁধ, বাহু ও ফুসফুস", "कंधे, बाहु व श्वसन"), ("Courage, siblings & skilled communication", "পরাক্রম, ভ্রাতৃত্ব ও যোগাযোগ", "पराक्रम, भाई-बहन व संचार")),
    4: (("Chest, Heart & Stomach Upper", "বক্ষ, হৃদয় ও পাকস্থলী", "हृदय, वक्ष व आमाशय"), ("Mother, residence, vehicles & inner peace", "মাতা, গৃহসুখ, যানবাহন ও মানসিক শান্তি", "माता, घर, वाहन व मानसिक शांति")),
    5: (("Stomach, Spine & Heart Rhythm", "উদর ও মেরুদণ্ড", "उदर व मेरुदंड"), ("Intellect, progeny, mantra & speculative merit", "বিদ্যাসম্পদ, সন্তান, মন্ত্র ও পূর্বপুণ্য", "बुद्धि, संतान, मंत्र व पूर्व पुण्य")),
    6: (("Lower Abdomen, Intestines & Kidneys", "নিম্নাঙ্গ, অন্ত্র ও কিডনি", "आंतें व किडनी"), ("Daily work, immunity, debt resolution & rivals", "কর্মদক্ষতা, রোগমুক্তি, ঋণশোধ ও শত্রুজয়", "दैनिक सेवा, रोग-निवारण व ऋण मुक्ति")),
    7: (("Lower Back, Pelvis & Reproductive Axis", "কোমর, শ্রোণী ও প্রজনন অঙ্গ", "कमर व प्रजनन क्षेत्र"), ("Marriage, alliances, diplomacy & public trade", "বিবাহ, অংশীদারিত্ব ও জনসংযোগ", "विवाह, साझेदारी व लोक-व्यापार")),
    8: (("Pelvic Floor, Excretory & Secret Organs", "গুহ্যাঙ্গ ও বিপাক প্রক্রিয়া", "गुप्त अंग व मेटाबॉलिज्म"), ("Longevity, research, unearned assets & crisis rebirth", "আয়ু, গবেষণা, উত্তরাধিকার ও আকস্মিক পরিবর্তন", "आयु, शोध, पैतृक धन व रूपांतरण")),
    9: (("Hips, Thighs & Sciatic Nerve", "উরু ও নিতম্ব", "जांघ व नितंब"), ("Dharma, father, higher education & fortune", "ধর্ম, পিতা, উচ্চশিক্ষা ও ভাগ্যোদয়", "धर्म, पिता, उच्च शिक्षा व भाग्य")),
    10: (("Knees, Patella & Bones", "হাঁটু ও অস্থিসন্ধি", "घुटने व अस्थि-संधि"), ("Profession, authority, karma & social stature", "কর্মক্ষেত্র, পদমর্যাদা ও সামাজিক প্রতিষ্ঠা", "कर्म, पद-प्रतिष्ठा व सामाजिक सम्मान")),
    11: (("Calves, Shins & Ankles", "পায়ের গোছ ও গোড়ালি", "पिंडली व टखने"), ("Income velocity, elder siblings & realized aspirations", "আয়, বড় ভাই-বোন ও ইচ্ছাপূরণ", "आय प्रवाह, बड़े भाई-बहन व लाभ")),
    12: (("Feet, Lymphatic & Left Eye", "পায়ের পাতা ও বাম চক্ষু", "पैर व बाईं आँख"), ("Rest, foreign settlement, charitable outlay & moksha", "শয়নসুখ, বিদেশবাস, দান ও আধ্যাত্মিক মুক্তি", "निद्रा, विदेश वास, दान व मोक्ष")),
}

SIGN_LORDS_BY_NUM: dict[int, str] = {
    1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
    7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
}


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def compute_chalit_and_moon_charts(
    raw_planets: dict[str, dict[str, Any]],
    asc_lon: float,
    d9_asc_sign_idx: int,
    moon_sign_idx: int,
) -> tuple[list[KundliChartPlanet], list[KundliChartPlanet]]:
    """Compute Bhava Chalit & Chandra Kundli planet lists using the unified D1/PDF formula."""
    display_order = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu")
    chalit_list: list[KundliChartPlanet] = [
        KundliChartPlanet(
            name="Asc",
            symbol="Asc",
            code="Asc",
            degree=int(asc_lon % 30.0),
            sign_num=int(asc_lon / 30.0) % 12 + 1,
            house_num=1,
            d9_sign_num=d9_asc_sign_idx + 1,
            d9_house_num=1,
            is_retrograde=False,
        )
    ]
    moon_list: list[KundliChartPlanet] = [
        KundliChartPlanet(
            name="Asc",
            symbol="Asc",
            code="Asc",
            degree=int(raw_planets["Moon"]["lon"] % 30.0),
            sign_num=moon_sign_idx + 1,
            house_num=1,
            d9_sign_num=d9_asc_sign_idx + 1,
            d9_house_num=1,
            is_retrograde=False,
        )
    ]

    for p_name in display_order:
        p_info = raw_planets[p_name]
        p_lon = float(p_info["lon"])
        s_idx = int(p_lon / 30.0) % 12
        deg_in_s = int(p_lon % 30.0)
        nav_idx = int(p_lon / (360.0 / 108.0)) % 12
        d9_h = ((nav_idx - d9_asc_sign_idx) % 12) + 1
        chalit_h = int(((p_lon - (asc_lon - 15.0)) % 360.0) / 30.0) + 1
        moon_h = ((s_idx - moon_sign_idx) % 12) + 1

        chalit_list.append(
            KundliChartPlanet(
                name=p_name,
                symbol=p_info["symbol"],
                code=p_info["code"],
                degree=deg_in_s,
                sign_num=s_idx + 1,
                house_num=chalit_h,
                d9_sign_num=nav_idx + 1,
                d9_house_num=d9_h,
                is_retrograde=bool(p_info["is_retro"]),
            )
        )
        moon_list.append(
            KundliChartPlanet(
                name=p_name,
                symbol=p_info["symbol"],
                code=p_info["code"],
                degree=deg_in_s,
                sign_num=s_idx + 1,
                house_num=moon_h,
                d9_sign_num=nav_idx + 1,
                d9_house_num=d9_h,
                is_retrograde=bool(p_info["is_retro"]),
            )
        )
    return chalit_list, moon_list


def compute_avakhada_details(
    moon_lon: float,
    asc_sign_idx: int,
    moon_sign_idx: int,
    lang: str,
) -> dict[str, Any]:
    """Compute authentic Vedic Avakhada Chakra & Birth Paya."""
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_lon / nak_span) % 27
    pada = min(4, int((moon_lon % nak_span) / (nak_span / 4.0)) + 1)
    nak_meta = NAKSHATRAS_MASTER[nak_idx]
    moon_house_from_lagna = ((moon_sign_idx - asc_sign_idx) % 12) + 1
    paya_dict = calculate_paya(nak_idx)
    p_data = nak_meta["padas"][pada - 1]
    name_alpha = p_data.get(f"namakshar_{lang}") or p_data.get("namakshar_en", "")

    return {
        "nakshatra_idx": nak_idx,
        "pada": pada,
        "moon_house_from_lagna": moon_house_from_lagna,
        "varna": RASHI_VARNA[moon_sign_idx].get(lang, RASHI_VARNA[moon_sign_idx]["en"]),
        "vashya": RASHI_VASHYA[moon_sign_idx].get(lang, RASHI_VASHYA[moon_sign_idx]["en"]),
        "yoni": nak_meta.get(f"yoni_{lang}", nak_meta.get("yoni_en", "")),
        "gana": nak_meta.get(f"gana_{lang}", nak_meta.get("gana_en", "")),
        "nadi": nak_meta.get(f"nadi_{lang}", nak_meta.get("nadi_en", "")),
        "paya": paya_dict.get(lang, paya_dict["en"]),
        "tatwa": RASHI_TATVA[moon_sign_idx].get(lang, RASHI_TATVA[moon_sign_idx]["en"]),
        "name_alphabet": name_alpha,
        "varna_en": RASHI_VARNA[moon_sign_idx]["en"],
        "vashya_en": RASHI_VASHYA[moon_sign_idx]["en"],
        "yoni_en": nak_meta.get("yoni_en", ""),
        "gana_en": nak_meta.get("gana_en", ""),
        "nadi_en": nak_meta.get("nadi_en", ""),
        "paya_en": paya_dict["en"],
        "tatwa_en": RASHI_TATVA[moon_sign_idx]["en"],
    }


def compute_ashtakavarga_summary(
    raw_planets: dict[str, dict[str, Any]],
    asc_sign_idx: int,
    lang: str,
) -> AshtakavargaResult:
    """Build 337-bindu Sarvashtakavarga + Bhinnashtakavarga summary for Web & PDF."""
    natal_signs = {
        p: (int(raw_planets[p]["lon"] / 30.0) % 12) + 1
        for p in SEVEN
        if p in raw_planets
    }
    natal_signs["Asc"] = asc_sign_idx + 1
    raw_av = compute_bphs_ashtakavarga(natal_signs)
    sav_by_sign: list[int] = raw_av["sarvashtakavarga"]
    bav_map: dict[str, list[int]] = raw_av["bhinnashtakavarga"]

    # Order houses 1..12 relative to Lagna
    sav_houses = [sav_by_sign[(asc_sign_idx + h) % 12] for h in range(12)]
    bav_items: list[AshtakavargaPlanetPoints] = []
    for p in SEVEN:
        pts_sign = bav_map.get(p, [0] * 12)
        pts_house = [pts_sign[(asc_sign_idx + h) % 12] for h in range(12)]
        bav_items.append(
            AshtakavargaPlanetPoints(
                planet=p,
                planet_bn=PLANET_EN_TO_BN.get(p, p),
                bindus=pts_house,
                total=sum(pts_house),
            )
        )

    summaries: list[AshtakavargaHouseSummary] = []
    for h_idx in range(12):
        h_num = h_idx + 1
        s_idx = (asc_sign_idx + h_idx) % 12
        pts = sav_houses[h_idx]
        if pts >= 32:
            st_en, st_bn = "Very Strong", "অত্যন্ত বলবান"
            in_en = "High benefic strength delivers effortless expansion and clear opportunities."
            in_bn = "অত্যন্ত শুভ বিন্দু—এই ভাব সংক্রান্ত বিষয়ে সহজ সাফল্য ও সমৃদ্ধি আসে।"
        elif pts >= 28:
            st_en, st_bn = "Strong", "বলবান"
            in_en = "Above-average classical threshold (28+ bindus) supports steady positive gains."
            in_bn = "আদর্শ মানের (২৮+) ওপরে থাকায় স্থিতিশীল ও ইতিবাচক ফল প্রাপ্তি ঘটে।"
        elif pts >= 25:
            st_en, st_bn = "Moderate", "মধ্যম"
            in_en = "Balanced results with disciplined planning and steady effort."
            in_bn = "পরিকল্পিত পরিশ্রম ও ধৈর্যের মাধ্যমে ভারসাম্যপূর্ণ শুভ ফল লাভ হয়।"
        else:
            st_en, st_bn = "Weak", "দুর্বল"
            in_en = "Lower bindu count urges conservative expectations and remedies during transits here."
            in_bn = "কম বিন্দু থাকায় এই ভাবের গোচরকালে সতর্কতা ও ধৈর্য অবলম্বন করা শ্রেয়।"

        summaries.append(
            AshtakavargaHouseSummary(
                house_num=h_num,
                sign_name=SIGNS_EN[s_idx],
                sign_bn=SIGNS_BN[s_idx],
                sarvashtakavarga_points=pts,
                strength=st_en,
                strength_bn=st_bn,
                interpretation=in_en if lang != "bn" else in_bn,
                interpretation_bn=in_bn,
            )
        )

    return AshtakavargaResult(
        sav=sav_houses,
        total_sav_bindus=sum(sav_houses),
        bav_by_planet=bav_items,
        houses_summary=summaries,
    )


def _build_exact_nakshatra_facts(
    d1_chart_planets: list[KundliChartPlanet],
    raw_planets: dict[str, dict[str, Any]],
    asc_lon: float,
    asc_sign_idx: int,
) -> dict[str, Any]:
    """Build exact chart facts for `client_nakshatra_rules` using true planet longitudes."""
    nak_span = 360.0 / 27.0
    asc_nak_idx = int((asc_lon % 360.0) / nak_span) % 27
    planets_payload = []
    for p in d1_chart_planets:
        if p.name == "Asc":
            continue
        lon = float(raw_planets.get(p.name, {}).get("lon", (p.sign_num - 1) * 30.0))
        planets_payload.append({
            "name": p.name,
            "sign_index": (p.sign_num - 1) % 12,
            "nakshatra_index": int((lon % 360.0) / nak_span) % 27,
            "house": p.house_num,
        })
    return client_nakshatra_rules.build_chart_facts(
        planets=planets_payload,
        ascendant_sign_index=asc_sign_idx % 12,
        ascendant_nakshatra_index=asc_nak_idx,
    )


def compute_kaal_purusha_and_nakshatra_insights(
    d1_chart_planets: list[KundliChartPlanet],
    d1_asc_sign: int,
    moon_lon: float,
    lang: str,
    raw_planets: dict[str, dict[str, Any]] | None = None,
    asc_lon: float = 0.0,
) -> tuple[list[KaalPurushaInsight], list[NakshatraPredictiveInsight]]:
    """Populate 12-house Kaal Purusha insights and Nakshatra predictive truths."""
    occ_by_house: dict[int, list[str]] = {}
    for p in d1_chart_planets:
        if p.name != "Asc":
            occ_by_house.setdefault(p.house_num, []).append(p.name)

    kp_insights: list[KaalPurushaInsight] = []
    for h_num in range(1, 13):
        s_idx = (d1_asc_sign - 1 + (h_num - 1)) % 12
        body_tri, sig_tri = KAAL_PURUSHA_BODY_PARTS[h_num]
        occ = occ_by_house.get(h_num, [])
        if occ:
            occ_str_en = f"Houses {', '.join(occ)} shaping this house actively."
            occ_str_bn = f"এই ভাবে {', '.join(PLANET_EN_TO_BN.get(x, x) for x in occ)} অবস্থান করছে।"
            occ_str_hi = f"इस भाव में {', '.join(PLANET_EN_TO_HI.get(x, x) for x in occ)} स्थित हैं।"
            health_en = f"Monitor {body_tri[0].lower()} balance smoothly when {occ[0]} transits or runs its dasha."
            health_bn = f"{body_tri[1]} অঞ্চলের যত্ন নিন এবং নিয়মিত জীবনযাপন বজায় রাখুন।"
            health_hi = f"{body_tri[2]} का संतुलित ध्यान रखें और नियमित दिनचर्या अपनाएँ।"
        else:
            lord_en = SIGN_LORDS_BY_NUM[s_idx + 1]
            occ_str_en = f"Ruled cleanly by {lord_en} via {SIGNS_EN[s_idx]} (subtle passive flow)."
            occ_str_bn = f"{SIGNS_BN[s_idx]} রাশির অধিপতি {PLANET_EN_TO_BN.get(lord_en, lord_en)} এই ভাব নিয়ন্ত্রণ করেন।"
            occ_str_hi = f"{SIGNS_HI[s_idx]} राशि के स्वामी {PLANET_EN_TO_HI.get(lord_en, lord_en)} इस भाव को नियंत्रित करते हैं।"
            health_en = f"Support {body_tri[0].lower()} wellness through preventive routines."
            health_bn = f"প্রতিরোধমূলক অভ্যাসের মাধ্যমে {body_tri[1]}-এর সুস্থতা রক্ষা করুন।"
            health_hi = f"नियमित देखभाल से {body_tri[2]} को स्वस्थ रखें।"

        kp_insights.append(
            KaalPurushaInsight(
                house_num=h_num,
                rashi_name=SIGNS_EN[s_idx] if lang != "hi" else SIGNS_HI[s_idx],
                rashi_bn=SIGNS_BN[s_idx],
                body_part=body_tri[2] if lang == "hi" else body_tri[1] if lang == "bn" else body_tri[0],
                body_part_bn=body_tri[1],
                karmic_signification=sig_tri[2] if lang == "hi" else sig_tri[1] if lang == "bn" else sig_tri[0],
                karmic_signification_bn=sig_tri[1],
                planetary_influence=occ_str_hi if lang == "hi" else occ_str_bn if lang == "bn" else occ_str_en,
                planetary_influence_bn=occ_str_bn,
                health_guidance=health_hi if lang == "hi" else health_bn if lang == "bn" else health_en,
                health_guidance_bn=health_bn,
            )
        )

    # Exact Nakshatra techniques across Moon + occupied chart Nakshatras
    nak_span = 360.0 / 27.0
    moon_nak_idx = int(moon_lon / nak_span) % 27
    moon_pada = min(4, int((moon_lon % nak_span) / (nak_span / 4.0)) + 1)
    facts = _build_exact_nakshatra_facts(
        d1_chart_planets,
        raw_planets or {},
        asc_lon,
        (d1_asc_sign - 1) % 12,
    )

    nak_insights: list[NakshatraPredictiveInsight] = []
    seen_tech_nos: set[int] = set()
    # Evaluate Moon's Nakshatra first, then any other occupied Nakshatras (0..17)
    eval_naks = [moon_nak_idx] + sorted(
        {
            p["nakshatra_index"]
            for p in facts["planets"]
            if p["nakshatra_index"] != moon_nak_idx and p["nakshatra_index"] < 18
        }
    )
    for n_idx in eval_naks:
        tech_res = client_nakshatra_rules.evaluate_techniques(n_idx, facts, lang)  # type: ignore[arg-type]
        nak_meta = NAKSHATRAS_MASTER[n_idx]
        occ_planets = [p["name"] for p in facts["by_nakshatra"].get(n_idx, [])]
        lead_planet = "Moon" if n_idx == moon_nak_idx else (occ_planets[0] if occ_planets else "Moon")
        for item in tech_res.get("matched", []):
            t_no = int(item.get("technique_no", 0))
            if t_no in seen_tech_nos:
                continue
            seen_tech_nos.add(t_no)
            why = "; ".join(item.get("because", []))
            title_en = f"{lead_planet} in {tech_res['nakshatra_name']} ({item['theme']})"
            title_bn = f"{PLANET_EN_TO_BN.get(lead_planet, lead_planet)} — {nak_meta.get('name_bn', tech_res['nakshatra_name'])} ({item['theme']})"
            title_hi = f"{PLANET_EN_TO_HI.get(lead_planet, lead_planet)} — {nak_meta.get('name_hi', tech_res['nakshatra_name'])} ({item['theme']})"
            pred_txt = item["rule"] + (f" ({why})" if why else "")
            nak_insights.append(
                NakshatraPredictiveInsight(
                    planet=lead_planet,
                    planet_bn=PLANET_EN_TO_BN.get(lead_planet, lead_planet),
                    nakshatra=nak_meta.get(f"name_{lang}", tech_res["nakshatra_name"]),
                    nakshatra_bn=nak_meta.get("name_bn", tech_res["nakshatra_name"]),
                    pada=moon_pada if n_idx == moon_nak_idx else 1,
                    rule_title=title_hi if lang == "hi" else title_bn if lang == "bn" else title_en,
                    rule_title_bn=title_bn,
                    prediction=pred_txt,
                    prediction_bn=pred_txt if lang == "bn" else f"{nak_meta.get('name_bn', '')}: {item['rule']}",
                    remedy=f"Honor {nak_meta.get('ruler_en', 'Nakshatra')} deity & practice steady intention.",
                    remedy_bn="নক্ষত্র অধিপতির আরাধনা ও সাত্ত্বিক নিয়মানুবর্তিতা পালন করুন।",
                )
            )
    return kp_insights, nak_insights


def build_numerology_name_sync(
    *,
    name: str,
    day: int,
    month: int,
    year: int,
    asc_sign_idx: int,
    moon_sign_idx: int,
    remedies: Any | None,
    lang: str,
) -> KundliNumerologySync:
    """Cross-reconcile Birth Mulank, Bhagyank & Chaldean Name Vibration with Kundli lords."""
    dob_str = f"{year:04d}-{month:02d}-{day:02d}"
    mulank = calculate_mulank(day)
    bhagyank = calculate_bhagyank(dob_str)

    m_meta = DIGIT_PLANET_META[mulank]
    b_meta = DIGIT_PLANET_META[bhagyank]

    clean_alpha = re.sub(r"[^A-Za-z]", "", name or "")
    name_single: int | None = None
    compound_num: int | None = None
    compound_name = ""
    compound_quality = ""
    sound_score: int | None = None
    calling_note = ""
    first_letter_note = ""
    direction_candidates: list[str] = []

    if clean_alpha:
        try:
            n_res = calculate_name_numerology(
                name=name,
                mulank=mulank,
                bhagyank=bhagyank,
                birth_date_str=dob_str,
                language=lang,
            )
            name_single = n_res.single_number
            compound_num = n_res.compound_number
            compound_name = n_res.compound_name
            sound_score = n_res.sound_vibration_score
            is_fav_c = bool(n_res.is_favorable_compound)
            compound_quality = _pick(
                lang,
                f"Chaldean Compound {compound_num} ({compound_name}) to Root {name_single} is "
                + ("harmoniously aligned with your birth vibrations." if is_fav_c else "moderately balanced; minor spelling alignment helps speed momentum."),
                f"ক্যালডিয়ান যৌগিক সংখ্যা {compound_num} ({compound_name}) থেকে মূল সংখ্যা {name_single} আপনার জন্ম-কম্পনের সাথে "
                + ("শুভ সামঞ্জস্যে যুক্ত।" if is_fav_c else "মধ্যম ভারসাম্যে রয়েছে; বানানের সূক্ষ্ম সমন্বয়ে গতি বাড়বে।"),
                f"कैल्डियन संयुक्त अंक {compound_num} ({compound_name}) व मूलांक {name_single} आपकी जन्म-तरंग से "
                + ("शुभ सामंजस्य में है।" if is_fav_c else "मध्यम संतुलन में है; सूक्ष्म वर्तनी सुधार से प्रगति तीव्र होगी।"),
            )
            calling_note = _pick(
                lang,
                "Keep a single consistent official & calling signature to avoid splitting planetary focus.",
                "গ্রহগত শক্তির বিভাজন এড়াতে নথি ও ডাকনামে একক নাম-স্বাক্ষর বজায় রাখুন।",
                "ग्रह ऊर्जा के विभाजन से बचने के लिए आधिकारिक एवं पुकारे जाने वाले नाम में एकरूपता रखें।",
            )
            fl = n_res.first_letter_profile
            if fl:
                fl_graha_loc = (
                    PLANET_EN_TO_BN.get(fl.ruling_graha, fl.ruling_graha)
                    if lang == "bn"
                    else PLANET_EN_TO_HI.get(fl.ruling_graha, fl.ruling_graha)
                    if lang == "hi"
                    else fl.ruling_graha
                )
                first_letter_note = _pick(
                    lang,
                    f"Initial '{fl.letter}' (Value {fl.value}, Ruler {fl_graha_loc}, Element {fl.sound_element}): {fl.archetype} energy favoring {fl.direction_affinity}.",
                    f"নামের আদ্যক্ষর '{fl.letter}' (মান {fl.value}, অধিপতি {fl_graha_loc}): প্রাকৃতিক নেতৃত্ব ও {fl.direction_affinity} দিকের সাথে সামঞ্জস্যপূর্ণ।",
                    f"प्रथम अक्षर '{fl.letter}' (अंक {fl.value}, स्वामी {fl_graha_loc}): नेतृत्व और {fl.direction_affinity} दिशा से अनुकूलता दर्शाता है।",
                )
                if fl.direction_affinity:
                    direction_candidates.append(fl.direction_affinity)
        except Exception:
            pass

    asc_lord = SIGN_LORDS_BY_NUM[asc_sign_idx + 1]
    moon_lord = SIGN_LORDS_BY_NUM[moon_sign_idx + 1]

    # Harmonize planets across Kundli Lagna/Moon lords & Mulank/Bhagyank friends
    num_lords = {m_meta["planet"], b_meta["planet"]}
    m_friends = set(FRIENDSHIP_TABLE.get(mulank, {}).get("friends", []))
    b_friends = set(FRIENDSHIP_TABLE.get(bhagyank, {}).get("friends", []))
    harmonized_digits = sorted({mulank, bhagyank} | (m_friends & b_friends))

    aligned_planets: list[str] = []
    aligned_gems: list[str] = []
    aligned_colors: list[str] = []
    aligned_days: list[str] = []

    l_idx = 1 if lang == "bn" else 2 if lang == "hi" else 0
    for d in harmonized_digits:
        meta = DIGIT_PLANET_META[d]
        p_en = meta["planet"]
        if p_en in num_lords or p_en in (asc_lord, moon_lord) or len(aligned_planets) < 3:
            p_loc = PLANET_EN_TO_BN[p_en] if lang == "bn" else PLANET_EN_TO_HI[p_en] if lang == "hi" else p_en
            if p_loc not in aligned_planets:
                aligned_planets.append(p_loc)
            if p_en != badhak_lord(asc_sign_idx) and meta["gem"][l_idx] not in aligned_gems:
                aligned_gems.append(meta["gem"][l_idx])
            if meta["color"][l_idx] not in aligned_colors:
                aligned_colors.append(meta["color"][l_idx])
            if meta["day"][l_idx] not in aligned_days:
                aligned_days.append(meta["day"][l_idx])
            if meta["dir"][l_idx] not in direction_candidates:
                direction_candidates.append(meta["dir"][l_idx])

    if remedies and getattr(remedies, "favorable_direction", None):
        fav_dir = remedies.favorable_direction
        if fav_dir not in direction_candidates:
            direction_candidates.insert(0, fav_dir)

    p_asc = PLANET_EN_TO_BN[asc_lord] if lang == "bn" else PLANET_EN_TO_HI[asc_lord] if lang == "hi" else asc_lord
    p_m = PLANET_EN_TO_BN[m_meta["planet"]] if lang == "bn" else PLANET_EN_TO_HI[m_meta["planet"]] if lang == "hi" else m_meta["planet"]
    verdict = _pick(
        lang,
        f"Mulank {mulank} ({p_m}) & Bhagyank {bhagyank} align cleanly with your {SIGNS_EN[asc_sign_idx]} Lagna lord {p_asc}. Prioritizing {', '.join(aligned_colors[:2])} and {aligned_days[0] if aligned_days else 'Thursday'} unifies planetary and numeric resonance.",
        f"মূলাঙ্ক {mulank} ({p_m}) ও ভাগ্যাঙ্ক {bhagyank} আপনার {SIGNS_BN[asc_sign_idx]} লগ্নপতি {p_asc}-এর সাথে সামঞ্জস্যপূর্ণ। {', '.join(aligned_colors[:2])} রং ও {aligned_days[0] if aligned_days else 'বৃহস্পতিবার'} উভয় শাস্ত্রেই শুভ।",
        f"मूलांक {mulank} ({p_m}) एवं भाग्यांक {bhagyank} आपके {SIGNS_HI[asc_sign_idx]} लग्नेश {p_asc} से सामंजस्य रखते हैं। {', '.join(aligned_colors[:2])} रंग व {aligned_days[0] if aligned_days else 'गुरुवार'} दोनों पद्धतियों में शुभ हैं।",
    )

    return KundliNumerologySync(
        mulank=mulank,
        mulank_planet=p_m,
        bhagyank=bhagyank,
        bhagyank_planet=PLANET_EN_TO_BN[b_meta["planet"]] if lang == "bn" else PLANET_EN_TO_HI[b_meta["planet"]] if lang == "hi" else b_meta["planet"],
        name_single=name_single,
        compound_number=compound_num,
        compound_name=compound_name,
        compound_quality=compound_quality,
        sound_score=sound_score,
        aligned_planets=aligned_planets[:4],
        aligned_gemstones=aligned_gems[:3],
        aligned_colors=aligned_colors[:4],
        aligned_days=aligned_days[:3],
        favorable_directions=direction_candidates[:3],
        calling_name_note=calling_note,
        first_letter_note=first_letter_note,
        sync_verdict=verdict,
    )


# Home tips that depend on the chart. The other Vastu tips are general and stay in their own section.
_CHART_VASTU_CODES = ("vastu_saturn_moon_damp", "vastu_rahu_kitchen_declutter")


def build_topic_life_reports(
    *,
    d1_chart_planets: list[KundliChartPlanet],
    d9_chart_planets: list[KundliChartPlanet],
    d10_chart_planets: list[KundliChartPlanet],
    d7_chart_planets: list[KundliChartPlanet],
    d1_asc_sign: int,
    ashtakavarga: AshtakavargaResult,
    yogas_status: list[Any],
    doshas_analysis: list[Any],
    current_dasha: Any | None,
    remedies: Any | None,
    siddh_data: dict[str, Any],
    jaimini_data: dict[str, Any] | None,
    planetary_dignities: list[Any] | None = None,
    lang: str,
) -> list[KundliTopicReportItem]:
    """Generate 6 Melooha-style Life Topic Reports grounded in live chart telemetry."""
    by_name = {p.name: p for p in d1_chart_planets if p.name != "Asc"}
    by_house: dict[int, list[str]] = {}
    for p in d1_chart_planets:
        if p.name != "Asc":
            by_house.setdefault(p.house_num, []).append(p.name)
    d9_by_name = {p.name: p for p in d9_chart_planets if p.name != "Asc"}
    d10_by_name = {p.name: p for p in d10_chart_planets if p.name != "Asc"}
    d7_by_name = {p.name: p for p in d7_chart_planets if p.name != "Asc"}

    sav = ashtakavarga.sav if ashtakavarga and len(ashtakavarga.sav) == 12 else [28] * 12

    def _sav(h: int) -> int:
        return sav[(h - 1) % 12]

    def _lord(h: int) -> str:
        s_num = ((d1_asc_sign - 1 + (h - 1)) % 12) + 1
        return SIGN_LORDS_BY_NUM[s_num]

    def _p_loc(p: str) -> str:
        return PLANET_EN_TO_BN.get(p, p) if lang == "bn" else PLANET_EN_TO_HI.get(p, p) if lang == "hi" else p

    def _strength_label(sc: int) -> str:
        if sc >= 80:
            return _pick(lang, "Exceptionally Strong", "অত্যন্ত শক্তিশালী", "अत्यंत प्रबल")
        if sc >= 65:
            return _pick(lang, "Favorable & Supportive", "অনুকূল ও সহায়ক", "अनुकूल व सहायक")
        if sc >= 50:
            return _pick(lang, "Balanced with Effort", "প্রচেষ্টায় ভারসাম্যপূর্ণ", "प्रयास से संतुलित")
        return _pick(lang, "Karmic Test & Remedy Care", "কর্মিক পরীক্ষা ও প্রতিকারযোগ্য", "कर्मिक परीक्षा व उपाय योग्य")

    dasha_window = (
        f"{_p_loc(current_dasha.mahadasha_lord)} / {_p_loc(current_dasha.antardasha_lord)} ({current_dasha.start_date} – {current_dasha.end_date})"
        if current_dasha
        else ""
    )

    present_doshas = {d.dosha_name for d in doshas_analysis if getattr(d, "is_present", False)}
    sutras_list = siddh_data.get("sutras", [])
    med_list = siddh_data.get("medical_yogas", [])
    vastu_list = siddh_data.get("astro_vastu", [])
    ak_planet = ((jaimini_data or {}).get("chara_karakas") or {}).get("AK", {}).get("planet", "Sun")
    dk_planet = ((jaimini_data or {}).get("chara_karakas") or {}).get("DK", {}).get("planet", "Venus")

    facts = ChartFacts(
        asc_sign_idx=d1_asc_sign - 1,
        planet_houses={name: p.house_num for name, p in by_name.items()},
        sign_lords=[SIGN_LORDS_BY_NUM[n] for n in range(1, 13)],
        dignities=planetary_dignities or [],
        points=list(sav) if ashtakavarga else None,
    )
    _tri = pick_lang(lang)

    def _stone_note(stone: Any) -> str:
        """A stone for a life topic, or its planet's mantra when the stone must not be worn."""
        if not stone.avoid:
            return stone.stone_name
        gem = _tri(BADHAK_GEMS[stone.ruling_planet])
        return _pick(
            lang,
            f"Chant {stone.beej_mantra_en}. Do not wear {gem}",
            f"{stone.beej_mantra_bn} জপ করুন। {gem} পরবেন না",
            f"{stone.beej_mantra_hi} का जप करें। {gem} न पहनें",
        )

    def _points(topic: str, *, first: list[str] = [], first_care: list[str] = []) -> dict[str, list[str]]:  # noqa: B006
        """Up to 3 strong points and 2 cautions of this chart; `first` ones lead."""
        good, care = topic_points(facts, topic)
        return {
            "highlights": (first[:2] + [_tri(g) for g in good])[:3],
            "watchouts": (first_care[:1] + [_tri(c) for c in care])[:2],
        }

    # 1. Love, Marriage & Partnership (H5, H7, Venus/Jupiter, D9, DK, Manglik)
    h7_lord = _lord(7)
    ve_h = by_name.get("Venus").house_num if "Venus" in by_name else 7
    ve_d9_h = d9_by_name.get("Venus").house_num if "Venus" in d9_by_name else 1
    m_score = min(95, max(42, 52 + (_sav(7) - 25) * 2 + (8 if ve_h in (1, 4, 5, 7, 9, 11) else -4) - (8 if "Manglik Dosha" in present_doshas else 0)))
    love_item = KundliTopicReportItem(
        topic_key="love_marriage",
        title=_pick(lang, "Love, Marriage & Spouse Portrait", "প্রেম, বিবাহ ও জীবনসঙ্গী বিশ্লেষণ", "प्रेम, विवाह एवं जीवनसाथी विश्लेषण"),
        subtitle=_pick(lang, "7th Bhava, D9 Navamsha & Darakaraka Synthesis", "সপ্তম ভাব, নবাংশ (D9) ও দারকারক সমন্বয়", "सप्तम भाव, नवमांश (D9) व दारकारक समन्वय"),
        strength_score=m_score,
        strength_label=_strength_label(m_score),
        summary=_pick(
            lang,
            f"7th house holds {_sav(7)} SAV bindus ruled by {_p_loc(h7_lord)}, with Venus in House {ve_h} (D9 House {ve_d9_h}) and Jaimini Darakaraka {_p_loc(dk_planet)} guiding partnership chemistry.",
            f"আপনার সপ্তম ভাবে {_sav(7)} অষ্টকবর্গ বিন্দু রয়েছে এবং সপ্তমপতি {_p_loc(h7_lord)}; শুক্র {ve_h}-ম ভাবে (নবাংশে {ve_d9_h}-ম) এবং দারকারক {_p_loc(dk_planet)} দাম্পত্য রসায়ন পরিচালনা করছে।",
            f"आपके सप्तम भाव में {_sav(7)} अष्टकवर्ग बिंदु व सप्तमेश {_p_loc(h7_lord)} हैं; शुक्र {ve_h}वें भाव (D9 में {ve_d9_h}वें) और दारकारक {_p_loc(dk_planet)} वैवाहिक तालमेल बनाते हैं।",
        ),
        **_points("love_marriage",
            first=[x["title"] for x in sutras_list if any(k in x["code"] for k in ("7th", "venus", "mars", "spouse", "marriage"))],
            first_care=[
                _pick(
                    lang,
                    "Manglik energy requires calm dialogue before reacting in close partnerships.",
                    "মাঙ্গলিক প্রভাব আছে, তাই সম্পর্কে তাড়াহুড়ো ও রাগ নিয়ন্ত্রণ করুন।",
                    "मांगलिक प्रभाव है, इसलिए जीवनसाथी से संवाद में धैर्य व कोमलता रखें।",
                )
            ]
            if "Manglik Dosha" in present_doshas
            else [],
        ),
        timing_window=dasha_window,
        remedy_note=remedies.rudraksha_recommendation if remedies else "",
        sources=["D1/D9 Charts", "Ashtakavarga", "Jaimini DK", "Siddh Sutras"],
    )

    # 2. Career, Authority & Promotion (H10, D10, Saturn/Sun/AmK)
    h10_lord = _lord(10)
    sat_d10_h = d10_by_name.get("Saturn").house_num if "Saturn" in d10_by_name else 10
    amk_planet = ((jaimini_data or {}).get("chara_karakas") or {}).get("AmK", {}).get("planet", "Mercury")
    c_score = min(96, max(44, 54 + (_sav(10) - 25) * 2 + (8 if _lord(10) == "Saturn" or by_name.get(h10_lord, d1_chart_planets[0]).house_num in (1, 4, 7, 10, 9, 11) else 0)))
    career_item = KundliTopicReportItem(
        topic_key="career_authority",
        title=_pick(lang, "Career, Recognition & D10 Ascent", "কর্মজীবন, পদোন্নতি ও দশমাংশ (D10) বিশ্লেষণ", "करियर, पदोन्नति व दशमांश (D10) विश्लेषण"),
        subtitle=_pick(lang, "10th House, Dashamsha (D10) & Amatyakaraka", "দশম ভাব, D10 ছক ও অমাত্যকারক সমন্বয়", "दशम भाव, D10 व अमात्यकारक समन्वय"),
        strength_score=c_score,
        strength_label=_strength_label(c_score),
        summary=_pick(
            lang,
            f"10th house carries {_sav(10)} SAV bindus under {_p_loc(h10_lord)}, backed by Amatyakaraka {_p_loc(amk_planet)} and D10 Saturn in House {sat_d10_h}. Structured skill execution brings enduring standing.",
            f"কর্মভাবে {_sav(10)} বিন্দু ও দশমপতি {_p_loc(h10_lord)} অবস্থিত; অমাত্যকারক {_p_loc(amk_planet)} ও D10-এ {sat_d10_h}-ম শনি দীর্ঘস্থায়ী কর্মোন্নতির পথ গড়ছে।",
            f"दशम भाव में {_sav(10)} अष्टकवर्ग बिंदु व दशमेश {_p_loc(h10_lord)} हैं; अमात्यकारक {_p_loc(amk_planet)} व D10 में शनि ({sat_d10_h}वाँ भाव) स्थायी करियर उन्नति दर्शाते हैं।",
        ),
        **_points("career_authority",
            first=[
                _pick(lang, f"Atmakaraka {_p_loc(ak_planet)} aligns purposeful leadership with long-term integrity.", f"আত্মকারক {_p_loc(ak_planet)} আপনাকে দায়িত্বশীল নেতৃত্বের আসনে বসায়।", f"आत्मकारक {_p_loc(ak_planet)} आपको नैतिक नेतृत्व व प्रतिष्ठा प्रदान करता है।")
            ],
        ),
        timing_window=dasha_window,
        remedy_note=_stone_note(remedies.career_stone) if remedies else "",
        sources=["D1/D10 Charts", "Ashtakavarga SAV", "Jaimini AmK"],
    )

    # 3. Wealth, Savings & Debt Protection (H2, H11, SAV H2/H11)
    h2_lord = _lord(2)
    h11_lord = _lord(11)
    w_score = min(96, max(40, 50 + (_sav(2) + _sav(11) - 52)))
    wealth_item = KundliTopicReportItem(
        topic_key="wealth_debt",
        title=_pick(lang, "Wealth, Cashflow & Debt Shield", "ধন-সঞ্চয়, আয় ও ঋণ সুরক্ষা", "धन-संचय, आय व कर्ज सुरक्षा"),
        subtitle=_pick(lang, "2nd & 11th Dhan Bhavas + Ashtakavarga", "দ্বিতীয়-একাদশ ধনভাব ও অষ্টকবর্গ", "द्वितीय-एकादश धन भाव व अष्टकवर्ग"),
        strength_score=w_score,
        strength_label=_strength_label(w_score),
        summary=_pick(
            lang,
            f"Wealth accumulation (H2: {_sav(2)} bindus, Lord {_p_loc(h2_lord)}) and income realization (H11: {_sav(11)} bindus, Lord {_p_loc(h11_lord)}) show your net savings velocity.",
            f"সঞ্চয় ভাব (২য় ভাব: {_sav(2)} বিন্দু, পতি {_p_loc(h2_lord)}) ও আয় ভাব (১১শ ভাব: {_sav(11)} বিন্দু, পতি {_p_loc(h11_lord)}) আপনার আর্থসামাজিক প্রবাহ নির্ধারণ করছে।",
            f"धन भाव (द्वितीय: {_sav(2)} बिंदु, स्वामी {_p_loc(h2_lord)}) एवं लाभ भाव (एकादश: {_sav(11)} बिंदु, स्वामी {_p_loc(h11_lord)}) आपके आर्थिक प्रवाह को दर्शाते हैं।",
        ),
        **_points("wealth_debt",
            first=[x["title"] for x in sutras_list if any(k in x["code"] for k in ("loan", "wealth", "saturn", "gemini", "pisces"))],
        ),
        timing_window=dasha_window,
        remedy_note=_stone_note(remedies.lucky_stone) if remedies else "",
        sources=["Ashtakavarga", "Siddh Sutras", "Dhana Yogas"],
    )

    # 4. Health, Medical & Vitality (H1, H6, H8, Siddh Medical Yogas)
    h_score = min(92, max(45, 76 - len(med_list) * 4 + (_sav(1) - 27)))
    health_item = KundliTopicReportItem(
        topic_key="health_medical",
        title=_pick(lang, "Health, Preventive Medical Yogas & Vitality", "স্বাস্থ্য, রোগ-সতর্কতা ও প্রাণশক্তি", "स्वास्थ्य, रोग-निवारण व जीवन शक्ति"),
        subtitle=_pick(lang, "Lagna Vitality, 6th/8th Axis & Medical Sutras", "লগ্ন বল, ৬ষ্ঠ/৮ম ভাব ও চিকিৎসা জ্যোতিষ", "लग्न बल, छठा/आठवाँ भाव व चिकित्सा ज्योतिष"),
        strength_score=h_score,
        strength_label=_strength_label(h_score),
        summary=_pick(
            lang,
            f"Lagna reserves hold {_sav(1)} bindus while Siddh medical screening flagged {len(med_list)} preventive yoga(s) for proactive lifestyle care.",
            f"লগ্নভাবে {_sav(1)} বিন্দু রয়েছে এবং সিদ্ধ জ্যোতিষ পরীক্ষায় {len(med_list)}টি প্রতিরোধমূলক স্বাস্থ্য-সূত্র চিহ্নিত হয়েছে।",
            f"लग्न भाव में {_sav(1)} बिंदु हैं तथा सिद्ध ज्योतिष जाँच में {len(med_list)} निवारक स्वास्थ्य योग चिह्नित हुए हैं।",
        ),
        highlights=[m["title"] for m in med_list[:3]]
        or [_pick(lang, "Clean hydration and consistent sleep protect Lagna vitality steadily.", "পর্যাপ্ত জলপান ও নিয়মিত ঘুম আপনার লগ্ন-প্রাণশক্তি অটুট রাখবে।", "पर्याप्त जल व नियमित निद्रा से स्वास्थ्य उत्तम रहेगा।")],
        watchouts=[m["description"] for m in med_list[:2]]
        or [_pick(lang, "Maintain annual preventive bloodwork regardless of zero acute symptoms.", "উপসর্গ না থাকলেও বছরে একবার নিয়মিত রুটিন স্বাস্থ্য পরীক্ষা করান।", "वार्षिक नियमित स्वास्थ्य जांच अवश्य करवाते रहें।")],
        timing_window=dasha_window,
        remedy_note=remedies.life_stone.stone_name if remedies else "",
        sources=["Kaal Purusha", "Siddh Medical Sutras", "Ashtakavarga"],
    )

    # 5. Home, Land, Vehicles & Astro-Vastu (H4, Mars/Venus, D4/Vastu)
    h4_lord = _lord(4)
    p_score = min(94, max(44, 54 + (_sav(4) - 25) * 2))
    prop_item = KundliTopicReportItem(
        topic_key="property_vastu",
        title=_pick(lang, "Home, Real Estate, Vehicles & Astro-Vastu", "গৃহসুখ, ভূমি, যানবাহন ও অ্যাস্ট্রো-বাস্তু", "गृह सुख, संपत्ति, वाहन व एस्ट्रो-वास्तु"),
        subtitle=_pick(lang, "4th Sukha Bhava & Sacred Space Alignments", "চতুর্থ সুখভাব ও গৃহ-বাস্তু সমন্বয়", "चतुर्थ भाव व वास्तु संतुलन"),
        strength_score=p_score,
        strength_label=_strength_label(p_score),
        summary=_pick(
            lang,
            f"4th house holds {_sav(4)} SAV bindus under {_p_loc(h4_lord)}. Harmonizing your North-East water zone and home orientation directly multiplies domestic peace and asset stability.",
            f"সুখভাবে {_sav(4)} বিন্দু ও চতুর্থপতি {_p_loc(h4_lord)} রয়েছে। বাড়ির ঈশান কোণ ও বাস্তু শুদ্ধ রাখলে গৃহশান্তি ও সম্পত্তি বৃদ্ধি পায়।",
            f"चतुर्थ भाव में {_sav(4)} अष्टकवर्ग बिंदु व चतुर्थेश {_p_loc(h4_lord)} हैं। ईशान कोण व वास्तु शुद्ध रखने से गृह-शांति व संपत्ति बढ़ती है।",
        ),
        **_points("property_vastu",
            first_care=[v["description"] for v in vastu_list if v["code"] in _CHART_VASTU_CODES],
        ),
        timing_window=dasha_window,
        remedy_note=remedies.favorable_direction if remedies else "",
        sources=["4th Bhava", "Astro-Vastu Sutras", "Ashtakavarga"],
    )

    # 6. Education, Progeny & Foreign Travel (H5, D7, H9, H12)
    ju_d7_h = d7_by_name.get("Jupiter").house_num if "Jupiter" in d7_by_name else 5
    f_score = min(95, max(45, 52 + (_sav(5) + _sav(9) + _sav(12) - 78)))
    edu_item = KundliTopicReportItem(
        topic_key="education_progeny_foreign",
        title=_pick(lang, "Wisdom, Progeny (D7) & Foreign Destiny", "শিক্ষা, সন্তান (D7) ও বিদেশ-ভাগ্য", "शिक्षा, संतान (D7) व विदेश भाग्य"),
        subtitle=_pick(lang, "5th/9th/12th Axis & Saptamsha (D7)", "পঞ্চম/নবম/দ্বাদশ ভাব ও সপ্তাংশ (D7)", "पंचम/नवम/द्वादश भाव व सप्तांश (D7)"),
        strength_score=f_score,
        strength_label=_strength_label(f_score),
        summary=_pick(
            lang,
            f"9th fortune ({_sav(9)} bindus), 5th intellect/progeny ({_sav(5)} bindus, D7 Jupiter in House {ju_d7_h}), and 12th foreign axis ({_sav(12)} bindus) shape global expansion and legacy.",
            f"নবম ভাগ্য ({_sav(9)} বিন্দু), পঞ্চম বিদ্যা-সন্তান ({_sav(5)} বিন্দু, D7-এ {ju_d7_h}-ম বৃহস্পতি) ও দ্বাদশ বিদেশ ভাব ({_sav(12)} বিন্দু) আপনার উচ্চশিক্ষা ও প্রবাসযোগ দেখাচ্ছে।",
            f"नवम भाग्य ({_sav(9)} बिंदु), पंचम संतान/बुद्धि ({_sav(5)} बिंदु, D7 में गुरु {ju_d7_h}वें भाव) व द्वादश विदेश ({_sav(12)} बिंदु) उच्च शिक्षा व प्रवास योग दिखाते हैं।",
        ),
        **_points("education_progeny_foreign",
            first=[x["title"] for x in sutras_list if any(k in x["code"] for k in ("foreign", "progeny", "jupiter", "12th", "9th"))],
        ),
        timing_window=dasha_window,
        remedy_note=remedies.ishta_devata if remedies else "",
        sources=["D7 Saptamsha", "9th/12th Bhava", "Ashtakavarga"],
    )

    return [love_item, career_item, wealth_item, health_item, prop_item, edu_item]


def _loc_planet(planet_en: str, lang: str) -> str:
    if lang == "bn":
        return PLANET_EN_TO_BN.get(planet_en, planet_en)
    if lang == "hi":
        return PLANET_EN_TO_HI.get(planet_en, planet_en)
    return planet_en


def _loc_sign(sign_en: str, lang: str) -> str:
    try:
        idx = SIGNS_EN.index(sign_en)
    except ValueError:
        return sign_en
    if lang == "bn":
        return SIGNS_BN[idx]
    if lang == "hi":
        return SIGNS_HI[idx]
    return SIGNS_EN[idx]


def _build_localized_tajika_annual(
    *,
    payload: Any,
    natal_sun: float,
    natal_asc_sign: int,
    lang: str,
) -> dict[str, Any] | None:
    """Compute current running-year Tajika Varshaphala with localized EN/BN/HI labels."""
    from datetime import datetime

    from app.services.astrology.tajika import calculate_varshaphala
    from app.services.astrology.timezone_resolver import resolve as resolve_timezone

    now_dt = datetime.now()
    if (now_dt.month, now_dt.day) >= (payload.month, payload.day):
        target_year = now_dt.year
    else:
        target_year = now_dt.year - 1
    target_year = max(int(payload.year), target_year)

    lat = payload.latitude if payload.latitude is not None else 22.5726
    lon = payload.longitude if payload.longitude is not None else 88.3639
    resolved = resolve_timezone(
        year=payload.year,
        month=payload.month,
        day=payload.day,
        hour=12,
        minute=0,
        second=0,
        latitude=lat,
        longitude=lon,
        zone_name=getattr(payload, "timezone_name", None),
        fallback_offset_hours=payload.timezone,
    )
    tajika = calculate_varshaphala(
        natal_sun=natal_sun,
        natal_asc_sign=natal_asc_sign,
        birth_year=payload.year,
        birth_month=payload.month,
        birth_day=payload.day,
        target_year=target_year,
        latitude=lat,
        longitude=lon,
        tz_offset=resolved.offset_hours,
        ayanamsa=getattr(payload, "ayanamsa", "lahiri"),
    )
    if not tajika:
        return None

    role_i18n = {
        "Janma Lagna lord": ("Janma Lagna Lord", "জন্ম লগ্নপতি", "जन्म लग्नेश"),
        "Varsha Lagna lord": ("Varsha Lagna Lord", "বর্ষ লগ্নপতি", "वर्ष लग्नेश"),
        "Muntha lord": ("Muntha Lord", "মুন্থা পতি", "मुंथा स्वामी"),
        "Tri-rashi pati": ("Tri-rashi Pati", "ত্রিরাশি পতি", "त्रिराशि पति"),
        "Dina-ratri pati": ("Dina-Ratri Pati", "দিন-রাত্রি পতি", "दिन-रात्रि पति"),
    }
    aspect_i18n = {
        "friendly": ("Friendly Aspect", "মিত্র দৃষ্টি", "मित्र दृष्टि"),
        "inimical": ("Inimical Aspect", "শত্রু দৃষ্টি", "शत्रु दृष्टि"),
        "none": ("No Aspect", "দৃষ্টিহীন", "दृष्टिहीन"),
    }
    is_fav = bool(tajika.get("muntha_favourable"))
    is_day = bool(tajika.get("is_day"))
    yl_reason_en = str(tajika.get("year_lord_reason", ""))
    yl_reason_local = _pick(
        lang,
        "Strongest office-bearer holding Tajika aspect on Varsha Lagna."
        if "strongest" in yl_reason_en and "no office-bearer" not in yl_reason_en
        else "Most offices held & Pancha-vargiya strength among the 5 Pancha-adhikari lords.",
        "বর্ষ লগ্নে তাজিক দৃষ্টিদানকারী পঞ্চ-অধিকারীর মধ্যে সর্বোচ্চ পঞ্চবর্গীয় বলশালী গ্রহ।"
        if "no office-bearer" not in yl_reason_en
        else "পঞ্চ-অধিকারীতে সর্বাধিক দায়িত্ব ও পঞ্চবর্গীয় বল অনুযায়ী নির্ধারিত বর্ষেশ।",
        "वर्ष लग्न पर ताजिक दृष्टि रखने वाले पंच-अधिकारी ग्रहों में सर्वाधिक बलशाली ग्रह।"
        if "no office-bearer" not in yl_reason_en
        else "पंच-अधिकारियों में सर्वाधिक दायित्व व पंचवर्गीय बल से निर्धारित वर्षेश।",
    )

    bearers_loc = []
    for ob in tajika.get("office_bearers") or []:
        ob_copy = dict(ob)
        r_tri = role_i18n.get(ob.get("role", ""))
        ob_copy["role_local"] = _pick(lang, *r_tri) if r_tri else str(ob.get("role", ""))
        ob_copy["planet_local"] = _loc_planet(str(ob.get("planet", "")), lang)
        asp_raw = str(ob.get("aspect") or "none")
        a_tri = aspect_i18n.get(asp_raw, aspect_i18n["none"])
        ob_copy["aspect_local"] = _pick(lang, *a_tri)
        bearers_loc.append(ob_copy)

    planets_loc = []
    for pl in tajika.get("planets") or []:
        pl_copy = dict(pl)
        pl_copy["planet_local"] = _loc_planet(str(pl.get("planet", "")), lang)
        pos_str = str(pl.get("position", ""))
        for s_en in SIGNS_EN:
            if s_en in pos_str:
                pos_str = pos_str.replace(s_en, _loc_sign(s_en, lang))
                break
        pl_copy["position_local"] = pos_str
        planets_loc.append(pl_copy)

    out = dict(tajika)
    v_lag_str = str(tajika.get("varsha_lagna", ""))
    p_shm_str = str(tajika.get("punya_saham", ""))
    for s_en in SIGNS_EN:
        s_loc = _loc_sign(s_en, lang)
        if s_en in v_lag_str:
            v_lag_str = v_lag_str.replace(s_en, s_loc)
        if s_en in p_shm_str:
            p_shm_str = p_shm_str.replace(s_en, s_loc)
    out["varsha_lagna_local"] = v_lag_str
    out["punya_saham_local"] = p_shm_str
    out["varsha_lagna_sign_local"] = _loc_sign(str(tajika.get("varsha_lagna_sign", "")), lang)
    out["muntha_sign_local"] = _loc_sign(str(tajika.get("muntha_sign", "")), lang)
    out["muntha_lord_local"] = _loc_planet(str(tajika.get("muntha_lord", "")), lang)
    out["muntha_verdict_local"] = _pick(
        lang,
        "Favorable Muntha Placement (Growth & Support)" if is_fav else "Testing Muntha Placement (Patience & Remedies Advised)",
        "শুভ মুন্থা অবস্থান (উন্নতি ও সহায়ক বছর)" if is_fav else "পরীক্ষামূলক মুন্থা অবস্থান (সংযম ও প্রতিকার শুভ)",
        "शुभ मुंथा स्थिति (प्रगति व सहयोगी वर्ष)" if is_fav else "चुनौतीपूर्ण मुंथा स्थिति (धैर्य व उपाय आवश्यक)",
    )
    out["year_lord_local"] = _loc_planet(str(tajika.get("year_lord", "")), lang)
    out["year_lord_reason_local"] = yl_reason_local
    out["is_day_label"] = _pick(
        lang,
        "Day Solar Return" if is_day else "Night Solar Return",
        "দিবা সৌর প্রত্যাবর্তন" if is_day else "রাত্রি সৌর প্রত্যাবর্তন",
        "दिवा सौर वर्ष प्रवेश" if is_day else "रात्रि सौर वर्ष प्रवेश",
    )
    out["office_bearers"] = bearers_loc
    out["planets"] = planets_loc

    # Localize Panchavargiya, Harsha Bala, 40 Sahams, Tripataki Chakra, and Varsha Charts
    pv_loc = []
    for row in tajika.get("panchavargiya_table") or []:
        r2 = dict(row)
        r2["planet_local"] = _loc_planet(str(row.get("planet", "")), lang)
        pv_loc.append(r2)
    out["panchavargiya_table"] = pv_loc

    hb_status_map = {
        "Full": ("Full Strength", "পূর্ণ বল", "पूर्ण बल"),
        "Medium": ("Moderate Strength", "মধ্যম বল", "मध्यम बल"),
        "Weak": ("Low Strength", "কম বল", "न्यून बल"),
    }
    hb_loc = []
    for row in tajika.get("harsha_bala") or []:
        r2 = dict(row)
        r2["planet_local"] = _loc_planet(str(row.get("planet", "")), lang)
        r2["status_local"] = _pick(lang, *hb_status_map.get(str(row.get("status", "")), hb_status_map["Medium"]))
        hb_loc.append(r2)
    out["harsha_bala"] = hb_loc

    sahams_loc = []
    for sh in tajika.get("sahams") or []:
        s2 = dict(sh)
        s2["sign_local"] = _loc_sign(str(sh.get("sign", "")), lang)
        s2["lord_local"] = _loc_planet(str(sh.get("lord", "")), lang)
        pos_s = str(sh.get("position", ""))
        for s_en in SIGNS_EN:
            if s_en in pos_s:
                pos_s = pos_s.replace(s_en, _loc_sign(s_en, lang))
                break
        s2["position_local"] = pos_s
        sahams_loc.append(s2)
    out["sahams"] = sahams_loc

    tri = dict(tajika.get("tripataki_chakra") or {})
    if tri:
        vedhas_loc = []
        for v in tri.get("planet_vedhas") or []:
            v2 = dict(v)
            v2["planet_local"] = _loc_planet(str(v.get("planet", "")), lang)
            v2["sign_local"] = _loc_sign(str(v.get("sign", "")), lang)
            v2["nature_local"] = _pick(
                lang,
                str(v.get("nature", "Benefic")),
                "শুভ" if v.get("nature") == "Benefic" else "পাপ",
                "शुभ" if v.get("nature") == "Benefic" else "पाप",
            )
            vedhas_loc.append(v2)
        tri["planet_vedhas"] = vedhas_loc
        out["tripataki_chakra"] = tri

    return out


def enrich_kundli_response_data(
    *,
    payload: Any,
    raw_planets: dict[str, dict[str, Any]],
    asc_lon: float,
    d9_asc_sign_idx: int,
    moon_sign_idx: int,
    asc_sign_idx: int,
    d1_chart_planets: list[KundliChartPlanet],
    d9_chart_planets: list[KundliChartPlanet],
    d10_chart_planets: list[KundliChartPlanet],
    d7_chart_planets: list[KundliChartPlanet],
    yogas_status: list[Any],
    doshas_analysis: list[Any],
    remedies: Any | None,
    current_dasha: Any | None,
    siddh_data: dict[str, Any],
    planetary_dignities: list[Any] | None = None,
    jd_ut: float | None = None,
    lat: float = 22.5726,
    lon: float = 88.3639,
    birth_dt: datetime | None = None,
    birth_weekday_py: int = 0,
    ayanamsa: str = "lahiri",
) -> dict[str, Any]:
    """Build every unified enrichment block shared by `/kundli` API and Kundli PDFs."""
    lang = payload.language if getattr(payload, "language", "en") in ("en", "bn", "hi") else "en"
    moon_lon = float(raw_planets["Moon"]["lon"])
    planet_positions = {p: float(raw_planets[p]["lon"]) for p in raw_planets}

    chalit_planets, moon_chart_planets = compute_chalit_and_moon_charts(
        raw_planets=raw_planets,
        asc_lon=asc_lon,
        d9_asc_sign_idx=d9_asc_sign_idx,
        moon_sign_idx=moon_sign_idx,
    )
    avakhada = compute_avakhada_details(
        moon_lon=moon_lon,
        asc_sign_idx=asc_sign_idx,
        moon_sign_idx=moon_sign_idx,
        lang=lang,
    )
    ashtakavarga = compute_ashtakavarga_summary(
        raw_planets=raw_planets,
        asc_sign_idx=asc_sign_idx,
        lang=lang,
    )
    kp_insights, nak_insights = compute_kaal_purusha_and_nakshatra_insights(
        d1_chart_planets=d1_chart_planets,
        d1_asc_sign=asc_sign_idx + 1,
        moon_lon=moon_lon,
        lang=lang,
        raw_planets=raw_planets,
        asc_lon=asc_lon,
    )

    try:
        j_rep = jaimini_report(payload, planet_positions, asc_lon)
    except Exception:
        j_rep = {}
    jaimini_summary: dict[str, Any] = {
        "chara_karakas": compute_jaimini_chara_karakas(planet_positions, lang=lang),
        "special_lagnas": j_rep.get("special_lagnas", {}),
        "chara_dasha": j_rep.get("chara_dasha", {}),
        "yogini_dasha": j_rep.get("yogini_dasha", []),
    }

    try:
        graha_drishti = aspect_tables(planet_positions, asc_sign_idx + 1, lang=lang)
    except Exception:
        graha_drishti = {"planets": [], "houses": []}

    rashi_profile_lagna = dict(client_rules.get_sign_profile(asc_sign_idx, lang) or {})  # type: ignore[arg-type]
    if rashi_profile_lagna.get("lord"):
        rashi_profile_lagna["lord_local"] = _loc_planet(str(rashi_profile_lagna["lord"]), lang)
    rashi_profile_moon = dict(client_rules.get_sign_profile(moon_sign_idx, lang) or {})  # type: ignore[arg-type]
    if rashi_profile_moon.get("lord"):
        rashi_profile_moon["lord_local"] = _loc_planet(str(rashi_profile_moon["lord"]), lang)

    try:
        tajika_annual = _build_localized_tajika_annual(
            payload=payload,
            natal_sun=float(raw_planets["Sun"]["lon"]),
            natal_asc_sign=asc_sign_idx + 1,
            lang=lang,
        )
    except Exception:
        tajika_annual = None

    # Nakshatra techniques JSON bundle (exact planetary longitudes)
    moon_nak_idx = avakhada["nakshatra_idx"]
    facts = _build_exact_nakshatra_facts(d1_chart_planets, raw_planets, asc_lon, asc_sign_idx)
    client_nak_tech = client_nakshatra_rules.evaluate_techniques(moon_nak_idx, facts, lang)  # type: ignore[arg-type]
    # Also surface Ashwini-Jyeshtha (0..17) matches from other natal planets & Lagna
    # so charts whose Moon sits in Mula..Revati (or have extra stars occupied) get full coverage.
    other_naks = sorted(
        {
            p["nakshatra_index"]
            for p in facts["planets"]
            if p["nakshatra_index"] != moon_nak_idx and p["nakshatra_index"] < 18
        }
        | (
            {facts["ascendant_nakshatra_index"]}
            if facts["ascendant_nakshatra_index"] != moon_nak_idx
            and facts["ascendant_nakshatra_index"] < 18
            else set()
        )
    )
    other_star_matches: list[dict[str, Any]] = []
    seen_tech = {int(m.get("technique_no", 0)) for m in client_nak_tech.get("matched", [])}
    lagna_lbl = "লগ্ন" if lang == "bn" else "लग्न" if lang == "hi" else "Ascendant"
    for o_idx in other_naks:
        o_res = client_nakshatra_rules.evaluate_techniques(o_idx, facts, lang)  # type: ignore[arg-type]
        occ_parts = [_loc_planet(p["name"], lang) for p in facts["by_nakshatra"].get(o_idx, [])]
        if o_idx == facts["ascendant_nakshatra_index"]:
            occ_parts.append(lagna_lbl)
        occ_label = ", ".join(occ_parts)
        for m in o_res.get("matched", []):
            t_no = int(m.get("technique_no", 0))
            if t_no in seen_tech:
                continue
            seen_tech.add(t_no)
            other_star_matches.append({
                "nakshatra_index": o_idx,
                "nakshatra_name": o_res["nakshatra_name"],
                "nakshatra_name_local": o_res["nakshatra_name_local"],
                "occupants_label": occ_label,
                "technique_no": t_no,
                "theme": m.get("theme", ""),
                "theme_local": m.get("theme_local", m.get("theme", "")),
                "rule": m.get("rule", ""),
                "source": m.get("source", ""),
                "because": m.get("because", []),
            })
    client_nak_tech["other_star_matches"] = other_star_matches

    topic_reports = build_topic_life_reports(
        d1_chart_planets=d1_chart_planets,
        d9_chart_planets=d9_chart_planets,
        d10_chart_planets=d10_chart_planets,
        d7_chart_planets=d7_chart_planets,
        d1_asc_sign=asc_sign_idx + 1,
        ashtakavarga=ashtakavarga,
        yogas_status=yogas_status,
        doshas_analysis=doshas_analysis,
        current_dasha=current_dasha,
        remedies=remedies,
        siddh_data=siddh_data,
        jaimini_data=jaimini_summary,
        planetary_dignities=planetary_dignities,
        lang=lang,
    )

    numerology_sync = build_numerology_name_sync(
        name=getattr(payload, "name", "") or "",
        day=payload.day,
        month=payload.month,
        year=payload.year,
        asc_sign_idx=asc_sign_idx,
        moon_sign_idx=moon_sign_idx,
        remedies=remedies,
        lang=lang,
    )

    now_dt = datetime.now()
    eff_birth_dt = birth_dt or datetime(payload.year, payload.month, payload.day, 12, 0)
    age_years = max(0, int((now_dt - eff_birth_dt).days // 365.2425))

    try:
        from app.services.astrology.bnn_natal_engine import evaluate_bnn_natal_analysis

        bnn_natal_analysis = evaluate_bnn_natal_analysis(
            d1_planets=d1_chart_planets,
            d1_asc_sign=asc_sign_idx + 1,
            raw_planets=raw_planets,
            gender=getattr(payload, "gender", "male") or "male",
            language=lang,
            age_years=age_years,
        )
    except Exception:
        bnn_natal_analysis = None

    # --- Horosoft / BPHS Full Vedic Dossier Modules (100% Web <-> PDF parity) ---
    from app.services.astrology.vedic_advanced_charts import (
        calculate_arudha_and_jaimini_charts,
        calculate_ashtottari_dasha,
        calculate_ghat_chakra,
        calculate_kalachakra_dasha,
        calculate_panchadha_maitri,
        calculate_prastara_and_shodhana,
        calculate_shadbala_bphs,
        calculate_shodashvarga_and_vimsopaka,
        calculate_sudarshan_chakra,
        calculate_tarabala_and_milan,
        calculate_upagrahas,
    )

    is_day_birth = ((float(raw_planets["Sun"]["lon"]) - asc_lon) % 360.0) >= 180.0
    retro_set = {p for p, info in raw_planets.items() if info.get("is_retro")}
    shodash_res = calculate_shodashvarga_and_vimsopaka(asc_lon, planet_positions, lang=lang)
    shadbala_res = calculate_shadbala_bphs(
        planet_positions,
        asc_lon,
        is_day=is_day_birth,
        birth_weekday_py=birth_weekday_py,
        retrograde_planets=retro_set,
        lang=lang,
    )
    maitri_res = calculate_panchadha_maitri(planet_positions, lang=lang)
    upagrahas_res = calculate_upagrahas(
        jd_ut=jd_ut if jd_ut is not None else 2451545.0,
        lat=lat,
        lon=lon,
        asc_lon=asc_lon,
        sun_lon=float(raw_planets["Sun"]["lon"]),
        moon_lon=moon_lon,
        birth_weekday_py=birth_weekday_py,
        ayanamsa=ayanamsa,
        lang=lang,
    )
    ghat_res = calculate_ghat_chakra(moon_sign_idx, lang=lang)
    arudha_res = calculate_arudha_and_jaimini_charts(
        asc_lon=asc_lon,
        planet_positions=planet_positions,
        special_lagnas=jaimini_summary.get("special_lagnas"),
        lang=lang,
    )
    prastara_res = calculate_prastara_and_shodhana(planet_positions, asc_lon, lang=lang)
    tara_res = calculate_tarabala_and_milan(moon_nak_idx, lang=lang)
    sudarshan_res = calculate_sudarshan_chakra(asc_lon, planet_positions, lang=lang)
    kalachakra_res = calculate_kalachakra_dasha(
        moon_lon=moon_lon,
        birth_dt=eff_birth_dt,
        now_dt=now_dt,
        lang=lang,
    )
    ashtottari_res = calculate_ashtottari_dasha(
        moon_lon=moon_lon,
        birth_dt=eff_birth_dt,
        now_dt=now_dt,
        lang=lang,
    )

    return {
        "chalit_planets": chalit_planets,
        "chalit_asc_sign": asc_sign_idx + 1,
        "moon_chart_planets": moon_chart_planets,
        "avakhada": avakhada,
        "ashtakavarga": ashtakavarga,
        "kaal_purusha_insights": kp_insights,
        "nakshatra_predictive_insights": nak_insights,
        "jaimini_summary": jaimini_summary,
        "graha_drishti": graha_drishti,
        "rashi_profile_lagna": rashi_profile_lagna,
        "rashi_profile_moon": rashi_profile_moon,
        "client_nakshatra_techniques": client_nak_tech,
        "topic_reports": topic_reports,
        "numerology_name_sync": numerology_sync,
        "tajika_annual": tajika_annual,
        "bnn_natal_analysis": bnn_natal_analysis,
        "shodashvarga": shodash_res,
        "vimsopaka_bala": shodash_res.get("vimsopaka", []),
        "shadbala": shadbala_res,
        "panchadha_maitri": maitri_res,
        "upagrahas": upagrahas_res,
        "ghat_chakra": ghat_res,
        "arudha_charts": arudha_res,
        "prastarashtakavarga": prastara_res,
        "tarabala_chakra": tara_res,
        "sudarshan_chakra": sudarshan_res,
        "kalachakra_dasha": kalachakra_res,
        "ashtottari_dasha": ashtottari_res,
    }
