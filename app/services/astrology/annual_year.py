"""The year-ahead facts behind the annual horoscope (`/horoscope/annual-lal-kitab`).

Everything here is worked out from the person's own charts with the engines the
paid Varshphal report already uses, so the screen and the report agree:

- Year Lord, Muntha and the five office-bearers from the Varsha Pravesh chart.
- Mudda dasha: which planet rules which weeks.
- Months from the running Mudda lord plus that month's transits.
- Good and careful days from Chandra bala and Tara bala together.
- Life areas from their planets, house lord and Saham in the year chart.

No sentence is the same for everyone: each one names the placement it comes from.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.services.astrology import gochar
from app.services.astrology.tajika import SIGN_LORDS

NAKSHATRA_SPAN = 360.0 / 27.0
_ORDINAL_BN = ("", "১ম", "২য়", "৩য়", "৪র্থ", "৫ম", "৬ষ্ঠ", "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ")
_ORDINAL_HI = (
    "", "पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे",
    "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें",
)  # fmt: skip
_ORDINAL_HI_PLAIN = (
    "", "पहला", "दूसरा", "तीसरा", "चौथा", "पाँचवाँ", "छठा",
    "सातवाँ", "आठवाँ", "नौवाँ", "दसवाँ", "ग्यारहवाँ", "बारहवाँ",
)  # fmt: skip

# area: (planets with weights, key house, Saham)
_AREAS: dict[str, tuple[dict[str, float], int, str]] = {
    "career": ({"Sun": 0.4, "Saturn": 0.35, "Mercury": 0.25}, 10, "rajya"),
    "finance": ({"Jupiter": 0.4, "Venus": 0.4, "Mercury": 0.2}, 2, "artha"),
    "health": ({"Sun": 0.4, "Moon": 0.35, "Mars": 0.25}, 1, "roga"),
    "love": ({"Venus": 0.55, "Jupiter": 0.45}, 7, "vivaha"),
    "family": ({"Moon": 0.5, "Jupiter": 0.5}, 4, "putra"),
    "luck": ({"Jupiter": 0.6, "Ketu": 0.4}, 9, "punya"),
}

# Chandra bala: transit Moon counted from the birth Moon sign.
_MOON_GOOD = {1, 3, 6, 7, 10, 11}
_MOON_BAD = {4, 8, 12}
# Tara bala: day star counted from the birth star, in nines.
_TARA_GOOD = {2, 4, 6, 8, 9}
_TARA_BAD = {3, 5, 7}


def _t(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def in_house(house: int, lang: str) -> str:
    """'in house 4' as it reads after a planet's name."""
    return _t(lang, f"in house {house}", f"{_ORDINAL_BN[house]} ভাবে", f"{_ORDINAL_HI[house]} भाव में")


def house_name(house: int, lang: str) -> str:
    return _t(lang, f"House {house}", f"{_ORDINAL_BN[house]} ভাব", f"{_ORDINAL_HI_PLAIN[house]} भाव")


def _plain_label(label: str) -> str:
    """'অর্থ (অর্থ)' as 'অর্থ': the Sanskrit name adds nothing when it is the same word."""
    name, _, inside = label.partition(" (")
    return name if inside.rstrip(")") == name else label


def _tone(score: float) -> str:
    return "good" if score >= 0.25 else ("hard" if score <= -0.25 else "mixed")


def _percent(value: float) -> int:
    """-1..1 as 5..95, with 50 for an evenly mixed result."""
    return round(50 + 45 * max(-1.0, min(1.0, value)))


def _day_quality(moon_lon: float, birth_moon_lon: float) -> tuple[str, int]:
    """('good' | 'care' | 'plain', rank) for a day, from the Moon at local noon."""
    house = (int(moon_lon // 30) - int(birth_moon_lon // 30)) % 12 + 1
    tara = (int(moon_lon // NAKSHATRA_SPAN) - int(birth_moon_lon // NAKSHATRA_SPAN)) % 27 % 9 + 1
    if house in _MOON_GOOD and tara in _TARA_GOOD:
        return "good", (house in (10, 11)) + (tara in (2, 6, 9))
    if house in _MOON_BAD and tara in _TARA_BAD:
        return "care", (house == 8) + (tara == 7)
    return "plain", 0


def build_year(
    *,
    year: int,
    born: datetime,
    timezone_offset: float,
    timezone_name: str | None,
    latitude: float,
    longitude: float,
    lang: str,
) -> dict[str, Any]:
    """Year facts for the solar return of `year` and the calendar year around it."""
    # Imported here: the report module loads the PDF engine, and it imports this package.
    from app.models.report_store import ReportPerson
    from app.services.astrology.timezone_resolver import zone_for_coordinates
    from app.services.report_store import varshphal_pdf as vp
    from app.services.report_store.terms import num, sign, tr

    if year < born.year:
        raise ValueError("The year must be the birth year or later.")

    zone_name = timezone_name or zone_for_coordinates(latitude, longitude) or "Asia/Kolkata"
    try:
        zone = ZoneInfo(zone_name)
    except Exception:
        zone_name, zone = "Asia/Kolkata", ZoneInfo("Asia/Kolkata")

    person = ReportPerson(
        name="-", day=born.day, month=born.month, year=born.year, hour=born.hour, minute=born.minute,
        latitude=latitude, longitude=longitude, timezone=timezone_offset, timezone_name=zone_name,
    )  # fmt: skip
    natal = vp._natal(person)
    varshas = [v for v in (vp._varsha(natal, person, year - 1), vp._varsha(natal, person, year)) if v]
    current = vp._varsha(natal, person, year)
    if current is None:
        raise ValueError("The year chart could not be calculated for this birth.")
    chart = current["chart"]
    T = lambda en, bn, hi: _t(lang, en, bn, hi)  # noqa: E731

    def strength(planet: str, varsha: dict[str, Any] = current) -> float:
        return max(-1.0, min(1.0, vp._lord_score(varsha, planet) / 3.0))

    def tone_word(tone: str) -> str:
        return vp._pick(lang, vp._BAND[tone])

    def placement(planet: str) -> str:
        """'Sun is in house 10 (career and status): favourable.'"""
        house = current["houses"][planet]
        about = vp._pick(lang, vp.HOUSE_THEME[house])
        word = tone_word(_tone(strength(planet))).lower()
        return T(
            f"{planet} is {in_house(house, 'en')} of the year chart ({about}): {word}.",
            f"বর্ষকুণ্ডলীতে {tr(planet, 'bn')} {in_house(house, 'bn')} ({about}): {word}।",
            f"वर्ष कुंडली में {tr(planet, 'hi')} {in_house(house, 'hi')} ({about}): {word}।",
        )

    # ---------------------------------------------------------------- periods
    year_start = datetime(year, 1, 1, tzinfo=zone)
    year_end = datetime(year + 1, 1, 1, tzinfo=zone)
    periods = []
    for v in varshas:
        for p in v["periods"]:
            lord = p["lord"]
            house = v["houses"].get(lord, 0)
            tone = _tone(strength(lord, v))
            periods.append(
                {
                    "planet_id": lord.lower(),
                    "planet": tr(lord, lang),
                    "start": p["start"].astimezone(zone).date().isoformat(),
                    # The day before the next one starts, so no date belongs to two periods.
                    "end": (p["end"].astimezone(zone).date() - timedelta(days=1)).isoformat(),
                    "starts_at": p["start"].isoformat(),
                    "ends_at": p["end"].isoformat(),
                    "house": house,
                    "house_theme": vp._pick(lang, vp.HOUSE_THEME[house]) if house else "",
                    "tone": tone,
                    "tone_label": tone_word(tone),
                    "meaning": vp._pick(lang, vp.MUDDA_THEME[lord]),
                    "in_calendar_year": p["start"] < year_end and p["end"] > year_start,
                }
            )
    # A cut-off first or last period can be shorter than a day.
    periods = [p for p in periods if p["start"] <= p["end"]]

    # ------------------------------------------------------------------ days
    birth_moon = natal["moon_lon"]
    good: dict[int, list[tuple[int, date]]] = {m: [] for m in range(1, 13)}
    care: dict[int, list[tuple[int, date]]] = {m: [] for m in range(1, 13)}
    day = date(year, 1, 1)
    while day.year == year:
        noon = datetime(day.year, day.month, day.day, 12, tzinfo=zone).astimezone(UTC)
        kind, rank = _day_quality(_moon_longitude(noon), birth_moon)
        if kind != "plain":
            (good if kind == "good" else care)[day.month].append((rank, day))
        day += timedelta(days=1)

    # ---------------------------------------------------------------- months
    raw_months = vp._months(person, year, natal, varshas)
    months = []
    for m in raw_months:
        n = m["month"]
        lords = m["lords"]
        main = lords[0] if lords else None
        text = ""
        if main and m["house"]:
            about = vp._pick(lang, vp.HOUSE_THEME[m["house"]])
            text = T(
                f"{main} rules these weeks {in_house(m['house'], 'en')} of the year chart, so {about} comes forward. ",
                f"এই সময়ের অধিপতি {tr(main, 'bn')}, বর্ষকুণ্ডলীর {in_house(m['house'], 'bn')}; তাই {about} সামনে আসে। ",
                f"इन हफ़्तों का स्वामी {tr(main, 'hi')} वर्ष कुंडली के {in_house(m['house'], 'hi')} है, इसलिए {about} आगे आता है। ",
            ) + vp._pick(lang, vp.MUDDA_THEME[main])
        months.append(
            {
                "month": n,
                "name": vp.MONTHS[lang][n - 1],
                "score": _percent(m["score"]),
                "tone": m["band"],
                "tone_label": tone_word(m["band"]),
                "lord_ids": [x.lower() for x in lords],
                "lords": [tr(x, lang) for x in lords],
                "text": text.strip(),
                "good_days": [d.day for _, d in good[n]],
                "care_days": [d.day for _, d in care[n]],
                "transits": [
                    {
                        "date": datetime.fromisoformat(i["at"]).astimezone(zone).date().isoformat(),
                        "planet_id": str(i["planet"]).lower(),
                        "planet": tr(i["planet"], lang),
                        "sign_num": int(i["to_sign"]),
                        "sign": sign(int(i["to_sign"]) - 1, lang),
                        "house_from_moon": int(i["house_from_moon"]),
                        "favourable": bool(i["favourable"]),
                        "is_retrograde": bool(i.get("is_retrograde")),
                    }
                    for i in m["ingresses"]
                ],
            }
        )

    # ------------------------------------------------------------ life areas
    v_sign = gochar.SIGNS_EN.index(chart["varsha_lagna_sign"]) + 1
    sahams = {s["key"]: s for s in chart["sahams"]}
    saham_label = dict(vp.SAHAM_AREAS)

    def saham_row(key: str) -> dict[str, Any] | None:
        s = sahams.get(key)
        if not s:
            return None
        house = gochar._house(v_sign, int(s["sign_num"]))
        lord_house = current["houses"].get(s["lord"], 0)
        strong = house in vp._GOOD_HOUSES and lord_house not in vp._BAD_HOUSES
        weak = house in vp._BAD_HOUSES or lord_house in vp._BAD_HOUSES
        warning = key in vp._MALEFIC_SAHAMS
        if warning:
            tone = "hard" if strong else "good"
            label = (
                T("Active: take care", "সক্রিয়: সাবধান", "सक्रिय: सावधानी")
                if strong
                else T("Quiet", "শান্ত", "शांत")
            )
        elif strong:
            tone, label = "good", T("Supported", "সহায়ক", "सहायक")
        elif weak:
            tone, label = "hard", T("Needs effort", "পরিশ্রম প্রয়োজন", "प्रयास आवश्यक")
        else:
            tone, label = "mixed", T("Average", "মাঝারি", "मध्यम")
        return {
            "key": key,
            "label": _plain_label(vp._pick(lang, saham_label[key])),
            "sign": tr(s["sign"], lang),
            "house": house,
            "lord_id": str(s["lord"]).lower(),
            "lord": tr(s["lord"], lang),
            "lord_house": lord_house,
            "tone": tone,
            "tone_label": label,
        }

    saham_rows = [row for row in (saham_row(k) for k, _ in vp.SAHAM_AREAS) if row]
    saham_by_key = {row["key"]: row for row in saham_rows}
    to_value = {"good": 1.0, "mixed": 0.0, "hard": -1.0}

    areas: dict[str, dict[str, Any]] = {}
    for area, (weights, key_house, saham_key) in _AREAS.items():
        house_lord = SIGN_LORDS[(v_sign - 1 + key_house - 1) % 12]
        point = saham_by_key.get(saham_key)
        value = (
            0.5 * sum(w * strength(p) for p, w in weights.items())
            + 0.25 * strength(house_lord)
            + 0.25 * (to_value[point["tone"]] if point else 0.0)
        )
        lines = [placement(p) for p in list(weights)[:2]]
        if point:
            lines.append(
                T(
                    f"{point['label']}: {point['tone_label'].lower()}.",
                    f"{point['label']}: {point['tone_label']}।",
                    f"{point['label']}: {point['tone_label']}।",
                )
            )
        # Best months for this area: a good month, more so when one of its own planets rules it.
        own = {p.lower() for p in weights} | {house_lord.lower()}
        ranked = sorted(
            months,
            key=lambda m: (-(m["score"] + (12 if m["lord_ids"][:1] and m["lord_ids"][0] in own else 0)), m["month"]),
        )
        best = sorted(m["month"] for m in ranked[:3] if m["tone"] != "hard")
        areas[area] = {
            "score": _percent(value),
            "tone": _tone(value),
            "tone_label": tone_word(_tone(value)),
            "analysis": " ".join(lines),
            "best_months": best,
            "best_months_text": ", ".join(vp.MONTHS[lang][n - 1] for n in best),
            "planet_ids": [p.lower() for p in weights],
            "weakest_planet_id": min(weights, key=strength).lower(),
        }

    # -------------------------------------------------------------- quarters
    ordinal = {
        "en": ("First", "Second", "Third", "Fourth"),
        "bn": ("প্রথম", "দ্বিতীয়", "তৃতীয়", "চতুর্থ"),
        "hi": ("पहली", "दूसरी", "तीसरी", "चौथी"),
    }[lang]
    quarters = []
    for q in range(4):
        first, last = q * 3 + 1, q * 3 + 3
        part = months[q * 3 : q * 3 + 3]
        q_start = datetime(year, first, 1, tzinfo=zone)
        q_end = datetime(year + (last == 12), last % 12 + 1, 1, tzinfo=zone)
        spans: dict[str, float] = {}
        for v in varshas:
            for p in v["periods"]:
                overlap = (min(p["end"], q_end) - max(p["start"], q_start)).total_seconds()
                if overlap > 0:
                    spans[p["lord"]] = spans.get(p["lord"], 0.0) + overlap
        mean = sum(m["score"] for m in raw_months[q * 3 : q * 3 + 3]) / 3
        tone = _tone(mean)
        names = vp.MONTHS[lang]

        def best_days(
            source: dict[int, list[tuple[int, date]]],
            per_month: int,
            wanted: range = range(first, last + 1),
            names: list[str] = names,
        ) -> str:
            out = []
            for n in wanted:
                top = sorted(source[n], key=lambda r: (-r[0], r[1]))[:per_month]
                if top:
                    days = ", ".join(num(d.day, lang) for _, d in sorted(top, key=lambda r: r[1]))
                    out.append(f"{names[n - 1]} {days}")
            return "; ".join(out) or T("none", "নেই", "कोई नहीं")

        lord = max(spans, key=lambda k: spans[k]) if spans else None
        quarters.append(
            {
                "quarter": f"Q{q + 1}",
                "title": T(
                    f"{ordinal[q]} quarter ({names[first - 1]} – {names[last - 1]})",
                    f"{ordinal[q]} ত্রৈমাসিক ({names[first - 1]} – {names[last - 1]})",
                    f"{ordinal[q]} तिमाही ({names[first - 1]} – {names[last - 1]})",
                ),
                "dates": f"{num(1, lang)} {names[first - 1]} – {num((q_end - timedelta(hours=12)).day, lang)} {names[last - 1]} {num(year, lang)}",
                "theme": tone_word(tone)
                + (f" · {T('ruled by', 'অধিপতি', 'स्वामी')} {tr(lord, lang)}" if lord else ""),
                "tone": tone,
                "score": _percent(mean),
                "lord_id": lord.lower() if lord else None,
                "months": [m["month"] for m in part],
                "favorable_dates": best_days(good, 2),
                "caution_dates": best_days(care, 1),
                "guidance": vp._pick(lang, vp.MUDDA_THEME[lord]) if lord else "",
            }
        )

    # -------------------------------------------------------- slow transits
    saturn = gochar.saturn_periods(
        natal["moon_sign"], datetime(year - 8, 1, 1, tzinfo=UTC), datetime(year + 9, 1, 1, tzinfo=UTC)
    )
    saturn_label = {
        "sade_sati": T("Sade Sati", "সাড়েসাতি", "साढ़ेसाती"),
        "kantaka_dhaiya": T("Dhaiya (4th from Moon)", "ঢাইয়া (চন্দ্র থেকে ৪র্থ)", "ढैय्या (चंद्र से चौथा)"),
        "ashtama_dhaiya": T("Dhaiya (8th from Moon)", "ঢাইয়া (চন্দ্র থেকে ৮ম)", "ढैय्या (चंद्र से आठवाँ)"),
    }
    saturn_now = []
    for key, label in saturn_label.items():
        for span in saturn.get(key) or []:
            a, b = datetime.fromisoformat(span["start"]), datetime.fromisoformat(span["end"])
            if b > year_start and a < year_end:
                saturn_now.append(
                    {
                        "key": key,
                        "label": label,
                        "start": a.astimezone(zone).date().isoformat(),
                        "end": b.astimezone(zone).date().isoformat(),
                    }
                )

    # --------------------------------------------------------------- summary
    year_lord = chart["year_lord"]
    muntha_good = bool(chart["muntha_favourable"])
    mean_months = sum(m["score"] for m in raw_months) / 12
    overall = 0.5 * mean_months + 0.3 * strength(year_lord) + 0.2 * (1.0 if muntha_good else -1.0)
    tone = _tone(overall)
    counts = {k: sum(1 for m in months if m["tone"] == k) for k in ("good", "mixed", "hard")}
    top = sorted(areas, key=lambda k: -areas[k]["score"])
    begins = current["start"].astimezone(zone)
    lord_house = current["houses"][year_lord]
    muntha_house = int(chart["muntha_house"])
    begin_text = f"{num(begins.day, lang)} {vp.MONTHS[lang][begins.month - 1]} {num(begins.year, lang)}"
    summary = T(
        f"Your new solar year begins on {begin_text}, with {chart['varsha_lagna_sign']} rising. "
        f"{year_lord} is the Year Lord {in_house(lord_house, 'en')} ({vp.HOUSE_THEME[lord_house][0]}), and Muntha is "
        f"{in_house(muntha_house, 'en')}, which is {'favourable' if muntha_good else 'a call for care'}. "
        f"In {year}, the months are {counts['good']} favourable, {counts['mixed']} mixed and {counts['hard']} to be careful in.",
        f"আপনার নতুন সৌরবর্ষ শুরু {begin_text}, লগ্নে {tr(chart['varsha_lagna_sign'], 'bn')}। "
        f"বর্ষেশ {tr(year_lord, 'bn')} {in_house(lord_house, 'bn')} ({vp.HOUSE_THEME[lord_house][1]}), আর মুন্থা "
        f"{in_house(muntha_house, 'bn')}, যা {'শুভ' if muntha_good else 'সতর্ক থাকার ইঙ্গিত'}। "
        f"{num(year, 'bn')} সালে {num(counts['good'], 'bn')}টি মাস অনুকূল, {num(counts['mixed'], 'bn')}টি মিশ্র এবং "
        f"{num(counts['hard'], 'bn')}টিতে সতর্কতা দরকার।",
        f"आपका नया सौर वर्ष {begin_text} से शुरू होता है, लग्न {tr(chart['varsha_lagna_sign'], 'hi')}। "
        f"वर्षेश {tr(year_lord, 'hi')} {in_house(lord_house, 'hi')} ({vp.HOUSE_THEME[lord_house][2]}) है और मुंथा "
        f"{in_house(muntha_house, 'hi')} है, जो {'शुभ है' if muntha_good else 'सावधानी का संकेत है'}। "
        f"{year} में {counts['good']} महीने अनुकूल, {counts['mixed']} मिश्रित और {counts['hard']} में सावधानी चाहिए।",
    )
    personal = vp._personal_year(person, year)

    public = {
        "timezone_name": zone_name,
        "begins_at": begins.isoformat(timespec="minutes"),
        "ends_at": current["end"].astimezone(zone).isoformat(timespec="minutes"),
        "age": current["age"],
        "is_day": bool(chart["is_day"]),
        "tone": tone,
        "tone_label": tone_word(tone),
        "year_lord": {
            "planet_id": year_lord.lower(),
            "planet": tr(year_lord, lang),
            "house": lord_house,
            "house_theme": vp._pick(lang, vp.HOUSE_THEME[lord_house]),
            "strength": round(current["bala"].get(year_lord, 0.0), 2),
            "tone": _tone(strength(year_lord)),
            "tone_label": tone_word(_tone(strength(year_lord))),
            "meaning": vp._pick(lang, vp.MUDDA_THEME[year_lord]),
        },
        "muntha": {
            "sign": tr(chart["muntha_sign"], lang),
            "house": muntha_house,
            "house_theme": vp._pick(lang, vp.HOUSE_THEME[muntha_house]),
            "lord_id": str(chart["muntha_lord"]).lower(),
            "lord": tr(chart["muntha_lord"], lang),
            "favourable": muntha_good,
        },
        "office_bearers": [
            {
                "role": vp._pick(lang, vp.ROLE.get(b["role"], (b["role"],) * 3)),
                "planet_id": b["planet"].lower(),
                "planet": tr(b["planet"], lang),
                "house": int(b["house"]),
                "aspects_lagna": bool(b["aspect"]),
                "strength": round(float(b["bala"]), 2),
            }
            for b in chart["office_bearers"]
        ],
        "score_parts": [
            {
                "key": "months",
                "label": T("The twelve months", "বারো মাসের গড়", "बारह महीनों का औसत"),
                "weight": 50,
                "score": _percent(mean_months),
            },
            {
                "key": "year_lord",
                "label": T("Year Lord's strength", "বর্ষেশের বল", "वर्षेश का बल"),
                "weight": 30,
                "score": _percent(strength(year_lord)),
            },
            {
                "key": "muntha",
                "label": T("Muntha's house", "মুন্থার ভাব", "मुंथा का भाव"),
                "weight": 20,
                "score": _percent(1.0 if muntha_good else -1.0),
            },
        ],
        "periods": periods,
        "months": months,
        "sahams": saham_rows,
        "saturn": saturn_now,
        "strongest_area": top[0],
        "weakest_area": top[-1],
        "lucky": {
            "day": vp._pick(lang, vp.WEEKDAY[year_lord]),
            "colour": vp._pick(lang, vp.COLOUR[year_lord]),
            "numbers": sorted({vp.PLANET_NUMBER[year_lord], personal}),
        },
    }
    return {
        "public": public,
        "areas": areas,
        "quarters": quarters,
        "summary": summary,
        "overall_score": _percent(overall),
    }


def _moon_longitude(when: datetime) -> float:
    from app.services.astrology.ephemeris import swe

    swe.set_sid_mode(swe.SIDM_LAHIRI)
    return swe.calc_ut(gochar._jd(when), swe.MOON, swe.FLG_SIDEREAL)[0][0] % 360.0
