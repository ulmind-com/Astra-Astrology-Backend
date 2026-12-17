"""Tajika Varshaphala, Parashari aspects and the English PDF remedy tables are read
from the chart, not hardcoded."""

import pytest

from app.services.astrology import tajika
from app.services.astrology.graha_drishti import aspect_tables, planet_natures
from app.services.astrology.kundli_pdf_generator import (
    _friendly_signs,
    _personal_remedy_tables,
    _tajika_story_blocks,
)

# ---------------------------------------------------------------- Tajika building blocks


def test_day_night_return():
    assert tajika.is_day_chart(asc=0.0, sun=200.0)  # Sun in the 7th-12th half: above horizon
    assert tajika.is_day_chart(asc=0.0, sun=355.0)
    assert not tajika.is_day_chart(asc=0.0, sun=10.0)
    assert not tajika.is_day_chart(asc=100.0, sun=150.0)


def test_punya_saham_day_and_night():
    # Day: Moon - Sun + Asc; Asc (50) lies between Sun (10) and Moon (100): no extra sign.
    assert tajika.punya_saham(asc=50.0, sun=10.0, moon=100.0, is_day=True) == pytest.approx(140.0)
    # Asc (200) not between Sun (10) and Moon (100): add 30.
    assert tajika.punya_saham(asc=200.0, sun=10.0, moon=100.0, is_day=True) == pytest.approx(320.0)
    # Night: Sun - Moon + Asc; arc from Moon (100) forward to Sun (10) holds Asc 200.
    assert tajika.punya_saham(asc=200.0, sun=10.0, moon=100.0, is_day=False) == pytest.approx(110.0)


def test_muntha_advances_one_sign_per_year():
    pos = dict.fromkeys(tajika.SEVEN, 0.0) | {"Sun": 200.0}
    res = tajika.compose_varshaphala(
        natal_asc_sign=10, age_years=22, varsha_asc=75.0, positions=pos
    )
    assert res["muntha_sign"] == "Scorpio"  # Capricorn + 22 signs
    assert res["varsha_lagna_sign"] == "Gemini"
    assert res["muntha_house"] == 6 and res["muntha_favourable"] is False
    assert res["muntha_lord"] == "Mars"


@pytest.mark.parametrize(
    ("lon", "lord"),
    [
        (0.0, "Jupiter"),
        (5.99, "Jupiter"),
        (6.0, "Venus"),
        (29.9, "Saturn"),
        (30.0, "Venus"),
        (135.0, "Saturn"),
        (138.0, "Mercury"),
        (126.0, "Venus"),
        (359.0, "Saturn"),
    ],
)
def test_egyptian_hadda(lon, lord):
    assert tajika.hadda_lord(lon) == lord


def test_drekkana_and_navamsa_lords():
    assert tajika.drekkana_lord(5.0) == "Mars"  # Aries 1st decan: Aries
    assert tajika.drekkana_lord(15.0) == "Sun"  # 2nd: Leo
    assert tajika.drekkana_lord(25.0) == "Jupiter"  # 3rd: Sagittarius
    assert tajika.navamsa_lord(0.0) == "Mars"  # Aries navamsa 1: Aries
    assert tajika.navamsa_lord(30.0) == "Saturn"  # Taurus navamsa 1: Capricorn
    assert tajika.navamsa_lord(29.99) == "Jupiter"  # Aries navamsa 9: Sagittarius
    for k in range(108):  # every boundary lands in its own navamsa
        assert tajika.navamsa_lord(k * 30.0 / 9) == tajika.SIGN_LORDS[k % 12]


def test_uccha_bala_ends():
    assert tajika.uccha_bala("Sun", 10.0) == pytest.approx(20.0)
    assert tajika.uccha_bala("Sun", 190.0) == pytest.approx(0.0)
    assert tajika.uccha_bala("Saturn", 290.0) == pytest.approx(10.0)


def test_tajika_aspects():
    assert [tajika.tajika_aspect(h) for h in range(1, 13)] == [
        "inimical",
        None,
        "friendly",
        "inimical",
        "friendly",
        None,
        "inimical",
        None,
        "friendly",
        "inimical",
        "friendly",
        None,
    ]


def test_year_lord_must_aspect_the_lagna():
    rows = [
        {"planet": "Jupiter", "aspect": None, "bala": 15.0},
        {"planet": "Sun", "aspect": "friendly", "bala": 9.0},
        {"planet": "Mars", "aspect": "inimical", "bala": 8.0},
    ]
    assert tajika.select_year_lord(rows)[0] == "Sun"


def test_year_lord_when_none_aspects_takes_most_offices():
    rows = [
        {"planet": "Jupiter", "aspect": None, "bala": 15.0},
        {"planet": "Moon", "aspect": None, "bala": 5.0},
        {"planet": "Moon", "aspect": None, "bala": 5.0},
    ]
    planet, reason = tajika.select_year_lord(rows)
    assert planet == "Moon" and "most offices" in reason


def test_tri_rashi_pati_follows_day_or_night():
    pos = dict.fromkeys(tajika.SEVEN, 0.0)
    day = tajika.compose_varshaphala(
        natal_asc_sign=1, age_years=0, varsha_asc=0.0, positions=pos | {"Sun": 300.0}
    )
    night = tajika.compose_varshaphala(
        natal_asc_sign=1, age_years=0, varsha_asc=0.0, positions=pos | {"Sun": 20.0}
    )
    tri = lambda r: next(b["planet"] for b in r["office_bearers"] if b["role"] == "Tri-rashi pati")  # noqa: E731
    assert (tri(day), tri(night)) == ("Sun", "Jupiter")  # Aries Varsha Lagna


@pytest.mark.skipif(not tajika.HAS_SWISSEPH, reason="needs the JPL ephemeris")
@pytest.mark.parametrize(
    ("y", "m", "d"), [(2004, 6, 30), (1985, 1, 15), (1996, 2, 29), (1990, 12, 31)]
)
def test_solar_return_is_exact(y, m, d):
    from app.services.astrology.ephemeris import swe

    tajika._set_ayanamsa("lahiri")
    natal_sun = tajika._sun_lon(swe.julday(y, m, d, 6.0))
    res = tajika.calculate_varshaphala(
        natal_sun=natal_sun,
        natal_asc_sign=4,
        birth_year=y,
        birth_month=m,
        birth_day=d,
        target_year=2026,
        latitude=22.57,
        longitude=88.36,
        tz_offset=5.5,
    )
    jd = tajika.solar_return_jd(natal_sun, 2026, m, d)
    assert abs(((tajika._sun_lon(jd) - natal_sun + 180) % 360) - 180) * 3600 < 0.01  # arcseconds
    assert res["age_years"] == 2026 - y
    assert res["year_lord"] in tajika.SEVEN
    assert "2026" in res["varsha_pravesh"] or "2027" in res["varsha_pravesh"]


def test_before_birth_year_returns_none():
    assert (
        tajika.calculate_varshaphala(
            natal_sun=0.0,
            natal_asc_sign=1,
            birth_year=2030,
            birth_month=1,
            birth_day=1,
            target_year=2026,
            latitude=0.0,
            longitude=0.0,
            tz_offset=0.0,
        )
        is None
    )


# ---------------------------------------------------------------- Parashari aspects


def base_positions(**over):
    pos = {
        "Sun": 5.0,
        "Moon": 95.0,
        "Mars": 185.0,
        "Mercury": 35.0,
        "Jupiter": 245.0,
        "Venus": 65.0,
        "Saturn": 305.0,
        "Rahu": 125.0,
        "Ketu": 305.0,
    }
    pos.update(over)
    return pos


def test_special_aspects_and_seventh():
    res = aspect_tables(base_positions(), asc_sign=1)
    by = {p["planet"]: p for p in res["planets"]}
    assert (
        by["Mars"]["house"] == 7 and by["Mars"]["seventh"] == 1 and by["Mars"]["special"] == [10, 2]
    )
    assert by["Jupiter"]["house"] == 9 and by["Jupiter"]["special"] == [1, 5]
    assert by["Saturn"]["house"] == 11 and by["Saturn"]["special"] == [1, 8]
    assert by["Sun"]["special"] == []


def test_house_rows_list_real_aspecting_planets():
    res = aspect_tables(base_positions(), asc_sign=1)
    house1 = res["houses"][0]
    assert sorted(house1["malefic"]) == ["Mars", "Saturn"]
    assert house1["benefic"] == ["Jupiter"]
    assert house1["verdict"].startswith("Mixed")
    # Not the old "Jupiter, Venus" for every house.
    assert len({tuple(h["benefic"]) for h in res["houses"]}) > 1


def test_moon_and_mercury_nature():
    waxing = planet_natures(base_positions(Moon=95.0, Sun=5.0))
    waning = planet_natures(base_positions(Moon=300.0, Sun=5.0))
    assert waxing["Moon"] == "benefic" and waning["Moon"] == "malefic"
    assert planet_natures(base_positions(Mercury=8.0))["Mercury"] == "malefic"  # with the Sun
    assert planet_natures(base_positions(Mercury=35.0))["Mercury"] == "benefic"


# ---------------------------------------------------------------- PDF tables


def stone(planet, name):
    return {
        "stone_name": name,
        "sanskrit_name": "X",
        "ruling_planet": planet,
        "metal": "Gold",
        "finger": "Index",
        "wearing_day": "Thursday",
        "beej_mantra_en": f"Om {planet}",
        "benefit": "b",
    }


def test_remedy_tables_come_from_the_chart():
    rem = {
        "life_stone": stone("Saturn", "Blue Sapphire"),
        "lucky_stone": stone("Venus", "Diamond"),
        "career_stone": stone("Saturn", "Blue Sapphire"),
        "rudraksha_recommendation_en": "7 Mukhi",
        "ishta_devata_en": "Kali",
        "lucky_colors_en": ["Blue"],
        "lucky_numbers": [8, 5, 6],
        "favorable_direction_en": "West",
    }
    gems, mantras, factors = (rows for _, _, rows in _personal_remedy_tables(rem, asc_sign=10))
    assert [r[2] for r in gems[1:]] == ["Saturn", "Venus", "Saturn"]
    assert [r[0] for r in mantras[1:-1]] == ["Saturn", "Venus"]  # Saturn once
    assert mantras[1][2] == "23,000"
    flat = " ".join(" ".join(r) for r in factors)
    assert "8, 5, 6" in flat and "7 Mukhi" in flat and "Kali" in flat
    assert "Yellow Sapphire" not in " ".join(" ".join(r) for r in gems)


def test_friendly_signs_follow_the_lagna_lord():
    assert _friendly_signs("Saturn") == [
        "Taurus",
        "Gemini",
        "Virgo",
        "Libra",
        "Capricorn",
        "Aquarius",
    ]
    assert _friendly_signs("Sun") == ["Aries", "Cancer", "Leo", "Scorpio", "Sagittarius", "Pisces"]


def test_missing_remedies_do_not_crash():
    gems, mantras, factors = (rows for _, _, rows in _personal_remedy_tables({}, asc_sign=1))
    assert gems[1][0] == "Not available"
    assert mantras[-1][0] == "Maha Mrityunjaya"


def test_varshaphala_blocks_show_computed_values():
    pos = dict.fromkeys(tajika.SEVEN, 0.0) | {"Sun": 200.0, "Moon": 40.0}
    tj = tajika.compose_varshaphala(natal_asc_sign=10, age_years=22, varsha_asc=75.0, positions=pos)
    tj["varsha_pravesh"] = "01 Jul 2026, 05:49 (UTC+5:30)"
    blocks = _tajika_story_blocks(tj, 2026, {"quarters": [{"title": "Q1", "guidance": "g1"}]})
    core = {row[0]: row[1] for row in blocks[0][3][1:]}
    assert core["Muntha"] == "Scorpio (House 6)"
    assert core["Year Lord (Varsheshwara)"] == tj["year_lord"]
    assert core["Punya Saham"] == tj["punya_saham"]
    assert len(blocks) == 9 and "g1" in blocks[5][2]


def test_varshaphala_blocks_without_ephemeris_show_no_fake_values():
    blocks = _tajika_story_blocks(None, 2026, {})
    text = " ".join(b[2] for b in blocks)
    assert "could not be calculated" in text
    assert all(not b[3] for b in blocks)
