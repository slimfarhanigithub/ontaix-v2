"""What a proposal was drafted from, and who drafted it."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel
from app.models.api.origin import DocumentPosition

DraftedBy = Literal["person", "model", "file", "engine", "agent"]


class ProposalEvidence(ApiModel):
    """`sentence` for a typed, spoken or document sentence (`file_name` and `position` for a
    document); `file` for an ontology or hierarchy file; `data` for a binding."""

    kind: Literal["sentence", "file", "data"]
    sentence: str | None = Field(
        default=None, min_length=1, max_length=4000, exclude_if=lambda v: v is None
    )
    file_name: str | None = Field(
        default=None, min_length=1, max_length=255, exclude_if=lambda v: v is None
    )
    position: DocumentPosition | None = Field(default=None, exclude_if=lambda v: v is None)
