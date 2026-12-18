"""The detail of `organization_exited`: why the super admin's access to the organization ended."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel

OrganizationExitCause = Literal[
    "left",
    "signed_out",
    "session_expired",
    "access_expired",
    "password_changed",
    "password_reset",
    "account_disabled",
    "organization_disabled",
    "session_limit",
    "role_revoked",
]


class OrganizationExitedDetail(ApiModel):
    """`access_expired`: the 60 minutes of access ended."""

    kind: Literal["organization_exited"] = "organization_exited"
    cause: OrganizationExitCause
