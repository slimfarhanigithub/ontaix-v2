"""A concept as a search lists it."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ConceptSummary(BaseModel):
    """One concept of a Live release: its identifier, label and definition."""

    model_config = ConfigDict(frozen=True, populate_by_name=True, serialize_by_alias=True)

    id: str
    label: str
    definition: str
    release: str
