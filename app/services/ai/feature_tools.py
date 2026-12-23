"""The app's own feature engines, offered to the AI astrologer as tools.

Every tool here calls the same engine function that the matching page and API
endpoint call, with the same defaults, so the chat can never give one answer
while the page shows another. Three rules keep that true:

* Birth time is always sent as a 24-hour clock (``period="24H"``). The request
  schemas default to ``"PM"``, which silently turned a 10:30 birth into 22:30.
* Vimshottari dates come from the birth-chart engine — the one the Kundli page
  and ``calculate_kundli_tool`` use — never from a second engine whose
  boundaries can fall a day apart.
* KP tools use the KP (Krishnamurti) ayanamsa, as the KP page does, and say so
  in their output, so the model can name the system it is quoting.

Outputs are compact on purpose: each one is re-sent on every tool round
against the free-tier token budget, so only what a reading needs is kept.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from typing import Any

from loguru import logger

#: Shared birth fields. All optional: when omitted, the user's saved birth
#: details are used, which is what almost every chat question wants.
_BIRTH_PROPS: dict[str, Any] = {
    "day": {"type": "integer"},
    "month": {"type": "integer"},
    "year": {"type": "integer"},
    "hour": {"type": "integer", "description": "0-23"},
    "minute": {"type": "integer"},
    "place": {"type": "string"},
}

_ZONES_16 = (
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
)  # fmt: skip


def _fn(name: str, description: str, properties: dict[str, Any], required: list[str] | None = None) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required or []},
        },
    }


FEATURE_TOOLS: list[dict[str, Any]] = [
    _fn(
        "dasha_periods_tool",
        "Vimshottari dasha timeline from the birth chart: every mahadasha with dates, antardashas of the running one, pratyantars of the running antardasha, next mahadasha, Yogini dasha. Birth fields optional (saved details used).",
        dict(_BIRTH_PROPS),
    ),
    _fn(
        "kp_astrology_tool",
        "KP (Krishnamurti) reading: cusp sub-lords, ruling planets, and promise verdicts for marriage, job, child, property, foreign travel, health etc. Birth fields optional.",
        {**_BIRTH_PROPS, "topic": {"type": "string", "description": "e.g. marriage, career, child"}},
    ),
    _fn(
        "gochar_transit_tool",
        "Transits against the natal chart: each planet's sign and house from Moon and Lagna, Sade Sati/Dhaiya status and dates, coming sign changes and retrogrades. Birth fields optional.",
        {**_BIRTH_PROPS, "date": {"type": "string", "description": "YYYY-MM-DD, default today"}},
    ),
    _fn(
        "panchang_muhurat_tool",
        "Panchang and muhurat for a date and place: tithi, nakshatra, yoga, karana, sunrise, Rahu Kaal, Yamaganda, Gulika, Abhijit, Brahma muhurat, choghadiya, and whether the day suits marriage, griha pravesh, travel etc.",
        {
            "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
            "place": {"type": "string", "description": "city; default the user's place"},
        },
    ),
    _fn(
        "nakshatra_rashi_tool",
        "Moon sign and birth nakshatra in depth: pada, lords, deity, symbol, gana, yoni, nadi, name syllables, lucky items, today's tara bala. Birth fields optional.",
        dict(_BIRTH_PROPS),
    ),
    _fn(
        "vastu_tool",
        "Vastu from the app's 16-zone engine: zone meaning, whether a room or object suits a zone, main-entrance pada, zone remedies, Ayadi for a plot size.",
        {
            "topic": {"type": "string", "enum": ["placement", "zone", "entrance", "remedies", "ayadi"]},
            "item": {"type": "string", "description": "room/object, e.g. kitchen, toilet, bedroom, locker"},
            "zone": {"type": "string", "description": "one of N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW"},
            "degree": {"type": "number", "description": "entrance compass degree 0-360"},
            "length": {"type": "number"},
            "width": {"type": "number"},
            "unit": {"type": "string", "enum": ["feet", "meter", "hasta"]},
        },
        ["topic"],
    ),
]

FEATURE_TOOL_NAMES = frozenset(t["function"]["name"] for t in FEATURE_TOOLS)

#: Words that make each tool worth its schema (en / romanized / bn / hi).
TRIGGERS: dict[str, tuple[str, ...]] = {
    "dasha_periods_tool": (
        "dasha", "dasa", "mahadasha", "antardasha", "pratyantar", "bhukti", "yogini", "period",
        "দশা", "মহাদশা", "অন্তর্দশা", "প্রত্যন্তর", "যোগিনী",
        "दशा", "महादशा", "अंतर्दशा", "प्रत्यंतर", "योगिनी",
    ),
    "kp_astrology_tool": (
        "kp", "krishnamurti", "cusp", "csl", "sublord", "significator", "ruling",
        "কেপি", "কৃষ্ণমূর্তি", "উপনক্ষত্র", "সাবলর্ড",
        "केपी", "कृष्णमूर्ति", "सबलॉर्ड",
    ),
    "gochar_transit_tool": (
        "gochar", "transit", "transits", "sade", "sati", "sadesati", "dhaiya", "shani", "saturn",
        "retrograde", "vakri", "rashi",
        "গোচর", "সাড়ে", "সাতি", "ঢাইয়া", "শনি", "বক্রী", "রাশি",
        "गोचर", "साढ़े", "साती", "ढैया", "शनि", "वक्री", "राशि",
    ),
    "panchang_muhurat_tool": (
        "panchang", "tithi", "muhurat", "muhurta", "choghadiya", "rahu", "kaal", "rahukaal",
        "abhijit", "brahma", "auspicious", "shubh", "date", "griha", "pravesh", "vivah",
        "পঞ্চাং", "পঞ্জিকা", "তিথি", "মুহূর্ত", "চৌঘড়িয়া", "রাহুকাল", "অভিজিৎ", "শুভ", "গৃহপ্রবেশ", "বিবাহ",
        "पंचांग", "तिथि", "मुहूर्त", "चौघड़िया", "राहुकाल", "अभिजीत", "शुभ", "गृहप्रवेश", "विवाह",
    ),
    "nakshatra_rashi_tool": (
        "nakshatra", "rashi", "moon", "sign", "pada", "gana", "yoni", "nadi", "namakshar", "tara",
        "নক্ষত্র", "রাশি", "চন্দ্র", "পদ", "গণ", "যোনি", "নাড়ি", "তারা",
        "नक्षत्र", "राशि", "चंद्र", "पद", "गण", "योनि", "नाड़ी", "तारा",
    ),
    "vastu_tool": (
        "vastu", "vaastu", "mahavastu", "ayadi", "direction", "disha", "compass", "zone",
        "kitchen", "toilet", "bedroom", "entrance", "door", "plot", "home", "flat",
        "বাস্তু", "দিক", "কম্পাস", "জোন", "রান্নাঘর", "টয়লেট", "শয়নকক্ষ", "প্রবেশদ্বার", "দরজা", "জমি", "বাড়ি",
        "वास्तु", "दिशा", "ज़ोन", "रसोई", "शौचालय", "शयनकक्ष", "प्रवेशद्वार", "दरवाज़ा", "प्लॉट", "घर",
    ),
}

#: Shown while a tool runs, in the reader's language.
STATUS: dict[str, dict[str, str]] = {
    "dasha_periods_tool": {
        "en": "Working out your dasha periods…",
        "bn": "আপনার দশাকাল গণনা করছি…",
        "hi": "आपकी दशा अवधि देख रहा हूँ…",
    },
    "kp_astrology_tool": {
        "en": "Checking your KP chart…",
        "bn": "কেপি পদ্ধতিতে বিচার করছি…",
        "hi": "केपी पद्धति से देख रहा हूँ…",
    },
    "gochar_transit_tool": {
        "en": "Checking the transits against your chart…",
        "bn": "আপনার ছকের ওপর গোচর দেখছি…",
        "hi": "आपकी कुंडली पर गोचर देख रहा हूँ…",
    },
    "panchang_muhurat_tool": {
        "en": "Reading the panchang and muhurat…",
        "bn": "পঞ্জিকা ও মুহূর্ত দেখছি…",
        "hi": "पंचांग और मुहूर्त देख रहा हूँ…",
    },
    "nakshatra_rashi_tool": {
        "en": "Looking at your nakshatra…",
        "bn": "আপনার নক্ষত্র বিচার করছি…",
        "hi": "आपका नक्षत्र देख रहा हूँ…",
    },
    "vastu_tool": {
        "en": "Checking the vastu rules…",
        "bn": "বাস্তুর নিয়ম দেখছি…",
        "hi": "वास्तु के नियम देख रहा हूँ…",
    },
}

#: Tools that read the user's own birth chart.
CHART_TOOLS = frozenset(
    {"dasha_periods_tool", "kp_astrology_tool", "gochar_transit_tool", "nakshatra_rashi_tool"}
)


# --------------------------------------------------------------------------- helpers
def _lang(language: str) -> str:
    return language if language in ("en", "bn", "hi") else "en"


def _pick(obj: dict[str, Any], key: str, lang: str) -> Any:
    """``key_bn`` / ``key_hi`` when present for the reader, else ``key`` (or ``key_en``)."""
    if lang in ("bn", "hi") and obj.get(f"{key}_{lang}"):
        return obj[f"{key}_{lang}"]
    return obj.get(key) if obj.get(key) not in (None, "") else obj.get(f"{key}_en")


def _planet(name: str | None, lang: str) -> str | None:
    from app.services.ai.groq_service import _named

    return _named(name, lang)


def _birth(arguments: dict[str, Any], stored: dict[str, Any] | None) -> dict[str, Any] | None:
    """Birth fields from the tool call, else the user's saved details.

    Returns keyword arguments for the astrology request schemas, or ``None``
    when no date of birth is known at all.
    """
    from app.services.ai.groq_service import _resolve_birth_location_and_tz

    stored = stored or {}
    given = any(arguments.get(k) not in (None, "") for k in ("day", "month", "year"))
    src = arguments if given else stored
    try:
        day, month, year = int(src["day"]), int(src["month"]), int(src["year"])
    except (KeyError, TypeError, ValueError):
        return None
    hour = int(src.get("hour") if src.get("hour") is not None else 12)
    minute = int(src.get("minute") or 0)
    place = src.get("place") or stored.get("place")
    lat = src.get("lat") if given else stored.get("lat")
    lon = src.get("lon") if given else stored.get("lon")
    place_str, lat_val, lon_val, tz_val = _resolve_birth_location_and_tz(
        place, lat, lon, src.get("timezone"), day=day, month=month, year=year, hour=hour, minute=minute
    )
    return {
        "name": src.get("name") or stored.get("name") or "User",
        "gender": (src.get("gender") or stored.get("gender") or "male").lower()
        if (src.get("gender") or stored.get("gender") or "male").lower() in ("male", "female", "other")
        else "male",
        "day": day,
        "month": month,
        "year": year,
        "hour": hour,
        "minute": minute,
        "period": "24H",
        "place": place_str,
        "latitude": lat_val,
        "longitude": lon_val,
        "timezone": tz_val,
    }


_NEED_BIRTH = {
    "error": "birth_details_missing",
    "need": "date, time and place of birth",
}


def _parse_dmy(s: str) -> datetime | None:
    try:
        return datetime.strptime(s, "%d-%m-%Y")
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- dasha
_DASHA_ORDER = ("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury")
_DASHA_YEARS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17,
}  # fmt: skip


def _pratyantars(md: str, ad: str, start: datetime, end: datetime, today: datetime) -> list[dict]:
    """Pratyantars of one antardasha, in proportion to its real length.

    Computed from the chart engine's own antardasha span, so they nest exactly
    inside the dates the Kundli page shows.
    """
    total = (end - start).total_seconds()
    out = []
    cur = start
    idx = _DASHA_ORDER.index(ad)
    for j in range(9):
        lord = _DASHA_ORDER[(idx + j) % 9]
        nxt = end if j == 8 else cur + timedelta(seconds=total * _DASHA_YEARS[lord] / 120.0)
        out.append({"lord": lord, "start": cur.strftime("%d-%m-%Y"), "end": nxt.strftime("%d-%m-%Y"), "current": cur <= today < nxt})
        cur = nxt
    return out


def _dasha(birth: dict[str, Any], lang: str) -> dict[str, Any]:
    from app.schemas.astrology import KPCalculateRequest, KundliCalculateRequest
    from app.services.astrology.kundli_service import calculate_kundli

    resp = calculate_kundli(KundliCalculateRequest(**birth, language=lang))
    today = datetime.now()
    mds, running_md = [], None
    for card in resp.dashas_grid:
        mds.append({"lord": _planet(card.lord, lang), "start": card.start_date, "end": card.end_date, "current": card.is_current})
        if card.is_current:
            running_md = card
    out: dict[str, Any] = {"system": "Vimshottari (Lahiri), same dates as the birth chart", "mahadashas": mds}
    if running_md is None:
        return out
    ads = [a for a in running_md.antardashas if a.start_date != "-"]
    out["antardashas_of_running_mahadasha"] = [
        {"lord": _planet(a.lord, lang), "start": a.start_date, "end": a.end_date, "current": a.is_current} for a in ads
    ]
    cur_ad = next((a for a in ads if a.is_current), None)
    running = {"mahadasha": _planet(running_md.lord, lang), "md_start": running_md.start_date, "md_end": running_md.end_date}
    if cur_ad:
        running.update(antardasha=_planet(cur_ad.lord, lang), ad_start=cur_ad.start_date, ad_end=cur_ad.end_date)
        s, e = _parse_dmy(cur_ad.start_date), _parse_dmy(cur_ad.end_date)
        if s and e:
            pds = _pratyantars(running_md.lord, cur_ad.lord, s, e, today)
            for p in pds:
                p["lord"] = _planet(p["lord"], lang)
            out["pratyantars_of_running_antardasha"] = pds
            cur_pd = next((p for p in pds if p["current"]), None)
            if cur_pd:
                running.update(pratyantar=cur_pd["lord"], pd_start=cur_pd["start"], pd_end=cur_pd["end"])
    out["running"] = running
    i = resp.dashas_grid.index(running_md)
    if i + 1 < len(resp.dashas_grid):
        nxt = resp.dashas_grid[i + 1]
        md_end = _parse_dmy(running_md.end_date)
        out["next_mahadasha"] = {
            "lord": _planet(nxt.lord, lang),
            "starts": nxt.start_date,
            "days_left": (md_end - today).days if md_end else None,
        }
    # Yogini is a separate cycle, so a second engine cannot contradict the dates above.
    try:
        from app.services.astrology.dasha_calculator import calculate_advanced_dasha

        adv = calculate_advanced_dasha(KPCalculateRequest(**birth, ayanamsa="lahiri", language=lang))
        y = adv.yogini_dasha
        if y:
            out["yogini"] = {"current": y.current_yogini, "sub": y.current_sub_yogini, "verdict": y.verdict}
        sc = adv.dasha_sandhi_chidra
        if sc and (sc.is_in_dasha_sandhi or sc.is_in_chidra_dasha):
            out["sandhi_chidra"] = {
                "in_sandhi": sc.is_in_dasha_sandhi,
                "in_chidra": sc.is_in_chidra_dasha,
                "note": sc.sandhi_message or sc.chidra_message,
                "remedies": list(sc.remedial_measures or [])[:3],
            }
    except Exception as exc:  # noqa: BLE001 - optional enrichment
        logger.debug("Yogini/sandhi enrichment failed: {}", exc)
    return out


# --------------------------------------------------------------------------- KP
def _kp(birth: dict[str, Any], topic: str | None, lang: str) -> dict[str, Any]:
    from app.schemas.astrology import KPCalculateRequest
    from app.services.astrology.kp_calculator import calculate_kp

    r = calculate_kp(KPCalculateRequest(**birth, language=lang), include_kp_extensions=False)
    rp = r.ruling_planets_dob
    out: dict[str, Any] = {
        "system": "KP, Krishnamurti ayanamsa, Placidus cusps (timing here follows KP dasha, not the Lahiri chart)",
        "cusps": [
            {"cusp": c.cusp, "sign": c.sign, "sign_lord": c.sign_lord, "star_lord": c.star_lord, "sub_lord": c.sub_lord}
            for c in r.cusps
        ],
        "planets": [
            {"name": p.name, "sign": p.sign, "house": p.bhav_house, "star_lord": p.star_lord, "sub_lord": p.sub_lord, "retro": p.is_retrograde}
            for p in r.planets
            if p.name not in ("Asc", "Uranus", "Neptune", "Pluto")
        ],
        "ruling_planets": {"fruitful": list(rp.fruitful_planets or []), "day_lord": rp.day_lord},
    }
    events = r.unified_event_timing or []
    if topic:
        t = topic.lower()
        hit = [e for e in events if t in e.question_key.lower() or t in e.question_title.lower()]
        events = hit or events
    out["events"] = [
        {
            "question": e.question_title,
            "answer": e.answer_badge,
            "promise": e.promise_status,
            "cusp": e.primary_cusp,
            "csl": e.cuspal_sub_lord,
            "signified_houses": e.signified_houses,
            "favorable_houses": e.favorable_houses,
            "score": e.promise_score,
            "timing": e.timing_verdict,
        }
        for e in events[:6]
    ]
    return out


# --------------------------------------------------------------------------- gochar
def _gochar(birth: dict[str, Any], on: str | None, lang: str) -> dict[str, Any]:
    from app.schemas.astrology import GocharCalculateRequest
    from app.services.astrology.gochar import calculate_gochar_report

    g = calculate_gochar_report(GocharCalculateRequest(**birth, transit_date=on or None, language=lang)).model_dump()
    sat = g.get("saturn_status") or {}
    out: dict[str, Any] = {
        "date": g.get("local_at"),
        "natal_lagna": _pick(g, "natal_asc_name", lang),
        "natal_moon_sign": _pick(g, "natal_moon_name", lang),
        "planets": [
            {
                "name": _pick(p, "name", lang),
                "sign": _pick(p, "sign", lang),
                "house_from_moon": p.get("house_from_moon"),
                "house_from_lagna": p.get("house_from_lagna"),
                "retro": p.get("is_retrograde"),
                "nakshatra": _pick(p, "nakshatra", lang),
                "effect": _pick(p, "effect", lang),
            }
            for p in g.get("planets", [])
        ],
        "saturn_now": _pick(sat, "label", lang),
        "summary": _pick(g, "summary", lang),
        "score": g.get("overall_score"),
    }
    periods = g.get("saturn_periods") or {}
    for key in ("sade_sati", "kantaka_dhaiya", "ashtama_dhaiya"):
        items = periods.get(key) or []
        if items:
            out[key] = [
                {
                    "start": p.get("start_local", "")[:10],
                    "end": p.get("end_local", "")[:10],
                    "phases": [
                        {"phase": ph.get("phase_label"), "sign": ph.get("sign_local") or ph.get("sign"), "start": ph.get("start_local"), "end": ph.get("end_local")}
                        for ph in p.get("phases", [])
                    ],
                }
                for p in items[:2]
            ]
    out["coming_sign_changes"] = [
        {
            "planet": _pick(i, "planet", lang),
            "date": i.get("local_date"),
            "to": _pick(i, "to_sign", lang) or i.get("to_sign_name"),
            "house_from_moon": i.get("house_from_moon"),
        }
        for i in (g.get("ingresses") or [])[:8]
    ]
    out["retrograde_stations"] = [
        {"planet": _pick(s, "planet", lang), "date": s.get("local_date"), "motion": s.get("motion"), "sign": _pick(s, "sign", lang)}
        for s in (g.get("retrograde_stations") or [])[:4]
    ]
    return out


# --------------------------------------------------------------------------- panchang / muhurat
def _place_coords(place: str | None, stored: dict[str, Any] | None, on: date) -> tuple[str, float, float, float]:
    from app.services.ai.groq_service import _resolve_birth_location_and_tz

    stored = stored or {}
    if place:
        name, lat, lon = place, None, None
    else:
        name, lat, lon = stored.get("place"), stored.get("lat"), stored.get("lon")
    return _resolve_birth_location_and_tz(name, lat, lon, None, day=on.day, month=on.month, year=on.year, hour=12, minute=0)


def _window(w: dict[str, Any] | None, lang: str) -> dict[str, Any] | None:
    if not w:
        return None
    name = w.get("name")
    return {
        "name": name.get(lang) or name.get("en") if isinstance(name, dict) else name,
        "time": w.get("formatted") or f"{w.get('start_time')} – {w.get('end_time')}",
        "quality": w.get("quality"),
        "now": w.get("is_active") or None,
    }


def _panchang(arguments: dict[str, Any], stored: dict[str, Any] | None, lang: str) -> dict[str, Any]:
    from app.schemas.astrology import MuhuratRequest
    from app.services.astrology.muhurat_engine import calculate_muhurat_report

    raw = (arguments.get("date") or "").strip()[:10]
    try:
        on = datetime.strptime(raw, "%Y-%m-%d").date() if raw else date.today()
    except ValueError:
        on = date.today()
    place, lat, lon, tz = _place_coords(arguments.get("place"), stored, on)
    m = calculate_muhurat_report(
        MuhuratRequest(date=on.isoformat(), latitude=lat, longitude=lon, timezone=tz, language=lang)
    ).model_dump()
    wd = m.get("weekday") or {}
    out: dict[str, Any] = {
        "date": m.get("date"),
        "place": place,
        "weekday": wd.get(lang) or wd.get("en"),
        "sunrise": m.get("sunrise"),
        "sunset": m.get("sunset"),
        "panchang": m.get("panchang_summary"),
        "windows": [
            x
            for x in (
                _window(m.get(k), lang)
                for k in ("brahma_muhurat", "abhijit", "amrit_kaal", "vijaya_muhurat", "godhuli_muhurat", "rahu_kaal", "yamaganda", "gulika_kaal")
            )
            if x
        ],
        "durmuhurat": [_window(d, lang)["time"] for d in m.get("durmuhurat") or []],
        "choghadiya": [
            {
                "name": (c.get("name_translations") or {}).get(lang) or c.get("name"),
                "time": f"{c.get('start_time')} – {c.get('end_time')}",
                "quality": c.get("quality") or c.get("nature"),
                **({"now": True} if c.get("is_active") else {}),
            }
            for c in m.get("choghadiyas") or []
        ],
        "events_today": [
            {
                "event": (e.get("name") or {}).get(lang) or (e.get("name") or {}).get("en"),
                "suitable": e.get("today_compatibility"),
                "why": e.get("today_reason").get(lang) if isinstance(e.get("today_reason"), dict) else e.get("today_reason"),
            }
            for e in m.get("milestone_muhurats") or []
        ],
    }
    return out


# --------------------------------------------------------------------------- nakshatra / rashi
def _nakshatra(birth: dict[str, Any], lang: str) -> dict[str, Any]:
    from app.schemas.astrology import NakshatraCalculateRequest
    from app.services.astrology.calculator import calculate_nakshatra

    n = calculate_nakshatra(NakshatraCalculateRequest(**birth, language=lang)).model_dump()
    tr = (n.get("translations") or {}).get(lang) or {}
    traits = n.get("traits") or {}
    dtb = n.get("daily_tara_bala") or {}
    return {
        "system": "Lahiri, same as the birth chart",
        "moon_sign": _pick(n, "rashi_name", lang),
        "moon_sign_lord": _planet(n.get("rashi_lord"), lang),
        "nakshatra": tr.get("nakshatra_name") or _pick(n, "nakshatra_name", lang),
        "pada": n.get("pada"),
        "nakshatra_lord": _planet(n.get("star_lord"), lang),
        "kp_sub_lord": n.get("kp_sub_lord"),
        "lagna": _pick(n, "ascendant_rashi_name", lang),
        "lagna_nakshatra": _pick(n, "ascendant_nakshatra_name", lang),
        "deity": tr.get("deity") or n.get("deity"),
        "symbol": tr.get("symbol") or n.get("symbol"),
        "avakahada": n.get("avakahada"),
        "name_syllable": tr.get("current_namakshar") or n.get("current_namakshar"),
        "lucky": {"colour": tr.get("lucky_color") or traits.get("lucky_color"), "gem": tr.get("lucky_gemstone") or traits.get("lucky_gemstone"), "numbers": traits.get("lucky_numbers")},
        "overview": tr.get("overview") or traits.get("overview"),
        "gandanta": (n.get("gandanta") or {}).get("is_gandanta"),
        "today_tara": {
            "tara": _pick(dtb, "tara_name", lang),
            "auspicious": dtb.get("is_auspicious"),
            "guidance": _pick(dtb, "guidance", lang),
        },
    }


# --------------------------------------------------------------------------- vastu
def _match_category(item: str) -> str | None:
    from app.services.astrology import vastu_compass as vc

    q = item.strip().lower()
    if not q:
        return None
    best: tuple[int, str] | None = None
    for slug, names, *_ in vc._CATALOG:
        hay = [slug.replace("-", " ")] + [n.lower() for n in names]
        for h in hay:
            score = 3 if q == h else 2 if q in h else 1 if any(w and w in h for w in q.split()) else 0
            if score and (best is None or score > best[0]):
                best = (score, slug)
    return best[1] if best else None


def _norm_zone(z: Any) -> str | None:
    s = str(z or "").strip().upper().replace("-", "").replace(" ", "")
    long = {"NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W", "NORTHEAST": "NE", "NORTHWEST": "NW", "SOUTHEAST": "SE", "SOUTHWEST": "SW"}
    s = long.get(s, s)
    return s if s in _ZONES_16 else None


def _vastu(arguments: dict[str, Any], lang: str) -> dict[str, Any]:
    from app.services.astrology import vastu_audit as va
    from app.services.astrology import vastu_compass as vc

    topic = (arguments.get("topic") or "").strip().lower()
    zone = _norm_zone(arguments.get("zone"))
    item = arguments.get("item") or ""

    if topic == "placement" or (item and topic not in ("zone", "entrance", "remedies", "ayadi")):
        slug = _match_category(item)
        if not slug:
            return {"error": "unknown_item", "known_items": [c[0] for c in vc._CATALOG]}
        summary = next(c for c in vc.list_categories(lang) if c["slug"] == slug)
        out = {
            "item": summary["name"],
            "best_zones": summary["best_directions"],
            "good_zones": summary["good_directions"],
            "avoid_zones": summary["avoid_directions"],
            "benefit": summary.get("benefit"),
            "remedy_if_wrong": summary.get("remedy"),
        }
        if zone:
            full = vc.category_analysis(slug, lang) or {}
            z = next((x for x in full.get("zones", []) if x["zone"] == zone), None)
            if z:
                out["asked_zone"] = {"zone": zone, "name": z["zone_name"], "verdict": z["verdict"], "effect": z["text"]}
        return out

    if topic == "entrance":
        if arguments.get("degree") is None:
            return {"error": "need_degree", "need": "compass degree of the main door (0-360)"}
        p = va.resolve_pada(float(arguments["degree"]) % 360, lang).model_dump()
        return {k: p.get(k) for k in ("pada_id", "deity", "entrance_rating", "entrance_effect", "entrance_relationships", "life_effects", "element", "colour", "metal", "entrance_tips")}

    if topic == "remedies":
        items = va.all_remedies(zone=zone, lang=lang)
        return {
            "zone": zone,
            "remedies": [
                {"title": r.title_bn, "action": r.action_bn, "item": r.item_required, "zones": r.zones}
                for r in items[:6]
            ],
        }

    if topic == "ayadi":
        from app.services.astrology import vastu_ayadi as vy

        try:
            length, width = float(arguments["length"]), float(arguments["width"])
        except (KeyError, TypeError, ValueError):
            return {"error": "need_size", "need": "plot length and width"}
        a = vy.calculate(length, width, arguments.get("unit") or "feet", lang).model_dump()
        keys = ("kshetraphala", "aaya_name_bn", "is_auspicious", "aaya_significance_bn", "dhana_score", "rina_score",
                "building_nakshatra_name_bn", "tithi_name_bn", "vara_name_bn", "structure_longevity_years",
                "amsa_meaning", "shadvarga_score", "shadvarga_grade", "shadvarga_verdict_bn", "varga_checks")  # fmt: skip
        return {k.removesuffix("_bn"): a.get(k) for k in keys if k in a}

    # zone (default)
    if not zone:
        return {"error": "need_zone", "zones": list(_ZONES_16)}
    z = next((x.model_dump() for x in va.all_zones(lang) if x.zone_code == zone), None)
    return z or {"error": "unknown_zone"}


# --------------------------------------------------------------------------- dispatcher
async def execute(
    func_name: str,
    arguments: dict[str, Any],
    language: str,
    user_birth_details: dict[str, Any] | None,
) -> tuple[str, list[dict[str, str]]]:
    """Run one feature tool. Returns ``(json, citations)`` like the core tools."""
    lang = _lang(language)
    arguments = arguments or {}
    if func_name in CHART_TOOLS:
        birth = _birth(arguments, user_birth_details)
        if birth is None:
            return json.dumps(_NEED_BIRTH), []
        if func_name == "dasha_periods_tool":
            data = _dasha(birth, lang)
        elif func_name == "kp_astrology_tool":
            data = _kp(birth, arguments.get("topic"), lang)
        elif func_name == "gochar_transit_tool":
            data = _gochar(birth, arguments.get("date"), lang)
        else:
            data = _nakshatra(birth, lang)
    elif func_name == "panchang_muhurat_tool":
        data = _panchang(arguments, user_birth_details, lang)
    elif func_name == "vastu_tool":
        data = _vastu(arguments, lang)
    else:
        return json.dumps({"status": "unknown_tool"}), []
    citation = {"source": func_name.replace("_tool", "").replace("_", " ").title(), "category": func_name.split("_")[0], "snippet": ""}
    return json.dumps(data, ensure_ascii=False, default=str), [citation]
