"""Reads the signs of foreign travel from the whole hand.

The main scan works in a square frame cut around the four principal creases. That
frame stops short of the three places the travel signs live: the outer (percussion)
edge of the Moon mount, the lower end of the life line, and the wrist. This module
therefore re-samples the photo into its own frame, keeps only skin, and follows
every crease it can see there.

Frame used below: the wrist landmark is the origin, one unit is the distance from
the wrist to the base of the middle finger, `u` grows towards the little finger and
`v` grows towards the fingers.

Three answers are possible for every sign and they are never mixed up:
  True   the sign was measured,
  False  the place was clearly visible and the sign is not there,
  None   the place could not be seen in this photo, so nothing is claimed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import cv2
import numpy as np

from app.services.palm_cv import landmarks as lm

_W, _H = 760, 720
_OX, _OY = 380, 600
_UNIT = 480.0
_ORIENTATIONS = 24


@dataclass
class HandSurface:
    """The photo re-sampled to the frame described above."""

    image: np.ndarray
    skin: np.ndarray
    inner: np.ndarray
    inside: np.ndarray
    response: np.ndarray
    angle: np.ndarray
    points: np.ndarray
    to_surface: np.ndarray
    noise: float

    def uv(self, xy: Any) -> tuple[float, float]:
        return (float(xy[0]) - _OX) / _UNIT, (_OY - float(xy[1])) / _UNIT

    def to_image(self, points: np.ndarray) -> np.ndarray:
        inverse = cv2.invertAffineTransform(self.to_surface)
        return (inverse[:, :2] @ np.asarray(points, dtype=np.float32).T).T + inverse[:, 2]


@dataclass
class Line:
    """One crease followed from end to end, in frame coordinates (u, v)."""

    path: np.ndarray
    length: float
    strength: float
    pixels: np.ndarray = field(repr=False, default_factory=lambda: np.zeros((0, 2)))

    @property
    def low(self) -> np.ndarray:
        return self.path[0] if self.path[0][1] <= self.path[-1][1] else self.path[-1]

    @property
    def high(self) -> np.ndarray:
        return self.path[-1] if self.path[0][1] <= self.path[-1][1] else self.path[0]

    @property
    def outer(self) -> np.ndarray:
        return self.path[0] if self.path[0][0] >= self.path[-1][0] else self.path[-1]

    @property
    def inner(self) -> np.ndarray:
        return self.path[-1] if self.path[0][0] >= self.path[-1][0] else self.path[0]

    @property
    def tilt_deg(self) -> float:
        """0 is level, 90 is upright."""
        d = np.abs(self.path[-1] - self.path[0])
        return float(np.degrees(np.arctan2(d[1], max(d[0], 1e-6))))

    @property
    def straightness(self) -> float:
        return float(np.linalg.norm(self.path[-1] - self.path[0]) / max(self.length, 1e-6))


# ----------------------------------------------------------------------------------
# From photo to creases
# ----------------------------------------------------------------------------------
def build_surface(
    image_rgb: np.ndarray, landmarks_px: list[tuple[float, float]]
) -> HandSurface | None:
    points = np.array([[p[0], p[1]] for p in landmarks_px], dtype=np.float32)
    if len(points) < 21:
        return None
    wrist = points[lm.WRIST]
    up = points[lm.MIDDLE_MCP] - wrist
    palm_length = float(np.linalg.norm(up))
    if palm_length < 60:
        return None
    up = up / palm_length
    right = np.array([-up[1], up[0]], dtype=np.float32)
    if float((points[lm.THUMB_CMC] - wrist) @ right) > 0:
        right = -right  # the thumb is always on the left, whichever hand it is
    scale = _UNIT / palm_length
    matrix = np.array(
        [
            [right[0] * scale, right[1] * scale, _OX - scale * float(right @ wrist)],
            [-up[0] * scale, -up[1] * scale, _OY + scale * float(up @ wrist)],
        ],
        dtype=np.float32,
    )
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    warped = cv2.warpAffine(image_rgb, matrix, (_W, _H), flags=interpolation, borderValue=(0, 0, 0))
    inside = cv2.warpAffine(
        np.full(image_rgb.shape[:2], 255, np.uint8), matrix, (_W, _H), flags=cv2.INTER_NEAREST
    )
    surface_points = (matrix[:, :2] @ points.T).T + matrix[:, 2]
    skin = _skin_mask(warped, inside, surface_points)
    if skin is None:
        return None
    response, angle, inner = _line_response(warped, skin)
    values = response[inner > 0]
    if values.size < 5000:
        return None
    return HandSurface(
        image=warped,
        skin=skin,
        inner=inner,
        inside=inside,
        response=response,
        angle=angle,
        points=surface_points,
        to_surface=matrix,
        noise=max(float(np.median(values)), 1e-3),
    )


def _skin_mask(warped: np.ndarray, inside: np.ndarray, points: np.ndarray) -> np.ndarray | None:
    """Skin of this hand only, learnt from the middle of this same palm."""
    core = np.zeros((_H, _W), np.uint8)
    hull = cv2.convexHull(points[[0, 1, 5, 9, 13, 17]].astype(np.int32))
    cv2.fillConvexPoly(core, hull, 255)
    core = cv2.erode(core, np.ones((15, 15), np.uint8)) & inside
    if int((core > 0).sum()) < 4000:
        return None
    lab = cv2.cvtColor(cv2.GaussianBlur(warped, (0, 0), 3), cv2.COLOR_RGB2LAB).astype(np.float32)
    sample = lab[core > 0]
    centre = np.median(sample, axis=0)
    covariance = np.cov((sample - centre).T) + np.diag([60.0, 6.0, 6.0])
    delta = lab - centre
    distance = np.einsum("...i,ij,...j->...", delta, np.linalg.inv(covariance), delta)
    skin = ((distance < 16) & (inside > 0)).astype(np.uint8) * 255
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((21, 21), np.uint8)) & inside
    count, labels = cv2.connectedComponents(skin)
    if count < 2:
        return None
    overlap = np.bincount(labels[core > 0], minlength=count)
    overlap[0] = 0
    if overlap.max() == 0:
        return None
    return (labels == int(overlap.argmax())).astype(np.uint8) * 255


def _line_response(
    warped: np.ndarray, skin: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """How much darker each point is than the skin beside it, along its best direction."""
    rgb = warped.astype(np.float32)
    grey = 0.15 * rgb[..., 0] + 0.5 * rgb[..., 1] + 0.35 * rgb[..., 2]
    weight = (skin > 0).astype(np.float32)
    background = cv2.GaussianBlur(grey * weight, (0, 0), 14) / np.maximum(
        cv2.GaussianBlur(weight, (0, 0), 14), 1e-3
    )
    darkness = np.where(weight > 0, (background - grey) / np.maximum(background, 20), 0).astype(
        np.float32
    )
    across, along = 2.0, 9.0
    reach = int(3 * along) | 1
    axis = np.arange(-reach, reach + 1, dtype=np.float32)
    grid_x, grid_y = np.meshgrid(axis, axis)
    best = np.full((_H, _W), -1.0, np.float32)
    direction = np.zeros((_H, _W), np.float32)
    for index in range(_ORIENTATIONS):
        theta = np.pi * index / _ORIENTATIONS
        a = grid_x * np.cos(theta) + grid_y * np.sin(theta)
        b = -grid_x * np.sin(theta) + grid_y * np.cos(theta)
        kernel = (
            (1 - b * b / across**2)
            * np.exp(-b * b / (2 * across**2))
            * np.exp(-a * a / (2 * along**2))
        )
        kernel -= kernel.mean()
        kernel /= np.sqrt((kernel**2).sum())
        value = cv2.filter2D(darkness, cv2.CV_32F, kernel, borderType=cv2.BORDER_REFLECT)
        better = value > best
        best[better] = value[better]
        direction[better] = theta
    inner = cv2.erode(skin, np.ones((13, 13), np.uint8))
    best[inner == 0] = 0
    return np.maximum(best, 0), direction, inner


def follow_lines(surface: HandSurface, min_length: float = 0.07) -> list[Line]:
    """Every crease standing clearly above this photo's own noise."""
    best, theta, inner = surface.response, surface.angle, surface.inner
    high = max(0.20, 3.0 * surface.noise)
    low = max(0.115, 1.75 * surface.noise)
    normal_x = np.rint(-np.sin(theta)).astype(int)
    normal_y = np.rint(np.cos(theta)).astype(int)
    rows, cols = np.mgrid[0:_H, 0:_W]
    side_a = best[np.clip(rows + normal_y, 0, _H - 1), np.clip(cols + normal_x, 0, _W - 1)]
    side_b = best[np.clip(rows - normal_y, 0, _H - 1), np.clip(cols - normal_x, 0, _W - 1)]
    ys, xs = np.nonzero((best >= side_a) & (best >= side_b) & (best >= high))
    order = np.argsort(-best[ys, xs], kind="stable")
    used = np.zeros((_H, _W), np.uint8)
    lines: list[Line] = []

    def walk(x: float, y: float, dx: float, dy: float) -> tuple[list, list]:
        path: list[tuple[float, float]] = []
        values: list[float] = []
        weak = 0
        for _ in range(400):
            ahead_x, ahead_y = x + 2 * dx, y + 2 * dy
            top = -1.0
            next_x = next_y = heading = 0.0
            for offset in (0, -1, 1, -2, 2):
                qx, qy = ahead_x - dy * offset, ahead_y + dx * offset
                ix, iy = int(round(qx)), int(round(qy))
                if not (0 <= ix < _W and 0 <= iy < _H) or inner[iy, ix] == 0:
                    continue
                angle = theta[iy, ix]
                agree = abs(np.cos(angle) * dx + np.sin(angle) * dy)
                value = (best[iy, ix] if agree > 0.8 else 0.0) * agree - 0.012 * abs(offset)
                if value > top:
                    top, next_x, next_y, heading = float(value), qx, qy, float(angle)
            if top < 0:
                break
            weak = weak + 1 if top < low else 0
            if weak > 4 or used[int(round(next_y)), int(round(next_x))]:
                break
            tx, ty = np.cos(heading), np.sin(heading)
            if tx * dx + ty * dy < 0:
                tx, ty = -tx, -ty
            if top >= low:
                dx, dy = 0.6 * dx + 0.4 * tx, 0.6 * dy + 0.4 * ty
                size = np.hypot(dx, dy)
                dx, dy = dx / size, dy / size
            x, y = next_x, next_y
            path.append((x, y))
            values.append(top)
        if weak:
            path, values = path[:-weak], values[:-weak]
        return path, values

    for k in order:
        x, y = int(xs[k]), int(ys[k])
        if used[y, x]:
            continue
        angle = theta[y, x]
        ahead, ahead_values = walk(x, y, np.cos(angle), np.sin(angle))
        behind, behind_values = walk(x, y, -np.cos(angle), -np.sin(angle))
        pixels = np.array(behind[::-1] + [(x, y)] + ahead, dtype=np.float32)
        cv2.polylines(used, [pixels.astype(np.int32).reshape(-1, 1, 2)], False, 1, 5)
        used[y, x] = 1
        if len(pixels) < 3:
            continue
        length = float(np.hypot(*np.diff(pixels, axis=0).T).sum()) / _UNIT
        if length < min_length:
            continue
        values = np.array(behind_values + [best[y, x]] + ahead_values)
        path = np.column_stack([(pixels[:, 0] - _OX) / _UNIT, (_OY - pixels[:, 1]) / _UNIT])
        lines.append(Line(path=path, length=length, strength=float(values.mean()), pixels=pixels))
    return lines


def drop_outline(surface: HandSurface, lines: list[Line]) -> list[Line]:
    """Remove traces of the hand's own outline, which is shading and not a crease."""
    depth = cv2.distanceTransform((surface.skin > 0).astype(np.uint8), cv2.DIST_L2, 5) / _UNIT
    kept: list[Line] = []
    for line in lines:
        x = np.clip(np.rint(line.pixels[:, 0]).astype(int), 0, _W - 1)
        y = np.clip(np.rint(line.pixels[:, 1]).astype(int), 0, _H - 1)
        if float((depth[y, x] < 0.05).mean()) < 0.6:
            kept.append(line)
    return kept


def link_lines(lines: list[Line], gap: float = 0.07, turn_deg: float = 28.0) -> list[Line]:
    """Join pieces of one crease that a highlight or a fold has cut in two."""
    waiting = sorted(lines, key=lambda line: -line.length)
    limit = float(np.cos(np.radians(turn_deg)))
    done: list[Line] = []
    while waiting:
        current = waiting.pop(0)
        grown = True
        while grown:
            grown = False
            tips = np.array([current.path[0], current.path[-1]])
            for j, other in enumerate(waiting):
                ends = np.array([other.path[0], other.path[-1]])
                if np.abs(tips[:, None] - ends[None]).max(axis=2).min() > gap:
                    continue
                joined = _join(current, other, gap, limit)
                if joined is not None:
                    current = joined
                    waiting.pop(j)
                    grown = True
                    break
        done.append(current)
    return done


def _end_heading(path: np.ndarray) -> np.ndarray:
    """Direction in which the path leaves its last point."""
    back = path[max(0, len(path) - 12)]
    step = path[-1] - back
    return step / max(float(np.linalg.norm(step)), 1e-6)


def _join(a: Line, b: Line, gap: float, limit: float) -> Line | None:
    for first in (a.path, a.path[::-1]):
        for second in (b.path, b.path[::-1]):
            bridge = second[0] - first[-1]
            distance = float(np.linalg.norm(bridge))
            if distance > gap:
                continue
            leaving, entering = _end_heading(first), -_end_heading(second[::-1])
            if float(leaving @ entering) < limit:
                continue
            if distance > 0.02 and float(leaving @ (bridge / distance)) < limit:
                continue
            total = a.length + b.length
            return Line(
                path=np.vstack([first, second]),
                length=total + distance,
                strength=(a.strength * a.length + b.strength * b.length) / total,
            )
    return None


# ----------------------------------------------------------------------------------
# The life line, followed around the thumb
# ----------------------------------------------------------------------------------
@dataclass
class LifeLine:
    path: np.ndarray
    clear: np.ndarray  # one flag per point: does it stand above the noise there?
    found: bool

    @property
    def end(self) -> np.ndarray:
        seen = np.nonzero(self.clear)[0]
        return self.path[int(seen[-1])] if seen.size else self.path[-1]


def follow_life_line(surface: HandSurface) -> LifeLine:
    """The strongest continuous path that sweeps from above the thumb to the wrist."""
    pts = surface.points
    centre = 0.45 * pts[lm.THUMB_CMC] + 0.55 * pts[lm.THUMB_MCP]
    first = 0.35 * pts[lm.THUMB_MCP] + 0.65 * pts[lm.INDEX_MCP] - centre
    last = pts[lm.WRIST] + np.array([0, 10]) - centre
    start_angle = float(np.arctan2(first[1], first[0]))
    stop_angle = float(np.arctan2(last[1], last[0]))
    if stop_angle < start_angle:
        stop_angle += 2 * np.pi
    steps = 110
    angles = np.linspace(start_angle, stop_angle, steps)
    radii = np.arange(50, 330, 2.0)
    xs = centre[0] + np.outer(np.cos(angles), radii)
    ys = centre[1] + np.outer(np.sin(angles), radii)
    ix = np.clip(np.rint(xs).astype(int), 0, _W - 1)
    iy = np.clip(np.rint(ys).astype(int), 0, _H - 1)
    # Capped, so one very dark spot cannot pull the path off the real crease.
    value = np.minimum(surface.response[iy, ix], 0.45)
    theta = surface.angle[iy, ix]
    along = np.abs(
        np.cos(theta) * -np.sin(angles)[:, None] + np.sin(theta) * np.cos(angles)[:, None]
    )
    usable = (xs >= 0) & (xs < _W) & (ys >= 0) & (ys < _H) & (surface.inner[iy, ix] > 0)
    gain = np.where(usable, value * np.clip((along - 0.55) / 0.4, 0, 1), -0.05)

    width = len(radii)
    score = gain[0].copy()
    came_from: list[np.ndarray] = []
    for k in range(1, steps):
        best = np.full(width, -1e9)
        origin = np.zeros(width, int)
        for shift in range(-6, 7):
            moved = np.full(width, -1e9)
            if shift >= 0:
                moved[shift:] = score[: width - shift]
            else:
                moved[:shift] = score[-shift:]
            moved -= 0.012 * abs(shift)
            better = moved > best
            best[better] = moved[better]
            origin[better] = (np.arange(width) - shift)[better]
        score = best + gain[k]
        came_from.append(origin)
    column = int(score.argmax())
    columns = [column]
    for origin in reversed(came_from):
        column = int(origin[column])
        columns.append(column)
    picked = np.array(columns[::-1])
    row = np.arange(steps)
    path = np.column_stack([(xs[row, picked] - _OX) / _UNIT, (_OY - ys[row, picked]) / _UNIT])
    clear = gain[row, picked] > 2.0 * surface.noise
    # The upper arc is what makes it the life line; without it the path may simply
    # have slid down the fate line.
    found = (
        float(clear.mean()) >= 0.80
        and float(clear[: steps * 2 // 5].mean()) >= 0.70
        and float(np.median(gain[row, picked])) >= max(0.13, 3.0 * surface.noise)
    )
    return LifeLine(path=path, clear=clear, found=found)


def _nearest(path: np.ndarray, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each point: its distance to the path, signed + on the little-finger side."""
    gaps = points[:, None, :] - path[None, :, :]
    distance = np.sqrt((gaps**2).sum(axis=2))
    index = distance.argmin(axis=1)
    tangent = np.gradient(path, axis=0)[index]
    offset = points - path[index]
    # The path runs from the fingers to the wrist, so its left-hand side is the outside.
    side = np.where(tangent[:, 0] * offset[:, 1] - tangent[:, 1] * offset[:, 0] >= 0, 1.0, -1.0)
    return distance[np.arange(len(points)), index] * side, index


# ----------------------------------------------------------------------------------
# The signs
# ----------------------------------------------------------------------------------
@dataclass
class TravelSigns:
    """What was measured. See the module docstring for True / False / None."""

    readable: bool = False
    signs: dict[str, bool | None] = field(default_factory=dict)
    travel_lines: list[dict[str, Any]] = field(default_factory=list)
    bracelet_count: int | None = None
    life_end: list[float] | None = None
    #: Paths in photo pixels, for drawing on the user's own picture.
    drawings: list[dict[str, Any]] = field(default_factory=list)


SIGN_IDS = (
    "life_moon_fork",
    "life_ends_moon",
    "life_returns_home",
    "life_break_fate_cover",
    "double_life_line",
    "travel_lines",
    "fate_from_moon",
    "chandra_rekha",
    "chandra_triangle",
    "mercury_triangle",
    "bracelet_to_moon",
    "moon_cross",
    "moon_grille",
)


def _outer_edge(surface: HandSurface) -> dict[int, float]:
    """Row -> u of the little-finger edge, only where the photo shows past it."""
    edge: dict[int, float] = {}
    for y in range(int(_OY - 0.52 * _UNIT), int(_OY - 0.04 * _UNIT)):
        cols = np.nonzero(surface.skin[y, _OX:] > 0)[0]
        if cols.size == 0:
            continue
        x = _OX + int(cols[-1])
        beyond = x + 10
        if beyond < _W and surface.inside[y, beyond] > 0:
            edge[y] = (x - _OX) / _UNIT
    return edge


def _coverage(surface: HandSurface, u0: float, u1: float, v0: float, v1: float) -> float:
    x0, x1 = int(_OX + u0 * _UNIT), int(_OX + u1 * _UNIT)
    y0, y1 = int(_OY - v1 * _UNIT), int(_OY - v0 * _UNIT)
    patch = surface.inner[max(0, y0) : min(_H, y1), max(0, x0) : min(_W, x1)]
    return float((patch > 0).mean()) if patch.size else 0.0


def _fork(life: LifeLine, lines: list[Line]) -> Line | None:
    """A branch that leaves the lower life line and heads for the Moon mount."""
    best: Line | None = None
    for line in lines:
        path = line.path if line.path[0][1] >= line.path[-1][1] else line.path[::-1]
        signed, index = _nearest(life.path, path)
        away = signed > 0.025
        if not away[-3:].all():
            continue
        # The part after the line last touched the life line.
        touching = np.nonzero(~away)[0]
        begin = int(touching[-1]) + 1 if touching.size else 0
        if abs(signed[begin]) > 0.05:
            continue  # starts away from the life line, so it is another line
        if signed.min() < -0.05:
            continue  # came across from the thumb side: an influence line, not a branch
        if (signed[:begin] > 0.05).any():
            continue  # also runs on above the joint: it only brushes past the life line
        branch = path[begin:]
        if len(branch) < 6:
            continue
        joint, tip = branch[0], branch[-1]
        length = float(np.hypot(*np.diff(branch, axis=0).T).sum())
        joint_v = float(life.path[index[begin]][1])
        if not (0.02 <= joint_v <= 0.55) or not life.clear[index[begin]]:
            continue
        falls = joint[1] - tip[1]
        if length < 0.10 or falls < 0.07 or tip[1] > 0.36 or signed[-1] < 0.06:
            continue
        if falls / max(length, 1e-6) < 0.60:
            continue
        # It has to arrive on the Moon side. A crease that splits off and then curls
        # back under the thumb is a doubled life line, not a road away from home.
        if tip[0] < joint[0] + 0.02 or tip[0] < 0.05:
            continue
        # The life line itself must carry on below the joint, or this is just its end.
        below = life.clear[index[begin] :]
        if len(below) < 8 or below.mean() < 0.55:
            continue
        if best is None or length > best.length:
            best = Line(path=branch, length=length, strength=line.strength)
    return best


def _travel_lines(lines: list[Line], edge: dict[int, float]) -> list[Line]:
    kept: list[Line] = []
    for line in sorted(lines, key=lambda item: -item.strength * item.length):
        outer, inner = line.outer, line.inner
        if not 0.05 <= outer[1] <= 0.51 or not 0.07 <= line.length <= 0.40:
            continue
        if line.tilt_deg > 45 or line.straightness < 0.88 or outer[0] - inner[0] < 0.05:
            continue
        border = edge.get(int(round(_OY - outer[1] * _UNIT)))
        if border is None or border - outer[0] > 0.10:
            continue
        middle = line.path[len(line.path) // 2]
        # Two traces a few pixels apart are the two sides of one crease.
        if any(abs(middle[1] - other.path[len(other.path) // 2][1]) < 0.028 for other in kept):
            continue
        kept.append(line)
    return kept


def _crossing(a: Line, b: Line) -> tuple[float, float, float] | None:
    """Where two nearly straight lines meet: position along each (0..1) and the angle."""
    p, r = a.path[0], a.path[-1] - a.path[0]
    q, s = b.path[0], b.path[-1] - b.path[0]
    denominator = float(r[0] * s[1] - r[1] * s[0])
    if abs(denominator) < 1e-9:
        return None
    delta = q - p
    t = float(delta[0] * s[1] - delta[1] * s[0]) / denominator
    w = float(delta[0] * r[1] - delta[1] * r[0]) / denominator
    cosine = abs(float(r @ s)) / max(float(np.linalg.norm(r) * np.linalg.norm(s)), 1e-9)
    return t, w, float(np.degrees(np.arccos(min(1.0, cosine))))


def _in_zone(line: Line, zone: tuple[float, float, float, float]) -> bool:
    u0, u1, v0, v1 = zone
    middle = line.path.mean(axis=0)
    return bool(u0 <= middle[0] <= u1 and v0 <= middle[1] <= v1)


def _triangles(
    surface: HandSurface, lines: list[Line], zone: tuple[float, float, float, float]
) -> list[np.ndarray]:
    """Closed three-sided figures whose sides are creases and little else."""
    pool = [x for x in lines if _in_zone(x, zone) and x.straightness > 0.93 and x.length <= 0.30]
    pool = sorted(pool, key=lambda line: -line.strength)[:24]
    low = max(0.13, 2.0 * surface.noise)
    found: list[np.ndarray] = []
    for i in range(len(pool)):
        for j in range(i + 1, len(pool)):
            first = _crossing(pool[i], pool[j])
            if first is None or first[2] < 28:
                continue
            for k in range(j + 1, len(pool)):
                second, third = _crossing(pool[j], pool[k]), _crossing(pool[i], pool[k])
                if second is None or third is None or min(second[2], third[2]) < 28:
                    continue
                corners = np.array(
                    [
                        pool[i].path[0] + first[0] * (pool[i].path[-1] - pool[i].path[0]),
                        pool[j].path[0] + second[0] * (pool[j].path[-1] - pool[j].path[0]),
                        pool[i].path[0] + third[0] * (pool[i].path[-1] - pool[i].path[0]),
                    ]
                )
                sides = [float(np.linalg.norm(corners[m] - corners[(m + 1) % 3])) for m in range(3)]
                if min(sides) < 0.05 or max(sides) > 0.24:
                    continue
                # Lines that run on well past the corners are ordinary creases that
                # happen to cross; a real triangle is made of its own three sides.
                if pool[i].length + pool[j].length + pool[k].length > 1.45 * sum(sides):
                    continue
                if _side_cover(surface, corners, low) < 0.9:
                    continue
                if all(np.linalg.norm(corners.mean(axis=0) - o.mean(axis=0)) > 0.05 for o in found):
                    found.append(corners)
    return found


def _side_cover(surface: HandSurface, corners: np.ndarray, low: float) -> float:
    """The weakest side: how much of it lies on a visible crease."""
    near = cv2.dilate(surface.response, np.ones((7, 7), np.uint8))
    worst = 1.0
    for m in range(3):
        a, b = corners[m], corners[(m + 1) % 3]
        along = a + np.linspace(0.06, 0.94, 24)[:, None] * (b - a)
        x = np.clip(np.rint(_OX + along[:, 0] * _UNIT).astype(int), 0, _W - 1)
        y = np.clip(np.rint(_OY - along[:, 1] * _UNIT).astype(int), 0, _H - 1)
        worst = min(worst, float((near[y, x] >= low).mean()))
    return worst


def _cross_and_grille(
    lines: list[Line], zone: tuple[float, float, float, float]
) -> tuple[Line | None, bool]:
    pool = [
        x for x in lines if _in_zone(x, zone) and x.straightness > 0.93 and 0.05 <= x.length <= 0.20
    ]
    meets: dict[int, list[tuple[int, float, float, float]]] = {}
    for i in range(len(pool)):
        for j in range(len(pool)):
            if i == j:
                continue
            hit = _crossing(pool[i], pool[j])
            if hit and 0.0 <= hit[0] <= 1.0 and 0.0 <= hit[1] <= 1.0 and hit[2] >= 50:
                meets.setdefault(i, []).append((j, *hit))
    # A grille: at least two lines that are each cut by the same two or more others.
    keys = list(meets)
    for a in range(len(keys)):
        for b in range(a + 1, len(keys)):
            shared = {m[0] for m in meets[keys[a]]} & {m[0] for m in meets[keys[b]]}
            if len(shared) >= 2:
                return None, True
    for i, hits in meets.items():
        if len(hits) != 1:
            continue
        j, t, w, _angle = hits[0]
        if len(meets.get(j, [])) == 1 and 0.28 <= t <= 0.72 and 0.28 <= w <= 0.72:
            return pool[i], False
    return None, False


def _bracelets(surface: HandSurface, lines: list[Line]) -> int | None:
    if _coverage(surface, -0.16, 0.16, -0.17, -0.02) < 0.60:
        return None
    heights: list[float] = []
    for line in sorted(lines, key=lambda item: -item.length):
        middle = line.path.mean(axis=0)
        if line.tilt_deg > 28 or line.length < 0.16 or not -0.24 <= middle[1] <= 0.06:
            continue
        if abs(middle[0]) > 0.24:
            continue
        if all(abs(middle[1] - other) > 0.032 for other in heights):
            heights.append(float(middle[1]))
    return min(len(heights), 4)


def read_travel_signs(
    image_rgb: np.ndarray, landmarks_px: list[tuple[float, float]]
) -> TravelSigns:
    out = TravelSigns(signs=dict.fromkeys(SIGN_IDS))
    surface = build_surface(image_rgb, landmarks_px)
    if surface is None:
        return out
    out.readable = True
    pieces = drop_outline(surface, follow_lines(surface, min_length=0.045))
    joined = link_lines([p for p in pieces if p.length >= 0.07])
    life = follow_life_line(surface)

    def draw(kind: str, path: np.ndarray) -> None:
        pixels = np.column_stack([_OX + path[:, 0] * _UNIT, _OY - path[:, 1] * _UNIT])
        step = max(1, len(pixels) // 40)
        thin = np.vstack([pixels[::step], pixels[-1:]])
        out.drawings.append({"kind": kind, "path": surface.to_image(thin).round(1).tolist()})

    lower_palm = _coverage(surface, -0.12, 0.22, 0.03, 0.40) >= 0.80
    moon_seen = _coverage(surface, 0.10, 0.34, 0.08, 0.45) >= 0.80
    mercury_seen = _coverage(surface, 0.26, 0.44, 0.60, 0.80) >= 0.80
    moon_zone = (0.08, 0.62, 0.03, 0.50)

    # --- fate line first: other signs are judged against it --------------------
    fate: Line | None = None
    for line in joined:
        if line.tilt_deg < 58 or line.high[1] - line.low[1] < 0.35 or line.high[1] < 0.55:
            continue
        if not -0.14 <= line.high[0] <= 0.18:
            continue
        if life.found and float(np.median(np.abs(_nearest(life.path, line.path)[0]))) < 0.035:
            continue
        if fate is None or line.length > fate.length:
            fate = line
    if lower_palm and moon_seen:
        from_moon = fate is not None and fate.low[0] >= 0.13 and fate.low[1] <= 0.32
        out.signs["fate_from_moon"] = from_moon
        if from_moon and fate is not None:
            draw("fate_from_moon", fate.path)

    # --- life line --------------------------------------------------------------
    if life.found and lower_palm:
        end = life.end
        out.life_end = [round(float(end[0]), 3), round(float(end[1]), 3)]
        draw("life_line", life.path[life.clear])
        reach = float(life.path[life.clear][:, 0].max())
        out.signs["life_ends_moon"] = bool(end[0] >= 0.10 and end[1] <= 0.25)
        out.signs["life_returns_home"] = bool(
            reach >= 0.10 and end[0] <= reach - 0.10 and end[1] <= 0.25
        )
        fork = _fork(life, [x for x in joined if x is not fate])
        out.signs["life_moon_fork"] = fork is not None
        if fork is not None:
            draw("life_moon_fork", fork.path)

        twin = None
        for line in joined:
            if line.length < 0.32 or line is fate:
                continue
            signed, _index = _nearest(life.path, line.path)
            beside = (np.abs(signed) > 0.03) & (np.abs(signed) < 0.10)
            if beside.mean() > 0.85 and abs(float(np.sign(signed).mean())) > 0.9:
                twin = line
                break
        out.signs["double_life_line"] = twin is not None
        if twin is not None:
            draw("double_life_line", twin.path)

        out.signs["life_break_fate_cover"] = _break_covered(life, fate)

    # --- Moon mount and its edge -------------------------------------------------
    edge = _outer_edge(surface)
    edge_seen = len(edge) >= 0.60 * 0.48 * _UNIT
    if edge_seen and moon_seen:
        for line in _travel_lines(joined, edge):
            rise = float(line.inner[1] - line.outer[1])
            slope = float(np.degrees(np.arctan2(rise, max(line.outer[0] - line.inner[0], 1e-6))))
            height = float(line.outer[1])
            crossed = any(
                other is not line
                and (hit := _crossing(line, other)) is not None
                and 0.2 <= hit[0] <= 0.8
                and 0.2 <= hit[1] <= 0.8
                and hit[2] >= 50
                and other.length <= 0.20
                for other in pieces
            )
            out.travel_lines.append(
                {
                    "length": round(line.length, 3),
                    "height": round(height, 3),
                    "direction": "rising" if slope > 8 else "falling" if slope < -8 else "level",
                    "period": "early" if height > 0.36 else "middle" if height > 0.20 else "later",
                    "crossed": crossed,
                }
            )
            draw("travel_line", line.path)
        out.signs["travel_lines"] = bool(out.travel_lines)
    if moon_seen:
        cross, grille = _cross_and_grille(link_lines(pieces, gap=0.05, turn_deg=16), moon_zone)
        out.signs["moon_cross"] = cross is not None
        out.signs["moon_grille"] = grille
        if cross is not None:
            draw("moon_cross", cross.path)

    # --- Chandra Rekha: from the Moon mount or wrist up to the Mercury mount ------
    chandra: Line | None = None
    if moon_seen and mercury_seen:
        for line in joined:
            if line.high[1] - line.low[1] < 0.35 or line.tilt_deg < 50:
                continue
            if (
                line.low[0] >= 0.14
                and line.low[1] <= 0.28
                and line.high[0] >= 0.22
                and line.high[1] >= 0.52
            ):
                chandra = line
                break
        out.signs["chandra_rekha"] = chandra is not None
        out.signs["chandra_triangle"] = False
        if chandra is not None:
            draw("chandra_rekha", chandra.path)
            for corners in _triangles(surface, pieces, (0.05, 0.62, 0.03, 0.80)):
                gap = np.abs(_nearest(chandra.path, corners)[0]).min()
                if gap < 0.03:
                    out.signs["chandra_triangle"] = True
                    draw("chandra_triangle", np.vstack([corners, corners[:1]]))
                    break
    if mercury_seen:
        figures = _triangles(surface, pieces, (0.24, 0.50, 0.58, 0.82))
        out.signs["mercury_triangle"] = bool(figures)
        if figures:
            draw("mercury_triangle", np.vstack([figures[0], figures[0][:1]]))

    # --- wrist --------------------------------------------------------------------
    out.bracelet_count = _bracelets(surface, joined)
    if out.bracelet_count is not None and moon_seen:
        rising = next(
            (
                x
                for x in joined
                if x.low[1] <= 0.03
                and x.high[1] >= 0.12
                and x.high[0] >= 0.10
                and x.low[0] >= 0.0
                and x.tilt_deg >= 40
                and 0.12 <= x.length <= 0.60
                and x is not chandra
            ),
            None,
        )
        out.signs["bracelet_to_moon"] = rising is not None
        if rising is not None:
            draw("bracelet_to_moon", rising.path)
    return out


def _break_covered(life: LifeLine, fate: Line | None) -> bool:
    """A real gap in the life line with the fate line running alongside it."""
    if fate is None:
        return False
    run_start = None
    clear = np.append(life.clear, True)
    for i, good in enumerate(clear):
        if not good and run_start is None:
            run_start = i
        elif good and run_start is not None:
            gap = life.path[run_start:i]
            run_start_index, run_start = run_start, None
            if run_start_index < 12 or i > len(life.clear) - 12:
                continue
            if float(np.linalg.norm(gap[-1] - gap[0])) < 0.08:
                continue
            distance = np.abs(_nearest(fate.path, gap)[0])
            if float(distance.max()) < 0.14:
                return True
    return False
