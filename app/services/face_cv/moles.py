"""Mole (til) detection on a face photo.

What it does, in order:

1. **Skin mask.** The face oval from the MediaPipe mesh, minus the eyes,
   eyebrows, lips and nostrils (each widened by a margin), eroded away from
   the face edge. The old detector searched fixed circles that contained the
   nostrils and the line between the lips, so it reported a "mole" on almost
   every photo; nothing outside this mask can be reported now.
2. **Dark spots against local skin.** Each pixel is compared with the median
   of the skin around it, so lighting gradients and skin tone cancel out.
3. **Shape tests.** A spot must be mole-sized (1.2–10 mm, sized from the
   person's own face width), round and compact. Hairs, wrinkles and the edge
   of a shadow are long and thin and fail.
4. **Texture test.** Stubble, beard and eyebrow hair produce many small dark
   specks close together; a spot in such a cluster is rejected.
5. **Qualities.** Colour (black / brown / red), twins, and the dermatology
   ABCDE warning signs, which replace the reading with a "see a dermatologist"
   note.
6. **Bindi / tilak.** A red, round mark on the brow line is reported as a
   probable bindi or tilak, not read, and the user can say otherwise.
7. **Location.** The nearest of the 43 client locations (`mole_rules.py`).

Sides are the person's own: in an unmirrored photo their right is on the
image's left. Mirrored uploads are handled by the caller (`mirrored=True`).

Faces smaller than `MIN_FACE_WIDTH_PX` are not scanned: a 1.5 mm mole would be
under three pixels and indistinguishable from noise. The caller is told, and
the user can still mark moles by hand.
"""

from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from app.data.face_course_moles import ANCHORS
from app.services.face_cv import mole_rules
from app.services.face_cv.landmarks import (
    FACE_OVAL_INDICES,
    LEFT_EYE_INDICES,
    LEFT_EYEBROW_INDICES,
    RIGHT_EYE_INDICES,
    RIGHT_EYEBROW_INDICES,
)

# Average bizygomatic (cheekbone-to-cheekbone) width of an adult face, in mm.
FACE_WIDTH_MM = 140.0
MIN_FACE_WIDTH_PX = 220
MIN_MOLE_MM = 1.5
MAX_MOLE_MM = 10.0
MAX_MOLES = 12
# Measured on the validation set (5 Dec 2026): every true mole scored >= 0.59,
# every false spot (eye crease, brow furrow) <= 0.33. Between the two bars a
# spot is offered to the user as "possible", never read automatically.
LIKELY_CONFIDENCE = 0.5
# Around the mouth, chin and jaw a moustache or beard shadow can pass every
# shape test on a compressed photo, so a spot there needs more to be
# pre-selected (stress test, 5 Dec 2026: the only real-face false "likely"
# came from a moustache shadow above the lip at JPEG quality 45).
LIKELY_CONFIDENCE_HAIR_ZONE = 0.75
MIN_CONFIDENCE = 0.2

LIPS_OUTER = [
    61,
    185,
    40,
    39,
    37,
    0,
    267,
    269,
    270,
    409,
    291,
    375,
    321,
    405,
    314,
    17,
    84,
    181,
    91,
    146,
]
# Nostril openings: the band between the wings at the base of the nose,
# reaching a third of the way up toward the tip. The tip itself stays skin.
NOSTRIL_BASE = [98, 97, 2, 326, 327]
NOSE_TIP = 4
# Bindi / tilak sit on the brow line and lower forehead.
BINDI_ZONES = {"between_brows", "forehead_lower", "forehead_center", "nose_root"}
# Where beard, moustache or a fringe can fall on the face.
HAIR_ZONES = {
    "forehead_hairline",
    "forehead_upper",
    "upper_lip",
    "lip_corner",
    "lower_lip",
    "below_lip",
    "chin_center",
    "chin_right",
    "chin_left",
    "jaw",
    "cheek_lower",
    "cheek_near_ear",
}


# ----------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------


def _pts(landmarks_px: list[list[int]] | np.ndarray) -> np.ndarray:
    return np.asarray(landmarks_px, dtype=np.float64)[:, :2]


def _axes(p: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Unit vectors toward the person's left (u) and down the face (v), and face width."""
    across = p[454] - p[234]
    fw = float(np.linalg.norm(across))
    u = across / max(fw, 1e-6)
    down = p[152] - p[10]
    v = down - u * float(np.dot(down, u))
    v = v / max(float(np.linalg.norm(v)), 1e-6)
    return u, v, fw


def _anchor_point(
    p: np.ndarray, spec: tuple, u: np.ndarray, v: np.ndarray, fw: float
) -> np.ndarray:
    if spec[0] == "lerp":
        _, a, b, t = spec
        return p[a] + (p[b] - p[a]) * t
    idx, du, dv = spec
    return p[idx] + u * (du * fw) + v * (dv * fw)


def mole_anchors(landmarks_px: list[list[int]], width: int, height: int) -> list[dict[str, Any]]:
    """Every location's anchor points, normalised to the image, for tap-to-add."""
    p = _pts(landmarks_px)
    u, v, fw = _axes(p)
    out = []
    for zid, zone in mole_rules.MOLE_ZONES.items():
        for spec in zone["anchors"]:
            x, y = _anchor_point(p, spec, u, v, fw)
            out.append(
                {
                    "zone_id": zid,
                    "x_norm": round(float(x) / width, 4),
                    "y_norm": round(float(y) / height, 4),
                    "auto": zone["auto"],
                }
            )
    return out


def nearest_zone(
    x: float, y: float, landmarks_px: list[list[int]], *, auto_only: bool
) -> tuple[str, float]:
    """Nearest location to an image point, and its distance in face widths."""
    p = _pts(landmarks_px)
    u, v, fw = _axes(p)
    best, best_d = "", math.inf
    q = np.array([x, y], dtype=np.float64)
    for zid, zone in mole_rules.MOLE_ZONES.items():
        if auto_only and not zone["auto"]:
            continue
        for spec in zone["anchors"]:
            d = float(np.linalg.norm(_anchor_point(p, spec, u, v, fw) - q))
            if d < best_d:
                best, best_d = zid, d
    return best, best_d / max(fw, 1e-6)


# A mole further than this from every numbered point is not on the chart.
CHART_REACH = 0.06


def nearest_chart_point(x: float, y: float, landmarks_px: list[list[int]]) -> str | None:
    """The numbered point of the course's mole chart at this place, if any."""
    p = _pts(landmarks_px)
    u, v, fw = _axes(p)
    q = np.array([x, y], dtype=np.float64)
    best, best_d = None, CHART_REACH * fw
    for point, specs in ANCHORS.items():
        for spec in specs:
            d = float(np.linalg.norm(_anchor_point(p, spec, u, v, fw) - q))
            if d < best_d:
                best, best_d = point, d
    return best


def _poly(p: np.ndarray, idx: list[int]) -> np.ndarray:
    return np.round(p[idx]).astype(np.int32)


def skin_mask(shape: tuple[int, int], p: np.ndarray, fw: float) -> np.ndarray:
    """Face skin only: oval minus eyes, brows, lips and nostrils."""
    h, w = shape
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [_poly(p, FACE_OVAL_INDICES)], 255)
    # Away from the hairline, jaw edge and background.
    edge = max(2, int(round(fw * 0.035)))
    mask = cv2.erode(
        mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1, 2 * edge + 1))
    )

    def cut_region(polys: list[list[int]], margin: float) -> np.ndarray:
        region = np.zeros_like(mask)
        for idx in polys:
            cv2.fillPoly(region, [cv2.convexHull(_poly(p, idx))], 255)
        g = max(2, int(round(fw * margin)))
        return cv2.dilate(
            region, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1))
        )

    # Lashes and lash shadow sit just past the eye contour; brow hair and lip
    # colour spread a little further.
    cut = cut_region([RIGHT_EYE_INDICES, LEFT_EYE_INDICES], 0.018)
    cut |= cut_region([RIGHT_EYEBROW_INDICES, LEFT_EYEBROW_INDICES], 0.022)
    cut |= cut_region([LIPS_OUTER], 0.015)
    nostrils = [p[i] for i in NOSTRIL_BASE] + [
        p[i] + (p[NOSE_TIP] - p[i]) * 0.35 for i in NOSTRIL_BASE
    ]
    region = np.zeros_like(mask)
    cv2.fillPoly(region, [cv2.convexHull(np.round(np.array(nostrils)).astype(np.int32))], 255)
    g = max(2, int(round(fw * 0.012)))
    cut |= cv2.dilate(region, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1)))
    return cv2.bitwise_and(mask, cv2.bitwise_not(cut))


# ----------------------------------------------------------------------------
# Spot measurements
# ----------------------------------------------------------------------------


def _asymmetry(blob: np.ndarray) -> float:
    """1 − overlap of the blob with itself rotated 180° about its centroid."""
    ys, xs = np.nonzero(blob)
    if len(xs) < 6:
        return 0.0
    cx, cy = xs.mean(), ys.mean()
    rx = np.round(2 * cx - xs).astype(int)
    ry = np.round(2 * cy - ys).astype(int)
    h, w = blob.shape
    ok = (rx >= 0) & (rx < w) & (ry >= 0) & (ry < h)
    hit = np.zeros(len(xs), bool)
    hit[ok] = blob[ry[ok], rx[ok]] > 0
    return float(1.0 - hit.mean())


def _border_irregularity(contour: np.ndarray) -> float:
    """Perimeter over convex-hull perimeter: 1.0 for a smooth round edge."""
    per = cv2.arcLength(contour, True)
    hull = cv2.convexHull(contour)
    hper = cv2.arcLength(hull, True)
    return float(per / hper) if hper > 0 else 1.0


def _colour(mole_lab: np.ndarray, skin_lab: np.ndarray) -> str:
    """black / brown / red from Lab means (OpenCV 8-bit Lab).

    Lightness alone cannot separate them: on fair skin a brown mole is very
    dark too. What differs is colourfulness — black is close to neutral
    grey, brown keeps a warm yellow-red tint, red a strong red one.
    """
    a = float(mole_lab[1]) - 128.0
    b = float(mole_lab[2]) - 128.0
    chroma = math.hypot(a, b)
    d_a = float(mole_lab[1]) - float(skin_lab[1])
    # Red: clearly redder than the skin, and red-dominant rather than the
    # yellow-dominant hue of brown.
    if d_a > 9 and a > 1.3 * max(b, 0.0):
        return "red"
    if chroma < 10:
        return "black"
    return "brown"


def _looks_like_bindi(zone_id: str, colour: str, redness: float, d_mm: float) -> bool:
    """A bindi or tilak, not a mole — never read until the user says otherwise.

    Exactly between the brows a round mark of 2.5 mm or more is far more often
    a bindi than a mole; in dim light a red bindi loses its redness and looks
    black, so there anything not clearly brown counts. Elsewhere on the brow
    line it has to be visibly red.
    """
    if d_mm < 2.5 or zone_id not in BINDI_ZONES:
        return False
    if zone_id == "between_brows":
        return redness > 3 or colour in ("black", "red")
    return redness > 6


# ----------------------------------------------------------------------------
# Detection
# ----------------------------------------------------------------------------


def detect_moles(
    img_rgb: np.ndarray,
    landmarks_px: list[list[int]] | None,
    debug: list | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Raw detections (no reading yet) and a meta block describing the run.

    Pass a list as `debug` to collect every rejected candidate and the reason.
    """

    def reject(cx: float, cy: float, why: str) -> None:
        if debug is not None:
            debug.append((cx, cy, why))

    meta: dict[str, Any] = {
        "status": "ok",
        "rules_version": mole_rules.RULES_VERSION,
        "rules_status": mole_rules.RULES_STATUS,
    }
    if img_rgb is None or landmarks_px is None or len(landmarks_px) < 468:
        meta["status"] = "no_face"
        return [], meta

    h, w = img_rgb.shape[:2]
    p = _pts(landmarks_px)
    u, v, fw = _axes(p)
    meta["face_width_px"] = int(round(fw))
    if fw < MIN_FACE_WIDTH_PX:
        meta["status"] = "low_resolution"
        return [], meta

    px_per_mm = fw / FACE_WIDTH_MM
    min_d = max(2.5, MIN_MOLE_MM * px_per_mm)
    max_d = MAX_MOLE_MM * px_per_mm

    # Work on the face's bounding box only.
    x0, y0 = np.floor(p.min(0)).astype(int)
    x1, y1 = np.ceil(p.max(0)).astype(int)
    pad = int(fw * 0.05)
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(w, x1 + pad), min(h, y1 + pad)
    crop = np.ascontiguousarray(img_rgb[y0:y1, x0:x1])
    pc = p - np.array([x0, y0])

    mask = skin_mask(crop.shape[:2], pc, fw)
    if cv2.countNonZero(mask) < 500:
        meta["status"] = "no_skin"
        return [], meta

    lab = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB)
    L = cv2.GaussianBlur(lab[:, :, 0], (3, 3), 0)

    # Local skin level: median over a window a few moles wide.
    k = int(max_d * 2.2) | 1
    k = max(k, 9)
    background = cv2.medianBlur(L, min(k, 255))
    diff = background.astype(np.int16) - L.astype(np.int16)
    diff[mask == 0] = 0

    # Robust noise level (median absolute deviation): face shading such as the
    # nose sides and smile folds would inflate a plain standard deviation.
    skin_diff = diff[mask > 0].astype(np.float32)
    mad = float(np.median(np.abs(skin_diff - np.median(skin_diff)))) if skin_diff.size else 0.0
    noise = 1.4826 * mad
    threshold = max(12.0, 4.0 * noise)
    meta["threshold"] = round(threshold, 1)

    # Skin level of the whole face, to tell hair (beard, fringe) from skin.
    skin_L = float(np.median(L[mask > 0]))

    # Candidate centres: local maxima of the darkness map at mole scale.
    sigma = max(0.8, min_d / 3.0)
    smooth = cv2.GaussianBlur(diff.astype(np.float32), (0, 0), sigma)
    kp = int(max(3, min_d * 1.5)) | 1
    peaks_mask = (
        (smooth >= cv2.dilate(smooth, np.ones((kp, kp), np.uint8)))
        & (smooth > threshold * 0.75)
        & (mask > 0)
    )
    pys, pxs = np.nonzero(peaks_mask)
    order = np.argsort(-smooth[pys, pxs])[:300]

    # Texture map: weaker dark specks, used to spot stubble and hair.
    specks = ((diff > threshold * 0.75) & (mask > 0)).astype(np.uint8)

    found: list[dict[str, Any]] = []
    min_area = math.pi * (min_d / 2) ** 2 * 0.6
    max_area = math.pi * (max_d / 2) ** 2
    H, W = diff.shape
    win = int(max_d)
    for j in order:
        cy0, cx0 = int(pys[j]), int(pxs[j])
        peak = float(diff[cy0, cx0])
        if peak < threshold:
            continue
        # Segment the spot from its own darkest point: pixels connected to it
        # that are at least half as dark. A darker neighbour (lash shadow,
        # tilak, brow) stays a separate region instead of merging in.
        ya, yb = max(0, cy0 - win), min(H, cy0 + win + 1)
        xa, xb = max(0, cx0 - win), min(W, cx0 + win + 1)
        local = (diff[ya:yb, xa:xb] >= peak * 0.5).astype(np.uint8)
        n_l, lab_l = cv2.connectedComponents(local, connectivity=8)
        k_id = lab_l[cy0 - ya, cx0 - xa]
        if k_id == 0:
            continue
        blob = (lab_l == k_id).astype(np.uint8)
        area = int(blob.sum())
        cy_l, cx_l = np.argwhere(blob).mean(axis=0)
        cx, cy = cx_l + xa, cy_l + ya
        if area < min_area or area > max_area:
            if area >= min_area * 0.5:
                reject(cx + x0, cy + y0, f"size area={area}")
            continue
        touches_edge = (
            blob[0, :].any() or blob[-1, :].any() or blob[:, 0].any() or blob[:, -1].any()
        )
        if touches_edge:
            reject(cx + x0, cy + y0, "spreads past window")
            continue
        contours, _ = cv2.findContours(blob, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not contours:
            continue
        cnt = max(contours, key=cv2.contourArea)
        per = cv2.arcLength(cnt, True)
        circ = 4 * math.pi * area / (per * per) if per > 0 else 0.0
        (_, _), (rw, rh), _ = cv2.minAreaRect(cnt)
        elong = max(rw, rh) / max(1.0, min(rw, rh))
        d_px = 2 * math.sqrt(area / math.pi)
        small = d_px < 6
        # minAreaRect is unreliable on a few pixels; a near-perfect circle passes.
        if (elong > 2.3 and circ < 0.85) or circ < (0.45 if small else 0.6):
            reject(cx + x0, cy + y0, f"shape elong={elong:.1f} circ={circ:.2f}")
            continue

        # Must sit inside the skin mask, not on its rim.
        r = int(max(3, d_px))
        ys, xs = (
            slice(max(0, int(cy) - r), int(cy) + r + 1),
            slice(max(0, int(cx) - r), int(cx) + r + 1),
        )
        if mask[ys, xs].mean() < 255 * 0.5:
            reject(cx + x0, cy + y0, "rim")
            continue

        # Hair: around a beard or fringe spot the skin itself is much darker
        # than the face's skin. Only where hair can fall: the eye socket is
        # naturally shadowed and must not trip this.
        gx_, gy_ = cx + x0, cy + y0
        zone_here, _ = nearest_zone(gx_, gy_, landmarks_px, auto_only=True)
        if zone_here in HAIR_ZONES and float(background[int(cy), int(cx)]) < skin_L * 0.78:
            reject(gx_, gy_, "dark surroundings (hair)")
            continue

        # Stubble: many other dark specks in the neighbourhood.
        R = int(max(8, d_px * 3))
        ys2, xs2 = (
            slice(max(0, int(cy) - R), int(cy) + R + 1),
            slice(max(0, int(cx) - R), int(cx) + R + 1),
        )
        neigh = specks[ys2, xs2].copy()
        neigh_mask = mask[ys2, xs2] > 0
        own_r = int(d_px)
        cy_n, cx_n = int(cy) - ys2.start, int(cx) - xs2.start
        neigh[max(0, cy_n - own_r) : cy_n + own_r + 1, max(0, cx_n - own_r) : cx_n + own_r + 1] = 0
        density = float(neigh[neigh_mask].mean()) if neigh_mask.any() else 1.0
        if density > (0.06 if zone_here in HAIR_ZONES else 0.12):
            reject(cx + x0, cy + y0, f"texture {density:.3f}")
            continue

        blob_full = np.zeros(diff.shape, bool)
        blob_full[ya:yb, xa:xb] = blob > 0
        contrast = float(diff[blob_full].mean())
        mole_lab = lab[blob_full].mean(axis=0)
        ring = np.zeros_like(mask)
        cv2.circle(ring, (int(cx), int(cy)), int(d_px * 2), 255, -1)
        cv2.circle(ring, (int(cx), int(cy)), int(d_px), 0, -1)
        ring_sel = (ring > 0) & (mask > 0)
        skin_lab = lab[ring_sel].mean(axis=0) if ring_sel.any() else lab[mask > 0].mean(axis=0)

        d_mm = d_px / px_per_mm
        asym = _asymmetry(blob)
        border = _border_irregularity(cnt)
        colour_var = float(lab[blob_full][:, 0].std())
        warn = sum([asym > 0.3, border > 1.18, colour_var > 14.0])
        medical = (d_mm > 6.0 and warn >= 1) or warn >= 2

        gx, gy = cx + x0, cy + y0
        zone_id = zone_here
        colour = _colour(mole_lab, skin_lab)
        redness = float(mole_lab[1]) - float(skin_lab[1])
        found.append(
            {
                "zone_id": zone_id,
                "x": int(round(gx)),
                "y": int(round(gy)),
                "x_norm": round(gx / w, 4),
                "y_norm": round(gy / h, 4),
                "diameter_mm": round(d_mm, 1),
                "diameter_px": round(d_px, 1),
                "contrast": round(contrast / 255.0, 3),
                "confidence": round(min(1.0, (contrast / threshold - 1.0) * 0.5 + circ * 0.5), 2),
                "colour": colour,
                "medical_flag": bool(medical),
                "cosmetic_suspect": _looks_like_bindi(zone_id, colour, redness, d_mm),
                "abcde": {
                    "asymmetry": round(asym, 2),
                    "border": round(border, 2),
                    "colour_spread": round(colour_var, 1),
                    "diameter_mm": round(d_mm, 1),
                    "redness": round(redness, 1),
                },
            }
        )

    # Fragments of one mole: keep the strongest.
    found.sort(key=lambda m: m["confidence"], reverse=True)
    kept: list[dict[str, Any]] = []
    for m in found:
        if all(
            math.hypot(m["x"] - k_["x"], m["y"] - k_["y"])
            > max(m["diameter_px"], k_["diameter_px"])
            for k_ in kept
        ):
            kept.append(m)
    kept = kept[:MAX_MOLES]

    # Twins: two moles within 2.5 diameters of each other.
    for a in kept:
        a["twin"] = any(
            b is not a
            and math.hypot(a["x"] - b["x"], a["y"] - b["y"])
            <= 2.5 * max(a["diameter_px"], b["diameter_px"])
            for b in kept
        )
    return kept, meta


def detect_facial_moles(
    img_rgb: np.ndarray,
    landmarks_px: list[list[int]] | None,
    gender: str = "male",
) -> list[dict[str, Any]]:
    """Detected moles with their readings (kept for the existing pipeline call)."""
    moles, _ = detect_and_interpret(img_rgb, landmarks_px, gender)
    return moles


# Where lashes, the mouth's corner, the wing of the nose, a frown or hair at the edge look
# like a small dark spot: (landmarks, how near, as a share of the face width).
_FOLDS: tuple[tuple[tuple[int, ...], float], ...] = (
    ((*LEFT_EYE_INDICES, *RIGHT_EYE_INDICES), 0.075),
    ((61, 291), 0.06),
    ((64, 98, 129, 294, 327, 358), 0.05),
    ((55, 107, 285, 336, 8, 9), 0.045),
    # the hairline, from temple to temple
    ((10, 338, 297, 332, 284, 251, 389, 356, 127, 162, 21, 54, 103, 67, 109), 0.05),
)


def _in_a_fold(x: float, y: float, p: np.ndarray, face_w: float) -> bool:
    return any(
        float(np.linalg.norm(p[list(ids)] - (x, y), axis=1).min()) < share * face_w for ids, share in _FOLDS
    )


def _seen_again(
    img_rgb: np.ndarray, landmarks_px: list[Any], first: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Only spots also found in a dimmer or a smaller copy of the photo."""
    small = cv2.resize(img_rgb, None, fx=0.8, fy=0.8, interpolation=cv2.INTER_AREA)
    dim = np.clip(img_rgb.astype(np.float32) * 0.86, 0, 255).astype(np.uint8)
    others = [
        (1.0, detect_moles(dim, landmarks_px)[0]),
        (0.8, detect_moles(small, [[c * 0.8 for c in q] for q in landmarks_px])[0]),
    ]
    out = []
    for m in first:
        reach = max(6.0, m["diameter_px"])
        near = [
            n for k, moles in others for n in moles
            if math.hypot(n["x"] / k - m["x"], n["y"] / k - m["y"]) <= reach
        ]
        if near:
            m["confidence"] = round(float(np.median([m["confidence"], *(n["confidence"] for n in near)])), 2)
            out.append(m)
    return out


def detect_and_interpret(
    img_rgb: np.ndarray,
    landmarks_px: list[list[int]] | None,
    gender: str = "male",
    *,
    steady: bool = False,
    photo_face_width: float | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw, meta = detect_moles(img_rgb, landmarks_px)
    if photo_face_width is not None and meta["status"] == "ok":
        meta["face_width_px"] = int(round(photo_face_width))
        if photo_face_width < MIN_FACE_WIDTH_PX:  # enlarging adds no detail
            meta["status"], raw = "low_resolution", []
    if steady and raw and landmarks_px is not None:
        raw = _seen_again(img_rgb, landmarks_px, raw)
    out = []
    p = _pts(landmarks_px) if raw and landmarks_px is not None else None
    for m in raw:
        if m["confidence"] < MIN_CONFIDENCE:
            continue
        bar = LIKELY_CONFIDENCE_HAIR_ZONE if m["zone_id"] in HAIR_ZONES else LIKELY_CONFIDENCE
        m["detection"] = "likely" if m["confidence"] >= bar else "possible"
        # In a fold a real mole and a shadow look alike, so the user decides.
        if p is not None and _in_a_fold(m["x"], m["y"], p, _axes(p)[2]):
            m["detection"] = "possible"
        reading = mole_rules.interpret(
            m["zone_id"],
            gender,
            colour=m["colour"],
            twin=m["twin"],
            medical_flag=m["medical_flag"],
            cosmetic_suspect=m["cosmetic_suspect"],
            chart_point=nearest_chart_point(m["x"], m["y"], landmarks_px) or "",
        )
        if reading:
            # Shown as selected in the confirmation step; "possible" spots,
            # bindi/tilak and ABCDE flags wait for the user.
            reading["preselected"] = m["detection"] == "likely" and reading["readable"]
            out.append({**m, **reading})
    meta["gender_used"] = "female" if gender == "female" else "male"
    return out, meta
