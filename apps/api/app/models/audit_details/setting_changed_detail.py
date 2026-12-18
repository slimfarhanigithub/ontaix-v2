"""The detail of an organization `setting` entry: one setting's key and its new value."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel
from app.models.audit_details.setting_entries import SettingEntries


class SettingChangedDetail(ApiModel):
    """`key` is the setting's key as `Settings` names it (`liveTeaching`); a list setting gives
    the number of its entries."""

    kind: Literal["setting_changed"] = "setting_changed"
    key: str
    value: bool | int | float | str | SettingEntries
