"""The registered agent or application behind one call, as its token and contract give it."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Caller(BaseModel):
    """Who calls, under which contract version, and the tools that contract allows."""

    model_config = ConfigDict(frozen=True)

    client_id: str
    organization_id: str
    agent_id: str
    contract_version: str
    allowed_tools: tuple[str, ...]
    task_receivers: tuple[str, ...] = ()
