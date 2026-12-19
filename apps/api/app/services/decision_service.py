"""The approval state machine: approve, second-approve, reject with cascade, and the bulk runs.

Every decision is one transaction: the state change, the ontology apply, the domain product
revision bump, the audit entry and the outbox rows commit together or not at all.

Decisions of one tenant never interleave with each other or with proposal creation. Each one
first takes the tenant's decision lock, then row-locks the proposals it decides and re-reads
their state under the lock, so of two concurrent decisions on one proposal exactly one wins and
the other answers `409 proposal_decided`. A lock that is not granted in time answers
`503 busy`.
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.proposal import BulkDecisionRequest, BulkResult, DecisionResult
from app.models.decisions.decision_outcome import DecisionOutcome
from app.models.storage.base import ChangeKind, ProposalState, ProposalType
from app.models.storage.proposal import Proposal
from app.repositories import (
    concept_repository,
    domain_product_repository,
    proposal_approval_repository,
    proposal_repository,
    relation_repository,
)
from app.services import (
    audit_service,
    decision_check_service,
    decision_lock_service,
    learning_capture_service,
    outbox_service,
    property_change_service,
)
from app.services.decision_event_service import emit_proposal_event
from app.services.ontology_view_service import OntologyView, load_view
from app.services.proposal_apply_service import apply, delete_removed_company
from app.services.rejection_service import OPEN_STATES, reject_one
from app.utilities.artefact_visibility import readable_artefacts, readable_proposal
from app.utilities.clock import get_clock
from app.utilities.definition_change import changed_concept_id, definition_changed
from app.utilities.permissions import can_approve, can_read_proposal, holds_approving_role
from app.utilities.problems import conflict, forbidden, not_found
from app.utilities.proposal_relations import own_relation_ids
from app.utilities.proposal_scope import proposal_company_ids

logger = logging.getLogger(__name__)

SECOND_APPROVAL_WHY = "1 of 2 approvals · a Governor must approve too"
APPROVE_ALL_CAPTION = "All pending proposals are now part of the model."
REJECT_ALL_CAPTION = "All pending proposals were discarded."
MAX_BULK_ROUNDS = 200


async def approve(
    session: AsyncSession,
    caller: Caller,
    proposal_id: uuid.UUID,
    *,
    bulk: bool = False,
    expected_revision: int | None = None,
) -> DecisionResult:
    """Approve a proposal; on a half-approved change this completes the second approval.

    `expected_revision` is the draft revision the approver reviewed: when given and the draft
    was edited since, the approval is refused with `409 proposal_changed`.
    """
    proposal = await _load_decidable(session, caller, proposal_id)
    if expected_revision is not None and proposal.revision != expected_revision:
        raise conflict(
            "proposal_changed",
            f"the proposal was edited since revision {expected_revision}; review it again",
        )
    proposals = await proposal_repository.list_open(session, caller.tenant_id)
    view = await load_view(session, caller.tenant_id, proposals)
    _ensure_can_approve(caller, view, proposal)
    ready, wait_for = view.readiness(proposal)
    if not ready:
        raise conflict("proposal_not_ready", f"after {wait_for}")
    _ensure_definition_unchanged(view, proposal)
    property_change_service.ensure_can_apply(view, proposal, proposals)
    if proposal.state is ProposalState.HALF_APPROVED:
        outcome = await _complete_approval(session, caller, view, proposal, proposals, 2, bulk)
    elif _needs_second_approval(view, proposal):
        outcome = await _half_approve(session, caller, view, proposal, bulk)
    else:
        outcome = await _complete_approval(session, caller, view, proposal, proposals, 1, bulk)
    return _result(caller, view, proposal, outcome, proposals)


async def second_approve(
    session: AsyncSession, caller: Caller, proposal_id: uuid.UUID
) -> DecisionResult:
    proposal = await _load_decidable(session, caller, proposal_id)
    proposals = await proposal_repository.list_open(session, caller.tenant_id)
    view = await load_view(session, caller.tenant_id, proposals)
    if proposal.state is not ProposalState.HALF_APPROVED:
        raise conflict("proposal_not_half_approved", "the proposal has no first approval yet")
    _ensure_can_approve(caller, view, proposal)
    ready, wait_for = view.readiness(proposal)
    if not ready:
        raise conflict("proposal_not_ready", f"after {wait_for}")
    _ensure_definition_unchanged(view, proposal)
    property_change_service.ensure_can_apply(view, proposal, proposals)
    outcome = await _complete_approval(session, caller, view, proposal, proposals, 2, False)
    return _result(caller, view, proposal, outcome, proposals)


async def reject(
    session: AsyncSession, caller: Caller, proposal_id: uuid.UUID, reason: str | None
) -> DecisionResult:
    proposal = await _load_decidable(session, caller, proposal_id)
    proposals = await proposal_repository.list_open(session, caller.tenant_id)
    view = await load_view(session, caller.tenant_id, proposals)
    _ensure_can_reject(caller, view, proposal)
    outcome = await reject_one(session, caller, view, proposal, proposals, reason, False)
    await learning_capture_service.on_rejected(session, caller, view, proposal)
    return _result(caller, view, proposal, outcome, proposals)


async def approve_all(
    session: AsyncSession, caller: Caller, review: BulkDecisionRequest | None = None
) -> BulkResult:
    """Approve every ready proposal the caller may approve, round after round, at most 200."""
    _ensure_holds_approving_role(caller)
    proposals = await _lock_open(session, caller)
    view = await load_view(session, caller.tenant_id, proposals)
    candidates = _reviewed_candidates(caller, view, proposals, review)
    rounds = await _approve_rounds(session, caller, view, proposals, candidates)
    return _bulk_result(caller, proposals, rounds, approving=True)


async def reject_all(
    session: AsyncSession, caller: Caller, review: BulkDecisionRequest | None = None
) -> BulkResult:
    """Reject every open proposal the caller may reject; the others are counted in `remaining`."""
    _ensure_holds_approving_role(caller, "reject")
    proposals = await _lock_open(session, caller)
    view = await load_view(session, caller.tenant_id, proposals)
    candidates = _reviewed_candidates(caller, view, proposals, review)
    for proposal in list(proposals):
        if candidates is not None and proposal.id not in candidates:
            continue
        if proposal.state not in OPEN_STATES:
            continue
        if not decision_check_service.check(caller, view, proposal).can_decide:
            continue
        await reject_one(session, caller, view, proposal, proposals, None, True)
    return _bulk_result(caller, proposals, rounds=1, approving=False)


def _reviewed_candidates(
    caller: Caller,
    view: OntologyView,
    proposals: list[Proposal],
    review: BulkDecisionRequest | None,
) -> set[uuid.UUID] | None:
    """Check the visible queue under the lock before the first write.

    A reviewed child may become ready as its parent is approved. A proposal outside the
    original decision scope must never become a direct target in a later round.
    """
    if review is None:
        return None
    expected = {
        row.id: (row.revision, row.state, row.can_decide, row.ready) for row in review.reviewed
    }
    current = {
        p.id: (p.revision, p.state.value, can_decide(caller, view, p), view.readiness(p)[0])
        for p in proposals
        if can_read_proposal(caller.grants, proposal_company_ids(p))
    }
    if expected != current:
        raise conflict("proposal_queue_changed", "The list has changed. Review the changes again.")
    return {row.id for row in review.reviewed if row.can_decide}


def _bulk_result(
    caller: Caller, proposals: list[Proposal], rounds: int, *, approving: bool
) -> BulkResult:
    """Count final states of the locked proposals, including readable cascading rejections.

    As for a single decision, hidden dependants stay out of the result. The existing
    remaining count covers all open proposals, including those outside the caller's scope.
    """
    approved = rejected = remaining = 0
    for proposal in proposals:
        if proposal.state in OPEN_STATES:
            remaining += 1
        elif can_read_proposal(caller.grants, proposal_company_ids(proposal)):
            if proposal.state is ProposalState.APPROVED:
                approved += 1
            elif proposal.state is ProposalState.REJECTED:
                rejected += 1

    if approving and rejected:
        caption = f"Approved: {approved} · Rejected: {rejected}"
    elif approving:
        caption = APPROVE_ALL_CAPTION if approved and not remaining else f"Approved: {approved}"
    else:
        caption = REJECT_ALL_CAPTION if rejected and not remaining else f"Rejected: {rejected}"
    return BulkResult(
        approved=approved, rejected=rejected, rounds=rounds, remaining=remaining, caption=caption
    )


async def approve_ready(
    session: AsyncSession,
    caller: Caller,
    view: OntologyView,
    proposals: list[Proposal],
    candidate_ids: set[uuid.UUID],
    limit: int,
) -> int:
    """Approve, parents first and round after round, the candidates that are open, ready and
    within the caller's approval scope, until `limit` are approved; returns how many were.

    The caller holds the tenant decision lock and `proposals` are the open proposals it locked.
    A candidate that needs a second approver is left for a single decision.
    """
    approved = 0
    progressed = True
    while progressed and approved < limit:
        progressed = False
        for proposal in list(proposals):
            if approved >= limit:
                break
            if proposal.id not in candidate_ids or proposal.state is not ProposalState.PENDING:
                continue
            if not can_decide(caller, view, proposal) or _needs_second_approval(view, proposal):
                continue
            if _decided_alone(proposal):
                continue
            if not view.readiness(proposal)[0] or _stale(view, proposal, proposals):
                continue
            await _complete_approval(session, caller, view, proposal, proposals, 1, True)
            approved += 1
            progressed = True
    return approved


def can_decide(caller: Caller, view: OntologyView, proposal: Proposal) -> bool:
    """The caller's approval of the open proposal would be accepted now, four-eyes included."""
    return decision_check_service.check(caller, view, proposal).can_decide


def may_approve(caller: Caller, view: OntologyView, proposal: Proposal) -> bool:
    """The caller may approve the proposal alone: an approving role in its scope."""
    return _may_approve(caller, view, proposal)


async def _load_decidable(
    session: AsyncSession, caller: Caller, proposal_id: uuid.UUID
) -> Proposal:
    """Lock the tenant's decisions and the proposal row, then check its state under the lock."""
    await decision_lock_service.acquire(session, caller.tenant_id)
    proposal = await proposal_repository.get_for_update(session, caller.tenant_id, proposal_id)
    if proposal is None:
        raise not_found("proposal")
    if proposal.state not in OPEN_STATES:
        raise conflict("proposal_decided", f"the proposal is already {proposal.state.value}")
    return proposal


async def _lock_open(session: AsyncSession, caller: Caller) -> list[Proposal]:
    await decision_lock_service.acquire(session, caller.tenant_id)
    return await proposal_repository.lock_open(session, caller.tenant_id)


def _decided_alone(proposal: Proposal) -> bool:
    """A model reset is approved only by its own decision, never by a bulk approval."""
    return proposal.change_kind is ChangeKind.RESET_MODEL


def _may_approve(caller: Caller, view: OntologyView, proposal: Proposal) -> bool:
    """An approving role in every scope the proposal is decided in."""
    return all(can_approve(caller.grants, scope) for scope in view.proposal_scopes(proposal))


def _ensure_can_approve(caller: Caller, view: OntologyView, proposal: Proposal) -> None:
    """Refuse the approval `decision_check_service` refuses, with its problem."""
    decision = decision_check_service.check(caller, view, proposal)
    if decision.reason == "four_eyes":
        if decision_check_service.four_eyes_refusal(caller, view, proposal) == "own_proposal":
            raise conflict("own_proposal", "Another person approves your own proposal")
        raise conflict("same_approver", "The same person cannot give both approvals")
    if decision.reason == "decided":
        raise conflict("proposal_decided", f"the proposal is already {proposal.state.value}")
    if not decision.can_decide:
        _refuse_role(caller, "approve")


def _ensure_definition_unchanged(view: OntologyView, proposal: Proposal) -> None:
    """Nobody overwrites a definition they did not see: an `edit_definition` is refused once
    the concept's definition is no longer the one its proposer saw."""
    if _stale_definition(view, proposal):
        raise conflict("definition_changed", "the definition changed since this proposal was made")


def _stale_definition(view: OntologyView, proposal: Proposal) -> bool:
    concept_id = changed_concept_id(proposal)
    concept = view.concepts.get(concept_id) if concept_id else None
    return definition_changed(proposal, concept)


def _stale(view: OntologyView, proposal: Proposal, open_proposals: list[Proposal]) -> bool:
    """A bulk approval leaves pending a change whose definition or property moved since it was
    proposed, and a property change that `property_change_service.blocked` refuses."""
    return _stale_definition(view, proposal) or (
        property_change_service.blocked(view, proposal, open_proposals) is not None
    )


def _ensure_can_reject(caller: Caller, view: OntologyView, proposal: Proposal) -> None:
    """A rejection needs an approving role in every scope of the proposal; the first approver
    of a change may still reject it."""
    if not _may_approve(caller, view, proposal):
        _refuse_role(caller, "reject")


def _refuse_role(caller: Caller, verb: str) -> None:
    if not holds_approving_role(caller.grants):
        raise forbidden(f"Only a Governor or Owner can {verb}")
    raise forbidden(f"Your roles do not let you {verb} proposals in this scope")


def _ensure_holds_approving_role(caller: Caller, verb: str = "approve") -> None:
    if not holds_approving_role(caller.grants):
        raise forbidden(f"Only a Governor or Owner can {verb}")


def _needs_second_approval(view: OntologyView, proposal: Proposal) -> bool:
    return bool(
        view.settings
        and view.settings.two_approvers
        and proposal.type is ProposalType.CHANGE
        and proposal.state is ProposalState.PENDING
    )


def _first_approver(view: OntologyView, proposal: Proposal) -> uuid.UUID | None:
    approvals = view.approvals.get(proposal.id, [])
    return approvals[0].user_id if approvals else None


async def _half_approve(
    session: AsyncSession, caller: Caller, view: OntologyView, proposal: Proposal, bulk: bool
) -> DecisionOutcome:
    approval = await proposal_approval_repository.create(
        session, caller.tenant_id, proposal.id, 1, caller.user_id
    )
    view.register_approval(approval)
    why = f"{proposal.why} · {SECOND_APPROVAL_WHY}" if proposal.why else SECOND_APPROVAL_WHY
    await proposal_repository.mark_half_approved(session, proposal, why)
    audit = await audit_service.record(
        session,
        caller.tenant_id,
        caller.actor,
        proposal.type.value,
        f"{proposal.title} · 1 of 2 approvals",
        True,
        proposal.id,
        company_ids=proposal_company_ids(proposal),
        domain_key=view.proposal_domain_key(proposal),
        origin=proposal.origin,
    )
    outcome = DecisionOutcome(artefacts=view.proposal_artefacts(proposal), audit=audit)
    await emit_proposal_event(
        session, caller, view, proposal, "proposal.half_approved", outcome, bulk
    )
    return outcome


async def _complete_approval(
    session: AsyncSession,
    caller: Caller,
    view: OntologyView,
    proposal: Proposal,
    open_proposals: list[Proposal],
    ordinal: int,
    bulk: bool,
) -> DecisionOutcome:
    if ordinal == 2 and _first_approver(view, proposal) == caller.user_id:
        raise conflict("same_approver", "The same person cannot give both approvals")
    approval = await proposal_approval_repository.create(
        session, caller.tenant_id, proposal.id, ordinal, caller.user_id
    )
    view.register_approval(approval)
    await proposal_repository.mark_decided(
        session, proposal, ProposalState.APPROVED, get_clock().now()
    )
    await _clear_pending(session, view, proposal)
    previous_label = learning_capture_service.label_before(view, proposal)
    outcome = await apply(session, caller, view, proposal, open_proposals, bulk)
    await learning_capture_service.on_approved(
        session, caller, view, proposal, previous_label, bulk
    )
    if proposal.domain_product_id and proposal.domain_product_id in view.domain_products:
        product = view.domain_products[proposal.domain_product_id]
        await domain_product_repository.bump_revision(session, product)
        dto = view.domain_product_dto(product)
        others = [p for p in outcome.artefacts.domain_products if p.id != product.id]
        outcome.artefacts.domain_products = [dto, *others]
        await outbox_service.emit(
            session,
            caller.tenant_id,
            caller.actor,
            "domain_product.changed",
            {"domainProduct": dto.model_dump(mode="json", by_alias=True), "fields": ["revision"]},
            company_ids=[product.company_id],
            bulk=bulk,
        )
    outcome.caption = proposal.caption
    outcome.audit = await audit_service.record(
        session,
        caller.tenant_id,
        caller.actor,
        proposal.type.value,
        proposal.title,
        True,
        proposal.id,
        company_ids=proposal_company_ids(proposal),
        domain_key=view.proposal_domain_key(proposal),
        origin=proposal.origin,
    )
    await emit_proposal_event(session, caller, view, proposal, "proposal.approved", outcome, bulk)
    await delete_removed_company(session, caller, view, outcome)
    return outcome


async def _clear_pending(session: AsyncSession, view: OntologyView, proposal: Proposal) -> None:
    if proposal.concept_id and proposal.concept_id in view.concepts:
        await concept_repository.clear_pending(session, view.concepts[proposal.concept_id])
    for rid in own_relation_ids(proposal):
        if rid in view.relations:
            await relation_repository.clear_pending(session, view.relations[rid])


async def _approve_rounds(
    session: AsyncSession,
    caller: Caller,
    view: OntologyView,
    proposals: list[Proposal],
    candidates: set[uuid.UUID] | None,
) -> int:
    rounds = 0
    while rounds < MAX_BULK_ROUNDS:
        progressed = False
        for proposal in list(proposals):
            if candidates is not None and proposal.id not in candidates:
                continue
            if not decision_check_service.check(caller, view, proposal).can_decide:
                continue
            if _decided_alone(proposal):
                continue
            if not view.readiness(proposal)[0] or _stale(view, proposal, proposals):
                continue
            if proposal.state is ProposalState.HALF_APPROVED:
                await _complete_approval(session, caller, view, proposal, proposals, 2, True)
            elif _needs_second_approval(view, proposal):
                await _half_approve(session, caller, view, proposal, True)
                continue
            else:
                await _complete_approval(session, caller, view, proposal, proposals, 1, True)
            progressed = True
        rounds += 1
        if not progressed:
            break
    return rounds


def _result(
    caller: Caller,
    view: OntologyView,
    proposal: Proposal,
    outcome: DecisionOutcome,
    open_proposals: list[Proposal],
) -> DecisionResult:
    """The response: unreadable cascaded proposals and unreadable artefact rows are left out."""
    readable = {
        p.id for p in open_proposals if can_read_proposal(caller.grants, proposal_company_ids(p))
    }
    artefacts = readable_artefacts(caller.grants, outcome.artefacts)
    rows = {p.id: p for p in open_proposals}
    return DecisionResult(
        proposal=view.proposal_answer(caller, proposal, artefacts),
        artefacts=artefacts,
        cascaded=[
            readable_proposal(caller.grants, c).model_copy(
                update={"decision": decision_check_service.check(caller, view, rows[c.id])}
            )
            for c in outcome.cascaded
            if c.id in readable
        ],
        audit=outcome.audit,
        caption=outcome.caption,
    )
