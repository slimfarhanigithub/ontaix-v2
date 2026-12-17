"""A certified metric as a listing gives it."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class MetricSummary(BaseModel):
    """One certified metric: its identifier, label and the concept it measures."""

    model_config = ConfigDict(frozen=True, populate_by_name=True, serialize_by_alias=True)

    id: str
    label: str
    concept_id: str = Field(alias="conceptId")
    release: str
