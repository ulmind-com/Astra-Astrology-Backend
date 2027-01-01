"""Which phones can be notified, and whose they are."""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId
from loguru import logger
from pymongo.errors import DuplicateKeyError

from app.models.base import utcnow
from app.models.push import Provider, PushDevice
from app.models.user import User

HOME_ZONE = "Asia/Kolkata"
LANGUAGES = ("en", "bn", "hi")
#: One person's phones. More than this is old tokens; the longest unseen go first.
MAX_PER_USER = 10

_APNS = re.compile(r"^[0-9a-fA-F]{64,200}$")


def provider_of(token: str, platform: str | None) -> Provider:
    if token.startswith(("ExponentPushToken[", "ExpoPushToken[")):
        return "expo"
    if (platform or "").lower() == "ios" or _APNS.match(token):
        return "apns"
    return "fcm"


def known_zone(name: str | None) -> str:
    """The zone's name if the server knows it, else India's."""
    if not name:
        return HOME_ZONE
    try:
        ZoneInfo(name)
    except (KeyError, ValueError, OSError):  # unknown, malformed, or a folder
        return HOME_ZONE
    return name


async def register(
    token: str,
    *,
    user_id: PydanticObjectId | None,
    platform: str | None = None,
    language: str | None = None,
    timezone: str | None = None,
) -> None:
    """Remembers a phone, or moves it to whoever is using it now.

    `user_id` None means nobody is signed in on it. That has to take it away
    from its last owner, whose horoscope must not reach the next person.
    """
    token = token.strip()
    if not token:
        return
    now = utcnow()
    provider = provider_of(token, platform)
    changes: dict[str, object] = {
        "user_id": user_id,
        "provider": provider,
        "platform": "ios" if provider == "apns" or platform == "ios" else "android",
        "last_seen_at": now,
        "updated_at": now,
    }
    fresh: dict[str, object] = {"created_at": now}
    # Builds from before these were sent leave them as they are.
    if language in LANGUAGES:
        changes["language"] = language
    else:
        fresh["language"] = None
    if timezone:
        changes["timezone"] = known_zone(timezone)
    else:
        fresh["timezone"] = HOME_ZONE

    phones = PushDevice.get_pymongo_collection()
    for attempt in (1, 2):
        try:
            await phones.update_one(
                {"token": token}, {"$set": changes, "$setOnInsert": fresh}, upsert=True
            )
            break
        except DuplicateKeyError:  # the same phone asked twice at once; the row is there now
            if attempt == 2:
                raise
    if user_id is not None:
        await _keep_latest(user_id)


async def _keep_latest(user_id: PydanticObjectId) -> None:
    phones = PushDevice.get_pymongo_collection()
    extra = (
        phones.find({"user_id": user_id}, {"_id": 1}).sort("last_seen_at", -1).skip(MAX_PER_USER)
    )
    if old := [row["_id"] async for row in extra]:
        await phones.delete_many({"_id": {"$in": old}})


async def forget(token: str, *, user_id: PydanticObjectId | None = None) -> None:
    """Stops notifying a phone. With `user_id`, only if it is that person's."""
    query: dict[str, object] = {"token": token.strip()}
    if user_id is not None:
        query["user_id"] = user_id
    await PushDevice.get_pymongo_collection().delete_one(query)


async def adopt_old_tokens() -> int:
    """Moves the tokens once kept on the account into their own collection.

    Each account is emptied as it is moved, so a phone that later changes hands
    is never handed back by the next restart.
    """
    users = User.get_pymongo_collection()
    moved = 0
    async for row in users.find(
        {"device_tokens.0": {"$exists": True}}, {"device_tokens": 1, "last_login_at": 1}
    ):
        tokens = [t for t in row["device_tokens"] if isinstance(t, str) and t.strip()]
        seen: datetime = row.get("last_login_at") or utcnow()
        for token in tokens:
            provider = provider_of(token, None)
            await PushDevice.get_pymongo_collection().update_one(
                {"token": token.strip()},
                {
                    "$setOnInsert": {
                        "user_id": row["_id"],
                        "provider": provider,
                        "platform": "ios" if provider == "apns" else "android",
                        "language": None,
                        "timezone": HOME_ZONE,
                        "last_seen_at": seen,
                        "created_at": utcnow(),
                        "updated_at": utcnow(),
                    }
                },
                upsert=True,
            )
            moved += 1
        # Only what was just moved: one that arrived meanwhile stays for next time.
        await users.update_one(
            {"_id": row["_id"]}, {"$pullAll": {"device_tokens": row["device_tokens"]}}
        )
    if moved:
        logger.info("Moved {} phone token(s) out of the accounts.", moved)
    return moved
