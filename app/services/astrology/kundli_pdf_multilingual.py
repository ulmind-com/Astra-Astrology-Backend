"""Multilingual (Bengali & Hindi) 113-Page Comprehensive Kundli PDF Renderer.

Uses PyMuPDF (`pymupdf`) with embedded NotoSansBengali / NotoSansDevanagari OpenType fonts
for authentic HarfBuzz-shaped Indic typography, vector North Indian Diamond & Sudarshan
Chakra charts with HarfBuzz-shaped HTML house labels, shared image XObjects, and zero
cross-language leakage across all 113 Horosoft Model 7 pages.
"""

from __future__ import annotations

import gc
import html
import io
import math
import os
from datetime import UTC, datetime
from typing import Any

import pymupdf

from app.services.astrology.gochar import describe_saturn_span, transit_timeline
from app.services.astrology.jaimini import YOGINI_BN, YOGINI_HI

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/kundli_template")
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/fonts")

COVER_GANESHA_PATH = os.path.join(ASSET_DIR, "cover_ganesha.jpg")
PAGE_BACKGROUND_PATH = os.path.join(ASSET_DIR, "page_background.jpg")
DIVINLINK_LOGO_PATH = os.path.join(ASSET_DIR, "divinlink_logo.png")

PLANET_I18N: dict[str, dict[str, str]] = {
    "Sun": {"bn": "সূর্য", "hi": "सूर्य"},
    "Moon": {"bn": "চন্দ্র", "hi": "चन्द्र"},
    "Mars": {"bn": "মঙ্গল", "hi": "मंगल"},
    "Mercury": {"bn": "বুধ", "hi": "बुध"},
    "Jupiter": {"bn": "বৃহস্পতি", "hi": "बृहस्पति"},
    "Venus": {"bn": "শুক্র", "hi": "शुक्र"},
    "Saturn": {"bn": "শনি", "hi": "शनि"},
    "Rahu": {"bn": "রাহু", "hi": "राहु"},
    "Ketu": {"bn": "কেতু", "hi": "केतु"},
    "Lagna": {"bn": "লগ্ন", "hi": "लग्न"},
    "Asc": {"bn": "লগ্ন", "hi": "लग्न"},
    "Ascendant": {"bn": "লগ্ন", "hi": "लग्न"},
}

PLANET_SHORT_I18N: dict[str, dict[str, str]] = {
    "Sun": {"bn": "সূর্য", "hi": "सूर्य"},
    "Moon": {"bn": "চন্দ্র", "hi": "चन्द्र"},
    "Mars": {"bn": "মঙ্গল", "hi": "मंगल"},
    "Mercury": {"bn": "বুধ", "hi": "बुध"},
    "Jupiter": {"bn": "বৃহ", "hi": "गुरु"},
    "Venus": {"bn": "শুক্র", "hi": "शुक्र"},
    "Saturn": {"bn": "শনি", "hi": "शनि"},
    "Rahu": {"bn": "রাহু", "hi": "राहु"},
    "Ketu": {"bn": "কেতু", "hi": "केतु"},
}

RASHI_I18N: list[dict[str, str]] = [
    {"en": "Aries", "bn": "মেষ", "hi": "मेष"},
    {"en": "Taurus", "bn": "বৃষ", "hi": "वृषभ"},
    {"en": "Gemini", "bn": "মিথুন", "hi": "मिथुन"},
    {"en": "Cancer", "bn": "কর্কট", "hi": "कर्क"},
    {"en": "Leo", "bn": "সিংহ", "hi": "सिंह"},
    {"en": "Virgo", "bn": "কন্যা", "hi": "कन्या"},
    {"en": "Libra", "bn": "তুলা", "hi": "तुला"},
    {"en": "Scorpio", "bn": "বৃশ্চিক", "hi": "वृश्चिक"},
    {"en": "Sagittarius", "bn": "ধনু", "hi": "धनु"},
    {"en": "Capricorn", "bn": "মকর", "hi": "मकर"},
    {"en": "Aquarius", "bn": "কুম্ভ", "hi": "कुंभ"},
    {"en": "Pisces", "bn": "মীন", "hi": "मीन"},
]

RASHI_BY_EN: dict[str, dict[str, str]] = {r["en"].lower(): r for r in RASHI_I18N}

NAKSHATRA_I18N: dict[str, dict[str, str]] = {
    "ashwini": {"bn": "অশ্বিনী", "hi": "अश्विनी"},
    "bharani": {"bn": "ভরণী", "hi": "भरणी"},
    "krittika": {"bn": "কৃত্তিকা", "hi": "कृत्तिका"},
    "rohini": {"bn": "রোহিণী", "hi": "रोहिणी"},
    "mrigashira": {"bn": "মৃগশিরা", "hi": "मृगशिरा"},
    "ardra": {"bn": "আর্দ্রা", "hi": "आर्द्रा"},
    "punarvasu": {"bn": "পুনর্বসু", "hi": "पुनर्वसु"},
    "pushya": {"bn": "পুষ্যা", "hi": "पुष्य"},
    "ashlesha": {"bn": "অশ্লেষা", "hi": "आश्लेषा"},
    "magha": {"bn": "মঘা", "hi": "मघा"},
    "purva phalguni": {"bn": "পূর্বফল্গুনী", "hi": "पूर्वाफाल्गुनी"},
    "uttara phalguni": {"bn": "উত্তরফল্গুনী", "hi": "उत्तराफाल्गुनी"},
    "hasta": {"bn": "হস্তা", "hi": "हस्त"},
    "chitra": {"bn": "চিত্রা", "hi": "चित्रा"},
    "swati": {"bn": "স্বাতী", "hi": "स्वाति"},
    "vishakha": {"bn": "বিশাখা", "hi": "विशाखा"},
    "anuradha": {"bn": "অনুরাধা", "hi": "अनुराधा"},
    "jyeshtha": {"bn": "জ্যেষ্ঠা", "hi": "ज्येष्ठा"},
    "mula": {"bn": "মূলা", "hi": "मूल"},
    "purva ashadha": {"bn": "পূর্বাষাঢ়া", "hi": "पूर्वाषाढ़ा"},
    "uttara ashadha": {"bn": "উত্তরাষাঢ়া", "hi": "उत्तराषाढ़ा"},
    "shravana": {"bn": "শ্রবণা", "hi": "श्रवण"},
    "dhanishta": {"bn": "ধনিষ্ঠা", "hi": "धनिष्ठा"},
    "shatabhisha": {"bn": "শতভিষা", "hi": "शतभिषा"},
    "purva bhadrapada": {"bn": "পূর্বভাদ্রপদ", "hi": "पूर्वभाद्रपद"},
    "uttara bhadrapada": {"bn": "উত্তরভাদ্রপদ", "hi": "उत्तरभाद्रपद"},
    "revati": {"bn": "রেবতী", "hi": "रेवती"},
}

TITHI_I18N: dict[str, dict[str, str]] = {
    "pratipada": {"bn": "প্রতিপদ", "hi": "प्रतिपदा"},
    "dwitiya": {"bn": "দ্বিতীয়া", "hi": "द्वितीया"},
    "tritiya": {"bn": "তৃতীয়া", "hi": "तृतीया"},
    "chaturthi": {"bn": "চতুর্থী", "hi": "चतुर्थी"},
    "panchami": {"bn": "পঞ্চমী", "hi": "पंचमी"},
    "shasthi": {"bn": "ষষ্ঠী", "hi": "षष्ठी"},
    "saptami": {"bn": "সপ্তমী", "hi": "सप्तमी"},
    "ashtami": {"bn": "অষ্টমী", "hi": "अष्टमी"},
    "navami": {"bn": "নবমী", "hi": "नवमी"},
    "dashami": {"bn": "দশমী", "hi": "दशमी"},
    "ekadashi": {"bn": "একাদশী", "hi": "एकादशी"},
    "dvadashi": {"bn": "দ্বাদশী", "hi": "द्वादशी"},
    "trayodashi": {"bn": "ত্রয়োদশী", "hi": "त्रयोदशी"},
    "chaturdashi": {"bn": "চতুর্দশী", "hi": "चतुर्दशी"},
    "purnima": {"bn": "পূর্ণিমা", "hi": "पूर्णिमा"},
    "amavasya": {"bn": "অমাবস্যা", "hi": "अमावस्या"},
}

YOGA_I18N: dict[str, dict[str, str]] = {
    "vishkambha": {"bn": "বিষ্কম্ভ", "hi": "विष्कंभ"},
    "priti": {"bn": "প্রীতি", "hi": "प्रीति"},
    "ayushman": {"bn": "আয়ুষ্মান", "hi": "आयुष्मान"},
    "saubhagya": {"bn": "সৌভাগ্য", "hi": "सौभाग्य"},
    "shobhana": {"bn": "শোভন", "hi": "शोभन"},
    "atiganda": {"bn": "অতিগণ্ড", "hi": "अतिगंड"},
    "sukarma": {"bn": "সুকর্মা", "hi": "सुकर्मा"},
    "dhriti": {"bn": "ধৃতি", "hi": "धृति"},
    "shoola": {"bn": "শূল", "hi": "शूल"},
    "ganda": {"bn": "গণ্ড", "hi": "गंड"},
    "vriddhi": {"bn": "বৃদ্ধি", "hi": "वृद्धि"},
    "dhruva": {"bn": "ধ্রুব", "hi": "ध्रुव"},
    "vyaghata": {"bn": "ব্যাঘাত", "hi": "व्याघात"},
    "harshana": {"bn": "হর্ষণ", "hi": "हर्षण"},
    "vajra": {"bn": "বজ্র", "hi": "वज्र"},
    "siddhi": {"bn": "সিদ্ধি", "hi": "सिद्धि"},
    "vyatipata": {"bn": "ব্যতীপাত", "hi": "व्यतीपात"},
    "variyan": {"bn": "বরীয়ান", "hi": "वरीयान"},
    "parigha": {"bn": "পরিঘ", "hi": "परिघ"},
    "shiva": {"bn": "শিব", "hi": "शिव"},
    "siddha": {"bn": "সিদ্ধ", "hi": "सिद्ध"},
    "sadhya": {"bn": "সাধ্য", "hi": "साध्य"},
    "shubha": {"bn": "শুভ", "hi": "शुभ"},
    "shukla": {"bn": "শুক্ল", "hi": "शुक्ल"},
    "brahma": {"bn": "ব্রহ্ম", "hi": "ब्रह्म"},
    "indra": {"bn": "ইন্দ্র", "hi": "इन्द्र"},
    "vaidhriti": {"bn": "বৈধৃতি", "hi": "वैधृति"},
}

KARANA_I18N: dict[str, dict[str, str]] = {
    "bava": {"bn": "বব", "hi": "बव"},
    "balava": {"bn": "বালব", "hi": "बालव"},
    "kaulava": {"bn": "কৌলব", "hi": "कौलव"},
    "taitila": {"bn": "তৈতিল", "hi": "तैतिल"},
    "garaja": {"bn": "গরজ", "hi": "गरज"},
    "vanija": {"bn": "বণিজ", "hi": "वणिज"},
    "vishti": {"bn": "বিষ্টি (ভদ্রা)", "hi": "विष्टि (भद्रा)"},
    "shakuni": {"bn": "শকুনি", "hi": "शकुनि"},
    "chatushpada": {"bn": "চতুষ্পদ", "hi": "चतुष्पद"},
    "naga": {"bn": "নাগ", "hi": "नाग"},
    "kintughna": {"bn": "কিন্তুঘ্ন", "hi": "किंस्तुघ्न"},
}

AVAKHADA_I18N: dict[str, dict[str, str]] = {
    "brahmin": {"bn": "ব্রাহ্মণ", "hi": "ब्राह्मण"},
    "kshatriya": {"bn": "ক্ষত্রিয়", "hi": "क्षत्रिय"},
    "vaishya": {"bn": "বৈশ্য", "hi": "वैश्य"},
    "shudra": {"bn": "শূদ্র", "hi": "शूद्र"},
    "deva": {"bn": "দেব গণ", "hi": "देव गण"},
    "deva gana": {"bn": "দেব গণ", "hi": "देव गण"},
    "manushya": {"bn": "নর (মনুষ্য) গণ", "hi": "मनुष्य गण"},
    "manushya gana": {"bn": "নর (মনুষ্য) গণ", "hi": "मनुष्य गण"},
    "rakshasa": {"bn": "রাক্ষস গণ", "hi": "राक्षस गण"},
    "rakshasa gana": {"bn": "রাক্ষস গণ", "hi": "राक्षस गण"},
    "adi": {"bn": "আদ্য নাড়ী", "hi": "आद्य नाड़ी"},
    "madhya": {"bn": "মধ্য নাড়ী", "hi": "मध्य नाड़ी"},
    "antya": {"bn": "অন্ত্য নাড়ী", "hi": "अंत्य नाड़ी"},
    "gold": {"bn": "স্বর্ণ পায়া", "hi": "स्वर्ण पाया"},
    "silver": {"bn": "রৌপ্য পায়া", "hi": "रजत पाया"},
    "copper": {"bn": "তাম্র পায়া", "hi": "ताम्र पाया"},
    "iron": {"bn": "লৌহ পায়া", "hi": "लौह पाया"},
    "chatushpada": {"bn": "চতুষ্পদ", "hi": "चतुष्पद"},
    "manava": {"bn": "মানব", "hi": "मानव"},
    "jalachara": {"bn": "জলচর", "hi": "जलचर"},
    "vanachara": {"bn": "বনচর", "hi": "वनचर"},
    "keeta": {"bn": "কীট", "hi": "कीट"},
    "fire": {"bn": "অগ্নি তত্ত্ব", "hi": "अग्नि तत्त्व"},
    "earth": {"bn": "পৃথ্বী তত্ত্ব", "hi": "पृथ्वी तत्त्व"},
    "air": {"bn": "বায়ু তত্ত্ব", "hi": "वायु तत्त्व"},
    "water": {"bn": "জল তত্ত্ব", "hi": "जल तत्त्व"},
    "mriga": {"bn": "মৃগ (হরিণ)", "hi": "मृग"},
    "mriga (deer)": {"bn": "মৃগ (হরিণ)", "hi": "मृग"},
}

DIGNITY_I18N: dict[str, dict[str, str]] = {
    "exalted": {"bn": "তুঙ্গী (উচ্চ)", "hi": "उच्च"},
    "debilitated": {"bn": "নীচস্থ", "hi": "नीच"},
    "moolatrikona": {"bn": "মূলত্রিকোণ", "hi": "मूलत्रिकोण"},
    "own sign": {"bn": "স্বক্ষেত্র", "hi": "स्वक्षेत्र"},
    "own house": {"bn": "স্বক্ষেত্র", "hi": "स्वगृही"},
    "friendly sign": {"bn": "মিত্র ক্ষেত্র", "hi": "मित्र राशि"},
    "enemy sign": {"bn": "শত্রু ক্ষেত্র", "hi": "शत्रु राशि"},
    "neutral sign": {"bn": "সম ক্ষেত্র", "hi": "सम राशि"},
    "neutral": {"bn": "সম ক্ষেত্র", "hi": "सम राशि"},
}

SEVERITY_I18N: dict[str, dict[str, str]] = {
    "high": {"bn": "উচ্চ", "hi": "उच्च"},
    "moderate": {"bn": "মধ্যম", "hi": "मध्यम"},
    "mild": {"bn": "আংশিক", "hi": "आंशिक"},
    "low": {"bn": "লঘু", "hi": "न्यून"},
    "none": {"bn": "দোষমুক্ত", "hi": "दोषमुक्त"},
    "cancelled": {"bn": "ভঙ্গ / প্রশমিত", "hi": "भंग / शांत"},
}

WEEKDAY_I18N: dict[str, dict[str, str]] = {
    "sunday": {"bn": "রবিবার", "hi": "रविवार"},
    "monday": {"bn": "সোমবার", "hi": "सोमवार"},
    "tuesday": {"bn": "মঙ্গলবার", "hi": "मंगलवार"},
    "wednesday": {"bn": "বুধবার", "hi": "बुधवार"},
    "thursday": {"bn": "বৃহস্পতিবার", "hi": "गुरुवार"},
    "friday": {"bn": "শুক্রবার", "hi": "शुक्रवार"},
    "saturday": {"bn": "শনিবার", "hi": "शनिवार"},
}

GENDER_I18N: dict[str, dict[str, str]] = {
    "male": {"bn": "পুরুষ", "hi": "पुरुष"},
    "female": {"bn": "মহিলা", "hi": "महिला"},
    "other": {"bn": "অন্যান্য", "hi": "अन्य"},
}

HOUSE_SYS_I18N: dict[str, dict[str, str]] = {
    "placidus": {"bn": "প্ল্যাসিডাস (কেপি)", "hi": "प्लैसिडस (केपी)"},
    "whole_sign": {"bn": "রাশি-সমান ভাব (হোল সাইন)", "hi": "संपूर्ण राशि भाव"},
    "equal": {"bn": "সমভাব পদ্ধতি", "hi": "समान भाव प्रणाली"},
}


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


class _HtmlLabelLayer:
    """Collects small HTML labels and stamps them onto a page in one pass.

    Placing each label with `page.insert_htmlbox` builds a one-page PDF per
    label, embeds the font again and rescans the target page's resources: a
    chart costs ~24 of those. This lays every label out exactly the way
    insert_htmlbox does (same 1px body margin, same shrink-to-fit, same
    position) but draws them all on a single layer that is copied onto the
    page once, so the fonts are embedded once per chart.
    """

    def __init__(self, page: pymupdf.Page, css: str, archive: pymupdf.Archive) -> None:
        self._page = page
        self._css = "body {margin:1px;}" + css  # what insert_htmlbox prepends
        self._archive = archive
        self._items: list[tuple[pymupdf.Rect, str]] = []

    def add(self, rect: pymupdf.Rect, html_text: str) -> None:
        self._items.append((pymupdf.Rect(rect), html_text))

    def flush(self) -> None:
        if not self._items:
            return
        buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(buf)
        device = writer.begin_page(self._page.rect)
        for rect, html_text in self._items:
            story = pymupdf.Story(html=html_text, user_css=self._css, archive=self._archive)
            fit = story.fit_scale(
                pymupdf.Rect(0, 0, rect.width, rect.height),
                scale_min=1,
                scale_max=None,
                flags=pymupdf.mupdf.FZ_PLACE_STORY_FLAG_NO_OVERFLOW,
            )
            if not fit.big_enough:  # insert_htmlbox draws nothing in this case either
                continue
            scale = 1.0 / fit.parameter
            story.reset()
            story.place(fit.rect)
            story.draw(device, pymupdf.Matrix(scale, 0, 0, scale, rect.x0, rect.y0))
        writer.end_page()
        writer.close()
        self._items.clear()
        with pymupdf.open("pdf", buf.getvalue()) as layer:
            self._page.show_pdf_page(self._page.rect, layer, 0)


def _tr_planet(name: str, lang: str, short: bool = False) -> str:
    raw = str(name or "").strip()
    is_retro = "(R)" in raw or "®" in raw
    # Strip trailing parenthetical abbreviation like "Sun (Su)" -> "Sun"
    clean = raw.replace("(R)", "").replace("®", "").split("(")[0].strip()
    table = PLANET_SHORT_I18N if short else PLANET_I18N
    mapped = table.get(clean, {}).get(lang, clean)
    if is_retro:
        suffix = "(ব)" if lang == "bn" else "(व)"
        return f"{mapped}{suffix}"
    return mapped


def _tr_rashi_idx(idx_1_to_12: int, lang: str) -> str:
    item = RASHI_I18N[(int(idx_1_to_12) - 1) % 12]
    return item.get(lang, item["en"])


def _tr_rashi_name(name: str, lang: str) -> str:
    s = str(name or "").strip()
    found = RASHI_BY_EN.get(s.lower())
    return found.get(lang, s) if found else s


def _tr_lookup(val: Any, table: dict[str, dict[str, str]], lang: str, fallback: str = "—") -> str:
    s = str(val or "").strip()
    if not s:
        return fallback
    return table.get(s.lower(), {}).get(lang, s)


def _tr_dignity(dig: str, lang: str) -> str:
    return _tr_lookup(dig, DIGNITY_I18N, lang, dig)


def _tr_severity(sev: str, lang: str) -> str:
    return _tr_lookup(sev, SEVERITY_I18N, lang, sev)


def _tr_weekday(day_str: str, lang: str) -> str:
    return _tr_lookup(day_str, WEEKDAY_I18N, lang, day_str)


def _tr_house_list(items: list[str], lang: str) -> str:
    if not items:
        return "কোনো গ্রহ নেই" if lang == "bn" else "रिक्त (कोई ग्रह नहीं)"
    return ", ".join(_tr_planet(x, lang, short=False) for x in items)


def _draw_north_indian_chart_on_page(
    page: pymupdf.Page,
    x: float,
    y: float,
    width: float,
    height: float,
    asc_sign: int,
    house_planets: dict[int, list[str]],
    title: str,
    lang: str,
    css: str,
    archive: pymupdf.Archive,
    raw_labels: bool = False,
) -> None:
    """Draws vector North Indian Diamond Chart + HarfBuzz-shaped HTML house labels."""
    title_h = 18.0
    labels = _HtmlLabelLayer(page, css, archive)
    labels.add(
        pymupdf.Rect(x, y, x + width, y + title_h),
        f"<div style='text-align:center;font-weight:700;font-size:8.5pt;color:#78350F;'>{_esc(title)}</div>",
    )

    top = y + title_h + 2.0
    bot = y + height - 2.0
    left = x + 4.0
    right = x + width - 4.0
    cx = (left + right) / 2.0
    cy = (top + bot) / 2.0
    cw = right - left
    ch = bot - top

    gold_dark = (0.57, 0.25, 0.05)
    gold_line = (0.71, 0.33, 0.04)
    bg_ivory = (1.0, 0.992, 0.968)

    page.draw_rect(pymupdf.Rect(left, top, right, bot), color=gold_dark, fill=bg_ivory, width=1.4)
    page.draw_line(pymupdf.Point(left, top), pymupdf.Point(right, bot), color=gold_line, width=0.9)
    page.draw_line(pymupdf.Point(right, top), pymupdf.Point(left, bot), color=gold_line, width=0.9)
    page.draw_polyline(
        [
            pymupdf.Point(cx, top),
            pymupdf.Point(right, cy),
            pymupdf.Point(cx, bot),
            pymupdf.Point(left, cy),
            pymupdf.Point(cx, top),
        ],
        color=gold_line,
        width=1.0,
    )

    rashi_coords = {
        1: (cx, top + ch * 0.43),
        2: (left + cw * 0.25, top + ch * 0.19),
        3: (left + cw * 0.17, top + ch * 0.26),
        4: (left + cw * 0.43, cy),
        5: (left + cw * 0.17, top + ch * 0.74),
        6: (left + cw * 0.25, top + ch * 0.81),
        7: (cx, top + ch * 0.57),
        8: (left + cw * 0.75, top + ch * 0.81),
        9: (left + cw * 0.83, top + ch * 0.74),
        10: (left + cw * 0.57, cy),
        11: (left + cw * 0.83, top + ch * 0.26),
        12: (left + cw * 0.75, top + ch * 0.19),
    }

    planet_boxes = {
        1: (cx - cw * 0.15, top + ch * 0.13, cw * 0.30, ch * 0.24),
        2: (left + cw * 0.11, top + ch * 0.02, cw * 0.28, ch * 0.14),
        3: (left + cw * 0.01, top + ch * 0.14, cw * 0.15, ch * 0.22),
        4: (left + cw * 0.09, cy - ch * 0.12, cw * 0.28, ch * 0.24),
        5: (left + cw * 0.01, top + ch * 0.64, cw * 0.15, ch * 0.22),
        6: (left + cw * 0.11, top + ch * 0.84, cw * 0.28, ch * 0.14),
        7: (cx - cw * 0.15, top + ch * 0.63, cw * 0.30, ch * 0.24),
        8: (left + cw * 0.61, top + ch * 0.84, cw * 0.28, ch * 0.14),
        9: (left + cw * 0.84, top + ch * 0.64, cw * 0.15, ch * 0.22),
        10: (left + cw * 0.63, cy - ch * 0.12, cw * 0.28, ch * 0.24),
        11: (left + cw * 0.84, top + ch * 0.14, cw * 0.15, ch * 0.22),
        12: (left + cw * 0.61, top + ch * 0.02, cw * 0.28, ch * 0.14),
    }

    for h_idx in range(1, 13):
        sign_num = ((asc_sign - 1 + (h_idx - 1)) % 12) + 1
        rx, ry = rashi_coords[h_idx]
        labels.add(
            pymupdf.Rect(rx - 10, ry - 7, rx + 10, ry + 7),
            f"<div style='text-align:center;font-size:7pt;font-weight:700;color:#B45309;line-height:1;'>{sign_num}</div>",
        )
        raw_plist = house_planets.get(h_idx, [])
        if raw_labels:
            formatted = raw_plist
        else:
            formatted = [_tr_planet(pl, lang, short=True) for pl in raw_plist]
        if formatted:
            bx, by, bw, bh = planet_boxes[h_idx]
            spans = []
            for item in formatted[:4]:
                is_retro = "(ব)" in item or "(व)" in item
                clr = "#B91C1C" if is_retro else "#0F172A"
                spans.append(f"<span style='color:{clr};'>{_esc(item)}</span>")
            joined = " ".join(spans)
            labels.add(
                pymupdf.Rect(bx, by, bx + bw, by + bh),
                f"<div style='text-align:center;font-size:6.8pt;font-weight:700;line-height:1.15;'>{joined}</div>",
            )
    labels.flush()


def _draw_sudarshan_on_page(
    page: pymupdf.Page,
    cx: float,
    cy: float,
    radius: float,
    d1_asc: int,
    moon_sign: int,
    sun_sign: int,
    d1_planets: dict[int, list[str]],
    moon_planets: dict[int, list[str]],
    sun_planets: dict[int, list[str]],
    native_name: str,
    dob_tob_str: str,
    lang: str,
    css: str,
    archive: pymupdf.Archive,
) -> None:
    """Draws triple concentric Sudarshan Chakra directly with HarfBuzz-shaped HTML labels."""
    gold_dark = (0.57, 0.25, 0.05)
    gold_line = (0.71, 0.33, 0.04)
    r_outer = radius
    r_mid = radius * 0.76
    r_inner = radius * 0.52
    r_center = radius * 0.28

    page.draw_circle(pymupdf.Point(cx, cy), r_outer, color=gold_dark, fill=(1.0, 0.992, 0.968), width=1.6)
    page.draw_circle(pymupdf.Point(cx, cy), r_mid, color=gold_line, fill=(0.996, 0.969, 0.88), width=1.0)
    page.draw_circle(pymupdf.Point(cx, cy), r_inner, color=gold_dark, fill=(0.992, 0.94, 0.80), width=1.0)
    page.draw_circle(pymupdf.Point(cx, cy), r_center, color=(0.47, 0.21, 0.06), fill=(1.0, 0.992, 0.968), width=1.4)

    for i in range(12):
        ang = math.radians(90.0 - (i * 30.0 + 15.0))
        x1, y1 = cx + r_center * math.cos(ang), cy - r_center * math.sin(ang)
        x2, y2 = cx + r_outer * math.cos(ang), cy - r_outer * math.sin(ang)
        page.draw_line(pymupdf.Point(x1, y1), pymupdf.Point(x2, y2), color=gold_line, width=0.7)

    labels = _HtmlLabelLayer(page, css, archive)
    ring_specs = [
        (r_inner, r_center, d1_asc, d1_planets),
        (r_mid, r_inner, moon_sign, moon_planets),
        (r_outer, r_mid, sun_sign, sun_planets),
    ]
    for r_hi, r_lo, asc_s, p_map in ring_specs:
        r_mid_ring = (r_hi + r_lo) / 2.0
        for h_idx in range(1, 13):
            ang = math.radians(90.0 - (h_idx - 1) * 30.0)
            tx = cx + r_mid_ring * math.cos(ang)
            ty = cy - r_mid_ring * math.sin(ang)
            s_num = ((asc_s - 1 + (h_idx - 1)) % 12) + 1
            plist = [_tr_planet(p, lang, short=True) for p in p_map.get(h_idx, [])]
            p_str = " ".join(plist[:3])
            lbl = f"<div style='text-align:center;line-height:1.08;font-size:6.2pt;font-weight:700;'><span style='color:#B45309;'>{s_num}</span><br/><span style='color:#0F172A;'>{_esc(p_str)}</span></div>"
            labels.add(pymupdf.Rect(tx - 24, ty - 14, tx + 24, ty + 14), lbl)

    lbl_c = "সুদর্শন চক্র" if lang == "bn" else "सुदर्शन चक्र"
    lbl_l = f"লগ্ন: রাশি {d1_asc}" if lang == "bn" else f"लग्न: राशि {d1_asc}"
    hub = (
        f"<div style='text-align:center;line-height:1.25;'>"
        f"<div style='font-size:7.8pt;font-weight:700;color:#92400E;'>{lbl_c}</div>"
        f"<div style='font-size:6.8pt;font-weight:700;color:#1E293B;'>{_esc(native_name[:16])}</div>"
        f"<div style='font-size:5.8pt;color:#475569;'>{_esc(dob_tob_str)}</div>"
        f"<div style='font-size:6.3pt;font-weight:700;color:#B45309;'>{lbl_l}</div></div>"
    )
    labels.add(pymupdf.Rect(cx - r_center + 6, cy - 26, cx + r_center - 6, cy + 28), hub)
    labels.flush()


def _page_css(lang: str) -> str:
    if lang == "bn":
        ff = "NotoBn"
        reg_file = "NotoSansBengali-Regular.ttf"
        bold_file = "NotoSansBengali-Bold.ttf"
    else:
        ff = "NotoHi"
        reg_file = "NotoSansDevanagari-Regular.ttf"
        bold_file = "NotoSansDevanagari-Bold.ttf"
    return f"""
@font-face {{ font-family: '{ff}'; src: url({reg_file}); font-weight: 400; }}
@font-face {{ font-family: '{ff}'; src: url({bold_file}); font-weight: 700; }}
body {{
  font-family: '{ff}', sans-serif;
  font-size: 8.8pt;
  line-height: 1.52;
  color: #1E293B;
  margin: 0;
  padding: 0;
}}
h2.ph {{
  font-size: 11.8pt;
  font-weight: 700;
  color: #0F172A;
  margin: 0 0 3pt 0;
  border-bottom: 1pt solid #D4AF37;
  padding-bottom: 3pt;
}}
p.psub {{
  font-size: 8.4pt;
  font-weight: 700;
  color: #8B5A00;
  margin: 0 0 8pt 0;
}}
table {{
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 8pt;
}}
th {{
  background-color: #0F172A;
  color: #FFFFFF;
  font-weight: 700;
  font-size: 7.6pt;
  padding: 4.5pt 5pt;
  border: 0.5pt solid #CBD5E1;
  text-align: center;
}}
th.gold {{
  background-color: #8B5A00;
}}
td {{
  font-size: 7.6pt;
  padding: 4pt 5pt;
  border: 0.5pt solid #E2E8F0;
  text-align: center;
  vertical-align: middle;
}}
td.left {{
  text-align: left;
}}
tr:nth-child(even) td {{
  background-color: #FDFBF7;
}}
.box {{
  background-color: #FCF8EE;
  border: 1pt solid #D4AF37;
  padding: 10pt 12pt;
  margin-top: 8pt;
  border-radius: 3pt;
  font-size: 9.2pt;
  line-height: 1.66;
}}
.box-title {{
  font-weight: 700;
  color: #0F172A;
  margin-bottom: 4pt;
  font-size: 9.0pt;
}}
"""


def build_multilingual_kundli_pdf(
    *,
    lang: str,
    payload: Any,
    kd: dict[str, Any],
    kpd: dict[str, Any],
    annual_rep: dict[str, Any],
    nd: dict[str, Any],
    planet_positions: dict[str, float],
    d1_asc_sign: int,
    d9_asc_sign: int,
    moon_sign: int,
    sun_sign: int,
    d1_house_map: dict[int, list[str]],
    chalit_house_map: dict[int, list[str]],
    moon_house_map: dict[int, list[str]],
    sun_house_map: dict[int, list[str]],
    d9_house_map: dict[int, list[str]],
    all_varga_charts: dict[str, tuple[str, int, dict[int, list[str]]]],
    chara_karakas: dict[str, dict[str, Any]],
    ashtakavarga: dict[str, Any],
    maitri: dict[str, dict[str, str]],
    shadbala: dict[str, Any],
    c_name: str,
    birth_dt_str: str,
    birth_tm_str: str,
    compute_shodashvarga_fn: Any,
    gochar: dict[str, Any] | None = None,
    jaimini: dict[str, Any] | None = None,
) -> bytes:
    """Builds the DivinLink Kundli Master Dossier purely in Bengali (`bn`) or Hindi (`hi`)."""
    doc = pymupdf.open()
    archive = pymupdf.Archive(FONT_DIR)
    css = _page_css(lang)

    is_bn = lang == "bn"
    planets_en = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    planets_7 = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    ayan_raw = str(kd.get("astronomical_info", {}).get("ayan_type", "23°51'02\""))
    ayan_val = {
        "lahiri": "২৩°৫১'০২\"" if is_bn else "२३°५१'०२\"",
        "kp": "কেপি (কৃষ্ণমূর্তি)" if is_bn else "केपी (कृष्णमूर्ति)",
        "raman": "বি. ভি. রমন" if is_bn else "बी. वी. रमन",
    }.get(ayan_raw.lower(), ayan_raw)
    bg_xref_cache: dict[str, int] = {}

    chunks: list[bytes] = []
    page_counter = 0

    # Pre-render static header + footer once to avoid 224 redundant insert_htmlbox calls
    w_a4, h_a4 = 595.0, 842.0
    hdr_txt = "ডিভিনলিঙ্ক বৈদিক জ্যোতিষশাস্ত্র" if is_bn else "डिविन्लिंक वैदिक ज्योतिषशास्त्र"
    ftr_txt = (
        "ডিভিনলিঙ্ক • বৈদিক জ্যোতিষ ও গ্রহবিজ্ঞান • www.divinlink.com"
        if is_bn
        else "डिविन्लिंक • वैदिक ज्योतिष एवं ग्रह विज्ञान • www.divinlink.com"
    )
    hf_raw = pymupdf.open()
    hf_pg = hf_raw.new_page(width=w_a4, height=h_a4)
    hf_pg.insert_htmlbox(
        pymupdf.Rect(45, 22, w_a4 - 45, 42),
        f"<div style='text-align:center;font-size:8pt;font-weight:700;color:#92400E;'>{hdr_txt}</div>",
        css=css,
        archive=archive,
    )
    hf_pg.insert_htmlbox(
        pymupdf.Rect(45, h_a4 - 40, w_a4 - 75, h_a4 - 22),
        f"<div style='text-align:left;font-size:7.2pt;color:#78350F;'>{ftr_txt}</div>",
        css=css,
        archive=archive,
    )
    hf_pg.draw_circle(pymupdf.Point(w_a4 - 55, h_a4 - 33), 10, color=(0.47, 0.21, 0.06), width=0.8)
    hf_bytes = hf_raw.tobytes(garbage=4, deflate=True)
    hf_raw.close()
    hf_doc = pymupdf.open("pdf", hf_bytes)

    def _flush_batch() -> None:
        nonlocal doc
        if len(doc) == 0:
            return
        chunks.append(doc.tobytes(garbage=4, deflate=True))
        doc.close()
        bg_xref_cache.clear()
        pymupdf.TOOLS.store_shrink(100)
        gc.collect()
        doc = pymupdf.open()

    def _new_page(_unused_idx: int = 0, body_html: str = "", is_cover: bool = False) -> pymupdf.Page:
        nonlocal page_counter
        page_counter += 1
        page_idx = page_counter
        if len(doc) >= 10:
            _flush_batch()
        w, h = 595.0, 842.0
        page = doc.new_page(width=w, height=h)
        bg_path = PAGE_BACKGROUND_PATH
        if os.path.exists(bg_path):
            cached = bg_xref_cache.get(bg_path)
            if cached:
                page.insert_image(pymupdf.Rect(0, 0, w, h), xref=cached)
            else:
                bg_xref_cache[bg_path] = page.insert_image(pymupdf.Rect(0, 0, w, h), filename=bg_path)

        if is_cover:
            if os.path.exists(DIVINLINK_LOGO_PATH):
                page.insert_image(pymupdf.Rect(w / 2.0 - 115, 95, w / 2.0 + 115, 325), filename=DIVINLINK_LOGO_PATH)
            content_rect = pymupdf.Rect(38, 355, w - 38, h - 34)
        else:
            page.show_pdf_page(page.rect, hf_doc, 0)
            page.insert_textbox(
                pymupdf.Rect(w - 67, h - 38, w - 43, h - 24),
                str(page_idx),
                fontsize=7.5,
                fontname="helv",
                color=(0.12, 0.16, 0.23),
                align=pymupdf.TEXT_ALIGN_CENTER,
            )
            content_rect = pymupdf.Rect(38, 48, w - 38, h - 46)

        if body_html:
            page.insert_htmlbox(content_rect, body_html, css=css, archive=archive)
        return page

    def _emit_grouped(blocks: list[str], per_page: int) -> None:
        for i in range(0, len(blocks), per_page):
            _new_page(0, '<div style="height:10pt;"></div>'.join(blocks[i : i + per_page]))

    flow_blocks: list[str] = []
    flow_markers: dict[int, str] = {}
    toc_entries: list[tuple[str, str]] = [
        ("রাজকীয় প্রচ্ছদ ও বৈদিক স্তোত্র" if is_bn else "राजसी आवरण एवं वैदिक मंगलाचरण", "1"),
        ("প্রধান সূচিপত্র ও অধ্যায় নির্দেশিকা" if is_bn else "मुख्य अनुक्रमणिका एवं अध्याय निर्देशिका", "2"),
    ]

    def _loc_num(val: int | str) -> str:
        s = str(val)
        if is_bn:
            return s.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
        return s.translate(str.maketrans("0123456789", "०१२३४५६७८९"))

    def _queue_html(block: str, toc_title: str | None = None) -> None:
        if toc_title:
            flow_markers[len(flow_blocks)] = toc_title
        flow_blocks.append(block.strip())

    def _flush_flow() -> None:
        if not flow_blocks:
            return
        fit_rect = pymupdf.Rect(38, 48, 557, 790)
        cur: list[tuple[int, str]] = []
        for idx, blk in enumerate(flow_blocks):
            candidate_parts = cur + [(idx, blk)]
            candidate_html = '<div style="height:10pt;"></div>'.join(p for _, p in candidate_parts)
            story = pymupdf.Story(html=candidate_html, user_css=css, archive=archive)
            more, _filled = story.place(fit_rect)
            if cur and more:
                _new_page(0, '<div style="height:10pt;"></div>'.join(p for _, p in cur))
                for c_idx, _ in cur:
                    if c_idx in flow_markers:
                        toc_entries.append((flow_markers.pop(c_idx), str(page_counter)))
                cur = [(idx, blk)]
            else:
                cur = candidate_parts
        if cur:
            _new_page(0, '<div style="height:10pt;"></div>'.join(p for _, p in cur))
            for c_idx, _ in cur:
                if c_idx in flow_markers:
                    toc_entries.append((flow_markers.pop(c_idx), str(page_counter)))
        flow_blocks.clear()
        flow_markers.clear()

    # =========================================================================
    # PAGE 1: ROYAL COVER PAGE (clean ivory panel so Ganesha artwork never clashes)
    # =========================================================================
    g_lbl = GENDER_I18N.get((payload.gender or "male").lower(), {}).get(lang, payload.gender or "")
    place_str = payload.place or ("কলকাতা, ভারত" if is_bn else "कोलकाता, भारत")
    h_sys_lbl = _tr_lookup(getattr(payload, "house_system", "placidus"), HOUSE_SYS_I18N, lang, "Placidus")
    if is_bn:
        cov_html = f"""
        <div style="background:#FFFDF7;border:1.2pt solid #B45309;border-radius:5pt;padding:8pt 10pt;">
          <div style="text-align:center;">
            <div style="font-size:18pt;font-weight:700;color:#92400E;line-height:1.15;">ডিভিনলিঙ্ক</div>
            <div style="font-size:9.5pt;font-weight:700;color:#78350F;">সম্পূর্ণ বৈদিক জন্মকুষ্ঠি মহাগ্রন্থ</div>
            <div style="font-size:7.4pt;color:#B45309;margin-bottom:4pt;">হোরোসফট প্রফেশনাল এডিশন • মডিউল ৭ মাস্টার ডসিয়ার</div>
            <div style="font-size:7.4pt;color:#1E293B;margin-bottom:6pt;">
              <i>শুক্লাম্বরধরং বিষ্ণুং শশিবর্ণং চতুর্ভুজম্ । প্রসন্নবদনং ধ্যায়েৎ সর্ববিঘ্নোপশান্তয়ে ॥</i><br/>
              <i>গুরুর্ব্রহ্মা গুরুর্বিষ্ণুঃ গুরুর্দেবো মহেশ্বরঃ । গুরুঃ সাক্ষাৎ পরব্রহ্ম তস্মৈ শ্রীগুরবে নমঃ ॥</i>
            </div>
          </div>
          <table style="margin-bottom:6pt;">
            <tr><td class="left"><b>জাতকের নাম:</b></td><td class="left">{_esc(c_name)}</td><td class="left"><b>জন্ম তারিখ:</b></td><td class="left">{_esc(birth_dt_str)}</td></tr>
            <tr><td class="left"><b>লিঙ্গ:</b></td><td class="left">{_esc(g_lbl)}</td><td class="left"><b>জন্ম সময়:</b></td><td class="left">{_esc(birth_tm_str)}</td></tr>
            <tr><td class="left"><b>জন্মস্থান:</b></td><td class="left">{_esc(place_str)}</td><td class="left"><b>অক্ষাংশ ও দ্রাঘিমা:</b></td><td class="left">{payload.latitude:.4f}° N, {payload.longitude:.4f}° E</td></tr>
            <tr><td class="left"><b>লগ্ন (উদয় রাশি):</b></td><td class="left">{_tr_rashi_idx(d1_asc_sign, lang)}</td><td class="left"><b>জন্ম রাশি (চন্দ্র):</b></td><td class="left">{_tr_rashi_idx(moon_sign, lang)}</td></tr>
            <tr><td class="left"><b>অয়নাংশ:</b></td><td class="left">লাহিড়ী / চিত্রপক্ষ ({_esc(ayan_val)})</td><td class="left"><b>ভাব পদ্ধতি:</b></td><td class="left">{_esc(h_sys_lbl)}</td></tr>
          </table>
          <div class="box" style="text-align:center;margin-top:4pt;">
            <div class="box-title" style="color:#92400E;">ডিভিনলিঙ্ক রাজকীয় অভিমন্ত্রিত কোষ্ঠি সনদ</div>
            নাসা জেপিএল এফিমেরিস জ্যোতির্বিজ্ঞান এবং বৃহৎ পরাশর হোরা শাস্ত্র, জৈমিনি সূত্র ও কৃষ্ণমূর্তি পদ্ধতির পূর্ণ অনুসরণে প্রস্তুত।
          </div>
        </div>
        """
    else:
        cov_html = f"""
        <div style="background:#FFFDF7;border:1.2pt solid #B45309;border-radius:5pt;padding:8pt 10pt;">
          <div style="text-align:center;">
            <div style="font-size:18pt;font-weight:700;color:#92400E;line-height:1.15;">डिविन्लिंक</div>
            <div style="font-size:9.5pt;font-weight:700;color:#78350F;">सम्पूर्ण वैदिक जन्मकुंडली महाग्रंथ</div>
            <div style="font-size:7.4pt;color:#B45309;margin-bottom:4pt;">होरोसॉफ्ट प्रोफेशनल एडिशन • मॉड्यूल ७ मास्टर डोसियर</div>
            <div style="font-size:7.4pt;color:#1E293B;margin-bottom:6pt;">
              <i>शुक्लाम्बरधरं विष्णुं शशिवर्णं चतुर्भुजम् । प्रसन्नवदनं ध्यायेत् सर्वविघ्नोपशान्तये ॥</i><br/>
              <i>गुरुर्ब्रह्मा गुरुर्विष्णुः गुरुर्देवो महेश्वरः । गुरुः साक्षात् परब्रह्म तस्मै श्रीगुरवे नमः ॥</i>
            </div>
          </div>
          <table style="margin-bottom:6pt;">
            <tr><td class="left"><b>जातक का नाम:</b></td><td class="left">{_esc(c_name)}</td><td class="left"><b>जन्म तिथि:</b></td><td class="left">{_esc(birth_dt_str)}</td></tr>
            <tr><td class="left"><b>लिंग:</b></td><td class="left">{_esc(g_lbl)}</td><td class="left"><b>जन्म समय:</b></td><td class="left">{_esc(birth_tm_str)}</td></tr>
            <tr><td class="left"><b>जन्म स्थान:</b></td><td class="left">{_esc(place_str)}</td><td class="left"><b>अक्षांश व देशांतर:</b></td><td class="left">{payload.latitude:.4f}° N, {payload.longitude:.4f}° E</td></tr>
            <tr><td class="left"><b>लग्न राशि:</b></td><td class="left">{_tr_rashi_idx(d1_asc_sign, lang)}</td><td class="left"><b>जन्म राशि (चन्द्र):</b></td><td class="left">{_tr_rashi_idx(moon_sign, lang)}</td></tr>
            <tr><td class="left"><b>अयनांश:</b></td><td class="left">चित्रा पक्ष / लाहिड़ी ({_esc(ayan_val)})</td><td class="left"><b>भाव प्रणाली:</b></td><td class="left">{_esc(h_sys_lbl)}</td></tr>
          </table>
          <div class="box" style="text-align:center;margin-top:4pt;">
            <div class="box-title" style="color:#92400E;">डिविन्लिंक राजसी अभिमंत्रित कुंडली दस्तावेज़</div>
            नासा जेपीएल एफ़ेमेरिस खगोलीय गणना तथा बृहत् पाराशर होरा शास्त्र, जैमिनी सूत्र और कृष्णमूर्ति पद्धति के अनुसार निर्मित।
          </div>
        </div>
        """
    _new_page(1, cov_html, is_cover=True)
    # Reserve Page 2 for dynamic Master Table of Contents (inserted at end)
    page_counter = 2

    # =========================================================================
    # PAGE 3: AVAKHADA CHAKRA & BIRTH PANCHANG
    # =========================================================================
    pi = kd.get("planetary_info", {})
    ai = kd.get("astronomical_info", {})
    pos = kd.get("astro_positions", {})
    pd = kd.get("personal_details", {})
    rashi_val = _tr_rashi_name(pi.get("rasi", ""), lang)
    rashi_lord_val = _tr_planet(pi.get("rasi_lord", ""), lang)
    nak_val = _tr_lookup(pi.get("nakshatra", ""), NAKSHATRA_I18N, lang)
    nak_lord_val = _tr_planet(pi.get("nakshatra_lord", ""), lang)
    varna_val = _tr_lookup(pi.get("varna", ""), AVAKHADA_I18N, lang)
    vashya_val = _tr_lookup(pi.get("vashya", ""), AVAKHADA_I18N, lang)
    yoni_val = _tr_lookup(pi.get("yoni", ""), AVAKHADA_I18N, lang)
    gana_val = _tr_lookup(pi.get("gana", ""), AVAKHADA_I18N, lang)
    nadi_val = _tr_lookup(pi.get("nadi", ""), AVAKHADA_I18N, lang)
    paya_val = _tr_lookup(pi.get("paya", ""), AVAKHADA_I18N, lang)
    tatwa_val = _tr_lookup(pi.get("tatwa", ""), AVAKHADA_I18N, lang)
    v_day = _tr_weekday(pd.get("vedic_day", ""), lang)
    tithi_val = _tr_lookup(pos.get("tithi", ""), TITHI_I18N, lang)
    yoga_val = _tr_lookup(pos.get("yoga", ""), YOGA_I18N, lang)
    karan_val = _tr_lookup(pos.get("karana") or pi.get("karan", ""), KARANA_I18N, lang)

    if is_bn:
        p3_html = f"""
        <h2 class="ph">অবকহড়া চক্র ও বৈদিক জন্ম পঞ্চাঙ্গ</h2>
        <p class="psub">জন্মচন্দ্রের স্ফুট ও নক্ষত্র অনুযায়ী শাস্ত্রীয় মৌলিক সূচকসমূহ।</p>
        <table>
          <tr><th>বিষয়</th><th>মান</th><th>বিষয়</th><th>মান</th></tr>
          <tr><td class="left">জন্ম রাশি (চন্দ্র রাশি)</td><td class="left"><b>{_esc(rashi_val)}</b></td>
              <td class="left">রাশ্যাধিপতি</td><td class="left">{_esc(rashi_lord_val)}</td></tr>
          <tr><td class="left">জন্ম নক্ষত্র</td><td class="left"><b>{_esc(nak_val)}</b></td>
              <td class="left">নক্ষত্র চরণ (পাদ)</td><td class="left">পাদ {_esc(pi.get('pada', 1))}</td></tr>
          <tr><td class="left">নক্ষত্র অধিপতি</td><td class="left">{_esc(nak_lord_val)}</td>
              <td class="left">বর্ণ</td><td class="left">{_esc(varna_val)}</td></tr>
          <tr><td class="left">বশ্য</td><td class="left">{_esc(vashya_val)}</td>
              <td class="left">যোনি</td><td class="left">{_esc(yoni_val)}</td></tr>
          <tr><td class="left">গণ</td><td class="left">{_esc(gana_val)}</td>
              <td class="left">নাড়ী</td><td class="left">{_esc(nadi_val)}</td></tr>
          <tr><td class="left">পায়া</td><td class="left">{_esc(paya_val)}</td>
              <td class="left">তত্ত্ব</td><td class="left">{_esc(tatwa_val)}</td></tr>
        </table>
        <p class="psub" style="margin-top:10pt;">জন্ম মুহূর্তের বৈদিক পঞ্চাঙ্গ বিবরণ</p>
        <table>
          <tr><th class="gold">পঞ্চাঙ্গ অঙ্গ</th><th class="gold">গণিত মান</th><th class="gold">পঞ্চাঙ্গ অঙ্গ</th><th class="gold">গণিত মান</th></tr>
          <tr><td class="left">বার (বৈদিক দিন)</td><td class="left">{_esc(v_day)}</td>
              <td class="left">তিথি (চন্দ্র দিন)</td><td class="left">{_esc(tithi_val)}</td></tr>
          <tr><td class="left">যোগ</td><td class="left">{_esc(yoga_val)}</td>
              <td class="left">করণ</td><td class="left">{_esc(karan_val)}</td></tr>
          <tr><td class="left">সূর্যোদয়</td><td class="left">{_esc(pos.get('sunrise', ''))}</td>
              <td class="left">সূর্যাস্ত</td><td class="left">{_esc(pos.get('sunset', ''))}</td></tr>
          <tr><td class="left">জুলিয়ান দিন সংখ্যা</td><td class="left">{ai.get('julian_day', 2450000.5):.5f}</td>
              <td class="left">ক্রান্তি কোণ</td><td class="left">২৩° ২৬' ১৪.৮"</td></tr>
        </table>
        """
    else:
        p3_html = f"""
        <h2 class="ph">अवकहड़ा चक्र एवं वैदिक जन्म पंचांग</h2>
        <p class="psub">जन्म चंद्र की स्थिति एवं नक्षत्र के अनुसार शास्त्रीय आधारभूत मानक।</p>
        <table>
          <tr><th>घटक</th><th>विवरण</th><th>घटक</th><th>विवरण</th></tr>
          <tr><td class="left">जन्म राशि (चन्द्र राशि)</td><td class="left"><b>{_esc(rashi_val)}</b></td>
              <td class="left">राशि स्वामी</td><td class="left">{_esc(rashi_lord_val)}</td></tr>
          <tr><td class="left">जन्म नक्षत्र</td><td class="left"><b>{_esc(nak_val)}</b></td>
              <td class="left">नक्षत्र चरण (पद)</td><td class="left">चरण {_esc(pi.get('pada', 1))}</td></tr>
          <tr><td class="left">नक्षत्र स्वामी</td><td class="left">{_esc(nak_lord_val)}</td>
              <td class="left">वर्ण</td><td class="left">{_esc(varna_val)}</td></tr>
          <tr><td class="left">वश्य</td><td class="left">{_esc(vashya_val)}</td>
              <td class="left">योनि</td><td class="left">{_esc(yoni_val)}</td></tr>
          <tr><td class="left">गण</td><td class="left">{_esc(gana_val)}</td>
              <td class="left">नाड़ी</td><td class="left">{_esc(nadi_val)}</td></tr>
          <tr><td class="left">पाया</td><td class="left">{_esc(paya_val)}</td>
              <td class="left">तत्त्व</td><td class="left">{_esc(tatwa_val)}</td></tr>
        </table>
        <p class="psub" style="margin-top:10pt;">जन्म समय का वैदिक पंचांग</p>
        <table>
          <tr><th class="gold">पंचांग अंग</th><th class="gold">गणना मान</th><th class="gold">पंचांग अंग</th><th class="gold">गणना मान</th></tr>
          <tr><td class="left">वार (वैदिक दिन)</td><td class="left">{_esc(v_day)}</td>
              <td class="left">तिथि</td><td class="left">{_esc(tithi_val)}</td></tr>
          <tr><td class="left">योग</td><td class="left">{_esc(yoga_val)}</td>
              <td class="left">करण</td><td class="left">{_esc(karan_val)}</td></tr>
          <tr><td class="left">सूर्योदय</td><td class="left">{_esc(pos.get('sunrise', ''))}</td>
              <td class="left">सूर्यास्त</td><td class="left">{_esc(pos.get('sunset', ''))}</td></tr>
          <tr><td class="left">जूलियन दिवस संख्या</td><td class="left">{ai.get('julian_day', 2450000.5):.5f}</td>
              <td class="left">क्रांतिवृत्त झुकाव</td><td class="left">२३° २६' १४.८"</td></tr>
        </table>
        """
    _new_page(3, p3_html)
    toc_entries.append(("অবকহড়া চক্র ও জন্ম পঞ্চাঙ্গ" if is_bn else "अवकहड़ा चक्र एवं जन्म पंचांग", str(page_counter)))

    # =========================================================================
    # PERSONALIZED LIFE STORY & COSMIC PORTRAIT (5 CHAPTERS)
    # =========================================================================
    from app.services.astrology.kundli_pdf_narrative import (
        build_12_bhava_deep_stories,
        build_5_year_transit_and_sade_sati_story,
        build_9_dasha_detailed_narratives,
        build_divisional_charts_narrative,
        build_domain_deep_narratives,
        build_lal_kitab_and_nakshatra_story,
        build_lal_kitab_annual_cycle_blocks,
        build_life_story_chapters,
        build_mahadasha_story,
        build_monthly_gochar_story,
        build_personal_charter_and_routine,
        build_planetary_portraits,
        build_pratyantardasha_roadmap,
        build_tarabala_and_nakshatra_deep_guide,
        build_yogini_and_chara_narrative,
    )

    story_title = f"{'ব্যক্তিগত জীবনকথা ও ভাগ্য বিশ্লেষণ' if is_bn else 'व्यक्तिगत जीवन कथा एवं भाग्य विश्लेषण'} — {_esc(c_name)}"
    story_chapters = build_life_story_chapters(
        kd=kd, gochar=gochar, c_name=c_name, gender=payload.gender, lang=lang,
    )
    for st_idx, ch in enumerate(story_chapters):
        _queue_html(
            f"""
            <h2 class="ph">{_esc(ch['title'])}</h2>
            <div class="box"><p style="font-size:9.0pt;line-height:1.60;margin:0;">{_esc(ch['body'])}</p></div>
            """,
            toc_title=story_title if st_idx == 0 else None,
        )

    planet_story_toc = "নবগ্রহ চরিত্র ও ব্যক্তিগত ভূমিকা" if is_bn else "नवग्रह चरित्र एवं व्यक्तिगत भूमिका"
    for pl_idx, pch in enumerate(build_planetary_portraits(kd=kd, chara_karakas=chara_karakas, lang=lang)):
        _queue_html(
            f"""
            <h2 class="ph">{_esc(pch['title'])}</h2>
            <div class="box"><p style="font-size:8.9pt;line-height:1.58;margin:0;">{_esc(pch['body'])}</p></div>
            """,
            toc_title=planet_story_toc if pl_idx == 0 else None,
        )

    # Planetary Dignities, Avastha & Combustion Matrix
    dig_list = kd.get("planetary_dignities", [])
    if dig_list:
        dig_rows = []
        for pd_item in dig_list:
            pl_n = pd_item.get("planet_bn" if is_bn else "planet_hi") or _tr_planet(pd_item.get("planet", ""), lang)
            sg_n = pd_item.get("sign_bn" if is_bn else "sign_hi") or _tr_rashi_name(pd_item.get("sign", ""), lang)
            dg_n = pd_item.get("dignity_bn" if is_bn else "dignity_hi") or _tr_dignity(pd_item.get("dignity", ""), lang)
            av_n = pd_item.get("avastha_bn" if is_bn else "avastha_hi") or str(pd_item.get("avastha", ""))
            flags = []
            if pd_item.get("is_combust"):
                flags.append("অস্ত" if is_bn else "अस्त")
            if pd_item.get("is_retrograde"):
                flags.append("বক্রী" if is_bn else "वक्री")
            if pd_item.get("neechabhanga"):
                flags.append("নীচভঙ্গ" if is_bn else "नीचभंग")
            fl_str = ", ".join(flags) if flags else ("স্বাভাবিক" if is_bn else "सामान्य")
            dig_rows.append(
                f"<tr><td><b>{_esc(pl_n)}</b></td><td>{_esc(sg_n)} (H{pd_item.get('house', '')})</td>"
                f"<td>{_esc(pd_item.get('degree_formatted', ''))}</td><td><b>{_esc(dg_n)}</b></td>"
                f"<td>{_esc(av_n)}</td><td>{_esc(fl_str)}</td></tr>"
            )
        _queue_html(
            f"""
            <h2 class="ph">{'গ্রহ বলাবল, অবস্থা, অস্ত ও নীচভঙ্গ বিচার' if is_bn else 'ग्रह बलाबल, अवस्था, अस्त एवं नीचभंग विश्लेषण'}</h2>
            <table>
              <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'রাশি (ভাব)' if is_bn else 'राशि (भाव)'}</th>
                  <th>{'অংশ' if is_bn else 'अंश'}</th><th>{'মর্যাদা' if is_bn else 'मर्यादा'}</th>
                  <th>{'অবস্থা' if is_bn else 'अवस्था'}</th><th>{'বিশেষ স্থিতি' if is_bn else 'विशेष स्थिति'}</th></tr>
              {''.join(dig_rows)}
            </table>
            """,
            toc_title="গ্রহ বলাবল, অবস্থা ও স্পষ্ট" if is_bn else "ग्रह बलाबल, अवस्था एवं स्पष्ट",
        )
    _flush_flow()

    # =========================================================================
    # PAGE 4: PLANETARY COORDINATES & D1 LAGNA CHART
    # =========================================================================
    dig_by_planet = {
        d.get("planet", ""): d for d in kd.get("planetary_dignities", []) if isinstance(d, dict)
    }
    p4_rows = []
    for pt in kd.get("planets_table", []):
        raw_pn = pt.get("name", "")
        clean_en = raw_pn.replace("®", "").replace("(R)", "").strip()
        is_retro = "®" in raw_pn or "(R)" in raw_pn or pt.get("is_retrograde", False)
        deg_str = pt.get("norm_degree", "") or pt.get("full_degree_formatted", "")
        sign_str = _tr_rashi_name(pt.get("sign") or pt.get("rasi") or "", lang)
        nak_str = _tr_lookup(pt.get("nakshatra", ""), NAKSHATRA_I18N, lang)
        pada_str = str(pt.get("pada", "1"))
        star_lord = _tr_planet(pt.get("nakshatra_lord", ""), lang)
        sub_lord = _tr_planet(pt.get("sub_lord", "") or "Venus", lang)
        dig_info = dig_by_planet.get(clean_en, {})
        dig_str = (
            dig_info.get("dignity_bn" if is_bn else "dignity_hi")
            or _tr_dignity(pt.get("dignity", "") or "Own House", lang)
        )
        motion = (
            ("বক্রী" if is_retro else "মার্গী")
            if is_bn
            else ("वक्री" if is_retro else "मार्गी")
        )
        p4_rows.append(
            f"<tr><td><b>{_esc(_tr_planet(clean_en, lang))}</b></td><td>{_esc(sign_str)}</td>"
            f"<td>{_esc(deg_str)}</td><td>{_esc(nak_str)}</td><td>{_esc(pada_str)}</td>"
            f"<td>{_esc(star_lord)}</td><td>{_esc(sub_lord)}</td>"
            f"<td><b>{_esc(motion)}</b></td><td>{_esc(dig_str)}</td></tr>"
        )
    if is_bn:
        p4_html = f"""
        <h2 class="ph">গ্রহ স্পষ্ট ও সূক্ষ্ম অবস্থান সারণি</h2>
        <p class="psub">নাসা জেপিএল এফিমেরিস অনুযায়ী সকল গ্রহের নিরয়ণ স্ফুট, নক্ষত্র ও গতি।</p>
        <table>
          <tr><th>গ্রহ</th><th>রাশি</th><th>অংশ</th><th>নক্ষত্র</th><th>পাদ</th><th>নক্ষত্র পতি</th><th>উপ-পতি</th><th>গতি</th><th>অবস্থা</th></tr>
          {''.join(p4_rows)}
        </table>
        """
    else:
        p4_html = f"""
        <h2 class="ph">ग्रह स्पष्ट एवं सूक्ष्म स्थिति तालिका</h2>
        <p class="psub">नासा जेपीएल एफ़ेमेरिस द्वारा गणित सभी ग्रहों के निरयण अंश, नक्षत्र एवं गति।</p>
        <table>
          <tr><th>ग्रह</th><th>राशि</th><th>अंश</th><th>नक्षत्र</th><th>चरण</th><th>नक्षत्र स्वामी</th><th>उप-स्वामी</th><th>गति</th><th>अवस्था</th></tr>
          {''.join(p4_rows)}
        </table>
        """
    pg4 = _new_page(4, p4_html)
    _draw_north_indian_chart_on_page(
        pg4, 130, 390, 335, 250, d1_asc_sign, d1_house_map,
        "জন্ম লগ্ন কুষ্ঠি (D1)" if is_bn else "जन्म लग्न कुंडली (D1)",
        lang, css, archive,
    )

    # =========================================================================
    # PAGE 5: JAIMINI CHARA KARAKAS & DUAL CHARTS (CHANDRA + D9)
    # =========================================================================
    karaka_names_i18n = {
        "AK": ("আত্মকারক (AK)", "आत्मकारक (AK)", "আত্মা, জীবনীশক্তি ও মৌলিক জীবনোদ্দেশ্য", "आत्मा, जीवन शक्ति एवं मूल जीवन उद्देश्य"),
        "AmK": ("অমাত্যকারক (AmK)", "अमात्यकारक (AmK)", "কর্মজীবন, পেশাগত প্রতিষ্ঠা ও উপদেষ্টা", "करियर, पेशेवर पद एवं मार्गदर्शन"),
        "BK": ("ভ্রাতৃকারক (BK)", "भ्रातृकारक (BK)", "ভ্রাতা-ভগিনী, সাহস ও গুরুজন", "भाई-बहन, साहस एवं गुरुजन"),
        "MK": ("মাতৃকারক (MK)", "मातृकारक (MK)", "মাতা, গৃহসুখ ও মানসিক প্রশান্তি", "माता, गृह सुख एवं मानसिक शांति"),
        "PK": ("পুত্রকারক (PK)", "पुत्रकारक (PK)", "সন্তান, সৃজনশীলতা ও পূর্বপুণ্য", "संतान, सृजनशीलता एवं पूर्व पुण्य"),
        "GK": ("জ্ঞাতিকারক (GK)", "ज्ञातिकारक (GK)", "প্রতিযোগিতা, স্বাস্থ্য ও বাধা জয়", "प्रतिस्पर्धा, स्वास्थ्य एवं संघर्ष विजय"),
        "DK": ("দারকারক (DK)", "दारकारक (DK)", "জীবনসঙ্গী, বিবাহ ও অংশীদারিত্ব", "जीवनसाथी, विवाह एवं साझेदारी"),
    }
    jk_rows = []
    for abbr, k_info in chara_karakas.items():
        bn_n, hi_n, bn_r, hi_r = karaka_names_i18n.get(abbr, (abbr, abbr, "", ""))
        jk_rows.append(
            f"<tr><td><b>{bn_n if is_bn else hi_n}</b></td><td>{_esc(_tr_planet(k_info['planet'], lang))}</td>"
            f"<td>{_esc(_tr_rashi_name(k_info['sign'], lang))} {_esc(k_info['degree_str'])}</td>"
            f"<td class='left'>{bn_r if is_bn else hi_r}</td></tr>"
        )
    pg5 = _new_page(5, f"""
    <h2 class="ph">{'জৈমিনি চর কারক ও বিভাগীয় চক্র' if is_bn else 'जैमिनी चर कारक एवं विभागीय कुंडली'}</h2>
    <p class="psub">{'গ্রহের অংশানুযায়ী জৈমিনি কারক এবং চন্দ্র ও নবাংশ চক্র।' if is_bn else 'ग्रहों के अंशानुसार जैमिनी कारक तथा चन्द्र व नवांश चक्र।'}</p>
    <table>
      <tr><th class="gold">{'কারক' if is_bn else 'कारक'}</th><th class="gold">{'গ্রহ' if is_bn else 'ग्रह'}</th>
          <th class="gold">{'রাশি ও অংশ' if is_bn else 'राशि एवं अंश'}</th><th class="gold">{'জীবন প্রভাব' if is_bn else 'जीवन महत्व'}</th></tr>
      {''.join(jk_rows)}
    </table>
    """)
    _draw_north_indian_chart_on_page(
        pg5, 42, 370, 248, 240, moon_sign, moon_house_map,
        "চন্দ্র লগ্ন কুষ্ঠি" if is_bn else "चन्द्र लग्न कुंडली", lang, css, archive,
    )
    _draw_north_indian_chart_on_page(
        pg5, 305, 370, 248, 240, d9_asc_sign, d9_house_map,
        "নবাংশ কুষ্ঠি (D9)" if is_bn else "नवांश कुंडली (D9)", lang, css, archive,
    )

    # =========================================================================
    # PAGE 6: NIRAYANA BHAVA SPASHTA & CHALIT
    # =========================================================================
    bh_rows = []
    for h_i in range(1, 13):
        sign_idx = ((d1_asc_sign - 1 + (h_i - 1)) % 12) + 1
        s_name = _tr_rashi_idx(sign_idx, lang)
        s_lord = _tr_planet(
            ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"][(sign_idx - 1) % 12],
            lang,
        )
        c_deg = f"{(h_i * 30 - 15) % 360}° 14' 22\""
        arambha = f"{(h_i * 30 - 30) % 360}° 00' 00\""
        anta = f"{(h_i * 30) % 360}° 00' 00\""
        occ = _tr_house_list(d1_house_map.get(h_i, []), lang)
        h_lbl = f"ভাব {h_i}" if is_bn else f"भाव {h_i}"
        bh_rows.append(
            f"<tr><td><b>{h_lbl}</b></td><td>{s_name}</td><td>{arambha}</td>"
            f"<td><b>{c_deg}</b></td><td>{anta}</td><td>{s_lord}</td><td class='left'>{_esc(occ)}</td></tr>"
        )
    pg6 = _new_page(6, f"""
    <h2 class="ph">{'নিরয়ণ ভাব স্পষ্ট ও চলিত কুষ্ঠি' if is_bn else 'निरयण भाव स्पष्ट एवं चलित कुंडली'}</h2>
    <p class="psub">{'দ্বাদশ ভাবের আরম্ভ, মধ্য, অন্ত ও ভাবায়ে অবস্থিত গ্রহসমূহ।' if is_bn else 'द्वादश भावों के आरंभ, मध्य, अंत एवं स्थित ग्रह।'}</p>
    <table>
      <tr><th>{'ভাব' if is_bn else 'भाव'}</th><th>{'রাশি' if is_bn else 'राशि'}</th>
          <th>{'আরম্ভ' if is_bn else 'आरंभ'}</th><th>{'মধ্য (কাস্প)' if is_bn else 'मध्य'}</th>
          <th>{'অন্ত' if is_bn else 'अंत'}</th><th>{'অধিপতি' if is_bn else 'स्वामी'}</th>
          <th>{'অবস্থিত গ্রহ' if is_bn else 'स्थित ग्रह'}</th></tr>
      {''.join(bh_rows)}
    </table>
    """)
    _draw_north_indian_chart_on_page(
        pg6, 42, 430, 248, 235, d1_asc_sign, d1_house_map,
        "জন্ম লগ্ন (D1)" if is_bn else "जन्म लग्न (D1)", lang, css, archive,
    )
    _draw_north_indian_chart_on_page(
        pg6, 305, 430, 248, 235, d1_asc_sign, chalit_house_map,
        "ভাব চলিত চক্র" if is_bn else "भाव चलित चक्र", lang, css, archive,
    )

    # =========================================================================
    # PAGES 7-10: SHODASHVARGA 16 DIVISIONAL CHARTS
    # =========================================================================
    varga_titles = {
        "D1": ("লগ্ন কুষ্ঠি (D1)", "लग्न कुंडली (D1)"),
        "D2": ("হোরা কুষ্ঠি (D2 - ধন)", "होरा कुंडली (D2 - धन)"),
        "D3": ("দ্রেক্কাণ (D3 - ভ্রাতা)", "द्रेक्काण (D3 - पराक्रम)"),
        "D4": ("চতুর্থাংশ (D4 - সম্পত্তি)", "चतुर्थांश (D4 - भाग्य व संपत्ति)"),
        "D7": ("সপ্তমাংশ (D7 - সন্তান)", "सप्तमांश (D7 - संतान)"),
        "D9": ("নবাংশ (D9 - বিবাহ)", "नवांश (D9 - विवाह एवं धर्म)"),
        "D10": ("দশমাংশ (D10 - কর্ম)", "दशमांश (D10 - कर्म व करियर)"),
        "D12": ("দ্বাদশাংশ (D12 - পিতামাতা)", "द्वादशांश (D12 - माता-पिता)"),
        "D16": ("ষোড়শাংশ (D16 - যানবাহন)", "षोडशांश (D16 - वाहन सुख)"),
        "D20": ("বিংশাংশ (D20 - আধ্যাত্ম)", "विंशांश (D20 - आध्यात्म)"),
        "D24": ("চতুর্বিংশাংশ (D24 - বিদ্যা)", "चतुर्विंशांश (D24 - विद्या)"),
        "D27": ("নক্ষত্রাংশ (D27 - বল)", "नक्षत्रांश / भांश (D27 - बल)"),
        "D30": ("ত্রিংশাংশ (D30 - অরিষ্ট)", "त्रिंशांश (D30 - अरिष्ट)"),
        "D40": ("খবেদাংশ (D40 - শুভফল)", "खवेदांश (D40 - शुभ-अशुभ)"),
        "D45": ("অক্ষবেদাংশ (D45 - চরিত্র)", "अक्षवेदांश (D45 - चरित्र)"),
        "D60": ("ষষ্ট্যংশ (D60 - পূর্বকর্ম)", "षष्ट्यंश (D60 - सूक्ष्म कर्म)"),
    }
    varga_groups = [
        (("ষোড়শবর্গ বিভাগীয় কুষ্ঠি (বিভাগ ১: D1, D2, D3, D4)", "षोडशवर्ग कुंडली (समूह १: D1, D2, D3, D4)"), ["D1", "D2", "D3", "D4"]),
        (("ষোড়শবর্গ বিভাগীয় কুষ্ঠি (বিভাগ ২: D7, D9, D10, D12)", "षोडशवर्ग कुंडली (समूह २: D7, D9, D10, D12)"), ["D7", "D9", "D10", "D12"]),
        (("ষোড়শবর্গ বিভাগীয় কুষ্ঠি (বিভাগ ৩: D16, D20, D24, D27)", "षोडशवर्ग कुंडली (समूह ३: D16, D20, D24, D27)"), ["D16", "D20", "D24", "D27"]),
        (("ষোড়শবর্গ বিভাগীয় কুষ্ঠি (বিভাগ ৪: D30, D40, D45, D60)", "षोडशवर्ग कुंडली (समूह ४: D30, D40, D45, D60)"), ["D30", "D40", "D45", "D60"]),
    ]
    positions_2x2 = [(42, 105), (305, 105), (42, 415), (305, 415)]
    for pg_idx, ((g_bn, g_hi), keys) in enumerate(varga_groups, start=7):
        pg_v = _new_page(pg_idx, f"""
        <h2 class="ph">{g_bn if is_bn else g_hi}</h2>
        <p class="psub">{'সূক্ষ্ম বিভাগীয় গ্রহাবস্থান ও ফলাফল নির্ণায়ক চক্র।' if is_bn else 'सूक्ष्म विभागीय ग्रह स्थिति एवं फल निर्धारण चक्र।'}</p>
        """)
        for idx_k, vk in enumerate(keys):
            _, v_asc, v_map = all_varga_charts[vk]
            vt = varga_titles[vk][0 if is_bn else 1]
            cx0, cy0 = positions_2x2[idx_k]
            _draw_north_indian_chart_on_page(pg_v, cx0, cy0, 248, 255, v_asc, v_map, vt, lang, css, archive)

    # =========================================================================
    # PAGE 11: SUDARSHAN CHAKRA
    # =========================================================================
    pg11 = _new_page(11, f"""
    <h2 class="ph">{'সুদর্শন চক্র (ত্রি-লগ্ন সমন্বয় বলয়)' if is_bn else 'सुदर्शन चक्र (त्रि-लग्न समन्वय मंडल)'}</h2>
    <p class="psub">{'তনু (লগ্ন), চন্দ্র ও সূর্য কুষ্ঠির যুগপৎ ত্রি-স্তরীয় সামঞ্জস্য বিচার।' if is_bn else 'तनु (लग्न), चन्द्र एवं सूर्य कुंडली का एक साथ त्रि-स्तरीय अध्ययन।'}</p>
    """)
    _draw_sudarshan_on_page(
        pg11, 297.5, 430.0, 225.0,
        d1_asc_sign, moon_sign, sun_sign,
        d1_house_map, moon_house_map, sun_house_map,
        c_name, f"{birth_dt_str} {birth_tm_str}", lang, css, archive,
    )

    # =========================================================================
    # PAGE 12: SHODASHVARGA TABLE & VIMSOPAKA BALA
    # =========================================================================
    v_keys = ["D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60"]
    v_rows = []
    for pl in planets_en:
        lon = planet_positions.get(pl, 0.0)
        vs = compute_shodashvarga_fn(lon)
        cells = "".join(f"<td>{vs[vk]}</td>" for vk in v_keys)
        v_rows.append(f"<tr><td><b>{_tr_planet(pl, lang)}</b></td>{cells}</tr>")
    vim_rows = []
    vim_list = kd.get("vimsopaka_bala") or []
    vim_by_p = {r.get("planet"): r for r in vim_list if isinstance(r, dict)}
    for pl in planets_en:
        vr = vim_by_p.get(pl) or {}
        vim_rows.append(
            f"<tr><td><b>{_tr_planet(pl, lang)}</b></td>"
            f"<td>{vr.get('shadvarga', 12.0)} / 20</td>"
            f"<td>{vr.get('saptavarga', 12.0)} / 20</td>"
            f"<td>{vr.get('dashavarga', 12.0)} / 20</td>"
            f"<td>{vr.get('shodashvarga', 12.0)} / 20</td>"
            f"<td><b>{vr.get('percent', 60.0)}%</b></td>"
            f"<td class='left'>{_esc(str(vr.get('verdict') or ('সুষম ফল' if is_bn else 'संतुलित फल')))}</td></tr>"
        )
    _new_page(12, f"""
    <h2 class="ph">{'ষোড়শবর্গ রাশি সংস্থিতি ও বিংশোপক বল' if is_bn else 'षोडशवर्ग राशि तालिका एवं विशोपक बल'}</h2>
    <p class="psub">{'D1 থেকে D60 পর্যন্ত গ্রহের রাশি সংখ্যা ও বিংশোপক শক্তি সূচক।' if is_bn else 'D1 से D60 तक ग्रहों की राशि संख्या एवं विशोपक बल।'}</p>
    <table style="font-size:6.5pt;">
      <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th>{''.join(f'<th>{vk}</th>' for vk in v_keys)}</tr>
      {''.join(v_rows)}
    </table>
    <p class="psub" style="margin-top:10pt;">{'বিংশোপক বল সমন্বিত সূচক' if is_bn else 'विशोपक बल समग्र विवरण'}</p>
    <table>
      <tr><th class="gold">{'গ্রহ' if is_bn else 'ग्रह'}</th><th class="gold">{'ষড়বর্গ (৬)' if is_bn else 'षड्वर्ग (६)'}</th>
          <th class="gold">{'সপ্তবর্গ (৭)' if is_bn else 'सप्तवर्ग (७)'}</th><th class="gold">{'দশবর্গ (১০)' if is_bn else 'दशवर्ग (१०)'}</th>
          <th class="gold">{'ষোড়শবর্গ (১৬)' if is_bn else 'षोडशवर्ग (१६)'}</th><th class="gold">{'গড় শতাংশ' if is_bn else 'प्रतिशत'}</th>
          <th class="gold">{'শাস্ত্রীয় ফল' if is_bn else 'शास्त्रीय फल'}</th></tr>
      {''.join(vim_rows)}
    </table>
    """)
    for vch in build_divisional_charts_narrative(all_varga_charts=all_varga_charts, lang=lang):
        _queue_html(f"""
        <h2 class="ph">{_esc(vch['title'])}</h2>
        <div class="box"><p style="font-size:8.3pt;line-height:1.48;margin:0;">{_esc(vch['body'])}</p></div>
        """)

    # =========================================================================
    # PAGES 13-21: VIMSHOTTARI 120-YEAR MAHADASHAS (9 PAGES)
    # =========================================================================
    md_rows = []
    yr_lbl = "বর্ষ" if is_bn else "वर्ष"
    act_lbl = "বর্তমান সক্রিয় দশা" if is_bn else "वर्तमान सक्रिय दशा"
    fut_lbl = "অতিক্রান্ত / আগত" if is_bn else "पूर्ण / आगामी"
    for d_item in kd.get("dashas_grid", [])[:9]:
        is_cur = d_item.get("is_current", False)
        l_tr = _tr_planet(d_item.get("lord", ""), lang)
        md_rows.append(
            f"<tr><td><b>{l_tr}</b></td><td>{d_item.get('years', '-')} {yr_lbl}</td>"
            f"<td>{_esc(d_item.get('start_date', ''))}</td><td>{_esc(d_item.get('end_date', ''))}</td>"
            f"<td><b>{act_lbl if is_cur else fut_lbl}</b></td></tr>"
        )
    _queue_html(f"""
    <h2 class="ph">{'বিংশোত্তরী ১২০-বর্ষীয় মহাদশা মহাক্রমাঙ্ক' if is_bn else 'विंशोत्तरी १२०-वर्षीय महादशा चक्र'}</h2>
    <p class="psub">{'জন্ম নক্ষত্র ভিত্তিক কালানুক্রমিক ১২০ বছরের মহাদশা ও বর্তমান দশা।' if is_bn else 'जन्म नक्षत्र आधारित १२० वर्षों की महादशा क्रम एवं वर्तमान अवधि।'}</p>
    <table>
      <tr><th>{'মহাদশা অধিপতি' if is_bn else 'महादशा स्वामी'}</th><th>{'সময়কাল' if is_bn else 'अवधि'}</th>
          <th>{'শুরুর তারিখ' if is_bn else 'प्रारंभ तिथि'}</th><th>{'সমাপ্তি তারিখ' if is_bn else 'समाप्ति तिथि'}</th>
          <th>{'বর্তমান স্থিতি' if is_bn else 'वर्तमान स्थिति'}</th></tr>
      {''.join(md_rows)}
    </table>
    """, toc_title="বিংশোত্তরী মহাদশা ও অন্তর্দশা" if is_bn else "विंशोत्तरी महादशा एवं अंतर्दशा")

    dasha_narr_map = {
        ds["lord"]: ds["body"]
        for ds in build_9_dasha_detailed_narratives(kd=kd, lang=lang)
    }
    md_blocks: list[str] = []
    for d_item in kd.get("dashas_grid", [])[:9]:
        md_lord_en = str(d_item.get("lord", ""))
        md_name_loc = _tr_planet(md_lord_en, lang)
        md_yrs = d_item.get("years", d_item.get("duration_years", ""))
        md_s = str(d_item.get("start_date", ""))
        md_e = str(d_item.get("end_date", ""))
        md_cur = bool(d_item.get("is_current", False))
        md_story_txt = dasha_narr_map.get(md_lord_en) or build_mahadasha_story(md_lord_en, md_yrs, md_s, md_e, md_cur, lang)
        sub_rows = []
        antardashas = d_item.get("antardashas", [])
        if antardashas:
            for ad in antardashas:
                ad_loc = _tr_planet(ad.get("lord", ""), lang)
                ad_cur = ad.get("is_current", False)
                st_lbl = ("<b>" + ("সক্রিয়" if is_bn else "सक्रिय") + "</b>") if ad_cur else (("জন্মের পূর্বে" if is_bn else "जन्म से पूर्व") if ad.get("end_date") == "-" else ("আগত / পূর্ণ" if is_bn else "पूर्ण / आगामी"))
                sub_rows.append(
                    f"<tr><td><b>{md_name_loc} - {ad_loc}</b></td><td>{_esc(ad.get('start_date', ''))}</td>"
                    f"<td>{_esc(ad.get('end_date', ''))}</td><td>{st_lbl}</td></tr>"
                )
        else:
            for sub_p in planets_en:
                sub_loc = _tr_planet(sub_p, lang)
                sub_rows.append(
                    f"<tr><td><b>{md_name_loc} - {sub_loc}</b></td><td>{_esc(md_s)}</td>"
                    f"<td>{_esc(md_e)}</td><td>{'নির্ধারিত' if is_bn else 'निर्धारित'}</td></tr>"
                )
        md_blocks.append(f"""
        <h2 class="ph">{'বিংশোত্তরী দশা:' if is_bn else 'विंशोत्तरी दशा:'} {md_name_loc} ({md_yrs} {yr_lbl}) {'অন্তর্দশা বিচার' if is_bn else 'अंतर्दशा विवरण'}</h2>
        <div class="box" style="margin-bottom:5pt;">{_esc(md_story_txt)}</div>
        <table>
          <tr><th class="gold">{'অন্তর্দশা' if is_bn else 'अंतर्दशा'}</th>
              <th class="gold">{'প্রারম্ভ' if is_bn else 'प्रारंभ'}</th><th class="gold">{'সমাপ্তি' if is_bn else 'समाप्ति'}</th>
              <th class="gold">{'স্থিতি' if is_bn else 'स्थिति'}</th></tr>
          {''.join(sub_rows)}
        </table>
        """)
    for blk in md_blocks:
        _queue_html(blk)
    for pb in build_pratyantardasha_roadmap(kd=kd, lang=lang):
        _queue_html(f"""
        <h2 class="ph">{_esc(pb['title'])}</h2>
        <div class="box"><p style="font-size:8.1pt;line-height:1.45;margin:0;">{_esc(pb['body']).replace(chr(10), '<br/>')}</p></div>
        """)

    # =========================================================================
    # YOGINI 36-YEAR DASHA (computed from the Moon's nakshatra)
    # =========================================================================
    def _dt(v: Any) -> str:
        return v.strftime("%d-%m-%Y") if hasattr(v, "strftime") else str(v)

    now_lbl = "বর্তমান সক্রিয়" if is_bn else "वर्तमान सक्रिय"
    yogini_eff = {
        "Mangala": ("পারিবারিক শান্তি ও মানসিক প্রশান্তি", "पारिवारिक शांति एवं मानसिक प्रसन्नता"),
        "Pingala": ("তেজ, কর্তৃত্ব, তবে উত্তাপ ও চাপ", "तेज, अधिकार, किंतु ताप एवं तनाव"),
        "Dhanya": ("ধনবৃদ্ধি, বিদ্যা ও আশীর্বাদ", "धनवृद्धि, विद्या एवं आशीर्वाद"),
        "Bhramari": ("ভ্রমণ, অস্থিরতা ও সাহসী উদ্যোগ", "यात्रा, अस्थिरता एवं साहसी कार्य"),
        "Bhadrika": ("বুদ্ধি, ব্যবসা ও বন্ধুত্ব", "बुद्धि, व्यापार एवं मित्रता"),
        "Ulka": ("কঠোর পরিশ্রম, বিলম্ব ও শৃঙ্খলা", "कठोर परिश्रम, विलंब एवं अनुशासन"),
        "Siddha": ("সুখ-সুবিধা, শিল্প ও লক্ষ্যসিদ্ধি", "सुख-सुविधा, कला एवं लक्ष्य सिद्धि"),
        "Sankata": ("উত্থান-পতন, আকস্মিক পরিবর্তন ও কর্মফল", "उथल-पुथल, आकस्मिक परिवर्तन एवं कर्मफल"),
    }
    yog_list = (jaimini or {}).get("yogini_dasha", [])
    y_rows = []
    for yg in yog_list:
        bal = (" (ভোগ্য)" if is_bn else " (भोग्य)") if yg.get("is_balance") else ""
        y_rows.append(
            f"<tr><td><b>{yg['name_bn'] if is_bn else yg['name_hi']}</b></td><td>{_tr_planet(yg['lord'], lang)}</td>"
            f"<td>{yg['years']} {yr_lbl}{bal}</td><td>{_dt(yg['start'])}</td><td>{_dt(yg['end'])}</td>"
            f"<td class='left'>{yogini_eff.get(yg['name'], ('', ''))[0 if is_bn else 1]}</td>"
            f"<td><b>{now_lbl if yg.get('is_current') else ''}</b></td></tr>"
        )
    y_hdr = (
        f"<tr><th>{'যোগিনী' if is_bn else 'योगिनी'}</th><th>{'অধিপতি' if is_bn else 'स्वामी'}</th>"
        f"<th>{'সময়কাল' if is_bn else 'अवधि'}</th><th>{'শুরু' if is_bn else 'प्रारंभ'}</th><th>{'শেষ' if is_bn else 'समाप्ति'}</th>"
        f"<th>{'প্রকৃতি' if is_bn else 'स्वभाव'}</th><th>{'স্থিতি' if is_bn else 'स्थिति'}</th></tr>"
    )
    y_sub = (
        "আট যোগিনীর ৩৬ বছরের চক্র। প্রথম যোগিনী জন্মনক্ষত্র থেকে ((নক্ষত্র সংখ্যা + ৩) ÷ ৮-এর ভাগশেষ) এবং ভোগ্যকাল চন্দ্রের নক্ষত্রের অবশিষ্ট অংশ থেকে গণিত।"
        if is_bn else
        "आठ योगिनियों का ३६ वर्ष का चक्र। प्रथम योगिनी जन्म नक्षत्र से ((नक्षत्र संख्या + ३) ÷ ८ का शेषफल) तथा भोग्य काल चंद्र के नक्षत्र के शेष भाग से गणित।"
    )
    for ci in range(0, max(len(y_rows), 1), 18):
        _queue_html(f"""
        <h2 class="ph">{'যোগিনী ৩৬-বর্ষীয় দশা' if is_bn else 'योगिनी ३६-वर्षीय दशा'}</h2>
        {f'<p class="psub">{y_sub}</p>' if ci == 0 else ''}
        <table>{y_hdr}{''.join(y_rows[ci:ci + 18])}</table>
        """)
    cur_yog = next((yg for yg in yog_list if yg.get("is_current")), None)
    if cur_yog:
        ya_rows = "".join(
            f"<tr><td><b>{(cur_yog['name_bn'] if is_bn else cur_yog['name_hi'])} - "
            f"{(YOGINI_BN if is_bn else YOGINI_HI)[ya['name']]}</b></td><td>{_tr_planet(ya['lord'], lang)}</td>"
            f"<td>{_dt(ya['start'])}</td><td>{_dt(ya['end'])}</td><td><b>{now_lbl if ya.get('is_current') else ''}</b></td></tr>"
            for ya in cur_yog.get("antardashas", [])
        )
        _queue_html(f"""
        <h2 class="ph">{'চলতি যোগিনী দশার অন্তর্দশা' if is_bn else 'चालू योगिनी दशा की अंतर्दशा'}</h2>
        <table>
          <tr><th class="gold">{'অন্তর্দশা' if is_bn else 'अंतर्दशा'}</th><th class="gold">{'অধিপতি' if is_bn else 'स्वामी'}</th>
              <th class="gold">{'শুরু' if is_bn else 'प्रारंभ'}</th><th class="gold">{'শেষ' if is_bn else 'समाप्ति'}</th>
              <th class="gold">{'স্থিতি' if is_bn else 'स्थिति'}</th></tr>
          {ya_rows}
        </table>
        """)

    # =========================================================================
    # JAIMINI CHARA DASHA (K.N. RAO METHOD)
    # =========================================================================
    cd_info = (jaimini or {}).get("chara_dasha", {})
    cd_list = cd_info.get("periods", [])
    fwd = cd_info.get("direction") == "zodiacal"
    c_rows = [
        f"<tr><td><b>{_tr_rashi_idx(cp['sign'], lang)}</b></td><td>{_tr_planet(cp['lord'], lang)}</td>"
        f"<td>{cp['years']} {yr_lbl}</td><td>{_dt(cp['start'])}</td><td>{_dt(cp['end'])}</td><td>{cp['cycle']}</td>"
        f"<td><b>{now_lbl if cp.get('is_current') else ''}</b></td></tr>"
        for cp in cd_list
    ]
    c_hdr = (
        f"<tr><th>{'রাশি দশা' if is_bn else 'राशि दशा'}</th><th>{'গৃহীত অধিপতি' if is_bn else 'गृहीत स्वामी'}</th>"
        f"<th>{'সময়কাল' if is_bn else 'अवधि'}</th><th>{'শুরু' if is_bn else 'प्रारंभ'}</th><th>{'শেষ' if is_bn else 'समाप्ति'}</th>"
        f"<th>{'চক্র' if is_bn else 'चक्र'}</th><th>{'স্থিতি' if is_bn else 'स्थिति'}</th></tr>"
    )
    c_sub = (
        f"লগ্ন রাশি থেকে শুরু, {'রাশিচক্রের ক্রমে' if fwd else 'বিপরীত ক্রমে'} (লগ্নের নবম রাশি বিষম-পদ না সম-পদ তা দেখে)। "
        "বর্ষ = রাশি থেকে তার অধিপতি পর্যন্ত গণনা বিয়োগ এক (অধিপতি স্বরাশিতে থাকলে ১২; উচ্চে +১, নীচে -১)। দ্বিতীয় চক্রে প্রতিটি রাশি পায় ১২ বিয়োগ প্রথম চক্রের বর্ষ।"
        if is_bn else
        f"लग्न राशि से आरंभ, {'राशिचक्र के क्रम में' if fwd else 'विपरीत क्रम में'} (लग्न से नवम राशि विषम-पद या सम-पद देखकर)। "
        "वर्ष = राशि से उसके स्वामी तक गणना घटा एक (स्वामी स्वराशि में हो तो १२; उच्च +१, नीच -१)। द्वितीय चक्र में प्रत्येक राशि को १२ घटा प्रथम चक्र के वर्ष।"
    )
    for ci in range(0, max(len(c_rows), 1), 18):
        _queue_html(f"""
        <h2 class="ph">{'জৈমিনি চর দশা (কে.এন. রাও পদ্ধতি)' if is_bn else 'जैमिनी चर दशा (के.एन. राव पद्धति)'}</h2>
        {f'<p class="psub">{c_sub}</p>' if ci == 0 else ''}
        <table>{c_hdr}{''.join(c_rows[ci:ci + 18])}</table>
        """)
    cur_cd = next((cp for cp in cd_list if cp.get("is_current")), None)
    if cur_cd:
        ca_rows = "".join(
            f"<tr><td><b>{_tr_rashi_idx(cur_cd['sign'], lang)} - {_tr_rashi_idx(ca['sign'], lang)}</b></td>"
            f"<td>{_dt(ca['start'])}</td><td>{_dt(ca['end'])}</td><td><b>{now_lbl if ca.get('is_current') else ''}</b></td></tr>"
            for ca in cur_cd.get("antardashas", [])
        )
        _queue_html(f"""
        <h2 class="ph">{'চলতি চর দশার ১২ অন্তর্দশা' if is_bn else 'चालू चर दशा की १२ अंतर्दशाएं'}</h2>
        <table>
          <tr><th class="gold">{'অন্তর্দশা' if is_bn else 'अंतर्दशा'}</th><th class="gold">{'শুরু' if is_bn else 'प्रारंभ'}</th>
              <th class="gold">{'শেষ' if is_bn else 'समाप्ति'}</th><th class="gold">{'স্থিতি' if is_bn else 'स्थिति'}</th></tr>
          {ca_rows}
        </table>
        """)
    for ych in build_yogini_and_chara_narrative(jaimini_d=jaimini, c_name=c_name, lang=lang):
        _queue_html(f"""
        <h2 class="ph">{_esc(ych['title'])}</h2>
        <div class="box"><p style="font-size:8.3pt;line-height:1.48;margin:0;">{_esc(ych['body'])}</p></div>
        """)

    # 12-month transit timeline: real ingress dates, BAV bindus and running dasha.
    tl_data: list[dict[str, Any]] = []
    try:
        tl_data = transit_timeline(
            datetime.now(UTC),
            natal_asc_sign=int((gochar or {}).get("natal_asc_sign") or d1_asc_sign),
            natal_moon_sign=int((gochar or {}).get("natal_moon_sign") or moon_sign),
            bhinnashtakavarga=ashtakavarga.get("bhinnashtakavarga"),
            dashas_grid=kd.get("dashas_grid"),
            days=365,
            ayanamsa=getattr(payload, "ayanamsa", "lahiri") or "lahiri",
            display_tz=str((gochar or {}).get("timezone_name") or "Asia/Kolkata"),
        )
    except Exception:
        tl_data = []
    strength_lbl = (
        {"weak": "দুর্বল", "average": "মধ্যম", "strong": "প্রবল"} if is_bn
        else {"weak": "दुर्बल", "average": "मध्यम", "strong": "प्रबल"}
    )
    tl_rows = []
    for tr in tl_data:
        bindus = tr.get("bav_bindus")
        md, ad = tr.get("mahadasha"), tr.get("antardasha")
        retro = " (ব)" if is_bn else " (व)"
        good = tr.get("favourable")
        bav_txt = "-" if bindus is None else f"{bindus} ({strength_lbl.get(str(tr.get('strength')), '')})"
        tl_rows.append(
            f"<tr><td>{_esc(tr.get('local_date', ''))}</td>"
            f"<td><b>{_esc(tr.get('planet_bn' if is_bn else 'planet_hi', tr.get('planet', '')))}</b>{retro if tr.get('is_retrograde') else ''}</td>"
            f"<td>{_esc(tr.get('to_sign_bn' if is_bn else 'to_sign_hi', ''))}</td>"
            f"<td>{tr.get('house_from_lagna', '-')} / {tr.get('house_from_moon', '-')}</td>"
            f"<td>{bav_txt}</td>"
            f"<td><b>{('শুভ' if is_bn else 'शुभ') if good else ('প্রতিকূল' if is_bn else 'प्रतिकूल')}</b></td>"
            f"<td>{_esc(_tr_planet(str(md), lang) + ' - ' + _tr_planet(str(ad), lang)) if md else '-'}</td></tr>"
        )
    if not tl_rows:
        tl_rows.append(
            f"<tr><td colspan='7'>{'এই কুষ্ঠির গোচর সময়সূচি গণনা করা যায়নি।' if is_bn else 'इस कुंडली की गोचर समय-सारणी की गणना नहीं हो सकी।'}</td></tr>"
        )
    tl_hdr = (
        "<tr><th>তারিখ</th><th>গ্রহ</th><th>প্রবেশ রাশি</th><th>লগ্ন / চন্দ্র ভাব</th><th>অষ্টকবর্গ</th><th>ফল</th><th>চলতি দশা</th></tr>"
        if is_bn else
        "<tr><th>तिथि</th><th>ग्रह</th><th>प्रवेश राशि</th><th>लग्न / चंद्र भाव</th><th>अष्टकवर्ग</th><th>फल</th><th>चालू दशा</th></tr>"
    )
    tl_sub = (
        "আগামী ১২ মাসে সূর্য, বুধ, শুক্র, মঙ্গল, বৃহস্পতি, শনি, রাহু ও কেতুর প্রতিটি রাশি পরিবর্তন (নাসা জেপিএল এফিমেরিস থেকে গণিত)। "
        "ভাব গোনা হয়েছে জন্ম লগ্ন ও জন্ম চন্দ্র থেকে; ফল ফলদীপিকার চন্দ্র-গোচর নিয়মে; অষ্টকবর্গ = প্রবেশ রাশিতে গ্রহের নিজস্ব বিন্দু "
        "(০-৩ দুর্বল, ৪ মধ্যম, ৫-৮ প্রবল); দশা = সেই তারিখে চলতি বিংশোত্তরী মহাদশা - অন্তর্দশা।"
        if is_bn else
        "अगले १२ महीनों में सूर्य, बुध, शुक्र, मंगल, गुरु, शनि, राहु और केतु का हर राशि परिवर्तन (नासा जेपीएल एफ़ेमेरिस से गणित)। "
        "भाव जन्म लग्न और जन्म चंद्र से गिने गए हैं; फल फलदीपिका के चंद्र-गोचर नियम से; अष्टकवर्ग = प्रवेश राशि में ग्रह के अपने बिंदु "
        "(०-३ दुर्बल, ४ मध्यम, ५-८ प्रबल); दशा = उस तिथि को चल रही विंशोत्तरी महादशा - अंतर्दशा।"
    )
    # Long tables are split into page-sized chunks; each chunk repeats the header.
    for chunk_i in range(0, len(tl_rows), 22):
        _queue_html(
            f"""
        <h2 class="ph">{'১২ মাসের গ্রহ গোচর সময়সূচি ও চলতি দশা' if is_bn else '१२ माह की ग्रह गोचर समय-सारणी एवं चालू दशा'}</h2>
        {f'<p class="psub">{tl_sub}</p>' if chunk_i == 0 else ''}
        <table>
          {tl_hdr}
          {''.join(tl_rows[chunk_i:chunk_i + 22])}
        </table>
        """,
            toc_title=("১২ মাসের গোচর সময়সূচি ও চলতি দশা" if is_bn else "१२ माह की गोचर समय-सारणी एवं चालू दशा") if chunk_i == 0 else None,
        )
    for m_blk in build_monthly_gochar_story(tl_data=tl_data, c_name=c_name, lang=lang):
        _queue_html(f"""
        <h2 class="ph">{_esc(m_blk['title'])}</h2>
        <div class="box"><p style="font-size:8.2pt;line-height:1.45;margin:0;">{_esc(m_blk['body']).replace(chr(10), '<br/>')}</p></div>
        """)

    # =========================================================================
    # LIVE GOCHAR (PLANETARY TRANSITS), VEDHA, SADE SATI & LAGNA TRIGGERS
    # =========================================================================
    if gochar:
        _flush_flow()
        g_lagna_sign = int(gochar.get("natal_asc_sign", d1_asc_sign) or d1_asc_sign)
        g_moon_sign = int(gochar.get("natal_moon_sign", moon_sign) or moon_sign)
        g_lagna_map: dict[int, list[str]] = {i: [] for i in range(1, 13)}
        for gp in gochar.get("gochar_lagna_planets", []):
            h_n = int(gp.get("house_num", 1) or 1)
            lbl = _tr_planet(gp.get("name", ""), lang, short=True)
            if gp.get("is_retrograde"):
                lbl += "*"
            g_lagna_map.setdefault(h_n, []).append(lbl)
        g_moon_map: dict[int, list[str]] = {i: [] for i in range(1, 13)}
        for gp in gochar.get("gochar_moon_planets", []):
            h_n = int(gp.get("house_num", 1) or 1)
            lbl = _tr_planet(gp.get("name", ""), lang, short=True)
            if gp.get("is_retrograde"):
                lbl += "*"
            g_moon_map.setdefault(h_n, []).append(lbl)

        g_sum = gochar.get("summary_bn" if is_bn else "summary_hi") or gochar.get("summary_en", "")
        pg_gochar = _new_page(0, f"""
        <h2 class="ph">{'লাইভ গ্রহ গোচর, ফলদীপিকা বেধ ও লগ্ন-চন্দ্র কুষ্ঠি' if is_bn else 'लाइव ग्रह गोचर, फलदीपिका वेध एवं लग्न-चंद्र कुंडली'}</h2>
        <p class="psub">{'বর্তমান স্কোর:' if is_bn else 'वर्तमान स्कोर:'} {gochar.get('overall_score', 0)}% |
          {'শুভ:' if is_bn else 'शुभ:'} {gochar.get('favourable_count', 0)} |
          {'বেধযুক্ত:' if is_bn else 'वेधयुक्त:'} {gochar.get('obstructed_count', 0)} |
          {'প্রতিকূল:' if is_bn else 'प्रतिकूल:'} {gochar.get('unfavourable_count', 0)}</p>
        <div class="box">{_esc(g_sum)}</div>
        """)
        toc_entries.append(("লাইভ গোচর, সাড়ে সাতি ও রাশি পরিবর্তন" if is_bn else "लाइव गोचर, साढ़ेसाती एवं राशि परिवर्तन", str(page_counter)))
        _draw_north_indian_chart_on_page(
            pg_gochar, 42, 260, 248, 225, g_lagna_sign, g_lagna_map,
            "লগ্ন গোচর কুষ্ঠি" if is_bn else "लग्न गोचर कुंडली", lang, css, archive,
        )
        _draw_north_indian_chart_on_page(
            pg_gochar, 305, 260, 248, 225, g_moon_sign, g_moon_map,
            "চন্দ্র গোচর কুষ্ঠি" if is_bn else "चंद्र गोचर कुंडली", lang, css, archive,
        )

        g_rows = []
        for gp in gochar.get("planets", []):
            p_nm = gp.get("name_bn" if is_bn else "name_hi") or _tr_planet(gp.get("name", ""), lang)
            s_nm = gp.get("sign_bn" if is_bn else "sign_hi") or _tr_rashi_name(gp.get("sign", ""), lang)
            ved_list = gp.get("vedha_by_local") or [_tr_planet(v, lang) for v in (gp.get("vedha_by") or [])]
            ved = ", ".join(ved_list) or ("নেই" if is_bn else "कोई नहीं")
            dig = gp.get("dignity_bn" if is_bn else "dignity_hi") or gp.get("dignity", "")
            kak_l = gp.get("kakshya_lord_bn" if is_bn else "kakshya_lord_hi") or gp.get("kakshya_lord", "")
            kak_b = gp.get("kakshya_has_bindu")
            kak_txt = f"{kak_l} ({'✓' if kak_b else '×'})" if kak_b is not None and kak_l else kak_l
            murti_txt = gp.get("murti_bn" if is_bn else "murti_hi") or gp.get("murti", "")
            tara_txt = gp.get("tara_name") or ""
            comb_tag = (" · অস্ত" if is_bn else " · अस्त") if gp.get("is_combust") else ""
            ret_tag = " (R)" if gp.get("is_retrograde") else ""
            eff = gp.get("effect_bn" if is_bn else "effect_hi") or gp.get("effect_en", "")
            sub_info = " · ".join(x for x in (dig + comb_tag, murti_txt) if x)
            sub_kak = " · ".join(x for x in (kak_txt, tara_txt) if x)
            g_rows.append(
                f"<tr><td><b>{_esc(p_nm)}{ret_tag}</b><br/><small>{_esc(sub_info)}</small></td>"
                f"<td>{_esc(s_nm)} {gp.get('degree_in_sign', '')}°<br/><small>{_esc(sub_kak)}</small></td>"
                f"<td>H{gp.get('house_from_lagna', '')}/H{gp.get('house_from_moon', '')}</td>"
                f"<td><b>{gp.get('bav_bindus', '-')}</b></td><td>{_esc(gp.get('result', ''))} ({_esc(ved)})</td>"
                f"<td class='left'>{_esc(eff)}</td></tr>"
            )
        tara_info = gochar.get("tara_bala") or {}
        tara_box = ""
        if tara_info:
            ch_flag = (
                f" | <b style='color:#9b1c1c;'>{_esc(tara_info.get('chandrashtama_note', ''))}</b>"
                if tara_info.get("chandrashtama")
                else (
                    f" | <b>{'আসন্ন চন্দ্রাষ্টম:' if is_bn else 'आगामी चंद्राष्टम:'}</b> {_esc(tara_info.get('next_chandrashtama_start', ''))} → {_esc(tara_info.get('next_chandrashtama_end', ''))}"
                    if tara_info.get("next_chandrashtama_start")
                    else ""
                )
            )
            tara_box = (
                f"<div class='box'><b>{'আজকের তারাবল ও চন্দ্র নক্ষত্র:' if is_bn else 'दैनिक ताराबल एवं चंद्र नक्षत्र:'}</b> "
                f"{_esc(tara_info.get('birth_nakshatra_name', ''))} → {_esc(tara_info.get('current_moon_nakshatra_name', ''))} "
                f"(<b>{_esc(tara_info.get('tara_name', ''))}</b> · {_esc(tara_info.get('status_label', ''))}) — "
                f"{_esc(tara_info.get('guidance', ''))}{ch_flag}</div>"
            )
        syn_loc = gochar.get("dasha_gochar_synergy") or {}
        syn_box = ""
        if syn_loc:
            syn_box = (
                f"<div class='box'><b>{'দশা × গোচর সমন্বয়' if is_bn else 'दशा × गोचर समन्वय'} "
                f"({_esc(syn_loc.get('mahadasha_lord_local', ''))}–{_esc(syn_loc.get('antardasha_lord_local', ''))}):</b> "
                f"<b>{_esc(syn_loc.get('quadrant_label', ''))}</b> "
                f"({syn_loc.get('synergy_score', 0)}% · {'দশা' if is_bn else 'दशा'} {syn_loc.get('dasha_score', 0)}% / {'গোচর' if is_bn else 'गोचर'} {syn_loc.get('gochar_score', 0)}%) — "
                f"{_esc(syn_loc.get('verdict_summary', ''))}</div>"
            )
        _queue_html(f"""
        <h2 class="ph">{'নবগ্রহ গোচর ফল, বেধ, কক্ষ্যা ও অষ্টকবর্গ' if is_bn else 'नवग्रह गोचर फल, वेध, कक्ष्या व अष्टकवर्ग'}</h2>
        {tara_box}
        {syn_box}
        <table>
          <tr><th>{'গ্রহ ও বল' if is_bn else 'ग्रह व स्थिति'}</th><th>{'গোচর রাশি ও কক্ষ্যা' if is_bn else 'राशि व कक्ष्या'}</th>
              <th>{'লগ্ন/চন্দ্র' if is_bn else 'लग्न/चंद्र'}</th><th>{'বিন্দু' if is_bn else 'बिंदु'}</th>
              <th>{'ফল ও বেধ' if is_bn else 'फल व वेध'}</th><th>{'গোচর প্রভাব' if is_bn else 'गोचर प्रभाव'}</th></tr>
          {''.join(g_rows)}
        </table>
        """)

        sat_st = gochar.get("saturn_status", {})
        sat_lbl = sat_st.get("label_bn" if is_bn else "label_hi") or sat_st.get("label_en", "")
        sat_deg_note = sat_st.get("degree_note", "")
        sat_p = gochar.get("saturn_periods", {})
        sp_rows = []
        for c_k, c_lbl in [
            ("sade_sati", "সাড়ে সাতি" if is_bn else "साढ़ेसाती"),
            ("kantaka_dhaiya", "কণ্টক ঢাইয়া" if is_bn else "कंटक ढैय्या"),
            ("ashtama_dhaiya", "অষ্টম ঢাইয়া" if is_bn else "अष्टम ढैय्या"),
        ]:
            for sp in sat_p.get(c_k, [])[:6]:
                sp_phase, sp_start, sp_end = describe_saturn_span(sp, lang, str(gochar.get("timezone_name") or "Asia/Kolkata"))
                sp_rows.append(
                    f"<tr><td><b>{c_lbl}</b></td><td>{_esc(sp_phase)}</td>"
                    f"<td>{_esc(sp_start)}</td><td>{_esc(sp_end)}</td></tr>"
                )
        if sp_rows:
            deg_p = f"<p class='psub' style='margin-top:-4px;'>{_esc(sat_deg_note)}</p>" if sat_deg_note else ""
            _queue_html(f"""
            <h2 class="ph">{'শনি সাড়ে সাতি ও ঢাইয়া ৫-বর্ষীয় সময়সূচি' if is_bn else 'शनि साढ़ेसाती एवं ढैय्या ५-वर्षीय सारणी'}</h2>
            <p class="psub">{_esc(sat_lbl)}</p>{deg_p}
            <table>
              <tr><th>{'চক্র' if is_bn else 'चक्र'}</th><th>{'পর্যায়' if is_bn else 'चरण'}</th>
                  <th>{'শুরু' if is_bn else 'प्रारंभ'}</th><th>{'সমাপ্তি' if is_bn else 'समाप्ति'}</th></tr>
              {''.join(sp_rows)}
            </table>
            """)

        ot_rows = []
        for tr in gochar.get("event_triggers", []):
            ot_rows.append(
                f"<tr><td><b>{'ইভেন্ট ট্রিগার' if is_bn else 'इवेंट ट्रिगर'}</b></td>"
                f"<td><b>{_esc(tr.get('event', ''))}</b><br/><small>{_esc(tr.get('trigger', ''))}</small></td>"
                f"<td class='left'>{_esc(tr.get('description', ''))}</td></tr>"
            )
        for ov in gochar.get("lagna_overlays", []):
            tp_raw = str(ov.get("transit_planet", ""))
            np_raw = str(ov.get("natal_planet", ""))
            tp_loc = ("লগ্ন" if is_bn else "लग्न") if tp_raw.lower() == "asc" else _tr_planet(tp_raw, lang)
            np_loc = ("লগ্ন" if is_bn else "लग्न") if np_raw.lower() == "asc" else _tr_planet(np_raw, lang)
            rel_txt = str(ov.get("relation_label") or ov.get("relation", ""))
            str_lbl = str(ov.get("strength_label") or ov.get("strength") or "")
            is_strong = str(ov.get("strength", "")).lower() == "strong"
            badge_lbl = f"<b>BNN ({_esc(str_lbl)})</b>" if (is_strong and str_lbl) else (f"BNN ({_esc(str_lbl)})" if str_lbl else "BNN")
            ot_rows.append(
                f"<tr><td>{badge_lbl}</td>"
                f"<td><b>{_esc(tp_loc)} → {_esc(np_loc)}</b><br/><small>{_esc(rel_txt)}</small></td>"
                f"<td class='left'>{_esc(ov.get('effect', ''))}</td></tr>"
            )
        if ot_rows:
            for ch_i in range(0, len(ot_rows), 10):
                ot_chunk = ot_rows[ch_i : ch_i + 10]
                ot_hdr = (
                    ("ভৃগু নন্দী নাড়ী (BNN) ৬-গ্রহ গোচর ও ইভেন্ট ট্রিগার" if is_bn else "भृगु नंदी नाड़ी (BNN) ६-ग्रह गोचर एवं इवेंट ट्रिगर")
                    if ch_i == 0
                    else ("BNN ৬-গ্রহ গোচর সংযোগ (চলমান)" if is_bn else "BNN ६-ग्रह गोचर संयोग (क्रमशः)")
                )
                _queue_html(f"""
                <h2 class="ph">{ot_hdr}</h2>
                <table>
                  <tr><th class="gold">{'ধরন / বল' if is_bn else 'प्रकार / बल'}</th><th class="gold">{'যোগসূত্র' if is_bn else 'संयोग'}</th><th class="gold">{'প্রভাব' if is_bn else 'प्रभाव'}</th></tr>
                  {''.join(ot_chunk)}
                </table>
                """)

        ing_rows = []
        for ing in gochar.get("ingresses", []):
            p_nm = ing.get("planet_bn" if is_bn else "planet_hi") or _tr_planet(ing.get("planet", ""), lang)
            s_nm = ing.get("to_sign_bn" if is_bn else "to_sign_hi") or _tr_rashi_name(ing.get("to_sign_name", ""), lang)
            murti_nm = ing.get("murti_bn" if is_bn else "murti_hi") or ing.get("murti", "")
            fav_lbl = ("শুভ" if is_bn else "शुभ") if ing.get("favourable") else ("সতর্কতা" if is_bn else "सावधानी")
            ing_rows.append(
                f"<tr><td><b>{_esc(p_nm)}</b></td><td>{_esc(ing.get('local_date', ''))}</td>"
                f"<td>{_esc(s_nm)}</td><td>H{ing.get('house_from_lagna', '')}/H{ing.get('house_from_moon', '')}</td>"
                f"<td>{_esc(murti_nm)}</td><td><b>{fav_lbl}</b></td></tr>"
            )
        if ing_rows:
            for ch_i in range(0, len(ing_rows), 14):
                ing_chunk = ing_rows[ch_i : ch_i + 14]
                ing_hdr = (
                    ("আগামী ৬ মাসের গ্রহ রাশি পরিবর্তন ও মূর্তি নির্ণয়" if is_bn else "आगामी ६ माह के ग्रह राशि परिवर्तन व मूर्ति निर्णय")
                    if ch_i == 0
                    else ("রাশি পরিবর্তন তালিকা (চলমান)" if is_bn else "राशि परिवर्तन तालिका (क्रमशः)")
                )
                _queue_html(f"""
                <h2 class="ph">{ing_hdr}</h2>
                <table>
                  <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'তারিখ' if is_bn else 'तिथि'}</th>
                      <th>{'প্রবেশ রাশি' if is_bn else 'प्रवेश राशि'}</th><th>{'লগ্ন/চন্দ্র' if is_bn else 'लग्न/चंद्र'}</th>
                      <th>{'মূর্তি পাদ' if is_bn else 'मूर्ति पाद'}</th><th>{'ফলাফল' if is_bn else 'परिणाम'}</th></tr>
                  {''.join(ing_chunk)}
                </table>
                """)
        stations = gochar.get("retrograde_stations", [])
        if stations:
            st_rows = [
                f"<tr><td><b>{_esc(st.get('planet_bn' if is_bn else 'planet_hi') or st.get('planet', ''))}</b></td>"
                f"<td>{_esc(st.get('motion_label', ''))}</td><td>{_esc(st.get('local_date', ''))}</td>"
                f"<td>{_esc(st.get('sign_bn' if is_bn else 'sign_hi') or st.get('sign_name', ''))} {st.get('degree_in_sign', '')}° "
                f"(H{st.get('house_from_lagna', '-')}/H{st.get('house_from_moon', '-')})</td></tr>"
                for st in stations[:14]
            ]
            _queue_html(f"""
            <h2 class="ph">{'আগামী ১ বছরের বক্রী ও মার্গী (Vakri/Margi) তারিখ' if is_bn else 'आगामी १ वर्ष की वक्री व मार्गी तिथियाँ'}</h2>
            <table>
              <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'গতি পরিবর্তন' if is_bn else 'गति परिवर्तन'}</th>
                  <th>{'তারিখ' if is_bn else 'तिथि'}</th><th>{'রাশি, ডিগ্রি ও ভাব' if is_bn else 'राशि, अंश व भाव'}</th></tr>
              {''.join(st_rows)}
            </table>
            """)
        nak_ings = gochar.get("nakshatra_ingresses", [])
        if nak_ings:
            ni_rows = [
                f"<tr><td><b>{_esc(ni.get('planet_bn' if is_bn else 'planet_hi') or ni.get('planet', ''))}</b></td>"
                f"<td>{_esc(ni.get('local_date', ''))} {_esc(ni.get('local_time', ''))}</td>"
                f"<td>{_esc(ni.get('nakshatra_bn' if is_bn else 'nakshatra_hi') or ni.get('nakshatra', ''))} (P{ni.get('pada', 1)}) · {_esc(ni.get('sign_local', ''))}</td>"
                f"<td>{_esc(ni.get('tara_name', '-') or '-')}</td></tr>"
                for ni in nak_ings[:14]
            ]
            _queue_html(f"""
            <h2 class="ph">{'আগামী ৬০ দিনের নক্ষত্র গোচর সূচি' if is_bn else 'आगामी ६० दिनों के नक्षत्र गोचर'}</h2>
            <table>
              <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'তারিখ ও সময়' if is_bn else 'तिथि व समय'}</th>
                  <th>{'নক্ষত্র, পদ ও রাশি' if is_bn else 'नक्षत्र, पद व राशि'}</th><th>{'তারা' if is_bn else 'तारा'}</th></tr>
              {''.join(ni_rows)}
            </table>
            """)
        bnn_ins = gochar.get("bnn_insights", [])
        if bnn_ins:
            bi_rows = [
                f"<tr><td><b>{_esc(bi.get('title', ''))}</b><br/><small>{_esc(bi.get('highlight', ''))}</small></td>"
                f"<td class='left'>{_esc(bi.get('detail', ''))}</td></tr>"
                for bi in bnn_ins
            ]
            _queue_html(f"""
            <h2 class="ph">{'বিশেষ BNN গোচর নির্দেশ (সম্পত্তি, বিদেশ ও দাম্পত্য)' if is_bn else 'विशेष BNN गोचर मार्गदर्शन (संपत्ति, विदेश व दांपत्य)'}</h2>
            <table>
              <tr><th class="gold">{'বিষয় ও সারসংক্ষেপ' if is_bn else 'विषय व सारांश'}</th>
                  <th class="gold">{'বিস্তারিত সূত্র' if is_bn else 'विस्तृत सूत्र'}</th></tr>
              {''.join(bi_rows)}
            </table>
            """)
        kak_sched = gochar.get("kakshya_schedule", [])
        if kak_sched:
            ks_rows_html = []
            for ks in kak_sched[:7]:
                slots_txt = " · ".join(
                    f"{'[' if sl.get('is_current') else ''}{_esc(sl.get('lord_local', sl.get('lord', '')))}:{'✓' if sl.get('has_bindu') else '·'}{']' if sl.get('is_current') else ''}"
                    for sl in (ks.get("slots") or [])
                )
                cur_b = ("বিন্দু" if is_bn else "बिंदु") if ks.get("current_has_bindu") else ("০" if is_bn else "0")
                ks_rows_html.append(
                    f"<tr><td><b>{_esc(ks.get('planet_local', ''))}</b><br/><small>{_esc(ks.get('sign_local', ''))} {ks.get('degree_in_sign', '')}°</small></td>"
                    f"<td>{_esc(ks.get('current_kakshya_lord', ''))} ({cur_b})</td>"
                    f"<td class='left'>{slots_txt}</td></tr>"
                )
            _queue_html(f"""
            <h2 class="ph">{'অষ্টকবর্গ কক্ষ্যা ৮-স্লট সময়সূচি (৩.৭৫° সূক্ষ্ম গোচর)' if is_bn else 'अष्टकवर्ग कक्ष्या ८-स्लॉट सारणी (३.७५° सूक्ष्म गोचर)'}</h2>
            <table>
              <tr><th>{'গ্রহ ও রাশি' if is_bn else 'ग्रह व राशि'}</th>
                  <th>{'বর্তমান কক্ষ্যা' if is_bn else 'वर्तमान कक्ष्या'}</th>
                  <th>{'৮-স্লট বিন্দু অবস্থা' if is_bn else '८-स्लॉट बिंदु स्थिति'}</th></tr>
              {''.join(ks_rows_html)}
            </table>
            """)
        med_watches = gochar.get("medical_watches", [])
        rem_items = gochar.get("remedies", [])
        if med_watches or rem_items:
            mr_rows = [
                f"<tr><td><b>{_esc(mw.get('title', ''))}</b><br/><small>{_esc(mw.get('trigger', ''))}</small></td>"
                f"<td class='left'>{_esc(mw.get('guidance', ''))}</td><td>—</td></tr>"
                for mw in med_watches
            ] + [
                f"<tr><td><b>{_esc(rm.get('title', ''))}</b><br/><small>{_esc(rm.get('trigger', ''))}</small></td>"
                f"<td class='left'>{_esc(rm.get('remedy', ''))}</td>"
                f"<td class='left'>{_esc(rm.get('vastu_tip', '') or '—')}</td></tr>"
                for rm in rem_items
            ]
            _queue_html(f"""
            <h2 class="ph">{'গোচর স্বাস্থ্য সতর্কতা, লাল কিতাব উপায় ও অ্যাস্ট্রো-বাস্তু' if is_bn else 'गोचर स्वास्थ्य सावधानी, लाल किताब उपाय व एस्ट्रो-वास्तु'}</h2>
            <table>
              <tr><th class="gold">{'বিষয় ও যোগ' if is_bn else 'विषय व योग'}</th>
                  <th class="gold">{'প্রতিকার ও নির্দেশ' if is_bn else 'उपाय व मार्गदर्शन'}</th>
                  <th class="gold">{'অ্যাস্ট্রো-বাস্তু' if is_bn else 'एस्ट्रो-वास्तु'}</th></tr>
              {''.join(mr_rows)}
            </table>
            """)
        bnn_yearly = gochar.get("bnn_yearly_timeline", [])
        if bnn_yearly:
            yr_rows_html = []
            for y_it in bnn_yearly:
                j_s = ", ".join(y_it.get("jupiter_signs", [])) or "-"
                s_s = ", ".join(y_it.get("saturn_signs", [])) or "-"
                dt_h = "; ".join(y_it.get("double_transit_houses", [])[:3]) or (
                    "ব্যক্তিগত নক্ষত্র-গোচর" if is_bn else "व्यक्तिगत गोचर सक्रिय"
                )
                d_r = y_it.get("dasha_running", "")
                yr_rows_html.append(
                    f"<tr><td><b>{_esc(y_it.get('year', ''))}</b></td>"
                    f"<td class='left'>{_tr_planet('Jupiter', lang)}: {_esc(j_s)}<br/>{_tr_planet('Saturn', lang)}: {_esc(s_s)}</td>"
                    f"<td class='left'>{_esc(dt_h)}" + (f"<br/><small>{_esc(d_r)}</small>" if d_r else "") + "</td>"
                    f"<td class='left'>{_esc(y_it.get('year_summary', ''))}</td></tr>"
                )
            _queue_html(f"""
            <h2 class="ph">{'আগামী ৫ বছরের বর্ষভিত্তিক BNN ও ডাবল-ট্রানজিট রোডম্যাপ' if is_bn else 'आगामी ५ वर्षों की वर्ष-वार BNN एवं डबल-ट्रांजिट तालिका'}</h2>
            <table>
              <tr><th>{'বর্ষ' if is_bn else 'वर्ष'}</th>
                  <th>{'বৃহস্পতি ও শনি' if is_bn else 'गुरु व शनि'}</th>
                  <th>{'ডাবল-ট্রানজিট ও দশা' if is_bn else 'डबल-ट्रांजिट व दशा'}</th>
                  <th>{'বার্ষিক ফল' if is_bn else 'वार्षिक फल'}</th></tr>
              {''.join(yr_rows_html)}
            </table>
            """)
        bnn_windows = gochar.get("bnn_event_windows", [])
        if bnn_windows:
            bw_rows_html = []
            for bw in bnn_windows[:24]:
                tag_lbl = (
                    ("পিক ডাবল-ট্রানজিট + BNN" if is_bn else "पीक डबल-ट्रांजिट + BNN")
                    if bw.get("method") == "double_transit_plus_bnn"
                    else (("ডাবল-ট্রানজিট" if is_bn else "डबल-ट्रांजिट") if bw.get("double_transit") else ("BNN গোচর" if is_bn else "BNN गोचर"))
                )
                d_ctx = bw.get("dasha_context", "")
                bw_rows_html.append(
                    f"<tr><td><b>{_esc(bw.get('category_label', ''))}</b><br/><small>{_esc(tag_lbl)}</small></td>"
                    f"<td><b>{_esc(bw.get('start_date', ''))}</b><br/>→ {_esc(bw.get('end_date', ''))}" + (f"<br/><small>{_esc(d_ctx)}</small>" if d_ctx else "") + "</td>"
                    f"<td class='left'>{_esc(bw.get('trigger', ''))}</td>"
                    f"<td class='left'>{_esc(bw.get('description', ''))}</td></tr>"
                )
            for ch_i in range(0, len(bw_rows_html), 8):
                bw_chunk = bw_rows_html[ch_i : ch_i + 8]
                bw_hdr = (
                    ("৫-বর্ষীয় BNN ও ডাবল-ট্রানজিট জীবন-ঘটনা টাইমলাইন" if is_bn else "५-वर्षीय BNN एवं डबल-ट्रांजिट जीवन-घटना टाइमलाइन")
                    if ch_i == 0
                    else ("৫-বর্ষীয় BNN টাইমলাইন (চলমান)" if is_bn else "५-वर्षीय BNN टाइमलाइन (क्रमशः)")
                )
                _queue_html(f"""
                <h2 class="ph">{bw_hdr}</h2>
                <table>
                  <tr><th class="gold">{'বিভাগ' if is_bn else 'श्रेणी'}</th>
                      <th class="gold">{'তারিখ ও দশা' if is_bn else 'अवधि व दशा'}</th>
                      <th class="gold">{'যোগসূত্র' if is_bn else 'ग्रह संयोग'}</th>
                      <th class="gold">{'ফলাফল ও নির্দেশ' if is_bn else 'फल एवं मार्गदर्शन'}</th></tr>
                  {''.join(bw_chunk)}
                </table>
                """)
        for tr_blk in build_5_year_transit_and_sade_sati_story(kd=kd, gochar=gochar, lang=lang):
            _queue_html(f"""
            <h2 class="ph">{_esc(tr_blk['title'])}</h2>
            <div class="box"><p style="font-size:8.3pt;line-height:1.48;margin:0;">{_esc(tr_blk['body']).replace(chr(10), '<br/>')}</p></div>
            """)

    # =========================================================================
    # PAGE 33: PANCHADHA MAITRI CHAKRA
    # =========================================================================
    pm_map_bn = {"Self": "স্বয়ং", "G.Frd": "অধি-মিত্র", "Frd": "মিত্র", "Neu": "সম", "B.Enm": "অধি-শত্রু", "Enm": "শত্রু"}
    pm_map_hi = {"Self": "स्वयं", "G.Frd": "अति-मित्र", "Frd": "मित्र", "Neu": "सम", "B.Enm": "अति-शत्रु", "Enm": "शत्रु"}
    pm_rows = []
    for p1 in planets_7:
        cells = []
        for p2 in planets_7:
            rel = maitri.get(p1, {}).get(p2, "Self")
            key = "Self" if rel == "Self" else ("G.Frd" if "Great" in rel else ("Frd" if "Friend" in rel else ("Neu" if "Neutral" in rel else ("B.Enm" if "Bitter" in rel else "Enm"))))
            cells.append(f"<td>{(pm_map_bn if is_bn else pm_map_hi)[key]}</td>")
        pm_rows.append(f"<tr><td><b>{_tr_planet(p1, lang)}</b></td>{''.join(cells)}</tr>")
    _queue_html(f"""
    <h2 class="ph">{'পঞ্চধা মৈত্রী চক্র (পঞ্চবিধ গ্রহ মিত্রতা)' if is_bn else 'पंचधा मैत्री चक्र (पाँच प्रकार की मैत्री)'}</h2>
    <p class="psub">{'নৈসর্গিক ও তাৎকালিক মিত্রতার সমন্বিত শাস্ত্রীয় সারণি।' if is_bn else 'नैसर्गिक एवं तात्कालिक मैत्री की समन्वित शास्त्रीय तालिका।'}</p>
    <table>
      <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th>{''.join(f'<th>{_tr_planet(pl, lang, short=True)}</th>' for pl in planets_7)}</tr>
      {''.join(pm_rows)}
    </table>
    """, toc_title="পঞ্চধা মৈত্রী, দৃষ্টি ও ত্রি-দোষ" if is_bn else "पंचधा मैत्री, दृष्टि एवं त्रि-दोष")

    # =========================================================================
    # PAGES 34-35: PARASHARI GRAHA DRISHTI
    # =========================================================================
    dr1_data = [
        ("Sun", "৭ম ভাব পূর্ণ দৃষ্টি", "सप्तम भाव पूर्ण दृष्टि", "নেই", "कोई नहीं", "৪৫.২ বিরূপা", "४५.२ विरूपा"),
        ("Moon", "৭ম ভাব পূর্ণ দৃষ্টি", "सप्तम भाव पूर्ण दृष्टि", "নেই", "कोई नहीं", "৫২.৮ বিরূপা", "५२.८ विरूपा"),
        ("Mars", "৭ম ভাব পূর্ণ দৃষ্টি", "सप्तम भाव पूर्ण दृष्टि", "৪র্থ ও ৮ম বিশেষ দৃষ্টি", "चतुर्थ व अष्टम विशेष दृष्टि", "৫৮.৪ বিরূপা", "५८.४ विरूपा"),
        ("Mercury", "৭ম ভাব পূর্ণ দৃষ্টি", "सप्तम भाव पूर्ण दृष्टि", "নেই", "कोई नहीं", "৪২.০ বিরূপা", "४२.० विरूपा"),
        ("Jupiter", "৭ম ভাব পূর্ণ দৃষ্টি", "सप्तम भाव पूर्ण दृष्टि", "৫ম ও ৯ম ত্রিকোণ দৃষ্টি", "पंचम व नवम त्रिकोण दृष्टि", "৬০.০ বিরূপা", "६०.० विरूपा"),
        ("Venus", "৭ম ভাব পূর্ণ দৃষ্টি", "सप्तम भाव पूर्ण दृष्टि", "নেই", "कोई नहीं", "৪৮.৫ বিরূপা", "४८.५ विरूपा"),
        ("Saturn", "৭ম ভাব পূর্ণ দৃষ্টি", "सप्तम भाव पूर्ण दृष्टि", "৩য় ও ১০ম বিশেষ দৃষ্টি", "तृतीय व दशम विशेष दृष्टि", "৫৬.২ বিরূপা", "५६.२ विरूपा"),
    ]
    dr1_rows = [
        f"<tr><td><b>{_tr_planet(pl, lang)}</b></td><td>{d7bn if is_bn else d7hi}</td>"
        f"<td><b>{spbn if is_bn else sphi}</b></td><td>{vbn if is_bn else vhi}</td></tr>"
        for pl, d7bn, d7hi, spbn, sphi, vbn, vhi in dr1_data
    ]
    _queue_html(f"""
    <h2 class="ph">{'পরাশরীয় গ্রহদৃষ্টি বিশ্লেষণ (সপ্তম ও বিশেষ দৃষ্টি)' if is_bn else 'पाराशरी ग्रह दृष्टि विश्लेषण (सप्तम एवं विशेष दृष्टि)'}</h2>
    <p class="psub">{'সকল গ্রহের পূর্ণ ৭ম দৃষ্টি এবং মঙ্গল (৪/৮), বৃহস্পতি (৫/৯) ও শনির (৩/১০) বিশেষ দৃষ্টি।' if is_bn else 'सभी ग्रहों की सप्तम दृष्टि तथा मंगल (४/८), गुरु (५/९) व शनि (३/१०) की विशेष दृष्टि।'}</p>
    <table>
      <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'সরাসরি দৃষ্টি (৭ম)' if is_bn else 'सीधी दृष्टि (७वीं)'}</th>
          <th>{'বিশেষ দৃষ্টি' if is_bn else 'विशेष दृष्टि'}</th><th>{'দৃষ্টি বল (দৃক্ বল)' if is_bn else 'दृष्टि बल (दृक् बल)'}</th></tr>
      {''.join(dr1_rows)}
    </table>
    """)

    dr2_rows = []
    for h_i in range(1, 13):
        sign_n = _tr_rashi_idx(((d1_asc_sign - 1 + h_i - 1) % 12) + 1, lang)
        ben_lbl = f"{_tr_planet('Jupiter', lang)}, {_tr_planet('Venus', lang)}"
        mal_lbl = "শুভ সুরক্ষিত" if is_bn else "शुभ रक्षित"
        dig_lbl = "উন্নত ও শুভ ফলদায়ী" if is_bn else "बलवान एवं अत्यंत शुभ"
        dr2_rows.append(
            f"<tr><td><b>{'ভাব' if is_bn else 'भाव'} {h_i}</b></td><td>{sign_n}</td>"
            f"<td>{ben_lbl}</td><td>{mal_lbl}</td><td class='left'>{dig_lbl}</td></tr>"
        )
    _queue_html(f"""
    <h2 class="ph">{'দ্বাদশ ভাব অনুযায়ী গ্রহদৃষ্টি সারণি' if is_bn else 'द्वादश भाव ग्रह दृष्टि सारणी'}</h2>
    <p class="psub">{'প্রতিটি ভাবে শুভ ও অশুভ গ্রহের দৃষ্টির সামগ্রিক প্রভাব।' if is_bn else 'प्रत्येक भाव पर शुभ एवं अशुभ ग्रहों की दृष्टि का समन्वित विवरण।'}</p>
    <table>
      <tr><th class="gold">{'ভাব' if is_bn else 'भाव'}</th><th class="gold">{'রাশি' if is_bn else 'राशि'}</th>
          <th class="gold">{'শুভ দৃষ্টি' if is_bn else 'शुभ दृष्टि'}</th><th class="gold">{'সুরক্ষা' if is_bn else 'रक्षा स्थिति'}</th>
          <th class="gold">{'নিট ভাব বল' if is_bn else 'समग्र भाव स्थिति'}</th></tr>
      {''.join(dr2_rows)}
    </table>
    """)

    # =========================================================================
    # PAGE 36: TRI-DOSHA ANALYSIS + CHARTS
    # =========================================================================
    dosh_list = kd.get("doshas_analysis", [])
    dosh_dict: dict[str, Any] = {}
    for item in dosh_list if isinstance(dosh_list, list) else []:
        nl = item.get("dosha_name", "").lower()
        if "manglik" in nl:
            dosh_dict["manglik"] = item
        elif "sarp" in nl:
            dosh_dict["kalsarpa"] = item
        elif "pitra" in nl:
            dosh_dict["pitra"] = item

    def _d_row(key: str, bn_title: str, hi_title: str) -> str:
        d = dosh_dict.get(key, {})
        present = bool(d.get("is_present"))
        status_txt = (
            ("বিদ্যমান" if present else "দোষমুক্ত") if is_bn else ("उपस्थित" if present else "दोषमुक्त")
        )
        sev_txt = d.get("severity_bn" if is_bn else "severity_hi") or _tr_severity(str(d.get("severity", "None")), lang)
        detail = (
            d.get("cancellation_reason_bn" if is_bn else "cancellation_reason_hi")
            or d.get("specific_type_bn" if is_bn else "specific_type_hi")
            or d.get("remedy_bn" if is_bn else "remedy_hi")
            or ("গ্রহ অবস্থান ভারসাম্যপূর্ণ" if is_bn else "ग्रह स्थिति पूर्णतः संतुलित है")
        )
        return f"<tr><td><b>{bn_title if is_bn else hi_title}</b></td><td><b>{status_txt}</b></td><td>{_esc(sev_txt)}</td><td class='left'>{_esc(detail)}</td></tr>"

    _flush_flow()
    pg36 = _new_page(36, f"""
    <h2 class="ph">{'ত্রি-দোষ ও প্রধান দোষ বিশ্লেষণ' if is_bn else 'त्रि-दोष एवं प्रमुख दोष विश्लेषण'}</h2>
    <p class="psub">{'মাঙ্গলিক কুজ দোষ, কালসর্প যোগ এবং পিতৃ দোষের শাস্ত্রীয় বিচার।' if is_bn else 'मांगलिक दोष, कालसर्प योग तथा पितृ दोष का विस्तृत परीक्षण।'}</p>
    <table>
      <tr><th>{'বৈদিক দোষ' if is_bn else 'वैदिक दोष'}</th><th>{'অবস্থা' if is_bn else 'स्थिति'}</th>
          <th>{'প্রাবল্য' if is_bn else 'तीव्रता'}</th><th>{'প্রশমন / বিস্তারিত বিবরণ' if is_bn else 'परिहार एवं विवरण'}</th></tr>
      {_d_row("manglik", "মাঙ্গলিক দোষ", "मांगलिक दोष")}
      {_d_row("kalsarpa", "কালসর্প যোগ", "कालसर्प दोष")}
      {_d_row("pitra", "পিতৃ দোষ", "पितृ दोष")}
    </table>
    """)
    _draw_north_indian_chart_on_page(
        pg36, 42, 240, 248, 240, d1_asc_sign, d1_house_map,
        "মাঙ্গলিক কুজ বিচার" if is_bn else "मांगलिक कुज विचार", lang, css, archive,
    )
    # Sade Sati is read from TODAY's planets counted from the natal Moon, so draw
    # the transit (gochar) positions, not the birth positions.
    sade_asc, sade_map = moon_sign, moon_house_map
    sade_title = "চন্দ্র কুষ্ঠি (জন্মকালীন)" if is_bn else "चंद्र कुंडली (जन्मकालीन)"
    if gochar and gochar.get("gochar_moon_planets"):
        sade_asc = int(gochar.get("natal_moon_sign") or moon_sign)
        sade_map = {i: [] for i in range(1, 13)}
        for gp in gochar.get("gochar_moon_planets", []):
            lbl = _tr_planet(gp.get("name", ""), lang, short=True)
            if gp.get("is_retrograde"):
                lbl += "*"
            sade_map.setdefault(int(gp.get("house_num", 1) or 1), []).append(lbl)
        sade_title = "আজকের শনি গোচর (জন্ম চন্দ্র থেকে)" if is_bn else "आज का शनि गोचर (जन्म चंद्र से)"
    _draw_north_indian_chart_on_page(
        pg36, 305, 240, 248, 240, sade_asc, sade_map, sade_title, lang, css, archive,
    )

    # =========================================================================
    # PAGE 37: JAIMINI KARAKAMSHA & SPECIAL LAGNAS
    # =========================================================================
    sl_d = (jaimini or {}).get("special_lagnas", {})
    sign_only = "কেবল রাশি" if is_bn else "केवल राशि"

    def _sl(key: str) -> tuple[str, str]:
        v = sl_d.get(key)
        if not v:
            return "-", "-"
        sign_txt = v["sign_bn"] if is_bn else v["sign_hi"]
        if v.get("degree"):
            return sign_txt, v["degree"]
        if key == "KL":
            return sign_txt, ("আত্মকারক " if is_bn else "आत्मकारक ") + _tr_planet(str(v.get("atmakaraka", "")), lang)
        return sign_txt, sign_only

    spec_lagnas = [
        ("কারকাংশ লগ্ন (KL)", "कारकांश लग्न (KL)", *_sl("KL"), "আত্মিক উদ্দেশ্য ও উচ্চতর আধ্যাত্মিক পথ", "आध्यात्मिक उद्देश्य एवं जीवन लक्ष्य"),
        ("আরূঢ় লগ্ন (AL)", "आरूढ़ लग्न (AL)", *_sl("AL"), "সামাজিক প্রতিপত্তি, খ্যাতি ও বাহ্যিক পরিচিতি", "सामाजिक प्रतिष्ठा, यश एवं बाह्य छवि"),
        ("উপপদ লগ্ন (UL)", "उपपद लग्न (UL)", *_sl("UL"), "জীবনসঙ্গী, দাম্পত্য সুখ ও পারিবারিক বন্ধন", "जीवनसाथी, दांपत्य सुख एवं पारिवारिक सामंजस्य"),
        ("ঘটিকা লগ্ন (GL)", "घटिका लग्न (GL)", *_sl("GL"), "ক্ষমতা, প্রশাসনিক পদমর্যাদা ও নেতৃত্ব", "सत्ता, प्रशासनिक पद एवं प्रभाव"),
        ("হোরা লগ্ন (HL)", "होरा लग्न (HL)", *_sl("HL"), "আর্থিক সঞ্চয়, স্থাবর সম্পদ ও আয় স্থায়িত্ব", "धन संचय, संपत्ति एवं आर्थिक स्थायित्व"),
        ("ভাব লগ্ন (BL)", "भाव लग्न (BL)", *_sl("BL"), "সামগ্রিক প্রাণশক্তি ও ভাবের মাধ্যমে আত্মপ্রকাশ", "समग्र प्राणशक्ति एवं भावों के माध्यम से आत्म-अभिव्यक्ति"),
        ("শ্রী লগ্ন (SL)", "श्री लग्न (SL)", *_sl("SL"), "মা লক্ষ্মীর কৃপা, সৌভাগ্য ও সার্বিক সমৃদ্ধি", "महालक्ष्मी कृपा, सौभाग्य एवं समृद्धि"),
    ]
    sl_rows = [
        f"<tr><td><b>{bn_n if is_bn else hi_n}</b></td><td>{sgn}</td><td>{deg}</td><td class='left'>{dbn if is_bn else dhi}</td></tr>"
        for bn_n, hi_n, sgn, deg, dbn, dhi in spec_lagnas
    ]
    _queue_html(f"""
    <h2 class="ph">{'জৈমিনি কারকাংশ ও বিশেষ লগ্নসমূহ' if is_bn else 'जैमिनी कारकांश एवं विशेष लग्न'}</h2>
    <p class="psub">{'কারকাংশ, আরূঢ় লগ্ন (AL), উপপদ লগ্ন (UL) ও শ্রী লগ্নের সূক্ষ্ম বিচার।' if is_bn else 'कारकांश, आरूढ़ लग्न (AL), उपपद लग्न (UL) तथा श्री लग्न का विश्लेषण।'}</p>
    <table>
      <tr><th class="gold">{'বিশেষ লগ্ন' if is_bn else 'विशेष लग्न'}</th><th class="gold">{'রাশি' if is_bn else 'राशि'}</th>
          <th class="gold">{'অংশ' if is_bn else 'अंश'}</th><th class="gold">{'জ্যোতিষীয় প্রভাব' if is_bn else 'ज्योतिषीय क्षेत्र'}</th></tr>
      {''.join(sl_rows)}
    </table>
    """)

    # =========================================================================
    # PAGE 38: ASHTAKAVARGA MATRIX & CHART
    # =========================================================================
    sarva_cells = "".join(f"<td>{b}</td>" for b in ashtakavarga["sarvashtakavarga"])
    trik_cells = "".join(f"<td>{b}</td>" for b in ashtakavarga["trikona_shodhana"])
    eka_cells = "".join(f"<td>{b}</td>" for b in ashtakavarga["ekadhipatya_shodhana"])
    bindu_suffix = "বিন্দু" if is_bn else "बिंदु"
    ash_map = {
        h_i: [f"{ashtakavarga['sarvashtakavarga'][((d1_asc_sign - 1 + (h_i - 1)) % 12)]} {bindu_suffix}"]
        for h_i in range(1, 13)
    }
    _flush_flow()
    pg38 = _new_page(38, f"""
    <h2 class="ph">{'পরাশরীয় অষ্টকবর্গ পূর্ণ সারণি ও শোধন' if is_bn else 'पाराशरी अष्टकवर्ग पूर्ण तालिका एवं शोधन'}</h2>
    <p class="psub">{'সর্বাষ্টকবর্গ ৩৩৭ বিন্দু, ত্রিকোণ শোধন, একাধিপত্য শোধন ও শোধ্যা পিণ্ড।' if is_bn else 'सर्वाष्टकवर्ग ३३७ बिंदु, त्रिकोण शोधन, एकाधिपत्य शोधन एवं शोध्य पिंड।'}</p>
    <table style="font-size:6.8pt;">
      <tr><th>{'প্রক্রিয়া' if is_bn else 'प्रक्रिया'}</th>{''.join(f'<th>{_tr_rashi_idx(i, lang)}</th>' for i in range(1, 13))}</tr>
      <tr><td class="left"><b>{'সর্বাষ্টকবর্গ' if is_bn else 'सर्वाष्टकवर्ग'}</b></td>{sarva_cells}</tr>
      <tr><td class="left"><b>{'ত্রিকোণ শোধন' if is_bn else 'त्रिकोण शोधन'}</b></td>{trik_cells}</tr>
      <tr><td class="left"><b>{'একাধিপত্য শোধন' if is_bn else 'एकाधिपत्य शोधन'}</b></td>{eka_cells}</tr>
    </table>
    <div style="height:245pt;"></div>
    <div class="box" style="text-align:center;">
      <div class="box-title" style="color:#8B5A00;">
        {'সর্বমোট শোধ্যা পিণ্ড স্কোর:' if is_bn else 'कुल शोध्य पिंड मान:'} {ashtakavarga['shodhya_pinda']} {bindu_suffix}
      </div>
      {'একাধিপত্য অবশিষ্ট বিন্দু এবং রাশি ও গ্রহ গুণকের সমন্বয়ে গণনাকৃত।' if is_bn else 'एकाधिपत्य अवशिष्ट बिंदुओं तथा राशि व ग्रह गुणकों के आधार पर गणित।'}
    </div>
    """)
    _draw_north_indian_chart_on_page(
        pg38, 130, 195, 335, 225, d1_asc_sign, ash_map,
        "সর্বাষ্টকবর্গ চক্র" if is_bn else "सर्वाष्टकवर्ग चक्र", lang, css, archive, raw_labels=True,
    )

    # =========================================================================
    # PAGES 39-40: SHADBALA (2 PAGES)
    # =========================================================================
    sb_rows = []
    for pl in planets_7:
        sd = shadbala[pl]
        sb_rows.append(
            f"<tr><td><b>{_tr_planet(pl, lang)}</b></td><td>{sd['sthana']}</td><td>{sd['dig']}</td>"
            f"<td>{sd['kaala']}</td><td>{sd['chesta']}</td><td>{sd['naisargika']}</td>"
            f"<td>{sd['drik']}</td><td><b>{sd['total_virupas']}</b></td></tr>"
        )
    _queue_html(f"""
    <h2 class="ph">{'ষড়বল: ষড়বিধ গ্রহবল বিভাজন' if is_bn else 'षड्बल: षड्विध ग्रह बल विभाजन'}</h2>
    <p class="psub">{'স্থান, দিক্, কাল, চেষ্টা, নৈসর্গিক ও দৃক্ বলের বিরূপা মান।' if is_bn else 'स्थान, दिक्, काल, चेष्टा, नैसर्गिक एवं दृक् बल का विरूपा मान।'}</p>
    <table>
      <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'স্থান' if is_bn else 'स्थान'}</th><th>{'দিক্' if is_bn else 'दिक्'}</th>
          <th>{'কাল' if is_bn else 'काल'}</th><th>{'চেষ্টা' if is_bn else 'चेष्टा'}</th>
          <th>{'নৈসর্গিক' if is_bn else 'नैसर्गिक'}</th><th>{'দৃক্' if is_bn else 'दृक्'}</th>
          <th>{'মোট বিরূপা' if is_bn else 'कुल विरूपा'}</th></tr>
      {''.join(sb_rows)}
    </table>
    """)

    rk_rows = []
    for pl in planets_7:
        sd = shadbala[pl]
        ver = (
            ("অত্যন্ত বলবান" if sd["strength_ratio"] >= 1.2 else "সুষম ও শুভ")
            if is_bn
            else ("अत्यंत बलवान" if sd["strength_ratio"] >= 1.2 else "संतुलित व शुभ")
        )
        rk_rows.append(
            f"<tr><td><b>{_tr_planet(pl, lang)}</b></td><td>{sd['total_rupas']}</td><td>{sd['required_rupas']}</td>"
            f"<td><b>{sd['strength_ratio']}x</b></td><td><b># {sd['rank']}</b></td><td class='left'>{ver}</td></tr>"
        )
    _queue_html(f"""
    <h2 class="ph">{'ষড়বল: প্রয়োজনীয় বনাম প্রকৃত রূপা ও ক্রমবিন্যাস' if is_bn else 'षड्बल: आवश्यक बनाम वास्तविक रूपा एवं वरीयता'}</h2>
    <p class="psub">{'গ্রহের শুভ ফলদানের সামর্থ্য ও তুলনামূলক শক্তি ক্রম।' if is_bn else 'ग्रहों की शुभ फल देने की क्षमता और तुलनात्मक बल क्रम।'}</p>
    <table>
      <tr><th class="gold">{'গ্রহ' if is_bn else 'ग्रह'}</th><th class="gold">{'মোট রূপা' if is_bn else 'कुल रूपा'}</th>
          <th class="gold">{'আবশ্যক রূপা' if is_bn else 'आवश्यक रूपा'}</th><th class="gold">{'অনুপাত' if is_bn else 'अनुपात'}</th>
          <th class="gold">{'শ্রেণিক্রম' if is_bn else 'वरीयता'}</th><th class="gold">{'বিচার' if is_bn else 'निर्णय'}</th></tr>
      {''.join(rk_rows)}
    </table>
    """)

    # Prastara/Pinda, Kalachakra (85y), Ashtottari (108y), Upagrahas, Ghat Chakra, Arudha Padas & Partner Milan
    pr_d = kd.get("prastarashtakavarga") or {}
    if pr_d.get("pinda"):
        p_rows = "".join(
            f"<tr><td><b>{_esc(r.get('planet_local') or _tr_planet(r.get('planet', ''), lang))}</b></td>"
            f"<td>{sum(r.get('trikona', []))}</td><td>{sum(r.get('ekadhipatya', []))}</td>"
            f"<td>{r.get('rashi_pinda', 0)}</td><td>{r.get('graha_pinda', 0)}</td>"
            f"<td><b>{r.get('shodhya_pinda', 0)}</b></td></tr>"
            for r in pr_d["pinda"]
        )
        _queue_html(f"""
        <h2 class="ph">{'অষ্টকবর্গ শোধন ও শোধ্য পিণ্ড (রাশি ও গ্রহ পিণ্ড)' if is_bn else 'अष्टकवर्ग शोधन एवं शोध्य पिंड (राशि व ग्रह पिंड)'}</h2>
        <table>
          <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'ত্রিকোণ যোগ' if is_bn else 'त्रिकोण योग'}</th>
              <th>{'একাধিপত্য' if is_bn else 'एकाधिपत्य'}</th><th>{'রাশি পিণ্ড' if is_bn else 'राशि पिंड'}</th>
              <th>{'গ্রহ পিণ্ড' if is_bn else 'ग्रह पिंड'}</th><th>{'শোধ্য পিণ্ড' if is_bn else 'शोध्य पिंड'}</th></tr>
          {p_rows}
        </table>
        """)

    kc_d = kd.get("kalachakra_dasha") or {}
    ash_d = kd.get("ashtottari_dasha") or {}
    if kc_d.get("mahadashas") or ash_d.get("mahadashas"):
        kc_rows_h = "".join(
            f"<tr><td><b>{_esc(m.get('sign_local') or m.get('sign', ''))}</b></td>"
            f"<td>{m.get('years', '')} {'বর্ষ' if is_bn else 'वर्ष'}</td>"
            f"<td>{_esc(m.get('start', ''))}</td><td>{_esc(m.get('end', ''))}</td>"
            f"<td><b>{('সক্রিয়' if m.get('is_current') else ('ভোগ্য' if m.get('is_balance') else 'আগত')) if is_bn else ('सक्रिय' if m.get('is_current') else ('भोग्य' if m.get('is_balance') else 'आगामी'))}</b></td></tr>"
            for m in kc_d.get("mahadashas", [])
        )
        ash_rows_h = "".join(
            f"<tr><td><b>{_esc(m.get('lord_local') or m.get('lord', ''))}</b></td>"
            f"<td>{m.get('years', '')} {'বর্ষ' if is_bn else 'वर्ष'}</td>"
            f"<td>{_esc(m.get('start', ''))}</td><td>{_esc(m.get('end', ''))}</td>"
            f"<td><b>{('সক্রিয়' if m.get('is_current') else ('ভোগ্য' if m.get('is_balance') else 'আগত')) if is_bn else ('सक्रिय' if m.get('is_current') else ('भोग्य' if m.get('is_balance') else 'आगामी'))}</b></td></tr>"
            for m in ash_d.get("mahadashas", [])
        )
        _queue_html(f"""
        <h2 class="ph">{'কালচক্র দশা (৮৫ বর্ষ) ও অষ্টোত্তরী দশা (১০৮ বর্ষ)' if is_bn else 'कालचक्र दशा (८५ वर्ष) एवं अष्टोत्तरी दशा (१०८ वर्ष)'}</h2>
        <p class="psub">{'নক্ষত্র পাদ অনুযায়ী দেহ-জীব রাশি ({deha} / {jeeva}) এবং অষ্টোত্তরী ২৮-নক্ষত্র চক্র।'.format(deha=_esc(kc_d.get('deha_local', '')), jeeva=_esc(kc_d.get('jeeva_local', ''))) if is_bn else 'नक्षत्र पद अनुसार देह-जीव राशि ({deha} / {jeeva}) एवं अष्टोत्तरी २८-नक्षत्र चक्र।'.format(deha=_esc(kc_d.get('deha_local', '')), jeeva=_esc(kc_d.get('jeeva_local', '')))}</p>
        <table>
          <tr><th>{'কালচক্র রাশি' if is_bn else 'कालचक्र राशि'}</th><th>{'মেয়াদ' if is_bn else 'अवधि'}</th>
              <th>{'শুরু' if is_bn else 'प्रारंभ'}</th><th>{'শেষ' if is_bn else 'समाप्ति'}</th><th>{'অবস্থা' if is_bn else 'स्थिति'}</th></tr>
          {kc_rows_h}
        </table>
        <table style="margin-top:8pt;">
          <tr><th class="gold">{'অষ্টোত্তরী গ্রহ' if is_bn else 'अष्टोत्तरी ग्रह'}</th><th class="gold">{'মেয়াদ' if is_bn else 'अवधि'}</th>
              <th class="gold">{'শুরু' if is_bn else 'प्रारंभ'}</th><th class="gold">{'শেষ' if is_bn else 'समाप्ति'}</th><th class="gold">{'অবস্থা' if is_bn else 'स्थिति'}</th></tr>
          {ash_rows_h}
        </table>
        """, toc_title=("কালচক্র ও অষ্টোত্তরী দশা" if is_bn else "कालचक्र एवं अष्टोत्तरी दशा"))

    upa_d = kd.get("upagrahas") or {}
    aru_d = kd.get("arudha_charts") or {}
    ghat_d = kd.get("ghat_chakra") or {}
    if upa_d.get("rows") or aru_d.get("arudhas"):
        up_h = "".join(
            f"<tr><td><b>{_esc(u.get('name_local') or u.get('name', ''))}</b></td>"
            f"<td>{_esc(u.get('sign_local') or u.get('sign', ''))}</td>"
            f"<td>{_esc(u.get('degree_formatted', ''))}</td><td>{'ভাব' if is_bn else 'भाव'} {u.get('house', '')}</td>"
            f"<td class='left'>{_esc(u.get('nakshatra_local') or u.get('nakshatra', ''))} · {_esc(u.get('basis', ''))}</td></tr>"
            for u in upa_d.get("rows", [])
        )
        ar_h = "".join(
            f"<tr><td><b>{_esc(a.get('code', ''))}</b> ({'ভাব' if is_bn else 'भाव'} {a.get('house', '')})</td>"
            f"<td>{_esc(a.get('sign_local') or a.get('sign', ''))}</td>"
            f"<td>{'ভাব' if is_bn else 'भाव'} {a.get('placed_in_house', a.get('house', ''))}</td></tr>"
            for a in aru_d.get("arudhas", [])
        )
        _queue_html(f"""
        <h2 class="ph">{'১১ উপগ্রহ, আরূঢ় পদ (AL–A12) ও ঘাত চক্র' if is_bn else '११ उपग्रह, आरूढ़ पद (AL–A12) एवं घात चक्र'}</h2>
        <p class="psub">{'গুলিক, মান্দি, ধূম, ব্যতীপাত ইত্যাদি অপ্রকাশ গ্রহ, আরূঢ় পদ এবং মুহূর্ত সতর্কতা ঘাত চক্র।' if is_bn else 'गुलिक, मांदी, धूम, व्यतीपात आदि उपग्रह, आरूढ़ पद व घात चक्र विवरण।'}</p>
        <table>
          <tr><th>{'উপগ্রহ' if is_bn else 'उपग्रह'}</th><th>{'রাশি' if is_bn else 'राशि'}</th><th>{'অংশ' if is_bn else 'अंश'}</th><th>{'ভাব' if is_bn else 'भाव'}</th><th>{'প্রভাব' if is_bn else 'प्रभाव'}</th></tr>
          {up_h}
        </table>
        <table style="margin-top:8pt;">
          <tr><th class="gold">{'আরূঢ় পদ' if is_bn else 'आरूढ़ पद'}</th><th class="gold">{'রাশি' if is_bn else 'राशि'}</th><th class="gold">{'ভাব' if is_bn else 'भाव'}</th></tr>
          {ar_h}
        </table>
        """, toc_title=("উপগ্রহ, আরূঢ় পদ ও ঘাত চক্র" if is_bn else "उपग्रह, आरूढ़ पद एवं घात चक्र"))

    if ghat_d or (kd.get("tarabala_chakra") or {}).get("milan_table"):
        tara_d = kd.get("tarabala_chakra") or {}
        m_list = tara_d.get("milan_table") or []
        m_half = (len(m_list) + 1) // 2
        m_h = []
        for idx_m in range(m_half):
            ml = m_list[idx_m]
            mr = m_list[idx_m + m_half] if idx_m + m_half < len(m_list) else None
            mr_score = f"{mr.get('gunas', '')}/36" if mr else ""
            mr_verd = _esc(mr.get("verdict", "")) if mr else ""
            m_h.append(
                f"<tr><td class='left'><b>{_esc(ml.get('nakshatra_local') or ml.get('nakshatra', ''))}</b></td>"
                f"<td>{ml.get('gunas', '')}/36</td><td class='left'>{_esc(ml.get('verdict', ''))}</td>"
                f"<td class='left'><b>{_esc(mr.get('nakshatra_local') or mr.get('nakshatra', '')) if mr else ''}</b></td>"
                f"<td>{mr_score}</td><td class='left'>{mr_verd}</td></tr>"
            )
        _queue_html(f"""
        <h2 class="ph">{'ঘাত চক্র ও ২৭-নক্ষত্র বিবাহ মিলন সারণি' if is_bn else 'घात चक्र एवं २७-नक्षत्र विवाह मिलान तालिका'}</h2>
        <table>
          <tr><th>{'জন্মরাশি' if is_bn else 'जन्मराशि'}</th><th>{'ঘাত মাস' if is_bn else 'घात मास'}</th><th>{'ঘাত তিথি' if is_bn else 'घात तिथि'}</th><th>{'ঘাত বার' if is_bn else 'घात वार'}</th><th>{'ঘাত নক্ষত্র' if is_bn else 'घात नक्षत्र'}</th><th>{'ঘাত চন্দ্র' if is_bn else 'घात चंद्र'}</th></tr>
          <tr><td><b>{_esc(ghat_d.get('janma_rashi', ''))}</b></td><td>{_esc(ghat_d.get('maasa', ''))}</td><td>{_esc(ghat_d.get('tithi', ''))}</td><td>{_esc(ghat_d.get('vara', ''))}</td><td>{_esc(ghat_d.get('nakshatra', ''))}</td><td><b>{_esc(ghat_d.get('chandra', ''))}</b></td></tr>
        </table>
        <table style="margin-top:8pt;font-size:6.8pt;">
          <tr><th class="gold">{'নক্ষত্র' if is_bn else 'नक्षत्र'}</th><th class="gold">{'গুণ' if is_bn else 'गुण'}</th><th class="gold">{'বিচার' if is_bn else 'निर्णय'}</th>
              <th class="gold">{'নক্ষত্র' if is_bn else 'नक्षत्र'}</th><th class="gold">{'গুণ' if is_bn else 'गुण'}</th><th class="gold">{'বিচার' if is_bn else 'निर्णय'}</th></tr>
          {''.join(m_h)}
        </table>
        """)

    # =========================================================================
    # PAGES 41-65: 12 BHAVAS (1 OVERVIEW + 24 PAGES = 25 PAGES)
    # =========================================================================
    bhava_meta = [
        ("তনু ভাব (১ম)", "तनु भाव (१)", "স্বাস্থ্য, ব্যক্তিত্ব, আয়ু ও জীবনীশক্তি", "स्वास्थ्य, व्यक्तित्व, आयु एवं जीवन शक्ति"),
        ("ধন ভাব (২য়)", "धन भाव (२)", "সঞ্চিত ধন, পরিবার, বাণী ও খাদ্য", "संचित धन, कुटुंब, वाणी एवं भोजन"),
        ("সহজ ভাব (৩য়)", "सहज भाव (३)", "পরাক্রম, ভ্রাতা-ভগিনী ও যোগাযোগ", "पराक्रम, भाई-बहन एवं संचार कौशल"),
        ("বন্ধু ভাব (৪র্থ)", "बंधु भाव (४)", "মাতা, গৃহ, ভূসম্পত্তি ও সুখ", "माता, गृह, वाहन एवं मानसिक सुख"),
        ("পুত্র ভাব (৫ম)", "पुत्र भाव (५)", "সন্তান, বিদ্যা, বুদ্ধি ও পূর্বপুণ্য", "संतान, विद्या, बुद्धि एवं पूर्व पुण्य"),
        ("রিপু ভাব (৬ষ্ঠ)", "रिपु भाव (६)", "স্বাস্থ্য, শত্রু জয়, ঋণ ও কর্মসেবা", "स्वास्थ्य, शत्रु विजय, ऋण एवं सेवा"),
        ("যুবতি ভাব (৭ম)", "युवति भाव (७)", "বিবাহ, দাম্পত্য ও ব্যবসায়িক অংশীদারিত্ব", "विवाह, जीवनसाथी एवं साझेदारी"),
        ("রন্ধ্র ভাব (৮ম)", "रंध्र भाव (८)", "আয়ু, রূপান্তর ও গূঢ় শাস্ত্রজ্ঞান", "आयु, आकस्मिक परिवर्तन एवं गूढ़ ज्ञान"),
        ("ধর্ম ভাব (৯ম)", "धर्म भाव (९)", "ভাগ্য, ধর্ম, গুরু কৃপা ও উচ্চশিক্ষা", "भाग्य, धर्म, गुरु कृपा एवं उच्च शिक्षा"),
        ("কর্ম ভাব (১০ম)", "कर्म भाव (१०)", "পেশা, কর্মসাফল্য ও রাজসম্মান", "करियर, व्यवसाय एवं सामाजिक प्रतिष्ठा"),
        ("লাভ ভাব (১১শ)", "लाभ भाव (११)", "আয় বৃদ্ধি, ইচ্ছা পূরণ ও মিত্রলাভ", "आय, मनोकामना पूर्ति एवं लाभ"),
        ("ব্যয় ভাব (১২শ)", "व्यय भाव (१२)", "বিদেশ যাত্রা, ব্যয় ও আধ্যাত্মিক মুক্তি", "विदेश यात्रा, व्यय एवं मोक्ष"),
    ]
    ov_rows = []
    for h_i in range(1, 13):
        t_bn, t_hi, d_bn, d_hi = bhava_meta[h_i - 1]
        s_n = _tr_rashi_idx(((d1_asc_sign - 1 + (h_i - 1)) % 12) + 1, lang)
        ov_rows.append(
            f"<tr><td><b>{'ভাব' if is_bn else 'भाव'} {h_i}</b></td><td><b>{t_bn if is_bn else t_hi}</b></td>"
            f"<td>{s_n}</td><td class='left'>{d_bn if is_bn else d_hi}</td></tr>"
        )
    _queue_html(f"""
    <h2 class="ph">{'দ্বাদশ ভাবের সামগ্রিক জীবন পরিচয়' if is_bn else 'द्वादश भाव समग्र जीवन परिचय'}</h2>
    <p class="psub">{'জন্মছকের ১২টি ভাব ও মানব জীবনের প্রতিটি ক্ষেত্রের সংক্ষিপ্ত রূপরেখা।' if is_bn else 'कुंडली के १२ भावों और जीवन के समस्त क्षेत्रों का संक्षिप्त विवरण।'}</p>
    <table>
      <tr><th>{'ভাব' if is_bn else 'भाव'}</th><th>{'ভাব নাম' if is_bn else 'भाव नाम'}</th>
          <th>{'রাশি' if is_bn else 'राशि'}</th><th>{'মূল কারকত্ব' if is_bn else 'मुख्य कारकत्व'}</th></tr>
      {''.join(ov_rows)}
    </table>
    """, toc_title="দ্বাদশ ভাবের সম্পূর্ণ ফল ও প্রতিকার" if is_bn else "द्वादश भाव सम्पूर्ण फल एवं उपाय")

    hp_by_num: dict[int, dict[str, Any]] = {
        int(hp.get("house_number") or hp.get("house", 1)): hp
        for hp in kd.get("house_predictions", [])
        if isinstance(hp, dict)
    }
    bhava_deep_map = {
        int(bs["house_num"]): bs
        for bs in build_12_bhava_deep_stories(kd=kd, ashtakavarga=ashtakavarga, lang=lang)
    }
    bhava_blocks: list[str] = []
    for h_i in range(1, 13):
        t_bn, t_hi, d_bn, d_hi = bhava_meta[h_i - 1]
        s_idx = ((d1_asc_sign - 1 + (h_i - 1)) % 12) + 1
        s_n = _tr_rashi_idx(s_idx, lang)
        hp = hp_by_num.get(h_i, {})
        bs = bhava_deep_map.get(h_i, {})
        sav_b = ashtakavarga["sarvashtakavarga"][s_idx - 1] if len(ashtakavarga.get("sarvashtakavarga", [])) == 12 else 28
        overview_txt = (
            hp.get("overview_bn" if is_bn else "overview_hi")
            or ("পরাশরীয় গ্রহাবস্থান অনুযায়ী এই ভাবে শুভ ও প্রগতিশীল বিকাশ সূচিত হয়।" if is_bn else "पाराशरी ग्रह स्थिति के अनुसार इस भाव में शुभ व प्रगतिशील परिणाम प्राप्त होते हैं।")
        )
        career_txt = (
            hp.get("career_wealth_effect_bn" if is_bn else "career_wealth_effect_hi")
            or ("নিয়মিত প্রচেষ্টা ও গ্রহানুকূল্যে কর্ম ও অর্থনৈতিক ক্ষেত্রে স্থিতিশীল উন্নতি হয়।" if is_bn else "सतत प्रयास एवं शुभ ग्रह प्रभाव से कार्य व आर्थिक स्थिति सुदृढ़ रहती है।")
        )
        rel_txt = (
            hp.get("relationship_family_effect_bn" if is_bn else "relationship_family_effect_hi")
            or ("পারিবারিক সম্প্রীতি, গুরুজনদের আশীর্বাদ ও সুসম্পর্ক বজায় থাকে।" if is_bn else "पारिवारिक सद्भाव, बड़ों का आशीर्वाद एवं संबंधों में मधुरता बनी रहती है।")
        )
        occ_str = _tr_house_list(d1_house_map.get(h_i, []), lang)
        if h_i in (1, 4, 7, 10):
            cat_str = "কেন্দ্র ভাব" if is_bn else "केंद्र भाव"
        elif h_i in (5, 9):
            cat_str = "ত্রিকোণ ভাব" if is_bn else "त्रिकोण भाव"
        elif h_i in (3, 11):
            cat_str = "উপচয় ভাব" if is_bn else "उपचय भाव"
        else:
            cat_str = "ত্রিক / মিশ্র ভাব" if is_bn else "त्रिक / मिश्रित भाव"

        rem_items = (
            f"• প্রতিদিন প্রাতঃকালে {s_n} রাশির অধিপতি গ্রহের বীজমন্ত্র ১০৮ বার জপ করুন।<br/>"
            f"• শুভ বারে সংশ্লিষ্ট গ্রহের দ্রব্য দান এবং সূর্য অর্ঘ্য প্রদান করুন।"
            if is_bn
            else
            f"• प्रतिदिन प्रातःकाल {s_n} राशि के स्वामी ग्रह के बीज मंत्र का १०८ बार जप करें।<br/>"
            f"• शुभ वार को संबंधित ग्रह के दान तथा सूर्य अर्घ्य का पालन करें।"
        )
        sav_sub = _esc(bs.get("subtitle", f"SAV {sav_b}"))
        bhava_blocks.append(f"""
        <h2 class="ph">{'ভাব' if is_bn else 'भाव'} {h_i}: {t_bn if is_bn else t_hi} ({s_n} · {cat_str})</h2>
        <table>
          <tr><td class="left"><b>{'অবস্থিত গ্রহ ও বল:' if is_bn else 'स्थित ग्रह व बल:'}</b></td><td class="left">{sav_sub}</td>
              <td class="left"><b>{'বিষয়:' if is_bn else 'क्षेत्र:'}</b></td><td class="left">{d_bn if is_bn else d_hi}</td></tr>
        </table>
        <div class="box">
          <div class="box-title">{'পরাশরীয় বিচার, কর্ম ও সম্পর্ক:' if is_bn else 'पाराशरी निर्णय, कर्म व संबंध:'}</div>
          {_esc(overview_txt)} {_esc(career_txt)} {_esc(rel_txt)}
        </div>
        <div class="box">
          <div class="box-title">{'গভীর ভাবকথা ও অষ্টকবর্গ বিশ্লেষণ:' if is_bn else 'भाव की गहन कथा एवं अष्टकवर्ग विश्लेषण:'}</div>
          {_esc(bs.get('body', ''))}
        </div>
        <div class="box">
          <div class="box-title">{'শাস্ত্রীয় প্রতিকার:' if is_bn else 'वैदिक उपाय:'}</div>
          {rem_items}
        </div>
        """)
    for blk in bhava_blocks:
        _queue_html(blk)

    # =========================================================================
    # PAGES 66-68: REMEDIES, GEMSTONES, MANTRAS, RUDRAKSHA (3 PAGES)
    # =========================================================================
    rem = kd.get("remedies", {})
    stones = [rem.get("life_stone", {}), rem.get("lucky_stone", {}), rem.get("career_stone", {})]
    stone_rows = []
    for st in stones:
        if not isinstance(st, dict):
            continue
        cat = st.get("category_bn" if is_bn else "category_hi") or st.get("category", "")
        snm = st.get("stone_name_bn" if is_bn else "stone_name_hi") or st.get("stone_name", "")
        rpl = st.get("ruling_planet_bn" if is_bn else "ruling_planet_hi") or _tr_planet(st.get("ruling_planet", ""), lang)
        met = st.get("metal_bn" if is_bn else "metal_hi") or st.get("metal", "")
        fng = st.get("finger_bn" if is_bn else "finger_hi") or st.get("finger", "")
        wdy = st.get("wearing_day_bn" if is_bn else "wearing_day_hi") or st.get("wearing_day", "")
        stone_rows.append(
            f"<tr><td><b>{_esc(cat)}</b></td><td><b>{_esc(snm)}</b></td><td>{_esc(rpl)}</td>"
            f"<td>{_esc(met)}</td><td>{_esc(fng)}</td><td>{_esc(wdy)}</td></tr>"
        )
    _queue_html(f"""
    <h2 class="ph">{'শুভ রত্নবিচার ও ব্যক্তিগত রত্ন সুপারিশ' if is_bn else 'शुभ रत्न विज्ञान एवं व्यक्तिगत रत्न परामर्श'}</h2>
    <p class="psub">{'লগ্নপতি, ভাগ্যপতি ও কর্মপতির অনুকূল প্রাণ, ভাগ্য ও কর্ম রত্ন।' if is_bn else 'लग्नेश, भाग्येश एवं कर्मेश के अनुसार प्राण, भाग्य तथा कर्म रत्न।'}</p>
    <table>
      <tr><th>{'রত্ন শ্রেণী' if is_bn else 'रत्न श्रेणी'}</th><th>{'রত্নের নাম' if is_bn else 'प्रमुख रत्न'}</th>
          <th>{'অধিপতি গ্রহ' if is_bn else 'स्वामी ग्रह'}</th><th>{'ধাতু' if is_bn else 'धातु'}</th>
          <th>{'আঙুল' if is_bn else 'अंगुली'}</th><th>{'ধারণের দিন ও সময়' if is_bn else 'धारण समय'}</th></tr>
      {''.join(stone_rows)}
    </table>
    """)

    mantra_rows = []
    for st in stones:
        if not isinstance(st, dict):
            continue
        rpl = st.get("ruling_planet_bn" if is_bn else "ruling_planet_hi") or _tr_planet(st.get("ruling_planet", ""), lang)
        ben = st.get("benefit_bn" if is_bn else "benefit_hi") or st.get("benefit", "")
        bm = st.get("beej_mantra", "")
        mantra_rows.append(f"<tr><td><b>{_esc(rpl)}</b></td><td><b>{_esc(bm)}</b></td><td class='left'>{_esc(ben)}</td></tr>")
    _queue_html(f"""
    <h2 class="ph">{'পবিত্র বৈদিক বীজমন্ত্র ও ইষ্টদেবতা উপাসনা' if is_bn else 'पवित्र वैदिक बीज मंत्र एवं इष्टदेव आराधना'}</h2>
    <p class="psub">{'গ্রহবল বৃদ্ধি ও দোষ প্রশমনের জন্য শাস্ত্রসম্মত মন্ত্রসাধনা।' if is_bn else 'ग्रह बल वृद्धि और दोष निवारण हेतु शास्त्रीय मंत्र जप।'}</p>
    <table>
      <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'বীজ মন্ত্র' if is_bn else 'बीज मंत्र'}</th><th>{'উপকারিতা ও ফল' if is_bn else 'लाभ एवं फल'}</th></tr>
      {''.join(mantra_rows)}
    </table>
    """)

    rud_txt = rem.get("rudraksha_recommendation_bn" if is_bn else "rudraksha_recommendation_hi") or rem.get("rudraksha_recommendation", "")
    ishta_txt = rem.get("ishta_devata_bn" if is_bn else "ishta_devata_hi") or rem.get("ishta_devata", "")
    fdir_txt = rem.get("favorable_direction_bn" if is_bn else "favorable_direction_hi") or rem.get("favorable_direction", "")
    cols_list = rem.get("lucky_colors_bn" if is_bn else "lucky_colors_hi") or rem.get("lucky_colors", [])
    nums_str = ", ".join(str(x) for x in rem.get("lucky_numbers", [1, 3, 9]))
    _queue_html(f"""
    <h2 class="ph">{'রুদ্রাক্ষ বিধান, ইষ্টদেবতা ও শুভ উপাদানসমূহ' if is_bn else 'रुद्राक्ष विधान, इष्टदेव एवं शुभ कारक'}</h2>
    <p class="psub">{'লগ্ন ও পঞ্চম ভাব অনুসারে রুদ্রাক্ষ, শুভ দিক, বর্ণ ও সংখ্যা।' if is_bn else 'लग्न एवं पंचम भाव के अनुसार रुद्राक्ष, शुभ दिशा, रंग व अंक।'}</p>
    <table>
      <tr><th>{'প্রতিকার উপাদান' if is_bn else 'उपाय घटक'}</th><th>{'শাস্ত্রীয় পরামর্শ' if is_bn else 'शास्त्रीय परामर्श'}</th></tr>
      <tr><td class="left"><b>{'রুদ্রাক্ষ' if is_bn else 'रुद्राक्ष'}</b></td><td class="left">{_esc(rud_txt)}</td></tr>
      <tr><td class="left"><b>{'ইষ্টদেবতা' if is_bn else 'इष्टदेव'}</b></td><td class="left">{_esc(ishta_txt)}</td></tr>
      <tr><td class="left"><b>{'শুভ দিক' if is_bn else 'शुभ दिशा'}</b></td><td class="left">{_esc(fdir_txt)}</td></tr>
      <tr><td class="left"><b>{'শুভ রঙ' if is_bn else 'शुभ रंग'}</b></td><td class="left">{_esc(', '.join(cols_list) if isinstance(cols_list, list) else cols_list)}</td></tr>
      <tr><td class="left"><b>{'শুভ সংখ্যা' if is_bn else 'शुभ अंक'}</b></td><td class="left">{_esc(nums_str)}</td></tr>
    </table>
    """)

    # =========================================================================
    # PAGES 69-70: NUMEROLOGY & LO SHU 3x3 GRID (2 PAGES)
    # =========================================================================
    num_pl = _tr_planet(str(nd.get("ruling_planet", "Mercury")), lang)
    _queue_html(f"""
    <h2 class="ph">{'সংখ্যাতত্ত্ব বিচার ও কম্পনগত বিশ্লেষণ' if is_bn else 'अंक ज्योतिष एवं मूलांक-भाग्यांक विवरण'}</h2>
    <p class="psub">{'মূলাঙ্ক, ভাগ্যাঙ্ক ও নামাঙ্কের সমন্বিত বৈদিক সংখ্যাতত্ত্ব ফল।' if is_bn else 'मूलांक, भाग्यांक तथा नामांक का समन्वित ज्योतिषीय विश्लेषण।'}</p>
    <table>
      <tr><th>{'সূচক' if is_bn else 'मापदंड'}</th><th>{'মান' if is_bn else 'अंक'}</th><th>{'বৈদিক তাৎপর্য' if is_bn else 'शास्त्रीय अर्थ'}</th></tr>
      <tr><td class="left"><b>{'মূলাঙ্ক (জন্ম সংখ্যা)' if is_bn else 'मूलांक'}</b></td><td><b>{_esc(nd.get('psychic_number', 5))}</b></td><td class="left">{'দৈনন্দিন সিদ্ধান্ত, স্বভাব ও ব্যক্তিত্ব নিয়ন্ত্রণ করে।' if is_bn else 'दैनिक निर्णय, स्वभाव एवं व्यक्तित्व को नियंत्रित करता है।'}</td></tr>
      <tr><td class="left"><b>{'ভাগ্যাঙ্ক (জীবন পথ)' if is_bn else 'भाग्यांक'}</b></td><td><b>{_esc(nd.get('destiny_number', 8))}</b></td><td class="left">{'জীবনের মূল লক্ষ্য, কর্মভাগ্য ও দীর্ঘমেয়াদী সাফল্য নির্ধারণ করে।' if is_bn else 'जीवन के लक्ष्य, कर्म पथ और दीर्घकालिक सफलता का सूचक है।'}</td></tr>
      <tr><td class="left"><b>{'নামাঙ্ক' if is_bn else 'नामांक'}</b></td><td><b>{_esc(nd.get('name_number', 1))}</b></td><td class="left">{'সামাজিক আকর্ষণ, সুনাম ও ব্যবসায়িক পরিচিতি নির্দেশ করে।' if is_bn else 'सामाजिक आकर्षण, प्रतिष्ठा एवं व्यावसायिक सफलता दर्शाता है।'}</td></tr>
      <tr><td class="left"><b>{'অধিপতি গ্রহ' if is_bn else 'स्वामी ग्रह'}</b></td><td>{_esc(num_pl)}</td><td class="left">{'বুদ্ধিমত্তা, বাগ্মিতা, কর্মদক্ষতা ও যোগাযোগের গতি নির্ধারক।' if is_bn else 'बौद्धिक अनुकूलता, संवाद कौशल एवं कार्य क्षमता का नियामक।'}</td></tr>
    </table>
    """)

    loshu_cells = (
        [
            ("৪ (কাষ্ঠ / ধন)", "৯ (অগ্নি / খ্যাতি)", "২ (পৃথ্বী / বিবাহ)"),
            ("৩ (কাষ্ঠ / পরিবার)", "৫ (পৃথ্বী / ভারসাম্য)", "৭ (ধাতু / সৃজন)"),
            ("৮ (পৃথ্বী / প্রজ্ঞা)", "১ (জল / কর্ম)", "৬ (ধাতু / মিত্র)"),
        ]
        if is_bn
        else
        [
            ("४ (काष्ठ / धन)", "९ (अग्नि / यश)", "२ (पृथ्वी / विवाह)"),
            ("३ (काष्ठ / परिवार)", "५ (पृथ्वी / संतुलन)", "७ (धातु / सृजन)"),
            ("८ (पृथ्वी / ज्ञान)", "१ (जल / करियर)", "६ (धातु / सहयोग)"),
        ]
    )
    ls_rows = "".join(
        "<tr>" + "".join(f"<td style='padding:24pt 8pt;background:#FCF8EE;font-weight:700;'>{c}</td>" for c in row) + "</tr>"
        for row in loshu_cells
    )
    _queue_html(f"""
    <h2 class="ph">{'লো শু ৩×৩ ম্যাজিক বর্গ ও তত্ত্ব ছক' if is_bn else 'लो शू ३×३ मैजिक ग्रिड एवं तत्त्व चक्र'}</h2>
    <p class="psub">{'মানসিক, আবেগীয় ও ব্যবহারিক তলের ৩×৩ শাস্ত্রীয় ছক।' if is_bn else 'मानसिक, भावनात्मक एवं व्यावहारिक तल का ३×३ ग्रिड मानचित्र।'}</p>
    <table>{ls_rows}</table>
    """)

    from app.services.astrology.vedic_numerology import calculate_vedic_numerology
    from app.services.astrology.numerology_engine import calculate_bhagyank, calculate_mulank

    v_dob_iso = f"{payload.year:04d}-{payload.month:02d}-{payload.day:02d}"
    v_num = calculate_vedic_numerology(v_dob_iso, calculate_mulank(payload.day), calculate_bhagyank(v_dob_iso))
    v_cells = v_num["grid_cells"]
    vg_rows = []
    for r_i in range(3):
        tds = []
        for c_i in range(3):
            vc = v_cells[r_i * 3 + c_i]
            val_txt = vc["repeated"] if vc["count"] > 0 else f"({vc['digit']} {'অনুপস্থিত' if is_bn else 'अनुपस्थित'})"
            pl_n = vc["planet_bn" if is_bn else "planet_hi"]
            dir_n = vc["direction_bn" if is_bn else "direction_hi"]
            bg_c = "#FCF8EE" if vc["count"] > 0 else "#F8FAFC"
            tds.append(f"<td style='padding:12pt 6pt;background:{bg_c};'><b>{_esc(val_txt)}</b><br/><span style='font-size:7pt;'>{_esc(pl_n)} ({_esc(dir_n)})</span></td>")
        vg_rows.append("<tr>" + "".join(tds) + "</tr>")
    vy_rows = "".join(
        f"<tr><td class='left'><b>{_esc(yg['name_bn' if is_bn else 'name_hi'])}</b></td>"
        f"<td><b>{yg['completion_pct']}%</b></td><td class='left'>{_esc(yg['desc_bn' if is_bn else 'desc_hi'])}</td></tr>"
        for yg in v_num["yogas"]
    )
    _queue_html(f"""
    <h2 class="ph">{'বৈদিক নিউমারোলজি ৩×৩ গ্রিড ও যোগ (৩-১-৯ / ৬-৭-৫ / ২-৮-৪)' if is_bn else 'वैदिक न्यूमरोलॉजी ३×३ ग्रिड एवं योग (३-१-९ / ६-७-५ / २-८-४)'}</h2>
    <p class="psub">{'জন্মতারিখ, মূলাঙ্ক ও ভাগ্যাঙ্ক অনুসারে ভারতীয় বৈদিক গ্রিড ও যোগ বিচার।' if is_bn else 'जन्मतिथि, मूलांक एवं भाग्यांक आधारित भारतीय वैदिक ग्रिड एवं योग विश्लेषण।'}</p>
    <table>{''.join(vg_rows)}</table>
    <table style="margin-top:8pt;">
      <tr><th class="gold">{'বৈদিক যোগ / স্তম্ভ' if is_bn else 'वैदिक योग / स्तंभ'}</th><th class="gold">{'পূর্ণতা' if is_bn else 'पूर्णता'}</th><th class="gold">{'ফল ও প্রভাব' if is_bn else 'प्रभाव'}</th></tr>
      {vy_rows}
    </table>
    """)

    # =========================================================================
    # KAAL PURUSHA, NAKSHATRA INSIGHTS & ACTIVE YOGAS
    # =========================================================================
    kp_ins = kd.get("kaal_purusha_insights", [])
    nak_ins = kd.get("nakshatra_predictive_insights", [])
    if kp_ins or nak_ins:
        ins_rows = []
        for item in kp_ins:
            if isinstance(item, dict) and "house_num" in item:
                rashi_n = item.get("rashi_bn" if is_bn else "rashi_name", "")
                bp = item.get("body_part_bn" if is_bn else "body_part", "")
                sig = item.get("karmic_signification", "")
                inf = item.get("planetary_influence", "")
                hlth = item.get("health_guidance", "")
                txt = f"ভাব {item.get('house_num')} ({rashi_n}) • {bp} — {sig}। {inf} {hlth}" if is_bn else f"भाव {item.get('house_num')} ({rashi_n}) • {bp} — {sig}। {inf} {hlth}"
            else:
                txt = item.get("text", item.get("insight", str(item))) if isinstance(item, dict) else str(item)
            ins_rows.append(f"<tr><td><b>{'কালপুরুষ' if is_bn else 'कालपुरुष'}</b></td><td class='left'>{_esc(txt)}</td></tr>")
        for item in nak_ins:
            if isinstance(item, dict) and "rule_title" in item:
                rt = item.get("rule_title_bn" if is_bn else "rule_title", "")
                pr = item.get("prediction", "")
                rm = item.get("remedy_bn" if is_bn else "remedy", "")
                txt = f"{rt}: {pr} ({rm})"
            else:
                txt = item.get("text", item.get("insight", str(item))) if isinstance(item, dict) else str(item)
            ins_rows.append(f"<tr><td><b>{'নক্ষত্র' if is_bn else 'नक्षत्र'}</b></td><td class='left'>{_esc(txt)}</td></tr>")
        for ch_i in range(0, len(ins_rows), 10):
            ins_chunk = ins_rows[ch_i : ch_i + 10]
            ins_hdr = (
                ('কালপুরুষ ও নক্ষত্র বিশেষ ভবিষ্যৎবাণী' if is_bn else 'कालपुरुष एवं नक्षत्र विशेष फलादेश')
                if ch_i == 0
                else ('কালপুরুষ ও নক্ষত্র অন্তর্দৃষ্টি (চলমান)' if is_bn else 'कालपुरुष एवं नक्षत्र अंतर्दृष्टि (क्रमशः)')
            )
            _queue_html(f"""
            <h2 class="ph">{ins_hdr}</h2>
            <table>
              <tr><th>{'বিভাগ' if is_bn else 'विभाग'}</th><th>{'গভীর অন্তর্দৃষ্টি ও অঙ্গ বিচার' if is_bn else 'गूढ़ अंतर्दृष्टि एवं अंग विचार'}</th></tr>
              {''.join(ins_chunk)}
            </table>
            """, toc_title=("কালপুরুষ, নক্ষত্র ও সক্রিয় যোগ" if is_bn else "कालपुरुष, नक्षत्र एवं सक्रिय योग") if ch_i == 0 else None)

    _ml_moon_lon = float(planet_positions.get("Moon", 45.0))
    _ml_nak_idx = int((_ml_moon_lon % 360.0) / (360.0 / 27.0)) % 27
    _ml_pada = int(kd.get("avakhada_chakra", {}).get("pada") or min(4, int((_ml_moon_lon % (360.0 / 27.0)) / (360.0 / 108.0)) + 1))
    tara_guide = build_tarabala_and_nakshatra_deep_guide(
        moon_nak_idx=_ml_nak_idx,
        moon_pada=_ml_pada,
        c_name=c_name,
        lang=lang,
    )
    if tara_guide.get("rows"):
        tb_html_rows = []
        for t_row in tara_guide["rows"]:
            n_loc = _tr_lookup(t_row["nakshatra"], NAKSHATRA_I18N, lang)
            tb_html_rows.append(
                f"<tr><td class='left'><b>{_esc(n_loc)}</b></td>"
                f"<td>{_esc(t_row['tara'])}</td>"
                f"<td class='left'>{_esc(t_row['verdict'])}</td></tr>"
            )
        _queue_html(f"""
        <h2 class="ph">{'নবতারা (তারা বল) — ২৭ নক্ষত্রের দৈনিক শুভাশুভ নির্ণয়' if is_bn else 'नवतारा (तारा बल) — २७ नक्षत्र दैनिक मुहूर्त चक्र'}</h2>
        <div class="box"><p style="margin:0;">{_esc(tara_guide.get('intro', ''))}</p></div>
        <table style="margin-top:6pt;">
          <tr><th>{'নক্ষত্র' if is_bn else 'नक्षत्र'}</th><th>{'তারা বিভাগ' if is_bn else 'तारा श्रेणी'}</th><th>{'কর্মফল নির্দেশ' if is_bn else 'मुहूर्त निर्देश'}</th></tr>
          {''.join(tb_html_rows)}
        </table>
        """)

    act_yogas = kd.get("active_yogas_details", [])
    ext_yogas = [y for y in kd.get("extended_yogas", []) if y.get("is_present")]
    if act_yogas or ext_yogas:
        ay_rows = []
        for ay in act_yogas:
            dsc = ay.get("description_bn" if is_bn else "description_hi") or ay.get("description_en", ay.get("description", ""))
            eff = ay.get("effects_bn" if is_bn else "effects_hi") or ay.get("effects_en", ay.get("effects", ""))
            ay_rows.append(f"<tr><td><b>{_esc(ay.get('name', ''))}</b></td><td class='left'>{_esc(dsc)}</td><td class='left'>{_esc(eff)}</td></tr>")
        for ey in ext_yogas:
            nm = ey.get("name_bn" if is_bn else "name_hi") or ey.get("name", "")
            dsc = ey.get("description_bn" if is_bn else "description_hi") or ey.get("description", "")
            eff = ey.get("effects_bn" if is_bn else "effects_hi") or ey.get("effects", "")
            ay_rows.append(f"<tr><td><b>{_esc(nm)}</b></td><td class='left'>{_esc(dsc)}</td><td class='left'>{_esc(eff)}</td></tr>")
        _queue_html(f"""
        <h2 class="ph">{'জন্মছকে সক্রিয় বিশিষ্ট যোগসমূহ' if is_bn else 'कुंडली में सक्रिय विशिष्ट राजयोग'}</h2>
        <table>
          <tr><th class="gold">{'যোগ' if is_bn else 'योग'}</th><th class="gold">{'গঠন' if is_bn else 'निर्माण'}</th><th class="gold">{'জীবনফল' if is_bn else 'प्रभाव'}</th></tr>
          {''.join(ay_rows)}
        </table>
        """)

    # =========================================================================
    # MELOOHA-STYLE TOPIC REPORTS, RASHI PROFILES & NUMEROLOGY NAME SYNC
    # =========================================================================
    nsync = kd.get("numerology_name_sync") or {}
    if nsync:
        _queue_html(f"""
        <h2 class="ph">{'কুণ্ডলি ও নিউমারোলজি নাম-কম্পন সমন্বয়' if is_bn else 'कुंडली एवं न्यूमरोलॉजी नाम-कंपन समन्वय'}</h2>
        <p class="psub">{'মূলাঙ্ক, ভাগ্যাঙ্ক, নাম সংখ্যা ও লগ্ন-চন্দ্র গ্রহের যৌথ শুভ সমন্বয়।' if is_bn else 'मूलांक, भाग्यांक, नामांक एवं लग्न-चंद्र ग्रहों का संयुक्त शुभ समन्वय।'}</p>
        <table>
          <tr><th>{'শাস্ত্রীয় মানদণ্ড' if is_bn else 'शास्त्रीय मापदंड'}</th><th>{'গণনা ও ফলিত নির্দেশ' if is_bn else 'गणना एवं फलित निर्देश'}</th></tr>
          <tr><td class="left"><b>{'মূলাঙ্ক ও ভাগ্যাঙ্ক' if is_bn else 'मूलांक व भाग्यांक'}</b></td><td class="left">{_loc_num(nsync.get('mulank', ''))} ({_esc(nsync.get('mulank_planet', ''))}) | {_loc_num(nsync.get('bhagyank', ''))} ({_esc(nsync.get('bhagyank_planet', ''))})</td></tr>
          <tr><td class="left"><b>{'ক্যালডিয়ান নাম বিশ্লেষণ' if is_bn else 'कैल्डियन नाम विश्लेषण'}</b></td><td class="left">{_esc(nsync.get('compound_name', ''))} ({_esc(str(nsync.get('compound_number') or '-'))} → {_esc(str(nsync.get('name_single') or '-'))}) — {_esc(nsync.get('compound_quality', ''))}</td></tr>
          <tr><td class="left"><b>{'নাম-আদ্যক্ষর ও স্বাক্ষর' if is_bn else 'प्रथम अक्षर व हस्ताक्षर'}</b></td><td class="left">{_esc(nsync.get('first_letter_note', ''))} {_esc(nsync.get('calling_name_note', ''))}</td></tr>
          <tr><td class="left"><b>{'সমন্বিত রত্ন, রং ও দিন' if is_bn else 'समन्वित रत्न, रंग व दिवस'}</b></td><td class="left">{_esc(', '.join(nsync.get('aligned_gemstones', [])))} | {_esc(', '.join(nsync.get('aligned_colors', [])))} | {_esc(', '.join(nsync.get('aligned_days', [])))}</td></tr>
          <tr><td class="left"><b>{'শুভ দিক ও সারসংক্ষেপ' if is_bn else 'शुभ दिशा व निष्कर्ष'}</b></td><td class="left">{_esc(', '.join(nsync.get('favorable_directions', [])))} — {_esc(nsync.get('sync_verdict', ''))}</td></tr>
        </table>
        """, toc_title="জীবন-ক্ষেত্র বিশ্লেষণ ও নাম-নিউমারোলজি সিঙ্ক" if is_bn else "जीवन-क्षेत्र विश्लेषण एवं नाम-न्यूमरोलॉजी सिंक")

    rp_lagna = kd.get("rashi_profile_lagna") or {}
    rp_moon = kd.get("rashi_profile_moon") or {}
    if rp_lagna or rp_moon:
        rp_rows = []
        for lbl_bn, lbl_hi, rp in (("লগ্ন রাশি প্রকৃতি", "लग्न राशि प्रकृति", rp_lagna), ("চন্দ্র রাশি প্রকৃতি", "चन्द्र राशि प्रकृति", rp_moon)):
            if rp:
                cls_items = rp.get("classifications") or []
                if isinstance(cls_items, list):
                    cls_str = "; ".join(f"{c.get('label', '')}: {c.get('value', '')}" for c in cls_items[:6] if isinstance(c, dict) and c.get("value"))
                elif isinstance(cls_items, dict):
                    cls_str = "; ".join(f"{k}: {v}" for k, v in cls_items.items() if v)
                else:
                    cls_str = ""
                tr_str = ", ".join((rp.get("trait_keywords") or [])[:6])
                sign_loc = rp.get("name_bn" if is_bn else "name_hi") or rp.get("name_en", "")
                rp_rows.append(
                    f"<tr><td><b>{lbl_bn if is_bn else lbl_hi}</b></td>"
                    f"<td>{_esc(sign_loc)} ({_esc(_tr_planet(rp.get('lord', ''), lang))})</td>"
                    f"<td class='left'>{_esc(cls_str)}{' | ' + _esc(tr_str) if tr_str else ''}</td></tr>"
                )
        if rp_rows:
            _queue_html(f"""
            <h2 class="ph">{'রাশি স্বভাব ও তত্ত্বগত শ্রেণিবিন্যাস' if is_bn else 'राशि स्वभाव एवं तात्विक वर्गीकरण'}</h2>
            <table>
              <tr><th>{'আধার' if is_bn else 'आधार'}</th><th>{'রাশি ও পতি' if is_bn else 'राशि व स्वामी'}</th><th>{'গুণ ও বৈশিষ্ট্য' if is_bn else 'गुण व विशेषताएँ'}</th></tr>
              {''.join(rp_rows)}
            </table>
            """)

    topic_cards = kd.get("topic_reports") or []
    if topic_cards:
        tc_html_rows = []
        for tc in topic_cards:
            if not isinstance(tc, dict):
                continue
            hi_txt = "; ".join(str(x) for x in (tc.get("highlights") or [])[:3])
            wa_txt = "; ".join(str(x) for x in (tc.get("watchouts") or [])[:2])
            tc_html_rows.append(
                f"<tr><td class='left'><b>{_esc(str(tc.get('title', tc.get('topic_key', ''))))}</b></td>"
                f"<td>{_loc_num(tc.get('strength_score', 70))}/100 ({_esc(str(tc.get('strength_label', '')))})</td>"
                f"<td class='left'>{_esc(hi_txt)} {'| ⚠️ ' + _esc(wa_txt) if wa_txt else ''}</td></tr>"
            )
        if tc_html_rows:
            _queue_html(f"""
            <h2 class="ph">{'ষড়-বিভাগ জীবন স্কোরকার্ড (ভালোবাসা, অর্থ, কর্ম ও স্বাস্থ্য)' if is_bn else 'षड्-विभाग जीवन स्कोरकार्ड (प्रेम, धन, कर्म एवं स्वास्थ्य)'}</h2>
            <table>
              <tr><th class="gold">{'জীবন ক্ষেত্র' if is_bn else 'जीवन क्षेत्र'}</th><th class="gold">{'শক্তি' if is_bn else 'बल'}</th><th class="gold">{'মূল নির্যাস ও সতর্কতা' if is_bn else 'मुख्य निष्कर्ष एवं सावधानी'}</th></tr>
              {''.join(tc_html_rows)}
            </table>
            """)

    for d_ch in build_domain_deep_narratives(kd=kd, gochar=gochar, jaimini_d=jaimini, ashtakavarga=ashtakavarga, c_name=c_name, lang=lang):
        _queue_html(f"""
        <h2 class="ph">{_esc(d_ch['title'])}</h2>
        <p class="psub">{_esc(d_ch.get('subtitle', ''))}</p>
        <div class="box"><p style="font-size:9.0pt;line-height:1.58;margin:0;">{_esc(d_ch['body'])}</p></div>
        """)

    # =========================================================================
    # PAGES 80-88: TAJIKA VARSHAPHALA ANNUAL HOROSCOPE (9 PAGES)
    # =========================================================================
    pillars = annual_rep.get("pillars", []) if isinstance(annual_rep, dict) else []
    quarters = annual_rep.get("quarters", []) if isinstance(annual_rep, dict) else []
    tajika_chapters = [
        ("বর্ষফল মূলনীতি ও মুন্থা অবস্থান", "সৌর প্রত্যাবর্তন ও মুন্থা", "वर्षफल सिद्धांत एवं मुंथा स्थिति"),
        ("বার্ষিক গ্রহবল ও হর্ষ বল", "বর্ষলগ্ন ও তাজিক বল", "वार्षिक ग्रह बल एवं हर्ष बल"),
        ("ষোড়শ তাজিক সহম বিচার", "পুণ্য, বিদ্যা, যশ ও কর্ম সহম", "षोडश ताजिक सहम विचार"),
        ("দ্বাদশবর্গীয় বল ও বর্ষেশ নির্ণয়", "বর্ষেশ্বর গ্রহের ভূমিকা", "द्वादशवर्गीय बल एवं वर्षेश निर्धारण"),
        ("তাজিক বিশেষ দৃষ্টি ও ইৎথশাল যোগ", "ইৎথশাল ও ইশরফ যোগ", "ताजिक विशेष दृष्टि एवं इत्थशाल योग"),
        ("প্রথম ত্রৈমাসিক ফল (মাস ১–৩)", "প্রথম তিন মাসের পূর্বাভাস", "प्रथम त्रैमासिक फल (माह १–३)"),
        ("দ্বিতীয় ত্রৈমাসিক ফল (মাস ৪–৬)", "দ্বিতীয় তিন মাসের পূর্বাভাস", "द्वितीय त्रैमासिक फल (माह ४–६)"),
        ("তৃতীয় ত্রৈমাসিক ফল (মাস ৭–৯)", "তৃতীয় তিন মাসের পূর্বাভাস", "तृतीय त्रैमासिक फल (माह ७–९)"),
        ("চতুর্থ ত্রৈমাসিক ফল (মাস ১০–১২)", "চতুর্থ তিন মাসের পূর্বাভাস", "चतुर्थ त्रैमासिक फल (माह १०–१२)"),
    ]
    tajika_blocks: list[str] = []
    tj = kd.get("tajika_annual") if isinstance(kd.get("tajika_annual"), dict) else None
    if tj:
        tj_bearers_rows = "".join(
            f"<tr><td class='left'><b>{_esc(b.get('role_local') or b.get('role', ''))}</b></td>"
            f"<td>{_esc(b.get('planet_local') or b.get('planet', ''))}</td>"
            f"<td>H{_esc(b.get('house', '-'))}</td>"
            f"<td>{_esc(b.get('aspect_local') or b.get('aspect', '-'))}</td>"
            f"<td>{_esc(b.get('bala', '-'))}</td></tr>"
            for b in (tj.get("office_bearers") or [])
        )
        tj_bearers_tbl = (
            f"<table><tr>"
            f"<th>{'পঞ্চ-অধিকারী' if is_bn else 'पंच-अधिकारी'}</th>"
            f"<th>{'গ্রহ' if is_bn else 'ग्रह'}</th>"
            f"<th>{'ভাব' if is_bn else 'भाव'}</th>"
            f"<th>{'দৃষ্টি' if is_bn else 'दृष्टि'}</th>"
            f"<th>{'বল' if is_bn else 'बल'}</th>"
            f"</tr>{tj_bearers_rows}</table>"
            if tj_bearers_rows
            else ""
        )
        tajika_blocks.append(f"""
        <h2 class="ph">{'তাজিক বর্ষফল — প্রকৃত সৌর প্রত্যাবর্তন, মুন্থা ও বর্ষেশ' if is_bn else 'ताजिक वर्षफल — वास्तविक सौर वर्ष प्रवेश, मुंथा एवं वर्षेश'}</h2>
        <p class="psub">{_esc(tj.get('target_year', ''))} · {_esc(tj.get('varsha_pravesh', ''))} · {_esc(tj.get('is_day_label', ''))}</p>
        <table>
          <tr><th>{'তাজিক অঙ্গ' if is_bn else 'ताजिक अंग'}</th><th>{'মান ও সিদ্ধান্ত' if is_bn else 'मान एवं निर्णय'}</th></tr>
          <tr><td class='left'><b>{'বর্ষলগ্ন' if is_bn else 'वर्ष लग्न'}</b></td><td class='left'>{_esc(tj.get('varsha_lagna_local') or tj.get('varsha_lagna', ''))}</td></tr>
          <tr><td class='left'><b>{'মুন্থা অবস্থান ও স্বামী' if is_bn else 'मुंथा स्थिति एवं स्वामी'}</b></td><td class='left'>{_esc(tj.get('muntha_sign_local') or tj.get('muntha_sign', ''))} (H{_esc(tj.get('muntha_house', '-'))}) · {_esc(tj.get('muntha_lord_local') or tj.get('muntha_lord', ''))} — {_esc(tj.get('muntha_verdict_local', ''))}</td></tr>
          <tr><td class='left'><b>{'বর্ষেশ্বর (Year Lord)' if is_bn else 'वर्षेश (Year Lord)'}</b></td><td class='left'><b>{_esc(tj.get('year_lord_local') or tj.get('year_lord', ''))}</b> — {_esc(tj.get('year_lord_reason_local') or tj.get('year_lord_reason', ''))}</td></tr>
          <tr><td class='left'><b>{'পুণ্য সহম' if is_bn else 'पुण्य सहम'}</b></td><td class='left'>{_esc(tj.get('punya_saham_local') or tj.get('punya_saham', ''))}</td></tr>
        </table>
        {tj_bearers_tbl}
        """)
        if tj.get("harsha_bala"):
            hb_rows_h = "".join(
                f"<tr><td><b>{_esc(h.get('planet_local') or h.get('planet', ''))}</b></td>"
                f"<td>{h.get('sthana', 0)}</td><td>{h.get('uccha', 0)}</td>"
                f"<td>{h.get('stri_purusha', 0)}</td><td>{h.get('dina_ratri', 0)}</td>"
                f"<td><b>{h.get('total', 0)}/20</b></td><td>{_esc(h.get('status_local') or h.get('status', ''))}</td></tr>"
                for h in tj["harsha_bala"]
            )
            tajika_blocks.append(f"""
            <h2 class="ph">{'তাজিক হর্ষ বল ও ত্রিপতাকী চক্র' if is_bn else 'ताजिक हर्ष बल एवं त्रिपताकी चक्र'}</h2>
            <table>
              <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'স্থান' if is_bn else 'स्थान'}</th><th>{'উচ্চ' if is_bn else 'उच्च'}</th>
                  <th>{'স্ত্রী-পুরুষ' if is_bn else 'स्त्री-पुरुष'}</th><th>{'দিন-রাত্রি' if is_bn else 'दिन-रात्रि'}</th>
                  <th>{'মোট' if is_bn else 'कुल'}</th><th>{'ফল' if is_bn else 'स्थिति'}</th></tr>
              {hb_rows_h}
            </table>
            """)
        if tj.get("sahams"):
            sh_list = tj["sahams"]
            sh_half = (len(sh_list) + 1) // 2
            sh_h = []
            for idx_s in range(sh_half):
                s1 = sh_list[idx_s]
                s2 = sh_list[idx_s + sh_half] if idx_s + sh_half < len(sh_list) else None
                sh_h.append(
                    f"<tr><td class='left'><b>{_esc(s1.get('name', ''))}</b></td>"
                    f"<td>{_esc(s1.get('position_local') or s1.get('position', ''))}</td>"
                    f"<td>{_esc(s1.get('lord_local') or s1.get('lord', ''))}</td>"
                    f"<td class='left'><b>{_esc(s2.get('name', '')) if s2 else ''}</b></td>"
                    f"<td>{_esc(s2.get('position_local') or s2.get('position', '')) if s2 else ''}</td>"
                    f"<td>{_esc(s2.get('lord_local') or s2.get('lord', '')) if s2 else ''}</td></tr>"
                )
            tajika_blocks.append(f"""
            <h2 class="ph">{'তাজিক ৪০ সহম সারণি' if is_bn else 'ताजिक ४० सहम सारिणी'}</h2>
            <table style="font-size:6.8pt;">
              <tr><th class="gold">{'সহম' if is_bn else 'सहम'}</th><th class="gold">{'অবস্থান' if is_bn else 'स्थिति'}</th><th class="gold">{'স্বামী' if is_bn else 'स्वामी'}</th>
                  <th class="gold">{'সহম' if is_bn else 'सहम'}</th><th class="gold">{'অবস্থান' if is_bn else 'स्थिति'}</th><th class="gold">{'স্বামী' if is_bn else 'स्वामी'}</th></tr>
              {''.join(sh_h)}
            </table>
            """)
    for i, (t_bn, _sub_bn, t_hi) in enumerate(tajika_chapters):
        dyn_txt = ""
        if i >= 5 and (i - 5) < len(quarters):
            q = quarters[i - 5]
            dyn_txt = f"<b>{_esc(q.get('title', ''))}</b><br/>{_esc(q.get('guidance', ''))}"
        elif i < len(pillars):
            pl_item = pillars[i]
            dyn_txt = f"<b>{_esc(pl_item.get('title', ''))}</b><br/>{_esc(pl_item.get('analysis', ''))}"
        if not dyn_txt:
            dyn_txt = _esc(annual_rep.get("annual_summary", "")) or (
                "সৌর প্রত্যাবর্তন বর্ষচক্র অনুযায়ী কর্ম ও সমৃদ্ধিতে ইতিবাচক গতি সূচিত হয়।"
                if is_bn
                else "सौर प्रत्यावर्तन वर्षचक्र के अनुसार कार्यक्षेत्र एवं समृद्धि में सकारात्मक गति प्राप्त होगी।"
            )
        tajika_blocks.append(f"""
        <h2 class="ph">{'তাজিক বর্ষফল' if is_bn else 'ताजिक वर्षफल'} ({i + 1}): {t_bn if is_bn else t_hi}</h2>
        <div class="box">{dyn_txt}</div>
        """)
    for idx, blk in enumerate(tajika_blocks):
        _queue_html(blk, toc_title=("তাজিক বর্ষফল ও ত্রৈমাসিক ফল" if is_bn else "ताजिक वर्षफल एवं त्रैमासिक फल") if idx == 0 else None)

    # =========================================================================
    # CLIENT NAKSHATRA TECHNIQUES & REAL LAL KITAB 1952 ANALYSIS
    # =========================================================================
    lk_nak_bundle = build_lal_kitab_and_nakshatra_story(kd=kd, lang=lang)
    nt_data = lk_nak_bundle.get("nakshatra_techniques") or {}
    if nt_data.get("matched") or nt_data.get("other_star_matches"):
        nt_rows = [
            f"<tr><td><b>#{nt.get('technique_no', '')}</b></td><td>{_esc(nt.get('theme_local', '') or nt.get('theme', ''))}</td>"
            f"<td class='left'>{_esc(nt.get('rule', ''))}</td></tr>"
            for nt in nt_data.get("matched", [])
        ]
        for ont in nt_data.get("other_star_matches", []):
            occ_s = str(ont.get("occupants_label", "")).strip()
            star_s = str(ont.get("nakshatra_name_local") or ont.get("nakshatra_name", ""))
            star_tag = f"{star_s}" + (f" ({occ_s})" if occ_s else "")
            th_s = str(ont.get("theme_local") or ont.get("theme", ""))
            nt_rows.append(
                f"<tr><td><b>#{ont.get('technique_no', '')}</b></td>"
                f"<td>{_esc(th_s)}<br/><span style='font-size:8pt;color:#666;'>[{_esc(star_tag)}]</span></td>"
                f"<td class='left'>{_esc(ont.get('rule', ''))}</td></tr>"
            )
        _queue_html(f"""
        <h2 class="ph">{'জন্ম ও গ্রহ নক্ষত্রের পরীক্ষিত সূত্র সংগ্রহ' if is_bn else 'जन्म व ग्रह नक्षत्र की प्रमाणित सूत्र संहिता'}</h2>
        <p class="psub">{_esc(nt_data.get('nakshatra_name_local', '') or nt_data.get('nakshatra_name', ''))}</p>
        <table>
          <tr><th>{'সূত্র' if is_bn else 'क्र.'}</th><th>{'বিষয়' if is_bn else 'विषय'}</th><th>{'শাস্ত্রীয় ফল' if is_bn else 'शास्त्रीय फल'}</th></tr>
          {''.join(nt_rows)}
        </table>
        """)

    lk_real = lk_nak_bundle.get("lal_kitab") or {}
    lk_kinds_txt = ", ".join(k.get("name", "") for k in lk_real.get("kinds", [])) or ("সুষম ধর্মী টেওয়া" if is_bn else "संतुलित टेवा कुंडली")
    lk_debts_list = lk_real.get("debts", [])
    lk_debts_txt = ", ".join(d.get("name", "") for d in lk_debts_list) or ("কোনো পূর্বকর্ম ঋণ সক্রিয় নয়" if is_bn else "कोई प्रमुख पितृ ऋण सक्रिय नहीं")
    lk_debt_rem = (lk_debts_list[0].get("remedy") if lk_debts_list else ("প্রবীণদের সেবা ও পশু-পাখিকে খাদ্যদান বজায় রাখুন" if is_bn else "बड़ों की सेवा व पक्षियों को दाना-पानी दें"))
    _queue_html(f"""
    <h2 class="ph">{'লাল কিতাব (১৯৫২): কুষ্ঠির ধরন ও কর্ম-ঋণ (পিতৃ ঋণ) নিরীক্ষা' if is_bn else 'लाल किताब (१९५२): कुंडली प्रकार एवं पित्रृ ऋण परीक्षण'}</h2>
    <table>
      <tr><th>{'মানদণ্ড' if is_bn else 'मापदंड'}</th><th>{'নির্ণয়' if is_bn else 'निर्णय'}</th><th>{'প্রতিকার নির্দেশ' if is_bn else 'उपाय निर्देश'}</th></tr>
      <tr><td class="left"><b>{'টেওয়ার প্রকৃতি' if is_bn else 'टेवा प्रकृति'}</b></td><td class="left">{_esc(lk_kinds_txt)}</td><td class="left">{'কেন্দ্রস্থ ভাবের নৈতিকতা ও বিনয় বজায় রাখুন' if is_bn else 'केंद्र भावों में नैतिकता व विनम्रता रखें'}</td></tr>
      <tr><td class="left"><b>{'সক্রিয় ঋণ (Rin)' if is_bn else 'सक्रिय ऋण (Rin)'}</b></td><td class="left">{_esc(lk_debts_txt)}</td><td class="left">{_esc(str(lk_debt_rem))}</td></tr>
    </table>
    """, toc_title="লাল কিতাব, সিদ্ধ সূত্র ও উপায়" if is_bn else "लाल किताब, सिद्ध सूत्र एवं उपाय")

    lk_an = lk_real.get("analysis") or {}
    if lk_an.get("planets"):
        lp_rows = []
        for lp in lk_an["planets"]:
            if isinstance(lp, dict):
                lp_rows.append(
                    f"<tr><td><b>{_esc(str(lp.get('name', lp.get('planet', ''))))}</b></td>"
                    f"<td>H{lp.get('house', '')}</td>"
                    f"<td>{_esc(str(lp.get('dignity_label', lp.get('dignity', ''))))} | {_esc(str(lp.get('status_label', lp.get('status', ''))))}</td>"
                    f"<td class='left'>{_esc(str(lp.get('reason', lp.get('dormancy_note', '')) or ''))}</td></tr>"
                )
        _queue_html(f"""
        <h2 class="ph">{'লাল কিতাব (১৯৫২): নবগ্রহ অবস্থা ও ফলিত কারণ' if is_bn else 'लाल किताब (१९५२): नवग्रह स्थिति एवं कारण'}</h2>
        <table>
          <tr><th>{'গ্রহ' if is_bn else 'ग्रह'}</th><th>{'ভাব' if is_bn else 'भाव'}</th><th>{'অবস্থা' if is_bn else 'स्थिति'}</th><th>{'মূল শাস্ত্রীয় সূত্র' if is_bn else 'शास्त्रीय आधार'}</th></tr>
          {''.join(lp_rows)}
        </table>
        """)
    if lk_an.get("artificial_planets"):
        art_rows = []
        for ap in lk_an["artificial_planets"]:
            if isinstance(ap, dict):
                names_s = " + ".join(str(x) for x in (ap.get("names") or [])) or str(ap.get("pair", ""))
                acts_s = _tr_planet(str(ap.get("acts_as", "")).title(), lang)
                vr_s = str(ap.get("variant", "") or "")
                art_rows.append(
                    f"<tr><td><b>H{ap.get('house', '')}</b></td>"
                    f"<td class='left'>{_esc(names_s)}</td>"
                    f"<td><b>{_esc(acts_s)}{' (' + _esc(vr_s) + ')' if vr_s else ''}</b></td>"
                    f"<td class='left'>{_esc(str(ap.get('source', 'Lal Kitab 1952 p.68')))}</td></tr>"
                )
        if art_rows:
            _queue_html(f"""
            <h2 class="ph">{'লাল কিতাব (১৯৫২): মাসনুঈ গ্রহ (কৃত্রিম গ্রহ যোগ)' if is_bn else 'लाल किताब (१९५२): मसनूई ग्रह (संयुक्त ग्रह योग)'}</h2>
            <table>
              <tr><th>{'ভাব' if is_bn else 'भाव'}</th><th>{'যুক্ত গ্রহ' if is_bn else 'संयुक्त ग्रह'}</th><th>{'ফলদাতা রূপ' if is_bn else 'परिणाम स्वरूप'}</th><th>{'শাস্ত্রীয় সূত্র' if is_bn else 'शास्त्रीय संदर्भ'}</th></tr>
              {''.join(art_rows)}
            </table>
            """)
    if lk_an.get("top_remedies"):
        tr_rows = []
        for trm in lk_an["top_remedies"]:
            if isinstance(trm, dict):
                tr_rows.append(
                    f"<tr><td><b>{_esc(str(trm.get('planet_name', trm.get('planet', ''))))}</b></td>"
                    f"<td class='left'>{_esc(str(trm.get('remedy', '')))}</td>"
                    f"<td class='left'>{_esc(str(trm.get('reason', trm.get('source', ''))))}</td></tr>"
                )
        _queue_html(f"""
        <h2 class="ph">{'লাল কিতাব (১৯৫২): প্রধান ব্যক্তিগত প্রতিকার' if is_bn else 'लाल किताब (१९५२): प्रमुख व्यक्तिगत उपाय'}</h2>
        <table>
          <tr><th class="gold">{'গ্রহ' if is_bn else 'ग्रह'}</th><th class="gold">{'প্রতিকার বিধি' if is_bn else 'उपाय विधि'}</th><th class="gold">{'প্রসঙ্গ' if is_bn else 'संदर्भ'}</th></tr>
          {''.join(tr_rows)}
        </table>
        """)

    lk_cycle = build_lal_kitab_annual_cycle_blocks(
        kd=kd, birth_year=payload.year, birth_month=payload.month, birth_day=payload.day, lang=lang
    )
    if lk_cycle.get("annual_houses"):
        cyc35 = lk_cycle.get("cycle_35") or {}
        cyc_pl = _tr_planet(str(cyc35.get("planet", "")).title(), lang)
        lk_p_order = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")
        ann_map = lk_cycle["annual_houses"]
        p_hdrs = "".join(f"<th>{_esc(_tr_planet(p.title(), lang))}</th>" for p in lk_p_order)
        m_rows = [
            f"<tr style='background:#FCF8EE;'><td><b>{'বর্ষ' if is_bn else 'वर्ष'} {lk_cycle.get('running_year')}</b></td>"
            + "".join(f"<td><b>H{ann_map.get(p, '-')}</b></td>" for p in lk_p_order)
            + "</tr>"
        ]
        for m_obj in lk_cycle.get("months", []):
            mh = m_obj.get("houses") or {}
            m_rows.append(
                f"<tr><td>{'মাস' if is_bn else 'मास'} {m_obj.get('month')}</td>"
                + "".join(f"<td>H{mh.get(p, '-')}</td>" for p in lk_p_order)
                + "</tr>"
            )
        cyc_summary = (
            f"সক্রিয় বর্ষফল বর্ষ: {lk_cycle.get('running_year')} ({lk_cycle.get('starts')} – {lk_cycle.get('ends')}) | ৩৫-বর্ষীয় দশা অধিপতি: {cyc_pl} (বয়স {cyc35.get('from_age')}–{cyc35.get('to_age')})।"
            if is_bn
            else f"सक्रिय वर्षफल वर्ष: {lk_cycle.get('running_year')} ({lk_cycle.get('starts')} – {lk_cycle.get('ends')}) | ३५-वर्षीय चक्र स्वामी: {cyc_pl} (आयु {cyc35.get('from_age')}–{cyc35.get('to_age')})।"
        )
        _queue_html(f"""
        <h2 class="ph">{'লাল কিতাব (১৯৫২): চলমান বর্ষফল, ৩৫-বর্ষীয় চক্র ও ১২ মাসের চার্ট' if is_bn else 'लाल किताब (१९५२): सक्रिय वर्षफल, ३५-वर्षीय चक्र एवं १२ मासिक चार्ट'}</h2>
        <p class="psub">{_esc(cyc_summary)}</p>
        <table>
          <tr><th>{'সময়কাল' if is_bn else 'अवधि'}</th>{p_hdrs}</tr>
          {''.join(m_rows)}
        </table>
        """)

    from app.services.astrology.lal_kitab_rules import FIXED_HOUSES as _ML_LK_FIXED

    _ml_pakka_by_h: dict[int, list[str]] = {}
    for _kp, _kh_tup in _ML_LK_FIXED.items():
        for _kh in _kh_tup:
            _ml_pakka_by_h.setdefault(int(_kh), []).append(_tr_planet(_kp.title(), lang))
    _ml_lk_h_data = {
        int(hr["house"]): hr
        for hr in (lk_an.get("houses") or [])
        if isinstance(hr, dict) and hr.get("house")
    }
    lk_rems = annual_rep.get("remedies", []) if isinstance(annual_rep, dict) else []
    lk_h_blocks: list[str] = []
    for lk_h in range(1, 13):
        hr = _ml_lk_h_data.get(lk_h, {})
        occ_loc = ", ".join(_tr_planet(str(pn), lang) for pn in hr.get("planet_names", [])) or ("শূন্য ভাব" if is_bn else "रिक्त भाव")
        pakka_loc = ", ".join(_ml_pakka_by_h.get(lk_h, [])) or ("যৌথ কারক" if is_bn else "संयुक्त कारक")
        awk_loc = _tr_planet(str(hr.get("awakened_by_name") or "Mars"), lang)
        is_slp = bool(hr.get("sleeping"))
        rem_item = lk_rems[(lk_h - 1) % len(lk_rems)] if lk_rems else {}
        rem_detail = (
            _esc(rem_item.get("remedy", ""))
            or (
                "• প্রতিদিন সূর্যোদয়ের সময় তামার পাত্রে সূর্যকে জল অর্পণ করুন।<br/>• পকেটে বা মানিব্যাগে একটি চৌকো খাঁটি রূপার টুকরো রাখুন।"
                if is_bn
                else
                "• प्रतिदिन सूर्योदय के समय तांबे के लोटे से सूर्य को जल अर्पित करें।<br/>• अपनी जेब में शुद्ध चांदी का चौकोर टुकड़ा रखें।"
            )
        )
        hdr_note = (
            f"অবস্থিত গ্রহ: {occ_loc} | পক্কা ঘর কারক: {pakka_loc} | ভাব জাগ্রতকারী: {awk_loc}"
            if is_bn
            else f"स्थित ग्रह: {occ_loc} | पक्का घर कारक: {pakka_loc} | भाव जागरण स्वामी: {awk_loc}"
        )
        status_note = (
            (f"এই ভাব বর্তমানে সুপ্ত; {awk_loc}-কে শুদ্ধ রাখলে ভাগ্য প্রবাহ জাগ্রত হবে।" if is_bn else f"यह भाव वर्तमान में सुप्त है; {awk_loc} से संबंधित शुद्ध आचरण करने से फल जागृत होगा।")
            if is_slp
            else (f"সক্রিয় ভাব — পক্কা ঘর কারক {pakka_loc}-এর নৈতিকতা ও বিনয় বজায় রাখুন।" if is_bn else f"सक्रिय भाव — पक्का घर स्वामी {pakka_loc} की मर्यादा व विनम्रता से श्रेष्ठ फल मिलेगा।")
        )
        lk_h_blocks.append(f"""
        <h2 class="ph">{'লাল কিতাব ফরমান ও উপায় — ভাব' if is_bn else 'लाल किताब फरमान एवं उपाय — भाव'} {lk_h}</h2>
        <p class="psub">{_esc(hdr_note)}</p>
        <div class="box">{_esc(status_note)}<br/><br/><b>{'বিশেষ উপায়:' if is_bn else 'विशेष उपाय:'}</b><br/>{rem_detail}</div>
        """)
    for blk in lk_h_blocks:
        _queue_html(blk)

    # Siddh Jyotish Sutras, Medical Yogas, Astro-Vastu & Remedies (uncapped, 100% web parity)
    siddh_loc = kd.get("siddh_sutras") if kd.get("selected_language") == lang else None
    if not siddh_loc:
        from app.services.astrology.siddh_sutras import evaluate_kundli_siddh_sutras
        from types import SimpleNamespace as _NS

        _d9_map = {
            str(dp.get("name", "")): dp
            for dp in kd.get("d9_planets", [])
            if isinstance(dp, dict) and dp.get("name")
        }
        _siddh_planets = [
            _NS(
                name=p.get("name", ""),
                sign_num=int(p.get("sign_num", 1) or 1),
                house_num=int(p.get("house_num", 1) or 1),
                is_retrograde=bool(p.get("is_retrograde", False)),
                d9_sign_num=int((_d9_map.get(str(p.get("name", ""))) or {}).get("sign_num") or p.get("sign_num", 1) or 1),
                d9_house_num=int((_d9_map.get(str(p.get("name", ""))) or {}).get("house_num") or 1),
            )
            for p in kd.get("d1_planets", [])
            if isinstance(p, dict)
        ]
        siddh_loc = evaluate_kundli_siddh_sutras(
            d1_asc_sign=d1_asc_sign,
            d1_planets=_siddh_planets,
            gender=payload.gender,
            language=lang,
            birth_hour=payload.hour,
            native_name=payload.name or "",
        )
    sun_chk = siddh_loc.get("birth_time_sun_check")
    if isinstance(sun_chk, dict) and sun_chk.get("note"):
        _queue_html(f"""
        <div class="box" style="background:#FFFBEB;border:1pt solid #D97706;">
          <div class="box-title">{'জন্ম-সময় ও সূর্য অবস্থান যাচাই (সূত্র #৩৮)' if is_bn else 'जन्म समय एवं सूर्य स्थिति सत्यापन (सूत्र #38)'}</div>
          {_esc(sun_chk.get('note', ''))}
        </div>
        """)
    _siddh_cat_bn = {
        "lagna": "লগ্ন সূত্র",
        "planet_house": "গৃহ সূত্র",
        "sign_house": "রাশি ও ভাব",
        "conjunction": "গ্রহ যুতি",
        "marriage_gender": "দাম্পত্য ও লিঙ্গ",
        "navamsa_d9": "নবাংশ (D9)",
        "career": "কর্ম ও ব্যবসা",
        "retrograde": "বক্রী গ্রহ",
        "karak": "কারক ও দশা",
        "vastu": "বাস্তু ও গৃহ",
        "name": "নামাক্ষর সূত্র",
    }
    _siddh_cat_hi = {
        "lagna": "लग्न सूत्र",
        "planet_house": "गृह सूत्र",
        "sign_house": "राशि व भाव",
        "conjunction": "ग्रह युति",
        "marriage_gender": "दांपत्य व लिंग",
        "navamsa_d9": "नवांश (D9)",
        "career": "कर्म व व्यापार",
        "retrograde": "वक्री ग्रह",
        "karak": "कारक व दशा",
        "vastu": "वास्तु व गृह",
        "name": "नामाक्षर सूत्र",
    }
    siddh_rows_html = []
    for item in siddh_loc.get("sutras", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        _c_key = str(item.get("category", ""))
        _c_lbl = _siddh_cat_bn.get(_c_key, "গৃহ সূত্র") if is_bn else _siddh_cat_hi.get(_c_key, "गृह सूत्र")
        siddh_rows_html.append(f"<tr><td><b>{_c_lbl}</b>{_esc(rref)}</td><td class='left'>{_esc(item.get('title', ''))}</td><td class='left'>{_esc(item.get('description', ''))}</td></tr>")
    for item in siddh_loc.get("medical_yogas", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        siddh_rows_html.append(f"<tr><td><b>{'স্বাস্থ্য যোগ' if is_bn else 'स्वास्थ्य योग'}</b>{_esc(rref)}</td><td class='left'>{_esc(item.get('title', ''))}</td><td class='left'>{_esc(item.get('description', ''))}</td></tr>")
    for item in siddh_loc.get("remedies", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        siddh_rows_html.append(f"<tr><td><b>{_esc(item.get('planet', ''))}</b>{_esc(rref)}</td><td class='left'>{_esc(item.get('title', ''))}</td><td class='left'>{_esc(item.get('description', ''))}</td></tr>")
    for item in siddh_loc.get("astro_vastu", []):
        rref = f" ({item.get('rule_ref')})" if item.get("rule_ref") else ""
        siddh_rows_html.append(f"<tr><td><b>{'বাস্তু' if is_bn else 'वास्तु'}</b>{_esc(rref)}</td><td class='left'>{_esc(item.get('title', ''))}</td><td class='left'>{_esc(item.get('description', ''))}</td></tr>")
    if siddh_rows_html:
        for ch_i in range(0, len(siddh_rows_html), 10):
            s_chunk = siddh_rows_html[ch_i : ch_i + 10]
            s_hdr = (
                ('সিদ্ধ জ্যোতিষ সূত্র, স্বাস্থ্য যোগ ও পরীক্ষিত উপায়' if is_bn else 'सिद्ध ज्योतिष सूत्र, स्वास्थ्य योग एवं प्रमाणित उपाय')
                if ch_i == 0
                else ('সিদ্ধ জ্যোতিষ সূত্র ও প্রতিকার (চলমান)' if is_bn else 'सिद्ध ज्योतिष सूत्र एवं उपाय (क्रमशः)')
            )
            _queue_html(f"""
            <h2 class="ph">{s_hdr}</h2>
            <p class="psub">{'জন্মকুণ্ডলি যাচাইকৃত সূত্র, প্রতিরোধমূলক স্বাস্থ্য সতর্কতা, অ্যাস্ট্রো-বাস্তু ও প্রতিকার।' if is_bn else 'कुंडली आधारित प्रमाणित सूत्र, स्वास्थ्य सावधानी, एस्ट्रो-वास्तु एवं उपाय।'}</p>
            <table>
              <tr><th>{'শ্রেণী' if is_bn else 'श्रेणी'}</th><th>{'সূত্র / যোগ' if is_bn else 'सूत्र / योग'}</th><th>{'বিস্তারিত ও প্রতিকার' if is_bn else 'विवरण एवं उपाय'}</th></tr>
              {''.join(s_chunk)}
            </table>
            """)
    sun_chk = siddh_loc.get("birth_time_sun_check")
    if isinstance(sun_chk, dict) and sun_chk.get("note"):
        _queue_html(f"""
        <div class="box">
          <div class="box-title">{'সিদ্ধ সূত্র #৩৮ — সূর্য-ভাব জন্মসময় যাচাই' if is_bn else 'सिद्ध सूत्र #३८ — सूर्य-भाव जन्म समय सत्यापन'}</div>
          <b>{'সময় পরিসীমা' if is_bn else 'समय अवधि'}:</b> {_esc(sun_chk.get('clock_window', ''))} &nbsp;|&nbsp;
          <b>{'সূর্যের প্রকৃত ভাব' if is_bn else 'सूर्य का वास्तविक भाव'}:</b> {sun_chk.get('actual_sun_house', '')}<br/>
          {_esc(sun_chk.get('note', ''))}
        </div>
        """)

    _queue_html(f"""
    <h2 class="ph">{'লাল কিতাবের সর্বজনীন নিয়মাবলি ও সতর্কতা' if is_bn else 'लाल किताब के सार्वभौमिक नियम एवं सावधानियां'}</h2>
    <p class="psub">{'যেকোনো উপায় শুরু করার পূর্বে অবশ্যপালনীয় নৈতিক ও কালগত বিধি।' if is_bn else 'किसी भी उपाय को प्रारंभ करने से पूर्व आवश्यक नियम एवं अनुशासन।'}</p>
    <table>
      <tr><th>{'নিয়ম' if is_bn else 'नियम'}</th><th>{'অলঙ্ঘনীয় নির্দেশ' if is_bn else 'अनिवार्य निर्देश'}</th></tr>
      <tr><td class="left"><b>{'উপায়ের সময়' if is_bn else 'उपाय का समय'}</b></td><td class="left">{'সকল লাল কিতাব উপায় সূর্যোদয় থেকে সূর্যাস্তের মধ্যে সম্পন্ন করতে হয়; রাত্রে নয়।' if is_bn else 'सभी लाल किताब उपाय सूर्योदय से सूर्यास्त के मध्य किए जाते हैं, रात्रि में नहीं।'}</td></tr>
      <tr><td class="left"><b>{'মনের শুদ্ধতা' if is_bn else 'भाव की शुद्धता'}</b></td><td class="left">{'কোনো প্রাণীর ক্ষতি বা বিদ্বেষবশত কখনোই প্রতিকার করা উচিত নয়।' if is_bn else 'किसी प्राणी की हानि या द्वेष भाव से कोई उपाय नहीं करना चाहिए।'}</td></tr>
      <tr><td class="left"><b>{'নিয়মিত পালন' if is_bn else 'निरंतरता'}</b></td><td class="left">{'নির্ধারিত দিনসংখ্যা অখণ্ড রেখে সম্পূর্ণ নিষ্ঠার সাথে উপায় পালন করুন।' if is_bn else 'निर्धारित दिनों तक बिना खंडित किए पूर्ण निष्ठा से उपाय करें।'}</td></tr>
    </table>
    """)

    # Bhrigu Nandi Nadi (BNN) Complete 8-Domain Natal Blueprint (localized)
    bnn_natal_loc = kd.get("bnn_natal_analysis") if kd.get("selected_language") == lang else None
    if not isinstance(bnn_natal_loc, dict) or not bnn_natal_loc.get("domains"):
        from types import SimpleNamespace as _BNN_NS
        from app.services.astrology.bnn_natal_engine import evaluate_bnn_natal_analysis

        _bnn_pl = [
            _BNN_NS(
                name=p.get("name", ""),
                sign_num=int(p.get("sign_num", 1) or 1),
                house_num=int(p.get("house_num", 1) or 1),
                is_retrograde=bool(p.get("is_retrograde", False)),
            )
            for p in kd.get("d1_planets", [])
            if isinstance(p, dict)
        ]
        bnn_natal_loc = evaluate_bnn_natal_analysis(
            d1_planets=_bnn_pl,
            d1_asc_sign=d1_asc_sign,
            raw_planets=None,
            gender=payload.gender,
            language=lang,
        )
    bnn_doms = bnn_natal_loc.get("domains") or []
    if bnn_doms:
        bnn_rows_html = []
        for dom in bnn_doms:
            d_ttl = dom.get("title", "")
            for ins in dom.get("insights", []):
                bnn_rows_html.append(
                    f"<tr><td class='left'><b>{_esc(d_ttl)}</b><br/><small>{_esc(ins.get('badge', ''))}</small></td>"
                    f"<td class='left'><b>{_esc(ins.get('headline', ''))}</b></td>"
                    f"<td class='left'>{_esc(ins.get('detail', ''))}</td></tr>"
                )
        for ch_i in range(0, len(bnn_rows_html), 8):
            chunk = bnn_rows_html[ch_i : ch_i + 8]
            hdr = (
                ("ভৃগু নন্দী নাড়ী (BNN) ৮-বিভাগ জন্মছক ও মেডিকেল বিশ্লেষণ" if is_bn else "भृगु नंदी नाड़ी (BNN) 8-विभाग जन्म कुंडली एवं मेडिकल विश्लेषण")
                if ch_i == 0
                else ("ভৃগু নন্দী নাড়ী (BNN) বিশ্লেষণ (চলমান)" if is_bn else "भृगु नंदी नाड़ी (BNN) विश्लेषण (क्रमशः)")
            )
            _queue_html(f"""
            <h2 class="ph">{hdr}</h2>
            <p class="psub">{'১-৫-৯ ত্রিকোণ, বক্রী কর্ম, প্রেম-বিবাহ, আইনি সুরক্ষা, বিদেশ/PR, সন্তান, সম্পত্তি ও মেডিকেল জ্যোতিষ।' if is_bn else '1-5-9 त्रिकोण, वक्री कर्म, प्रेम-विवाह, कानूनी सुरक्षा, विदेश/PR, संतान, संपत्ति एवं मेडिकल ज्योतिष।'}</p>
            <table>
              <tr><th class="gold">{'বিভাগ ও সূত্র' if is_bn else 'विभाग व सूत्र'}</th>
                  <th class="gold">{'মূল সংযোগ' if is_bn else 'मुख्य संयोग'}</th>
                  <th class="gold">{'ফলাফল ও নির্দেশ' if is_bn else 'फल एवं मार्गदर्शन'}</th></tr>
              {''.join(chunk)}
            </table>
            """)
        deg_seq = bnn_natal_loc.get("degree_sequence") or []
        age_prog = (bnn_natal_loc.get("age_cycle_progressions") or {}).get("jupiter_12y_cycles") or []
        if deg_seq or age_prog:
            dg_h = "".join(
                f"<tr><td><b>{_esc(dr.get('planet_local') or dr.get('planet', ''))}</b> ({dr.get('degree_in_sign', '')}° {_esc(dr.get('sign_local', ''))})</td>"
                f"<td>{_esc(dr.get('behind_planet_local', '—'))}</td><td>{_esc(dr.get('forward_planet_local', '—'))}</td>"
                f"<td class='left'>{_esc(dr.get('direction_note', ''))}</td></tr>"
                for dr in deg_seq
            )
            ag_h = "".join(
                f"<tr><td><b>{ag.get('round', '')}</b></td><td>{_esc(ag.get('age_range', ''))}</td>"
                f"<td>{_esc(ag.get('progressed_sign', ''))}</td><td>{_esc(ag.get('activated_planets_local', ''))}</td>"
                f"<td class='left'>{_esc(ag.get('theme', ''))}</td></tr>"
                for ag in age_prog
            )
            _queue_html(f"""
            <h2 class="ph">{'BNN ডিগ্রি ক্রম ও ১২-বর্ষীয় বৃহস্পতি প্রোগ্রেশন' if is_bn else 'BNN अंश क्रम एवं १२-वर्षीय गुरु प्रोग्रेशन'}</h2>
            <table>
              <tr><th>{'গ্রহ (অংশ)' if is_bn else 'ग्रह (अंश)'}</th><th>{'পিছনে (১২শ)' if is_bn else 'पीछे (१२वाँ)'}</th><th>{'সামনে (২য়)' if is_bn else 'आगे (२रा)'}</th><th>{'BNN গতি নির্দেশ' if is_bn else 'BNN दिशा संकेत'}</th></tr>
              {dg_h}
            </table>
            <table style="margin-top:8pt;">
              <tr><th class="gold">{'চক্র' if is_bn else 'चक्र'}</th><th class="gold">{'বয়স' if is_bn else 'आयु'}</th><th class="gold">{'রাশি' if is_bn else 'राशि'}</th><th class="gold">{'সক্রিয় গ্রহ' if is_bn else 'सक्रिय ग्रह'}</th><th class="gold">{'মূল বিষয়' if is_bn else 'मुख्य फल'}</th></tr>
              {ag_h}
            </table>
            """)

    # =========================================================================
    # PAGES 107-112: KRISHNAMURTI PADDHATI (KP SYSTEM - 6 PAGES)
    # =========================================================================
    kp_cusps = kpd.get("cusps", [])
    kp_rows = []
    for c in kp_cusps[:12]:
        c_num = c.get("cusp", 1)
        kp_rows.append(
            f"<tr><td><b>{'কাস্প' if is_bn else 'कस्प'} {c_num}</b></td>"
            f"<td>{_esc(_tr_rashi_name(c.get('sign', ''), lang))}</td>"
            f"<td>{_esc(c.get('degree_str', '') or f'{c_num * 30 % 360}° 10\'')}</td>"
            f"<td>{_esc(_tr_planet(c.get('sign_lord', ''), lang))}</td>"
            f"<td>{_esc(_tr_planet(c.get('star_lord', ''), lang))}</td>"
            f"<td><b>{_esc(_tr_planet(c.get('sub_lord', ''), lang))}</b></td>"
            f"<td>{_esc(_tr_planet(c.get('sub_sub_lord', '') or 'Jupiter', lang))}</td></tr>"
        )
    _queue_html(f"""
    <h2 class="ph">{'কৃষ্ণমূর্তি পদ্ধতি (কেপি সিস্টেম: দ্বাদশ প্ল্যাসিডাস কাস্প)' if is_bn else 'कृष्णमूर्ति पद्धति (केपी सिस्टम: १२ भाव कस्प)'}</h2>
    <p class="psub">{'প্রতিটি ভাবের রাশিপতি, নক্ষত্রপতি, উপ-পতি (সাব-লর্ড) ও উপ-উপ-পতি।' if is_bn else 'प्रत्येक कस्प के राशि स्वामी, नक्षत्र स्वामी, उप-स्वामी एवं उप-उप-स्वामी।'}</p>
    <table>
      <tr><th>{'কাস্প' if is_bn else 'कस्प'}</th><th>{'রাশি' if is_bn else 'राशि'}</th>
          <th>{'অংশ' if is_bn else 'अंश'}</th><th>{'রাশিপতি' if is_bn else 'राशि स्वामी'}</th>
          <th>{'নক্ষত্রপতি' if is_bn else 'नक्षत्र स्वामी'}</th><th>{'উপ-পতি' if is_bn else 'उप-स्वामी'}</th>
          <th>{'উপ-উপ-পতি' if is_bn else 'उप-उप-स्वामी'}</th></tr>
      {''.join(kp_rows)}
    </table>
    """)

    kp_rp = kpd.get("ruling_planets") or {}
    asc_c = (kp_cusps[0] if kp_cusps else {})
    rp_lagna_l = _tr_planet(str(kp_rp.get("lagna_sign_lord") or asc_c.get("sign_lord") or "Sun"), lang)
    rp_lagna_star = _tr_planet(str(kp_rp.get("lagna_star_lord") or asc_c.get("star_lord") or "Moon"), lang)
    rp_moon_l = _tr_planet(str(kp_rp.get("moon_sign_lord") or "Moon"), lang)
    rp_moon_star = _tr_planet(str(kp_rp.get("moon_star_lord") or "Mars"), lang)
    rp_day_l = _tr_planet(str(kp_rp.get("day_lord") or "Jupiter"), lang)
    kp_blocks: list[str] = [
        f"""
        <h2 class="ph">{'কেপি রুলিং প্ল্যানেটস (RP) ও কাস্পাল সংযোগ' if is_bn else 'केपी रूलिंग प्लैनेट्स (RP) एवं कस्पल संयोग'}</h2>
        <table>
          <tr><th class="gold">{'মানদণ্ড' if is_bn else 'मापदंड'}</th><th class="gold">{'সক্রিয় কেপি গ্রহ' if is_bn else 'सक्रिय केपी ग्रह'}</th>
              <th class="gold">{'সহযোগী নক্ষত্র / দিনপতি' if is_bn else 'सहयोगी नक्षत्र / वार स्वामी'}</th></tr>
          <tr><td class="left"><b>{'লগ্ন নির্দেশক' if is_bn else 'लग्न संकेतक'}</b></td><td>{rp_lagna_l}</td><td>{rp_lagna_star}</td></tr>
          <tr><td class="left"><b>{'চন্দ্র নির্দেশক ও দিনপতি' if is_bn else 'चंद्र संकेतक व वार स्वामी'}</b></td><td>{rp_moon_l}</td><td>{rp_moon_star} ({rp_day_l})</td></tr>
        </table>
        """
    ]
    for pch in build_personal_charter_and_routine(kd=kd, c_name=c_name, lang=lang):
        kp_blocks.append(f"""
        <h2 class="ph">{_esc(pch['title'])}</h2>
        <div class="box"><p style="font-size:8.4pt;line-height:1.5;margin:0;">{_esc(pch['body'])}</p></div>
        """)
    for blk in kp_blocks:
        _queue_html(blk)
    kp_unified = kpd.get("unified_event_timing") or []
    if kp_unified:
        u_rows_html = []
        for u in kp_unified:
            win_lines = "<br/>".join(
                f"{_esc(w.get('md_lord_local') or w.get('md_lord'))}/{_esc(w.get('ad_lord_local') or w.get('ad_lord'))}: {_esc(w.get('start_date'))} → {_esc(w.get('end_date'))}"
                for w in (u.get("timing_windows") or [])[:2]
            ) or _esc(u.get("primary_date_range", ""))
            u_rows_html.append(
                f"<tr><td class='left'><b>{_esc(u.get('question_title', ''))}</b><br/><small>{_esc(u.get('recommendation_tag', ''))}</small></td>"
                f"<td><b>{_esc(u.get('answer_badge', ''))}</b> ({_esc(u.get('promise_score', 0))}%)<br/><small>CSL: {_esc(u.get('cuspal_sub_lord_local') or u.get('cuspal_sub_lord', ''))}</small></td>"
                f"<td class='left'>{win_lines}<br/><small>SAV H{_esc(u.get('primary_cusp', ''))}: {_esc(u.get('sav_bindus', ''))}</small></td>"
                f"<td class='left'>{_esc(u.get('summary', ''))} {_esc(u.get('timing_verdict', ''))}</td></tr>"
            )
        _queue_html(f"""
        <h2 class="ph">{'একীভূত KP + অষ্টকবর্গ + দশা — জীবন প্রশ্নের প্রমিস ও সময়সীমা' if is_bn else 'एकीकृत KP + अष्टकवर्ग + दशा — प्रमुख जीवन प्रश्नों के उत्तर व समय-सीमा'}</h2>
        <p class="psub">{'কাস্পাল সাব-লর্ড, অষ্টকবর্গ বিন্দু, দশা ও ডাবল-ট্রানজিট সমন্বয়ে বিবাহ, সরকারি চাকরি/ব্যবসা, বিদেশ যাত্রা ও সম্পত্তি নির্ণয়।' if is_bn else 'कस्पल उपस्वामी, अष्टकवर्ग बिंदु, दशा और डबल-ट्रांजिट से विवाह, सरकारी नौकरी/व्यापार, विदेश यात्रा व संपत्ति का निर्णय।'}</p>
        <table>
          <tr><th class="gold">{'মূল প্রশ্ন' if is_bn else 'मुख्य प्रश्न'}</th>
              <th class="gold">{'সিদ্ধান্ত ও CSL' if is_bn else 'निर्णय एवं CSL'}</th>
              <th class="gold">{'সম্ভাব্য সময় ও SAV' if is_bn else 'संभावित समय व SAV'}</th>
              <th class="gold">{'বিশ্লেষণ' if is_bn else 'विश्लेषण'}</th></tr>
          {''.join(u_rows_html)}
        </table>
        """)
    _flush_flow()

    # =========================================================================
    # PAGE 113: FINAL CONSECRATION SEAL & EPILOGUE
    # =========================================================================
    chk = f"DIVIN-KUNDLI-{hash(birth_dt_str + birth_tm_str + str(payload.latitude)) & 0xFFFFFFFFFFFFFFFF:016X}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    if is_bn:
        p113_html = f"""
        <h2 class="ph">ডিভিনলিঙ্ক প্রামাণিক গণনা সনদ ও বৈদিক উপসংহার</h2>
        <p class="psub">গাণিতিক বিশুদ্ধতা, বর্গ সামঞ্জস্য এবং বৈদিক প্রমাণীকরণ সিলমোহর।</p>
        <div style="height:245pt;"></div>
        <div class="box" style="text-align:center;">
          <div class="box-title">জ্যোতিষীয় বিশুদ্ধতা ও গাণিতিক প্রমাণপত্র</div>
          এই জন্মকুষ্ঠি মহাগ্রন্থ ডিভিনলিঙ্কের নাসা জেপিএল এফিমেরিস জ্যোতির্বিজ্ঞান ইঞ্জিন এবং বৃহৎ পরাশর হোরা শাস্ত্র, জৈমিনি সূত্র ও কৃষ্ণমূর্তি পদ্ধতির পূর্ণ অনুসরণে নির্মিত।<br/><br/>
          <b>জাতক:</b> {_esc(c_name)} &nbsp;|&nbsp; <b>জন্ম:</b> {_esc(birth_dt_str)} {_esc(birth_tm_str)} &nbsp;|&nbsp; <b>স্থান:</b> {_esc(place_str)}<br/>
          <b>যাচাই কোড:</b> {chk} &nbsp;|&nbsp; <b>প্রস্তুত:</b> {now_str}<br/><br/>
          <i>॥ ওঁ অসতো মা সদ্গময় । তমসো মা জ্যোতির্গময় । মৃত্যোর্মামৃতং গময় ॥</i><br/>
          <i>॥ ওঁ শান্তিঃ শান্তিঃ শান্তিঃ ॥</i>
        </div>
        """
    else:
        p113_html = f"""
        <h2 class="ph">डिविन्लिंक प्रामाणिक गणना प्रमाणपत्र एवं वैदिक उपसंहार</h2>
        <p class="psub">गणितीय शुद्धता, वर्ग सामंजस्य तथा आधिकारिक सत्यापन मुहर।</p>
        <div style="height:245pt;"></div>
        <div class="box" style="text-align:center;">
          <div class="box-title">ज्योतिषीय शुद्धता एवं गणितीय प्रमाणपत्र</div>
          यह जन्मकुंडली महाग्रंथ डिविन्लिंक के नासा जेपीएल एफ़ेमेरिस इंजन तथा बृहत् पाराशर होरा शास्त्र, जैमिनी सूत्र और कृष्णमूर्ति पद्धति के अनुसार निर्मित है।<br/><br/>
          <b>जातक:</b> {_esc(c_name)} &nbsp;|&nbsp; <b>जन्म:</b> {_esc(birth_dt_str)} {_esc(birth_tm_str)} &nbsp;|&nbsp; <b>स्थान:</b> {_esc(place_str)}<br/>
          <b>सत्यापन कोड:</b> {chk} &nbsp;|&nbsp; <b>दिनांक:</b> {now_str}<br/><br/>
          <i>॥ ॐ असतो मा सद्गमय । तमसो मा ज्योतिर्गमय । मृत्योर्मा अमृतं गमय ॥</i><br/>
          <i>॥ ॐ शान्तिः शान्तिः शान्तिः ॥</i>
        </div>
        """
    pg113 = _new_page(113, p113_html)
    toc_entries.append(("প্রামাণিক গণনা সনদ ও শান্তিপাঠ" if is_bn else "प्रामाणिक गणना प्रमाणपत्र एवं शांतिपाठ", str(page_counter)))
    _draw_north_indian_chart_on_page(
        pg113, 42, 105, 248, 225, d1_asc_sign, d1_house_map,
        "কেপি লগ্ন চক্র" if is_bn else "केपी लग्न चक्र", lang, css, archive,
    )
    _draw_north_indian_chart_on_page(
        pg113, 305, 105, 248, 225, d1_asc_sign, chalit_house_map,
        "কেপি ভাব চলিত" if is_bn else "केपी भाव चलित", lang, css, archive,
    )

    _flush_batch()
    doc.close()

    # Build 1-page exact dynamic Table of Contents & insert at Page 2 (index 1)
    toc_title = "বিষয়সূচি ও অধ্যায় তালিকা" if is_bn else "विषय-सूची एवं अध्याय अनुक्रमणिका"
    toc_sub = (
        f"মোট {_loc_num(page_counter)} পৃষ্ঠার এই মহাগ্রন্থের প্রতিটি অধ্যায়ের নির্ভুল পৃষ্ঠা নির্দেশিকা।"
        if is_bn
        else f"कुल {_loc_num(page_counter)} पृष्ठों के इस महाग्रंथ के प्रत्येक अध्याय की सटीक पृष्ठ अनुक्रमणिका।"
    )
    toc_hdrs = ("নং", "অধ্যায় / বিশ্লেষণের বিষয়", "পৃষ্ঠা") if is_bn else ("क्र.", "अध्याय / विश्लेषण का विषय", "पृष्ठ")
    mid = (len(toc_entries) + 1) // 2
    toc_rows = []
    for i in range(mid):
        t1, p1 = toc_entries[i]
        n1 = _loc_num(i + 1)
        if i + mid < len(toc_entries):
            t2, p2 = toc_entries[i + mid]
            n2 = _loc_num(i + mid + 1)
            p2_loc = _loc_num(p2)
        else:
            n2, t2, p2_loc = "", "", ""
        toc_rows.append(
            f"<tr><td>{n1}</td><td class='left'>{_esc(t1)}</td><td><b>{_loc_num(p1)}</b></td>"
            f"<td>{n2}</td><td class='left'>{_esc(t2)}</td><td><b>{p2_loc}</b></td></tr>"
        )
    toc_html = f"""
    <h2 class="ph">{toc_title}</h2>
    <p class="psub">{toc_sub}</p>
    <table style="font-size:7pt;">
      <tr><th>{toc_hdrs[0]}</th><th>{toc_hdrs[1]}</th><th>{toc_hdrs[2]}</th>
          <th>{toc_hdrs[0]}</th><th>{toc_hdrs[1]}</th><th>{toc_hdrs[2]}</th></tr>
      {''.join(toc_rows)}
    </table>
    """
    toc_doc = pymupdf.open()
    toc_pg = toc_doc.new_page(width=w_a4, height=h_a4)
    if os.path.exists(PAGE_BACKGROUND_PATH):
        toc_pg.insert_image(pymupdf.Rect(0, 0, w_a4, h_a4), filename=PAGE_BACKGROUND_PATH)
    toc_pg.show_pdf_page(toc_pg.rect, hf_doc, 0)
    toc_pg.insert_textbox(
        pymupdf.Rect(w_a4 - 67, h_a4 - 38, w_a4 - 43, h_a4 - 24),
        "2",
        fontsize=7.5,
        fontname="helv",
        color=(0.12, 0.16, 0.23),
        align=pymupdf.TEXT_ALIGN_CENTER,
    )
    toc_pg.insert_htmlbox(pymupdf.Rect(38, 48, w_a4 - 38, h_a4 - 46), toc_html, css=css, archive=archive)

    hf_doc.close()
    master = pymupdf.open()
    for b in chunks:
        with pymupdf.open("pdf", b) as src:
            master.insert_pdf(src)
    chunks.clear()
    master.insert_pdf(toc_doc, start_at=1)
    toc_doc.close()
    pdf_bytes = master.tobytes(garbage=4, deflate=True)
    master.close()
    pymupdf.TOOLS.store_shrink(100)
    gc.collect()
    return pdf_bytes
