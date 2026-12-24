"""Tests for Freemium Preview-Lock, Server-Side Redaction, 5/hr Guest Rate Limit,
Idempotent Unlocks, and Separate PDF Coin Billing across Kundli, Matching, Numerology & Lal Kitab.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from beanie import PydanticObjectId
from starlette.requests import Request

from app.api.v1.astrology import (
    download_kundli_matching_pdf,
    get_kundli,
    get_kundli_matching,
    get_lal_kitab,
    unlock_kundli,
    unlock_kundli_matching,
    unlock_lal_kitab,
)
from app.api.v1.numerology import (
    calculate_numerology_endpoint,
    download_numerology_pdf_endpoint,
    unlock_numerology_endpoint,
)
from app.core.exceptions import BadRequestError, TooManyRequestsError, UnauthorizedError
from app.schemas.astrology import (
    KundliCalculateRequest,
    KundliMatchingPersonInput,
    KundliMatchingRequest,
    LalKitabRequest,
)
from app.schemas.numerology import NumerologyCalculateRequest
from app.services import preview_gate, settings as settings_service


class _WalletMem:
    def __init__(self, initial: int = 200) -> None:
        self.balances: dict[str, int] = {}
        self.default = initial
        self.txns: dict[str, tuple[str, int]] = {}
        self.debits: list[tuple[str, int]] = []

    def bal(self, uid) -> int:
        return self.balances.setdefault(str(uid), self.default)

    async def get_or_create_wallet(self, user_id):
        b = self.bal(user_id)
        return SimpleNamespace(balance_coins=b, blocked_coins=0, available_coins=b)

    async def _existing_transaction(self, idempotency_key: str):
        return self.txns.get(idempotency_key)

    async def debit(self, *, user_id, amount_coins: int, idempotency_key: str, **_):
        uid = str(user_id)
        if idempotency_key in self.txns:
            return SimpleNamespace(balance_after_coins=self.bal(uid)), False
        cur = self.bal(uid)
        if cur < amount_coins:
            raise BadRequestError("Insufficient balance", error_code="insufficient_coins")
        self.balances[uid] = cur - amount_coins
        self.txns[idempotency_key] = (uid, amount_coins)
        self.debits.append((idempotency_key, amount_coins))
        return SimpleNamespace(balance_after_coins=self.balances[uid]), True


def _req(ip: str = "198.51.100.42") -> Request:
    scope = {"type": "http", "headers": [(b"x-real-ip", ip.encode())], "client": (ip, 12345)}
    return Request(scope)


def _kundli_req(**kw) -> KundliCalculateRequest:
    base = dict(
        name="Samiran",
        day=10,
        month=3,
        year=1999,
        hour=10,
        minute=30,
        second=0,
        period="AM",
        place="Kolkata",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        language="en",
    )
    base.update(kw)
    return KundliCalculateRequest(**base)


def _matching_req(**kw) -> KundliMatchingRequest:
    p1 = KundliMatchingPersonInput(
        name="Aarav", day=10, month=3, year=1996, hour=9, minute=15, period="AM", place="Kolkata"
    )
    p2 = KundliMatchingPersonInput(
        name="Ananya", day=20, month=7, year=1998, hour=4, minute=45, period="PM", place="Delhi", latitude=28.6139, longitude=77.2090
    )
    base = dict(groom=p1, bride=p2, language="en")
    base.update(kw)
    return KundliMatchingRequest(**base)


def _num_req(**kw) -> NumerologyCalculateRequest:
    base = dict(
        full_name="Samiran Samanta",
        birth_date="1999-03-10",
        gender="male",
        mobile_number="9830012345",
        language="en",
    )
    base.update(kw)
    return NumerologyCalculateRequest(**base)


def _lk_req(**kw) -> LalKitabRequest:
    base = dict(
        name="Samiran",
        day=10,
        month=3,
        year=1999,
        hour=10,
        minute=30,
        second=0,
        period="AM",
        place="Kolkata",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        language="en",
    )
    base.update(kw)
    return LalKitabRequest(**base)


@pytest.mark.asyncio
async def test_kundli_guest_preview_redaction_and_idempotent_unlock():
    preview_gate.reset_guest_rate_memory()
    platform = settings_service._default_platform_settings()
    platform.kundli_coins = 25
    platform.kundli_pdf_coins = 50
    platform.preview_lock_enabled = True
    platform.guest_preview_limit_per_hour = 5
    wallet = _WalletMem(200)
    tok = preview_gate._FORCE_GATE_IN_TESTS.set(True)
    try:
        with (
            patch.object(settings_service, "get_settings", AsyncMock(return_value=platform)),
            patch("app.services.preview_gate.get_redis", return_value=None),
            patch("app.services.wallet.get_or_create_wallet", wallet.get_or_create_wallet),
            patch("app.services.wallet._existing_transaction", wallet._existing_transaction),
            patch("app.services.wallet.debit", wallet.debit),
        ):
            # 1. Guest receives D1, D9, Planets, Vimshottari Dasha, Doshas & top Gochar clear;
            #    5-Yr BNN & remaining paid modules are redacted
            prev = await get_kundli(_kundli_req(), None, req=_req())
            d = prev.data
            assert d.is_preview is True
            assert d.is_locked is True
            assert d.unlock_coins == 25
            assert d.pdf_coins == 50
            assert len(d.d1_planets) >= 9
            assert len(d.d9_planets) >= 9
            assert len(d.planets_table) >= 9
            assert len(d.dashas_grid) >= 1
            assert d.current_dasha is not None
            assert len(d.doshas_analysis) >= 1
            assert "dashas" not in d.locked_sections
            assert "doshas" not in d.locked_sections
            assert d.houses_table == []
            assert d.yogas_status == []
            assert d.ashtakavarga is None
            assert d.shadbala is None
            assert d.remedies is None
            assert d.guest_previews_remaining == 4

            from app.api.v1.astrology import calculate_gochar_endpoint
            from app.schemas.astrology import GocharCalculateRequest

            gochar_prev = await calculate_gochar_endpoint(
                GocharCalculateRequest(
                    day=14, month=5, year=1998, hour=9, minute=30,
                    latitude=22.5726, longitude=88.3639, timezone=5.5,
                    place="Kolkata, India", kundli_preview=True,
                ),
                None,
            )
            assert gochar_prev.data.is_locked is True
            assert len(gochar_prev.data.planets) >= 9
            assert gochar_prev.data.bnn_event_windows == []
            assert gochar_prev.data.bnn_yearly_timeline == []

            # 2. Language switch for same chart does not consume another guest slot
            prev_bn = await get_kundli(_kundli_req(language="bn"), None, req=_req())
            assert prev_bn.data.guest_previews_remaining == 4

            # 3. Guest cannot unlock without signing in
            with pytest.raises(UnauthorizedError):
                await unlock_kundli(_kundli_req(), None)

            # 4. Signed-in user with insufficient balance gets 400 insufficient_coins
            poor = SimpleNamespace(id=PydanticObjectId())
            wallet.balances[str(poor.id)] = 10
            with pytest.raises(BadRequestError):
                await unlock_kundli(_kundli_req(), poor)

            # 5. Signed-in user with balance unlocks once cleanly; repeat is 0 coins
            rich = SimpleNamespace(id=PydanticObjectId())
            unlocked = await unlock_kundli(_kundli_req(), rich)
            assert unlocked.data.is_locked is False
            assert unlocked.data.is_preview is False
            assert unlocked.data.coins_spent == 25
            assert unlocked.data.wallet_balance == 175
            assert len(unlocked.data.d9_planets) >= 9
            assert len(unlocked.data.dashas_grid) >= 1

            repeat = await get_kundli(_kundli_req(preview_mode=True), rich, req=_req())
            assert repeat.data.is_locked is False
            assert repeat.data.coins_spent == 0
    finally:
        preview_gate._FORCE_GATE_IN_TESTS.reset(tok)


@pytest.mark.asyncio
async def test_guest_5_per_hour_rate_limit():
    preview_gate.reset_guest_rate_memory()
    platform = settings_service._default_platform_settings()
    platform.kundli_coins = 20
    platform.guest_preview_limit_per_hour = 5
    tok = preview_gate._FORCE_GATE_IN_TESTS.set(True)
    try:
        with (
            patch.object(settings_service, "get_settings", AsyncMock(return_value=platform)),
            patch("app.services.preview_gate.get_redis", return_value=None),
        ):
            for idx in range(5):
                res = await get_kundli(_kundli_req(day=10 + idx), None, req=_req("198.51.100.77"))
                assert res.data.guest_previews_remaining == 5 - (idx + 1)

            with pytest.raises(TooManyRequestsError) as exc:
                await get_kundli(_kundli_req(day=22), None, req=_req("198.51.100.77"))
            assert exc.value.error_code == "guest_preview_limit_reached"
    finally:
        preview_gate._FORCE_GATE_IN_TESTS.reset(tok)


@pytest.mark.asyncio
async def test_matching_numerology_lalkitab_previews_unlocks_and_separate_pdfs():
    preview_gate.reset_guest_rate_memory()
    platform = settings_service._default_platform_settings()
    platform.kundli_matching_coins = 20
    platform.kundli_matching_pdf_coins = 35
    platform.numerology_coins = 15
    platform.numerology_pdf_coins = 40
    platform.lal_kitab_coins = 25
    platform.lal_kitab_pdf_coins = 50
    wallet = _WalletMem(500)
    user = SimpleNamespace(id=PydanticObjectId())
    tok = preview_gate._FORCE_GATE_IN_TESTS.set(True)
    try:
        with (
            patch.object(settings_service, "get_settings", AsyncMock(return_value=platform)),
            patch("app.services.preview_gate.get_redis", return_value=None),
            patch("app.services.wallet.get_or_create_wallet", wallet.get_or_create_wallet),
            patch("app.services.wallet._existing_transaction", wallet._existing_transaction),
            patch("app.services.wallet.debit", wallet.debit),
        ):
            # Matching preview vs unlock vs separate PDF
            m_prev = await get_kundli_matching(_matching_req(), None, req=_req("198.51.100.90"))
            assert m_prev.data.is_locked is True and m_prev.data.unlock_coins == 20 and m_prev.data.pdf_coins == 35
            assert m_prev.data.kootas == [] and m_prev.data.dashakoot is None
            m_un = await unlock_kundli_matching(_matching_req(), user)
            assert m_un.data.is_locked is False and len(m_un.data.kootas) == 8 and m_un.data.coins_spent == 20
            m_pdf = await download_kundli_matching_pdf(_matching_req(), user)
            assert m_pdf.body.startswith(b"%PDF")
            assert wallet.bal(user.id) == 445  # 500 - 20 - 35

            # Numerology preview vs unlock vs separate PDF
            n_prev = await calculate_numerology_endpoint(_num_req(), None, req=_req("198.51.100.90"))
            assert n_prev.data.is_locked is True and n_prev.data.unlock_coins == 15 and n_prev.data.pdf_coins == 40
            assert n_prev.data.dasha_timeline == [] and n_prev.data.mobile_analysis is None
            n_un = await unlock_numerology_endpoint(_num_req(), user)
            assert n_un.data.is_locked is False and len(n_un.data.dasha_timeline) >= 1 and n_un.data.coins_spent == 15
            n_pdf = await download_numerology_pdf_endpoint(_num_req(), user)
            assert n_pdf.body.startswith(b"%PDF")
            assert wallet.bal(user.id) == 390  # 445 - 15 - 40

            # Lal Kitab preview vs unlock
            l_prev = await get_lal_kitab(_lk_req(), None, req=_req("198.51.100.90"))
            assert l_prev.data["is_locked"] is True and l_prev.data["unlock_coins"] == 25 and l_prev.data["pdf_coins"] == 50
            assert l_prev.data["varshphal"] is None and l_prev.data["natal"]["debts"] == []
            l_un = await unlock_lal_kitab(_lk_req(), user)
            assert l_un.data["is_locked"] is False and l_un.data["varshphal"] is not None and l_un.data["coins_spent"] == 25
            assert wallet.bal(user.id) == 365
    finally:
        preview_gate._FORCE_GATE_IN_TESTS.reset(tok)
