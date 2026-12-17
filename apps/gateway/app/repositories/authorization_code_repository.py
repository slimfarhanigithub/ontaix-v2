"""Authorization codes waiting to be exchanged, held in process memory."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PendingCode:
    """What an authorization code was issued for. The code itself is the key."""

    client_id: str
    redirect_uri: str
    code_challenge: str
    resource: str
    scopes: tuple[str, ...]
    expires_at: float


class AuthorizationCodeRepository:
    """One-time authorization codes. A code is removed the moment it is read."""

    def __init__(self) -> None:
        self._codes: dict[str, PendingCode] = {}

    def add(self, code: str, pending: PendingCode) -> None:
        """Store a newly issued code."""
        self._codes[code] = pending

    def take(self, code: str) -> PendingCode | None:
        """Remove and return the code, or None when it is unknown or has expired."""
        pending = self._codes.pop(code, None)
        if pending is None or pending.expires_at < time.time():
            return None
        return pending
