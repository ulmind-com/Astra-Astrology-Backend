"""How a KP reading says houses, planets and dates in English, Bengali and Hindi."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from app.services.astrology.gochar import (
    _BN_DIGITS,
    _ORDINALS_HI_IN,
    PLANET_NAMES,
    _of_bn,
    house_name,
    house_ordinal,
)

_MONTHS = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "bn": ("জানু", "ফেব্রু", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টে", "অক্টো", "নভে", "ডিসে"),
    "hi": ("जन", "फ़र", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितं", "अक्टू", "नवं", "दिसं"),
}  # fmt: skip


def pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def digits(text: object, lang: str) -> str:
    """Bengali digits for `bn`; Hindi keeps Western ones, like the rest of the site."""
    return str(text).translate(_BN_DIGITS) if lang == "bn" else str(text)


def planet(name: str, lang: str) -> str:
    row = PLANET_NAMES.get(name)
    return pick(lang, *row) if row else name


def of(name: str, lang: str) -> str:
    """The possessive: "Saturn's", "শনির", "शनि के"."""
    word = planet(name, lang)
    return _of_bn(word) if lang == "bn" else f"{word} के" if lang == "hi" else f"{word}'s"


def joined(items: Iterable[str], lang: str) -> str:
    """ "a, b and c" without repeating a word."""
    words = [w for w in dict.fromkeys(items) if w]
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} {pick(lang, 'and', 'ও', 'और')} {words[-1]}"


def either(names: Iterable[str], lang: str) -> str:
    """ "Saturn or Mars"; one planet named twice is said once."""
    words = [planet(n, lang) for n in dict.fromkeys(names) if n]
    return f" {pick(lang, 'or', 'বা', 'या')} ".join(words)


def houses(numbers: Iterable[int], lang: str) -> str:
    """ "houses 2, 6 and 10", "২, ৬ ও ১০ নম্বর ভাব", "भाव 2, 6 और 10"."""
    seen = sorted(set(numbers))
    if not seen:
        return pick(lang, "no house", "কোনো ভাব নয়", "कोई भाव नहीं")
    text = joined([digits(h, lang) for h in seen], lang)
    return pick(lang, f"house{'s' if len(seen) > 1 else ''} {text}", f"{text} নম্বর ভাব", f"भाव {text}")


def house_of(house: int, lang: str) -> str:
    """The house before a case ending: "the 7th house", "৭ম ভাবের", "सातवें भाव के"."""
    if lang == "bn":
        return f"{house_name(house, lang)}ের"
    if lang == "hi":
        return f"{_ORDINALS_HI_IN[house]} भाव के"
    return f"the {house_name(house, lang)}"


def day(raw: str, lang: str) -> str:
    """ "08-02-2027" as "8 Feb 2027"."""
    try:
        at = datetime.strptime(raw.strip(), "%d-%m-%Y")
    except ValueError:
        return raw
    return digits(f"{at.day} {_MONTHS.get(lang, _MONTHS['en'])[at.month - 1]} {at.year}", lang)


def dates(start: str, end: str, lang: str) -> str:
    return f"{day(start, lang)} – {day(end, lang)}"


def supports(helping: Iterable[int], holding: Iterable[int], lang: str) -> str:
    """One sentence on which of the houses help and which hold the matter back."""
    good, bad = sorted(set(helping)), sorted(set(holding))
    if good and bad:
        return pick(
            lang,
            f"{houses(good, lang).capitalize()} help{'s' if len(good) == 1 else ''}; {houses(bad, lang)} hold{'s' if len(bad) == 1 else ''} it back.",
            f"সহায় {houses(good, lang)}; বাধা {houses(bad, lang)}।",
            f"सहायक {houses(good, lang)}; बाधक {houses(bad, lang)}।",
        )
    if good:
        return pick(
            lang,
            f"{houses(good, lang).capitalize()} help{'s' if len(good) == 1 else ''}, and nothing holds it back.",
            f"সহায় {houses(good, lang)}; বাধার কোনো ভাব নেই।",
            f"सहायक {houses(good, lang)}; कोई बाधक भाव नहीं।",
        )
    if bad:
        return pick(
            lang,
            f"No helping house joins in; {houses(bad, lang)} hold{'s' if len(bad) == 1 else ''} it back.",
            f"সহায়ক কোনো ভাব যুক্ত নয়; বাধা {houses(bad, lang)}।",
            f"कोई सहायक भाव नहीं जुड़ा; बाधक {houses(bad, lang)}।",
        )
    return pick(
        lang,
        "The houses of this matter are quiet in your chart.",
        "এই বিষয়ের ভাবগুলো আপনার ছকে নীরব।",
        "इस विषय के भाव आपकी कुंडली में शांत हैं।",
    )


__all__ = [
    "dates", "day", "digits", "either", "house_name", "house_of", "house_ordinal",
    "houses", "joined", "of", "pick", "planet", "supports",
]  # fmt: skip
