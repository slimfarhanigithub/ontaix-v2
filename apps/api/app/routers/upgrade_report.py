"""The upgrade report of an organization that came from v1."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.auth import CallerDependency, SessionDependency
from app.models.api.upgrade_report import UpgradeReportEntry
from app.services import upgrade_report_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Workspaces"])


@router.get("/upgrade-report", response_model=list[UpgradeReportEntry])
async def list_upgrade_report(
    session: SessionDependency, caller: CallerDependency
) -> list[UpgradeReportEntry]:
    return await upgrade_report_service.list_entries(session, caller)
