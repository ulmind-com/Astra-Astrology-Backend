"""Chrono-Astrological Tarot Engine (CATE).

Implements world-class 78-card Tarot reading engine with:
- Canonical Major and Minor Arcana symbolism
- Astrological (Zodiac/Planetary) and Vedic Graha resonance
- Elemental Dignities & Harmonic balance calculation
- Multi-pillar interpretations (General, Love, Career, Finance, Spiritual)
- Trilingual synthesis: English, Bengali (বাংলা), Hindi (हिन्दी)
- High-precision Chrono-Elemental Timing Window predictions
- Interactive tactile draws or planetary dasha-weighted draws
- Comprehensive karmic synthesis and Vedic remedial guidance
"""

from __future__ import annotations

import copy
import hashlib
import random
import uuid
from datetime import datetime, timezone
from typing import Any

from app.schemas.tarot import (
    DailyTarotRequest,
    DrawnCardDetail,
    OrientationType,
    QuestionCategory,
    SpreadConfig,
    TarotCardSchema,
    TarotDrawRequest,
    TarotDrawResponse,
)
from app.services.tarot.cards_data import ALL_TAROT_CARDS, TAROT_DECK_BY_ID
from app.services.tarot.i18n_data import localize_card_for_response, localize_keywords
from app.services.tarot.pdf_canon import (
    COURT_PERSONA_I18N,
    ELEMENT_RELATIONSHIPS_I18N,
    MAJOR_ARCHETYPE_TAGS,
    NUMBER_PLANET_DAY_P8,
    _extract_root_number,
    compute_spread_verdict_and_timing,
    detect_spread_patterns,
    get_card_archetype_tag,
    get_card_special_signal,
    get_space_element_label,
    normalize_dasha_lord,
    normalize_moon_sign,
    resolve_card_yes_no,
)
from app.services.tarot.spreads_data import ALL_SPREADS, SPREADS_BY_ID
from app.services.tarot.tarot_reference_data import TAROT_REFERENCE_BY_ID

GRAHA_MANTRAS_I18N: dict[str, dict[str, str]] = {
    "Surya": {
        "en": "ॐ सूर्याय नमः (Om Suryaya Namaha) — Chanted for vitality, sovereign clarity, and dispelling inner doubts.",
        "bn": "ॐ सूर्याय नमः (ওঁ সূর্যায় নমঃ) — আত্মবিশ্বাস, সুস্বাস্থ্য ও সার্বভৌম সংকল্প জাগ্রত করার জন্য প্রাতঃকালে জপ করুন।",
        "hi": "ॐ सूर्याय नमः (ॐ सूर्याय नमः) — आत्मबल, यश, स्वास्थ्य और अटूट संकल्प के लिए प्रातःकाल जपें।",
    },
    "Chandra": {
        "en": "ॐ सोमाय नमः (Om Somaya Namaha) — Chanted for emotional equilibrium and intuitive receptivity.",
        "bn": "ॐ सोमाय नमः (ওঁ সোমায় নমঃ) — মানসিক প্রশান্তি, অন্তর্জ্ঞান ও সম্পর্কের পবিত্র সম্প্রীতির জন্য জপ করুন।",
        "hi": "ॐ सोमाय नमः (ॐ सोमाय नमः) — मानसिक शांति, सहज बोध और भावनात्मक संतुलन हेतु जपें।",
    },
    "Mangal": {
        "en": "ॐ अङ्गारकाय नमः (Om Angarakaya Namaha) — Chanted for righteous courage, vitality, and overcoming obstacles.",
        "bn": "ॐ अङ्गारकाय नमः (ওঁ অঙ্গারকায় নমঃ) — নির্ভীক পরাক্রম, বাধা দূরীকরণ ও কর্মে অদম্য সাফল্যের জন্য জপ করুন।",
        "hi": "ॐ अङ्गारकाय नमः (ॐ अंगारकाय नमः) — अदम्य साहस, ऊर्जा और संकट निवारण हेतु जपें।",
    },
    "Budha": {
        "en": "ॐ बुधाय नमः (Om Budhaya Namaha) — Chanted for intellect, discerning communication, and business acumen.",
        "bn": "ॐ बुधाय नमः (ওঁ বুধায় নমঃ) — প্রখর মেধা, সঠিক যোগাযোগ ও ব্যবসায়িক প্রজ্ঞার জন্য জপ করুন।",
        "hi": "ॐ बुधाय नमः (ॐ बुधाय नमः) — तीव्र बुद्धि, व्यापारिक विवेक और वाणी सिद्धि हेतु जपें।",
    },
    "Guru": {
        "en": "ॐ गुरवे नमः (Om Guruve Namaha) — Chanted for divine wisdom, spiritual expansion, and cosmic grace.",
        "bn": "ॐ गुरवे नमঃ (ওঁ গুরবে নমঃ) — পরম প্রজ্ঞা, সৌভাগ্য, আধ্যাত্মিক উত্তরণ ও ঐশ্বরিক কৃপার জন্য জপ করুন।",
        "hi": "ॐ गुरवे नमः (ॐ गुरवे नमः) — परम ज्ञान, गुरु कृपा और आध्यात्मिक समृद्धि हेतु जपें।",
    },
    "Shukra": {
        "en": "ॐ शुक्राय नमः (Om Shukraya Namaha) — Chanted for harmony, creative magnetism, and deep love.",
        "bn": "ॐ शुक्राय नमঃ (ওঁ শুক্রায় নমঃ) — প্রেম, দাম্পত্য সুখ, শিল্পকলা ও ধনৈশ্বর্য আকর্ষণের জন্য জপ করুন।",
        "hi": "ॐ शुक्राय नमः (ॐ शुक्राय नमः) — प्रेम, दांपत्य सुख, कला और आकर्षण ऊर्जा हेतु जपें।",
    },
    "Shani": {
        "en": "ॐ शं शनैश्चराय नमः (Om Sham Shanaishcharaya Namaha) — Chanted for patience, discipline, and karmic liberation.",
        "bn": "ॐ शं शनैश्चराय नमঃ (ওঁ শং শনৈশ্চরায় নমঃ) — ধৈর্য, সুবিচার, নিষ্ঠা ও অশুভ কর্মবন্ধন মুক্তির জন্য জপ করুন।",
        "hi": "ॐ शं शनैश्चराय नमः (ॐ शं शनैश्चराय नमः) — धैर्य, कर्म निष्ठा और शनि शांति हेतु जपें।",
    },
    "Rahu": {
        "en": "ॐ राहवे नमः (Om Rahave Namaha) — Chanted for dissolving illusions and mastering unconventional paths.",
        "bn": "ॐ राहवे नमঃ (ওঁ রাহবে নমঃ) — মোহ-মায়া দূরীকরণ, অন্তরের ধোঁয়াশা কাটানো ও উদ্ভাবনী শক্তির জন্য জপ করুন।",
        "hi": "ॐ राहवे नमः (ॐ राहवे नमः) — भ्रम निवारण और अप्रत्याशित सफलता हेतु जपें।",
    },
    "Ketu": {
        "en": "ॐ केतवे नमः (Om Ketave Namaha) — Chanted for spiritual detachment, deep enlightenment, and moksha.",
        "bn": "ॐ केतवे नमঃ (ওঁ কেতবে নমঃ) — মোহমুক্তি, গভীর আত্মদর্শন ও আধ্যাত্মিক মোক্ষলাভের জন্য জপ করুন।",
        "hi": "ॐ केतवे नमः (ॐ केतवे नमः) — वैराग्य, आत्मबोध और आध्यात्मिक मुक्ति हेतु जपें।",
    },
}

SPREAD_POSITIONS_I18N: dict[str, dict[str, list[dict[str, str]]]] = {
    "daily_guidance": {
        "bn": [{"title": "দৈনিক মহাজাগতিক পরিবেশ", "role": "মুখ্য শক্তি"}],
        "hi": [{"title": "दैनिक ब्रह्मांडीय ऊर्जा", "role": "प्रमुख ऊर्जा"}],
        "en": [{"title": "Daily Cosmic Atmosphere", "role": "Core Energy"}],
    },
    "past_present_future": {
        "bn": [
            {"title": "ভিত্তিপ্রস্তর (অতীত)", "role": "পরিস্থিতির অতীত উৎস ও কারণ"},
            {"title": "বর্তমান অবস্থান (বর্তমান)", "role": "বর্তমান সক্রিয় মহাজাগতিক শক্তি"},
            {"title": "সম্ভাব্য দিগন্ত (ভবিষ্যৎ)", "role": "ভবিষ্যতের অবশ্যম্ভাবী গতিপ্রবাহ"},
        ],
        "hi": [
            {"title": "मूल आधार (भूत)", "role": "अतीत का मूल कारण"},
            {"title": "वर्तमान चक्र (वर्तमान)", "role": "वर्तमान सक्रिय ऊर्जा"},
            {"title": "भावी क्षितिज (भविष्य)", "role": "भविष्य की संभावित दिशा"},
        ],
        "en": [
            {"title": "The Foundation (Past)", "role": "Root genesis & cause"},
            {"title": "The Crucible (Present)", "role": "Active energy right now"},
            {"title": "The Horizon (Future)", "role": "Projected outcome & horizon"},
        ],
    },
    "two_choices": {
        "bn": [
            {"title": "মূল অন্তর্নিহিত অবস্থা", "role": "সিদ্ধান্তের পেছনের মূল পরিস্থিতি"},
            {"title": "প্রথম পথ (বিকল্প ক)", "role": "প্রথম সিদ্ধান্তের ফলাফল ও দিক"},
            {"title": "দ্বিতীয় পথ (বিকল্প খ)", "role": "দ্বিতীয় সিদ্ধান্তের ফলাফল ও দিক"},
            {"title": "সারসংক্ষেপ ও সঠিক পরামর্শ", "role": "পরম কল্যাণকর পদক্ষেপ"},
        ],
        "hi": [
            {"title": "मूल स्थिति", "role": "निर्णय का केंद्रीय आधार"},
            {"title": "प्रथम मार्ग (विकल्प क)", "role": "पहले विकल्प का परिणाम"},
            {"title": "द्वितीय मार्ग (विकल्प ख)", "role": "दूसरे विकल्प का परिणाम"},
            {"title": "मार्गदर्शन व निष्कर्ष", "role": "सर्वश्रेष्ठ कल्याणकारी मार्ग"},
        ],
        "en": [
            {"title": "The Core Dilemma", "role": "Underlying situation"},
            {"title": "Path A: First Option", "role": "Energy of option A"},
            {"title": "Path B: Second Option", "role": "Energy of option B"},
            {"title": "The Harmonizing Factor", "role": "Higher spiritual resolution"},
        ],
    },
    "love_soulmate": {
        "bn": [
            {"title": "আপনার আন্তরিক মনোভাব", "role": "আপনার গভীরতম অনুভূতি"},
            {"title": "সঙ্গীর মানসিক অবস্থা", "role": "সঙ্গীর ভাবনা ও দৃষ্টিভঙ্গি"},
            {"title": "সম্পর্কের অভ্যন্তরীণ টান", "role": "পারস্পরিক বন্ধনের প্রকৃতি"},
            {"title": "লুকানো অন্তরায়", "role": "যেখানে সতর্ক থাকা প্রয়োজন"},
            {"title": "মিলন ও ভবিষ্যৎ ঐক্য", "role": "সম্পর্কের পরম সম্ভাবনা"},
        ],
        "hi": [
            {"title": "आपकी आंतरिक भावनाएं", "role": "हृदय की सच्ची स्थिति"},
            {"title": "साथी का दृष्टिकोण", "role": "साथी की मानसिक स्थिति"},
            {"title": "संबंधों की अंतर्धारा", "role": "आपसी ऊर्जा व जुड़ाव"},
            {"title": "गुप्त चुनौती", "role": "सावधानी का मुख्य बिंदु"},
            {"title": "भविष्य का मिलन", "role": "संबंधों की परम दिशा"},
        ],
        "en": [
            {"title": "Your True Emotional Energy", "role": "Your subconscious feeling"},
            {"title": "Partner's Perception & Energy", "role": "Their thoughts & state"},
            {"title": "The Relationship Crucible", "role": "Dynamics of the bond"},
            {"title": "The Hidden Blockage", "role": "Vulnerability to heal"},
            {"title": "The Higher Destiny", "role": "Potential union & future"},
        ],
    },
    "career_wealth": {
        "bn": [
            {"title": "বর্তমান পেশাগত স্থিতি", "role": "আপনার বর্তমান কর্মক্ষেত্রের শক্তি ও অবস্থান"},
            {"title": "অপ্রকাশিত সুযোগ ও সম্পদ", "role": "লুকানো সম্ভাবনা ও সহায়ক শক্তি"},
            {"title": "কর্মক্ষেত্রের মূল অন্তরায়", "role": "যেখানে সতর্ক থাকা অত্যন্ত জরুরি"},
            {"title": "কৌশলগত কার্যকরী পদক্ষেপ", "role": "সাফল্য নিশ্চিত করার নির্ভুল পদক্ষেপ"},
            {"title": "চূড়ান্ত ফল ও সমৃদ্ধি", "role": "অর্থনৈতিক ও পেশাগত উজ্জ্বল ভবিষ্যৎ"},
        ],
        "hi": [
            {"title": "वर्तमान कार्य स्थिति", "role": "आपकी वर्तमान व्यावसायिक ऊर्जा"},
            {"title": "अप्रत्याशित धन अवसर", "role": "छिपी हुई संभावनाएं व शक्ति"},
            {"title": "कार्यक्षेत्र की मुख्य बाधा", "role": "सावधानी का मुख्य केंद्र"},
            {"title": "सटीक रणनीतिक कदम", "role": "सफलता का अचूक मार्ग"},
            {"title": "अंतिम उपलब्धि व समृद्धि", "role": "आर्थिक व करियर उन्नति"},
        ],
        "en": [
            {"title": "Current Professional Stance", "role": "Current career standing & authority"},
            {"title": "Hidden Asset & Opportunity", "role": "Unseen talent or advantage"},
            {"title": "The Career Obstacle", "role": "Obstacle requiring vigilance"},
            {"title": "The Strategic Action", "role": "Bold move to shift momentum"},
            {"title": "Financial & Career Harvest", "role": "Long-term reward & authority"},
        ],
    },
    "celtic_cross": {
        "bn": [
            {"title": "১. বর্তমান সার্বিক অবস্থা", "role": "জীবনের মূল কেন্দ্রবিন্দু"},
            {"title": "২. তাৎক্ষণিক বাধা বা চ্যালেঞ্জ", "role": "সরাসরি মুখোমুখি হওয়া শক্তি"},
            {"title": "৩. দূরবর্তী অতীত উৎস", "role": "সমস্যার প্রাচীন ভিত্তি"},
            {"title": "৪. সাম্প্রতিক অতীতের প্রভাব", "role": "যে শক্তির প্রভাব কমছে"},
            {"title": "৫. সর্বোচ্চ প্রাপ্তি ও উচ্চাকাঙ্ক্ষা", "role": "আপনার চেতনার চূড়া"},
            {"title": "৬. নিকট ভবিষ্যৎ দিগন্ত", "role": "আসন্ন কয়েক সপ্তাহের প্রবাহ"},
            {"title": "৭. নিজস্ব মনোভাব ও শক্তি", "role": "আপনার আত্মবিশ্বাস ও ক্ষমতা"},
            {"title": "৮. পরিবেশ ও পারিপার্শ্বিক প্রভাব", "role": "অন্যদের মতামত ও সহায়তা"},
            {"title": "৯. অন্তরের আশা ও ভীতি", "role": "মনস্তাত্ত্বিক প্রত্যাশা"},
            {"title": "১০. চূড়ান্ত কার্মিক পরিণতি", "role": "মহাজাগতিক চূড়ান্ত ফল"},
        ],
        "hi": [
            {"title": "1. वर्तमान स्थिति", "role": "जीवन का मुख्य केंद्र"},
            {"title": "2. तात्कालिक चुनौती", "role": "सीधा अवरोध"},
            {"title": "3. सुदूर अतीत", "role": "प्राचीन जड़ें"},
            {"title": "4. हाल का अतीत", "role": "समाप्त होती ऊर्जा"},
            {"title": "5. सर्वोच्च लक्ष्य", "role": "उच्चतम संभावना"},
            {"title": "6. निकट भविष्य", "role": "आगामी कुछ सप्ताह"},
            {"title": "7. आपका आत्मबल", "role": "आपकी आंतरिक शक्ति"},
            {"title": "8. परिवेशीय प्रभाव", "role": "बाहरी सहयोग व माहौल"},
            {"title": "9. आशाएं व भय", "role": "मनोवैज्ञानिक अपेक्षाएं"},
            {"title": "10. अंतिम परिणाम", "role": "ब्रह्मांडीय अंतिम फल"},
        ],
        "en": [
            {"title": "1. The Present Stance", "role": "The central core energy"},
            {"title": "2. Immediate Challenge", "role": "Cross & obstacle"},
            {"title": "3. The Distant Past", "role": "Root foundation"},
            {"title": "4. The Recent Past", "role": "Receding influence"},
            {"title": "5. Highest Potential", "role": "Crown of aspiration"},
            {"title": "6. The Immediate Future", "role": "Upcoming horizon"},
            {"title": "7. The Self & Attitude", "role": "Your personal agency"},
            {"title": "8. External Environment", "role": "Surrounding influences"},
            {"title": "9. Hopes and Fears", "role": "Psychological driver"},
            {"title": "10. Karmic Culmination", "role": "Final divine outcome"},
        ],
    },
}

ELEMENT_NAMES_I18N: dict[str, dict[str, str]] = {
    "Fire": {"en": "Fire", "bn": "অগ্নি (তেজ)", "hi": "अग्नि तत्व"},
    "Water": {"en": "Water", "bn": "জল (আপঃ)", "hi": "जल तत्व"},
    "Air": {"en": "Air", "bn": "বায়ু (মরুৎ)", "hi": "वायु तत्व"},
    "Earth": {"en": "Earth", "bn": "পৃথিবী (ক্ষিতি)", "hi": "पृथ्वी तत्व"},
    "Spirit": {"en": "Spirit", "bn": "ব্যোম (আকাশ)", "hi": "आकाश तत्व"},
}

SPREAD_NAMES_I18N: dict[str, dict[str, str]] = {
    "daily_guidance": {"en": "Card of the Day", "bn": "আজকের নির্দেশক কার্ড", "hi": "आज का प्रेरक कार्ड"},
    "past_present_future": {"en": "Past – Present – Future", "bn": "অতীত – বর্তমান – ভবিষ্যৎ", "hi": "भूत – वर्तमान – भविष्य"},
    "two_choices": {"en": "Two Choices Crossroad", "bn": "দ্বিধা ও দুই পথ স্প্রেড", "hi": "दो विकल्प चौराहा"},
    "love_soulmate": {"en": "Love & Soulmate Mirror", "bn": "প্রেম ও জীবনসঙ্গী দর্পণ", "hi": "प्रेम व जीवनसाथी दर्पण"},
    "career_wealth": {"en": "Career & Wealth Pathway", "bn": "কর্মজীবন ও ধনসম্পদ পথ", "hi": "करियर व धन मार्ग"},
    "celtic_cross": {"en": "The Grand Celtic Cross", "bn": "১০-কার্ড সেল্টিক ক্রস স্প্রেড", "hi": "10-कार्ड सेल्टिक क्रॉस स्प्रेड"},
}

ELEMENT_RELATIONSHIPS: dict[str, dict[str, str]] = ELEMENT_RELATIONSHIPS_I18N["en"]


def _clean_timing_window(raw_card: dict[str, Any]) -> str | None:
    win = raw_card.get("timing_window")
    if not win:
        return None
    if "|" in win:
        parts = [p.strip() for p in win.split("|") if p.strip()]
        if parts:
            return parts[-1]
    return win


def _enrich_card_schema(raw_card: dict[str, Any], lang: str = "en") -> TarotCardSchema:
    """Build enriched TarotCardSchema with PDF canon tags, health insights & optional localization."""
    data = copy.deepcopy(raw_card)
    cid = data["id"]
    num = int(data.get("number", 0) or 0)
    up_loc = localize_card_for_response(raw_card, "en", "health", "upright")
    rev_loc = localize_card_for_response(raw_card, "en", "health", "reversed")
    if not data["upright"].get("health"):
        data["upright"]["health"] = up_loc.get("health_en", "")
    if not data["reversed"].get("health"):
        data["reversed"]["health"] = rev_loc.get("health_en", "")

    data["timing_window"] = _clean_timing_window(raw_card)
    yn_label, _ = resolve_card_yes_no(raw_card, "upright")
    data["yes_no"] = yn_label

    ref_meta = TAROT_REFERENCE_BY_ID.get(cid, {})
    data["rank"] = ref_meta.get("rank")
    data["decan"] = ref_meta.get("decan")
    data["western_dates"] = ref_meta.get("western_dates")
    data["elemental_dignity"] = ref_meta.get("elemental_dignity")
    data["image_url"] = ref_meta.get("image_url")
    data["yes_no_summary"] = ref_meta.get("yes_no_summary")
    if lang == "en" and ref_meta.get("keywords_en"):
        existing_up = list(data["upright"].get("keywords", []))
        merged_up = list(dict.fromkeys(existing_up + list(ref_meta["keywords_en"])))[:8]
        data["upright"]["keywords"] = merged_up

    if cid in MAJOR_ARCHETYPE_TAGS:
        data["archetype_tag"] = MAJOR_ARCHETYPE_TAGS[cid].get(lang, MAJOR_ARCHETYPE_TAGS[cid]["en"])
    data["space_element"] = get_space_element_label(raw_card, lang)
    if data.get("arcana") == "minor" and 11 <= num <= 14 and num in COURT_PERSONA_I18N:
        data["court_persona"] = COURT_PERSONA_I18N[num].get(lang, COURT_PERSONA_I18N[num]["en"])

    if lang in ("bn", "hi"):
        gen_up = localize_card_for_response(raw_card, lang, "general", "upright")
        gen_rev = localize_card_for_response(raw_card, lang, "general", "reversed")
        data["one_liner"] = gen_up.get("one_liner") or data.get("one_liner")
        data["symbols"] = gen_up.get("symbols") or data.get("symbols", [])
        data["professions"] = gen_up.get("professions") or data.get("professions", [])
        data["remedy"] = gen_up.get("remedy") or data["remedy"]
        data["affirmation"] = gen_up.get("affirmation") or data["affirmation"]
        for cat_key in ("general", "love", "career", "finance", "health", "spiritual"):
            c_up = localize_card_for_response(raw_card, lang, cat_key, "upright")
            c_rev = localize_card_for_response(raw_card, lang, cat_key, "reversed")
            data["upright"][cat_key] = c_up["relevant_interpretation"]
            data["reversed"][cat_key] = c_rev["relevant_interpretation"]

    return TarotCardSchema(**data)


def _localize_yes_no_summary(cid: str, raw_summary: str | None, orientation: str, yn_pol: int, lang: str, one_liner: str | None) -> str | None:
    if lang == "bn":
        if yn_pol > 0:
            return f"হ্যাঁ — {one_liner or 'ইতিবাচক ও অনুকূল শক্তির স্পষ্ট সংকেত।'}"
        if yn_pol == 0:
            return f"শর্তসাপেক্ষ (Maybe) — {one_liner or 'সঠিক বিচার ও প্রস্তুতির ওপর নির্ভরশীল।'}"
        return (
            f"সতর্কতা / না (উল্টো অবস্থান) — {one_liner or 'ভেতরের বাধা ও তাড়াহুড়ো দূর করে এগোন।'}"
            if orientation == "reversed"
            else f"না / বিরতি নিন — {one_liner or 'এখনই বড় সিদ্ধান্ত নয়; ধৈর্য ও আত্মবিশ্লেষণ জরুরি।'}"
        )
    if lang == "hi":
        if yn_pol > 0:
            return f"हाँ — {one_liner or 'शुभ व सकारात्मक परिणाम का स्पष्ट संकेत।'}"
        if yn_pol == 0:
            return f"संभावित (Maybe) — {one_liner or 'सही विवेक और संतुलन पर निर्भर।'}"
        return (
            f"सावधानी / नहीं (उल्टा) — {one_liner or 'आंतरिक अवरोध और जल्दबाज़ी दूर करें।'}"
            if orientation == "reversed"
            else f"नहीं / प्रतीक्षा करें — {one_liner or 'धैर्य रखें और अभी बड़े निर्णय टालें।'}"
        )
    if orientation == "reversed" and raw_summary:
        return f"Reversed Caution: {raw_summary}"
    return raw_summary


def get_all_cards(
    arcana: str | None = None,
    suit: str | None = None,
    element: str | None = None,
    yes_no: str | None = None,
    q: str | None = None,
    lang: str = "en",
) -> list[TarotCardSchema]:
    """Return all cards or filtered subset (supporting arcana, suit, element, yes_no, search query)."""
    results = []
    elem_q = element.strip().lower() if element else None
    yn_q = yes_no.strip().upper() if yes_no else None
    text_q = q.strip().lower() if q else None

    for card_data in ALL_TAROT_CARDS:
        if arcana and card_data.get("arcana") != arcana.lower():
            continue
        if suit and card_data.get("suit") != suit.lower():
            continue
        if elem_q and (card_data.get("element") or "").lower() != elem_q:
            continue
        if yn_q:
            yn_lbl, pol = resolve_card_yes_no(card_data, "upright")
            if yn_q == "YES" and pol != 1:
                continue
            if yn_q == "NO" and pol != -1:
                continue
            if yn_q == "MAYBE" and pol != 0:
                continue
        schema = _enrich_card_schema(card_data, lang=lang)
        if text_q:
            haystack = " ".join([
                schema.name,
                schema.astrology,
                schema.vedic_graha,
                schema.element,
                " ".join(schema.upright.keywords),
                schema.one_liner or "",
            ]).lower()
            if text_q not in haystack:
                continue
        results.append(schema)
    return results


def get_card_by_id(card_id: str, lang: str = "en") -> TarotCardSchema | None:
    """Return a single card by its ID."""
    card_data = TAROT_DECK_BY_ID.get(card_id)
    if not card_data:
        return None
    return _enrich_card_schema(card_data, lang=lang)


def get_all_spreads() -> list[SpreadConfig]:
    """Return all supported spread configurations."""
    return [SpreadConfig(**s) for s in ALL_SPREADS]


def get_spread_by_id(spread_id: str) -> SpreadConfig | None:
    """Return spread configuration by ID."""
    s = SPREADS_BY_ID.get(spread_id)
    if not s:
        return None
    return SpreadConfig(**s)


def _card_matches_moon_sign(card: dict[str, Any], norm_sign: str | None) -> bool:
    if not norm_sign or not card.get("astrology"):
        return False
    return norm_sign in card["astrology"].lower()


def _card_matches_dasha_lord(card: dict[str, Any], norm_dasha: str | None) -> bool:
    if not norm_dasha or not card.get("vedic_graha"):
        return False
    return norm_dasha in card["vedic_graha"].lower()


def _compute_card_weights(
    cards: list[dict[str, Any]],
    user_moon_sign: str | None,
    active_dasha_lord: str | None,
    category: QuestionCategory,
) -> list[float]:
    """Calculate resonance weights for each card based on multilingual astrological factors."""
    norm_sign = normalize_moon_sign(user_moon_sign)
    norm_dasha = normalize_dasha_lord(active_dasha_lord)

    weights: list[float] = []
    for c in cards:
        w = 1.0
        if _card_matches_moon_sign(c, norm_sign):
            w += 0.8
        if _card_matches_dasha_lord(c, norm_dasha):
            w += 1.0

        suit = c.get("suit")
        if category == "love" and suit == "cups":
            w += 0.3
        elif category == "career" and suit == "wands":
            w += 0.3
        elif category == "finance" and suit == "pentacles":
            w += 0.3
        elif category == "health" and (suit == "pentacles" or c.get("id") in ("temperance", "the_star", "the_sun")):
            w += 0.35
        elif category == "spiritual" and (c.get("arcana") == "major" or suit == "cups"):
            w += 0.4

        weights.append(w)
    return weights


def _calculate_timing_and_verdict(
    drawn_cards: list[DrawnCardDetail],
    dominant_elem: str,
    lang: str,
    category: str,
    aligned_moon: bool = False,
    aligned_dasha: bool = False,
) -> tuple[str, str, int, str, str, dict[str, Any]]:
    """Calculate precise weighted timing window, score, astrological day/color & PDF canon verdict."""
    return compute_spread_verdict_and_timing(
        drawn_cards=drawn_cards,
        lang=lang,
        aligned_moon=aligned_moon,
        aligned_dasha=aligned_dasha,
    )


def draw_tarot_spread(request: TarotDrawRequest) -> TarotDrawResponse:
    """Perform a comprehensive tarot draw with multilingual synthesis and timing predictions."""
    lang = request.language or "en"
    spread_data = SPREADS_BY_ID.get(request.spread_id)
    if not spread_data:
        spread_data = SPREADS_BY_ID["past_present_future"]

    card_count = spread_data["card_count"]
    positions = spread_data["positions"]

    # Localized position lookups
    localized_pos_list = SPREAD_POSITIONS_I18N.get(spread_data["id"], {}).get(lang, [])

    rng = random.Random()
    if request.intention_seed is not None:
        rng.seed(request.intention_seed)

    deck = ALL_TAROT_CARDS
    deck_size = len(deck)

    selected_indices: list[int] = []
    if request.selected_indices and len(request.selected_indices) > 0:
        seen = set()
        for idx in request.selected_indices:
            if 0 <= idx < deck_size and idx not in seen:
                selected_indices.append(idx)
                seen.add(idx)
                if len(selected_indices) >= card_count:
                    break

    if len(selected_indices) < card_count:
        remaining_indices = [i for i in range(deck_size) if i not in selected_indices]
        weights = _compute_card_weights(
            [deck[i] for i in remaining_indices],
            request.user_moon_sign,
            request.active_dasha_lord,
            request.category,
        )
        needed = card_count - len(selected_indices)

        cur_pool = list(remaining_indices)
        cur_weights = list(weights)
        for _ in range(needed):
            if not cur_pool:
                break
            chosen = rng.choices(cur_pool, weights=cur_weights, k=1)[0]
            selected_indices.append(chosen)
            idx_in_pool = cur_pool.index(chosen)
            cur_pool.pop(idx_in_pool)
            cur_weights.pop(idx_in_pool)

    drawn_cards_details: list[DrawnCardDetail] = []
    element_counts: dict[str, int] = {"Fire": 0, "Water": 0, "Air": 0, "Earth": 0, "Spirit": 0}
    grahas_present: list[str] = []
    major_arcana_count = 0

    for pos_idx, card_idx in enumerate(selected_indices):
        raw_card = deck[card_idx]
        pos_raw = positions[pos_idx] if pos_idx < len(positions) else {
            "index": pos_idx + 1,
            "title": f"Position {pos_idx + 1}",
            "role": "insight",
            "description": "Cosmic perspective",
        }

        # Human-friendly localized position title and role
        if pos_idx < len(localized_pos_list):
            loc_p = localized_pos_list[pos_idx]
            pos_title = loc_p["title"]
            pos_role = loc_p["role"]
        else:
            pos_title = pos_raw["title"]
            pos_role = pos_raw["description"]

        is_reversed = rng.random() < 0.28
        orientation: OrientationType = "reversed" if is_reversed else "upright"

        interp_data = raw_card["reversed"] if is_reversed else raw_card["upright"]
        loc = localize_card_for_response(raw_card, lang, request.category, orientation)
        relevant_interp = loc["relevant_interpretation"]

        elem = raw_card.get("element", "Spirit")
        element_counts[elem] = element_counts.get(elem, 0) + 1

        if raw_card.get("arcana") == "major":
            major_arcana_count += 1

        graha = raw_card.get("vedic_graha")
        if graha and graha not in grahas_present:
            grahas_present.append(graha)

        card_name = raw_card["name"]
        if lang == "bn":
            advice = (
                f"{card_name}-এর জাগ্রত শক্তিকে গ্রহণ করুন এবং আপনার কর্মে প্রতিফলিত করুন।"
                if orientation == "upright"
                else f"{card_name}-এর উল্টো শক্তির কারণে ভেতরের দ্বিধা ও বাধা দূর করে আত্মশুদ্ধি বজায় রাখুন।"
            )
        elif lang == "hi":
            advice = (
                f"{card_name} की सकारात्मक ऊर्जा को अपनाएं और कर्म में उतारें।"
                if orientation == "upright"
                else f"{card_name} की उल्टी स्थिति में आंतरिक संशय और नकारात्मकता को दूर करें।"
            )
        else:
            advice = (
                f"Embrace the expansive power of {card_name}. Channel its authentic virtues into your life."
                if orientation == "upright"
                else f"Be mindful of inner resistance regarding {card_name}. Clear blockages to restore equilibrium."
            )

        card_schema = _enrich_card_schema(raw_card, lang=lang)
        yn_label, yn_pol = resolve_card_yes_no(raw_card, orientation)
        clean_window = _clean_timing_window(raw_card)
        arch_tag = get_card_archetype_tag(raw_card["id"], orientation, lang)
        sp_signal = get_card_special_signal(raw_card["id"], orientation, lang)
        loc_keywords = localize_keywords(raw_card, card_schema.upright.keywords if orientation == "upright" else interp_data.get("keywords", []), lang, orientation)
        yn_reason = _localize_yes_no_summary(raw_card["id"], card_schema.yes_no_summary, orientation, yn_pol, lang, loc["one_liner"])

        drawn_cards_details.append(
            DrawnCardDetail(
                position_index=pos_raw["index"],
                position_title=pos_title,
                position_role=pos_role,
                position_description=pos_raw["description"],
                card=card_schema,
                orientation=orientation,
                relevant_interpretation=relevant_interp,
                keywords=loc_keywords,
                advice=advice,
                numerology=card_schema.numerology,
                timing_window=clean_window,
                timing_season=card_schema.timing_season,
                timing_speed=card_schema.timing_speed,
                yes_no=yn_label,
                yes_no_polarity=yn_pol,
                yes_no_summary=yn_reason,
                one_liner=loc["one_liner"],
                rank=card_schema.rank,
                decan=card_schema.decan,
                western_dates=card_schema.western_dates,
                elemental_dignity=card_schema.elemental_dignity,
                image_url=card_schema.image_url,
                archetype_tag=arch_tag,
                space_element=card_schema.space_element,
                court_persona=card_schema.court_persona,
                affirmation=loc["affirmation"],
                special_signal=sp_signal,
                symbols=loc["symbols"],
                professions=loc["professions"],
            )
        )

    elem_rel_map = ELEMENT_RELATIONSHIPS_I18N.get(lang, ELEMENT_RELATIONSHIPS_I18N["en"])
    for i in range(len(drawn_cards_details)):
        curr_elem = drawn_cards_details[i].card.element
        if i + 1 < len(drawn_cards_details):
            next_elem = drawn_cards_details[i + 1].card.element
            rel = elem_rel_map.get(curr_elem, {}).get(next_elem, "")
            if lang == "bn":
                drawn_cards_details[i].elemental_harmony = f"পরবর্তী কার্ড ({ELEMENT_NAMES_I18N.get(next_elem, {}).get('bn', next_elem)})-এর সাথে সম্পর্ক: {rel}"
            elif lang == "hi":
                drawn_cards_details[i].elemental_harmony = f"अगले कार्ड ({ELEMENT_NAMES_I18N.get(next_elem, {}).get('hi', next_elem)}) से संबंध: {rel}"
            else:
                drawn_cards_details[i].elemental_harmony = f"Dynamic with next card ({next_elem}): {rel}"
        elif len(drawn_cards_details) > 1:
            prev_elem = drawn_cards_details[i - 1].card.element
            rel = elem_rel_map.get(curr_elem, {}).get(prev_elem, "")
            if lang == "bn":
                drawn_cards_details[i].elemental_harmony = f"পূর্ববর্তী কার্ড ({ELEMENT_NAMES_I18N.get(prev_elem, {}).get('bn', prev_elem)})-এর ওপর ভিত্তি: {rel}"
            elif lang == "hi":
                drawn_cards_details[i].elemental_harmony = f"पिछले कार्ड ({ELEMENT_NAMES_I18N.get(prev_elem, {}).get('hi', prev_elem)}) से जुड़ाव: {rel}"
            else:
                drawn_cards_details[i].elemental_harmony = f"Rooted in preceding card ({prev_elem}): {rel}"

    dominant_elem = max(element_counts, key=lambda k: element_counts[k])
    dominant_elem_loc = ELEMENT_NAMES_I18N.get(dominant_elem, {}).get(lang, dominant_elem)

    major_ratio = round((major_arcana_count / card_count) * 100)
    norm_sign = normalize_moon_sign(request.user_moon_sign)
    norm_dasha = normalize_dasha_lord(request.active_dasha_lord)
    aligned_moon = any(_card_matches_moon_sign(d.card.model_dump(), norm_sign) for d in drawn_cards_details)
    aligned_dasha = any(_card_matches_dasha_lord(d.card.model_dump(), norm_dasha) for d in drawn_cards_details)

    if lang == "bn":
        if major_ratio >= 60:
            karmic_momentum = "তীব্র কার্মিক প্রভাব — পরিস্থিতি মূলত পূর্বনির্ধারিত ভাগ্য ও মহাজাগতিক নিয়মের অধীন।"
        elif major_ratio >= 30:
            karmic_momentum = "ভারসাম্যপূর্ণ কার্মিক ও বৈষয়িক গতি — ব্যক্তিগত কর্ম ও ভাগ্যের প্রভাব সমানভাবে সক্রিয়।"
        else:
            karmic_momentum = "উচ্চ ব্যক্তিগত নিয়ন্ত্রণ — আপনার তাৎক্ষণিক সিদ্ধান্ত ও বুদ্ধিমত্তা বর্তমান ফলাফল নির্ধারণ করবে।"
    elif lang == "hi":
        if major_ratio >= 60:
            karmic_momentum = "प्रबल कार्मिक प्रभाव — परिस्थितियां ब्रह्मांडीय प्रारब्ध द्वारा संचालित हैं।"
        elif major_ratio >= 30:
            karmic_momentum = "संतुलित कर्म व प्रारब्ध — व्यक्तिगत निर्णय और भाग्य समान रूप से प्रभावी हैं।"
        else:
            karmic_momentum = "व्यक्तिगत कर्म प्रधान — आपके वर्तमान विवेक और प्रयासों से ही दिशा तय होगी।"
    else:
        if major_ratio >= 60:
            karmic_momentum = "High Karmic Destiny — Events are governed by destiny and cosmic cycles."
        elif major_ratio >= 30:
            karmic_momentum = "Balanced Karmic & Mundane Flow — Personal choices and fate share equal influence."
        else:
            karmic_momentum = "High Personal Agency — Day-to-day decisions and immediate efforts guide outcomes."

    astrological_resonance = {
        "major_arcana_percentage": major_ratio,
        "karmic_momentum": karmic_momentum,
        "active_grahas": grahas_present,
        "dominant_element": dominant_elem,
        "aligned_with_user_moon": aligned_moon,
        "aligned_with_active_dasha": aligned_dasha,
        "space_akasha_cards": major_arcana_count,
    }

    # High-precision Timing Window, Spread Patterns & Verdict adhering to Tarot Master Course
    spread_patterns, court_personas = detect_spread_patterns(drawn_cards_details, lang)
    timeframe, verdict, score, auspicious_day, auspicious_color, timing_breakdown = _calculate_timing_and_verdict(
        drawn_cards_details, dominant_elem, lang, request.category, aligned_moon=aligned_moon, aligned_dasha=aligned_dasha
    )

    first_card = drawn_cards_details[0]
    lead_name = f"{first_card.card.name} ({first_card.orientation})"
    lead_root_num = _extract_root_number(first_card.card.model_dump())
    p8_entry = NUMBER_PLANET_DAY_P8.get(lead_root_num, NUMBER_PLANET_DAY_P8[1]).get(lang, NUMBER_PLANET_DAY_P8[1]["en"])
    number_planet_res = f"{lead_root_num} → {p8_entry['planet']} ({p8_entry['day']}) · {p8_entry['core']}"

    # Detect user intent from question (Career, Love, Finance, Health)
    q_lower = (request.question or "").lower()
    is_job_query = any(k in q_lower for k in ["job", "chakri", "kobe", "career", "interview", "চাকরি", "পাবো", "नौकरी", "करियर"])
    pattern_note = f" {spread_patterns[0]}" if spread_patterns else ""

    if lang == "bn":
        spread_display_name = SPREAD_NAMES_I18N.get(spread_data["id"], {}).get("bn", spread_data["name"])
        orient_bn = "জাগ্রত শক্তি" if first_card.orientation == "upright" else "অন্তর্মুখী রূপান্তর"

        job_prefix = ""
        if is_job_query:
            job_prefix = "আপনার কর্মপ্রাপ্তি এবং জীবিকার ভবিষ্যৎ সম্পর্কে এই স্প্রেড সুস্পষ্ট দিকনির্দেশ বহন করছে। "

        if len(drawn_cards_details) == 1:
            synthesis = (
                f"{job_prefix}আজকের দিনে আপনার মুখ্য মহাজাগতিক স্পটলাইট পড়েছে {first_card.card.name} ({orient_bn})-এর ওপর। "
                f"আপনার {first_card.position_title} অবস্থান অনুযায়ী: {first_card.relevant_interpretation} "
                f"প্রধান উপাদান '{dominant_elem_loc}' নির্দেশ করে যে প্রত্যাশিত ফলপ্রাপ্তির সম্ভাব্য সময়: {timeframe}।"
            )
        elif len(drawn_cards_details) == 3:
            p_c = drawn_cards_details[0]
            pr_c = drawn_cards_details[1]
            f_c = drawn_cards_details[2]
            o_bn = lambda o: "সোজা" if o == "upright" else "উল্টো"
            synthesis = (
                f"{job_prefix}আপনার অতীত ভিত্তিপ্রস্তর উন্মোচিত হয়েছে {p_c.card.name} ({o_bn(p_c.orientation)})-এর মাধ্যমে: {p_c.relevant_interpretation} "
                f"বর্তমানে পরিস্থিতির কেন্দ্রে অবস্থান করছে {pr_c.card.name} ({o_bn(pr_c.orientation)}): {pr_c.relevant_interpretation} "
                f"এবং আগামী দিনে ঘটনার গতিপ্রবাহ পরিচালিত হবে {f_c.card.name} ({o_bn(f_c.orientation)})-এর নির্দেশনায়: {f_c.relevant_interpretation}"
                f"{pattern_note} ফলাফল প্রকাশের প্রত্যাশিত সময়কাল: {timeframe}।"
            )
        else:
            cards_summary = ", ".join(f"{c.position_title}: {c.card.name}" for c in drawn_cards_details[:3])
            last_interp = drawn_cards_details[-1].relevant_interpretation
            synthesis = (
                f"{job_prefix}এই গভীর মহাজাগতিক স্প্রেডের মূল চক্র আবর্তিত হচ্ছে {cards_summary}-এর মাধ্যমে। "
                f"প্রধান উপাদান '{dominant_elem_loc}' এবং {karmic_momentum} "
                f"মূল বার্তা: {first_card.relevant_interpretation} চূড়ান্ত পরিণতি: {last_interp}{pattern_note} "
                f"প্রত্যাশিত সময়সীমা: {timeframe}।"
            )

        last_c = drawn_cards_details[-1]
        actionable_guidance = (
            f"{first_card.card.name}-এর সর্বোচ্চ সম্ভাবনাকে নিজের কর্মে রূপায়িত করুন। "
            f"{last_c.card.name}-সংক্রান্ত কোনো ক্ষণস্থায়ী ভীতি বা উত্তেজনায় হঠকারী সিদ্ধান্ত এড়িয়ে চলুন। "
            f"'{dominant_elem_loc}' উপাদানের ভারসাম্য রক্ষা করলে আগামী সময়ে আপনার স্থিতি বজায় থাকবে।"
        )

    elif lang == "hi":
        spread_display_name = SPREAD_NAMES_I18N.get(spread_data["id"], {}).get("hi", spread_data["name"])
        orient_hi = "सीधी स्थिति" if first_card.orientation == "upright" else "उल्टी स्थिति"

        if len(drawn_cards_details) == 1:
            synthesis = (
                f"आज के दिन आपका मुख्य ब्रह्मांडीय ध्यान {first_card.card.name} ({orient_hi}) पर केंद्रित है। "
                f"यह कार्ड संकेत देता है: {first_card.relevant_interpretation} "
                f"प्रमुख तत्व '{dominant_elem_loc}' के अनुसार अपेक्षित समय सीमा: {timeframe}।"
            )
        elif len(drawn_cards_details) == 3:
            p_c = drawn_cards_details[0]
            pr_c = drawn_cards_details[1]
            f_c = drawn_cards_details[2]
            o_hi = lambda o: "सीधा" if o == "upright" else "उल्टा"
            synthesis = (
                f"आपकी स्थिति का मूल आधार {p_c.card.name} ({o_hi(p_c.orientation)}) से प्रकट होता है: {p_c.relevant_interpretation} "
                f"वर्तमान में घटनाक्रम के केंद्र में {pr_c.card.name} ({o_hi(pr_c.orientation)}) स्थित है: {pr_c.relevant_interpretation} "
                f"तथा भविष्य की दिशा {f_c.card.name} ({o_hi(f_c.orientation)}) द्वारा प्रशस्त होगी: {f_c.relevant_interpretation}"
                f"{pattern_note} अपेक्षित समय काल: {timeframe}।"
            )
        else:
            cards_summary = ", ".join(f"{c.position_title}: {c.card.name}" for c in drawn_cards_details[:3])
            last_interp = drawn_cards_details[-1].relevant_interpretation
            synthesis = (
                f"इस दिव्य स्प्रेड का मुख्य आधार {cards_summary} द्वारा संचालित है। "
                f"प्रमुख तत्व '{dominant_elem_loc}' एवं {karmic_momentum} "
                f"मुख्य संदेश: {first_card.relevant_interpretation} अंतिम संकेत: {last_interp}{pattern_note} "
                f"अपेक्षित समयावधि: {timeframe}।"
            )

        last_c = drawn_cards_details[-1]
        actionable_guidance = (
            f"{first_card.card.name} के सकारात्मक प्रभाव को जीवन में उतारें। "
            f"{last_c.card.name} से संबंधित किसी भी जल्दबाजी या भय से बचें। "
            f"'{dominant_elem_loc}' का संतुलन बनाए रखने से मनोवांछित स्थिरता प्राप्त होगी।"
        )

    else:
        spread_display_name = spread_data["name"]
        job_prefix = "Regarding your career and vocational breakthrough, this spread reveals clear momentum. " if is_job_query else ""

        if len(drawn_cards_details) == 1:
            synthesis = (
                f"{job_prefix}The cosmic spotlight falls squarely upon {lead_name}. "
                f"As your {first_card.position_title}, this presence indicates that {first_card.relevant_interpretation} "
                f"The primary element of {dominant_elem} indicates expected culmination: {timeframe}."
            )
        elif len(drawn_cards_details) == 3:
            past_card = drawn_cards_details[0]
            pres_card = drawn_cards_details[1]
            fut_card = drawn_cards_details[2]
            synthesis = (
                f"{job_prefix}Your timeline unfolds from the energetic genesis of {past_card.card.name} ({past_card.orientation}): {past_card.relevant_interpretation} "
                f"Presently, {pres_card.card.name} ({pres_card.orientation}) stands at the vortex: {pres_card.relevant_interpretation} "
                f"The forward trajectory crystallizes through {fut_card.card.name} ({fut_card.orientation}): {fut_card.relevant_interpretation}"
                f"{pattern_note} Predicted Manifestation Window: {timeframe}."
            )
        else:
            key_cards_summary = ", ".join(f"{c.position_title}: {c.card.name}" for c in drawn_cards_details[:3])
            synthesis = (
                f"{job_prefix}This profound spread anchors through {key_cards_summary}. "
                f"The dominant elemental frequency of {dominant_elem} combined with {karmic_momentum.lower()} "
                f"calls for unwavering discernment in your {request.category} affairs. "
                f"Core takeaway: {first_card.relevant_interpretation}{pattern_note} "
                f"Expected Window of Culmination: {timeframe}."
            )

        primary_challenge_card = drawn_cards_details[-1]
        actionable_guidance = (
            f"Focus your immediate efforts on grounding the highest vibrational expression of {first_card.card.name}. "
            f"Avoid haste or reactive fear regarding {primary_challenge_card.card.name} ({primary_challenge_card.orientation}). "
            f"Meditation on {dominant_elem.lower()} qualities will provide strategic equilibrium over the next lunar cycle."
        )

    chosen_card_for_remedy = next((c.card for c in drawn_cards_details if c.card.arcana == "major"), drawn_cards_details[-1].card)
    prescribed_remedy = chosen_card_for_remedy.remedy
    chosen_graha = chosen_card_for_remedy.vedic_graha

    graha_mantra_dict = GRAHA_MANTRAS_I18N.get(chosen_graha, {})
    vedic_mantra = graha_mantra_dict.get(
        lang,
        graha_mantra_dict.get(
            "en",
            "ॐ नमः शिवाय (Om Namah Shivaya) — Master mantra for universal peace, protection, and psychic purification.",
        ),
    )

    draw_id = uuid.uuid4().hex[:12]
    now_iso = datetime.now(timezone.utc).isoformat()

    special_signals = [d.special_signal for d in drawn_cards_details if d.special_signal]

    return TarotDrawResponse(
        draw_id=draw_id,
        timestamp=now_iso,
        spread_id=spread_data["id"],
        spread_name=spread_display_name,
        category=request.category,
        language=lang,
        question=request.question,
        drawn_cards=drawn_cards_details,
        elemental_breakdown=element_counts,
        dominant_element=dominant_elem,
        astrological_resonance=astrological_resonance,
        karmic_synthesis=synthesis,
        actionable_guidance=actionable_guidance,
        prescribed_remedy=prescribed_remedy,
        vedic_mantra=vedic_mantra,
        predicted_timeframe=timeframe,
        divine_verdict=verdict,
        timing_breakdown=timing_breakdown,
        favorable_score=score,
        auspicious_day=auspicious_day,
        auspicious_color=auspicious_color,
        spread_patterns=spread_patterns,
        court_personas=court_personas,
        number_planet_resonance=number_planet_res,
        space_akasha_percentage=major_ratio,
        special_signals=special_signals,
        detected_moon_sign=request.user_moon_sign,
        detected_dasha_lord=request.active_dasha_lord,
    )


def resolve_user_cosmic_profile(user: Any) -> dict[str, Any]:
    """Compute Moon Sign (Rashi) & live Mahadasha/Antardasha from a user's saved BirthDetails."""
    result: dict[str, Any] = {
        "has_birth_profile": False,
        "moon_sign": None,
        "nakshatra": None,
        "mahadasha": None,
        "antardasha": None,
    }
    birth = getattr(user, "birth", None) if user is not None else None
    dob = getattr(birth, "date_of_birth", None)
    if dob is None:
        return result

    try:
        from datetime import timedelta
        from app.services.astrology.ephemeris import swe
        from app.services.astrology.calculator import NAKSHATRAS_DATA, RASHIS_DATA, _nak_of, _sign_of
        from app.services.astrology.dasha_calculator import running_vimshottari

        if swe is None:
            return result

        hour, minute = 12, 0
        raw_time = getattr(birth, "time_of_birth", None)
        if raw_time and ":" in raw_time:
            parts = raw_time.split(":")
            hour = int(parts[0])
            minute = int(parts[1])

        tz_offset = getattr(birth, "timezone_offset", None)
        if tz_offset is None:
            tz_offset = 5.5

        local_dt = datetime(dob.year, dob.month, dob.day, hour, minute, tzinfo=timezone.utc)
        utc_dt = local_dt - timedelta(hours=float(tz_offset))

        ut_hour = utc_dt.hour + utc_dt.minute / 60.0
        jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)

        swe.set_sid_mode(swe.SIDM_LAHIRI)
        try:
            moon_res, _ = swe.calc_ut(jd_ut, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)
            moon_lon = moon_res[0] % 360.0
        finally:
            swe.set_sid_mode(swe.SIDM_LAHIRI)

        rashi_idx = _sign_of(moon_lon)
        nak_idx, _, _ = _nak_of(moon_lon)
        rashi_name = RASHIS_DATA[rashi_idx]["name_en"]
        nak_name = NAKSHATRAS_DATA[nak_idx]["name"]

        running = running_vimshottari(birth_dt=utc_dt, moon_longitude=moon_lon)
        dasha_lord_map = {
            "Sun": "Surya", "Moon": "Chandra", "Mars": "Mangal",
            "Mercury": "Budha", "Jupiter": "Guru", "Venus": "Shukra",
            "Saturn": "Shani", "Rahu": "Rahu", "Ketu": "Ketu",
        }
        maha = dasha_lord_map.get(running.mahadasha, running.mahadasha)
        antar = dasha_lord_map.get(running.antardasha, running.antardasha)

        result.update({
            "has_birth_profile": True,
            "moon_sign": rashi_name,
            "nakshatra": nak_name,
            "mahadasha": maha,
            "antardasha": antar,
        })
    except Exception:
        pass
    return result


def get_daily_tarot_card(request: DailyTarotRequest) -> TarotDrawResponse:
    """Return deterministic Daily Card for today or requested date regardless of UI language."""
    target_date = request.date_str or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lang = request.language or "en"
    norm_sign = normalize_moon_sign(request.moon_sign) or "universal"

    seed_key = f"daily_tarot:{target_date}:{norm_sign}:{request.category}"
    int_seed = int(hashlib.sha256(seed_key.encode("utf-8")).hexdigest()[:8], 16)

    draw_req = TarotDrawRequest(
        spread_id="daily_guidance",
        category=request.category,
        language=lang,
        question=f"Divine Guidance for {target_date}",
        user_moon_sign=request.moon_sign,
        intention_seed=int_seed,
    )

    return draw_tarot_spread(draw_req)


def resolve_birth_dict_cosmic_profile(birth_details: dict[str, Any] | None) -> dict[str, Any]:
    """Compute Moon Sign & active Mahadasha/Antardasha from a chat birth-details dict."""
    if not birth_details:
        return {"has_birth_profile": False, "moon_sign": None, "mahadasha": None, "antardasha": None}
    try:
        from datetime import date
        from types import SimpleNamespace

        b_day = int(birth_details["day"])
        b_month = int(birth_details["month"])
        b_year = int(birth_details["year"])
        b_hour = int(birth_details.get("hour", 12))
        b_min = int(birth_details.get("minute", 0))
        tz = birth_details.get("timezone", 5.5)
        fake_user = SimpleNamespace(
            birth=SimpleNamespace(
                date_of_birth=date(b_year, b_month, b_day),
                time_of_birth=f"{b_hour:02d}:{b_min:02d}",
                timezone_offset=float(tz) if tz is not None else 5.5,
            )
        )
        return resolve_user_cosmic_profile(fake_user)
    except Exception:
        return {"has_birth_profile": False, "moon_sign": None, "mahadasha": None, "antardasha": None}


def resolve_card_query(query: str, lang: str = "en") -> TarotCardSchema | None:
    """Resolve a card ID or free-text card name (EN/BN/HI) to a full TarotCardSchema."""
    cleaned = (query or "").strip()
    if not cleaned:
        return None
    norm_slug = cleaned.lower().replace("-", "_").replace(" ", "_")
    while "__" in norm_slug:
        norm_slug = norm_slug.replace("__", "_")

    exact = get_card_by_id(norm_slug, lang=lang)
    if exact is not None:
        return exact

    q_lower = cleaned.lower()
    # Exact match on ID or English name
    for raw in ALL_TAROT_CARDS:
        raw_id = raw["id"]
        if raw_id == norm_slug or raw.get("name", "").lower() == q_lower:
            return _enrich_card_schema(raw, lang=lang)
        loc_title = localize_card_for_response(raw, lang, "general", "upright").get("name") or ""
        if loc_title.lower() == q_lower:
            return _enrich_card_schema(raw, lang=lang)

    # Substring fallback across English ID/name and localized name
    for raw in ALL_TAROT_CARDS:
        raw_id = raw["id"]
        loc_title = localize_card_for_response(raw, lang, "general", "upright").get("name") or ""
        haystack = " | ".join(
            [
                raw_id.replace("_", " "),
                str(raw.get("name") or ""),
                str(loc_title),
            ]
        ).lower()
        if q_lower in haystack or norm_slug in raw_id:
            return _enrich_card_schema(raw, lang=lang)
    return None


def summarize_tarot_card_compact(card: TarotCardSchema) -> dict[str, Any]:
    """Build an LLM-compact, full-canon dictionary for a single Tarot card."""
    return {
        "id": card.id,
        "name": card.name,
        "arcana": card.arcana,
        "suit": card.suit,
        "number": card.number,
        "rank": card.rank,
        "element": card.element,
        "space_element": card.space_element,
        "archetype_tag": card.archetype_tag,
        "court_persona": card.court_persona,
        "astrology": card.astrology,
        "vedic_graha": card.vedic_graha,
        "decan": card.decan,
        "western_dates": card.western_dates,
        "elemental_dignity": card.elemental_dignity,
        "numerology": card.numerology,
        "yes_no": card.yes_no,
        "yes_no_summary": card.yes_no_summary,
        "one_liner": card.one_liner,
        "timing": {
            "window": card.timing_window,
            "season": card.timing_season,
            "speed": card.timing_speed,
        },
        "symbols": card.symbols,
        "professions": card.professions,
        "upright": {
            "keywords": card.upright.keywords,
            "meaning": card.upright.general,
            "love": card.upright.love,
            "career": card.upright.career,
            "finance": card.upright.finance,
            "health": card.upright.health,
            "spiritual": card.upright.spiritual,
        },
        "reversed": {
            "keywords": card.reversed.keywords,
            "meaning": card.reversed.general,
            "love": card.reversed.love,
            "career": card.reversed.career,
            "finance": card.reversed.finance,
            "spiritual": card.reversed.spiritual,
        },
        "remedy": card.remedy,
        "affirmation": card.affirmation,
        "url": "https://divinlink.com/tarot",
    }


def summarize_tarot_reading_compact(resp: TarotDrawResponse) -> dict[str, Any]:
    """Build an LLM-compact, zero-loss summary for a completed Tarot spread."""
    cards_out: list[dict[str, Any]] = []
    for d in resp.drawn_cards:
        cards_out.append(
            {
                "position": d.position_index,
                "position_title": d.position_title,
                "position_role": d.position_role,
                "id": d.card.id,
                "name": d.card.name,
                "orientation": d.orientation,
                "yes_no": d.yes_no,
                "yes_no_polarity": d.yes_no_polarity,
                "yes_no_summary": d.yes_no_summary,
                "archetype_tag": d.archetype_tag,
                "element": d.card.element,
                "space_element": d.space_element,
                "court_persona": d.court_persona,
                "vedic_graha": d.card.vedic_graha,
                "decan": d.decan,
                "western_dates": d.western_dates,
                "elemental_dignity": d.elemental_dignity,
                "timing_window": d.timing_window,
                "timing_season": d.timing_season,
                "timing_speed": d.timing_speed,
                "special_signal": d.special_signal,
                "symbols": d.symbols,
                "professions": d.professions,
                "keywords": d.keywords,
                "interpretation": d.relevant_interpretation,
                "advice": d.advice,
                "affirmation": d.affirmation,
            }
        )
    return {
        "draw_id": resp.draw_id,
        "spread_id": resp.spread_id,
        "spread_name": resp.spread_name,
        "category": resp.category,
        "language": resp.language,
        "question": resp.question,
        "divine_verdict": resp.divine_verdict,
        "favorable_score": resp.favorable_score,
        "predicted_timeframe": resp.predicted_timeframe,
        "auspicious_day": resp.auspicious_day,
        "auspicious_color": resp.auspicious_color,
        "dominant_element": resp.dominant_element,
        "space_akasha_percentage": resp.space_akasha_percentage,
        "elemental_breakdown": resp.elemental_breakdown,
        "spread_patterns": resp.spread_patterns,
        "court_personas": resp.court_personas,
        "special_signals": resp.special_signals,
        "number_planet_resonance": resp.number_planet_resonance,
        "detected_moon_sign": resp.detected_moon_sign,
        "detected_dasha_lord": resp.detected_dasha_lord,
        "astrological_resonance": resp.astrological_resonance,
        "cards": cards_out,
        "karmic_synthesis": resp.karmic_synthesis,
        "actionable_guidance": resp.actionable_guidance,
        "prescribed_remedy": resp.prescribed_remedy,
        "vedic_mantra": resp.vedic_mantra,
        "links": {
            "interactive_tarot": "https://divinlink.com/tarot",
            "consult_tarot_astrologer": "https://divinlink.com/astrologers?skill=tarot",
        },
    }
