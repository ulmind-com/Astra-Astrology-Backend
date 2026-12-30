"""The KP report: what a chart (or one numbered question) promises, and when, as an A4 PDF (EN/BN/HI)."""

from __future__ import annotations

import re
from typing import Any

import pymupdf

from app.services.astrology import kp_words
from app.services.astrology.gochar import SIGNS_BN, SIGNS_EN, SIGNS_HI, house_name
from app.services.report_store.dasha_pdf import span_text
from app.services.report_store.pdf_helpers import (
    draw_cover_summary_box,
    kv_box,
    local_times,
    norm_lang,
    safe_esc,
    sign_index_from_name,
    t3,
)
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, table, today

_AYANAMSAS = {
    "Krishnamurti": ("KP", "কেপি", "केपी"),
    "KP New": ("New KP", "নতুন কেপি", "नया केपी"),
    "Lahiri": ("Lahiri", "লাহিড়ী", "लाहिरी"),
    "Raman": ("Raman", "রমন", "रमन"),
    "Yukteshwar": ("Yukteshwar", "যুক্তেশ্বর", "युक्तेश्वर"),
    "Surya": ("Surya Siddhanta", "সূর্য সিদ্ধান্ত", "सूर्य सिद्धांत"),
    "Pushya": ("True Pushya", "পুষ্য", "पुष्य"),
}
_ASPECTS = {
    "Conjunction": ("together", "একসঙ্গে", "साथ"),
    "Sextile": ("60° apart, helpful", "৬০° দূরে, সহায়ক", "60° दूर, सहायक"),
    "Square": ("90° apart, tense", "৯০° দূরে, টানাপোড়েন", "90° दूर, खिंचाव"),
    "Trine": ("120° apart, very helpful", "১২০° দূরে, খুব সহায়ক", "120° दूर, बहुत सहायक"),
    "Opposition": ("facing each other", "মুখোমুখি", "आमने-सामने"),
}
_TONES = {"positive": "good", "yes": "good", "caution": "bad", "negative": "bad", "no": "bad"}
_CLOCK_RE = re.compile(r"(\d{1,2})\s*h:(\d{2})m")


def _clock(raw: Any) -> str:
    """ "09 h:35m:00s" as "9:35 AM"."""
    found = _CLOCK_RE.search(str(raw or ""))
    if not found:
        return str(raw or "")
    hour = int(found[1])
    return f"{hour % 12 or 12}:{found[2]} {'PM' if hour >= 12 else 'AM'}"


def _chart_planets(planets: list[dict[str, Any]], key: str) -> list[tuple[str, int, bool]]:
    return [
        (str(p.get("name")), int(p.get(key) or 0), bool(p.get("is_retrograde")))
        for p in planets
        if p.get("name") and 1 <= int(p.get(key) or 0) <= 12
    ]


def generate_kp_pdf(
    data: dict[str, Any],
    *,
    subject_name: str | None = None,
    lang: str = "en",
) -> bytes:
    """The whole KP result as a report. `data` must have been calculated in `lang`."""
    norm = norm_lang(lang)
    pdf = ReportPdf(norm)
    signs = {"bn": SIGNS_BN, "hi": SIGNS_HI}.get(norm, SIGNS_EN)

    def w(en: str, bn: str, hi: str) -> str:
        return t3(norm, en, bn, hi)

    def words(text: Any) -> str:
        return local_times(text, norm)

    def say(text: Any) -> str:
        return safe_esc(words(text), norm)

    def planet(name: Any) -> str:
        """A planet in the reader's language; "Mercury (Budha)" counts as Mercury."""
        return kp_words.planet(str(name or "").split("(")[0].strip(), norm)

    def planets_of(names: Any) -> str:
        return ", ".join(planet(n) for n in names or []) or "–"

    def sign(name: Any) -> str:
        text = str(name or "")
        return signs[SIGNS_EN.index(text)] if text in SIGNS_EN else text

    def numbers(values: Any) -> str:
        return ", ".join(str(v) for v in values or []) or "–"

    def dates(item: dict[str, Any]) -> str:
        start, end = str(item.get("start_date") or ""), str(item.get("end_date") or "")
        return start if start == end else f"{start} – {end}"

    def rows_of(value: Any) -> list[dict[str, Any]]:
        return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []

    def block(value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}

    def heading(text: str, level: int = 2) -> str:
        return f"<h{level}>{safe_esc(text, norm)}</h{level}>"

    def lead(text: str) -> str:
        return f"<p class='lead'>{safe_esc(text, norm)}</p>"

    def section(title: str, rows: list[tuple[str, Any]]) -> str:
        return kv_box(title, [(k, words(v)) for k, v in rows if v], norm)

    def toned(text: Any, tone: Any) -> str:
        return f"<span class='{_TONES.get(str(tone), 'mid')}'>{say(text)}</span>"

    def label(text: str, current: Any) -> str:
        mark = f" <span class='good'>({say(w('now', 'এখন', 'अभी'))})</span>" if current else ""
        return f"<b>{say(text)}</b>{mark}"

    panchang = block(data.get("panchang"))
    horary = block(data.get("horary_details"))
    ext = block(data.get("kp_extensions"))
    planets = rows_of(data.get("planets"))
    dashas = rows_of(data.get("dashas"))
    asc1 = sign_index_from_name(panchang.get("ascendant_sign"), 1)
    moon1 = sign_index_from_name(panchang.get("moon_rashi"), asc1)
    name = subject_name or str(data.get("name") or w("Seeker", "জাতক", "जातक"))

    planet_word = w("Planet", "গ্রহ", "ग्रह")
    house_word = w("House", "ভাব", "भाव")
    sign_word = w("Sign", "রাশি", "राशि")
    period = w("Period", "সময়কাল", "अवधि")
    sign_lord = w("Sign lord", "রাশিপতি", "राशि स्वामी")
    star_lord = w("Star lord", "নক্ষত্রপতি", "नक्षत्र स्वामी")
    sub_lord = w("Sub lord", "উপপতি", "उप स्वामी")
    sub_sub = w("Sub-sub lord", "উপ-উপপতি", "उप-उप स्वामी")

    # ------------------------------------------------------------------ cover
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK KP",
        w(f"KP report: {name}", f"কেপি রিপোর্ট: {name}", f"केपी रिपोर्ट: {name}"),
        w(
            "What your chart promises, and when it can happen",
            "আপনার ছক কী দেয়, আর কখন তা ঘটতে পারে",
            "आपकी कुंडली क्या देती है, और यह कब हो सकता है",
        ),
    )
    raw_ayanamsa = str(panchang.get("ayanamsa_name") or "")
    ayanamsa = next((t3(norm, *v) for k, v in _AYANAMSAS.items() if k in raw_ayanamsa), raw_ayanamsa)
    moment = (
        f"{words(data.get('birth_date_formatted'))} | {words(_clock(data.get('birth_time_formatted')))}"
        f" | {data.get('birth_place') or ''}"
    )
    meta = [(w("Name", "নাম", "नाम"), name)]
    if horary.get("horary_number"):
        meta.append((w("Question number", "প্রশ্নের সংখ্যা", "प्रश्न की संख्या"), words(horary["horary_number"])))
    meta += [
        (
            w("Moment and place", "মুহূর্ত ও স্থান", "समय व स्थान") if horary else w("Birth", "জন্ম", "जन्म"),
            moment,
        ),
        (
            w("Lagna and Moon sign", "লগ্ন ও চন্দ্র রাশি", "लग्न व चंद्र राशि"),
            f"{signs[asc1 - 1]} {words(panchang.get('ascendant_degree_formatted'))} | {signs[moon1 - 1]}",
        ),
        (
            w("Dasha left at the start", "শুরুতে দশার বাকি", "आरंभ में दशा शेष"),
            f"{planet(dashas[0].get('lord')) if dashas else ''}: {words(span_text(panchang.get('balance_dasha'), norm))}",
        ),
        (
            w("Ayanamsa", "অয়নাংশ", "अयनांश"),
            f"{ayanamsa}, {words(round(float(panchang.get('ayanamsa_degrees') or 0), 3))}°",
        ),
        (w("Report date", "রিপোর্টের তারিখ", "रिपोर्ट की तिथि"), today(norm)),
    ]
    next_y = draw_cover_summary_box(pdf, page, batch, y, meta, height=144)
    chart_w = (A4.width - 2 * MARGIN - 16) / 2.0
    for x, key, title in (
        (MARGIN, "rashi_house", w("Birth chart by sign", "রাশি ছক", "राशि कुंडली")),
        (MARGIN + chart_w + 16, "bhav_house", w("Chart by house", "ভাব ছক", "भाव कुंडली")),
    ):
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(x, next_y, x + chart_w, next_y + chart_w + 18),
            asc_sign=asc1,
            planets=_chart_planets(planets, key),
            title=title,
        )
    batch.flush()

    parts: list[str] = []

    # -------------------------------------------------------- the four answers
    answers = rows_of(data.get("unified_event_timing"))
    if answers:
        parts.append(
            heading(w("Four big questions, and when", "চারটি বড় প্রশ্ন, আর কখন", "चार बड़े प्रश्न, और कब"))
        )
        for a in answers:
            windows = "; ".join(
                f"{planet(x.get('md_lord'))} – {planet(x.get('ad_lord'))} – {planet(x.get('pd_lord'))}: {dates(x)}"
                for x in rows_of(a.get("timing_windows"))[:4]
            )
            parts.append(
                section(
                    str(a.get("question_title") or ""),
                    [
                        (
                            w("Answer", "উত্তর", "उत्तर"),
                            f"{a.get('answer_badge', '')} ({a.get('promise_score', 0)}/100). {a.get('recommendation_tag', '')}",
                        ),
                        (w("Why", "কেন", "क्यों"), a.get("summary")),
                        (w("When", "কখন", "कब"), a.get("timing_verdict")),
                        (w("Good periods", "ভালো সময়গুলি", "अच्छी अवधियाँ"), windows),
                    ],
                )
            )

    # ------------------------------------------------------------- life events
    events = rows_of(data.get("life_events"))
    if events:
        parts.append(
            heading(w("Eight parts of life", "জীবনের আটটি ক্ষেত্র", "जीवन के आठ क्षेत्र"))
            + table(
                [
                    w("Area", "ক্ষেত্র", "क्षेत्र"),
                    w("Promise", "সম্ভাবনা", "संभावना"),
                    w("What it means", "অর্থ", "अर्थ"),
                ],
                [
                    [
                        f"<b>{say(e.get('title'))}</b><br/><span class='small'>{say(house_name(int(e.get('primary_cusp') or 1), norm))}, "
                        f"{say(planet(e.get('cuspal_sub_lord')))}</span>",
                        "<span class='{}'>{}</span><br/>{}".format(
                            "good" if (score := int(e.get("promise_score") or 0)) >= 60 else "mid" if score >= 40 else "bad",
                            say(f"{score}/100"),
                            say(e.get("verdict")),
                        ),
                        f"{say(e.get('description'))} {say(e.get('timing_hint'))}",
                    ]
                    for e in events
                ],
            )
        )

    # ------------------------------------------------------------ fifty questions
    queries = rows_of(ext.get("comprehensive_queries"))
    if queries:
        parts.append(heading(w("Fifty questions answered", "পঞ্চাশটি প্রশ্নের উত্তর", "पचास प्रश्नों के उत्तर")))
        for group in dict.fromkeys(str(q.get("category_label") or "") for q in queries):
            parts.append(
                heading(group, 3)
                + table(
                    [
                        w("Question", "প্রশ্ন", "प्रश्न"),
                        w("Answer", "উত্তর", "उत्तर"),
                        w("Deciding planet", "নির্ণায়ক গ্রহ", "निर्णायक ग्रह"),
                        w("Helping houses", "সহায়ক ভাব", "सहायक भाव"),
                        w("Opposing houses", "বাধার ভাব", "बाधक भाव"),
                    ],
                    [
                        [
                            f"<b>{say(q.get('title'))}</b>"
                            + (f"<br/><span class='small'>{say(q.get('book_note'))}</span>" if q.get("book_note") else ""),
                            toned(q.get("status"), q.get("tone")),
                            say(q.get("csl")),
                            say(numbers(q.get("fav_hits"))),
                            say(numbers(q.get("neg_hits"))),
                        ]
                        for q in queries
                        if str(q.get("category_label") or "") == group
                    ],
                )
            )

    # -------------------------------------------------------- cusps and planets
    cusps = rows_of(data.get("cusps"))
    if cusps:
        parts.append(
            heading(w("The twelve houses and their lords", "বারোটি ভাব ও তাদের অধিপতি", "बारह भाव और उनके स्वामी"))
            + lead(
                w(
                    "The sub lord decides whether a house gives its result.",
                    "কোনো ভাব ফল দেবে কি না, তা ঠিক করে তার উপপতি।",
                    "कोई भाव फल देगा या नहीं, यह उसका उप स्वामी तय करता है।",
                )
            )
            + table(
                [house_word, sign_word, sign_lord, star_lord, sub_lord, sub_sub],
                [
                    [
                        say(c.get("cusp")),
                        say(f"{sign(c.get('sign'))} {c.get('degree_formatted', '')}"),
                        say(planet(c.get("sign_lord"))),
                        say(planet(c.get("star_lord"))),
                        f"<b>{say(planet(c.get('sub_lord')))}</b>",
                        say(planet(c.get("sub_sub_lord"))),
                    ]
                    for c in cusps
                ],
            )
        )
    if planets:

        def marks(p: dict[str, Any]) -> str:
            found = [
                w("moving backwards", "বক্রী", "वक्री") if p.get("is_retrograde") else "",
                w("star left free", "নক্ষত্র খালি", "नक्षत्र खाली") if p.get("is_untenanted") else "",
            ]
            text = ", ".join(x for x in found if x)
            return f"<br/><span class='small'>{say(text)}</span>" if text else ""

        parts.append(
            heading(w("The nine planets", "নয়টি গ্রহ", "नौ ग्रह"))
            + table(
                [planet_word, sign_word, house_word, sign_lord, star_lord, sub_lord, sub_sub],
                [
                    [
                        f"<b>{say(planet(p.get('name')))}</b>{marks(p)}",
                        say(f"{sign(p.get('sign'))} {p.get('degree_formatted', '')}"),
                        say(p.get("bhav_house")),
                        say(planet(p.get("sign_lord"))),
                        say(planet(p.get("star_lord"))),
                        f"<b>{say(planet(p.get('sub_lord')))}</b>",
                        say(planet(p.get("sub_sub_lord"))),
                    ]
                    for p in planets
                ],
            )
        )
    scripts = rows_of(ext.get("planet_scripts"))
    if scripts:
        parts.append(
            heading(w("How each planet gives its result", "প্রতিটি গ্রহ কীভাবে ফল দেয়", "हर ग्रह कैसे फल देता है"))
            + lead(
                w(
                    "The planet starts the matter, its star lord shows the result, and its sub lord approves it or not.",
                    "গ্রহ কাজ শুরু করে, নক্ষত্রপতি ফল দেখায়, আর উপপতি সেই ফলে সায় দেয় বা দেয় না।",
                    "ग्रह बात शुरू करता है, नक्षत्र स्वामी फल दिखाता है, और उप स्वामी उस पर हाँ या ना कहता है।",
                )
            )
            + table(
                [planet_word, star_lord, sub_lord, w("Verdict", "সিদ্ধান্ত", "निर्णय")],
                [
                    [
                        f"<b>{say(s.get('planet'))}</b><br/><span class='small'>{say(house_name(int(s.get('bhav_house') or 1), norm))}</span>",
                        f"{say(s.get('star_lord'))}: {say(numbers(s.get('star_houses')))}",
                        f"{say(s.get('sub_lord'))}: {say(numbers(s.get('sub_houses')))}",
                        toned(s.get("sub_quality"), s.get("tone")),
                    ]
                    for s in scripts
                ],
            )
        )

    # ----------------------------------------------------------- significators
    grades = [
        w("Strongest", "সবচেয়ে প্রবল", "सबसे प्रबल"),
        w("Second", "দ্বিতীয়", "दूसरा"),
        w("Third", "তৃতীয়", "तीसरा"),
        w("Fourth", "চতুর্থ", "चौथा"),
    ]
    keys = ("level_a", "level_b", "level_c", "level_d")
    by_planet = rows_of(data.get("planet_significators"))
    by_house = rows_of(data.get("house_significators"))
    if by_planet:
        parts.append(
            heading(w("Which houses each planet carries", "কোন গ্রহ কোন ভাবের ফল দেয়", "कौन सा ग्रह किन भावों का फल देता है"))
            + table(
                [planet_word, *grades],
                [
                    [f"<b>{say(planet(s.get('planet')))}</b>", *(say(numbers(s.get(k))) for k in keys)]
                    for s in by_planet
                ],
            )
        )
    if by_house:
        parts.append(
            heading(w("Which planets carry each house", "কোন ভাবের ফল কোন গ্রহ দেয়", "किस भाव का फल कौन से ग्रह देते हैं"))
            + table(
                [house_word, *grades],
                [[f"<b>{say(h.get('house'))}</b>", *(say(planets_of(h.get(k))) for k in keys)] for h in by_house],
            )
        )

    # -------------------------------------------------- ruling planets and time
    rulers = [
        (title, rp)
        for key, title in (
            ("ruling_planets_casting", w("Now", "এখন", "अभी")),
            (
                "ruling_planets_dob",
                w("At the moment of asking", "প্রশ্নের মুহূর্তে", "प्रश्न के समय")
                if horary
                else w("At birth", "জন্মের সময়", "जन्म के समय"),
            ),
        )
        if (rp := block(data.get(key)))
    ]
    if rulers:
        parts.append(
            heading(w("Ruling planets", "শাসক গ্রহ", "शासक ग्रह"))
            + table(
                ["", *(title for title, _ in rulers)],
                [
                    [f"<b>{say(text)}</b>", *(say(planet(rp.get(key))) for _, rp in rulers)]
                    for key, text in (
                        ("lagna_nakshatra_lord", w("Star of the Lagna", "লগ্নের নক্ষত্রপতি", "लग्न का नक्षत्र स्वामी")),
                        ("lagna_rashi_lord", w("Sign of the Lagna", "লগ্নের রাশিপতি", "लग्न का राशि स्वामी")),
                        ("lagna_sub_lord", w("Sub lord of the Lagna", "লগ্নের উপপতি", "लग्न का उप स्वामी")),
                        ("moon_nakshatra_lord", w("Star of the Moon", "চন্দ্রের নক্ষত্রপতি", "चंद्र का नक्षत्र स्वामी")),
                        ("moon_rashi_lord", w("Sign of the Moon", "চন্দ্রের রাশিপতি", "चंद्र का राशि स्वामी")),
                        ("moon_sub_lord", w("Sub lord of the Moon", "চন্দ্রের উপপতি", "चंद्र का उप स्वामी")),
                        ("day_lord", w("Lord of the day", "বারের অধিপতি", "वार का स्वामी")),
                    )
                ]
                + [
                    [f"<b>{say(text)}</b>", *(say(planets_of(rp.get(key))) for _, rp in rulers)]
                    for key, text in (
                        ("fruitful_planets", w("Give results", "ফল দেয়", "फल देते हैं")),
                        ("discarded_planets", w("Left out", "বাদ", "छोड़े गए")),
                    )
                ],
            )
        )
    pin = block(ext.get("rp_transit_pinpointer"))
    windows = [
        [
            f"<b>{say(title)}</b>",
            "<br/>".join(
                say(f"{dates(x)} ({x.get('sign')}, {x.get('star_lord')})") for x in rows_of(pin.get(key))
            ),
        ]
        for key, title in (
            ("jupiter_year_windows", w("Year, by Jupiter", "বছর, বৃহস্পতি থেকে", "वर्ष, बृहस्पति से")),
            ("sun_month_windows", w("Month, by the Sun", "মাস, সূর্য থেকে", "माह, सूर्य से")),
            ("moon_day_windows", w("Day, by the Moon", "দিন, চন্দ্র থেকে", "दिन, चंद्र से")),
            ("lagna_hour_windows", w("Hour, by the Lagna", "ঘণ্টা, লগ্ন থেকে", "घंटा, लग्न से")),
        )
        if rows_of(pin.get(key))
    ]
    if windows:
        parts.append(
            heading(w("When the ruling planets open the door", "শাসক গ্রহ কখন পথ খোলে", "शासक ग्रह कब रास्ता खोलते हैं"), 3)
            + table(["", w("Good times", "ভালো সময়", "अच्छा समय")], windows)
            + f"<p>{say(pin.get('lagna_hour_rule'))}</p>"
        )

    # ------------------------------------------------------------------- dasha
    if dashas:
        parts.append(
            heading(w("Your Mahadashas", "আপনার মহাদশা", "आपकी महादशाएँ"))
            + table(
                [planet_word, period, w("Theme", "মূল সুর", "मुख्य भाव")],
                [
                    [
                        label(planet(md.get("lord")), md.get("is_current")),
                        say(dates(md)),
                        say(block(md.get("insight")).get("overview")),
                    ]
                    for md in dashas
                ],
            )
        )
        running = next((md for md in dashas if md.get("is_current")), None)
        if running:
            who = planet(running.get("lord"))
            parts.append(
                heading(w(f"Antardashas of {who}", f"{who} মহাদশার অন্তর্দশা", f"{who} महादशा की अंतर्दशाएँ"), 3)
                + table(
                    [planet_word, period],
                    [
                        [label(planet(ad.get("lord")), ad.get("is_current")), say(dates(ad))]
                        for ad in rows_of(running.get("sub_periods"))
                    ],
                )
            )
    entries = rows_of(ext.get("dasha_pravesh"))
    if entries:
        parts.append(
            heading(w("What each new period opens with", "নতুন দশা কী নিয়ে শুরু হয়", "नई दशा क्या लेकर शुरू होती है"))
            + table(
                [w("Dasha", "দশা", "दशा"), period, w("Reading", "ফল", "फल")],
                [
                    [
                        label(f"{e.get('md_lord')} – {e.get('ad_lord')}", e.get("is_current")),
                        say(dates(e)),
                        say(e.get("verdict")),
                    ]
                    for e in entries
                ],
            )
        )

    # ------------------------------------------------- work, home, partner, body
    deep = block(ext.get("deep_life_insights"))
    work, home, partner = (
        block(deep.get(k)) for k in ("career_selector", "property_loan", "relationship_profile")
    )
    parts.append(
        section(
            w("Work, home and partner", "কর্ম, গৃহ ও সঙ্গী", "कार्य, घर और साथी"),
            [
                (w("Best field of work", "কাজের সেরা ক্ষেত্র", "काम का सबसे अच्छा क्षेत्र"), work.get("golden_domain")),
                (w("Money now", "এখন অর্থ", "अभी धन"), work.get("md_ad_relation")),
                (w("Home", "গৃহ", "घर"), home.get("property_profile")),
                (w("Buying now", "এখন কেনা", "अभी खरीदना"), home.get("ambience_note")),
                (w("Loan through", "ঋণের পথ", "ऋण का मार्ग"), ", ".join(home.get("loan_mediums") or [])),
                (w("Meeting your partner", "সঙ্গীর সঙ্গে পরিচয়", "साथी से परिचय"), ", ".join(partner.get("meeting_mediums") or [])),
                (w("Age of your partner", "সঙ্গীর বয়স", "साथी की आयु"), partner.get("age_difference_note")),
                (
                    w("Partner's work", "সঙ্গীর কাজ", "साथी का काम"),
                    w("Likely to be working", "কর্মরত হওয়ার সম্ভাবনা", "कामकाजी होने की संभावना")
                    if partner.get("working_partner")
                    else "",
                ),
            ],
        )
    )
    body = block(ext.get("clinical_profile"))
    disease = block(body.get("disease_profile"))
    parts.append(
        section(
            w("Health to look after", "শরীরের যত্ন", "स्वास्थ्य का ध्यान"),
            [
                (w("Vitality", "জীবনীশক্তি", "जीवन शक्ति"), block(body.get("longevity")).get("label")),
                (w("Look after", "যত্ন নিন", "ध्यान दें"), "; ".join(disease.get("vulnerabilities") or [])),
                (w("Care that suits you", "যে চিকিৎসা মানায়", "अनुकूल उपचार"), block(body.get("recommended_pathy")).get("pathy")),
                (w("Doctor", "ডাক্তার", "डॉक्टर"), disease.get("horary_doctor_note")),
                *((str(k.get("title")), k.get("guidance")) for k in rows_of(body.get("karma_utilization"))),
                (
                    w("Please note", "মনে রাখবেন", "ध्यान रखें"),
                    w(
                        "This is not medical advice. See a doctor for any illness.",
                        "এটি চিকিৎসার পরামর্শ নয়। অসুস্থ হলে ডাক্তার দেখান।",
                        "यह चिकित्सा सलाह नहीं है। बीमारी में डॉक्टर को दिखाएँ।",
                    ),
                ),
            ],
        )
    )
    bm = block(data.get("badhaka_maraka"))
    if bm.get("badhaka_house"):
        parts.append(
            section(
                w("Where obstacles come from", "বাধা কোথা থেকে আসে", "बाधा कहाँ से आती है"),
                [
                    (
                        w("House of obstacles", "বাধার ভাব", "बाधा का भाव"),
                        f"{house_name(int(bm['badhaka_house']), norm)}, {sign(bm.get('badhaka_sign'))}, {planet(bm.get('badhaka_lord'))}",
                    ),
                    (w("Planets there", "সেখানে গ্রহ", "वहाँ ग्रह"), planets_of(bm.get("badhaka_planets"))),
                    (
                        w("Planets that ask for care", "যে গ্রহে সাবধান", "जिन ग्रहों में सावधानी"),
                        planets_of(bm.get("maraka_planets")),
                    ),
                    (w("Meaning", "অর্থ", "अर्थ"), bm.get("notes")),
                ],
            )
        )
    aspects = rows_of(data.get("aspects"))
    if aspects:
        parts.append(
            heading(w("How the planets look at each other", "গ্রহদের পারস্পরিক দৃষ্টি", "ग्रहों की आपसी दृष्टि"))
            + table(
                [w("Planets", "গ্রহ", "ग्रह"), w("Aspect", "দৃষ্টি", "दृष्टि"), w("Angle", "কোণ", "कोण")],
                [
                    [
                        say(f"{planet(a.get('planet_1'))} – {planet(a.get('planet_2'))}"),
                        say(t3(norm, *_ASPECTS.get(str(a.get("aspect_name")), (str(a.get("aspect_name")),) * 3))),
                        say(f"{a.get('angle_degrees')}°"),
                    ]
                    for a in aspects
                ],
            )
        )

    # ---------------------------------------------------------------- remedies
    remedies = rows_of(data.get("remedies"))
    if remedies:
        parts.append(
            heading(w("Remedies for your chart", "আপনার ছকের প্রতিকার", "आपकी कुंडली के उपाय"))
            + table(
                [
                    planet_word,
                    w("What it can trouble", "কোথায় কষ্ট", "कहाँ कष्ट"),
                    w("Remedy", "প্রতিকার", "उपाय"),
                    w("Mantra and charity", "মন্ত্র ও দান", "मंत्र व दान"),
                ],
                [
                    [
                        f"<b>{say(planet(r.get('planet')))}</b>",
                        say(r.get("problem")),
                        say(r.get("lal_kitab_upaya")),
                        f"{say(r.get('vedic_mantra'))}<br/>{say(r.get('charity_recommendation'))}",
                    ]
                    for r in remedies
                ],
            )
        )
    special = block(ext.get("special_remedies_and_gayatri"))
    daily = rows_of(special.get("planetary_43day_remedies"))
    if daily:
        parts.append(
            heading(w("43-day remedies", "৪৩ দিনের প্রতিকার", "43 दिन के उपाय"))
            + table(
                [planet_word, w("Helps with", "যেখানে কাজে লাগে", "किसमें सहायक"), w("What to do", "কী করবেন", "क्या करें")],
                [[f"<b>{say(d.get('planet'))}</b>", say(d.get("diseases")), say(d.get("remedy"))] for d in daily],
            )
        )
    parts.append(
        section(
            w("For special troubles", "বিশেষ সমস্যায়", "विशेष कठिनाई में"),
            [(str(p.get("title")), p.get("description")) for p in rows_of(special.get("protocols"))],
        )
    )
    parts.append(
        section(
            w("The nine Gayatri mantras", "নয়টি গায়ত্রী মন্ত্র", "नौ गायत्री मंत्र"),
            [(str(g.get("planet")), g.get("mantra")) for g in rows_of(special.get("gayatri_9"))],
        )
    )

    body_html = "".join(p for p in parts if p)
    if body_html:
        pdf.story(body_html)
    return pdf.finish(w(f"DivinLink KP | {name}", f"DivinLink কেপি | {name}", f"DivinLink केपी | {name}"))
