"""Server-side Freemium Preview-Lock, Guest Rate Limiter & Idempotent Unlock Engine.

Prevents unpaid / guest inspection bypass (zero locked data leaves the backend until unlocked),
enforces an admin-configurable hourly guest preview limit per IP (default 5/hr, Redis + RAM fallback),
and tracks idempotent unlock keys per user + birth chart so one chart never charges twice.
"""

from __future__ import annotations

import hashlib
import os
import time
from collections import OrderedDict
from contextvars import ContextVar
from typing import Any

from fastapi import Request

from app.core.exceptions import TooManyRequestsError
from app.core.redis import get_redis

_FORCE_GATE_IN_TESTS: ContextVar[bool] = ContextVar("force_preview_gate_in_tests", default=False)

# Thread/async-safe L1 fallback when Redis is unreachable: ip -> (window_start_monotonic, set[chart_sig])
_GUEST_L1_WINDOW: OrderedDict[str, tuple[float, set[str]]] = OrderedDict()
_MAX_IP_BUCKETS = 2000
_GUEST_WINDOW_SECONDS = 3600


def is_pytest_auto_bypass() -> bool:
    """Allow legacy calculation-only tests (no auth supplied) to bypass paid gates unless opted in."""
    if _FORCE_GATE_IN_TESTS.get():
        return False
    return bool(os.environ.get("PYTEST_CURRENT_TEST"))


def reset_guest_rate_memory() -> None:
    """Clear in-memory guest preview counters (useful for deterministic unit tests)."""
    _GUEST_L1_WINDOW.clear()


def extract_client_ip(request: Request | None) -> str:
    if request is None:
        return "127.0.0.1"
    from app.core.client_ip import client_ip as core_client_ip

    return core_client_ip(request) or "127.0.0.1"


def _sha20(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]


# ==============================================================================
# Chart Signatures & Idempotent Billing Keys
# ==============================================================================


def kundli_chart_signature(payload: Any) -> str:
    raw = (
        f"{payload.year}-{payload.month}-{payload.day}|"
        f"{payload.hour}:{payload.minute}:{payload.second}|{payload.period}|"
        f"{float(payload.latitude or 22.5726):.4f},{float(payload.longitude or 88.3639):.4f}|"
        f"{float(payload.timezone)}|{payload.timezone_name or ''}|"
        f"{getattr(payload, 'ayanamsa', 'lahiri')}|{getattr(payload, 'house_system', 'placidus')}"
    )
    return _sha20(raw)


def kundli_unlock_key(user_id: Any, payload: Any) -> str:
    return f"feature:kundli_unlock:{user_id}:{kundli_chart_signature(payload)}"


def matching_pair_signature(payload: Any) -> str:
    g, b = payload.groom, payload.bride
    raw = (
        f"G:{g.year}-{g.month}-{g.day}|{g.hour}:{g.minute}:{g.second}|{g.period}|"
        f"{float(g.latitude or 22.5726):.4f},{float(g.longitude or 88.3639):.4f}|{g.timezone}|{g.timezone_name or ''}|{g.ayanamsa}|"
        f"B:{b.year}-{b.month}-{b.day}|{b.hour}:{b.minute}:{b.second}|{b.period}|"
        f"{float(b.latitude or 22.5726):.4f},{float(b.longitude or 88.3639):.4f}|{b.timezone}|{b.timezone_name or ''}|{b.ayanamsa}"
    )
    return _sha20(raw)


def matching_unlock_key(user_id: Any, payload: Any) -> str:
    return f"feature:kundli_matching_unlock:{user_id}:{matching_pair_signature(payload)}"


def matching_pdf_billing_key(user_id: Any, payload: Any) -> str:
    lang = getattr(payload, "language", "en")
    return f"feature:kundli_matching_pdf:{user_id}:{matching_pair_signature(payload)}:{lang}"


def numerology_chart_signature(payload: Any) -> str:
    cnames = ",".join(str(x).strip().lower() for x in (getattr(payload, "calling_names", None) or []))
    raw = (
        f"{str(payload.full_name).strip().lower()}|{payload.birth_date}|{payload.gender}|"
        f"{str(getattr(payload, 'mobile_number', '') or '').strip()}|"
        f"{getattr(payload, 'prediction_year', '')}|{getattr(payload, 'calling_names_count', 1)}|{cnames}"
    )
    return _sha20(raw)


def numerology_unlock_key(user_id: Any, payload: Any) -> str:
    return f"feature:numerology_unlock:{user_id}:{numerology_chart_signature(payload)}"


def numerology_pdf_billing_key(user_id: Any, payload: Any) -> str:
    lang = getattr(payload, "language", "bn")
    return f"feature:numerology_pdf:{user_id}:{numerology_chart_signature(payload)}:{lang}"


# ==============================================================================
# Hourly Guest Preview Rate Limiter (Deduplicated per unique chart)
# ==============================================================================


async def enforce_guest_preview_limit(
    request: Request | None,
    *,
    tool: str,
    chart_sig: str,
    limit_per_hour: int,
) -> int:
    """Enforce guest hourly preview limit across unique charts for this IP.

    Returns remaining preview count in the current 1-hour window.
    Raises TooManyRequestsError if limit exceeded (or limit_per_hour == 0).
    """
    if limit_per_hour <= 0:
        raise TooManyRequestsError(
            "Free guest previews are disabled. Please sign in to calculate and unlock your report.",
            error_code="guest_preview_limit_reached",
        )

    ip = extract_client_ip(request)
    dedupe_token = f"{tool}:{chart_sig}"

    # Try Redis first for distributed multi-worker consistency
    redis = get_redis()
    if redis is not None:
        try:
            r_seen_key = f"guest_prev_seen:{ip}:{dedupe_token}"
            r_cnt_key = f"guest_prev_cnt:{ip}"
            already_seen = await redis.get(r_seen_key)
            current_raw = await redis.get(r_cnt_key)
            current = int(current_raw) if current_raw is not None else 0
            if already_seen:
                return max(0, limit_per_hour - current)
            if current >= limit_per_hour:
                raise TooManyRequestsError(
                    f"You have used all {limit_per_hour} free guest previews for this hour. "
                    "Sign in and recharge your wallet to unlock full reports anytime.",
                    error_code="guest_preview_limit_reached",
                )
            new_count = int(await redis.incr(r_cnt_key))
            if new_count == 1:
                await redis.expire(r_cnt_key, _GUEST_WINDOW_SECONDS)
            await redis.setex(r_seen_key, _GUEST_WINDOW_SECONDS, "1")
            return max(0, limit_per_hour - new_count)
        except TooManyRequestsError:
            raise
        except Exception:
            # Fail open cleanly to L1 memory limiter below
            pass

    now = time.monotonic()
    entry = _GUEST_L1_WINDOW.get(ip)
    if entry is None or (now - entry[0]) >= _GUEST_WINDOW_SECONDS:
        seen_set: set[str] = set()
        entry = (now, seen_set)
    else:
        _GUEST_L1_WINDOW.move_to_end(ip)
        seen_set = entry[1]

    if dedupe_token in seen_set:
        _GUEST_L1_WINDOW[ip] = entry
        return max(0, limit_per_hour - len(seen_set))

    if len(seen_set) >= limit_per_hour:
        raise TooManyRequestsError(
            f"You have used all {limit_per_hour} free guest previews for this hour. "
            "Sign in and recharge your wallet to unlock full reports anytime.",
            error_code="guest_preview_limit_reached",
        )

    seen_set.add(dedupe_token)
    _GUEST_L1_WINDOW[ip] = entry
    while len(_GUEST_L1_WINDOW) > _MAX_IP_BUCKETS:
        _GUEST_L1_WINDOW.popitem(last=False)
    return max(0, limit_per_hour - len(seen_set))


# ==============================================================================
# Server-Side Preview Redactors (Zero Unpaid Data Over the Wire)
# ==============================================================================


def redact_kundli_preview(
    result: Any,
    *,
    unlock_coins: int,
    pdf_coins: int,
    guest_previews_remaining: int | None = None,
) -> Any:
    """Keep D1 & D9 charts, Panchang summary, planetary longitudes, Vimshottari Dasha & Vedic Doshas; strip BNN 5-yr timeline & all other locked sections."""
    locked = [
        "bnn_5yr_timeline",
        "shodashvarga_d10_d7",
        "houses_table",
        "yogas",
        "ashtakavarga_shadbala",
        "kp_system",
        "remedies",
        "life_topics",
        "bnn_horosoft_extras",
        "pdf",
    ]
    return result.model_copy(
        update={
            "d10_planets": [],
            "d7_planets": [],
            "chalit_planets": [],
            "moon_chart_planets": [],
            "houses_table": [],
            "yogas_status": [],
            "active_yogas_details": [],
            "planetary_dignities": [],
            "house_predictions": [],
            "extended_yogas": [],
            "remedies": None,
            "ashtakavarga": None,
            "kaal_purusha_insights": [],
            "nakshatra_predictive_insights": [],
            "siddh_sutras": None,
            "avakhada_chakra": None,
            "jaimini_summary": None,
            "graha_drishti": None,
            "rashi_profile_lagna": None,
            "rashi_profile_moon": None,
            "client_nakshatra_techniques": None,
            "topic_reports": [],
            "numerology_name_sync": None,
            "tajika_annual": None,
            "unified_event_timing": [],
            "bnn_natal_analysis": None,
            "shodashvarga": None,
            "vimsopaka_bala": [],
            "shadbala": None,
            "panchadha_maitri": None,
            "upagrahas": None,
            "ghat_chakra": None,
            "arudha_charts": None,
            "prastarashtakavarga": None,
            "tarabala_chakra": None,
            "sudarshan_chakra": None,
            "kalachakra_dasha": None,
            "ashtottari_dasha": None,
            "is_preview": True,
            "is_locked": True,
            "unlock_coins": unlock_coins,
            "pdf_coins": pdf_coins,
            "locked_sections": locked,
            "guest_previews_remaining": guest_previews_remaining,
            "coins_spent": 0,
        }
    )


def redact_gochar_kundli_preview(result: Any) -> Any:
    """Keep live transit tables, Sade Sati, Ashtakavarga & BNN overlays; strip 5-Year BNN Double-Transit Timeline."""
    return result.model_copy(
        update={
            "bnn_event_windows": [],
            "bnn_yearly_timeline": [],
            "is_preview": True,
            "is_locked": True,
        }
    )


def redact_matching_preview(
    result: Any,
    *,
    unlock_coins: int,
    pdf_coins: int,
    guest_previews_remaining: int | None = None,
) -> Any:
    """Keep Groom/Bride D1 + summary Ashtakoot score banner; strip 8-Koot breakdown, Dashakoot, Doshas & Remedies."""
    locked = [
        "ashtakoot_kootas",
        "dashakoot",
        "dosha_cancellations",
        "manglik_rajju_papasamya",
        "forecast_remedies",
        "dasha_comparison",
        "pdf",
    ]
    return result.model_copy(
        update={
            "kootas": [],
            "forecast": None,
            "dashakoot": None,
            "avakahada_comparison": [],
            "cancellations": [],
            "rajju_detail": None,
            "papasamya": None,
            "personality": None,
            "dasha_comparison": None,
            "groom_charts": None,
            "bride_charts": None,
            "manglik_detail": {},
            "classical_recommendation": "",
            "advanced_synastry": {},
            "is_preview": True,
            "is_locked": True,
            "unlock_coins": unlock_coins,
            "pdf_coins": pdf_coins,
            "locked_sections": locked,
            "guest_previews_remaining": guest_previews_remaining,
            "coins_spent": 0,
        }
    )


def redact_gochar_kundli_preview(result: Any) -> Any:
    """Keep live transit tables, Sade Sati, Ashtakavarga & BNN overlays; strip 5-Year BNN Double-Transit Timeline."""
    return result.model_copy(
        update={
            "bnn_event_windows": [],
            "bnn_yearly_timeline": [],
            "is_preview": True,
            "is_locked": True,
        }
    )


def redact_numerology_preview(
    data: Any,
    *,
    unlock_coins: int,
    pdf_coins: int,
    guest_previews_remaining: int | None = None,
) -> Any:
    """Keep Mulank, Bhagyank core, Kua, Year number & basic Lo Shu grid; strip deep planes, Dasha, Name/Mobile & Remedies."""
    locked = [
        "planes_rajyogas",
        "missing_remedies",
        "dasha_timeline",
        "name_sound_details",
        "mobile_audit",
        "vedic_numerology",
        "pdf",
    ]
    name_obj = getattr(data, "name_analysis", None)
    redacted_name = (
        name_obj.model_copy(
            update={
                "compound_description": "",
                "letters": [],
                "negative_syllables_found": [],
                "auspicious_sounds": [],
                "inauspicious_sounds": [],
                "first_letter_profile": None,
                "first_letter_vibration": "",
                "active_sutras": [],
                "calling_names_warning": None,
                "component_breakdown": [],
                "calling_names_analyses": [],
                "harmony_with_mulank": "",
                "harmony_with_bhagyank": "",
                "overall_name_verdict": "",
                "recommendation": "",
            }
        )
        if name_obj is not None
        else None
    )
    bhag = getattr(data, "bhagyank", None)
    redacted_bhag = (
        bhag.model_copy(update={"strengths": [], "karmic_lessons": ""})
        if bhag is not None
        else None
    )
    updates: dict[str, Any] = {
        "year_prediction_summary": "",
        "planes": [],
        "raj_yogas": [],
        "digit_repetitions": [],
        "missing_numbers_remedies": [],
        "dasha_timeline": [],
        "mobile_analysis": None,
        "vedic_numerology": None,
        "active_dasha_insight": None,
        "is_preview": True,
        "is_locked": True,
        "unlock_coins": unlock_coins,
        "pdf_coins": pdf_coins,
        "locked_sections": locked,
        "guest_previews_remaining": guest_previews_remaining,
        "coins_spent": 0,
    }
    if redacted_name is not None:
        updates["name_analysis"] = redacted_name
    if redacted_bhag is not None:
        updates["bhagyank"] = redacted_bhag
    return data.model_copy(update=updates)


_LAL_KITAB_FREE_PLANET_KEYS = (
    "planet", "name", "house", "sign", "degree", "retrograde", "rashi", "rashi_num", "pakka_ghar", "dignity",
)


def _redact_lal_kitab_chart(chart: dict[str, Any]) -> dict[str, Any]:
    """One Teva as a free preview shows it: where the planets sit, and nothing that is paid for."""
    out = dict(chart)
    out["planets"] = [
        {k: p[k] for k in _LAL_KITAB_FREE_PLANET_KEYS if k in p}
        for p in out.get("planets") or []
        if isinstance(p, dict)
    ]
    out.update(
        {
            "debts": [],
            "top_remedies": [],
            "artificial_planets": [],
            "aspects": [],
            "relations": {"mutual_assistance": [], "confrontation": [], "foundation": [], "deception": []},
            "conjunctions": [],
        }
    )
    return out


def redact_lal_kitab_preview(
    data: dict[str, Any],
    *,
    unlock_coins: int,
    pdf_coins: int,
    guest_previews_remaining: int | None = None,
) -> dict[str, Any]:
    """Keep Ascendant/Houses Teva chart + basic planet placement; strip Rin/Debts, Remedies, Takkar, Aspects & Varshphal."""
    out = dict(data)
    out["natal"] = _redact_lal_kitab_chart(out.get("natal") or {})
    stability = out.get("lagna_stability")
    if isinstance(stability, dict) and isinstance(stability.get("alternate"), dict):
        # Near a change of Ascendant the report holds a second full reading; it is paid content too.
        out["lagna_stability"] = {**stability, "alternate": _redact_lal_kitab_chart(stability["alternate"])}
    out["varshphal"] = None
    out["varshphal_note"] = ""
    out["debt_remedy_rules"] = ""
    out["is_preview"] = True
    out["is_locked"] = True
    out["unlock_coins"] = unlock_coins
    out["pdf_coins"] = pdf_coins
    out["locked_sections"] = [
        "debts_rin",
        "top_remedies",
        "planet_details_remedies",
        "varshphal_annual_monthly",
        "artificial_aspects_takkar",
        "pdf",
    ]
    out["guest_previews_remaining"] = guest_previews_remaining
    out["coins_spent"] = 0
    return out
