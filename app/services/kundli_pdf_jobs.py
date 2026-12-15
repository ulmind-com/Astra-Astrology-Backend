"""Kundli PDF reports, built in the background one at a time.

Why: a PDF takes minutes on a small server, longer than a browser waits, and
building several at once can exhaust its 512 MB. So:

* `submit` checks price and balance (no coins move), then queues a job. Asking
  again for the same report reuses the job that is queued, running or done.
* One PDF is built at a time, in a worker thread, so memory stays bounded.
* Coins are taken only after the PDF exists, once per job (idempotent key).
  A failed or unfinished PDF never costs anything.
* The file is kept for `RETENTION`, so a retry or second download is free.
* Jobs live in MongoDB, so a restart or another instance picks them up.
"""

from __future__ import annotations

import asyncio
import contextlib
import ctypes
import gc
import hashlib
import json
import sys
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from loguru import logger

from app.core.exceptions import (
    AppError,
    BadRequestError,
    NotFoundError,
    ServiceUnavailableError,
    TooManyRequestsError,
)
from app.schemas.astrology import KundliCalculateRequest, LalKitabRequest

FEATURE_ID = "kundli_pdf"
FEATURE_NAME = "Kundli Full PDF Report (DivinLink Horosoft Edition)"
LK_FEATURE_ID = "lal_kitab"
LK_FEATURE_NAME = "Lal Kitab Kundli & Varshphal"

REPORT_KIND = "report"  # a paid Report Store order; see app/services/report_store

RETENTION = timedelta(hours=2)
# A paid report's file waits here until the Report Store has copied it to storage.
REPORT_RETENTION = timedelta(hours=24)
STALE_RUNNING = timedelta(minutes=15)  # a running job not finished by then died with its server
MAX_ATTEMPTS = 2
MAX_ACTIVE_PER_USER = 2
MAX_QUEUED = 30
CONCURRENCY = 1

QUEUED, RUNNING, DONE, FAILED = "queued", "running", "done", "failed"
ACTIVE_STATUSES = (QUEUED, RUNNING)


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(dt: datetime | None) -> datetime | None:
    """Mongo returns naive UTC datetimes; make them comparable with `_now()`."""
    if dt is None or dt.tzinfo is not None:
        return dt
    return dt.replace(tzinfo=UTC)


@dataclass
class Job:
    job_id: str
    job_key: str
    user_id: str | None
    payload: dict[str, Any]
    language: str
    filename: str
    created_at: datetime
    expires_at: datetime
    kind: str = "kundli"
    status: str = QUEUED
    active: bool = True
    coins_required: int = 0
    coins_charged: int = 0
    balance_after: int | None = None
    attempts: int = 0
    error: str | None = None
    error_code: str | None = None
    size_bytes: int = 0
    started_at: datetime | None = None
    finished_at: datetime | None = None
    extra: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_doc(cls, doc: dict[str, Any]) -> Job:
        names = {f for f in cls.__dataclass_fields__ if f != "extra"}
        data = {k: v for k, v in doc.items() if k in names}
        for key in ("created_at", "expires_at", "started_at", "finished_at"):
            data[key] = _aware(data.get(key))
        return cls(**data)

    def to_doc(self) -> dict[str, Any]:
        doc = asdict(self)
        doc.pop("extra", None)
        return doc

    @property
    def finished(self) -> bool:
        return self.status in (DONE, FAILED)


# --------------------------------------------------------------------- storage


class DuplicateActiveJob(Exception):
    """Another queued/running job already has this key."""


class JobStore(Protocol):
    async def insert(self, job: Job) -> None: ...
    async def get(self, job_id: str) -> Job | None: ...
    async def find_reusable(self, job_key: str, now: datetime) -> Job | None: ...
    async def count_active(self, user_id: str) -> int: ...
    async def count_queued(self) -> int: ...
    async def queue_position(self, job: Job) -> int: ...
    async def claim(self, job_id: str, now: datetime) -> Job | None: ...
    async def update(self, job_id: str, fields: dict[str, Any]) -> None: ...
    async def requeue_if(
        self, job_id: str, expected_status: str, fields: dict[str, Any]
    ) -> bool: ...
    async def list_unfinished(self) -> list[Job]: ...
    async def put_file(self, job_id: str, data: bytes, expires_at: datetime) -> None: ...
    async def get_file(self, job_id: str) -> bytes | None: ...
    async def delete_file(self, job_id: str) -> None: ...


class MongoJobStore:
    def _jobs(self) -> Any:
        from app.models.kundli_pdf_job import KundliPdfJob

        return KundliPdfJob.get_pymongo_collection()

    def _files(self) -> Any:
        from app.models.kundli_pdf_job import KundliPdfFile

        return KundliPdfFile.get_pymongo_collection()

    async def insert(self, job: Job) -> None:
        from pymongo.errors import DuplicateKeyError

        try:
            await self._jobs().insert_one(job.to_doc())
        except DuplicateKeyError as exc:
            raise DuplicateActiveJob from exc

    async def get(self, job_id: str) -> Job | None:
        doc = await self._jobs().find_one({"job_id": job_id})
        return Job.from_doc(doc) if doc else None

    async def find_reusable(self, job_key: str, now: datetime) -> Job | None:
        doc = await self._jobs().find_one(
            {
                "job_key": job_key,
                "status": {"$in": [QUEUED, RUNNING, DONE]},
                "expires_at": {"$gt": now},
            },
            sort=[("created_at", -1)],
        )
        return Job.from_doc(doc) if doc else None

    async def count_active(self, user_id: str) -> int:
        # Paid Report Store jobs do not hold up the coin-billed PDFs.
        return await self._jobs().count_documents(
            {"user_id": user_id, "active": True, "kind": {"$ne": REPORT_KIND}}
        )

    async def count_queued(self) -> int:
        return await self._jobs().count_documents({"status": QUEUED})

    async def queue_position(self, job: Job) -> int:
        return await self._jobs().count_documents(
            {"status": QUEUED, "created_at": {"$lt": job.created_at}}
        )

    async def claim(self, job_id: str, now: datetime) -> Job | None:
        from pymongo import ReturnDocument

        doc = await self._jobs().find_one_and_update(
            {"job_id": job_id, "status": QUEUED},
            {"$set": {"status": RUNNING, "started_at": now}, "$inc": {"attempts": 1}},
            return_document=ReturnDocument.AFTER,
        )
        return Job.from_doc(doc) if doc else None

    async def update(self, job_id: str, fields: dict[str, Any]) -> None:
        await self._jobs().update_one({"job_id": job_id}, {"$set": fields})

    async def requeue_if(self, job_id: str, expected_status: str, fields: dict[str, Any]) -> bool:
        result = await self._jobs().update_one(
            {"job_id": job_id, "status": expected_status}, {"$set": fields}
        )
        return result.modified_count == 1

    async def list_unfinished(self) -> list[Job]:
        cursor = self._jobs().find({"status": {"$in": list(ACTIVE_STATUSES)}}).sort("created_at", 1)
        return [Job.from_doc(doc) async for doc in cursor]

    async def put_file(self, job_id: str, data: bytes, expires_at: datetime) -> None:
        await self._files().replace_one(
            {"job_id": job_id},
            {"job_id": job_id, "data": data, "expires_at": expires_at},
            upsert=True,
        )

    async def get_file(self, job_id: str) -> bytes | None:
        doc = await self._files().find_one({"job_id": job_id})
        return bytes(doc["data"]) if doc else None

    async def delete_file(self, job_id: str) -> None:
        await self._files().delete_one({"job_id": job_id})


class MemoryJobStore:
    """Same behaviour as MongoJobStore, for tests."""

    def __init__(self) -> None:
        self.jobs: dict[str, Job] = {}
        self.files: dict[str, bytes] = {}

    async def insert(self, job: Job) -> None:
        if job.active and any(j.active and j.job_key == job.job_key for j in self.jobs.values()):
            raise DuplicateActiveJob
        self.jobs[job.job_id] = Job.from_doc(job.to_doc())

    async def get(self, job_id: str) -> Job | None:
        job = self.jobs.get(job_id)
        return Job.from_doc(job.to_doc()) if job else None

    async def find_reusable(self, job_key: str, now: datetime) -> Job | None:
        found = [
            j
            for j in self.jobs.values()
            if j.job_key == job_key and j.status in (QUEUED, RUNNING, DONE) and j.expires_at > now
        ]
        return Job.from_doc(max(found, key=lambda j: j.created_at).to_doc()) if found else None

    async def count_active(self, user_id: str) -> int:
        return sum(
            1
            for j in self.jobs.values()
            if j.user_id == user_id and j.active and j.kind != REPORT_KIND
        )

    async def count_queued(self) -> int:
        return sum(1 for j in self.jobs.values() if j.status == QUEUED)

    async def queue_position(self, job: Job) -> int:
        return sum(
            1 for j in self.jobs.values() if j.status == QUEUED and j.created_at < job.created_at
        )

    async def claim(self, job_id: str, now: datetime) -> Job | None:
        job = self.jobs.get(job_id)
        if job is None or job.status != QUEUED:
            return None
        job.status, job.started_at, job.attempts = RUNNING, now, job.attempts + 1
        return Job.from_doc(job.to_doc())

    async def update(self, job_id: str, fields: dict[str, Any]) -> None:
        job = self.jobs[job_id]
        for key, value in fields.items():
            setattr(job, key, value)

    async def requeue_if(self, job_id: str, expected_status: str, fields: dict[str, Any]) -> bool:
        job = self.jobs.get(job_id)
        if job is None or job.status != expected_status:
            return False
        await self.update(job_id, fields)
        return True

    async def list_unfinished(self) -> list[Job]:
        return sorted(
            (Job.from_doc(j.to_doc()) for j in self.jobs.values() if j.status in ACTIVE_STATUSES),
            key=lambda j: j.created_at,
        )

    async def put_file(self, job_id: str, data: bytes, expires_at: datetime) -> None:
        self.files[job_id] = data

    async def get_file(self, job_id: str) -> bytes | None:
        return self.files.get(job_id)

    async def delete_file(self, job_id: str) -> None:
        self.files.pop(job_id, None)


_store: JobStore = MongoJobStore()


def set_store(store: JobStore) -> JobStore:
    """Swap the storage (tests). Returns the previous one."""
    global _store
    previous, _store = _store, store
    return previous


# ---------------------------------------------------------------- the runner

_semaphore: asyncio.Semaphore | None = None
_semaphore_loop: asyncio.AbstractEventLoop | None = None
_scheduled: set[str] = set()
_tasks: set[asyncio.Task[None]] = set()
# Wake-up events for waiters, per event loop (an asyncio.Event belongs to one loop).
_events: dict[tuple[int, str], asyncio.Event] = {}
# Called with the job id after a job of that kind finishes (done or failed).
_finish_hooks: dict[str, Callable[[str], Awaitable[None]]] = {}


def register_finish_hook(kind: str, hook: Callable[[str], Awaitable[None]]) -> None:
    """Lets the owner of a job kind react as soon as one finishes.

    Only a speed-up: the owner must also find finished jobs on its own,
    because a hook is lost if the server stops at the wrong moment.
    """
    _finish_hooks[kind] = hook


def _run_finish_hook(kind: str | None, job_id: str) -> None:
    hook = _finish_hooks.get(kind or "")
    if hook is None:
        return

    async def _call() -> None:
        try:
            await hook(job_id)
        except Exception:  # noqa: BLE001 - the owner's sweep retries
            logger.exception("Finish hook for {} job {} failed", kind, job_id)

    task = asyncio.create_task(_call(), name=f"pdf-finish-{job_id}")
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


def _get_semaphore() -> asyncio.Semaphore:
    global _semaphore, _semaphore_loop
    loop = asyncio.get_running_loop()
    if _semaphore is None or _semaphore_loop is not loop:
        _semaphore, _semaphore_loop = asyncio.Semaphore(CONCURRENCY), loop
    return _semaphore


def _schedule(job_id: str) -> None:
    if job_id in _scheduled:
        return
    _scheduled.add(job_id)
    task = asyncio.create_task(_run(job_id), name=f"kundli-pdf-{job_id}")
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


def _notify(job_id: str) -> None:
    event = _events.pop((id(asyncio.get_running_loop()), job_id), None)
    if event is not None:
        event.set()
    # Waiters on any other loop re-check the store every few seconds.
    for key in [k for k in _events if k[1] == job_id]:
        _events.pop(key, None)


def _release_memory() -> None:
    """Hand freed heap back to the OS so one big PDF doesn't keep the process at its peak."""
    gc.collect()
    if sys.platform.startswith("linux"):
        with contextlib.suppress(Exception):  # best effort; musl or no libc symbol
            ctypes.CDLL("libc.so.6").malloc_trim(0)


def _build_pdf(payload: KundliCalculateRequest, user: Any | None) -> bytes:
    from app.services.astrology import kundli_pdf_generator

    try:
        return kundli_pdf_generator.generate_comprehensive_kundli_pdf(payload, user)
    finally:
        _release_memory()


def _build_lal_kitab_pdf(payload: LalKitabRequest) -> bytes:
    from app.services.astrology import lal_kitab_pdf

    try:
        return lal_kitab_pdf.generate_lal_kitab_pdf(payload)
    finally:
        _release_memory()


async def _build_report_pdf(job: Job) -> bytes:
    from app.services.report_store import builders

    try:
        return await builders.build_for_order(str(job.payload["order_id"]))
    finally:
        _release_memory()


async def _load_user(user_id: str | None) -> Any | None:
    if not user_id:
        return None
    try:
        from beanie import PydanticObjectId

        from app.models.user import User

        return await User.get(PydanticObjectId(user_id))
    except Exception:  # noqa: BLE001 - the name falls back to the payload; never fail the PDF on this
        return None


async def _charge(job: Job) -> tuple[int, int | None]:
    if job.coins_required <= 0 or not job.user_id:
        return 0, None
    from beanie import PydanticObjectId

    from app.services.feature_billing import debit_feature

    uid = PydanticObjectId(job.user_id)
    if job.kind == "lal_kitab":
        from app.api.v1.astrology import lal_kitab_billing_key

        lk_payload = LalKitabRequest.model_validate(job.payload)
        fname = LK_FEATURE_NAME
        ikey = lal_kitab_billing_key(uid, lk_payload)
    else:
        fname = FEATURE_NAME
        ikey = f"kundli_pdf:job:{job.job_id}"

    delay = 1.0
    for attempt in range(1, 4):
        try:
            balance = await debit_feature(
                feature_name=fname,
                user_id=uid,
                cost=job.coins_required,
                idempotency_key=ikey,
            )
            return job.coins_required, balance
        except AppError:
            raise  # a real refusal (balance, frozen wallet): retrying won't help
        except Exception:
            if attempt == 3:
                raise
            logger.warning("Kundli PDF {}: charge attempt {} failed, retrying", job.job_id, attempt)
            await asyncio.sleep(delay)
            delay *= 2
    raise AssertionError("unreachable")


async def _finish(job_id: str, status: str, **fields: Any) -> None:
    fields.update(status=status, active=False, finished_at=_now())
    await _store.update(job_id, fields)


async def _run(job_id: str) -> None:
    kind: str | None = None
    try:
        async with _get_semaphore():
            job = await _store.claim(job_id, _now())
            if job is None:  # already taken by another worker, or finished
                return
            kind = job.kind
            await _execute(job)
    except Exception:  # noqa: BLE001 - a background task must never die silently
        logger.exception("Kundli PDF job {} crashed", job_id)
        try:
            await _finish(
                job_id,
                FAILED,
                error="The report could not be generated.",
                error_code="generation_failed",
            )
        except Exception:  # noqa: BLE001
            logger.exception("Kundli PDF job {}: could not record the failure", job_id)
    finally:
        _scheduled.discard(job_id)
        _notify(job_id)
        if kind is not None:
            _run_finish_hook(kind, job_id)


async def _execute(job: Job) -> None:
    started = _now()
    try:
        if job.kind == REPORT_KIND:
            pdf = await _build_report_pdf(job)
        elif job.kind == "lal_kitab":
            lk_payload = LalKitabRequest.model_validate(job.payload)
            pdf = await asyncio.to_thread(_build_lal_kitab_pdf, lk_payload)
        else:
            payload = KundliCalculateRequest.model_validate(job.payload)
            user = await _load_user(job.user_id)
            pdf = await asyncio.to_thread(_build_pdf, payload, user)
    except Exception as exc:  # noqa: BLE001
        logger.exception("PDF job {} ({}) failed to generate: {!r}", job.job_id, job.kind, exc)
        await _finish(
            job.job_id,
            FAILED,
            error="The report could not be generated. You have not been charged.",
            error_code="generation_failed",
        )
        return
    seconds = (_now() - started).total_seconds()

    # Store first, then charge: a charge must never leave the user without the file.
    await _store.put_file(job.job_id, pdf, job.expires_at)
    try:
        charged, balance = await _charge(job)
    except AppError as exc:
        await _store.delete_file(job.job_id)
        await _finish(job.job_id, FAILED, error=exc.message, error_code=exc.error_code)
        return
    except Exception:  # noqa: BLE001
        logger.exception("Kundli PDF job {}: wallet unavailable", job.job_id)
        await _store.delete_file(job.job_id)
        await _finish(
            job.job_id,
            FAILED,
            error="Payment could not be completed. You have not been charged; please try again.",
            error_code="billing_failed",
        )
        return

    await _finish(
        job.job_id, DONE, coins_charged=charged, balance_after=balance, size_bytes=len(pdf)
    )
    logger.info(
        "Kundli PDF job {} done in {:.1f}s ({} KB, {} coins, attempt {})",
        job.job_id,
        seconds,
        len(pdf) // 1024,
        charged,
        job.attempts,
    )


# ------------------------------------------------------------------ public API


def job_key(payload: KundliCalculateRequest, user_id: str | None) -> str:
    body = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{user_id or 'guest'}|{body}".encode()).hexdigest()


def pdf_filename(payload: KundliCalculateRequest) -> str:
    raw_name = payload.name or "Seeker"
    safe_name = "".join(c for c in raw_name if c.isalnum() or c in ("-", "_")).strip() or "Seeker"
    return f"DivinLink_Kundli_{safe_name}.pdf"


def lal_kitab_job_key(payload: LalKitabRequest, user_id: str | None) -> str:
    data = payload.model_dump(mode="json")
    data.pop("sections", None)
    body = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"lk|{user_id or 'guest'}|{body}".encode()).hexdigest()


def lal_kitab_pdf_filename(payload: LalKitabRequest) -> str:
    raw_name = payload.name or "Seeker"
    safe_name = "".join(c for c in raw_name if c.isalnum() or c in ("-", "_")).strip() or "Seeker"
    return f"DivinLink_LalKitab_{safe_name}.pdf"


async def _heal(job: Job) -> Job:
    """Re-queues a job whose server died mid-way, and makes sure queued jobs have a runner."""
    now = _now()
    if job.status == RUNNING and job.started_at and now - job.started_at > STALE_RUNNING:
        if job.attempts >= MAX_ATTEMPTS:
            if await _store.requeue_if(
                job.job_id,
                RUNNING,
                {
                    "status": FAILED,
                    "active": False,
                    "finished_at": now,
                    "error": "The report could not be generated. You have not been charged.",
                    "error_code": "generation_failed",
                },
            ):
                logger.error(
                    "Kundli PDF job {} abandoned after {} attempts", job.job_id, job.attempts
                )
        elif await _store.requeue_if(job.job_id, RUNNING, {"status": QUEUED, "started_at": None}):
            logger.warning("Kundli PDF job {} was interrupted; queued again", job.job_id)
        job = await _store.get(job.job_id) or job
    if job.status == QUEUED:
        _schedule(job.job_id)
    return job


async def submit(payload: KundliCalculateRequest, user: Any | None) -> tuple[Job, bool]:
    """Queues the report or returns the job already made for it. Returns (job, reused)."""
    from app.services.feature_billing import check_feature_access

    cost = await check_feature_access(FEATURE_ID, FEATURE_NAME, user)
    user_id = str(user.id) if user is not None else None
    key = job_key(payload, user_id)
    now = _now()

    existing = await _store.find_reusable(key, now)
    if existing is not None:
        return await _heal(existing), True

    if user_id is not None:
        active = await _store.count_active(user_id)
        if active >= MAX_ACTIVE_PER_USER:
            raise TooManyRequestsError(
                "Your other Kundli PDFs are still being prepared. Please wait for them to finish.",
                error_code="pdf_jobs_in_progress",
            )
        if cost > 0 and active > 0:
            # Every queued report will be charged when it is ready; make sure all of them can be.
            from app.services import wallet as wallet_service

            wallet = await wallet_service.get_or_create_wallet(user.id)
            if wallet.balance_coins < cost * (active + 1):
                raise BadRequestError(
                    f"{FEATURE_NAME} requires {cost} coins for each report; your balance of "
                    f"{wallet.balance_coins} coins does not cover the reports already being "
                    "prepared.",
                    error_code="insufficient_coins",
                )

    if await _store.count_queued() >= MAX_QUEUED:
        raise ServiceUnavailableError(
            "Many reports are being prepared right now. Please try again in a few minutes.",
            error_code="pdf_queue_full",
        )

    job = Job(
        job_id=uuid.uuid4().hex,
        job_key=key,
        user_id=user_id,
        payload=payload.model_dump(mode="json"),
        language=payload.language,
        filename=pdf_filename(payload),
        coins_required=cost,
        created_at=now,
        expires_at=now + RETENTION,
    )
    try:
        await _store.insert(job)
    except DuplicateActiveJob:
        # The same report was queued a moment ago (double click, second tab).
        existing = await _store.find_reusable(key, now)
        if existing is None:
            raise ServiceUnavailableError(
                "Please try again.", error_code="pdf_queue_busy"
            ) from None
        return await _heal(existing), True
    _schedule(job.job_id)
    logger.info(
        "Kundli PDF job {} queued ({}, {} coins on success)", job.job_id, job.language, cost
    )
    return job, False


async def submit_lal_kitab(payload: LalKitabRequest, user: Any | None) -> tuple[Job, bool]:
    """Queue or reuse a background Lal Kitab PDF job. Free if user already paid for this chart."""
    from app.api.v1.astrology import lal_kitab_billing_key
    from app.services import feature_pricing
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access

    user_id = str(user.id) if user is not None else None
    bkey = lal_kitab_billing_key(user.id, payload) if user is not None else None
    paid_before = bkey is not None and await wallet_service._existing_transaction(bkey) is not None
    if paid_before:
        platform = await settings_service.get_settings()
        if not feature_pricing.feature_enabled(platform, LK_FEATURE_ID):
            raise ServiceUnavailableError(
                f"{LK_FEATURE_NAME} is currently unavailable.", error_code="feature_disabled"
            )
        cost = 0
    else:
        cost = await check_feature_access(LK_FEATURE_ID, LK_FEATURE_NAME, user)

    key = lal_kitab_job_key(payload, user_id)
    now = _now()

    existing = await _store.find_reusable(key, now)
    if existing is not None:
        return await _heal(existing), True

    if user_id is not None:
        active = await _store.count_active(user_id)
        if active >= MAX_ACTIVE_PER_USER:
            raise TooManyRequestsError(
                "Your other PDF reports are still being prepared. Please wait for them to finish.",
                error_code="pdf_jobs_in_progress",
            )
        if cost > 0 and active > 0:
            wallet = await wallet_service.get_or_create_wallet(user.id)
            if wallet.balance_coins < cost * (active + 1):
                raise BadRequestError(
                    f"{LK_FEATURE_NAME} requires {cost} coins; your balance of "
                    f"{wallet.balance_coins} coins does not cover the reports already queued.",
                    error_code="insufficient_coins",
                )

    if await _store.count_queued() >= MAX_QUEUED:
        raise ServiceUnavailableError(
            "Many reports are being prepared right now. Please try again in a few minutes.",
            error_code="pdf_queue_full",
        )

    job = Job(
        job_id=uuid.uuid4().hex,
        job_key=key,
        kind="lal_kitab",
        user_id=user_id,
        payload=payload.model_dump(mode="json"),
        language=payload.language,
        filename=lal_kitab_pdf_filename(payload),
        coins_required=cost,
        created_at=now,
        expires_at=now + RETENTION,
    )
    try:
        await _store.insert(job)
    except DuplicateActiveJob:
        existing = await _store.find_reusable(key, now)
        if existing is None:
            raise ServiceUnavailableError(
                "Please try again.", error_code="pdf_queue_busy"
            ) from None
        return await _heal(existing), True
    _schedule(job.job_id)
    logger.info(
        "Lal Kitab PDF job {} queued ({}, {} coins on success)", job.job_id, job.language, cost
    )
    return job, False


async def submit_report(
    *, order_id: str, user_id: str, language: str, filename: str, attempt: int
) -> Job:
    """Queues the PDF of a paid Report Store order.

    Already paid for, so none of the limits above apply: it is never refused
    for a full queue or for the buyer's other jobs, and nothing is charged.
    One job per order and attempt; asking again returns the same job.
    """
    key = f"report|{order_id}|{attempt}"
    now = _now()
    existing = await _store.find_reusable(key, now)
    if existing is not None:
        return await _heal(existing)
    job = Job(
        job_id=uuid.uuid4().hex,
        job_key=key,
        kind=REPORT_KIND,
        user_id=user_id,
        payload={"order_id": order_id},
        language=language,
        filename=filename,
        created_at=now,
        expires_at=now + REPORT_RETENTION,
    )
    try:
        await _store.insert(job)
    except DuplicateActiveJob:
        existing = await _store.find_reusable(key, now)
        if existing is None:
            raise ServiceUnavailableError(
                "Please try again.", error_code="pdf_queue_busy"
            ) from None
        return await _heal(existing)
    _schedule(job.job_id)
    logger.info("Report PDF job {} queued for order {} (attempt {})", job.job_id, order_id, attempt)
    return job


async def peek_job(job_id: str) -> Job | None:
    """The job as stored, healed if its server died; no owner check (internal use)."""
    job = await _store.get(job_id)
    if job is None:
        return None
    return await _heal(job)


async def read_file(job: Job) -> bytes | None:
    """The finished file, or None if it is gone."""
    return await _store.get_file(job.job_id) if job.status == DONE else None


async def get_job(
    job_id: str, user: Any | None, *, expected_kind: str | None = None
) -> Job:
    """The job if it exists and belongs to this user, otherwise 404."""
    job = await _store.get(job_id)
    if job is None or job.expires_at <= _now():
        raise NotFoundError(
            "This report has expired or does not exist.", error_code="pdf_job_not_found"
        )
    if expected_kind is not None and job.kind != expected_kind:
        raise NotFoundError(
            "This report has expired or does not exist.", error_code="pdf_job_not_found"
        )
    if job.user_id is not None and (user is None or str(user.id) != job.user_id):
        raise NotFoundError(
            "This report has expired or does not exist.", error_code="pdf_job_not_found"
        )
    return await _heal(job)


async def queue_position(job: Job) -> int:
    return await _store.queue_position(job) if job.status == QUEUED else 0


async def wait(job_id: str, timeout: float) -> Job | None:
    """Waits until the job finishes or `timeout` seconds pass. Returns its latest state."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while True:
        job = await _store.get(job_id)
        if job is None or job.finished:
            return job
        job = await _heal(job)
        remaining = deadline - loop.time()
        if remaining <= 0:
            return job
        event = _events.setdefault((id(asyncio.get_running_loop()), job_id), asyncio.Event())
        # Woken at once when this server finishes it; re-check every few seconds
        # in case another instance runs it.
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(event.wait(), timeout=min(3.0, remaining))


async def read_pdf(job: Job) -> bytes:
    data = await _store.get_file(job.job_id) if job.status == DONE else None
    if data is None:
        raise NotFoundError(
            "This report has expired or does not exist.", error_code="pdf_job_not_found"
        )
    return data


async def recover() -> None:
    """At startup: give every unfinished job a runner (or re-queue it if its server died)."""
    try:
        jobs = await _store.list_unfinished()
    except Exception:  # noqa: BLE001 - never block startup on this
        logger.exception("Could not look up unfinished Kundli PDF jobs")
        return
    for job in jobs:
        try:
            await _heal(job)
        except Exception:  # noqa: BLE001
            logger.exception("Could not recover Kundli PDF job {}", job.job_id)
    if jobs:
        logger.info("Recovered {} unfinished Kundli PDF job(s)", len(jobs))


async def shutdown() -> None:
    """On a clean shutdown, hand this server's queued work back so the next one runs it."""
    for job_id in list(_scheduled):
        try:
            job = await _store.get(job_id)
            if job is not None and job.status == RUNNING:
                await _store.requeue_if(
                    job_id,
                    RUNNING,
                    {"status": QUEUED, "started_at": None, "attempts": max(0, job.attempts - 1)},
                )
        except Exception:  # noqa: BLE001
            logger.exception("Could not hand back Kundli PDF job {}", job_id)
