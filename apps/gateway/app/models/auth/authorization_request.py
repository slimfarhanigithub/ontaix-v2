"""Inputs to one validated authorization and the server's signed-in session."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AuthorizationRequest:
    """The exact parameters passed to an approval policy after request validation."""

    client_id: str
    organization_id: str
    agent_id: str
    contract_version: str
    redirect_uri: str
    code_challenge: str = field(repr=False)
    resource: str
    scopes: tuple[str, ...]
    state: str | None = field(repr=False)
    peer_host: str
    listener_host: str


@dataclass(frozen=True)
class ConsentSession:
    """Server-resolved identity and non-bearer session identifier, never a browser cookie."""

    person_id: str
    organization_id: str
    session_id: str = field(repr=False)
