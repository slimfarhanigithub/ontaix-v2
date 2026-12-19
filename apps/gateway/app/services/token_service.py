"""Issues and checks the gateway's short-lived access tokens."""

from __future__ import annotations

import logging
import secrets
import time

import jwt
from mcp.server.auth.provider import AccessToken

from app.models.auth.registered_client import RegisteredClient
from app.repositories.client_repository import ClientRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.services.signing_key import SigningKey
from app.utilities.resource_url import canonical_resource

logger = logging.getLogger(__name__)


class TokenService:
    """Signs access tokens for registered clients and checks them on every call.

    A token carries the organization, the agent and the contract version of its client. The
    resource server side accepts a token only when its audience is the gateway (RFC 8707), its
    issuer is this authorization server, it has not expired, and its client is still registered.
    """

    def __init__(
        self,
        *,
        signing_key: SigningKey,
        clients: ClientRepository,
        refresh_tokens: RefreshTokenRepository,
        issuer: str,
        gateway_resource: str,
        ttl_seconds: int,
    ) -> None:
        self._signing_key = signing_key
        self._clients = clients
        self._refresh_tokens = refresh_tokens
        self.issuer = issuer
        self.gateway_resource = canonical_resource(gateway_resource)
        self._ttl_seconds = ttl_seconds

    def issue_access_token(
        self,
        client: RegisteredClient,
        *,
        audience: str,
        scopes: tuple[str, ...] = (),
        refresh_family: str | None = None,
    ) -> tuple[str, int]:
        """Return a signed token for the client and the audience, with its lifetime in seconds."""
        now = int(time.time())
        claims = {
            "iss": self.issuer,
            "sub": client.agent_id,
            "aud": canonical_resource(audience),
            "client_id": client.client_id,
            "iat": now,
            "exp": now + self._ttl_seconds,
            "jti": secrets.token_urlsafe(16),
            "org": client.organization_id,
            "agent": client.agent_id,
            "contract_version": client.contract_version,
            "scope": " ".join(scopes),
        }
        if refresh_family is not None:
            claims["refresh_family"] = refresh_family
        return self._signing_key.sign(claims), self._ttl_seconds

    async def verify_token(self, token: str) -> AccessToken | None:
        """Return the token's details when every check passes, otherwise None.

        This is the `TokenVerifier` of the MCP SDK; the A2A door uses the same check.
        """
        try:
            claims = self._signing_key.decode(
                token, audience=self.gateway_resource, issuer=self.issuer
            )
        except jwt.InvalidTokenError as error:
            logger.info("token refused: %s", type(error).__name__)
            return None
        client = self._clients.get(claims["client_id"])
        if client is None:
            logger.info("token refused: client not registered")
            return None
        if client.grant == "authorization_code" or "refresh_family" in claims:
            family = claims.get("refresh_family")
            if not isinstance(family, str) or not self._refresh_tokens.active(family):
                return None
        scope = claims.get("scope", "")
        if not isinstance(scope, str):
            return None
        scopes = client.requested_scopes(scope)
        if scopes is None:
            logger.info("token refused: scope not registered")
            return None
        return AccessToken(
            token=token,
            client_id=client.client_id,
            scopes=list(scopes),
            expires_at=int(claims["exp"]),
            resource=claims["aud"],
            subject=claims["sub"],
            claims={
                "iss": claims["iss"],
                "org": claims["org"],
                "agent": claims["agent"],
                "contract_version": claims["contract_version"],
            },
        )
