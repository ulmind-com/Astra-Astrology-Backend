"""How many people were on the website and the App, hour by hour."""

from datetime import datetime

import pymongo
from beanie import Document


class LiveUsageHour(Document):
    """The busiest moment of one hour (India time)."""

    hour: datetime  # the hour's start, in UTC
    peak_total: int = 0
    peak_website: int = 0
    peak_app: int = 0
    peak_at: datetime | None = None  # when peak_total was reached
    expires_at: datetime

    class Settings:
        name = "live_usage_hours"
        indexes = [
            pymongo.IndexModel([("hour", pymongo.ASCENDING)], unique=True),
            pymongo.IndexModel([("expires_at", pymongo.ASCENDING)], expireAfterSeconds=0),
        ]
