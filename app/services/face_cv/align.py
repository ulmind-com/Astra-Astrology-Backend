"""One standard view of a face, so two photos of a person read the same.

The landmark model moves by a pixel or two when a photo is a little tilted,
darker or smaller, and colour checks move with the light. Here the face is
levelled, brought to one size and one brightness, and measured from several
slightly different views; the middle value of each point is kept.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import cv2
import numpy as np

from app.services.face_cv.config import FaceScanConfig
from app.services.face_cv.landmarks import LandmarkIndex as P
from app.services.face_cv.quality import HeadPose, estimate_head_pose

FACE_WIDTH = 560
SKIN_LIGHT = 165.0
# (tilt in degrees, size) of the extra views.
VIEWS = ((0.0, 1.0), (-5.0, 1.0), (5.0, 1.0), (-2.5, 0.85), (2.5, 0.85), (-1.5, 1.12), (1.5, 1.12))
_SKIN = (151, 108, 337, 50, 280, 205, 425, 6)

Points = list[tuple[float, float, float]]


@dataclass(frozen=True, slots=True)
class StandardFace:
    image: np.ndarray  # levelled, sized and lit the same for everyone
    plain: np.ndarray  # the same view in the photo's own light
    landmarks: Points
    back: np.ndarray  # 2x3: from this view to the original photo

    def to_photo(self, x: float, y: float) -> tuple[float, float]:
        px, py = self.back @ np.array([x, y, 1.0])
        return float(px), float(py)


def _move(points: np.ndarray, m: np.ndarray) -> np.ndarray:
    scale = math.sqrt(abs(float(np.linalg.det(m[:, :2]))))
    return np.column_stack([points[:, :2] @ m[:, :2].T + m[:, 2], points[:, 2] * scale])


def _inside(back: np.ndarray, shape: tuple[int, ...], x: float, y: float) -> bool:
    px, py = back @ np.array([x, y, 1.0])
    return bool(0 <= px < shape[1] and 0 <= py < shape[0])


def _reach(ok: Callable[[int], bool], limit: int) -> int:
    """How far one can go before leaving the photo."""
    for step in range(0, limit, 4):
        if not ok(step):
            return max(0, step - 4)
    return limit


def _level(img: np.ndarray, p: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    right, left = (p[33] + p[133])[:2] / 2, (p[263] + p[362])[:2] / 2
    angle = math.degrees(math.atan2(left[1] - right[1], left[0] - right[0]))
    size = FACE_WIDTH / max(1.0, float(np.linalg.norm(p[P.CHEEK_LEFT][:2] - p[P.CHEEK_RIGHT][:2])))
    centre = (p[P.CHEEK_LEFT][:2] + p[P.CHEEK_RIGHT][:2]) / 2
    m = cv2.getRotationMatrix2D((float(centre[0]), float(centre[1])), angle, size)
    q, back = _move(p, m), cv2.invertAffineTransform(m)
    cx = float(q[P.NOSE_BRIDGE_TOP][0])
    x0, y0 = q[:, :2].min(0)
    x1, y1 = q[:, :2].max(0)
    # Only as far as the photo goes: a filled-in edge would look like hair.
    half = 0.13 * FACE_WIDTH
    up = _reach(lambda s: all(_inside(back, img.shape, cx + d, y0 - s) for d in (-half, half)), int(0.62 * FACE_WIDTH))
    down = _reach(lambda s: _inside(back, img.shape, cx, y1 + s), int(0.25 * FACE_WIDTH))
    side0 = _reach(lambda s: _inside(back, img.shape, x0 - s, (y0 + y1) / 2), int(0.25 * FACE_WIDTH))
    side1 = _reach(lambda s: _inside(back, img.shape, x1 + s, (y0 + y1) / 2), int(0.25 * FACE_WIDTH))
    left_x, top_y = float(math.floor(x0 - side0)), float(math.floor(y0 - up))
    m[:, 2] -= (left_x, top_y)
    size_px = (int(math.ceil(x1 + side1 - left_x)), int(math.ceil(y1 + down - top_y)))
    source, warp = img, m
    if size < 0.9:  # shrink properly first, or fine texture turns into specks
        source = cv2.resize(img, None, fx=size, fy=size, interpolation=cv2.INTER_AREA)
        sx, sy = source.shape[1] / img.shape[1], source.shape[0] / img.shape[0]
        warp = m @ np.array([[1 / sx, 0, 0], [0, 1 / sy, 0], [0, 0, 1]])
    view = cv2.warpAffine(source, warp, size_px, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return view, m, _move(p, m)


def _light(view: np.ndarray, p: np.ndarray) -> np.ndarray:
    """The same skin brightness for every photo; the colour is not touched."""
    lab_l = cv2.cvtColor(view, cv2.COLOR_RGB2LAB)[:, :, 0]
    h, w = lab_l.shape
    r = int(0.02 * FACE_WIDTH)
    seen = [
        float(np.median(lab_l[max(0, y - r) : y + r + 1, max(0, x - r) : x + r + 1]))
        for x, y in p[list(_SKIN), :2].astype(int)
        if 0 <= x < w and 0 <= y < h
    ]
    now = float(np.median(seen)) if seen else SKIN_LIGHT
    # L is close to a cube root of light, and sRGB close to a square root.
    gain = min(2.2, max(0.6, (SKIN_LIGHT / max(20.0, now)) ** 1.1))
    return np.clip(view.astype(np.float32) * gain, 0, 255).astype(np.uint8)


def standard_face(
    img: np.ndarray, landmarks: Points, find: Callable[[np.ndarray], Points | None]
) -> StandardFace:
    """Level, size and light the face, then settle its landmarks over VIEWS."""
    view, m, p = _level(img, np.asarray(landmarks, dtype=np.float64))
    lit = _light(view, p)
    h, w = lit.shape[:2]
    centre = (float(p[P.NOSE_BRIDGE_TOP][0]), float(p[P.NOSE_BRIDGE_TOP][1]))
    seen = []
    for angle, size in VIEWS:
        turn = cv2.getRotationMatrix2D(centre, angle, size)
        shown = lit if angle == 0 and size == 1 else cv2.warpAffine(lit, turn, (w, h), borderMode=cv2.BORDER_REPLICATE)
        points = find(shown)
        if points is not None and len(points) == len(p):
            seen.append(_move(np.asarray(points, dtype=np.float64), cv2.invertAffineTransform(turn)))
    if len(seen) >= 3:
        p = np.median(np.asarray(seen), axis=0)
    return StandardFace(
        image=lit,
        plain=view,
        landmarks=[(float(a), float(b), float(c)) for a, b, c in p],
        back=cv2.invertAffineTransform(m),
    )


def standard_pose(landmarks: Points, config: FaceScanConfig) -> HeadPose:
    """Head pose with one camera for everyone.

    The pose formula takes the focal length and centre from the image size, so
    cropping a photo changed the angles. Here every face sits as it does in the
    median calibration portrait: half as wide as the photo, a little above its
    middle. That also keeps the scale the rules and norms were set on.
    """
    side = 2 * FACE_WIDTH
    cx, cy, _ = landmarks[P.NOSE_BRIDGE_TOP]
    top = side / 2 - 0.25 * FACE_WIDTH
    placed = [(x - cx + side / 2, y - cy + top, z) for x, y, z in landmarks]
    return estimate_head_pose(placed, side, side, config)
