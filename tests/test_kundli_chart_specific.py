"""Different people must get different Kundli readings, each true for their own chart."""

import re

import pytest

from app.schemas.astrology import KundliCalculateRequest
from app.services.astrology.kundli_house_readings import moon_side_yogas
from app.services.astrology.kundli_service import calculate_kundli

SIGNS = 12
PEOPLE = [
    ("male", 12, 3, 1975, 4, 10, 22.57, 88.36),
    ("female", 14, 8, 1996, 9, 35, 22.57, 88.36),
    ("male", 3, 2, 1990, 23, 20, 28.61, 77.2),
    ("female", 27, 11, 2001, 14, 45, 19.07, 72.87),
    ("male", 8, 6, 1984, 18, 5, 13.08, 80.27),
    ("female", 19, 10, 1968, 6, 30, 26.91, 75.78),
]


def _kundli(person, language="en"):
    gender, day, month, year, hour, minute, lat, lon = person
    return calculate_kundli(
        KundliCalculateRequest(
            name="Test", gender=gender, day=day, month=month, year=year, hour=hour, minute=minute, period="24H",
            place="India", latitude=lat, longitude=lon, timezone=5.5, timezone_name="Asia/Kolkata", language=language,
        )
    )


@pytest.fixture(scope="module")
def charts():
    return [_kundli(p) for p in PEOPLE]


def test_house_readings_differ_between_people(charts):
    for attr in ("career_wealth_effect_en", "relationship_family_effect_en", "overview_en"):
        for house in range(12):
            seen = {getattr(c.house_predictions[house], attr) for c in charts}
            assert len(seen) >= 5, (attr, house + 1, seen)


def test_house_signs_run_in_order_and_match_the_planets(charts):
    for c in charts:
        signs = [h.sign for h in c.house_predictions]
        assert len(set(signs)) == SIGNS  # Placidus cusps used to skip and repeat signs
        for d in c.planetary_dignities:
            house = c.house_predictions[d.house - 1]
            assert house.sign == d.sign and d.planet in house.occupants


def test_moon_yogas_follow_the_planets_beside_the_moon(charts):
    for c in charts:
        sign_of = {d.planet: d.house for d in c.planetary_dignities}
        after = {p for p in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn") if (sign_of[p] - sign_of["Moon"]) % 12 == 1}
        before = {p for p in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn") if (sign_of[p] - sign_of["Moon"]) % 12 == 11}
        names = {y.name for y in c.active_yogas_details}
        assert ("Durudhura Yoga" in names) == bool(after and before)
        assert ("Sunapha Yoga" in names) == bool(after and not before)
        assert ("Anapha Yoga" in names) == bool(before and not after)
        assert ("Kemadruma Yoga" in names) == (not after and not before)
        assert not any(n.startswith("Sinapha") for n in names)


def test_moon_yoga_ignores_sun_and_nodes():
    assert moon_side_yogas({"Sun": 2, "Rahu": 12, "Ketu": 2, "Mars": 5}) == []


def test_topic_points_are_from_the_chart(charts):
    for i, topic in enumerate(charts[0].topic_reports):
        cares = {tuple(c.topic_reports[i].watchouts) for c in charts}
        goods = {tuple(c.topic_reports[i].highlights) for c in charts}
        assert len(cares) >= 5, (topic.topic_key, cares)
        assert len(goods) >= 5, (topic.topic_key, goods)
        assert all(c.topic_reports[i].watchouts and c.topic_reports[i].highlights for c in charts)


@pytest.mark.parametrize("language,bad", [("en", r"[ঀ-৿ऀ-ॣ]"), ("bn", r"[A-Za-zऀ-ॣ]"), ("hi", r"[A-Za-zঀ-৿]")])
def test_new_texts_stay_in_one_language(charts, language, bad):
    for c in charts:
        for h in c.house_predictions:
            for attr in ("overview", "career_wealth_effect", "relationship_family_effect"):
                text = getattr(h, f"{attr}_{language}")
                assert text and not re.search(bad, text) and "{" not in text, text
        for y in c.active_yogas_details:
            if language != "en":
                assert not re.search(bad, getattr(y, f"name_{language}"))
