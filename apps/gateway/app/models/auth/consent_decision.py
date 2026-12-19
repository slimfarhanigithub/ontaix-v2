"""An explicit choice in the T-004 trial. It cannot authorize a request."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True, repr=False)
class ConsentDecision:
    """Only registered identifiers, the acting person, the time and the decision."""

    request_id: str
    decided_at: datetime
    person_id: str
    organization_id: str
    agent_id: str
    client_id: str
    contract_version: str
    scopes: tuple[str, ...]
    approved: bool
