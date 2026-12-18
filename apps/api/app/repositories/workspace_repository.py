"""Database access for the `workspace` table."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.workspace import Workspace


async def list_for_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> list[Workspace]:
    """The organization's workspaces, oldest first: the first is the one the organization began
    with."""
    result = await session.scalars(
        select(Workspace)
        .where(Workspace.tenant_id == tenant_id)
        .order_by(Workspace.created_at, Workspace.id)
    )
    return list(result)


async def get(
    session: AsyncSession, tenant_id: uuid.UUID, workspace_id: uuid.UUID
) -> Workspace | None:
    return await session.scalar(
        select(Workspace).where(Workspace.tenant_id == tenant_id, Workspace.id == workspace_id)
    )


async def first(session: AsyncSession, tenant_id: uuid.UUID) -> Workspace | None:
    """The organization's first workspace, or None when it has none."""
    return await session.scalar(
        select(Workspace)
        .where(Workspace.tenant_id == tenant_id)
        .order_by(Workspace.created_at, Workspace.id)
        .limit(1)
    )


async def create(
    session: AsyncSession, tenant_id: uuid.UUID, name: str, description: str = ""
) -> Workspace:
    workspace = Workspace(tenant_id=tenant_id, name=name, description=description)
    session.add(workspace)
    await session.flush()
    return workspace
