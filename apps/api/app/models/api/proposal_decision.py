"""Whether the caller may decide a proposal now, and who may: built per caller, never stored."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel

DecisionReason = Literal["four_eyes", "not_approver", "governor_needed", "decided"]


class DecisionApprover(ApiModel):
    """The owners of one domain product, or the Governors."""

    kind: Literal["domain_product_owners", "governors"]
    domain_product_id: uuid.UUID | None = Field(default=None, exclude_if=lambda v: v is None)
    domain_product_name: str | None = Field(default=None, exclude_if=lambda v: v is None)


class ProposalDecision(ApiModel):
    """`reason` is null exactly when `can_decide` is true; `approvers` is empty once decided."""

    can_decide: bool
    reason: DecisionReason | None
    approvers: list[DecisionApprover]
