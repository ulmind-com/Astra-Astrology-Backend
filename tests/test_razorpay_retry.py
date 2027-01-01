"""Razorpay answers 429 when it is busy: wait a moment and ask again."""

from types import SimpleNamespace
from typing import Any

import pytest
import razorpay
import requests

from app.services import payments


def _reply(status: int, body: bytes, headers: dict[str, str] | None = None) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = body
    response.headers.update(headers or {})
    return response


def _busy(headers: dict[str, str] | None = None) -> requests.Response:
    return _reply(
        429,
        b'{"error": {"code": "BAD_REQUEST_ERROR", "description": "Too many requests"}}',
        headers,
    )


def _made() -> requests.Response:
    return _reply(200, b'{"id": "order_1"}')


@pytest.fixture
def gateway(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """A real Razorpay client whose network answers are scripted."""
    state = SimpleNamespace(replies=[], calls=[], waits=[])

    def request(_self: Any, method: str, url: str, **kwargs: Any) -> requests.Response:
        state.calls.append((method, url, kwargs))
        reply = state.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(requests.Session, "request", request)
    monkeypatch.setattr(payments.time, "sleep", state.waits.append)
    state.client = razorpay.Client(session=payments._TimeoutSession(), auth=("k", "s"))
    return state


def test_busy_gateway_is_asked_again(gateway: SimpleNamespace) -> None:
    gateway.replies = [_busy(), _busy(), _made()]
    assert gateway.client.order.create({"amount": 5000})["id"] == "order_1"
    assert len(gateway.calls) == 3
    # The same order each time, and a longer wait the second time.
    assert gateway.calls[0][2]["data"] == gateway.calls[2][2]["data"]
    assert 0 < gateway.waits[0] < gateway.waits[1]


def test_gives_up_after_a_few_tries(gateway: SimpleNamespace) -> None:
    gateway.replies = [_busy() for _ in range(10)]
    with pytest.raises(razorpay.errors.BadRequestError, match="Too many requests"):
        gateway.client.order.create({"amount": 5000})
    assert len(gateway.calls) == 3
    assert sum(gateway.waits) < 4  # the buyer is looking at a spinner


@pytest.mark.parametrize(
    ("header", "low", "high"), [("2", 2, 2), ("600", 0, 3), ("soon", 0, 3), ("-5", 0, 3)]
)
def test_retry_after_header_is_followed_but_capped(
    gateway: SimpleNamespace, header: str, low: float, high: float
) -> None:
    gateway.replies = [_busy({"Retry-After": header}), _made()]
    gateway.client.order.create({"amount": 5000})
    assert low <= gateway.waits[0] <= high


@pytest.mark.parametrize("status", [400, 401, 500, 502])
def test_other_refusals_are_not_repeated(gateway: SimpleNamespace, status: int) -> None:
    gateway.replies = [_reply(status, b'{"error": {"code": "X", "description": "no"}}')]
    with pytest.raises(razorpay.errors.ServerError):
        gateway.client.order.create({"amount": 5000})
    assert len(gateway.calls) == 1
    assert gateway.waits == []


def test_a_timeout_is_not_repeated(gateway: SimpleNamespace) -> None:
    """The order may exist after a timeout, so asking again could make a second."""
    gateway.replies = [requests.exceptions.Timeout()]
    with pytest.raises(requests.exceptions.Timeout):
        gateway.client.order.create({"amount": 5000})
    assert len(gateway.calls) == 1
