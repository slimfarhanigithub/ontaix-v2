"""Item DTO: the record common to the item types, the wave 0 part of the contract's `Item`."""

from __future__ import annotations

import uuid
from datetime import datetime

from app.models.api.base import ApiModel
from app.utilities.item_family import ItemFamily


class FolderStep(ApiModel):
    id: uuid.UUID
    name: str


class Item(ApiModel):
    id: uuid.UUID
    type: str
    family: ItemFamily
    workspace_id: uuid.UUID
    workspace_name: str
    # Folders arrive in wave 1: every item is at the top level of its workspace, with an empty
    # path.
    folder_id: uuid.UUID | None
    folder_path: list[FolderStep]
    name: str
    description: str
    status: str
    created_at: datetime
    updated_at: datetime
