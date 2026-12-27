"""Kundli Milan report PDF (en/bn/hi).

Chapter order follows the client's sample matchmaking report
(Resource Documents/_extracted/matchmaking-sample-report.txt): basic and
avakahada details, charts, dasha, Manglik, Ashtakoot, Dashakoot, dosha
analysis with cancellations, relationship readings, timing, family and money,
remedies. Every number comes from `calculate_kundli_matching` (verified
against the sample to the arc-second); the explanations are written here.
No AI is used, so the same birth details always give the same report.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pymupdf

from app.models.report_store import ReportPerson
from app.schemas.astrology import KundliMatchingRequest, KundliMatchingResponse
from app.services.astrology import bnn_natal_engine
from app.services.astrology.kundli_matching_service import calculate_kundli_matching
from app.services.astrology.lal_kitab_data import get_special_remedy
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, bullets, esc, table, today
from app.services.report_store.terms import num, sign, tr


def _t(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


# What each koota measures, written for this report (en, bn, hi).
_ASHTAKOOT_ABOUT: dict[str, tuple[str, str, str]] = {
    "Varna": (
        "Temperament and the way each of you works and serves.",
        "স্বভাব, কর্মধারা ও আধ্যাত্মিক প্রবণতার মিল।",
        "स्वभाव, कार्यशैली और आध्यात्मिक झुकाव का मेल।",
    ),
    "Vashya": (
        "Mutual attraction and who naturally leads in the marriage.",
        "পারস্পরিক আকর্ষণ ও সম্পর্কে কে কাকে প্রভাবিত করেন।",
        "आपसी आकर्षण और संबंध में किसका प्रभाव अधिक रहेगा।",
    ),
    "Tara": (
        "Birth-star harmony: health, luck and wellbeing after marriage.",
        "জন্মতারার মিল: বিবাহের পর স্বাস্থ্য ও সৌভাগ্য।",
        "जन्म तारा का मेल: विवाह के बाद स्वास्थ्य और भाग्य।",
    ),
    "Yoni": (
        "Physical compatibility and intimacy.",
        "শারীরিক সামঞ্জস্য ও ঘনিষ্ঠতা।",
        "शारीरिक अनुकूलता और अंतरंगता।",
    ),
    "Maitri": (
        "Friendship of the Moon-sign lords: how well your minds agree.",
        "রাশিপতিদের বন্ধুত্ব: মানসিক মিল ও বোঝাপড়া।",
        "राशि स्वामियों की मित्रता: मानसिक मेल और समझ।",
    ),
    "Gan": (
        "Nature (divine, human or fierce): day-to-day temperament.",
        "গণ (দেব, মনুষ্য, রাক্ষস): দৈনন্দিন মেজাজের মিল।",
        "गण (देव, मनुष्य, राक्षस): रोज़मर्रा के स्वभाव का मेल।",
    ),
    "Bhakut": (
        "Moon-sign distance: family welfare, money and growth together.",
        "রাশির দূরত্ব: সংসারের সুখ, অর্থ ও যৌথ উন্নতি।",
        "राशियों की दूरी: परिवार का सुख, धन और साथ में उन्नति।",
    ),
    "Nadi": (
        "Constitution (Adi, Madhya, Antya): health and children.",
        "নাড়ী (আদি, মধ্য, অন্ত্য): স্বাস্থ্য ও সন্তান।",
        "नाड़ी (आदि, मध्य, अंत्य): स्वास्थ्य और संतान।",
    ),
}

_DASHAKOOT_ABOUT: dict[str, tuple[str, str, str]] = {
    "Dina": ("Health and long life together.", "সুস্বাস্থ্য ও দীর্ঘ দাম্পত্য।", "स्वास्थ्य और दीर्घ दांपत्य।"),
    "Gan": ("Temperament.", "মেজাজ ও স্বভাব।", "स्वभाव।"),
    "Yoni": ("Physical harmony.", "শারীরিক সামঞ্জস্য।", "शारीरिक सामंजस्य।"),
    "Rashi": ("Family growth.", "বংশ ও সংসারের বৃদ্ধি।", "वंश और परिवार की वृद्धि।"),
    "Rasyadhipati": ("Friendship of sign lords.", "রাশিপতিদের মৈত্রী।", "राशि स्वामियों की मैत्री।"),
    "Rajju": ("Longevity of the bond.", "দাম্পত্যের স্থায়িত্ব।", "दांपत्य की स्थिरता।"),
    "Vedha": (
        "Mutual obstruction between the stars.",
        "নক্ষত্রের পারস্পরিক বাধা।",
        "नक्षत्रों की आपसी बाधा।",
    ),
    "Vashya": ("Attraction.", "আকর্ষণ।", "आकर्षण।"),
    "Mahendra": ("Prosperity and children.", "সমৃদ্ধি ও সন্তান।", "समृद्धि और संतान।"),
    "Stree Deergha": ("Wellbeing of the bride.", "কন্যার সুখ ও সৌভাগ্য।", "वधू का सुख और सौभाग्य।"),
}

_BANDS = (
    (28, ("Excellent match", "অতি উত্তম মিল", "अति उत्तम मिलान"), "good"),
    (24, ("Very good match", "খুব ভালো মিল", "बहुत अच्छा मिलान"), "good"),
    (18, ("Acceptable match", "গ্রহণযোগ্য মিল", "स्वीकार्य मिलान"), "mid"),
    (
        0,
        ("Below the accepted minimum of 18", "গ্রহণযোগ্য ন্যূনতম ১৮-র নিচে", "स्वीकार्य न्यूनतम 18 से कम"),
        "bad",
    ),
)


def _band(score: float, lang: str) -> tuple[str, str]:
    for floor, names, cls in _BANDS:
        if score >= floor:
            return _t(lang, *names), cls
    return _t(lang, *_BANDS[-1][1]), "bad"


def _manglik(r: Any) -> SimpleNamespace:
    """`manglik_detail` is a plain dict on the response; give it safe defaults."""
    base: dict[str, Any] = {
        "groom_percentage": 0.0,
        "bride_percentage": 0.0,
        "groom_factors": [],
        "bride_factors": [],
        "groom_cancellations": [],
        "bride_cancellations": [],
    }
    base.update({k: v for k, v in (r.manglik_detail or {}).items() if v is not None})
    return SimpleNamespace(**base)


def _person_payload(person: ReportPerson) -> dict[str, Any]:
    return {
        "name": person.name,
        "day": person.day,
        "month": person.month,
        "year": person.year,
        "hour": person.hour,
        "minute": person.minute,
        "period": "24H",
        "place": person.place,
        "latitude": person.latitude,
        "longitude": person.longitude,
        "timezone_name": person.timezone_name,
        "timezone": person.timezone,
        "second": person.second,
        "ayanamsa": person.ayanamsa,
        "house_system": person.house_system,
    }


_AYANAMSA_NAMES = {
    "lahiri": ("Lahiri", "লাহিড়ী", "लाहिड़ी"),
    "krishnamurti": ("Krishnamurti (KP)", "কৃষ্ণমূর্তি (কেপি)", "कृष्णमूर्ति (केपी)"),
    "bv_raman": ("B. V. Raman", "বি. ভি. রমন", "बी. वी. रमन"),
    "yukteshwar": ("Yukteshwar", "যুক্তেশ্বর", "युक्तेश्वर"),
}


def _ayanamsa_name(person: ReportPerson, lang: str) -> str:
    return _t(lang, *_AYANAMSA_NAMES.get(person.ayanamsa, _AYANAMSA_NAMES["lahiri"]))


def _age(person: ReportPerson) -> int:
    now = datetime.now(UTC)
    return now.year - person.year - ((now.month, now.day) < (person.month, person.day))


def _planets(chart_planets: list[Any]) -> list[tuple[str, int, bool]]:
    out = []
    for p in chart_planets:
        d = p if isinstance(p, dict) else p.model_dump()
        if d.get("name") in (None, "Asc"):
            continue
        out.append((d["name"], int(d["house_num"]), bool(d.get("is_retrograde"))))
    return out


def _d9_planets(chart_planets: list[Any]) -> list[tuple[str, int, bool]]:
    out = []
    for p in chart_planets:
        d = p if isinstance(p, dict) else p.model_dump()
        if d.get("name") in (None, "Asc"):
            continue
        out.append(
            (d["name"], int(d.get("d9_house_num") or d["house_num"]), bool(d.get("is_retrograde")))
        )
    return out


def _bnn_marriage(charts: Any, gender: str, lang: str, age: int) -> list[dict[str, Any]]:
    try:
        res = bnn_natal_engine.evaluate_bnn_natal_analysis(
            d1_planets=charts.d1_planets,
            d1_asc_sign=charts.d1_asc_sign,
            gender=gender,
            language=lang,
            age_years=age,
        )
    except Exception:  # the BNN reading is an extra; the report stands without it
        return []
    for domain in res.get("domains") or []:
        if domain.get("key") in ("marriage_relationship",):
            return list(domain.get("insights") or [])[:5]
    return []


# --------------------------------------------------------------------------- pages


def _cover(pdf: ReportPdf, r: Any, groom: ReportPerson, bride: ReportPerson) -> None:
    lang = pdf.lang
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
        _t(lang, "Kundli Milan Report", "কুণ্ডলী মিলন রিপোর্ট", "कुंडली मिलान रिपोर्ट"),
        _t(
            lang,
            "Ashtakoot, Dashakoot, Manglik and dosha analysis with remedies",
            "অষ্টকূট, দশকূট, মাঙ্গলিক ও দোষ বিচার এবং প্রতিকার",
            "अष्टकूट, दशकूट, मांगलिक और दोष विचार तथा उपाय",
        ),
    )
    score = float(r.total_received)
    band, cls = _band(score, lang)
    col_w = (A4.width - 2 * MARGIN - 16) / 2

    def card(p: ReportPerson, prof: Any, label: str) -> str:
        return (
            f"<div class='box'><div class='small'>{esc(label)}</div>"
            f"<div style='font-size:13pt;font-weight:700;color:#6E1515;'>{esc(p.name)}</div>"
            f"<p>{esc(num(f'{p.day:02d}/{p.month:02d}/{p.year}', lang))}, "
            f"{esc(num(f'{p.hour:02d}:{p.minute:02d}', lang) if p.time_known else _t(lang, 'time not known', 'সময় অজানা', 'समय अज्ञात'))}<br/>"
            f"{esc(p.place)}<br/>"
            f"{esc(_t(lang, 'Moon sign', 'রাশি', 'राशि'))}: <b>{esc(tr(prof.janam_rasi, lang))}</b>, "
            f"{esc(_t(lang, 'Nakshatra', 'নক্ষত্র', 'नक्षत्र'))}: <b>{esc(tr(prof.janam_nakshatra, lang))}</b> "
            f"({esc(num(prof.pada, lang))})</p></div>"
        )

    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, MARGIN + col_w, y + 150),
        card(groom, r.groom, _t(lang, "Groom", "বর", "वर")),
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN + col_w + 16, y, A4.width - MARGIN, y + 150),
        card(bride, r.bride, _t(lang, "Bride", "কন্যা", "वधू")),
    )
    y += 165
    dk = r.dashakoot
    md = _manglik(r)
    dk_line = (
        f"{esc(_t(lang, 'Dashakoot', 'দশকূট', 'दशकूट'))}: "
        f"<b>{esc(num(f'{float(dk.total_received):g} / {float(dk.total_out_of):g}', lang))}</b> &nbsp;|&nbsp; "
        if dk is not None
        else ""
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 175),
        f"<div class='box' style='text-align:center;'>"
        f"<div class='small'>{esc(_t(lang, 'Ashtakoot (Guna Milan)', 'অষ্টকূট (গুণ মিলন)', 'अष्टकूट (गुण मिलान)'))}</div>"
        f"<div class='score'>{esc(num(f'{score:g} / 36', lang))}</div>"
        f"<div class='{cls}'>{esc(band)}</div>"
        f"<p style='margin-top:6pt;'>{dk_line}"
        f"{esc(_t(lang, 'Manglik', 'মাঙ্গলিক', 'मांगलिक'))}: "
        f"{esc(num(f'{float(md.groom_percentage):g}% / {float(md.bride_percentage):g}%', lang))}</p>"
        f"<p>{esc(num(r.verdict, lang))}</p></div>",
    )
    y += 190
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 100),
        "<p class='small'>"
        + esc(
            _t(
                lang,
                f"Prepared by the DivinLink Vedic engine from the birth details you gave: {_ayanamsa_name(groom, lang)} ayanamsa, "
                "NASA JPL ephemeris positions, classical Ashtakoot and Dashakoot rules. The same details always "
                "give the same report. Astrology is guidance, not a guarantee; for a decision as important as "
                "marriage, please also speak with an astrologer and your family.",
                f"আপনার দেওয়া জন্মতথ্য থেকে DivinLink-এর বৈদিক ইঞ্জিন এই রিপোর্ট তৈরি করেছে: {_ayanamsa_name(groom, lang)} অয়নাংশ, "
                "নাসা জেপিএল এফিমেরিস গ্রহস্থিতি, শাস্ত্রীয় অষ্টকূট ও দশকূট নিয়ম। একই তথ্য দিলে সবসময় একই রিপোর্ট আসবে। "
                "জ্যোতিষ পথনির্দেশ, নিশ্চয়তা নয়; বিবাহের মতো বড় সিদ্ধান্তে একজন জ্যোতিষী ও পরিবারের সঙ্গেও কথা বলুন।",
                f"यह रिपोर्ट आपके दिए जन्म विवरण से DivinLink के वैदिक इंजन ने बनाई है: {_ayanamsa_name(groom, lang)} अयनांश, "
                "नासा जेपीएल एफ़ेमेरिस ग्रह स्थिति, शास्त्रीय अष्टकूट और दशकूट नियम। एक ही विवरण पर हमेशा एक ही रिपोर्ट बनेगी। "
                "ज्योतिष मार्गदर्शन है, गारंटी नहीं; विवाह जैसे बड़े निर्णय में ज्योतिषी और परिवार से भी बात करें।",
            )
        )
        + f"<br/>{esc(_t(lang, 'Report date', 'রিপোর্টের তারিখ', 'रिपोर्ट तिथि'))}: {esc(today(lang))}</p>",
    )
    batch.flush()


def _charts_page(pdf: ReportPdf, r: Any) -> None:
    lang = pdf.lang
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
        _t(lang, "Birth charts", "জন্মকুণ্ডলী", "जन्म कुंडली"),
        _t(
            lang,
            "Lagna, Moon and Navamsa charts of both",
            "উভয়ের লগ্ন, চন্দ্র ও নবাংশ কুণ্ডলী",
            "दोनों की लग्न, चंद्र और नवांश कुंडली",
        ),
    )
    w = (A4.width - 2 * MARGIN - 24) / 3
    size = w
    rows = (
        (r.groom.name, r.groom_charts),
        (r.bride.name, r.bride_charts),
    )
    for name, charts in rows:
        if charts is None:
            continue
        specs = (
            (
                _t(lang, "Lagna (D1)", "লগ্ন (D1)", "लग्न (D1)"),
                charts.d1_asc_sign,
                _planets(charts.d1_planets),
            ),
            (
                _t(lang, "Moon chart", "চন্দ্র কুণ্ডলী", "चंद्र कुंडली"),
                charts.moon_chart_asc_sign,
                _planets(charts.moon_chart_planets),
            ),
            (
                _t(lang, "Navamsa (D9)", "নবাংশ (D9)", "नवांश (D9)"),
                charts.d9_asc_sign,
                _d9_planets(charts.d9_planets),
            ),
        )
        pdf.html_box(
            batch,
            pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 20),
            f"<div style='font-size:11pt;font-weight:700;color:#6E1515;'>{esc(name)}</div>",
        )
        y += 22
        for i, (title, asc, planets) in enumerate(specs):
            x = MARGIN + i * (w + 12)
            pdf.vedic_chart(
                page,
                batch,
                pymupdf.Rect(x, y, x + w, y + size + 18),
                asc_sign=int(asc),
                planets=planets,
                title=title,
                compact=True,
            )
        y += size + 30
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 40),
        "<p class='small'>"
        + esc(
            _t(
                lang,
                "North Indian style. The small number in each house is the sign (1 = Aries … 12 = Pisces). * marks a retrograde planet.",
                "উত্তর ভারতীয় ছক। প্রতিটি ঘরের ছোট সংখ্যাটি রাশি (১ = মেষ … ১২ = মীন)। * চিহ্ন বক্রী গ্রহ।",
                "उत्तर भारतीय शैली। हर भाव की छोटी संख्या राशि है (1 = मेष … 12 = मीन)। * वक्री ग्रह दर्शाता है।",
            )
        )
        + "</p>",
    )
    batch.flush()


def _story_html(
    r: Any,
    groom: ReportPerson,
    bride: ReportPerson,
    lang: str,
    bnn_groom: list[dict[str, Any]] | None = None,
    bnn_bride: list[dict[str, Any]] | None = None,
) -> str:
    T = lambda en, bn, hi: _t(lang, en, bn, hi)  # noqa: E731
    g_name, b_name = esc(r.groom.name), esc(r.bride.name)
    parts: list[str] = []

    # 1. Astrological details
    parts.append(
        f"<h2>{esc(T('1. Astrological details', '১. জ্যোতিষীয় বিবরণ', '1. ज्योतिषीय विवरण'))}</h2>"
    )
    rows = [
        [
            esc(tr(a.attribute, lang)),
            esc(num(tr(a.male, lang), lang)),
            esc(num(tr(a.female, lang), lang)),
        ]
        for a in r.avakahada_comparison
    ]
    rows.insert(
        0,
        [
            esc(T("Moon sign", "রাশি", "राशि")),
            esc(tr(r.groom.janam_rasi, lang)),
            esc(tr(r.bride.janam_rasi, lang)),
        ],
    )
    rows.insert(
        1,
        [
            esc(T("Ascendant", "লগ্ন", "लग्न")),
            esc(sign(r.groom_charts.d1_asc_sign - 1, lang)),
            esc(sign(r.bride_charts.d1_asc_sign - 1, lang)),
        ],
    )
    parts.append(table([T("Detail", "বিষয়", "विवरण"), r.groom.name, r.bride.name], rows))

    # 2. Planetary positions
    parts.append(f"<h2>{esc(T('2. Planetary positions', '২. গ্রহস্থিতি', '2. ग्रह स्थिति'))}</h2>")
    for prof in (r.groom, r.bride):
        parts.append(f"<h3>{esc(prof.name)}</h3>")
        prow = []
        for p in prof.planets_table:
            prow.append(
                [
                    esc(tr(p.name, lang)),
                    esc(tr(p.sign, lang)),
                    esc(
                        num(
                            p.longitude_formatted.split(" ")[0]
                            + " "
                            + " ".join(p.longitude_formatted.split(" ")[2:]),
                            lang,
                        )
                    ),
                    esc(tr(p.nakshatra, lang)),
                    esc(num(p.pada, lang)),
                    esc(tr(p.nakshatra_lord, lang)),
                ]
            )
        parts.append(
            table(
                [
                    T("Planet", "গ্রহ", "ग्रह"),
                    T("Sign", "রাশি", "राशि"),
                    T("Degree", "অংশ", "अंश"),
                    T("Nakshatra", "নক্ষত্র", "नक्षत्र"),
                    T("Pada", "পদ", "पद"),
                    T("Star lord", "নক্ষত্রপতি", "नक्षत्र स्वामी"),
                ],
                prow,
            )
        )

    # 3. Dasha
    parts.append(f"<h2>{esc(T('3. Vimshottari dasha', '৩. বিংশোত্তরী দশা', '3. विंशोत्तरी दशा'))}</h2>")
    dc = r.dasha_comparison
    for name, d, sookshma in (
        (r.groom.name, dc.groom_dasha, getattr(dc, "groom_sookshma", "")),
        (r.bride.name, dc.bride_dasha, getattr(dc, "bride_sookshma", "")),
    ) if dc else ():
        sookshma_tail = f" &gt; {esc(tr(sookshma, lang))}" if sookshma else ""
        parts.append(
            f"<h3>{esc(name)}</h3><p>{esc(T('Running now (MD > AD > PD > Sookshma)', 'বর্তমানে চলছে (মহা > অন্তর > প্রত্যন্তর > সূক্ষ্ম)', 'वर्तमान में (महा > अंतर > प्रत्यंतर > सूक्ष्म)'))}: "
            f"<b>{esc(tr(d.current_mahadasha, lang))}</b> &gt; {esc(tr(d.current_antardasha, lang))} &gt; {esc(tr(d.current_pratyantardasha, lang))}{sookshma_tail}</p>"
        )
        parts.append(
            table(
                [T("Mahadasha", "মহাদশা", "महादशा"), T("From", "থেকে", "से"), T("To", "পর্যন্ত", "तक")],
                [
                    [
                        esc(tr(s.planet, lang)),
                        esc(num(s.start_date, lang)),
                        esc(num(s.end_date, lang)),
                    ]
                    for s in d.dasha_sequence
                ],
            )
        )
        for sub_title, sub_rows in (
            (
                T("Active Antardasha (Minor)", "চলমান অন্তর্দশা (মাইনর)", "सक्रिय अंतर्दशा (माइनर)"),
                getattr(d, "current_antardasha_periods", None) or [],
            ),
            (
                T("Active Pratyantardasha (Sub-Minor)", "চলমান প্রত্যন্তর্দশা", "सक्रिय प्रत्यंतर्दशा"),
                getattr(d, "current_pratyantardasha_periods", None) or [],
            ),
            (
                T("Active Sookshma Dasha", "চলমান সূক্ষ্ম দশা", "सक्रिय सूक्ष्म दशा"),
                getattr(d, "current_sookshma_periods", None) or [],
            ),
        ):
            if sub_rows:
                parts.append(
                    table(
                        [sub_title, T("From", "থেকে", "से"), T("To", "পর্যন্ত", "तक")],
                        [
                            [
                                esc(tr(sr.planet, lang)),
                                esc(num(sr.start_date, lang)),
                                esc(num(sr.end_date, lang)),
                            ]
                            for sr in sub_rows
                        ],
                    )
                )
    if dc:
        sandhi_detail = getattr(dc, "dasha_sandhi_details", "") or ""
        sandhi_html = f"<p class='small'>{esc(sandhi_detail)}</p>" if sandhi_detail else ""
        parts.append(
            f"<div class='box'><b>{esc(dc.dasha_compatibility_verdict)}</b><p>{esc(dc.dasha_compatibility_description)}</p>{sandhi_html}</div>"
        )

    # 4. Manglik
    md = _manglik(r)
    parts.append(f"<h2>{esc(T('4. Manglik analysis', '৪. মাঙ্গলিক বিচার', '4. मांगलिक विचार'))}</h2>")
    parts.append(
        "<p>"
        + esc(
            T(
                "Mars, and to a lesser extent Saturn, Rahu, Ketu and the Sun, in the 1st, 2nd, 4th, 7th, 8th or 12th house "
                "counted from the Ascendant, Moon or Venus can strain married life. The percentage weighs each placement and "
                "aspect; classical cancellations then reduce it.",
                "লগ্ন, চন্দ্র বা শুক্র থেকে ১, ২, ৪, ৭, ৮ বা ১২ ভাবে মঙ্গল (এবং কিছুটা শনি, রাহু, কেতু, সূর্য) থাকলে দাম্পত্যে টান আসতে পারে। "
                "শতাংশটি প্রতিটি অবস্থান ও দৃষ্টির ভার যোগ করে; শাস্ত্রীয় খণ্ডন থাকলে তা কমে।",
                "लग्न, चंद्र या शुक्र से 1, 2, 4, 7, 8 या 12वें भाव में मंगल (और कुछ हद तक शनि, राहु, केतु, सूर्य) दांपत्य में तनाव ला सकते हैं। "
                "प्रतिशत हर स्थिति और दृष्टि का भार जोड़ता है; शास्त्रीय परिहार होने पर यह घटता है।",
            )
        )
        + "</p>"
    )
    for name, pct, factors, canc, status in (
        (
            g_name,
            float(md.groom_percentage),
            md.groom_factors,
            md.groom_cancellations,
            r.groom.manglik_status_text,
        ),
        (
            b_name,
            float(md.bride_percentage),
            md.bride_factors,
            md.bride_cancellations,
            r.bride.manglik_status_text,
        ),
    ):
        cls = "bad" if pct >= 50 else ("mid" if pct >= 20 else "good")
        parts.append(
            f"<h3>{name}: <span class='{cls}'>{esc(num(f'{pct:g}%', lang))}</span> "
            f"<span class='small'>({esc(tr(status.split(' (')[0], lang))})</span></h3>"
        )
        if factors:
            parts.append(
                f"<p class='small'>{esc(T('Contributing placements', 'যে অবস্থানগুলি যোগ হয়েছে', 'योगदान देने वाली स्थितियाँ'))}</p>"
                + f"<p class='small'>{esc(' | '.join(factors))}</p>"
            )
        if canc:
            parts.append(
                f"<p class='small'>{esc(T('Cancellations', 'খণ্ডন', 'परिहार'))}</p>"
                + f"<p class='small'>{esc(' | '.join(canc))}</p>"
            )
    gp, bp = float(md.groom_percentage), float(md.bride_percentage)
    if gp < 20 and bp < 20:
        verdict = T(
            "Neither chart carries a significant Manglik dosha.",
            "কোনো কুণ্ডলীতেই উল্লেখযোগ্য মাঙ্গলিক দোষ নেই।",
            "किसी भी कुंडली में उल्लेखनीय मांगलिक दोष नहीं है।",
        )
    elif gp >= 20 and bp >= 20:
        verdict = T(
            "Both charts carry Manglik influence; classically this balances out (Manglik with Manglik).",
            "দুজনের কুণ্ডলীতেই মাঙ্গলিক প্রভাব আছে; শাস্ত্রমতে মাঙ্গলিকে মাঙ্গলিকে মিল হলে দোষ সমতা পায়।",
            "दोनों कुंडलियों में मांगलिक प्रभाव है; शास्त्र के अनुसार मांगलिक से मांगलिक का मेल दोष को संतुलित करता है।",
        )
    else:
        verdict = T(
            "Only one chart carries Manglik influence. Read the cancellations above and the remedies in chapter 10.",
            "শুধু একজনের কুণ্ডলীতে মাঙ্গলিক প্রভাব আছে। উপরের খণ্ডন ও ১০ নম্বর অধ্যায়ের প্রতিকার দেখুন।",
            "केवल एक कुंडली में मांगलिक प्रभाव है। ऊपर के परिहार और अध्याय 10 के उपाय देखें।",
        )
    parts.append(f"<div class='box'>{esc(verdict)}</div>")

    # 5. Ashtakoot
    score = float(r.total_received)
    band, cls = _band(score, lang)
    parts.append(
        f"<h2>{esc(T('5. Ashtakoot (Guna Milan)', '৫. অষ্টকূট (গুণ মিলন)', '5. अष्टकूट (गुण मिलान)'))}</h2>"
    )
    parts.append(
        "<p>"
        + esc(
            T(
                "The North Indian method compares eight factors of the two Moon positions, worth 36 points in all. "
                "18 is the accepted minimum, 24 and above is very good.",
                "উত্তর ভারতীয় পদ্ধতিতে দুজনের চন্দ্রের আটটি দিক মেলানো হয়, মোট ৩৬ গুণ। ১৮ ন্যূনতম গ্রহণযোগ্য, ২৪ বা তার বেশি খুব ভালো।",
                "उत्तर भारतीय पद्धति में दोनों के चंद्रमा के आठ पहलू मिलाए जाते हैं, कुल 36 गुण। 18 न्यूनतम स्वीकार्य, 24 या अधिक बहुत अच्छा।",
            )
        )
        + "</p>"
    )
    krows = []
    for k in r.kootas:
        about = _ASHTAKOOT_ABOUT.get(k.attribute)
        k_cls = "good" if k.received >= k.out_of else ("bad" if k.received == 0 else "mid")
        krows.append(
            [
                f"<b>{esc(tr(k.attribute, lang))}</b><br/><span class='small'>{esc(_t(lang, *about) if about else k.area_of_life)}</span>",
                esc(tr(k.male, lang)),
                esc(tr(k.female, lang)),
                f"<span class='{k_cls}'>{esc(num(f'{k.received:g}', lang))}</span>",
                esc(num(f"{k.out_of:g}", lang)),
            ]
        )
    krows.append(
        [
            f"<b>{esc(T('Total', 'মোট', 'कुल'))}</b>",
            "",
            "",
            f"<b>{esc(num(f'{score:g}', lang))}</b>",
            f"<b>{esc(num('36', lang))}</b>",
        ]
    )
    parts.append(
        table(
            [
                T("Koota", "কূট", "कूट"),
                r.groom.name,
                r.bride.name,
                T("Got", "প্রাপ্ত", "प्राप्त"),
                T("Of", "মোট", "कुल"),
            ],
            krows,
            num_cols=(3, 4),
        )
    )
    parts.append(
        f"<div class='box'><span class='{cls}'>{esc(band)}</span><p>{esc(num(r.verdict, lang))}</p></div>"
    )

    # 6. Dashakoot
    dk = r.dashakoot or SimpleNamespace(items=[], total_received=0.0, total_out_of=36.0, verdict="")
    parts.append(
        f"<h2>{esc(T('6. Dashakoot (South Indian Porutham)', '৬. দশকূট (দক্ষিণ ভারতীয় পোরুথম)', '6. दशकूट (दक्षिण भारतीय पोरुथम)'))}</h2>"
    )
    parts.append(
        "<p>"
        + esc(
            T(
                "The South Indian method checks ten agreements from the birth stars. Rajju and Vedha are treated as essential.",
                "দক্ষিণ ভারতীয় পদ্ধতিতে জন্মনক্ষত্র থেকে দশটি মিল দেখা হয়। রজ্জু ও বেধ অপরিহার্য বলে ধরা হয়।",
                "दक्षिण भारतीय पद्धति में जन्म नक्षत्र से दस मेल देखे जाते हैं। रज्जु और वेध को अनिवार्य माना जाता है।",
            )
        )
        + "</p>"
    )
    drows = []
    for it in dk.items:
        about = _DASHAKOOT_ABOUT.get(it.attribute)
        fav = str(it.status).lower().startswith("fav")
        drows.append(
            [
                f"<b>{esc(tr(it.attribute, lang))}</b><br/><span class='small'>{esc(_t(lang, *about) if about else '')}</span>",
                esc(tr(it.male, lang)),
                esc(tr(it.female, lang)),
                f"<span class='{'good' if fav else 'bad'}'>{esc(tr(it.status, lang))}</span>",
            ]
        )
    parts.append(
        table(
            [
                T("Porutham", "পোরুথম", "पोरुथम"),
                r.groom.name,
                r.bride.name,
                T("Result", "ফল", "परिणाम"),
            ],
            drows,
        )
    )
    parts.append(
        f"<div class='box'>{esc(T('Score', 'প্রাপ্ত', 'प्राप्तांक'))}: <b>{esc(num(f'{float(dk.total_received):g} / {float(dk.total_out_of):g}', lang))}</b>"
        f"<p>{esc(num(dk.verdict, lang))}</p></div>"
    )

    # 7. Doshas and cancellations
    parts.append(
        f"<h2>{esc(T('7. Dosha analysis and cancellations', '৭. দোষ বিচার ও খণ্ডন', '7. दोष विचार और परिहार'))}</h2>"
    )
    crow = []
    for c in r.cancellations:
        if not c.is_present:
            state = f"<span class='good'>{esc(T('Not present', 'নেই', 'नहीं है'))}</span>"
        elif c.is_cancelled:
            state = f"<span class='good'>{esc(T('Present, cancelled', 'আছে, খণ্ডিত', 'है, परिहार हुआ'))}</span>"
        else:
            state = f"<span class='bad'>{esc(T('Present', 'আছে', 'है'))}</span>"
        crow.append(
            [
                f"<b>{esc(tr(c.dosha_name, lang))}</b>",
                state,
                f"{esc(c.cancellation_reason)}<br/><span class='small'>{esc(c.shastra_citation)}</span>",
            ]
        )
    rj = r.rajju_detail
    listed = " ".join(c.dosha_name.lower() for c in r.cancellations)
    if rj is not None and "rajju" not in listed:
        crow.append(
            [
                f"<b>{esc(tr('Rajju', lang))} {esc(tr('Dosha', lang))}</b>",
                f"<span class='{'bad' if rj.is_present else 'good'}'>{esc(T('Present', 'আছে', 'है') if rj.is_present else T('Not present', 'নেই', 'नहीं है'))}</span>",
                f"{esc(rj.classical_impact)}<br/><span class='small'>{esc(tr(rj.male_rajju, lang))} / {esc(tr(rj.female_rajju, lang))}</span>",
            ]
        )
    vedha = bool(r.doshas.vedha_dosha)
    if "vedha" not in listed:
        crow.append(
            [
                f"<b>{esc(tr('Vedha', lang))} {esc(tr('Dosha', lang))}</b>",
                f"<span class='{'bad' if vedha else 'good'}'>{esc(T('Present', 'আছে', 'है') if vedha else T('Not present', 'নেই', 'नहीं है'))}</span>",
                esc(
                    T(
                        "The two birth stars obstruct each other."
                        if vedha
                        else "The two birth stars do not obstruct each other.",
                        "দুজনের জন্মনক্ষত্র পরস্পরকে বিদ্ধ করে।"
                        if vedha
                        else "দুজনের জন্মনক্ষত্র পরস্পরকে বিদ্ধ করে না।",
                        "दोनों जन्म नक्षत्र एक-दूसरे को वेधते हैं।"
                        if vedha
                        else "दोनों जन्म नक्षत्र एक-दूसरे को नहीं वेधते।",
                    )
                ),
            ]
        )
    parts.append(
        table(
            [T("Dosha", "দোষ", "दोष"), T("Status", "অবস্থা", "स्थिति"), T("Reason", "কারণ", "कारण")],
            crow,
        )
    )
    ps = r.papasamya
    if ps is not None:
        parts.append(
            f"<h3>{esc(T('Papasamya (balance of malefics)', 'পাপসাম্য (পাপগ্রহের ভারসাম্য)', 'पापसाम्य (पाप ग्रहों का संतुलन)'))}</h3>"
            f"<p>{g_name}: <b>{esc(num(f'{ps.groom_score.total_points:g}', lang))}</b> &nbsp; {b_name}: <b>{esc(num(f'{ps.bride_score.total_points:g}', lang))}</b> &nbsp; "
            f"<span class='{'good' if ps.is_balanced else 'mid'}'>{esc(ps.verdict)}</span></p><p>{esc(ps.description)}</p>"
        )

    # 8. Relationship reading
    parts.append(
        f"<h2>{esc(T('8. What the match means for your relationship', '৮. সম্পর্কের জন্য এই মিলের অর্থ', '8. संबंध के लिए इस मिलान का अर्थ'))}</h2>"
    )
    fc = r.forecast
    frows = (
        []
        if fc is None
        else [
            [
                esc(T("Marital harmony", "দাম্পত্য সুখ", "दांपत्य सुख")),
                esc(num(fc.marital_harmony_score, lang)),
                f"<b>{esc(fc.marital_harmony_verdict)}</b><br/>{esc(fc.marital_harmony_description)}",
            ],
            [
                esc(T("Children", "সন্তান", "संतान")),
                esc(num(fc.children_progeny_score, lang)),
                f"<b>{esc(fc.children_progeny_verdict)}</b><br/>{esc(fc.children_progeny_description)}",
            ],
            [
                esc(T("Money after marriage", "বিবাহের পর অর্থ", "विवाह के बाद धन")),
                esc(num(fc.financial_prosperity_score, lang)),
                f"<b>{esc(fc.financial_prosperity_verdict)}</b><br/>{esc(fc.financial_prosperity_description)}",
            ],
            [
                esc(T("Friction (lower is better)", "মতবিরোধ (কম হলে ভালো)", "टकराव (कम बेहतर)")),
                esc(num(fc.conflict_friction_score, lang)),
                f"<b>{esc(fc.conflict_friction_verdict)}</b><br/>{esc(fc.conflict_friction_description)}",
            ],
            [
                esc(T("Health and long life", "স্বাস্থ্য ও দীর্ঘায়ু", "स्वास्थ्य और दीर्घायु")),
                esc(num(fc.future_longevity_score, lang)),
                f"<b>{esc(fc.future_longevity_verdict)}</b><br/>{esc(fc.future_longevity_description)}",
            ],
        ]
    )
    if frows:
        parts.append(
            table(
                [
                    T("Area", "বিষয়", "क्षेत्र"),
                    T("Score / 100", "স্কোর / ১০০", "स्कोर / 100"),
                    T("Reading", "বিচার", "विचार"),
                ],
                frows,
                num_cols=(1,),
            )
        )
    if r.personality:
        pe = r.personality
        parts.append(
            f"<h3>{esc(T('Temperaments', 'স্বভাব', 'स्वभाव'))}</h3>"
            f"<p><b>{g_name}</b>: {esc(pe.groom_summary)} ({esc(', '.join(pe.groom_positive_traits))})</p>"
            f"<p><b>{b_name}</b>: {esc(pe.bride_summary)} ({esc(', '.join(pe.bride_positive_traits))})</p>"
            f"<p>{esc(pe.compatibility_summary)}</p>"
        )

    # 9. Marriage timing and BNN
    parts.append(f"<h2>{esc(T('9. Timing of marriage', '৯. বিবাহের সময়', '9. विवाह का समय'))}</h2>")
    if fc is not None:
        years = ", ".join(num(y, lang) for y in fc.auspicious_marriage_years)
        parts.append(
            f"<div class='box'><b>{esc(T('Favourable years', 'অনুকূল বছর', 'अनुकूल वर्ष'))}: {esc(years)}</b>"
            f"<p>{esc(fc.auspicious_marriage_years_text)}</p>"
            f"<p>{g_name}: {esc(fc.ideal_marriage_age_groom)}<br/>{b_name}: {esc(fc.ideal_marriage_age_bride)}</p></div>"
        )
    for name, charts, gender, person, pre_insights in (
        (r.groom.name, r.groom_charts, "male", groom, bnn_groom),
        (r.bride.name, r.bride_charts, "female", bride, bnn_bride),
    ):
        insights = pre_insights if pre_insights is not None else _bnn_marriage(charts, gender, lang, _age(person))
        if insights:
            parts.append(
                f"<h3>{esc(name)}: {esc(T('Bhrigu Nandi Nadi marriage reading', 'ভৃগু নন্দী নাড়ী বিবাহ বিচার', 'भृगु नंदी नाड़ी विवाह विचार'))}</h3>"
            )
            parts.append(
                "<ul>"
                + "".join(
                    f"<li><b>{esc(i.get('headline', ''))}</b>: {esc(i.get('detail', ''))}</li>"
                    for i in insights
                )
                + "</ul>"
            )

    # Advanced Multi-Canon Synastry (BNN, KP 7th CSL, D9 + Jaimini UL/DK, Siddh Sutras, Lal Kitab, Numerology)
    adv = getattr(r, "advanced_synastry", None) or {}
    if isinstance(adv, dict) and adv:
        bnn_syn = adv.get("bnn") or {}
        if isinstance(bnn_syn, dict) and bnn_syn:
            parts.append(
                f"<h3>{esc(T('Cross-Chart BNN Synastry & Progeny Check', 'যৌথ ভৃগু নন্দী নাড়ী ও সন্তান প্রমিস বিচার', 'संयुक्त भृगु नंदी नाड़ी एवं संतान प्रॉमिस विचार'))} "
                f"({esc(num(bnn_syn.get('synastry_score', 0), lang))}/{esc(num(100, lang))})</h3>"
            )
            syn_links = bnn_syn.get("links") or []
            if syn_links:
                parts.append(
                    "<ul>"
                    + "".join(
                        f"<li><b>{esc(lk.get('label', ''))}</b>: {esc(lk.get('detail', ''))}</li>"
                        for lk in syn_links
                    )
                    + "</ul>"
                )
            if bnn_syn.get("progeny_summary"):
                parts.append(f"<div class='box'>{esc(bnn_syn['progeny_summary'])}</div>")
            ntags = bnn_syn.get("relationship_nature_tags") or []
            if ntags:
                parts.append(
                    f"<p class='small'><b>{esc(T('Relationship Archetype', 'সম্পর্কের ধরন', 'संबंध प्रकृति'))}</b>: "
                    + esc(" · ".join(str(x) for x in ntags))
                    + "</p>"
                )
            rounds = bnn_syn.get("bnn_jupiter_rounds") or {}
            j_wins = bnn_syn.get("joint_timing_windows") or []
            if rounds or j_wins:
                parts.append(
                    f"<p><b>{esc(T('Joint Double-Transit & BNN Jupiter Rounds', 'যৌথ ডাবল-ট্রানজিট ও বৃহস্পতি চক্র', 'संयुक्त डबल-ट्रांजिट व गुरु चक्र'))}</b></p>"
                )
                if rounds:
                    parts.append(
                        f"<p class='small'>{g_name}: {esc(str(rounds.get('groom_round', '-')))}<br/>"
                        f"{b_name}: {esc(str(rounds.get('bride_round', '-')))}</p>"
                    )
                if j_wins:
                    parts.append(
                        table(
                            [T("Date Window", "সময়কাল", "अवधि"), T("Strength", "শক্তি", "बल"), T("Transit Trigger", "গোচর সংযোগ", "गोचर योग")],
                            [[esc(num(w.get("date_range", ""), lang)), esc(str(w.get("strength", ""))), esc(str(w.get("detail", "")))] for w in j_wins],
                        )
                    )
            for sub_lbl, rows_key in (
                (T("BNN Love, Loyalty & Reconciliation", "ভৃগু নন্দী নাড়ী প্রেম ও বিশ্বস্ততা", "भृगु नंदी नाड़ी प्रेम व निष्ठा"), "love"),
                (T("BNN Marital Harmony & Legal Shield", "দাম্পত্য বিবাদ, মধ্যস্থতা ও সুরক্ষা", "दांपत्य विवाद, समझौता व सुरक्षा"), "disputes"),
                (T("BNN Progeny & Medical Deep-Dive", "বিস্তারিত সন্তান ও চিকিৎসা বিচার", "विस्तृत संतान व चिकित्सा सूत्र"), "progeny"),
            ):
                if rows_key == "love":
                    merged = (bnn_syn.get("groom_love_insights") or []) + (bnn_syn.get("bride_love_insights") or [])
                elif rows_key == "disputes":
                    merged = (bnn_syn.get("groom_disputes_insights") or []) + (bnn_syn.get("bride_disputes_insights") or [])
                else:
                    merged = (bnn_syn.get("bride_progeny_insights") or []) + (bnn_syn.get("groom_progeny_insights") or [])
                if merged:
                    parts.append(
                        f"<p><b>{esc(sub_lbl)}</b></p><ul>"
                        + "".join(
                            f"<li><b>{esc(it.get('headline', ''))}</b>: {esc(it.get('detail', ''))}</li>"
                            for it in merged[:8]
                        )
                        + "</ul>"
                    )

        kp_syn = adv.get("kp") or {}
        if isinstance(kp_syn, dict) and (kp_syn.get("groom") or kp_syn.get("bride")):
            parts.append(
                f"<h3>{esc(T('KP 7th Cuspal Sub-Lord Marriage Promise', 'কেপি ৭ম কাস্পাল সাব-লর্ড বিবাহ প্রমিস', 'केपी 7वां कस्पल सब-लॉर्ड विवाह प्रॉमिस'))}</h3>"
            )
            kp_rows = []
            kp_extras: list[str] = []
            for p_lbl, kpd in ((r.groom.name, kp_syn.get("groom")), (r.bride.name, kp_syn.get("bride"))):
                if isinstance(kpd, dict):
                    sigs = ", ".join(num(h, lang) for h in (kpd.get("signified_houses") or []))
                    kp_rows.append(
                        [
                            esc(p_lbl),
                            esc(str(kpd.get("cusp7_sub_lord", "-"))),
                            esc(sigs or "-"),
                            esc(str(kpd.get("marriage_style", "-"))),
                            esc(str(kpd.get("verdict", "-"))),
                        ]
                    )
                    detail_bits = [
                        x
                        for x in (
                            kpd.get("age_difference_note"),
                            kpd.get("meeting_channel_note"),
                            kpd.get("partner_profession_note"),
                            kpd.get("reunion_stability_note"),
                            ", ".join(kpd.get("risk_flags") or []),
                        )
                        if x
                    ]
                    if detail_bits:
                        kp_extras.append(f"<li><b>{esc(p_lbl)}</b>: {esc(' | '.join(detail_bits))}</li>")
            if kp_rows:
                parts.append(
                    table(
                        [
                            T("Person", "ব্যক্তি", "व्यक्ति"),
                            T("7th Sub-Lord", "৭ম সাব-লর্ড", "7वां सब-लॉर्ड"),
                            T("Signifies", "কারক ভাব", "कारक भाव"),
                            T("Nature", "ধরন", "प्रकृति"),
                            T("KP Verdict", "কেপি সিদ্ধান্ত", "केपी निर्णय"),
                        ],
                        kp_rows,
                    )
                )
            if kp_extras:
                parts.append(f"<ul>{''.join(kp_extras)}</ul>")

        d9j = adv.get("d9_jaimini") or {}
        if isinstance(d9j, dict) and d9j:
            parts.append(
                f"<h3>{esc(T('Navamsa (D9) & Jaimini (Darakaraka / Upapada)', 'নবাংশ (D9) ও জৈমিনি দারকারক / উপপদ লগ্ন', 'नवांश (D9) एवं जैमिनी दारकारक / उपपद लग्न'))}</h3>"
            )
            parts.append(
                table(
                    [T("Parameter", "বিষয়", "विषय"), g_name, b_name],
                    [
                        [
                            esc(T("Darakaraka", "দারকারক", "दारकारक")),
                            esc(str(d9j.get("groom_darakaraka", "-"))),
                            esc(str(d9j.get("bride_darakaraka", "-"))),
                        ],
                        [
                            esc(T("Upapada Lagna", "উপপদ লগ্ন", "उपपद लग्न")),
                            esc(str(d9j.get("groom_upapada", "-"))),
                            esc(str(d9j.get("bride_upapada", "-"))),
                        ],
                        [
                            esc(T("D9 7th Lord", "নবাংশ ৭ম পতি", "नवांश 7वां स्वामी")),
                            esc(str(d9j.get("groom_d9_7th_lord", "-"))),
                            esc(str(d9j.get("bride_d9_7th_lord", "-"))),
                        ],
                    ],
                )
            )
            parts.append(
                f"<p>{esc(d9j.get('lagna_synastry_note', ''))} {esc(d9j.get('dk_partner_sync', ''))} {esc(d9j.get('d9_note', ''))}</p>"
            )

        siddh_syn = adv.get("siddh_sutras") or {}
        g_sutras = (siddh_syn.get("groom_sutras") or []) if isinstance(siddh_syn, dict) else []
        b_sutras = (siddh_syn.get("bride_sutras") or []) if isinstance(siddh_syn, dict) else []
        vastu_syn = (siddh_syn.get("astro_vastu_remedies") or []) if isinstance(siddh_syn, dict) else []
        if g_sutras or b_sutras or vastu_syn:
            parts.append(
                f"<h3>{esc(T('Siddh Jyotish Marriage Sutras', 'সিদ্ধ জ্যোতিষ বিবাহ সূত্র', 'सिद्ध ज्योतिष विवाह सूत्र'))}</h3>"
            )
            for p_lbl, slist in ((r.groom.name, g_sutras), (r.bride.name, b_sutras)):
                if slist:
                    parts.append(
                        f"<p><b>{esc(p_lbl)}</b></p><ul>"
                        + "".join(
                            f"<li><b>{esc(it.get('title', ''))}</b>: {esc(it.get('description', ''))}</li>"
                            for it in slist
                        )
                        + "</ul>"
                    )
            if vastu_syn:
                parts.append(
                    f"<p><b>{esc(T('Siddh Astro-Vastu & Household Harmony', 'সিদ্ধ অ্যাস্ট্রো-বাস্তু ও গৃহশান্তি', 'सिद्ध एस्ट्रो-वास्तु व गृह शांति'))}</b></p><ul>"
                    + "".join(
                        f"<li><b>{esc(it.get('title', ''))}</b>: {esc(it.get('description', ''))}</li>"
                        for it in vastu_syn[:6]
                    )
                    + "</ul>"
                )

        lk_syn = adv.get("lal_kitab") or {}
        if isinstance(lk_syn, dict) and lk_syn:
            parts.append(
                f"<h3>{esc(T('1952 Lal Kitab Couple Karma & Upay', '১৯৫২ লাল কিতাব যৌথ কর্মঋণ ও উপায়', '1952 लाल किताब युगल कर्म एवं उपाय'))}</h3>"
            )
            if lk_syn.get("seventh_house_note"):
                parts.append(f"<p>{esc(lk_syn['seventh_house_note'])}</p>")
            sp_rins = lk_syn.get("stri_or_putra_rin") or []
            gk = lk_syn.get("groom_chart_kinds") or []
            bk = lk_syn.get("bride_chart_kinds") or []
            if gk or bk or sp_rins:
                parts.append(
                    f"<p class='small'><b>{esc(T('Teva Type & Rin', 'টেওয়া ধরন ও ঋণ', 'टेवा प्रकार व ऋण'))}</b>: "
                    f"{g_name}: {esc(', '.join(gk) or '-')}; {b_name}: {esc(', '.join(bk) or '-')}"
                    + (f" — {esc(', '.join(sp_rins))}" if sp_rins else "")
                    + "</p>"
                )
            c_rems = lk_syn.get("couple_remedies") or []
            if c_rems:
                parts.append(bullets([str(x) for x in c_rems]))

        num_syn = adv.get("numerology") or {}
        if isinstance(num_syn, dict) and num_syn:
            parts.append(
                f"<h3>{esc(T('Vedic Numerology Harmony', 'বৈদিক নিউমেরোলজি সামঞ্জস্য', 'वैदिक अंकज्योतिष सामंजस्य'))} "
                f"({esc(num(num_syn.get('compatibility_score', 0), lang))}/{esc(num(100, lang))})</h3>"
            )
            parts.append(
                table(
                    [T("Number", "সংখ্যা", "अंक"), g_name, b_name, T("Sync", "সামঞ্জস্য", "तालमेल")],
                    [
                        [
                            esc(T("Mulank (Birth)", "মূলাঙ্ক", "मूलांक")),
                            esc(num(num_syn.get("groom_mulank", "-"), lang)),
                            esc(num(num_syn.get("bride_mulank", "-"), lang)),
                            esc(str(num_syn.get("mulank_relation", "-"))),
                        ],
                        [
                            esc(T("Bhagyank (Destiny)", "ভাগ্যাঙ্ক", "भाग्यांक")),
                            esc(num(num_syn.get("groom_bhagyank", "-"), lang)),
                            esc(num(num_syn.get("bride_bhagyank", "-"), lang)),
                            esc(str(num_syn.get("bhagyank_relation", "-"))),
                        ],
                        [
                            esc(T("Name Vibration", "নাম সংখ্যা", "नाम अंक")),
                            esc(num(num_syn.get("groom_name_number", "-"), lang)),
                            esc(num(num_syn.get("bride_name_number", "-"), lang)),
                            esc(str(num_syn.get("name_relation", "-"))),
                        ],
                    ],
                )
            )

    # 10. Remedies
    parts.append(f"<h2>{esc(T('10. Remedies', '১০. প্রতিকার', '10. उपाय'))}</h2>")
    remedies = list(fc.remedies_guidance or []) if fc is not None else []
    for c in r.cancellations:
        if c.is_present and not c.is_cancelled and c.remedy:
            remedies.append(c.remedy)
    if rj is not None and rj.is_present and rj.remedy:
        remedies.append(rj.remedy)
    parts.append(bullets(list(dict.fromkeys(remedies))))
    special = get_special_remedy("relationship_harmony", lang)
    if special:
        parts.append(
            f"<h3>{esc(special.get('title', ''))}</h3>"
            + bullets(list(special.get("items") or [])[:6])
        )
        parts.append(
            f"<p class='small'>{esc(T('From the Lal Kitab remedies collection.', 'লাল কিতাব প্রতিকার সংগ্রহ থেকে।', 'लाल किताब उपाय संग्रह से।'))}</p>"
        )
    parts.append(f"<div class='box'>{esc(r.classical_recommendation)}</div>")

    # Method
    parts.append(
        f"<h2>{esc(T('How this report was made', 'এই রিপোর্ট কীভাবে তৈরি', 'यह रिपोर्ट कैसे बनी'))}</h2>"
    )
    parts.append(
        "<p class='small'>"
        + esc(
            T(
                f"Planet positions: NASA JPL ephemeris, sidereal with {_ayanamsa_name(groom, lang)} ayanamsa, mean nodes. Ashtakoot and Dashakoot by the "
                "classical tables, with cancellations from Muhurta Chintamani, Brihat Parashara Hora Shastra and Phaladeepika. "
                "Marriage readings from the Bhrigu Nandi Nadi rules and remedies from the Lal Kitab collection in the DivinLink library. "
                "Birth time accuracy matters: a few minutes can change the Ascendant and the Navamsa.",
                f"গ্রহস্থিতি: নাসা জেপিএল এফিমেরিস, {_ayanamsa_name(groom, lang)} অয়নাংশে নিরয়ন, মধ্য রাহু-কেতু। অষ্টকূট ও দশকূট শাস্ত্রীয় সারণি অনুযায়ী, খণ্ডন মুহূর্ত চিন্তামণি, "
                "বৃহৎ পরাশর হোরা শাস্ত্র ও ফলদীপিকা থেকে। বিবাহ বিচার ভৃগু নন্দী নাড়ী নিয়মে, প্রতিকার DivinLink-এর লাল কিতাব সংগ্রহ থেকে। "
                "জন্মসময় সঠিক হওয়া জরুরি: কয়েক মিনিটের তফাতে লগ্ন ও নবাংশ বদলে যেতে পারে।",
                f"ग्रह स्थिति: नासा जेपीएल एफ़ेमेरिस, {_ayanamsa_name(groom, lang)} अयनांश से निरयन, मध्य राहु-केतु। अष्टकूट और दशकूट शास्त्रीय तालिकाओं से, परिहार मुहूर्त चिंतामणि, "
                "बृहत् पराशर होरा शास्त्र और फलदीपिका से। विवाह विचार भृगु नंदी नाड़ी नियमों से, उपाय DivinLink के लाल किताब संग्रह से। "
                "जन्म समय की शुद्धता ज़रूरी है: कुछ मिनट का अंतर लग्न और नवांश बदल सकता है।",
            )
        )
        + "</p>"
    )
    return "".join(parts)


def build_milan_data(groom: ReportPerson, bride: ReportPerson, lang: str) -> dict[str, Any]:
    """Compute pure JSON Kundli Milan report snapshot for MongoDB storage."""
    request = KundliMatchingRequest(
        groom=_person_payload(groom), bride=_person_payload(bride), language=lang
    )
    result = calculate_kundli_matching(request)
    bnn_groom = _bnn_marriage(result.groom_charts, "male", lang, _age(groom))
    bnn_bride = _bnn_marriage(result.bride_charts, "female", lang, _age(bride))
    return {
        "schema_version": 1,
        "template": "milan",
        "language": lang,
        "matching": result.model_dump(mode="json"),
        "bnn_groom": bnn_groom,
        "bnn_bride": bnn_bride,
    }


def render_milan_pdf_from_data(
    groom: ReportPerson, bride: ReportPerson, lang: str, data: dict[str, Any]
) -> bytes:
    """Render Kundli Milan PDF on-demand directly from saved JSON snapshot."""
    result = KundliMatchingResponse.model_validate(data["matching"])
    pdf = ReportPdf(lang)
    _cover(pdf, result, groom, bride)
    _charts_page(pdf, result)
    pdf.story(
        _story_html(
            result,
            groom,
            bride,
            pdf.lang,
            bnn_groom=data.get("bnn_groom"),
            bnn_bride=data.get("bnn_bride"),
        )
    )
    footer = _t(
        lang,
        f"DivinLink Kundli Milan | {result.groom.name} & {result.bride.name} | made by the DivinLink Vedic engine",
        f"DivinLink কুণ্ডলী মিলন | {result.groom.name} ও {result.bride.name} | DivinLink বৈদিক ইঞ্জিনে তৈরি",
        f"DivinLink कुंडली मिलान | {result.groom.name} और {result.bride.name} | DivinLink वैदिक इंजन द्वारा निर्मित",
    )
    return pdf.finish(footer)


def generate_milan_pdf(groom: ReportPerson, bride: ReportPerson, lang: str) -> bytes:
    """The full Kundli Milan report for this couple, as PDF bytes."""
    data = build_milan_data(groom, bride, lang)
    return render_milan_pdf_from_data(groom, bride, lang, data)
