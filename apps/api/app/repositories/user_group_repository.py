"""Database access for the `user_group` table."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.group_member import GroupMember
from app.models.storage.user_group import UserGroup


async def create(
    session: AsyncSession, tenant_id: uuid.UUID, name: str, description: str
) -> UserGroup:
    group = UserGroup(tenant_id=tenant_id, name=name, description=description)
    session.add(group)
    await session.flush()
    return group


async def list_for_user(
    session: AsyncSession, tenant_id: uuid.UUID, user_id: uuid.UUID, now: datetime
) -> list[UserGroup]:
    """The still valid groups the user belongs to, by name."""
    result = await session.scalars(
        select(UserGroup)
        .join(GroupMember, GroupMember.group_id == UserGroup.id)
        .where(
            UserGroup.tenant_id == tenant_id,
            GroupMember.tenant_id == tenant_id,
            GroupMember.user_id == user_id,
            or_(UserGroup.valid_until.is_(None), UserGroup.valid_until > now),
        )
        .order_by(UserGroup.name)
    )
    return list(result)


async def list_for_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> list[UserGroup]:
    """The organization's groups, by name."""
    result = await session.scalars(
        select(UserGroup).where(UserGroup.tenant_id == tenant_id).order_by(UserGroup.name)
    )
    return list(result)
