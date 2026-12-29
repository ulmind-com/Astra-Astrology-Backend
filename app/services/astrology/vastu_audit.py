"""Vastu audit, localized catalog getters and the 100-point plan report.

Rules come from the client's documents:
* Room x zone scores, impacts and remedies: `vastu_engine.ROOM_EVALUATION_RULES`
  (MahaVastu 16 zones) and `COMMERCIAL_ROOM_RULES` (Advanced Vastu by Deepak
  Rajput, pages 7-11).
* The 100-point plan report, good directions per room, cut effects and
  entrance notes: Advanced Vastu by Deepak Rajput, pages 7-20.
* Remedies: the curated catalog plus every tip of *Vastu Tips (120) &
  Remedies of Problems* (`vastu_tips_data`).
"""

from __future__ import annotations

import re
from typing import Any

from app.schemas.vastu import (
    AstroVastuRule,
    MedicalVastuItem,
    PadaInfo,
    PlacementEvaluationItem,
    PlanScoreItem,
    VastuAuditResponse,
    VastuRemedyItem,
    VastuZoneInfo,
)
from app.services.astrology import vastu_engine as ve
from app.services.astrology.vastu_entrance_padas import ENTRANCE_PADAS, entrance_details
from app.services.astrology.vastu_i18n import tr, tr_list
from app.services.astrology.vastu_tips_data import CATEGORY_LABEL, GROUP_LABEL, TIPS
from app.services.astrology.vastu_zone_effects import ZONE_EFFECTS

T3 = tuple[str, str, str]
_IDX = {"en": 0, "bn": 1, "hi": 2}
ZONES = [
    "N",
    "NNE",
    "NE",
    "ENE",
    "E",
    "ESE",
    "SE",
    "SSE",
    "S",
    "SSW",
    "SW",
    "WSW",
    "W",
    "WNW",
    "NW",
    "NNW",
]
MAIN8 = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
PROPERTY_TYPES = ("residential", "commercial", "industrial")


def norm_lang(language: str | None) -> str:
    lang = (language or "bn").lower().strip()
    return lang if lang in _IDX else "bn"


def _p(t: T3, lang: str) -> str:
    return t[_IDX[lang]]


def _loc(model: Any, lang: str) -> Any:
    """Copy of a pydantic model with every text field in the asked language."""
    if lang == "bn":
        return model
    upd: dict[str, Any] = {}
    for name, val in model.__dict__.items():
        if isinstance(val, str):
            upd[name] = tr(val, lang)
        elif isinstance(val, list) and val and all(isinstance(x, str) for x in val):
            upd[name] = tr_list(val, lang)
    return model.model_copy(update=upd)


ZONE_LABEL: dict[str, T3] = {
    "N": ("North", "উত্তর", "उत्तर"),
    "NNE": ("North-North-East", "উত্তর-উত্তর-পূর্ব", "उत्तर-उत्तर-पूर्व"),
    "NE": ("North-East", "উত্তর-পূর্ব", "उत्तर-पूर्व"),
    "ENE": ("East-North-East", "পূর্ব-উত্তর-পূর্ব", "पूर्व-उत्तर-पूर्व"),
    "E": ("East", "পূর্ব", "पूर्व"),
    "ESE": ("East-South-East", "পূর্ব-দক্ষিণ-পূর্ব", "पूर्व-दक्षिण-पूर्व"),
    "SE": ("South-East", "দক্ষিণ-পূর্ব", "दक्षिण-पूर्व"),
    "SSE": ("South-South-East", "দক্ষিণ-দক্ষিণ-পূর্ব", "दक्षिण-दक्षिण-पूर्व"),
    "S": ("South", "দক্ষিণ", "दक्षिण"),
    "SSW": ("South-South-West", "দক্ষিণ-দক্ষিণ-পশ্চিম", "दक्षिण-दक्षिण-पश्चिम"),
    "SW": ("South-West", "দক্ষিণ-পশ্চিম", "दक्षिण-पश्चिम"),
    "WSW": ("West-South-West", "পশ্চিম-দক্ষিণ-পশ্চিম", "पश्चिम-दक्षिण-पश्चिम"),
    "W": ("West", "পশ্চিম", "पश्चिम"),
    "WNW": ("West-North-West", "পশ্চিম-উত্তর-পশ্চিম", "पश्चिम-उत्तर-पश्चिम"),
    "NW": ("North-West", "উত্তর-পশ্চিম", "उत्तर-पश्चिम"),
    "NNW": ("North-North-West", "উত্তর-উত্তর-পশ্চিম", "उत्तर-उत्तर-पश्चिम"),
}


def zone_name(code: str, lang: str) -> str:
    if code == "Center":
        return _p(("Centre", "কেন্দ্র", "केंद्र"), lang)
    return _p(ZONE_LABEL[code], lang) if code in ZONE_LABEL else code


def _own_name(text: str, lang: str) -> str:
    """'Soma (সোম / কুবের)' in one language: the bracket, or the Latin name for English."""
    head, _, tail = text.partition(" (")
    own = tail.rstrip(")").split(" / ")[0].strip()
    return head if lang == "en" or not own else own


def room_name(cat_id: str, lang: str) -> str:
    """A room's name in one language, without its English gloss."""
    if cat_id in PLAN_GOOD:
        return _p(PLAN_GOOD[cat_id]["label"], lang)
    rule = ve.ROOM_EVALUATION_RULES.get(cat_id)
    if not rule:
        return cat_id
    name = tr(rule["name"], lang)
    return name if lang == "en" else re.sub(r"\s*\([^)]*[A-Za-z][^)]*\)", "", name).strip()


# --------------------------------------------------------------------------- 100-point plan report
# Good directions per room (Advanced Vastu, pages 14-19). Each listed main
# direction scores 10, every other main direction 0. A 16-zone intermediate
# (e.g. NNE) takes the average of its two neighbouring main directions.
PLAN_GOOD: dict[str, dict[str, Any]] = {
    "living_room": {"good": ["N", "NE", "E"], "label": ("Living room", "লিভিং রুম", "लिविंग रूम")},
    "dining": {"good": ["NW", "N", "E", "NE"], "label": ("Dining area", "ডাইনিং", "डाइनिंग")},
    "master_bed": {
        "good": ["SW", "S", "W", "NE"],
        "label": ("Master bedroom", "মাস্টার বেডরুম", "मास्टर बेडरूम"),
        "note": {
            "NE": (
                "North-East is allowed only for parents and aged people.",
                "উত্তর-পূর্ব কেবল বাবা-মা ও বয়স্কদের জন্য অনুমোদিত।",
                "उत्तर-पूर्व केवल माता-पिता और बुज़ुर्गों के लिए अनुमत है।",
            )
        },
    },
    "children_bed": {
        "good": ["NW", "NE"],
        "label": ("Children's bedroom", "শিশুদের শোবার ঘর", "बच्चों का शयनकक्ष"),
        "note": {
            "NW": (
                "North-West suits a girl's bedroom.",
                "উত্তর-পশ্চিম মেয়েদের শোবার ঘরের জন্য উপযুক্ত।",
                "उत्तर-पश्चिम लड़की के शयनकक्ष के लिए उपयुक्त है।",
            )
        },
    },
    "guest_bed": {"good": ["NW"], "label": ("Guest bedroom", "অতিথি শোবার ঘর", "अतिथि शयनकक्ष")},
    "kitchen": {"good": ["SE", "NW"], "label": ("Kitchen", "রান্নাঘর", "रसोई")},
    "bathroom": {"good": ["E"], "label": ("Bathroom", "বাথরুম", "बाथरूम")},
    "toilet": {"good": ["SW", "W", "NW"], "label": ("Toilet / WC", "টয়লেট", "शौचालय")},
    "puja_room": {"good": ["N", "NE", "E"], "label": ("Temple", "পূজা ঘর", "पूजा घर")},
}
# One door has one verdict everywhere: the rating of its pada in the entrance books.
DOOR_POINTS = {"positive": 10.0, "neutral": 5.0, "negative": 0.0}

CUT_EFFECTS: dict[str, T3] = {
    "SE": (
        "A missing South-East corner brings disputes in family life, litigation, a bad married life and loans.",
        "দক্ষিণ-পূর্ব কোণ কাটা থাকলে পারিবারিক বিবাদ, মামলা-মোকদ্দমা, অসুখী দাম্পত্য ও ঋণ হয়।",
        "दक्षिण-पूर्व कोना कटा हो तो पारिवारिक विवाद, मुकदमे, दुखी दांपत्य और कर्ज़ होता है।",
    ),
    "NW": (
        "A missing North-West in a plot, home or office brings needless enmity and problems with children.",
        "প্লট, বাড়ি বা অফিসে উত্তর-পশ্চিম কাটা থাকলে অকারণ শত্রুতা ও সন্তানদের নিয়ে সমস্যা হয়।",
        "भूखंड, घर या ऑफ़िस में उत्तर-पश्चिम कटा हो तो अकारण शत्रुता और बच्चों से जुड़ी समस्याएँ होती हैं।",
    ),
    "E": (
        "A missing East brings disrespect and ill fame in society, illnesses like BP and diabetes, health issues and corruption.",
        "পূর্ব কাটা থাকলে সমাজে অসম্মান ও দুর্নাম, রক্তচাপ ও ডায়াবেটিসের মতো রোগ, স্বাস্থ্য সমস্যা ও দুর্নীতি হতে পারে।",
        "पूर्व कटा हो तो समाज में अपमान और बदनामी, रक्तचाप व मधुमेह जैसे रोग, स्वास्थ्य समस्याएँ और भ्रष्टाचार हो सकता है।",
    ),
    "W": (
        "A missing West brings delays in work, differences between the couple and business loss.",
        "পশ্চিম কাটা থাকলে কাজে বিলম্ব, দম্পতির মধ্যে মতভেদ ও ব্যবসায় ক্ষতি হয়।",
        "पश्चिम कटा हो तो काम में देरी, दंपति में मतभेद और व्यापार में हानि होती है।",
    ),
    "S": (
        "A missing South brings issues with job or business.",
        "দক্ষিণ কাটা থাকলে চাকরি বা ব্যবসায় সমস্যা হয়।",
        "दक्षिण कटा हो तो नौकरी या व्यापार में समस्याएँ होती हैं।",
    ),
    "N": (
        "A missing North brings loss of wealth and prosperity, strains the household's finances, brings brain-related illnesses and debts.",
        "উত্তর কাটা থাকলে ধনসম্পদ ও সমৃদ্ধি কমে, সংসারের আর্থিক অবস্থা খারাপ হয়, মস্তিষ্কের রোগ ও ঋণ হয়।",
        "उत्तर कटा हो तो धन और समृद्धि घटती है, घर की आर्थिक स्थिति बिगड़ती है, मस्तिष्क संबंधी रोग और कर्ज़ होता है।",
    ),
    "NE": (
        "A missing North-East brings old-age difficulties for the owner, affects children's studies, growth and health, makes it hard to establish a business, brings regular money problems and irreligiousness.",
        "উত্তর-পূর্ব কাটা থাকলে মালিকের বার্ধক্যে কষ্ট, সন্তানদের পড়াশোনা, উন্নতি ও স্বাস্থ্যের ক্ষতি, ব্যবসা দাঁড় করাতে অসুবিধা, নিয়মিত অর্থকষ্ট ও ধর্মবিমুখতা আসে।",
        "उत्तर-पूर्व कटा हो तो स्वामी को बुढ़ापे में कष्ट, बच्चों की पढ़ाई, उन्नति और स्वास्थ्य पर असर, व्यापार जमाने में कठिनाई, नियमित आर्थिक तंगी और धर्म से दूरी आती है।",
    ),
    "SW": (
        "A missing South-West brings mental and physical problems in the family, illness, accidents, surgery, death and trouble with progeny.",
        "দক্ষিণ-পশ্চিম কাটা থাকলে পরিবারে মানসিক ও শারীরিক সমস্যা, রোগ, দুর্ঘটনা, অস্ত্রোপচার, মৃত্যুভয় ও সন্তান সংক্রান্ত সমস্যা হয়।",
        "दक्षिण-पश्चिम कटा हो तो परिवार में मानसिक और शारीरिक समस्याएँ, रोग, दुर्घटना, ऑपरेशन, मृत्यु भय और संतान संबंधी कष्ट होते हैं।",
    ),
}

# Which main direction a 16-zone cut falls under, for the cut-effect text.
CUT_TO_MAIN = {
    "NNE": "NE",
    "ENE": "NE",
    "ESE": "SE",
    "SSE": "SE",
    "SSW": "SW",
    "WSW": "SW",
    "WNW": "NW",
    "NNW": "NW",
}


def _main_dir_of_degree(deg: float) -> str:
    return MAIN8[int(((deg % 360.0) + 22.5) // 45.0) % 8]


def _plan_points(good: list[str], zone: str) -> float:
    if zone in MAIN8:
        return 10.0 if zone in good else 0.0
    i = ZONES.index(zone)
    a, b = ZONES[i - 1], ZONES[(i + 1) % 16]
    return ((10.0 if a in good else 0.0) + (10.0 if b in good else 0.0)) / 2.0


def plan_report(
    entrance: PadaInfo,
    entrance_degree: float,
    placements: dict[str, str],
    cuts: list[str],
    centre_open: bool | None,
    lang: str,
) -> tuple[int | None, str, list[PlanScoreItem], list[str]]:
    items: list[PlanScoreItem] = []
    deg_dir = _main_dir_of_degree(entrance_degree)
    items.append(
        PlanScoreItem(
            key="main_door",
            label=_p(("Main door", "প্রধান দরজা", "मुख्य द्वार"), lang),
            placed=f"{zone_name(deg_dir, lang)} · {entrance.pada_id}",
            points=DOOR_POINTS[ENTRANCE_PADAS[entrance.pada_id][0]],
            note=_p(
                (
                    "Good door padas: N3, N4, N8, E3, E4, S2, S3, S4, W3, W4. N5 is neutral.",
                    "শুভ দরজার পদ: N3, N4, N8, E3, E4, S2, S3, S4, W3, W4। N5 মধ্যম।",
                    "शुभ द्वार पद: N3, N4, N8, E3, E4, S2, S3, S4, W3, W4। N5 मध्यम है।",
                ),
                lang,
            ),
        )
    )
    for key, rule in PLAN_GOOD.items():
        z = placements.get(key)
        if not z:
            continue
        pts = _plan_points(rule["good"], z)
        good_txt = ", ".join(zone_name(g, lang) for g in rule["good"])
        note = _p(("Good directions: ", "শুভ দিক: ", "शुभ दिशाएँ: "), lang) + good_txt
        extra = rule.get("note", {}).get(z)
        if extra:
            note += _p((". ", "। ", "। "), lang) + _p(extra, lang)
        items.append(
            PlanScoreItem(
                key=key,
                label=_p(rule["label"], lang),
                placed=zone_name(z, lang),
                points=pts,
                note=note,
            )
        )

    cut_effects: list[str] = []
    clean_cuts = [c for c in dict.fromkeys(c.strip().upper() for c in cuts) if c in ZONES]
    items.append(
        PlanScoreItem(
            key="cuts",
            label=_p(("Cuts", "কাটা অংশ", "कटा भाग"), lang),
            placed=", ".join(zone_name(c, lang) for c in clean_cuts)
            or _p(("No cuts", "কোনো কাটা নেই", "कोई कटाव नहीं"), lang),
            points=0.0 if clean_cuts else 10.0,
            note=_p(
                (
                    "Cuts are not allowed at all in Vastu.",
                    "বাস্তুতে কোনো কাটা অংশ একেবারেই অনুমোদিত নয়।",
                    "वास्तु में कटा भाग बिल्कुल अनुमत नहीं है।",
                ),
                lang,
            ),
        )
    )
    for c in clean_cuts:
        main = CUT_TO_MAIN.get(c, c)
        txt = _p(CUT_EFFECTS[main], lang)
        if txt not in cut_effects:
            cut_effects.append(txt)

    if centre_open is not None:
        items.append(
            PlanScoreItem(
                key="centre",
                label=_p(("Centre (Brahmasthan)", "কেন্দ্র (ব্রহ্মস্থান)", "केंद्र (ब्रह्मस्थान)"), lang),
                placed=_p(("Open", "খোলা", "खुला"), lang)
                if centre_open
                else _p(("Occupied", "ভারযুক্ত", "भारयुक्त"), lang),
                points=10.0 if centre_open else 0.0,
                note=_p(
                    (
                        "The Brahmasthan should be light, empty and free of weight, with no toilet in the centre.",
                        "ব্রহ্মস্থান হালকা, ফাঁকা ও ভারমুক্ত রাখা উচিত, কেন্দ্রে টয়লেট থাকবে না।",
                        "ब्रह्मस्थान हल्का, खाली और भारमुक्त हो, केंद्र में शौचालय न हो।",
                    ),
                    lang,
                ),
            )
        )

    scored = sum(i.points for i in items)
    total = sum(i.max_points for i in items)
    score = int(round(scored / total * 100)) if total else None
    if score is None:
        grade = ""
    elif score >= 100:
        grade = _p(("Excellent", "চমৎকার", "उत्कृष्ट"), lang)
    elif score >= 80:
        grade = _p(("Very good", "খুব ভালো", "बहुत अच्छा"), lang)
    elif score >= 51:
        grade = _p(("Good", "ভালো", "अच्छा"), lang)
    else:
        grade = _p(
            (
                "Average: get the doshas fixed soon with simple remedies",
                "সাধারণ: সহজ প্রতিকারে শীঘ্র দোষ সংশোধন করুন",
                "सामान्य: सरल उपायों से जल्द दोष ठीक करें",
            ),
            lang,
        )
    return score, grade, items, cut_effects


# --------------------------------------------------------------------------- remedies
def _catalog_item(r: dict[str, Any], lang: str) -> VastuRemedyItem:
    zones = [z for z in r["target_zone"].replace(" ", "").split("/") if z in ZONES]
    return _loc(
        VastuRemedyItem(
            remedy_id=r["id"],
            category=r["category"],
            title_bn=r["title_bn"],
            action_bn=r["action_bn"],
            target_zone=r["target_zone"],
            item_required=r["item_required"],
            zones=zones,
            kind="place",
            source="catalog",
        ),
        lang,
    )


def _tip_item(idx: int, tip: tuple, lang: str) -> VastuRemedyItem:
    tid, group, cat, zones, kind, en, bn, hi = tip
    text = {"en": en, "bn": bn, "hi": hi}[lang]
    zl = [z for z in zones.split(",") if z] if zones else []
    return VastuRemedyItem(
        remedy_id=1000 + idx,
        category=CATEGORY_LABEL[cat][0],
        title_bn=_p(CATEGORY_LABEL[cat], lang),
        action_bn=text,
        target_zone=", ".join(zl),
        item_required="",
        zones=zl,
        kind=kind,
        source=tid,
        group=_p(GROUP_LABEL[group], lang),
    )


def all_remedies(
    category: str | None = None, zone: str | None = None, lang: str = "bn"
) -> list[VastuRemedyItem]:
    out = [_catalog_item(r, lang) for r in ve.VASTU_REMEDIES_CATALOG]
    out += [_tip_item(i, t, lang) for i, t in enumerate(TIPS)]
    if category:
        c = category.strip().lower()
        out = [r for r in out if r.category.lower() == c or r.title_bn.lower() == c]
    if zone:
        z = zone.strip().upper()
        out = [r for r in out if z in r.zones]
    return out


# --------------------------------------------------------------------------- localized getters
def pada_info(p: dict[str, Any], lang: str) -> PadaInfo:
    c = p["center"]
    return _loc(
        PadaInfo(
            pada_id=p["pada_id"],
            quadrant=p["quadrant"],
            deity=p["deity"],
            start_degree=round((c - 5.625) % 360.0, 2),
            center_degree=round(c, 2),
            end_degree=round((c + 5.625) % 360.0, 2),
            is_auspicious=p["auspicious"],
            life_effects=p["effects"],
            challenge=p["challenge"],
        ),
        lang,
    )


def _with_entrance(info: PadaInfo, lang: str) -> PadaInfo:
    extra = entrance_details(info.pada_id, lang)
    return info.model_copy(update=extra) if extra else info


def resolve_pada(degree: float, lang: str = "bn") -> PadaInfo:
    return _with_entrance(_loc(ve.resolve_entrance_pada(degree), lang), lang)


def all_padas(lang: str = "bn") -> list[PadaInfo]:
    return [_with_entrance(pada_info(p, lang), lang) for p in ve.PADA_DEFINITIONS]


def all_zones(lang: str = "bn") -> list[VastuZoneInfo]:
    out = []
    for code, z in ve.ZONE_METADATA.items():
        out.append(
            _loc(
                VastuZoneInfo(
                    zone_code=code,
                    zone_name=z["name"],
                    zone_name_bn=z["name_bn"],
                    center_degree=z["center"],
                    element=z["element"],
                    element_bn=z["element_bn"],
                    body_organs=z["organs"],
                    dosha=z["dosha"],
                    life_aspect=z["life_aspect"],
                    ideal_placements=z["ideal"],
                    prohibited_placements=z["prohibited"],
                    self_colors=z["self_colors"],
                    enhancing_colors=z["enhancing"],
                    destructive_colors=z["destructive"],
                ),
                lang,
            )
        )
    return out


def medical_catalog(lang: str = "bn") -> list[MedicalVastuItem]:
    return [_loc(m, lang) for m in ve.MEDICAL_VASTU_CATALOG]


def astrovastu_rules(planet_id: str | None = None, lang: str = "bn") -> list[AstroVastuRule]:
    return [_loc(r, lang) for r in ve.get_astrovastu_rules(planet_id)]


# --------------------------------------------------------------------------- audit
RATING_LABEL: dict[str, T3] = {
    "Excellent": ("Excellent", "চমৎকার", "उत्कृष्ट"),
    "Good": ("Good", "ভালো", "अच्छा"),
    "Acceptable": ("Acceptable", "গ্রহণযোগ্য", "स्वीकार्य"),
    "Fault": ("Fault", "দোষ", "दोष"),
    "Critical Negative": ("Critical", "মারাত্মক দোষ", "गंभीर दोष"),
}

# Rooms scored by the plan report only; their 16-zone score is derived from it.
PLAN_ONLY_ROOMS = ("living_room", "dining", "children_bed", "guest_bed", "bathroom")


# The 16-zone table that speaks about the same room as an audit room. The compass reads the
# same tables, so the two can never disagree.
ROOM_TABLE: dict[str, str] = {
    "kitchen": "kitchen",
    "master_bed": "bedroom",
    "toilet": "toilet",
    "puja_room": "temple",
    "underground_water": "borewell",
    "overhead_tank": "water-tank",
    "staircase": "staircase",
    "living_room": "living-room",
    "dining": "dining-hall",
    "guest_bed": "guest-room",
    "dustbin": "dustbin",
    "washing_machine": "washing-area",
    "study_room": "study-room",
    "septic_tank": "septic-tank",
    "inverter": "inverter",
    "medicine_box": "medicine-box",
    "bar": "bar",
    "servant_room": "staff-servants",
    "store_room": "store-room",
    "ac_cooler": "ac",
    "crockery": "crockery",
    "pet_place": "pet-place",
    "security_room": "security-room",
    "tv_music": "television-music-system",
    "heater": "heater",
}
# The scores each verdict allows, and the score of a zone the room rules leave out.
VERDICT_BAND: dict[str, tuple[int, int, int]] = {
    "best": (90, 100, 95),
    "good": (75, 89, 80),
    "neutral": (60, 74, 65),
    "avoid": (0, 45, 30),
}


def room_reading(cat_id: str, zone: str, lang: str) -> tuple[int, str | None]:
    """Score out of 100 and effect of a room in a zone; no effect when no rule speaks of it.

    A room rule keeps its own score and words only while they agree with the zone table.
    """
    rule = ve.ROOM_EVALUATION_RULES.get(cat_id, {})
    own = rule.get("scores", {}).get(zone)
    if own is None and cat_id in PLAN_ONLY_ROOMS:
        # Out of its best directions such a room is only "not recommended", never a serious defect.
        own = max(30, int(round(_plan_points(PLAN_GOOD[cat_id]["good"], zone) * 10)))
    words = rule.get("impacts", {}).get(zone)
    cell = ZONE_EFFECTS.get(ROOM_TABLE.get(cat_id, ""), {}).get(zone)
    if cell is None:
        return (50 if own is None else int(own)), (tr(words, lang) if words else None)
    low, high, usual = VERDICT_BAND[cell[0]]
    if own is None:
        return usual, cell[_IDX[lang] + 1]
    if low <= own <= high:
        return int(own), (tr(words, lang) if words else cell[_IDX[lang] + 1])
    return min(max(int(own), low), high), cell[_IDX[lang] + 1]


def _good_zones(cat_id: str, lang: str) -> str:
    """The zones a room does well in, best first, for a room that should be moved."""
    ranked = sorted(ZONES, key=lambda z: -room_reading(cat_id, z, lang)[0])
    best = [z for z in ranked if room_reading(cat_id, z, lang)[0] >= 75][:4]
    return ", ".join(zone_name(z, lang) for z in best)


def _rating(score: int) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 50:
        return "Acceptable"
    if score > 20:
        return "Fault"
    return "Critical Negative"


def perform_audit(
    main_entrance_degree: float,
    placements: dict[str, str],
    property_type: str = "residential",
    language: str = "bn",
    cuts: list[str] | None = None,
    centre_open: bool | None = None,
    extensions: list[str] | None = None,
    focus_goal: str | None = None,
    zone_colors: dict[str, str] | None = None,
    plot_shape: str | None = None,
    plot_slope: str | None = None,
) -> VastuAuditResponse:
    lang = norm_lang(language)
    ptype = property_type if property_type in PROPERTY_TYPES else "residential"
    cuts = cuts or []
    extensions = extensions or []
    entrance_bn = ve.resolve_entrance_pada(main_entrance_degree)
    entrance = _with_entrance(_loc(entrance_bn, lang), lang)
    door = ENTRANCE_PADAS[entrance_bn.pada_id][0]
    door_name = f"{entrance.pada_id}, {_own_name(entrance.deity, lang)}"

    clean: dict[str, str] = {}
    for cat_id, zone_code in placements.items():
        z = (zone_code or "").strip().upper()
        if z in ZONES and (cat_id in ve.ROOM_EVALUATION_RULES or cat_id in PLAN_ONLY_ROOMS):
            clean[cat_id] = z

    weights = ve.PROPERTY_WEIGHTS[ptype]
    evaluations: list[PlacementEvaluationItem] = []
    warnings: list[str] = []
    faulty: list[tuple[str, str]] = []
    total = 0.0
    max_total = 0.0

    if door == "negative":
        warnings.append(
            _p(
                (
                    f"The main entrance ({door_name}) is not auspicious. {entrance.entrance_effect}",
                    f"মূল প্রবেশদ্বার ({door_name}) শুভ নয়। {entrance.entrance_effect}",
                    f"मुख्य प्रवेश द्वार ({door_name}) शुभ नहीं है। {entrance.entrance_effect}",
                ),
                lang,
            )
        )

    for cat_id, z in clean.items():
        rule = ve.ROOM_EVALUATION_RULES.get(cat_id, {})
        name = room_name(cat_id, lang)
        score, effect = room_reading(cat_id, z, lang)
        remedies = rule.get("remedies", {})
        if effect:
            impact = effect
        elif cat_id in PLAN_ONLY_ROOMS:
            impact = _p(
                (
                    f"{name} suits the {zone_name(z, 'en')}.",
                    f"{name} {zone_name(z, 'bn')} দিকে শুভ।",
                    f"{name} {zone_name(z, 'hi')} दिशा में शुभ है।",
                )
                if score >= 75
                else (
                    f"{name} is not recommended in the {zone_name(z, 'en')}.",
                    f"{name} {zone_name(z, 'bn')} দিকে রাখার পরামর্শ দেওয়া হয় না।",
                    f"{name} {zone_name(z, 'hi')} दिशा में रखने की सलाह नहीं है।",
                ),
                lang,
            )
        else:
            meaning = tr(ve.ZONE_METADATA[z]["life_aspect"], lang)
            if score >= 75:
                impact = _p(
                    (
                        f"A good zone for it. This zone governs: {meaning}",
                        f"এর জন্য শুভ জোন। এই জোনের বিষয়: {meaning}",
                        f"इसके लिए शुभ ज़ोन। इस ज़ोन का विषय: {meaning}",
                    ),
                    lang,
                )
            elif score < 50:
                impact = _p(
                    (
                        f"Not a suitable zone for it. This zone governs: {meaning}",
                        f"এর জন্য উপযুক্ত জোন নয়। এই জোনের বিষয়: {meaning}",
                        f"इसके लिए उपयुक्त ज़ोन नहीं। इस ज़ोन का विषय: {meaning}",
                    ),
                    lang,
                )
            else:
                impact = _p(
                    (
                        f"Neither recommended nor forbidden here. This zone governs: {meaning}",
                        f"এখানে বিশেষ শুভ বা বর্জনীয় নয়। এই জোনের বিষয়: {meaning}",
                        f"यहाँ न विशेष शुभ, न वर्जित। इस ज़ोन का विषय: {meaning}",
                    ),
                    lang,
                )
        if score >= 75:
            remedy = _p(
                (
                    "No special remedy is needed.",
                    "কোনো বিশেষ প্রতিকারের প্রয়োজন নেই।",
                    "किसी विशेष उपाय की आवश्यकता नहीं।",
                ),
                lang,
            )
        elif remedies:
            remedy = tr(
                remedies.get(z, remedies.get("default", "কোনো বিশেষ প্রতিকারের প্রয়োজন নেই।")), lang
            )
        else:
            remedy = _p(
                ("Better zones for it: ", "এর জন্য ভালো জোন: ", "इसके लिए बेहतर ज़ोन: "), lang
            ) + _good_zones(cat_id, lang)
        metal = (
            tr(rule["metal_strip"], lang) if score < 60 and rule.get("metal_strip") else None
        )

        w = weights.get(cat_id, 1.0)
        total += score * w
        max_total += 100 * w
        rating = _rating(score)
        if score < 60:
            faulty.append((cat_id, z))
        if score <= 20:
            warnings.append(f"{name}, {zone_name(z, lang)}: {impact}")
        evaluations.append(
            PlacementEvaluationItem(
                category_id=cat_id,
                category_name=name,
                placed_zone=z,
                rating=rating,
                score=score,
                impact_bn=impact,
                remedy_bn=remedy,
                metal_strip_blocking=metal,
                object_remedy=_p(
                    (
                        "See the matching remedies below.",
                        "নিচের মিলিয়ে দেওয়া প্রতিকারগুলো দেখুন।",
                        "नीचे दिए मिलते-जुलते उपाय देखें।",
                    ),
                    lang,
                )
                if score < 60
                else None,
            )
        )

    final = int(round(total / max_total * 100)) if max_total else 75
    if door == "positive":
        final = min(final + 5, 100)
    elif door == "negative":
        final = max(final - 15, 20)
    if clean.get("generator") in ("N", "NNE", "NE", "E"):
        final = max(final - 5, 0)

    if final >= 85:
        grade = _p(
            (
                "A+ (excellent, prosperous Vastu)",
                "A+ (অত্যন্ত চমৎকার ও সমৃদ্ধিপ্রদ বাস্তু)",
                "A+ (अत्यंत उत्तम और समृद्धिदायक वास्तु)",
            ),
            lang,
        )
        summary = _p(
            (
                "The layout follows Vastu well and is full of positive energy. Simple routine cleanliness will keep it that way.",
                "ভবনটির বাস্তু বিন্যাস অত্যন্ত বিজ্ঞানসম্মত এবং ইতিবাচক শক্তি প্রবাহে পরিপূর্ণ। সামান্য কিছু সাধারণ সুরভী ও রুটিন পরিচ্ছন্নতা বজায় রাখলেই সর্বোচ্চ বরকত বজায় থাকবে।",
                "भवन का वास्तु विन्यास बहुत अच्छा है और सकारात्मक ऊर्जा से भरा है। सामान्य सफ़ाई बनाए रखने से यह बना रहेगा।",
            ),
            lang,
        )
    elif final >= 65:
        grade = _p(
            (
                "B (average Vastu, some corrections needed)",
                "B (মধ্যম মানের বাস্তু - কিছু সংশোধন প্রয়োজন)",
                "B (मध्यम वास्तु, कुछ सुधार आवश्यक)",
            ),
            lang,
        )
        summary = _p(
            (
                "The building has several good placements but element clashes in some zones. The metal strips and remedies below can lift the score above 85.",
                "ভবনটিতে কয়েকটি গুরুত্বপূর্ণ শুভ সংযোগ থাকলেও কিছু জোনে উপাদানগত সংঘাত রয়েছে। উল্লেখিত অহিংস মেটাল স্ট্রিপ ও প্রতিকার সামগ্রী ব্যবহার করলে স্কোর ৮৫+ এ উন্নীত হবে।",
                "भवन में कई शुभ व्यवस्थाएँ हैं पर कुछ ज़ोन में तत्वों का टकराव है। नीचे दी धातु पट्टियाँ और उपाय स्कोर 85 से ऊपर ले जा सकते हैं।",
            ),
            lang,
        )
    else:
        grade = _p(
            (
                "C (serious Vastu defects, remedies needed now)",
                "C (মারাত্মক বাস্তু দোষ যুক্ত - তাৎক্ষণিক অহিংস প্রতিকার আবশ্যক)",
                "C (गंभीर वास्तु दोष, तुरंत उपाय आवश्यक)",
            ),
            lang,
        )
        summary = _p(
            (
                "Major energy zones (such as the North-East, South-East or South-West) have serious element clashes. Apply the remedies below without demolition as soon as possible.",
                "ভবনটিতে প্রধান শক্তি জোনে (যেমন ঈশান, অগ্নি বা নৈঋতে) উপাদানগত চরম সংঘাত বা দোষ রয়েছে। কোনো ভাঙচুর ছাড়াই অবিলম্বে নির্দেশিত পিরামিড, মেটাল স্ট্রিপ ও প্রতিকার ব্যবস্থা সম্পন্ন করুন।",
                "प्रमुख ऊर्जा ज़ोन (जैसे ईशान, अग्नि या नैऋत्य) में तत्वों का गंभीर टकराव है। बिना तोड़फोड़ के नीचे दिए उपाय जल्द करें।",
            ),
            lang,
        )

    verdict = _p(
        {
            "positive": (
                f"Auspicious entrance ({door_name}).",
                f"শুভ প্রবেশদ্বার ({door_name})।",
                f"शुभ प्रवेश द्वार ({door_name})।",
            ),
            "neutral": (
                f"Neutral entrance ({door_name}): neither a fault nor a special gain.",
                f"মধ্যম প্রবেশদ্বার ({door_name}): দোষ নেই, বিশেষ লাভও নেই।",
                f"मध्यम प्रवेश द्वार ({door_name}): न दोष, न विशेष लाभ।",
            ),
            "negative": (
                f"Unfavourable entrance ({door_name}). A remedy is needed.",
                f"প্রতিকূল প্রবেশদ্বার ({door_name})। প্রতিকার প্রয়োজন।",
                f"प्रतिकूल प्रवेश द्वार ({door_name})। उपाय आवश्यक है।",
            ),
        }[door],
        lang,
    )

    # Element balance from the zones that were scored.
    counts = {"Water": 0, "Air/Wood": 0, "Fire": 0, "Earth": 0, "Space/Metal": 0}
    for ev in evaluations:
        elem = ve.ZONE_METADATA.get(ev.placed_zone, {}).get("element", "")
        if "Water" in elem:
            counts["Water"] += ev.score
        elif "Air" in elem or "Wood" in elem:
            counts["Air/Wood"] += ev.score
        elif "Fire" in elem:
            counts["Fire"] += ev.score
        elif "Earth" in elem:
            counts["Earth"] += ev.score
        elif elem:
            counts["Space/Metal"] += ev.score
    tot = max(sum(counts.values()), 1)
    elemental_balance = {k: int(v / tot * 100) for k, v in counts.items()}

    # Remedies that answer the faults found: catalog items mapped to each faulty
    # space, then tips that correct the faulty zones. Nothing when all is well.
    key: list[VastuRemedyItem] = []
    seen: set[str] = set()
    by_id = {r["id"]: r for r in ve.VASTU_REMEDIES_CATALOG}
    for cat_id, _z in faulty:
        for rid in ve.REMEDIES_FOR_SPACE.get(cat_id, []):
            if f"c{rid}" not in seen and rid in by_id:
                seen.add(f"c{rid}")
                key.append(_catalog_item(by_id[rid], lang))
    for _cat_id, z in faulty:
        n = 0
        for i, t in enumerate(TIPS):
            if t[4] == "correct" and z in t[3].split(",") and t[0] not in seen:
                seen.add(t[0])
                key.append(_tip_item(i, t, lang))
                n += 1
                if n == 2:
                    break
    for c in cuts:
        cz = c.strip().upper()
        for i, t in enumerate(TIPS):
            if cz in t[3].split(",") and t[4] == "place" and t[0] not in seen:
                seen.add(t[0])
                key.append(_tip_item(i, t, lang))
                break
    key = key[:10]

    notes: list[str] = []
    deg_dir = _main_dir_of_degree(main_entrance_degree)
    if deg_dir == "SE":
        notes.append(
            _p(
                (
                    "A South-East entrance brings good income but high expenses too; if this corner is disturbed, needless expenses and court cases follow.",
                    "দক্ষিণ-পূর্বে প্রবেশদ্বার থাকলে আয় ভালো হয় কিন্তু খরচও বেশি; এই কোণ বিঘ্নিত হলে অপ্রয়োজনীয় খরচ ও মামলা হয়।",
                    "दक्षिण-पूर्व प्रवेश द्वार से आय अच्छी होती है पर खर्च भी अधिक; यह कोना बिगड़ा हो तो अनावश्यक खर्च और मुकदमे होते हैं।",
                ),
                lang,
            )
        )
    if deg_dir == "NW":
        notes.append(
            _p(
                (
                    "A North-West entrance makes inflow and outflow equal. It is very good for people who tour or travel abroad but can be bad for married life.",
                    "উত্তর-পশ্চিমে প্রবেশদ্বার থাকলে আয় ও ব্যয় সমান হয়। ভ্রমণ বা বিদেশযাত্রার মানুষের জন্য খুব ভালো, তবে দাম্পত্য জীবনের জন্য খারাপ হতে পারে।",
                    "उत्तर-पश्चिम प्रवेश द्वार से आय और व्यय बराबर होते हैं। यात्रा या विदेश जाने वालों के लिए अच्छा, पर दांपत्य जीवन के लिए खराब हो सकता है।",
                ),
                lang,
            )
        )
    if ptype != "residential":
        if deg_dir == "W":
            notes.append(
                _p(
                    (
                        "A commercial premises with a West-facing door sees good sales.",
                        "পশ্চিমমুখী দরজাযুক্ত বাণিজ্যিক স্থানে বিক্রি ভালো হয়।",
                        "पश्चिममुखी द्वार वाले व्यावसायिक स्थान में बिक्री अच्छी होती है।",
                    ),
                    lang,
                )
            )
        notes.append(
            _p(
                (
                    "Offices: East for conference rooms, North for accounts and cash, South-East for reception, North-West and West for sales and dispatch, South-West for the owner and lockers. Lockers should not be in the North-West.",
                    "অফিস: কনফারেন্স রুম পূর্বে, হিসাব ও ক্যাশ উত্তরে, রিসেপশন দক্ষিণ-পূর্বে, সেলস ও ডিসপ্যাচ উত্তর-পশ্চিম ও পশ্চিমে, মালিক ও লকার দক্ষিণ-পশ্চিমে। লকার উত্তর-পশ্চিমে রাখবেন না।",
                    "ऑफ़िस: कॉन्फ़्रेंस रूम पूर्व में, हिसाब और कैश उत्तर में, रिसेप्शन दक्षिण-पूर्व में, सेल्स और डिस्पैच उत्तर-पश्चिम व पश्चिम में, मालिक और लॉकर दक्षिण-पश्चिम में। लॉकर उत्तर-पश्चिम में न रखें।",
                ),
                lang,
            )
        )
        notes.append(
            _p(
                (
                    "Do not keep inverters or generators in the North, North-East or East.",
                    "উত্তর, উত্তর-পূর্ব বা পূর্বে ইনভার্টার বা জেনারেটর রাখবেন না।",
                    "उत्तर, उत्तर-पूर्व या पूर्व में इन्वर्टर या जनरेटर न रखें।",
                ),
                lang,
            )
        )
    if ptype == "industrial":
        notes.append(
            _p(
                (
                    "Factories: cutting plant and store room in the South, factory kitchen and canteen in the South-East, unsold goods in the North-West.",
                    "কারখানা: কাটিং প্ল্যান্ট ও স্টোর রুম দক্ষিণে, কারখানার রান্নাঘর ও ক্যান্টিন দক্ষিণ-পূর্বে, অবিক্রীত মাল উত্তর-পশ্চিমে।",
                    "कारखाना: कटिंग प्लांट और स्टोर रूम दक्षिण में, कारखाने की रसोई और कैंटीन दक्षिण-पूर्व में, बिना बिका माल उत्तर-पश्चिम में।",
                ),
                lang,
            )
        )

    plan_score, plan_grade, plan_items, cut_effects = plan_report(
        entrance_bn, main_entrance_degree, clean, cuts, centre_open, lang
    )
    for eff in cut_effects:
        warnings.append(eff)

    from app.services.astrology import vastu_mandala as vm

    ext_effects, goal_findings = vm.evaluate_extensions_and_goal(
        extensions=extensions,
        placements=clean,
        entrance_auspicious=door != "negative",
        cuts=cuts,
        focus_goal=focus_goal,
        lang=lang,
    )
    color_warnings, plot_verdict = vm.evaluate_zone_colors_and_plot(
        zone_colors=zone_colors,
        plot_shape=plot_shape,
        plot_slope=plot_slope,
        lang=lang,
    )

    return VastuAuditResponse(
        overall_score=final,
        grade=grade,
        summary_bn=summary,
        main_entrance_pada=entrance,
        entrance_verdict=verdict,
        evaluations=evaluations,
        elemental_balance=elemental_balance,
        key_remedies=key,
        warnings_critical=warnings,
        property_type=ptype,
        property_notes=notes,
        plan_score=plan_score,
        plan_score_grade=plan_grade,
        plan_score_items=plan_items,
        cut_effects=cut_effects,
        extension_effects=ext_effects,
        goal_findings=goal_findings,
        color_warnings=color_warnings,
        plot_verdict=plot_verdict,
        language=lang,
    )


def rating_label(rating: str, lang: str) -> str:
    return _p(RATING_LABEL.get(rating, (rating, rating, rating)), lang)
