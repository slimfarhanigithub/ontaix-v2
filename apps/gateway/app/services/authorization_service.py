"""The authorization server: two grants for pre-registered clients, no dynamic registration."""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import re
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

from app.models.auth.authorization_request import AuthorizationRequest
from app.models.auth.registered_client import RegisteredClient
from app.repositories.authorization_code_repository import (
    AuthorizationCodeRepository,
    PendingCode,
)
from app.repositories.client_repository import ClientRepository
from app.repositories.refresh_token_repository import (
    RefreshGrant,
    RefreshTokenRepository,
)
from app.repositories.unregistered_caller_repository import UnregisteredCallerRepository
from app.services.consent_service import ConsentPolicy, ConsentPrompt, ConsentService
from app.services.token_service import TokenService
from app.utilities.resource_url import canonical_resource

logger = logging.getLogger(__name__)

_RESPONSE_FIELDS = {"code", "state", "iss", "error", "error_description", "error_uri"}

# RFC 7636 sections 4.1 and 4.2. S256 encodes a 32-byte digest without padding.
_PKCE_VERIFIER = re.compile(r"[A-Za-z0-9._~-]{43,128}")
# Only four data bits remain in the final base64url character. Its two low bits are zero.
_S256_CHALLENGE = re.compile(r"[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]")


class OAuthError(Exception):
    """A refusal of the token or authorization endpoint, with its RFC 6749 error code."""

    def __init__(self, error: str, description: str, *, status_code: int = 400) -> None:
        super().__init__(description)
        self.error = error
        self.description = description
        self.status_code = status_code


@dataclass(frozen=True)
class ClientCredentials:
    """The client identifier and secret a token request presented, by whichever method."""

    client_id: str
    client_secret: str | None


CodeApproval = Callable[[AuthorizationRequest], bool]


class AuthorizationService:
    """Client credentials, and authorization code with PKCE and refresh tokens (D-174)."""

    def __init__(
        self,
        *,
        clients: ClientRepository,
        codes: AuthorizationCodeRepository,
        refresh_tokens: RefreshTokenRepository,
        unregistered_callers: UnregisteredCallerRepository,
        tokens: TokenService,
        code_ttl_seconds: int,
        refresh_ttl_seconds: int,
        approve_code: CodeApproval | None = None,
        consent_policy: ConsentPolicy | None = None,
    ) -> None:
        self._clients = clients
        self._codes = codes
        self._refresh_tokens = refresh_tokens
        self._unregistered_callers = unregistered_callers
        self._tokens = tokens
        self._code_ttl_seconds = code_ttl_seconds
        self._refresh_ttl_seconds = refresh_ttl_seconds
        if approve_code is not None and consent_policy is not None:
            raise ValueError("Choose only one authorization policy.")
        self._approve_code = approve_code
        self._consent = (
            ConsentService(consent_policy, clients) if consent_policy is not None else None
        )

    @property
    def supports_authorization_code(self) -> bool:
        """Expose the code and refresh grants only when the server can decide requests."""
        return self._approve_code is not None or self._consent is not None

    def authorize(
        self,
        params: dict[str, str],
        *,
        peer_host: str | None = None,
        listener_host: str | None = None,
        multiple_resources: bool = False,
    ) -> str:
        """Return the registered redirect address with an error or an approved code.

        An unknown client or a redirect address that is not registered raises `OAuthError`
        without a redirect, so a code never travels to an address nobody registered.
        """
        validated = self._validate(
            params,
            peer_host=peer_host,
            listener_host=listener_host,
            multiple_resources=multiple_resources,
        )
        if isinstance(validated, str):
            return validated
        request, _ = validated
        if self._approve_code is None or self._approve_code(request) is not True:
            return self._denied(request)
        return self._issue_code(request)

    def begin_consent(
        self,
        params: dict[str, str],
        *,
        peer_host: str,
        listener_host: str,
        multiple_resources: bool = False,
    ) -> ConsentPrompt:
        """Start the internal loopback trial. No browser route accepts session or policy inputs."""
        if self._consent is not None:
            validated = self._validate(
                params,
                peer_host=peer_host,
                listener_host=listener_host,
                multiple_resources=multiple_resources,
            )
            if not isinstance(validated, str):
                prompt = self._consent.begin(*validated)
                if prompt is not None:
                    return prompt
        raise OAuthError("access_denied", "The request cannot be approved.")

    def decide_consent(self, handle: str, *, approved: bool) -> str:
        """The only decision inputs are the one-use handle and the explicit choice."""
        request = (
            self._consent.decide(handle, approved=approved, resource=self._tokens.gateway_resource)
            if self._consent is not None
            else None
        )
        if request is None or request.resource != self._tokens.gateway_resource:
            raise OAuthError("access_denied", "The request cannot be approved.")
        if approved is not True:
            return self._denied(request)
        return self._issue_code(request)

    def _denied(self, request: AuthorizationRequest) -> str:
        return _with_query(
            request.redirect_uri,
            error="access_denied",
            state=request.state,
            iss=self._tokens.issuer if self.supports_authorization_code else None,
        )

    def _validate(
        self,
        params: dict[str, str],
        *,
        peer_host: str | None,
        listener_host: str | None,
        multiple_resources: bool,
    ) -> tuple[AuthorizationRequest, RegisteredClient] | str:
        """Validate once for either decision path. Only registered redirects receive errors."""
        client = self._registered(params.get("client_id", ""), "authorize")
        if client.grant != "authorization_code":
            raise OAuthError("unauthorized_client", "The client is not registered for this grant.")
        redirect_uri = params.get("redirect_uri", "")
        if redirect_uri not in client.redirect_uris:
            raise OAuthError("invalid_request", "The redirect address is not registered.")
        # No redirect, even for an error, may add a second response to a registered URL.
        try:
            callback = urlsplit(redirect_uri)
        except ValueError:
            raise OAuthError("invalid_request", "Invalid redirect address.") from None
        if "#" in redirect_uri or any(
            key in _RESPONSE_FIELDS for key, _ in parse_qsl(callback.query, keep_blank_values=True)
        ):
            raise OAuthError("invalid_request", "Invalid redirect address.")
        state = params.get("state")

        def refuse(error: str, description: str | None = None) -> str:
            return _with_query(
                redirect_uri,
                error=error,
                error_description=description,
                state=state,
                iss=self._tokens.issuer if self.supports_authorization_code else None,
            )

        # Until the authorization step has sign-in and consent, require a confidential client.
        if client.secret_sha256 is None:
            return refuse("unauthorized_client")
        if params.get("response_type") != "code":
            return refuse("unsupported_response_type")
        challenge = params.get("code_challenge", "")
        if params.get("code_challenge_method") != "S256" or not _S256_CHALLENGE.fullmatch(
            challenge
        ):
            return refuse("invalid_request", "PKCE with S256 is required.")
        if multiple_resources or not self._allows_resource(params.get("resource")):
            return refuse("invalid_target")
        scopes = client.requested_scopes(params.get("scope"))
        if scopes is None:
            return refuse("invalid_scope")
        # Registration and PKCE do not authorize a person to act for this agent.
        if not peer_host or not listener_host:
            return refuse("access_denied")
        request = AuthorizationRequest(
            client_id=client.client_id,
            organization_id=client.organization_id,
            agent_id=client.agent_id,
            contract_version=client.contract_version,
            redirect_uri=redirect_uri,
            code_challenge=challenge,
            resource=self._tokens.gateway_resource,
            scopes=scopes,
            state=state,
            peer_host=peer_host,
            listener_host=listener_host,
        )
        return request, client

    def _issue_code(self, request: AuthorizationRequest) -> str:
        code = secrets.token_urlsafe(32)
        self._codes.add(
            code,
            PendingCode(
                client_id=request.client_id,
                redirect_uri=request.redirect_uri,
                code_challenge=request.code_challenge,
                resource=request.resource,
                scopes=request.scopes,
                expires_at=time.time() + self._code_ttl_seconds,
            ),
        )
        return _with_query(
            request.redirect_uri, code=code, state=request.state, iss=self._tokens.issuer
        )

    def token(
        self,
        form: dict[str, str],
        credentials: ClientCredentials | None,
        *,
        multiple_resources: bool = False,
    ) -> dict[str, Any]:
        """Answer a token request with an access token, or raise `OAuthError`."""
        if credentials is None:
            raise OAuthError(
                "invalid_client", "Client authentication is required.", status_code=401
            )
        client = self._registered(credentials.client_id, "token")
        grant_type = form.get("grant_type")
        if grant_type == "client_credentials":
            return self._client_credentials(
                client, credentials, form, multiple_resources=multiple_resources
            )
        if grant_type == "authorization_code" and self.supports_authorization_code:
            return self._authorization_code(
                client, credentials, form, multiple_resources=multiple_resources
            )
        if grant_type == "refresh_token" and self.supports_authorization_code:
            return self._refresh(client, credentials, form, multiple_resources=multiple_resources)
        raise OAuthError("unsupported_grant_type", "The grant type is not supported.")

    def _client_credentials(
        self,
        client: RegisteredClient,
        credentials: ClientCredentials,
        form: dict[str, str],
        *,
        multiple_resources: bool,
    ) -> dict[str, Any]:
        if client.grant != "client_credentials":
            raise OAuthError("unauthorized_client", "The client is not registered for this grant.")
        self._authenticate(client, credentials)
        self._check_resource(form.get("resource"), multiple_resources=multiple_resources)
        return self._token_response(client, form.get("scope"))

    def _authorization_code(
        self,
        client: RegisteredClient,
        credentials: ClientCredentials,
        form: dict[str, str],
        *,
        multiple_resources: bool,
    ) -> dict[str, Any]:
        if client.grant != "authorization_code":
            raise OAuthError("unauthorized_client", "The client is not registered for this grant.")
        self._authenticate(client, credentials)
        pending = self._codes.take(form.get("code", ""), client_id=client.client_id)
        if pending is None:
            raise OAuthError("invalid_grant", "The code is unknown, used or expired.")
        if form.get("redirect_uri") != pending.redirect_uri:
            raise OAuthError("invalid_grant", "The redirect address does not match.")
        if not _pkce_matches(form.get("code_verifier", ""), pending.code_challenge):
            raise OAuthError("invalid_grant", "The code verifier does not match.")
        self._check_resource(form.get("resource"), multiple_resources=multiple_resources)
        return self._token_response(client, form.get("scope"), granted=pending.scopes)

    def _refresh(
        self,
        client: RegisteredClient,
        credentials: ClientCredentials,
        form: dict[str, str],
        *,
        multiple_resources: bool,
    ) -> dict[str, Any]:
        self._authenticate(client, credentials)
        # Check reuse before the target, even on requests with repeated resource fields.
        stored = self._refresh_tokens.take(
            form.get("refresh_token", ""), client_id=client.client_id
        )
        if stored is None:
            raise OAuthError(
                "invalid_grant", "The refresh token is no longer valid. Restart authorization."
            )
        self._check_resource(form.get("resource"), multiple_resources=multiple_resources)
        return self._token_response(client, form.get("scope"), rotating=stored)

    def _registered(self, client_id: str, endpoint: str) -> RegisteredClient:
        client = self._clients.get(client_id)
        if client is None:
            self._unregistered_callers.add(client_id, endpoint)
            raise OAuthError("invalid_client", "The client is not registered.", status_code=401)
        return client

    def _authenticate(self, client: RegisteredClient, credentials: ClientCredentials) -> None:
        secret = credentials.client_secret
        if secret is None or not self._clients.secret_matches(client, secret):
            raise OAuthError("invalid_client", "Client authentication failed.", status_code=401)

    def _allows_resource(self, resource: str | None) -> bool:
        # A missing or empty parameter defaults to this gateway (RFC 6749, RFC 8707).
        if not resource:
            return True
        try:
            return canonical_resource(resource) == self._tokens.gateway_resource
        except ValueError:
            return False

    def _check_resource(self, resource: str | None, *, multiple_resources: bool) -> None:
        if multiple_resources or not self._allows_resource(resource):
            raise OAuthError("invalid_target", "Tokens are issued for the gateway only.")

    def _token_response(
        self,
        client: RegisteredClient,
        scope: str | None,
        *,
        granted: tuple[str, ...] | None = None,
        rotating: RefreshGrant | None = None,
    ) -> dict[str, Any]:
        scopes = client.requested_scopes(scope, rotating.scopes if rotating else granted)
        if scopes is None:
            raise OAuthError("invalid_scope", "The requested scope is not allowed.")
        # A narrower access token on refresh never changes the original grant or its expiry.
        grant = rotating
        if granted is not None:
            grant = RefreshGrant(
                client_id=client.client_id,
                resource=self._tokens.gateway_resource,
                scopes=scopes,
                expires_at=time.time() + self._refresh_ttl_seconds,
            )
        access_token, expires_in = self._tokens.issue_access_token(
            client,
            audience=self._tokens.gateway_resource,
            scopes=scopes,
            refresh_family=grant.family_id if grant else None,
        )
        body: dict[str, Any] = {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": expires_in,
        }
        if scopes:
            body["scope"] = " ".join(scopes)
        if grant is not None:
            refresh_token = self._refresh_tokens.issue(grant, rotating=rotating is not None)
            if refresh_token is None:
                raise OAuthError(
                    "invalid_grant", "The refresh token is no longer valid. Restart authorization."
                )
            body["refresh_token"] = refresh_token
        return body


def _pkce_matches(verifier: str, challenge: str) -> bool:
    if not _PKCE_VERIFIER.fullmatch(verifier):
        return False
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    computed = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return hmac.compare_digest(computed, challenge)


def _with_query(base: str, **params: str | None) -> str:
    query = urlencode({key: value for key, value in params.items() if value is not None})
    separator = "&" if "?" in base else "?"
    return f"{base}{separator}{query}"
