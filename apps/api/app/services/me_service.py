"""The signed-in person in the organization their session acts in: who they are, the roles their
groups give them with their scopes, and the areas of the rail those roles open.

The areas are computed from the caller's grants, the same grants every permission check reads,
so the rail never opens an area the API would refuse. A super admin who entered the organization
holds his roles through the access, not through a group: he lists no role and opens the areas
of every role the access gives him. A support session has no person in the organization and is
refused.
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.me import (
    Me,
    MeGroupRef,
    MeOrganization,
    MeUser,
    RoleAssignment,
    RoleScope,
)
from app.models.storage.base import ScopeKind
from app.models.storage.group_role import GroupRole
from app.repositories import (
    app_user_repository,
    company_repository,
    group_role_repository,
    tenant_domain_repository,
    tenant_repository,
    user_group_repository,
)
from app.utilities.areas import areas_of, contract_role
from app.utilities.clock import get_clock
from app.utilities.problems import forbidden, unauthorized

logger = logging.getLogger(__name__)

SUPPORT_SESSION_DETAIL = "A support session has no person in the organization"


async def me(session: AsyncSession, caller: Caller) -> Me:
    """The caller as `GET /v2/me` answers it."""
    if caller.kind == "platform":
        raise forbidden(SUPPORT_SESSION_DETAIL)
    user = await app_user_repository.get(session, caller.tenant_id, caller.user_id)
    tenant = await tenant_repository.get(session, caller.tenant_id)
    if user is None or tenant is None:
        raise unauthorized("Unknown user")
    now = get_clock().now()
    groups = await user_group_repository.list_for_user(session, caller.tenant_id, user.id, now)
    assignments = await group_role_repository.list_for_user(session, caller.tenant_id, user.id, now)
    group_names = {g.id: g.name for g in groups}
    scope_names = await _scope_names(session, caller, assignments, tenant.name)
    roles = [
        _assignment(a, group_names[a.group_id], scope_names)
        for a in assignments
        if contract_role(a.role) is not None and a.group_id in group_names
    ]
    roles.sort(key=lambda r: (r.group.name, r.role, r.scope.kind, r.scope.name))
    return Me(
        user=MeUser(
            id=user.id,
            name=user.name,
            email=user.email,
            # A disabled or removed person holds no live session, so the caller is active.
            status="active",
            # Version 1 signs people in with a password only: no single sign-on, no SCIM.
            origin="local",
            # Version 1 has no two-step verification.
            two_step_enrolled=False,
            groups=[MeGroupRef(id=g.id, name=g.name) for g in groups],
            last_sign_in_at=user.last_login_at,
        ),
        organization=MeOrganization(id=tenant.id, name=tenant.name),
        roles=roles,
        areas=areas_of(g.role for g in caller.grants),
    )


async def _scope_names(
    session: AsyncSession, caller: Caller, assignments: list[GroupRole], tenant_name: str
) -> dict[tuple[ScopeKind, str | None], str]:
    """The name of every scope the assignments name, keyed by kind and company id or domain key."""
    names: dict[tuple[ScopeKind, str | None], str] = {(ScopeKind.TENANT, None): tenant_name}
    kinds = {a.scope_kind for a in assignments}
    if ScopeKind.COMPANY in kinds:
        for company in await company_repository.list_for_tenant(session, caller.tenant_id):
            names[(ScopeKind.COMPANY, str(company.id))] = company.name
    if ScopeKind.DOMAIN in kinds:
        for domain in await tenant_domain_repository.list_in_ring_order(session, caller.tenant_id):
            names[(ScopeKind.DOMAIN, domain.key)] = domain.name
    return names


def _assignment(
    assignment: GroupRole,
    group_name: str,
    scope_names: dict[tuple[ScopeKind, str | None], str],
) -> RoleAssignment:
    role = contract_role(assignment.role)
    assert role is not None
    return RoleAssignment(
        id=assignment.id,
        group=MeGroupRef(id=assignment.group_id, name=group_name),
        role=role,
        scope=_scope(assignment, scope_names),
        # Version 1 does not record who gave a role to a group.
        granted_by=None,
        granted_at=assignment.created_at,
    )


def _scope(
    assignment: GroupRole, scope_names: dict[tuple[ScopeKind, str | None], str]
) -> RoleScope:
    """A tenant scope is the organization, a company scope its ontology, and a domain scope the
    domain products of that domain, named by the domain."""
    if assignment.scope_kind is ScopeKind.COMPANY:
        company_id = assignment.scope_company_id
        return RoleScope(
            kind="ontology",
            id=company_id,
            name=scope_names[(ScopeKind.COMPANY, str(company_id))],
        )
    if assignment.scope_kind is ScopeKind.DOMAIN:
        return RoleScope(
            kind="domain_product",
            id=None,
            name=scope_names[(ScopeKind.DOMAIN, assignment.scope_domain_key)],
        )
    return RoleScope(kind="organization", id=None, name=scope_names[(ScopeKind.TENANT, None)])
