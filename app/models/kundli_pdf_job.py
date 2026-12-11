"""Background Kundli PDF jobs and the finished files.

A job records who asked for which report and where it stands. The PDF bytes
live in a separate collection so polling a job never loads the file. Both
expire on their own (`expires_at`, TTL index).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pymongo
from beanie import Document
from pydantic import Field


class KundliPdfJob(Document):
    job_id: str
    job_key: str  # same user + same birth details + same options -> same key
    kind: str = "kundli"  # kundli | lal_kitab
    user_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    language: str = "en"
    filename: str = "DivinLink_Kundli.pdf"
    status: str = "queued"  # queued | running | done | failed
    active: bool = True  # true while queued or running; one active job per key
    coins_required: int = 0
    coins_charged: int = 0
    balance_after: int | None = None
    attempts: int = 0
    error: str | None = None
    error_code: str | None = None
    size_bytes: int = 0
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    expires_at: datetime

    class Settings:
        name = "kundli_pdf_jobs"
        indexes = [
            pymongo.IndexModel([("job_id", pymongo.ASCENDING)], unique=True),
            # At most one queued/running job per key, across every API instance.
            pymongo.IndexModel(
                [("job_key", pymongo.ASCENDING)],
                unique=True,
                partialFilterExpression={"active": True},
                name="one_active_job_per_key",
            ),
            pymongo.IndexModel([("user_id", pymongo.ASCENDING), ("job_key", pymongo.ASCENDING)]),
            pymongo.IndexModel([("status", pymongo.ASCENDING), ("created_at", pymongo.ASCENDING)]),
            pymongo.IndexModel([("expires_at", pymongo.ASCENDING)], expireAfterSeconds=0),
        ]


class KundliPdfFile(Document):
    job_id: str
    data: bytes
    expires_at: datetime

    class Settings:
        name = "kundli_pdf_files"
        indexes = [
            pymongo.IndexModel([("job_id", pymongo.ASCENDING)], unique=True),
            pymongo.IndexModel([("expires_at", pymongo.ASCENDING)], expireAfterSeconds=0),
        ]
