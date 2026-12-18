"""Property changes: rename or retype a property of a concept (`edit_property`), or remove it
from the model (`remove_property`).

Only an approved property is changed; one still proposed is decided as its own proposal. Any
property may be renamed; only a declared one (a name and a type, no source or value) changes
type. A property has at most one open change: a second one is refused when proposed. The
property as the proposer saw it is stored as `before`, and the approval is refused
once the property is no longer `before`, while another open proposal changes it too, or when
another property of the concept took the new name meanwhile.
Removing a property deletes it from the model only: the client's data is never touched.
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import Caller
from app.models.api.actor import Actor
from app.models.api.drafts import ChangeDraft
from app.models.api.proposal import Artefacts
from app.models.decisions.decision_outcome import DecisionOutcome
from app.models.proposals.provenance import TYPED_TEXT, Provenance
from app.models.storage.attribute import Attribute
from app.models.storage.base import AttributeState, AttributeType, ChangeKind, ProposalType
from app.models.storage.concept import Concept
from app.models.storage.proposal import Proposal
from app.repositories import attribute_repository, proposal_repository
from app.services import outbox_service
from app.services.ontology_view_service import OntologyView, attribute_dto
from app.services.proposal_store_service import ensure_can_propose, ensure_still_live, esc, store
from app.utilities.layout import CONFLICT_COLOR
from app.utilities.permissions import Scope
from app.utilities.problems import ProblemError, conflict, not_found, validation_failed
from app.utilities.property_change import (
    BEFORE_KEY,
    changed_property,
    property_changed,
    property_uses,
)

logger = logging.getLogger(__name__)

REMOVE_WHY = "removed from the model only · the client's data is not touched"


async def propose(
    session: AsyncSession,
    caller: Caller,
    proposer: Actor,
    view: OntologyView,
    draft: ChangeDraft,
    bulk: bool,
    enforce: bool,
    provenance: Provenance = TYPED_TEXT,
) -> Proposal:
    attribute, concept = _payload_property(view, draft.payload.attribute_id)
    if enforce:
        ensure_can_propose(caller, Scope(concept.company_id, view.domain_key(concept)))
    edited = _edited(view, attribute, draft) if draft.change_kind == "edit_property" else None
    await ensure_still_live(session, view, concept)
    open_changes = [
        p
        for p in await proposal_repository.list_open(session, view.tenant_id)
        if changed_property(p) == (concept.id, attribute.id)
    ]
    if open_changes:
        raise _in_use(open_changes)
    before = {"name": attribute.name, "type": attribute.type.value}
    payload: dict[str, object] = {
        "conceptId": str(concept.id),
        "attributeId": str(attribute.id),
        BEFORE_KEY: before,
    }
    property_label = f"{concept.label}.{attribute.name}"
    if edited is not None:
        name, new_type = edited
        payload |= {"propertyName": name, "attributeType": new_type.value}
        kind, color, why = ChangeKind.EDIT_PROPERTY, view.concept_color(concept), None
        title = f"Change {property_label}"
        html = (
            f"<b>{esc(concept.label)}</b>.<b>{esc(attribute.name)}</b>"
            f" <i>· {esc(attribute.type.value)}</i> becomes"
            f" <b>{esc(name)}</b> <i>· {esc(new_type.value)}</i>"
        )
        caption = f"{property_label} is now {concept.label}.{name} · {new_type.value}."
    else:
        kind, color, why = ChangeKind.REMOVE_PROPERTY, CONFLICT_COLOR, REMOVE_WHY
        title = f"Remove {property_label}"
        html = f"Remove the property <b>{esc(concept.label)}</b>.<b>{esc(attribute.name)}</b>"
        caption = f"{property_label} was removed from the model."
    return await store(
        session,
        proposer,
        view,
        type=ProposalType.CHANGE,
        change_kind=kind,
        title=title,
        color=color,
        company_id=concept.company_id,
        domain_product_id=concept.domain_product_id,
        parent_label=None,
        deps=[],
        wait_for=None,
        html=html,
        why=why,
        caption=draft.caption or caption,
        payload=payload,
        touched_company_ids=[concept.company_id],
        concept_id=None,
        relation_id=None,
        bulk=bulk,
        provenance=provenance,
    )


def ensure_can_apply(
    view: OntologyView, proposal: Proposal, open_proposals: list[Proposal]
) -> None:
    """Refuse a property change whose property moved since it was proposed (`property_changed`)
    or that another open proposal changes too (`property_in_use`, its uses named)."""
    match blocked(view, proposal, open_proposals):
        case "property_changed":
            raise conflict("property_changed", "the property changed since this proposal was made")
        case "property_in_use":
            raise _in_use(property_uses(proposal, open_proposals))
        case "duplicate_label":
            name = proposal.payload["propertyName"]
            raise conflict("duplicate_label", f"the concept already has a property named {name}")


def blocked(view: OntologyView, proposal: Proposal, open_proposals: list[Proposal]) -> str | None:
    """Why a property change cannot be applied now, as its problem code; None when it can."""
    if changed_property(proposal) is None:
        return None
    if _stale(view, proposal):
        return "property_changed"
    if property_uses(proposal, open_proposals):
        return "property_in_use"
    if _name_taken(view, proposal):
        return "duplicate_label"
    return None


async def apply(
    session: AsyncSession,
    caller: Caller,
    view: OntologyView,
    proposal: Proposal,
    open_proposals: list[Proposal],
    bulk: bool,
) -> DecisionOutcome:
    ensure_can_apply(view, proposal, open_proposals)
    names = changed_property(proposal)
    attribute = view.attribute(names[1]) if names else None
    concept = view.concepts.get(attribute.concept_id) if attribute else None
    if attribute is None or concept is None:
        raise conflict("property_changed", "the property changed since this proposal was made")
    artefacts = Artefacts()
    if proposal.change_kind is ChangeKind.EDIT_PROPERTY:
        await attribute_repository.update(
            session,
            attribute,
            name=str(proposal.payload["propertyName"]),
            type=AttributeType(proposal.payload["attributeType"]),
        )
        artefacts.attributes.append(attribute_dto(attribute))
    else:
        await attribute_repository.delete(session, attribute)
        view.forget_attribute(attribute)
    dto = view.concept_dto(concept)
    artefacts.concepts.append(dto)
    await outbox_service.emit(
        session,
        caller.tenant_id,
        caller.actor,
        "concept.changed",
        {
            "concept": dto.model_dump(mode="json", by_alias=True),
            "fields": ["attributes"],
            "proposalId": str(proposal.id),
        },
        company_ids=[concept.company_id],
        bulk=bulk,
    )
    return DecisionOutcome(artefacts=artefacts)


def _stale(view: OntologyView, proposal: Proposal) -> bool:
    names = changed_property(proposal)
    return property_changed(proposal, view.attribute(names[1]) if names else None)


def _in_use(uses: list[Proposal]) -> ProblemError:
    """`409 property_in_use`, each open proposal that changes the property named in `errors`."""
    return ProblemError(
        409,
        "property_in_use",
        "another open proposal changes this property",
        errors=[{"field": f"proposal:{use.id}", "message": use.title} for use in uses],
    )


def _name_taken(view: OntologyView, proposal: Proposal) -> bool:
    """Another property of the concept took the new name since the edit was proposed."""
    names = changed_property(proposal)
    if names is None or proposal.change_kind is not ChangeKind.EDIT_PROPERTY:
        return False
    concept_id, attribute_id = names
    existing = view.attribute_named(concept_id, str(proposal.payload["propertyName"]))
    return existing is not None and existing.id != attribute_id


def _payload_property(
    view: OntologyView, attribute_id: uuid.UUID | None
) -> tuple[Attribute, Concept]:
    if attribute_id is None:
        raise validation_failed("payload.attributeId", "attributeId is required")
    attribute = view.attribute(attribute_id)
    concept = view.concepts.get(attribute.concept_id) if attribute is not None else None
    if attribute is None or concept is None or concept.dying_at is not None:
        raise not_found("property")
    if attribute.state is not AttributeState.APPROVED:
        raise validation_failed(
            "payload.attributeId", "the property is still proposed: decide its own proposal"
        )
    return attribute, concept


def _edited(
    view: OntologyView, attribute: Attribute, draft: ChangeDraft
) -> tuple[str, AttributeType]:
    """The name and the type the property has once the edit applies, both checked."""
    payload = draft.payload
    if payload.property_name is None and payload.attribute_type is None:
        raise validation_failed("payload", "propertyName or attributeType is required")
    if payload.attribute_type is not None and not _declared(attribute):
        raise validation_failed(
            "payload.attributeType", "a property read from a source or taught keeps its type"
        )
    name = payload.property_name.lower() if payload.property_name is not None else attribute.name
    new_type = AttributeType(payload.attribute_type) if payload.attribute_type else attribute.type
    if (name, new_type) == (attribute.name, attribute.type):
        raise validation_failed("payload", "nothing changes: same name and same type")
    existing = view.attribute_named(attribute.concept_id, name)
    if existing is not None and existing.id != attribute.id:
        raise conflict("duplicate_label", f"the concept already has a property named {name}")
    return name, new_type


def _declared(attribute: Attribute) -> bool:
    """A name and a type only: no source, column, fill or value."""
    return (
        attribute.source_id is None
        and attribute.col is None
        and attribute.fill is None
        and attribute.value is None
    )
