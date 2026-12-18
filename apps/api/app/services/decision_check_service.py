"""Whether a caller may approve a proposal now, and who may: the one check behind approve,
second approve, approve all, reject all and the `decision` of every proposal answer.

A decided proposal is `decided`. A caller without an approving role in every scope the proposal
is decided in is `not_approver` when the owners of a domain product could decide it, and
`governor_needed` when only a Governor can (a proposal of the tenant or of a whole ontology,
outside any domain product). Under four-eyes (the setting `twoApprovers`) the proposer gives
none of the approvals its proposal needs (`own_proposal`), and the approver who gave the first
of two approvals gives no second (`same_approver`): both are `four_eyes`. Whether the proposal
is ready is its own field, `ready`, and not part of this check.
"""

from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING, Literal

from app.auth import Caller
from app.models.api.proposal_decision import DecisionApprover, ProposalDecision
from app.models.storage.base import ProposalState
from app.models.storage.proposal import Proposal
from app.utilities.permissions import can_approve

if TYPE_CHECKING:
    # The view builds each proposal answer with this check, so it is imported for types only.
    from app.services.ontology_view_service import OntologyView

logger = logging.getLogger(__name__)

OPEN_STATES = frozenset({ProposalState.PENDING, ProposalState.HALF_APPROVED})
GOVERNORS = DecisionApprover(kind="governors")


def check(caller: Caller, view: OntologyView, proposal: Proposal) -> ProposalDecision:
    """The caller's decision on the proposal, from the view the request loaded."""
    if proposal.state not in OPEN_STATES:
        return ProposalDecision(can_decide=False, reason="decided", approvers=[])
    approvers = _approvers(view, proposal)
    if not all(can_approve(caller.grants, scope) for scope in view.proposal_scopes(proposal)):
        reason = "not_approver" if len(approvers) > 1 else "governor_needed"
        return ProposalDecision(can_decide=False, reason=reason, approvers=approvers)
    if four_eyes_refusal(caller, view, proposal) is not None:
        return ProposalDecision(can_decide=False, reason="four_eyes", approvers=approvers)
    return ProposalDecision(can_decide=True, reason=None, approvers=approvers)


def four_eyes_refusal(
    caller: Caller, view: OntologyView, proposal: Proposal
) -> Literal["own_proposal", "same_approver"] | None:
    """The problem code of an approval four-eyes refuses to the caller, or None."""
    four_eyes = bool(view.settings and view.settings.two_approvers)
    if four_eyes and proposal.proposer_user_id == caller.user_id:
        return "own_proposal"
    if proposal.state is ProposalState.HALF_APPROVED and _first_approver(view, proposal) == (
        caller.user_id
    ):
        return "same_approver"
    return None


def _approvers(view: OntologyView, proposal: Proposal) -> list[DecisionApprover]:
    """The owners of each domain product the proposal is decided in, then the Governors."""
    owners: list[DecisionApprover] = []
    for scope in view.proposal_scopes(proposal):
        if scope.company_id is None or scope.domain_key is None:
            continue
        product = view.domain_product_by_key(scope.company_id, scope.domain_key)
        if product is None or any(o.domain_product_id == product.id for o in owners):
            continue
        owners.append(
            DecisionApprover(
                kind="domain_product_owners",
                domain_product_id=product.id,
                domain_product_name=view.domains[product.template_key].name,
            )
        )
    return [*owners, GOVERNORS]


def _first_approver(view: OntologyView, proposal: Proposal) -> uuid.UUID | None:
    approvals = view.approvals.get(proposal.id, [])
    return approvals[0].user_id if approvals else None
