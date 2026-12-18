"""What an `edit_definition` proposal changes: the definition its proposer saw and the new one."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel


class DefinitionChange(ApiModel):
    """`before` null is an added definition; `after` null a removed one."""

    kind: Literal["edit_definition"] = "edit_definition"
    concept_id: uuid.UUID
    concept_label: str
    before: str | None = Field(max_length=2000)
    after: str | None = Field(max_length=2000)
