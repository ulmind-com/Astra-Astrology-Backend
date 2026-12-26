"""KP Astrology (Krishnamurti Paddhati) A4 PDF Dossier."""

from __future__ import annotations

from typing import Any

import pymupdf

from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    kv_box,
    norm_lang,
    safe_esc,
    sign_index_from_name,
    t3,
    tone_class,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, bullets, table, today


def _kp_planets_for_chart(planets: list[dict[str, Any]], use_bhav: bool = False) -> list[tuple[str, int, bool]]:
    out: list[tuple[str, int, bool]] = []
    for p in planets:
        if not isinstance(p, dict):
            continue
        name = str(p.get("name") or "").strip()
        if not name or name.lower() in ("ascendant", "lagna"):
            continue
        house = p.get("bhav_house") if use_bhav else p.get("rashi_house")
        try:
            h_int = int(house or 0)
        except Exception:
            h_int = 0
        if 1 <= h_int <= 12:
            out.append((name, h_int, bool(p.get("is_retrograde"))))
    return out


def generate_kp_pdf(
    data: dict[str, Any],
    *,
    subject_name: str | None = None,
    lang: str = "en",
) -> bytes:
    """Build complete A4 KP Astrology dossier with D1 + Bhava charts, CSLs, RP & Horary."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    panchang = data.get("panchang") or {}
    name = subject_name or str(data.get("name") or "Seeker")
    asc_sign = sign_index_from_name(panchang.get("ascendant_sign"), 1)
    kp_planets = data.get("planets") or []

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK KRISHNAMURTI PADDHATI (KP) DOSSIER",
        t3(norm, f"KP System & Horary Analysis — {name}", f"কৃষ্ণমূর্তি পদ্ধতি (KP) ও প্রশ্ন বিচার — {name}", f"कृष्णमूर्ति पद्धति (KP) एवं होरारी रिपोर्ट — {name}"),
        t3(
            norm,
            "Placidus Cuspal Sub-Lords, 3-Layer Scripts, 4-Step Significators, Ruling Planets & Horary",
            "প্লাসিডাস কাস্পাল সাব-লর্ড, ৩-স্তর স্ক্রিপ্ট, ৪-ধাপ সিগনিফিকেটর, রুলিং প্ল্যানেট ও প্রশ্ন বিচার",
            "प्लैसिडस कस्पल सब-लॉर्ड, 3-स्तरीय स्क्रिप्ट, 4-चरणीय सिग्निफिकेटर, रूलिंग प्लैनेट व होरारी",
        ),
    )

    meta_rows = [
        (t3(norm, "Native", "জাতক/জাতিকা", "जातक"), name),
        (t3(norm, "Birth Date & Time", "জন্ম তারিখ ও সময়", "जन्म तिथि व समय"), f"{data.get('birth_date_formatted', '')} | {data.get('birth_time_formatted', '')}"),
        (t3(norm, "Birth Place", "জন্মস্থান", "जन्म स्थान"), f"{data.get('birth_place', '')} (TZ {data.get('timezone', '')})"),
        (t3(norm, "Ayanamsa & Houses", "অয়নাংশ ও ভাব", "अयनांश व भाव"), f"{panchang.get('ayanamsa_name', 'Krishnamurti')} ({round(float(panchang.get('ayanamsa_degrees') or 0), 4)} deg) | {panchang.get('house_system', 'Placidus')}"),
        (t3(norm, "Lagna & Moon", "লগ্ন ও চন্দ্র", "लग्न व चंद्र"), f"{panchang.get('ascendant_sign', '')} ({panchang.get('ascendant_degree_formatted', '')}) | {panchang.get('moon_rashi', '')} ({panchang.get('moon_nakshatra', '')})"),
        (t3(norm, "Dasha Balance at Birth", "জন্মকালীন দশা স্থিতি", "जन्म दशा शेष"), f"{panchang.get('balance_dasha', '')} | {today(norm)}"),
    ]
    horary = data.get("horary_details") or {}
    if isinstance(horary, dict) and horary.get("horary_number"):
        meta_rows.append(
            (t3(norm, "KP Horary Seed #", "হোরারি নম্বর", "होरारी संख्या"), f"#{horary['horary_number']} ({horary.get('sign', '')} / SL: {horary.get('star_lord', '')} / Sub: {horary.get('sub_lord', '')})")
        )
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=160)

    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    pdf.vedic_chart(
        page,
        batch,
        pymupdf.Rect(MARGIN, next_y, MARGIN + chart_w, next_y + chart_w + 18),
        asc_sign=asc_sign,
        planets=_kp_planets_for_chart(kp_planets, use_bhav=False),
        title=t3(norm, "Rashi (D1) Chart", "রাশি ছক (D1)", "राशि चक्र (D1)"),
    )
    pdf.vedic_chart(
        page,
        batch,
        pymupdf.Rect(MARGIN + chart_w + 16, next_y, A4.width - MARGIN, next_y + chart_w + 18),
        asc_sign=asc_sign,
        planets=_kp_planets_for_chart(kp_planets, use_bhav=True),
        title=t3(norm, "KP Nirayana Bhava Chart", "কেপি নিরয়ণ ভাব চলিত", "KP निरयण भाव चलित"),
    )
    batch.flush()

    parts: list[str] = []

    # 1. Cuspal Sub-Lords (12 Houses)
    cusps = data.get("cusps") or []
    if cusps:
        c_rows = [
            [
                str(c.get("cusp", "")),
                safe_esc(f"{c.get('sign', '')} {c.get('degree_formatted', '')}", norm),
                safe_esc(c.get("sign_lord", ""), norm),
                safe_esc(c.get("star_lord", ""), norm),
                f"<b>{safe_esc(c.get('sub_lord', ''), norm)}</b>",
                safe_esc(c.get("sub_sub_lord", ""), norm),
            ]
            for c in cusps if isinstance(c, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Placidus 12 House Cusps & Cuspal Sub-Lords (CSL)', '১. ১২টি ভাবের কাস্পাল সাব-লর্ড (CSL)', '1. प्लैसिडस 12 भाव कस्पल सब-लॉर्ड'), norm)}</h2>"
            + table(["Cusp", "Sign & Degree", "Sign Lord", "Star Lord", "Sub Lord (CSL)", "Sub-Sub"], c_rows)
        )

    # 2. Planetary Positions & KP Hierarchy + Scripts
    sig_map = {
        str(s.get("planet", "")).lower(): s
        for s in (data.get("planet_significators") or [])
        if isinstance(s, dict)
    }
    if kp_planets:
        p_rows = []
        for p in kp_planets:
            if not isinstance(p, dict):
                continue
            pname = str(p.get("name") or "")
            sig = sig_map.get(pname.lower()) or {}
            flags = []
            if p.get("is_retrograde"):
                flags.append("R")
            if p.get("is_untenanted"):
                flags.append("Untenanted")
            script_txt = ""
            if sig:
                script_txt = (
                    f"A:{sig.get('level_a', [])} B:{sig.get('level_b', [])} "
                    f"C:{sig.get('level_c', [])} D:{sig.get('level_d', [])}"
                )
            p_rows.append([
                f"<b>{safe_esc(pname, norm)}</b>" + (f" ({','.join(flags)})" if flags else ""),
                safe_esc(f"{p.get('sign', '')} {p.get('degree_formatted', '')}", norm),
                f"{p.get('rashi_house', '')} / <b>{p.get('bhav_house', '')}</b>",
                safe_esc(f"{p.get('nakshatra', '')} ({p.get('pada', '')})", norm),
                safe_esc(f"{p.get('star_lord', '')} -> {p.get('sub_lord', '')}", norm),
                safe_esc(script_txt or ", ".join(map(str, sig.get("all_signified_houses", []))), norm),
            ])
        parts.append(
            f"<h2>{safe_esc(t3(norm, '2. Planet Positions, Sub-Lords & ABCD Scripts', '২. গ্রহ অবস্থান, সাব-লর্ড ও ৪-ধাপ স্ক্রিপ্ট', '2. ग्रह स्थिति, सब-लॉर्ड व ABCD स्क्रिप्ट'), norm)}</h2>"
            + table(["Planet", "Sign & Deg", "Rashi/Bhav", "Nakshatra", "Star -> Sub", "Signified Houses (A/B/C/D)"], p_rows)
        )

    # 3. Ruling Planets (Birth & Casting Time)
    for key, lbl in (
        ("ruling_planets_casting", t3(norm, "3. Ruling Planets (Casting Time)", "৩. রুলিং প্ল্যানেট (প্রশ্ন/বর্তমান সময়)", "3. रूलिंग प्लैनेट (प्रश्न समय)")),
        ("ruling_planets_dob", t3(norm, "Ruling Planets (Birth Time)", "জন্মকালীন রুলিং প্ল্যানেট", "जन्मकालीन रूलिंग प्लैनेट")),
    ):
        rp = data.get(key) or {}
        if isinstance(rp, dict) and rp:
            rp_rows = [
                ["Lagna Sign / Star / Sub", safe_esc(f"{rp.get('lagna_rashi_lord', '')} / {rp.get('lagna_nakshatra_lord', '')} / {rp.get('lagna_sub_lord', '')}", norm)],
                ["Moon Sign / Star / Sub", safe_esc(f"{rp.get('moon_rashi_lord', '')} / {rp.get('moon_nakshatra_lord', '')} / {rp.get('moon_sub_lord', '')}", norm)],
                ["Day Lord & Time", safe_esc(f"{rp.get('day_lord', '')} ({rp.get('date_formatted', '')} {rp.get('time_formatted', '')})", norm)],
                ["Fruitful Ruling Planets", f"<b>{safe_esc(', '.join(rp.get('fruitful_planets') or []), norm)}</b>"],
                ["Discarded (Retrograde Star)", safe_esc(", ".join(rp.get("discarded_planets") or []) or "None", norm)],
            ]
            parts.append(f"<h2>{safe_esc(lbl, norm)}</h2>" + table(["Ruling Factor", "KP Planets"], rp_rows))

    # 4. House Significators (Houses 1-12)
    h_sigs = data.get("house_significators") or []
    if h_sigs:
        hs_rows = [
            [
                f"H{h.get('house')}",
                safe_esc(", ".join(h.get("level_a") or []), norm),
                safe_esc(", ".join(h.get("level_b") or []), norm),
                safe_esc(", ".join(h.get("level_c") or []), norm),
                safe_esc(", ".join(h.get("level_d") or []), norm),
            ]
            for h in h_sigs if isinstance(h, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '4. House Significators (4-Grade ABCD Hierarchy)', '৪. দ্বাদশ ভাবের সিগনিফিকেটর সারণি', '4. द्वादश भाव सिग्निफिकेटर तालिका'), norm)}</h2>"
            + table(["House", "Level A (Strongest)", "Level B (Occupants)", "Level C (In Owner Star)", "Level D (Owner)"], hs_rows)
        )

    # 5. Life Events & Unified KP + Dasha Event Timing
    events = data.get("life_events") or []
    if events:
        ev_rows = [
            [
                f"<b>{safe_esc(e.get('title') or e.get('category'), norm)}</b><br/><span class='small'>Cusp H{e.get('primary_cusp')} CSL: {safe_esc(e.get('cuspal_sub_lord'), norm)}</span>",
                f"<span class='{tone_class(e.get('verdict', ''))}'>{e.get('promise_score', 0)}% | {safe_esc(e.get('verdict'), norm)}</span>",
                safe_esc(f"Sig: {e.get('signified_houses', [])} | Fav: {e.get('favorable_houses', [])}", norm),
                safe_esc(f"{e.get('description', '')} {e.get('timing_hint', '')}".strip(), norm),
            ]
            for e in events if isinstance(e, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '5. CSL Promise & Event Verdict Analysis', '৫. CSL ঘটনা বিচার ও ফলাদেশ', '5. CSL घटना वचन एवं फलित विश्लेषण'), norm)}</h2>"
            + table(["Life Event & CSL", "Promise Score", "Houses", "Verdict & Timing"], ev_rows)
        )

    unified = data.get("unified_event_timing") or []
    if unified:
        u_rows = []
        for u in unified:
            if not isinstance(u, dict):
                continue
            wins = "; ".join(
                f"{w.get('md_lord')}-{w.get('ad_lord')}-{w.get('pd_lord', '')} ({w.get('start_date')}..{w.get('end_date')})"
                for w in (u.get("timing_windows") or [])[:4] if isinstance(w, dict)
            )
            u_rows.append([
                f"<b>{safe_esc(u.get('question_title') or u.get('question_key'), norm)}</b>",
                f"<span class='{tone_class(u.get('promise_status', ''))}'>{safe_esc(u.get('answer_badge') or u.get('promise_status'), norm)} ({u.get('promise_score', 0)}%)</span>",
                safe_esc(f"Cusp {u.get('primary_cusp')} CSL: {u.get('cuspal_sub_lord')} | Star: {u.get('csl_star_lord')}", norm),
                safe_esc(f"{u.get('primary_date_range', '')} | {wins}", norm),
            ])
        parts.append(
            f"<h2>{safe_esc(t3(norm, '6. Unified KP-Dasha-Transit Event Timing', '৬. সমন্বিত KP + দশা + গোচর সময়-গণনা', '6. एकीकृत KP-दशा-गोचर समय निर्धारण'), norm)}</h2>"
            + table(["Query", "Verdict", "CSL & Star", "Top Fruitful DBA Windows"], u_rows)
        )

    # 6. KP Extensions (Nadi, Retrograde CSL Denial, Karaka, Badhaka/Maraka, Remedies)
    bm = data.get("badhaka_maraka") or {}
    if isinstance(bm, dict) and bm.get("badhaka_house"):
        parts.append(
            kv_box(
                t3(norm, "7. Badhaka & Maraka Sthana Diagnostics", "৭. বাধক ও মারক স্থান বিচার", "7. बाधक एवं मारक स्थान विचार"),
                [
                    ("Ascendant Type", f"{bm.get('ascendant_type', '')} -> Badhaka House {bm.get('badhaka_house', '')} ({bm.get('badhaka_sign', '')}, Lord: {bm.get('badhaka_lord', '')})"),
                    ("Badhaka Planets", ", ".join(bm.get("badhaka_planets") or []) or "None"),
                    ("Maraka Houses & Planets", f"H{bm.get('maraka_houses', [2, 7])} | {', '.join(bm.get('maraka_planets') or [])}"),
                    ("Notes", str(bm.get("notes") or "")),
                ],
                norm,
            )
        )

    kp_ext = data.get("kp_extensions") or {}
    if isinstance(kp_ext, dict) and kp_ext:
        ext_bullets = []
        for k, v in kp_ext.items():
            if not v:
                continue
            if isinstance(v, dict):
                summary = "; ".join(f"{sk}: {sv}" for sk, sv in list(v.items())[:5] if sv is not None)
                ext_bullets.append(f"<b>{safe_esc(str(k).replace('_', ' ').title(), norm)}:</b> {safe_esc(summary[:320], norm)}")
            elif isinstance(v, list):
                ext_bullets.append(f"<b>{safe_esc(str(k).replace('_', ' ').title(), norm)}:</b> {safe_esc(', '.join(str(x) for x in v[:6]), norm)}")
            else:
                ext_bullets.append(f"<b>{safe_esc(str(k).replace('_', ' ').title(), norm)}:</b> {safe_esc(v, norm)}")
        if ext_bullets:
            parts.append(
                f"<h2>{safe_esc(t3(norm, '8. KP Advanced Rules, Nadi Scripts & Overrides', '৮. কেপি বিশেষ সূত্র, নাড়ী ও ব্যতিক্রম নিয়ম', '8. KP विशिष्ट सूत्र एवं नाड़ी नियम'), norm)}</h2>"
                + bullets(ext_bullets[:16])
            )

    remedies = data.get("remedies") or []
    if remedies:
        r_rows = [
            [
                f"<b>{safe_esc(r.get('planet'), norm)}</b> (H{r.get('house_involved', '')})",
                safe_esc(r.get("problem") or "", norm),
                safe_esc(r.get("lal_kitab_upaya") or "", norm),
                safe_esc(f"{r.get('vedic_mantra', '')} | {r.get('charity_recommendation', '')}", norm),
            ]
            for r in remedies if isinstance(r, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '9. Personalized KP & Vedic Remedies', '৯. কেপি ও বৈদিক প্রতিকার', '9. KP एवं वैदिक उपाय'), norm)}</h2>"
            + table(["Planet", "Indicated Challenge", "Upaya", "Mantra & Charity"], r_rows)
        )

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink KP Astrology | {name} | NASA JPL DE440 + Placidus Sub-Lord Engine",
        f"DivinLink কেপি জ্যোতিষ | {name} | NASA JPL DE440 ও প্লাসিডাস সাব-লর্ড ইঞ্জিন",
        f"DivinLink KP ज्योतिष | {name} | NASA JPL DE440 एवं प्लैसिडस इंजन",
    )
    return pdf.finish(footer)
