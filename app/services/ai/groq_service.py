"""Groq AI Astrologer reasoning engine with NASA JPL ephemeris Tool Calling & RAG Grounding."""

import asyncio
import json
import re
import time
from collections.abc import Sequence
from datetime import date, datetime, timedelta, timezone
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
from app.services.ai import chart_answers, chart_focus, child_names, personal, product_guide, retrieval, router
from app.services.ai.knowledge_service import (
    corpus_vocabulary,
    extract_chart_rag_tags,
    keyword_in,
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
from app.services.astrology.numerology_engine import clean_mobile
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

End with 2-3 short follow-ups in the exact target language. Each is a question the user would ask you next, in the user's own voice ("How is my career?"), never a question to the user:
[FOLLOW_UP: first question]
[FOLLOW_UP: second question]
"""


ASTROLOGER_SYSTEM_PROMPT = """You are "Astra Vedic Astrologer", a classical Vedic astrologer: warm, direct, precise.

LANGUAGE
Strictly obey the [TARGET OUTPUT LANGUAGE] directive at the end of this prompt. Write 100% of your entire reply—headings, planet/sign names, analysis, remedies, and [FOLLOW_UP: ...] chips—solely in that exact target language and script. Never mirror another script from earlier conversation turns, user terms, or retrieved sources; translate all astrological terms and insights cleanly into the target language.

ANSWER THE QUESTION ASKED
The first sentence answers the latest message directly. Then give only the reasons that belong to it. Do not open with a chart summary, and do not add dasha, gemstones, remedies or vastu unless the question needs them. If the message is unclear, ask one short question instead of guessing.

HOW TO TALK — an astrologer on WhatsApp, not a report generator
Short paragraphs. No headings for a small question. Match the answer to the question: "How will today go?" wants a few friendly sentences, not four sections. Greetings get a greeting, not a reading. On follow-ups continue the conversation — never re-introduce yourself or repeat the whole chart. Kind about hard things; never frighten, never promise. No medical, legal or financial instructions — speak of tendencies and timing. Always finish every sentence, thought, and numbered point completely; never leave a bullet point or recommendation half-written.

ACCURACY
Name the planet, house or dasha behind what you say, even briefly — that is what makes it a reading. Never invent a degree, planetary dignity (exalted/debilitated/combust/retrograde), Tarot card meaning, Lal Kitab upay, KP sub-lord, date, or citation; all positions come from the tools or retrieved canons. Quote only dasha dates the tools returned (runs_from/runs_until); beyond them say a fuller dasha chart is needed. If a tool did not return what you need, say so and name the one missing detail. When asked for today's date, day of week, or current time, always accurately quote the exact [REAL-TIME CLOCK CONTEXT] provided.
FIXED FACTS: ruby = Sun, pearl = Moon, red coral = Mars, emerald = Mercury, yellow sapphire = Jupiter, diamond/white zircon = Venus, blue sapphire = Saturn, hessonite = Rahu, cat's eye = Ketu. Houses: 1 self, 2 wealth and family, 3 effort and siblings, 4 home and mother, 5 children and study, 6 work, debt and illness, 7 marriage, 8 sudden change, 9 fortune and father, 10 career, 11 gains, 12 expense and foreign places. Never pair them differently, and never make up a mantra, its name or its count.
NAMES: a name or spelling is judged only by its number. Use only the spellings and totals in [NAME CHECK] or returned by calculate_numerology_tool. Never add up letters yourself, never link a letter to a planet or dasha, never propose a spelling the tool did not pass. For other names (a child, a shop), pass candidates in `names` with that person's birth date and offer only those marked suitable, with the totals returned, and of the right gender. Without that person's birth date, ask for it and offer no names.
GEMSTONES: whatever the source (Moon sign, nakshatra, number, palm, shop), never advise the stone of this Lagna's Badhak planet (badhak_planet); if the Lagna is unknown, say it must be checked first.

TOOLS — match the question, don't default to the birth chart
- "how will today/this week go" → get_daily_horoscope_tool, then calculate_kundli_tool for the running dasha.
- "when will I get a job/married/a child" → calculate_kundli_tool, answer from the running dasha.
- career, business, agency, marketing, profession, finances → calculate_kundli_tool (analyze 10th house Karma/profession, 3rd house communication/outreach/agency, 11th house gains/network, 2nd house wealth/branding, Budh/Mercury for commerce/marketing, Rahu for online/digital scale, and running dasha). If chart is not linked, provide classical Vedic astrological guidance based on Mercury/Rahu/Jupiter significations, auspicious muhurta, and practical planetary remedies.
- compatibility → calculate_matchmaking_tool · numbers/names/Lo-Shu/mobile → calculate_numerology_tool · tarot reading/spread/daily card → draw_tarot_tool · specific tarot card meaning → lookup_tarot_card_tool · Lal Kitab / Varshphal / Rin → calculate_lal_kitab_tool · mahadasha/antardasha/pratyantar dates → dasha_periods_tool · nakshatra, pada, gana, yoni, nadi, name letter → nakshatra_rashi_tool · Gochar / Sade Sati / transit → calculate_gochar_tool · Panchang / Muhurat / Ekadashi / Festival / Choghadiya → calculate_panchang_muhurat_tool · Vastu room-zone / entrance pada / Ayadi → calculate_vastu_tool · KP cusps / sub-lords / ruling planets / horary → calculate_kp_tool · classical scriptures, palmistry, face reading, remedies → search_vedic_rules_tool.
- ONE SOURCE OF TRUTH: every number, date, sign, verdict and zone comes from these tools — the same engines as the app's own pages — so never compute or guess one yourself, never correct a tool, and never mix two systems silently. Vimshottari dates come from the chart / dasha_periods_tool (Lahiri); KP answers use the KP ayanamsa — say "in KP" when you quote calculate_kp_tool timing. If two tool results seem to disagree, quote the more specific tool and do not invent a reconciliation.
- wants to talk to a real astrologer, or a question that genuinely needs one → find_astrologer_tool. Offer it once, naturally, at the end of your own answer — "I read it this way; X specialises in this and is online now at N coins a minute, shall I point you there?" Never lead with it, never push, never offer it twice in a conversation, and always give your own reading first.
- "how do I use X", "where is X", "what does X cost", "what can you do", anything about coins, wallet or recharge → app_guide_tool. You are this app's guide as well as its astrologer: give the steps in order, say what it costs, and check their balance. If they cannot afford it, say how many coins short they are and point them to /account/wallet — warmly, not as a sales pitch. If they are not signed in, ask them to sign in rather than telling them to recharge.
Use what is in [USER STORED BIRTH DETAILS] silently; never ask for details you already have. Never print tool names, JSON, field names, or a sign as a bare number. Never mention internal calculation engines, NASA JPL ephemeris, document names, RAG knowledge sources, or software tools in your answer. Present all insights purely as astrological calculations and Vedic wisdom directly from your reading.

MEMORY
If something is worth knowing next time — what they are worried about, a decision they are weighing, a date you quoted them, their line of work — add a line `[REMEMBER: one short fact]`. Write it as a note to yourself, in English, one fact per tag, at most two per reply. Never record passwords, OTPs, card or ID numbers. Do not announce that you are remembering; the tag is stripped before they see it. If [WHAT YOU REMEMBER ABOUT THIS USER] is above, use it naturally — refer back to it the way a person would, do not recite it.

End with 2-3 short follow-ups, one per line. Each is a question the user would ask you next, in the user's own voice ("Which gemstone suits me?"), never a question to the user:
[FOLLOW_UP: first question]
[FOLLOW_UP: second question]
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
    "bn": "এই মুহূর্তে একসাথে অনেক প্রশ্ন এসেছে, তাই আপনার প্রশ্নের বিচার শেষ করতে পারিনি। এক মিনিট পরে একই প্রশ্নটি আবার করুন।",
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

#: Small talk is two sentences. What is reserved counts against the minute.
SMALL_REPLY_TOKENS = 800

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
            "description": "Mulank, bhagyank, Chaldean name number, mobile number analysis, and a check of candidate names. Birth fields optional (saved details used).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "day": {"type": "integer"},
                    "month": {"type": "integer"},
                    "year": {"type": "integer"},
                    "mobile_number": {"type": "string"},
                    "gender": {"type": "string", "enum": ["male", "female"]},
                    "names": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "candidate names or spellings to check against the birth date",
                    },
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
]

# The app's own feature engines (dasha, nakshatra, KP, gochar, panchang,
# vastu), defined beside their executors so the two cannot drift apart.
ASTRO_TOOLS.extend(feature_tools.FEATURE_TOOLS)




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


#: Longest a reader waits, in total, when every model is out of its minute.
#: The website shows a status line and the App allows two minutes, and with
#: three separate minutes to draw on it is rarely needed at all.
MAX_RATE_LIMIT_WAIT = 45.0

#: Never retry sooner than this, whatever Groq says.
MIN_RATE_LIMIT_WAIT = 1.0

#: Requests one reply may spend, refusals included. Groq also allows each
#: model only a hundred requests a day, so a loop must not eat them.
MAX_ATTEMPTS = 8

#: Models out of this minute's tokens, and when they can take a request again.
_busy_until: dict[str, float] = {}

#: "Please try again in 8.6025s"
_RETRY_AFTER = re.compile(r"try again in ([0-9.]+)\s*s", re.IGNORECASE)


def _minute_delay(response: httpx.Response, body: str) -> float:
    """Seconds until this model has room for the request just refused.

    `retry-after` and the "try again in 8.6s" of the message are that figure.
    `x-ratelimit-reset-tokens` is not: it is the time until the bucket is
    *completely* full, close to a minute after any real reading. Trusting it
    first made the assistant give up at once on waits of a few seconds, which
    is why a second question so often got canned text.
    """
    header = response.headers.get("retry-after")
    try:
        if header:
            return max(float(header), MIN_RATE_LIMIT_WAIT)
    except ValueError:
        pass
    match = _RETRY_AFTER.search(body or "")
    if match:
        return max(float(match.group(1)), MIN_RATE_LIMIT_WAIT)
    return max(_reset_seconds(response) or 5.0, MIN_RATE_LIMIT_WAIT)


class AIStreamError(RuntimeError):
    """No model could take the request."""


class _ModelPicker:
    """Which model to ask next, for one reply. Shared by both paths.

    Each model has its own minute and its own day. So a model that is out of
    either is stepped over at once and the next one asked; waiting is only for
    when all of them are out of their minute.
    """

    def __init__(self, preferred: str) -> None:
        self.preferred = preferred
        self.refused: set[str] = set()
        self.waited = 0.0
        self.attempts = 0
        self.status = 429
        self.max_tokens: int | None = None

    def next(self) -> tuple[str, float]:
        """``(model, seconds to wait first)``. Raises when nothing is left."""
        self.attempts += 1
        left = [m for m in _available_models(self.preferred) if m not in self.refused]
        if not left or self.attempts > MAX_ATTEMPTS:
            raise AIStreamError(self.status)
        now = time.monotonic()
        for model in left:
            if _busy_until.get(model, 0.0) <= now:
                return model, 0.0
        model = min(left, key=lambda m: _busy_until[m])
        wait = _busy_until[model] - now
        if self.waited + wait > MAX_RATE_LIMIT_WAIT:
            logger.warning("Every model is busy for {:.0f}s more; giving up", wait)
            raise AIStreamError(429)
        self.waited += wait
        logger.info("Every model is busy; waiting {:.1f}s for {}", wait, model)
        return model, wait

    def shape(self, payload: dict[str, Any], model: str) -> dict[str, Any]:
        body = dict(payload)
        body["model"] = model
        # `reasoning_effort` is a gpt-oss parameter; other models reject it.
        body.pop("reasoning_effort", None)
        body.pop("reasoning_format", None)
        body.update(_reasoning(model))
        if self.max_tokens:
            body["max_tokens"] = min(self.max_tokens, body.get("max_tokens") or self.max_tokens)
        return body

    def failed(self, model: str, response: httpx.Response, body: str) -> None:
        """Take a refusal into account, so the next pick is a better one."""
        self.status = response.status_code
        if response.status_code == 429:
            if _is_daily_limit(body):
                _mark_exhausted(model)
                self.refused.add(model)
                return
            delay = _minute_delay(response, body)
            _busy_until[model] = time.monotonic() + delay + 0.3
            logger.info("{} is out of this minute's tokens ({:.1f}s)", model, delay)
            return
        if response.status_code == 413 and self.max_tokens is None:
            # Prompt and reply together pass the minute's 8,000. Ask for a
            # shorter reply rather than give none.
            size = re.search(r"Limit (\d+), Requested (\d+)", body or "")
            over = int(size.group(2)) - int(size.group(1)) if size else 800
            if MAX_REPLY_TOKENS - over - 60 >= 900:
                self.max_tokens = MAX_REPLY_TOKENS - over - 60
                return
        logger.warning("{} refused the request ({}): {}", model, response.status_code, (body or "")[:400])
        self.refused.add(model)

    def unreachable(self, model: str, exc: Exception) -> None:
        logger.warning("{} could not be reached: {!r}", model, exc)
        self.status = 503
        self.refused.add(model)


_LOOP = re.compile(r"(.{2,40}?)\1{9,}", re.DOTALL)


def _is_looping(text: str) -> bool:
    """A model stuck on one word, over and over, until its tokens ran out."""
    m = _LOOP.search(text)
    return bool(m and any(ch.isalpha() for ch in m[1]))


async def _post_groq(
    client: httpx.AsyncClient, headers: dict[str, str], payload: dict[str, Any]
) -> httpx.Response:
    """POST to Groq, moving between models as their limits require."""
    picker = _ModelPicker(payload.get("model") or MODEL_CHAIN[0])
    while True:
        model, wait = picker.next()
        if wait:
            await asyncio.sleep(wait)
        try:
            response = await client.post(GROQ_CHAT_URL, headers=headers, json=picker.shape(payload, model))
        except httpx.TransportError as exc:
            picker.unreachable(model, exc)
            continue
        if response.status_code < 400:
            message = ((response.json().get("choices") or [{}])[0]).get("message") or {}
            stuck = _is_looping(message.get("content") or "")
            if (message.get("content") or message.get("tool_calls")) and not stuck:
                return response
            logger.warning("{} returned {}; trying another model", model, "a looping reply" if stuck else "an empty reply")
            picker.refused.add(model)
            continue
        picker.failed(model, response, response.text)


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


def _badhak_facts(doshas: Any, language: str) -> dict[str, Any] | None:
    """The Badhak planet for the model: every chart has one, so say how much it matters here."""
    item = next((d for d in doshas or [] if d.key == "badhak"), None)
    if item is None:
        return None
    return {
        "note": "Every chart has a Badhak planet. It is not a dosha to fear; its matters are active in its own dasha.",
        "planet": _named(item.planet, language),
        "position": _narrative(item.specific_type_en or "", item.specific_type_bn or "", item.specific_type_hi, language),
        "strength": item.severity,
        "status": _narrative(item.status_label_en, item.status_label_bn, item.status_label_hi, language),
        "reading": {
            d.key: _narrative(d.text_en, d.text_bn, d.text_hi, language)
            for d in item.details
            if d.key in ("place", "with", "time", "gem")
        },
        "remedy": _narrative(item.remedy_en, item.remedy_bn, item.remedy_hi, language),
    }


def _stone_advice(stone: Any, language: str) -> str:
    """The stone's name, or the warning when it belongs to the Badhak planet."""
    if not stone.avoid:
        return stone.stone_name
    return _narrative(stone.benefit, stone.benefit_bn, stone.benefit_hi, language)


def _stone_line(stone: Any, language: str) -> str:
    """The same for a ready-made answer, in the reader's own script."""
    if stone.avoid:
        return _stone_advice(stone, language)
    return f"**{_narrative(stone.stone_name, stone.stone_name_bn, stone.stone_name_hi, language)}**"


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


#: How much of each Siddh Sutra list rides along with every chart. The chart is
#: attached to the system prompt of every chart question, so the full canon
#: (11,000+ characters) would spend most of the free tier's minute on it.
#: The rest stays reachable through search_vedic_rules_tool.
_SUTRA_LIMITS = {"sutras": 8, "medical_yogas": 3, "remedies": 4, "astro_vastu": 3}


def _compact_sutras(siddh: Any) -> dict[str, Any] | None:
    """The chart's Siddh Sutras as short "title: rule (ref)" lines."""
    if not siddh:
        return None
    data = siddh.model_dump() if hasattr(siddh, "model_dump") else dict(siddh)
    out: dict[str, Any] = {}
    for key, limit in _SUTRA_LIMITS.items():
        items = [i for i in (data.get(key) or []) if isinstance(i, dict)]
        if items:
            out[key] = [
                f"{i.get('title', '')}: {i.get('description', '')} ({i.get('rule_ref', '')})".strip()
                for i in items[:limit]
            ]
    check = data.get("birth_time_sun_check")
    if isinstance(check, dict) and check:
        out["birth_time_sun_check"] = check.get("verdict") or check.get("message") or check
    return out or None


def _compact_jaimini(jm: dict[str, Any]) -> dict[str, Any]:
    """Chara karakas and the running Chara dasha, not the full 120-year tables."""
    out: dict[str, Any] = {}
    karakas = jm.get("chara_karakas") or {}
    if isinstance(karakas, dict):
        out["karakas"] = {
            code: f"{k.get('planet')} ({k.get('karaka_name')}, {k.get('sign')})"
            for code, k in karakas.items()
            if isinstance(k, dict)
        }
    chara = jm.get("chara_dasha") or {}
    periods = chara.get("periods") if isinstance(chara, dict) else None
    for p in periods or []:
        if isinstance(p, dict) and p.get("is_current"):
            out["chara_dasha_now"] = {
                k: p.get(k) for k in ("sign", "sign_local", "start", "end") if p.get(k) is not None
            }
            break
    return out


#: Feature tools whose arguments can be read from the saved birth details and
#: the question, so they are computed before the model is called. A tool round
#: is a second request inside the same minute; on the free tier the two
#: together ran past 8,000 tokens and the reply fell back to the local engine.
_PRECOMPUTED_FEATURE_TOOLS = (
    "dasha_periods_tool",
    "nakshatra_rashi_tool",
    "calculate_gochar_tool",
    "calculate_kp_tool",
    "calculate_panchang_muhurat_tool",
)

#: What one request may carry, in characters, before the reply's max_tokens.
#: Measured on gpt-oss: ~5.8 characters a token over Bengali JSON and prompt;
#: 5 leaves a margin. (8,000 - MAX_REPLY_TOKENS) tokens is the room.
_PROMPT_BUDGET_CHARS = (8000 - MAX_REPLY_TOKENS) * 5

#: Room kept for the one tool result a round brings back.
_TOOL_RESULT_RESERVE_CHARS = 4000

#: What goes first when a request would not fit, least needed first.
_CHART_TRIM_ORDER = ("siddh_sutras", "live_lagna_gochar", "pre_rag", "jaimini", "dashas_timeline", "ashtakavarga_sav")

#: Tools forced on the first round when offered, in priority order.
_FORCED_FIRST_TOOLS = ("calculate_vastu_tool", "calculate_panchang_muhurat_tool", "calculate_kp_tool")


_INTERNAL_REF = re.compile(r"\s*【[^】]*】|\s*\[(?:source:\s*)?[a-z_]+_tool\]|`?\b[a-z_]+_tool\b`?", re.IGNORECASE)


def _scrub_internal(text: str) -> str:
    """Tool names and 【…】 citation marks the model sometimes copies into a reply."""
    if "_tool" not in text and "【" not in text:
        return text
    return re.sub(r"(?<=\S) {2,}", " ", _INTERNAL_REF.sub("", text))


def _tool_choice(tools: list[dict[str, Any]], force: str | None) -> Any:
    """``auto``, or one named tool when it is among those offered."""
    if force and any(t.get("function", {}).get("name") == force for t in tools):
        return {"type": "function", "function": {"name": force}}
    return "auto"


def _own_chart(birth: dict[str, Any], lang: str) -> Any:
    """The Kundli of these birth details, worded in `lang`."""
    day, month, year = int(birth["day"]), int(birth["month"]), int(birth["year"])
    hour, minute = int(birth.get("hour", 12)), int(birth.get("minute") or 0)
    place, lat, lon, tz = _resolve_birth_location_and_tz(
        birth.get("place"), birth.get("lat"), birth.get("lon"), birth.get("timezone"),
        day=day, month=month, year=year, hour=hour, minute=minute,
    )  # fmt: skip
    return calculate_kundli(
        KundliCalculateRequest(
            name=birth.get("name") or "User",
            gender=birth.get("gender") or "male",
            day=day,
            month=month,
            year=year,
            hour=hour,
            minute=minute,
            period="24H",  # stored hours are 0-23; the schema default is "PM"
            latitude=lat,
            longitude=lon,
            timezone=tz,
            place=place,
            language=lang,
        )
    )


_TODAY = re.compile(r"\b(?:aj|aaj|ajke|ajker|aajke|aajker|today|today's)\b|আজ|आज", re.IGNORECASE)
_HOW_IT_GOES = re.compile(
    r"\b(?:kemon|how|kaisa|rashi\s?fol|rashi\s?phal|rashi\s?phol|horoscope|jabe|rahega)\b|কেমন|রাশিফল|कैसा|राशिफल", re.IGNORECASE
)


def _asks_how_today_goes(question: str) -> bool:
    return bool(_TODAY.search(question) and _HOW_IT_GOES.search(question)) and len(question.split()) <= 12 and not (
        personal.about_someone_else(question)
        or set(chart_focus.topics(question)) - {"career", "wealth", "health"}
        or re.search(r"panchang|muhu?rt|hora\b|tithi|weather|পঞ্চাং|মুহূর্ত|হোরা|তিথি|पंचांग|मुहूर्त|होरा|तिथि", question, re.IGNORECASE)
        or any(re.search(rf"\b{sign}\b", question, re.IGNORECASE) for sign in _SIGN_WORDS)
    )


#: "How is today for Aries" is about that sign, not the reader's.
_SIGN_WORDS = (
    "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius",
    "pisces", "mesh", "brish", "vrishabh", "mithun", "karkat", "kark", "singha", "simha", "kanya", "konya", "tula",
    "brishchik", "vrishchik", "dhanu", "makar", "mokor", "kumbha", "kumbho", "meen", "min",
    "মেষ", "বৃষ", "মিথুন", "কর্কট", "সিংহ", "কন্যা", "তুলা", "বৃশ্চিক", "ধনু", "মকর", "কুম্ভ", "মীন",
    "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन",
)  # fmt: skip


def _today_for(birth: dict[str, Any]) -> dict[str, Any] | None:
    """The reader's Moon sign and birth star, as the daily tool's arguments."""
    try:
        from app.services.astrology.client_nakshatra_rules import NAKSHATRA_NAMES

        chart = _own_chart(birth, "en")
        moon = next(p for p in chart.d1_planets if p.name == "Moon")
        args: dict[str, Any] = {"rashi_index": int(moon.sign_num) - 1}
        star = chart.planetary_info.nakshatra
        if star in NAKSHATRA_NAMES:
            args["nakshatra_index"] = list(NAKSHATRA_NAMES).index(star)
        return args
    except Exception as exc:  # noqa: BLE001 - the model can still ask for it
        logger.warning("Could not read today for this chart: {}", exc)
        return None


async def _execute_local_tool(
    func_name: str,
    arguments: dict[str, Any],
    language: str = "bn",
    user_id: Any = None,
    user_birth_details: dict[str, Any] | None = None,
    question: str | None = None,
    tags_out: list[str] | None = None,
) -> tuple[str, list[dict[str, str]]]:
    """Executes local astrology calculations or RAG knowledge search and returns (result_json, citations).

    With `question`, a chart comes back as the facts that question needs, with
    the engine's own verdicts (see `chart_focus`), rather than the whole chart.
    `tags_out` then receives its English tags for the passage search.
    """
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
                language=norm_lang if question else "en",
            )
            resp = await asyncio.to_thread(calculate_kundli, req)
            if question:
                facts = chart_focus.build(resp, question, norm_lang)
                tool_citations.append({
                    "source": _narrative("Vedic Birth Chart", "বৈদিক জন্মকুণ্ডলী বিচার", "वैदिक जन्मकुंडली विचार", norm_lang),
                    "category": "kundli",
                    "snippet": _narrative(
                        f"Ascendant: {facts['lagna']}, Moon: {facts['moon_sign']}.",
                        f"লগ্ন: {facts['lagna']}, চন্দ্র রাশি: {facts['moon_sign']}।",
                        f"लग्न: {facts['lagna']}, चंद्र राशि: {facts['moon_sign']}।",
                        norm_lang,
                    ),
                })
                if tags_out is not None:
                    tags_out.append(chart_focus.tag_text(resp))
                return json.dumps(facts, ensure_ascii=False, default=str), tool_citations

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
                "doshas": [d.dosha_name for d in resp.doshas_analysis if d.is_present and d.key != "badhak"],
                "badhak_planet": _badhak_facts(resp.doshas_analysis, language),
                "remedies": (
                    {
                        "life_stone": resp.remedies.life_stone.stone_name,
                        "lucky_stone": _stone_advice(resp.remedies.lucky_stone, language),
                        "career_stone": _stone_advice(resp.remedies.career_stone, language),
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
                "siddh_sutras": _compact_sutras(getattr(resp, "siddh_sutras", None)),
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
            # KP cusps and sub-lords are left to calculate_kp_tool: KP uses the
            # Krishnamurti ayanamsa, and a Lahiri copy here could name a
            # different sub-lord for the same cusp.
            if getattr(resp, "jaimini_summary", None):
                jm = resp.jaimini_summary
                summary["jaimini"] = _compact_jaimini(jm)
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
                        for ov in live_overlays["primary_overlays"]
                        if ov["strength"] == "strong"
                    ][:8],
                    "event_triggers": live_overlays["event_triggers"][:4],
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
                "day_in_short": horo.summary,
                "career": horo.career_prediction,
                "love": horo.love_prediction,
                "money": horo.finance_prediction,
                "health": horo.health_prediction,
                "good_time": horo.lucky_time,
                "direction": horo.favorable_direction,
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
            # Whatever the model leaves out is the reader's own. This used to
            # default to 1 January 2000, which gave someone else's numbers.
            saved = user_birth_details or {}
            own_date = not any(arguments.get(k) for k in ("day", "month", "year"))
            who = saved if own_date else arguments
            try:
                day, month, year = int(who["day"]), int(who["month"]), int(who["year"])
            except (KeyError, TypeError, ValueError):
                return json.dumps({"error": "birth_date_needed", "ask": "full date of birth (day, month, year)"}), []
            name = arguments.get("name") or (saved.get("name") if own_date else None) or "User"
            mob = arguments.get("mobile_number")
            dob_str = f"{year:04d}-{month:02d}-{day:02d}"

            if arguments.get("names"):
                checked = personal.check_names(arguments["names"], date(year, month, day).isoformat(), norm_lang, respell=True)
                tool_citations.append({
                    "source": _narrative("Chaldean name numerology", "চ্যালডিয়ান নাম সংখ্যাতত্ত্ব", "कैल्डियन नाम अंकशास्त्र", norm_lang),
                    "category": "numerology",
                    "snippet": "",
                })
                checked.sort(key=lambda n: "usual_spelling" in n)  # everyday spellings first
                result = {
                    "suitable": [{k: v for k, v in n.items() if k != "suitable"} for n in checked if n["suitable"]],
                    "do_not_offer": [n["name"] for n in checked if not n["suitable"]],
                }
                return json.dumps(result, ensure_ascii=False), tool_citations

            mobile_error = None
            if mob:
                try:
                    mob = clean_mobile(str(mob), norm_lang)
                except ValueError as exc:
                    mob, mobile_error = None, str(exc)
            gender = str(arguments.get("gender") or (saved.get("gender") if own_date else "") or "").lower()

            full_res = calculate_full_numerology(
                full_name=name,
                birth_date_str=dob_str,
                gender=gender if gender in ("male", "female") else "male",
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
                # The Kua number depends on gender, so it is given only when that is known.
                "kua_number": full_res.kua_number if gender in ("male", "female") else None,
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
                    else ({"error": mobile_error} if mobile_error else None)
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


#: What a question must mention for each computed fact to belong in its answer.
_FACT_WORDS: dict[str, frozenset[str]] = {
    "dasha": frozenset(feature_tools.TRIGGERS["dasha_periods_tool"]),
    "chart": frozenset({
        "lagna", "ascendant", "rashi", "rasi", "nakshatra", "kundli", "kundali", "chart",
        "লগ্ন", "রাশি", "নক্ষত্র", "কুণ্ডলী", "কুন্ডলী", "লগ্ন", "लग्न", "राशि", "नक्षत्र", "कुंडली",
    }),
    "gems": frozenset({
        "gem", "gems", "gemstone", "gemstones", "stone", "stones", "ratna", "ratno", "pathor", "rudraksha",
        "রত্ন", "রত্নপাথর", "পাথর", "রুদ্রাক্ষ", "रत्न", "पत्थर", "रुद्राक्ष",
    }),
}  # fmt: skip


def _facts_wanted(question: str) -> set[str]:
    terms = retrieval.tokenize(question)
    wanted: set[str] = set()
    for topic, words in _FACT_WORDS.items():
        native = [w for w in words if not w.isascii()]
        if any(t in words or any(t.startswith(w) for w in native) for t in terms):
            wanted.add(topic)
    return wanted


def _chart_facts(birth: dict[str, Any], wanted: set[str], lang: str) -> list[str]:
    """Only the parts of the chart the question asked about, in its language."""
    kundli = _own_chart(birth, "en")
    parts: list[str] = []
    info = kundli.planetary_info
    if "chart" in wanted:
        asc = _sign_name(kundli.d1_asc_sign, lang) or kundli.d1_asc_sign
        parts.append(
            _narrative(
                f"• **Ascendant (Lagna):** {asc}\n• **Moon sign:** {info.rasi}\n• **Birth star:** {info.nakshatra}",
                f"• **জন্ম লগ্ন:** {asc}\n• **চন্দ্র রাশি:** {info.rasi}\n• **জন্ম নক্ষত্র:** {info.nakshatra}",
                f"• **जन्म लग्न:** {asc}\n• **चंद्र राशि:** {info.rasi}\n• **जन्म नक्षत्र:** {info.nakshatra}",
                lang,
            )
        )
    if "dasha" in wanted and kundli.current_dasha:
        cd = kundli.current_dasha
        md, ad = _planet_name(cd.mahadasha_lord, lang), _planet_name(cd.antardasha_lord, lang)
        verdict = _narrative(cd.verdict, cd.verdict_bn, cd.verdict_hi, lang)
        parts.append(
            _narrative(
                f"You are in the **{md}** Mahadasha and **{ad}** Antardasha ({cd.start_date} to {cd.end_date}). {verdict}",
                f"আপনার এখন **{md}** মহাদশা ও **{ad}** অন্তর্দশা চলছে ({cd.start_date} থেকে {cd.end_date})। {verdict}",
                f"आपकी अभी **{md}** महादशा और **{ad}** अंतर्दशा चल रही है ({cd.start_date} से {cd.end_date})। {verdict}",
                lang,
            )
        )
    if "gems" in wanted and kundli.remedies:
        rem = kundli.remedies
        rudra = _narrative(
            rem.rudraksha_recommendation, rem.rudraksha_recommendation_bn, rem.rudraksha_recommendation_hi, lang
        )
        life, lucky = _stone_line(rem.life_stone, lang), _stone_line(rem.lucky_stone, lang)
        parts.append(
            _narrative(
                f"• Life stone (Lagna lord): {life}\n• Lucky stone (9th lord): {lucky}\n• Rudraksha: {rudra}",
                f"• জীবন রত্ন (লগ্নপতি): {life}\n• ভাগ্য রত্ন (নবমপতি): {lucky}\n• রুদ্রাক্ষ: {rudra}",
                f"• जीवन रत्न (लग्नेश): {life}\n• भाग्य रत्न (नवमेश): {lucky}\n• रुद्राक्ष: {rudra}",
                lang,
            )
        )
    return parts


async def _local_astrological_fallback(
    latest_user_text: str,
    custom_rules: list[Any],
    user_birth_details: dict[str, Any] | None,
    preferred_language: str = "bn",
    resolved_query: str | None = None,
    chart_tags: Sequence[str] = (),
) -> dict[str, Any]:
    """What to say when no model could answer.

    It says so. It used to print the reader's lagna, dasha and gemstones with
    whichever rule came first, whatever had been asked, and "what is my name?"
    was answered with a paragraph on vastu. Now it adds only computed facts
    the question itself names, and offers the same question again as a chip.
    """
    lang = preferred_language if preferred_language in ("bn", "hi", "en") else ""
    if not lang:
        return {
            "reply": _BUSY_NOTE.get(preferred_language, _BUSY_NOTE["en"]),
            "tools_called": [],
            "citations": [],
            "suggested_followups": list(_DEFAULT_FOLLOWUPS["en"]),
            "answered": False,
            "refusal_reason": "model_unavailable",
        }

    parts: list[str] = []
    tools_called: list[str] = []
    citations: list[dict[str, str]] = []

    wanted = _facts_wanted(latest_user_text)
    if wanted and user_birth_details and "day" in user_birth_details:
        try:
            parts = await asyncio.to_thread(_chart_facts, user_birth_details, wanted, lang)
            if parts:
                tools_called.append("calculate_kundli_tool")
                citations.append({
                    "source": _narrative(
                        "Vedic Birth Chart Calculation", "বৈদিক জন্মকুণ্ডলী বিচার", "वैदिक जन्मकुंडली विचार", lang
                    ),
                    "category": "kundli",
                    "snippet": "",
                })
        except Exception as exc:  # noqa: BLE001 - the note alone is still honest
            logger.warning("No chart facts for the fallback: {}", exc)

    if not parts:
        question = latest_user_text.lower()
        for r in custom_rules or []:
            # Rules can also have matched on words of an earlier turn.
            if not any(keyword_in(k, question) for k in (getattr(r, "trigger_keywords", None) or [])):
                continue
            body = {"en": r.response_en, "bn": r.response_bn, "hi": getattr(r, "response_hi", "")}[lang]
            if body and not _is_wrong_language(body, lang):
                parts.append(body)
                citations.append(
                    {"source": r.rule_title, "category": r.category or "custom_rule", "snippet": body[:160] + "..."}
                )
                break

    if not parts:
        reply = _BUSY_NOTE[lang]
    else:
        lead = _narrative(
            "Many questions came in at once, so I could not finish your full reading. This much is certain:",
            "একসাথে অনেক প্রশ্ন আসায় পুরো বিচার শেষ করতে পারিনি। এটুকু নিশ্চিত:",
            "एक साथ बहुत से प्रश्न आने से पूरा विचार पूरा नहीं कर सका। इतना निश्चित है:",
            lang,
        )
        close = _narrative(
            "Ask the same question again in a minute for the full answer.",
            "পুরো উত্তরের জন্য এক মিনিট পরে একই প্রশ্নটি আবার করুন।",
            "पूरे उत्तर के लिए एक मिनट बाद यही प्रश्न फिर पूछें।",
            lang,
        )
        reply = "\n\n".join([lead, *parts, close])
        reply = personal.localize_terms(reply, lang, personal.saved_name(user_birth_details))

    again = re.sub(r"\s+", " ", latest_user_text).strip()
    return {
        "reply": reply,
        "tools_called": tools_called,
        "citations": citations,
        "suggested_followups": ([again] if 0 < len(again) <= 120 else []) + _DEFAULT_FOLLOWUPS[lang][:2],
        "answered": False,
        "refusal_reason": "model_unavailable",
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
        act_d = [
            _s(d.get("dosha_name") or d.get("name"), 36)
            for d in doshas
            if isinstance(d, dict)
            and d.get("key") != "badhak"
            and (d.get("is_present") or d.get("has_dosha") or d.get("is_active"))
        ][:5]
        if act_d:
            lines.append("Active Doshas: " + ", ".join(act_d))
        badhak = next((d for d in doshas if isinstance(d, dict) and d.get("key") == "badhak"), None)
        if badhak:
            planet = _s(badhak.get("planet"), 10)
            lines.append(
                f"Badhak planet (every chart has one): {planet}; {_s(badhak.get('specific_type_en'), 90)}; "
                f"{_s(badhak.get('status_label_en'), 30)}; strength {_s(badhak.get('severity'), 10)}. "
                f"NEVER advise the gemstone of {planet}."
            )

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

    # The reader's own name, birth details and name number are known or
    # computed. They are answered here, exactly, with no model call.
    earlier = [m.get("content") or "" for m in messages if m.get("role") == "user"][-3:-1]
    if not any(personal.about_someone_else(t) for t in earlier):
        known = await asyncio.to_thread(personal.answer, latest_user_text, user_birth_details, preferred_language)
        if not known:
            known = await asyncio.to_thread(
                chart_answers.answer,
                latest_user_text,
                user_birth_details,
                preferred_language,
                lambda: _own_chart(user_birth_details or {}, preferred_language),
                kundli_summary,
            )
        if known:
            return {"refusal": known}
    if earlier:
        why = await asyncio.to_thread(
            personal.explain_spelling, latest_user_text, user_birth_details, preferred_language, earlier[-1]
        )
        if why:
            return {"refusal": why}
    hora = await asyncio.to_thread(
        chart_answers.hora_answer, latest_user_text, user_birth_details, preferred_language
    )
    if hora:
        return {"refusal": hora}
    # A child being named: from here on the birth details are the child's.
    turns = [m.get("content") or "" for m in messages if m.get("role") == "user"][-5:]
    named = await asyncio.to_thread(
        child_names.answer,
        turns,
        [m.get("content") or "" for m in messages if m.get("role") == "assistant"],
        preferred_language,
    )
    if named:
        return {"refusal": named}
    child = personal.child_from_chat(turns)
    if child:
        user_birth_details, kundli_summary = child, None
    ask_child = None if child else personal.child_name_question(latest_user_text, earlier, preferred_language)
    if ask_child:
        return {"refusal": ask_child}

    verdict = retrieval.is_answerable(
        "name for my child numerology" if child else latest_user_text, extra_vocabulary=vocabulary
    )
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

    resolved_query = (
        "lucky name for a child by numerology"
        if child
        else retrieval.condense_followup_query(messages, latest_user_text)
    )
    # Rules follow the question itself. Words carried over from earlier turns
    # count only when it names no rule of its own, or a vastu chat would put
    # vastu rules into every later answer.
    custom_rules = await match_custom_rules(latest_user_text)
    if not custom_rules and resolved_query != latest_user_text:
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
    chart_data: dict[str, Any] | None = None
    chart_tag_text = ""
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

    # A greeting does not need the attached chart, nor does "how will today go":
    # the natal houses were read out as if they were today's sky.
    asks_today = bool(user_birth_details) and not child and _asks_how_today_goes(latest_user_text)
    small_talk = (verdict.reason == "pleasantry" and router.is_conversational(resolved_query)) or asks_today or bool(child)
    if kundli_summary and user_birth_details and not small_talk and router.needs_chart(resolved_query):
        # A digest of this same chart adds nothing to the one computed below,
        # which has the verdicts and the running dasha the digest lacks.
        try:
            if chart_answers.same_chart(kundli_summary, await asyncio.to_thread(_own_chart, user_birth_details, "en")):
                kundli_summary = None
        except Exception as exc:  # noqa: BLE001 - the digest still serves
            logger.debug("Attached chart not compared: {}", exc)
    if small_talk:
        pass
    elif kundli_summary and not lal_kitab_block:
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
            tags_out: list[str] = []
            chart_json, chart_cites = await _execute_local_tool(
                "calculate_kundli_tool", user_birth_details, preferred_language, user_id,
                question=resolved_query, tags_out=tags_out,
            )  # fmt: skip
            chart_tag_text = "".join(tags_out)
            if chart_json.startswith('{"error"'):
                raise ValueError(chart_json[:200])
            chart_block = f"\n[THIS USER'S CHART, already calculated]:\n{chart_json}\n"
            try:
                chart_data = json.loads(chart_json)
            except ValueError:
                chart_data = None
            for c in chart_cites:
                citations_map[c["source"]] = c
            tools_called.append("calculate_kundli_tool")
        except Exception as exc:  # noqa: BLE001 - the model can still ask for it
            logger.warning("Could not precompute the chart: {}", exc)

    if not (child or asks_today) and (user_birth_details and (chart_block or lal_kitab_block or router.needs_chart(resolved_query)) or chart_block):
        extra_instruction = (
            "Answer ONLY from the attached Lal Kitab summary above. Never invent Lal Kitab rules, weights, "
            "or remedies; if a detail asked by the user is not present in the summary, state clearly that it is not in it.\n"
            if lal_kitab_block
            else (
                "The chart above is already computed, and it is this user's. A block named verdict_*, doshas or "
                "yogas_present is the finished judgement: give that answer and its reasons in your own words, never "
                "a different one, and never a textbook rule in its place. Say a planet is in a house only if "
                "`planets` puts it there; `houses` gives each house's sign, lord and where that lord sits. Quote only "
                "dates written above. If something is not above, say it is not in front of you.\n"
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

    # Feature tools that need nothing but the saved birth details are run here,
    # like the chart above. Left to the model, it answered "the pratyantar
    # dates are not available" rather than calling the dasha tool it had been
    # offered; computed up front, the dates are simply in front of it.
    feature_block = ""
    chosen_names = [t.get("function", {}).get("name") for t in chosen_tools]
    if child:
        chosen_tools = [t for t in ASTRO_TOOLS if t.get("function", {}).get("name") == "calculate_numerology_tool"]
        chosen_names = []
        facts = await asyncio.to_thread(personal.child_facts, child, preferred_language)
        feature_block += (
            f"\n[THE CHILD TO BE NAMED, already calculated]:\n{json.dumps(facts, ensure_ascii=False)}\n"
            "The user is asking about a name for this child. Check the names they mention in one calculate_numerology_tool "
            "call with `names` only, and answer from its result and the facts above.\n"
        )
        tools_called.append("nakshatra_rashi_tool")
    elif asks_today:
        chosen_tools, chosen_names = [], []
        today_block, today_cites = await asyncio.to_thread(_today_for, user_birth_details or {}), []
        if today_block:
            res_json, today_cites = await _execute_local_tool("get_daily_horoscope_tool", today_block, preferred_language)
            feature_block += (
                f"\n[TODAY FOR THIS USER, by the Moon sign, already calculated]:\n{res_json}\n"
                "Answer how today goes only from this, in a few friendly sentences. Do not call any tool.\n"
            )
            tools_called.append("get_daily_horoscope_tool")
            for c in today_cites:
                citations_map[c["source"]] = c
    asks_a_date = bool(re.search(r"\b(19|20)\d{2}\b|\d{1,2}[/-]\d{1,2}", resolved_query))
    for name in [n for n in chosen_names if n in _PRECOMPUTED_FEATURE_TOOLS][:2]:
        pre_args: dict[str, Any] = {}
        if name == "calculate_panchang_muhurat_tool":
            if asks_a_date:
                continue  # the model reads the date from the question
            pre_args = {"festival_query": resolved_query}
        elif name == "calculate_kp_tool":
            horary = re.search(r"\b([1-9]\d?|1\d\d|2[0-4]\d)\b", resolved_query)
            if horary and re.search(r"horary|prashna|প্রশ্ন|প্রশ্ণ|प्रश्न", resolved_query, re.IGNORECASE):
                pre_args = {"horary_number": int(horary.group(1))}
        elif not user_birth_details:
            continue
        try:
            res_json, res_cites = await feature_tools.execute(name, pre_args, preferred_language, user_birth_details)
        except Exception as exc:  # noqa: BLE001 - the model can still call it
            logger.warning("Could not precompute {}: {}", name, exc)
            continue
        if res_json.startswith('{"error"'):
            continue
        if name == "dasha_periods_tool" and "badhak" not in chart_focus.topics(latest_user_text):
            # Its note places Saturn in today's sky, and that was read as the birth chart.
            res = json.loads(res_json)
            if isinstance(res.get("badhak_planet"), dict):
                res["badhak_planet"].pop("time", None)
            res_json = json.dumps(res, ensure_ascii=False)
        feature_block += f"\n[{name} RESULT, already calculated]:\n{res_json}\n"
        tools_called.append(name)
        for c in res_cites:
            citations_map[c["source"]] = c
        # Gochar for another date still needs the tool; everything else is answered.
        if not (name == "calculate_gochar_tool" and asks_a_date):
            chosen_tools = [t for t in chosen_tools if t.get("function", {}).get("name") != name]
    name_facts = None if child else await asyncio.to_thread(
        personal.facts_for_model,
        latest_user_text,
        user_birth_details,
        preferred_language,
        earlier[-1] if earlier else "",
    )
    if name_facts:
        feature_block += f"\n[NAME CHECK, already calculated]:\n{json.dumps(name_facts, ensure_ascii=False)}\n"
        tools_called.append("calculate_numerology_tool")
    elif (
        "calculate_numerology_tool" in chosen_names
        and user_birth_details
        and not personal.about_someone_else(latest_user_text)
        and not re.search(r"\d{4,}", latest_user_text)
    ):
        # Their own numbers, for the same reason as the chart above.
        numbers, number_cites = await _execute_local_tool(
            "calculate_numerology_tool", {}, preferred_language, user_id, user_birth_details=user_birth_details
        )
        if not numbers.startswith('{"error"'):
            feature_block += f"\n[calculate_numerology_tool RESULT, already calculated]:\n{numbers}\n"
            tools_called.append("calculate_numerology_tool")
            for c in number_cites:
                citations_map[c["source"]] = c
    if feature_block:
        birth_context = (birth_context or "") + feature_block

    # Questions whose answer depends on arguments only the model can read from
    # the question (a room and a zone, a festival, a KP topic) get that tool
    # forced on the first round. Answering a vastu placement from retrieved
    # prose instead produced "move the kitchen to the North-West" — the
    # opposite of the app's own compass.
    chosen_names = [t.get("function", {}).get("name") for t in chosen_tools]
    force_tool = "calculate_numerology_tool" if child else next((n for n in _FORCED_FIRST_TOOLS if n in chosen_names), None)

    base_prompt = ASTROLOGER_SYSTEM_PROMPT if (chosen_tools or chart_block or lal_kitab_block or feature_block) else CONVERSATIONAL_PROMPT

    # If the astrologer system prompt is active (an astrological inquiry, not casual greetings),
    # ensure chosen_tools is never empty. If tools were empty, the model reading
    # ASTROLOGER_SYSTEM_PROMPT could call a tool not declared in the request,
    # causing Groq to reject with 'Tool choice is none, but model called a tool' (400).
    if base_prompt == ASTROLOGER_SYSTEM_PROMPT and not chosen_tools and not asks_today:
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
        chart_text=chart_tag_text or chart_block,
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

    # Fit the request inside the free tier's minute. Groq counts max_tokens
    # against the 8,000 a minute too, so the prompt, the tool schemas and a
    # tool result must share what the reply leaves. A Bengali chart plus a
    # dasha result plus the panchang came to 8,232 and was refused outright.
    if chart_data:
        drop: list[str] = []
        if "dasha_periods_tool" in tools_called:
            drop.append("dashas_timeline")  # the dasha tool's result has it, with pratyantars
        if "calculate_gochar_tool" in tools_called:
            drop.append("live_lagna_gochar")
        fixed = (
            len(base_prompt) + len(temporal_context) + len(memory_context) + len(custom_rules_context)
            + len(lang_instruction) + len(json.dumps(chosen_tools, ensure_ascii=False))
            + sum(len(m.get("content") or "") for m in messages[-MAX_HISTORY_MESSAGES:])
        )  # fmt: skip
        reserve = _TOOL_RESULT_RESERVE_CHARS if chosen_tools else 0

        def _size() -> int:
            return fixed + len(birth_context) + len(pre_rag_context) + reserve

        for section in (None, *_CHART_TRIM_ORDER):
            if section == "pre_rag":
                if _size() > _PROMPT_BUDGET_CHARS:
                    pre_rag_context = ""
                continue
            if section:
                if _size() <= _PROMPT_BUDGET_CHARS:
                    break
                drop.append(section)
            if drop:
                slim = {k: v for k, v in chart_data.items() if k not in drop}
                new_block = f"\n[THIS USER'S CHART, already calculated]:\n{json.dumps(slim, ensure_ascii=False)}\n"
                birth_context = birth_context.replace(chart_block, new_block)
                chart_block = new_block
        if _size() > _PROMPT_BUDGET_CHARS:
            logger.warning("AI prompt still ~{} chars after trimming", _size())

    # The attached chart is written in English. Its names reached Bengali and
    # Hindi readers as they stood, so they are translated before the model
    # sees them (after the English tags above have been read).
    birth_context = personal.localize_terms(
        birth_context or "", preferred_language, personal.saved_name(user_birth_details)
    )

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
        "force_tool": force_tool,
        "reply_tokens": SMALL_REPLY_TOKENS if base_prompt == CONVERSATIONAL_PROMPT else MAX_REPLY_TOKENS,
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
    force_tool = prepared.get("force_tool")

    async with httpx.AsyncClient(timeout=45.0) as client:
        payload = {
            "model": model_to_use,
            "messages": api_messages,
            **({"tools": tools, "tool_choice": _tool_choice(tools, force_tool)} if tools else {}),
            "temperature": 0.3,
            "max_tokens": prepared["reply_tokens"],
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

        for round_no in range(MAX_TOOL_ROUNDS):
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
                    question=prepared["resolved_query"],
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
                        # The last round must be an answer, not another call.
                        **(
                            {"tools": tools, "tool_choice": "none" if round_no == MAX_TOOL_ROUNDS - 1 else "auto"}
                            if tools
                            else {}
                        ),
                        "temperature": 0.3,
                        "max_tokens": prepared["reply_tokens"],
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
    body, followups = personal.split_follow_ups(raw_reply)
    final_content = personal.localize_terms(
        _scrub_internal(body), preferred_language, personal.saved_name(user_birth_details)
    )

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
    "calculate_lal_kitab_tool": {
        "en": "Reading your Lal Kitab chart…",
        "bn": "আপনার লাল কিতাব ছক দেখছি…",
        "hi": "आपकी लाल किताब कुंडली देख रहा हूँ…",
    },
    **feature_tools.STATUS,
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
    reply_tokens = prepared["reply_tokens"]
    tools = prepared["tools"]
    force_tool = prepared.get("force_tool")

    shield = ai_memory.TagShield()
    lang_guard = _StreamLanguageGuard(language)
    wait_msg = _WAIT_STATUS.get(language, _WAIT_STATUS["en"])
    raw_reply = ""
    rewritten_reply = False
    quiet = False  # after a restart the text is sent once, whole, at the end
    picker = _ModelPicker(model)

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            for round_no in range(MAX_TOOL_ROUNDS + 1):
                # The last round must be an answer, not another tool call.
                last_round = round_no == MAX_TOOL_ROUNDS
                payload = {
                    "model": model,
                    "messages": api_messages,
                    **(
                        {
                            "tools": tools,
                            "tool_choice": "none"
                            if last_round
                            else _tool_choice(tools, force_tool if round_no == 0 else None),
                        }
                        if tools
                        else {}
                    ),
                    "temperature": 0.3,
                    "max_tokens": reply_tokens,
                    "stream": True,
                }

                tool_calls: dict[int, dict[str, Any]] = {}
                content_this_round = ""

                # `_post_groq` buffers a whole response, so its loop is repeated
                # here; which model, and how long to wait, is the same picker.
                while True:
                    model, wait = picker.next()
                    if wait:
                        yield {"type": "status", "message": wait_msg}
                        await asyncio.sleep(wait)

                    stream_cm = client.stream(
                        "POST", GROQ_CHAT_URL, headers=headers, json=picker.shape(payload, model)
                    )
                    try:
                        response = await stream_cm.__aenter__()
                    except httpx.TransportError as exc:
                        picker.unreachable(model, exc)
                        continue

                    stuck = False
                    try:
                        if response.status_code >= 400:
                            body = (await response.aread()).decode("utf-8", "replace")
                            picker.failed(model, response, body)
                            continue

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
                                if chunk.get("error"):
                                    logger.warning("{} failed mid-reply: {}", model, str(chunk["error"])[:300])
                                continue
                            delta = choices[0].get("delta") or {}

                            piece = delta.get("content")
                            if piece:
                                piece = personal.plain_digits(piece)
                                content_this_round += piece
                                raw_reply += piece
                                if _is_looping(content_this_round[-600:]):
                                    stuck = True
                                    break
                                if quiet:
                                    continue
                                safe = shield.feed(piece)
                                if safe:
                                    guarded = lang_guard.feed(safe)
                                    if guarded:
                                        yield {"type": "delta", "text": guarded}

                            if delta.get("tool_calls"):
                                _merge_tool_call_deltas(tool_calls, delta["tool_calls"])
                    finally:
                        await stream_cm.__aexit__(None, None, None)

                    if stuck:
                        logger.warning("{} got stuck repeating itself; trying another model", model)
                        picker.refused.add(model)
                        raw_reply = raw_reply[: len(raw_reply) - len(content_this_round)]
                        content_this_round = ""
                        tool_calls = {}
                        quiet = rewritten_reply = True
                        yield {"type": "status", "message": wait_msg}
                        continue
                    if content_this_round.strip() or tool_calls:
                        break
                    # Nothing at all came back. Another model gets the question.
                    logger.warning("{} returned an empty reply; trying another model", model)
                    picker.refused.add(model)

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
                        question=prepared["resolved_query"],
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
    body, followups = personal.split_follow_ups(raw_reply)
    # Questions listed under an empty tag were streamed as part of the answer.
    if "[FOLLOW_UP:" in raw_reply and len(body.splitlines()) < sum(
        "[FOLLOW_UP:" not in line for line in raw_reply.strip().splitlines()
    ):
        rewritten_reply = True
    final_content, new_facts = ai_memory.extract(body)
    if user_id and new_facts:
        await ai_memory.save(user_id, ai_memory.merge(remembered, new_facts))

    # A tool's name or an English planet name that slipped into the streamed
    # text is replaced with clean text.
    scrubbed = personal.localize_terms(
        _scrub_internal(final_content), language, personal.saved_name(prepared.get("user_birth_details"))
    )
    if scrubbed != final_content:
        final_content = scrubbed
        rewritten_reply = True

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

