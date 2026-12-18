"""Stateless Streamable HTTP JSON-RPC 2.0 protocol engine for DivinLink MCP."""

from __future__ import annotations

import json
from typing import Any

from app.services.mcp.catalog import (
    MCP_PROMPTS,
    MCP_RESOURCES,
    MCP_TOOLS,
    SERVER_INFO,
    SERVER_INSTRUCTIONS,
    get_mcp_prompt,
    read_mcp_resource,
)
from app.services.mcp.handlers import call_mcp_tool

SUPPORTED_PROTOCOL_VERSIONS = ("2025-03-26", "2024-11-05")
DEFAULT_PROTOCOL_VERSION = "2025-03-26"

# Standard JSON-RPC 2.0 error codes
ERR_PARSE = -32700
ERR_INVALID_REQUEST = -32600
ERR_METHOD_NOT_FOUND = -32601
ERR_INVALID_PARAMS = -32602
ERR_INTERNAL = -32603


def _ok(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _err(req_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    error_obj: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        error_obj["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": error_obj}


async def _dispatch_single(msg: Any) -> tuple[dict[str, Any] | None, str]:
    """Process one JSON-RPC 2.0 request or notification.

    Returns (response_dict_or_none_for_notification, negotiated_protocol_version).
    """
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _err(
            None, ERR_INVALID_REQUEST, "Invalid JSON-RPC 2.0 request."
        ), DEFAULT_PROTOCOL_VERSION

    method = msg.get("method")
    if not isinstance(method, str) or not method:
        return _err(
            msg.get("id"), ERR_INVALID_REQUEST, "Missing JSON-RPC 'method'."
        ), DEFAULT_PROTOCOL_VERSION

    has_id = "id" in msg and msg["id"] is not None
    req_id = msg.get("id")
    params = msg.get("params")
    if params is None:
        params = {}
    if not isinstance(params, dict):
        return _err(
            req_id, ERR_INVALID_PARAMS, "'params' must be a JSON object."
        ), DEFAULT_PROTOCOL_VERSION

    # Notifications have no `id` and expect no JSON-RPC body (HTTP 202 Accepted)
    if not has_id or method.startswith("notifications/"):
        return None, DEFAULT_PROTOCOL_VERSION

    if method == "initialize":
        requested = str(params.get("protocolVersion") or DEFAULT_PROTOCOL_VERSION)
        negotiated = (
            requested if requested in SUPPORTED_PROTOCOL_VERSIONS else DEFAULT_PROTOCOL_VERSION
        )
        return (
            _ok(
                req_id,
                {
                    "protocolVersion": negotiated,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                        "prompts": {"listChanged": False},
                    },
                    "serverInfo": SERVER_INFO,
                    "instructions": SERVER_INSTRUCTIONS,
                },
            ),
            negotiated,
        )

    if method == "ping":
        return _ok(req_id, {}), DEFAULT_PROTOCOL_VERSION

    if method == "tools/list":
        return _ok(req_id, {"tools": MCP_TOOLS}), DEFAULT_PROTOCOL_VERSION

    if method == "tools/call":
        name = params.get("name")
        if not isinstance(name, str) or not name:
            return _err(
                req_id, ERR_INVALID_PARAMS, "Missing tool 'name'."
            ), DEFAULT_PROTOCOL_VERSION
        arguments = params.get("arguments")
        if arguments is not None and not isinstance(arguments, dict):
            return _err(
                req_id, ERR_INVALID_PARAMS, "Tool 'arguments' must be an object."
            ), DEFAULT_PROTOCOL_VERSION
        try:
            data, is_error = await call_mcp_tool(name, arguments)
        except KeyError:
            return _err(
                req_id, ERR_METHOD_NOT_FOUND, f"Unknown tool: {name}"
            ), DEFAULT_PROTOCOL_VERSION
        except Exception as exc:
            return _err(
                req_id, ERR_INTERNAL, f"Tool execution error: {exc}"
            ), DEFAULT_PROTOCOL_VERSION

        return (
            _ok(
                req_id,
                {
                    "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
                    "structuredContent": data,
                    "isError": is_error,
                },
            ),
            DEFAULT_PROTOCOL_VERSION,
        )

    if method == "resources/list":
        return _ok(req_id, {"resources": MCP_RESOURCES}), DEFAULT_PROTOCOL_VERSION

    if method == "resources/read":
        uri = params.get("uri")
        if not isinstance(uri, str) or not uri:
            return _err(
                req_id, ERR_INVALID_PARAMS, "Missing resource 'uri'."
            ), DEFAULT_PROTOCOL_VERSION
        res = read_mcp_resource(uri)
        if res is None:
            return _err(
                req_id, ERR_INVALID_PARAMS, f"Unknown resource URI: {uri}"
            ), DEFAULT_PROTOCOL_VERSION
        return _ok(req_id, res), DEFAULT_PROTOCOL_VERSION

    if method == "prompts/list":
        return _ok(req_id, {"prompts": MCP_PROMPTS}), DEFAULT_PROTOCOL_VERSION

    if method == "prompts/get":
        name = params.get("name")
        if not isinstance(name, str) or not name:
            return _err(
                req_id, ERR_INVALID_PARAMS, "Missing prompt 'name'."
            ), DEFAULT_PROTOCOL_VERSION
        arguments = params.get("arguments")
        prompt_res = get_mcp_prompt(name, arguments if isinstance(arguments, dict) else None)
        if prompt_res is None:
            return _err(
                req_id, ERR_INVALID_PARAMS, f"Unknown prompt: {name}"
            ), DEFAULT_PROTOCOL_VERSION
        return _ok(req_id, prompt_res), DEFAULT_PROTOCOL_VERSION

    return _err(
        req_id, ERR_METHOD_NOT_FOUND, f"Method not found: {method}"
    ), DEFAULT_PROTOCOL_VERSION


async def handle_jsonrpc_payload(payload: Any) -> tuple[Any | None, str]:
    """Handle single or batched MCP JSON-RPC 2.0 payloads.

    Returns (response_body_or_none_for_notifications, protocol_version).
    """
    if isinstance(payload, list):
        if not payload:
            return _err(
                None, ERR_INVALID_REQUEST, "Empty JSON-RPC batch."
            ), DEFAULT_PROTOCOL_VERSION
        responses: list[dict[str, Any]] = []
        protocol_version = DEFAULT_PROTOCOL_VERSION
        for item in payload:
            resp, pv = await _dispatch_single(item)
            if pv != DEFAULT_PROTOCOL_VERSION:
                protocol_version = pv
            if resp is not None:
                responses.append(resp)
        return (responses if responses else None), protocol_version

    return await _dispatch_single(payload)
