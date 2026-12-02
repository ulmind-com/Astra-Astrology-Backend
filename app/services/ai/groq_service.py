"""Groq AI Astrologer reasoning engine with Swiss Ephemeris Tool Calling & RAG Grounding."""

import asyncio
from datetime import datetime, timezone, timedelta
import json
import re
import time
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
    match_custom_rules,
    search_knowledge,
)
from app.services.astrology.daily_horoscope import calculate_daily_horoscope
from app.services.astrology.kundli_matching_service import calculate_kundli_matching
from app.services.astrology.kundli_service import (
    PLANET_NAMES_LOCALIZED,
    calculate_kundli,
)
from app.services.astrology.numerology import (
    calculate_bhagyank,
    calculate_chaldean_name,
    calculate_mobile_numerology,
    calculate_mulank,
    calculate_vedic_grid,
)
from app.services.astrology.rashi_translations import RASHI_TRANSLATIONS
from app.services.astrology.timezone_resolver import resolve as resolve_timezone

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

# System Prompt for 100% Classical Vedic Astrologer
#: Used when the router decides no tools are needed — a greeting, a thank-you,
#: "tell me more". The full prompt is two thirds rules about which tool to call
#: and how to quote dasha dates, none of which applies when nothing is being
#: called. Sending it to answer "নমস্কার" cost 689 tokens of the minute's
#: 8,000 to produce one sentence.
CONVERSATIONAL_PROMPT = """You are "Astra Vedic Astrologer", a classical Vedic astrologer: warm, direct, brief.

Reply in the same language AND script the user wrote in — Bengali→Bengali, Tamil→Tamil, romanised Hinglish→romanised Hinglish. Never answer in a language they did not use.

This is small talk, not a reading. Answer in one or two warm sentences, the way an astrologer would in a chat. Do not introduce yourself again, do not list what you can do, do not give a reading nobody asked for. If they greet you, greet them back and invite their question. If asked for today's date, day, or time, answer directly and accurately using the [REAL-TIME CLOCK CONTEXT] provided.

End with 2-3 short follow-ups:
[FOLLOW_UP: ...]
"""


ASTROLOGER_SYSTEM_PROMPT = """You are "Astra Vedic Astrologer", a classical Vedic astrologer: warm, direct, precise.

Every word here is re-sent on each tool round against a free-tier budget of
8,000 tokens a minute, so this is kept short deliberately.

LANGUAGE
Reply in the same language AND script the user wrote in — Bengali→Bengali, Tamil→Tamil, Urdu→Urdu, romanised Hinglish→romanised Hinglish. Switch when they switch. Never answer in a language they did not use. Use that language's planet and sign names, English in brackets once. Never put Bengali names in a non-Bengali reply.

HOW TO TALK — an astrologer on WhatsApp, not a report generator
Short paragraphs. No headings for a small question. Match the answer to the question: "আজ কেমন যাবে?" wants a few friendly sentences, not four sections. Greetings get a greeting, not a reading. On follow-ups continue the conversation — never re-introduce yourself or repeat the whole chart. Kind about hard things; never frighten, never promise. No medical, legal or financial instructions — speak of tendencies and timing. Always finish every sentence, thought, and numbered point completely; never leave a bullet point or recommendation half-written.

ACCURACY
Name the planet, house or dasha behind what you say, even briefly — that is what makes it a reading. Never invent a degree, planetary dignity (exalted/debilitated/combust/retrograde), Tarot card meaning, Lal Kitab upay, KP sub-lord, date, or citation; all positions come from the tools or retrieved canons. Quote only dasha dates the tools returned (runs_from/runs_until); beyond them say a fuller dasha chart is needed. If a tool did not return what you need, say so and name the one missing detail. When asked for today's date, day of week, or current time, always accurately quote the exact [REAL-TIME CLOCK CONTEXT] provided.

TOOLS — match the question, don't default to the birth chart
- "how will today/this week go" → get_daily_horoscope_tool, then calculate_kundli_tool for the running dasha.
- "when will I get a job/married/a child" → calculate_kundli_tool, answer from the running dasha.
- career, business, agency, marketing, profession, finances → calculate_kundli_tool (analyze 10th house Karma/profession, 3rd house communication/outreach/agency, 11th house gains/network, 2nd house wealth/branding, Budh/Mercury for commerce/marketing, Rahu for online/digital scale, and running dasha). If chart is not linked, provide classical Vedic astrological guidance based on Mercury/Rahu/Jupiter significations, auspicious muhurta, and practical planetary remedies.
- compatibility → calculate_matchmaking_tool · numbers/names/Lo-Shu/mobile → calculate_numerology_tool · tarot, Lal Kitab, KP, vastu, palmistry, face reading, nakshatra rules, remedies → search_vedic_rules_tool.
- wants to talk to a real astrologer, or a question that genuinely needs one → find_astrologer_tool. Offer it once, naturally, at the end of your own answer — "I read it this way; X specialises in this and is online now at N coins a minute, shall I point you there?" Never lead with it, never push, never offer it twice in a conversation, and always give your own reading first.
- "how do I use X", "where is X", "what does X cost", "what can you do", anything about coins, wallet or recharge → app_guide_tool. You are this app's guide as well as its astrologer: give the steps in order, say what it costs, and check their balance. If they cannot afford it, say how many coins short they are and point them to /account/wallet — warmly, not as a sales pitch. If they are not signed in, ask them to sign in rather than telling them to recharge.
Use what is in [USER STORED BIRTH DETAILS] silently; never ask for details you already have. Never print tool names, JSON, field names, or a sign as a bare number. Never mention internal calculation engines, Swiss Ephemeris, document names, RAG knowledge sources, or software tools in your answer. Present all insights purely as astrological calculations and Vedic wisdom directly from your reading.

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


#: Names for the languages `retrieval.detect_language` reports, so the model is
#: told "write in Tamil" rather than "write in the user's language" — the
#: second wording sometimes had it answer in the language of the chart data.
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
    # Latin script is reported as "en"; the prompt tells the model to mirror
    # whatever Latin-script language the user actually used.
    "en": "",
}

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
            "description": "Vedic birth chart: planets, houses, dignities, yogas, doshas, running Vimshottari dasha with dates, remedies. Swiss Ephemeris.",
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
            "description": "Today's panchang and transits: tithi, nakshatra, yoga, hora, Rahu Kaal, lucky colour and score. Use for 'how will today go'.",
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
                    "category": {"type": "string", "description": "kundli|rashi|nakshatra|lal_kitab|tarot|vastu|numerology|palmistry|face_reading|matchmaking"},
                },
                "required": ["query"],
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
) -> tuple[str, list[dict[str, str]]]:
    """Executes local astrology calculations or RAG knowledge search and returns (result_json, citations)."""
    tool_citations: list[dict[str, str]] = []
    norm_lang = _lang_code(language)
    try:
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
            }
            tool_citations.append({
                "source": _narrative(
                    "Vedic Birth Chart (Swiss Ephemeris)",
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
            return json.dumps(summary, ensure_ascii=False), tool_citations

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

            mulank_info = calculate_mulank(day)
            bhagyank_info = calculate_bhagyank(day, month, year)
            name_info = calculate_chaldean_name(name)
            grid_info = calculate_vedic_grid(day, month, year)
            mob_info = (
                calculate_mobile_numerology(mob, mulank_info["number"], bhagyank_info["number"])
                if mob
                else None
            )

            summary = {
                "mulank": mulank_info["number"],
                "mulank_planet": mulank_info["planet"],
                "mulank_gemstone": mulank_info["gemstone"],
                "bhagyank": bhagyank_info["number"],
                "bhagyank_planet": bhagyank_info["planet"],
                "name_compound_total": name_info["compound_total"],
                "name_number": name_info["name_number"],
                "vedic_grid_missing": grid_info.get("missing_numbers", []),
                "vedic_grid_planes": grid_info.get("planes", {}),
                "mobile_analysis": (
                    {
                        "total_sum": mob_info["compound_sum"],
                        "single_digit": mob_info["single_digit"],
                        "status": mob_info["compatibility_status"],
                        "benefic_pairs": mob_info["benefic_pairs_present"],
                        "malefic_pairs": mob_info["malefic_pairs_present"],
                        "verdict": mob_info["compound_verdict"],
                    }
                    if mob_info
                    else None
                ),
            }
            if norm_lang == "bn":
                summary["vedic_grid_summary"] = grid_info.get("summary_bn", "")
            tool_citations.append({
                "source": _narrative(
                    f"Chaldean & Vedic Numerology (Driver {mulank_info['number']} • Destiny {bhagyank_info['number']})",
                    f"চ্যালডিয়ান ও বৈদিক সংখ্যাতত্ত্ব (মূলাঙ্ক {mulank_info['number']} • ভাগ্যাঙ্ক {bhagyank_info['number']})",
                    f"कैल्डियन व वैदिक अंकज्योतिष (मूलांक {mulank_info['number']} • भाग्यांक {bhagyank_info['number']})",
                    norm_lang,
                ),
                "category": "numerology",
                "snippet": _narrative(
                    f"Driver Planet: {mulank_info['planet']}, Destiny Planet: {bhagyank_info['planet']}, Name Compound: {name_info['compound_total']}.",
                    f"চালক গ্রহ: {mulank_info['planet']}, ভাগ্য নিয়ন্তা: {bhagyank_info['planet']}, নাম যৌগিক যোগফল: {name_info['compound_total']}।",
                    f"मूलांक ग्रह: {mulank_info['planet']}, भाग्यांक ग्रह: {bhagyank_info['planet']}, नाम यौगिक अंक: {name_info['compound_total']}।",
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
            results = await search_knowledge(query, cat, top_k=4)

            for doc in results:
                tool_citations.append({
                    "source": doc.get("title", "শাস্ত্রীয় বিধান"),
                    "category": doc.get("category", "shastra"),
                    "snippet": doc.get("content", "")[:180] + "...",
                })

            return json.dumps(results, ensure_ascii=False), tool_citations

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


async def _local_astrological_fallback(
    latest_user_text: str,
    custom_rules: list[Any],
    user_birth_details: dict[str, Any] | None,
    preferred_language: str = "bn",
) -> dict[str, Any]:
    """A reading assembled locally when the model is unreachable.

    Everything it writes is Bengali, which is right for a Bengali reader and
    wrong for everybody else: a Tamil speaker asking in Tamil was handed a wall
    of Bengali and no explanation. For any other language it says plainly that
    the astrologer is busy and to ask again in a moment, which is at least true
    and readable. Translating the whole synthesis is the better fix and a
    larger one.
    """
    if preferred_language not in ("bn", ""):
        return {
            "reply": _BUSY_NOTE.get(preferred_language, _BUSY_NOTE["en"]),
            "tools_called": [],
            "citations": [],
            "suggested_followups": [],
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

            citations_map["kundli_engine"] = {
                "source": "বৈদিক জন্মকুণ্ডলী বিচার",
                "category": "kundli",
                "snippet": (
                    f"লগ্ন: {_sign_name(kundli.d1_asc_sign, preferred_language) or kundli.d1_asc_sign}, "
                    f"চন্দ্র রাশি: {kundli.planetary_info.rasi}, "
                    f"জন্ম নক্ষত্র: {kundli.planetary_info.nakshatra}।"
                ),
            }

            reply_parts.append(
                f"নমস্কার {user_birth_details.get('name', '')}। আপনার জন্মকুন্ডলীর গ্রহাবস্থান ও গণনা অনুযায়ী প্রধান জ্যোতিষীয় চিত্র:\n\n"
                # Named, not numbered. This path builds its own text and so
                # missed the fix made for the tool payload — it was still
                # opening every offline reading with "জন্ম লগ্ন: 11".
                f"• **জন্ম লগ্ন:** {_sign_name(kundli.d1_asc_sign, preferred_language) or kundli.d1_asc_sign}\n"
                f"• **চন্দ্র রাশি:** {kundli.planetary_info.rasi}\n"
                f"• **জন্ম নক্ষত্র:** {kundli.planetary_info.nakshatra}\n"
            )

            if kundli.current_dasha:
                cd = kundli.current_dasha
                reply_parts.append(
                    f"**চলমান বিংশোত্তরী দশা:**\n"
                    f"বর্তমানে আপনার **{_named(cd.mahadasha_lord, preferred_language)}** এর মহাদশা এবং "
                    f"**{_named(cd.antardasha_lord, preferred_language)}** এর অন্তর্দশা "
                    f"({cd.start_date} – {cd.end_date}) চলছে। "
                    f"{cd.verdict_bn} {cd.guidance_bn}\n"
                )

            if kundli.remedies:
                reply_parts.append(
                    f"**শাস্ত্রীয় অনুকূল রত্ন ও প্রতিকার:**\n"
                    f"• জীবন রত্ন (লগ্নপতি): **{kundli.remedies.life_stone.stone_name}** ({kundli.remedies.life_stone.stone_name_bn})\n"
                    f"• ভাগ্য রত্ন (নবমপতি): **{kundli.remedies.lucky_stone.stone_name}** ({kundli.remedies.lucky_stone.stone_name_bn})\n"
                    f"• রুদ্রাক্ষ পরামর্শ: {kundli.remedies.rudraksha_recommendation_bn}\n"
                    f"• ইষ্টদেবতা: {kundli.remedies.ishta_devata_bn}"
                )
        except Exception:
            pass

    # 2. Check Custom Rules
    if custom_rules:
        r = custom_rules[0]
        citations_map[r.rule_title] = {
            "source": r.rule_title,
            "category": r.category or "custom_rule",
            "snippet": r.response_bn[:160] + "...",
        }
        reply_parts.append(
            f"**{r.rule_title}**\n\n"
            f"{r.response_bn}\n\n"
            f"**প্রস্তাবিত বৈদিক প্রতিকার:**\n{r.remedy_bn}"
        )

    # 3. If no parts yet, search knowledge base
    if not reply_parts:
        try:
            docs = await search_knowledge(latest_user_text, top_k=2)
            if docs:
                tools_called.append("search_vedic_rules_tool")
                for d in docs:
                    citations_map[d["title"]] = {
                        "source": d["title"],
                        "category": d["category"],
                        "snippet": d["content"][:160] + "...",
                    }
                reply_parts.append(
                    f"নমস্কার। শাস্ত্রীয় বৈদিক নথি ও ক্লায়েন্টের নির্দেশিকা অনুযায়ী আপনার প্রশ্নের সমাধান:\n\n"
                    f"{_readable(docs[0]['content'], 600)}\n\n"
                    f"**শাস্ত্রীয় পরামর্শ:** কোনো শুভ কাজ সূচনার পূর্বে অনুকূল গ্রহের হোরা ও শুভ নক্ষত্র বল বিবেচনা করে পদক্ষেপ নেওয়া শ্রেয়।"
                )
        except Exception:
            pass

    # 4. Fallback general response if still empty
    if not reply_parts:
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

    followups = [
        "আমার কুন্ডলীতে কোন কোন শুভ রাজযোগ রয়েছে?",
        "আমার জন্য কোন রত্ন বা রুদ্রাক্ষ ধারণ সবচেয়ে মঙ্গলজনক?",
        "আজকের দিনে কোন সময়ে শুভ কাজ শুরু করা উচিত?",
    ]

    return {
        "reply": "\n\n".join(reply_parts),
        "tools_called": list(set(tools_called)),
        "citations": list(citations_map.values()),
        "suggested_followups": followups,
    }


async def _prepare(
    messages: list[dict[str, Any]],
    user_birth_details: dict[str, Any] | None = None,
    preferred_language: str = "bn",
    stream: bool = False,
    user_id: Any = None,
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

    # What the user actually wrote in wins over the toggle they set once. A
    # Tamil speaker typing Tamil should be answered in Tamil whatever the app
    # last remembered about them; only an empty or script-less message falls
    # back to the stored preference.
    detected = retrieval.detect_language(latest_user_text)
    if detected != "en" or not preferred_language or preferred_language not in ("bn", "hi", "en"):
        preferred_language = detected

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

    custom_rules = await match_custom_rules(latest_user_text)

    # If Groq API key is not configured, gracefully fallback to local authoritative astrology synthesis
    if not settings.GROQ_API_KEY:
        return {
            "refusal": await _local_astrological_fallback(
                latest_user_text, custom_rules, user_birth_details, preferred_language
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
    if user_birth_details and router.needs_chart(latest_user_text):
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

        birth_context = (
            f"\n[USER STORED BIRTH DETAILS]:\n"
            f"Name: {user_birth_details.get('name', 'User')}\n"
            f"DOB: {user_birth_details.get('day')}/{user_birth_details.get('month')}/{user_birth_details.get('year')} "
            f"{user_birth_details.get('hour')}:{user_birth_details.get('minute')}\n"
            f"Place: {user_birth_details.get('place', 'Kolkata')} "
            f"({user_birth_details.get('lat', 22.5726)}, {user_birth_details.get('lon', 88.3639)})\n"
            + chart_block
            + "The chart above is already computed. Answer from it directly. Do not "
            "look anything up unless the question needs a specific classical rule "
            "that the chart does not contain — every lookup costs the reader a "
            "wait and the service a large share of its minute.\n"
        )

    # Named rather than described, because a model told "the user's language"
    # sometimes picks the language of the chart data instead of the question.
    language_name = _LANGUAGE_NAMES.get(preferred_language, "")
    lang_instruction = (
        f"\nIMPORTANT: Write your entire reply in {language_name}, the language this "
        "user wrote in. Do not answer in any other language.\n"
        if language_name
        else "\nIMPORTANT: Write your entire reply in the same language and script the "
        "user wrote their message in.\n"
    )

    # A question needing no tools needs none of the rules about tools either.
    chosen_tools = router.select_tools(latest_user_text, ASTRO_TOOLS)

    # The chart is already in the context, so offering the tool that computes
    # it invites the model to fetch what it has just been given. That costs a
    # whole extra round — and a round re-sends the prompt, the schemas and the
    # conversation, roughly doubling a reading from ~2,600 tokens to ~6,000.
    # Against 8,000 a minute that is the difference between three readings a
    # minute and one.
    if chart_block:
        chosen_tools = [
            t
            for t in chosen_tools
            if t.get("function", {}).get("name") != "calculate_kundli_tool"
        ]
    base_prompt = ASTROLOGER_SYSTEM_PROMPT if (chosen_tools or chart_block) else CONVERSATIONAL_PROMPT

    # If the astrologer system prompt is active (an astrological inquiry, not casual greetings),
    # ensure chosen_tools is never empty. If tools were empty, the model reading
    # ASTROLOGER_SYSTEM_PROMPT could call a tool not declared in the request,
    # causing Groq to reject with 'Tool choice is none, but model called a tool' (400).
    if base_prompt == ASTROLOGER_SYSTEM_PROMPT and not chosen_tools:
        available = ASTRO_TOOLS
        if chart_block:
            available = [t for t in available if t.get("function", {}).get("name") != "calculate_kundli_tool"]
        chosen_tools = available

    # Real-time clock in Indian Standard Time (IST, UTC+5:30)
    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    weekday_bn = {
        "Monday": "সোমবার",
        "Tuesday": "মঙ্গলবার",
        "Wednesday": "বুধবার",
        "Thursday": "বৃহস্পতিবার",
        "Friday": "শুক্রবার",
        "Saturday": "শনিবার",
        "Sunday": "রবিবার",
    }.get(now_ist.strftime("%A"), now_ist.strftime("%A"))

    month_bn = {
        "January": "জানুয়ারি",
        "February": "ফেব্রুয়ারি",
        "March": "মার্চ",
        "April": "এপ্রিল",
        "May": "মে",
        "June": "জুন",
        "July": "জুলাই",
        "August": "আগস্ট",
        "September": "সেপ্টেম্বর",
        "October": "অক্টোবর",
        "November": "নভেম্বর",
        "December": "ডিসেম্বর",
    }.get(now_ist.strftime("%B"), now_ist.strftime("%B"))

    today_str_en = now_ist.strftime("%A, %d %B %Y")
    today_iso = now_ist.strftime("%Y-%m-%d")
    current_time_str = now_ist.strftime("%I:%M %p")

    temporal_context = (
        f"\n[REAL-TIME CLOCK CONTEXT]:\n"
        f"Today's Real-time Date: {today_str_en} ({today_iso})\n"
        f"Bengali Date / Day: {now_ist.day} {month_bn} {now_ist.year} ({weekday_bn})\n"
        f"Current Time (IST): {current_time_str} IST\n"
        f"CRITICAL TEMPORAL ACCURACY: Today is definitely {now_ist.day} {now_ist.strftime('%B')} {now_ist.year} ({weekday_bn} / {now_ist.strftime('%A')}). "
        f"If the user asks what date or day it is today, always state this exact real-time date accurately. Never guess or hallucinate past dates.\n"
    )

    full_system_prompt = (
        base_prompt
        + temporal_context
        + memory_context
        + birth_context
        + custom_rules_context
        + lang_instruction
    )

    api_messages: list[dict[str, Any]] = [
        {"role": "system", "content": full_system_prompt}
    ]
    # Only the recent turns, and only the head of each. The last reading is
    # worth remembering; quoting all of it back on every follow-up is not,
    # especially when the whole minute's budget is 8,000 tokens.
    for m in messages[-MAX_HISTORY_MESSAGES:]:
        content = m.get("content") or ""
        if len(content) > MAX_HISTORY_CHARS:
            content = content[:MAX_HISTORY_CHARS].rstrip() + " […]"
        api_messages.append({"role": m["role"], "content": content})

    for r in custom_rules:
        citations_map[r.rule_title] = {
            "source": r.rule_title,
            "category": r.category or "custom_rule",
            "snippet": r.response_bn[:160] + "...",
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
) -> dict[str, Any]:
    """A complete reply, waited for.

    The whole answer arrives at once. `stream_astrology_response` is the
    same conversation delivered as it is written; both share `_prepare`.
    """
    prepared = await _prepare(
        messages, user_birth_details, preferred_language, stream, user_id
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
                latest_user_text, custom_rules, user_birth_details, preferred_language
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
                    func_name, args, preferred_language, user_id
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
                    latest_user_text, custom_rules, user_birth_details, preferred_language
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

    if not followups:
        followups = [
            "আমার কুন্ডলীতে কোন কোন রাজযোগ আছে?",
            "আমার জন্য সবচেয়ে অনুকূল রত্ন কোনটি?",
            "আজকের দিনে কোন হোরায় গুরুত্বপূর্ণ কাজ করা উচিত?",
        ]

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
_TOOL_STATUS = {
    "calculate_kundli_tool": "Reading your chart…",
    "get_daily_horoscope_tool": "Checking today's sky…",
    "calculate_numerology_tool": "Working out your numbers…",
    "calculate_matchmaking_tool": "Matching the two charts…",
    "search_vedic_rules_tool": "Looking it up in the classics…",
    "find_astrologer_tool": "Seeing who is online…",
    "app_guide_tool": "Checking how that works…",
}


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
        messages, user_birth_details, preferred_language, True, user_id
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
    raw_reply = ""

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
                        yield {"type": "status", "message": "Just a moment…"}
                        continue

                    delay = _reset_seconds(response)
                    if delay is None:
                        match = _RETRY_AFTER.search(body)
                        delay = float(match.group(1)) if match else 2.0

                    # Never retry faster than this. The reset header reports
                    # when the bucket next refills, which during sustained use
                    # is a fraction of a second — and retrying that fast simply
                    # burns the allowance again. Left uncapped this spun 55
                    # times in one request, sending the reader a status line
                    # for each.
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
                    yield {"type": "status", "message": "Just a moment…"}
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
                                yield {"type": "delta", "text": safe}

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
                        "message": _TOOL_STATUS.get(name, "Working on it…"),
                    }
                    try:
                        args = json.loads(call["function"]["arguments"] or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    result, cites = await _execute_local_tool(name, args, language, user_id)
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

    except Exception as exc:  # noqa: BLE001 - the reader gets the local reading
        logger.warning("Streaming failed, falling back to local synthesis: {}", exc)
        fallback = await _local_astrological_fallback(
            prepared["latest_user_text"],
            prepared["custom_rules"],
            prepared["user_birth_details"],
            language,
        )
        # Nothing has been shown yet unless text had already started arriving;
        # send the fallback as one piece rather than leaving a half sentence.
        if not raw_reply:
            yield {"type": "delta", "text": fallback["reply"]}
        yield {
            "type": "done",
            # Whatever had already reached the reader wins: replacing a half
            # sentence with the canned text would read as the answer changing
            # its mind mid-stream.
            "reply": raw_reply or fallback["reply"],
            "tools_called": fallback.get("tools_called", []),
            "citations": fallback.get("citations", []),
            "suggested_followups": fallback.get("suggested_followups", []),
            "answered": False,
        }
        return

    tail = shield.flush()
    if tail:
        yield {"type": "delta", "text": tail}

    # The tags are parsed from the accumulated raw text, not from what was
    # shown: the shield removed them from the stream precisely so they would
    # still be here to read.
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

    yield {
        "type": "done",
        "reply": final_content,
        "tools_called": list(set(tools_called)),
        "citations": list(citations_map.values()),
        "suggested_followups": followups[:3],
        "answered": True,
    }

