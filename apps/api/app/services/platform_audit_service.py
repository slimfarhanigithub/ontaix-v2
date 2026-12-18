"""Appends to the platform audit log and, for events of an organization, to its own log.

Every sign-in event and every super admin action goes to `platform_audit_entry`. An event about
a member of an organization, or done inside one, is also written to that organization's
`audit_entry` in the same transaction: kind `auth` for a member's own sign-in, sign-out and
password events, kind `platform` for a super admin's actions (actor kind `platform`). The copy
names the action of the platform entry. An entry carries its action's structured detail, when
the action has one, and the copy carries the same. No entry ever holds a password, a token, a
hash, an email that matches no account, or text a person typed: the reason of a support session
is named by the identifier of its own row.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Any, Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api.actor import Actor
from app.models.api.platform_action import PlatformAction
from app.models.audit_details.audit_detail import PlatformAuditDetail
from app.models.audit_details.support_session_started_record import (
    SupportSessionStartedRecord,
)
from app.repositories import platform_audit_repository
from app.services import audit_service

logger = logging.getLogger(__name__)

OrganizationAuditKind = Literal["auth", "platform"]
StoredPlatformDetail = PlatformAuditDetail | SupportSessionStartedRecord


@dataclass(frozen=True)
class OrganizationCopy:
    """The organization's own entry for a platform event."""

    tenant_id: uuid.UUID
    actor: Actor
    kind: OrganizationAuditKind


async def record(
    session: AsyncSession,
    action: PlatformAction,
    ok: bool,
    what: str,
    *,
    actor_account_id: uuid.UUID | None = None,
    target_tenant_id: uuid.UUID | None = None,
    target_account_id: uuid.UUID | None = None,
    client_ip: str | None = None,
    organization: OrganizationCopy | None = None,
    detail: StoredPlatformDetail | None = None,
) -> None:
    """Append one platform entry, and the organization's copy when one is given. `detail` is
    the action's structured detail, its `kind` equal to `action`."""
    if detail is not None and detail.kind != action:
        raise ValueError(f"a {detail.kind} detail cannot describe {action}")
    await platform_audit_repository.create(
        session,
        action=action,
        ok=ok,
        what=what,
        actor_account_id=actor_account_id,
        target_tenant_id=target_tenant_id or (organization.tenant_id if organization else None),
        target_account_id=target_account_id,
        client_ip=client_ip,
        detail=_stored(detail),
    )
    if organization is not None:
        await mirror(session, organization, action, what, ok, detail)


async def mirror(
    session: AsyncSession,
    organization: OrganizationCopy,
    action: PlatformAction,
    what: str,
    ok: bool,
    detail: StoredPlatformDetail | None = None,
) -> None:
    """The organization's own entry for a platform event already recorded, naming its `action`;
    used for an event about a member of several organizations, which is mirrored into each."""
    await audit_service.record(
        session,
        organization.tenant_id,
        organization.actor,
        organization.kind,
        what,
        ok,
        company_ids=[],
        detail=detail,
        action=action,
    )


def platform_actor(account_id: uuid.UUID, name: str) -> Actor:
    """A super admin acting on an organization."""
    return Actor(kind="platform", id=account_id, name=name)


def member_actor(user_id: uuid.UUID, name: str) -> Actor:
    """A member acting on their own account."""
    return Actor(kind="user", id=user_id, name=name)


def _stored(detail: StoredPlatformDetail | None) -> dict[str, Any] | None:
    return detail.model_dump(mode="json", by_alias=True) if detail is not None else None
