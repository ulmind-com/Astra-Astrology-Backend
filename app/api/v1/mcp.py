"""Stateless Streamable HTTP MCP Endpoint (https://api.divinlink.com/api/v1/mcp)."""

from __future__ import annotations

import hmac
from typing import Any

from fastapi import APIRouter, Request, Response, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.services.mcp.catalog import (
    MCP_PROMPTS,
    MCP_RESOURCES,
    MCP_TOOLS,
    SERVER_INFO,
)
from app.services.mcp.protocol import (
    ERR_PARSE,
    SUPPORTED_PROTOCOL_VERSIONS,
    handle_jsonrpc_payload,
)

router = APIRouter(prefix="/mcp", tags=["Model Context Protocol (MCP)"])
well_known_router = APIRouter(tags=["Model Context Protocol (MCP)"])


def _is_authorized(request: Request) -> bool:
    """Enforce optional Bearer API key when settings.MCP_API_KEY is configured."""
    expected = (settings.MCP_API_KEY or "").strip()
    if not expected:
        return True
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return False
    token = auth[7:].strip()
    return hmac.compare_digest(token.encode("utf-8"), expected.encode("utf-8"))


def _manifest_payload(request: Request) -> dict[str, Any]:
    base_url = str(request.base_url).rstrip("/")
    endpoint = f"{base_url}{settings.API_V1_PREFIX}/mcp"
    return {
        "server": SERVER_INFO,
        "transport": "streamable-http",
        "stateless": True,
        "endpoint": endpoint,
        "protocol_versions": list(SUPPORTED_PROTOCOL_VERSIONS),
        "tools": [t["name"] for t in MCP_TOOLS],
        "resources": [r["uri"] for r in MCP_RESOURCES],
        "prompts": [p["name"] for p in MCP_PROMPTS],
        "client_config_example": {
            "mcpServers": {
                "divinlink": {
                    "type": "http",
                    "url": endpoint,
                }
            }
        },
    }


@router.post(
    "",
    include_in_schema=True,
    summary="DivinLink MCP Streamable HTTP JSON-RPC 2.0 endpoint",
)
async def mcp_post_endpoint(request: Request) -> Response:
    """Handle MCP Streamable HTTP JSON-RPC 2.0 requests (`initialize`, `tools/call`, etc.)."""
    if not _is_authorized(request):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "error": "unauthorized",
                "message": "Valid Bearer token required for DivinLink MCP.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": ERR_PARSE, "message": "Parse error: invalid JSON."},
            },
        )

    response_body, protocol_version = await handle_jsonrpc_payload(payload)
    headers = {"MCP-Protocol-Version": protocol_version}

    if response_body is None:
        return Response(status_code=status.HTTP_202_ACCEPTED, headers=headers)

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=response_body,
        headers=headers,
        media_type="application/json",
    )


@router.get(
    "",
    include_in_schema=True,
    summary="DivinLink MCP Discovery Manifest",
)
async def mcp_get_endpoint(request: Request) -> Response:
    """Serve MCP discovery JSON or 405 for standalone SSE per stateless spec."""
    accept = request.headers.get("accept", "").lower()
    if "text/event-stream" in accept and "application/json" not in accept and "*/*" not in accept:
        return Response(
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
            headers={"Allow": "POST, GET, DELETE"},
        )
    return JSONResponse(status_code=status.HTTP_200_OK, content=_manifest_payload(request))


@router.delete(
    "",
    include_in_schema=False,
)
async def mcp_delete_endpoint() -> Response:
    """Acknowledge MCP session termination cleanly (stateless server)."""
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@well_known_router.get("/.well-known/mcp.json", include_in_schema=False)
async def well_known_mcp(request: Request) -> JSONResponse:
    """Well-known MCP discovery document pointing clients to /api/v1/mcp."""
    return JSONResponse(status_code=status.HTTP_200_OK, content=_manifest_payload(request))
