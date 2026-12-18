"""One proposal that created or changed a concept, with who drafted it and what from."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from app.models.api.actor import Actor
from app.models.api.base import ApiModel
from app.models.api.proposal_evidence import DraftedBy, ProposalEvidence


class ConceptEvidence(ApiModel):
    proposal_id: uuid.UUID
    type: Literal["concept", "spec", "relation", "attr", "change"]
    change_kind: str | None
    state: Literal["pending", "half_approved", "approved", "rejected"]
    drafted_by: DraftedBy | None
    proposer: Actor
    created_at: datetime
    decided_at: datetime | None
    evidence: ProposalEvidence | None
