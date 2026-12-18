"""The detail of `support_session_ended`: why the read-only session ended."""

from __future__ import annotations

from typing import Literal

from app.models.api.base import ApiModel

SupportSessionEndCause = Literal["ended_by_operator", "expired", "entered_organization"]


class SupportSessionEndedDetail(ApiModel):
    """`entered_organization`: the operator ended it to enter the organization with every role."""

    kind: Literal["support_session_ended"] = "support_session_ended"
    cause: SupportSessionEndCause
