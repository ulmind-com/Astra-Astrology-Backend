"""Forehead wrinkle and line detection (Samudrika Shastra planetary line analysis).

Straightens the forehead, finds creases darker than the skin on both sides of
them, follows each one, and names its planet by its height.
"""

from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class ForeheadLine:
    """Represents a single detected horizontal forehead fold/line."""

    y_center: int
    x_start: int
    x_end: int
    width_px: int
    prominence: float  # 0.0 to 1.0 (normalized depth/contrast of wrinkle)
    is_continuous: bool
    planet: str = ""  # key of face_course_photo.PLANETS, "" when none is left
    contour_points: list[tuple[int, int]] = field(default_factory=list)


@dataclass
class ForeheadAnalysisResult:
    """Complete biometric and Vedic analysis of the forehead surface."""

    lines_count: int
    lines: list[ForeheadLine]
    avg_prominence: float
    continuity_ratio: float
    forehead_height_px: float
    forehead_width_px: float
    area_type: str  # "smooth", "single_line", "two_lines", "three_lines", "multi_lines"
    shastra_interpretation: dict[str, str]


# Planet of a line by its height on the forehead, top to bottom (the client's
# course): (planet, lower edge as a share of the way from landmark 10 to the brows).
PLANET_BANDS = (
    ("saturn", 0.22),
    ("jupiter", 0.44),
    ("mars", 0.66),
    ("venus", 0.84),
    ("mercury", 1.01),
)


def assign_planets(
    lines: "list[ForeheadLine]", landmarks_px: list[tuple[float, float, float]]
) -> None:
    """Name each line's planet from where it lies, never from how many there are.

    A short line low on the forehead over one eye is the Sun's (person's right)
    or the Moon's (left). Heights are taken along the face's own axis, so a
    tilted head does not shift them.
    """
    p = np.asarray(landmarks_px, dtype=np.float64)[:, :2]
    top, brow = p[10], p[9]
    down = brow - top
    length = max(1e-6, float(np.linalg.norm(down)))
    down /= length
    across = p[454] - p[234]
    width = max(1e-6, float(np.linalg.norm(across)))
    across /= width
    order = [name for name, _ in PLANET_BANDS]
    taken = -1
    used: set[str] = set()
    for line in lines:
        mid = np.array([(line.x_start + line.x_end) / 2, line.y_center], dtype=np.float64)
        depth = float(np.dot(mid - top, down)) / length
        offset = float(np.dot(mid - top, across)) / width
        if line.width_px < 0.30 * width and depth > 0.45 and abs(offset) > 0.12:
            side = "sun" if offset < 0 else "moon"
            if side not in used:
                line.planet = side
                used.add(side)
                continue
        band = next((i for i, (_, edge) in enumerate(PLANET_BANDS) if depth < edge), 4)
        band = max(band, taken + 1)  # two lines never share a planet
        if band >= len(order):
            line.planet = ""
            continue
        taken = band
        line.planet = order[band]
        used.add(order[band])


# Everything below is for a face 560 px wide, about 4 px per millimetre.
_WORK_WIDTH = 560.0
_DARKER = 2.2  # how much darker (0-255) a crease is than the skin above and below
_CLEAR = 3.6  # the darkest part of a real crease reaches this
_MIN_SHARE = 0.17  # shortest line, as a share of the forehead's width
_WEIGHT = 0.85  # depth times share: a faint line must be long, a short one deep
_REACH = 1.45  # how far above landmark 10 there is still forehead


def _valleys(light: np.ndarray, skin: np.ndarray) -> np.ndarray:
    """How much darker each point is than the skin just above AND just below it."""
    best = np.zeros_like(light)
    for half, gap in ((2, 5), (3, 8)):
        centre = cv2.blur(light, (5, half))
        side = cv2.blur(light, (5, 5))
        above = np.roll(side, gap, axis=0)
        below = np.roll(side, -gap, axis=0)
        depth = np.minimum(above, below) - centre
        whole = np.roll(skin, gap, axis=0) & np.roll(skin, -gap, axis=0) & skin
        best = np.maximum(best, np.where(whole, depth, 0))
    # A crease runs on; pores, spots and single hairs do not.
    runs = []
    for degrees in (-24, -16, -8, 0, 8, 16, 24):
        slope = np.tan(np.radians(degrees))
        kernel = np.zeros((25, 41), np.float32)
        for x in range(41):
            kernel[int(round(12 + slope * (x - 20))), x] = 1 / 41
        runs.append(cv2.filter2D(np.clip(best, 0, 14), cv2.CV_32F, kernel))
    strength = np.maximum.reduce(runs)
    # One crease, one line: keep only the darkest row of each fold.
    return np.where(strength >= cv2.dilate(strength, np.ones((19, 1), np.uint8)), strength, 0)


def _strands(light: np.ndarray) -> np.ndarray:
    """Where the texture is hair: strong, and running steeply across the forehead."""
    gx = cv2.Sobel(light, cv2.CV_32F, 1, 0, ksize=3) / 8
    gy = cv2.Sobel(light, cv2.CV_32F, 0, 1, ksize=3) / 8
    xx, yy, xy = (cv2.GaussianBlur(q, (0, 0), 7) for q in (gx * gx, gy * gy, gx * gy))
    energy = np.sqrt(xx + yy)
    # Angle of the texture's own direction from the horizontal, 0..90 degrees.
    lean = np.abs(np.degrees(0.5 * np.arctan2(2 * xy, yy - xx)))
    # Strands all run one way; rough or grainy skin runs every way at once.
    one_way = np.sqrt((yy - xx) ** 2 + 4 * xy * xy) / (xx + yy + 1e-6)
    return (energy > 2.4) & (lean > 20) & (one_way > 0.4)


def _trace(strength: np.ndarray) -> list[np.ndarray]:
    """Follow each crease from its strongest point both ways; [x, y, strength] rows."""
    h, w = strength.shape
    left = strength.copy()
    lines = []
    for _ in range(24):
        y, x = np.unravel_index(int(np.argmax(left)), left.shape)
        if left[y, x] < _CLEAR:
            break
        points = [(int(x), int(y), float(left[y, x]))]
        for step in (-1, 1):
            cy, cx, missed = float(y), int(x), 0
            while 0 <= cx + step < w and missed < 14:
                cx += step
                lo, hi = max(0, int(cy) - 2), min(h, int(cy) + 3)
                window = left[lo:hi, cx]
                k = int(np.argmax(window))
                if window[k] >= _DARKER:
                    cy, missed = 0.6 * cy + 0.4 * (lo + k), 0
                    points.append((cx, lo + k, float(window[k])))
                else:
                    missed += 1
        for px, py, _s in points:
            left[max(0, py - 9) : py + 10, max(0, px - 2) : px + 3] = 0
        lines.append(np.array(sorted(points), dtype=np.float64))
    return lines


def analyze_forehead_lines(
    img_rgb: np.ndarray,
    landmarks_px: list[tuple[float, float, float]],
) -> ForeheadAnalysisResult:
    """Creases that really are darker than the skin on both sides of them.

    The limits are fixed, not relative to the photo: a relative one always finds
    "the darkest line", so it drew lines on smooth skin and missed real folds.
    """
    if len(landmarks_px) < 468:
        return _empty_result(0.0, 0.0)
    p = np.asarray(landmarks_px, dtype=np.float64)[:, :2]
    face_w = float(np.linalg.norm(p[454] - p[234]))
    if face_w < 90:
        return _empty_result(0.0, 0.0)
    k = _WORK_WIDTH / face_w
    # The forehead, straightened: columns run up from the brows.
    brow_ids = (54, 70, 63, 105, 66, 107, 9, 336, 296, 334, 293, 300, 284)
    brow = p[list(brow_ids)]
    up = p[10] - p[152]
    up /= max(1e-6, float(np.linalg.norm(up)))
    side = np.array([-up[1], up[0]])
    base = p[9]
    height = float(np.dot(p[10] - base, up)) * _REACH
    half = 0.36 * face_w
    cols, rows = int(2 * half * k), int(height * k)
    if rows < 40 or cols < 120:
        return _empty_result(2 * half, height)
    xs = np.linspace(-half, half, cols)
    ys = np.linspace(height, 0, rows)
    gx, gy = np.meshgrid(xs, ys)
    map_x = (base[0] + side[0] * gx + up[0] * gy).astype(np.float32)
    map_y = (base[1] + side[1] * gx + up[1] * gy).astype(np.float32)
    flat = cv2.remap(img_rgb, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    h_img, w_img = img_rgb.shape[:2]
    inside = (map_x >= 0) & (map_y >= 0) & (map_x < w_img - 1) & (map_y < h_img - 1)

    # Clear of the brows, whose upper edge is itself a dark line.
    order = np.argsort((brow - base) @ side)
    bx, by = ((brow - base) @ side)[order], ((brow - base) @ up)[order]
    floor = np.interp(xs, bx, by) + 0.030 * face_w
    clear = gy > floor[None, :]
    # The forehead rounds off: nothing outside an ellipse from temple to temple.
    # On a turned head one temple is close: stop there.
    inside &= (gx > bx[0]) & (gx < bx[-1])
    curve = (gx / half) ** 2 + (np.maximum(0, gy) / height) ** 2 < 1.0

    lab = cv2.cvtColor(flat, cv2.COLOR_RGB2LAB).astype(np.float32)
    core = lab[int(rows * 0.45) : int(rows * 0.8), int(cols * 0.3) : int(cols * 0.7)].reshape(-1, 3)
    tone = np.median(core, axis=0)
    # A full fringe: the "forehead" does not look like the cheeks at all.
    r = max(3, int(0.03 * face_w))
    cheeks = [
        img_rgb[max(0, int(y) - r) : int(y) + r, max(0, int(x) - r) : int(x) + r].reshape(-1, 3)
        for x, y in (p[50], p[280], p[205], p[425])
    ]
    cheek_px = np.concatenate(cheeks)
    if len(cheek_px):
        cheek = np.median(cv2.cvtColor(cheek_px[None], cv2.COLOR_RGB2LAB)[0].astype(np.float32), axis=0)
        if cheek[0] - tone[0] > 55:
            return _empty_result(2 * half, height)
    soft = cv2.GaussianBlur(lab, (0, 0), 5)
    # Hair, a fringe or a cap: far from the skin's own light and colour.
    off = np.abs(soft[:, :, 0] - tone[0]) > 62
    off |= np.linalg.norm(soft[:, :, 1:] - tone[1:], axis=2) > 24
    off |= _strands(cv2.GaussianBlur(lab[:, :, 0], (0, 0), 1.0)) & (gy > floor[None, :] + 0.02 * face_w)
    off = cv2.dilate(off.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
    area = inside & clear & curve
    skin = area & ~off
    # More than half covered by hair: what is left shows strands, not creases.
    if skin.sum() < 0.16 * skin.size or skin.sum() < 0.45 * area.sum():
        return _empty_result(2 * half, height)

    light = cv2.GaussianBlur(lab[:, :, 0], (0, 0), 1.1)
    strength = np.where(skin, _valleys(light, skin), 0)
    traces = [
        t for t in _trace(strength)
        if len(t) >= 0.5 * (t[-1, 0] - t[0, 0] + 1) and np.ptp(t[:, 1]) < 0.45 * max(1.0, np.ptp(t[:, 0]))
    ]

    # Pieces at one height are one broken line.
    groups: list[list[np.ndarray]] = []
    for t in sorted(traces, key=lambda t: -len(t)):
        for g in groups:
            last = g[0]
            y_there = np.interp(np.clip(t[:, 0].mean(), last[0, 0], last[-1, 0]), last[:, 0], last[:, 1])
            apart = all(t[-1, 0] < q[0, 0] + 6 or t[0, 0] > q[-1, 0] - 6 for q in g)
            if apart and abs(t[:, 1].mean() - y_there) < 0.075 * rows + 4:
                g.append(t)
                break
        else:
            groups.append([t])

    found: list[ForeheadLine] = []
    for g in groups:
        points = np.vstack(sorted(g, key=lambda t: t[0, 0]))
        span = float(points[:, 0].max() - points[:, 0].min() + 1)
        drawn = float(sum(len(t) for t in g))
        if drawn < _MIN_SHARE * cols or float(np.median(points[:, 2])) * drawn / cols < _WEIGHT:
            continue
        # Only out by the temple: hair or shadow, not a line of the forehead.
        if abs(points[:, 0].mean() - cols / 2) > 0.36 * cols:
            continue
        # A slanting line that runs out of the hair is a strand of it.
        slope = abs(float(np.polyfit(points[:, 0], points[:, 1], 1)[0]))
        ends = [points[0, :2].astype(int), points[-1, :2].astype(int)]
        if slope > 0.2 and any(off[max(0, y - 9) : y + 10, max(0, x - 14) : x + 15].any() for x, y in ends):
            continue
        at = points[:, :2].astype(int)
        image_xy = [(int(map_x[y, x]), int(map_y[y, x])) for x, y in at[:: max(1, len(at) // 60)]]
        found.append(
            ForeheadLine(
                y_center=int(np.mean([q[1] for q in image_xy])),
                x_start=min(q[0] for q in image_xy),
                x_end=max(q[0] for q in image_xy),
                width_px=int(span / k),
                prominence=round(min(1.0, float(np.median(points[:, 2])) / 12.0), 2),
                is_continuous=drawn / span >= 0.75,
                contour_points=image_xy,
            )
        )
    # At most seven, the clearest ones, listed from the hairline down.
    found = sorted(found, key=lambda x: -x.prominence * x.width_px)[:7]
    found.sort(key=lambda x: x.y_center)
    assign_planets(found, landmarks_px)
    count = len(found)
    return ForeheadAnalysisResult(
        lines_count=count,
        lines=found,
        avg_prominence=round(float(np.mean([x.prominence for x in found])), 2) if found else 0.0,
        continuity_ratio=round(float(np.mean([1.0 if x.is_continuous else 0.5 for x in found])), 2) if found else 1.0,
        forehead_height_px=round(height, 1),
        forehead_width_px=round(2 * half, 1),
        area_type=("smooth", "single_line", "two_lines", "three_lines", "multi_lines")[min(count, 4)],
        shastra_interpretation=_get_shastra_interpretation(count),
    )


def _empty_result(w: float, h: float) -> ForeheadAnalysisResult:
    return ForeheadAnalysisResult(
        lines_count=0,
        lines=[],
        avg_prominence=0.0,
        continuity_ratio=1.0,
        forehead_height_px=round(h, 1),
        forehead_width_px=round(w, 1),
        area_type="smooth",
        shastra_interpretation=_get_shastra_interpretation(0),
    )


def _get_shastra_interpretation(count: int) -> dict[str, str]:
    """What the number of lines means, in all three languages."""
    from app.data.face_rules_seed import FOREHEAD_LINE_TEXT

    option = ("smooth", "single_line", "two_lines", "three_lines", "multi_lines")[min(count, 4)]
    title, meaning = FOREHEAD_LINE_TEXT[option]
    out: dict[str, str] = {}
    for i, lang in enumerate(("en", "bn", "hi")):
        out[f"title_{lang}"] = title[i]
        out[f"meaning_{lang}"] = meaning[i]
    return out
