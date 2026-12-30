"""Extra things a front-facing photo really shows, for the course rules.

`measurements.py` keeps the 23 classical ratios. This adds what the client's
face-reading course asks for and a photo can answer: where the brows sit, how
dense they are in each third, the philtrum, upper against lower lip, the mouth
against the pupils, the two halves of the face, the cheek lines, and how even
the skin looks in each region.

Anything that cannot be judged in this photo is left out of the result, never
filled with a typical value.
"""

from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

# Paired landmarks are (subject's right, subject's left).
_BROW_UPPER = ((107, 66, 105, 63, 70), (336, 296, 334, 293, 300))
_BROW_LOWER = ((55, 65, 52, 53, 46), (285, 295, 282, 283, 276))
_FOLD = ((203, 206, 216), (423, 426, 436))

# Skin patches, by landmark. Paired places are averaged, so a light from one
# side does not make one region look dull.
REGIONS: dict[str, tuple[int, ...]] = {
    "forehead_top": (10, 109, 338),
    "forehead_mid": (151, 108, 337),
    "forehead_low": (9, 107, 336),
    "glabella": (9, 8),
    "above_brows": (104, 333, 69, 299),
    "below_brows": (223, 443),
    "temples": (156, 383),
    "under_eyes": (230, 450),
    "nose_bridge": (6, 197),
    "nose_tip": (4, 5),
    "nose_wings": (102, 331),
    "cheeks": (50, 280, 205, 425),
    "lower_cheeks": (207, 427),
    "upper_lip": (164, 165, 391),
    "chin": (199, 200),
}

# Where a beard or moustache hides the skin.
_BEARD_REGIONS = {"upper_lip", "chin", "lower_cheeks"}


def _d(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(a - b))


def _axes(p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The face's own up and (subject's right → left) directions in the image."""
    up = p[10] - p[152]
    up = up / max(1e-6, float(np.linalg.norm(up)))
    return up, np.array([-up[1], up[0]])


def _brow_density(lab: np.ndarray, p: np.ndarray, up: np.ndarray, side: int) -> list[float] | None:
    """How much darker each brow third is than the skin above it (0–1)."""
    upper = p[list(_BROW_UPPER[side])]
    lower = p[list(_BROW_LOWER[side])]
    thick = float(np.mean(np.linalg.norm(upper - lower, axis=1)))
    if thick < 3:
        return None
    out: list[float] = []
    h, w = lab.shape[:2]
    for i, j in ((0, 1), (1, 3), (3, 4)):
        hair, skin = [], []
        for t in np.linspace(0, 1, 12):
            u = upper[i] * (1 - t) + upper[j] * t
            lo = lower[i] * (1 - t) + lower[j] * t
            for s in np.linspace(0.2, 0.8, 5):
                q = u * (1 - s) + lo * s
                hair.append(q)
            for s in (0.7, 1.0, 1.3):
                skin.append(u + up * thick * s)

        def light(points: list[np.ndarray]) -> float | None:
            a = np.asarray(points)
            ok = (a[:, 0] >= 0) & (a[:, 0] < w) & (a[:, 1] >= 0) & (a[:, 1] < h)
            if ok.sum() < len(a) * 0.7:
                return None
            return float(np.median(lab[a[ok, 1].astype(int), a[ok, 0].astype(int), 0]))

        a, b = light(hair), light(skin)
        if a is None or b is None or b < 20:
            return None
        out.append(max(0.0, min(1.0, (b - a) / b)))
    return out


def _cheek_line(gray: np.ndarray, p: np.ndarray, side: int, face_w: float) -> float | None:
    """Depth of the fold from nose to mouth corner: 0 is smooth skin."""
    a, b, c = (p[i] for i in _FOLD[side])
    h, w = gray.shape[:2]
    reach = 0.045 * face_w
    if reach < 5:
        return None
    depths: list[float] = []
    for q0, q1 in ((a, b), (b, c)):
        along = q1 - q0
        n = np.array([-along[1], along[0]]) / max(1e-6, float(np.linalg.norm(along)))
        for t in np.linspace(0.1, 0.9, 8):
            centre = q0 + along * t
            offs = np.linspace(-reach, reach, 25)
            pts = centre + n * offs[:, None]
            if (pts < 0).any() or (pts[:, 0] >= w).any() or (pts[:, 1] >= h).any():
                continue
            prof = gray[pts[:, 1].astype(int), pts[:, 0].astype(int)].astype(np.float32)
            prof = np.convolve(prof, np.ones(3) / 3, mode="valid")
            # a fold is a valley: darker than the skin on BOTH sides of it
            k = int(np.argmin(prof[4:-4])) + 4
            base = min(float(prof[:k].max()), float(prof[k + 1 :].max()))
            depths.append(max(0.0, base - float(prof[k])) / max(30.0, base))
    return float(np.median(depths)) if len(depths) >= 8 else None


def _regions(lab: np.ndarray, p: np.ndarray, face_w: float) -> dict[str, dict[str, float]]:
    h, w = lab.shape[:2]
    r = max(2, int(0.022 * face_w))
    raw: dict[str, tuple[float, float, float]] = {}
    for name, idx in REGIONS.items():
        vals = []
        for i in idx:
            x, y = int(p[i][0]), int(p[i][1])
            patch = lab[max(0, y - r) : min(h, y + r + 1), max(0, x - r) : min(w, x + r + 1)]
            if patch.size:
                flat = patch.reshape(-1, 3)
                vals.append((*np.median(flat, axis=0)[:2], float(flat[:, 0].std())))
        if vals:
            raw[name] = tuple(float(v) for v in np.mean(np.asarray(vals), axis=0))  # type: ignore[assignment]
    base = [raw[k] for k in ("forehead_mid", "above_brows", "cheeks", "nose_bridge") if k in raw]
    if len(base) < 3:
        return {}
    ref_l = float(np.median([b[0] for b in base]))
    ref_a = float(np.median([b[1] for b in base]))
    return {
        k: {"dl": round(v[0] - ref_l, 1), "da": round(v[1] - ref_a, 1), "sd": round(v[2], 1)}
        for k, v in raw.items()
    }


def measure_course(
    img_rgb: np.ndarray,
    landmarks_px: list[tuple[float, float, float]],
    canonical: list[tuple[float, float, float]] | None = None,
) -> dict[str, Any]:
    """Everything above, as plain numbers. Never raises for an odd photo."""
    if landmarks_px is None or len(landmarks_px) < 478:
        return {}
    p = np.asarray(landmarks_px, dtype=np.float64)[:, :2]
    c = np.asarray(canonical if canonical is not None else landmarks_px, dtype=np.float64)
    face_w = _d(c[234], c[454])
    mouth_gap = _d(c[13], c[14])
    face_h = max(_d(c[10], c[152]) * 0.75, _d(c[10], c[152]) - mouth_gap)
    if face_w < 40 or face_h < 40:
        return {}
    up, across = _axes(p)
    eye_w = (_d(c[33], c[133]) + _d(c[263], c[362])) / 2
    mouth_w = _d(c[61], c[291])
    upper_lip, lower_lip = _d(c[0], c[13]), _d(c[14], c[17])
    out: dict[str, Any] = {}

    def put(key: str, value: float) -> None:
        if math.isfinite(value):
            out[key] = round(float(value), 4)

    put("brow_set", (_d(c[52], c[468]) + _d(c[282], c[473])) / 2 / eye_w)
    rise = []
    for s in (0, 1):
        inner = (p[_BROW_UPPER[s][0]] + p[_BROW_LOWER[s][0]]) / 2
        outer = (p[_BROW_UPPER[s][4]] + p[_BROW_LOWER[s][4]]) / 2
        rise.append(float(np.dot(outer - inner, up)) / max(1e-6, _d(outer, inner)))
    put("brow_rise", sum(rise) / 2)

    put("nose_set", _d(c[2], c[152]) / face_h if mouth_gap < 0.03 * face_h else float("nan"))
    put("nose_size", (_d(c[168], c[2]) / face_h) * (_d(c[49], c[279]) / face_w))
    mid = (c[234] + c[454]) / 2
    put("nose_lean", (c[4][0] - mid[0]) / face_w)

    philtrum = _d(c[2], c[0])
    put("philtrum_len", philtrum / face_h)
    top_w, low_w = _d(c[97], c[326]), _d(c[37], c[267])
    put("philtrum_w", low_w / mouth_w)
    put("philtrum_flare", low_w / max(1e-6, top_w))
    bow = float(np.dot((p[37] + p[267]) / 2 - p[0], up))
    put("lip_bow", bow / max(1e-6, _d(p[61], p[291])))

    put("mouth_pupil", mouth_w / max(1e-6, _d(c[468], c[473])))
    if lower_lip > 1:
        put("lip_ratio", upper_lip / lower_lip)
    put("mouth_open", mouth_gap / max(1e-6, mouth_w))
    put("smile", float(np.dot((p[61] + p[291]) / 2 - p[13], up)) / max(1e-6, _d(p[61], p[291])))

    # Two halves of the face around the nose bridge → chin line.
    axis_mid = (c[168][:2] + c[152][:2] + c[10][:2]) / 3
    right = float(np.mean([abs(np.dot(c[i][:2] - axis_mid, across)) for i in (234, 172, 103)]))
    left = float(np.mean([abs(np.dot(c[i][:2] - axis_mid, across)) for i in (454, 397, 332)]))
    if right + left > 1:
        put("side_balance", (right - left) / ((right + left) / 2))

    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    dens = [_brow_density(lab, p, up, s) for s in (0, 1)]
    both = [x for x in dens if x]
    if len(both) == 2:
        thirds = np.mean(np.asarray(both), axis=0)
        put("brow_density", float(thirds.mean()))
        for name, v in zip(("plan", "manage", "act"), thirds):
            put(f"brow_{name}", float(v))
    if out.get("mouth_open", 1) < 0.08:
        gray = cv2.GaussianBlur(cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY), (3, 3), 0)
        folds = [_cheek_line(gray, p, s, _d(p[234], p[454])) for s in (0, 1)]
        if None not in folds:
            put("cheek_line_right", folds[0])
            put("cheek_line_left", folds[1])
    out["regions"] = _regions(lab, p, _d(p[234], p[454]))
    return out


def beard_hides(region: str, tone: dict[str, float]) -> bool:
    """Facial hair makes a patch far darker or rougher than any skin tone."""
    return region in _BEARD_REGIONS and (tone["dl"] < -18 or tone["sd"] > 14)
