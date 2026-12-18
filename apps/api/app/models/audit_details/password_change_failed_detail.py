"""The detail of `password_change_failed`: why the change was refused."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel

PasswordChangeFailedReason = Literal["current_password_incorrect", "policy"]


class PasswordChangeFailedDetail(ApiModel):
    kind: Literal["password_change_failed"] = "password_change_failed"
    reason: PasswordChangeFailedReason
