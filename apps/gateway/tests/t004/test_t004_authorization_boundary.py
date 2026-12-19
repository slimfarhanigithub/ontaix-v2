"""The local Part A client must never turn on code issuance in a normal gateway."""

from __future__ import annotations

import secrets
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi import FastAPI
from starlette.types import Receive, Scope, Send

from app.config import Settings
from app.main import create_app
from app.repositories.client_repository import ClientRepository
from app.services.authorization_service import AuthorizationRequest
from tests.t004.conftest import TrialGateway

_METADATA = "/.well-known/oauth-authorization-server/oauth"
_LOCAL = ("127.0.0.1", 50000)
pytestmark = pytest.mark.anyio


@pytest.fixture
def default_gateway(trial_gateway: TrialGateway) -> FastAPI:
    """Use exactly the trial registrations and URL, without its approval policy."""
    clients = trial_gateway.components.clients
    platform = clients.get(trial_gateway.platform_client.client_id)
    framework = clients.get(trial_gateway.framework_client.client_id)
    assert platform is not None and framework is not None
    return create_app(
        Settings(_env_file=None, public_url=trial_gateway.url, log_level="WARNING"),
        clients=[platform, framework],
    )


@pytest.fixture
def params(trial_gateway: TrialGateway) -> dict[str, str]:
    platform = trial_gateway.platform_client
    assert platform.redirect_uri
    return {
        "response_type": "code",
        "client_id": platform.client_id,
        "redirect_uri": platform.redirect_uri,
        "code_challenge": secrets.token_urlsafe(32),
        "code_challenge_method": "S256",
        "state": secrets.token_urlsafe(16),
        "resource": trial_gateway.url,
        "scope": "trial:read",
    }


def _assert_denied(location: str, params: dict[str, str]) -> None:
    assert location.split("?")[0] == params["redirect_uri"]
    query = parse_qs(urlsplit(location).query)
    issued = "code" in query
    assert not issued
    assert query["error"] == ["access_denied"]
    assert query["state"] == [params["state"]]


async def test_default_refuses_even_a_registered_confidential_client(
    default_gateway: FastAPI, trial_gateway: TrialGateway, params: dict[str, str]
) -> None:
    transport = httpx.ASGITransport(app=default_gateway, client=_LOCAL)
    async with httpx.AsyncClient(transport=transport, base_url=trial_gateway.url) as http:
        result = await http.get(
            "/oauth/authorize",
            params={**params, "approve_code": "true", "consent": "true"},
            headers={"X-Forwarded-For": "127.0.0.1", "X-Approved": "true"},
        )
        assert result.status_code == 302
        assert result.headers["cache-control"] == "no-store"
        _assert_denied(result.headers["location"], params)
        bad = await http.get(
            "/oauth/authorize", params={**params, "redirect_uri": "https://unknown.invalid"}
        )
        assert bad.status_code == 400
        assert bad.json()["error"] == "invalid_request"
        assert "location" not in bad.headers
    _assert_denied(default_gateway.state.components.authorization.authorize(params), params)


async def test_default_advertises_and_accepts_only_client_credentials(
    default_gateway: FastAPI, trial_gateway: TrialGateway
) -> None:
    transport = httpx.ASGITransport(app=default_gateway, client=_LOCAL)
    async with httpx.AsyncClient(transport=transport, base_url=trial_gateway.url) as http:
        metadata = (await http.get(_METADATA)).json()
        assert metadata["grant_types_supported"] == ["client_credentials"]
        assert metadata["response_types_supported"] == []
        assert "authorization_endpoint" not in metadata
        assert "code_challenge_methods_supported" not in metadata
        assert "authorization_response_iss_parameter_supported" not in metadata
        client = trial_gateway.framework_client
        result = await http.post(
            metadata["token_endpoint"],
            data={"grant_type": "client_credentials"},
            auth=(client.client_id, client.client_secret),
        )
        assert result.status_code == 200
        assert result.json()["token_type"] == "Bearer"
        assert "refresh_token" not in result.json()


@pytest.mark.parametrize("grant", ["authorization_code", "refresh_token"])
async def test_default_does_not_exchange_or_refresh(
    default_gateway: FastAPI, trial_gateway: TrialGateway, grant: str
) -> None:
    platform = trial_gateway.platform_client
    transport = httpx.ASGITransport(app=default_gateway, client=_LOCAL)
    async with httpx.AsyncClient(transport=transport, base_url=trial_gateway.url) as http:
        result = await http.post(
            "/oauth/token",
            data={"grant_type": grant},
            auth=(platform.client_id, platform.client_secret),
        )
        assert result.status_code == 400
        assert result.json()["error"] == "unsupported_grant_type"
        assert "access_token" not in result.json()


@pytest.mark.parametrize(
    ("peer", "listener"),
    [
        (None, _LOCAL),
        (_LOCAL, None),
        (("192.0.2.1", 50000), _LOCAL),
        (_LOCAL, ("0.0.0.0", 50000)),
    ],
)
async def test_trial_needs_both_loopback_addresses(
    trial_gateway: TrialGateway,
    params: dict[str, str],
    peer: tuple[str, int] | None,
    listener: tuple[str, int] | None,
) -> None:
    async def connected(scope: Scope, receive: Receive, send: Send) -> None:
        await trial_gateway.app(dict(scope, client=peer, server=listener), receive, send)

    transport = httpx.ASGITransport(app=connected)
    async with httpx.AsyncClient(transport=transport, base_url=trial_gateway.url) as http:
        response = await http.get(
            "/oauth/authorize",
            params={**params, "peer_host": "127.0.0.1", "listener_host": "127.0.0.1"},
            headers={"X-Forwarded-For": "127.0.0.1", "X-Forwarded-Host": "127.0.0.1"},
        )
    assert response.status_code == 302
    _assert_denied(response.headers["location"], params)


async def test_trial_does_not_approve_another_registered_client(
    trial_gateway: TrialGateway, params: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    clients = trial_gateway.components.clients
    original = clients.get(params["client_id"])
    assert original is not None
    other = original.model_copy(update={"client_id": secrets.token_urlsafe(16)})
    monkeypatch.setattr(clients, "get", ClientRepository([original, other]).get)
    async with httpx.AsyncClient(base_url=trial_gateway.url) as http:
        metadata = (await http.get(_METADATA)).json()
        assert metadata["grant_types_supported"] == [
            "client_credentials",
            "authorization_code",
            "refresh_token",
        ]
        assert metadata["response_types_supported"] == ["code"]
        assert metadata["code_challenge_methods_supported"] == ["S256"]
        result = await http.get(
            metadata["authorization_endpoint"], params={**params, "client_id": other.client_id}
        )
        assert result.status_code == 302
        _assert_denied(result.headers["location"], params)
    _assert_denied(trial_gateway.components.authorization.authorize(params), params)


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ({"response_type": "token"}, "unsupported_response_type"),
        ({"code_challenge_method": "plain"}, "invalid_request"),
        ({"resource": "https://other.invalid"}, "invalid_target"),
        ({"scope": "unknown"}, "invalid_scope"),
    ],
)
async def test_trial_error_redirects_identify_the_issuer(
    trial_gateway: TrialGateway, params: dict[str, str], change: dict[str, str], error: str
) -> None:
    async with httpx.AsyncClient(base_url=trial_gateway.url) as http:
        metadata = (await http.get(_METADATA)).json()
        response = await http.get(metadata["authorization_endpoint"], params={**params, **change})
    assert response.status_code == 302
    assert metadata["authorization_response_iss_parameter_supported"] is True
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["error"] == [error]
    assert query["iss"] == [metadata["issuer"]]
    assert query["state"] == [params["state"]]


async def test_approval_is_requested_for_each_validated_request_only(
    trial_gateway: TrialGateway, params: dict[str, str]
) -> None:
    client = trial_gateway.components.clients.get(params["client_id"])
    assert client is not None
    requests: list[AuthorizationRequest] = []

    def refuse(request: AuthorizationRequest) -> bool:
        requests.append(request)
        return False

    gateway = create_app(
        Settings(_env_file=None, public_url=trial_gateway.url),
        clients=[client],
        approve_code=refuse,
    )
    transport = httpx.ASGITransport(app=gateway, client=_LOCAL)
    async with httpx.AsyncClient(transport=transport, base_url=trial_gateway.url) as http:
        await http.get("/oauth/authorize", params={**params, "scope": "forbidden"})
        assert not requests
        for scope in ("trial:read", "gateway"):
            result = await http.get("/oauth/authorize", params={**params, "scope": scope})
            _assert_denied(result.headers["location"], params)
            query = parse_qs(urlsplit(result.headers["location"]).query)
            assert query["iss"] == [f"{trial_gateway.url}/oauth"]

    assert [r.scopes for r in requests] == [("trial:read",), ("gateway",)]
    for request in requests:
        assert request.client_id == client.client_id
        assert request.agent_id == client.agent_id
        assert request.organization_id == client.organization_id
        assert request.contract_version == client.contract_version
        assert request.code_challenge == params["code_challenge"]
        assert request.state == params["state"]
        assert request.resource == trial_gateway.url
        assert request.redirect_uri == params["redirect_uri"]
