"""The Dasha report: every running and coming period of one chart, as an A4 PDF (EN/BN/HI)."""

from __future__ import annotations

import re
from typing import Any

import pymupdf

from app.services.astrology.gochar import SIGNS_BN, SIGNS_EN, SIGNS_HI, house_name
from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    extract_chart_planets,
    kv_box,
    local_times,
    norm_lang,
    pick_lang,
    safe_esc,
    sign_index_from_name,
    t3,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, table, today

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
_YOGINIS = {
    "Mangala": ("Mangala", "মঙ্গলা", "मंगला"),
    "Pingala": ("Pingala", "পিঙ্গলা", "पिंगला"),
    "Dhanya": ("Dhanya", "ধান্যা", "धान्या"),
    "Bhramari": ("Bhramari", "ভ্রামরী", "भ्रामरी"),
    "Bhadrika": ("Bhadrika", "ভদ্রিকা", "भद्रिका"),
    "Ulka": ("Ulka", "উল্কা", "उल्का"),
    "Siddha": ("Siddha", "সিদ্ধা", "सिद्धा"),
    "Sankata": ("Sankata", "সংকটা", "संकटा"),
}
_NATURES = {
    "Benefic": ("Good", "শুভ", "शुभ"),
    "Challenging": ("Testing", "কঠিন", "कठिन"),
    "Neutral": ("Even", "মাঝারি", "सामान्य"),
}
_TRANSIT = {
    "Favorable Transit": ("a good transit", "শুভ গোচর", "शुभ गोचर"),
    "Challenging Transit": ("a testing transit", "কঠিন গোচর", "कठिन गोचर"),
    "Neutral Transit": ("an even transit", "স্বাভাবিক গোচর", "सामान्य गोचर"),
}
_UNITS = {
    "Y": ("years", "বছর", "वर्ष"),
    "M": ("months", "মাস", "माह"),
    "D": ("days", "দিন", "दिन"),
    "H": ("hours", "ঘণ্টা", "घंटे"),
    "min": ("minutes", "মিনিট", "मिनट"),
}
_SPAN_RE = re.compile(r"(\d+)\s*([YMDH])(?:ours?|ays?|onths?)?\b")
_PAGE_REF_RE = re.compile(r"\s*\((?:p|pp|পৃ|पृ)\.[^)]*\)")


def span_text(raw: Any, lang: str) -> str:
    """ "2 Y 8 M 12 D" as "2 years 8 months 12 days"; an M after hours is minutes."""
    text = str(raw or "").strip()
    whole = re.fullmatch(r"([\d.]+)\s*Years?", text)
    if whole:
        return f"{whole[1]} {t3(lang, *_UNITS['Y'])}"
    found = _SPAN_RE.findall(text)
    if not found:
        return text
    out: list[str] = []
    after_hours = False
    for amount, unit in found:
        key = "min" if unit == "M" and after_hours else unit
        after_hours = after_hours or unit == "H"
        if int(amount) or len(found) == 1:
            word = t3(lang, *_UNITS[key])
            out.append(f"{amount} {word[:-1] if lang == 'en' and amount == '1' else word}")
    return " ".join(out)


def generate_dasha_pdf(
    data: dict[str, Any],
    *,
    subject_name: str | None = None,
    lang: str = "en",
) -> bytes:
    """The whole Dasha result as a report. `data` must have been calculated in `lang`."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    signs = {"bn": SIGNS_BN, "hi": SIGNS_HI}.get(norm, SIGNS_EN)

    def w(en: str, bn: str, hi: str) -> str:
        return t3(norm, en, bn, hi)

    def words(text: Any) -> str:
        return local_times(_PAGE_REF_RE.sub("", str(text or "")), norm)

    def say(text: Any) -> str:
        """Text for a cell, with the numbers in the reader's digits."""
        return safe_esc(words(text), norm)

    def planet(name: Any) -> str:
        return t3(norm, *_PLANETS.get(str(name or ""), (str(name or ""),) * 3))

    def yogini(name: Any) -> str:
        return t3(norm, *_YOGINIS.get(str(name or ""), (str(name or ""),) * 3))

    def sign(name: Any) -> str:
        text = str(name or "")
        return signs[SIGNS_EN.index(text)] if text in SIGNS_EN else text

    def day(raw: Any) -> str:
        """14/05/1998 and 1998-05-14 both as 14-05-1998."""
        text = str(raw or "").replace("/", "-")[:10]
        parts = text.split("-")
        return "-".join(reversed(parts)) if len(parts[0]) == 4 else text

    def dates(item: dict[str, Any]) -> str:
        start = item.get("start_date") or item.get("start")
        end = item.get("end_date") or item.get("end")
        return f"{day(start)} – {day(end)}"

    def rows_of(value: Any) -> list[dict[str, Any]]:
        return [x for x in value or [] if isinstance(x, dict)] if isinstance(value, list) else []

    def block(value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}

    now = w("now", "এখন", "अभी")

    def label(text: str, item: dict[str, Any]) -> str:
        mark = f" <span class='good'>({safe_esc(now, norm)})</span>" if item.get("is_current") else ""
        return f"<b>{say(text)}</b>{mark}"

    def heading(text: str, level: int = 2) -> str:
        return f"<h{level}>{safe_esc(text, norm)}</h{level}>"

    def houses(numbers: Any) -> str:
        return ", ".join(str(n) for n in numbers or []) or "–"

    def section(title: str, rows: list[tuple[str, Any]]) -> str:
        return kv_box(title, [(k, words(v)) for k, v in rows if v], norm)

    panchang = block(data.get("panchang"))
    name = subject_name or str(data.get("name") or w("Seeker", "জাতক", "जातक"))
    asc1 = sign_index_from_name(panchang.get("ascendant_sign"), 1)
    moon1 = sign_index_from_name(panchang.get("moon_rashi"), asc1)
    cur = block(data.get("current_running_dasha"))
    ext = block(data.get("dasha_extensions"))
    dashas = rows_of(data.get("dashas"))

    period = w("Period", "সময়কাল", "अवधि")
    lord = w("Lord", "অধিপতি", "स्वामी")
    length = w("Length", "স্থায়িত্ব", "अवधि की लंबाई")
    levels = (
        ("mahadasha", "md", w("Mahadasha", "মহাদশা", "महादशा")),
        ("antardasha", "ad", w("Antardasha", "অন্তর্দশা", "अंतर्दशा")),
        ("pratyantardasha", "pd", w("Pratyantardasha", "প্রত্যন্তর্দশা", "प्रत्यंतर्दशा")),
        ("sookshma_dasha", "sd", w("Sookshma", "সূক্ষ্ম দশা", "सूक्ष्म दशा")),
        ("pran_dasha", "pran", w("Pran", "প্রাণ দশা", "प्राण दशा")),
    )

    # ------------------------------------------------------------------ cover
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK DASHA",
        w(f"Dasha report: {name}", f"দশা রিপোর্ট: {name}", f"दशा रिपोर्ट: {name}"),
        w(
            "Which planet is running your life now, and what comes next",
            "এখন কোন গ্রহ আপনার জীবন চালাচ্ছে, আর এরপর কী আসছে",
            "अभी कौन सा ग्रह आपका जीवन चला रहा है, और आगे क्या आएगा",
        ),
    )
    birth_time = str(data.get("birth_time_formatted") or "")
    clock = re.match(r"(\d{1,2})\s*h:(\d{2})m", birth_time)
    if clock:
        hour = int(clock[1])
        birth_time = f"{hour % 12 or 12}:{clock[2]} {'PM' if hour >= 12 else 'AM'}"
    path = " > ".join(planet(cur.get(key)) for key, _, _ in levels if cur.get(key))
    left = int(cur.get("remaining_days_md") or 0)
    done = round(float(cur.get("percentage_completed_md") or 0))
    meta = [
        (w("Name", "নাম", "नाम"), name),
        (
            w("Birth", "জন্ম", "जन्म"),
            f"{words(data.get('birth_date_formatted'))} | {words(birth_time)} | {data.get('birth_place', '')}",
        ),
        (
            w("Lagna and Moon sign", "লগ্ন ও চন্দ্র রাশি", "लग्न व चंद्र राशि"),
            f"{signs[asc1 - 1]} | {signs[moon1 - 1]}",
        ),
        (
            w("First Mahadasha left at birth", "জন্মের সময় প্রথম মহাদশার বাকি", "जन्म के समय पहली महादशा शेष"),
            f"{planet(dashas[0].get('lord')) if dashas else ''}: {words(span_text(panchang.get('balance_dasha'), norm))}",
        ),
        (w("Running now", "এখন চলছে", "अभी चल रही"), path),
        (
            w("Mahadasha progress", "মহাদশার অগ্রগতি", "महादशा की प्रगति"),
            words(
                w(
                    f"{done}% done, {left} days left",
                    f"{done}% শেষ, {left} দিন বাকি",
                    f"{done}% पूर्ण, {left} दिन शेष",
                )
            ),
        ),
        (w("Report date", "রিপোর্টের তারিখ", "रिपोर्ट की तिथि"), today(norm)),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta, height=144)
    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    for x, first, title in (
        (MARGIN, asc1, w("Lagna chart", "লগ্ন ছক", "लग्न कुंडली")),
        (MARGIN + chart_w + 16, moon1, w("Moon chart", "চন্দ্র ছক", "चंद्र कुंडली")),
    ):
        placed = [
            {**p, "house": (int(p["sign_index"]) - first + 1) % 12 + 1} if p.get("sign_index") is not None else p
            for p in rows_of(data.get("planets"))
        ]
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(x, next_y, x + chart_w, next_y + chart_w + 18),
            asc_sign=first,
            planets=extract_chart_planets(placed, asc_sign_1_based=first),
            title=title,
        )
    batch.flush()

    parts: list[str] = []

    # ------------------------------------------------- the five running periods
    running = []
    for key, short, title in levels:
        if not cur.get(key):
            continue
        share = cur.get(f"percentage_completed_{short}")
        running.append([
            say(title),
            f"<b>{say(planet(cur.get(key)))}</b>",
            say(f"{day(cur.get(f'{short}_start'))} – {day(cur.get(f'{short}_end'))}"),
            say(f"{round(float(share))}%") if share is not None else "–",
        ])
    if running:
        parts.append(
            heading(w("The five periods running now", "এখন চলা পাঁচ স্তরের দশা", "अभी चल रही पाँच स्तरों की दशा"))
            + table([w("Level", "স্তর", "स्तर"), lord, period, w("Done", "শেষ", "पूर्ण")], running)
        )
    small = [
        [
            label(planet(s.get("lord")), s),
            say(f"{day(s.get('start_date'))} {s.get('start_time') or ''}"),
            say(f"{day(s.get('end_date'))} {s.get('end_time') or ''}"),
            say(span_text(s.get("duration"), norm)),
        ]
        for s in rows_of(cur.get("sookshma_periods"))
    ]
    if small:
        parts.append(
            heading(
                w(
                    "Sookshma periods of this Pratyantardasha",
                    "এই প্রত্যন্তর্দশার সূক্ষ্ম দশাগুলি",
                    "इस प्रत्यंतर्दशा की सूक्ष्म दशाएँ",
                ),
                3,
            )
            + table([lord, w("From", "শুরু", "आरंभ"), w("To", "শেষ", "समाप्ति"), length], small)
        )

    # ------------------------------------------------------- change of periods
    sandhi = block(data.get("dasha_sandhi_chidra"))
    if sandhi.get("is_in_chidra_dasha") or sandhi.get("is_in_dasha_sandhi"):
        fresh = sandhi.get("sandhi_phase") == "fresh"
        parts.append(
            section(
                w("At the turn of a Mahadasha", "মহাদশা বদলের সময়", "महादशा परिवर्तन का समय"),
                [
                    (w("Sandhi", "দশা-সন্ধি", "दशा संधि"), sandhi.get("sandhi_message")),
                    (w("Chidra Dasha", "ছিদ্র দশা", "छिद्र दशा"), sandhi.get("chidra_message")),
                    (
                        w("Next Mahadasha", "পরের মহাদশা", "अगली महादशा"),
                        "" if fresh else f"{planet(sandhi.get('next_md_lord'))}, {day(sandhi.get('transition_date'))}",
                    ),
                    (w("Take care", "সাবধানতা", "सावधानी"), " ".join(sandhi.get("precautions") or [])),
                    (w("Remedy", "প্রতিকার", "उपाय"), " ".join(sandhi.get("remedial_measures") or [])),
                ],
            )
        )

    # ------------------------------------------------------ dasha and transits
    syn = block(data.get("dasha_transit_synergy"))
    if syn.get("synergy_verdict"):

        def transit(short: str) -> str:
            nature = str(syn.get(f"{short}_transit_nature") or "")
            place = house_name(int(syn.get(f"{short}_transit_house_from_moon") or 1), norm)
            return w(
                f"{planet(syn.get(f'{short}_lord'))} in {syn.get(f'{short}_transit_sign')}, {place} from your Moon",
                f"{planet(syn.get(f'{short}_lord'))} {syn.get(f'{short}_transit_sign')} রাশিতে, চন্দ্র থেকে {place}",
                f"{planet(syn.get(f'{short}_lord'))} {syn.get(f'{short}_transit_sign')} राशि में, चंद्र से {place}",
            ) + f" ({t3(norm, *_TRANSIT.get(nature, (nature,) * 3))})"

        parts.append(
            section(
                w("Your Dasha lords in the sky", "আকাশে আপনার দশাপতিরা", "आकाश में आपके दशा स्वामी"),
                [
                    (levels[0][2], transit("md")),
                    (levels[1][2], transit("ad")),
                    (w("Sade Sati", "সাড়ে সাতি", "साढ़ेसाती"), syn.get("sade_sati_description")),
                    (w("Together", "মিলিয়ে", "कुल मिलाकर"), f"{syn.get('synergy_score', 50)}/100"),
                ],
            )
        )

    # -------------------------------------------------- Mahadashas of the life
    life = {str(x.get("lord")): x for x in rows_of(data.get("dasha_life_timeline"))}
    if dashas:
        parts.append(
            heading(w("The Mahadashas of your life", "আপনার জীবনের মহাদশাগুলি", "आपके जीवन की महादशाएँ"))
            + table(
                [levels[0][2], period, w("Age", "বয়স", "आयु"), length, w("Theme", "মূল সুর", "मुख्य भाव")],
                [
                    [
                        label(planet(md.get("lord")), md),
                        say(dates(md)),
                        say(f"{seg['age_start']}–{seg['age_end']}") if (seg := life.get(str(md.get("lord")))) else "–",
                        say(span_text(md.get("duration"), norm)),
                        say(block(md.get("insight")).get("overview") or (seg or {}).get("theme")),
                    ]
                    for md in dashas
                ],
            )
        )
        running_at = next((i for i, md in enumerate(dashas) if md.get("is_current")), 0)
        for md in dashas[running_at : running_at + 3]:
            who = planet(md.get("lord"))
            parts.append(
                heading(
                    w(f"Antardashas of {who}", f"{who} মহাদশার অন্তর্দশা", f"{who} महादशा की अंतर्दशाएँ"), 3
                )
                + table(
                    [levels[1][2], period, length],
                    [
                        [label(planet(ad.get("lord")), ad), say(dates(ad)), say(span_text(ad.get("duration"), norm))]
                        for ad in rows_of(md.get("sub_periods"))
                    ],
                )
            )

        reading = block(dashas[running_at].get("insight"))
        if reading:
            who = planet(dashas[running_at].get("lord"))
            parts.append(
                section(
                    w(f"Living well in {who}'s Mahadasha", f"{who} মহাদশায় কীভাবে চলবেন", f"{who} की महादशा में कैसे चलें"),
                    [
                        (w("In short", "সংক্ষেপে", "संक्षेप में"), reading.get("overview")),
                        (w("Work and money", "কর্ম ও অর্থ", "कार्य व धन"), reading.get("career_and_wealth")),
                        (w("Do", "করুন", "करें"), "; ".join(reading.get("favorable_actions") or [])),
                        (w("Avoid", "এড়িয়ে চলুন", "बचें"), "; ".join(reading.get("cautions_and_pitfalls") or [])),
                        (w("Remedies", "প্রতিকার", "उपाय"), "; ".join(reading.get("remedies") or [])),
                        (w("Day", "বার", "वार"), reading.get("lucky_day")),
                        (w("Colour", "রং", "रंग"), reading.get("lucky_color")),
                        (w("Deity", "দেবতা", "देवता"), reading.get("deity")),
                        (w("Seed mantra", "বীজ মন্ত্র", "बीज मंत्र"), reading.get("beej_mantra")),
                        (w("Gayatri mantra", "গায়ত্রী মন্ত্র", "गायत्री मंत्र"), reading.get("gayatri_mantra")),
                    ],
                )
            )

    # --------------------------------------- what each planet's period gives you
    phala = rows_of(data.get("personalized_dasha_phala"))
    if phala:
        cells = []
        for p in phala:
            score = int(p.get("favorability_score") or 50)
            tone = "good" if score >= 60 else "bad" if score < 45 else "mid"
            cells.append([
                f"<b>{say(planet(p.get('planet')))}</b><br/><span class='small'>{say(p.get('functional_nature'))}<br/>"
                f"{say(p.get('sign_placed'))}, {say(house_name(int(p.get('house_placed') or 1), norm))}</span>",
                f"<span class='{tone}'>{say(score)}</span>",
                "<br/>".join(
                    f"<b>{say(title)}:</b> {say(p.get(key))}"
                    for key, title in (
                        ("career_impact", w("Work", "কর্ম", "कार्य")),
                        ("wealth_impact", w("Money", "অর্থ", "धन")),
                        ("relationship_impact", w("Relationships", "সম্পর্ক", "संबंध")),
                        ("health_impact", w("Health", "স্বাস্থ্য", "स्वास्थ्य")),
                    )
                    if p.get(key)
                ),
                f"{say(p.get('recommended_remedy'))}<br/>{say(p.get('gemstone_warning'))}",
            ])
        parts.append(
            heading(
                w(
                    "What each planet's Dasha brings in your chart",
                    "আপনার ছকে কোন গ্রহের দশা কী দেয়",
                    "आपकी कुंडली में किस ग्रह की दशा क्या देती है",
                )
            )
            + table(
                [
                    w("Planet", "গ্রহ", "ग्रह"),
                    w("Score", "স্কোর", "अंक"),
                    w("Result", "ফল", "फल"),
                    w("Remedy and gem", "প্রতিকার ও রত্ন", "उपाय व रत्न"),
                ],
                cells,
            )
        )

    # ------------------------------------------------------------------ Yogini
    yog = block(data.get("yogini_dasha"))
    if yog.get("periods"):
        parts.append(
            heading(w("Yogini Dasha (36 years)", "যোগিনী দশা (৩৬ বছর)", "योगिनी दशा (36 वर्ष)"))
            + f"<p class='lead'>{say(yog.get('verdict'))}</p>"
            + table(
                [w("Yogini", "যোগিনী", "योगिनी"), lord, period, w("Nature", "প্রকৃতি", "प्रकृति")],
                [
                    [
                        label(yogini(p.get("name")), p),
                        say(planet(p.get("ruler_planet"))),
                        say(dates(p)),
                        say(t3(norm, *_NATURES.get(str(p.get("nature")), (str(p.get("nature") or ""),) * 3))),
                    ]
                    for p in rows_of(yog.get("periods"))
                ],
            )
        )

    # ------------------------------------------------------------------ KP
    kp = block(ext.get("kp_dba_activation"))
    if kp.get("events"):
        parts.append(
            heading(w("What these periods can bring (KP)", "এই দশা কী ঘটাতে পারে (কেপি)", "ये दशाएँ क्या दे सकती हैं (केपी)"))
            + table(
                [
                    w("Area", "ক্ষেত্র", "क्षेत्र"),
                    w("Now", "এখন", "अभी"),
                    w("Helping houses", "সহায়ক ভাব", "सहायक भाव"),
                    w("Opposing houses", "বাধার ভাব", "बाधक भाव"),
                ],
                [
                    [
                        f"<b>{say(e.get('domain'))}</b>",
                        f"<span class='{ {'positive': 'good', 'caution': 'bad'}.get(str(e.get('tone')), 'mid') }'>"
                        f"{say(e.get('status'))}</span>",
                        say(houses(e.get("matched_houses"))),
                        say(houses(e.get("caution_houses"))),
                    ]
                    for e in rows_of(kp.get("events"))
                ],
            )
            + f"<p>{say(kp.get('rp_verdict'))} {say(kp.get('retrograde_note'))}</p>"
        )

    # -------------------------------------------------------- the other systems
    chara = block(ext.get("chara_dasha"))
    kala = block(ext.get("kalachakra_dasha"))
    ashto = block(ext.get("ashtottari_dasha"))
    mudda = block(ext.get("mudda_dasha"))
    numbers = block(ext.get("numerology_dasha"))
    years = w("Years", "বছর", "वर्ष")
    sign_word = w("Sign", "রাশি", "राशि")
    if chara.get("periods"):
        parts.append(
            heading(w("Jaimini Chara Dasha", "জৈমিনি চর দশা", "जैमिनी चर दशा"))
            + table(
                [sign_word, lord, period, years],
                [
                    [label(sign(p.get("sign")), p), say(planet(p.get("lord"))), say(dates(p)), say(p.get("years"))]
                    for p in rows_of(chara.get("periods"))
                ],
            )
        )
    if kala.get("periods"):
        parts.append(
            heading(w("Kalachakra Dasha", "কালচক্র দশা", "कालचक्र दशा"))
            + table(
                [sign_word, period, years, w("Movement", "গতি", "गति")],
                [
                    [
                        label(p.get("sign_local") or sign(p.get("sign")), p),
                        say(dates(p)),
                        say(p.get("years")),
                        say(p.get("gati_local")),
                    ]
                    for p in rows_of(kala.get("periods"))
                ],
            )
        )
    if ashto.get("periods"):
        parts.append(
            heading(w("Ashtottari Dasha (108 years)", "অষ্টোত্তরী দশা (১০৮ বছর)", "अष्टोत्तरी दशा (108 वर्ष)"))
            + (f"<p class='lead'>{say(ashto.get('applicability'))}</p>" if ashto.get("applicability") else "")
            + table(
                [lord, period, years],
                [
                    [label(p.get("lord_local") or planet(p.get("lord")), p), say(dates(p)), say(p.get("years"))]
                    for p in rows_of(ashto.get("periods"))
                ],
            )
        )
    if mudda.get("periods"):
        parts.append(
            heading(w("Mudda Dasha of this year", "এই বছরের মুদ্দা দশা", "इस वर्ष की मुद्दा दशा"))
            + table(
                [lord, period],
                [[label(planet(p.get("lord")), p), say(dates(p))] for p in rows_of(mudda.get("periods"))],
            )
        )
    if numbers.get("timeline"):
        parts.append(
            heading(w("Number Dasha", "অঙ্ক দশা", "अंक दशा"))
            + table(
                [w("Number", "সংখ্যা", "अंक"), lord, period],
                [
                    [label(str(p.get("number")), p), say(planet(p.get("planet"))), say(dates(p))]
                    for p in rows_of(numbers.get("timeline"))
                ],
            )
        )

    # --------------------------------------------------------- body and remedies
    watch = rows_of(block(ext.get("bnn_and_medical")).get("medical_organ_watch"))
    if watch:
        parts.append(
            section(
                w("Health to look after", "শরীরের যত্ন", "स्वास्थ्य का ध्यान"),
                [
                    (planet(m.get("planet")), f"{m.get('status')}: {m.get('organ_focus')}. {m.get('sign_anatomy')}")
                    for m in watch
                ],
            )
        )
    dyn = block(ext.get("dynamic_remedies"))
    if dyn:
        rows: list[tuple[str, Any]] = []
        for short, title in (("md", levels[0][2]), ("ad", levels[1][2])):
            who = f"{planet(dyn.get(f'{short}_planet'))} ({title})"
            rows.append((who, f"{dyn.get(f'{short}_day', '')} | {dyn.get(f'{short}_beej_mantra', '')}"))
            rows.append((w("Charity", "দান", "दान"), dyn.get(f"{short}_charity")))
        rows.extend((pick_lang(d, "name", norm), d.get("remedy")) for d in rows_of(dyn.get("lal_kitab_debts")))
        parts.append(section(w("Remedies for this time", "এই সময়ের প্রতিকার", "इस समय के उपाय"), rows))

    if parts:
        pdf.story("".join(parts))
    return pdf.finish(
        w(f"DivinLink Dasha | {name}", f"DivinLink দশা | {name}", f"DivinLink दशा | {name}")
    )
