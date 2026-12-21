"""Generate royal maroon-gold Kundli PDF background, corner filigree, and deity assets."""

from __future__ import annotations

import math
import os
from collections import deque

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFilter

BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BACKEND_ROOT, "app", "assets", "kundli_template")
FONT_DIR = os.path.join(BACKEND_ROOT, "app", "assets", "fonts")

SRC_GANESHA = "/Users/samiran/.gemini/antigravity/brain/e4dd8761-cbd9-4977-8f86-a77cadbcdf8e/ganesha_kundli_writing_1797860255658.jpg"
SRC_SARASWATI = "/Users/samiran/.gemini/antigravity/brain/e4dd8761-cbd9-4977-8f86-a77cadbcdf8e/goddess_saraswati_panjika_illustration_1797860197018.jpg"


def cutout_cream_background(src_path: str, dst_path: str, max_dim: int = 420) -> None:
    """Flood-fill remove uniform cream background from edges with smooth alpha feathering."""
    img = Image.open(src_path).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    h, w = arr.shape[:2]

    # Sample border median color as background reference
    border = np.concatenate([arr[0, :, :3], arr[-1, :, :3], arr[:, 0, :3], arr[:, -1, :3]], axis=0)
    bg_rgb = np.median(border, axis=0)

    rgb = arr[:, :, :3].astype(np.float32)
    dist = np.linalg.norm(rgb - bg_rgb[None, None, :], axis=2)

    visited = np.zeros((h, w), dtype=bool)
    bg_mask = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if dist[y, x] < 38.0 and not visited[y, x]:
                visited[y, x] = True
                bg_mask[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if dist[y, x] < 38.0 and not visited[y, x]:
                visited[y, x] = True
                bg_mask[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                visited[ny, nx] = True
                if dist[ny, nx] < 36.0:
                    bg_mask[ny, nx] = True
                    q.append((ny, nx))

    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)
    # Feather edge 1px for anti-aliased blending onto parchment
    alpha_img = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.8))
    arr[:, :, 3] = np.minimum(alpha, np.array(alpha_img))

    out = Image.fromarray(arr, mode="RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    out.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    out.save(dst_path, "PNG", optimize=True)


def render_glyph_png(char_html: str, out_path: str, size: int = 256, color_hex: str = "#7A1919") -> None:
    """Render a crisp Unicode glyph via PyMuPDF HarfBuzz + NotoSansDevanagari to RGBA PNG with safe margin."""
    canvas_s = int(size * 1.5)
    doc = pymupdf.open()
    page = doc.new_page(width=canvas_s, height=canvas_s)
    archive = pymupdf.Archive(FONT_DIR)
    css = f"""
    @font-face {{ font-family: 'Deva'; src: url(NotoSansDevanagari-Bold.ttf); font-weight: 700; }}
    body {{ margin:0; padding:0; font-family:'Deva', sans-serif; color:{color_hex}; }}
    """
    pad = int(canvas_s * 0.16)
    html = (
        f"<div style='width:{canvas_s}px;padding-top:{pad}px;text-align:center;"
        f"font-size:{int(size*0.62)}px;line-height:1.15;'>{char_html}</div>"
    )
    page.insert_htmlbox(pymupdf.Rect(0, 0, canvas_s, canvas_s), html, css=css, archive=archive)
    pix = page.get_pixmap(alpha=True, matrix=pymupdf.Matrix(2, 2))
    img = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    img.thumbnail((size, size), Image.Resampling.LANCZOS)
    img.save(out_path, "PNG", optimize=True)
    doc.close()


def render_swastika_png(out_path: str, size: int = 256) -> None:
    """Render traditional auspicious curved Hindu Swastika with 4 dots in deep maroon + gold trim."""
    s = size * 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    maroon = (128, 22, 22, 255)
    c = s // 2
    arm = int(s * 0.30)
    hook = int(s * 0.28)
    w = max(12, int(s * 0.085))

    # Central cross
    d.line([(c - arm, c), (c + arm, c)], fill=maroon, width=w)
    d.line([(c, c - arm), (c, c + arm)], fill=maroon, width=w)
    # 4 clockwise right-angle hooks with rounded tip accents
    d.line([(c, c - arm), (c + hook, c - arm)], fill=maroon, width=w)
    d.line([(c + arm, c), (c + arm, c + hook)], fill=maroon, width=w)
    d.line([(c, c + arm), (c - hook, c + arm)], fill=maroon, width=w)
    d.line([(c - arm, c), (c - arm, c - hook)], fill=maroon, width=w)

    # Round joints
    r_j = w // 2
    for px, py in [
        (c - arm, c), (c + arm, c), (c, c - arm), (c, c + arm),
        (c + hook, c - arm), (c + arm, c + hook), (c - hook, c + arm), (c - arm, c - hook),
    ]:
        d.ellipse([px - r_j, py - r_j, px + r_j, py + r_j], fill=maroon)

    # 4 sacred dots in quadrants
    dot_off = int(s * 0.145)
    dot_r = max(6, int(s * 0.042))
    for dx, dy in [(-dot_off, -dot_off), (dot_off, -dot_off), (dot_off, dot_off), (-dot_off, dot_off)]:
        d.ellipse([c + dx - dot_r, c + dy - dot_r, c + dx + dot_r, c + dy + dot_r], fill=maroon)

    img = img.resize((size, size), Image.Resampling.LANCZOS)
    img.save(out_path, "PNG", optimize=True)


def _draw_corner_flourish(d: ImageDraw.ImageDraw, cx: int, cy: int, sx: int, sy: int, scale: float, gold: tuple[int, int, int]) -> None:
    """Draw symmetric antique-gold botanical corner scroll oriented from (cx, cy) along (sx, sy)."""
    def pt(ux: float, uy: float) -> tuple[float, float]:
        return (cx + sx * ux * scale, cy + sy * uy * scale)

    # Main L-ribbons & curled spirals
    for offset, w_px in ((0, 3), (6, 2)):
        pts_h = [pt(offset + t * 5.0, offset + 2.5 * math.sin(t * 0.55)) for t in range(18)]
        d.line(pts_h, fill=gold, width=max(1, int(w_px * scale * 0.5)))
        pts_v = [pt(offset + 2.5 * math.sin(t * 0.55), offset + t * 5.0) for t in range(18)]
        d.line(pts_v, fill=gold, width=max(1, int(w_px * scale * 0.5)))

    # Spiral volutes
    for ox, oy, rad in ((18, 12, 10), (12, 18, 10), (38, 10, 7), (10, 38, 7)):
        spir = []
        for deg in range(0, 420, 15):
            r = rad * (1.0 - deg / 520.0) * scale
            ang = math.radians(deg)
            spir.append((cx + sx * (ox * scale + r * math.cos(ang)), cy + sy * (oy * scale + r * math.sin(ang))))
        d.line(spir, fill=gold, width=max(1, int(1.6 * scale)))

    # Leaf / petal cluster along diagonal
    for dist_d, r_x, r_y in ((14, 5, 3), (26, 6, 3.2), (38, 4.5, 2.5)):
        px, py = pt(dist_d, dist_d)
        d.ellipse([px - r_x * scale, py - r_y * scale, px + r_x * scale, py + r_y * scale], outline=gold, width=max(1, int(1.4 * scale)))


def build_parchment_frame(
    out_path: str,
    *,
    width: int = 1240,
    height: int = 1754,
    maroon_px: int = 38,
    include_watermark: bool = False,
    wm_path: str | None = None,
) -> None:
    """Create crisp maroon + double antique gold + parchment texture A4 background."""
    rng = np.random.default_rng(42)
    # Warm ivory parchment base (#FBF4E4) with ultra-subtle paper fiber grain (+/- 3)
    base = np.zeros((height, width, 3), dtype=np.int16)
    base[:, :, 0] = 251
    base[:, :, 1] = 244
    base[:, :, 2] = 228
    noise = rng.normal(0.0, 2.3, size=(height // 2, width // 2, 1))
    noise_full = np.repeat(np.repeat(noise, 2, axis=0), 2, axis=1)
    textured = np.clip(base + noise_full, 225, 255).astype(np.uint8)
    img = Image.fromarray(textured, mode="RGB")

    # Subtle Om watermark for inner pages
    if include_watermark and wm_path and os.path.exists(wm_path):
        wm = Image.open(wm_path).convert("RGBA")
        wm_w = int(width * 0.44)
        wm_h = int(wm.height * (wm_w / wm.width))
        wm = wm.resize((wm_w, wm_h), Image.Resampling.LANCZOS)
        r, g, b, a = wm.split()
        # Soft antique gold (#C69C4B) at ~9% opacity
        a = a.point(lambda v: int(v * 0.095))
        wm_soft = Image.merge("RGBA", (
            r.point(lambda _: 198),
            g.point(lambda _: 156),
            b.point(lambda _: 75),
            a,
        ))
        wx = (width - wm_w) // 2
        wy = (height - wm_h) // 2
        img_rgba = img.convert("RGBA")
        img_rgba.alpha_composite(wm_soft, (wx, wy))
        img = img_rgba.convert("RGB")

    d = ImageDraw.Draw(img)
    maroon = (112, 22, 22)      # Rich traditional maroon (#701616)
    gold_dark = (156, 107, 25)  # Antique gold (#9C6B19)
    gold_mid = (196, 150, 59)   # Warm gold (#C4963B)

    # 1. Outer solid maroon frame
    d.rectangle([0, 0, width - 1, height - 1], outline=maroon, width=maroon_px)
    # 2. Inner gold lines separated by warm cream gap
    g1 = maroon_px + 7
    d.rectangle([g1, g1, width - 1 - g1, height - 1 - g1], outline=gold_dark, width=4)
    g2 = g1 + 9
    d.rectangle([g2, g2, width - 1 - g2, height - 1 - g2], outline=gold_mid, width=2)

    # 3. Four ornate corner flourishes tucked neatly inside g2
    f_pad = g2 + 4
    sc = 1.45 if maroon_px >= 30 else 0.95
    _draw_corner_flourish(d, f_pad, f_pad, 1, 1, sc, gold_dark)
    _draw_corner_flourish(d, width - 1 - f_pad, f_pad, -1, 1, sc, gold_dark)
    _draw_corner_flourish(d, f_pad, height - 1 - f_pad, 1, -1, sc, gold_dark)
    _draw_corner_flourish(d, width - 1 - f_pad, height - 1 - f_pad, -1, -1, sc, gold_dark)

    img.save(out_path, "JPEG", quality=88, optimize=True)


def main() -> None:
    os.makedirs(TEMPLATE_DIR, exist_ok=True)
    cutout_cream_background(SRC_GANESHA, os.path.join(TEMPLATE_DIR, "royal_ganesha.png"), max_dim=400)
    cutout_cream_background(SRC_SARASWATI, os.path.join(TEMPLATE_DIR, "royal_saraswati.png"), max_dim=400)
    render_glyph_png("ॐ", os.path.join(TEMPLATE_DIR, "royal_om.png"), size=220, color_hex="#701616")
    render_glyph_png("ॐ", os.path.join(TEMPLATE_DIR, "royal_om_gold.png"), size=380, color_hex="#B8862D")
    render_swastika_png(os.path.join(TEMPLATE_DIR, "royal_swastika.png"), size=220)

    build_parchment_frame(
        os.path.join(TEMPLATE_DIR, "royal_cover_bg.jpg"),
        maroon_px=38,
        include_watermark=False,
    )
    build_parchment_frame(
        os.path.join(TEMPLATE_DIR, "royal_inner_bg.jpg"),
        maroon_px=24,
        include_watermark=True,
        wm_path=os.path.join(TEMPLATE_DIR, "royal_om_gold.png"),
    )
    print("Royal Kundli template assets generated successfully in", TEMPLATE_DIR)


if __name__ == "__main__":
    main()
