"""T-004 consent lifecycle. No browser route or default authorization policy."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import urlsplit

from app.models.auth.authorization_request import AuthorizationRequest, ConsentSession
from app.models.auth.consent_decision import ConsentDecision
from app.models.auth.registered_client import RegisteredClient
from app.repositories.client_repository import ClientRepository
from app.repositories.pending_consent_repository import PendingConsent, PendingConsentRepository
from app.utilities.resource_url import canonical_resource


@dataclass(frozen=True)
class ConsentPolicy:
    """Server-side lookups and a writer returning True only after a new durable commit."""

    current_session: Callable[[], ConsentSession | None]
    may_authorize: Callable[[ConsentSession, AuthorizationRequest], bool]
    record_decision: Callable[[ConsentDecision], bool]


@dataclass(frozen=True)
class ConsentPrompt:
    """The decision identifies the person, the registered agent and the requested access."""

    handle: str = field(repr=False)
    person_id: str
    organization_id: str
    client_id: str
    agent_id: str
    contract_version: str
    redirect_uri: str
    resource: str
    scopes: tuple[str, ...]


class ConsentService:
    def __init__(self, policy: ConsentPolicy, clients: ClientRepository) -> None:
        self._policy = policy
        self._clients = clients
        self._pending = PendingConsentRepository()

    def _authorized_session(self, request: AuthorizationRequest) -> ConsentSession | None:
        try:
            session = self._policy.current_session()
            if (
                not isinstance(session, ConsentSession)
                or not session.person_id.strip()
                or not session.session_id.strip()
                or not session.organization_id.strip()
                or session.organization_id != request.organization_id
                or self._policy.may_authorize(session, request) is not True
            ):
                return None
        except Exception:
            # A failed identity or permission lookup cannot grant access. Its detail is private.
            return None
        return session

    def begin(
        self, request: AuthorizationRequest, registration: RegisteredClient
    ) -> ConsentPrompt | None:
        # Validate without rewriting the exact redirect string bound to the code.
        try:
            callback = urlsplit(canonical_resource(request.redirect_uri))
        except ValueError:
            return None
        if not (
            request.peer_host
            == request.listener_host
            == urlsplit(request.resource).hostname
            == callback.hostname
            == "127.0.0.1"
        ):
            return None
        session = self._authorized_session(request)
        if session is None:
            return None
        handle = self._pending.add(request, session, registration)
        if handle is None:
            return None
        return ConsentPrompt(
            handle=handle,
            person_id=session.person_id,
            organization_id=request.organization_id,
            client_id=request.client_id,
            agent_id=request.agent_id,
            contract_version=request.contract_version,
            redirect_uri=request.redirect_uri,
            resource=request.resource,
            scopes=request.scopes,
        )

    def _still_valid(self, pending: PendingConsent) -> bool:
        request = pending.request
        return (
            self._authorized_session(request) == pending.session
            and self._clients.get(request.client_id) == pending.registration
            and not pending.expired()
        )

    def decide(self, handle: str, *, approved: bool, resource: str) -> AuthorizationRequest | None:
        """Consume once. Only a confirmed commit permits a response to the client."""
        pending = self._pending.take(handle)
        if (
            pending is None
            or (approved is not True and approved is not False)
            or pending.request.resource != resource
            or not self._still_valid(pending)
        ):
            return None
        request = pending.request
        decision = ConsentDecision(
            request_id=pending.request_id,
            decided_at=datetime.now(UTC),
            person_id=pending.session.person_id,
            organization_id=request.organization_id,
            client_id=request.client_id,
            agent_id=request.agent_id,
            contract_version=request.contract_version,
            scopes=request.scopes,
            approved=approved,
        )
        try:
            if self._policy.record_decision(decision) is not True:
                return None
        except Exception:
            # A lost acknowledgement can follow a successful write. Never retry this handle.
            return None
        # The write may have outlasted the session, permission, registration or request.
        return request if self._still_valid(pending) else None
