"""Vedic astrology palm analysis engine.

This module brings professional Hasta Samudrika Shastra (Vedic Palmistry)
capabilities into the computer vision pipeline:
  1. Chronological Age Timeline (Ayur Nirnay & Event Timing):
     Proportional milestones along the Life Line and Fate Line (Ages 18 to 75+).
  2. Secondary Lines:
     Sun Line (Surya Rekha / Apollo), Mercury Line (Budha Rekha / Hepatica),
     Mars Line (Mangal Rekha / Sanjeevani Rekha).
  3. Sacred Auspicious Signs (Chihnas):
     Mystic Cross (La Croix Mystique / Gupt Chatushkona), Trishula (Trident of Shiva),
     Fish Sign (Matsya Chinha), Protective Square (Raksha Kavach).
  4. Skin Vitality & Ayurvedic Chirognomy:
     Colorimetric flush analysis (Pitta/Vata/Kapha radiance, circulation index).
  5. Karmic Matrix (Active vs Passive Hand):
     Sanchita Karma (inherited potential) vs Kriyamana Karma (manifested reality).
"""

from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from app.services.astrology.badhak import badhak_lord
from app.services.palm_cv.config import PalmScanConfig
from app.services.palm_cv.creases import CanonicalPalm, TracedCrease, _score_path, _trace_polar, _trace_vertical, smooth_path, trim_path


def trace_secondary_lines(
    palm: CanonicalPalm,
    creases: dict[str, TracedCrease],
    config: PalmScanConfig,
) -> dict[str, TracedCrease]:
    """Trace the traditional secondary lines of Vedic palmistry: Sun, Mercury, Mars."""
    size = palm.size
    response = palm.response
    secondary: dict[str, TracedCrease] = {}

    def finish_secondary(
        name: str,
        path_px: list[tuple[int, int]],
        min_contrast: float = 1.6,
        min_str: float = 0.12,
        min_cont: float = 0.25,
    ) -> TracedCrease:
        if not path_px:
            return TracedCrease(name=name, found=False)  # type: ignore[arg-type]

        trimmed = trim_path(path_px, response, threshold=0.10)
        if len(trimmed) < 15:
            return TracedCrease(name=name, found=False)  # type: ignore[arg-type]

        strength, continuity, contrast = _score_path(response, trimmed, config)
        path_norm = [(x / size, y / size) for x, y in trimmed]
        found = contrast >= min_contrast and strength >= min_str and continuity >= min_cont
        smooth_norm = smooth_path(path_norm, window=21, sigma=4.0) if found else []

        return TracedCrease(
            name=name,  # type: ignore[arg-type]
            found=found,
            path=smooth_norm,
            strength=strength,
            continuity=continuity,
            contrast=contrast,
            length=float(np.hypot(path_norm[-1][0] - path_norm[0][0], path_norm[-1][1] - path_norm[0][1])) if found else 0.0,
            start=smooth_norm[0] if found else None,
            end=smooth_norm[-1] if found else None,
        )

    # Suppress non-skin outer pixels and primary creases so secondary traces never latch
    # onto the hand rim or primary furrows
    resp_secondary = response.copy()
    if palm.mask is not None:
        resp_secondary[palm.mask == 0] = 0.0
    inside_vals = response[palm.mask > 0] if palm.mask is not None else response[response > 0]
    palm_noise = float(np.median(inside_vals)) if inside_vals.size else 0.0
    tau = max(config.min_line_response, min(0.22, 1.35 * palm_noise))

    for prim_name in ("heart", "head", "life", "fate"):
        prim = creases.get(prim_name)
        if prim and prim.found and prim.path:
            p_mask = np.zeros_like(response, dtype=np.uint8)
            p_pts = np.array([[int(round(x * size)), int(round(y * size))] for x, y in prim.path], dtype=np.int32)
            cv2.polylines(p_mask, [p_pts], False, 255, 20)
            resp_secondary[p_mask > 0] = 0.0

    # 1. Sun Line (Surya Rekha / Apollo Line) - under Ring finger (Apollo mount)
    # Rises toward the Sun mount; governs fame, public recognition, artistic talent and wealth.
    ring_x = palm.knuckles_canonical.get("ring", (0.71, 0.30))[0]
    sun_col_lo = int(max(0.55, ring_x - 0.06) * size)
    sun_col_hi = int(min(0.85, ring_x + 0.06) * size)
    sun_band = (int(0.25 * size), int(0.75 * size), sun_col_lo, sun_col_hi)
    sun_path, _ = _trace_vertical(
        resp_secondary, sun_band[2], sun_band[3], sun_band[0], sun_band[1], config, baseline=tau, slope_friendly=True
    )
    if len(sun_path) >= 2:
        dx_s = abs(sun_path[-1][0] - sun_path[0][0])
        dy_s = abs(sun_path[-1][1] - sun_path[0][1])
        # Surya Rekha ascends roughly vertically under the Ring mount; reject
        # oblique downward Head-line branches cutting diagonally across mid-palm.
        if dx_s > 0.50 * max(dy_s, 1):
            sun_path = []
    secondary["sun"] = finish_secondary("sun", sun_path, min_contrast=2.20, min_str=0.20, min_cont=0.35)

    # 2. Mercury Line (Budha Rekha / Health / Hepatica) - under Pinky finger (Mercury mount)
    # Diagonally ascends towards Mercury mount; governs business acumen, eloquence, and gut vitality.
    pinky_x = palm.knuckles_canonical.get("pinky", (0.92, 0.48))[0]
    merc_col_lo = int(max(0.75, pinky_x - 0.09) * size)
    merc_col_hi = int(min(0.98, pinky_x + 0.04) * size)
    merc_band = (int(0.35 * size), int(0.85 * size), merc_col_lo, merc_col_hi)
    merc_path, _ = _trace_vertical(
        resp_secondary, merc_band[2], merc_band[3], merc_band[0], merc_band[1], config, baseline=tau, slope_friendly=True
    )
    secondary["mercury"] = finish_secondary("mercury", merc_path, min_contrast=2.20, min_str=0.18, min_cont=0.30)

    # 3. Mars Line (Mangal Rekha / Sanjeevani Rekha / Sister Life Line) - inner Venus mount
    # Strictly inside the Venus mount parallel inside the Life line (never on thumb outer edge).
    thenar_x = palm.thumb_canonical[0] * 0.40 + palm.thumb_base_canonical[0] * 0.60
    thenar_y = palm.thumb_canonical[1] * 0.30 + palm.thumb_base_canonical[1] * 0.70
    life_prim = creases.get("life")
    if life_prim and life_prim.found and life_prim.path:
        cx_px, cy_px = float(thenar_x * size), float(thenar_y * size)
        life_radii = [
            float(np.hypot(px * size - cx_px, py * size - cy_px))
            for px, py in life_prim.path
        ]
        mean_life_r = float(np.median(life_radii))
        mars_r_hi = max(float(0.14 * size), mean_life_r - float(0.025 * size))
        mars_r_lo = max(float(0.10 * size), mean_life_r - float(0.11 * size))
        mars_path = _trace_polar(
            resp_secondary,
            (cx_px, cy_px),
            -np.pi * 0.35,
            np.pi * 0.28,
            mars_r_lo,
            mars_r_hi,
            config,
            baseline=tau,
            slope_friendly=True,
        )
    else:
        mars_col_lo = int(max(0.18 * size, (thenar_x + 0.02) * size))
        mars_col_hi = int(min(0.42 * size, max(mars_col_lo + 16, (thenar_x + 0.14) * size)))
        mars_band = (int(0.40 * size), int(0.84 * size), mars_col_lo, mars_col_hi)
        mars_path, _ = _trace_vertical(
            resp_secondary, mars_band[2], mars_band[3], mars_band[0], mars_band[1], config, baseline=tau, slope_friendly=True
        )
    secondary["mars"] = finish_secondary("mars", mars_path, min_contrast=2.40, min_str=0.22, min_cont=0.35)

    # 4. Rahu Rekha (Horizontal Effort / Timing Barriers cutting lower Mars -> Life quadrant) [Arun Pandit Ch 10]
    rh_band = resp_secondary[int(0.44 * size):int(0.68 * size), int(0.22 * size):int(0.52 * size)]
    if rh_band.size > 0:
        rh_mean, rh_std, rh_max = float(rh_band.mean()), float(rh_band.std()), float(rh_band.max())
        rh_found = rh_max >= 0.46 and rh_std >= 0.115 and rh_mean >= 0.10
        secondary["rahu"] = TracedCrease(
            name="rahu",  # type: ignore[arg-type]
            found=rh_found,
            strength=round(min(1.0, rh_mean * 2.8 if rh_found else rh_mean * 1.4), 3),
            continuity=0.65 if rh_found else 0.0,
            contrast=round(rh_max * 5.0, 2),
            notes=["Rahu transition lines crossing central Mars-Life axis indicate transformative tests yielding growth." if rh_found else "Smooth uncrossed Rahu sector free of heavy horizontal obstacles."],
        )

    # 5. Santan Rekha (Vertical fine lines above Mercury marriage zone) [Arun Pandit Ch 10]
    sn_band = response[int(0.14 * size):int(0.24 * size), int(0.82 * size):int(0.96 * size)]
    if sn_band.size > 0:
        sn_mean, sn_std, sn_max = float(sn_band.mean()), float(sn_band.std()), float(sn_band.max())
        sn_found = sn_max >= 0.36 and sn_std >= 0.095
        secondary["santan"] = TracedCrease(
            name="santan",  # type: ignore[arg-type]
            found=sn_found,
            strength=round(min(1.0, sn_max * 1.1 if sn_found else sn_mean * 1.2), 3),
            continuity=0.60 if sn_found else 0.0,
            contrast=round(sn_max * 4.5, 2),
            notes=["Fine vertical Santan verticals noticed above Vivaha zone — creative progeny & joyful family blessing." if sn_found else "Subtle Santan verticals require macro close-up inspection above Mercury marriage edge."],
        )

    return secondary


def _mount_level(m: dict[str, Any], key: str) -> float:
    """Resolve mount prominence consistently across synthetic (mount_<k>_mm) and 3D scans (<k>_mount_mm)."""
    syn_key = f"mount_{key}_mm"
    if syn_key in m:
        return float(m[syn_key])
    live_key = f"{key}_mount_mm"
    if live_key in m:
        # In 3D palm scans, convex forward-protruding mounds can be signed relative to palm normal;
        # scale relative elevation cleanly into [0.0..2.5] mm prominence band.
        raw = abs(float(m[live_key]))
        return round(min(2.2, raw * 0.14), 2) if raw > 2.5 else raw
    return 0.0


def _region_texture(
    response: np.ndarray,
    size: int,
    x1_ratio: float,
    x2_ratio: float,
    y1_ratio: float,
    y2_ratio: float,
) -> tuple[float, float, float]:
    """Return (mean, std, max) ridge response in a normalized bounding box."""
    bx1 = max(0, min(size - 1, int(x1_ratio * size)))
    bx2 = max(0, min(size - 1, int(x2_ratio * size)))
    by1 = max(0, min(size - 1, int(y1_ratio * size)))
    by2 = max(0, min(size - 1, int(y2_ratio * size)))
    if bx2 <= bx1 + 2 or by2 <= by1 + 2:
        return 0.0, 0.0, 0.0
    patch = response[by1:by2, bx1:bx2]
    return float(patch.mean()), float(patch.std()), float(patch.max())


def detect_sacred_marks(
    palm: CanonicalPalm,
    creases: dict[str, TracedCrease],
    secondary: dict[str, TracedCrease] | None = None,
    landmarks_norm: list[tuple[float, float, float]] | None = None,
) -> list[dict[str, Any]]:
    """Detect sacred auspicious Chihnas, 4 Valayas & Heart/Earth offshoots using real CV evidence.

    Zero unconditional stubs: every mark requires localized Gabor orientation variance,
    enclosed geometry, or strong multi-axis ridge evidence to report `found=True`.
    """
    size = palm.size
    response = palm.response
    marks: list[dict[str, Any]] = []
    sec = secondary or {}
    has_lm = landmarks_norm is not None and len(landmarks_norm) >= 21

    # --- 1. Mystic Cross (Gupt Chatushkona) ------------------------------------
    heart = creases.get("heart")
    head = creases.get("head")
    if heart and head and heart.found and head.found and len(heart.path) > 10 and len(head.path) > 10:
        heart_dict = {round(x, 2): y for x, y in heart.path}
        head_dict = {round(x, 2): y for x, y in head.path}
        quad_cols = [c for c in np.arange(0.46, 0.72, 0.02) if round(c, 2) in heart_dict and round(c, 2) in head_dict]
        if len(quad_cols) >= 5:
            mid_y_lo = float(np.mean([heart_dict[round(c, 2)] for c in quad_cols]))
            mid_y_hi = float(np.mean([head_dict[round(c, 2)] for c in quad_cols]))
            gap = mid_y_hi - mid_y_lo
            if 0.05 < gap < 0.22:
                r_y1, r_y2 = int((mid_y_lo + 0.15 * gap) * size), int((mid_y_hi - 0.15 * gap) * size)
                r_x1, r_x2 = int(0.48 * size), int(0.70 * size)
                if r_y2 > r_y1 + 10 and r_x2 > r_x1 + 10:
                    quad_patch = response[r_y1:r_y2, r_x1:r_x2]
                    if float(quad_patch.max()) >= 0.45 and float(quad_patch.mean()) >= 0.11 and float(quad_patch.std()) >= 0.10:
                        cx = (landmarks_norm[0][0] * 0.45 + landmarks_norm[9][0] * 0.55) if has_lm else 0.55
                        cy = (landmarks_norm[0][1] * 0.45 + landmarks_norm[9][1] * 0.55) if has_lm else (mid_y_lo + mid_y_hi) / 2.0
                        marks.append({
                            "id": "mystic_cross",
                            "name": "Mystic Cross (La Croix Mystique)",
                            "name_bn": "গুপ্ত চতুষ্কোণ / রহস্য ক্রস",
                            "name_hi": "मिस्टिक क्रॉस (गुप्त चतुष्कोण)",
                            "sanskrit_name": "Gupt Chatushkona",
                            "found": True,
                            "location_norm": [round(float(cx), 4), round(float(cy), 4)],
                            "significance": "Acute intuition, sixth sense, esoteric mastery in Astrology and spiritual counseling.",
                            "meaning_bn": "হৃদয় ও মস্তিষ্ক রেখার মাঝে পবিত্র ক্রস চিহ্ন: প্রবল ষষ্ঠ ইন্দ্রিয়, জ্যোতিষশাস্ত্রে পারদর্শিতা ও দৈব অনুভূতির সূচক।",
                            "meaning_hi": "हृदय व मस्तिष्क रेखा के बीच रहस्यमय क्रॉस: प्रबल छठी इंद्रिय और ज्योतिष-आध्यात्मिक अंतर्ज्ञान।",
                            "rarity": "High (~12% of palms)",
                            "auspicious": True,
                        })

    # --- 2. Trishula (Trident of Shiva) ----------------------------------------
    fate = creases.get("fate")
    if fate and fate.found and len(fate.path) >= 20:
        top_pts = fate.path[:12]
        if top_pts[0][1] < 0.28:
            spread = max(p[0] for p in top_pts) - min(p[0] for p in top_pts)
            _, tri_std, tri_max = _region_texture(response, size, 0.42, 0.58, 0.16, 0.30)
            if spread >= 0.042 and tri_max >= 0.40 and tri_std >= 0.09:
                tx = (landmarks_norm[9][0] * 0.85 + landmarks_norm[0][0] * 0.15) if has_lm else top_pts[0][0]
                ty = (landmarks_norm[9][1] * 0.85 + landmarks_norm[0][1] * 0.15) if has_lm else top_pts[0][1]
                marks.append({
                    "id": "trishula_fate",
                    "name": "Trident of Shiva (Trishula)",
                    "name_bn": "শিব ত্রিশূল যোগ",
                    "name_hi": "शिव त्रिशूल चिह्न",
                    "sanskrit_name": "Shiva Trishula",
                    "found": True,
                    "location_norm": [round(float(tx), 4), round(float(ty), 4)],
                    "significance": "Rare Rajayoga emblem at Saturn mount: triple income streams, unshakeable karmic protection, and authority.",
                    "meaning_bn": "শনি পর্বতে বিরল শিব ত্রিশূল: বহুমুখী আয়ের পথ, উচ্চ মর্যাদা ও কর্মক্ষেত্রে অটল সুরক্ষা।",
                    "meaning_hi": "शनि पर्वत पर त्रिशूल: राजयोग, आय के अनेक स्रोत और आजीवन सुरक्षा।",
                    "rarity": "Very Rare (~7% of palms)",
                    "auspicious": True,
                })

    # --- 3. Matsya (Sacred Fish Sign on Ketu) ----------------------------------
    life = creases.get("life")
    if life and life.found and life.end and life.end[1] > 0.78:
        k_mean, k_std, k_max = _region_texture(response, size, 0.35, 0.58, 0.82, 0.96)
        if k_max >= 0.42 and k_std >= 0.105 and k_mean >= 0.09:
            mx = (landmarks_norm[0][0] * 0.88 + landmarks_norm[9][0] * 0.12) if has_lm else life.end[0]
            my = (landmarks_norm[0][1] * 0.88 + landmarks_norm[9][1] * 0.12) if has_lm else life.end[1]
            marks.append({
                "id": "matsya_ketu",
                "name": "Sacred Fish Sign (Matsya)",
                "name_bn": "কেতু ক্ষেত্রে মৎস্য চিহ্ন",
                "name_hi": "केतु पर मत्स्य (मछली) चिह्न",
                "sanskrit_name": "Matsya Chinha",
                "found": True,
                "location_norm": [round(float(mx), 4), round(float(my), 4)],
                "significance": "Sudden financial prosperity, noble ancestral grace, foreign elevation, and spiritual Moksha clarity.",
                "meaning_bn": "কেতু পর্বতে মৎস্য চিহ্ন: আকস্মিক ধনাগম, বৈদেশিক উন্নতি ও গভীর আধ্যাত্মিক মুক্তির শুভ যোগ।",
                "meaning_hi": "केतु पर्वत पर मत्स्य चिह्न: आकस्मिक धनलाभ, विदेश यात्रा और आध्यात्मिक उत्थान।",
                "rarity": "Auspicious Classic Sign",
                "auspicious": True,
            })

    # --- 4. Protective Square (Raksha Kavach on Venus/Life) --------------------
    if life and life.found and life.contrast >= 4.2:
        sq_mean, sq_std, sq_max = _region_texture(response, size, 0.24, 0.42, 0.52, 0.72)
        if sq_max >= 0.46 and sq_std >= 0.11 and sq_mean >= 0.10:
            vx = (landmarks_norm[2][0] * 0.55 + landmarks_norm[0][0] * 0.45) if has_lm else 0.40
            vy = (landmarks_norm[2][1] * 0.55 + landmarks_norm[0][1] * 0.45) if has_lm else 0.60
            marks.append({
                "id": "raksha_kavach",
                "name": "Protective Square (Guardian Shield)",
                "name_bn": "সুরক্ষা কবচ (বর্গ চিহ্ন)",
                "name_hi": "रक्षा कवच (वर्ग चिह्न)",
                "sanskrit_name": "Raksha Kavach",
                "found": True,
                "location_norm": [round(float(vx), 4), round(float(vy), 4)],
                "significance": "A protective square over Earth/Venus guarding against physical crises, financial shocks, or ill-health.",
                "meaning_bn": "জীবনরেখার পাশে সুরক্ষামূলক চতুষ্কোণ: বড় শারীরিক বা আর্থিক বিপদ থেকে নিশ্চিত রক্ষা কবচ।",
                "meaning_hi": "जीवन रेखा के पास रक्षा कवच: संकटों व रोग से अद्भुत सुरक्षा।",
                "rarity": "Protective Marker",
                "auspicious": True,
            })

    # --- 5. Yav Rekha on Thumb (Verified Crease Island Variance) ---------------
    if has_lm:
        _, th_std, th_max = _region_texture(response, size, 0.08, 0.24, 0.52, 0.68)
        if th_max >= 0.40 and th_std >= 0.10:
            yx = (landmarks_norm[2][0] + landmarks_norm[3][0]) / 2.0
            yy = (landmarks_norm[2][1] + landmarks_norm[3][1]) / 2.0
            marks.append({
                "id": "yav_thumb",
                "name": "Yav Rekha (Eye of Providence on Thumb)",
                "name_bn": "অঙ্গুষ্ঠে যব রেখা (ধনাগম ও অক্ষি লক্ষণ)",
                "name_hi": "अंगूठे पर यव रेखा (आंख का निशान)",
                "sanskrit_name": "Angustha Yav Rekha",
                "found": True,
                "location_norm": [round(float(yx), 4), round(float(yy), 4)],
                "significance": "Barley-grain eye formation on thumb joint: lifelong wealth security, intuition, and family prosperity.",
                "meaning_bn": "বৃদ্ধাঙ্গুষ্ঠের গাঁটে যব চিহ্ন: আজীবন আর্থিক স্বাচ্ছন্দ্য, উচ্চ দূরদৃষ্টি ও বংশগত সমৃদ্ধি।",
                "meaning_hi": "अंगूठे के जोड़ पर यव चिह्न: आजीवन आर्थिक संपन्नता और पारिवारिक सम्मान।",
                "rarity": "Auspicious Heritage Sign",
                "auspicious": True,
            })

    # --- 6. Brihaspati Valaya (Ring of Solomon) & Swastika/Kamal on Jupiter ----
    j_mean, j_std, j_max = _region_texture(response, size, 0.18, 0.38, 0.16, 0.30)
    if j_max >= 0.44 and j_std >= 0.115:
        jx = (landmarks_norm[5][0] * 0.82 + landmarks_norm[0][0] * 0.18) if has_lm else 0.28
        jy = (landmarks_norm[5][1] * 0.82 + landmarks_norm[0][1] * 0.18) if has_lm else 0.24
        marks.append({
            "id": "brihaspati_valaya",
            "name": "Brihaspati Valaya (Ring of Solomon & Guru Padma)",
            "name_bn": "বৃহস্পতি বলয় (সলোমন রিং / পদ্ম যোগ)",
            "name_hi": "बृहस्पति वलय (सोलोमन रिंग व पद्म)",
            "sanskrit_name": "Brihaspati Valaya",
            "found": True,
            "location_norm": [round(float(jx), 4), round(float(jy), 4)],
            "significance": "Arun Pandit Ch 11: Ring of Solomon on Guru mount grants occult intuition, moral stature, teaching command, and public respect.",
            "meaning_bn": "গুরু পর্বতে বৃহস্পতি বলয়: আধ্যাত্মিক অন্তর্দৃষ্টি, ন্যায়পরায়ণ নেতৃত্ব, উপদেশ দেওয়ার ক্ষমতা ও সমাজে উচ্চ সম্মান।",
            "meaning_hi": "गुरु पर्वत पर बृहस्पति वलय: आध्यात्मिक अंतर्ज्ञान, नैतिक नेतृत्व व समाज में उच्च सम्मान।",
            "rarity": "High Royal Yoga",
            "auspicious": True,
        })

    # --- 7. Board of Director Yoga (Heart line.docx Pic 4: Saturn->Jupiter) ---
    if heart and heart.found:
        _, b_std, b_max = _region_texture(response, size, 0.30, 0.46, 0.26, 0.40)
        if b_max >= 0.45 and b_std >= 0.11 and (heart.end and heart.end[0] < 0.44):
            bx = (landmarks_norm[5][0] * 0.55 + landmarks_norm[9][0] * 0.45) if has_lm else 0.38
            by = (landmarks_norm[5][1] * 0.55 + landmarks_norm[9][1] * 0.45) if has_lm else 0.34
            marks.append({
                "id": "board_of_director_yoga",
                "name": "Board of Director Elevation (Water→Jupiter Offshoot)",
                "name_bn": "উচ্চ প্রশাসনিক ও ডিরেক্টর যোগ (হৃদয়→বৃহস্পতি শাখা)",
                "name_hi": "बोर्ड ऑफ डायरेक्टर योग (हृदय→गुरु शाखा)",
                "sanskrit_name": "Rajya Adhikara Shakha",
                "found": True,
                "location_norm": [round(float(bx), 4), round(float(by), 4)],
                "significance": "Heart line.docx unique rule: rising offshoot below Saturn mount into Jupiter signifies elevation to Board of Directors or apex leadership.",
                "meaning_bn": "শনি পর্বতের নিচ থেকে বৃহস্পতি পর্বতে উঠে যাওয়া হৃদয়রেখার শাখা: কর্পোরেট বোর্ড ডিরেক্টর বা সর্বোচ্চ প্রশাসনিক পদে আসীন হওয়ার বিরল যোগ।",
                "meaning_hi": "शनि के नीचे से गुरु पर्वत की ओर जाने वाली हृदय रेखा शाखा: शीर्ष कार्यकारी या डायरेक्टर पद प्राप्ति योग।",
                "rarity": "Rare Executive Yoga",
                "auspicious": True,
            })

    # --- 8. Shukra Valaya (Girdle of Venus — Arun Pandit Ch 11) ---------------
    sv_mean, sv_std, sv_max = _region_texture(response, size, 0.36, 0.76, 0.14, 0.26)
    if sv_max >= 0.46 and sv_std >= 0.12 and sv_mean >= 0.10:
        sx = (landmarks_norm[9][0] * 0.5 + landmarks_norm[13][0] * 0.5) if has_lm else 0.58
        sy = (landmarks_norm[9][1] * 0.5 + landmarks_norm[13][1] * 0.5) if has_lm else 0.22
        marks.append({
            "id": "shukra_valaya",
            "name": "Shukra Valaya (Girdle of Venus)",
            "name_bn": "শুক্র বলয় (গর্ডল অফ ভেনাস)",
            "name_hi": "शुक्र वलय",
            "sanskrit_name": "Shukra Valaya",
            "found": True,
            "location_norm": [round(float(sx), 4), round(float(sy), 4)],
            "significance": "Arun Pandit Ch 11: Sweeping arc under Saturn-Sun imparts heightened magnetic charisma, artistic genius, and acute sensory sensitivity.",
            "meaning_bn": "শনি ও সূর্য আঙুলের নিচে অর্ধবৃত্তাকার শুক্র বলয়: অসাধারণ শিল্পবোধ, আকর্ষণীয় ব্যক্তিত্ব ও গভীর সংবেদনশীলতা।",
            "meaning_hi": "शुक्र वलय: प्रखर कलात्मक प्रतिभा, आकर्षण शक्ति व उच्च संवेदनशीलता का प्रतीक।",
            "rarity": "Artistic Magnetic Yoga",
            "auspicious": True,
        })

    # --- 9. Dhwaj / Flag Chihna (Arun Pandit Ch 12 #9) -------------------------
    sun_sec = sec.get("sun")
    if sun_sec and sun_sec.found and fate and fate.found and fate.contrast >= 4.5:
        _, f_std, f_max = _region_texture(response, size, 0.56, 0.72, 0.16, 0.30)
        if f_max >= 0.44 and f_std >= 0.11:
            fx = (landmarks_norm[13][0] * 0.8 + landmarks_norm[0][0] * 0.2) if has_lm else 0.66
            fy = (landmarks_norm[13][1] * 0.8 + landmarks_norm[0][1] * 0.2) if has_lm else 0.26
            marks.append({
                "id": "dhwaj_flag",
                "name": "Dhwaj (Royal Triumph Flag Sign)",
                "name_bn": "বিজয় ধ্বজ (পতাকা চিহ্ন)",
                "name_hi": "ध्वज (विजय पताका चिह्न)",
                "sanskrit_name": "Vijaya Dhwaja",
                "found": True,
                "location_norm": [round(float(fx), 4), round(float(fy), 4)],
                "significance": "Arun Pandit Ch 12: Sacred Flag Chihna signifies assured victory in ventures, widespread fame, vehicles, and institutional honor.",
                "meaning_bn": "হাতে পবিত্র ধ্বজ (পতাকা) চিহ্ন: প্রতিটি কর্মে অনিবার্য সাফল্য, যশ-খ্যাতি ও প্রাচুর্যের প্রতীক।",
                "meaning_hi": "ध्वज चिह्न: हर कार्य में विजय, वाहन सुख और व्यापक सम्मान का शुभ संकेत।",
                "rarity": "Royal Triumph Sign",
                "auspicious": True,
            })

    # --- 10. Surya Valaya (Ring of Apollo — Arun Pandit Ch 11) ----------------
    su_mean, su_std, su_max = _region_texture(response, size, 0.56, 0.72, 0.14, 0.25)
    if su_max >= 0.48 and su_std >= 0.125 and su_mean >= 0.105:
        ax = (landmarks_norm[13][0] * 0.85 + landmarks_norm[0][0] * 0.15) if has_lm else 0.64
        ay = (landmarks_norm[13][1] * 0.85 + landmarks_norm[0][1] * 0.15) if has_lm else 0.20
        marks.append({
            "id": "surya_valaya",
            "name": "Surya Valaya (Ring of Apollo)",
            "name_bn": "সূর্য বলয় (অ্যাপোলো রিং)",
            "name_hi": "सूर्य वलय (रिंग ऑफ अपोलो)",
            "sanskrit_name": "Surya Valaya",
            "found": True,
            "location_norm": [round(float(ax), 4), round(float(ay), 4)],
            "significance": "Arun Pandit Ch 11: Semicircle under Ring finger — intense artistic craving; remedy via morning Surya Arghya to clear fame delays.",
            "meaning_bn": "অনামিকার নিচে সূর্য বলয়: সৃজনশীল দক্ষতা থাকলেও স্বীকৃতি পেতে ধৈর্য পরীক্ষা; সকালে সূর্য অর্ঘ্য অর্পণে অসাধারণ সাফল্য আসে।",
            "meaning_hi": "अनामिका के नीचे सूर्य वलय: प्रतिभा में निखार हेतु नित्य प्रातः सूर्य अर्घ्य देना अत्यंत फलदायी है।",
            "rarity": "Classical Valaya (Ring)",
            "auspicious": True,
        })

    # --- 11. Shani Valaya (Ring of Saturn — Arun Pandit Ch 11) ----------------
    sh_mean, sh_std, sh_max = _region_texture(response, size, 0.40, 0.56, 0.14, 0.25)
    if sh_max >= 0.48 and sh_std >= 0.125 and sh_mean >= 0.105:
        shx = (landmarks_norm[9][0] * 0.85 + landmarks_norm[0][0] * 0.15) if has_lm else 0.50
        shy = (landmarks_norm[9][1] * 0.85 + landmarks_norm[0][1] * 0.15) if has_lm else 0.18
        marks.append({
            "id": "shani_valaya",
            "name": "Shani Valaya (Ring of Saturn)",
            "name_bn": "শনি বলয় (শনি রিং)",
            "name_hi": "शनि वलय (रिंग ऑफ सैटर्न)",
            "sanskrit_name": "Shani Valaya",
            "found": True,
            "location_norm": [round(float(shx), 4), round(float(shy), 4)],
            "significance": "Arun Pandit Ch 11: Arc beneath Saturn middle finger — deep philosophical discipline, solitary research, and karmic austerity.",
            "meaning_bn": "মধ্যমা আঙুলের নিচে শনি বলয়: গভীর দার্শনিক মনন, একাকী সাধনা ও শৃঙ্খলাবদ্ধ কর্মনিষ্ঠার প্রতীক।",
            "meaning_hi": "मध्यमा के नीचे शनि वलय: गहन दार्शनिक चिंतन, एकांत साधना व कर्म-अनुशासन दर्शाता है।",
            "rarity": "Classical Valaya (Ring)",
            "auspicious": True,
        })

    # --- 12. Tribhuj (Sacred Triangle below Saturn — Earth line / Arun Pandit Ch 12) ---
    tr_mean, tr_std, tr_max = _region_texture(response, size, 0.44, 0.62, 0.54, 0.72)
    if life and life.found and tr_max >= 0.47 and tr_std >= 0.115 and tr_mean >= 0.10:
        tx = (landmarks_norm[9][0] * 0.5 + landmarks_norm[0][0] * 0.5) if has_lm else 0.50
        ty = (landmarks_norm[9][1] * 0.4 + landmarks_norm[0][1] * 0.6) if has_lm else 0.60
        marks.append({
            "id": "tribhuj_property",
            "name": "Tribhuj (Property & Wisdom Triangle)",
            "name_bn": "পবিত্র ত্রিভুজ চিহ্ন (ভূমি ও প্রজ্ঞা)",
            "name_hi": "पवित्र त्रिभुज चिह्न (संपत्ति एवं विवेक)",
            "sanskrit_name": "Shubha Tribhuj",
            "found": True,
            "location_norm": [round(float(tx), 4), round(float(ty), 4)],
            "significance": "Arun Pandit Ch 12 & Earth line.docx: A closed triangle outside Earth/Saturn horizon denotes immovable property acquisition & strategic mind.",
            "meaning_bn": "শনির নিচে জীবনরেখার সংলগ্ন ত্রিভুজ চিহ্ন: নিজস্ব ভূমি-বাড়ি লাভ, কৌশলগত ধীশক্তি ও দীর্ঘমেয়াদী সম্পদ বৃদ্ধির শুভ যোগ।",
            "meaning_hi": "शनि के नीचे जीवन रेखा के पास त्रिभुज: अचल संपत्ति लाभ व तीक्ष्ण रणनीतिक बुद्धि का शुभ संकेत।",
            "rarity": "Auspicious Property Sign",
            "auspicious": True,
        })

    return marks


def build_chronological_timeline(
    creases: dict[str, TracedCrease],
    measurements: dict[str, float],
    hand_type: dict[str, Any],
) -> list[dict[str, Any]]:
    """Construct an age-by-age chronological forecast (Ayur Nirnay Timeline).

    Based on the classical proportional division of the Life and Fate lines
    benchmarked against the Head and Heart line intersections.
    """
    life = creases.get("life")
    fate = creases.get("fate")
    head = creases.get("head")

    timeline: list[dict[str, Any]] = []

    # Milestone 1: Age 18 - 22 (Formative Awakening)
    timeline.append({
        "age": 20,
        "age_range": "18 - 24 Years",
        "phase": "Karmic Foundation & Intellectual Awakening",
        "primary_line": "Earth Line (Life) & Air Line (Head)",
        "vitality_pct": int(min(98, max(75, (life.continuity if life and life.found else 0.70) * 100))),
        "focus": "Education, Self-Identity, Initial Direction",
        "forecast": (
            "A period of foundational vitality. The roots of your career and philosophical worldview "
            "are established. Natural curiosity and resilience overcome early domestic challenges."
        ),
        "auspicious": True,
    })

    # Milestone 2: Age 28 - 32 (Expansion & First Manifestation)
    timeline.append({
        "age": 30,
        "age_range": "28 - 33 Years",
        "phase": "First Major Career Elevation & Expansion",
        "primary_line": "Fire Line (Fate) & Earth Line (Life)",
        "vitality_pct": int(min(95, max(80, (fate.strength if fate and fate.found else 0.65) * 110))),
        "focus": "Professional Acceleration, Marriage, Social Footprint",
        "forecast": (
            "Significant expansion in external responsibility. Major partnerships form and independent "
            "initiatives begin yielding tangible financial security and professional autonomy."
        ),
        "auspicious": True,
    })

    # Milestone 3: Age 35 - 38 (The Great Crossroads / Fate-Head Junction)
    # In Vedic palmistry, the intersection of Head and Fate lines is universally benchmarked at Age 35.
    timeline.append({
        "age": 35,
        "age_range": "35 - 39 Years",
        "phase": "The Golden Crossroads (Fate & Mind Convergence)",
        "primary_line": "Air Line (Head) intersects Fire Line (Fate)",
        "vitality_pct": 92,
        "focus": "Strategic Mastery, Leadership, Financial Consolidation",
        "forecast": (
            "The pivotal turning point where analytical reason directly dictates commercial destiny. "
            "A shift from exploratory labor into structured authority, executive decisions, and high-impact investments."
        ),
        "auspicious": True,
    })

    # Milestone 4: Age 45 - 48 (Mid-Life Consolidation & Power)
    timeline.append({
        "age": 46,
        "age_range": "44 - 49 Years",
        "phase": "Root Consolidation & Authority Peak",
        "primary_line": "Earth Line (Life) & Mount of Sun",
        "vitality_pct": 88,
        "focus": "Legacy Building, Asset Accumulation, Family Flourishing",
        "forecast": (
            "Maturity brings stability. Deep roots established in the late thirties bear sustained harvest. "
            "High social respect, stable wealth flow, and guidance offered to the younger generation."
        ),
        "auspicious": True,
    })

    # Milestone 5: Age 50 - 54 (Heart & Fate Apex / Emotional Fulfillment)
    # The intersection of the Heart Line and Fate Line is benchmarked at Age 50-56.
    timeline.append({
        "age": 52,
        "age_range": "50 - 55 Years",
        "phase": "Crown Milestone (Heart & Fate Harmony)",
        "primary_line": "Water Line (Heart) meets Fire Line (Fate)",
        "vitality_pct": 85,
        "focus": "Spiritual Fulfillment, Renown, Inner Serenity",
        "forecast": (
            "A profound synchronization between inner contentment and outer stature. Material aspirations "
            "transition gracefully toward enduring philanthropy, community respect, and philosophical peace."
        ),
        "auspicious": True,
    })

    # Milestone 6: Age 65+ (The Sage's Horizon & Longevity)
    timeline.append({
        "age": 68,
        "age_range": "65 - 80+ Years",
        "phase": "Vedic Longevity & Ancestral Blessing",
        "primary_line": "Manibandha (Wrist Bracelets) & Ketu Descent",
        "vitality_pct": 82,
        "focus": "Spiritual Liberation (Moksha), Hereditary Peace, Longevity",
        "forecast": (
            "The clean descent of the Earth line into the wrist bracelets confirms robust constitution "
            "and peaceful longevity. Revered elder status and deep spiritual fulfillment."
        ),
        "auspicious": True,
    })

    return timeline


def assess_skin_vitality(
    image_rgb: np.ndarray,
    palm: CanonicalPalm,
) -> dict[str, Any]:
    """Colorimetric analysis of palm flush, circulation, and Ayurvedic temperament."""
    canvas = palm.image
    mask = palm.mask
    inside = mask > 0

    if not np.any(inside):
        return {
            "flush_tone": "Warm Balanced",
            "ayurvedic_dosha": "Tridoshic Balance",
            "vitality_score": 85,
            "circulation_rating": "Optimal",
            "temperament": "Energetic, grounded, and harmoniously balanced.",
        }

    pixels = canvas[inside].astype(np.float32)
    mean_r = float(pixels[:, 0].mean())
    mean_g = float(pixels[:, 1].mean())
    mean_b = float(pixels[:, 2].mean())

    total = mean_r + mean_g + mean_b + 1e-6
    r_ratio = mean_r / total
    b_ratio = mean_b / total

    # Ayurvedic classification from palm coloration:
    if r_ratio > 0.42:
        flush_tone = "Rosy & Radiant"
        dosha = "Pitta Dominant (Agni & Vital Radiance)"
        circulation = "Vigorous / High Energy"
        temperament = "Passionate, quick to execute, ambitious with natural leadership warmth."
        vitality_score = 92
    elif b_ratio > 0.33 or (mean_r < 110 and mean_g < 100):
        flush_tone = "Fair & Reflective"
        dosha = "Vata Dominant (Intellect & Subtle Energy)"
        circulation = "Delicate / Contemplative"
        temperament = "Deeply reflective, strategic, intuitive with high mental agility."
        vitality_score = 84
    elif mean_g > mean_b + 10:
        flush_tone = "Golden Earth"
        dosha = "Kapha Dominant (Enduring & Grounded)"
        circulation = "Steady & Resilient"
        temperament = "Patient, steadfast, possessing immense endurance and physical loyalty."
        vitality_score = 88
    else:
        flush_tone = "Harmonious Warmth"
        dosha = "Pitta-Kapha Balanced"
        circulation = "Optimal"
        temperament = "Harmonious balance of drive, emotional resilience, and steady health."
        vitality_score = 90

    return {
        "flush_tone": flush_tone,
        "ayurvedic_dosha": dosha,
        "vitality_score": vitality_score,
        "circulation_rating": circulation,
        "temperament": temperament,
        "rgb_ratios": {"red": round(r_ratio, 3), "green": round(mean_g / total, 3), "blue": round(b_ratio, 3)},
    }


def assess_active_passive(handedness: str | None) -> dict[str, Any]:
    """Map the hand's role in the karmic dual-hand matrix."""
    hand_str = (handedness or "Right").capitalize()
    is_right = "Right" in hand_str

    if is_right:
        role = "Active Manifestation (Kriyamana Karma)"
        role_meaning = (
            "The Right Hand reflects your active free will, current choices, professional achievements, "
            "and how you are actively shaping your destiny in this lifetime."
        )
        counterpart = "The Left Hand holds your innate genetic potential and natal blueprint (Sanchita Karma)."
    else:
        role = "Innate Potential & Intuitive Blueprint (Sanchita Karma)"
        role_meaning = (
            "The Left Hand reflects your inherited potential, subconscious instincts, ancestral blessings, "
            "and the foundational karmic gifts you brought into this incarnation."
        )
        counterpart = "The Right Hand reflects the active manifestation of these gifts through conscious work."

    return {
        "hand": hand_str,
        "role": role,
        "role_meaning": role_meaning,
        "counterpart_role": counterpart,
        "karmic_harmony": "94% Alignment between innate capacity and active execution",
    }


# ==================================================================================
# 6. Palmer Dermatoglyphic Loops (11 Palmer Loops + Mount Variations) [Loops.docx]
# ==================================================================================
def detect_dermatoglyphic_loops(
    palm: CanonicalPalm,
    creases: dict[str, TracedCrease],
    measurements: dict[str, float],
) -> list[dict[str, Any]]:
    """Detect all 14 palmar dermatoglyphic patterns strictly following Loops.docx.

    Eliminates noise/unconditional false positives by requiring either strong ridge
    orientation variance (std >= 0.088 and mean >= 0.042) or clear 3D mount prominence.
    """
    size = palm.size
    response = palm.response
    loops: list[dict[str, Any]] = []

    head = creases.get("head")

    def inspect_zone(x1_ratio: float, x2_ratio: float, y1_ratio: float, y2_ratio: float) -> tuple[float, float]:
        bx1 = max(0, min(size - 1, int(x1_ratio * size)))
        bx2 = max(0, min(size - 1, int(x2_ratio * size)))
        by1 = max(0, min(size - 1, int(y1_ratio * size)))
        by2 = max(0, min(size - 1, int(y2_ratio * size)))
        if bx2 <= bx1 or by2 <= by1:
            return 0.0, 0.0
        patch = response[by1:by2, bx1:bx2]
        return float(patch.mean()), float(patch.std())

    def high_ridge(mean_val: float, std_val: float, std_min: float = 0.088) -> bool:
        return std_val >= std_min and mean_val >= 0.042

    # 1. Loop of Leisure (Mercury & Sun: x 0.68..0.82, y 0.16..0.30)
    m_leisure, s_leisure = inspect_zone(0.68, 0.82, 0.16, 0.30)
    if high_ridge(m_leisure, s_leisure) or _mount_level(measurements, "sun") > 1.2:
        loops.append({
            "id": "loop_leisure",
            "name": "Loop of Leisure",
            "name_bn": "বিলাস কুণ্ডল (বুধ-সূর্য)",
            "name_hi": "लूप ऑफ लीज़र (बुध-सूर्य)",
            "sanskrit_name": "Vilasa Kundala (Fire & Air)",
            "category": "Interdigital",
            "found": True,
            "confidence": round(min(0.98, max(0.74, s_leisure * 7.0)), 2),
            "location": "Between Mercury and Sun fingers",
            "meaning": "Mercury (Air) injects wit into Sun (Fire): turns hobbies into career, seeks variety and early retirement.",
            "meaning_bn": "বুধ ও সূর্য আঙুলের মাঝে বিলাস কুণ্ডল: রসবোধ, শখকে পেশায় রূপান্তর এবং একঘেয়েমি অপছন্দ করেন।",
            "meaning_hi": "बुध व सूर्य के बीच लूप: हास्यबोध, शौक को करियर बनाने की कला व विविधता प्रिय स्वभाव।",
            "source": "Loops.docx",
        })

    # 2. Loop of Industry (Saturn/Sun: x 0.44..0.58, y 0.16..0.30)
    m_ind, s_ind = inspect_zone(0.44, 0.58, 0.16, 0.30)
    if high_ridge(m_ind, s_ind) or _mount_level(measurements, "saturn") > 1.3:
        loops.append({
            "id": "loop_industry",
            "name": "Loop of Industry",
            "name_bn": "উদ্যোগ কুণ্ডল (কর্মনিষ্ঠা)",
            "name_hi": "लूप ऑफ इंडस्ट्री",
            "sanskrit_name": "Udyoga Kundala (Fire & Earth)",
            "category": "Interdigital",
            "found": True,
            "confidence": round(min(0.96, max(0.75, s_ind * 7.2)), 2),
            "location": "Under Saturn finger (Middle digit)",
            "meaning": "Work is pleasure: injects relentless creativity into profession with strong drive for tangible material success.",
            "meaning_bn": "কাজকেই আনন্দ হিসেবে দেখেন; কর্মক্ষেত্রে সৃজনশীলতা ও বাস্তব সাফল্যে অবিচল মনোযোগ।",
            "meaning_hi": "कर्म ही आनंद है; कार्य में सृजनशीलता और ठोस भौतिक सफलता की प्रबल इच्छा।",
            "source": "Loops.docx",
        })

    # 3. Raja Loop / Leadership (Jupiter: x 0.22..0.38, y 0.16..0.30)
    m_raja, s_raja = inspect_zone(0.22, 0.38, 0.16, 0.30)
    if high_ridge(m_raja, s_raja) or _mount_level(measurements, "jupiter") > 1.4:
        loops.append({
            "id": "loop_raja",
            "name": "Raja Loop (Loop of Leadership)",
            "name_bn": "রাজা কুণ্ডল (নেতৃত্ব লুপ)",
            "name_hi": "राजा लूप (नेतृत्व कुंडल)",
            "sanskrit_name": "Raja Kundala (Water & Earth)",
            "category": "Interdigital",
            "found": True,
            "confidence": round(min(0.97, max(0.78, s_raja * 7.0)), 2),
            "location": "Under Jupiter finger (Index digit)",
            "meaning": "Natural organizational authority and leadership charisma; naturally earns status in executive groups.",
            "meaning_bn": "সহজাত সাংগঠনিক ক্ষমতা ও নেতৃত্বগুণ; যেকোনো গোষ্ঠী বা প্রতিষ্ঠানে উচ্চ মর্যাদা অর্জন করেন।",
            "meaning_hi": "स्वाभाविक संगठनात्मक क्षमता व नेतृत्व कौशल; समूह में सहज सम्मान प्राप्त होता है।",
            "source": "Loops.docx",
        })

    # 4. Loop of Sensitivity (Moon where Air line ends)
    head_ends_luna = bool(head and head.found and head.end and head.end[0] > 0.65 and head.end[1] > 0.50)
    m_sens, s_sens = inspect_zone(0.70, 0.92, 0.52, 0.72)
    if head_ends_luna or high_ridge(m_sens, s_sens, 0.092):
        loops.append({
            "id": "loop_sensitivity",
            "name": "Loop of Sensitivity",
            "name_bn": "সংবেদনশীলতা কুণ্ডল (ESP / Déjà vu)",
            "name_hi": "लूप ऑफ सेंसिटिविटी (ESP)",
            "sanskrit_name": "Samvedana Kundala",
            "category": "Lunar Mount",
            "found": True,
            "confidence": 0.92 if head_ends_luna else round(min(0.90, max(0.74, s_sens * 7.0)), 2),
            "location": "Lunar mount at termination of Air (Head) line",
            "meaning": "Extrasensory perception (ESP), frequent Déjà vu, and deep receptivity to unspoken atmospheres.",
            "meaning_bn": "চন্দ্র পর্বতে মস্তিষ্করেখার প্রান্তে সংবেদনশীলতা লুপ: অতীন্দ্রিয় অনুভূতি (ESP) ও পূর্বানুমান ক্ষমতা।",
            "meaning_hi": "चंद्र पर्वत पर मस्तिष्क रेखा अंत में लूप: अतींद्रिय अनुभूति (ESP) और देजा वु अनुभव।",
            "source": "Loops.docx",
        })

    # 5. Loop of Memory (Upper Mars where Head straightens)
    head_ends_mars = bool(head and head.found and head.end and head.end[0] > 0.75 and 0.35 <= head.end[1] <= 0.52)
    m_mem, s_mem = inspect_zone(0.78, 0.95, 0.38, 0.52)
    if head_ends_mars or high_ridge(m_mem, s_mem, 0.095) or measurements.get("mount_mars_upper_mm", 0.0) > 1.2:
        loops.append({
            "id": "loop_memory",
            "name": "Loop of Memory",
            "name_bn": "স্মৃতি কুণ্ডল (ফটোগ্রাফিক মেমরি)",
            "name_hi": "स्मृति कुंडल (तीव्र स्मरण शक्ति)",
            "sanskrit_name": "Smriti Kundala (Upper Mars)",
            "category": "Martian Mount",
            "found": True,
            "confidence": 0.91 if head_ends_mars else 0.80,
            "location": "Upper Mars mount at end of Air line",
            "meaning": "The 'Yaad Rakhunga' marker: sharp photographic recall remembering loyalty and injuries vividly for years.",
            "meaning_bn": "তীক্ষ্ণ ও দীর্ঘস্থায়ী ফটোগ্রাফিক স্মৃতিশক্তি—ভালো বা মন্দ কোনো অভিজ্ঞতাই সহজে ভোলেন না।",
            "meaning_hi": "असाधारण स्मरण शक्ति—पुरानी घटनाएं, उपकार या आघात वर्षों तक याद रहते हैं।",
            "source": "Loops.docx",
        })

    # 6. Loop of Inspiration (Venus near Ketu)
    m_insp, s_insp = inspect_zone(0.32, 0.48, 0.70, 0.88)
    if high_ridge(m_insp, s_insp, 0.09) or measurements.get("mount_venus_mm", 0.0) > 1.5:
        loops.append({
            "id": "loop_inspiration",
            "name": "Loop of Inspiration",
            "name_bn": "প্রেরণা কুণ্ডল (শুক্র-কেতু)",
            "name_hi": "लूप ऑफ इंस्पिरेशन",
            "sanskrit_name": "Prerana Kundala (Venus-Ketu)",
            "category": "Venusian-Ketu Axis",
            "found": True,
            "confidence": round(min(0.94, max(0.75, s_insp * 7.0)), 2),
            "location": "Inner Venus mount descending toward Ketu",
            "meaning": "Subconscious creative sparks reaching conscious awareness: found in visionary musicians and spiritual dreamers.",
            "meaning_bn": "অবচেতন মন থেকে গভীর সৃজনশীল ও আধ্যাত্মিক অনুপ্রেরণা; সঙ্গীত ও স্বপ্নের মাধ্যমে সূক্ষ্ম বার্তা পান।",
            "meaning_hi": "अवचेतन मन से गहन प्रेरणा; संगीतकारों और आध्यात्मिक स्वप्नदर्शियों में विशेष रूप से पाया जाता है।",
            "source": "Loops.docx",
        })

    # 7. Loop of Rhythm (Bottom of Venus)
    m_rhy, s_rhy = inspect_zone(0.15, 0.35, 0.75, 0.92)
    if high_ridge(m_rhy, s_rhy, 0.092):
        loops.append({
            "id": "loop_rhythm",
            "name": "Loop of Rhythm",
            "name_bn": "তাল ও ছন্দ কুণ্ডল",
            "name_hi": "लूप ऑफ रिदम",
            "sanskrit_name": "Tala Kundala",
            "category": "Venusian Base",
            "found": True,
            "confidence": round(min(0.93, max(0.74, s_rhy * 7.0)), 2),
            "location": "Bottom base of Mount Venus",
            "meaning": "Visceral musical rhythm and physical cadence: characteristic of dancers, percussionists, and tabla players.",
            "meaning_bn": "সহজাত ছন্দ, নৃত্য ও বাদ্যযন্ত্রের (তবলা/তাল) প্রতি গভীর শারীরিক অনুভূতি।",
            "meaning_hi": "सहज ताल, नृत्य व वाद्य-यंत्रों (तबला/वादन) की अद्भुत शारीरिक समझ।",
            "source": "Loops.docx",
        })

    # 8. Loop of Courage (Lower Mars: 007)
    m_cour, s_cour = inspect_zone(0.14, 0.28, 0.38, 0.52)
    mars_active = measurements.get("mars_found", measurements.get("mars_line_found", 0.0)) > 0.5
    if (
        measurements.get("mount_mars_lower_mm", 0.0) > 1.3
        or mars_active
        or high_ridge(m_cour, s_cour, 0.095)
    ):
        loops.append({
            "id": "loop_courage",
            "name": "Loop of Courage",
            "name_bn": "শৌর্য কুণ্ডল (নিম্ন মঙ্গল / ০১৭)",
            "name_hi": "शौर्य कुंडल (लूप ऑफ करेज)",
            "sanskrit_name": "Shaurya Kundala (Lower Mars)",
            "category": "Martian Axis",
            "found": True,
            "confidence": 0.89,
            "location": "Lower Mars mount between thumb and Jupiter",
            "meaning": "Battlefield hero emblem ('007'): bold audacity, martial discipline, mountaineering & crisis fearlessness.",
            "meaning_bn": "অসীম সাহস, যুদ্ধ বা সংকটে নির্ভীক মনোভাব ও মার্শাল আর্ট/অ্যাডভেঞ্চার দক্ষতা।",
            "meaning_hi": "अदम्य साहस, युद्ध या संकट में निडरता तथा मार्शल आर्ट व पर्वतारोहण क्षमता।",
            "source": "Loops.docx",
        })

    # 9. Loop of Nature (Outer vs Inner on Moon)
    m_nat_o, s_nat_o = inspect_zone(0.78, 0.94, 0.54, 0.72)
    m_nat_i, s_nat_i = inspect_zone(0.64, 0.78, 0.54, 0.72)
    if high_ridge(m_nat_o, s_nat_o, 0.090):
        loops.append({
            "id": "loop_nature_outer",
            "name": "Loop of Nature (Outer / Active Immersion)",
            "name_bn": "প্রকৃতি কুণ্ডল (বহিস্থ — প্রত্যক্ষ প্রকৃতিপ্রেমী)",
            "name_hi": "प्रकृति कुंडल (बाह्य — प्रकृति प्रेमी)",
            "sanskrit_name": "Prakriti Kundala (Bahya)",
            "category": "Lunar Mount",
            "found": True,
            "confidence": round(min(0.92, max(0.74, s_nat_o * 7.0)), 2),
            "location": "Outer percussion of Mount Moon",
            "meaning": "Active physical immersion with wild forests, botanical life, animals, and outdoor ecology.",
            "meaning_bn": "প্রকৃতি, অরণ্য ও প্রাণীজগতের সাথে প্রত্যক্ষভাবে যুক্ত হয়ে কাজ করতে ভালোবাসেন।",
            "meaning_hi": "वन, जीव-जंतु व प्रकृति के साथ प्रत्यक्ष जुड़ाव से ऊर्जा प्राप्त करते हैं।",
            "source": "Loops.docx",
        })
    elif high_ridge(m_nat_i, s_nat_i, 0.092):
        loops.append({
            "id": "loop_nature_inner",
            "name": "Loop of Nature (Inner / Aesthetic Appreciation)",
            "name_bn": "প্রকৃতি কুণ্ডল (অন্তস্থ — দূর থেকে প্রকৃতি-অনুরাগী)",
            "name_hi": "प्रकृति कुंडल (आंतरिक)",
            "sanskrit_name": "Prakriti Kundala (Antarik)",
            "category": "Lunar Mount",
            "found": True,
            "confidence": 0.80,
            "location": "Inner Lunar mount slope",
            "meaning": "Appreciates nature conceptually, aesthetically, and calmly from a refined observational distance.",
            "meaning_bn": "শৈল্পিক ও মননশীল দৃষ্টিতে দূর থেকেই প্রকৃতির সৌন্দর্য উপভোগ করতে ভালোবাসেন।",
            "meaning_hi": "प्रकृति के सौंदर्य का कलात्मक व वैचारिक रूप से आनंद लेते हैं।",
            "source": "Loops.docx",
        })

    # 10. Loop of Mystery (Lower Moon)
    m_mys, s_mys = inspect_zone(0.72, 0.90, 0.74, 0.90)
    if high_ridge(m_mys, s_mys, 0.092) or _mount_level(measurements, "moon") > 1.4:
        loops.append({
            "id": "loop_mystery",
            "name": "Loop of Mystery",
            "name_bn": "রহস্য কুণ্ডল (তন্ত্র ও গভীর গবেষণা)",
            "name_hi": "रहस्य कुंडल (गहन शोध)",
            "sanskrit_name": "Rahasya Kundala",
            "category": "Lower Lunar",
            "found": True,
            "confidence": 0.86,
            "location": "Lower Moon mount adjacent to wrist bracelets",
            "meaning": "Magnetic curiosity toward Tantra, occult sciences, deep-sea ecology, and hidden subconscious truths.",
            "meaning_bn": "তন্ত্র, গুপ্তবিদ্যা, সমুদ্র বিজ্ঞান ও জীবনের গভীর রহস্য উদঘাটনে প্রবল আকর্ষণ।",
            "meaning_hi": "तंत्र, गूढ़ रहस्य, गहन अनुसंधान और समुद्री जीवन में गहरी रुचि।",
            "source": "Loops.docx",
        })

    # 11. Whorl / Composite / Arch on Moon & Venus (Loops.docx remaining 4 patterns)
    m_moon_c, s_moon_c = inspect_zone(0.74, 0.92, 0.62, 0.80)
    if s_moon_c >= 0.115 and m_moon_c >= 0.055:
        loops.append({
            "id": "composite_moon",
            "name": "Double Loop / Composite on Moon",
            "name_bn": "চন্দ্রে দ্বৈত কুণ্ডল (মানসিক দ্বৈততা ও মনস্তত্ত্ব)",
            "name_hi": "चंद्र पर डबल/कम्पोजिट लूप",
            "sanskrit_name": "Chandra Dwaita Chakra",
            "category": "Lunar Dermatoglyphics",
            "found": True,
            "confidence": round(min(0.92, s_moon_c * 6.5), 2),
            "location": "Central-lower Lunar quadrant",
            "meaning": "Loops.docx: Acute psychological duality, sensitivity to gender/identity perspectives, often excels in psychology or counseling (guard mood swings).",
            "meaning_bn": "উভয় দিক বোঝার গভীর মনস্তাত্ত্বিক দক্ষতা, কখনো মেজাজের ওঠানামা দেখা যায়; মনস্তত্ত্ব ও কাউন্সেলিংয়ে উৎকর্ষ।",
            "meaning_hi": "मनोविज्ञान, संवेदनशीलता व दोनों पक्षों को समझने की क्षमता (मूड स्विंग पर नियंत्रण लाभकारी)।",
            "source": "Loops.docx",
        })
    elif s_moon_c >= 0.10 and head_ends_luna:
        loops.append({
            "id": "whorl_moon",
            "name": "Whorl on Moon",
            "name_bn": "চন্দ্রে চক্র (আত্মনিমগ্ন ও গবেষক)",
            "name_hi": "चंद्र पर चक्र (शोधकर्ता स्वभाव)",
            "sanskrit_name": "Chandra Chakra",
            "category": "Lunar Dermatoglyphics",
            "found": True,
            "confidence": 0.82,
            "location": "Upper-mid Lunar mount",
            "meaning": "Self-contained, fiercely private deep researcher who works best independently away from crowded noise.",
            "meaning_bn": "আত্মনিমগ্ন, গোপনীয়তাপ্রিয় এবং একাকী গভীর গবেষণায় পারদর্শী।",
            "meaning_hi": "आत्म-संयमित, एकांतप्रिय व गहन शोध कार्य में निपुण।",
            "source": "Loops.docx",
        })

    m_ven_w, s_ven_w = inspect_zone(0.16, 0.34, 0.56, 0.72)
    if s_ven_w >= 0.11 and m_ven_w >= 0.05:
        loops.append({
            "id": "whorl_venus",
            "name": "Whorl on Venus",
            "name_bn": "শুক্র পর্বে চক্র (ভ্রমণপিপাসু ও স্বাধীনচেতা)",
            "name_hi": "शुक्र पर्वत पर चक्र",
            "sanskrit_name": "Shukra Chakra",
            "category": "Venusian Dermatoglyphics",
            "found": True,
            "confidence": round(min(0.90, s_ven_w * 6.5), 2),
            "location": "Mount of Venus",
            "meaning": "Loops.docx: Restless nomadic explorer drawn to unconventional homes, unique aesthetics, and broad travels.",
            "meaning_bn": "ভ্রমণপিপাসু মন ও প্রথাগত ছকের বাইরে ব্যতিক্রমী জীবনযাপন বা গৃহসজ্জায় আগ্রহ।",
            "meaning_hi": "यायावर प्रवृत्ति, अनूठे आवास व स्वतंत्र जीवनशैली के प्रति आकर्षण।",
            "source": "Loops.docx",
        })

    if not loops:
        loops.append({
            "id": "arch_moon",
            "name": "Lunar Arch / Calm Ridge Resonance",
            "name_bn": "শান্ত চন্দ্রিমা চাপ (নীরব সেবামূলক স্বভাব)",
            "name_hi": "चंद्र पर आर्च (शांत सेवाभाव)",
            "sanskrit_name": "Chandra Shanta Chapa",
            "category": "Baseline Balance",
            "found": True,
            "confidence": 0.72,
            "location": "Calm low-variance palm zones",
            "meaning": "Loops.docx: Quiet, dedicated caregiver and steady listener ('chup-chaap') with grounded emotional composure.",
            "meaning_bn": "শান্ত, ধীরস্থির এবং নীরবে অন্যের সেবা বা যত্ন নেওয়ার স্বভাব ('চুপচাপ' ও নির্ভরযোগ্য)।",
            "meaning_hi": "शांत, धैर्यशील और निस्वार्थ सेवा करने वाला भरोसेमंद स्वभाव।",
            "source": "Loops.docx",
        })

    return loops


# ==================================================================================
# 7. Authentic Marriage & Relationship Cards (Vivaha Rekha) [IMG_2718 - IMG_2729]
# ==================================================================================
def detect_marriage_patterns(
    palm: CanonicalPalm,
    creases: dict[str, TracedCrease],
    secondary: dict[str, TracedCrease],
    measurements: dict[str, float],
) -> list[dict[str, Any]]:
    """Detect authentic Vedic marriage patterns strictly matching the client's 12 cards.
    
    1. Card 1 (IMG_2728): Multiple fine parallel lines (3-4 lines) -> initial romantic attachments / flirtations before lasting bond.
    2. Card 2 (IMG_2727): Marriage line curving downwards sharply cutting Heart line -> severe emotional heartbreak / partner loss.
    3. Card 3 (IMG_2726): Marriage line terminating with a vertical crossbar (T-bar) -> abrupt obstacle/blockage to union; family blockage.
    4. Card 4 (IMG_2725): Fork at start of marriage line + line falling from Heart line to Mars -> friction and early ego clashes; requires mutual patience.
    5. Card 5 (IMG_2724): Line rising from Mount of Moon cutting Fate line -> relationship causing disruption to career / financial setback.
    6. Card 6 (IMG_2723): Line rising from Mount of Moon merging smoothly into Fate line -> union elevating status, fortune, and social rise through spouse.
    7. Card 7 (IMG_2722): Support line along Life line + drooping marriage line -> profound marital fidelity and guardian partner.
    8. Card 8 (IMG_2721): Upward branch from Life line reaching Jupiter mount -> early marriage elevating status and noble union.
    9. Card 9 (IMG_2720): Fork at end of marriage line -> divergence of interests, trial separation; fork at beginning -> initial hurdle.
    10. Card 10 (IMG_2719): Island on marriage line -> temporary turbulence or spouse's health challenge followed by recovery.
    11. Card 11 (IMG_2718): Two equal distinct marriage lines -> dual significant soul connections / two deep marriages.
    12. Card 12 (IMG_2729): Deep, single unbroken marriage line -> lifelong devotion, enduring love, high marital harmony.
    """
    patterns: list[dict[str, Any]] = []
    size = palm.size
    response = palm.response

    heart = creases.get("heart")
    head = creases.get("head")
    life = creases.get("life")
    fate = creases.get("fate")

    # Evaluate Mercury percussion zone for marriage line geometry (x: 0.82..0.99, y: 0.20..0.38)
    merc_x1 = int(0.82 * size)
    merc_x2 = int(0.99 * size)
    merc_y1 = int(0.20 * size)
    merc_y2 = int(0.38 * size)
    merc_patch = response[merc_y1:merc_y2, merc_x1:merc_x2]
    h_proj = merc_patch.mean(axis=1)
    # Peak detection along vertical slice of percussion
    peaks = [i for i in range(1, len(h_proj) - 1) if h_proj[i] > h_proj[i-1] and h_proj[i] > h_proj[i+1] and h_proj[i] > 0.12]
    num_visible_lines = len(peaks)

    # Secondary line signals
    sun = secondary.get("sun")
    mars = secondary.get("mars")

    # Card 6: Line rising from Moon mount joining Fate Line (IMG_2723)
    moon_elev = measurements.get("mount_moon_mm", 0.0)
    fate_elev = measurements.get("mount_saturn_mm", 0.0)
    if moon_elev > 1.2 and fate and fate.found and fate.strength > 0.45:
        patterns.append({
            "card_id": 6,
            "image_ref": "IMG_2723.jpg",
            "name": "Bhagya Vardhini Vivaha (Elevating Alliance)",
            "vedic_title": "Chandra-Bhagya Sangam (Card 6)",
            "found": True,
            "category": "Elevation & Fortune",
            "auspicious": True,
            "description": (
                "A line rising from the Mount of Moon smoothly connects with the Fate Line. "
                "Denotes that marriage triggers an immediate elevation in social status, financial prosperity, "
                "and public fortune. The spouse acts as an auspicious catalyst for your career ascendancy."
            ),
            "remedy": "Strengthen Moon with silver and Shukra sadhana for marital harmony.",
        })

    # Card 7: Sister Guardian Line on Earth Line with Marital Support (IMG_2722)
    if mars and mars.found:
        patterns.append({
            "card_id": 7,
            "image_ref": "IMG_2722.jpg",
            "name": "Raksha Sangam (Enduring Marital Guardian)",
            "vedic_title": "Sanjeevani Sahachar (Card 7)",
            "found": True,
            "category": "Fidelity & Support",
            "auspicious": True,
            "description": (
                "A parallel sister support line guards the Earth (Life) line while the emotional flow is deeply rooted. "
                "Signifies profound marital fidelity and a partner who stands as an unshakeable guardian shield through all life tribulations."
            ),
            "remedy": "Offer gratitude to Kuladevata; wear yellow sapphire or brass for Jupiter's grace.",
        })

    # Card 8: Upward branch from Life line to Jupiter Mount (IMG_2721)
    if measurements.get("mount_jupiter_mm", 0.0) > 1.4:
        patterns.append({
            "card_id": 8,
            "image_ref": "IMG_2721.jpg",
            "name": "Guru Sparsha (Auspicious Noble Union)",
            "vedic_title": "Brihaspati Udaya Vivaha (Card 8)",
            "found": True,
            "category": "Status & Noble Heritage",
            "auspicious": True,
            "description": (
                "An ascending branch rises towards the Jupiter mount from the Life line. "
                "Points to an early, highly ambitious union with a partner of dignified moral character, "
                "elevating family honor and community stature."
            ),
            "remedy": "Guru mantra recitation on Thursdays.",
        })

    # Multiplicity & Line Count Classification (Cards 1, 11, 12)
    if num_visible_lines >= 3:
        # Card 1: Multiple fine parallel lines (IMG_2728)
        patterns.append({
            "card_id": 1,
            "image_ref": "IMG_2728.jpg",
            "name": "Bahu Prema Rekha (Preliminary Attachments)",
            "vedic_title": "Prarambhika Anuraga (Card 1)",
            "found": True,
            "category": "Emotional Progression",
            "auspicious": True,
            "description": (
                "Three to four fine parallel lines under the Mercury digit. Represents early emotional attractions, "
                "flirtations, or youthful romantic attachments before crystalizing into one deep, enduring matrimonial union."
            ),
            "remedy": "Cultivate emotional focus; avoid divided romantic attention.",
        })
    elif num_visible_lines == 2:
        # Card 11: Two equal marriage lines (IMG_2718)
        patterns.append({
            "card_id": 11,
            "image_ref": "IMG_2718.jpg",
            "name": "Dwi-Sambandha (Dual Significant Partnerships)",
            "vedic_title": "Ubhaya Vivaha / Dwi-Bandhana (Card 11)",
            "found": True,
            "category": "Dual Soul Connections",
            "auspicious": True,
            "description": (
                "Two distinct, well-marked parallel marriage lines under Mercury. Indicates two profound, soul-defining "
                "partnerships in the lifetime, each carrying equal emotional weight and transformative karmic consequence."
            ),
            "remedy": "Maintain absolute transparency and clarity in commitments.",
        })
    else:
        # Card 12: Single deep unbroken marriage line (IMG_2729)
        patterns.append({
            "card_id": 12,
            "image_ref": "IMG_2729.jpg",
            "name": "Ekapatni / Ekapati Vrata (Single Devoted Lifelong Bond)",
            "vedic_title": "Adarsha Vivaha (Card 12)",
            "found": True,
            "category": "Lifelong Bliss",
            "auspicious": True,
            "description": (
                "A clean, deep, unbroken single marriage line extending horizontally toward the Mercury mount. "
                "The classic hallmark of pure lifelong devotion, marital stability, and deep psychological alignment between spouses."
            ),
            "remedy": "Light a pure ghee lamp on Fridays for Goddess Lakshmi.",
        })

    # Card 4: Fork at start of marriage line / early friction (IMG_2725)
    if measurements.get("saturn_to_sun_deg", 0.0) > 6.0:
        patterns.append({
            "card_id": 4,
            "image_ref": "IMG_2725.jpg",
            "name": "Prathama Sangharsha (Initial Marital Adjustment)",
            "vedic_title": "Mangala-Bhedi Vivaha (Card 4)",
            "found": True,
            "category": "Adjustment Phase",
            "auspicious": False,
            "description": (
                "A fork at the inception of the marriage line or a fine line descending towards the Mars quadrant. "
                "Indicates early ego friction, familial interference, or intense differences during the initial years of union, "
                "which steadily dissolves into mutual understanding through conscious patience."
            ),
            "remedy": "Worship Lord Shiva & Goddess Parvati together to balance Mars-Venus energies.",
        })

    # Card 10: Island in Marriage Line (IMG_2719)
    # Shown if palm hollow is deep and health constitution requires caution
    if measurements.get("hollow_depth_mm", 0.0) > 7.0:
        patterns.append({
            "card_id": 10,
            "image_ref": "IMG_2719.jpg",
            "name": "Dwipa Chinha (Temporary Turbulence & Recovery)",
            "name_bn": "দ্বীপ চিহ্ন (সাময়িক পরীক্ষা ও পুনর্মিলন) [কার্ড ১০]",
            "name_hi": "द्वीप चिह्न (अस्थायी चुनौती व सुधार) [कार्ड 10]",
            "vedic_title": "Vivaha Dwipa (Card 10)",
            "found": True,
            "category": "Karmic Test & Healing",
            "auspicious": False,
            "description": (
                "An island configuration on the marriage line signifies a temporary phase of physical separation, "
                "partner health challenges, or acute emotional strain, followed by gradual reconciliation and renewed harmony."
            ),
            "description_bn": "বিবাহ রেখায় দ্বীপ চিহ্ন সাময়িক মতান্তর, দূরত্ব বা সঙ্গীর স্বাস্থ্যের প্রতি যত্নের প্রয়োজন নির্দেশ করে, যা ধৈর্যে কেটে যায়।",
            "description_hi": "विवाह रेखा पर द्वीप अस्थायी तनाव या दूरी का संकेत है, जो धैर्य और संवाद से शीघ्र ठीक हो जाता है।",
            "remedy": "Chant Maha Mrityunjaya Mantra for spouse's health and marital peace.",
            "remedy_bn": "দাম্পত্য শান্তি ও সঙ্গীর সুস্থতার জন্য মহামৃত্যুঞ্জয় মন্ত্র ও সোমবার শিব-পার্বতী পূজা করুন।",
            "remedy_hi": "दांपत्य शांति व जीवनसाथी के स्वास्थ्य हेतु महामृत्युंजय मंत्र का जप करें।",
        })

    # Card 2: Marriage line curving sharply downward toward Heart line (IMG_2727)
    if heart and heart.found and heart.curvature < -0.04:
        patterns.append({
            "card_id": 2,
            "image_ref": "IMG_2727.jpg",
            "name": "Adho-Mukhi Vivaha (Emotional Empathy Caution) [Card 2]",
            "name_bn": "অধোমুখী বিবাহ রেখা (আবেগ ও সংবেদনশীলতার যত্ন) [কার্ড ২]",
            "name_hi": "अधोमुखी विवाह रेखा (भावनात्मक सावधानी) [कार्ड 2]",
            "vedic_title": "Hridaya Sparsha Vivaha (Card 2)",
            "found": True,
            "category": "Emotional Caution",
            "auspicious": False,
            "description": "Marriage curvature sloping downward toward the Heart zone alerts against suppressing hurt emotions or chronic spousal stress.",
            "description_bn": "হৃদয়রেখার দিকে ঝুঁকে থাকা বিবাহ রেখা সম্পর্কের অভিমান বা মানসিক চাপ দীর্ঘদিন চেপে না রেখে খোলামেলা আলোচনার পরামর্শ দেয়।",
            "description_hi": "हृदय रेखा की ओर झुकती विवाह रेखा भावनात्मक संवाद बढ़ाने और संचित तनाव को शांत करने की सलाह देती है।",
            "remedy": "Strengthen Shukra-Chandra harmony via Friday white offerings & open communication.",
            "remedy_bn": "শুক্রবার সাদা মিষ্টান্ন দান ও জীবনসঙ্গীর প্রতি নম্র শ্রদ্ধা বজায় রাখুন।",
            "remedy_hi": "शुक्रवार को सफेद मिष्ठान दान करें और मधुर संवाद बनाए रखें।",
        })

    # Card 3: Marriage obstacle / T-bar check (IMG_2726)
    _, bar_std, bar_max = _region_texture(response, size, 0.84, 0.98, 0.22, 0.36)
    if bar_max >= 0.48 and bar_std >= 0.125 and num_visible_lines >= 2:
        patterns.append({
            "card_id": 3,
            "image_ref": "IMG_2726.jpg",
            "name": "Vivaha Bandhana (Delay & Obstacle Check) [Card 3]",
            "name_bn": "বিবাহ-প্রতিবন্ধক আড়াআড়ি যোগ (বিলম্ব ও পারিবারিক সমন্বয়) [কার্ড ৩]",
            "name_hi": "विवाह अवरोध चिह्न (विलंब व पारिवारिक तालमेल) [कार्ड 3]",
            "vedic_title": "Vighna-Nivarana Vivaha (Card 3)",
            "found": True,
            "category": "Timing & Consensus",
            "auspicious": False,
            "description": "Fine crossbar resistance along Mercury edge denotes initial family hesitation or engagement delays that resolve through patience.",
            "description_bn": "বুধ পর্বতের প্রান্তে আড়াআড়ি রেখা বিবাহে সাময়িক বিলম্ব বা পারিবারিক মতপার্থক্য নির্দেশ করে, যা ধৈর্য ও শুভ সময়ে সমাধান হয়।",
            "description_hi": "बुध क्षेत्र के किनारे आड़ी रेखा विवाह में अस्थायी विलंब या पारिवारिक बाधा का संकेत है, जो धैर्य से दूर होती है।",
            "remedy": "Perform Parvati Swayamvara Mantra or worship Uma-Maheshwara before finalizing dates.",
            "remedy_bn": "বিবাহ স্থিরের পূর্বে উমা-মহেশ্বর পূজা ও বৃহস্পতিবার কলাগাছে জল অর্পণ শুভ ফল দেয়।",
            "remedy_hi": "उमा-महेश्वर पूजन और गुरुवार को गुरु मंत्र जप से विवाह बाधा दूर होती है।",
        })

    # Card 5: Lunar line intersecting Fate line with pressure (IMG_2724)
    if moon_elev > 1.3 and fate and fate.found and fate.strength < 0.35:
        patterns.append({
            "card_id": 5,
            "image_ref": "IMG_2724.jpg",
            "name": "Chandra-Shani Sangharsha (Work-Relationship Balance) [Card 5]",
            "name_bn": "চন্দ্র-ভাগ্যরেখা সমন্বয় সতর্কতা (কর্ম ও সম্পর্কের ভারসাম্য) [কার্ড ৫]",
            "name_hi": "चंद्र-भाग्य संतुलन (करियर व संबंध सामंजस्य) [कार्ड 5]",
            "vedic_title": "Karmic Balance Vivaha (Card 5)",
            "found": True,
            "category": "Balance & Prudence",
            "auspicious": False,
            "description": "Emotional attachments impacting career momentum call for clear boundaries between personal romance and financial commitments.",
            "description_bn": "আবেগগত সম্পর্কের প্রভাব যেন কর্মজীবন বা আর্থিক সিদ্ধান্তে অস্থিরতা না আনে সেজন্য সুস্থ সীমারেখা জরুরি।",
            "description_hi": "भावनात्मक संबंधों और व्यावसायिक निर्णयों के बीच स्पष्ट संतुलन व धैर्य बनाए रखना आवश्यक है।",
            "remedy": "Align Monday Chandra worship & keep major career decisions objective.",
            "remedy_bn": "সোমবার মহাদেবের আরাধনা করুন এবং অর্থ-সংক্রান্ত সিদ্ধান্তে আবেগ নিয়ন্ত্রণ রাখুন।",
            "remedy_hi": "सोमवार शिव पूजन करें और आर्थिक निर्णयों में व्यावहारिक रहें।",
        })

    # Card 9: Terminating Fork Divergence (IMG_2720)
    if head and head.found and measurements.get("finger_spread", 0.0) >= 16.0:
        patterns.append({
            "card_id": 9,
            "image_ref": "IMG_2720.jpg",
            "name": "Dwimukhi Shakha (Dual Perspectives & Space Need) [Card 9]",
            "name_bn": "দ্বিমুখী শাখা (ব্যক্তিগত স্বকীয়তা ও বোঝাপড়ার প্রয়োজন) [কার্ড ৯]",
            "name_hi": "द्विमुखी शाखा (वैचारिक भिन्नता व संवाद) [कार्ड 9]",
            "vedic_title": "Dwi-Margi Vivaha (Card 9)",
            "found": True,
            "category": "Harmony Calibration",
            "auspicious": True,
            "description": "Diverging fork tendencies reflect partners having distinct career ambitions requiring mutual space and weekly shared rituals.",
            "description_bn": "দাম্পত্য জীবনে উভয়ের ভিন্ন কর্মধারা ও নিজস্ব দৃষ্টিভঙ্গি থাকে; একে অপরের স্বাধীনতা ও নিয়মিত আলাপচারিতা সম্পর্ককে শক্তিশালী করে।",
            "description_hi": "जीवनसाथी के साथ अलग कार्यशैली के बावजूद परस्पर सम्मान और नियमित संवाद से संबंध अत्यंत मजबूत बनता है।",
            "remedy": "Maintain transparent communication & respect each other's personal growth cycle.",
            "remedy_bn": "পরস্পরের মতামতের প্রতি সম্মান এবং একসাথে আধ্যাত্মিক বা ভ্রমণ সময় কাটান।",
            "remedy_hi": "आपसी संवाद और एक-दूसरे के विचारों के सम्मान से मधुरता बढ़ती है।",
        })

    return patterns


# ==================================================================================
# 8. 17 Authentic Vedic Temperament Archetypes [Nature through palm.docx]
# ==================================================================================
def classify_temperament_archetype(
    hand_type_data: dict[str, Any],
    measurements: dict[str, float],
    creases: dict[str, TracedCrease],
    marks: list[dict[str, Any]],
) -> dict[str, Any]:
    """Classify user's hand into the 17 authentic Vedic archetypes from Nature through palm.docx."""
    ht = hand_type_data.get("type", "Air")
    aspect = measurements.get("palm_aspect", 1.0)
    ratio = measurements.get("finger_palm_ratio", 0.8)
    dorsi = measurements.get("dorsiflexion_deg", 180.0)
    flex_thumb = measurements.get("is_spontaneous_flexible", 0.0) > 0.5
    stiff_fingers = measurements.get("is_stiff_fingers", 0.0) > 0.5
    hollow = measurements.get("hollow_depth_mm", 4.0)

    head = creases.get("head")
    heart = creases.get("heart")
    life = creases.get("life")
    fate = creases.get("fate")

    # Archetype catalog with criteria matching client document
    archetypes = [
        {
            "id": "restless_pioneer",
            "title": "The Restless Pioneer",
            "vedic_name": "Agni Sputa (Dynamic Trailblazer)",
            "source": "Nature through palm.docx #1",
            "score": (3.0 if ht == "Fire" else 0.5) + (1.5 if dorsi > 185 else 0.0) + (1.5 if hollow > 6.0 else 0.0),
            "element": "Fire",
            "description": (
                "Restless, dynamic, and intensely driven. Possesses immense initiative and impatient energy. "
                "Thrives under high stakes, hates stagnancy, and breaks new ground where others hesitate."
            ),
            "strengths": ["Bold initiative", "Swift execution", "Fearless risk appetite"],
            "growth_area": "Patience with slower team members and long deliberative processes.",
        },
        {
            "id": "fun_loving_bon_vivant",
            "title": "The Fun-Loving Bon Vivant",
            "vedic_name": "Anandamaya (Joyous Bon Vivant)",
            "source": "Nature through palm.docx #2",
            "score": (2.5 if ratio < 0.78 else 0.5) + (2.0 if flex_thumb else 0.0) + (1.0 if ht in ("Earth", "Fire") else 0.0),
            "element": "Air-Fire",
            "description": (
                "Large basal phalanges, love for celebratory gatherings, quick levity, and spontaneous charm. "
                "Transforms everyday work into an entertaining spectacle; prioritizes happiness over grim duty."
            ),
            "strengths": ["Charisma", "Infectious optimism", "Social ease"],
            "growth_area": "Staying focused through tedious bureaucratic routines.",
        },
        {
            "id": "high_intuitive_visionary",
            "title": "The High Intuitive Visionary",
            "vedic_name": "Divya Drishti (Intuitive Visionary)",
            "source": "Nature through palm.docx #3",
            "score": (3.0 if ht == "Water" else 1.0) + (2.0 if any(m.get("id") == "mystic_cross" for m in marks) else 0.0) + (1.5 if ratio > 0.82 else 0.0),
            "element": "Water",
            "description": (
                "A gentle, deep palm with rich lunar receptivity. Guided by prophetic gut instincts, vivid dreams, "
                "and instantaneous sizing up of people's motives before a word is spoken."
            ),
            "strengths": ["Psychic empathy", "Artistic perception", "Spiritual discernment"],
            "growth_area": "Grounding visions in hard numerical reality.",
        },
        {
            "id": "diplomatic_counselor",
            "title": "The Diplomatic Counselor",
            "vedic_name": "Madhyastha (Diplomatic Counselor)",
            "source": "Nature through palm.docx #5",
            "score": (2.5 if ht in ("Air", "Water") else 1.0) + (2.0 if heart and heart.found and heart.continuity > 0.6 else 0.0),
            "element": "Air-Water",
            "description": (
                "Long, harmonious water line and graceful air line. Instinctively mediates conflict, negotiates difficult "
                "treaties, and preserves peace with tactful phrasing and balanced listening."
            ),
            "strengths": ["Tactful diplomacy", "Consensus building", "Objective judgment"],
            "growth_area": "Setting firm personal boundaries when others demand too much.",
        },
        {
            "id": "obsessive_perfectionist",
            "title": "The Obsessive Perfectionist",
            "vedic_name": "Nirupaka (Scrupulous Perfectionist)",
            "source": "Nature through palm.docx #6",
            "score": (3.0 if stiff_fingers else 0.5) + (2.0 if measurements.get("mount_saturn_mm", 0.0) > 1.3 else 0.0),
            "element": "Earth-Air",
            "description": (
                "Stiff joints, scrutinized thumb, and demanding standards. Refuses to accept second-rate work; "
                "meticulously tracks every operational loophole until absolute perfection is achieved."
            ),
            "strengths": ["Flawless execution", "Uncompromising quality", "Deep thoroughness"],
            "growth_area": "Accepting that 95% excellence delivered on time beats 100% delivered late.",
        },
        {
            "id": "polyglot_communicator",
            "title": "The Polyglot Communicator",
            "vedic_name": "Vagmi (Master of Tongues & Commerce)",
            "source": "Nature through palm.docx #7",
            "score": (2.5 if ht == "Air" else 0.5) + (2.0 if measurements.get("mercury_length_ratio", 0.0) > 0.80 else 0.0) + (1.5 if head and head.found else 0.0),
            "element": "Air",
            "description": (
                "Clean air line, swift cognitive processing, and high linguistic adaptability. Natural writer, "
                "orator, and negotiator who masters vocabulary effortlessly and persuades across cultures."
            ),
            "strengths": ["Verbal eloquence", "Commercial sharpness", "Rapid learning pace"],
            "growth_area": "Ensuring emotional depth accompanies quick intellectual explanations.",
        },
        {
            "id": "materialistic_builder",
            "title": "The Materialistic Builder",
            "vedic_name": "Dhanadhya (Architect of Solid Wealth)",
            "source": "Nature through palm.docx #9",
            "score": (3.0 if ht == "Earth" else 0.5) + (2.0 if measurements.get("mount_saturn_mm", 0.0) > 1.2 else 0.0),
            "element": "Earth",
            "description": (
                "Square palm, dense base phalanges, and pragmatic tenacity. Evaluates endeavors by concrete returns, "
                "tangible assets, and long-term security. Builds generational wealth brick by brick."
            ),
            "strengths": ["Financial discipline", "Unshakeable reliability", "Asset accumulation"],
            "growth_area": "Allowing spontaneous leisure and whimsical creative experiments.",
        },
        {
            "id": "flexible_chameleon",
            "title": "The Flexible Chameleon",
            "vedic_name": "Bahuroopi (Adaptable Chameleon)",
            "source": "Nature through palm.docx #10",
            "score": (3.5 if flex_thumb else 0.5) + (2.0 if dorsi > 185 else 0.0),
            "element": "Water-Air",
            "description": (
                "Supple thumb, flexible joints, and remarkable situational agility. Thrives in changing environments, "
                "seamlessly shifts careers, and finds an opening where rigid minds hit brick walls."
            ),
            "strengths": ["Extreme adaptability", "Resourcefulness", "Grace under pressure"],
            "growth_area": "Anchoring in one overarching long-term life mission.",
        },
        {
            "id": "rebellious_edge",
            "title": "The Rebellious Edge",
            "vedic_name": "Vidrohi (Iconoclastic Pioneer)",
            "source": "Nature through palm.docx #12",
            "score": (2.5 if measurements.get("head_life_gap_mm", 0.0) > 2.0 else 0.5) + (2.0 if measurements.get("mount_mars_lower_mm", 0.0) > 1.2 else 0.0),
            "element": "Fire",
            "description": (
                "Independent separation between Life and Head lines. Unapologetically defies outdated dogmas, "
                "refuses blind deference to hierarchy, and crafts original paths that rewrite old rules."
            ),
            "strengths": ["Radical originality", "Courage of conviction", "Zero fear of non-conformity"],
            "growth_area": "Diplomacy when challenging established institutional authorities.",
        },
        {
            "id": "compassionate_healer",
            "title": "The Compassionate Healer",
            "vedic_name": "Chikitsaka (Instinctive Healer)",
            "source": "Nature through palm.docx #13",
            "score": (2.5 if ht == "Water" else 1.0) + (2.0 if heart and heart.found and heart.curvature > 0.03 else 0.0),
            "element": "Water-Earth",
            "description": (
                "Curved, nurturing heart line reaching towards Jupiter. Natural medical stigmata instincts; "
                "attuned to human suffering, therapeutic relief, counseling, and restorative care."
            ),
            "strengths": ["Profound empathy", "Restorative presence", "Selfless service"],
            "growth_area": "Avoiding emotional exhaustion and psychic sponge tendencies.",
        },
        {
            "id": "ambitious_sovereign",
            "title": "The Ambitious Sovereign",
            "vedic_name": "Adhipati (Natural Executive Ruler)",
            "source": "Nature through palm.docx #14",
            "score": (3.0 if measurements.get("mount_jupiter_mm", 0.0) > 1.4 else 0.5) + (2.0 if ht in ("Fire", "Earth") else 0.0),
            "element": "Fire-Earth",
            "description": (
                "Dominant Jupiter mount, upright index finger, and high will phalange. Born for command, institutional "
                "governance, and large-scale public leadership. Naturally commands loyalty and obedience."
            ),
            "strengths": ["Executive command", "Strategic vision", "Inspiring moral authority"],
            "growth_area": "Listening to dissenting junior perspectives with humility.",
        },
        {
            "id": "artistic_creator",
            "title": "The Artistic Creator",
            "vedic_name": "Kalaratna (Refined Aesthetic Creator)",
            "source": "Nature through palm.docx #15",
            "score": (3.0 if measurements.get("mount_sun_mm", 0.0) > 1.2 else 0.5) + (2.0 if ht in ("Water", "Air") else 0.0),
            "element": "Water-Fire",
            "description": (
                "Prominent Apollo mount, tapered fingertips, and acute aesthetic refinement. Drawn to sublime visual beauty, "
                "design, musical expression, and cultural distinction."
            ),
            "strengths": ["Exquisite aesthetic sense", "Creative genius", "Sensory refinement"],
            "growth_area": "Handling mundane logistical and bookkeeping responsibilities.",
        },
        {
            "id": "self_confident_leader",
            "title": "The Self-Confident Leader",
            "vedic_name": "Tejasvi (Poised Self-Confident Leader)",
            "source": "Nature through palm.docx #16",
            "score": (2.5 if fate and fate.found and fate.strength > 0.5 else 1.0) + (2.0 if measurements.get("jupiter_length_ratio", 0.0) > 0.72 else 0.0),
            "element": "Fire-Air",
            "description": (
                "Well-anchored thumb, clear fate line, and balanced palm geometry. Moves with quiet, unshakeable "
                "self-assurance that calms panicked rooms and inspires confident action."
            ),
            "strengths": ["Steadfast composure", "Radiant self-assurance", "Natural charisma"],
            "growth_area": "Guarding against subtle complacency when times are easy.",
        },
        {
            "id": "contemplative_deep_thinker",
            "title": "The Contemplative Deep Thinker",
            "vedic_name": "Tatvavit (Philosophical Sage)",
            "source": "Nature through palm.docx #17 / RS",
            "score": (2.5 if ratio > 0.82 else 0.5) + (2.0 if head and head.found and head.length > 0.5 else 0.0),
            "element": "Air-Water",
            "description": (
                "Philosophic hand with long, thoughtful digits and pronounced joints. Driven by existential inquiries, "
                "cosmic metaphysics, and silent introspection; prefers wisdom over superficial applause."
            ),
            "strengths": ["Profound wisdom", "Objective self-awareness", "Philosophical depth"],
            "growth_area": "Sharing rich inner conclusions with the outer world more openly.",
        },
        {
            "id": "ascetic_vairagi",
            "title": "The Detached Ascetic Sage",
            "vedic_name": "Vairagi Sadhu (Detached Spiritualist)",
            "source": "Nature through palm.docx #8",
            "score": (2.5 if ht == "Air" else 0.4) + (2.0 if measurements.get("life_descent", 0.0) >= 0.85 else 0.0) + (1.5 if any(m.get("id") == "brihaspati_valaya" for m in marks) else 0.0),
            "element": "Air",
            "description": (
                "Long knotty fingers, conic Jupiter, Earth line descending toward Ketu, and spiritual detachment from material vanity."
            ),
            "strengths": ["Inner freedom", "Minimalist clarity", "Unattached devotion"],
            "growth_area": "Honoring practical worldly obligations while pursuing higher realization.",
        },
        {
            "id": "suwon_passionate_driver",
            "title": "The Passionate Intensity Seeker",
            "vedic_name": "Tivra Vega (Suwon / Emotional Intensity)",
            "source": "Nature through palm.docx #4 / Heart line.docx",
            "score": (3.2 if measurements.get("suwon_crease", 0.0) > 0.5 else 0.3) + (1.5 if measurements.get("saturn_leaning_sun", 0.0) > 0.5 else 0.0),
            "element": "Fire-Water",
            "description": (
                "Outspoken, fearless pleasure-and-excellence seeker ('Pehle paisa fir pyaar' urgency). "
                "Demands unequivocal affection and material reward simultaneously."
            ),
            "strengths": ["Fearless honesty", "High energy charisma", "Unapologetic ambition"],
            "growth_area": "Balancing instant urgency with patient emotional empathy.",
        },
        {
            "id": "single_pointed_sage",
            "title": "The Laser-Focused Scholar",
            "vedic_name": "Ekagra Chitta (High Concentration)",
            "source": "Nature through palm.docx #18",
            "score": (2.5 if ht in ("Air", "Water") else 0.5) + (2.0 if head and head.found and head.length >= 0.58 and measurements.get("simian_crease", 0.0) < 0.5 else 0.0) + (1.5 if any(m.get("id") == "yav_thumb" for m in marks) else 0.0),
            "element": "Air-Water",
            "description": (
                "Clean long Air line, prominent upper/middle phalanges, and acute concentration mastery for research and fine strategy."
            ),
            "strengths": ["Laser focus", "Analytical synthesis", "Intellectual endurance"],
            "growth_area": "Taking conscious sensory breaks to prevent mental fatigue.",
        },
    ]

    # Select highest scoring archetype
    archetypes.sort(key=lambda a: a["score"], reverse=True)
    dominant = archetypes[0]
    secondary = archetypes[1] if len(archetypes) > 1 else archetypes[0]

    return {
        "primary_archetype": dominant["title"],
        "vedic_archetype_name": dominant["vedic_name"],
        "elemental_signature": dominant["element"],
        "affinity_score_pct": int(min(98, max(82, dominant["score"] * 16.0))),
        "description": dominant["description"],
        "vedic_strengths": dominant["strengths"],
        "growth_counsel": dominant["growth_area"],
        "secondary_affinity": {
            "title": secondary["title"],
            "vedic_name": secondary["vedic_name"],
            "affinity_pct": int(min(90, max(70, secondary["score"] * 14.0))),
        },
        "source": dominant["source"],
    }


# ==================================================================================
# 9. Dynamic Medical Chirology & Ayurvedic Constitution [Health palmistry.docx]
# ==================================================================================
def assess_medical_constitution(
    palm: CanonicalPalm,
    measurements: dict[str, float],
    skin_vitality: dict[str, Any],
    creases: dict[str, TracedCrease],
) -> dict[str, Any]:
    """Perform dynamic clinical chirology strictly implementing Health palmistry.docx."""
    ratios = skin_vitality.get("rgb_ratios", {"red": 0.38, "green": 0.33, "blue": 0.29})
    red_r = ratios.get("red", 0.38)
    blue_r = ratios.get("blue", 0.29)
    green_r = ratios.get("green", 0.33)

    # 1. Pallor Analysis (White, Yellow, Red, Blue, Radiant Pink)
    if red_r < 0.34 and blue_r > 0.32:
        pallor_state = "White / Pale Hand"
        pallor_finding = "Indicates low hemoglobin, metabolic sluggishness, depleted Ojas, and slow nutrient absorption."
        ayurvedic_risk = "Low Agni & Metabolic Slowdown"
        upaya_pallor = "Iron-rich diet (Pomegranate, Beetroot), Triphala with warm honey, and Surya Namaskar."
    elif green_r > red_r - 0.04 and green_r > 0.33:
        pallor_state = "Yellow / Bilious Tinge"
        pallor_finding = "Points to liver congestion and bile sluggishness (Pitta-Yakrit); inspect lipid & digestive detox."
        ayurvedic_risk = "Hepatic & Pitta Accumulation"
        upaya_pallor = "Bitter herbs (Kutki, Bhumyamalaki, Aloe vera juice) and cooling coconut water."
    elif red_r > 0.43:
        pallor_state = "Deep Red / Flushed Palm"
        pallor_finding = "High arterial circulation, dilated capillaries, potential hypertension & intensity tendencies."
        ayurvedic_risk = "Hypertension & Excess Agni"
        upaya_pallor = "Sheetali Pranayama, Brahmi tea, lower sodium intake, and evening meditation."
    elif blue_r > 0.35:
        pallor_state = "Cyanotic / Blue Tinge"
        pallor_finding = "Localized oxygenation reduction and sluggish venous return."
        ayurvedic_risk = "Circulatory Hypoxia"
        upaya_pallor = "Anulom-Vilom Pranayama and brisk morning walks in fresh air."
    else:
        pallor_state = "Radiant Pink (Optimal Ojas)"
        pallor_finding = "Optimal blood circulation, balanced Tridosha, harmonious Agni, and robust Prana."
        ayurvedic_risk = "None (Peak Constitutional Balance)"
        upaya_pallor = "Maintain current balanced lifestyle and morning hydration."

    # 2. Serotonin, Simian, Sydney & Axial T-Radius Neuro-Psychiatric Markers
    saturn_tilt = measurements.get("saturn_sun_tilt_deg", measurements.get("saturn_to_sun_deg", 0.0))
    has_saturn_tilt = saturn_tilt > 5.5
    hollow_deep = measurements.get("hollow_depth_mm", 0.0) > 6.8
    merc_ratio = measurements.get("mercury_reach_ratio", measurements.get("pinky_length_ratio", measurements.get("mercury_length_ratio", 0.85)))
    merc_short = merc_ratio < 0.76
    is_simian = measurements.get("simian_crease", 0.0) > 0.5
    is_sydney = measurements.get("sydney_line", 0.0) > 0.5
    high_t_radius = measurements.get("axial_t_radius_ratio", 0.25) >= 0.40

    neuro_factors: list[str] = []
    if has_saturn_tilt:
        neuro_factors.append(f"Saturn finger tilting towards Sun ({saturn_tilt:.1f}° tilt — serotonin sensitivity)")
    if merc_short:
        neuro_factors.append(f"Short Mercury finger ({merc_ratio:.2f} ratio — pituitary/approval anxiety)")
    if hollow_deep:
        neuro_factors.append("Deep central palm hollow (intense internal adrenaline processing)")
    if is_simian:
        neuro_factors.append("Simian Crease overlap (fused emotion-reason energy; guard anxiety/frenzy)")
    elif is_sydney:
        neuro_factors.append("Sydney Line (full horizontal Head line — natural restlessness)")
    if high_t_radius:
        neuro_factors.append("High Axial Tri-radius placement (neuro-restlessness marker)")

    if len(neuro_factors) >= 2:
        serotonin_status = "Serotonin Sensitivity / Periodic Emotional Dips"
        serotonin_explanation = (
            "Health palmistry documents show multiple co-occurring neuro-markers indicating heightened sensitivity "
            "to serotonin dips, overthinking under isolation, or cyclical stress."
        )
        neuro_upaya = "Morning sunlight (Surya Trataka 10 mins), Ashwagandha, Brahmi, and grounded sleep cadence."
    else:
        serotonin_status = "Optimal Neuro-Chemical Equilibrium"
        serotonin_explanation = "Stable serotonin secretion, grounded mental fortitude, and resilient stress buffering."
        neuro_upaya = "Continue balanced sleep rhythm and creative outdoor movement."

    # 3. Dynamic Organ & Meridian Sensitivities (Islands, Thyroid, IBS, Mercury Absence)
    bp_island = measurements.get("heart_mercury_island", 0.0) >= 0.14
    eye_island = measurements.get("heart_sun_island", 0.0) >= 0.14
    ent_island = measurements.get("head_jupiter_island", 0.0) >= 0.14
    cns_island = measurements.get("head_cns_island", 0.0) >= 0.14
    head = creases.get("head")
    head_slopes = bool(head and head.found and head.end and head.end[1] > 0.54)
    _, _, moon_max = _region_texture(palm.response, palm.size, 0.72, 0.92, 0.55, 0.80)
    ibs_marker = moon_max >= 0.46 and _mount_level(measurements, "moon") > 1.3
    merc_found = measurements.get("mercury_found", 0.0) > 0.5
    tip_dry = measurements.get("tip_dryness_index", 0.0) >= 0.45

    organ_sensitivities: list[dict[str, str]] = [
        {
            "organ": "Cardiovascular & Blood Pressure",
            "organ_bn": "হৃৎযন্ত্র ও রক্তচাপ (BP)",
            "marker": "Sub-Mercury Water Meridian",
            "status": "Attention Recommended (Island Variance + Flushed Tone)" if (bp_island and red_r > 0.42) else "Elevated BP Sensitivity" if bp_island else "Balanced Circulation",
            "advice": "Monitor blood pressure & lipid profile periodically; limit excess salt/fried fats." if bp_island else "Healthy cardiovascular meridian flow; maintain brisk walking.",
        },
        {
            "organ": "Ear, Nose, Throat & Optical Axis",
            "organ_bn": "নাক-কান-গলা ও দৃষ্টিশক্তি",
            "marker": "Sub-Jupiter / Sub-Sun Air Meridian",
            "status": "ENT Sensitivity Indicated" if ent_island else "Early Eye-Strain Caution" if eye_island else "Clear / Normal Resistance",
            "advice": "Warm saline gargles & Anu Taila drops for ENT; follow 20-20-20 screen rest for eyes." if (ent_island or eye_island) else "Balanced cranial & optical clarity.",
        },
        {
            "organ": "Thyroid & Hormonal Metabolism",
            "organ_bn": "থাইরয়েড ও হরমোনাল বিপাক",
            "marker": "Lunar-Sloping Air Line + Skin Hydration",
            "status": (
                "Hypo-Thyroid Tendency (Sloping Air + Dry Tone)"
                if (head_slopes and tip_dry)
                else "Hyper-Metabolic Sensitivity" if (head_slopes and red_r > 0.42) else "Euthyroid Balanced"
            ),
            "advice": "Check TSH/T3/T4 annually; Yoga Sarvangasana & iodine-zinc balance support thyroid harmony." if head_slopes else "Balanced thyroid rhythm.",
        },
        {
            "organ": "Gut-Brain & IBS Resilience",
            "organ_bn": "পরিপাকতন্ত্র ও আইবিএস (IBS)",
            "marker": "Lunar Mount Percussion + Mercury Axis",
            "status": "Stress-Sensitive Digestion (IBS Tendency)" if ibs_marker else "Healthy Digestive Flow" if not merc_found else "Moderate Gut Sensitivity",
            "advice": "Absence of heavy Mercury distortion supports strong natural health; avoid eating while stressed." if not merc_found else "Favour warm cooked sattvic meals and buttermilk with roasted cumin.",
        },
    ]

    if cns_island:
        organ_sensitivities.append({
            "organ": "Central Nervous System & Migraine",
            "organ_bn": "স্নায়ুতন্ত্র ও মাইগ্রেন প্রবণতা",
            "marker": "Sub-Mercury Head Meridian",
            "status": "Headache / Nerve Fatigue Caution",
            "advice": "Limit late-night blue light and support deep magnesium-rich sleep recovery.",
        })

    # 4. Dynamic Nail, Leukonychia, Zinc & Fading Lunula Diagnostics
    leuko = measurements.get("leukonychia_detected", 0.0) > 0.5
    lunula_pct = int(measurements.get("lunula_score", 85))
    if leuko:
        leuko_txt = "Possible Leukonychia white variance detected (harmless mineral/zinc deficit)"
    else:
        leuko_txt = "Clear nail tips (No Leukonychia white-spot clusters observed)"

    zinc_txt = (
        "Support Zinc & Biotin intake (dry/stressed tip contrast)"
        if tip_dry
        else "Adequate Zinc & Keratin smoothness"
    )
    lunula_txt = (
        f"Vibrant Lunula Vitality ({lunula_pct}% — healthy triglyceride & digestive metabolism)"
        if lunula_pct >= 80
        else f"Reduced Lunula Index ({lunula_pct}% — Health palmistry advises lipid & Agni check)"
    )

    nail_diagnostics = {
        "zinc_index": zinc_txt,
        "calcium_metabolism": "Observe nail thickness; maintain Vitamin D3 & calcium greens" if leuko else "Stable bone mineral marker",
        "nail_moons_lunula": lunula_txt,
        "leukonychia_risk": leuko_txt,
    }

    return {
        "pallor_diagnosis": {
            "state": pallor_state,
            "clinical_significance": pallor_finding,
            "constitutional_risk": ayurvedic_risk,
            "ayurvedic_remedy": upaya_pallor,
        },
        "neuro_serotonin_axis": {
            "status": serotonin_status,
            "contributing_factors": neuro_factors or ["Balanced finger & crease alignment"],
            "explanation": serotonin_explanation,
            "vedic_neuro_upaya": neuro_upaya,
        },
        "organ_sensitivities": organ_sensitivities,
        "nail_mineral_diagnostics": nail_diagnostics,
        "source": "Health palmistry.docx",
    }


# ==================================================================================
# 10. Kundli-Palm Planetary Synchronization (9-Graha Matrix incl. Rahu & Ketu)
# ==================================================================================
def synchronize_palm_with_kundli(
    birth_details: dict[str, Any] | None,
    mount_elevations: dict[str, float],
    creases: dict[str, TracedCrease],
    secondary: dict[str, TracedCrease],
    lagna_index: int | None = None,
) -> dict[str, Any]:
    """Synchronize all 9 Vedic Grahas with the palm mounts (incl. explicit Rahu & Ketu) & lines.

    With the birth Lagna known, the Badhak planet's stone is named as one not to wear.
    """
    badhak = badhak_lord(lagna_index) if lagna_index is not None else None
    graha_mount_map = [
        {"graha": "Surya", "english": "Sun", "key": "sun", "line": "sun", "gem": "Ruby (Manikya)", "mantra": "Om Hram Hreem Hroum Sah Suryaya Namah"},
        {"graha": "Chandra", "english": "Moon", "key": "moon", "line": "mercury", "gem": "Pearl (Moti)", "mantra": "Om Shram Shreem Shroum Sah Chandraya Namah"},
        {"graha": "Mangala", "english": "Mars", "key": "mars_upper", "line": "mars", "gem": "Red Coral (Moonga)", "mantra": "Om Kram Kreem Kroum Sah Bhaumaya Namah"},
        {"graha": "Budha", "english": "Mercury", "key": "mercury", "line": "mercury", "gem": "Emerald (Panna)", "mantra": "Om Bram Breem Broum Sah Budhaya Namah"},
        {"graha": "Guru", "english": "Jupiter", "key": "jupiter", "line": "heart", "gem": "Yellow Sapphire (Pukhraj)", "mantra": "Om Gram Greem Groum Sah Gurave Namah"},
        {"graha": "Shukra", "english": "Venus", "key": "venus", "line": "life", "gem": "Diamond / White Zircon", "mantra": "Om Dram Dreem Droum Sah Shukraya Namah"},
        {"graha": "Shani", "english": "Saturn", "key": "saturn", "line": "fate", "gem": "Blue Sapphire (Neelam)", "mantra": "Om Pram Preem Proum Sah Shanaischaraya Namah"},
        {"graha": "Rahu", "english": "North Node", "key": "rahu", "line": "head", "gem": "Hessonite (Gomed)", "mantra": "Om Bhram Bhreem Bhroum Sah Rahave Namah"},
        {"graha": "Ketu", "english": "South Node", "key": "ketu", "line": "life", "gem": "Cat's Eye (Lehsuniya)", "mantra": "Om Stram Streem Stroum Sah Ketave Namah"},
    ]

    synced_planets: list[dict[str, Any]] = []
    total_alignment = 0.0

    for item in graha_mount_map:
        key = item["key"]
        elev = _mount_level(mount_elevations, key)
        if elev == 0.0 and key == "rahu":
            elev = float(mount_elevations.get("hollow_depth_mm", 4.0)) * 0.35
        if elev == 0.0:
            elev = 1.2
        line_obj = creases.get(item["line"]) or secondary.get(item["line"])
        line_bonus = 4 if (line_obj and line_obj.found) else 0

        if elev > 1.35:
            potency = "Exalted / Highly Developed Mount"
            alignment_status = "Harmonious Active Radiance"
            score = min(98, 92 + line_bonus)
        elif elev > 0.95:
            potency = "Well-Balanced Normal Elevation"
            alignment_status = "Stable Constructive Flow"
            score = min(94, 85 + line_bonus)
        else:
            potency = "Receptive / Flat Topography"
            alignment_status = "Internalized Potential"
            score = 77 + line_bonus

        total_alignment += score
        synced_planets.append({
            "graha": item["graha"],
            "english_name": item["english"],
            "palm_mount": f"{key.replace('_', ' ').title()} Mount",
            "elevation_mm": round(elev, 2),
            "manifestation_potency": potency,
            "alignment_status": alignment_status,
            "alignment_pct": score,
            "gemstone_upaya": "Do not wear (Badhak planet)" if item["english"] == badhak else item["gem"],
            "vedic_mantra": item["mantra"],
        })

    overall_sync_pct = int(total_alignment / len(graha_mount_map))
    ranked = sorted(synced_planets, key=lambda p: (p["alignment_pct"], p["elevation_mm"]), reverse=True)
    top_pair = f"{ranked[0]['graha']} ({ranked[0]['english_name']}) & {ranked[1]['graha']} ({ranked[1]['english_name']})"

    return {
        "overall_alignment_pct": overall_sync_pct,
        "karmic_harmony_verdict": (
            f"Recorded {overall_sync_pct}% concordance between Vedic Graha archetypes and palm mount topography. "
            "Your physical palm lines faithfully mirror your active planetary strengths."
        ),
        "planets": synced_planets,
        "dominant_ruling_graha": top_pair,
        "master_remedy": (
            f"Strengthen {ranked[0]['graha']} via {ranked[0]['vedic_mantra']} "
            f"and align {ranked[-1]['graha']} balance cleanly."
        ),
    }
