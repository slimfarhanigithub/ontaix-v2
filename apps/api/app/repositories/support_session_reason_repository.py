"""Database access for `support_session_reason`: the platform role writes a row, either role
reads rows by id (the application role only those of its own organization)."""

from __future__ import annotations

import uuid
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.support_session_reason import SupportSessionReason


async def create(
    session: AsyncSession, *, tenant_id: uuid.UUID, account_id: uuid.UUID, reason: str
) -> SupportSessionReason:
    row = SupportSessionReason(tenant_id=tenant_id, account_id=account_id, reason=reason)
    session.add(row)
    await session.flush()
    return row


async def texts(session: AsyncSession, ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, str | None]:
    """The text of each row among `ids` the session can read; None for an erased row. An id
    with no readable row is absent."""
    wanted = set(ids)
    if not wanted:
        return {}
    rows = await session.execute(
        select(SupportSessionReason.id, SupportSessionReason.reason).where(
            SupportSessionReason.id.in_(wanted)
        )
    )
    return {row_id: reason for row_id, reason in rows.all()}
