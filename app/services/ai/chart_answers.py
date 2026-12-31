"""Plain questions about the reader's own chart, answered by the engine.

"Do I have Manglik dosha?", "which gem suits me?", "which dasha is running?",
"what is my rashi?" and "which raja yogas do I have?" each have one right
answer, and the Kundli page already shows it. Given the right gems and told
never to add to them, the model still offered four more. So these questions
are recognised as strictly as the name questions in `personal` (every word
must be known), answered from the engine, and are the same every time.

Anything that asks for a judgement ("how is my dasha", "why", another
person, a gem by name) goes to the model with the same facts beside it.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from loguru import logger

from app.services.ai import chart_focus, personal, retrieval
from app.services.ai.chart_focus import planet_name, say, sign_name


def _set(*words: str) -> set[str]:
    return {retrieval.normalise(w).lower() for w in words}


_GEM = _set(
    "gem", "gems", "gemstone", "gemstones", "stone", "stones", "ratna", "ratno", "rotno", "pathor", "ratan",
    "রত্ন", "রত্নটি", "রত্নপাথর", "পাথর", "रत्न", "पत्थर",
)  # fmt: skip
_MANGLIK = _set("manglik", "mangalik", "mangolik", "mangal", "kuja", "মাঙ্গলিক", "মঙ্গলিক", "मांगलिक", "मंगल")
_KAALSARP = _set("kaalsarp", "kalsarp", "kaal", "kal", "sarp", "kalsorpo", "কালসর্প", "कालसर्प")
_PITRA = _set("pitra", "pitru", "pitri", "পিতৃ", "पितृ", "पितर")
_CHANDAL = _set("chandal", "guru", "চণ্ডাল", "গুরু", "चांडाल", "चंडाल", "गुरु")
_DOSHA = _set("dosha", "doshas", "dosh", "dos", "দোষ", "দোষগুলি", "दोष")
_DASHA = _set(
    "dasha", "dasa", "dosha-antardasha", "mahadasha", "mohadasha", "antardasha", "ontordosha", "দশা", "মহাদশা",
    "অন্তর্দশা", "दशा", "महादशा", "अंतर्दशा", "अन्तर्दशा",
)  # fmt: skip
_RUNNING = _set(
    "now", "current", "currently", "running", "present", "ekhon", "akhon", "bortoman", "bortomane", "cholche",
    "cholchhe", "chol6e", "abhi", "chal", "rahi", "raha", "vartaman",
    "এখন", "বর্তমান", "বর্তমানে", "চলছে", "চলমান", "अभी", "वर्तमान", "चल", "रही", "रहा",
)  # fmt: skip
_SIGN = _set(
    "rashi", "rasi", "lagna", "logno", "lagno", "ascendant", "nakshatra", "nokkhotro", "nokshotro", "moonsign", "star",
    "rashiphal-sign", "sign", "moon", "রাশি", "লগ্ন", "নক্ষত্র", "चंद्र", "राशि", "लग्न", "नक्षत्र", "চন্দ্র",
)  # fmt: skip
_YOGA = _set(
    "yoga", "yogas", "yog", "yogs", "jog", "raja", "raj", "rajyog", "rajyoga", "rajjog", "rajjoga",
    "যোগ", "যোগগুলি", "রাজযোগ", "রাজ", "योग", "राजयोग", "राज",
)  # fmt: skip
_RAJ = _set("raja", "raj", "rajyog", "rajyoga", "rajjog", "rajjoga", "রাজযোগ", "রাজ", "राजयोग", "राज")
_ABOUT = _set(
    "kundli", "kundlite", "kundali", "kundalite", "kundlir", "kundlite", "chart", "horoscope", "koshthi", "kosthi",
    "wear", "wearing", "porbo", "porle", "porte", "pora", "porar", "pori", "parbo", "dharon", "pehnu", "pehnna",
    "have", "has", "there", "am", "or", "if", "naki", "na", "suits", "suit", "suitable", "lucky", "shubh", "shubho",
    "shuvo", "favourable", "favorable", "birth", "janma", "jonmo", "anukul",
    "কুন্ডলী", "কুণ্ডলী", "কুন্ডলীতে", "কুণ্ডলীতে", "কুন্ডলীর", "কুণ্ডলীর", "ছকে", "ছক", "জন্মছকে", "জন্ম", "জন্মছক",
    "পরব", "পরবো", "পরলে", "পরতে", "পরা", "পরি", "ধারণ", "উচিত", "শুভ", "অনুকূল", "উপযুক্ত", "নাকি", "না", "সবচেয়ে",
    "কুষ্ঠি", "কোষ্ঠী", "কোষ্ঠীতে", "মানায়", "উপযোগী",
    "कुंडली", "कुण्डली", "जन्म", "पहनूं", "पहनना", "पहनें", "पहन", "धारण", "शुभ", "अनुकूल", "उपयुक्त", "या", "नहीं",
    "कौनसी", "सी", "सबसे",
)  # fmt: skip
#: These ask how or whether it goes well: a reading, so the model's work.
_JUDGE = _set("kemon", "how", "kaisa", "kaise", "কেমন", "कैसा", "कैसी", "कैसे", "কীভাবে", "কিভাবে", "kivabe", "kibhabe")


_HORA = _set("hora", "horay", "horai", "horar", "হোরা", "হোরায়", "হোরার", "होरा")
_TODAY = _set("today", "today's", "aj", "aaj", "ajke", "ajker", "aajke", "aajker", "আজ", "আজকে", "আজকের", "आज")
_WORK = _set(
    "work", "works", "task", "start", "begin", "important", "auspicious", "time", "kaj", "suru", "shuru", "gurutwopurno",
    "somoy", "shomoy", "din", "day", "during", "when",
    "কাজ", "শুরু", "গুরুত্বপূর্ণ", "সময়", "দিন", "দিনে", "काम", "कार्य", "शुरू", "किस", "करें", "करूं", "करना", "चाहिए", "में", "से", "अच्छा", "महत्वपूर्ण", "समय", "दिन",
)  # fmt: skip
_BN_OF = {"Jupiter": "বৃহস্পতির", "Venus": "শুক্রের", "Mercury": "বুধের", "Moon": "চন্দ্রের"}
#: Best for beginning something, first.
_HORA_RANK = ("Jupiter", "Venus", "Mercury", "Moon")


def asks_hora(question: str) -> bool:
    words = set(personal._words(question))
    return bool(words & _HORA) and not words - (_HORA | _TODAY | _WORK | _ABOUT | _RUNNING | personal._SELF | personal._FILLER)


def _minutes(clock: str) -> int:
    t = datetime.strptime(clock.strip(), "%I:%M %p")
    return t.hour * 60 + t.minute


def hora_answer(question: str, birth: dict[str, Any] | None, lang: str, now: datetime | None = None) -> dict[str, Any] | None:
    """The good horas still left today, from the Panchang page's own table."""
    if lang not in personal.LANGS or not asks_hora(question):
        return None
    from app.schemas.astrology import DailyHoroscopeRequest
    from app.services.ai.feature_tools import _place_coords
    from app.services.astrology.daily_horoscope import calculate_daily_horoscope

    try:
        now = now or datetime.now(timezone(timedelta(hours=5, minutes=30)))
        place, lat, lon, tz = _place_coords(None, birth, now.date())
        here = now.astimezone(timezone(timedelta(hours=tz)))
        day = calculate_daily_horoscope(
            DailyHoroscopeRequest(date=here.date().isoformat(), language=lang, latitude=lat, longitude=lon, timezone=tz)
        ).panchang
        rahu = [_minutes(t) for t in re.findall(r"\d{1,2}:\d{2} [AP]M", day.rahu_kaal)[:2]]
        minute, last, left = here.hour * 60 + here.minute, -1, []
        for h in day.horas:
            start, end = _minutes(h.start_time), _minutes(h.end_time)
            start += 1440 if start < last else 0  # after midnight
            end += 1440 if end < start else 0
            last = start
            clash = len(rahu) == 2 and start < rahu[1] and end > rahu[0]
            if h.planet in _HORA_RANK and end > minute and not clash:
                left.append((h, start <= minute))
        if not left:
            return None
        # Daytime first: few people begin anything at two in the morning.
        rows = [x for x in left if x[0].is_day][:4] or left[:3]
        best = min((h for h, _ in rows), key=lambda h: _HORA_RANK.index(h.planet))
    except Exception as exc:  # noqa: BLE001 - the model can still answer
        logger.warning("Hora answer failed, leaving it to the model: {}", exc)
        return None

    def span(h: Any) -> str:
        return f"{h.start_time} – {h.end_time}"

    name = planet_name(best.planet, lang)
    lines = [
        _tri(
            lang,
            f"The best hora left today is **{name}'s, {span(best)}**.",
            f"আজ শুভ কাজ শুরুর সবচেয়ে ভালো সময় **{_BN_OF[best.planet]} হোরা, {span(best)}**।",
            f"आज शुभ कार्य शुरू करने का सबसे अच्छा समय **{name} की होरा, {span(best)}** है।",
        ),
        "\n".join(
            f"- **{planet_name(h.planet, lang)}** ({span(h)})"
            + (_tri(lang, ", running now", ", এখন চলছে", ", अभी चल रही है") if running else "")
            + f": {say(h, 'best_activities', lang)}"
            for h, running in rows
        ),
        _tri(
            lang, f"Do not begin anything new in Rahu Kaal ({day.rahu_kaal}).", f"রাহুকালে ({day.rahu_kaal}) নতুন কিছু শুরু করবেন না।",
            f"राहुकाल ({day.rahu_kaal}) में कुछ नया शुरू न करें।",
        ),
        _tri(lang, f"Times are for {place}.", f"সময়গুলি {place} অনুযায়ী।", f"समय {place} के अनुसार हैं।"),
    ]  # fmt: skip
    return {
        "reply": "\n\n".join(lines),
        "tools_called": ["calculate_panchang_muhurat_tool"],
        "citations": [{"source": _tri(lang, "Daily Panchang", "দৈনিক পঞ্চাং", "दैनिक पंचांग"), "category": "panchang", "snippet": ""}],
        "suggested_followups": {
            "en": ["How will today go for me?", "Which dasha am I running now?", "When is the next Ekadashi?"],
            "bn": ["আজকের দিনটা আমার কেমন যাবে?", "আমার এখন কোন দশা চলছে?", "পরের একাদশী কবে?"],
            "hi": ["आज का दिन मेरे लिए कैसा रहेगा?", "मेरी अभी कौन सी दशा चल रही है?", "अगली एकादशी कब है?"],
        }[lang],
        "answered": True,
    }


def classify(question: str, birth: dict[str, Any] | None = None) -> str | None:
    """``gems``, ``dosha:<which>``, ``dasha``, ``signs``, ``yogas`` or ``None``."""
    words = set(personal._words(question))
    if not words or len(words) > 14 or words & personal._OTHER or words & _JUDGE:
        return None
    subjects = _GEM | _MANGLIK | _KAALSARP | _PITRA | _CHANDAL | _DOSHA | _DASHA | _SIGN | _YOGA
    own = set(personal._words(personal.saved_name(birth)))
    if not words & subjects or words - (subjects | _RUNNING | _ABOUT | personal._SELF | personal._FILLER | own):
        return None
    if words & _GEM:
        return None if words & (_DOSHA | _DASHA | _YOGA | _MANGLIK | _SIGN) else "gems"
    # "Kaal sarp yog" and "guru chandal yog" are doshas whatever they are called.
    named = [
        key
        for key, group in (("manglik", _MANGLIK), ("kaalsarp", _KAALSARP), ("pitra", _PITRA), ("chandal", _CHANDAL))
        if words & group
    ]
    if named:
        if words & _DASHA or len(named) > 1 or not (words & (_DOSHA | _YOGA) or named == ["manglik"]):
            return None
        return f"dosha:{named[0]}"
    if words & _DOSHA:
        return "dosha:all" if not words & (_DASHA | _SIGN | _YOGA) else None
    if words & _DASHA:
        return "dasha" if not words & (_SIGN | _YOGA) else None
    if words & _YOGA:
        return "yogas" if not words & _SIGN else None
    return "signs" if words & (personal._SELF | own) else None


_tri = personal._tri


def _gems(resp: Any, lang: str) -> str:
    rem = resp.remedies
    roles = (
        (rem.life_stone, _tri(lang, "Life stone (Lagna lord)", "প্রাণ রত্ন (লগ্নপতি)", "जीवन रत्न (लग्नेश)")),
        (rem.lucky_stone, _tri(lang, "Lucky stone (9th lord)", "ভাগ্য রত্ন (নবমপতি)", "भाग्य रत्न (नवमेश)")),
        (rem.career_stone, _tri(lang, "Career stone (10th lord)", "কর্ম রত্ন (দশমপতি)", "कर्म रत्न (दशमेश)")),
    )
    wear, avoid, seen = [], [], set()
    for stone, role in roles:
        if stone.ruling_planet in seen:
            continue
        seen.add(stone.ruling_planet)
        if stone.avoid:
            avoid.append(say(stone, "benefit", lang))
        else:
            wear.append((stone, role))
    lagna = sign_name(resp.d1_asc_sign, lang)
    first = wear[0][0]
    name, ruler = say(first, "stone_name", lang), planet_name(first.ruling_planet, lang)
    lines = [
        _tri(
            lang,
            f"The gem that suits you best is **{name}** ({ruler}), because your Lagna is {lagna} and {ruler} rules it."
            if first is rem.life_stone
            else f"The gem that suits you best is **{name}** ({ruler}).",
            f"আপনার জন্য সবচেয়ে উপযুক্ত রত্ন **{name}** ({ruler}), কারণ আপনার লগ্ন {lagna} এবং তার অধিপতি {ruler}।"
            if first is rem.life_stone
            else f"আপনার জন্য সবচেয়ে উপযুক্ত রত্ন **{name}** ({ruler})।",
            f"आपके लिए सबसे उपयुक्त रत्न **{name}** ({ruler}) है, क्योंकि आपका लग्न {lagna} है और उसका स्वामी {ruler} है।"
            if first is rem.life_stone
            else f"आपके लिए सबसे उपयुक्त रत्न **{name}** ({ruler}) है।",
        )
    ]
    lines.append(
        "\n".join(
            f"- **{role}:** {say(s, 'stone_name', lang)} ({planet_name(s.ruling_planet, lang)}): "
            f"{say(s, 'finger', lang)}, {say(s, 'metal', lang)}, {say(s, 'wearing_day', lang)}"
            for s, role in wear
        )
    )
    lines += [_tri(lang, "**Avoid:** ", "**এড়িয়ে চলুন:** ", "**इससे बचें:** ") + a for a in avoid if a]
    lines.append(
        _tri(
            lang,
            "Start with one gem, not all of them. Have the stone itself checked by an astrologer before you buy it.",
            "সব একসাথে নয়, একটি রত্ন দিয়ে শুরু করুন। কেনার আগে পাথরটি একজন জ্যোতিষীকে দেখিয়ে নিন।",
            "सब एक साथ नहीं, एक रत्न से शुरू करें। खरीदने से पहले पत्थर किसी ज्योतिषी को दिखा लें।",
        )
    )
    return "\n\n".join(lines)


_ENGINE_DOSHA = {
    "manglik": "Manglik Dosha", "kaalsarp": "Kaal Sarp Dosha", "pitra": "Pitra Dosha", "chandal": "Guru Chandal Dosha",
}  # fmt: skip


def _bullets(text: str) -> str:
    return "\n".join(f"- {t.strip(' ।.')}" for t in text.split(";") if t.strip(" ।."))


def _dosha(resp: Any, which: str, lang: str) -> str:
    items = [d for d in resp.doshas_analysis if d.key != "badhak"]
    stop = "." if lang == "en" else "।"

    def detail(d: Any) -> list[str]:
        out = []
        reason = say(d, "specific_type", lang)
        if reason:
            out.append(_tri(lang, "**Why:** ", "**কারণ:** ", "**कारण:** ") + reason.rstrip(".।") + stop)
        relief = say(d, "cancellation_reason", lang)
        if relief:
            out.append(_tri(lang, "**What eases it:** ", "**যা একে কমায়:** ", "**इसे क्या कम करता है:** ") + relief)
        remedy = say(d, "remedy", lang)
        if remedy:
            out.append(_tri(lang, "**Remedy:** ", "**প্রতিকার:** ", "**उपाय:** ") + remedy)
        return out

    def level(d: Any) -> str:
        text = say(d, "severity", lang)
        return f" ({text})" if text else ""

    if which != "all":
        d = next(x for x in items if x.dosha_name == _ENGINE_DOSHA[which])
        name = say(d, "dosha_name", lang)
        if d.is_present:
            head = _tri(
                lang,
                f"Yes, your chart has **{name}**{level(d)}.",
                f"হ্যাঁ, আপনার কুণ্ডলীতে **{name}** আছে{level(d)}।",
                f"हाँ, आपकी कुंडली में **{name}** है{level(d)}।",
            )
        else:
            head = _tri(
                lang, f"No, your chart does not have **{name}**.", f"না, আপনার কুণ্ডলীতে **{name}** নেই।",
                f"नहीं, आपकी कुंडली में **{name}** नहीं है।",
            )  # fmt: skip
        lines = [head]
        if which == "manglik":
            parts = chart_focus.manglik_parts(resp, lang)
            if parts["raise"]:
                lines.append(
                    _tri(lang, "**Where Mars stands:**", "**মঙ্গলের অবস্থান:**", "**मंगल की स्थिति:**")
                    + "\n" + _bullets(parts["raise"])
                )  # fmt: skip
            if parts["cancel"]:
                lines.append(
                    _tri(lang, "**What eases it:** ", "**যা একে কমায়:** ", "**इसे क्या कम करता है:** ") + parts["cancel"]
                )
            if d.is_present and say(d, "remedy", lang):
                lines.append(_tri(lang, "**Remedy:** ", "**প্রতিকার:** ", "**उपाय:** ") + say(d, "remedy", lang))
        elif d.is_present:
            lines += detail(d)
        return "\n\n".join(lines)

    present = [d for d in items if d.is_present]
    absent = ", ".join(say(d, "dosha_name", lang) for d in items if not d.is_present)
    if not present:
        lines = [
            _tri(
                lang, "None of the main doshas is in your chart.", "আপনার কুণ্ডলীতে প্রধান দোষগুলির একটিও নেই।",
                "आपकी कुंडली में मुख्य दोषों में से कोई नहीं है।",
            )
        ]  # fmt: skip
    else:
        names = ", ".join(f"**{say(d, 'dosha_name', lang)}**{level(d)}" for d in present)
        lines = [_tri(lang, f"Your chart has {names}.", f"আপনার কুণ্ডলীতে আছে {names}।", f"आपकी कुंडली में है {names}।")]
        for d in present:
            body = detail(d)
            if len(present) > 1:
                lines.append(f"**{say(d, 'dosha_name', lang)}**")
            lines += body
    if absent:
        lines.append(_tri(lang, f"Not in your chart: {absent}.", f"আপনার কুণ্ডলীতে নেই: {absent}।", f"आपकी कुंडली में नहीं हैं: {absent}।"))
    return "\n\n".join(lines)


def _dasha(resp: Any, lang: str) -> str:
    cd = resp.current_dasha
    md, ad = planet_name(cd.mahadasha_lord, lang), planet_name(cd.antardasha_lord, lang)
    grid = next((d for d in resp.dashas_grid or [] if d.is_current), None)
    lines = [
        _tri(
            lang,
            f"You are in **{md}** Mahadasha and **{ad}** Antardasha.",
            f"আপনার এখন **{md}** মহাদশা ও **{ad}** অন্তর্দশা চলছে।",
            f"आपकी अभी **{md}** महादशा और **{ad}** अंतर्दशा चल रही है।",
        )
    ]
    rows = []
    if grid:
        rows.append(
            _tri(lang, f"- {md} Mahadasha: ", f"- {md} মহাদশা: ", f"- {md} महादशा: ")
            + _tri(lang, f"{grid.start_date} to {grid.end_date}", f"{grid.start_date} থেকে {grid.end_date}", f"{grid.start_date} से {grid.end_date}")
        )
    rows.append(
        _tri(lang, f"- {ad} Antardasha: ", f"- {ad} অন্তর্দশা: ", f"- {ad} अंतर्दशा: ")
        + _tri(lang, f"{cd.start_date} to {cd.end_date}", f"{cd.start_date} থেকে {cd.end_date}", f"{cd.start_date} से {cd.end_date}")
    )
    after = None
    if grid and grid.antardashas:
        ads = list(grid.antardashas)
        i = next((n for n, a in enumerate(ads) if a.is_current), None)
        after = ads[i + 1] if i is not None and i + 1 < len(ads) else None
    if after:
        nxt = planet_name(after.lord, lang)
        rows.append(
            _tri(
                lang, f"- Next, {nxt} Antardasha: from {after.start_date}", f"- এরপর {nxt} অন্তর্দশা: {after.start_date} থেকে",
                f"- इसके बाद {nxt} अंतर्दशा: {after.start_date} से",
            )
        )  # fmt: skip
    lines.append("\n".join(rows))
    return "\n\n".join(lines)


def _signs(resp: Any, lang: str) -> str:
    moon = next(p for p in resp.d1_planets if p.name == "Moon")
    star = chart_focus.birth_star(resp)
    lagna, rashi = sign_name(resp.d1_asc_sign, lang), sign_name(moon.sign_num, lang)
    name = personal.localize_terms(star[0], lang)
    pada = star[1]
    return _tri(
        lang,
        f"- **Lagna (Ascendant):** {lagna}\n- **Rashi (Moon sign):** {rashi}\n- **Birth nakshatra:** {name}" + (f", pada {pada}" if pada else ""),
        f"- **লগ্ন:** {lagna}\n- **রাশি (চন্দ্র):** {rashi}\n- **জন্ম নক্ষত্র:** {name}" + (f", {pada} নম্বর পদ" if pada else ""),
        f"- **लग्न:** {lagna}\n- **राशि (चंद्र):** {rashi}\n- **जन्म नक्षत्र:** {name}" + (f", चरण {pada}" if pada else ""),
    )


def _yogas(resp: Any, only_raj: bool, lang: str) -> str:
    raj, other, seen = [], [], set()
    for y in [*(resp.extended_yogas or []), *(resp.yogas_status or [])]:
        if not y.is_present or y.name in seen or y.name in ("Mangalik", "Kaal Sarp Dosh"):
            continue
        seen.add(y.name)
        row = f"- **{personal.localize_terms(say(y, 'name', lang), lang)}:** {say(y, 'description', lang)}"
        (raj if "Raj" in str(getattr(y, "category", "")) or "Raj" in y.name else other).append(row)
    lines = []
    if raj:
        n = len(raj)
        lines.append(
            _tri(
                lang, f"Your chart has {n} Raja yoga{'s' if n > 1 else ''}:", f"আপনার কুণ্ডলীতে {n}টি রাজযোগ আছে:",
                f"आपकी कुंडली में {n} राजयोग {'हैं' if n > 1 else 'है'}:",
            )
            + "\n" + "\n".join(raj)
        )  # fmt: skip
    elif only_raj:
        lines.append(
            _tri(lang, "No Raja yoga is formed in your chart.", "আপনার কুণ্ডলীতে কোনো রাজযোগ গঠিত হয়নি।", "आपकी कुंडली में कोई राजयोग नहीं बनता।")
        )
    if other:
        lines.append(_tri(lang, "Other yogas:", "অন্য যোগ:", "अन्य योग:") + "\n" + "\n".join(other))
    if not lines:
        lines.append(
            _tri(lang, "None of the main yogas is formed in your chart.", "আপনার কুণ্ডলীতে প্রধান যোগগুলির একটিও গঠিত হয়নি।", "आपकी कुंडली में मुख्य योगों में से कोई नहीं बनता।")
        )
    if raj:
        lines.append(
            _tri(
                lang,
                "A yoga shows its effect mostly in the dasha of the planets that form it.",
                "যে গ্রহগুলি যোগ তৈরি করে, মূলত তাদের দশাতেই তার ফল দেখা যায়।",
                "योग का फल मुख्यतः उसे बनाने वाले ग्रहों की दशा में दिखता है।",
            )
        )
    return "\n\n".join(lines)


_FOLLOW = {
    "gems": {
        "en": ["Which dasha am I running now?", "Which raja yogas are in my chart?", "How will my career be?"],
        "bn": ["আমার এখন কোন দশা চলছে?", "আমার কুণ্ডলীতে কোন কোন রাজযোগ আছে?", "আমার কর্মজীবন কেমন হবে?"],
        "hi": ["मेरी अभी कौन सी दशा चल रही है?", "मेरी कुंडली में कौन से राजयोग हैं?", "मेरा करियर कैसा रहेगा?"],
    },
    "dosha": {
        "en": ["When will I get married?", "Which gemstone suits me?", "Which dasha am I running now?"],
        "bn": ["আমার বিয়ে কবে হবে?", "আমার জন্য কোন রত্ন শুভ?", "আমার এখন কোন দশা চলছে?"],
        "hi": ["मेरी शादी कब होगी?", "मेरे लिए कौन सा रत्न शुभ है?", "मेरी अभी कौन सी दशा चल रही है?"],
    },
    "other": {
        "en": ["How will this dasha be for me?", "Which gemstone suits me?", "How will my career be?"],
        "bn": ["এই দশা আমার কেমন যাবে?", "আমার জন্য কোন রত্ন শুভ?", "আমার কর্মজীবন কেমন হবে?"],
        "hi": ["यह दशा मेरे लिए कैसी रहेगी?", "मेरे लिए कौन सा रत्न शुभ है?", "मेरा करियर कैसा रहेगा?"],
    },
}


def same_chart(summary: str | None, resp: Any) -> bool:
    """Whether an attached chart digest is the chart of these birth details.

    The digest is trusted only when it is somebody else's: ours is complete,
    in the reader's language, and carries the verdicts and the running dasha.
    """
    placed = dict(re.findall(r"\b([A-Z][a-z]+) H(\d{1,2}) S\d", (summary or "").split("D9 Navamsa")[0]))
    ours = {p.name: str(p.house_num) for p in resp.d1_planets}
    placed = {k: v for k, v in placed.items() if k in ours}
    return len(placed) >= 7 and all(ours[k] == v for k, v in placed.items())


def answer(question: str, birth: dict[str, Any] | None, lang: str, chart: Any, summary: str | None = None) -> dict[str, Any] | None:
    """A finished reply, or ``None``. `chart` computes the Kundli for `birth` in `lang`."""
    if lang not in personal.LANGS or not birth or birth.get("hour") in (None, ""):
        return None
    kind = classify(question, birth)
    if kind is None:
        return None
    try:
        resp = chart()
        if summary and not same_chart(summary, resp):
            return None
        if kind == "gems":
            reply = _gems(resp, lang)
        elif kind.startswith("dosha:"):
            reply = _dosha(resp, kind.split(":")[1], lang)
        elif kind == "dasha":
            reply = _dasha(resp, lang)
        elif kind == "signs":
            reply = _signs(resp, lang)
        else:
            reply = _yogas(resp, bool(set(personal._words(question)) & _RAJ), lang)
    except Exception as exc:  # noqa: BLE001 - the model can still answer
        logger.warning("Chart answer failed, leaving it to the model: {}", exc)
        return None
    follow = _FOLLOW.get(kind.split(":")[0], _FOLLOW["other"])[lang]
    return {
        "reply": reply,
        "tools_called": ["calculate_kundli_tool"],
        "citations": [
            {
                "source": _tri(lang, "Vedic Birth Chart", "বৈদিক জন্মকুণ্ডলী বিচার", "वैदिक जन्मकुंडली विचार"),
                "category": "kundli",
                "snippet": "",
            }
        ],
        "suggested_followups": list(follow),
        "answered": True,
    }
