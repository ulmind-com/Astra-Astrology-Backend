"""Palmistry & Samudrika Shastra PDF Dossier Builder (PyMuPDF, EN/BN/HI).

Reuses ReportPdf (Noto Bengali/Devanagari embedded fonts, cover banner, tables,
memory-safe finish) so Palmistry PDFs match Kundli & Report Store print quality.
"""

from __future__ import annotations

import base64
from typing import Any

import pymupdf

from app.services.astrology.kundli_royal_theme import (
    CREAM_FILL_RGB,
    _draw_ornate_box_mupdf,
)
from app.services.report_store.pdf_kit import (
    A4,
    CREAM,
    MARGIN,
    STROKE,
    ReportPdf,
    bullets,
    esc,
    table,
    today,
)
from app.services.report_store.terms import num


def _t(lang: str, en: str, bn: str, hi: str) -> str:
    if lang == "bn":
        return bn
    if lang == "hi":
        return hi
    return en


def _pick(d: dict[str, Any] | None, key: str, lang: str, fallback: str = "") -> str:
    if not isinstance(d, dict):
        return fallback
    val = d.get(f"{key}_{lang}") or d.get(key) or d.get(f"{key}_en") or fallback
    return str(val) if val is not None else fallback


def _decode_data_url(raw: str | None) -> bytes | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        payload = raw.split(",", 1)[1] if "," in raw else raw
        data = base64.b64decode(payload, validate=False)
        return data if len(data) > 128 else None
    except Exception:
        return None


def _draw_cover(pdf: ReportPdf, reading: dict[str, Any], subject_name: str) -> None:
    lang = pdf.lang
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK PALMISTRY DOSSIER",
        _t(
            lang,
            "Vedic Palmistry & Samudrika Report",
            "বৈদিক হস্তরেখা ও সামুদ্রিক শাস্ত্র রিপোর্ট",
            "वैदिक हस्तरेखा एवं सामुद्रिक शास्त्र रिपोर्ट",
        ),
        _t(
            lang,
            "Bilateral Chirology, 3D Mounts, Sacred Chihnas, Height & Kundli Sync",
            "৩ডি পর্বত, রেখা, পবিত্র চিহ্ন, উচ্চতা এবং কুণ্ডলী সামঞ্জস্য বিশ্লেষণ",
            "3डी पर्वत, रेखाएँ, पवित्र चिह्न, ऊँचाई और कुंडली संरेखण विश्लेषण",
        ),
    )

    handedness = str(reading.get("hand") or reading.get("handedness") or "Right").title()
    hand_lbl = _t(
        lang,
        f"{handedness} Hand",
        "বাম হাত (প্রারব্ধ)" if handedness.lower() == "left" else "ডান হাত (পুরুষার্থ)",
        "बायाँ हाथ (प्रारब्ध)" if handedness.lower() == "left" else "दायाँ हाथ (पुरुषार्थ)",
    )
    quality = reading.get("quality_score") or 0
    quality_pct = round(float(quality) * 100 if float(quality) <= 1.0 else float(quality), 1)

    ht = reading.get("hand_type") or {}
    element_title = _pick(ht, "title", lang) or str(ht.get("type") or "Balanced Elemental Hand")
    vedic_shape = _pick(ht, "vedic_shape", lang) or str(ht.get("vedic_shape") or "")

    hp = reading.get("height_prediction") or {}
    height_txt = ""
    if isinstance(hp, dict) and (hp.get("available", True)):
        sel_g = hp.get("selected_gender")
        by_g = hp.get("predictions_by_gender") or {}
        primary_hp = hp.get("primary_prediction") or (
            by_g.get(sel_g) if sel_g and isinstance(by_g, dict) else None
        )
        ft_range = (
            (primary_hp.get("height_range_ft_in") if isinstance(primary_hp, dict) else None)
            or hp.get("predicted_height_range")
        )
        cm_range = (
            (primary_hp.get("height_range_cm") if isinstance(primary_hp, dict) else None)
            or hp.get("predicted_cm_range")
            or ""
        )
        hlen = hp.get("hand_length_cm") or ""
        if ft_range:
            height_txt = f"{ft_range}" + (f" ({cm_range})" if cm_range else "") + (
                f" | Hand: {hlen} cm" if hlen else ""
            )
        elif isinstance(by_g, dict) and by_g.get("male") and by_g.get("female"):
            m_rng = by_g["male"].get("height_range_ft_in")
            f_rng = by_g["female"].get("height_range_ft_in")
            if m_rng and f_rng:
                height_txt = f"M: {m_rng} / F: {f_rng}" + (f" | Hand: {hlen} cm" if hlen else "")
        elif hlen:
            height_txt = f"Hand: {hlen} cm"

    cup_mm = reading.get("palm_cup_depth_mm")
    nvi = reading.get("name_vibration_insight") or {}
    name_num = nvi.get("single_digit") or nvi.get("chaldean_total")

    img_bytes = _decode_data_url(
        reading.get("overlay_image") or reading.get("response_image")
    )

    card_right = A4.width - MARGIN if not img_bytes else A4.width - MARGIN - 175
    box_rect = pymupdf.Rect(MARGIN, y + 6, card_right, y + 215)
    _draw_ornate_box_mupdf(page, box_rect, fill=CREAM_FILL_RGB)

    info_lines = [
        (
            _t(lang, "Seeker Name", "জাতকের নাম", "जातक का नाम"),
            subject_name or _t(lang, "Seeker", "জাতক", "साधक"),
        ),
        (_t(lang, "Analyzed Palm", "বিশ্লেষিত হাত", "विश्लेषित हथेली"), hand_lbl),
        (
            _t(lang, "Hand Constitution", "হাতের প্রকৃতি", "हाथ की प्रकृति"),
            f"{element_title}" + (f" ({vedic_shape})" if vedic_shape else ""),
        ),
        (
            _t(lang, "Scan Precision", "স্ক্যান নিখুঁততা", "स्कैन सटीकता"),
            f"{num(quality_pct, lang)}%",
        ),
    ]
    if height_txt:
        info_lines.append(
            (
                _t(lang, "Biometric Height Est.", "জৈবিক উচ্চতা পূর্বাভাস", "जैविक ऊँचाई अनुमान"),
                height_txt,
            )
        )
    if cup_mm:
        info_lines.append(
            (
                _t(lang, "Plain of Mars Depth", "রাহু/মঙ্গল সমতল গভীরতা", "मंगल क्षेत्र गहराई"),
                f"{cup_mm} mm",
            )
        )
    if name_num:
        info_lines.append(
            (
                _t(lang, "Name Vibration Digit", "নামের কম্পন অঙ্ক", "नाम कम्पन अंक"),
                str(name_num),
            )
        )
    info_lines.append((_t(lang, "Report Date", "তারিখ", "दिनांक"), today(lang)))

    rows_html = "".join(
        f"<p style='margin:0 0 3.5pt 0;font-size:8.3pt;line-height:1.28;'>"
        f"<b style='color:#6E1515;'>{esc(k)}:</b> "
        f"<span style='color:#2A1510;'>{esc(v)}</span></p>"
        for k, v in info_lines
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(box_rect.x0 + 10, box_rect.y0 + 9, box_rect.x1 - 10, box_rect.y1 - 9),
        f"<div>{rows_html}</div>",
        fit=True,
    )

    if img_bytes:
        img_rect = pymupdf.Rect(card_right + 12, y + 6, A4.width - MARGIN, y + 215)
        try:
            _draw_ornate_box_mupdf(page, img_rect, fill=CREAM_FILL_RGB)
            page.insert_image(
                pymupdf.Rect(img_rect.x0 + 4, img_rect.y0 + 4, img_rect.x1 - 4, img_rect.y1 - 18),
                stream=img_bytes,
                keep_proportion=True,
            )
            pdf.html_box(
                batch,
                pymupdf.Rect(img_rect.x0 + 4, img_rect.y1 - 16, img_rect.x1 - 4, img_rect.y1 - 2),
                "<div class='small' style='text-align:center;'>"
                + esc(_t(lang, "AI Traced Palm Mesh", "এআই কররেখা ম্যাপ", "AI हस्तरेखा मानचित्र"))
                + "</div>",
            )
        except Exception:
            pass

    # Brief Vedic overview box below cover card
    karmic = reading.get("karmic_summary") or {}
    karma_text = (
        _pick(karmic, "overall_destiny", lang)
        or _pick(karmic, "summary", lang)
        or _pick(ht, "description", lang)
        or _t(
            lang,
            "Prepared by DivinLink's 21-landmark 3D Palmistry & Samudrika Shastra Engine.",
            "DivinLink-এর ২১-পয়েন্ট ৩ডি পামিস্ট্রি ও সামুদ্রিক শাস্ত্র ইঞ্জিন দ্বারা প্রস্তুত।",
            "DivinLink के 21-बिंदु 3D हस्तरेखा एवं सामुद्रिक शास्त्र इंजन द्वारा निर्मित।",
        )
    )
    overview_rect = pymupdf.Rect(MARGIN, y + 228, A4.width - MARGIN, y + 360)
    pdf.html_box(
        batch,
        overview_rect,
        f"<h2>{esc(_t(lang, 'Executive Samudrika Overview', 'মূল হস্তরেখা সারসংক্ষেপ', 'मुख्य सामुद्रिक सारांश'))}</h2>"
        f"<div class='box'><p>{esc(karma_text)}</p></div>",
    )
    batch.flush()


def _section_creases(reading: dict[str, Any], lang: str) -> str:
    creases = reading.get("creases") or []
    if isinstance(creases, dict):
        creases = list(creases.values())
    if not creases:
        return ""
    rows = []
    for c in creases:
        if not isinstance(c, dict):
            continue
        name = str(c.get("name") or "").replace("_", " ").title()
        elem = str(c.get("elemental_name") or "")
        found = bool(c.get("found", True))
        strength = round(float(c.get("strength") or 0) * 100) if float(c.get("strength") or 0) <= 1.0 else round(float(c.get("strength") or 0))
        term = str(c.get("termination_zone") or "—")
        notes = "; ".join(str(n) for n in (c.get("notes") or [])[:3]) or "—"
        status_html = (
            f"<span class='good'>{esc(_t(lang, 'Detected', 'শনাক্তকৃত', 'पता चला'))}</span>"
            if found
            else f"<span class='mid'>{esc(_t(lang, 'Subtle/Faint', 'সূক্ষ্ম/অস্পষ্ট', 'सूक्ष्म'))}</span>"
        )
        rows.append(
            [
                f"<b>{esc(name)}</b><br/><span class='small'>{esc(elem)}</span>",
                status_html,
                esc(f"{num(strength, lang)}%"),
                esc(term),
                esc(notes),
            ]
        )
    if not rows:
        return ""
    return (
        f"<h2>{esc(_t(lang, '1. Major Palm Creases (Elemental Lines)', '১. প্রধান কররেখা বিশ্লেষণ', '1. प्रमुख हस्तरेखा विश्लेषण'))}</h2>"
        + table(
            [
                _t(lang, "Line", "রেখা", "रेखा"),
                _t(lang, "Status", "অবস্থা", "स्थिति"),
                _t(lang, "Strength", "শক্তি", "शक्ति"),
                _t(lang, "Termination", "সমাপ্তি অঞ্চল", "समाप्ति क्षेत्र"),
                _t(lang, "Observations", "পর্যবেক্ষণ", "निरीक्षण"),
            ],
            rows,
        )
    )


def _section_secondary_and_mounts(reading: dict[str, Any], lang: str) -> str:
    parts: list[str] = []
    sec = reading.get("secondary_lines") or {}
    if isinstance(sec, dict) and sec:
        srows = []
        for k, v in sec.items():
            title = str(k).replace("_", " ").title()
            if isinstance(v, dict):
                present = v.get("present", v.get("found", v.get("detected")))
                desc = _pick(v, "interpretation", lang) or _pick(v, "meaning", lang) or _pick(v, "description", lang) or str(v.get("status") or "")
                badge = (
                    _t(lang, "Present", "উপস্থিত", "उपस्थित")
                    if present is True
                    else (_t(lang, "Absent", "অনুপস্থিত", "अनुपस्थित") if present is False else "—")
                )
                srows.append([f"<b>{esc(title)}</b>", esc(badge), esc(desc or "—")])
            else:
                srows.append([f"<b>{esc(title)}</b>", "—", esc(str(v))])
        if srows:
            parts.append(
                f"<h2>{esc(_t(lang, '2. Secondary Lines (Sun, Mars, Mercury & Marriage)', '২. সূর্য, মঙ্গল, বুধ ও অন্যান্য সূক্ষ্ম রেখা', '2. सूर्य, मंगल, बुध व सहायक रेखाएँ'))}</h2>"
                + table(
                    [_t(lang, "Secondary Line", "রেখা", "रेखा"), _t(lang, "Presence", "উপস্থিতি", "उपस्थिति"), _t(lang, "Signification", "তাৎপর্য", "फल")],
                    srows,
                )
            )

    mounts = reading.get("mount_elevations_3d") or {}
    if isinstance(mounts, dict) and mounts:
        mrows = []
        for mk, mv in mounts.items():
            mname = str(mk).replace("_", " ").title()
            try:
                val_f = float(mv)
                level = _t(lang, "Prominent / Elevated", "উন্নত ও বলবান", "उन्नत व बली") if val_f >= 0.55 else (
                    _t(lang, "Balanced", "সুষম", "संतुलित") if val_f >= 0.3 else _t(lang, "Flat / Subtle", "সমতল", "सम/सामान्य")
                )
                mrows.append([f"<b>{esc(mname)}</b>", esc(f"{val_f:.2f}"), esc(level)])
            except Exception:
                mrows.append([f"<b>{esc(mname)}</b>", esc(str(mv)), "—"])
        parts.append(
            f"<h2>{esc(_t(lang, '3. 3D Planetary Mount Topography', '৩. ৩ডি গ্রহের পর্বত (মাউন্ট) বিশ্লেষণ', '3. 3D ग्रह पर्वत (माउंट) विश्लेषण'))}</h2>"
            + table(
                [_t(lang, "Mount", "পর্বত", "पर्वत"), _t(lang, "Elevation Index", "উচ্চতা সূচক", "उन्नति सूचकांक"), _t(lang, "Strength", "অবস্থা", "स्थिति")],
                mrows,
            )
        )

    return "".join(parts)


def _section_marks_loops_marriage(reading: dict[str, Any], lang: str) -> str:
    parts: list[str] = []
    marks = reading.get("sacred_marks") or []
    if marks:
        rows = []
        for m in marks:
            if isinstance(m, dict):
                title = _pick(m, "name", lang) or str(m.get("mark") or m.get("type") or "Sacred Mark")
                loc = _pick(m, "location", lang) or str(m.get("mount") or "—")
                eff = _pick(m, "meaning", lang) or _pick(m, "description", lang) or str(m.get("significance") or "—")
                rows.append([f"<b>{esc(title)}</b>", esc(loc), esc(eff)])
        if rows:
            parts.append(
                f"<h2>{esc(_t(lang, '4. Sacred Chihnas (Auspicious Palm Marks)', '৪. পবিত্র চিহ্ন ও শুভ যোগ (শঙ্খ/ধ্বজ/ত্রিশূল)', '4. पवित्र चिह्न एवं शुभ योग'))}</h2>"
                + table([_t(lang, "Mark", "চিহ্ন", "चिह्न"), _t(lang, "Location", "অবস্থান", "स्थान"), _t(lang, "Interpretation", "ফলাফল", "फल")], rows)
            )

    loops = reading.get("dermatoglyphic_loops") or []
    if loops:
        lrows = []
        for lp in loops:
            if isinstance(lp, dict):
                title = _pick(lp, "name", lang) or str(lp.get("loop_type") or "Loop")
                mount = _pick(lp, "zone", lang) or str(lp.get("location") or "—")
                eff = _pick(lp, "meaning", lang) or _pick(lp, "description", lang) or "—"
                lrows.append([f"<b>{esc(title)}</b>", esc(mount), esc(eff)])
        if lrows:
            parts.append(
                f"<h2>{esc(_t(lang, '5. Dermatoglyphic Loops & Energy Flows', '৫. করতল লুপ ও সূক্ষ্ম প্রবাহ (Loops Canon)', '5. हथेली लूप एवं ऊर्जा प्रवाह'))}</h2>"
                + table([_t(lang, "Loop", "লুপ", "लूप"), _t(lang, "Zone", "স্থান", "क्षेत्र"), _t(lang, "Traits", "বৈশিষ্ট্য", "विशेषता")], lrows)
            )

    marr = reading.get("marriage_patterns") or []
    if marr:
        mrows = []
        for mr in marr:
            if isinstance(mr, dict):
                pat = _pick(mr, "pattern", lang) or _pick(mr, "title", lang) or "Marriage Line Pattern"
                eff = _pick(mr, "meaning", lang) or _pick(mr, "description", lang) or "—"
                mrows.append([f"<b>{esc(pat)}</b>", esc(eff)])
        if mrows:
            parts.append(
                f"<h2>{esc(_t(lang, '6. Marriage & Relationship Patterns (Vivaha Rekha)', '৬. বিবাহ ও দাম্পত্য রেখা বিচার', '6. विवाह एवं संबंध रेखा विश्लेषण'))}</h2>"
                + table([_t(lang, "Pattern", "রেখার ধরন", "रेखा प्रकार"), _t(lang, "Guidance", "ফলাফল", "फल")], mrows)
            )
    return "".join(parts)


def _section_kundli_sync_medical_and_rules(reading: dict[str, Any], lang: str) -> str:
    parts: list[str] = []

    ft = reading.get("fingers_thumb_analysis") or {}
    if isinstance(ft, dict) and ft:
        ft_rows: list[list[str]] = []
        if ft.get("digit_ratio_2d_4d") is not None:
            r_type = _pick(ft, "digit_ratio_type", lang)
            r_desc = _pick(ft, "digit_ratio_desc", lang)
            ft_rows.append([
                f"<b>{esc(_t(lang, '2D:4D Finger Ratio', '২ডি:৪ডি আঙুল অনুপাত', '2D:4D उंगली अनुपात'))}</b>",
                esc(f"{ft['digit_ratio_2d_4d']} — {r_type}. {r_desc}".strip(" —.")),
            ])
        if ft.get("thumb_class_en") or ft.get("thumb_meaning_en"):
            t_cls = _pick(ft, "thumb_class", lang)
            t_mng = _pick(ft, "thumb_meaning", lang)
            will_l = (
                f" (Will {ft.get('willpower_pct')}% / Logic {ft.get('logic_reasoning_pct')}%)"
                if ft.get("willpower_pct") is not None and ft.get("logic_reasoning_pct") is not None
                else ""
            )
            ft_rows.append([
                f"<b>{esc(_t(lang, 'Thumb Will & Logic', 'বৃদ্ধাঙ্গুষ্ঠ ও ইচ্ছাশক্তি', 'अंगूठा एवं इच्छाशक्ति'))}</b>",
                esc(f"{t_cls}{will_l}: {t_mng}".strip(": ")),
            ])
        for label_en, label_bn, label_hi, key_prefix in (
            ("Phalange Shape", "আঙুলের পর্বের গঠন", "पोर का आकार", "phalange_shape"),
            ("Finger Flexibility", "আঙুলের নমনীয়তা", "उंगलियों का लचीलापन", "flexibility"),
            ("Spread Stance", "আঙুলের বিস্তার", "उंगलियों का फैलाव", "spread_stance"),
            ("Cognitive Pace", "চিন্তা ও সিদ্ধান্তের গতি", "निर्णय गति", "cognitive_pace"),
            ("Nail & Lunula Health", "নখ ও প্রাণশক্তি চিহ্ন", "नाखून स्वास्थ्य", "nail_health"),
        ):
            val = _pick(ft, key_prefix, lang)
            if val:
                ft_rows.append([f"<b>{esc(_t(lang, label_en, label_bn, label_hi))}</b>", esc(val)])
        if not ft_rows:
            for k, v in ft.items():
                lbl = str(k).replace("_", " ").title()
                val = _pick(v, "meaning", lang) if isinstance(v, dict) else (str(v) if not isinstance(v, (dict, list)) else "")
                if val:
                    ft_rows.append([f"<b>{esc(lbl)}</b>", esc(val)])
        if ft_rows:
            parts.append(
                f"<h2>{esc(_t(lang, '7. Fingers, Phalanges & Thumb Power Analysis', '৭. আঙুল ও বৃদ্ধাঙ্গুষ্ঠ বিশ্লেষণ', '7. उंगलियाँ एवं अंगूठा विश्लेषण'))}</h2>"
                + table([_t(lang, "Attribute", "বৈশিষ্ট্য", "विशेषता"), _t(lang, "Reading", "বিবরণ", "विवरण")], ft_rows[:12])
            )

    # Medical constitution & Skin vitality
    med = reading.get("medical_constitution") or {}
    skin = reading.get("skin_vitality") or {}
    arch = reading.get("temperament_archetype") or {}
    health_items: list[str] = []
    if isinstance(arch, dict) and arch:
        arch_name = _pick(arch, "vedic_archetype_name", lang) or arch.get("primary_archetype")
        arch_desc = _pick(arch, "description", lang) or _pick(arch, "summary", lang)
        arch_txt = " — ".join(p for p in (str(arch_name or "").strip(), str(arch_desc or "").strip()) if p)
        if arch_txt:
            health_items.append(f"{_t(lang, 'Temperament', 'স্বভাব', 'स्वभाव')}: {arch_txt}")
    if isinstance(med, dict) and med:
        med_txt = (
            _pick(med, "summary", lang)
            or _pick(med, "description", lang)
            or _pick(med, "dosha_imbalance", lang)
            or _pick(med, "constitutional_note", lang)
        )
        if not med_txt and isinstance(med.get("pallor_diagnosis"), dict):
            pd = med["pallor_diagnosis"]
            med_txt = pd.get("interpretation") or pd.get("status") or ""
        if med_txt:
            health_items.append(f"{_t(lang, 'Ayurvedic Constitution', 'আয়ুর্বেদিক প্রকৃতি', 'आयुर्वेदिक प्रकृति')}: {med_txt}")
    if isinstance(skin, dict) and skin:
        skin_tone = skin.get("flush_tone")
        skin_dosha = skin.get("ayurvedic_dosha")
        skin_score = skin.get("vitality_score")
        skin_desc = _pick(skin, "temperament", lang) or _pick(skin, "summary", lang) or _pick(skin, "description", lang)
        skin_head = " | ".join(
            p for p in (
                str(skin_tone).replace("_", " ").title() if skin_tone else "",
                str(skin_dosha) if skin_dosha else "",
                f"{skin_score}%" if skin_score is not None else "",
            ) if p
        )
        skin_txt = " — ".join(p for p in (skin_head, str(skin_desc or "").strip()) if p)
        if skin_txt:
            health_items.append(f"{_t(lang, 'Skin & Prana Vitality', 'ত্বক ও প্রাণশক্তি', 'त्वचा एवं प्राण शक्ति')}: {skin_txt}")
    if health_items:
        parts.append(
            f"<h2>{esc(_t(lang, '8. Ayurvedic Health, Skin Vitality & Temperament', '৮. স্বাস্থ্য, ত্বকের তেজ ও স্বভাব প্রকৃতি', '8. आयुर्वेदिक स्वास्थ्य एवं स्वभाव प्रकृति'))}</h2>"
            + bullets(health_items)
        )

    # Kundli-Palm Sync
    ks = reading.get("kundli_palm_sync") or {}
    if isinstance(ks, dict) and ks:
        ks_items: list[str] = []
        if ks.get("overall_alignment_pct") is not None:
            ks_items.append(f"{_t(lang, 'Overall Alignment', 'সামগ্রিক সামঞ্জস্য', 'कुल संरेखण')}: {num(ks['overall_alignment_pct'], lang)}%")
        if ks.get("dominant_ruling_graha"):
            ks_items.append(f"{_t(lang, 'Dominant Ruling Graha', 'প্রধান প্রভাবশালী গ্রহ', 'प्रमुख शासक ग्रह')}: {ks['dominant_ruling_graha']}")
        if ks.get("karmic_harmony_verdict"):
            ks_items.append(str(ks["karmic_harmony_verdict"]))
        if ks.get("master_remedy"):
            ks_items.append(f"{_t(lang, 'Vedic Remedy', 'শাস্ত্রীয় প্রতিকার', 'वैदिक उपाय')}: {ks['master_remedy']}")
        for key in ("ascendant", "moon_sign", "dominant_planet", "synthesis", "summary"):
            if ks.get(key):
                ks_items.append(f"{key.replace('_', ' ').title()}: {ks[key]}")

        planet_rows: list[list[str]] = []
        for pl in (ks.get("planets") or [])[:9]:
            if isinstance(pl, dict):
                g_name = f"{pl.get('graha', '')} ({pl.get('english_name', '')})".strip(" ()")
                mnt = str(pl.get("palm_mount") or "—")
                pct = f"{num(pl.get('alignment_pct', 0), lang)}%" if pl.get("alignment_pct") is not None else "—"
                pot = str(pl.get("alignment_status") or pl.get("manifestation_potency") or "—")
                rem = str(pl.get("gemstone_upaya") or "—")
                planet_rows.append([f"<b>{esc(g_name)}</b>", esc(mnt), esc(pct), esc(f"{pot} | {rem}")])

        if ks_items or planet_rows:
            parts.append(
                f"<h2>{esc(_t(lang, '9. Kundli – Palm Planetary Synchronization', '৯. জন্মকুণ্ডলী ও হস্তরেখার গ্রহ সামঞ্জস্য', '9. कुंडली – हस्तरेखा ग्रह संरेखण'))}</h2>"
                + (bullets(ks_items) if ks_items else "")
                + (
                    table(
                        [
                            _t(lang, "Graha", "গ্রহ", "ग्रह"),
                            _t(lang, "Mount", "পর্বত", "पर्वत"),
                            _t(lang, "Sync", "সামঞ্জস্য", "संरेखण"),
                            _t(lang, "Potency & Upaya", "প্রভাব ও প্রতিকার", "प्रभाव एवं उपाय"),
                        ],
                        planet_rows,
                    )
                    if planet_rows
                    else ""
                )
            )

    # Timeline & 1-Year Summary
    tl1 = reading.get("timeline_1year_summary") or {}
    tl_list = reading.get("timeline") or []
    tl_rows = []
    for item in tl_list[:10]:
        if isinstance(item, dict):
            age_lbl = str(item.get("age_range") or item.get("age") or "—")
            ev = _pick(item, "event", lang) or _pick(item, "theme", lang) or _pick(item, "description", lang) or "—"
            tl_rows.append([esc(age_lbl), esc(ev)])
    if tl_rows or (isinstance(tl1, dict) and tl1):
        parts.append(
            f"<h2>{esc(_t(lang, '10. Life Timeline & Planetary Period Forecast', '১০. জীবনচক্র ও সময়ভিত্তিক পূর্বাভাস', '10. जीवन समय-चक्र एवं भविष्यफल'))}</h2>"
        )
        if isinstance(tl1, dict) and (_pick(tl1, "summary", lang) or _pick(tl1, "forecast", lang)):
            parts.append(f"<div class='box'><p>{esc(_pick(tl1, 'summary', lang) or _pick(tl1, 'forecast', lang))}</p></div>")
        if tl_rows:
            parts.append(table([_t(lang, "Age / Phase", "বয়স / পর্যায়", "आयु / चरण"), _t(lang, "Forecast", "পূর্বাভাস", "भविष्यफल")], tl_rows))

    # Full Rule-Engine Findings (sections)
    sections = reading.get("sections") or []
    if sections:
        sec_rows = []
        for s in sections:
            if not isinstance(s, dict):
                continue
            flbl = str(s.get("feature_label") or s.get("feature") or "")
            opt = str(s.get("label") or s.get("option") or "")
            meaning = str(s.get("meaning") or "")
            because = ", ".join(str(b) for b in (s.get("because") or []))
            src = str(s.get("source") or "")
            extra = f"<br/><span class='small'>{esc(because)}" + (f" | {esc(src)}" if src else "") + "</span>" if (because or src) else ""
            sec_rows.append([f"<b>{esc(flbl)}</b><br/><span class='small'>{esc(opt)}</span>", f"{esc(meaning)}{extra}"])
        parts.append(
            f"<h2>{esc(_t(lang, '11. Detailed Samudrika Rule Findings', '১১. বিস্তারিত সামুদ্রিক ও হস্তরেখা সিদ্ধান্ত', '11. विस्तृत सामुद्रिक एवं हस्तरेखा नियम'))}</h2>"
            + table([_t(lang, "Feature", "বিষয়", "विषय"), _t(lang, "Interpretation & Evidence", "ব্যাখ্যা ও প্রমাণ", "व्याख्या एवं प्रमाण")], sec_rows)
        )

    # Skipped features (honesty rule)
    skipped = reading.get("skipped") or []
    if skipped:
        sk_items = [
            f"{s.get('feature_label') or s.get('feature')}: {s.get('reason')}"
            for s in skipped
            if isinstance(s, dict)
        ]
        if sk_items:
            parts.append(
                f"<h3>{esc(_t(lang, 'Features Requiring Close-Up / Physical Inspection', 'সরাসরি বা ক্লোজ-আপ ছবিতে যাচাইযোগ্য বিষয়', 'निकट-निरीक्षण योग्य विषय'))}</h3>"
                + bullets(sk_items[:12])
            )
    return "".join(parts)


def generate_palmistry_pdf(
    reading: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build a complete A4 DivinLink Palmistry PDF dossier from reading/scan data."""
    norm_lang = lang if lang in ("en", "bn", "hi") else "en"
    pdf = ReportPdf(norm_lang)
    _draw_cover(pdf, reading, subject_name)
    html_body = (
        _section_creases(reading, norm_lang)
        + _section_secondary_and_mounts(reading, norm_lang)
        + _section_marks_loops_marriage(reading, norm_lang)
        + _section_kundli_sync_medical_and_rules(reading, norm_lang)
    )
    if html_body.strip():
        pdf.story(html_body)
    footer = _t(
        norm_lang,
        f"DivinLink Palmistry | {subject_name} | 3D Landmark & Samudrika Shastra Engine",
        f"DivinLink হস্তরেখা | {subject_name} | ৩ডি ও সামুদ্রিক শাস্ত্র ইঞ্জিনে তৈরি",
        f"DivinLink हस्तरेखा | {subject_name} | 3D एवं सामुद्रिक शास्त्र इंजन द्वारा निर्मित",
    )
    return pdf.finish(footer)


def generate_dual_palm_pdf(
    dual_data: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build A4 Bilateral Dual-Hand Synastry (Prarabdha vs Purushartha) PDF dossier."""
    from app.services.report_store.pdf_helpers import (
        draw_cover_summary_box,
        kv_box,
        safe_esc,
    )

    norm_lang = lang if lang in ("en", "bn", "hi") else "en"
    pdf = ReportPdf(norm_lang)

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK BILATERAL DUAL-HAND SYNASTRY DOSSIER",
        _t(
            norm_lang,
            "Prarabdha vs Purushartha (Left vs Right Hand) Report",
            "দ্বি-হস্ত কর্ম বিচার: প্রারব্ধ বনাম পুরুষার্থ রিপোর্ট",
            "द्वि-हस्त कर्म विश्लेषण: प्रारब्ध बनाम पुरुषार्थ रिपोर्ट",
        ),
        _t(
            norm_lang,
            "Karmic Evolution Score, Inborn Potential vs Active Effort & Samudrika Synthesis",
            "জন্মগত ভাগ্য বনাম বর্তমান কর্ম প্রচেষ্টা এবং রূপান্তর বিশ্লেষণ",
            "जन्मजात क्षमता बनाम वर्तमान कर्म एवं रूपांतरण विश्लेषण",
        ),
    )

    karma_score = dual_data.get("karma_evolution_score", 0)
    prar_score = dual_data.get("prarabdha_score", 0)
    pur_score = dual_data.get("purushartha_score", 0)
    dom_hand = str(dual_data.get("dominant_hand") or "Right")
    harm = bool(dual_data.get("is_harmonious", True))

    meta_rows = [
        (_t(norm_lang, "Seeker", "জাতক/জাতিকা", "जातक"), subject_name),
        (_t(norm_lang, "Dominant Active Hand", "প্রধান কর্ম-হাত", "सक्रिय हाथ"), dom_hand),
        (_t(norm_lang, "Karma Evolution Index", "কর্ম বিবর্তন সূচক", "कर्म विकास सूचकांक"), f"{karma_score}% ({'Harmonious Elevation' if harm else 'Active Restructuring'})"),
        (_t(norm_lang, "Prarabdha (Inborn) Score", "প্রারব্ধ (জন্মগত) স্কোর", "प्रारब्ध (जन्मजात) स्कोर"), f"{prar_score}%"),
        (_t(norm_lang, "Purushartha (Active) Score", "পুরুষার্থ (বর্তমান কর্ম) স্কোর", "पुरुषार्थ (कर्म) स्कोर"), f"{pur_score}%"),
        (_t(norm_lang, "Date", "তারিখ", "तिथि"), today(norm_lang)),
    ]
    draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=146)
    batch.flush()

    parts: list[str] = []
    prar_txt = str(dual_data.get(f"prarabdha_summary_{norm_lang}") or dual_data.get("prarabdha_summary_en") or "")
    pur_txt = str(dual_data.get(f"purushartha_summary_{norm_lang}") or dual_data.get("purushartha_summary_en") or "")
    strengths = dual_data.get(f"transformation_strengths_{norm_lang}") or dual_data.get("transformation_strengths_en") or []
    advice = str(dual_data.get(f"karma_advice_{norm_lang}") or dual_data.get("karma_advice_en") or "")

    parts.append(
        f"<h2>{safe_esc(_t(norm_lang, '1. Prarabdha (Passive) vs Purushartha (Active) Analysis', '১. প্রারব্ধ ও পুরুষার্থের তুলনামূলক বিশ্লেষণ', '1. प्रारब्ध एवं पुरुषार्थ तुलनात्मक विश्लेषण'), norm_lang)}</h2>"
        + table(
            [_t(norm_lang, "Dimension", "দিক", "पक्ष"), _t(norm_lang, "Score", "স্কোর", "स्कोर"), _t(norm_lang, "Samudrika Interpretation", "ব্যাখ্যা", "व्याख्या")],
            [
                [_t(norm_lang, "Inborn Prarabdha", "প্রারব্ধ (পূর্বকর্ম)", "प्रारब्ध"), f"<b>{prar_score}%</b>", safe_esc(prar_txt, norm_lang)],
                [_t(norm_lang, "Active Purushartha", "পুরুষার্থ (বর্তমান)", "पुरुषार्थ"), f"<b>{pur_score}%</b>", safe_esc(pur_txt, norm_lang)],
                [_t(norm_lang, "Net Karma Evolution", "সার্বিক উন্নতি", "कुल कर्म विकास"), f"<b>{karma_score}%</b>", safe_esc(advice, norm_lang)],
            ],
        )
    )

    if strengths:
        parts.append(
            f"<h3>{safe_esc(_t(norm_lang, '2. Key Karmic Transformation Strengths', '২. কর্ম রূপান্তরের প্রধান শক্তি', '2. कर्म रूपांतरण के प्रमुख बिंदु'), norm_lang)}</h3>"
            + bullets([safe_esc(s, norm_lang) for s in strengths])
        )

    parts.append(
        kv_box(
            _t(norm_lang, "3. Classical Samudrika Karma Counsel", "৩. শাস্ত্রীয় কর্ম পরামর্শ", "3. शास्त्रीय कर्म परामर्श"),
            [(_t(norm_lang, "Guidance", "পরামর্শ", "परामर्श"), advice)],
            norm_lang,
        )
    )

    pdf.story("".join(parts))
    footer = _t(
        norm_lang,
        f"DivinLink Bilateral Palmistry | {subject_name} | Prarabdha vs Purushartha",
        f"DivinLink দ্বি-হস্ত বিচার | {subject_name} | প্রারব্ধ ও পুরুষার্থ",
        f"DivinLink द्वि-हस्त कर्म | {subject_name} | प्रारब्ध एवं पुरुषार्थ",
    )
    return pdf.finish(footer)
