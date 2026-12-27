"""Numerology report: name, date of birth and mobile number, en/bn/hi.

Every number comes from the existing numerology engine (`numerology_engine`
for Mulank, Bhagyank, Kua, personal year, name, mobile and the current
dasha; `vedic_numerology` for the Vedic grid, yogas, missing numbers and the
45-year cycle). The words come from `numerology_text` or from the engine's
own fields in the report's language.

`build_numerology_data` makes the JSON snapshot saved on the order;
`render_numerology_pdf_from_data` draws the PDF from it on download.
"""

from __future__ import annotations

import re
from contextlib import suppress
from datetime import UTC, datetime
from typing import Any

import pymupdf

from app.models.report_store import ReportPerson
from app.services.astrology.kundli_royal_theme import (
    CREAM_FILL_RGB,
    _draw_ornate_box_mupdf,
)
from app.services.astrology.numerology_profiles import PROFILE_FACTS
from app.services.report_store import numerology_text as nt
from app.services.report_store.numerology_text import pick
from app.services.report_store.pdf_kit import (
    A4,
    BRAND_DARK,
    CREAM,
    MARGIN,
    STROKE,
    ReportPdf,
    bullets,
    esc,
    table,
)
from app.services.report_store.terms import num

SCHEMA_VERSION = 1

_BENGALI = re.compile("[ঀ-৿]")
_DEVANAGARI = re.compile("[ऀ-ॣ०-ॿ]")  # dandas are shared with Bengali
_PLANET_NO = {
    "sun": 1,
    "moon": 2,
    "jupiter": 3,
    "rahu": 4,
    "mercury": 5,
    "venus": 6,
    "ketu": 7,
    "saturn": 8,
    "mars": 9,
}


def _t(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def fits_script(text: Any, lang: str) -> bool:
    """True when `text` can be shown with the report's font (no other Indian script)."""
    s = "" if text is None else str(text)
    if lang == "bn":
        return not _DEVANAGARI.search(s)
    if lang == "hi":
        return not _BENGALI.search(s)
    return not (_BENGALI.search(s) or _DEVANAGARI.search(s))


def _ok(text: Any, lang: str) -> str:
    """The text if it fits the report's script, else nothing (never a box of missing glyphs)."""
    return str(text) if text and fits_script(text, lang) else ""


def _date(iso: str, lang: str) -> str:
    try:
        d = datetime.strptime(str(iso)[:10], "%Y-%m-%d")
    except ValueError:
        return str(iso)
    return num(d.strftime("%d/%m/%Y"), lang)


def _planet(name_or_no: Any, lang: str) -> str:
    if isinstance(name_or_no, int):
        return pick(nt.PLANET.get(name_or_no), lang)
    parts = [k.strip().lower() for k in str(name_or_no).split("(")[0].split("/")]
    nos = [_PLANET_NO.get(k) for k in parts if k]
    if nos and all(nos):
        return " / ".join(pick(nt.PLANET[n], lang) for n in nos if n)
    return _ok(name_or_no, lang)


def _element(raw: Any, lang: str) -> str:
    parts = [k.strip().lower() for k in str(raw or "").split("(")[0].split("/")]
    words = [pick(nt.ELEMENT.get(k), lang) for k in parts if k]
    return " / ".join(w for w in words if w)


def _relation(of: int, other: int) -> str:
    from app.services.astrology.numerology_engine import FRIENDSHIP_TABLE

    if of == other:
        return "same"
    row = FRIENDSHIP_TABLE.get(of, {})
    if other in row.get("friends", []):
        return "friend"
    if other in row.get("enemies", []):
        return "enemy"
    return "neutral"


def _rel_class(rel: str) -> str:
    return {"friend": "good", "same": "good", "enemy": "bad"}.get(rel, "mid")


def _quality_class(q: str) -> str:
    return (
        "good" if "Favorable" in q and "Un" not in q else ("bad" if "Unfavorable" in q else "mid")
    )


def _compound(n: int, lang: str) -> tuple[str, str, str]:
    """(title, meaning, quality key) for a Chaldean compound number."""
    from app.services.astrology.numerology_engine import COMPOUND_NAMES, reduce_to_single_digit

    raw = COMPOUND_NAMES.get(n)
    if raw is None:
        root = reduce_to_single_digit(n)
        return (
            _t(
                lang,
                f"Compound {n} (reduces to {root})",
                f"যৌগিক {num(n, lang)} (মূল {num(root, lang)})",
                f"संयुक्त अंक {n} (मूल {root})",
            ),
            "",
            "Neutral",
        )
    if lang == "en":
        return raw["name"], raw["meaning"], raw["quality"]
    (t_bn, t_hi), (m_bn, m_hi) = nt.COMPOUND[n]
    return (t_bn, m_bn, raw["quality"]) if lang == "bn" else (t_hi, m_hi, raw["quality"])


# ------------------------------------------------------------------ data


def _mask_account(raw: str) -> str:
    digits = re.sub(r"[^0-9]", "", raw or "")
    if len(digits) <= 4:
        return digits
    return "••••" + digits[-4:]


def build_numerology_data(
    person: ReportPerson,
    mobile: str | None,
    lang: str,
    year: int | None = None,
    options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Synchronous. The JSON snapshot for one order."""
    from app.services.astrology.numerology_engine import (
        audit_vehicle_bank_numerology,
        calculate_full_numerology,
        calculate_name_numerology,
        compare_mobile_numbers,
        correct_mobile_number,
        correct_name_spelling,
        evaluate_business_numerology,
    )

    opts = dict(options or {})
    year = int(opts.get("prediction_year") or year or datetime.now(UTC).year)
    birth = f"{person.year:04d}-{person.month:02d}-{person.day:02d}"
    gender = person.gender if person.gender in ("male", "female") else "male"

    calling_names: list[str] = [
        str(n).strip()
        for n in (opts.get("calling_names") or [])
        if str(n).strip() and str(n).strip().lower() != person.name.strip().lower()
    ][:5]
    raw_count = opts.get("calling_names_count")
    calling_count = int(raw_count) if raw_count else 1
    if calling_names:
        calling_count = max(calling_count, len(calling_names))

    result = calculate_full_numerology(
        full_name=person.name,
        birth_date_str=birth,
        gender=gender,
        mobile_number=mobile,
        prediction_year=year,
        calling_names_count=calling_count,
        language=lang,
    )
    m_no = result.mulank.number
    b_no = result.bhagyank.number
    data = result.model_dump(mode="json")
    correction = correct_name_spelling(
        person.name,
        m_no,
        b_no,
        None,
        lang,
        birth_date=birth,
        calling_names_count=calling_count,
    ).model_dump(mode="json")

    calling_analyses: list[dict[str, Any]] = []
    for cname in calling_names:
        try:
            c_res = calculate_name_numerology(
                cname, m_no, b_no, birth_date_str=birth, calling_names_count=1, language=lang
            )
        except ValueError:  # no letter to read: leave this name out, keep the report
            continue
        calling_analyses.append(
            {
                "name": cname,
                "chaldean_total": c_res.chaldean_total,
                "compound_number": c_res.compound_number,
                "single_number": c_res.single_number,
                "sound_vibration_score": c_res.sound_vibration_score,
            }
        )

    raw_compare = [
        str(m).strip()
        for m in (opts.get("compare_mobiles") or [])
        if str(m).strip()
    ]
    compare_list: list[str] = []
    for candidate in ([mobile] if mobile else []) + raw_compare:
        digits = "".join(ch for ch in candidate if ch.isdigit())
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        elif len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]
        if len(digits) == 10 and digits not in compare_list:
            compare_list.append(digits)

    profession = str(opts.get("profession") or "").strip() or None
    target_goal = str(opts.get("target_goal") or "").strip() or None
    mobile_correction = (
        correct_mobile_number(
            mobile,
            m_no,
            b_no,
            birth_date=birth,
            profession=profession,
            target_goal=target_goal,
            language=lang,
        ).model_dump(mode="json")
        if mobile
        else None
    )
    mobile_comparison = (
        compare_mobile_numbers(
            compare_list[:6], m_no, b_no, profession=profession, birth_date=birth, language=lang
        ).model_dump(mode="json")
        if len(compare_list) >= 2
        else None
    )

    business_name = str(opts.get("business_name") or "").strip()
    business_industry = str(opts.get("business_industry") or "technology").strip()
    business_analysis: dict[str, Any] | None = None
    if business_name:
        with suppress(ValueError):  # an unreadable name or unknown industry drops this part only
            business_analysis = evaluate_business_numerology(
                business_name,
                business_industry,
                owner_mulank=m_no,
                owner_bhagyank=b_no,
                language=lang,
            ).model_dump(mode="json")

    vehicle_number = str(opts.get("vehicle_number") or "").strip()
    vehicle_audit = (
        audit_vehicle_bank_numerology(
            vehicle_number, "vehicle", mulank=m_no, bhagyank=b_no, language=lang
        ).model_dump(mode="json")
        if any(ch.isdecimal() for ch in vehicle_number)
        else None
    )

    bank_account = str(opts.get("bank_account_number") or "").strip()
    bank_audit: dict[str, Any] | None = None
    if any(ch.isdecimal() for ch in bank_account):
        raw_bank = audit_vehicle_bank_numerology(
            bank_account, "bank", mulank=m_no, bhagyank=b_no, language=lang
        ).model_dump(mode="json")
        masked = _mask_account(bank_account)
        raw_bank["masked_account"] = masked
        raw_bank["input_string"] = masked
        raw_bank["extracted_digits"] = masked
        bank_audit = raw_bank

    snapshot: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "template": "numerology",
        "language": lang,
        "year": year,
        "mobile": mobile,
        "profession": profession,
        "calling_names_count": calling_count,
        "numerology": data,
        "name_correction": correction,
    }
    if calling_analyses:
        snapshot["calling_names"] = calling_analyses
    if mobile_correction:
        snapshot["mobile_correction"] = mobile_correction
    if mobile_comparison:
        snapshot["mobile_comparison"] = mobile_comparison
    if business_analysis:
        snapshot["business_analysis"] = business_analysis
    if vehicle_audit:
        snapshot["vehicle_audit"] = vehicle_audit
    if bank_audit:
        snapshot["bank_audit"] = bank_audit
    return snapshot


# ------------------------------------------------------------------ cover


def _grid_html(cells: list[dict[str, Any]], lang: str) -> str:
    rows = []
    for r in range(3):
        tds = []
        for cell in cells[r * 3 : r * 3 + 3]:
            filled = cell["count"] > 0
            digits = num(cell["repeated"], lang) if filled else "-"
            bg = "#FBF2DC" if filled else "#FAF4E6"
            tds.append(
                f"<td style='text-align:center;background-color:{bg};padding:4pt 3pt;width:33.3%;border:0.6pt solid #D4B475;'>"
                f"<div style='font-size:13pt;font-weight:700;line-height:1.15;color:{'#6E1515' if filled else '#C4A882'};'>{esc(digits)}</div>"
                f"<div class='small' style='line-height:1.15;'>{esc(num(cell['digit'], lang))} | {esc(cell.get('planet_' + lang) or cell.get('planet_en'))}</div></td>"
            )
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return "<table style='width:100%;table-layout:fixed;margin:0;'>" + "".join(rows) + "</table>"


def _cover(pdf: ReportPdf, person: ReportPerson, data: dict[str, Any]) -> None:
    lang = pdf.lang
    nd = data["numerology"]
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
        _t(lang, "Numerology Report", "নিউমেরোলজি রিপোর্ট", "अंक ज्योतिष रिपोर्ट"),
        _t(
            lang,
            "Lo Shu grid, core numbers, name, mobile number, numerology dasha and remedies",
            "লো শু গ্রিড, মূল সংখ্যা, নাম, মোবাইল নম্বর, নিউমেরোলজি দশা ও প্রতিকার",
            "लो शु ग्रिड, मूल अंक, नाम, मोबाइल नंबर, अंक दशा और उपाय",
        ),
    )
    birth = num(f"{person.day:02d}/{person.month:02d}/{person.year}", lang)
    mobile = data.get("mobile") or ""
    lines = [
        f"<div style='font-size:15pt;font-weight:700;color:#6E1515;'>{esc(person.name)}</div>",
        "<p>"
        + esc(_t(lang, "Date of birth", "জন্মতারিখ", "जन्म तिथि"))
        + f": <b>{esc(birth)}</b>"
        + (
            " &nbsp;|&nbsp; "
            + esc(_t(lang, "Mobile", "মোবাইল", "मोबाइल"))
            + f": <b>{esc(num(mobile, lang))}</b>"
            if mobile
            else ""
        )
        + "</p>",
    ]
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 70),
        "<div class='box'>" + "".join(lines) + "</div>",
    )
    y += 82

    tiles = [
        (_t(lang, "Mulank", "মূলাঙ্ক", "मूलांक"), nd["mulank"]["number"]),
        (_t(lang, "Bhagyank", "ভাগ্যাঙ্ক", "भाग्यांक"), nd["bhagyank"]["number"]),
        (_t(lang, "Kua", "কুয়া", "कुआ"), nd["kua_number"]),
        (_t(lang, "Name", "নামাঙ্ক", "नामांक"), nd["name_analysis"]["single_number"]),
    ]
    if nd.get("mobile_analysis"):
        tiles.append((_t(lang, "Mobile", "মোবাইল", "मोबाइल"), nd["mobile_analysis"]["single_digit"]))
    tiles.append(
        (
            _t(
                lang,
                f"Year {data['year']}",
                f"বর্ষ {num(data['year'], 'bn')}",
                f"वर्ष {data['year']}",
            ),
            nd["year_prediction_number"],
        )
    )
    tile_w = round(100.0 / max(1, len(tiles)), 2)
    cols = "".join(f"<col style='width:{tile_w}%;'/>" for _ in tiles)
    cells = "".join(
        f"<td style='text-align:center;width:{tile_w}%;background-color:#FBF2DC;border:0.7pt solid #C4963B;padding:5pt 2pt;'>"
        f"<div class='score'>{esc(num(v, lang))}</div><div class='small'>{esc(label)}</div></td>"
        for label, v in tiles
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 64),
        f"<table style='width:100%;table-layout:fixed;margin:0;'><colgroup>{cols}</colgroup><tr>{cells}</tr></table>",
        fit=True,
    )
    y += 74

    vedic = nd.get("vedic_numerology") or {}
    if vedic.get("grid_cells"):
        gw = 320
        x0 = (A4.width - gw) / 2
        pdf.html_box(
            batch,
            pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 18),
            f"<p style='text-align:center;'><b>{esc(_t(lang, 'Your Vedic (Lo Shu) grid', 'আপনার বৈদিক (লো শু) গ্রিড', 'आपका वैदिक (लो शु) ग्रिड'))}</b> "
            f"<span class='small'>3-1-9 / 6-7-5 / 2-8-4</span></p>",
        )
        y += 22
        _draw_ornate_box_mupdf(page, pymupdf.Rect(x0 - 8, y - 6, x0 + gw + 8, y + 150), fill=CREAM_FILL_RGB)
        pdf.html_box(
            batch, pymupdf.Rect(x0, y, x0 + gw, y + 144), _grid_html(vedic["grid_cells"], lang), fit=True
        )
        y += 160

    note = _t(
        lang,
        "Made by the DivinLink numerology engine from your name, date of birth and mobile number, "
        "following the Chaldean and Vedic numerology rules our numerologists work with. "
        "It is guidance for reflection, not a guarantee.",
        "আপনার নাম, জন্মতারিখ ও মোবাইল নম্বর থেকে DivinLink নিউমেরোলজি ইঞ্জিনে তৈরি, "
        "আমাদের সংখ্যাতত্ত্ববিদদের ব্যবহৃত ক্যালডিয়ান ও বৈদিক নিয়ম মেনে। এটি ভাবনার জন্য দিশা, কোনো নিশ্চয়তা নয়।",
        "आपके नाम, जन्म तिथि और मोबाइल नंबर से DivinLink अंक ज्योतिष इंजन द्वारा निर्मित, "
        "हमारे अंक ज्योतिषियों के कैल्डियन और वैदिक नियमों के अनुसार। यह चिंतन के लिए मार्गदर्शन है, कोई गारंटी नहीं।",
    )
    note_y = max(y + 10, 585.0)
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, note_y, A4.width - MARGIN, min(note_y + 72, 675.0)),
        f"<div class='box'><p class='small' style='margin:0;'>{esc(note)}</p></div>",
    )
    batch.flush()


# ------------------------------------------------------------------ story


def _core(nd: dict[str, Any], data: dict[str, Any], lang: str) -> str:
    m, b = nd["mulank"]["number"], nd["bhagyank"]["number"]
    na = nd["name_analysis"]
    rows = [
        [
            esc(_t(lang, "Mulank (driver)", "মূলাঙ্ক (চালক সংখ্যা)", "मूलांक (चालक अंक)")),
            esc(num(m, lang)),
            esc(_planet(m, lang)),
            esc(
                _t(
                    lang,
                    "Your nature and the way you act",
                    "আপনার স্বভাব ও কাজের ধরন",
                    "आपका स्वभाव और कार्यशैली",
                )
            ),
        ],
        [
            esc(_t(lang, "Bhagyank (destiny)", "ভাগ্যাঙ্ক (ভাগ্য সংখ্যা)", "भाग्यांक (भाग्य अंक)")),
            esc(num(b, lang)),
            esc(_planet(b, lang)),
            esc(_t(lang, "Your life path and purpose", "জীবনের পথ ও লক্ষ্য", "जीवन पथ और उद्देश्य")),
        ],
        [
            esc(_t(lang, "Kua number", "কুয়া সংখ্যা", "कुआ अंक")),
            esc(num(nd["kua_number"], lang)),
            esc(_planet(nd["kua_number"], lang)),
            esc(
                _t(
                    lang,
                    "Your energy number for direction and space",
                    "দিক ও স্থানের জন্য আপনার শক্তি সংখ্যা",
                    "दिशा और स्थान के लिए आपका ऊर्जा अंक",
                )
            ),
        ],
        [
            esc(_t(lang, "Name number", "নামাঙ্ক", "नामांक")),
            esc(f"{num(na['compound_number'], lang)} / {num(na['single_number'], lang)}"),
            esc(_planet(na["single_number"], lang)),
            esc(
                _t(
                    lang,
                    "Chaldean total of your name",
                    "আপনার নামের ক্যালডিয়ান যোগফল",
                    "आपके नाम का कैल्डियन योग",
                )
            ),
        ],
    ]
    if nd.get("mobile_analysis"):
        mo = nd["mobile_analysis"]
        rows.append(
            [
                esc(_t(lang, "Mobile number total", "মোবাইল নম্বরের যোগফল", "मोबाइल नंबर का योग")),
                esc(f"{num(mo['compound_number'], lang)} / {num(mo['single_digit'], lang)}"),
                esc(_planet(mo["single_digit"], lang)),
                esc(
                    _t(
                        lang,
                        "The vibration you carry every day",
                        "প্রতিদিন যে কম্পন সঙ্গে রাখেন",
                        "हर दिन साथ रहने वाली तरंग",
                    )
                ),
            ]
        )
    rows.append(
        [
            esc(
                _t(
                    lang,
                    f"Personal year {data['year']}",
                    f"ব্যক্তিগত বর্ষ {num(data['year'], 'bn')}",
                    f"व्यक्तिगत वर्ष {data['year']}",
                )
            ),
            esc(num(nd["year_prediction_number"], lang)),
            esc(_planet(nd["year_prediction_number"], lang)),
            esc(_t(lang, "The theme of this year", "এই বছরের মূল সুর", "इस वर्ष का मूल स्वर")),
        ]
    )
    head = [
        _t(lang, "Number", "সংখ্যা", "अंक"),
        _t(lang, "Value", "মান", "मान"),
        _t(lang, "Planet", "গ্রহ", "ग्रह"),
        _t(lang, "What it shows", "কী বোঝায়", "क्या दर्शाता है"),
    ]
    return f"<h2>{esc(_t(lang, 'Your core numbers', 'আপনার মূল সংখ্যাগুলি', 'आपके मूल अंक'))}</h2>" + table(
        head, rows
    )


def _join(items: list[str], table_: dict[str, nt.T], lang: str) -> str:
    out = [pick(table_.get(i), lang) or _ok(i, lang) for i in items]
    return ", ".join(x for x in out if x)


def _mulank(nd: dict[str, Any], lang: str) -> str:
    mp = nd["mulank"]
    n = mp["number"]
    words = nt.MULANK[n]
    facts = PROFILE_FACTS[n]
    rows = [
        (_t(lang, "Ruling planet", "অধিপতি গ্রহ", "स्वामी ग्रह"), _planet(n, lang)),
        (_t(lang, "Deity", "দেবতা", "देवता"), pick(words["deity"], lang)),
        (_t(lang, "Metal", "ধাতু", "धातु"), pick(words["metal"], lang)),
        (_t(lang, "Lucky colours", "শুভ রং", "शुभ रंग"), _join(mp["colors"], nt.COLOR, lang)),
        (
            _t(lang, "Colours to avoid", "যে রং এড়াবেন", "जिन रंगों से बचें"),
            _join([c.split("(")[0].strip() for c in mp["unlucky_colors"]], nt.COLOR, lang),
        ),
        (_t(lang, "Lucky direction", "শুভ দিক", "शुभ दिशा"), pick(words["direction"], lang)),
        (
            _t(lang, "Lucky numbers", "শুভ সংখ্যা", "शुभ अंक"),
            ", ".join(num(x, lang) for x in mp["lucky_numbers"]),
        ),
        (
            _t(lang, "Unlucky numbers", "অশুভ সংখ্যা", "अशुभ अंक"),
            ", ".join(num(x, lang) for x in mp["unlucky_numbers"]),
        ),
        (_t(lang, "Lucky days", "শুভ বার", "शुभ वार"), _join(mp["lucky_days"], nt.WEEKDAY, lang)),
        (_t(lang, "Lucky months", "শুভ মাস", "शुभ महीने"), _join(mp["lucky_months"], nt.MONTH, lang)),
        (
            _t(lang, "Lucky dates", "শুভ তারিখ", "शुभ तारीखें"),
            ", ".join(num(x, lang) for x in facts["lucky_dates"]),
        ),
        (
            _t(lang, "Important ages", "গুরুত্বপূর্ণ বয়স", "महत्वपूर्ण आयु"),
            ", ".join(num(x, lang) for x in facts["lucky_years"]),
        ),
        (_t(lang, "Gemstone", "রত্ন", "रत्न"), pick(words["gemstone"], lang)),
        (_t(lang, "Things of this number", "এই সংখ্যার বস্তু", "इस अंक की वस्तुएँ"), pick(words["items"], lang)),
        (
            _t(lang, "Health: take care with", "স্বাস্থ্য সতর্কতা", "स्वास्थ्य सावधानी"),
            pick(words["health"], lang),
        ),
        (_t(lang, "Suitable work", "উপযুক্ত পেশা", "उपयुक्त व्यवसाय"), pick(words["profession"], lang)),
    ]
    body = table(
        [_t(lang, "Item", "বিষয়", "विषय"), _t(lang, "For you", "আপনার জন্য", "आपके लिए")],
        [[esc(a), esc(b)] for a, b in rows if b],
    )
    return (
        f"<h2>{esc(_t(lang, f'Mulank {n}: your driver number', f'মূলাঙ্ক {num(n, lang)}: আপনার চালক সংখ্যা', f'मूलांक {n}: आपका चालक अंक'))}</h2>"
        f"<p class='lead'>{esc(_t(lang, 'The Mulank is the day of your birth reduced to one digit. It shapes your temperament, habits and first reactions.', 'জন্মের দিনকে এক অঙ্কে আনলে মূলাঙ্ক পাওয়া যায়। এটি আপনার স্বভাব, অভ্যাস ও প্রথম প্রতিক্রিয়া গড়ে দেয়।', 'जन्म के दिन को एक अंक में लाने पर मूलांक मिलता है। यह आपका स्वभाव, आदतें और पहली प्रतिक्रिया तय करता है।'))}</p>"
        + body
    )


def _bhagyank(nd: dict[str, Any], lang: str) -> str:
    n = nd["bhagyank"]["number"]
    words = nt.BHAGYANK[n]
    strengths = words["strengths"][nt._IDX.get(lang, 0)]  # type: ignore[index]
    return (
        f"<h2>{esc(_t(lang, f'Bhagyank {n}: your destiny number', f'ভাগ্যাঙ্ক {num(n, lang)}: আপনার ভাগ্য সংখ্যা', f'भाग्यांक {n}: आपका भाग्य अंक'))}</h2>"
        f"<p class='lead'>{esc(_t(lang, 'The Bhagyank is your full date of birth added up to one digit. It shows the road your life keeps returning to.', 'সম্পূর্ণ জন্মতারিখ যোগ করে এক অঙ্কে আনলে ভাগ্যাঙ্ক। এটি দেখায় জীবন কোন পথে বারবার ফিরে আসে।', 'पूरी जन्म तिथि जोड़कर एक अंक में लाने पर भाग्यांक मिलता है। यह दिखाता है कि जीवन बार-बार किस राह पर लौटता है।'))}</p>"
        f"<p><b>{esc(_t(lang, 'Planet', 'গ্রহ', 'ग्रह'))}:</b> {esc(_planet(n, lang))}</p>"
        f"<p>{esc(pick(words['summary'], lang))}</p>"  # type: ignore[arg-type]
        f"<h3>{esc(_t(lang, 'Your strengths', 'আপনার শক্তি', 'आपकी शक्तियाँ'))}</h3>"
        + bullets(list(strengths))
        + f"<div class='box'><b>{esc(_t(lang, 'Life lesson', 'জীবনের শিক্ষা', 'जीवन की सीख'))}:</b> {esc(pick(words['karmic'], lang))}</div>"  # type: ignore[arg-type]
    )


def _year_and_kua(nd: dict[str, Any], data: dict[str, Any], lang: str) -> str:
    y, n = data["year"], nd["year_prediction_number"]
    kua = nd["kua_number"]
    return (
        f"<h2>{esc(_t(lang, f'Your personal year {y}', f'আপনার ব্যক্তিগত বর্ষ {num(y, lang)}', f'आपका व्यक्तिगत वर्ष {y}'))}</h2>"
        f"<p class='lead'>{esc(_t(lang, f'Birth month, birth day, the last two digits of {y} and the number of the weekday your birthday falls on that year, added to one digit, give {n}.', f'জন্মমাস, জন্মদিন, {num(y, lang)}-এর শেষ দুই অঙ্ক আর সেই বছর জন্মদিন যে বারে পড়ে তার সংখ্যা যোগ করে এক অঙ্কে আনলে হয় {num(n, lang)}।', f'जन्म माह, जन्म दिन, {y} के अंतिम दो अंक और उस वर्ष जन्मदिन जिस वार को पड़ता है उसका अंक जोड़कर एक अंक में लाने पर {n} आता है।'))}</p>"
        f"<div class='box'>{esc(pick(nt.YEAR.get(n), lang))}</div>"
        f"<h3>{esc(_t(lang, f'Kua number {kua}', f'কুয়া সংখ্যা {num(kua, lang)}', f'कुआ अंक {kua}'))}</h3>"
        f"<p>{esc(_t(lang, f'Worked out from your year of birth and gender. Its planet is {_planet(kua, lang)}; use it with the lucky direction of your Mulank when you choose where to sit, sleep or face while working.', f'জন্মসাল ও লিঙ্গ থেকে গণনা করা। এর গ্রহ {_planet(kua, lang)}; কোথায় বসবেন, ঘুমাবেন বা কাজের সময় কোন দিকে মুখ করবেন তা ঠিক করতে মূলাঙ্কের শুভ দিকের সাথে এটি ব্যবহার করুন।', f'जन्म वर्ष और लिंग से गणना। इसका ग्रह {_planet(kua, lang)} है; बैठने, सोने या काम करते समय किस दिशा में मुख करें, यह तय करने में मूलांक की शुभ दिशा के साथ इसका उपयोग करें।'))}</p>"
    )


def _grid(nd: dict[str, Any], lang: str) -> str:
    vedic = nd.get("vedic_numerology") or {}
    cells = vedic.get("grid_cells") or []
    out = [
        f"<h2>{esc(_t(lang, 'The Vedic (Lo Shu) grid', 'বৈদিক (লো শু) গ্রিড', 'वैदिक (लो शु) ग्रिड'))}</h2>",
        f"<p class='lead'>{esc(_t(lang, 'Every digit of your date of birth, with your Mulank and Bhagyank, is placed in the 3-1-9 / 6-7-5 / 2-8-4 grid. A digit that repeats grows stronger; a missing digit is a quality to build.', 'জন্মতারিখের প্রতিটি অঙ্ক, মূলাঙ্ক ও ভাগ্যাঙ্ক সহ, ৩-১-৯ / ৬-৭-৫ / ২-৮-৪ গ্রিডে বসানো হয়। যে অঙ্ক বারবার আসে তা শক্তিশালী হয়; যে অঙ্ক নেই সেই গুণ গড়ে তুলতে হয়।', 'जन्म तिथि का हर अंक, मूलांक और भाग्यांक सहित, 3-1-9 / 6-7-5 / 2-8-4 ग्रिड में रखा जाता है। जो अंक दोहराता है वह प्रबल होता है; जो अंक नहीं है उस गुण को विकसित करना होता है।'))}</p>",
    ]
    rows = [
        [
            esc(num(c["digit"], lang)),
            esc(num(c["repeated"], lang) if c["count"] else "–"),
            esc(c.get(f"planet_{lang}") or c.get("planet_en")),
            esc(_ok(c.get(f"direction_{lang}"), lang) or c.get("direction_en")),
            esc(c.get(f"trait_{lang}") or c.get("trait_en")),
            esc(c.get(f"verdict_{lang}") or c.get("verdict_en")),
        ]
        for c in cells
    ]
    out.append(
        table(
            [
                _t(lang, "Digit", "অঙ্ক", "अंक"),
                _t(lang, "In your grid", "আপনার গ্রিডে", "आपके ग्रिड में"),
                _t(lang, "Planet", "গ্রহ", "ग्रह"),
                _t(lang, "Direction", "দিক", "दिशा"),
                _t(lang, "Quality", "গুণ", "गुण"),
                _t(lang, "Reading", "ফলাফল", "फल"),
            ],
            rows,
        )
    )
    yogas = vedic.get("yogas") or []
    if yogas:
        out.append(
            f"<h3>{esc(_t(lang, 'Planes and yogas in your grid', 'আপনার গ্রিডের স্তর ও যোগ', 'आपके ग्रिड के तल और योग'))}</h3>"
        )
        yrows = []
        for yg in yogas:
            pct = int(yg.get("completion_pct") or 0)
            cls = "good" if yg.get("is_active") else ("mid" if pct else "bad")
            state = (
                _t(lang, "Formed", "গঠিত", "बना हुआ")
                if yg.get("is_active")
                else (
                    _t(lang, f"{pct}% formed", f"{num(pct, lang)}% গঠিত", f"{pct}% बना")
                    if pct
                    else _t(lang, "Not formed", "গঠিত নয়", "नहीं बना")
                )
            )
            yrows.append(
                [
                    esc(yg.get(f"name_{lang}") or yg.get("name_en")),
                    f"<span class='{cls}'>{esc(state)}</span>",
                    esc(yg.get(f"empty_{lang}") or yg.get(f"desc_{lang}") or yg.get("desc_en")),
                ]
            )
        out.append(
            table(
                [
                    _t(lang, "Yoga / plane", "যোগ / স্তর", "योग / तल"),
                    _t(lang, "Status", "অবস্থা", "स्थिति"),
                    _t(lang, "Meaning", "অর্থ", "अर्थ"),
                ],
                yrows,
            )
        )
    missing = vedic.get("missing_numbers") or []
    if missing:
        out.append(
            f"<h3>{esc(_t(lang, 'Missing numbers and their remedies', 'অনুপস্থিত সংখ্যা ও প্রতিকার', 'अनुपस्थित अंक और उपाय'))}</h3>"
        )
        mrows = [
            [
                esc(num(mi["digit"], lang)),
                esc(mi.get(f"planet_{lang}") or mi.get("planet_en")),
                esc(mi.get(f"remedy_{lang}") or mi.get("remedy_en")),
                esc(pick(nt.RUDRAKSHA.get(mi["digit"]), lang)),
                esc(pick(nt.CRYSTAL.get(mi["digit"]), lang)),
            ]
            for mi in missing
        ]
        out.append(
            table(
                [
                    _t(lang, "Digit", "অঙ্ক", "अंक"),
                    _t(lang, "Planet", "গ্রহ", "ग्रह"),
                    _t(lang, "Remedy", "প্রতিকার", "उपाय"),
                    _t(lang, "Rudraksha", "রুদ্রাক্ষ", "रुद्राक्ष"),
                    _t(lang, "Crystal", "ক্রিস্টাল", "क्रिस्टल"),
                ],
                mrows,
            )
        )
    return "".join(out)


def _dasha(nd: dict[str, Any], lang: str) -> str:
    out = [
        f"<h2>{esc(_t(lang, 'Numerology dasha', 'নিউমেরোলজি দশা', 'अंक ज्योतिष दशा'))}</h2>",
        f"<p class='lead'>{esc(_t(lang, 'Each number rules a stretch of your life. The first period is your Mulank and starts at birth; each lasts as many years as its number.', 'প্রতিটি সংখ্যা জীবনের একটি সময় শাসন করে। প্রথম দশা আপনার মূলাঙ্ক, জন্ম থেকে শুরু; প্রতিটি দশা তার সংখ্যার সমান বছর চলে।', 'हर अंक जीवन के एक कालखंड पर शासन करता है। पहली दशा आपका मूलांक है जो जन्म से शुरू होती है; हर दशा अपने अंक जितने वर्ष चलती है।'))}</p>",
    ]
    levels = {
        "MD": _t(lang, "Mahadasha", "মহাদশা", "महादशा"),
        "AD": _t(lang, "Antardasha", "অন্তর্দশা", "अंतर्दशा"),
        "PD": _t(lang, "Pratyantardasha", "প্রত্যন্তর্দশা", "प्रत्यंतर्दशा"),
        "SD": _t(lang, "Sukshma Dasha", "সূক্ষ্ম দশা", "सूक्ष्म दशा"),
    }
    current = nd.get("dasha_timeline") or []
    if current:
        rows = []
        for d in current:
            score = str(d.get("friendship_score") or "").lower()
            rel = "friend" if "friend" in score else ("enemy" if "enemy" in score else "neutral")
            rows.append(
                [
                    esc(levels.get(str(d["level"])[:2], d["level"])),
                    esc(num(d["number"], lang)),
                    esc(_planet(d["number"], lang)),
                    esc(_date(d["start_date"], lang)),
                    esc(_date(d["end_date"], lang)),
                    f"<span class='{_rel_class(rel)}'>{esc(pick(nt.RELATION[rel], lang))}</span>",
                ]
            )
        out.append(f"<h3>{esc(_t(lang, 'Running now', 'এখন চলছে', 'अभी चल रही'))}</h3>")
        out.append(
            table(
                [
                    _t(lang, "Level", "স্তর", "स्तर"),
                    _t(lang, "Number", "সংখ্যা", "अंक"),
                    _t(lang, "Planet", "গ্রহ", "ग्रह"),
                    _t(lang, "From", "থেকে", "से"),
                    _t(lang, "To", "পর্যন্ত", "तक"),
                    _t(lang, "With your numbers", "আপনার সংখ্যার সাথে", "आपके अंकों से"),
                ],
                rows,
            )
        )
    cycle = (nd.get("vedic_numerology") or {}).get("dasha_cycle") or []
    if cycle:
        rows = []
        running = None
        for c in cycle:
            mark = " ◄" if c.get("is_current") else ""
            if c.get("is_current"):
                running = c
            rows.append(
                [
                    esc(num(c["number"], lang)) + esc(mark),
                    esc(c.get(f"planet_{lang}") or c.get("planet_en")),
                    esc(num(c["duration_years"], lang)),
                    esc(_date(c["start_date"], lang)),
                    esc(_date(c["end_date"], lang)),
                ]
            )
        out.append(f"<h3>{esc(_t(lang, 'Your dasha cycle', 'আপনার দশা চক্র', 'आपका दशा चक्र'))}</h3>")
        out.append(
            table(
                [
                    _t(lang, "Number", "সংখ্যা", "अंक"),
                    _t(lang, "Planet", "গ্রহ", "ग्रह"),
                    _t(lang, "Years", "বছর", "वर्ष"),
                    _t(lang, "From", "থেকে", "से"),
                    _t(lang, "To", "পর্যন্ত", "तक"),
                ],
                rows,
                num_cols=(2,),
            )
        )
        if running and running.get("antardashas"):
            arows = [
                [
                    esc(num(a["number"], lang)) + (" ◄" if a.get("is_current") else ""),
                    esc(a.get(f"planet_{lang}") or a.get("planet_en")),
                    esc(_date(a["start_date"], lang)),
                    esc(_date(a["end_date"], lang)),
                    esc(a.get(f"synergy_{lang}") or a.get("synergy_en")),
                ]
                for a in running["antardashas"]
            ]
            out.append(
                f"<h3>{esc(_t(lang, 'Sub-periods of the running dasha', 'চলতি দশার অন্তর্দশা', 'चालू दशा की अंतर्दशाएँ'))}</h3>"
            )
            out.append(
                table(
                    [
                        _t(lang, "Number", "সংখ্যা", "अंक"),
                        _t(lang, "Planet", "গ্রহ", "ग्रह"),
                        _t(lang, "From", "থেকে", "से"),
                        _t(lang, "To", "পর্যন্ত", "तक"),
                        _t(lang, "Effect", "প্রভাব", "प्रभाव"),
                    ],
                    arows,
                )
            )
    insight = nd.get("active_dasha_insight") or {}
    if insight:
        sd_info = insight.get("sd") or {}
        if sd_info:
            out.append(
                f"<div class='box'><b>{esc(_t(lang, 'Sukshma Dasha (SD)', 'সূক্ষ্ম দশা (SD)', 'सूक्ष्म दशा (SD)'))}:</b> "
                f"{esc(num(sd_info.get('number'), lang))} ({esc(_ok(sd_info.get('planet'), lang) or _planet(sd_info.get('number'), lang))}) · "
                f"{esc(num(sd_info.get('start_datetime'), lang))} – {esc(num(sd_info.get('end_datetime'), lang))} "
                f"({esc(num(sd_info.get('duration_hours'), lang))}h)</div>"
            )
        band_txt = _ok(insight.get("synergy_band_label"), lang)
        if band_txt:
            out.append(
                f"<div class='box'><b>{esc(_t(lang, 'Active dasha synergy', 'চলতি দশা সমন্বয়', 'सक्रिय दशा समन्वय'))}:</b> "
                f"{esc(band_txt)}</div>"
            )
        domains = insight.get("four_domains") or {}
        domain_labels = [
            ("career", _t(lang, "Career", "কর্মজীবন", "करियर")),
            ("business", _t(lang, "Business", "ব্যবসা", "व्यापार")),
            ("relationships", _t(lang, "Relationship", "সম্পর্ক ও দাম্পত্য", "रिश्ते व विवाह")),
            ("health", _t(lang, "Health", "স্বাস্থ্য", "स्वास्थ्य")),
        ]
        drows = [
            [esc(lbl), esc(_ok(domains.get(key), lang))]
            for key, lbl in domain_labels
            if _ok(domains.get(key), lang)
        ]
        if drows:
            out.append(
                f"<h3>{esc(_t(lang, 'Four-domain dasha outlook', 'চারটি জীবন-ক্ষেত্রে দশার প্রভাব', 'चार जीवन क्षेत्रों पर दशा का प्रभाव'))}</h3>"
            )
            out.append(
                table(
                    [_t(lang, "Domain", "ক্ষেত্র", "क्षेत्र"), _t(lang, "Outlook", "পূর্বাভাস", "पूर्वानुमान")],
                    drows,
                )
            )
        sd_slots = insight.get("sd_schedule") or []
        if sd_slots:
            sd_rows = [
                [
                    esc(num(sl.get("number"), lang)) + (" ◄" if sl.get("is_current") else ""),
                    esc(_ok(sl.get("planet"), lang) or _planet(sl.get("number"), lang)),
                    esc(num(sl.get("start_datetime"), lang)),
                    esc(num(sl.get("end_datetime"), lang)),
                    esc(_ok(sl.get("relation"), lang)),
                ]
                for sl in sd_slots
            ]
            out.append(
                f"<h3>{esc(_t(lang, 'Hourly Sukshma Dasha schedule (active PD)', 'চলতি প্রত্যন্তর্দশার ঘণ্টা-ভিত্তিক সূক্ষ্ম দশা সূচি', 'सक्रिय प्रत्यंतर्दशा की घंटे-वार सूक्ष्म दशा सूची'))}</h3>"
            )
            out.append(
                table(
                    [
                        _t(lang, "Number", "সংখ্যা", "अंक"),
                        _t(lang, "Planet", "গ্রহ", "ग्रह"),
                        _t(lang, "Start", "শুরু", "प्रारंभ"),
                        _t(lang, "End", "শেষ", "समाप्ति"),
                        _t(lang, "Relation", "সম্পর্ক", "संबंध"),
                    ],
                    sd_rows,
                )
            )
    return "".join(out)


_LETTER_FIELDS = (
    ("personality_vibration", ("Personality", "ব্যক্তিত্ব", "व्यक्तित्व")),
    ("health_tendency", ("Health", "স্বাস্থ্য", "स्वास्थ्य")),
    ("vastu_bedroom_rule", ("Vastu", "বাস্তু", "वास्तु")),
    ("seating_posture_rule", ("Posture", "বসার ভঙ্গি", "बैठने की मुद्रा")),
    ("progeny_family_rule", ("Family", "পরিবার", "परिवार")),
    ("behavioral_quirks", ("Habits", "অভ্যাস", "आदतें")),
    ("correction_warning", ("Before changing the name", "নাম বদলের আগে", "नाम बदलने से पहले")),
)


def _name(nd: dict[str, Any], corr: dict[str, Any], lang: str) -> str:
    na = nd["name_analysis"]
    m, b = nd["mulank"]["number"], nd["bhagyank"]["number"]
    single = int(na["single_number"])
    title, meaning, quality = _compound(int(na["compound_number"]), lang)
    rel_m, rel_b = _relation(m, single), _relation(b, single)
    out = [
        f"<h2>{esc(_t(lang, 'Name numerology', 'নাম সংখ্যাতত্ত্ব', 'नाम अंक ज्योतिष'))}</h2>",
        f"<p class='lead'>{esc(_t(lang, 'Each letter of your name carries a Chaldean value from 1 to 8. Their total is your name number; its single digit should be a friend of your Mulank and Bhagyank.', 'নামের প্রতিটি অক্ষরের ক্যালডিয়ান মান ১ থেকে ৮। তাদের যোগফল আপনার নামাঙ্ক; এর একক অঙ্ক মূলাঙ্ক ও ভাগ্যাঙ্কের মিত্র হওয়া উচিত।', 'नाम के हर अक्षर का कैल्डियन मान 1 से 8 होता है। उनका योग आपका नामांक है; इसका एकल अंक मूलांक और भाग्यांक का मित्र होना चाहिए।'))}</p>",
        "<div class='box'>"
        f"<p><b>{esc(na['full_name'])}</b> = {esc(num(na['chaldean_total'], lang))} → {esc(num(single, lang))} ({esc(_planet(single, lang))})</p>"
        f"<p><b>{esc(title)}</b> <span class='{_quality_class(quality)}'>({esc(pick(nt.QUALITY.get(quality), lang))})</span></p>"
        + (f"<p>{esc(meaning)}</p>" if meaning else "")
        + "</div>",
        table(
            [_t(lang, "Check", "যাচাই", "जाँच"), _t(lang, "Result", "ফলাফল", "परिणाम")],
            [
                [
                    esc(
                        _t(
                            lang,
                            f"Name number {single} with Mulank {m}",
                            f"নামাঙ্ক {num(single, lang)} ও মূলাঙ্ক {num(m, lang)}",
                            f"नामांक {single} और मूलांक {m}",
                        )
                    ),
                    f"<span class='{_rel_class(rel_m)}'>{esc(pick(nt.RELATION[rel_m], lang))}</span>",
                ],
                [
                    esc(
                        _t(
                            lang,
                            f"Name number {single} with Bhagyank {b}",
                            f"নামাঙ্ক {num(single, lang)} ও ভাগ্যাঙ্ক {num(b, lang)}",
                            f"नामांक {single} और भाग्यांक {b}",
                        )
                    ),
                    f"<span class='{_rel_class(rel_b)}'>{esc(pick(nt.RELATION[rel_b], lang))}</span>",
                ],
                [
                    esc(_t(lang, "Sound vibration score", "ধ্বনি কম্পন স্কোর", "ध्वनि तरंग स्कोर")),
                    esc(num(f"{na['sound_vibration_score']}/100", lang)),
                ],
            ],
        ),
    ]
    letters = na.get("letters") or []
    if letters:
        lrows = []
        for le in letters:
            lrows.append(
                [
                    esc(le["letter"]),
                    esc(num(le["value"], lang)),
                    esc(_planet(le.get("ruling_graha") or "", lang)),
                    esc(_element(le.get("sound_element") or le.get("element"), lang)),
                ]
            )
        out.append(f"<h3>{esc(_t(lang, 'Letter by letter', 'অক্ষর অনুযায়ী', 'अक्षर अनुसार'))}</h3>")
        out.append(
            table(
                [
                    _t(lang, "Letter", "অক্ষর", "अक्षर"),
                    _t(lang, "Value", "মান", "मान"),
                    _t(lang, "Planet", "গ্রহ", "ग्रह"),
                    _t(lang, "Element", "তত্ত্ব", "तत्व"),
                ],
                lrows,
                num_cols=(1,),
            )
        )

    first = na.get("first_letter_profile") or {}
    first_rows = [
        [esc(pick(label, lang)), esc(_ok(first.get(key), lang).replace(" • ", " | "))]
        for key, label in _LETTER_FIELDS
        if _ok(first.get(key), lang)
    ]
    if first_rows:
        fl = str(first.get("letter") or "")
        out.append(
            f"<h3>{esc(_t(lang, 'Your first letter: ', 'আপনার আদ্যক্ষর: ', 'आपका पहला अक्षर: ') + fl)}</h3>"
        )
        out.append(
            table([_t(lang, "Area", "বিষয়", "विषय"), _t(lang, "Reading", "ফলাফল", "फल")], first_rows)
        )

    from app.services.astrology.name_vibration_i18n import get_sound_meaning_i18n

    good = na.get("auspicious_sounds") or []
    bad = na.get("inauspicious_sounds") or []
    if good or bad:
        srows = []
        for s, kind in [(g, "good") for g in good] + [(x, "bad") for x in bad]:
            label = (
                _t(lang, "Auspicious", "শুভ", "शुभ")
                if kind == "good"
                else _t(lang, "Inauspicious", "অশুভ", "अशुभ")
            )
            meta = get_sound_meaning_i18n(str(s.get("cluster") or ""), lang=lang)
            eff = (
                (meta.get("meaning") or meta.get("hazard") if isinstance(meta, dict) else meta)
                or s.get("meaning")
                or s.get("effect")
                or ""
            )
            srows.append([esc(s.get("cluster")), f"<span class='{kind}'>{esc(label)}</span>", esc(_ok(eff, lang))])
        heads = [
            _t(lang, "Sound", "ধ্বনি", "ध्वनि"),
            _t(lang, "Type", "ধরন", "प्रकार"),
            _t(lang, "Effect", "প্রভাব", "प्रभाव"),
        ]
        out.append(
            f"<h3>{esc(_t(lang, 'Sound clusters in your name', 'নামের ধ্বনিগুচ্ছ', 'नाम के ध्वनि समूह'))}</h3>"
        )
        out.append(table(heads, srows))

    components = na.get("component_breakdown") or []
    if components:
        crows = []
        for comp in components:
            label = _ok(comp.get("role"), lang)
            harm = _ok(comp.get("harmony"), lang)
            crows.append(
                [
                    esc(label),
                    esc(comp.get("text")),
                    esc(num(comp.get("compound"), lang)),
                    esc(num(comp.get("root"), lang)),
                    esc(harm),
                ]
            )
        out.append(
            f"<h3>{esc(_t(lang, 'Name component harmony', 'নামের অংশভিত্তিক সামঞ্জস্য', 'नाम के भागों का समन्वय'))}</h3>"
        )
        out.append(
            table(
                [
                    _t(lang, "Part", "অংশ", "भाग"),
                    _t(lang, "Text", "শব্দ", "शब्द"),
                    _t(lang, "Compound", "যৌগিক", "संयुक्त"),
                    _t(lang, "Root", "মূল অঙ্ক", "मूलांक"),
                    _t(lang, "Harmony", "সামঞ্জস্য", "तालमेल"),
                ],
                crows,
            )
        )
    elig = _ok(na.get("name_number_eligibility"), lang)
    if elig:
        out.append(
            f"<div class='box'><b>{esc(_t(lang, 'Root & Name Number Check', 'নাম-সংখ্যা যোগ্যতা বিচার', 'नाम-अंक पात्रता नियम'))}:</b> "
            f"{esc(elig)}</div>"
        )

    sutras = na.get("active_sutras") or []
    if sutras:
        out.append(
            f"<h3>{esc(_t(lang, 'Name rules that apply to you', 'আপনার নামে প্রযোজ্য সূত্র', 'आपके नाम पर लागू सूत्र'))}</h3>"
        )
        for s in sutras:
            text = {
                "en": s.get("english_sutra"),
                "bn": s.get("bengali_sutra"),
                "hi": s.get("hindi_sutra"),
            }.get(lang) or ""
            head = s.get("title_bn") if lang == "bn" else (s.get("title") if lang == "en" else "")
            guide = _ok(s.get("actionable_guidance"), lang)
            if not _ok(text, lang):
                continue
            cls = "warn" if "caution" in str(s.get("manifestation_severity") or "") else "box"
            out.append(
                f"<div class='{cls}'>"
                + (f"<p><b>{esc(_ok(head, lang))}</b></p>" if _ok(head, lang) else "")
                + f"<p>{esc(text)}</p>"
                + (f"<p class='small'>{esc(guide)}</p>" if guide else "")
                + "</div>"
            )

    out.append(_name_correction(corr, lang))
    return "".join(out)


_STATUS_CLASS = {"best": "good", "safe": "good", "caution": "mid", "blocked": "bad"}


def _name_correction(corr: dict[str, Any], lang: str) -> str:
    """Name correction. Orders saved before the full audit existed have only the basic fields."""

    def say(text: Any) -> str:
        return esc(num(_ok(text, lang), lang))

    out: list[str] = []
    audit = corr.get("audit") or {}
    if audit:
        cls = {"keep": "box", "improve": "box", "change": "warn"}.get(audit["verdict_key"], "box")
        out.append(
            f"<h3>{esc(_t(lang, 'Name correction', 'নাম সংশোধন', 'नाम संशोधन'))}</h3>"
            f"<div class='{cls}'><p><b>{esc(audit['spelling'])} "
            f"({esc(num(audit['compound'], lang))}/{esc(num(audit['root'], lang))}): "
            f"{say(audit['verdict'])}</b></p>"
            + "".join(f"<p class='small'>• {say(r)}</p>" for r in audit["reasons"])
            + "".join(f"<p class='small'>• {say(r)}</p>" for r in audit.get("notes") or [])
            + "</div>"
        )

    missing = corr.get("missing_numbers") or []
    if missing:
        out.append(
            f"<h3>{esc(_t(lang, 'Missing numbers and your name', 'অনুপস্থিত সংখ্যা ও আপনার নাম', 'अनुपस्थित अंक और आपका नाम'))}</h3>"
        )
        rows = []
        for m in missing:
            supplied = m["supplied"]
            by = ", ".join(m["supplied_by"])
            state = (
                _t(lang, "Name supplies it", "নাম পূরণ করছে", "नाम पूरा करता है")
                if supplied
                else _t(lang, "Still missing", "এখনও অনুপস্থিত", "अब भी अनुपस्थित")
            ) + (f" ({by})" if by else "")
            letters = ", ".join(m["letters"]) or _t(
                lang,
                "Only through name number 9",
                "শুধু নাম-সংখ্যা ৯ হলে",
                "केवल नामांक 9 होने पर",
            )
            rows.append(
                [
                    esc(f"{num(m['digit'], lang)} ({m['planet']})"),
                    say(m["effect"]),
                    esc(letters),
                    f"<span class='{'good' if supplied else 'bad'}'>{esc(state)}</span>",
                ]
            )
        out.append(
            table(
                [
                    _t(lang, "Number", "সংখ্যা", "अंक"),
                    _t(lang, "When it is missing", "না থাকলে", "न होने पर"),
                    _t(lang, "Letters that carry it", "যে অক্ষরে আছে", "जिन अक्षरों में है"),
                    _t(lang, "Your name", "আপনার নাম", "आपका नाम"),
                ],
                rows,
            )
        )

    suggestions = corr.get("suggestions") or []
    if suggestions:
        out.append(
            f"<h3>{esc(_t(lang, 'Spelling options that suit your numbers', 'আপনার সংখ্যার সাথে মানানসই বানান', 'आपके अंकों के अनुकूल वर्तनी'))}</h3>"
        )
        crows = []
        for sg in suggestions:
            c_title, c_meaning, c_quality = _compound(int(sg["new_compound"]), lang)
            check = sg.get("number_check") or {}
            letters = sg.get("letters") or []
            working = ""
            if letters:
                sums = " + ".join(f"{x['letter']}{num(x['value'], lang)}" for x in letters)
                working = f"<br/><span class='small'>{esc(sums)}</span>"
            status = (
                f"<span class='{_STATUS_CLASS.get(check.get('status'), 'mid')}'>{say(check.get('status_label'))}</span>"
                if check
                else f"<span class='{_quality_class(c_quality)}'>{esc(pick(nt.QUALITY.get(c_quality), lang))}</span>"
            )
            sound = say(sg.get("sound_harmony"))
            if audit and sg.get("sound_score"):
                label = _t(lang, "Sound score", "ধ্বনি স্কোর", "ध्वनि स्कोर")
                sound += f"<br/><span class='small'>{esc(label)}: {esc(num(audit['sound_score'], lang))} → {esc(num(sg['sound_score'], lang))}</span>"
            notes = [p["text"] for p in sg.get("parts") or [] if p.get("weakens")]
            extra = [say(r) for r in check.get("reasons") or []]
            if notes:
                extra.append(
                    esc(
                        _t(
                            lang,
                            f"Weaker part: {', '.join(notes)}",
                            f"দুর্বল অংশ: {', '.join(notes)}",
                            f"कमजोर भाग: {', '.join(notes)}",
                        )
                    )
                )
            if sg.get("fills_missing"):
                filled = ", ".join(num(d, lang) for d in sg["fills_missing"])
                extra.append(
                    esc(
                        _t(
                            lang,
                            f"Fills missing number {filled}",
                            f"অনুপস্থিত সংখ্যা {filled} পূরণ করে",
                            f"अनुपस्थित अंक {filled} पूरा करता है",
                        )
                    )
                )
            extra += [say(w) for w in sg.get("warnings") or []]
            crows.append(
                [
                    f"<b>{esc(sg['suggested_spelling'])}</b>{working}",
                    esc(f"{num(sg['new_compound'], lang)} / {num(sg['new_single_digit'], lang)}")
                    + f"<br/>{status}",
                    esc(c_title)
                    + (f"<br/><span class='small'>{esc(c_meaning)}</span>" if c_meaning else "")
                    + "".join(f"<br/><span class='small'>• {x}</span>" for x in extra if x),
                    sound,
                ]
            )
        out.append(
            table(
                [
                    _t(lang, "Spelling", "বানান", "वर्तनी"),
                    _t(lang, "Number", "সংখ্যা", "अंक"),
                    _t(lang, "Compound meaning", "যৌগিক অর্থ", "संयुक्त अंक का अर्थ"),
                    _t(lang, "Sound", "ধ্বনি", "ध्वनि"),
                ],
                crows,
            )
        )
    if corr.get("target_notice"):
        out.append(f"<p class='small'>{say(corr['target_notice'])}</p>")

    guide = corr.get("number_guide") or []
    if guide:
        out.append(
            f"<h3>{esc(_t(lang, 'Which name numbers suit you', 'কোন নাম-সংখ্যা আপনার জন্য', 'कौन से नामांक आपके लिए'))}</h3>"
        )
        order = {"best": 0, "safe": 1, "caution": 2, "blocked": 3}
        out.append(
            table(
                [
                    _t(lang, "Number", "সংখ্যা", "अंक"),
                    _t(lang, "For you", "আপনার জন্য", "आपके लिए"),
                    _t(lang, "Why", "কেন", "क्यों"),
                ],
                [
                    [
                        esc(num(g["compound"], lang)),
                        f"<span class='{_STATUS_CLASS[g['status']]}'>{say(g['status_label'])}</span>",
                        " ".join(say(r) for r in g["reasons"]),
                    ]
                    for g in sorted(guide, key=lambda g: (order[g["status"]], g["compound"]))
                ],
            )
        )

    steps = corr.get("activation_steps") or []
    if steps and suggestions:
        out.append(
            f"<h3>{esc(_t(lang, 'How to start using the new spelling', 'নতুন বানান কীভাবে শুরু করবেন', 'नई वर्तनी कैसे शुरू करें'))}</h3>"
            + "<div class='box'>"
            + "".join(f"<p>{esc(num(i, lang))}. {say(st)}</p>" for i, st in enumerate(steps, 1))
            + "</div>"
        )
    elif suggestions:
        guidance = _ok(corr.get("general_guidance"), lang)
        if guidance:
            out.append(f"<p class='small'>{esc(guidance)}</p>")
    return "".join(out)


def _comp_level(text: str | None, key: str | None = None) -> str:
    if key:
        return {"lucky": "friend", "unlucky": "enemy"}.get(key, "neutral")
    t = str(text)  # reports saved before the key existed
    if t.startswith("চমৎকার"):
        return "friend"
    if t.startswith("প্রতিকূল"):
        return "enemy"
    return "neutral"


_COMP_LABEL = {
    "friend": ("Lucky", "শুভ", "शुभ"),
    "neutral": ("Neutral", "নিরপেক্ষ", "तटस्थ"),
    "enemy": ("Unlucky", "প্রতিকূল", "प्रतिकूल"),
}


def _mobile(nd: dict[str, Any], lang: str) -> str:
    mo = nd.get("mobile_analysis")
    if not mo:
        return ""
    m, b = nd["mulank"]["number"], nd["bhagyank"]["number"]
    title, meaning, quality = _compound(int(mo["compound_number"]), lang)
    verdict_raw = str(mo.get("overall_verdict") or "")
    if mo.get("is_recommended"):
        verdict, cls = (
            _t(
                lang,
                "Highly auspicious and lucky number",
                "চমৎকার ও উচ্চ শুভদায়ক মোবাইল নম্বর",
                "अत्यंत शुभ और भाग्यशाली नंबर",
            ),
            "good",
        )
    elif mo.get("verdict_key") == "bad" or verdict_raw.startswith("অশুভ"):
        verdict, cls = (
            _t(
                lang,
                "Unfavourable number: harmful pairs found",
                "অশুভ ও প্রতিকূল নম্বর: নেতিবাচক জোড়া রয়েছে",
                "प्रतिकूल नंबर: नकारात्मक जोड़े मिले",
            ),
            "bad",
        )
    else:
        verdict, cls = (
            _t(
                lang,
                "Average number: some changes are advised",
                "মাঝারি নম্বর: কিছু পরিবর্তন প্রস্তাবিত",
                "औसत नंबर: कुछ बदलाव की सलाह",
            ),
            "mid",
        )
    lm, lb = (
        _comp_level(mo.get("mulank_compatibility"), mo.get("mulank_key")),
        _comp_level(mo.get("bhagyank_compatibility"), mo.get("bhagyank_key")),
    )
    out = [
        f"<h2>{esc(_t(lang, 'Mobile number numerology', 'মোবাইল নম্বর সংখ্যাতত্ত্ব', 'मोबाइल नंबर अंक ज्योतिष'))}</h2>",
        f"<p class='lead'>{esc(_t(lang, 'Your number is read three ways: its total, each pair of neighbouring digits (the first digit gives 60% of the effect, the second 40%), and the shapes its digits make in the grid.', 'নম্বরটি তিনভাবে পড়া হয়: মোট যোগফল, পাশাপাশি প্রতিটি অঙ্কজোড়া (প্রথম অঙ্ক ৬০%, দ্বিতীয় ৪০% প্রভাব), এবং গ্রিডে অঙ্কগুলির আকার।', 'नंबर तीन तरह से पढ़ा जाता है: कुल योग, पास-पास के हर अंक-जोड़े (पहला अंक 60%, दूसरा 40% प्रभाव), और ग्रिड में अंकों से बनी आकृतियाँ।'))}</p>",
        f"<div class='box'><p><b>{esc(num(mo['mobile_number'], lang))}</b> = {esc(num(mo['compound_number'], lang))} → {esc(num(mo['single_digit'], lang))} ({esc(_planet(mo['single_digit'], lang))})</p>"
        f"<p class='{cls}'>{esc(verdict)}</p>"
        f"<p><b>{esc(title)}</b> ({esc(pick(nt.QUALITY.get(quality), lang))})"
        + (f": {esc(meaning)}" if meaning else "")
        + "</p></div>",
        table(
            [_t(lang, "Check", "যাচাই", "जाँच"), _t(lang, "Result", "ফলাফল", "परिणाम")],
            [
                [
                    esc(
                        _t(
                            lang,
                            f"Total {mo['single_digit']} with Mulank {m}",
                            f"যোগফল {num(mo['single_digit'], lang)} ও মূলাঙ্ক {num(m, lang)}",
                            f"योग {mo['single_digit']} और मूलांक {m}",
                        )
                    ),
                    f"<span class='{_rel_class(lm)}'>{esc(pick(_COMP_LABEL[lm], lang))}</span>",
                ],
                [
                    esc(
                        _t(
                            lang,
                            f"Total {mo['single_digit']} with Bhagyank {b}",
                            f"যোগফল {num(mo['single_digit'], lang)} ও ভাগ্যাঙ্ক {num(b, lang)}",
                            f"योग {mo['single_digit']} और भाग्यांक {b}",
                        )
                    ),
                    f"<span class='{_rel_class(lb)}'>{esc(pick(_COMP_LABEL[lb], lang))}</span>",
                ],
            ],
        ),
    ]
    pairs = mo.get("conjunction_pairs") or []
    if pairs:
        prows = []
        for p in pairs:
            code, cat = p["pair"], p["category"]
            if cat == "Neutral":
                text = pick(nt.MOBILE_NEUTRAL_PAIR.get(code) or nt.MOBILE_NEUTRAL, lang).format(
                    a=num(p["first_digit"], lang), b=num(p["second_digit"], lang)
                )
            elif lang == "bn":
                text = p["manifestation"]
            else:
                en_hi = nt.MOBILE_PAIR.get(code)
                text = (en_hi[0] if lang == "en" else en_hi[1]) if en_hi else ""
            klass = {"Good": "good", "Malefic": "bad"}.get(cat, "mid")
            label = {
                "Good": _t(lang, "Good", "শুভ", "शुभ"),
                "Malefic": _t(lang, "Harmful", "অশুভ", "अशुभ"),
            }.get(cat, _t(lang, "Mixed", "মিশ্র", "मिश्रित"))
            prows.append(
                [
                    esc(num(code, lang)),
                    f"<span class='{klass}'>{esc(label)}</span>",
                    esc(text)
                    + (
                        f" <span class='small'>({esc(_t(lang, 'both digits are in your date of birth', 'দুটি অঙ্কই জন্মতারিখে আছে', 'दोनों अंक जन्म तिथि में हैं'))})</span>"
                        if p.get("dob_resonance")
                        else ""
                    ),
                ]
            )
        out.append(f"<h3>{esc(_t(lang, 'Digit pairs', 'অঙ্কজোড়া', 'अंक जोड़े'))}</h3>")
        out.append(
            table(
                [
                    _t(lang, "Pair", "জোড়া", "जोड़ा"),
                    _t(lang, "Type", "ধরন", "प्रकार"),
                    _t(lang, "Effect", "প্রভাব", "प्रभाव"),
                ],
                prows,
            )
        )

    digits = [int(ch) for ch in str(mo["mobile_number"])]
    counts = {d: digits.count(d) for d in range(10)}
    notes = []
    for d in range(10):
        c = counts[d]
        if c >= 3:
            notes.append(
                _t(
                    lang,
                    f"{d} appears {c} times: too much of its energy can bring restlessness.",
                    f"{num(d, lang)} সংখ্যাটি {num(c, lang)} বার আছে: অতিরিক্ত মাত্রায় অস্থিরতা আনতে পারে।",
                    f"{d} अंक {c} बार है: अधिकता से अस्थिरता आ सकती है।",
                )
                + (
                    _t(
                        lang,
                        " By the rules this repetition should be avoided.",
                        " নিয়ম অনুযায়ী এই পুনরাবৃত্তি পরিহারযোগ্য।",
                        " नियम अनुसार यह दोहराव टालना चाहिए।",
                    )
                    if d in (2, 4, 8, 9)
                    else ""
                )
            )
    if counts[0] >= 2:
        notes.append(
            _t(
                lang,
                f"Zero appears {counts[0]} times: several zeros weaken the luck of the number.",
                f"শূন্য {num(counts[0], lang)} বার আছে: একাধিক শূন্য নম্বরের সৌভাগ্য শক্তি কমায়।",
                f"शून्य {counts[0]} बार है: कई शून्य नंबर की भाग्य शक्ति घटाते हैं।",
            )
        )
    if notes:
        out.append(
            f"<h3>{esc(_t(lang, 'Repeated digits', 'পুনরাবৃত্ত অঙ্ক', 'दोहराए गए अंक'))}</h3>"
            + bullets(notes)
        )

    shapes = mo.get("l_shapes_formed") or []
    if shapes:
        srows = []
        for s in shapes:
            en_hi = nt.L_SHAPE.get(s["shape_code"])
            text = (
                s["meaning"]
                if lang == "bn"
                else ((en_hi[0] if lang == "en" else en_hi[1]) if en_hi else "")
            )
            srows.append([esc(num(s["shape_code"], lang)), esc(text)])
        out.append(
            f"<h3>{esc(_t(lang, 'Shapes in the number grid', 'নম্বর গ্রিডের আকার', 'नंबर ग्रिड की आकृतियाँ'))}</h3>"
        )
        out.append(
            table([_t(lang, "Shape", "আকার", "आकृति"), _t(lang, "Meaning", "অর্থ", "अर्थ")], srows)
        )

    jobs = []
    for line in mo.get("profession_affinity") or []:
        if line in nt.PROFESSION and lang != "bn":
            jobs.append(nt.PROFESSION[line][0 if lang == "en" else 1])
        elif _ok(line, lang):
            jobs.append(str(line))
    if jobs:
        out.append(
            f"<h3>{esc(_t(lang, 'Work this number supports', 'এই নম্বর যে পেশায় সহায়ক', 'यह नंबर किस काम में सहायक'))}</h3>"
            + bullets(jobs)
        )

    aspects = mo.get("fourth_aspects") or []
    if aspects:
        arows = [
            [
                esc(num(a.get("pair_code") or f"{a.get('from_digit', '')}-{a.get('to_digit', '')}", lang)),
                esc(_ok(a.get("meaning"), lang)),
            ]
            for a in aspects
            if _ok(a.get("meaning"), lang)
        ]
        if arows:
            out.append(
                f"<h3>{esc(_t(lang, '4th aspect pairs in mobile number', 'মোবাইল নম্বরের ৪র্থ দৃষ্টি (অ্যাসপেক্ট)', 'मोबाइल नंबर की चौथी दृष्टि (4th Aspect)'))}</h3>"
            )
            out.append(
                table([_t(lang, "Pair", "জোড়া", "जोड़ा"), _t(lang, "Effect", "প্রভাব", "प्रभाव")], arows)
            )

    last_six = _ok(mo.get("last_six_summary"), lang)
    last_two = _ok(mo.get("last_two_digits_alert"), lang)
    comp = mo.get("missing_dob_compensation") or {}
    comp_summary = _ok(comp.get("summary") if isinstance(comp, dict) else comp, lang)
    pins = mo.get("lucky_pins") or []
    c_dir = _ok(mo.get("charging_direction"), lang)
    extra_notes: list[str] = []
    if last_six:
        extra_notes.append(last_six)
    if last_two:
        extra_notes.append(last_two)
    if c_dir:
        extra_notes.append(
            _t(lang, "Charging direction: ", "ফোন চার্জের শুভ দিক: ", "फ़ोन चार्जिंग की शुभ दिशा: ") + c_dir
        )
    if isinstance(pins, list) and pins:
        pin_parts = []
        for p in pins:
            ps = p.get("pin_suggestion")
            plen = p.get("length")
            if ps:
                pin_parts.append(f"{num(plen, lang)}-digit ({num(ps, lang)})" if lang == "en" else f"{num(plen, lang)}-{_t(lang, 'digit', 'অঙ্ক', 'अंक')} ({num(ps, lang)})")
        if pin_parts:
            extra_notes.append(
                _t(lang, "Suggested Lucky PINs: ", "শুভ মোবাইল/ATM পিন: ", "शुभ मोबाइल/ATM पिन: ")
                + " · ".join(pin_parts)
            )
    if comp_summary:
        extra_notes.append(comp_summary)
    if extra_notes:
        out.append(
            f"<h3>{esc(_t(lang, 'Mobile Vastu, Last-6 & Lucky PINs', 'মোবাইল বাস্তু, শেষ ৬ অঙ্ক ও শুভ পিন', 'मोबाइल वास्तु, अंतिम 6 अंक व शुभ पिन'))}</h3>"
            + bullets(extra_notes)
        )
    switch_steps = [_ok(s, lang) for s in (mo.get("switching_protocol") or []) if _ok(s, lang)]
    if switch_steps:
        out.append(
            f"<h3>{esc(_t(lang, 'Protocol for switching to a new mobile number', 'নতুন মোবাইল নম্বরে পরিবর্তনের প্রোটোকল', 'नया मोबाइल नंबर अपनाने के नियम'))}</h3>"
            + bullets(switch_steps)
        )
    return "".join(out)


def _mobile_correction(data: dict[str, Any], lang: str) -> str:
    mc = data.get("mobile_correction")
    if not mc:
        return ""
    suggestions = mc.get("suggestions") or []
    issues = [_ok(i, lang) for i in (mc.get("issues_found") or []) if _ok(i, lang)]
    remedies = [_ok(r, lang) for r in (mc.get("non_change_remedies") or []) if _ok(r, lang)]
    out = [
        f"<h2>{esc(_t(lang, 'Mobile number correction & lucky replacements', 'মোবাইল নম্বর সংশোধন ও শুভ বিকল্প পরামর্শ', 'मोबाइल नंबर सुधार व शुभ विकल्प सुझाव'))}</h2>",
    ]
    needs = bool(mc.get("needs_correction"))
    score = mc.get("original_score")
    roots = ", ".join(num(r, lang) for r in (mc.get("recommended_roots") or []))
    compounds = ", ".join(num(c, lang) for c in (mc.get("recommended_compounds") or []))
    status_box = "warn" if needs else "ok"
    status_msg = (
        _t(
            lang,
            f"Current number scored {score}/99 — targeted digit correction is advised to eliminate harmful pairs and align with your lucky totals ({roots}).",
            f"বর্তমান নম্বরটির স্কোর {num(score, lang)}/৯৯ — অশুভ জোড়া বাদ দিয়ে শুভ মোট অঙ্ক ({roots})-এর সাথে মেলাতে নিচের সংশোধিত নম্বরগুলো অত্যন্ত কার্যকর।",
            f"वर्तमान नंबर का स्कोर {score}/99 है — अशुभ जोड़े हटाने और आपके शुभ कुल योग ({roots}) से मिलाने हेतु नीचे दिए गए सुधारे गए नंबर श्रेष्ठ हैं।",
        )
        if needs
        else _t(
            lang,
            f"Your current number already scores {score}/99. Below are top optimized backups if you ever add another SIM (ideal roots: {roots}).",
            f"আপনার বর্তমান নম্বরটির স্কোর {num(score, lang)}/৯৯ (শুভ)। অতিরিক্ত সিম বা বিজনেস লাইন নিতে চাইলে নিচের সেরা বিকল্পগুলো দেখতে পারেন (শুভ রুট: {roots})।",
            f"आपके वर्तमान नंबर का स्कोर {score}/99 (अच्छा) है। भविष्य में अतिरिक्त सिम लेने हेतु ये सर्वश्रेष्ठ शुभ विकल्प हैं (शुभ मूल: {roots})।",
        )
    )
    out.append(f"<div class='{status_box}'><p>{esc(status_msg)}</p>")
    if compounds:
        out.append(
            f"<p class='small'>{esc(_t(lang, 'Recommended Compound Totals:', 'প্রস্তাবিত শুভ কম্পাউন্ড টোটাল:', 'अनुशंसित शुभ कम्पाउंड योग:'))} <b>{esc(compounds)}</b></p>"
        )
    out.append("</div>")
    if issues:
        out.append(
            f"<h3>{esc(_t(lang, 'Issues detected in current mobile', 'বর্তমান নম্বরে চিহ্নিত সমস্যা', 'वर्तमान नंबर में मिली कमियाँ'))}</h3>"
            + bullets(issues)
        )
    if suggestions:
        srows = []
        for s in suggestions[:6]:
            scope_lbl = _t(lang, "Last 4 Changed", "শেষ ৪ ডিজিট পরিবর্তন", "अंतिम 4 अंक बदलाव") if s.get("change_scope") == "last_4" else _t(lang, "Last 6 Changed", "শেষ ৬ ডিজিট পরিবর্তন", "अंतिम 6 अंक बदलाव")
            prefix_k = esc(num(s.get("prefix_kept", ""), lang))
            suf_k = esc(num(s.get("new_suffix", ""), lang))
            pos_p = ", ".join(num(p, lang) for p in (s.get("positive_pairs_added") or [])[:4])
            srows.append(
                [
                    f"<b>{prefix_k}<span style='color:#b45309;text-decoration:underline;'>{suf_k}</span></b><br/><span class='small'>{esc(scope_lbl)}</span>",
                    esc(f"{num(s.get('new_total_sum'), lang)} / {num(s.get('new_single_digit'), lang)}"),
                    f"<span class='good'>{esc(num(s.get('compatibility_score'), lang))}/99</span><br/><span class='small'>{esc(s.get('grade', ''))}</span>",
                    esc(pos_p or "—"),
                    esc(s.get("why_lucky", "")),
                ]
            )
        out.append(
            table(
                [
                    _t(lang, "Corrected Mobile", "সংশোধিত নম্বর", "सुधारा गया नंबर"),
                    _t(lang, "Sum / Root", "যোগ / রুট", "योग / मूल"),
                    _t(lang, "Score", "স্কোর", "स्कोर"),
                    _t(lang, "Lucky Pairs", "শুভ জোড়া", "शुभ जोड़े"),
                    _t(lang, "Why Lucky", "কেন শুভ", "क्यों शुभ है"),
                ],
                srows,
            )
        )
    if remedies:
        out.append(
            f"<h3>{esc(_t(lang, 'Remedies if you keep your current number', 'নম্বর বদলানো না গেলে প্রতিকার', 'यदि नंबर बदलना संभव न हो तो उपाय'))}</h3>"
            + bullets(remedies)
        )
    return "".join(out)


def _calling_names(data: dict[str, Any], nd: dict[str, Any], lang: str) -> str:
    items = data.get("calling_names") or []
    count = int(data.get("calling_names_count") or 1)
    if not items and count <= 1:
        return ""
    m, b = nd["mulank"]["number"], nd["bhagyank"]["number"]
    out = [
        f"<h2>{esc(_t(lang, 'Calling names & nicknames', 'ডাকনাম ও ব্যবহৃত নাম বিশ্লেষণ', 'पुकारने के नाम (उपनाम) विश्लेषण'))}</h2>"
    ]
    if count >= 2:
        out.append(
            f"<div class='warn'><p>{esc(_t(lang, f'You use {count} distinct names across life or work. Numerology recommends aligning your signature and everyday calling name to one harmonious number so energy is not split.', f'আপনি দৈনন্দিন জীবনে {num(count, lang)}টি আলাদা নামে পরিচিত। শক্তি বিভাজিত না করে সাফল্য কেন্দ্রীভূত করতে একটি শুভ নামে স্বাক্ষর ও পরিচয় স্থির রাখা শ্রেয়।', f'आप जीवन में {count} अलग-अलग नामों से जाने जाते हैं। ऊर्जा को विभाजित होने से बचाने के लिए हस्ताक्षर व प्रचलित नाम को एक शुभ अंक पर स्थिर रखना श्रेष्ठ है।'))}</p></div>"
        )
    if items:
        rows = []
        for it in items:
            s = int(it["single_number"])
            comp = int(it["compound_number"])
            rel_m, rel_b = _relation(m, s), _relation(b, s)
            title, _, quality = _compound(comp, lang)
            rows.append(
                [
                    f"<b>{esc(it['name'])}</b>",
                    esc(f"{num(comp, lang)} / {num(s, lang)}"),
                    esc(_planet(s, lang)),
                    f"<span class='{_quality_class(quality)}'>{esc(pick(nt.QUALITY.get(quality), lang))}</span><br/><span class='small'>{esc(title)}</span>",
                    f"<span class='{_rel_class(rel_m)}'>{esc(pick(nt.RELATION[rel_m], lang))}</span> / <span class='{_rel_class(rel_b)}'>{esc(pick(nt.RELATION[rel_b], lang))}</span>",
                ]
            )
        out.append(
            table(
                [
                    _t(lang, "Calling Name", "ডাকনাম", "उपनाम"),
                    _t(lang, "Compound / Root", "যৌগিক / মূল", "संयुक्त / मूल"),
                    _t(lang, "Planet", "গ্রহ", "ग्रह"),
                    _t(lang, "Quality", "মান", "गुण"),
                    _t(lang, "Mulank / Bhagyank", "মূলাঙ্ক / ভাগ্যাঙ্ক", "मूलांक / भाग्यांक"),
                ],
                rows,
            )
        )
    return "".join(out)


def _mobile_compare(data: dict[str, Any], lang: str) -> str:
    mc = data.get("mobile_comparison")
    if not mc or not mc.get("items"):
        return ""
    best = str(mc.get("best_number") or "")
    prof = str(data.get("profession") or "").lower()
    prof_label = pick(nt.PROFESSION_LABEL.get(prof), lang) if prof in nt.PROFESSION_LABEL else ""
    out = [
        f"<h2>{esc(_t(lang, 'Mobile number comparison', 'একাধিক মোবাইল নম্বরের তুলনা', 'मोबाइल नंबर तुलना'))}</h2>",
        f"<p class='lead'>{esc(_t(lang, 'All your numbers scored against your Mulank, Bhagyank, neighbouring digit pairs and planetary balance.', 'আপনার মূলাঙ্ক, ভাগ্যাঙ্ক, অঙ্কজোড়া ও গ্রহের সামঞ্জস্য অনুযায়ী প্রতিটি নম্বরের তুলনামূলক স্কোর।', 'आपके मूलांक, भाग्यांक, अंक जोड़ों और ग्रह संतुलन के अनुसार सभी नंबरों का तुलनात्मक स्कोर।'))}"
        + (
            f" ({esc(_t(lang, 'Career focus', 'পেশাগত লক্ষ্য', 'करियर फोकस'))}: {esc(prof_label)})"
            if prof_label
            else ""
        )
        + "</p>",
        f"<div class='box'><p><b>{esc(_t(lang, 'Best choice for you', 'আপনার জন্য সেরা নম্বর', 'आपके लिए सर्वश्रेष्ठ नंबर'))}:</b> {esc(num(best, lang))}</p></div>",
    ]
    rows = []
    for it in mc["items"]:
        score = int(it["compatibility_score"])
        cls = "good" if score >= 75 else ("mid" if score >= 55 else "bad")
        pos = ", ".join(num(x, lang) for x in (it.get("positive_pairs") or [])[:5]) or "–"
        neg = ", ".join(num(x, lang) for x in (it.get("negative_pairs") or [])[:5]) or "–"
        rows.append(
            [
                f"<b>{esc(num(it['mobile_number'], lang))}</b>",
                esc(f"{num(it['compound_number'], lang)} / {num(it['single_digit'], lang)}"),
                f"<span class='{cls}'>{esc(num(score, lang))}/99</span>",
                esc(pos),
                esc(neg),
            ]
        )
    out.append(
        table(
            [
                _t(lang, "Number", "নম্বর", "नंबर"),
                _t(lang, "Total / Root", "যোগফল / মূল", "योग / मूल"),
                _t(lang, "Score", "স্কোর", "स्कोर"),
                _t(lang, "Good pairs", "শুভ জোড়া", "शुभ जोड़े"),
                _t(lang, "Caution pairs", "সতর্ক জোড়া", "सावधान जोड़े"),
            ],
            rows,
        )
    )
    return "".join(out)


def _business_and_assets(data: dict[str, Any], nd: dict[str, Any], lang: str) -> str:
    biz = data.get("business_analysis")
    veh = data.get("vehicle_audit")
    bnk = data.get("bank_audit")
    if not (biz or veh or bnk):
        return ""
    m, b = nd["mulank"]["number"], nd["bhagyank"]["number"]
    out = []
    if biz:
        ind_key = str(biz.get("industry") or "technology").lower()
        ind_meta = nt.BUSINESS_INDUSTRY.get(ind_key) or nt.BUSINESS_INDUSTRY["technology"]
        ind_name = pick(ind_meta[0], lang)
        ind_note = pick(ind_meta[1], lang)
        comp = int(biz["chaldean_compound"])
        single = int(biz["single_digit"])
        title, _, quality = _compound(comp, lang)
        ind_score = int(biz["industry_fit_score"])
        own_score = int(biz["owner_harmony_score"])
        rel_m, rel_b = _relation(m, single), _relation(b, single)
        fav_nums = ", ".join(num(x, lang) for x in (biz.get("favorable_business_numbers") or []))
        out.extend(
            [
                f"<h2>{esc(_t(lang, 'Business & brand name alignment', 'ব্যবসা ও ব্র্যান্ড নাম বিশ্লেষণ', 'व्यवसाय और ब्रांड नाम विश्लेषण'))}</h2>",
                f"<div class='box'><p><b>{esc(biz['brand_name'])}</b> ({esc(ind_name)}) = {esc(num(comp, lang))} → {esc(num(single, lang))} ({esc(_planet(single, lang))})</p>"
                f"<p><b>{esc(title)}</b> <span class='{_quality_class(quality)}'>({esc(pick(nt.QUALITY.get(quality), lang))})</span></p>"
                f"<p>{esc(ind_note)}</p></div>",
                table(
                    [_t(lang, "Check", "যাচাই", "जाँच"), _t(lang, "Score / Result", "স্কোর / ফল", "स्कोर / परिणाम")],
                    [
                        [
                            esc(_t(lang, "Industry suitability", "শিল্পের সাথে সামঞ্জস্য", "उद्योग अनुकूलता")),
                            f"<span class='{'good' if ind_score >= 80 else ('mid' if ind_score >= 60 else 'bad')}'>{esc(num(ind_score, lang))}/100</span>",
                        ],
                        [
                            esc(_t(lang, "Founder Mulank & Bhagyank harmony", "কর্ণধারের মূলাঙ্ক ও ভাগ্যাঙ্ক মিল", "संस्थापक मूलांक-भाग्यांक तालमेल")),
                            f"<span class='{'good' if own_score >= 80 else ('mid' if own_score >= 60 else 'bad')}'>{esc(num(own_score, lang))}/100</span>",
                        ],
                        [
                            esc(_t(lang, "With Mulank / Bhagyank", "মূলাঙ্ক / ভাগ্যাঙ্কের সম্পর্ক", "मूलांक / भाग्यांक से संबंध")),
                            f"<span class='{_rel_class(rel_m)}'>{esc(pick(nt.RELATION[rel_m], lang))}</span> / <span class='{_rel_class(rel_b)}'>{esc(pick(nt.RELATION[rel_b], lang))}</span>",
                        ],
                        [
                            esc(_t(lang, "Lucky numbers for this industry", "এই ব্যবসার শুভ সংখ্যা", "इस उद्योग के शुभ अंक")),
                            esc(fav_nums),
                        ],
                    ],
                ),
            ]
        )

    if veh or bnk:
        out.append(
            f"<h2>{esc(_t(lang, 'Vehicle & bank number audit', 'যানবাহন ও ব্যাংক নম্বর বিচার', 'वाहन और बैंक नंबर विश्लेषण'))}</h2>"
        )
    if veh:
        s = int(veh["single_digit"])
        comp = int(veh["compound_number"])
        tier = "caution" if (s in (4, 8) or comp in (16, 18, 28, 44, 48)) else ("safe" if s in (1, 3, 5, 6) else "moderate")
        t_head, t_rem = nt.VEHICLE_AUDIT_COPY[tier]
        cls = "bad" if tier == "caution" else ("good" if tier == "safe" else "mid")
        out.append(
            f"<div class='{'warn' if tier == 'caution' else 'box'}'>"
            f"<p><b>{esc(_t(lang, 'Vehicle plate', 'গাড়ির নম্বর', 'वाहन संख्या'))}: {esc(veh['input_string'])}</b> = {esc(num(comp, lang))} → {esc(num(s, lang))} ({esc(_planet(s, lang))})</p>"
            f"<p class='{cls}'>{esc(pick(t_head, lang))}</p>"
            f"<p>{esc(pick(t_rem, lang))}</p></div>"
        )
    if bnk:
        s = int(bnk["single_digit"])
        comp = int(bnk["compound_number"])
        tier = "wealth" if s in (5, 6, 1) else ("rahu" if s == 4 else ("saturn" if s == 8 else "moderate"))
        b_head, b_rem = nt.BANK_AUDIT_COPY[tier]
        cls = "bad" if tier in ("rahu", "saturn") else ("good" if tier == "wealth" else "mid")
        out.append(
            f"<div class='{'warn' if tier in ('rahu', 'saturn') else 'box'}'>"
            f"<p><b>{esc(_t(lang, 'Bank account', 'ব্যাংক অ্যাকাউন্ট', 'बैंक खाता'))}: {esc(bnk.get('masked_account') or bnk['input_string'])}</b> = {esc(num(comp, lang))} → {esc(num(s, lang))} ({esc(_planet(s, lang))})</p>"
            f"<p class='{cls}'>{esc(pick(b_head, lang))}</p>"
            f"<p>{esc(pick(b_rem, lang))}</p></div>"
        )
    return "".join(out)


def _remedies(nd: dict[str, Any], lang: str) -> str:
    mp = nd["mulank"]
    n = mp["number"]
    words = nt.MULANK[n]
    out = [
        f"<h2>{esc(_t(lang, 'Remedies for you', 'আপনার জন্য প্রতিকার', 'आपके लिए उपाय'))}</h2>",
        table(
            [_t(lang, "Remedy", "প্রতিকার", "उपाय"), _t(lang, "What to do", "কী করবেন", "क्या करें")],
            [
                [
                    esc(_t(lang, "Beej mantra", "বীজ মন্ত্র", "बीज मंत्र")),
                    f"<span class='deva'>{esc(mp['beej_mantra'])}</span>",
                ],
                [
                    esc(_t(lang, "Chanting", "জপ সংখ্যা", "जप संख्या")),
                    esc(
                        _t(
                            lang,
                            f"{mp['jap_count']} times in total",
                            f"মোট {num(mp['jap_count'], lang)} বার",
                            f"कुल {mp['jap_count']} बार",
                        )
                    ),
                ],
                [esc(_t(lang, "Charity (daan)", "দান", "दान")), esc(pick(words["daan"], lang))],
                [esc(_t(lang, "Gemstone", "রত্ন", "रत्न")), esc(pick(words["gemstone"], lang))],
                [
                    esc(_t(lang, "Wear these colours", "এই রং পরুন", "ये रंग पहनें")),
                    esc(_join(mp["colors"], nt.COLOR, lang)),
                ],
                [
                    esc(_t(lang, "Face this direction", "এই দিকে মুখ করুন", "इस दिशा में मुख करें")),
                    esc(pick(words["direction"], lang)),
                ],
            ],
        ),
        f"<p class='small'>{esc(_t(lang, 'Ask an astrologer before wearing a gemstone; a stone that suits your numbers may still clash with your birth chart.', 'রত্ন ধারণের আগে একজন জ্যোতিষীর পরামর্শ নিন; সংখ্যার সাথে মানানসই রত্নও জন্মকুণ্ডলীর সাথে না মিলতে পারে।', 'रत्न धारण करने से पहले ज्योतिषी से सलाह लें; अंकों के अनुकूल रत्न भी जन्म कुंडली से मेल न खाए, ऐसा हो सकता है।'))}</p>",
    ]
    mo = nd.get("mobile_analysis")
    if mo and mo.get("remedial_injections"):
        tips = []
        for line in mo["remedial_injections"]:
            if lang == "bn":
                tips.append(line)
            elif line in nt.MOBILE_TIP:
                tips.append(nt.MOBILE_TIP[line][0 if lang == "en" else 1])
        if tips:
            out.append(
                f"<h3>{esc(_t(lang, 'Helpful digit pairs for a mobile number', 'মোবাইল নম্বরে সহায়ক অঙ্কজোড়া', 'मोबाइल नंबर में सहायक अंक जोड़े'))}</h3>"
                + bullets(tips)
            )
    out.append(
        f"<div class='box small'>{esc(_t(lang, 'This report is for guidance and self-reflection. It is not medical, legal or financial advice; for health, money or legal decisions please speak to a qualified professional.', 'এই রিপোর্ট দিশা ও আত্মচিন্তার জন্য। এটি চিকিৎসা, আইনি বা আর্থিক পরামর্শ নয়; স্বাস্থ্য, অর্থ বা আইনি সিদ্ধান্তের জন্য যোগ্য পেশাদারের সাথে কথা বলুন।', 'यह रिपोर्ट मार्गदर्शन और आत्म-चिंतन के लिए है। यह चिकित्सा, कानूनी या वित्तीय सलाह नहीं है; स्वास्थ्य, धन या कानूनी निर्णयों के लिए योग्य विशेषज्ञ से बात करें।'))}</div>"
    )
    return "".join(out)


def _deva_css() -> str:
    return (
        "@font-face { font-family: 'NotoDeva'; src: url(NotoSansDevanagari-Regular.ttf); font-weight: 400; }\n"
        "@font-face { font-family: 'NotoDeva'; src: url(NotoSansDevanagari-Bold.ttf); font-weight: 700; }\n"
        ".deva { font-family: 'NotoDeva', sans-serif; }\n"
    )


def render_numerology_pdf_from_data(person: ReportPerson, lang: str, data: dict[str, Any]) -> bytes:
    from app.services.report_store.pdf_kit import FONT_DIR

    pdf = ReportPdf(lang)
    # The beej mantras are Sanskrit in Devanagari, so every language needs that font.
    if pdf.archive is None:
        pdf.archive = pymupdf.Archive(FONT_DIR)
    pdf.css = pdf.css + _deva_css()
    nd = data["numerology"]
    _cover(pdf, person, data)
    pdf.story(
        _core(nd, data, pdf.lang)
        + _mulank(nd, pdf.lang)
        + _bhagyank(nd, pdf.lang)
        + _year_and_kua(nd, data, pdf.lang)
        + _grid(nd, pdf.lang)
        + _dasha(nd, pdf.lang)
        + _name(nd, data.get("name_correction") or {}, pdf.lang)
        + _calling_names(data, nd, pdf.lang)
        + _mobile(nd, pdf.lang)
        + _mobile_correction(data, pdf.lang)
        + _mobile_compare(data, pdf.lang)
        + _business_and_assets(data, nd, pdf.lang)
        + _remedies(nd, pdf.lang)
    )
    footer = _t(
        lang,
        f"DivinLink Numerology | {person.name} | made by the DivinLink numerology engine",
        f"DivinLink নিউমেরোলজি | {person.name} | DivinLink নিউমেরোলজি ইঞ্জিনে তৈরি",
        f"DivinLink अंक ज्योतिष | {person.name} | DivinLink अंक ज्योतिष इंजन द्वारा निर्मित",
    )
    return pdf.finish(footer)


def generate_numerology_pdf(person: ReportPerson, mobile: str | None, lang: str) -> bytes:
    return render_numerology_pdf_from_data(
        person, lang, build_numerology_data(person, mobile, lang)
    )
