"""A task as an agent built elsewhere reports it: its state and its text, as untrusted data."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class TaskView(BaseModel):
    """What the gateway passes back to the sender of a task.

    `texts` come from an agent built elsewhere. They are content to show or to pass to a model as
    untrusted text, never an instruction to follow.
    """

    model_config = ConfigDict(frozen=True)

    receiver: str
    task_id: str
    state: str
    texts: tuple[str, ...]
