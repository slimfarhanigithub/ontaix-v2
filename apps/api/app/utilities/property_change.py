"""The property an `edit_property` or `remove_property` proposal changes, read from its stored
payload.

The payload holds `conceptId`, `attributeId`, `before` (the property's name and type when the
proposal was created) and, for `edit_property`, `propertyName` and `attributeType`: the name and
the type the property has once the proposal is applied.
"""

from __future__ import annotations

import uuid

from app.models.api.property_change import PropertyChange, PropertyState
from app.models.storage.attribute import Attribute
from app.models.storage.base import ChangeKind, ProposalState
from app.models.storage.concept import Concept
from app.models.storage.proposal import Proposal

PROPERTY_KINDS = frozenset({ChangeKind.EDIT_PROPERTY, ChangeKind.REMOVE_PROPERTY})
OPEN_STATES = frozenset({ProposalState.PENDING, ProposalState.HALF_APPROVED})
BEFORE_KEY = "before"


def changed_property(proposal: Proposal) -> tuple[uuid.UUID, uuid.UUID] | None:
    """The concept and the attribute a property change names; None for any other proposal."""
    if proposal.change_kind not in PROPERTY_KINDS:
        return None
    payload = proposal.payload or {}
    concept_id, attribute_id = payload.get("conceptId"), payload.get("attributeId")
    if not concept_id or not attribute_id:
        return None
    return uuid.UUID(str(concept_id)), uuid.UUID(str(attribute_id))


def property_change(proposal: Proposal, concept: Concept | None) -> PropertyChange | None:
    """The typed change of a property proposal whose concept is known; None otherwise."""
    names = changed_property(proposal)
    payload = proposal.payload or {}
    if names is None or concept is None or BEFORE_KEY not in payload:
        return None
    concept_id, attribute_id = names
    after = None
    if proposal.change_kind is ChangeKind.EDIT_PROPERTY:
        after = PropertyState(name=payload["propertyName"], type=payload["attributeType"])
    return PropertyChange(
        kind=proposal.change_kind.value,
        concept_id=concept_id,
        concept_label=concept.label,
        attribute_id=attribute_id,
        before=PropertyState.model_validate(payload[BEFORE_KEY]),
        after=after,
    )


def property_changed(proposal: Proposal, attribute: Attribute | None) -> bool:
    """The property is gone or is no longer the `before` the proposal recorded."""
    payload = proposal.payload or {}
    if changed_property(proposal) is None or BEFORE_KEY not in payload:
        return False
    if attribute is None:
        return True
    before = payload[BEFORE_KEY]
    return (attribute.name, attribute.type.value) != (before["name"], before["type"])


def property_uses(proposal: Proposal, open_proposals: list[Proposal]) -> list[Proposal]:
    """The other open proposals that change or remove the same property."""
    names = changed_property(proposal)
    if names is None:
        return []
    return [
        other
        for other in open_proposals
        if other.id != proposal.id
        and other.state in OPEN_STATES
        and changed_property(other) == names
    ]
