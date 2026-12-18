"""The detail of `sign_in_locked`: whether this attempt locked the email, and for how long."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel

SignInLockedState = Literal["locked", "refused_while_locked"]


class SignInLockedDetail(ApiModel):
    kind: Literal["sign_in_locked"] = "sign_in_locked"
    state: SignInLockedState
    minutes: int = Field(ge=1)
