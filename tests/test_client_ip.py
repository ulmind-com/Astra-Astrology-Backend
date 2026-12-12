"""client_ip() believes only the configured proxy header."""

from types import SimpleNamespace

import pytest
from starlette.requests import Request

from app.core import client_ip as client_ip_module
from app.core.client_ip import client_ip


def _request(headers: dict[str, str], peer: str | None = "10.0.0.5") -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": (peer, 1234) if peer else None,
        "state": {},
    }
    return Request(scope)


@pytest.fixture
def header(monkeypatch):
    def use(name: str) -> None:
        monkeypatch.setattr(client_ip_module, "settings", SimpleNamespace(CLIENT_IP_HEADER=name))

    return use


def test_trusted_header_wins(header):
    header("cf-connecting-ip")
    req = _request({"cf-connecting-ip": "203.0.113.9", "x-forwarded-for": "1.2.3.4"})
    assert client_ip(req) == "203.0.113.9"


@pytest.mark.parametrize("spoofed", ["x-forwarded-for", "x-real-ip", "true-client-ip"])
def test_untrusted_headers_are_ignored(header, spoofed):
    header("cf-connecting-ip")
    assert client_ip(_request({spoofed: "1.2.3.4"})) == "10.0.0.5"


def test_caddy_header_on_own_server(header):
    header("x-real-ip")
    req = _request({"x-real-ip": "198.51.100.7", "cf-connecting-ip": "1.2.3.4"})
    assert client_ip(req) == "198.51.100.7"


def test_garbage_header_falls_back_to_peer(header):
    header("cf-connecting-ip")
    assert client_ip(_request({"cf-connecting-ip": "not-an-ip"})) == "10.0.0.5"


def test_empty_setting_uses_peer_only(header):
    header("")
    assert client_ip(_request({"cf-connecting-ip": "203.0.113.9"})) == "10.0.0.5"


def test_ipv6_is_normalised(header):
    header("cf-connecting-ip")
    req = _request({"cf-connecting-ip": "2001:DB8::0001"})
    assert client_ip(req) == "2001:db8::1"


def test_no_peer_and_no_header_is_none(header):
    header("cf-connecting-ip")
    assert client_ip(_request({}, peer=None)) is None


def test_value_cached_by_middleware_is_reused(header):
    header("cf-connecting-ip")
    req = _request({"cf-connecting-ip": "203.0.113.9"})
    req.state.client_ip = "192.0.2.1"
    assert client_ip(req) == "192.0.2.1"
