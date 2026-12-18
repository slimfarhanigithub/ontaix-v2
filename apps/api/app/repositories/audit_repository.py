"""Database access for the append-only `audit_entry` table."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.audit_entry import AuditEntry
from app.models.storage.base import ActorKind, ProposalOrigin


async def list_for_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> list[AuditEntry]:
    result = await session.scalars(
        select(AuditEntry).where(AuditEntry.tenant_id == tenant_id).order_by(AuditEntry.id.desc())
    )
    return list(result)


async def create(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    actor_kind: ActorKind,
    actor_user_id: uuid.UUID | None,
    kind: str,
    what: str,
    ok: bool,
    proposal_id: uuid.UUID | None,
    company_ids: list[uuid.UUID],
    domain_key: str | None,
    origin: ProposalOrigin | None = None,
    actor_account_id: uuid.UUID | None = None,
    detail: dict[str, Any] | None = None,
    action: str | None = None,
) -> AuditEntry:
    entry = AuditEntry(
        tenant_id=tenant_id,
        actor_kind=actor_kind,
        actor_user_id=actor_user_id,
        actor_account_id=actor_account_id,
        kind=kind,
        what=what,
        ok=ok,
        proposal_id=proposal_id,
        origin=origin,
        company_ids=company_ids,
        domain_key=domain_key,
        detail=detail,
        action=action,
    )
    session.add(entry)
    await session.flush()
    return entry


async def operator_names(session: AsyncSession, ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
    """The names of the platform accounts among `ids` that acted in the organization bound to
    the session, read through `platform_operator_names`; an erased account has no name."""
    if not ids:
        return {}
    rows = await session.execute(
        text("SELECT id, name FROM ontaix.platform_operator_names(:ids)"), {"ids": list(ids)}
    )
    return {row.id: row.name for row in rows}
