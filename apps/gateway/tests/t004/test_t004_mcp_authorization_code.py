"""Trial T-004, MCP with authorization code and PKCE: the client path of a platform."""

from __future__ import annotations

import base64
import hashlib
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from app.repositories import authorization_code_repository, refresh_token_repository
from app.repositories.client_repository import ClientRepository
from app.services import authorization_service
from app.services.authorization_service import ClientCredentials, OAuthError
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


async def test_t004_metadata_lists_only_supported_token_auth_methods(
    trial_gateway: TrialGateway,
) -> None:
    async with httpx2.AsyncClient() as http:
        response = await http.get(
            f"{trial_gateway.url}/.well-known/oauth-authorization-server/oauth"
        )
    assert response.status_code == 200
    assert set(response.json()["token_endpoint_auth_methods_supported"]) == {
        "client_secret_basic",
        "client_secret_post",
    }


def _make_public(trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch) -> None:
    clients = trial_gateway.components.clients
    client = clients.get(trial_gateway.platform_client.client_id)
    assert client is not None
    public = ClientRepository([client.model_copy(update={"secret_sha256": None})])
    monkeypatch.setattr(clients, "get", public.get)


async def test_t004_public_client_receives_no_code_even_with_pkce(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    _make_public(trial_gateway, monkeypatch)
    params = _authorization_params(trial_gateway, challenge="c" * 43)
    async with httpx2.AsyncClient(follow_redirects=False) as http:
        response = await http.get(f"{trial_gateway.url}/oauth/authorize?{urlencode(params)}")

    assert response.status_code == 302
    assert response.headers["location"].split("?")[0] == params["redirect_uri"]
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["error"] == ["unauthorized_client"]
    assert query["state"] == [params["state"]]
    assert "code" not in query


@pytest.mark.parametrize("at_refresh", [False, True])
async def test_t004_public_client_cannot_redeem_an_outstanding_grant(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch, at_refresh: bool
) -> None:
    client = trial_gateway.platform_client
    code, verifier = await _authorize(trial_gateway)
    if at_refresh:
        issued = await _exchange(trial_gateway, code, verifier=verifier)
        assert issued.status_code == 200
        form = {"grant_type": "refresh_token", "refresh_token": issued.json()["refresh_token"]}
    else:
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": client.redirect_uri or "",
        }

    _make_public(trial_gateway, monkeypatch)
    async with httpx2.AsyncClient() as http:
        response = await http.post(
            f"{trial_gateway.url}/oauth/token", data={**form, "client_id": client.client_id}
        )
    assert response.status_code == 401
    assert response.json()["error"] == "invalid_client"
    assert "access_token" not in response.json()
    assert "refresh_token" not in response.json()


async def test_t004_authorize_returns_state_and_no_code_for_invalid_scope(
    trial_gateway: TrialGateway,
) -> None:
    params = _authorization_params(trial_gateway, challenge="c" * 43)
    params["scope"] = "gateway unknown"
    async with httpx2.AsyncClient(follow_redirects=False) as http:
        response = await http.get(f"{trial_gateway.url}/oauth/authorize?{urlencode(params)}")

    assert response.status_code == 302
    assert response.headers["location"].split("?")[0] == params["redirect_uri"]
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["error"] == ["invalid_scope"]
    assert query["state"] == [params["state"]]
    assert "code" not in query


@pytest.mark.parametrize("initial", [None, "gateway"])
@pytest.mark.parametrize("at_refresh", [False, True])
async def test_t004_registered_scope_cannot_widen_a_grant(
    trial_gateway: TrialGateway, initial: str | None, at_refresh: bool
) -> None:
    code, verifier = await _authorize(trial_gateway, scope=initial)
    if at_refresh:
        first = await _exchange(trial_gateway, code, verifier=verifier)
        assert first.status_code == 200
        assert first.json().get("scope") == initial
        response = await _token(
            trial_gateway,
            {
                "grant_type": "refresh_token",
                "refresh_token": first.json()["refresh_token"],
                "scope": "trial:read",
            },
        )
    else:
        response = await _exchange(trial_gateway, code, verifier=verifier, scope="trial:read")

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_scope"
    assert "access_token" not in response.json()
    assert "refresh_token" not in response.json()


async def test_t004_exchange_can_request_a_subset_of_authorized_scopes(
    trial_gateway: TrialGateway,
) -> None:
    code, verifier = await _authorize(trial_gateway, scope="gateway trial:read")
    response = await _exchange(trial_gateway, code, verifier=verifier, scope="gateway")
    assert response.status_code == 200
    assert response.json()["scope"] == "gateway"
    token = await trial_gateway.components.tokens.verify_token(response.json()["access_token"])
    assert token is not None and token.scopes == ["gateway"]
    refreshed = await _token(
        trial_gateway,
        {"grant_type": "refresh_token", "refresh_token": response.json()["refresh_token"]},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["scope"] == "gateway"
    token = await trial_gateway.components.tokens.verify_token(refreshed.json()["access_token"])
    assert token is not None and token.scopes == ["gateway"]


async def test_t004_narrow_refresh_preserves_the_original_refresh_scope(
    trial_gateway: TrialGateway,
) -> None:
    code, verifier = await _authorize(trial_gateway, scope="gateway trial:read")
    first = await _exchange(trial_gateway, code, verifier=verifier)
    assert first.json()["scope"] == "gateway trial:read"
    narrow = await _token(
        trial_gateway,
        {
            "grant_type": "refresh_token",
            "refresh_token": first.json()["refresh_token"],
            "scope": "trial:read",
        },
    )
    assert narrow.json()["scope"] == "trial:read"
    token = await trial_gateway.components.tokens.verify_token(narrow.json()["access_token"])
    assert token is not None and token.scopes == ["trial:read"]
    rotated = await _token(
        trial_gateway,
        {"grant_type": "refresh_token", "refresh_token": narrow.json()["refresh_token"]},
    )
    assert rotated.json()["scope"] == "gateway trial:read"
    token = await trial_gateway.components.tokens.verify_token(rotated.json()["access_token"])
    assert token is not None and token.scopes == ["gateway", "trial:read"]


@pytest.mark.parametrize("stage", ["exchange", "refresh", "access"])
async def test_t004_removed_scope_invalidates_outstanding_grants(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    components = trial_gateway.components
    client = components.clients.get(trial_gateway.platform_client.client_id)
    assert client is not None
    code, verifier = await _authorize(trial_gateway, scope="gateway")
    issued = None
    if stage != "exchange":
        issued = await _exchange(trial_gateway, code, verifier=verifier)
        assert issued.status_code == 200
        assert await components.tokens.verify_token(issued.json()["access_token"]) is not None

    # The trial registry has no update endpoint. Keep the same keys and outstanding grants.
    narrowed = ClientRepository([client.model_copy(update={"allowed_scopes": frozenset()})])
    monkeypatch.setattr(components.clients, "get", narrowed.get)
    if issued is None:
        assert stage == "exchange"
        response = await _exchange(trial_gateway, code, verifier=verifier)
    elif stage == "access":
        accepted = await components.tokens.verify_token(issued.json()["access_token"]) is not None
        assert not accepted
        return
    else:
        assert stage == "refresh"
        response = await _token(
            trial_gateway,
            {"grant_type": "refresh_token", "refresh_token": issued.json()["refresh_token"]},
        )

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_scope"


async def test_t004_code_with_a_wrong_verifier_is_refused(trial_gateway: TrialGateway) -> None:
    code, _ = await _authorize(trial_gateway)

    response = await _exchange(trial_gateway, code, verifier="x" * 64)

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


async def test_t004_code_expires_at_its_deadline(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = time.time()
    clock = SimpleNamespace(time=lambda: now)
    monkeypatch.setattr(authorization_service, "time", clock)
    monkeypatch.setattr(authorization_code_repository, "time", clock)
    code, verifier = await _authorize(trial_gateway)
    now += trial_gateway.components.settings.authorization_code_ttl_seconds
    response = await _exchange(trial_gateway, code, verifier=verifier)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"


@pytest.mark.parametrize(
    ("other_grant", "expected_error"),
    [("authorization_code", "invalid_grant"), ("client_credentials", "unauthorized_client")],
)
async def test_t004_a_different_client_cannot_consume_the_approved_code(
    trial_gateway: TrialGateway,
    monkeypatch: pytest.MonkeyPatch,
    other_grant: str,
    expected_error: str,
) -> None:
    client = trial_gateway.components.clients.get(trial_gateway.platform_client.client_id)
    assert client is not None
    other_id = secrets.token_urlsafe(16)
    secret = secrets.token_urlsafe(32)
    other = client.model_copy(
        update={
            "client_id": other_id,
            "secret_sha256": hashlib.sha256(secret.encode()).hexdigest(),
            "grant": other_grant,
        }
    )
    monkeypatch.setattr(
        trial_gateway.components.clients, "get", ClientRepository([client, other]).get
    )
    code, verifier = await _authorize(trial_gateway)
    async with httpx2.AsyncClient() as http:
        refused = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "code_verifier": verifier,
                "redirect_uri": trial_gateway.platform_client.redirect_uri,
            },
            auth=(other_id, secret),
        )
    assert refused.status_code == 400
    assert refused.json()["error"] == expected_error
    allowed = await _exchange(trial_gateway, code, verifier=verifier)
    assert allowed.status_code == 200
    assert await _usable(trial_gateway, allowed.json()["access_token"])


async def test_t004_a_failed_verifier_consumes_the_owning_clients_code(
    trial_gateway: TrialGateway,
) -> None:
    code, verifier = await _authorize(trial_gateway)
    first = await _exchange(trial_gateway, code, verifier=secrets.token_urlsafe(48))
    second = await _exchange(trial_gateway, code, verifier=verifier)
    assert first.status_code == second.status_code == 400
    assert first.json()["error"] == second.json()["error"] == "invalid_grant"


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


async def _new_grant(gateway: TrialGateway) -> dict[str, str]:
    code, verifier = await _authorize(gateway, scope="gateway")
    granted = await _exchange(gateway, code, verifier=verifier)
    assert granted.status_code == 200
    return granted.json()


async def _refresh(gateway: TrialGateway, token: str) -> httpx2.Response:
    return await _token(gateway, {"grant_type": "refresh_token", "refresh_token": token})


async def _usable(gateway: TrialGateway, token: str) -> bool:
    return await gateway.components.tokens.verify_token(token) is not None


@pytest.mark.parametrize("generation", [0, 1])
@pytest.mark.parametrize("repeated_targets", [False, True])
async def test_t004_reuse_revokes_only_the_entire_affected_family(
    trial_gateway: TrialGateway, generation: int, repeated_targets: bool
) -> None:
    other = await _new_grant(trial_gateway)
    framework = trial_gateway.framework_client
    async with httpx2.AsyncClient() as http:
        standalone = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={"grant_type": "client_credentials"},
            auth=(framework.client_id, framework.client_secret),
        )
    family = [await _new_grant(trial_gateway)]
    for _ in range(2):
        rotated = await _refresh(trial_gateway, family[-1]["refresh_token"])
        assert rotated.status_code == 200
        family.append(rotated.json())
    for issued in family:
        assert await _usable(trial_gateway, issued["access_token"])

    spent = family[generation]["refresh_token"]
    if repeated_targets:
        client = trial_gateway.platform_client
        async with httpx2.AsyncClient() as http:
            replay = await http.post(
                f"{trial_gateway.url}/oauth/token",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": spent,
                    "resource": [trial_gateway.url] * 2,
                },
                auth=(client.client_id, client.client_secret),
            )
    else:
        replay = await _refresh(trial_gateway, spent)
    assert replay.status_code == 400
    assert replay.json()["error"] == "invalid_grant"
    for issued in family:
        assert not await _usable(trial_gateway, issued["access_token"])
    refused = await _refresh(trial_gateway, family[-1]["refresh_token"])
    assert refused.status_code == 400
    assert refused.json()["error"] == "invalid_grant"
    assert "Restart authorization" in refused.json()["error_description"]
    assert await _usable(trial_gateway, other["access_token"])
    assert (await _refresh(trial_gateway, other["refresh_token"])).status_code == 200
    assert await _usable(trial_gateway, standalone.json()["access_token"])


@pytest.mark.parametrize("after_deadline", ["refresh", "reuse", "cleanup"])
async def test_t004_family_deadline_does_not_slide_and_reuse_survives_it(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch, after_deadline: str
) -> None:
    # Advance only the refresh store and issuer. The most recent access token remains live.
    now = time.time()
    clock = SimpleNamespace(time=lambda: now)
    monkeypatch.setattr(authorization_service, "time", clock)
    monkeypatch.setattr(refresh_token_repository, "time", clock)
    settings = trial_gateway.components.settings
    initial = await _new_grant(trial_gateway)
    now += settings.refresh_token_ttl_seconds - 1
    rotated = await _refresh(trial_gateway, initial["refresh_token"])
    assert rotated.status_code == 200
    now += 1
    access = rotated.json()["access_token"]
    assert await _usable(trial_gateway, access)
    if after_deadline == "refresh":
        late = await _refresh(trial_gateway, rotated.json()["refresh_token"])
        assert late.status_code == 400
        assert late.json()["error"] == "invalid_grant"
    elif after_deadline == "reuse":
        replayed = await _refresh(trial_gateway, initial["refresh_token"])
        assert replayed.status_code == 400
        assert not await _usable(trial_gateway, access)
    else:
        now += settings.access_token_ttl_seconds
        assert not await _usable(trial_gateway, access)


@pytest.mark.parametrize("repeated_targets", [False, True])
async def test_t004_wrong_client_cannot_consume_or_revoke_the_grant(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch, repeated_targets: bool
) -> None:
    original = await _new_grant(trial_gateway)
    clients = trial_gateway.components.clients
    client = clients.get(trial_gateway.platform_client.client_id)
    assert client is not None
    other_id = secrets.token_urlsafe(16)
    secret = secrets.token_urlsafe(32)
    other = client.model_copy(
        update={"client_id": other_id, "secret_sha256": hashlib.sha256(secret.encode()).hexdigest()}
    )
    monkeypatch.setattr(clients, "get", ClientRepository([client, other]).get)
    async with httpx2.AsyncClient() as http:
        form = {
            "grant_type": "refresh_token",
            "refresh_token": original["refresh_token"],
            **({"resource": [trial_gateway.url] * 2} if repeated_targets else {}),
        }
        url = f"{trial_gateway.url}/oauth/token"
        refused = await http.post(url, data=form, auth=(other_id, secret))
        assert refused.status_code == 400
        assert refused.json()["error"] == "invalid_grant"
        rotated = await _refresh(trial_gateway, original["refresh_token"])
        assert rotated.status_code == 200
        again = await http.post(url, data=form, auth=(other_id, secret))
        assert again.status_code == 400
        assert again.json()["error"] == "invalid_grant"
    assert await _usable(trial_gateway, rotated.json()["access_token"])
    assert (await _refresh(trial_gateway, rotated.json()["refresh_token"])).status_code == 200


async def test_t004_concurrent_refresh_cannot_restore_a_revoked_family(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    initial = await _new_grant(trial_gateway)
    client = trial_gateway.platform_client
    components = trial_gateway.components
    entered, resume = Event(), Event()
    issue = components.tokens.issue_access_token

    def pause_issuance(*args, **kwargs):
        entered.set()
        assert resume.wait(10)
        return issue(*args, **kwargs)

    monkeypatch.setattr(components.tokens, "issue_access_token", pause_issuance)
    form = {"grant_type": "refresh_token", "refresh_token": initial["refresh_token"]}
    credentials = ClientCredentials(client.client_id, client.client_secret)
    with ThreadPoolExecutor(max_workers=1) as pool:
        in_flight = pool.submit(components.authorization.token, form, credentials)
        try:
            assert entered.wait(10)
            replayed = await _refresh(trial_gateway, initial["refresh_token"])
            assert replayed.status_code == 400
        finally:
            resume.set()
        assert not await _usable(trial_gateway, initial["access_token"])
        try:
            result = in_flight.result(timeout=10)
        except OAuthError as error:
            assert error.error == "invalid_grant"
        else:
            assert not await _usable(trial_gateway, result["access_token"])
            assert (await _refresh(trial_gateway, result["refresh_token"])).status_code == 400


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


@pytest.mark.parametrize(
    "target",
    [
        "http://127.0.0.1:invalid",
        "http://[",
        "http://127.0.0.1:65536",
        "{gateway}#",
        "{gateway}#section",
        " {gateway}",
        "http://user@{authority}",
        "http://{authority}\r\n",
    ],
)
async def test_t004_invalid_resource_is_rejected_at_both_endpoints(
    trial_gateway: TrialGateway, target: str
) -> None:
    resource = target.format(
        gateway=trial_gateway.url, authority=urlsplit(trial_gateway.url).netloc
    )
    await _assert_resource_refused(trial_gateway, [resource])


@pytest.mark.parametrize(
    "targets", [("other", "gateway"), ("gateway", "other"), ("gateway", "gateway")]
)
async def test_t004_single_audience_does_not_discard_extra_resources(
    trial_gateway: TrialGateway, targets: tuple[str, str]
) -> None:
    resources = [
        trial_gateway.url if value == "gateway" else "https://other.invalid" for value in targets
    ]
    await _assert_resource_refused(trial_gateway, resources)


@pytest.mark.parametrize("registered", [False, True])
async def test_t004_repeated_resources_still_require_a_registered_authenticated_client(
    trial_gateway: TrialGateway, registered: bool
) -> None:
    client_id = (
        trial_gateway.framework_client.client_id if registered else secrets.token_urlsafe(16)
    )
    async with httpx2.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={"grant_type": "client_credentials", "resource": [trial_gateway.url] * 2},
            auth=(client_id, secrets.token_urlsafe(32)),
        )
    assert result.status_code == 401
    assert result.json()["error"] == "invalid_client"
    if not registered:
        listed = trial_gateway.components.unregistered_callers.list()
        assert any(entry.presented_client_id == client_id for entry in listed)


@pytest.mark.parametrize("target", [None, "", "{gateway}/"])
async def test_t004_omitted_and_equivalent_resources_keep_the_gateway_audience(
    trial_gateway: TrialGateway, target: str | None
) -> None:
    client = trial_gateway.framework_client
    data = {"grant_type": "client_credentials"}
    if target is not None:
        data["resource"] = target.format(gateway=trial_gateway.url)
    async with httpx2.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data=data,
            auth=(client.client_id, client.client_secret),
        )
    assert result.status_code == 200
    token = await trial_gateway.components.tokens.verify_token(result.json()["access_token"])
    assert token is not None and token.resource == trial_gateway.url


async def _assert_resource_refused(trial_gateway: TrialGateway, resources: list[str]) -> None:
    params = _authorization_params(trial_gateway, challenge=secrets.token_urlsafe(32))
    del params["resource"]
    query = [*params.items(), *(("resource", value) for value in resources)]
    client = trial_gateway.framework_client
    async with httpx2.AsyncClient(follow_redirects=False) as http:
        redirect = await http.get(f"{trial_gateway.url}/oauth/authorize?{urlencode(query)}")
        token = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={"grant_type": "client_credentials", "resource": resources},
            auth=(client.client_id, client.client_secret),
        )
    assert redirect.status_code == 302
    response = parse_qs(urlsplit(redirect.headers["location"]).query)
    assert response.get("error") == ["invalid_target"]
    assert response["state"] == [params["state"]]
    issued = "code" in response
    assert not issued
    assert token.status_code == 400
    assert token.json()["error"] == "invalid_target"
    assert "access_token" not in token.json()


@pytest.mark.parametrize("at_refresh", [False, True])
@pytest.mark.parametrize("repeated", [False, True])
async def test_t004_invalid_target_at_exchange_and_refresh(
    trial_gateway: TrialGateway, at_refresh: bool, repeated: bool
) -> None:
    code, verifier = await _authorize(trial_gateway)
    if at_refresh:
        issued = await _exchange(trial_gateway, code, verifier=verifier)
        form = {"grant_type": "refresh_token", "refresh_token": issued.json()["refresh_token"]}
    else:
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": trial_gateway.platform_client.redirect_uri or "",
        }

    client = trial_gateway.platform_client
    resource = [trial_gateway.url] * 2 if repeated else "http://example.invalid:bad"
    async with httpx2.AsyncClient() as http:
        result = await http.post(
            f"{trial_gateway.url}/oauth/token",
            data={**form, "resource": resource},
            auth=(client.client_id, client.client_secret),
        )
    assert result.status_code == 400
    assert result.json()["error"] == "invalid_target"
    assert "access_token" not in result.json()
    assert "refresh_token" not in result.json()

    # Invalid targets still consume the one-use credential, including repeated targets.
    retry = await _token(trial_gateway, form)
    assert retry.status_code == 400
    assert retry.json()["error"] == "invalid_grant"


@pytest.mark.parametrize("challenge", ["x" * 42, "x" * 44, "x" * 42 + "=", "é" * 43, "x" * 43])
async def test_t004_invalid_s256_challenge_gets_no_code(
    trial_gateway: TrialGateway, challenge: str
) -> None:
    params = _authorization_params(trial_gateway, challenge=challenge)
    async with httpx2.AsyncClient(follow_redirects=False) as http:
        response = await http.get(f"{trial_gateway.url}/oauth/authorize?{urlencode(params)}")
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query.get("error") == ["invalid_request"]
    assert query["state"] == [params["state"]]
    issued = "code" in query
    assert not issued


@pytest.mark.parametrize("length", [43, 128])
async def test_t004_unreserved_pkce_verifier_at_boundaries(
    trial_gateway: TrialGateway, length: int
) -> None:
    verifier = secrets.token_urlsafe(100)[: length - 4] + "-._~"
    code, _ = await _authorize(trial_gateway, verifier=verifier)
    response = await _exchange(trial_gateway, code, verifier=verifier)
    assert response.status_code == 200


@pytest.mark.parametrize("suffix", [" ", "+", "?"])
async def test_t004_rejects_an_invalid_verifier_even_when_the_digest_matches(
    trial_gateway: TrialGateway, suffix: str
) -> None:
    verifier = secrets.token_urlsafe(48) + suffix
    code, _ = await _authorize(trial_gateway, verifier=verifier)
    response = await _exchange(trial_gateway, code, verifier=verifier)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_grant"
    assert "access_token" not in response.json()


async def _authorize(
    trial_gateway: TrialGateway, *, scope: str | None = None, verifier: str | None = None
) -> tuple[str, str]:
    verifier = verifier or secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    )
    params = _authorization_params(trial_gateway, challenge=challenge)
    if scope is not None:
        params["scope"] = scope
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


async def _exchange(
    trial_gateway: TrialGateway, code: str, *, verifier: str, scope: str | None = None
) -> httpx2.Response:
    return await _token(
        trial_gateway,
        {
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            **({"scope": scope} if scope is not None else {}),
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
