"""The part of a birth chart one question needs, already judged by the engine.

The model used to receive the whole chart as raw figures, about eight thousand
characters, and work the answer out itself. It got the houses wrong ("Saturn
and Rahu are in your 10th" when both are elsewhere) and made up its reasons
("Mars in the 12th is never Manglik"), while the engine had already written the
right answer for the Kundli page and nobody sent it along.

So the engine's own verdicts come first here: the report and timing for the
topic asked about, every dosha with whether it is present and why, and each
house with its lord and occupants spelled out. The model words them. It is also
less than half the size, and the size is what the free tier's minute is made of.
"""

from __future__ import annotations

import re
from typing import Any

from app.services.ai import retrieval

#: Topic -> words that ask for it (matched at the start of a word for Indic).
_TOPIC_WORDS: dict[str, tuple[str, ...]] = {
    "marriage": (
        "marriage", "marry", "married", "love", "spouse", "husband", "wife", "partner", "relationship", "wedding",
        "divorce", "biye", "biya", "bibaho", "prem", "bor", "bou", "stri", "swami", "shaadi", "shadi", "vivah", "pyar",
        "বিয়ে", "বিবাহ", "প্রেম", "স্বামী", "স্ত্রী", "দাম্পত্য", "সম্পর্ক", "পাত্র", "ভালোবাসা",
        "शादी", "विवाह", "प्रेम", "पति", "पत्नी", "रिश्ता", "प्यार",
    ),
    "career": (
        "career", "job", "work", "profession", "promotion", "business", "service", "office", "chakri", "chakri",
        "kaj", "byabsa", "naukri", "vyapar", "startup", "interview", "transfer", "boss", "agency", "marketing",
        "চাকরি", "ক্যারিয়ার", "কর্ম", "কাজ", "ব্যবসা", "পেশা", "পদোন্নতি", "কর্মজীবন",
        "नौकरी", "करियर", "काम", "व्यापार", "व्यवसाय", "पेशा", "पदोन्नति",
    ),
    "wealth": (
        "money", "wealth", "income", "finance", "financial", "debt", "loan", "rich", "savings", "investment", "gain",
        "taka", "dhon", "dhar", "arthik", "paisa", "paise", "karz", "dhan",
        "টাকা", "ধন", "অর্থ", "আয়", "ঋণ", "সম্পদ", "লাভ", "সঞ্চয়", "আর্থিক",
        "पैसा", "पैसे", "धन", "कर्ज", "आय", "आर्थिक", "लाभ",
    ),
    "health": (
        "health", "disease", "illness", "ill", "sick", "body", "shorir", "shastho", "swasthya", "rog", "sehat",
        "স্বাস্থ্য", "শরীর", "রোগ", "অসুখ", "अस्वस्थ", "स्वास्थ्य", "रोग", "सेहत", "बीमारी",
    ),
    "property": (
        "property", "house", "home", "land", "flat", "car", "vehicle", "bari", "jomi", "gari", "ghar", "makan",
        "বাড়ি", "জমি", "সম্পত্তি", "গাড়ি", "ফ্ল্যাট", "मकान", "घर", "जमीन", "संपत्ति", "गाड़ी",
    ),
    "study_child_foreign": (
        "education", "study", "studies", "exam", "college", "degree", "child", "children", "baby", "son", "daughter",
        "foreign", "abroad", "visa", "travel", "pr", "porashona", "porikkha", "shikkha", "sontan", "bidesh", "videsh",
        "padhai", "santan",
        "শিক্ষা", "পড়াশোনা", "পরীক্ষা", "সন্তান", "বিদেশ", "ভিসা",
        "शिक्षा", "पढ़ाई", "परीक्षा", "संतान", "विदेश", "वीजा",
    ),
    "dosha": (
        "dosha", "dosh", "doshas", "manglik", "mangalik", "kaalsarp", "kalsarp", "sarp", "pitra", "pitru", "pitri",
        "chandal", "দোষ", "মাঙ্গলিক", "কালসর্প", "পিতৃ", "চণ্ডাল", "दोष", "मांगलिक", "कालसर्प", "पितृ", "चांडाल",
    ),
    "badhak": ("badhak", "badhok", "badhakesh", "বাধক", "बाधक"),
    "yoga": (
        "yoga", "yogas", "yog", "jog", "rajyog", "rajyoga", "rajjog", "raj", "gajakesari", "kemadruma",
        "যোগ", "রাজযোগ", "গজকেশরী", "কেমদ্রুম", "योग", "राजयोग", "गजकेसरी",
    ),
    "remedy": (
        "gem", "gems", "gemstone", "gemstones", "stone", "ratna", "ratno", "pathor", "rudraksha", "remedy", "remedies",
        "upay", "protikar", "mantra", "wear", "ishta", "deity", "god", "puja",
        "রত্ন", "পাথর", "রুদ্রাক্ষ", "প্রতিকার", "উপায়", "মন্ত্র", "ইষ্ট", "পূজা",
        "रत्न", "पत्थर", "रुद्राक्ष", "उपाय", "मंत्र", "इष्ट", "पूजा",
    ),
}  # fmt: skip

_REPORT = {
    "marriage": "love_marriage", "career": "career_authority", "wealth": "wealth_debt",
    "health": "health_medical", "property": "property_vastu", "study_child_foreign": "education_progeny_foreign",
}  # fmt: skip
_TIMING = {
    "marriage": ("marriage",), "career": ("career_vs_business",), "wealth": ("property_wealth",),
    "property": ("property_wealth",), "study_child_foreign": ("foreign",),
}  # fmt: skip
#: Houses whose full reading goes along with a topic.
_HOUSES = {
    "marriage": (7,), "career": (10,), "wealth": (2, 11), "health": (1, 6), "property": (4,),
    "study_child_foreign": (5, 9),
}  # fmt: skip


_NAVAMSA = {retrieval.normalise(w) for w in ("navamsa", "navamsha", "navamsh", "d9", "নবাংশ", "নবমাংশ", "नवांश", "नवमांश")}
_ASHTAKAVARGA = {
    retrieval.normalise(w) for w in ("ashtakavarga", "ashtakvarga", "ashtakaborgo", "sav", "bindu", "অষ্টকবর্গ", "বিন্দু", "अष्टकवर्ग", "बिंदु")
}  # fmt: skip
_DEGREE = {retrieval.normalise(w) for w in ("degree", "degrees", "ongsho", "ডিগ্রি", "ডিগ্রী", "অংশ", "डिग्री", "अंश")}


#: The labels `kundli_service` joins the Manglik verdict, causes and relief with.
_MANGLIK_PARTS = re.compile(
    r"^(.*?)(?:\s*(?:Contributing|কারণসমূহ|प्रमुख कारण):\s*(.*?))?(?:\s*(?:Relief|প্রশমন|परिहार):\s*(.*))?$",
    re.DOTALL,
)


def topics(question: str) -> list[str]:
    terms = retrieval.tokenize(question)
    out = []
    for topic, words in _TOPIC_WORDS.items():
        plain = {retrieval.normalise(w) for w in words}
        native = tuple(w for w in plain if not w.isascii())
        if any(t in plain or (not t.isascii() and t.startswith(native)) for t in terms):
            out.append(topic)
    return out


def say(obj: Any, field: str, lang: str) -> str:
    """`field` in the reader's language; the engine names them three ways."""
    for key in (f"{field}_{lang}", field, f"{field}_en"):
        value = getattr(obj, key, None)
        if value:
            return str(value)
    return ""


def _short(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = max(cut.rfind("।"), cut.rfind(". "), cut.rfind("; "))
    return cut[: stop + 1] if stop > limit // 2 else cut.rsplit(" ", 1)[0] + "…"


def planet_name(name: str | None, lang: str) -> str:
    from app.services.astrology.kundli_service import PLANET_NAMES_LOCALIZED

    return PLANET_NAMES_LOCALIZED.get(name or "", {}).get(lang) or name or ""


def sign_name(num: Any, lang: str) -> str:
    from app.services.astrology.rashi_translations import RASHI_TRANSLATIONS

    entry = RASHI_TRANSLATIONS.get(int(num) - 1) or {}
    return (entry.get(lang) or entry.get("en") or {}).get("name") or str(num)


def birth_star(resp: Any) -> tuple[str, Any]:
    """``(nakshatra in English, pada or None)`` of the Moon."""
    row = next((x for x in resp.planets_table or [] if x.name.lower() == "moon"), None)
    return resp.planetary_info.nakshatra, getattr(row, "pada", None)


def manglik_parts(resp: Any, lang: str) -> dict[str, str]:
    """The Manglik verdict, what raises it and what cancels it, apart.

    Run together, the model told a reader that Mars's aspect "lessens" it.
    """
    row = next((y for y in resp.yogas_status or [] if y.name == "Mangalik"), None)
    head, causes, cancels = _MANGLIK_PARTS.match(say(row, "description", lang) if row else "").groups()
    return {"verdict": head or "", "raise": causes or "", "cancel": cancels or ""}


def build(resp: Any, question: str, lang: str) -> dict[str, Any]:
    """Facts for `question` from a chart computed with ``language=lang``."""
    def planet(name: str | None) -> str:
        return planet_name(name, lang)

    def sign(num: Any) -> str:
        return sign_name(num, lang)

    asked = topics(question)
    out: dict[str, Any] = {}

    # --- the chart itself, spelled out so no house has to be counted
    moon = next((p for p in resp.d1_planets if p.name == "Moon"), None)
    out["lagna"] = sign(resp.d1_asc_sign)
    out["moon_sign"] = sign(moon.sign_num) if moon else resp.planetary_info.rasi
    star, pada = birth_star(resp)
    out["birth_star"] = star + (f", pada {pada}" if pada else "")
    out["planets"] = {
        planet(p.name): f"house {p.house_num}, {sign(p.sign_num)}"
        + (", retrograde" if p.is_retrograde and p.name not in ("Rahu", "Ketu") else "")
        for p in resp.d1_planets
        if p.name != "Asc"
    }
    strength = []
    for d in resp.planetary_dignities or []:
        if d.dignity in {"Exalted", "Debilitated", "Own Sign", "Moolatrikona"} or d.is_combust:
            bits = [say(d, "dignity", lang)] if d.dignity not in {"Friendly Sign", "Neutral Sign", "Enemy Sign"} else []
            if d.is_combust:
                bits.append("combust")
            if d.neechabhanga:
                bits.append("debility cancelled")
            strength.append(f"{planet(d.planet)}: {', '.join(bits)}")
    if strength:
        out["strength"] = strength
    out["houses"] = {
        str(h.house_number): f"{say(h, 'sign', lang)}, lord {planet(h.sign_lord)} in house {h.lord_placement_house}"
        for h in resp.house_predictions or []
    }
    cd = resp.current_dasha
    if cd:
        out["running_dasha"] = (
            f"{planet(cd.mahadasha_lord)} mahadasha, {planet(cd.antardasha_lord)} antardasha, "
            f"this antardasha {cd.start_date} to {cd.end_date}"
        )

    # --- the engine's verdict on what was asked
    reports = {t.topic_key: t for t in resp.topic_reports or []}
    timings = {u.question_key: u for u in resp.unified_event_timing or []}
    life = [t for t in asked if t in _REPORT]
    for topic in life[:2]:
        verdict: dict[str, Any] = {}
        rep = reports.get(_REPORT[topic])
        if rep:
            verdict |= {
                "strength": f"{rep.strength_score}/100, {rep.strength_label}",
                "good": [_short(x, 200) for x in rep.highlights[:4]],
                "care": [_short(x, 200) for x in rep.watchouts[:3]],
                "remedy": _short(rep.remedy_note, 220),
            }
        for key in _TIMING.get(topic, ()):
            u = timings.get(key)
            if u:
                verdict["timing_question"] = u.question_title
                verdict["timing_answer"] = f"{u.answer_badge}; {u.recommendation_tag}"
                verdict["best_time"] = u.timing_verdict
                verdict["windows"] = [f"{w.start_date} to {w.end_date}" for w in (u.timing_windows or [])[:3]]
        field = "relationship_family_effect" if topic == "marriage" else "career_wealth_effect"
        verdict["house_reading"] = {
            str(h.house_number): _short(say(h, field, lang), 260)
            for h in resp.house_predictions or []
            if h.house_number in _HOUSES[topic]
        }
        out[f"verdict_{topic}"] = verdict

    if not asked:
        out["life_areas"] = {t.title: f"{t.strength_score}/100, {t.strength_label}" for t in reports.values()}

    if "dosha" in asked or "marriage" in asked or not asked:
        rows = {}
        for d in resp.doshas_analysis or []:
            if d.key == "badhak":
                continue
            manglik = d.dosha_name == "Manglik Dosha"
            if "dosha" not in asked and not manglik and not d.is_present:
                continue
            row = {"present": bool(d.is_present), "why": _short(say(d, "specific_type", lang), 160)}
            if manglik and "dosha" in asked:
                parts = manglik_parts(resp, lang)
                row["why"] = _short(parts["verdict"], 300) or row["why"]
                if parts["raise"]:
                    row["these_raise_it"] = _short(parts["raise"], 320)
                if parts["cancel"]:
                    row["these_cancel_it"] = _short(parts["cancel"], 320)
            if d.is_present:
                row["level"] = say(d, "severity", lang)
                cancel = say(d, "cancellation_reason", lang)
                if cancel:
                    row["cancelled_by"] = _short(cancel, 240)
                if "dosha" in asked:
                    row["remedy"] = _short(say(d, "remedy", lang), 260)
            rows[say(d, "dosha_name", lang)] = row
        out["doshas"] = rows

    if "yoga" in asked or not asked:
        found: dict[str, str] = {}
        seen: set[str] = set()
        # Both lists name some of the same yogas; the first has them in every language.
        for y in [*(resp.extended_yogas or []), *(resp.yogas_status or [])]:
            if not y.is_present or y.name in seen or y.name in ("Mangalik", "Kaal Sarp Dosh"):
                continue
            seen.add(y.name)
            text = say(y, "description", lang) if "yoga" in asked else ""
            effect = say(y, "effects", lang) if "yoga" in asked else ""
            found.setdefault(say(y, "name", lang), _short(f"{text} {effect}".strip(), 300))
        # Everything present is listed, so "which" and "do I have" have a full answer.
        out["yogas_present"] = found if "yoga" in asked else list(found)

    rem = resp.remedies
    if rem and "remedy" in asked:
        def stone(s: Any) -> str:
            if s.avoid:
                return "never wear: " + _short(say(s, "benefit", lang), 200)
            return f"{say(s, 'stone_name', lang)} ({planet(s.ruling_planet)}; {say(s, 'finger', lang)}, {say(s, 'metal', lang)}, {say(s, 'wearing_day', lang)})"

        out["remedies"] = {
            "life_stone": stone(rem.life_stone),
            "lucky_stone": stone(rem.lucky_stone),
            "career_stone": stone(rem.career_stone),
            "rudraksha": _short(say(rem, "rudraksha_recommendation", lang), 220),
            "ishta_devata": say(rem, "ishta_devata", lang),
        }

    # --- parts only a question that names them needs
    terms = set(retrieval.tokenize(question))
    if "marriage" in asked or terms & _NAVAMSA:
        out["navamsa_d9"] = {planet(p.name): sign(p.d9_sign_num) for p in resp.d1_planets if p.d9_sign_num and p.name != "Asc"}
        out["navamsa_d9"]["lagna"] = sign(resp.d9_asc_sign)
    if terms & _ASHTAKAVARGA and resp.ashtakavarga and resp.ashtakavarga.sav:
        out["ashtakavarga_points_by_house"] = {str(i): v for i, v in enumerate(resp.ashtakavarga.sav, 1)}
    if terms & _DEGREE:
        out["degrees_in_sign"] = {planet(p.name) if p.name != "Asc" else "lagna": p.degree for p in resp.d1_planets}

    # The client's sutras that speak of this subject; dropped first if space is short.
    if life:
        rows = (resp.siddh_sutras.model_dump() if hasattr(resp.siddh_sutras, "model_dump") else resp.siddh_sutras or {}).get("sutras")
        texts = [f"{r.get('title', '')}: {r.get('description', '')}" for r in rows or [] if isinstance(r, dict)]
        fitting = [_short(t, 240) for t in texts if set(topics(t)) & set(life)][:3]
        if fitting:
            out["siddh_sutras"] = fitting

    badhak = next((d for d in resp.doshas_analysis or [] if d.key == "badhak"), None)
    if badhak:
        fact = f"{planet(badhak.planet)} (never advise its gemstone)"
        if "badhak" in asked:
            out["badhak"] = {
                "planet": fact,
                "note": "every chart has one; it is not a dosha",
                "position": say(badhak, "specific_type", lang),
                "status": say(badhak, "status_label", lang),
                "remedy": _short(say(badhak, "remedy", lang), 320),
            }
        else:
            out["badhak_planet"] = fact
    return out


def tag_text(resp: Any) -> str:
    """English one-liner the passage search reads its chart tags from."""
    from app.services.astrology.rashi_translations import RASHI_TRANSLATIONS

    cd = resp.current_dasha
    name = (RASHI_TRANSLATIONS.get(int(resp.d1_asc_sign) - 1) or {}).get("en", {}).get("name", "")
    text = f"Lagna: {name}\nMoon Rashi: {resp.planetary_info.rasi} | Nakshatra: {resp.planetary_info.nakshatra}\n"
    if cd:
        text += f"Mahadasha: {cd.mahadasha_lord} Antardasha: {cd.antardasha_lord}\n"
    present = [d.dosha_name for d in resp.doshas_analysis or [] if d.is_present and d.key != "badhak"]
    return text + "\n".join(present)
