"""Trial T-004, MCP with authorization code and PKCE: the client path of a platform."""

from __future__ import annotations

import base64
import hashlib
import secrets
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from tests.t004.conftest import TrialGateway
from tests.t004.platform_client import platform_auth
from tests.t004.trial_catalogue import INVOICE_ID

pytestmark = pytest.mark.anyio


async def test_t004_sdk_client_signs_in_with_code_and_pkce_and_reads(
    trial_gateway: TrialGateway,
) -> None:
    client = trial_gateway.platform_client
    assert client.redirect_uri is not None
    auth, storage, browser = platform_auth(
        trial_gateway.mcp_url, client.client_id, client.client_secret, client.redirect_uri
    )

    async with (
        httpx2.AsyncClient(auth=auth) as http,
        Client(streamable_http_client(trial_gateway.mcp_url, http_client=http)) as mcp_client,
    ):
        tools = await mcp_client.list_tools()
        found = await mcp_client.call_tool("search_concepts", {"query": "request for payment"})
        refused = await mcp_client.call_tool("get_concept", {"conceptId": INVOICE_ID})

    authorization = parse_qs(urlsplit(browser.authorization_urls[0]).query)
    assert authorization["code_challenge_method"] == ["S256"]
    assert authorization["resource"] == [trial_gateway.url]
    assert storage.tokens is not None and storage.tokens.refresh_token
    # The contract of this client allows one tool: the others are absent from the list.
    assert [tool.name for tool in tools.tools] == ["search_concepts"]
    assert found.structured_content is not None
    assert [c["label"] for c in found.structured_content["concepts"]] == ["Invoice"]
    assert refused.is_error is True
    assert refused.structured_content == {
        "reason": "not_in_contract",
        "message": "The contract of this agent does not allow this tool.",
    }


async def test_t004_code_with_a_wrong_verifier_is_refused(trial_gateway: TrialGateway) -> None:
    code, _ = await _authorize(trial_gateway)

    response = await _exchange(trial_gateway, code, verifier="x" * 64)

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


async def test_t004_code_is_used_once(trial_gateway: TrialGateway) -> None:
    code, verifier = await _authorize(trial_gateway)

    first = await _exchange(trial_gateway, code, verifier=verifier)
    second = await _exchange(trial_gateway, code, verifier=verifier)

    assert first.status_code == 200
    assert second.status_code == 400
    assert second.json()["error"] == "invalid_grant"


async def test_t004_refresh_token_rotates(trial_gateway: TrialGateway) -> None:
    code, verifier = await _authorize(trial_gateway)
    first = (await _exchange(trial_gateway, code, verifier=verifier)).json()

    refreshed = await _token(
        trial_gateway, {"grant_type": "refresh_token", "refresh_token": first["refresh_token"]}
    )
    replayed = await _token(
        trial_gateway, {"grant_type": "refresh_token", "refresh_token": first["refresh_token"]}
    )

    assert refreshed.status_code == 200
    assert refreshed.json()["refresh_token"] != first["refresh_token"]
    assert replayed.status_code == 400


async def test_t004_unregistered_redirect_address_gets_no_redirect(
    trial_gateway: TrialGateway,
) -> None:
    params = _authorization_params(trial_gateway, challenge="c" * 43)
    params["redirect_uri"] = "https://attacker.example/callback"

    async with httpx2.AsyncClient(follow_redirects=False) as http:
        response = await http.get(f"{trial_gateway.url}/oauth/authorize?{urlencode(params)}")

    assert response.status_code == 400
    assert "location" not in response.headers


async def test_t004_authorization_without_pkce_is_refused(trial_gateway: TrialGateway) -> None:
    params = _authorization_params(trial_gateway, challenge="c" * 43)
    del params["code_challenge"], params["code_challenge_method"]

    async with httpx2.AsyncClient(follow_redirects=False) as http:
        response = await http.get(f"{trial_gateway.url}/oauth/authorize?{urlencode(params)}")

    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["error"] == ["invalid_request"]
    assert "code" not in query


async def test_t004_each_client_uses_only_its_grant(trial_gateway: TrialGateway) -> None:
    response = await _token(trial_gateway, {"grant_type": "client_credentials"})

    assert response.status_code == 400
    assert response.json()["error"] == "unauthorized_client"


async def _authorize(trial_gateway: TrialGateway) -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    )
    params = _authorization_params(trial_gateway, challenge=challenge)
    async with httpx2.AsyncClient(follow_redirects=False) as http:
        response = await http.get(f"{trial_gateway.url}/oauth/authorize?{urlencode(params)}")
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["state"] == [params["state"]]
    assert query["iss"] == [f"{trial_gateway.url}/oauth"]
    return query["code"][0], verifier


def _authorization_params(trial_gateway: TrialGateway, *, challenge: str) -> dict[str, str]:
    client = trial_gateway.platform_client
    return {
        "response_type": "code",
        "client_id": client.client_id,
        "redirect_uri": client.redirect_uri or "",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": secrets.token_urlsafe(8),
        "resource": trial_gateway.url,
    }


async def _exchange(trial_gateway: TrialGateway, code: str, *, verifier: str) -> httpx2.Response:
    return await _token(
        trial_gateway,
        {
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": trial_gateway.platform_client.redirect_uri or "",
            "resource": trial_gateway.url,
        },
    )


async def _token(trial_gateway: TrialGateway, form: dict[str, str]) -> httpx2.Response:
    client = trial_gateway.platform_client
    async with httpx2.AsyncClient() as http:
        return await http.post(
            f"{trial_gateway.url}/oauth/token",
            data=form,
            auth=(client.client_id, client.client_secret),
        )
