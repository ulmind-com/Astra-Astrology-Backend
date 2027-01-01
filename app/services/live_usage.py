"""Who is on the website and the App right now.

Counted from the live sockets (`app.services.realtime`), which every open website
tab and App already holds, so nothing extra is asked of anyone's phone. Someone
signed in counts once however many tabs they have; a visitor who is not signed in
cannot be told apart between tabs, so each of their tabs counts.

The admin panel holds the same socket. It is never counted, and neither is an
admin looking at the website.

Nobody's page or movements are recorded. All that is stored is the highest count
in each hour, for the day's graph.
"""

import asyncio
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from loguru import logger
from pymongo.errors import DuplicateKeyError

from app.models.live_usage import LiveUsageHour
from app.schemas.live_usage import (
    LiveAppCount,
    LiveCount,
    LiveHourOut,
    LiveTodayOut,
    LiveUserOut,
    LiveUsersOut,
)
from app.services import realtime

IST = ZoneInfo("Asia/Kolkata")
SAMPLE_SECONDS = 20
USERS_SHOWN = 100
KEEP_DAYS = 8
# A phone changing network, or a token being renewed, reopens the socket. Someone
# back within this long never left.
AWAY_GRACE = timedelta(seconds=120)

WEBSITE, ANDROID, IOS, ADMIN, OTHER = "website", "android", "ios", "admin", "other"
_APP = frozenset({ANDROID, IOS})
_COUNTED = frozenset({WEBSITE, *_APP})
_CLIENTS = {"web": WEBSITE, "website": WEBSITE, ANDROID: ANDROID, IOS: IOS, ADMIN: ADMIN}
_STAFF = frozenset({"admin", "super_admin"})
_ROBOTS = ("bot", "crawl", "spider", "headless", "lighthouse", "slurp")


def source_of(client: str | None, user_agent: str | None) -> str:
    """Where a socket was opened: what the client says, else its user agent.

    App builds from before `client` was sent are known by their network library:
    Android's is okhttp, and the iPhone's socket sends no user agent at all.
    """
    agent = (user_agent or "").lower()
    if any(robot in agent for robot in _ROBOTS):
        return OTHER
    if known := _CLIENTS.get((client or "").lower()):
        return known
    if "mozilla" in agent:
        return WEBSITE
    if "okhttp" in agent:
        return ANDROID
    if not agent or "cfnetwork" in agent or "darwin" in agent:
        return IOS
    return OTHER


@dataclass
class _Tally:
    """Distinct people behind a set of sockets."""

    users: set[str] = field(default_factory=set)
    guests: int = 0

    @property
    def total(self) -> int:
        return len(self.users) + self.guests


def _tally(connections: Iterable[realtime.Connection]) -> _Tally:
    tally = _Tally()
    for connection in connections:
        if connection.user_id:
            tally.users.add(connection.user_id)
        else:
            tally.guests += 1
    return tally


@dataclass
class Snapshot:
    now: datetime
    everyone: _Tally
    website: _Tally
    app: _Tally
    android: _Tally
    ios: _Tally
    places: dict[str, set[str]]  # user id -> where they are


# user id -> (here since, last seen here)
_here: dict[str, tuple[datetime, datetime]] = {}


def snapshot(now: datetime | None = None) -> Snapshot:
    now = now or datetime.now(UTC)
    people = [
        c for c in realtime.connections() if c.source in _COUNTED and c.role not in _STAFF
    ]
    places: dict[str, set[str]] = {}
    opened: dict[str, datetime] = {}
    for connection in people:
        if user_id := connection.user_id:
            places.setdefault(user_id, set()).add(connection.source)
            opened[user_id] = min(opened.get(user_id, now), connection.opened_at)

    for user_id, first in opened.items():
        known = _here.get(user_id)
        if known and now - known[1] <= AWAY_GRACE:
            first = min(first, known[0])
        _here[user_id] = (first, now)
    for user_id in [u for u, (_, last) in _here.items() if now - last > AWAY_GRACE]:
        del _here[user_id]

    return Snapshot(
        now=now,
        everyone=_tally(people),
        website=_tally(c for c in people if c.source == WEBSITE),
        app=_tally(c for c in people if c.source in _APP),
        android=_tally(c for c in people if c.source == ANDROID),
        ios=_tally(c for c in people if c.source == IOS),
        places=places,
    )


# ------------------------------------------------------------ today's graph
def _hour_start(now: datetime) -> datetime:
    """India is 5:30 ahead, so its hours start at half past in UTC."""
    local = now.astimezone(IST).replace(minute=0, second=0, microsecond=0)
    return local.astimezone(UTC)


# The hour being written and its highest counts so far, to write only on a rise.
_written: tuple[datetime, int, int, int] | None = None


async def record(snap: Snapshot) -> bool:
    """Keeps the hour's highest counts. Returns whether anything was written."""
    global _written
    hour = _hour_start(snap.now)
    counts = (snap.everyone.total, snap.website.total, snap.app.total)
    before = _written[1:] if _written and _written[0] == hour else None
    if before is not None and all(n <= b for n, b in zip(counts, before, strict=True)):
        return False

    collection = LiveUsageHour.get_pymongo_collection()
    expires_at = hour + timedelta(days=KEEP_DAYS)
    try:
        # Only a higher total moves the time of the peak. After a restart this
        # process does not know the earlier peak, so the database decides.
        await collection.update_one(
            {"hour": hour, "peak_total": {"$lt": counts[0]}},
            {"$set": {"peak_total": counts[0], "peak_at": snap.now}},
        )
        await collection.update_one(
            {"hour": hour},
            {
                "$max": {"peak_website": counts[1], "peak_app": counts[2]},
                "$setOnInsert": {
                    "peak_total": counts[0],
                    "peak_at": snap.now,
                    "expires_at": expires_at,
                },
            },
            upsert=True,
        )
    except DuplicateKeyError:  # another server made the hour first; next sample fixes it
        return False
    _written = (hour, *(max(n, b) for n, b in zip(counts, before or (0, 0, 0), strict=True)))
    return True


async def _today(snap: Snapshot) -> LiveTodayOut:
    midnight = snap.now.astimezone(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    hours = (
        await LiveUsageHour.find(LiveUsageHour.hour >= midnight.astimezone(UTC))
        .sort("hour")
        .to_list()
    )
    today = LiveTodayOut(
        hours=[
            LiveHourOut(
                hour=h.hour.astimezone(IST).hour,
                peak_total=h.peak_total,
                peak_website=h.peak_website,
                peak_app=h.peak_app,
            )
            for h in hours
        ]
    )
    if best := max(hours, key=lambda h: h.peak_total, default=None):
        today.peak_total, today.peak_at = best.peak_total, best.peak_at
    # The sampler looks every few seconds; never show a peak below the live count.
    if snap.everyone.total > today.peak_total:
        today.peak_total, today.peak_at = snap.everyone.total, snap.now
    return today


# --------------------------------------------------------------- the panel
async def _names(user_ids: list[str]) -> dict[str, str]:
    from beanie import PydanticObjectId
    from beanie.operators import In

    from app.models.user import User

    ids = [PydanticObjectId(u) for u in user_ids if PydanticObjectId.is_valid(u)]
    if not ids:
        return {}
    return {str(u.id): u.full_name for u in await User.find(In(User.id, ids)).to_list()}


def _count(tally: _Tally) -> dict[str, Any]:
    return {"total": tally.total, "signed_in": len(tally.users), "guests": tally.guests}


async def live_users() -> LiveUsersOut:
    snap = snapshot()
    since = {user_id: _here[user_id][0] for user_id in snap.places}
    shown = sorted(since, key=lambda u: since[u], reverse=True)[:USERS_SHOWN]
    names = await _names(shown)
    return LiveUsersOut(
        **_count(snap.everyone),
        website=LiveCount(**_count(snap.website)),
        app=LiveAppCount(
            **_count(snap.app), android=snap.android.total, ios=snap.ios.total
        ),
        users=[
            LiveUserOut(
                id=u, name=names.get(u) or "User", on=sorted(snap.places[u]), since=since[u]
            )
            for u in shown
        ],
        today=await _today(snap),
        as_of=snap.now,
    )


async def sampler_loop() -> None:
    while True:
        await asyncio.sleep(SAMPLE_SECONDS)
        try:
            await record(snapshot())
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - never let the loop die
            logger.warning("Could not record the live count: {!r}", exc)
