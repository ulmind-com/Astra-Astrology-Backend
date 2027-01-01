"""Puts a planet's picture in front of its name in the PDFs, the way the App does.

Works on finished markup, so every report gets it from one place. Only a name that
stands as a label is marked (a table cell, a heading, a bold label, a list of planets);
a planet inside a sentence, a weekday or "Sun sign" is left as plain text.
"""

from __future__ import annotations

import os
import re
import unicodedata

import pymupdf

ASSETS = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../assets"))
FONT_DIR = os.path.join(ASSETS, "fonts")
PLANET_DIR = os.path.join(ASSETS, "planets")
CREDIT = "Planet pictures: Solar System Scope, CC BY 4.0"

_NAMES: dict[str, tuple[str, ...]] = {
    "sun": ("sun", "surya", "সূর্য", "রবি", "सूर्य", "रवि"),
    "moon": ("moon", "chandra", "চন্দ্র", "চাঁদ", "चन्द्र", "चंद्र", "चन्द्रमा", "चंद्रमा"),
    "mars": ("mars", "mangal", "মঙ্গল", "मंगल"),
    "mercury": ("mercury", "budh", "budha", "বুধ", "बुध"),
    "jupiter": ("jupiter", "guru", "brihaspati", "বৃহস্পতি", "গুরু", "बृहस्पति", "गुरु"),
    "venus": ("venus", "shukra", "শুক্র", "शुक्र"),
    "saturn": ("saturn", "shani", "শনি", "शनि"),
    "rahu": ("rahu", "রাহু", "राहु"),
    "ketu": ("ketu", "কেতু", "केतु"),
}
_ID_BY_NAME = {name: planet for planet, names in _NAMES.items() for name in names}

# A letter, digit or Indic vowel sign right after a name means it is another word.
_WORD = r"A-Za-z0-9_\u0900-\u0963\u0966-\u097f\u0980-\u09ff\u200c\u200d"
_NAME = (
    "(?:"
    + "|".join(sorted(map(re.escape, _ID_BY_NAME), key=len, reverse=True))
    + rf")(?![{_WORD}])"
)
_SPACE = r"(?:\s|&nbsp;|\u00a0)"
# What may stand behind a planet inside a list: retrograde, short code or the name again.
_NOTE = rf"(?:{_SPACE}*(?:\((?!\s*\d)[^()<>]{{1,24}}\)|\*|℞|®))?"
_SEP = rf"{_SPACE}*(?:,|/|\||•|·|\+|&amp;|&gt;|→|➔|->|–|—|-|;|ও|এবং|और|व|एवं|and){_SPACE}*"
_NAMES_IN_A_ROW = rf"{_NAME}{_NOTE}(?:{_SEP}{_NAME}{_NOTE})*"
_LIST = re.compile(rf"^{_SPACE}*{_NAMES_IN_A_ROW}{_SPACE}*[:।.]?{_SPACE}*$", re.IGNORECASE)
# A second name in brackets, "Saturn (Shani)", is the same planet and needs no second picture.
_EACH = re.compile(rf"(?<![{_WORD}(]){_NAME}", re.IGNORECASE)
_LEAD = re.compile(rf"^{_SPACE}*{_NAMES_IN_A_ROW}", re.IGNORECASE)
# "Sun sign", "Moon phase", "Sun line", dates, and houses counted from the Moon are not
# labels of the planet itself; "মঙ্গল ও নিরাপত্তা" means well-being.
_OTHER_SENSE = re.compile(
    rf"^{_SPACE}*(?:[,\-–]{_SPACE}*)?(?:[0-9০-৯०-९]"
    r"|(?:signs?|rashi|phases?|lines?|signature|finger|mount|rise|set)\b"
    r"|রাশি|রেখা|আঙুল|পর্বত|চিহ্ন|राशि|रेखा|उंगली|पर्वत|चिह्न|चिन्ह"
    rf"|:{_SPACE}*[^\s:;,]+{_SPACE}+(?:house|ভাব|भाव)\b"
    r"|ও নিরাপত্তা|ও কল্যাণ|হোক|কামনা|कामना)",
    re.IGNORECASE,
)
# Longer than this after the name, it is a sentence and not a label.
_LABEL_MAX = 70
_LABEL_END = re.compile(rf"^{_SPACE}*(?:$|[:(\-–—|])")

_TOKEN = re.compile(r"(<[^>]*>)")
_TAG = re.compile(r"^<(/?)([a-zA-Z0-9]+)")
_CELLS = {"td", "th", "h1", "h2", "h3", "h4", "b", "strong"}
_MARKED_CELL = re.compile(
    r"<t[dh][^>]*>\s*(?:<(?!img|/?t[dh]\b)[^>]*>\s*)*<img src=\"planets/[^>]*>&nbsp;"
    rf"(?P<name>{_NAME})(?:(?!</?t[dr]\b|planets/spacer).)*</(?P<cell>t[dh])>",
    re.IGNORECASE | re.DOTALL,
)
_PT = 8.2  # text size inside the report tables
_BLOCKS = {"p", "div", "li", "br", "para"}
_INLINE = {"span", "i", "em", "font", "u"}


def planet_id(name: str | None) -> str | None:
    """The planet behind a name in English, Bengali or Hindi."""
    return _ID_BY_NAME.get((name or "").strip().lower())


def pdf_archive() -> pymupdf.Archive:
    """Fonts and planet pictures for PyMuPDF markup."""
    archive = pymupdf.Archive(FONT_DIR)
    archive.add(PLANET_DIR, "planets")
    return archive


def _html_mark(planet: str) -> str:
    return f'<img src="planets/{planet}.png" style="width:1.2em;height:1.2em"/>&nbsp;'


def _rl_mark(planet: str) -> str:
    path = os.path.join(PLANET_DIR, f"{planet}.png")
    return f'<img src="{path}" width="9" height="9" valign="-1.6"/>&nbsp;'


def _mark_each(names: str, make) -> str:
    return _EACH.sub(lambda m: make(_ID_BY_NAME[m.group(0).lower()]) + m.group(0), names)


def _mark(markup: str, make) -> str:
    if not markup or not _EACH.search(markup):
        return markup
    out: list[str] = []
    start: str | None = "block"  # what the next text would open: a cell/label, a block, or nothing
    marked = False  # the last thing written was one of our pictures
    for token in _TOKEN.split(markup):
        if not token:
            continue
        tag = _TAG.match(token) if token.startswith("<") else None
        if tag:
            closing, name = tag.group(1), tag.group(2).lower()
            if name == "img":
                marked = "planets/" in token
                start = None
            elif not closing and name in _CELLS:
                start = "cell"
            elif name in _BLOCKS:
                # A paragraph inside a cell is still that cell's first text.
                start = start if start == "cell" and not closing and name != "br" else "block"
            elif name not in _INLINE and name not in _CELLS:
                start = None
            out.append(token)
            continue
        if not token.strip() or token.strip() == "&nbsp;":
            out.append(token)
            continue
        if marked:
            marked, start = False, None
            out.append(token)
            continue
        if _LIST.match(token):
            token = _mark_each(token, make)
        elif start and (lead := _LEAD.match(token)):
            rest = token[lead.end() :]
            labelled = _LABEL_END.match(rest) or (start == "cell" and len(rest) <= _LABEL_MAX)
            if labelled and not _OTHER_SENSE.match(rest):
                token = _mark_each(lead.group(0), make) + rest
        start = None
        out.append(token)
    return "".join(out)


def one_line_hairline(*names: str) -> str:
    """A hairline as wide as these planets with their pictures, for the end of a table cell.

    MuPDF may break a line between a picture and its name and sizes a column by its widest
    unbreakable part, so the hairline is what keeps them side by side.
    """
    chars = sum(1 for n in names for c in n if not unicodedata.category(c).startswith("M"))
    arrows = 1.9 * (len(names) - 1)
    width = _PT * (1.65 * len(names) + 0.62 * chars + arrows)
    return (
        '<div style="font-size:0.1pt;line-height:0;margin:0;padding:0">'
        f'<img src="planets/spacer.png" style="width:{width:.1f}pt;height:0.1pt"/></div>'
    )


def _keep_on_one_line(m: re.Match[str]) -> str:
    """Keeps the first planet of a cell next to its picture."""
    return f"{m.group(0)[:-5]}{one_line_hairline(m.group('name'))}</{m.group('cell')}>"


def mark_html(markup: str) -> str:
    """For PyMuPDF stories; the archive must come from `pdf_archive`. Safe to run twice."""
    marked = _mark(markup, _html_mark)
    return marked if marked == markup else _MARKED_CELL.sub(_keep_on_one_line, marked)


def mark_reportlab(markup: str) -> str:
    """For ReportLab paragraphs."""
    return _mark(markup, _rl_mark)


def stamp_credit(doc: pymupdf.Document) -> None:
    """Names the pictures' source in the border of the last page, as their licence asks."""
    if not any(img[2:4] == (72, 72) for n in range(len(doc)) for img in doc.get_page_images(n)):
        return
    page = doc[-1]
    width = pymupdf.get_text_length(CREDIT, fontname="helv", fontsize=5)
    page.insert_text(
        ((page.rect.width - width) / 2, page.rect.height - 6),
        CREDIT,
        fontname="helv",
        fontsize=5,
        color=(0.93, 0.84, 0.68),
    )
