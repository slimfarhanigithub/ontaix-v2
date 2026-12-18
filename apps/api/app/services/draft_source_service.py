"""Who drafted a teach draft, proven by the server: the records of `parse_draft`.

Each draft of `POST /teach/parse` is recorded whatever the learning switch says: who drafted it
(the grammar, `person`, or the language model, `model`), the import detail of a document
sentence, and an HMAC-SHA-256 under the deployment key of the tenant, the draft id and the
sentence it came from. The record holds no text. The draft carries `draftSource` (the record id
and the sentence) back to `POST /proposals/batch`, which sets the proposal's `draftedBy` and
`evidence` from the record and the checked sentence, never from what the client declares, and
claims the record for that proposal in the same transaction: a record makes one proposal.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.clients.db_client import platform_session, tenant_session
from app.config import get_settings
from app.models.api.drafts import DraftSource
from app.models.api.teach import TeachResult
from app.models.storage.parse_draft import ParseDraft
from app.models.storage.proposal import Proposal
from app.repositories import parse_draft_repository
from app.utilities.problems import ProblemError, conflict
from app.utilities.proposal_evidence import sentence_evidence

logger = logging.getLogger(__name__)

DRAFTED_BY_EXTRACTOR = {"rules": "person", "llm": "model"}
MAX_SENTENCE_CHARS = 4000


@dataclass(frozen=True)
class ResolvedSource:
    """A draft's checked record: who drafted it and the evidence its proposal stores."""

    ref: uuid.UUID
    ontology_id: uuid.UUID
    drafted_by: str
    evidence: dict[str, Any] | None


async def record(
    caller: Caller,
    ontology_id: uuid.UUID,
    origin: str,
    origin_detail: dict[str, Any] | None,
    source_text: str,
    result: TeachResult,
) -> None:
    """Record every draft of the result in a short transaction of its own and set its
    `draftSource`. Refuses with 503 when the deployment has no HMAC key: a draft whose drafter
    nobody could prove is never handed out."""
    if not result.drafts:
        return
    key = _key()
    rows = []
    for draft, note in zip(result.drafts, result.draft_notes, strict=True):
        draft_id = uuid.uuid4()
        sentence = _sentence_of(source_text, result, note.segment)
        rows.append(
            {
                "id": draft_id,
                "tenant_id": caller.tenant_id,
                "ontology_id": ontology_id,
                "actor_user_id": caller.user_id,
                "drafted_by": DRAFTED_BY_EXTRACTOR[note.extractor],
                "origin": origin,
                "sentence_hmac": _sign(key, caller.tenant_id, draft_id, sentence),
                "origin_detail": origin_detail,
            }
        )
        draft["draftSource"] = {"ref": str(draft_id), "sentence": sentence}
    async with tenant_session(caller.tenant_id) as session:
        await parse_draft_repository.create_many(session, rows)
        await session.commit()


async def resolve(
    session: AsyncSession, caller: Caller, drafts: list[Any]
) -> list[ResolvedSource | None]:
    """One checked record per draft, None for a draft without `draftSource`. Refuses the whole
    batch when a record is unknown, of another caller (`422 draft_ref_invalid`), expired
    (`422 draft_ref_expired`), used already or cited twice (`409 draft_ref_used`), or when the
    sentence does not match its HMAC (`422 draft_sentence_mismatch`). The ontology is checked
    by `claim`, once the proposal names it."""
    key: bytes | None = None
    seen: set[uuid.UUID] = set()
    resolved: list[ResolvedSource | None] = []
    for draft in drafts:
        source: DraftSource | None = getattr(draft, "draft_source", None)
        if source is None:
            resolved.append(None)
            continue
        key = key or _key()
        found = await parse_draft_repository.get_with_expiry(session, caller.tenant_id, source.ref)
        if found is None or found[0].actor_user_id != caller.user_id:
            raise _invalid()
        row, expired = found
        if expired:
            raise ProblemError(
                422, "draft_ref_expired", "the draft is more than 7 days old; teach it again"
            )
        if row.used_at is not None or row.id in seen:
            raise _used()
        if not hmac.compare_digest(
            row.sentence_hmac, _sign(key, caller.tenant_id, row.id, source.sentence)
        ):
            raise ProblemError(
                422, "draft_sentence_mismatch", "the sentence is not the one the draft came from"
            )
        seen.add(row.id)
        resolved.append(_resolved(row, source.sentence))
    return resolved


async def claim(
    session: AsyncSession, caller: Caller, source: ResolvedSource, proposal: Proposal
) -> None:
    """Tie the record to the proposal made from it, in the proposal's transaction: refused when
    the proposal is in another ontology, or when another request claimed the record first."""
    if proposal.company_id != source.ontology_id:
        raise _invalid()
    if not await parse_draft_repository.claim(session, caller.tenant_id, source.ref, proposal.id):
        raise _used()


async def purge_expired() -> int:
    """Delete every record past its expiry, in its own transaction."""
    async with platform_session() as session:
        deleted = await parse_draft_repository.delete_expired(session)
        await session.commit()
    return deleted


def _resolved(row: ParseDraft, sentence: str) -> ResolvedSource:
    return ResolvedSource(
        ref=row.id,
        ontology_id=row.ontology_id,
        drafted_by=row.drafted_by,
        evidence=sentence_evidence(sentence, row.origin_detail),
    )


def _sentence_of(source_text: str, result: TeachResult, segment: int | None) -> str:
    """The sentence a draft came from: its segment of a transcript, else the whole input."""
    if segment is not None and segment < len(result.segments):
        span = result.segments[segment].span
        text = source_text[span.start : span.end].strip()
        if text:
            return text[:MAX_SENTENCE_CHARS]
    return source_text.strip()[:MAX_SENTENCE_CHARS]


def _sign(key: bytes, tenant_id: uuid.UUID, draft_id: uuid.UUID, sentence: str) -> bytes:
    """HMAC-SHA-256 of the tenant id and the draft id (16 bytes each) and the sentence."""
    message = tenant_id.bytes + draft_id.bytes + sentence.encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).digest()


def _key() -> bytes:
    secret = get_settings().draft_hmac_key
    if secret is None:
        logger.error("ONTAIX_DRAFT_HMAC_KEY is not set: teach drafts cannot be recorded")
        raise ProblemError(503, "unavailable", "teaching is not configured on this deployment")
    return secret.get_secret_value().encode("utf-8")


def _invalid() -> ProblemError:
    return ProblemError(
        422, "draft_ref_invalid", "the draft was not drafted for you in this ontology"
    )


def _used() -> ProblemError:
    return conflict("draft_ref_used", "this draft was proposed already")
