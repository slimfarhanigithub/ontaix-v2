"""An HTTP request must describe a single decision and a single grant."""

from __future__ import annotations

import base64
import secrets
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import pytest

from tests.t004.conftest import TrialGateway
from tests.t004.test_t004_mcp_authorization_code import (
    _authorization_params,
    _authorize,
    _exchange,
    _new_grant,
    _refresh,
)

pytestmark = pytest.mark.anyio
FORM = {"Content-Type": "application/x-www-form-urlencoded"}


def _invalid_request(result: httpx.Response) -> None:
    assert result.status_code == 400
    assert "location" not in result.headers
    assert result.headers["cache-control"] == "no-store"
    assert result.headers["pragma"] == "no-cache"
    assert result.json()["error"] == "invalid_request"
    assert set(result.json()) == {"error", "error_description"}
    assert "not-for-output" not in result.text


@pytest.mark.parametrize(
    "field",
    [
        "client_id",
        "redirect_uri",
        "response_type",
        "scope",
        "state",
        "code_challenge",
        "code_challenge_method",
    ],
)
@pytest.mark.parametrize("identical", [True, False])
async def test_repeated_authorization_fields_get_no_redirect(
    trial_gateway: TrialGateway, field: str, identical: bool
) -> None:
    params = _authorization_params(trial_gateway, challenge=secrets.token_urlsafe(32))
    params["scope"] = "gateway"
    first = params[field] if identical else "not-for-output"
    query = urlencode([(field, first), *params.items()])
    async with httpx.AsyncClient(follow_redirects=False) as http:
        result = await http.get(f"{trial_gateway.url}/oauth/authorize?{query}")
    _invalid_request(result)


@pytest.mark.parametrize("field", ["client_id", "client_secret", "scope", "grant_type"])
@pytest.mark.parametrize("identical", [True, False])
async def test_repeated_token_form_fields_are_refused(
    trial_gateway: TrialGateway, field: str, identical: bool
) -> None:
    client = trial_gateway.framework_client
    form = {
        "grant_type": "client_credentials",
        "client_id": client.client_id,
        "client_secret": client.client_secret,
        "scope": "gateway",
    }
    first = form[field] if identical else "not-for-output"
    async with httpx.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            headers=FORM,
            content=urlencode([(field, first), *form.items()]),
        )
    _invalid_request(result)


@pytest.mark.parametrize("field", ["code", "code_verifier", "redirect_uri", "scope"])
async def test_ambiguous_exchange_does_not_consume_the_code(
    trial_gateway: TrialGateway, field: str
) -> None:
    code, verifier = await _authorize(trial_gateway, scope="gateway")
    client = trial_gateway.platform_client
    form = {
        "grant_type": "authorization_code",
        "code": code,
        "code_verifier": verifier,
        "redirect_uri": client.redirect_uri or "",
        "scope": "gateway",
    }
    async with httpx.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            headers=FORM,
            content=urlencode([(field, "not-for-output"), *form.items()]),
            auth=(client.client_id, client.client_secret),
        )
    _invalid_request(result)
    assert (await _exchange(trial_gateway, code, verifier=verifier)).status_code == 200


async def test_repeated_refresh_token_does_not_rotate_or_revoke_the_grant(
    trial_gateway: TrialGateway,
) -> None:
    issued = await _new_grant(trial_gateway)
    client = trial_gateway.platform_client
    token = issued["refresh_token"]
    async with httpx.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={"grant_type": "refresh_token", "refresh_token": [token, token]},
            auth=(client.client_id, client.client_secret),
        )
    _invalid_request(result)
    assert (await _refresh(trial_gateway, token)).status_code == 200


@pytest.mark.parametrize("mode", ["two_headers", "two_secrets", "conflicting_id"])
async def test_a_request_cannot_offer_competing_client_credentials(
    trial_gateway: TrialGateway, mode: str
) -> None:
    client = trial_gateway.framework_client
    pair = f"{client.client_id}:{client.client_secret}".encode()
    header = ("Authorization", "Basic " + base64.b64encode(pair).decode())
    headers = [header]
    form = {"grant_type": "client_credentials"}
    if mode == "two_headers":
        headers.append(header)
    elif mode == "two_secrets":
        form.update(client_id=client.client_id, client_secret="not-for-output")
    else:
        form["client_id"] = trial_gateway.platform_client.client_id
    async with httpx.AsyncClient() as http:
        result = await http.post(f"{trial_gateway.url}/oauth/token", data=form, headers=headers)
    _invalid_request(result)


async def test_basic_can_name_the_same_client_and_unknown_extensions_are_ignored(
    trial_gateway: TrialGateway,
) -> None:
    client = trial_gateway.framework_client
    params = _authorization_params(trial_gateway, challenge=secrets.token_urlsafe(32))
    query = urlencode([*params.items(), ("other", "a"), ("other", "b")])
    async with httpx.AsyncClient(follow_redirects=False) as http:
        result = await http.get(f"{trial_gateway.url}/oauth/authorize?{query}")
        token = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client.client_id,
                "other": ["a", "b"],
            },
            auth=(client.client_id, client.client_secret),
        )
    assert result.status_code == 302
    assert "code" in parse_qs(urlsplit(result.headers["location"]).query)
    assert token.status_code == 200
    assert token.json()["token_type"] == "Bearer"


async def test_an_unsupported_authorization_header_cannot_fall_back_to_a_form_secret(
    trial_gateway: TrialGateway,
) -> None:
    client = trial_gateway.framework_client
    async with httpx.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            headers={"Authorization": "Bearer not-for-output"},
            data={
                "grant_type": "client_credentials",
                "client_id": client.client_id,
                "client_secret": client.client_secret,
            },
        )
    assert result.status_code == 401
    assert result.json()["error"] == "invalid_client"
    assert result.headers["www-authenticate"].startswith("Basic ")
    assert "not-for-output" not in result.text
    assert "access_token" not in result.json()


async def test_a_file_in_a_supported_text_field_is_refused(trial_gateway: TrialGateway) -> None:
    client = trial_gateway.framework_client
    async with httpx.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={"grant_type": "client_credentials"},
            files={"scope": ("input", b"not-for-output")},
            auth=(client.client_id, client.client_secret),
        )
    _invalid_request(result)


@pytest.mark.parametrize("file_first", [True, False])
async def test_a_resource_file_is_rejected_before_consuming_a_code_in_either_order(
    trial_gateway: TrialGateway, file_first: bool
) -> None:
    code, verifier = await _authorize(trial_gateway)
    client = trial_gateway.platform_client
    resources = [
        ("resource", ("input", b"not-for-output")),
        ("resource", (None, trial_gateway.url)),
    ]
    async with httpx.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "code_verifier": verifier,
                "redirect_uri": client.redirect_uri or "",
            },
            files=resources if file_first else resources[::-1],
            auth=(client.client_id, client.client_secret),
        )
    _invalid_request(result)
    assert (await _exchange(trial_gateway, code, verifier=verifier)).status_code == 200
