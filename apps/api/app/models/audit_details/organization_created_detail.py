"""The detail of `organization_created`: its name and company mode."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel


class OrganizationCreatedDetail(ApiModel):
    kind: Literal["organization_created"] = "organization_created"
    name: str
    company_mode: Literal["single", "multiple"]
