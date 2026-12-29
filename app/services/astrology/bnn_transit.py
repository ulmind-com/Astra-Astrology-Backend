"""Bhrigu Nandi Nadi transit rules, read on one person's birth (D1) chart.

Every rule here needs a link between a transiting planet and something in the
person's own chart: a natal planet, the Lagna, a house or a house lord. A
transiting planet merely being in a sign (Jupiter in Leo, Saturn in Pisces) is
the same for everybody, so it never fires alone; it only adds to a link.

Links are BNN sign links: same sign, 5th/9th (trine) and 7th (opposition).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from app.services.astrology.gochar import (
    _ORDINALS_HI_IN,
    _SIGN_LORDS,
    _planet_loc,
    _sign_loc,
    house_name,
    house_ordinal,
)
from app.services.astrology.siddh_sutras import NATAL_PLANETS, PLANET_BN_GENITIVE, PLANET_LOCAL

STRONG = frozenset({1, 5, 7, 9})
TRINE = frozenset({1, 5, 9})
OVER = frozenset({1})
PROMISE = frozenset({1, 2, 3, 5, 7, 9, 11})  # natal Jupiter to Sun/Venus: children
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu")
STAR = 360.0 / 27.0
LAGNA = ("Lagna", "লগ্ন", "लग्न")

Tri = tuple[str, str, str]


def pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def join_and(items: Iterable[str], lang: str) -> str:
    parts = [p for p in items if p]
    if len(parts) < 2:
        return "".join(parts)
    return ", ".join(parts[:-1]) + pick(lang, " and ", " ও ", " और ") + parts[-1]


def planet(name: str, lang: str) -> str:
    return pick(lang, *PLANET_LOCAL[name])


def _read(p: Any, key: str) -> Any:
    return p.get(key) if isinstance(p, dict) else getattr(p, key, None)


def _sign(value: Any) -> int:
    try:
        n = int(value or 0)
    except (TypeError, ValueError):
        return 0
    return n if 1 <= n <= 12 else 0


def _degree(value: Any) -> float | None:
    try:
        return None if value is None else float(value) % 30.0
    except (TypeError, ValueError):
        return None


class BirthChart:
    """The D1 facts the transit rules need. Anything missing stays missing."""

    def __init__(self, d1_planets: Iterable[Any] | None, gender: str | None, asc_sign: int = 0) -> None:
        self.sex = gender if gender in ("male", "female") else "other"
        self.asc = _sign(asc_sign)
        self.signs: dict[str, int] = {}
        self.degrees: dict[str, float] = {}
        self.retro: set[str] = set()
        for p in d1_planets or []:
            name, sign = _read(p, "name"), _sign(_read(p, "sign_num"))
            if not sign:
                continue
            if name == "Asc":
                self.asc = self.asc or sign
            elif name in NATAL_PLANETS:
                self.signs[name] = sign
                degree = _degree(_read(p, "degree_in_sign"))
                if degree is None:
                    degree = _degree(_read(p, "degree"))
                if degree is not None:
                    self.degrees[name] = degree
                if _read(p, "is_retrograde"):
                    self.retro.add(name)

    @property
    def spouse(self) -> tuple[str, ...]:
        """BNN: Venus is the wife in a man's chart, Mars the husband in a woman's."""
        return {"male": ("Venus",), "female": ("Mars",)}.get(self.sex, ("Venus", "Mars"))

    def house(self, sign: int) -> int:
        return (sign - self.asc) % 12 + 1 if self.asc and sign else 0

    def house_of(self, name: str) -> int:
        return self.house(self.signs.get(name, 0))

    def sign_of_house(self, house: int) -> int:
        return (self.asc + house - 2) % 12 + 1 if self.asc else 0

    def lord(self, house: int) -> str:
        return _SIGN_LORDS[self.sign_of_house(house)] if self.asc else ""

    def houses_ruled(self, name: str) -> list[int]:
        return [h for h in range(1, 13) if self.lord(h) == name] if self.asc else []

    def link(self, transit_sign: int, name: str, allowed: frozenset[int] = STRONG) -> int:
        """Sign distance from the natal planet (or Lagna) to the transit, 0 when not linked."""
        natal = self.asc if name == "Lagna" else self.signs.get(name, 0)
        if not transit_sign or not natal:
            return 0
        distance = (transit_sign - natal) % 12 + 1
        return distance if distance in allowed else 0

    def linked(self, a: str, b: str, allowed: frozenset[int] = STRONG) -> bool:
        return a != b and b in self.signs and bool(self.link(self.signs[b], a, allowed))

    def beside(self, name: str, allowed: frozenset[int] = OVER) -> list[str]:
        return [p for p in NATAL_PLANETS if self.linked(name, p, allowed)]

    def star(self, name: str) -> int | None:
        if name not in self.signs or name not in self.degrees:
            return None
        return int(((self.signs[name] - 1) * 30 + self.degrees[name]) / STAR) % 27


# --------------------------------------------------------------------- wording


def in_house(house: int, lang: str) -> str:
    """"in the 7th house", "৭ম ভাবে", "सातवें भाव में"."""
    return pick(
        lang, f"in the {house_ordinal(house, 'en')} house", f"{house_ordinal(house, 'bn')} ভাবে",
        f"{_ORDINALS_HI_IN[house]} भाव में",
    )


def of_houses(houses: Iterable[int], lang: str) -> str:
    """"1st and 8th", "১ম ও ৮ম", "पहले और आठवें"."""
    return join_and((_ORDINALS_HI_IN[h] if lang == "hi" else house_ordinal(h, lang) for h in houses), lang)


def natal_label(name: str, lang: str) -> str:
    if name == "Lagna":
        return pick(lang, *LAGNA)
    return pick(lang, "Natal ", "জন্ম ", "जन्म ") + planet(name, lang)


def relation_tag(distance: int, lang: str) -> str:
    if distance == 1:
        return pick(lang, "conjunction", "যুতি", "युति")
    if distance == 7:
        return pick(lang, "1/7", "১/৭ সমসপ্তম", "1/7 समसप्तक")
    return pick(lang, "5/9", "৫/৯ ত্রিকোণ", "5/9 त्रिकोण")


def _where(chart: BirthChart, name: str, lang: str) -> str:
    """The natal planet with its own house: what makes the sentence this person's."""
    if name == "Lagna":
        return pick(lang, "your Lagna", "আপনার লগ্নের", "आपके लग्न")
    house = chart.house_of(name)
    p = PLANET_BN_GENITIVE[name] if lang == "bn" else planet(name, lang)
    if not house:
        return pick(lang, f"natal {p}", f"জন্মকালীন {p}", f"जन्मकालीन {p}")
    return pick(
        lang, f"natal {p} in your {house_ordinal(house, 'en')} house",
        f"{house_ordinal(house, 'bn')} ভাবে থাকা জন্মকালীন {p}",
        f"{_ORDINALS_HI_IN[house]} भाव के जन्मकालीन {p}",
    )


def touches(chart: BirthChart, transit: str, targets: Iterable[tuple[str, int]], lang: str) -> str:
    """"Jupiter is passing over natal Venus in your 7th house and is in trine to ..." (no full stop)."""
    parts = []
    for name, distance in targets:
        where = _where(chart, name, lang)
        if distance == 1:
            parts.append(pick(lang, f"is passing over {where}", f"{where} ওপর দিয়ে যাচ্ছে", f"{where} के ऊपर से गुजर रहा है"))
        elif distance == 7:
            parts.append(pick(lang, f"is opposite {where}", f"{where} ঠিক সামনে আছে", f"{where} के ठीक सामने है"))
        else:
            parts.append(pick(lang, f"is in trine to {where}", f"{where} ত্রিকোণে আছে", f"{where} से त्रिकोण में है"))
    joined = pick(lang, " and ", " এবং ", " और ").join(parts)
    return f"{planet(transit, lang)} {joined}"


def moving_through(chart: BirthChart, transit: str, sign: int, lang: str) -> str:
    house = chart.house(sign)
    return pick(
        lang,
        f"{transit} is moving through your {house_ordinal(house, 'en')} house ({_sign_loc(sign, 'en')})",
        f"{planet(transit, 'bn')} আপনার {house_ordinal(house, 'bn')} ভাবে ({_sign_loc(sign, 'bn')}) চলছে",
        f"{planet(transit, 'hi')} आपके {_ORDINALS_HI_IN[house]} भाव ({_sign_loc(sign, 'hi')}) में चल रहा है",
    )


def natal_context(chart: BirthChart, name: str, lang: str) -> str:
    """One sentence on what this natal planet is in this person's chart."""
    house = chart.house_of(name)
    if not house:
        return ""
    ruled = chart.houses_ruled(name)
    beside = chart.beside(name)
    trine = [] if beside else chart.beside(name, frozenset({5, 9}))
    others = join_and((planet(p, lang) for p in beside or trine), lang)
    p = planet(name, lang)
    if lang == "bn":
        out = [f"আপনার কুণ্ডলীতে {p} {in_house(house, lang)}"]
        if ruled:
            out.append(f"{of_houses(ruled, lang)} ভাবের অধিপতি")
        if others:
            out.append(f"সাথে {others}" if beside else f"ত্রিকোণে {others}")
        return ", ".join(out) + "।"
    if lang == "hi":
        out = [f"आपकी कुंडली में {p} {in_house(house, lang)} है"]
        if ruled:
            out.append(f"{of_houses(ruled, lang)} भाव का स्वामी है")
        if others:
            out.append(f"{others} के साथ है" if beside else f"{others} से त्रिकोण में है")
        return ", ".join(out) + "।"
    more = []
    if ruled:
        more.append(f"rules the {of_houses(ruled, lang)}")
    if others:
        more.append(f"sits with {others}" if beside else f"is in trine to {others}")
    lead = f"In your chart {p} is {in_house(house, lang)}"
    if not more:
        return f"{lead}."
    return f"{lead}{',' if len(more) > 1 else ' and'} {' and '.join(more)}."


# ---------------------------------------------------------------------- events

EVENT_TITLES: dict[str, Tri] = {
    "marriage": ("Marriage / Relationship", "বিবাহ ও সম্পর্ক", "विवाह एवं संबंध"),
    "childbirth": ("Childbirth / Family Growth", "সন্তান ও পরিবার বৃদ্ধি", "संतान प्राप्ति एवं परिवार"),
    "job": ("Job & Promotion", "চাকরি ও পদোন্নতি", "नौकरी और पदोन्नति"),
    "karma_star": ("Big Career Change", "কর্মজীবনে বড় পরিবর্তন", "करियर में बड़ा बदलाव"),
    "work_pressure": ("Work Pressure Today", "আজ কাজের চাপ", "आज कार्य का दबाव"),
    "property": ("Property & Vehicle", "সম্পত্তি ও বাহন", "संपत्ति एवं वाहन"),
    "construction_hold": ("Hold New Construction", "নতুন নির্মাণ এখন নয়", "नया निर्माण अभी नहीं"),
    "home_shift": ("Residence & Home Change", "বাসস্থান পরিবর্তন ও গৃহপ্রবেশ", "निवास परिवर्तन एवं गृह प्रवेश"),
    "restless": ("Restlessness at Home", "ঘরে মন না টেকা", "घर में मन न लगना"),
    "wealth": ("Sudden Wealth Gain", "আকস্মিক ধনলাভ", "अचानक धन लाभ"),
    "health": ("Health & Surgery Care", "স্বাস্থ্য ও অস্ত্রোপচার সতর্কতা", "स्वास्थ्य एवं सर्जरी सावधानी"),
    "blood": ("Blood & Hormonal Care", "রক্ত ও হরমোন সতর্কতা", "रक्त एवं हार्मोन सावधानी"),
    "foreign": ("Foreign Travel & Visa", "বিদেশ যাত্রা ও ভিসা", "विदेश यात्रा एवं वीज़ा"),
    "visa_boost": ("Foreign Documentation & Visa", "বিদেশি নথি ও ভিসা অনুমোদন", "विदेश दस्तावेज़ व वीज़ा प्रगति"),
    "legal": ("Legal Relief & Protection", "আইনি সুরক্ষা ও নিষ্পত্তি", "कानूनी राहत एवं सुरक्षा"),
    "trust": ("Care with Close Associates", "ঘনিষ্ঠজনে সতর্কতা", "करीबी लोगों से सावधानी"),
    "vakri_love": ("Unfinished Karma / Ex-Partner", "পূর্ব-কর্ম ও প্রাক্তন সংযোগ", "पूर्व-कर्म एवं पुराने संबंध"),
    "vakri": ("Pending Karma Fulfillment", "বকেয়া পূর্ব-কর্ম ফল", "लंबित पूर्व-कर्म फल"),
}
EVENT_CATEGORY = {
    "marriage": "marriage", "childbirth": "childbirth", "job": "career", "karma_star": "career",
    "work_pressure": "career", "property": "property", "construction_hold": "property",
    "home_shift": "property", "restless": "property", "wealth": "wealth", "health": "health",
    "blood": "health", "foreign": "foreign", "visa_boost": "foreign", "legal": "legal",
    "trust": "wealth", "vakri_love": "marriage",
}
CARE_EVENTS = frozenset({"health", "blood", "construction_hold", "restless", "trust", "work_pressure"})

# A planet that was retrograde at birth holds unfinished matters of its own kind.
VAKRI: dict[str, tuple[str, Tri]] = {
    "Mars": ("property", (
        "unfinished matters with a younger brother, land or an old quarrel come back; keep anger in check and settle them",
        "ছোট ভাই, জমি বা পুরোনো বিবাদের অসমাপ্ত বিষয় ফিরে আসে; রাগ সামলে মিটিয়ে নিন",
        "छोटे भाई, भूमि या पुराने विवाद के अधूरे विषय लौटते हैं; क्रोध पर नियंत्रण रखकर सुलझा लें",
    )),
    "Mercury": ("career", (
        "an old business partner or client, pending papers and dues, or a broken-off study return; clear misunderstandings",
        "পুরোনো ব্যবসায়িক সঙ্গী বা গ্রাহক, বকেয়া কাগজ ও পাওনা, বা মাঝপথে থামা পড়াশোনা ফিরে আসে; ভুল বোঝাবুঝি মিটিয়ে নিন",
        "पुराने व्यापारिक साथी या ग्राहक, लंबित कागज़ व बकाया, या बीच में छूटी पढ़ाई लौटती है; गलतफहमी दूर करें",
    )),
    "Jupiter": ("childbirth", (
        "matters of children, a teacher or father, or a study left midway open again and can be completed",
        "সন্তান, শিক্ষক বা পিতার বিষয়, কিংবা মাঝপথে থামা শিক্ষা আবার শুরু হয় ও শেষ করা যায়",
        "संतान, गुरु या पिता के विषय, या बीच में छूटी शिक्षा फिर शुरू होकर पूरी हो सकती है",
    )),
    "Venus": ("marriage", (
        "an old attachment, unmet expectations or overspending come up again; respect and patience settle them",
        "পুরোনো টান, অপূর্ণ প্রত্যাশা বা বাড়তি খরচ আবার সামনে আসে; সম্মান ও ধৈর্যে মিটে যায়",
        "पुराना लगाव, अधूरी अपेक्षाएँ या अधिक खर्च फिर सामने आते हैं; सम्मान और धैर्य से सुलझते हैं",
    )),
    "Saturn": ("career", (
        "unfinished work, a delayed reward, or an old boss or colleague returns; finish it and the result comes",
        "অসমাপ্ত কাজ, দেরি হওয়া প্রাপ্তি, বা পুরোনো ঊর্ধ্বতন ও সহকর্মী ফিরে আসেন; কাজ শেষ করলে ফল মেলে",
        "अधूरा काम, रुका हुआ फल, या पुराने वरिष्ठ व सहकर्मी लौटते हैं; काम पूरा करने पर फल मिलता है",
    )),
}

_SATURN_BODY: dict[int, Tri] = {
    10: ("the knees and joints", "হাঁটু ও গাঁট", "घुटने व जोड़"),
    11: ("the legs and ankles", "পা ও গোড়ালি", "पैर व टखने"),
    12: ("the heels and soles", "গোড়ালি ও পায়ের তলা", "एड़ी व तलवे"),
}


def transit_events(
    chart: BirthChart, sky: dict[str, dict[str, Any]], lang: str, *, stars: bool = True
) -> list[dict[str, Any]]:
    """The client's life-event rules that this chart meets under this sky, strongest first.

    `sky` maps a planet to sign_num and, when known, degree_in_sign and
    is_retrograde. `stars=False` leaves out the nakshatra rules, for callers
    that only know the sign.
    """
    sign = {p: _sign((sky.get(p) or {}).get("sign_num")) for p in PLANET_LOCAL}
    retro = {p for p in PLANET_LOCAL if (sky.get(p) or {}).get("is_retrograde")}
    jup, sat, mars, rahu = sign["Jupiter"], sign["Saturn"], sign["Mars"], sign["Rahu"]
    out: list[dict[str, Any]] = []

    def add(key: str, trigger: str, text: str, weight: int, category: str = "") -> None:
        out.append({
            "key": key,
            "category": category or EVENT_CATEGORY[key],
            "care": key in CARE_EVENTS,
            "weight": max(1, weight),
            "event": pick(lang, *EVENT_TITLES[key]),
            "trigger": trigger,
            "description": text,
            "strength": "strong" if weight >= 3 else "moderate",
        })

    def arrow(transit: str, *labels: str) -> str:
        return f"{planet(transit, lang)} → " + " / ".join(labels)

    def tagged(name: str, distance: int, extra: str = "") -> str:
        tag = ", ".join(x for x in (relation_tag(distance, lang), extra) if x)
        return f"{natal_label(name, lang)} ({tag})"

    def say(sentence: str, en: str, bn: str, hi: str) -> str:
        return f"{sentence}: {pick(lang, en + '.', bn + '।', hi + '।')}"

    def more(en: str, bn: str, hi: str) -> str:
        return " " + pick(lang, en + ".", bn + "।", hi + "।")

    # Marriage: Jupiter to the natal Venus (man) or Mars (woman), trine and 1/7 too.
    both = bool(chart.link(jup, "Venus") and chart.link(jup, "Mars"))
    for target in chart.spouse:
        d = chart.link(jup, target)
        if not d:
            continue
        text = say(
            touches(chart, "Jupiter", [(target, d)], lang),
            "a good time for marriage or a committed relationship",
            "বিবাহ বা স্থায়ী সম্পর্কের যোগ সক্রিয়", "विवाह या स्थायी संबंध का योग सक्रिय है",
        )
        weight = 3 if d == 1 else 2
        node = next((n for n in ("Rahu", "Ketu") if chart.link(sign[n], target, OVER)), "")
        slow = [p for p in ("Saturn", "Ketu") if chart.linked(target, p, OVER)]
        if node:
            weight -= 1
            text += more(
                f"{node} is on the same planet now, so settle doubts before you decide",
                f"একই গ্রহের ওপর এখন {planet(node, 'bn')}ও আছে, তাই সংশয় মিটিয়ে সিদ্ধান্ত নিন",
                f"इसी ग्रह पर अभी {planet(node, 'hi')} भी है, इसलिए संशय दूर करके निर्णय लें",
            )
        elif slow:
            names = join_and((planet(p, lang) for p in slow), lang)
            text += more(
                f"It sits with {names} in your birth chart, so it can take longer than expected",
                f"জন্মকুণ্ডলীতে এটি {names} গ্রহের সাথে থাকায় কিছুটা দেরি হতে পারে",
                f"जन्म कुंडली में यह {names} के साथ है, इसलिए कुछ विलंब हो सकता है",
            )
        if both and chart.sex != "other":
            text += more(
                "Jupiter links natal Venus and Mars together, which helps a love relationship become a marriage",
                "বৃহস্পতি জন্ম শুক্র ও মঙ্গল দুটিকেই ছুঁয়ে আছে, যা প্রেমের সম্পর্ককে বিবাহে নিতে সাহায্য করে",
                "गुरु जन्म शुक्र और मंगल दोनों से जुड़ा है, जो प्रेम संबंध को विवाह तक ले जाने में सहायक है",
            )
        add("marriage", arrow("Jupiter", tagged(target, d)), text, weight)

    # Children: Jupiter over natal Jupiter or Sun, or in the 5th house. In Leo its
    # trine or 1/7 to the same two planets counts as well.
    labels: list[str] = []
    hits: list[tuple[str, int]] = []
    leo = _sign_loc(5, lang)
    for target in ("Jupiter", "Sun"):
        d = chart.link(jup, target, STRONG if jup == 5 else OVER)
        if d:
            hits.append((target, d))
            labels.append(natal_label(target, lang) if d == 1 else tagged(target, d, leo))
    in_fifth = chart.house(jup) == 5
    if in_fifth:
        labels.append(house_name(5, lang))
    if labels:
        said = [touches(chart, "Jupiter", hits, lang)] if hits else []
        if in_fifth:
            said.append(moving_through(chart, "Jupiter", jup, lang))
        add(
            "childbirth", arrow("Jupiter", *labels),
            say(
                pick(lang, "; ", "; ", "; ").join(said),
                "good news of a child in the family or among close relatives",
                "পরিবারে বা নিকট আত্মীয়দের মধ্যে সন্তানের সুখবরের যোগ",
                "परिवार या करीबी रिश्तेदारों में संतान की खुशखबरी का योग",
            ),
            3 if in_fifth or any(d == 1 for _, d in hits) else 2,
        )

    # Work: Jupiter over natal Saturn or Sun, or in the Lagna or 5th house.
    if chart.link(jup, "Saturn", OVER):
        text = say(
            touches(chart, "Jupiter", [("Saturn", 1)], lang), "employment, promotion or a change of role",
            "কর্মসংস্থান, পদোন্নতি বা কাজের পরিবর্তন", "रोजगार, पदोन्नति या कार्य-परिवर्तन",
        )
        if chart.linked("Saturn", "Mars"):
            text += more(
                "Mars and Saturn are linked in your birth chart, so expect some obstacles first",
                "আপনার জন্মকুণ্ডলীতে মঙ্গল ও শনি যুক্ত, তাই আগে কিছু বাধা আসতে পারে",
                "आपकी जन्म कुंडली में मंगल और शनि जुड़े हैं, इसलिए पहले कुछ बाधाएँ आ सकती हैं",
            )
        add("job", arrow("Jupiter", natal_label("Saturn", lang)), text, 3)
    if chart.link(jup, "Sun", OVER):
        add("job", arrow("Jupiter", natal_label("Sun", lang)), say(
            touches(chart, "Jupiter", [("Sun", 1)], lang),
            "a government job, a high post or recognition from authority",
            "সরকারি চাকরি, উচ্চ পদ বা কর্তৃপক্ষের স্বীকৃতি", "सरकारी नौकरी, उच्च पद या अधिकारियों से मान्यता",
        ), 3)
    if chart.house(jup) in (1, 5):
        add("job", arrow("Jupiter", house_name(chart.house(jup), lang)), say(
            moving_through(chart, "Jupiter", jup, lang), "promotion, respect and new responsibility at work",
            "কাজে পদোন্নতি, সম্মান ও নতুন দায়িত্ব", "काम में पदोन्नति, सम्मान और नई जिम्मेदारी",
        ), 2)

    # Property and vehicle: Jupiter over natal Venus, Mars or Mercury.
    for target, weight, words in (
        ("Venus", 3, ("buying a home or vehicle", "বাড়ি বা গাড়ি কেনার যোগ", "घर या वाहन खरीदने का योग")),
        ("Mars", 3, ("a chance of construction work or buying land", "নির্মাণ কাজ বা জমি কেনার যোগ", "निर्माण कार्य या भूमि खरीदने का योग")),
        ("Mercury", 2, ("gains from land deals", "জমির লেনদেনে লাভ", "भूमि सौदों से लाभ")),
    ):
        if chart.link(jup, target, OVER):
            add("property", arrow("Jupiter", natal_label(target, lang)),
                say(touches(chart, "Jupiter", [(target, 1)], lang), *words), weight)
    if chart.house(rahu) in (4, 8, 12):
        h = chart.house(rahu)
        add("construction_hold", arrow("Rahu", house_name(h, lang)), say(
            moving_through(chart, "Rahu", rahu, lang),
            "avoid starting new construction now; repair and finish what is already running",
            "এখন নতুন নির্মাণ শুরু না করাই ভালো; চলতি কাজ ও মেরামত শেষ করুন",
            "अभी नया निर्माण शुरू न करें; चल रहा काम और मरम्मत पूरी करें",
        ), 2)

    # Home change: Jupiter over the natal Moon; in Cancer, also its links to the Moon or the 4th house.
    d = chart.link(jup, "Moon", STRONG if jup == 4 else OVER)
    fourth = jup == 4 and chart.house(jup) == 4
    if d or fourth:
        cancer = _sign_loc(4, lang)
        labels = [natal_label("Moon", lang) if d == 1 else tagged("Moon", d, cancer)] if d else []
        said = [touches(chart, "Jupiter", [("Moon", d)], lang)] if d else []
        if fourth:
            labels.append(house_name(4, lang))
            said.append(moving_through(chart, "Jupiter", jup, lang))
        add("home_shift", arrow("Jupiter", *labels), say(
            "; ".join(said), "a change of home, moving into a new place or improving the house",
            "বাসা বদল, নতুন বাড়িতে প্রবেশ বা ঘরের উন্নতি", "घर बदलना, नए मकान में प्रवेश या घर का सुधार",
        ), 3 if d == 1 else 2)
    if chart.house(rahu) == 3:
        add("restless", arrow("Rahu", house_name(3, lang)), say(
            moving_through(chart, "Rahu", rahu, lang),
            "a strong wish to leave home can come up; do not decide in a hurry",
            "ঘর ছেড়ে যাওয়ার প্রবল ইচ্ছা হতে পারে; তাড়াহুড়ো করে সিদ্ধান্ত নেবেন না",
            "घर छोड़ने की तीव्र इच्छा हो सकती है; जल्दबाज़ी में निर्णय न लें",
        ), 2)

    # Sudden wealth: Jupiter over a natal Venus-Rahu conjunction.
    if chart.linked("Venus", "Rahu", OVER) and chart.link(jup, "Venus", OVER):
        add("wealth", f"{arrow('Jupiter', natal_label('Venus', lang))} + {planet('Rahu', lang)}", say(
            touches(chart, "Jupiter", [("Venus", 1)], lang),
            "Venus and Rahu sit together there, which can bring unexpected money and a quick rise in comforts",
            "সেখানে শুক্র ও রাহু একসাথে থাকায় অপ্রত্যাশিত অর্থাগম ও স্বাচ্ছন্দ্যে দ্রুত বৃদ্ধি হতে পারে",
            "वहाँ शुक्र और राहु साथ हैं, जिससे अचानक धन आगमन और सुख-सुविधा में तेज़ वृद्धि हो सकती है",
        ), 3)

    # Health.
    for target, words in (
        ("Rahu", ("take care with hospital visits, surgery or medicine reactions",
                  "হাসপাতাল, অস্ত্রোপচার বা ওষুধের প্রতিক্রিয়ায় সতর্ক থাকুন",
                  "अस्पताल, सर्जरी या दवा के रिएक्शन से सावधान रहें")),
        ("Ketu", ("joint pain or general weakness needs care", "গাঁটে ব্যথা বা দুর্বলতার যত্ন নিন",
                  "जोड़ों के दर्द या कमजोरी का ध्यान रखें")),
    ):
        if chart.link(jup, target, OVER):
            add("health", arrow("Jupiter", natal_label(target, lang)),
                say(touches(chart, "Jupiter", [(target, 1)], lang), *words), 2)
    points = [p for p in ("Lagna", "Rahu") if chart.link(rahu, p, OVER)]
    if points:
        add("health", arrow("Rahu", *(natal_label(p, lang) for p in points)), say(
            touches(chart, "Rahu", [(p, 1) for p in points], lang),
            "a hospital visit is possible; do not skip check-ups",
            "হাসপাতালে যাওয়ার প্রয়োজন হতে পারে; পরীক্ষা এড়াবেন না",
            "अस्पताल जाने की ज़रूरत पड़ सकती है; जांच न टालें",
        ), 1 + len(points))
    if chart.link(sign["Ketu"], "Mercury", OVER):
        add("health", arrow("Ketu", natal_label("Mercury", lang)), say(
            touches(chart, "Ketu", [("Mercury", 1)], lang), "watch for stones, skin or teeth trouble",
            "পাথরি, ত্বক বা দাঁতের সমস্যায় সতর্ক থাকুন", "पथरी, त्वचा या दाँत की समस्या से सावधान रहें",
        ), 2)
    # Saturn in the 10th or 11th house; in Capricorn, Aquarius or Pisces also over the Moon or Lagna.
    house = chart.house(sat)
    labels, said = [], []
    if house in (10, 11):
        labels.append(house_name(house, lang))
        said.append(moving_through(chart, "Saturn", sat, lang))
    if sat in _SATURN_BODY:
        over = [p for p in ("Lagna", "Moon") if chart.link(sat, p, OVER)]
        labels += [f"{natal_label(p, lang)} ({_sign_loc(sat, lang)})" for p in over]
        if over:
            said.append(touches(chart, "Saturn", [(p, 1) for p in over], lang))
    if labels:
        body = _SATURN_BODY.get(sat) or _SATURN_BODY[house]
        minor = ("; minor injuries, boils or scars are possible", "; ছোটখাটো চোট, ফোঁড়া বা দাগ হতে পারে",
                 "; छोटी चोट, फोड़े या दाग हो सकते हैं") if house in (10, 11) else ("", "", "")
        add("health", arrow("Saturn", *labels), say(
            "; ".join(said), f"look after {body[0]}{minor[0]}", f"{body[1]}র যত্ন নিন{minor[1]}" if body[1][-1] in "ািী"
            else f"{body[1]}ের যত্ন নিন{minor[1]}", f"{body[2]} का ध्यान रखें{minor[2]}",
        ), 2)

    # Mars-Rahu: across the two charts, or together in the sky on a sensitive point of this one.
    labels, said = [], []
    for transit, target in (("Mars", "Rahu"), ("Rahu", "Mars")):
        if chart.link(sign[transit], target, OVER):
            labels.append(arrow(transit, natal_label(target, lang)))
            said.append(touches(chart, transit, [(target, 1)], lang))
    if mars and mars == rahu:
        sensitive = ("Lagna", "Moon", "Venus") if chart.sex == "female" else ("Lagna", "Moon")
        over = [p for p in sensitive if chart.link(rahu, p, OVER)]
        if over:
            pair = f"{planet('Mars', lang)} + {planet('Rahu', lang)}"
            labels.append(f"{pair} → " + " / ".join(natal_label(p, lang) for p in over))
            said.append(touches(chart, "Rahu", [(p, 1) for p in over], lang) + pick(
                lang, " together with Mars", ", সাথে মঙ্গলও", ", साथ में मंगल भी"))
    if labels:
        female = chart.sex == "female"
        add("blood", " / ".join(labels), say(
            "; ".join(said),
            "take care of blood-related health" + (" and hormonal or uterine health" if female else ""),
            "রক্ত-সংক্রান্ত স্বাস্থ্যের" + (" এবং হরমোন বা জরায়ুর স্বাস্থ্যের" if female else "") + " যত্ন নিন",
            "रक्त संबंधी स्वास्थ्य" + (" और हार्मोनल या गर्भाशय स्वास्थ्य" if female else "") + " का ध्यान रखें",
        ), 2)

    # Foreign travel: Jupiter 1/5/9 to natal Rahu or Moon.
    hits = [(t, d) for t in ("Rahu", "Moon") if (d := chart.link(jup, t, TRINE))]
    if hits:
        add("foreign", arrow("Jupiter", *(tagged(t, d) for t, d in hits)), say(
            touches(chart, "Jupiter", hits, lang), "a good time for overseas travel, onsite work or visa progress",
            "বিদেশ ভ্রমণ, অনসাইট কাজ বা ভিসার অগ্রগতির শুভ সময়", "विदेश यात्रा, ऑनसाइट कार्य या वीज़ा प्रगति का अनुकूल समय",
        ), 3 if len(hits) == 2 or hits[0][1] == 1 else 2)
    for transit, allowed in (("Jupiter", STRONG), ("Rahu", TRINE)):
        pair_hits = [(t, chart.link(sign[transit], t, allowed)) for t in ("Mercury", "Sun")]
        if all(d for _, d in pair_hits):
            add("visa_boost", arrow(transit, *(tagged(t, d) for t, d in pair_hits)), say(
                touches(chart, transit, pair_hits, lang),
                "papers, permits, visa approval or an academic grant move forward",
                "কাগজপত্র, অনুমতি, ভিসা বা বৃত্তির কাজ এগোয়", "कागज़ात, परमिट, वीज़ा या छात्रवृत्ति का काम आगे बढ़ता है",
            ), 2)

    # Disputes: Jupiter to natal Rahu clears false blame; to natal Mars it closes a case when
    # Mars is tied to Saturn or a node at birth, or when Jupiter is right on it.
    dispute = any(chart.linked("Mars", p) for p in ("Saturn", "Rahu", "Ketu"))
    hits = []
    if (d := chart.link(jup, "Mars")) and (dispute or d == 1):
        hits.append(("Mars", d))
    if d := chart.link(jup, "Rahu"):
        hits.append(("Rahu", d))
    if hits:
        text = say(
            touches(chart, "Jupiter", hits, lang),
            "help in closing old disputes, clearing false blame and reaching a settlement",
            "পুরোনো বিবাদ মেটানো, মিথ্যা অপবাদ থেকে মুক্তি ও মীমাংসায় সহায়তা",
            "पुराने विवाद सुलझाने, झूठे आरोप से मुक्ति और समझौते में सहायता",
        )
        add("legal", arrow("Jupiter", *(tagged(t, d) for t, d in hits)), text, 2 if dispute else 1)

    # Vakri. The partner planet: retrograde at birth and touched by Jupiter or Venus, or
    # retrograde in the sky while passing back over its own birth place.
    for target in chart.spouse[:1]:
        found = [(t, d) for t in ("Jupiter", "Venus")
                 if target in chart.retro and (d := chart.link(sign[t], target))][:1]
        if not found and target in retro and chart.link(sign[target], target, OVER):
            found = [(target, 1)]
        for transit, d in found:
            add("vakri_love", arrow(transit, tagged(target, d, pick(lang, "Vakri Karma", "বক্রী পূর্ব-কর্ম", "वक्री पूर्व-कर्म"))), say(
                touches(chart, transit, [(target, d)], lang),
                "an old bond can return, or an unfinished relationship matter can be settled",
                "পুরোনো সম্পর্ক ফিরতে পারে বা অসমাপ্ত সম্পর্কের বিষয় মিটতে পারে",
                "पुराना संबंध लौट सकता है या अधूरे संबंध का विषय सुलझ सकता है",
            ), 2)
    # The others: retrograde at birth and touched by Jupiter (any link) or Saturn (over it), or
    # retrograde in the sky over their own birth place.
    for target, (category, words) in VAKRI.items():
        if target == chart.spouse[0]:
            continue
        hit: tuple[str, int] | None = None
        if target in chart.retro:
            if d := chart.link(jup, target):
                hit = ("Jupiter", d)
            elif chart.link(sat, target, OVER):
                hit = ("Saturn", 1)
        if not hit and target in retro and chart.link(sign[target], target, OVER):
            hit = (target, 1)
        if hit:
            text = say(touches(chart, hit[0], [(target, hit[1])], lang), *words)
            add("vakri", arrow(hit[0], tagged(target, hit[1], pick(lang, "Vakri Karma", "বক্রী পূর্ব-কর্ম", "वक्री पूर्व-कर्म"))),
                text, 2 if hit[1] == 1 else 1, category)

    if stars:
        out += star_events(chart, sky, lang)
    out.sort(key=lambda e: -e["weight"])
    return out


_STAR_RULES: tuple[tuple[str, int, Tri, Tri], ...] = (
    (
        "karma_star", 9, ("10th star from your birth star", "জন্মনক্ষত্র থেকে ১০ম নক্ষত্র", "जन्म नक्षत्र से दसवाँ नक्षत्र"),
        ("a big change in work or position is likely; prepare for it instead of resisting",
         "কাজ বা পদে বড় পরিবর্তনের সম্ভাবনা; বাধা না দিয়ে প্রস্তুতি নিন",
         "काम या पद में बड़ा बदलाव संभव है; विरोध के बजाय तैयारी करें"),
    ),
    (
        "trust", 22, ("23rd star from your birth star", "জন্মনক্ষত্র থেকে ২৩তম নক্ষত্র", "जन्म नक्षत्र से तेईसवाँ नक्षत्र"),
        ("be careful with money and secrets, even with close people",
         "ঘনিষ্ঠজনের সাথেও টাকা ও গোপন কথায় সতর্ক থাকুন",
         "करीबी लोगों के साथ भी धन और निजी बातों में सावधानी रखें"),
    ),
)


def star_targets(chart: BirthChart) -> dict[int, str]:
    """Nakshatra index -> rule, for the stars Saturn and Rahu are watched in."""
    birth = chart.star("Moon")
    return {} if birth is None else {(birth + step) % 27: key for key, step, _, _ in _STAR_RULES}


def star_event(key: str, transit: str, lang: str) -> dict[str, Any]:
    _, _, label, words = next(r for r in _STAR_RULES if r[0] == key)
    p, where = planet(transit, lang), pick(lang, *label)
    return {
        "key": key,
        "category": EVENT_CATEGORY[key],
        "care": key in CARE_EVENTS,
        "weight": 3,
        "event": pick(lang, *EVENT_TITLES[key]),
        "trigger": f"{p} → {where}",
        "description": pick(
            lang, f"{p} is in the {where}: {words[0]}.", f"{p} আপনার {where} পার হচ্ছে: {words[1]}।",
            f"{p} आपके {where} में है: {words[2]}।",
        ),
        "strength": "strong",
    }


def star_events(chart: BirthChart, sky: dict[str, dict[str, Any]], lang: str) -> list[dict[str, Any]]:
    def star(name: str) -> int | None:
        spot = sky.get(name) or {}
        sign, degree = _sign(spot.get("sign_num")), _degree(spot.get("degree_in_sign"))
        return None if not sign or degree is None else int(((sign - 1) * 30 + degree) / STAR) % 27

    targets = star_targets(chart)
    out = [star_event(targets[s], p, lang) for p in ("Saturn", "Rahu") if (s := star(p)) in targets]
    moon = star("Moon")
    if moon is not None and moon == chart.star("Saturn"):
        out.append({
            "key": "work_pressure",
            "category": "career",
            "care": True,
            "weight": 1,
            "event": pick(lang, *EVENT_TITLES["work_pressure"]),
            "trigger": pick(lang, "Moon → star of Natal Saturn", "চন্দ্র → জন্ম শনির নক্ষত্র", "चंद्र → जन्म शनि का नक्षत्र"),
            "description": pick(
                lang, "Today the Moon crosses the star of your natal Saturn: work can feel heavy, so take one task at a time.",
                "আজ চন্দ্র আপনার জন্মকালীন শনির নক্ষত্র পার হচ্ছে: কাজের চাপ বেশি লাগতে পারে, একটি করে কাজ শেষ করুন।",
                "आज चंद्र आपके जन्मकालीन शनि के नक्षत्र से गुजर रहा है: काम का दबाव अधिक लग सकता है, एक-एक काम पूरा करें।",
            ),
            "strength": "moderate",
        })
    return out


# ---------------------------------------------------------- the overlays to show

PRIMARY_MAX, PRIMARY_MIN = 12, 8


def primary_overlays(
    chart: BirthChart, overlays: list[dict[str, Any]], sky: dict[str, dict[str, Any]], lang: str,
    lagna_link: Any,
) -> list[dict[str, Any]]:
    """The 8-12 links that matter most for this chart, out of the full list of thirty or more.

    Slow planets (Jupiter, Saturn, Rahu, Ketu) on 1/5/7/9 come first, with the
    Lagna among the points they touch. Mars and Venus change sign every few
    weeks: they are listed only within 3 degrees, or on a planet that a slow
    planet is passing over at the same time.
    """
    rows = list(overlays)
    for transit in SLOW:
        d = chart.link(_sign((sky.get(transit) or {}).get("sign_num")), "Lagna")
        # A node opposite the Lagna means the other node is on it, listed as such.
        if d and not (d == 7 and transit in ("Rahu", "Ketu")):
            rows.append(lagna_link(transit, d))

    slow_over = {o["natal_planet"] for o in rows if o["transit_planet"] in SLOW and o["sign_distance"] == 1}
    slow_count: dict[str, int] = {}
    for o in rows:
        if o["transit_planet"] in SLOW and o["sign_distance"] in STRONG:
            slow_count[o["natal_planet"]] = slow_count.get(o["natal_planet"], 0) + 1
    own = {"Moon", "Lagna", chart.lord(1), *chart.spouse}

    def score(o: dict[str, Any]) -> float:
        orb = o["degree_orb"]
        points = {1: 5.0, 7: 3.5}.get(o["sign_distance"], 3.0)
        if orb is not None:
            points += 3 if orb <= 3 else 2 if orb <= 5 else 0
        points += 1.5 if o["natal_planet"] in own else 0
        points += 1 if slow_count.get(o["natal_planet"], 0) > 1 else 0
        return points

    first, spare = [], []
    for o in rows:
        slow, orb = o["transit_planet"] in SLOW, o["degree_orb"]
        if o["sign_distance"] in STRONG:
            if slow or (orb is not None and orb <= 3) or (o["sign_distance"] == 1 and o["natal_planet"] in slow_over):
                first.append(o)
        elif slow:
            sade_sati = o["transit_planet"] == "Saturn" and o["natal_planet"] == "Moon" and o["sign_distance"] in (12, 2)
            (first if sade_sati else spare).append(o)
    first.sort(key=score, reverse=True)
    if len(first) < PRIMARY_MIN:
        first += spare[: PRIMARY_MIN - len(first)]
    chosen = first[:PRIMARY_MAX]
    # Keep "strong before moderate" for the screens, best first inside each.
    order = {"strong": 0, "moderate": 1, "mild": 2}
    chosen.sort(key=lambda o: order.get(o["strength"], 3))
    return [{**o, "effect": " ".join(x for x in (o["effect"], o.get("natal_context", "")) if x)} for o in chosen]


# ------------------------------------------------------- the four guidance cards


def _direction(sign: int) -> Tri:
    return (
        ("East", "পূর্ব", "पूर्व"), ("South", "দক্ষিণ", "दक्षिण"),
        ("West", "পশ্চিম", "पश्चिम"), ("North", "উত্তর", "उत्तर"),
    )[(sign - 1) % 4]


_PURPOSE: dict[str, Tri] = {
    "Saturn": ("a job", "চাকরি", "नौकरी"),
    "Mercury": ("study or business", "পড়াশোনা বা ব্যবসা", "पढ़ाई या व्यापार"),
    "Venus": ("travel and comfort", "ভ্রমণ ও স্বাচ্ছন্দ্য", "भ्रमण और सुख-सुविधा"),
    "Sun": ("government or official work", "সরকারি বা দাপ্তরিক কাজ", "सरकारी या आधिकारिक कार्य"),
    "Jupiter": ("higher study or guidance", "উচ্চশিক্ষা বা পরামর্শ", "उच्च शिक्षा या मार्गदर्शन"),
    "Mars": ("technical work", "প্রযুক্তিগত কাজ", "तकनीकी कार्य"),
}


def guidance_cards(chart: BirthChart, sky: dict[str, dict[str, Any]], lang: str) -> list[dict[str, str]]:
    """Property, foreign travel, marriage and children: the birth promise, then what touches it today."""
    sign = {p: _sign((sky.get(p) or {}).get("sign_num")) for p in PLANET_LOCAL}
    degree = {p: _degree((sky.get(p) or {}).get("degree_in_sign")) for p in PLANET_LOCAL}
    cards: list[dict[str, str]] = []

    def t(en: str, bn: str, hi: str) -> str:
        return pick(lang, en, bn, hi)

    def lord_label(name: str, houses: tuple[int, ...]) -> str:
        """"Moon (4th lord)" so the reader sees why this planet is named."""
        ruled = [h for h in houses if chart.lord(h) == name]
        base = natal_label(name, lang)
        if not ruled:
            return base
        nums = of_houses(ruled, lang)
        return base + t(f" ({nums} lord)", f" ({nums} ভাবপতি)", f" ({nums} भाव का स्वामी)")

    def today(targets: Iterable[str], houses: tuple[int, ...] = (), transits: Iterable[str] = SLOW) -> str:
        """The slow planets that touch these natal points now, with the relation and closeness."""
        rows = []
        for name in dict.fromkeys(x for x in targets if x):
            for transit in transits:
                d = chart.link(sign[transit], name)
                if not d or (d == 7 and transit in ("Rahu", "Ketu")):
                    continue
                near = ""
                if degree[transit] is not None and name in chart.degrees:
                    orb = abs(degree[transit] - chart.degrees[name])
                    if orb <= 5:
                        near = t(", very close", ", খুব কাছে", ", बहुत निकट")
                rows.append(f"{planet(transit, lang)} → {lord_label(name, houses)} ({relation_tag(d, lang)}{near})")
        if not rows:
            return t("No slow planet touches these points today.", "আজ কোনো ধীরগতির গ্রহ এগুলোকে ছুঁয়ে নেই।",
                     "आज कोई धीमा ग्रह इन्हें नहीं छू रहा।")
        return t("Today: ", "আজ: ", "आज: ") + "; ".join(rows) + t(".", "।", "।")

    def on(transit: str, name: str, allowed: frozenset[int] = STRONG) -> bool:
        return bool(chart.link(sign[transit], name, allowed))

    def card(domain: str, title: Tri, highlight: Tri, *sentences: str) -> None:
        cards.append({
            "domain": domain, "title": t(*title), "highlight": t(*highlight),
            "detail": " ".join(s for s in sentences if s),
        })

    # 1. Property: Mars (land), Venus (home and vehicle) and the 4th lord.
    if "Mars" in chart.signs:
        way = _direction(chart.signs["Mars"])
        promise = any(chart.linked("Jupiter", p, TRINE) for p in ("Mars", "Venus"))
        jup_mars, sat_mars = on("Jupiter", "Mars"), on("Saturn", "Mars")
        jup_home = jup_mars or on("Jupiter", "Venus")
        hold = chart.house(sign["Rahu"]) in (4, 8, 12)
        if jup_mars and sat_mars:
            state: Tri = ("Good time to buy or build", "কেনা ও নির্মাণের ভালো সময়", "खरीद व निर्माण का अच्छा समय")
            advice = t(
                "Jupiter and Saturn both support natal Mars: buying land, starting work or a home loan can go ahead.",
                "বৃহস্পতি ও শনি দুজনেই জন্ম মঙ্গলকে সমর্থন করছে: জমি কেনা, কাজ শুরু বা গৃহঋণ এগোনো যায়।",
                "गुरु और शनि दोनों जन्म मंगल का साथ दे रहे हैं: भूमि खरीद, काम की शुरुआत या गृह ऋण आगे बढ़ सकता है।")
        elif on("Rahu", "Mars", OVER):
            state = ("Sale, exchange or renovation", "বিক্রি, বদল বা সংস্কার", "विक्रय, अदला-बदली या नवीनीकरण")
            advice = t(
                "Rahu is on natal Mars: a sale or exchange can move, but check the title papers well.",
                "জন্ম মঙ্গলের ওপর রাহু: বিক্রি বা বদলের কাজ এগোতে পারে, তবে দলিল ভালো করে যাচাই করুন।",
                "जन्म मंगल पर राहु है: विक्रय या अदला-बदली आगे बढ़ सकती है, पर दस्तावेज़ अच्छी तरह जांचें।")
        elif jup_home:
            state = ("Good time to look for a home", "বাড়ি খোঁজার ভালো সময়", "घर देखने का अच्छा समय")
            advice = t(
                "Jupiter supports buying; Saturn has not joined natal Mars yet, so building work may take more time.",
                "বৃহস্পতি কেনাকাটায় সহায়; শনি এখনো জন্ম মঙ্গলের সাথে যুক্ত নয়, তাই নির্মাণে সময় লাগতে পারে।",
                "गुरु खरीद में सहायक है; शनि अभी जन्म मंगल से नहीं जुड़ा, इसलिए निर्माण में समय लग सकता है।")
        elif sat_mars:
            state = ("Prepare, sign later", "প্রস্তুতি নিন, সই পরে", "तैयारी करें, हस्ताक्षर बाद में")
            advice = t(
                "Saturn starts property work slowly; wait for Jupiter to join natal Mars or Venus before the final deal.",
                "শনি ধীরে সম্পত্তির কাজ শুরু করায়; চূড়ান্ত চুক্তির আগে বৃহস্পতি জন্ম মঙ্গল বা শুক্রে আসা পর্যন্ত অপেক্ষা ভালো।",
                "शनि संपत्ति का काम धीरे शुरू कराता है; अंतिम सौदे से पहले गुरु के जन्म मंगल या शुक्र से जुड़ने की प्रतीक्षा करें।")
        else:
            state = ("Plan and save for now", "এখন পরিকল্পনা ও সঞ্চয়", "अभी योजना और बचत")
            advice = t(
                "Use this time to save and compare; the five-year timeline shows when support begins.",
                "এই সময় সঞ্চয় ও তুলনা করুন; কখন সহায়তা শুরু হবে তা পাঁচ বছরের সময়রেখায় আছে।",
                "यह समय बचत और तुलना का है; सहयोग कब शुरू होगा, यह पाँच वर्ष की समयरेखा में है।")
        if hold:
            advice += " " + t(
                f"Rahu is in your {of_houses([chart.house(sign['Rahu'])], 'en')} house, so do not begin new construction now.",
                f"রাহু আপনার {of_houses([chart.house(sign['Rahu'])], 'bn')} ভাবে, তাই এখন নতুন নির্মাণ শুরু করবেন না।",
                f"राहु आपके {of_houses([chart.house(sign['Rahu'])], 'hi')} भाव में है, इसलिए अभी नया निर्माण शुरू न करें।")
        if on("Ketu", "Mars", OVER) and jup_mars:
            advice += " " + t("Ketu and Jupiter on natal Mars can also bring family property.",
                              "জন্ম মঙ্গলে কেতু ও বৃহস্পতি পৈতৃক সম্পত্তিও আনতে পারে।",
                              "जन्म मंगल पर केतु और गुरु पैतृक संपत्ति भी दिला सकते हैं।")
        card(
            "property", ("Property Direction & Timing", "সম্পত্তি: দিক ও সময়", "संपत्ति: दिशा व समय"),
            (f"{way[0]} · {state[0]}", f"{way[1]} · {state[1]}", f"{way[2]} · {state[2]}"),
            t(
                f"Natal Mars is in {_sign_loc(chart.signs['Mars'], 'en')}"
                + (f", your {of_houses([chart.house_of('Mars')], 'en')} house" if chart.asc else "")
                + f": the {way[0].lower()} side suits your land or home."
                + (" Natal Jupiter supports Mars or Venus, a promise of your own home." if promise else ""),
                f"জন্ম মঙ্গল {_sign_loc(chart.signs['Mars'], 'bn')} রাশিতে"
                + (f", আপনার {of_houses([chart.house_of('Mars')], 'bn')} ভাবে" if chart.asc else "")
                + f": জমি বা বাড়ির জন্য {way[1]} দিক শুভ।"
                + (" জন্ম বৃহস্পতি মঙ্গল বা শুক্রকে সমর্থন করে, নিজের বাড়ির যোগ আছে।" if promise else ""),
                f"जन्म मंगल {_sign_loc(chart.signs['Mars'], 'hi')} राशि में"
                + (f", आपके {of_houses([chart.house_of('Mars')], 'hi')} भाव में" if chart.asc else "")
                + f" है: भूमि या घर के लिए {way[2]} दिशा शुभ है।"
                + (" जन्म गुरु मंगल या शुक्र का साथ देता है, अपने घर का योग है।" if promise else ""),
            ),
            today(("Mars", "Venus", chart.lord(4)), (4,)), advice,
        )

    # 2. Foreign travel: Rahu and the Moon, the 9th and 12th lords; Mercury and Sun for papers.
    if "Rahu" in chart.signs:
        way = _direction(chart.signs["Rahu"])
        self_planet = {"female": ("Venus",), "male": ("Jupiter",)}.get(chart.sex, ("Jupiter", "Venus"))
        promise = any(chart.linked(p, q, frozenset({1, 2, 5, 9})) for p in self_planet for q in ("Rahu", "Moon"))
        purposes = [t(*_PURPOSE[p]) for p in _PURPOSE if chart.linked("Rahu", p, OVER) or chart.linked("Moon", p, OVER)]
        travel = on("Jupiter", "Rahu", TRINE) or on("Jupiter", "Moon", TRINE)
        visa = [p for p, a in (("Jupiter", STRONG), ("Rahu", TRINE)) if on(p, "Mercury", a) and on(p, "Sun", a)]
        block = [p for p in ("Saturn", "Ketu") if on(p, "Mercury", OVER) or on(p, "Sun", OVER)]
        if visa:
            state = ("Papers move forward", "কাগজপত্র এগোচ্ছে", "कागज़ात आगे बढ़ रहे हैं")
        elif travel:
            state = ("Travel time is open", "যাত্রার সময় খোলা", "यात्रा का समय खुला है")
        elif block:
            state = ("Papers may be slow", "কাগজপত্রে দেরি হতে পারে", "कागज़ात में देरी संभव")
        else:
            state = ("Prepare for now", "এখন প্রস্তুতি", "अभी तैयारी")
        advice = []
        if visa:
            who = join_and((planet(p, lang) for p in visa), lang)
            advice.append(t(f"{who} touches natal Mercury and Sun together: apply for the visa or permit now.",
                            f"{who} জন্ম বুধ ও সূর্য দুটিকেই ছুঁয়ে আছে: ভিসা বা অনুমতির আবেদন এখন করুন।",
                            f"{who} जन्म बुध और सूर्य दोनों को छू रहा है: वीज़ा या परमिट का आवेदन अभी करें।"))
        if travel and not visa:
            advice.append(t("Jupiter supports the journey itself; keep the papers ready.",
                            "বৃহস্পতি যাত্রাকে সমর্থন করছে; কাগজপত্র তৈরি রাখুন।",
                            "गुरु यात्रा का साथ दे रहा है; कागज़ात तैयार रखें।"))
        if block and not visa:
            who = join_and((planet(p, lang) for p in block), lang)
            advice.append(t(f"{who} is on natal Mercury or Sun: check every document twice, delays are possible.",
                            f"জন্ম বুধ বা সূর্যের ওপর {who}: প্রতিটি নথি দুবার দেখুন, দেরি হতে পারে।",
                            f"जन्म बुध या सूर्य पर {who} है: हर दस्तावेज़ दो बार जांचें, देरी संभव है।"))
        if not advice:
            advice.append(t("Build language, skills and savings until Jupiter reaches natal Rahu or Moon.",
                            "বৃহস্পতি জন্ম রাহু বা চন্দ্রে না আসা পর্যন্ত ভাষা, দক্ষতা ও সঞ্চয় বাড়ান।",
                            "गुरु के जन्म राहु या चंद्र तक पहुँचने तक भाषा, कौशल और बचत बढ़ाएँ।"))
        house = chart.house_of("Rahu")
        why = join_and(purposes, lang)
        card(
            "foreign", ("Foreign Travel & Visa Direction", "বিদেশ যাত্রা: দিক ও ভিসা", "विदेश यात्रा: दिशा व वीज़ा"),
            (f"{way[0]} · {state[0]}", f"{way[1]} · {state[1]}", f"{way[2]} · {state[2]}"),
            t(
                f"Natal Rahu is in {_sign_loc(chart.signs['Rahu'], 'en')}" + (f", your {of_houses([house], 'en')} house" if house else "")
                + f": countries to the {way[0].lower()} of your birthplace suit you."
                + (" The birth chart supports going abroad" + (f", mainly for {why}" if why else "") + "." if promise else ""),
                f"জন্ম রাহু {_sign_loc(chart.signs['Rahu'], 'bn')} রাশিতে" + (f", আপনার {of_houses([house], 'bn')} ভাবে" if house else "")
                + f": জন্মস্থান থেকে {way[1]} দিকের দেশ আপনার জন্য ভালো।"
                + (" জন্মকুণ্ডলীতে বিদেশ যোগ আছে" + (f", মূলত {why} সূত্রে" if why else "") + "।" if promise else ""),
                f"जन्म राहु {_sign_loc(chart.signs['Rahu'], 'hi')} राशि में" + (f", आपके {of_houses([house], 'hi')} भाव में" if house else "")
                + f" है: जन्मस्थान से {way[2]} दिशा के देश आपके लिए अच्छे हैं।"
                + (" जन्म कुंडली में विदेश योग है" + (f", मुख्यतः {why} के लिए" if why else "") + "।" if promise else ""),
            ),
            today(("Rahu", "Moon", chart.lord(9), chart.lord(12)), (9, 12)), " ".join(advice),
        )

    # 3. Marriage: the partner planet and the 7th lord; the 2nd house (family) and the 7th.
    spouse = [p for p in chart.spouse if p in chart.signs]
    if spouse or chart.asc:
        focus = [p for p in (*spouse, chart.lord(7)) if p]
        shield = any(on("Jupiter", p) for p in focus)
        press = [p for p in ("Saturn", "Rahu", "Ketu") if any(on(p, q, OVER) for q in focus)
                 or (p == "Saturn" and any(on(p, q, frozenset({7})) for q in focus))]
        rough = {h: [p for p in ("Saturn", "Mars", "Rahu", "Ketu") if chart.house(sign[p]) == h] for h in (2, 7)}
        good = {h: chart.house(sign["Jupiter"]) == h or bool(chart.asc and (chart.sign_of_house(h) - sign["Jupiter"]) % 12 + 1 in STRONG)
                for h in (2, 7)} if sign["Jupiter"] else {2: False, 7: False}
        if shield and press:
            state = ("Support, with some tests", "সহায়তা, সাথে কিছু পরীক্ষা", "सहयोग, साथ में कुछ परीक्षा")
            advice = t("Jupiter protects the bond while other planets test it: talk openly and difficulties settle.",
                       "অন্য গ্রহ পরীক্ষা নিলেও বৃহস্পতি সম্পর্ককে রক্ষা করছে: খোলামেলা কথায় সমস্যা মেটে।",
                       "अन्य ग्रह परीक्षा लेते हैं पर गुरु संबंध की रक्षा कर रहा है: खुलकर बात करने से कठिनाई सुलझती है।")
        elif shield:
            state = ("Jupiter supports the bond", "বৃহস্পতি সম্পর্কের সহায়", "गुरु संबंध का सहायक")
            advice = t("A good time for engagement, marriage talks or making peace.",
                       "বাগদান, বিয়ের কথা বা মিটমাটের ভালো সময়।", "सगाई, विवाह की बात या सुलह का अच्छा समय।")
        elif press:
            state = ("Patience needed", "ধৈর্য দরকার", "धैर्य आवश्यक")
            who = join_and((planet(p, lang) for p in press), lang)
            advice = t(f"{who} {'press' if len(press) > 1 else 'presses'} on the partner side: avoid hard words and big decisions until Jupiter joins.",
                       f"সঙ্গীর দিকে {who} গ্রহের চাপ: বৃহস্পতির সংযোগ না হওয়া পর্যন্ত কড়া কথা ও বড় সিদ্ধান্ত এড়ান।",
                       f"जीवनसाथी पक्ष पर {who} का दबाव है: गुरु के जुड़ने तक कठोर वाणी और बड़े निर्णय टालें।")
        else:
            state = ("Steady phase", "স্থির সময়", "स्थिर समय")
            advice = t("Neither pressure nor a strong push now: daily care builds the bond.",
                       "এখন চাপও নেই, প্রবল গতিও নেই: প্রতিদিনের যত্নেই সম্পর্ক গড়ে।",
                       "अभी न दबाव है, न तेज़ गति: रोज़ की देखभाल से संबंध बनता है।")
        homes = []
        for h, area in ((2, ("family", "পরিবার", "परिवार")), (7, ("partner", "সঙ্গী", "जीवनसाथी"))):
            if not rough[h]:
                continue
            who = join_and((planet(p, lang) for p in rough[h]), lang)
            homes.append(t(
                f"{who} in your {of_houses([h], 'en')} house ({area[0]}) asks for gentle speech" + ("; Jupiter eases it." if good[h] else "."),
                f"আপনার {of_houses([h], 'bn')} ভাবে ({area[1]}) {who} থাকায় মধুর কথা জরুরি" + ("; বৃহস্পতি তা সহজ করছে।" if good[h] else "।"),
                f"आपके {of_houses([h], 'hi')} भाव ({area[2]}) में {who} होने से मधुर वाणी ज़रूरी है" + ("; गुरु इसे सहज कर रहा है।" if good[h] else "।"),
            ))
        natal = natal_context(chart, spouse[0], lang) if spouse else ""
        card("marriage", ("Marriage Harmony & Shield", "দাম্পত্য সুরক্ষা ও সামঞ্জস্য", "दांपत्य सुरक्षा व सामंजस्य"), state,
             natal, today(focus, (7,)), *homes, advice)

    # 4. Children: the birth promise first, then where Jupiter is today.
    if "Jupiter" in chart.signs and sign["Jupiter"]:
        backing = [p for p in ("Sun", "Venus") if chart.linked("Jupiter", p, PROMISE)]
        slow = [p for p in ("Saturn", "Rahu", "Ketu") if chart.linked("Jupiter", p, OVER)]
        points = ("Jupiter", "Sun", "Venus", chart.lord(5))
        now = [p for p in dict.fromkeys(points) if p and on("Jupiter", p)]
        fifth = chart.house(sign["Jupiter"]) == 5
        active = fifth or any(on("Jupiter", p, OVER) for p in ("Jupiter", "Sun")) or len(now) >= 2
        if active and backing:
            state = ("Active time for family growth", "পরিবার বৃদ্ধির সক্রিয় সময়", "परिवार वृद्धि का सक्रिय समय")
        elif active:
            state = ("Good time, with patience", "ভালো সময়, ধৈর্য সহ", "अच्छा समय, धैर्य के साथ")
        elif now:
            state = ("Gentle support", "মৃদু সহায়তা", "हल्का सहयोग")
        else:
            state = ("A quiet phase", "শান্ত সময়", "शांत समय")
        names = join_and((planet(p, lang) for p in backing), lang)
        if backing:
            natal = t(f"Natal Jupiter is linked with {names}, which supports children in your chart.",
                      f"জন্ম বৃহস্পতি {names} গ্রহের সাথে যুক্ত, যা আপনার কুণ্ডলীতে সন্তানযোগকে সমর্থন করে।",
                      f"जन्म गुरु {names} से जुड़ा है, जो आपकी कुंडली में संतान योग का समर्थन करता है।")
        else:
            natal = t("Natal Jupiter has no direct link with the Sun or Venus, so this can take more time.",
                      "জন্ম বৃহস্পতির সাথে সূর্য বা শুক্রের সরাসরি যোগ নেই, তাই সময় একটু বেশি লাগতে পারে।",
                      "जन्म गुरु का सूर्य या शुक्र से सीधा संबंध नहीं है, इसलिए कुछ अधिक समय लग सकता है।")
        if slow:
            who = join_and((planet(p, lang) for p in slow), lang)
            natal += " " + t(f"{who} sits with it, so care and medical advice in time help.",
                             f"এর সাথে {who} থাকায় সময়মতো যত্ন ও চিকিৎসকের পরামর্শ কাজে দেয়।",
                             f"इसके साथ {who} है, इसलिए समय पर देखभाल और चिकित्सक की सलाह सहायक है।")
        card(
            "childbirth", ("Children & Family Growth", "সন্তান ও পরিবার বৃদ্ধি", "संतान व परिवार वृद्धि"), state, natal,
            moving_through(chart, "Jupiter", sign["Jupiter"], lang) + t(".", "।", "।") if chart.asc else "",
            today(points, (5,), ("Jupiter",)),
            t("Read it together with your partner's chart.", "সঙ্গীর কুণ্ডলীর সাথে মিলিয়ে দেখুন।", "जीवनसाथी की कुंडली के साथ मिलाकर देखें।"),
        )

    return cards


# ------------------------------------------------------ rating a dated window

CATEGORY_HOUSES: dict[str, tuple[int, ...]] = {
    "marriage": (7,), "career": (10,), "property": (4,), "childbirth": (5,), "wealth": (11, 2),
    "health": (6, 8), "foreign": (12, 9), "legal": (6,),
}
CATEGORY_KARAKAS: dict[str, tuple[str, ...]] = {
    "marriage": (), "career": ("Saturn", "Sun"), "property": ("Mars", "Venus"), "childbirth": ("Jupiter",),
    "wealth": ("Venus", "Jupiter"), "health": (), "foreign": ("Rahu", "Moon"), "legal": ("Mars",),
}


def rate_window(
    chart: BirthChart, category: str, *, care: bool, weights: list[int], double_transit: bool,
    jupiter_sign: int, sav: list[int] | None, dasha: tuple[str, str] | None, lang: str,
) -> tuple[int, str]:
    """(score, reason sentence) for one window: how far this person's own chart backs it.

    The transit gives the base; the lord of the matter's house, that house's
    Ashtakavarga points and the running dasha lords raise or lower it.
    """
    score = max(weights, default=0) + (1 if len(weights) > 1 else 0) + (2 if double_transit else 0)
    houses = CATEGORY_HOUSES[category]
    reasons: list[str] = []
    if chart.asc and not care:
        lord = chart.lord(houses[0])
        nth = of_houses(houses[:1], lang)
        if chart.link(jupiter_sign, lord):
            score += 1
            reasons.append(pick(lang, f"Jupiter supports your {nth} lord, {lord}" if lord != "Jupiter" else f"Jupiter, your {nth} lord, supports its own natal place", f"বৃহস্পতি আপনার {nth} ভাবপতি {planet(lord, 'bn')}কে সমর্থন করছে" if lord != "Jupiter" else f"আপনার {nth} ভাবপতি বৃহস্পতি নিজের জন্মস্থানকে সমর্থন করছে",
                                f"गुरु आपके {nth} भाव के स्वामी {planet(lord, 'hi')} का साथ दे रहा है" if lord != "Jupiter" else f"आपके {nth} भाव का स्वामी गुरु अपने जन्म स्थान का साथ दे रहा है"))
        if sav and len(sav) == 12:
            points = int(sav[chart.sign_of_house(houses[0]) - 1])
            shown = _planet_digits(points, lang)
            if points >= 28:
                score += 1
                reasons.append(pick(lang, f"your {nth} house is strong ({shown} points)", f"আপনার {nth} ভাব শক্তিশালী ({shown} বিন্দু)",
                                    f"आपका {house_name(houses[0], 'hi')} बलवान है ({shown} बिंदु)"))
            elif points < 25:
                score -= 1
                reasons.append(pick(lang, f"your {nth} house has few points ({shown}), so more effort is needed",
                                    f"আপনার {nth} ভাবে বিন্দু কম ({shown}), তাই বেশি চেষ্টা লাগবে",
                                    f"आपके {nth} भाव में बिंदु कम हैं ({shown}), इसलिए अधिक प्रयास लगेगा"))
    karakas = chart.spouse if category == "marriage" else CATEGORY_KARAKAS[category]
    backing = [
        p for p in dict.fromkeys(dasha or ())
        if p in PLANET_LOCAL
        and (p in karakas or chart.house_of(p) in houses or any(chart.lord(h) == p for h in houses if chart.asc))
    ]
    if backing:
        score += len(backing)
        names = join_and((_planet_loc(p, lang) if lang != "hi" else planet(p, lang) for p in backing), lang)
        reasons.append(pick(lang, f"the running {names} dasha is tied to this matter", f"চলমান {names} দশা এই বিষয়ের সাথে যুক্ত",
                            f"चल रही {names} दशा इस विषय से जुड़ी है"))
    if not reasons:
        return score, ""
    return score, pick(lang, "In your chart: ", "আপনার কুণ্ডলীতে: ", "आपकी कुंडली में: ") + "; ".join(reasons) + pick(lang, ".", "।", "।")


def strength_of(score: int) -> str:
    return "peak" if score >= 7 else "strong" if score >= 5 else "moderate"


def _planet_digits(value: int, lang: str) -> str:
    return str(value).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) if lang == "bn" else str(value)
