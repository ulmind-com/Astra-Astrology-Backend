"""Lays HTML out over PDF pages without trusting MuPDF's "it all fitted" answer alone.

`Story.place` has faults that show up when a page ends at an unlucky spot, such as
inside the blank gap between two tables:

* it says everything fitted although the text runs on below the page. Code that believed
  it put four tables on one page, and `insert_htmlbox` then shrank them to about half size.
* it says there is more to come but never moves on, and draws empty pages for ever.

It can also skip table rows at a page break without any sign, so the letters on the pages are
counted against the same text laid out on one endless page. When something is wrong, a
slightly shorter page moves the break away from the bad spot.
"""

from __future__ import annotations

import io
import logging

import pymupdf

logger = logging.getLogger(__name__)

MAX_PAGES = 120
_SLACK = 0.5  # rounding allowed below the page edge, in points
_LAST_LINE = 6  # how far the last line's letters may reach below the text area
_ENDLESS = 90000  # height of the one page that is never broken
_TRIMS = (0, 12, 20, 30, 42, 56, 72)  # how much shorter to make the page on each new try


def _story(html: str, css: str, archive: pymupdf.Archive | None) -> pymupdf.Story:
    if archive is None:
        return pymupdf.Story(html=html, user_css=css)
    return pymupdf.Story(html=html, user_css=css, archive=archive)


def html_fits(html: str, *, css: str, archive: pymupdf.Archive | None, rect: pymupdf.Rect) -> bool:
    """True when the markup really ends inside `rect` at its own text size."""
    more, filled = _story(html, css, archive).place(rect)
    return not more and filled[3] <= rect.y1 + _SLACK


def _letters(doc: pymupdf.Document, bottom: float) -> int:
    """Letters that are really visible above `bottom`, blanks left out."""
    return sum(
        len("".join(p.get_text(clip=pymupdf.Rect(0, 0, p.rect.x1, bottom)).split())) for p in doc
    )


def _flow_once(
    html: str, css: str, archive: pymupdf.Archive | None, page: pymupdf.Rect, body: pymupdf.Rect
) -> tuple[pymupdf.Document, bool]:
    """One layout, and whether it came to an end without leaving an empty page."""
    story = _story(html, css, archive)
    buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf)
    more, pages, same, last_end = 1, 0, 0, None
    while more and pages < MAX_PAGES and same < 3:
        device = writer.begin_page(page)
        more, filled = story.place(body)
        story.draw(device=device, matrix=None)
        writer.end_page()
        pages += 1
        # An empty page reports an end exactly on the page edge, again and again.
        stuck = filled[3] == last_end and abs(filled[3] - body.y1) < 0.01
        same, last_end = (same + 1 if stuck else 0), filled[3]
    writer.close()
    doc = pymupdf.open("pdf", buf.getvalue())
    empty = any(not p.get_text().strip() and not p.get_images() for p in doc)
    return doc, not (more or empty)


def flow_html(
    html: str,
    *,
    css: str,
    archive: pymupdf.Archive | None,
    page: pymupdf.Rect,
    body: pymupdf.Rect,
) -> pymupdf.Document:
    """Flows markup over as many pages as it needs, at full text size. The caller closes it."""
    endless = pymupdf.Rect(page.x0, page.y0, page.x1, _ENDLESS + 100)
    column = pymupdf.Rect(body.x0, body.y0, body.x1, _ENDLESS)
    whole, _ = _flow_once(html, css, archive, endless, column)
    wanted = _letters(whole, endless.y1)
    whole.close()

    best: pymupdf.Document | None = None
    best_letters = -1
    for trim in _TRIMS:
        area = pymupdf.Rect(body.x0, body.y0, body.x1, body.y1 - trim)
        doc, ended = _flow_once(html, css, archive, page, area)
        letters = _letters(doc, body.y1 + _LAST_LINE)
        if not wanted or (ended and letters == wanted):
            if best is not None:
                best.close()
            return doc
        if letters > best_letters:
            if best is not None:
                best.close()
            best, best_letters = doc, letters
        else:
            doc.close()
    logger.error("PDF text lost %d of %d letters in every layout", wanted - best_letters, wanted)
    assert best is not None
    return best
