"""Vedic Numerology 45-year dasha dates stay on the birth day.

Before the fix every mahadasha end was clamped to day 28 and chained from the
previous end, so anyone born on the 29th-31st drifted to the 28th forever.
"""

import calendar
from datetime import date

import pytest

from app.services.astrology.vedic_numerology import calculate_vedic_numerology


def _cycle(dob: str, mulank: int, today: date | None = None) -> list[dict]:
    return calculate_vedic_numerology(dob, mulank, 5, today=today or date(2026, 12, 9))[
        "dasha_cycle"
    ]


def _d(iso: str) -> date:
    return date.fromisoformat(iso)


def _expected_boundaries(birth: date, mulank: int) -> list[date]:
    """Birthday anniversaries after the running total of dasha years."""
    out, years, num = [birth], 0, mulank
    for _ in range(18):
        years += num
        y = birth.year + years
        out.append(date(y, birth.month, min(birth.day, calendar.monthrange(y, birth.month)[1])))
        num = num % 9 + 1
    return out


@pytest.mark.parametrize(
    ("dob", "mulank"),
    [
        ("1990-05-30", 3),
        ("1987-12-31", 4),
        ("1992-01-29", 2),
        ("1995-08-15", 6),
        ("2001-03-01", 1),
        ("1984-10-31", 4),
    ],
)
def test_mahadasha_boundaries_keep_the_birth_day(dob, mulank):
    cycle = _cycle(dob, mulank)
    expected = _expected_boundaries(_d(dob), mulank)
    assert [_d(m["start_date"]) for m in cycle] == expected[:-1]
    assert [_d(m["end_date"]) for m in cycle] == expected[1:]
    birth = _d(dob)
    for m in cycle:
        assert _d(m["end_date"]).day == birth.day
        assert _d(m["end_date"]).month == birth.month


def test_born_on_30th_is_not_moved_to_28th():
    cycle = _cycle("1990-05-30", 3)
    assert cycle[0]["end_date"] == "1993-05-30"
    assert cycle[1]["start_date"] == "1993-05-30"
    assert cycle[1]["end_date"] == "1997-05-30"
    assert cycle[-1]["end_date"] == "2080-05-30"  # 2 x 45 years


def test_leap_day_birth_returns_to_29th_in_leap_years():
    cycle = _cycle("2000-02-29", 2)
    ends = [m["end_date"] for m in cycle]
    assert ends[0] == "2002-02-28"  # not a leap year
    for iso in ends:
        d = _d(iso)
        assert d.month == 2
        assert d.day == (29 if calendar.isleap(d.year) else 28)
    assert "2020-02-29" in ends  # 2 + 3 + 4 + 5 + 6 = 20 years


def test_periods_are_contiguous_and_cover_90_years():
    cycle = _cycle("1987-12-31", 4)
    assert cycle[0]["start_date"] == "1987-12-31"
    assert cycle[-1]["end_date"] == "2077-12-31"
    for prev, nxt in zip(cycle, cycle[1:], strict=False):
        assert prev["end_date"] == nxt["start_date"]
    assert [m["duration_years"] for m in cycle[:9]] == [4, 5, 6, 7, 8, 9, 1, 2, 3]


@pytest.mark.parametrize(("dob", "mulank"), [("1990-05-30", 3), ("2000-02-29", 2)])
def test_antardashas_split_each_mahadasha_exactly(dob, mulank):
    for md in _cycle(dob, mulank):
        ads = md["antardashas"]
        assert len(ads) == 9
        assert ads[0]["start_date"] == md["start_date"]
        assert ads[-1]["end_date"] == md["end_date"]
        md_days = (_d(md["end_date"]) - _d(md["start_date"])).days
        elapsed = 0
        for a, b in zip(ads, ads[1:], strict=False):
            assert a["end_date"] == b["start_date"]
        for ad in ads:
            length = (_d(ad["end_date"]) - _d(ad["start_date"])).days
            assert length > 0
            elapsed += ad["number"]
            # Each boundary within half a day of its exact proportional point.
            exact_end = md_days * elapsed / 45
            got_end = (_d(ad["end_date"]) - _d(md["start_date"])).days
            assert abs(got_end - exact_end) <= 0.5


def test_exactly_one_current_period_and_boundary_day_belongs_to_next():
    cycle = _cycle("1990-05-30", 3, today=date(1997, 5, 30))
    current = [m for m in cycle if m["is_current"]]
    assert len(current) == 1
    assert current[0]["start_date"] == "1997-05-30"
    assert sum(ad["is_current"] for ad in current[0]["antardashas"]) == 1

    before = _cycle("1990-05-30", 3, today=date(1997, 5, 29))
    assert [m["start_date"] for m in before if m["is_current"]] == ["1993-05-30"]


def test_no_current_period_outside_the_90_years():
    assert not any(m["is_current"] for m in _cycle("1990-05-30", 3, today=date(1980, 1, 1)))
    assert not any(m["is_current"] for m in _cycle("1990-05-30", 3, today=date(2090, 1, 1)))
