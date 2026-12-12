"""The caller's real IP address, read from one trusted proxy header.

Only the header named by ``settings.CLIENT_IP_HEADER`` is believed, because
that is the one our own edge proxy writes and overwrites:

* Render sits behind Cloudflare, which sets ``cf-connecting-ip`` and rejects a
  request that tries to supply it (Cloudflare error 1000).
* On our own server Caddy sets ``x-real-ip`` to the TCP peer, replacing any
  value the client sent.

Every other header (``x-forwarded-for``, ``x-real-ip`` on Render, ...) can be
typed by anyone, so reading it would let a caller pick a fresh IP per request
and walk straight past the login and OTP rate limits.
"""

import ipaddress

from starlette.requests import Request

from app.core.config import settings


def _valid_ip(value: str | None) -> str | None:
    if not value:
        return None
    candidate = value.split(",")[0].strip()
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def client_ip(request: Request) -> str | None:
    """The caller's IP, or ``None`` when it cannot be known."""
    cached = getattr(request.state, "client_ip", None)
    if cached:
        return cached

    header = settings.CLIENT_IP_HEADER.strip().lower()
    if header:
        from_proxy = _valid_ip(request.headers.get(header))
        if from_proxy:
            return from_proxy

    if request.client and request.client.host:
        return _valid_ip(request.client.host) or request.client.host
    return None
