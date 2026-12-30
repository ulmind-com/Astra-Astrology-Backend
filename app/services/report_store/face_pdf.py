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
from app.services.face_cv.face_details import MEASURED_WITH, build_details, enrich_insights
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


def _glance(data: dict[str, Any], lang: str) -> str:
    """The cover's short list: what leads on this face, and what asks for care."""
    d, ins = data.get("face_details") or {}, data.get("face_insights") or {}
    planets, palaces = _dicts(d.get("planets")), _dicts(d.get("palaces"))

    def names(rows: list[dict[str, Any]]) -> str:
        return ", ".join(_own(r, "name", lang) for r in rows)

    face = next((s for s in _dicts(data.get("sections")) if s.get("feature") == "face_shape"), None)
    standout = next((t for t in _dicts(ins.get("traits")) if t.get("topic") == "standout"), None)
    rows = [
        (_t(lang, "Face shape", "মুখের আকৃতি", "चेहरे का आकार"), _own(face, "label", lang)),
        (_t(lang, "Strongest feature", "সবচেয়ে জোরালো অঙ্গ", "सबसे प्रभावी अंग"), _own(standout, "title", lang)),
        (_t(lang, "Nature of the face", "মুখের প্রকৃতি", "चेहरे की प्रकृति"), _own(ins, "element_name", lang)),
        (_t(lang, "Leading planets", "প্রধান গ্রহ", "प्रमुख ग्रह"), names([p for p in planets if p.get("role") in ("lead", "second")])),
        (_t(lang, "Two halves of the face", "মুখের দুই দিক", "चेहरे के दोनों पक्ष"), _own(d.get("symmetry"), "title", lang)),
        (_t(lang, "Bright areas of life now", "এখন উজ্জ্বল দিক", "अभी उजले पक्ष"), names([p for p in palaces if p.get("state") == "clear"][:4])),
        (_t(lang, "Areas asking for care", "যত্ন চায় যে দিক", "देखभाल चाहने वाले पक्ष"), names([p for p in palaces if p.get("state") == "dull"][:4])),
    ]
    cells = [[f"<b>{esc(k)}</b>", esc(v)] for k, v in rows if v]
    return table([_t(lang, "Looked at", "বিষয়", "विषय"), _t(lang, "Your face", "আপনার মুখ", "आपका चेहरा")], cells) if cells else ""


def _draw_cover(pdf: ReportPdf, data: dict[str, Any], subject_name: str) -> None:
    lang = pdf.lang
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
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

    quality = float(data.get("quality_score") or data.get("quality") or 0)
    q_pct = round(quality * 100 if quality <= 1.0 else quality, 1)
    pm = data.get("pancha_mahabhuta") or {}
    dom_el = _element(pm.get("dominant_element"), lang) or "—"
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
        *(
            [(_t(lang, "Photo quality", "ছবির মান", "फ़ोटो की गुणवत्ता"), f"{num(q_pct, lang)}%")]
            if q_pct
            else []
        ),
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
        pymupdf.Rect(MARGIN, y + 226, A4.width - MARGIN, 684),
        f"<h2>{esc(_t(lang, 'At a glance', 'এক নজরে', 'एक नज़र में'))}</h2>"
        f"<div class='box'><p>{esc(tz_desc)}</p></div>" + _glance(data, lang),
        fit=True,
    )
    batch.flush()


_ELEMENTS = {
    "agni": ("Fire", "অগ্নি", "अग्नि"),
    "prithvi": ("Earth", "পৃথ্বী", "पृथ्वी"),
    "jala": ("Water", "জল", "जल"),
    "vayu": ("Air", "বায়ু", "वायु"),
    "akasha": ("Ether", "আকাশ", "आकाश"),
}


def _element(name: Any, lang: str) -> str:
    word = str(name or "").split(" ")[0].lower()
    row = _ELEMENTS.get(word) or next(
        (names for names in _ELEMENTS.values() if names[0].lower() == word), None
    )
    return _t(lang, *row) if row else str(name or "")


def _own(d: Any, key: str, lang: str) -> str:
    """`key` in the reader's language. English only where nothing else exists."""
    return _pick(d, key, lang).strip()


def _dicts(value: Any) -> list[dict[str, Any]]:
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


def _cell(title: str, note: str = "") -> str:
    return f"<b>{esc(title)}</b>" + (f"<br/><span class='small'>{esc(note)}</span>" if note else "")


def _box(*lines: str) -> str:
    body = "".join(f"<p>{esc(x)}</p>" for x in lines if x)
    return f"<div class='box'>{body}</div>" if body else ""


_TRY = ("Try this", "করে দেখুন", "यह करके देखें")


def _lines(*parts: str) -> str:
    return "<br/>".join(esc(p) for p in parts if p)


def _labelled(label: str, text: str) -> str:
    return f"{label}: {text}" if text else ""


def _pct(value: Any, lang: str) -> str:
    try:
        return f"{num(f'{float(value):.1f}'.removesuffix('.0'), lang)}%"
    except (TypeError, ValueError):
        return ""


def _traits(data: dict[str, Any], lang: str) -> str:
    ins = data.get("face_insights") or {}
    rows = [
        [_cell(_own(t, "title", lang), _own(t, "topic", lang)), _lines(_own(t, "text", lang), _own(t, "more", lang))]
        for t in _dicts(ins.get("traits"))
    ]
    if not rows:
        return ""
    return table([_t(lang, "What was measured", "যা মাপা হয়েছে", "क्या मापा गया"), _t(lang, "What it says", "কী বলে", "क्या कहता है")], rows)


def _features(data: dict[str, Any], lang: str) -> str:
    rows = [
        [
            _cell(_own(s, "feature_label", lang) or str(s.get("feature") or ""), _own(s, "label", lang)),
            _lines(_own(s, "meaning", lang), _labelled(_t(lang, *_TRY), _own(s, "tip", lang))),
        ]
        for s in _dicts(data.get("sections"))
    ]
    if not rows:
        return ""
    return table([_t(lang, "Feature", "অঙ্গ", "अंग"), _t(lang, "Reading", "ফল", "फल")], rows)


def _zones(data: dict[str, Any], lang: str) -> str:
    tz = data.get("tri_zone_analysis") or {}
    rows = [
        [
            _cell(_own(e, "era_name", lang), _own(e, "age_span", lang)),
            esc(_pct(e.get("score_pct"), lang)),
            esc(_own(e, "rulers", lang)),
            esc(_own(e, "forecast", lang)),
        ]
        for e in _dicts(tz.get("eras"))
    ]
    if not rows:
        return ""
    return _box(_own(tz, "title", lang), _own(tz, "desc", lang)) + table(
        [
            _t(lang, "Zone and age", "অঞ্চল ও বয়স", "क्षेत्र और आयु"),
            _t(lang, "Share", "অনুপাত", "अनुपात"),
            _t(lang, "Planets", "গ্রহ", "ग्रह"),
            _t(lang, "What it governs", "কী দেখায়", "क्या दर्शाता है"),
        ],
        rows,
    )


def _elements(data: dict[str, Any], lang: str) -> str:
    pm = data.get("pancha_mahabhuta") or {}
    scores = pm.get("scores") or {}
    if not scores:
        return ""
    words = {e.get("id"): e for e in _dicts((data.get("face_details") or {}).get("elements"))}
    rows = [
        [
            _cell(_element(k, lang), _pct(v, lang)),
            _lines(*(_own(words.get(str(k).split(" ")[0].lower()), part, lang) for part in ("about", "text"))),
        ]
        for k, v in sorted(scores.items(), key=lambda kv: -float(kv[1] or 0))
    ]
    note = _t(
        lang,
        "50% is an ordinary face; more means this element is stronger in you.",
        "৫০% মানে সাধারণ মুখ; বেশি মানে এই তত্ত্ব আপনার মধ্যে বেশি জোরালো।",
        "50% यानी सामान्य चेहरा; अधिक यानी यह तत्व आपमें अधिक प्रबल है।",
    )
    return (
        _box(_own(pm, "traits", lang))
        + table([_t(lang, "Element", "তত্ত্ব", "तत्व"), _t(lang, "In you", "আপনার মধ্যে", "आपमें")], rows)
        + f"<p class='small'>{esc(note)}</p>"
    )


def _ayurveda(data: dict[str, Any], lang: str) -> str:
    ay = data.get("ayurvedic_prakriti") or {}
    if not isinstance(ay, dict) or not ay.get("prakriti_type"):
        return ""
    names = (
        ("vata", ("Vata", "বাত", "वात")),
        ("pitta", ("Pitta", "পিত্ত", "पित्त")),
        ("kapha", ("Kapha", "কফ", "कफ")),
    )
    shares = " · ".join(
        f"{_t(lang, *name)} {_pct(ay.get(f'{key}_percentage'), lang)}"
        for key, name in names
        if ay.get(f"{key}_percentage") is not None
    )
    return (
        _box(f"{_own(ay, 'prakriti_type', lang)}: {_own(ay, 'constitution', lang)}".rstrip(": "), shares)
        + bullets(
            [
                f"{label}: {text}"
                for label, text in (
                    (_t(lang, "Food", "খাবার", "आहार"), _own(ay, "diet_advice", lang)),
                    (_t(lang, "Daily habits", "দৈনন্দিন অভ্যাস", "दिनचर्या"), _own(ay, "lifestyle_advice", lang)),
                )
                if text
            ]
        )
        + (f"<p class='small'>{esc(_own(ay, 'basis_note', lang))}</p>" if ay.get("basis_note_en") else "")
    )


def _forehead(data: dict[str, Any], lang: str) -> str:
    sh = data.get("forehead_lines_shastra") or {}
    fh = (data.get("face_insights") or {}).get("forehead") or {}
    count = data.get("forehead_lines_count")
    out = _box(_own(sh, "title", lang), _own(sh, "meaning", lang))
    if count is not None and out:
        label = _t(lang, "Lines seen", "দেখা রেখা", "दिखी रेखाएँ")
        out = f"<p class='lead'>{esc(label)}: <b>{esc(num(count, lang))}</b></p>" + out
    rows = [
        [
            _cell(
                _own(ln, "name", lang),
                _t(lang, "Clear", "স্পষ্ট", "स्पष्ट") if ln.get("clear") else _t(lang, "Broken", "ভাঙা", "खंडित"),
            ),
            _lines(_own(ln, "about", lang), _own(ln, "text", lang), _own(ln, "more", lang)),
        ]
        for ln in _dicts(fh.get("lines"))
    ]
    if rows:
        out += table([_t(lang, "Line", "রেখা", "रेखा"), _t(lang, "Reading", "ফল", "फल")], rows)
    if out:
        out += bullets(
            [f"{_own(c, 'title', lang)}: {_own(c, 'text', lang)}" for c in _dicts(fh.get("combos")) if c.get("id") != "none"]
        )
    return out


def _state(value: Any, lang: str) -> str:
    return {
        "clear": _t(lang, "Clear", "পরিষ্কার", "साफ़"),
        "normal": _t(lang, "Ordinary", "স্বাভাবিক", "सामान्य"),
        "dull": _t(lang, "Needs care", "যত্ন দরকার", "देखभाल चाहिए"),
    }.get(str(value), "")


def _ages(data: dict[str, Any], lang: str) -> str:
    out = ""
    tl = data.get("timeline_100_summary") or {}
    if isinstance(tl, dict) and _own(tl, "prediction", lang) and tl.get("age_known", True):
        out += _box(_own(tl, "epoch_name", lang), _own(tl, "prediction", lang))
    rows = []
    for a in _dicts((data.get("face_insights") or {}).get("ages")):
        span = (
            _t(lang, "Age", "বয়স", "आयु") + f" {num(a['from_age'], lang)}–{num(a['to_age'], lang)}"
            if a.get("to_age")
            else _t(lang, "Whole life", "সারা জীবন", "पूरा जीवन")
        )
        rows.append([
            _cell(_own(a, "name", lang), span),
            esc(_state(a.get("state"), lang)),
            esc(f"{_own(a, 'theme', lang)}. {_own(a, 'text', lang)}" if lang == "en" else f"{_own(a, 'theme', lang)}। {_own(a, 'text', lang)}"),
        ])
    if rows:
        out += table(
            [_t(lang, "Part of the face", "মুখের অংশ", "चेहरे का भाग"), _t(lang, "Now", "এখন", "अभी"), _t(lang, "Reading", "ফল", "फल")],
            rows,
        )
    return out


def _skin(data: dict[str, Any], lang: str) -> str:
    if (data.get("face_details") or {}).get("palaces"):
        return ""  # the same patches are read, more fully, in the areas of life
    return bullets(
        [
            f"{_own(x, 'title', lang)}: {_own(x, 'text', lang)}"
            for x in _dicts((data.get("face_insights") or {}).get("skin_signs"))
        ]
    )


def _moles(data: dict[str, Any], lang: str) -> str:
    rows = []
    for m in _dicts(data.get("detected_moles")):
        # Spots the scan only suspects are left out until the person confirms.
        if m.get("preselected") is False and not m.get("confirmed"):
            continue
        texts = [_own(m, "interpretation", lang) or _own(m, "meaning", lang), _own(m, "chart", lang)]
        label = m.get("polarity_label")
        tone = str(label.get(lang) or label.get("en") or "") if isinstance(label, dict) else ""
        name = _own(m, "name", lang) or _own(m, "location", lang)
        rows.append([_cell(name, tone), "<br/>".join(esc(t) for t in dict.fromkeys(texts) if t)])
    if not rows:
        return ""
    return table([_t(lang, "Place", "স্থান", "स्थान"), _t(lang, "Reading", "ফল", "फल")], rows)


def _answers(data: dict[str, Any], lang: str) -> str:
    rows = [
        [_cell(_own(t, "title", lang), _own(t, "question", lang)), esc(_own(t, "text", lang))]
        for t in _dicts(data.get("self_traits"))
    ]
    if not rows:
        return ""
    return table([_t(lang, "Your choice", "আপনার বাছাই", "आपका चयन"), _t(lang, "Reading", "ফল", "फल")], rows)


def _body_map(data: dict[str, Any], lang: str) -> str:
    ins = data.get("face_insights") or {}
    care = _t(lang, "Give this area care", "এই অংশের যত্ন নিন", "इस भाग की देखभाल करें")
    out = ""
    zones = _dicts((ins.get("health") or {}).get("zones"))
    if zones:
        out += f"<p class='small'>{esc(_own(ins['health'], 'note', lang))}</p>" + table(
            [
                _t(lang, "Part of the face", "মুখের অংশ", "चेहरे का भाग"),
                _t(lang, "What may show here", "কী দেখা যেতে পারে", "क्या दिख सकता है"),
                _t(lang, "What helps", "কী করলে ভালো", "क्या लाभ देता है"),
            ],
            [
                [
                    _cell(
                        _own(z, "area", lang),
                        " | ".join(x for x in (_own(z, "organ", lang), care if z.get("flag") else "") if x),
                    ),
                    esc(_own(z, "sign", lang)),
                    esc(_own(z, "care", lang)),
                ]
                for z in zones
            ],
        )
    chakras = _dicts(ins.get("chakras"))
    if chakras:
        out += f"<h3>{esc(_t(lang, 'Energy centres on the face', 'মুখের চক্র', 'चेहरे के चक्र'))}</h3>" + table(
            [_t(lang, "Centre", "চক্র", "चक्र"), _t(lang, "Meaning", "অর্থ", "अर्थ"), _t(lang, "Care", "যত্ন", "देखभाल")],
            [
                [
                    _cell(_own(c, "name", lang), _own(c, "place", lang)),
                    _lines(
                        _own(c, "theme", lang),
                        _labelled(_t(lang, "In balance", "ভারসাম্যে", "संतुलन में"), _own(c, "balanced", lang)),
                        _labelled(_t(lang, "When low", "কমে গেলে", "कम होने पर"), _own(c, "low", lang)),
                    ),
                    esc(_own(c, "care", lang)),
                ]
                for c in chakras
            ],
        )
    return out


def _kundli(data: dict[str, Any], lang: str) -> str:
    ks = data.get("kundli_sync") or {}
    if not isinstance(ks, dict) or not ks.get("sync_available"):
        return ""
    first = ks.get("first_house_conjunction") or {}
    out = _box(_own(first, "title", lang), _own(first, "meaning", lang))
    rows = [
        [
            esc(num(h.get("house") or "", lang)),
            esc(_own(h, "face_part", lang)),
            esc(_own(h, "planets_occupying", lang) or "—"),
            esc(_own(h, "status_note", lang) or _own(h, "significance", lang)),
        ]
        for h in _dicts(ks.get("house_correlations"))
    ]
    if rows:
        out += table(
            [
                _t(lang, "House", "ভাব", "भाव"),
                _t(lang, "Part of the face", "মুখের অংশ", "चेहरे का भाग"),
                _t(lang, "Planets", "গ্রহ", "ग्रह"),
                _t(lang, "Reading", "ফল", "फल"),
            ],
            rows,
        )
    rect = data.get("birth_rectification") or {}
    if guidance := _own(rect, "rectification_guidance", lang):
        out += f"<h3>{esc(_t(lang, 'Face and birth time', 'মুখ ও জন্মসময়', 'चेहरा और जन्म समय'))}</h3><p>{esc(guidance)}</p>"
    return out


def _topics(data: dict[str, Any], lang: str) -> str:
    out = ""
    for t in _dicts((data.get("face_details") or {}).get("topics")):
        out += f"<h3>{esc(_own(t, 'title', lang))}</h3>" + table(
            [_t(lang, "Seen in", "যেখানে দেখা", "कहाँ दिखा"), _t(lang, "Reading", "ফল", "फल")],
            [
                [_cell(_own(i, "feature", lang), _own(i, "option", lang)), esc(_own(i, "text", lang))]
                for i in _dicts(t.get("items"))
            ],
        )
    return out


def _planets(data: dict[str, Any], lang: str) -> str:
    d = data.get("face_details") or {}
    planets = _dicts(d.get("planets"))
    if not planets:
        return ""
    roles = {
        "lead": _t(lang, "Strongest on your face", "আপনার মুখে সবচেয়ে জোরালো", "आपके चेहरे पर सबसे प्रबल"),
        "second": _t(lang, "Second strongest", "দ্বিতীয় জোরালো", "दूसरा प्रबल"),
        "quiet": _t(lang, "Quiet on your face; it grows with practice", "আপনার মুখে মৃদু; চর্চায় বাড়ে", "आपके चेहरे पर मंद; अभ्यास से बढ़ता है"),
    }
    labels = (
        ("part", _t(lang, "Seen in", "যেখানে দেখা যায়", "कहाँ दिखता है")),
        ("nature", _t(lang, "Nature", "স্বভাব", "स्वभाव")),
        ("work", _t(lang, "Work", "কাজ", "काम")),
        ("care", _t(lang, "Take care", "খেয়াল রাখুন", "ध्यान रखें")),
        ("practice", _t(lang, "Practice", "অভ্যাস", "अभ्यास")),
    )
    out = table(
        [_t(lang, "Planet", "গ্রহ", "ग्रह"), _t(lang, "Strength", "মাত্রা", "मात्रा"), _t(lang, "Its quality", "গুণ", "गुण")],
        [
            [
                _cell(_own(p, "name", lang), roles.get(str(p.get("role")), "")),
                esc(_pct(p.get("percent"), lang)),
                esc(_own(p, "nature", lang)),
            ]
            for p in planets
        ],
    )
    for p in planets:
        if role := roles.get(str(p.get("role"))):
            rows = "".join(f"<p><b>{esc(label)}:</b> {esc(_own(p, key, lang))}</p>" for key, label in labels)
            out += f"<h3>{esc(_own(p, 'name', lang))} | {esc(role)}</h3><div class='box'>{rows}</div>"
    return out + f"<p class='small'>{esc(_own(d, 'planet_note', lang))}</p>"


def _palaces(data: dict[str, Any], lang: str) -> str:
    rows = [
        [
            _cell(_own(p, "name", lang), _own(p, "place", lang)),
            esc(_state(p.get("state"), lang)),
            f"<span class='small'>{esc(_own(p, 'governs', lang))}</span><br/>{esc(_own(p, 'text', lang))}",
        ]
        for p in _dicts((data.get("face_details") or {}).get("palaces"))
    ]
    if not rows:
        return ""
    note = _t(
        lang,
        "Read from the skin in this photo. Light, sleep and health change it, so look again after some weeks.",
        "এই ছবির ত্বক দেখে পড়া। আলো, ঘুম ও স্বাস্থ্যে তা বদলায়, তাই কয়েক সপ্তাহ পরে আবার দেখুন।",
        "इस फ़ोटो की त्वचा से पढ़ा गया। रोशनी, नींद और सेहत से यह बदलता है, इसलिए कुछ हफ़्तों बाद फिर देखें।",
    )
    return table(
        [_t(lang, "Area of life", "জীবনের দিক", "जीवन का पक्ष"), _t(lang, "Now", "এখন", "अभी"), _t(lang, "Reading", "ফল", "फल")], rows
    ) + f"<p class='small'>{esc(note)}</p>"


def _symmetry(data: dict[str, Any], lang: str) -> str:
    sym = (data.get("face_details") or {}).get("symmetry")
    if not isinstance(sym, dict):
        return ""
    return _box(_own(sym, "title", lang), _own(sym, "text", lang)) + bullets(
        [f"{_own(p, 'name', lang)}: {_own(p, 'text', lang)}" for p in _dicts(sym.get("parts"))]
    )


def _compare(data: dict[str, Any], lang: str) -> str:
    rows = [
        [f"<b>{esc(_own(r, 'name', lang))}</b>", esc(num(r.get("percent") or "", lang)), esc(_own(r, "text", lang))]
        for r in _dicts((data.get("face_details") or {}).get("measures"))
    ]
    if not rows:
        return ""
    note = _t(
        lang,
        "Out of 100 measured faces, how many are below yours. 50 is the middle.",
        "মাপা ১০০টি মুখের মধ্যে কতগুলি আপনার চেয়ে কম। ৫০ মানে মাঝামাঝি।",
        "मापे गए 100 चेहरों में कितने आपसे कम हैं। 50 यानी बीच में।",
    )
    return f"<p class='small'>{esc(note)}</p>" + table(
        [_t(lang, "Measure", "মাপ", "माप"), _t(lang, "Place", "স্থান", "स्थान"), _t(lang, "Read as", "যা বোঝায়", "अर्थ")], rows
    )


def _remedies(data: dict[str, Any], lang: str) -> str:
    out = ""
    for r in _dicts((data.get("face_insights") or {}).get("remedies")):
        out += f"<h3>{esc(_own(r, 'title', lang))}</h3><p>{esc(_own(r, 'text', lang))}</p>" + bullets(
            [_own(step, "text", lang) for step in _dicts(r.get("steps"))]
        )
    items = []
    for r in _dicts((data.get("kundli_sync") or {}).get("remedies")):
        text = _own(r, "upaya", lang) or _own(r, "remedy", lang)
        if not text:
            continue
        stone = _own(r, "gemstone", lang)
        if stone:
            text += " " + _t(
                lang,
                f"Stone: {stone}, only after an astrologer has checked your chart.",
                f"রত্ন: {stone}, জ্যোতিষীকে দিয়ে কুণ্ডলী দেখিয়ে তবেই।",
                f"रत्न: {stone}, ज्योतिषी से कुंडली दिखाने के बाद ही।",
            )
        items.append(f"{_own(r, 'category', lang) or _own(r, 'planet', lang)}: {text}")
    if items:
        out += f"<h3>{esc(_t(lang, 'From your birth chart', 'জন্মকুণ্ডলী থেকে', 'जन्मकुंडली से'))}</h3>" + bullets(items)
    return out


def generate_face_reading_pdf(
    data: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """The whole reading in one language. Parts the reading lacks are left out."""
    norm_lang = lang if lang in ("en", "bn", "hi") else "en"
    # Worked out here, so a saved reading and a page left open since before an
    # update print the same detail.
    data = {**data, "face_insights": enrich_insights(data.get("face_insights"))}
    data["face_details"] = build_details(data, data.get("measurement_version") or MEASURED_WITH)
    pdf = ReportPdf(norm_lang)
    _draw_cover(pdf, data, subject_name)
    chapters = (
        (("Your face, measured", "আপনার মুখের মাপ যা বলে", "आपके चेहरे का माप क्या कहता है"), _traits),
        (("Feature by feature", "অঙ্গ ধরে বিচার", "अंग-अंग का विचार"), _features),
        (("Your life by topic", "বিষয় ধরে আপনার জীবন", "विषय के अनुसार आपका जीवन"), _topics),
        (("Planets on your face", "আপনার মুখে গ্রহের প্রভাব", "आपके चेहरे पर ग्रहों का प्रभाव"), _planets),
        (("Areas of life on the face", "মুখে জীবনের নানা দিক", "चेहरे पर जीवन के पक्ष"), _palaces),
        (("The two halves of your face", "মুখের দুই অর্ধেক", "चेहरे के दो आधे"), _symmetry),
        (("Three zones of life", "জীবনের তিন অঞ্চল", "जीवन के तीन क्षेत्र"), _zones),
        (("Life by age", "বয়স অনুযায়ী জীবন", "आयु के अनुसार जीवन"), _ages),
        (("Five elements", "পঞ্চ মহাভূত", "पंच महाभूत"), _elements),
        (("Ayurvedic nature", "আয়ুর্বেদিক প্রকৃতি", "आयुर्वेदिक प्रकृति"), _ayurveda),
        (("Forehead lines", "কপালের রেখা", "ललाट की रेखाएँ"), _forehead),
        (("Skin signs", "ত্বকের লক্ষণ", "त्वचा के संकेत"), _skin),
        (("Moles", "তিল", "तिल"), _moles),
        (("What you told us", "আপনি যা জানিয়েছেন", "जो आपने बताया"), _answers),
        (("Face and body", "মুখ ও শরীর", "चेहरा और शरीर"), _body_map),
        (("Face and birth chart", "মুখ ও জন্মকুণ্ডলী", "चेहरा और जन्मकुंडली"), _kundli),
        (("How your face compares", "অন্যদের তুলনায় আপনার মুখ", "दूसरों की तुलना में आपका चेहरा"), _compare),
        (("Remedies", "প্রতিকার", "उपाय"), _remedies),
    )
    parts = []
    for title, build in chapters:
        if body := build(data, norm_lang):
            parts.append(f"<h2>{esc(num(len(parts) + 1, norm_lang))}. {esc(_t(norm_lang, *title))}</h2>{body}")
    if parts:
        pdf.story(pdf.tidy("".join(parts)))
    footer = _t(
        norm_lang,
        f"DivinLink Face Reading | {subject_name}",
        f"DivinLink মুখ-পাঠ | {subject_name}",
        f"DivinLink मुख पठन | {subject_name}",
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
    from app.services.face_cv.couple_matching import partner_label
    from app.services.report_store.pdf_helpers import (
        draw_cover_summary_box,
        kv_box,
        safe_esc,
    )

    norm_lang = lang if lang in ("en", "bn", "hi") else "en"
    column = ("en", "bn", "hi").index(norm_lang)
    partner_a_name = partner_label(partner_a_name, 0)[column]
    partner_b_name = partner_label(partner_b_name, 1)[column]
    pdf = ReportPdf(norm_lang)

    overall = round(float(match_data.get("overall_compatibility_score") or 0), 1)
    comm = round(float(match_data.get("communication_harmony_score") or 0), 1)
    dest = round(float(match_data.get("destiny_alignment_score") or 0), 1)
    harm = bool(match_data.get("is_harmonious", True))

    verdict = (
        _t(norm_lang, "In harmony", "ভালো মিল", "अच्छा मेल")
        if harm
        else _t(norm_lang, "Needs understanding", "বোঝাপড়া দরকার", "समझदारी चाहिए")
    )
    pair = " + ".join(
        _element(match_data.get(k), norm_lang) or "—" for k in ("partner_a_element", "partner_b_element")
    )

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
        _t(
            norm_lang,
            f"Mukha Milan Report — {partner_a_name} & {partner_b_name}",
            f"যুগল মুখ মিলন — {partner_a_name} ও {partner_b_name}",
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
        (_t(norm_lang, "Overall Harmony", "সার্বিক মিলন স্কোর", "कुल सामंजस्य"), f"{overall}% ({verdict})"),
        (_t(norm_lang, "Communication Harmony", "যোগাযোগ সামঞ্জস্য", "संवाद सामंजस्य"), f"{comm}%"),
        (_t(norm_lang, "Destiny Alignment", "ভাগ্য ও জীবনপথ মেলবন্ধন", "भाग्य संरेखण"), f"{dest}%"),
        (_t(norm_lang, "Elemental Pairing", "তত্ত্বগত যুগল", "तत्व युगल"), pair),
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
            [_t(norm_lang, "Matter", "বিষয়", "विषय"), _t(norm_lang, "Score", "মিল", "मेल"), _t(norm_lang, "Note", "মন্তব্য", "टिप्पणी")],
            [
                [_t(norm_lang, "Overall Compatibility", "সার্বিক সামঞ্জস্য", "समग्र अनुकूलता"), f"<b>{overall}%</b>", verdict],
                [_t(norm_lang, "Communication & Expression", "কথা ও ভাব বিনিময়", "संवाद एवं अभिव्यक्ति"), f"<b>{comm}%</b>", _t(norm_lang, "Eyes and lips", "চোখ ও ঠোঁট", "आँखें और होंठ")],
                [_t(norm_lang, "Destiny & Longevity Bond", "ভাগ্য ও স্থায়িত্ব", "भाग्य व स्थिरता"), f"<b>{dest}%</b>", pair],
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

    ep = match_data.get("element_pair") or {}
    if isinstance(ep, dict) and ep.get("relation"):
        parts.append(
            f"<h3>{esc(_t(norm_lang, 'Face shapes together', 'দুই মুখের গড়ন একসঙ্গে', 'दोनों चेहरों की बनावट साथ में'))}</h3>"
            + _box(
                f"{partner_a_name}: {_own(ep, 'a_name', norm_lang)} · {partner_b_name}: {_own(ep, 'b_name', norm_lang)}",
                _own(ep, "text", norm_lang),
                _own(ep, "couple", norm_lang),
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
