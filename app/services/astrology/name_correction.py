"""Name Correction: a full audit of the present spelling and lucky spellings to replace it.

Sources (client resource documents):
- Name Numerology/01.pdf (193 pp): which name number suits which day / life number, which
  name parts and initials spoil it, and the syllables to avoid. Page numbers are in RULES.
- name sound.docx: letter profiles, lucky and harmful sounds, the 14 master sutras.
- vedic numero.docx: friend / enemy table, the grid and its missing numbers.

How a spelling is found: every word gets a list of close spellings (doubled vowels, TH for T,
I for Y ...). These are combined by their Chaldean total, so only totals that suit this
person's numbers are ever looked at. A spelling is never offered on a number the book rules
out for the person, and it never brings in a harmful sound the name did not have.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from typing import Any, Literal

from app.schemas.numerology import (
    LetterSoundProfile,
    NameAudit,
    NameCorrectionResponse,
    NameCorrectionSuggestion,
    NameLetterChange,
    NameLetterTile,
    NameMissingNumber,
    NameNumberCheck,
    NamePartCheck,
    NameSoundItem,
    NameSutraItem,
)
from app.services.astrology.name_vibration_i18n import (
    get_letter_profile_i18n,
    get_sound_meaning_i18n,
)
from app.services.astrology.numerology_advanced import get_lang, t3
from app.services.astrology.numerology_engine import (
    _SUTRA_GUIDANCE_I18N,
    CHALDEAN_MAP,
    COMPOUND_NAMES,
    FRIENDSHIP_TABLE,
    _indic_to_latin_phonetic,
    _localize_quality,
    calculate_bhagyank,
    calculate_mulank,
    evaluate_master_sutras,
    evaluate_sound_vibrations,
    find_negative_syllables,
    reduce_to_single_digit,
)
from app.services.astrology.vedic_numerology import calculate_vedic_numerology
from app.services.report_store import numerology_text as nt

Status = Literal["best", "safe", "caution", "blocked"]
T = tuple[str, str, str]

MAX_SUGGESTIONS = 5
_HONORIFICS = {"MR", "MRS", "MS", "DR", "PROF", "SRI", "SHRI", "SHREE", "SMT", "ER", "MD"}


# ---------------------------------------------------------------------------
# 1. What the name book says about each name number
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    only: frozenset[int] = frozenset()  # suits only these day / life numbers
    day_only: frozenset[int] = frozenset()  # suits only these day numbers
    avoid: frozenset[int] = frozenset()  # spoiled by these day / life numbers
    dates: frozenset[int] = frozenset()  # evil for people born on these dates
    good_dates: frozenset[int] = frozenset()
    good: frozenset[int] = frozenset()  # day / life numbers it is praised for
    care: frozenset[int] = frozenset()  # day / life numbers it may not suit
    parts: frozenset[int] = frozenset()  # name parts in these numbers weaken it
    initials: str = ""  # first letters that spoil it
    unlucky: bool = False
    weak: bool = False  # not chosen as a new number, but not called evil either
    health: bool = False  # the book links the clash to illness


def _r(**kw: Any) -> Rule:
    return Rule(**{k: frozenset(v) if isinstance(v, set) else v for k, v in kw.items()})


RULES: dict[int, Rule] = {
    1: _r(only={1}),  # p.1
    4: _r(weak=True),  # p.60
    9: _r(only={1, 3, 9}),  # p.171
    10: _r(parts={2, 7, 8}, initials="D"),  # pp.2-3
    11: _r(avoid={8, 9}, parts={8, 9}, weak=True),  # p.21
    13: _r(initials="PFDMT", weak=True),  # pp.63-64
    14: _r(good={1, 4, 5}, care={7, 8}, parts={7, 8}),  # pp.84-86
    15: _r(parts={3, 7, 8}),  # pp.105-106
    16: _r(weak=True),  # pp.117, 125
    17: _r(weak=True),  # pp.117, 148
    18: _r(unlucky=True),  # p.171
    19: _r(only={1}),  # p.3
    20: _r(avoid={8, 9}, parts={8, 9}, weak=True),  # p.23
    21: _r(only={3}, avoid={6, 9}),  # p.43
    22: _r(weak=True),  # p.65
    23: _r(parts={4, 8, 9}),  # p.87
    24: _r(good={2, 4, 5, 6}, avoid={3}, parts={3, 7, 8}),  # pp.106-108
    25: _r(care={9}),  # p.129
    26: _r(unlucky=True),  # pp.117, 150
    28: _r(unlucky=True),  # pp.4-5
    29: _r(unlucky=True),  # p.25
    30: _r(only={3}, avoid={6}),  # p.45
    31: _r(avoid={8}, parts={8}, initials="PFOZ", weak=True),  # pp.68-69
    32: _r(parts={6, 9}),  # p.89
    33: _r(parts={7, 8}),  # p.110
    35: _r(weak=True),  # p.117
    36: _r(good={9}),  # pp.175-176
    37: _r(dates={9, 18, 27}, care={6, 7, 8}, parts={6, 7, 8}),  # pp.6, 191
    38: _r(weak=True),  # p.117
    39: _r(only={3}, avoid={6}, weak=True),  # p.46
    42: _r(avoid={2, 3, 8}, parts={2, 3, 8}),  # p.111
    43: _r(avoid={6}, weak=True),  # p.133
    44: _r(dates={18}, unlucky=True, health=True),  # pp.117, 192
    45: _r(dates={18}, good_dates={9, 27}, parts={2, 7}, weak=True, health=True),  # pp.178, 192
    # p.8 praises 46 for day 1 with life 5, 6 or 9; p.192 rules it out for any 9. The
    # stricter statement is kept.
    46: _r(day_only={1}, avoid={2, 7, 8, 9}, good={5, 6}, parts={2, 7, 8}, health=True),
    47: _r(avoid={8, 9}, weak=True),  # pp.28, 117
    48: _r(unlucky=True),  # p.48
    49: _r(avoid={2, 7}, weak=True),  # p.72
    50: _r(),  # p.93: strong enough even for 7 and 8
    51: _r(parts={3, 7, 8}),  # p.113
    53: _r(weak=True),  # p.155
    54: _r(weak=True),  # p.180
    56: _r(avoid={3, 8, 9}, parts={3, 8, 9}),  # p.30
    57: _r(only={3}, weak=True),  # p.51
    58: _r(good={4, 8}, initials="PFOZ", weak=True),  # p.73
    59: _r(good={5}, parts={2, 7, 8}, weak=True),  # pp.93-95
    60: _r(good={1, 4, 5, 9}, avoid={3, 7, 8}, parts={3, 7, 8}),  # pp.113-115
    61: _r(avoid={3, 8, 9}, weak=True),  # p.138
    62: _r(weak=True),  # p.156
    63: _r(weak=True),  # p.180
    64: _r(day_only={1}),  # p.11
    65: _r(avoid={3, 8, 9}, parts={3, 8, 9}),  # pp.30-32
    66: _r(only={3}, parts={8}),  # p.54
    67: _r(avoid={3, 8, 9}, parts={3, 8, 9}, weak=True),  # p.75
    68: _r(unlucky=True),  # p.95
    69: _r(parts={2, 3, 7, 8, 9}),  # p.115
    70: _r(avoid={8, 9}, weak=True),  # p.140
    73: _r(avoid={6, 8, 9}, parts={6, 8, 9}),  # p.14
    74: _r(avoid={2, 9}, weak=True),  # p.33
    75: _r(only={3}, parts={6, 8, 9}, initials="UVWOZPF"),  # pp.54-55
    76: _r(avoid={3, 8, 9}, parts={3, 8, 9}, weak=True),  # p.77
    77: _r(avoid={9}, weak=True),  # p.97
    78: _r(parts={9}),  # p.119
    80: _r(weak=True),  # p.160
    82: _r(avoid={7, 8, 9}, weak=True),  # p.16
    83: _r(avoid={6, 8, 9}, parts={6, 8, 9}, weak=True),  # p.35
    84: _r(only={3}, weak=True),  # p.56
    85: _r(avoid={7, 8}, parts={7, 8}, weak=True),  # p.78
    86: _r(parts={3, 7, 8}, weak=True),  # p.99
    87: _r(avoid={8, 9}, unlucky=True),  # pp.119-121
    88: _r(weak=True),  # p.141
    89: _r(weak=True),  # p.165
    91: _r(avoid={2, 7, 8}, parts={2, 7, 8}),  # pp.17-18
    92: _r(good={5, 6}, avoid={7, 8}, parts={3, 7, 8}, weak=True),  # p.37
    93: _r(only={3}),  # p.58
    94: _r(parts={2, 7, 8}, weak=True),  # p.80
    95: _r(good={5, 9}, avoid={2, 7}, weak=True),  # pp.100-101
    96: _r(avoid={2, 3, 7, 8}),  # pp.122-123
    97: _r(weak=True),  # p.143
    98: _r(weak=True),  # p.166
    100: _r(care={8}, parts={8}, weak=True),  # p.19
    108: _r(),  # pp.189-190
}
_NO_RULE = Rule()

# Numbers a name may be moved to. The rest are unlucky, mixed, or not described as good.
TARGETS: tuple[int, ...] = (
    10, 14, 15, 19, 21, 23, 24, 27, 32, 33, 36, 37, 41, 42, 45, 46, 50, 51, 55, 56, 59, 60,
    64, 65, 66, 69, 73, 75, 78, 91, 93, 95, 96, 108,
)  # fmt: skip
# The lucky Mercury numbers do not clash with any day or life number (pp.83-93).
FOR_EVERYONE = frozenset({23, 32, 41, 50})
PRIME = frozenset({19, 23, 37, 41, 46, 55})

_STATUS: dict[str, T] = {
    "best": ("Best for you", "আপনার জন্য সেরা", "आपके लिए सर्वोत्तम"),
    "safe": ("Suits you", "আপনার জন্য ঠিক", "आपके लिए ठीक"),
    "caution": ("Use with care", "সাবধানে নিন", "सावधानी से लें"),
    "blocked": ("Not for you", "আপনার জন্য নয়", "आपके लिए नहीं"),
}

# What life lacks when a number is missing from the birth grid (vedic numero.docx).
_MISSING: dict[int, T] = {
    1: (
        "Struggle to be recognised, low confidence, little support from the father.",
        "পরিচিতি পেতে সংগ্রাম, আত্মবিশ্বাসের অভাব, পিতার সহায়তা কম।",
        "पहचान बनाने में संघर्ष, आत्मविश्वास की कमी, पिता का सहयोग कम।",
    ),
    2: (
        "Less sensitivity, an unsteady mind, worries about the mother's health.",
        "সংবেদনশীলতার অভাব, মনের অস্থিরতা, মায়ের স্বাস্থ্য নিয়ে চিন্তা।",
        "संवेदनशीलता की कमी, मन की अस्थिरता, माता के स्वास्थ्य की चिंता।",
    ),
    3: (
        "Lack of right guidance and focus, wrong money decisions.",
        "সঠিক জ্ঞান, দিশা ও একাগ্রতার অভাব, আর্থিক সিদ্ধান্তে ভুল।",
        "सही ज्ञान, मार्गदर्शन और एकाग्रता का अभाव, आर्थिक फैसलों में गलती।",
    ),
    4: (
        "Less practical, a disordered routine, overspending, weak discipline.",
        "বাস্তববুদ্ধির অভাব, অগোছালো জীবন, বাড়তি খরচ, শৃঙ্খলার অভাব।",
        "व्यावहारिकता की कमी, अव्यवस्थित जीवन, फिजूलखर्ची, अनुशासन की कमी।",
    ),
    5: (
        "Lack of balance, trouble in business and communication.",
        "জীবনে ভারসাম্যের অভাব, ব্যবসা ও যোগাযোগে অসুবিধা।",
        "जीवन में संतुलन की कमी, व्यापार और संवाद में कठिनाई।",
    ),
    6: (
        "Less comfort, family happiness and married happiness.",
        "আরাম, পারিবারিক সুখ ও দাম্পত্য সুখের অভাব।",
        "सुख-सुविधा, पारिवारिक सुख और दांपत्य सुख की कमी।",
    ),
    7: (
        "Not learning from experience, blind belief, little self-reflection.",
        "অভিজ্ঞতা থেকে না শেখা, অন্ধবিশ্বাস, আত্মচিন্তার অভাব।",
        "अनुभवों से न सीखना, अंधविश्वास, आत्मचिंतन का अभाव।",
    ),
    8: (
        "Difficulty with long hard work, weak money management, impatience.",
        "কঠোর পরিশ্রমে অসুবিধা, অর্থ সামলাতে দুর্বলতা, ধৈর্যের অভাব।",
        "कड़े परिश्रम में कठिनाई, वित्तीय प्रबंधन में कमजोरी, धैर्य की कमी।",
    ),
    9: (
        "Less energy and drive, leaving work unfinished, fear.",
        "শক্তি ও উদ্যমের অভাব, কাজ অসম্পূর্ণ রাখা, ভয়।",
        "ऊर्जा और जुनून की कमी, काम अधूरा छोड़ना, डर।",
    ),
}

_SUTRA_TITLE: dict[int, T] = {
    1: ("Scar mark", "ক্ষতচিহ্নের সূত্র", "चोट के निशान का सूत्र"),
    2: ("Sixth sense", "ষষ্ঠ ইন্দ্রিয়ের সূত্র", "छठी इंद्रिय का सूत्र"),
    3: ("Mercury and spelling changes", "বুধ ও বানান বদলের সূত্র", "बुध और वर्तनी बदलाव का सूत्र"),
    4: ("Too many calling names", "একাধিক ডাকনামের সূত্র", "अनेक पुकार नामों का सूत्र"),
    5: ("Stress and digestion", "মানসিক চাপ ও হজমের সূত্র", "तनाव और पाचन का सूत्र"),
    6: ("Sitting posture", "বসার ভঙ্গির সূত্র", "बैठने की मुद्रा का सूत्र"),
    7: ("Extra E or I in the name", "বাড়তি E বা I-এর সূত্র", "अतिरिक्त E या I का सूत्र"),
    8: ("Shoulder and back strain", "কাঁধ ও পিঠের ক্লান্তির সূত্র", "कंधे और पीठ की थकान का सूत्र"),
    9: ("Born on the 11th", "11 তারিখে জন্মের সূত্র", "11 तारीख के जन्म का सूत्र"),
    10: ("Born on the 22nd", "22 তারিখে জন্মের সূত্র", "22 तारीख के जन्म का सूत्र"),
    11: ("Vowel, then two consonants", "স্বরবর্ণের পরে দুটি ব্যঞ্জনবর্ণ", "स्वर के बाद दो व्यंजन"),
    12: ("Advice nobody asked for", "না চাইতে উপদেশের সূত্র", "बिना माँगे सलाह का सूत्र"),
    13: ("Sudden rise", "হঠাৎ উত্থানের সূত্র", "अचानक उन्नति का सूत्र"),
    14: ("Family responsibility", "পারিবারিক দায়িত্বের সূত্র", "पारिवारिक जिम्मेदारी का सूत्र"),
}


# ---------------------------------------------------------------------------
# 2. The person, and how a name number suits them
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Person:
    mulank: int
    bhagyank: int
    birth_day: int | None = None
    missing: tuple[int, ...] = ()


def relation(of: int, other: int) -> str:
    """How number `other` stands to the person's number `of`: same, friend, neutral, enemy."""
    if of == other:
        return "same"
    row = FRIENDSHIP_TABLE.get(of, {})
    if other in row.get("friends", []):
        return "friend"
    return "enemy" if other in row.get("enemies", []) else "neutral"


def _nums(values: frozenset[int] | set[int]) -> str:
    return ", ".join(str(v) for v in sorted(values))


def check_number(
    compound: int, person: Person, initials: str, lang: str
) -> tuple[Status, list[str]]:
    """Does this name number suit the person? Returns the status and the reasons."""
    rule = RULES.get(compound, _NO_RULE)
    root = reduce_to_single_digit(compound)
    mine = {person.mulank, person.bhagyank}
    blocked: list[str] = []
    good: list[str] = []
    care: list[str] = []

    if rule.unlucky:
        blocked.append(
            t3(
                lang,
                f"{compound} is counted among the unlucky name numbers.",
                f"{compound} অশুভ নাম-সংখ্যার মধ্যে পড়ে।",
                f"{compound} अशुभ नामांकों में गिना जाता है।",
            )
        )
    if person.birth_day in rule.dates:
        blocked.append(
            t3(
                lang,
                f"{compound} is harmful for people born on {_nums(rule.dates)}.",
                f"{_nums(rule.dates)} তারিখে জন্ম হলে {compound} ক্ষতিকর।",
                f"{_nums(rule.dates)} तारीख को जन्म हो तो {compound} हानिकारक है।",
            )
        )
    elif (
        rule.dates
        and person.birth_day is None
        and any(reduce_to_single_digit(d) == person.mulank for d in rule.dates)
    ):
        # Without the birth date the harmful dates cannot be ruled out.
        blocked.append(
            t3(
                lang,
                f"{compound} is harmful for births on {_nums(rule.dates)}; give your birth date to check.",
                f"{_nums(rule.dates)} তারিখে জন্ম হলে {compound} ক্ষতিকর; মিলিয়ে দেখতে জন্মতারিখ দিন।",
                f"{_nums(rule.dates)} तारीख के जन्म में {compound} हानिकारक है; जाँच के लिए जन्मतिथि दें।",
            )
        )
    clash = mine & rule.avoid
    if clash:
        blocked.append(
            t3(
                lang,
                f"{compound} does not suit day or life number {_nums(clash)}.",
                f"মূলাঙ্ক বা ভাগ্যাঙ্ক {_nums(clash)} হলে {compound} মানায় না।",
                f"मूलांक या भाग्यांक {_nums(clash)} हो तो {compound} अनुकूल नहीं है।",
            )
        )
    if blocked and rule.health:
        blocked.append(
            t3(
                lang,
                "Tradition links this clash to blood pressure and heart trouble.",
                "শাস্ত্রে এই অমিলকে রক্তচাপ ও হৃদযন্ত্রের সমস্যার সাথে যুক্ত করা হয়।",
                "परंपरा इस टकराव को रक्तचाप और हृदय की परेशानी से जोड़ती है।",
            )
        )
    if rule.only and not mine & rule.only:
        blocked.append(
            t3(
                lang,
                f"{compound} helps only when the day or life number is {_nums(rule.only)}.",
                f"মূলাঙ্ক বা ভাগ্যাঙ্ক {_nums(rule.only)} হলে তবেই {compound} ফল দেয়।",
                f"मूलांक या भाग्यांक {_nums(rule.only)} हो तभी {compound} फल देता है।",
            )
        )
    if rule.day_only and person.mulank not in rule.day_only:
        blocked.append(
            t3(
                lang,
                f"{compound} works only for day number {_nums(rule.day_only)} (born on 1, 10, 19 or 28).",
                f"মূলাঙ্ক {_nums(rule.day_only)} (1, 10, 19 বা 28 তারিখে জন্ম) হলে তবেই {compound} কাজ করে।",
                f"मूलांक {_nums(rule.day_only)} (1, 10, 19 या 28 तारीख का जन्म) हो तभी {compound} काम करता है।",
            )
        )
    bad_initials = sorted({c for c in initials if c in rule.initials})
    if bad_initials:
        blocked.append(
            t3(
                lang,
                f"{compound} is spoiled when the name or an initial starts with {', '.join(bad_initials)}.",
                f"নাম বা আদ্যক্ষর {', '.join(bad_initials)} দিয়ে শুরু হলে {compound} নষ্ট হয়।",
                f"नाम या प्रथमाक्षर {', '.join(bad_initials)} से शुरू हो तो {compound} बिगड़ जाता है।",
            )
        )
    if blocked:
        return "blocked", blocked

    praised = (mine & rule.only) or (mine & rule.good)
    if rule.day_only and rule.good and person.bhagyank not in rule.good:
        return "safe", [
            t3(
                lang,
                f"{compound} suits your day number, and is strongest with life number {_nums(rule.good)}.",
                f"{compound} আপনার মূলাঙ্কের সাথে মানায়, তবে ভাগ্যাঙ্ক {_nums(rule.good)} হলে সবচেয়ে শক্তিশালী।",
                f"{compound} आपके मूलांक के अनुकूल है, पर भाग्यांक {_nums(rule.good)} हो तो सबसे प्रबल होता है।",
            )
        ]
    if (rule.only and mine & rule.only) or rule.day_only:
        good.append(
            t3(
                lang,
                f"{compound} is meant for your birth numbers.",
                f"{compound} আপনার জন্মসংখ্যার জন্যই উপযুক্ত।",
                f"{compound} आपके जन्मांकों के लिए ही उपयुक्त है।",
            )
        )
    elif praised:
        good.append(
            t3(
                lang,
                f"{compound} is praised for day or life number {_nums(mine & rule.good)}.",
                f"মূলাঙ্ক বা ভাগ্যাঙ্ক {_nums(mine & rule.good)} হলে {compound} বিশেষ শুভ।",
                f"मूलांक या भाग्यांक {_nums(mine & rule.good)} हो तो {compound} विशेष शुभ है।",
            )
        )
    if person.birth_day in rule.good_dates:
        good.append(
            t3(
                lang,
                f"{compound} is allowed for births on {_nums(rule.good_dates)}.",
                f"{_nums(rule.good_dates)} তারিখে জন্ম হলে {compound} নেওয়া যায়।",
                f"{_nums(rule.good_dates)} तारीख के जन्म में {compound} लिया जा सकता है।",
            )
        )
    if good:
        return "best", good

    if rule.weak:
        care.append(
            t3(
                lang,
                f"{compound} gives mixed results and is not chosen as a new name number.",
                f"{compound} মিশ্র ফল দেয়, তাই নতুন নাম-সংখ্যা হিসেবে বাছা হয় না।",
                f"{compound} मिश्रित फल देता है, इसलिए नए नामांक के रूप में नहीं चुना जाता।",
            )
        )
    soft = mine & rule.care
    if soft:
        care.append(
            t3(
                lang,
                f"{compound} may not suit day or life number {_nums(soft)}.",
                f"মূলাঙ্ক বা ভাগ্যাঙ্ক {_nums(soft)} হলে {compound} না-ও মানাতে পারে।",
                f"मूलांक या भाग्यांक {_nums(soft)} हो तो {compound} अनुकूल न भी हो।",
            )
        )
    enemies = {n for n in mine if relation(n, root) == "enemy"}
    if enemies and compound not in FOR_EVERYONE:
        care.append(
            t3(
                lang,
                f"Its root {root} is an enemy of your number {_nums(enemies)}.",
                f"এর মূল সংখ্যা {root} আপনার সংখ্যা {_nums(enemies)}-এর শত্রু।",
                f"इसका मूल अंक {root} आपके अंक {_nums(enemies)} का शत्रु है।",
            )
        )
    if care:
        return "caution", care

    if enemies:
        return "safe", [
            t3(
                lang,
                f"{compound} is a lucky Mercury number that serves every birth number.",
                f"{compound} বুধের শুভ সংখ্যা, সব জন্মসংখ্যার জন্যই চলে।",
                f"{compound} बुध का शुभ अंक है, हर जन्मांक के लिए चलता है।",
            )
        ]
    if all(relation(n, root) in ("friend", "same") for n in mine):
        return "best", [
            t3(
                lang,
                f"Its root {root} is friendly to your day number {person.mulank} and life number {person.bhagyank}.",
                f"এর মূল সংখ্যা {root} আপনার মূলাঙ্ক {person.mulank} ও ভাগ্যাঙ্ক {person.bhagyank}-এর মিত্র।",
                f"इसका मूल अंक {root} आपके मूलांक {person.mulank} और भाग्यांक {person.bhagyank} का मित्र है।",
            )
        ]
    return "safe", [
        t3(
            lang,
            f"Its root {root} does not clash with your day or life number.",
            f"এর মূল সংখ্যা {root}-এর সাথে আপনার মূলাঙ্ক বা ভাগ্যাঙ্কের কোনো বিরোধ নেই।",
            f"इसके मूल अंक {root} का आपके मूलांक या भाग्यांक से कोई विरोध नहीं है।",
        )
    ]


def compound_text(n: int, lang: str) -> tuple[str, str, str]:
    """(title, meaning, quality key) of a compound number in one language."""
    raw = COMPOUND_NAMES.get(n)
    if raw is None:
        root = reduce_to_single_digit(n)
        planet = nt.pick(nt.PLANET.get(root), lang)
        return (
            t3(lang, f"Compound {n}", f"যৌগিক সংখ্যা {n}", f"संयुक्त अंक {n}"),
            t3(
                lang,
                f"Works through its root {root} ({planet}).",
                f"মূল সংখ্যা {root} ({planet})-এর মাধ্যমে ফল দেয়।",
                f"मूल अंक {root} ({planet}) के माध्यम से फल देता है।",
            ),
            "Neutral",
        )
    if lang == "en":
        return raw["name"], raw["meaning"], raw["quality"]
    (t_bn, t_hi), (m_bn, m_hi) = nt.COMPOUND[n]
    return (t_bn, m_bn, raw["quality"]) if lang == "bn" else (t_hi, m_hi, raw["quality"])


def _number_check(compound: int, person: Person, initials: str, lang: str) -> NameNumberCheck:
    status, reasons = check_number(compound, person, initials, lang)
    title, _, quality = compound_text(compound, lang)
    return NameNumberCheck(
        compound=compound,
        root=reduce_to_single_digit(compound),
        title=title,
        quality=_localize_quality(quality, lang),
        status=status,
        status_label=nt.pick(_STATUS[status], lang),
        reasons=reasons,
    )


# ---------------------------------------------------------------------------
# 3. Reading one spelling: letters, parts, sounds
# ---------------------------------------------------------------------------


def word_sum(word: str) -> int:
    return sum(CHALDEAN_MAP.get(c, 0) for c in word)


def _plain(text: str) -> str:
    """'সূর্য (Sun)' -> 'সূর্য'."""
    return re.sub(r"\s*\([^)]*\)", "", text or "").strip()


_BN_DIGITS = str.maketrans(
    "\u09e6\u09e7\u09e8\u09e9\u09ea\u09eb\u09ec\u09ed\u09ee\u09ef", "0123456789"
)


def _native(text: str, lang: str) -> str:
    """Drops the English glosses kept in the Bengali and Hindi texts, such as "(Aura)", and
    writes digits one way."""
    if lang == "en":
        return text or ""
    text = re.sub(r"\s*\([A-Za-z][A-Za-z&/\- ]{2,}\)", "", text or "")
    return text.translate(_BN_DIGITS)


@lru_cache(maxsize=128)
def _letter_meta(letter: str, lang: str) -> tuple[str, str]:
    prof = get_letter_profile_i18n(letter, lang=lang)
    return _plain(prof.get("ruling_graha", "")), _plain(prof.get("sound_element", ""))


def _tiles(words: list[str], lang: str) -> list[NameLetterTile]:
    tiles: list[NameLetterTile] = []
    for wi, word in enumerate(words):
        for ch in word:
            planet, element = _letter_meta(ch, lang)
            tiles.append(
                NameLetterTile(
                    letter=ch, value=CHALDEAN_MAP[ch], planet=planet, element=element, word=wi
                )
            )
    return tiles


def _role(words: list[str], idx: int, lang: str) -> tuple[str, str]:
    if len(words[idx]) == 1:
        return "initial", t3(lang, "Initial", "আদ্যক্ষর", "प्रथमाक्षर")
    if words[idx] in _HONORIFICS and idx == 0 and len(words) > 1:
        return "title", t3(lang, "Title", "উপাধি", "उपाधि")
    full = [
        i
        for i, w in enumerate(words)
        if len(w) > 1 and not (i == 0 and w in _HONORIFICS and len(words) > 1)
    ]
    if idx == full[0]:
        return "first", t3(lang, "First name", "প্রথম নাম", "प्रथम नाम")
    if idx == full[-1]:
        return "surname", t3(lang, "Surname", "পদবি", "उपनाम")
    return "middle", t3(lang, "Middle name", "মধ্য নাম", "मध्य नाम")


def _weak_parts(words: list[str], compound: int) -> list[int]:
    """Indexes of the name parts whose number weakens the whole name number."""
    if len(words) < 2:
        return []
    bad = RULES.get(compound, _NO_RULE).parts
    return [
        i
        for i, w in enumerate(words)
        if not (i == 0 and w in _HONORIFICS) and reduce_to_single_digit(word_sum(w)) in bad
    ]


def _part_quarrels(words: list[str]) -> list[tuple[int, int]]:
    """Pairs of name parts whose numbers are enemies of each other."""
    roots = [reduce_to_single_digit(word_sum(w)) for w in words]
    return [
        (i, j)
        for i in range(1 if words[0] in _HONORIFICS else 0, len(roots))
        for j in range(i + 1, len(roots))
        if "enemy" in (relation(roots[i], roots[j]), relation(roots[j], roots[i]))
    ]


def _parts(words: list[str], person: Person, lang: str) -> list[NamePartCheck]:
    compound = sum(word_sum(w) for w in words)
    weak = set(_weak_parts(words, compound))
    quarrels = _part_quarrels(words)
    out: list[NamePartCheck] = []
    for i, w in enumerate(words):
        c = word_sum(w)
        root = reduce_to_single_digit(c)
        key, role = _role(words, i, lang)
        rel_m, rel_b = relation(person.mulank, root), relation(person.bhagyank, root)
        notes: list[str] = []
        if i in weak:
            notes.append(
                t3(
                    lang,
                    f"A part in {root} weakens name number {compound}.",
                    f"কোনো অংশ {root} হলে নাম-সংখ্যা {compound} দুর্বল হয়।",
                    f"किसी भाग का {root} होना नामांक {compound} को कमजोर करता है।",
                )
            )
        for a, b in quarrels:
            if i in (a, b):
                other = words[b if i == a else a].title()
                notes.append(
                    t3(
                        lang,
                        f"Its number clashes with “{other}”.",
                        f"“{other}” অংশের সংখ্যার সাথে এর বিরোধ আছে।",
                        f"“{other}” भाग के अंक से इसका विरोध है।",
                    )
                )
        if i in weak or "enemy" in (rel_m, rel_b):
            tone = "bad"
        elif rel_m in ("friend", "same") and rel_b in ("friend", "same"):
            tone = "good"
        else:
            tone = "mid"
        out.append(
            NamePartCheck(
                role_key=key,
                role=role,
                text=w.title(),
                compound=c,
                root=root,
                planet=nt.pick(nt.PLANET.get(root), lang),
                relation_mulank=nt.pick(nt.RELATION[rel_m], lang),
                relation_bhagyank=nt.pick(nt.RELATION[rel_b], lang),
                tone=tone,
                weakens=i in weak,
                notes=notes,
            )
        )
    return out


def _sounds(words: list[str], lang: str) -> tuple[list[NameSoundItem], list[NameSoundItem], int]:
    good, bad, score = evaluate_sound_vibrations(words)
    good_out, bad_out = [], []
    for g in good:
        meta = get_sound_meaning_i18n(g.cluster, lang=lang)
        good_out.append(
            NameSoundItem(
                cluster=g.cluster,
                category=_plain(meta.get("category") or g.category),
                meaning=_native(meta.get("meaning") or g.meaning, lang),
            )
        )
    for b in bad:
        meta = get_sound_meaning_i18n(b.cluster, lang=lang)
        bad_out.append(
            NameSoundItem(
                cluster=b.cluster,
                category=_plain(meta.get("category") or b.category),
                meaning=_native(meta.get("hazard") or b.hazard, lang),
                remedy=_native(meta.get("remedy") or b.remedy, lang),
            )
        )
    return good_out, bad_out, score


def _show(words: list[str], dots: tuple[bool, ...]) -> str:
    """The spelling as people write it, with the dots of "S." or "Dr." kept."""
    return " ".join(w.title() + ("." if d else "") for w, d in zip(words, dots, strict=True))


def _initials(words: list[str]) -> str:
    """The letter the name starts with, plus every single-letter initial."""
    body = words[1:] if len(words) > 1 and words[0] in _HONORIFICS else words
    return "".join(w[0] for i, w in enumerate(body) if w and (i == 0 or len(w) == 1))


# ---------------------------------------------------------------------------
# 4. Close spellings of one word
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Variant:
    word: str
    total: int
    cost: int
    slight: bool  # True when the sound of the word changes a little


# (from, to, cost, changes the sound a little)
_SWAPS: tuple[tuple[str, str, int, bool], ...] = (
    ("A", "AA", 4, False),
    ("AA", "A", 5, False),
    ("I", "EE", 7, False),
    ("EE", "I", 5, False),
    ("I", "Y", 4, False),
    ("Y", "I", 4, False),
    ("T", "TH", 5, False),
    ("TH", "T", 5, False),
    ("D", "DH", 6, False),
    ("DH", "D", 6, False),
    ("K", "C", 5, False),
    ("C", "K", 5, False),
    ("CK", "K", 4, False),
    ("V", "W", 5, False),
    ("W", "V", 5, False),
    ("PH", "F", 5, False),
    ("F", "PH", 5, False),
    ("KS", "X", 6, False),
    ("X", "KS", 6, False),
    ("OO", "U", 4, False),
    ("U", "UU", 9, False),
    ("OY", "OEY", 8, False),
    ("K", "KH", 9, True),
    ("G", "GH", 9, True),
    ("B", "BH", 9, True),
    ("J", "JH", 10, True),
    ("A", "AE", 10, True),
    ("A", "AI", 10, True),
    ("E", "EI", 10, True),
    ("LO", "LHO", 10, True),
    ("NO", "NHO", 10, True),
    ("ASH", "AISH", 10, True),
    ("RUN", "ROUN", 10, True),
)
_DOUBLES = "LMNRST"
_BAD_ENDINGS = ("KK", "TT", "RR", "VV", "WW", "JJ", "IY", "YI", "TM", "UO", "EO")
_BAD_INSIDE = (
    "UO",
    "AEI",
    "AAI",
    "AAY",
    "AAE",
    "IY",
    "YI",
    "YY",
    "EEI",
    "OO",
    "THH",
    "DHH",
    "EEA",
    "EAE",
    "UUA",
    "AUU",
    "EUU",
)


def _looks_natural(cand: str, base: str) -> bool:
    """Rejects spellings nobody would write. Oddities already in the name are allowed."""
    if any(ch * 3 in cand for ch in set(cand)):
        return False
    if len(cand) > 1 and cand[0] == cand[1] and cand[:2] != base[:2] and cand[0] != "A":
        return False
    if any(cand.endswith(e) and not base.endswith(e) for e in _BAD_ENDINGS):
        return False
    if any(b in cand and b not in base for b in _BAD_INSIDE):
        return False
    doubled = len(re.findall(r"(.)\1", cand)) - len(re.findall(r"(.)\1", base))
    if doubled > 2:
        return False
    # A doubled consonant needs a vowel before it, and no third consonant after it.
    for m in re.finditer(r"([B-DF-HJ-NP-TV-XZ])\1", cand):
        if m.group() in base:
            continue
        before = cand[m.start() - 1] if m.start() else ""
        after = cand[m.end()] if m.end() < len(cand) else ""
        if before not in "AEIOUY" or (after and after not in "AEIOUY"):
            return False
    return True


def _edits(word: str, keep_first: bool) -> list[tuple[str, int, bool]]:
    out: list[tuple[str, int, bool]] = []
    for src, dst, cost, slight in _SWAPS:
        i = word.find(src)
        while i != -1:
            nxt = word[i + len(src)] if i + len(src) < len(word) else ""
            prev = word[i - 1] if i else ""
            skip = (
                # already aspirated, part of CH / SH, or part of a longer cluster
                (dst == src + "H" and (nxt == "H" or prev == src))
                or (src == "C" and nxt in ("H", "E", "I", "Y", "K"))
                or (dst == "C" and (nxt in ("H", "E", "I", "Y") or prev == "C"))
                or (
                    src in ("A", "I", "E")
                    and len(src) == 1
                    and len(dst) == 2
                    and (nxt in ("A", "E", "I", "Y") or prev in ("A", "E", "I", "Y"))
                    # Preeya for Priya, Riyaa for Riya and Yaash for Yash are usual spellings.
                    and not (dst == "EE" and nxt == "Y")
                    and not (dst == "AA" and prev == "Y" and nxt not in ("A", "E", "I", "Y"))
                )
                or (src == "Y" and (nxt in ("A", "E", "I", "O", "U") or prev in ("A", "E", "O")))
                or (
                    src == "I"
                    and dst == "Y"
                    and (nxt in ("A", "E", "O", "U") or prev in ("A", "E", "O") or i == 0)
                )
                or (keep_first and i == 0 and dst[0] != src[0])
                or (i == 0 and dst in ("AE", "AI", "EI"))
            )
            if not skip:
                first = 14 if i == 0 and dst[0] != src[0] else 0
                out.append((word[:i] + dst + word[i + len(src) :], cost + first, slight))
            i = word.find(src, i + 1)
    for i, ch in enumerate(word):
        if i and ch in _DOUBLES and word[i - 1] != ch and word[i + 1 : i + 2] != ch:
            out.append((word[: i + 1] + ch + word[i + 1 :], 4, False))
        if i and word[i - 1] == ch and ch not in "AEIOU":
            out.append((word[:i] + word[i + 1 :], 4, False))
    if word[-1] in "AIU":
        out.append((word + "H", 5, False))
    elif word[-1] not in "AEIOUYH":
        out.append((word + "A", 9, True))
        out.append((word + "E", 9, False))
        if word[-1] in "NMRL":
            out.append((word + "H", 8, False))
    elif word[-1] == "H" and word[-2:-1] in ("S", "T", "K", "D", "B", "G"):
        out.append((word + "A", 9, True))  # Harsh -> Harsha
        out.append((word + "E", 9, False))
    if word[-1] == "H" and word[-2:-1] in ("A", "I", "U"):
        out.append((word[:-1], 5, False))
    return out


_NEG_COST = 50
_KEEP_PER_TOTAL = 4


@lru_cache(maxsize=512)
def _variants(word: str, keep_first: bool) -> tuple[Variant, ...]:
    """The word itself and its close spellings, the cheapest few for every total."""
    base_neg = set(find_negative_syllables(word))
    has_dra = "DRA" in word
    seen: dict[str, tuple[int, bool]] = {word: (0, False)}
    frontier = [word]
    for depth in range(3):
        nxt: list[str] = []
        for w in frontier:
            cost, slight = seen[w]
            for cand, c, s in _edits(w, keep_first):
                if not _looks_natural(cand, word) or len(cand) > len(word) + 3:
                    continue
                total = (cost + c + 4 * depth, slight or s)
                if cand not in seen:
                    seen[cand] = total
                    nxt.append(cand)
                elif total < seen[cand] and cand != word:
                    seen[cand] = total
        frontier = nxt[:600]
    by_total: dict[int, list[Variant]] = {}
    for w, (cost, slight) in seen.items():
        neg = set(find_negative_syllables(w))
        # Never bring in a harmful sound. The two sources disagree about DRA, so it is
        # not added either.
        if (neg - base_neg) or ("DRA" in w and not has_dra):
            continue
        extra = 4 if slight else 0
        v = Variant(w, word_sum(w), cost + extra + _NEG_COST * len(neg), slight)
        by_total.setdefault(v.total, []).append(v)
    out: list[Variant] = []
    for group in by_total.values():
        group.sort(key=lambda v: (v.cost, v.word))
        out.extend(group[:_KEEP_PER_TOTAL])
    return tuple(out)


def _combine(
    choices: list[tuple[Variant, ...]], wanted: set[int]
) -> dict[int, list[tuple[int, tuple[Variant, ...]]]]:
    """Cheapest ways to reach each wanted total with one spelling per word."""
    limit = max(wanted, default=0)
    table: dict[int, list[tuple[int, tuple[Variant, ...]]]] = {0: [(0, ())]}
    for options in choices:
        step: dict[int, list[tuple[int, tuple[Variant, ...]]]] = {}
        for total, picks in table.items():
            for v in options:
                t = total + v.total
                if t > limit:
                    continue
                bucket = step.setdefault(t, [])
                bucket.extend((cost + v.cost, (*chosen, v)) for cost, chosen in picks)
        for bucket in step.values():
            bucket.sort(key=lambda x: (x[0], [v.word for v in x[1]]))
            del bucket[8:]
        table = step
    return {t: picks for t, picks in table.items() if t in wanted}


# ---------------------------------------------------------------------------
# 5. Putting it together
# ---------------------------------------------------------------------------


def _changes(old: list[str], new: list[str], lang: str) -> list[NameLetterChange]:
    a, b = Counter("".join(old)), Counter("".join(new))
    out: list[NameLetterChange] = []
    for sign, diff in (("+", b - a), ("-", a - b)):
        for ch in sorted(diff.elements()):
            planet, element = _letter_meta(ch, lang)
            out.append(
                NameLetterChange(
                    letter=ch, sign=sign, value=CHALDEAN_MAP[ch], planet=planet, element=element
                )
            )
    return out


def _digits_in(words: list[str]) -> set[int]:
    """Digits a spelling supplies: its letters (1-8) and its own root (the only way to a 9)."""
    letters = {CHALDEAN_MAP[c] for w in words for c in w}
    return letters | {reduce_to_single_digit(sum(word_sum(w) for w in words))}


def _missing_numbers(person: Person, words: list[str], lang: str) -> list[NameMissingNumber]:
    root = reduce_to_single_digit(sum(word_sum(w) for w in words))
    out: list[NameMissingNumber] = []
    for d in person.missing:
        letters = sorted({c for w in words for c in w if CHALDEAN_MAP[c] == d})
        out.append(
            NameMissingNumber(
                digit=d,
                planet=nt.pick(nt.PLANET.get(d), lang),
                effect=nt.pick(_MISSING[d], lang),
                letters=[c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if CHALDEAN_MAP[c] == d],
                supplied_by=letters,
                supplied=bool(letters) or root == d,
            )
        )
    return out


def _spelling_warnings(old: list[str], new: list[str], person: Person, lang: str) -> list[str]:
    out: list[str] = []
    joined_old, joined_new = "".join(old), "".join(new)
    if (
        joined_new.count("E") + joined_new.count("I")
        > joined_old.count("E") + joined_old.count("I")
        and "EE" in joined_new
    ):
        out.append(
            t3(
                lang,
                "Adds E. If Venus is weak in your chart, choose another spelling.",
                "এতে E বাড়ছে। কুণ্ডলীতে শুক্র দুর্বল হলে অন্য বানান নিন।",
                "इसमें E बढ़ता है। कुंडली में शुक्र कमजोर हो तो दूसरी वर्तनी चुनें।",
            )
        )
    if joined_new.count("A") > joined_old.count("A") and old[0][:1] == "A":
        out.append(
            t3(
                lang,
                "Changes a name that starts with A. If Mercury is afflicted, check your chart first.",
                "A দিয়ে শুরু নামের বানান বদলাচ্ছে। বুধ পীড়িত হলে আগে কুণ্ডলী দেখে নিন।",
                "A से शुरू नाम की वर्तनी बदल रही है। बुध पीड़ित हो तो पहले कुंडली देखें।",
            )
        )
    body = [w for w in new if w not in _HONORIFICS and len(w) > 1]
    old_body = [w for w in old if w not in _HONORIFICS and len(w) > 1]
    pattern = r"^[AEIOU][B-DF-HJ-NP-TV-Z]{2}"
    if body and re.match(pattern, body[0]) and not (old_body and re.match(pattern, old_body[0])):
        out.append(
            t3(
                lang,
                "A vowel followed by two consonants can mean career restarts before age 28.",
                "স্বরবর্ণের পরে দুটি ব্যঞ্জনবর্ণ থাকলে 28 বছরের আগে পেশায় বারবার বদল আসতে পারে।",
                "स्वर के बाद दो व्यंजन हों तो 28 वर्ष से पहले करियर में बार-बार बदलाव आ सकता है।",
            )
        )
    left = find_negative_syllables(new)
    if left:
        out.append(
            t3(
                lang,
                f"The harmful sound {', '.join(left)} is still in this spelling.",
                f"এই বানানেও {', '.join(left)} ধ্বনি থেকে যাচ্ছে।",
                f"इस वर्तनी में भी {', '.join(left)} ध्वनि बनी रहती है।",
            )
        )
    return out


def _sound_text(old: list[str], new: list[str], slight: bool, lang: str) -> str:
    before, after = find_negative_syllables(old), find_negative_syllables(new)
    gone = [s for s in before if s not in after]
    bits: list[str] = []
    if gone:
        bits.append(
            t3(
                lang,
                f"Breaks the harmful sound {', '.join(gone)}.",
                f"ক্ষতিকর ধ্বনি {', '.join(gone)} ভেঙে যায়।",
                f"हानिकारक ध्वनि {', '.join(gone)} टूट जाती है।",
            )
        )
    elif not after:
        bits.append(
            t3(
                lang,
                "Has no harmful sound.",
                "কোনো ক্ষতিকর ধ্বনি নেই।",
                "कोई हानिकारक ध्वनि नहीं है।",
            )
        )
    if old != new:
        bits.append(
            t3(
                lang,
                "The name is said almost the same way."
                if slight
                else "The name is said the same way.",
                "উচ্চারণ প্রায় একই থাকে।" if slight else "উচ্চারণ একই থাকে।",
                "उच्चारण लगभग वही रहता है।" if slight else "उच्चारण वही रहता है।",
            )
        )
    return " ".join(bits)


def _suggestion(
    old: list[str],
    new: list[str],
    slight: bool,
    person: Person,
    lang: str,
    dots: tuple[bool, ...],
) -> NameCorrectionSuggestion:
    compound = sum(word_sum(w) for w in new)
    check = _number_check(compound, person, _initials(new), lang)
    title, meaning, _ = compound_text(compound, lang)
    good, bad, score = _sounds(new, lang)
    changes = _changes(old, new, lang)
    before, after = find_negative_syllables(old), [b.cluster for b in bad]
    gained = _digits_in(new) - _digits_in(old)
    unchanged = old == new
    return NameCorrectionSuggestion(
        suggested_spelling=_show(new, dots),
        added_letters=[c.letter for c in changes if c.sign == "+"],
        new_compound=compound,
        new_single_digit=check.root,
        compound_title=title,
        compound_quality=check.quality,
        sound_harmony=_sound_text(old, new, slight, lang),
        why_auspicious=" ".join([*check.reasons, meaning]),
        is_current=unchanged,
        removed_letters=[c.letter for c in changes if c.sign == "-"],
        changes=changes,
        letters=_tiles(new, lang),
        parts=_parts(new, person, lang),
        number_check=check,
        compound_meaning=meaning,
        sound_score=score,
        good_sounds=[g.cluster for g in good],
        broken_syllables=[s for s in before if s not in after],
        remaining_syllables=after,
        fills_missing=[d for d in person.missing if d in gained],
        same_pronunciation=not slight,
        pronunciation_label=t3(
            lang,
            "Almost the same pronunciation" if slight else "Same pronunciation",
            "উচ্চারণ প্রায় একই" if slight else "উচ্চারণ একই",
            "उच्चारण लगभग समान" if slight else "उच्चारण समान",
        ),
        warnings=[] if unchanged else _spelling_warnings(old, new, person, lang),
    )


def _audit(words: list[str], person: Person, lang: str, dots: tuple[bool, ...]) -> NameAudit:
    compound = sum(word_sum(w) for w in words)
    root = reduce_to_single_digit(compound)
    title, meaning, _ = compound_text(compound, lang)
    check = _number_check(compound, person, _initials(words), lang)
    good, bad, score = _sounds(words, lang)
    parts = _parts(words, person, lang)
    weak = [p.text for p in parts if p.weakens]

    if check.status == "blocked" or (check.status == "caution" and bad):
        key = "change"
        verdict = t3(lang, "A change is advised", "বানান বদলানো ভালো", "वर्तनी बदलना उचित है")
    elif check.status == "caution" or bad or weak:
        key = "improve"
        verdict = t3(lang, "Can be improved", "আরও ভালো করা যায়", "और बेहतर हो सकता है")
    else:
        key = "keep"
        verdict = t3(lang, "Good as it is", "এখন যেমন আছে, ভালোই আছে", "जैसा है, अच्छा है")

    reasons = list(check.reasons)
    if bad:
        found = ", ".join(b.cluster for b in bad)
        reasons.append(
            t3(
                lang,
                f"Harmful sound in the name: {found}",
                f"নামে ক্ষতিকর ধ্বনি আছে: {found}",
                f"नाम में हानिकारक ध्वनि है: {found}",
            )
        )
    if weak:
        names = ", ".join(weak)
        reasons.append(
            t3(
                lang,
                f"This part weakens the name number: {names}",
                f"এই অংশ নাম-সংখ্যাকে দুর্বল করে: {names}",
                f"यह भाग नामांक को कमजोर करता है: {names}",
            )
        )
    notes: list[str] = []
    if any("DRA" in w for w in words):
        notes.append(
            t3(
                lang,
                "Traditions differ about the sound DRA: one counts it as a sound of authority, another says to avoid it.",
                "DRA ধ্বনি নিয়ে দুই মত আছে: এক মতে এটি কর্তৃত্বের ধ্বনি, অন্য মতে এড়িয়ে চলা ভালো।",
                "DRA ध्वनि पर दो मत हैं: एक इसे अधिकार की ध्वनि मानता है, दूसरा इससे बचने को कहता है।",
            )
        )
    return NameAudit(
        spelling=_show(words, dots),
        letters=_tiles(words, lang),
        compound=compound,
        root=root,
        planet=nt.pick(nt.PLANET.get(root), lang),
        compound_title=title,
        compound_meaning=meaning,
        number_check=check,
        relation_mulank=nt.pick(nt.RELATION[relation(person.mulank, root)], lang),
        relation_bhagyank=nt.pick(nt.RELATION[relation(person.bhagyank, root)], lang),
        parts=parts,
        sound_score=score,
        good_sounds=good,
        bad_sounds=bad,
        notes=notes,
        verdict_key=key,
        verdict=verdict,
        reasons=reasons,
    )


def _sutras(
    name: str, words: list[str], person: Person, birth_date: str, calling: int, lang: str
) -> list[NameSutraItem]:
    body = words[1:] if len(words) > 1 and words[0] in _HONORIFICS else words
    if not body:
        return []
    active, _ = evaluate_master_sutras(
        full_name=" ".join(words) or name,
        first_char=body[0][0],
        clean_first_name=body[0],
        birth_date_str=birth_date,
        calling_names_count=calling,
        mulank=person.mulank,
        bhagyank=person.bhagyank,
    )
    out = []
    for s in active:
        guide = s.actionable_guidance
        if lang != "bn":
            tr = _SUTRA_GUIDANCE_I18N.get(guide)
            guide = (tr[0] if lang == "en" else tr[1]) if tr else ""
        out.append(
            NameSutraItem(
                id=s.sutra_id,
                title=nt.pick(_SUTRA_TITLE[s.sutra_id], lang),
                text=_native(t3(lang, s.english_sutra, s.bengali_sutra, s.hindi_sutra), lang),
                guidance=_native(guide, lang),
                tone="good" if s.manifestation_severity == "high_blessing" else "caution",
                about_spelling=s.sutra_id in (3, 4, 7, 11, 13),
            )
        )
    return out


def _first_letter(words: list[str], lang: str) -> LetterSoundProfile | None:
    body = words[1:] if len(words) > 1 and words[0] in _HONORIFICS else words
    if not body:
        return None
    ch = body[0][0]
    prof = get_letter_profile_i18n(ch, lang=lang)
    return LetterSoundProfile(
        letter=ch,
        value=CHALDEAN_MAP[ch],
        ruling_graha=_plain(prof.get("ruling_graha", "")),
        sound_element=_plain(prof.get("sound_element", "")),
        archetype_title=_plain(prof.get("archetype_title", "")),
        personality_vibration=_native(prof.get("personality_traits", ""), lang),
        vastu_bedroom_rule=_native(prof.get("vastu_bedroom_rule", ""), lang),
        seating_posture_rule=_native(prof.get("seating_posture_rule", ""), lang),
        health_tendency=_native(prof.get("health_tendency", ""), lang),
        progeny_family_rule=_native(prof.get("progeny_family_rule", ""), lang),
        behavioral_quirks=_native(prof.get("behavioral_quirks", ""), lang),
        correction_warning=_native(prof.get("correction_warning", ""), lang),
        direction_affinity=_plain(prof.get("direction_affinity", "")),
    )


def _steps(lang: str) -> list[str]:
    rows: tuple[T, ...] = (
        (
            "Pick one spelling and stay with it. Do not switch between several.",
            "একটি বানান বেছে নিন এবং সেটিতেই থাকুন। বারবার বদলাবেন না।",
            "एक वर्तनी चुनें और उसी पर टिके रहें। बार-बार न बदलें।",
        ),
        (
            "Before you change it, have Mercury and Venus checked in your birth chart.",
            "বদলানোর আগে জন্মকুণ্ডলীতে বুধ ও শুক্রের অবস্থান দেখিয়ে নিন।",
            "बदलने से पहले जन्मकुंडली में बुध और शुक्र की स्थिति दिखा लें।",
        ),
        (
            "For 43 mornings in a row, write the new spelling 21 times in red ink on plain white paper.",
            "টানা 43 দিন সকালে সাদা কাগজে লাল কালিতে নতুন বানানটি 21 বার লিখুন।",
            "लगातार 43 दिन सुबह सादे सफेद कागज पर लाल स्याही से नई वर्तनी 21 बार लिखें।",
        ),
        (
            "Use it first on social media, email signature and visiting card.",
            "আগে সোশ্যাল মিডিয়া, ইমেইল সিগনেচার ও ভিজিটিং কার্ডে ব্যবহার করুন।",
            "पहले सोशल मीडिया, ईमेल सिग्नेचर और विज़िटिंग कार्ड पर इस्तेमाल करें।",
        ),
        (
            "Sign with the same spelling and initials everywhere. An initial also counts in the name number.",
            "সব জায়গায় একই বানান ও আদ্যক্ষর দিয়ে সই করুন। আদ্যক্ষরও নাম-সংখ্যায় গোনা হয়।",
            "हर जगह एक ही वर्तनी और प्रथमाक्षर से हस्ताक्षर करें। प्रथमाक्षर भी नामांक में गिना जाता है।",
        ),
        (
            "Let everyone call you by one name. Many calling names slow down a career.",
            "সবাই যেন আপনাকে একটি নামেই ডাকে। অনেক ডাকনাম কর্মজীবনের গতি কমায়।",
            "सभी आपको एक ही नाम से पुकारें। कई पुकार नाम करियर की गति घटाते हैं।",
        ),
        (
            "Change bank, ID and certificates only later, by the legal process.",
            "ব্যাংক, পরিচয়পত্র ও সার্টিফিকেট পরে, আইনি নিয়ম মেনে বদলাবেন।",
            "बैंक, पहचान पत्र और प्रमाणपत्र बाद में, कानूनी प्रक्रिया से बदलें।",
        ),
    )
    return [nt.pick(r, lang) for r in rows]


def _person(mulank: int, bhagyank: int, birth_date: str | None) -> tuple[Person, str]:
    """The birth date, when given, decides both numbers; a wrong pair sent with it is ignored."""
    if birth_date:
        try:
            d = date.fromisoformat(birth_date)
        except ValueError:
            d = None
        if d:
            iso = d.isoformat()
            m, b = calculate_mulank(d.day), calculate_bhagyank(iso)
            grid = calculate_vedic_numerology(iso, m, b)
            missing = tuple(sorted(x["digit"] for x in grid["missing_numbers"]))
            return Person(m, b, d.day, missing), iso
    return Person(mulank, bhagyank), ""


def _read_name(name: str) -> tuple[list[str], tuple[bool, ...]]:
    """The words of the name in capital English letters, and which had a dot after them.

    Accents are dropped (José -> JOSE) and an apostrophe joins (D'Souza -> DSOUZA). A name in
    Bengali or Hindi letters is turned into English letters by sound.
    """
    flat = "".join(
        c for c in unicodedata.normalize("NFKD", name) if not ("\u0300" <= c <= "\u036f")
    )
    flat = re.sub(r"(?<=[A-Za-z])['\u2019`](?=[A-Za-z])", "", flat)
    found = re.findall(r"([A-Za-z]+)(\.?)", flat)
    if found:
        return [w.upper() for w, _ in found], tuple(bool(d) for _, d in found)
    words = [w for w in (_indic_to_latin_phonetic(p) for p in name.split()) if w]
    return words, tuple(False for _ in words)


def _mutable(words: list[str], mode: str) -> set[int]:
    body = [
        i
        for i, w in enumerate(words)
        if len(w) > 1 and not (i == 0 and w in _HONORIFICS and len(words) > 1)
    ]
    if not body:
        return set()
    if mode == "first_name":
        return {body[0]}
    if mode == "surname":
        return {body[-1]} if len(body) > 1 else {body[0]}
    return set(body)


def _search(
    words: list[str], person: Person, mode: str, target: int | None, lang: str
) -> list[tuple[list[str], bool]]:
    """Best new spellings, most suitable first."""
    free = _mutable(words, mode)
    if not free:
        return []
    keep_first = mode != "full_auto"
    first_free = min(free)
    choices: list[tuple[Variant, ...]] = []
    for i, w in enumerate(words):
        if i not in free:
            choices.append((Variant(w, word_sum(w), 0, False),))
            continue
        options = _variants(w, keep_first)
        if i != first_free:
            # The first name is the usual one to change; the rest only when it helps.
            options = tuple(
                v if v.word == w else Variant(v.word, v.total, v.cost + 6, v.slight)
                for v in options
            )
        choices.append(options)

    status: dict[int, Status] = {}
    initials = _initials(words)
    for n in TARGETS:
        status[n] = check_number(n, person, initials, lang)[0]
    if target:
        status[target] = check_number(target, person, initials, lang)[0]
    wanted = {n for n, s in status.items() if s != "blocked"}
    old_digits, joined_old = _digits_in(words), "".join(words)

    scored: list[tuple[int, int, list[str], bool]] = []
    for total, picks in _combine(choices, wanted).items():
        for cost, chosen in picks:
            new = [v.word for v in chosen]
            if new == words:
                continue
            # The first letter may have changed, so the check is repeated on the spelling.
            st = check_number(total, person, _initials(new), lang)[0]
            if st == "blocked":
                continue
            score = {"best": 60, "safe": 44, "caution": 0}[st] - cost
            score += 8 if total in PRIME else 0
            score -= 9 * len(_weak_parts(new, total))
            score -= 3 * len(_part_quarrels(new))
            score += 4 * len((_digits_in(new) - old_digits) & set(person.missing))
            joined = "".join(new)
            a, b = Counter(joined_old), Counter(joined)
            score -= 6 * max(0, (a - b).total() + (b - a).total() - 3)
            if "EE" in joined and joined.count("E") > joined_old.count("E"):
                score -= 6
            if target and total == target:
                score += 500
            scored.append((score, total, new, any(v.slight for v in chosen)))
    scored.sort(key=lambda x: (-x[0], x[1], x[2]))

    out: list[tuple[list[str], bool]] = []
    per_total: Counter[int] = Counter()
    seen_forms: set[tuple[int, str]] = set()
    top = max((x[0] - (500 if x[1] == target else 0) for x in scored), default=0)
    for score, total, new, slight in scored:
        cap = 3 if total == target else 2
        # "Samyraan" is not a second choice beside "Samiraan".
        form = (total, " ".join(new).replace("Y", "I"))
        if per_total[total] >= cap or form in seen_forms:
            continue
        # After a few good spellings, do not fill the list with far weaker ones.
        if len(out) >= 3 and score < top - 40:
            break
        seen_forms.add(form)
        per_total[total] += 1
        out.append((new, slight))
        if len(out) == MAX_SUGGESTIONS:
            break
    return out


def build_name_correction(
    name: str,
    mulank: int,
    bhagyank: int,
    *,
    target_compound: int | None = None,
    language: str = "bn",
    birth_date: str | None = None,
    calling_names_count: int = 1,
    correction_mode: str = "full_auto",
) -> NameCorrectionResponse:
    lang = get_lang(language)
    person, iso = _person(mulank, bhagyank, birth_date)

    words, dots = _read_name(name)
    notice = ""
    if not re.search(r"[A-Za-z]", name) or re.search(r"[\u0900-\u09FF]", name):
        notice = t3(
            lang,
            "The result depends on the English letters. Enter the name as it is spelled in your documents.",
            "ফল ইংরেজি অক্ষরের উপর নির্ভর করে। নথিতে যে বানান আছে সেটি ইংরেজিতে লিখুন।",
            "फल अंग्रेज़ी अक्षरों पर निर्भर करता है। दस्तावेज़ों वाली वर्तनी अंग्रेज़ी में लिखें।",
        )
    if not words:
        raise ValueError(
            t3(
                lang,
                "Please enter a name with letters.",
                "অনুগ্রহ করে অক্ষর দিয়ে নাম লিখুন।",
                "कृपया अक्षरों में नाम लिखें।",
            )
        )

    audit = _audit(words, person, lang, dots)
    initials = _initials(words)
    guide = [_number_check(n, person, initials, lang) for n in TARGETS]

    target, target_notice = target_compound, ""
    if target is not None:
        tc = _number_check(target, person, initials, lang)
        if tc.status == "blocked":
            why = " ".join(tc.reasons)
            target_notice = t3(
                lang,
                f"Number {target} is not used for you. {why} Suitable numbers are shown instead.",
                f"আপনার জন্য {target} সংখ্যা নেওয়া হয়নি। {why} তার বদলে মানানসই সংখ্যা দেখানো হলো।",
                f"आपके लिए अंक {target} नहीं लिया गया। {why} इसके बजाय अनुकूल अंक दिखाए गए हैं।",
            )
            target = None

    found = _search(words, person, correction_mode, target, lang)
    suggestions: list[NameCorrectionSuggestion] = []
    if (
        audit.verdict_key == "keep"
        and audit.compound in TARGETS
        and target in (None, audit.compound)
    ):
        suggestions.append(_suggestion(words, words, False, person, lang, dots))
    for new, slight in found:
        if len(suggestions) == MAX_SUGGESTIONS:
            break
        suggestions.append(_suggestion(words, new, slight, person, lang, dots))
    if (
        suggestions
        and target is not None
        and not any(s.new_compound == target for s in suggestions)
    ):
        target_notice = t3(
            lang,
            f"No natural spelling of this name comes to {target}. The nearest suitable numbers are shown.",
            f"এই নামের কোনো স্বাভাবিক বানানে {target} আসে না। কাছাকাছি মানানসই সংখ্যা দেখানো হলো।",
            f"इस नाम की किसी स्वाभाविक वर्तनी में {target} नहीं आता। पास के अनुकूल अंक दिखाए गए हैं।",
        )

    if not suggestions:
        target_notice = " ".join(
            x
            for x in (
                target_notice,
                t3(
                    lang,
                    "No natural spelling of this name reaches a number that suits you. Try changing another part, or add or drop a middle name.",
                    "এই নামের কোনো স্বাভাবিক বানানে আপনার উপযুক্ত সংখ্যা আসে না। নামের অন্য অংশ বদলে দেখুন, অথবা মধ্য নাম যোগ বা বাদ দিয়ে দেখুন।",
                    "इस नाम की कोई स्वाभाविक वर्तनी आपके अनुकूल अंक तक नहीं पहुँचती। नाम का दूसरा भाग बदलकर देखें, या मध्य नाम जोड़कर या हटाकर देखें।",
                ),
            )
            if x
        )

    steps = _steps(lang)
    return NameCorrectionResponse(
        original_name=name,
        original_compound=audit.compound,
        original_quality=audit.number_check.quality,
        negative_syllables=[b.cluster for b in audit.bad_sounds],
        suggestions=suggestions,
        general_guidance=" ".join(steps),
        mulank=person.mulank,
        bhagyank=person.bhagyank,
        birth_date=iso or None,
        correction_mode=correction_mode,
        audit=audit,
        sutras=_sutras(name, words, person, iso, calling_names_count, lang),
        missing_numbers=_missing_numbers(person, words, lang),
        number_guide=guide,
        target_notice=target_notice or None,
        notice=notice or None,
        activation_steps=steps,
        first_letter=_first_letter(words, lang),
    )
