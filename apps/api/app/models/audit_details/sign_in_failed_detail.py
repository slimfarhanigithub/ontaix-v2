"""The detail of `sign_in_failed`: why the sign-in was refused."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel

SignInFailedReason = Literal["invalid_credentials", "no_organization"]


class SignInFailedDetail(ApiModel):
    """`invalid_credentials` covers a wrong password, an unknown email and a disabled account or
    organization, which the person is told alike."""

    kind: Literal["sign_in_failed"] = "sign_in_failed"
    reason: SignInFailedReason
