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
from datetime import UTC, datetime
from typing import Any

import pymupdf

from app.models.report_store import ReportPerson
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


def build_numerology_data(
    person: ReportPerson, mobile: str | None, lang: str, year: int | None = None
) -> dict[str, Any]:
    """Synchronous. The JSON snapshot for one order."""
    from app.services.astrology.numerology_engine import (
        calculate_full_numerology,
        correct_name_spelling,
    )

    year = year or datetime.now(UTC).year
    birth = f"{person.year:04d}-{person.month:02d}-{person.day:02d}"
    gender = person.gender if person.gender in ("male", "female") else "male"
    result = calculate_full_numerology(
        full_name=person.name,
        birth_date_str=birth,
        gender=gender,
        mobile_number=mobile,
        prediction_year=year,
    )
    data = result.model_dump(mode="json")
    correction = correct_name_spelling(
        person.name, result.mulank.number, result.bhagyank.number, None, lang
    ).model_dump(mode="json")
    return {
        "schema_version": SCHEMA_VERSION,
        "template": "numerology",
        "language": lang,
        "year": year,
        "mobile": mobile,
        "numerology": data,
        "name_correction": correction,
    }


# ------------------------------------------------------------------ cover


def _grid_html(cells: list[dict[str, Any]], lang: str) -> str:
    rows = []
    for r in range(3):
        tds = []
        for cell in cells[r * 3 : r * 3 + 3]:
            filled = cell["count"] > 0
            digits = num(cell["repeated"], lang) if filled else "–"
            bg = "#fff7ed" if filled else "#f8fafc"
            tds.append(
                f"<td style='text-align:center;background-color:{bg};padding:6pt 2pt;width:33%;'>"
                f"<div style='font-size:15pt;font-weight:700;color:{'#7c2d12' if filled else '#cbd5e1'};'>{esc(digits)}</div>"
                f"<div class='small'>{esc(num(cell['digit'], lang))} | {esc(cell.get('planet_' + lang) or cell.get('planet_en'))}</div></td>"
            )
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return "<table>" + "".join(rows) + "</table>"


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
        f"<div style='font-size:15pt;font-weight:700;color:#451a03;'>{esc(person.name)}</div>",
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
    cells = "".join(
        f"<td style='text-align:center;'><div class='score'>{esc(num(v, lang))}</div><div class='small'>{esc(label)}</div></td>"
        for label, v in tiles
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 70),
        f"<table><tr>{cells}</tr></table>",
    )
    y += 82

    vedic = nd.get("vedic_numerology") or {}
    if vedic.get("grid_cells"):
        gw = 300
        x0 = (A4.width - gw) / 2
        pdf.html_box(
            batch,
            pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 18),
            f"<p style='text-align:center;'><b>{esc(_t(lang, 'Your Vedic (Lo Shu) grid', 'আপনার বৈদিক (লো শু) গ্রিড', 'आपका वैदिक (लो शु) ग्रिड'))}</b> "
            f"<span class='small'>3-1-9 / 6-7-5 / 2-8-4</span></p>",
        )
        y += 22
        shape = page.new_shape()
        shape.draw_rect(pymupdf.Rect(x0 - 4, y - 4, x0 + gw + 4, y + 126))
        shape.finish(color=STROKE, fill=CREAM, width=1.0)
        shape.commit()
        pdf.html_box(
            batch, pymupdf.Rect(x0, y, x0 + gw, y + 122), _grid_html(vedic["grid_cells"], lang)
        )
        y += 140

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
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, A4.height - 110, A4.width - MARGIN, A4.height - 50),
        f"<p class='small'>{esc(note)}</p>",
    )
    shape = page.new_shape()
    shape.draw_line(
        pymupdf.Point(MARGIN, A4.height - 116), pymupdf.Point(A4.width - MARGIN, A4.height - 116)
    )
    shape.finish(color=BRAND_DARK, width=0.6)
    shape.commit()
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
        (_t(lang, "Gemstone", "রত্ন", "रत्न"), pick(words["gemstone"], lang)),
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
        f"<p class='lead'>{esc(_t(lang, f'Birth day + birth month + {y}, reduced to one digit, gives personal year number {n}.', f'জন্মদিন + জন্মমাস + {num(y, lang)} যোগ করে এক অঙ্কে আনলে ব্যক্তিগত বর্ষ সংখ্যা {num(n, lang)}।', f'जन्म दिन + जन्म माह + {y} को एक अंक में लाने पर व्यक्तिगत वर्ष अंक {n} मिलता है।'))}</p>"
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
                    esc(yg.get(f"desc_{lang}") or yg.get("desc_en")),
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
            row = [esc(s.get("cluster")), f"<span class='{kind}'>{esc(label)}</span>"]
            if lang == "en":  # the engine has these meanings in English only
                row.append(esc(s.get("meaning") or s.get("effect") or ""))
            srows.append(row)
        heads = [_t(lang, "Sound", "ধ্বনি", "ध्वनि"), _t(lang, "Type", "ধরন", "प्रकार")] + (
            ["Effect"] if lang == "en" else []
        )
        out.append(
            f"<h3>{esc(_t(lang, 'Sound clusters in your name', 'নামের ধ্বনিগুচ্ছ', 'नाम के ध्वनि समूह'))}</h3>"
        )
        out.append(table(heads, srows))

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

    suggestions = corr.get("suggestions") or []
    if suggestions:
        out.append(
            f"<h3>{esc(_t(lang, 'Spelling options that suit your numbers', 'আপনার সংখ্যার সাথে মানানসই বানান', 'आपके अंकों के अनुकूल वर्तनी'))}</h3>"
        )
        crows = []
        for sg in suggestions:
            c_title, c_meaning, c_quality = _compound(int(sg["new_compound"]), lang)
            crows.append(
                [
                    f"<b>{esc(sg['suggested_spelling'])}</b>",
                    esc(f"{num(sg['new_compound'], lang)} / {num(sg['new_single_digit'], lang)}"),
                    f"<span class='{_quality_class(c_quality)}'>{esc(pick(nt.QUALITY.get(c_quality), lang))}</span>",
                    esc(c_title)
                    + (f"<br/><span class='small'>{esc(c_meaning)}</span>" if c_meaning else ""),
                    esc(_ok(sg.get("sound_harmony"), lang)),
                ]
            )
        out.append(
            table(
                [
                    _t(lang, "Spelling", "বানান", "वर्तनी"),
                    _t(lang, "Number", "সংখ্যা", "अंक"),
                    _t(lang, "Quality", "মান", "गुण"),
                    _t(lang, "Compound meaning", "যৌগিক অর্থ", "संयुक्त अंक का अर्थ"),
                    _t(lang, "Sound", "ধ্বনি", "ध्वनि"),
                ],
                crows,
            )
        )
        guidance = _ok(corr.get("general_guidance"), lang)
        if guidance:
            out.append(f"<p class='small'>{esc(guidance)}</p>")
    return "".join(out)


def _comp_level(text: str) -> str:
    t = str(text)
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
    elif verdict_raw.startswith("অশুভ"):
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
        _comp_level(mo.get("mulank_compatibility")),
        _comp_level(mo.get("bhagyank_compatibility")),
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
                text = pick(nt.MOBILE_NEUTRAL, lang).format(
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
        if lang == "bn":
            jobs.append(line)
        elif line in nt.PROFESSION:
            jobs.append(nt.PROFESSION[line][0 if lang == "en" else 1])
    if jobs:
        out.append(
            f"<h3>{esc(_t(lang, 'Work this number supports', 'এই নম্বর যে পেশায় সহায়ক', 'यह नंबर किस काम में सहायक'))}</h3>"
            + bullets(jobs)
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
        + _mobile(nd, pdf.lang)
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
