"""DivinLink Production MCP (Model Context Protocol) package."""

from app.services.mcp.protocol import SUPPORTED_PROTOCOL_VERSIONS, handle_jsonrpc_payload

__all__ = ["SUPPORTED_PROTOCOL_VERSIONS", "handle_jsonrpc_payload"]
