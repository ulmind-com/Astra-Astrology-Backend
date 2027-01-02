"""Sends each kind of notification at the admin's time, by the clock of each phone.

A phone in Delhi and one in London both get the 8:30 note at 8:30 in the morning.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId
from loguru import logger
from pymongo.errors import DuplicateKeyError

from app.models.base import utcnow
from app.models.push import SETTINGS_KEY, Kind, PushDevice, PushSettings
from app.models.user import User
from app.services.push import broadcast, deliver, sender
from app.services.push.deliver import Phone
from app.services.push.devices import adopt_old_tokens, known_zone
from app.services.push.messages import KINDS, Message, plan
from app.services.push.person import person_of

TICK_SECONDS = 30
#: A server that was down at the set time still sends, if it is back within this long.
LATE = timedelta(hours=3)

#: (time zone, kind, day) with nobody left to send to. Only saves looking again:
#: the stored rows are what prevent a second copy.
_done: set[tuple[str, Kind, date]] = set()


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


async def run(settings: PushSettings, zone: str, kind: Kind, day: date) -> bool:
    """Sends one kind to every phone in one time zone. True when all is finished."""
    finished, last, sent = True, None, 0
    while found := await deliver.phones_after(last, {"timezone": zone}):
        last = found[-1]["_id"]
        keys = {
            f"{phone.id}:{day.isoformat()}:{kind}": phone for phone in map(deliver.phone_of, found)
        }
        known = await deliver.statuses(list(keys))
        waiting = [phone for key, phone in keys.items() if known.get(key, "retry") == "retry"]
        if not waiting:
            continue
        users = await deliver.users_of({phone.user_id for phone in waiting if phone.user_id})
        made = await asyncio.to_thread(_write, waiting, users, settings, kind, day)
        retries = {key for key, status in known.items() if status == "retry"}
        ours = await deliver.claim(made, day, retries)
        if not ours:
            continue
        results = await sender.send([(phone.token, message) for phone, message in ours])
        sent += sum(result.outcome == "sent" for result in results)
        finished = not await deliver.settle(ours, results, day) and finished
    if sent:
        logger.info("Sent the {} notification of {} to {} phone(s) in {}.", kind, day, sent, zone)
    return finished


async def tick(now: datetime | None = None) -> None:
    now = now or utcnow()
    if not sender.is_ready():
        return
    try:
        await broadcast.send_waiting(now)
    except Exception as exc:  # noqa: BLE001 - the daily ones still go out
        logger.warning("An admin's message will be tried again shortly: {!r}", exc)
    settings = await get_settings()
    if not enabled_kinds(settings):
        return
    _done.difference_update({key for key in _done if key[2] < (now - timedelta(days=2)).date()})
    for zone in await PushDevice.get_pymongo_collection().distinct("timezone", {"provider": "fcm"}):
        for kind, day in due_kinds(settings, known_zone(zone), now):
            if (zone, kind, day) not in _done and await run(settings, zone, kind, day):
                _done.add((zone, kind, day))


async def scheduler_loop() -> None:
    broadcast.wake = asyncio.Event()  # belongs to the loop that waits for it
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
        # An admin's message is not kept waiting for the next round.
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(broadcast.wake.wait(), TICK_SECONDS)
        broadcast.wake.clear()
