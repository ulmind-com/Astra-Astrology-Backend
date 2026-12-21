"""Report Store orders: checkout, payment, generation, delivery and refund.

The one rule: **the browser never decides that money arrived.** An order
becomes paid only from a captured Razorpay payment whose order, amount and
currency match what we opened, read from Razorpay itself.

Every state change is a conditional update on the current state, so the
browser callback, the webhook, the job-finished hook and the sweep can race
without doing anything twice:

    created ─pay─▶ paid ─▶ generating ─▶ ready
       │                     │
       ├─▶ payment_failed    └─ fails twice ─▶ refund_pending ─▶ refunded
       └─▶ expired (unpaid for 30 minutes; a late payment still settles)
"""

from __future__ import annotations

import asyncio
import contextlib
import ctypes
import gc
import hashlib
import hmac
import json
import secrets
import string
import sys
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from beanie import PydanticObjectId
from loguru import logger
from pymongo.errors import DuplicateKeyError

from app.core.config import settings
from app.core.exceptions import (
    AppError,
    BadRequestError,
    NotFoundError,
    ServiceUnavailableError,
    UnauthorizedError,
)
from app.models.enums import UserRole
from app.models.report_store import (
    PAID_STATES,
    UNPAID_STATES,
    ReportOrder,
    ReportOrderStatus,
    ReportPerson,
    ReportTemplate,
)
from app.models.user import User
from app.schemas.report_store import (
    AdminReportOrderOut,
    ReportCheckoutIn,
    ReportCheckoutOut,
    ReportOrderOut,
    ReportPersonIn,
    ReportPersonOut,
)
from app.services.report_store import catalog

S = ReportOrderStatus

ORDER_TTL = timedelta(minutes=30)  # an unpaid order is reused, then expired, after this
MAX_BUILD_ATTEMPTS = 2
MAX_EMAIL_ATTEMPTS = 5
MAX_REFUND_ATTEMPTS = 12
CLAIM_FOR = timedelta(minutes=2)
#: Free (₹0) reports one account may order in a day; stops a script from filling the queue.
FREE_DAILY_LIMIT = 20
SWEEP_SECONDS = 20
SWEEP_BATCH = 25
_CLAIMED = "claimed:"  # job_id while a failed attempt is being retried or refunded


_BUILD_TASKS: dict[str, asyncio.Task[None]] = {}
_BUILD_SEMS: dict[int, asyncio.Semaphore] = {}
_PDF_SEMS: dict[int, asyncio.Semaphore] = {}


def _loop_sem(pool: dict[int, asyncio.Semaphore]) -> asyncio.Semaphore:
    lid = id(asyncio.get_running_loop())
    sem = pool.get(lid)
    if sem is None:
        sem = asyncio.Semaphore(1)
        pool[lid] = sem
    return sem


def _release_memory() -> None:
    gc.collect()
    if sys.platform.startswith("linux"):
        with contextlib.suppress(Exception):
            ctypes.CDLL("libc.so.6").malloc_trim(0)


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None or dt.tzinfo is not None:
        return dt
    return dt.replace(tzinfo=UTC)


def _coll() -> Any:
    return ReportOrder.get_pymongo_collection()


async def _reload(order_id: PydanticObjectId | None) -> ReportOrder:
    fresh = await ReportOrder.get(order_id) if order_id else None
    if fresh is None:  # pragma: no cover - orders are never deleted
        raise NotFoundError("Order not found.", error_code="report_order_not_found")
    return fresh


async def _set(
    order: ReportOrder, expected: tuple[S, ...] | S | None, fields: dict[str, Any]
) -> bool:
    """Writes `fields` only if the order is still in `expected`. Returns whether it did."""
    query: dict[str, Any] = {"_id": order.id}
    if expected is not None:
        states = (expected,) if isinstance(expected, S) else expected
        query["status"] = {"$in": [s.value for s in states]}
    fields = {**fields, "updated_at": _now()}
    result = await _coll().update_one(query, {"$set": fields})
    return result.modified_count == 1


# ------------------------------------------------------------- serialising

_STAGES = {
    S.CREATED: "awaiting_payment",
    S.PAYMENT_FAILED: "payment_failed",
    S.EXPIRED: "expired",
    S.PAID: "preparing",
    S.GENERATING: "preparing",
    S.READY: "ready",
    S.REFUND_PENDING: "refund_in_progress",
    S.REFUNDED: "refunded",
    S.FAILED: "failed",
}


def _person_out(p: ReportPerson) -> ReportPersonOut:
    birth = f"{p.day:02d}/{p.month:02d}/{p.year}"
    if p.time_known:
        birth += f" {p.hour:02d}:{p.minute:02d}"
    return ReportPersonOut(
        name=p.name,
        gender=p.gender,
        birth=birth,
        time_known=p.time_known,
        place=p.place,
        mobile=p.mobile,
    )


def order_out(order: ReportOrder, *, queue_position: int | None = None) -> ReportOrderOut:
    return ReportOrderOut(
        id=str(order.id),
        order_number=order.order_number,
        product_slug=order.product_slug,
        template=order.template.value,
        title=order.title,
        language=order.language,
        email=order.email,
        person=_person_out(order.person),
        partner=_person_out(order.partner) if order.partner else None,
        amount_paise=order.amount_paise,
        currency=order.currency,
        status=order.status.value,
        stage=_STAGES[order.status],
        queue_position=queue_position,
        created_at=order.created_at,
        paid_at=order.paid_at,
        ready_at=order.ready_at,
        refunded_at=order.refunded_at,
        can_download=order.status == S.READY
        and (order.report_data is not None or bool(order.file_public_id)),
        filename=order.filename,
        report_bytes=order.report_bytes,
        amount_coins=order.amount_coins,
        coins_charged=order.coins_charged_at is not None and order.coins_refunded_at is None,
    )


def admin_order_out(order: ReportOrder) -> AdminReportOrderOut:
    base = order_out(order).model_dump()
    return AdminReportOrderOut(
        **base,
        user_id=str(order.user_id),
        razorpay_order_id=order.razorpay_order_id,
        razorpay_payment_id=order.razorpay_payment_id,
        payment_method=order.payment_method,
        verified_via=order.verified_via,
        attempts=order.attempts,
        job_id=order.job_id,
        error_code=order.error_code,
        failure_reason=order.failure_reason,
        file_bytes=order.file_bytes or order.report_bytes,
        email_sent_at=order.email_sent_at,
        downloads=order.downloads,
        refund_id=order.refund_id,
        refund_reason=order.refund_reason,
        refund_error=order.refund_error,
        updated_at=order.updated_at,
    )


# ---------------------------------------------------------------- checkout


def _person(p: ReportPersonIn, *, numerology: bool = False) -> ReportPerson:
    from app.services.astrology.timezone_resolver import offset_for_zone_at

    assert p.hour is not None and p.minute is not None  # set by the validator
    if numerology:
        # Name, date of birth and mobile only: no time or place is used.
        return ReportPerson(
            name=p.name,
            gender=p.gender,
            day=p.day,
            month=p.month,
            year=p.year,
            hour=12,
            minute=0,
            time_known=False,
            mobile=p.mobile_number,
        )
    assert p.place and p.timezone_name and p.latitude is not None and p.longitude is not None
    try:
        tz = offset_for_zone_at(p.timezone_name, p.year, p.month, p.day, p.hour, p.minute)
    except ValueError as exc:
        raise BadRequestError(
            f"The time zone of {p.place} could not be read. Please pick the place again.",
            error_code="invalid_timezone",
        ) from exc
    return ReportPerson(
        name=p.name,
        gender=p.gender,
        day=p.day,
        month=p.month,
        year=p.year,
        hour=p.hour,
        minute=p.minute,
        time_known=p.time_known,
        place=p.place,
        latitude=round(p.latitude, 6),
        longitude=round(p.longitude, 6),
        timezone_name=p.timezone_name,
        timezone=tz.offset_hours,
    )


def _input_key(
    user_id: str,
    slug: str,
    language: str,
    email: str,
    people: list[ReportPerson],
    options: dict[str, Any] | None = None,
) -> str:
    payload: list[Any] = [
        slug,
        language,
        email.lower(),
        [p.model_dump(mode="json") for p in people],
    ]
    if options:
        payload.append(options)
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{user_id}|{body}".encode()).hexdigest()


def _order_template_options(product: Any, data: ReportCheckoutIn) -> dict[str, Any]:
    merged = dict(product.template_options or {})
    if product.template == ReportTemplate.NUMEROLOGY and data.options is not None:
        merged.update(data.options.to_template_options())
    return merged


def _order_number() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return f"RPT{_now():%y%m%d}{''.join(secrets.choice(alphabet) for _ in range(6))}"


def _checkout_out(
    order: ReportOrder, user: User, *, already_paid: bool = False
) -> ReportCheckoutOut:
    return ReportCheckoutOut(
        order=order_out(order),
        already_paid=already_paid,
        razorpay_order_id=None if already_paid else order.razorpay_order_id,
        razorpay_key_id=None if already_paid else settings.RAZORPAY_KEY_ID,
        amount_paise=order.amount_paise,
        amount_coins=order.amount_coins,
        currency=order.currency,
        name=settings.APP_NAME or "DivinLink",
        description=order.title,
        prefill={
            "name": (user.full_name or order.person.name or "")[:80],
            "email": order.email,
            "contact": str(getattr(user, "phone", "") or ""),
        },
    )


async def checkout(user: User, data: ReportCheckoutIn) -> ReportCheckoutOut:
    product = await catalog.get_active(data.product_slug)
    if data.language not in product.languages:
        raise BadRequestError(
            "This report is not available in that language.", error_code="language_not_offered"
        )
    if product.couple and data.partner is None:
        raise BadRequestError(
            "This report needs the partner's birth details too.", error_code="partner_required"
        )
    inputs = [data.person] + ([data.partner] if product.couple and data.partner else [])
    numerology = product.template == ReportTemplate.NUMEROLOGY
    if numerology:
        if not data.person.mobile_number:
            raise BadRequestError(
                "This report needs a 10-digit mobile number.", error_code="mobile_required"
            )
    elif any(not p.has_place for p in inputs):
        raise BadRequestError(
            "Please pick the place of birth from the list.", error_code="birth_place_required"
        )
    if not numerology and not product.allow_unknown_time and any(not p.time_known for p in inputs):
        raise BadRequestError(
            "This report needs the exact time of birth.", error_code="birth_time_required"
        )
    if product.template == ReportTemplate.VARSHPHAL:
        year = int(product.template_options.get("year") or 0)
        if not 1900 < year <= 2100:
            logger.error("Report product {} has no valid year", product.slug)
            raise ServiceUnavailableError(
                "This report is not available right now.", error_code="report_misconfigured"
            )
        if data.person.year > year:
            raise BadRequestError(
                f"The year of birth is after {year}.", error_code="birth_after_report_year"
            )
    coins = product.price_coins > 0
    free = not coins and product.price_paise == 0
    if not coins and not free and not settings.razorpay_configured:
        raise ServiceUnavailableError(
            "Payments are not available right now.", error_code="payments_unavailable"
        )
    email = str(data.email or user.email or "").strip()
    if not email:
        raise BadRequestError(
            "An email address is needed to send the report.", error_code="email_required"
        )

    people = [_person(p, numerology=numerology) for p in inputs]
    merged_options = _order_template_options(product, data)
    extra_key_opts = merged_options if numerology and merged_options else None
    key = _input_key(str(user.id), product.slug, data.language, email, people, extra_key_opts)

    if coins:
        return await _coin_checkout(user, data, product, people, email, key)
    if free:
        return await _free_checkout(user, data, product, people, email, key)

    # The same details again within a short time: a double click, the back
    # button, or a retry after a failed payment. Reuse that order, but first
    # ask Razorpay whether it was in fact paid while the browser was away.
    recent = (
        await ReportOrder.find(
            ReportOrder.user_id == user.id,
            ReportOrder.input_key == key,
            {"status": {"$in": [S.CREATED.value, S.PAYMENT_FAILED.value]}},
            {"created_at": {"$gt": _now() - ORDER_TTL}},
        )
        .sort("-created_at")
        .limit(1)
        .to_list()
    )
    if recent:
        previous = await reconcile(recent[0])
        if previous.status in PAID_STATES:
            return _checkout_out(previous, user, already_paid=True)
        if previous.amount_paise == product.price_paise and previous.razorpay_order_id:
            return _checkout_out(previous, user)

    order = ReportOrder(
        order_number=_order_number(),
        user_id=user.id,
        product_id=product.id,
        product_slug=product.slug,
        template=product.template,
        template_options=merged_options,
        title=product.title.get(data.language),
        person=people[0],
        partner=people[1] if len(people) > 1 else None,
        language=data.language,
        email=email,
        input_key=key,
        amount_paise=product.price_paise,
        currency="INR",
    )
    from app.services.report_store.builders import report_filename

    order.filename = report_filename(order)
    for _ in range(3):
        try:
            await order.insert()
            break
        except DuplicateKeyError:
            order.id = None
            order.order_number = _order_number()
    else:  # pragma: no cover - 36^6 numbers a day
        raise ServiceUnavailableError("Please try again.", error_code="order_number_busy")

    from app.services import payments

    try:
        created = await asyncio.to_thread(
            payments._razorpay().order.create,
            {
                "amount": order.amount_paise,
                "currency": order.currency,
                "receipt": order.order_number,
                "notes": {
                    "purpose": "report_order",
                    "order_id": str(order.id),
                    "order_number": order.order_number,
                    "user_id": str(user.id),
                },
            },
        )
    except Exception as exc:  # noqa: BLE001
        logger.opt(exception=exc).error("Razorpay order for report {} failed", order.order_number)
        await _set(
            order, S.CREATED, {"status": S.EXPIRED.value, "failure_reason": "gateway_order_failed"}
        )
        raise ServiceUnavailableError(
            "The payment could not be started. Please try again.", error_code="payment_order_failed"
        ) from exc

    await _set(order, S.CREATED, {"razorpay_order_id": created["id"]})
    order = await _reload(order.id)
    logger.info(
        "Report order {} opened: {} ₹{} for user {}",
        order.order_number,
        product.slug,
        order.amount_paise // 100,
        user.id,
    )
    return _checkout_out(order, user)


_NO_GATEWAY_STATES = [S.PAID.value, S.GENERATING.value, S.READY.value]


async def _recent_same(user: User, key: str, extra: dict[str, Any]) -> ReportOrder | None:
    """The last order in 24 h with the same details that is being made or is ready."""
    same = (
        await ReportOrder.find(
            ReportOrder.user_id == user.id,
            ReportOrder.input_key == key,
            extra,
            {"status": {"$in": _NO_GATEWAY_STATES}},
            {"created_at": {"$gt": _now() - timedelta(days=1)}},
        )
        .sort("-created_at")
        .limit(1)
        .to_list()
    )
    return same[0] if same else None


async def _open_paid_order(
    user: User,
    data: ReportCheckoutIn,
    product: Any,
    people: list[ReportPerson],
    email: str,
    key: str,
    *,
    method: str,
    amount_coins: int = 0,
) -> ReportOrder:
    """Inserts an order that needs no gateway, marks it paid and queues the build."""
    merged_options = _order_template_options(product, data)
    order = ReportOrder(
        order_number=_order_number(),
        user_id=user.id,
        product_id=product.id,
        product_slug=product.slug,
        template=product.template,
        template_options=merged_options,
        title=product.title.get(data.language),
        person=people[0],
        partner=people[1] if len(people) > 1 else None,
        language=data.language,
        email=email,
        input_key=key,
        amount_paise=0,
        amount_coins=amount_coins,
        currency="INR",
    )
    from app.services.report_store.builders import report_filename

    order.filename = report_filename(order)
    for _ in range(3):
        try:
            await order.insert()
            break
        except DuplicateKeyError:
            order.id = None
            order.order_number = _order_number()
    else:  # pragma: no cover - 36^6 numbers a day
        raise ServiceUnavailableError("Please try again.", error_code="order_number_busy")

    await _set(
        order,
        S.CREATED,
        {
            "status": S.PAID.value,
            "verified_via": method,
            "payment_method": method,
            "paid_at": _now(),
        },
    )
    return await queue_generation(await _reload(order.id))


async def _coin_checkout(
    user: User,
    data: ReportCheckoutIn,
    product: Any,
    people: list[ReportPerson],
    email: str,
    key: str,
) -> ReportCheckoutOut:
    """Bought with wallet coins. Nothing moves now: the coins are taken when the
    report is ready, so a report that cannot be made costs nothing."""
    previous = await _recent_same(user, key, {"amount_coins": {"$gt": 0}})
    if previous is not None:
        return _checkout_out(previous, user, already_paid=True)

    from app.services import wallet as wallet_service

    cost = product.price_coins
    wallet = await wallet_service.get_or_create_wallet(user.id)
    if wallet.is_frozen:
        raise BadRequestError(
            "Your wallet is on hold. Please contact support.", error_code="wallet_frozen"
        )
    # Coins already promised to this buyer's reports still being made.
    pending = await ReportOrder.find(
        ReportOrder.user_id == user.id,
        {"amount_coins": {"$gt": 0}},
        {"coins_charged_at": None},
        {"status": {"$in": [S.PAID.value, S.GENERATING.value]}},
    ).to_list()
    promised = sum(o.amount_coins for o in pending)
    if wallet.available_coins < cost + promised:
        raise BadRequestError(
            f"This report needs {cost} coins, but your wallet has "
            f"{max(0, wallet.available_coins - promised)} coins available. "
            "Please recharge your wallet.",
            error_code="insufficient_coins",
        )

    order = await _open_paid_order(
        user, data, product, people, email, key, method="coins", amount_coins=cost
    )
    logger.info(
        "Coin report order {} opened: {} {} coins for user {}",
        order.order_number,
        product.slug,
        cost,
        user.id,
    )
    return _checkout_out(order, user, already_paid=True)


async def _free_checkout(
    user: User,
    data: ReportCheckoutIn,
    product: Any,
    people: list[ReportPerson],
    email: str,
    key: str,
) -> ReportCheckoutOut:
    """A ₹0 report: no gateway. Same details again return the same order."""
    previous = await _recent_same(user, key, {"amount_paise": 0, "amount_coins": 0})
    if previous is not None:
        return _checkout_out(previous, user, already_paid=True)
    today = await ReportOrder.find(
        ReportOrder.user_id == user.id,
        {"amount_paise": 0, "amount_coins": 0},
        {"created_at": {"$gt": _now() - timedelta(days=1)}},
    ).count()
    if today >= FREE_DAILY_LIMIT:
        raise BadRequestError(
            "You have reached today's limit of free reports. Please try again tomorrow.",
            error_code="free_report_limit",
        )

    order = await _open_paid_order(user, data, product, people, email, key, method="free")
    logger.info(
        "Free report order {} opened: {} for user {}", order.order_number, product.slug, user.id
    )
    return _checkout_out(order, user, already_paid=True)


# ----------------------------------------------------------------- payment


def _is_staff(user: User) -> bool:
    return user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN)


async def get_owned(order_id: str, user: User) -> ReportOrder:
    try:
        oid = PydanticObjectId(order_id)
    except Exception as exc:  # noqa: BLE001
        raise NotFoundError("Order not found.", error_code="report_order_not_found") from exc
    order = await ReportOrder.get(oid)
    if order is None or (order.user_id != user.id and not _is_staff(user)):
        raise NotFoundError("Order not found.", error_code="report_order_not_found")
    if order.user_deleted_at is not None and not _is_staff(user):
        raise NotFoundError("Order not found.", error_code="report_order_not_found")
    return order


async def soft_delete_owned(order_id: str, user: User) -> ReportOrder:
    """Hide a finished saved report from the user's Saved Reports without breaking financial ledgers."""
    order = await get_owned(order_id, user)
    if order.status in (S.PAID, S.GENERATING):
        raise BadRequestError(
            "Report is still being prepared. Please wait a moment before deleting.",
            error_code="report_still_preparing",
        )
    now = _now()
    await _coll().update_one(
        {"_id": order.id},
        {"$set": {"user_deleted_at": now, "updated_at": now}},
    )
    order.user_deleted_at = now
    return order


async def verify(
    user: User, order_id: str, *, rzp_order_id: str, rzp_payment_id: str, signature: str
) -> ReportOrder:
    """The browser came back from checkout. Confirms with Razorpay before believing it."""
    order = await get_owned(order_id, user)
    if order.status in PAID_STATES or order.status == S.REFUNDED:
        return order
    if not order.razorpay_order_id or order.razorpay_order_id != rzp_order_id:
        raise BadRequestError("The payment does not match the order.", error_code="order_mismatch")
    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode(),
        f"{rzp_order_id}|{rzp_payment_id}".encode(),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        logger.warning("Bad payment signature for report order {}", order.order_number)
        raise UnauthorizedError(
            "This payment could not be verified.", error_code="invalid_signature"
        )

    from app.services import payments

    payment = await payments._fetch_payment(rzp_payment_id)
    return await settle(order, payment, via="callback")


async def settle(order: ReportOrder, payment: dict[str, Any], *, via: str) -> ReportOrder:
    """Marks the order paid for a captured payment that matches it, once, and queues the PDF."""
    payment_id = str(payment.get("id") or "")
    status = payment.get("status")
    if status != "captured":
        # `authorized` is money held, not taken; `payment.captured` follows.
        logger.info(
            "Report order {}: payment {} is '{}', not settling",
            order.order_number,
            payment_id,
            status,
        )
        return order

    if payment.get("order_id") and payment["order_id"] != order.razorpay_order_id:
        logger.error("Payment {} is not for report order {}", payment_id, order.order_number)
        raise BadRequestError("The payment does not match the order.", error_code="order_mismatch")
    if payment.get("currency") and payment["currency"] != order.currency:
        logger.error(
            "Payment {} currency differs for report order {}", payment_id, order.order_number
        )
        raise BadRequestError(
            "The payment does not match the order.", error_code="currency_mismatch"
        )
    if int(payment.get("amount") or 0) != order.amount_paise:
        logger.error(
            "Payment {} is {} paise, report order {} is {}",
            payment_id,
            payment.get("amount"),
            order.order_number,
            order.amount_paise,
        )
        raise BadRequestError("The payment does not match the order.", error_code="amount_mismatch")

    changed = await _set(
        order,
        UNPAID_STATES,
        {
            "status": S.PAID.value,
            "razorpay_payment_id": payment_id,
            "payment_method": payment.get("method"),
            "verified_via": via,
            "paid_at": _now(),
            "failure_reason": None,
        },
    )
    fresh = await _reload(order.id)
    if changed:
        logger.info("Report order {} paid ({}, via {})", fresh.order_number, payment_id, via)
        fresh = await queue_generation(fresh)
    return fresh


async def settle_from_webhook(order: ReportOrder, payment: dict[str, Any]) -> str:
    try:
        fresh = await settle(order, payment, via="webhook")
    except BadRequestError as exc:
        return f"report_{exc.error_code}"
    return "report_paid" if fresh.status in PAID_STATES else "report_awaiting_capture"


async def mark_payment_failed(order: ReportOrder, payment: dict[str, Any]) -> str:
    reason = payment.get("error_description") or payment.get("error_reason") or "payment_failed"
    changed = await _set(
        order, S.CREATED, {"status": S.PAYMENT_FAILED.value, "failure_reason": str(reason)[:300]}
    )
    return "report_payment_failed" if changed else "report_ignored"


async def mark_refunded(payment_id: str, refund: dict[str, Any]) -> str | None:
    """`refund.processed` from Razorpay. None if the payment is not a report's."""
    order = await ReportOrder.find_one(ReportOrder.razorpay_payment_id == payment_id)
    if order is None:
        return None
    amount = int(refund.get("amount") or 0)
    if amount < order.amount_paise:
        await _set(order, None, {"refund_error": f"partial refund of {amount} paise recorded"})
        logger.warning("Partial refund {} on report order {}", refund.get("id"), order.order_number)
        return "report_partial_refund"
    await _set(
        order,
        (S.PAID, S.GENERATING, S.READY, S.REFUND_PENDING),
        {
            "status": S.REFUNDED.value,
            "refund_id": order.refund_id or refund.get("id"),
            "refunded_at": _now(),
            "refund_error": None,
        },
    )
    return "report_refunded"


async def reconcile(order: ReportOrder) -> ReportOrder:
    """Asks Razorpay whether an unpaid order was paid after all."""
    if order.status not in UNPAID_STATES or not order.razorpay_order_id:
        return order
    if not settings.razorpay_configured:
        return order
    from app.services import payments

    try:
        found = await asyncio.to_thread(
            payments._razorpay().order.payments, order.razorpay_order_id
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not reconcile report order {}: {!r}", order.order_number, exc)
        return order
    items = found.get("items", []) if isinstance(found, dict) else (found or [])
    for payment in items:
        if isinstance(payment, dict) and payment.get("status") == "captured":
            try:
                return await settle(order, payment, via="reconcile")
            except BadRequestError:
                continue
    return order


# -------------------------------------------------------------- generation


async def _run_json_build(order_id: str, expected_job_id: str) -> None:
    from app.services.report_store import builders

    async with _loop_sem(_BUILD_SEMS):
        order = await ReportOrder.get(PydanticObjectId(order_id))
        if order is None or order.status != S.GENERATING or order.job_id != expected_job_id:
            return
        await _set(order, S.GENERATING, {"generating_since": _now()})
        user = await User.get(order.user_id)
        try:
            data = await asyncio.to_thread(builders.build_data, order, user)
        except Exception as exc:  # noqa: BLE001
            logger.opt(exception=exc).warning(
                "Report order {} JSON generation attempt {} failed",
                order.order_number,
                order.attempts,
            )
            fresh = await ReportOrder.get(order.id)
            if (
                fresh is not None
                and fresh.status == S.GENERATING
                and fresh.job_id == expected_job_id
            ):
                await _retry_or_refund(fresh, "generation_failed")
            return
        await deliver_json(order, data)


async def queue_generation(order: ReportOrder, *, force: bool = False) -> ReportOrder:
    """Queues pure-JSON report generation (stored in MongoDB; no PDF binary stored)."""
    allowed: tuple[S, ...] = (S.PAID, S.GENERATING) + ((S.READY, S.FAILED) if force else ())
    if order.status not in allowed:
        return order

    attempt = order.attempts + 1
    job_id = f"json:{uuid.uuid4().hex}"
    updated = await _set(
        order,
        allowed,
        {
            "status": S.GENERATING.value,
            "job_id": job_id,
            "attempts": attempt,
            "generating_since": _now(),
            "error_code": None,
        },
    )
    fresh = await _reload(order.id)
    if updated:
        oid = str(fresh.id)
        task = asyncio.create_task(_run_json_build(oid, job_id))
        _BUILD_TASKS[oid] = task
        task.add_done_callback(
            lambda t, k=oid: _BUILD_TASKS.pop(k, None) if _BUILD_TASKS.get(k) is t else None
        )
    return fresh


async def on_job_finished(job_id: str) -> None:
    """Legacy hook kept as a no-op/advance helper."""
    order = await ReportOrder.find_one(ReportOrder.job_id == job_id)
    if order is not None and order.status == S.GENERATING:
        await advance(order)


async def advance(order: ReportOrder) -> ReportOrder:
    """Checks an in-progress generating order; recovers if its worker died on restart."""
    if order.status != S.GENERATING:
        return order

    if order.job_id and order.job_id.startswith(_CLAIMED):
        if (_aware(order.updated_at) or _now()) > _now() - CLAIM_FOR:
            return order
        return await _retry_or_refund(order, order.error_code or "retry_interrupted")

    task = _BUILD_TASKS.get(str(order.id))
    if task is not None and not task.done():
        return order

    # Wait through long PDF/JSON builds + queued semaphore waits before declaring stale.
    if (_aware(order.generating_since) or _now()) > _now() - timedelta(seconds=240):
        return order
    return await _retry_or_refund(order, "job_missing")


async def _retry_or_refund(order: ReportOrder, reason: str) -> ReportOrder:
    # Claim this failed attempt. The task error handler and the sweep can both see the
    # same failure; only one may act on it.
    claimed = await _coll().update_one(
        {
            "_id": order.id,
            "status": S.GENERATING.value,
            "job_id": order.job_id,
            "attempts": order.attempts,
        },
        {
            "$set": {
                "error_code": reason,
                "job_id": f"{_CLAIMED}{uuid.uuid4().hex}",
                "updated_at": _now(),
            }
        },
    )
    order = await _reload(order.id)
    if claimed.modified_count != 1:
        return order
    if order.attempts < MAX_BUILD_ATTEMPTS:
        logger.warning(
            "Report order {} attempt {} failed ({}); retrying",
            order.order_number,
            order.attempts,
            reason,
        )
        return await queue_generation(order)
    if order.amount_paise == 0:
        # No gateway money: mark it failed and tell the buyer. Coins are only taken
        # when the report is ready, but give them back if that already happened.
        logger.error(
            "Report order {} ({} coins) failed {} times ({})",
            order.order_number,
            order.amount_coins,
            order.attempts,
            reason,
        )
        await _refund_coins(order, reason)
        await _set(order, S.GENERATING, {"status": S.FAILED.value, "failure_reason": reason[:300]})
        fresh = await _reload(order.id)
        _publish(fresh)
        return fresh
    logger.error(
        "Report order {} failed {} times ({}); refunding",
        order.order_number,
        order.attempts,
        reason,
    )
    return await start_refund(order, reason=f"The report could not be generated ({reason}).")


async def _charge_coins(order: ReportOrder) -> str | None:
    """Takes the order's coins once. Returns an error code if the wallet refused."""
    if order.amount_coins <= 0 or order.coins_charged_at is not None:
        return None
    from app.models.enums import TransactionReason
    from app.services import wallet as wallet_service

    try:
        await wallet_service.debit(
            user_id=order.user_id,
            amount_coins=order.amount_coins,
            reason=TransactionReason.FEATURE_USAGE,
            idempotency_key=f"report_store:charge:{order.id}",
            note=f"PDF report: {order.title} ({order.order_number})",
        )
    except AppError as exc:  # not enough coins, or a frozen wallet: retrying won't help
        code = exc.error_code or "coin_charge_refused"
        return "insufficient_coins" if code == "insufficient_balance" else code
    await _set(order, None, {"coins_charged_at": _now()})
    return None


async def _refund_coins(order: ReportOrder, reason: str) -> bool:
    """Gives back coins taken for this order. Safe to call twice."""
    if order.amount_coins <= 0 or order.coins_charged_at is None or order.coins_refunded_at:
        return False
    from app.models.enums import TransactionReason
    from app.services import wallet as wallet_service

    await wallet_service.credit(
        user_id=order.user_id,
        amount_coins=order.amount_coins,
        reason=TransactionReason.REFUND,
        idempotency_key=f"report_store:refund:{order.id}",
        note=f"Refund for PDF report {order.order_number}: {reason}"[:300],
        allow_when_frozen=True,
    )
    await _set(order, None, {"coins_refunded_at": _now()})
    return True


async def deliver_json(order: ReportOrder, data: dict[str, Any]) -> ReportOrder:
    refused = await _charge_coins(order)
    if refused is not None:
        logger.warning(
            "Report order {}: wallet refused {} coins ({})",
            order.order_number,
            order.amount_coins,
            refused,
        )
        await _set(
            order,
            S.GENERATING,
            {"status": S.FAILED.value, "error_code": refused, "failure_reason": refused},
        )
        fresh = await _reload(order.id)
        _publish(fresh)
        return fresh
    raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    changed = await _set(
        order,
        S.GENERATING,
        {
            "status": S.READY.value,
            "report_data": data,
            "report_schema_version": int(data.get("schema_version") or 1),
            "report_bytes": len(raw),
            "file_public_id": None,
            "file_bytes": 0,
            "ready_at": _now(),
            "error_code": None,
        },
    )
    fresh = await _reload(order.id)
    if not changed:
        if fresh.status != S.READY:
            await _refund_coins(fresh, "delivery_status_conflict")
            fresh = await _reload(order.id)
        return fresh
    logger.info("Report order {} saved as JSON ({} KB)", fresh.order_number, len(raw) // 1024)
    _publish(fresh)
    await send_ready_email(fresh, None)
    return await _reload(order.id)


def _publish(order: ReportOrder) -> None:
    try:
        from app.services import realtime

        realtime._broadcast(
            {"type": "report_order", "data": order_out(order).model_dump(mode="json")},
            to_user=str(order.user_id),
        )
    except Exception:  # noqa: BLE001 - a missed push only means the page polls
        logger.debug("Realtime push for report order {} failed", order.order_number)


async def send_ready_email(order: ReportOrder, pdf: bytes | None) -> bool:
    now = _now()
    claimed = await _coll().update_one(
        {
            "_id": order.id,
            "status": S.READY.value,
            "email_sent_at": None,
            "email_attempts": {"$lt": MAX_EMAIL_ATTEMPTS},
            "$or": [{"email_claimed_at": None}, {"email_claimed_at": {"$lt": now - CLAIM_FOR}}],
        },
        {"$set": {"email_claimed_at": now, "updated_at": now}, "$inc": {"email_attempts": 1}},
    )
    if claimed.modified_count != 1:
        return False
    from app.services.report_store import emails

    sent = await emails.send_ready(order, pdf)
    if sent:
        await _set(order, None, {"email_sent_at": _now()})
    else:
        await _set(order, None, {"email_claimed_at": None})
    return sent


# ------------------------------------------------------------------ refund


async def start_refund(order: ReportOrder, *, reason: str, admin: bool = False) -> ReportOrder:
    """Asks Razorpay for a full refund. `admin` also allows a delivered order."""
    allowed: tuple[S, ...] = (S.PAID, S.GENERATING, S.REFUND_PENDING) + (
        (S.READY,) if admin else ()
    )
    if order.status not in allowed:
        raise BadRequestError("This order cannot be refunded now.", error_code="refund_not_allowed")
    if order.amount_coins > 0 and order.amount_paise == 0:
        if order.coins_charged_at is None:
            raise BadRequestError(
                "No coins have been taken for this order yet.", error_code="coins_not_charged"
            )
        await _refund_coins(order, reason)
        await _set(
            order,
            allowed,
            {
                "status": S.REFUNDED.value,
                "refund_reason": reason[:300],
                "refund_requested_at": _now(),
                "refunded_at": _now(),
            },
        )
        fresh = await _reload(order.id)
        _publish(fresh)
        logger.info("Coins refunded for report order {}", fresh.order_number)
        return fresh
    if order.amount_paise == 0:
        raise BadRequestError(
            "A free report has nothing to refund.", error_code="free_order_no_refund"
        )
    first_time = order.status != S.REFUND_PENDING
    await _set(
        order,
        allowed,
        {
            "status": S.REFUND_PENDING.value,
            "refund_reason": reason[:300],
            "refund_requested_at": order.refund_requested_at or _now(),
        },
    )
    fresh = await _reload(order.id)
    fresh = await attempt_refund(fresh)
    if first_time:
        _publish(fresh)
        from app.services.report_store import emails

        await emails.send_refund_started(fresh)
    return fresh


async def attempt_refund(order: ReportOrder) -> ReportOrder:
    if order.status != S.REFUND_PENDING or order.refund_id or not order.razorpay_payment_id:
        return order
    if not settings.razorpay_configured:
        return order
    now = _now()
    claimed = await _coll().update_one(
        {
            "_id": order.id,
            "status": S.REFUND_PENDING.value,
            "refund_id": None,
            "$or": [{"refund_claimed_at": None}, {"refund_claimed_at": {"$lt": now - CLAIM_FOR}}],
        },
        {"$set": {"refund_claimed_at": now, "updated_at": now}, "$inc": {"refund_attempts": 1}},
    )
    if claimed.modified_count != 1:
        return order
    from app.services import payments

    try:
        result = await asyncio.to_thread(
            payments._razorpay().payment.refund,
            order.razorpay_payment_id,
            {
                "amount": order.amount_paise,
                "speed": "normal",
                "receipt": order.order_number,
                "notes": {
                    "order_number": order.order_number,
                    "reason": (order.refund_reason or "")[:200],
                },
            },
        )
    except Exception as exc:  # noqa: BLE001 - kept pending; the sweep retries with backoff
        logger.error("Refund for report order {} failed: {!r}", order.order_number, exc)
        await _set(order, None, {"refund_error": str(exc)[:300], "refund_claimed_at": None})
        return await _reload(order.id)

    fields: dict[str, Any] = {"refund_id": result.get("id"), "refund_error": None}
    if result.get("status") == "processed":
        fields.update(status=S.REFUNDED.value, refunded_at=_now())
    await _set(order, S.REFUND_PENDING, fields)
    logger.info("Refund {} started for report order {}", result.get("id"), order.order_number)
    return await _reload(order.id)


# --------------------------------------------------------------- download


async def get_data(order: ReportOrder) -> dict[str, Any]:
    """Returns the saved JSON report for a ready order (backfills legacy pre-JSON orders)."""
    if order.status != S.READY:
        raise NotFoundError("This report is not ready yet.", error_code="report_not_ready")
    if order.report_data is not None:
        return order.report_data
    from app.services.report_store import builders

    user = await User.get(order.user_id)
    async with _loop_sem(_BUILD_SEMS):
        data = await asyncio.to_thread(builders.build_data, order, user)
    raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    await _set(
        order,
        S.READY,
        {
            "report_data": data,
            "report_schema_version": int(data.get("schema_version") or 1),
            "report_bytes": len(raw),
        },
    )
    return data


async def download(order: ReportOrder) -> tuple[bytes, str]:
    """Renders the PDF on demand in memory from saved JSON (zero PDF stored in DB/cloud)."""
    if order.status != S.READY or (order.report_data is None and not order.file_public_id):
        raise NotFoundError("This report is not ready yet.", error_code="report_not_ready")
    if order.report_data is None and order.file_public_id:
        from app.services import storage

        data_bytes = await storage.fetch_private_file(order.file_public_id)
        await _coll().update_one({"_id": order.id}, {"$inc": {"downloads": 1}})
        return data_bytes, order.filename or f"{order.order_number}.pdf"

    from app.services.report_store import builders

    user = await User.get(order.user_id)
    async with _loop_sem(_PDF_SEMS):
        try:
            pdf_bytes = await asyncio.to_thread(
                builders.build, order, user, precomputed=order.report_data
            )
        finally:
            _release_memory()
    await _coll().update_one({"_id": order.id}, {"$inc": {"downloads": 1}})
    return pdf_bytes, order.filename or f"{order.order_number}.pdf"


async def queue_position(order: ReportOrder) -> int | None:
    if order.status != S.GENERATING:
        return None
    ahead = await ReportOrder.find(
        ReportOrder.status == S.GENERATING,
        {"created_at": {"$lt": order.created_at}},
    ).count()
    return ahead + 1


# ------------------------------------------------------------------- sweep


def _refund_backoff(attempts: int) -> timedelta:
    return timedelta(minutes=min(2**attempts, 360))


async def sweep_once() -> dict[str, int]:
    """One pass over every order that needs something done. Safe to run anywhere, any time."""
    now = _now()
    done = {"queued": 0, "advanced": 0, "emailed": 0, "refunds": 0, "expired": 0}

    stuck_paid = (
        await ReportOrder.find(
            ReportOrder.status == S.PAID, {"updated_at": {"$lt": now - timedelta(seconds=30)}}
        )
        .limit(SWEEP_BATCH)
        .to_list()
    )
    for order in stuck_paid:
        await queue_generation(order)
        done["queued"] += 1

    for order in (
        await ReportOrder.find(ReportOrder.status == S.GENERATING).limit(SWEEP_BATCH * 2).to_list()
    ):
        before = order.status
        order = await advance(order)
        done["advanced"] += int(order.status != before)

    unsent = (
        await ReportOrder.find(
            ReportOrder.status == S.READY,
            ReportOrder.email_sent_at == None,  # noqa: E711
            {"email_attempts": {"$lt": MAX_EMAIL_ATTEMPTS}},
            {"ready_at": {"$lt": now - timedelta(seconds=60)}},
        )
        .limit(SWEEP_BATCH)
        .to_list()
    )
    for order in unsent:
        done["emailed"] += int(await send_ready_email(order, None))

    pending = (
        await ReportOrder.find(
            ReportOrder.status == S.REFUND_PENDING,
            ReportOrder.refund_id == None,  # noqa: E711
            {"refund_attempts": {"$lt": MAX_REFUND_ATTEMPTS}},
        )
        .limit(SWEEP_BATCH)
        .to_list()
    )
    for order in pending:
        if (_aware(order.updated_at) or now) > now - _refund_backoff(order.refund_attempts):
            continue
        order = await attempt_refund(order)
        done["refunds"] += int(bool(order.refund_id))

    stale = (
        await ReportOrder.find(
            {"status": {"$in": [S.CREATED.value, S.PAYMENT_FAILED.value]}},
            {"created_at": {"$lt": now - ORDER_TTL}},
        )
        .limit(SWEEP_BATCH)
        .to_list()
    )
    for order in stale:
        order = await reconcile(order)
        if order.status in (S.CREATED, S.PAYMENT_FAILED) and await _set(
            order, (S.CREATED, S.PAYMENT_FAILED), {"status": S.EXPIRED.value}
        ):
            done["expired"] += 1

    if any(done.values()):
        logger.info("Report Store sweep: {}", done)
    return done


async def sweeper_loop() -> None:
    await asyncio.sleep(5)
    while True:
        try:
            await sweep_once()
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - never let the loop die
            logger.exception("Report Store sweep failed")
        await asyncio.sleep(SWEEP_SECONDS)
