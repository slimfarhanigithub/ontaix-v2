"""Storage mapping for the `upgrade_report_entry` table."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, ForeignKeyConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

# The group foreign key needs the `user_group` mapping registered before the first flush.
from app.models.storage import user_group as _group_mapping  # noqa: F401
from app.models.storage.base import Base, RoleName, ScopeKind, pg_enum


class UpgradeReportEntry(Base):
    __tablename__ = "upgrade_report_entry"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "group_id"], ["user_group.tenant_id", "user_group.id"], ondelete="CASCADE"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tenant.id", ondelete="CASCADE"))
    finding: Mapped[str]
    group_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    role: Mapped[RoleName] = mapped_column(pg_enum(RoleName, "role_name"))
    scope_kind: Mapped[ScopeKind] = mapped_column(pg_enum(ScopeKind, "scope_kind"))
    # Plain identifiers, so the entry outlives the ontology or the domain it names.
    scope_company_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    scope_domain_key: Mapped[str | None]
    found_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
