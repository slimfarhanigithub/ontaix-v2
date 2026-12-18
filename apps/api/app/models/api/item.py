"""Item DTO: the record common to the item types, the wave 0 part of the contract's `Item`."""

from __future__ import annotations

import uuid
from datetime import datetime

from app.models.api.base import ApiModel


class Item(ApiModel):
    id: uuid.UUID
    type: str
    workspace_id: uuid.UUID
    workspace_name: str
    # Folders arrive in wave 1: every item is at the top level of its workspace.
    folder_id: uuid.UUID | None
    name: str
    description: str
    status: str
    created_at: datetime
    updated_at: datetime
