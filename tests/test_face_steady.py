"""The same face must read the same in another photo; a smooth forehead has no lines."""

import cv2
import numpy as np

from app.services.face_cv.align import FACE_WIDTH, standard_face, standard_pose
from app.services.face_cv.config import DEFAULT_CONFIG
from app.services.face_cv.face_details import _planet_note
from app.services.face_cv.forehead_analyzer import analyze_forehead_lines
from app.services.face_cv.moles import _in_a_fold
from app.services.face_cv.quality import CANONICAL_3D_FACE_MODEL, HEAD_POSE_LANDMARK_INDICES

SKIN = (205, 160, 135)
FACE = {
    10: (300, 170), 9: (300, 290), 8: (300, 300), 168: (300, 320), 152: (300, 640),
    234: (110, 380), 454: (490, 380), 33: (180, 335), 133: (255, 335), 362: (345, 335), 263: (420, 335),
    54: (150, 240), 70: (165, 300), 63: (190, 285), 105: (220, 280), 66: (250, 285), 107: (270, 295),
    336: (330, 295), 296: (350, 285), 334: (380, 280), 293: (410, 285), 300: (435, 300), 284: (450, 240),
    50: (190, 430), 280: (410, 430), 205: (210, 460), 425: (390, 460),
    151: (300, 230), 108: (260, 230), 337: (340, 230), 6: (300, 340),
}


def _points() -> list[tuple[float, float, float]]:
    points = [(300.0, 400.0, 0.0)] * 478
    for i, (x, y) in FACE.items():
        points[i] = (float(x), float(y), 0.0)
    return points


def _photo(creases: tuple[int, ...] = ()) -> np.ndarray:
    rng = np.random.default_rng(3)
    img = np.full((800, 600, 3), SKIN, np.float32) + rng.normal(0, 2.0, (800, 600, 1)).astype(np.float32)
    for y in creases:
        cv2.line(img, (215, y), (385, y + 2), (150, 108, 88), 3)
    return cv2.GaussianBlur(np.clip(img, 0, 255).astype(np.uint8), (0, 0), 1.0)


def test_smooth_forehead_has_no_lines() -> None:
    result = analyze_forehead_lines(_photo(), _points())
    assert result.lines_count == 0 and result.area_type == "smooth"


def test_real_creases_are_counted_in_dim_and_bright_photos() -> None:
    photo = _photo((180, 215, 250))
    for light in (0.7, 1.0, 1.15):
        shown = np.clip(photo.astype(np.float32) * light, 0, 255).astype(np.uint8)
        result = analyze_forehead_lines(shown, _points())
        assert result.lines_count == 3, light
        assert [x.y_center for x in result.lines] == sorted(x.y_center for x in result.lines)
        assert len({x.planet for x in result.lines}) == 3


def test_standard_view_is_level_and_one_size_whatever_the_photo() -> None:
    base = np.asarray(_points())
    for angle, size in ((0, 1.0), (12, 0.6), (-9, 1.7)):
        m = cv2.getRotationMatrix2D((300, 400), angle, size)
        moved = np.column_stack([base[:, :2] @ m[:, :2].T + m[:, 2], base[:, 2] * size])
        photo = cv2.warpAffine(_photo(), m, (600, 800), borderValue=SKIN)
        std = standard_face(photo, [tuple(q) for q in moved], lambda _view: None)
        p = np.asarray(std.landmarks)
        assert abs(np.linalg.norm(p[454][:2] - p[234][:2]) - FACE_WIDTH) < 2
        assert abs(p[33][1] - p[263][1]) < 1
        # and a point in it leads back to the same place on the photo
        assert np.allclose(std.to_photo(p[4][0], p[4][1]), moved[4][:2], atol=0.5)


def test_every_photo_is_lit_the_same() -> None:
    levels = []
    for light in (0.55, 1.0, 1.2):
        shown = np.clip(_photo().astype(np.float32) * light, 0, 255).astype(np.uint8)
        std = standard_face(shown, _points(), lambda _view: None)
        levels.append(float(np.median(cv2.cvtColor(std.image, cv2.COLOR_RGB2LAB)[:, :, 0])))
    assert max(levels) - min(levels) < 8, levels


def test_head_angle_does_not_depend_on_the_crop() -> None:
    points = _points()
    for i, (x, y, z) in zip(HEAD_POSE_LANDMARK_INDICES, CANONICAL_3D_FACE_MODEL, strict=True):
        points[i] = (300 + x, 320 - y, z)
    shifted = [(x + 700, y + 90, z) for x, y, z in points]
    one, two = standard_pose(points, DEFAULT_CONFIG), standard_pose(shifted, DEFAULT_CONFIG)
    assert abs(one.yaw_deg - two.yaw_deg) < 0.1 and abs(one.pitch_deg - two.pitch_deg) < 0.1


def test_near_equal_planets_are_both_named() -> None:
    close = _planet_note([{"id": "moon", "percent": 71}, {"id": "venus", "percent": 68}])
    clear = _planet_note([{"id": "moon", "percent": 91}, {"id": "venus", "percent": 60}])
    assert all(a != b and a.endswith(b) for a, b in zip(close, clear, strict=True))


def test_spots_in_folds_wait_for_the_user() -> None:
    points = _points()
    points[61] = (240.0, 520.0, 0.0)
    p = np.asarray(points)[:, :2]
    assert _in_a_fold(245, 525, p, 380.0)  # the mouth's corner
    assert not _in_a_fold(215, 470, p, 380.0)  # open cheek
