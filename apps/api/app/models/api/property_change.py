"""What an `edit_property` or `remove_property` proposal changes: the property its proposer saw
and the property it leaves."""

from __future__ import annotations

import uuid
from typing import Literal

from app.models.api.base import ApiModel


class PropertyState(ApiModel):
    name: str
    type: Literal["id", "text", "number", "ref", "date"]


class PropertyChange(ApiModel):
    """`after` null is a removed property."""

    kind: Literal["edit_property", "remove_property"]
    concept_id: uuid.UUID
    concept_label: str
    attribute_id: uuid.UUID
    before: PropertyState
    after: PropertyState | None
