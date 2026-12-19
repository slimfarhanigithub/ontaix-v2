"""One-use refresh tokens indexed by digest for the lifetime of their authorization grant."""

from __future__ import annotations

import hashlib
import heapq
import secrets
import time
from dataclasses import dataclass, field
from threading import Lock


@dataclass(frozen=True)
class RefreshGrant:
    """One code exchange and all its rotations share the same scopes and deadline."""

    client_id: str
    resource: str
    scopes: tuple[str, ...]
    expires_at: float
    family_id: str = field(default_factory=lambda: secrets.token_urlsafe(24))


class RefreshTokenRepository:
    """The current digest per family and every spent digest that can still signal reuse.

    An entry with no current digest is between consumption and replacement. A missing
    entry means that even an in-flight rotation must fail. All operations are local
    to one gateway process.
    """

    def __init__(self, *, access_ttl_seconds: int) -> None:
        self._access_ttl_seconds = access_ttl_seconds
        self._tokens: dict[str, RefreshGrant] = {}
        self._current: dict[str, str | None] = {}
        self._expiry: list[tuple[float, str]] = []
        self._lock = Lock()

    def issue(self, grant: RefreshGrant, *, rotating: bool) -> str | None:
        """Register a fresh token, checking for a concurrent revocation before rotation."""
        with self._lock:
            now = self._prune()
            family = grant.family_id
            if grant.expires_at <= now:
                return None
            if rotating and (family not in self._current or self._current[family] is not None):
                return None
            token = secrets.token_urlsafe(32)
            digest = _digest(token)
            self._tokens[digest] = grant
            self._current[family] = digest
            heapq.heappush(self._expiry, (grant.expires_at + self._access_ttl_seconds, digest))
            return token

    def take(self, token: str, *, client_id: str) -> RefreshGrant | None:
        """Consume the token once. Reuse by its authenticated owner closes the whole grant."""
        digest = _digest(token)
        with self._lock:
            now = self._prune()
            grant = self._tokens.get(digest)
            if grant is None or grant.client_id != client_id:
                return None
            if self._current.get(grant.family_id) != digest:
                self._current.pop(grant.family_id, None)
                return None
            if grant.expires_at <= now:
                return None
            self._current[grant.family_id] = None
            return grant

    def active(self, family_id: str) -> bool:
        """Access tokens remain usable until their own expiry unless the family is revoked."""
        with self._lock:
            self._prune()
            return family_id in self._current

    def _prune(self) -> float:
        """Discard all digests after the last possible access expiry, under the same lock."""
        now = time.time()
        while self._expiry and self._expiry[0][0] <= now:
            _, digest = heapq.heappop(self._expiry)
            grant = self._tokens.pop(digest)
            self._current.pop(grant.family_id, None)
        return now


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
