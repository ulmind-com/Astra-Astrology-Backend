"""Daily Horoscope & Gochar (Planetary Transit) A4 PDF Dossiers (EN/BN/HI)."""

from __future__ import annotations

from typing import Any

import pymupdf

from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    extract_chart_planets,
    kv_box,
    norm_lang,
    pick_lang,
    safe_esc,
    t3,
    tone_class,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, table


def generate_daily_horoscope_pdf(
    data: dict[str, Any],
    *,
    sign_index: int | None = None,
    subject_name: str = "Seeker",
    lang: str = "en",
) -> bytes:
    """Build complete A4 Daily Horoscope Dossier (selected Rashi OR all 12 Rashis + Panchang + BAV + 24h Hora)."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    panchang = data.get("panchang") or {}
    signs = data.get("signs") or []

    focus_sign: dict[str, Any] | None = None
    if sign_index is not None:
        focus_sign = next((s for s in signs if isinstance(s, dict) and s.get("sign_index") == sign_index), None)
    if focus_sign is None and len(signs) == 1 and isinstance(signs[0], dict):
        focus_sign = signs[0]

    heading = (
        f"{focus_sign.get('sign_name')} Daily Horoscope — {data.get('date', '')}"
        if focus_sign
        else t3(norm, f"Daily Vedic Rashifal — {data.get('date', '')}", f"দৈনিক বৈদিক রাশিফল — {data.get('date', '')}", f"दैनिक वैदिक राशिफल — {data.get('date', '')}")
    )

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK DAILY HOROSCOPE & PANCHANG DOSSIER",
        heading,
        t3(
            norm,
            "Ashtakavarga BAV/SAV, 9-Planet Gochar & Vedha, 24h Biorhythm, Panchang & 01.pdf Attributes",
            "অষ্টকবর্গ বিন্দু, ৯-গ্রহ গোচর ও বেধ, ২৪-ঘণ্টা বায়োরিদম, পঞ্চাঙ্গ ও রাশি গুণাবলী",
            "अष्टकवर्ग बिंदु, नवग्रह गोचर व वेध, 24-घंटे बायोरीदम, पंचांग एवं शास्त्रीय राशि गुण",
        ),
    )

    meta_rows = [
        (t3(norm, "Seeker / Rashi", "জাতক / রাশি", "जातक / राशि"), f"{subject_name}" + (f" ({focus_sign.get('sign_name')})" if focus_sign else "")),
        (t3(norm, "Date & Weekday", "তারিখ ও বার", "तिथि व वार"), f"{data.get('date', '')} | {data.get('day_of_week', '')} ({data.get('vara_lord', '')})"),
        (t3(norm, "Transit Moon & Sun", "আজকের চন্দ্র ও সূর্য", "आज का चंद्र व सूर्य"), f"Moon: {data.get('moon_sign', '')} ({data.get('moon_degree', '')}) | Sun: {data.get('sun_sign', '')}"),
        (t3(norm, "Today's Panchang", "আজকের পঞ্চাঙ্গ", "आज का पंचांग"), f"{panchang.get('tithi', '')} | {panchang.get('nakshatra', '')} (Pada {panchang.get('nakshatra_pada', '')}) | {panchang.get('yoga', '')}"),
        (t3(norm, "Sunrise & Rahu Kaal", "সূর্যোদয় ও রাহুকাল", "सूर्योदय व राहुकाल"), f"{panchang.get('sunrise', '')} / {panchang.get('sunset', '')} | Rahu: {panchang.get('rahu_kaal', '')} | Abhijit: {panchang.get('abhijit_muhurat', '')}"),
    ]
    if focus_sign:
        meta_rows.append((t3(norm, "Daily Score & Lucky", "দৈনিক স্কোর ও শুভ তথ্য", "दैनिक स्कोर व शुभ विवरण"), f"{focus_sign.get('overall_score', 0)}/100 ({focus_sign.get('gochar_verdict', '')}) | #{focus_sign.get('lucky_number', '')}, {focus_sign.get('lucky_color', '')}, {focus_sign.get('favorable_direction', '')}"))
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=154)

    if focus_sign:
        asc1 = int(focus_sign.get("sign_index") or 0) + 1
        multi_p = focus_sign.get("multi_planet_gochar") or []
        chart_planets = extract_chart_planets(multi_p, asc_sign_1_based=asc1)
        if not chart_planets:
            chart_planets = [("Moon", int(focus_sign.get("transit_house") or 1), False)]
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(MARGIN, next_y, MARGIN + 225, next_y + 235),
            asc_sign=asc1,
            planets=chart_planets,
            title=t3(norm, f"Gochar Chart from {focus_sign.get('sign_name')}", f"{focus_sign.get('sign_name')} সাপেক্ষে গোচর", f"{focus_sign.get('sign_name')} से गोचर चक्र"),
        )
        summary_html = (
            f"<div class='box'><h3>{safe_esc(t3(norm, 'Daily Executive Verdict', 'আজকের মূল ফলাফল', 'आज का मुख्य फल'), norm)}</h3>"
            f"<p><b>{safe_esc(focus_sign.get('gochar_verdict'), norm)}</b> ({focus_sign.get('overall_score', 0)}%)</p>"
            f"<p style='margin-top:4pt;'>{safe_esc(focus_sign.get('summary') or '', norm)}</p>"
            f"<p style='margin-top:4pt;'><b>Lucky Time:</b> {safe_esc(focus_sign.get('lucky_time', ''), norm)}</p>"
            f"<p><b>Mantra:</b> {safe_esc(focus_sign.get('beej_mantra', ''), norm)}</p></div>"
        )
        pdf.html_box(batch, pymupdf.Rect(MARGIN + 238, next_y, A4.width - MARGIN, next_y + 235), summary_html)
    batch.flush()

    parts: list[str] = []

    # 1. Personalized Nakshatra + Dasha + Dual Transit + Numerology Synergy
    pp = data.get("personalized_profile") or {}
    if isinstance(pp, dict) and pp.get("birth_nakshatra_name"):
        tb = pp.get("tara_bala") or {}
        pp_rows = [
            ("Birth Nakshatra", f"{pick_lang(pp, 'birth_nakshatra_name', norm)} (Pada {pp.get('birth_nakshatra_pada', 1)}) | Lord: {pp.get('birth_nakshatra_lord', '')}"),
            ("Today's Tara Bala", f"{pick_lang(tb, 'tara_name', norm)} ({tb.get('score_percent', 0)}%) — {pick_lang(tb, 'verdict', norm)}: {pick_lang(tb, 'guidance', norm)}"),
            ("Running Dasha", f"{pp.get('running_mahadasha', '')} > {pp.get('running_antardasha', '')} > {pp.get('running_pratyantardasha', '')} (Synergy: {pp.get('dasha_gochar_synergy_score', 75)}%)"),
            ("Dasha Lord Transit", str(pp.get("running_dasha_lord_transit") or "")),
            ("Beej Mantra", str(pp.get("beej_mantra") or "")),
        ]
        parts.append(kv_box(t3(norm, "1. Personalized Birth-Chart & Tara Alignment", "১. ব্যক্তিগত জন্মছক ও তারাবল সমন্বয়", "1. व्यक्तिगत जन्मकुंडली व ताराबल संरेखण"), pp_rows, norm))

    dt = data.get("dual_transit") or {}
    if isinstance(dt, dict) and dt.get("lagna_sign_name"):
        parts.append(
            kv_box(
                t3(norm, "Lagna vs Moon Dual Transit Synthesis", "লগ্ন ও চন্দ্র দ্বৈত গোচর", "लग्न व चंद्र द्वैत गोचर"),
                [
                    ("Emotional (Moon)", pick_lang(dt, "emotional_outlook", norm)),
                    ("Physical Events (Lagna)", pick_lang(dt, "physical_event_outlook", norm)),
                    ("Verdict", f"{dt.get('dual_harmony_score', 0)}% — {pick_lang(dt, 'synthesis_verdict', norm)}"),
                ],
                norm,
            )
        )

    # 2. Focused Sign Deep Breakdown OR All 12 Signs Summary
    target_signs = [focus_sign] if focus_sign else [s for s in signs if isinstance(s, dict)]
    for s in target_signs:
        s_rows = [
            [t3(norm, "Career & Work", "কর্ম ও পেশা", "करियर व कार्य"), f"{s.get('career_score', 0)}%", safe_esc(s.get("career_prediction"), norm)],
            [t3(norm, "Finance & Wealth", "অর্থ ও ধন", "धन एवं वित्त"), f"{s.get('finance_score', 0)}%", safe_esc(s.get("finance_prediction"), norm)],
            [t3(norm, "Love & Family", "প্রেম ও পরিবার", "प्रेम व परिवार"), f"{s.get('love_score', 0)}%", safe_esc(s.get("love_prediction"), norm)],
            [t3(norm, "Health & Vitality", "স্বাস্থ্য ও শক্তি", "स्वास्थ्य व ऊर्जा"), f"{s.get('health_score', 0)}%", safe_esc(s.get("health_prediction"), norm)],
        ]
        parts.append(
            f"<h2>{safe_esc(s.get('sign_name'), norm)} ({safe_esc(s.get('transit_house_name'), norm)} — {s.get('overall_score', 0)}%)</h2>"
            + table(["Domain", "Score", "Prediction"], s_rows)
        )

        # Ashtakavarga, Vedha, Chandrashtama, Remedies for focused sign
        if focus_sign:
            av = s.get("ashtakavarga") or {}
            extra: list[tuple[str, str]] = []
            if isinstance(av, dict) and av:
                extra.append(("Ashtakavarga Strength", f"SAV: {av.get('sarvashtakavarga_points', 28)} | Moon BAV: {av.get('moon_bhinnashtakavarga_points', 4)} ({pick_lang(av, 'strength_grade', norm)})"))
            if s.get("vedha_active"):
                extra.append(("Vedha Obstruction", f"{s.get('vedha_planet', '')} — {s.get('vedha_description', '')}"))
            if s.get("is_chandrashtama"):
                extra.append(("Chandrashtama Alert", str(s.get("chandrashtama_advice") or "")))
            if s.get("sade_sati_status"):
                extra.append(("Saturn / Sade Sati", str(s["sade_sati_status"])))
            if s.get("guru_gochar_verdict"):
                extra.append(("Jupiter Gochar", str(s["guru_gochar_verdict"])))
            if s.get("siddh_sutra_note"):
                extra.append(("Siddh Sutra", str(s["siddh_sutra_note"])))
            if s.get("lal_kitab_daily_upay"):
                extra.append(("Lal Kitab Upay", str(s["lal_kitab_daily_upay"])))
            extra.append(("Remedy & Charity", f"{s.get('remedy', '')} | Daan: {s.get('charity_dana', '')}"))
            parts.append(kv_box(t3(norm, "Ashtakavarga, Vedha & Daily Remedies", "অষ্টকবর্গ, বেধ ও দৈনিক প্রতিকার", "अष्टकवर्ग, वेध व दैनिक उपाय"), extra, norm))

            mpg = s.get("multi_planet_gochar") or []
            if mpg:
                mp_rows = [
                    [safe_esc(m.get("planet"), norm), safe_esc(f"{m.get('sign', '')} (H{m.get('house', '')})", norm), safe_esc(m.get("verdict") or m.get("effect") or "", norm)]
                    for m in mpg if isinstance(m, dict)
                ]
                parts.append(
                    f"<h2>{safe_esc(t3(norm, 'All 9 Planets Daily Gochar Matrix', 'নবগ্রহ দৈনিক গোচর প্রভাব', 'नवग्रह दैनिक गोचर तालिका'), norm)}</h2>"
                    + table(["Planet", "Transit Sign/House", "Effect"], mp_rows)
                )

            cc = s.get("client_classifications") or {}
            if isinstance(cc, dict) and cc:
                cc_rows: list[list[str]] = []
                for item in cc.get("classifications") or []:
                    if isinstance(item, dict) and item.get("value"):
                        lbl = item.get("label") or item.get("key") or ""
                        val_t = str(item.get("value") or "")
                        defn = str(item.get("definition") or "").strip()
                        desc_t = f"{val_t} — {defn}" if defn else val_t
                        cc_rows.append([safe_esc(lbl, norm), safe_esc(desc_t[:420], norm)])
                for k in ("lord", "body_parts", "places", "trait_keywords"):
                    val = cc.get(k)
                    if not val:
                        continue
                    v_str = ", ".join(map(str, val)) if isinstance(val, list) else str(val)
                    cc_rows.append([safe_esc(k.replace("_", " ").title(), norm), safe_esc(v_str[:420], norm)])
                if cc_rows:
                    parts.append(
                        f"<h2>{safe_esc(t3(norm, 'Classical Sign Classifications (01.pdf)', 'রাশির শাস্ত্রীয় গুণাবলী (01.pdf)', 'शास्त्रीय राशि गुण (01.pdf)'), norm)}</h2>"
                        + table(["Attribute", "Value"], cc_rows)
                    )

    # 3. 24-Hour Biorhythm / Hora Timeline
    bio = data.get("biorhythm_timeline") or []
    if bio:
        b_rows = [
            [safe_esc(b.get("time_label"), norm), safe_esc(b.get("dominant_graha"), norm), f"<b>{b.get('energy_score', 0)}%</b>", safe_esc(pick_lang(b, "status", norm), norm)]
            for b in bio[:24] if isinstance(b, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '24-Hour Planetary Hora & Biorhythm Curve', '২৪-ঘণ্টা হোরা ও শক্তি চক্র', '24-घंटे होरा एवं बायोरीदम तालिका'), norm)}</h2>"
            + table(["Time Slot", "Hora Lord", "Energy", "Guidance"], b_rows)
        )

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Daily Horoscope | {data.get('date', '')} | Ashtakavarga & Vedha Engine",
        f"DivinLink দৈনিক রাশিফল | {data.get('date', '')} | অষ্টকবর্গ ও বেধ ইঞ্জিন",
        f"DivinLink दैनिक राशिफल | {data.get('date', '')} | अष्टकवर्ग व वेध इंजन",
    )
    return pdf.finish(footer)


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
