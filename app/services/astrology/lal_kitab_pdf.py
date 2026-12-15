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
    return html.escape(str(val or ""), quote=True)


def _story_css(lang: str) -> str:
    if lang == "bn":
        font_rule = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Regular.ttf); font-weight: 400; }\n"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Bold.ttf); font-weight: 700; }\n"
            "body { font-family: 'NotoInd', sans-serif; font-size: 8.6pt; line-height: 1.4; color: #1e293b; margin: 0; }\n"
        )
    elif lang == "hi":
        font_rule = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Regular.ttf); font-weight: 400; }\n"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Bold.ttf); font-weight: 700; }\n"
            "body { font-family: 'NotoInd', sans-serif; font-size: 8.6pt; line-height: 1.4; color: #1e293b; margin: 0; }\n"
        )
    else:
        font_rule = "body { font-family: Helvetica, sans-serif; font-size: 8.8pt; line-height: 1.42; color: #1e293b; margin: 0; }\n"
    return (
        font_rule
        + """
h2 { font-size: 11.5pt; font-weight: 700; color: #7c2d12; margin: 12pt 0 5pt 0; border-bottom: 1.2pt solid #d97706; padding-bottom: 2.5pt; }
h3 { font-size: 9.8pt; font-weight: 700; color: #0f172a; margin: 8pt 0 4pt 0; }
p { margin: 0 0 5pt 0; }
.box { background-color: #fffbeb; border: 0.8pt solid #f59e0b; padding: 6pt 8pt; margin-bottom: 8pt; }
.warn { background-color: #fef2f2; border: 0.8pt solid #ef4444; padding: 6pt 8pt; margin-bottom: 8pt; }
table { width: 100%; border-collapse: collapse; margin-bottom: 8pt; font-size: 7.9pt; }
th { background-color: #451a03; color: #ffffff; font-weight: 700; padding: 4pt 5pt; text-align: left; }
td { border: 0.5pt solid #e2e8f0; padding: 4pt 5pt; vertical-align: top; }
tr:nth-child(even) td { background-color: #fafaf9; }
.muted { color: #64748b; font-size: 7.5pt; }
ul { margin: 2pt 0 2pt 12pt; padding: 0; }
li { margin-bottom: 1.5pt; }
"""
    )


def _label_css(lang: str, font_pt: float) -> str:
    if lang == "bn":
        ff = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Regular.ttf); font-weight: 400; }"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansBengali-Bold.ttf); font-weight: 700; }"
            f"body {{ font-family: 'NotoInd', sans-serif; font-size: {font_pt}pt; color: #0f172a; margin: 0; text-align: center; }}"
        )
    elif lang == "hi":
        ff = (
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Regular.ttf); font-weight: 400; }"
            "@font-face { font-family: 'NotoInd'; src: url(NotoSansDevanagari-Bold.ttf); font-weight: 700; }"
            f"body {{ font-family: 'NotoInd', sans-serif; font-size: {font_pt}pt; color: #0f172a; margin: 0; text-align: center; }}"
        )
    else:
        ff = f"body {{ font-family: Helvetica, sans-serif; font-size: {font_pt}pt; color: #0f172a; margin: 0; text-align: center; }}"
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
    batch.add(title_rect, f"<b>{_esc(title)}</b>", title_css)

    top = title_rect.y1 + 2
    size = min(rect.width, rect.y1 - top)
    cx = (rect.x0 + rect.x1) / 2.0
    x0, y0 = cx - size / 2.0, top
    x1, y1 = x0 + size, y0 + size
    xm, ym = (x0 + x1) / 2.0, (y0 + y1) / 2.0

    stroke = (0.71, 0.33, 0.04)  # warm amber-brown
    fill = (1.0, 0.992, 0.965)
    shape = page.new_shape()
    shape.draw_rect(pymupdf.Rect(x0, y0, x1, y1))
    shape.finish(color=stroke, fill=fill, width=1.1 if compact else 1.5)
    for p1, p2 in (
        ((x0, y0), (x1, y1)),
        ((x1, y0), (x0, y1)),
        ((xm, y0), (x0, ym)),
        ((x0, ym), (xm, y1)),
        ((xm, y1), (x1, ym)),
        ((x1, ym), (xm, y0)),
    ):
        shape.draw_line(pymupdf.Point(*p1), pymupdf.Point(*p2))
        shape.finish(color=stroke, width=0.65 if compact else 0.9)
    shape.commit()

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
            f"<div style='color:#92400e;font-size:{5.6 if compact else 6.8}pt;'>{h}</div>"
            f"<div style='color:#0f172a;font-weight:700;'>{_esc(planets_txt)}</div>"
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
    archive = pymupdf.Archive(FONT_DIR) if lang in ("bn", "hi") else None
    a4 = pymupdf.paper_rect("a4")

    doc = pymupdf.open()
    try:
        # 1. Cover Page: Header banner, birth details card, Natal + Annual (or Alternate) diamonds
        cover = doc.new_page(width=a4.width, height=a4.height)
        cover_batch = _PageHtmlBatch(cover, archive)
        header_shape = cover.new_shape()
        header_shape.draw_rect(pymupdf.Rect(0, 0, a4.width, 96))
        header_shape.finish(color=(0.27, 0.10, 0.01), fill=(0.27, 0.10, 0.01))
        header_shape.commit()

        cover_css = _story_css(lang).replace("#1e293b", "#ffffff")
        cover_batch.add(
            pymupdf.Rect(36, 18, a4.width - 36, 88),
            f"<div style='color:#fbbf24;font-size:9pt;font-weight:700;'>{_esc(t['brand'])}</div>"
            f"<div style='color:#ffffff;font-size:17pt;font-weight:700;margin-top:3pt;'>{_esc(t['title'])}</div>"
            f"<div style='color:#fde68a;font-size:8.5pt;margin-top:2pt;'>{_esc(t['subtitle'])}</div>",
            cover_css,
        )

        # Birth summary box
        period_str = f" {payload.period}" if payload.period != "24H" else ""
        birth_line = f"{payload.day:02d}/{payload.month:02d}/{payload.year} · {payload.hour:02d}:{payload.minute:02d}:{payload.second:02d}{period_str}"
        meta_html = (
            "<table style='width:100%;border-collapse:collapse;font-size:9pt;'>"
            f"<tr><td><b>{_esc(t['name'])}:</b> {_esc(report['name'])}</td>"
            f"<td><b>{_esc(t['lagna'])}:</b> {_esc(report['ascendant_sign'])} ({report['ascendant_degree']}°)</td></tr>"
            f"<tr><td><b>{_esc(t['birth'])}:</b> {_esc(birth_line)}</td>"
            f"<td><b>{_esc(t['ayanamsa'])}:</b> {_esc(report['ayanamsa'])} ({report['ayanamsa_value']}°)</td></tr>"
            f"<tr><td><b>{_esc(t['place'])}:</b> {_esc(payload.place or '—')}</td>"
            f"<td><b>{_esc(t['bday_planet'])}:</b> {_esc(report['birthday_planet']['name'])} · "
            f"<b>{_esc(t['cycle35'])}:</b> {report['cycle_35_now']['planet'].title()} ({report['cycle_35_now']['from_age']}–{report['cycle_35_now']['to_age']})</td></tr>"
            "</table>"
        )
        cover_batch.add(pymupdf.Rect(36, 112, a4.width - 36, 225), meta_html, _story_css(lang))

        # Natal + Annual charts side-by-side on cover
        varsh = report.get("varshphal")
        annual_houses_map: dict[str, int] = (
            {r["planet"]: r["house"] for r in varsh["planets"]} if varsh else {}
        )
        _draw_diamond_chart(
            cover,
            pymupdf.Rect(36, 240, 286, 505),
            report["natal_houses"],
            lang,
            t["natal_chart"],
            cover_batch,
        )
        if varsh:
            _draw_diamond_chart(
                cover,
                pymupdf.Rect(309, 240, a4.width - 36, 505),
                annual_houses_map,
                lang,
                t["annual_chart"].format(year=varsh["year"]),
                cover_batch,
            )

        # Alternate chart below on cover if Lagna warning is active
        stab = report.get("lagna_stability") or {}
        if stab.get("warning") and stab.get("alternate"):
            alt = stab["alternate"]
            dir_word = t["before"] if alt["side"] == "previous" else t["after"]
            warn_txt = t["lagna_warn_body"].format(
                mins=float(alt["minutes"] or 0.0), dir_word=dir_word, alt_sign=alt["ascendant_sign"]
            )
            cover_batch.add(
                pymupdf.Rect(36, 520, a4.width - 36, 570),
                f"<div class='warn'><b>{_esc(t['lagna_warn'])}:</b> {_esc(warn_txt)}</div>",
                _story_css(lang),
            )
            _draw_diamond_chart(
                cover,
                pymupdf.Rect(175, 575, 420, 795),
                alt["natal_houses"],
                lang,
                f"{t['alt_chart']}: {alt['ascendant_sign']}",
                cover_batch,
            )
        cover_batch.flush()

        # 2. Dedicated 12-Monthly Grid Page (if varshphal exists)
        if varsh and varsh.get("months"):
            m_page = doc.new_page(width=a4.width, height=a4.height)
            m_batch = _PageHtmlBatch(m_page, archive)
            m_batch.add(
                pymupdf.Rect(36, 28, a4.width - 36, 56),
                f"<h2>{_esc(t['monthly_page'].format(year=varsh['year']))}</h2>",
                _story_css(lang),
            )
            # 3 cols x 4 rows grid
            col_w = (a4.width - 72 - 24) / 3.0
            row_h = (a4.height - 70 - 90) / 4.0
            for idx, m in enumerate(varsh["months"][:12]):
                col, row = idx % 3, idx // 3
                rx0 = 36 + col * (col_w + 12)
                ry0 = 64 + row * (row_h + 6)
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
                    pymupdf.Rect(36, a4.height - 62, a4.width - 36, a4.height - 32),
                    f"<div class='box'><b>{_esc(t['today_lbl'].format(date=td['date'], day=td['day_of_month']))}</b></div>",
                    _story_css(lang),
                )
            m_batch.flush()

        # 3. Paginated Story pages for detailed tables, remedies, debts, attributes, conventions
        story_html = _build_story_html(report, payload, lang)
        kwargs: dict[str, Any] = {"user_css": _story_css(lang)}
        if archive is not None:
            kwargs["archive"] = archive
        story = pymupdf.Story(html=story_html, **kwargs)
        story_buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(story_buf)
        body_rect = pymupdf.Rect(36, 36, a4.width - 36, a4.height - 42)
        more = 1
        while more:
            dev = writer.begin_page(a4)
            more, _ = story.place(body_rect)
            story.draw(device=dev, matrix=None)
            writer.end_page()
        writer.close()

        with pymupdf.open("pdf", story_buf.getvalue()) as story_doc:
            doc.insert_pdf(story_doc)

        # Page footer numbers
        total_pages = len(doc)
        for pno, p in enumerate(doc, start=1):
            p.insert_text(
                pymupdf.Point(a4.width - 96, a4.height - 20),
                f"{pno} / {total_pages}",
                fontsize=8,
                fontname="helv",
                color=(0.45, 0.45, 0.5),
            )

        out = doc.tobytes(deflate=True, garbage=3)
        return out
    finally:
        doc.close()
        gc.collect()
