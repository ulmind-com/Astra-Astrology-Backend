"""DivinLink MCP Catalog: Tools, Resources, and Prompts (78-Card Tarot & Vedic Canon)."""

from __future__ import annotations

import json
from typing import Any

from app.services.tarot.cards_data import ALL_TAROT_CARDS
from app.services.tarot.engine import get_all_spreads
from app.services.tarot.pdf_canon import (
    COURT_PERSONA_I18N,
    MAJOR_ARCHETYPE_REVERSED_TAGS,
    MAJOR_ARCHETYPE_TAGS,
    NUMBER_PLANET_DAY_P8,
    PDF_SPECIAL_LIFE_SIGNALS,
    PDF_YES_NO_OVERRIDES,
    SUIT_TIME_EVENTS_P57,
)

SERVER_INFO = {
    "name": "divinlink-astrology-mcp",
    "title": "DivinLink Vedic Astrology & 78-Card Tarot MCP",
    "version": "1.0.0",
}

SERVER_INSTRUCTIONS = (
    "DivinLink MCP exposes the verified 78-card Deepali 109-page Tarot PDF canon + Vedic Astrology "
    "engines (NASA JPL / Swiss Ephemeris Kundli, Daily Panchang, Chaldean & Vedic Numerology, "
    "and 32-Pada MahaVastu). Supports EN, BN (Bengali), and HI (Hindi). "
    "When sharing readings with end users, include the direct DivinLink link returned by the tool."
)

# ---------------------------------------------------------------------------
# 1. MCP Tools Schema (8 Production Tools)
# ---------------------------------------------------------------------------
MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_tarot_card",
        "description": (
            "Look up any of the 78 Tarot cards by ID or name (EN/BN/HI) with Deepali 109p "
            "PDF canon, Yes/No polarity, Decan, Western dates, Elemental Dignity, "
            "Space/Akasha element, Archetype tag, Symbols, Professions, Vedic Graha, and Remedy."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "card_query": {
                    "type": "string",
                    "description": (
                        "Card ID (e.g. 'king_of_wands') or name "
                        "(e.g. 'The Hermit', 'Two of Cups')"
                    ),
                },
                "lang": {
                    "type": "string",
                    "enum": ["en", "bn", "hi"],
                    "default": "en",
                    "description": "Output language: en, bn (Bengali), or hi (Hindi)",
                },
            },
            "required": ["card_query"],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "search_tarot_cards",
        "description": (
            "Search and filter the 78-card Tarot deck by arcana, suit, element, yes_no polarity, "
            "or free-text query across EN/BN/HI. Returns compact canonical summaries."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "arcana": {"type": "string", "enum": ["major", "minor"]},
                "suit": {"type": "string", "enum": ["wands", "cups", "swords", "pentacles"]},
                "element": {"type": "string", "enum": ["Fire", "Water", "Air", "Earth", "Spirit"]},
                "yes_no": {"type": "string", "enum": ["yes", "no", "maybe"]},
                "query": {
                    "type": "string",
                    "description": "Keyword, planet, zodiac sign, or profession filter",
                },
                "lang": {"type": "string", "enum": ["en", "bn", "hi"], "default": "en"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 78, "default": 20},
            },
            "required": [],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "draw_tarot_spread",
        "description": (
            "Draw a live Tarot spread using the Chrono-Astrological Tarot Engine & Deepali "
            "109p PDF canon. Computes weighted Yes/No score, Spread Patterns, Court Personas, "
            "PDF Special Life Signals, Time Events (P57), Space/Akasha ratio, and "
            "optional Moon Sign / Dasha resonance."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "spread_id": {
                    "type": "string",
                    "enum": [
                        "daily_guidance",
                        "past_present_future",
                        "two_choices",
                        "love_soulmate",
                        "career_wealth",
                        "celtic_cross",
                    ],
                    "default": "past_present_future",
                },
                "category": {
                    "type": "string",
                    "enum": ["general", "love", "career", "finance", "health", "spiritual"],
                    "default": "general",
                },
                "question": {"type": "string", "maxLength": 500},
                "user_moon_sign": {
                    "type": "string",
                    "description": "Optional Moon Sign (e.g. 'Scorpio', 'Mesh')",
                },
                "active_dasha_lord": {
                    "type": "string",
                    "description": "Optional active Dasha planet (e.g. 'Guru', 'Jupiter')",
                },
                "selected_indices": {
                    "type": "array",
                    "items": {"type": "integer", "minimum": 0, "maximum": 77},
                    "description": "Optional 0-77 card indices if user picked specific positions",
                },
                "lang": {"type": "string", "enum": ["en", "bn", "hi"], "default": "en"},
            },
            "required": [],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": False, "openWorldHint": False},
    },
    {
        "name": "get_daily_tarot_card",
        "description": (
            "Get today's deterministic Daily Tarot Card (or for any YYYY-MM-DD date), "
            "invariant across EN/BN/HI languages."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["general", "love", "career", "finance", "health", "spiritual"],
                    "default": "general",
                },
                "date_str": {"type": "string", "description": "Optional ISO date YYYY-MM-DD"},
                "moon_sign": {"type": "string", "description": "Optional Moon sign filter"},
                "lang": {"type": "string", "enum": ["en", "bn", "hi"], "default": "en"},
            },
            "required": [],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "get_daily_panchang",
        "description": (
            "Calculate NASA JPL / Swiss Ephemeris Daily Vedic Panchang for any date and city "
            "coordinates: Tithi, Nakshatra (with end times), Yoga, Karana, Sunrise/Sunset, "
            "Moonrise/Moonset, Rahu Kaal, Abhijit Muhurat, Choghadiya, Panchak, Samvat, "
            "and optional Tara/Chandra Bala."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Optional ISO date YYYY-MM-DD (defaults to today IST)",
                },
                "latitude": {"type": "number", "minimum": -90, "maximum": 90, "default": 22.5726},
                "longitude": {
                    "type": "number",
                    "minimum": -180,
                    "maximum": 180,
                    "default": 88.3639,
                },
                "timezone": {"type": "number", "minimum": -12, "maximum": 14, "default": 5.5},
                "ayanamsa": {
                    "type": "string",
                    "enum": ["lahiri", "krishnamurti", "bv_raman", "yukteshwar", "true_pushya"],
                    "default": "lahiri",
                },
                "birth_nakshatra_index": {"type": "integer", "minimum": 0, "maximum": 26},
                "birth_rashi_index": {"type": "integer", "minimum": 0, "maximum": 11},
                "lang": {"type": "string", "enum": ["en", "bn", "hi"], "default": "en"},
            },
            "required": [],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "calculate_kundli_summary",
        "description": (
            "Calculate a compact Vedic Birth Chart (Janma Kundli) with D1/D9 positions, "
            "Ascendant, Moon Rashi, Nakshatra, current Vimshottari Mahadasha/Antardasha dates, "
            "Yogas, Doshas, and Ashtakavarga SAV."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "default": "Native"},
                "gender": {
                    "type": "string",
                    "enum": ["male", "female", "other"],
                    "default": "male",
                },
                "year": {"type": "integer", "minimum": 1800, "maximum": 2100},
                "month": {"type": "integer", "minimum": 1, "maximum": 12},
                "day": {"type": "integer", "minimum": 1, "maximum": 31},
                "hour": {"type": "integer", "minimum": 0, "maximum": 23, "default": 12},
                "minute": {"type": "integer", "minimum": 0, "maximum": 59, "default": 0},
                "latitude": {"type": "number", "minimum": -90, "maximum": 90, "default": 22.5726},
                "longitude": {
                    "type": "number",
                    "minimum": -180,
                    "maximum": 180,
                    "default": 88.3639,
                },
                "timezone": {"type": "number", "minimum": -12, "maximum": 14, "default": 5.5},
                "timezone_name": {
                    "type": "string",
                    "description": "Optional IANA timezone e.g. 'Asia/Kolkata'",
                },
                "place": {"type": "string", "default": "Kolkata, India"},
                "ayanamsa": {
                    "type": "string",
                    "enum": [
                        "lahiri",
                        "krishnamurti",
                        "bv_raman",
                        "yukteshwar",
                        "suryasiddhanta",
                        "true_pushya",
                    ],
                    "default": "lahiri",
                },
                "lang": {"type": "string", "enum": ["en", "bn", "hi"], "default": "en"},
            },
            "required": ["year", "month", "day"],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "check_numerology",
        "description": (
            "Compute Vedic + Chaldean Numerology: Mulank, Bhagyank, Kua, Lo Shu & Vedic Grids, "
            "Raj Yogas, Chaldean Name compound & sound vibrations, optional Mobile number "
            "audit, and active Dasha insight."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "full_name": {"type": "string", "minLength": 1, "maxLength": 100},
                "birth_date": {"type": "string", "description": "YYYY-MM-DD"},
                "gender": {
                    "type": "string",
                    "enum": ["male", "female", "other"],
                    "default": "male",
                },
                "mobile_number": {
                    "type": "string",
                    "description": "Optional 10-digit mobile number",
                },
                "prediction_year": {"type": "integer", "minimum": 1950, "maximum": 2100},
                "lang": {"type": "string", "enum": ["en", "bn", "hi"], "default": "en"},
            },
            "required": ["full_name", "birth_date"],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    {
        "name": "audit_vastu_direction",
        "description": (
            "Audit a property entrance compass degree (0-359.99 deg -> exact 32-Pada deity) and "
            "optional room zone placements plus optional Ayadi Shadvarga dimensions via MahaVastu."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "main_entrance_degree": {"type": "number", "minimum": 0, "maximum": 359.99},
                "placements": {
                    "type": "object",
                    "description": (
                        "Optional room-to-zone map, e.g. "
                        "{'kitchen': 'SE', 'master_bedroom': 'SW', 'toilet': 'SSW'}"
                    ),
                    "additionalProperties": {"type": "string"},
                },
                "property_type": {
                    "type": "string",
                    "enum": ["residential", "commercial", "industrial"],
                    "default": "residential",
                },
                "focus_goal": {
                    "type": "string",
                    "description": "Optional goal: wealth, marriage, health, career, education",
                },
                "plot_length": {"type": "number", "exclusiveMinimum": 0},
                "plot_width": {"type": "number", "exclusiveMinimum": 0},
                "plot_unit": {
                    "type": "string",
                    "enum": ["feet", "meter", "hasta", "yard"],
                    "default": "feet",
                },
                "lang": {"type": "string", "enum": ["en", "bn", "hi"], "default": "en"},
            },
            "required": ["main_entrance_degree"],
        },
        "annotations": {"readOnlyHint": True, "idempotentHint": True, "openWorldHint": False},
    },
]

# ---------------------------------------------------------------------------
# 2. MCP Resources (4 Deepali 109p PDF Canon Resources)
# ---------------------------------------------------------------------------
MCP_RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "tarot://deck/index",
        "name": "Complete 78-Card Tarot Deck Index",
        "description": (
            "Canonical index of all 78 Tarot cards with Element, Space element, "
            "Vedic Graha, Yes/No polarity, and spread list."
        ),
        "mimeType": "application/json",
    },
    {
        "uri": "tarot://canon/time-events",
        "name": "Deepali 109p PDF Time Events (P57), Planet-Days (P8) & Yes/No Rules",
        "description": (
            "Authoritative P57 Suit timing speeds/seasons/signs, P8 Number-Planet-Day "
            "table, and PDF Yes/No overrides."
        ),
        "mimeType": "application/json",
    },
    {
        "uri": "tarot://canon/court-personas",
        "name": "Deepali 109p PDF Court Personas (P38)",
        "description": (
            "Court card age, maturity & behavioural archetypes "
            "(Page, Knight, Queen, King) in EN/BN/HI."
        ),
        "mimeType": "application/json",
    },
    {
        "uri": "tarot://canon/major-archetypes",
        "name": "Deepali 109p PDF Major Arcana Archetypes & Special Signals",
        "description": (
            "All 22 Major Arcana Upright + P14 Reversed Archetype tags and "
            "PDF P14-P108 Special Life Event Signals."
        ),
        "mimeType": "application/json",
    },
]


def read_mcp_resource(uri: str) -> dict[str, Any] | None:
    """Return MCP resources/read result dict for a known URI, or None if unknown."""
    payload: Any = None
    if uri == "tarot://deck/index":
        payload = {
            "total_cards": len(ALL_TAROT_CARDS),
            "spreads": [
                {"id": s.id, "name": s.name, "card_count": s.card_count, "category": s.category}
                for s in get_all_spreads()
            ],
            "cards": [
                {
                    "id": c["id"],
                    "name": c["name"],
                    "arcana": c["arcana"],
                    "suit": c.get("suit"),
                    "number": c.get("number"),
                    "element": c["element"],
                    "vedic_graha": c.get("vedic_graha"),
                    "archetype_tag": MAJOR_ARCHETYPE_TAGS.get(c["id"], {}).get("en"),
                }
                for c in ALL_TAROT_CARDS
            ],
        }
    elif uri == "tarot://canon/time-events":
        payload = {
            "suit_time_events_p57": SUIT_TIME_EVENTS_P57,
            "number_planet_day_p8": NUMBER_PLANET_DAY_P8,
            "yes_no_overrides": {
                k: {
                    "upright_label": v[0],
                    "upright_polarity": v[1],
                    "reversed_label": v[2],
                    "reversed_polarity": v[3],
                }
                for k, v in PDF_YES_NO_OVERRIDES.items()
            },
        }
    elif uri == "tarot://canon/court-personas":
        payload = {"court_personas_p38": COURT_PERSONA_I18N}
    elif uri == "tarot://canon/major-archetypes":
        payload = {
            "major_archetype_tags": MAJOR_ARCHETYPE_TAGS,
            "major_archetype_reversed_tags_p14": MAJOR_ARCHETYPE_REVERSED_TAGS,
            "special_life_signals": {
                f"{cid}:{ori}": val for (cid, ori), val in PDF_SPECIAL_LIFE_SIGNALS.items()
            },
        }
    else:
        return None

    return {
        "contents": [
            {
                "uri": uri,
                "mimeType": "application/json",
                "text": json.dumps(payload, ensure_ascii=False),
            }
        ]
    }


# ---------------------------------------------------------------------------
# 3. MCP Prompts (2 Guided Astro-Tarot Workflows)
# ---------------------------------------------------------------------------
MCP_PROMPTS: list[dict[str, Any]] = [
    {
        "name": "astro-tarot-synergy",
        "description": (
            "Combine Vedic Kundli Moon Sign / running Dasha with a live Tarot spread "
            "for deep holistic guidance."
        ),
        "arguments": [
            {"name": "question", "description": "The seeker's core question", "required": True},
            {
                "name": "moon_sign",
                "description": "Vedic Moon Sign if known (optional)",
                "required": False,
            },
            {
                "name": "dasha_lord",
                "description": "Running Vimshottari Mahadasha planet (optional)",
                "required": False,
            },
            {
                "name": "category",
                "description": "general|love|career|finance|health|spiritual",
                "required": False,
            },
            {"name": "lang", "description": "en|bn|hi", "required": False},
        ],
    },
    {
        "name": "yes-no-decision-audit",
        "description": (
            "Run a decisive Yes/No polarity and Deepali P57 Time-Events Tarot audit "
            "on two choices or a single decision."
        ),
        "arguments": [
            {"name": "question", "description": "Decision or Yes/No question", "required": True},
            {
                "name": "spread_id",
                "description": "past_present_future or two_choices",
                "required": False,
            },
            {"name": "lang", "description": "en|bn|hi", "required": False},
        ],
    },
]


def get_mcp_prompt(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Resolve an MCP prompt by name with supplied template arguments."""
    args = arguments or {}
    if name == "astro-tarot-synergy":
        question = str(args.get("question") or "General spiritual & career direction")
        moon_sign = str(args.get("moon_sign") or "").strip()
        dasha_lord = str(args.get("dasha_lord") or "").strip()
        category = str(args.get("category") or "general").strip()
        lang = str(args.get("lang") or "en").strip()
        context_bits = []
        if moon_sign:
            context_bits.append(f"user_moon_sign='{moon_sign}'")
        if dasha_lord:
            context_bits.append(f"active_dasha_lord='{dasha_lord}'")
        ctx_str = (
            ", ".join(context_bits)
            or "no Vedic chart context supplied (ask DOB or call calculate_kundli_summary first)"
        )
        text = (
            f"Perform an Astro-Tarot Synergy reading in language '{lang}' for:\n"
            f"Question: {question}\n"
            f"Category: {category}\n"
            f"Vedic Context: {ctx_str}\n\n"
            "Instructions:\n"
            "1. Call `draw_tarot_spread` with appropriate spread_id ('career_wealth', "
            "'love_soulmate', or 'past_present_future'), category, question, lang, "
            "and Vedic context.\n"
            "2. Explain each drawn card's Archetype Tag, Yes/No polarity, Deepali PDF "
            "Special Signals, Space/Akasha ratio, Court Personas, and Elemental link.\n"
            "3. Synthesize predicted timeframe (PDF P57), Vedic Graha & Dasha resonance, "
            "and prescribed Vedic Mantra + Remedy.\n"
            "4. Close with the DivinLink interactive Tarot URL returned by the tool."
        )
        return {
            "description": (
                "Astro-Tarot Synergy workflow combining Vedic Kundli resonance "
                "with the 78-card Deepali canon."
            ),
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        }

    if name == "yes-no-decision-audit":
        question = str(args.get("question") or "Should I take this path?")
        spread_id = str(args.get("spread_id") or "past_present_future").strip()
        if spread_id not in {"past_present_future", "two_choices"}:
            spread_id = "past_present_future"
        lang = str(args.get("lang") or "en").strip()
        text = (
            f"Perform a Yes/No & Timing Tarot Audit in language '{lang}' for:\n"
            f"Decision Question: {question}\n\n"
            "Instructions:\n"
            f"1. Call `draw_tarot_spread` with spread_id='{spread_id}', "
            f"question='{question}', lang='{lang}'.\n"
            "2. Report `divine_verdict` and `favorable_score` alongside each card's "
            "individual `yes_no` & `yes_no_summary`.\n"
            "3. Highlight PDF P57 timing speed/season, reversed blockages, "
            "and actionable guidance."
        )
        return {
            "description": "Decisive Yes/No & Time-Events Tarot audit workflow.",
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        }

    return None
