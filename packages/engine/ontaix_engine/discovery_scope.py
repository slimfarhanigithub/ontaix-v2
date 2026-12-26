"""Identify the tables and semantic names that one discovery request may use."""

from __future__ import annotations

from collections.abc import Iterable

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.release import table_identity


class InventoryError(ValueError):
    """Stop the complete comparison without quoting source material in the error."""


def table_names(ref: TableRef) -> set[str]:
    parts = table_identity(ref)
    if not all(parts):
        raise InventoryError("Incomplete discovery inventory.")
    # The model names a table as one dotted string. Check the string it sees
    # as well as normalized components, including spaces next to a dot.
    return {ref.qualified.lower(), ".".join(parts)}


def table_index(refs: tuple[TableRef, ...]) -> dict[str, TableRef]:
    names: dict[str, TableRef] = {}
    for ref in refs:
        for name in table_names(ref):
            if name in names:
                raise InventoryError("Ambiguous discovery inventory.")
            names[name] = ref
    return names


def _unique(names: Iterable[str]) -> bool:
    labels = [name.strip().casefold() for name in names]
    return all(labels) and len(labels) == len(set(labels))


def require_scope(scope: DiscoveryScope) -> None:
    """Reject ambiguous requests before a metadata lookup, compilation or grounding call."""
    concepts = {spec.name for spec in scope.concepts}
    if not (
        _unique(spec.name for spec in scope.concepts)
        and all(_unique(spec.properties) for spec in scope.concepts)
        and _unique(rel.name for rel in scope.relationships)
        and all(rel.from_concept in concepts and rel.to_concept in concepts for rel in scope.relationships)
    ):
        raise EngineUnavailableError("The discovery scope has ambiguous names or missing concepts.")
    try:
        table_index(scope.tables)
    except InventoryError:
        raise EngineUnavailableError("The discovery scope has incomplete or ambiguous table names.") from None
