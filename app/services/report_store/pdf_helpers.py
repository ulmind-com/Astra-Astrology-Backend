"""Shared helpers for DivinLink A4 feature PDF dossiers (PyMuPDF, EN/BN/HI).

All report builders reuse `ReportPdf` so fonts (NotoSansBengali, NotoSansDevanagari,
Helvetica), North Indian vector diamond charts, cover banners, and memory-safe
document finishing stay uniform across every feature in the platform.
"""

from __future__ import annotations

import re
from typing import Any

import pymupdf
from fastapi.responses import Response

from app.services.astrology.kundli_royal_theme import (
    CREAM_FILL_RGB,
    _draw_ornate_box_mupdf,
)
from app.services.report_store.pdf_kit import A4, CREAM, MARGIN, STROKE, ReportPdf, esc

_EMOJI_RE = re.compile(
    "["
    "\U0001f000-\U0001ffff"
    "\u2600-\u27bf"
    "\ufe0f"
    "\u200d"
    "]+",
    flags=re.UNICODE,
)

_BENGALI_RE = re.compile("[\u0980-\u09ff]")
_DEVA_RE = re.compile("[\u0900-\u0963\u0966-\u097f]")

_SIGN_INDEX_BY_NAME: dict[str, int] = {
    "aries": 1,
    "mesha": 1,
    "mesh": 1,
    "taurus": 2,
    "vrishabha": 2,
    "vrishabh": 2,
    "gemini": 3,
    "mithuna": 3,
    "mithun": 3,
    "cancer": 4,
    "karka": 4,
    "kark": 4,
    "karkata": 4,
    "leo": 5,
    "simha": 5,
    "singha": 5,
    "virgo": 6,
    "kanya": 6,
    "libra": 7,
    "tula": 7,
    "scorpio": 8,
    "vrishchika": 8,
    "vrischika": 8,
    "sagittarius": 9,
    "dhanu": 9,
    "dhanus": 9,
    "capricorn": 10,
    "makara": 10,
    "makar": 10,
    "aquarius": 11,
    "kumbha": 11,
    "kumbh": 11,
    "pisces": 12,
    "meena": 12,
    "meen": 12,
}


def norm_lang(lang: str | None) -> str:
    val = (lang or "en").lower().strip()
    if "bn" in val:
        return "bn"
    if "hi" in val:
        return "hi"
    return "en"


def t3(lang: str, en: str, bn: str, hi: str) -> str:
    if lang == "bn":
        return bn
    if lang == "hi":
        return hi
    return en


def clean_pdf_text(val: Any) -> str:
    """Normalize symbols & strip unsupported pictographs for crisp PDF typography."""
    if val is None:
        return ""
    s = str(val)
    s = _EMOJI_RE.sub("", s)
    s = (
        s.replace("\u00b7", "|")
        .replace("\u2192", "->")
        .replace("\u2190", "<-")
        .replace("\u2194", "<->")
        .replace("\u2022", "-")
        .replace("\u2713", "[+]")
        .replace("\u2714", "[+]")
        .replace("\u2717", "[x]")
        .replace("\u26a0", "[!]")
        .replace("\u20b9", "Rs.")
    )
    return " ".join(s.split())


def safe_esc(val: Any, lang: str | None = None) -> str:
    txt = clean_pdf_text(val)
    if lang == "en":
        # Avoid Base14 Helvetica missing-glyph boxes if mixed user text contains Indic chars
        if _BENGALI_RE.search(txt) or _DEVA_RE.search(txt):
            stripped = _BENGALI_RE.sub("", _DEVA_RE.sub("", txt)).strip(" |-,:")
            txt = stripped or txt
    elif lang == "bn" and _DEVA_RE.search(txt) and not _BENGALI_RE.search(txt):
        txt = _DEVA_RE.sub("", txt).strip(" |-,:") or txt
    elif lang == "hi" and _BENGALI_RE.search(txt) and not _DEVA_RE.search(txt):
        txt = _BENGALI_RE.sub("", txt).strip(" |-,:") or txt
    return esc(txt)


_ROMAN_VOWELS = dict(
    zip("अआइईउऊऋॠएऐओऔ", ("a", "ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "e", "ai", "o", "au"), strict=True)
)
_ROMAN_SIGNS = dict(
    zip("ािीुूृॄेैोौ", ("ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "e", "ai", "o", "au"), strict=True)
)
_ROMAN_CONSONANTS = dict(
    zip(
        "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
        (
            *("k", "kh", "g", "gh", "ṅ", "c", "ch", "j", "jh", "ñ"),
            *("ṭ", "ṭh", "ḍ", "ḍh", "ṇ", "t", "th", "d", "dh", "n"),
            *("p", "ph", "b", "bh", "m", "y", "r", "l", "v", "ś", "ṣ", "s", "h", "ḷ"),
        ),
        strict=True,
    )
)
_ROMAN_OTHER = {"ं": "ṃ", "ः": "ḥ", "ँ": "ṃ", "ऽ": "'", "ॐ": "Oṃ", "॥": "||", "।": "|", "़": ""}


def mantra_text(text: Any, lang: str) -> str:
    """A Sanskrit verse in the reader's own script: each PDF font holds only one of them."""
    s = str(text or "")
    # Both blocks follow the same letter order, 0x80 apart.
    if lang == "bn":
        s = s.replace("ॐ", "ওঁ").replace("व", "ब")  # Bengali writes "va" as "ba"
        s = "".join(
            chr(ord(c) + 0x80) if "\u0900" <= c <= "\u097f" and c not in "।॥" else c for c in s
        )
        return re.sub("(?<=[\u0985-\u09cc])\u09af(?!\u09bc)", "\u09af\u09bc", s)  # "ya" inside a word
    if _BENGALI_RE.search(s):  # a few verses are kept in Bengali script
        s = s.replace("ওঁ", "ॐ").replace("\u09df", "य").replace("\u09af\u09bc", "य")
        s = "".join(chr(ord(c) - 0x80) if "\u0980" <= c <= "\u09ff" else c for c in s)
    if lang == "hi":
        return s
    out: list[str] = []
    for i, c in enumerate(s):
        nxt = s[i + 1] if i + 1 < len(s) else ""
        if c in _ROMAN_CONSONANTS:
            out.append(_ROMAN_CONSONANTS[c] + ("" if nxt == "्" or nxt in _ROMAN_SIGNS else "a"))
        elif c == "्":
            continue
        else:
            out.append(_ROMAN_VOWELS.get(c) or _ROMAN_SIGNS.get(c) or _ROMAN_OTHER.get(c, c))
    return "".join(out)


def pick_lang(obj: Any, key: str, lang: str, fallback: str = "") -> str:
    """Resolve localized keys (`key_bn`, `key_hi`, `key_en`, or `{en, bn, hi}` dicts)."""
    if not isinstance(obj, dict):
        return clean_pdf_text(fallback)
    raw = (
        obj.get(f"{key}_{lang}")
        or obj.get(key)
        or obj.get(f"{key}_en")
        or obj.get(f"{key}_bn")
        or fallback
    )
    if isinstance(raw, dict):
        raw = raw.get(lang) or raw.get("en") or raw.get("bn") or raw.get("hi") or fallback
    return clean_pdf_text(raw)


def pick_i18n_dict(obj: Any, lang: str, fallback: str = "") -> str:
    if isinstance(obj, dict):
        return clean_pdf_text(
            obj.get(lang) or obj.get("en") or obj.get("bn") or obj.get("hi") or fallback
        )
    return clean_pdf_text(obj if obj is not None else fallback)


_CLOCK_RE = re.compile(r"(\d{1,2}):(\d{2})\s*([AP])M", re.I)
# The part of the day from each hour on, in the same words the App uses.
_DAY_PARTS = (
    (20, "রাত", "रात"),
    (18, "সন্ধ্যা", "शाम"),
    (16, "বিকেল", "शाम"),
    (12, "দুপুর", "दोपहर"),
    (6, "সকাল", "सुबह"),
    (4, "ভোর", "भोर"),
    (0, "রাত", "रात"),
)


def local_times(text: Any, lang: str) -> str:
    """ "5:02 PM – 12:10 AM (+1d)" the way people say it in Bengali or Hindi. Bengali has its own
    digits; Hindi keeps 1, 2, 3, which every reader knows."""
    s = str(text or "")
    if lang not in ("bn", "hi"):
        return s.replace("(+1d)", "(next day)")

    def say(m: re.Match[str]) -> str:
        hour = int(m[1]) % 12 + (12 if m[3].upper() == "P" else 0)
        part = next(p for p in _DAY_PARTS if hour >= p[0])
        return f"{part[1 if lang == 'bn' else 2]} {m[1]}:{m[2]}"

    s = _CLOCK_RE.sub(say, s).replace("(+1d)", "(পরদিন)" if lang == "bn" else "(अगले दिन)")
    return re.sub(r"[0-9]", lambda d: chr(0x09E6 + int(d[0])), s) if lang == "bn" else s


def sign_index_from_name(name: Any, default: int = 1) -> int:
    if isinstance(name, int) and 1 <= name <= 12:
        return name
    raw = str(name or "").split("(")[0].strip().lower()
    if raw in _SIGN_INDEX_BY_NAME:
        return _SIGN_INDEX_BY_NAME[raw]
    for k, idx in _SIGN_INDEX_BY_NAME.items():
        if k in raw:
            return idx
    return default


def extract_chart_planets(
    planets_list: Any,
    *,
    asc_sign_1_based: int = 1,
) -> list[tuple[str, int, bool]]:
    """Adapt any DivinLink planet list into `(name, house_1_12, is_retro)` tuples."""
    out: list[tuple[str, int, bool]] = []
    if not isinstance(planets_list, list):
        return out
    for item in planets_list:
        if not isinstance(item, dict):
            continue
        pname = str(
            item.get("name")
            or item.get("planet_en")
            or item.get("planet")
            or item.get("name_en")
            or ""
        ).strip()
        if not pname or pname.lower() in ("ascendant", "lagna", "asc"):
            continue
        house = item.get("house") or item.get("house_num") or item.get("house_from_rashi")
        if house is None:
            snum = item.get("sign_num") or item.get("rashi_index")
            if isinstance(snum, int):
                s1 = snum if 1 <= snum <= 12 else (snum % 12) + 1
                house = ((s1 - asc_sign_1_based) % 12) + 1
            elif item.get("sign"):
                s1 = sign_index_from_name(item.get("sign"), 1)
                house = ((s1 - asc_sign_1_based) % 12) + 1
        try:
            h_int = int(house)
        except Exception:
            h_int = 1
        if 1 <= h_int <= 12:
            retro = bool(item.get("is_retrograde") or item.get("retrograde") or item.get("is_retro"))
            out.append((pname, h_int, retro))
    return out


def draw_cover_summary_box(
    pdf: ReportPdf,
    page: pymupdf.Page,
    batch: Any,
    y: float,
    rows: list[tuple[str, str]],
    *,
    height: float = 165.0,
) -> float:
    """Draw a royal parchment metadata box with double antique gold frame on the cover page."""
    lang = pdf.lang
    box = pymupdf.Rect(MARGIN, y + 6, A4.width - MARGIN, y + 6 + height)
    _draw_ornate_box_mupdf(page, box, fill=CREAM_FILL_RGB)

    rows_html = "".join(
        f"<p style='margin:0 0 3.2pt 0;font-size:8.4pt;line-height:1.28;'>"
        f"<b style='color:#6E1515;'>{safe_esc(k, lang)}:</b> "
        f"<span style='color:#2A1510;'>{safe_esc(v, lang)}</span></p>"
        for k, v in rows
        if v
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN + 12, box.y0 + 9, box.x1 - 12, box.y1 - 9),
        f"<div>{rows_html}</div>",
        fit=True,
    )
    return box.y1 + 14


def kv_box(title: str, rows: list[tuple[str, str]], lang: str = "en") -> str:
    """Render a highlighted amber `.box` with key/value metrics."""
    items = "".join(
        f"<p><b>{safe_esc(k, lang)}:</b> {safe_esc(v, lang)}</p>"
        for k, v in rows
        if v
    )
    if not items:
        return ""
    return f"<div class='box'><h3>{safe_esc(title, lang)}</h3>{items}</div>"


def tone_class(status: str) -> str:
    s = (status or "").lower()
    # "inauspicious" and "unfavourable" carry the good word inside them
    if any(k in s for k in ("inauspicious", "unfavour", "unfavor")):
        return "bad"
    if any(k in s for k in ("good", "auspicious", "favour", "favor", "yes", "strong", "super", "harmon", "a+")):
        return "good"
    if any(k in s for k in ("bad", "avoid", "unfavour", "unfavor", "no", "weak", "warning", "inauspicious", "critical")):
        return "bad"
    return "mid"


def pdf_response(pdf_bytes: bytes, prefix: str, subject: str = "Seeker") -> Response:
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "", subject.replace(" ", "_"))[:40] or "Seeker"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="DivinLink_{prefix}_{safe_name}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )
