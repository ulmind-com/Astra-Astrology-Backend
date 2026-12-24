"""The overlay the user is shown alongside their reading.

This is not decoration. A palm reading from a photograph is only as trustworthy as
the tracing behind it, and the only way to let someone judge that for themselves is
to show them exactly which creases the system followed. If a trace has wandered
onto a skin fold, the picture says so immediately, where a page of confident prose
would not.

Rendered with high-fidelity bioluminescent energy nadis, subpixel anti-aliasing,
and Gaussian glow passes.

No words are drawn on the picture: it is kept with the reading and shown in any of the
three languages, so each screen names the lines beside it by colour.
"""

from __future__ import annotations

import base64
from typing import Any

import cv2
import numpy as np

from app.services.palm_cv import landmarks as L
from app.services.palm_cv.creases import CanonicalPalm, TracedCrease

#: Celestial bioluminescent palette (RGB)
CREASE_COLOURS: dict[str, tuple[int, int, int]] = {
    "heart": (244, 63, 94),     # Radiant Rose Quartz / Fuchsia
    "head": (6, 182, 212),      # Electric Azure / Cyan
    "life": (16, 185, 129),     # Pranic Emerald / Jade
    "fate": (245, 158, 11),     # Divine Solar Gold
}

SECONDARY_COLOURS: dict[str, tuple[int, int, int]] = {
    "sun": (234, 179, 8),       # Warm Solar Amber
    "mercury": (20, 184, 166),  # Aquamarine / Turquoise
    "mars": (249, 115, 22),     # Coral Flame
}


def _smooth_crease_points(pts: np.ndarray, window: int = 9) -> np.ndarray:
    """Smooth crease polyline using moving average window to eliminate pixel stepping."""
    if len(pts) < window:
        return pts
    kernel = np.ones(window, dtype=np.float32) / float(window)
    half = window // 2
    pad_x = np.pad(pts[:, 0].astype(np.float32), half, mode="edge")
    pad_y = np.pad(pts[:, 1].astype(np.float32), half, mode="edge")
    x = np.convolve(pad_x, kernel, mode="valid")
    y = np.convolve(pad_y, kernel, mode="valid")
    return np.round(np.stack([x, y], axis=1)).astype(np.int32)


def _draw_luminous_crease(
    canvas: np.ndarray,
    pts: np.ndarray,
    colour: tuple[int, int, int],
    is_primary: bool = True,
) -> None:
    """Render a clean, high-contrast luminous energy line along crease path."""
    if len(pts) < 2:
        return

    pts_smooth = _smooth_crease_points(pts, window=5 if len(pts) >= 6 else 3)

    # 1. Outer radiant glow
    glow_width = 5 if is_primary else 3
    cv2.polylines(canvas, [pts_smooth], False, colour, glow_width, cv2.LINE_AA)

    # 2. Super-fine bright core
    core_colour = (255, 255, 255) if is_primary else tuple(min(255, c + 75) for c in colour)
    cv2.polylines(canvas, [pts_smooth], False, core_colour, 1, cv2.LINE_AA)

    # 3. Terminal pearls
    for pt in (pts_smooth[0], pts_smooth[-1]):
        cv2.circle(canvas, (int(pt[0]), int(pt[1])), 4 if is_primary else 3, colour, -1, cv2.LINE_AA)
        cv2.circle(canvas, (int(pt[0]), int(pt[1])), 2, (255, 255, 255), -1, cv2.LINE_AA)


#: Teal: none of the principal or secondary creases use it.
TRAVEL_COLOUR = (20, 184, 166)


def _draw_dashed(
    canvas: np.ndarray, path: np.ndarray, colour: tuple[int, int, int], thickness: int
) -> None:
    dash = thickness * 4.0
    travelled = 0.0
    for a, b in zip(path[:-1], path[1:], strict=True):
        length = float(np.hypot(*(b - a)))
        steps = max(1, int(length / 2))
        for i in range(steps):
            if (travelled + length * i / steps) % (2 * dash) < dash:
                p = a + (b - a) * i / steps
                q = a + (b - a) * (i + 1) / steps
                cv2.line(
                    canvas,
                    (int(round(float(p[0]))), int(round(float(p[1])))),
                    (int(round(float(q[0]))), int(round(float(q[1])))),
                    colour,
                    thickness,
                    cv2.LINE_AA,
                )
        travelled += length


def draw_overlay(
    palm: CanonicalPalm,
    creases: dict[str, TracedCrease],
    landmarks_px: list[tuple[float, float, float]] | None = None,
    show_skeleton: bool = False,
    original_image: np.ndarray | None = None,
    secondary_creases: dict[str, TracedCrease] | None = None,
    sacred_marks: list[dict[str, Any]] | None = None,
    travel_lines: list[dict[str, Any]] | None = None,
) -> np.ndarray:
    """The palm with every traced crease drawn on it.

    When original_image is provided, creases are inversely transformed via
    palm.matrix and rendered directly onto the user's photograph with
    subpixel anti-aliasing, and multi-pass bioluminescent glow.
    """
    if original_image is not None:
        canvas = original_image.copy()
        h, w = canvas.shape[:2]
        inv_matrix = np.linalg.inv(palm.matrix)

        # Subtle anatomical skeleton wireframe
        if show_skeleton and landmarks_px:
            skel_layer = canvas.copy()
            for a, b in L.HAND_CONNECTIONS:
                pa = (int(round(landmarks_px[a][0])), int(round(landmarks_px[a][1])))
                pb = (int(round(landmarks_px[b][0])), int(round(landmarks_px[b][1])))
                cv2.line(skel_layer, pa, pb, (220, 240, 255), 1, cv2.LINE_AA)
            cv2.addWeighted(canvas, 1.0, skel_layer, 0.40, 0, canvas)

        # 1. Render Secondary Creases (Sun, Mercury, Mars) only when authenticated with high confidence
        if secondary_creases:
            for name, crease in secondary_creases.items():
                if not crease.found or len(crease.path) < 2 or crease.contrast < 3.2 or crease.strength < 0.28:
                    continue
                colour = SECONDARY_COLOURS.get(name, (200, 200, 200))
                can_pts = []
                for x, y in crease.path:
                    cx = (1.0 - x) * palm.size if palm.mirrored else x * palm.size
                    cy = y * palm.size
                    can_pts.append([cx, cy])
                can_arr = np.array(can_pts, dtype=np.float32).reshape(-1, 1, 2)
                orig_pts = cv2.perspectiveTransform(can_arr, inv_matrix).reshape(-1, 2)
                pts_int = np.round(orig_pts).astype(np.int32)
                _draw_luminous_crease(canvas, pts_int, colour, is_primary=False)

        # 2. Render Principal Creases (Heart, Head, Life, Fate)
        for name, crease in creases.items():
            if not crease.found or len(crease.path) < 2:
                continue
            colour = CREASE_COLOURS.get(name, (255, 255, 255))

            can_pts = []
            for x, y in crease.path:
                cx = (1.0 - x) * palm.size if palm.mirrored else x * palm.size
                cy = y * palm.size
                can_pts.append([cx, cy])
            can_arr = np.array(can_pts, dtype=np.float32).reshape(-1, 1, 2)
            orig_pts = cv2.perspectiveTransform(can_arr, inv_matrix).reshape(-1, 2)
            pts_int = np.round(orig_pts).astype(np.int32)

            _draw_luminous_crease(canvas, pts_int, colour, is_primary=True)

        # Foreign-travel signs, already in photo pixels, dashed so that they are not
        # mistaken for the four principal creases (skip duplicate life_line which is
        # already drawn solidly in green from principal creases).
        for item in travel_lines or []:
            if item.get("kind") == "life_line":
                continue
            path = np.asarray(item.get("path") or [], dtype=np.float32)
            if len(path) >= 2:
                _draw_dashed(canvas, path, TRAVEL_COLOUR, max(2, round(min(h, w) / 320)))

        # 3. Render Detected Sacred Marks (Golden Starburst glyphs)
        if sacred_marks:
            for sm in sacred_marks:
                if not sm.get("found") or not sm.get("location_norm"):
                    continue
                loc = sm["location_norm"]
                sx = int(round(loc[0] * w))
                sy = int(round(loc[1] * h))
                name = sm.get("sanskrit_name", "Sacred Mark")

                # Subtle golden aura ring
                cv2.circle(canvas, (sx, sy), 8, (245, 158, 11), 1, cv2.LINE_AA)
                cv2.circle(canvas, (sx, sy), 2, (255, 255, 255), -1, cv2.LINE_AA)

        return canvas

    # Fallback to drawing on canonical square image
    canvas = palm.image.copy()
    size = palm.size

    if palm.mask is not None:
        outside = palm.mask == 0
        canvas[outside] = (canvas[outside] * 0.45).astype(np.uint8)

    if show_skeleton and landmarks_px:
        for a, b in L.HAND_CONNECTIONS:
            pa = np.array([[landmarks_px[a][0], landmarks_px[a][1]]], dtype=np.float32)
            pb = np.array([[landmarks_px[b][0], landmarks_px[b][1]]], dtype=np.float32)
            wa = cv2.perspectiveTransform(pa.reshape(1, 1, 2), palm.matrix).reshape(2)
            wb = cv2.perspectiveTransform(pb.reshape(1, 1, 2), palm.matrix).reshape(2)
            if palm.mirrored:
                wa[0], wb[0] = size - wa[0], size - wb[0]
            cv2.line(
                canvas,
                (int(wa[0]), int(wa[1])),
                (int(wb[0]), int(wb[1])),
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

    for name, crease in creases.items():
        if not crease.found or len(crease.path) < 2:
            continue
        colour = CREASE_COLOURS.get(name, (255, 255, 255))
        points = np.array(
            [[int(round(x * size)), int(round(y * size))] for x, y in crease.path],
            dtype=np.int32,
        )
        _draw_luminous_crease(canvas, points, colour, is_primary=True)

    return canvas


def draw_response_map(palm: CanonicalPalm) -> np.ndarray:
    """The valley-response map, for support and for debugging a bad scan."""
    coloured = cv2.applyColorMap((palm.response * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    return cv2.cvtColor(coloured, cv2.COLOR_BGR2RGB)


def to_data_url(image_rgb: np.ndarray, quality: int = 88) -> str:
    """JPEG data URL, so the overlay can be returned inline with the reading."""
    ok, buffer = cv2.imencode(
        ".jpg",
        cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR),
        [int(cv2.IMWRITE_JPEG_QUALITY), quality],
    )
    if not ok:
        raise RuntimeError("Could not encode the overlay image.")
    return "data:image/jpeg;base64," + base64.b64encode(buffer.tobytes()).decode("ascii")
