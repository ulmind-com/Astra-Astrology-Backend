"""Panchang, Vedic Festivals & Vrat Calendar, and Muhurat Finder A4 PDF Dossiers (EN/BN/HI)."""

from __future__ import annotations

from typing import Any

import pymupdf

from app.services.astrology.muhurat_rules import PLANETS
from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    kv_box,
    local_times,
    mantra_text,
    norm_lang,
    pick_i18n_dict,
    safe_esc,
    t3,
    tone_class,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, table, today


def generate_panchang_pdf(
    panchang: dict[str, Any],
    *,
    date_str: str = "",
    city: str = "Kolkata, India",
    ayanamsa: str = "lahiri",
    lang: str = "en",
) -> bytes:
    """Build complete A4 Daily Panchang Dossier (5 Limbs, Choghadiya, Hora, Lagna Table & Vrat Vidhi)."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK DRIK VEDIC PANCHANG DOSSIER",
        t3(norm, f"Daily Vedic Panchang — {date_str or panchang.get('vara', '')}", f"দৈনিক দৃক্‌পঞ্জিকা ও পঞ্চাঙ্গ — {date_str or panchang.get('vara', '')}", f"दैनिक दृक पंचांग रिपोर्ट — {date_str or panchang.get('vara', '')}"),
        t3(
            norm,
            "Vikram/Shaka Samvat, Bengali San, Tithi/Nakshatra/Yoga/Karana End Times, Horas & Choghadiya",
            "বিক্রম/শকাব্দ ও বঙ্গাব্দ, অমান্ত/পূর্ণিমান্ত মাস, তিথি-নক্ষত্র সমাপ্তি, হোরা, চৌঘড়িয়া ও লগ্ন সূচি",
            "विक्रम/शक संवत, अमांत/पूर्णिमांत मास, तिथि-नक्षत्र समाप्ति, होरा, चौघड़िया व लग्न तालिका",
        ),
    )

    samvat_str = (
        f"Vikram {panchang.get('vikram_samvat', '')} | Shaka {panchang.get('shaka_samvat', '')} | "
        f"Bangabda {panchang.get('bengali_year', '')} ({panchang.get('bengali_solar_month', '')})"
    )
    meta_rows = [
        (t3(norm, "Date & Location", "তারিখ ও স্থান", "तिथि व स्थान"), f"{date_str or today(norm)} | {city} | Ayanamsa: {ayanamsa.title()}"),
        (t3(norm, "Vara & Samvat", "বার ও সংবৎ", "वार व संवत"), f"{panchang.get('vara', '')} | {samvat_str}"),
        (t3(norm, "Hindu Months & Season", "মাস, ঋতু ও অয়ন", "मास, ऋतु व अयन"), f"Amanta: {panchang.get('hindu_month_amanta', '')} | Purnimanta: {panchang.get('hindu_month_purnimanta', '')} | {panchang.get('ritu', '')} / {panchang.get('ayana', '')}"),
        (t3(norm, "Sun & Moon Rise/Set", "সূর্য ও চন্দ্র উদয়-অস্ত", "सूर्य व चंद्र उदय-अस्त"), f"Sun: {panchang.get('sunrise', '')} - {panchang.get('sunset', '')} | Moon: {panchang.get('moonrise', '—')} - {panchang.get('moonset', '—')}"),
        (t3(norm, "Day Festival / Vrat", "আজকের ব্রত ও উৎসব", "आज का व्रत व पर्व"), str(panchang.get("daily_vrat_festival") or t3(norm, "Regular Sacred Day", "সাধারণ শুভ দিন", "सामान्य शुभ दिन"))),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=138)

    limb_box = (
        f"<div class='box'><h3>{safe_esc(t3(norm, 'Pancha-Anga Core Limbs', 'পঞ্চাঙ্গের পাঁচটি প্রধান অঙ্গ', 'पंचांग के पाँच प्रमुख अंग'), norm)}</h3>"
        f"<p><b>Tithi:</b> {safe_esc(panchang.get('tithi', ''), norm)} ({safe_esc(panchang.get('paksha', ''), norm)}, ends {safe_esc(panchang.get('tithi_end_time', ''), norm)})</p>"
        f"<p><b>Nakshatra:</b> {safe_esc(panchang.get('nakshatra', ''), norm)} Pada {panchang.get('nakshatra_pada', 1)} (ends {safe_esc(panchang.get('nakshatra_end_time', ''), norm)}) | Deity: {safe_esc(panchang.get('nakshatra_deity', ''), norm)} | Gana: {safe_esc(panchang.get('nakshatra_gana', ''), norm)} | Nadi: {safe_esc(panchang.get('nakshatra_nadi', ''), norm)}</p>"
        f"<p><b>Yoga & Karana:</b> {safe_esc(panchang.get('yoga', ''), norm)} | {safe_esc(panchang.get('karana', ''), norm)}</p>"
        f"<p><b>Karma Verdict:</b> {safe_esc(panchang.get('panchang_karma_verdict', ''), norm)}</p></div>"
    )
    pdf.html_box(batch, pymupdf.Rect(MARGIN, next_y, A4.width - MARGIN, next_y + 150), limb_box)
    batch.flush()

    parts: list[str] = []

    # 1. Auspicious & Inauspicious Windows
    win_rows = [
        [t3(norm, "Abhijit Muhurat (Best)", "অভিজিৎ মুহূর্ত (সর্বশ্রেষ্ঠ)", "अभिजित मुहूर्त (श्रेष्ठ)"), "<span class='good'>Shubh</span>", safe_esc(panchang.get("abhijit_muhurat") or "—", norm)],
        [t3(norm, "Brahma Muhurat", "ব্রহ্ম মুহূর্ত", "ब्रह्म मुहूर्त"), "<span class='good'>Shubh</span>", safe_esc(panchang.get("brahma_muhurat") or "—", norm)],
        [t3(norm, "Amrit Kaal", "অমৃত কাল", "अमृत काल"), "<span class='good'>Shubh</span>", safe_esc(panchang.get("amrit_kaal") or "—", norm)],
        [t3(norm, "Vijaya Muhurat", "বিজয় মুহূর্ত", "विजय मुहूर्त"), "<span class='good'>Shubh</span>", safe_esc(panchang.get("vijaya_muhurat") or "—", norm)],
        [t3(norm, "Godhuli Muhurat", "গোধূলি মুহূর্ত", "गोधूलि मुहूर्त"), "<span class='good'>Shubh</span>", safe_esc(panchang.get("godhuli_muhurat") or "—", norm)],
        [t3(norm, "Rahu Kaal (Avoid)", "রাহুকাল (বর্জনীয়)", "राहुकाल (वर्जित)"), "<span class='bad'>Ashubh</span>", safe_esc(panchang.get("rahu_kaal") or "—", norm)],
        [t3(norm, "Yamaganda", "যমগণ্ড কাল", "यमगण्ड काल"), "<span class='bad'>Ashubh</span>", safe_esc(panchang.get("yamaganda") or "—", norm)],
        [t3(norm, "Gulika Kaal", "গুলিক কাল", "गुलिक काल"), "<span class='mid'>Caution</span>", safe_esc(panchang.get("gulika_kaal") or "—", norm)],
        [t3(norm, "Durmuhurat", "দুর্মুহূর্ত", "दुर्मुहूर्त"), "<span class='bad'>Ashubh</span>", safe_esc(panchang.get("durmuhurat") or "—", norm)],
        [t3(norm, "Bhadra Kaal", "ভদ্রা কাল", "भद्रा काल"), "<span class='bad'>Ashubh</span>", safe_esc(panchang.get("bhadra_kaal") or t3(norm, "None today", "আজ নেই", "आज नहीं"), norm)],
    ]
    parts.append(
        f"<h2>{safe_esc(t3(norm, '1. Shubh & Ashubh Muhurat Timings', '১. শুভ ও অশুভ কাল সারণি', '1. शुभ एवं अशुभ काल तालिका'), norm)}</h2>"
        + table(["Period", "Nature", "Time Window"], win_rows)
    )

    # Special Yogas, Disha Shoola, Panchak
    sy_details = panchang.get("special_yoga_details") or []
    notes_rows: list[tuple[str, str]] = []
    if sy_details:
        notes_rows.append(("Special Yogas", " | ".join(f"{d.get('name', '')}: {d.get('effect', '')}" for d in sy_details if isinstance(d, dict))))
    elif panchang.get("special_yogas"):
        notes_rows.append(("Special Yogas", ", ".join(str(x) for x in panchang["special_yogas"])))
    if panchang.get("disha_shoola"):
        notes_rows.append(("Disha Shoola & Remedy", f"{panchang.get('disha_shoola')} — {panchang.get('disha_remedy', '')}"))
    panchak = panchang.get("panchak") or {}
    if isinstance(panchak, dict) and panchak.get("panchak_type"):
        notes_rows.append(("Panchak Status", f"{pick_i18n_dict({'en': panchak.get('panchak_type'), 'bn': panchak.get('panchak_type_bn'), 'hi': panchak.get('panchak_type_hi')}, norm)} — {pick_i18n_dict({'en': panchak.get('description'), 'bn': panchak.get('description_bn'), 'hi': panchak.get('description_hi')}, norm)}"))
    if panchang.get("favorable_chandra_rashis"):
        notes_rows.append(("Favorable Chandra Rashis (Chandrabala)", ", ".join(panchang["favorable_chandra_rashis"])))
    if panchang.get("chandrashtama_rashi"):
        notes_rows.append(("Chandrashtama Rashi (Caution)", str(panchang["chandrashtama_rashi"])))
    dsg = panchang.get("daily_scriptural_guidance") or {}
    if isinstance(dsg, dict) and dsg:
        notes_rows.append(("Scriptural Guidance", " | ".join(f"{k}: {v}" for k, v in dsg.items() if v)))
    if notes_rows:
        parts.append(kv_box(t3(norm, "2. Special Yogas, Panchak & Travel Rules", "২. বিশেষ যোগ, পঞ্চক ও যাত্রা নিয়ম", "2. विशेष योग, पंचक व दिशाशूल"), notes_rows, norm))

    # 2. Choghadiya Table
    chog = panchang.get("choghadiya") or []
    if chog:
        c_rows = [
            [
                safe_esc(c.get("name"), norm),
                safe_esc(c.get("period") or c.get("period_type") or "", norm),
                safe_esc(c.get("time_range") or f"{c.get('start_time', '')} - {c.get('end_time', '')}", norm),
                f"<span class='{tone_class(str(c.get('nature') or c.get('quality') or ''))}'>{safe_esc(c.get('nature') or c.get('quality'), norm)}</span>",
            ]
            for c in chog if isinstance(c, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '3. Day & Night Choghadiya Timetable', '৩. দিবা ও রাত্রি চৌঘড়িয়া সূচি', '3. दिन व रात्रि चौघड़िया सारणी'), norm)}</h2>"
            + table(["Choghadiya", "Period", "Time", "Quality"], c_rows)
        )

    # 3. Hora Schedule
    horas = panchang.get("horas") or []
    if horas:
        h_rows = [
            [safe_esc(h.get("planet") or h.get("lord"), norm), safe_esc(h.get("time_range") or f"{h.get('start_time', '')} - {h.get('end_time', '')}", norm), safe_esc(h.get("nature") or "", norm), safe_esc(h.get("best_for") or h.get("activities") or "", norm)]
            for h in horas[:24] if isinstance(h, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '4. Planetary Hora Sequence', '৪. গ্রহের হোরা সূচি', '4. ग्रह होरा तालिका'), norm)}</h2>"
            + table(["Hora Lord", "Time", "Nature", "Ideal Activities"], h_rows)
        )

    # 4. Lagna Entry Timings
    lagnas = panchang.get("lagna_timings") or []
    if lagnas:
        l_rows = [
            [
                safe_esc(lag.get("lagna") or lag.get("sign"), norm),
                safe_esc(lag.get("start") or lag.get("start_time"), norm),
                safe_esc(lag.get("end") or lag.get("end_time"), norm),
                safe_esc(lag.get("lord") or "", norm),
            ]
            for lag in lagnas[:14]
            if isinstance(lag, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '5. Daily 12 Lagna Rising Schedule', '৫. দৈনিক ১২টি লগ্ন প্রবেশ সময়', '5. दैनिक 12 लग्न प्रवेश सारणी'), norm)}</h2>"
            + table(["Lagna", "Starts", "Ends", "Lord"], l_rows)
        )

    # 5. Today's Vrat / Festival Puja Vidhi
    vrat_det = panchang.get("daily_vrat_details") or {}
    if isinstance(vrat_det, dict) and vrat_det:
        v_rows = [(str(k).replace("_", " ").title(), ", ".join(map(str, v)) if isinstance(v, list) else str(v)) for k, v in vrat_det.items() if v]
        parts.append(kv_box(t3(norm, "6. Today's Vrat & Puja Vidhi", "৬. আজকের ব্রত ও পূজাবিধি", "6. आज का व्रत एवं पूजा विधि"), v_rows[:10], norm))

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Drik Panchang | {city} | NASA JPL DE440 Ephemeris",
        f"DivinLink দৃক্‌পঞ্জিকা | {city} | NASA JPL DE440 এফিমেরিস",
        f"DivinLink दृक पंचांग | {city} | NASA JPL DE440 एफ़ेमेरिस",
    )
    return pdf.finish(footer)


def pymupdf_rect(x0: float, y0: float, x1: float, y1: float) -> Any:
    import pymupdf

    return pymupdf.Rect(x0, y0, x1, y1)


_FESTIVAL_GROUPS = {
    "major": ("Major", "প্রধান উৎসব", "प्रमुख पर्व"),
    "vrat": ("Vrat", "ব্রত", "व्रत"),
    "jayanti": ("Jayanti", "জয়ন্তী", "जयंती"),
    "ekadashi": ("Ekadashi", "একাদশী", "एकादशी"),
    "pradosh": ("Pradosh", "প্রদোষ", "प्रदोष"),
    "sankranti": ("Sankranti", "সংক্রান্তি", "संक्रांति"),
    "purnima": ("Purnima", "পূর্ণিমা", "पूर्णिमा"),
    "amavasya": ("Amavasya", "অমাবস্যা", "अमावस्या"),
    "eclipse": ("Eclipse", "গ্রহণ", "ग्रहण"),
    "bengali": ("Bengali", "বাঙালি পার্বণ", "बंगाली पर्व"),
}


def generate_festivals_pdf(
    data: dict[str, Any],
    *,
    category: str | None = None,
    lang: str = "en",
) -> bytes:
    """Build complete A4 Vedic Festivals, Ekadashi, Pradosh & Vrat Calendar PDF Dossier."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    fests = data.get("festivals") or []
    year = data.get("year") or ""
    city = str(data.get("city") or "Kolkata, India")
    tradition = (
        t3(norm, "Purnimanta", "পূর্ণিমান্ত", "पूर्णिमांत")
        if data.get("tradition") == "purnimanta"
        else t3(norm, "Amanta", "অমান্ত", "अमांत")
    )

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK VEDIC FESTIVAL & VRAT CALENDAR",
        t3(norm, f"Drik Hindu Calendar & Puja Vidhi — {year}", f"হিন্দু উৎসব, একাদশী ও ব্রত পঞ্জিকা — {year}", f"वैदिक पर्व, एकादशी एवं व्रत पंचांग — {year}"),
        t3(
            norm,
            f"City: {city} | {tradition} Tradition | Ephemeris Tithi, Parana & Ritual Guide",
            f"স্থান: {city} | {tradition} পঞ্জিকা | তিথি, পারণ সময় ও পূজাবিধি",
            f"स्थान: {city} | {tradition} परंपरा | तिथि, पारण समय व पूजा विधि",
        ),
    )

    cats = data.get("categories_count") or {}
    groups = {k: t3(norm, *v) for k, v in _FESTIVAL_GROUPS.items()}
    cat_summary = " | ".join(f"{groups.get(k, k.title())}: {v}" for k, v in cats.items() if v)
    nxt = data.get("next_upcoming") or {}
    nxt_str = f"{pick_i18n_dict(nxt.get('name'), norm)} ({pick_i18n_dict(nxt.get('date_formatted'), norm)})" if isinstance(nxt, dict) and nxt.get("name") else "—"

    meta_rows = [
        (t3(norm, "Calendar Year & Filter", "বর্ষ ও ক্যাটাগরি", "वर्ष व श्रेणी"), f"{year}" + f" ({t3(norm, *_FESTIVAL_GROUPS[category]) if category in _FESTIVAL_GROUPS else t3(norm, 'All sacred days', 'সব উৎসব ও ব্রত', 'सभी पर्व व व्रत')})"),
        (t3(norm, "Location & Timezone", "স্থান ও সময়ক্ষেত্র", "स्थान व टाइमज़ोन"), f"{city} ({data.get('timezone_name', 'Asia/Kolkata')})"),
        (t3(norm, "Ayanamsa & Tradition", "অয়নাংশ ও ধারা", "अयनांश व परंपरा"), f"{str(data.get('ayanamsa', 'lahiri')).title()} | {tradition}"),
        (t3(norm, "Total Observances", "মোট ব্রত ও উৎসব", "कुल पर्व व व्रत"), f"{data.get('total_count', len(fests))} ({cat_summary})"),
        (t3(norm, "Next Sacred Observance", "আসন্ন প্রধান উৎসব", "आगामी पर्व"), nxt_str),
        (t3(norm, "Engine & Date", "গণনা সূত্র", "इंजन व तिथि"), f"{data.get('engine', 'NASA JPL DE440')} | {today(norm)}"),
    ]
    draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=150)
    batch.flush()

    parts: list[str] = []

    if fests:
        cal_rows = [
            [
                safe_esc(pick_i18n_dict(f.get("date_formatted"), norm) or f.get("date"), norm),
                f"<b>{safe_esc(pick_i18n_dict(f.get('name'), norm), norm)}</b>" + (f" [{t3(norm, 'Extra month', 'অধিক মাস', 'अधिक मास')}]" if f.get("is_adhika") else ""),
                safe_esc(pick_i18n_dict(f.get("badge"), norm) or f.get("category"), norm),
                safe_esc(f"{pick_i18n_dict(f.get('hindu_month'), norm)} | {pick_i18n_dict(f.get('tithi'), norm)}", norm),
                safe_esc(local_times(pick_i18n_dict(f.get("muhurat"), norm) or f.get("tithi_window") or "—", norm), norm),
            ]
            for f in fests if isinstance(f, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Complete Chronological Festival & Vrat Table', '১. সম্পূর্ণ উৎসব ও ব্রত সময়সূচি', '1. सम्पूर्ण पर्व एवं व्रत समय तालिका'), norm)}</h2>"
            + table(
                t3(
                    norm,
                    "Date|Festival / Vrat|Kind|Month & Tithi|Time",
                    "তারিখ|উৎসব / ব্রত|ধরন|মাস ও তিথি|সময়",
                    "तिथि|पर्व / व्रत|प्रकार|मास व तिथि|समय",
                ).split("|"),
                cal_rows,
            )
        )

        # Detailed Puja Vidhi, Parana & Remedy Dossier cards for top/major/filtered entries
        parts.append(
            f"<h2>{safe_esc(t3(norm, '2. Puja Vidhi, Parana Timing & Mantras', '২. পূজাবিধি, পারণ ও ব্রত মন্ত্র বিবরণ', '2. पूजा विधि, पारण व मंत्र विवरण'), norm)}</h2>"
        )
        # Named festivals of the whole year come first; monthly vrats fill what room is left.
        entries = [f for f in fests if isinstance(f, dict)]
        named = [f for f in entries if f.get("category") in ("major", "jayanti", "eclipse")]
        rest = [f for f in entries if f.get("category") not in ("major", "jayanti", "eclipse")]
        chosen = {id(f) for f in (named + rest)[:45]}
        for f in entries:
            if id(f) not in chosen:
                continue
            rituals = (f.get("rituals") or {}).get(norm) or (f.get("rituals") or {}).get("en") or []
            det_rows: list[tuple[str, str]] = [
                (t3(norm, "Date & Tithi", "তারিখ ও তিথি", "दिन व तिथि"), f"{pick_i18n_dict(f.get('date_formatted'), norm) or f.get('date')} ({pick_i18n_dict(f.get('day_of_week'), norm)}) | {pick_i18n_dict(f.get('tithi'), norm)}"),
                (t3(norm, "Muhurat / Window", "শুভ সময়", "शुभ समय"), local_times(pick_i18n_dict(f.get("muhurat"), norm) or f.get("tithi_window", ""), norm)),
            ]
            parana = pick_i18n_dict(f.get("parana"), norm)
            if parana:
                det_rows.append((t3(norm, "Ekadashi / Vrat Parana", "পারণ / বিশেষ সময়", "पारण / विशेष समय"), local_times(parana, norm)))
            for label, key in (
                (t3(norm, "Good to Know", "জেনে রাখুন", "जानने योग्य"), "note"),
                (t3(norm, "Caution", "সতর্কতা", "सावधानी"), "caution"),
            ):
                text = pick_i18n_dict(f.get(key), norm)
                if text:
                    det_rows.append((label, local_times(text, norm)))
            if f.get("shloka"):
                det_rows.append((t3(norm, "Sacred Shloka / Mantra", "মন্ত্র", "मंत्र"), mantra_text(f["shloka"], norm)))
            desc = pick_i18n_dict(f.get("desc"), norm)
            if desc:
                det_rows.append((t3(norm, "Significance", "মাহাত্ম্য", "महत्व"), local_times(desc, norm)))
            if rituals:
                det_rows.append((t3(norm, "Puja Vidhi Steps", "পূজাবিধি", "पूजा विधि"), local_times(" | ".join(str(r) for r in rituals[:6]), norm)))
            rem = pick_i18n_dict(f.get("remedy"), norm)
            if rem:
                det_rows.append((t3(norm, "Remedy / Charity", "উপায় ও দান", "उपाय व दान"), local_times(rem, norm)))
            parts.append(kv_box(pick_i18n_dict(f.get("name"), norm), det_rows, norm))

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Festivals & Vrat | {year} | {city} | {tradition} Drik Ephemeris",
        f"DivinLink উৎসব ও ব্রত | {year} | {city} | দৃক্‌পঞ্জিকা",
        f"DivinLink पर्व एवं व्रत | {year} | {city} | दृक पंचांग",
    )
    return pdf.finish(footer)


_QUALITY_WORDS = {
    "super_auspicious": ("Very auspicious", "অতি শুভ", "अति शुभ"),
    "auspicious": ("Auspicious", "শুভ", "शुभ"),
    "neutral": ("Neutral", "সাধারণ", "सामान्य"),
    "inauspicious": ("Inauspicious", "অশুভ", "अशुभ"),
    "remedial": ("Mixed", "মিশ্র", "मिश्रित"),
    "Favorable": ("Favourable", "অনুকূল", "अनुकूल"),
    "Moderate": ("Moderate", "মাঝারি", "मध्यम"),
    "Avoid": ("Avoid", "এড়িয়ে চলুন", "टालें"),
}


def _word(value: Any, lang: str) -> str:
    known = _QUALITY_WORDS.get(str(value or ""))
    return t3(lang, *known) if known else str(value or "").replace("_", " ").title()


def generate_muhurat_pdf(
    data: dict[str, Any],
    *,
    city: str = "Kolkata, India",
    lang: str = "en",
) -> bytes:
    """Build complete A4 Muhurat, Kaal, Choghadiya, Hora & Milestone Suitability Dossier."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    wd = pick_i18n_dict(data.get("weekday"), norm)

    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK VEDIC MUHURAT & KAAL TIMING DOSSIER",
        t3(norm, f"Auspicious Muhurat Report — {data.get('date', '')}", f"শুভ মুহূর্ত ও কাল নির্ণয় রিপোর্ট — {data.get('date', '')}", f"शुभ मुहूर्त एवं काल निर्धारण रिपोर्ट — {data.get('date', '')}"),
        t3(
            norm,
            "Abhijit, Brahma, Amrit Kaal, Rahu/Yamaganda/Gulika, 16 Choghadiyas & 24 Planetary Horas",
            "অভিজিৎ, ব্রহ্ম, অমৃত কাল, রাহুকাল, ১৬টি চৌঘড়িয়া, ২৪টি হোরা এবং মাঙ্গলিক কর্ম বিচার",
            "अभिजित, ब्रह्म, अमृत काल, राहुकाल, 16 चौघड़िया, 24 होरा एवं मांगलिक कार्य निर्णय",
        ),
    )

    ps = data.get("panchang_summary") or {}
    disha = data.get("disha_shoola") or {}
    limbs = {
        "tithi": ("Tithi", "তিথি", "तिथि"),
        "nakshatra": ("Nakshatra", "নক্ষত্র", "नक्षत्र"),
        "yoga": ("Yoga", "যোগ", "योग"),
        "karana": ("Karana", "করণ", "करण"),
        "vara": ("Weekday", "বার", "वार"),
    }
    meta_rows = [
        (t3(norm, "Target Date & Location", "তারিখ ও স্থান", "तिथि व स्थान"), f"{data.get('date', '')} ({wd}) | {city}"),
        (t3(norm, "Sunrise & Sunset", "সূর্যোদয় ও সূর্যাস্ত", "सूर्योदय व सूर्यास्त"), f"{data.get('sunrise', '')} -> {data.get('sunset', '')} ({t3(norm, 'Day', 'দিন', 'दिन')}: {data.get('day_duration_hours', '')} {t3(norm, 'h', 'ঘণ্টা', 'घंटे')} | {t3(norm, 'Night', 'রাত', 'रात')}: {data.get('night_duration_hours', '')} {t3(norm, 'h', 'ঘণ্টা', 'घंटे')})"),
        (t3(norm, "Panchang Limbs", "পঞ্চাঙ্গ তথ্য", "पंचांग विवरण"), " | ".join(f"{t3(norm, *limbs.get(k, (k, k, k)))}: {v}" for k, v in ps.items() if v and isinstance(v, (str, int)))),
        (t3(norm, "Solar Noon & Next Sunrise", "মধ্যাহ্ন ও পরদিন সূর্যোদয়", "मध्याह्न व अगला सूर्योदय"), f"{data.get('solar_noon', '')} | {data.get('next_sunrise', '')}"),
        *(
            [(t3(norm, "Disha Shool (direction to avoid)", "দিকশূল (যে দিকে যাত্রা বারণ)", "दिशाशूल (जिस ओर यात्रा वर्जित)"), f"{disha['name']} | {disha.get('remedy', '')}")]
            if disha.get("name") else []
        ),
        (t3(norm, "Engine & Date", "গণনা সূত্র", "इंजन व तिथि"), f"{data.get('engine', 'NASA JPL DE440')} | {today(norm)}"),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta_rows, height=144)

    # Top Muhurat Highlight card on Page 1
    win_keys = [
        ("abhijit", True),
        ("brahma_muhurat", True),
        ("amrit_kaal", True),
        ("vijaya_muhurat", True),
        ("godhuli_muhurat", True),
        ("rahu_kaal", False),
        ("yamaganda", False),
        ("gulika_kaal", False),
    ]
    core_rows = []
    for wk, _ in win_keys:
        w = data.get(wk)
        if isinstance(w, dict):
            w_time = w.get("formatted") or f"{w.get('start_time', '')} - {w.get('end_time', '')}"
            core_rows.append(
                f"<tr><td style='border:none;padding:2pt 4pt;font-weight:700;'>{safe_esc(pick_i18n_dict(w.get('name'), norm), norm)}</td>"
                f"<td style='border:none;padding:2pt 4pt;'>{safe_esc(w_time, norm)}</td>"
                f"<td style='border:none;padding:2pt 4pt;' class='{tone_class(w.get('quality', ''))}'>{safe_esc(_word(w.get('quality'), norm), norm)}</td></tr>"
            )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, next_y, A4.width - MARGIN, next_y + 185),
        f"<div class='box'><h3>{safe_esc(t3(norm, 'Core Auspicious & Inauspicious Windows', 'প্রধান শুভ ও বর্জনীয় সময়সীমা', 'प्रमुख शुभ व अशुभ काल'), norm)}</h3><table style='margin:0;'>{''.join(core_rows)}</table></div>",
    )
    batch.flush()

    parts: list[str] = []

    # 1. Core Windows + Durmuhurat Details
    all_wins = list(data.get("core_windows") or []) + list(data.get("durmuhurat") or [])
    if all_wins:
        w_rows = [
            [
                f"<b>{safe_esc(pick_i18n_dict(w.get('name'), norm), norm)}</b>",
                safe_esc(w.get("formatted") or f"{w.get('start_time', '')} - {w.get('end_time', '')}", norm),
                f"<span class='{tone_class(w.get('quality', ''))}'>{safe_esc(_word(w.get('quality'), norm), norm)}</span>",
                safe_esc(pick_i18n_dict(w.get("description"), norm), norm),
            ]
            for w in all_wins if isinstance(w, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '1. Detailed Kaal & Muhurat Descriptions', '১. বিস্তারিত কাল ও মুহূর্ত বিশ্লেষণ', '1. विस्तृत काल व मुहूर्त विवरण'), norm)}</h2>"
            + table(t3(norm, "Window|Timing|Quality|Guidance", "মুহূর্ত|সময়|ফল|পরামর্শ", "मुहूर्त|समय|फल|सलाह").split("|"), w_rows)
        )

    # 2. 16 Choghadiyas
    chogs = data.get("choghadiyas") or []
    if chogs:
        c_rows = [
            [
                safe_esc(pick_i18n_dict(c.get("name_translations"), norm) or c.get("name"), norm),
                safe_esc(t3(norm, "Day", "দিন", "दिन") if c.get("period_type") == "day" else t3(norm, "Night", "রাত", "रात"), norm),
                f"{c.get('start_time', '')} - {c.get('end_time', '')}",
                safe_esc(pick_i18n_dict(PLANETS.get(str(c.get("ruling_planet"))), norm), norm),
                f"<span class='{tone_class(c.get('quality', ''))}'>{safe_esc(_word(c.get('quality'), norm), norm)}</span>",
                safe_esc(pick_i18n_dict(c.get("description"), norm), norm),
            ]
            for c in chogs if isinstance(c, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '2. 16 Day & Night Choghadiya Muhurats', '২. ১৬টি দিবা-রাত্রি চৌঘড়িয়া মুহূর্ত', '2. 16 दिन-रात्रि चौघड़िया मुहूर्त'), norm)}</h2>"
            + table(t3(norm, "Choghadiya|Part|Time|Lord|Quality|Best For", "চোঘড়িয়া|ভাগ|সময়|অধিপতি|ফল|কীসের জন্য", "चौघड़िया|भाग|समय|स्वामी|फल|किसके लिए").split("|"), c_rows)
        )

    # 3. 24 Planetary Horas
    horas = data.get("horas") or []
    if horas:
        h_rows = [
            [str(h.get("hora_index", "")), safe_esc(pick_i18n_dict(PLANETS.get(str(h.get("lord"))), norm), norm), f"{h.get('start_time', '')} - {h.get('end_time', '')}", safe_esc(h.get("nature"), norm), safe_esc(h.get("activities"), norm)]
            for h in horas if isinstance(h, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '3. 24 Planetary Hora Slots', '৩. ২৪টি গ্রহের হোরা সূচি', '3. 24 ग्रह होरा समय'), norm)}</h2>"
            + table(t3(norm, "#|Lord|Time|Nature|Recommended Activities", "#|অধিপতি|সময়|স্বভাব|উপযুক্ত কাজ", "#|स्वामी|समय|स्वभाव|उपयुक्त कार्य").split("|"), h_rows)
        )

    # 4. Milestone Sanskar Muhurats (Griha Pravesh, Vivah, Vehicle, Business, etc.)
    milestones = data.get("milestone_muhurats") or []
    if milestones:
        m_rows = [
            [
                f"<b>{safe_esc(pick_i18n_dict(m.get('name'), norm), norm)}</b><br/><span class='small'>{safe_esc(pick_i18n_dict(m.get('tagline'), norm), norm)}</span>",
                f"<span class='{tone_class(m.get('today_compatibility', ''))}'>{safe_esc(_word(m.get('today_compatibility'), norm), norm)}</span><br/><span class='small'>{safe_esc(pick_i18n_dict(m.get('today_reason'), norm), norm)}</span>",
                "<br/>".join(
                    f"<b>{safe_esc(label, norm)}:</b> {safe_esc(value, norm)}"
                    for label, value in (
                        (t3(norm, "Nakshatra", "নক্ষত্র", "नक्षत्र"), m.get("best_nakshatras")),
                        (t3(norm, "Tithi", "তিথি", "तिथि"), m.get("best_tithis")),
                        (t3(norm, "Weekday", "বার", "वार"), m.get("best_vara")),
                        (t3(norm, "Choghadiya", "চোঘড়িয়া", "चौघड़िया"), m.get("best_choghadiya")),
                        (
                            t3(norm, "Best times this day", "এই দিনের সেরা সময়", "इस दिन का श्रेष्ठ समय"),
                            ", ".join(f"{b.get('start_time')} – {b.get('end_time')}" for b in m.get("best_times") or []),
                        ),
                    )
                    if value
                ),
                safe_esc(f"{pick_i18n_dict(m.get('desc'), norm)} {t3(norm, 'Caution', 'সতর্কতা', 'सावधानी')}: {m.get('caution', '')} {m.get('note') or ''}".strip(), norm),
            ]
            for m in milestones if isinstance(m, dict)
        ]
        parts.append(
            f"<h2>{safe_esc(t3(norm, '4. Activity & Sanskar Muhurat Suitability', '৪. সংস্কার ও শুভকর্ম উপযোগিতা', '4. संस्कार एवं शुभ कार्य उपयुक्तता'), norm)}</h2>"
            + table(t3(norm, "Ceremony|Verdict for the day|What it asks for|Notes & caution", "অনুষ্ঠান|এই দিনের ফল|কী কী চাই|টীকা ও সতর্কতা", "अनुष्ठान|इस दिन का फल|क्या चाहिए|टिप्पणी व सावधानी").split("|"), m_rows)
        )

    if parts:
        pdf.story("".join(parts))

    footer = t3(
        norm,
        f"DivinLink Muhurat | {data.get('date', '')} | {city} | NASA JPL DE440",
        f"DivinLink মুহূর্ত | {data.get('date', '')} | {city} | NASA JPL DE440",
        f"DivinLink मुहूर्त | {data.get('date', '')} | {city} | NASA JPL DE440",
    )
    return pdf.finish(footer)
