"""Jaimini Chara Dasha, special lagnas and Yogini Dasha, from the exact birth moment.

Rules used (documented so the numbers can be checked by hand):

Chara Dasha (K.N. Rao's method)
  * Dashas start from the Lagna sign. They run zodiacally when the 9th sign from
    the Lagna is odd-footed (savya: Aries, Taurus, Gemini, Libra, Scorpio,
    Sagittarius), otherwise in reverse.
  * Years of a sign: count from the sign to its lord (forward for a savya sign,
    backward for an apasavya one) and subtract one; a lord in its own sign gives
    12. Lord exalted +1, debilitated -1 (seven grahas only).
  * Scorpio (Mars/Ketu) and Aquarius (Saturn/Rahu): if one lord sits in the sign
    the other is used; otherwise the lord with more grahas with it, then an
    exalted lord, then the higher degree in its sign.
  * The second cycle gives each sign 12 minus its first-cycle years.
  * Antardashas: 12 equal parts, starting from the next sign (forward for a savya
    dasha sign, backward otherwise) and ending with the dasha sign itself.

Arudha Lagna / Upapada (BPHS)
  * Count from the house to its lord, then the same count again from the lord.
    If that lands on the house itself or the 7th from it, take the 10th from there.
  * Upapada is the arudha of the 12th house.

Hora / Ghati / Bhava Lagna (BPHS, as given by P.V.R. Narasimha Rao)
  * From the Sun's sidereal longitude at the sunrise that began the birth day,
    advance 1 sign per hour (Hora), per ghati of 24 minutes (Ghati) and per two
    hours (Bhava).
Sree Lagna: Lagna + 360 degrees x the fraction of its nakshatra the Moon has covered.
Karakamsha: navamsha sign of the Atmakaraka (highest degree within its sign).

Yogini Dasha: start yogini = (Moon nakshatra number + 3) mod 8 (Ashwini = 1);
  balance from the uncovered part of the nakshatra; antardashas proportional,
  starting with the mahadasha yogini.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from app.services.astrology.gochar import SIGNS_BN, SIGNS_EN, SIGNS_HI, _set_ayanamsa

_PLANET_LOCAL: dict[str, dict[str, str]] = {
    "en": {
        "Sun": "Sun", "Moon": "Moon", "Mars": "Mars", "Mercury": "Mercury",
        "Jupiter": "Jupiter", "Venus": "Venus", "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu",
    },
    "bn": {
        "Sun": "সূর্য", "Moon": "চন্দ্র", "Mars": "মঙ্গল", "Mercury": "বুধ",
        "Jupiter": "বৃহস্পতি", "Venus": "শুক্র", "Saturn": "শনি", "Rahu": "রাহু", "Ketu": "কেতু",
    },
    "hi": {
        "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल", "Mercury": "बुध",
        "Jupiter": "बृहस्पति", "Venus": "शुक्र", "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु",
    },
}

try:
    from app.services.astrology.ephemeris import swe
except ImportError:  # pragma: no cover
    swe = None  # type: ignore[assignment]

SIGN_LORDS = {
    1: ["Mars"], 2: ["Venus"], 3: ["Mercury"], 4: ["Moon"], 5: ["Sun"], 6: ["Mercury"],
    7: ["Venus"], 8: ["Mars", "Ketu"], 9: ["Jupiter"], 10: ["Saturn"], 11: ["Saturn", "Rahu"],
    12: ["Jupiter"],
}
EXALTATION = {"Sun": 1, "Moon": 2, "Mars": 10, "Mercury": 6, "Jupiter": 4, "Venus": 12, "Saturn": 7}
SAVYA = {1, 2, 3, 7, 8, 9}  # odd-footed signs


def _sign(lon: float) -> int:
    return int(lon % 360.0 // 30.0) + 1


def _step(sign: int, n: int) -> int:
    """Sign reached after moving n signs (n may be negative)."""
    return (sign - 1 + n) % 12 + 1


def _dms(lon: float) -> str:
    d = lon % 30.0
    deg = int(d)
    mins = int(round((d - deg) * 60))
    if mins == 60:
        deg, mins = deg + 1, 0
    return f"{deg:02d}° {mins:02d}'"


def sign_names(sign: int) -> dict[str, str]:
    return {"en": SIGNS_EN[sign - 1], "bn": SIGNS_BN[sign - 1], "hi": SIGNS_HI[sign - 1]}


def _lord_of(sign: int, lons: dict[str, float]) -> str:
    """Single lord, or the stronger of the two for Scorpio and Aquarius."""
    lords = SIGN_LORDS[sign]
    if len(lords) == 1:
        return lords[0]
    a, b = lords
    a_in, b_in = _sign(lons[a]) == sign, _sign(lons[b]) == sign
    if a_in and not b_in:
        return b
    if b_in and not a_in:
        return a

    def company(p: str) -> int:
        s = _sign(lons[p])
        return sum(1 for q, lon in lons.items() if q != p and _sign(lon) == s)

    def exalted(p: str) -> int:
        return 1 if EXALTATION.get(p) == _sign(lons[p]) else 0

    return max((a, b), key=lambda p: (company(p), exalted(p), lons[p] % 30.0))


# --------------------------------------------------------------- Chara Dasha


def chara_years(sign: int, lons: dict[str, float]) -> int:
    lords = SIGN_LORDS[sign]
    if len(lords) == 2 and all(_sign(lons[p]) == sign for p in lords):
        return 12
    lord = _lord_of(sign, lons)
    lord_sign = _sign(lons[lord])
    dist = (lord_sign - sign) % 12 if sign in SAVYA else (sign - lord_sign) % 12
    years = 12 if dist == 0 else dist
    if lord in EXALTATION:
        if lord_sign == EXALTATION[lord]:
            years += 1
        elif lord_sign == _step(EXALTATION[lord], 6):
            years -= 1
    return max(1, min(12, years))


def _add_years(dt: datetime, years: float) -> datetime:
    whole = int(years)
    try:
        out = dt.replace(year=dt.year + whole)
    except ValueError:
        out = dt.replace(year=dt.year + whole, day=28)
    return out + timedelta(days=(years - whole) * 365.25)


def chara_dasha(
    *, asc_sign: int, lons: dict[str, float], birth: datetime, now: datetime, max_age: int = 110,
) -> dict[str, Any]:
    """Mahadashas (two cycles, up to `max_age`) with 12 antardashas each."""
    forward = _step(asc_sign, 8) in SAVYA
    order = [_step(asc_sign, i if forward else -i) for i in range(12)]
    first = {s: chara_years(s, lons) for s in order}
    periods: list[dict[str, Any]] = []
    start = birth
    limit = _add_years(birth, max_age)
    for cycle in (1, 2):
        for s in order:
            yrs = first[s] if cycle == 1 else 12 - first[s]
            if yrs <= 0:
                continue
            end = _add_years(start, yrs)
            ad_fwd = s in SAVYA
            ad_len = (end - start) / 12
            antars = []
            for k in range(12):
                a_s, a_e = start + ad_len * k, start + ad_len * (k + 1)
                antars.append({
                    "sign": _step(s, (k + 1) if ad_fwd else -(k + 1)),
                    "start": a_s, "end": a_e, "is_current": a_s <= now < a_e,
                })
            periods.append({
                "sign": s, "lord": _lord_of(s, lons), "years": yrs, "cycle": cycle,
                "start": start, "end": end, "is_current": start <= now < end,
                "antardashas": antars,
            })
            start = end
            if start >= limit:
                break
        if start >= limit:
            break
    return {"direction": "zodiacal" if forward else "anti-zodiacal", "periods": periods}


# ------------------------------------------------------------ Special lagnas


def arudha(house_sign: int, lons: dict[str, float]) -> int:
    lord_sign = _sign(lons[_lord_of(house_sign, lons)])
    dist = (lord_sign - house_sign) % 12
    pada = _step(lord_sign, dist)
    if pada in (house_sign, _step(house_sign, 6)):
        pada = _step(pada, 9)
    return pada


def _sunrise_before(jd_ut: float, lat: float, lon: float) -> float:
    """JD of the last sunrise at or before the birth instant."""
    _, tret = swe.rise_trans(jd_ut - 1.0, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0))
    rise = tret[0]
    while True:
        _, nxt = swe.rise_trans(rise + 0.01, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0))
        if nxt[0] > jd_ut:
            return rise
        rise = nxt[0]


def special_lagnas(
    *, jd_ut: float, lat: float, lon: float, asc_lon: float, lons: dict[str, float],
    ayanamsa: str = "lahiri",
) -> dict[str, dict[str, Any]]:
    """AL, UL, HL, GL, BL, SL and Karakamsha. Each: sign, names, degree text or None."""
    asc_sign = _sign(asc_lon)
    out: dict[str, dict[str, Any]] = {}

    def put(key: str, sign: int, longitude: float | None) -> None:
        out[key] = {"sign": sign, **{f"sign_{k}": v for k, v in sign_names(sign).items()},
                    "degree": _dms(longitude) if longitude is not None else None}

    put("AL", arudha(asc_sign, lons), None)
    put("UL", arudha(_step(asc_sign, 11), lons), None)

    sl = (asc_lon + ((lons["Moon"] % (360 / 27)) / (360 / 27)) * 360.0) % 360.0
    put("SL", _sign(sl), sl)

    seven = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    ak = max(seven, key=lambda p: lons[p] % 30.0)
    put("KL", int(lons[ak] % 360.0 // (30.0 / 9)) % 12 + 1, None)
    out["KL"]["atmakaraka"] = ak

    if swe is not None:
        try:
            _set_ayanamsa(ayanamsa)
            rise = _sunrise_before(jd_ut, lat, lon)
            sun_rise_lon = swe.calc_ut(rise, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0
            hours = (jd_ut - rise) * 24.0
            for key, per_hour in (("HL", 30.0), ("GL", 75.0), ("BL", 15.0)):
                val = (sun_rise_lon + hours * per_hour) % 360.0
                put(key, _sign(val), val)
        except Exception:  # polar day/night: no sunrise
            pass
    return out


# -------------------------------------------------------------- Yogini Dasha

YOGINIS = [
    ("Mangala", "Moon", 1), ("Pingala", "Sun", 2), ("Dhanya", "Jupiter", 3),
    ("Bhramari", "Mars", 4), ("Bhadrika", "Mercury", 5), ("Ulka", "Saturn", 6),
    ("Siddha", "Venus", 7), ("Sankata", "Rahu", 8),
]
YOGINI_BN = {"Mangala": "মঙ্গলা", "Pingala": "পিঙ্গলা", "Dhanya": "ধান্যা", "Bhramari": "ভ্রামরী",
             "Bhadrika": "ভদ্রিকা", "Ulka": "উল্কা", "Siddha": "সিদ্ধা", "Sankata": "সংকটা"}
YOGINI_HI = {"Mangala": "मंगला", "Pingala": "पिंगला", "Dhanya": "धान्या", "Bhramari": "भ्रामरी",
             "Bhadrika": "भद्रिका", "Ulka": "उल्का", "Siddha": "सिद्धा", "Sankata": "संकटा"}


def yogini_dasha(
    *, moon_lon: float, birth: datetime, now: datetime, max_age: int = 110,
) -> list[dict[str, Any]]:
    span = 360.0 / 27.0
    nak = int(moon_lon % 360.0 // span) + 1
    idx = (nak + 3) % 8 - 1  # 0-based into YOGINIS; (nak+3)%8 == 0 -> Sankata
    covered = (moon_lon % span) / span
    out: list[dict[str, Any]] = []
    md_start = _add_years(birth, -YOGINIS[idx][2] * covered)  # real start, before birth
    limit = _add_years(birth, max_age)
    i = idx
    while md_start < limit:
        name, lord, yrs = YOGINIS[i % 8]
        md_end = _add_years(md_start, yrs)
        antars = []
        a_s = md_start
        for k in range(8):
            a_name, a_lord, a_yrs = YOGINIS[(i + k) % 8]
            a_e = md_end if k == 7 else a_s + timedelta(days=yrs * a_yrs / 36.0 * 365.25)
            if a_e > birth:
                antars.append({
                    "name": a_name, "lord": a_lord, "start": max(a_s, birth), "end": a_e,
                    "is_current": a_s <= now < a_e,
                })
            a_s = a_e
        out.append({"name": name, "name_bn": YOGINI_BN[name], "name_hi": YOGINI_HI[name],
                    "lord": lord, "years": yrs, "start": max(md_start, birth), "end": md_end,
                    "is_balance": md_start < birth, "is_current": md_start <= now < md_end,
                    "antardashas": antars})
        md_start = md_end
        i += 1
    return out


# ------------------------------------------------------------------ Bundle


def birth_moment(payload: Any) -> tuple[datetime, float, float, float]:
    """(local birth datetime, JD UT, latitude, longitude), resolved as calculate_kundli does."""
    from app.services.astrology.timezone_resolver import resolve as resolve_timezone

    lat = payload.latitude if payload.latitude is not None else 22.5726
    lon = payload.longitude if payload.longitude is not None else 88.3639
    hour = payload.hour if payload.hour is not None else 12
    minute = payload.minute or 0
    second = getattr(payload, "second", None) or 0
    period = payload.period or "PM"
    if period == "PM" and hour < 12:
        hour += 12
    elif period == "AM" and hour == 12:
        hour = 0
    resolved = resolve_timezone(
        year=payload.year, month=payload.month, day=payload.day, hour=hour, minute=minute,
        second=second, latitude=lat, longitude=lon,
        zone_name=getattr(payload, "timezone_name", None), fallback_offset_hours=payload.timezone,
    )
    local = datetime(payload.year, payload.month, payload.day, hour, minute, second)
    moment = local.replace(tzinfo=UTC) - timedelta(hours=resolved.offset_hours)
    jd = 0.0
    if swe is not None:
        jd = swe.julday(moment.year, moment.month, moment.day,
                        moment.hour + moment.minute / 60.0 + moment.second / 3600.0)
    return local, jd, lat, lon


_KARAKA_TITLES: tuple[tuple[str, tuple[str, str, str], tuple[str, str, str]], ...] = (
    ("AK", ("Atmakaraka", "আত্মকারক", "आत्मकारक"), ("Soul, Self & Spiritual Journey", "আত্মা, স্বরূপ ও আধ্যাত্মিক পথ", "आत्मा, स्वत्व व आध्यात्मिक यात्रा")),
    ("AmK", ("Amatyakaraka", "অমাত্যকারক", "अमात्यकारक"), ("Career, Intellect & Livelihood", "কর্মজীবন, বুদ্ধি ও জীবিকা", "करियर, बुद्धि व आजीविका")),
    ("BK", ("Bhratrukaraka", "ভ্রাতৃকারক", "भ्रातृकारक"), ("Siblings, Teachers, Guru & Guidance", "ভাই-বোন, গুরু ও পথপ্রদর্শন", "भाई-बहन, गुरु व मार्गदर्शन")),
    ("MK", ("Matrukaraka", "মাতৃকারক", "मातृकारक"), ("Mother, Fixed Assets & Emotional Grounding", "মাতা, স্থাবর সম্পত্তি ও মানসিক স্থিরতা", "माता, संपत्ति व मानसिक शांति")),
    ("PK", ("Putrakaraka", "পুত্রকারক", "पुत्रकारक"), ("Children, Creative Potential & Purva Punya", "সন্তান, সৃজনশীলতা ও পূর্বপুণ্য", "संतान, रचनात्मकता व पूर्व पुण्य")),
    ("GK", ("Gnatikaraka", "জ্ঞাতিকরক", "ज्ञातिकारक"), ("Obstacles, Health Resilience & Competitors", "প্রতিযোগিতা, স্বাস্থ্য ও বাধা জয়", "प्रतिस्पर्धा, स्वास्थ्य व अवरोध")),
    ("DK", ("Darakaraka", "দারকারক", "दारकारक"), ("Spouse, Marriage Dynamics & Core Alliances", "জীবনসঙ্গী, বিবাহ ও অংশীদারিত্ব", "जीवनसाथी, विवाह व साझेदारी")),
)


def compute_jaimini_chara_karakas(
    planet_positions: dict[str, float],
    lang: str = "en",
) -> dict[str, dict[str, Any]]:
    """Calculate Jaimini 7 Chara Karakas sorted by degree traversed within sign."""
    p_degs: list[tuple[str, float, float]] = []
    for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        lon = float(planet_positions.get(p, 0.0))
        p_degs.append((p, lon % 30.0, lon))
    p_degs.sort(key=lambda x: x[1], reverse=True)
    l_code = lang if lang in ("en", "bn", "hi") else "en"
    signs_tbl = SIGNS_BN if l_code == "bn" else SIGNS_HI if l_code == "hi" else SIGNS_EN
    planets_tbl = _PLANET_LOCAL[l_code]

    karakas: dict[str, dict[str, Any]] = {}
    for idx, (abbr, names_tri, role_tri) in enumerate(_KARAKA_TITLES):
        p, deg_in_sign, lon = p_degs[idx]
        deg_int = int(deg_in_sign)
        min_int = int((deg_in_sign - deg_int) * 60)
        sec_int = int((((deg_in_sign - deg_int) * 60) - min_int) * 60)
        name_loc = names_tri[1] if l_code == "bn" else names_tri[2] if l_code == "hi" else names_tri[0]
        role_loc = role_tri[1] if l_code == "bn" else role_tri[2] if l_code == "hi" else role_tri[0]
        s_idx = int(lon / 30.0) % 12
        karakas[abbr] = {
            "planet": p,
            "planet_local": planets_tbl.get(p, p),
            "karaka_name": name_loc,
            "role": role_loc,
            "degree_str": f"{deg_int}°{min_int:02d}'{sec_int:02d}\"",
            "sign": SIGNS_EN[s_idx],
            "sign_local": signs_tbl[s_idx],
        }
    return karakas


def jaimini_report(
    payload: Any, planet_positions: dict[str, float], asc_lon: float,
) -> dict[str, Any]:
    """Everything the Kundli PDF needs: chara dasha, special lagnas and yogini dasha."""
    local, jd, lat, lon = birth_moment(payload)
    now = datetime.now()
    lons = {p: float(planet_positions[p]) for p in
            ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")}
    return {
        "chara_dasha": chara_dasha(asc_sign=_sign(asc_lon), lons=lons, birth=local, now=now),
        "special_lagnas": special_lagnas(
            jd_ut=jd, lat=lat, lon=lon, asc_lon=asc_lon, lons=lons,
            ayanamsa=getattr(payload, "ayanamsa", "lahiri") or "lahiri",
        ),
        "yogini_dasha": yogini_dasha(moon_lon=lons["Moon"], birth=local, now=now),
    }
