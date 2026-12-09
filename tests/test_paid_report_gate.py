"""Paid reports (the Kundli PDF) are never free and never open to guests.

Covers the hole where an admin price of 0 for `kundli_pdf` let anyone,
signed in or not, download the full PDF for nothing.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from beanie import PydanticObjectId
from fastapi.testclient import TestClient

from app.api.v1.astrology import charge_feature, get_features_pricing
from app.core.exceptions import BadRequestError, ServiceUnavailableError, UnauthorizedError
from app.main import create_app
from app.models.settings import PlatformSettings
from app.services import feature_pricing
from app.services import settings as settings_service
from app.services.realtime import build_feature_pricing_payload

PDF_PAYLOAD = {
    "name": "Arjun Roy",
    "day": 15,
    "month": 8,
    "year": 1995,
    "hour": 14,
    "minute": 30,
    "second": 0,
    "period": "24H",
    "place": "Kolkata, West Bengal, India",
    "latitude": 22.5726,
    "longitude": 88.3639,
    "timezone": 5.5,
    "language": "en",
}


def _platform(**overrides) -> PlatformSettings:
    platform = settings_service._default_platform_settings()
    for key, value in overrides.items():
        setattr(platform, key, value)
    return platform


def _patched_settings(platform: PlatformSettings):
    return patch.object(settings_service, "get_settings", AsyncMock(return_value=platform))


# ------------------------------------------------------------------ effective price


@pytest.mark.parametrize("stored", [0, -5, None, "abc"])
def test_paid_report_never_priced_at_zero(stored):
    platform = _platform()
    object.__setattr__(platform, "kundli_pdf_coins", stored)
    assert feature_pricing.feature_coins(platform, "kundli_pdf") == 50


def test_paid_report_keeps_admin_price_above_zero():
    assert feature_pricing.feature_coins(_platform(kundli_pdf_coins=75), "kundli_pdf") == 75


def test_ordinary_feature_can_still_be_free():
    assert feature_pricing.feature_coins(_platform(kundli_coins=0), "kundli") == 0


def test_every_catalog_feature_has_a_settings_price():
    for feature_id, _, _ in feature_pricing.FEATURE_CATALOG:
        assert f"{feature_id}_coins" in PlatformSettings.model_fields, feature_id
        assert f"{feature_id}_enabled" in PlatformSettings.model_fields, feature_id


# ------------------------------------------------------------------ charging


@pytest.mark.asyncio
@pytest.mark.parametrize("stored", [0, 50])
async def test_guest_cannot_get_paid_report(stored):
    with (
        _patched_settings(_platform(kundli_pdf_coins=stored)),
        pytest.raises(UnauthorizedError) as err,
    ):
        await charge_feature("kundli_pdf", "Kundli PDF", None)
    assert err.value.error_code == "authentication_required"


@pytest.mark.asyncio
async def test_zero_priced_paid_report_charges_default_price():
    user = SimpleNamespace(id=PydanticObjectId())
    wallet = SimpleNamespace(balance_coins=500)
    txn = SimpleNamespace(balance_after_coins=450)
    with (
        _patched_settings(_platform(kundli_pdf_coins=0)),
        patch("app.services.wallet.get_or_create_wallet", AsyncMock(return_value=wallet)),
        patch("app.services.wallet.debit", AsyncMock(return_value=(txn, None))) as debit,
    ):
        charged, balance = await charge_feature("kundli_pdf", "Kundli PDF", user)
    assert (charged, balance) == (50, 450)
    assert debit.call_args.kwargs["amount_coins"] == 50


@pytest.mark.asyncio
async def test_paid_report_with_too_few_coins_is_refused():
    user = SimpleNamespace(id=PydanticObjectId())
    with (
        _patched_settings(_platform(kundli_pdf_coins=0)),
        patch(
            "app.services.wallet.get_or_create_wallet",
            AsyncMock(return_value=SimpleNamespace(balance_coins=10)),
        ),
        patch("app.services.wallet.debit", AsyncMock()) as debit,
        pytest.raises(BadRequestError) as err,
    ):
        await charge_feature("kundli_pdf", "Kundli PDF", user)
    assert err.value.error_code == "insufficient_coins"
    debit.assert_not_awaited()


@pytest.mark.asyncio
async def test_disabled_paid_report_is_unavailable():
    with (
        _patched_settings(_platform(kundli_pdf_enabled=False)),
        pytest.raises(ServiceUnavailableError),
    ):
        await charge_feature("kundli_pdf", "Kundli PDF", None)


@pytest.mark.asyncio
async def test_free_ordinary_feature_still_open_to_guests():
    with _patched_settings(_platform(kundli_coins=0)):
        assert await charge_feature("kundli", "Kundli", None) == (0, None)


# ------------------------------------------------------------------ admin price change


@pytest.mark.asyncio
@pytest.mark.parametrize("price", [0, -1])
async def test_admin_cannot_set_paid_report_price_to_zero(price):
    platform = _platform()
    with _patched_settings(platform), pytest.raises(BadRequestError) as err:
        await settings_service.set_feature_pricing(
            changes={"kundli_pdf_coins": price}, admin_id=None
        )
    assert err.value.error_code == "paid_report_price_required"
    assert platform.kundli_pdf_coins == 50


@pytest.mark.asyncio
async def test_rejected_price_change_applies_nothing():
    platform = _platform()
    with _patched_settings(platform), pytest.raises(BadRequestError):
        await settings_service.set_feature_pricing(
            changes={"kundli_coins": 5, "kundli_pdf_coins": 0}, admin_id=None
        )
    assert platform.kundli_coins == 20


@pytest.mark.asyncio
async def test_admin_can_still_reprice_paid_report():
    platform = _platform()
    with (
        _patched_settings(platform),
        patch("app.services.realtime.publish_feature_pricing", AsyncMock()),
        patch.object(settings_service, "_publish", AsyncMock()),
    ):
        doc = await settings_service.set_feature_pricing(
            changes={"kundli_pdf_coins": 99}, admin_id=None
        )
    assert doc.kundli_pdf_coins == 99


# ------------------------------------------------------------------ what the site is told


@pytest.mark.asyncio
async def test_rest_and_live_pricing_agree_and_include_pdf():
    platform = _platform(kundli_pdf_coins=0)
    with _patched_settings(platform):
        rest = await get_features_pricing(SimpleNamespace(headers={}))
    live = build_feature_pricing_payload(platform)

    assert {k: v.model_dump() for k, v in rest.data.items()} == live
    assert live["kundli_pdf"]["coins"] == 50
    assert live["kundli_pdf"]["is_free"] is False


# ------------------------------------------------------------------ the endpoint


def test_guest_pdf_download_is_refused_with_sign_in_error():
    with _patched_settings(_platform(kundli_pdf_coins=0)):
        response = TestClient(create_app()).post("/api/v1/astrology/kundli/pdf", json=PDF_PAYLOAD)
    assert response.status_code == 401
    assert response.json()["error_code"] == "authentication_required"


def test_daily_horoscope_always_shown_free():
    live = build_feature_pricing_payload(_platform(daily_horoscope_coins=30))
    assert live["daily_horoscope"]["coins"] == 0
    assert live["daily_horoscope"]["is_free"] is True
