"""T-004 gateway process. Keep the one-use handle and all grant credentials here."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import secrets
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

from tests.t004.consent_journal import ConsentJournal

from app.models.auth.registered_client import RegisteredClient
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
CALLBACK = f"http://{LOCAL}:9300/finish"


def current_session() -> ConsentSession | None:
    print("session", flush=True)
    ids = json.loads(input())
    if ids is None:
        return None
    person, org, session = ids
    return ConsentSession(str(UUID(person)), str(UUID(org)), str(UUID(session)))


class MemberTrial:
    def __init__(self, path: Path, organization: str, person: str) -> None:
        self.person = person
        self.permitted = True
        secret = secrets.token_urlsafe(32)
        self.client = RegisteredClient(
            client_id=str(uuid4()),
            organization_id=organization,
            agent_id=str(uuid4()),
            contract_version="1",
            grant="authorization_code",
            secret_sha256=hashlib.sha256(secret.encode()).hexdigest(),
            redirect_uris=(CALLBACK,),
            allowed_scopes=frozenset({"read", "list"}),
        )
        self.other = self.client.model_copy(update={"client_id": str(uuid4())})
        self.credentials = ClientCredentials(self.client.client_id, secret)
        clients = ClientRepository([self.client, self.other])
        refresh = RefreshTokenRepository(access_ttl_seconds=900)
        self.tokens = TokenService(
            signing_key=SigningKey(),
            clients=clients,
            refresh_tokens=refresh,
            issuer=f"{RESOURCE}/oauth",
            gateway_resource=RESOURCE,
            ttl_seconds=900,
        )
        self.service = AuthorizationService(
            clients=clients,
            codes=AuthorizationCodeRepository(),
            refresh_tokens=refresh,
            unregistered_callers=UnregisteredCallerRepository(),
            tokens=self.tokens,
            code_ttl_seconds=60,
            refresh_ttl_seconds=3600,
            consent_policy=ConsentPolicy(
                current_session, self.may_authorize, ConsentJournal(path).append
            ),
        )

    def may_authorize(self, actor: ConsentSession, request: AuthorizationRequest) -> bool:
        # A single explicit test permission. No role grants consent in this trial.
        return (
            self.permitted
            and actor.person_id == self.person
            and actor.organization_id == request.organization_id == self.client.organization_id
            and request.client_id == self.client.client_id
            and request.agent_id == self.client.agent_id
            and request.contract_version == self.client.contract_version
            and request.resource == RESOURCE
            and request.scopes == ("read",)
        )

    def begin(self, command: str) -> str:
        verifier = secrets.token_urlsafe(32)
        digest = hashlib.sha256(verifier.encode()).digest()
        state = secrets.token_urlsafe(16)
        prompt = self.service.begin_consent(
            {
                "client_id": self.other.client_id
                if command == "other_client"
                else self.client.client_id,
                "redirect_uri": CALLBACK,
                "response_type": "code",
                "state": state,
                "resource": RESOURCE,
                "scope": "read list" if command == "wider_scope" else "read",
                "code_challenge": base64.urlsafe_b64encode(digest).decode().rstrip("="),
                "code_challenge_method": "S256",
            },
            peer_host=LOCAL,
            listener_host=LOCAL,
        )
        assert prompt.person_id == self.person
        assert prompt.organization_id == self.client.organization_id
        assert prompt.client_id == self.client.client_id
        assert prompt.agent_id == self.client.agent_id
        assert prompt.contract_version == self.client.contract_version
        assert prompt.resource == RESOURCE and prompt.scopes == ("read",)
        assert prompt.redirect_uri == CALLBACK
        self.handle, self.state, self.verifier = prompt.handle, state, verifier
        return "prompt"

    def decide(self, approved: bool) -> str:
        location = self.service.decide_consent(self.handle, approved=approved)
        assert location.split("?")[0] == CALLBACK
        query = parse_qs(urlsplit(location).query)
        assert query["state"] == [self.state] and query["iss"] == [f"{RESOURCE}/oauth"]
        if not approved:
            assert query["error"] == ["access_denied"] and "code" not in query
            return "refused"
        assert "error" not in query
        (code,) = query["code"]
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": self.verifier,
            "redirect_uri": CALLBACK,
            "resource": RESOURCE,
        }
        result = self.service.token(form, self.credentials)
        token = asyncio.run(self.tokens.verify_token(result["access_token"]))
        assert token is not None and token.scopes == ["read"] and token.resource == RESOURCE
        assert token.client_id == self.client.client_id
        assert token.claims["org"] == self.client.organization_id
        assert token.claims["agent"] == self.client.agent_id
        assert token.claims["contract_version"] == self.client.contract_version
        try:
            self.service.token(form, self.credentials)
        except OAuthError as error:
            assert error.error == "invalid_grant"
            return "verified"
        raise AssertionError("The code was accepted twice")

    def run(self, command: str) -> str:
        if command == "revoke":
            self.permitted = False
            return "revoked"
        try:
            if command in {"approve", "refuse"}:
                return self.decide(approved=command == "approve")
            if command in {"begin", "other_client", "wider_scope"}:
                return self.begin(command)
        except OAuthError as error:
            if error.error == "access_denied":
                return "blocked"
            raise
        raise ValueError("Unknown trial command")


if __name__ == "__main__":
    trial = MemberTrial(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
    for line in sys.stdin:
        print(trial.run(line.strip()), flush=True)
