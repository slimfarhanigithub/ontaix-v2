"""The detail of an audit entry, one shape per kind.

`PlatformAuditDetail` is what a platform entry carries, its `kind` equal to the entry's action;
the organization's copy of a platform entry carries the same. `AuditDetail` adds the setting
change of the organization's own log.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, TypeAdapter

from app.models.audit_details.account_updated_detail import AccountUpdatedDetail
from app.models.audit_details.organization_company_mode_detail import (
    OrganizationCompanyModeDetail,
)
from app.models.audit_details.organization_created_detail import OrganizationCreatedDetail
from app.models.audit_details.organization_exited_detail import OrganizationExitedDetail
from app.models.audit_details.organization_renamed_detail import OrganizationRenamedDetail
from app.models.audit_details.password_change_failed_detail import PasswordChangeFailedDetail
from app.models.audit_details.setting_changed_detail import SettingChangedDetail
from app.models.audit_details.sign_in_failed_detail import SignInFailedDetail
from app.models.audit_details.sign_in_locked_detail import SignInLockedDetail
from app.models.audit_details.support_session_ended_detail import SupportSessionEndedDetail
from app.models.audit_details.support_session_started_detail import (
    SupportSessionStartedDetail,
)

PlatformAuditDetail = Annotated[
    SignInFailedDetail
    | SignInLockedDetail
    | PasswordChangeFailedDetail
    | AccountUpdatedDetail
    | OrganizationCreatedDetail
    | OrganizationRenamedDetail
    | OrganizationCompanyModeDetail
    | SupportSessionStartedDetail
    | SupportSessionEndedDetail
    | OrganizationExitedDetail,
    Field(discriminator="kind"),
]

AuditDetail = Annotated[
    SignInFailedDetail
    | SignInLockedDetail
    | PasswordChangeFailedDetail
    | AccountUpdatedDetail
    | OrganizationCreatedDetail
    | OrganizationRenamedDetail
    | OrganizationCompanyModeDetail
    | SupportSessionStartedDetail
    | SupportSessionEndedDetail
    | OrganizationExitedDetail
    | SettingChangedDetail,
    Field(discriminator="kind"),
]

PLATFORM_AUDIT_DETAIL: TypeAdapter[PlatformAuditDetail] = TypeAdapter(PlatformAuditDetail)
AUDIT_DETAIL: TypeAdapter[AuditDetail] = TypeAdapter(AuditDetail)
