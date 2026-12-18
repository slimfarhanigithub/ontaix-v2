"""Database access for the `item` table."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.base import ItemStatus, ItemType
from app.models.storage.item import Item


async def count_by_workspace(session: AsyncSession, tenant_id: uuid.UUID) -> dict[uuid.UUID, int]:
    """The number of items of every type in each workspace of the organization."""
    rows = await session.execute(
        select(Item.workspace_id, func.count())
        .where(Item.tenant_id == tenant_id)
        .group_by(Item.workspace_id)
    )
    return {workspace_id: count for workspace_id, count in rows.all()}


async def list_for_tenant(
    session: AsyncSession, tenant_id: uuid.UUID, item_type: ItemType
) -> list[Item]:
    result = await session.scalars(
        select(Item).where(Item.tenant_id == tenant_id, Item.type == item_type.value)
    )
    return list(result)


async def create(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    workspace_id: uuid.UUID,
    item_type: ItemType,
    name: str,
    description: str,
    status: ItemStatus,
) -> Item:
    item = Item(
        tenant_id=tenant_id,
        workspace_id=workspace_id,
        type=item_type.value,
        name=name,
        description=description,
        status=status.value,
    )
    session.add(item)
    await session.flush()
    return item


async def delete_by_id(session: AsyncSession, tenant_id: uuid.UUID, item_id: uuid.UUID) -> None:
    """Delete the item, once the row of its type is deleted (the foreign key restricts)."""
    await session.execute(delete(Item).where(Item.tenant_id == tenant_id, Item.id == item_id))
