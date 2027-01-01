"""The admin's "Live now" panel."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

LiveSource = Literal["website", "android", "ios"]


class LiveCount(BaseModel):
    total: int = 0
    signed_in: int = 0
    guests: int = 0


class LiveAppCount(LiveCount):
    android: int = 0
    ios: int = 0


class LiveUserOut(BaseModel):
    id: str
    name: str
    on: list[LiveSource]
    since: datetime


class LiveHourOut(BaseModel):
    hour: int  # 0-23, India time
    peak_total: int
    peak_website: int
    peak_app: int


class LiveTodayOut(BaseModel):
    peak_total: int = 0
    peak_at: datetime | None = None
    hours: list[LiveHourOut] = []


class LiveUsersOut(BaseModel):
    """Someone on both the website and the App is in both counts, once in `total`."""

    total: int
    signed_in: int
    guests: int
    website: LiveCount
    app: LiveAppCount
    users: list[LiveUserOut]  # the newest arrivals first, at most USERS_SHOWN
    today: LiveTodayOut
    as_of: datetime
