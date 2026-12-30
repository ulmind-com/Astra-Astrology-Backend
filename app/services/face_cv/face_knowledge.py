"""The client's face-reading course as short passages the AI can look up.

One subject per passage, each in English, Bengali and Hindi, built from the same
tables the scan uses, so the AI and the Face Reading page never disagree.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from app.data import face_course_photo as photo
from app.data import face_detail_maps as long
from app.data.face_course_ask import GROUPS, QUESTIONS
from app.data.face_course_moles import BODY, FORM, MONEY_POINTS, OFF_FACE_POINTS, POINTS, ZONE_POINT
from app.data.face_detail_life import FACETS
from app.data.face_rule_text import FEATURE_NAMES, RULE_TEXT
from app.data.face_rules_seed import RULES
from app.services.face_cv.mole_rules import MOLE_ZONES

Tri = tuple[str, str, str]
SOURCE = "app/services/face_cv/face_knowledge.py"
# The bundle cuts longer passages in two, which would separate a rule from its title.
MAX_CHARS = 930

_FACE: Tri = ("Face reading", "মুখ দেখে বিচার", "चेहरा देखकर विचार")


def _title(name: Tri) -> str:
    return f"{_FACE[0]}: {name[0]} ({_FACE[1]}: {name[1]} / {_FACE[2]}: {name[2]})"


def _pack(name: Tri, facts: Iterable[Tri]) -> Iterator[tuple[str, str]]:
    """Whole facts only, each with its three languages together, up to the limit."""
    block: list[Tri] = []

    def text(rows: list[Tri]) -> str:
        return "\n".join(" ".join(r[i] for r in rows) for i in range(3))

    for fact in facts:
        if block and len(text([*block, fact])) > MAX_CHARS:
            yield _title(name), text(block)
            block = []
        block.append(fact)
    if block:
        yield _title(name), text(block)


def _say(head: Tri, body: Tri) -> Tri:
    ends = (".", "।", "।")
    return tuple(  # type: ignore[return-value]
        f"{h}: {b}" if b.rstrip().endswith((".", "।", "?", "!")) else f"{h}: {b}{e}"
        for h, b, e in zip(head, body, ends)
    )


def _measured() -> Iterator[tuple[str, str]]:
    for topic, name in photo.TOPICS.items():
        yield from _pack(name, (_say(*v) for k, v in photo.PHOTO.items() if k.split(".")[0] == topic))


def _forehead() -> Iterator[tuple[str, str]]:
    clear: Tri = ("clear line", "স্পষ্ট রেখা", "स्पष्ट रेखा")
    broken: Tri = ("broken line", "ভাঙা রেখা", "खंडित रेखा")
    for planet, name in photo.PLANETS.items():
        good, weak = photo.PLANET_LINES[planet]
        line: Tri = (f"{name[0]} line on the forehead", f"কপালে {name[1]} রেখা", f"माथे पर {name[2]} रेखा")
        yield from _pack(line, (_say(clear, good), _say(broken, weak)))
    yield from _pack(
        ("combinations of forehead lines", "কপালের রেখার যোগ", "माथे की रेखाओं के योग"),
        (_say(*v) for v in photo.LINE_COMBOS.values()),
    )


def _ages() -> Iterator[tuple[str, str]]:
    rows = []
    for _, span, name, theme, _patches in photo.AGE_REGIONS:
        when: Tri = (
            (f" (age {span[0]} to {span[1]})", f" ({span[0]} থেকে {span[1]} বছর)", f" ({span[0]} से {span[1]} वर्ष)")
            if span
            else (" (whole life)", " (সারা জীবন)", " (पूरा जीवन)")
        )
        rows.append(_say(tuple(n + w for n, w in zip(name, when)), theme))
    yield from _pack(("age by part of the face", "মুখের অংশে বয়স", "चेहरे के भाग से आयु"), rows)
    states: dict[str, Tri] = {
        "clear": ("Clear skin", "পরিষ্কার ত্বক", "साफ़ त्वचा"),
        "normal": ("Ordinary skin", "স্বাভাবিক ত্বক", "सामान्य त्वचा"),
        "dull": ("Dark or uneven skin", "গাঢ় বা অসমান ত্বক", "गहरी या असमान त्वचा"),
    }
    yield from _pack(
        ("clear and dull areas", "পরিষ্কার ও মলিন অংশ", "साफ़ और मलिन भाग"),
        (
            *(_say(states[k], v) for k, v in photo.REGION_STATE.items()),
            *(
                _say(title, tuple(f"{a} / {b}" for a, b in zip(good, care)))
                for _, title, good, care in photo.SKIN_SIGNS.values()
            ),
        ),
    )


def _health() -> Iterator[tuple[str, str]]:
    yield from _pack(
        ("body parts seen on the face", "মুখে শরীরের অংশ", "चेहरे पर शरीर के अंग"),
        (photo.HEALTH_NOTE, *(_say(area, organ) for _, area, organ, _ in photo.HEALTH_ZONES)),
    )
    for zone, area, organ, _ in photo.HEALTH_ZONES:
        name: Tri = tuple(f"{a}, {o}" for a, o in zip(area, organ))  # type: ignore[assignment]
        yield from _pack(name, long.HEALTH_MORE.get(zone, ()))


def _chakras() -> Iterator[tuple[str, str]]:
    yield from _pack(
        ("energy centres on the face", "মুখের চক্র", "चेहरे के चक्र"),
        (
            tuple(f"{name[i]} ({place[i]}): {theme[i]}; {care[i]}" for i in range(3))
            for _, name, place, theme, care, _, _ in photo.CHAKRAS
        ),
    )
    balance: tuple[Tri, Tri] = (("In balance", "ভারসাম্যে", "संतुलन में"), ("When low", "কমে গেলে", "कम होने पर"))
    for chakra, name, *_ in photo.CHAKRAS:
        yield from _pack(name, (_say(b, t) for b, t in zip(balance, long.CHAKRA_MORE.get(chakra, ()))))


def _remedies() -> Iterator[tuple[str, str]]:
    yield from _pack(("remedies", "প্রতিকার", "उपाय"), (_say(*v) for v in photo.REMEDIES.values()))
    for key, (name, _) in photo.REMEDIES.items():
        yield from _pack(name, long.REMEDY_STEPS.get(key, ()))


def _pairs() -> Iterator[tuple[str, str]]:
    el = photo.ELEMENT_NAMES
    relation: dict[str, Tri] = {
        "same": ("Same type", "একই ধরন", "एक ही प्रकार"),
        "builds": ("One feeds the other", "একটি অন্যটিকে পুষ্ট করে", "एक दूसरे को पोषित करता है"),
        "breaks": ("One restrains the other", "একটি অন্যটিকে আটকায়", "एक दूसरे को रोकता है"),
    }
    yield from _pack(
        ("face types of a couple", "দম্পতির মুখের ধরন", "दंपती के चेहरे के प्रकार"),
        (
            *(_say(relation[k], v) for k, v in photo.PAIR_GENERAL.items()),
            *(
                _say(
                    (
                        f"Woman {el[w][0]}, man {el[m][0]}",
                        f"নারী {el[w][1]}, পুরুষ {el[m][1]}",
                        f"महिला {el[w][2]}, पुरुष {el[m][2]}",
                    ),
                    text,
                )
                for (w, m), text in photo.PAIR_COURSE.items()
            ),
        ),
    )


def _asked() -> Iterator[tuple[str, str]]:
    for _, group, question, options in QUESTIONS:
        name = tuple(f"{g}: {q}" for g, q in zip(GROUPS[group], question))
        yield from _pack(name, (_say(option, reading) for _, option, reading in options))


_WHO: dict[str, Tri] = {
    "b": ("", "", ""),
    "f": ("woman", "নারী", "महिला"),
    "m": ("man", "পুরুষ", "पुरुष"),
}
_SHADE: dict[str, Tri] = {
    "light": ("light mole", "হালকা তিল", "हल्का तिल"),
    "black": ("black mole", "কালো তিল", "काला तिल"),
    "red": ("red mole", "লাল তিল", "लाल तिल"),
    "raised": ("raised mole", "উঁচু তিল", "उभरा तिल"),
}


def _mole(row: dict[str, Tri]) -> Iterator[Tri]:
    for key, text in row.items():
        if key == "name":
            continue
        who, _, shade = key.partition(".")
        head = [", ".join(x for x in (_WHO[who][i], _SHADE[shade][i] if shade else "") if x) for i in range(3)]
        yield _say((head[0], head[1], head[2]), text) if head[0] else text


def _named(place: Tri, row: dict[str, Tri]) -> Iterator[Tri]:
    """The place opens the text too: two places with the same words are two facts."""
    yield (
        f"What it means to have a {place[0]}.",
        f"এই জায়গায় তিল থাকলে কী ফল: {place[1]}।",
        f"इस जगह तिल होने का फल: {place[2]}।",
    )
    yield from _mole(row)


def _moles() -> Iterator[tuple[str, str]]:
    places: dict[str, list[Tri]] = {}
    for zone, point in ZONE_POINT.items():
        names = MOLE_ZONES[zone]["name"]
        places.setdefault(point, []).append((names["en"], names["bn"], names["hi"]))
    for point, row in POINTS.items():
        where = [OFF_FACE_POINTS[point]] if point in OFF_FACE_POINTS else places.get(point, [])
        spot = tuple(", ".join(p[i] for p in where) for i in range(3))
        name: Tri = (
            f"mole at chart point {point}" + (f", {spot[0]}" if where else ""),
            f"তিল, নকশার {point} নম্বর" + (f", {spot[1]}" if where else ""),
            f"तिल, चित्र का {point} नंबर" + (f", {spot[2]}" if where else ""),
        )
        yield from _pack(name, _named(name, row))
    money = ", ".join(sorted(MONEY_POINTS, key=int))
    yield from _pack(
        ("moles for money, and mole shape and colour", "ধনের তিল, তিলের আকার ও রং", "धन का तिल, तिल का आकार और रंग"),
        (
            (
                f"Chart points read for money: {money}.",
                f"ধনের জন্য দেখা হয় নকশার {money} নম্বর।",
                f"धन के लिए चित्र के {money} नंबर देखे जाते हैं।",
            ),
            *FORM.values(),
        ),
    )


def _body_moles() -> Iterator[tuple[str, str]]:
    for row in BODY.values():
        name = row["name"]
        title: Tri = (f"mole, {name[0]}", f"তিল, {name[1]}", f"तिल, {name[2]}")
        yield from _pack(title, _named(title, row))


def _option(key: str, english: str) -> Tri:
    feature, (bn, hi) = FEATURE_NAMES[key.split(":")[0]], RULE_TEXT[key]["label"]
    return (f"{feature[0]}, {english}", f"{feature[1]}, {bn}", f"{feature[2]}, {hi}")


def _options() -> Iterator[tuple[str, Tri]]:
    for rule in RULES:
        key = f"{getattr(rule['feature'], 'value', rule['feature'])}:{rule['option']}"
        if key in RULE_TEXT:
            yield key, _option(key, rule["label"])


def _full() -> Iterator[tuple[str, str]]:
    """The full reading in Bengali and Hindi; the English is a passage of its own."""
    for key, name in _options():
        yield _title(name), "\n".join(RULE_TEXT[key]["meaning"])


def _life() -> Iterator[tuple[str, str]]:
    topics: dict[str, Tri] = {
        "work": ("Work", "কাজ", "काम"),
        "money": ("Money", "অর্থ", "धन"),
        "love": ("Love and family", "ভালোবাসা ও পরিবার", "प्रेम और परिवार"),
        "mind": ("Mind", "মন", "मन"),
        "tip": ("Try this", "করে দেখুন", "यह करके देखें"),
    }
    for key, name in _options():
        if key in FACETS:
            yield from _pack(name, (_say(topics[t], text) for t, text in FACETS[key].items()))


def _planets() -> Iterator[tuple[str, str]]:
    parts: dict[str, Tri] = {
        "part": ("Seen in", "যেখানে দেখা যায়", "कहाँ दिखता है"),
        "nature": ("Nature", "স্বভাব", "स्वभाव"),
        "work": ("Work", "কাজ", "काम"),
        "care": ("Take care", "খেয়াল রাখুন", "ध्यान रखें"),
        "practice": ("Practice", "অভ্যাস", "अभ्यास"),
    }
    for planet, row in long.PLANET_FACE.items():
        n = photo.PLANETS[planet]
        name: Tri = (f"{n[0]} on the face", f"মুখে {n[1]}", f"चेहरे पर {n[2]}")
        yield from _pack(name, (_say(parts[k], text) for k, text in row.items()))


def _palaces() -> Iterator[tuple[str, str]]:
    states: tuple[Tri, ...] = (
        ("Clear skin", "পরিষ্কার ত্বক", "साफ़ त्वचा"),
        ("Ordinary skin", "স্বাভাবিক ত্বক", "सामान्य त्वचा"),
        ("Dark or uneven skin", "গাঢ় বা অসমান ত্বক", "गहरी या असमान त्वचा"),
    )
    for _, name, place, governs, clear, normal, dull, _spots in long.PALACES:
        title: Tri = tuple(f"{n}, {p}" for n, p in zip(name, place))  # type: ignore[assignment]
        yield from _pack(title, (_say(name, governs), *(_say(s, t) for s, t in zip(states, (clear, normal, dull)))))


def _elements() -> Iterator[tuple[str, str]]:
    for element, texts in long.BHUTA.items():
        n = long.BHUTA_NAMES[element]
        yield from _pack((f"{n[0]} element", f"{n[1]} তত্ত্ব", f"{n[2]} तत्व"), texts)
    yield from _pack(
        ("the two halves of the face", "মুখের দুই অর্ধেক", "चेहरे के दो आधे"),
        (*(_say(*v) for v in long.SYMMETRY.values()), *(_say(*v) for v in long.UNEVEN_PART.values())),
    )


def passages() -> list[tuple[str, str, str]]:
    """(title, text, source). One source per kind: the AI takes at most two
    passages from a source, so a single one would crowd out the rest."""
    groups = {
        SOURCE: _measured(),
        f"{SOURCE}#forehead": _forehead(),
        f"{SOURCE}#age": _ages(),
        f"{SOURCE}#health": _health(),
        f"{SOURCE}#chakra": _chakras(),
        f"{SOURCE}#remedy": _remedies(),
        f"{SOURCE}#couple": _pairs(),
        f"{SOURCE}#trait": _asked(),
        f"{SOURCE}#full": _full(),
        f"{SOURCE}#life": _life(),
        f"{SOURCE}#planet": _planets(),
        f"{SOURCE}#palace": _palaces(),
        f"{SOURCE}#element": _elements(),
        f"{SOURCE}#mole": _moles(),
        f"{SOURCE}#body-mole": _body_moles(),
    }
    return [(title, text, source) for source, items in groups.items() for title, text in items]
