"""Astrological terms in English, Bengali and Hindi, for the report PDFs.

`tr(term, lang)` accepts the spellings the engines print ("Mahisha (Buffalo)",
"Mercury (Me)", "Mercury (R)", "Krishna Pratipada") and falls back to the
English term when it does not know one, so a PDF never shows a blank.
"""

from __future__ import annotations

import re

from app.services.astrology.client_nakshatra_rules import (
    NAKSHATRA_NAMES,
    NAKSHATRA_NAMES_BN,
    NAKSHATRA_NAMES_HI,
)
from app.services.astrology.gochar import PLANET_NAMES, SIGNS_BN, SIGNS_EN, SIGNS_HI

_T: dict[str, tuple[str, str]] = {}


def _add(table: dict[str, tuple[str, str]]) -> None:
    for k, v in table.items():
        _T[k.lower()] = v


_add({en: (bn, hi) for en, bn, hi in zip(SIGNS_EN, SIGNS_BN, SIGNS_HI, strict=True)})
_add({en: (bn, hi) for en, (_, bn, hi) in PLANET_NAMES.items()})
_add(
    {
        en: (bn, hi)
        for en, bn, hi in zip(NAKSHATRA_NAMES, NAKSHATRA_NAMES_BN, NAKSHATRA_NAMES_HI, strict=True)
    }
)
_add(
    {
        # spellings other engines use
        "Moola": ("মূলা", "मूल"),
        "Uttra Bhadrapad": ("উত্তরভাদ্রপদ", "उत्तर भाद्रपद"),
        "Asc": ("লগ্ন", "लग्न"),
        "Ascendant": ("লগ্ন", "लग्न"),
        "Lagna": ("লগ্ন", "लग्न"),
        # Ashtakoot and Dashakoot
        "Varna": ("বর্ণ", "वर्ण"),
        "Vashya": ("বশ্য", "वश्य"),
        "Tara": ("তারা", "तारा"),
        "Yoni": ("যোনি", "योनि"),
        "Maitri": ("গ্রহমৈত্রী", "ग्रह मैत्री"),
        "Graha Maitri": ("গ্রহমৈত্রী", "ग्रह मैत्री"),
        "Gan": ("গণ", "गण"),
        "Gana": ("গণ", "गण"),
        "Bhakut": ("ভকূট", "भकूट"),
        "Bhakoot": ("ভকূট", "भकूट"),
        "Nadi": ("নাড়ী", "नाड़ी"),
        "Dina": ("দিন", "दिन"),
        "Rashi": ("রাশি", "राशि"),
        "Rasyadhipati": ("রাশ্যধিপতি", "राश्याधिपति"),
        "Rajju": ("রজ্জু", "रज्जु"),
        "Vedha": ("বেধ", "वेध"),
        "Mahendra": ("মাহেন্দ্র", "माहेंद्र"),
        "Stree Deergha": ("স্ত্রী দীর্ঘ", "स्त्री दीर्घ"),
        "Sign Lord": ("রাশিপতি", "राशि स्वामी"),
        "Nakshatra": ("নক্ষত্র", "नक्षत्र"),
        "Nakshatra Lord": ("নক্ষত্রপতি", "नक्षत्र स्वामी"),
        "Charan": ("চরণ", "चरण"),
        "Yog": ("যোগ", "योग"),
        "Karan": ("করণ", "करण"),
        "Tithi": ("তিথি", "तिथि"),
        "Yunja": ("যুঞ্জা", "युंजा"),
        "Tatva": ("তত্ত্ব", "तत्व"),
        "Name Alphabet": ("নামাক্ষর", "नामाक्षर"),
        "Paya": ("পায়া", "पाया"),
        # Varna
        "Brahmin": ("ব্রাহ্মণ", "ब्राह्मण"),
        "Kshatriya": ("ক্ষত্রিয়", "क्षत्रिय"),
        "Vaishya": ("বৈশ্য", "वैश्य"),
        "Shudra": ("শূদ্র", "शूद्र"),
        # Vashya
        "Manava": ("মানব", "मानव"),
        "Maanav": ("মানব", "मानव"),
        "Chatushpada": ("চতুষ্পদ", "चतुष्पद"),
        "Chatuspad": ("চতুষ্পদ", "चतुष्पद"),
        "Jalachara": ("জলচর", "जलचर"),
        "Vanachara": ("বনচর", "वनचर"),
        "Keeta": ("কীট", "कीट"),
        # Yoni
        "Ashwa": ("অশ্ব", "अश्व"),
        "Gaja": ("গজ", "गज"),
        "Mesha": ("মেষ", "मेष"),
        "Sarpa": ("সর্প", "सर्प"),
        "Shwana": ("শ্বান", "श्वान"),
        "Marjara": ("মার্জার", "मार्जार"),
        "Mushaka": ("মূষিক", "मूषक"),
        "Gau": ("গো", "गौ"),
        "Mahisha": ("মহিষ", "महिष"),
        "Vyaghra": ("ব্যাঘ্র", "व्याघ्र"),
        "Mriga": ("মৃগ", "मृग"),
        "Vanara": ("বানর", "वानर"),
        "Nakula": ("নকুল", "नकुल"),
        "Simha": ("সিংহ", "सिंह"),
        # Gana
        "Deva": ("দেব", "देव"),
        "Dev": ("দেব", "देव"),
        "Manushya": ("মনুষ্য", "मनुष्य"),
        "Rakshasa": ("রাক্ষস", "राक्षस"),
        # Nadi
        "Adi": ("আদি", "आदि"),
        "Madhya": ("মধ্য", "मध्य"),
        "Antya": ("অন্ত্য", "अंत्य"),
        "Ant": ("অন্ত্য", "अंत्य"),
        # Tatva
        "Fire": ("অগ্নি", "अग्नि"),
        "Earth": ("পৃথ্বী", "पृथ्वी"),
        "Air": ("বায়ু", "वायु"),
        "Water": ("জল", "जल"),
        # Paya
        "Gold": ("স্বর্ণ", "स्वर्ण"),
        "Silver": ("রৌপ্য", "रजत"),
        "Copper": ("তাম্র", "ताम्र"),
        "Iron": ("লৌহ", "लौह"),
        # Yunja
        "Poorva": ("পূর্ব", "पूर्व"),
        "Purva": ("পূর্ব", "पूर्व"),
        "Antya Yunja": ("অন্ত্য", "अंत्य"),
        # Rajju
        "Pada": ("পাদ", "पाद"),
        "Kati": ("কটি", "कटि"),
        "Udara": ("উদর", "उदर"),
        "Nabhi": ("নাভি", "नाभि"),
        "Kantha": ("কণ্ঠ", "कंठ"),
        "Shiro": ("শির", "शिर"),
        # Paksha and tithi
        "Shukla": ("শুক্ল", "शुक्ल"),
        "Krishna": ("কৃষ্ণ", "कृष्ण"),
        "Pratipada": ("প্রতিপদ", "प्रतिपदा"),
        "Dwitiya": ("দ্বিতীয়া", "द्वितीया"),
        "Tritiya": ("তৃতীয়া", "तृतीया"),
        "Chaturthi": ("চতুর্থী", "चतुर्थी"),
        "Panchami": ("পঞ্চমী", "पंचमी"),
        "Shashthi": ("ষষ্ঠী", "षष्ठी"),
        "Saptami": ("সপ্তমী", "सप्तमी"),
        "Ashtami": ("অষ্টমী", "अष्टमी"),
        "Navami": ("নবমী", "नवमी"),
        "Dashami": ("দশমী", "दशमी"),
        "Ekadashi": ("একাদশী", "एकादशी"),
        "Dvadashi": ("দ্বাদশী", "द्वादशी"),
        "Trayodashi": ("ত্রয়োদশী", "त्रयोदशी"),
        "Chaturdashi": ("চতুর্দশী", "चतुर्दशी"),
        "Purnima": ("পূর্ণিমা", "पूर्णिमा"),
        "Amavasya": ("অমাবস্যা", "अमावस्या"),
        # Nitya yoga
        "Vishkambha": ("বিষ্কম্ভ", "विष्कंभ"),
        "Priti": ("প্রীতি", "प्रीति"),
        "Ayushman": ("আয়ুষ্মান", "आयुष्मान"),
        "Saubhagya": ("সৌভাগ্য", "सौभाग्य"),
        "Shobhana": ("শোভন", "शोभन"),
        "Atiganda": ("অতিগণ্ড", "अतिगंड"),
        "Sukarma": ("সুকর্মা", "सुकर्मा"),
        "Dhriti": ("ধৃতি", "धृति"),
        "Shula": ("শূল", "शूल"),
        "Ganda": ("গণ্ড", "गंड"),
        "Vriddhi": ("বৃদ্ধি", "वृद्धि"),
        "Dhruva": ("ধ্রুব", "ध्रुव"),
        "Vyaghata": ("ব্যাঘাত", "व्याघात"),
        "Harshana": ("হর্ষণ", "हर्षण"),
        "Vajra": ("বজ্র", "वज्र"),
        "Siddhi": ("সিদ্ধি", "सिद्धि"),
        "Vyatipata": ("ব্যতীপাত", "व्यतीपात"),
        "Variyan": ("বরীয়ান", "वरीयान"),
        "Parigha": ("পরিঘ", "परिघ"),
        "Shiva": ("শিব", "शिव"),
        "Siddha": ("সিদ্ধ", "सिद्ध"),
        "Sadhya": ("সাধ্য", "साध्य"),
        "Shubha": ("শুভ", "शुभ"),
        "Shubh": ("শুভ", "शुभ"),
        "Brahma": ("ব্রহ্ম", "ब्रह्म"),
        "Indra": ("ইন্দ্র", "इंद्र"),
        "Vaidhriti": ("বৈধৃতি", "वैधृति"),
        # Karana
        "Bava": ("বব", "बव"),
        "Balava": ("বালব", "बालव"),
        "Kaulava": ("কৌলব", "कौलव"),
        "Kaulav": ("কৌলব", "कौलव"),
        "Taitila": ("তৈতিল", "तैतिल"),
        "Gara": ("গর", "गर"),
        "Vanija": ("বণিজ", "वणिज"),
        "Vishti": ("বিষ্টি", "विष्टि"),
        "Shakuni": ("শকুনি", "शकुनि"),
        "Naga": ("নাগ", "नाग"),
        "Kintughna": ("কিন্তুঘ্ন", "किंस्तुघ्न"),
        # Doshas
        "Dosha": ("দোষ", "दोष"),
        "Dosh": ("দোষ", "दोष"),
        # Common words
        "Yes": ("হ্যাঁ", "हाँ"),
        "No": ("না", "नहीं"),
        "None": ("নেই", "नहीं"),
        "Favorable": ("অনুকূল", "अनुकूल"),
        "Favourable": ("অনুকূল", "अनुकूल"),
        "Unfavorable": ("প্রতিকূল", "प्रतिकूल"),
        "Unfavourable": ("প্রতিকূল", "प्रतिकूल"),
        "Not a Manglik": ("মাঙ্গলিক নন", "मांगलिक नहीं"),
        "Manglik": ("মাঙ্গলিক", "मांगलिक"),
        "Mild": ("মৃদু", "हल्का"),
        "Moderate": ("মাঝারি", "मध्यम"),
        "Strong": ("প্রবল", "प्रबल"),
        "High": ("প্রবল", "प्रबल"),
        "Low": ("মৃদু", "हल्का"),
    }
)

_SUFFIX = re.compile(r"\s*\((?:R|Me|Mo|Ma|Su|Ju|Ve|Sa|Ra|Ke|[A-Za-z ]+)\)\s*$")


def tr(term: object, lang: str) -> str:
    """The term in `lang` (en/bn/hi); the English term if not known."""
    text = str(term if term is not None else "").strip()
    if lang not in ("bn", "hi") or not text:
        return text
    idx = 0 if lang == "bn" else 1
    retro = text.endswith("(R)")
    key = _SUFFIX.sub("", text).strip()
    hit = _T.get(key.lower())
    if hit is None and " " in key:
        parts = [_T.get(w.lower()) for w in key.split()]
        if all(parts):
            hit = (" ".join(p[0] for p in parts if p), " ".join(p[1] for p in parts if p))  # type: ignore[index]
    if hit is None:
        return text
    word = hit[idx]
    return f"{word} ({'ব' if lang == 'bn' else 'व'})" if retro else word


def sign(index_0: int, lang: str) -> str:
    i = index_0 % 12
    return {"bn": SIGNS_BN, "hi": SIGNS_HI}.get(lang, SIGNS_EN)[i]


_DIGITS = {
    "bn": str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"),
    "hi": str.maketrans("0123456789", "०१२३४५६७८९"),
}


def num(value: object, lang: str) -> str:
    """Bengali digits for `bn`; Hindi keeps Western digits (as Indian print media does)."""
    text = str(value)
    return text.translate(_DIGITS["bn"]) if lang == "bn" else text
