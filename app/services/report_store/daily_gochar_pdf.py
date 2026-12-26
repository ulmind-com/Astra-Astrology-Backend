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


_RESULTS = {
    "favourable": ("Favourable", "শুভ", "शुभ"),
    "obstructed": ("Blocked", "বাধাপ্রাপ্ত", "बाधित"),
    "unfavourable": ("Take care", "সাবধান", "सावधान"),
}
_SATURN_CYCLES = {
    "sade_sati": ("Sade Sati", "সাড়ে সাতি", "साढ़े साती"),
    "kantaka_dhaiya": ("Kantaka Dhaiya", "কণ্টক ঢাইয়া", "कंटक ढैया"),
    "ashtama_dhaiya": ("Ashtama Dhaiya", "অষ্টম ঢাইয়া", "अष्टम ढैया"),
}
_DOMAINS = {
    "property": ("Property", "সম্পত্তি", "संपत्ति"),
    "foreign": ("Travel abroad", "বিদেশ", "विदेश"),
    "marriage": ("Marriage", "দাম্পত্য", "दांपत्य"),
    "childbirth": ("Children", "সন্তান", "संतान"),
}
_AYANAMSAS = {
    "lahiri": ("Lahiri", "লাহিড়ী", "लाहिरी"),
    "krishnamurti": ("Krishnamurti (KP)", "কৃষ্ণমূর্তি (কেপি)", "कृष्णमूर्ति (केपी)"),
    "bv_raman": ("B. V. Raman", "বি. ভি. রমন", "बी. वी. रमन"),
    "raman": ("B. V. Raman", "বি. ভি. রমন", "बी. वी. रमन"),
    "yukteshwar": ("Yukteshwar", "যুক্তেশ্বর", "युक्तेश्वर"),
    "suryasiddhanta": ("Surya Siddhanta", "সূর্য সিদ্ধান্ত", "सूर्य सिद्धांत"),
    "true_pushya": ("True Pushya", "ট্রু পুষ্যা", "ट्रू पुष्य"),
}


def generate_gochar_pdf(
    data: dict[str, Any],
    *,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build complete A4 Gochar (Natal vs Live Transit) PDF supporting both full & quick live modes."""
    from app.services.astrology.gochar import SIGNS_BN, SIGNS_EN, SIGNS_HI, house_name

    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    is_full = "natal_asc_sign" in data
    rashi = data.get("rashi")
    signs = {"bn": SIGNS_BN, "hi": SIGNS_HI}.get(norm, SIGNS_EN)

    def w(en: str, bn: str, hi: str) -> str:
        return t3(norm, en, bn, hi)

    def say(text: Any) -> str:
        """Text for a cell, with the numbers in the reader's digits."""
        return safe_esc(local_times(text, norm), norm)

    def day(raw: Any) -> str:
        """An ISO day, with or without a time, as 26-12-2026."""
        text = str(raw or "")[:10]
        try:
            return datetime.strptime(text, "%Y-%m-%d").strftime("%d-%m-%Y")
        except ValueError:
            return text

    def items(key: str) -> list[dict[str, Any]]:
        return [x for x in data.get(key) or [] if isinstance(x, dict)]

    def heading(text: str) -> str:
        return f"<h2>{safe_esc(text, norm)}</h2>"

    def head(*cells: str) -> list[str]:
        return list(cells)  # `table` escapes them

    asc1 = int(data.get("natal_asc_sign") or rashi or 1)
    moon1 = int(data.get("natal_moon_sign") or rashi or 1)
    lagna_name, moon_name = signs[asc1 - 1], signs[moon1 - 1]

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK GOCHAR",
        w(f"Planetary transits: {subject_name}", f"গ্রহের গোচর: {subject_name}", f"ग्रहों का गोचर: {subject_name}"),
        w(
            "Where the nine planets are now, and what they mean for your sign",
            "নয় গ্রহ এখন কোথায়, আর আপনার রাশির জন্য তার অর্থ কী",
            "नौ ग्रह अभी कहाँ हैं, और आपकी राशि के लिए इसका क्या अर्थ है",
        ),
    )

    sat = data.get("saturn_status") if isinstance(data.get("saturn_status"), dict) else {}
    moment = str(data.get("local_at") or data.get("at") or "")
    clock = moment[11:16]
    if clock:
        clock = datetime.strptime(clock, "%H:%M").strftime("%I:%M %p").lstrip("0")
    ayanamsa = str(data.get("ayanamsa") or "lahiri")
    meta_rows = [
        (w("For", "কার জন্য", "किसके लिए"), subject_name),
        (
            w("Moment of the sky", "আকাশের সময়", "आकाश का समय"),
            local_times(f"{day(moment)} {clock}", norm) + f" ({data.get('timezone_name') or 'Asia/Kolkata'})",
        ),
        (
            w("Birth signs", "জন্মের রাশি", "जन्म की राशि"),
            w(f"Lagna: {lagna_name} | Moon: {moon_name}", f"লগ্ন: {lagna_name} | চন্দ্র: {moon_name}", f"लग्न: {lagna_name} | चंद्र: {moon_name}")
            if is_full
            else moon_name
            if rashi
            else w("None chosen", "রাশি বাছা হয়নি", "राशि नहीं चुनी गई"),
        ),
    ]
    if sat:
        meta_rows.append((
            w("Saturn from your Moon", "চন্দ্র থেকে শনি", "चंद्र से शनि"),
            local_times(f"{pick_lang(sat, 'label', norm)}. {sat.get('degree_note') or ''}", norm).strip(),
        ))
    if is_full:
        counts = [data.get(k) or 0 for k in ("favourable_count", "obstructed_count", "unfavourable_count")]
        meta_rows.append((
            w("Score", "স্কোর", "स्कोर"),
            local_times(
                f"{data.get('overall_score')}/100 | "
                + w(
                    f"{counts[0]} favourable, {counts[1]} blocked, {counts[2]} to be careful with",
                    f"শুভ {counts[0]}, বাধাপ্রাপ্ত {counts[1]}, সাবধান {counts[2]}",
                    f"शुभ {counts[0]}, बाधित {counts[1]}, सावधान {counts[2]}",
                ),
                norm,
            ),
        ))
    meta_rows.append((w("Ayanamsa", "অয়নাংশ", "अयनांश"), w(*_AYANAMSAS.get(ayanamsa, (ayanamsa,) * 3))))
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=138)

    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    if is_full:
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN, next_y, MARGIN + chart_w, next_y + chart_w + 18),
            asc_sign=asc1,
            planets=extract_chart_planets(data.get("gochar_lagna_planets") or [], asc_sign_1_based=asc1),
            title=w(f"From the Lagna ({lagna_name})", f"লগ্ন থেকে ({lagna_name})", f"लग्न से ({lagna_name})"),
        )
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN + chart_w + 16, next_y, A4.width - MARGIN, next_y + chart_w + 18),
            asc_sign=moon1,
            planets=extract_chart_planets(data.get("gochar_moon_planets") or [], asc_sign_1_based=moon1),
            title=w(f"From the Moon ({moon_name})", f"চন্দ্র থেকে ({moon_name})", f"चंद्र से ({moon_name})"),
        )
    else:
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN, next_y, MARGIN + chart_w, next_y + chart_w + 18),
            asc_sign=moon1,
            planets=extract_chart_planets(data.get("chart_planets") or [], asc_sign_1_based=moon1),
            title=w(f"The sky from {moon_name}", f"{moon_name} থেকে আকাশ", f"{moon_name} से आकाश"),
        )
        tara = data.get("tara_bala") if isinstance(data.get("tara_bala"), dict) else {}
        lines: list[str] = []
        if tara:
            lines.append(f"<b>{say(tara.get('tara_name'))}</b> ({say(tara.get('birth_nakshatra_name'))} → {say(tara.get('current_moon_nakshatra_name'))})")
            lines.append(say(tara.get("guidance")))
        if data.get("chandrashtama_note"):
            lines.append(say(data["chandrashtama_note"]))
        elif data.get("next_chandrashtama_start"):
            lines.append(
                safe_esc(w("Next Chandrashtama", "পরের চন্দ্রাষ্টম", "अगला चंद्राष्टम"), norm)
                + f": {say(day(data['next_chandrashtama_start']))} – {say(day(data.get('next_chandrashtama_end')))}"
            )
        if lines:
            box = (
                f"<div class='box'><h3>{safe_esc(w('Moon and your star', 'চন্দ্র ও আপনার নক্ষত্র', 'चंद्र और आपका नक्षत्र'), norm)}</h3>"
                + "".join(f"<p style='margin-top:4pt;'>{x}</p>" for x in lines if x)
                + "</div>"
            )
            pdf.html_box(batch, pymupdf.Rect(MARGIN + chart_w + 16, next_y, A4.width - MARGIN, next_y + 220), box)
    batch.flush()

    parts: list[str] = []
    if is_full and pick_lang(data, "summary", norm):
        parts.append(kv_box(w("In short", "সংক্ষেপে", "संक्षेप में"), [(w("Now", "এখন", "अभी"), local_times(pick_lang(data, "summary", norm), norm))], norm))

    # The nine planets
    rows: list[list[str]] = []
    for p in items("planets"):
        flags = [
            text
            for on, text in (
                (p.get("is_retrograde") and p.get("name") not in ("Rahu", "Ketu"), w("retrograde", "বক্রী", "वक्री")),
                (p.get("is_combust"), w("combust", "অস্ত", "अस्त")),
            )
            if on
        ]
        houses = []
        if p.get("house_from_lagna"):
            houses.append(w("Lagna", "লগ্ন", "लग्न") + ": " + house_name(int(p["house_from_lagna"]), norm))
        from_moon = p.get("house_from_moon") or p.get("house_from_rashi")
        if from_moon:
            houses.append(w("Moon", "চন্দ্র", "चंद्र") + ": " + house_name(int(from_moon), norm))
        if p.get("bav_bindus") is not None:
            houses.append(w("Points", "বিন্দু", "बिंदु") + f": {p['bav_bindus']}/8")
        vedha = ", ".join(p.get("vedha_by_local") or p.get("vedha_by") or [])
        result = str(p.get("result") or "")
        row = [
            f"<b>{safe_esc(pick_lang(p, 'name', norm), norm)}</b>" + (f"<br/><span class='small'>{safe_esc(', '.join(flags), norm)}</span>" if flags else ""),
            say(f"{pick_lang(p, 'sign', norm)} {p.get('dms_in_sign') or ''}")
            + f"<br/><span class='small'>{say(pick_lang(p, 'nakshatra', norm))}, {say(w('pada', 'পাদ', 'पाद'))} {say(p.get('nakshatra_pada') or '')}</span>",
        ]
        if result:
            row += [
                "<br/>".join(say(h) for h in houses),
                f"<span class='{tone_class(result)}'>{safe_esc(w(*_RESULTS.get(result, (result,) * 3)), norm)}</span>"
                + (f"<br/><span class='small'>{safe_esc(w('Vedha', 'বেধ', 'वेध'), norm)}: {safe_esc(vedha, norm)}</span>" if vedha else ""),
                say(pick_lang(p, "effect", norm)),
            ]
        else:
            row += [say(pick_lang(p, "dignity", norm)), say(pick_lang(p, "nakshatra_lord", norm)), say(f"{float(p.get('speed_deg_per_day') or 0):.2f}°")]
        rows.append(row)
    if rows:
        judged = any(p.get("result") for p in items("planets"))
        columns = (
            head(w("Planet", "গ্রহ", "ग्रह"), w("Sign and star", "রাশি ও নক্ষত্র", "राशि व नक्षत्र"), w("House", "ভাব", "भाव"), w("Result", "ফল", "फल"), w("What it means", "অর্থ", "अर्थ"))
            if judged
            else head(w("Planet", "গ্রহ", "ग्रह"), w("Sign and star", "রাশি ও নক্ষত্র", "राशि व नक्षत्र"), w("Dignity", "অবস্থা", "स्थिति"), w("Star lord", "নক্ষত্রপতি", "नक्षत्र स्वामी"), w("Motion a day", "দিনে গতি", "प्रतिदिन गति"))
        )
        parts.append(heading(w("The nine planets now", "এখন নয় গ্রহ", "अभी नौ ग्रह")) + table(columns, rows))

    # Ashtakavarga
    if items("bav_table"):
        rows = [
            [say(b.get("planet_local") or b.get("planet")), *(say(x) for x in b.get("bindus") or []), f"<b>{say(b.get('total_bindus', 0))}</b>", say(b.get("shodhya_pinda", 0))]
            for b in items("bav_table")
        ]
        sav = data.get("sarvashtakavarga") or []
        if len(sav) == 12:
            rows.append([f"<b>{safe_esc(w('Total', 'মোট', 'कुल'), norm)}</b>", *(f"<b>{say(x)}</b>" for x in sav), f"<b>{say(sum(sav))}</b>", say(data.get("total_shodhya_pinda", 0))])
        parts.append(
            heading(w("Ashtakavarga points in each sign", "প্রতি রাশিতে অষ্টকবর্গের বিন্দু", "हर राशि में अष्टकवर्ग के बिंदु"))
            + table(head(w("Planet", "গ্রহ", "ग्रह"), *signs, w("Total", "মোট", "कुल"), w("Shodhya Pinda", "শোধ্য পিণ্ড", "शोध्य पिंड")), rows)
        )

    # Dasha with gochar
    dgs = data.get("dasha_gochar_synergy")
    if isinstance(dgs, dict) and dgs.get("verdict_summary"):
        parts.append(
            kv_box(
                w("Your dasha together with the sky", "আপনার দশা ও আকাশ একসঙ্গে", "आपकी दशा और आकाश साथ में"),
                [
                    (w("Mahadasha", "মহাদশা", "महादशा"), local_times(dgs.get("md_transit_note") or dgs.get("mahadasha_lord_local"), norm)),
                    (w("Antardasha", "অন্তর্দশা", "अंतर्दशा"), local_times(dgs.get("ad_transit_note") or dgs.get("antardasha_lord_local"), norm)),
                    (w("Score", "স্কোর", "स्कोर"), local_times(f"{dgs.get('synergy_score', 50)}/100, {dgs.get('quadrant_label') or ''}", norm)),
                    (w("Advice", "পরামর্শ", "सलाह"), local_times(dgs.get("verdict_summary"), norm)),
                ],
                norm,
            )
        )

    # Saturn's spans
    periods = data.get("saturn_periods")
    rows = []
    for cycle, spans in (periods if isinstance(periods, dict) else {}).items():
        for span in [x for x in spans or [] if isinstance(x, dict)][:4]:
            phases = "<br/>".join(
                f"{say(ph.get('phase_label'))}, {say(ph.get('sign_local'))}: {say(day(ph.get('start_local') or ph.get('start')))} – {say(day(ph.get('end_local') or ph.get('end')))}"
                for ph in span.get("phases") or [] if isinstance(ph, dict)
            )
            rows.append([
                safe_esc(w(*_SATURN_CYCLES.get(cycle, (cycle,) * 3)), norm),
                f"{say(day(span.get('start_local') or span.get('start')))} – {say(day(span.get('end_local') or span.get('end')))}",
                phases,
            ])
    if rows:
        parts.append(
            heading(w("Sade Sati and Dhaiya dates", "সাড়ে সাতি ও ঢাইয়ার তারিখ", "साढ़े साती और ढैया की तिथियाँ"))
            + table(head(w("Period", "পর্ব", "अवधि"), w("From and to", "কবে থেকে কবে", "कब से कब तक"), w("Phases", "ধাপ", "चरण")), rows)
        )

    # What the moving planets touch in the birth chart
    rows = [
        [safe_esc(w(*_DOMAINS.get(str(b.get("domain")), (str(b.get("domain") or ""),) * 3)), norm), f"<b>{say(b.get('title'))}</b><br/><span class='small'>{say(b.get('highlight'))}</span>", say(b.get("detail"))]
        for b in items("bnn_insights")
    ]
    if rows:
        parts.append(
            heading(w("Links with your birth chart", "আপনার জন্মছকের সঙ্গে যোগ", "आपकी जन्म कुंडली से संबंध"))
            + table(head(w("Area", "ক্ষেত্র", "क्षेत्र"), w("Now", "এখন", "अभी"), w("What it means", "অর্থ", "अर्थ")), rows)
        )

    # The road ahead
    rows = []
    for i in items("ingresses")[:24]:
        good = i.get("favourable")
        verdict = "" if good is None else f"<span class='{tone_class('good' if good else 'bad')}'>{safe_esc(w(*_RESULTS['favourable' if good else 'unfavourable']), norm)}</span>"
        murti = pick_lang(i, "murti", norm) if i.get("murti") else ""
        to_sign = signs[int(i["to_sign"]) - 1] if str(i.get("to_sign") or "").isdigit() else pick_lang(i, "to_sign", norm)
        rows.append([
            safe_esc(w(*_PLANETS.get(str(i.get("planet")), (str(i.get("planet") or ""),) * 3)), norm),
            say(day(i.get("local_date") or i.get("at"))),
            safe_esc(to_sign, norm) + (f"<br/><span class='small'>{safe_esc(w('going back', 'পিছিয়ে গিয়ে', 'पीछे लौटकर'), norm)}</span>" if i.get("is_retrograde") and i.get("planet") not in ("Rahu", "Ketu") else ""),
            " | ".join(x for x in (verdict, safe_esc(murti, norm)) if x),
        ])
    if rows:
        parts.append(
            heading(w("Coming sign changes", "আসন্ন রাশি পরিবর্তন", "आगामी राशि परिवर्तन"))
            + table(head(w("Planet", "গ্রহ", "ग्रह"), w("Date", "তারিখ", "तिथि"), w("Enters", "যাবে", "प्रवेश"), w("Result", "ফল", "फल")), rows)
        )
    rows = [
        [safe_esc(_planet(s.get("planet"), norm), norm), say(day(s.get("local_date"))), say(s.get("motion_label")), say(f"{pick_lang(s, 'sign', norm)} {float(s.get('degree_in_sign') or 0):.1f}°")]
        for s in items("retrograde_stations")
    ]
    if rows:
        parts.append(
            heading(w("Turning back and going forward", "বক্রী ও মার্গী হওয়ার তারিখ", "वक्री और मार्गी होने की तिथियाँ"))
            + table(head(w("Planet", "গ্রহ", "ग्रह"), w("Date", "তারিখ", "तिथि"), w("What happens", "কী হবে", "क्या होगा"), w("Where", "কোথায়", "कहाँ")), rows)
        )
    rows = [
        [safe_esc(_planet(s.get("planet"), norm), norm), say(day(s.get("local_date"))), say(pick_lang(s, "nakshatra", norm)), say(s.get("tara_name"))]
        for s in items("nakshatra_ingresses")
    ]
    if rows:
        parts.append(
            heading(w("Coming star changes", "আসন্ন নক্ষত্র পরিবর্তন", "आगामी नक्षत्र परिवर्तन"))
            + table(head(w("Planet", "গ্রহ", "ग्रह"), w("Date", "তারিখ", "तिथि"), w("Star", "নক্ষত্র", "नक्षत्र"), w("Your Tara", "আপনার তারা", "आपकी तारा")), rows)
        )

    # Five years
    rows = [
        [f"<b>{say(x.get('year'))}</b>", say(", ".join(x.get("jupiter_signs") or [])), say(", ".join(x.get("saturn_signs") or [])), say(x.get("year_summary"))]
        for x in items("bnn_yearly_timeline")
    ]
    if rows and not data.get("is_locked"):
        parts.append(
            heading(w("The next five years", "আগামী পাঁচ বছর", "अगले पाँच वर्ष"))
            + table(head(w("Year", "বছর", "वर्ष"), _planet("Jupiter", norm), _planet("Saturn", norm), w("Main themes", "মূল বিষয়", "मुख्य विषय")), rows)
        )

    rows = [
        [f"<b>{say(r.get('title'))}</b><br/><span class='small'>{say(r.get('trigger'))}</span>", say(r.get("remedy")), say(r.get("vastu_tip"))]
        for r in items("remedies")
    ]
    if rows:
        parts.append(
            heading(w("Remedies", "প্রতিকার", "उपाय"))
            + table(head(w("For", "কীসের জন্য", "किसके लिए"), w("What to do", "কী করবেন", "क्या करें"), w("At home", "ঘরে", "घर में")), rows)
        )
    rows = [[f"<b>{say(m.get('title'))}</b><br/><span class='small'>{say(m.get('trigger'))}</span>", say(m.get("guidance"))] for m in items("medical_watches")]
    if rows:
        parts.append(
            heading(w("Health care", "স্বাস্থ্যের যত্ন", "स्वास्थ्य की देखभाल"))
            + table(head(w("Watch", "খেয়াল রাখুন", "ध्यान रखें"), w("Advice", "পরামর্শ", "सलाह")), rows)
            + f"<p class='small'>{safe_esc(w('This is astrological guidance, not medical advice.', 'এটি জ্যোতিষের পরামর্শ, চিকিৎসকের পরামর্শের বিকল্প নয়।', 'यह ज्योतिषीय सलाह है, चिकित्सक की सलाह का विकल्प नहीं।'), norm)}</p>"
        )

    if parts:
        pdf.story("".join(parts))

    return pdf.finish(w(f"DivinLink Gochar | {subject_name}", f"DivinLink গোচর | {subject_name}", f"DivinLink गोचर | {subject_name}"))
