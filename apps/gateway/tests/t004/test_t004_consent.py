"""T-004 local lifecycle only. Session and authority are explicit server inputs, not a login."""

from __future__ import annotations

import base64
import hashlib
import secrets
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from urllib.parse import parse_qs, urlsplit

import pytest

from app.models.auth.registered_client import RegisteredClient
from app.repositories import pending_consent_repository
from app.repositories.authorization_code_repository import AuthorizationCodeRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.unregistered_caller_repository import UnregisteredCallerRepository
from app.services.authorization_service import (
    AuthorizationRequest,
    AuthorizationService,
    ClientCredentials,
    OAuthError,
)
from app.services.consent_service import ConsentPolicy, ConsentSession
from app.services.signing_key import SigningKey
from app.services.token_service import TokenService

LOCAL = "127.0.0.1"
RESOURCE = f"http://{LOCAL}:8100"
HOSTS = {"peer_host": LOCAL, "listener_host": LOCAL}


class Trial:
    def __init__(self) -> None:
        secret = secrets.token_urlsafe(32)
        self.client = RegisteredClient(
            client_id="local-consent",
            organization_id="org-a",
            agent_id="agent-a",
            contract_version="1",
            grant="authorization_code",
            secret_sha256=hashlib.sha256(secret.encode()).hexdigest(),
            redirect_uris=(f"http://{LOCAL}:9300/finish",),
            allowed_scopes=frozenset({"read", "list"}),
        )
        self.credentials = ClientCredentials(self.client.client_id, secret)
        self.clients = ClientRepository([self.client])
        self.verifier = secrets.token_urlsafe(32)
        digest = hashlib.sha256(self.verifier.encode()).digest()
        self.params = {
            "client_id": self.client.client_id,
            "redirect_uri": self.client.redirect_uris[0],
            "response_type": "code",
            "state": secrets.token_urlsafe(16),
            "resource": RESOURCE,
            "scope": "read",
            "code_challenge": base64.urlsafe_b64encode(digest).decode().rstrip("="),
            "code_challenge_method": "S256",
        }
        self.person = ConsentSession("person-a", "org-a", secrets.token_urlsafe(24))
        self.current: ConsentSession | None = self.person
        self.authorized = True
        self.policy = ConsentPolicy(lambda: self.current, self.can_decide)
        self.service = self.build(self.policy)

    def can_decide(self, actor: ConsentSession, request: AuthorizationRequest) -> bool:
        return (
            self.authorized
            and actor.person_id == self.person.person_id
            and request.agent_id == self.client.agent_id
            and request.contract_version == self.client.contract_version
        )

    def build(self, policy: ConsentPolicy | None) -> AuthorizationService:
        refresh = RefreshTokenRepository(access_ttl_seconds=900)
        self.tokens = TokenService(
            signing_key=SigningKey(),
            clients=self.clients,
            refresh_tokens=refresh,
            issuer=f"{RESOURCE}/oauth",
            gateway_resource=RESOURCE,
            ttl_seconds=900,
        )
        return AuthorizationService(
            clients=self.clients,
            codes=AuthorizationCodeRepository(),
            refresh_tokens=refresh,
            unregistered_callers=UnregisteredCallerRepository(),
            tokens=self.tokens,
            code_ttl_seconds=60,
            refresh_ttl_seconds=3600,
            consent_policy=policy,
        )

    def exchange(self, code: str) -> dict:
        return self.service.token(
            {
                "grant_type": "authorization_code",
                "code": code,
                "code_verifier": self.verifier,
                "redirect_uri": self.client.redirect_uris[0],
                "resource": RESOURCE,
            },
            self.credentials,
        )


@pytest.fixture
def trial() -> Trial:
    return Trial()


@pytest.mark.anyio
async def test_one_decision_grants_only_the_reviewed_request(trial: Trial) -> None:
    service = trial.service
    state = trial.params["state"]
    prompt = service.begin_consent(trial.params, **HOSTS)
    assert prompt.person_id == trial.person.person_id
    assert prompt.organization_id == trial.client.organization_id
    assert prompt.client_id == trial.client.client_id
    assert prompt.agent_id == trial.client.agent_id
    assert prompt.contract_version == trial.client.contract_version
    assert prompt.redirect_uri == trial.client.redirect_uris[0]
    assert prompt.resource == RESOURCE and prompt.scopes == ("read",)
    assert prompt.handle != state
    assert prompt.handle not in repr(prompt)
    assert trial.person.session_id not in repr(trial.person)
    trial.params.update(scope="list", state="other", redirect_uri="https://invalid.invalid")
    location = service.decide_consent(prompt.handle, approved=True)
    assert location.split("?")[0] == trial.client.redirect_uris[0]
    query = parse_qs(urlsplit(location).query)
    assert query["state"] == [state]
    assert query["iss"] == [f"{RESOURCE}/oauth"]
    with pytest.raises(OAuthError):
        service.decide_consent(prompt.handle, approved=True)
    result = trial.exchange(query["code"][0])
    assert result["scope"] == "read"
    token = await trial.tokens.verify_token(result["access_token"])
    assert token is not None and token.scopes == ["read"]
    assert token.claims["org"] == trial.client.organization_id
    assert token.claims["agent"] == trial.client.agent_id
    with pytest.raises(OAuthError):
        trial.exchange(query["code"][0])


def test_default_and_immediate_paths_stay_closed_without_an_approval(trial: Trial) -> None:
    for service in (trial.service, trial.build(None)):
        location = service.authorize(trial.params, **HOSTS)
        assert parse_qs(urlsplit(location).query)["error"] == ["access_denied"]
    default = trial.build(None)
    assert not default.supports_authorization_code
    with pytest.raises(OAuthError):
        default.begin_consent(trial.params, **HOSTS)
    with pytest.raises(OAuthError):
        default.decide_consent("unknown", approved=True)


@pytest.mark.parametrize(
    "field", ["client_id", "redirect_uri", "resource", "code_challenge", "scope"]
)
def test_pending_consent_uses_the_same_request_checks(trial: Trial, field: str) -> None:
    with pytest.raises(OAuthError):
        trial.service.begin_consent({**trial.params, field: "invalid"}, **HOSTS)


@pytest.mark.parametrize("host", ["peer_host", "listener_host"])
def test_local_trial_requires_both_loopback_addresses(trial: Trial, host: str) -> None:
    with pytest.raises(OAuthError):
        trial.service.begin_consent(trial.params, **{**HOSTS, host: "192.0.2.1"})


@pytest.mark.parametrize(
    "change", ["absent", "organization_id", "person_id", "session_id", "revoked"]
)
def test_a_decision_needs_the_same_live_session_and_current_authority(
    trial: Trial, change: str
) -> None:
    prompt = trial.service.begin_consent(trial.params, **HOSTS)
    if change == "absent":
        trial.current = None
    elif change == "revoked":
        trial.authorized = False
    else:
        trial.current = replace(trial.person, **{change: "different"})
    if change != "session_id":
        with pytest.raises(OAuthError):
            trial.service.begin_consent(trial.params, **HOSTS)
    with pytest.raises(OAuthError):
        trial.service.decide_consent(prompt.handle, approved=True)
    trial.current = trial.person
    trial.authorized = True
    with pytest.raises(OAuthError):
        trial.service.decide_consent(prompt.handle, approved=True)


@pytest.mark.parametrize("field", ["organization_id", "agent_id", "contract_version"])
def test_a_registration_change_invalidates_the_decision(
    trial: Trial, field: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    prompt = trial.service.begin_consent(trial.params, **HOSTS)
    replacement = trial.client.model_copy(update={field: "different"})
    monkeypatch.setattr(trial.clients, "get", lambda _: replacement)
    with pytest.raises(OAuthError):
        trial.service.decide_consent(prompt.handle, approved=True)


def test_refusal_cannot_be_replayed_as_approval(trial: Trial) -> None:
    prompt = trial.service.begin_consent(trial.params, **HOSTS)
    location = trial.service.decide_consent(prompt.handle, approved=False)
    query = parse_qs(urlsplit(location).query)
    assert query["error"] == ["access_denied"] and "code" not in query
    assert query["state"] == [trial.params["state"]]
    with pytest.raises(OAuthError):
        trial.service.decide_consent(prompt.handle, approved=True)


def test_two_requests_and_their_decisions_are_independent(trial: Trial) -> None:
    first = trial.service.begin_consent(trial.params, **HOSTS)
    second = trial.service.begin_consent(trial.params, **HOSTS)
    assert first.handle != second.handle
    trial.service.decide_consent(first.handle, approved=False)

    def decide(_: int) -> bool:
        try:
            location = trial.service.decide_consent(second.handle, approved=True)
        except OAuthError:
            return False
        return "code" in parse_qs(urlsplit(location).query)

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(decide, range(16))) == 1


@pytest.mark.parametrize(
    "uri",
    [
        "https://outside.invalid/finish",
        "https://127.0.0.1.example/finish",
        "ftp://127.0.0.1/finish",
        "http://name@127.0.0.1/finish",
        "http://127.0.0.1:bad/finish",
        "http://127.0.0.1/finish#fragment",
        "/finish",
    ],
)
def test_a_registered_callback_still_has_to_be_local_and_valid(trial: Trial, uri: str) -> None:
    registered = trial.client.model_copy(
        update={"client_id": "different-client", "redirect_uris": (uri,)}
    )
    trial.clients.add(registered)
    params = {**trial.params, "client_id": registered.client_id, "redirect_uri": uri}
    with pytest.raises(OAuthError):
        trial.service.begin_consent(params, **HOSTS)


def test_the_pending_limit_and_exact_deadline_use_the_server_clock(
    trial: Trial, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = 100.0
    monkeypatch.setattr(pending_consent_repository, "monotonic", lambda: now)
    offers = [trial.service.begin_consent(trial.params, **HOSTS) for _ in range(128)]
    with pytest.raises(OAuthError):
        trial.service.begin_consent(trial.params, **HOSTS)
    now += 59
    trial.service.decide_consent(offers[0].handle, approved=False)
    recent = trial.service.begin_consent(trial.params, **HOSTS)
    now += 1
    with pytest.raises(OAuthError):
        trial.service.decide_consent(offers[1].handle, approved=True)
    trial.service.begin_consent(trial.params, **HOSTS)
    assert "code" in parse_qs(
        urlsplit(trial.service.decide_consent(recent.handle, approved=True)).query
    )


def test_a_request_that_expires_during_the_policy_lookup_cannot_issue(
    trial: Trial, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = 100.0
    monkeypatch.setattr(pending_consent_repository, "monotonic", lambda: now)

    def verify() -> ConsentSession:
        nonlocal now
        now += 60
        return trial.person

    service = trial.build(ConsentPolicy(verify, trial.can_decide))
    prompt = service.begin_consent(trial.params, **HOSTS)
    with pytest.raises(OAuthError):
        service.decide_consent(prompt.handle, approved=True)


@pytest.mark.parametrize("lookup", ["session", "authority"])
def test_failed_lookup_consumes_the_decision_and_keeps_details_private(
    trial: Trial, caplog: pytest.LogCaptureFixture, lookup: str
) -> None:
    fail = False
    detail = secrets.token_urlsafe(24)

    def session() -> ConsentSession:
        if fail and lookup == "session":
            raise RuntimeError(detail)
        return trial.person

    def authority(actor: ConsentSession, request: AuthorizationRequest) -> bool:
        if fail and lookup == "authority":
            raise RuntimeError(detail)
        return trial.can_decide(actor, request)

    service = trial.build(ConsentPolicy(session, authority))
    prompt = service.begin_consent(trial.params, **HOSTS)
    fail = True
    with pytest.raises(OAuthError) as error:
        service.decide_consent(prompt.handle, approved=True)
    with pytest.raises(OAuthError):
        service.begin_consent(trial.params, **HOSTS)
    fail = False
    with pytest.raises(OAuthError):
        service.decide_consent(prompt.handle, approved=True)
    assert detail not in str(error.value)
    for value in (detail, prompt.handle, trial.params["state"], trial.person.session_id):
        assert value not in caplog.text


@pytest.mark.parametrize("key", ["person_id", "session_id", "organization_id"])
def test_a_blank_identity_is_never_an_authorization(trial: Trial, key: str) -> None:
    trial.current = replace(trial.person, **{key: " "})
    with pytest.raises(OAuthError):
        trial.service.begin_consent(trial.params, **HOSTS)


def test_oauth_state_cannot_stand_in_for_the_server_handle(trial: Trial) -> None:
    prompt = trial.service.begin_consent(trial.params, **HOSTS)
    with pytest.raises(OAuthError):
        trial.service.decide_consent(trial.params["state"], approved=True)
    result = trial.service.decide_consent(prompt.handle, approved=False)
    assert "code" not in parse_qs(urlsplit(result).query)


@pytest.mark.parametrize(
    "param",
    ["code=x", "state=", "iss", "error=x", "error_uri=x", "error_description=x", "%63ode=x"],
)
def test_a_registered_callback_cannot_supply_an_authorization_response(
    trial: Trial, param: str
) -> None:
    uri = f"{trial.client.redirect_uris[0]}?platform=local&{param}"
    registered = trial.client.model_copy(
        update={"client_id": "response-collision", "redirect_uris": (uri,)}
    )
    trial.clients.add(registered)
    params = {**trial.params, "client_id": registered.client_id, "redirect_uri": uri}
    with pytest.raises(OAuthError, match="redirect"):
        trial.service.begin_consent(params, **HOSTS)
    with pytest.raises(OAuthError, match="redirect"):
        trial.service.authorize(params, **HOSTS)


@pytest.mark.parametrize("approved", [True, False])
def test_the_callback_keeps_unrelated_registered_parameters(trial: Trial, approved: bool) -> None:
    uri = trial.client.redirect_uris[0] + "?platform=one%20two&path=a%26b"
    registered = trial.client.model_copy(
        update={"client_id": "platform-with-query", "redirect_uris": (uri,)}
    )
    trial.clients.add(registered)
    params = {**trial.params, "client_id": registered.client_id, "redirect_uri": uri}
    prompt = trial.service.begin_consent(params, **HOSTS)
    location = trial.service.decide_consent(prompt.handle, approved=approved)
    assert location.startswith(uri + "&")
    query = parse_qs(urlsplit(location).query)
    assert query["state"] == [params["state"]]
    assert ("code" in query) is approved
    assert ("error" in query) is not approved
