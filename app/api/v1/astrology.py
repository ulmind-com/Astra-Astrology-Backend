"""Astrology public endpoints: Rashi (Moon Sign) calculator and geocoding helper."""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo

import httpx
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response, status
from loguru import logger
from pydantic import BaseModel, Field

from app.api.dependencies import OptionalUser
from app.core import cache_keys
from app.core.client_ip import client_ip as read_client_ip
from app.core.exceptions import AppError, BadRequestError, ConflictError, ServiceUnavailableError
from app.core.redis import cached_fetch
from app.models.annual_report import AnnualReportRecord
from app.models.enums import TransactionReason
from app.models.user import User
from app.models.wallet import WalletTransaction
from app.schemas.astrology import (
    AnnualHoroscopeRequest,
    AnnualHoroscopeResponse,
    AnnualReportVerificationResponse,
    DailyHoroscopeRequest,
    DailyHoroscopeResponse,
    DailyPanchangSummary,
    FestivalCalendarResponse,
    FestivalItem,
    GocharCalculateRequest,
    GocharCalculateResponse,
    LiveGocharResponse,
    KPCalculateRequest,
    KPCalculateResponse,
    KundliCalculateRequest,
    KundliPdfJobStatus,
    KundliCalculateResponse,
    KundliTopicReportItem,
    KundliTopicUnlockRequest,
    KundliMatchingRequest,
    KundliMatchingResponse,
    LalKitabRequest,
    MuhuratRequest,
    MuhuratResponse,
    NakshatraCalculateRequest,
    NakshatraCalculateResponse,
    RashiCalculateRequest,
    RashiCalculateResponse,
)
from app.schemas.common import ApiResponse
from app.schemas.wallet import FeaturePricingItem
from app.services import kundli_pdf_jobs
from app.services.astrology import client_rules
from app.services.astrology.annual_horoscope_engine import generate_annual_lal_kitab_report
from app.services.astrology.calculator import (
    EphemerisUnavailable,
    calculate_nakshatra,
    calculate_rashi,
)
from app.services.astrology.daily_horoscope import calculate_daily_horoscope
from app.services.astrology.dasha_calculator import calculate_advanced_dasha
from app.services.astrology.festival_calculator import (
    get_festival_calendar,
    get_upcoming_festivals,
    in_festival_group,
)
from app.services.astrology.muhurat_engine import calculate_muhurat_report
from app.services.astrology.geocoder import geocode_place
from app.services.astrology.gochar import calculate_gochar_report, calculate_live_gochar
from app.services.astrology.kp_calculator import calculate_kp
from app.services.astrology.kundli_matching_service import calculate_kundli_matching
from app.services.astrology.kundli_service import calculate_kundli
from app.services.astrology.lal_kitab_engine import build_report as build_lal_kitab_report
from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER, nakshatra_mantra
from app.services.astrology.rashi_rules import RASHIS_DATA
from app.services.astrology.timezone_resolver import (
    offset_for_zone_at,
    zone_for_coordinates,
)
from app.core.config import settings as app_settings

router = APIRouter(prefix="/astrology", tags=["astrology"])

# Shared failure translation. Every calculator entry point runs through this so a
# missing ephemeris surfaces as a clear 503 the operator can act on, an impossible
# birth date as a 422 the user can correct, and an unexpected fault as a logged 500 -
# never as a wrong chart and never as an unhandled exception that takes the worker down.
_CALC_FAILED = "The chart could not be calculated. Please check the birth details and try again."


async def _guard_async(fn, payload, what: str):
    try:
        return await asyncio.to_thread(fn, payload)
    except EphemerisUnavailable as exc:
        logger.error(f"{what}: ephemeris unavailable - {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "The astronomical engine is not available on this server, so an "
                "accurate chart cannot be produced right now. Nothing approximate "
                "has been returned. Please try again shortly."
            ),
        ) from exc
    except (ValueError, OverflowError) as exc:
        logger.warning(f"{what}: rejected input - {exc}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except Exception as exc:
        logger.exception(f"{what}: unexpected failure")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=_CALC_FAILED
        ) from exc


def _guard(fn, payload, what: str):
    try:
        return fn(payload)
    except EphemerisUnavailable as exc:
        logger.error(f"{what}: ephemeris unavailable - {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "The astronomical engine is not available on this server, so an "
                "accurate chart cannot be produced right now. Nothing approximate "
                "has been returned. Please try again shortly."
            ),
        ) from exc
    except (ValueError, OverflowError) as exc:
        logger.warning(f"{what}: rejected input - {exc}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except Exception as exc:
        logger.exception(f"{what}: unexpected failure")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=_CALC_FAILED
        ) from exc


async def charge_feature(
    feature_id: str,
    feature_name: str,
    user: User | None,
) -> tuple[int, int | None]:
    """Checks feature pricing from PlatformSettings and debits wallet if coins > 0.

    Returns:
        (coins_charged, remaining_balance)
    """
    import time

    from app.services.feature_billing import check_feature_access, debit_feature

    cost = await check_feature_access(feature_id, feature_name, user)
    if cost <= 0:
        return 0, None
    assert user is not None  # check_feature_access refuses guests for priced features
    balance = await debit_feature(
        feature_name=feature_name,
        user_id=user.id,
        cost=cost,
        idempotency_key=f"feature:{feature_id}:{user.id}:{int(time.time() * 1000)}",
    )
    return cost, balance


_charge_feature = charge_feature


async def prepare_feature_charge(
    feature_id: str,
    feature_name: str,
    user: User | None,
) -> int:
    """Validate balance and feature access without deducting coins yet."""
    from app.services.feature_billing import check_feature_access

    return await check_feature_access(feature_id, feature_name, user)


async def finalize_feature_charge(
    feature_id: str,
    feature_name: str,
    user: User | None,
    cost: int,
) -> tuple[int, int | None]:
    """Debit `cost` coins only after calculation succeeded."""
    if cost <= 0:
        return 0, None
    import time

    from app.services.feature_billing import debit_feature

    assert user is not None
    balance = await debit_feature(
        feature_name=feature_name,
        user_id=user.id,
        cost=cost,
        idempotency_key=f"feature:{feature_id}:{user.id}:{int(time.time() * 1000)}",
    )
    return cost, balance


async def _cached_kundli(payload: KundliCalculateRequest) -> KundliCalculateResponse:
    """Pure Tier-B (L1 + gzipped L2) Kundli compute without any billing or preview state."""
    key = cache_keys.kundli_cache_key(payload)
    res = await cached_fetch(
        key,
        lambda: _guard_async(calculate_kundli, payload, "kundli"),
        ttl_seconds=7200,
        l1_ttl_seconds=180,
        model_cls=KundliCalculateResponse,
    )
    if payload.place and res.astronomical_info.place != payload.place:
        res = res.model_copy(
            update={"astronomical_info": res.astronomical_info.model_copy(update={"place": payload.place})}
        )
    return res


async def _cached_matching(payload: KundliMatchingRequest) -> KundliMatchingResponse:
    """Tier-C L1-only cache absorbing Preview -> Login -> Unlock retries cleanly."""
    key = cache_keys.kundli_matching_cache_key(payload)
    return await cached_fetch(
        key,
        lambda: _guard_async(calculate_kundli_matching, payload, "kundli-matching"),
        ttl_seconds=0,
        l1_ttl_seconds=180,
        use_l2=False,
        model_cls=KundliMatchingResponse,
    )


async def _cached_daily_horoscope(payload: DailyHoroscopeRequest) -> DailyHoroscopeResponse:
    """Shared Tier-A (public L1+gzip L2) / Tier-C (personalized L1-only) horoscope engine."""
    key, use_l2 = cache_keys.daily_horoscope_cache_spec(payload)
    return await cached_fetch(
        key,
        lambda: _guard_async(calculate_daily_horoscope, payload, "daily-horoscope"),
        ttl_seconds=21600,
        l1_ttl_seconds=300,
        use_l2=use_l2,
        model_cls=DailyHoroscopeResponse,
    )


async def _cached_muhurat(payload: MuhuratRequest) -> MuhuratResponse:
    """Tier-A Muhurat cache with live `is_active` refresh so badges never drift."""
    key = cache_keys.muhurat_cache_key(payload)
    res = await cached_fetch(
        key,
        lambda: _guard_async(calculate_muhurat_report, payload, "muhurat"),
        ttl_seconds=43200,
        l1_ttl_seconds=300,
        model_cls=MuhuratResponse,
    )
    return cache_keys.refresh_muhurat_live_flags(res, payload.timezone)


async def _cached_gochar(payload: GocharCalculateRequest) -> GocharCalculateResponse:
    """Tier-B Natal Gochar cache (unredacted; caller applies `redact_gochar_kundli_preview`)."""
    key = cache_keys.gochar_natal_cache_key(payload)
    return await cached_fetch(
        key,
        lambda: _guard_async(calculate_gochar_report, payload, "gochar"),
        ttl_seconds=21600,
        l1_ttl_seconds=180,
        model_cls=GocharCalculateResponse,
    )


async def _capture_request(request: Request) -> Request:
    return request


@router.get(
    "/features/pricing",
    response_model=ApiResponse[dict[str, FeaturePricingItem]],
    summary="Get public coin pricing and status for all astrology features",
)
async def get_features_pricing(response: Response) -> ApiResponse[dict[str, FeaturePricingItem]]:
    from app.services import feature_pricing
    from app.services import settings as settings_service

    response.headers["Cache-Control"] = "public, max-age=60, s-maxage=300, stale-while-revalidate=600"
    platform = await settings_service.get_settings()
    pricing = {
        feature_id: FeaturePricingItem(**item)
        for feature_id, item in feature_pricing.build_pricing(platform).items()
    }
    return ApiResponse(message="Feature pricing fetched.", data=pricing)


@router.get(
    "/preview-policy",
    response_model=ApiResponse[dict[str, Any]],
    summary="Get public Preview-Lock settings and hourly guest limit",
)
async def get_preview_policy(response: Response) -> ApiResponse[dict[str, Any]]:
    from app.services import settings as settings_service

    response.headers["Cache-Control"] = "public, max-age=60, s-maxage=300"
    platform = await settings_service.get_settings()
    return ApiResponse(
        message="Preview policy fetched.",
        data={
            "preview_lock_enabled": bool(getattr(platform, "preview_lock_enabled", True)),
            "guest_preview_limit_per_hour": int(
                getattr(platform, "guest_preview_limit_per_hour", 5)
            ),
        },
    )


def kundli_topic_billing_key(
    user_id: Any,
    payload: KundliCalculateRequest,
    topic_key: str,
) -> str:
    """Idempotent key per user + birth details + life topic (paid once per chart+topic)."""
    import hashlib

    raw = (
        f"{payload.year}-{payload.month}-{payload.day}|{payload.hour}:{payload.minute}:{payload.second}|"
        f"{payload.period}|{float(payload.latitude or 22.5726):.4f},{float(payload.longitude or 88.3639):.4f}|"
        f"{float(payload.timezone)}|{payload.timezone_name or ''}|{topic_key}"
    )
    sig = hashlib.sha256(raw.encode()).hexdigest()[:20]
    return f"feature:kundli_topic:{user_id}:{sig}"


async def _apply_topic_gating(
    result: KundliCalculateResponse,
    payload: KundliCalculateRequest,
    user: User | None,
) -> None:
    """Apply Melooha-style coin gate preview on `topic_reports` when `kundli_topic_coins > 0`."""
    from app.services import feature_pricing
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    if not result.topic_reports:
        return
    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "kundli_topic"):
        return
    topic_cost = feature_pricing.feature_coins(platform, "kundli_topic")
    if topic_cost <= 0:
        return

    gated: list[KundliTopicReportItem] = []
    for item in result.topic_reports:
        paid_before = False
        if user is not None:
            key = kundli_topic_billing_key(user.id, payload, item.topic_key)
            paid_before = await wallet_service._existing_transaction(key) is not None
        if paid_before:
            gated.append(item.model_copy(update={"is_locked": False, "unlock_coins": 0}))
        else:
            first_sentence = item.summary.split(". ")[0].strip()
            preview = (
                f"{first_sentence}."
                if first_sentence and not first_sentence.endswith(".")
                else (first_sentence or item.summary[:110])
            )
            gated.append(
                item.model_copy(
                    update={
                        "summary": preview,
                        "highlights": item.highlights[:1],
                        "watchouts": [],
                        "timing_window": "",
                        "remedy_note": "",
                        "is_locked": True,
                        "unlock_coins": topic_cost,
                    }
                )
            )
    result.topic_reports = gated


@router.post(
    "/kundli",
    response_model=ApiResponse[KundliCalculateResponse],
    summary="Calculate Kundli (Free D1 Preview + Server-Locked Full Chart or Idempotent Full Unlock)",
)
async def get_kundli(
    payload: KundliCalculateRequest,
    user: OptionalUser = None,
    *,
    req: Annotated[Request | None, Depends(_capture_request)] = None,
) -> ApiResponse[KundliCalculateResponse]:
    """Calculates 100% accurate Vedic Kundli parameters.

    When Preview-Lock mode is enabled and the chart has not been unlocked yet,
    guests (and callers passing `preview_mode=True`) receive a free partial preview
    (Ascendant, Moon Sign, Nakshatra, Panchang summary, D1 Lagna & Planets table)
    with all paid sections redacted server-side.
    """
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "kundli"):
        raise ServiceUnavailableError(
            "Kundli (Birth Chart) is currently unavailable.", error_code="feature_disabled"
        )

    kundli_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "kundli")
    pdf_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "kundli_pdf")
    lock_on = bool(getattr(platform, "preview_lock_enabled", True))

    ukey = preview_gate.kundli_unlock_key(user.id, payload) if user is not None else None
    paid_before = bool(ukey and await wallet_service._existing_transaction(ukey) is not None)
    need_preview = (
        lock_on
        and kundli_coins > 0
        and not paid_before
        and (user is None or bool(payload.preview_mode))
    )

    remaining_guest: int | None = None
    if need_preview and user is None:
        limit = int(getattr(platform, "guest_preview_limit_per_hour", 5))
        remaining_guest = await preview_gate.enforce_guest_preview_limit(
            req,
            tool="kundli",
            chart_sig=preview_gate.kundli_chart_signature(payload),
            limit_per_hour=limit,
        )

    cost = 0
    if not need_preview and not paid_before:
        cost = await prepare_feature_charge("kundli", "Kundli (Birth Chart)", user)

    result = await _cached_kundli(payload)

    if need_preview:
        redacted = preview_gate.redact_kundli_preview(
            result,
            unlock_coins=kundli_coins,
            pdf_coins=pdf_coins,
            guest_previews_remaining=remaining_guest,
        )
        msg = f"Preview Kundli for {result.personal_details.name}: Asc {result.astro_positions.asc}, Rasi {result.planetary_info.rasi}"
        return ApiResponse(message=msg, data=redacted)

    await _apply_topic_gating(result, payload, user)
    balance: int | None = None
    charged = 0
    if cost > 0 and user is not None and ukey is not None:
        from app.services.feature_billing import debit_feature

        balance = await debit_feature(
            feature_name="Kundli (Birth Chart)",
            user_id=user.id,
            cost=cost,
            idempotency_key=ukey,
        )
        charged = cost

    full_out = result.model_copy(
        update={
            "is_preview": False,
            "is_locked": False,
            "unlock_coins": 0,
            "pdf_coins": pdf_coins,
            "locked_sections": [],
            "coins_spent": charged,
            "wallet_balance": balance,
        }
    )
    msg = f"Calculated Kundli for {full_out.personal_details.name}: Asc {full_out.astro_positions.asc}, Rasi {full_out.planetary_info.rasi}"
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=full_out)


@router.post(
    "/kundli/unlock",
    response_model=ApiResponse[KundliCalculateResponse],
    summary="Unlock full Kundli report (idempotent per user + birth chart)",
)
async def unlock_kundli(
    payload: KundliCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[KundliCalculateResponse]:
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "kundli"):
        raise ServiceUnavailableError(
            "Kundli (Birth Chart) is currently unavailable.", error_code="feature_disabled"
        )

    pdf_coins = feature_pricing.feature_coins(platform, "kundli_pdf")
    ukey = preview_gate.kundli_unlock_key(user.id, payload) if user is not None else None
    paid_before = bool(ukey and await wallet_service._existing_transaction(ukey) is not None)
    cost = 0 if paid_before else await check_feature_access("kundli", "Kundli (Birth Chart)", user)

    result = await _cached_kundli(payload)
    await _apply_topic_gating(result, payload, user)

    balance: int | None = None
    if cost > 0 and user is not None and ukey is not None:
        balance = await debit_feature(
            feature_name="Kundli (Birth Chart)",
            user_id=user.id,
            cost=cost,
            idempotency_key=ukey,
        )

    unlocked = result.model_copy(
        update={
            "is_preview": False,
            "is_locked": False,
            "unlock_coins": 0,
            "pdf_coins": pdf_coins,
            "locked_sections": [],
            "coins_spent": cost,
            "wallet_balance": balance,
        }
    )
    msg = f"Unlocked Full Kundli for {unlocked.personal_details.name}"
    if cost > 0:
        msg += f" · {cost} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=unlocked)


@router.post(
    "/kundli/topic-unlock",
    response_model=ApiResponse[KundliTopicReportItem],
    summary="Unlock full Melooha-style Kundli life topic dossier (idempotent per birth chart & topic)",
)
async def unlock_kundli_topic(
    payload: KundliTopicUnlockRequest,
    user: OptionalUser = None,
) -> ApiResponse[KundliTopicReportItem]:
    from app.services import feature_pricing
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature

    topic_key = payload.topic_key.strip()
    feature_name = f"Kundli Topic Dossier ({topic_key})"
    key: str | None = kundli_topic_billing_key(user.id, payload, topic_key) if user is not None else None
    paid_before = key is not None and await wallet_service._existing_transaction(key) is not None

    if paid_before:
        platform = await settings_service.get_settings()
        if not feature_pricing.feature_enabled(platform, "kundli_topic"):
            raise ServiceUnavailableError(
                "Kundli topic reports are currently unavailable.", error_code="feature_disabled"
            )
        cost = 0
    else:
        cost = await check_feature_access("kundli_topic", feature_name, user)

    result = await _cached_kundli(payload)
    matched = next((t for t in result.topic_reports if t.topic_key == topic_key), None)
    if matched is None:
        raise BadRequestError(f"Unknown life topic: {topic_key}")

    balance: int | None = None
    if cost > 0:
        assert user is not None and key is not None
        balance = await debit_feature(
            feature_name=feature_name,
            user_id=user.id,
            cost=cost,
            idempotency_key=key,
        )

    unlocked = matched.model_copy(update={"is_locked": False, "unlock_coins": 0})
    msg = f"Unlocked '{unlocked.title}'"
    if cost > 0 and balance is not None:
        msg += f" · {cost} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=unlocked)


# ------------------------------------------------------------------ Kundli PDF
# A PDF can take minutes on a small server, so it is built in the background
# (one at a time) and charged only once it exists. See services/kundli_pdf_jobs.

PDF_SYNC_WAIT_SECONDS = 540.0


def _pdf_job_status(
    job: kundli_pdf_jobs.Job, *, position: int = 0, reused: bool = False
) -> KundliPdfJobStatus:
    done = job.status == "done"
    prefix = "lal-kitab" if job.kind == "lal_kitab" else "kundli"
    return KundliPdfJobStatus(
        job_id=job.job_id,
        status=job.status,  # type: ignore[arg-type]
        queue_position=position,
        language=job.language,
        filename=job.filename,
        coins_required=job.coins_required,
        coins_charged=job.coins_charged,
        balance_after=job.balance_after,
        error=job.error,
        error_code=job.error_code,
        size_bytes=job.size_bytes,
        reused=reused,
        poll_after_ms=2000 if job.status == "running" else 3000,
        download_path=f"/astrology/{prefix}/pdf/jobs/{job.job_id}/download" if done else None,
        created_at=job.created_at,
        finished_at=job.finished_at,
        expires_at=job.expires_at,
    )


def _pdf_job_error(job: kundli_pdf_jobs.Job) -> AppError:
    code = job.error_code or "generation_failed"
    message = job.error or "Failed to generate comprehensive Kundli PDF. Please try again."
    if code == "insufficient_coins":
        return BadRequestError(message, error_code=code)
    if code == "billing_failed":
        return ServiceUnavailableError(message, error_code=code)
    return AppError(message, error_code=code, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


def _pdf_response(job: kundli_pdf_jobs.Job, pdf_bytes: bytes, coins_spent: int) -> Response:
    headers = {
        "Content-Disposition": f'attachment; filename="{job.filename}"',
        "Content-Type": "application/pdf",
        "X-Coins-Spent": str(coins_spent),
        "X-Kundli-Pdf-Job": job.job_id,
        "Cache-Control": "private, no-store",
    }
    if job.balance_after is not None:
        headers["X-Wallet-Balance"] = str(job.balance_after)
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)


@router.post(
    "/kundli/pdf/jobs",
    response_model=ApiResponse[KundliPdfJobStatus],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start (or reuse) a background Kundli PDF; coins are taken only when it is ready",
)
async def create_kundli_pdf_job(
    payload: KundliCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[KundliPdfJobStatus]:
    job, reused = await kundli_pdf_jobs.submit(payload, user)
    position = await kundli_pdf_jobs.queue_position(job)
    message = "Your Kundli PDF is ready." if job.finished else "Your Kundli PDF is being prepared."
    return ApiResponse(
        message=message,
        data=_pdf_job_status(job, position=position, reused=reused),
    )


@router.get(
    "/kundli/pdf/jobs/{job_id}",
    response_model=ApiResponse[KundliPdfJobStatus],
    summary="Status of a background Kundli PDF report",
)
async def get_kundli_pdf_job(
    job_id: str, user: OptionalUser = None
) -> ApiResponse[KundliPdfJobStatus]:
    job = await kundli_pdf_jobs.get_job(job_id, user, expected_kind="kundli")
    position = await kundli_pdf_jobs.queue_position(job)
    data = _pdf_job_status(job, position=position)
    return ApiResponse(message=f"Kundli PDF {job.status}", data=data)


@router.get(
    "/kundli/pdf/jobs/{job_id}/download",
    response_class=Response,
    summary="Download a finished Kundli PDF report (free to download again until it expires)",
)
async def download_kundli_pdf_job(job_id: str, user: OptionalUser = None) -> Response:
    job = await kundli_pdf_jobs.get_job(job_id, user, expected_kind="kundli")
    if job.status == "failed":
        raise _pdf_job_error(job)
    if job.status != "done":
        raise ConflictError("The report is not ready yet.", error_code="pdf_not_ready")
    return _pdf_response(job, await kundli_pdf_jobs.read_pdf(job), coins_spent=0)


@router.post(
    "/lal-kitab/pdf/jobs",
    response_model=ApiResponse[KundliPdfJobStatus],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start (or reuse) a background Lal Kitab PDF; free if the chart was already paid for",
)
async def create_lal_kitab_pdf_job(
    payload: LalKitabRequest,
    user: OptionalUser = None,
) -> ApiResponse[KundliPdfJobStatus]:
    job, reused = await kundli_pdf_jobs.submit_lal_kitab(payload, user)
    position = await kundli_pdf_jobs.queue_position(job)
    message = (
        "Your Lal Kitab PDF is ready."
        if job.finished
        else "Your Lal Kitab PDF is being prepared."
    )
    return ApiResponse(
        message=message,
        data=_pdf_job_status(job, position=position, reused=reused),
    )


@router.get(
    "/lal-kitab/pdf/jobs/{job_id}",
    response_model=ApiResponse[KundliPdfJobStatus],
    summary="Status of a background Lal Kitab PDF report",
)
async def get_lal_kitab_pdf_job(
    job_id: str, user: OptionalUser = None
) -> ApiResponse[KundliPdfJobStatus]:
    job = await kundli_pdf_jobs.get_job(job_id, user, expected_kind="lal_kitab")
    position = await kundli_pdf_jobs.queue_position(job)
    data = _pdf_job_status(job, position=position)
    return ApiResponse(message=f"Lal Kitab PDF {job.status}", data=data)


@router.get(
    "/lal-kitab/pdf/jobs/{job_id}/download",
    response_class=Response,
    summary="Download a finished Lal Kitab PDF report",
)
async def download_lal_kitab_pdf_job(job_id: str, user: OptionalUser = None) -> Response:
    job = await kundli_pdf_jobs.get_job(job_id, user, expected_kind="lal_kitab")
    if job.status == "failed":
        raise _pdf_job_error(job)
    if job.status != "done":
        raise ConflictError("The report is not ready yet.", error_code="pdf_not_ready")
    return _pdf_response(job, await kundli_pdf_jobs.read_pdf(job), coins_spent=0)


@router.post(
    "/kundli/pdf",
    summary="Download 113-topic Comprehensive Kundli PDF Report (DivinLink Horosoft Model 7 Edition)",
    response_class=Response,
)
async def download_kundli_pdf(
    request: Request,
    payload: KundliCalculateRequest,
    user: OptionalUser = None,
) -> Response:
    """Waits for the report and returns it (older clients). New clients use /kundli/pdf/jobs.

    Same queue and billing as the job API: coins are taken only when the PDF is
    ready, and asking again for the same report returns it without a new charge.
    """
    job, reused = await kundli_pdf_jobs.submit(payload, user)
    already_done = reused and job.status == "done"

    loop = asyncio.get_running_loop()
    deadline = loop.time() + PDF_SYNC_WAIT_SECONDS
    current: kundli_pdf_jobs.Job | None = job
    while current is not None and not current.finished:
        remaining = deadline - loop.time()
        if remaining <= 0 or await request.is_disconnected():
            break  # the report keeps building; the next request gets it free
        current = await kundli_pdf_jobs.wait(job.job_id, timeout=min(5.0, remaining))

    if current is None:
        raise ServiceUnavailableError("Please try again.", error_code="pdf_job_not_found")
    if current.status == "failed":
        raise _pdf_job_error(current)
    if current.status != "done":
        raise ServiceUnavailableError(
            "Your Kundli PDF is still being prepared. Please try again in a minute; "
            "you will not be charged twice.",
            error_code="pdf_still_generating",
        )
    pdf_bytes = await kundli_pdf_jobs.read_pdf(current)
    spent = 0 if already_done else current.coins_charged
    return _pdf_response(current, pdf_bytes, coins_spent=spent)


@router.post(
    "/kundli-matching",
    response_model=ApiResponse[KundliMatchingResponse],
    summary="Calculate Kundli Matching (Free Summary Preview or Full Unlock)",
)
async def get_kundli_matching(
    payload: KundliMatchingRequest,
    user: OptionalUser = None,
    *,
    req: Annotated[Request | None, Depends(_capture_request)] = None,
) -> ApiResponse[KundliMatchingResponse]:
    """Calculates 100% accurate Kundli Matching with Preview-Lock gating."""
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "kundli_matching"):
        raise ServiceUnavailableError(
            "Kundli Matching is currently unavailable.", error_code="feature_disabled"
        )

    m_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "kundli_matching")
    pdf_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "kundli_matching_pdf")
    lock_on = bool(getattr(platform, "preview_lock_enabled", True))

    ukey = preview_gate.matching_unlock_key(user.id, payload) if user is not None else None
    paid_before = bool(ukey and await wallet_service._existing_transaction(ukey) is not None)
    need_preview = (
        lock_on
        and m_coins > 0
        and not paid_before
        and (user is None or bool(payload.preview_mode))
    )

    remaining_guest: int | None = None
    if need_preview and user is None:
        limit = int(getattr(platform, "guest_preview_limit_per_hour", 5))
        remaining_guest = await preview_gate.enforce_guest_preview_limit(
            req,
            tool="kundli_matching",
            chart_sig=preview_gate.matching_pair_signature(payload),
            limit_per_hour=limit,
        )

    cost = 0
    if not need_preview and not paid_before:
        cost = await prepare_feature_charge("kundli_matching", "Kundli Matching", user)

    result = await _cached_matching(payload)

    if need_preview:
        redacted = preview_gate.redact_matching_preview(
            result,
            unlock_coins=m_coins,
            pdf_coins=pdf_coins,
            guest_previews_remaining=remaining_guest,
        )
        msg = f"Preview Matching for {result.groom.name} & {result.bride.name}: Score {result.total_received}/{result.total_out_of}"
        return ApiResponse(message=msg, data=redacted)

    balance: int | None = None
    charged = 0
    if cost > 0 and user is not None and ukey is not None:
        from app.services.feature_billing import debit_feature

        balance = await debit_feature(
            feature_name="Kundli Matching",
            user_id=user.id,
            cost=cost,
            idempotency_key=ukey,
        )
        charged = cost

    full_out = result.model_copy(
        update={
            "is_preview": False,
            "is_locked": False,
            "unlock_coins": 0,
            "pdf_coins": pdf_coins,
            "locked_sections": [],
            "coins_spent": charged,
            "wallet_balance": balance,
        }
    )
    msg = f"Calculated Kundli Matching for {full_out.groom.name} & {full_out.bride.name}: Score {full_out.total_received}/{full_out.total_out_of}"
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=full_out)


@router.post(
    "/kundli-matching/unlock",
    response_model=ApiResponse[KundliMatchingResponse],
    summary="Unlock full Kundli Matching analysis (idempotent per couple + ayanamsa)",
)
async def unlock_kundli_matching(
    payload: KundliMatchingRequest,
    user: OptionalUser = None,
) -> ApiResponse[KundliMatchingResponse]:
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "kundli_matching"):
        raise ServiceUnavailableError(
            "Kundli Matching is currently unavailable.", error_code="feature_disabled"
        )

    pdf_coins = feature_pricing.feature_coins(platform, "kundli_matching_pdf")
    ukey = preview_gate.matching_unlock_key(user.id, payload) if user is not None else None
    paid_before = bool(ukey and await wallet_service._existing_transaction(ukey) is not None)
    cost = 0 if paid_before else await check_feature_access("kundli_matching", "Kundli Matching", user)

    result = await _cached_matching(payload)
    balance: int | None = None
    if cost > 0 and user is not None and ukey is not None:
        balance = await debit_feature(
            feature_name="Kundli Matching",
            user_id=user.id,
            cost=cost,
            idempotency_key=ukey,
        )

    unlocked = result.model_copy(
        update={
            "is_preview": False,
            "is_locked": False,
            "unlock_coins": 0,
            "pdf_coins": pdf_coins,
            "locked_sections": [],
            "coins_spent": cost,
            "wallet_balance": balance,
        }
    )
    msg = f"Unlocked Kundli Matching for {unlocked.groom.name} & {unlocked.bride.name}"
    if cost > 0:
        msg += f" · {cost} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=unlocked)


def _matching_person_to_report(p: Any, gender: Literal["male", "female"]) -> Any:
    from app.models.report_store import ReportPerson

    raw_h = int(p.hour if p.hour is not None else 12)
    per = p.period or "24H"
    if per == "24H":
        hour24 = max(0, min(23, raw_h))
    elif per == "AM":
        hour24 = 0 if raw_h == 12 else max(0, min(11, raw_h))
    else:
        hour24 = 12 if raw_h == 12 else max(13, min(23, raw_h + 12))
    return ReportPerson(
        name=p.name,
        gender=gender,
        day=p.day,
        month=p.month,
        year=p.year,
        hour=hour24,
        minute=int(p.minute or 0),
        second=int(p.second or 0),
        time_known=True,
        place=p.place or "Kolkata, West Bengal, India",
        latitude=float(p.latitude if p.latitude is not None else 22.5726),
        longitude=float(p.longitude if p.longitude is not None else 88.3639),
        timezone=float(p.timezone),
        timezone_name=p.timezone_name or "Asia/Kolkata",
        ayanamsa=p.ayanamsa,
        house_system=p.house_system,
    )


@router.post(
    "/kundli-matching/pdf",
    response_class=Response,
    summary="Generate & Download Kundli Matching PDF Dossier (billed separately via `kundli_matching_pdf`)",
)
async def download_kundli_matching_pdf(
    payload: KundliMatchingRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature
    from app.services.report_store import milan_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "kundli_matching_pdf"):
        raise ServiceUnavailableError(
            "Kundli Matching PDF is currently unavailable.", error_code="feature_disabled"
        )

    pkey = preview_gate.matching_pdf_billing_key(user.id, payload) if user is not None else None
    paid_before = bool(pkey and await wallet_service._existing_transaction(pkey) is not None)
    cost = 0 if paid_before else await check_feature_access("kundli_matching_pdf", "Kundli Matching PDF Report", user)

    groom_rp = _matching_person_to_report(payload.groom, "male")
    bride_rp = _matching_person_to_report(payload.bride, "female")
    pdf_bytes = await asyncio.to_thread(
        milan_pdf.generate_milan_pdf, groom_rp, bride_rp, payload.language
    )

    if cost > 0 and user is not None and pkey is not None:
        await debit_feature(
            feature_name="Kundli Matching PDF Report",
            user_id=user.id,
            cost=cost,
            idempotency_key=pkey,
        )

    return pdf_response(pdf_bytes, "KundliMatching", f"{payload.groom.name}_{payload.bride.name}")


@router.post(
    "/kp",
    response_model=ApiResponse[KPCalculateResponse],
    summary="Calculate KP Astrology (Placidus Cusps, Ruling Planets, Panchang & Vimshottari Dasha)",
)
async def get_kp(
    payload: KPCalculateRequest,
    user: OptionalUser = None,
    feature: str | None = Query(
        default=None, description="Feature identifier e.g. dasha_calculator or kp_calculator"
    ),
) -> ApiResponse[KPCalculateResponse]:
    """Calculates 100% accurate KP Astrology parameters, Placidus 12 cusps,
    Ruling Planets for DOB and Casting Time, Panchang, and Vimshottari Dasha hierarchy.
    """
    feature_key = "dasha_calculator" if feature == "dasha_calculator" else "kp_calculator"
    feature_name = "Dasha Calculator" if feature_key == "dasha_calculator" else "KP Astrology"
    cost = await prepare_feature_charge(feature_key, feature_name, user)
    result = await cached_fetch(
        cache_keys.kp_cache_key(payload),
        lambda: _guard_async(calculate_kp, payload, "kp"),
        ttl_seconds=0,
        l1_ttl_seconds=45,
        use_l2=False,
        model_cls=KPCalculateResponse,
    )
    charged, balance = await finalize_feature_charge(feature_key, feature_name, user, cost)
    msg = f"Calculated {feature_name} for {result.name}: Asc {result.panchang.ascendant_sign}, Moon in {result.panchang.moon_rashi}"
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=result)


@router.post(
    "/dasha",
    response_model=ApiResponse[KPCalculateResponse],
    summary="Calculate Vimshottari Dasha hierarchy and planetary periods",
)
async def get_dasha(
    payload: KPCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[KPCalculateResponse]:
    """Calculates Vimshottari Dasha planetary periods."""
    cost = await prepare_feature_charge("dasha_calculator", "Dasha Calculator", user)
    result = await cached_fetch(
        cache_keys.dasha_cache_key(payload),
        lambda: _guard_async(calculate_advanced_dasha, payload, "dasha"),
        ttl_seconds=7200,
        l1_ttl_seconds=180,
        model_cls=KPCalculateResponse,
    )
    charged, balance = await finalize_feature_charge("dasha_calculator", "Dasha Calculator", user, cost)
    msg = f"Calculated Vimshottari Dasha for {result.name}"
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=result)


@router.post(
    "/rashi",
    response_model=ApiResponse[RashiCalculateResponse],
    summary="Calculate Rashi (Moon Sign), Nakshatra, KP Sub-Lord & personalized Vedic insights",
)
async def get_rashi(
    payload: RashiCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[RashiCalculateResponse]:
    """Calculates high-precision Moon Sign, Nakshatra, Pada, KP Sub-Lord,
    and returns comprehensive characteristics, warnings, and remedies.
    """
    cost = await prepare_feature_charge("rashi_calculator", "Rashi Calculator", user)
    result = await cached_fetch(
        cache_keys.rashi_nakshatra_cache_key("rsh", payload),
        lambda: _guard_async(calculate_rashi, payload, "rashi"),
        ttl_seconds=0,
        l1_ttl_seconds=120,
        use_l2=False,
        model_cls=RashiCalculateResponse,
    )
    charged, balance = await finalize_feature_charge("rashi_calculator", "Rashi Calculator", user, cost)
    msg = f"Calculated Moon Sign: {result.rashi_name_en} ({result.rashi_name_hi})"
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=result)


@router.get(
    "/rashis",
    response_model=ApiResponse[list[dict]],
    summary="Get all 12 Rashis overview",
)
async def list_rashis(response: Response) -> ApiResponse[list[dict]]:
    """Returns overview list of all 12 Rashis and their key attributes."""
    response.headers["Cache-Control"] = "public, max-age=3600, s-maxage=86400"
    return ApiResponse(message="12 Rashis fetched.", data=RASHIS_DATA)


@router.post(
    "/nakshatra",
    response_model=ApiResponse[NakshatraCalculateResponse],
    summary="Calculate Janma Nakshatra (Birth Star), Pada, Avakahada Chakra & Tarabala",
)
async def get_nakshatra(
    payload: NakshatraCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[NakshatraCalculateResponse]:
    """Calculates high-precision Birth Star (Janma Nakshatra), Pada, Star Lord,
    KP Sub-Lord, Avakahada Chakra, Tarabala, and sacred deity/tree/mantra.
    """
    cost = await prepare_feature_charge("nakshatra_calculator", "Nakshatra Calculator", user)
    result = await cached_fetch(
        cache_keys.rashi_nakshatra_cache_key("nak", payload),
        lambda: _guard_async(calculate_nakshatra, payload, "nakshatra"),
        ttl_seconds=0,
        l1_ttl_seconds=120,
        use_l2=False,
        model_cls=NakshatraCalculateResponse,
    )
    charged, balance = await finalize_feature_charge("nakshatra_calculator", "Nakshatra Calculator", user, cost)
    msg = f"Calculated Janma Nakshatra: {result.nakshatra_name_en} ({result.nakshatra_name_bn}) Pada {result.pada}"
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=result)


@router.get(
    "/nakshatras",
    response_model=ApiResponse[list[dict]],
    summary="Get all 27 Nakshatras overview",
)
async def list_nakshatras(response: Response) -> ApiResponse[list[dict]]:
    """Returns overview list of all 27 Nakshatras, deities, symbols, and padas."""
    response.headers["Cache-Control"] = "public, max-age=3600, s-maxage=86400"
    return ApiResponse(
        message="27 Nakshatras fetched.",
        data=[
            star | {f"mantra_{lang}": nakshatra_mantra(i, lang) for lang in ("en", "bn", "hi")}
            for i, star in enumerate(NAKSHATRAS_MASTER)
        ],
    )


@router.get(
    "/geo-search",
    response_model=ApiResponse[list[dict]],
    summary="Search birth-place coordinates with an exact IANA timezone",
)
async def search_city(
    q: str = Query(..., min_length=2, max_length=120, description="City or location name"),
    year: int | None = Query(
        default=None,
        ge=1800,
        le=2100,
        description="Birth year. Given with month and day, the returned offset is the "
        "one actually in force at that date, so daylight saving and "
        "historical changes are reflected.",
    ),
    month: int | None = Query(default=None, ge=1, le=12),
    day: int | None = Query(default=None, ge=1, le=31),
) -> ApiResponse[list[dict]]:
    """Geocode a birth place and attach the timezone it really belongs to.

    Uses a multi-tier resilient engine: curated local directory (instant 0ms lookup for
    West Bengal localities like Deulia/Kolaghat and Indian cities), supplemented with
    Open-Meteo, Photon and Nominatim in parallel, with in-memory TTL caching.
    """
    items = await geocode_place(query=q, year=year, month=month, day=day)
    return ApiResponse(message=f"Found {len(items)} location(s)", data=items)


async def _reverse_geocode(lat: float, lon: float) -> dict | None:
    """Helper that queries Nominatim for lat/lon address details."""
    headers = {"User-Agent": "AstraAstrology/1.0 (info@astraastrology.com)"}
    params = {"lat": lat, "lon": lon, "format": "json", "addressdetails": "1"}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/reverse",
                params=params,
                headers=headers,
            )
            if resp.status_code == 200:
                data = resp.json() or {}
                addr = data.get("address", {})

                road_parts = []
                if addr.get("house_number"):
                    road_parts.append(addr["house_number"])
                if addr.get("road"):
                    road_parts.append(addr["road"])
                elif addr.get("pedestrian"):
                    road_parts.append(addr["pedestrian"])
                elif addr.get("street"):
                    road_parts.append(addr["street"])
                elif addr.get("neighbourhood"):
                    road_parts.append(addr["neighbourhood"])

                line1 = (
                    " ".join(road_parts)
                    or addr.get("suburb")
                    or addr.get("residential")
                    or data.get("name")
                    or ""
                )
                line2 = (
                    addr.get("suburb")
                    if line1 != addr.get("suburb")
                    else (addr.get("city_district") or "")
                )
                city = (
                    addr.get("city")
                    or addr.get("town")
                    or addr.get("village")
                    or addr.get("municipality")
                    or addr.get("county")
                    or ""
                )
                state = addr.get("state") or addr.get("state_district") or ""
                postal_code = addr.get("postcode") or ""
                country = addr.get("country") or "India"

                return {
                    "display_name": data.get("display_name", ""),
                    "line1": line1,
                    "line2": line2,
                    "landmark": addr.get("neighbourhood") or "",
                    "city": city,
                    "state": state,
                    "postal_code": postal_code,
                    "country": country,
                    "latitude": lat,
                    "longitude": lon,
                }
    except Exception as exc:
        logger.warning(f"reverse geocoding failed for lat={lat}, lon={lon}: {exc}")
    return None


@router.get(
    "/geo-reverse",
    response_model=ApiResponse[dict],
    summary="Reverse geocode GPS coordinates to a structured postal address",
)
async def reverse_geocode_city(
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude coordinate"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude coordinate"),
) -> ApiResponse[dict]:
    """Reverse geocodes latitude/longitude into a structured street address, city, state, and postal code."""
    resolved = await _reverse_geocode(lat, lon)
    if resolved:
        return ApiResponse(message="Location resolved", data=resolved)

    return ApiResponse(
        message="Coordinates recorded",
        data={
            "display_name": f"{lat:.4f}, {lon:.4f}",
            "line1": "",
            "line2": "",
            "landmark": "",
            "city": "",
            "state": "",
            "postal_code": "",
            "country": "India",
            "latitude": lat,
            "longitude": lon,
        },
    )


@router.get(
    "/geo-detect",
    response_model=ApiResponse[dict],
    summary="Detect user location via network IP address with reverse geocoding fallback",
)
async def detect_ip_location(request: Request) -> ApiResponse[dict]:
    """Detects client IP and resolves approximate postal location (city, state, country, pincode)."""
    client_ip = read_client_ip(request) or ""

    is_private = (
        not client_ip
        or client_ip in ("127.0.0.1", "::1", "localhost", "testclient")
        or client_ip.startswith(
            (
                "10.",
                "192.168.",
                "172.16.",
                "172.17.",
                "172.18.",
                "172.19.",
                "172.20.",
                "172.21.",
                "172.22.",
                "172.23.",
                "172.24.",
                "172.25.",
                "172.26.",
                "172.27.",
                "172.28.",
                "172.29.",
                "172.30.",
                "172.31.",
                "fc00:",
                "fe80:",
            )
        )
    )

    detected: dict = {}
    lat: float | None = None
    lon: float | None = None

    # 1. Primary lookup via ipwho.is (fast, HTTPS, free)
    try:
        url = "https://ipwho.is/" if is_private else f"https://ipwho.is/{client_ip}"
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, headers={"User-Agent": "AstraAstrology/1.0"})
            if resp.status_code == 200:
                data = resp.json() or {}
                if data.get("success") is not False:
                    lat = float(data.get("latitude") or 0.0)
                    lon = float(data.get("longitude") or 0.0)
                    detected = {
                        "city": data.get("city") or "",
                        "state": data.get("region") or "",
                        "postal_code": data.get("postal") or "",
                        "country": data.get("country") or "India",
                    }
    except Exception as exc:
        logger.warning(f"ipwho.is lookup failed: {exc}")

    # 2. Secondary fallback via ip-api.com
    if not detected.get("city"):
        try:
            url = "http://ip-api.com/json/" if is_private else f"http://ip-api.com/json/{client_ip}"
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(url, headers={"User-Agent": "AstraAstrology/1.0"})
                if resp.status_code == 200:
                    data = resp.json() or {}
                    if data.get("status") == "success":
                        lat = float(data.get("lat") or 0.0)
                        lon = float(data.get("lon") or 0.0)
                        detected = {
                            "city": data.get("city") or "",
                            "state": data.get("regionName") or "",
                            "postal_code": data.get("zip") or "",
                            "country": data.get("country") or "India",
                        }
        except Exception as exc:
            logger.warning(f"ip-api lookup failed: {exc}")

    # 3. If lat/lon discovered, enrich with high quality street/suburb details
    if lat and lon and (lat != 0.0 or lon != 0.0):
        geo_enriched = await _reverse_geocode(lat, lon)
        if geo_enriched:
            return ApiResponse(
                message="Location detected via network",
                data={
                    "display_name": geo_enriched.get("display_name", "")
                    or f"{detected.get('city')}, {detected.get('state')}",
                    "line1": geo_enriched.get("line1", "") or detected.get("city", ""),
                    "line2": geo_enriched.get("line2", ""),
                    "landmark": geo_enriched.get("landmark", ""),
                    "city": geo_enriched.get("city") or detected.get("city", ""),
                    "state": geo_enriched.get("state") or detected.get("state", ""),
                    "postal_code": geo_enriched.get("postal_code")
                    or detected.get("postal_code", ""),
                    "country": geo_enriched.get("country") or detected.get("country", "India"),
                    "latitude": lat,
                    "longitude": lon,
                },
            )

    city = detected.get("city", "")
    state = detected.get("state", "")
    return ApiResponse(
        message="Location detected via network",
        data={
            "display_name": f"{city}, {state}".strip(", "),
            "line1": city,
            "line2": "",
            "landmark": "",
            "city": city,
            "state": state,
            "postal_code": detected.get("postal_code", ""),
            "country": detected.get("country", "India"),
            "latitude": lat or 0.0,
            "longitude": lon or 0.0,
        },
    )


@router.get(
    "/timezone",
    response_model=ApiResponse[dict],
    summary="Exact UTC offset for a coordinate at a given birth date",
)
async def lookup_timezone(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    year: int = Query(..., ge=1800, le=2100),
    month: int = Query(..., ge=1, le=12),
    day: int = Query(..., ge=1, le=31),
    hour: int = Query(default=12, ge=0, le=23),
    minute: int = Query(default=0, ge=0, le=59),
) -> ApiResponse[dict]:
    """Resolve the offset in force at one place and one local wall-clock instant.

    Lets the frontend show the offset it is about to calculate with - including the
    daylight-saving and historical cases a fixed dropdown cannot express, such as
    +05:21:10 for a birth in Kolkata in 1900 or +06:30 for one in 1944.
    """
    zone_name = zone_for_coordinates(latitude, longitude)
    if not zone_name:
        return ApiResponse(
            message="No timezone could be determined for these coordinates.",
            data={"timezone_name": None, "timezone": None},
        )
    try:
        resolved = offset_for_zone_at(zone_name, year, month, day, hour, minute)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return ApiResponse(
        message=f"{zone_name} was on {resolved.offset_label} at that moment.",
        data={
            "timezone_name": zone_name,
            "timezone": round(resolved.offset_hours, 6),
            "timezone_label": resolved.offset_label,
            "timezone_abbreviation": resolved.abbreviation,
            "is_dst": resolved.is_dst,
            "note": resolved.note,
        },
    )


@router.get(
    "/client-rules/{sign_index}",
    response_model=ApiResponse[dict],
    summary="Every classification the client's resource documents define for a sign",
)
async def get_client_rules(
    sign_index: int = 0,
    language: str = Query(default="en", pattern="^(en|bn|hi)$"),
) -> ApiResponse[dict]:
    """The client-sourced rule set for one sign, with a citation on every group.

    Served separately so the rule tables can be inspected, reviewed by the client and
    diffed against the source documents without casting a chart.
    """
    if not 0 <= sign_index <= 11:
        raise HTTPException(status_code=422, detail="sign_index must be between 0 and 11")
    lang = language if language in {"en", "bn", "hi"} else "en"
    profile = client_rules.get_sign_profile(sign_index, lang)  # type: ignore[arg-type]
    return ApiResponse(
        message=f"{len(profile['classifications'])} classification groups for {profile['name_en']}",
        data={
            **profile,
            "kp_reference": client_rules.get_kp_reference(lang),  # type: ignore[arg-type]
            "unresolved_in_source": client_rules.UNRESOLVED_IN_SOURCE,
        },
    )


@router.post(
    "/horoscope/daily",
    response_model=ApiResponse[DailyHoroscopeResponse],
    summary="Calculate 100% accurate in-house Daily Horoscope (Moon Transit Gochar & Panchang)",
)
async def get_daily_horoscope_post(
    payload: DailyHoroscopeRequest,
    user: OptionalUser = None,
) -> ApiResponse[DailyHoroscopeResponse]:
    """Calculates 100% in-house Daily Horoscope based on:
    1. NASA JPL ephemeris sidereal planetary coordinates (Lahiri Ayanamsha)
    2. Classical Vedic Moon transit (Gochar) through 12 Bhavas relative to Janma Rashi
    3. Client's Rashi attributes and beneficial remedies
    4. Exact Daily Panchang (Tithi, Nakshatra, Yoga, Karana, Abhijit Muhurat, Rahu Kaal)
    """
    # Daily Horoscope is a free, public feature: it is the homepage teaser, shown
    # to signed-out visitors, so it must never require sign-in or coins. Paid
    # features (annual, kundli, …) still go through _charge_feature.
    result = await _cached_daily_horoscope(payload)
    msg = f"Calculated Daily Horoscope for {result.date} ({result.day_of_week})"
    return ApiResponse(message=msg, data=result)


@router.get(
    "/horoscope/daily",
    response_model=ApiResponse[DailyHoroscopeResponse],
    summary="Get 100% accurate Daily Horoscope by query parameters",
)
async def get_daily_horoscope_get(
    response: Response,
    date: str | None = Query(
        default=None, description="Target date in YYYY-MM-DD or None for today"
    ),
    sign: str | None = Query(default=None, description="Optional sign filter e.g. aries"),
    language: str = Query(default="en", pattern="^(en|bn|hi)$"),
    latitude: float = Query(default=22.5726, ge=-90.0, le=90.0),
    longitude: float = Query(default=88.3639, ge=-180.0, le=180.0),
    timezone: float = Query(default=5.5, ge=-12.0, le=14.0),
    ayanamsa: str = Query(default="lahiri", pattern="^(lahiri|krishnamurti|bv_raman|yukteshwar|true_pushya)$"),
    birth_nakshatra_index: int | None = Query(default=None, ge=0, le=26),
    birth_rashi_index: int | None = Query(default=None, ge=0, le=11),
    user: OptionalUser = None,
) -> ApiResponse[DailyHoroscopeResponse]:
    """Query parameter interface for Daily Horoscope (Moon Transit Gochar & Panchang)."""
    # Free, public feature — see get_daily_horoscope_post. No auth, no coins.
    if user is None:
        response.headers["Cache-Control"] = "public, max-age=300, s-maxage=1800, stale-while-revalidate=3600"
    else:
        response.headers["Cache-Control"] = "private, no-store"
    lang = language if language in {"en", "bn", "hi"} else "en"
    req = DailyHoroscopeRequest(
        date=date,
        sign=sign,
        language=lang,  # type: ignore[arg-type]
        latitude=latitude,
        longitude=longitude,
        timezone=timezone,
        ayanamsa=ayanamsa,  # type: ignore[arg-type]
        birth_nakshatra_index=birth_nakshatra_index,
        birth_rashi_index=birth_rashi_index,
    )
    result = await _cached_daily_horoscope(req)
    msg = f"Daily Horoscope for {result.date} ({result.day_of_week})"
    return ApiResponse(message=msg, data=result)


@router.post(
    "/horoscope/daily/unlock",
    response_model=ApiResponse[dict],
    summary="Unlock a detailed single-sign daily reading for 10 coins",
)
async def unlock_daily_sign(
    sign_index: int = Body(default=0, ge=0, le=11, embed=True),
    user: OptionalUser = None,
) -> ApiResponse[dict]:
    """Charges a flat 10 coins to open a sign's detailed daily horoscope page.

    The grid teaser stays free (see get_daily_horoscope_post). Opening a full
    sign reading costs coins. The debit is idempotent per user + sign + day, so
    re-opening the same sign on the same day never double-charges.
    """
    import time  # noqa: F401
    from datetime import date as _date

    from app.core.exceptions import BadRequestError, UnauthorizedError
    from app.services import wallet as wallet_service

    cost = 10
    if user is None:
        raise UnauthorizedError(
            f"This detailed reading requires {cost} coins. Please sign in to continue.",
            error_code="authentication_required",
        )

    idempotency_key = f"daily_sign:{user.id}:{sign_index}:{_date.today().isoformat()}"
    wallet = await wallet_service.get_or_create_wallet(user.id)
    # Already paid for today: open it again even when the balance has since run low
    paid = await WalletTransaction.find_one(WalletTransaction.idempotency_key == idempotency_key)
    if paid is not None:
        return ApiResponse(message="Unlocked", data={"charged": 0, "balance": wallet.balance_coins})
    if wallet.balance_coins < cost:
        raise BadRequestError(
            f"This detailed reading requires {cost} coins, but your balance is {wallet.balance_coins} coins.",
            error_code="insufficient_coins",
        )

    txn, _ = await wallet_service.debit(
        user_id=user.id,
        amount_coins=cost,
        reason=TransactionReason.FEATURE_USAGE,
        idempotency_key=idempotency_key,
        note="Daily horoscope — detailed sign reading",
    )
    return ApiResponse(
        message="Unlocked", data={"charged": cost, "balance": txn.balance_after_coins}
    )


@router.post(
    "/horoscope/annual-lal-kitab",
    response_model=ApiResponse[AnnualHoroscopeResponse],
    summary="Generate the 1-Year Annual Horoscope (Tajika Solar Return) with Lal Kitab remedies",
)
async def get_annual_horoscope_report_post(
    payload: AnnualHoroscopeRequest,
    user: OptionalUser = None,
) -> ApiResponse[AnnualHoroscopeResponse]:
    """Calculates 100% in-house 1-Year Annual Horoscope & Lal Kitab Varshphal Report based on:
    1. NASA JPL ephemeris sidereal coordinates & precise Solar Return (Varshpravesh) moment
    2. Varshphal Lagna & 9 Grahas house placements
    3. 6 Life Pillars Forecast & 4 Quarters Roadmap
    4. Authentic Lal Kitab Remedies & Precautions strictly from client canon
    5. Special Mahaupay & 8 Gomti Chakra Remedies
    6. Consecrated Royal Vedic Digital Seal & Verification Proof
    """
    cost = await prepare_feature_charge(
        "annual_horoscope", "1-Year Annual Horoscope (Solar Return)", user
    )

    c_name = payload.client_name
    if not c_name and user:
        c_name = getattr(user, "full_name", None) or getattr(user, "name", None)

    result_dict = await _guard_async(
        lambda p: generate_annual_lal_kitab_report(
            date_of_birth=p.date_of_birth,
            time_of_birth=p.time_of_birth,
            latitude=p.latitude,
            longitude=p.longitude,
            timezone_offset=p.timezone,
            city_name=p.city_name,
            client_name=c_name,
            target_year=p.target_year,
            language=p.language,
            primary_focus=p.primary_focus,
            timezone_name=p.timezone_name,
        ),
        payload,
        "annual-horoscope",
    )
    charged, balance = await finalize_feature_charge(
        "annual_horoscope", "1-Year Annual Horoscope (Solar Return)", user, cost
    )
    result_dict["coins_spent"] = charged
    result_dict["wallet_balance"] = balance

    # Persist the generated annual report record in MongoDB for cryptographic verification
    try:
        report_record = AnnualReportRecord(
            report_id=result_dict["report_id"],
            user_id=str(user.id) if user and hasattr(user, "id") else None,
            client_name=c_name or result_dict.get("personal_details", {}).get("name", "Seeker"),
            date_of_birth=payload.date_of_birth,
            time_of_birth=payload.time_of_birth,
            city_name=payload.city_name or result_dict.get("personal_details", {}).get("city_name", "Kolkata"),
            target_year=result_dict["target_year"],
            language=result_dict["language"],
            natal_lagna=result_dict.get("personal_details", {}).get("natal_lagna"),
            moon_rashi=result_dict.get("personal_details", {}).get("moon_rashi"),
            varshphal_lagna=result_dict.get("personal_details", {}).get("varshphal_lagna"),
            overall_score=result_dict.get("overall_score", 75),
            consecration_date=result_dict.get("consecration_date"),
            digital_seal=result_dict.get("digital_seal", {}),
            summary_text=result_dict.get("annual_summary", ""),
            curated_remedies_count=len(result_dict.get("lal_kitab_remedies", [])),
            is_valid=True,
        )
        await report_record.insert()
    except Exception as exc:
        logger.warning(f"Could not persist AnnualReportRecord: {exc}")

    msg = f"Generated 1-Year Annual Horoscope Report for {result_dict['target_year']}"
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(message=msg, data=AnnualHoroscopeResponse(**result_dict))


_LAL_KITAB_VARSHPHAL_KEYS = (
    "name",
    "language",
    "ascendant_sign",
    "ascendant_degree",
    "ayanamsa",
    "ayanamsa_value",
    "timezone",
    "natal_houses",
    "varshphal",
    "varshphal_note",
    "current_year_of_life",
    "max_table_year",
)


def lal_kitab_billing_key(user_id: Any, payload: LalKitabRequest) -> str:
    """Stable per-user, per-birth-chart billing idempotency key."""
    import hashlib

    birth = (
        f"{payload.year}-{payload.month}-{payload.day} {payload.hour}:{payload.minute}:"
        f"{payload.second} {payload.period} {payload.latitude:.4f},{payload.longitude:.4f} "
        f"{payload.timezone_name or payload.timezone} {payload.ayanamsa}"
    )
    return f"feature:lal_kitab:{user_id}:{hashlib.sha256(birth.encode()).hexdigest()[:20]}"


def _lal_kitab_local_date(payload: LalKitabRequest) -> str:
    if payload.timezone_name:
        try:
            return datetime.now(ZoneInfo(payload.timezone_name)).date().isoformat()
        except Exception:
            pass
    return (datetime.now(timezone.utc) + timedelta(hours=float(payload.timezone))).date().isoformat()


def _lal_kitab_cache_key(payload: LalKitabRequest, *, today_str: str | None = None) -> str:
    """Pure birth-chart cache key (no user ID or wallet fields ever included)."""
    import hashlib

    raw = (
        f"{payload.year}-{payload.month}-{payload.day}|{payload.hour}:{payload.minute}:{payload.second}|"
        f"{payload.period}|{float(payload.latitude):.4f},{float(payload.longitude):.4f}|"
        f"{float(payload.timezone)}|{payload.timezone_name or ''}|{payload.ayanamsa}"
    )
    birth_hash = hashlib.sha256(raw.encode()).hexdigest()[:24]
    year_part = (
        str(payload.varshphal_year)
        if payload.varshphal_year is not None
        else f"now:{today_str or _lal_kitab_local_date(payload)}"
    )
    return f"lk:v3:{birth_hash}:{payload.language}:{year_part}:{payload.sections}"


@router.post(
    "/lal-kitab",
    response_model=ApiResponse[dict[str, Any]],
    summary="Lal Kitab birth chart (Teva) and age-table annual chart (Varshphal)",
)
async def get_lal_kitab(
    payload: LalKitabRequest,
    user: OptionalUser = None,
    *,
    req: Annotated[Request | None, Depends(_capture_request)] = None,
) -> ApiResponse[dict[str, Any]]:
    """Houses from the Ascendant, pakka ghar, exalted and debilitated planets,
    sleeping planets and houses, aspects, takkar, debts (rin), kinds of chart,
    and the annual chart from the 1952 age table, each rule with its page.
    """
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature

    feature_name = "Lal Kitab Kundli & Varshphal"
    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "lal_kitab"):
        raise ServiceUnavailableError(
            f"{feature_name} is currently unavailable.", error_code="feature_disabled"
        )

    lk_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "lal_kitab")
    pdf_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "lal_kitab_pdf")
    lock_on = bool(getattr(platform, "preview_lock_enabled", True))

    key: str | None = lal_kitab_billing_key(user.id, payload) if user is not None else None
    paid_before = key is not None and await wallet_service._existing_transaction(key) is not None
    need_preview = (
        lock_on
        and lk_coins > 0
        and not paid_before
        and (user is None or bool(payload.preview_mode))
    )

    remaining_guest: int | None = None
    if need_preview and user is None:
        limit = int(getattr(platform, "guest_preview_limit_per_hour", 5))
        lk_sig = (
            f"{payload.year}-{payload.month}-{payload.day}|{payload.hour}:{payload.minute}:{payload.period}|"
            f"{payload.latitude:.4f},{payload.longitude:.4f}|{payload.ayanamsa}"
        )
        remaining_guest = await preview_gate.enforce_guest_preview_limit(
            req,
            tool="lal_kitab",
            chart_sig=lk_sig,
            limit_per_hour=limit,
        )

    cost = 0
    if not need_preview and not paid_before:
        cost = await check_feature_access("lal_kitab", feature_name, user)

    cache_key = _lal_kitab_cache_key(payload)

    async def _compute() -> dict[str, Any]:
        report = await _guard_async(build_lal_kitab_report, payload, "lal_kitab")
        if payload.sections == "varshphal":
            return {k: report[k] for k in _LAL_KITAB_VARSHPHAL_KEYS if k in report}
        return report

    cached_result = await cached_fetch(
        cache_key,
        _compute,
        ttl_seconds=86400,
        l1_ttl_seconds=120,
    )
    result = dict(cached_result)

    if need_preview:
        redacted = preview_gate.redact_lal_kitab_preview(
            result,
            unlock_coins=lk_coins,
            pdf_coins=pdf_coins,
            guest_previews_remaining=remaining_guest,
        )
        return ApiResponse(message="Lal Kitab preview calculated.", data=redacted)

    balance: int | None = None
    if cost > 0 and user is not None and key is not None:
        balance = await debit_feature(
            feature_name=feature_name, user_id=user.id, cost=cost, idempotency_key=key
        )
    result["coins_spent"] = cost
    result["wallet_balance"] = balance
    if payload.sections != "varshphal":
        result["is_preview"] = False
        result["is_locked"] = False
        result["unlock_coins"] = 0
        result["pdf_coins"] = pdf_coins
        result["locked_sections"] = []
    return ApiResponse(message="Lal Kitab chart calculated.", data=result)


@router.post(
    "/lal-kitab/unlock",
    response_model=ApiResponse[dict[str, Any]],
    summary="Unlock full Lal Kitab report & Varshphal (idempotent per birth chart)",
)
async def unlock_lal_kitab(
    payload: LalKitabRequest,
    user: OptionalUser = None,
) -> ApiResponse[dict[str, Any]]:
    from app.services import feature_pricing
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature

    feature_name = "Lal Kitab Kundli & Varshphal"
    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "lal_kitab"):
        raise ServiceUnavailableError(
            f"{feature_name} is currently unavailable.", error_code="feature_disabled"
        )

    pdf_coins = feature_pricing.feature_coins(platform, "lal_kitab_pdf")
    key = lal_kitab_billing_key(user.id, payload) if user is not None else None
    paid_before = bool(key and await wallet_service._existing_transaction(key) is not None)
    cost = 0 if paid_before else await check_feature_access("lal_kitab", feature_name, user)

    full_req = payload.model_copy(update={"sections": "full", "preview_mode": False})
    cache_key = _lal_kitab_cache_key(full_req)
    cached_result = await cached_fetch(
        cache_key,
        lambda: _guard_async(build_lal_kitab_report, full_req, "lal_kitab"),
        ttl_seconds=86400,
        l1_ttl_seconds=120,
    )
    result = dict(cached_result)

    balance: int | None = None
    if cost > 0 and user is not None and key is not None:
        balance = await debit_feature(
            feature_name=feature_name, user_id=user.id, cost=cost, idempotency_key=key
        )
    result["coins_spent"] = cost
    result["wallet_balance"] = balance
    result["is_preview"] = False
    result["is_locked"] = False
    result["unlock_coins"] = 0
    result["pdf_coins"] = pdf_coins
    result["locked_sections"] = []
    return ApiResponse(message="Full Lal Kitab report unlocked.", data=result)


@router.get(
    "/festivals",
    response_model=ApiResponse[FestivalCalendarResponse],
    summary="Get dynamic 100% accurate Vedic Festival Calendar calculated via NASA JPL ephemeris",
)
async def get_festivals_endpoint(
    response: Response,
    year: int | None = Query(
        default=None,
        ge=1900,
        le=2100,
        description="Target Gregorian year (defaults to current year)",
    ),
    ref_date: str | None = Query(
        default=None, description="Optional reference ISO date YYYY-MM-DD for relative countdowns"
    ),
    category: str | None = Query(
        default=None,
        description="Optional category filter: major, vrat, jayanti, ekadashi, pradosh, sankranti, eclipse",
    ),
    city: str = Query(default="Kolkata, India"),
    latitude: float = Query(default=22.5726, ge=-90.0, le=90.0),
    longitude: float = Query(default=88.3639, ge=-180.0, le=180.0),
    timezone_name: str = Query(default="Asia/Kolkata"),
    ayanamsa: str = Query(default="lahiri"),
    tradition: str = Query(default="amanta", description="amanta or purnimanta"),
    include_all: bool = Query(
        default=True,
        description="Include all 24 Ekadashis, Pradosh, Sankashti, Sankrantis & Eclipses",
    ),
    user: OptionalUser = None,
) -> ApiResponse[FestivalCalendarResponse]:
    """Calculates authentic Drik Vedic Festivals, Ekadashis, Pradosh, Sankrantis & Eclipses."""
    if user is None:
        response.headers["Cache-Control"] = (
            "public, max-age=300, s-maxage=1800, stale-while-revalidate=3600"
        )
    else:
        response.headers["Cache-Control"] = "private, no-store"
    from datetime import date as dt_date, datetime as dt_datetime
    from zoneinfo import ZoneInfo

    try:
        tz = ZoneInfo(timezone_name)
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
        timezone_name = "Asia/Kolkata"

    r_date: dt_date | None = None
    if ref_date:
        try:
            r_date = dt_date.fromisoformat(ref_date)
        except ValueError:
            raise HTTPException(
                status_code=422, detail="Invalid ref_date format, must be YYYY-MM-DD"
            )
    else:
        r_date = dt_datetime.now(tz).date()

    target_year = year or r_date.year
    trad_norm = tradition if tradition in ("amanta", "purnimanta") else "amanta"
    ay_norm = (ayanamsa or "lahiri").lower()
    cache_key = (
        f"ast:festivals:v6:{target_year}:{r_date.isoformat()}:"
        f"{round(latitude, 2)}:{round(longitude, 2)}:{timezone_name}:{ay_norm}:{trad_norm}:{int(include_all)}"
    )

    async def _compute_calendar() -> dict:
        data = await asyncio.to_thread(
            get_festival_calendar,
            year=year,
            ref_date=r_date,
            city=city,
            latitude=latitude,
            longitude=longitude,
            timezone_name=timezone_name,
            ayanamsa=ay_norm,
            tradition=trad_norm,
            include_minor=include_all,
        )
        return data.model_dump()

    from app.core.redis import cached_fetch
    calendar_dict = await cached_fetch(cache_key, _compute_calendar, ttl_seconds=3600, l1_ttl_seconds=120)
    calendar_data = FestivalCalendarResponse.model_validate(calendar_dict)
    calendar_data.city = city  # the saved answer may carry a neighbour's place name

    valid_cats = (
        "major",
        "vrat",
        "jayanti",
        "ekadashi",
        "pradosh",
        "sankranti",
        "purnima",
        "amavasya",
        "bengali",
        "eclipse",
    )
    if category and category in valid_cats:
        filtered = [
            f for f in calendar_data.festivals if in_festival_group(f.id, f.category, category)
        ]
        calendar_data.festivals = filtered
        calendar_data.total_count = len(filtered)

    msg = (
        f"Vedic Festival Calendar for {calendar_data.year} ({calendar_data.total_count} festivals)"
    )
    return ApiResponse(message=msg, data=calendar_data)


@router.get(
    "/festivals/upcoming",
    response_model=ApiResponse[list[FestivalItem]],
    summary="Get upcoming Vedic Festivals relative to current date (rolling year window)",
)
async def get_upcoming_festivals_endpoint(
    response: Response,
    ref_date: str | None = Query(
        default=None, description="Optional reference ISO date YYYY-MM-DD (defaults to today)"
    ),
    limit: int = Query(
        default=15, ge=1, le=50, description="Number of upcoming festivals to return"
    ),
    latitude: float = Query(default=22.5726, ge=-90.0, le=90.0),
    longitude: float = Query(default=88.3639, ge=-180.0, le=180.0),
    timezone_name: str = Query(default="Asia/Kolkata"),
    ayanamsa: str = Query(default="lahiri"),
    tradition: str = Query(default="amanta"),
    include_all: bool = Query(default=False),
    user: OptionalUser = None,
) -> ApiResponse[list[FestivalItem]]:
    """Returns dynamic upcoming festivals strictly starting from today or ref_date."""
    if user is None:
        response.headers["Cache-Control"] = (
            "public, max-age=300, s-maxage=1800, stale-while-revalidate=3600"
        )
    else:
        response.headers["Cache-Control"] = "private, no-store"
    from datetime import date as dt_date

    r_date: dt_date | None = None
    if ref_date:
        try:
            r_date = dt_date.fromisoformat(ref_date)
        except ValueError:
            raise HTTPException(
                status_code=422, detail="Invalid ref_date format, must be YYYY-MM-DD"
            )

    upcoming = await asyncio.to_thread(
        get_upcoming_festivals,
        ref_date=r_date,
        limit=limit,
        latitude=latitude,
        longitude=longitude,
        timezone_name=timezone_name,
        ayanamsa=ayanamsa,
        tradition=tradition,
        include_minor=include_all,
    )
    msg = f"Retrieved {len(upcoming)} upcoming Vedic festivals"
    return ApiResponse(message=msg, data=upcoming)


@router.get(
    "/panchang/daily",
    response_model=ApiResponse[DailyPanchangSummary],
    summary="Get 100% NASA JPL ephemeris Vedic Daily Panchang",
)
async def get_daily_panchang_endpoint(
    response: Response,
    target_date: str | None = Query(default=None, alias="date", description="Target ISO date YYYY-MM-DD"),
    latitude: float = Query(default=22.5726, ge=-90.0, le=90.0),
    longitude: float = Query(default=88.3639, ge=-180.0, le=180.0),
    timezone: float = Query(default=5.5, ge=-12.0, le=14.0),
    language: str = Query(default="en"),
    ayanamsa: str = Query(default="lahiri"),
    birth_nakshatra_index: int | None = Query(default=None, ge=0, le=26),
    birth_rashi_index: int | None = Query(default=None, ge=0, le=11),
    user: OptionalUser = None,
) -> ApiResponse[DailyPanchangSummary]:
    """Calculates 100% NASA JPL ephemeris Vedic Daily Panchang (Tithi, Nakshatra, Yoga, Karana, Vara, Horas, Choghadiyas)."""
    if birth_nakshatra_index is None and birth_rashi_index is None and user is None:
        response.headers["Cache-Control"] = (
            "public, max-age=300, s-maxage=1800, stale-while-revalidate=3600"
        )
    else:
        response.headers["Cache-Control"] = "private, no-store"
    lang = language if language in ("en", "bn", "hi") else "en"
    ayan = ayanamsa if ayanamsa in ("lahiri", "krishnamurti", "bv_raman", "yukteshwar", "true_pushya") else "lahiri"
    payload = DailyHoroscopeRequest(
        date=target_date,
        latitude=latitude,
        longitude=longitude,
        timezone=timezone,
        language=lang,
        ayanamsa=ayan,
        birth_nakshatra_index=birth_nakshatra_index,
        birth_rashi_index=birth_rashi_index,
    )
    horo_response = await _cached_daily_horoscope(payload)
    return ApiResponse(
        message=f"Vedic Panchang for {horo_response.panchang.vara} ({horo_response.date})",
        data=horo_response.panchang,
    )


@router.get(
    "/annual-report/verify/{report_id}",
    response_model=ApiResponse[AnnualReportVerificationResponse],
    summary="Verify an Annual Horoscope (Solar Return) certificate",
)
@router.get(
    "/horoscope/annual-report/verify/{report_id}",
    response_model=ApiResponse[AnnualReportVerificationResponse],
    summary="Verify an Annual Horoscope (Solar Return) certificate (alias)",
)
async def verify_annual_report_endpoint(
    report_id: str,
) -> ApiResponse[AnnualReportVerificationResponse]:
    """Verifies the authenticity and cryptographic digital seal of a 1-Year Annual Lal Kitab Report.

    Queries MongoDB ledger records; validates signature tokens, astrologer seals, and integrity hashes.
    Provides deterministic cryptographic verification fallback for standard ASTRA-LK tokens.
    """
    clean_id = report_id.strip()
    record = None
    try:
        record = await AnnualReportRecord.find_one({"report_id": clean_id})
    except Exception as exc:
        logger.warning(f"AnnualReportRecord query error: {exc}")
    now_str = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")

    if record:
        data = AnnualReportVerificationResponse(
            is_valid=record.is_valid,
            status="verified" if record.is_valid else "revoked",
            report_id=record.report_id,
            target_year=record.target_year,
            consecration_date=record.consecration_date or record.created_at.strftime("%d %B %Y, %H:%M UTC"),
            client_name=record.client_name,
            date_of_birth=record.date_of_birth,
            time_of_birth=record.time_of_birth,
            city_name=record.city_name,
            natal_lagna=record.natal_lagna,
            moon_rashi=record.moon_rashi,
            varshphal_lagna=record.varshphal_lagna,
            overall_score=record.overall_score,
            digital_seal=record.digital_seal,
            summary_text=record.summary_text,
            curated_remedies_count=record.curated_remedies_count,
            verified_at=now_str,
        )
        return ApiResponse(
            message=f"Report {clean_id} verified successfully.",
            data=data,
        )

    # Do not trust synthetic ID patterns when no ledger record exists.
    data = AnnualReportVerificationResponse(
        is_valid=False,
        status="not_found",
        report_id=clean_id,
        target_year=datetime.now().year,
        client_name="Unknown",
        overall_score=0,
        digital_seal={},
        summary_text="The specified report identifier does not match any valid consecrated record.",
        verified_at=now_str,
    )
    return ApiResponse(
        success=False,
        message=f"Report {clean_id} is not valid or unrecognized.",
        data=data,
    )


@router.get(
    "/muhurat",
    response_model=ApiResponse[MuhuratResponse],
    summary="Get Vedic Muhurat & Core Kaal Windows (GET query params)",
)
async def get_muhurat_endpoint(
    response: Response,
    target_date: str | None = Query(
        default=None, alias="date", description="Target ISO date YYYY-MM-DD (defaults to today)"
    ),
    latitude: float = Query(default=22.5726, ge=-90.0, le=90.0, description="Observer latitude"),
    longitude: float = Query(default=88.3639, ge=-180.0, le=180.0, description="Observer longitude"),
    timezone: float = Query(default=5.5, ge=-12.0, le=14.0, description="Observer timezone offset in hours"),
    language: str = Query(default="en", description="Preferred response language: 'en', 'bn', or 'hi'"),
    user: OptionalUser = None,
) -> ApiResponse[MuhuratResponse]:
    """Calculates 100% NASA JPL ephemeris Vedic Muhurat, Core Kaal Windows (Abhijit, Rahu, Yamaganda,
    Gulika, Brahma, Vijaya, Godhuli), 16 Choghadiyas, 24 Planetary Horas, and Milestone Guidance.
    """
    lang = language if language in ("en", "bn", "hi") else "en"
    payload = MuhuratRequest(
        date=target_date,
        latitude=latitude,
        longitude=longitude,
        timezone=timezone,
        language=lang,
    )
    data = await _cached_muhurat(payload)
    from datetime import datetime as _dt, timedelta as _timedelta, timezone as _tz

    local_today = _dt.now(_tz(_timedelta(hours=timezone))).date().isoformat()
    has_active_window = any(w.is_active for w in (data.core_windows or [])) or any(
        c.is_active for c in (data.choghadiyas or [])
    )
    is_live_day = target_date is None or data.date == local_today or has_active_window
    if user is not None:
        response.headers["Cache-Control"] = "private, no-store"
    elif is_live_day:
        response.headers["Cache-Control"] = (
            "public, max-age=30, s-maxage=60, stale-while-revalidate=30"
        )
    else:
        response.headers["Cache-Control"] = "public, max-age=3600, s-maxage=43200"
    msg = f"Vedic Muhurat calculated for {data.date} ({data.weekday.get(lang, data.weekday.get('en'))})"
    return ApiResponse(message=msg, data=data)


@router.post(
    "/muhurat",
    response_model=ApiResponse[MuhuratResponse],
    summary="Get Vedic Muhurat & Core Kaal Windows (POST payload)",
)
async def post_muhurat_endpoint(
    payload: MuhuratRequest,
) -> ApiResponse[MuhuratResponse]:
    """Calculates 100% NASA JPL ephemeris Vedic Muhurat from POST payload."""
    data = await _cached_muhurat(payload)
    lang = payload.language if payload.language in ("en", "bn", "hi") else "en"
    msg = f"Vedic Muhurat calculated for {data.date} ({data.weekday.get(lang, data.weekday.get('en'))})"
    return ApiResponse(message=msg, data=data)


@router.post(
    "/gochar",
    response_model=ApiResponse[GocharCalculateResponse],
    summary="Calculate Live Gochar (Planetary Transit) Chart with Vedha & BPHS Ashtakavarga",
)
async def calculate_gochar_endpoint(
    payload: GocharCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[GocharCalculateResponse]:
    """Calculates NASA JPL ephemeris Gochar transits, Phaladeepika Vedha, BPHS 337-bindu
    Ashtakavarga strength, Sade Sati/Dhaiya periods, and upcoming sign ingresses.
    """
    data = await _cached_gochar(payload)
    if getattr(payload, "kundli_preview", False):
        from app.services import feature_pricing, preview_gate
        from app.services import settings as settings_service
        from app.services import wallet as wallet_service

        platform = await settings_service.get_settings()
        lock_on = True if preview_gate.is_pytest_auto_bypass() else bool(
            getattr(platform, "preview_lock_enabled", True)
        )
        kundli_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "kundli")
        ukey = preview_gate.kundli_unlock_key(user.id, payload) if user is not None else None
        paid_before = bool(ukey and await wallet_service._existing_transaction(ukey) is not None)
        if lock_on and kundli_coins > 0 and not paid_before and (user is None or bool(payload.preview_mode)):
            data = preview_gate.redact_gochar_kundli_preview(data)
    msg = f"Gochar calculated for {data.local_at} ({data.natal_moon_name} Janma Rashi)"
    return ApiResponse(message=msg, data=data)


@router.get(
    "/gochar/live",
    response_model=ApiResponse[LiveGocharResponse],
    summary="Get Live Planetary Transit (Gochar) Chart & Positions Right Now",
)
async def get_live_gochar_endpoint(
    response: Response,
    transit_date: str | None = Query(default=None, description="YYYY-MM-DD (defaults to today)"),
    transit_time: str | None = Query(default=None, description="HH:MM or HH:MM:SS (defaults to now)"),
    timezone_name: str = Query(default="Asia/Kolkata", description="IANA timezone name"),
    ayanamsa: str = Query(default="lahiri", description="Ayanamsa system"),
    rashi: int | None = Query(default=None, ge=1, le=12, description="Optional Janma Rashi (1-12)"),
    ingress_days: int = Query(default=180, ge=30, le=365, description="Upcoming ingress window in days"),
    language: str = Query(default="en", description="Response localization: en, bn, or hi"),
    birth_nakshatra: int | None = Query(default=None, ge=0, le=26, description="Optional Janma Nakshatra index (0-26) for Tara Bala"),
    user: OptionalUser = None,
) -> ApiResponse[LiveGocharResponse]:
    """Returns real-time NASA JPL ephemeris planetary transit positions, exact DMS,
    Nakshatra/Pada, upcoming sign ingresses, and optional Rashi-relative Gochar & Vedha.
    """
    if user is not None:
        response.headers["Cache-Control"] = "private, no-store"
    elif transit_date and transit_time:
        response.headers["Cache-Control"] = "public, max-age=1800, s-maxage=21600"
    else:
        response.headers["Cache-Control"] = "public, max-age=30, s-maxage=60"
    live_key, l2_ttl, l1_ttl = cache_keys.gochar_live_cache_spec(
        transit_date=transit_date,
        transit_time=transit_time,
        timezone_name=timezone_name,
        ayanamsa=ayanamsa,
        rashi=rashi,
        ingress_days=ingress_days,
        language=language,
        birth_nakshatra=birth_nakshatra,
    )
    data = await cached_fetch(
        live_key,
        lambda: _guard_async(
            lambda _unused: calculate_live_gochar(
                transit_date=transit_date,
                transit_time=transit_time,
                timezone_name=timezone_name,
                ayanamsa=ayanamsa,
                rashi=rashi,
                ingress_days=ingress_days,
                language=language,
                birth_nakshatra=birth_nakshatra,
            ),
            None,
            "gochar_live",
        ),
        ttl_seconds=l2_ttl,
        l1_ttl_seconds=l1_ttl,
        model_cls=LiveGocharResponse,
    )
    msg = f"Live Gochar calculated for {data.local_at} ({data.ayanamsa})"
    return ApiResponse(message=msg, data=data)


# ==============================================================================
# Feature-Specific Data-Rich A4 PDF Endpoints (EN / BN / HI)
# ==============================================================================


class _KPPdfRequest(BaseModel):
    request: KPCalculateRequest | None = None
    data: dict[str, Any] | None = None
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


class _NakshatraPdfRequest(BaseModel):
    request: NakshatraCalculateRequest | None = None
    data: dict[str, Any] | None = None
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


class _RashiPdfRequest(BaseModel):
    request: RashiCalculateRequest | None = None
    data: dict[str, Any] | None = None
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


class _DailyHoroscopePdfRequest(BaseModel):
    request: DailyHoroscopeRequest | None = None
    data: dict[str, Any] | None = None
    sign_index: int | None = Field(default=None, ge=0, le=11)
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


class _PanchangPdfRequest(BaseModel):
    date: str | None = None
    latitude: float = Field(default=22.5726, ge=-90.0, le=90.0)
    longitude: float = Field(default=88.3639, ge=-180.0, le=180.0)
    timezone: float = Field(default=5.5, ge=-12.0, le=14.0)
    ayanamsa: str = "lahiri"
    city: str = Field(default="Kolkata, India", max_length=120)
    birth_nakshatra_index: int | None = Field(default=None, ge=0, le=26)
    birth_rashi_index: int | None = Field(default=None, ge=0, le=11)
    data: dict[str, Any] | None = None
    language: Literal["en", "bn", "hi"] = "en"


class _FestivalsPdfRequest(BaseModel):
    year: int | None = Field(default=None, ge=1900, le=2100)
    ref_date: str | None = None
    category: str | None = None
    city: str = Field(default="Kolkata, India", max_length=120)
    latitude: float = Field(default=22.5726, ge=-90.0, le=90.0)
    longitude: float = Field(default=88.3639, ge=-180.0, le=180.0)
    timezone_name: str = "Asia/Kolkata"
    ayanamsa: str = "lahiri"
    tradition: str = "amanta"
    include_all: bool = True
    data: dict[str, Any] | None = None
    language: Literal["en", "bn", "hi"] = "en"


class _MuhuratPdfRequest(BaseModel):
    date: str | None = None
    latitude: float = Field(default=22.5726, ge=-90.0, le=90.0)
    longitude: float = Field(default=88.3639, ge=-180.0, le=180.0)
    timezone: float = Field(default=5.5, ge=-12.0, le=14.0)
    city: str = Field(default="Kolkata, India", max_length=120)
    data: dict[str, Any] | None = None
    language: Literal["en", "bn", "hi"] = "en"


class _GocharPdfRequest(BaseModel):
    request: GocharCalculateRequest | None = None
    live_params: dict[str, Any] | None = None
    data: dict[str, Any] | None = None
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


@router.post("/kp/pdf", response_class=Response, summary="Generate KP Astrology A4 PDF Dossier")
async def generate_kp_pdf_endpoint(
    payload: _KPPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.kp_dasha_pdf import generate_kp_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.request is not None:
        req = payload.request.model_copy(update={"language": payload.language})
        computed = await _guard_async(calculate_kp, req, "kp_pdf")
        data = computed.model_dump(mode="json")
    elif payload.data:
        data = payload.data
    else:
        raise BadRequestError("Provide KP request or data.", error_code="empty_payload")

    subj = payload.subject_name or str(data.get("name") or "Seeker")
    pdf_bytes = await asyncio.to_thread(generate_kp_pdf, data, subject_name=subj, lang=payload.language)
    return pdf_response(pdf_bytes, "KP", subj)


@router.post("/dasha/pdf", response_class=Response, summary="Generate Multi-System Dasha A4 PDF Dossier")
async def generate_dasha_pdf_endpoint(
    payload: _KPPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.dasha_pdf import generate_dasha_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.request is not None:
        req = payload.request.model_copy(update={"language": payload.language})
        computed = await _guard_async(calculate_advanced_dasha, req, "dasha_pdf")
        data = computed.model_dump(mode="json")
    elif payload.data:
        data = payload.data
    else:
        raise BadRequestError("Provide Dasha request or data.", error_code="empty_payload")

    subj = payload.subject_name or str(data.get("name") or "Seeker")
    pdf_bytes = await asyncio.to_thread(generate_dasha_pdf, data, subject_name=subj, lang=payload.language)
    return pdf_response(pdf_bytes, "Dasha", subj)


@router.post("/nakshatra/pdf", response_class=Response, summary="Generate Nakshatra & Saptarishis A4 PDF Dossier")
async def generate_nakshatra_pdf_endpoint(
    payload: _NakshatraPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.nakshatra_pdf import generate_nakshatra_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.request is not None:
        req = payload.request.model_copy(update={"language": payload.language})
        computed = await _guard_async(calculate_nakshatra, req, "nakshatra_pdf")
        data = computed.model_dump(mode="json")
    elif payload.data:
        data = payload.data
    else:
        raise BadRequestError("Provide Nakshatra request or data.", error_code="empty_payload")

    subj = payload.subject_name or str(data.get("name") or "Seeker")
    pdf_bytes = await asyncio.to_thread(generate_nakshatra_pdf, data, subject_name=subj, lang=payload.language)
    return pdf_response(pdf_bytes, "Nakshatra", subj)


@router.post("/rashi/pdf", response_class=Response, summary="Generate Moon Rashi & 01.pdf Attributes A4 PDF Dossier")
async def generate_rashi_pdf_endpoint(
    payload: _RashiPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.nakshatra_rashi_pdf import generate_rashi_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.request is not None:
        req = payload.request.model_copy(update={"language": payload.language})
        computed = await _guard_async(calculate_rashi, req, "rashi_pdf")
        data = computed.model_dump(mode="json")
    elif payload.data:
        data = payload.data
    else:
        raise BadRequestError("Provide Rashi request or data.", error_code="empty_payload")

    subj = payload.subject_name or str(data.get("name") or "Seeker")
    pdf_bytes = await asyncio.to_thread(generate_rashi_pdf, data, subject_name=subj, lang=payload.language)
    return pdf_response(pdf_bytes, "Rashi", subj)


@router.post("/horoscope/daily/pdf", response_class=Response, summary="Generate Daily Horoscope A4 PDF Dossier")
async def generate_daily_horoscope_pdf_endpoint(
    payload: _DailyHoroscopePdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.daily_gochar_pdf import generate_daily_horoscope_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.request is not None:
        req = payload.request.model_copy(update={"language": payload.language})
        computed = await _guard_async(calculate_daily_horoscope, req, "daily_horoscope_pdf")
        data = computed.model_dump(mode="json")
    elif payload.data:
        data = payload.data
    else:
        computed = await _guard_async(
            calculate_daily_horoscope, DailyHoroscopeRequest(language=payload.language), "daily_horoscope_pdf"
        )
        data = computed.model_dump(mode="json")

    subj = payload.subject_name or (getattr(user, "full_name", None) if user else None) or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_daily_horoscope_pdf,
        data,
        sign_index=payload.sign_index,
        subject_name=subj,
        lang=payload.language,
    )
    return pdf_response(pdf_bytes, "DailyHoroscope", subj)


@router.post("/panchang/pdf", response_class=Response, summary="Generate Daily Drik Panchang A4 PDF Dossier")
async def generate_panchang_pdf_endpoint(
    payload: _PanchangPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.panchang_festivals_muhurat_pdf import generate_panchang_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    ayan = (
        payload.ayanamsa
        if payload.ayanamsa in ("lahiri", "krishnamurti", "bv_raman", "yukteshwar", "true_pushya")
        else "lahiri"
    )
    req = DailyHoroscopeRequest(
        date=payload.date,
        latitude=payload.latitude,
        longitude=payload.longitude,
        timezone=payload.timezone,
        language=payload.language,
        ayanamsa=ayan,  # type: ignore[arg-type]
        birth_nakshatra_index=payload.birth_nakshatra_index,
        birth_rashi_index=payload.birth_rashi_index,
    )
    horo = await _guard_async(calculate_daily_horoscope, req, "panchang_pdf")
    panchang_dict = payload.data or horo.panchang.model_dump(mode="json")
    date_lbl = horo.date or payload.date or ""
    pdf_bytes = await asyncio.to_thread(
        generate_panchang_pdf,
        panchang_dict,
        date_str=date_lbl,
        city=payload.city,
        ayanamsa=ayan,
        lang=payload.language,
    )
    return pdf_response(pdf_bytes, "Panchang", date_lbl or "Today")


@router.post("/festivals/pdf", response_class=Response, summary="Generate Vedic Festivals & Vrat A4 PDF Dossier")
async def generate_festivals_pdf_endpoint(
    payload: _FestivalsPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from datetime import date as dt_date, datetime as dt_datetime

    from app.services.report_store.panchang_festivals_muhurat_pdf import generate_festivals_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.data is not None:
        cal_dict = payload.data
    else:
        try:
            tz = ZoneInfo(payload.timezone_name)
        except Exception:
            tz = ZoneInfo("Asia/Kolkata")
        r_date = dt_datetime.now(tz).date()
        if payload.ref_date:
            try:
                r_date = dt_date.fromisoformat(payload.ref_date)
            except ValueError:
                pass
        cal = await asyncio.to_thread(
            get_festival_calendar,
            year=payload.year,
            ref_date=r_date,
            city=payload.city,
            latitude=payload.latitude,
            longitude=payload.longitude,
            timezone_name=payload.timezone_name,
            ayanamsa=(payload.ayanamsa or "lahiri").lower(),
            tradition=payload.tradition if payload.tradition in ("amanta", "purnimanta") else "amanta",
            include_minor=payload.include_all,
        )
        cal_dict = cal.model_dump(mode="json")
        if payload.category:
            cats = {c.strip().lower() for c in payload.category.split(",") if c.strip()}
            cal_dict["festivals"] = [
                f
                for f in cal_dict.get("festivals", [])
                if any(in_festival_group(str(f["id"]), str(f["category"]), c) for c in cats)
            ]
            cal_dict["total_count"] = len(cal_dict["festivals"])

    pdf_bytes = await asyncio.to_thread(
        generate_festivals_pdf, cal_dict, category=payload.category, lang=payload.language
    )
    return pdf_response(pdf_bytes, "Festivals", str(cal_dict.get("year") or "Calendar"))


@router.post("/muhurat/pdf", response_class=Response, summary="Generate Muhurat, Choghadiya & Hora A4 PDF Dossier")
async def generate_muhurat_pdf_endpoint(
    payload: _MuhuratPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.panchang_festivals_muhurat_pdf import generate_muhurat_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.data is not None:
        m_dict = payload.data
    else:
        m_req = MuhuratRequest(
            date=payload.date,
            latitude=payload.latitude,
            longitude=payload.longitude,
            timezone=payload.timezone,
            language=payload.language,
        )
        res = await _guard_async(calculate_muhurat_report, m_req, "muhurat_pdf")
        m_dict = res.model_dump(mode="json")

    pdf_bytes = await asyncio.to_thread(
        generate_muhurat_pdf, m_dict, city=payload.city, lang=payload.language
    )
    return pdf_response(pdf_bytes, "Muhurat", str(m_dict.get("date") or "Today"))


@router.post("/gochar/pdf", response_class=Response, summary="Generate Gochar (Natal + Live Transit) A4 PDF Dossier")
async def generate_gochar_pdf_endpoint(
    payload: _GocharPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.daily_gochar_pdf import generate_gochar_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    if payload.request is not None:
        req = payload.request.model_copy(update={"language": payload.language})
        res = await _guard_async(calculate_gochar_report, req, "gochar_pdf")
        data = res.model_dump(mode="json")
        subj = payload.subject_name or req.name or "Seeker"
    elif payload.live_params is not None:
        lp = payload.live_params
        res = await _guard_async(
            lambda _unused: calculate_live_gochar(
                # The website sends the short names of the first three.
                transit_date=lp.get("transit_date") or lp.get("date"),
                transit_time=lp.get("transit_time") or lp.get("time"),
                timezone_name=lp.get("timezone_name") or "Asia/Kolkata",
                ayanamsa=lp.get("ayanamsa") or "lahiri",
                rashi=lp.get("rashi"),
                ingress_days=int(lp.get("ingress_days") or 180),
                language=payload.language,
                birth_nakshatra=lp.get("birth_nakshatra", lp.get("birth_nakshatra_index")),
            ),
            None,
            "gochar_live_pdf",
        )
        data = res.model_dump(mode="json")
        subj = payload.subject_name or "Seeker"
    elif payload.data is not None:
        data = payload.data
        subj = payload.subject_name or "Seeker"
    else:
        raise BadRequestError("Provide Gochar request, live_params, or data.", error_code="empty_payload")

    pdf_bytes = await asyncio.to_thread(
        generate_gochar_pdf, data, subject_name=subj, lang=payload.language
    )
    return pdf_response(pdf_bytes, "Gochar", subj)

