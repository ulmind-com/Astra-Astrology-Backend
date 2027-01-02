"""Phone notifications: registering a phone, and the admin's page."""

import re
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.push import Kind

Language = Literal["en", "bn", "hi"]
#: The pages of the App a message may open.
PushPage = Literal[
    "app",
    "horoscope",
    "panchang",
    "festivals",
    "kundli",
    "matching",
    "numerology",
    "vastu",
    "astrologers",
    "ai_astrologer",
    "purohits",
    "reports",
    "shop",
    "courses",
    "wallet",
]

CLOCK = r"^([01]\d|2[0-3]):[0-5]\d$"


class PushDeviceInput(BaseModel):
    """Sent by the App whenever it opens, signed in or not."""

    # Firebase, Apple and Expo tokens are all made of these characters.
    token: str = Field(min_length=20, max_length=500, pattern=r"^[A-Za-z0-9_:\-\[\]]+$")
    platform: Literal["android", "ios"]
    language: Literal["en", "bn", "hi"] | None = None
    timezone: str | None = Field(default=None, max_length=64)


class PushKindSettings(BaseModel):
    enabled: bool
    time: str


class PushSettingsOut(BaseModel):
    daily: PushKindSettings
    tithi: PushKindSettings
    chart: PushKindSettings
    tithi_all: bool
    max_per_day: int
    updated_at: datetime | None = None


class PushSettingsPatch(BaseModel):
    """A field left out stays as it is."""

    daily_enabled: bool | None = None
    daily_time: str | None = Field(default=None, pattern=CLOCK)
    tithi_enabled: bool | None = None
    tithi_time: str | None = Field(default=None, pattern=CLOCK)
    tithi_all: bool | None = None
    chart_enabled: bool | None = None
    chart_time: str | None = Field(default=None, pattern=CLOCK)
    max_per_day: int | None = Field(default=None, ge=1, le=3)


class PushAudience(BaseModel):
    """Who can be reached. Android only, until Apple's key is set up."""

    phones: int
    guests: int
    people: int
    # Of those people: how many get their own sign, and how many their own chart.
    with_sign: int
    with_chart: int
    switched_off: int
    # Phones an admin's message goes to: all but those of people who switched it off.
    reach: int
    iphones_waiting: int


class PushRun(BaseModel):
    day: date
    kind: Kind
    sent: int
    failed: int
    waiting: int


class PushWords(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    body: str = Field(min_length=1, max_length=500)

    @field_validator("title", mode="before")
    @classmethod
    def _one_line(cls, value: object) -> object:
        return " ".join(value.split()) if isinstance(value, str) else value

    @field_validator("body", mode="before")
    @classmethod
    def _tidy(cls, value: object) -> object:
        """Lines are kept; spaces at their ends and rows of empty lines are not."""
        if not isinstance(value, str):
            return value
        lines = "\n".join(" ".join(line.split()) for line in value.splitlines())
        return re.sub(r"\n{3,}", "\n\n", lines).strip()


class PushMessageInput(BaseModel):
    """What an admin wrote. One language is enough: the others get that one."""

    text: dict[Language, PushWords] = Field(min_length=1)
    page: PushPage = "app"


class PushBroadcastInput(PushMessageInput):
    request_id: UUID


class PushMessageTestInput(PushMessageInput):
    email: EmailStr


class PushBroadcastOut(BaseModel):
    id: str
    text: dict[str, PushWords]
    page: PushPage
    status: Literal["sending", "done"]
    sent: int
    failed: int
    by: str | None = None
    created_at: datetime


class PushOverview(BaseModel):
    ready: bool
    settings: PushSettingsOut
    audience: PushAudience
    runs: list[PushRun]
    # Written by an admin, newest first.
    messages: list[PushBroadcastOut]


class PushPreviewInput(BaseModel):
    """For one account by email, or for anyone of a sign. Nothing is sent."""

    email: EmailStr | None = None
    sign: int = Field(default=0, ge=0, le=11)
    day: date | None = None


class PushText(BaseModel):
    title: str
    body: str


class PushPreviewItem(BaseModel):
    kind: Kind
    # The day asked about, or the next one that has something to say.
    day: date | None
    text: dict[str, PushText]


class PushPreviewOut(BaseModel):
    name: str | None = None
    sign: str | None = None
    items: list[PushPreviewItem]


class PushTestInput(BaseModel):
    email: EmailStr
    kind: Kind


class PushTestOut(BaseModel):
    phones: int
    sent: int
    title: str
    body: str
    error: str | None = None
