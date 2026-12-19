"""Trial-only comparison of property evidence on an exact scoped inventory."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Literal

from ontaix_engine.discovery_scope import InventoryError, require_scope
from ontaix_engine.models.candidates import DiscoveryResult, PropertyCandidate
from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.native.inventory import require_tables
from trial import hybrid

type Policy = Literal["veto", "typed", "corroborated"]

_FAMILIES = {"numeric", "temporal", "text", "boolean"}


def _family(declaration: str) -> str | None:
    """Recognize whole scalar declarations. An unknown is never evidence against a proposal."""
    kind = declaration.strip().lower()
    if kind in {
        "tinyint",
        "smallint",
        "int",
        "integer",
        "bigint",
        "double",
        "double precision",
        "real",
        "float",
    }:
        return "numeric"
    number = re.fullmatch(r"(?:decimal|numeric)(?:\(([0-9]{1,2})(?:, *([0-9]{1,2}))?\))?", kind)
    if number:
        precision, scale = int(number[1] or 38), int(number[2] or 0)
        if 1 <= precision <= 38 and scale <= precision:
            return "numeric"
    if kind in {"string", "text"}:
        return "text"
    text = re.fullmatch(
        r"(varchar|char|nvarchar|character|character varying)(?:\(([1-9][0-9]{0,9})\))?", kind
    )
    if text and int(text[2] or 1) <= (65536 if text[1] in {"char", "character"} else 2147483647):
        return "text"
    if kind == "date" or re.fullmatch(
        r"timestamp(?:\((?:[0-9]|1[0-2])\))?(?: with(?:out)? time zone)?", kind
    ):
        return "temporal"
    if kind in {"boolean", "bool"}:
        return "boolean"
    return None


def _check_names(names: dict[str, str], name: str) -> None:
    canonical = name.strip().casefold()
    if not canonical or names.setdefault(canonical, name) != name:
        raise InventoryError("Incomplete or ambiguous property proposal.")


def _screen(
    result: DiscoveryResult,
    scope: DiscoveryScope,
    columns: dict[tuple[TableRef, str], str],
) -> DiscoveryResult:
    concepts = {c.name.strip().casefold(): c.name for c in scope.concepts}
    names = {c.name: {p.strip().casefold(): p for p in c.properties} for c in scope.concepts}
    refs = set(scope.tables)
    parents: dict[str, TableRef] = {}
    for parent in result.concepts:
        _check_names(concepts, parent.concept)
        if (
            parent.concept in parents
            or parent.table not in refs
            or len(set(parent.key)) != len(parent.key)
            or any((parent.table, k) not in columns for k in parent.key)
        ):
            raise InventoryError("Ambiguous parent or missing table or key.")
        parents[parent.concept] = parent.table
    if any(c.table not in refs for c in result.new_concepts):
        raise InventoryError("Proposed table outside the inventory.")

    accepted: list[PropertyCandidate] = []
    seen: set[hybrid.Label] = set()
    requested = {(c.name, p) for c in scope.concepts for p in c.properties}
    for prop in result.properties:
        _check_names(concepts, prop.concept)
        _check_names(names.setdefault(prop.concept, {}), prop.property)
        key = prop.concept, prop.property
        location = prop.table, prop.column
        if key not in requested:
            continue
        if key in seen or location not in columns:
            raise InventoryError("Ambiguous property or missing column.")
        seen.add(key)
        if parents.get(prop.concept) == prop.table:
            accepted.append(prop)

    # Provisional joins still need their own probe. Only the exact scoped
    # relationship on the recorded pair may enter that later check.
    edges = {r.name: (parents.get(r.from_concept), parents.get(r.to_concept)) for r in scope.relationships}
    joins = tuple(
        j
        for j in result.joins
        if j.relationship
        and edges.get(j.relationship) == (j.from_table, j.to_table)
        and (j.from_table, j.from_column) in columns
        and (j.to_table, j.to_column) in columns
    )
    return result.model_copy(update={"properties": tuple(accepted), "joins": joins})


def resolve_with_evidence(
    vendor: DiscoveryResult,
    native: DiscoveryResult,
    scope: DiscoveryScope,
    tables: dict[TableRef, CatalogTable],
    requirements: Mapping[hybrid.Label, str],
    *,
    policy: Policy = "veto",
) -> hybrid.Selection:
    """Filter proposals on scoped parents. The default may only withdraw prior locations.

    The two experimental alternatives also allow a new winner based on storage alone
    or on storage corroborated by a unique name match. Neither authorizes a binding.
    """
    if policy not in ("veto", "typed", "corroborated"):
        raise ValueError("Invalid property evidence policy.")
    require_scope(scope)
    require_tables(tables)
    labels = {(c.name, p) for c in scope.concepts for p in c.properties}
    if set(scope.tables) != tables.keys():
        raise InventoryError("Expected the complete scoped metadata.")
    if not isinstance(requirements, Mapping) or any(
        key not in labels or not isinstance(value, str) or value not in _FAMILIES
        for key, value in requirements.items()
    ):
        raise ValueError("Invalid property storage requirement.")

    columns = {(ref, c.name): c.type for ref, t in tables.items() for c in t.columns}
    first = _screen(vendor, scope, columns)
    second = _screen(native, scope, columns)
    parents = {c.concept: c.table for c in second.concepts}
    uncertain: set[hybrid.Label] = set()
    excluded: set[PropertyCandidate] = set()
    for p in (*first.properties, *second.properties):
        label = p.concept, p.property
        if label not in requirements or parents.get(p.concept) != p.table:
            continue
        family = _family(columns[p.table, p.column])
        if family is None:
            uncertain.add(label)
        elif family != requirements[label]:
            excluded.add(p)

    def usable(result: DiscoveryResult) -> DiscoveryResult:
        kept = tuple(
            p for p in result.properties if (p.concept, p.property) not in uncertain and p not in excluded
        )
        return result.model_copy(update={"properties": kept})

    selection = hybrid.resolve(usable(first), usable(second), scope.concepts)
    if policy == "typed":
        return selection

    # Never promote a fallback simply because its rival lost its parent.
    baseline = hybrid.resolve(first, second, scope.concepts)
    original = hybrid.resolve(vendor, native, scope.concepts)

    def bindings(control: hybrid.Selection) -> set[tuple[str, str, TableRef, str]]:
        return {(p.concept, p.property, p.table, p.column) for p in control.result.properties}

    previous = bindings(baseline) & bindings(original)
    rejected = {(p.concept, p.property) for p in excluded}
    kept = []
    sources = selection.sources.copy()
    for p in selection.result.properties:
        label = p.concept, p.property
        if (*label, p.table, p.column) in previous:
            kept.append(p)
            continue
        # The stricter promotion trial checks even unproposed columns for competing names.
        if policy == "corroborated" and label in rejected:
            matches = [c.name for c in tables[p.table].columns if hybrid.name_support(p.property, c.name)]
            if matches == [p.column]:
                kept.append(p)
                continue
        sources[label] = "review"
    return hybrid.Selection(selection.result.model_copy(update={"properties": tuple(kept)}), sources)
