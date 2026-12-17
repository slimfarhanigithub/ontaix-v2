"""The MCP door: streamable HTTP without protocol session, revision 2026-07-28.

Each request is complete in itself, so any instance serves any request. Clients of the
2025-11-25 revision are served on the same address without a session. The SDK answers
`server/discover`.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import mcp_types as types
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel.server import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.shared.exceptions import MCPError

from app.models.auth.caller import Caller
from app.repositories.client_repository import ClientRepository
from app.services.bearer_guard import access_token_of, caller_of
from app.services.tool_service import ToolService

logger = logging.getLogger(__name__)

SERVER_NAME = "ontaix-gateway"
SERVER_VERSION = "0.1.0"


def build_mcp_session_manager(
    tools: ToolService, clients: ClientRepository
) -> StreamableHTTPSessionManager:
    """The MCP server of the gateway behind a stateless, JSON-answering session manager."""

    def resolve_caller(ctx: ServerRequestContext[Any, Any]) -> Caller:
        token = access_token_of(ctx.request) or get_access_token()
        caller = caller_of(token, clients)
        if caller is None:
            raise MCPError(code=types.INVALID_REQUEST, message="not_registered")
        return caller

    async def on_list_tools(
        ctx: ServerRequestContext[Any, Any], params: types.PaginatedRequestParams | None
    ) -> types.ListToolsResult:
        caller = resolve_caller(ctx)
        return types.ListToolsResult(
            tools=[types.Tool.model_validate(definition) for definition in tools.list_tools(caller)]
        )

    async def on_call_tool(
        ctx: ServerRequestContext[Any, Any], params: types.CallToolRequestParams
    ) -> types.CallToolResult:
        caller = resolve_caller(ctx)
        outcome = await tools.call(caller, params.name, dict(params.arguments or {}))
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=json.dumps(outcome.structured))],
            structured_content=outcome.structured,
            is_error=outcome.is_refusal,
        )

    server: Server[Any] = Server(
        SERVER_NAME,
        version=SERVER_VERSION,
        on_list_tools=on_list_tools,
        on_call_tool=on_call_tool,
    )
    return StreamableHTTPSessionManager(app=server, stateless=True, json_response=True)
