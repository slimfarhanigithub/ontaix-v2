"""An entry of the platform audit log, read by super admins at `GET /admin/audit`.

Names of accounts are resolved when the log is read and never stored; an erased or unknown
account has none.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from app.models.api.base import ApiModel
from app.models.api.organization import OrganizationRef
from app.models.audit_details.audit_detail import PlatformAuditDetail


class PlatformActor(ApiModel):
    account_id: uuid.UUID
    email: str
    name: str | None = None


class PlatformAuditEntry(ApiModel):
    id: int
    at: datetime
    actor: PlatformActor | None = None
    action: str
    ok: bool
    organization: OrganizationRef | None = None
    target_account_id: uuid.UUID | None = None
    target_account_name: str | None = None
    what: str
    detail: PlatformAuditDetail | None = None
    client_ip: str | None = None
