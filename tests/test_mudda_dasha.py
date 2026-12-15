from datetime import UTC, datetime, timedelta

import pytest

from app.services.astrology.mudda_dasha import (
    NAKSHATRA_SPAN,
    UNITS,
    YEAR_UNITS,
    balance_fraction,
    first_lord,
    lord_at,
    mudda_dasha,
)

START = datetime(2027, 3, 19, 6, 0, tzinfo=UTC)
END = START + timedelta(days=365.2564)


def test_units_add_up_to_a_year() -> None:
    assert sum(UNITS.values()) == YEAR_UNITS


def test_first_lord_rule() -> None:
    # Hasta (13) + 35 completed years - 2 = 46; 46 % 9 = 1 -> Sun
    hasta_mid = 12 * NAKSHATRA_SPAN + 1.0
    assert first_lord(hasta_mid, 35) == "Sun"
    # Ashwini (1) + 1 - 2 = 0 -> Venus
    assert first_lord(1.0, 1) == "Venus"
    # Revati (27) + 0 - 2 = 25; 25 % 9 = 7 -> Mercury
    assert first_lord(359.0, 0) == "Mercury"


def test_balance_fraction() -> None:
    assert balance_fraction(0.0) == pytest.approx(1.0)
    assert balance_fraction(NAKSHATRA_SPAN / 2) == pytest.approx(0.5)


def test_periods_cover_the_year_without_gaps() -> None:
    rows = mudda_dasha(162.1922, 35, START, END)
    assert rows[0]["start"] == START
    assert rows[-1]["end"] == END
    for a, b in zip(rows, rows[1:], strict=False):
        assert a["end"] == b["start"]
        assert a["end"] > a["start"]
    assert sum(r["units"] for r in rows) == pytest.approx(YEAR_UNITS)


def test_first_period_is_the_balance_and_cycle_wraps() -> None:
    moon = 12 * NAKSHATRA_SPAN + NAKSHATRA_SPAN * 0.75  # Hasta, a quarter left
    rows = mudda_dasha(moon, 35, START, END)
    assert rows[0]["lord"] == "Sun"
    assert rows[0]["units"] == pytest.approx(18 * 0.25)
    # the full cycle follows, then the first lord returns for the rest
    assert [r["lord"] for r in rows[1:9]] == [
        "Moon",
        "Mars",
        "Rahu",
        "Jupiter",
        "Saturn",
        "Mercury",
        "Ketu",
        "Venus",
    ]
    assert rows[9]["lord"] == "Sun"
    assert rows[9]["units"] == pytest.approx(18 * 0.75)
    assert len(rows) == 10


def test_full_balance_gives_exactly_nine_periods() -> None:
    rows = mudda_dasha(0.0, 1, START, END)  # Ashwini start: Venus, full balance
    assert [r["lord"] for r in rows][0] == "Venus"
    assert len(rows) == 9


def test_lord_at() -> None:
    rows = mudda_dasha(162.1922, 35, START, END)
    assert lord_at(rows, START) == rows[0]["lord"]
    assert lord_at(rows, END) is None
    assert lord_at(rows, START - timedelta(days=1)) is None


def test_bad_input() -> None:
    with pytest.raises(ValueError):
        mudda_dasha(10.0, 3, END, START)
    with pytest.raises(ValueError):
        mudda_dasha(10.0, -1, START, END)
