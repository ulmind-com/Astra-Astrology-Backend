"""What the admin sees and tries out on the Notifications page."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import date, timedelta
from typing import Any, cast
from uuid import uuid4
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId
from beanie.operators import In

from app.core.exceptions import BadRequestError, NotFoundError
from app.models.base import utcnow
from app.models.push import Kind, PushBroadcast, PushDelivery, PushDevice, PushSettings
from app.models.user import User
from app.schemas.push import (
    PushAudience,
    PushBroadcastOut,
    PushKindSettings,
    PushMessageTestInput,
    PushOverview,
    PushPage,
    PushPreviewInput,
    PushPreviewItem,
    PushPreviewOut,
    PushRun,
    PushSettingsOut,
    PushTestInput,
    PushTestOut,
    PushText,
    PushWords,
)
from app.services.push import broadcast, sender
from app.services.push.devices import LANGUAGES
from app.services.push.messages import KINDS, Message, plan, sign_name
from app.services.push.person import Lang, Person, person_of
from app.services.push.schedule import get_settings

#: How far ahead a preview looks for the next holy day or chart event.
LOOK_AHEAD = 45
RUN_DAYS = 14
MESSAGES_SHOWN = 20


def settings_out(doc: PushSettings) -> PushSettingsOut:
    return PushSettingsOut(
        **{
            kind: PushKindSettings(
                enabled=getattr(doc, f"{kind}_enabled"), time=getattr(doc, f"{kind}_time")
            )
            for kind in KINDS
        },
        tithi_all=doc.tithi_all,
        max_per_day=doc.max_per_day,
        updated_at=doc.updated_at,
    )


async def overview() -> PushOverview:
    settings, audience, runs, messages = await asyncio.gather(
        get_settings(), _audience(), _runs(), _messages()
    )
    return PushOverview(
        ready=sender.is_ready(),
        settings=settings_out(settings),
        audience=audience,
        runs=runs,
        messages=messages,
    )


async def _messages() -> list[PushBroadcastOut]:
    found = await PushBroadcast.find_all().sort("-_id").limit(MESSAGES_SHOWN).to_list()
    admins = {doc.created_by for doc in found if doc.created_by}
    names = {user.id: user.full_name for user in await User.find(In(User.id, admins)).to_list()}
    return [message_out(doc, names.get(doc.created_by)) for doc in found]


def message_out(doc: PushBroadcast, by: str | None = None) -> PushBroadcastOut:
    return PushBroadcastOut(
        id=str(doc.id),
        text={lang: PushWords(**words) for lang, words in doc.text.items()},
        page=cast(PushPage, doc.page),
        status=doc.status,
        sent=doc.sent,
        failed=doc.failed,
        by=by,
        created_at=doc.created_at,
    )


async def _audience() -> PushAudience:
    phones = PushDevice.get_pymongo_collection()
    total, guests, iphones, ids = await asyncio.gather(
        phones.count_documents({"provider": "fcm"}),
        phones.count_documents({"provider": "fcm", "user_id": None}),
        phones.count_documents({"provider": {"$ne": "fcm"}}),
        phones.distinct("user_id", {"provider": "fcm", "user_id": {"$ne": None}}),
    )
    people = User.get_pymongo_collection()
    mine: dict[str, Any] = {"_id": {"$in": ids}, "status": "active"}
    dated = {**mine, "birth.date_of_birth": {"$ne": None}}
    active, with_sign, with_chart, off = await asyncio.gather(
        people.count_documents(mine),
        people.count_documents(dated),
        people.count_documents(
            {**dated, "birth.is_time_known": True, "birth.time_of_birth": {"$nin": [None, ""]}}
        ),
        people.count_documents({**mine, "notifications.push": False}),
    )
    unreached = await people.distinct(
        "_id",
        {
            "_id": {"$in": ids},
            "$or": [{"status": {"$ne": "active"}}, {"notifications.push": False}],
        },
    )
    quiet = await phones.count_documents({"provider": "fcm", "user_id": {"$in": unreached}})
    return PushAudience(
        phones=total,
        guests=guests,
        people=active,
        with_sign=with_sign,
        with_chart=with_chart,
        switched_off=off,
        reach=total - quiet,
        iphones_waiting=iphones,
    )


async def _runs() -> list[PushRun]:
    since = (utcnow() - timedelta(days=RUN_DAYS)).date().isoformat()
    rows = PushDelivery.get_pymongo_collection().aggregate(
        [
            {"$match": {"day": {"$gte": since}, "kind": {"$in": list(KINDS)}}},
            {"$group": {"_id": ["$day", "$kind", "$status"], "n": {"$sum": 1}}},
        ]
    )
    found: dict[tuple[str, str], dict[str, int]] = {}
    async for row in await rows:
        day, kind, status = row["_id"]
        found.setdefault((day, kind), {})[status] = row["n"]
    return [
        PushRun(
            day=date.fromisoformat(day),
            kind=cast(Kind, kind),
            sent=counts.get("sent", 0),
            failed=counts.get("failed", 0),
            waiting=counts.get("retry", 0) + counts.get("sending", 0),
        )
        for (day, kind), counts in sorted(found.items(), reverse=True)
    ]


# ------------------------------------------------------------ preview, test
async def _account(email: str) -> User:
    user = await User.find_one(User.email == email.strip().lower())
    if user is None:
        raise NotFoundError("No account uses this email.", error_code="user_not_found")
    return user


def _next(person: Person, kind: Kind, day: date, every: bool) -> tuple[date, Message] | None:
    """That day's message of a kind, or the next day's that has one."""
    for ahead in range(1 if kind == "daily" else LOOK_AHEAD + 1):
        on = day + timedelta(days=ahead)
        if found := plan(person, on, {kind}, every_vrat=every):
            return on, found[0]
    return None


def _preview(person: Person, day: date, every: bool) -> list[PushPreviewItem]:
    items = []
    for kind in KINDS:
        found = _next(person, kind, day, every)
        text = {}
        if found:
            for lang in LANGUAGES:
                message = plan(
                    replace(person, language=cast(Lang, lang)), found[0], {kind}, every_vrat=every
                )[0]
                text[lang] = PushText(title=message.title, body=message.body)
        items.append(PushPreviewItem(kind=kind, day=found[0] if found else None, text=text))
    return items


async def preview(payload: PushPreviewInput) -> PushPreviewOut:
    settings = await get_settings()
    name = None
    if payload.email:
        user = await _account(payload.email)
        name, phone = user.full_name, await _newest_phone(user.id)
        person = await asyncio.to_thread(person_of, user, zone=phone["timezone"] if phone else None)
    else:
        person = Person(sign=payload.sign, signed_in=True, has_birth_date=True, place=(22.6, 88.4))
    day = payload.day or utcnow().astimezone(ZoneInfo(person.zone)).date()
    items = await asyncio.to_thread(_preview, person, day, settings.tithi_all)
    return PushPreviewOut(
        name=name, sign=None if person.sign is None else sign_name(person.sign, "en"), items=items
    )


async def _newest_phone(user_id: PydanticObjectId | None) -> dict[str, Any] | None:
    return await PushDevice.get_pymongo_collection().find_one(
        {"user_id": user_id}, sort=[("last_seen_at", -1)]
    )


async def send_test(payload: PushTestInput) -> PushTestOut:
    """Sends one now, to one account's own phones. Not counted in the day's limit."""
    user, phones = await _phones_of(payload.email)
    settings = await get_settings()

    def write() -> list[Message]:
        made = []
        for phone in phones:
            person = person_of(user, language=phone.language, zone=phone.timezone)
            today = utcnow().astimezone(ZoneInfo(person.zone)).date()
            if found := _next(person, payload.kind, today, settings.tithi_all):
                made.append(found[1])
        return made

    messages = await asyncio.to_thread(write)
    if len(messages) != len(phones):
        raise BadRequestError(
            "This account has nothing of this kind in the coming weeks. Add its birth details.",
            error_code="nothing_to_send",
        )
    return await _try(phones, messages)


async def send_message_test(payload: PushMessageTestInput) -> PushTestOut:
    """Sends an admin's message to one account's own phones only."""
    user, phones = await _phones_of(payload.email)
    text, topic = broadcast.plain(payload), f"test-{uuid4().hex[:12]}"
    return await _try(
        phones,
        [
            broadcast.message_for(text, payload.page, topic, phone.language or user.language)
            for phone in phones
        ],
    )


async def _phones_of(email: str) -> tuple[User, list[PushDevice]]:
    if not sender.is_ready():
        raise BadRequestError("Firebase is not set up on this server.", error_code="push_not_ready")
    user = await _account(email)
    phones = (
        await PushDevice.find(PushDevice.user_id == user.id, In(PushDevice.provider, ["fcm"]))
        .sort("-last_seen_at")
        .to_list()
    )
    if not phones:
        raise BadRequestError(
            "No Android phone is signed in to the App with this account, or notifications are "
            "not allowed on it.",
            error_code="no_phone",
        )
    return user, phones


async def _try(phones: list[PushDevice], messages: list[Message]) -> PushTestOut:
    results = await sender.send(
        [(phone.token, message) for phone, message in zip(phones, messages, strict=True)]
    )
    gone = [p.id for p, r in zip(phones, results, strict=True) if r.outcome == "dead"]
    if gone:
        await PushDevice.find(In(PushDevice.id, gone)).delete()
    return PushTestOut(
        phones=len(phones),
        sent=sum(r.outcome == "sent" for r in results),
        title=messages[0].title,
        body=messages[0].body,
        error=next((r.error for r in results if r.error), None),
    )
