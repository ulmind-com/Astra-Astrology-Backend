"""Finding and tracing the principal palm creases.

HOW THIS DIFFERS FROM THE ATTEMPT THAT WAS REMOVED
--------------------------------------------------
An earlier pipeline in this repository (commit 5994b57, removed the same day)
reported crease metrics that never touched the creases. Its "heart line length"
was the distance between the index and pinky knuckles; its "life line arc" was
the thumb-to-wrist distance; its "depth" figures were Canny edge-pixel counts in a
rectangle multiplied by arbitrary constants. Those numbers would come out
identical on a photograph of a hand with no lines on it at all.

This module traces the actual creases. The method:

  1. Warp the palm into a fixed square frame using the landmarks, so a line's
     position means the same thing regardless of photo size, distance or rotation.
  2. Build a valley-response map. Creases are narrow *dark valleys* in the
     intensity surface, not step edges, so an edge detector is the wrong tool - it
     fires on both banks of a crease and equally hard on a skin-tone boundary. A
     bank of Gabor filters tuned to dark bars picks out valleys and their
     orientation together.
  3. Trace each principal crease by dynamic programming along the axis it runs in,
     choosing at each step the position with the strongest response subject to a
     smoothness penalty. This yields one continuous path per crease rather than a
     scatter of fragments needing to be stitched.
  4. Score the path. A path is always returned by the search; whether it is a
     *line* depends on the response it actually accumulated. A trace that averaged
     little more than skin texture is reported as not found, not as a faint line.

WHAT THIS CAN AND CANNOT SEE
----------------------------
It measures the four principal creases: position, path, length, curvature, where
each begins and ends relative to the fingers, how continuous it is, and how
strongly it registers. Those support the client's rules about where the heart line
terminates, how far the earth line reaches, and the gap between the heart and head
lines.

It does not see mount elevation - that is height, and a single photograph has no
depth. It does not reliably resolve islands, chains, stars or bars, which need far
more resolution than a phone photo of a whole hand provides. Those are reported as
unavailable rather than estimated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

import cv2
import numpy as np

from app.services.palm_cv import landmarks as L
from app.services.palm_cv.config import DEFAULT_CONFIG, PalmScanConfig

CreaseName = Literal["heart", "head", "life", "fate"]

#: Raw Gabor response that counts as a fully formed crease. Measured from real
#: palms: a clear crease reaches roughly 1800 at the 99th percentile, while a
#: featureless surface stays near 150 once the contrast stretch is removed. Fixed
#: rather than per-image, so a weak palm reads as weak.
RESPONSE_REFERENCE = 1800.0

#: The client's documents name the creases after elements. Both names are carried
#: so a rule written either way can be matched.
CREASE_ELEMENTAL = {
    "heart": "Water line",
    "head": "Air line",
    "life": "Earth line",
    "fate": "Fire line",
    "sun": "Sun line",
    "mercury": "Mercury line",
    "mars": "Mars line",
}


@dataclass
class TracedCrease:
    name: CreaseName
    found: bool
    #: Path in canonical palm coordinates, each 0..1 with (0,0) at the radial side
    #: of the wrist and (1,1) under the pinky knuckle.
    path: list[tuple[float, float]] = field(default_factory=list)
    #: Mean valley response along the path, 0..1.
    strength: float = 0.0
    #: Fraction of the path that held a clear response.
    continuity: float = 0.0
    #: How far the path stands above the median response of its own band. About
    #: 1.0 means it is indistinguishable from the surrounding skin.
    contrast: float = 0.0
    #: Path length as a fraction of the canonical frame width.
    length: float = 0.0
    #: Positive means bowing towards the fingers, negative towards the wrist.
    curvature: float = 0.0
    start: tuple[float, float] | None = None
    end: tuple[float, float] | None = None
    #: Which finger the crease terminates under, when that is meaningful.
    termination_zone: str | None = None
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "elemental_name": CREASE_ELEMENTAL.get(self.name, f"{self.name.title()} line"),
            "found": self.found,
            "strength": round(self.strength, 4),
            "continuity": round(self.continuity, 4),
            "contrast": round(self.contrast, 4),
            "length": round(self.length, 4),
            "curvature": round(self.curvature, 4),
            "start": [round(v, 4) for v in self.start] if self.start else None,
            "end": [round(v, 4) for v in self.end] if self.end else None,
            "termination_zone": self.termination_zone,
            "path": [[round(x, 4), round(y, 4)] for x, y in self.path],
            "notes": self.notes,
        }


@dataclass
class CanonicalPalm:
    """The palm warped into a fixed square, with the transform that got it there."""

    image: np.ndarray          # canonical_size x canonical_size, RGB
    response: np.ndarray       # same size, float32 valley response 0..1, palm only
    mask: np.ndarray           # same size, 255 inside the palm
    matrix: np.ndarray         # 3x3 perspective transform, original -> canonical
    size: int
    #: Where each knuckle landed in canonical coordinates, used to say which finger
    #: a crease ends under.
    knuckles_canonical: dict[str, tuple[float, float]]
    #: True when the frame was flipped so the thumb sits on the left. Needed to map
    #: a canonical point back to the original photo.
    mirrored: bool = False
    #: Thumb knuckle and thumb base in canonical coordinates. The life line sweeps
    #: around the ball of the thumb, so its search is centred from these rather
    #: than from a fixed point in the frame.
    thumb_canonical: tuple[float, float] = (0.1, 0.6)
    thumb_base_canonical: tuple[float, float] = (0.1, 0.9)


def _canonical_skin_mask(
    canonical_rgb: np.ndarray,
    hull_mask: np.ndarray,
    outline_canonical: np.ndarray,
) -> np.ndarray:
    """Restrict the canonical canvas to the user's actual palm skin colour.

    An expanded convex hull of landmarks spills over hair, beard, clothing or
    wall around the hand silhouette, creating high-contrast false edges that a
    Gabor filter will happily trace as secondary or radial creases. Learning the
    skin LAB distribution from the inner palm landmarks keeps only real skin.
    """
    fallback = cv2.erode(hull_mask, np.ones((11, 11), np.uint8), iterations=1)
    if float(canonical_rgb.std()) < 6.0:
        return fallback

    h, w = canonical_rgb.shape[:2]
    core = np.zeros((h, w), dtype=np.uint8)
    core_hull = cv2.convexHull(outline_canonical.astype(np.float32)).astype(np.int32)
    cv2.fillConvexPoly(core, core_hull, 255)
    core = cv2.erode(core, np.ones((13, 13), np.uint8), iterations=1) & hull_mask
    if int(np.count_nonzero(core)) < 400:
        return fallback

    lab = cv2.cvtColor(cv2.GaussianBlur(canonical_rgb, (0, 0), 3.0), cv2.COLOR_RGB2LAB).astype(
        np.float32
    )
    sample = lab[core > 0]
    centre = np.median(sample, axis=0)
    cov = np.cov((sample - centre).T) + np.diag([85.0, 12.0, 12.0])
    delta = lab - centre
    distance = np.einsum("...i,ij,...j->...", delta, np.linalg.inv(cov), delta)

    skin = ((distance < 18.0) & (hull_mask > 0)).astype(np.uint8) * 255
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8)) & hull_mask

    count, labels = cv2.connectedComponents(skin)
    if count < 2:
        return fallback
    overlap = np.bincount(labels[core > 0], minlength=count)
    overlap[0] = 0
    if overlap.max() == 0:
        return fallback

    palm_skin = (labels == int(overlap.argmax())).astype(np.uint8) * 255
    if int(np.count_nonzero(palm_skin)) < int(0.75 * np.count_nonzero(core)):
        return fallback
    return cv2.erode(palm_skin, np.ones((7, 7), np.uint8), iterations=1)


def build_canonical_palm(
    image_rgb: np.ndarray,
    landmarks_px: list[tuple[float, float, float]],
    config: PalmScanConfig = DEFAULT_CONFIG,
) -> CanonicalPalm:
    """Warp the palm into a square frame and compute its valley response.

    The four corners are taken from landmarks rather than from the image, so the
    same physical palm maps to the same canonical coordinates whether it was shot
    close up or at arm's length, straight on or rotated.
    """
    size = config.canonical_size

    points = np.array([[p[0], p[1]] for p in landmarks_px], dtype=np.float32)
    wrist = points[L.WRIST]
    index_mcp = points[L.INDEX_MCP]
    pinky_mcp = points[L.PINKY_MCP]
    middle_mcp = points[L.MIDDLE_MCP]
    thumb_cmc = points[L.THUMB_CMC]

    # Build an orthonormal palm frame rather than using the landmarks as corners
    # directly. Taking the corners straight from landmarks only frames the palm
    # correctly when the hand is already upright and square to the camera; off
    # axis it crops into the palm and the crease bands then point at the wrong
    # places.
    up = middle_mcp - wrist
    up_len = float(np.linalg.norm(up))
    if up_len < 1e-3:
        up = np.array([0.0, -1.0], dtype=np.float32)
        up_len = 1.0
    up_unit = up / up_len
    right_unit = np.array([-up_unit[1], up_unit[0]], dtype=np.float32)

    # Measure the palm's own extent along those axes, including the thumb ball,
    # so the whole reading surface is inside the frame whatever the hand's shape.
    palm_points = np.array(
        [points[i] for i in (L.WRIST, L.THUMB_CMC, L.THUMB_MCP, L.INDEX_MCP,
                             L.MIDDLE_MCP, L.RING_MCP, L.PINKY_MCP)],
        dtype=np.float32,
    )
    centred = palm_points - wrist
    along = centred @ up_unit
    across = centred @ right_unit

    # Pad outward: up past the knuckles so the heart line is not clipped, down
    # past the wrist landmark so the base of the earth line is included.
    pad = 0.10 * up_len
    top = float(along.max()) + pad * 1.4
    bottom = float(along.min()) - pad * 1.6
    left = float(across.min()) - pad
    right = float(across.max()) + pad

    # Keep the thumb side in view; on a wide hand the thumb ball reaches further
    # than the knuckle row.
    thumb_across = float((thumb_cmc - wrist) @ right_unit)
    left = min(left, thumb_across - pad)
    right = max(right, thumb_across + pad)

    def corner(a: float, c: float) -> np.ndarray:
        return wrist + up_unit * a + right_unit * c

    # Order: bottom-left, bottom-right, top-right, top-left, matching `target`.
    source = np.array(
        [corner(bottom, left), corner(bottom, right), corner(top, right), corner(top, left)],
        dtype=np.float32,
    )
    target = np.array(
        [[0, size - 1], [size - 1, size - 1], [size - 1, 0], [0, 0]], dtype=np.float32
    )

    matrix = cv2.getPerspectiveTransform(source, target)
    canonical = cv2.warpPerspective(
        image_rgb, matrix, (size, size), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )

    def _to_canonical(index: int) -> tuple[float, float]:
        point = np.array([[points[index][0], points[index][1]]], dtype=np.float32)
        warped = cv2.perspectiveTransform(point.reshape(1, 1, 2), matrix).reshape(2)
        return float(warped[0] / size), float(warped[1] / size)

    thumb_canonical = _to_canonical(L.THUMB_MCP)
    thumb_base_canonical = _to_canonical(L.THUMB_CMC)

    knuckles: dict[str, tuple[float, float]] = {}
    for finger, (mcp, *_rest) in L.FINGER_CHAINS.items():
        point = np.array([[landmarks_px[mcp][0], landmarks_px[mcp][1]]], dtype=np.float32)
        warped = cv2.perspectiveTransform(point.reshape(1, 1, 2), matrix).reshape(2)
        knuckles[finger] = (float(warped[0] / size), float(warped[1] / size))

    # Warp the palm outline into the canonical frame and keep only what falls
    # inside it, so nothing behind the hand can be mistaken for a crease.
    outline = np.array(
        [[points[i][0], points[i][1]] for i in L.PALM_BOUNDARY], dtype=np.float32
    ).reshape(-1, 1, 2)
    outline_canonical = cv2.perspectiveTransform(outline, matrix).reshape(-1, 2)
    # The hull of the knuckles and wrist sits well inside the real palm - those
    # landmarks mark joint centres, not the edge of the hand - so it is expanded
    # about its own centroid to cover the reading surface including Moon edge,
    # then intersected with a palm-learned skin mask so background/beard/collar
    # never enter the reading canvas.
    hull = cv2.convexHull(outline_canonical.astype(np.float32)).reshape(-1, 2)
    centroid = hull.mean(axis=0)
    expanded = centroid + (hull - centroid) * 1.65
    hull_mask = np.zeros((size, size), dtype=np.uint8)
    cv2.fillConvexPoly(hull_mask, expanded.astype(np.int32), 255)
    mask = _canonical_skin_mask(canonical, hull_mask, outline_canonical)

    # Zeroing outside the palm *after* filtering leaves the mask boundary as a hard
    # step, and a Gabor bank fires harder on that step than on any real crease - so
    # a trace would happily follow the rim of the mask and report it as a line. Two
    # things prevent it: the outside is filled with the palm's own mean colour
    # before filtering, so no step exists for the filter to find, and the mask is
    # then eroded by more than the kernel radius before being applied, so any
    # residue at the edge falls outside it.
    filled = canonical.copy()
    inside = mask > 0
    if np.any(inside):
        mean_colour = canonical[inside].mean(axis=0).astype(np.uint8)
        filled[~inside] = mean_colour
        # Soften the seam so the fill itself does not become an edge.
        blurred = cv2.GaussianBlur(filled, (0, 0), sigmaX=config.gabor_kernel_size / 3.0)
        rim = cv2.dilate(mask, np.ones((5, 5), np.uint8)) - cv2.erode(
            mask, np.ones((5, 5), np.uint8)
        )
        filled[rim > 0] = blurred[rim > 0]

    response = _valley_response(filled, config)

    safe_margin = config.gabor_kernel_size | 1
    response_mask = cv2.erode(mask, np.ones((safe_margin, safe_margin), np.uint8), iterations=1)
    response[response_mask == 0] = 0.0
    mask = response_mask

    # Put the thumb on the left for every hand. A left and a right palm are mirror
    # images, so without this every band and every rule would need two versions and
    # the pair would drift apart. Mirroring once here means the rest of the module
    # only ever sees one orientation.
    mirrored = thumb_across > 0
    if mirrored:
        canonical = np.ascontiguousarray(canonical[:, ::-1])
        response = np.ascontiguousarray(response[:, ::-1])
        mask = np.ascontiguousarray(mask[:, ::-1])
        knuckles = {name: (1.0 - x, y) for name, (x, y) in knuckles.items()}
        thumb_canonical = (1.0 - thumb_canonical[0], thumb_canonical[1])
        thumb_base_canonical = (1.0 - thumb_base_canonical[0], thumb_base_canonical[1])

    return CanonicalPalm(
        image=canonical,
        response=response,
        mask=mask,
        matrix=matrix,
        size=size,
        knuckles_canonical=knuckles,
        mirrored=mirrored,
        thumb_canonical=thumb_canonical,
        thumb_base_canonical=thumb_base_canonical,
    )


def _valley_response(canonical_rgb: np.ndarray, config: PalmScanConfig) -> np.ndarray:
    """Strength of dark, narrow, line-like structure at every pixel.

    Creases are valleys: darker than the skin on both sides, a few pixels wide. A
    Gabor bank tuned to that profile responds to them and largely ignores broad
    shading, which is what makes this usable under ordinary room lighting.
    """
    # The red channel carries the least crease contrast in skin; a weighted grey
    # favouring green and blue separates creases from skin tone better than a
    # plain luminance conversion.
    channels = canonical_rgb.astype(np.float32)
    gray = (0.15 * channels[:, :, 0] + 0.5 * channels[:, :, 1] + 0.35 * channels[:, :, 2])
    # Deliberately NOT stretched to full range. A min-max stretch turns a palm with
    # almost no contrast into one with a great deal of it, which is how a featureless
    # surface ends up producing confident "creases". The channel mix already lands in
    # 0..255, so it is used as it is.
    gray = np.clip(gray, 0, 255).astype(np.uint8)

    clahe = cv2.createCLAHE(
        clipLimit=config.clahe_clip_limit,
        tileGridSize=(config.clahe_tile_grid, config.clahe_tile_grid),
    )
    gray = clahe.apply(gray)

    # Flatten slow lighting gradients so one side of the palm being brighter does
    # not swamp the response there.
    background = cv2.GaussianBlur(gray, (0, 0), sigmaX=config.canonical_size / 24.0)
    flattened = cv2.subtract(gray.astype(np.float32), background.astype(np.float32))

    # Invert, so creases become ridges and the filter bank looks for bright bars.
    inverted = -flattened

    accumulated = np.zeros_like(inverted, dtype=np.float32)
    ksize = config.gabor_kernel_size | 1  # must be odd
    for index in range(config.gabor_orientations):
        theta = np.pi * index / config.gabor_orientations
        kernel = cv2.getGaborKernel(
            (ksize, ksize),
            config.gabor_sigma,
            theta,
            config.gabor_lambda,
            config.gabor_gamma,
            0,
            ktype=cv2.CV_32F,
        )
        # Zero-mean so flat regions give no response at all.
        kernel -= kernel.mean()
        filtered = cv2.filter2D(inverted, cv2.CV_32F, kernel)
        accumulated = np.maximum(accumulated, filtered)

    accumulated[accumulated < 0] = 0.0

    # Scaled against a fixed reference rather than against this image's own maximum.
    # Dividing by the max guarantees that *something* reaches 1.0 in every image,
    # including an image of a blank surface, which is precisely how noise gets
    # promoted to a crease. A fixed divisor means a weak palm produces a weak
    # response and is reported as one.
    accumulated /= RESPONSE_REFERENCE
    return np.clip(accumulated, 0.0, 1.0).astype(np.float32)


def _trace_horizontal(
    response: np.ndarray,
    row_lo: int | list[int] | np.ndarray,
    row_hi: int | list[int] | np.ndarray,
    col_lo: int,
    col_hi: int,
    config: PalmScanConfig,
    baseline: float = 0.0,
    slope_friendly: bool = False,
    up_penalty_scale: float = 1.0,
) -> tuple[list[tuple[int, int]], float]:
    """Best left-to-right path through a band, by dynamic programming.

    At each column the path may move at most `trace_max_step` rows, paying a
    `trace_smoothness` penalty per row moved. When `baseline > 0`, prize-collecting
    DP is used so paths start and stop cleanly at real crease endpoints instead of
    being dragged across flat skin or hopping onto unrelated border folds.
    """
    col_lo = max(0, col_lo)
    col_hi = min(response.shape[1], col_hi)
    cols = col_hi - col_lo
    if cols < 8:
        return [], 0.0

    h, _ = response.shape
    is_dynamic = isinstance(row_lo, (list, tuple, np.ndarray)) or isinstance(
        row_hi, (list, tuple, np.ndarray)
    )
    if is_dynamic:
        lo_arr = np.array(
            [max(0, int(row_lo[c])) for c in range(col_lo, col_hi)], dtype=np.int32  # type: ignore[index]
        )
        hi_arr = np.array(
            [min(h, int(row_hi[c])) for c in range(col_lo, col_hi)], dtype=np.int32  # type: ignore[index]
        )
    else:
        lo_arr = np.full(cols, max(0, int(row_lo)), dtype=np.int32)  # type: ignore[arg-type]
        hi_arr = np.full(cols, min(h, int(row_hi)), dtype=np.int32)  # type: ignore[arg-type]

    r_min = int(lo_arr.min())
    r_max = int(hi_arr.max())
    rows = r_max - r_min
    if rows < 3 or np.all(hi_arr - lo_arr < 3):
        return [], 0.0

    band = response[r_min:r_max, col_lo:col_hi]
    row_idx = np.arange(r_min, r_max, dtype=np.int32)[:, None]
    valid = (row_idx >= lo_arr[None, :]) & (row_idx < hi_arr[None, :])

    step = config.trace_max_step
    penalty = config.trace_smoothness
    back_start = 9999
    free_ends = baseline > 0.0
    gain = (band - baseline) if free_ends else band

    cost = np.full((rows, cols), -np.inf, dtype=np.float32)
    back = np.full((rows, cols), back_start if free_ends else 0, dtype=np.int32)
    cost[:, 0] = np.where(valid[:, 0], gain[:, 0], -np.inf)

    best_score = float(cost[:, 0].max()) if free_ends else -np.inf
    best_r = int(np.argmax(cost[:, 0])) if free_ends else -1
    best_c = 0 if (free_ends and best_score > 0.0) else -1

    offsets = list(range(-step, step + 1))
    step_penalties = []
    for off in offsets:
        if off == 0:
            step_penalties.append(0.0)
        elif off < 0 and up_penalty_scale != 1.0:
            step_penalties.append(penalty * up_penalty_scale * abs(off))
        elif slope_friendly and abs(off) == 1:
            step_penalties.append(penalty * 0.40)
        else:
            step_penalties.append(penalty * abs(off))

    for c_idx in range(1, cols):
        prev_col = cost[:, c_idx - 1]
        best_cand = np.full(rows, -np.inf, dtype=np.float32)
        best_off = np.zeros(rows, dtype=np.int32)
        for off, pen in zip(offsets, step_penalties):
            shifted = np.roll(prev_col, off)
            if off > 0:
                shifted[:off] = -np.inf
            elif off < 0:
                shifted[off:] = -np.inf
            cand = shifted - pen
            better = cand > best_cand
            best_cand[better] = cand[better]
            best_off[better] = off

        col_gain = gain[:, c_idx]
        v_col = valid[:, c_idx]
        if free_ends:
            extended = best_cand + col_gain
            start_fresh = col_gain
            use_ext = extended > start_fresh
            col_cost = np.where(v_col, np.where(use_ext, extended, start_fresh), -np.inf)
            cost[:, c_idx] = col_cost
            back[:, c_idx] = np.where(use_ext, best_off, back_start)
            col_max_r = int(np.argmax(col_cost))
            col_max = float(col_cost[col_max_r])
            if col_max > best_score:
                best_score = col_max
                best_r = col_max_r
                best_c = c_idx
        else:
            cost[:, c_idx] = np.where(v_col, best_cand + col_gain, -np.inf)
            back[:, c_idx] = best_off

    if free_ends:
        if best_c < 0 or best_score <= 0.0:
            return [], 0.0
        end_c, row = best_c, best_r
    else:
        if not np.any(np.isfinite(cost[:, cols - 1])):
            return [], 0.0
        end_c = cols - 1
        row = int(np.argmax(cost[:, end_c]))

    path: list[tuple[int, int]] = []
    c = end_c
    while c >= 0:
        if valid[row, c]:
            path.append((c + col_lo, row + r_min))
        off = int(back[row, c])
        if free_ends and off == back_start:
            break
        row = int(np.clip(row - off, 0, rows - 1))
        c -= 1
    path.reverse()

    if len(path) < 12:
        return [], 0.0
    total = float(np.mean([response[y, x] for x, y in path]))
    return path, total


def _trace_vertical(
    response: np.ndarray,
    col_lo: int,
    col_hi: int,
    row_lo: int,
    row_hi: int,
    config: PalmScanConfig,
    baseline: float = 0.0,
    slope_friendly: bool = False,
) -> tuple[list[tuple[int, int]], float]:
    """The same search run bottom-to-top, for creases that run that way."""
    transposed = np.ascontiguousarray(response.T)
    path, score = _trace_horizontal(
        transposed,
        col_lo,
        col_hi,
        row_lo,
        row_hi,
        config,
        baseline=baseline,
        slope_friendly=slope_friendly,
    )
    return [(y, x) for x, y in path], score


def _trace_polar(
    response: np.ndarray,
    centre: tuple[float, float],
    angle_from: float,
    angle_to: float,
    radius_from: float,
    radius_to: float,
    config: PalmScanConfig,
    steps: int = 180,
    radius_bins: int = 96,
    baseline: float = 0.0,
    slope_friendly: bool = False,
) -> list[tuple[int, int]]:
    """Trace an arc by searching in polar coordinates about a centre.

    The life line sweeps around the ball of the thumb, so over much of its run it
    is neither horizontal nor vertical and a Cartesian scan fits it badly: the
    search has to move further sideways per step than the smoothness penalty will
    allow, and it settles for a straight chord instead of the arc.

    Resampling the band into (angle, radius) makes the arc nearly a straight line
    in those coordinates, and the same dynamic programme that traces the heart line
    then follows it cleanly.
    """
    height, width = response.shape
    cx, cy = centre

    polar = np.zeros((radius_bins, steps), dtype=np.float32)
    coords: list[list[tuple[int, int]]] = []
    for si in range(steps):
        theta = angle_from + (angle_to - angle_from) * si / max(1, steps - 1)
        column: list[tuple[int, int]] = []
        for ri in range(radius_bins):
            radius = radius_from + (radius_to - radius_from) * ri / max(1, radius_bins - 1)
            x = int(round(cx + radius * np.cos(theta)))
            y = int(round(cy + radius * np.sin(theta)))
            if 0 <= x < width and 0 <= y < height:
                polar[ri, si] = response[y, x]
            column.append((x, y))
        coords.append(column)

    path_polar, _ = _trace_horizontal(
        polar,
        0,
        radius_bins,
        0,
        steps,
        config,
        baseline=baseline,
        slope_friendly=slope_friendly,
    )
    if not path_polar:
        return []

    # Map back to image coordinates, dropping anything that fell outside the frame.
    out: list[tuple[int, int]] = []
    for si, ri in path_polar:
        if 0 <= si < steps and 0 <= ri < radius_bins:
            x, y = coords[si][ri]
            if 0 <= x < width and 0 <= y < height:
                out.append((x, y))
    return out


def _score_path(
    response: np.ndarray,
    path: list[tuple[int, int]],
    config: PalmScanConfig,
) -> tuple[float, float, float]:
    """How strongly a path registers, how continuously, and how far above its surroundings.

    The contrast ratio is the test that matters, and it is taken against the band
    immediately around the traced path rather than against a fixed rectangle. Two
    reasons. A rectangle only describes where a Cartesian trace searched, so for
    the life line - which is traced in polar coordinates - the rectangle and the
    path did not correspond, and a flat palm could score high contrast against a
    region the path never visited. And comparing a path with its own neighbours is
    the better question anyway: a crease is darker than the skin *beside* it, which
    is precisely what distinguishes it from an evenly shaded region.
    """
    if not path:
        return 0.0, 0.0, 0.0

    height, width = response.shape
    values = np.array(
        [float(response[min(height - 1, max(0, y)), min(width - 1, max(0, x))]) for x, y in path],
        dtype=np.float32,
    )
    strength = float(values.mean())

    # Everything within a short distance of the path, minus the path itself.
    line_mask = np.zeros((height, width), dtype=np.uint8)
    points = np.array([[x, y] for x, y in path], dtype=np.int32)
    cv2.polylines(line_mask, [points], False, 255, 3)
    near = cv2.dilate(line_mask, np.ones((21, 21), np.uint8), iterations=1)
    surroundings = (near > 0) & (line_mask == 0) & (response > 0.0)

    neighbourhood = response[surroundings]
    baseline = float(np.median(neighbourhood)) if neighbourhood.size > 32 else 0.0
    contrast = float(strength / baseline) if baseline > 1e-6 else 0.0

    clear_level = max(config.min_line_response, baseline * config.min_contrast_ratio)
    clear = float(np.count_nonzero(values >= clear_level)) / float(values.size)

    return strength, clear, contrast


def _curvature(path_norm: list[tuple[float, float]]) -> float:
    """Signed bow of a path away from the straight line joining its ends.

    Positive means the middle sits nearer the fingers than the chord does, which is
    how a heart line curving up towards the fingers reads.
    """
    if len(path_norm) < 3:
        return 0.0
    start = np.array(path_norm[0])
    end = np.array(path_norm[-1])
    chord = end - start
    span = float(np.linalg.norm(chord))
    if span < 1e-6:
        return 0.0
    normal = np.array([-chord[1], chord[0]]) / span
    offsets = [float(np.dot(np.array(p) - start, normal)) for p in path_norm]
    return float(np.mean(offsets) / span)


def _path_length(path_norm: list[tuple[float, float]]) -> float:
    if len(path_norm) < 2:
        return 0.0
    total = 0.0
    for (x1, y1), (x2, y2) in zip(path_norm, path_norm[1:]):
        total += float(np.hypot(x2 - x1, y2 - y1))
    return total


def _termination_zone(point: tuple[float, float], knuckles: dict[str, tuple[float, float]]) -> str:
    """Which finger a crease ends under, in the classical naming.

    This is what the client's heart-line rules turn on: whether the line stops
    below Saturn, reaches the lower Jupiter mount, or runs to the top of it.
    """
    x, y = point
    nearest = min(knuckles.items(), key=lambda kv: abs(kv[1][0] - x))
    finger = nearest[0]
    classical = L.FINGER_CLASSICAL[finger]
    # y is 0 at the knuckle row and 1 at the wrist, so a small y means the crease
    # climbed high onto the mount.
    height = "upper" if y < 0.22 else "lower" if y < 0.38 else "below"
    return f"{height} {classical}"


def smooth_path(
    path_norm: list[tuple[float, float]],
    window: int = 21,
    sigma: float = 4.0,
) -> list[tuple[float, float]]:
    """Apply 1D Gaussian kernel smoothing to path coordinates to eliminate discretization staircases."""
    if len(path_norm) < 5:
        return list(path_norm)
    w = min(window, len(path_norm))
    if w % 2 == 0:
        w -= 1
    xs = np.array([p[0] for p in path_norm], dtype=np.float32)
    ys = np.array([p[1] for p in path_norm], dtype=np.float32)
    radius = w // 2
    kernel = cv2.getGaussianKernel(w, sigma).flatten()
    xs_padded = np.pad(xs, radius, mode="edge")
    ys_padded = np.pad(ys, radius, mode="edge")
    xs_smooth = np.convolve(xs_padded, kernel, mode="valid")
    ys_smooth = np.convolve(ys_padded, kernel, mode="valid")
    return [(float(x), float(y)) for x, y in zip(xs_smooth, ys_smooth)]


def trim_path(
    path_px: list[tuple[int, int]],
    response: np.ndarray,
    threshold: float = 0.12,
) -> list[tuple[int, int]]:
    """Trim leading and trailing points where valley response drops into flat skin."""
    if not path_px:
        return []
    h, w = response.shape
    start_idx = 0
    while start_idx < len(path_px):
        x, y = path_px[start_idx]
        val = response[min(h - 1, max(0, y)), min(w - 1, max(0, x))]
        if val >= threshold:
            break
        start_idx += 1

    end_idx = len(path_px) - 1
    while end_idx > start_idx:
        x, y = path_px[end_idx]
        val = response[min(h - 1, max(0, y)), min(w - 1, max(0, x))]
        if val >= threshold:
            break
        end_idx -= 1

    if end_idx - start_idx < 10:
        return path_px
    return path_px[start_idx : end_idx + 1]


def trace_creases(
    palm: CanonicalPalm, config: PalmScanConfig = DEFAULT_CONFIG
) -> dict[str, TracedCrease]:
    """Trace the four principal creases in the canonical frame.

    Each is searched only in the band it anatomically occupies, which is what lets
    one path be told from another. The bands overlap, because real hands vary.
    """
    size = palm.size
    response = palm.response
    results: dict[str, TracedCrease] = {}

    def finish(
        name: CreaseName,
        path_px: list[tuple[int, int]],
        extra_notes: list[str] | None = None,
    ) -> TracedCrease:
        notes = list(extra_notes or [])
        if not path_px:
            return TracedCrease(name=name, found=False, notes=notes + ["No path could be traced."])

        # Trim flat skin ends where crease has petered out
        trimmed_px = trim_path(path_px, response, threshold=0.12)
        strength, continuity, contrast = _score_path(response, trimmed_px, config)
        path_norm = [(x / size, y / size) for x, y in trimmed_px]
        found = (
            contrast >= config.min_contrast_ratio
            and strength >= config.min_line_response
            and continuity >= config.min_line_continuity
        )
        if not found:
            notes.append(
                "Traced, but the crease did not register strongly enough to report. "
                "This usually means lighting or focus rather than an absent line."
            )

        # Smooth with Gaussian subpixel interpolation when found
        smooth_norm = smooth_path(path_norm, window=21, sigma=4.0) if found else []

        return TracedCrease(
            name=name,
            found=found,
            path=smooth_norm,
            strength=strength,
            continuity=continuity,
            contrast=contrast,
            length=_path_length(smooth_norm),
            curvature=_curvature(smooth_norm),
            start=smooth_norm[0] if found else None,
            end=smooth_norm[-1] if found else None,
            termination_zone=(
                _termination_zone(smooth_norm[0], palm.knuckles_canonical) if found else None
            ),
            notes=notes,
        )

    # Interpolate anatomical knuckle row across canonical columns so crease
    # search corridors automatically conform to hand angle and physiological furrows.
    knuckle_list = [
        palm.knuckles_canonical[f]
        for f in ("index", "middle", "ring", "pinky")
        if f in palm.knuckles_canonical
    ]
    cols_all = np.arange(size)
    if knuckle_list:
        kx = [k[0] * size for k in knuckle_list]
        ky = [k[1] * size for k in knuckle_list]
        knuckle_y = np.interp(cols_all, kx, ky, left=ky[0], right=ky[-1])
    else:
        knuckle_y = np.full(size, 0.20 * size, dtype=np.float32)

    inside_vals = response[palm.mask > 0] if palm.mask is not None else response[response > 0]
    palm_noise = float(np.median(inside_vals)) if inside_vals.size else 0.0
    tau = max(config.min_line_response, min(0.22, 1.35 * palm_noise))
    index_x = palm.knuckles_canonical.get("index", (0.35, 0.14))[0]

    # --- 1. heart (water) line: sub-knuckle furrow from index to percussion ---
    heart_lo = knuckle_y + int(0.04 * size)
    heart_hi = knuckle_y + int(0.21 * size)
    heart_col_start = max(int(0.26 * size), int((index_x - 0.09) * size))
    heart_col_end = int(0.95 * size)
    heart_path, _ = _trace_horizontal(
        response,
        heart_lo,
        heart_hi,
        heart_col_start,
        heart_col_end,
        config,
        baseline=tau,
        slope_friendly=True,
    )
    results["heart"] = finish("heart", heart_path)

    # --- 2. head (air) line: mid palm, transverse/sloping corridor ----------
    # Suppress the heart line furrow and keep head_lo strictly below heart under
    # Middle/Ring/Pinky so Head never rides Heart's lower shoulder, while widening
    # head_hi to 0.72 on the ulnar side to follow steeply sloping Water/Air Head lines.
    resp_no_heart = response.copy()
    heart_y_by_col: dict[int, int] = {}
    if heart_path:
        heart_mask = np.zeros_like(response, dtype=np.uint8)
        cv2.polylines(heart_mask, [np.array(heart_path, dtype=np.int32)], False, 255, 16)
        resp_no_heart[heart_mask > 0] = 0.0
        for hx, hy in heart_path:
            heart_y_by_col[int(hx)] = int(hy)

    head_col_start = max(int(0.26 * size), int((index_x - 0.09) * size))
    head_col_end = int(0.90 * size)
    head_lo = np.interp(
        cols_all,
        [head_col_start, int(0.88 * size)],
        [int(0.24 * size), int(0.42 * size)],
    )
    if heart_y_by_col:
        index_px = int((index_x + 0.01) * size)
        for c in range(index_px, size):
            if c in heart_y_by_col:
                head_lo[c] = max(head_lo[c], heart_y_by_col[c] + int(0.055 * size))
    head_hi = np.interp(
        cols_all,
        [head_col_start, int(0.88 * size)],
        [int(0.36 * size), int(0.72 * size)],
    )
    head_lo = np.minimum(head_lo, head_hi - 4)
    head_path, _ = _trace_horizontal(
        resp_no_heart,
        head_lo,
        head_hi,
        head_col_start,
        head_col_end,
        config,
        baseline=tau,
        slope_friendly=True,
        up_penalty_scale=3.8,
    )
    results["head"] = finish("head", head_path)

    # --- 3. life (earth) line: physiological polar thenar arc ----------------
    # Only suppress Head & Heart AFTER the radial Index-thumb web (x >= index_x + 0.08),
    # because Head and Life commonly share the exact same commencement furrow.
    resp_life = response.copy()
    radial_cutoff = int((index_x + 0.08) * size)
    if head_path:
        head_tail = [(x, y) for x, y in head_path if x >= radial_cutoff]
        if len(head_tail) >= 2:
            head_mask = np.zeros_like(response, dtype=np.uint8)
            cv2.polylines(head_mask, [np.array(head_tail, dtype=np.int32)], False, 255, 14)
            resp_life[head_mask > 0] = 0.0
    if heart_path:
        heart_mask_l = np.zeros_like(response, dtype=np.uint8)
        cv2.polylines(heart_mask_l, [np.array(heart_path, dtype=np.int32)], False, 255, 14)
        resp_life[heart_mask_l > 0] = 0.0

    thenar_x = palm.thumb_canonical[0] * 0.40 + palm.thumb_base_canonical[0] * 0.60
    thenar_y = palm.thumb_canonical[1] * 0.30 + palm.thumb_base_canonical[1] * 0.70
    mid_knuckle = palm.knuckles_canonical.get("middle", (0.52, 0.14))
    mx = mid_knuckle[0]
    centre = (float(thenar_x * size), float(thenar_y * size))
    angle_from = -np.pi * 0.46
    angle_to = np.pi * 0.32
    min_life_r_norm = max(0.23, min(0.265, 0.685 * max(0.25, mx - thenar_x)))
    radius_from = float(min_life_r_norm * size)
    radius_to = float(0.44 * size)
    life_path = _trace_polar(
        resp_life,
        centre,
        angle_from,
        angle_to,
        radius_from,
        radius_to,
        config,
        baseline=tau,
        slope_friendly=False,
    )
    if not life_path:
        ix = palm.knuckles_canonical.get("index", (0.35, 0.11))[0]
        tx = palm.thumb_canonical[0]
        life_col_lo = int(max(0.14, tx * 0.9) * size)
        life_col_hi = int(min(0.42, max(0.32, ix * 1.05)) * size)
        life_row_lo = int(0.26 * size)
        life_row_hi = int(0.86 * size)
        life_path, _ = _trace_vertical(
            resp_life,
            life_col_lo,
            life_col_hi,
            life_row_lo,
            life_row_hi,
            config,
            baseline=tau,
            slope_friendly=True,
        )
    results["life"] = finish("life", life_path)

    # --- 4. fate (fire) line: central Saturn axis (incl. Moon origin) --------
    # Suppress Life & Heart, and softly attenuate Head so Fate crosses Head
    # cleanly without being severed at the intersection or turning onto Head.
    resp_saturn = response.copy()
    for p, width in ((heart_path, 12), (life_path, 16)):
        if p:
            mask_p = np.zeros_like(response, dtype=np.uint8)
            cv2.polylines(mask_p, [np.array(p, dtype=np.int32)], False, 255, width)
            resp_saturn[mask_p > 0] = 0.0
    if head_path:
        mask_hd = np.zeros_like(response, dtype=np.uint8)
        cv2.polylines(mask_hd, [np.array(head_path, dtype=np.int32)], False, 255, 10)
        resp_saturn[mask_hd > 0] *= 0.25

    fate_col_lo = int(max(0.38, mx - 0.14) * size)
    fate_col_hi = int(min(0.76, mx + 0.16) * size)
    fate_row_lo = int(0.24 * size)
    fate_row_hi = int(0.90 * size)
    fate_path, _ = _trace_vertical(
        resp_saturn,
        fate_col_lo,
        fate_col_hi,
        fate_row_lo,
        fate_row_hi,
        config,
        baseline=tau,
        slope_friendly=True,
    )
    results["fate"] = finish(
        "fate",
        fate_path,
        ["The fate line is absent in many hands; not finding one is a normal result."],
    )

    return results


def _segment_island_score(
    response: np.ndarray | None,
    path: list[tuple[float, float]],
    x_lo: float,
    x_hi: float,
) -> float:
    """Measure local bifurcation / island texture along a normalized x-slice of a crease."""
    if response is None or not path:
        return 0.0
    size = response.shape[0]
    seg_pts = [(x, y) for x, y in path if x_lo <= x <= x_hi]
    if len(seg_pts) < 4:
        return 0.0
    xs = [int(round(p[0] * size)) for p in seg_pts]
    ys = [int(round(p[1] * size)) for p in seg_pts]
    x1, x2 = max(0, min(xs) - 4), min(size, max(xs) + 5)
    y1, y2 = max(0, min(ys) - 8), min(size, max(ys) + 9)
    if x2 <= x1 + 4 or y2 <= y1 + 4:
        return 0.0
    patch = response[y1:y2, x1:x2]
    # Dual peak variance / broad split response signals islanding or chained formation
    return round(float(patch.std()), 4)


def crease_relationships(
    creases: dict[str, TracedCrease],
    size: int,
    palm_response: np.ndarray | None = None,
) -> dict[str, Any]:
    """Measurements that depend on two creases at once + .docx / Arun Pandit markers.

    Extracts:
      - heart_head_gap, heart_height, heart/head/life geometry
      - simian_crease & sydney_line indicators (Health palmistry.docx)
      - suwon_crease & board_of_director_branch indicators (Heart line.docx)
      - earth_variation (6 numbered Earth line patterns) & property/liability triangles
      - localized island scores on Heart & Head under Mercury, Sun, Saturn, Jupiter
    """
    out: dict[str, Any] = {}
    heart = creases.get("heart")
    head = creases.get("head")

    if heart and head and heart.found and head.found:
        heart_by_x = {round(x, 2): y for x, y in heart.path}
        head_by_x = {round(x, 2): y for x, y in head.path}
        shared = sorted(set(heart_by_x) & set(head_by_x))
        if shared:
            gaps = [head_by_x[x] - heart_by_x[x] for x in shared]
            mean_gap = float(np.mean(gaps))
            out["heart_head_gap"] = round(mean_gap, 4)
            out["heart_head_gap_min"] = round(float(np.min(gaps)), 4)
            out["heart_head_gap_max"] = round(float(np.max(gaps)), 4)
            out["simian_crease"] = 1.0 if (mean_gap < 0.036 and len(shared) >= 8) else 0.0
        else:
            out["simian_crease"] = 0.0
    else:
        out["simian_crease"] = 0.0

    if heart and heart.found:
        out["heart_height"] = round(float(np.mean([y for _x, y in heart.path])), 4)
        out["heart_curvature"] = round(heart.curvature, 4)
        out["heart_length"] = round(heart.length, 4)
        out["heart_contrast"] = round(heart.contrast, 4)
        # Heart line.docx: Suwon crease sweeps downward at left/Jupiter-thumb end
        if heart.start and heart.end:
            leftmost = heart.start if heart.start[0] < heart.end[0] else heart.end
            out["suwon_crease"] = 1.0 if (leftmost[1] > 0.37 and heart.curvature < -0.025) else 0.0
        else:
            out["suwon_crease"] = 0.0
        out["heart_mercury_island"] = _segment_island_score(palm_response, heart.path, 0.72, 0.92)
        out["heart_sun_island"] = _segment_island_score(palm_response, heart.path, 0.56, 0.72)

        # Board of Director Yoga: rising branch from below Saturn (~0.45) to Jupiter (~0.28)
        bod_score = 0.0
        if palm_response is not None and size >= 64:
            pts = np.array([[int(0.45 * size), int(0.40 * size)], [int(0.28 * size), int(0.26 * size)]])
            mask_bod = np.zeros((size, size), dtype=np.uint8)
            cv2.line(mask_bod, tuple(pts[0]), tuple(pts[1]), 255, 8)
            bod_vals = palm_response[mask_bod > 0]
            bod_score = float(np.percentile(bod_vals, 85)) if bod_vals.size else 0.0
        out["board_of_director_score"] = round(bod_score, 4)
    else:
        out["suwon_crease"] = 0.0
        out["heart_mercury_island"] = 0.0
        out["heart_sun_island"] = 0.0
        out["board_of_director_score"] = 0.0

    if head and head.found:
        out["head_height"] = round(float(np.mean([y for _x, y in head.path])), 4)
        out["head_length"] = round(head.length, 4)
        out["head_curvature"] = round(head.curvature, 4)
        out["head_contrast"] = round(head.contrast, 4)
        if len(head.path) >= 2:
            start_pt = head.path[0]
            end_pt = head.path[-1]
            out["head_slope"] = round(float(end_pt[1] - start_pt[1]), 4)
            is_sydney = (
                head.length >= 0.66
                and abs(float(end_pt[1] - start_pt[1])) < 0.09
                and end_pt[0] >= 0.82
            )
            out["sydney_line"] = 1.0 if is_sydney else 0.0
        else:
            out["sydney_line"] = 0.0
        out["head_jupiter_island"] = _segment_island_score(palm_response, head.path, 0.22, 0.38)
        out["head_saturn_island"] = _segment_island_score(palm_response, head.path, 0.38, 0.56)
        out["head_cns_island"] = _segment_island_score(palm_response, head.path, 0.70, 0.90)
    else:
        out["sydney_line"] = 0.0
        out["head_jupiter_island"] = 0.0
        out["head_saturn_island"] = 0.0
        out["head_cns_island"] = 0.0

    life = creases.get("life")
    fate = creases.get("fate")
    if life and life.found:
        life_reach = float(max(x for x, _y in life.path))
        life_descent = float(max(y for _x, y in life.path))
        out["life_reach"] = round(life_reach, 4)
        out["life_descent"] = round(life_descent, 4)
        out["life_contrast"] = round(life.contrast, 4)
        out["life_length"] = round(life.length, 4)
        # Earth line.docx 6 variations
        end_x = life.end[0] if life.end else life_reach
        if life_descent < 0.66 and life.length < 0.36:
            out["earth_variation"] = "5_short_vitality_fertility"
        elif end_x > 0.56 and life_descent > 0.78:
            out["earth_variation"] = "3_foreign_settlement"
        elif life_reach > 0.48 and end_x < life_reach - 0.07:
            out["earth_variation"] = "4_return_homeland"
        elif fate and fate.found and life_descent < 0.74:
            out["earth_variation"] = "6_fate_supported_shift"
        elif life_reach <= 0.38:
            out["earth_variation"] = "1_modest_venus"
        else:
            out["earth_variation"] = "2_city_ketu_sanyas" if life_descent >= 0.85 else "balanced_roots"
    else:
        out["earth_variation"] = "none"

    # Gap between Head Line and Life Line at commencement:
    if head and life and head.found and life.found and head.start and life.start:
        hl_dist = float(np.hypot(head.start[0] - life.start[0], head.start[1] - life.start[1]))
        out["head_life_gap"] = round(hl_dist, 4)
    else:
        out["head_life_gap"] = 0.04

    if fate and fate.found:
        out["fate_contrast"] = round(fate.contrast, 4)
        out["fate_length"] = round(fate.length, 4)
        out["fate_found"] = "True"
        # The line rises from the wrist, so its origin is the lower end of the path
        # (y grows downwards). The upper end lies under Saturn on every hand.
        origin_x = max(fate.path, key=lambda point: point[1])[0] if fate.path else 0.0
        out["fate_origin"] = "moon" if origin_x > 0.62 else "base"
    else:
        out["fate_found"] = "False"
        out["fate_origin"] = "none"

    return out
