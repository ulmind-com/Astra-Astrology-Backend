"""Canonical, non-colliding cache key builders and dynamic post-cache refreshers.

Design invariants:
1. NEVER include `user_id` or `preview_mode` in computation cache keys. Preview redaction and
   coin debits always happen AFTER cache lookup so guests never poison paid caches and paid
   results never leak to guests.
2. Include `name` (hashed) and local `today` date wherever the engine reads them (`name` for
   `numerology_name_sync` / `personal_details`, `today` for running Dasha / Tajika age).
3. Quantize shared city coordinates (`Daily Horoscope`, `Panchang`, `Muhurat`) to `0.01°` (~1 km)
   while keeping natal chart coordinates at `0.0001°` (~11 m) for exact Ascendant precision.
4. Refresh `MuhuratResponse` live `is_active` windows in < 0.1ms on every read so cached
   muhurats never show a stale "Active Now" badge as time advances.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.services import preview_gate

_TIME_12H_RE = re.compile(r"^(\d{1,2}):(\d{2})\s*(AM|PM)$", re.IGNORECASE)


def _sha16(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _norm_str(val: str | None) -> str:
    return (val or "").strip().lower()


def resolve_local_date(
    target_date: str | None,
    tz_offset: float = 5.5,
    tz_name: str | None = None,
) -> str:
    """Resolves optional YYYY-MM-DD against observer local timezone."""
    if target_date and target_date.strip():
        try:
            return datetime.strptime(target_date.strip(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            pass
    if tz_name:
        try:
            return datetime.now(ZoneInfo(tz_name)).date().isoformat()
        except Exception:
            pass
    return (datetime.now(UTC) + timedelta(hours=float(tz_offset))).date().isoformat()


def resolve_horoscope_vedic_date(payload: Any) -> str:
    """Matches daily_horoscope.py sunrise-to-sunrise Vedic Vara date when date is omitted."""
    if getattr(payload, "date", None) and str(payload.date).strip():
        try:
            return datetime.strptime(str(payload.date).strip(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            pass

    tz_offset = float(getattr(payload, "timezone", 5.5) if payload.timezone is not None else 5.5)
    now_local = datetime.now(UTC) + timedelta(hours=tz_offset)
    target_date = now_local.date()
    try:
        from app.services.astrology.calculator import HAS_SWISSEPH, swe

        if HAS_SWISSEPH and swe is not None:
            lat = float(getattr(payload, "latitude", 22.5726) or 22.5726)
            lon = float(getattr(payload, "longitude", 88.3639) or 88.3639)
            jd_mid = swe.julday(target_date.year, target_date.month, target_date.day, 0.0) - (
                tz_offset / 24.0
            )
            rise_res = swe.rise_trans(
                jd_mid, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
            )
            cal_rise_ut = float(rise_res[1][0])
            now_utc = datetime.now(UTC)
            now_jd = swe.julday(
                now_utc.year,
                now_utc.month,
                now_utc.day,
                now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0,
            )
            if now_jd < cal_rise_ut:
                target_date = target_date - timedelta(days=1)
    except Exception:
        pass
    return target_date.isoformat()


# ==============================================================================
# Tier A: High-Reuse Public / Shared-City Keys (L1 + Gzipped L2 Redis)
# ==============================================================================


def daily_horoscope_cache_spec(payload: Any) -> tuple[str, bool]:
    """Returns `(cache_key, use_l2)`.

    Only shared unpersonalized public horoscope/panchang views hit L2 Redis (~10-30 keys/day);
    personalized natal requests stay in L1 LRU to protect Upstash daily command budget.
    """
    vedic_date = resolve_horoscope_vedic_date(payload)
    lat = round(float(getattr(payload, "latitude", 22.5726) or 22.5726), 2)
    lon = round(float(getattr(payload, "longitude", 88.3639) or 88.3639), 2)
    tz = round(float(getattr(payload, "timezone", 5.5) if payload.timezone is not None else 5.5), 2)
    ayan = _norm_str(getattr(payload, "ayanamsa", "lahiri")) or "lahiri"
    lang = getattr(payload, "language", "en") or "en"
    sign = _norm_str(getattr(payload, "sign", None))
    b_nak = getattr(payload, "birth_nakshatra_index", None)
    b_rashi = getattr(payload, "birth_rashi_index", None)
    b_lagna = getattr(payload, "birth_lagna_index", None)
    b_date = getattr(payload, "birth_date", None) or ""
    b_time = getattr(payload, "birth_time", None) or ""
    b_lat = getattr(payload, "birth_latitude", None)
    b_lon = getattr(payload, "birth_longitude", None)
    b_tz = getattr(payload, "birth_timezone", None)
    gender = _norm_str(getattr(payload, "gender", "male"))

    is_personalized = any(
        x is not None and x != "" for x in (b_nak, b_rashi, b_lagna, b_date, b_time)
    )
    digest = _sha16(
        f"{vedic_date}|{lat}|{lon}|{tz}|{ayan}|{lang}|{sign}|"
        f"{b_nak}|{b_rashi}|{b_lagna}|{b_date}|{b_time}|{b_lat}|{b_lon}|{b_tz}|{gender}"
    )
    return f"dh:v1:{vedic_date}:{digest}", not is_personalized


def muhurat_cache_key(payload: Any) -> str:
    tz = round(float(getattr(payload, "timezone", 5.5) if payload.timezone is not None else 5.5), 2)
    resolved_date = resolve_local_date(getattr(payload, "date", None), tz_offset=tz)
    lat = round(float(getattr(payload, "latitude", 22.5726) or 22.5726), 2)
    lon = round(float(getattr(payload, "longitude", 88.3639) or 88.3639), 2)
    lang = getattr(payload, "language", "en") or "en"
    return f"muh:v1:{resolved_date}:{lat}:{lon}:{tz}:{lang}"


def _parse_12h_dec(label: str) -> float | None:
    m = _TIME_12H_RE.match((label or "").strip())
    if not m:
        return None
    h = int(m.group(1))
    mins = int(m.group(2))
    period = m.group(3).upper()
    if period == "AM":
        if h == 12:
            h = 0
    elif h != 12:
        h += 12
    return h + mins / 60.0


def _in_dec_window(start_dec: float | None, end_dec: float | None, now_dec: float) -> bool:
    if start_dec is None or end_dec is None or math.isnan(now_dec):
        return False
    s = start_dec % 24.0
    e = end_dec % 24.0
    if s < e:
        return s <= now_dec < e
    return now_dec >= s or now_dec < e


def refresh_muhurat_live_flags(resp: Any, tz_offset: float) -> Any:
    """Refreshes `is_active` and `calculated_at` on a cached MuhuratResponse immutably."""
    try:
        target_date = datetime.strptime(resp.date, "%Y-%m-%d").date()
        sunrise_h = _parse_12h_dec(resp.sunrise)
        next_sunrise_h = _parse_12h_dec(resp.next_sunrise)
        if sunrise_h is None or next_sunrise_h is None:
            return resp
    except Exception:
        return resp

    local_now = datetime.now(UTC) + timedelta(hours=float(tz_offset))
    clock_h = (
        local_now.replace(tzinfo=None) - datetime.combine(target_date, datetime.min.time())
    ).total_seconds() / 3600.0
    in_day = sunrise_h <= clock_h < 24.0 + next_sunrise_h
    now_day_h = clock_h % 24.0 if in_day else math.nan
    before_dawn_h = clock_h if 0.0 <= clock_h < sunrise_h else math.nan

    def _upd_win(w: Any) -> Any:
        if w is None:
            return None
        ref_h = before_dawn_h if getattr(w, "id", "") == "brahma" else now_day_h
        active = _in_dec_window(_parse_12h_dec(w.start_time), _parse_12h_dec(w.end_time), ref_h)
        return w if w.is_active == active else w.model_copy(update={"is_active": active})

    def _upd_slot(s: Any) -> Any:
        active = _in_dec_window(_parse_12h_dec(s.start_time), _parse_12h_dec(s.end_time), now_day_h)
        return s if s.is_active == active else s.model_copy(update={"is_active": active})

    return resp.model_copy(
        update={
            "core_windows": [_upd_win(w) for w in resp.core_windows],
            "abhijit": _upd_win(resp.abhijit),
            "brahma_muhurat": _upd_win(resp.brahma_muhurat),
            "rahu_kaal": _upd_win(resp.rahu_kaal),
            "yamaganda": _upd_win(resp.yamaganda),
            "gulika_kaal": _upd_win(resp.gulika_kaal),
            "durmuhurat": [_upd_win(w) for w in resp.durmuhurat],
            "amrit_kaal": _upd_win(resp.amrit_kaal),
            "vijaya_muhurat": _upd_win(resp.vijaya_muhurat),
            "godhuli_muhurat": _upd_win(resp.godhuli_muhurat),
            "choghadiyas": [_upd_slot(c) for c in resp.choghadiyas],
            "horas": [_upd_slot(h) for h in resp.horas],
            "calculated_at": datetime.now(UTC).strftime("%d %B %Y, %H:%M UTC"),
        }
    )


def gochar_live_cache_spec(
    *,
    transit_date: str | None,
    transit_time: str | None,
    timezone_name: str,
    ayanamsa: str,
    rashi: int | None,
    ingress_days: int,
    language: str,
    birth_nakshatra: int | None,
) -> tuple[str, int, int]:
    """Returns `(cache_key, l2_ttl_seconds, l1_ttl_seconds)`."""
    try:
        tz = ZoneInfo(timezone_name)
        tz_label = timezone_name
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
        tz_label = "Asia/Kolkata"

    ay = _norm_str(ayanamsa) or "lahiri"
    lang = language if language in ("en", "bn", "hi") else "en"
    is_fixed = bool(transit_date and transit_date.strip() and transit_time and transit_time.strip())
    if is_fixed:
        bucket = f"fixed:{transit_date.strip()}:{transit_time.strip()}"
        l2_ttl, l1_ttl = 43200, 300
    else:
        now_local = datetime.now(tz)
        tdate = (
            transit_date.strip()
            if (transit_date and transit_date.strip())
            else now_local.date().isoformat()
        )
        bucket = f"live:{tdate}:{now_local.hour:02d}:{(now_local.minute // 5) * 5:02d}"
        l2_ttl, l1_ttl = 300, 60

    digest = _sha16(f"{bucket}|{tz_label}|{ay}|{rashi}|{ingress_days}|{lang}|{birth_nakshatra}")
    return f"glv:v1:{digest}", l2_ttl, l1_ttl


# ==============================================================================
# Tier B: Heavy Natal Chart Keys (L1 + Gzipped L2 Redis, Short/Medium TTL)
# ==============================================================================


def kundli_cache_key(payload: Any) -> str:
    chart_sig = preview_gate.kundli_chart_signature(payload)
    today_local = resolve_local_date(
        None,
        tz_offset=float(getattr(payload, "timezone", 5.5) or 5.5),
        tz_name=getattr(payload, "timezone_name", None),
    )
    name_hash = _sha16(_norm_str(getattr(payload, "name", "")))
    gender = _norm_str(getattr(payload, "gender", "male"))
    lang = getattr(payload, "language", "en") or "en"
    return f"kun:v4:{chart_sig}:{today_local}:{name_hash}:{gender}:{lang}"


def gochar_natal_cache_key(payload: Any) -> str:
    chart_sig = preview_gate.kundli_chart_signature(payload)
    t_tz_name = getattr(payload, "transit_timezone_name", None) or getattr(
        payload, "timezone_name", None
    )
    t_date = resolve_local_date(
        getattr(payload, "transit_date", None),
        tz_offset=float(getattr(payload, "timezone", 5.5) or 5.5),
        tz_name=t_tz_name,
    )
    t_time = (getattr(payload, "transit_time", None) or "").strip()
    # If transit_time omitted, bucket to 10-minute intervals for crisp accuracy + reuse
    if not t_time:
        now_utc = datetime.now(UTC)
        t_time = f"b{now_utc.hour:02d}{(now_utc.minute // 10) * 10:02d}"
    ingress = int(getattr(payload, "ingress_days", 180) or 180)
    lang = getattr(payload, "language", "en") or "en"
    name_hash = _sha16(_norm_str(getattr(payload, "name", "")))
    # Marriage and children are read from Venus for a man and Mars for a woman.
    gender = _norm_str(getattr(payload, "gender", "male"))
    digest = _sha16(
        f"{chart_sig}|{t_date}|{t_time}|{t_tz_name or ''}|{ingress}|{name_hash}|{gender}|{lang}"
    )
    return f"goc:v2:{digest}"


def dasha_cache_key(payload: Any) -> str:
    chart_sig = preview_gate.kundli_chart_signature(payload)
    today_local = resolve_local_date(
        None,
        tz_offset=float(getattr(payload, "timezone", 5.5) or 5.5),
        tz_name=getattr(payload, "timezone_name", None),
    )
    name_hash = _sha16(_norm_str(getattr(payload, "name", "")))
    gender = _norm_str(getattr(payload, "gender", "male"))
    lang = getattr(payload, "language", "en") or "en"
    return f"dsh:v3:{chart_sig}:{today_local}:{name_hash}:{gender}:{lang}"


# ==============================================================================
# Tier C: L1-Only Keys (Fast Compute / Per-Minute / Unique Inputs)
# ==============================================================================


def kp_cache_key(payload: Any) -> str:
    chart_sig = preview_gate.kundli_chart_signature(payload)
    utc_minute = datetime.now(UTC).strftime("%Y-%m-%d:%H:%M")
    name_hash = _sha16(_norm_str(getattr(payload, "name", "")))
    gender = _norm_str(getattr(payload, "gender", "male"))
    lang = getattr(payload, "language", "en") or "en"
    # A KP question (1 to 249) and the clock it is asked by change the answer too.
    question = f"{getattr(payload, 'horary_number', None) or 0}:{getattr(payload, 'query_timezone', None)}"
    return f"kp:v3:{chart_sig}:{utc_minute}:{name_hash}:{gender}:{question}:{lang}"


def kundli_matching_cache_key(payload: Any) -> str:
    pair_sig = preview_gate.matching_pair_signature(payload)
    today_utc = datetime.now(UTC).date().isoformat()
    g_name = _sha16(_norm_str(getattr(payload.groom, "name", "")))
    b_name = _sha16(_norm_str(getattr(payload.bride, "name", "")))
    g_place = _sha16(_norm_str(getattr(payload.groom, "place", "")))
    b_place = _sha16(_norm_str(getattr(payload.bride, "place", "")))
    lang = getattr(payload, "language", "en") or "en"
    return f"mat:v1:{pair_sig}:{today_utc}:{g_name}:{b_name}:{g_place}:{b_place}:{lang}"


def numerology_cache_key(payload: Any) -> str:
    sig = preview_gate.numerology_chart_signature(payload)
    today_ist = (datetime.now(UTC) + timedelta(hours=5, minutes=30)).date().isoformat()
    lang = getattr(payload, "language", "bn") or "bn"
    return f"num:v1:{sig}:{today_ist}:{lang}"


def rashi_nakshatra_cache_key(kind: str, payload: Any) -> str:
    """Everything the answer depends on or repeats back: a changed node, gender or place is a new answer."""
    raw = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return f"{kind}:v3:{_sha16(raw)}"


def vastu_audit_cache_key(payload: Any) -> str:
    raw = json.dumps(
        payload.model_dump(mode="json") if hasattr(payload, "model_dump") else dict(payload),
        sort_keys=True,
        separators=(",", ":"),
    )
    return f"vas:v1:{_sha16(raw)}"
