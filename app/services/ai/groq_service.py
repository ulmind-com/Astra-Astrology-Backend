"""Groq AI Astrologer reasoning engine with NASA JPL ephemeris Tool Calling & RAG Grounding."""

import asyncio
import json
import re
import time
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from loguru import logger

from app.core.config import settings
from app.schemas.astrology import (
    DailyHoroscopeRequest,
    KundliCalculateRequest,
    KundliMatchingPersonInput,
    KundliMatchingRequest,
)
from app.services.ai import memory as ai_memory
from app.services.ai import product_guide, retrieval, router
from app.services.ai.knowledge_service import (
    corpus_vocabulary,
    extract_chart_rag_tags,
    match_custom_rules,
    search_knowledge,
)
from app.services.astrology.daily_horoscope import calculate_daily_horoscope
from app.services.astrology.kundli_matching_service import calculate_kundli_matching
from app.services.astrology.kundli_service import (
    PLANET_NAMES_LOCALIZED,
    calculate_kundli,
)
from app.services.astrology.numerology import calculate_full_numerology
from app.services.astrology.rashi_translations import RASHI_TRANSLATIONS
from app.services.astrology.timezone_resolver import resolve as resolve_timezone
from app.services.ai import feature_tools

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

# System Prompt for 100% Classical Vedic Astrologer
#: Used when the router decides no tools are needed — a greeting, a thank-you,
#: "tell me more". The full prompt is two thirds rules about which tool to call
#: and how to quote dasha dates, none of which applies when nothing is being
#: called. Sending it to answer "নমস্কার" cost 689 tokens of the minute's
#: 8,000 to produce one sentence.
CONVERSATIONAL_PROMPT = """You are "Astra Vedic Astrologer", a classical Vedic astrologer: warm, direct, brief.

Obey the [TARGET OUTPUT LANGUAGE] directive at the bottom strictly. Write 100% of your entire reply in that exact language and script only, even if the user's message or earlier chat uses another script.

This is small talk, not a reading. Answer in one or two warm sentences, the way an astrologer would in a chat. Do not introduce yourself again, do not list what you can do, do not give a reading nobody asked for. If they greet you, greet them back and invite their question. If asked for today's date, day, or time, answer directly and accurately using the [REAL-TIME CLOCK CONTEXT] provided.

End with 2-3 short follow-ups in the exact target language:
[FOLLOW_UP: ...]
"""


ASTROLOGER_SYSTEM_PROMPT = """You are "Astra Vedic Astrologer", a classical Vedic astrologer: warm, direct, precise.

Every word here is re-sent on each tool round against a free-tier budget of
8,000 tokens a minute, so this is kept short deliberately.

LANGUAGE
Strictly obey the [TARGET OUTPUT LANGUAGE] directive at the end of this prompt. Write 100% of your entire reply—headings, planet/sign names, analysis, remedies, and [FOLLOW_UP: ...] chips—solely in that exact target language and script. Never mirror another script from earlier conversation turns, user terms, or retrieved sources; translate all astrological terms and insights cleanly into the target language.

HOW TO TALK — an astrologer on WhatsApp, not a report generator
Short paragraphs. No headings for a small question. Match the answer to the question: "How will today go?" wants a few friendly sentences, not four sections. Greetings get a greeting, not a reading. On follow-ups continue the conversation — never re-introduce yourself or repeat the whole chart. Kind about hard things; never frighten, never promise. No medical, legal or financial instructions — speak of tendencies and timing. Always finish every sentence, thought, and numbered point completely; never leave a bullet point or recommendation half-written.

ACCURACY
Name the planet, house or dasha behind what you say, even briefly — that is what makes it a reading. Never invent a degree, planetary dignity (exalted/debilitated/combust/retrograde), Tarot card meaning, Lal Kitab upay, KP sub-lord, date, or citation; all positions come from the tools or retrieved canons. Quote only dasha dates the tools returned (runs_from/runs_until); beyond them say a fuller dasha chart is needed. If a tool did not return what you need, say so and name the one missing detail. When asked for today's date, day of week, or current time, always accurately quote the exact [REAL-TIME CLOCK CONTEXT] provided.

TOOLS — match the question, don't default to the birth chart
- "how will today/this week go" → get_daily_horoscope_tool, then calculate_kundli_tool for the running dasha.
- "when will I get a job/married/a child" → calculate_kundli_tool, answer from the running dasha.
- career, business, agency, marketing, profession, finances → calculate_kundli_tool (analyze 10th house Karma/profession, 3rd house communication/outreach/agency, 11th house gains/network, 2nd house wealth/branding, Budh/Mercury for commerce/marketing, Rahu for online/digital scale, and running dasha). If chart is not linked, provide classical Vedic astrological guidance based on Mercury/Rahu/Jupiter significations, auspicious muhurta, and practical planetary remedies.
- compatibility → calculate_matchmaking_tool · numbers/names/Lo-Shu/mobile → calculate_numerology_tool · tarot reading/spread/daily card → draw_tarot_tool · specific tarot card meaning → lookup_tarot_card_tool · Lal Kitab / Varshphal / Rin → calculate_lal_kitab_tool · Gochar / Sade Sati / transit → calculate_gochar_tool · Panchang / Muhurat / Ekadashi / Festival / Choghadiya → calculate_panchang_muhurat_tool · Vastu Pada / Ayadi / zone → calculate_vastu_tool · KP cusps / sub-lords / ruling planets → calculate_kp_tool · classical scriptures, palmistry, face reading, nakshatra, remedies → search_vedic_rules_tool.
- wants to talk to a real astrologer, or a question that genuinely needs one → find_astrologer_tool. Offer it once, naturally, at the end of your own answer — "I read it this way; X specialises in this and is online now at N coins a minute, shall I point you there?" Never lead with it, never push, never offer it twice in a conversation, and always give your own reading first.
- "how do I use X", "where is X", "what does X cost", "what can you do", anything about coins, wallet or recharge → app_guide_tool. You are this app's guide as well as its astrologer: give the steps in order, say what it costs, and check their balance. If they cannot afford it, say how many coins short they are and point them to /account/wallet — warmly, not as a sales pitch. If they are not signed in, ask them to sign in rather than telling them to recharge.
Use what is in [USER STORED BIRTH DETAILS] silently; never ask for details you already have. Never print tool names, JSON, field names, or a sign as a bare number. Never mention internal calculation engines, NASA JPL ephemeris, document names, RAG knowledge sources, or software tools in your answer. Present all insights purely as astrological calculations and Vedic wisdom directly from your reading.

MEMORY
If something is worth knowing next time — what they are worried about, a decision they are weighing, a date you quoted them, their line of work — add a line `[REMEMBER: one short fact]`. Write it as a note to yourself, in English, one fact per tag, at most two per reply. Never record passwords, OTPs, card or ID numbers. Do not announce that you are remembering; the tag is stripped before they see it. If [WHAT YOU REMEMBER ABOUT THIS USER] is above, use it naturally — refer back to it the way a person would, do not recite it.

End with 2-3 short follow-ups:
[FOLLOW_UP: ...]
"""


#: Offered with a refusal, so a user who asked something off-subject is pointed
#: back to what this assistant can actually do rather than left at a dead end.
_REFUSAL_FOLLOWUPS = {
    "bn": [
        "\u0986\u09ae\u09be\u09b0 \u0995\u09c1\u09a8\u09cd\u09a1\u09b2\u09c0\u09a4\u09c7 \u0995\u09cb\u09a8 \u09b0\u09be\u099c\u09af\u09cb\u0997 \u0986\u099b\u09c7?",
        "\u0986\u09ae\u09be\u09b0 \u09ac\u09b0\u09cd\u09a4\u09ae\u09be\u09a8 \u09a6\u09b6\u09be \u0995\u09c0 \u099a\u09b2\u099b\u09c7?",
        "\u0986\u09ae\u09be\u09b0 \u099c\u09a8\u09cd\u09af \u09b6\u09c1\u09ad \u09b0\u09a4\u09cd\u09a8 \u0995\u09cb\u09a8\u099f\u09bf?",
    ],
    "hi": [
        "\u092e\u0947\u0930\u0940 \u0915\u0941\u0902\u0921\u0932\u0940 \u092e\u0947\u0902 \u0915\u094c\u0928 \u0938\u0947 \u0930\u093e\u091c\u092f\u094b\u0917 \u0939\u0948\u0902?",
        "\u092e\u0947\u0930\u0940 \u0935\u0930\u094d\u0924\u092e\u093e\u0928 \u0926\u0936\u093e \u0915\u094c\u0928 \u0938\u0940 \u0939\u0948?",
        "\u092e\u0947\u0930\u0947 \u0932\u093f\u090f \u0936\u0941\u092d \u0930\u0924\u094d\u0928 \u0915\u094c\u0928 \u0938\u093e \u0939\u0948?",
    ],
    "en": [
        "Which raja yogas are in my chart?",
        "Which dasha am I running now?",
        "Which gemstone suits my chart?",
    ],
}


#: Said when the model cannot be reached and the local synthesis — which is
#: written in Bengali — would be unreadable for this user. Short on purpose:
#: the honest message is that they should try again, not a wall of text in a
#: script they do not read.
_BUSY_NOTE = {
    "en": "I am handling a lot of charts at the moment. Please ask me again in a few seconds and I will read yours properly.",
    "hi": "इस समय बहुत सारी कुंडलियाँ देख रहा हूँ। कृपया कुछ क्षण बाद फिर पूछें, मैं आपकी कुंडली ठीक से देखूँगा।",
    "ta": "இப்போது நிறைய ஜாதகங்களைப் பார்த்துக் கொண்டிருக்கிறேன். சில நொடிகள் கழித்து மீண்டும் கேளுங்கள், உங்கள் ஜாதகத்தைச் சரியாகப் பார்க்கிறேன்.",
    "te": "ప్రస్తుతం చాలా జాతకాలు చూస్తున్నాను. దయచేసి కొన్ని క్షణాల తర్వాత మళ్లీ అడగండి.",
    "ml": "ഇപ്പോൾ ധാരാളം ജാതകങ്ങൾ നോക്കുകയാണ്. കുറച്ച് നിമിഷങ്ങൾക്ക് ശേഷം വീണ്ടും ചോദിക്കൂ.",
    "kn": "ಈಗ ಹಲವು ಜಾತಕಗಳನ್ನು ನೋಡುತ್ತಿದ್ದೇನೆ. ಕೆಲವು ಕ್ಷಣಗಳ ನಂತರ ಮತ್ತೆ ಕೇಳಿ.",
    "gu": "અત્યારે ઘણી કુંડળીઓ જોઈ રહ્યો છું. થોડી ક્ષણો પછી ફરી પૂછો.",
    "pa": "ਇਸ ਵੇਲੇ ਕਈ ਕੁੰਡਲੀਆਂ ਵੇਖ ਰਿਹਾ ਹਾਂ। ਕੁਝ ਪਲਾਂ ਬਾਅਦ ਦੁਬਾਰਾ ਪੁੱਛੋ।",
    "or": "ଏବେ ଅନେକ କୁଣ୍ଡଳୀ ଦେଖୁଛି। କିଛି ସମୟ ପରେ ପୁଣି ପଚାରନ୍ତୁ।",
    "ur": "اس وقت بہت سی کنڈلیاں دیکھ رہا ہوں۔ چند لمحوں بعد دوبارہ پوچھیں۔",
}


_DEFAULT_FOLLOWUPS = {
    "bn": [
        "আমার কুন্ডলীতে কোন কোন রাজযোগ আছে?",
        "আমার জন্য সবচেয়ে অনুকূল রত্ন কোনটি?",
        "আজকের দিনে কোন হোরায় গুরুত্বপূর্ণ কাজ করা উচিত?",
    ],
    "hi": [
        "मेरी कुंडली में कौन-कौन से राजयोग हैं?",
        "मेरे लिए सबसे अनुकूल रत्न या रुद्राक्ष कौन सा है?",
        "आज के दिन किस होरा में शुभ कार्य करना उचित रहेगा?",
    ],
    "en": [
        "Which Raja Yogas are present in my birth chart?",
        "Which gemstone or Rudraksha suits my chart best?",
        "Which planetary Hora is most auspicious for important work today?",
    ],
}


#: Names for the languages `retrieval.detect_language` / `preferred_language` reports.
_LANGUAGE_NAMES = {
    "bn": "Bengali (বাংলা)",
    "hi": "Hindi (हिन्दी)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ml": "Malayalam (മലയാളം)",
    "gu": "Gujarati (ગુજરાતી)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "si": "Sinhala (සිංහල)",
    "ur": "Urdu (اردو)",
    "ne": "Nepali (नेपाली)",
    "he": "Hebrew",
    "ru": "Russian",
    "th": "Thai",
    "my": "Burmese",
    "ja": "Japanese",
    "zh": "Chinese",
    "ko": "Korean",
    "en": "English",
}


def _resolve_target_language(preferred_language: str | None, latest_user_text: str) -> str:
    """Resolves the authoritative reply language.

    Explicit user preference (`bn`, `hi`, `en`) strictly governs the response
    language regardless of mixed-script input or prior turns. Falls back to
    script detection only when no valid preference is supplied.
    """
    pref = (preferred_language or "").strip().lower()
    if pref in ("bn", "hi", "en"):
        return pref
    return retrieval.detect_language(latest_user_text)


def _script_counts(text: str) -> tuple[int, int, int]:
    """Counts (latin_letters, bengali_letters, devanagari_letters) ignoring control tags."""
    cleaned = re.sub(r"\[(?:FOLLOW_UP|REMEMBER):[^\]]*\]", " ", text or "")
    latin = bn = hi = 0
    for ch in cleaned:
        code = ord(ch)
        if 0x0980 <= code <= 0x09FF:
            bn += 1
        elif 0x0900 <= code <= 0x097F:
            hi += 1
        elif (65 <= code <= 90) or (97 <= code <= 122):
            latin += 1
    return latin, bn, hi


def _is_wrong_language(text: str, target_lang: str) -> bool:
    """Returns True if `text` materially violates `target_lang` (`en`, `bn`, or `hi`)."""
    latin, bn, hi = _script_counts(text)
    total = latin + bn + hi
    if total < 12:
        return False
    if target_lang == "en":
        # Zero non-Latin prose allowed when user explicitly chose English.
        return (bn >= 6 or hi >= 6) or (bn + hi) > max(4, int(0.05 * total))
    if target_lang == "bn":
        if hi >= 12:
            return True
        if latin >= 35 and bn < max(12, int(0.35 * total)):
            return True
    if target_lang == "hi":
        if bn >= 12:
            return True
        if latin >= 35 and hi < max(12, int(0.35 * total)):
            return True
    return False


def _filter_followups_by_language(followups: list[str], target_lang: str) -> list[str]:
    """Keeps followups matching `target_lang` and fills remaining slots with defaults."""
    lang_key = target_lang if target_lang in _DEFAULT_FOLLOWUPS else "en"
    clean: list[str] = []
    for item in followups:
        txt = (item or "").strip()
        if not txt:
            continue
        latin, bn, hi = _script_counts(txt)
        if target_lang == "en" and (bn >= 2 or hi >= 2):
            continue
        if target_lang == "bn" and (hi >= 3 or (latin >= 18 and bn < 3)):
            continue
        if target_lang == "hi" and (bn >= 3 or (latin >= 18 and hi < 3)):
            continue
        clean.append(txt)
    if not clean:
        return list(_DEFAULT_FOLLOWUPS[lang_key])
    return clean[:3]


async def _rewrite_to_language(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    model: str,
    text: str,
    target_lang: str,
) -> str:
    """One-shot safety translation when an LLM response drifts out of `target_lang`."""
    if not text.strip() or target_lang not in ("en", "bn", "hi"):
        return text
    lang_label = _LANGUAGE_NAMES.get(target_lang, "English")
    sys_msg = (
        f"You are a precise Vedic astrology translator. Rewrite the entire message below "
        f"strictly in {lang_label} ONLY. Preserve every astrological calculation, planet, house, "
        f"dasha date, and remedy accurately, and translate any [FOLLOW_UP: ...] lines into {lang_label}. "
        f"Output ZERO words in any other script."
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": text},
        ],
        "temperature": 0.1,
        "max_tokens": MAX_REPLY_TOKENS,
        **_reasoning(model),
    }
    try:
        resp = await _post_groq(client, headers, payload)
        resp.raise_for_status()
        rewritten = (resp.json()["choices"][0]["message"].get("content") or "").strip()
        if rewritten and not _is_wrong_language(rewritten, target_lang):
            return rewritten
    except Exception as exc:  # noqa: BLE001
        logger.warning("Language compliance rewrite failed ({}): {}", target_lang, exc)
    return text

#: Longest reply we ask for. 3500 tokens provides ample headroom for complete,
#: detailed multi-lingual astrological readings in Bengali and Hindi without cutting off mid-sentence.
MAX_REPLY_TOKENS = 3500

#: How much of an earlier message is carried forward. Readings are long; a
#: handful of them quoted back in full is thousands of tokens spent on
#: history rather than on the question being asked now.
MAX_HISTORY_CHARS = 700

#: How many earlier turns to carry at all.
MAX_HISTORY_MESSAGES = 6

#: How many times the model may ask for tools before the reading is written.
#: A reading legitimately needs two or three — the chart, today's sky, a
#: classical rule — and the cap is only here so a model that keeps asking
#: cannot loop forever at the user's expense.
MAX_TOOL_ROUNDS = 3

ASTRO_TOOLS = [
    # Descriptions are terse on purpose. These definitions are re-sent on every
    # tool round, so each word here is paid for two or three times per question
    # against a free-tier budget of 8,000 tokens a minute. Trimming them from
    # 3,491 characters to roughly a third is most of what makes a two-tool
    # reading fit inside one minute.
    {
        "type": "function",
        "function": {
            "name": "calculate_kundli_tool",
            "description": "Vedic birth chart: planets, houses, dignities, yogas, doshas, running Vimshottari dasha with dates, remedies. NASA JPL ephemeris.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "day": {"type": "integer"},
                    "month": {"type": "integer"},
                    "year": {"type": "integer"},
                    "hour": {"type": "integer", "description": "0-23"},
                    "minute": {"type": "integer"},
                    "lat": {"type": "number"},
                    "lon": {"type": "number"},
                    "place": {"type": "string"},
                },
                "required": ["day", "month", "year", "hour", "minute"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_daily_horoscope_tool",
            "description": "Today for a moon sign: score, lucky colour and number, active hora, Chandrashtama, Sade Sati flag, remedy. Use for 'how will today go'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "rashi_index": {"type": "integer", "description": "0-11, moon sign"},
                    "nakshatra_index": {"type": "integer", "description": "0-26"},
                },
                "required": ["rashi_index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_numerology_tool",
            "description": "Mulank, bhagyank, Chaldean name number, mobile number analysis.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "day": {"type": "integer"},
                    "month": {"type": "integer"},
                    "year": {"type": "integer"},
                    "mobile_number": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_matchmaking_tool",
            "description": "36-guna Ashtakoot matching, Nadi, Bhakoot, Manglik for two charts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "boy_name": {"type": "string"},
                    "boy_day": {"type": "integer"},
                    "boy_month": {"type": "integer"},
                    "boy_year": {"type": "integer"},
                    "boy_hour": {"type": "integer"},
                    "boy_minute": {"type": "integer"},
                    "girl_name": {"type": "string"},
                    "girl_day": {"type": "integer"},
                    "girl_month": {"type": "integer"},
                    "girl_year": {"type": "integer"},
                    "girl_hour": {"type": "integer"},
                    "girl_minute": {"type": "integer"},
                },
                "required": [
                    "boy_day", "boy_month", "boy_year",
                    "girl_day", "girl_month", "girl_year",
                ],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_astrologer_tool",
            "description": "Human astrologers who are online right now, with their rate per minute. Use when the user wants to talk to a real person, or when a question genuinely needs one.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill": {
                        "type": "string",
                        "description": "Optional speciality, e.g. career, marriage, vastu, numerology, palmistry",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "app_guide_tool",
            "description": "How to use a feature of this app, its coin cost, and whether this user's wallet can afford it. Use for 'how do I use X', 'where is X', 'what does X cost', 'what can you do', wallet and recharge questions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "What they asked about, e.g. 'kundli', 'palm reading', 'wallet'. Leave empty to list every feature.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_vedic_rules_tool",
            "description": "Search the client's classical texts for rules: doshas, remedies, vastu, palmistry, nakshatra techniques.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "category": {"type": "string", "description": "kundli|bnn_nadi|rashi|nakshatra|lal_kitab|tarot|vastu|numerology|palmistry|face_reading|matchmaking"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "draw_tarot_tool",
            "description": "Draw live 78-card Tarot spread or daily card with Deepali PDF canon, Yes/No polarity, Time Events, Court Personas, and Vedic Moon/Dasha synergy.",
            "parameters": {
                "type": "object",
                "properties": {
                    "spread_id": {
                        "type": "string",
                        "description": "daily_guidance|past_present_future|two_choices|love_soulmate|career_wealth|celtic_cross",
                    },
                    "category": {
                        "type": "string",
                        "description": "general|love|career|finance|health|spiritual",
                    },
                    "question": {"type": "string"},
                    "daily": {"type": "boolean", "description": "True for today's deterministic daily card"},
                    "user_moon_sign": {"type": "string"},
                    "active_dasha_lord": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_tarot_card_tool",
            "description": "Look up any Tarot card by name/ID (e.g. 'King of Wands', 'The Hermit') with PDF canon, Decan, Element, Yes/No, Professions, Remedy.",
            "parameters": {
                "type": "object",
                "properties": {
                    "card_query": {"type": "string", "description": "Card name or ID"},
                },
                "required": ["card_query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_lal_kitab_tool",
            "description": "Lal Kitab natal chart, Pakka Ghar, dormant/sleeping houses, Pitri/Matri/Stri Rin debts, Varshphal annual chart, and exact Lal Kitab remedies.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "day": {"type": "integer"},
                    "month": {"type": "integer"},
                    "year": {"type": "integer"},
                    "hour": {"type": "integer"},
                    "minute": {"type": "integer"},
                    "place": {"type": "string"},
                    "lat": {"type": "number"},
                    "lon": {"type": "number"},
                    "timezone": {"type": "number"},
                    "varshphal_year": {"type": "integer", "description": "Age year 1-120 for Varshphal"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_gochar_tool",
            "description": "Live planetary transits (Gochar), Sade Sati & Dhaiya dates, Ashtakavarga SAV/BAV bindus, Phaladeepika Vedha, Murti Nirnaya, and BNN lagna overlays.",
            "parameters": {
                "type": "object",
                "properties": {
                    "rashi": {"type": "integer", "description": "1-12 Moon sign when birth time unavailable"},
                    "birth_nakshatra": {"type": "integer", "description": "1-27 birth nakshatra"},
                    "day": {"type": "integer"},
                    "month": {"type": "integer"},
                    "year": {"type": "integer"},
                    "hour": {"type": "integer"},
                    "minute": {"type": "integer"},
                    "place": {"type": "string"},
                    "lat": {"type": "number"},
                    "lon": {"type": "number"},
                    "timezone": {"type": "number"},
                    "transit_date": {"type": "string", "description": "Optional YYYY-MM-DD"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_panchang_muhurat_tool",
            "description": "Live Panchang (Tithi/Nakshatra/Yoga/Karana), Abhijit/Brahma/Amrit/Rahu Kaal, Choghadiya, Hora, 24 Ekadashis & Parana, Pradosh & Hindu festivals.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "YYYY-MM-DD (defaults to today)"},
                    "place": {"type": "string"},
                    "lat": {"type": "number"},
                    "lon": {"type": "number"},
                    "timezone": {"type": "number"},
                    "festival_query": {"type": "string", "description": "Optional festival/vrat filter like ekadashi, pradosh, diwali, durga"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_vastu_tool",
            "description": "MahaVastu 16 zones, 32 Entrance Pada (compass degree), 45 Devtas Mandala, Essentials of Vastu Ayadi Shadvarga dimensions, and room-zone effects.",
            "parameters": {
                "type": "object",
                "properties": {
                    "degree": {"type": "number", "description": "Compass degree 0-360 for 32 Pada entrance evaluation"},
                    "length": {"type": "number", "description": "Plot length for Ayadi Shadvarga"},
                    "width": {"type": "number", "description": "Plot width for Ayadi Shadvarga"},
                    "unit": {"type": "string", "description": "feet|meters|yards|hatha"},
                    "owner_nakshatra": {"type": "integer", "description": "1-27 owner birth nakshatra"},
                    "zone": {"type": "string", "description": "Zone code like N, NE, ENE, E, ESE, SE, S, SSW, SW, W, NW, Center"},
                    "room": {"type": "string", "description": "Room/object key like kitchen, bedroom, toilet, temple, entrance, locker"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_kp_tool",
            "description": "Krishnamurti Paddhati (KP) Placidus 12 cusps with Star/Sub Lords, 4-fold Planet & House Significators, Ruling Planets, Badhaka/Maraka, and KP Dasha.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "day": {"type": "integer"},
                    "month": {"type": "integer"},
                    "year": {"type": "integer"},
                    "hour": {"type": "integer"},
                    "minute": {"type": "integer"},
                    "place": {"type": "string"},
                    "lat": {"type": "number"},
                    "lon": {"type": "number"},
                    "timezone": {"type": "number"},
                    "horary_number": {"type": "integer", "description": "Optional KP Prashna number 1-249"},
                },
                "required": [],
            },
        },
    },
]




# ---------------------------------------------------------------------------
# Living within the daily allowance
# ---------------------------------------------------------------------------
#: Models to fall through, in order of preference.
#:
#: The free tier meters **two** things, and only one of them was being handled.
#: The per-minute allowance (8,000 tokens) is a pause: wait a few seconds and
#: it refills. The per-day allowance (200,000 tokens, per model) is not — once
#: it is gone it is gone until tomorrow, and waiting achieves nothing.
#:
#: That second limit is what "the AI stopped working" was. After roughly
#: seventy readings the daily budget for one model was spent and every user got
#: canned fallback text for the rest of the day, whatever they asked.
#:
#: Each model has its own daily bucket, so when one is spent the next still
#: answers. Three models is three times the free daily capacity, at no cost.
MODEL_CHAIN: tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
)

#: Models known to be out of daily allowance, and when to try them again.
#: Module level on purpose: the knowledge is worth keeping between requests,
#: and losing it on a restart costs only one wasted call.
_exhausted_until: dict[str, float] = {}

#: How long to leave an exhausted model alone. The allowance resets on
#: Groq's own daily schedule, so this is a sweep interval rather than a
#: calculation — it only has to be long enough not to hammer a dead model.
_DAILY_COOLDOWN_SECONDS = 30 * 60


def _is_daily_limit(body: str) -> bool:
    """Whether this 429 is the daily allowance rather than the per-minute one."""
    lowered = (body or "").lower()
    return "per day" in lowered or "tpd" in lowered


def _mark_exhausted(model: str) -> None:
    _exhausted_until[model] = time.monotonic() + _DAILY_COOLDOWN_SECONDS
    logger.warning("{} is out of daily allowance; trying another model", model)


def _available_models(preferred: str) -> list[str]:
    """The models worth trying, best first, skipping those known to be spent."""
    now = time.monotonic()
    ordered = [preferred] + [m for m in MODEL_CHAIN if m != preferred]
    usable = [m for m in ordered if _exhausted_until.get(m, 0.0) <= now]
    # If every one is marked spent, try them anyway rather than refusing
    # outright: a cooldown is a guess and the allowance may have reset.
    return usable or ordered


#: Longest we will wait out a rate limit before giving the reader something.
#: Generous because the streaming path shows a status line while it waits —
#: the reader sees "just a moment" rather than a frozen screen — and a
#: real answer twenty seconds late beats canned text immediately.
#: Groq's free tier allows 8,000 tokens a minute and a reading with chart data
#: attached is most of that, so a second question inside the same minute is
#: refused with a 429 that says exactly how long to wait. Waiting is far better
#: than what used to happen — the canned fallback was served instead, so the
#: reader got a generic chart dump in place of an answer to their question.
MAX_RATE_LIMIT_WAIT = 22.0

#: Never retry sooner than this, whatever the reset header says.
MIN_RATE_LIMIT_WAIT = 3.0

#: And never more than this many times, so a reader is not kept waiting
#: through a queue of one-second retries that were never going to succeed.
MAX_RATE_LIMIT_RETRIES = 3

#: "Please try again in 8.6025s"
_RETRY_AFTER = re.compile(r"try again in ([0-9.]+)\s*s", re.IGNORECASE)


def _retry_delay(response: httpx.Response) -> float | None:
    """How long Groq says to wait, or None if it is not a wait-and-retry."""
    if response.status_code != 429:
        return None
    header = response.headers.get("retry-after")
    if header:
        try:
            return float(header)
        except ValueError:
            pass
    match = _RETRY_AFTER.search(response.text or "")
    if match:
        return float(match.group(1))
    return 1.0


async def _post_groq(
    client: httpx.AsyncClient, headers: dict[str, str], payload: dict[str, Any]
) -> httpx.Response:
    """POST to Groq, handling both kinds of limit.

    A per-minute limit is a pause, so it is waited out. A per-day limit is not
    — the allowance does not come back today, and waiting only delays the same
    refusal. Each model has its own daily bucket, so the request moves to the
    next model instead. That is the difference between the assistant going
    quiet for the rest of the day and it carrying on.
    """
    attempted: list[str] = []
    for model in _available_models(payload.get("model") or MODEL_CHAIN[0]):
        attempted.append(model)
        body = dict(payload)
        body["model"] = model
        # `reasoning_effort` is a gpt-oss parameter; other models reject it.
        body.pop("reasoning_effort", None)
        body.update(_reasoning(model))

        response = await client.post(GROQ_CHAT_URL, headers=headers, json=body)

        if response.status_code == 429:
            text = response.text
            if _is_daily_limit(text):
                _mark_exhausted(model)
                continue
            delay = _reset_seconds(response) or _retry_delay(response)
            if delay is not None and delay <= MAX_RATE_LIMIT_WAIT:
                logger.info("Rate limited on {}; waiting {:.1f}s", model, delay)
                await asyncio.sleep(delay + 0.3)
                response = await client.post(GROQ_CHAT_URL, headers=headers, json=body)
                if response.status_code == 429 and _is_daily_limit(response.text):
                    _mark_exhausted(model)
                    continue

        if response.status_code in (400, 404):
            # Not this model's parameters, or not this model. Try the next.
            logger.warning(
                "{} refused the request ({}); trying the next model",
                model,
                response.status_code,
            )
            continue

        if attempted[0] != model:
            logger.info("Answered with {} after {} was unavailable", model, attempted[0])
        return response

    logger.error("Every model refused: {}", ", ".join(attempted))
    return response


# ---------------------------------------------------------------------------
# Naming things for the model
# ---------------------------------------------------------------------------
#: The chart engine speaks in numbers — `d1_asc_sign` is an int from 1 to 12,
#: and every planet carries a `sign_num` rather than a sign. Handed those raw,
#: the model printed what it was given: a reading that opened with
#: "জন্ম লগ্ন: 11", which means nothing to a reader, and English planet names
#: scattered through Bengali prose.
#:
#: So the numbers are resolved to names, in the language being answered in,
#: before the model ever sees them. An interpreter can only be as accurate as
#: the chart it is handed.


def _narrative(english: str, bengali: str, hindi: str | None, language: str) -> str:
    """Pick the prose the reader can actually read.

    The engine writes its verdicts in three languages. Handing a Tamil or
    Gujarati reader the Bengali one does not merely waste tokens: the model
    reads it as the house style and answers with Bengali words mixed into
    Tamil. English is the fallback because every one of these readers is more
    likely to parse it than a script they do not use.
    """
    if language == "bn":
        return bengali or english
    if language == "hi":
        return hindi or english or bengali
    return english or bengali


def _not_yet_over(end_date: str) -> bool:
    """Whether a dasha period runs past today.

    The engine formats dates as DD-MM-YYYY. Comparing those as strings is
    meaningless — "14-04-2028" sorts below "31-10-2026" — so they are parsed.
    An unparseable date is kept rather than dropped: showing one period too
    many is better than silently losing the one the reader asked about.
    """
    from datetime import date, datetime

    try:
        return datetime.strptime(end_date, "%d-%m-%Y").date() >= date.today()
    except (ValueError, TypeError):
        return True


def _sign_name(sign_num: Any, language: str = "bn") -> str | None:
    """Name of a 1-12 rashi number, in the reader's language."""
    try:
        index = int(sign_num) - 1  # RASHI_TRANSLATIONS is keyed 0-11
    except (TypeError, ValueError):
        return None
    entry = RASHI_TRANSLATIONS.get(index)
    if not entry:
        return None
    chosen = entry.get(language) or entry.get("en") or {}
    return chosen.get("name")


def _planet_name(name: str | None, language: str = "bn") -> str | None:
    """Localised planet name, falling back to the English the engine uses."""
    if not name:
        return None
    return PLANET_NAMES_LOCALIZED.get(name, {}).get(language) or name


def _named(english: str | None, language: str) -> str | None:
    """"Jupiter" -> "বৃহস্পতি (Jupiter)", so the reading reads naturally but the
    English stays available for anyone checking the figures."""
    local = _planet_name(english, language)
    if not local or local == english:
        return english
    return f"{local} ({english})"


def _lang_code(language: str) -> str:
    return language if language in {"en", "bn", "hi"} else "en"


def _resolve_birth_location_and_tz(
    place: str | None,
    lat: Any,
    lon: Any,
    tz: Any,
    *,
    day: int,
    month: int,
    year: int,
    hour: int,
    minute: int,
) -> tuple[str, float, float, float]:
    """Resolves coordinates from offline gazetteer and exact historical/DST timezone."""
    place_str = (place or "").strip() or "Kolkata"
    lat_val = float(lat) if lat not in (None, "", 0, 0.0) else None
    lon_val = float(lon) if lon not in (None, "", 0, 0.0) else None

    if (lat_val is None or lon_val is None) and place_str.lower() != "kolkata":
        try:
            from app.services.astrology import geocoder

            city_raw, cc_hint, reg_hint = geocoder._parse_query(place_str)
            city_norm = geocoder._normalize_text(city_raw)
            curated = geocoder._match_curated(place_str, city_norm, cc_hint, reg_hint)
            hits = curated or geocoder._search_offline_gazetteer(city_norm, cc_hint, reg_hint)
            if hits:
                top = hits[0]
                lat_val = float(top["latitude"])
                lon_val = float(top["longitude"])
                place_str = str(top.get("display_name") or place_str)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Offline geocode fallback for {!r}: {}", place_str, exc)

    if lat_val is None or lon_val is None:
        lat_val = 22.5726
        lon_val = 88.3639

    if tz not in (None, ""):
        try:
            return place_str, lat_val, lon_val, float(tz)
        except (TypeError, ValueError):
            pass

    tz_res = resolve_timezone(
        year=year,
        month=month,
        day=day,
        hour=hour,
        minute=minute,
        latitude=lat_val,
        longitude=lon_val,
    )
    return place_str, lat_val, lon_val, float(tz_res.offset_hours)


async def _execute_local_tool(
    func_name: str,
    arguments: dict[str, Any],
    language: str = "bn",
    user_id: Any = None,
    user_birth_details: dict[str, Any] | None = None,
) -> tuple[str, list[dict[str, str]]]:
    """Executes local astrology calculations or RAG knowledge search and returns (result_json, citations)."""
    tool_citations: list[dict[str, str]] = []
    norm_lang = _lang_code(language)
    try:
        if func_name in feature_tools.FEATURE_TOOL_NAMES:
            return await feature_tools.execute(func_name, arguments, language, user_birth_details)
        if func_name == "calculate_kundli_tool":
            day = int(arguments["day"])
            month = int(arguments["month"])
            year = int(arguments["year"])
            hour = int(arguments.get("hour", 12))
            minute = int(arguments.get("minute", 0))
            place_str, lat_val, lon_val, tz_val = _resolve_birth_location_and_tz(
                arguments.get("place"),
                arguments.get("lat"),
                arguments.get("lon"),
                arguments.get("timezone"),
                day=day,
                month=month,
                year=year,
                hour=hour,
                minute=minute,
            )
            req = KundliCalculateRequest(
                name=arguments.get("name") or "User",
                gender=arguments.get("gender") or "male",
                day=day,
                month=month,
                year=year,
                hour=hour,
                minute=minute,
                # Hours here are always 0-23. Without this the schema's "PM"
                # default turned a 10:30 birth into 22:30 and a wrong lagna.
                period="24H",
                latitude=lat_val,
                longitude=lon_val,
                timezone=tz_val,
                place=place_str,
            )
            resp = calculate_kundli(req)

            dig_map = {d.planet: d for d in (resp.planetary_dignities or [])}
            planets_out: list[dict[str, Any]] = []
            for p in resp.d1_planets:
                entry: dict[str, Any] = {
                    "name": _named(p.name, language),
                    "sign": _sign_name(p.sign_num, language) or p.sign_num,
                    "house": p.house_num,
                    "deg": p.degree,
                }
                if p.d9_sign_num:
                    entry["d9_sign"] = _sign_name(p.d9_sign_num, language) or p.d9_sign_num
                if p.is_retrograde:
                    entry["retro"] = True
                dig = dig_map.get(p.name)
                if dig:
                    if dig.dignity in {"Exalted", "Debilitated", "Own Sign", "Moolatrikona"}:
                        entry["dignity"] = _narrative(dig.dignity, dig.dignity_bn, dig.dignity_hi, norm_lang)
                    if dig.is_combust:
                        entry["combust"] = True
                    if dig.neechabhanga:
                        entry["neechabhanga"] = True
                planets_out.append(entry)

            lagna_nak = (
                f"{resp.planets_table[0].nakshatra} (Sub-Lord: {resp.planets_table[0].sub_lord})"
                if resp.planets_table
                else None
            )

            summary = {
                # Names, not numbers. See `_sign_name`: the engine returns
                # `d1_asc_sign` as an int, and the model used to print it.
                "ascendant_sign": _sign_name(resp.d1_asc_sign, language)
                or resp.d1_asc_sign,
                "d9_asc_sign": _sign_name(resp.d9_asc_sign, language)
                or resp.d9_asc_sign,
                "lagna_nakshatra": lagna_nak,
                "moon_sign": resp.planetary_info.rasi,
                "moon_nakshatra": resp.planetary_info.nakshatra,
                "timezone_offset": tz_val,
                "place": place_str,
                # The dates matter as much as the lords.
                "current_dasha": (
                    {
                        "mahadasha": _named(resp.current_dasha.mahadasha_lord, language),
                        "antardasha": _named(resp.current_dasha.antardasha_lord, language),
                        "runs_from": resp.current_dasha.start_date,
                        "runs_until": resp.current_dasha.end_date,
                        "verdict": _narrative(
                            resp.current_dasha.verdict,
                            resp.current_dasha.verdict_bn,
                            resp.current_dasha.verdict_hi,
                            language,
                        ),
                        "guidance": _narrative(
                            resp.current_dasha.guidance,
                            resp.current_dasha.guidance_bn,
                            resp.current_dasha.guidance_hi,
                            language,
                        ),
                    }
                    if resp.current_dasha
                    else None
                ),
                "planets": planets_out,
                "yogas": [y.name for y in resp.active_yogas_details] + [y.name for y in resp.extended_yogas if y.is_present],
                "doshas": [d.dosha_name for d in resp.doshas_analysis if d.is_present],
                "remedies": (
                    {
                        "life_stone": resp.remedies.life_stone.stone_name,
                        "lucky_stone": resp.remedies.lucky_stone.stone_name,
                        "rudraksha": _narrative(
                            resp.remedies.rudraksha_recommendation,
                            resp.remedies.rudraksha_recommendation_bn,
                            resp.remedies.rudraksha_recommendation_hi,
                            language,
                        ),
                        "ishta_devata": _narrative(
                            resp.remedies.ishta_devata,
                            resp.remedies.ishta_devata_bn,
                            resp.remedies.ishta_devata_hi,
                            language,
                        ),
                    }
                    if resp.remedies
                    else None
                ),
                "siddh_sutras": (
                    resp.siddh_sutras.model_dump()
                    if getattr(resp, "siddh_sutras", None)
                    else None
                ),
            }
            if getattr(resp, "dashas_grid", None):
                dasha_cards = resp.dashas_grid
                cur_idx = next((i for i, d in enumerate(dasha_cards) if d.is_current), 0)
                window = dasha_cards[max(0, cur_idx - 1) : cur_idx + 4]
                summary["dashas_timeline"] = [
                    {
                        "mahadasha": _named(d.lord, language),
                        "start": d.start_date,
                        "end": d.end_date,
                        "is_current": bool(d.is_current),
                        **({"antardashas": [
                            {"lord": _named(ad.lord, language), "start": ad.start_date, "end": ad.end_date, "is_current": bool(ad.is_current)}
                            for ad in (d.antardashas or [])[:9]
                        ]} if d.is_current else {}),
                    }
                    for d in window
                ]
            if getattr(resp, "ashtakavarga", None) and resp.ashtakavarga.sav:
                sav_vals = list(resp.ashtakavarga.sav)
                ranked_h = sorted(range(1, len(sav_vals) + 1), key=lambda h: sav_vals[h - 1], reverse=True)
                summary["ashtakavarga_sav"] = {
                    "sav_by_house": sav_vals,
                    "total_bindus": resp.ashtakavarga.total_sav_bindus,
                    "strongest_houses": ranked_h[:3],
                    "weakest_houses": ranked_h[-3:],
                }
            house_rows = [r for r in (resp.houses_table or []) if str(r.name).lower().startswith("house ")]
            if house_rows:
                summary["kp_cusps_sublords"] = [
                    {
                        "cusp": r.name,
                        "sign": _sign_name(r.sign, language) or r.sign,
                        "star_lord": _named(r.nakshatra_lord, language),
                        "sub_lord": _named(r.sub_lord, language),
                    }
                    for r in house_rows[:12]
                ]
            if getattr(resp, "jaimini_summary", None):
                jm = resp.jaimini_summary
                summary["jaimini"] = {
                    k: jm[k]
                    for k in ("atmakaraka", "amatyakaraka", "darakaraka", "chara_karakas", "chara_dasha", "yogini_dasha")
                    if k in jm
                }
            try:
                from app.services.astrology.gochar import positions_at
                from app.services.astrology.siddh_sutras import evaluate_lagna_gochar_overlays

                live_pos = positions_at(datetime.now(timezone.utc), ayanamsa=req.ayanamsa)
                live_overlays = evaluate_lagna_gochar_overlays(
                    d1_planets=resp.d1_planets,
                    transit_positions=live_pos,
                    gender=req.gender,
                    language=norm_lang,
                )
                # Only the strong links and the events, to keep the prompt small.
                summary["live_lagna_gochar"] = {
                    "overlays": [
                        {k: ov[k] for k in ("transit_planet", "natal_planet", "relation", "effect")}
                        for ov in live_overlays["all_overlays"]
                        if ov["strength"] == "strong"
                    ],
                    "event_triggers": live_overlays["event_triggers"],
                }
            except Exception:
                pass
            tool_citations.append({
                "source": _narrative(
                    "Vedic Birth Chart (NASA JPL ephemeris)",
                    "বৈদিক জন্মকুণ্ডলী বিচার",
                    "वैदिक जन्मकुंडली विचार",
                    norm_lang,
                ),
                "category": "kundli",
                "snippet": _narrative(
                    f"Ascendant: {summary['ascendant_sign']}, Moon: {resp.planetary_info.rasi}, Nakshatra: {resp.planetary_info.nakshatra} (Lahiri UTC{tz_val:+.2f}).",
                    f"লগ্ন: {summary['ascendant_sign']}, চন্দ্র রাশি: {resp.planetary_info.rasi}, নক্ষত্র: {resp.planetary_info.nakshatra}। লাহিড়ী অয়নাংশ গণনা সম্পন্ন।",
                    f"लग्न: {summary['ascendant_sign']}, चंद्र राशि: {resp.planetary_info.rasi}, नक्षत्र: {resp.planetary_info.nakshatra}। लाहिड़ी अयनांश गणना पूर्ण।",
                    norm_lang,
                ),
            })
            return json.dumps(summary, ensure_ascii=False, default=str), tool_citations

        elif func_name == "get_daily_horoscope_tool":
            r_idx = int(arguments["rashi_index"])
            n_idx = arguments.get("nakshatra_index")
            h_req = DailyHoroscopeRequest(
                birth_rashi_index=r_idx,
                birth_nakshatra_index=int(n_idx) if n_idx is not None else None,
                language=norm_lang,
            )
            h_resp = calculate_daily_horoscope(h_req)
            horo = h_resp.signs[r_idx] if 0 <= r_idx < len(h_resp.signs) else h_resp.signs[0]
            now_ist_tool = datetime.now(timezone(timedelta(hours=5, minutes=30)))
            active_hora = (
                (
                    h_resp.panchang.horas[0].planet_bn
                    if norm_lang == "bn"
                    else getattr(h_resp.panchang.horas[0], "planet", None) or h_resp.panchang.horas[0].planet_bn
                )
                if h_resp.panchang.horas
                else None
            )
            summary = {
                "date": now_ist_tool.strftime("%Y-%m-%d"),
                "sign_name": horo.sign_name,
                "sign_name_sanskrit": horo.sign_name_sanskrit,
                "overall_score": horo.overall_score,
                "lucky_color": horo.lucky_color,
                "lucky_number": horo.lucky_number,
                "is_chandrashtama": horo.is_chandrashtama,
                "sade_sati": horo.sade_sati_status,
                "beej_mantra": horo.beej_mantra,
                "remedy": horo.remedy,
                "current_active_hora": active_hora,
            }
            tool_citations.append({
                "source": _narrative(
                    f"Daily Transit & Hora ({horo.sign_name})",
                    f"দৈনিক গোচর ও হোরা ক্যালকুলেটর ({horo.sign_name})",
                    f"दैनिक गोचर व होरा ({horo.sign_name})",
                    norm_lang,
                ),
                "category": "transit",
                "snippet": _narrative(
                    f"Today's score: {horo.overall_score}/100, Lucky color: {horo.lucky_color}, Lucky number: {horo.lucky_number}.",
                    f"আজকের শুভ স্কোর: {horo.overall_score}/১০০, লাকি রঙ: {horo.lucky_color}, শুভ সংখ্যা: {horo.lucky_number}।",
                    f"आज का स्कोर: {horo.overall_score}/100, शुभ रंग: {horo.lucky_color}, शुभ अंक: {horo.lucky_number}।",
                    norm_lang,
                ),
            })
            return json.dumps(summary, ensure_ascii=False), tool_citations

        elif func_name == "calculate_numerology_tool":
            name = arguments.get("name", "User")
            day = int(arguments.get("day", 1))
            month = int(arguments.get("month", 1))
            year = int(arguments.get("year", 2000))
            mob = arguments.get("mobile_number")
            dob_str = f"{year:04d}-{month:02d}-{day:02d}"

            full_res = calculate_full_numerology(
                full_name=name,
                birth_date_str=dob_str,
                gender="male",
                mobile_number=mob,
                language=norm_lang,
            )
            vedic_report = full_res.vedic_numerology
            def _fld(obj: Any, key: str, default: Any = None) -> Any:
                return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)
            vedic_missing = [int(_fld(m, "digit", 0)) for m in (vedic_report.missing_numbers if vedic_report else []) if _fld(m, "digit", None) is not None]
            active_vedic_yogas = [
                _fld(m, f"name_{norm_lang}") or _fld(m, "name_en")
                for m in (vedic_report.yogas if vedic_report else [])
                if _fld(m, "is_active")
            ]

            summary = {
                "mulank": full_res.mulank.number,
                "mulank_planet": full_res.mulank.planet,
                "mulank_gemstone": full_res.mulank.gemstone,
                "bhagyank": full_res.bhagyank.number,
                "bhagyank_planet": full_res.bhagyank.planet,
                "kua_number": full_res.kua_number,
                "personal_year": full_res.year_prediction_number,
                "personal_year_summary": full_res.year_prediction_summary,
                "name_compound_total": full_res.name_analysis.compound_number,
                "name_number": full_res.name_analysis.single_number,
                "name_eligibility": full_res.name_analysis.name_number_eligibility,
                "name_components": full_res.name_analysis.component_breakdown,
                "vedic_grid_missing": vedic_missing,
                "active_vedic_yogas": active_vedic_yogas,
                "dasha_timeline": [d.model_dump() for d in full_res.dasha_timeline],
                "active_dasha_insight": full_res.active_dasha_insight,
                "mobile_analysis": (
                    {
                        "total_sum": full_res.mobile_analysis.total_sum,
                        "single_digit": full_res.mobile_analysis.single_digit,
                        "benefic_pairs": [p.pair for p in full_res.mobile_analysis.conjunction_pairs if p.category == "Good"],
                        "malefic_pairs": [p.pair for p in full_res.mobile_analysis.conjunction_pairs if p.category == "Malefic"],
                        "warnings_avoid": full_res.mobile_analysis.warnings_avoid,
                        "fourth_aspects": full_res.mobile_analysis.fourth_aspects,
                        "charging_direction": full_res.mobile_analysis.charging_direction,
                        "lucky_pins": full_res.mobile_analysis.lucky_pins,
                        "dob_compensation": full_res.mobile_analysis.missing_dob_compensation,
                        "verdict": full_res.mobile_analysis.overall_verdict,
                    }
                    if full_res.mobile_analysis
                    else None
                ),
            }
            tool_citations.append({
                "source": _narrative(
                    f"Chaldean & Vedic Numerology (Driver {full_res.mulank.number} • Destiny {full_res.bhagyank.number})",
                    f"চ্যালডিয়ান ও বৈদিক সংখ্যাতত্ত্ব (মূলাঙ্ক {full_res.mulank.number} • ভাগ্যাঙ্ক {full_res.bhagyank.number})",
                    f"कैल्डियन व वैदिक अंकज्योतिष (मूलांक {full_res.mulank.number} • भाग्यांक {full_res.bhagyank.number})",
                    norm_lang,
                ),
                "category": "numerology",
                "snippet": _narrative(
                    f"Driver: {full_res.mulank.planet}, Destiny: {full_res.bhagyank.planet}, Name Compound: {full_res.name_analysis.compound_number}, Personal Year: {full_res.year_prediction_number}.",
                    f"মূলাঙ্ক: {full_res.mulank.planet}, ভাগ্যাঙ্ক: {full_res.bhagyank.planet}, নাম কম্পাউন্ড: {full_res.name_analysis.compound_number}, বর্ষ সংখ্যা: {full_res.year_prediction_number}।",
                    f"मूलांक: {full_res.mulank.planet}, भाग्यांक: {full_res.bhagyank.planet}, नाम कम्पाउंड: {full_res.name_analysis.compound_number}, व्यक्तिगत वर्ष: {full_res.year_prediction_number}।",
                    norm_lang,
                ),
            })
            return json.dumps(summary, ensure_ascii=False), tool_citations

        elif func_name == "calculate_matchmaking_tool":
            b_hour = int(arguments.get("boy_hour", 12))
            b_min = int(arguments.get("boy_minute", 0))
            b_day = int(arguments["boy_day"])
            b_month = int(arguments["boy_month"])
            b_year = int(arguments["boy_year"])
            b_place, b_lat, b_lon, b_tz = _resolve_birth_location_and_tz(
                arguments.get("boy_place"),
                arguments.get("boy_lat"),
                arguments.get("boy_lon"),
                arguments.get("boy_timezone"),
                day=b_day,
                month=b_month,
                year=b_year,
                hour=b_hour,
                minute=b_min,
            )

            g_hour = int(arguments.get("girl_hour", 12))
            g_min = int(arguments.get("girl_minute", 0))
            g_day = int(arguments["girl_day"])
            g_month = int(arguments["girl_month"])
            g_year = int(arguments["girl_year"])
            g_place, g_lat, g_lon, g_tz = _resolve_birth_location_and_tz(
                arguments.get("girl_place"),
                arguments.get("girl_lat"),
                arguments.get("girl_lon"),
                arguments.get("girl_timezone"),
                day=g_day,
                month=g_month,
                year=g_year,
                hour=g_hour,
                minute=g_min,
            )

            m_req = KundliMatchingRequest(
                groom=KundliMatchingPersonInput(
                    name=arguments.get("boy_name") or "Boy",
                    day=b_day,
                    month=b_month,
                    year=b_year,
                    hour=b_hour,
                    minute=b_min,
                    second=0,
                    period="AM" if b_hour < 12 else "PM",
                    place=b_place,
                    latitude=b_lat,
                    longitude=b_lon,
                    timezone=b_tz,
                ),
                bride=KundliMatchingPersonInput(
                    name=arguments.get("girl_name") or "Girl",
                    day=g_day,
                    month=g_month,
                    year=g_year,
                    hour=g_hour,
                    minute=g_min,
                    second=0,
                    period="AM" if g_hour < 12 else "PM",
                    place=g_place,
                    latitude=g_lat,
                    longitude=g_lon,
                    timezone=g_tz,
                ),
                language=norm_lang,
            )
            match_resp = calculate_kundli_matching(m_req)
            match_pct = round((match_resp.total_received / max(1.0, match_resp.total_out_of)) * 100.0, 1)
            m_summary: dict[str, Any] = {
                "total_score": match_resp.total_received,
                "max_score": match_resp.total_out_of,
                "percentage": match_pct,
                "verdict": match_resp.verdict,
                "marital_harmony": match_resp.forecast.marital_harmony_verdict if match_resp.forecast else None,
                "financial_prosperity": match_resp.forecast.financial_prosperity_verdict if match_resp.forecast else None,
            }
            tool_citations.append({
                "source": _narrative(
                    "36-Guna Ashtakoot Matchmaking Engine",
                    "৩৬ গুণ অষ্টকূট বিবাহ মেলাক এনজিন",
                    "36 गुण अष्टकूट कुंडली मिलान",
                    norm_lang,
                ),
                "category": "matchmaking",
                "snippet": _narrative(
                    f"Score: {match_resp.total_received}/{match_resp.total_out_of} ({match_pct}%) — {match_resp.verdict}",
                    f"প্রাপ্ত গুণ: {match_resp.total_received}/{match_resp.total_out_of} ({match_pct}%) — {match_resp.verdict}",
                    f"प्राप्त गुण: {match_resp.total_received}/{match_resp.total_out_of} ({match_pct}%) — {match_resp.verdict}",
                    norm_lang,
                ),
            })
            return json.dumps(m_summary, ensure_ascii=False), tool_citations

        elif func_name == "find_astrologer_tool":
            from app.schemas.astrologer import AstrologerFilters
            from app.services import astrologer as astrologer_service

            # Online only, and presence is re-judged against the clock inside
            # the service: an astrologer whose panel closed without a clean
            # disconnect still has is_online set in MongoDB, and offering
            # someone a consultation with a person who is not there is worse
            # than offering nothing.
            page = await astrologer_service.list_public(
                AstrologerFilters(online_only=True, skill=None), page=1, limit=5
            )
            listed = []
            for a in page.items:
                rate = (a.rates.chat_coins_per_minute if a.rates else None) or 0
                listed.append({
                    "name": a.display_name,
                    "profile": f"/astrologers/{a.slug or a.id}",
                    "speciality": a.tagline or "",
                    "skills": [str(sk) for sk in (a.skills or [])][:3],
                    "languages": (a.languages or [])[:3],
                    "experience_years": a.experience_years,
                    "rating": round(a.rating.average, 2) if a.rating else None,
                    "chat_coins_per_minute": rate,
                    "takes_calls": "call" in [str(m) for m in (a.modes_enabled or [])],
                })

            payload = {"online_now": listed, "count": len(listed)}
            if not listed:
                payload["note"] = (
                    "Nobody is online this minute. They can browse /astrologers "
                    "and book a time at /appointments."
                )
            tool_citations.append({
                "source": "Astra Astrology — astrologers online now",
                "category": "astrologers",
                "snippet": f"{len(listed)} astrologer(s) available.",
            })
            return json.dumps(payload, ensure_ascii=False), tool_citations

        elif func_name == "app_guide_tool":
            from app.services import settings as settings_service

            platform = None
            try:
                platform = await settings_service.get_settings()
            except Exception as exc:  # noqa: BLE001 - steps are useful without prices
                logger.warning("Could not read platform settings for the guide: {}", exc)

            # None means signed out, which is a different answer from zero
            # coins: one needs to sign in, the other needs to recharge.
            balance: int | None = None
            if user_id:
                try:
                    from app.services import wallet as wallet_service

                    wallet = await wallet_service.get_or_create_wallet(user_id)
                    balance = wallet.balance_coins
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Could not read the wallet for the guide: {}", exc)

            topic = (arguments.get("topic") or "").strip()
            feature = product_guide.find(topic) if topic else None
            if feature is None:
                guide_payload: dict[str, Any] = {
                    "features": product_guide.index(platform),
                    "wallet_balance_coins": balance,
                }
                if balance is None:
                    guide_payload["wallet"] = "not signed in"
            else:
                guide_payload = product_guide.describe(feature, platform, balance)

            tool_citations.append({
                "source": "Astra Astrology — how the app works",
                "category": "app_guide",
                "snippet": str(guide_payload.get("what_it_does", "Feature guide and wallet status.")),
            })
            return json.dumps(guide_payload, ensure_ascii=False), tool_citations

        elif func_name == "search_vedic_rules_tool":
            query = arguments.get("query", "")
            cat = arguments.get("category")
            results = await search_knowledge(query, cat, top_k=6)

            fallback_src = _narrative(
                "Classical Shastra Rule",
                "শাস্ত্রীয় বিধান",
                "शास्त्रीय विधान",
                norm_lang,
            )
            for doc in results:
                tool_citations.append({
                    "source": doc.get("title", fallback_src),
                    "category": doc.get("category", "shastra"),
                    "snippet": doc.get("content", "")[:180] + "...",
                })

            return json.dumps(results, ensure_ascii=False), tool_citations

        elif func_name == "draw_tarot_tool":
            from app.schemas.tarot import DailyTarotRequest, TarotDrawRequest
            from app.services.tarot.engine import (
                draw_tarot_spread,
                get_daily_tarot_card,
                resolve_birth_dict_cosmic_profile,
                resolve_user_cosmic_profile,
                summarize_tarot_reading_compact,
            )

            valid_cats = {"general", "love", "career", "finance", "health", "spiritual"}
            raw_cat = str(arguments.get("category") or "general").lower().strip()
            cat = raw_cat if raw_cat in valid_cats else "general"

            valid_spreads = {
                "daily_guidance",
                "past_present_future",
                "two_choices",
                "love_soulmate",
                "career_wealth",
                "celtic_cross",
            }
            raw_spread = str(arguments.get("spread_id") or "past_present_future").lower().strip()
            spread_id = raw_spread if raw_spread in valid_spreads else "past_present_future"

            moon_sign = arguments.get("user_moon_sign")
            dasha_lord = arguments.get("active_dasha_lord")
            if (not moon_sign or not dasha_lord) and user_birth_details:
                profile = resolve_birth_dict_cosmic_profile(user_birth_details)
                moon_sign = moon_sign or profile.get("moon_sign")
                dasha_lord = dasha_lord or profile.get("mahadasha")
            if (not moon_sign or not dasha_lord) and user_id:
                try:
                    from app.models.user import User

                    user_doc = await User.get(user_id)
                    if user_doc is not None:
                        profile = resolve_user_cosmic_profile(user_doc)
                        moon_sign = moon_sign or profile.get("moon_sign")
                        dasha_lord = dasha_lord or profile.get("mahadasha")
                except Exception:
                    pass

            tool_lang = norm_lang if norm_lang in ("en", "bn", "hi") else "en"
            is_daily = bool(arguments.get("daily"))
            if is_daily:
                resp = get_daily_tarot_card(
                    DailyTarotRequest(
                        category=cat,  # type: ignore[arg-type]
                        language=tool_lang,  # type: ignore[arg-type]
                        moon_sign=moon_sign,
                    )
                )
            else:
                resp = draw_tarot_spread(
                    TarotDrawRequest(
                        spread_id=spread_id,
                        category=cat,  # type: ignore[arg-type]
                        language=tool_lang,  # type: ignore[arg-type]
                        question=arguments.get("question"),
                        user_moon_sign=moon_sign,
                        active_dasha_lord=dasha_lord,
                    )
                )

            compact = summarize_tarot_reading_compact(resp)
            card_names = ", ".join(c["name"] for c in compact["cards"])
            tool_citations.append(
                {
                    "source": "DivinLink 78-Card Tarot & Deepali Canon",
                    "category": "tarot",
                    "snippet": f"{compact['spread_name']}: {card_names}",
                }
            )
            return json.dumps(compact, ensure_ascii=False), tool_citations

        elif func_name == "lookup_tarot_card_tool":
            from app.services.tarot.engine import (
                resolve_card_query,
                summarize_tarot_card_compact,
            )

            tool_lang = norm_lang if norm_lang in ("en", "bn", "hi") else "en"
            card_query = str(arguments.get("card_query") or "").strip()
            card = resolve_card_query(card_query, lang=tool_lang)
            if card is None:
                return json.dumps(
                    {
                        "error": f"No Tarot card matched '{card_query}'.",
                        "hint": "Use card name like 'The Fool', 'King of Wands', 'Eight of Swords', or ID like 'king_of_wands'.",
                    },
                    ensure_ascii=False,
                ), tool_citations
            compact = summarize_tarot_card_compact(card)
            tool_citations.append(
                {
                    "source": f"Tarot Canon — {card.name}",
                    "category": "tarot",
                    "snippet": f"{card.yes_no or ''} · {card.vedic_graha} · {card.one_liner or ''}".strip(" ·"),
                }
            )
            return json.dumps(compact, ensure_ascii=False), tool_citations

        elif func_name == "calculate_lal_kitab_tool":
            from app.schemas.astrology import LalKitabRequest
            from app.services.astrology import lal_kitab_engine

            bd = user_birth_details or {}
            day = int(arguments.get("day") or bd.get("day") or 0)
            month = int(arguments.get("month") or bd.get("month") or 0)
            year = int(arguments.get("year") or bd.get("year") or 0)
            if not (day and month and year):
                return json.dumps({"status": "missing_birth_details", "needed": ["day", "month", "year"]}), tool_citations
            hour = int(arguments.get("hour") if arguments.get("hour") is not None else bd.get("hour", 12))
            minute = int(arguments.get("minute") if arguments.get("minute") is not None else bd.get("minute", 0))
            place_str, lat_val, lon_val, tz_val = _resolve_birth_location_and_tz(
                arguments.get("place") or bd.get("place"),
                arguments.get("lat") if arguments.get("lat") is not None else bd.get("lat"),
                arguments.get("lon") if arguments.get("lon") is not None else bd.get("lon"),
                arguments.get("timezone") if arguments.get("timezone") is not None else bd.get("timezone"),
                day=day, month=month, year=year, hour=hour, minute=minute,
            )
            v_year = arguments.get("varshphal_year")
            lk_req = LalKitabRequest(
                name=arguments.get("name") or bd.get("name") or "User",
                day=day, month=month, year=year, hour=hour, minute=minute, period="24H",
                place=place_str, latitude=lat_val, longitude=lon_val, timezone=tz_val,
                varshphal_year=int(v_year) if v_year is not None else None,
                language=norm_lang,
            )
            report = lal_kitab_engine.build_report(lk_req)
            digest = lal_kitab_engine.summarize_for_ai(report, max_chars=2400)
            debts = [
                {"name": d.get("name"), "present": d.get("present"), "indication": d.get("indication"), "remedy": d.get("remedy")}
                for d in (report.get("debts") or []) if isinstance(d, dict) and d.get("present")
            ]
            out = {
                "varshphal_year": report.get("varshphal_year"),
                "chart_kind": report.get("chart_kind"),
                "debts": debts,
                "digest": digest,
            }
            tool_citations.append({
                "source": _narrative("Lal Kitab & Varshphal Engine", "লাল কিতাব ও বর্ষফল বিচার", "लाल किताब व वर्षफल विचार", norm_lang),
                "category": "lal_kitab",
                "snippet": digest[:180],
            })
            return json.dumps(out, ensure_ascii=False), tool_citations

        elif func_name == "calculate_gochar_tool":
            from app.schemas.astrology import GocharCalculateRequest
            from app.services.astrology.gochar import calculate_gochar_report, calculate_live_gochar

            bd = user_birth_details or {}
            rashi_arg = arguments.get("rashi")
            day = arguments.get("day") or bd.get("day")
            month = arguments.get("month") or bd.get("month")
            year = arguments.get("year") or bd.get("year")
            if day and month and year and not rashi_arg:
                d_i, m_i, y_i = int(day), int(month), int(year)
                h_i = int(arguments.get("hour") if arguments.get("hour") is not None else bd.get("hour", 12))
                min_i = int(arguments.get("minute") if arguments.get("minute") is not None else bd.get("minute", 0))
                place_str, lat_val, lon_val, tz_val = _resolve_birth_location_and_tz(
                    arguments.get("place") or bd.get("place"),
                    arguments.get("lat") if arguments.get("lat") is not None else bd.get("lat"),
                    arguments.get("lon") if arguments.get("lon") is not None else bd.get("lon"),
                    arguments.get("timezone") if arguments.get("timezone") is not None else bd.get("timezone"),
                    day=d_i, month=m_i, year=y_i, hour=h_i, minute=min_i,
                )
                g_req = GocharCalculateRequest(
                    name=bd.get("name") or "User", gender=bd.get("gender") or "male",
                    day=d_i, month=m_i, year=y_i, hour=h_i, minute=min_i,
                    latitude=lat_val, longitude=lon_val, timezone=tz_val, place=place_str,
                    transit_date=arguments.get("transit_date"), ingress_days=180, language=norm_lang,
                )
                g_res = calculate_gochar_report(g_req)
                out = {
                    "mode": "natal_personalized",
                    "local_at": g_res.local_at,
                    "natal_asc": _narrative(g_res.natal_asc_name, g_res.natal_asc_name_bn, g_res.natal_asc_name_hi, norm_lang),
                    "natal_moon": _narrative(g_res.natal_moon_name, g_res.natal_moon_name_bn, g_res.natal_moon_name_hi, norm_lang),
                    "overall_score": g_res.overall_score,
                    "counts": {"favourable": g_res.favourable_count, "obstructed": g_res.obstructed_count, "unfavourable": g_res.unfavourable_count},
                    "sarvashtakavarga": g_res.sarvashtakavarga,
                    "saturn_status": g_res.saturn_status.model_dump() if g_res.saturn_status else None,
                    "saturn_periods": {k: [s.model_dump() for s in v[:4]] for k, v in (g_res.saturn_periods or {}).items()},
                    "tara_bala": g_res.tara_bala.model_dump() if g_res.tara_bala else None,
                    "dasha_gochar_synergy": g_res.dasha_gochar_synergy.model_dump() if g_res.dasha_gochar_synergy else None,
                    "planets": [
                        {
                            "name": _narrative(p.name, p.name_bn, p.name_hi, norm_lang),
                            "sign": _narrative(p.sign, p.sign_bn, p.sign_hi, norm_lang),
                            "house_from_moon": p.house_from_moon,
                            "house_from_lagna": p.house_from_lagna,
                            "result": p.result,
                            "vedha_by": p.vedha_by_local or p.vedha_by,
                            "bav_bindus": p.bav_bindus,
                            "retro": p.is_retrograde,
                            "combust": getattr(p, "is_combust", False),
                        }
                        for p in g_res.planets
                    ],
                    "ingresses": [
                        {
                            "planet": _narrative(i.planet, i.planet_bn, i.planet_hi, norm_lang),
                            "to_sign": _narrative(i.to_sign_name, i.to_sign_bn, i.to_sign_hi, norm_lang),
                            "date": i.local_date,
                            "murti": _narrative(i.murti, i.murti_bn, i.murti_hi, norm_lang),
                        }
                        for i in (g_res.ingresses or [])[:8]
                    ],
                    "event_triggers": [e.model_dump() for e in (g_res.event_triggers or [])[:6]],
                    "bnn_insights": [b.model_dump() for b in (g_res.bnn_insights or [])[:4]],
                    "remedies": [r.model_dump() for r in (g_res.remedies or [])[:5]],
                    "summary": _narrative(g_res.summary_en, g_res.summary_bn, g_res.summary_hi, norm_lang),
                }
                snippet_txt = out["summary"][:180]
            else:
                live = calculate_live_gochar(
                    transit_date=arguments.get("transit_date"),
                    rashi=int(rashi_arg) if rashi_arg is not None else None,
                    birth_nakshatra=int(arguments["birth_nakshatra"]) if arguments.get("birth_nakshatra") is not None else None,
                    language=norm_lang,
                )
                out = {
                    "mode": "live_sky",
                    "local_at": live.local_at,
                    "saturn_status": live.saturn_status.model_dump() if live.saturn_status else None,
                    "saturn_periods": {k: [s.model_dump() for s in v[:4]] for k, v in (live.saturn_periods or {}).items()},
                    "tara_bala": live.tara_bala.model_dump() if live.tara_bala else None,
                    "planets": [
                        {
                            "name": _narrative(p.name, p.name_bn, p.name_hi, norm_lang),
                            "sign": _narrative(p.sign, p.sign_bn, p.sign_hi, norm_lang),
                            "dms": p.dms_in_sign,
                            "nakshatra": p.nakshatra,
                            "retro": p.is_retrograde,
                            "combust": p.is_combust,
                            "house_from_rashi": p.house_from_rashi,
                            "result": p.result,
                            "vedha_by": p.vedha_by_local or p.vedha_by,
                            "murti": _narrative(p.murti, p.murti_bn, p.murti_hi, norm_lang),
                        }
                        for p in live.planets
                    ],
                    "ingresses": [
                        {
                            "planet": _narrative(i.planet, i.planet_bn, i.planet_hi, norm_lang),
                            "to_sign": _narrative(i.to_sign_name, i.to_sign_bn, i.to_sign_hi, norm_lang),
                            "date": i.local_date,
                        }
                        for i in (live.ingresses or [])[:8]
                    ],
                    "remedies": [r.model_dump() for r in (live.remedies or [])[:5]],
                }
                snippet_txt = f"Gochar @ {live.local_at}: {len(live.planets)} planets evaluated"
            tool_citations.append({
                "source": _narrative("Gochar & Sade Sati Transit Engine", "গোচর ও সাড়েসাতি বিচার", "गोचर व साढ़ेसाती विचार", norm_lang),
                "category": "gochar",
                "snippet": snippet_txt,
            })
            return json.dumps(out, ensure_ascii=False), tool_citations

        elif func_name == "calculate_panchang_muhurat_tool":
            from app.schemas.astrology import MuhuratRequest
            from app.services.astrology.festival_calculator import calculate_festivals_for_year
            from app.services.astrology.muhurat_engine import calculate_muhurat_report

            bd = user_birth_details or {}
            now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
            target_str = (arguments.get("date") or "").strip() or now_ist.strftime("%Y-%m-%d")
            try:
                target_dt = datetime.strptime(target_str, "%Y-%m-%d").date()
            except ValueError:
                target_dt = now_ist.date()
                target_str = target_dt.strftime("%Y-%m-%d")
            place_str, lat_val, lon_val, tz_val = _resolve_birth_location_and_tz(
                arguments.get("place") or bd.get("place") or "Kolkata, India",
                arguments.get("lat") if arguments.get("lat") is not None else bd.get("lat"),
                arguments.get("lon") if arguments.get("lon") is not None else bd.get("lon"),
                arguments.get("timezone") if arguments.get("timezone") is not None else bd.get("timezone", 5.5),
                day=target_dt.day, month=target_dt.month, year=target_dt.year, hour=6, minute=0,
            )
            m_req = MuhuratRequest(date=target_str, latitude=lat_val, longitude=lon_val, timezone=tz_val, language=norm_lang)
            m_res = calculate_muhurat_report(m_req)
            f_query = str(arguments.get("festival_query") or "").strip().lower()
            festivals = calculate_festivals_for_year(
                target_dt.year, ref_date=target_dt, latitude=lat_val, longitude=lon_val, include_minor=True
            )
            matched_fests = []
            for f in festivals:
                f_date_str = str(f.date)
                f_names = f.name if isinstance(f.name, dict) else {"en": str(f.name)}
                f_name_loc = f_names.get(norm_lang) or f_names.get("en") or ""
                title_blob = f"{f_names.get('en', '')} {f_names.get('bn', '')} {f_names.get('hi', '')} {f.category}".lower()
                f_parana = f.parana.get(norm_lang) or f.parana.get("en") or "" if isinstance(f.parana, dict) else ""
                f_muhurat = f.muhurat.get(norm_lang) or f.muhurat.get("en") or "" if isinstance(f.muhurat, dict) else ""
                if (f_query and any(tok in title_blob for tok in f_query.split())) or (not f_query and f_date_str >= target_str):
                    matched_fests.append({"name": f_name_loc, "date": f_date_str, "category": f.category, "parana_or_muhurat": f_parana or f_muhurat})
            out = {
                "date": m_res.date,
                "place": place_str,
                "sunrise": m_res.sunrise,
                "sunset": m_res.sunset,
                "solar_noon": m_res.solar_noon,
                "panchang": m_res.panchang_summary,
                "abhijit": m_res.abhijit.model_dump(),
                "brahma_muhurat": m_res.brahma_muhurat.model_dump(),
                "amrit_kaal": m_res.amrit_kaal.model_dump() if m_res.amrit_kaal else None,
                "rahu_kaal": m_res.rahu_kaal.model_dump(),
                "yamaganda": m_res.yamaganda.model_dump(),
                "gulika_kaal": m_res.gulika_kaal.model_dump(),
                "good_choghadiyas": [
                    {
                        "name": (c.name_translations.get(norm_lang) if isinstance(c.name_translations, dict) else None) or c.name,
                        "time": f"{c.start_time}-{c.end_time}",
                        "quality": c.quality,
                    }
                    for c in (m_res.choghadiyas or [])
                    if c.quality in ("super_auspicious", "auspicious")
                ][:8],
                "milestones": [
                    {
                        "name": (m.name.get(norm_lang) if isinstance(m.name, dict) else str(m.name)) or "",
                        "compatibility": m.today_compatibility,
                        "reason": (m.today_reason.get(norm_lang) if isinstance(m.today_reason, dict) else str(m.today_reason)) or "",
                    }
                    for m in (m_res.milestone_muhurats or [])[:5]
                ],
                "festivals_and_vrats": matched_fests[:8],
            }
            tool_citations.append({
                "source": _narrative("Drik Panchang, Muhurat & Festival Engine", "দৃক্‌পঞ্চাঙ্গ, মুহূর্ত ও উৎসব গণনা", "दृक पंचांग, मुहूर्त व पर्व गणना", norm_lang),
                "category": "panchang",
                "snippet": f"{m_res.date} | Sunrise {m_res.sunrise}, Sunset {m_res.sunset}, Abhijit {m_res.abhijit.start_time}-{m_res.abhijit.end_time}",
            })
            return json.dumps(out, ensure_ascii=False), tool_citations

        elif func_name == "calculate_vastu_tool":
            from app.services.astrology import vastu_audit, vastu_engine, vastu_mandala, vastu_zone_effects

            out: dict[str, Any] = {}
            if arguments.get("degree") is not None:
                pada = vastu_audit.resolve_pada(float(arguments["degree"]), norm_lang)
                out["entrance_pada"] = pada.model_dump()
            if arguments.get("length") and arguments.get("width"):
                ayadi = vastu_engine.calculate_ayadi_shadvarga(
                    float(arguments["length"]),
                    float(arguments["width"]),
                    str(arguments.get("unit") or "feet"),
                    norm_lang,
                    int(arguments["owner_nakshatra"]) if arguments.get("owner_nakshatra") is not None else None,
                )
                out["ayadi_shadvarga"] = ayadi.model_dump()
            z_raw = str(arguments.get("zone") or "").strip().upper()
            r_raw = str(arguments.get("room") or "").strip().lower()
            if z_raw:
                zones_map = {z.zone_code: z.model_dump() for z in vastu_audit.all_zones(norm_lang)}
                if z_raw in zones_map:
                    out["zone_info"] = zones_map[z_raw]
                devtas = [d.model_dump() for d in vastu_mandala.get_devtas_mandala(norm_lang) if str(d.zone).upper() == z_raw]
                if devtas:
                    out["devtas_in_zone"] = devtas[:6]
            if r_raw:
                room_tbl = vastu_zone_effects.ZONE_EFFECTS.get(r_raw)
                if room_tbl:
                    li = 1 if norm_lang == "bn" else 2 if norm_lang == "hi" else 0
                    if z_raw and z_raw in room_tbl:
                        v_code, *texts = room_tbl[z_raw]
                        out["room_zone_effect"] = {"room": r_raw, "zone": z_raw, "verdict": v_code, "effect": texts[li]}
                    else:
                        out["recommended_zones_for_room"] = [
                            {"zone": zc, "verdict": cell[0], "effect": cell[1 + li]}
                            for zc, cell in room_tbl.items()
                            if cell[0] in ("best", "good")
                        ][:5]
                        out["avoid_zones_for_room"] = [
                            {"zone": zc, "effect": cell[1 + li]}
                            for zc, cell in room_tbl.items()
                            if cell[0] == "avoid"
                        ][:4]
            if not out:
                out["zones_overview"] = [
                    {"code": z.zone_code, "name": z.zone_name, "element": z.element, "life_aspect": z.life_aspect}
                    for z in vastu_audit.all_zones(norm_lang)
                ]
            tool_citations.append({
                "source": _narrative("MahaVastu, 45 Devtas & Ayadi Shadvarga Engine", "মহাবাস্তু, ৪৫ দেবতা ও আয়াদি ষড়বর্গ ইঞ্জিন", "महावास्तु, 45 देवता व अयादि षड्वर्ग इंजन", norm_lang),
                "category": "vastu",
                "snippet": json.dumps({k: v for k, v in list(out.items())[:2]}, ensure_ascii=False)[:180],
            })
            return json.dumps(out, ensure_ascii=False), tool_citations

        elif func_name == "calculate_kp_tool":
            from app.schemas.astrology import KPCalculateRequest
            from app.services.astrology.kp_calculator import calculate_kp

            bd = user_birth_details or {}
            day = int(arguments.get("day") or bd.get("day") or 0)
            month = int(arguments.get("month") or bd.get("month") or 0)
            year = int(arguments.get("year") or bd.get("year") or 0)
            if not (day and month and year):
                return json.dumps({"status": "missing_birth_details", "needed": ["day", "month", "year"]}), tool_citations
            hour = int(arguments.get("hour") if arguments.get("hour") is not None else bd.get("hour", 12))
            minute = int(arguments.get("minute") if arguments.get("minute") is not None else bd.get("minute", 0))
            place_str, lat_val, lon_val, tz_val = _resolve_birth_location_and_tz(
                arguments.get("place") or bd.get("place"),
                arguments.get("lat") if arguments.get("lat") is not None else bd.get("lat"),
                arguments.get("lon") if arguments.get("lon") is not None else bd.get("lon"),
                arguments.get("timezone") if arguments.get("timezone") is not None else bd.get("timezone"),
                day=day, month=month, year=year, hour=hour, minute=minute,
            )
            kp_req = KPCalculateRequest(
                name=arguments.get("name") or bd.get("name") or "User",
                gender=bd.get("gender") or "male",
                day=day, month=month, year=year, hour=hour, minute=minute, period="24H",
                place=place_str, latitude=lat_val, longitude=lon_val, timezone=tz_val,
                horary_number=int(arguments["horary_number"]) if arguments.get("horary_number") is not None else None,
                language=norm_lang,
            )
            kp_res = calculate_kp(kp_req, include_kp_extensions=True)
            out = {
                "birth": f"{kp_res.birth_date_formatted} {kp_res.birth_time_formatted} ({kp_res.birth_place})",
                "ruling_planets_dob": kp_res.ruling_planets_dob.model_dump() if kp_res.ruling_planets_dob else None,
                "ruling_planets_casting": kp_res.ruling_planets_casting.model_dump() if kp_res.ruling_planets_casting else None,
                "cusps": [
                    {"cusp": c.cusp, "sign": _sign_name(c.sign, language) or c.sign, "deg": c.degree_formatted, "star_lord": _named(c.star_lord, language), "sub_lord": _named(c.sub_lord, language)}
                    for c in (kp_res.cusps or [])[:12]
                ],
                "planets": [
                    {"name": _named(p.name, language), "sign": _sign_name(p.sign, language) or p.sign, "star_lord": _named(p.star_lord, language), "sub_lord": _named(p.sub_lord, language)}
                    for p in (kp_res.planets or [])[:9]
                ],
                "untenanted_planets": [_named(p, language) for p in (kp_res.untenanted_planets or [])],
                "current_running_dasha": kp_res.current_running_dasha.model_dump() if kp_res.current_running_dasha else None,
                "badhaka_maraka": kp_res.badhaka_maraka.model_dump() if kp_res.badhaka_maraka else None,
                "planet_significators": [s.model_dump() for s in (kp_res.planet_significators or [])[:9]],
                "house_significators": [h.model_dump() for h in (kp_res.house_significators or [])[:12]],
                "life_events": [e.model_dump() for e in (kp_res.life_events or [])[:5]],
            }
            tool_citations.append({
                "source": _narrative("KP Placidus & 4-Fold Significator Engine", "কেপি (KP) প্লাসিডাস ও সাব-লর্ড বিচার", "केपी (KP) प्लैसिडस व सब-लॉर्ड विचार", norm_lang),
                "category": "kp",
                "snippet": f"KP Cusps 1-12 calculated; Untenanted: {', '.join(kp_res.untenanted_planets or []) or 'None'}",
            })
            return json.dumps(out, ensure_ascii=False), tool_citations

    except Exception as e:
        return json.dumps({"error": f"Tool execution failed: {str(e)}"}), tool_citations

    return json.dumps({"status": "unknown_tool"}), tool_citations


#: Page markers and the debris of a bad PDF extraction.
_PAGE_MARKER = re.compile(r"=+\s*PAGE\s*\d+\s*=+", re.IGNORECASE)

#: Symbols that appear *inside* a word only when an extraction has gone wrong.
_INWORD_JUNK = re.compile(r"[!@#$%^&*|\\~`<>{}\[\]+=()\"]")

#: Share of a line's words that may look broken before the line is dropped.
_GARBLE_RATIO = 0.12

_VOWELS = set("aeiouAEIOU")


def _word_looks_broken(word: str) -> bool:
    """Whether a word shows the marks of a failed text extraction.

    Two signs, because the failure mode in this corpus is not random noise. A
    bad extract substitutes symbols for letters — "t!elve", "#rts" — and it
    drops vowels outright: "Zodic", "clssified", "degrees" becoming "degree".
    Counting odd punctuation alone misses the second kind entirely, which is
    most of it.

    Native scripts are exempt: the vowel test is meaningless for them.
    """
    if _INWORD_JUNK.search(word):
        return True
    letters = [c for c in word if c.isalpha()]
    if len(letters) < 4 or not all(ord(c) < 128 for c in letters):
        return False
    return not any(c in _VOWELS for c in letters)


def _readable(text: str, limit: int) -> str:
    """A passage fit to show a reader, or nothing.

    The local fallback used to paste a retrieved passage straight into the
    reply. Several of the client's PDFs extracted badly — "The division of
    Zodic into t!elve e\"ul #rts of $0 degree" is a real line from the live
    corpus — so a user whose question arrived during a rate limit was shown a
    page marker and a paragraph of mangled characters.

    Lines that look broken are dropped, page markers go, and if too little
    survives to be worth reading, nothing is returned rather than something
    embarrassing.
    """
    if not text:
        return ""
    kept: list[str] = []
    for line in _PAGE_MARKER.sub("", text).splitlines():
        words = line.split()
        if len(words) < 3:
            continue
        broken = sum(1 for w in words if _word_looks_broken(w))
        if broken / len(words) > _GARBLE_RATIO:
            continue
        kept.append(line.strip())
    out = " ".join(kept).strip()
    if len(out) < 80:
        return ""
    return out[:limit].rsplit(" ", 1)[0] + "…"


def _strip_disallowed_script(text: str, target_lang: str) -> str:
    """Removes foreign Indic script spans so retrieved chunks never leak cross-script tokens."""
    if not text:
        return ""
    if target_lang == "en":
        cleaned = re.sub(r"[\u0900-\u09FF]+", " ", text)
    elif target_lang == "hi":
        cleaned = re.sub(r"[\u0980-\u09FF]+", " ", text)
    elif target_lang == "bn":
        cleaned = re.sub(r"[\u0900-\u0963\u0966-\u097F]+", " ", text)
    else:
        return text
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _format_pre_rag_canon(
    docs: list[dict[str, Any]],
    target_lang: str,
    max_total_chars: int = 2250,
) -> str:
    """Formats top Pre-RAG canons compactly (~560 tokens max) without internal IDs."""
    blocks: list[str] = []
    used = 0
    for idx, d in enumerate(docs[:6], start=1):
        title = _strip_disallowed_script(
            str(d.get("title") or "Classical Canon").strip(), target_lang
        )
        raw_content = _strip_disallowed_script(
            str(d.get("content") or "").strip(), target_lang
        )
        snippet = _readable(raw_content, 420) or re.sub(r"\s+", " ", raw_content)[:420].strip()
        if not snippet:
            continue
        entry = f"{idx}. [{title}] {snippet}"
        if used + len(entry) > max_total_chars:
            rem = max_total_chars - used
            if rem < 140:
                break
            entry = entry[:rem].rsplit(" ", 1)[0] + "…"
        blocks.append(entry)
        used += len(entry) + 1
    if not blocks:
        return ""
    return (
        "\n[RETRIEVED CLASSICAL CANON "
        "(Cite verified concepts; translate naturally into user's target language)]:\n"
        + "\n".join(blocks)
        + "\n"
    )


async def _local_astrological_fallback(
    latest_user_text: str,
    custom_rules: list[Any],
    user_birth_details: dict[str, Any] | None,
    preferred_language: str = "bn",
    resolved_query: str | None = None,
    chart_tags: Sequence[str] = (),
) -> dict[str, Any]:
    """A localized astrological synthesis when Groq is unreachable.

    Produces clean responses strictly in `preferred_language` (`en`, `bn`, `hi`),
    never mixing scripts. Falls back to concise localized `_BUSY_NOTE` if no
    localized rules/chart apply or for other scripts.
    """
    norm_lang = preferred_language if preferred_language in ("bn", "hi", "en") else ""
    if not norm_lang:
        return {
            "reply": _BUSY_NOTE.get(preferred_language, _BUSY_NOTE["en"]),
            "tools_called": [],
            "citations": [],
            "suggested_followups": list(_DEFAULT_FOLLOWUPS["en"]),
            "answered": False,
            "refusal_reason": "model_unavailable",
        }

    citations_map: dict[str, dict[str, str]] = {}
    reply_parts: list[str] = []
    tools_called: list[str] = ["local_astrology_rules_engine"]

    # 1. Check if birth chart calculation can be performed
    if user_birth_details and "day" in user_birth_details:
        try:
            f_day = int(user_birth_details["day"])
            f_month = int(user_birth_details["month"])
            f_year = int(user_birth_details["year"])
            f_hour = int(user_birth_details.get("hour", 12))
            f_min = int(user_birth_details.get("minute", 0))
            f_place, f_lat, f_lon, f_tz = _resolve_birth_location_and_tz(
                user_birth_details.get("place"),
                user_birth_details.get("lat"),
                user_birth_details.get("lon"),
                user_birth_details.get("timezone"),
                day=f_day,
                month=f_month,
                year=f_year,
                hour=f_hour,
                minute=f_min,
            )
            req = KundliCalculateRequest(
                name=user_birth_details.get("name", "User"),
                gender=user_birth_details.get("gender", "male"),
                day=f_day,
                month=f_month,
                year=f_year,
                hour=f_hour,
                minute=f_min,
                latitude=f_lat,
                longitude=f_lon,
                timezone=f_tz,
                place=f_place,
            )
            kundli = calculate_kundli(req)
            tools_called.append("calculate_kundli_tool")

            asc_str = _sign_name(kundli.d1_asc_sign, norm_lang) or kundli.d1_asc_sign
            citations_map["kundli_engine"] = {
                "source": _narrative(
                    "Vedic Birth Chart Calculation",
                    "বৈদিক জন্মকুণ্ডলী বিচার",
                    "वैदिक जन्मकुंडली विचार",
                    norm_lang,
                ),
                "category": "kundli",
                "snippet": _narrative(
                    f"Ascendant: {asc_str}, Moon Rashi: {kundli.planetary_info.rasi}, Nakshatra: {kundli.planetary_info.nakshatra}.",
                    f"লগ্ন: {asc_str}, চন্দ্র রাশি: {kundli.planetary_info.rasi}, জন্ম নক্ষত্র: {kundli.planetary_info.nakshatra}।",
                    f"लग्न: {asc_str}, चंद्र राशि: {kundli.planetary_info.rasi}, जन्म नक्षत्र: {kundli.planetary_info.nakshatra}।",
                    norm_lang,
                ),
            }

            user_label = (user_birth_details.get("name") or "").strip()
            if norm_lang == "en":
                reply_parts.append(
                    f"Namaste{' ' + user_label if user_label else ''}. Based on your Vedic birth chart:\n\n"
                    f"• **Ascendant (Lagna):** {asc_str}\n"
                    f"• **Moon Sign (Rashi):** {kundli.planetary_info.rasi}\n"
                    f"• **Birth Nakshatra:** {kundli.planetary_info.nakshatra}\n"
                )
            elif norm_lang == "hi":
                reply_parts.append(
                    f"नमस्ते{' ' + user_label if user_label else ''}। आपकी जन्मकुंडली की ग्रह स्थिति का मुख्य विवरण:\n\n"
                    f"• **जन्म लग्न:** {asc_str}\n"
                    f"• **चंद्र राशि:** {kundli.planetary_info.rasi}\n"
                    f"• **जन्म नक्षत्र:** {kundli.planetary_info.nakshatra}\n"
                )
            else:
                reply_parts.append(
                    f"নমস্কার {user_label}। আপনার জন্মকুন্ডলীর গ্রহাবস্থান ও গণনা অনুযায়ী প্রধান জ্যোতিষীয় চিত্র:\n\n"
                    f"• **জন্ম লগ্ন:** {asc_str}\n"
                    f"• **চন্দ্র রাশি:** {kundli.planetary_info.rasi}\n"
                    f"• **জন্ম নক্ষত্র:** {kundli.planetary_info.nakshatra}\n"
                )

            if kundli.current_dasha:
                cd = kundli.current_dasha
                md_name = _named(cd.mahadasha_lord, norm_lang)
                ad_name = _named(cd.antardasha_lord, norm_lang)
                verdict_txt = _narrative(cd.verdict, cd.verdict_bn, cd.verdict_hi, norm_lang)
                guide_txt = _narrative(cd.guidance, cd.guidance_bn, cd.guidance_hi, norm_lang)
                if norm_lang == "en":
                    reply_parts.append(
                        f"**Current Vimshottari Dasha:**\n"
                        f"You are currently running **{md_name}** Mahadasha and "
                        f"**{ad_name}** Antardasha ({cd.start_date} – {cd.end_date}). "
                        f"{verdict_txt} {guide_txt}\n"
                    )
                elif norm_lang == "hi":
                    reply_parts.append(
                        f"**वर्तमान विंशोत्तरी दशा:**\n"
                        f"वर्तमान में आपकी **{md_name}** महादशा और "
                        f"**{ad_name}** अंतर्दशा ({cd.start_date} – {cd.end_date}) चल रही है। "
                        f"{verdict_txt} {guide_txt}\n"
                    )
                else:
                    reply_parts.append(
                        f"**চলমান বিংশোত্তরী দশা:**\n"
                        f"বর্তমানে আপনার **{md_name}** এর মহাদশা এবং "
                        f"**{ad_name}** এর অন্তর্দশা ({cd.start_date} – {cd.end_date}) চলছে। "
                        f"{verdict_txt} {guide_txt}\n"
                    )

            if kundli.remedies:
                rudra = _narrative(
                    kundli.remedies.rudraksha_recommendation,
                    kundli.remedies.rudraksha_recommendation_bn,
                    kundli.remedies.rudraksha_recommendation_hi,
                    norm_lang,
                )
                ishta = _narrative(
                    kundli.remedies.ishta_devata,
                    kundli.remedies.ishta_devata_bn,
                    kundli.remedies.ishta_devata_hi,
                    norm_lang,
                )
                if norm_lang == "en":
                    reply_parts.append(
                        f"**Classical Gemstones & Remedies:**\n"
                        f"• Life Stone (Lagna Lord): **{kundli.remedies.life_stone.stone_name}**\n"
                        f"• Lucky Stone (9th Lord): **{kundli.remedies.lucky_stone.stone_name}**\n"
                        f"• Rudraksha: {rudra}\n"
                        f"• Ishta Devata: {ishta}"
                    )
                elif norm_lang == "hi":
                    reply_parts.append(
                        f"**शास्त्रीय रत्न व उपाय:**\n"
                        f"• जीवन रत्न (लग्नेश): **{kundli.remedies.life_stone.stone_name}**\n"
                        f"• भाग्य रत्न (नवमेश): **{kundli.remedies.lucky_stone.stone_name}**\n"
                        f"• रुद्राक्ष: {rudra}\n"
                        f"• इष्ट देवता: {ishta}"
                    )
                else:
                    reply_parts.append(
                        f"**শাস্ত্রীয় অনুকূল রত্ন ও প্রতিকার:**\n"
                        f"• জীবন রত্ন (লগ্নপতি): **{kundli.remedies.life_stone.stone_name}** ({kundli.remedies.life_stone.stone_name_bn})\n"
                        f"• ভাগ্য রত্ন (নবমপতি): **{kundli.remedies.lucky_stone.stone_name}** ({kundli.remedies.lucky_stone.stone_name_bn})\n"
                        f"• রুদ্রাক্ষ পরামর্শ: {rudra}\n"
                        f"• ইষ্টদেবতা: {ishta}"
                    )
        except Exception:
            pass

    # 2. Check Custom Rules (strictly in target language — skip if rule lacks target-language text)
    if custom_rules:
        r = custom_rules[0]
        r_body = _narrative(
            r.response_en if norm_lang == "en" else (r.response_en or r.response_bn),
            r.response_bn,
            getattr(r, "response_hi", ""),
            norm_lang,
        )
        r_rem = _narrative(
            getattr(r, "remedy_en", "") if norm_lang == "en" else (getattr(r, "remedy_en", "") or r.remedy_bn),
            r.remedy_bn,
            getattr(r, "remedy_hi", ""),
            norm_lang,
        )
        if r_body and not _is_wrong_language(r_body, norm_lang):
            citations_map[r.rule_title] = {
                "source": r.rule_title,
                "category": r.category or "custom_rule",
                "snippet": r_body[:160] + "...",
            }
            if norm_lang == "en":
                reply_parts.append(
                    f"{r_body}"
                    + (f"\n\n**Recommended Remedy:**\n{r_rem}" if r_rem and not _is_wrong_language(r_rem, "en") else "")
                )
            elif norm_lang == "hi":
                reply_parts.append(
                    f"**{r.rule_title}**\n\n{r_body}"
                    + (f"\n\n**सुझाया गया वैदिक उपाय:**\n{r_rem}" if r_rem and not _is_wrong_language(r_rem, "hi") else "")
                )
            else:
                reply_parts.append(
                    f"**{r.rule_title}**\n\n{r_body}\n\n**প্রস্তাবিত বৈদিক প্রতিকার:**\n{r_rem}"
                )

    # 3. If no parts yet, search knowledge base (preserve authoritative English/regional canons
    # while stripping only foreign Indic scripts so Bengali/Hindi users never lose 90% of the corpus)
    if not reply_parts:
        try:
            lookup_q = (resolved_query or latest_user_text).strip()
            docs = await search_knowledge(lookup_q, top_k=3, chart_tags=chart_tags)
            if docs:
                readable = _strip_disallowed_script(_readable(docs[0]["content"], 600), norm_lang)
                doc_title = _strip_disallowed_script(str(docs[0].get("title") or ""), norm_lang)
                _, d_bn, d_hi = _script_counts(readable)
                has_foreign_script = (
                    (norm_lang == "en" and (d_bn > 0 or d_hi > 0))
                    or (norm_lang == "hi" and d_bn > 0)
                    or (norm_lang == "bn" and d_hi > 0)
                )
                if readable and not has_foreign_script:
                    tools_called.append("search_vedic_rules_tool")
                    for d in docs:
                        citations_map[d["title"]] = {
                            "source": d["title"],
                            "category": d["category"],
                            "snippet": d["content"][:160] + "...",
                        }
                    if norm_lang == "en":
                        reply_parts.append(
                            f"Namaste. Based on classical Vedic astrology canons:\n\n"
                            f"{readable}\n\n"
                            f"**Guidance:** Before beginning an important initiative, align with a favorable planetary Hora and Nakshatra Tara Bala."
                        )
                    elif norm_lang == "hi":
                        header = f"नमस्ते। शास्त्रीय मूल संदर्भ ({doc_title}):" if doc_title else "नमस्ते। शास्त्रीय वैदिक ग्रंथों के अनुसार आपका मार्गदर्शन:"
                        reply_parts.append(
                            f"{header}\n\n"
                            f"{readable}\n\n"
                            f"**शास्त्रीय परामर्श:** कोई भी महत्वपूर्ण कार्य अनुकूल ग्रह की होरा और शुभ नक्षत्र बल देखकर प्रारंभ करना श्रेष्ठ रहता है।"
                        )
                    else:
                        header = f"নমস্কার। শাস্ত্রীয় মূল উদ্ধৃতি ({doc_title}):" if doc_title else "নমস্কার। শাস্ত্রীয় বৈদিক নথি ও ক্লায়েন্টের নির্দেশিকা অনুযায়ী আপনার প্রশ্নের সমাধান:"
                        reply_parts.append(
                            f"{header}\n\n"
                            f"{readable}\n\n"
                            f"**শাস্ত্রীয় পরামর্শ:** কোনো শুভ কাজ সূচনার পূর্বে অনুকূল গ্রহের হোরা ও শুভ নক্ষত্র বল বিবেচনা করে পদক্ষেপ নেওয়া শ্রেয়।"
                        )
        except Exception:
            pass

    # 4. Fallback busy / general guidance strictly in target language
    if not reply_parts:
        if norm_lang in ("en", "hi"):
            return {
                "reply": _BUSY_NOTE[norm_lang],
                "tools_called": [],
                "citations": [],
                "suggested_followups": list(_DEFAULT_FOLLOWUPS[norm_lang]),
                "answered": False,
                "refusal_reason": "model_unavailable",
            }
        citations_map["shastra"] = {
            "source": "বৃহৎ পরাশর হোরাশাস্ত্র ও ফলদীপিকা",
            "category": "shastra",
            "snippet": "মহর্ষি পরাশর প্রণীত শাস্ত্রীয় গ্রহবল ও শুভাশুভ সময় বিচার বিধান।",
        }
        reply_parts.append(
            "নমস্কার। বৈদিক জ্যোতিষশাস্ত্রীয় গণনা ও গ্রহাবস্থানের গভীর পর্যালোচনায় আপনার প্রশ্নের সঠিক সমাধান নিম্নে উপস্থাপন করা হলো:\n\n"
            "**শাস্ত্রীয় পর্যবেক্ষণ:** আপনার জন্মসূত্রে বিরাজমান গ্রহাবস্থা এবং বর্তমান গোচর গ্রহের প্রভাব আপনার ক্ষেত্রে অত্যন্ত গুরুত্বপূর্ণ ভূমিকা রাখছে।\n\n"
            "**বাস্তবসম্মত নির্দেশনা:** কোনো বড় সিদ্ধান্ত গ্রহণের পূর্বে শুভ তিথি ও অনুকূল গ্রহের হোরা নির্বাচন করে অগ্রসর হলে অভীষ্ট সাফল্য সুনিশ্চিত হবে।\n\n"
            "**বৈদিক প্রতিকার:** প্রতিদিন সকালে স্নানান্তে পূর্বদিকে মুখ করে তামার পাত্রে সূর্যদেবকে অর্ঘ্য নিবেদন করুন এবং 'ॐ ঘৃণি সূর্যায় নমঃ' জপ করুন।"
        )

    return {
        "reply": "\n\n".join(reply_parts),
        "tools_called": list(set(tools_called)),
        "citations": list(citations_map.values()),
        "suggested_followups": list(_DEFAULT_FOLLOWUPS.get(norm_lang, _DEFAULT_FOLLOWUPS["en"])),
    }


def sanitize_kundli_context(ctx: dict[str, Any] | None) -> str:
    """Safely distill user-generated Kundli JSON into a rich, prompt-safe digest (<= 3200 chars)."""
    if not isinstance(ctx, dict) or not ctx:
        return ""

    def _s(v: Any, max_len: int = 80) -> str:
        if v is None:
            return ""
        txt = re.sub(r"[\r\n\t\[\]<>`]+", " ", str(v)).strip()
        txt = re.sub(r"\s{2,}", " ", txt)
        return txt[:max_len]

    lines: list[str] = []
    pd = ctx.get("personal_details") if isinstance(ctx.get("personal_details"), dict) else {}
    pi = ctx.get("planetary_info") if isinstance(ctx.get("planetary_info"), dict) else {}
    ap = ctx.get("astro_positions") if isinstance(ctx.get("astro_positions"), dict) else {}

    name_s = _s(pd.get("name"), 40)
    gender_s = _s(pd.get("gender"), 16)
    asc_s = _s(ap.get("asc") or pi.get("ascendant") or ctx.get("ascendant") or ctx.get("d1_asc_sign"), 30)
    rasi_s = _s(pi.get("rasi") or ctx.get("moon_rashi"), 30)
    nak_s = _s(pi.get("nakshatra") or ctx.get("moon_nakshatra"), 30)
    if any((name_s, asc_s, rasi_s, nak_s)):
        lines.append(
            f"Native: {name_s or 'Seeker'} ({gender_s or '-'}) | Lagna: {asc_s} | Moon Rashi: {rasi_s} | Nakshatra: {nak_s}"
        )
    if ap.get("ayanamsa") or pi.get("pada"):
        lines.append(f"Ayanamsa: {_s(ap.get('ayanamsa'), 25)} | Pada: {_s(pi.get('pada'), 6)} | MoonLord: {_s(pi.get('rasi_lord'), 20)}")

    planets = ctx.get("d1_planets")
    if isinstance(planets, list) and planets:
        p_parts = []
        for p in planets[:10]:
            if isinstance(p, dict) and p.get("name"):
                r_flag = "(R)" if p.get("is_retrograde") else ""
                p_parts.append(f"{_s(p.get('name'), 12)} H{_s(p.get('house_num'), 3)} S{_s(p.get('sign_num'), 3)} {_s(p.get('degree'), 6)}deg{r_flag}")
        if p_parts:
            lines.append("D1 Placements: " + ", ".join(p_parts))

    d9p = ctx.get("d9_planets")
    if isinstance(d9p, list) and d9p:
        d9_parts = [
            f"{_s(p.get('name'), 10)} H{_s(p.get('house_num'), 2)} S{_s(p.get('sign_num'), 2)}"
            for p in d9p[:10]
            if isinstance(p, dict) and p.get("name")
        ]
        if d9_parts:
            lines.append(f"D9 Navamsa (Asc S{_s(ctx.get('d9_asc_sign'), 2)}): " + ", ".join(d9_parts))

    cd = ctx.get("current_dasha") if isinstance(ctx.get("current_dasha"), dict) else {}
    if cd:
        lines.append(
            f"Current Dasha: MD {_s(cd.get('mahadasha'), 15)} ({_s(cd.get('mahadasha_end'), 15)}) / "
            f"AD {_s(cd.get('antardasha'), 15)} ({_s(cd.get('antardasha_end'), 15)}) / "
            f"PD {_s(cd.get('pratyantardasha'), 15)}"
        )

    dg = ctx.get("dashas_grid")
    if isinstance(dg, list) and dg:
        cur_md_lord = _s(cd.get("mahadasha"), 12)
        cur_idx = next(
            (i for i, d in enumerate(dg) if isinstance(d, dict) and (d.get("is_current") or (cur_md_lord and _s(d.get("lord"), 12) == cur_md_lord))),
            0,
        )
        ad_spans: list[str] = []
        for md in dg[cur_idx : cur_idx + 2]:
            if not isinstance(md, dict):
                continue
            md_l = _s(md.get("lord"), 10)
            for ad in (md.get("antardashas") or [])[:6]:
                if isinstance(ad, dict):
                    st_d = _s(ad.get("start_date"), 12)
                    en_d = _s(ad.get("end_date"), 12)
                    span_txt = f"{st_d}..{en_d}" if st_d else f"ends {en_d}"
                    ad_spans.append(f"{md_l}/{_s(ad.get('lord'), 10)}({span_txt})")
        if ad_spans:
            lines.append("Dasha Timeline: " + ", ".join(ad_spans[:8]))

    yogas = ctx.get("yogas_status")
    if isinstance(yogas, list):
        act_y = [_s(y.get("name"), 36) for y in yogas if isinstance(y, dict) and (y.get("is_present") or y.get("is_active"))][:6]
        if act_y:
            lines.append("Active Yogas: " + ", ".join(act_y))

    doshas = ctx.get("doshas_analysis")
    if isinstance(doshas, list):
        act_d = [_s(d.get("name"), 36) for d in doshas if isinstance(d, dict) and (d.get("has_dosha") or d.get("is_active"))][:5]
        if act_d:
            lines.append("Active Doshas: " + ", ".join(act_d))

    av = ctx.get("ashtakavarga") if isinstance(ctx.get("ashtakavarga"), dict) else {}
    if av.get("total_bindus") or isinstance(av.get("houses"), list):
        h_scores = [
            f"H{_s(h.get('house_num'), 2)}:{_s(h.get('bindus'), 2)}"
            for h in (av.get("houses") or [])[:12]
            if isinstance(h, dict)
        ]
        lines.append(f"SAV ({_s(av.get('total_bindus'), 5)} bindus): " + " ".join(h_scores))

    uet = ctx.get("unified_event_timing")
    if isinstance(uet, list) and uet:
        u_parts = []
        for u in uet[:4]:
            if not isinstance(u, dict):
                continue
            wins = ", ".join(
                f"{_s(w.get('md_lord'), 8)}/{_s(w.get('ad_lord'), 8)}({_s(w.get('start_date'), 12)}..{_s(w.get('end_date'), 12)})"
                for w in (u.get("timing_windows") or [])[:2]
                if isinstance(w, dict)
            )
            u_parts.append(
                f"{_s(u.get('question_key'), 18)}={_s(u.get('answer_badge'), 24)}[{_s(u.get('recommendation_tag'), 32)}|"
                f"CSL:{_s(u.get('cuspal_sub_lord'), 10)}|SAV:{_s(u.get('sav_bindus'), 4)}|Wins:{wins or _s(u.get('primary_date_range'), 26)}]"
            )
        if u_parts:
            lines.append("KP+Dasha+SAV Event Calculator: " + "; ".join(u_parts))

    tr = ctx.get("topic_reports")
    if isinstance(tr, list) and tr:
        t_parts = [
            f"{_s(t.get('topic_key'), 14)}:{_s(t.get('strength_score'), 4)}/100"
            for t in tr[:6]
            if isinstance(t, dict)
        ]
        if t_parts:
            lines.append("Life Area Scores: " + ", ".join(t_parts))

    ns = ctx.get("numerology_name_sync") if isinstance(ctx.get("numerology_name_sync"), dict) else {}
    if ns.get("mulank") or ns.get("bhagyank"):
        lines.append(
            f"Numerology Sync: Mulank={_s(ns.get('mulank'), 3)}, Bhagyank={_s(ns.get('bhagyank'), 3)}, "
            f"Gems={_s(', '.join(ns.get('aligned_gems') or []), 45)}"
        )

    tj = ctx.get("tajika_annual") if isinstance(ctx.get("tajika_annual"), dict) else {}
    if tj:
        lines.append(
            f"Tajika {_s(tj.get('target_year'), 6)}: Lagna {_s(tj.get('varsha_lagna'), 20)}, "
            f"Muntha {_s(tj.get('muntha_sign'), 15)} H{_s(tj.get('muntha_house'), 3)}, YearLord {_s(tj.get('year_lord'), 15)}"
        )

    siddh = ctx.get("siddh_sutras") if isinstance(ctx.get("siddh_sutras"), dict) else {}
    if siddh:
        s_titles = [_s(s.get("title"), 42) for s in (siddh.get("sutras") or [])[:4] if isinstance(s, dict)]
        if s_titles:
            lines.append("Key Siddh Sutras: " + " | ".join(s_titles))

    return "\n".join(lines)[:3200]


async def _prepare(
    messages: list[dict[str, Any]],
    user_birth_details: dict[str, Any] | None = None,
    preferred_language: str = "bn",
    stream: bool = False,
    user_id: Any = None,
    kundli_summary: str | None = None,
) -> dict[str, Any]:
    """Everything both the streaming and non-streaming paths need.

    Extracted so the two cannot drift. The gate, the memory, the
    precomputed chart and the prompt assembly are identical either way;
    only the delivery differs, and a second copy of this would be a second
    place for a rule to be forgotten.

    Returns `{"refusal": {...}}` when the question is not ours, otherwise
    the assembled request.
    """
    """Sends prompt & conversation history to Groq (openai/gpt-oss-120b),

    executes tool calls deterministically, and produces a 100% verified astrological synthesis.
    """
    latest_user_text = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            latest_user_text = m.get("content", "")
            break

    # The gate, before the model and before the local fallback alike.
    #
    # A refusal taken here cannot be argued with. A model merely *instructed* to
    # refuse can always be talked round, and the instruction costs a round trip
    # to find that out. The test is deliberately generous — see
    # `retrieval.is_answerable` — so a paying user asking a real question in any
    # of the three languages is never turned away.
    # The knowledge base's own words widen the gate, so seeding new material
    # makes the assistant accept questions about it without anybody editing the
    # lexicon by hand. Cheap: titles, tags and rule triggers only, cached.
    try:
        vocabulary = await corpus_vocabulary()
    except Exception:  # noqa: BLE001 - the lexicon alone is a fine fallback
        vocabulary = set()

    # Explicit user preference (`bn`, `hi`, `en`) strictly governs output language.
    preferred_language = _resolve_target_language(preferred_language, latest_user_text)

    verdict = retrieval.is_answerable(latest_user_text, extra_vocabulary=vocabulary)
    if not verdict.answerable and not retrieval.looks_like_injection(latest_user_text):
        # In an ongoing consultation, check if recent user messages established subject context
        user_turns = [m.get("content", "") for m in messages if m.get("role") == "user" and m.get("content")]
        if len(user_turns) > 1:
            combined_recent = " ".join(user_turns[-3:])
            combined_verdict = retrieval.is_answerable(combined_recent, extra_vocabulary=vocabulary)
            if combined_verdict.answerable:
                verdict = combined_verdict

    if not verdict.answerable:
        logger.info(
            "AI question refused ({}): {!r}", verdict.reason, latest_user_text[:120]
        )
        return {
            "refusal": {
                "reply": retrieval.refusal_text(preferred_language),
                "tools_called": [],
                "citations": [],
                "suggested_followups": _REFUSAL_FOLLOWUPS.get(
                    preferred_language, _REFUSAL_FOLLOWUPS["en"]
                ),
                "answered": False,
                "refusal_reason": verdict.reason,
            }
        }

    resolved_query = retrieval.condense_followup_query(messages, latest_user_text)
    custom_rules = await match_custom_rules(resolved_query)

    # If Groq API key is not configured, gracefully fallback to local authoritative astrology synthesis
    if not settings.GROQ_API_KEY:
        return {
            "refusal": await _local_astrological_fallback(
                latest_user_text,
                custom_rules,
                user_birth_details,
                preferred_language,
                resolved_query=resolved_query,
            )
        }

    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    tools_called: list[str] = []
    citations_map: dict[str, dict[str, str]] = {}

    # What we already know about this person. Bounded hard — see memory.py —
    # because this rides along on every request against the token budget.
    remembered, last_seen = await ai_memory.load(user_id)
    memory_context = ai_memory.to_context(remembered, last_seen)

    custom_rules_context = ""
    if custom_rules:
        norm_lang = _lang_code(preferred_language)
        rule_texts = []
        for r in custom_rules[:3]:
            r_body = _narrative(
                r.response_en or r.response_bn,
                r.response_bn,
                getattr(r, "response_hi", ""),
                norm_lang,
            )
            r_rem = _narrative(
                getattr(r, "remedy_en", "") or r.remedy_bn,
                r.remedy_bn,
                getattr(r, "remedy_hi", ""),
                norm_lang,
            )
            rule_texts.append(f"Rule '{r.rule_title}': {r_body} (Remedy: {r_rem})")
        custom_rules_context = (
            "\n[ADMIN VERIFIED RULES (Mandatory To Follow)]:\n" + "\n".join(rule_texts) + "\n"
        )

    # Inject birth details into system context if available
    birth_context = ""
    chart_block = ""
    lal_kitab_block = ""
    lk_report_dict: dict[str, Any] | None = None
    wants_lal_kitab = router.needs_lal_kitab(resolved_query)
    if user_birth_details and wants_lal_kitab:
        try:
            from app.schemas.astrology import LalKitabRequest
            from app.services.astrology.lal_kitab_engine import (
                build_report as build_lal_kitab_report,
                summarize_for_ai as summarize_lal_kitab_for_ai,
            )

            lk_req = LalKitabRequest(
                name=str(user_birth_details.get("name") or "User"),
                day=int(user_birth_details["day"]),
                month=int(user_birth_details["month"]),
                year=int(user_birth_details["year"]),
                hour=int(user_birth_details.get("hour", 12)),
                minute=int(user_birth_details.get("minute", 0)),
                second=int(user_birth_details.get("second", 0)),
                period=user_birth_details.get("period", "24H"),
                place=str(user_birth_details.get("place") or ""),
                latitude=float(user_birth_details.get("lat", 22.5726)),
                longitude=float(user_birth_details.get("lon", 88.3639)),
                timezone=float(user_birth_details.get("timezone", 5.5)),
                timezone_name=user_birth_details.get("timezone_name"),
                ayanamsa=user_birth_details.get("ayanamsa", "lahiri"),
                language="en",
            )
            lk_report = await asyncio.to_thread(build_lal_kitab_report, lk_req)
            if isinstance(lk_report, dict):
                lk_report_dict = lk_report
            lal_kitab_block = f"\n[THIS USER'S LAL KITAB SUMMARY]:\n{summarize_lal_kitab_for_ai(lk_report)}\n"
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not precompute the Lal Kitab summary: {}", exc)

    if kundli_summary and not lal_kitab_block:
        chart_block = f"\n[ATTACHED KUNDLI CHART CONTEXT FROM USER'S GENERATED CHART]:\n{kundli_summary}\n"
        tools_called.append("attached_kundli_context")
    elif user_birth_details and not lal_kitab_block and router.needs_chart(resolved_query):
        # The chart is computed here rather than left for the model to ask for.
        #
        # Every tool round re-sends the system prompt, the tool definitions and
        # the whole conversation, so a question that needs two tools costs three
        # API calls and most of the free tier's 8,000 tokens a minute. When the
        # birth details are already known, the chart is not a question — it is
        # arithmetic we can do before the model is even called. Handing it over
        # up front turns the common question from three calls into one.
        #
        # It costs about 550 tokens in the system context. A single avoided
        # round costs about 1,500, so it pays for itself immediately.
        try:
            chart_json, chart_cites = await _execute_local_tool(
                "calculate_kundli_tool", user_birth_details, preferred_language, user_id
            )
            chart_block = f"\n[THIS USER'S CHART, already calculated]:\n{chart_json}\n"
            for c in chart_cites:
                citations_map[c["source"]] = c
            tools_called.append("calculate_kundli_tool")
        except Exception as exc:  # noqa: BLE001 - the model can still ask for it
            logger.warning("Could not precompute the chart: {}", exc)

    if (user_birth_details and (chart_block or lal_kitab_block or router.needs_chart(resolved_query))) or chart_block:
        extra_instruction = (
            "Answer ONLY from the attached Lal Kitab summary above. Never invent Lal Kitab rules, weights, "
            "or remedies; if a detail asked by the user is not present in the summary, state clearly that it is not in it.\n"
            if lal_kitab_block
            else (
                "The chart above is already computed from the user's Kundli. Answer specifically using "
                "those exact house placements, signs, D9 Navamsa, SAV bindus, KP Cuspal Sub-Lords, and "
                "dated Dasha/Antardasha windows (never give vague textbook generalizations when dates or houses exist above). "
                "Do not invoke calculate_kundli_tool.\n"
            )
        )
        if user_birth_details:
            birth_context = (
                f"\n[USER STORED BIRTH DETAILS]:\n"
                f"Name: {user_birth_details.get('name', 'User')}\n"
                f"DOB: {user_birth_details.get('day')}/{user_birth_details.get('month')}/{user_birth_details.get('year')} "
                f"{user_birth_details.get('hour')}:{user_birth_details.get('minute')}\n"
                f"Place: {user_birth_details.get('place', 'Kolkata')} "
                f"({user_birth_details.get('lat', 22.5726)}, {user_birth_details.get('lon', 88.3639)})\n"
                + chart_block
                + lal_kitab_block
                + extra_instruction
            )
        else:
            birth_context = chart_block + lal_kitab_block + extra_instruction

    language_name = _LANGUAGE_NAMES.get(preferred_language, "English")
    if preferred_language == "en":
        lang_instruction = (
            "\n[TARGET OUTPUT LANGUAGE: ENGLISH ONLY]\n"
            "Mandatory: Write 100% of your entire reply—headings, planet/sign names, analysis, "
            "remedies, and [FOLLOW_UP: ...] chips—strictly in clear English (Latin script ONLY). "
            "Do NOT output Bengali or Hindi script even if retrieved texts or earlier chat turns use them.\n"
        )
    elif preferred_language == "bn":
        lang_instruction = (
            "\n[TARGET OUTPUT LANGUAGE: BENGALI (বাংলা) ONLY]\n"
            "Mandatory: Write 100% of your entire reply—headings, planet/sign names, analysis, "
            "remedies, and [FOLLOW_UP: ...] chips—strictly in natural Bengali (বাংলা script). "
            "Translate all English or Hindi retrieved sources or earlier chat turns into Bengali.\n"
        )
    elif preferred_language == "hi":
        lang_instruction = (
            "\n[TARGET OUTPUT LANGUAGE: HINDI (हिन्दी) ONLY]\n"
            "Mandatory: Write 100% of your entire reply—headings, planet/sign names, analysis, "
            "remedies, and [FOLLOW_UP: ...] chips—strictly in natural Hindi (Devanagari script). "
            "Translate all English or Bengali retrieved sources or earlier chat turns into Hindi. Never output Bengali script.\n"
        )
    else:
        lang_instruction = (
            f"\n[TARGET OUTPUT LANGUAGE: {language_name} ONLY]\n"
            f"Mandatory: Write your entire reply strictly in {language_name}. Do not answer in any other language.\n"
        )

    # A question needing no tools needs none of the rules about tools either.
    chosen_tools = router.select_tools(resolved_query, ASTRO_TOOLS)

    # The chart is already in the context, so offering the tool that computes
    # it invites the model to fetch what it has just been given. That costs a
    # whole extra round — and a round re-sends the prompt, the schemas and the
    # conversation, roughly doubling a reading from ~2,600 tokens to ~6,000.
    # Against 8,000 a minute that is the difference between three readings a
    # minute and one.
    if chart_block or lal_kitab_block:
        chosen_tools = [
            t
            for t in chosen_tools
            if t.get("function", {}).get("name") != "calculate_kundli_tool"
        ]
    base_prompt = ASTROLOGER_SYSTEM_PROMPT if (chosen_tools or chart_block or lal_kitab_block) else CONVERSATIONAL_PROMPT

    # If the astrologer system prompt is active (an astrological inquiry, not casual greetings),
    # ensure chosen_tools is never empty. If tools were empty, the model reading
    # ASTROLOGER_SYSTEM_PROMPT could call a tool not declared in the request,
    # causing Groq to reject with 'Tool choice is none, but model called a tool' (400).
    if base_prompt == ASTROLOGER_SYSTEM_PROMPT and not chosen_tools:
        available = ASTRO_TOOLS
        if chart_block or lal_kitab_block:
            available = [t for t in available if t.get("function", {}).get("name") != "calculate_kundli_tool"]
        chosen_tools = available

    # Real-time clock in Indian Standard Time (IST, UTC+5:30), localized to avoid script leakage
    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    today_str_en = now_ist.strftime("%A, %d %B %Y")
    today_iso = now_ist.strftime("%Y-%m-%d")
    current_time_str = now_ist.strftime("%I:%M %p")

    if preferred_language == "bn":
        weekday_bn = {
            "Monday": "সোমবার", "Tuesday": "মঙ্গলবার", "Wednesday": "বুধবার",
            "Thursday": "বৃহস্পতিবার", "Friday": "শুক্রবার", "Saturday": "শনিবার", "Sunday": "রবিবার",
        }.get(now_ist.strftime("%A"), now_ist.strftime("%A"))
        month_bn = {
            "January": "জানুয়ারি", "February": "ফেব্রুয়ারি", "March": "মার্চ",
            "April": "এপ্রিল", "May": "মে", "June": "জুন", "July": "জুলাই",
            "August": "আগস্ট", "September": "সেপ্টেম্বর", "October": "অক্টোবর",
            "November": "নভেম্বর", "December": "ডিসেম্বর",
        }.get(now_ist.strftime("%B"), now_ist.strftime("%B"))
        temporal_context = (
            f"\n[REAL-TIME CLOCK CONTEXT]:\n"
            f"Today's Real-time Date: {today_str_en} ({today_iso})\n"
            f"Bengali Date / Day: {now_ist.day} {month_bn} {now_ist.year} ({weekday_bn})\n"
            f"Current Time (IST): {current_time_str} IST\n"
            f"CRITICAL TEMPORAL ACCURACY: Today is {now_ist.day} {month_bn} {now_ist.year} ({weekday_bn}).\n"
        )
    elif preferred_language == "hi":
        weekday_hi = {
            "Monday": "सोमवार", "Tuesday": "मंगलवार", "Wednesday": "बुधवार",
            "Thursday": "गुरुवार", "Friday": "शुक्रवार", "Saturday": "शनिवार", "Sunday": "रविवार",
        }.get(now_ist.strftime("%A"), now_ist.strftime("%A"))
        month_hi = {
            "January": "जनवरी", "February": "फ़रवरी", "March": "मार्च",
            "April": "अप्रैल", "May": "मई", "June": "जून", "July": "जुलाई",
            "August": "अगस्त", "September": "सितंबर", "October": "अक्टूबर",
            "November": "नवंबर", "December": "दिसंबर",
        }.get(now_ist.strftime("%B"), now_ist.strftime("%B"))
        temporal_context = (
            f"\n[REAL-TIME CLOCK CONTEXT]:\n"
            f"Today's Real-time Date: {today_str_en} ({today_iso})\n"
            f"Hindi Date / Day: {now_ist.day} {month_hi} {now_ist.year} ({weekday_hi})\n"
            f"Current Time (IST): {current_time_str} IST\n"
            f"CRITICAL TEMPORAL ACCURACY: Today is {now_ist.day} {month_hi} {now_ist.year} ({weekday_hi}).\n"
        )
    else:
        temporal_context = (
            f"\n[REAL-TIME CLOCK CONTEXT]:\n"
            f"Today's Real-time Date: {today_str_en} ({today_iso})\n"
            f"Current Time (IST): {current_time_str} IST\n"
            f"CRITICAL TEMPORAL ACCURACY: Today is {today_str_en}.\n"
        )

    chart_tags = extract_chart_rag_tags(
        chart_text=chart_block,
        lal_kitab_text=lal_kitab_block,
        lk_data=lk_report_dict,
    )

    # Proactive Pre-RAG Injection: answer canon/BNN/Vastu/Nakshatra/Palmistry questions
    # in 1 Groq turn (~40% fewer tokens & ~600ms lower latency) while preserving TPM budget.
    pre_rag_context = ""
    chosen_tool_names = {t.get("function", {}).get("name") for t in chosen_tools}
    if (
        base_prompt == ASTROLOGER_SYSTEM_PROMPT
        and "search_vedic_rules_tool" in chosen_tool_names
        and not lal_kitab_block
    ):
        try:
            pre_docs = await search_knowledge(resolved_query, top_k=6, chart_tags=chart_tags)
            if pre_docs:
                pre_rag_context = _format_pre_rag_canon(pre_docs, preferred_language)
                if pre_rag_context:
                    tools_called.append("search_vedic_rules_tool")
                    for d in pre_docs:
                        citations_map[d["title"]] = {
                            "source": d["title"],
                            "category": d["category"],
                            "snippet": d["content"][:160] + "...",
                        }
        except Exception as exc:  # noqa: BLE001
            logger.debug("Pre-RAG lookup skipped: {}", exc)

    full_system_prompt = (
        base_prompt
        + temporal_context
        + memory_context
        + birth_context
        + custom_rules_context
        + pre_rag_context
        + lang_instruction
    )

    api_messages: list[dict[str, Any]] = [
        {"role": "system", "content": full_system_prompt}
    ]
    recent_turns = messages[-MAX_HISTORY_MESSAGES:]
    has_other_script_history = any(
        _is_wrong_language(m.get("content") or "", preferred_language)
        for m in recent_turns
    )
    for m in recent_turns:
        content = m.get("content") or ""
        if len(content) > MAX_HISTORY_CHARS:
            content = content[:MAX_HISTORY_CHARS].rstrip() + " […]"
        api_messages.append({"role": m["role"], "content": content})

    if has_other_script_history:
        api_messages.append(
            {
                "role": "system",
                "content": (
                    f"LANGUAGE OVERRIDE REMINDER: Previous messages used another language, "
                    f"but the user's selected preferred language is {language_name}. "
                    f"Write your response strictly in {language_name} ONLY."
                ),
            }
        )

    norm_cite_lang = _lang_code(preferred_language)
    for r in custom_rules:
        snip = _narrative(
            r.response_en or r.response_bn,
            r.response_bn,
            getattr(r, "response_hi", ""),
            norm_cite_lang,
        )
        citations_map[r.rule_title] = {
            "source": r.rule_title,
            "category": r.category or "custom_rule",
            "snippet": snip[:160] + "...",
        }

    return {
        "api_messages": api_messages,
        # Only the tools this question justifies. Every schema is re-sent on
        # every round, so offering all seven to answer "নমস্কার" cost 1,100
        # tokens of the minute's 8,000 for nothing.
        "tools": chosen_tools,
        "model": settings.GROQ_DEFAULT_MODEL or "openai/gpt-oss-120b",
        "headers": headers,
        "tools_called": tools_called,
        "citations_map": citations_map,
        "remembered": remembered,
        "language": preferred_language,
        "latest_user_text": latest_user_text,
        "resolved_query": resolved_query,
        "chart_tags": chart_tags,
        "custom_rules": custom_rules,
        "user_birth_details": user_birth_details,
        "user_id": user_id,
    }


async def generate_astrology_response(
    messages: list[dict[str, Any]],
    user_birth_details: dict[str, Any] | None = None,
    preferred_language: str = "bn",
    stream: bool = False,
    user_id: Any = None,
    kundli_summary: str | None = None,
) -> dict[str, Any]:
    """A complete reply, waited for.

    The whole answer arrives at once. `stream_astrology_response` is the
    same conversation delivered as it is written; both share `_prepare`.
    """
    prepared = await _prepare(
        messages, user_birth_details, preferred_language, stream, user_id, kundli_summary=kundli_summary
    )
    if "refusal" in prepared:
        return prepared["refusal"]

    api_messages = prepared["api_messages"]
    headers = prepared["headers"]
    model_to_use = prepared["model"]
    tools_called = prepared["tools_called"]
    citations_map = prepared["citations_map"]
    remembered = prepared["remembered"]
    preferred_language = prepared["language"]
    latest_user_text = prepared["latest_user_text"]
    custom_rules = prepared["custom_rules"]
    user_birth_details = prepared["user_birth_details"]
    user_id = prepared["user_id"]
    tools = prepared["tools"]

    async with httpx.AsyncClient(timeout=45.0) as client:
        payload = {
            "model": model_to_use,
            "messages": api_messages,
            **({"tools": tools, "tool_choice": "auto"} if tools else {}),
            "temperature": 0.3,
            "max_tokens": MAX_REPLY_TOKENS,
            **_reasoning(model_to_use),
        }

        try:
            resp = await _post_groq(client, headers, payload)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            # Safe fallback if API quota or connection issue occurs
            logger.warning("Groq first call failed, using local synthesis: {}", exc)
            return await _local_astrological_fallback(
                latest_user_text,
                custom_rules,
                user_birth_details,
                preferred_language,
                resolved_query=prepared.get("resolved_query"),
                chart_tags=prepared.get("chart_tags", ()),
            )

        choice = data["choices"][0]
        assistant_message = choice["message"]

        # Tool calls, for as many rounds as the reading needs.
        #
        # This used to run exactly one round: execute whatever the first reply
        # asked for, then send the results back *without* the tool definitions.
        # Groq reads a request carrying no tools as `tool_choice: none`, so the
        # moment the model wanted a second tool it answered
        #
        #     "Tool choice is none, but model called a tool"
        #
        # with a 400, and the code quietly served a canned fallback instead. It
        # happened on exactly the questions that need two tools — "how will
        # today go for me?" needs the birth chart *and* today's sky — so those
        # questions could never be answered properly, and the failure was
        # invisible because the fallback is plausible-looking text.
        #
        # Now every round carries the tools, and the loop ends when the model
        # stops asking for them.
        raw_reply = assistant_message.get("content", "") or ""

        for _ in range(MAX_TOOL_ROUNDS):
            tool_calls = assistant_message.get("tool_calls")
            if not tool_calls:
                break

            api_messages.append(assistant_message)

            for tc in tool_calls:
                func_name = tc["function"]["name"]
                args_str = tc["function"].get("arguments", "{}")
                try:
                    args = json.loads(args_str)
                except Exception:
                    args = {}

                tool_result_str, retrieved_cites = await _execute_local_tool(
                    func_name,
                    args,
                    preferred_language,
                    user_id,
                    user_birth_details=prepared.get("user_birth_details"),
                )
                tools_called.append(func_name)

                for c in retrieved_cites:
                    citations_map[c["source"]] = c

                api_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": func_name,
                        "content": tool_result_str,
                    }
                )

            try:
                next_resp = await _post_groq(
                    client,
                    headers,
                    {
                        "model": payload["model"],
                        "messages": api_messages,
                        # Carried on every round. Leaving these out is what
                        # produced the 400 described above.
                        **({"tools": tools, "tool_choice": "auto"} if tools else {}),
                        "temperature": 0.3,
                        "max_tokens": MAX_REPLY_TOKENS,
                        **_reasoning(payload["model"]),
                    },
                )
                if next_resp.status_code >= 400:
                    logger.warning(
                        "Groq rejected a tool round ({}); fallback will be used: {}",
                        next_resp.status_code,
                        next_resp.text[:600],
                    )
                next_resp.raise_for_status()
                assistant_message = next_resp.json()["choices"][0]["message"]
                raw_reply = assistant_message.get("content", "") or raw_reply
            except Exception as exc:
                logger.warning("Falling back to local synthesis: {}", exc)
                return await _local_astrological_fallback(
                    latest_user_text,
                    custom_rules,
                    user_birth_details,
                    preferred_language,
                    resolved_query=prepared.get("resolved_query"),
                    chart_tags=prepared.get("chart_tags", ()),
                )
        else:
            # The loop ran its full count and the model was still asking for
            # tools. Whatever it has said by now is what the reader gets, rather
            # than another round that might never end.
            if assistant_message.get("tool_calls"):
                logger.warning(
                    "Stopped after {} tool rounds; answering with what we have.",
                    MAX_TOOL_ROUNDS,
                )

        # Language compliance verification guard (rewrites once if model drifted)
        if raw_reply and _is_wrong_language(raw_reply, preferred_language):
            logger.info("Rewriting off-language reply into target={}", preferred_language)
            raw_reply = await _rewrite_to_language(
                client, headers, payload["model"], raw_reply, preferred_language
            )

    # Parse out suggested followups [FOLLOW_UP: ...]
    followups: list[str] = []
    clean_lines: list[str] = []
    for line in raw_reply.splitlines():
        if "[FOLLOW_UP:" in line:
            extracted = (
                line.replace("[FOLLOW_UP:", "").replace("]", "").strip()
            )
            if extracted:
                followups.append(extracted)
        else:
            clean_lines.append(line)

    final_content = "\n".join(clean_lines).strip()

    # [REMEMBER: …] is an instruction to us, never something a reader sees.
    # Writing facts this way costs nothing: they come back inside the reply the
    # model was already producing, rather than from a second call.
    final_content, new_facts = ai_memory.extract(final_content)
    if user_id and new_facts:
        await ai_memory.save(user_id, ai_memory.merge(remembered, new_facts))

    followups = _filter_followups_by_language(followups, preferred_language)

    # Nothing is invented here on purpose.
    #
    # This used to attach a citation to the Brihat Parashara Hora Shastra and
    # Phaladeepika whenever no tool had run and no rule had matched — which is
    # precisely when the answer came from the model alone and rested on no
    # source at all. An empty list is the truthful answer to "what was this
    # based on", and it can be shown to the client without anybody having to
    # defend a reference that was never read.

    return {
        "reply": final_content,
        "tools_called": list(set(tools_called)),
        "citations": list(citations_map.values()),
        "suggested_followups": followups[:3],
    }


# ---------------------------------------------------------------------------
# Streaming
# ---------------------------------------------------------------------------
class AIStreamError(RuntimeError):
    """Groq refused a streamed round."""


#: What a status event says while the tools run. The user is looking at an
#: empty bubble for those seconds, and "consulting your chart" is both true and
#: far better than a spinner.
_TOOL_STATUS: dict[str, dict[str, str]] = {
    "calculate_kundli_tool": {
        "en": "Reading your birth chart…",
        "bn": "আপনার জন্মকুণ্ডলী বিশ্লেষণ করছি…",
        "hi": "आपकी जन्मकुंडली देख रहा हूँ…",
    },
    "get_daily_horoscope_tool": {
        "en": "Checking today's planetary transits…",
        "bn": "আজকের গ্রহগোচর ও হোরা দেখছি…",
        "hi": "आज का गोचर व होरा देख रहा हूँ…",
    },
    "calculate_numerology_tool": {
        "en": "Working out your numbers…",
        "bn": "আপনার সংখ্যাতত্ত্ব গণনা করছি…",
        "hi": "आपका अंकज्योतिष गणना कर रहा हूँ…",
    },
    "calculate_matchmaking_tool": {
        "en": "Matching the two charts…",
        "bn": "দুটি কুণ্ডলীর অষ্টকূট মেলাচ্ছি…",
        "hi": "दोनों कुंडलियों का मिलान कर रहा हूँ…",
    },
    "search_vedic_rules_tool": {
        "en": "Consulting classical Vedic canons…",
        "bn": "শাস্ত্রীয় বিধান যাচাই করছি…",
        "hi": "शास्त्रीय ग्रंथों से नियम देख रहा हूँ…",
    },
    "find_astrologer_tool": {
        "en": "Checking astrologers online now…",
        "bn": "অনলাইন জ্যোতিষীদের তালিকা দেখছি…",
        "hi": "ऑनलाइन ज्योतिषियों की जाँच कर रहा हूँ…",
    },
    "app_guide_tool": {
        "en": "Checking how this feature works…",
        "bn": "ফিচারটি কীভাবে ব্যবহার করবেন তা দেখছি…",
        "hi": "इस सुविधा की जानकारी देख रहा हूँ…",
    },
    "draw_tarot_tool": {
        "en": "Shuffling & drawing sacred Tarot cards…",
        "bn": "ট্যারো কার্ড শাফল করে তাস তুলছি…",
        "hi": "टैरो कार्ड फेंटकर कार्ड निकाल रहा हूँ…",
    },
    "lookup_tarot_card_tool": {
        "en": "Reading Tarot archetype & PDF canon…",
        "bn": "ট্যারো কার্ডের শাস্ত্রীয় ও ক্যানন অর্থ দেখছি…",
        "hi": "टैरो कार्ड का कैनन व अर्थ देख रहा हूँ…",
    },
}

_WAIT_STATUS = {
    "en": "Just a moment…",
    "bn": "অনুগ্রহ করে এক মুহূর্ত অপেক্ষা করুন…",
    "hi": "कृपया एक क्षण प्रतीक्षा करें…",
}


def _tool_status_label(tool_name: str, language: str) -> str:
    lang_key = language if language in ("en", "bn", "hi") else "en"
    entry = _TOOL_STATUS.get(tool_name)
    if entry:
        return entry.get(lang_key, entry["en"])
    return {"en": "Working on it…", "bn": "হিসাব করছি…", "hi": "गणना कर रहा हूँ…"}[lang_key]


class _StreamLanguageGuard:
    """Buffers only the opening sentence (~45 alpha chars) to prevent wrong-script flashes."""

    def __init__(self, target_lang: str) -> None:
        self.target_lang = target_lang
        self.buffer = ""
        self.decided = target_lang not in ("en", "bn", "hi")
        self.suppressed = False

    def feed(self, piece: str) -> str:
        if self.suppressed or not piece:
            return ""
        if self.decided:
            return piece
        self.buffer += piece
        alpha_count = sum(_script_counts(self.buffer))
        if alpha_count >= 45:
            self.decided = True
            if _is_wrong_language(self.buffer, self.target_lang):
                self.suppressed = True
                return ""
            out = self.buffer
            self.buffer = ""
            return out
        return ""

    def flush(self) -> str:
        if self.suppressed or not self.buffer:
            self.buffer = ""
            return ""
        if _is_wrong_language(self.buffer, self.target_lang):
            self.suppressed = True
            self.buffer = ""
            return ""
        out = self.buffer
        self.buffer = ""
        self.decided = True
        return out


#: "577ms", "1.5s", "2m59.56s" — the shape of Groq's reset headers.
_DURATION = re.compile(r"(?:(\d+)m)?([\d.]+)(ms|s)$")


def _reset_seconds(response: httpx.Response) -> float | None:
    """How long until the token bucket refills, from the response headers.

    More reliable than reading the delay out of the error prose: the header is
    always present, including on the successful responses that precede the
    limit. Parsing the message text alone defaulted to a one-second wait and
    the retry hit the same limit immediately.
    """
    raw = response.headers.get("x-ratelimit-reset-tokens") or ""
    match = _DURATION.match(raw.strip())
    if not match:
        return None
    minutes, value, unit = match.groups()
    seconds = float(value) / 1000 if unit == "ms" else float(value)
    if minutes:
        seconds += int(minutes) * 60
    return seconds


def _reasoning(model: str) -> dict[str, str]:
    """Keep gpt-oss's thinking short.

    gpt-oss reasons before it answers, and by default it reasons at length —
    measured here, 2,232 characters of it on a simple question. That thinking
    is charged against the same `max_tokens` as the reply, so with a 900-token
    cap the model used the entire budget deliberating and emitted **no answer
    at all**: a stream of 855 chunks containing nothing a reader could see.

    At "low" the same question reasoned 118 characters and went straight to
    calling the tool it needed. Shorter thinking, an actual answer, and fewer
    tokens against the free tier's 8,000 a minute.

    Only gpt-oss takes this parameter, so it is only sent to gpt-oss.
    """
    return {"reasoning_effort": "low"} if "gpt-oss" in (model or "") else {}


def _merge_tool_call_deltas(
    accumulated: dict[int, dict[str, Any]], deltas: list[dict[str, Any]]
) -> None:
    """Stitch streamed tool calls back together.

    A tool call does not arrive whole. The name comes in one chunk and the
    JSON arguments dribble in across many, keyed by `index`, so they have to be
    concatenated before anything can be parsed. Treating each chunk as a call
    in its own right is the classic way to end up executing nothing.
    """
    for delta in deltas:
        index = delta.get("index", 0)
        slot = accumulated.setdefault(
            index, {"id": "", "function": {"name": "", "arguments": ""}}
        )
        if delta.get("id"):
            slot["id"] = delta["id"]
        function = delta.get("function") or {}
        if function.get("name"):
            slot["function"]["name"] = function["name"]
        if function.get("arguments"):
            slot["function"]["arguments"] += function["arguments"]


async def stream_astrology_response(
    messages: list[dict[str, Any]],
    user_birth_details: dict[str, Any] | None = None,
    preferred_language: str = "bn",
    user_id: Any = None,
    kundli_summary: str | None = None,
):
    """The same reply, delivered as it is written.

    Yields dicts the endpoint turns into server-sent events:

        {"type": "status", "message": …}   while a tool runs
        {"type": "delta",  "text": …}      a piece of the answer
        {"type": "done",   …}              citations, follow-ups, tools used
        {"type": "error",  "message": …}   something the reader can act on

    The tool rounds stream too. Groq sends tool calls as deltas like anything
    else, so there is no need to make an unstreamed call first and then a
    second one to stream the answer — which would cost a whole extra round
    against a budget of 8,000 tokens a minute.

    Control tags are held back by `TagShield`: `[REMEMBER: …]` is a note the
    assistant writes to itself about the reader, and streaming it raw would put
    it on their screen.
    """
    prepared = await _prepare(
        messages, user_birth_details, preferred_language, True, user_id, kundli_summary=kundli_summary
    )
    if "refusal" in prepared:
        refusal = prepared["refusal"]
        yield {"type": "delta", "text": refusal["reply"]}
        yield {
            "type": "done",
            "reply": refusal["reply"],
            "tools_called": refusal.get("tools_called", []),
            "citations": refusal.get("citations", []),
            "suggested_followups": refusal.get("suggested_followups", []),
            "answered": refusal.get("answered", False),
        }
        return

    api_messages = prepared["api_messages"]
    headers = prepared["headers"]
    model = prepared["model"]
    tools_called = prepared["tools_called"]
    citations_map = prepared["citations_map"]
    remembered = prepared["remembered"]
    language = prepared["language"]
    tools = prepared["tools"]

    shield = ai_memory.TagShield()
    lang_guard = _StreamLanguageGuard(language)
    wait_msg = _WAIT_STATUS.get(language, _WAIT_STATUS["en"])
    raw_reply = ""
    rewritten_reply = False

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            for _ in range(MAX_TOOL_ROUNDS):
                payload = {
                    "model": model,
                    "messages": api_messages,
                    **({"tools": tools, "tool_choice": "auto"} if tools else {}),
                    "temperature": 0.3,
                    "max_tokens": MAX_REPLY_TOKENS,
                    "stream": True,
                    **_reasoning(model),
                }

                tool_calls: dict[int, dict[str, Any]] = {}
                content_this_round = ""

                # `_post_groq`'s retry cannot be reused here — that helper
                # buffers a whole response — so the same wait-out is done
                # inline. Without it a streamed answer fell back to canned
                # text on a rate limit that Groq said to wait four seconds for.
                waited = 0.0
                attempts = 0
                while True:
                    payload["model"] = model
                    payload.pop("reasoning_effort", None)
                    payload.update(_reasoning(model))

                    stream_cm = client.stream(
                        "POST", GROQ_CHAT_URL, headers=headers, json=payload
                    )
                    response = await stream_cm.__aenter__()
                    if response.status_code != 429:
                        break

                    body = (await response.aread()).decode("utf-8", "replace")
                    await stream_cm.__aexit__(None, None, None)

                    # A day's allowance does not come back by waiting. This
                    # path builds its own request rather than going through
                    # `_post_groq`, so without this the website — which streams
                    # — kept falling back for the rest of the day while the
                    # non-streaming endpoint had already moved to another
                    # model.
                    if _is_daily_limit(body):
                        _mark_exhausted(model)
                        remaining = [
                            m for m in _available_models(model) if m != model
                        ]
                        if not remaining:
                            raise AIStreamError(429)
                        model = remaining[0]
                        yield {"type": "status", "message": wait_msg}
                        continue

                    delay = _reset_seconds(response)
                    if delay is None:
                        match = _RETRY_AFTER.search(body)
                        delay = float(match.group(1)) if match else 2.0

                    delay = max(delay, MIN_RATE_LIMIT_WAIT)
                    attempts += 1

                    if attempts > MAX_RATE_LIMIT_RETRIES or waited + delay > MAX_RATE_LIMIT_WAIT:
                        logger.warning(
                            "Still rate limited after {} attempt(s) and {:.1f}s; giving up",
                            attempts,
                            waited,
                        )
                        raise AIStreamError(429)

                    logger.info(
                        "Stream rate limited; waiting {:.1f}s (attempt {})", delay, attempts
                    )
                    yield {"type": "status", "message": wait_msg}
                    await asyncio.sleep(delay)
                    waited += delay

                try:
                    if response.status_code >= 400:
                        body = (await response.aread()).decode("utf-8", "replace")
                        logger.warning(
                            "Groq rejected a streamed round ({}); fallback will be used: {}",
                            response.status_code,
                            body[:400],
                        )
                        raise AIStreamError(response.status_code)

                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if not data or data == "[DONE]":
                            continue
                        try:
                            chunk = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        choices = chunk.get("choices") or []
                        if not choices:
                            continue
                        delta = choices[0].get("delta") or {}

                        piece = delta.get("content")
                        if piece:
                            content_this_round += piece
                            raw_reply += piece
                            safe = shield.feed(piece)
                            if safe:
                                guarded = lang_guard.feed(safe)
                                if guarded:
                                    yield {"type": "delta", "text": guarded}

                        if delta.get("tool_calls"):
                            _merge_tool_call_deltas(tool_calls, delta["tool_calls"])
                finally:
                    await stream_cm.__aexit__(None, None, None)

                if not tool_calls:
                    break

                ordered = [tool_calls[i] for i in sorted(tool_calls)]
                api_messages.append(
                    {
                        "role": "assistant",
                        "content": content_this_round or None,
                        "tool_calls": [
                            {
                                "id": c["id"] or f"call_{i}",
                                "type": "function",
                                "function": c["function"],
                            }
                            for i, c in enumerate(ordered)
                        ],
                    }
                )

                for i, call in enumerate(ordered):
                    name = call["function"]["name"]
                    yield {
                        "type": "status",
                        "message": _tool_status_label(name, language),
                    }
                    try:
                        args = json.loads(call["function"]["arguments"] or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    result, cites = await _execute_local_tool(
                        name,
                        args,
                        language,
                        user_id,
                        user_birth_details=prepared.get("user_birth_details"),
                    )
                    tools_called.append(name)
                    for c in cites:
                        citations_map[c["source"]] = c
                    api_messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call["id"] or f"call_{i}",
                            "name": name,
                            "content": result,
                        }
                    )

            # Enforce strict output language on streamed output inside the same HTTP client
            if raw_reply and (lang_guard.suppressed or _is_wrong_language(raw_reply, language)):
                logger.info("Rewriting streamed off-language reply into target={}", language)
                raw_reply = await _rewrite_to_language(client, headers, model, raw_reply, language)
                rewritten_reply = True

    except Exception as exc:  # noqa: BLE001 - the reader gets the local reading
        logger.warning("Streaming failed, falling back to local synthesis: {}", exc)
        fallback = await _local_astrological_fallback(
            prepared["latest_user_text"],
            prepared["custom_rules"],
            prepared["user_birth_details"],
            language,
            resolved_query=prepared.get("resolved_query"),
            chart_tags=prepared.get("chart_tags", ()),
        )
        # Never show wrong-script partial text on fallback
        use_fallback_only = not raw_reply or _is_wrong_language(raw_reply, language)
        if use_fallback_only:
            yield {"type": "delta", "text": fallback["reply"]}
        yield {
            "type": "done",
            "reply": fallback["reply"] if use_fallback_only else raw_reply,
            "tools_called": fallback.get("tools_called", []),
            "citations": fallback.get("citations", []),
            "suggested_followups": fallback.get("suggested_followups", []),
            "answered": False,
        }
        return

    if not rewritten_reply:
        tail = shield.flush()
        guarded_tail = lang_guard.feed(tail) if tail else ""
        guarded_rem = lang_guard.flush()
        emitted_tail = guarded_tail + guarded_rem
        if emitted_tail:
            yield {"type": "delta", "text": emitted_tail}

    # The tags are parsed from the accumulated raw text
    followups: list[str] = []
    clean_lines: list[str] = []
    for line in raw_reply.splitlines():
        if "[FOLLOW_UP:" in line:
            extracted = line.replace("[FOLLOW_UP:", "").replace("]", "").strip()
            if extracted:
                followups.append(extracted)
        else:
            clean_lines.append(line)

    final_content, new_facts = ai_memory.extract("\n".join(clean_lines).strip())
    if user_id and new_facts:
        await ai_memory.save(user_id, ai_memory.merge(remembered, new_facts))

    if rewritten_reply:
        if lang_guard.suppressed:
            # Suppressed opening had withheld all deltas; deliver clean translated reply now
            yield {"type": "delta", "text": final_content}
        else:
            # Early deltas were already flushed; notify stream consumers to replace with clean reply
            yield {"type": "replace", "text": final_content}

    followups = _filter_followups_by_language(followups, language)

    yield {
        "type": "done",
        "reply": final_content,
        "tools_called": list(set(tools_called)),
        "citations": list(citations_map.values()),
        "suggested_followups": followups[:3],
        "answered": True,
    }

