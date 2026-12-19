"""Bounded one-use consent requests for the local T-004 experiment."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass, field
from threading import Lock
from time import monotonic
from uuid import uuid4

from app.models.auth.authorization_request import AuthorizationRequest, ConsentSession
from app.models.auth.registered_client import RegisteredClient

_MAX_PENDING = 128
_LIFETIME_SECONDS = 60


@dataclass(frozen=True, repr=False)
class PendingConsent:
    request: AuthorizationRequest
    session: ConsentSession
    registration: RegisteredClient
    deadline: float
    request_id: str = field(default_factory=lambda: uuid4().hex)

    def expired(self) -> bool:
        return monotonic() >= self.deadline


class PendingConsentRepository:
    """One process. A decision consumes its handle before checking authority again."""

    def __init__(self) -> None:
        self._entries: dict[bytes, PendingConsent] = {}
        self._lock = Lock()

    def add(
        self, request: AuthorizationRequest, session: ConsentSession, registration: RegisteredClient
    ) -> str | None:
        handle = secrets.token_urlsafe(32)
        digest = hashlib.sha256(handle.encode()).digest()
        with self._lock:
            self._prune()
            if len(self._entries) >= _MAX_PENDING or digest in self._entries:
                return None
            self._entries[digest] = PendingConsent(
                request, session, registration, monotonic() + _LIFETIME_SECONDS
            )
        return handle

    def take(self, handle: str) -> PendingConsent | None:
        digest = hashlib.sha256(handle.encode()).digest()
        with self._lock:
            self._prune()
            return self._entries.pop(digest, None)

    def _prune(self) -> None:
        for key in [key for key, entry in self._entries.items() if entry.expired()]:
            del self._entries[key]
