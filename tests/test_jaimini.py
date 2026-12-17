"""Jaimini Chara Dasha, special lagnas, Yogini Dasha and the Vimshottari grid.

Expected values were worked out by hand from the classical rules for the sample
birth 15 May 1992, 14:30 IST, Kolkata (Virgo Lagna, Moon in Swati).
"""

from datetime import datetime

import pytest

from app.schemas.astrology import KundliCalculateRequest
from app.services.astrology.ephemeris import swe
from app.services.astrology.jaimini import (
    _sunrise_before,
    arudha,
    birth_moment,
    chara_years,
    jaimini_report,
    special_lagnas,
)
from app.services.astrology.kundli_pdf_generator import PLANET_NAMES, parse_full_degree
from app.services.astrology.kundli_service import calculate_kundli

REQ = KundliCalculateRequest(day=15, month=5, year=1992, hour=14, minute=30, period="24H", name="x")


@pytest.fixture(scope="module")
def chart():
    kd = calculate_kundli(REQ).model_dump()
    pos: dict[str, float] = {}
    asc = 0.0
    for pt in kd["planets_table"]:
        name = pt["name"].replace("®", "").strip()
        deg = parse_full_degree(pt["full_degree_formatted"])
        if name == "Lagna":
            asc = deg
        elif name in PLANET_NAMES:
            pos[name] = deg
    return kd, pos, asc


def test_chara_years_follow_kn_rao_rules(chart):
    _, pos, _ = chart
    # Virgo (apasavya): Mercury in Aries, counted backward = 5.
    assert chara_years(6, pos) == 5
    # Libra (savya): Venus in Aries, counted forward = 6.
    assert chara_years(7, pos) == 6
    # Scorpio: neither lord inside; Mars wins on degree; Pisces is 4 forward.
    assert chara_years(8, pos) == 4
    # Capricorn: Saturn in its own sign = 12.
    assert chara_years(10, pos) == 12
    # Aquarius (apasavya): Saturn chosen, Capricorn is 1 backward.
    assert chara_years(11, pos) == 1


def test_chara_dasha_starts_at_lagna_and_is_continuous(chart):
    _, pos, asc = chart
    rep = jaimini_report(REQ, pos, asc)["chara_dasha"]
    # 9th from Virgo is Taurus, which is odd-footed, so dashas run zodiacally.
    assert rep["direction"] == "zodiacal"
    periods = rep["periods"]
    assert [p["sign"] for p in periods[:3]] == [6, 7, 8]
    assert periods[0]["start"] == datetime(1992, 5, 15, 14, 30)
    for a, b in zip(periods, periods[1:], strict=False):
        assert a["end"] == b["start"]
        assert len(a["antardashas"]) == 12
        assert a["antardashas"][-1]["sign"] == a["sign"]
    # Second cycle years = 12 - first cycle years.
    first = {p["sign"]: p["years"] for p in periods if p["cycle"] == 1}
    for p in periods:
        if p["cycle"] == 2:
            assert p["years"] == 12 - first[p["sign"]]


def test_arudha_and_upapada(chart):
    _, pos, _ = chart
    # Lagna Virgo, Mercury in Aries: 8 signs on from Aries = Scorpio.
    assert arudha(6, pos) == 8
    # 12th Leo, Sun in Taurus: lands on Aquarius (7th from Leo), so 10th from it = Scorpio.
    assert arudha(5, pos) == 8


def test_hora_ghati_bhava_equal_sun_at_sunrise(chart):
    _, pos, asc = chart
    _, jd, lat, lon = birth_moment(REQ)
    rise = _sunrise_before(jd, lat, lon)
    assert rise <= jd
    sl = special_lagnas(jd_ut=rise + 1e-7, lat=lat, lon=lon, asc_lon=asc, lons=pos)
    assert sl["HL"]["degree"] == sl["GL"]["degree"] == sl["BL"]["degree"]
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    sun = swe.calc_ut(rise, swe.SUN, swe.FLG_SIDEREAL)[0][0]
    assert sl["HL"]["sign"] == int(sun // 30) + 1


def test_karakamsha_is_navamsha_of_atmakaraka(chart):
    _, pos, asc = chart
    kl = jaimini_report(REQ, pos, asc)["special_lagnas"]["KL"]
    assert kl["atmakaraka"] == "Saturn"
    assert kl["sign_en"] == "Leo"


def test_yogini_start_and_continuity(chart):
    _, pos, asc = chart
    yog = jaimini_report(REQ, pos, asc)["yogini_dasha"]
    # Moon in Swati (15): (15 + 3) mod 8 = 2 -> Pingala.
    assert yog[0]["name"] == "Pingala" and yog[0]["is_balance"]
    for a, b in zip(yog, yog[1:], strict=False):
        assert a["end"] == b["start"]
    assert sum(1 for y in yog if y["is_current"]) == 1


def test_vimshottari_grid_has_real_dates_and_order(chart):
    kd, _, _ = chart
    grid = kd["dashas_grid"]
    assert all(c["start_date"] and c["end_date"] for c in grid)
    for a, b in zip(grid, grid[1:], strict=False):
        assert a["end_date"] == b["start_date"]
    # Birth mahadasha Rahu: antardashas in Vimshottari order from Rahu.
    assert [ad["lord"] for ad in grid[0]["antardashas"]] == [
        "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus", "Sun", "Moon", "Mars",
    ]
    assert grid[0]["antardashas"][-1]["end_date"] == grid[0]["end_date"]
    assert sum(1 for c in grid if c["is_current"]) == 1
    cur = next(c for c in grid if c["is_current"])
    assert sum(1 for ad in cur["antardashas"] if ad["is_current"]) == 1
