"""Authorization codes waiting to be exchanged, held in process memory."""

from __future__ import annotations

import hashlib
import heapq
import time
from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class PendingCode:
    """The approval bound to a single registered client and redirect address."""

    client_id: str
    redirect_uri: str
    code_challenge: str
    resource: str
    scopes: tuple[str, ...]
    expires_at: float


class AuthorizationCodeRepository:
    """One-use approvals indexed by digest for a single gateway process."""

    def __init__(self) -> None:
        self._codes: dict[bytes, PendingCode] = {}
        self._expiry: list[tuple[float, bytes]] = []
        self._lock = Lock()

    def add(self, code: str, pending: PendingCode) -> None:
        """Keep the approval until exchange or expiry, whichever comes first."""
        digest = hashlib.sha256(code.encode()).digest()
        with self._lock:
            now = self._prune()
            if pending.expires_at > now:
                self._codes[digest] = pending
                heapq.heappush(self._expiry, (pending.expires_at, digest))

    def take(self, code: str, *, client_id: str) -> PendingCode | None:
        """Only the authenticated owner can consume the approval, even under concurrency."""
        digest = hashlib.sha256(code.encode()).digest()
        with self._lock:
            self._prune()
            pending = self._codes.get(digest)
            if pending is None or pending.client_id != client_id:
                return None
            return self._codes.pop(digest)

    def _prune(self) -> float:
        """Drop expired approvals under the lock, including codes never presented."""
        now = time.time()
        while self._expiry and self._expiry[0][0] <= now:
            deadline, digest = heapq.heappop(self._expiry)
            pending = self._codes.get(digest)
            if pending is not None and pending.expires_at == deadline:
                del self._codes[digest]
        return now
