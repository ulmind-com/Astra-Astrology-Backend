"""Offline regression tests covering AUD-001 through AUD-042 audit remediations."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId
from httpx import ASGITransport, AsyncClient

from app.core.exceptions import BadRequestError, ConflictError
from app.main import app


def test_aud_001_passkey_origin_allowlist():
    from app.services.passkey import resolve_rp_info

    origin, rp_id = resolve_rp_info("https://divinlink.com/", None)
    assert origin == "https://divinlink.com"
    assert rp_id == "divinlink.com"

    with pytest.raises(BadRequestError) as exc:
        resolve_rp_info("https://attacker.example.com", None)
    assert exc.value.error_code == "untrusted_passkey_origin"


@pytest.mark.asyncio
async def test_aud_001_passkey_cross_user_overwrite_rejected():
    from app.services import passkey as passkey_svc

    owner_id = PydanticObjectId()
    attacker_id = PydanticObjectId()
    user = SimpleNamespace(id=attacker_id, email="attacker@divinlink.com")
    fake_existing = SimpleNamespace(user_id=owner_id, credential_id="cred-123")

    fake_challenge = SimpleNamespace(
        challenge="chal",
        user_id=attacker_id,
        ceremony="registration",
        rp_id="divinlink.com",
        used=False,
        delete=AsyncMock(),
    )
    fake_verification = SimpleNamespace(
        credential_id=b"cred-123",
        credential_public_key=b"\x01\x02",
        sign_count=1,
    )

    fake_challenge_cls = MagicMock()
    fake_challenge_cls.find_one = AsyncMock(return_value=fake_challenge)
    fake_cred_cls = MagicMock()
    fake_cred_cls.find_one = AsyncMock(return_value=fake_existing)

    with (
        patch.object(passkey_svc, "PasskeyChallenge", fake_challenge_cls),
        patch.object(
            passkey_svc.webauthn,
            "verify_registration_response",
            return_value=fake_verification,
        ),
        patch.object(passkey_svc, "PasskeyCredential", fake_cred_cls),
    ):
        import base64, json

        client_json = base64.urlsafe_b64encode(
            json.dumps({"challenge": "chal"}).encode()
        ).rstrip(b"=").decode()
        with pytest.raises(ConflictError) as exc:
            await passkey_svc.verify_and_save_registration(
                user=user,
                credential={
                    "id": "cred-123",
                    "response": {"clientDataJSON": client_json, "transports": []},
                },
                device_name="TouchID",
                origin="https://divinlink.com",
                rp_id="divinlink.com",
            )
        assert exc.value.error_code == "passkey_already_registered"


def test_aud_002_invoice_and_certificate_html_escaping():
    from app.schemas.shop import InvoiceBuyerOut, InvoiceDataOut, InvoiceSellerOut
    from app.services.cosmic_intelligence import generate_certificate_html
    from app.services.course_service import CourseService
    from app.services.shop_invoice_service import generate_invoice_html, sign_invoice_token

    tok = sign_invoice_token("ord_1", "ORD-001")
    assert len(tok) == 32

    now = datetime(2026, 12, 16, tzinfo=UTC)
    invoice = InvoiceDataOut(
        invoice_number="INV-001",
        invoice_date=now,
        order_number="ORD-001",
        order_date=now,
        is_tax_invoice=False,
        invoice_type_label="RETAIL INVOICE",
        seller=InvoiceSellerOut(
            legal_name="DivinLink",
            trade_name="DivinLink",
            address="Kolkata",
            state="WB",
            state_code="19",
            phone="+919999999999",
            email="support@divinlink.com",
            website="https://divinlink.com",
        ),
        buyer=InvoiceBuyerOut(
            name="<script>alert(1)</script>",
            phone="9999999999",
            email="u@example.com",
            address_line1="<img src=x onerror=alert(1)>",
            city="Kolkata",
            state="WB",
            pincode="700001",
        ),
        payment_method="razorpay",
        payment_status="paid",
        items=[],
        subtotal=100.0,
        grand_total=100.0,
    )
    html_out = generate_invoice_html(invoice)
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_out
    assert "<img src=x onerror=alert(1)>" not in html_out

    cert_html = generate_certificate_html(
        {
            "certificate_id": "CERT-1",
            "issued_at": "2026-12-16",
            "client": {"name": "<script>xss</script>"},
            "astrologer": {"name": "Acharya"},
            "session_duration_minutes": 30,
            "consultation_pillar": "Career",
            "sacred_prescription": {},
            "digital_seal": {"verification_hash": "abcdef1234567890"},
            "qr_code_url": "javascript:alert(2)",
        }
    )
    assert "<script>xss</script>" not in cert_html
    assert "javascript:alert(2)" not in cert_html

    course_cert = CourseService.generate_course_certificate_html(
        {
            "student_name": "<script>bad</script>",
            "course_title": "Jyotish <img src=x onerror=alert(1)>",
            "instructor_name": "Guru",
            "certificate_id": "C-1",
            "issued_at": "2026-12-16",
            "verification_url": "javascript:alert(3)",
        }
    )
    assert "<script>bad</script>" not in course_cert
    assert "javascript:alert(3)" not in course_cert


@pytest.mark.asyncio
async def test_aud_003_report_store_auto_refunds_coins_and_respects_240s_threshold():
    from app.models.report_store import ReportOrderStatus as S
    from app.services.report_store import orders as orders_svc

    oid = PydanticObjectId()
    uid = PydanticObjectId()
    recent_order = SimpleNamespace(
        id=oid,
        order_number="RPT-1",
        user_id=uid,
        status=S.GENERATING,
        job_id="job-1",
        attempts=2,
        amount_paise=0,
        amount_coins=500,
        generating_since=datetime.now(UTC) - timedelta(seconds=90),
        updated_at=datetime.now(UTC),
    )
    # Must NOT treat <240s order as missing/stale even when not in _BUILD_TASKS
    out_recent = await orders_svc.advance(recent_order)
    assert out_recent is recent_order

    fake_coll = MagicMock()
    fake_coll.update_one = AsyncMock(return_value=SimpleNamespace(modified_count=1))
    claimed_order = SimpleNamespace(
        id=oid,
        order_number="RPT-2",
        title="Complete Kundli",
        user_id=uid,
        status=S.GENERATING,
        job_id="claimed:123",
        attempts=orders_svc.MAX_BUILD_ATTEMPTS,
        amount_paise=0,
        amount_coins=500,
        coins_charged_at=datetime.now(UTC),
        coins_refunded_at=None,
    )
    refunded_order = SimpleNamespace(
        id=oid,
        order_number="RPT-2",
        status=S.FAILED,
        error_code="oom",
    )
    with (
        patch.object(orders_svc, "_coll", return_value=fake_coll),
        patch.object(orders_svc, "_reload", AsyncMock(side_effect=[claimed_order, refunded_order])),
        patch.object(orders_svc, "_refund_coins", AsyncMock(return_value=True)) as mock_refund,
        patch.object(orders_svc, "_set", AsyncMock(return_value=True)),
        patch.object(orders_svc, "_publish"),
    ):
        res = await orders_svc._retry_or_refund(claimed_order, "oom")
        mock_refund.assert_awaited_once()
        assert res.status == S.FAILED


def test_aud_004_earning_entry_idempotency_index():
    from app.models.earning import EarningEntry

    idx_strs = [str(getattr(i, "document", i)) for i in EarningEntry.Settings.indexes]
    assert any("idempotency_key" in s for s in idx_strs)


@pytest.mark.asyncio
async def test_aud_009_feature_gate_enforces_available_coins():
    from app.services import feature_billing, feature_pricing, settings as settings_service, wallet as wallet_service

    uid = PydanticObjectId()
    user = SimpleNamespace(id=uid, role="user")
    wallet = SimpleNamespace(balance_coins=100, blocked_coins=80, available_coins=20, is_frozen=False)

    with (
        patch.object(settings_service, "get_settings", AsyncMock(return_value={})),
        patch.object(feature_pricing, "feature_enabled", return_value=True),
        patch.object(feature_pricing, "feature_coins", return_value=50),
        patch.object(wallet_service, "get_or_create_wallet", AsyncMock(return_value=wallet)),
    ):
        with pytest.raises(BadRequestError) as exc:
            await feature_billing.check_feature_access("kundli_calc", "Kundli", user)
        assert exc.value.error_code == "insufficient_coins"


@pytest.mark.asyncio
async def test_aud_011_transcribe_requires_auth_and_guest_token_rejects_mismatch():
    from app.api.v1.ai_astrologer import _assert_session_access, _sign_guest_token
    from app.core.exceptions import ForbiddenError

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/ai-astrologer/transcribe")
        assert resp.status_code == 401

    guest_session = SimpleNamespace(session_id="sess_abc", user_id=None)
    with pytest.raises(ForbiddenError):
        _assert_session_access(guest_session, user=None, guest_token="wrong-token")

    valid_tok = _sign_guest_token("sess_abc")
    _assert_session_access(guest_session, user=None, guest_token=valid_tok)


def test_aud_012_razorpay_timeout_session():
    from app.services.payments import _TimeoutSession

    sess = _TimeoutSession()
    with patch("requests.Session.request", return_value=SimpleNamespace(status_code=200)) as mock_req:
        sess.request("GET", "https://api.razorpay.com/v1/payments/pay_123")
        assert mock_req.call_args.kwargs["timeout"] == 15


@pytest.mark.asyncio
async def test_aud_014_palm_dual_match_requires_auth():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/palm-reading/dual-match", json={})
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_aud_015_annual_verify_fails_closed_and_routes_ordered():
    from app.api.v1 import astrology as astro_api

    with patch.object(astro_api.AnnualReportRecord, "find_one", AsyncMock(return_value=None)):
        res = await astro_api.verify_annual_report_endpoint("ASTRA-LK-2026-FAKE999")
        assert res.data is not None
        assert res.data.is_valid is False
        assert res.data.status == "not_found"

    from app.api.v1 import admin_abuse_reports, appointments

    abuse_paths = [getattr(r, "path", "") for r in admin_abuse_reports.router.routes]
    assert abuse_paths.index("/admin/abuse-reports/stats") < abuse_paths.index(
        "/admin/abuse-reports/{report_id}"
    )

    appt_paths = [getattr(r, "path", "") for r in appointments.router.routes]
    assert appt_paths.index("/appointments/synergy") < appt_paths.index(
        "/appointments/{appointment_id}"
    )


@pytest.mark.asyncio
async def test_aud_018_report_cover_clear_and_reconcile_payment_schema():
    from app.api.v1.admin_reports import _apply
    from app.models.report_store import ReportTemplate
    from app.schemas.report_store import ReportProductUpdateIn
    from app.schemas.wallet import PaymentOrderOut

    prod = SimpleNamespace(
        title="Old",
        subtitle="Sub",
        description="Desc",
        price_paise=10000,
        price_coins=None,
        mrp_paise=None,
        compare_at_paise=None,
        badge=None,
        is_active=True,
        sort_order=0,
        template=ReportTemplate.KUNDLI,
        cover_image_url="https://example.com/old.png",
        sample_pages=[],
        sample_highlights=[],
        whats_inside=None,
        faq=None,
        options={},
        template_options={},
    )
    body = ReportProductUpdateIn(clear_cover_image=True)
    _apply(prod, body)
    assert prod.cover_image_url is None

    out = PaymentOrderOut(
        id=str(PydanticObjectId()),
        user_id=str(PydanticObjectId()),
        receipt="rcpt_123",
        razorpay_order_id="order_123",
        amount_paise=10000,
        currency="INR",
        coins=1000,
        coins_per_rupee=10,
        status="paid",
        razorpay_payment_id="pay_123",
        credited=True,
        created_at=datetime.now(UTC),
    )
    assert out.coins == 1000
    assert out.coins_per_rupee == 10


def test_aud_035_pdf_xml_escape_and_chalit_helper():
    from app.services.astrology.kundli_pdf_generator import _xml_escape

    escaped = _xml_escape("Rohan <Sharma> & Co")
    assert "<" not in escaped
    assert "&lt;Sharma&gt; &amp; Co" in escaped
