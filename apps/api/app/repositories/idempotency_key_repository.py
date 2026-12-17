"""Database access for the `idempotency_key` table."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.base import ActorKind
from app.models.storage.idempotency_key import IdempotencyKey


async def get_live(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    actor_kind: ActorKind,
    actor_id: uuid.UUID,
    key: str,
) -> IdempotencyKey | None:
    """The key while it is kept (24 hours), whatever its operation."""
    return await session.scalar(
        select(IdempotencyKey).where(
            IdempotencyKey.tenant_id == tenant_id,
            IdempotencyKey.actor_kind == actor_kind,
            IdempotencyKey.actor_id == actor_id,
            IdempotencyKey.key == key,
            IdempotencyKey.expires_at > func.now(),
        )
    )


async def claim(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    actor_kind: ActorKind,
    actor_id: uuid.UUID,
    key: str,
    operation_id: str,
    request_hash: bytes,
    replayed: bool,
) -> bool:
    """Insert the key for a change that starts now; False when the key is already held. An
    expired row of the same key is replaced."""
    await session.execute(
        IdempotencyKey.__table__.delete().where(
            IdempotencyKey.tenant_id == tenant_id,
            IdempotencyKey.actor_kind == actor_kind,
            IdempotencyKey.actor_id == actor_id,
            IdempotencyKey.key == key,
            IdempotencyKey.expires_at <= func.now(),
        )
    )
    inserted = await session.execute(
        insert(IdempotencyKey)
        .values(
            tenant_id=tenant_id,
            actor_kind=actor_kind,
            actor_id=actor_id,
            key=key,
            operation_id=operation_id,
            request_hash=request_hash,
            replayed=replayed,
        )
        .on_conflict_do_nothing()
        .returning(IdempotencyKey.key)
    )
    return inserted.scalar_one_or_none() is not None


async def complete(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    actor_kind: ActorKind,
    actor_id: uuid.UUID,
    key: str,
    status: int,
    body: Any | None,
    at: datetime,
) -> None:
    await session.execute(
        IdempotencyKey.__table__.update()
        .where(
            IdempotencyKey.tenant_id == tenant_id,
            IdempotencyKey.actor_kind == actor_kind,
            IdempotencyKey.actor_id == actor_id,
            IdempotencyKey.key == key,
        )
        .values(response_status=status, response_body=body, completed_at=at)
    )
