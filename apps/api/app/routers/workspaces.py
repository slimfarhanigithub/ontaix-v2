"""Workspaces and ontologies (`/v2`): list the workspaces, list and read the ontologies, create
one."""

from __future__ import annotations

import logging
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Header, Request, status
from fastapi.responses import JSONResponse

from app.auth import CallerDependency, SessionDependency
from app.models.api.ontology import Ontology, OntologyCreate, OntologyCreated
from app.models.api.page import PageOf
from app.models.api.workspace import Workspace
from app.services import idempotency_service, ontology_service, workspace_service
from app.utilities.listing import parse_list_query

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Workspaces"])


@router.get("/workspaces", response_model=PageOf[Workspace])
async def list_workspaces(
    request: Request, session: SessionDependency, caller: CallerDependency
) -> PageOf[Workspace]:
    query = parse_list_query(
        request.query_params, workspace_service.FILTERABLE, workspace_service.SORTABLE
    )
    return await workspace_service.list_workspaces(session, caller, query)


@router.get("/ontologies", response_model=PageOf[Ontology], tags=["Ontologies"])
async def list_ontologies(
    request: Request, session: SessionDependency, caller: CallerDependency
) -> PageOf[Ontology]:
    query = parse_list_query(
        request.query_params, ontology_service.FILTERABLE, ontology_service.SORTABLE
    )
    return await ontology_service.list_ontologies(session, caller, query)


@router.get("/ontologies/{ontology_id}", response_model=Ontology, tags=["Ontologies"])
async def get_ontology(
    ontology_id: uuid.UUID, session: SessionDependency, caller: CallerDependency
) -> Ontology:
    return await ontology_service.get_ontology(session, caller, ontology_id)


@router.post(
    "/workspaces/{workspace_id}/ontologies",
    response_model=OntologyCreated,
    status_code=status.HTTP_201_CREATED,
    tags=["Ontologies"],
)
async def create_ontology(
    workspace_id: uuid.UUID,
    body: OntologyCreate,
    session: SessionDependency,
    caller: CallerDependency,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
) -> JSONResponse:
    async def change() -> Any:
        created = await ontology_service.create_ontology(session, caller, workspace_id, body)
        return created.model_dump(mode="json", by_alias=True)

    answer = await idempotency_service.run(
        session,
        caller,
        "createOntology",
        idempotency_key,
        {"workspaceId": str(workspace_id), "body": body.model_dump(mode="json", by_alias=True)},
        change,
        status=status.HTTP_201_CREATED,
    )
    return JSONResponse(answer.body, status_code=answer.status)
