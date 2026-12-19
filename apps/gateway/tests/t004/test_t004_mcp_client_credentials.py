"""Trial T-004, MCP with client credentials: an outside Pydantic AI agent against the gateway."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from pathlib import Path
from urllib.parse import quote_plus

import httpx2
import jwt
import pytest
import yaml
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from pydantic import ValidationError

from app.models.auth.registered_client import RegisteredClient
from app.repositories.client_repository import ClientRepository
from tests.t004.conftest import FRAMEWORK_AGENT_ID, TrialGateway
from tests.t004.framework_agent import client_credentials_token, discover, framework_agent
from tests.t004.trial_catalogue import INVOICE_ID, TRIAL_ORGANIZATION_ID

pytestmark = pytest.mark.anyio

_CONTRACT = Path(__file__).resolve().parents[4] / "contracts" / "mcp-tools.yaml"
_MODERN = "2026-07-28"
_LEGACY = "2025-11-25"


async def test_t004_discovery_from_the_401_challenge(trial_gateway: TrialGateway) -> None:
    found = await discover(trial_gateway.mcp_url)

    assert found.challenge_status == 401
    assert found.resource == trial_gateway.url
    assert found.issuer == f"{trial_gateway.url}/oauth"
    # D-174: no dynamic client registration in version 1.
    assert found.registration_endpoint is None


async def test_t004_client_credentials_token_is_short_lived_for_the_gateway(
    trial_gateway: TrialGateway,
) -> None:
    client = trial_gateway.framework_client
    found = await discover(trial_gateway.mcp_url)

    response = await client_credentials_token(found, client.client_id, client.client_secret)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 900
    assert "refresh_token" not in body
    claims = jwt.decode(body["access_token"], options={"verify_signature": False})
    assert claims["aud"] == trial_gateway.url
    assert claims["iss"] == f"{trial_gateway.url}/oauth"
    assert claims["exp"] - claims["iat"] == 900
    assert claims["org"] == TRIAL_ORGANIZATION_ID
    assert "scope" not in body
    assert claims["scope"] == ""
    assert claims["agent"] == FRAMEWORK_AGENT_ID
    assert claims["contract_version"] == "1"


@pytest.mark.parametrize("scope", ["", "two words", "a\tb", "é", '"', "\\"])
def test_t004_each_registered_scope_is_one_valid_token(scope: str) -> None:
    with pytest.raises(ValidationError, match="allowed_scopes"):
        RegisteredClient(
            client_id="trial-scopes",
            grant="authorization_code",
            redirect_uris=("http://127.0.0.1:1/callback",),
            organization_id=TRIAL_ORGANIZATION_ID,
            agent_id=FRAMEWORK_AGENT_ID,
            contract_version="1",
            allowed_scopes=frozenset({scope}),
        )


@pytest.mark.parametrize(
    "scope", ["unknown", "gateway unknown", "Gateway", "gateway\ttrial:read", "gateway  trial:read"]
)
async def test_t004_client_credentials_refuses_invalid_scope(
    trial_gateway: TrialGateway, scope: str
) -> None:
    client = trial_gateway.framework_client
    async with httpx2.AsyncClient() as http:
        response = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={"grant_type": "client_credentials", "scope": scope},
            auth=(client.client_id, client.client_secret),
        )

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_scope"
    assert "access_token" not in response.json()


async def test_t004_scope_is_specific_to_the_registration(trial_gateway: TrialGateway) -> None:
    framework, narrow = trial_gateway.framework_client, trial_gateway.narrow_client
    form = {"grant_type": "client_credentials", "scope": "gateway gateway"}
    async with httpx2.AsyncClient() as http:
        accepted = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data=form,
            auth=(framework.client_id, framework.client_secret),
        )
        refused = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data=form,
            auth=(narrow.client_id, narrow.client_secret),
        )

    assert refused.status_code == 400
    assert refused.json()["error"] == "invalid_scope"
    assert accepted.status_code == 200
    assert accepted.json()["scope"] == "gateway"
    token = await trial_gateway.components.tokens.verify_token(accepted.json()["access_token"])
    assert token is not None and token.scopes == ["gateway"]


@pytest.mark.parametrize("method", ["client_secret_basic", "client_secret_post"])
async def test_t004_client_authentication_decodes_each_component_once(
    trial_gateway: TrialGateway, method: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    clients = trial_gateway.components.clients
    client = clients.get(trial_gateway.framework_client.client_id)
    assert client is not None
    client_id = f"trial +:%2B{secrets.token_hex(4)}"
    secret = secrets.token_urlsafe(32) + " +:%2B"
    registered = client.model_copy(
        update={
            "client_id": client_id,
            "secret_sha256": hashlib.sha256(secret.encode()).hexdigest(),
        }
    )
    monkeypatch.setattr(clients, "get", ClientRepository([registered]).get)
    form = {"grant_type": "client_credentials"}
    auth = None
    if method == "client_secret_basic":
        auth = (quote_plus(client_id), quote_plus(secret))
    else:
        form.update(client_id=client_id, client_secret=secret)
    async with httpx2.AsyncClient() as http:
        response = await http.post(f"{trial_gateway.url}/oauth/token", data=form, auth=auth)

    assert response.status_code == 200
    token = await trial_gateway.components.tokens.verify_token(response.json()["access_token"])
    assert token is not None and token.client_id == client_id


async def test_t004_unregistered_client_is_refused_and_listed(trial_gateway: TrialGateway) -> None:
    found = await discover(trial_gateway.mcp_url)

    response = await client_credentials_token(found, "t004-nobody-registered", "any-secret-value")

    assert response.status_code == 401
    assert response.json()["error"] == "invalid_client"
    listed = trial_gateway.components.unregistered_callers.list()
    assert any(entry.presented_client_id == "t004-nobody-registered" for entry in listed)


async def test_t004_wrong_secret_is_refused(trial_gateway: TrialGateway) -> None:
    found = await discover(trial_gateway.mcp_url)

    response = await client_credentials_token(
        found, trial_gateway.framework_client.client_id, "not-the-secret"
    )

    assert response.status_code == 401
    assert response.json()["error"] == "invalid_client"


async def test_t004_token_for_another_resource_is_not_issued(trial_gateway: TrialGateway) -> None:
    client = trial_gateway.framework_client
    found = await discover(trial_gateway.mcp_url)

    response = await client_credentials_token(
        found, client.client_id, client.client_secret, resource="https://other-service.example"
    )

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_target"


async def test_t004_token_with_another_audience_is_refused_by_the_gateway(
    trial_gateway: TrialGateway,
) -> None:
    components = trial_gateway.components
    client = components.clients.get(trial_gateway.framework_client.client_id)
    assert client is not None
    # Signed by the same authorization server and otherwise valid, but for another resource.
    foreign, _ = components.tokens.issue_access_token(client, audience="https://other.example")
    valid, _ = components.tokens.issue_access_token(client, audience=trial_gateway.url)

    async with httpx2.AsyncClient() as http:
        refused = await _post_discover(http, trial_gateway.mcp_url, foreign)
        accepted = await _post_discover(http, trial_gateway.mcp_url, valid)

    assert refused.status_code == 401
    assert 'error="invalid_token"' in refused.headers["www-authenticate"]
    assert accepted.status_code == 200, accepted.text


async def test_t004_tampered_token_is_refused(trial_gateway: TrialGateway) -> None:
    client = trial_gateway.components.clients.get(trial_gateway.framework_client.client_id)
    assert client is not None
    token, _ = trial_gateway.components.tokens.issue_access_token(
        client, audience=trial_gateway.url
    )
    header, payload, signature = token.split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims["org"] = "another-organization"
    forged = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()

    async with httpx2.AsyncClient() as http:
        response = await _post_discover(
            http, trial_gateway.mcp_url, f"{header}.{forged}.{signature}"
        )

    assert response.status_code == 401


async def test_t004_server_discover_on_revision_2026_07_28(trial_gateway: TrialGateway) -> None:
    token = await _framework_token(trial_gateway)

    async with httpx2.AsyncClient() as http:
        response = await _post_discover(http, trial_gateway.mcp_url, token)

    assert response.status_code == 200
    assert "mcp-session-id" not in response.headers
    result = response.json()["result"]
    assert _MODERN in result["supportedVersions"]
    assert "tools" in result["capabilities"]


async def test_t004_framework_agent_lists_tools_and_calls_a_read_tool(
    trial_gateway: TrialGateway,
) -> None:
    token = await _framework_token(trial_gateway)
    agent, toolset = framework_agent(trial_gateway.mcp_url, token)

    async with toolset:
        tools = await toolset.list_tools()
        result = await agent.run("request for payment")

    assert sorted(tool.name for tool in tools) == ["get_concept", "list_metrics", "search_concepts"]
    assert result.output == "Concepts found: Invoice"


async def test_t004_sdk_client_negotiates_2026_07_28_and_reads(trial_gateway: TrialGateway) -> None:
    token = await _framework_token(trial_gateway)

    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(trial_gateway.mcp_url, http_client=http)) as client,
    ):
        concept = await client.call_tool("get_concept", {"conceptId": INVOICE_ID})
        metrics = await client.call_tool("list_metrics", {"conceptId": INVOICE_ID})

        assert client.protocol_version == _MODERN
    assert concept.is_error is False
    assert concept.structured_content is not None
    assert concept.structured_content["concept"]["label"] == "Invoice"
    assert metrics.structured_content is not None
    assert [m["label"] for m in metrics.structured_content["metrics"]] == ["Overdue invoices"]


async def test_t004_client_on_revision_2025_11_25_is_accepted(trial_gateway: TrialGateway) -> None:
    token = await _framework_token(trial_gateway)

    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(
            streamable_http_client(
                trial_gateway.mcp_url, http_client=http, terminate_on_close=False
            ),
            mode="legacy",
        ) as client,
    ):
        tools = await client.list_tools()
        found = await client.call_tool("search_concepts", {"query": "buys"})

        assert client.protocol_version == _LEGACY
    assert len(tools.tools) == 3
    assert found.structured_content is not None
    assert [c["label"] for c in found.structured_content["concepts"]] == ["Customer"]


async def test_t004_input_outside_the_schema_is_refused(trial_gateway: TrialGateway) -> None:
    token = await _framework_token(trial_gateway)

    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(trial_gateway.mcp_url, http_client=http)) as client,
    ):
        result = await client.call_tool("get_concept", {"conceptId": "not-a-uuid"})

    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["reason"] == "not_allowed"


# proves: US-147/C1 NFR-PRT-03
async def test_t004_served_tool_definitions_match_the_contract(trial_gateway: TrialGateway) -> None:
    contract = {tool["name"]: tool for tool in yaml.safe_load(_CONTRACT.read_text())["tools"]}
    token = await _framework_token(trial_gateway)

    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(trial_gateway.mcp_url, http_client=http)) as client,
    ):
        served = (await client.list_tools()).tools

    for tool in served:
        expected = contract[tool.name]
        assert tool.title == expected["title"]
        assert tool.description == expected["description"]
        assert tool.input_schema == expected["inputSchema"]


async def _framework_token(trial_gateway: TrialGateway) -> str:
    client = trial_gateway.framework_client
    found = await discover(trial_gateway.mcp_url)
    response = await client_credentials_token(found, client.client_id, client.client_secret)
    response.raise_for_status()
    return str(response.json()["access_token"])


async def _post_discover(http: httpx2.AsyncClient, url: str, token: str) -> httpx2.Response:
    return await http.post(
        url,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "server/discover",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": _MODERN,
                    "io.modelcontextprotocol/clientCapabilities": {},
                }
            },
        },
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": _MODERN,
            "Mcp-Method": "server/discover",
        },
    )


async def test_t004_no_secret_or_token_reaches_the_log(
    trial_gateway: TrialGateway, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("DEBUG")
    client = trial_gateway.framework_client
    found = await discover(trial_gateway.mcp_url)

    token = (await client_credentials_token(found, client.client_id, client.client_secret)).json()
    await client_credentials_token(found, client.client_id, "a-wrong-secret-for-the-log-test")
    async with httpx2.AsyncClient() as http:
        await _post_discover(http, trial_gateway.mcp_url, token["access_token"])

    assert client.client_secret not in caplog.text
    assert "a-wrong-secret-for-the-log-test" not in caplog.text
    assert token["access_token"] not in caplog.text
