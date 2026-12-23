"""Where the sign numbers and planets of a North Indian chart go in a PDF.

Works in the chart's own points (origin bottom-left, y up). Every sign number
sits inside its house, just off the inner corner, and planet names shrink or wrap
until they clear the house's lines and the sign number. The website and the App
follow the same rules in their `chart-label-layout.ts`.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pymupdf

Point = tuple[float, float]

# Houses 1-12 as fractions of the chart, anticlockwise from the top diamond. The
# first corner of each is the inner one, where the sign number goes.
_HOUSES: dict[int, tuple[Point, ...]] = {
    1: ((0.5, 0.5), (0.75, 0.75), (0.5, 1.0), (0.25, 0.75)),
    2: ((0.25, 0.75), (0.5, 1.0), (0.0, 1.0)),
    3: ((0.25, 0.75), (0.0, 1.0), (0.0, 0.5)),
    4: ((0.5, 0.5), (0.25, 0.75), (0.0, 0.5), (0.25, 0.25)),
    5: ((0.25, 0.25), (0.0, 0.5), (0.0, 0.0)),
    6: ((0.25, 0.25), (0.0, 0.0), (0.5, 0.0)),
    7: ((0.5, 0.5), (0.25, 0.25), (0.5, 0.0), (0.75, 0.25)),
    8: ((0.75, 0.25), (0.5, 0.0), (1.0, 0.0)),
    9: ((0.75, 0.25), (1.0, 0.0), (1.0, 0.5)),
    10: ((0.5, 0.5), (0.75, 0.25), (1.0, 0.5), (0.75, 0.75)),
    11: ((0.75, 0.75), (1.0, 0.5), (1.0, 1.0)),
    12: ((0.75, 0.75), (1.0, 1.0), (0.5, 1.0)),
}
_SIGN_INSET = 0.066
_LINE_HEIGHT = 1.12
_EDGE_PAD = 1.6
_CAP_HALF = 0.36  # half the height of a capital letter, in em


@dataclass(frozen=True)
class PlacedLine:
    labels: tuple[str, ...]
    x: float  # centre
    baseline: float

    @property
    def text(self) -> str:
        return " ".join(self.labels)


def house_polygon(house: int, width: float, height: float) -> list[Point]:
    return [(x * width, y * height) for x, y in _HOUSES[house]]


def sign_position(house: int, width: float, height: float) -> Point:
    """Centre of the house's sign number."""
    corners = _HOUSES[house]
    cx = sum(p[0] for p in corners) / len(corners) - corners[0][0]
    cy = sum(p[1] for p in corners) / len(corners) - corners[0][1]
    length = math.hypot(cx, cy)
    return (
        (corners[0][0] + cx / length * _SIGN_INSET) * width,
        (corners[0][1] + cy / length * _SIGN_INSET) * height,
    )


def span_at(polygon: list[Point], y: float) -> tuple[float, float] | None:
    """The x-range of a convex polygon along a horizontal line."""
    xs: list[float] = []
    for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1], strict=True):
        if y < min(ay, by) or y > max(ay, by):
            continue
        xs += [ax, bx] if ay == by else [ax + (y - ay) * (bx - ax) / (by - ay)]
    return (min(xs), max(xs)) if xs else None


def fit_labels(
    house: int,
    width: float,
    height: float,
    labels: list[str],
    text_width: Callable[[str, float], float],
    *,
    max_font: float,
    min_font: float,
    sign_font: float,
) -> tuple[float, list[PlacedLine]] | None:
    """The largest font, and the lines, that keep every label inside its house.

    None when they do not fit even at `min_font`.
    """
    polygon = house_polygon(house, width, height)
    sx, sy = sign_position(house, width, height)
    keep_x, keep_y = sign_font * 0.8, sign_font * 0.5
    mx = sum(p[0] for p in polygon) / len(polygon)
    my = sum(p[1] for p in polygon) / len(polygon)
    # Lean away from the sign number.
    ax, ay = mx + (mx - sx) * 0.15, my + (my - sy) * 0.15
    y_min, y_max = min(p[1] for p in polygon), max(p[1] for p in polygon)

    def row(y: float, half: float, needed: float) -> float | None:
        """Centre x for a row of this width at this height, if it is clear."""
        if y + half > y_max - _EDGE_PAD or y - half < y_min + _EDGE_PAD:
            return None
        top, bottom = span_at(polygon, y + half), span_at(polygon, y - half)
        if not top or not bottom:
            return None
        lo, hi = max(top[0], bottom[0]) + _EDGE_PAD, min(top[1], bottom[1]) - _EDGE_PAD
        pieces = [(lo, hi)]
        if y - half < sy + keep_y and y + half > sy - keep_y:
            pieces = [(lo, min(hi, sx - keep_x)), (max(lo, sx + keep_x), hi)]
        fits = [min(max(ax, a + needed / 2), b - needed / 2) for a, b in pieces if b - a >= needed]
        return min(fits, key=lambda x: abs(x - ax)) if fits else None

    font = max_font
    while font >= min_font - 1e-6:
        step, half = font * _LINE_HEIGHT, font * (_CAP_HALF + 0.08)
        for rows in range(1, len(labels) + 1):
            base, extra = divmod(len(labels), rows)
            for long_first in (True, False):
                lines: list[tuple[str, ...]] = []
                used = 0
                for i in range(rows):
                    size = base + int(i < extra if long_first else i >= rows - extra)
                    lines.append(tuple(labels[used : used + size]))
                    used += size
                widths = [text_width(" ".join(line), font) for line in lines]
                shift = 0.0
                while ay + shift <= y_max or ay - shift >= y_min:
                    for middle in (ay + shift, ay - shift):
                        ys = [middle + ((rows - 1) / 2 - i) * step for i in range(rows)]
                        xs = [row(y, half, w) for y, w in zip(ys, widths, strict=True)]
                        if all(x is not None for x in xs):
                            return font, [
                                PlacedLine(line, x or 0.0, y - _CAP_HALF * font)
                                for line, x, y in zip(lines, xs, ys, strict=True)
                            ]
                    shift += 1.0
        font -= 0.25
    return None


def stack_labels(
    house: int, width: float, height: float, labels: list[str], font: float
) -> tuple[float, list[PlacedLine]]:
    """Last resort for a house too full to fit: tight rows of three, so no planet is lost."""
    polygon = house_polygon(house, width, height)
    x = sum(p[0] for p in polygon) / len(polygon)
    y = sum(p[1] for p in polygon) / len(polygon)
    rows = [tuple(labels[i : i + 3]) for i in range(0, len(labels), 3)]
    return font, [
        PlacedLine(row, x, y + ((len(rows) - 1) / 2 - i) * font * _LINE_HEIGHT - _CAP_HALF * font)
        for i, row in enumerate(rows)
    ]


_FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
_BOLD_FONTS = {"bn": "NotoSansBengali-Bold.ttf", "hi": "NotoSansDevanagari-Bold.ttf"}


@lru_cache(maxsize=4)
def _indic_font(lang: str) -> pymupdf.Font:
    return pymupdf.Font(fontfile=str(_FONT_DIR / _BOLD_FONTS[lang]))


def fit_indic_labels(
    house: int,
    box: pymupdf.Rect,
    labels: list[str],
    lang: str,
    *,
    max_font: float,
    sign_font: float,
) -> tuple[float, list[tuple[tuple[str, ...], pymupdf.Rect]]]:
    """`fit_labels` for the Bengali and Hindi charts, which draw each row as HTML.

    `box` is the chart on the page (y down). Returns the font and, for each row,
    its labels and the page rectangle to put them in.
    """
    font_file = _indic_font(lang)

    def text_width(text: str, size: float) -> float:
        # Unshaped width: conjuncts only make the drawn text narrower.
        return float(font_file.text_length(text, fontsize=size))

    font, lines = fit_labels(
        house,
        box.width,
        box.height,
        labels,
        text_width,
        max_font=max_font,
        min_font=3.5,
        sign_font=sign_font,
    ) or stack_labels(house, box.width, box.height, labels, 3.5)
    rows = []
    for line in lines:
        x = box.x0 + line.x
        y = box.y1 - (line.baseline + _CAP_HALF * font)
        half = text_width(line.text, font) / 2 + 4
        rows.append((line.labels, pymupdf.Rect(x - half, y - font, x + half, y + font)))
    return font, rows
