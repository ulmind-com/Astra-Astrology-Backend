"""Lal Kitab chart and Varshphal: every rule against the book it comes from.

Page numbers are those of the Goswami translation of the 1952 Lal Kitab, as
cited in app/services/astrology/lal_kitab_rules.py.
"""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.astrology import KundliCalculateRequest, LalKitabRequest
from app.services.astrology import lal_kitab_engine as E
from app.services.astrology import lal_kitab_rules as R
from app.services.astrology.kundli_service import calculate_kundli

client = TestClient(app)


# Every planet in the house given, the rest in house 12 unless named.
def chart(**houses: int) -> dict[str, int]:
    base = dict.fromkeys(R.PLANETS, 12)
    base.update(houses)
    return base


# ------------------------------------------------------------------ the tables


def test_matrix_has_every_year_and_each_row_moves_all_twelve_houses():
    assert sorted(R.VARSHPHAL_MATRIX) == list(range(1, 101))
    for year, row in R.VARSHPHAL_MATRIX.items():
        assert sorted(row) == list(range(1, 13)), year


def test_matrix_matches_the_books_worked_example_for_age_33():
    # p.755: "Transit of planets at the age of 33 years".
    assert R.VARSHPHAL_MATRIX[33] == (12, 2, 6, 10, 8, 3, 9, 1, 5, 7, 4, 11)


def test_matrix_first_column_repeats_every_twelve_years():
    cycle = [R.VARSHPHAL_MATRIX[y][0] for y in range(1, 13)]
    assert cycle == [1, 4, 9, 3, 11, 5, 7, 2, 12, 10, 8, 6]
    for year in range(13, 101):
        assert R.VARSHPHAL_MATRIX[year][0] == cycle[(year - 1) % 12], year


def test_relation_rows_name_every_other_planet_once():
    for planet, row in R.RELATIONS.items():
        named = [*row["friends"], *row["even"], *row["enemies"]]
        assert sorted(named) == sorted(set(R.PLANETS) - {planet}), planet


@pytest.mark.parametrize(
    ("of", "to", "expected"),
    [
        ("jupiter", "venus", "enemy"),  # p.71 row 1
        ("jupiter", "rahu", "even"),
        ("sun", "saturn", "enemy"),
        ("moon", "mercury", "friend"),
        ("mercury", "moon", "enemy"),  # one-sided, p.71-72 note i
        ("venus", "moon", "enemy"),
        ("moon", "venus", "even"),
        ("saturn", "mars", "enemy"),  # p.71 note i
        ("mars", "saturn", "even"),
        ("rahu", "mercury", "friend"),
        ("ketu", "mars", "enemy"),
    ],
)
def test_relations_follow_the_p71_table(of, to, expected):
    assert E.relation(of, to) == expected


def test_a_planet_is_debilitated_seventh_from_where_it_is_exalted():
    # p.88 note (f), for the seven planets with a single house each.
    for planet in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"):
        (ex,) = R.EXALTED_IN[planet]
        (deb,) = R.DEBILITATED_IN[planet]
        assert E._shift(ex, 7) == deb, planet


def test_no_exaltation_in_5_8_11_and_no_debilitation_in_2_5_11():
    exalted = {h for houses in R.EXALTED_IN.values() for h in houses}
    debilitated = {h for houses in R.DEBILITATED_IN.values() for h in houses}
    assert not exalted & {5, 8, 11}
    assert not debilitated & {2, 5, 11}


def test_cycle_35_adds_up_and_starts_with_jupiter():
    assert sum(y for _, y in R.CYCLE_35) == 35
    assert E.cycle_35(0)["planet"] == "jupiter"
    assert E.cycle_35(6.5)["planet"] == "sun"
    assert E.cycle_35(8.2)["planet"] == "moon"
    assert E.cycle_35(34.9)["planet"] == "ketu"
    second = E.cycle_35(35.0)
    assert second["planet"] == "jupiter" and second["round"] == 2 and second["from_age"] == 35


# ------------------------------------------------------------------ sleeping


def test_planet_in_its_pakka_ghar_is_always_awake():
    # p.116: "A planet in its own house (for example Venus in H.No.7 ...) awake"
    result = E.dormancy("venus", chart(venus=7))
    assert result == {"dormant": False, "own_house": True, "reasons": [{"rule": "own_house"}]}


def test_planet_sleeps_when_the_house_it_aspects_is_empty():
    houses = chart(mars=1, saturn=8, rahu=8, ketu=2)  # house 7 empty
    result = E.dormancy("mars", houses)
    assert result["dormant"]
    assert any(r["rule"] == "aspects_blank" and r["houses"] == [7] for r in result["reasons"])


def test_planet_wakes_when_the_house_it_aspects_has_a_planet():
    houses = chart(mars=1, saturn=7, rahu=8, ketu=2)
    assert not E.dormancy("mars", houses)["dormant"]


def test_empty_second_house_puts_tenth_house_planets_to_sleep():
    houses = chart(moon=10, mars=4, ketu=4)  # nothing in 2
    reasons = E.dormancy("moon", houses)["reasons"]
    assert {"rule": "blank_house", "blank": 2, "house": 10, "source": "p.117"} in reasons


def test_empty_prior_side_puts_houses_7_to_12_to_sleep():
    houses = dict(zip(R.PLANETS, (7, 8, 9, 10, 11, 12, 7, 9, 10), strict=True))
    for planet in R.PLANETS:
        state = E.dormancy(planet, houses)
        if houses[planet] in R.FIXED_HOUSES[planet]:
            assert not state["dormant"]
        else:
            assert any(r["rule"] == "prior_side_blank" for r in state["reasons"]), planet


def test_blank_house_without_any_aspect_sleeps_and_names_its_awakener():
    houses = chart(sun=1, moon=4)  # house 3 is empty and nothing aspects it
    row = next(r for r in E.house_table(houses, "en") if r["house"] == 3)
    assert row["sleeping"] and row["awakened_by"] == "mercury"
    seventh = next(r for r in E.house_table(houses, "en") if r["house"] == 7)
    assert seventh["blank"] and not seventh["sleeping"]  # house 1 aspects it


# ------------------------------------------------------------------ relations


def test_aspects_go_one_way_with_the_books_strengths():
    houses = chart(sun=1, saturn=7, mercury=3, venus=9, mars=8, moon=2)
    aspects = {(a["from_house"], a["to_house"]): a for a in E.aspect_table(houses, "en")}
    assert aspects[(1, 7)]["strength"] == 100
    assert aspects[(3, 9)]["strength"] == 50 and aspects[(3, 11)]["strength"] == 50
    assert aspects[(8, 2)]["inverse"] and aspects[(8, 2)]["strength"] == 100
    pair = aspects[(1, 7)]["pairs"][0]
    assert (pair["from"], pair["to"], pair["relation"]) == ("sun", "saturn", "enemy")
    assert (7, 1) not in aspects


def test_confrontation_foundation_deception_and_assistance_houses():
    houses = chart(sun=1, saturn=8, moon=9, mars=10, mercury=5)
    rel = E.house_relations(houses, "en")
    assert any(x["from_house"] == 1 and x["to_house"] == 8 for x in rel["confrontation"])
    assert any(x["from_house"] == 1 and x["to_house"] == 9 for x in rel["foundation"])
    assert any(x["from_house"] == 1 and x["to_house"] == 10 for x in rel["deception"])
    assert any(x["from_house"] == 1 and x["to_house"] == 5 for x in rel["mutual_assistance"])


# ------------------------------------------------------------------ debts


@pytest.mark.parametrize(
    ("houses", "debt"),
    [
        (chart(venus=9), "pitri"),
        (chart(rahu=2, ketu=8), "pitri"),
        (chart(rahu=5, ketu=11), "swa"),
        (chart(ketu=4, rahu=10), "matri"),
        (chart(sun=7), "stri"),
        (chart(mercury=1), "bandhu"),
        (chart(moon=3), "behen"),
        (chart(mars=10), "nirdayi"),
        (chart(sun=12, venus=1, mars=1), "ajanma"),
        (chart(mars=6), "daivik"),
    ],
)
def test_each_debt_is_found_from_its_p134_conditions(houses, debt):
    found = {d["id"] for d in E.debts(houses, "en")}
    assert debt in found


def test_no_debt_when_no_enemy_sits_in_the_root_houses():
    houses = {
        "sun": 1,
        "moon": 4,
        "mars": 3,
        "mercury": 7,
        "jupiter": 2,
        "venus": 7,
        "saturn": 8,
        "rahu": 3,
        "ketu": 9,
    }
    assert E.debts(houses, "en") == []


# ------------------------------------------------------------------ kinds of chart


def _kinds(houses):
    return {k["id"] for k in E.chart_kinds(houses, "en")}


def test_half_blind_chart_is_sun_4_with_saturn_7():
    assert "half_blind" in _kinds(chart(sun=4, saturn=7))
    assert "half_blind" not in _kinds(chart(sun=4, saturn=8))


def test_blind_chart_from_enemies_or_debilitated_jupiter_in_the_tenth():
    assert "blind" in _kinds(chart(sun=10, saturn=10))
    assert "blind" in _kinds(chart(jupiter=10))
    assert "blind" not in _kinds(chart(sun=10, moon=10))


def test_adult_minor_and_religious_charts():
    assert "adult" in _kinds(chart(mercury=6, sun=5))
    empty_kendras = {
        "sun": 2,
        "moon": 3,
        "mars": 5,
        "mercury": 6,
        "jupiter": 8,
        "venus": 9,
        "saturn": 11,
        "rahu": 12,
        "ketu": 6,
    }
    assert "adolescent" in _kinds(empty_kendras)
    assert "adolescent" in _kinds({**empty_kendras, "saturn": 1, "rahu": 4, "ketu": 10})
    assert "religious" in _kinds(chart(rahu=4, ketu=10))
    assert "religious" in _kinds(chart(saturn=5, jupiter=5))


def test_blind_combinations_are_marked_on_conjunctions():
    conj = E.conjunctions(chart(jupiter=3, moon=3), "en")
    assert conj and conj[0]["blind_combination"]
    eclipse = E.conjunctions(chart(sun=5, rahu=5, ketu=11), "en")
    assert any(c["eclipse"] == "full" for c in eclipse)


# ------------------------------------------------------------------ varshphal


def test_annual_houses_follow_the_age_row():
    natal = chart(sun=1, moon=2)
    annual = E.annual_houses(natal, 33)
    assert annual["sun"] == 12 and annual["moon"] == 2  # p.755 example


def test_running_year_starts_at_one_and_turns_on_the_birthday():
    born = date(2000, 5, 10)
    assert E.running_year(born, date(2000, 5, 10)) == 1
    assert E.running_year(born, date(2001, 5, 9)) == 1
    assert E.running_year(born, date(2001, 5, 10)) == 2
    assert E.year_span(born, 1) == (date(2000, 5, 10), date(2001, 5, 9))
    assert E.year_span(born, 34) == (date(2033, 5, 10), date(2034, 5, 9))
    leap = date(2004, 2, 29)
    assert E.running_year(leap, date(2005, 2, 28)) == 2
    with pytest.raises(ValueError):
        E.running_year(born, date(1999, 1, 1))


def test_planet_of_deceit_and_planet_of_luck():
    natal = chart(saturn=10, mars=1, moon=4, sun=7)
    row = R.VARSHPHAL_MATRIX
    year = next(y for y in row if row[y][9] == 10)  # natal 10 stays in 10
    result = E.varshphal(natal, date(1990, 1, 1), year, "en")
    assert "saturn" in result["deceit_planets"]
    assert set(result["luck_planets"]) == {
        p for p, h in E.annual_houses(natal, year).items() if h == 2
    }


def test_varshphal_refuses_years_outside_the_table():
    with pytest.raises(ValueError):
        E.varshphal(chart(), date(1990, 1, 1), 101, "en")


# ------------------------------------------------------------------ whole report


def _payload(**kw):
    base = {
        "day": 15,
        "month": 8,
        "year": 1990,
        "hour": 14,
        "minute": 30,
        "latitude": 22.5726,
        "longitude": 88.3639,
        "timezone": 5.5,
        "timezone_name": "Asia/Kolkata",
    }
    base.update(kw)
    return LalKitabRequest(**base)


def test_houses_agree_with_the_kundli_d1_chart():
    for args in (
        {},
        {"day": 1, "month": 1, "year": 2001, "hour": 4, "minute": 5},
        {
            "day": 29,
            "month": 2,
            "year": 1964,
            "hour": 23,
            "minute": 59,
            "latitude": 28.61,
            "longitude": 77.21,
        },
    ):
        lk = E.build_report(_payload(**args))
        kundli = calculate_kundli(
            KundliCalculateRequest(
                period="24H",
                **{
                    k: v
                    for k, v in _payload(**args).model_dump().items()
                    if k in KundliCalculateRequest.model_fields and k not in ("period",)
                },
            )
        )
        d1 = {p.name.lower(): p.house_num for p in kundli.d1_planets}
        for planet in R.PLANETS:
            assert lk["natal_houses"][planet] == d1[planet], (args, planet)


def test_birthday_planet_changes_at_sunrise_not_midnight():
    # 1 January 2024 was a Monday; sunrise in Kolkata was about 06:15.
    before = E.build_report(_payload(day=1, month=1, year=2024, hour=4, minute=0))
    after = E.build_report(_payload(day=1, month=1, year=2024, hour=10, minute=0))
    assert before["birthday_planet"]["planet"] == "sun"
    assert after["birthday_planet"]["planet"] == "moon"


def test_report_in_three_languages_and_for_a_chosen_year():
    for lang in ("en", "bn", "hi"):
        report = E.build_report(_payload(language=lang, varshphal_year=34))
        assert report["varshphal"]["year"] == 34
        assert report["varshphal"]["starts"] == "2023-08-15"
        assert len(report["natal"]["planets"]) == 9
        assert all(p["remedies"] is not None for p in report["natal"]["planets"])


def test_ayanamsa_choice_does_not_leak_into_the_next_calculation():
    from app.services.astrology.ephemeris import DEFAULT_SID_MODE, current_sid_mode

    E.build_report(_payload(ayanamsa="krishnamurti", minute=31))
    assert current_sid_mode() == DEFAULT_SID_MODE


def test_beyond_the_table_the_report_says_so_instead_of_guessing():
    report = E.build_report(_payload(year=1900))
    assert report["varshphal"] is None and report["varshphal_note"]


# ------------------------------------------------------------------ API


def test_endpoint_returns_the_chart():
    body = _payload(varshphal_year=10).model_dump()
    res = client.post("/api/v1/astrology/lal-kitab", json=body)
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["varshphal"]["year"] == 10 and len(data["natal"]["houses"]) == 12


@pytest.mark.parametrize(
    "bad",
    [
        {"hour": None},
        {"day": 31, "month": 2},
        {"year": 2099},
        {"period": "PM", "hour": 0},
        {"varshphal_year": 101},
        {"latitude": None},
    ],
)
def test_endpoint_rejects_bad_birth_details(bad):
    body = {**_payload().model_dump(), **bad}
    res = client.post("/api/v1/astrology/lal-kitab", json=body)
    assert res.status_code == 422, res.text
