"""The registered clients of the authorization server, held in process memory."""

from __future__ import annotations

import hashlib
import hmac
import logging

from app.models.auth.registered_client import RegisteredClient

logger = logging.getLogger(__name__)


class ClientRepository:
    """Registered clients by client identifier. There is no dynamic registration."""

    def __init__(self, clients: list[RegisteredClient] | None = None) -> None:
        self._clients: dict[str, RegisteredClient] = {}
        for client in clients or []:
            self.add(client)

    def add(self, client: RegisteredClient) -> None:
        """Register a client. A second client with the same identifier is refused."""
        if client.client_id in self._clients:
            raise ValueError("client already registered")
        self._clients[client.client_id] = client

    def get(self, client_id: str) -> RegisteredClient | None:
        """Return the registered client, or None when the identifier is unknown."""
        return self._clients.get(client_id)

    def secret_matches(self, client: RegisteredClient, secret: str) -> bool:
        """Compare a presented secret with the stored digest in constant time."""
        if client.secret_sha256 is None:
            return False
        digest = hashlib.sha256(secret.encode()).hexdigest()
        return hmac.compare_digest(digest, client.secret_sha256)
