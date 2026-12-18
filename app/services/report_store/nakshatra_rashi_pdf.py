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
    tone_class,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, bullets, table, today


def generate_nakshatra_pdf(
    data: dict[str, Any],
    *,
    subject_name: str | None = None,
    lang: str = "en",
) -> bytes:
    """Build complete A4 Birth Star & Nakshatra Dossier including Saptarishis Rules & Tara Bala."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    name = subject_name or str(data.get("name") or "Seeker")
    nak_name = pick_i18n_dict(
        {"en": data.get("nakshatra_name_en"), "bn": data.get("nakshatra_name_bn"), "hi": data.get("nakshatra_name_hi")},
        norm,
    )
    rashi_name = pick_i18n_dict(
        {"en": data.get("rashi_name_en"), "bn": data.get("rashi_name_bn"), "hi": data.get("rashi_name_hi")},
        norm,
    )
    asc_rashi_1 = int(data.get("ascendant_rashi_index") or 0) + 1
    moon_rashi_1 = int(data.get("rashi_index") or 0) + 1
    planets = data.get("planets") or []

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK VEDIC NAKSHATRA & SAPTARISHIS DOSSIER",
        t3(norm, f"Nakshatra Report — {nak_name} (Pada {data.get('pada', 1)})", f"নক্ষত্র ফলাফল রিপোর্ট — {nak_name} (পাদ {data.get('pada', 1)})", f"नक्षत्र एवं ताराबल रिपोर्ट — {nak_name} (पाद {data.get('pada', 1)})"),
        t3(
            norm,
            "Avakhada Chakra, Ascendant Nakshatra, Saptarishis Techniques, Daily Tara Bala & Compatibility",
            "অবকহড়া চক্র, লগ্ন নক্ষত্র, সপ্তর্ষি নক্ষত্র টেকনিক, দৈনিক তারাবল ও নক্ষত্র মিলন",
            "अवकहड़ा चक्र, लग्न नक्षत्र, सप्तर्षि नक्षत्र सूत्र, दैनिक ताराबल व नक्षत्र मिलान",
        ),
    )

    asc_nak = pick_i18n_dict(
        {"en": data.get("ascendant_nakshatra_name"), "bn": data.get("ascendant_nakshatra_name_bn"), "hi": data.get("ascendant_nakshatra_name_hi")},
        norm,
    )
    asc_sign_lbl = pick_i18n_dict(
        {"en": data.get("ascendant_rashi_name_en"), "bn": data.get("ascendant_rashi_name_bn"), "hi": data.get("ascendant_rashi_name_hi")},
        norm,
    )
    meta_rows = [
        (t3(norm, "Native", "জাতক/জাতিকা", "जातक"), name),
        (t3(norm, "Birth Date & Time", "জন্ম বিবরণ", "जन्म विवरण"), f"{data.get('birth_date_formatted', '')} | {data.get('birth_time_formatted', '')} | {data.get('birth_place', '')}"),
        (t3(norm, "Birth Star & Lord", "জন্ম নক্ষত্র ও অধিপতি", "जन्म नक्षत्र व स्वामी"), f"{nak_name} (Pada {data.get('pada', 1)}) | Star Lord: {data.get('star_lord', '')} | Sub-Lord: {data.get('kp_sub_lord', '')}"),
        (t3(norm, "Moon Sign & Ascendant", "চন্দ্র রাশি ও লগ্ন", "चंद्र राशि व लग्न"), f"{rashi_name} ({data.get('rashi_lord', '')}) | Lagna: {asc_sign_lbl} ({asc_nak})"),
        (t3(norm, "Sacred Deity & Tree", "আরাধ্য দেবতা ও বৃক্ষ", "देवता एवं वृक्ष"), f"{data.get('deity', '')} | {data.get('sacred_tree', '')} | Namakshar: {data.get('current_namakshar', '')}"),
        (t3(norm, "Ayanamsa & Generated", "অয়নাংশ ও তারিখ", "अयनांश व तिथि"), f"{data.get('ayanamsa_name', '')} ({round(float(data.get('ayanamsa_degrees') or 0), 4)} deg) | {today(norm)}"),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=150)

    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    pdf.vedic_chart(
        page,
        batch,
        pymupdf.Rect(MARGIN, next_y, MARGIN + chart_w, next_y + chart_w + 18),
        asc_sign=asc_rashi_1,
        planets=extract_chart_planets(planets, asc_sign_1_based=asc_rashi_1),
        title=t3(norm, "Birth Lagna (D1) Chart", "জন্ম লগ্ন কুণ্ডলী", "जन्म लग्न कुंडली"),
    )
    pdf.vedic_chart(
        page,
        batch,
        pymupdf.Rect(MARGIN + chart_w + 16, next_y, A4.width - MARGIN, next_y + chart_w + 18),
        asc_sign=moon_rashi_1,
        planets=extract_chart_planets(planets, asc_sign_1_based=moon_rashi_1),
        title=t3(norm, "Chandra (Moon) Chart", "চন্দ্র রাশি কুণ্ডলী", "चंद्र राशि कुंडली"),
    )
    batch.flush()

    parts: list[str] = []

    # 1. Avakahada Chakra & Gandanta/Pushkara/Dasha Balance
    av = data.get("avakahada") or {}
    if isinstance(av, dict) and av:
        av_rows = [[safe_esc(str(k).replace("_", " ").title(), norm), safe_esc(v, norm)] for k, v in av.items() if v]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Avakahada Chakra & Birth Coordinates', '১. অবকহড়া চক্র ও জন্ম-বৈশিষ্ট্য', '1. अवकहड़ा चक्र एवं जन्म विवरण'), norm)}</h2>"
            + table(["Attribute", "Vedic Value"], av_rows)
        )

    special_rows: list[tuple[str, str]] = []
    db = data.get("dasha_balance") or {}
    if isinstance(db, dict) and db:
        special_rows.append(("Dasha Balance at Birth", f"{db.get('starting_lord', '')} — {db.get('balance_text') or db.get('years_remaining', '')}"))
    gand = data.get("gandanta") or {}
    if isinstance(gand, dict) and gand:
        special_rows.append(("Gandanta / Gandamoola", f"{'ACTIVE' if gand.get('is_gandanta') else 'Clear'} — {gand.get('description', '')}"))
    push = data.get("pushkara") or {}
    if isinstance(push, dict) and push:
        special_rows.append(("Pushkara Navamsha / Bhaga", f"{'ACTIVE' if push.get('is_pushkara') else 'Standard'} — {push.get('description', '')}"))
    dt = data.get("daily_tara_bala") or {}
    if isinstance(dt, dict) and dt.get("tara_name"):
        special_rows.append(("Today's Live Tara Bala", f"{dt.get('tara_name', '')} ({dt.get('today_nakshatra', '')}) — {dt.get('summary') or dt.get('status', '')}"))
    if special_rows:
        parts.append(kv_box(t3(norm, "2. Gandanta, Pushkara & Live Tara Status", "২. গণ্ডান্ত, পুষ্করা ও আজকের তারাবল", "2. गंडांत, पुष्कर एवं आज का ताराबल"), special_rows, norm))

    # 2. Planetary Nakshatra Positions
    if planets:
        pl_rows = [
            [
                f"<b>{safe_esc(p.get('name_bn') if norm == 'bn' else (p.get('name_hi') if norm == 'hi' else p.get('name')), norm)}</b>" + (" (R)" if p.get("is_retrograde") else ""),
                safe_esc(f"{p.get('sign', '')} {p.get('degree_formatted', '')}", norm),
                f"H{p.get('house', '')}",
                safe_esc(f"{p.get('nakshatra', '')} (Pada {p.get('pada', '')})", norm),
                safe_esc(p.get("dignity") or "—", norm),
            ]
            for p in planets if isinstance(p, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '3. Planetary Nakshatra Placements', '৩. নবগ্রহের নক্ষত্র অবস্থান', '3. नवग्रह नक्षत्र स्थिति'), norm)}</h2>"
            + table(["Planet", "Sign & Degree", "House", "Nakshatra & Pada", "Dignity"], pl_rows)
        )

    # 3. Four Padas Analysis
    padas = data.get("padas") or []
    if padas:
        pd_rows = [
            [
                f"Pada {pd.get('pada_number') or pd.get('pada')} ({safe_esc(pd.get('navamsha_sign'), norm)})",
                safe_esc(pd.get("syllable") or pd.get("akshara"), norm),
                safe_esc(pd.get("prediction") or pd.get("traits"), norm),
            ]
            for pd in padas if isinstance(pd, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '4. Four Pada & Navamsha Breakdown', '৪. চারটি পাদ ও নবাংশ ফলাফল', '4. चारों पाद व नवांश विश्लेषण'), norm)}</h2>"
            + table(["Pada (Navamsha)", "Akshara", "Pada Characteristics"], pd_rows)
        )

    # 4. Saptarishis Predictive Techniques (Client Rules)
    cr = data.get("client_rules") or {}
    if isinstance(cr, dict) and cr:
        techs = cr.get("techniques") or cr.get("rules") or []
        if isinstance(techs, list) and techs:
            t_rows = [
                [
                    safe_esc(tc.get("title") or tc.get("rule_id") or "", norm),
                    f"<span class='{tone_class('good' if tc.get('triggered') else 'mid')}'>{'TRIGGERED' if tc.get('triggered') else 'Reference'}</span>",
                    safe_esc(tc.get("text") or tc.get("meaning") or tc.get("description") or "", norm),
                ]
                for tc in techs[:30] if isinstance(tc, dict)
            ]
            parts.append(
                f"<h2>{safe_esc(t3(norm, '5. Saptarishis Predictive Nakshatra Techniques', '৫. সপ্তর্ষি নক্ষত্র ভবিষ্যদ্বাণী সূত্র', '5. सप्तर्षि नक्षत्र भविष्यवाणी सूत्र'), norm)}</h2>"
                + table(["Technique", "Chart Status", "Rule & Interpretation"], t_rows)
            )

    # 5. Nakshatra Traits, Career, Health, Relationships & Remedies
    traits = data.get("traits") or {}
    if isinstance(traits, dict) and traits:
        tr_rows = [
            (k.replace("_", " ").title(), ", ".join(map(str, v)) if isinstance(v, list) else str(v))
            for k, v in traits.items() if v
        ]
        parts.append(kv_box(t3(norm, "6. Personality, Career, Health & Remedies", "৬. স্বভাব, কর্মজীবন, স্বাস্থ্য ও প্রতিকার", "6. स्वभाव, करियर, स्वास्थ्य एवं उपाय"), tr_rows[:16], norm))

    # 6. 27-Nakshatra Tara Bala Matrix
    tb = data.get("tarabala") or []
    if tb:
        tb_rows = [
            [
                safe_esc(t.get("tara_name") or t.get("name"), norm),
                f"<span class='{tone_class('good' if t.get('is_auspicious') else 'bad')}'>{safe_esc(t.get('nature') or ('Good' if t.get('is_auspicious') else 'Caution'), norm)}</span>",
                safe_esc(", ".join(t.get("nakshatras") or []) or t.get("nakshatra", ""), norm),
                safe_esc(t.get("guidance") or t.get("effect") or "", norm),
            ]
            for t in tb[:27] if isinstance(t, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '7. Complete Tara Bala Compatibility Table', '৭. সম্পূর্ণ তারাবল সামঞ্জস্য সারণি', '7. सम्पूर्ण ताराबल अनुकूलता तालिका'), norm)}</h2>"
            + table(["Tara Category", "Quality", "Nakshatra(s)", "Guidance"], tb_rows)
        )

    # 7. Medical Profile & Beej Mantra
    med = data.get("medical_astro_profile") or {}
    if isinstance(med, dict) and med:
        m_items = [f"<b>{safe_esc(str(k).replace('_', ' ').title(), norm)}:</b> {safe_esc(v, norm)}" for k, v in med.items() if v]
        if m_items:
            parts.append(f"<h3>{safe_esc(t3(norm, '8. Medical Astrology & Organ Sensitivity', '৮. মেডিক্যাল জ্যোতিষ ও অঙ্গ-স্বাস্থ্য', '8. चिकित्सीय ज्योतिष व स्वास्थ्य'), norm)}</h3>" + bullets(m_items[:10]))

    if data.get("beej_mantra"):
        parts.append(kv_box(t3(norm, "9. Nakshatra Beej Mantra", "৯. নক্ষত্র বীজমন্ত্র", "9. नक्षत्र बीज मंत्र"), [("Mantra", str(data["beej_mantra"]))], norm))

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Nakshatra | {name} | {nak_name} Pada {data.get('pada', 1)}",
        f"DivinLink নক্ষত্র | {name} | {nak_name} পাদ {data.get('pada', 1)}",
        f"DivinLink नक्षत्र | {name} | {nak_name} पाद {data.get('pada', 1)}",
    )
    return pdf.finish(footer)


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
