"""Daily Horoscope & Gochar (Planetary Transit) A4 PDF Dossiers (EN/BN/HI)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pymupdf

from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    extract_chart_planets,
    kv_box,
    local_times,
    mantra_text,
    norm_lang,
    pick_lang,
    safe_esc,
    t3,
    tone_class,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, table

_PLANETS = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "बृहस्पति"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
}


def _planet(name: Any, lang: str) -> str:
    return t3(lang, *_PLANETS.get(str(name or ""), (str(name or ""),) * 3))


def _sign_attributes(profile: dict[str, Any], norm: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for item in profile.get("classifications") or []:
        if isinstance(item, dict) and item.get("value"):
            value = str(item["value"])
            meaning = str(item.get("definition") or "").strip()
            rows.append([
                safe_esc(item.get("label") or "", norm),
                safe_esc(f"{value} — {meaning}" if meaning else value, norm),
            ])
    for key, label in (
        ("lord", t3(norm, "Lord", "অধিপতি", "स्वामी")),
        ("body_parts", t3(norm, "Parts of the body", "শরীরের অঙ্গ", "शरीर के अंग")),
        ("places", t3(norm, "Places", "স্থান", "स्थान")),
        ("trait_keywords", t3(norm, "Nature", "স্বভাব", "स्वभाव")),
    ):
        value = profile.get(key)
        if value:
            text = ", ".join(map(str, value)) if isinstance(value, list) else str(value)
            rows.append([safe_esc(label, norm), safe_esc(_planet(text, norm) if key == "lord" else text, norm)])
    return rows


def generate_daily_horoscope_pdf(
    data: dict[str, Any],
    *,
    sign_index: int | None = None,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """The day's horoscope as an A4 PDF: one sign in full, or all twelve in short."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)

    def say(text: Any) -> str:
        return local_times(text, norm)

    panchang = data.get("panchang") or {}
    signs = [s for s in data.get("signs") or [] if isinstance(s, dict)]
    try:
        date = datetime.strptime(str(data.get("date") or ""), "%Y-%m-%d").strftime("%d-%m-%Y")
    except ValueError:
        date = str(data.get("date") or "")

    focus_sign: dict[str, Any] | None = None
    if sign_index is not None:
        focus_sign = next((s for s in signs if s.get("sign_index") == sign_index), None)
    if focus_sign is None and len(signs) == 1:
        focus_sign = signs[0]

    title = t3(norm, "Daily Horoscope", "দৈনিক রাশিফল", "दैनिक राशिफल")
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        t3(norm, "DIVINLINK DAILY HOROSCOPE", "DivinLink দৈনিক রাশিফল", "DivinLink दैनिक राशिफल"),
        say(f"{focus_sign.get('sign_name')} — {title} — {date}" if focus_sign else f"{title} — {date}"),
        t3(
            norm,
            "Planet transits, Vedha, Panchang, lucky time and remedies for the day",
            "দিনের গ্রহ-গোচর, বেধ, পঞ্চাঙ্গ, শুভ সময় ও প্রতিকার",
            "दिन का ग्रह गोचर, वेध, पंचांग, शुभ समय और उपाय",
        ),
    )

    meta_rows = [
        (t3(norm, "Name / Sign", "নাম / রাশি", "नाम / राशि"), subject_name + (f" ({focus_sign.get('sign_name')})" if focus_sign else "")),
        (t3(norm, "Date and weekday", "তারিখ ও বার", "तिथि व वार"), say(f"{date} | {data.get('day_of_week', '')} ({_planet(data.get('vara_lord'), norm)})")),
        (
            t3(norm, "Moon and Sun", "চন্দ্র ও সূর্য", "चंद्र व सूर्य"),
            say(f"{_planet('Moon', norm)}: {data.get('moon_sign', '')} ({data.get('moon_degree', '')}) | {_planet('Sun', norm)}: {data.get('sun_sign', '')}"),
        ),
        (
            t3(norm, "Panchang", "পঞ্চাঙ্গ", "पंचांग"),
            say(f"{panchang.get('tithi', '')} | {panchang.get('nakshatra', '')} ({t3(norm, 'quarter', 'পাদ', 'पाद')} {panchang.get('nakshatra_pada', '')}) | {panchang.get('yoga', '')}"),
        ),
        (
            t3(norm, "Sunrise / sunset", "সূর্যোদয় / সূর্যাস্ত", "सूर्योदय / सूर्यास्त"),
            say(
                f"{panchang.get('sunrise', '')} / {panchang.get('sunset', '')} | "
                f"{t3(norm, 'Rahu Kaal', 'রাহুকাল', 'राहुकाल')}: {panchang.get('rahu_kaal', '')} | "
                f"{t3(norm, 'Abhijit', 'অভিজিৎ', 'अभिजीत')}: {panchang.get('abhijit_muhurat', '')}"
            ),
        ),
    ]
    if focus_sign:
        meta_rows.append((
            t3(norm, "Score and lucky signs", "স্কোর ও শুভ তথ্য", "अंक व शुभ विवरण"),
            say(
                f"{focus_sign.get('overall_score', 0)}/100 ({focus_sign.get('gochar_verdict', '')}) | "
                f"{t3(norm, 'number', 'সংখ্যা', 'अंक')} {focus_sign.get('lucky_number', '')}, "
                f"{focus_sign.get('lucky_color', '')}, {focus_sign.get('favorable_direction', '')}"
            ),
        ))
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=154)

    if focus_sign:
        chart_planets = [
            (str(m.get("planet")), int(m["house_from_moon"]), bool(m.get("is_retrograde")))
            for m in focus_sign.get("multi_planet_gochar") or []
            if isinstance(m, dict) and m.get("house_from_moon")
        ] or [("Moon", int(focus_sign.get("transit_house") or 1), False)]
        name = focus_sign.get("sign_name")
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN, next_y, MARGIN + 225, next_y + 235),
            asc_sign=int(focus_sign.get("sign_index") or 0) + 1,
            planets=chart_planets,
            title=t3(norm, f"Today's planets from {name}", f"{name} রাশি থেকে আজকের গ্রহ", f"{name} राशि से आज के ग्रह"),
        )
        summary_html = (
            f"<div class='box'><h3>{safe_esc(t3(norm, 'The day in short', 'এক নজরে দিন', 'एक नज़र में दिन'), norm)}</h3>"
            f"<p><b>{safe_esc(focus_sign.get('gochar_verdict'), norm)}</b> ({say(focus_sign.get('overall_score', 0))}%)</p>"
            f"<p style='margin-top:4pt;'>{safe_esc(say(focus_sign.get('summary')), norm)}</p>"
            f"<p style='margin-top:4pt;'><b>{safe_esc(t3(norm, 'Lucky time', 'শুভ সময়', 'शुभ समय'), norm)}:</b> {safe_esc(say(focus_sign.get('lucky_time')), norm)}</p>"
            f"<p><b>{safe_esc(t3(norm, 'Mantra', 'মন্ত্র', 'मंत्र'), norm)}:</b> {safe_esc(mantra_text(focus_sign.get('beej_mantra'), norm), norm)}</p></div>"
        )
        pdf.html_box(batch, pymupdf.Rect(MARGIN + 238, next_y, A4.width - MARGIN, next_y + 235), summary_html)
    batch.flush()

    parts: list[str] = []

    # The reader's own birth details speak only for the reader's own sign
    is_own = focus_sign is None or focus_sign.get("is_own_sign", True)
    profile = (data.get("personalized_profile") or {}) if is_own else {}
    if isinstance(profile, dict) and profile.get("birth_nakshatra_name"):
        tara = profile.get("tara_bala") or {}
        rows = [
            (
                t3(norm, "Birth star", "জন্মনক্ষত্র", "जन्म नक्षत्र"),
                say(f"{pick_lang(profile, 'birth_nakshatra_name', norm)} | {t3(norm, 'lord', 'অধিপতি', 'स्वामी')}: {_planet(profile.get('birth_nakshatra_lord'), norm)}"),
            ),
            (
                t3(norm, "Tara today", "আজকের তারা", "आज की तारा"),
                say(f"{pick_lang(tara, 'tara_name', norm)} ({tara.get('score_percent', 0)}%) — {pick_lang(tara, 'verdict', norm)}. {pick_lang(tara, 'guidance', norm)}"),
            ),
            (t3(norm, "Running Dasha", "চলমান দশা", "वर्तमान दशा"), say(profile.get("running_dasha_lord_transit"))),
            (t3(norm, "Mantra of the star", "নক্ষত্রের মন্ত্র", "नक्षत्र मंत्र"), mantra_text(profile.get("beej_mantra"), norm)),
        ]
        parts.append(kv_box(t3(norm, "From your birth chart", "আপনার জন্মছক থেকে", "आपकी जन्मकुंडली से"), rows, norm))
        events = [
            (say(e.get("link") if "→" in str(e.get("link")) else e.get("type")), say(e.get("description")))
            for e in profile.get("bnn_daily_triggers") or []
            if isinstance(e, dict)
        ]
        parts.append(kv_box(t3(norm, "What today's planets touch in your chart", "আজকের গ্রহ আপনার ছকে যা স্পর্শ করছে", "आज के ग्रह आपकी कुंडली में क्या छू रहे हैं"), events, norm))

    dual = (data.get("dual_transit") or {}) if is_own else {}
    if isinstance(dual, dict) and dual.get("lagna_sign_name"):
        parts.append(kv_box(
            t3(norm, "Moon and Lagna together", "চন্দ্র ও লগ্ন একসঙ্গে", "चंद्र और लग्न साथ"),
            [
                (t3(norm, "Mind (Moon)", "মন (চন্দ্র)", "मन (चंद्र)"), pick_lang(dual, "emotional_outlook", norm)),
                (t3(norm, "Events (Lagna)", "ঘটনা (লগ্ন)", "घटनाएँ (लग्न)"), pick_lang(dual, "physical_event_outlook", norm)),
                (t3(norm, "Together", "একসঙ্গে", "साथ में"), say(f"{dual.get('dual_harmony_score', 0)}% — {pick_lang(dual, 'synthesis_verdict', norm)}")),
            ],
            norm,
        ))

    domains = (
        ("career", t3(norm, "Work", "কর্ম", "कार्य")),
        ("finance", t3(norm, "Money", "অর্থ", "धन")),
        ("love", t3(norm, "Love and family", "প্রেম ও পরিবার", "प्रेम व परिवार")),
        ("health", t3(norm, "Health", "স্বাস্থ্য", "स्वास्थ्य")),
    )
    for s in [focus_sign] if focus_sign else signs:
        parts.append(
            f"<h2>{safe_esc(s.get('sign_name'), norm)} ({safe_esc(say(s.get('transit_house_name')), norm)} — {say(s.get('overall_score', 0))}%)</h2>"
            + table(
                [t3(norm, "Area", "ক্ষেত্র", "क्षेत्र"), t3(norm, "Score", "স্কোর", "अंक"), t3(norm, "Forecast", "ফলাফল", "फल")],
                [[label, f"{say(s.get(f'{key}_score', 0))}%", safe_esc(say(s.get(f"{key}_prediction")), norm)] for key, label in domains],
            )
        )
        if not focus_sign:
            continue

        extra: list[tuple[str, str]] = []
        strength = s.get("ashtakavarga") or {}
        if strength.get("is_natal_chart_based"):
            extra.append((
                t3(norm, "Ashtakavarga (your chart)", "অষ্টকবর্গ (আপনার ছক)", "अष्टकवर्ग (आपकी कुंडली)"),
                say(f"{strength.get('sarvashtakavarga_points')}/56, {_planet('Moon', norm)} {strength.get('moon_bhinnashtakavarga_points')}/8 — {pick_lang(strength, 'strength_grade', norm)}"),
            ))
        for flag, key, label in (
            ("vedha_active", "vedha_description", t3(norm, "Vedha (obstruction)", "বেধ (বাধা)", "वेध (बाधा)")),
            ("is_chandrashtama", "chandrashtama_advice", t3(norm, "Chandrashtama", "চন্দ্রাষ্টম", "चंद्राष्टम")),
            (None, "sade_sati_status", _planet("Saturn", norm)),
            (None, "guru_gochar_verdict", _planet("Jupiter", norm)),
            (None, "transit_nakshatra_insight", t3(norm, "Star of the day", "দিনের নক্ষত্র", "दिन का नक्षत्र")),
            (None, "siddh_sutra_note", t3(norm, "Siddh Sutra", "সিদ্ধ সূত্র", "सिद्ध सूत्र")),
            (None, "remedy", t3(norm, "Remedy", "প্রতিকার", "उपाय")),
            (None, "charity_dana", t3(norm, "Charity", "দান", "दान")),
        ):
            if s.get(key) and (flag is None or s.get(flag)):
                extra.append((label, say(s[key])))
        parts.append(kv_box(t3(norm, "Alerts and remedies", "সতর্কতা ও প্রতিকার", "सावधानी व उपाय"), extra, norm))

        planet_rows = [
            [
                safe_esc(m.get("planet_local") or _planet(m.get("planet"), norm), norm),
                safe_esc(m.get("sign_local"), norm),
                safe_esc(say(m.get("house_from_moon")), norm),
                f"<span class='{tone_class(str(m.get('status') or ''))}'>{safe_esc(say(m.get('note')), norm)}</span>",
            ]
            for m in s.get("multi_planet_gochar") or []
            if isinstance(m, dict)
        ]
        if planet_rows:
            parts.append(
                f"<h2>{safe_esc(t3(norm, 'All nine planets today', 'আজকের নয় গ্রহ', 'आज के नौ ग्रह'), norm)}</h2>"
                + table(
                    [t3(norm, "Planet", "গ্রহ", "ग्रह"), t3(norm, "Sign", "রাশি", "राशि"), t3(norm, "House", "ভাব", "भाव"), t3(norm, "Effect", "ফল", "फल")],
                    planet_rows,
                )
            )

        attributes = _sign_attributes(s.get("client_classifications") or {}, norm)
        if attributes:
            parts.append(
                f"<h2>{safe_esc(t3(norm, 'The nature of the sign', 'রাশির গুণাবলী', 'राशि के गुण'), norm)}</h2>"
                + table([t3(norm, "Quality", "গুণ", "गुण"), t3(norm, "Meaning", "অর্থ", "अर्थ")], attributes)
            )

    hours = [b for b in data.get("biorhythm_timeline") or [] if isinstance(b, dict)]
    if hours:
        parts.append(
            f"<h2>{safe_esc(t3(norm, 'The day hour by hour', 'ঘণ্টা ধরে দিন', 'घंटे के अनुसार दिन'), norm)}</h2>"
            + table(
                [t3(norm, "Time", "সময়", "समय"), t3(norm, "Hora lord", "হোরাপতি", "होरा स्वामी"), t3(norm, "Energy", "শক্তি", "ऊर्जा"), t3(norm, "Guidance", "পরামর্শ", "सुझाव")],
                [
                    [safe_esc(say(b.get("time_label")), norm), safe_esc(_planet(b.get("dominant_graha"), norm), norm), f"<b>{say(b.get('energy_score', 0))}%</b>", safe_esc(pick_lang(b, "status", norm), norm)]
                    for b in hours[:24]
                ],
            )
        )

    if parts:
        pdf.story("".join(parts))
    return pdf.finish(say(f"DivinLink {title} | {date}"))


def generate_gochar_pdf(
    data: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build complete A4 Gochar (Natal vs Live Transit) PDF supporting both full & quick live modes."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    is_full = "natal_asc_sign" in data

    asc1 = int(data.get("natal_asc_sign") or data.get("rashi") or 1)
    moon1 = int(data.get("natal_moon_sign") or data.get("rashi") or 1)
    lagna_name = pick_lang(data, "natal_asc_name", norm) or pick_lang(data, "rashi_name", norm) or f"Sign {asc1}"
    moon_name = pick_lang(data, "natal_moon_name", norm) or pick_lang(data, "rashi_name", norm) or f"Sign {moon1}"

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK VEDIC GOCHAR (PLANETARY TRANSIT) DOSSIER",
        t3(norm, f"Gochar Transit Analysis — {subject_name}", f"বৈদিক গোচর ও গ্রহ স্থানান্তর রিপোর্ট — {subject_name}", f"वैदिक गोचर एवं ग्रह संचरण रिपोर्ट — {subject_name}"),
        t3(
            norm,
            "Phaladeepika Vedha, BPHS 337-Bindu Ashtakavarga, Degree Sade Sati, BNN Triggers & Ingresses",
            "ফলদীপিকা বেধ, ৩৩৭-বিন্দু অষ্টকবর্গ, ডিগ্রি সাড়ে সাতি, BNN জীবন-সংকেত ও রাশি পরিবর্তন",
            "फलदीपिका वेध, 337-बिंदु अष्टकवर्ग, डिग्री साढ़ेसाती, BNN संकेत व राशि परिवर्तन",
        ),
    )

    sat = data.get("saturn_status") or {}
    sat_lbl = pick_lang(sat, "label", norm) if isinstance(sat, dict) else "—"
    meta_rows = [
        (t3(norm, "Native", "জাতক/জাতিকা", "जातक"), subject_name),
        (t3(norm, "Transit Instant", "গোচর তারিখ ও সময়", "गोचर तिथि व समय"), f"{data.get('local_at', data.get('at', ''))} ({data.get('timezone_name', 'Asia/Kolkata')})"),
        (t3(norm, "Janma Lagna / Moon Sign", "জন্ম লগ্ন ও চন্দ্র রাশি", "जन्म लग्न व चंद्र राशि"), f"Lagna: {lagna_name} | Moon: {moon_name}"),
        (t3(norm, "Saturn Sade Sati / Dhaiya", "শনির সাড়ে সাতি / ঢাইয়া", "शनि साढ़ेसाती / ढैय्या"), f"{sat_lbl} {sat.get('degree_note', '') if isinstance(sat, dict) else ''}".strip()),
        (t3(norm, "Ayanamsa & Score", "অয়নাংশ ও স্কোর", "अयनांश व स्कोर"), f"{data.get('ayanamsa', 'lahiri')} | " + (f"{data.get('overall_score')}/100 (Fav:{data.get('favourable_count', 0)}, Obs:{data.get('obstructed_count', 0)}, Unfav:{data.get('unfavourable_count', 0)})" if is_full else "Live Moon Gochar")),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=138)

    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    if is_full:
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN, next_y, MARGIN + chart_w, next_y + chart_w + 18),
            asc_sign=asc1,
            planets=extract_chart_planets(data.get("gochar_lagna_planets") or [], asc_sign_1_based=asc1),
            title=t3(norm, f"Gochar from Lagna ({lagna_name})", f"লগ্ন সাপেক্ষে গোচর ({lagna_name})", f"लग्न से गोचर ({lagna_name})"),
        )
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN + chart_w + 16, next_y, A4.width - MARGIN, next_y + chart_w + 18),
            asc_sign=moon1,
            planets=extract_chart_planets(data.get("gochar_moon_planets") or [], asc_sign_1_based=moon1),
            title=t3(norm, f"Gochar from Moon ({moon_name})", f"চন্দ্র সাপেক্ষে গোচর ({moon_name})", f"चंद्र से गोचर ({moon_name})"),
        )
    else:
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN, next_y, MARGIN + chart_w, next_y + chart_w + 18),
            asc_sign=moon1,
            planets=extract_chart_planets(data.get("chart_planets") or [], asc_sign_1_based=moon1),
            title=t3(norm, f"Live Gochar Chart ({moon_name})", f"বর্তমান গোচর ছক ({moon_name})", f"लाइव गोचर चक्र ({moon_name})"),
        )
        sum_box = (
            f"<div class='box'><h3>{safe_esc(t3(norm, 'Chandrashtama & Tara Bala', 'চন্দ্রাষ্টম ও তারাবল', 'चंद्राष्टम व ताराबल'), norm)}</h3>"
            f"<p>{safe_esc((data.get('tara_bala') or {}).get('guidance') or '', norm)}</p>"
            f"<p style='margin-top:4pt;'>{safe_esc(data.get('chandrashtama_note') or '', norm)}</p></div>"
        )
        pdf.html_box(batch, pymupdf.Rect(MARGIN + chart_w + 16, next_y, A4.width - MARGIN, next_y + 220), sum_box)
    batch.flush()

    parts: list[str] = []

    if is_full and (data.get("summary_en") or data.get("summary_bn") or data.get("summary_hi")):
        parts.append(
            kv_box(
                t3(norm, "Transit Synthesis Summary", "সার্বিক গোচর ফলাদেশ", "समग्र गोचर सारांश"),
                [("Overview", pick_lang(data, "summary", norm))],
                norm,
            )
        )

    # 1. All 9 Planetary Transits
    g_planets = data.get("planets") or []
    if g_planets:
        gp_rows = []
        for p in g_planets:
            if not isinstance(p, dict):
                continue
            pname = pick_lang(p, "name", norm)
            flags = []
            if p.get("is_retrograde"):
                flags.append("R")
            if p.get("is_combust"):
                flags.append("C")
            sign_lbl = pick_lang(p, "sign", norm)
            nak_lbl = pick_lang(p, "nakshatra", norm)
            houses_str = (
                f"L:H{p.get('house_from_lagna')} / M:H{p.get('house_from_moon')}"
                if p.get("house_from_lagna")
                else f"M:H{p.get('house_from_rashi', '-')}"
            )
            vedha_str = ", ".join(p.get("vedha_by_local") or p.get("vedha_by") or [])
            res_lbl = str(p.get("result") or "neutral")
            bav_str = f" | BAV: {p['bav_bindus']}/8" if p.get("bav_bindus") is not None else ""
            gp_rows.append([
                f"<b>{safe_esc(pname, norm)}</b>" + (f" ({','.join(flags)})" if flags else ""),
                safe_esc(f"{sign_lbl} {p.get('dms_in_sign', '')} | {nak_lbl} P{p.get('nakshatra_pada', '')}", norm),
                safe_esc(f"{houses_str}{bav_str}", norm),
                f"<span class='{tone_class(res_lbl)}'>{safe_esc(res_lbl.upper(), norm)}</span>" + (f"<br/><span class='small'>Vedha: {safe_esc(vedha_str, norm)}</span>" if vedha_str else ""),
                safe_esc(pick_lang(p, "effect", norm), norm),
            ])
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. 9-Planet Gochar, Vedha & Ashtakavarga Breakdown', '১. নবগ্রহ গোচর, বেধ ও অষ্টকবর্গ ফল', '1. नवग्रह गोचर, वेध व अष्टकवर्ग फल'), norm)}</h2>"
            + table(["Planet", "Sign & Nakshatra", "House / BAV", "Verdict & Vedha", "Interpretation"], gp_rows)
        )

    # 2. Ashtakavarga SAV/BAV Matrix
    bav_table = data.get("bav_table") or []
    if bav_table:
        b_rows = [
            [
                safe_esc(b.get("planet_local") or b.get("planet"), norm),
                " ".join(str(x) for x in (b.get("bindus") or [])),
                str(b.get("total_bindus", 0)),
                str(b.get("shodhya_pinda", 0)),
            ]
            for b in bav_table if isinstance(b, dict)
        ]
        if data.get("sarvashtakavarga"):
            sav_str = " ".join(str(x) for x in data["sarvashtakavarga"])
            b_rows.append(["<b>SAV Total (12 Signs)</b>", sav_str, str(sum(data["sarvashtakavarga"])), str(data.get("total_shodhya_pinda", 0))])
        parts.append(
            f"<h2>{safe_esc(t3(norm, '2. Parashari BAV & Sarvashtakavarga Bindus (1-12 Signs)', '২. ভিন্নাষ্টকবর্গ ও সর্বাষ্টকবর্গ বিন্দু সারণি', '2. भिन्नाष्टकवर्ग एवं सर्वाष्टकवर्ग बिंदु तालिका'), norm)}</h2>"
            + table(["Planet", "12 Sign Bindus (Aries -> Pisces)", "Total", "Shodhya Pinda"], b_rows)
        )

    # 3. Dasha x Gochar Synergy & Sade Sati Date Spans
    dgs = data.get("dasha_gochar_synergy") or {}
    if isinstance(dgs, dict) and dgs.get("verdict_summary"):
        parts.append(
            kv_box(
                t3(norm, "3. Dasha-Gochar Synergy", "৩. দশা ও গোচর সমন্বয়", "3. दशा-गोचर समन्वय"),
                [
                    ("Active Lords", f"MD: {dgs.get('mahadasha_lord_local') or dgs.get('mahadasha_lord', '')} | AD: {dgs.get('antardasha_lord_local') or dgs.get('antardasha_lord', '')}"),
                    ("Synergy Score", f"{dgs.get('synergy_score', 50)}/100 ({dgs.get('quadrant_label', '')})"),
                    ("Verdict", str(dgs.get("verdict_summary") or "")),
                ],
                norm,
            )
        )

    sp = data.get("saturn_periods") or {}
    if isinstance(sp, dict) and sp:
        sp_rows = []
        for cat, spans in sp.items():
            for span in (spans or [])[:4]:
                if not isinstance(span, dict):
                    continue
                phases_txt = " | ".join(
                    f"{ph.get('phase_label', '')}: {ph.get('start_local', ph.get('start', ''))} -> {ph.get('end_local', ph.get('end', ''))}"
                    for ph in (span.get("phases") or []) if isinstance(ph, dict)
                )
                sp_rows.append([safe_esc(cat.replace("_", " ").title(), norm), f"{span.get('start_local', span.get('start', ''))} -> {span.get('end_local', span.get('end', ''))}", safe_esc(phases_txt, norm)])
        if sp_rows:
            parts.append(
                f"<h2>{safe_esc(t3(norm, '4. Sade Sati & Dhaiya Phase Schedule', '৪. সাড়ে সাতি ও ঢাইয়ার সময়সূচি', '4. साढ़ेसाती व ढैय्या समय सारणी'), norm)}</h2>"
                + table(["Cycle", "Overall Window", "Phase Details"], sp_rows)
            )

    # 4. BNN Insights, Event Triggers & Upcoming Ingresses
    bnn_ins = data.get("bnn_insights") or []
    if bnn_ins:
        bi_rows = [
            [safe_esc(b.get("domain"), norm), f"<b>{safe_esc(b.get('title'), norm)}</b><br/><span class='small'>{safe_esc(b.get('highlight'), norm)}</span>", safe_esc(b.get("detail"), norm)]
            for b in bnn_ins if isinstance(b, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '5. Bhrigu Nandi Nadi (BNN) Transit Syntheses', '৫. ভৃগু নন্দী নাড়ী (BNN) গোচর ফল', '5. भृगु नंदी नाड़ी (BNN) गोचर फल'), norm)}</h2>"
            + table(["Domain", "BNN Trigger", "Analysis"], bi_rows)
        )

    ing = data.get("ingresses") or []
    if ing:
        in_rows = [
            [
                safe_esc(pick_lang(i, "planet", norm), norm),
                safe_esc(i.get("local_date") or i.get("at"), norm),
                safe_esc(pick_lang(i, "to_sign_name", norm) or pick_lang(i, "to_sign", norm), norm),
                f"<span class='{tone_class('good' if i.get('favourable') else 'bad')}'>{'Favorable' if i.get('favourable') else 'Caution'}</span>" + (f" | {safe_esc(pick_lang(i, 'murti', norm), norm)}" if i.get("murti") else ""),
            ]
            for i in ing[:16] if isinstance(i, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '6. Upcoming Major Planetary Ingresses', '৬. আসন্ন গ্রহ রাশি পরিবর্তন (গোচর সূচি)', '6. आगामी ग्रह राशि परिवर्तन'), norm)}</h2>"
            + table(["Planet", "Date", "Entering Sign", "Nature & Murti"], in_rows)
        )

    rems = data.get("remedies") or []
    if rems:
        r_rows = [
            [f"<b>{safe_esc(r.get('title'), norm)}</b><br/><span class='small'>{safe_esc(r.get('trigger'), norm)}</span>", safe_esc(r.get("remedy"), norm), safe_esc(r.get("vastu_tip"), norm)]
            for r in rems if isinstance(r, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '7. Transit Remedies & Vastu Alignment', '৭. গোচর প্রতিকার ও বাস্তু পরামর্শ', '7. गोचर उपाय एवं वास्तु सुझाव'), norm)}</h2>"
            + table(["Trigger", "Remedy", "Vastu Tip"], r_rows)
        )

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Gochar | {subject_name} | Phaladeepika Vedha & Ashtakavarga Engine",
        f"DivinLink গোচর | {subject_name} | ফলদীপিকা বেধ ও অষ্টকবর্গ ইঞ্জিন",
        f"DivinLink गोचर | {subject_name} | फलदीपिका वेध व अष्टकवर्ग इंजन",
    )
    return pdf.finish(footer)
