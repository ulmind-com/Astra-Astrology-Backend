"""Background Kundli PDF jobs: queueing, charge-after-success, reuse and recovery."""

from __future__ import annotations

import asyncio
import threading
import time
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from beanie import PydanticObjectId

from app.api.v1.astrology import (
    create_kundli_pdf_job,
    download_kundli_pdf,
    download_kundli_pdf_job,
    get_kundli_pdf_job,
)
from app.core.exceptions import (
    AppError,
    BadRequestError,
    NotFoundError,
    TooManyRequestsError,
    UnauthorizedError,
)
from app.schemas.astrology import KundliCalculateRequest
from app.services import kundli_pdf_jobs as jobs
from app.services import settings as settings_service

GENERATOR = "app.services.astrology.kundli_pdf_generator.generate_comprehensive_kundli_pdf"
FAKE_PDF = b"%PDF-1.7 fake kundli"


def _payload(**overrides) -> KundliCalculateRequest:
    data = dict(name="Arjun Roy", day=15, month=8, year=1995, hour=14, minute=30, second=0,
                period="24H", place="Kolkata", latitude=22.5726, longitude=88.3639, timezone=5.5,
                language="bn")
    data.update(overrides)
    return KundliCalculateRequest(**data)


def _user() -> SimpleNamespace:
    return SimpleNamespace(id=PydanticObjectId())


class _Wallet:
    """Stands in for app.services.wallet: a balance, and debits that honour idempotency keys."""

    def __init__(self, balance: int) -> None:
        self.balance = balance
        self.keys: list[str] = []
        self.fail_with: Exception | None = None

    async def get_or_create_wallet(self, user_id):
        return SimpleNamespace(balance_coins=self.balance, blocked_coins=0)

    async def debit(self, *, user_id, amount_coins, reason, idempotency_key, note=None, **_):
        if self.fail_with is not None:
            raise self.fail_with
        if idempotency_key not in self.keys:
            if self.balance < amount_coins:
                raise BadRequestError("Not enough coins", error_code="insufficient_balance")
            self.keys.append(idempotency_key)
            self.balance -= amount_coins
        return SimpleNamespace(balance_after_coins=self.balance), True


@pytest.fixture
def env():
    """Memory job store, 50-coin PDF price, a 500-coin wallet, and a fake generator."""
    store = jobs.MemoryJobStore()
    previous = jobs.set_store(store)
    platform = settings_service._default_platform_settings()
    platform.kundli_pdf_coins = 50
    wallet = _Wallet(500)
    calls: list[str] = []

    def fake_generate(payload, user=None):
        calls.append(payload.name)
        return FAKE_PDF

    with (
        patch.object(settings_service, "get_settings", AsyncMock(return_value=platform)),
        patch("app.services.wallet.get_or_create_wallet", wallet.get_or_create_wallet),
        patch("app.services.wallet.debit", wallet.debit),
        patch(GENERATOR, side_effect=fake_generate) as generator,
    ):
        yield SimpleNamespace(store=store, wallet=wallet, calls=calls, generator=generator)
    jobs.set_store(previous)


async def _finish(job_id: str) -> jobs.Job:
    job = await jobs.wait(job_id, timeout=10)
    assert job is not None and job.finished, job
    return job


@pytest.mark.asyncio
async def test_pdf_is_charged_once_and_only_after_it_exists(env):
    user = _user()
    job, reused = await jobs.submit(_payload(), user)
    assert (job.status, reused, env.wallet.balance) == ("queued", False, 500)  # nothing taken yet

    done = await _finish(job.job_id)
    assert done.status == "done" and done.coins_charged == 50 and done.balance_after == 450
    assert env.wallet.keys == [f"kundli_pdf:job:{job.job_id}"]
    assert await jobs.read_pdf(done) == FAKE_PDF


@pytest.mark.asyncio
async def test_failed_pdf_costs_nothing(env):
    env.generator.side_effect = RuntimeError("boom")
    job, _ = await jobs.submit(_payload(), _user())
    done = await _finish(job.job_id)
    assert done.status == "failed" and done.error_code == "generation_failed"
    assert env.wallet.keys == [] and env.wallet.balance == 500
    assert env.store.files == {}


@pytest.mark.asyncio
async def test_same_report_requested_twice_is_built_and_charged_once(env):
    user = _user()
    first, _ = await jobs.submit(_payload(), user)
    second, reused = await jobs.submit(_payload(), user)  # double click while queued
    assert reused and second.job_id == first.job_id
    await _finish(first.job_id)

    third, reused = await jobs.submit(_payload(), user)  # retry after it finished
    assert reused and third.job_id == first.job_id and third.status == "done"
    assert env.calls == ["Arjun Roy"] and len(env.wallet.keys) == 1 and env.wallet.balance == 450


@pytest.mark.asyncio
async def test_different_users_or_details_are_separate_reports(env):
    a, b = _user(), _user()
    j1, _ = await jobs.submit(_payload(), a)
    j2, _ = await jobs.submit(_payload(), b)
    j3, _ = await jobs.submit(_payload(language="en"), a)
    assert len({j1.job_id, j2.job_id, j3.job_id}) == 3
    for j in (j1, j2, j3):
        await _finish(j.job_id)


@pytest.mark.asyncio
async def test_guest_must_sign_in(env):
    with pytest.raises(UnauthorizedError):
        await jobs.submit(_payload(), None)
    assert env.store.jobs == {}


@pytest.mark.asyncio
async def test_too_few_coins_is_refused_before_any_work(env):
    env.wallet.balance = 40
    with pytest.raises(BadRequestError) as err:
        await jobs.submit(_payload(), _user())
    assert err.value.error_code == "insufficient_coins"
    assert env.store.jobs == {} and env.calls == []


@pytest.mark.asyncio
async def test_balance_spent_elsewhere_before_ready_fails_without_charge(env):
    job, _ = await jobs.submit(_payload(), _user())
    env.wallet.balance = 10  # spent on something else while the PDF was queued
    done = await _finish(job.job_id)
    assert done.status == "failed" and done.error_code == "insufficient_balance"
    assert env.store.files == {}


@pytest.mark.asyncio
async def test_wallet_outage_fails_without_charge(env):
    env.wallet.fail_with = ConnectionError("mongo down")
    with patch("app.services.kundli_pdf_jobs.asyncio.sleep", AsyncMock()):
        job, _ = await jobs.submit(_payload(), _user())
        done = await _finish(job.job_id)
    assert done.status == "failed" and done.error_code == "billing_failed"
    assert env.store.files == {}


@pytest.mark.asyncio
async def test_one_pdf_at_a_time_and_per_user_limits(env):
    running = threading.Event()
    release = threading.Event()
    live = {"now": 0, "max": 0}
    lock = threading.Lock()

    def slow_generate(payload, user=None):
        with lock:
            live["now"] += 1
            live["max"] = max(live["max"], live["now"])
        running.set()
        release.wait(5)
        with lock:
            live["now"] -= 1
        return FAKE_PDF

    env.generator.side_effect = slow_generate
    env.wallet.balance = 120
    user = _user()
    j1, _ = await jobs.submit(_payload(name="One"), user)
    j2, _ = await jobs.submit(_payload(name="Two"), user)  # 120 covers two reports
    with pytest.raises(TooManyRequestsError):
        await jobs.submit(_payload(name="Three"), user)
    other, _ = await jobs.submit(_payload(name="Other"), _user())

    await asyncio.to_thread(running.wait, 5)
    waiting = await env.store.get(other.job_id)
    assert waiting.status == "queued" and await jobs.queue_position(waiting) == 1  # "Two" is ahead
    release.set()
    for j in (j1, j2, other):
        await _finish(j.job_id)
    assert live["max"] == 1  # never two PDFs in memory at once


@pytest.mark.asyncio
async def test_second_report_needs_coins_for_both(env):
    release = threading.Event()
    env.generator.side_effect = lambda payload, user=None: (release.wait(5), FAKE_PDF)[1]
    env.wallet.balance = 60
    user = _user()
    j1, _ = await jobs.submit(_payload(name="One"), user)
    with pytest.raises(BadRequestError) as err:
        await jobs.submit(_payload(name="Two"), user)
    assert err.value.error_code == "insufficient_coins"
    release.set()
    await _finish(j1.job_id)


@pytest.mark.asyncio
async def test_job_interrupted_by_a_restart_is_run_again(env):
    user = _user()
    job, _ = await jobs.submit(_payload(), user)
    await _finish(job.job_id)
    # Simulate a server that died mid-PDF: running, started long ago, file never written.
    stale = env.store.jobs[job.job_id]
    stale.status, stale.active, stale.attempts = "running", True, 1
    stale.started_at = jobs._now() - jobs.STALE_RUNNING - timedelta(minutes=1)
    env.store.files.clear()
    env.wallet.keys.clear()

    await jobs.recover()
    done = await _finish(job.job_id)
    assert done.status == "done" and done.attempts == 2
    assert await jobs.read_pdf(done) == FAKE_PDF


@pytest.mark.asyncio
async def test_job_that_keeps_crashing_is_abandoned_without_charge(env):
    job, _ = await jobs.submit(_payload(), _user())
    await _finish(job.job_id)
    stale = env.store.jobs[job.job_id]
    stale.status, stale.active, stale.attempts = "running", True, jobs.MAX_ATTEMPTS
    stale.started_at = jobs._now() - jobs.STALE_RUNNING - timedelta(minutes=1)
    await jobs.recover()
    assert env.store.jobs[job.job_id].status == "failed"


@pytest.mark.asyncio
async def test_other_users_cannot_see_or_download_a_report(env):
    owner = _user()
    job, _ = await jobs.submit(_payload(), owner)
    await _finish(job.job_id)
    with pytest.raises(NotFoundError):
        await jobs.get_job(job.job_id, _user())
    with pytest.raises(NotFoundError):
        await jobs.get_job(job.job_id, None)
    with pytest.raises(NotFoundError):
        await jobs.get_job("no-such-job", owner)


# ------------------------------------------------------------------ endpoints


class _Request:
    async def is_disconnected(self) -> bool:
        return False


@pytest.mark.asyncio
async def test_job_api_round_trip(env):
    user = _user()
    created = await create_kundli_pdf_job(payload=_payload(), user=user)
    assert created.data.status in ("queued", "running") and created.data.coins_required == 50
    await _finish(created.data.job_id)

    status = await get_kundli_pdf_job(job_id=created.data.job_id, user=user)
    assert status.data.status == "done"
    assert status.data.download_path == f"/astrology/kundli/pdf/jobs/{created.data.job_id}/download"

    response = await download_kundli_pdf_job(job_id=created.data.job_id, user=user)
    assert response.body == FAKE_PDF and response.headers["content-type"] == "application/pdf"
    assert response.headers["x-coins-spent"] == "0"  # downloading is free; the job paid


@pytest.mark.asyncio
async def test_old_endpoint_waits_and_a_retry_is_free(env):
    user = _user()
    first = await download_kundli_pdf(request=_Request(), payload=_payload(), user=user)
    assert first.body == FAKE_PDF
    assert first.headers["x-coins-spent"] == "50" and first.headers["x-wallet-balance"] == "450"
    assert 'filename="DivinLink_Kundli_ArjunRoy.pdf"' in first.headers["content-disposition"]

    again = await download_kundli_pdf(request=_Request(), payload=_payload(), user=user)
    assert again.body == FAKE_PDF and again.headers["x-coins-spent"] == "0"
    assert env.wallet.balance == 450 and len(env.calls) == 1


@pytest.mark.asyncio
async def test_old_endpoint_failure_charges_nothing(env):
    env.generator.side_effect = RuntimeError("boom")
    with pytest.raises(AppError) as err:
        await download_kundli_pdf(request=_Request(), payload=_payload(), user=_user())
    assert err.value.status_code == 500
    assert env.wallet.keys == [] and env.wallet.balance == 500


@pytest.mark.asyncio
async def test_status_poll_while_running_is_quick(env):
    release = threading.Event()
    env.generator.side_effect = lambda payload, user=None: (release.wait(5), FAKE_PDF)[1]
    user = _user()
    created = await create_kundli_pdf_job(payload=_payload(), user=user)
    started = time.perf_counter()
    status = await get_kundli_pdf_job(job_id=created.data.job_id, user=user)
    assert time.perf_counter() - started < 0.5 and status.data.status in ("queued", "running")
    release.set()
    await _finish(created.data.job_id)
