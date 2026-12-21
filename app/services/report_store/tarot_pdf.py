"""Tarot Card Reading, Panchatattva Synthesis & Time Events A4 PDF Dossier (EN/BN/HI)."""

from __future__ import annotations

from typing import Any

import pymupdf

from app.services.astrology.kundli_royal_theme import (
    CREAM_FILL_RGB,
    _draw_ornate_box_mupdf,
)
from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    kv_box,
    norm_lang,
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


def _draw_elemental_bars(
    pdf: ReportPdf,
    page: pymupdf.Page,
    batch: Any,
    rect: pymupdf.Rect,
    breakdown: dict[str, Any],
    space_pct: int,
    lang: str,
) -> None:
    """Draw a visual Panchatattva (5 Elements including Space/Akasha) bar box on Page 1."""
    _draw_ornate_box_mupdf(page, rect, fill=CREAM_FILL_RGB)

    total = max(1, sum(int(v or 0) for v in breakdown.values()))
    rows_html = []
    for k, v in breakdown.items():
        cnt = int(v or 0)
        pct = round((cnt / total) * 100)
        rows_html.append(
            f"<tr><td style='border:none;padding:2.5pt 4pt;font-weight:700;'>{safe_esc(k, lang)}</td>"
            f"<td style='border:none;padding:2.5pt 4pt;text-align:right;'>{cnt} ({pct}%)</td></tr>"
        )
    if space_pct:
        rows_html.append(
            f"<tr><td style='border:none;padding:2.5pt 4pt;font-weight:700;color:#6E1515;'>{safe_esc(t3(lang, 'Akasha (Space)', 'আকাশ তত্ত্ব (Space)', 'आकाश तत्व (Space)'), lang)}</td>"
            f"<td style='border:none;padding:2.5pt 4pt;text-align:right;font-weight:700;'>{space_pct}%</td></tr>"
        )

    title = t3(lang, "Panchatattva Balance", "পঞ্চতত্ত্ব ভারসাম্য", "पंचतत्व संतुलन")
    pdf.html_box(
        batch,
        pymupdf.Rect(rect.x0 + 10, rect.y0 + 8, rect.x1 - 10, rect.y1 - 8),
        f"<h3>{safe_esc(title, lang)}</h3><table style='margin:0;'>{''.join(rows_html)}</table>",
    )


def generate_tarot_pdf(
    data: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build complete A4 Tarot Spread, Astro-Resonance & Remedial PDF Dossier."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK SACRED TAROT & ASTRO-RESONANCE DOSSIER",
        str(data.get("spread_name") or t3(norm, "Tarot Reading Report", "ট্যারো কার্ড রিডিং রিপোর্ট", "टैरो कार्ड रीडिंग रिपोर्ट")),
        t3(
            norm,
            "Major & Minor Arcana, Panchatattva Space/Element Synthesis, Timing & Vedic Remedies",
            "মেজর ও মাইনর আরকানা, পঞ্চতত্ত্ব আকাশ-উপাদান, সময়-গণনা ও বৈদিক প্রতিকার",
            "मेजर व माइनर आर्काना, पंचतत्व आकाश समन्वय, समय गणना एवं वैदिक उपाय",
        ),
    )

    fav_score = data.get("favorable_score")
    verdict = str(data.get("divine_verdict") or "—")
    score_txt = f"{fav_score}% ({verdict})" if fav_score is not None else verdict
    cards = data.get("drawn_cards") or []

    meta_rows = [
        (t3(norm, "Seeker", "জাতক/প্রশ্নকর্তা", "प्रश्नकर्ता"), subject_name),
        (t3(norm, "Question / Focus", "প্রশ্ন ও বিষয়", "प्रश्न एवं विषय"), str(data.get("question") or data.get("category") or "General Guidance")),
        (t3(norm, "Spread & Cards", "স্প্রেড ও কার্ড সংখ্যা", "स्प्रेड व कार्ड"), f"{data.get('spread_name', '')} ({len(cards)} cards)"),
        (t3(norm, "Divine Verdict & Score", "ফলাফল ও স্কোর", "निर्णय एवं स्कोर"), score_txt),
        (t3(norm, "Predicted Timeframe", "সম্ভাব্য সময়", "संभावित समय"), str(data.get("predicted_timeframe") or "—")),
        (t3(norm, "Dominant Element", "প্রধান তত্ত্ব", "प्रमुख तत्व"), str(data.get("dominant_element") or "—")),
        (t3(norm, "Lucky Day & Color", "শুভ দিন ও রঙ", "शुभ दिन व रंग"), f"{data.get('auspicious_day') or '—'} | {data.get('auspicious_color') or '—'}"),
        (t3(norm, "Date", "তারিখ", "तिथि"), today(norm)),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=166)

    breakdown = data.get("elemental_breakdown") or {}
    space_pct = int(data.get("space_akasha_percentage") or 0)
    el_rect = pymupdf.Rect(MARGIN, next_y, MARGIN + 220, next_y + 160)
    _draw_elemental_bars(pdf, page, batch, el_rect, breakdown, space_pct, norm)

    syn_html = (
        f"<div class='box'><h3>{safe_esc(t3(norm, 'Karmic Synthesis', 'কর্মফল ও সারসংক্ষেপ', 'कार्मिक सार'), norm)}</h3>"
        f"<p>{safe_esc(data.get('karmic_synthesis') or '', norm)}</p>"
        f"<p style='margin-top:4pt;'><b>{safe_esc(t3(norm, 'Mantra', 'বৈদিক মন্ত্র', 'वैदिक मंत्र'), norm)}:</b> {safe_esc(data.get('vedic_mantra') or '—', norm)}</p></div>"
    )
    pdf.html_box(batch, pymupdf.Rect(MARGIN + 232, next_y, A4.width - MARGIN, next_y + 190), syn_html)
    batch.flush()

    parts: list[str] = []

    # 1. Card-by-Card Position Readings
    if cards:
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Position-by-Position Card Analysis', '১. প্রতিটি পজিশন ও কার্ডের বিস্তারিত ব্যাখ্যা', '1. प्रत्येक स्थिति और कार्ड का विश्लेषण'), norm)}</h2>"
        )
        c_rows = []
        for idx, dc in enumerate(cards, start=1):
            if not isinstance(dc, dict):
                continue
            card = dc.get("card") or {}
            cname = str(card.get("name") or f"Card {idx}")
            ori = str(dc.get("orientation") or "upright").title()
            yn = str(dc.get("yes_no") or card.get("yes_no") or "—")
            yn_cls = tone_class(yn)
            meta = " | ".join(
                str(x)
                for x in (
                    f"{str(card.get('arcana') or '').title()}",
                    dc.get("space_element") or card.get("space_element") or card.get("element"),
                    card.get("vedic_graha"),
                    card.get("astrology"),
                    dc.get("timing_window") or card.get("timing_window"),
                )
                if x
            )
            kws = ", ".join(str(k) for k in (dc.get("keywords") or [])[:5])
            aff = dc.get("affirmation") or card.get("affirmation") or ""
            body_parts = [
                f"<b>{safe_esc(dc.get('one_liner') or card.get('one_liner') or '', norm)}</b><br/>" if (dc.get("one_liner") or card.get("one_liner")) else "",
                safe_esc(dc.get("relevant_interpretation") or "", norm),
                f"<br/><span class='small'><b>Advice:</b> {safe_esc(dc.get('advice') or '', norm)}</span>" if dc.get("advice") else "",
                f"<br/><span class='small'><b>Affirmation:</b> {safe_esc(aff, norm)}</span>" if aff else "",
                f"<br/><span class='small'><b>Keywords:</b> {safe_esc(kws, norm)}</span>" if kws else "",
            ]
            c_rows.append([
                f"<b>#{idx}. {safe_esc(dc.get('position_title') or dc.get('position_role'), norm)}</b><br/><span class='small'>{safe_esc(dc.get('position_description') or '', norm)}</span>",
                f"<b>{safe_esc(cname, norm)}</b><br/><span class='small'>{safe_esc(ori, norm)}</span><br/><span class='{yn_cls}'>{safe_esc(yn, norm)}</span><br/><span class='small'>{safe_esc(meta, norm)}</span>",
                "".join(p for p in body_parts if p),
            ])
        parts.append(table(["Position", "Drawn Card & Timing", "Interpretation, Advice & Affirmation"], c_rows))

    # 2. Spread Patterns, Court Personas, Special Signals & Timing Breakdown
    patterns = data.get("spread_patterns") or []
    signals = data.get("special_signals") or []
    tb = data.get("timing_breakdown") or {}
    if patterns or signals or tb or data.get("number_planet_resonance"):
        info_rows: list[tuple[str, str]] = []
        if data.get("number_planet_resonance"):
            info_rows.append((t3(norm, "Number & Planet Resonance", "সংখ্যা ও গ্রহ সামঞ্জস্য", "अंक एवं ग्रह समन्वय"), str(data["number_planet_resonance"])))
        if data.get("court_personas"):
            info_rows.append((t3(norm, "Court Personas", "কোর্ট ব্যক্তিত্ব", "कोर्ट व्यक्तित्व"), ", ".join(str(x) for x in data["court_personas"])))
        if isinstance(tb, dict) and tb:
            info_rows.append((t3(norm, "Time Events Breakdown", "সময় বিভাজন", "समय विभाजन"), " | ".join(f"{k}: {v}" for k, v in tb.items() if v)))
        parts.append(kv_box(t3(norm, "2. Esoteric Patterns & Astrological Alignment", "২. বিশেষ সংকেত ও জ্যোতিষ সংযোগ", "2. विशेष संकेत एवं ज्योतिषीय संरेखण"), info_rows, norm))
        if patterns:
            parts.append(f"<h3>{safe_esc(t3(norm, 'Spread Patterns', 'স্প্রেড প্যাটার্ন', 'स्प्रेड पैटर्न'), norm)}</h3>" + bullets([safe_esc(p, norm) for p in patterns]))
        if signals:
            parts.append(f"<h3>{safe_esc(t3(norm, 'Special Signals', 'বিশেষ সংকেত', 'विशेष संकेत'), norm)}</h3>" + bullets([safe_esc(s, norm) for s in signals]))

    # 3. Astrological & Natal Resonance
    astro_res = data.get("astrological_resonance") or {}
    if isinstance(astro_res, dict) and astro_res:
        ar_rows = [[safe_esc(str(k).replace("_", " ").title(), norm), safe_esc(v, norm)] for k, v in astro_res.items() if v]
        if ar_rows:
            parts.append(
                f"<h2>{safe_esc(t3(norm, '3. Natal Moon & Dasha Resonance', '৩. জন্মরাশি ও দশা সংযোগ', '3. जन्मराशि व दशा संरेखण'), norm)}</h2>"
                + table(["Factor", "Resonance Detail"], ar_rows)
            )

    # 4. Actionable Guidance & Prescribed Remedy
    parts.append(
        kv_box(
            t3(norm, "4. Actionable Guidance & Prescribed Remedy", "৪. করণীয় পরামর্শ ও শাস্ত্রীয় প্রতিকার", "4. व्यावहारिक मार्गदर्शन एवं उपाय"),
            [
                (t3(norm, "Action Plan", "করণীয়", "कार्रवाई योजना"), str(data.get("actionable_guidance") or "")),
                (t3(norm, "Prescribed Remedy", "প্রতিকার", "उपाय"), str(data.get("prescribed_remedy") or "")),
                (t3(norm, "Mantra", "মন্ত্র", "मंत्र"), str(data.get("vedic_mantra") or "")),
            ],
            norm,
        )
    )

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Tarot | {subject_name} | 78-Card Panchatattva & Vedic Resonance Engine",
        f"DivinLink ট্যারো | {subject_name} | ৭৮-কার্ড পঞ্চতত্ত্ব ও বৈদিক ইঞ্জিন",
        f"DivinLink टैरो | {subject_name} | 78-कार्ड पंचतत्व एवं वैदिक इंजन",
    )
    return pdf.finish(footer)
