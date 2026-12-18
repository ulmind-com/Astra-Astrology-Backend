"""Beanie document model for saved Tarot reading journal entries."""

from typing import Any

import pymongo
from beanie import PydanticObjectId
from pydantic import Field

from app.models.base import TimestampedDocument


class TarotReading(TimestampedDocument):
    """Stores a user's Tarot reading so they can revisit past spreads in their journal."""

    user_id: PydanticObjectId
    draw_id: str
    spread_id: str
    spread_name: str
    category: str = "general"
    language: str = "en"
    question: str | None = Field(default=None, max_length=500)
    user_moon_sign: str | None = None
    active_dasha_lord: str | None = None
    favorable_score: int | None = None
    divine_verdict: str | None = None
    predicted_timeframe: str | None = None
    auspicious_day: str | None = None
    auspicious_color: str | None = None
    cards_summary: list[dict[str, Any]] = Field(default_factory=list)
    karmic_synthesis: str = ""
    reading_payload: dict[str, Any] = Field(default_factory=dict)

    class Settings:
        name = "tarot_readings"
        indexes = [
            pymongo.IndexModel(
                [("user_id", pymongo.ASCENDING), ("created_at", pymongo.DESCENDING)],
                name="tarot_reading_user_recent",
            ),
            pymongo.IndexModel(
                [("user_id", pymongo.ASCENDING), ("draw_id", pymongo.ASCENDING)],
                name="tarot_reading_user_draw_id",
            ),
        ]
