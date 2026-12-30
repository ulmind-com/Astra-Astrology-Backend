"""The Badhak planet: the client's table, a reading from each chart, and its forbidden stone."""

import re
from datetime import datetime
from types import SimpleNamespace

import pytest

from app.services.ai.groq_service import _badhak_facts, _stone_advice, _stone_line, sanitize_kundli_context
from app.services.astrology.badhak import BADHAK_GEMS, SIGN_LORDS, badhak_house, badhak_lord, read_badhak, read_dasha
from app.services.astrology.kundli_house_readings import PLANETS, ChartFacts
from app.services.copilot import _remedy_focus
from tests.test_kundli_chart_specific import PEOPLE, _kundli

# Aries to Pisces, from the client's document.
CLIENT_TABLE = [
    (11, "Saturn"), (9, "Saturn"), (7, "Jupiter"), (11, "Venus"), (9, "Mars"), (7, "Jupiter"),
    (11, "Sun"), (9, "Moon"), (7, "Mercury"), (11, "Mars"), (9, "Venus"), (7, "Mercury"),
]
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
FOREIGN = {"en": r"[ঀ-৿ऀ-ॣ]", "bn": r"[A-Za-zऀ-ॣ]", "hi": r"[A-Za-zঀ-৿]"}
STONES = ("life_stone", "lucky_stone", "career_stone")


@pytest.fixture(scope="module")
def charts():
    return [_kundli(p) for p in PEOPLE]


def _badhak(chart):
    items = [d for d in chart.doshas_analysis if d.key == "badhak"]
    assert len(items) == 1
    return items[0]


def _facts(asc: int, **moved: int) -> ChartFacts:
    houses = {p: i + 1 for i, p in enumerate(PLANETS)} | moved
    return ChartFacts(asc_sign_idx=asc, planet_houses=houses, sign_lords=list(SIGN_LORDS))


def test_twelve_lagnas_match_the_client_table():
    assert [(badhak_house(i), badhak_lord(i)) for i in range(12)] == CLIENT_TABLE
    # The Lagna lord's own stone therefore always stays wearable.
    assert all(badhak_lord(i) != SIGN_LORDS[i] for i in range(12))


def test_every_lagna_and_house_gives_its_own_clean_reading():
    for asc in range(12):
        planet = badhak_lord(asc)
        remedies = set()
        for house in range(1, 13):
            r = read_badhak(_facts(asc, **{planet: house}), transit_signs={"Saturn": house - 1, "Jupiter": (house + 4) % 12})
            assert (r.planet, r.placed, r.house) == (planet, house, badhak_house(asc))
            remedies.add(r.remedy[0])
            for text in (r.summary, r.status, r.remedy, *(t for _, title, body in r.details for t in (title, body))):
                for i, lang in enumerate(("en", "bn", "hi")):
                    assert text[i] and "{" not in text[i] and ".." not in text[i] and "।।" not in text[i], text[i]
                    assert not re.search(FOREIGN[lang], text[i]), text[i]
        assert len(remedies) == 12


def test_planets_beside_it_name_the_houses_they_rule():
    # Aries Lagna: Saturn is Badhak. The Moon rules the 4th house.
    alone = read_badhak(_facts(0, Saturn=5, **{p: 12 for p in PLANETS if p != "Saturn"}))
    joined = read_badhak(_facts(0, Saturn=5, Moon=5, **{p: 12 for p in PLANETS if p not in ("Saturn", "Moon")}))
    text = lambda r: next(body[0] for key, _, body in r.details if key == "with")  # noqa: E731
    assert "4th house" not in text(alone)
    assert "Moon, ruler of your 4th house" in text(joined)


def test_each_person_gets_their_own_reading(charts):
    items = [_badhak(c) for c in charts]
    for c, item in zip(charts, items, strict=True):
        asc = next(h.sign for h in c.house_predictions if h.house == 1) if hasattr(c.house_predictions[0], "house") else c.house_predictions[0].sign
        house, planet = CLIENT_TABLE[SIGNS.index(asc.split(" ")[0])]
        placed = next(d.house for d in c.planetary_dignities if d.planet == planet)
        assert item.planet == planet
        assert re.findall(r"\d+", item.specific_type_en) == [str(house), str(placed)]
    for key in ("place", "with", "time"):
        assert len({next(x.text_en for x in i.details if x.key == key) for i in items}) >= 5, key
    assert len({i.remedy_en for i in items}) == len(items)


def test_it_is_active_only_in_its_own_dasha(charts):
    for c in charts:
        item = _badhak(c)
        now = c.current_dasha
        assert item.is_present == (item.planet in (now.mahadasha_lord, now.antardasha_lord))
        assert item.status_label_en.startswith("Active until" if item.is_present else "Not active")


def test_next_dasha_is_the_first_one_after_today():
    sub = lambda lord, a, b: SimpleNamespace(lord=lord, start_date=a, end_date=b, antardashas=[])  # noqa: E731
    cards = [
        SimpleNamespace(lord="Moon", start_date="01-01-2020", end_date="01-01-2030", antardashas=[
            sub("Mars", "01-01-2026", "01-01-2027"), sub("Saturn", "01-01-2027", "01-08-2028")]),
        sub("Saturn", "01-01-2060", "01-01-2079"),
    ]
    now = SimpleNamespace(mahadasha_lord="Moon", antardasha_lord="Mars", end_date="01-01-2027")
    today = datetime(2026, 6, 1).date()
    d = read_dasha("Saturn", cards, now, today)
    assert (d.running, str(d.next_start), str(d.next_end)) == ("", "2027-01-01", "2028-08-01")
    assert (read_dasha("Mars", cards, now, today).running, str(read_dasha("Mars", cards, now, today).until)) == ("antar", "2027-01-01")


def test_its_stone_is_never_advised_anywhere(charts):
    flagged = 0
    for c in charts:
        planet = _badhak(c).planet
        gem = BADHAK_GEMS[planet][0]
        for name in STONES:
            stone = getattr(c.remedies, name)
            assert stone.avoid == (stone.ruling_planet == planet)
            if stone.avoid:
                flagged += 1
                assert stone.metal == stone.finger == stone.wearing_day == "Do not wear"
                for lang in ("en", "bn", "hi"):
                    assert _stone_line(stone, lang) == _stone_advice(stone, lang)
                assert "Never wear" in _stone_advice(stone, "en")
        for topic in c.topic_reports:
            assert gem not in (topic.remedy_note or "") or "Do not wear" in topic.remedy_note
    assert flagged


@pytest.mark.parametrize("language", ["en", "bn", "hi"])
def test_the_ai_is_told_about_it(charts, language):
    facts = _badhak_facts(charts[4].doshas_analysis, language)
    assert facts["strength"] and set(facts["reading"]) == {"place", "with", "time", "gem"}
    assert all(facts["reading"].values()) and facts["remedy"] and facts["position"]
    assert _badhak_facts([], language) is None


def test_the_copilot_gives_no_stone_for_it():
    # Scorpio Lagna: the Moon is Badhak. Leo Lagna: it is not.
    kept = _remedy_focus(sade_sati=None, antardasha_lord="Moon", language="en", lagna="Leo")
    held = _remedy_focus(sade_sati=None, antardasha_lord="Moon", language="en", lagna="Scorpio")
    unknown = _remedy_focus(sade_sati=None, antardasha_lord="Moon", language="en")
    assert kept.gemstone and not kept.gemstone_caution
    assert not held.gemstone and "Never wear Pearl" in held.gemstone_caution
    assert unknown.gemstone and not unknown.gemstone_caution
    assert held.beej_mantra


def test_the_chat_context_names_doshas_and_the_badhak_planet(charts):
    c = charts[4]
    text = sanitize_kundli_context({"doshas_analysis": [d.model_dump() for d in c.doshas_analysis]})
    present = [d.dosha_name for d in c.doshas_analysis if d.is_present and d.key != "badhak"]
    assert present and all(name in text for name in present)
    assert "Badhak planet (every chart has one): Moon" in text
    assert "NEVER advise the gemstone of Moon" in text
