"""Accuracy regressions found in the Dec 2026 face-reading audit.

* Measurements were taken in MediaPipe's normalised coordinates, where x is
  divided by the image width and y by its height. Every ratio mixing the two
  was stretched by the photo's aspect ratio: the same face measured 0.51 wide
  in a landscape webcam frame and 1.38 in a portrait phone photo.
* The upper "court" was measured to landmark 10, which sits mid-forehead, so
  almost every face came out lower-zone dominant.
* Images were decoded at any size.
"""

from __future__ import annotations

import dataclasses
import io
from pathlib import Path

import cv2
import numpy as np
import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "face_portrait.png"


@pytest.fixture(scope="module")
def face_bgr():
    pytest.importorskip("mediapipe")
    img = cv2.imread(str(FIXTURE))
    return cv2.resize(img, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)


@pytest.fixture(scope="module")
def cfg():
    from app.services.face_cv.config import DEFAULT_CONFIG

    # the fixture is an upscaled 192 px image, soft by nature
    return dataclasses.replace(DEFAULT_CONFIG, min_sharpness_acceptable=1.0)


def _scan(img_bgr, cfg, **kw):
    from app.services.face_cv.pipeline import execute_scan_pipeline

    raw = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes()
    return execute_scan_pipeline(raw, cfg, **kw)


def test_measurements_do_not_depend_on_photo_shape(face_bgr, cfg):
    square = _scan(face_bgr, cfg).measurements
    wide = _scan(cv2.copyMakeBorder(face_bgr, 0, 0, 250, 250, cv2.BORDER_REPLICATE), cfg).measurements
    tall = _scan(cv2.copyMakeBorder(face_bgr, 250, 250, 0, 0, cv2.BORDER_REPLICATE), cfg).measurements
    for key in ("wh_ratio", "lip_thick", "eye_open", "brow_thick"):
        for other in (wide, tall):
            assert other[key] == pytest.approx(square[key], rel=0.08), key


def test_tri_zone_uses_the_hairline(face_bgr, cfg):
    tz = _scan(face_bgr, cfg).tri_zone_analysis
    assert tz["upper_zone_source"] == "hairline"
    # a normal adult face is close to thirds; landmark 10 gave ~19 %
    assert 27 <= tz["upper_pct"] <= 40
    assert abs(tz["upper_pct"] + tz["middle_pct"] + tz["lower_pct"] - 100) < 0.2


def test_hairline_falls_back_when_it_cannot_be_seen(face_bgr):
    from app.services.face_cv.detector import get_landmarker
    from app.services.face_cv.measurements import estimate_hairline

    img = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)
    pts = get_landmarker().detect(img).landmarks_px
    covered = img.copy()
    covered[: int(pts[10][1]) + 2] = 0  # black band down to landmark 10
    _, source = estimate_hairline(covered, pts)
    assert source == "estimated"


def test_smiling_face_is_not_read_as_long(face_bgr, cfg):
    # the fixture is a broad open-mouth smile; uncorrected it measured 0.86
    m = _scan(face_bgr, cfg).measurements
    assert m["wh_ratio"] > 0.9


def test_open_mouth_is_flagged(face_bgr, cfg):
    warnings = _scan(face_bgr, cfg).warnings
    assert any("Mouth open" in w for w in warnings)


def test_timeline_opens_on_the_persons_age(face_bgr, cfg):
    r = _scan(face_bgr, cfg, gender="female", age=41)
    assert r.timeline_100_summary["age"] == 41
    assert r.timeline_100_summary["age_known"] is True


def test_every_face_gets_its_own_elements_and_doshas(face_bgr, cfg):
    r = _scan(face_bgr, cfg)
    assert r.ayurvedic_prakriti["ojas_score"] is None
    scores = r.pancha_mahabhuta["scores"]
    assert len(set(scores.values())) > 2  # not the old 0/35/100 steps


# ------------------------------------------------------------ image guards


def test_huge_image_is_refused_before_decoding():
    from PIL import Image

    from app.services.face_cv.quality import decode_and_correct_orientation

    buf = io.BytesIO()
    Image.new("L", (9000, 6000)).save(buf, format="PNG")  # 54 MP, tiny file
    with pytest.raises(ValueError, match="too large"):
        decode_and_correct_orientation(buf.getvalue())


def test_large_image_is_scaled_down():
    from app.services.face_cv.quality import decode_and_correct_orientation

    img = np.zeros((3000, 6000, 3), np.uint8)
    raw = cv2.imencode(".jpg", img)[1].tobytes()
    out = decode_and_correct_orientation(raw, max_dimension=4096)
    assert max(out.shape[:2]) <= 4096
    assert out.shape[1] / out.shape[0] == pytest.approx(2.0, rel=0.01)


def test_unreadable_file_gets_a_plain_message():
    from app.services.face_cv.quality import decode_and_correct_orientation

    with pytest.raises(ValueError, match="JPG or PNG"):
        decode_and_correct_orientation(b"not an image at all")


# -------------------------------------------------------------- API helpers


def test_age_from_birth_details():
    from datetime import date

    from app.api.v1.face_reading import _age_from_birth_details

    born = date(date.today().year - 30, 1, 1)
    assert _age_from_birth_details({"dob": born.isoformat()}) == 30
    assert _age_from_birth_details({"day": 1, "month": 1, "year": born.year}) == 30
    assert _age_from_birth_details({"dob": "garbage"}) is None
    assert _age_from_birth_details(None) is None


def test_oversized_upload_is_refused_from_its_header():
    from app.api.v1.face_reading import MAX_SCAN_BODY_BYTES, _reject_oversized_body
    from app.core.exceptions import BadRequestError

    class Req:
        def __init__(self, n):
            self.headers = {"content-length": str(n)}

    _reject_oversized_body(Req(1024))
    with pytest.raises(BadRequestError):
        _reject_oversized_body(Req(MAX_SCAN_BODY_BYTES + 1))
