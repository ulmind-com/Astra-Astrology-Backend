"""Messages an admin writes, sent to every phone with the App.

The admin's request only writes the message down; the scheduler sends it. So a
restart halfway carries on where it stopped, and a closed browser stops nothing.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

from beanie import PydanticObjectId
from loguru import logger
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import BadRequestError
from app.models.base import utcnow
from app.models.push import PushBroadcast, PushDelivery
from app.schemas.push import PushBroadcastInput, PushMessageInput, PushPage
from app.services.push import deliver, sender
from app.services.push.messages import Message

#: What a tap opens. The App has the same list, and ignores anything else.
#: "app" only opens the App.
PAGES: dict[PushPage, str] = {
    "app": "",
    "horoscope": "/tools/horoscope",
    "panchang": "/tools/panchang",
    "festivals": "/tools/festivals",
    "kundli": "/tools/kundli",
    "matching": "/tools/matching",
    "numerology": "/tools/numerology",
    "vastu": "/tools/vastu",
    "astrologers": "/astrologers",
    "ai_astrologer": "/ai-astrologer",
    "purohits": "/purohits",
    "reports": "/reports",
    "shop": "/shop",
    "courses": "/courses",
    "wallet": "/wallet",
}
#: Whose words to use when a phone's own language was not written.
FALLBACK = ("en", "hi", "bn")
#: After this long without finishing, the news is old: it is closed as it stands.
GIVE_UP = timedelta(hours=24)

#: Set when there is a message to send. Remade by the scheduler when it starts.
wake = asyncio.Event()


def words_for(text: dict[str, dict[str, str]], language: str | None) -> dict[str, str]:
    for lang in (language, *FALLBACK):
        if lang and lang in text:
            return text[lang]
    raise ValueError("A message needs words in at least one language.")


def message_for(
    text: dict[str, dict[str, str]], page: str, topic: str, language: str | None
) -> Message:
    words = words_for(text, language)
    return Message(
        kind="custom",
        topic=topic,
        title=words["title"],
        body=words["body"],
        url=PAGES.get(page, ""),  # type: ignore[call-overload]
        rank=0,
    )


def plain(payload: PushMessageInput) -> dict[str, dict[str, str]]:
    return {lang: words.model_dump() for lang, words in payload.text.items()}


async def create(
    payload: PushBroadcastInput, *, admin_id: PydanticObjectId | None
) -> PushBroadcast:
    """Stores a message and wakes the scheduler. Asked twice, it is stored once."""
    if not sender.is_ready():
        raise BadRequestError("Firebase is not set up on this server.", error_code="push_not_ready")
    request_id = str(payload.request_id)
    doc = PushBroadcast(
        request_id=request_id, text=plain(payload), page=payload.page, created_by=admin_id
    )
    try:
        await doc.insert()
    except DuplicateKeyError:
        found = await PushBroadcast.find_one(PushBroadcast.request_id == request_id)
        if found is None:
            raise
        return found
    logger.info("Admin {} is sending message {} to every phone.", admin_id, doc.id)
    wake.set()
    return doc


async def send_waiting(now: datetime | None = None) -> None:
    """Sends every message not finished yet, oldest first."""
    now = now or utcnow()
    for doc in await PushBroadcast.find(PushBroadcast.status == "sending").sort("_id").to_list():
        try:
            finished = await _run(doc)
        except Exception as exc:  # noqa: BLE001 - the next message still goes out
            logger.warning("Message {} will be tried again shortly: {!r}", doc.id, exc)
            finished = False
        if not finished and now - _utc(doc.created_at) < GIVE_UP:
            await _count(doc, done=False)
            continue
        await _count(doc, done=True)
        logger.info("Message {} reached {} phone(s); {} failed.", doc.id, doc.sent, doc.failed)


def _utc(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


async def _run(doc: PushBroadcast) -> bool:
    """One pass over the phones. True when none is left to try again."""
    topic, day = str(doc.id), _utc(doc.created_at).date()
    finished, last = True, None
    # Not the phones that arrive after it was sent: that would be endless.
    while found := await deliver.phones_after(last, {"created_at": {"$lte": doc.created_at}}):
        last = found[-1]["_id"]
        keys = {f"{topic}:{phone.id}": phone for phone in map(deliver.phone_of, found)}
        known = await deliver.statuses(list(keys))
        waiting = [phone for key, phone in keys.items() if known.get(key, "retry") == "retry"]
        users = await deliver.users_of({phone.user_id for phone in waiting if phone.user_id})
        made = []
        for phone in waiting:
            user = users.get(phone.user_id) if phone.user_id else None
            if phone.user_id and (user is None or not user.notifications.push):
                continue  # blocked, gone, or switched off in the App
            language = phone.language or (user.language if user else None)
            made.append((phone, message_for(doc.text, doc.page, topic, language)))
        if not made:
            continue
        retries = {key for key, status in known.items() if status == "retry"}
        ours = await deliver.claim(made, day, retries)
        if not ours:
            continue
        results = await sender.send([(phone.token, message) for phone, message in ours])
        finished = not await deliver.settle(ours, results, day) and finished
        await _count(doc, done=False)
    return finished


async def _count(doc: PushBroadcast, *, done: bool) -> None:
    """Keeps the result on the message itself: the rows per phone go after a month."""
    topic = str(doc.id)
    rows = await PushDelivery.get_pymongo_collection().aggregate(
        [
            {"$match": {"_id": {"$gte": f"{topic}:", "$lt": f"{topic};"}}},
            {"$group": {"_id": "$status", "n": {"$sum": 1}}},
        ]
    )
    counts = {row["_id"]: row["n"] async for row in rows}
    doc.sent = counts.pop("sent", 0)
    # At the end, one cut off by a restart has no answer and never will.
    doc.failed = sum(counts.values()) if done else counts.get("failed", 0)
    changes: dict[str, Any] = {"sent": doc.sent, "failed": doc.failed, "updated_at": utcnow()}
    if done:
        doc.status, doc.finished_at = "done", utcnow()
        changes |= {"status": doc.status, "finished_at": doc.finished_at}
    await PushBroadcast.get_pymongo_collection().update_one({"_id": doc.id}, {"$set": changes})
