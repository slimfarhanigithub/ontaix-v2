"""Refresh tokens of the authorization code grant, held in process memory by digest."""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StoredRefreshToken:
    """What a refresh token may be exchanged for."""

    client_id: str
    resource: str
    scopes: tuple[str, ...]
    expires_at: float


class RefreshTokenRepository:
    """Refresh tokens by SHA-256 digest. A token is used once: reading it removes it."""

    def __init__(self) -> None:
        self._tokens: dict[str, StoredRefreshToken] = {}

    def add(self, token: str, stored: StoredRefreshToken) -> None:
        """Store a newly issued refresh token by its digest."""
        self._tokens[_digest(token)] = stored

    def take(self, token: str) -> StoredRefreshToken | None:
        """Remove and return the token's record, or None when unknown or expired."""
        stored = self._tokens.pop(_digest(token), None)
        if stored is None or stored.expires_at < time.time():
            return None
        return stored


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
