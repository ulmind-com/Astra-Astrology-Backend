"""Sends each kind of notification at the admin's time, by the clock of each phone.

A phone in Delhi and one in London both get the 8:30 note at 8:30 in the morning.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId
from beanie.operators import In
from loguru import logger
from pymongo.errors import BulkWriteError, DuplicateKeyError

from app.models.base import utcnow
from app.models.enums import AccountStatus
from app.models.push import SETTINGS_KEY, Kind, PushDelivery, PushDevice, PushSettings
from app.models.user import User
from app.services.push import sender
from app.services.push.devices import adopt_old_tokens, known_zone
from app.services.push.messages import KINDS, Message, plan
from app.services.push.person import person_of

TICK_SECONDS = 30
#: A server that was down at the set time still sends, if it is back within this long.
LATE = timedelta(hours=3)
MAX_ATTEMPTS = 3
CHUNK = 100
KEEP_DAYS = 30

#: (time zone, kind, day) with nobody left to send to. Only saves looking again:
#: the stored rows are what prevent a second copy.
_done: set[tuple[str, Kind, date]] = set()


@dataclass(frozen=True)
class Phone:
    id: PydanticObjectId
    token: str
    user_id: PydanticObjectId | None
    language: str | None
    zone: str


# --------------------------------------------------------------- settings
async def get_settings() -> PushSettings:
    """Read from the database each time, so a change counts at once on every server."""
    found = await PushSettings.find_one(PushSettings.key == SETTINGS_KEY)
    if found is not None:
        return found
    created = PushSettings()
    try:
        await created.insert()
    except DuplicateKeyError:  # two requests raced
        return await PushSettings.find_one(PushSettings.key == SETTINGS_KEY) or created
    return created


async def change_settings(
    changes: dict[str, Any], *, admin_id: PydanticObjectId | None
) -> PushSettings:
    doc = await get_settings()
    now = utcnow()
    for kind in KINDS:
        moved = any(
            name in changes and changes[name] != getattr(doc, name)
            for name in (f"{kind}_enabled", f"{kind}_time")
        )
        if moved:
            changes[f"{kind}_changed_at"] = now
    for name, value in changes.items():
        setattr(doc, name, value)
    doc.updated_by = admin_id
    await doc.save()
    logger.info("Phone notification settings changed by {}: {}", admin_id, changes)
    return doc


def enabled_kinds(settings: PushSettings) -> frozenset[Kind]:
    return frozenset(kind for kind in KINDS if getattr(settings, f"{kind}_enabled"))


def due_kinds(settings: PushSettings, zone: str, now: datetime) -> list[tuple[Kind, date]]:
    """What should be going out in this time zone at this moment."""
    tz = ZoneInfo(zone)
    today = now.astimezone(tz).date()
    due = []
    for kind in KINDS:
        if not getattr(settings, f"{kind}_enabled"):
            continue
        hour, minute = map(int, getattr(settings, f"{kind}_time").split(":"))
        at = datetime.combine(today, time(hour, minute), tzinfo=tz).astimezone(UTC)
        changed = getattr(settings, f"{kind}_changed_at")
        # Switching it on at ten must not send this morning's at once.
        if at <= now < at + LATE and (
            changed is None or at >= changed.replace(second=0, microsecond=0)
        ):
            due.append((kind, today))
    return due


def wanted_kinds(user: User | None, enabled: frozenset[Kind]) -> frozenset[Kind]:
    """Those the person has not switched off in the App."""
    if user is None:
        return enabled
    likes = user.notifications
    if not likes.push:
        return frozenset()
    off = set() if likes.daily_horoscope else {"daily"}
    if not likes.remedy_reminders:
        off |= {"tithi", "chart"}
    return enabled - off


# ---------------------------------------------------------------- sending
def _write(
    phones: Sequence[Phone], users: dict[Any, User], settings: PushSettings, kind: Kind, day: date
):
    """The messages of one chunk. Runs in a thread: it is all calculation."""
    enabled = enabled_kinds(settings)
    made: list[tuple[Phone, Message]] = []
    memo: dict[Any, list[Message]] = {}
    for phone in phones:
        user = users.get(phone.user_id) if phone.user_id else None
        if phone.user_id and user is None:  # blocked or gone since
            continue
        kinds = wanted_kinds(user, enabled)
        if kind not in kinds:
            continue
        try:
            person = person_of(user, language=phone.language, zone=phone.zone)
            # Every kind is planned, not just this one: which of them fit in the
            # day's limit has to come out the same at each of the day's times.
            key = (person, kinds)
            if key not in memo:
                memo[key] = plan(
                    person, day, kinds, every_vrat=settings.tithi_all, limit=settings.max_per_day
                )
            made.extend((phone, m) for m in memo[key] if m.kind == kind)
        except Exception as exc:  # noqa: BLE001 - one person's details must not stop the rest
            logger.opt(exception=exc).error(
                "No {} notification could be written for phone {}", kind, phone.id
            )
    return made


async def _claim(
    made: list[tuple[Phone, Message]], day: date, retries: set[str]
) -> list[tuple[Phone, Message]]:
    """Writes each delivery down before it is sent, and returns the ones that are ours."""
    now = utcnow()
    rows = PushDelivery.get_pymongo_collection()
    fresh, ours = [], []
    for phone, message in made:
        key = f"{phone.id}:{day.isoformat()}:{message.kind}"
        if key in retries:
            took = await rows.update_one(
                {"_id": key, "status": "retry"},
                {"$set": {"status": "sending"}, "$inc": {"attempts": 1}},
            )
            if took.modified_count:
                ours.append((phone, message))
            continue
        fresh.append(
            {
                "_id": key,
                "device_id": phone.id,
                "user_id": phone.user_id,
                "day": day.isoformat(),
                "kind": message.kind,
                "topic": message.topic,
                "status": "sending",
                "attempts": 1,
                "error": None,
                "created_at": now,
                "expires_at": now + timedelta(days=KEEP_DAYS),
            }
        )
    if fresh:
        lost: set[str] = set()
        try:
            await rows.insert_many(fresh, ordered=False)
        except BulkWriteError as exc:
            errors = exc.details.get("writeErrors", [])
            if any(e.get("code") != 11000 for e in errors):
                raise
            lost = {fresh[e["index"]]["_id"] for e in errors}  # another server has those
        mine = {row["_id"] for row in fresh} - lost
        ours += [(p, m) for p, m in made if f"{p.id}:{day.isoformat()}:{m.kind}" in mine]
    return ours


async def _settle(
    ours: list[tuple[Phone, Message]], results: list[sender.Result], day: date
) -> bool:
    """Records how each went. Returns whether any should be tried again."""
    rows = PushDelivery.get_pymongo_collection()
    groups: dict[tuple[str, str | None], list[str]] = {}
    dead: list[PydanticObjectId] = []
    for (phone, message), result in zip(ours, results, strict=True):
        key = f"{phone.id}:{day.isoformat()}:{message.kind}"
        status: str = "failed" if result.outcome == "dead" else result.outcome
        groups.setdefault((status, result.error), []).append(key)
        if result.outcome == "dead":
            dead.append(phone.id)
    for (status, error), keys in groups.items():
        await rows.update_many({"_id": {"$in": keys}}, {"$set": {"status": status, "error": error}})
    if dead:  # the App was removed from those phones
        await PushDevice.get_pymongo_collection().delete_many({"_id": {"$in": dead}})
    if groups and all(r.outcome in ("failed", "retry") for r in results):
        logger.error("No phone notification went through: {}", next(iter(groups))[1])
    await rows.update_many(
        {"_id": {"$in": [k for (s, _), keys in groups.items() if s == "retry" for k in keys]},
         "attempts": {"$gte": MAX_ATTEMPTS}},
        {"$set": {"status": "failed"}},
    )  # fmt: skip
    return any(status == "retry" for status, _ in groups)


async def _users(ids: set[PydanticObjectId]) -> dict[Any, User]:
    if not ids:
        return {}
    found = await User.find(In(User.id, list(ids)), User.status == AccountStatus.ACTIVE).to_list()
    return {user.id: user for user in found}


async def run(settings: PushSettings, zone: str, kind: Kind, day: date) -> bool:
    """Sends one kind to every phone in one time zone. True when all is finished."""
    finished, last = True, None
    sent = 0
    while True:
        query: dict[str, Any] = {"provider": "fcm", "timezone": zone}
        if last is not None:
            query["_id"] = {"$gt": last}
        found = (
            await PushDevice.get_pymongo_collection()
            .find(query)
            .sort("_id", 1)
            .limit(CHUNK)
            .to_list()
        )
        if not found:
            break
        last = found[-1]["_id"]
        phones = [
            Phone(
                row["_id"], row["token"], row.get("user_id"), row.get("language"), known_zone(zone)
            )
            for row in found
        ]
        keys = {f"{phone.id}:{day.isoformat()}:{kind}": phone for phone in phones}
        known = {
            row["_id"]: row["status"]
            async for row in PushDelivery.get_pymongo_collection().find(
                {"_id": {"$in": list(keys)}}, {"status": 1}
            )
        }
        waiting = [phone for key, phone in keys.items() if known.get(key, "retry") == "retry"]
        if not waiting:
            continue
        users = await _users({phone.user_id for phone in waiting if phone.user_id})
        made = await asyncio.to_thread(_write, waiting, users, settings, kind, day)
        ours = await _claim(made, day, {key for key, status in known.items() if status == "retry"})
        if not ours:
            continue
        results = await sender.send([(phone.token, message) for phone, message in ours])
        sent += sum(result.outcome == "sent" for result in results)
        finished = not await _settle(ours, results, day) and finished
    if sent:
        logger.info("Sent the {} notification of {} to {} phone(s) in {}.", kind, day, sent, zone)
    return finished


async def tick(now: datetime | None = None) -> None:
    now = now or utcnow()
    if not sender.is_ready():
        return
    settings = await get_settings()
    if not enabled_kinds(settings):
        return
    _done.difference_update({key for key in _done if key[2] < (now - timedelta(days=2)).date()})
    for zone in await PushDevice.get_pymongo_collection().distinct("timezone", {"provider": "fcm"}):
        for kind, day in due_kinds(settings, known_zone(zone), now):
            if (zone, kind, day) not in _done and await run(settings, zone, kind, day):
                _done.add((zone, kind, day))


async def scheduler_loop() -> None:
    adopted = False
    while True:
        try:
            if not adopted:
                await adopt_old_tokens()
                adopted = True
            await tick()
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - never let the loop die
            logger.warning("Phone notifications will be tried again shortly: {!r}", exc)
        await asyncio.sleep(TICK_SECONDS)
