"""Shared PDF building blocks for Report Store reports (PyMuPDF, en/bn/hi).

Same look as the Lal Kitab PDF: a drawn cover, chart pages, then flowing HTML
"story" pages, with Noto fonts embedded for Bengali and Hindi.
"""

from __future__ import annotations

import gc
import html
import io
import re
from datetime import UTC, datetime
from typing import Any

import pymupdf

from app.services.astrology.kundli_royal_theme import (
    CREAM_FILL_RGB,
    GOLD_DARK_RGB,
    GOLD_MED_RGB,
    MAROON_RGB,
    _get_soft_om_watermark_bytes,
    apply_royal_page_bg,
    draw_royal_cover_brand_card,
    draw_royal_cover_header,
    draw_royal_inner_banner,
    stamp_royal_inner_header_footer,
)
from app.services.astrology.lal_kitab_pdf import (
    _HOUSE_CENTERS,
    _PLANET_SHORT,
    _label_css,
    _story_css,
)
from app.services.astrology.planet_marks import mark_html, pdf_archive, stamp_credit
from app.services.report_store.terms import num

A4 = pymupdf.paper_rect("a4")
MARGIN = 40
BRAND_DARK = MAROON_RGB
STROKE = GOLD_DARK_RGB
CREAM = CREAM_FILL_RGB


def esc(value: Any) -> str:
    # U+00B7 is missing from the Noto Bengali/Devanagari fonts; engines use it as a separator.
    return html.escape("" if value is None else str(value)).replace("\u00b7", "|")


def css(lang: str) -> str:
    # border-collapse: separate makes MuPDF repaint table fills on every later page.
    return (
        _story_css(lang)
        + """
table { border-collapse: separate; border-spacing: 0; }
h1 { font-size: 15pt; font-weight: 700; color: #6E1515; margin: 0 0 6pt 0; }
.lead { font-size: 9.2pt; color: #4E1212; margin-bottom: 8pt; }
.score { font-size: 20pt; font-weight: 700; color: #6E1515; line-height: 1.1; }
.good { color: #166534; font-weight: 700; }
.bad { color: #991B1B; font-weight: 700; }
.mid { color: #8B5A00; font-weight: 700; }
.small { font-size: 7.5pt; color: #5C3A16; }
.ok { background-color: #F6F7E8; border: 0.9pt solid #558B2F; border-left: 3.2pt solid #2E7D32; padding: 6pt 8pt; margin-bottom: 8pt; }
td.num, th.num { text-align: right; }
"""
    )


class _PageHtmlBatch:
    """Small HTML snippets drawn onto one page in a single overlay pass.

    Fonts embed once per page. A snippet keeps its CSS size; with `fit` it is
    shrunk (never enlarged) to fit its box.
    """

    def __init__(self, page: pymupdf.Page, archive: pymupdf.Archive | None) -> None:
        self._page = page
        self._archive = archive
        self._items: list[tuple[pymupdf.Rect, str, str, bool]] = []

    def add(self, rect: pymupdf.Rect, snippet: str, css_text: str, *, fit: bool = False) -> None:
        self._items.append((pymupdf.Rect(rect), snippet, css_text, fit))

    def flush(self) -> None:
        if not self._items:
            return
        buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(buf)
        dev = writer.begin_page(self._page.rect)
        for rect, snippet, css_text, fit in self._items:
            kwargs: dict[str, Any] = {"user_css": css_text}
            if self._archive is not None:
                kwargs["archive"] = self._archive
            story = pymupdf.Story(html=snippet, **kwargs)
            local = pymupdf.Rect(0, 0, rect.width, rect.height)
            scale = 1.0
            if fit:
                # parameter = how much the box must grow to hold the snippet (1 to 3.5).
                result = story.fit_scale(local, scale_min=1.0, scale_max=3.5)
                if result.big_enough and result.rect is not None and result.parameter > 1.0:
                    scale = 1.0 / result.parameter
                    local = result.rect
                story.reset()
            story.place(local)
            story.draw(device=dev, matrix=pymupdf.Matrix(scale, 0, 0, scale, rect.x0, rect.y0))
        writer.end_page()
        writer.close()
        self._items.clear()
        with pymupdf.open("pdf", buf.getvalue()) as tmp:
            self._page.show_pdf_page(self._page.rect, tmp, 0)


def planet_short(name: str, lang: str) -> str:
    key = name.split("(")[0].strip().lower()
    return _PLANET_SHORT.get(key, {}).get(lang) or name[:2].title()


class ReportPdf:
    """Builds one report: cover and chart pages drawn, the rest flowed from HTML."""

    def __init__(self, lang: str) -> None:
        self.lang = lang if lang in ("en", "bn", "hi") else "en"
        self.archive = pdf_archive()
        self.doc = pymupdf.open()
        self.css = css(self.lang)
        self._bg_xref_cache: dict[str, int] = {}

    # ---------------------------------------------------------------- pages

    def new_page(self, *, is_cover: bool | None = None) -> tuple[pymupdf.Page, _PageHtmlBatch]:
        cover_flag = (len(self.doc) == 0) if is_cover is None else is_cover
        page = self.doc.new_page(width=A4.width, height=A4.height)
        apply_royal_page_bg(page, is_cover=cover_flag, xref_cache=self._bg_xref_cache)
        return page, _PageHtmlBatch(page, self.archive)

    def banner(
        self, page: pymupdf.Page, batch: _PageHtmlBatch, brand: str, title: str, subtitle: str
    ) -> float:
        """Render Royal Panjika header on Cover Page 1 or ornate inner banner on Page 2+; returns next Y."""
        if page.number == 0:
            return draw_royal_cover_header(
                page,
                title=title,
                subtitle=subtitle,
                lang=self.lang,
                css=self.css,
                archive=self.archive,
                badge=brand,
                batch=batch,
            )
        return draw_royal_inner_banner(
            page,
            title=title,
            subtitle=subtitle,
            css=self.css,
            archive=self.archive,
            badge=brand,
            margin=float(MARGIN),
            batch=batch,
        )

    def html_box(self, batch: _PageHtmlBatch, rect: pymupdf.Rect, snippet: str, *, fit: bool = False) -> None:
        batch.add(rect, mark_html(snippet), self.css, fit=fit)

    def vedic_chart(
        self,
        page: pymupdf.Page,
        batch: _PageHtmlBatch,
        rect: pymupdf.Rect,
        *,
        asc_sign: int,
        planets: list[tuple[str, int, bool]],
        title: str,
        compact: bool = False,
    ) -> None:
        """North Indian Royal Parchment chart. `asc_sign` 1-12; planets as (name, house 1-12, retrograde)."""
        lang = self.lang
        title_css = _label_css(lang, 7.4 if compact else 8.8)
        lbl_css = _label_css(lang, 7.0 if compact else 8.2)
        title_rect = pymupdf.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + 16)
        batch.add(title_rect, f"<b style='color:#6E1515;'>{esc(title)}</b>", title_css)

        top = title_rect.y1 + 2
        size = min(rect.width, rect.y1 - top)
        cx = (rect.x0 + rect.x1) / 2.0
        x0, y0 = cx - size / 2.0, top
        x1, y1 = x0 + size, y0 + size
        xm, ym = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        shape = page.new_shape()
        shape.draw_rect(pymupdf.Rect(x0, y0, x1, y1))
        shape.finish(color=GOLD_DARK_RGB, fill=CREAM_FILL_RGB, width=1.25 if not compact else 1.0)
        if not compact:
            shape.draw_rect(pymupdf.Rect(x0 + 2.5, y0 + 2.5, x1 - 2.5, y1 - 2.5))
            shape.finish(color=GOLD_MED_RGB, fill=None, width=0.55)
        for p1, p2 in (
            ((x0, y0), (x1, y1)),
            ((x1, y0), (x0, y1)),
            ((xm, y0), (x0, ym)),
            ((x0, ym), (xm, y1)),
            ((xm, y1), (x1, ym)),
            ((x1, ym), (xm, y0)),
        ):
            shape.draw_line(pymupdf.Point(*p1), pymupdf.Point(*p2))
            shape.finish(color=GOLD_MED_RGB if compact else GOLD_DARK_RGB, width=0.7 if not compact else 0.55)
        shape.commit()

        if not compact:
            wm_bytes = _get_soft_om_watermark_bytes()
            if wm_bytes:
                wm_s = size * 0.36
                page.insert_image(
                    pymupdf.Rect(xm - wm_s / 2.0, ym - wm_s / 2.0, xm + wm_s / 2.0, ym + wm_s / 2.0),
                    stream=wm_bytes,
                )

        by_house: dict[int, list[str]] = {h: [] for h in range(1, 13)}
        for name, house, retro in planets:
            if 1 <= house <= 12:
                label = planet_short(name, lang) + ("*" if retro else "")
                by_house[house].append(label)
        bw, bh = size * 0.27, size * 0.18
        for house, (fx, fy) in _HOUSE_CENTERS.items():
            hx, hy = x0 + fx * size, y0 + fy * size
            sign_no = (asc_sign - 1 + house - 1) % 12 + 1
            pl_spans = []
            for lbl_p in by_house[house]:
                clr = "#991B1B" if "*" in lbl_p else "#2A1510"
                pl_spans.append(f"<span style='color:{clr};'>{esc(lbl_p)}</span>")
            snippet = (
                f"<div style='color:#8B5A00;font-weight:700;font-size:{5.6 if compact else 6.6}pt;'>{num(sign_no, lang)}</div>"
                f"<div style='font-weight:700;'>{' '.join(pl_spans)}</div>"
            )
            batch.add(
                pymupdf.Rect(hx - bw / 2, hy - bh / 2, hx + bw / 2, hy + bh / 2), snippet, lbl_css, fit=True
            )

    def story(self, body_html: str) -> None:
        """Flows HTML over as many A4 pages as it needs inside royal inner margins."""
        kwargs: dict[str, Any] = {"user_css": self.css}
        if self.archive is not None:
            kwargs["archive"] = self.archive
        story = pymupdf.Story(html=mark_html(body_html), **kwargs)
        buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(buf)
        body = pymupdf.Rect(MARGIN, 48, A4.width - MARGIN, A4.height - 52)
        more = 1
        pages_written = 0
        while more and pages_written < 120:
            dev = writer.begin_page(A4)
            more, _ = story.place(body)
            story.draw(device=dev, matrix=None)
            writer.end_page()
            pages_written += 1
        writer.close()
        prev_len = len(self.doc)
        with pymupdf.open("pdf", buf.getvalue()) as part:
            self.doc.insert_pdf(part)
        for i in range(prev_len, len(self.doc)):
            apply_royal_page_bg(self.doc[i], is_cover=False, xref_cache=self._bg_xref_cache)

    def tidy(self, body_html: str) -> str:
        """Start a new page where a heading would be left alone or a box cut in two."""
        kwargs: dict[str, Any] = {"user_css": self.css}
        if self.archive is not None:
            kwargs["archive"] = self.archive
        body = pymupdf.Rect(MARGIN, 48, A4.width - MARGIN, A4.height - 52)
        pieces = re.split(r"(?=<h[23]>|<div class='box'>)", mark_html(body_html))
        marked = [bool(re.match(r"<h[23]>|<div class='box'>", x)) for x in pieces]
        breaks: set[int] = set()

        def html() -> str:
            out = []
            for i, piece in enumerate(pieces):
                if marked[i]:
                    style = " style='page-break-before: always'" if i in breaks else ""
                    piece = re.sub(r"^<(h[23]|div)", rf"<\1 id='k{i}'{style}", piece, count=1)
                out.append(piece)
            return "".join(out)

        def first_bad() -> int | None:
            seen: list[tuple[int, int, float]] = []  # piece, page, top
            bad: list[int] = []

            def note(pos: Any) -> None:
                if not (pos.id or "").startswith("k"):
                    return
                i = int(pos.id[1:])
                if not pos.open_close & 1:
                    return
                top, bottom = pos.rect[1], pos.rect[3]
                seen.append((i, pos.page, top))
                if pieces[i].startswith("<h"):
                    alone = body.y1 - top < (105 if pieces[i].startswith("<h2") else 80)
                else:
                    alone = bottom > body.y1 - 2  # runs on to the next page
                if alone:
                    bad.append(i)

            story = pymupdf.Story(html=html(), **kwargs)
            more, page = 1, 0
            while more and page < 120:
                more, _ = story.place(body)
                story.element_positions(note, {"page": page})
                if bad:
                    break
                story.draw(None)
                page += 1
            if not bad:
                return None
            # A heading right above goes to the new page together with what it heads.
            at = next(n for n, row in enumerate(seen) if row[0] == bad[0])
            while at and seen[at - 1][1] == seen[at][1] and seen[at][2] - seen[at - 1][2] < 45:
                if not pieces[seen[at - 1][0]].startswith("<h"):
                    break
                at -= 1
            return seen[at][0]

        for _ in range(24):
            piece = first_bad()
            if piece is None or piece in breaks:
                break
            breaks.add(piece)
        return html()

    def finish(self, footer: str) -> bytes:
        """Stamp Cover DivinLink Brand Card (if clear) & Royal inner header/footer/page numbers."""
        try:
            total = len(self.doc)
            if total > 0:
                cover = self.doc[0]
                has_bottom_content = any(
                    b[3] > 685.0 and b[1] > 140.0 for b in cover.get_text("blocks")
                ) or any(
                    d.get("rect") and d["rect"].y1 > 685.0 and d["rect"].y0 > 140.0
                    for d in cover.get_drawings()
                )
                if not has_bottom_content:
                    draw_royal_cover_brand_card(
                        cover,
                        lang=self.lang,
                        css=self.css,
                        archive=self.archive,
                    )

            for number in range(2, total + 1):
                stamp_royal_inner_header_footer(
                    self.doc[number - 1],
                    page_num=number,
                    total_pages=total,
                    footer_text=footer,
                    lang=self.lang,
                    css=self.css,
                    archive=self.archive,
                )
            stamp_credit(self.doc)
            # garbage=4 merges identical font streams & background XObjects across pages.
            return self.doc.tobytes(deflate=True, garbage=4)
        finally:
            self.doc.close()
            gc.collect()


def table(headers: list[str], rows: list[list[Any]], *, num_cols: tuple[int, ...] = ()) -> str:
    head = "".join(
        f"<th class='num'>{esc(h)}</th>" if i in num_cols else f"<th>{esc(h)}</th>"
        for i, h in enumerate(headers)
    )
    body = "".join(
        "<tr>"
        + "".join(
            f"<td class='num'>{c}</td>" if i in num_cols else f"<td>{c}</td>"
            for i, c in enumerate(row)
        )
        + "</tr>"
        for row in rows
    )
    return f"<table><tr>{head}</tr>{body}</table>"


def bullets(items: list[str]) -> str:
    items = [i for i in items if i]
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>" if items else ""


def today(lang: str) -> str:
    return num(datetime.now(UTC).strftime("%d/%m/%Y"), lang)
