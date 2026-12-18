"""Workspace DTOs (`/v2/workspaces`): the wave 0 part of the contract's `Workspace`."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from app.models.api.base import ApiModel


class WorkspaceCounts(ApiModel):
    items: int
    folders: int


class Workspace(ApiModel):
    id: uuid.UUID
    name: str
    description: str
    status: Literal["active", "archived"]
    created_at: datetime
    counts: WorkspaceCounts
