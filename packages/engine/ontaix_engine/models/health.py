"""Whether an engine can serve requests now."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class EngineHealth(BaseModel):
    """The availability of one engine, with what was checked."""

    model_config = ConfigDict(frozen=True)

    engine: str
    available: bool
    detail: str = ""
