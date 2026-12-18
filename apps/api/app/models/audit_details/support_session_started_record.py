"""The stored detail of `support_session_started`: the identifier of the reason's own row and
how long the read-only session lasts at most. The reason's text is never stored in a log."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel


class SupportSessionStartedRecord(ApiModel):
    kind: Literal["support_session_started"] = "support_session_started"
    reason_id: uuid.UUID
    minutes: int = Field(ge=1)
