"""The detail of `support_session_started` as served: the reason the operator typed, read from
its own row when the log is read and null once that row is erased, and how long the read-only
session lasts at most."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel


class SupportSessionStartedDetail(ApiModel):
    kind: Literal["support_session_started"] = "support_session_started"
    reason: str | None = Field(min_length=3, max_length=300)
    minutes: int = Field(ge=1)
