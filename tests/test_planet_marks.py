"""Planet pictures in the PDFs: on labels only, once each, in all three languages."""

import os
import re

import pytest

from app.services.astrology.planet_marks import (
    _ID_BY_NAME,
    PLANET_DIR,
    mark_html,
    mark_reportlab,
    planet_id,
)


def _planets(markup: str) -> list[str]:
    return re.findall(r"planets/(\w+)\.png\" (?:style=\"width:1\.2em|width=\"9)", markup)


@pytest.mark.parametrize(
    ("markup", "want"),
    [
        ("<td>Jupiter</td>", ["jupiter"]),
        ("<td><b>বৃহস্পতি</b> (বক্রী)</td>", ["jupiter"]),
        ("<td>शनि, राहु</td>", ["saturn", "rahu"]),
        ("<td>Sun (R), Moon</td>", ["sun", "moon"]),
        ("<h3>মঙ্গল মহাদশা</h3>", ["mars"]),
        ("<p><b>Lords:</b> Venus → Mercury</p>", ["venus", "mercury"]),
        ("<th>केतु</th>", ["ketu"]),
        ("<td>Saturn (Shani)</td>", ["saturn"]),
        ("<td>Sun &gt; Venus &gt; Moon</td>", ["sun", "venus", "moon"]),
        ("<td>Moon, Ketu placed here</td>", ["moon", "ketu"]),
        ("<li>Venus: 9, 11, 12</li>", ["venus"]),
    ],
)
def test_labels_get_their_own_picture(markup: str, want: list[str]) -> None:
    assert _planets(mark_html(markup)) == want
    text = re.sub(r"<[^>]*>|&nbsp;", "", mark_html(markup))
    assert text == re.sub(r"<[^>]*>", "", markup)


@pytest.mark.parametrize(
    "markup",
    [
        "<p>Jupiter in the 10th house brings promotion.</p>",
        "<td>Sun, 15 Oct</td>",
        "<td>Sunday</td>",
        "<td>মঙ্গলবার</td>",
        "<td>शनिवार</td>",
        "<td>Moon sign</td>",
        "<td>Moon-sign distance</td>",
        "<td>সূর্য রেখা</td>",
        "<td>মঙ্গল ও নিরাপত্তা।</td>",
        "<td>বুধ, ১৫ অক্টোবর</td>",
        "<td>Marsala</td>",
        "<img src='mars.png' alt='Mars'/>",
        "",
    ],
)
def test_everything_else_stays_plain(markup: str) -> None:
    assert mark_html(markup) == markup
    assert mark_reportlab(markup) == markup


def test_running_twice_changes_nothing() -> None:
    once = mark_html("<table><tr><td>Sun, Moon</td><td><b>শনি</b></td></tr></table><h2>Mars</h2>")
    assert mark_html(once) == once
    assert mark_reportlab(mark_reportlab("<b>Mars</b>")) == mark_reportlab("<b>Mars</b>")


def test_every_name_has_a_picture() -> None:
    for name, planet in _ID_BY_NAME.items():
        assert planet_id(name) == planet
        assert os.path.exists(os.path.join(PLANET_DIR, f"{planet}.png"))
    assert planet_id("Lagna") is None
