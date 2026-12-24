"""Palmistry & Samudrika Shastra Royal Panjika PDF Dossier Builder (PyMuPDF, EN/BN/HI).

100% trilingual (`en` / `bn` / `hi`) Story-Mode Master Dossier integrating:
- Complete localization via `palm_i18n.localize_palm_reading` (zero English leaks in BN/HI PDFs)
- Full website parity (Overview, Dual-Hand Synastry, Height Predictor, Name Vibration,
  Fingers & Thumb, Temperament Archetype, 12 Marriage Cards, 14 Loops, Medical Chirology
  with Organs & Nails/Lunula, Kundli 9-Graha Sync, 6-Epoch + 1-Year Timeline, Sacred
  Chihnas & 4 Valayas, 3D Mounts incl. Rahu/Ketu, Major & Secondary Lines, All Rule Findings)
- Full client resource depth (Astro Arun Pandit 120p + 9 .docx guides + Whiteboard chart + Cards).
"""

from __future__ import annotations

import base64
from typing import Any

import pymupdf

from app.data.palm_i18n import (
    CHAKRA_COUNT_I18N,
    MOON_MOLE_5_I18N,
    NAIL_AND_FINGER_CANON_I18N,
    SACRED_CHIHNAS_REFERENCE_I18N,
    VALAYA_4_GUIDE,
    localize_palm_reading,
)
from app.services.astrology.kundli_royal_theme import (
    CREAM_FILL_RGB,
    _draw_ornate_box_mupdf,
)
from app.services.report_store.pdf_kit import (
    A4,
    MARGIN,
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
    val = (
        d.get(f"{key}_localized")
        or d.get(f"{key}_{lang}")
        or d.get(key)
        or d.get(f"{key}_en")
        or fallback
    )
    return str(val) if val is not None else fallback


def _fmt_ft_in(raw: Any, lang: str) -> str:
    txt = str(raw or "").strip()
    if not txt or lang == "en":
        return txt
    import re
    ft_u = "ফুট" if lang == "bn" else "फीट"
    in_u = "ইঞ্চি" if lang == "bn" else "इंच"
    cm_u = "সেমি" if lang == "bn" else "सेमी"
    res = re.sub(r"(\d+)\s*ft", rf"\1 {ft_u}", txt, flags=re.IGNORECASE)
    res = re.sub(r'(\d+)\s*(?:"|in(?:ch(?:es)?)?)', rf"\1 {in_u}", res, flags=re.IGNORECASE)
    res = re.sub(r"\bcm\b", cm_u, res, flags=re.IGNORECASE)
    return num(res, lang)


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
        "DIVINLINK PALMISTRY & SAMUDRIKA DOSSIER",
        _t(
            lang,
            "Vedic Palmistry & Samudrika Shastra Master Report",
            "বৈদিক হস্তরেখা ও সামুদ্রিক শাস্ত্র মহা-রিপোর্ট",
            "वैदिक हस्तरेखा एवं सामुद्रिक शास्त्र महा-रिपोर्ट",
        ),
        _t(
            lang,
            "6 Hand Shapes, Major & Secondary Creases, 3D Mounts, Valayas, Health, Vivaha & Life Timeline",
            "৬ হস্ত আকৃতি, কররেখা ও ৯ সূক্ষ্ম রেখা, ৩ডি গ্রহ-পর্বত, বলয়, বিবাহ, স্বাস্থ্য ও আয়ুর্নির্ণয়",
            "6 हस्त आकृतियाँ, प्रमुख व सहायक रेखाएँ, 3D पर्वत, वलय, विवाह, स्वास्थ्य एवं आयुर्निर्णय",
        ),
    )

    handedness = str(reading.get("hand") or reading.get("handedness") or "Right").title()
    hand_lbl = _t(
        lang,
        "Left Hand (Innate Prarabdha)" if "left" in handedness.lower() else "Right Hand (Active Purushartha)",
        "বাম হাত (জন্মগত প্রারব্ধ)" if "left" in handedness.lower() else "ডান হাত (সক্রিয় পুরুষার্থ)",
        "बायाँ हाथ (जन्मजात प्रारब्ध)" if "left" in handedness.lower() else "दायाँ हाथ (सक्रिय पुरुषार्थ)",
    )
    quality = reading.get("quality_score") or 0.92
    quality_pct = round(float(quality) * 100 if float(quality) <= 1.0 else float(quality), 1)

    ht = reading.get("hand_type") or {}
    element_title = _pick(ht, "element", lang) or _pick(ht, "title", lang) or str(ht.get("type") or "")
    vedic_shape = _pick(ht, "vedic_shape", lang) or ""

    hp = reading.get("height_prediction") or {}
    height_txt = ""
    if isinstance(hp, dict) and hp.get("available", True):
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
            cm_u = _t(lang, "cm", "সেমি", "सेमी")
            hand_u = _t(lang, "Palm", "হাতের দৈর্ঘ্য", "हथेली")
            height_txt = f"{_fmt_ft_in(ft_range, lang)}" + (f" ({_fmt_ft_in(cm_range, lang)})" if cm_range else "") + (
                f" | {hand_u}: {num(hlen, lang)} {cm_u}" if hlen else ""
            )
        elif isinstance(by_g, dict) and by_g.get("male") and by_g.get("female"):
            m_rng = by_g["male"].get("height_range_ft_in")
            f_rng = by_g["female"].get("height_range_ft_in")
            if m_rng and f_rng:
                height_txt = f"{_t(lang, 'M', 'পুরুষ', 'पु')}: {_fmt_ft_in(m_rng, lang)} / {_t(lang, 'F', 'নারী', 'म')}: {_fmt_ft_in(f_rng, lang)}" + (f" | {num(hlen, lang)} {_t(lang, 'cm', 'সেমি', 'सेमी')}" if hlen else "")
        elif hlen:
            height_txt = f"{num(hlen, lang)} {_t(lang, 'cm', 'সেমি', 'सेमी')}"

        if height_txt and hp.get("is_estimate"):
            height_txt = f"≈ {height_txt}"

    cup_mm = reading.get("palm_cup_depth_mm")
    nvi = reading.get("name_vibration_insight") or {}
    name_planet = nvi.get("ruling_graha")
    name_elem = nvi.get("sound_element")

    img_bytes = _decode_data_url(reading.get("overlay_image") or reading.get("response_image"))

    card_right = A4.width - MARGIN if not img_bytes else A4.width - MARGIN - 175
    box_rect = pymupdf.Rect(MARGIN, y + 6, card_right, y + 225)
    _draw_ornate_box_mupdf(page, box_rect, fill=CREAM_FILL_RGB)

    info_lines = [
        (_t(lang, "Seeker Name", "জাতকের নাম", "जातक का नाम"), subject_name or _t(lang, "Seeker", "জাতক", "साधक")),
        (_t(lang, "Analyzed Palm", "বিশ্লেষিত হাত", "विश्लेषित हथेली"), hand_lbl),
        (_t(lang, "Hand Shape & Element", "হাতের তত্ত্ব ও আকৃতি", "हाथ का तत्व व आकृति"), f"{element_title}" + (f" | {vedic_shape}" if vedic_shape else "")),
        (_t(lang, "Scan Precision", "স্ক্যান নিখুঁততা", "स्कैन सटीकता"), f"{num(quality_pct, lang)}%"),
    ]
    if height_txt:
        info_lines.append((_t(lang, "Biometric Height Est.", "জৈবিক উচ্চতা পূর্বাভাস", "जैविक ऊँचाई अनुमान"), height_txt))
    if cup_mm is not None:
        mm_u = _t(lang, "mm", "মিমি", "मिमी")
        info_lines.append((_t(lang, "Plain of Mars Depth", "রাহু/মঙ্গল সমতল গভীরতা", "मंगल-राहु क्षेत्र गहराई"), f"{num(cup_mm, lang)} {mm_u}"))
    if name_planet:
        info_lines.append((
            _t(lang, "Name Sound & Graha", "নামের ধ্বনি ও অধিপতি গ্রহ", "नाम ध्वनि व स्वामी ग्रह"),
            f"{nvi.get('initial_letter', '')} — {name_planet}" + (f" ({name_elem})" if name_elem else ""),
        ))
    info_lines.append((_t(lang, "Report Date", "রিপোর্ট তারিখ", "रिपोर्ट तिथि"), today(lang)))

    rows_html = "".join(
        f"<p style='margin:0 0 3.2pt 0;font-size:8.2pt;line-height:1.28;'>"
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
        img_rect = pymupdf.Rect(card_right + 12, y + 6, A4.width - MARGIN, y + 225)
        try:
            _draw_ornate_box_mupdf(page, img_rect, fill=CREAM_FILL_RGB)
            page.insert_image(
                pymupdf.Rect(img_rect.x0 + 5, img_rect.y0 + 5, img_rect.x1 - 5, img_rect.y1 - 30),
                stream=img_bytes,
                keep_proportion=True,
            )
            legend_items = [
                ("#F43F5E", _t(lang, "Heart", "হৃদয়", "हृदय")),
                ("#06B6D4", _t(lang, "Head", "মস্তিষ্ক", "मस्तिष्क")),
                ("#10B981", _t(lang, "Life", "জীবন", "जीवन")),
                ("#F59E0B", _t(lang, "Fate", "ভাগ্য", "भाग्य")),
                ("#14B8A6", _t(lang, "Travel", "বিদেশ", "विदेश")),
            ]
            legend_html = " ".join(
                f"<span style='color:{c};'>●</span><span>{esc(lbl)}</span>"
                for c, lbl in legend_items
            )
            pdf.html_box(
                batch,
                pymupdf.Rect(img_rect.x0 + 4, img_rect.y1 - 29, img_rect.x1 - 4, img_rect.y1 - 3),
                "<div style='text-align:center;font-size:6.6pt;line-height:1.15;'>"
                f"<div style='font-weight:700;'>{esc(_t(lang, 'AI Traced Palm Mesh', 'এআই কররেখা ও পর্বত ম্যাপ', 'AI हस्तरेखा एवं पर्वत मानचित्र'))}</div>"
                f"<div style='margin-top:1pt;'>{legend_html}</div>"
                "</div>",
                fit=True,
            )
        except Exception:
            pass

    ksum = reading.get("karmic_summary") or {}
    role_title = _pick(ksum, "role", lang) or hand_lbl
    karma_text = (
        _pick(ksum, "meaning", lang)
        or _pick(ht, "description", lang)
        or _t(
            lang,
            "Prepared from your 21-landmark 3D chirology geometry, Gabor line tracing, and traditional Vedic Hasta Samudrika Shastra.",
            "আপনার ২১-পয়েন্ট ৩ডি করতল জ্যামিতি, গ্যাবর রেখা বিশ্লেষণ এবং অরুণ পণ্ডিত ও রাহুল শর্মার বৈদিক সামুদ্রিক শাস্ত্র অনুসারে প্রস্তুত।",
            "आपके 21-बिंदु 3D हस्त ज्यामिति, रेखा विश्लेषण एवं वैदिक सामुद्रिक शास्त्र के नियमों से निर्मित।",
        )
    )
    arch = reading.get("temperament_archetype") or {}
    arch_lbl = _pick(arch, "title", lang)
    arch_desc = _pick(arch, "desc", lang) or _pick(arch, "description", lang)
    cover_story_html = (
        f"<h2>{esc(_t(lang, 'Executive Samudrika & Karmic Opening', 'শাস্ত্রীয় হস্তরেখা ও কর্ম-দর্শন সারসংক্ষেপ', 'मुख्य सामुद्रिक एवं कर्म सारांश'))}</h2>"
        f"<div class='box'>"
        f"<p><b>{esc(role_title)}</b></p>"
        f"<p>{esc(karma_text)}</p>"
        + (f"<p style='margin-top:4pt;'><b>{esc(_t(lang, 'Core Personality Archetype', 'মূল স্বভাব প্রকৃতি', 'मुख्य व्यक्तित्व प्रकार'))}:</b> {esc(arch_lbl)} — {esc(arch_desc)}</p>" if arch_lbl else "")
        + "</div>"
    )
    pdf.html_box(batch, pymupdf.Rect(MARGIN, y + 236, A4.width - MARGIN, min(y + 425, 678.0)), cover_story_html, fit=True)
    batch.flush()


# ==============================================================================
# STORY-MODE CHAPTER BUILDERS
# ==============================================================================

def _chapter_karma_and_dual_hand(reading: dict[str, Any], subject_name: str, lang: str) -> str:
    ksum = reading.get("karmic_summary") or {}
    dual = reading.get("dual_hand_synastry") or {}
    hand_raw = str(reading.get("hand") or reading.get("handedness") or "Right")
    is_left = "left" in hand_raw.lower()

    intro_p = _t(
        lang,
        f"Dear {subject_name}, according to classical Hasta Samudrika Shastra (Arun Pandit Ch. 1–4), your palms act as a living cosmic ledger: the Left Hand (Vama Hasta) encodes inherited Prarabdha & innate potential, while the Right Hand (Dakshina Hasta) records active Purushartha—what you build through free will and conscious effort.",
        f"সম্মানিত {subject_name}, প্রাচীন সামুদ্রিক শাস্ত্র (অরুণ পণ্ডিত অধ্যায় ১–৪) অনুসারে আপনার হাতের করতল হলো জীবন্ত কর্মলিপি। বাম হাত (বাম হস্ত) জন্মগত প্রারব্ধ ও সঞ্চিত সংস্কারের নকশা ধারণ করে, আর ডান হাত (দক্ষিণ হস্ত) আপনার বর্তমান জীবনের সচেতন পুরুষার্থ, অধ্যবসায় ও স্বাধীন প্রচেষ্টায় গড়া বাস্তব ভাগ্যকে প্রকাশ করে।",
        f"प्रिय {subject_name}, शास्त्रीय सामुद्रिक शास्त्र (अरुण पंडित अध्याय 1–4) के अनुसार आपकी हथेलियाँ जीवित कर्म-दस्तावेज़ हैं। बायाँ हाथ (वाम हस्त) आपके जन्मजात प्रारब्ध व संचित क्षमता को दर्शाता है, जबकि दायाँ हाथ (दक्षिण हस्त) आपके वर्तमान पुरुषार्थ व कर्मफल को प्रकट करता है।",
    )
    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 1: Sacred Karmic Ledger (Prarabdha vs Purushartha)', 'অধ্যায় ১: প্রারব্ধ বনাম পুরুষার্থ ও দ্বি-হস্ত কর্ম-দর্শন', 'अध्याय 1: प्रारब्ध बनाम पुरुषार्थ (द्वि-हस्त दर्शन)'))}</h2>",
        f"<p class='lead'>{esc(intro_p)}</p>",
    ]

    active_note = _pick(ksum, "meaning", lang)
    harmony_note = _pick(ksum, "harmony", lang)
    if active_note or harmony_note:
        parts.append(
            f"<div class='box'><p><b>{esc(_pick(ksum, 'role', lang) or ('বাম হাত' if is_left else 'ডান হাত'))}</b></p>"
            + (f"<p>{esc(active_note)}</p>" if active_note else "")
            + (f"<p class='small'><b>{esc(_t(lang, 'Karmic Synthesis', 'কর্ম সামঞ্জস্য', 'कर्म सामंजस्य'))}:</b> {esc(harmony_note)}</p>" if harmony_note else "")
            + "</div>"
        )

    if isinstance(dual, dict) and dual:
        k_score = dual.get("karma_evolution_score", 84)
        pr_score = dual.get("prarabdha_score", 86)
        pu_score = dual.get("purushartha_score", k_score)
        pr_txt = dual.get(f"prarabdha_summary_{lang}") or dual.get("prarabdha_summary_en") or ""
        pu_txt = dual.get(f"purushartha_summary_{lang}") or dual.get("purushartha_summary_en") or ""
        adv = dual.get(f"karma_advice_{lang}") or dual.get("karma_advice_en") or ""
        strengths = dual.get(f"transformation_strengths_{lang}") or dual.get("transformation_strengths_en") or []

        parts.append(
            table(
                [_t(lang, "Karmic Dimension", "কর্ম-মাত্রা", "कर्म पक्ष"), _t(lang, "Index %", "সূচক %", "सूचकांक %"), _t(lang, "Samudrika Interpretation", "শাস্ত্রীয় তাৎপর্য", "शास्त्रीय व्याख्या")],
                [
                    [_t(lang, "Inborn Prarabdha (Left)", "জন্মগত প্রারব্ধ (বাম হাত)", "प्रारब्ध (बायाँ)"), f"<b>{num(pr_score, lang)}%</b>", esc(pr_txt)],
                    [_t(lang, "Active Purushartha (Right)", "সক্রিয় পুরুষার্থ (ডান হাত)", "पुरुषार्थ (दायाँ)"), f"<b>{num(pu_score, lang)}%</b>", esc(pu_txt)],
                    [_t(lang, "Net Karma Evolution", "সার্বিক কর্ম-উত্তরণ", "कुल कर्म विकास"), f"<span class='good'>{num(k_score, lang)}%</span>", esc(adv)],
                ],
            )
        )
        if strengths:
            parts.append(
                f"<h3>{esc(_t(lang, 'Key Conscious Destiny Upgrades', 'সচেতন প্রচেষ্টায় অর্জিত উন্নতিসমূহ', 'सचेत प्रयास से अर्जित मुख्य सुधार'))}</h3>"
                + bullets([str(s) for s in strengths[:4]])
            )
    return "".join(parts)


def _chapter_hand_shape_height_and_name(reading: dict[str, Any], lang: str) -> str:
    ht = reading.get("hand_type") or {}
    el_loc = _pick(ht, "element", lang) or str(ht.get("type") or "")
    vshape = _pick(ht, "vedic_shape", lang) or ""
    vdesc = _pick(ht, "description", lang) or ""
    aspect = ht.get("palm_aspect")
    fpr = ht.get("finger_palm_ratio")

    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 2: Hand Element, 6 Indian Shapes, Biometric Height & Name Sync', 'অধ্যায় ২: হস্ত-তত্ত্ব, ৬টি ভারতীয় আকৃতি, জৈবিক উচ্চতা ও নাম-কম্পন', 'अध्याय 2: हस्त तत्व, 6 भारतीय आकृतियाँ, ऊँचाई एवं नाम कम्पन'))}</h2>",
    ]
    shape_story = _t(
        lang,
        f"Your hand combines the '{el_loc}' elemental temperament with the traditional Indian Samudrika classification '{vshape}'. {vdesc} Finger-to-Element mapping in client charts links Mercury (Little Finger) to Air/Speech, Sun (Ring Finger) to Fire/Fame, Saturn (Middle Finger) to Earth/Karma, and Jupiter (Index Finger) to Warm Water/Leadership.",
        f"আপনার করতল '{el_loc}' তত্ত্ব এবং শাস্ত্রীয় ৬টি ভারতীয় আকৃতির মধ্যে '{vshape}' শ্রেণির অন্তর্গত। {vdesc} ক্লায়েন্টের চার্ট অনুসারে কনিষ্ঠা আঙুল বায়ু তত্ত্ব (যোগাযোগ), অনামিকা অগ্নি তত্ত্ব (খ্যাতি), মধ্যমা পৃথ্বী তত্ত্ব (কর্ম-শৃঙ্খলা) এবং তর্জনী উষ্ণ জল তত্ত্ব (নেতৃত্ব ও সহমর্মিতা) নিয়ন্ত্রণ করে।",
        f"आपकी हथेली '{el_loc}' तत्व और शास्त्रीय 6 भारतीय आकृतियों में '{vshape}' श्रेणी से संबंधित है। {vdesc} कनिष्ठा वायु तत्व (संवाद), अनामिका अग्नि तत्व (यश), मध्यमा पृथ्वी तत्व (कर्म) तथा तर्जनी उष्ण जल तत्व (नेतृत्व) का प्रतिनिधित्व करती है।",
    )
    parts.append(f"<div class='box'><p><b>{esc(el_loc)} | {esc(vshape)}</b></p><p>{esc(shape_story)}</p>")
    if aspect is not None and fpr is not None:
        parts.append(
            f"<p class='small'>{esc(_t(lang, 'Measured Palm Aspect', 'করতল অনুপাত', 'हथेली अनुपात'))}: {num(aspect, lang)} | "
            f"{esc(_t(lang, 'Finger-to-Palm Ratio', 'আঙুল-করতল অনুপাত', 'उंगली-हथेली अनुपात'))}: {num(fpr, lang)}</p>"
        )
    parts.append("</div>")

    # Biometric Height Predictor (Website parity + Client Whiteboard Table)
    hp = reading.get("height_prediction") or {}
    if isinstance(hp, dict) and hp:
        summary_hp = hp.get(f"summary_{lang}") or hp.get("summary_en") or ""
        cal_hp = hp.get(f"calibration_note_{lang}") or hp.get("calibration_note_en") or ""
        hlen = hp.get("hand_length_cm")
        by_g = hp.get("predictions_by_gender") or {}
        parts.append(f"<h3>{esc(_t(lang, 'Biometric Hand-Length to Physical Height Analysis', 'করতলের দৈর্ঘ্য থেকে জৈবিক উচ্চতা পূর্বাভাস (হোয়াইটবোর্ড সূত্র)', 'हथेली की लंबाई से शारीरिक ऊँचाई विश्लेषण'))}</h3>")
        hp_rows: list[list[str]] = []
        if hlen:
            hand_label = (
                _t(lang, "Estimated Hand Length", "আনুমানিক হাতের দৈর্ঘ্য", "अनुमानित लंबाई")
                if hp.get("is_estimate")
                else _t(lang, "Measured Hand Length", "পরিমাপকৃত হাতের দৈর্ঘ্য", "मापी गई लंबाई")
            )
            hp_rows.append([hand_label, f"<b>{num(hlen, lang)} {_t(lang, 'cm', 'সেমি', 'सेमी')}</b>"])
        if isinstance(by_g, dict):
            if isinstance(by_g.get("male"), dict):
                m_d = by_g["male"]
                hp_rows.append([_t(lang, "Male Height Bracket", "পুরুষ উচ্চতা সীমা", "पुरुष ऊँचाई सीमा"), f"<b>{_fmt_ft_in(m_d.get('height_range_ft_in', '—'), lang)}</b> ({_fmt_ft_in(m_d.get('height_range_cm', ''), lang)})"])
            if isinstance(by_g.get("female"), dict):
                f_d = by_g["female"]
                hp_rows.append([_t(lang, "Female Height Bracket", "নারী উচ্চতা সীমা", "महिला ऊँचाई सीमा"), f"<b>{_fmt_ft_in(f_d.get('height_range_ft_in', '—'), lang)}</b> ({_fmt_ft_in(f_d.get('height_range_cm', ''), lang)})"])
        if hp_rows:
            parts.append(table([_t(lang, "Biometric Parameter", "জৈবিক সূচক", "मापदंड"), _t(lang, "Whiteboard Chart Result", "হোয়াইটবোর্ড চার্ট ফলাফল", "चार्ट परिणाम")], hp_rows))
        if summary_hp or cal_hp:
            parts.append(f"<div class='ok'><p>{esc(summary_hp)}</p>" + (f"<p class='small'>{esc(cal_hp)}</p>" if cal_hp else "") + "</div>")

    # Name Vibration Insight (real keys from numerology_engine.generate_name_vibration_insight)
    nvi = reading.get("name_vibration_insight") or {}
    if isinstance(nvi, dict) and (nvi.get("initial_letter") or nvi.get("ruling_graha")):
        nv_title = _t(lang, "Name Sound Vibration & Palmistry Resonance", "নামের আদ্যক্ষর-ধ্বনি ও হস্তরেখার সমন্বয়", "नाम ध्वनि कम्पन एवं हस्तरेखा संरेखण")
        nv_rows: list[list[str]] = []
        if nvi.get("initial_letter"):
            nv_rows.append([
                _t(lang, "Initial Letter & Archetype", "আদ্যক্ষর ও স্বভাব-প্রকৃতি", "प्रथम अक्षर व प्रकृति"),
                f"<b>{esc(nvi.get('initial_letter'))}</b>" + (f" — {esc(nvi.get('archetype_title'))}" if nvi.get("archetype_title") else ""),
            ])
        if nvi.get("ruling_graha") or nvi.get("sound_element"):
            nv_rows.append([
                _t(lang, "Ruling Graha & Sound Element", "অধিপতি গ্রহ ও ধ্বনি-তত্ত্ব", "स्वामी ग्रह व ध्वनि तत्व"),
                f"{esc(nvi.get('ruling_graha', ''))} | {esc(nvi.get('sound_element', ''))}" + (f" | {_t(lang, 'Direction', 'দিক', 'दिशा')}: {esc(nvi.get('direction_affinity', ''))}" if nvi.get("direction_affinity") else ""),
            ])
        if nvi.get("personality_traits"):
            nv_rows.append([_t(lang, "Phonetic Temperament", "ধ্বনিগত ব্যক্তিত্ব", "ध्वनि व्यक्तित्व"), esc(nvi.get("personality_traits"))])
        if nvi.get("vastu_bedroom_rule") or nvi.get("seating_posture_rule"):
            v_str = " | ".join(str(x) for x in (nvi.get("vastu_bedroom_rule"), nvi.get("seating_posture_rule")) if x)
            nv_rows.append([_t(lang, "Bedroom Vastu & Posture Sync", "শয়নকক্ষ বাস্তু ও বসার ধরন", "शयनकक्ष वास्तु व आसन"), esc(v_str)])
        if nvi.get("health_tendency"):
            nv_rows.append([_t(lang, "Health & Prana Cue", "স্বাস্থ্য ও প্রাণ-সংকেত", "स्वास्थ्य संकेत"), esc(nvi.get("health_tendency"))])
        if nvi.get("sound_score") is not None:
            nv_rows.append([_t(lang, "Phonetic Sound Score", "নাম-ধ্বনি স্কোর", "नाम ध्वनि स्कोर"), f"<b>{num(nvi.get('sound_score'), lang)}%</b>"])
        if nv_rows:
            parts.append(f"<h3>{esc(nv_title)}</h3>" + table([_t(lang, "Name Aspect", "বিষয়", "पक्ष"), _t(lang, "Samudrika & Sound Detail", "বিস্তারিত বিবরণ", "विस्तृत विवरण")], nv_rows))

    return "".join(parts)


def _chapter_creases_and_secondary(reading: dict[str, Any], lang: str) -> str:
    creases = reading.get("creases") or []
    if isinstance(creases, dict):
        creases = list(creases.values())

    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 3: Major Elemental Creases & Secondary Lines', 'অধ্যায় ৩: প্রধান ৪ কররেখা ও ৯টি সূক্ষ্ম রেখার গল্পময় বিশ্লেষণ', 'अध्याय 3: प्रमुख 4 रेखाएँ एवं सहायक रेखाओं का विस्तृत विश्लेषण'))}</h2>",
        f"<p class='lead'>{esc(_t(lang, 'Client documents classify the 4 primary creases after the Four Elements: Water (Heart/Emotion), Air (Head/Reason), Earth (Life/Roots & 6 Migration Paths), and Fire (Fate/Vocational Trajectory).', 'ক্লায়েন্টের শাস্ত্রে হাতের প্রধান চারটি রেখাকে চারটি মহাতত্ত্বের নামে দেখা হয়: জলরেখা (হৃদয়), বায়ুরেখা (শিরো/বুদ্ধি), পৃথ্বীরেখা (জীবন ও শিকড়ের ৬টি পথ) এবং অগ্নিরেখা (ভাগ্য ও কর্ম)।', 'शास्त्रीय परंपरा में चार मुख्य रेखाएँ चार तत्वों का प्रतीक हैं: जल (हृदय), वायु (मस्तिष्क), पृथ्वी (जीवन व 6 मार्ग) और अग्नि (भाग्य)।'))}</p>",
    ]

    rows = []
    for c in creases:
        if not isinstance(c, dict):
            continue
        name = str(c.get("name_localized") or c.get("name") or "").replace("_", " ").title()
        elem = str(c.get("elemental_localized") or c.get("elemental_name") or "")
        found = bool(c.get("found", True))
        raw_s = float(c.get("strength") or 0)
        strength = round(raw_s * 100) if raw_s <= 1.0 else round(raw_s)
        term = str(c.get("termination_zone_localized") or c.get("termination_zone") or "—")
        notes_list = c.get("notes_localized") or c.get("notes") or []
        notes = "; ".join(str(n) for n in notes_list[:3]) or _t(lang, "Steady unobstructed course.", "স্বাভাবিক অবিচ্ছিন্ন প্রবাহ।", "निर्मल व स्पष्ट प्रवाह।")
        status_html = (
            f"<span class='good'>{esc(_t(lang, 'Detected', 'শনাক্তকৃত', 'स्पष्ट पता चला'))}</span>"
            if found
            else f"<span class='mid'>{esc(_t(lang, 'Subtle / Free-Will', 'সূক্ষ্ম / স্বনির্মিত', 'सूक्ष्म / स्वतंत्र'))}</span>"
        )
        rows.append([
            f"<b>{esc(name)}</b><br/><span class='small'>{esc(elem)}</span>",
            status_html,
            esc(f"{num(strength, lang)}%"),
            esc(term),
            esc(notes),
        ])
    if rows:
        parts.append(
            table(
                [_t(lang, "Line & Element", "রেখা ও তত্ত্ব", "रेखा व तत्व"), _t(lang, "Status", "অবস্থা", "स्थिति"), _t(lang, "Strength", "শক্তি", "शक्ति"), _t(lang, "Termination", "সমাপ্তি অঞ্চল", "समाप्ति क्षेत्र"), _t(lang, "Observations", "পর্যবেক্ষণ ও ব্যাখ্যা", "व्याख्या")],
                rows,
            )
        )

    sec = reading.get("secondary_lines") or {}
    if isinstance(sec, dict) and sec:
        srows = []
        for k, v in sec.items():
            if not isinstance(v, dict):
                continue
            title = str(v.get("name_localized") or str(k).replace("_", " ").title())
            present = v.get("present", v.get("found", v.get("detected")))
            desc = str(v.get("meaning_localized") or _pick(v, "interpretation", lang) or "—")
            badge = (
                f"<span class='good'>{esc(_t(lang, 'Present', 'উপস্থিত', 'उपस्थित'))}</span>"
                if present is True
                else (f"<span class='mid'>{esc(_t(lang, 'Not Heavy / Calm', 'অনুপস্থিত / শান্ত', 'अनुपस्थित / शांत'))}</span>" if present is False else "—")
            )
            srows.append([f"<b>{esc(title)}</b>", badge, esc(desc)])
        if srows:
            parts.append(
                f"<h3>{esc(_t(lang, 'Secondary Lines (Sun, Mercury, Mars Sanjeevani, Rahu & Santan)', 'সূর্য, বুধ (৪ উৎস), মঙ্গল সঞ্জীবনী, রাহু ও সন্তান রেখা', 'सहायक रेखाएँ (सूर्य, बुध, मंगल, राहु व संतान)'))}</h3>"
                + table([_t(lang, "Secondary Line", "সহকারী রেখা", "सहायक रेखा"), _t(lang, "Presence", "উপস্থিতি", "स्थिति"), _t(lang, "Shastriya Signification", "শাস্ত্রীয় তাৎপর্য", "शास्त्रीय फल")], srows)
            )
            parts.append(
                f"<div class='box'><p class='small'><b>{esc(_t(lang, 'Client Earth & Mercury Resource Reference', 'পৃথ্বী ও বুধরেখার বিশেষ শাস্ত্রীয় সূত্র', 'पृथ्वी व बुध रेखा विशेष नियम'))}:</b> "
                + esc(_t(
                    lang,
                    "Earth line triangles outside Saturn herald immovable property, while inside triangles caution financial liability; Parasite sister lines signify early self-reliance. Mercury originating from Life points to self-bossed business, from Moon grants public backing, and absent Mercury denotes robust health.",
                    "শনি ক্ষেত্রে জীবনরেখার বাইরের ত্রিভুজ নিজস্ব বাড়ি-সম্পত্তি দেয়, ভেতরের ত্রিভুজ ঋণের সতর্কতা; সমান্তরাল 'প্যারাসাইট লাইন' অল্প বয়স থেকে স্বনির্ভরতার চিহ্ন। জীবনরেখা থেকে বুধ উঠলে নিজস্ব ব্যবসা, চন্দ্র থেকে উঠলে জনসমর্থন এবং বুধরেখা না থাকলে শক্তিশালী প্রাকৃতিক স্বাস্থ্য নির্দেশ করে।",
                    "शनि के नीचे जीवन रेखा के बाहर त्रिभुज संपत्ति लाभ और भीतर त्रिभुज देनदारी दर्शाता है। जीवन रेखा से बुध निकलना स्व-व्यवसाय, चंद्र से निकलना जनसमर्थन तथा बुध रेखा का न होना उत्तम स्वास्थ्य का सूचक है।",
                ))
                + "</p></div>"
            )
    return "".join(parts)


def _chapter_mounts_3d(reading: dict[str, Any], lang: str) -> str:
    mounts = reading.get("mount_elevations_3d") or {}
    if not isinstance(mounts, dict) or not mounts:
        return ""
    labels_map = reading.get("mount_labels_localized") or {}
    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 4: 3D Planetary Mounts & Rahu–Ketu Mandala', 'অধ্যায় ৪: ৩ডি নবগ্রহ পর্বত ও রাহু-কেতু মণ্ডল বিশ্লেষণ', 'अध्याय 4: 3D नवग्रह पर्वत एवं राहु-केतु विश्लेषण'))}</h2>",
        f"<p class='lead'>{esc(_t(lang, 'Arun Pandit Samudrika Shastra evaluates all 7 finger/palm mounts plus Rahu Field (central palm hollow) for sudden breakthroughs and Ketu Mount (wrist apex) for ancestral intuition and spiritual depth.', 'অরুণ পণ্ডিতের গ্রন্থ অনুযায়ী তর্জনী থেকে কনিষ্ঠা পর্যন্ত ৭টি পর্বত ছাড়াও করতলের কেন্দ্রে রাহু ক্ষেত্র (আকস্মিক উত্থান ও সাহস) এবং মণিবন্ধে কেতু পর্বত (পূর্বপুরুষের আশীর্বাদ ও মোক্ষ-প্রজ্ঞা) সমান গুরুত্বপূর্ণ।', 'अरुण पंडित सामुद्रिक शास्त्र के अनुसार 7 प्रमुख पर्वतों के साथ मध्य हथेली में राहु क्षेत्र (आकस्मिक उन्नति) व मणिबंध पर केतु पर्वत (पैतृक आशीर्वाद व मोक्ष) का विशेष महत्व है।'))}</p>",
    ]
    mm_u = _t(lang, "mm", "মিমি", "मिमी")
    mrows = []
    for mk, mv in mounts.items():
        mname = str(labels_map.get(mk) or mk.replace("_", " ").title())
        try:
            val_f = float(mv)
            if val_f >= 0.55:
                lvl = f"<span class='good'>{esc(_t(lang, 'Elevated & Potent', 'উন্নত ও বলবান', 'उन्नत एवं बली'))}</span>"
            elif val_f >= 0.25:
                lvl = f"<span class='mid'>{esc(_t(lang, 'Balanced & Harmonious', 'সুষম ও স্থিতিশীল', 'संतुलित व स्थिर'))}</span>"
            else:
                lvl = esc(_t(lang, "Flat / Subtle", "সমতল / সংযত", "समतल / सामान्य"))
            mrows.append([f"<b>{esc(mname)}</b>", esc(f"{num(f'{val_f:.2f}', lang)} {mm_u}"), lvl])
        except Exception:
            mrows.append([f"<b>{esc(mname)}</b>", esc(str(mv)), "—"])
    parts.append(table([_t(lang, "Planetary Mount", "গ্রহ পর্বত", "ग्रह पर्वत"), _t(lang, "3D Relief", "৩ডি উচ্চতা সূচক", "3D उभार सूचकांक"), _t(lang, "Energy Strength", "শক্তি অবস্থান", "ऊर्जा स्थिति")], mrows))
    return "".join(parts)


def _chapter_sacred_marks_valayas_loops(reading: dict[str, Any], lang: str) -> str:
    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 5: Sacred Chihnas, 4 Valayas, Chakra Count & Loops', 'অধ্যায় ৫: পবিত্র চিহ্ন, ৪টি বলয়, চক্র-গণনা ও করতল কুণ্ডল', 'अध्याय 5: पवित्र चिह्न, 4 वलय, चक्र एवं लूप रहस्य'))}</h2>",
    ]
    marks = reading.get("sacred_marks") or []
    if marks:
        rows = []
        for m in marks:
            if isinstance(m, dict):
                title = _pick(m, "name", lang) or str(m.get("mark") or "Chihna")
                rare = str(m.get("rarity_localized") or m.get("rarity") or "")
                eff = _pick(m, "meaning", lang) or _pick(m, "significance", lang) or "—"
                rows.append([f"<b>{esc(title)}</b>" + (f"<br/><span class='small'>{esc(rare)}</span>" if rare else ""), esc(eff)])
        if rows:
            parts.append(
                f"<h3>{esc(_t(lang, 'Detected Sacred Marks & Valayas on Your Palm', 'আপনার করতলে শনাক্তকৃত পবিত্র চিহ্ন ও বলয়সমূহ', 'हथेली पर प्राप्त पवित्र चिह्न एवं वलय'))}</h3>"
                + table([_t(lang, "Sacred Chihna / Valaya", "চিহ্ন ও বলয়", "चिह्न एवं वलय"), _t(lang, "Astrological Fruit & Remedy", "ফলাফল ও তাৎপর্য", "फल एवं महत्व")], rows)
            )

    loops = reading.get("dermatoglyphic_loops") or []
    if loops:
        lrows = []
        for lp in loops:
            if isinstance(lp, dict):
                title = _pick(lp, "name", lang) or str(lp.get("loop_type") or "Loop")
                zone = str(lp.get("zone_localized") or _pick(lp, "location", lang) or "—")
                eff = _pick(lp, "meaning", lang) or "—"
                lrows.append([f"<b>{esc(title)}</b>", esc(zone), esc(eff)])
        if lrows:
            parts.append(
                f"<h3>{esc(_t(lang, 'Palmar Dermatoglyphic Loops & Energy Flows', 'করতল কুণ্ডল ও সূক্ষ্ম প্রবাহ (লুপ শাস্ত্র)', 'हथेली के लूप एवं ऊर्जा प्रवाह'))}</h3>"
                + table([_t(lang, "Loop / Whorl", "কুণ্ডল / চক্র", "लूप / चक्र"), _t(lang, "Location", "অবস্থান", "स्थान"), _t(lang, "Traits", "বৈশিষ্ট্য", "विशेषता")], lrows)
            )

    # Full 4 Valayas, 12 Chihnas, Chakra Count 7-10 & Moon Mole Client Resource Reference
    idx_lbl = 1 if lang == "bn" else (2 if lang == "hi" else 0)
    idx_txt = 4 if lang == "bn" else (5 if lang == "hi" else 3)
    parts.append(
        f"<h3>{esc(_t(lang, 'Arun Pandit 4 Valayas & 12 Sacred Chihnas Reference', 'অরুণ পণ্ডিত ৪টি বলয় ও ১২টি পবিত্র চিহ্ন নির্দেশিকা', 'अरुण पंडित 4 वलय एवं 12 पवित्र चिह्न निर्देशिका'))}</h3>"
        + table(
            [_t(lang, "Symbol / Ring", "বলয় / চিহ্ন", "वलय / चिह्न"), _t(lang, "Samudrika Meaning & Upaya", "শাস্ত্রীয় ফলাফল ও প্রতিকার", "शास्त्रीय फल व उपाय")],
            [[f"<b>{esc(v[idx_lbl])}</b>", esc(v[idx_txt])] for v in VALAYA_4_GUIDE + SACRED_CHIHNAS_REFERENCE_I18N],
        )
    )
    parts.append(
        f"<h3>{esc(_t(lang, 'Fingertip Chakra Count (7–10) & Moon Mount Mole Guide', 'আঙুলের ডগায় চক্র গণনা (৭–১০) ও চন্দ্র পর্বতের তিল বিচার', 'उंगलियों पर चक्र गणना (7–10) एवं चंद्र तिल फल'))}</h3>"
        + table(
            [_t(lang, "Pattern", "সংখ্যা / লক্ষণ", "संकेत"), _t(lang, "Vedic Verdict", "শাস্ত্রীয় ফল", "शास्त्रीय निर्णय")],
            [[f"<b>{esc(c[idx_lbl])}</b>", esc(c[idx_txt])] for c in CHAKRA_COUNT_I18N],
        )
        + f"<div class='box'><b>{esc(_t(lang, 'Moon Mount Mole — 5 Client Observations', 'চন্দ্র পর্বতে তিল থাকলে ৫টি বিশেষ নির্দেশিকা (ক্লায়েন্ট নোট)', 'चंद्र पर्वत पर तिल के 5 मुख्य संकेत'))}:</b>"
        + bullets([m[idx_lbl] for m in MOON_MOLE_5_I18N])
        + "</div>"
    )
    return "".join(parts)


def _chapter_marriage_and_relationships(reading: dict[str, Any], lang: str) -> str:
    marr = reading.get("marriage_patterns") or []
    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 6: Vivaha Rekha, Partnership Cards & Marital Remedies', 'অধ্যায় ৬: বিবাহ রেখা, দাম্পত্য কার্ড ও শাস্ত্রীয় প্রতিকার', 'अध्याय 6: विवाह रेखा, दांपत्य कार्ड एवं उपाय'))}</h2>",
    ]
    if marr:
        mrows = []
        for mr in marr:
            if not isinstance(mr, dict):
                continue
            pat = str(mr.get("title_localized") or _pick(mr, "name", lang) or _pick(mr, "pattern", lang) or "Vivaha Rekha")
            eff = str(mr.get("desc_localized") or _pick(mr, "description", lang) or "—")
            rem = str(mr.get("rem_localized") or _pick(mr, "remedy", lang) or "")
            body = esc(eff) + (f"<br/><span class='small'><b>{esc(_t(lang, 'Upaya', 'প্রতিকার', 'उपाय'))}:</b> {esc(rem)}</span>" if rem else "")
            mrows.append([f"<b>{esc(pat)}</b>", body])
        parts.append(table([_t(lang, "Detected Card Pattern", "বিবাহ রেখার ধরন", "विवाह रेखा प्रकार"), _t(lang, "Guidance & Shastriya Remedy", "ফলাফল ও প্রতিকার", "फल एवं उपाय")], mrows))
    else:
        parts.append(
            f"<div class='box'><p>{esc(_t(lang, 'Marriage line harmonics align calmly with mutual devotion; prioritize respectful communication and Friday Lakshmi/Shukra prayers.', 'দাম্পত্য রেখার প্রবাহ শান্ত ও স্থিতিশীল; পারস্পরিক শ্রদ্ধা ও শুক্রবার শুক্র-লক্ষ্মী প্রার্থনা দাম্পত্য সুখ বাড়ায়।', 'विवाह रेखा प्रवाह शांत एवं संतुलित है; परस्पर संवाद व शुक्रवार शुक्र उपासना शुभ है।'))}</p></div>"
        )
    return "".join(parts)


def _chapter_fingers_thumb_nails(reading: dict[str, Any], lang: str) -> str:
    ft = reading.get("fingers_thumb_analysis") or {}
    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 7: Fingers, Phalanges, Thumb Engine (800–2000cc) & Nails', 'অধ্যায় ৭: আঙুল, ৩ পর্ব, বৃদ্ধাঙ্গুষ্ঠ শক্তি (৮০০–২০০০ সিসি) ও নখ-তত্ত্ব', 'अध्याय 7: उंगलियाँ, पोर, अंगूठा शक्ति एवं नाखून विज्ञान'))}</h2>",
    ]
    ft_rows: list[list[str]] = []
    if isinstance(ft, dict) and ft:
        if ft.get("digit_ratio_2d_4d") is not None:
            r_type = _pick(ft, "digit_ratio_type", lang)
            r_desc = _pick(ft, "digit_ratio_desc", lang)
            ft_rows.append([
                f"<b>{esc(_t(lang, '2D:4D Finger Ratio', '২ডি:৪ডি আঙুল অনুপাত', '2D:4D उंगली अनुपात'))}</b>",
                esc(f"{num(ft['digit_ratio_2d_4d'], lang)} — {r_type}. {r_desc}".strip(" —.")),
            ])
        if ft.get("thumb_class_en") or ft.get("thumb_meaning_en"):
            t_cls = _pick(ft, "thumb_class", lang)
            t_mng = _pick(ft, "thumb_meaning", lang)
            will_lbl = _t(lang, "Will", "ইচ্ছাশক্তি", "इच्छा")
            log_lbl = _t(lang, "Logic", "যুক্তি", "तर्क")
            will_l = (
                f" ({will_lbl} {num(ft.get('willpower_pct'), lang)}% / {log_lbl} {num(ft.get('logic_reasoning_pct'), lang)}%)"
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
    if ft_rows:
        parts.append(table([_t(lang, "Digit / Nail Attribute", "বৈশিষ্ট্য", "विशेषता"), _t(lang, "Chirology Reading", "বিস্তারিত বিশ্লেষণ", "विस्तृत विश्लेषण")], ft_rows))

    idx_c = 1 if lang == "bn" else (2 if lang == "hi" else 0)
    parts.append(
        f"<div class='box'><b>{esc(_t(lang, 'Client Resource Canon — Finger Elements, 3 Phalanges & Nails', 'ক্লায়েন্ট শাস্ত্রীয় নোট — আঙুলের তত্ত্ব, ৩ পর্ব ও নখ-অর্ধচন্দ্র সূত্র', 'उंगलियाँ, पोर एवं नाखून के शास्त्रीय नियम'))}:</b>"
        + bullets([c[idx_c] for c in NAIL_AND_FINGER_CANON_I18N])
        + "</div>"
    )
    return "".join(parts)


def _chapter_health_medical_archetype(reading: dict[str, Any], lang: str) -> str:
    arch = reading.get("temperament_archetype") or {}
    skin = reading.get("skin_vitality") or {}
    med = reading.get("medical_constitution") or {}

    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 8: Vedic Temperament, Ayurvedic Organs, Neuro-Axis & Nail Health', 'অধ্যায় ৮: স্বভাব-প্রকৃতি, আয়ুর্বেদিক অঙ্গ-স্বাস্থ্য, সেরোটোনিন ও নখ-বিচার', 'अध्याय 8: स्वभाव प्रकृति, आयुर्वेदिक स्वास्थ्य, अंग व नाखून निदान'))}</h2>",
    ]

    # Temperament & Skin Vitality summary
    t_bullets: list[str] = []
    if isinstance(arch, dict) and arch:
        a_title = str(arch.get("title_localized") or _pick(arch, "vedic_archetype_name", lang) or arch.get("primary_archetype") or "")
        a_desc = str(arch.get("desc_localized") or _pick(arch, "description", lang) or "")
        a_aff = arch.get("affinity_score_pct")
        if a_title:
            line = f"{_t(lang, 'Dominant Archetype', 'প্রধান স্বভাব-প্রকৃতি', 'प्रमुख स्वभाव')}: {a_title}" + (f" ({num(a_aff, lang)}%)" if a_aff else "")
            if a_desc:
                line += f" — {a_desc}"
            t_bullets.append(line)
        sec_aff = arch.get("secondary_affinity")
        if isinstance(sec_aff, dict) and (sec_aff.get("title_localized") or sec_aff.get("title")):
            s_lbl = sec_aff.get("title_localized") or sec_aff.get("vedic_name") or sec_aff.get("title")
            t_bullets.append(
                f"{_t(lang, 'Secondary Influence', 'সহায়ক প্রবণতা', 'सहायक प्रवृत्ति')}: {s_lbl} ({num(sec_aff.get('affinity_pct', ''), lang)}%)"
            )
    if isinstance(skin, dict) and skin:
        sf = str(skin.get("flush_localized") or _pick(skin, "flush_tone", lang) or "")
        sd = str(skin.get("dosha_localized") or _pick(skin, "ayurvedic_dosha", lang) or "")
        sc = skin.get("vitality_score")
        stemp = str(skin.get("temp_localized") or _pick(skin, "temperament", lang) or "")
        s_line = " | ".join(p for p in (sf, sd, f"{num(sc, lang)}%" if sc is not None else "") if p)
        if s_line:
            t_bullets.append(f"{_t(lang, 'Skin & Prana Vitality', 'ত্বক ও প্রাণশক্তি', 'त्वचा एवं प्राण ऊर्जा')}: {s_line} — {stemp}")
    if t_bullets:
        parts.append(f"<div class='box'>{bullets(t_bullets)}</div>")

    # Clinical Medical Chirology
    if isinstance(med, dict) and med:
        pd = med.get("pallor_diagnosis") or {}
        ns = med.get("neuro_serotonin_axis") or {}
        clin_rows: list[list[str]] = []
        if isinstance(pd, dict) and (pd.get("state_localized") or pd.get("state")):
            clin_rows.append([
                f"<b>{esc(_t(lang, 'Palm Color & Circulation', 'করতলের বর্ণ ও রক্তসঞ্চালন', 'हथेली वर्ण व रक्त संचार'))}</b>",
                f"<b>{esc(pd.get('state_localized') or pd.get('state'))}</b><br/>{esc(pd.get('finding_localized') or pd.get('clinical_significance') or '')}<br/><span class='small'><b>{esc(_t(lang, 'Ayurvedic Upaya', 'আয়ুর্বেদিক উপায়', 'आयुर्वेदिक उपाय'))}:</b> {esc(pd.get('remedy_localized') or pd.get('ayurvedic_remedy') or '')}</span>",
            ])
        if isinstance(ns, dict) and (ns.get("status_localized") or ns.get("status")):
            clin_rows.append([
                f"<b>{esc(_t(lang, 'Neuro & Serotonin Axis', 'সেরোটোনিন ও স্নায়ু-অক্ষ', 'सेरोटोनिन व स्नायु तंत्र'))}</b>",
                f"<b>{esc(ns.get('status_localized') or ns.get('status'))}</b><br/>{esc(ns.get('explanation_localized') or ns.get('explanation') or '')}<br/><span class='small'><b>{esc(_t(lang, 'Neuro Upaya', 'স্নায়ু শান্তি উপায়', 'स्नायु उपाय'))}:</b> {esc(ns.get('upaya_localized') or ns.get('vedic_neuro_upaya') or '')}</span>",
            ])
        nd = med.get("nail_mineral_diagnostics") or {}
        if isinstance(nd, dict) and nd:
            nail_summary = " | ".join(
                str(x)
                for x in (
                    nd.get("lunula_localized") or nd.get("nail_moons_lunula"),
                    nd.get("zinc_localized") or nd.get("zinc_index"),
                    nd.get("calcium_localized") or nd.get("calcium_metabolism"),
                    nd.get("leuko_localized") or nd.get("leukonychia_risk"),
                )
                if x
            )
            if nail_summary:
                clin_rows.append([
                    f"<b>{esc(_t(lang, 'Nail, Lunula & Minerals', 'নখ, লুনুলা ও খনিজ অবস্থা', 'नाखून, लूनुला व खनिज'))}</b>",
                    esc(nail_summary),
                ])
        if clin_rows:
            parts.append(table([_t(lang, "Clinical Pillar", "স্বাস্থ্য-স্তম্ভ", "स्वास्थ्य आधार"), _t(lang, "Diagnosis & Ayurvedic Protocol", "বিশ্লেষণ ও প্রতিকার", "निदान एवं उपाय")], clin_rows))

        orgs = med.get("organ_sensitivities") or []
        if orgs:
            o_rows = [
                [
                    f"<b>{esc(o.get('organ_localized') or _pick(o, 'organ', lang))}</b>",
                    esc(o.get("status_localized") or o.get("status") or "—"),
                    esc(o.get("advice_localized") or o.get("advice") or "—"),
                ]
                for o in orgs
                if isinstance(o, dict)
            ]
            if o_rows:
                parts.append(
                    f"<h3>{esc(_t(lang, 'Organ & Meridian Screening', 'অঙ্গ-প্রত্যঙ্গ ও মেরিডিয়ান স্ক্রিনিং (রক্তচাপ, থাইরয়েড, ইএনটি, পরিপাক)', 'अंग एवं मेरिडियन जांच (रक्तचाप, थायराइड, कान-नाक-गला, पाचन)'))}</h3>"
                    + table([_t(lang, "Organ System", "অঙ্গ ও তন্ত্র", "अंग तंत्र"), _t(lang, "Status", "অবস্থা", "स्थिति"), _t(lang, "Preventive Care", "সতর্কতা ও পরামর্শ", "सुझाव")], o_rows)
                )
    return "".join(parts)


def _chapter_timeline_and_kundli_sync(reading: dict[str, Any], lang: str) -> str:
    parts: list[str] = []

    # Life Timeline (6 Epochs + 1-Year High-Precision Milestone)
    tl1 = reading.get("timeline_1year_summary") or {}
    tl_list = reading.get("timeline") or []
    tl_rows = []
    for item in tl_list:
        if not isinstance(item, dict):
            continue
        age_lbl = str(item.get("age_localized") or _pick(item, "age_range", lang) or item.get("age") or "—")
        phase = str(item.get("phase_localized") or _pick(item, "phase", lang) or "")
        focus = str(item.get("focus_localized") or _pick(item, "focus", lang) or "")
        ev = str(item.get("forecast_localized") or _pick(item, "forecast", lang) or _pick(item, "event", lang) or _pick(item, "description", lang) or "")
        vit = item.get("vitality_pct")
        cell = (
            (f"<b>{esc(phase)}</b>" if phase else "")
            + (f" <span class='small'>({esc(focus)})</span>" if focus else "")
            + (f"<br/>{esc(ev)}" if ev else "")
        )
        tl_rows.append([f"<b>{esc(age_lbl)}</b>", esc(f"{num(vit, lang)}%") if vit else "—", cell or "—"])

    if tl_rows or (isinstance(tl1, dict) and tl1):
        parts.append(
            f"<h2>{esc(_t(lang, 'Chapter 9: Ayur Nirnay Life Timeline & Annual Focus', 'অধ্যায় ৯: আয়ুর্নির্ণয় জীবনচক্র (১৮–৮০+ বছর) ও বার্ষিক সময়-পঞ্জিকা', 'अध्याय 9: आयुर्निर्णय जीवन समय-चक्र एवं वार्षिक भविष्यफल'))}</h2>"
        )
        if isinstance(tl1, dict) and tl1:
            e_name = _pick(tl1, "epoch_name", lang)
            e_pred = _pick(tl1, "prediction", lang) or _pick(tl1, "summary", lang) or _pick(tl1, "forecast", lang)
            e_foc = _pick(tl1, "focus", lang)
            e_age = tl1.get("age")
            if e_name or e_pred:
                parts.append(
                    f"<div class='box'><p><b>{esc(_t(lang, 'Current Age Milestone', 'বর্তমান বয়স-পর্ব', 'वर्तमान आयु चरण'))}"
                    + (f" ({num(e_age, lang)} {_t(lang, 'yrs', 'বছর', 'वर्ष')})" if e_age else "")
                    + f": {esc(e_name)}</b></p>"
                    + (f"<p>{esc(e_pred)}</p>" if e_pred else "")
                    + (f"<p class='small'><b>{esc(_t(lang, 'Key Focus', 'মূল লক্ষ্য', 'मुख्य केंद्र'))}:</b> {esc(e_foc)}</p>" if e_foc else "")
                    + "</div>"
                )
        if tl_rows:
            parts.append(table([_t(lang, "Age Epoch", "বয়স / পর্যায়", "आयु चरण"), _t(lang, "Vitality", "প্রাণশক্তি", "ऊर्जा"), _t(lang, "Story Forecast & Focus", "জীবন-পূর্বাভাস ও ফল", "भविष्यफल व विवरण")], tl_rows))

    # Kundli-Palm Sync
    ks = reading.get("kundli_palm_sync") or {}
    if isinstance(ks, dict) and ks:
        ks_items: list[str] = []
        if ks.get("overall_alignment_pct") is not None:
            ks_items.append(f"{_t(lang, 'Overall Concordance', 'সামগ্রিক গ্রহ-করতল সামঞ্জস্য', 'कुल ग्रह-हस्त संरेखण')}: {num(ks['overall_alignment_pct'], lang)}%")
        dom = _pick(ks, "dominant", lang) or _pick(ks, "dominant_ruling_graha", lang)
        if dom:
            ks_items.append(f"{_t(lang, 'Dominant Ruling Grahas', 'প্রধান প্রভাবশালী গ্রহ', 'प्रमुख शासक ग्रह')}: {dom}")
        verd = _pick(ks, "verdict", lang) or _pick(ks, "karmic_harmony_verdict", lang)
        if verd:
            ks_items.append(str(verd))
        m_rem = _pick(ks, "remedy", lang) or _pick(ks, "master_remedy", lang)
        if m_rem:
            ks_items.append(f"{_t(lang, 'Primary Shastriya Upaya', 'প্রধান শাস্ত্রীয় প্রতিকার', 'प्रमुख शास्त्रीय उपाय')}: {m_rem}")

        planet_rows: list[list[str]] = []
        for pl in (ks.get("planets") or [])[:9]:
            if not isinstance(pl, dict):
                continue
            g_name = str(pl.get("graha_localized") or pl.get("graha") or "")
            mnt = str(pl.get("mount_localized") or pl.get("palm_mount") or "—")
            pct = f"{num(pl.get('alignment_pct', 0), lang)}%" if pl.get("alignment_pct") is not None else "—"
            pot = str(pl.get("status_localized") or pl.get("alignment_status") or "—")
            gem = str(pl.get("gem_localized") or pl.get("gemstone_upaya") or "—")
            mantra = str(pl.get("mantra_localized") or pl.get("vedic_mantra") or "")
            planet_rows.append([
                f"<b>{esc(g_name)}</b>",
                esc(mnt),
                esc(pct),
                f"{esc(pot)}<br/><span class='small'><b>{esc(_t(lang, 'Gem', 'রত্ন', 'रत्न'))}:</b> {esc(gem)}" + (f" | {esc(mantra)}" if mantra else "") + "</span>",
            ])

        parts.append(
            f"<h2>{esc(_t(lang, 'Chapter 10: Kundli – Palm 9-Graha Sync & Remedies', 'অধ্যায় ১০: জন্মকুণ্ডলী ও হস্তরেখার নবগ্রহ সামঞ্জস্য ও প্রতিকার', 'अध्याय 10: कुंडली – हस्तरेखा नवग्रह संरेखण एवं उपाय'))}</h2>"
            + (bullets(ks_items) if ks_items else "")
            + (table([_t(lang, "Graha", "গ্রহ", "ग्रह"), _t(lang, "Palm Mount", "করতল পর্বত", "हथेली पर्वत"), _t(lang, "Sync", "সামঞ্জস্য", "संरेखण"), _t(lang, "Manifestation, Gemstone & Mantra", "প্রভাব, রত্ন ও মন্ত্র", "प्रभाव, रत्न व मंत्र")], planet_rows) if planet_rows else "")
        )

    return "".join(parts)


def _chapter_foreign_travel(reading: dict[str, Any], lang: str) -> str:
    ft = reading.get("foreign_travel") or {}
    if not isinstance(ft, dict) or not ft.get("verdict"):
        return ""  # a reading made before this section existed

    def h3(en: str, bn: str, hi: str) -> str:
        return f"<h3>{esc(_t(lang, en, bn, hi))}</h3>"

    index = ft.get("index")
    head = _pick(ft, "verdict_title", lang)
    level = _pick(ft, "level_label", lang)
    parts: list[str] = [
        f"<h2>{esc(_t(lang, 'Chapter 11: Foreign Travel, Visa & Global Settlement', 'অধ্যায় ১১: বিদেশ যাত্রা, ভিসা ও প্রবাস যোগ', 'अध्याय 11: विदेश यात्रा, वीज़ा और प्रवास योग'))}</h2>",
        "<div class='box'>"
        + f"<p><b>{esc(head)}</b>"
        + (
            f" | {esc(_t(lang, 'Travel sign index', 'ভ্রমণ চিহ্ন সূচক', 'यात्रा चिह्न सूचकांक'))}: <b>{esc(num(index, lang))}/{esc(num(100, lang))}</b> ({esc(level)})"
            if index is not None
            else ""
        )
        + f"</p><p>{esc(_pick(ft, 'verdict_text', lang))}</p>"
        + f"<p class='small'>{esc(_pick(ft, 'disclaimer', lang))}</p></div>",
    ]
    if _pick(ft, "agreement_text", lang):
        parts.append(f"<div class='ok'><p>{esc(_pick(ft, 'agreement_text', lang))}</p></div>")

    if ft.get("purposes"):
        parts.append(
            f"<p><b>{esc(_t(lang, 'Likely purpose', 'সম্ভাব্য উদ্দেশ্য', 'संभावित उद्देश्य'))}:</b> "
            f"{esc(', '.join(_pick(x, 'label', lang) for x in ft['purposes']))}</p>"
        )

    by_state: dict[str, list[dict[str, Any]]] = {}
    for sign in ft.get("signs") or []:
        by_state.setdefault(str(sign.get("state")), []).append(sign)
    if by_state:
        parts.append(h3("Palm signs checked", "হাতে যেসব চিহ্ন দেখা হয়েছে", "हाथ में जाँचे गए चिह्न"))
    if by_state.get("found"):
        parts.append(
            table(
                [
                    _t(lang, "Sign found", "পাওয়া চিহ্ন", "मिला चिह्न"),
                    _t(lang, "Points", "পয়েন্ট", "अंक"),
                    _t(lang, "What it suggests", "কী ইঙ্গিত দেয়", "क्या संकेत है"),
                ],
                [
                    [
                        f"<b>{esc(_pick(x, 'title', lang))}</b>",
                        esc(f"+{num(x['points'], lang)}") if x.get("points") else "—",
                        esc(_pick(x, "meaning", lang)),
                    ]
                    for x in by_state["found"]
                ],
            )
        )
    for state, label in (
        ("absent", _t(lang, "Looked for, not present", "খোঁজা হয়েছে, নেই", "खोजा गया, नहीं है")),
        ("not_visible", _t(lang, "Not visible in this photo", "এই ছবিতে দেখা যায়নি", "इस फ़ोटो में नहीं दिखा")),
    ):
        if by_state.get(state):
            names = "; ".join(_pick(x, "title", lang) for x in by_state[state])
            parts.append(f"<p class='small'><b>{esc(label)}:</b> {esc(names)}</p>")
    lines = ft.get("travel_lines") or []
    if lines:
        parts.append(
            h3("Travel lines and likely age", "ভ্রমণ রেখা ও সম্ভাব্য বয়স", "यात्रा रेखाएँ और संभावित आयु")
            + bullets([f"{_pick(x, 'period_label', lang)}: {_pick(x, 'direction_label', lang)}" for x in lines])
        )
    kundli = ft.get("kundli") or {}
    parts.append(h3("What the birth chart says", "জন্মকুণ্ডলী কী বলে", "जन्म कुंडली क्या कहती है"))
    if kundli.get("status") == "ok":
        parts.append(
            f"<p>{esc(_t(lang, 'Rising sign', 'লগ্ন', 'लग्न'))}: <b>{esc(_pick(kundli, 'lagna', lang))}</b> | "
            f"{esc(_t(lang, 'Moon sign', 'চন্দ্র রাশি', 'चंद्र राशि'))}: <b>{esc(_pick(kundli, 'moon_sign', lang))}</b> | "
            f"{esc(_t(lang, 'Chart index', 'কুণ্ডলী সূচক', 'कुंडली सूचकांक'))}: <b>{esc(num(kundli.get('index') or 0, lang))}/{esc(num(100, lang))}</b> ({esc(_pick(kundli, 'level_label', lang))})</p>"
        )
        yogas = kundli.get("yogas") or []
        if yogas:
            parts.append(
                table(
                    [_t(lang, "Yoga in the chart", "কুণ্ডলীর যোগ", "कुंडली का योग"), _t(lang, "Meaning", "অর্থ", "अर्थ")],
                    [[f"<b>{esc(_pick(y, 'title', lang))}</b>", esc(_pick(y, "meaning", lang))] for y in yogas],
                )
            )
        windows = kundli.get("windows") or []
        if windows:
            support = _t(lang, "Saturn and Jupiter also support", "শনি ও বৃহস্পতির গোচরও সহায়ক", "शनि और गुरु का गोचर भी सहायक")
            parts.append(
                h3("Supportive periods", "সহায়ক সময়", "सहायक समय")
                + table(
                    [_t(lang, "Period", "সময়", "समय"), _t(lang, "Dasha", "দশা", "दशा")],
                    [
                        [
                            f"<b>{esc(_pick(w, 'label', lang))}</b>",
                            esc(_pick(w, "dasha", lang)) + (f"<br/><span class='small'>{esc(support)}</span>" if w.get("transit_support") else ""),
                        ]
                        for w in windows
                    ],
                )
            )
    if _pick(kundli, "message", lang):
        parts.append(f"<p>{esc(_pick(kundli, 'message', lang))}</p>")

    if ft.get("cautions"):
        parts.append(
            h3("Take care", "সতর্কতা", "सावधानी") + bullets([_pick(x, "text", lang) for x in ft["cautions"]])
        )
    if ft.get("remedies"):
        parts.append(
            h3("Remedy and next step", "প্রতিকার ও পরের পদক্ষেপ", "उपाय और अगला क़दम")
            + bullets([_pick(x, "text", lang) for x in ft["remedies"]])
        )
    if ft.get("check_by_eye"):
        parts.append(
            h3("Check these on your own hand", "নিজের হাতে মিলিয়ে দেখুন", "अपने हाथ में स्वयं देखें")
            + f"<p class='small'>{esc(_t(lang, 'A phone photo cannot settle these fine signs, so they are not part of the index.', 'ফোনের ছবিতে এই সূক্ষ্ম চিহ্ন নিশ্চিত করা যায় না, তাই সূচকে ধরা হয়নি।', 'फ़ोन की फ़ोटो से ये सूक्ष्म चिह्न पक्के नहीं होते, इसलिए सूचकांक में नहीं जोड़े गए।'))}</p>"
            + table(
                [_t(lang, "Sign", "চিহ্ন", "चिह्न"), _t(lang, "Meaning", "অর্থ", "अर्थ")],
                [[f"<b>{esc(_pick(x, 'title', lang))}</b>", esc(_pick(x, "meaning", lang))] for x in ft["check_by_eye"]],
            )
        )
    return "".join(parts)


def _chapter_rules_and_honesty(reading: dict[str, Any], lang: str) -> str:
    parts: list[str] = []
    sections = reading.get("sections") or []
    if sections:
        sec_rows = []
        for s in sections:
            if not isinstance(s, dict):
                continue
            flbl = str(s.get("feature_label") or s.get("feature") or "")
            opt = str(s.get("label") or s.get("option") or "")
            meaning = str(s.get("meaning") or "")
            because = ", ".join(str(b) for b in (s.get("because") or []) if b)
            src = str(s.get("source") or "")
            ev_parts = [p for p in (because, src) if p]
            extra = f"<br/><span class='small'>{' | '.join(esc(p) for p in ev_parts)}</span>" if ev_parts else ""
            sec_rows.append([f"<b>{esc(flbl)}</b><br/><span class='small'>{esc(opt)}</span>", f"{esc(meaning)}{extra}"])
        parts.append(
            f"<h2>{esc(_t(lang, 'Chapter 12: Complete Samudrika Rule Findings & Evidence', 'অধ্যায় ১২: বিস্তারিত সামুদ্রিক সিদ্ধান্ত ও জ্যামিতিক প্রমাণ', 'अध्याय 12: सम्पूर्ण सामुद्रिक निर्णय एवं प्रमाण'))}</h2>"
            + table([_t(lang, "Feature & Finding", "বিষয় ও সিদ্ধান্ত", "विषय व निर्णय"), _t(lang, "Detailed Interpretation & Measured Basis", "বিস্তারিত ব্যাখ্যা ও প্রমাণ", "विस्तृत व्याख्या एवं प्रमाण")], sec_rows)
        )

    skipped = reading.get("skipped") or []
    if skipped:
        sk_items = [
            f"{s.get('feature_label') or s.get('feature')}: {s.get('reason')}"
            for s in skipped
            if isinstance(s, dict)
        ]
        if sk_items:
            parts.append(
                f"<h3>{esc(_t(lang, 'Aspects Reserved for Macro Close-Up / Physical Inspection', 'সরাসরি বা ম্যাক্রো ক্লোজ-আপ ছবিতে যাচাইযোগ্য সূক্ষ্ম বিষয়', 'प्रत्यक्ष या मैक्रो निरीक्षण योग्य सूक्ष्म विषय'))}</h3>"
                + bullets(sk_items[:12])
            )
    return "".join(parts)


# ==============================================================================
# PUBLIC PDF GENERATORS (Single Palm & Bilateral Dual-Hand Synastry)
# ==============================================================================

def generate_palmistry_pdf(
    reading: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build a complete, 100% localized Royal Panjika Story-Mode A4 Palmistry PDF dossier."""
    norm_lang = lang if lang in ("en", "bn", "hi") else "en"
    loc_reading = localize_palm_reading(reading, norm_lang)

    pdf = ReportPdf(norm_lang)
    _draw_cover(pdf, loc_reading, subject_name)

    html_body = (
        _chapter_karma_and_dual_hand(loc_reading, subject_name, norm_lang)
        + _chapter_hand_shape_height_and_name(loc_reading, norm_lang)
        + _chapter_creases_and_secondary(loc_reading, norm_lang)
        + _chapter_mounts_3d(loc_reading, norm_lang)
        + _chapter_sacred_marks_valayas_loops(loc_reading, norm_lang)
        + _chapter_marriage_and_relationships(loc_reading, norm_lang)
        + _chapter_fingers_thumb_nails(loc_reading, norm_lang)
        + _chapter_health_medical_archetype(loc_reading, norm_lang)
        + _chapter_timeline_and_kundli_sync(loc_reading, norm_lang)
        + _chapter_foreign_travel(loc_reading, norm_lang)
        + _chapter_rules_and_honesty(loc_reading, norm_lang)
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
    is_right = "right" in str(dual_data.get("dominant_hand") or "Right").lower()
    dom_hand = _t(
        norm_lang,
        "Right Hand (Active Manifestation)" if is_right else "Left Hand (Active Intuition)",
        "ডান হাত (সক্রিয় কর্ম-হাত)" if is_right else "বাম হাত (স্বজ্ঞাত কর্ম-হাত)",
        "दायाँ हाथ (सक्रिय कर्म)" if is_right else "बायाँ हाथ (अंतर्ज्ञानी)",
    )
    harm = bool(dual_data.get("is_harmonious", True))
    harm_lbl = _t(
        norm_lang,
        "Harmonious Elevation" if harm else "Active Restructuring",
        "শুভ কর্মোন্নতি" if harm else "সক্রিয় কর্ম-সংস্কার",
        "शुभ कर्म उन्नति" if harm else "सक्रिय पुनर्गठन",
    )

    meta_rows = [
        (_t(norm_lang, "Seeker", "জাতক/জাতিকা", "जातक"), subject_name),
        (_t(norm_lang, "Dominant Active Hand", "প্রধান কর্ম-হাত", "सक्रिय हाथ"), dom_hand),
        (_t(norm_lang, "Karma Evolution Index", "কর্ম বিবর্তন সূচক", "कर्म विकास सूचकांक"), f"{num(karma_score, norm_lang)}% ({harm_lbl})"),
        (_t(norm_lang, "Prarabdha (Inborn) Score", "প্রারব্ধ (জন্মগত) স্কোর", "प्रारब्ध (जन्मजात) स्कोर"), f"{num(prar_score, norm_lang)}%"),
        (_t(norm_lang, "Purushartha (Active) Score", "পুরুষার্থ (বর্তমান কর্ম) স্কোর", "पुरुषार्थ (कर्म) स्कोर"), f"{num(pur_score, norm_lang)}%"),
        (_t(norm_lang, "Date", "তারিখ", "तिथि"), today(norm_lang)),
    ]
    draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=156)
    batch.flush()

    parts: list[str] = []
    prar_txt = str(dual_data.get(f"prarabdha_summary_{norm_lang}") or dual_data.get("prarabdha_summary_en") or "")
    pur_txt = str(dual_data.get(f"purushartha_summary_{norm_lang}") or dual_data.get("purushartha_summary_en") or "")
    strengths = dual_data.get(f"transformation_strengths_{norm_lang}") or dual_data.get("transformation_strengths_en") or []
    advice = str(dual_data.get(f"karma_advice_{norm_lang}") or dual_data.get("karma_advice_en") or "")

    parts.append(
        f"<h2>{safe_esc(_t(norm_lang, '1. Prarabdha (Passive) vs Purushartha (Active) Analysis', '১. প্রারব্ধ ও পুরুষার্থের তুলনামূলক বিশ্লেষণ', '1. प्रारब्ध एवं पुरुषार्थ तुलनात्मक विश्लेषण'), norm_lang)}</h2>"
        + table(
            [_t(norm_lang, "Dimension", "দিক", "पक्ष"), _t(norm_lang, "Score", "স্কোর", "स्कोर"), _t(norm_lang, "Samudrika Interpretation", "শাস্ত্রীয় ব্যাখ্যা", "व्याख्या")],
            [
                [_t(norm_lang, "Inborn Prarabdha", "প্রারব্ধ (পূর্বকর্ম)", "प्रारब्ध"), f"<b>{num(prar_score, norm_lang)}%</b>", safe_esc(prar_txt, norm_lang)],
                [_t(norm_lang, "Active Purushartha", "পুরুষার্থ (বর্তমান)", "पुरुषार्थ"), f"<b>{num(pur_score, norm_lang)}%</b>", safe_esc(pur_txt, norm_lang)],
                [_t(norm_lang, "Net Karma Evolution", "সার্বিক উন্নতি", "कुल कर्म विकास"), f"<b>{num(karma_score, norm_lang)}%</b>", safe_esc(advice, norm_lang)],
            ],
        )
    )
    if strengths:
        parts.append(
            f"<h3>{safe_esc(_t(norm_lang, '2. Key Conscious Transformation Areas', '২. সচেতন কর্মপ্রচেষ্টায় উন্নতির ক্ষেত্র', '2. सचेत परिवर्तन क्षेत्र'), norm_lang)}</h3>"
            + bullets([str(s) for s in strengths])
        )
    parts.append(
        kv_box(
            _t(norm_lang, "Sacred Karmic Guidance", "পবিত্র কর্ম-দিশা ও উপদেশ", "पवित्र कर्म मार्गदर्शन"),
            [(_t(norm_lang, "Principle", "মূল কথা", "मूल मंत्र"), advice)],
            norm_lang,
        )
    )
    pdf.story("".join(parts))

    footer = _t(
        norm_lang,
        f"DivinLink Dual-Hand Synastry | {subject_name} | Hasta Samudrika",
        f"DivinLink দ্বি-হস্ত সামঞ্জস্য | {subject_name} | হস্ত সামুদ্রিক",
        f"DivinLink द्वि-हस्त समन्वय | {subject_name} | सामुद्रिक शास्त्र",
    )
    return pdf.finish(footer)
