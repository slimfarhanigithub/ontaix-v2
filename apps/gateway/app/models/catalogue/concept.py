"""A concept as the Live release holds it and the contract allows it."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Concept(BaseModel):
    """The definition and the property names of one concept of a Live release."""

    model_config = ConfigDict(frozen=True)

    id: str
    label: str
    definition: str
    properties: tuple[str, ...]
    release: str
