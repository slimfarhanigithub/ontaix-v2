"""Ontologies: the ontology items of a workspace, listed and created.

An ontology is an item of type ontology: its item holds the workspace, the name and what it
describes; its `ontology` row (the v1 company, with its id) holds the rest. Creation is
immediate and audited, like the v1 company it replaces: an empty ontology with one domain
product per organization domain and no concept. Nothing is proposed for it on creation.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.item import Item as ItemDto
from app.models.api.ontology import (
    DomainProductSummary,
    OntologyCounts,
    OntologyCreate,
    OntologyCreated,
)
from app.models.api.ontology import Ontology as OntologyDto
from app.models.api.page import PageOf
from app.models.storage.base import ItemStatus, ItemType, NodeKind
from app.models.storage.company import Company
from app.models.storage.item import Item
from app.models.storage.workspace import Workspace
from app.repositories import (
    company_repository,
    domain_product_repository,
    item_repository,
    organization_settings_repository,
    tenant_settings_repository,
    workspace_repository,
)
from app.services import audit_service, domain_change_service, outbox_service
from app.services.ontology_view_service import OntologyView, load_view
from app.utilities.company_creation import COMPANY_LIMIT_DETAIL, company_creation_allowed
from app.utilities.domain_colors import next_domain_color
from app.utilities.domain_key import derive_domain_key, domain_name_problem
from app.utilities.item_family import family_of
from app.utilities.language import Language
from app.utilities.listing import ListQuery, matches_search, paginate
from app.utilities.permissions import can_manage, can_read
from app.utilities.problems import (
    ProblemError,
    bad_request,
    conflict,
    forbidden,
    not_found,
    validation_failed,
)
from app.utilities.slug import company_key

logger = logging.getLogger(__name__)


FILTERABLE = ("workspaceId",)
SORTABLE = ("name", "createdAt")
NO_DOMAIN_DETAIL = "the organization has no domain yet: create an ontology in a workspace first"


async def list_ontologies(
    session: AsyncSession, caller: Caller, query: ListQuery
) -> PageOf[OntologyDto]:
    """The live ontologies of the organization the caller may read, filtered by workspace."""
    wanted = {_uuid(v) for v in query.filters.get("workspaceId", [])}
    view = await load_view(session, caller.tenant_id)
    items = await _items(session, caller.tenant_id)
    workspaces = {
        w.id: w for w in await workspace_repository.list_for_tenant(session, caller.tenant_id)
    }
    rows = [
        ontology_dto(view, c, items[c.id], workspaces[items[c.id].workspace_id])
        for c in view.companies.values()
        if c.id in items
        and c.dying_at is None
        and can_read(caller.grants, c.id)
        and (not wanted or items[c.id].workspace_id in wanted)
        and matches_search(query.q, items[c.id].name, items[c.id].description)
    ]
    page, total = paginate(
        rows,
        query,
        {"name": lambda o: o.item.name.lower(), "createdAt": lambda o: o.item.created_at},
        "createdAt",
    )
    return PageOf[OntologyDto](items=page, page=query.page, page_size=query.page_size, total=total)


async def get_ontology(
    session: AsyncSession, caller: Caller, ontology_id: uuid.UUID
) -> OntologyDto:
    """One live ontology the caller may read."""
    view = await load_view(session, caller.tenant_id)
    company = view.companies.get(ontology_id)
    items = await _items(session, caller.tenant_id)
    if (
        company is None
        or company.dying_at is not None
        or company.id not in items
        or not can_read(caller.grants, company.id)
    ):
        raise not_found("ontology")
    workspace = await workspace_repository.get(
        session, caller.tenant_id, items[company.id].workspace_id
    )
    assert workspace is not None
    return ontology_dto(view, company, items[company.id], workspace)


async def create_ontology(
    session: AsyncSession, caller: Caller, workspace_id: uuid.UUID, body: OntologyCreate
) -> OntologyCreated:
    """The right comes first: a caller without it learns nothing of the workspace or of the
    organization's settings."""
    if not can_manage(caller.grants):
        raise forbidden("Adding an ontology requires Administrator")
    workspace = await workspace_repository.get(session, caller.tenant_id, workspace_id)
    if workspace is None:
        raise not_found("workspace")
    view = await load_view(session, caller.tenant_id)
    company = await create_with_first_domain_product(
        session,
        caller,
        view,
        workspace_id,
        body.name,
        body.description,
        body.first_domain_product.name,
    )
    items = await _items(session, caller.tenant_id)
    return OntologyCreated(
        ontology=ontology_dto(view, company, items[company.id], workspace),
        discovery_run_id=None,
    )


async def create(
    session: AsyncSession,
    caller: Caller,
    view: OntologyView,
    workspace_id: uuid.UUID,
    name: str,
    description: str,
    language: Language,
) -> Company:
    """The v1 path, `POST /v1/companies`, which names no domain: immediate and audited, the
    ontology with a domain product per domain of the organization. Refused while the
    organization holds no domain, and as `_ensure_creation_allowed` says."""
    await _ensure_creation_allowed(session, caller, view, name)
    if not view.domains:
        raise conflict("no_domain", NO_DOMAIN_DETAIL)
    company = await add_ontology(
        session,
        view,
        workspace_id,
        name,
        description,
        is_home=not view.companies,
        domain_keys=list(view.domains),
        language=language,
    )
    await _announce(session, caller, view, company, name)
    return company


async def create_with_first_domain_product(
    session: AsyncSession,
    caller: Caller,
    view: OntologyView,
    workspace_id: uuid.UUID,
    name: str,
    description: str,
    domain_name: str,
) -> Company:
    """New ontology: immediate and audited, the ontology with one domain product, the one it
    names, which is also a new domain of the organization in the next colour of the palette.
    Refused for a domain name another domain holds, and as `_ensure_creation_allowed` says."""
    await _ensure_creation_allowed(session, caller, view, name)
    problem = domain_name_problem(domain_name)
    if problem is not None:
        raise validation_failed("firstDomainProduct.name", problem)
    domain_change_service.ensure_name_free(view, domain_name, None, "firstDomainProduct.name")
    domain = await domain_change_service.create_domain(
        session,
        caller,
        view,
        key=derive_domain_key(domain_name, view.domains),
        name=domain_name,
        owner="",
        color=next_domain_color([view.effective_color(k) for k in view.domains]),
        proposal_id=None,
    )
    company = await add_ontology(
        session,
        view,
        workspace_id,
        name,
        description,
        is_home=not view.companies,
        domain_keys=[domain.key],
    )
    await _announce(session, caller, view, company, name)
    return company


async def add_ontology(
    session: AsyncSession,
    view: OntologyView,
    workspace_id: uuid.UUID,
    name: str,
    description: str,
    *,
    is_home: bool,
    domain_keys: Collection[str],
    language: Language = "en",
) -> Company:
    """Write the ontology item, its ontology row and a domain product per domain of
    `domain_keys`; no concept and no proposal."""
    item = await item_repository.create(
        session,
        view.tenant_id,
        workspace_id,
        ItemType.ONTOLOGY,
        name,
        description,
        ItemStatus.DRAFT,
    )
    position = await company_repository.next_position(session, view.tenant_id)
    company = await company_repository.create(
        session,
        view.tenant_id,
        item.id,
        key=company_key(name),
        position=position,
        is_home=is_home,
        language=language,
    )
    view.register_company(company)
    for key in domain_keys:
        product = await domain_product_repository.create(session, view.tenant_id, company.id, key)
        view.register_domain_product(product)
    return company


def ontology_dto(
    view: OntologyView, company: Company, item: Item, workspace: Workspace
) -> OntologyDto:
    concept_ids = {
        c.id
        for c in view.live_concepts()
        if c.company_id == company.id and c.kind is NodeKind.CONCEPT
    }
    relationships = sum(
        1 for r in view.live_relations() if r.a_id in concept_ids or r.b_id in concept_ids
    )
    return OntologyDto(
        item=ItemDto(
            id=item.id,
            type=item.type,
            family=family_of(ItemType(item.type)),
            workspace_id=workspace.id,
            workspace_name=workspace.name,
            folder_id=None,
            folder_path=[],
            name=item.name,
            description=item.description,
            status=item.status,
            created_at=item.created_at,
            updated_at=item.updated_at,
        ),
        domain_products=[
            DomainProductSummary(
                id=p.id,
                key=p.template_key,
                name=view.domains[p.template_key].name,
                draft_version=p.revision,
            )
            for p in view.company_domain_products(company.id)
        ],
        counts=OntologyCounts(concepts=len(concept_ids), relationships=relationships),
    )


async def _items(session: AsyncSession, tenant_id: uuid.UUID) -> dict[uuid.UUID, Item]:
    return {
        i.id: i
        for i in await item_repository.list_for_tenant(session, tenant_id, ItemType.ONTOLOGY)
    }


def _uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise bad_request(f"workspaceId is not an identifier: {value}") from exc


async def _ensure_creation_allowed(
    session: AsyncSession, caller: Caller, view: OntologyView, name: str
) -> None:
    """The organization's rules for adding an ontology: refused while its `companyCreation`
    setting is off (to every caller, as `POST /v1/companies` promises), to anyone but an
    Administrator, past the organization's limit, and for a name whose key another ontology of
    the organization holds."""
    settings = await tenant_settings_repository.get(session, caller.tenant_id)
    if settings is not None and not settings.company_creation:
        raise conflict("company_creation_disabled", "adding companies is off in the settings")
    if not can_manage(caller.grants):
        raise forbidden("Adding an ontology requires Administrator")
    mode = await organization_settings_repository.company_mode(session, caller.tenant_id)
    if not company_creation_allowed(mode, len(view.companies)):
        raise conflict("company_limit", COMPANY_LIMIT_DETAIL)
    key = company_key(name)
    if any(c.key == key for c in view.companies.values()):
        detail = f"an ontology with key {key!r} already exists"
        raise ProblemError(
            409, "duplicate_label", detail, errors=[{"field": "name", "message": detail}]
        )


async def _announce(
    session: AsyncSession, caller: Caller, view: OntologyView, company: Company, name: str
) -> None:
    """The audit entry and the `company.created` event of a new ontology."""
    root = view.root_of(company.id)
    assert root is not None
    await audit_service.record(
        session,
        caller.tenant_id,
        caller.actor,
        "company",
        f"{name} added",
        True,
        company_ids=[company.id],
    )
    await outbox_service.emit(
        session,
        caller.tenant_id,
        caller.actor,
        "company.created",
        {
            "company": view.company_dto(company).model_dump(mode="json", by_alias=True),
            "root": view.concept_dto(root).model_dump(mode="json", by_alias=True),
        },
        company_ids=[company.id],
    )
