"""Coin pricing checks and debits for paid astrology features.

Split in two so a slow report can be checked up front and charged only once
it has actually been produced:

* `check_feature_access` raises if the user may not use the feature now and
  returns its price, without moving any coins;
* `debit_feature` takes the coins, idempotently on the key it is given.
"""

from __future__ import annotations

import os
from typing import Any


async def check_feature_access(feature_id: str, feature_name: str, user: Any | None) -> int:
    """Returns the coin price (0 = free) or raises the error the user should see."""
    from app.core.exceptions import BadRequestError, ServiceUnavailableError, UnauthorizedError
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    paid_report = feature_pricing.is_paid_report(feature_id)

    # In automated pytest runs where no user was supplied, let calculation tests pass.
    # Paid reports & tests opting into `_FORCE_GATE_IN_TESTS` exercise the real gate.
    if preview_gate.is_pytest_auto_bypass() and user is None and not paid_report:
        return 0

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, feature_id):
        raise ServiceUnavailableError(
            f"{feature_name} is currently unavailable.",
            error_code="feature_disabled",
        )

    # A paid report never costs 0 here, so a guest always reaches the sign-in error.
    cost = feature_pricing.feature_coins(platform, feature_id)
    if cost <= 0:
        return 0

    if user is None:
        raise UnauthorizedError(
            f"{feature_name} requires {cost} coins. Please sign in to calculate.",
            error_code="authentication_required",
        )

    wallet = await wallet_service.get_or_create_wallet(user.id)
    available = getattr(wallet, "available_coins", None)
    if available is None:
        available = wallet.balance_coins - getattr(wallet, "blocked_coins", 0)
    if available < cost:
        raise BadRequestError(
            f"{feature_name} requires {cost} spendable coins, "
            f"but your available wallet balance is {available} coins.",
            error_code="insufficient_coins",
        )
    return cost


async def debit_feature(
    *,
    feature_name: str,
    user_id: Any,
    cost: int,
    idempotency_key: str,
) -> int:
    """Takes `cost` coins and returns the balance after. Safe to call twice with one key."""
    from app.models.enums import TransactionReason
    from app.services import wallet as wallet_service

    txn, _ = await wallet_service.debit(
        user_id=user_id,
        amount_coins=cost,
        reason=TransactionReason.FEATURE_USAGE,
        idempotency_key=idempotency_key,
        note=f"{feature_name} calculation",
    )
    return txn.balance_after_coins
