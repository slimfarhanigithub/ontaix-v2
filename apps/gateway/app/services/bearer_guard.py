"""The resource server check in front of every door: a valid gateway token, or 401."""

from __future__ import annotations

import logging

from mcp.server.auth.middleware.auth_context import AuthContextMiddleware
from mcp.server.auth.middleware.bearer_auth import (
    AuthenticatedUser,
    BearerAuthBackend,
    RequireAuthMiddleware,
)
from mcp.server.auth.provider import AccessToken
from pydantic import AnyHttpUrl
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.requests import HTTPConnection
from starlette.types import ASGIApp

from app.models.auth.caller import Caller
from app.repositories.client_repository import ClientRepository
from app.services.token_service import TokenService

logger = logging.getLogger(__name__)

PROTECTED_RESOURCE_METADATA_PATH = "/.well-known/oauth-protected-resource"


def guard(app: ASGIApp, tokens: TokenService, public_url: str) -> ASGIApp:
    """Wrap an ASGI app so that it runs only for a request with a valid gateway token.

    A missing, expired, foreign or unverifiable token gets 401 with a `WWW-Authenticate` header
    that points to the Protected Resource Metadata (RFC 9728), as the MCP authorization part
    asks. The audience is checked by the token service itself.
    """
    metadata_url = AnyHttpUrl(f"{public_url.rstrip('/')}{PROTECTED_RESOURCE_METADATA_PATH}")
    required = RequireAuthMiddleware(app, required_scopes=[], resource_metadata_url=metadata_url)
    return AuthenticationMiddleware(
        AuthContextMiddleware(required), backend=BearerAuthBackend(tokens)
    )


def access_token_of(connection: HTTPConnection | None) -> AccessToken | None:
    """The verified token of a request that passed the guard."""
    if connection is None or "user" not in connection.scope:
        return None
    user = connection.scope["user"]
    return user.access_token if isinstance(user, AuthenticatedUser) else None


def caller_of(
    token: AccessToken | None, clients: ClientRepository, *, task: bool = False
) -> Caller | None:
    """The caller a verified token names, with the tools its contract allows."""
    if token is None or token.claims is None:
        return None
    client = clients.get(token.client_id)
    if client is None:
        return None
    return Caller(
        client_id=client.client_id,
        organization_id=str(token.claims["org"]),
        agent_id=str(token.claims["agent"]),
        contract_version=str(token.claims["contract_version"]),
        allowed_tools=client.allowed_tools if task or not client.callback_only else (),
        task_receivers=client.task_receivers,
    )
