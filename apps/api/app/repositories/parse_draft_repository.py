"""Database access for the `parse_draft` table: the server's record of each draft of a parse."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.base import ProposalOrigin
from app.models.storage.parse_draft import ParseDraft


async def create_many(session: AsyncSession, rows: list[dict[str, Any]]) -> None:
    """Store drafts whose ids the caller chose; `created_at` and `expires_at` come from the
    database defaults. Each dict holds the columns of one row."""
    session.add_all(
        ParseDraft(
            id=row["id"],
            tenant_id=row["tenant_id"],
            ontology_id=row["ontology_id"],
            actor_user_id=row["actor_user_id"],
            drafted_by=row["drafted_by"],
            origin=ProposalOrigin(row["origin"]),
            sentence_hmac=row["sentence_hmac"],
            origin_detail=row["origin_detail"],
        )
        for row in rows
    )
    await session.flush()


async def get_with_expiry(
    session: AsyncSession, tenant_id: uuid.UUID, draft_id: uuid.UUID
) -> tuple[ParseDraft, bool] | None:
    """The record and whether it is past its expiry by the database clock, or None."""
    found = (
        await session.execute(
            select(ParseDraft, ParseDraft.expires_at <= func.now()).where(
                ParseDraft.tenant_id == tenant_id, ParseDraft.id == draft_id
            )
        )
    ).first()
    return (found[0], bool(found[1])) if found else None


async def claim(
    session: AsyncSession, tenant_id: uuid.UUID, draft_id: uuid.UUID, proposal_id: uuid.UUID
) -> bool:
    """Mark the record used by the proposal, once: False when it was used already."""
    result = await session.execute(
        update(ParseDraft)
        .where(
            ParseDraft.tenant_id == tenant_id,
            ParseDraft.id == draft_id,
            ParseDraft.used_at.is_(None),
        )
        .values(used_at=func.now(), proposal_id=proposal_id)
    )
    return result.rowcount == 1


async def delete_expired(session: AsyncSession) -> int:
    """Delete every record past its expiry, used or not; returns how many went."""
    result = await session.execute(delete(ParseDraft).where(ParseDraft.expires_at <= func.now()))
    return result.rowcount or 0
