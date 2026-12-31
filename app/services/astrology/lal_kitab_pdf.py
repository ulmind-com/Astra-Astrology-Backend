"""Multilingual (English, Bengali, Hindi) Lal Kitab & Varshphal PDF report generator.

Uses PyMuPDF (`pymupdf`) with embedded NotoSansBengali / NotoSansDevanagari fonts
so Indic text shapes cleanly via HarfBuzz. Renders North Indian diamond charts with
native vector lines, tables via `pymupdf.Story`, and all 12 monthly charts on a
dedicated 3x4 vector grid page while staying strictly low-memory for 512 MB servers.
"""

from __future__ import annotations

import gc
import html
import io
import os
from typing import Any

import pymupdf

from app.schemas.astrology import LalKitabRequest
from app.services.astrology import lal_kitab_engine as L
from app.services.astrology.kundli_royal_theme import (
    CREAM_FILL_RGB,
    GOLD_DARK_RGB,
    GOLD_MED_RGB,
    MAROON_RGB,
    _draw_ornate_box_mupdf,
    _get_soft_om_watermark_bytes,
    apply_royal_page_bg,
    draw_royal_cover_brand_card,
    draw_royal_cover_header,
    stamp_royal_inner_header_footer,
)
from app.services.astrology.planet_marks import mark_html, pdf_archive, stamp_credit

FONT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/fonts")
)

_PLANET_SHORT: dict[str, dict[str, str]] = {
    "sun": {"en": "Su", "bn": "সূ", "hi": "सू"},
    "moon": {"en": "Mo", "bn": "চ", "hi": "चं"},
    "mars": {"en": "Ma", "bn": "ম", "hi": "मं"},
    "mercury": {"en": "Me", "bn": "বু", "hi": "बु"},
    "jupiter": {"en": "Ju", "bn": "বৃ", "hi": "गु"},
    "venus": {"en": "Ve", "bn": "শু", "hi": "शु"},
    "saturn": {"en": "Sa", "bn": "শ", "hi": "श"},
    "rahu": {"en": "Ra", "bn": "রা", "hi": "रा"},
    "ketu": {"en": "Ke", "bn": "কে", "hi": "के"},
}

# Relative label anchors (x_frac, y_frac) for houses 1..12 inside a North Indian diamond
_HOUSE_CENTERS: dict[int, tuple[float, float]] = {
    1: (0.50, 0.25),
    2: (0.25, 0.11),
    3: (0.11, 0.25),
    4: (0.25, 0.50),
    5: (0.11, 0.75),
    6: (0.25, 0.89),
    7: (0.50, 0.75),
    8: (0.75, 0.89),
    9: (0.89, 0.75),
    10: (0.75, 0.50),
    11: (0.89, 0.25),
    12: (0.75, 0.11),
}

_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "brand": "DIVINLINK ASTROLOGY",
        "title": "Lal Kitab Kundli & Varshphal Report",
        "subtitle": "1952 Lal Kitab (Pt. Beni Madhav Goswami) & Astra Remedy Canon",
        "name": "Seeker",
        "birth": "Birth Details",
        "place": "Birth Place",
        "lagna": "Ascendant (Lagna)",
        "ayanamsa": "Ayanamsa",
        "bday_planet": "Birthday Planet",
        "cycle35": "35-Year Cycle",
        "lagna_warn": "Ascendant Stability Notice",
        "lagna_warn_body": "Your Ascendant shifts sign {mins:.1f} min {dir_word} your birth time (to {alt_sign}). If exact birth minute is uncertain, compare the alternate chart below.",
        "before": "before",
        "after": "after",
        "natal_chart": "Natal Chart (Teva)",
        "alt_chart": "Alternate Chart",
        "annual_chart": "Varshphal Year {year}",
        "top_remedies": "Priority Top 3 Remedies (Natal)",
        "top_remedies_ann": "Priority Top 3 Remedies (Varshphal Year {year})",
        "rank": "Rank",
        "planet": "Planet",
        "house": "House",
        "score": "Score",
        "reasons": "Why Priority",
        "remedy": "Remedy & Duration",
        "planet_table": "Natal Planetary Analysis & Remedies",
        "ann_table": "Varshphal Year {year} Planetary Positions",
        "pakka": "Pakka",
        "dignity": "Dignity",
        "attrs": "Attributes",
        "details": "Nature, Precautions & Remedies",
        "dormant": "Sleeping",
        "debts": "Karmic Debts (Rin)",
        "no_debts": "No karmic debt (Rin) combinations are triggered in the birth chart.",
        "artificial": "Artificial Planets (Masnui Grah)",
        "acts_as": "Acts As",
        "pair": "Pair",
        "note": "Note",
        "varshphal_summary": "Varshphal Overview — Year {year} ({starts} to {ends})",
        "deceit": "Deceit planets (H10 natal & annual)",
        "doubtful": "Doubtful planets (H10 annual)",
        "luck": "Luck planets (H2)",
        "monthly_page": "12 Monthly Charts (Masik Phal) — Year {year}",
        "month_lbl": "Month {m} ({starts} – {ends}) · Sun H{sun}",
        "today_lbl": "Today's Daily Chart ({date}, Day {day})",
        "attr_ref": "Nine Planets Attribute Reference (p.68, p.174, p.178)",
        "colour": "Colour",
        "kind": "Kind",
        "time": "Time",
        "acts_on": "Acts On",
        "sources": "Sources & Conventions",
        "none": "None",
        "dormant_badge": "Dormant",
    },
    "bn": {
        "brand": "DIVINLINK ASTROLOGY",
        "title": "লাল কিতাব কুণ্ডলী ও বর্ষফল রিপোর্ট",
        "subtitle": "১৯৫২ লাল কিতাব (গোস্বামী অনুবাদ) এবং শাস্ত্রীয় প্রতিকার",
        "name": "জাতক/জাতিকা",
        "birth": "জন্ম বিবরণ",
        "place": "জন্মস্থান",
        "lagna": "লগ্ন রাশি",
        "ayanamsa": "অয়নাংশ",
        "bday_planet": "জন্মবার গ্রহ",
        "cycle35": "৩৫-বর্ষীয় চক্র",
        "lagna_warn": "লগ্ন পরিবর্তন সতর্কতা",
        "lagna_warn_body": "আপনার জন্ম সময়ের {mins:.1f} মিনিট {dir_word} লগ্ন বদলে {alt_sign} হয়। জন্ম সময় নিখুঁত না হলে বিকল্প ছকটি দেখুন।",
        "before": "আগে",
        "after": "পরে",
        "natal_chart": "জন্ম কুণ্ডলী (লগ্ন ছক)",
        "alt_chart": "বিকল্প লগ্ন ছক",
        "annual_chart": "বর্ষফল — {year} তম বর্ষ",
        "top_remedies": "অগ্রাধিকারমূলক শীর্ষ ৩ প্রতিকার (জন্ম ছক)",
        "top_remedies_ann": "শীর্ষ ৩ প্রতিকার (বর্ষফল {year} তম বর্ষ)",
        "rank": "ক্রম",
        "planet": "গ্রহ",
        "house": "ঘর",
        "score": "স্কোর",
        "reasons": "কারণ",
        "remedy": "প্রতিকার ও নিয়ম",
        "planet_table": "জন্ম ছকের ৯টি গ্রহের বিস্তারিত বিশ্লেষণ ও প্রতিকার",
        "ann_table": "বর্ষফল ({year} তম বর্ষ) গ্রহ অবস্থান",
        "pakka": "পাকা",
        "dignity": "অবস্থান",
        "attrs": "বৈশিষ্ট্য",
        "details": "স্বভাব, সতর্কতা ও প্রতিকার",
        "dormant": "সুপ্ত",
        "debts": "কর্মফল ঋণ (পিতৃ/মাতৃ আদি ঋণ)",
        "no_debts": "জন্ম কুণ্ডলীতে কোনো কর্মফল ঋণ সক্রিয় নেই।",
        "artificial": "কৃত্রিম গ্রহ যোগ (মসনুঈ গ্রহ)",
        "acts_as": "প্রভাব",
        "pair": "যুতি",
        "note": "বিবরণ",
        "varshphal_summary": "বর্ষফল সারসংক্ষেপ — {year} তম বর্ষ ({starts} থেকে {ends})",
        "deceit": "প্রতারণার গ্রহ (১০ম ঘর জন্ম+বর্ষ)",
        "doubtful": "সন্দেহজনক গ্রহ (১০ম বর্ষ ঘর)",
        "luck": "ভাগ্য গ্রহ (২য় ঘর)",
        "monthly_page": "১২টি মাসিক কুণ্ডলী (মাসিক ফল) — {year} তম বর্ষ",
        "month_lbl": "মাস {m} ({starts} – {ends}) · সূর্য {sun}",
        "today_lbl": "আজকের দৈনিক কুণ্ডলী ({date}, দিন {day})",
        "attr_ref": "নবগ্রহ রঙ, স্বভাব ও সময় সারণি (পৃ. ৬৮, ১৭৪, ১৭৮)",
        "colour": "রঙ",
        "kind": "স্বভাব",
        "time": "সময়",
        "acts_on": "প্রভাব ক্ষেত্র",
        "sources": "সূত্র ও গণনা পদ্ধতি",
        "none": "নেই",
        "dormant_badge": "সুপ্ত",
    },
    "hi": {
        "brand": "DIVINLINK ASTROLOGY",
        "title": "लाल किताब कुंडली और वर्षफल रिपोर्ट",
        "subtitle": "1952 लाल किताब (गोस्वामी अनुवाद) एवं उपाय संग्रह",
        "name": "जातक",
        "birth": "जन्म विवरण",
        "place": "जन्म स्थान",
        "lagna": "जन्म लग्न",
        "ayanamsa": "अयनांश",
        "bday_planet": "जन्मवार ग्रह",
        "cycle35": "35-वर्षीय चक्र",
        "lagna_warn": "लग्न परिवर्तन चेतावनी",
        "lagna_warn_body": "आपके जन्म समय से {mins:.1f} मिनट {dir_word} लग्न बदलकर {alt_sign} हो जाता है। यदि समय पूर्णतः सटीक न हो तो वैकल्पिक कुंडली देखें।",
        "before": "पहले",
        "after": "बाद",
        "natal_chart": "जन्म कुंडली (टेवा)",
        "alt_chart": "वैकल्पिक लग्न कुंडली",
        "annual_chart": "वर्षफल — वर्ष {year}",
        "top_remedies": "प्रमुख शीर्ष 3 उपाय (जन्म कुंडली)",
        "top_remedies_ann": "शीर्ष 3 उपाय (वर्षफल वर्ष {year})",
        "rank": "क्रम",
        "planet": "ग्रह",
        "house": "भाव",
        "score": "अंक",
        "reasons": "मुख्य कारण",
        "remedy": "उपाय और अवधि",
        "planet_table": "जन्म कुंडली ग्रह विश्लेषण और उपाय",
        "ann_table": "वर्षफल (वर्ष {year}) ग्रह स्थिति",
        "pakka": "पक्का",
        "dignity": "स्थिति",
        "attrs": "गुणधर्म",
        "details": "स्वभाव, सावधानियाँ व उपाय",
        "dormant": "सुप्त",
        "debts": "कर्म ऋण (पित्र आदि ऋण)",
        "no_debts": "जन्म कुंडली में कोई ऋण योग सक्रिय नहीं है।",
        "artificial": "कृत्रिम ग्रह (मसनूई ग्रह)",
        "acts_as": "प्रभाव",
        "pair": "युति",
        "note": "विवरण",
        "varshphal_summary": "वर्षफल सारांश — वर्ष {year} ({starts} से {ends})",
        "deceit": "धोखे के ग्रह (भाव 10 जन्म+वर्ष)",
        "doubtful": "संदिग्ध ग्रह (भाव 10 वर्षफल)",
        "luck": "भाग्य ग्रह (भाव 2)",
        "monthly_page": "12 मासिक कुंडलियां (मासिक फल) — वर्ष {year}",
        "month_lbl": "माह {m} ({starts} – {ends}) · सूर्य {sun}",
        "today_lbl": "आज की दैनिक कुंडली ({date}, दिन {day})",
        "attr_ref": "नवग्रह रंग, प्रकृति व समय तालिका (पृ. 68, 174, 178)",
        "colour": "रंग",
        "kind": "प्रकृति",
        "time": "प्रभाव समय",
        "acts_on": "कार्य क्षेत्र",
        "sources": "स्रोत और गणना नियम",
        "none": "कोई नहीं",
        "dormant_badge": "सुप्त",
    },
}


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True).replace("\u00b7", "|")


def _story_css(lang: str) -> str:
    if lang == "bn":
        font_rule = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Regular.ttf); font-weight: 400; }\n"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Bold.ttf); font-weight: 700; }\n"
            "body { font-family: 'NotoInd', sans-serif; font-size: 8.6pt; line-height: 1.42; color: #2A1510; margin: 0; }\n"
        )
    elif lang == "hi":
        font_rule = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Regular.ttf); font-weight: 400; }\n"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Bold.ttf); font-weight: 700; }\n"
            "body { font-family: 'NotoInd', sans-serif; font-size: 8.6pt; line-height: 1.42; color: #2A1510; margin: 0; }\n"
        )
    else:
        font_rule = "body { font-family: Helvetica, sans-serif; font-size: 8.8pt; line-height: 1.42; color: #2A1510; margin: 0; }\n"
    return (
        font_rule
        + """
h2 { font-size: 11.2pt; font-weight: 700; color: #6E1515; margin: 11pt 0 5pt 0; border-bottom: 1.4pt solid #B6862C; padding-bottom: 2.5pt; }
h3 { font-size: 9.6pt; font-weight: 700; color: #4E1212; margin: 8pt 0 4pt 0; }
p { margin: 0 0 5pt 0; }
.box { background-color: #FBF2DC; border: 0.9pt solid #C4963B; border-left: 3.2pt solid #6E1515; padding: 6pt 8pt; margin-bottom: 8pt; }
.warn { background-color: #FDF0EE; border: 0.9pt solid #C62828; border-left: 3.2pt solid #8B0000; padding: 6pt 8pt; margin-bottom: 8pt; }
table { width: 100%; border-collapse: collapse; margin-bottom: 8pt; font-size: 7.9pt; }
th { background-color: #6E1515; color: #ffffff; font-weight: 700; padding: 4.5pt 5.5pt; text-align: left; border: 0.5pt solid #561010; }
th.gold { background-color: #8B5A00; color: #ffffff; border: 0.5pt solid #704800; }
td { border: 0.5pt solid #E5D2AA; padding: 4pt 5.5pt; vertical-align: top; }
tr:nth-child(even) td { background-color: #FAF4E6; }
.muted { color: #5C3A16; font-size: 7.5pt; }
ul { margin: 2pt 0 2pt 12pt; padding: 0; }
li { margin-bottom: 1.5pt; }
"""
    )


def _label_css(lang: str, font_pt: float) -> str:
    if lang == "bn":
        ff = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Regular.ttf); font-weight: 400; }"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Bold.ttf); font-weight: 700; }"
            f"body {{ font-family: 'NotoInd', sans-serif; font-size: {font_pt}pt; color: #2A1510; margin: 0; text-align: center; }}"
        )
    elif lang == "hi":
        ff = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Regular.ttf); font-weight: 400; }"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Bold.ttf); font-weight: 700; }"
            f"body {{ font-family: 'NotoInd', sans-serif; font-size: {font_pt}pt; color: #2A1510; margin: 0; text-align: center; }}"
        )
    else:
        ff = f"body {{ font-family: Helvetica, sans-serif; font-size: {font_pt}pt; color: #2A1510; margin: 0; text-align: center; }}"
    return ff


class _PageHtmlBatch:
    """Batch small HTML snippets onto one overlay PDF pass so TTF fonts embed once per page."""

    def __init__(self, page: pymupdf.Page, archive: pymupdf.Archive | None) -> None:
        self._page = page
        self._archive = archive
        self._items: list[tuple[pymupdf.Rect, str, str]] = []

    def add(self, rect: pymupdf.Rect, snippet: str, css: str) -> None:
        self._items.append((pymupdf.Rect(rect), snippet, css))

    def flush(self) -> None:
        if not self._items:
            return
        buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(buf)
        dev = writer.begin_page(self._page.rect)
        for rect, snippet, css in self._items:
            kwargs: dict[str, Any] = {"user_css": css}
            if self._archive is not None:
                kwargs["archive"] = self._archive
            story = pymupdf.Story(html=snippet, **kwargs)
            fit = story.fit_scale(
                pymupdf.Rect(0, 0, rect.width, rect.height),
                scale_min=0.4,
                scale_max=1.0,
                flags=pymupdf.mupdf.FZ_PLACE_STORY_FLAG_NO_OVERFLOW,
            )
            if fit.rect is not None:
                story.reset()
                story.place(fit.rect)
                scale = 1.0 / fit.parameter if fit.parameter else 1.0
                story.draw(device=dev, matrix=pymupdf.Matrix(scale, 0, 0, scale, rect.x0, rect.y0))
        writer.end_page()
        writer.close()
        self._items.clear()
        with pymupdf.open("pdf", buf.getvalue()) as tmp:
            self._page.show_pdf_page(self._page.rect, tmp, 0)


def _draw_diamond_chart(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    houses: dict[str, int],
    lang: str,
    title: str,
    batch: _PageHtmlBatch,
    *,
    compact: bool = False,
) -> None:
    """Draw a vector North Indian Lal Kitab diamond chart + queue house planet labels."""
    lbl_css = _label_css(lang, 7.6 if compact else 9.0)
    title_css = _label_css(lang, 7.3 if compact else 9.2)

    title_rect = pymupdf.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + (15 if compact else 18))
    batch.add(title_rect, f"<b style='color:#6E1515;'>{_esc(title)}</b>", title_css)

    top = title_rect.y1 + 2
    size = min(rect.width, rect.y1 - top)
    cx = (rect.x0 + rect.x1) / 2.0
    x0, y0 = cx - size / 2.0, top
    x1, y1 = x0 + size, y0 + size
    xm, ym = (x0 + x1) / 2.0, (y0 + y1) / 2.0

    stroke = GOLD_DARK_RGB
    inner_stroke = GOLD_MED_RGB
    fill = CREAM_FILL_RGB
    shape = page.new_shape()
    shape.draw_rect(pymupdf.Rect(x0, y0, x1, y1))
    shape.finish(color=stroke, fill=fill, width=1.1 if compact else 1.4)
    if not compact:
        shape.draw_rect(pymupdf.Rect(x0 + 2.5, y0 + 2.5, x1 - 2.5, y1 - 2.5))
        shape.finish(color=inner_stroke, fill=None, width=0.55)
    for p1, p2 in (
        ((x0, y0), (x1, y1)),
        ((x1, y0), (x0, y1)),
        ((xm, y0), (x0, ym)),
        ((x0, ym), (xm, y1)),
        ((xm, y1), (x1, ym)),
        ((x1, ym), (xm, y0)),
    ):
        shape.draw_line(pymupdf.Point(*p1), pymupdf.Point(*p2))
        shape.finish(color=inner_stroke if compact else stroke, width=0.65 if compact else 0.9)
    shape.commit()

    if not compact:
        wm_bytes = _get_soft_om_watermark_bytes()
        if wm_bytes:
            wm_s = size * 0.36
            page.insert_image(
                pymupdf.Rect(xm - wm_s / 2.0, ym - wm_s / 2.0, xm + wm_s / 2.0, ym + wm_s / 2.0),
                stream=wm_bytes,
            )

    by_house: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    for planet, h in houses.items():
        short = _PLANET_SHORT.get(planet, {}).get(lang, planet[:2].title())
        by_house[h].append(short)

    bw = size * (0.28 if compact else 0.25)
    bh = size * (0.19 if compact else 0.17)
    for h, (fx, fy) in _HOUSE_CENTERS.items():
        hx = x0 + fx * size
        hy = y0 + fy * size
        planets_txt = " ".join(by_house[h])
        h_html = (
            f"<div style='color:#8B5A00;font-weight:700;font-size:{5.6 if compact else 6.8}pt;'>{h}</div>"
            f"<div style='color:#2A1510;font-weight:700;'>{_esc(planets_txt)}</div>"
        )
        batch.add(
            pymupdf.Rect(hx - bw / 2.0, hy - bh / 2.0, hx + bw / 2.0, hy + bh / 2.0),
            h_html,
            lbl_css,
        )


def _build_story_html(report: dict[str, Any], payload: LalKitabRequest, lang: str) -> str:
    t = _LABELS[lang]
    natal = report["natal"]
    varsh = report.get("varshphal")
    parts: list[str] = ["<html><body>"]

    # Lagna stability notice if active
    stab = report.get("lagna_stability") or {}
    if stab.get("warning") and stab.get("alternate"):
        alt = stab["alternate"]
        dir_word = t["before"] if alt["side"] == "previous" else t["after"]
        msg = t["lagna_warn_body"].format(
            mins=float(alt["minutes"] or 0.0), dir_word=dir_word, alt_sign=alt["ascendant_sign"]
        )
        parts.append(f"<div class='warn'><b>{_esc(t['lagna_warn'])}:</b> {_esc(msg)}</div>")

    # Top 3 Remedies (Natal)
    top_nat = natal.get("top_remedies") or []
    parts.append(f"<h2>{_esc(t['top_remedies'])}</h2>")
    parts.append(
        f"<table><tr><th style='width:6%'>{_esc(t['rank'])}</th>"
        f"<th style='width:14%'>{_esc(t['planet'])}</th>"
        f"<th style='width:28%'>{_esc(t['reasons'])}</th>"
        f"<th style='width:52%'>{_esc(t['remedy'])}</th></tr>"
    )
    for item in top_nat:
        reasons_li = "".join(f"<li>{_esc(r)}</li>" for r in item.get("reasons", []))
        parts.append(
            f"<tr><td><b>#{item['rank']}</b></td>"
            f"<td><b>{_esc(item['name'])}</b><br><span class='muted'>H{item['house']} ({_esc(t['score'])}: {item['score']})</span></td>"
            f"<td><ul>{reasons_li}</ul></td>"
            f"<td><p>{_esc(item['remedy'])}</p><p class='muted'>{_esc(item['duration_note'])}</p></td></tr>"
        )
    parts.append("</table>")

    # Debts (Rin)
    debts = natal.get("debts") or []
    parts.append(f"<h2>{_esc(t['debts'])}</h2>")
    if not debts:
        parts.append(f"<p>{_esc(t['no_debts'])}</p>")
    else:
        for d in debts:
            trig = ", ".join(f"{tr['name']} (H{tr['house']})" for tr in d.get("triggered_by", []))
            parts.append(
                f"<div class='box'><b>{_esc(d['name'])}</b> ({_esc(d['root_planet_name'])}) · "
                f"<span class='muted'>{_esc(trig)} [{_esc(d['source'])}]</span>"
                f"<p style='margin-top:3pt'>{_esc(d['remedy'])}</p></div>"
            )
    parts.append(f"<p class='muted'>{_esc(report.get('debt_remedy_rules', ''))}</p>")

    # Natal Planet Table with Remedies + Attributes
    parts.append(f"<h2>{_esc(t['planet_table'])}</h2>")
    parts.append(
        f"<table><tr><th style='width:13%'>{_esc(t['planet'])}</th>"
        f"<th style='width:15%'>{_esc(t['dignity'])}</th>"
        f"<th style='width:18%'>{_esc(t['attrs'])}</th>"
        f"<th style='width:54%'>{_esc(t['details'])}</th></tr>"
    )
    for row in natal.get("planets", []):
        attrs = row.get("attributes") or {}
        dig = row.get("dignity_name") or "—"
        dorm = f" · <b>{_esc(t['dormant_badge'])}</b>" if row.get("dormant") else ""
        acts = f"<br>{_esc(attrs['acts_on'])}" if attrs.get("acts_on") else ""
        rems = "".join(f"<li>{_esc(x)}</li>" for x in (row.get("remedies") or []))
        precs = "".join(f"<li>{_esc(x)}</li>" for x in (row.get("precautions") or []))
        parts.append(
            f"<tr><td><b>{_esc(row['name'])}</b><br>H{row['house']} ({_esc(t['pakka'])} {row['pakka_ghar']}){dorm}</td>"
            f"<td>{_esc(dig)}<br><span class='muted'>{_esc(row.get('sign', ''))} {row.get('degree', '')}°</span></td>"
            f"<td>{_esc(attrs.get('colour', ''))}<br>{_esc(attrs.get('kind', ''))} · {_esc(attrs.get('time_of_effect', ''))}{acts}</td>"
            f"<td><b>{_esc(row.get('title', ''))}</b> — {_esc(row.get('nature', ''))}"
            + (f"<ul>{precs}</ul>" if precs else "")
            + (f"<ul>{rems}</ul>" if rems else "")
            + "</td></tr>"
        )
    parts.append("</table>")

    # Artificial Planets (Natal)
    art = natal.get("artificial_planets") or []
    parts.append(f"<h2>{_esc(t['artificial'])}</h2>")
    if not art:
        parts.append(f"<p>{_esc(t['none'])}</p>")
    else:
        parts.append(
            f"<table><tr><th>{_esc(t['house'])}</th><th>{_esc(t['acts_as'])}</th>"
            f"<th>{_esc(t['pair'])}</th><th>{_esc(t['note'])}</th></tr>"
        )
        for a in art:
            var_txt = f" ({a['variant_name']})" if a.get("variant_name") else ""
            parts.append(
                f"<tr><td>H{a['house']}</td><td><b>{_esc(a['acts_as_name'])}{_esc(var_txt)}</b></td>"
                f"<td>{_esc(' + '.join(a.get('names', [])))}</td>"
                f"<td>{_esc(a.get('remedy_note', ''))} [{_esc(a['source'])}]</td></tr>"
            )
        parts.append("</table>")

    # Varshphal Summary + Top Remedies
    if varsh:
        parts.append(
            f"<h2>{_esc(t['varshphal_summary'].format(year=varsh['year'], starts=varsh['starts'], ends=varsh['ends']))}</h2>"
        )
        parts.append(
            f"<div class='box'><b>{_esc(t['deceit'])}:</b> {_esc(', '.join(varsh.get('deceit_planets') or []) or t['none'])}<br>"
            f"<b>{_esc(t['doubtful'])}:</b> {_esc(', '.join(varsh.get('doubtful_planets') or []) or t['none'])}<br>"
            f"<b>{_esc(t['luck'])}:</b> {_esc(', '.join(varsh.get('luck_planets') or []) or t['none'])}</div>"
        )
        if varsh.get("top_remedies"):
            parts.append(f"<h3>{_esc(t['top_remedies_ann'].format(year=varsh['year']))}</h3>")
            parts.append(
                f"<table><tr><th>{_esc(t['rank'])}</th><th>{_esc(t['planet'])}</th><th>{_esc(t['remedy'])}</th></tr>"
            )
            for item in varsh["top_remedies"]:
                parts.append(
                    f"<tr><td>#{item['rank']}</td><td><b>{_esc(item['name'])}</b> (H{item['house']}, {item['score']})</td>"
                    f"<td>{_esc(item['remedy'])}<br><span class='muted'>{_esc(item['duration_note'])}</span></td></tr>"
                )
            parts.append("</table>")

    # Planet Attributes Reference Table
    parts.append(f"<h2>{_esc(t['attr_ref'])}</h2>")
    parts.append(
        f"<table><tr><th>{_esc(t['planet'])}</th><th>{_esc(t['colour'])}</th>"
        f"<th>{_esc(t['kind'])}</th><th>{_esc(t['time'])}</th><th>{_esc(t['acts_on'])}</th></tr>"
    )
    for pa in report.get("planet_attributes") or []:
        parts.append(
            f"<tr><td><b>{_esc(pa['name'])}</b></td><td>{_esc(pa['colour'])}</td>"
            f"<td>{_esc(pa['kind'])}</td><td>{_esc(pa['time_of_effect'])}</td>"
            f"<td>{_esc(pa.get('acts_on') or '—')}</td></tr>"
        )
    parts.append("</table>")

    # Sources & Conventions
    parts.append(f"<h2>{_esc(t['sources'])}</h2>")
    parts.append(f"<p>{_esc(report.get('conventions', ''))}</p>")
    parts.append(f"<p class='muted'>{_esc(report.get('source', ''))}</p>")
    parts.append("</body></html>")
    return "".join(parts)


def generate_lal_kitab_pdf(
    payload: LalKitabRequest,
    *,
    precomputed_report: dict[str, Any] | None = None,
) -> bytes:
    """Build the Lal Kitab PDF report in English, Bengali, or Hindi."""
    report = precomputed_report if precomputed_report is not None else L.build_report(payload)
    lang = report["language"]
    t = _LABELS[lang]
    archive = pdf_archive()
    a4 = pymupdf.paper_rect("a4")

    doc = pymupdf.open()
    bg_cache: dict[str, int] = {}
    story_css = _story_css(lang)
    try:
        # 1. Cover Page: Royal Panjika Cover BG, Deities, Title, Ornate Summary Card, Natal + Annual (or Alternate)
        cover = doc.new_page(width=a4.width, height=a4.height)
        apply_royal_page_bg(cover, is_cover=True, xref_cache=bg_cache)
        cover_batch = _PageHtmlBatch(cover, archive)
        y = draw_royal_cover_header(
            cover,
            title=t["title"],
            subtitle=t["subtitle"],
            lang=lang,
            css=story_css,
            archive=archive,
            badge="DIVINLINK LAL KITAB 1952 EDITION",
            batch=cover_batch,
        )

        # Birth summary box (ornate double gold border)
        meta_rect = pymupdf.Rect(44, y + 4, a4.width - 44, y + 92)
        _draw_ornate_box_mupdf(cover, meta_rect, fill=CREAM_FILL_RGB)
        period_str = f" {payload.period}" if payload.period != "24H" else ""
        birth_line = f"{payload.day:02d}/{payload.month:02d}/{payload.year} · {payload.hour:02d}:{payload.minute:02d}:{payload.second:02d}{period_str}"
        meta_html = (
            "<table style='width:100%;border-collapse:collapse;font-size:8.4pt;margin:0;'>"
            f"<tr><td style='border:none;padding:2.5pt 4pt;'><b style='color:#6E1515;'>{_esc(t['name'])}:</b> {_esc(report['name'])}</td>"
            f"<td style='border:none;padding:2.5pt 4pt;'><b style='color:#6E1515;'>{_esc(t['lagna'])}:</b> {_esc(report['ascendant_sign'])} ({report['ascendant_degree']}°)</td></tr>"
            f"<tr><td style='border:none;padding:2.5pt 4pt;'><b style='color:#6E1515;'>{_esc(t['birth'])}:</b> {_esc(birth_line)}</td>"
            f"<td style='border:none;padding:2.5pt 4pt;'><b style='color:#6E1515;'>{_esc(t['ayanamsa'])}:</b> {_esc(report['ayanamsa'])} ({report['ayanamsa_value']}°)</td></tr>"
            f"<tr><td style='border:none;padding:2.5pt 4pt;'><b style='color:#6E1515;'>{_esc(t['place'])}:</b> {_esc(payload.place or '—')}</td>"
            f"<td style='border:none;padding:2.5pt 4pt;'><b style='color:#6E1515;'>{_esc(t['bday_planet'])}:</b> {_esc(report['birthday_planet']['name'])} | "
            f"<b style='color:#6E1515;'>{_esc(t['cycle35'])}:</b> {report['cycle_35_now']['planet'].title()} ({report['cycle_35_now']['from_age']}–{report['cycle_35_now']['to_age']})</td></tr>"
            "</table>"
        )
        cover_batch.add(
            pymupdf.Rect(meta_rect.x0 + 10, meta_rect.y0 + 7, meta_rect.x1 - 10, meta_rect.y1 - 7),
            meta_html,
            story_css,
        )

        # Natal + Annual charts side-by-side on cover (sized so Alternate chart or Brand card fits <= 784pt)
        varsh = report.get("varshphal")
        annual_houses_map: dict[str, int] = (
            {r["planet"]: r["house"] for r in varsh["planets"]} if varsh else {}
        )
        chart_top = meta_rect.y1 + 12
        chart_bot = chart_top + 240
        _draw_diamond_chart(
            cover,
            pymupdf.Rect(44, chart_top, 288, chart_bot),
            report["natal_houses"],
            lang,
            t["natal_chart"],
            cover_batch,
        )
        if varsh:
            _draw_diamond_chart(
                cover,
                pymupdf.Rect(307, chart_top, a4.width - 44, chart_bot),
                annual_houses_map,
                lang,
                t["annual_chart"].format(year=varsh["year"]),
                cover_batch,
            )

        # Alternate chart below on cover if Lagna warning is active, else DivinLink Royal Branding Card
        stab = report.get("lagna_stability") or {}
        if stab.get("warning") and stab.get("alternate"):
            alt = stab["alternate"]
            dir_word = t["before"] if alt["side"] == "previous" else t["after"]
            warn_txt = t["lagna_warn_body"].format(
                mins=float(alt["minutes"] or 0.0), dir_word=dir_word, alt_sign=alt["ascendant_sign"]
            )
            warn_top = chart_bot + 10
            cover_batch.add(
                pymupdf.Rect(44, warn_top, a4.width - 44, warn_top + 48),
                f"<div class='warn'><b>{_esc(t['lagna_warn'])}:</b> {_esc(warn_txt)}</div>",
                story_css,
            )
            _draw_diamond_chart(
                cover,
                pymupdf.Rect(185, warn_top + 52, 410, 778),
                alt["natal_houses"],
                lang,
                f"{t['alt_chart']}: {alt['ascendant_sign']}",
                cover_batch,
            )
        else:
            draw_royal_cover_brand_card(
                cover,
                lang=lang,
                css=story_css,
                archive=archive,
                subtitle_note="1952 Lal Kitab Tradition • Varshphal • Karmic Rin • Upayas",
                batch=cover_batch,
            )
        cover_batch.flush()

        # 2. Dedicated 12-Monthly Grid Page (if varshphal exists)
        if varsh and varsh.get("months"):
            m_page = doc.new_page(width=a4.width, height=a4.height)
            apply_royal_page_bg(m_page, is_cover=False, xref_cache=bg_cache)
            m_batch = _PageHtmlBatch(m_page, archive)
            m_batch.add(
                pymupdf.Rect(42, 46, a4.width - 42, 74),
                f"<h2 style='margin:0;'>{_esc(t['monthly_page'].format(year=varsh['year']))}</h2>",
                story_css,
            )
            # 3 cols x 4 rows grid strictly inside royal inner margins (top 78, bottom 744)
            col_w = (a4.width - 84 - 24) / 3.0
            row_h = (744 - 78 - 18) / 4.0
            for idx, m in enumerate(varsh["months"][:12]):
                col, row = idx % 3, idx // 3
                rx0 = 42 + col * (col_w + 12)
                ry0 = 78 + row * (row_h + 6)
                lbl = t["month_lbl"].format(
                    m=m["month"], starts=m["starts"], ends=m["ends"], sun=m["sun_house"]
                )
                _draw_diamond_chart(
                    m_page,
                    pymupdf.Rect(rx0, ry0, rx0 + col_w, ry0 + row_h),
                    m["houses"],
                    lang,
                    lbl,
                    m_batch,
                    compact=True,
                )
            if varsh.get("today"):
                td = varsh["today"]
                m_batch.add(
                    pymupdf.Rect(42, 744, a4.width - 42, 780),
                    f"<div style='background-color:#FBF2DC;border:0.9pt solid #C4963B;border-left:3.2pt solid #6E1515;padding:4pt 8pt;margin:0;font-size:8pt;'><b>{_esc(t['today_lbl'].format(date=td['date'], day=td['day_of_month']))}</b></div>",
                    story_css,
                )
            m_batch.flush()

        # 3. Paginated Story pages for detailed tables, remedies, debts, attributes, conventions
        story_html = mark_html(_build_story_html(report, payload, lang))
        kwargs: dict[str, Any] = {"user_css": story_css}
        if archive is not None:
            kwargs["archive"] = archive
        story = pymupdf.Story(html=story_html, **kwargs)
        story_buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(story_buf)
        body_rect = pymupdf.Rect(42, 48, a4.width - 42, a4.height - 52)
        more = 1
        while more:
            dev = writer.begin_page(a4)
            more, _ = story.place(body_rect)
            story.draw(device=dev, matrix=None)
            writer.end_page()
        writer.close()

        prev_len = len(doc)
        with pymupdf.open("pdf", story_buf.getvalue()) as story_doc:
            doc.insert_pdf(story_doc)
        for i in range(prev_len, len(doc)):
            apply_royal_page_bg(doc[i], is_cover=False, xref_cache=bg_cache)

        # Royal running header, footer & circled page numbers on inner pages (Page 2+)
        total_pages = len(doc)
        footer_lbl = f"DivinLink Lal Kitab | {report.get('name', '')} | www.divinlink.com"
        for pno in range(2, total_pages + 1):
            stamp_royal_inner_header_footer(
                doc[pno - 1],
                page_num=pno,
                total_pages=total_pages,
                footer_text=footer_lbl,
                lang=lang,
                css=story_css,
                archive=archive,
            )

        stamp_credit(doc)
        out = doc.tobytes(deflate=True, garbage=4)
        return out
    finally:
        doc.close()
        gc.collect()
