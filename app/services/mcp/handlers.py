"""MCP tool execution handlers reusing DivinLink's verified Tarot & Vedic engines."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from app.schemas.astrology import DailyHoroscopeRequest, KundliCalculateRequest
from app.schemas.tarot import DailyTarotRequest, TarotDrawRequest
from app.services.astrology.daily_horoscope import calculate_daily_horoscope
from app.services.astrology.kundli_service import calculate_kundli
from app.services.astrology.numerology_engine import calculate_full_numerology
from app.services.astrology.vastu_engine import calculate_ayadi_shadvarga, perform_vastu_audit
from app.services.tarot.engine import (
    draw_tarot_spread,
    get_all_cards,
    get_daily_tarot_card,
    resolve_card_query,
    summarize_tarot_card_compact,
    summarize_tarot_reading_compact,
)

LangCode = str


def _norm_lang(raw: Any) -> str:
    val = str(raw or "en").lower().strip()
    return val if val in ("en", "bn", "hi") else "en"


class ToolExecutionError(Exception):
    """Raised when a tool invocation receives invalid inputs."""


async def _handle_get_tarot_card(args: dict[str, Any]) -> dict[str, Any]:
    lang = _norm_lang(args.get("lang"))
    query = str(args.get("card_query") or "").strip()
    if not query:
        raise ToolExecutionError("'card_query' is required.")
    card = await asyncio.to_thread(resolve_card_query, query, lang)
    if card is None:
        raise ToolExecutionError(
            f"No Tarot card matched '{query}'. "
            "Try e.g. 'The Fool', 'King of Wands', or 'king_of_wands'."
        )
    return summarize_tarot_card_compact(card)


async def _handle_search_tarot_cards(args: dict[str, Any]) -> dict[str, Any]:
    lang = _norm_lang(args.get("lang"))
    limit = int(args.get("limit") or 20)
    limit = max(1, min(78, limit))
    cards = await asyncio.to_thread(
        get_all_cards,
        args.get("arcana"),
        args.get("suit"),
        args.get("element"),
        args.get("yes_no"),
        args.get("query"),
        lang,
    )
    items = [
        {
            "id": c.id,
            "name": c.name,
            "arcana": c.arcana,
            "suit": c.suit,
            "element": c.element,
            "space_element": c.space_element,
            "vedic_graha": c.vedic_graha,
            "yes_no": c.yes_no,
            "archetype_tag": c.archetype_tag,
            "decan": c.decan,
            "one_liner": c.one_liner,
        }
        for c in cards[:limit]
    ]
    return {
        "total_matched": len(cards),
        "returned": len(items),
        "language": lang,
        "cards": items,
        "url": "https://divinlink.com/tarot",
    }


async def _handle_draw_tarot_spread(args: dict[str, Any]) -> dict[str, Any]:
    lang = _norm_lang(args.get("lang"))
    req = TarotDrawRequest(
        spread_id=str(args.get("spread_id") or "past_present_future"),
        category=str(args.get("category") or "general"),  # type: ignore[arg-type]
        language=lang,  # type: ignore[arg-type]
        question=args.get("question"),
        user_moon_sign=args.get("user_moon_sign"),
        active_dasha_lord=args.get("active_dasha_lord"),
        selected_indices=args.get("selected_indices"),
    )
    resp = await asyncio.to_thread(draw_tarot_spread, req)
    return summarize_tarot_reading_compact(resp)


async def _handle_get_daily_tarot_card(args: dict[str, Any]) -> dict[str, Any]:
    lang = _norm_lang(args.get("lang"))
    req = DailyTarotRequest(
        category=str(args.get("category") or "general"),  # type: ignore[arg-type]
        language=lang,  # type: ignore[arg-type]
        date_str=args.get("date_str"),
        moon_sign=args.get("moon_sign"),
    )
    resp = await asyncio.to_thread(get_daily_tarot_card, req)
    return summarize_tarot_reading_compact(resp)


async def _handle_get_daily_panchang(args: dict[str, Any]) -> dict[str, Any]:
    lang = _norm_lang(args.get("lang"))
    ayan = str(args.get("ayanamsa") or "lahiri").lower().strip()
    if ayan not in ("lahiri", "krishnamurti", "bv_raman", "yukteshwar", "true_pushya"):
        ayan = "lahiri"
    req = DailyHoroscopeRequest(
        date=args.get("date"),
        latitude=float(args.get("latitude", 22.5726)),
        longitude=float(args.get("longitude", 88.3639)),
        timezone=float(args.get("timezone", 5.5)),
        language=lang,  # type: ignore[arg-type]
        ayanamsa=ayan,  # type: ignore[arg-type]
        birth_nakshatra_index=args.get("birth_nakshatra_index"),
        birth_rashi_index=args.get("birth_rashi_index"),
    )
    horo = await asyncio.to_thread(calculate_daily_horoscope, req)
    p = horo.panchang
    return {
        "date": horo.date,
        "day_of_week": horo.day_of_week,
        "vara_lord": horo.vara_lord,
        "moon_sign": horo.moon_sign,
        "moon_degree": horo.moon_degree,
        "sun_sign": horo.sun_sign,
        "tithi": p.tithi,
        "tithi_end_time": p.tithi_end_time,
        "paksha": p.paksha,
        "nakshatra": p.nakshatra,
        "nakshatra_pada": p.nakshatra_pada,
        "nakshatra_end_time": p.nakshatra_end_time,
        "yoga": p.yoga,
        "karana": p.karana,
        "sunrise": p.sunrise,
        "sunset": p.sunset,
        "moonrise": p.moonrise,
        "moonset": p.moonset,
        "rahu_kaal": p.rahu_kaal,
        "yamaganda": p.yamaganda,
        "gulika_kaal": p.gulika_kaal,
        "abhijit_muhurat": p.abhijit_muhurat,
        "brahma_muhurat": p.brahma_muhurat,
        "godhuli_muhurat": p.godhuli_muhurat,
        "amrit_kaal": p.amrit_kaal,
        "durmuhurat": p.durmuhurat,
        "bhadra_kaal": p.bhadra_kaal,
        "hindu_month_amanta": p.hindu_month_amanta,
        "hindu_month_purnimanta": p.hindu_month_purnimanta,
        "vikram_samvat": p.vikram_samvat,
        "shaka_samvat": p.shaka_samvat,
        "bengali_year": p.bengali_year,
        "ritu": p.ritu,
        "ayana": p.ayana,
        "special_yogas": p.special_yogas,
        "daily_vrat_festival": p.daily_vrat_festival,
        "disha_shoola": p.disha_shoola,
        "disha_remedy": p.disha_remedy,
        "panchak": p.panchak.model_dump() if p.panchak else None,
        "personalized_panchang": p.personalized_panchang,
        "url": "https://divinlink.com/panchang",
    }


async def _handle_calculate_kundli_summary(args: dict[str, Any]) -> dict[str, Any]:
    for required_key in ("year", "month", "day"):
        if required_key not in args:
            raise ToolExecutionError(f"'{required_key}' is required.")
    lang = _norm_lang(args.get("lang"))
    ayan = str(args.get("ayanamsa") or "lahiri").lower().strip()
    valid_ayan = {
        "lahiri",
        "krishnamurti",
        "bv_raman",
        "yukteshwar",
        "suryasiddhanta",
        "true_pushya",
    }
    if ayan not in valid_ayan:
        ayan = "lahiri"

    req = KundliCalculateRequest(
        name=str(args.get("name") or "Native"),
        gender=str(args.get("gender") or "male"),  # type: ignore[arg-type]
        day=int(args["day"]),
        month=int(args["month"]),
        year=int(args["year"]),
        hour=int(args.get("hour", 12)),
        minute=int(args.get("minute", 0)),
        period="24H",
        place=str(args.get("place") or "Kolkata, India"),
        latitude=float(args.get("latitude", 22.5726)),
        longitude=float(args.get("longitude", 88.3639)),
        timezone=float(args.get("timezone", 5.5)),
        timezone_name=args.get("timezone_name"),
        ayanamsa=ayan,  # type: ignore[arg-type]
        language=lang,  # type: ignore[arg-type]
    )
    resp = await asyncio.to_thread(calculate_kundli, req)
    dignities = {d.planet: d for d in (resp.planetary_dignities or [])}
    planets_compact = [
        {
            "name": p.name,
            "sign_num": p.sign_num,
            "house_num": p.house_num,
            "degree": p.degree,
            "d9_sign_num": p.d9_sign_num,
            "retrograde": p.is_retrograde,
            "dignity": getattr(dignities.get(p.name), "dignity", None),
            "combust": bool(getattr(dignities.get(p.name), "is_combust", False)),
        }
        for p in resp.d1_planets
    ]
    current_dasha = resp.current_dasha.model_dump() if resp.current_dasha else None
    active_yogas = [y.name for y in (resp.yogas_status or []) if getattr(y, "is_present", True)][
        :12
    ]
    doshas = [
        {
            "name": d.dosha_name,
            "present": bool(d.is_present),
            "severity": d.severity,
            "percentage": d.percentage,
        }
        for d in (resp.doshas_analysis or [])
        if d.key != "badhak"
    ]
    # Every chart has a Badhak planet, so it is told apart from the doshas.
    badhak = next((d for d in (resp.doshas_analysis or []) if d.key == "badhak"), None)
    sav = None
    if resp.ashtakavarga and getattr(resp.ashtakavarga, "sav", None):
        sav = resp.ashtakavarga.sav

    return {
        "name": resp.personal_details.name,
        "date_of_birth": resp.personal_details.date_of_birth,
        "time_of_birth": resp.personal_details.time_of_birth,
        "place": resp.astronomical_info.place,
        "ayanamsa": resp.astronomical_info.ayan_type,
        "ascendant": resp.astro_positions.asc,
        "ascendant_lord": resp.astro_positions.asc_lord,
        "moon_sign": resp.planetary_info.rasi,
        "moon_lord": resp.planetary_info.rasi_lord,
        "nakshatra": resp.planetary_info.nakshatra,
        "nakshatra_lord": resp.planetary_info.nakshatra_lord,
        "gana": resp.planetary_info.gana,
        "nadi": resp.planetary_info.nadi,
        "tithi": resp.astro_positions.tithi,
        "yoga": resp.astro_positions.yoga,
        "planets": planets_compact,
        "current_dasha": current_dasha,
        "yogas": active_yogas,
        "doshas": doshas,
        "badhak_planet": {
            "planet": badhak.planet,
            "position": badhak.specific_type_en,
            "status": badhak.status_label_en,
            "strength": badhak.severity,
            "gemstone": "Never wear the gemstone of this planet.",
        }
        if badhak
        else None,
        "ashtakavarga_sav": sav,
        "url": "https://divinlink.com/kundli",
    }


async def _handle_check_numerology(args: dict[str, Any]) -> dict[str, Any]:
    full_name = str(args.get("full_name") or "").strip()
    birth_date = str(args.get("birth_date") or "").strip()
    if not full_name or not birth_date:
        raise ToolExecutionError("'full_name' and 'birth_date' (YYYY-MM-DD) are required.")
    lang = _norm_lang(args.get("lang"))
    res = await asyncio.to_thread(
        calculate_full_numerology,
        full_name=full_name,
        birth_date_str=birth_date,
        gender=str(args.get("gender") or "male"),
        mobile_number=args.get("mobile_number"),
        prediction_year=args.get("prediction_year"),
        language=lang,
    )
    out: dict[str, Any] = {
        "name": res.name,
        "birth_date": res.birth_date,
        "mulank": {"number": res.mulank.number, "planet": res.mulank.planet},
        "bhagyank": {"number": res.bhagyank.number, "planet": res.bhagyank.planet},
        "kua_number": res.kua_number,
        "personal_year": {
            "number": res.year_prediction_number,
            "summary": res.year_prediction_summary,
        },
        "name_analysis": {
            "chaldean_total": res.name_analysis.chaldean_total,
            "single_number": res.name_analysis.single_number,
            "compound_title": res.name_analysis.compound_name,
            "is_favorable": res.name_analysis.is_favorable_compound,
            "sound_vibration_score": res.name_analysis.sound_vibration_score,
            "verdict": res.name_analysis.overall_name_verdict,
            "recommendation": res.name_analysis.recommendation,
        },
        "raj_yogas": [y.model_dump() for y in (res.raj_yogas or [])],
        "missing_numbers": [m.digit for m in (res.missing_numbers_remedies or [])],
        "active_dasha_insight": res.active_dasha_insight,
        "url": "https://divinlink.com/numerology",
    }
    if res.mobile_analysis is not None:
        m = res.mobile_analysis
        out["mobile_analysis"] = {
            "total_sum": m.total_sum,
            "compound_number": m.compound_number,
            "single_digit": m.single_digit,
            "overall_verdict": m.overall_verdict,
            "avoid_pairs_flagged": m.avoid_pairs_flagged,
            "warnings": m.warnings_avoid[:5],
            "remedial_injections": m.remedial_injections[:5],
        }
    return out


async def _handle_audit_vastu_direction(args: dict[str, Any]) -> dict[str, Any]:
    if "main_entrance_degree" not in args:
        raise ToolExecutionError("'main_entrance_degree' (0-359.99) is required.")
    deg = float(args["main_entrance_degree"])
    lang = _norm_lang(args.get("lang"))
    placements = args.get("placements") or {}
    if not isinstance(placements, dict):
        raise ToolExecutionError(
            "'placements' must be a JSON object mapping room keys to zone codes."
        )
    prop_type = str(args.get("property_type") or "residential")
    focus_goal = args.get("focus_goal")

    audit = await asyncio.to_thread(
        perform_vastu_audit,
        main_entrance_degree=deg,
        placements={str(k): str(v) for k, v in placements.items()},
        property_type=prop_type,
        language=lang,
        focus_goal=str(focus_goal) if focus_goal else None,
    )
    out: dict[str, Any] = {
        "overall_score": audit.overall_score,
        "grade": audit.grade,
        "plan_score": audit.plan_score,
        "main_entrance_pada": audit.main_entrance_pada.model_dump(),
        "entrance_verdict": audit.entrance_verdict,
        "elemental_balance": audit.elemental_balance,
        "warnings_critical": audit.warnings_critical[:8],
        "key_remedies": [r.model_dump() for r in (audit.key_remedies or [])[:6]],
        "url": "https://divinlink.com/vastu",
    }
    length = args.get("plot_length")
    width = args.get("plot_width")
    if length and width:
        ayadi = await asyncio.to_thread(
            calculate_ayadi_shadvarga,
            length=float(length),
            width=float(width),
            unit=str(args.get("plot_unit") or "feet"),
            language=lang,
        )
        out["ayadi_shadvarga"] = {
            "area_sqft": ayadi.area_sqft,
            "kshetraphala_sq_yards": ayadi.kshetraphala,
            "aaya": f"{ayadi.aaya_number} ({ayadi.aaya_name})",
            "is_aaya_auspicious": ayadi.is_auspicious,
            "dhana_vs_rina": f"Dhana {ayadi.dhana_score} vs Rina {ayadi.rina_score}",
            "is_dhana_dominant": ayadi.is_dhana_dominant,
            "nakshatra": ayadi.building_nakshatra_name,
            "shadvarga_score": ayadi.shadvarga_score,
            "shadvarga_grade": ayadi.shadvarga_grade,
        }
    return out


TOOL_HANDLERS: dict[str, Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]] = {
    "get_tarot_card": _handle_get_tarot_card,
    "search_tarot_cards": _handle_search_tarot_cards,
    "draw_tarot_spread": _handle_draw_tarot_spread,
    "get_daily_tarot_card": _handle_get_daily_tarot_card,
    "get_daily_panchang": _handle_get_daily_panchang,
    "calculate_kundli_summary": _handle_calculate_kundli_summary,
    "check_numerology": _handle_check_numerology,
    "audit_vastu_direction": _handle_audit_vastu_direction,
}


async def call_mcp_tool(name: str, arguments: dict[str, Any] | None) -> tuple[dict[str, Any], bool]:
    """Execute a registered MCP tool, returning (payload, is_error)."""
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        raise KeyError(name)
    try:
        data = await handler(arguments or {})
        return data, False
    except (ToolExecutionError, ValueError) as exc:
        return {"error": str(exc)}, True
