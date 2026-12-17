"""Companies, the v1 name of ontologies: reads, the deprecated creation path, the model language
and removal proposals."""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.actor import Actor
from app.models.api.company import Company as CompanyDto
from app.models.api.company import CompanyCreate, CompanyCreated, CompanyLanguage
from app.models.api.drafts import ChangeDraft, ChangePayload
from app.models.api.proposal import Proposal as ProposalDto
from app.models.storage.company import Company
from app.repositories import (
    company_repository,
)
from app.services import (
    audit_service,
    ontology_service,
    outbox_service,
    proposal_service,
    workspace_service,
)
from app.services.ontology_view_service import OntologyView, load_view
from app.services.rate_limit_service import charge_proposals
from app.utilities.artefact_visibility import readable_proposal
from app.utilities.language import LANGUAGE_NAMES
from app.utilities.permissions import can_manage, can_read
from app.utilities.problems import forbidden, not_found

logger = logging.getLogger(__name__)

SYSTEM_ACTOR = Actor(kind="system")


def readable_companies(caller: Caller, view: OntologyView) -> list[Company]:
    """Live companies of the tenant the caller may read, in display order."""
    return sorted(
        (
            c
            for c in view.companies.values()
            if c.dying_at is None and can_read(caller.grants, c.id)
        ),
        key=lambda c: c.position,
    )


async def list_companies(session: AsyncSession, caller: Caller) -> list[CompanyDto]:
    view = await load_view(session, caller.tenant_id)
    return [view.company_dto(c) for c in readable_companies(caller, view)]


async def get_company(session: AsyncSession, caller: Caller, company_id: uuid.UUID) -> CompanyDto:
    view = await load_view(session, caller.tenant_id)
    company = view.companies.get(company_id)
    if company is None or company.dying_at is not None:
        raise not_found("company")
    if not can_read(caller.grants, company.id):
        raise forbidden("You may not read this company")
    return view.company_dto(company)


async def create_company(
    session: AsyncSession, caller: Caller, body: CompanyCreate
) -> CompanyCreated:
    """Deprecated v1 path of `POST /workspaces/{id}/ontologies`: an empty ontology in the
    organization's first workspace, answered in the v1 shape. `root` is the ontology's root
    handle, whose id is the ontology's: a draft born from it is a top-level concept."""
    workspace = await workspace_service.first_workspace(session, caller.tenant_id)
    view = await load_view(session, caller.tenant_id)
    company = await ontology_service.create(
        session, caller, view, workspace.id, body.name, body.sub, body.language
    )
    root = view.root_of(company.id)
    assert root is not None
    return CompanyCreated(
        company=view.company_dto(company), root=view.concept_dto(root), proposals=[]
    )


async def set_language(
    session: AsyncSession, caller: Caller, company_id: uuid.UUID, body: CompanyLanguage
) -> CompanyDto:
    """The company's model language: immediate and audited (kind `company`), a company setting
    and not a proposal; Administrator only. Existing concepts keep their labels. A language the
    company already has changes nothing and writes no entry."""
    if not can_manage(caller.grants):
        raise forbidden("Changing a company's language requires Administrator")
    view = await load_view(session, caller.tenant_id)
    company = view.companies.get(company_id)
    if company is None or company.dying_at is not None:
        raise not_found("company")
    if company.language == body.language:
        return view.company_dto(company)
    await company_repository.set_language(session, company, body.language)
    dto = view.company_dto(company)
    await audit_service.record(
        session,
        caller.tenant_id,
        caller.actor,
        "company",
        f"{company.name} language set to {LANGUAGE_NAMES[body.language]}",
        True,
        company_ids=[company.id],
    )
    await outbox_service.emit(
        session,
        caller.tenant_id,
        caller.actor,
        "company.updated",
        {"company": dto.model_dump(mode="json", by_alias=True), "fields": ["language"]},
        company_ids=[company.id],
    )
    return dto


async def propose_remove_company(
    session: AsyncSession, caller: Caller, company_id: uuid.UUID
) -> ProposalDto:
    await charge_proposals(caller)
    view = await load_view(session, caller.tenant_id)
    company = view.companies.get(company_id)
    if company is None or company.dying_at is not None:
        raise not_found("company")
    draft = ChangeDraft(change_kind="remove_company", payload=ChangePayload(company_id=company_id))
    proposal = await proposal_service.create(session, caller, view, draft)
    return readable_proposal(
        caller.grants, view.proposal_dto(proposal, view.proposal_artefacts(proposal))
    )
