"""The upgrade report: what the upgrade of a v1 database found for an Administrator."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from app.models.api.base import ApiModel


class UpgradeReportEntry(ApiModel):
    id: uuid.UUID
    finding: Literal["role_narrower_than_organization"]
    group_id: uuid.UUID
    group_name: str
    role: str
    scope_kind: Literal["company", "domain"]
    # The ontology of a role on one ontology; null for a domain, or once the ontology is gone.
    scope_ontology_id: uuid.UUID | None
    scope_ontology_name: str | None
    scope_domain_key: str | None
    found_at: datetime
