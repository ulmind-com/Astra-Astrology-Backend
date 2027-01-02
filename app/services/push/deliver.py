"""Sends messages to phones, each one written down first so that none goes twice.

Used by the daily notifications and by the messages an admin writes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from beanie import PydanticObjectId
from beanie.operators import In
from loguru import logger
from pymongo.errors import BulkWriteError

from app.models.base import utcnow
from app.models.enums import AccountStatus
from app.models.push import PushDelivery, PushDevice
from app.models.user import User
from app.services.push import sender
from app.services.push.devices import known_zone
from app.services.push.messages import Message

MAX_ATTEMPTS = 3
#: Phones handled at a time.
CHUNK = 100
KEEP_DAYS = 30


@dataclass(frozen=True)
class Phone:
    id: PydanticObjectId
    token: str
    user_id: PydanticObjectId | None
    language: str | None
    zone: str


def phone_of(row: dict[str, Any]) -> Phone:
    return Phone(
        row["_id"],
        row["token"],
        row.get("user_id"),
        row.get("language"),
        known_zone(row.get("timezone")),
    )


def key_of(phone: Phone, day: date, message: Message) -> str:
    """What makes a delivery the same delivery: the id of its row."""
    if message.kind == "custom":
        return f"{message.topic}:{phone.id}"
    return f"{phone.id}:{day.isoformat()}:{message.kind}"


async def phones_after(last: Any, query: dict[str, Any]) -> list[dict[str, Any]]:
    """The next chunk of Android phones, in the order they were first seen."""
    where = {"provider": "fcm", **query}
    if last is not None:
        where["_id"] = {"$gt": last}
    found = PushDevice.get_pymongo_collection().find(where).sort("_id", 1).limit(CHUNK)
    return await found.to_list()


async def statuses(keys: list[str]) -> dict[str, str]:
    rows = PushDelivery.get_pymongo_collection().find({"_id": {"$in": keys}}, {"status": 1})
    return {row["_id"]: row["status"] async for row in rows}


async def claim(
    made: list[tuple[Phone, Message]], day: date, retries: set[str]
) -> list[tuple[Phone, Message]]:
    """Writes each delivery down before it is sent, and returns the ones that are ours."""
    now = utcnow()
    rows = PushDelivery.get_pymongo_collection()
    fresh, ours = [], []
    for phone, message in made:
        key = key_of(phone, day, message)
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
        ours += [(p, m) for p, m in made if key_of(p, day, m) in mine]
    return ours


async def settle(
    ours: list[tuple[Phone, Message]], results: list[sender.Result], day: date
) -> bool:
    """Records how each went. Returns whether any should be tried again."""
    rows = PushDelivery.get_pymongo_collection()
    groups: dict[tuple[str, str | None], list[str]] = {}
    dead: list[PydanticObjectId] = []
    for (phone, message), result in zip(ours, results, strict=True):
        key = key_of(phone, day, message)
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


async def users_of(ids: set[PydanticObjectId]) -> dict[Any, User]:
    if not ids:
        return {}
    found = await User.find(In(User.id, list(ids)), User.status == AccountStatus.ACTIVE).to_list()
    return {user.id: user for user in found}
