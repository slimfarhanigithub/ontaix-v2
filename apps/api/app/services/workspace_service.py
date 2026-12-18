"""Workspaces: the organization's workspaces, and the first one an organization receives."""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.page import PageOf
from app.models.api.workspace import Workspace as WorkspaceDto
from app.models.api.workspace import WorkspaceCounts
from app.models.storage.workspace import Workspace
from app.repositories import item_repository, workspace_repository
from app.utilities.listing import ListQuery, matches_search, paginate
from app.utilities.permissions import can_read_tenant
from app.utilities.problems import forbidden, not_found

logger = logging.getLogger(__name__)

FILTERABLE = ("status",)
SORTABLE = ("name", "createdAt")


async def list_workspaces(
    session: AsyncSession, caller: Caller, query: ListQuery
) -> PageOf[WorkspaceDto]:
    """The organization's workspaces, the first one first. In wave 0 a person who may read the
    organization's model may enter every workspace; workspace roles arrive in wave 1."""
    if not can_read_tenant(caller.grants):
        raise forbidden("Your roles do not allow reading the workspaces")
    counts = await item_repository.count_by_workspace(session, caller.tenant_id)
    statuses = set(query.filters.get("status", []))
    rows = [
        _dto(w, counts.get(w.id, 0))
        for w in await workspace_repository.list_for_tenant(session, caller.tenant_id)
        if (not statuses or w.status in statuses) and matches_search(query.q, w.name)
    ]
    page, total = paginate(
        rows,
        query,
        {"name": lambda w: w.name.lower(), "createdAt": lambda w: w.created_at},
        "createdAt",
    )
    return PageOf[WorkspaceDto](items=page, page=query.page, page_size=query.page_size, total=total)


async def first_workspace(session: AsyncSession, tenant_id: uuid.UUID) -> Workspace:
    """The organization's first workspace; an organization without one cannot hold ontologies."""
    workspace = await workspace_repository.first(session, tenant_id)
    if workspace is None:
        raise not_found("workspace")
    return workspace


async def create_first_workspace(
    session: AsyncSession, tenant_id: uuid.UUID, name: str
) -> Workspace:
    """The workspace a new organization receives at once, named after it."""
    return await workspace_repository.create(session, tenant_id, name)


def _dto(workspace: Workspace, items: int) -> WorkspaceDto:
    return WorkspaceDto(
        id=workspace.id,
        name=workspace.name,
        description=workspace.description,
        status="archived" if workspace.status == "archived" else "active",
        created_at=workspace.created_at,
        counts=WorkspaceCounts(items=items, folders=0),
    )
