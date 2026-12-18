"""Shared PDF building blocks for Report Store reports (PyMuPDF, en/bn/hi).

Same look as the Lal Kitab PDF: a drawn cover, chart pages, then flowing HTML
"story" pages, with Noto fonts embedded for Bengali and Hindi.
"""

from __future__ import annotations

import gc
import html
import io
from datetime import UTC, datetime
from typing import Any

import pymupdf

from app.services.astrology.lal_kitab_pdf import (
    _HOUSE_CENTERS,
    _PLANET_SHORT,
    FONT_DIR,
    _label_css,
    _story_css,
)
from app.services.report_store.terms import num

A4 = pymupdf.paper_rect("a4")
MARGIN = 36
BRAND_DARK = (0.27, 0.10, 0.01)
STROKE = (0.71, 0.33, 0.04)
CREAM = (1.0, 0.992, 0.965)


def esc(value: Any) -> str:
    # U+00B7 is missing from the Noto Bengali/Devanagari fonts; engines use it as a separator.
    return html.escape("" if value is None else str(value)).replace("\u00b7", "|")


def css(lang: str) -> str:
    # border-collapse: collapse makes MuPDF repaint table fills on every later page.
    return (
        _story_css(lang)
        + """
table { border-collapse: separate; border-spacing: 0; }
h1 { font-size: 15pt; font-weight: 700; color: #451a03; margin: 0 0 6pt 0; }
.lead { font-size: 9.4pt; color: #334155; margin-bottom: 8pt; }
.score { font-size: 20pt; font-weight: 700; color: #7c2d12; }
.good { color: #166534; font-weight: 700; }
.bad { color: #b91c1c; font-weight: 700; }
.mid { color: #b45309; font-weight: 700; }
.small { font-size: 7.6pt; color: #64748b; }
.ok { background-color: #f0fdf4; border: 0.8pt solid #22c55e; padding: 6pt 8pt; margin-bottom: 8pt; }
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
        self.archive = pymupdf.Archive(FONT_DIR) if self.lang in ("bn", "hi") else None
        self.doc = pymupdf.open()
        self.css = css(self.lang)

    # ---------------------------------------------------------------- pages

    def new_page(self) -> tuple[pymupdf.Page, _PageHtmlBatch]:
        page = self.doc.new_page(width=A4.width, height=A4.height)
        return page, _PageHtmlBatch(page, self.archive)

    def banner(
        self, page: pymupdf.Page, batch: _PageHtmlBatch, brand: str, title: str, subtitle: str
    ) -> float:
        """The dark header band; returns the y below it."""
        shape = page.new_shape()
        shape.draw_rect(pymupdf.Rect(0, 0, A4.width, 96))
        shape.finish(color=BRAND_DARK, fill=BRAND_DARK)
        shape.commit()
        batch.add(
            pymupdf.Rect(MARGIN, 18, A4.width - MARGIN, 90),
            f"<div style='color:#fbbf24;font-size:9pt;font-weight:700;'>{esc(brand)}</div>"
            f"<div style='color:#ffffff;font-size:17pt;font-weight:700;margin-top:3pt;'>{esc(title)}</div>"
            f"<div style='color:#fde68a;font-size:8.5pt;margin-top:2pt;'>{esc(subtitle)}</div>",
            self.css.replace("#1e293b", "#ffffff"),
        )
        return 110.0

    def html_box(self, batch: _PageHtmlBatch, rect: pymupdf.Rect, snippet: str) -> None:
        batch.add(rect, snippet, self.css)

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
        """North Indian chart. `asc_sign` 1–12; planets as (name, house 1–12, retrograde)."""
        lang = self.lang
        title_css = _label_css(lang, 7.4 if compact else 8.8)
        lbl_css = _label_css(lang, 7.0 if compact else 8.2)
        title_rect = pymupdf.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + 16)
        batch.add(title_rect, f"<b>{esc(title)}</b>", title_css)

        top = title_rect.y1 + 2
        size = min(rect.width, rect.y1 - top)
        cx = (rect.x0 + rect.x1) / 2.0
        x0, y0 = cx - size / 2.0, top
        x1, y1 = x0 + size, y0 + size
        xm, ym = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        shape = page.new_shape()
        shape.draw_rect(pymupdf.Rect(x0, y0, x1, y1))
        shape.finish(color=STROKE, fill=CREAM, width=1.1)
        for p1, p2 in (
            ((x0, y0), (x1, y1)),
            ((x1, y0), (x0, y1)),
            ((xm, y0), (x0, ym)),
            ((x0, ym), (xm, y1)),
            ((xm, y1), (x1, ym)),
            ((x1, ym), (xm, y0)),
        ):
            shape.draw_line(pymupdf.Point(*p1), pymupdf.Point(*p2))
            shape.finish(color=STROKE, width=0.7)
        shape.commit()

        by_house: dict[int, list[str]] = {h: [] for h in range(1, 13)}
        for name, house, retro in planets:
            if 1 <= house <= 12:
                label = planet_short(name, lang) + ("*" if retro else "")
                by_house[house].append(label)
        bw, bh = size * 0.27, size * 0.18
        for house, (fx, fy) in _HOUSE_CENTERS.items():
            hx, hy = x0 + fx * size, y0 + fy * size
            sign_no = (asc_sign - 1 + house - 1) % 12 + 1
            snippet = (
                f"<div style='color:#92400e;font-size:{5.6 if compact else 6.6}pt;'>{num(sign_no, lang)}</div>"
                f"<div style='color:#0f172a;font-weight:700;'>{esc(' '.join(by_house[house]))}</div>"
            )
            batch.add(
                pymupdf.Rect(hx - bw / 2, hy - bh / 2, hx + bw / 2, hy + bh / 2), snippet, lbl_css, fit=True
            )

    def story(self, body_html: str) -> None:
        """Flows HTML over as many A4 pages as it needs."""
        kwargs: dict[str, Any] = {"user_css": self.css}
        if self.archive is not None:
            kwargs["archive"] = self.archive
        story = pymupdf.Story(html=body_html, **kwargs)
        buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(buf)
        body = pymupdf.Rect(MARGIN, MARGIN, A4.width - MARGIN, A4.height - 44)
        more = 1
        pages_written = 0
        while more and pages_written < 120:
            dev = writer.begin_page(A4)
            more, _ = story.place(body)
            story.draw(device=dev, matrix=None)
            writer.end_page()
            pages_written += 1
        writer.close()
        with pymupdf.open("pdf", buf.getvalue()) as part:
            self.doc.insert_pdf(part)

    def finish(self, footer: str) -> bytes:
        """Footer line and page numbers on every page; returns the PDF."""
        try:
            total = len(self.doc)
            for number, page in enumerate(self.doc, start=1):
                batch = _PageHtmlBatch(page, self.archive)
                batch.add(
                    pymupdf.Rect(MARGIN, A4.height - 30, A4.width - 120, A4.height - 14),
                    f"<div style='font-size:6.6pt;color:#94a3b8;text-align:left;'>{esc(footer)}</div>",
                    _label_css(self.lang, 6.6),
                )
                batch.flush()
                page.insert_text(
                    pymupdf.Point(A4.width - 90, A4.height - 20),
                    f"{number} / {total}",
                    fontsize=8,
                    fontname="helv",
                    color=(0.45, 0.45, 0.5),
                )
            # garbage=4 merges the identical font streams each overlay page embeds (3.6 MB -> 0.7 MB).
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
