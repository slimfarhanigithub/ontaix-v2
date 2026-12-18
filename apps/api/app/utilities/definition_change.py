"""The definition an `edit_definition` proposal changes, read from its stored payload.

The payload holds `conceptId`, `definition` (the proposed one) and `before` (the concept's
definition when the proposal was created). A payload without `before` has no record of what its
proposer saw: it serves no change and is not checked against the live definition.
"""

from __future__ import annotations

import uuid

from app.models.api.definition_change import DefinitionChange
from app.models.storage.base import ChangeKind
from app.models.storage.concept import Concept
from app.models.storage.proposal import Proposal

BEFORE_KEY = "before"


def changed_concept_id(proposal: Proposal) -> uuid.UUID | None:
    """The concept an `edit_definition` proposal changes; None for any other proposal."""
    if proposal.change_kind is not ChangeKind.EDIT_DEFINITION:
        return None
    concept_id = (proposal.payload or {}).get("conceptId")
    return uuid.UUID(str(concept_id)) if concept_id else None


def definition_change(proposal: Proposal, concept: Concept | None) -> DefinitionChange | None:
    """The typed change of an `edit_definition` proposal whose concept is known and whose
    payload recorded `before`; None otherwise."""
    payload = proposal.payload or {}
    concept_id = changed_concept_id(proposal)
    if concept_id is None or concept is None or BEFORE_KEY not in payload:
        return None
    return DefinitionChange(
        concept_id=concept_id,
        concept_label=concept.label,
        before=payload[BEFORE_KEY],
        after=payload.get("definition"),
    )


def definition_changed(proposal: Proposal, concept: Concept | None) -> bool:
    """The concept's definition is no longer the `before` the proposal recorded."""
    payload = proposal.payload or {}
    if changed_concept_id(proposal) is None or concept is None or BEFORE_KEY not in payload:
        return False
    return concept.definition != payload[BEFORE_KEY]
