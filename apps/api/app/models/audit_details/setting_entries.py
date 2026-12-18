"""The value of a list setting in the audit log: the number of its entries, never the entries."""

from __future__ import annotations

from pydantic import Field

from app.models.api.base import ApiModel


class SettingEntries(ApiModel):
    entries: int = Field(ge=0)
