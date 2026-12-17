"""An agent of Ontaix that accepts tasks from other agents through the gateway."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class AgentSkill(BaseModel):
    """One skill the agent's card lists for a caller with a token."""

    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    description: str


class OntaixAgent(BaseModel):
    """What the card of an agent with the trigger Agent task is generated from.

    `allowed_tools` is the data access of the agent's own contract. A run started by a task uses
    only the tools that both the sender's contract and this one allow.
    """

    model_config = ConfigDict(frozen=True)

    agent_id: str
    name: str
    purpose: str
    version: str
    organization_id: str
    allowed_tools: tuple[str, ...]
    skills: tuple[AgentSkill, ...]
    # The agents built elsewhere this agent's contract names as receivers of its tasks.
    task_receivers: tuple[str, ...] = ()
