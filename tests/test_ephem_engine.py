"""The JPL DE440 engine against reference values from Swiss Ephemeris (high-precision files).

The engine replaced Swiss Ephemeris; these values pin it so a later change that
moves a planet, an ayanamsa, a house cusp or a sunrise is caught. Tolerances are
well inside what changes a sign, nakshatra pada or a printed minute.
"""

import pytest

from app.services.astrology import ephem_engine as E
from app.services.astrology.ephemeris import swe

KOLKATA = (22.5726, 88.3639)

# jd_ut -> (ayanamsas, Lahiri sidereal longitudes, Placidus Asc / cusp 11 / cusp 2 at Kolkata)
REFERENCE = {
    2451545.0: (
        {E.SIDM_LAHIRI: 23.857092, E.SIDM_KRISHNAMURTI: 23.76024, E.SIDM_TRUE_PUSHYA: 22.727092},
        {0: 256.515696, 1: 199.470529, 2: 248.036054, 3: 217.712566, 4: 304.11008,
         5: 1.399865, 6: 16.542441, 10: 101.187424, 11: 100.1008},
        (83.354697, 19.690402, 107.492678),
    ),
    2448757.875: (
        {E.SIDM_LAHIRI: 23.750501, E.SIDM_KRISHNAMURTI: 23.653649, E.SIDM_TRUE_PUSHYA: 22.613804},
        {0: 31.022315, 1: 195.114284, 2: 13.47632, 3: 23.12191, 4: 343.491571,
         5: 131.19982, 6: 294.591172, 10: 248.882796, 11: 247.345105},
        (162.43592, 103.223792, 191.490359),
    ),
    2460586.6875: (
        {E.SIDM_LAHIRI: 24.202908, E.SIDM_KRISHNAMURTI: 24.106056, E.SIDM_TRUE_PUSHYA: 23.065469},
        {0: 166.258283, 1: 170.612648, 2: 168.04415, 3: 198.064773, 4: 81.785668,
         5: 57.073314, 6: 320.013253, 10: 342.050325, 11: 342.446819},
        (226.003352, 174.46308, 256.331443),
    ),
}  # fmt: skip


def arcsec(a: float, b: float) -> float:
    return abs(((a - b + 180.0) % 360.0) - 180.0) * 3600.0


@pytest.mark.parametrize("jd", sorted(REFERENCE))
def test_ayanamsas(jd):
    for mode, expected in REFERENCE[jd][0].items():
        assert arcsec(E.get_ayanamsa_ut(jd, sid_mode=mode), expected) < 0.2


@pytest.mark.parametrize("jd", sorted(REFERENCE))
def test_sidereal_positions(jd):
    for body, expected in REFERENCE[jd][1].items():
        got = E.calc_ut(jd, body, E.FLG_SIDEREAL | E.FLG_SPEED)[0][0]
        limit = 1.5 if body in (E.MOON, E.TRUE_NODE) else 0.5  # delta-T model, osculating node
        assert arcsec(got, expected) < limit, body


@pytest.mark.parametrize("jd", sorted(REFERENCE))
def test_placidus_houses(jd):
    cusps, ascmc = E.houses_ex(jd, *KOLKATA, b"P", E.FLG_SIDEREAL)
    asc, c11, c2 = REFERENCE[jd][2]
    assert arcsec(ascmc[0], asc) < 2.0
    assert arcsec(cusps[0], asc) < 2.0
    assert arcsec(cusps[10], c11) < 2.0
    assert arcsec(cusps[1], c2) < 2.0


def test_whole_sign_and_equal_houses_follow_the_sidereal_ascendant():
    jd = 2451545.0
    _, ascmc = E.houses_ex(jd, *KOLKATA, b"P", E.FLG_SIDEREAL)
    whole, _ = E.houses_ex(jd, *KOLKATA, b"W", E.FLG_SIDEREAL)
    equal, _ = E.houses_ex(jd, *KOLKATA, b"E", E.FLG_SIDEREAL)
    assert whole[0] == (ascmc[0] // 30) * 30
    assert all(abs(((equal[i] - ascmc[0] - 30 * i + 180) % 360) - 180) < 1e-9 for i in range(12))


def test_placidus_is_refused_inside_the_polar_circle():
    with pytest.raises(E.Error):
        E.houses_ex(2451545.0, 70.0, 20.0, b"P", E.FLG_SIDEREAL)
    cusps, _ = E.houses_ex(2451545.0, 70.0, 20.0, b"E", E.FLG_SIDEREAL)
    assert len(cusps) == 12


@pytest.mark.parametrize(
    ("day", "rise", "set_"),
    [
        ((2024, 6, 21), 2460482.4740478, 2460483.0376352),
        ((2024, 12, 21), 2460665.529104, 2460665.9774408),
    ],
)
def test_kolkata_sunrise_and_sunset(day, rise, set_):
    start = E.julday(*day, 0.0) - 5.5 / 24  # local midnight
    lat, lon = KOLKATA
    r_flag, r = E.rise_trans(start, E.SUN, E.CALC_RISE, (lon, lat, 0.0))
    s_flag, s = E.rise_trans(start, E.SUN, E.CALC_SET, (lon, lat, 0.0))
    assert r_flag == 0 and s_flag == 0
    assert abs(r[0] - rise) * 86400 < 3.0
    assert abs(s[0] - set_) * 86400 < 3.0


def test_rise_is_the_next_one_after_the_start_time():
    lat, lon = KOLKATA
    first = E.rise_trans(2460482.0, E.SUN, E.CALC_RISE, (lon, lat, 0.0))[1][0]
    later = E.rise_trans(first + 0.001, E.SUN, E.CALC_RISE, (lon, lat, 0.0))[1][0]
    assert 0.99 < later - first < 1.01


def test_polar_day_has_no_sunset():
    flag, times = E.rise_trans(E.julday(2024, 6, 21, 0.0), E.SUN, E.CALC_SET, (20.0, 78.0, 0.0))
    assert flag == -2 and times[0] == 0.0


def test_calendar_round_trip():
    assert E.julday(2000, 1, 1, 12.0) == 2451545.0
    assert E.revjul(2451545.25) == (2000, 1, 1, 18.0)
    assert E.revjul(E.julday(1582, 10, 15, 0.0)) == (1582, 10, 15, 0.0)
    assert E.julday(1582, 10, 4, 0.0, E.JUL_CAL) + 1 == E.julday(1582, 10, 15, 0.0)


def test_unsupported_inputs_raise_the_engine_error():
    with pytest.raises(E.Error):
        E.calc_ut(2451545.0, 9, 0)  # Pluto is not offered
    with pytest.raises(E.Error):
        E.calc_ut(1000000.0, E.SUN, 0)  # outside DE440
    with pytest.raises(E.Error):
        swe.set_sid_mode(999)
