"""The upgrade report of an organization that came from v1."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request

from app.auth import CallerDependency, SessionDependency
from app.models.api.page import PageOf
from app.models.api.upgrade_report import UpgradeReportEntry
from app.services import upgrade_report_service
from app.utilities.listing import parse_list_query

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Workspaces"])


@router.get("/upgrade-report", response_model=PageOf[UpgradeReportEntry])
async def list_upgrade_report(
    request: Request, session: SessionDependency, caller: CallerDependency
) -> PageOf[UpgradeReportEntry]:
    query = parse_list_query(request.query_params, (), upgrade_report_service.SORTABLE)
    return await upgrade_report_service.list_entries(session, caller, query)
