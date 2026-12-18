"""Database access for the `upgrade_report_entry` table."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.upgrade_report_entry import UpgradeReportEntry


async def list_for_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> list[UpgradeReportEntry]:
    result = await session.scalars(
        select(UpgradeReportEntry)
        .where(UpgradeReportEntry.tenant_id == tenant_id)
        .order_by(UpgradeReportEntry.found_at, UpgradeReportEntry.id)
    )
    return list(result)
