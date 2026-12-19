"""HTTP endpoints of the authorization server: metadata (RFC 8414), authorize, token, keys."""

from __future__ import annotations

import base64
import binascii
import logging
from typing import Any
from urllib.parse import unquote_plus

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.datastructures import FormData, QueryParams

from app.services.authorization_service import ClientCredentials, OAuthError
from app.services.gateway_components import AUTHORIZATION_SERVER_PATH, GatewayComponents

logger = logging.getLogger(__name__)

router = APIRouter(tags=["authorization server"])

_NO_STORE = {"Cache-Control": "no-store", "Pragma": "no-cache"}

_AUTHORIZATION_FIELDS = (
    "response_type",
    "client_id",
    "redirect_uri",
    "state",
    "scope",
    "code_challenge",
    "code_challenge_method",
)
_TOKEN_FIELDS = (
    "grant_type",
    "client_id",
    "client_secret",
    "code",
    "redirect_uri",
    "scope",
    "code_verifier",
    "refresh_token",
)


@router.get(f"/.well-known/oauth-authorization-server{AUTHORIZATION_SERVER_PATH}")
def authorization_server_metadata(request: Request) -> dict[str, Any]:
    """The authorization server metadata. It names no registration endpoint (D-174)."""
    components = _components(request)
    issuer = components.tokens.issuer
    metadata: dict[str, Any] = {
        "issuer": issuer,
        "token_endpoint": f"{issuer}/token",
        "jwks_uri": f"{issuer}/jwks",
        "grant_types_supported": ["client_credentials"],
        "response_types_supported": [],
        "token_endpoint_auth_methods_supported": [
            "client_secret_basic",
            "client_secret_post",
        ],
    }
    if components.authorization.supports_authorization_code:
        metadata.update(
            authorization_endpoint=f"{issuer}/authorize",
            grant_types_supported=["client_credentials", "authorization_code", "refresh_token"],
            response_types_supported=["code"],
            code_challenge_methods_supported=["S256"],
            authorization_response_iss_parameter_supported=True,
        )
    return metadata


@router.get(f"{AUTHORIZATION_SERVER_PATH}/jwks")
def jwks(request: Request) -> dict[str, Any]:
    """The public key that signs access tokens."""
    return _components(request).signing_key.jwks()


@router.get(f"{AUTHORIZATION_SERVER_PATH}/authorize", response_model=None)
def authorize(request: Request) -> RedirectResponse | JSONResponse:
    """Redirect to the registered address with a decision on this request."""
    server = request.scope.get("server")
    try:
        location = _components(request).authorization.authorize(
            _parameters(request.query_params, _AUTHORIZATION_FIELDS),
            peer_host=request.client.host if request.client else None,
            listener_host=server[0] if server else None,
            multiple_resources=len(request.query_params.getlist("resource")) > 1,
        )
    except OAuthError as error:
        return _error(error)
    return RedirectResponse(location, status_code=302, headers=_NO_STORE)


@router.post(f"{AUTHORIZATION_SERVER_PATH}/token")
async def token(request: Request) -> JSONResponse:
    """Exchange a grant for an access token."""
    try:
        async with request.form() as fields:
            form = _parameters(fields, _TOKEN_FIELDS)
            multiple_resources = len(fields.getlist("resource")) > 1
        if len(request.headers.getlist("authorization")) > 1:
            raise OAuthError("invalid_request", "Use one client authentication method.")
        credentials = _client_credentials(request.headers.get("authorization"), form)
        body = _components(request).authorization.token(
            form, credentials, multiple_resources=multiple_resources
        )
    except OAuthError as error:
        return _error(error)
    return JSONResponse(body, headers=_NO_STORE)


def _components(request: Request) -> GatewayComponents:
    return request.app.state.components


def _parameters(fields: QueryParams | FormData, names: tuple[str, ...]) -> dict[str, str]:
    """Read each supported field once, before a mapping can hide duplicates.

    Unknown extensions are ignored. Multiple resources have their own invalid_target
    response in the authorization service.
    """
    result = {}
    for key in (*names, "resource"):
        values = fields.getlist(key)
        if not values:
            continue
        if (key != "resource" and len(values) > 1) or any(
            not isinstance(value, str) for value in values
        ):
            raise OAuthError("invalid_request", "Supply each parameter once as text.")
        result[key] = values[0]
    return result


def _client_credentials(header: str | None, form: dict[str, str]) -> ClientCredentials | None:
    if header is not None:
        if not header.lower().startswith("basic "):
            raise OAuthError(
                "invalid_client", "Unsupported client authentication.", status_code=401
            )
        if "client_secret" in form:
            raise OAuthError("invalid_request", "Use one client authentication method.")
        try:
            decoded = base64.b64decode(header[6:], validate=True).decode()
        except (binascii.Error, UnicodeDecodeError) as error:
            raise OAuthError(
                "invalid_client", "Malformed client authentication.", status_code=401
            ) from error
        client_id, separator, secret = decoded.partition(":")
        if not separator:
            raise OAuthError("invalid_client", "Malformed client authentication.", status_code=401)
        client_id = unquote_plus(client_id)
        if "client_id" in form and form["client_id"] != client_id:
            raise OAuthError("invalid_request", "Use one client identifier.")
        return ClientCredentials(client_id, unquote_plus(secret))
    client_id = form.get("client_id")
    if not client_id:
        return None
    return ClientCredentials(client_id, form.get("client_secret"))


def _error(error: OAuthError) -> JSONResponse:
    headers = dict(_NO_STORE)
    if error.status_code == 401:
        headers["WWW-Authenticate"] = 'Basic realm="ontaix"'
    return JSONResponse(
        {"error": error.error, "error_description": error.description},
        status_code=error.status_code,
        headers=headers,
    )
