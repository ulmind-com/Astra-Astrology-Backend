"""Lal Kitab birth chart (Teva) and annual chart (Varshphal).

The positions come from NASA JPL ephemeris exactly as the Kundli computes them
(same ayanamsa, same true node), so the Lal Kitab chart always agrees with the
D1 chart the user already sees. Everything after that is a lookup in the
cited tables of lal_kitab_rules.py; no rule is written into the code itself.

The analysis functions take a plain {planet: house} mapping, so the same code
reads the birth chart and the annual chart, and tests can feed it any chart.
"""

from __future__ import annotations

import calendar
import copy
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from itertools import combinations
from typing import Any

from app.services.astrology import lal_kitab_rules as R
from app.services.astrology.calculator import _require_swisseph, _resolve_birth_instant, swe
from app.services.astrology.house_utils import sidereal_houses
from app.services.astrology.lal_kitab_data import get_combination

LANGS = ("en", "bn", "hi")

SIGN_NAMES: tuple[dict[str, str], ...] = (
    {"en": "Aries", "bn": "মেষ", "hi": "मेष"},
    {"en": "Taurus", "bn": "বৃষ", "hi": "वृषभ"},
    {"en": "Gemini", "bn": "মিথুন", "hi": "मिथुन"},
    {"en": "Cancer", "bn": "কর্কট", "hi": "कर्क"},
    {"en": "Leo", "bn": "সিংহ", "hi": "सिंह"},
    {"en": "Virgo", "bn": "কন্যা", "hi": "कन्या"},
    {"en": "Libra", "bn": "তুলা", "hi": "तुला"},
    {"en": "Scorpio", "bn": "বৃশ্চিক", "hi": "वृश्चिक"},
    {"en": "Sagittarius", "bn": "ধনু", "hi": "धनु"},
    {"en": "Capricorn", "bn": "মকর", "hi": "मकर"},
    {"en": "Aquarius", "bn": "কুম্ভ", "hi": "कुम्भ"},
    {"en": "Pisces", "bn": "মীন", "hi": "मीन"},
)

AYANAMSA_MODES: dict[str, tuple[str, str]] = {
    "lahiri": ("SIDM_LAHIRI", "Lahiri"),
    "krishnamurti": ("SIDM_KRISHNAMURTI", "Krishnamurti"),
    "bv_raman": ("SIDM_RAMAN", "B.V. Raman"),
    "yukteshwar": ("SIDM_YUKTESHWAR", "Yukteshwar"),
    "suryasiddhanta": ("SIDM_SURYASIDDHANTA", "Surya Siddhanta"),
    "true_pushya": ("SIDM_TRUE_PUSHYA", "True Pushya"),
}

# Words shown to the user, kept apart from the rules.
TEXT: dict[str, dict[str, str]] = {
    "own_house": {
        "en": "In its own (pakka) house, so always awake (p.116).",
        "bn": "নিজের পাকা ঘরে আছে, তাই সবসময় জাগ্রত (পৃ. ১১৬)।",
        "hi": "अपने पक्के घर में है, इसलिए सदा जागृत (पृ. 116)।",
    },
    "aspects_blank": {
        "en": "The house it aspects ({houses}) is empty, so it sleeps (p.116).",
        "bn": "এর দৃষ্টি যে ঘরে পড়ে ({houses}) সেটি খালি, তাই গ্রহটি সুপ্ত (পৃ. ১১৬)।",
        "hi": "जिस घर पर इसकी दृष्टि है ({houses}) वह खाली है, इसलिए यह सोया है (पृ. 116)।",
    },
    "prior_side_blank": {
        "en": "Houses 1-6 are all empty, so the planets of 7-12 sleep (p.116).",
        "bn": "১-৬ নম্বর ঘর সব খালি, তাই ৭-১২ ঘরের গ্রহ সুপ্ত (পৃ. ১১৬)।",
        "hi": "घर 1-6 सब खाली हैं, इसलिए 7-12 के ग्रह सोए हैं (पृ. 116)।",
    },
    "latter_side_blank": {
        "en": "Houses 7-12 are all empty, so the planets of 1-6 sleep (p.116).",
        "bn": "৭-১২ নম্বর ঘর সব খালি, তাই ১-৬ ঘরের গ্রহ সুপ্ত (পৃ. ১১৬)।",
        "hi": "घर 7-12 सब खाली हैं, इसलिए 1-6 के ग्रह सोए हैं (पृ. 116)।",
    },
    "blank_house": {
        "en": "House {blank} is empty, which puts the planets of house {house} to sleep ({page}).",
        "bn": "{blank} নম্বর ঘর খালি, তাই {house} নম্বর ঘরের গ্রহ সুপ্ত ({page})।",
        "hi": "घर {blank} खाली है, इसलिए घर {house} के ग्रह सोए हैं ({page})।",
    },
    "exalted": {"en": "Exalted", "bn": "উচ্চ", "hi": "उच्च"},
    "debilitated": {"en": "Debilitated", "bn": "নীচ", "hi": "नीच"},
    "friend": {"en": "friend", "bn": "মিত্র", "hi": "मित्र"},
    "enemy": {"en": "enemy", "bn": "শত্রু", "hi": "शत्रु"},
    "even": {"en": "even", "bn": "সম", "hi": "सम"},
    "blind": {"en": "Blind chart (Andha Teva)", "bn": "অন্ধ টেবা", "hi": "अंधा टेवा"},
    "half_blind": {
        "en": "Half-blind chart (Ratandha Teva)",
        "bn": "অর্ধ-অন্ধ (রাতকানা) টেবা",
        "hi": "रतौंधा (अर्ध-अंधा) टेवा",
    },
    "adult": {"en": "Adult chart (Balig Teva)", "bn": "সাবালক টেবা", "hi": "बालिग टेवा"},
    "adolescent": {"en": "Minor chart (Nabalig Teva)", "bn": "নাবালক টেবা", "hi": "नाबालिग टेवा"},
    "religious": {"en": "Religious chart (Dharmi Teva)", "bn": "ধর্মী টেবা", "hi": "धर्मी टेवा"},
    "blind_reason_enemies": {
        "en": "{a} and {b} are enemies and sit together in house 10 (p.208).",
        "bn": "{a} ও {b} পরস্পর শত্রু এবং একসঙ্গে ১০ নম্বর ঘরে (পৃ. ২০৮)।",
        "hi": "{a} और {b} शत्रु हैं और साथ में घर 10 में हैं (पृ. 208)।",
    },
    "blind_reason_debilitated": {
        "en": "{a} is debilitated in house 10, which spoils the 10th (p.80 §27).",
        "bn": "{a} ১০ নম্বর ঘরে নীচ, তাই দশম ঘর দূষিত (পৃ. ৮০ §২৭)।",
        "hi": "{a} घर 10 में नीच है, जिससे दशम घर दूषित है (पृ. 80 §27)।",
    },
    "half_blind_reason": {
        "en": "Sun in house 4 and Saturn in house 7 (p.80 §28, p.208).",
        "bn": "সূর্য ৪ নম্বরে আর শনি ৭ নম্বরে (পৃ. ৮০ §২৮, পৃ. ২০৮)।",
        "hi": "सूर्य घर 4 में और शनि घर 7 में (पृ. 80 §28, पृ. 208)।",
    },
    "adult_reason": {
        "en": "Mercury in house 6 with the Sun in house {h} (p.208).",
        "bn": "বুধ ৬ নম্বরে, সূর্য {h} নম্বরে (পৃ. ২০৮)।",
        "hi": "बुध घर 6 में, सूर्य घर {h} में (पृ. 208)।",
    },
    "adolescent_blank": {
        "en": "Houses 1, 4, 7 and 10 are all empty (p.208).",
        "bn": "১, ৪, ৭ ও ১০ নম্বর ঘর সব খালি (পৃ. ২০৮)।",
        "hi": "घर 1, 4, 7 और 10 सब खाली हैं (पृ. 208)।",
    },
    "adolescent_planets": {
        "en": "Houses 1, 4, 7 and 10 hold only Mercury, Rahu, Ketu or Saturn (p.208).",
        "bn": "১, ৪, ৭ ও ১০ নম্বর ঘরে শুধু বুধ, রাহু, কেতু বা শনি (পৃ. ২০৮)।",
        "hi": "घर 1, 4, 7 और 10 में केवल बुध, राहु, केतु या शनि (पृ. 208)।",
    },
    "religious_nodes": {
        "en": "{a} in house 4 or with the Moon (p.80 §29, p.208).",
        "bn": "{a} ৪ নম্বর ঘরে বা চন্দ্রের সঙ্গে (পৃ. ৮০ §২৯, পৃ. ২০৮)।",
        "hi": "{a} घर 4 में या चन्द्र के साथ (पृ. 80 §29, पृ. 208)।",
    },
    "religious_saturn": {
        "en": "Saturn in house 11 or with Jupiter (p.80 §29, p.208).",
        "bn": "শনি ১১ নম্বর ঘরে বা বৃহস্পতির সঙ্গে (পৃ. ৮০ §২৯, পৃ. ২০৮)।",
        "hi": "शनि घर 11 में या बृहस्पति के साथ (पृ. 80 §29, पृ. 208)।",
    },
    "deceit_natal_10": {
        "en": "In house 10 at birth and back in house 10 this year, so it is the planet of deceit: its result comes two-fold, good or bad (p.154).",
        "bn": "জন্মছকে ১০ নম্বরে ছিল, এ বছরও ১০ নম্বরে, তাই এটি ধোঁকার গ্রহ: ফল দ্বিগুণ হবে, ভালো বা মন্দ (পৃ. ১৫৪)।",
        "hi": "जन्म में घर 10 में था और इस वर्ष फिर घर 10 में, इसलिए यह धोखे का ग्रह है: फल दोगुना, अच्छा या बुरा (पृ. 154)।",
    },
    "doubtful_10": {
        "en": "In house 10 of the annual chart, so its result is doubtful this year and can go either way (p.107).",
        "bn": "বর্ষফলের ১০ নম্বর ঘরে, তাই এ বছর এর ফল সন্দেহজনক, যে-কোনো দিকে যেতে পারে (পৃ. ১০৭)।",
        "hi": "वर्षफल के घर 10 में, इसलिए इस वर्ष इसका फल संदिग्ध है, किसी भी ओर जा सकता है (पृ. 107)।",
    },
    "luck_2": {
        "en": "In house 2 of the annual chart, so it is the planet of luck for the year (p.94).",
        "bn": "বর্ষফলের ২ নম্বর ঘরে, তাই এটি এ বছরের ভাগ্যের গ্রহ (পৃ. ৯৪)।",
        "hi": "वर्षफल के घर 2 में, इसलिए यह इस वर्ष का भाग्य ग्रह है (पृ. 94)।",
    },
    "luck_2_dormant": {
        "en": "In house 2 of the annual chart, but house 7 is empty, so this planet of luck stays asleep (p.94).",
        "bn": "বর্ষফলের ২ নম্বর ঘরে, কিন্তু ৭ নম্বর ঘর খালি, তাই এই ভাগ্যের গ্রহ সুপ্ত থাকবে (পৃ. ৯৪)।",
        "hi": "वर्षफल के घर 2 में, पर घर 7 खाली है, इसलिए यह भाग्य ग्रह सोया रहेगा (पृ. 94)।",
    },
}

CONVENTIONS: dict[str, str] = {
    "en": (
        "Houses are counted from the Ascendant sign as house 1 (whole-sign), and signs play no further "
        "part, as Lal Kitab requires. The annual chart uses the age table of the 1952 Lal Kitab "
        "(Goswami translation, p.755-758): year 1 runs from birth to the first birthday, year N from "
        "birthday N-1 to birthday N. Monthly chart (p.174 rule 5, p.215): month m starts on the same "
        "calendar date m-1 months after the running year's start (clamped to the month's last day if "
        "needed; 29 Feb uses 28 Feb in common years) and ends the day before the next month starts. "
        "Daily chart (p.215-216): every planet shifts by (day - 1) houses from the monthly chart so Mars "
        "moves day houses; the printed example's 'Saturn No.5' contradicts its own +4 shift (Venus 1->5, "
        "Saturn 3->7) and is treated as a misprint of Venus. Top remedies ranking: the affliction weights "
        "used to sort Top 3 remedies (+3 debilitated/debt root, +2 dormant/enemy 100% aspect/takkar/"
        "eclipse/blind, -2 exalted, -1 pakka ghar) are an editorial prioritization rubric, not scripture."
    ),
    "bn": (
        "লগ্নের রাশিকে ১ নম্বর ঘর ধরে ঘর গোনা হয়েছে, এরপর রাশির আর কোনো ভূমিকা নেই, লাল কিতাবের নিয়ম অনুযায়ী। "
        "বর্ষফল ১৯৫২ সালের লাল কিতাবের বয়স-সারণি থেকে (গোস্বামী অনুবাদ, পৃ. ৭৫৫-৭৫৮): ১ম বর্ষ জন্ম থেকে প্রথম "
        "জন্মদিন, N-তম বর্ষ (N-1)-তম জন্মদিন থেকে N-তম জন্মদিন পর্যন্ত। মাসিক কুণ্ডলী (পৃ. ১৭৪ সূত্র ৫, পৃ. ২১৫): "
        "m-তম মাস বর্ষ শুরুর দিন থেকে m-1 মাস পর একই তারিখে শুরু হয় (তারিখ না থাকলে মাসের শেষ দিনে; সাধারণ বছরে "
        "২৯ ফেব্রুয়ারি ২৮ ফেব্রুয়ারি হিসেবে) এবং পরের মাস শুরুর আগের দিন শেষ হয়। দৈনিক কুণ্ডলী (পৃ. ২১৫-২১৬): "
        "মাসিক ঘর থেকে প্রতিটি গ্রহ (দিন-১) ঘর এগোয়; মুদ্রিত উদাহরণের 'শনি নং ৫' মূল +৪ নিয়মের বিরোধী (শুক্র ১→৫, "
        "শনি ৩→৭), তাই সেটিকে শুক্রের মুদ্রণ-ভুল হিসেবে ধরা হয়েছে। শীর্ষ ৩ প্রতিকার বাছাইয়ের ওজন (+৩ নীচ/ঋণের মূল, "
        "+২ সুপ্ত/শত্রু ১০০% দৃষ্টি/টক্কর/গ্রহণ/অন্ধ, -২ উচ্চ, -১ পাকা ঘর) আমাদের নিজস্ব অগ্রাধিকার ক্রম, শাস্ত্রীয় নিয়ম নয়।"
    ),
    "hi": (
        "लग्न राशि को घर 1 मानकर घर गिने गए हैं, इसके बाद राशि की कोई भूमिका नहीं, जैसा लाल किताब कहती है। "
        "वर्षफल 1952 की लाल किताब की आयु-सारणी से है (गोस्वामी अनुवाद, पृ. 755-758): पहला वर्ष जन्म से पहले "
        "जन्मदिन तक, N-वाँ वर्ष (N-1)-वें जन्मदिन से N-वें जन्मदिन तक। मासिक कुंडली (पृ. 174 नियम 5, पृ. 215): "
        "m-वाँ माह वर्ष की आरंभ तिथि के m-1 माह बाद उसी तारीख से शुरू होता है (तिथि न होने पर माह के अंतिम दिन; "
        "साधारण वर्ष में 29 फ़रवरी को 28 फ़रवरी) और अगले माह से एक दिन पहले समाप्त होता है। दैनिक कुंडली (पृ. 215-216): "
        "मासिक कुंडली से हर ग्रह (दिन-1) घर आगे बढ़ता है; मुद्रित उदाहरण में 'शनि नं. 5' स्वयं के +4 नियम के विपरीत है "
        "(शुक्र 1→5, शनि 3→7), अतः इसे शुक्र की मुद्रण-त्रुटि माना गया है। शीर्ष 3 उपाय चुनने के अंक (+3 नीच/ऋण मूल, "
        "+2 सुप्त/शत्रु 100% दृष्टि/टक्कर/ग्रहण/अंध, -2 उच्च, -1 पक्का घर) हमारा प्राथमिकता क्रम हैं, शास्त्र-वचन नहीं।"
    ),
}

MAX_TABLE_AGE = max(R.VARSHPHAL_MATRIX)
LAGNA_WARNING_MINUTES = 15.0
_LAGNA_SEARCH_PROBES_MIN = (10.0, 25.0, 45.0, 75.0, 110.0, 150.0, 195.0, 240.0)


def _t(key: str, lang: str, **kw: Any) -> str:
    return TEXT[key][lang].format(**kw)


def _name(planet: str, lang: str) -> str:
    return R.PLANET_NAMES[planet][lang]


def _shift(house: int, nth: int) -> int:
    """The house nth from `house`, counted inclusively (1st from 4 is 4)."""
    return (house + nth - 2) % 12 + 1


def relation(of: str, to: str) -> str:
    """How `of` regards `to`, from `of`'s own row in the table (p.71)."""
    row = R.RELATIONS[of]
    if to in row["friends"]:
        return "friend"
    if to in row["enemies"]:
        return "enemy"
    return "even"


def _occupants(houses: dict[str, int]) -> dict[int, list[str]]:
    occ: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for planet in R.PLANETS:
        occ[houses[planet]].append(planet)
    return occ


def dignity(planet: str, house: int) -> str | None:
    if house in R.EXALTED_IN[planet]:
        return "exalted"
    if house in R.DEBILITATED_IN[planet]:
        return "debilitated"
    return None


def dormancy(planet: str, houses: dict[str, int]) -> dict[str, Any]:
    """Whether a planet sleeps, and every rule that says so (p.94, p.101-102, p.115-117)."""
    house = houses[planet]
    occ = _occupants(houses)
    if house in R.FIXED_HOUSES[planet]:
        return {"dormant": False, "own_house": True, "reasons": [{"rule": "own_house"}]}

    reasons: list[dict[str, Any]] = []
    if house >= 7 and not any(occ[h] for h in range(1, 7)):
        reasons.append({"rule": "prior_side_blank", "source": "p.116"})
    if house <= 6 and not any(occ[h] for h in range(7, 13)):
        reasons.append({"rule": "latter_side_blank", "source": "p.116"})
    targets = [t for s, t, _ in R.ASPECTS if s == house]
    if targets and not any(occ[t] for t in targets):
        reasons.append({"rule": "aspects_blank", "houses": targets, "source": "p.116"})
    for blank, dormant_house, page in R.BLANK_HOUSE_MAKES_DORMANT:
        if dormant_house == house and not occ[blank]:
            reasons.append({"rule": "blank_house", "blank": blank, "house": house, "source": page})
    return {"dormant": bool(reasons), "own_house": False, "reasons": reasons}


_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _digits(value: Any, lang: str) -> str:
    """Bengali text carries Bengali numbers; the Hindi and English texts use 0-9."""
    return str(value).translate(_BN_DIGITS) if lang == "bn" else str(value)


def _pages(source: str, lang: str) -> str:
    """"p.135, p.136" as the reader's language writes it."""
    mark = {"bn": "পৃ. ", "hi": "पृ. "}.get(lang)
    return _digits(source.replace("p.", mark), lang) if mark else source


def _reason_text(reason: dict[str, Any], lang: str) -> str:
    rule = reason["rule"]
    if rule == "aspects_blank":
        return _t(rule, lang, houses=", ".join(_digits(h, lang) for h in reason["houses"]))
    if rule == "blank_house":
        return _t(rule, lang, blank=_digits(reason["blank"], lang), house=_digits(reason["house"], lang), page=_pages(reason["source"], lang))
    return _t(rule, lang)


def _aspects_received(houses: dict[str, int]) -> set[int]:
    occ = _occupants(houses)
    return {t for s, t, _ in R.ASPECTS if occ[s]}


def house_table(houses: dict[str, int], lang: str) -> list[dict[str, Any]]:
    """Twelve houses: occupants, and whether a blank house sleeps (p.116)."""
    occ = _occupants(houses)
    aspected = _aspects_received(houses)
    rows = []
    for h in range(1, 13):
        sleeping = not occ[h] and h not in aspected
        awakener = R.HOUSE_AWAKENER[h]
        rows.append(
            {
                "house": h,
                "planets": occ[h],
                "planet_names": [_name(p, lang) for p in occ[h]],
                "blank": not occ[h],
                "sleeping": sleeping,
                "awakened_by": awakener,
                "awakened_by_name": _name(awakener, lang),
                "fixed_planets": [p for p in R.PLANETS if h in R.FIXED_HOUSES[p]],
            }
        )
    return rows


def aspect_table(houses: dict[str, int], lang: str) -> list[dict[str, Any]]:
    """Every aspect whose source house has planets (p.118-121)."""
    occ = _occupants(houses)
    out = []
    for src, dst, strength in R.ASPECTS:
        if not occ[src]:
            continue
        pairs = [
            {
                "from": a,
                "to": b,
                "from_name": _name(a, lang),
                "to_name": _name(b, lang),
                "relation": relation(a, b),
                "relation_name": TEXT[relation(a, b)][lang],
            }
            for a in occ[src]
            for b in occ[dst]
        ]
        out.append(
            {
                "from_house": src,
                "to_house": dst,
                "strength": strength,
                "inverse": src == 8,
                "target_blank": not occ[dst],
                "pairs": pairs,
            }
        )
    return out


def house_relations(houses: dict[str, int], lang: str) -> dict[str, list[dict[str, Any]]]:
    """Mutual assistance, confrontation (takkar), foundation, deception (p.125-127)."""
    occ = _occupants(houses)
    out: dict[str, list[dict[str, Any]]] = {}
    for kind, nth in R.HOUSE_RELATIONS.items():
        items = []
        for h in range(1, 13):
            target = _shift(h, nth)
            if occ[h] and occ[target]:
                items.append(
                    {
                        "from_house": h,
                        "to_house": target,
                        "from_planets": occ[h],
                        "to_planets": occ[target],
                        "from_names": [_name(p, lang) for p in occ[h]],
                        "to_names": [_name(p, lang) for p in occ[target]],
                    }
                )
        out[kind] = items
    return out


def conjunctions(houses: dict[str, int], lang: str) -> list[dict[str, Any]]:
    occ = _occupants(houses)
    blind_pairs = {frozenset(p) for p in R.BLIND_COMBINATIONS}
    out = []
    for h in range(1, 13):
        for a, b in combinations(occ[h], 2):
            pair = frozenset({a, b})
            out.append(
                {
                    "house": h,
                    "planets": [a, b],
                    "names": [_name(a, lang), _name(b, lang)],
                    "relation_ab": relation(a, b),
                    "relation_ba": relation(b, a),
                    "blind_combination": pair in blind_pairs,
                    "eclipse": R.ECLIPSES.get(pair),
                }
            )
    return out


def debts(houses: dict[str, int], lang: str) -> list[dict[str, Any]]:
    """Rin from the birth chart (p.132-137)."""
    out = []
    for d in R.DEBTS:
        triggers = [p for p in d["planets"] if houses[p] in d["houses"]]
        if triggers:
            out.append(
                {
                    "id": d["id"],
                    "name": d["name"][lang],
                    "root_planet": d["root"],
                    "root_planet_name": _name(d["root"], lang),
                    "houses": list(d["houses"]),
                    "triggered_by": [
                        {"planet": p, "name": _name(p, lang), "house": houses[p]} for p in triggers
                    ],
                    "remedy": d["remedy"][lang],
                    "source": _pages(d["source"], lang),
                }
            )
    return out


def chart_kinds(houses: dict[str, int], lang: str) -> list[dict[str, Any]]:
    """Blind, half-blind, adult, minor and religious charts (p.80-81, p.208)."""
    occ = _occupants(houses)
    kinds: list[dict[str, Any]] = []

    reasons = []
    for a, b in combinations(occ[10], 2):
        if relation(a, b) == "enemy" or relation(b, a) == "enemy":
            reasons.append(_t("blind_reason_enemies", lang, a=_name(a, lang), b=_name(b, lang)))
    for p in occ[10]:
        if 10 in R.DEBILITATED_IN[p]:
            reasons.append(_t("blind_reason_debilitated", lang, a=_name(p, lang)))
    if reasons:
        kinds.append({"id": "blind", "name": TEXT["blind"][lang], "reasons": reasons})

    if houses["sun"] == 4 and houses["saturn"] == 7:
        kinds.append(
            {
                "id": "half_blind",
                "name": TEXT["half_blind"][lang],
                "reasons": [_t("half_blind_reason", lang)],
            }
        )

    if houses["mercury"] == 6 and houses["sun"] in (1, 5, 11):
        kinds.append(
            {
                "id": "adult",
                "name": TEXT["adult"][lang],
                "reasons": [_t("adult_reason", lang, h=houses["sun"])],
            }
        )

    kendra = [p for h in (1, 4, 7, 10) for p in occ[h]]
    if not kendra:
        kinds.append(
            {
                "id": "adolescent",
                "name": TEXT["adolescent"][lang],
                "reasons": [_t("adolescent_blank", lang)],
            }
        )
    elif all(p in ("mercury", "rahu", "ketu", "saturn") for p in kendra):
        kinds.append(
            {
                "id": "adolescent",
                "name": TEXT["adolescent"][lang],
                "reasons": [_t("adolescent_planets", lang)],
            }
        )

    reasons = []
    for node in ("rahu", "ketu"):
        if houses[node] == 4 or houses[node] == houses["moon"]:
            reasons.append(_t("religious_nodes", lang, a=_name(node, lang)))
    if houses["saturn"] == 11 or houses["saturn"] == houses["jupiter"]:
        reasons.append(_t("religious_saturn", lang))
    if reasons:
        kinds.append({"id": "religious", "name": TEXT["religious"][lang], "reasons": reasons})
    return kinds


SOURCE_NOTE: dict[str, str] = {
    "en": "Lal Kitab (1952), English translation by Pt. Beni Madhav Goswami and Pt. Laxmi Kant Vashisth; remedies from our Lal Kitab collection.",
    "bn": "লাল কিতাব (১৯৫২), পণ্ডিত বেণীমাধব গোস্বামী ও পণ্ডিত লক্ষ্মীকান্ত বশিষ্ঠের ইংরেজি অনুবাদ; প্রতিকার আমাদের লাল কিতাব সংকলন থেকে।",
    "hi": "लाल किताब (1952), पं. बेनी माधव गोस्वामी और पं. लक्ष्मीकांत वशिष्ठ का अंग्रेज़ी अनुवाद; उपाय हमारे लाल किताब संग्रह से।",
}


def planet_table(
    houses: dict[str, int], lang: str, extra: dict[str, dict] | None = None
) -> list[dict[str, Any]]:
    """One row per planet: house, dignity, pakka ghar, sleep, and the client's remedies."""
    rows = []
    for p in R.PLANETS:
        h = houses[p]
        sleep = dormancy(p, houses)
        canon = get_combination(p, h, lang)
        dig = dignity(p, h)
        row = {
            "planet": p,
            "name": _name(p, lang),
            "house": h,
            "pakka_ghar": R.FIXED_HOUSES[p][0],
            "in_own_house": h in R.FIXED_HOUSES[p],
            "dignity": dig,
            "dignity_name": TEXT[dig][lang] if dig else None,
            "house_lord": R.HOUSE_SIGN_LORD[h],
            "house_lord_name": _name(R.HOUSE_SIGN_LORD[h], lang),
            "dormant": sleep["dormant"],
            "dormant_reasons": [_reason_text(r, lang) for r in sleep["reasons"]],
            "nature": canon["nature"],
            "title": canon["title"],
            "precautions": canon["precautions"],
            "remedies": canon["remedies"],
            "attributes": _planet_attributes(p, lang),
        }
        if extra and p in extra:
            row.update(extra[p])
        rows.append(row)
    return rows


def _planet_attributes(planet: str, lang: str) -> dict[str, Any]:
    raw = R.PLANET_ATTRIBUTES[planet]
    acts_on = raw["acts_on"]
    return {
        "colour": raw["colour"][lang],
        "kind": raw["kind"][lang],
        "time_of_effect": raw["time_of_effect"][lang],
        "acts_on": acts_on[lang] if acts_on else None,
        "source": _pages(raw["source"], lang),
    }


def planet_attributes_table(lang: str) -> list[dict[str, Any]]:
    """Localized reference table of all nine planets' colour, kind, time and action domain (p.68, p.174, p.178)."""
    return [
        {"planet": p, "name": _name(p, lang), **_planet_attributes(p, lang)}
        for p in R.PLANETS
    ]


def artificial_planets(houses: dict[str, int], lang: str) -> list[dict[str, Any]]:
    """Detect artificial (Masnui) planet combinations sharing a house (p.68, p.158, p.178)."""
    pair_index: dict[frozenset[str], list[dict[str, Any]]] = {}
    for entry in R.ARTIFICIAL_PLANETS:
        if entry["detectable"]:
            pair_index.setdefault(frozenset(entry["pair"]), []).append(entry)

    occ = _occupants(houses)
    hits: list[dict[str, Any]] = []
    for h in range(1, 13):
        if len(occ[h]) < 2:
            continue
        for a, b in combinations(occ[h], 2):
            for entry in pair_index.get(frozenset((a, b)), ()):
                variant = entry["variant"]
                note_obj = entry["note"]
                hits.append(
                    {
                        "house": h,
                        "acts_as": entry["acts_as"],
                        "acts_as_name": _name(entry["acts_as"], lang),
                        "variant": variant,
                        "variant_name": R.ARTIFICIAL_VARIANT_LABELS[variant][lang] if variant else None,
                        "pair": list(entry["pair"]),
                        "names": [_name(p, lang) for p in entry["pair"]],
                        "note": note_obj[lang] if note_obj else None,
                        "remedy_note": R.ARTIFICIAL_REMEDY_NOTE[lang],
                        "source": _pages(entry["source"], lang),
                    }
                )
    return hits


_REMEDY_DURATION: dict[str, dict[str, str]] = {
    "planet": {
        "en": "Perform one remedy at a time for 40 or 43 days continuously, take a short break, then begin the next (p.145).",
        "bn": "একবারে একটি করে প্রতিকার একটানা ৪০ বা ৪৩ দিন করুন, কিছুদিন বিরতি নিয়ে পরেরটি শুরু করুন (পৃ. ১৪৫)।",
        "hi": "एक समय में एक ही उपाय लगातार 40 या 43 दिन तक करें, थोड़ा विश्राम लें, फिर अगला शुरू करें (पृ. 145)।",
    },
    "debt": {
        "en": "Perform one remedy at a time for 40 or 43 days, break briefly, then start the next; every blood relative takes part in a debt remedy (p.133, p.145).",
        "bn": "একবারে একটি করে প্রতিকার ৪০ বা ৪৩ দিন করুন, তারপর বিরতি নিয়ে পরেরটি শুরু করুন; ঋণ প্রতিকার রক্তের সম্পর্কের সকল সদস্য মিলে করবেন (পৃ. ১৩৩, পৃ. ১৪৫)।",
        "hi": "एक समय में एक उपाय 40 या 43 दिन करें, थोड़ा अंतराल देकर अगला लें; ऋण के उपाय में खून के सभी रिश्तेदार भाग लेते हैं (पृ. 133, पृ. 145)।",
    },
}


def top_remedies(
    houses: dict[str, int],
    lang: str,
    *,
    planets_rows: list[dict[str, Any]],
    aspects_rows: list[dict[str, Any]],
    rels: dict[str, list[dict[str, Any]]],
    conj_rows: list[dict[str, Any]],
    debt_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Deterministically rank the top 3 afflicted planets and select their primary remedy."""
    by_planet = {row["planet"]: row for row in planets_rows}
    debt_by_root = {d["root_planet"]: d for d in debt_rows}

    # Enemies hitting target planet via 100% aspect (p.118-121) or 1-8 takkar (p.126)
    attackers: dict[str, set[str]] = {p: set() for p in R.PLANETS}
    for asp in aspects_rows:
        if asp["strength"] != 100:
            continue
        for pair in asp["pairs"]:
            if pair["relation"] == "enemy":
                attackers[pair["to"]].add(pair["from"])
    for link in rels.get("confrontation", ()):
        for frm in link["from_planets"]:
            for to in link["to_planets"]:
                if relation(frm, to) == "enemy":
                    attackers[to].add(frm)

    eclipse_or_blind: set[str] = set()
    for c in conj_rows:
        if c.get("eclipse") or c.get("blind_combination"):
            eclipse_or_blind.update(c["planets"])

    scored: list[tuple[int, int, str, list[str], str, str]] = []
    for idx, p in enumerate(R.PLANETS):
        row = by_planet[p]
        score = 0
        reasons: list[str] = []

        if row["dignity"] == "debilitated":
            score += 3
            reasons.append(
                {
                    "en": "Debilitated sign (+3, p.66-67)",
                    "bn": "নীচস্থ (+৩, পৃ. ৬৬-৬৭)",
                    "hi": "नीच राशि (+3, पृ. 66-67)",
                }[lang]
            )
        if row["dormant"]:
            score += 2
            reasons.append(
                {
                    "en": "Sleeping / dormant house (+2, p.93-95)",
                    "bn": "সুপ্ত গ্রহ (+২, পৃ. ৯৩-৯৫)",
                    "hi": "सुप्त ग्रह (+2, पृ. 93-95)",
                }[lang]
            )
        for enemy in sorted(attackers[p], key=R.PLANETS.index):
            score += 2
            en_name = _name(enemy, lang)
            reasons.append(
                {
                    "en": f"Hit by enemy {en_name} via 100% aspect or 1-8 takkar (+2, p.118-126)",
                    "bn": f"শত্রু {en_name}-এর ১০০% দৃষ্টি বা ১-৮ টক্কর (+২, পৃ. ১১৮-১২৬)",
                    "hi": f"शत्रु {en_name} की 100% दृष्टि या 1-8 टक्कर (+2, पृ. 118-126)",
                }[lang]
            )
        if p in debt_by_root:
            score += 3
            d = debt_by_root[p]
            reasons.append(
                {
                    "en": f"Root of triggered {d['name']} (+3, {d['source']})",
                    "bn": f"{d['name']}-এর মূল গ্রহ (+৩, {d['source']})",
                    "hi": f"{d['name']} का मूल ग्रह (+3, {d['source']})",
                }[lang]
            )
        if p in eclipse_or_blind:
            score += 2
            reasons.append(
                {
                    "en": "In an eclipse or blind combination (+2, p.116-117, p.148-152)",
                    "bn": "গ্রহণ বা অন্ধ যোগে (+২, পৃ. ১১৬-১১৭, পৃ. ১৪৮-১৫২)",
                    "hi": "ग्रहण या अंध योग में (+2, पृ. 116-117, पृ. 148-152)",
                }[lang]
            )
        if row["dignity"] == "exalted":
            score -= 2
            reasons.append(
                {
                    "en": "Exalted protection (-2, p.66-67)",
                    "bn": "উচ্চস্থ সুরক্ষা (-২, পৃ. ৬৬-৬৭)",
                    "hi": "उच्च सुरक्षा (-2, पृ. 66-67)",
                }[lang]
            )
        if houses[p] in R.FIXED_HOUSES[p]:
            score -= 1
            reasons.append(
                {
                    "en": "In its Pakka Ghar (-1, p.64-65)",
                    "bn": "পাকা ঘরে অবস্থান (-১, পৃ. ৬৪-৬৫)",
                    "hi": "अपने पक्का घर में (-1, पृ. 64-65)",
                }[lang]
            )

        if p in debt_by_root:
            remedy = debt_by_root[p]["remedy"]
            dur = _REMEDY_DURATION["debt"][lang]
        else:
            remedy = "; ".join(row["remedies"]) if row["remedies"] else ""
            dur = _REMEDY_DURATION["planet"][lang]

        if not reasons:
            reasons.append(
                {
                    "en": f"Baseline placement in House {houses[p]} (p.64)",
                    "bn": f"{houses[p]} নং ঘরে সাধারণ অবস্থান (পৃ. ৬৪)",
                    "hi": f"भाव {houses[p]} में सामान्य स्थिति (पृ. 64)",
                }[lang]
            )
        scored.append((-score, idx, p, reasons, remedy, dur))

    scored.sort(key=lambda item: (item[0], item[1]))
    out: list[dict[str, Any]] = []
    for rank, (neg_score, _idx, p, reasons, remedy, dur) in enumerate(scored[:3], start=1):
        out.append(
            {
                "rank": rank,
                "planet": p,
                "name": _name(p, lang),
                "house": houses[p],
                "score": -neg_score,
                "reasons": reasons,
                "remedy": remedy,
                "duration_note": dur,
            }
        )
    return out


def analyse(
    houses: dict[str, int],
    lang: str,
    *,
    natal: bool,
    extra: dict[str, dict] | None = None,
    with_top_remedies: bool = False,
) -> dict[str, Any]:
    planets_rows = planet_table(houses, lang, extra)
    aspects_rows = aspect_table(houses, lang)
    rels = house_relations(houses, lang)
    conj_rows = conjunctions(houses, lang)
    result: dict[str, Any] = {
        "houses": house_table(houses, lang),
        "planets": planets_rows,
        "aspects": aspects_rows,
        "relations": rels,
        "conjunctions": conj_rows,
        "chart_kinds": chart_kinds(houses, lang),
        "artificial_planets": artificial_planets(houses, lang),
    }
    debt_rows: list[dict[str, Any]] = []
    if natal:
        debt_rows = debts(houses, lang)
        result["debts"] = debt_rows
    if natal or with_top_remedies:
        result["top_remedies"] = top_remedies(
            houses,
            lang,
            planets_rows=planets_rows,
            aspects_rows=aspects_rows,
            rels=rels,
            conj_rows=conj_rows,
            debt_rows=debt_rows,
        )
    return result


# ------------------------------------------------------------------ Varshphal


def annual_houses(natal: dict[str, int], year_no: int) -> dict[str, int]:
    """Annual-chart houses for running year `year_no` (p.755-758)."""
    row = R.VARSHPHAL_MATRIX[year_no]
    return {p: row[h - 1] for p, h in natal.items()}


def _birthday(birth: date, year: int) -> date:
    try:
        return birth.replace(year=year)
    except ValueError:  # 29 February in a common year
        return date(year, 2, 28)


def running_year(birth: date, on: date) -> int:
    """Year of life `on` falls in: 1 from birth to the first birthday."""
    if on < birth:
        raise ValueError("The date asked for is before the date of birth.")
    completed = on.year - birth.year - (1 if on < _birthday(birth, on.year) else 0)
    return completed + 1


def year_span(birth: date, year_no: int) -> tuple[date, date]:
    start = birth if year_no == 1 else _birthday(birth, birth.year + year_no - 1)
    end = _birthday(birth, birth.year + year_no) - timedelta(days=1)
    return start, end


def cycle_35(age_years: float) -> dict[str, Any]:
    """Planet ruling this point of the 35-year cycle (p.77 §20)."""
    round_no = int(age_years // 35) + 1
    pos = age_years % 35
    start = 0
    for planet, span in R.CYCLE_35:
        if pos < start + span:
            base = (round_no - 1) * 35
            return {
                "planet": planet,
                "round": round_no,
                "from_age": base + start,
                "to_age": base + start + span,
                "sequence": [{"planet": p, "years": y} for p, y in R.CYCLE_35],
            }
        start += span
    raise AssertionError("cycle spans must add up to 35")  # pragma: no cover


def _rotate_houses(houses: dict[str, int], shift: int) -> dict[str, int]:
    """Shift all planets forward by `shift` houses modulo 12 (co-tenants stay together)."""
    return {p: ((houses[p] - 1 + shift) % 12) + 1 for p in R.PLANETS}


def monthly_houses(annual: dict[str, int], month: int) -> dict[str, int]:
    """Rotate the annual chart so the Sun lands in house `month` (p.174 rule 5, p.215)."""
    if not 1 <= month <= 12:
        raise ValueError("Month must be between 1 and 12.")
    shift = (month - annual["sun"]) % 12
    return _rotate_houses(annual, shift)


def daily_houses(month_houses: dict[str, int], day: int) -> dict[str, int]:
    """Rotate the monthly chart so Mars lands `day` houses from its own house inclusive (p.215-216)."""
    if day < 1:
        raise ValueError("Day of month must be >= 1.")
    target_mars = ((month_houses["mars"] + day - 2) % 12) + 1
    shift = (target_mars - month_houses["mars"]) % 12
    return _rotate_houses(month_houses, shift)


def _month_start(year_start: date, offset_months: int) -> date:
    total = year_start.year * 12 + (year_start.month - 1) + offset_months
    y, zero_m = divmod(total, 12)
    cal_m = zero_m + 1
    last_day = calendar.monthrange(y, cal_m)[1]
    return date(y, cal_m, min(year_start.day, last_day))


def year_months(birth: date, year_no: int) -> list[dict[str, Any]]:
    """Return the 12 calendar spans for running year `year_no`."""
    year_start, year_end = year_span(birth, year_no)
    starts = [_month_start(year_start, idx) for idx in range(12)]
    spans: list[dict[str, Any]] = []
    for idx in range(12):
        m_start = starts[idx]
        m_end = (starts[idx + 1] - timedelta(days=1)) if idx < 11 else year_end
        spans.append({"month": idx + 1, "starts": m_start.isoformat(), "ends": m_end.isoformat()})
    return spans


def varshphal(
    natal: dict[str, int],
    birth: date,
    year_no: int,
    lang: str,
    *,
    today: date | None = None,
    is_running: bool = False,
) -> dict[str, Any]:
    if not 1 <= year_no <= MAX_TABLE_AGE:
        raise ValueError(f"The Lal Kitab age table covers years 1 to {MAX_TABLE_AGE} only.")
    houses = annual_houses(natal, year_no)
    occ = _occupants(houses)
    natal_occ = _occupants(natal)

    notes: dict[str, dict[str, Any]] = {
        p: {"natal_house": natal[p], "flags": []} for p in R.PLANETS
    }
    for p in occ[10]:
        key = "deceit_natal_10" if natal[p] == 10 else "doubtful_10"
        notes[p]["flags"].append(
            {"id": "deceit" if natal[p] == 10 else "doubtful", "text": _t(key, lang)}
        )
    for p in occ[2]:
        key = "luck_2_dormant" if not occ[7] else "luck_2"
        notes[p]["flags"].append({"id": "luck", "text": _t(key, lang)})

    # Natal-blank houses filled this year show their result in the month that
    # matches the annual Sun's house, counted from the birthday (p.213-214).
    sun_house = houses["sun"]
    filled = [
        {
            "house": h,
            "planets": occ[h],
            "names": [_name(p, lang) for p in occ[h]],
            "month": sun_house,
        }
        for h in range(1, 13)
        if not natal_occ[h] and occ[h]
    ]

    start, end = year_span(birth, year_no)
    month_spans = year_months(birth, year_no)
    months: list[dict[str, Any]] = []
    current_month: dict[str, Any] | None = None
    today_chart: dict[str, Any] | None = None

    for span in month_spans:
        m_num = span["month"]
        m_houses = monthly_houses(houses, m_num)
        months.append(
            {
                "month": m_num,
                "starts": span["starts"],
                "ends": span["ends"],
                "sun_house": m_houses["sun"],
                "houses": m_houses,
            }
        )
        if is_running and today is not None and current_month is None:
            m_start = date.fromisoformat(span["starts"])
            m_end = date.fromisoformat(span["ends"])
            if m_start <= today <= m_end:
                current_month = {
                    "month": m_num,
                    "starts": span["starts"],
                    "ends": span["ends"],
                    "houses": m_houses,
                    "analysis": analyse(m_houses, lang, natal=False),
                }
                day_num = (today - m_start).days + 1
                d_houses = daily_houses(m_houses, day_num)
                today_chart = {
                    "date": today.isoformat(),
                    "day_of_month": day_num,
                    "houses": d_houses,
                    "analysis": analyse(d_houses, lang, natal=False),
                }

    analysis = analyse(houses, lang, natal=False, extra=notes, with_top_remedies=True)
    analysis.update(
        {
            "year": year_no,
            "starts": start.isoformat(),
            "ends": end.isoformat(),
            "matrix_row": list(R.VARSHPHAL_MATRIX[year_no]),
            "deceit_planets": [p for p in occ[10] if natal[p] == 10],
            "doubtful_planets": occ[10],
            "luck_planets": occ[2],
            "luck_dormant": bool(occ[2]) and not occ[7],
            "natal_blank_filled": filled,
            "cycle_35": cycle_35(float(year_no - 1)),
            "months": months,
            "current_month": current_month,
            "today": today_chart,
        }
    )
    return analysis


# ------------------------------------------------------------------ Positions


def _set_ayanamsa(code: str) -> str:
    const_name, label = AYANAMSA_MODES.get(code, AYANAMSA_MODES["lahiri"])
    swe.set_sid_mode(getattr(swe, const_name, swe.SIDM_LAHIRI))
    return label


def _birthday_planet(
    jd_ut: float, lat: float, lon: float, local_date: date, offset_hours: float
) -> dict[str, Any]:
    """Weekday planet with the day starting at sunrise (p.78 §22)."""
    jd_midnight = (
        swe.julday(local_date.year, local_date.month, local_date.day, 0.0) - offset_hours / 24.0
    )
    weekday = local_date.weekday()
    exact = True
    try:
        res, tret = swe.rise_trans(jd_midnight, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0))
        if res == 0 and jd_ut < tret[0]:
            weekday = (weekday - 1) % 7
        elif res != 0:
            exact = False
    except Exception:
        exact = False
    return {"planet": R.WEEKDAY_PLANET[weekday], "weekday_index": weekday, "sunrise_based": exact}


@lru_cache(maxsize=256)
def _positions(key: tuple) -> dict[str, Any]:
    """Positions for one birth. The ayanamsa is per thread, so put Lahiri back
    afterwards: another calculator on this thread must not inherit a KP choice."""
    try:
        return _compute_positions(key)
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)


def _asc_sign_at(jd: float, lat: float, lon: float) -> int:
    """Sidereal Ascendant sign index (0-11), retrying with whole-sign if Placidus fails."""
    hsys = b"W" if abs(lat) >= 66.0 else b"P"
    try:
        _, ascmc = sidereal_houses(jd, lat, lon, hsys)
    except Exception:
        _, ascmc = sidereal_houses(jd, lat, lon, b"W")
    return int((ascmc[0] % 360.0) // 30)


def _bisect_asc_boundary(
    jd_ut: float,
    asc_sign: int,
    lat: float,
    lon: float,
    direction: int,
) -> tuple[float | None, int | None]:
    """Find nearest Ascendant sign transition within ±4h at <=30s precision (<=20 evals/side)."""
    lo_min = 0.0
    hi_min: float | None = None
    found_sign: int | None = None

    for probe_min in _LAGNA_SEARCH_PROBES_MIN:
        s = _asc_sign_at(jd_ut + direction * (probe_min / 1440.0), lat, lon)
        if s != asc_sign:
            hi_min = probe_min
            found_sign = s
            break
        lo_min = probe_min

    if hi_min is None:
        return None, None

    while (hi_min - lo_min) > 0.4:  # 0.4 min = 24 seconds <= 30s precision
        mid_min = (lo_min + hi_min) * 0.5
        s = _asc_sign_at(jd_ut + direction * (mid_min / 1440.0), lat, lon)
        if s != asc_sign:
            hi_min = mid_min
            found_sign = s
        else:
            lo_min = mid_min

    return round((lo_min + hi_min) * 0.5, 2), found_sign


def _compute_positions(key: tuple) -> dict[str, Any]:
    (year, month, day, hour, minute, second, period, lat, lon, tz, zone, ayanamsa) = key

    class _P:  # the shape _resolve_birth_instant reads
        pass

    p = _P()
    p.year, p.month, p.day = year, month, day
    p.hour, p.minute, p.second, p.period = hour, minute, second, period
    p.latitude, p.longitude, p.timezone, p.timezone_name = lat, lon, tz, zone

    _require_swisseph()
    ayan_label = _set_ayanamsa(ayanamsa)
    jd_ut, lat_used, lon_used, tz_info, hour_24, offset = _resolve_birth_instant(p)
    _, ascmc = sidereal_houses(jd_ut, lat_used, lon_used, b"P")
    asc_lon = ascmc[0] % 360.0
    asc_sign = int(asc_lon // 30)

    bodies = {
        "sun": swe.SUN,
        "moon": swe.MOON,
        "mars": swe.MARS,
        "mercury": swe.MERCURY,
        "jupiter": swe.JUPITER,
        "venus": swe.VENUS,
        "saturn": swe.SATURN,
        "rahu": swe.TRUE_NODE,
    }
    lons: dict[str, float] = {}
    retro: dict[str, bool] = {}
    for planet, body in bodies.items():
        res, _ = swe.calc_ut(jd_ut, body, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        lons[planet] = res[0] % 360.0
        retro[planet] = res[3] < 0
    lons["ketu"] = (lons["rahu"] + 180.0) % 360.0
    retro["rahu"] = retro["ketu"] = True

    houses = {pl: (int(lo // 30) - asc_sign) % 12 + 1 for pl, lo in lons.items()}
    prev_min, prev_sign = _bisect_asc_boundary(jd_ut, asc_sign, lat_used, lon_used, -1)
    next_min, next_sign = _bisect_asc_boundary(jd_ut, asc_sign, lat_used, lon_used, +1)
    local_date = date(year, month, day)
    return {
        "houses": houses,
        "longitudes": lons,
        "retrograde": retro,
        "asc_lon": asc_lon,
        "asc_sign": asc_sign,
        "lagna_prev_minutes": prev_min,
        "lagna_prev_sign": prev_sign,
        "lagna_next_minutes": next_min,
        "lagna_next_sign": next_sign,
        "ayanamsa": ayan_label,
        "ayanamsa_value": swe.get_ayanamsa_ut(jd_ut),
        "timezone": tz_info.model_dump() if hasattr(tz_info, "model_dump") else dict(tz_info),
        "birthday_planet": _birthday_planet(jd_ut, lat_used, lon_used, local_date, offset),
        "offset_hours": offset,
        "hour_24": hour_24,
    }


def _today_local(offset_hours: float) -> date:
    return (datetime.now(UTC) + timedelta(hours=offset_hours)).date()


def build_report(payload: Any) -> dict[str, Any]:
    """The whole Lal Kitab reading for one birth, plus one annual chart."""
    lang = payload.language if payload.language in LANGS else "en"
    key = (
        payload.year,
        payload.month,
        payload.day,
        payload.hour,
        payload.minute or 0,
        payload.second or 0,
        payload.period or "24H",
        round(float(payload.latitude), 4),
        round(float(payload.longitude), 4),
        float(payload.timezone),
        payload.timezone_name,
        payload.ayanamsa,
    )
    pos = copy.deepcopy(_positions(key))
    natal = pos["houses"]
    birth = date(payload.year, payload.month, payload.day)

    now_local = _today_local(pos["offset_hours"])
    current_yr = running_year(birth, now_local)
    year_no = int(payload.varshphal_year) if payload.varshphal_year is not None else current_yr

    extra = {
        p: {
            "sign": SIGN_NAMES[int(pos["longitudes"][p] // 30)][lang],
            "degree": round(pos["longitudes"][p] % 30.0, 2),
            "retrograde": pos["retrograde"][p],
        }
        for p in R.PLANETS
    }
    natal_analysis = analyse(natal, lang, natal=True, extra=extra)

    annual: dict[str, Any] | None
    annual_note: str | None = None
    if 1 <= year_no <= MAX_TABLE_AGE:
        annual = varshphal(
            natal,
            birth,
            year_no,
            lang,
            today=now_local,
            is_running=(year_no == current_yr),
        )
    else:
        annual = None
        annual_note = {
            "en": f"The Lal Kitab age table runs to year {MAX_TABLE_AGE}; year {year_no} is beyond it.",
            "bn": f"লাল কিতাবের বয়স-সারণি {MAX_TABLE_AGE} বছর পর্যন্ত; {year_no} তম বর্ষ তার বাইরে।",
            "hi": f"लाल किताब की आयु-सारणी {MAX_TABLE_AGE} वर्ष तक है; वर्ष {year_no} उससे बाहर है।",
        }[lang]

    bp = pos["birthday_planet"]
    age_now = (now_local - birth).days / 365.2425

    prev_mins = pos["lagna_prev_minutes"]
    next_mins = pos["lagna_next_minutes"]
    prev_sign_idx = pos["lagna_prev_sign"]
    next_sign_idx = pos["lagna_next_sign"]
    warn_prev = prev_mins is not None and prev_mins < LAGNA_WARNING_MINUTES
    warn_next = next_mins is not None and next_mins < LAGNA_WARNING_MINUTES
    warning = warn_prev or warn_next
    alternate = None
    if warning:
        if warn_prev and (not warn_next or (next_mins is None or prev_mins <= next_mins)):
            alt_side, alt_mins, alt_sign_idx = "previous", prev_mins, prev_sign_idx
        else:
            alt_side, alt_mins, alt_sign_idx = "next", next_mins, next_sign_idx
        alt_houses = {
            pl: (int(lo // 30) - alt_sign_idx) % 12 + 1 for pl, lo in pos["longitudes"].items()
        }
        alt_analysis = analyse(alt_houses, lang, natal=True, extra=extra)
        alternate = {
            "side": alt_side,
            "minutes": alt_mins,
            "ascendant_sign": SIGN_NAMES[alt_sign_idx][lang],
            "natal_houses": alt_houses,
            **alt_analysis,
        }

    lagna_stability = {
        "minutes_to_previous_sign": prev_mins,
        "minutes_to_next_sign": next_mins,
        "previous_sign": SIGN_NAMES[prev_sign_idx][lang] if prev_sign_idx is not None else None,
        "next_sign": SIGN_NAMES[next_sign_idx][lang] if next_sign_idx is not None else None,
        "threshold_minutes": int(LAGNA_WARNING_MINUTES),
        "warning": warning,
        "alternate": alternate,
    }

    return {
        "name": payload.name,
        "language": lang,
        "ascendant_sign": SIGN_NAMES[pos["asc_sign"]][lang],
        "ascendant_degree": round(pos["asc_lon"] % 30.0, 2),
        "lagna_stability": lagna_stability,
        "ayanamsa": pos["ayanamsa"],
        "ayanamsa_value": round(pos["ayanamsa_value"], 6),
        "timezone": pos["timezone"],
        "natal_houses": natal,
        "natal": natal_analysis,
        "birthday_planet": {
            "planet": bp["planet"],
            "name": _name(bp["planet"], lang),
            "sunrise_based": bp["sunrise_based"],
            "source": "p.78 §22, p.79 §24",
        },
        "cycle_35_now": cycle_35(max(age_now, 0.0)),
        "varshphal": annual,
        "varshphal_note": annual_note,
        "current_year_of_life": current_yr,
        "max_table_year": MAX_TABLE_AGE,
        "debt_remedy_rules": R.DEBT_REMEDY_RULES[lang],
        "planet_attributes": planet_attributes_table(lang),
        "planet_attributes_note": R.PLANET_ATTRIBUTES_NOTE[lang],
        "conventions": CONVENTIONS[lang],
        "source": SOURCE_NOTE[lang],
    }


def _short(text: str, limit: int = 110) -> str:
    clean = " ".join((text or "").split())
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


def summarize_for_ai(report: dict[str, Any], *, max_chars: int = 1600) -> str:
    """Compact <=600-token Lal Kitab summary for the AI system context."""
    natal = report["natal"]
    planets = natal["planets"]
    p_house = " ".join(
        f"{r['name']}:H{r['house']}" + (f"[{r['dignity']}]" if r.get("dignity") else "")
        for r in planets
    )
    sleeping = ", ".join(r["name"] for r in planets if r.get("dormant")) or "None"
    debts_txt = (
        "; ".join(f"{d['name']}({d['root_planet_name']}): {_short(d['remedy'], 75)}" for d in natal.get("debts") or [])
        or "None"
    )
    kinds_txt = ", ".join(k["name"] for k in natal.get("chart_kinds") or []) or "Standard"
    top_txt = "; ".join(
        f"#{t['rank']} {t['name']}(s={t['score']}): {_short(t['remedy'], 95)}"
        for t in (natal.get("top_remedies") or [])
    )

    stab = report.get("lagna_stability") or {}
    stab_line = ""
    if stab.get("warning") and stab.get("alternate"):
        alt = stab["alternate"]
        stab_line = f"\nLagna Warning: shifts {alt['minutes']}m {alt['side']} -> {alt['ascendant_sign']}"

    varsh = report.get("varshphal")
    year_line = "Varshphal: Unavailable"
    month_line = ""
    if varsh:
        deceit = ", ".join(varsh.get("deceit_planets") or []) or "None"
        doubtful = ", ".join(varsh.get("doubtful_planets") or []) or "None"
        luck = ", ".join(varsh.get("luck_planets") or []) or "None"
        if varsh.get("luck_dormant") and luck != "None":
            luck += " (dormant)"
        year_line = (
            f"Year {varsh['year']} ({varsh['starts']}..{varsh['ends']}): "
            f"Deceit(H10+natal10)={deceit}; Doubtful(H10)={doubtful}; Luck(H2)={luck}"
        )
        cm = varsh.get("current_month")
        if cm:
            cm_planets = cm["analysis"]["planets"]
            cm_h10 = ", ".join(r["name"] for r in cm_planets if r["house"] == 10) or "None"
            cm_h2 = ", ".join(r["name"] for r in cm_planets if r["house"] == 2) or "None"
            month_line = (
                f"\nMonth {cm['month']} ({cm['starts']}..{cm['ends']}): "
                f"H10(deceit zone)={cm_h10}; H2(luck zone)={cm_h2}"
            )

    summary = (
        f"Ascendant: {report['ascendant_sign']} {report['ascendant_degree']}° ({report['ayanamsa']})"
        f"{stab_line}\n"
        f"Houses: {p_house}\n"
        f"Sleeping planets: {sleeping}\n"
        f"Debts (Rin): {debts_txt}\n"
        f"Chart kinds: {kinds_txt}\n"
        f"Top remedies: {top_txt}\n"
        f"{year_line}{month_line}"
    )
    if len(summary) > max_chars:
        summary = summary[: max_chars - 1].rstrip() + "…"
    return summary
