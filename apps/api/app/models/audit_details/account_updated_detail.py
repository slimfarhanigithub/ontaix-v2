"""The detail of `account_updated`: which fields of the directory user changed, never their
values."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel

AccountField = Literal["name", "department", "groups"]


class AccountUpdatedDetail(ApiModel):
    kind: Literal["account_updated"] = "account_updated"
    fields: list[AccountField] = Field(min_length=1)
