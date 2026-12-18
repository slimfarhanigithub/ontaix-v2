"""The upgrade report: what the upgrade of a v1 database left for an Administrator to decide."""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.organization_user import GroupRef
from app.models.api.page import PageOf
from app.models.api.upgrade_report import UpgradeReportEntry as UpgradeReportEntryDto
from app.models.storage.base import ScopeKind
from app.repositories import (
    company_repository,
    upgrade_report_entry_repository,
    user_group_repository,
)
from app.utilities.listing import ListQuery, paginate
from app.utilities.permissions import can_manage
from app.utilities.problems import forbidden

logger = logging.getLogger(__name__)

SORTABLE = ("foundAt",)


async def list_entries(
    session: AsyncSession, caller: Caller, query: ListQuery
) -> PageOf[UpgradeReportEntryDto]:
    """One page of the organization's upgrade report, oldest first; Administrator only."""
    if not can_manage(caller.grants):
        raise forbidden("Reading the upgrade report requires Administrator")
    entries = await upgrade_report_entry_repository.list_for_tenant(session, caller.tenant_id)
    groups = {
        g.id: g for g in await user_group_repository.list_for_tenant(session, caller.tenant_id)
    }
    companies = {
        c.id: c for c in await company_repository.list_for_tenant(session, caller.tenant_id)
    }
    rows: list[UpgradeReportEntryDto] = []
    for e in entries:
        company = companies.get(e.scope_company_id) if e.scope_company_id else None
        group = groups.get(e.group_id)
        rows.append(
            UpgradeReportEntryDto(
                id=e.id,
                finding="role_narrower_than_organization",
                group=GroupRef(id=e.group_id, name=group.name if group else ""),
                role=e.role.value,
                scope_kind="ontology" if e.scope_kind is ScopeKind.COMPANY else "domain",
                scope_ontology_id=e.scope_company_id,
                scope_ontology_name=company.name if company else None,
                scope_domain_key=e.scope_domain_key,
                found_at=e.found_at,
            )
        )
    # The repository orders by found_at then id; the stable sort keeps that tie-break.
    page, total = paginate(rows, query, {"foundAt": lambda r: r.found_at}, "foundAt")
    return PageOf[UpgradeReportEntryDto](
        items=page, page=query.page, page_size=query.page_size, total=total
    )
