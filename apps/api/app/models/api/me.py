"""`GET /v2/me`: the signed-in person, their roles with their scopes, and the areas they open."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from app.models.api.base import ApiModel
from app.utilities.areas import Area, Role

ScopeKindName = Literal["organization", "workspace", "ontology", "domain_product"]


class MeGroupRef(ApiModel):
    id: uuid.UUID
    name: str


class MePersonRef(ApiModel):
    id: uuid.UUID
    name: str | None


class MeUser(ApiModel):
    id: uuid.UUID
    name: str | None
    email: str | None
    status: Literal["invited", "active", "disabled", "removed", "erased"]
    origin: Literal["local", "sso", "scim"]
    two_step_enrolled: bool
    groups: list[MeGroupRef]
    last_sign_in_at: datetime | None


class MeOrganization(ApiModel):
    id: uuid.UUID
    name: str


class RoleScope(ApiModel):
    kind: ScopeKindName
    # Null for the organization, and for a domain scope, which names a domain by its key in
    # every ontology rather than one domain product.
    id: uuid.UUID | None
    name: str


class RoleAssignment(ApiModel):
    id: uuid.UUID
    group: MeGroupRef
    role: Role
    scope: RoleScope
    # Null when no record says who gave the role.
    granted_by: MePersonRef | None
    granted_at: datetime


class Me(ApiModel):
    user: MeUser
    organization: MeOrganization
    roles: list[RoleAssignment]
    areas: list[Area]
