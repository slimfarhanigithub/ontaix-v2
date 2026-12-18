"""Idempotency of the V2 changes: the `Idempotency-Key` of one call, kept 24 hours.

The key row is written in the transaction of the change, so the change and its key commit
together or not at all. This module serves the operations whose answer may be replayed
(`x-idempotency: replay`): a repeat with the same key and the same request changes nothing and
answers the first answer again. The same key with another request is
`422 idempotency_key_reused`, and a repeat while the first call is still running is
`409 idempotency_key_in_progress`. A stored answer that may not be replayed is
`409 idempotency_key_used`.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.repositories import idempotency_key_repository
from app.utilities.clock import get_clock
from app.utilities.problems import ProblemError, conflict

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Answer:
    """The status and the JSON body of a change, first given or replayed."""

    status: int
    body: Any


async def run(
    session: AsyncSession,
    caller: Caller,
    operation_id: str,
    key: str,
    request: Any,
    change: Callable[[], Awaitable[Any]],
    *,
    status: int,
) -> Answer:
    """Run `change` once for this key and request, or answer the first call again. `request` is
    the operation's input as JSON (path parameters and body); `change` returns the JSON body of
    the answer, which this operation may replay."""
    request_hash = _hash(operation_id, request)
    held = await idempotency_key_repository.get_live(
        session, caller.tenant_id, caller.actor_kind, caller.user_id, key
    )
    if held is None and await idempotency_key_repository.claim(
        session,
        caller.tenant_id,
        caller.actor_kind,
        caller.user_id,
        key,
        operation_id,
        request_hash,
        replayed=True,
    ):
        body = await change()
        await idempotency_key_repository.complete(
            session,
            caller.tenant_id,
            caller.actor_kind,
            caller.user_id,
            key,
            status,
            body,
            get_clock().now(),
        )
        return Answer(status, body)
    if held is None:
        raise conflict("idempotency_key_in_progress", "a call with this key is still running")
    if held.request_hash != request_hash or held.operation_id != operation_id:
        raise ProblemError(
            422, "idempotency_key_reused", "this Idempotency-Key was used for another request"
        )
    if held.completed_at is None or held.response_status is None:
        raise conflict("idempotency_key_in_progress", "a call with this key is still running")
    if not held.replayed:
        raise conflict("idempotency_key_used")
    return Answer(held.response_status, held.response_body)


def _hash(operation_id: str, request: Any) -> bytes:
    canonical = json.dumps(
        {"operation": operation_id, "request": request},
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).digest()
