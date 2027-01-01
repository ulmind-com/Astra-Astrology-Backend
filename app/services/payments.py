"""Razorpay recharges.

The one rule here: **the browser never decides that money arrived.** A wallet is
credited only after a signature made with our secret checks out, and the amount
credited is read from Razorpay's own record of the payment — never from the
request body, which the user controls.

Two independent paths confirm a payment:

* the browser callback, which is instant but is lost whenever the user's app
  switches away to a UPI app and does not come back;
* the webhook, which always arrives (Razorpay retries) but can be delayed.

Both call the same credit, and the idempotency key makes the second one a no-op.
"""

import asyncio
import hashlib
import hmac
import json
import random
import secrets
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import razorpay
import requests
from loguru import logger

from app.core.config import settings
from app.core.exceptions import (
    BadRequestError,
    NotFoundError,
    ServiceUnavailableError,
    TooManyRequestsError,
    UnauthorizedError,
)
from app.models.enums import PaymentOrderStatus, TransactionDirection, TransactionReason
from app.models.user import User
from app.models.wallet import (
    PaymentOrder,
    TransactionRef,
    WalletTransaction,
    WebhookEvent,
)
from app.services import settings as settings_service
from app.services import wallet as wallet_service

_client: razorpay.Client | None = None


# Waits before asking again when Razorpay answers 429, in seconds. Short, because
# a buyer is watching the button.
_BUSY_WAITS = (0.6, 1.8)
_BUSY_WAIT_MAX = 2.0


def _busy_wait(response: requests.Response, planned: float) -> float:
    """How long to wait: what Razorpay asked for if it said, but never long."""
    asked = response.headers.get("Retry-After", "").strip()
    if asked.isdecimal():
        return min(float(asked), _BUSY_WAIT_MAX)
    # A little spread, so buyers refused together do not all come back together.
    return planned * random.uniform(0.85, 1.1)


class _TimeoutSession(requests.Session):
    """Requests session that guarantees every Razorpay HTTP call has a timeout,
    and asks again when Razorpay is too busy to take it.

    Only a 429 is repeated: it means the request was turned away before anything
    happened, so no second order, charge or refund can come of it. After a timeout
    or a 5xx the first one may have gone through, so those are left alone.
    """

    def request(self, *args: Any, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", 15)
        response = super().request(*args, **kwargs)
        for planned in _BUSY_WAITS:
            if response.status_code != 429:
                break
            wait = _busy_wait(response, planned)
            logger.warning("Razorpay is busy (429); asking again in {:.1f}s", wait)
            time.sleep(wait)  # runs in a worker thread, never on the event loop
            response = super().request(*args, **kwargs)
        return response


def is_enabled() -> bool:
    return settings.razorpay_configured


def _razorpay() -> razorpay.Client:
    global _client
    if not is_enabled():
        raise ServiceUnavailableError(
            "Payments are not configured yet. Please try again later.",
            error_code="payments_unavailable",
        )
    if _client is None:
        _client = razorpay.Client(
            session=_TimeoutSession(),
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        )
    return _client


def _sign(payload: str, secret: str) -> str:
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


# ------------------------------------------------------------------ order


async def create_order(user: User, amount_paise: int) -> PaymentOrder:
    """Opens a Razorpay order for a recharge."""
    # The limits an admin set, not whatever was in the environment at deploy.
    platform = await settings_service.get_settings()
    if amount_paise < platform.min_recharge_paise:
        raise BadRequestError(
            f"The smallest recharge is ₹{platform.min_recharge_paise // 100}.",
            error_code="amount_too_small",
        )
    if amount_paise > platform.max_recharge_paise:
        raise BadRequestError(
            f"The largest recharge is ₹{platform.max_recharge_paise // 100}.",
            error_code="amount_too_large",
        )
    # Whole rupees only. With an integer coin rate this is what guarantees the
    # coin count is exact — ₹99.55 at 10 coins/₹ would be 995.5 coins.
    if amount_paise % 100 != 0:
        raise BadRequestError(
            "Please recharge a whole number of rupees.",
            error_code="not_whole_rupees",
        )

    wallet = await wallet_service.get_or_create_wallet(user.id)
    if wallet.is_frozen:
        raise BadRequestError(
            "This wallet is frozen. Please contact support.", error_code="wallet_frozen"
        )

    # Stops the endpoint being used to hammer Razorpay with orders.
    one_hour_ago = datetime.now(UTC) - timedelta(hours=1)
    recent = await PaymentOrder.find(
        PaymentOrder.user_id == user.id,
        PaymentOrder.created_at > one_hour_ago,
    ).count()
    if recent >= settings.RECHARGE_ORDERS_PER_HOUR:
        raise TooManyRequestsError(
            "Too many recharge attempts. Please wait a while and try again.",
            error_code="too_many_orders",
        )

    # Frozen here, not read again at credit time: the user is about to be shown
    # this many coins, and an admin changing the rate mid-checkout must not
    # change what they get for the money they are paying now.
    coins_per_rupee = platform.coins_per_rupee
    coins = settings_service.coins_for(amount_paise, coins_per_rupee)

    receipt = f"rcg_{secrets.token_hex(8)}"
    try:
        created: dict[str, Any] = await asyncio.to_thread(
            _razorpay().order.create,
            {
                "amount": amount_paise,
                "currency": settings.WALLET_CURRENCY,
                "receipt": receipt,
                "notes": {"user_id": str(user.id), "purpose": "wallet_recharge"},
            },
        )
    except Exception as exc:  # noqa: BLE001 - surfaced as 503
        logger.opt(exception=exc).error("Razorpay order creation failed for {}", user.email)
        raise ServiceUnavailableError(
            "Could not start the payment. Please try again.",
            error_code="order_failed",
        ) from exc

    order = PaymentOrder(
        user_id=user.id,
        razorpay_order_id=created["id"],
        receipt=receipt,
        amount_paise=amount_paise,
        currency=settings.WALLET_CURRENCY,
        coins_per_rupee=coins_per_rupee,
        coins=coins,
    )
    await order.insert()
    logger.info(
        "Recharge order {} opened for {}: {} paise -> {} coins at {}/rupee",
        order.razorpay_order_id,
        user.email,
        amount_paise,
        coins,
        coins_per_rupee,
    )
    return order


# --------------------------------------------------------------- crediting


async def _fetch_payment(payment_id: str) -> dict[str, Any]:
    try:
        return await asyncio.to_thread(_razorpay().payment.fetch, payment_id)
    except Exception as exc:  # noqa: BLE001
        logger.opt(exception=exc).error("Could not fetch Razorpay payment {}", payment_id)
        raise ServiceUnavailableError(
            "Could not confirm the payment with the gateway. If money was debited it "
            "will be credited automatically.",
            error_code="payment_fetch_failed",
        ) from exc


async def _credit_for_payment(
    *, order: PaymentOrder, payment: dict[str, Any], via: str
) -> tuple[bool, int]:
    """Credits the wallet for a captured payment. Returns (was_new, amount)."""
    payment_id = payment["id"]
    status = payment.get("status")

    # Only `captured` credits. `authorized` means the bank is holding the money
    # but Razorpay has not taken it — that hold can still be voided or expire,
    # and a wallet credited from it could be spent on money that never settles.
    # Checkout auto-captures, so `payment.captured` follows within moments.
    if status != "captured":
        logger.info("Payment {} is '{}', not crediting yet.", payment_id, status)
        return False, 0

    # The order and currency must match what was opened if Razorpay included them.
    payment_order_id = payment.get("order_id")
    if payment_order_id and payment_order_id != order.razorpay_order_id:
        logger.error(
            "Payment {} belongs to order {} not {} — refusing to credit.",
            payment_id,
            payment_order_id,
            order.razorpay_order_id,
        )
        raise BadRequestError(
            "The payment does not match the order.", error_code="order_mismatch"
        )

    payment_currency = payment.get("currency")
    if payment_currency and payment_currency != order.currency:
        logger.error(
            "Payment {} currency {} does not match order {} currency {} — refusing to credit.",
            payment_id,
            payment_currency,
            order.razorpay_order_id,
            order.currency,
        )
        raise BadRequestError(
            "The payment currency does not match the order.", error_code="currency_mismatch"
        )

    # The amount is Razorpay's, not the caller's. It must also match what we
    # asked for, or something has been tampered with.
    amount_paise = int(payment["amount"])
    if amount_paise != order.amount_paise:
        logger.error(
            "Payment {} is {} paise but order {} was for {} — refusing to credit.",
            payment_id,
            amount_paise,
            order.razorpay_order_id,
            order.amount_paise,
        )
        raise BadRequestError(
            "The payment does not match the order.", error_code="amount_mismatch"
        )

    # The coins quoted when the order was opened — never a fresh lookup, so a
    # rate change while the checkout was open cannot alter what was promised.
    _, was_new = await wallet_service.credit(
        user_id=order.user_id,
        amount_coins=order.coins,
        reason=TransactionReason.RECHARGE,
        # The payment id, so the callback and the webhook collapse into one row.
        idempotency_key=f"rzp_payment:{payment_id}",
        ref=TransactionRef(
            razorpay_order_id=order.razorpay_order_id, razorpay_payment_id=payment_id
        ),
        note=f"₹{amount_paise // 100} recharge → {order.coins} coins",
        amount_paise=amount_paise,
        coins_per_rupee=order.coins_per_rupee,
    )

    if order.status is not PaymentOrderStatus.PAID:
        order.status = PaymentOrderStatus.PAID
        order.razorpay_payment_id = payment_id
        order.method = payment.get("method")
        order.verified_via = via
        order.paid_at = datetime.now(UTC)
        await order.save()

    return was_new, amount_paise


# ------------------------------------------------------- browser callback


async def verify_callback(
    *, user: User, order_id: str, payment_id: str, signature: str
) -> tuple[PaymentOrder, bool]:
    """Confirms the payment the browser just reported."""
    expected = _sign(f"{order_id}|{payment_id}", settings.RAZORPAY_KEY_SECRET)
    if not hmac.compare_digest(expected, signature):
        logger.warning("Bad payment signature from user {} for order {}", user.email, order_id)
        raise UnauthorizedError(
            "This payment could not be verified.", error_code="invalid_signature"
        )

    order = await PaymentOrder.find_one(PaymentOrder.razorpay_order_id == order_id)
    if order is None:
        raise NotFoundError("Payment order not found.", error_code="order_not_found")
    if order.user_id != user.id:
        raise NotFoundError("Payment order not found.", error_code="order_not_found")

    payment = await _fetch_payment(payment_id)
    was_new, _ = await _credit_for_payment(order=order, payment=payment, via="callback")
    return order, was_new


# ------------------------------------------------------------------ webhook


def verify_webhook_signature(raw_body: bytes, signature: str | None) -> None:
    """Checks the signature over the *raw* bytes.

    Re-serialising the JSON first would change the bytes and break the digest,
    so the body must never be parsed before this runs.
    """
    if not settings.razorpay_webhook_configured:
        # Processing an unverifiable webhook would let anyone credit any wallet.
        logger.error("Razorpay webhook received but RAZORPAY_WEBHOOK_SECRET is not set.")
        raise UnauthorizedError(
            "Webhooks are not configured.", error_code="webhook_not_configured"
        )
    if not signature:
        raise UnauthorizedError("Missing signature.", error_code="missing_signature")

    expected = hmac.new(
        settings.RAZORPAY_WEBHOOK_SECRET.encode(), raw_body, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        logger.warning("Rejected a Razorpay webhook with a bad signature.")
        raise UnauthorizedError("Invalid signature.", error_code="invalid_signature")


# Razorpay lets an account subscribe to every event it emits. Recording the
# ones we do nothing with would fill the collection with noise, so unknown
# events are acknowledged and dropped without a write.
HANDLED_EVENTS = frozenset(
    {
        "payment.captured",
        "payment.authorized",
        "order.paid",
        "payment.failed",
        "refund.processed",
    }
)


def _webhook_dedup_key(event: str, event_id: str | None, body: dict[str, Any]) -> str:
    """Builds an idempotency key when Razorpay's X-Razorpay-Event-Id header is absent."""
    if event_id:
        return event_id

    payload = body.get("payload") or {}
    entity_id = (
        payload.get("payment", {}).get("entity", {}).get("id")
        or payload.get("refund", {}).get("entity", {}).get("id")
        or payload.get("order", {}).get("entity", {}).get("id")
    )
    if entity_id:
        return f"{event}:{entity_id}"

    digest = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()[:16]
    return f"{event}:{body.get('created_at')}:{digest}"


async def handle_webhook(*, event_id: str | None, body: dict[str, Any]) -> str:
    """Processes one verified webhook. Safe to call twice with the same event."""
    event = body.get("event", "")

    if event not in HANDLED_EVENTS:
        logger.debug("Ignoring Razorpay event '{}'.", event)
        return "ignored"

    key = _webhook_dedup_key(event, event_id, body)

    record = WebhookEvent(event_id=key, event=event, payload=body)
    try:
        await record.insert()
    except Exception as exc:  # DuplicateKeyError - Razorpay retried
        if type(exc).__name__ != "DuplicateKeyError":
            raise
        logger.info("Razorpay webhook {} already handled.", key)
        return "duplicate"

    try:
        result = await _dispatch(event, body)
        record.processed_at = datetime.now(UTC)
        record.result = result
        await record.save()
        return result
    except Exception:
        # Release the idempotency lock so Razorpay's retry can re-process a
        # transiently failed delivery instead of seeing "duplicate" and losing the payment.
        try:
            await record.delete()
        except Exception as cleanup_exc:  # noqa: BLE001
            logger.warning("Failed to roll back WebhookEvent {}: {}", key, cleanup_exc)
        raise


async def _dispatch(event: str, body: dict[str, Any]) -> str:
    payload = body.get("payload", {})

    if event in {"payment.captured", "payment.authorized", "order.paid"}:
        payment = dict(payload.get("payment", {}).get("entity", {}) or {})
        order_entity = payload.get("order", {}).get("entity", {}) or {}
        order_id = payment.get("order_id") or order_entity.get("id")
        if not order_id:
            return "ignored_no_order"

        # Razorpay `order.paid` carries both `order.entity` (status="paid") and
        # `payment.entity` (status="captured"). Merge order metadata as fallbacks.
        if event == "order.paid" and order_entity.get("status") == "paid":
            payment.setdefault("order_id", order_id)
            payment.setdefault("status", "captured")
            if "amount" not in payment and (
                order_entity.get("amount_paid") or order_entity.get("amount")
            ):
                payment["amount"] = (
                    order_entity.get("amount_paid") or order_entity.get("amount")
                )
            if "currency" not in payment and order_entity.get("currency"):
                payment["currency"] = order_entity.get("currency")
            if not payment.get("id"):
                payment["id"] = f"order_paid:{order_id}"

        if order_entity.get("notes") or payment.get("notes"):
            payment["notes"] = {
                **(order_entity.get("notes") or {}),
                **(payment.get("notes") or {}),
            }

        order = await PaymentOrder.find_one(PaymentOrder.razorpay_order_id == order_id)
        if order is None:
            # 1. Check if it is a shop order
            from app.models.shop import ShopOrder
            shop_order = await ShopOrder.find_one(ShopOrder.razorpay_order_id == order_id)
            if shop_order is not None:
                if payment.get("status") != "captured":
                    return "awaiting_capture"
                payment_id = payment.get("id") or f"webhook_{order_id}"
                from app.services.shop_order_service import ShopOrderService
                result = await ShopOrderService.confirm_order_from_webhook(
                    order=shop_order,
                    payment_id=payment_id,
                    payment=payment,
                )
                logger.info("Shop order {} processed from webhook with result: {}", shop_order.order_number, result)
                return f"shop_order_{result}"

            # 2. Check if it is a live Puja booking
            from app.models.purohit import PujaBooking

            puja_booking = await PujaBooking.find_one(PujaBooking.razorpay_order_id == order_id)
            if puja_booking is not None:
                if payment.get("status") != "captured":
                    return "awaiting_capture"
                payment_id = payment.get("id") or f"webhook_{order_id}"
                from app.services import purohit_service

                puja_result = await purohit_service.confirm_puja_from_webhook(
                    booking=puja_booking,
                    payment_id=payment_id,
                    payment=payment,
                )
                logger.info("Puja booking {} processed from webhook: {}", puja_booking.booking_number, puja_result)
                return f"puja_{puja_result}"

            # 3. A Report Store order
            from app.models.report_store import ReportOrder

            report_order = await ReportOrder.find_one(ReportOrder.razorpay_order_id == order_id)
            if report_order is not None:
                from app.services.report_store import orders as report_orders

                return await report_orders.settle_from_webhook(report_order, payment)

            # 4. Check if it is a course purchase
            from app.services.course_service import CourseService

            if payment.get("status") != "captured":
                return "awaiting_capture"
            result = await CourseService.enroll_from_webhook(
                razorpay_order_id=order_id, payment=payment
            )
            if result == "not_a_course_order":
                logger.warning("Webhook for unknown order {}", order_id)
                return "unknown_order"
            return result
        if payment.get("status") != "captured":
            # Authorised only: the money is held, not taken. `payment.captured`
            # follows, and that is what credits.
            return "awaiting_capture"
        was_new, _ = await _credit_for_payment(order=order, payment=payment, via="webhook")
        return "credited" if was_new else "already_credited"

    if event == "payment.failed":
        payment = payload.get("payment", {}).get("entity", {})
        order_id = payment.get("order_id")
        order = (
            await PaymentOrder.find_one(PaymentOrder.razorpay_order_id == order_id)
            if order_id
            else None
        )
        if order is None and order_id:
            # 1. Check shop order failure
            from app.models.shop import ShopOrder
            shop_order = await ShopOrder.find_one(ShopOrder.razorpay_order_id == order_id)
            if shop_order is not None:
                from app.services.shop_order_service import ShopOrderService
                await ShopOrderService.handle_payment_failure_from_webhook(
                    order=shop_order,
                    payment=payment,
                )
                return "shop_order_marked_failed"

            # 2. Check if it is a live Puja booking failure
            from app.models.purohit import PujaBooking

            puja_booking = await PujaBooking.find_one(PujaBooking.razorpay_order_id == order_id)
            if puja_booking is not None:
                from app.services import purohit_service

                await purohit_service.mark_puja_payment_failed_from_webhook(booking=puja_booking)
                return "puja_payment_marked_failed"

            # 3. A Report Store order whose payment failed
            from app.models.report_store import ReportOrder

            report_order = await ReportOrder.find_one(ReportOrder.razorpay_order_id == order_id)
            if report_order is not None:
                from app.services.report_store import orders as report_orders

                return await report_orders.mark_payment_failed(report_order, payment)

            # 4. A course purchase that failed
            from app.services.course_service import CourseService

            return await CourseService.fail_course_order(
                razorpay_order_id=order_id, payment=payment
            )
        if order is not None and order.status is PaymentOrderStatus.CREATED:
            order.status = PaymentOrderStatus.FAILED
            order.razorpay_payment_id = payment.get("id")
            order.failure_reason = payment.get("error_description") or payment.get(
                "error_reason"
            )
            await order.save()
        return "marked_failed"

    if event == "refund.processed":
        refund = payload.get("refund", {}).get("entity", {})
        payment_id = refund.get("payment_id")
        amount_paise = int(refund.get("amount") or 0)
        order = (
            await PaymentOrder.find_one(PaymentOrder.razorpay_payment_id == payment_id)
            if payment_id
            else None
        )
        if order is None and payment_id and amount_paise > 0:
            from app.services.report_store import orders as report_orders

            report_result = await report_orders.mark_refunded(payment_id, refund)
            if report_result is not None:
                return report_result

            from app.services.course_service import CourseService

            course_result = await CourseService.refund_course_order(
                razorpay_payment_id=payment_id,
                amount_paise=amount_paise,
                refund=refund,
            )
            if course_result != "not_a_course_order":
                return course_result
        if order is None or amount_paise <= 0:
            return "unknown_refund"

        # Reverse the coins that recharge actually created, found through the
        # original ledger row — never recomputed at today's rate. If the rate
        # has changed since, recomputing would take back the wrong number and
        # leave the user with coins they no longer paid for.
        original = await WalletTransaction.find_one(
            WalletTransaction.ref.razorpay_payment_id == payment_id,
            WalletTransaction.direction == TransactionDirection.CREDIT,
            WalletTransaction.reason == TransactionReason.RECHARGE,
        )
        if original is None:
            logger.warning("Refund {} has no recharge to reverse.", refund.get("id"))
            return "nothing_to_reverse"

        # A partial refund takes back the same share of the coins.
        coins_to_take = (
            original.amount_coins
            if amount_paise >= (original.amount_paise or order.amount_paise)
            else (original.amount_coins * amount_paise)
            // (original.amount_paise or order.amount_paise)
        )

        # A refund can leave the balance short if the coins were already spent,
        # so this is allowed to be refused.
        try:
            await wallet_service.debit(
                user_id=order.user_id,
                amount_coins=coins_to_take,
                reason=TransactionReason.REFUND,
                idempotency_key=f"rzp_refund:{refund.get('id')}",
                ref=TransactionRef(
                    razorpay_order_id=order.razorpay_order_id,
                    razorpay_payment_id=payment_id,
                    razorpay_refund_id=refund.get("id"),
                ),
                note=f"Refund of ₹{amount_paise // 100} → {coins_to_take} coins taken back",
                allow_when_frozen=True,
                amount_paise=amount_paise,
                coins_per_rupee=original.coins_per_rupee,
            )
        except BadRequestError:
            logger.error(
                "Refund {} could not be taken back from wallet {} — balance already spent.",
                refund.get("id"),
                order.user_id,
            )
            return "refund_unrecoverable"
        return "refunded"

    return "ignored"


# ------------------------------------------------------------- reconcile


async def reconcile_order(order: PaymentOrder) -> PaymentOrder:
    """Asks Razorpay what actually happened to an order still sitting at
    `created` — the repair path when both confirmations were lost."""
    try:
        payments = await asyncio.to_thread(
            _razorpay().order.payments, order.razorpay_order_id
        )
    except Exception as exc:  # noqa: BLE001
        raise ServiceUnavailableError(
            "Could not reach the payment gateway.", error_code="gateway_unavailable"
        ) from exc

    for payment in payments.get("items", []):
        if payment.get("status") == "captured":
            await _credit_for_payment(order=order, payment=payment, via="reconcile")
            break
    else:
        if order.status is PaymentOrderStatus.CREATED:
            order.status = PaymentOrderStatus.FAILED
            order.failure_reason = "No successful payment found for this order."
            await order.save()

    return order
