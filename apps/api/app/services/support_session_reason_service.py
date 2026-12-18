"""The reason of a support session: written to its own erasable row, named in both audit logs
by its identifier, and read back when a log is served.

A stored `support_session_started` detail is `{kind, reasonId, minutes}`; the served detail is
`{kind, reason, minutes}`, `reason` read from the row and null once the row is erased or cannot
be read. An entry written before the reason had its own row holds `{kind, reason, minutes}`
with the text; it is served as stored, since neither log can be changed.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterable, Mapping
from typing import Any

from pydantic import TypeAdapter
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_details.support_session_started_detail import (
    SupportSessionStartedDetail,
)
from app.models.audit_details.support_session_started_record import (
    SupportSessionStartedRecord,
)
from app.repositories import support_session_reason_repository

logger = logging.getLogger(__name__)

KIND = "support_session_started"
REASON_ID = "reasonId"


async def record(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    account_id: uuid.UUID,
    reason: str,
    minutes: int,
) -> SupportSessionStartedRecord:
    """Write the reason's row; the detail both logs store for the start, naming the row."""
    row = await support_session_reason_repository.create(
        session, tenant_id=tenant_id, account_id=account_id, reason=reason
    )
    return SupportSessionStartedRecord(reason_id=row.id, minutes=minutes)


async def texts(
    session: AsyncSession, stored: Iterable[dict[str, Any] | None]
) -> dict[uuid.UUID, str | None]:
    """The reason of every stored detail that names one, read with the session's rights."""
    return await support_session_reason_repository.texts(
        session, {_reason_id(d) for d in stored if d is not None and _names_a_reason(d)}
    )


def served[D](
    stored: dict[str, Any] | None, reasons: Mapping[uuid.UUID, str | None], adapter: TypeAdapter[D]
) -> D | SupportSessionStartedDetail | None:
    """The detail as the API serves it; a reason not in `reasons` is null."""
    if stored is None:
        return None
    if _names_a_reason(stored):
        record = SupportSessionStartedRecord.model_validate(stored)
        return SupportSessionStartedDetail(
            reason=reasons.get(record.reason_id), minutes=record.minutes
        )
    return adapter.validate_python(stored)


def _names_a_reason(stored: dict[str, Any]) -> bool:
    return stored.get("kind") == KIND and REASON_ID in stored


def _reason_id(stored: dict[str, Any]) -> uuid.UUID:
    return SupportSessionStartedRecord.model_validate(stored).reason_id
