"""Phone notifications: the phones, what was sent to them, and the admin's choices."""

from datetime import datetime
from typing import Literal

import pymongo
from beanie import Document, PydanticObjectId
from pydantic import Field

from app.models.base import TimestampedDocument

SETTINGS_KEY = "push"

Kind = Literal["daily", "tithi", "chart"]
#: The same, and what an admin writes.
AnyKind = Literal["daily", "tithi", "chart", "custom"]
#: Which service a phone's token belongs to. Only "fcm" (Android) can be sent to
#: today; iPhones are kept so they start working once Apple's key is set up.
Provider = Literal["fcm", "apns", "expo"]


class PushDevice(TimestampedDocument):
    """One phone with the App. A phone belongs to one person at a time, or to nobody."""

    token: str
    provider: Provider = "fcm"
    platform: str = "android"
    user_id: PydanticObjectId | None = None
    # None until a build that sends it: the account's language is used instead.
    language: str | None = None
    timezone: str = "Asia/Kolkata"
    last_seen_at: datetime

    class Settings(TimestampedDocument.Settings):
        name = "push_devices"
        indexes = [
            pymongo.IndexModel([("token", pymongo.ASCENDING)], unique=True),
            pymongo.IndexModel([("user_id", pymongo.ASCENDING)]),
            pymongo.IndexModel([("provider", pymongo.ASCENDING), ("timezone", pymongo.ASCENDING)]),
        ]


class PushDelivery(Document):
    """One kind of notification, to one phone, on one day; or one admin's message to it.

    The id is made of those, so a second copy cannot be stored, and
    nothing is sent before its row is: that is what rules out duplicates after a
    restart. The wording is not kept.
    """

    # "<device id>:<date>:<kind>", or "<broadcast id>:<device id>"
    id: str  # type: ignore[assignment]
    device_id: PydanticObjectId
    user_id: PydanticObjectId | None = None
    day: str  # the phone's own date, YYYY-MM-DD
    kind: AnyKind
    topic: str = ""  # what it was about, e.g. "festival" or "dasha"
    status: Literal["sending", "sent", "retry", "failed"] = "sending"
    attempts: int = 1
    error: str | None = None
    created_at: datetime
    expires_at: datetime

    class Settings:
        name = "push_deliveries"
        indexes = [
            pymongo.IndexModel([("day", pymongo.ASCENDING), ("kind", pymongo.ASCENDING)]),
            pymongo.IndexModel([("expires_at", pymongo.ASCENDING)], expireAfterSeconds=0),
        ]


class PushSettings(TimestampedDocument):
    """A singleton. Everything starts off: an admin decides when people hear from us."""

    key: str = SETTINGS_KEY

    daily_enabled: bool = False
    daily_time: str = "08:30"
    daily_changed_at: datetime | None = None

    tithi_enabled: bool = False
    tithi_time: str = "07:00"
    tithi_changed_at: datetime | None = None
    # Off: festivals, Ekadashi, Purnima, Amavasya, Sankranti and eclipses.
    # On: monthly vrats and Pradosh as well.
    tithi_all: bool = False

    chart_enabled: bool = False
    chart_time: str = "11:00"
    chart_changed_at: datetime | None = None

    max_per_day: int = Field(default=2, ge=1, le=3)
    updated_by: PydanticObjectId | None = None

    class Settings(TimestampedDocument.Settings):
        name = "push_settings"
        indexes = [pymongo.IndexModel([("key", pymongo.ASCENDING)], unique=True)]


class PushBroadcast(TimestampedDocument):
    """A message an admin wrote, for every phone with the App."""

    # Made by the page that sends it, so that a second click is the same message.
    request_id: str
    # Language -> {"title", "body"}. Someone whose language is missing gets another.
    text: dict[str, dict[str, str]]
    page: str = "app"
    status: Literal["sending", "done"] = "sending"
    sent: int = 0
    failed: int = 0
    created_by: PydanticObjectId | None = None
    finished_at: datetime | None = None

    class Settings(TimestampedDocument.Settings):
        name = "push_broadcasts"
        indexes = [
            pymongo.IndexModel([("request_id", pymongo.ASCENDING)], unique=True),
            pymongo.IndexModel([("status", pymongo.ASCENDING)]),
            pymongo.IndexModel([("created_at", pymongo.DESCENDING)]),
        ]
