"""The secret store the gateway reads outbound credentials from.

The product reads them from the platform's secret store. The early gateway of trial T-004 holds
them in process memory, set when the process starts; nothing writes them to a file or a log.
"""

from __future__ import annotations

import logging
from typing import Protocol

logger = logging.getLogger(__name__)


class SecretStore(Protocol):
    """Reads a secret by its name. Returns None when no secret is set."""

    def get(self, name: str) -> str | None: ...


class ProcessSecretStore:
    """Secrets held in the memory of this process only."""

    def __init__(self, secrets: dict[str, str] | None = None) -> None:
        self._secrets = dict(secrets or {})

    def get(self, name: str) -> str | None:
        return self._secrets.get(name)

    def __repr__(self) -> str:
        return f"ProcessSecretStore(names={sorted(self._secrets)})"
