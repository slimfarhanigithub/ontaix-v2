"""The actions of the platform audit log; an organization's `auth` or `platform` entry names the
one it mirrors."""

from __future__ import annotations

from typing import Literal

PlatformAction = Literal[
    "sign_in",
    "sign_in_failed",
    "sign_in_locked",
    "organization_chosen",
    "sign_out",
    "session_expired",
    "password_changed",
    "password_change_failed",
    "password_reset",
    "account_created",
    "account_updated",
    "account_disabled",
    "account_enabled",
    "membership_added",
    "membership_removed",
    "organization_created",
    "organization_renamed",
    "organization_company_mode",
    "organization_disabled",
    "organization_enabled",
    "support_session_started",
    "support_session_ended",
    "organization_entered",
    "organization_exited",
    "super_admin_created",
    "super_admin_password_set",
]
