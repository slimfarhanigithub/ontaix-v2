"""The evidence of a concept (`/v2`): every proposal that created or changed it."""

from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, Request

from app.auth import CallerDependency, SessionDependency
from app.models.api.concept_evidence import ConceptEvidence
from app.models.api.page import PageOf
from app.services import concept_evidence_service
from app.utilities.listing import parse_list_query

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Ontologies"])


@router.get("/concepts/{concept_id}/evidence", response_model=PageOf[ConceptEvidence])
async def list_concept_evidence(
    concept_id: uuid.UUID, request: Request, session: SessionDependency, caller: CallerDependency
) -> PageOf[ConceptEvidence]:
    query = parse_list_query(request.query_params, (), ())
    return await concept_evidence_service.list_evidence(session, caller, concept_id, query)
