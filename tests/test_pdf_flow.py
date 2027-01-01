"""PDF pages keep one text size, lose no text and never run on for ever."""

from collections import Counter

import pymupdf
import pytest

from app.schemas.astrology import KundliCalculateRequest
from app.services.astrology import pdf_flow
from app.services.astrology.kundli_pdf_generator import generate_comprehensive_kundli_pdf

A4 = pymupdf.Rect(0, 0, 595, 842)
GAP = '<div style="height:10pt;"></div>'
CSS = "body{margin:0} td{padding:3pt;font-size:8pt}"


def _table(start: int, rows: int) -> str:
    cells = "".join(f"<tr><td>row{n}</td><td>text</td></tr>" for n in range(start, start + rows))
    return f"<h2>Part</h2><table>{cells}</table>"


def test_html_fits_sees_text_that_runs_below_the_page():
    body = GAP.join(_table(n * 100, 14) for n in range(3))
    _, filled = pymupdf.Story(html=body, user_css=CSS).place(pymupdf.Rect(0, 0, 500, 5000))
    real = filled[3]
    library_was_wrong = False
    for height in range(120, int(real) - 20, 2):
        rect = pymupdf.Rect(0, 0, 500, height)
        more, _ = pymupdf.Story(html=body, user_css=CSS).place(rect)
        library_was_wrong = library_was_wrong or not more
        assert not pdf_flow.html_fits(body, css=CSS, archive=None, rect=rect), height
    assert library_was_wrong, "MuPDF no longer needs this guard"
    assert pdf_flow.html_fits(body, css=CSS, archive=None, rect=pymupdf.Rect(0, 0, 500, real + 20))


def test_flow_html_keeps_every_row_at_any_page_height():
    body = GAP.join(_table(n * 100, 14) for n in range(3))
    wanted = Counter(f"row{n * 100 + i}" for n in range(3) for i in range(14))
    for height in range(200, 500, 6):
        area = pymupdf.Rect(40, 40, 540, 40 + height)
        with pdf_flow.flow_html(body, css=CSS, archive=None, page=A4, body=area) as doc:
            assert len(doc) < 12
            words = Counter(w[4] for p in doc for w in p.get_text("words") if w[3] <= area.y1 + 4)
            assert all(p.get_text().strip() for p in doc)
        assert {w: c for w, c in words.items() if w.startswith("row")} == wanted, height


def test_flow_html_stops_when_the_library_never_moves_on(monkeypatch):
    calls = []

    class Stuck:
        def __init__(self, **_):
            calls.append(1)

        def place(self, rect, flags=0):
            return 1, (rect.x0, rect.y0, rect.x1, rect.y1)

        def draw(self, device, matrix=None):
            return None

    monkeypatch.setattr(pdf_flow.pymupdf, "Story", Stuck)
    with pdf_flow.flow_html("<p>x</p>", css="", archive=None, page=A4, body=A4) as doc:
        assert len(doc) <= 6
    assert len(calls) <= len(pdf_flow._TRIMS) + 1


@pytest.mark.parametrize("lang", ["hi", "bn"])
def test_kundli_pdf_has_the_same_text_size_on_every_table_page(lang, monkeypatch):
    """This chart's page 42 used to come out at about half size."""
    shrunk = []
    insert = pymupdf.Page.insert_htmlbox

    def spy(self, rect, text, **kwargs):
        spare, scale = insert(self, rect, text, **kwargs)
        if rect.width > 500 and rect.height > 600 and scale < 0.995:
            shrunk.append(scale)
        return spare, scale

    monkeypatch.setattr(pymupdf.Page, "insert_htmlbox", spy)
    pdf = generate_comprehensive_kundli_pdf(
        KundliCalculateRequest(
            name="Test Person",
            day=12,
            month=8,
            year=1987,
            hour=16,
            minute=45,
            second=0,
            period="24H",
            place="New Delhi, India",
            latitude=28.6139,
            longitude=77.2090,
            timezone=5.5,
            language=lang,
        )
    )
    assert shrunk == []
    with pymupdf.open("pdf", pdf) as doc:
        for n in range(2, len(doc)):
            sizes: Counter[float] = Counter()
            for block in doc[n].get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        sizes[round(span["size"], 1)] += len(span["text"].strip())
            assert sizes, n + 1
            if sum(sizes.values()) > 700:  # a page of text, not a chart
                assert sizes.most_common(1)[0][0] >= 7.5, n + 1
