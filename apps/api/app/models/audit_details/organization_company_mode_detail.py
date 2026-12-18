"""The detail of `organization_company_mode`: the company mode the organization was set to."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel


class OrganizationCompanyModeDetail(ApiModel):
    kind: Literal["organization_company_mode"] = "organization_company_mode"
    company_mode: Literal["single", "multiple"]
