"""MahaVastu, 16-Zone Compass, Ayadi Shadvarga, Astro-Vastu & Remedies A4 PDF Dossier."""

from __future__ import annotations

import math
from typing import Any

import pymupdf

from app.services.astrology.kundli_royal_theme import (
    CARD_FILL_RGB,
    CREAM_FILL_RGB,
    GOLD_DARK_RGB,
    GOLD_MED_RGB,
    MAROON_RGB,
)
from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    kv_box,
    norm_lang,
    pick_i18n_dict,
    safe_esc,
    t3,
    tone_class,
)
from app.services.report_store.pdf_kit import (
    A4,
    CREAM,
    MARGIN,
    STROKE,
    ReportPdf,
    bullets,
    table,
    today,
)


def _draw_compass_diagram(
    pdf: ReportPdf,
    page: pymupdf.Page,
    batch: Any,
    rect: pymupdf.Rect,
    *,
    entrance_deg: float,
    lang: str,
) -> None:
    """Draw a crisp 16-zone Vastu Shakti Chakra compass wheel with entrance marker."""
    cx = (rect.x0 + rect.x1) / 2.0
    cy = (rect.y0 + rect.y1) / 2.0
    r_outer = min(rect.width, rect.height) * 0.44
    r_inner = r_outer * 0.37

    shape = page.new_shape()
    shape.draw_circle(pymupdf.Point(cx, cy), r_outer)
    shape.finish(color=GOLD_DARK_RGB, fill=CREAM_FILL_RGB, width=1.4)
    shape.draw_circle(pymupdf.Point(cx, cy), r_inner)
    shape.finish(color=GOLD_DARK_RGB, fill=CARD_FILL_RGB, width=1.0)

    zones16 = [
        "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
        "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
    ]
    for idx, z in enumerate(zones16):
        mid_deg = idx * 22.5
        sep_rad = math.radians(mid_deg - 11.25 - 90.0)
        x_in = cx + r_inner * math.cos(sep_rad)
        y_in = cy + r_inner * math.sin(sep_rad)
        x_out = cx + r_outer * math.cos(sep_rad)
        y_out = cy + r_outer * math.sin(sep_rad)
        shape.draw_line(pymupdf.Point(x_in, y_in), pymupdf.Point(x_out, y_out))
        shape.finish(color=GOLD_MED_RGB, width=0.55)

        lbl_rad = math.radians(mid_deg - 90.0)
        lr = r_outer * 0.72
        lx = cx + lr * math.cos(lbl_rad)
        ly = cy + lr * math.sin(lbl_rad)
        pdf.html_box(
            batch,
            pymupdf.Rect(lx - 14, ly - 7, lx + 14, ly + 7),
            f"<div style='text-align:center;font-size:6.5pt;font-weight:700;color:#2A1510;'>{safe_esc(z, lang)}</div>",
        )

    # Entrance vector needle (start from inner Brahma circle edge so center label stays unobstructed)
    ent_rad = math.radians(entrance_deg - 90.0)
    sx = cx + (r_inner * 1.02) * math.cos(ent_rad)
    sy = cy + (r_inner * 1.02) * math.sin(ent_rad)
    ex = cx + (r_outer * 0.94) * math.cos(ent_rad)
    ey = cy + (r_outer * 0.94) * math.sin(ent_rad)
    shape.draw_line(pymupdf.Point(sx, sy), pymupdf.Point(ex, ey))
    shape.finish(color=MAROON_RGB, width=2.0)
    shape.draw_circle(pymupdf.Point(ex, ey), 3.4)
    shape.finish(color=MAROON_RGB, fill=MAROON_RGB)
    shape.commit()

    pdf.html_box(
        batch,
        pymupdf.Rect(cx - 28, cy - 9, cx + 28, cy + 9),
        f"<div style='text-align:center;font-size:6.2pt;font-weight:700;color:#6E1515;'>{safe_esc(t3(lang, 'Brahma', 'ব্রহ্মস্থান', 'ब्रह्मस्थान'), lang)}</div>",
    )


def generate_vastu_pdf(
    payload: dict[str, Any],
    *,
    subject_name: str = "Property Owner",
    lang: str = "en",
) -> bytes:
    """Build complete A4 Vastu Dossier covering Audit, Ayadi, Astro-Vastu, Medical & Remedies."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)

    audit = payload.get("audit") or (payload if "overall_score" in payload or "evaluations" in payload else {})
    ayadi = payload.get("ayadi") or {}
    astro = payload.get("astrovastu") or {}
    gram = payload.get("gramarambha") or {}
    medical = payload.get("medical") or []
    devtas = payload.get("devtas") or []
    remedies_extra = payload.get("remedies") or []

    entrance_deg = float(payload.get("main_entrance_degree") or audit.get("main_entrance_pada", {}).get("center_degree") or 0.0)
    prop_type = str(audit.get("property_type") or payload.get("property_type") or "residential").title()

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK MAHAVASTU & AYADI SHASTRA DOSSIER",
        t3(norm, "Complete Vastu Shastra & Space Energy Report", "সম্পূর্ণ বাস্তুশাস্ত্র ও মহাবাস্তু রিপোর্ট", "सम्पूर्ण वास्तु एवं महावास्तु रिपोर्ट"),
        t3(
            norm,
            "16-Zone Chakra, 32-Pada Entrance, Pancha Tatva, Ayadi Shadvarga & Non-Demolition Remedies",
            "১৬-জোন শক্তিচক্র, ৩২-পদ দ্বার, পঞ্চতত্ত্ব, আয়াদি ষড়বর্গ এবং ভাঙচুর ছাড়া প্রতিকার",
            "16-ज़ोन शक्ति चक्र, 32-पद प्रवेश, पंचतत्व, अयादि षड्वर्ग एवं बिना तोड़फोड़ उपाय",
        ),
    )

    score_val = audit.get("overall_score")
    grade_val = str(audit.get("grade") or "")
    pada = audit.get("main_entrance_pada") or {}
    pada_lbl = f"{pada.get('pada_id', '')} ({pada.get('deity', '')}) | {entrance_deg:.1f} deg" if pada else f"{entrance_deg:.1f} deg"

    meta_rows = [
        (t3(norm, "Prepared For", "প্রস্তুতকৃত", "प्रस्तुत नाम"), subject_name),
        (t3(norm, "Property Type", "সম্পত্তির ধরন", "संपत्ति प्रकार"), prop_type),
        (t3(norm, "Vastu Score & Grade", "বাস্তু স্কোর ও গ্রেড", "वास्तु स्कोर व ग्रेड"), f"{score_val}/100 ({grade_val})" if score_val is not None else "Diagnostic Report"),
        (t3(norm, "Main Entrance Pada", "প্রধান দ্বার ও পদ", "मुख्य द्वार पद"), pada_lbl),
        (t3(norm, "Plan / Plot Verdict", "প্লট ও প্ল্যান রায়", "प्लॉट व योजना निर्णय"), str(audit.get("plan_score_grade") or audit.get("plot_verdict") or "—")),
        (t3(norm, "Generated On", "রিপোর্ট তারিখ", "रिपोर्ट तिथि"), today(norm)),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=136)

    # Side-by-side 16-zone Compass Chakra + Entrance & Summary Verdict on Page 1
    chart_rect = pymupdf.Rect(MARGIN, next_y, MARGIN + 235, next_y + 235)
    _draw_compass_diagram(pdf, page, batch, chart_rect, entrance_deg=entrance_deg, lang=norm)

    right_html = (
        f"<div class='box'><h3>{safe_esc(t3(norm, 'Entrance & Overall Verdict', 'দ্বার ও সার্বিক ফলাফল', 'प्रवेश व समग्र निर्णय'), norm)}</h3>"
        f"<p>{safe_esc(audit.get('entrance_verdict') or '', norm)}</p>"
        f"<p style='margin-top:4pt;'>{safe_esc(audit.get('summary_bn') or '', norm)}</p></div>"
    )
    if ayadi and isinstance(ayadi, dict) and ayadi.get("aaya_name"):
        right_html += (
            f"<div class='ok'><b>{safe_esc(t3(norm, 'Ayadi Shadvarga Quick Check', 'আয়াদি ষড়বর্গ সারসংক্ষেপ', 'अयादि षड्वर्ग सार'), norm)}</b><br/>"
            f"{safe_esc(ayadi.get('aaya_name_bn') or ayadi.get('aaya_name'), norm)} | "
            f"Score: {ayadi.get('shadvarga_score', '')}/100 ({safe_esc(ayadi.get('shadvarga_grade', ''), norm)})</div>"
        )
    pdf.html_box(batch, pymupdf.Rect(MARGIN + 248, next_y, A4.width - MARGIN, next_y + 260), right_html)
    batch.flush()

    parts: list[str] = []

    # 1. Elemental Balance
    eb = audit.get("elemental_balance") or {}
    if isinstance(eb, dict) and eb:
        eb_rows = [[safe_esc(k, norm), f"<b>{safe_esc(v, norm)}%</b>"] for k, v in eb.items()]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Five Elements (Pancha Tatva) Space Balance', '১. পঞ্চতত্ত্ব ভারসাম্য বিশ্লেষণ', '1. पंचतत्व ऊर्जा संतुलन'), norm)}</h2>"
            + table([t3(norm, "Element", "তত্ত্ব", "तत्व"), t3(norm, "Balance %", "ভারসাম্য %", "संतुलन %")], eb_rows)
        )

    # 2. Room-by-Room Placement Evaluation
    evals = audit.get("evaluations") or []
    if evals:
        ev_rows = []
        for item in evals:
            if not isinstance(item, dict):
                continue
            cls = tone_class(str(item.get("rating") or ""))
            rem_parts = [item.get("remedy_bn") or ""]
            if item.get("metal_strip_blocking"):
                rem_parts.append(f"Strip: {item['metal_strip_blocking']}")
            if item.get("object_remedy"):
                rem_parts.append(f"Object: {item['object_remedy']}")
            ev_rows.append([
                f"<b>{safe_esc(item.get('category_name') or item.get('category_id'), norm)}</b><br/><span class='small'>Zone: {safe_esc(item.get('placed_zone'), norm)}</span>",
                f"<span class='{cls}'>{safe_esc(item.get('rating'), norm)} ({item.get('score', 0)})</span>",
                safe_esc(item.get("impact_bn") or "", norm),
                safe_esc(" | ".join(p for p in rem_parts if p), norm),
            ])
        parts.append(
            f"<h2>{safe_esc(t3(norm, '2. Zone-by-Zone Placement Evaluation', '২. কক্ষ ও জোনভিত্তিক সম্পূর্ণ মূল্যায়ন', '2. कक्ष एवं ज़ोन अनुसार मूल्यांकन'), norm)}</h2>"
            + table(
                [
                    t3(norm, "Feature / Zone", "কক্ষ / জোন", "कक्ष / ज़ोन"),
                    t3(norm, "Rating", "রেটিং", "रेटिंग"),
                    t3(norm, "Vastu Impact", "প্রভাব", "प्रभाव"),
                    t3(norm, "Non-Demolition Remedy", "প্রতিকার", "उपाय"),
                ],
                ev_rows,
            )
        )

    # 3. 100-Point Plan Score Breakdown
    plan_items = audit.get("plan_score_items") or []
    if plan_items:
        p_rows = [
            [
                safe_esc(p.get("label") or p.get("key"), norm),
                safe_esc(p.get("placed") or "—", norm),
                f"{p.get('points', 0)} / {p.get('max_points', 10)}",
                safe_esc(p.get("note") or "", norm),
            ]
            for p in plan_items
            if isinstance(p, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '3. 100-Point Vastu Plan Breakdown', '৩. ১০০-পয়েন্ট প্ল্যান স্কোর বিবরণ', '3. 100-अंकीय वास्तु योजना विवरण'), norm)}</h2>"
            + table(["Area", "Placed", "Points", "Notes"], p_rows)
        )

    # 4. Cuts, Extensions, Color Warnings, Goal Findings & Critical Alerts
    extra_notes: list[tuple[str, list[str]]] = [
        (t3(norm, "Critical Warnings", "গুরুত্বপূর্ণ সতর্কতা", "गंभीर चेतावनियाँ"), audit.get("warnings_critical") or []),
        (t3(norm, "Cut Zone Effects", "কাটা অংশের প্রভাব", "कटे ज़ोन का प्रभाव"), audit.get("cut_effects") or []),
        (t3(norm, "Extended Zone Effects", "বর্ধিত অংশের প্রভাব", "बढ़े ज़ोन का प्रभाव"), audit.get("extension_effects") or []),
        (t3(norm, "Life Goal Insights", "লক্ষ্যভিত্তিক বিশ্লেষণ", "लक्ष्य आधारित निष्कर्ष"), audit.get("goal_findings") or []),
        (t3(norm, "Wall & Interior Color Audit", "রঙ ও তত্ত্বের সমন্বয়", "रंग संतुलन जांच"), audit.get("color_warnings") or []),
        (t3(norm, "Property Specific Guidance", "সম্পত্তি বিষয়ক নির্দেশিকা", "संपत्ति निर्देश"), audit.get("property_notes") or []),
    ]
    for sec_title, items_list in extra_notes:
        cleaned = [safe_esc(i, norm) for i in items_list if i]
        if cleaned:
            parts.append(f"<h3>{safe_esc(sec_title, norm)}</h3>" + bullets(cleaned))

    # 5. Ayadi Shadvarga Full Section
    if isinstance(ayadi, dict) and ayadi:
        a_rows = [
            [safe_esc(t3(norm, "Dimensions & Area", "মাপ ও ক্ষেত্রফল", "माप व क्षेत्रफल"), norm), f"{ayadi.get('length', '')} x {ayadi.get('width', '')} {ayadi.get('unit', '')} (Kshetraphala: {ayadi.get('kshetraphala', '')})"],
            [safe_esc(t3(norm, "Aaya (1-8)", "আয় (১-৮)", "आय (1-8)"), norm), safe_esc(f"{ayadi.get('aaya_name_bn') or ayadi.get('aaya_name', '')} - {ayadi.get('aaya_significance_bn', '')}", norm)],
            [safe_esc(t3(norm, "Dhana vs Rina/Vyaya", "ধন বনাম ঋণ/ব্যয়", "धन बनाम ऋण/व्यय"), norm), f"Dhana: {ayadi.get('dhana_score', 0)} | Rina: {ayadi.get('rina_score', 0)} | Vyaya: {ayadi.get('vyaya_score', 0)}"],
            [safe_esc("Yoni & Varna", norm), safe_esc(f"{ayadi.get('yoni_name_bn') or ayadi.get('yoni_name', '')} | {ayadi.get('varna_name_bn') or ayadi.get('varna_name', '')}", norm)],
            [safe_esc("Nakshatra / Tithi / Vara", norm), safe_esc(f"{ayadi.get('building_nakshatra_name_bn') or ayadi.get('building_nakshatra_name', '')} | {ayadi.get('tithi_name_bn') or ayadi.get('tithi_name', '')} | {ayadi.get('vara_name_bn') or ayadi.get('vara_name', '')}", norm)],
            [safe_esc("Amsa / Yoga / Dikpati", norm), safe_esc(f"Amsa {ayadi.get('amsa_number', '')}: {ayadi.get('amsa_meaning', '')} | {ayadi.get('yoga_name', '')} | {ayadi.get('dikpati_name', '')}", norm)],
            [safe_esc("Ayadi Longevity (Ayus)", norm), f"{ayadi.get('structure_longevity_years', '')} yrs - {safe_esc(ayadi.get('longevity_verdict_bn', ''), norm)}"],
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '4. Ayadi Shadvarga Architectural Mathematics', '৪. আয়াদি ষড়বর্গ ও স্থাপত্য গণিত', '4. अयादि षड्वर्ग स्थापत्य गणित'), norm)}</h2>"
            + table(["Parameter", "Computed Vedic Value"], a_rows)
        )
        v_checks = ayadi.get("varga_checks") or []
        if v_checks:
            vc_rows = [
                [safe_esc(v.get("label") or v.get("key"), norm), safe_esc(v.get("value"), norm), f"<span class='{tone_class(v.get('status', ''))}'>{safe_esc(v.get('status'), norm).upper()}</span>"]
                for v in v_checks if isinstance(v, dict)
            ]
            parts.append(table(["Varga", "Result", "Status"], vc_rows))
        better = ayadi.get("better_dimensions") or []
        if better:
            parts.append(
                f"<h3>{safe_esc(t3(norm, 'Recommended Auspicious Dimensions', 'শুভ আয়তনের বিকল্প মাপ', 'सुझाए गए शुभ आयाम'), norm)}</h3>"
                + bullets([safe_esc(b.get("text") or f"{b.get('length')}x{b.get('width')}", norm) for b in better[:8] if isinstance(b, dict)])
            )

    # 6. Astro-Vastu Birth Chart Space Sync
    if isinstance(astro, dict) and astro.get("elements"):
        parts.append(
            f"<h2>{safe_esc(t3(norm, '5. Astro-Vastu Birth Chart & House Activation', '৫. অ্যাস্ট্রো-বাস্তু: জন্মছক ও গৃহ জোন সমন্বয়', '5. एस्ट्रो-वास्तु: जन्मकुंडली व गृह ज़ोन समन्वय'), norm)}</h2>"
            f"<p class='lead'>{safe_esc(astro.get('summary') or '', norm)}</p>"
        )
        el_rows = []
        for el in astro.get("elements") or []:
            if not isinstance(el, dict):
                continue
            el_rows.append([
                f"<b>{safe_esc(el.get('label') or el.get('element'), norm)}</b>",
                f"{el.get('percent', 0)}% ({safe_esc(el.get('status'), norm)})",
                safe_esc(", ".join(el.get("zones") or []), norm),
                safe_esc(" | ".join(el.get("remedies") or []), norm),
            ])
        if el_rows:
            parts.append(table(["Element", "Chart Strength", "Zones", "Remedies"], el_rows))
        drules = astro.get("dasha_rules") or []
        if drules:
            d_rows = [
                [
                    safe_esc(r.get("planet_name_bn") or r.get("planet_id"), norm),
                    safe_esc(f"{r.get('governing_direction', '')} ({r.get('element', '')})", norm),
                    safe_esc(r.get("importance_during_dasha_bn") or "", norm),
                    safe_esc(r.get("talismanic_remedy_bn") or "", norm),
                ]
                for r in drules if isinstance(r, dict)
            ]
            parts.append(table(["Planet", "Zone / Element", "Dasha Activation", "Space Remedy"], d_rows))

    # 7. Gramarambha City/Residence Compatibility
    if isinstance(gram, dict) and gram.get("city_name"):
        parts.append(
            kv_box(
                t3(norm, "6. Gramarambha Residential City Compatibility", "৬. গ্রামারম্ভ (শহর ও বাসস্থান সামঞ্জস্য)", "6. ग्रामारंभ (नगर अनुकूलता)"),
                [
                    ("Person", f"{gram.get('person_name', '')} ({gram.get('person_varga', '')} | Lord: {gram.get('person_lord', '')})"),
                    ("City", f"{gram.get('city_name', '')} ({gram.get('city_varga', '')} | Lord: {gram.get('city_lord', '')})"),
                    ("Verdict", f"{gram.get('overall_result', '').upper()} - {gram.get('overall_verdict', '')}"),
                ],
                norm,
            )
        )

    # 8. Prioritized Non-Demolition MahaVastu Remedies
    all_rems = list(audit.get("key_remedies") or []) + [r for r in remedies_extra if isinstance(r, dict)]
    if all_rems:
        r_rows = [
            [
                safe_esc(r.get("target_zone") or ", ".join(r.get("zones") or []), norm),
                f"<b>{safe_esc(r.get('title_bn') or r.get('category'), norm)}</b>",
                safe_esc(r.get("item_required") or "", norm),
                safe_esc(r.get("action_bn") or "", norm),
            ]
            for r in all_rems[:30]
            if isinstance(r, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '7. Non-Demolition MahaVastu Action Remedies', '৭. ভাঙচুর ছাড়া মহাবাস্তু প্রতিকার তালিকা', '7. बिना तोड़फोड़ महावास्तु उपाय'), norm)}</h2>"
            + table(["Zone", "Remedy Title", "Object / Element", "Action Protocol"], r_rows)
        )

    # 9. Medical Vastu & Devtas Reference if supplied
    if isinstance(medical, list) and medical:
        m_rows = [
            [
                safe_esc(pick_i18n_dict({"en": m.get("name_en"), "bn": m.get("name_bn")}, norm), norm),
                safe_esc(f"{m.get('affected_zone', '')} ({m.get('affected_element', '')})", norm),
                safe_esc(m.get("root_cause_bn") or "", norm),
                safe_esc(m.get("remedy_bn") or "", norm),
            ]
            for m in medical[:20] if isinstance(m, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '8. Medical Vastu Organ & Zone Correlations', '৮. মেডিক্যাল বাস্তু ও স্বাস্থ্য জোন', '8. मेडिकल वास्तु स्वास्थ्य सहसंबंध'), norm)}</h2>"
            + table(["Condition", "Zone / Element", "Root Vastu Cause", "Remedial Action"], m_rows)
        )

    if isinstance(devtas, list) and devtas:
        dv_rows = [
            [safe_esc(d.get("pada_code") or d.get("zone"), norm), f"<b>{safe_esc(d.get('name'), norm)}</b>", safe_esc(d.get("role"), norm), safe_esc(d.get("effect"), norm)]
            for d in devtas[:45] if isinstance(d, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '9. 45 Vastu Purusha Mandala Devtas Reference', '৯. ৪৫ দেবতা ও পদ মণ্ডল নির্দেশিকা', '9. 45 वास्तु पुरुष मंडल देवता'), norm)}</h2>"
            + table(["Pada", "Devta", "Role", "Effect"], dv_rows)
        )

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink MahaVastu | {subject_name} | 16-Zone Chakra & Ayadi Engine",
        f"DivinLink মহাবাস্তু | {subject_name} | ১৬-জোন চক্র ও আয়াদি ইঞ্জিন",
        f"DivinLink महावास्तु | {subject_name} | 16-ज़ोन चक्र एवं अयादि इंजन",
    )
    return pdf.finish(footer)
