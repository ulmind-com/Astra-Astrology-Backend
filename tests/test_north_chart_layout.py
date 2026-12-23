"""Kundli PDF chart: sign numbers and planets stay inside their own house."""

from __future__ import annotations

import pymupdf
import pytest
from reportlab.pdfbase.pdfmetrics import stringWidth

from app.services.astrology.north_chart_layout import (
    fit_indic_labels,
    fit_labels,
    house_polygon,
    sign_position,
    span_at,
    stack_labels,
)

PLANETS = ["Su", "Mo", "Ma", "Me(R)", "Ju", "Ve(R)", "Sa(R)", "Ra(R)", "Ke(R)"]
# Every size the Kundli PDF draws.
SIZES = [(215, 215), (215, 205), (215, 190), (210, 160), (240, 175), (420, 204), (432, 215)]


def width_of(text: str, size: float) -> float:
    return float(stringWidth(text, "Helvetica-Bold", size))


def inside(house: int, w: float, h: float, x0: float, x1: float, y0: float, y1: float) -> bool:
    spans = [span_at(house_polygon(house, w, h), y) for y in (y0, y1)]
    return all(s is not None and x0 >= s[0] and x1 <= s[1] for s in spans)


@pytest.mark.parametrize(("w", "h"), SIZES)
@pytest.mark.parametrize("house", range(1, 13))
def test_sign_number_is_inside_its_house(house: int, w: float, h: float) -> None:
    x, y = sign_position(house, w, h)
    half = width_of("12", 6.5) / 2
    assert inside(house, w, h, x - half, x + half, y - 2.4, y + 2.4)


@pytest.mark.parametrize(("w", "h"), SIZES)
@pytest.mark.parametrize("house", range(1, 13))
@pytest.mark.parametrize("count", range(1, 8))
def test_planets_clear_the_lines_and_the_number(house: int, w: float, h: float, count: int) -> None:
    fitted = fit_labels(
        house, w, h, PLANETS[:count], width_of, max_font=6.0, min_font=4.0, sign_font=6.5
    )
    assert fitted is not None
    font, lines = fitted
    assert " ".join(line.text for line in lines).split() == PLANETS[:count]
    sx, sy = sign_position(house, w, h)
    for line in lines:
        half = width_of(line.text, font) / 2
        top = line.baseline + 0.72 * font
        assert inside(house, w, h, line.x - half, line.x + half, line.baseline, top)
        apart = (
            line.x + half < sx - 3
            or line.x - half > sx + 3
            or top < sy - 2.4
            or line.baseline > sy + 2.4
        )
        assert apart


def test_overfull_house_keeps_every_planet() -> None:
    labels = PLANETS * 3
    _, lines = stack_labels(2, 210, 160, labels, 4.0)
    assert " ".join(line.text for line in lines).split() == labels


@pytest.mark.parametrize(
    ("lang", "names"),
    [
        ("bn", ["সূর্য", "চন্দ্র", "মঙ্গল", "বুধ(ব)", "বৃহ", "শুক্র(ব)", "শনি(ব)", "কেতু(ব)"]),
        ("hi", ["सूर्य", "चन्द्र", "मंगल", "बुध(व)", "गुरु", "शुक्र(व)", "शनि(व)", "केतु(व)"]),
    ],
)
@pytest.mark.parametrize("house", range(1, 13))
@pytest.mark.parametrize("count", range(1, 9))
def test_bengali_and_hindi_charts_keep_every_planet_inside(
    lang: str, names: list[str], house: int, count: int
) -> None:
    box = pymupdf.Rect(50, 120, 290, 353)
    font, rows = fit_indic_labels(house, box, names[:count], lang, max_font=8.0, sign_font=7.0)
    assert [name for row, _ in rows for name in row] == names[:count]
    assert font >= 4.0
    for _, rect in rows:
        x0, x1 = rect.x0 + 4 - box.x0, rect.x1 - 4 - box.x0
        middle = box.y1 - (rect.y0 + rect.y1) / 2
        half = font * 0.36
        assert inside(house, box.width, box.height, x0, x1, middle - half, middle + half)
