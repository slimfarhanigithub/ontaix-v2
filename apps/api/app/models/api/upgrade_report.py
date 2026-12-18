"""The upgrade report: what the upgrade of a v1 database found for an Administrator."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from app.models.api.base import ApiModel
from app.models.api.organization_user import GroupRef


class UpgradeReportEntry(ApiModel):
    id: uuid.UUID
    finding: Literal["role_narrower_than_organization"]
    # The group, its name resolved when the answer is built.
    group: GroupRef
    role: Literal["governor", "auditor"]
    scope_kind: Literal["ontology", "domain"]
    # The ontology of a role on one ontology; null for a domain.
    scope_ontology_id: uuid.UUID | None
    # Null for a domain, or once the ontology is gone.
    scope_ontology_name: str | None
    scope_domain_key: str | None
    found_at: datetime
