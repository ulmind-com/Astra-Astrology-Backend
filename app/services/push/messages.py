"""What one person should be told on one day. Everything comes from the calculations.

`plan` is a pure function of the person and the date, so the admin's preview, the
test and the real thing can never say different things.
"""

from __future__ import annotations

import functools
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.models.push import AnyKind, Kind
from app.schemas.astrology import DailyHoroscopeRequest, DailyHoroscopeResponse, FestivalItem
from app.services.astrology.calculator import swe
from app.services.astrology.daily_horoscope import (
    GOCHAR_PLANET_NAMES,
    SIGN_NAMES_ORDERED,
    calculate_daily_horoscope,
)
from app.services.astrology.dasha_calculator import running_vimshottari
from app.services.astrology.dasha_extensions import PLANET_REMEDY_DATA
from app.services.astrology.festival_calculator import calculate_festivals_for_year
from app.services.astrology.moon_times import moon_reaches, utc_of
from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER
from app.services.push import wording as w
from app.services.push.person import (
    STAR_SPAN,
    Lang,
    Person,
    day_edges,
    julian,
    offset_hours,
    set_lahiri,
)

KINDS: tuple[Kind, ...] = ("daily", "tithi", "chart")
#: Firebase takes 4,096 bytes and a Bangla letter is three, so this leaves room to spare.
MAX_BODY = 700


@dataclass(frozen=True)
class Message:
    kind: AnyKind
    topic: str
    title: str
    body: str
    #: Where a tap goes in the App.
    url: str
    #: Lowest first, when only so many may go out in a day.
    rank: int


# ------------------------------------------------------------------- names
def _index(lang: Lang) -> int:
    return ("en", "bn", "hi").index(lang)


def sign_name(sign: int, lang: Lang) -> str:
    return SIGN_NAMES_ORDERED[sign][lang]


def star_name(star: int, lang: Lang) -> str:
    return NAKSHATRAS_MASTER[star][f"name_{lang}"]


def planet_name(planet: str, lang: Lang) -> str:
    return GOCHAR_PLANET_NAMES[planet][_index(lang)]


def _remedy(planet: str, lang: Lang) -> str:
    what = PLANET_REMEDY_DATA[planet]["charity"][_index(lang)]
    return w.EASY_REMEDY[lang].format(what=what)


def _body(*lines: str | None) -> str:
    """The lines that fit, dropping from the end: the first ones matter most."""
    kept = [line for line in lines if line]
    while len(kept) > 1 and len("\n".join(kept)) > MAX_BODY:
        kept.pop()
    return "\n".join(kept)[:MAX_BODY]


# ------------------------------------------------------------------- daily
def _sky(person: Person, day: date, sign: int | None) -> DailyHoroscopeResponse:
    """The same calculation the App's horoscope page shows."""
    latitude, longitude = person.spot
    return calculate_daily_horoscope(
        DailyHoroscopeRequest(
            date=day.isoformat(),
            sign=SIGN_NAMES_ORDERED[sign if sign is not None else 0]["en"].lower(),
            language=person.language,
            latitude=latitude,
            longitude=longitude,
            timezone=offset_hours(day, person.zone),
            birth_rashi_index=sign,
            birth_nakshatra_index=person.star if sign is not None else None,
        )
    )


def daily(person: Person, day: date) -> Message:
    lang = person.language
    sky = _sky(person, day, person.sign)
    if person.sign is None:
        # Their own sign is never guessed. Once a week they are asked for the details.
        ask = w.ASK_TIME if person.has_birth_date else w.ASK_DETAILS
        asking = day.weekday() == 0
        return Message(
            kind="daily",
            topic="open",
            title=w.OPEN_TITLE[lang],
            body=_body(w.OPEN_LINE[lang].format(sign=sky.moon_sign), ask[lang] if asking else None),
            url="/profile/birth-details" if asking and person.signed_in else "/tools/horoscope",
            rank=0,
        )

    own = sky.signs[0]
    star_line = None
    if person.star is not None and sky.personalized_profile is not None:
        tara = sky.personalized_profile.tara_bala
        star_line = (w.STAR_GOOD if tara.is_auspicious else w.STAR_SLOW)[lang].format(
            star=star_name(person.star, lang)
        )
    lucky = w.LUCKY[lang].format(colour=own.lucky_color, number=w.digits(own.lucky_number, lang))
    good_time = _lucky_time(own.lucky_time, day, person) if person.place else None
    sign = sign_name(person.sign, lang)
    return Message(
        kind="daily",
        topic="sign",
        title=w.DAILY_TITLES[day.toordinal() % len(w.DAILY_TITLES)][lang].format(sign=sign),
        body=_body(w.DAILY_LINES[own.transit_house][lang], star_line, lucky, good_time),
        url=f"/tools/horoscope?sign={SIGN_NAMES_ORDERED[person.sign]['en'].lower()}",
        rank=0,
    )


def _lucky_time(text: str, day: date, person: Person) -> str | None:
    """The engine writes "11:19 AM – 12:02 PM"; people get it in their own words."""
    try:
        start, end = (
            datetime.combine(day, datetime.strptime(part.strip(), "%I:%M %p").time())
            for part in text.split("–")
        )
    except ValueError:
        return None
    return w.LUCKY_TIME[person.language].format(span=w.span(start, end, day, person.language))


# --------------------------------------------------------------- holy days
_ORDER = (
    "eclipse",
    "major",
    "jayanti",
    "ekadashi",
    "purnima",
    "amavasya",
    "sankranti",
    "vrat",
    "pradosh",
)


def _is_monthly(item: FestivalItem) -> bool:
    """The vrats that come round every month carry their date in the id."""
    return item.category == "pradosh" or (item.category == "vrat" and item.id.endswith(item.date))


@functools.lru_cache(maxsize=512)
def holy_days(
    day: date, latitude: float, longitude: float, zone: str, every: bool
) -> tuple[FestivalItem, ...]:
    """What the day is, most important first. An eclipse only where it can be seen."""
    found = [
        item
        for item in calculate_festivals_for_year(
            day.year, day, latitude=latitude, longitude=longitude, timezone_name=zone
        )
        if item.is_today
        and (every or not _is_monthly(item))
        and not (item.category == "eclipse" and not (item.eclipse and item.eclipse.visible))
    ]
    return tuple(sorted(found, key=lambda item: _ORDER.index(item.category)))


def holy_day(person: Person, day: date, *, every: bool = False) -> Message | None:
    found = holy_days(day, *person.spot, person.zone, every)
    if not found:
        return None
    lang, top = person.language, found[0]
    zone = ZoneInfo(person.zone)
    times = {t.id: t for t in top.times}
    lines = []
    for key, label in w.TIME_LABELS.items():
        slot = times.get(key)  # type: ignore[call-overload]
        if slot is None or (person.place is None and key not in w.ANYWHERE):
            continue
        start = datetime.fromisoformat(slot.start).astimezone(zone)
        end = datetime.fromisoformat(slot.end).astimezone(zone) if slot.end else None
        lines.append(f"{label[lang]}: {w.span(start, end, day, lang)}")

    what = "; ".join(top.rituals.get(lang, [])[:2])
    moon_line = None
    if person.sign is not None:
        house = _sky(person, day, person.sign).signs[0].transit_house
        line = (
            w.HOLY_GOOD
            if house in (1, 3, 6, 7, 10, 11)
            else w.HOLY_QUIET
            if house in (4, 8, 12)
            else None
        )
        moon_line = line[lang].format(sign=sign_name(person.sign, lang)) if line else None
    others = ", ".join(item.name[lang] for item in found[1:3])
    return Message(
        kind="tithi",
        topic=top.category,
        title=w.HOLY_TITLE[lang].format(name=top.name[lang]),
        body=_body(
            *lines,
            w.DO_TODAY[lang].format(what=what) if what else None,
            moon_line,
            w.ALSO_TODAY[lang].format(names=others) if others else None,
        ),
        url="/tools/festivals",
        rank={"eclipse": 15, "major": 20, "jayanti": 30, "vrat": 65, "pradosh": 75}.get(
            top.category, 45
        ),
    )


# --------------------------------------------------------------- own chart
_SLOW = {"Saturn": swe.SATURN, "Jupiter": swe.JUPITER, "Rahu": swe.TRUE_NODE}
#: Counted from the Moon sign, as the Gochar page does.
_HELPFUL = {"Saturn": (3, 6, 11), "Jupiter": (2, 5, 7, 9, 11), "Rahu": (3, 6, 11)}


@functools.lru_cache(maxsize=4096)
def _sign_of(planet: str, moment: datetime) -> int:
    set_lahiri()
    return int(
        swe.calc_ut(julian(moment), _SLOW[planet], swe.FLG_SIDEREAL | swe.FLG_SPEED)[0][0]
        % 360.0
        // 30
    )


@functools.lru_cache(maxsize=256)
def _moves(day: date, zone: str) -> tuple[tuple[str, int], ...]:
    """Slow planets that change sign between this midnight and the next."""
    start, end = day_edges(day, zone)
    moved = []
    for planet in _SLOW:
        before, after = _sign_of(planet, start), _sign_of(planet, end)
        if before == after:
            continue
        # The node sways back and forth over a border for weeks; only the first crossing is news.
        if planet == "Rahu" and any(
            _sign_of(planet, start - timedelta(days=n)) != before for n in range(1, 41)
        ):
            continue
        moved.append((planet, after))
    return tuple(moved)


def _dasha_change(person: Person, day: date) -> Message | None:
    if person.born_at is None or person.moon is None:
        return None
    lang = person.language
    start, end = day_edges(day, person.zone)
    # The Dasha page counts from the Moon to four decimals. So does this: the
    # rest is half an hour of a dasha, which near midnight is another day.
    now = running_vimshottari(person.born_at, round(person.moon, 4), end - timedelta(seconds=1))
    for level, planet, since, until, rank in (
        ("md", now.mahadasha, now.md_start_at, now.md_end_at, 10),
        ("ad", now.antardasha, now.ad_start_at, now.ad_end_at, 11),
        ("pd", now.pratyantardasha, now.pd_start_at, now.pd_end_at, 40),
    ):
        if not since or not start <= _utc(since) < end:
            continue
        last = w.on_date(_utc(until).astimezone(ZoneInfo(person.zone)).date(), lang, year=True)
        line = w.DASHA_UNTIL if level == "md" else w.DASHA_WITHIN
        return Message(
            kind="chart",
            topic="dasha",
            title=w.DASHA_TITLES[level][lang].format(planet=planet_name(planet, lang)),
            body=_body(
                line[lang].format(end=last, planet=planet_name(now.mahadasha, lang)),
                _remedy(planet, lang),
            ),
            url="/tools/dasha",
            rank=rank,
        )
    return None


def _utc(text: str) -> datetime:
    moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _slow_move(person: Person, day: date) -> Message | None:
    if person.sign is None:
        return None
    lang = person.language
    for planet, sign in _moves(day, person.zone):
        house = (sign - person.sign) % 12 + 1
        line = w.MOVE_GOOD if house in _HELPFUL[planet] else w.MOVE_SLOW
        return Message(
            kind="chart",
            topic="transit",
            title=w.MOVE_TITLE[lang].format(
                planet=planet_name(planet, lang), sign=sign_name(sign, lang)
            ),
            body=_body(
                line[lang].format(own=sign_name(person.sign, lang), area=w.AREAS[house][lang]),
                w.SADE_SATI[house][lang] if planet == "Saturn" and house in w.SADE_SATI else None,
                _remedy(planet, lang) if line is w.MOVE_SLOW else None,
            ),
            url="/tools/gochar",
            rank=12,
        )
    return None


def _moon_stay(
    day: date, zone: str, start_at: float, length: float
) -> tuple[datetime, datetime] | None:
    """The Moon's next stay from `start_at` degrees that begins on this day or the one before."""
    set_lahiri()
    midnight, _ = day_edges(day, zone)
    came = moon_reaches(swe, julian(midnight) - 1.0, start_at)
    left = moon_reaches(swe, came + 0.5, (start_at + length) % 360.0)
    tz = ZoneInfo(zone)
    begins, ends = utc_of(came).astimezone(tz), utc_of(left).astimezone(tz)
    return (begins, ends) if begins.date() <= day else None


def _ashtama(person: Person, day: date) -> Message | None:
    if person.sign is None:
        return None
    stay = _moon_stay(day, person.zone, (person.sign + 7) % 12 * 30.0, 30.0)
    if stay is None or stay[0].date() != day:
        return None
    lang = person.language
    return Message(
        kind="chart",
        topic="chandrashtama",
        title=w.ASHTAMA_TITLE[lang].format(sign=sign_name(person.sign, lang)),
        body=_body(
            w.ASHTAMA_LINE[lang].format(span=w.span(*stay, day, lang)), _remedy("Moon", lang)
        ),
        url="/tools/gochar",
        rank=35,
    )


def _star_day(person: Person, day: date) -> Message | None:
    """The day that holds most of the Moon's stay in the birth star."""
    if person.star is None:
        return None
    stay = _moon_stay(day, person.zone, person.star * STAR_SPAN, STAR_SPAN)
    if stay is None or (stay[0] + (stay[1] - stay[0]) / 2).date() != day:
        return None
    lang, star = person.language, star_name(person.star, person.language)
    return Message(
        kind="chart",
        topic="birth_star",
        title=w.STAR_DAY_TITLE[lang].format(star=star),
        body=w.STAR_DAY_LINE[lang].format(span=w.span(*stay, day, lang)),
        url="/tools/nakshatra",
        rank=50,
    )


def _remedy_day(person: Person, day: date) -> Message | None:
    """Once a month: the weekday of the running Antardasha's lord."""
    if person.born_at is None or person.moon is None or day.day > 7:
        return None
    noon = day_edges(day, person.zone)[0] + timedelta(hours=12)
    lord = running_vimshottari(person.born_at, person.moon, noon).antardasha
    weekday = PLANET_REMEDY_DATA[lord]["day"]
    if (
        weekday[0]
        != ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")[
            day.weekday()
        ]
    ):
        return None
    lang, name = person.language, planet_name(lord, person.language)
    return Message(
        kind="chart",
        topic="remedy",
        title=w.REMEDY_DAY_TITLE[lang].format(day=weekday[_index(lang)], planet=name),
        body=_body(w.REMEDY_DAY_LINE[lang].format(planet=name), _remedy(lord, lang)),
        url="/tools/dasha",
        rank=60,
    )


def own_chart(person: Person, day: date) -> Message | None:
    """The day's most important thing in their own chart, if there is one."""
    found: Iterator[Message | None] = (
        make(person, day) for make in (_dasha_change, _slow_move, _ashtama, _star_day, _remedy_day)
    )
    return min((m for m in found if m is not None), key=lambda m: m.rank, default=None)


# ---------------------------------------------------------------- the plan
def plan(
    person: Person,
    day: date,
    kinds: frozenset[Kind] | set[Kind],
    *,
    every_vrat: bool = False,
    limit: int = 3,
) -> list[Message]:
    """The day's messages of these kinds, most important first, at most `limit`."""
    made = (
        daily(person, day) if "daily" in kinds else None,
        holy_day(person, day, every=every_vrat) if "tithi" in kinds else None,
        own_chart(person, day) if "chart" in kinds else None,
    )
    return sorted((m for m in made if m is not None), key=lambda m: m.rank)[:limit]
