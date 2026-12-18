"""Callers refused because they have no registered identity, listed for a person to review."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

logger = logging.getLogger(__name__)

_MAX_ENTRIES = 1000


@dataclass(frozen=True)
class UnregisteredCaller:
    """One refused attempt: the identifier the caller presented, where, and when."""

    presented_client_id: str
    endpoint: str
    at: float


class UnregisteredCallerRepository:
    """The most recent refused attempts, newest last, by identifier only."""

    def __init__(self) -> None:
        self._entries: list[UnregisteredCaller] = []

    def add(self, presented_client_id: str, endpoint: str) -> None:
        """Record one refused attempt."""
        self._entries.append(UnregisteredCaller(presented_client_id[:128], endpoint, time.time()))
        del self._entries[:-_MAX_ENTRIES]

    def list(self) -> list[UnregisteredCaller]:
        """Every recorded attempt, oldest first."""
        return list(self._entries)
