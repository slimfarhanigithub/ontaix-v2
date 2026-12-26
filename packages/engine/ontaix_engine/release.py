"""Reject inconsistent caller bindings before looking up metadata or requesting a draft."""

from __future__ import annotations

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import Catalog, TableRef


def _label(name: str) -> str:
    return name.strip().casefold()


def table_identity(ref: TableRef) -> tuple[str, str, str]:
    """Compare all three name components without losing the source or schema."""
    return ref.source.strip().lower(), ref.schema_name.strip().lower(), ref.table.strip().lower()


def names_visible_binding(catalog: Catalog, missing: list[str] | tuple[str, ...]) -> bool:
    """An exact visible name cannot establish a gap. Do not infer synonyms or parse descriptions."""
    parents = {binding.concept for binding in catalog.concepts}
    names = {_label(name) for name in parents}
    names.update(_label(rel.name) for rel in catalog.relationships)
    qualified_columns: set[tuple[str, str]] = set()
    for prop in catalog.properties:
        if prop.concept in parents:
            parent, property_name = _label(prop.concept), _label(prop.property)
            names.add(property_name)
            names.add(f"{parent}.{property_name}")
            # Require the property and its column to agree on the same words.
            # SQL identifiers use lower(), preserving distinctions such as ß and ss.
            column = prop.column.lower()
            if column.isidentifier() and column == prop.property.lower().replace(" ", "_"):
                qualified_columns.add((parent, column))
    for item in missing:
        if _label(item) in names:
            return True
        qualifier, dot, field = item.strip().rpartition(".")
        if dot and (qualifier.casefold(), field.lower()) in qualified_columns:
            return True
    return False


def require_bindings(catalog: Catalog) -> None:
    """Check semantic names, physical identity and join parents without consulting a source."""
    if not _consistent(catalog):
        raise EngineUnavailableError("The release catalog has ambiguous or incomplete bindings.")


def _consistent(catalog: Catalog) -> bool:
    concepts: dict[str, TableRef] = {}
    labels: set[str] = set()
    tables: dict[tuple[str, str, str], TableRef] = {}
    columns: dict[tuple[TableRef, str], str] = {}

    def add_column(ref: TableRef, column: str) -> bool:
        # Roles may reuse a physical field, but its spelling must be unambiguous
        # under the case-insensitive lookup used to resolve drafted SQL.
        name = column.strip().lower()
        return bool(name) and columns.setdefault((ref, name), column) == column

    for binding in catalog.concepts:
        label = _label(binding.concept)
        ref = binding.table
        key = table_identity(ref)
        if not label or label in labels or not all(key) or tables.setdefault(key, ref) != ref:
            return False
        labels.add(label)
        concepts[binding.concept] = ref
        if len(set(binding.key)) != len(binding.key) or not all(add_column(ref, c) for c in binding.key):
            return False

    properties: set[tuple[str, str]] = set()
    for prop in catalog.properties:
        parent = concepts.get(prop.concept)
        if parent is None:
            # Properties from a different projection grant no columns. A spelling
            # conflict with a selected parent cannot be silently attached or dropped.
            if _label(prop.concept) in labels:
                return False
            continue
        identity = prop.concept, _label(prop.property)
        if not identity[1] or identity in properties or not add_column(parent, prop.column):
            return False
        properties.add(identity)

    relationships: set[str] = set()
    endpoints: set[tuple[TableRef, str]] = set()
    for link in catalog.relationships:
        label = _label(link.name)
        if not label or label in relationships:
            return False
        relationships.add(label)
        for concept, table, column in (
            (link.from_concept, link.from_table, link.from_column),
            (link.to_concept, link.to_table, link.to_column),
        ):
            if concepts.get(concept) != table or not add_column(table, column):
                return False
            endpoints.add((table, column.lower()))

    # Optional types cannot choose between two definitions of a join field.
    metadata: set[TableRef] = set()
    for item in catalog.tables:
        key = table_identity(item.ref)
        if item.ref in metadata or tables.setdefault(key, item.ref) != item.ref:
            return False
        metadata.add(item.ref)
        seen: set[str] = set()
        for field in item.columns:
            name = field.name.lower()
            if name in seen and (item.ref, name) in endpoints:
                return False
            seen.add(name)
    return True
