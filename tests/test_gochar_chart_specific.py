"""The Gochar reading has to follow the person's own birth chart.

The client reported that every kundli got nearly the same BNN result. These tests hold the
reading to the chart: nothing fires from the sky alone, and different charts read differently.
"""

import re
from types import SimpleNamespace

import pytest

from app.core import cache_keys
from app.schemas.astrology import GocharCalculateRequest, KPCalculateRequest
from app.services.astrology.bnn_transit import BirthChart, rate_window, transit_events
from app.services.astrology.gochar import bnn_5year_event_timeline, calculate_gochar_report

BIRTHS = [
    (1990, 5, 12, 6, 20, "AM", "male"),
    (1996, 11, 3, 9, 45, "PM", "female"),
    (2001, 2, 27, 1, 10, "PM", "male"),
    (1985, 8, 19, 4, 5, "AM", "female"),
]


def request(i: int = 0, *, language: str = "en", **changes) -> GocharCalculateRequest:
    year, month, day, hour, minute, period, gender = BIRTHS[i]
    body = {
        "name": "Test", "gender": gender, "day": day, "month": month, "year": year,
        "hour": hour, "minute": minute, "period": period, "place": "Delhi",
        "latitude": 28.6139, "longitude": 77.209, "timezone": 5.5,
        "timezone_name": "Asia/Kolkata", "transit_date": "2026-12-29", "transit_time": "12:00",
        "language": language,
    }
    return GocharCalculateRequest(**{**body, **changes})


@pytest.fixture(scope="module")
def reports():
    return [calculate_gochar_report(request(i)) for i in range(len(BIRTHS))]


def chart(asc: int, gender: str = "male", **natal: int) -> BirthChart:
    return BirthChart(
        [SimpleNamespace(name=n, sign_num=s) for n, s in natal.items()], gender, asc
    )


def keys(birth: BirthChart, **sky: int) -> set[str]:
    return {e["key"] for e in transit_events(birth, {k: {"sign_num": v} for k, v in sky.items()}, "en")}


# ------------------------------------------------- nothing fires from the sky alone


def test_jupiter_in_leo_or_cancer_needs_a_link_with_the_chart():
    # Leo is the 2nd house here and holds or sees none of the birth planets of children.
    assert "childbirth" not in keys(chart(4, Sun=2, Jupiter=8), Jupiter=5)
    assert "childbirth" in keys(chart(1, Sun=2, Jupiter=8), Jupiter=5)  # 5th house
    assert "childbirth" in keys(chart(4, Sun=5, Jupiter=8), Jupiter=5)  # over the natal Sun
    assert "home_shift" not in keys(chart(2, Moon=5), Jupiter=4)
    assert "home_shift" in keys(chart(2, Moon=4), Jupiter=4)


def test_saturn_in_pisces_gives_no_health_note_without_a_link():
    assert "health" not in keys(chart(1, Moon=3), Saturn=12)
    assert "health" in keys(chart(3, Moon=6), Saturn=12)  # 10th house


def test_transit_retrograde_alone_is_not_pending_karma():
    sky = {"Jupiter": {"sign_num": 5, "is_retrograde": True}}
    assert "vakri" not in {e["key"] for e in transit_events(chart(4, Jupiter=8), sky, "en")}


def test_no_health_watch_for_a_sign_alone(reports):
    for report in reports:
        for watch in report.medical_watches:
            if "Saturn" in watch.trigger or "Rahu" in watch.trigger:
                assert re.search(r"from (Lagna|Moon)|Combust|combust", watch.trigger), watch.trigger


# --------------------------------------------------------- different charts differ


def test_cards_name_this_chart(reports):
    for index in range(4):
        texts = [r.bnn_insights[index].detail for r in reports]
        assert len(set(texts)) == len(texts), texts
    assert all("1,2,3,5,7,9,11" not in b.detail for r in reports for b in r.bnn_insights)


def test_links_are_few_led_by_slow_planets_and_explain_the_natal_house(reports):
    for report in reports:
        links = report.lagna_overlays
        assert 8 <= len(links) <= 12
        assert links[0].transit_planet in ("Jupiter", "Saturn", "Rahu", "Ketu")
        assert all("In your chart" in o.effect for o in links if o.natal_planet != "Lagna")
    texts = [{o.effect for o in r.lagna_overlays} for r in reports]
    assert not set.intersection(*texts)


def test_no_window_text_is_shared_by_every_chart(reports):
    texts = [{w.description for w in r.bnn_event_windows} for r in reports]
    assert not set.intersection(*texts)


def test_each_year_names_at_most_four_areas(reports):
    for report in reports:
        assert 10 <= len(report.bnn_event_windows) <= 45
        for year in report.bnn_yearly_timeline:
            assert len(year.highlight_events) <= 4
            areas = [h.category for h in year.highlight_events]
            assert areas == year.active_categories and len(set(areas)) == len(areas)
    plans = {tuple(tuple(sorted(y.active_categories)) for y in r.bnn_yearly_timeline) for r in reports}
    assert len(plans) == len(reports)


def test_visa_is_never_filed_under_health(reports):
    for report in reports:
        for window in report.bnn_event_windows:
            if window.category == "health":
                assert "visa" not in window.description.lower()


def test_man_and_woman_with_the_same_birth_read_marriage_differently():
    man = calculate_gochar_report(request(1, gender="male"))
    woman = calculate_gochar_report(request(1, gender="female"))
    assert "Venus" in man.bnn_insights[2].detail
    assert man.bnn_insights[2].detail != woman.bnn_insights[2].detail


# ---------------------------------------------------------------- strength of a window


def test_strength_rises_with_points_and_dasha():
    birth = chart(1, Venus=1, Moon=4)
    base = {"care": False, "weights": [3], "double_transit": False, "jupiter_sign": 0, "lang": "en"}
    plain, _ = rate_window(birth, "marriage", sav=None, dasha=None, **base)
    points, why = rate_window(birth, "marriage", sav=[33] * 12, dasha=None, **base)
    dasha, _ = rate_window(birth, "marriage", sav=[33] * 12, dasha=("Venus", "Moon"), **base)
    assert plain < points < dasha
    assert "33" in why


# --------------------------------------------------------------------- robustness


@pytest.mark.parametrize("gender", ["male", "female"])
def test_timeline_works_with_only_names_and_signs(gender):
    from datetime import UTC, datetime

    planets = [{"name": "Moon", "sign_num": 4}, {"name": "Venus", "sign_num": 9}]
    result = bnn_5year_event_timeline(
        d1_planets=planets, natal_asc_sign=1, gender=gender,
        start=datetime(2026, 12, 29, tzinfo=UTC), language="en",
    )
    assert result


@pytest.mark.parametrize("language", ["en", "bn", "hi"])
def test_each_language_is_whole(language):
    report = calculate_gochar_report(request(1, language=language))
    texts = [t for e in report.event_triggers for t in (e.event, e.trigger, e.description)]
    texts += [t for b in report.bnn_insights for t in (b.title, b.highlight, b.detail)]
    texts += [o.effect for o in report.lagna_overlays]
    texts += [t for w in report.medical_watches for t in (w.title, w.trigger, w.guidance)]
    texts += [t for w in report.bnn_event_windows for t in (w.title, w.trigger, w.description)]
    texts += [y.year_summary for y in report.bnn_yearly_timeline]
    everything = "\n".join(texts)
    if language != "bn":
        assert not re.search(r"[\u0980-\u09ff]", everything)
    if language != "hi":
        # The danda is shared by both scripts.
        assert not re.search(r"[\u0900-\u0963\u0966-\u097f]", everything)
    if language != "en":
        words = set(re.findall(r"[A-Za-z]{3,}", everything)) - {"MNC", "BNN", "Astro", "Vastu"}
        assert not words, words
    assert not re.search(r"Sutra #|সূত্র #|सूत्र #|\\bNone\\b|\\bnan\\b", everything)


# --------------------------------------------------------------------- cache keys


def test_gender_is_part_of_every_personal_cache_key():
    man, woman = request(0, gender="male"), request(0, gender="female")
    assert cache_keys.gochar_natal_cache_key(man) != cache_keys.gochar_natal_cache_key(woman)
    fields = set(KPCalculateRequest.model_fields)
    man, woman = (
        KPCalculateRequest(**{k: v for k, v in p.model_dump().items() if k in fields and v is not None})
        for p in (man, woman)
    )
    assert cache_keys.dasha_cache_key(man) != cache_keys.dasha_cache_key(woman)
    assert cache_keys.kp_cache_key(man).split(":")[0:3] == cache_keys.kp_cache_key(woman).split(":")[0:3]
    assert "male" in cache_keys.kp_cache_key(man).split(":")
    assert "female" in cache_keys.kp_cache_key(woman).split(":")
