"""The detail of `organization_renamed`: the name before and after."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel


class OrganizationRenamedDetail(ApiModel):
    kind: Literal["organization_renamed"] = "organization_renamed"
    before: str
    after: str
