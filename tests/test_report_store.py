"""Report Store: paying for a report, getting it, and getting money back when it fails.

The money paths are the ones tested hardest: a payment is only believed after
Razorpay confirms it, it settles once however many times it is reported, a
failed build is retried once and then refunded, and nobody can read another
buyer's order or file.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
from typing import Any
from unittest.mock import AsyncMock, patch

import pymupdf
import pytest
from httpx import AsyncClient

from app.core.config import settings as app_settings
from app.core.exceptions import BadRequestError
from app.models.enums import TransactionReason
from app.models.report_store import ReportOrder, ReportOrderStatus, ReportProduct
from app.models.user import User
from app.services import wallet as wallet_service
from app.services.report_store import orders as report_orders
from app.services.storage import UploadResult
from tests.test_calls import signed_in

P = "/api/v1"
pytestmark = pytest.mark.usefixtures("fake_firebase")

KEY_SECRET = "test_report_key_secret"
WEBHOOK_SECRET = "test_report_webhook_secret"
S = ReportOrderStatus


def _pdf(text: str = "report") -> bytes:
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


class _FakeRazorpay:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.refunds: list[tuple[str, dict[str, Any]]] = []
        self.order_payments: dict[str, list[dict[str, Any]]] = {}
        self.order = self
        self.payment = self

    # order.create / order.payments
    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        self.created.append(data)
        return {"id": f"order_rs_{len(self.created)}", **data}

    def payments(self, order_id: str) -> dict[str, Any]:
        return {"items": self.order_payments.get(order_id, [])}

    # payment.refund
    def refund(self, payment_id: str, data: dict[str, Any]) -> dict[str, Any]:
        self.refunds.append((payment_id, data))
        return {"id": f"rfnd_{len(self.refunds)}", "status": "pending", "amount": data["amount"]}


@pytest.fixture
def rzp(monkeypatch: pytest.MonkeyPatch) -> _FakeRazorpay:
    fake = _FakeRazorpay()
    monkeypatch.setattr(app_settings, "RAZORPAY_KEY_ID", "rzp_test_fake")
    monkeypatch.setattr(app_settings, "RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setattr(app_settings, "RAZORPAY_WEBHOOK_SECRET", WEBHOOK_SECRET)
    monkeypatch.setattr("app.services.payments._razorpay", lambda: fake)
    return fake


@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> dict[str, bytes]:
    """Cloudinary private storage, in memory."""
    files: dict[str, bytes] = {}

    async def upload(data: bytes, *, public_id: str) -> UploadResult:
        assert data.startswith(b"%PDF")
        files[public_id] = data
        return UploadResult(
            url="", public_id=public_id, resource_type="raw", bytes=len(data), folder=""
        )

    async def fetch(public_id: str) -> bytes:
        return files[public_id]

    monkeypatch.setattr("app.services.storage.upload_private_pdf", upload)
    monkeypatch.setattr("app.services.storage.fetch_private_file", fetch)
    return files


@pytest.fixture
def builds(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replaces the real report engines; append "fail" to make the next build fail."""
    plan: list[str] = []

    def build_data(order: ReportOrder, user: Any = None) -> dict[str, Any]:
        if plan and plan.pop(0) == "fail":
            raise RuntimeError("engine exploded")
        return {
            "schema_version": 1,
            "template": order.template.value,
            "language": order.language,
            "order_number": order.order_number,
        }

    def build(
        order: ReportOrder, user: Any = None, *, precomputed: dict[str, Any] | None = None
    ) -> bytes:
        tag = (precomputed or {}).get("order_number") or order.order_number
        return _pdf(str(tag))

    monkeypatch.setattr("app.services.report_store.builders.build_data", build_data)
    monkeypatch.setattr("app.services.report_store.builders.build", build)
    return plan


async def _product(slug: str = "kundli-report", **extra: Any) -> ReportProduct:
    product = await ReportProduct.find_one(ReportProduct.slug == slug)
    assert product is not None, "default products should be seeded at startup"
    product.active = True
    extra.setdefault("price_coins", 0)  # the rupee (Razorpay) flow unless a test asks for coins
    for k, v in extra.items():
        setattr(product, k, v)
    await product.save()
    return product


def _person(**extra: Any) -> dict[str, Any]:
    return {
        "name": "Asha",
        "gender": "female",
        "day": 12,
        "month": 1,
        "year": 1995,
        "hour": 12,
        "minute": 16,
        "place": "Varanasi",
        "latitude": 25.32,
        "longitude": 82.97,
        "timezone_name": "Asia/Kolkata",
        **extra,
    }


async def _checkout(client: AsyncClient, headers: dict, **body: Any) -> dict[str, Any]:
    payload = {"product_slug": "kundli-report", "language": "en", "person": _person(), **body}
    resp = await client.post(f"{P}/reports/checkout", headers=headers, json=payload)
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


def _sig(order_id: str, payment_id: str) -> str:
    return hmac.new(
        KEY_SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256
    ).hexdigest()


def _captured(order_id: str, payment_id: str, amount: int) -> dict[str, Any]:
    return {
        "id": payment_id,
        "order_id": order_id,
        "status": "captured",
        "amount": amount,
        "currency": "INR",
        "method": "upi",
    }


async def _pay(client: AsyncClient, headers: dict, checkout: dict, payment_id: str) -> Any:
    rzp_order = checkout["razorpay_order_id"]
    with patch(
        "app.services.payments._fetch_payment",
        new=AsyncMock(return_value=_captured(rzp_order, payment_id, checkout["amount_paise"])),
    ):
        return await client.post(
            f"{P}/reports/orders/{checkout['order']['id']}/verify",
            headers=headers,
            json={
                "razorpay_order_id": rzp_order,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": _sig(rzp_order, payment_id),
            },
        )


async def _wait_for(order_id: str, states: set[S], seconds: float = 60) -> ReportOrder:
    """Waits for the background build; nudges the order along like the sweep does."""
    deadline = asyncio.get_running_loop().time() + seconds
    while True:
        order = await ReportOrder.get(order_id)
        assert order is not None
        if order.status in states:
            return order
        if asyncio.get_running_loop().time() > deadline:
            raise AssertionError(f"order stuck in {order.status} ({order.error_code})")
        await report_orders.advance(order)
        await asyncio.sleep(0.3)


async def _wait_for_refund(order_id: str, seconds: float = 30) -> ReportOrder:
    """The order turns refund_pending a moment before Razorpay's refund id is stored."""
    deadline = asyncio.get_running_loop().time() + seconds
    while True:
        order = await ReportOrder.get(order_id)
        assert order is not None
        if order.refund_id:
            return order
        if asyncio.get_running_loop().time() > deadline:
            raise AssertionError(f"no refund id (status {order.status}, {order.refund_error})")
        await asyncio.sleep(0.3)


# --------------------------------------------------------------- catalogue


async def test_only_active_products_are_listed(client: AsyncClient) -> None:
    listed = await client.get(f"{P}/reports/products")
    assert listed.status_code == 200
    assert listed.json()["data"] == []  # seeded inactive; the client turns them on

    await _product("kundli-report")
    listed = await client.get(f"{P}/reports/products?lang=bn")
    slugs = [p["slug"] for p in listed.json()["data"]]
    assert slugs == ["kundli-report"]
    hidden = await client.get(f"{P}/reports/products/lal-kitab-report")
    assert hidden.status_code == 404


async def test_checkout_needs_login(client: AsyncClient, rzp: _FakeRazorpay) -> None:
    await _product()
    resp = await client.post(
        f"{P}/reports/checkout",
        json={"product_slug": "kundli-report", "person": _person()},
    )
    assert resp.status_code == 401
    assert rzp.created == []


# --------------------------------------------------------------- checkout


async def test_checkout_writes_the_order_and_opens_razorpay(
    client: AsyncClient, rzp: _FakeRazorpay
) -> None:
    product = await _product()
    headers = await signed_in(client, "rs_buyer1@test.dev")
    data = await _checkout(client, headers)

    assert data["already_paid"] is False
    assert data["amount_paise"] == product.price_paise
    assert data["razorpay_key_id"] == "rzp_test_fake"
    order = await ReportOrder.get(data["order"]["id"])
    assert order is not None and order.status == S.CREATED
    assert order.razorpay_order_id == data["razorpay_order_id"]
    assert rzp.created[0]["amount"] == product.price_paise
    assert rzp.created[0]["notes"]["purpose"] == "report_order"


async def test_a_double_click_reuses_the_same_order(
    client: AsyncClient, rzp: _FakeRazorpay
) -> None:
    await _product()
    headers = await signed_in(client, "rs_buyer2@test.dev")
    first = await _checkout(client, headers)
    second = await _checkout(client, headers)
    assert first["order"]["id"] == second["order"]["id"]
    assert len(rzp.created) == 1


async def test_checkout_rules(client: AsyncClient, rzp: _FakeRazorpay) -> None:
    await _product("kundli-milan-report")
    await _product("varshphal-2027")
    await _product()
    headers = await signed_in(client, "rs_buyer3@test.dev")

    async def post(**body: Any) -> Any:
        payload = {"product_slug": "kundli-report", "person": _person(), **body}
        return await client.post(f"{P}/reports/checkout", headers=headers, json=payload)

    no_partner = await post(product_slug="kundli-milan-report")
    assert no_partner.json()["error_code"] == "partner_required"
    unknown_time = await post(person=_person(time_known=False, hour=None, minute=None))
    assert unknown_time.json()["error_code"] == "birth_time_required"
    future_birth = await post(product_slug="varshphal-2027", person=_person(year=2028))
    assert future_birth.status_code == 422 or future_birth.json()["error_code"] in (
        "birth_after_report_year",
        "validation_error",
    )
    no_time_given = await post(person=_person(hour=None))
    assert no_time_given.status_code == 422
    assert rzp.created == []


# ---------------------------------------------------------------- payment


async def test_paid_order_is_built_stored_and_downloadable(
    client: AsyncClient, rzp: _FakeRazorpay, stored: dict[str, bytes], builds: list[str]
) -> None:
    await _product()
    headers = await signed_in(client, "rs_buyer4@test.dev")
    checkout = await _checkout(client, headers)

    paid = await _pay(client, headers, checkout, "pay_rs_1")
    assert paid.status_code == 200, paid.text
    assert paid.json()["data"]["status"] in ("paid", "generating", "ready")

    order = await _wait_for(checkout["order"]["id"], {S.READY})
    assert order.razorpay_payment_id == "pay_rs_1"
    assert order.verified_via == "callback"
    assert order.file_public_id is None  # no PDF binary saved in DB or cloud storage
    assert stored == {}
    assert isinstance(order.report_data, dict)
    assert order.report_data["order_number"] == order.order_number
    assert order.report_bytes > 0
    assert order.email_sent_at is not None  # Resend is off in tests, so "sent"

    got_data = await client.get(f"{P}/reports/orders/{order.id}/data", headers=headers)
    assert got_data.status_code == 200
    assert got_data.json()["data"]["report_data"]["order_number"] == order.order_number

    got = await client.get(f"{P}/reports/orders/{order.id}/download", headers=headers)
    assert got.status_code == 200
    assert got.headers["content-type"] == "application/pdf"
    assert got.content.startswith(b"%PDF")

    mine = await client.get(f"{P}/reports/orders", headers=headers)
    assert [o["id"] for o in mine.json()["data"]["items"]] == [str(order.id)]


async def test_a_forged_signature_is_refused(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str]
) -> None:
    await _product()
    headers = await signed_in(client, "rs_buyer5@test.dev")
    checkout = await _checkout(client, headers)
    resp = await client.post(
        f"{P}/reports/orders/{checkout['order']['id']}/verify",
        headers=headers,
        json={
            "razorpay_order_id": checkout["razorpay_order_id"],
            "razorpay_payment_id": "pay_fake",
            "razorpay_signature": "0" * 64,
        },
    )
    assert resp.status_code == 401
    order = await ReportOrder.get(checkout["order"]["id"])
    assert order is not None and order.status == S.CREATED


async def test_a_payment_for_a_smaller_amount_does_not_settle(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str]
) -> None:
    await _product()
    headers = await signed_in(client, "rs_buyer6@test.dev")
    checkout = await _checkout(client, headers)
    rzp_order = checkout["razorpay_order_id"]
    with patch(
        "app.services.payments._fetch_payment",
        new=AsyncMock(return_value=_captured(rzp_order, "pay_cheap", 100)),
    ):
        resp = await client.post(
            f"{P}/reports/orders/{checkout['order']['id']}/verify",
            headers=headers,
            json={
                "razorpay_order_id": rzp_order,
                "razorpay_payment_id": "pay_cheap",
                "razorpay_signature": _sig(rzp_order, "pay_cheap"),
            },
        )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "amount_mismatch"
    order = await ReportOrder.get(checkout["order"]["id"])
    assert order is not None and order.status == S.CREATED


async def test_webhook_and_callback_settle_once(
    client: AsyncClient, rzp: _FakeRazorpay, stored: dict[str, bytes], builds: list[str]
) -> None:
    await _product()
    headers = await signed_in(client, "rs_buyer7@test.dev")
    checkout = await _checkout(client, headers)
    entity = _captured(checkout["razorpay_order_id"], "pay_rs_wh", checkout["amount_paise"])
    body = json.dumps(
        {"event": "payment.captured", "payload": {"payment": {"entity": entity}}, "created_at": 1}
    ).encode()
    sig = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    hook = await client.post(
        f"{P}/webhooks/razorpay",
        content=body,
        headers={
            "X-Razorpay-Signature": sig,
            "X-Razorpay-Event-Id": "evt_rs_1",
            "Content-Type": "application/json",
        },
    )
    assert hook.status_code == 200, hook.text
    assert hook.json()["result"] == "report_paid"

    again = await _pay(client, headers, checkout, "pay_rs_wh")  # browser returns late
    assert again.status_code == 200
    order = await _wait_for(checkout["order"]["id"], {S.READY})
    assert order.verified_via == "webhook"
    assert order.attempts == 1  # built once


async def test_payment_found_on_reconcile_when_the_browser_never_returned(
    client: AsyncClient, rzp: _FakeRazorpay, stored: dict[str, bytes], builds: list[str]
) -> None:
    await _product()
    headers = await signed_in(client, "rs_buyer8@test.dev")
    checkout = await _checkout(client, headers)
    rzp.order_payments[checkout["razorpay_order_id"]] = [
        _captured(checkout["razorpay_order_id"], "pay_rs_lost", checkout["amount_paise"])
    ]
    status = await client.get(f"{P}/reports/orders/{checkout['order']['id']}", headers=headers)
    assert status.status_code == 200
    assert status.json()["data"]["status"] in ("paid", "generating", "ready")
    order = await _wait_for(checkout["order"]["id"], {S.READY})
    assert order.verified_via == "reconcile"


# ---------------------------------------------------------- failure, refund


async def test_one_failed_build_is_retried(
    client: AsyncClient, rzp: _FakeRazorpay, stored: dict[str, bytes], builds: list[str]
) -> None:
    await _product()
    builds.append("fail")
    headers = await signed_in(client, "rs_buyer9@test.dev")
    checkout = await _checkout(client, headers)
    await _pay(client, headers, checkout, "pay_rs_retry")
    order = await _wait_for(checkout["order"]["id"], {S.READY, S.REFUND_PENDING, S.REFUNDED})
    assert order.status == S.READY
    assert order.attempts == 2
    assert rzp.refunds == []


async def test_two_failed_builds_refund_in_full_once(
    client: AsyncClient, rzp: _FakeRazorpay, stored: dict[str, bytes], builds: list[str]
) -> None:
    await _product()
    builds.extend(["fail", "fail"])
    headers = await signed_in(client, "rs_buyer10@test.dev")
    checkout = await _checkout(client, headers)
    await _pay(client, headers, checkout, "pay_rs_refund")
    await _wait_for(checkout["order"]["id"], {S.REFUND_PENDING, S.REFUNDED})
    order = await _wait_for_refund(checkout["order"]["id"])
    assert order.refund_id == "rfnd_1"
    # The sweep and the job hook both see the failure; still only one refund.
    for _ in range(3):
        await report_orders.sweep_once()
        await report_orders.advance(await ReportOrder.get(order.id))  # type: ignore[arg-type]
    assert len(rzp.refunds) == 1
    payment_id, data = rzp.refunds[0]
    assert payment_id == "pay_rs_refund"
    assert data["amount"] == checkout["amount_paise"]

    nothing = await client.get(f"{P}/reports/orders/{order.id}/download", headers=headers)
    assert nothing.status_code == 404


async def test_refund_processed_webhook_closes_the_order(
    client: AsyncClient, rzp: _FakeRazorpay, stored: dict[str, bytes], builds: list[str]
) -> None:
    await _product()
    builds.extend(["fail", "fail"])
    headers = await signed_in(client, "rs_buyer11@test.dev")
    checkout = await _checkout(client, headers)
    await _pay(client, headers, checkout, "pay_rs_rp")
    await _wait_for(checkout["order"]["id"], {S.REFUND_PENDING, S.REFUNDED})
    await _wait_for_refund(checkout["order"]["id"])

    refund = {"id": "rfnd_1", "payment_id": "pay_rs_rp", "amount": checkout["amount_paise"]}
    body = json.dumps(
        {"event": "refund.processed", "payload": {"refund": {"entity": refund}}, "created_at": 2}
    ).encode()
    sig = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    hook = await client.post(
        f"{P}/webhooks/razorpay",
        content=body,
        headers={
            "X-Razorpay-Signature": sig,
            "X-Razorpay-Event-Id": "evt_rs_refund",
            "Content-Type": "application/json",
        },
    )
    assert hook.status_code == 200, hook.text
    order = await ReportOrder.get(checkout["order"]["id"])
    assert order is not None and order.status == S.REFUNDED


# ----------------------------------------------------------------- privacy


async def test_nobody_else_can_see_or_download_an_order(
    client: AsyncClient, rzp: _FakeRazorpay, stored: dict[str, bytes], builds: list[str]
) -> None:
    await _product()
    owner = await signed_in(client, "rs_owner@test.dev")
    checkout = await _checkout(client, owner)
    await _pay(client, owner, checkout, "pay_rs_priv")
    order = await _wait_for(checkout["order"]["id"], {S.READY})

    stranger = await signed_in(client, "rs_stranger@test.dev")
    for url in (
        f"/reports/orders/{order.id}",
        f"/reports/orders/{order.id}/data",
        f"/reports/orders/{order.id}/download",
    ):
        resp = await client.get(f"{P}{url}", headers=stranger)
        assert resp.status_code == 404, url
    verify = await _pay(client, stranger, checkout, "pay_rs_priv")
    assert verify.status_code == 404
    admin_list = await client.get(f"{P}/admin/reports/orders", headers=stranger)
    assert admin_list.status_code in (401, 403)


# ----------------------------------------------------------- free reports


async def test_a_free_report_skips_payment_and_is_delivered(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str]
) -> None:
    await _product(price_paise=0)
    headers = await signed_in(client, "rs_free1@test.dev")
    checkout = await _checkout(client, headers)
    assert checkout["already_paid"] is True
    assert checkout["amount_paise"] == 0
    assert checkout["razorpay_order_id"] is None
    assert rzp.created == []  # Razorpay is never called for a free report

    order = await _wait_for(checkout["order"]["id"], {S.READY})
    assert order.verified_via == "free"
    assert order.razorpay_payment_id is None
    got = await client.get(f"{P}/reports/orders/{order.id}/download", headers=headers)
    assert got.status_code == 200
    assert got.content.startswith(b"%PDF")

    # The same details again return the same order instead of building another.
    again = await _checkout(client, headers)
    assert again["order"]["id"] == checkout["order"]["id"]
    assert await ReportOrder.find(ReportOrder.user_id == order.user_id).count() == 1


async def test_free_reports_have_a_daily_limit(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _product(price_paise=0)
    monkeypatch.setattr(report_orders, "FREE_DAILY_LIMIT", 2)
    headers = await signed_in(client, "rs_free2@test.dev")
    await _checkout(client, headers, person=_person(name="One"))
    await _checkout(client, headers, person=_person(name="Two"))
    resp = await client.post(
        f"{P}/reports/checkout",
        headers=headers,
        json={"product_slug": "kundli-report", "language": "en", "person": _person(name="Three")},
    )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "free_report_limit"


async def test_a_free_report_that_fails_twice_is_marked_failed_not_refunded(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str]
) -> None:
    await _product(price_paise=0)
    builds.extend(["fail", "fail"])
    headers = await signed_in(client, "rs_free3@test.dev")
    checkout = await _checkout(client, headers)
    order = await _wait_for(checkout["order"]["id"], {S.FAILED})
    assert order.attempts == 2
    assert rzp.refunds == []
    got = await client.get(f"{P}/reports/orders/{order.id}", headers=headers)
    assert got.json()["data"]["stage"] == "failed"
    with pytest.raises(BadRequestError):
        await report_orders.start_refund(order, reason="test", admin=True)


# -------------------------------------------------------------- numerology


async def test_numerology_needs_a_mobile_number_but_no_place(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str]
) -> None:
    await _product("numerology-report", price_paise=0)
    headers = await signed_in(client, "rs_num1@test.dev")
    person = {
        "name": "Asha Sharma",
        "gender": "female",
        "day": 12,
        "month": 1,
        "year": 1995,
        "time_known": False,
    }
    body = {"product_slug": "numerology-report", "language": "hi", "person": person}
    resp = await client.post(f"{P}/reports/checkout", headers=headers, json=body)
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "mobile_required"

    bad = {**body, "person": {**person, "mobile_number": "12345"}}
    assert (
        await client.post(f"{P}/reports/checkout", headers=headers, json=bad)
    ).status_code == 422

    ok = {**body, "person": {**person, "mobile_number": "+91 98765-43210"}}
    resp = await client.post(f"{P}/reports/checkout", headers=headers, json=ok)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    order = await _wait_for(data["order"]["id"], {S.READY})
    assert order.person.mobile == "9876543210"
    assert order.person.place == ""
    assert data["order"]["person"]["mobile"] == "9876543210"


async def test_other_reports_still_need_a_place(client: AsyncClient, rzp: _FakeRazorpay) -> None:
    await _product()
    headers = await signed_in(client, "rs_num2@test.dev")
    person = _person()
    for key in ("place", "latitude", "longitude", "timezone_name"):
        person.pop(key)
    resp = await client.post(
        f"{P}/reports/checkout",
        headers=headers,
        json={"product_slug": "kundli-report", "language": "en", "person": person},
    )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "birth_place_required"


# ------------------------------------------------------------ coin reports


async def _user_with_coins(client: AsyncClient, email: str, coins: int) -> tuple[dict, User]:
    headers = await signed_in(client, email)
    user = await User.find_one(User.email == email)
    assert user is not None
    if coins:
        await wallet_service.credit(
            user_id=user.id,  # type: ignore[arg-type]
            amount_coins=coins,
            reason=TransactionReason.BONUS,
            idempotency_key=f"test:{email}",
        )
    return headers, user


async def _balance(user: User) -> int:
    return (await wallet_service.get_or_create_wallet(user.id)).balance_coins  # type: ignore[arg-type]


async def test_a_coin_report_takes_the_coins_once_when_ready(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str]
) -> None:
    await _product(price_paise=0, price_coins=50)
    headers, user = await _user_with_coins(client, "rs_coin1@test.dev", 120)

    checkout = await _checkout(client, headers)
    assert checkout["already_paid"] is True
    assert checkout["amount_coins"] == 50
    assert rzp.created == []  # no Razorpay for a coin report

    order = await _wait_for(checkout["order"]["id"], {S.READY})
    assert order.verified_via == "coins"
    assert order.coins_charged_at is not None
    assert await _balance(user) == 70

    # The same details again: the same order, no second charge.
    again = await _checkout(client, headers)
    assert again["order"]["id"] == checkout["order"]["id"]
    assert await _balance(user) == 70

    got = await client.get(f"{P}/reports/orders/{order.id}/download", headers=headers)
    assert got.status_code == 200 and got.content.startswith(b"%PDF")
    assert await _balance(user) == 70  # downloading again costs nothing

    # Too few coins left for another (70 - 50 = 20 < 50 for a second new report).
    second = await _checkout(client, headers, person=_person(name="Second"))
    resp = await client.post(
        f"{P}/reports/checkout",
        headers=headers,
        json={"product_slug": "kundli-report", "language": "en", "person": _person(name="Third")},
    )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "insufficient_coins"

    # An admin refund gives the coins back.
    refunded = await report_orders.start_refund(order, reason="test", admin=True)
    assert refunded.status == S.REFUNDED
    await _wait_for(second["order"]["id"], {S.READY})
    assert await _balance(user) == 70  # 70 - 50 (second) + 50 (refund)


async def test_a_coin_report_needs_enough_coins_and_costs_nothing_if_it_fails(
    client: AsyncClient, rzp: _FakeRazorpay, builds: list[str]
) -> None:
    await _product(price_paise=0, price_coins=50)
    headers, user = await _user_with_coins(client, "rs_coin2@test.dev", 40)
    resp = await client.post(
        f"{P}/reports/checkout",
        headers=headers,
        json={"product_slug": "kundli-report", "language": "en", "person": _person()},
    )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "insufficient_coins"
    assert await ReportOrder.find(ReportOrder.user_id == user.id).count() == 0

    await wallet_service.credit(
        user_id=user.id,  # type: ignore[arg-type]
        amount_coins=10,
        reason=TransactionReason.BONUS,
        idempotency_key="test:rs_coin2:topup",
    )
    builds.extend(["fail", "fail"])
    checkout = await _checkout(client, headers)
    order = await _wait_for(checkout["order"]["id"], {S.FAILED})
    assert order.coins_charged_at is None
    assert await _balance(user) == 50
    assert rzp.refunds == []


async def test_a_coin_report_fails_if_the_wallet_ran_dry_before_it_was_ready(
    client: AsyncClient, builds: list[str]
) -> None:
    product = await _product(price_paise=0, price_coins=50)
    _, user = await _user_with_coins(client, "rs_coin3@test.dev", 0)
    order = ReportOrder(
        order_number="TESTDRY1",
        user_id=user.id,
        product_id=product.id,
        product_slug=product.slug,
        template=product.template,
        title="t",
        person=report_orders._person(report_orders.ReportPersonIn(**_person())),
        language="en",
        email="rs_coin3@test.dev",
        amount_paise=0,
        amount_coins=50,
        status=S.GENERATING,
        job_id="json:test",
    )
    await order.insert()
    done = await report_orders.deliver_json(order, {"schema_version": 1})
    assert done.status == S.FAILED
    assert done.error_code == "insufficient_coins"
    assert done.report_data is None
    assert await _balance(user) == 0


async def test_user_can_soft_delete_saved_report_and_blocks_other_users(
    client: AsyncClient, builds: list[str]
) -> None:
    await _product(price_paise=0, price_coins=0)
    owner_headers, owner = await _user_with_coins(client, "rs_del_owner@test.dev", 0)
    other_headers, _ = await _user_with_coins(client, "rs_del_other@test.dev", 0)
    checkout = await _checkout(client, owner_headers)
    oid = checkout["order"]["id"]
    await _wait_for(oid, {S.READY})

    # Another user cannot delete someone else's saved report
    forbidden = await client.delete(f"{P}/reports/orders/{oid}", headers=other_headers)
    assert forbidden.status_code == 404

    # Listed before deletion
    listed_before = await client.get(f"{P}/reports/orders", headers=owner_headers)
    assert listed_before.status_code == 200
    assert any(item["id"] == oid for item in listed_before.json()["data"]["items"])

    # Owner deletes saved report
    deleted = await client.delete(f"{P}/reports/orders/{oid}", headers=owner_headers)
    assert deleted.status_code == 200
    assert deleted.json()["data"]["deleted"] is True

    # Hidden from Saved Reports list and direct order/download endpoints, but retained in DB
    listed_after = await client.get(f"{P}/reports/orders", headers=owner_headers)
    assert listed_after.status_code == 200
    assert all(item["id"] != oid for item in listed_after.json()["data"]["items"])

    detail_after = await client.get(f"{P}/reports/orders/{oid}", headers=owner_headers)
    assert detail_after.status_code == 404

    doc = await ReportOrder.get(oid)
    assert doc is not None
    assert doc.user_id == owner.id
    assert doc.user_deleted_at is not None
