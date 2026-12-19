"""T-004 consent lifecycle. No browser route or default authorization policy."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from app.models.auth.authorization_request import AuthorizationRequest, ConsentSession
from app.models.auth.registered_client import RegisteredClient
from app.repositories.client_repository import ClientRepository
from app.repositories.pending_consent_repository import PendingConsentRepository
from app.utilities.resource_url import canonical_resource


@dataclass(frozen=True)
class ConsentPolicy:
    """Both lookups belong to the server and must run for each request and decision."""

    current_session: Callable[[], ConsentSession | None]
    may_authorize: Callable[[ConsentSession, AuthorizationRequest], bool]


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

    def take(self, handle: str) -> AuthorizationRequest | None:
        """Recheck the live session and exact registration before a redirect or code."""
        pending = self._pending.take(handle)
        if pending is None:
            return None
        request = pending.request
        if (
            self._authorized_session(request) != pending.session
            or self._clients.get(request.client_id) != pending.registration
            or pending.expired()
        ):
            return None
        return request
