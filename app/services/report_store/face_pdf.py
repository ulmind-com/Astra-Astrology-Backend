"""Face Reading & Samudrika/Mian Xiang PDF Dossier Builder (PyMuPDF, EN/BN/HI).

Reuses ReportPdf (Noto Bengali/Devanagari embedded fonts, cover banner, tables,
memory-safe finish) so Face Reading PDFs match Kundli & Report Store print quality.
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


def _draw_cover(pdf: ReportPdf, data: dict[str, Any], subject_name: str) -> None:
    lang = pdf.lang
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK FACE READING DOSSIER",
        _t(
            lang,
            "Samudrika Shastra & Mian Xiang Report",
            "সামুদ্রিক শাস্ত্র ও মুখাবয়ব বিশ্লেষণ রিপোর্ট",
            "सामुद्रिक शास्त्र एवं मुख पठन रिपोर्ट",
        ),
        _t(
            lang,
            "Tri-Zone Eras, Pancha Mahabhuta, 10 Facial Features, Moles & Kundli Sync",
            "ত্রি-মণ্ডল আয়ুচক্র, পঞ্চ মহাভূত, ১০টি অঙ্গ, তিল-শাস্ত্র ও কুণ্ডলী সামঞ্জস্য",
            "त्रि-मंडल आयु चक्र, पंच महाभूत, 10 अंग, तिल शास्त्र व कुंडली संरेखण",
        ),
    )

    quality = float(data.get("quality_score") or data.get("quality") or 0.9)
    q_pct = round(quality * 100 if quality <= 1.0 else quality, 1)
    pm = data.get("pancha_mahabhuta") or {}
    dom_el = _pick(pm, "element", lang) or str(pm.get("dominant_element") or "—")
    mahapurusha = _pick(pm, "mahapurusha", lang) or str(pm.get("mahapurusha") or "")
    tz = data.get("tri_zone_analysis") or {}
    ratio_str = str(tz.get("ratio_str") or "—")
    ks = data.get("kundli_sync") or {}
    nvi = data.get("name_vibration_insight") or {}

    img_bytes = _decode_data_url(data.get("visualization_image"))
    card_right = A4.width - MARGIN if not img_bytes else A4.width - MARGIN - 165

    box_rect = pymupdf.Rect(MARGIN, y + 6, card_right, y + 215)
    _draw_ornate_box_mupdf(page, box_rect, fill=CREAM_FILL_RGB)

    info_lines = [
        (_t(lang, "Subject Name", "ব্যক্তির নাম", "व्यक्ति का नाम"), subject_name),
        (_t(lang, "Scan Precision", "স্ক্যান নিখুঁততা", "स्कैन सटीकता"), f"{num(q_pct, lang)}%"),
        (
            _t(lang, "Dominant Element", "প্রধান মহাভূত ও যোগ", "प्रमुख महाभूत व योग"),
            f"{dom_el}" + (f" ({mahapurusha})" if mahapurusha else ""),
        ),
        (
            _t(lang, "Tri-Zone Ratio", "ত্রি-মণ্ডল অনুপাত (উচ্চ:মধ্য:নিম্ন)", "त्रि-मंडल अनुपात"),
            ratio_str,
        ),
    ]
    if ks.get("ascendant_sign"):
        asc_txt = _pick(ks, "ascendant_sign", lang) or str(ks["ascendant_sign"])
        info_lines.append(
            (_t(lang, "Lagna Synchronization", "লগ্ন সামঞ্জস্য", "लग्न संरेखण"), asc_txt)
        )
    if nvi.get("single_digit") or nvi.get("chaldean_total"):
        info_lines.append(
            (
                _t(lang, "Name Vibration", "নাম কম্পন", "नाम कम्पन"),
                str(nvi.get("single_digit") or nvi.get("chaldean_total")),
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
                + esc(_t(lang, "478-Landmark Biometric Mesh", "৪৭৮-পয়েন্ট বায়োমেট্রিক মেশ", "478-बिंदु बायोमेट्रिक मेश"))
                + "</div>",
            )
        except Exception:
            pass

    tz_desc = _pick(tz, "desc", lang) or _pick(pm, "traits", lang) or _t(
        lang,
        "Prepared from your 478-point facial landmark ratios under Vedic Samudrika & classical Physiognomy.",
        "৪৭৮-পয়েন্ট মুখাবয়ব পরিমাপ ও বৈদিক সামুদ্রিক শাস্ত্রের নিয়মে প্রস্তুত।",
        "478-बिंदु मुखाकृति मापन एवं वैदिक सामुद्रिक शास्त्र के नियमों से निर्मित।",
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y + 228, A4.width - MARGIN, y + 360),
        f"<h2>{esc(_t(lang, 'Core Physiognomy Summary', 'মূল সামুদ্রিক সারসংক্ষেপ', 'मुख्य मुखाकृति सारांश'))}</h2>"
        f"<div class='box'><p>{esc(tz_desc)}</p></div>",
    )
    batch.flush()


def _section_trizone_and_elements(data: dict[str, Any], lang: str) -> str:
    parts: list[str] = []
    tz = data.get("tri_zone_analysis") or {}
    eras = tz.get("eras") or []
    if eras:
        rows = []
        for e in eras:
            if not isinstance(e, dict):
                continue
            ename = _pick(e, "era_name", lang) or str(e.get("era_name") or "")
            age_span = str(e.get("age_span") or "—")
            pct = e.get("score_pct") or 0
            rulers = str(e.get("rulers") or "—")
            fc = _pick(e, "forecast", lang) or str(e.get("forecast_en") or "—")
            rows.append([f"<b>{esc(ename)}</b><br/><span class='small'>{esc(age_span)}</span>", esc(f"{num(pct, lang)}%"), esc(rulers), esc(fc)])
        parts.append(
            f"<h2>{esc(_t(lang, '1. Tri-Zone (Three Courts) Life Era Map', '১. ত্রি-মণ্ডল ও জীবনের তিন পর্যায়ের ফল', '1. त्रि-मंडल एवं जीवन के तीन चरण'))}</h2>"
            + table(
                [
                    _t(lang, "Zone & Age Span", "মণ্ডল ও বয়সকাল", "मंडल व आयु"),
                    _t(lang, "Balance", "অনুপাত", "अनुपात"),
                    _t(lang, "Planetary Rulers", "গ্রহ অধিপতি", "ग्रह स्वामी"),
                    _t(lang, "Forecast", "জীবনফল", "जीवन फल"),
                ],
                rows,
            )
        )

    pm = data.get("pancha_mahabhuta") or {}
    scores = pm.get("scores") or {}
    if scores:
        erows = [[f"<b>{esc(str(k).title())}</b>", esc(f"{round(float(v), 1)}%")] for k, v in scores.items()]
        traits = _pick(pm, "traits", lang)
        parts.append(
            f"<h2>{esc(_t(lang, '2. Pancha Mahabhuta & Mahapurusha Yoga', '২. পঞ্চ মহাভূত ও মহাপুরুষ যোগ', '2. पंच महाभूत एवं महापुरुष योग'))}</h2>"
            + (f"<div class='box'><p>{esc(traits)}</p></div>" if traits else "")
            + table([_t(lang, "Element", "তত্ত্ব", "तत्व"), _t(lang, "Dominance", "মাত্রা", "मात्रा")], erows)
        )

    ayur = data.get("ayurvedic_prakriti") or {}
    if isinstance(ayur, dict) and ayur:
        items = [f"{str(k).replace('_', ' ').title()}: {v}" for k, v in ayur.items() if isinstance(v, (str, int, float))]
        if items:
            parts.append(
                f"<h3>{esc(_t(lang, 'Ayurvedic Prakriti & Ojas Vitality', 'আয়ুর্বেদিক প্রকৃতি ও ওজস তেজ', 'आयुर्वेदिक प्रकृति एवं ओजस'))}</h3>"
                + bullets(items[:8])
            )
    return "".join(parts)


def _section_features(data: dict[str, Any], lang: str) -> str:
    sections = data.get("sections") or []
    if not sections:
        return ""
    rows = []
    for s in sections:
        if not isinstance(s, dict):
            continue
        flbl = str(s.get("feature_label") or s.get("feature") or "")
        opt = str(s.get("label") or s.get("option") or "")
        meaning = str(s.get("meaning") or "")
        area = str(s.get("area") or "General").title()
        rows.append([f"<b>{esc(flbl)}</b><br/><span class='small'>{esc(opt)} ({esc(area)})</span>", esc(meaning)])
    return (
        f"<h2>{esc(_t(lang, '3. 10-Part Samudrika Facial Feature Analysis', '৩. দশটি প্রধান মুখাবয়বের সামুদ্রিক বিচার', '3. दश-अंग सामुद्रिक मुखाकृति विश्लेषण'))}</h2>"
        + table([_t(lang, "Feature", "অঙ্গ ও ধরন", "अंग व प्रकार"), _t(lang, "Samudrika Interpretation", "সামুদ্রিক ফলাফল", "सामुद्रिक फल")], rows)
    )


def _section_forehead_moles_timeline_kundli(data: dict[str, Any], lang: str) -> str:
    parts: list[str] = []

    fh = data.get("forehead_lines_shastra") or {}
    if isinstance(fh, dict) and fh:
        cnt = data.get("forehead_lines_count")
        fh_items = [f"{str(k).replace('_', ' ').title()}: {v}" for k, v in fh.items() if v]
        parts.append(
            f"<h2>{esc(_t(lang, '4. Forehead Lines Shastra (Saptarishi Rekha)', '৪. কপালের সপ্তগ্রহ রেখা বিচার', '4. ललाट की सप्तग्रह रेखा विचार'))}</h2>"
            + (f"<p class='lead'>{esc(_t(lang, 'Lines traced:', 'শনাক্তকৃত রেখা সংখ্যা:', 'ललाट रेखा संख्या:'))} <b>{esc(num(cnt, lang))}</b></p>" if cnt is not None else "")
            + bullets(fh_items)
        )

    moles = data.get("detected_moles") or []
    if moles:
        mrows = []
        for m in moles:
            if not isinstance(m, dict):
                continue
            loc = _pick(m, "location", lang) or str(m.get("zone_id") or m.get("zone") or "Face Zone")
            ausp = m.get("is_auspicious")
            badge = (
                _t(lang, "Auspicious", "শুভ", "शुभ") if ausp is True else (_t(lang, "Caution", "সতর্কতা", "सावधानी") if ausp is False else "Neutral")
            )
            meaning = _pick(m, "meaning", lang) or str(m.get("interpretation") or "—")
            mrows.append([f"<b>{esc(loc)}</b>", esc(badge), esc(meaning)])
        if mrows:
            parts.append(
                f"<h2>{esc(_t(lang, '5. Moleology (Til-Shastra Analysis)', '৫. তিল-শাস্ত্র বিচার (অ্যানাটমিক্যাল দিক অনুসারে)', '5. तिल-शास्त्र (मोलोलॉजी) विश्लेषण'))}</h2>"
                + table([_t(lang, "Zone", "স্থান", "स्थान"), _t(lang, "Tendency", "প্রভাব", "प्रभाव"), _t(lang, "Meaning", "তাৎপর্য", "फल")], mrows)
            )

    tl = data.get("timeline_100_summary") or {}
    if isinstance(tl, dict) and tl:
        tl_items = [f"{str(k).replace('_', ' ').title()}: {v}" for k, v in tl.items() if isinstance(v, (str, int, float)) and v]
        if tl_items:
            parts.append(
                f"<h2>{esc(_t(lang, '6. 100-Year Facial Destiny Map', '৬. ১০০ বছরের মুখ-ভাগ্য মানচিত্র', '6. 100-वर्षीय मुख-भाग्य मानचित्र'))}</h2>"
                + bullets(tl_items[:10])
            )

    ks = data.get("kundli_sync") or {}
    if isinstance(ks, dict) and ks.get("sync_available"):
        hc = ks.get("house_correlations") or []
        if hc:
            hrows = [
                [
                    esc(str(h.get("house") or "")),
                    esc(_pick(h, "face_part", lang) or str(h.get("face_part") or "")),
                    esc(str(h.get("planets_occupying") or "—")),
                    esc(_pick(h, "status_note", lang) or _pick(h, "significance", lang) or "—"),
                ]
                for h in hc
                if isinstance(h, dict)
            ]
            parts.append(
                f"<h2>{esc(_t(lang, '7. 12-House Kundli – Face Synchronization', '৭. ১২ ভাব ও মুখমণ্ডলের কুণ্ডলী সামঞ্জস্য', '7. 12 भाव एवं मुखाकृति कुंडली संरेखण'))}</h2>"
                + table(
                    [_t(lang, "House", "ভাব", "भाव"), _t(lang, "Face Zone", "মুখের অংশ", "चेहरे का भाग"), _t(lang, "Planets", "গ্রহ", "ग्रह"), _t(lang, "Sync Note", "সামঞ্জস্য", "संरेखण")],
                    hrows,
                )
            )
        rems = ks.get("remedies") or []
        if rems:
            rem_items = [
                f"{_pick(r, 'planet', lang) or r.get('planet', '')}: {_pick(r, 'remedy', lang) or r.get('description', '') or str(r)}"
                for r in rems
                if isinstance(r, dict)
            ]
            if rem_items:
                parts.append(
                    f"<h2>{esc(_t(lang, '8. Vedic Remedies & Harmonization', '৮. বৈদিক প্রতিকার ও রত্ন পরামর্শ', '8. वैदिक उपाय एवं रत्न परामर्श'))}</h2>"
                    + bullets(rem_items)
                )

    rect = data.get("birth_rectification") or {}
    if isinstance(rect, dict) and rect:
        rect_items = [f"{str(k).replace('_', ' ').title()}: {v}" for k, v in rect.items() if isinstance(v, (str, int, float, bool))]
        if rect_items:
            parts.append(
                f"<h3>{esc(_t(lang, 'Birth Time Verification from Lagna Facial Traits', 'লগ্ন-মুখাবয়ব ভিত্তিক জন্মসময় যাচাই', 'लग्न-मुखाकृति जन्म समय सत्यापन'))}</h3>"
                + bullets(rect_items[:8])
            )

    meas = data.get("measurements") or {}
    if isinstance(meas, dict) and meas:
        m_rows = [[esc(str(k).replace("_", " ").title()), esc(f"{float(v):.4f}" if isinstance(v, (int, float)) else str(v))] for k, v in list(meas.items())[:22]]
        parts.append(
            f"<h2>{esc(_t(lang, '9. Biometric Facial Proportions', '৯. জৈবিক মুখমণ্ডলের আনুপাতিক মাপ', '9. बायोमेट्रिक मुखाकृति अनुपात'))}</h2>"
            + table([_t(lang, "Metric", "পরিমাপ", "माप"), _t(lang, "Ratio Value", "অনুপাত", "अनुपात")], m_rows)
        )
    return "".join(parts)


def generate_face_reading_pdf(
    data: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build a complete A4 DivinLink Face Reading PDF dossier from reading/scan data."""
    norm_lang = lang if lang in ("en", "bn", "hi") else "en"
    pdf = ReportPdf(norm_lang)
    _draw_cover(pdf, data, subject_name)
    html_body = (
        _section_trizone_and_elements(data, norm_lang)
        + _section_features(data, norm_lang)
        + _section_forehead_moles_timeline_kundli(data, norm_lang)
    )
    if html_body.strip():
        pdf.story(html_body)
    footer = _t(
        norm_lang,
        f"DivinLink Face Reading | {subject_name} | 478-Point Samudrika Engine",
        f"DivinLink মুখ-পাঠ | {subject_name} | ৪৭৮-পয়েন্ট সামুদ্রিক শাস্ত্র ইঞ্জিনে তৈরি",
        f"DivinLink मुख पठन | {subject_name} | 478-बिंदु सामुद्रिक इंजन द्वारा निर्मित",
    )
    return pdf.finish(footer)


def generate_couple_face_pdf(
    match_data: dict[str, Any],
    *,
    partner_a_name: str = "Partner A",
    partner_b_name: str = "Partner B",
    lang: str = "en",
) -> bytes:
    """Build A4 Couple Mukha Milan (Bilateral Physiognomic Synastry) PDF Dossier."""
    from app.services.report_store.pdf_helpers import (
        draw_cover_summary_box,
        kv_box,
        safe_esc,
    )

    norm_lang = lang if lang in ("en", "bn", "hi") else "en"
    pdf = ReportPdf(norm_lang)

    overall = round(float(match_data.get("overall_compatibility_score") or 0), 1)
    comm = round(float(match_data.get("communication_harmony_score") or 0), 1)
    dest = round(float(match_data.get("destiny_alignment_score") or 0), 1)
    harm = bool(match_data.get("is_harmonious", True))

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK COUPLE MUKHA MILAN SYNASTRY DOSSIER",
        _t(
            norm_lang,
            f"Mukha Milan Report — {partner_a_name} & {partner_b_name}",
            f"যুগল মুখ মিলন (Mukha Milan) — {partner_a_name} ও {partner_b_name}",
            f"युगल मुख मिलन रिपोर्ट — {partner_a_name} एवं {partner_b_name}",
        ),
        _t(
            norm_lang,
            "Samudrika Bilateral Geometry, Pancha Mahabhuta Synergy & Marital Harmony",
            "সামুদ্রিক শাস্ত্রীয় মুখাবয়ব জ্যামিতি, পঞ্চ মহাভূত সংহতি ও দাম্পত্য সামঞ্জস্য",
            "सामुद्रिक मुखाकृति ज्यामिति, पंच महाभूत समन्वय एवं दांपत्य सामंजस्य",
        ),
    )

    meta_rows = [
        (_t(norm_lang, "Couple", "যুগল", "युगल"), f"{partner_a_name} & {partner_b_name}"),
        (_t(norm_lang, "Overall Harmony", "সার্বিক মিলন স্কোর", "कुल सामंजस्य"), f"{overall}% ({'Harmonious' if harm else 'Requires Conscious Alignment'})"),
        (_t(norm_lang, "Communication Harmony", "যোগাযোগ সামঞ্জস্য", "संवाद सामंजस्य"), f"{comm}%"),
        (_t(norm_lang, "Destiny Alignment", "ভাগ্য ও জীবনপথ মেলবন্ধন", "भाग्य संरेखण"), f"{dest}%"),
        (_t(norm_lang, "Elemental Pairing", "তত্ত্বগত যুগল", "तत्व युगल"), f"{match_data.get('partner_a_element', '—')} + {match_data.get('partner_b_element', '—')}"),
        (_t(norm_lang, "Date", "তারিখ", "तिथि"), today(norm_lang)),
    ]
    draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=146)
    batch.flush()

    parts: list[str] = []
    strengths = match_data.get(f"strengths_{norm_lang}") or match_data.get("strengths_en") or []
    challenges = match_data.get(f"challenges_{norm_lang}") or match_data.get("challenges_en") or []
    advice = str(match_data.get(f"harmonizing_advice_{norm_lang}") or match_data.get("harmonizing_advice_en") or "")

    parts.append(
        f"<h2>{safe_esc(_t(norm_lang, '1. Bilateral Compatibility Scorecard', '১. দ্বিপাক্ষিক মুখ মিলন স্কোরকার্ড', '1. द्विपक्षीय मुख मिलन स्कोरकार्ड'), norm_lang)}</h2>"
        + table(
            ["Metric", "Score %", "Element / Note"],
            [
                [_t(norm_lang, "Overall Compatibility", "সার্বিক সামঞ্জস্য", "समग्र अनुकूलता"), f"<b>{overall}%</b>", "Harmonious" if harm else "Needs Tuning"],
                [_t(norm_lang, "Communication & Expression", "কথা ও ভাব বিনিময়", "संवाद एवं अभिव्यक्ति"), f"<b>{comm}%</b>", "Eyebrow, Eye & Lip Balance"],
                [_t(norm_lang, "Destiny & Longevity Bond", "ভাগ্য ও স্থায়িত্ব", "भाग्य व स्थिरता"), f"<b>{dest}%</b>", f"{match_data.get('partner_a_element', '')} + {match_data.get('partner_b_element', '')}"],
            ],
        )
    )

    if strengths:
        parts.append(
            f"<h3>{safe_esc(_t(norm_lang, '2. Relationship Strengths', '২. সম্পর্কের ইতিবাচক দিক', '2. संबंध के सकारात्मक पक्ष'), norm_lang)}</h3>"
            + bullets([safe_esc(s, norm_lang) for s in strengths])
        )
    if challenges:
        parts.append(
            f"<h3>{safe_esc(_t(norm_lang, '3. Areas Needing Mindful Harmony', '৩. সতর্কতা ও সমন্বয়ের ক্ষেত্র', '3. सावधानी एवं समन्वय क्षेत्र'), norm_lang)}</h3>"
            + bullets([safe_esc(c, norm_lang) for c in challenges])
        )
    if advice:
        parts.append(
            kv_box(
                _t(norm_lang, "4. Harmonizing Vedic Counsel", "৪. সামঞ্জস্য বৃদ্ধির পরামর্শ", "4. सामंजस्य बढ़ाने के उपाय"),
                [(_t(norm_lang, "Advice", "পরামর্শ", "परामर्श"), advice)],
                norm_lang,
            )
        )

    pdf.story("".join(parts))
    footer = _t(
        norm_lang,
        f"DivinLink Mukha Milan | {partner_a_name} & {partner_b_name}",
        f"DivinLink যুগল মুখ মিলন | {partner_a_name} ও {partner_b_name}",
        f"DivinLink युगल मुख मिलन | {partner_a_name} एवं {partner_b_name}",
    )
    return pdf.finish(footer)
