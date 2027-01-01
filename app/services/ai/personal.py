"""Questions whose answer we already hold, answered without the model.

"What is my name?", "which spelling of my name is lucky?" and "suggest ten
spellings" are not questions of interpretation. The first is a saved field and
the other two are arithmetic the name-correction page already does. Sent to a
language model they went wrong in two ways: on a busy minute the reader got a
chart summary instead of an answer, and on a quiet one the model made up its
own rules ("S is the sound of Venus") because nothing had been computed for it.

So these are recognised here, narrowly, and answered from the same engine as
the Numerology page. It also costs nothing: the free tier allows each model
only a hundred requests a day.

The test is strict on purpose. Every word of the question must be one we
understand, so "is Rahul a good name for my son" is never answered with the
reader's own name; it goes on to the model, with `facts_for_model` beside it.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from loguru import logger

from app.services.ai import retrieval

LANGS = ("en", "bn", "hi")

#: Placeholders the chat endpoint fills in when no name was saved.
_NO_NAME = {"", "user", "native", "seeker", "guest", "test"}

_NAME = {
    "name", "names", "nam", "naam", "namer", "namta", "namti", "name's", "naamer",
    "নাম", "নামের", "নামটা", "নামটি", "নামে", "নামকে", "নামগুলো",
    "नाम", "नामों",
}  # fmt: skip
_SELF = {
    "my", "me", "i", "amar", "amr", "amake", "amay", "ami", "nijer", "mera", "mere", "meri", "mujhe",
    "apna", "apne",
    "আমার", "আমাকে", "আমায়", "আমি", "নিজের",
    "मेरा", "मेरे", "मेरी", "मुझे", "अपना", "अपने", "मैं",
}  # fmt: skip
#: Somebody or something else's name is being discussed.
_OTHER = {
    "baby", "babies", "child", "children", "kid", "son", "daughter", "boy", "girl", "newborn",
    "bacha", "baccha", "bachha", "bachar", "bacchar", "chele", "cheler", "meye", "meyer", "beta", "beti",
    "babu", "shishu", "sontan", "sontaner",
    "company", "business", "brand", "shop", "firm", "dokan", "dokaner", "byabsa", "byabsar", "startup",
    "wife", "husband", "bou", "bor", "stri", "swami", "partner", "friend", "bondhu", "brother", "sister",
    "father", "mother", "baba", "babar", "maa", "mayer", "bhai", "bon",
    "সন্তান", "সন্তানের", "বাচ্চা", "বাচ্চার", "শিশু", "শিশুর", "ছেলে", "ছেলের", "মেয়ে", "মেয়ের",
    "কোম্পানি", "কোম্পানির", "ব্যবসা", "ব্যবসার", "দোকান", "দোকানের", "ব্র্যান্ড",
    "স্ত্রী", "স্ত্রীর", "স্বামী", "স্বামীর", "বাবা", "বাবার", "মা", "মায়ের", "ভাই", "বোন", "বন্ধু",
    "बच्चा", "बच्चे", "बेटा", "बेटे", "बेटी", "शिशु", "कंपनी", "व्यापार", "दुकान", "ब्रांड",
    "पत्नी", "पति", "पिता", "माता", "भाई", "बहन", "दोस्त",
}  # fmt: skip
_CORRECT = {
    "correction", "corrections", "correct", "correcting", "spelling", "spellings", "banan", "bananta", "bananer",
    "change", "changes", "changing", "bodlano", "bodlabo", "bodlate", "bodle", "bodol", "bodlale",
    "badal", "badla", "badalna", "sudhar", "sudharna", "songshodhon", "sanshodhan", "shongshodhon",
    "vibration", "harmonizer", "fix", "better", "lucky", "suit", "suits", "suitable", "improve", "numerology",
    "সংশোধন", "সংশোধনের", "বানান", "বানানটা", "বানানের", "বদল", "বদলাব", "বদলাবো", "বদলানো", "বদলালে",
    "পরিবর্তন", "শুভ", "নিউমেরোলজি", "সংখ্যাতত্ত্ব", "ভাইব্রেশন",
    "सुधार", "सुधारना", "वर्तनी", "बदल", "बदलना", "बदलाव", "संशोधन", "शुभ", "परिवर्तन",
}  # fmt: skip
_NUMBER = {
    "number", "numbers", "total", "compound", "sankhya", "songkha", "shongkha", "ank",
    "সংখ্যা", "নম্বর", "যোগফল", "अंक", "संख्या", "नंबर",
}  # fmt: skip
_SUGGEST = {
    "suggest", "suggestion", "suggestions", "recommend", "recommendation", "options", "option", "list",
    "সাজেস্ট", "সাজেশন", "সুপারিশ", "তালিকা", "सुझाव", "सुझाएं", "सुझाइए", "सुझाओ", "सूची",
}  # fmt: skip
_BIRTH = {
    "dob", "birthday", "birth", "birthdate", "birthtime", "birthplace", "jonmo", "jonmodin", "jonmotarikh",
    "janam", "janm", "born",
    "জন্ম", "জন্মদিন", "জন্মতারিখ", "জন্মসময়", "জন্মস্থান", "জন্মের", "जन्म", "जन्मदिन", "जन्मतिथि", "जन्मस्थान",
}  # fmt: skip
_BIRTH_PART = {
    "date", "time", "place", "day", "details", "tarikh", "somoy", "shomoy", "jayga", "sthan", "samay", "tithi",
    "তারিখ", "সময়", "স্থান", "জায়গা", "দিন", "বিবরণ", "तारीख", "समय", "स्थान", "दिन", "विवरण",
}  # fmt: skip
#: Words that carry no meaning of their own here.
_FILLER = {
    "a", "an", "the", "is", "are", "was", "of", "for", "in", "to", "with", "by", "on", "and", "do", "does",
    "did", "you", "your", "know", "tell", "say", "said", "ask", "asked", "give", "show", "what", "whats",
    "what's", "which", "how", "can", "could", "should", "would", "will", "be", "please", "pls", "any",
    "some", "good", "best", "need", "needs", "want", "make", "made", "it", "this", "that", "new", "now",
    "according", "as", "per", "available", "possible",
    "ki", "kee", "kii", "ke", "er", "e", "ta", "ti", "to", "too", "ar", "r", "o", "oo", "ei", "eta", "oi", "ba",
    "bol", "bolo", "bolun", "bole", "bolte", "bolchi", "bollam", "janao", "jano", "janen", "jante", "chai", "cai",
    "dao", "dee", "de", "den", "din", "debe", "deben", "diye", "dekhao", "dekhan",
    "kor", "koro", "korun", "kora", "kore", "korbo", "korte", "korlam", "korle", "korben", "jay", "jabe", "jai",
    "hobe", "hoy", "hole", "holo", "ache", "achhe", "kono", "kichu", "kemon", "kivabe", "kibhabe", "koto",
    "kon", "konta", "kontar", "thik", "bhalo", "valo", "dorkar", "uchit", "jonno", "jonne", "mote", "onujayi",
    "tumi", "apni", "tomar", "abar", "ekta", "akta", "kichuta", "gulo", "shob", "sob",
    "kya", "hai", "hain", "ho", "ka", "ko", "se", "mein", "me", "batao", "bataiye", "bataen", "karo", "kare",
    "karna", "karein", "kaise", "kaisa", "kaunsa", "chahiye", "sakta", "sakte", "kuch", "koi", "do", "dijiye",
    "accha", "achha", "liye", "anusar",
    "কি", "কী", "কে", "এর", "এ", "টা", "টি", "টা?", "তো", "আর", "ও", "এই", "এটা", "ওই", "বা", "বল", "বলো",
    "বলুন", "বলে", "জানাও", "জানো", "জানেন", "জানতে", "চাই", "দাও", "দিন", "দেখাও", "দেখান",
    "কর", "করো", "করুন", "করা", "করে", "করব", "করবো", "করতে", "করলাম", "করলে", "যায়", "যাবে", "হবে", "হয়",
    "হলে", "হলো", "আছে", "কোন", "কোনো", "কোনটা", "কোনটি", "কিছু", "কেমন", "কীভাবে", "কিভাবে", "কত", "ঠিক",
    "ভালো", "দরকার", "উচিত", "জন্য", "মতে", "অনুযায়ী", "তুমি", "আপনি", "আবার", "একটা", "একটি", "সব", "নতুন",
    "জিজ্ঞেস", "জিজ্ঞাসা", "প্রয়োজন", "সেরা", "সবচেয়ে",
    "क्या", "है", "हैं", "हो", "का", "के", "की", "को", "से", "में", "पर", "बताओ", "बताइए", "बताएं", "करो",
    "करें", "करना", "कैसे", "कैसा", "कौन", "सा", "कौनसा", "चाहिए", "सकता", "सकते", "कुछ", "कोई", "दो", "दीजिए",
    "अच्छा", "लिए", "अनुसार", "नया", "नए", "कितना", "ठीक", "जरूरत", "सबसे",
}  # fmt: skip

_COUNT_WORDS = {
    "five": 5, "ten": 10, "paanch": 5, "panch": 5, "dosh": 10, "doshta": 10, "das": 10,
    "পাঁচ": 5, "পাঁচটা": 5, "পাঁচটি": 5, "দশ": 10, "দশটা": 10, "দশটি": 10, "पांच": 5, "पाँच": 5, "दस": 10,
}  # fmt: skip
_NATIVE_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯०१२३४५६७८९", "01234567890123456789")
_COUNT = re.compile(r"^(\d{1,2})(?:ta|ti|to|টা|টি|টে)?$")

MAX_NAMES = 10

# Bengali letters such as য় can be typed two ways; compare one form with itself.
_NAME, _SELF, _OTHER, _CORRECT, _NUMBER, _SUGGEST, _BIRTH, _BIRTH_PART, _FILLER = (
    {retrieval.normalise(w).lower() for w in group}
    for group in (_NAME, _SELF, _OTHER, _CORRECT, _NUMBER, _SUGGEST, _BIRTH, _BIRTH_PART, _FILLER)
)


def _tri(lang: str, en: str, bn: str, hi: str) -> str:
    return {"en": en, "bn": bn, "hi": hi}[lang]


def _words(text: str) -> list[str]:
    return re.findall(r"[^\s.,;:!?।॥\"“”‘()\[\]/–—-]+", retrieval.normalise(text or "").lower())


def saved_name(birth: dict[str, Any] | None) -> str:
    """The reader's own name, or "" when only a placeholder was saved."""
    name = re.sub(r"\s+", " ", str((birth or {}).get("name") or "")).strip()
    return "" if name.lower() in _NO_NAME else name


def _birth_date(birth: dict[str, Any] | None) -> str:
    try:
        return date(int(birth["year"]), int(birth["month"]), int(birth["day"])).isoformat()  # type: ignore[index]
    except (KeyError, TypeError, ValueError):
        return ""


def classify(question: str, birth: dict[str, Any] | None = None) -> tuple[str, int] | None:
    """``(kind, how many names)`` when this is one of ours, else ``None``.

    Kinds: ``own_name``, ``own_birth``, ``name_fix``, ``name_list``.
    """
    words = _words(question)
    if not words or len(words) > 16:
        return None
    own = set(_words(saved_name(birth)))
    count = 0
    left: list[str] = []
    for w in words:
        plain = w.translate(_NATIVE_DIGITS)
        m = _COUNT.match(plain)
        if m:
            count = int(m.group(1))
        elif w in _COUNT_WORDS:
            count = _COUNT_WORDS[w]
        else:
            left.append(w)
    seen = set(left)
    if seen & _OTHER:
        return None
    known = _NAME | _SELF | _CORRECT | _NUMBER | _SUGGEST | _BIRTH | _BIRTH_PART | _FILLER | own
    if seen - known:
        return None

    if seen & _NAME:
        if seen & _SUGGEST or (count and count > 1):
            return "name_list", max(1, min(count or 5, MAX_NAMES))
        if not (seen & _SELF or seen & own):
            return None
        if seen & (_CORRECT | _NUMBER):
            return "name_fix", max(1, min(count or 5, MAX_NAMES))
        # "Is my name good?" asks for a check; "what is my name?" does not.
        if seen & {"thik", "bhalo", "valo", "good", "kemon", "ঠিক", "ভালো", "কেমন", "अच्छा", "ठीक", "कैसा"}:
            return "name_fix", 5
        return ("own_name", 0) if not seen & (_BIRTH | _BIRTH_PART) else None
    if seen & _SELF and seen & _BIRTH:
        return "own_birth", 0
    return None


def is_about_names(question: str) -> bool:
    """Whether the question touches on a name at all, whoever it belongs to."""
    seen = set(_words(question))
    return bool(seen & _NAME and seen & (_CORRECT | _SUGGEST | _NUMBER | _OTHER | _SELF))


_CHILD = {
    retrieval.normalise(w).lower()
    for w in (
        "baby", "babies", "child", "children", "kid", "son", "daughter", "newborn", "bacha", "baccha", "bachha",
        "bachar", "bacchar", "chele", "cheler", "meye", "meyer", "beta", "beti", "babu", "shishu", "sontan", "sontaner",
        "সন্তান", "সন্তানের", "বাচ্চা", "বাচ্চার", "শিশু", "শিশুর", "ছেলে", "ছেলের", "মেয়ে", "মেয়ের",
        "बच्चा", "बच्चे", "बेटा", "बेटे", "बेटी", "शिशु",
    )
}  # fmt: skip
_A_DATE = re.compile(r"\b(?:19|20)\d{2}\b|\d{1,2}\s*[/.-]\s*\d{1,2}")


def _has_date(text: str) -> bool:
    return bool(_A_DATE.search((text or "").translate(_NATIVE_DIGITS)))


def child_name_question(question: str, earlier: list[str], lang: str) -> dict[str, Any] | None:
    """A child's name wanted, and nobody has said when the child was born.

    A name is chosen from the child's own birth star and numbers. Without them
    the model used the parent's, and offered girls' names for a son.
    """
    seen = set(_words(question))
    wants = seen & _SUGGEST or any(_COUNT.match(w.translate(_NATIVE_DIGITS)) for w in seen) or seen & {
        "rakhbo", "rakha", "debo", "রাখব", "রাখবো", "রাখা", "দেব", "रखें", "रखूं", "choose", "pick",
    }  # fmt: skip
    if lang not in LANGS or not (seen & _NAME and seen & _CHILD and wants):
        return None
    if any(_has_date(t) for t in [question, *earlier]):
        return None
    reply = _tri(
        lang,
        "A child's name is chosen from the child's own birth star and birth numbers, not the parent's. "
        "Please send me the child's date of birth, time and place, and whether it is for a boy or a girl. "
        "I will then give you the lucky first letter and names that fit.",
        "সন্তানের নাম ঠিক হয় তার নিজের জন্ম নক্ষত্র ও জন্মসংখ্যা থেকে, বাবা-মায়েরটা থেকে নয়। "
        "সন্তানের জন্ম তারিখ, সময় ও জায়গা লিখুন, আর নামটি ছেলের না মেয়ের জন্য তাও জানান। "
        "তাহলে শুভ প্রথম অক্ষর ও মানানসই নাম দিতে পারব।",
        "बच्चे का नाम उसके अपने जन्म नक्षत्र और जन्मांक से चुना जाता है, माता-पिता के नहीं। "
        "बच्चे की जन्म तिथि, समय और स्थान लिखें, और बताएं कि नाम लड़के के लिए है या लड़की के लिए। "
        "फिर मैं शुभ पहला अक्षर और उपयुक्त नाम बता सकूँगा।",
    )
    return _done(reply, "self", lang)


_MONTHS = {
    retrieval.normalise(w).lower(): n
    for n, group in enumerate(
        (
            "jan january জানুয়ারি जनवरी", "feb february ফেব্রুয়ারি फरवरी", "mar march মার্চ मार्च", "apr april এপ্রিল अप्रैल",
            "may মে मई", "jun june জুন जून", "jul july জুলাই जुलाई", "aug august আগস্ট अगस्त",
            "sep sept september সেপ্টেম্বর सितंबर", "oct october অক্টোবর अक्टूबर", "nov november নভেম্বর नवंबर",
            "dec december ডিসেম্বর दिसंबर",
        ),
        1,
    )
    for w in group.split()
}  # fmt: skip
_BOY = {retrieval.normalise(w).lower() for w in ("son", "boy", "chele", "cheler", "beta", "male", "ছেলে", "ছেলের", "ছেলের", "बेटा", "बेटे", "लड़का", "लड़के")}
_GIRL = {retrieval.normalise(w).lower() for w in ("daughter", "girl", "meye", "meyer", "beti", "female", "মেয়ে", "মেয়ের", "बेटी", "लड़की")}
_PM = {retrieval.normalise(w).lower() for w in ("pm", "p.m", "bikel", "bikal", "sondha", "sondhya", "rat", "raat", "dupur", "shaam", "dopahar", "বিকেল", "বিকাল", "সন্ধ্যা", "রাত", "দুপুর", "शाम", "रात", "दोपहर")}
_AM = {retrieval.normalise(w).lower() for w in ("am", "a.m", "sokal", "sokale", "bhor", "bhore", "subah", "morning", "সকাল", "সকালে", "ভোর", "ভোরে", "सुबह")}
_BIRTH_NOISE = {
    retrieval.normalise(w).lower()
    for w in (
        "time", "at", "somoy", "somay", "samay", "tay", "te", "ta", "baje", "born", "night", "evening", "afternoon", "noon",
        "place", "jayga", "date", "সময়", "টায়", "টা", "জায়গা", "জন্ম", "তারিখ", "बजे", "समय", "स्थान", "जन्म",
    )
}  # fmt: skip
_MORE = {retrieval.normalise(w).lower() for w in ("more", "another", "other", "aro", "onno", "arekta", "arektu", "kichu", "some", "few", "আরও", "আরো", "অন্য", "और", "दूसरे")}


def parse_birth(text: str) -> dict[str, Any] | None:
    """Day, month, year and, when written, time and place from a chat message."""
    plain = retrieval.normalise(text or "").translate(_NATIVE_DIGITS).lower()
    m = re.search(r"\b(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})\b", plain)
    if m:
        year, month, day = map(int, m.groups())
    else:
        m = re.search(r"\b(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{4})\b", plain)
        if m:
            day, month, year = map(int, m.groups())
        else:
            m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([^\W\d]\S*?)[\s,]+(\d{4})\b", plain)
            if not m or m[2] not in _MONTHS:
                return None
            day, month, year = int(m[1]), _MONTHS[m[2]], int(m[3])
    try:
        date(year, month, day)
    except ValueError:
        return None
    rest = plain[: m.start()] + " , " + plain[m.end() :]
    out: dict[str, Any] = {"day": day, "month": month, "year": year}
    words = set(_words(rest))
    t = re.search(r"\b(\d{1,2})[:.](\d{2})\s*(am|pm)?|\b(\d{1,2})\s*(am|pm|tay|টায়|ta\b|টা|baje|बजे)", rest)
    if t:
        hour, minute = int(t[1] or t[4]), int(t[2] or 0)
        half = t[3] or t[5] or ""
        # "raat 2:30" is after midnight, "raat 9:30" is not.
        late = {"rat", "raat", "রাত", "रात"} & words
        if hour < 12 and (half == "pm" or (half != "am" and words & _PM and not (late and hour < 5))):
            hour += 12
        elif hour == 12 and (half == "am" or late):
            hour = 0
        if hour < 24 and minute < 60:
            out |= {"hour": hour, "minute": minute}
        rest = rest[: t.start()] + " , " + rest[t.end() :]
    noise = _OTHER | _NAME | _SELF | _SUGGEST | _FILLER | _BIRTH | _BIRTH_PART | _BOY | _GIRL | _PM | _AM | _BIRTH_NOISE | _CHILD
    place = " ".join(w for w in _words(rest) if w not in noise and not any(c.isdigit() for c in w))
    if place:
        out["place"] = place
    return out


def child_from_chat(turns: list[str]) -> dict[str, Any] | None:
    """The child being named in this chat, once the birth date is known.

    `turns` are the reader's messages, newest last. The newest must be about it:
    the birth details themselves, a name, or "more".
    """
    if not turns:
        return None
    asked = next((i for i, t in enumerate(turns) if (w := set(_words(t))) & _NAME and w & _CHILD), None)
    if asked is None:
        return None
    born = next(((i, b) for i, t in reversed(list(enumerate(turns))) if i >= asked and (b := parse_birth(t))), None)
    newest = set(_words(turns[-1]))
    if born is None or not (born[0] == len(turns) - 1 or newest & (_NAME | _MORE)):
        return None
    said = {w for t in turns[asked:] for w in _words(t)}
    out = dict(born[1])
    if bool(said & _BOY) != bool(said & _GIRL):
        out["gender"] = "male" if said & _BOY else "female"
    return out


def child_facts(child: dict[str, Any], lang: str) -> dict[str, Any]:
    """What the child's own birth says about the name, for the model to work from."""
    from app.services.ai import feature_tools

    a = _correction("Name", _birth_date(child), lang if lang in LANGS else "en", 1)
    out: dict[str, Any] = {"born": _birth_date(child), "mulank": a.mulank, "bhagyank": a.bhagyank}
    out["for"] = {"male": "a boy", "female": "a girl"}.get(child.get("gender", ""), "not said; offer both, marked")
    if "hour" in child:
        parsed = feature_tools._birth({}, child)
        star = feature_tools._nakshatra(parsed, lang)
        out["birth_place_used"] = parsed["place"]
        out["birth_star"] = star.get("nakshatra")
        out["first_letter"] = {"english": feature_tools._nakshatra(parsed, "en").get("name_syllable"), "local": star.get("name_syllable")}
    else:
        out["first_letter"] = "needs the time of birth; ask for it, and choose by number until then"
    return out


def about_someone_else(question: str) -> bool:
    return bool(set(_words(question)) & _OTHER)


# --------------------------------------------------------------------------- answers
def _correction(name: str, iso: str, lang: str, limit: int) -> Any:
    from app.services.astrology.name_correction import build_name_correction

    return build_name_correction(name, 1, 1, language=lang, birth_date=iso, limit=limit)


def _syllable(birth: dict[str, Any] | None, lang: str) -> str:
    """The naming letter of the birth star's quarter, or ""."""
    from app.services.ai import feature_tools

    try:
        parsed = feature_tools._birth({}, birth)
        return str(feature_tools._nakshatra(parsed, lang).get("name_syllable") or "") if parsed else ""
    except Exception as exc:  # noqa: BLE001 - an extra, not the answer
        logger.debug("No naming letter: {}", exc)
        return ""


def _change_text(s: Any, lang: str) -> str:
    added, removed = ", ".join(s.added_letters), ", ".join(s.removed_letters)
    bits = []
    if added:
        bits.append(_tri(lang, f"add {added}", f"{added} যোগ", f"{added} जोड़ें"))
    if removed:
        bits.append(_tri(lang, f"drop {removed}", f"{removed} বাদ", f"{removed} हटाएँ"))
    return "; ".join(bits)


def _render_names(res: Any, kind: str, want: int, syllable: str, lang: str) -> str:
    a = res.audit
    stop = "." if lang == "en" else "।"
    lines = [
        _tri(
            lang,
            f"Your name **{a.spelling}** adds up to **{a.compound}**, root number **{a.root}** ({a.planet}). "
            f"Your birth numbers are Mulank {res.mulank} and Bhagyank {res.bhagyank}.",
            f"আপনার নাম **{a.spelling}**-এর মোট সংখ্যা **{a.compound}**, মূল সংখ্যা **{a.root}** ({a.planet})। "
            f"আপনার মূলাঙ্ক {res.mulank} ও ভাগ্যাঙ্ক {res.bhagyank}।",
            f"आपके नाम **{a.spelling}** का कुल अंक **{a.compound}** और मूल अंक **{a.root}** ({a.planet}) है। "
            f"आपका मूलांक {res.mulank} और भाग्यांक {res.bhagyank} है।",
        )
    ]
    lines.append(
        _tri(lang, "**Present spelling:** ", "**এখনকার বানান:** ", "**अभी की वर्तनी:** ")
        + f"{a.verdict}{stop} {' '.join(a.reasons[:3])}"
    )

    picks = [s for s in res.suggestions if not s.is_current][:want]
    if picks:
        lines.append(
            _tri(
                lang,
                f"**{len(picks)} spellings that suit your birth numbers:**",
                f"**আপনার জন্মসংখ্যার সাথে মানানসই {len(picks)}টি বানান:**",
                f"**आपके जन्मांक के अनुकूल {len(picks)} वर्तनियाँ:**",
            )
        )
        rows = []
        for i, s in enumerate(picks, 1):
            change = _change_text(s, lang)
            rows.append(
                f"{i}. **{s.suggested_spelling}** → {s.new_compound} ({s.new_single_digit}), {s.compound_title}"
                + (f" — {change}" if change else "")
                + f"; {s.pronunciation_label}"
            )
        lines.append("\n".join(rows))
        if len(picks) < want:
            lines.append(
                _tri(
                    lang,
                    f"Only {len(picks)} natural spellings suit your numbers, so I have not padded the list to {want}.",
                    f"স্বাভাবিক বানানের মধ্যে {len(picks)}টিই আপনার সংখ্যার সাথে মেলে, তাই জোর করে {want}টি দিলাম না।",
                    f"स्वाभाविक वर्तनियों में {len(picks)} ही आपके अंकों से मेल खाती हैं, इसलिए सूची {want} तक नहीं बढ़ाई।",
                )
            )
        top = picks[0]
        lines.append(
            _tri(lang, "**My first choice:** ", "**প্রথম পছন্দ:** ", "**पहली पसंद:** ")
            + f"{top.suggested_spelling}{stop} {top.why_auspicious}"
            + (f" {top.warnings[0]}" if top.warnings else "")
        )
    elif res.target_notice:
        lines.append(res.target_notice)
    if res.notice:
        lines.append(res.notice)
    if kind == "name_fix" and picks and res.activation_steps:
        lines.append(
            _tri(lang, "**Before you change it:** ", "**বদলানোর আগে:** ", "**बदलने से पहले:** ")
            + " ".join(res.activation_steps[:2])
        )
    if kind == "name_list" and syllable:
        lines.append(
            _tri(
                lang,
                f"These are spellings of your own name. For a completely new name, your birth star's letter is **{syllable}**.",
                f"এগুলি আপনার নিজের নামের বানান। একেবারে নতুন নাম চাইলে আপনার জন্ম নক্ষত্রের অক্ষর **{syllable}** দিয়ে শুরু করুন।",
                f"ये आपके अपने नाम की वर्तनियाँ हैं। बिल्कुल नया नाम चाहें तो आपके जन्म नक्षत्र का अक्षर **{syllable}** है।",
            )
        )
    return "\n\n".join(x.strip() for x in lines if x and x.strip())


_FOLLOW: dict[str, dict[str, list[str]]] = {
    "names": {
        "en": ["Suggest 10 spellings of my name", "What do my Mulank and Bhagyank say?", "Which mobile number suits me?"],
        "bn": ["আমার নামের ১০টি বানান সাজেস্ট করুন", "আমার মূলাঙ্ক ও ভাগ্যাঙ্ক কী বলে?", "আমার জন্য কোন মোবাইল নম্বর শুভ?"],
        "hi": ["मेरे नाम की 10 वर्तनी सुझाएं", "मेरा मूलांक और भाग्यांक क्या कहता है?", "मेरे लिए कौन सा मोबाइल नंबर शुभ है?"],
    },
    "self": {
        "en": ["Is the spelling of my name lucky?", "Which dasha am I running now?", "What is my Moon sign and nakshatra?"],
        "bn": ["আমার নামের বানান কি শুভ?", "আমার বর্তমান মহাদশা ও অন্তর্দশা কেমন?", "আমার রাশি ও নক্ষত্র কী?"],
        "hi": ["क्या मेरे नाम की वर्तनी शुभ है?", "मेरी वर्तमान महादशा कौन सी है?", "मेरी राशि और नक्षत्र क्या है?"],
    },
}


def _done(reply: str, follow: str, lang: str, tool: str | None = None) -> dict[str, Any]:
    citations = []
    if tool:
        citations.append({
            "source": _tri(lang, "Chaldean name numerology", "চ্যালডিয়ান নাম সংখ্যাতত্ত্ব", "कैल्डियन नाम अंकशास्त्र"),
            "category": "numerology",
            "snippet": "",
        })
    return {
        "reply": reply,
        "tools_called": [tool] if tool else [],
        "citations": citations,
        "suggested_followups": list(_FOLLOW[follow][lang]),
        "answered": True,
    }


def answer(question: str, birth: dict[str, Any] | None, lang: str) -> dict[str, Any] | None:
    """A finished reply, or ``None`` when the model should take it."""
    if lang not in LANGS:
        return None
    hit = classify(question, birth)
    if hit is None:
        return None
    kind, want = hit
    name, iso = saved_name(birth), _birth_date(birth)

    if kind == "own_name":
        if name:
            return _done(_tri(lang, f"Your name is {name}.", f"আপনার নাম {name}।", f"आपका नाम {name} है।"), "self", lang)
        return _done(
            _tri(
                lang,
                "I do not have your name yet. Add it with your birth details and I will remember it for your readings.",
                "আপনার নাম এখনও আমার কাছে নেই। জন্ম তথ্যের সাথে নামটি যোগ করুন, তাহলে প্রতিটি বিচারে সেটি ব্যবহার করতে পারব।",
                "आपका नाम अभी मेरे पास नहीं है। जन्म विवरण के साथ नाम जोड़ें, फिर हर विचार में उसका उपयोग कर सकूँगा।",
            ),
            "self",
            lang,
        )

    if kind == "own_birth":
        if not iso:
            return None
        d = date.fromisoformat(iso)
        when = f"{d.day:02d}-{d.month:02d}-{d.year}"
        try:
            clock = f"{int(birth.get('hour')):02d}:{int(birth.get('minute') or 0):02d}"  # type: ignore[union-attr]
        except (TypeError, ValueError):
            clock = ""
        place = str((birth or {}).get("place") or "").strip()
        text = _tri(lang, f"Your saved birth details: {when}", f"আপনার সংরক্ষিত জন্ম তথ্য: {when}", f"आपका सहेजा गया जन्म विवरण: {when}")
        if clock:
            text += _tri(lang, f", {clock} (24-hour clock)", f", সময় {clock} (২৪ ঘণ্টার হিসাবে)", f", समय {clock} (24 घंटे के अनुसार)")
        if place:
            text += f", {place}"
        text += "." if lang == "en" else "।"
        text += _tri(
            lang,
            " If any of this is wrong, correct it, because the whole chart depends on it.",
            " কিছু ভুল থাকলে ঠিক করে নিন, কারণ পুরো কুণ্ডলী এর উপর নির্ভর করে।",
            " कुछ गलत हो तो ठीक कर लें, क्योंकि पूरी कुंडली इसी पर निर्भर है।",
        )
        return _done(text, "self", lang)

    if not name or not iso:
        return _done(
            _tri(
                lang,
                "To check a name I need its English spelling and your date of birth. Add both in your birth details and ask me again.",
                "নাম বিচার করতে নামের ইংরেজি বানান ও আপনার জন্ম তারিখ লাগবে। জন্ম তথ্যে দুটিই যোগ করে আবার জিজ্ঞাসা করুন।",
                "नाम जाँचने के लिए अंग्रेज़ी वर्तनी और आपकी जन्म तिथि चाहिए। जन्म विवरण में दोनों जोड़कर फिर पूछें।",
            ),
            "self",
            lang,
        )
    try:
        res = _correction(name, iso, lang, max(want, 5))
        syllable = _syllable(birth, lang) if kind == "name_list" else ""
        return _done(_render_names(res, kind, want, syllable, lang), "names", lang, "calculate_numerology_tool")
    except Exception as exc:  # noqa: BLE001 - the model can still answer
        logger.warning("Name check failed, leaving it to the model: {}", exc)
        return None


_WHY = {
    retrieval.normalise(w).lower()
    for w in ("why", "reason", "explain", "keno", "karon", "kano", "কেন", "কারণ", "ব্যাখ্যা", "क्यों", "कारण")
}
_ORDINAL = {
    retrieval.normalise(w).lower(): n
    for n, group in {
        1: ("first", "1st", "prothom", "pratham", "pehla", "pehli", "প্রথম", "পহেলা", "पहला", "पहली"),
        2: ("second", "2nd", "ditiyo", "dwitiyo", "dusra", "dusri", "দ্বিতীয়", "दूसरा", "दूसरी"),
        3: ("third", "3rd", "tritiyo", "tisra", "tisri", "তৃতীয়", "तीसरा", "तीसरी"),
        4: ("fourth", "4th", "choturtho", "chautha", "চতুর্থ", "चौथा", "चौथी"),
        5: ("fifth", "5th", "ponchom", "panchwa", "পঞ্চম", "पांचवा", "पाँचवीं"),
    }.items()
    for w in group
}  # fmt: skip


def explain_spelling(
    question: str, birth: dict[str, Any] | None, lang: str, previous: str
) -> dict[str, Any] | None:
    """ "Why is the first spelling good?", right after a list of spellings.

    The reasons are the ones it was chosen for. Asked to word them, the model
    added its own ("the two sixes are Saturn and Rahu").
    """
    if lang not in LANGS or about_someone_else(question):
        return None
    before = classify(previous, birth) if previous else None
    if not before or before[0] not in {"name_fix", "name_list"}:
        return None
    words = _words(question)
    name, iso = saved_name(birth), _birth_date(birth)
    if not name or not iso or not set(words) & _WHY:
        return None
    try:
        picks = [s for s in _correction(name, iso, lang, max(before[1], 5)).suggestions if not s.is_current][: before[1]]
    except Exception as exc:  # noqa: BLE001
        logger.warning("Spelling reasons skipped: {}", exc)
        return None
    pick = next((s for s in picks if set(_words(s.suggested_spelling)) <= set(words)), None)
    if pick is None:
        nth = next((_ORDINAL[w] for w in words if w in _ORDINAL), None)
        if nth is None and not set(words) & (_CORRECT | _NAME):
            return None
        nth = nth or 1
        if nth > len(picks):
            return None
        pick = picks[nth - 1]
    lines = [
        _tri(
            lang,
            f"**{pick.suggested_spelling}** adds up to **{pick.new_compound}**, root number **{pick.new_single_digit}** "
            f"({pick.compound_title}). It suits you for these reasons:",
            f"**{pick.suggested_spelling}** বানানের মোট সংখ্যা **{pick.new_compound}**, মূল সংখ্যা "
            f"**{pick.new_single_digit}** ({pick.compound_title})। এই কারণে এটি আপনার সাথে মানায়:",
            f"**{pick.suggested_spelling}** का कुल अंक **{pick.new_compound}** और मूल अंक **{pick.new_single_digit}** "
            f"({pick.compound_title}) है। यह इन कारणों से आपके अनुकूल है:",
        )
    ]
    reasons = list(pick.number_check.reasons) if pick.number_check else []
    lines.append("\n".join(f"- {r}" for r in [*reasons, pick.compound_meaning, pick.sound_harmony] if r))
    if pick.warnings:
        lines.append(pick.warnings[0])
    return _done("\n\n".join(lines), "names", lang, "calculate_numerology_tool")


def facts_for_model(
    question: str, birth: dict[str, Any] | None, lang: str, previous: str = ""
) -> dict[str, Any] | None:
    """The computed name check, for a name question the model has to word itself.

    `previous` is the reader's question before this one: "why is the first
    spelling good?" says nothing about a name but follows straight on from it.
    """
    follows = bool(set(_words(question)) & _CORRECT) and (classify(previous, birth) or ("",))[0] in {"name_fix", "name_list"}
    if about_someone_else(question) or not (is_about_names(question) or follows):
        return None
    name, iso = saved_name(birth), _birth_date(birth)
    if not name or not iso:
        return None
    lang = lang if lang in LANGS else "en"
    try:
        res = _correction(name, iso, lang, MAX_NAMES)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Name facts skipped: {}", exc)
        return None
    return {
        "name": res.audit.spelling,
        "total": res.audit.compound,
        "root": res.audit.root,
        "planet": res.audit.planet,
        "verdict": res.audit.verdict,
        "why": res.audit.reasons[:3],
        "mulank": res.mulank,
        "bhagyank": res.bhagyank,
        "suitable_spellings": [
            {"spelling": s.suggested_spelling, "total": s.new_compound, "meaning": s.compound_title}
            | ({"why": s.why_auspicious} if i < 3 else {})
            for i, s in enumerate(x for x in res.suggestions if not x.is_current)
        ],
        "birth_star_letter": _syllable(birth, lang),
        "steps": res.activation_steps[:3],
    }


def check_names(names: Any, birth_date: str, lang: str, respell: bool = False) -> list[dict[str, Any]]:
    """Total and verdict for candidate names, so the model never adds letters itself.

    With `respell`, a name whose number does not suit is given in the nearest
    spelling that does that sounds the same. A child's list came back with one
    name six times over because only one of the model's ideas happened to fit.
    """
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in names if isinstance(names, list) else [names]:
        text = re.sub(r"\s+", " ", str(raw or "")).strip()[:60]
        if not text or text.lower() in seen or len(out) == 15:
            continue
        seen.add(text.lower())
        try:
            a = _correction(text, birth_date, lang if lang in LANGS else "en", 8 if respell else 1)
        except Exception:  # noqa: BLE001 - one unreadable name must not lose the rest
            continue
        audit = a.audit
        row = {
            "name": text,
            "total": audit.compound,
            "root": audit.root,
            "fit": audit.number_check.status_label,
            "suitable": audit.number_check.status in ("best", "safe"),
        }
        if respell and not row["suitable"]:
            onset = re.match(r"[^aeiou]*", text.lower())[0]  # Dhananjay must not become Daananjay
            near = next(
                (
                    s for s in a.suggestions
                    if s.number_check.status in ("best", "safe") and s.same_pronunciation
                    and re.match(r"[^aeiou]*", s.suggested_spelling.lower())[0] == onset
                ),
                None,
            )  # fmt: skip
            if near and near.suggested_spelling.lower() not in seen:
                seen.add(near.suggested_spelling.lower())
                row |= {
                    "name": near.suggested_spelling, "usual_spelling": text, "total": near.new_compound, "root": near.new_single_digit,
                    "fit": near.number_check.status_label, "suitable": True,
                }  # fmt: skip
        out.append(row)
    return out


# --------------------------------------------------------------------------- wording
_LOCAL_TERMS: dict[str, list[tuple[str, re.Pattern[str], str]]] = {}


def _terms(lang: str) -> list[tuple[str, re.Pattern[str], str]]:
    if lang not in _LOCAL_TERMS:
        from app.services.astrology.client_nakshatra_rules import (
            NAKSHATRA_NAMES,
            NAKSHATRA_NAMES_BN,
            NAKSHATRA_NAMES_HI,
        )
        from app.services.astrology.kundli_service import PLANET_NAMES_LOCALIZED
        from app.services.astrology.rashi_translations import RASHI_TRANSLATIONS

        pairs = dict(zip(NAKSHATRA_NAMES, NAKSHATRA_NAMES_BN if lang == "bn" else NAKSHATRA_NAMES_HI, strict=True))
        pairs |= {v["en"]["name"]: v[lang]["name"] for v in RASHI_TRANSLATIONS.values()}
        pairs |= {k: v[lang] for k, v in PLANET_NAMES_LOCALIZED.items() if v.get(lang)}
        _LOCAL_TERMS[lang] = [
            (en.lower(), re.compile(rf"(?<![A-Za-z]){re.escape(en)}(?![A-Za-z])"), local)
            for en, local in sorted(pairs.items(), key=lambda kv: -len(kv[0]))
        ]
    return _LOCAL_TERMS[lang]


#: Terms the model misspells in Bengali.
_BN_SPELLING = [
    (re.compile("ভাগ্য(?:ঙ্ক|ংক)"), "ভাগ্যাঙ্ক"),
    (re.compile("অন্(?:টার|তর|টর|তার)[\\s\u2010-\u2014-]?দ[শা]শ?া"), "অন্তর্দশা"),
    (re.compile("(মহা[\\s\u2010-\u2014-]?|(?<![\u0980-\u09ff]))দাশা"), r"\1দশা"),
]


#: The model sometimes writes numbers in Hindi digits; the whole site shows 1, 2, 3.
_HINDI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def plain_digits(text: str) -> str:
    """Hindi digits as 1, 2, 3, which every reader knows. Bengali digits stay."""
    return text.translate(_HINDI_DIGITS)


def localize_terms(text: str, lang: str, keep: str = "") -> str:
    """English sign, star and planet names in a Bengali or Hindi text, translated.

    "Scorpio" and "Anuradha" reached Bengali readers because the attached chart
    is written in English. `keep` is the reader's name: someone called Swati or
    Rohini must not have it translated.
    """
    if lang not in ("bn", "hi") or not text:
        return text
    text = plain_digits(text)
    kept = set(keep.lower().split())
    for english, pattern, local in _terms(lang):
        if english in kept or not pattern.search(text):
            continue
        text = pattern.sub(local, text)
        # "কেতু (Ketu)" has just become "কেতু (কেতু)".
        text = re.sub(rf"{re.escape(local)}\s*\({re.escape(local)}\)", local, text)
    if lang == "bn":
        for wrong, right in _BN_SPELLING:
            text = wrong.sub(right, text)
    return text


def follow_ups(line: str) -> list[str]:
    """The questions in one ``[FOLLOW_UP: a | b]`` line."""
    body = line.replace("[FOLLOW_UP:", "|").replace("]", "")
    return [q for q in (part.strip(" \u202f\t-*•") for part in body.split("|")) if q.strip(".… ")]


def split_follow_ups(raw: str) -> tuple[str, list[str]]:
    """``(reply, follow-up questions)`` from the model's text.

    It sometimes copies the tag as an empty heading and lists the questions
    under it; those belong with the buttons, not in the answer.
    """
    lines: list[str] = []
    chips: list[str] = []
    empty_tag = False
    for line in raw.splitlines():
        if "[FOLLOW_UP:" in line:
            found = follow_ups(line)
            chips.extend(found)
            empty_tag = empty_tag or not found
        elif empty_tag and re.match(r"\s*(?:[-*•]|\d+[.)])\s+.*\?\s*$", line):
            chips.append(re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip())
        else:
            lines.append(line)
    return "\n".join(lines).strip(), chips
