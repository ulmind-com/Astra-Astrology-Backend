"""What we know about the person holding a phone, as far as their details allow.

Nothing is guessed: a Moon sign or birth star is named only when it holds for
every birth moment the saved details leave open.
"""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from importlib import resources
from typing import Any, Literal
from zoneinfo import ZoneInfo

from app.services.astrology.calculator import swe
from app.services.astrology.moon_times import moon_longitude
from app.services.push.devices import HOME_ZONE, LANGUAGES, known_zone

Lang = Literal["en", "bn", "hi"]
STAR_SPAN = 360.0 / 27.0


@dataclass(frozen=True)
class Person:
    language: Lang = "en"
    zone: str = HOME_ZONE
    #: Moon sign, 0 = Aries. None when unknown or not certain.
    sign: int | None = None
    #: Birth star, 0 = Ashwini. Needs a birth time, as a rule.
    star: int | None = None
    #: Only with a known birth time: what the dasha is counted from.
    born_at: datetime | None = None
    moon: float | None = None
    #: Where they are, when they have told us. Clock times of a puja or a lucky
    #: hour hang on sunrise, so without it those are left out.
    place: tuple[float, float] | None = None
    signed_in: bool = False
    has_birth_date: bool = False

    @property
    def spot(self) -> tuple[float, float]:
        """Coordinates to calculate the day with: theirs, or their zone's main city."""
        return self.place or zone_point(self.zone)


def julian(moment: datetime) -> float:
    return moment.astimezone(UTC).timestamp() / 86400.0 + 2440587.5


def set_lahiri() -> None:
    """The App's own default. The setting belongs to the thread, so each caller sets it."""
    swe.set_sid_mode(swe.SIDM_LAHIRI)


def _minutes(clock: str | None) -> time | None:
    found = re.fullmatch(r"\s*(\d{1,2}):(\d{2})(?::\d{2})?\s*", clock or "")
    if not found or int(found[1]) > 23 or int(found[2]) > 59:
        return None
    return time(int(found[1]), int(found[2]))


def _to_utc(local: datetime, birth: Any) -> datetime:
    """A reading of the clock at the birth place, in UTC. The App reads it the same way."""
    if birth.timezone_offset is not None:
        return (local - timedelta(hours=birth.timezone_offset)).replace(tzinfo=UTC)
    return local.replace(tzinfo=ZoneInfo(known_zone(birth.timezone))).astimezone(UTC)


@functools.lru_cache(maxsize=4096)
def _moon_at(moment: datetime) -> float:
    set_lahiri()
    return moon_longitude(swe, julian(moment))


def _near(birth: Any, location: Any, zone: str) -> tuple[float, float] | None:
    """Where they are now: the saved location, else the birth place if it keeps the same time."""
    for spot in (location, birth):
        if spot is None or spot.latitude is None or spot.longitude is None:
            continue
        if spot.timezone and known_zone(spot.timezone) == zone:
            return round(spot.latitude, 1), round(spot.longitude, 1)
    return None


def person_of(user: Any | None, *, language: str | None = None, zone: str | None = None) -> Person:
    """`user` may be None: a phone nobody is signed in on."""
    lang = language or (getattr(user, "language", None) if user else None) or "en"
    person = Person(
        language=lang if lang in LANGUAGES else "en",  # type: ignore[arg-type]
        zone=known_zone(zone),
        signed_in=user is not None,
    )
    if user is None:
        return person
    birth = user.birth
    person = replace(person, place=_near(birth, user.current_location, person.zone))
    if birth.date_of_birth is None:
        return person
    person = replace(person, has_birth_date=True)

    clock = _minutes(birth.time_of_birth) if birth.is_time_known else None
    if clock is not None:
        born_at = _to_utc(datetime.combine(birth.date_of_birth, clock), birth)
        moon = _moon_at(born_at)
        return replace(
            person,
            born_at=born_at,
            moon=moon,
            sign=int(moon // 30) % 12,
            star=int(moon // STAR_SPAN) % 27,
        )

    # Without a time the Moon may have changed sign during the day. It moves one
    # way, so the two ends of the day settle it.
    first = _moon_at(_to_utc(datetime.combine(birth.date_of_birth, time(0, 0)), birth))
    last = _moon_at(_to_utc(datetime.combine(birth.date_of_birth, time(23, 59)), birth))
    return replace(
        person,
        sign=int(first // 30) % 12 if int(first // 30) == int(last // 30) else None,
        star=int(first // STAR_SPAN) % 27
        if int(first // STAR_SPAN) == int(last // STAR_SPAN)
        else None,
    )


def day_edges(day: date, zone: str) -> tuple[datetime, datetime]:
    """The person's own midnight and the next one, in UTC."""
    tz = ZoneInfo(zone)
    start = datetime.combine(day, time(0), tzinfo=tz)
    end = datetime.combine(day + timedelta(days=1), time(0), tzinfo=tz)
    return start.astimezone(UTC), end.astimezone(UTC)


def offset_hours(day: date, zone: str) -> float:
    noon = datetime.combine(day, time(12), tzinfo=ZoneInfo(zone))
    return noon.utcoffset().total_seconds() / 3600.0  # type: ignore[union-attr]


@functools.lru_cache(maxsize=1)
def _zone_points() -> dict[str, tuple[float, float]]:
    """Each time zone's main city, from the time zone database itself."""
    points = {HOME_ZONE: (22.5726, 88.3639)}
    try:
        table = (resources.files("tzdata") / "zoneinfo" / "zone.tab").read_text(encoding="utf-8")
    except (ModuleNotFoundError, OSError):
        return points
    for line in table.splitlines():
        parts = line.split("\t")
        if line.startswith("#") or len(parts) < 3:
            continue
        found = re.fullmatch(r"([+-]\d{4,6})([+-]\d{5,7})", parts[1])
        if found:
            points.setdefault(parts[2], (_degrees(found[1], 2), _degrees(found[2], 3)))
    return points


def _degrees(text: str, whole: int) -> float:
    digits = text[1:]
    value = (
        int(digits[:whole])
        + int(digits[whole : whole + 2]) / 60
        + int(digits[whole + 2 :] or 0) / 3600
    )
    return round(-value if text[0] == "-" else value, 2)


def zone_point(zone: str) -> tuple[float, float]:
    return _zone_points().get(zone, _zone_points()[HOME_ZONE])
