"""Automated Reference-Object Scale Calibration (ISO Card & Coin).

Measures true physical `pixels-per-cm` directly from an in-frame reference object
placed flat next to the user's open palm:
  - ISO/IEC 7810 ID-1 Card (8.56 cm x 5.398 cm): ATM, Debit, Credit, Aadhaar, PAN, ID
  - Standard Coins: INR Rs 10 (2.70 cm), INR Rs 5 (2.30 cm), US Quarter (2.426 cm)

Safety guarantees:
  1. Hand Convex-Hull + Wrist-Cuff Exclusion Mask prevents fingernails, rings,
     palm creases, or watches from ever triggering false detections.
  2. Multi-invariant checks (aspect ratio, solidity, rectangularity, Sobel edge
     support, and human hand span bounds 13.5-25.0 cm) block patterned tables/tiles.
  3. A circle only counts as a coin when it looks like one: a single clean rim all
     the way round, a metal-coloured face, and a visible edge against what is
     behind it. Curtain folds, wall stains and rings on a poster are round too.
  4. The scale must agree with the hand size the 3D landmarks suggest; an object
     that would make the hand a fifth longer or shorter was not beside the hand.
  5. Coins are only looked for when the person says one is there. A coin is a third
     of a card's width, so the same slip of a pixel costs three times the error.
  6. Zero-crash guarantee: invalid inputs return structured `detected=False`.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import cv2
import numpy as np

from app.services.palm_cv import landmarks as L

ISO_CARD_WIDTH_CM = 8.56
ISO_CARD_HEIGHT_CM = 5.398
ISO_CARD_ASPECT = ISO_CARD_WIDTH_CM / ISO_CARD_HEIGHT_CM  # ~1.5858

HAND_MIN_PLAUSIBLE_CM = 13.5
HAND_MAX_PLAUSIBLE_CM = 25.0

#: Below this the outline is usually a card's shadow or its printed frame, which put
#: the hand 0.7 to 1.3 cm out; above it, within about 0.3 cm.
MIN_CARD_CONFIDENCE = 0.82

#: Hand length, in pixels, of the reduced photo searched for coins.
COIN_SEARCH_HAND_PX = 420.0

#: How far a reference scale may put the hand from its 3D landmark size.
MAX_SCALE_DISAGREEMENT = 0.20

COIN_DIAMETERS_CM: dict[str, float] = {
    "coin_inr_10": 2.70,
    "coin_inr_5": 2.30,
    "coin_quarter": 2.426,
}

VALID_REFERENCE_MODES = {
    "auto",
    "iso_card",
    "coin_inr_10",
    "coin_inr_5",
    "coin_quarter",
    "none",
}


def normalize_reference_mode(raw: str | None) -> str:
    """Normalize client reference-object calibration mode safely."""
    if not isinstance(raw, str):
        return "auto"
    cleaned = raw.strip().lower()
    aliases = {
        "": "auto",
        "auto": "auto",
        "card": "iso_card",
        "iso_card": "iso_card",
        "atm_card": "iso_card",
        "coin": "coin_inr_10",
        "coin_10": "coin_inr_10",
        "coin_inr_10": "coin_inr_10",
        "coin_5": "coin_inr_5",
        "coin_inr_5": "coin_inr_5",
        "quarter": "coin_quarter",
        "coin_quarter": "coin_quarter",
        "none": "none",
        "off": "none",
    }
    return aliases.get(cleaned, "auto")


def _build_non_hand_mask(
    shape: tuple[int, int],
    landmarks_px: Sequence[Sequence[float]],
    hand_span_px: float,
) -> np.ndarray:
    """Return a uint8 mask (255 outside hand+cuff, 0 inside dilated hand hull)."""
    h, w = shape
    mask = np.full((h, w), 255, dtype=np.uint8)
    pts = np.array(
        [[float(p[0]), float(p[1])] for p in landmarks_px[:21]],
        dtype=np.float32,
    )
    if not np.all(np.isfinite(pts)):
        return mask

    hull = cv2.convexHull(pts).astype(np.int32)
    cv2.fillConvexPoly(mask, hull, 0)

    # Mask wrist/watch zone slightly below wrist crease along finger-to-wrist axis
    wrist = pts[L.WRIST]
    mcp = pts[L.MIDDLE_MCP]
    axis = wrist - mcp
    axis_norm = float(np.linalg.norm(axis))
    if axis_norm > 5.0:
        u_down = axis / axis_norm
        cuff_pt = wrist + u_down * (0.24 * hand_span_px)
        cuff_radius = max(12, int(round(0.18 * hand_span_px)))
        cv2.line(
            mask,
            (int(round(wrist[0])), int(round(wrist[1]))),
            (int(round(cuff_pt[0])), int(round(cuff_pt[1]))),
            0,
            thickness=cuff_radius * 2,
        )

    dilate_px = max(9, min(28, int(round(hand_span_px * 0.032))))
    if dilate_px % 2 == 0:
        dilate_px += 1
    kernel = np.ones((dilate_px, dilate_px), dtype=np.uint8)
    # Erode white (outside hand) == dilate black hand region
    return cv2.erode(mask, kernel)


def _order_quad_corners(pts: np.ndarray) -> np.ndarray:
    """Order 4 quad points consistently as [top-left, top-right, bottom-right, bottom-left]."""
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).reshape(4)
    tl = pts[int(np.argmin(s))]
    br = pts[int(np.argmax(s))]
    tr = pts[int(np.argmin(diff))]
    bl = pts[int(np.argmax(diff))]
    return np.array([tl, tr, br, bl], dtype=np.float32)


def _edge_gradient_support(grad_mag: np.ndarray, quad: np.ndarray) -> float:
    """Compute mean gradient magnitude sampled along the 4 edges of a candidate card quad."""
    h, w = grad_mag.shape[:2]
    edge_vals: list[float] = []
    for i in range(4):
        p0 = quad[i]
        p1 = quad[(i + 1) % 4]
        side_vals: list[float] = []
        for t in np.linspace(0.12, 0.88, 12):
            pt = p0 * (1.0 - t) + p1 * t
            x = int(np.clip(round(float(pt[0])), 0, w - 1))
            y = int(np.clip(round(float(pt[1])), 0, h - 1))
            patch = grad_mag[max(0, y - 2) : min(h, y + 3), max(0, x - 2) : min(w, x + 3)]
            side_vals.append(float(np.max(patch)) if patch.size else 0.0)
        edge_vals.append(float(np.median(side_vals)) if side_vals else 0.0)
    # All 4 sides should have edge signal; weak side pulls score down
    return min(edge_vals) * 0.55 + float(np.mean(edge_vals)) * 0.45


def _refine_quad_edges_subpixel(
    grad_mag: np.ndarray,
    quad: np.ndarray,
) -> np.ndarray:
    """Shift each of the 4 quad edges by +/- 4 px to snap onto the true physical edge peak."""
    h, w = grad_mag.shape[:2]
    center = quad.mean(axis=0)
    refined_lines: list[tuple[np.ndarray, np.ndarray]] = []

    for i in range(4):
        p0 = quad[i]
        p1 = quad[(i + 1) % 4]
        edge_vec = p1 - p0
        edge_len = float(np.linalg.norm(edge_vec))
        if edge_len < 10.0:
            refined_lines.append((p0, p1))
            continue
        # Outward unit normal pointing away from card center
        n_vec = np.array([-edge_vec[1], edge_vec[0]], dtype=np.float32) / edge_len
        if float(np.dot((p0 + p1) * 0.5 - center, n_vec)) < 0:
            n_vec = -n_vec

        offsets: list[float] = []
        for t in np.linspace(0.15, 0.85, 16):
            mid = p0 * (1.0 - t) + p1 * t
            best_d = 0.0
            best_g = -1.0
            for d in np.linspace(-3.5, 3.5, 15):
                px = int(np.clip(round(float(mid[0] + n_vec[0] * d)), 0, w - 1))
                py = int(np.clip(round(float(mid[1] + n_vec[1] * d)), 0, h - 1))
                g = float(grad_mag[py, px])
                if g > best_g:
                    best_g = g
                    best_d = float(d)
            if best_g > 8.0:
                offsets.append(best_d)

        shift = float(np.median(offsets)) if offsets else 0.0
        refined_lines.append((p0 + n_vec * shift, p1 + n_vec * shift))

    # Re-intersect adjacent shifted edge lines to get sub-pixel quad corners
    out_pts: list[np.ndarray] = []
    for i in range(4):
        a1, a2 = refined_lines[(i - 1) % 4]
        b1, b2 = refined_lines[i]
        da = a2 - a1
        db = b2 - b1
        denom = float(da[0] * db[1] - da[1] * db[0])
        if abs(denom) < 1e-4:
            out_pts.append(quad[i])
            continue
        t = float(((b1[0] - a1[0]) * db[1] - (b1[1] - a1[1]) * db[0]) / denom)
        inter = a1 + t * da
        if np.linalg.norm(inter - quad[i]) <= 8.0:
            out_pts.append(inter)
        else:
            out_pts.append(quad[i])

    return np.array(out_pts, dtype=np.float32)


def _refine_circle_radius_subpixel(
    grad_mag: np.ndarray,
    cx: float,
    cy: float,
    r_init: float,
) -> float:
    """Snap Hough circle radius onto the physical outer rim (handles milled rim edges)."""
    h, w = grad_mag.shape[:2]
    r_outer_edges: list[float] = []
    offsets = np.linspace(-2.0, 4.5, 27)
    for k in range(36):
        theta = (2.0 * math.pi * k) / 36
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        samples: list[tuple[float, float]] = []
        for dr in offsets:
            rr = r_init + float(dr)
            if rr < 6.0:
                continue
            px = int(np.clip(round(cx + rr * cos_t), 0, w - 1))
            py = int(np.clip(round(cy + rr * sin_t), 0, h - 1))
            samples.append((rr, float(grad_mag[py, px])))
        if len(samples) < 5:
            continue
        max_g = max(g for _, g in samples)
        if max_g <= 10.0:
            continue

        # Strongest peak centroid
        top_thresh = max_g * 0.80
        top_pts = [(rr, g) for rr, g in samples if g >= top_thresh]
        p1_r = sum(rr * g for rr, g in top_pts) / sum(g for _, g in top_pts)

        # Look for an outer rim edge transition (milled coin border / dark rim) past p1_r
        outer_cands = [
            (rr, g)
            for rr, g in samples
            if rr >= p1_r + 1.5 and g >= max_g * 0.45
        ]
        if outer_cands:
            max_out_g = max(g for _, g in outer_cands)
            out_pts = [(rr, g) for rr, g in outer_cands if g >= max_out_g * 0.82]
            p2_r = sum(rr * g for rr, g in out_pts) / sum(g for _, g in out_pts)
            r_outer_edges.append(0.5 * (p1_r + p2_r))
        else:
            r_outer_edges.append(p1_r)

    if len(r_outer_edges) >= 14:
        return float(np.median(r_outer_edges))
    return r_init


def _detect_iso_card(
    image_rgb: np.ndarray,
    non_hand_mask: np.ndarray,
    hand_span_px: float,
    strict_confidence: float,
) -> dict[str, Any] | None:
    """Detect an ISO ID-1 card (8.56 x 5.398 cm) placed outside the hand mask."""
    h, w = image_rgb.shape[:2]
    img_area = float(h * w)

    lab = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2LAB)
    l_chan = lab[:, :, 0]
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_eq = clahe.apply(l_chan)
    sharp_l = cv2.GaussianBlur(l_eq, (3, 3), 0.7)
    blurred = cv2.GaussianBlur(l_eq, (5, 5), 0)

    gx = cv2.Sobel(sharp_l, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(sharp_l, cv2.CV_32F, 0, 1, ksize=3)
    grad_mag = cv2.magnitude(gx, gy)

    edges_soft = cv2.Canny(blurred, 28, 95)
    edges_firm = cv2.Canny(blurred, 55, 165)
    adap = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 6
    )
    edges_adap = cv2.Canny(adap, 40, 120)

    combined = cv2.bitwise_or(edges_soft, edges_firm)
    combined = cv2.bitwise_or(combined, edges_adap)
    combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, np.ones((3, 3), dtype=np.uint8))
    combined = cv2.bitwise_and(combined, non_hand_mask)

    contours, _ = cv2.findContours(combined, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:45]
    best: dict[str, Any] | None = None
    best_conf = 0.0

    for cnt in contours:
        area = float(cv2.contourArea(cnt))
        if area < max(1600.0, img_area * 0.008) or area > img_area * 0.42:
            continue

        hull = cv2.convexHull(cnt)
        hull_area = float(cv2.contourArea(hull))
        if hull_area <= 0:
            continue
        solidity = area / hull_area
        if solidity < 0.85:
            continue

        rect = cv2.minAreaRect(cnt)
        (rcx, rcy), (rw, rh), _ = rect
        if rw < 24.0 or rh < 24.0:
            continue

        cx_i = int(np.clip(round(rcx), 0, w - 1))
        cy_i = int(np.clip(round(rcy), 0, h - 1))
        if non_hand_mask[cy_i, cx_i] == 0:
            continue

        rect_area = rw * rh
        rectangularity = area / rect_area
        if rectangularity < 0.84:
            continue

        long_px = max(rw, rh)
        short_px = min(rw, rh)
        aspect = long_px / short_px
        if not (1.42 <= aspect <= 1.76):
            continue

        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.025 * peri, True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            quad = _order_quad_corners(approx.reshape(4, 2))
        elif rectangularity >= 0.88 and len(approx) <= 6:
            quad = _order_quad_corners(cv2.boxPoints(rect))
        else:
            continue

        quad = _refine_quad_edges_subpixel(grad_mag, quad)
        side_lengths = [
            float(np.linalg.norm(quad[(i + 1) % 4] - quad[i])) for i in range(4)
        ]
        opp1_skew = abs(side_lengths[0] - side_lengths[2]) / max(
            side_lengths[0], side_lengths[2], 1.0
        )
        opp2_skew = abs(side_lengths[1] - side_lengths[3]) / max(
            side_lengths[1], side_lengths[3], 1.0
        )
        if opp1_skew > 0.14 or opp2_skew > 0.14:
            continue
        avg_horiz = 0.5 * (side_lengths[0] + side_lengths[2])
        avg_vert = 0.5 * (side_lengths[1] + side_lengths[3])
        long_px = max(avg_horiz, avg_vert)
        short_px = min(avg_horiz, avg_vert)
        aspect = long_px / max(short_px, 1.0)
        if not (1.42 <= aspect <= 1.76):
            continue

        # Edge support verification prevents flat lighting shadows from qualifying
        edge_support = _edge_gradient_support(grad_mag, quad)
        if edge_support < 14.0:
            continue

        # Anatomical human-hand compatibility guard
        px_per_cm_long = long_px / ISO_CARD_WIDTH_CM
        px_per_cm_short = short_px / ISO_CARD_HEIGHT_CM
        px_per_cm = 0.65 * px_per_cm_long + 0.35 * px_per_cm_short
        if px_per_cm <= 2.0:
            continue
        implied_hand_cm = hand_span_px / px_per_cm
        if not (HAND_MIN_PLAUSIBLE_CM <= implied_hand_cm <= HAND_MAX_PLAUSIBLE_CM):
            continue

        aspect_score = max(0.0, 1.0 - abs(aspect - ISO_CARD_ASPECT) / 0.18)
        rect_score = min(1.0, rectangularity / 0.95)
        edge_score = min(1.0, edge_support / 42.0)
        conf = round(0.45 * aspect_score + 0.30 * rect_score + 0.25 * edge_score, 3)

        if conf >= strict_confidence and conf > best_conf:
            best_conf = conf
            bx, by, bw, bh = cv2.boundingRect(quad.astype(np.int32))
            best = {
                "detected": True,
                "type": "iso_card",
                "px_per_cm": round(px_per_cm, 2),
                "calibrated_hand_length_cm": round(implied_hand_cm, 2),
                "confidence": conf,
                "bbox_norm": [
                    round(float(np.clip(bx / w, 0.0, 1.0)), 4),
                    round(float(np.clip(by / h, 0.0, 1.0)), 4),
                    round(float(np.clip(bw / w, 0.0, 1.0)), 4),
                    round(float(np.clip(bh / h, 0.0, 1.0)), 4),
                ],
                "quad_norm": [
                    [
                        round(float(np.clip(pt[0] / w, 0.0, 1.0)), 4),
                        round(float(np.clip(pt[1] / h, 0.0, 1.0)), 4),
                    ]
                    for pt in quad
                ],
                "center_norm": None,
                "radius_norm": None,
                "reason": "iso_card_locked",
            }

    return best


def _is_coin_face(
    image_rgb: np.ndarray,
    cx: float,
    cy: float,
    r: float,
    require_two_metals: bool,
) -> bool:
    """Whether the disc at (cx, cy, r) looks like a coin and not just something round."""
    h, w = image_rgb.shape[:2]
    pad = int(round(r * 1.35)) + 3
    x0, x1 = max(0, int(cx) - pad), min(w, int(cx) + pad + 1)
    y0, y1 = max(0, int(cy) - pad), min(h, int(cy) + pad + 1)
    patch = cv2.GaussianBlur(image_rgb[y0:y1, x0:x1], (3, 3), 0.8)
    lab = cv2.cvtColor(patch, cv2.COLOR_RGB2LAB).astype(np.float32)
    lum = lab[:, :, 0]
    gx = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)
    ph, pw = lum.shape

    def at(frac: float, cos_t: float, sin_t: float) -> tuple[int, int] | None:
        px = int(round(cx - x0 + r * frac * cos_t))
        py = int(round(cy - y0 + r * frac * sin_t))
        return (py, px) if 0 <= px < pw and 0 <= py < ph else None

    angles = 48
    radial = 0
    stands_out = 0
    for k in range(angles):
        theta = 2.0 * math.pi * k / angles
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        # The strongest edge near the rim must point at the centre, as only a true
        # circle's edge does all the way round.
        peak, along = 0.0, 0.0
        for frac in (0.92, 0.96, 1.0, 1.04, 1.08):
            pos = at(frac, cos_t, sin_t)
            if pos is None:
                continue
            vx, vy = float(gx[pos]), float(gy[pos])
            mag = math.hypot(vx, vy)
            if mag > peak:
                peak, along = mag, abs(vx * cos_t + vy * sin_t) / mag
        if peak >= 24.0 and along >= 0.88:
            radial += 1
        inside, outside = at(0.84, cos_t, sin_t), at(1.2, cos_t, sin_t)
        if inside and outside and float(np.linalg.norm(lab[inside] - lab[outside])) >= 12.0:
            stands_out += 1
    if radial / angles < 0.80 or stands_out / angles < 0.80:
        return False

    yy, xx = np.mgrid[0:ph, 0:pw]
    dist = np.hypot(xx - (cx - x0), yy - (cy - y0)) / r
    ring = lab[(dist > 0.74) & (dist < 0.90)]
    core = lab[dist < 0.55]
    if len(ring) < 20 or len(core) < 20:
        return False
    ring_mid, core_mid = np.median(ring, axis=0), np.median(core, axis=0)

    for zone, mid in ((ring, ring_mid), (core, core_mid)):
        # Steel is neutral, brass is yellow. Neither is green, blue, red or black.
        a, b = float(mid[1]) - 128.0, float(mid[2]) - 128.0
        if float(mid[0]) < 60.0 or not (-9.0 <= a <= 16.0 and -8.0 <= b <= 52.0):
            return False
        # One metal per zone; the design is relief on it, not another colour.
        if float(np.mean(np.linalg.norm(zone - mid, axis=1) <= 34.0)) < 0.72:
            return False

    return not require_two_metals or float(ring_mid[2] - core_mid[2]) >= 5.0


def _detect_coin(
    image_rgb: np.ndarray,
    non_hand_mask: np.ndarray,
    hand_span_px: float,
    coin_type: str,
) -> dict[str, Any] | None:
    """Detect a standard circular coin (INR Rs 10/5 or Quarter) outside the hand mask."""
    coin_diam_cm = COIN_DIAMETERS_CM.get(coin_type)
    if coin_diam_cm is None:
        return None

    h, w = image_rgb.shape[:2]
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray_eq = clahe.apply(gray)

    # Neutralize hand interior with median outer pixel intensity to suppress false hand edges
    outer_pixels = gray_eq[non_hand_mask > 0]
    bg_fill = int(np.median(outer_pixels)) if outer_pixels.size else 128
    masked_gray = np.where(non_hand_mask > 0, gray_eq, bg_fill).astype(np.uint8)
    sharp_coin = cv2.GaussianBlur(masked_gray, (3, 3), 0.7)
    blurred = cv2.GaussianBlur(masked_gray, (7, 7), 1.4)

    gx = cv2.Sobel(sharp_coin, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(sharp_coin, cv2.CV_32F, 0, 1, ksize=3)
    grad_mag = cv2.magnitude(gx, gy)

    min_r = max(14, int(round(hand_span_px * 0.032)))
    max_r = max(min_r + 8, int(round(hand_span_px * 0.145)))

    # The circle search slows down sharply on large, busy photos, so it runs on a
    # reduced copy; the rim itself is then measured on the full-size photo.
    shrink = min(1.0, COIN_SEARCH_HAND_PX / hand_span_px)
    search = (
        cv2.resize(blurred, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
        if shrink < 1.0
        else blurred
    )
    circles = cv2.HoughCircles(
        search,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=max(24, min_r * 2) * shrink,
        param1=95,
        param2=28,
        minRadius=max(8, int(min_r * shrink)),
        maxRadius=max(16, int(math.ceil(max_r * shrink))),
    )
    if circles is None or len(circles[0]) == 0:
        return None

    best: dict[str, Any] | None = None
    best_conf = 0.0

    for cx, cy, r in circles[0][:24]:
        cx_f, cy_f, r_f = float(cx) / shrink, float(cy) / shrink, float(r) / shrink
        if not (math.isfinite(cx_f) and math.isfinite(cy_f) and math.isfinite(r_f)):
            continue
        r_f = _refine_circle_radius_subpixel(grad_mag, cx_f, cy_f, r_f)
        if cx_f - r_f < 2 or cx_f + r_f >= w - 2 or cy_f - r_f < 2 or cy_f + r_f >= h - 2:
            continue

        # Check perimeter samples stay outside hand mask + verify radial gradient
        rim_grads: list[float] = []
        outside_hits = 0
        sample_angles = 24
        for k in range(sample_angles):
            theta = (2.0 * math.pi * k) / sample_angles
            px = int(np.clip(round(cx_f + r_f * math.cos(theta)), 0, w - 1))
            py = int(np.clip(round(cy_f + r_f * math.sin(theta)), 0, h - 1))
            if non_hand_mask[py, px] > 0:
                outside_hits += 1
            patch = grad_mag[max(0, py - 2) : min(h, py + 3), max(0, px - 2) : min(w, px + 3)]
            rim_grads.append(float(np.max(patch)) if patch.size else 0.0)

        outside_ratio = outside_hits / sample_angles
        if outside_ratio < 0.90:
            continue

        strong_rim_ratio = sum(1 for g in rim_grads if g >= 16.0) / sample_angles
        median_rim = float(np.median(rim_grads))
        if strong_rim_ratio < 0.72 or median_rim < 22.0:
            continue

        if not _is_coin_face(image_rgb, cx_f, cy_f, r_f, coin_type == "coin_inr_10"):
            continue

        px_per_cm = (2.0 * r_f) / coin_diam_cm
        if px_per_cm <= 2.0:
            continue
        implied_hand_cm = hand_span_px / px_per_cm
        if not (HAND_MIN_PLAUSIBLE_CM <= implied_hand_cm <= HAND_MAX_PLAUSIBLE_CM):
            continue

        conf = round(0.55 * strong_rim_ratio + 0.45 * min(1.0, median_rim / 45.0), 3)
        if conf >= 0.72 and conf > best_conf:
            best_conf = conf
            bx = (cx_f - r_f) / w
            by = (cy_f - r_f) / h
            bw = (2.0 * r_f) / w
            bh = (2.0 * r_f) / h
            best = {
                "detected": True,
                "type": coin_type,
                "px_per_cm": round(px_per_cm, 2),
                "calibrated_hand_length_cm": round(implied_hand_cm, 2),
                "confidence": conf,
                "bbox_norm": [
                    round(float(np.clip(bx, 0.0, 1.0)), 4),
                    round(float(np.clip(by, 0.0, 1.0)), 4),
                    round(float(np.clip(bw, 0.0, 1.0)), 4),
                    round(float(np.clip(bh, 0.0, 1.0)), 4),
                ],
                "quad_norm": None,
                "center_norm": [
                    round(float(np.clip(cx_f / w, 0.0, 1.0)), 4),
                    round(float(np.clip(cy_f / h, 0.0, 1.0)), 4),
                ],
                "radius_norm": round(float(r_f / max(w, h)), 4),
                "reason": "coin_locked",
            }

    return best


def detect_reference_object_calibration(
    image_rgb: np.ndarray | None,
    landmarks_px: Sequence[Sequence[float]] | None,
    reference_mode: str | None = "auto",
    refined_span_px: float | None = None,
    expected_hand_cm: float | None = None,
) -> dict[str, Any]:
    """Detect an ISO ID card or standard coin beside the palm and calibrate px/cm.

    `expected_hand_cm` is the hand length the 3D landmarks suggest. It is too rough
    to measure with, but good enough to refuse a scale taken from the wrong object.

    Never raises: returns `detected=False` with a diagnostic reason on fallback.
    """
    mode = normalize_reference_mode(reference_mode)
    base_miss: dict[str, Any] = {
        "detected": False,
        "type": mode,
        "px_per_cm": None,
        "calibrated_hand_length_cm": None,
        "confidence": 0.0,
        "bbox_norm": None,
        "quad_norm": None,
        "center_norm": None,
        "radius_norm": None,
        "reason": "disabled" if mode == "none" else "not_detected",
    }

    if mode == "none":
        return base_miss
    if image_rgb is None or image_rgb.size == 0 or not landmarks_px or len(landmarks_px) < 21:
        base_miss["reason"] = "missing_inputs"
        return base_miss

    h, w = image_rgb.shape[:2]
    if h < 80 or w < 80:
        base_miss["reason"] = "image_too_small"
        return base_miss

    try:
        wrist = landmarks_px[L.WRIST]
        tip = landmarks_px[L.MIDDLE_TIP]
        raw_span_px = math.hypot(float(tip[0]) - float(wrist[0]), float(tip[1]) - float(wrist[1]))
    except (TypeError, ValueError, IndexError):
        base_miss["reason"] = "invalid_landmarks"
        return base_miss

    hand_span_px = (
        float(refined_span_px)
        if (refined_span_px and refined_span_px > 20.0)
        else raw_span_px
    )
    if not math.isfinite(hand_span_px) or hand_span_px < 40.0:
        base_miss["reason"] = "palm_too_small"
        return base_miss

    def agrees(hit: dict[str, Any]) -> bool:
        if not expected_hand_cm:
            return True
        ratio = float(hit["calibrated_hand_length_cm"]) / expected_hand_cm
        return abs(ratio - 1.0) <= MAX_SCALE_DISAGREEMENT

    try:
        non_hand_mask = _build_non_hand_mask((h, w), landmarks_px, hand_span_px)

        if mode in {"auto", "iso_card"}:
            card_hit = _detect_iso_card(
                image_rgb, non_hand_mask, hand_span_px, MIN_CARD_CONFIDENCE
            )
            if card_hit is not None and agrees(card_hit):
                return card_hit
            if mode == "iso_card":
                return {**base_miss, "reason": "card_not_found"}

        if mode in COIN_DIAMETERS_CM:
            coin_hit = _detect_coin(image_rgb, non_hand_mask, hand_span_px, mode)
            if coin_hit is not None and agrees(coin_hit):
                return coin_hit
            return {**base_miss, "reason": "coin_not_found"}

    except Exception:
        return {**base_miss, "reason": "calibrator_fallback"}

    return base_miss
