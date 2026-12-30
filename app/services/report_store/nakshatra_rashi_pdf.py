"""Nakshatra & Rashi Calculator Comprehensive A4 PDF Dossiers (EN/BN/HI)."""

from __future__ import annotations

from typing import Any

import pymupdf

from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    extract_chart_planets,
    kv_box,
    norm_lang,
    pick_i18n_dict,
    safe_esc,
    t3,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, table, today


def generate_rashi_pdf(
    data: dict[str, Any],
    *,
    subject_name: str | None = None,
    lang: str = "en",
) -> bytes:
    """Build complete A4 Moon Rashi & Client 01.pdf Classical Classifications Dossier."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    name = subject_name or str(data.get("name") or "Seeker")
    rashi_name = pick_i18n_dict(
        {"en": data.get("rashi_name_en"), "bn": data.get("rashi_name_bn"), "hi": data.get("rashi_name_hi")},
        norm,
    )
    moon_sign_1 = int(data.get("rashi_index") or 0) + 1
    asc_sign_1 = int(data.get("ascendant_rashi_index") or 0) + 1
    planets = data.get("planets") or []

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK VEDIC RASHI & CLASSICAL ATTRIBUTES DOSSIER",
        t3(norm, f"Moon Sign (Rashi) Report — {rashi_name}", f"চন্দ্র রাশি ও শাস্ত্রীয় ফলাফল রিপোর্ট — {rashi_name}", f"चंद्र राशि एवं शास्त्रीय फल रिपोर्ट — {rashi_name}"),
        t3(
            norm,
            "Janma Rashi, Navamsha, 15 Classical Rashi Rules (01.pdf), Sade Sati & Vedic Remedies",
            "জন্ম রাশি, নবাংশ, ১৫টি শাস্ত্রীয় রাশি শ্রেণিবিভাগ (01.pdf), সাড়ে সাতি ও প্রতিকার",
            "जन्म राशि, नवांश, 15 शास्त्रीय राशि गुण (01.pdf), साढ़ेसाती एवं वैदिक उपाय",
        ),
    )

    meta_rows = [
        (t3(norm, "Native", "জাতক/জাতিকা", "जातक"), name),
        (t3(norm, "Birth Details", "জন্ম বিবরণ", "जन्म विवरण"), f"{data.get('birth_date_formatted', '')} | {data.get('birth_time_formatted', '')} | {data.get('birth_place', '')}"),
        (t3(norm, "Janma Rashi (Moon)", "জন্ম রাশি ও অধিপতি", "जन्म राशि व स्वामी"), f"{rashi_name} ({data.get('moon_degree_formatted', '')}) | Lord: {data.get('rashi_lord', '')}"),
        (t3(norm, "Nakshatra & Navamsha", "নক্ষত্র ও নবাংশ", "नक्षत्र व नवांश"), f"{data.get('nakshatra_name', '')} Pada {data.get('nakshatra_pada', '')} | D9: {data.get('navamsha_rashi_name_en', '')}" + (" [Vargottama]" if data.get("is_vargottama") else "")),
        (t3(norm, "Ascendant (Lagna)", "জন্ম লগ্ন", "जन्म लग्न"), f"{data.get('ascendant_rashi_name_en', '')} ({data.get('ascendant_degree_formatted', '')}) | Namakshar: {data.get('namakshar', '')}"),
        (t3(norm, "Ayanamsa & Date", "অয়নাংশ ও তারিখ", "अयनांश व तिथि"), f"{data.get('ayanamsa_name', '')} | {today(norm)}"),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=150)

    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    pdf.vedic_chart(
        page,
        batch,
        pymupdf.Rect(MARGIN, next_y, MARGIN + chart_w, next_y + chart_w + 18),
        asc_sign=moon_sign_1,
        planets=extract_chart_planets(data.get("chandra_lagna_planets") or planets, asc_sign_1_based=moon_sign_1),
        title=t3(norm, "Chandra (Moon Rashi) Chart", "চন্দ্র রাশি ছক", "चंद्र राशि चक्र"),
    )
    pdf.vedic_chart(
        page,
        batch,
        pymupdf.Rect(MARGIN + chart_w + 16, next_y, A4.width - MARGIN, next_y + chart_w + 18),
        asc_sign=asc_sign_1,
        planets=extract_chart_planets(planets, asc_sign_1_based=asc_sign_1),
        title=t3(norm, "Lagna (D1) Chart", "লগ্ন ছক (D1)", "लग्न चक्र (D1)"),
    )
    batch.flush()

    parts: list[str] = []

    # 1. Rashi Traits
    tr = data.get("traits") or {}
    if isinstance(tr, dict) and tr:
        t_rows = [
            [safe_esc(str(k).replace("_", " ").title(), norm), safe_esc(", ".join(map(str, v)) if isinstance(v, list) else v, norm)]
            for k, v in tr.items() if v
        ]
        if caution := (data.get("gemstone_caution") or {}).get(norm):
            # The stone above goes by the Moon sign alone; the Lagna can forbid it.
            t_rows.append([safe_esc(t3(norm, "Gemstone warning", "রত্ন নিয়ে সতর্কতা", "रत्न संबंधी चेतावनी"), norm), safe_esc(caution, norm)])
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Janma Rashi Personality, Career & Remedies', '১. জন্ম রাশি স্বভাব, কর্ম ও প্রতিকার', '1. जन्म राशि स्वभाव, करियर व उपाय'), norm)}</h2>"
            + table(["Trait Category", "Astrological Analysis"], t_rows)
        )

    # 2. Client 01.pdf 15 Classical Classifications
    cr = data.get("client_rules") or {}
    if isinstance(cr, dict) and cr:
        cr_rows = []
        for k, v in cr.items():
            if not v or k in ("sign_index", "rashi_index", "index", "sources"):
                continue
            if k == "classifications" and isinstance(v, list):
                for item in v:
                    if isinstance(item, dict) and item.get("value"):
                        lbl = str(item.get("label") or item.get("key") or "Attribute")
                        vt = str(item.get("value") or "")
                        df = str(item.get("definition") or "").strip()
                        cr_rows.append([safe_esc(lbl, norm), safe_esc((f"{vt} — {df}" if df else vt)[:420], norm)])
                continue
            if k == "guna" and isinstance(v, dict):
                g_vals = [str(r.get("value") or "") for r in (v.get("readings") or []) if isinstance(r, dict) and r.get("value")]
                val_str = ", ".join(g_vals) if g_vals else ""
            elif isinstance(v, list):
                val_str = ", ".join(map(str, v))
            elif isinstance(v, dict):
                val_str = " | ".join(f"{sk}: {sv}" for sk, sv in v.items() if sv)
            else:
                val_str = str(v)
            if val_str:
                cr_rows.append([safe_esc(str(k).replace("_", " ").title(), norm), safe_esc(val_str[:420], norm)])
        if cr_rows:
            parts.append(
                f"<h2>{safe_esc(t3(norm, '2. Classical Rashi Attributes & Body Parts (01.pdf Canon)', '২. ১৫টি শাস্ত্রীয় রাশি শ্রেণিবিভাগ ও অঙ্গ (01.pdf)', '2. 15 शास्त्रीय राशि गुण एवं अंग (01.pdf)'), norm)}</h2>"
                + table(["Classical Attribute", "Classification"], cr_rows)
            )

    # 3. Sade Sati, Chandra Bala, Avakahada & Planetary Dignity
    sade = data.get("sade_sati_status") or {}
    cb = data.get("chandra_bala") or {}
    pd_dig = data.get("planetary_dignity") or {}
    extra_rows: list[tuple[str, str]] = []
    if isinstance(sade, dict) and sade:
        extra_rows.append(("Sade Sati Status", f"{sade.get('phase_title', '')} — {sade.get('description', '')} | {sade.get('remedy_summary', '')}"))
    if isinstance(cb, dict) and cb:
        extra_rows.append(("Today's Chandra Bala", f"{'Favorable' if cb.get('is_favorable') else 'Caution'} — {cb.get('description') or cb.get('summary', '')}"))
    if isinstance(pd_dig, dict) and pd_dig:
        extra_rows.append(("Moon & Lagna Lord Dignity", ", ".join(f"{k}: {v}" for k, v in pd_dig.items() if v)))
    if extra_rows:
        parts.append(kv_box(t3(norm, "3. Live Sade Sati, Chandra Bala & Dignity", "৩. সাড়ে সাতি, চন্দ্রবল ও গ্রহ মর্যাদা", "3. साढ़ेसाती, चंद्रबल व ग्रह स्थिति"), extra_rows, norm))

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Rashi Dossier | {name} | {rashi_name}",
        f"DivinLink রাশি রিপোর্ট | {name} | {rashi_name}",
        f"DivinLink राशि रिपोर्ट | {name} | {rashi_name}",
    )
    return pdf.finish(footer)
