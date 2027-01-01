"""Hindi readers asked for 1, 2, 3: many do not know १, २, ३. Bengali keeps its own digits."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from app.services.astrology.festival_calculator import format_localized_date
from app.services.astrology.kundli_royal_theme import loc_digits
from app.services.report_store.pdf_helpers import local_times

APP = Path(__file__).resolve().parents[1] / "app"
_DIGIT = re.compile("[०-९]")
#: Patterns that read digits someone typed, not text anyone is shown.
_READS_INPUT = ("०-९", "०-ॿ", "०१२३४५६७८९")


def test_no_text_in_the_code_shows_hindi_digits():
    shown = [
        f"{path.relative_to(APP)}:{number}"
        for path in APP.rglob("*.py")
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if _DIGIT.search(line) and not any(mark in line for mark in _READS_INPUT)
    ]
    assert shown == []


def test_numbers_follow_the_language():
    assert [loc_digits(28, lang) for lang in ("en", "bn", "hi")] == ["28", "২৮", "28"]
    day = format_localized_date(date(2027, 1, 14))
    assert day["hi"] == "14 जनवरी 2027"
    assert "১৪" in day["bn"]
    assert local_times("5:02 PM", "hi") == "शाम 5:02"
