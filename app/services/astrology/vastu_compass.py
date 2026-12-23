"""The live Vastu compass: what each room or object does in each of the 16 zones.

One source for the Web and App compass. Every verdict and sentence comes from the client's
own Vastu resources, through one of four routes:

    zone_table      the client's "Room Zones Effect" tables (vastu_zone_effects)
    room_rule       the client room rules used by the property audit (ROOM_EVALUATION_RULES)
    entrance_padas  the 32 entrance padas (PADA_DEFINITIONS)
    zone_meaning    no placement rule in the client's books; best/avoid follow the general
                    compass convention and each zone shows the client's meaning of that zone

`source` is returned with every category so the screens can say which it is.
"""

from __future__ import annotations

from typing import Any, Literal

from app.services.astrology.vastu_engine import (
    PADA_DEFINITIONS,
    ROOM_EVALUATION_RULES,
    ZONE_METADATA,
)
from app.services.astrology.vastu_entrance_padas import ENTRANCE_PADAS
from app.services.astrology.vastu_i18n import tr
from app.services.astrology.vastu_zone_effects import ZONE_EFFECTS

Lang = Literal["en", "bn", "hi"]
Verdict = Literal["best", "good", "neutral", "avoid"]

ZONES_16: tuple[str, ...] = (
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
)  # fmt: skip

_LANG_INDEX = {"en": 1, "bn": 2, "hi": 3}

# slug, (en, bn, hi), group, icon, route, key, (best, avoid) used only by zone_meaning
_CATALOG: tuple[tuple[str, tuple[str, str, str], str, str, str, str | None, tuple[tuple[str, ...], tuple[str, ...]]], ...] = (
    ("main-entrance", ("Main Entrance", "মূল প্রবেশদ্বার", "मुख्य द्वार"), "architecture", "🚪", "entrance_padas", None, ((), ())),
    ("bedroom", ("Master Bedroom", "মাস্টার বেডরুম", "मास्टर बेडरूम"), "architecture", "🛏️", "zone_table", "bedroom", ((), ())),
    ("kitchen", ("Kitchen / Stove", "রান্নাঘর / গ্যাসের চুলা", "रसोई घर / गैस चूल्हा"), "architecture", "🍳", "zone_table", "kitchen", ((), ())),
    ("toilet", ("Toilet / Bathroom", "টয়লেট / বাথরুম", "शौचालय / बाथरूम"), "architecture", "🚽", "zone_table", "toilet", ((), ())),
    ("temple", ("Puja Room / Temple", "ঠাকুরঘর / মন্দির", "पूजा घर / मंदिर"), "architecture", "🛕", "zone_table", "temple", ((), ())),
    ("safe-locker", ("Safe / Cash Locker", "সিন্দুক / ক্যাশ লকার", "तिजोरी / कैश लॉकर"), "objects", "💰", "room_rule", "locker", ((), ())),
    ("borewell", ("Borewell / Underground Tank", "বোরওয়েল / ভূগর্ভস্থ ট্যাঙ্ক", "बोरवेल / भूमिगत टंकी"), "architecture", "💧", "zone_table", "borewell", ((), ())),
    ("water-tank", ("Overhead Water Tank", "ছাদের জলের ট্যাঙ্ক", "छत की पानी की टंकी"), "architecture", "🛢️", "zone_table", "water-tank", ((), ())),
    ("study-room", ("Study Room / Desk", "পড়ার ঘর / টেবিল", "अध्ययन कक्ष / मेज़"), "architecture", "📚", "zone_table", "study-room", ((), ())),
    ("living-room", ("Living Room / Family Lounge", "বসার ঘর / ফ্যামিলি লাউঞ্জ", "बैठक / फ़ैमिली लाउंज"), "architecture", "🛋️", "zone_table", "living-room", ((), ())),
    ("dining-hall", ("Dining Hall", "খাওয়ার ঘর", "भोजन कक्ष"), "architecture", "🍽️", "zone_table", "dining-hall", ((), ())),
    ("kids-room", ("Kids Room", "শিশুদের ঘর", "बच्चों का कमरा"), "architecture", "🧸", "zone_meaning", None, (("W", "NW", "E", "NE"), ("SW", "SE", "SSW"))),
    ("store-room", ("Store Room", "স্টোর রুম / ভাঁড়ার ঘর", "स्टोर रूम / भंडार"), "architecture", "📦", "zone_table", "store-room", ((), ())),
    ("staircase", ("Staircase", "সিঁড়ি", "सीढ़ी"), "architecture", "🪜", "zone_table", "staircase", ((), ())),
    ("dustbin", ("Dustbin", "ডাস্টবিন", "कूड़ादान"), "objects", "🗑️", "zone_table", "dustbin", ((), ())),
    ("washing-area", ("Washing Machine / Laundry", "ওয়াশিং মেশিন / কাপড় কাচার জায়গা", "वॉशिंग मशीन / कपड़े धोने की जगह"), "objects", "🧺", "zone_table", "washing-area", ((), ())),
    ("septic-tank", ("Septic Tank", "সেপটিক ট্যাঙ্ক", "सेप्टिक टैंक"), "architecture", "🕳️", "zone_table", "septic-tank", ((), ())),
    ("inverter", ("Inverter / Battery", "ইনভার্টার / ব্যাটারি", "इन्वर्टर / बैटरी"), "objects", "🔋", "zone_table", "inverter", ((), ())),
    ("heater", ("Heater / Geyser", "হিটার / গিজার", "हीटर / गीज़र"), "objects", "🔥", "zone_table", "heater", ((), ())),
    ("ac", ("Air Conditioner", "এয়ার কন্ডিশনার", "एयर कंडीशनर"), "objects", "❄️", "zone_table", "ac", ((), ())),
    ("refrigerator-freezer", ("Refrigerator / Fridge", "ফ্রিজ / রেফ্রিজারেটর", "फ्रिज / रेफ्रिजरेटर"), "objects", "🧊", "zone_meaning", None, (("SE", "W", "NW", "S", "WSW"), ("NE", "SW"))),
    ("television-music-system", ("Television / Music System", "টেলিভিশন / মিউজিক সিস্টেম", "टेलीविज़न / म्यूज़िक सिस्टम"), "objects", "📺", "zone_table", "television-music-system", ((), ())),
    ("office-room", ("Home Office / Workstation", "হোম অফিস / কাজের জায়গা", "होम ऑफ़िस / कार्यस्थल"), "architecture", "💼", "room_rule", "owner_cabin", ((), ())),
    ("wardrobe", ("Wardrobe / Clothes Almirah", "আলমারি / পোশাকের আলমারি", "अलमारी / कपड़ों की अलमारी"), "objects", "🚪", "zone_meaning", None, (("SW", "S", "W"), ("NE", "ENE", "N"))),
    ("dressing-table", ("Dressing Table / Mirror", "ড্রেসিং টেবিল / আয়না", "ड्रेसिंग टेबल / दर्पण"), "objects", "🪞", "room_rule", "mirror", ((), ())),
    ("guest-room", ("Guest Room", "অতিথি কক্ষ", "अतिथि कक्ष"), "architecture", "🛏️", "zone_table", "guest-room", ((), ())),
    ("sofa", ("Living Room Sofa", "বসার ঘরের সোফা", "बैठक का सोफ़ा"), "objects", "🛋️", "zone_table", "living-room", ((), ())),
    ("shoe-rack", ("Shoe Rack", "জুতোর র‍্যাক", "जूतों का रैक"), "objects", "👞", "room_rule", "shoe_rack", ((), ())),
    ("balcony", ("Balcony / Open Area", "বারান্দা / খোলা জায়গা", "बालकनी / खुली जगह"), "architecture", "🌿", "zone_table", "balcony", ((), ())),
    ("bar", ("Bar", "বার", "बार"), "objects", "🍷", "zone_table", "bar", ((), ())),
    ("elders-parents-room", ("Elders / Parents Room", "বয়স্ক / বাবা-মায়ের ঘর", "बुज़ुर्गों / माता-पिता का कमरा"), "architecture", "👴", "zone_table", "bedroom", ((), ())),
    ("childrens-room", ("Children's Bedroom", "সন্তানদের শোবার ঘর", "बच्चों का शयनकक्ष"), "architecture", "🛌", "zone_meaning", None, (("W", "NW", "E"), ("SW", "SE", "SSW"))),
    ("gym", ("Fitness / Gym Equipment", "ফিটনেস / জিমের সরঞ্জাম", "फ़िटनेस / जिम उपकरण"), "objects", "🏋️", "zone_meaning", None, (("S", "SE", "W"), ("NE", "N"))),
    ("lift-engineering", ("Elevator / Lift Shaft", "লিফট / লিফটের শ্যাফট", "लिफ़्ट / लिफ़्ट शाफ़्ट"), "architecture", "🛗", "zone_meaning", None, (("S", "SW", "W"), ("NE", "N"))),
    ("musical-instrument", ("Musical Instruments", "বাদ্যযন্ত্র", "वाद्य यंत्र"), "objects", "🎸", "zone_table", "musical-instrument", ((), ())),
    ("staff-servants", ("Staff / Servant Room", "কর্মচারী / পরিচারকের ঘর", "कर्मचारी / सेवक कक्ष"), "architecture", "🧹", "zone_table", "staff-servants", ((), ())),
    ("dining-table", ("Dining Table", "খাবার টেবিল", "भोजन की मेज़"), "objects", "🍽️", "zone_table", "dining-hall", ((), ())),
    ("drawing-room", ("Drawing Room", "ড্রয়িং রুম", "ड्राइंग रूम"), "architecture", "🪑", "zone_table", "drawing-room", ((), ())),
)  # fmt: skip

CATEGORY_SLUGS: tuple[str, ...] = tuple(c[0] for c in _CATALOG)
_BY_SLUG = {c[0]: c for c in _CATALOG}

_ZONE_NAME = {
    "N": ("North", "উত্তর", "उत्तर"),
    "NNE": ("North-North-East", "উত্তর-উত্তরপূর্ব", "उत्तर-उत्तरपूर्व"),
    "NE": ("North-East", "উত্তরপূর্ব", "उत्तरपूर्व"),
    "ENE": ("East-North-East", "পূর্ব-উত্তরপূর্ব", "पूर्व-उत्तरपूर्व"),
    "E": ("East", "পূর্ব", "पूर्व"),
    "ESE": ("East-South-East", "পূর্ব-দক্ষিণপূর্ব", "पूर्व-दक्षिणपूर्व"),
    "SE": ("South-East", "দক্ষিণপূর্ব", "दक्षिणपूर्व"),
    "SSE": ("South-South-East", "দক্ষিণ-দক্ষিণপূর্ব", "दक्षिण-दक्षिणपूर्व"),
    "S": ("South", "দক্ষিণ", "दक्षिण"),
    "SSW": ("South-South-West", "দক্ষিণ-দক্ষিণপশ্চিম", "दक्षिण-दक्षिणपश्चिम"),
    "SW": ("South-West", "দক্ষিণপশ্চিম", "दक्षिणपश्चिम"),
    "WSW": ("West-South-West", "পশ্চিম-দক্ষিণপশ্চিম", "पश्चिम-दक्षिणपश्चिम"),
    "W": ("West", "পশ্চিম", "पश्चिम"),
    "WNW": ("West-North-West", "পশ্চিম-উত্তরপশ্চিম", "पश्चिम-उत्तरपश्चिम"),
    "NW": ("North-West", "উত্তরপশ্চিম", "उत्तरपश्चिम"),
    "NNW": ("North-North-West", "উত্তর-উত্তরপশ্চিম", "उत्तर-उत्तरपश्चिम"),
}

# Fixed lines the screens show alongside a verdict.
_TEXT: dict[str, tuple[str, str, str]] = {
    "zone_meaning_lead": (
        "The client's Vastu books give no specific rule for this item here. This zone governs: ",
        "ক্লায়েন্টের বাস্তু গ্রন্থে এখানে এই জিনিসের নির্দিষ্ট নিয়ম নেই। এই জোনের বিষয়: ",
        "क्लाइंट की वास्तु पुस्तकों में यहाँ इस वस्तु का विशेष नियम नहीं है। इस ज़ोन का विषय: ",
    ),
    "no_rule_here": (
        "No specific rule for this zone. The zone governs: ",
        "এই জোনের জন্য নির্দিষ্ট নিয়ম নেই। জোনের বিষয়: ",
        "इस ज़ोन के लिए विशेष नियम नहीं। ज़ोन का विषय: ",
    ),
    "move_to": (
        "If it sits in a zone to avoid, move it to: ",
        "বর্জনীয় জোনে থাকলে সরিয়ে নিন: ",
        "वर्जित ज़ोन में हो तो यहाँ ले जाएँ: ",
    ),
    "entrance_centre": (
        "A door at the centre of this zone falls in pada ",
        "এই জোনের মাঝখানে দরজা হলে তা পড়ে পদ ",
        "इस ज़ोन के बीच में द्वार हो तो वह पड़ता है पद ",
    ),
    "entrance_edges": (
        "Towards the edges it touches ",
        "দুই প্রান্তের দিকে পড়ে ",
        "दोनों किनारों की ओर पड़ता है ",
    ),
}


def _t(key: str, lang: Lang) -> str:
    return _TEXT[key][_LANG_INDEX[lang] - 1]


def _verdict_from_score(score: int | None) -> Verdict:
    if score is None:
        return "neutral"
    if score >= 85:
        return "best"
    if score >= 60:
        return "good"
    if score >= 35:
        return "neutral"
    return "avoid"


def _zone_meaning(zone: str, lang: Lang) -> str:
    return tr(ZONE_METADATA[zone]["life_aspect"], lang)


def _pada_zone_pairs() -> dict[str, tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]:
    """The entrance padas a zone touches: (centre, left edge, right edge).

    Padas are 11.25 degrees wide and one sits on every zone centre (N5 on 0 degrees), so a
    22.5-degree zone holds its centre pada whole and half of each neighbour.
    """
    by_centre = {round(float(p["center"]) % 360, 2): p for p in PADA_DEFINITIONS}
    out: dict[str, tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = {}
    for i, zone in enumerate(ZONES_16):
        c = i * 22.5
        out[zone] = (
            by_centre[round(c % 360, 2)],
            by_centre[round((c - 11.25) % 360, 2)],
            by_centre[round((c + 11.25) % 360, 2)],
        )
    return out


_PADA_PAIRS = _pada_zone_pairs()


def _zones_for(slug: str, lang: Lang) -> dict[str, dict[str, str]]:
    _, _, _, _, route, key, (best_rule, avoid_rule) = _BY_SLUG[slug]
    out: dict[str, dict[str, str]] = {}
    for zone in ZONES_16:
        if route == "zone_table":
            cell = ZONE_EFFECTS[key][zone]  # type: ignore[index]
            out[zone] = {"verdict": cell[0], "text": cell[_LANG_INDEX[lang]]}
        elif route == "room_rule":
            rule = ROOM_EVALUATION_RULES[key]  # type: ignore[index]
            score = rule["scores"].get(zone)
            impact = rule.get("impacts", {}).get(zone)
            remedy = rule.get("remedies", {}).get(zone)
            text = (
                tr(impact, lang) if impact else _t("no_rule_here", lang) + _zone_meaning(zone, lang)
            )
            if remedy:
                text = f"{text} {tr(remedy, lang)}"
            out[zone] = {"verdict": _verdict_from_score(score), "text": text}
        elif route == "entrance_padas":
            centre, left, right = _PADA_PAIRS[zone]
            rating = {
                pid: ENTRANCE_PADAS[pid][0]
                for pid in (centre["pada_id"], left["pada_id"], right["pada_id"])
            }
            edges_good = sum(rating[p["pada_id"]] == "positive" for p in (left, right))
            if rating[centre["pada_id"]] == "positive":
                verdict: Verdict = "best" if edges_good == 2 else "good"
            elif rating[centre["pada_id"]] == "neutral":
                verdict = "neutral"
            else:
                verdict = "avoid" if edges_good == 0 else "neutral"
            li = _LANG_INDEX[lang] - 1
            eff = {p["pada_id"]: ENTRANCE_PADAS[p["pada_id"]][2][li] for p in (centre, left, right)}
            text = (
                f"{_t('entrance_centre', lang)}{centre['pada_id']}: {eff[centre['pada_id']]} "
                f"{_t('entrance_edges', lang)}{left['pada_id']}: {eff[left['pada_id']]} "
                f"{right['pada_id']}: {eff[right['pada_id']]}"
            )
            out[zone] = {"verdict": verdict, "text": text}
        else:  # zone_meaning
            verdict = "best" if zone in best_rule else "avoid" if zone in avoid_rule else "neutral"
            out[zone] = {
                "verdict": verdict,
                "text": _t("zone_meaning_lead", lang) + _zone_meaning(zone, lang),
            }
    return out


def _summary(slug: str, zones: dict[str, dict[str, str]], lang: Lang) -> dict[str, Any]:
    slug_, names, group, icon, route, _, _ = _BY_SLUG[slug]
    best = [z for z in ZONES_16 if zones[z]["verdict"] == "best"]
    good = [z for z in ZONES_16 if zones[z]["verdict"] == "good"]
    avoid = [z for z in ZONES_16 if zones[z]["verdict"] == "avoid"]
    if not best:  # a table with no single ideal zone: its good zones are the recommendation
        best, good = good, []
    best_names = ", ".join(_ZONE_NAME[z][_LANG_INDEX[lang] - 1] for z in best)
    return {
        "slug": slug_,
        "name": names[_LANG_INDEX[lang] - 1],
        "name_en": names[0],
        "name_bn": names[1],
        "name_hi": names[2],
        "category_group": group,
        "icon": icon,
        "source": route,
        "best_directions": best,
        "good_directions": good,
        "avoid_directions": avoid,
        "benefit": zones[best[0]]["text"] if best else "",
        "remedy": _t("move_to", lang) + best_names if best and avoid else "",
    }


def list_categories(lang: Lang = "en") -> list[dict[str, Any]]:
    """Every compass category with its best, good and avoid zones (no per-zone text)."""
    return [_summary(slug, _zones_for(slug, lang), lang) for slug in CATEGORY_SLUGS]


def category_analysis(slug: str, lang: Lang = "en") -> dict[str, Any] | None:
    """One category with the verdict and reading for all 16 zones."""
    if slug not in _BY_SLUG:
        return None
    zones = _zones_for(slug, lang)
    data = _summary(slug, zones, lang)
    data["zones"] = [
        {"zone": z, "zone_name": _ZONE_NAME[z][_LANG_INDEX[lang] - 1], **zones[z]} for z in ZONES_16
    ]
    return data
