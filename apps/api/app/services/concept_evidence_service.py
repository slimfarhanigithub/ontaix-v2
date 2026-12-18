"""`GET /v2/concepts/{conceptId}/evidence`: every proposal that created or changed a concept,
newest first, with who drafted it and what from, read with the caller's rights.

The concept is answered `404` to a caller who cannot read its ontology. A proposal is listed
only when the caller may read it, as in the list of proposals; a rejected proposal keeps its
evidence and is listed with its state.
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.concept_evidence import ConceptEvidence
from app.models.api.page import PageOf
from app.repositories import proposal_repository
from app.services.ontology_view_service import load_view
from app.utilities.listing import ListQuery
from app.utilities.permissions import can_read, can_read_proposal
from app.utilities.problems import not_found
from app.utilities.proposal_scope import proposal_company_ids

logger = logging.getLogger(__name__)


async def list_evidence(
    session: AsyncSession, caller: Caller, concept_id: uuid.UUID, query: ListQuery
) -> PageOf[ConceptEvidence]:
    view = await load_view(session, caller.tenant_id)
    concept = view.concepts.get(concept_id)
    if concept is None or not can_read(caller.grants, concept.company_id):
        raise not_found("concept")
    attribute_ids = [a.id for a in view.attributes.get(concept.id, [])]
    proposals = [
        p
        for p in await proposal_repository.list_for_concept(
            session, caller.tenant_id, concept.id, attribute_ids
        )
        if can_read_proposal(caller.grants, proposal_company_ids(p))
    ]
    start = (query.page - 1) * query.page_size
    page = proposals[start : start + query.page_size]
    items = []
    for proposal in page:
        dto = view.proposal_dto(proposal)
        items.append(
            ConceptEvidence(
                proposal_id=dto.id,
                type=dto.type,
                change_kind=dto.change_kind,
                state=dto.state,
                drafted_by=dto.drafted_by,
                proposer=dto.proposer,
                created_at=dto.created_at,
                decided_at=dto.decided_at,
                evidence=dto.evidence,
            )
        )
    return PageOf[ConceptEvidence](
        items=items, page=query.page, page_size=query.page_size, total=len(proposals)
    )
