"""Retrospective T-001 selectors. No expected bindings, counts, question labels or scores."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

import sqlglot
from sqlglot import exp

from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, PropertyCandidate
from ontaix_engine.models.catalog import Catalog, CatalogTable, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.profile import TableProfile
from ontaix_engine.models.scope import ConceptSpec
from ontaix_engine.native import defects, inventory, references
from ontaix_engine.native.discovery_parents import DiscoveryParents
from ontaix_engine.native.metadata_source import JoinProfiler
from ontaix_engine.validation import validate_drafted_sql
from trial.draft_evidence import confirmed_refusal, recorded_attempts, usable_sql

type Draft = DraftedQuery | DraftRefused


def _index[T, K](rows: Iterable[T], key: Callable[[T], K]) -> dict[K, T]:
    index = {}
    for row in rows:
        name = key(row)
        if name in index:
            raise ValueError("ambiguous candidate in the recorded scope")
        index[name] = row
    return index


def validate_inventory(
    vendor: DiscoveryResult, refs: tuple[TableRef, ...], vendor_scope: int, native_scope: int
) -> None:
    inventory = {c.table for c in (*vendor.concepts, *vendor.new_concepts)}
    if (
        not inventory
        or set(refs) != inventory
        or not (len(refs) == len(inventory) == vendor_scope == native_scope)
    ):
        raise ValueError("the live inventory and both recorded scopes must match")


def reconcile(vendor: DiscoveryResult, native: DiscoveryResult) -> DiscoveryResult:
    """Replay the original selection, including its preference for unique NVIDIA properties.

    Keep the scoped key even on agreement. Never carry historical findings into a fresh count.
    A relationship needs named endpoints in the chosen set and still requires a data probe.
    """
    inventory = {c.table for c in (*vendor.concepts, *vendor.new_concepts)}
    concepts = _index(native.concepts, lambda c: c.concept)
    bound = {name: c for name, c in concepts.items() if c.table in inventory}
    vendor_props = _index(vendor.properties, lambda p: (p.concept, p.property))
    scoped = _index(native.properties, lambda p: (p.concept, p.property))
    uses = Counter((p.concept, p.table, p.column) for p in vendor_props.values())
    properties = []
    for key, prop in scoped.items():
        parent = bound.get(prop.concept)
        if parent is None or parent.table != prop.table:
            continue
        suggestion = vendor_props.get(key)
        if (
            suggestion
            and suggestion.table == parent.table
            and uses[suggestion.concept, suggestion.table, suggestion.column] == 1
        ):
            properties.append(suggestion)
        else:
            properties.append(prop)
    return _structure(native, bound).model_copy(update={"properties": tuple(properties)})


def _structure(native: DiscoveryResult, bound: dict[str, ConceptCandidate]) -> DiscoveryResult:
    tables = {c.table for c in bound.values()}
    return DiscoveryResult(
        engine="hybrid-replay",
        concepts=tuple(bound.values()),
        joins=tuple(
            j.model_copy(update={"confirmed_by_data": False})
            for j in native.joins
            if j.relationship and j.from_table in tables and j.to_table in tables
        ),
    )


type Label = tuple[str, str]
type Origin = Literal["nvidia", "native", "agreement", "review"]


@dataclass(frozen=True)
class Selection:
    result: DiscoveryResult
    sources: dict[Label, Origin]


def _words(name: str) -> Counter[str]:
    # Preserve whole words and repeated tokens across snake_case, CamelCase and acronym boundaries.
    split = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)
    return Counter(re.findall(r"[^\W_]+", split.casefold()))


def name_support(property_name: str, column_name: str) -> int:
    """Compare whole words in a requested label and a physical column name."""
    label, column = _words(property_name), _words(column_name)
    if not label or not label <= column:
        return 0
    return 2 if label == column else 1


def resolve(
    vendor: DiscoveryResult,
    native: DiscoveryResult,
    scope: tuple[ConceptSpec, ...],
    *,
    names_trial: bool = False,
) -> Selection:
    """Compare only requested properties on a scoped parent in the vendor inventory.

    The same two sets of proposals feed the historical and revised rules. Preserve
    the parent's key and the provisional joins. A collision, a tie without evidence
    or a missing candidate leaves a review item and earns no binding. The separate
    names trial is retained to reproduce its failures on misleading field names.
    """
    specs = _index(scope, lambda s: s.name)
    inventory = {c.table for c in (*vendor.concepts, *vendor.new_concepts)}
    requested = (c for c in native.concepts if c.concept in specs and c.table in inventory)
    bound = _index(requested, lambda c: c.concept)
    base = _structure(native, bound)
    labels = [(name, prop) for name, spec in specs.items() for prop in spec.properties]
    if len(set(labels)) != len(labels):
        raise ValueError("ambiguous property in the requested scope")
    proposals: dict[Label, dict[Origin, PropertyCandidate]] = {label: {} for label in labels}
    claims: dict[tuple[str, str], set[Label]] = defaultdict(set)
    engines: dict[Origin, DiscoveryResult] = {"nvidia": vendor, "native": native}
    uses_by_origin: Counter[tuple[Origin, str, str]] = Counter()
    for origin, engine in engines.items():
        for p in engine.properties:
            key = p.concept, p.property
            parent = bound.get(p.concept)
            if key not in proposals or not parent or parent.table != p.table or not p.column.strip():
                continue
            if origin in proposals[key]:
                raise ValueError("ambiguous candidate in the recorded scope")
            proposals[key][origin] = p
            claims[p.concept, p.column.casefold()].add(key)
            uses_by_origin[origin, p.concept, p.column.casefold()] += 1

    # Reserve columns that are the only proposed location of another scoped label.
    # A disputed label with alternatives cannot reserve both of its candidates.
    reserved = {
        (key[0], next(iter(columns)))
        for key, candidates in proposals.items()
        if len(columns := {p.column.casefold() for p in candidates.values()}) == 1
    }

    def rank(origin: Origin, p: PropertyCandidate) -> tuple[bool, int]:
        column = p.concept, p.column.casefold()
        if names_trial:
            return len(claims[column]) == 1, name_support(p.property, p.column)
        unique = uses_by_origin[origin, *column] == 1
        return unique and column not in reserved, 0

    selected: dict[Label, PropertyCandidate] = {}
    sources: dict[Label, Origin] = dict.fromkeys(labels, "review")
    for key, choices in proposals.items():
        if not choices:
            continue
        if len(choices) == 1:
            sources[key], selected[key] = next(iter(choices.items()))
            continue
        first, second = choices["nvidia"], choices["native"]
        if first.column == second.column:
            selected[key], sources[key] = second, "agreement"
            continue

        left, right = rank("nvidia", first), rank("native", second)
        if left > right:
            selected[key], sources[key] = first, "nvidia"
        elif right > left:
            selected[key], sources[key] = second, "native"

    # Check the combined set, including agreements and one-sided fallbacks.
    uses = Counter((p.concept, p.column.casefold()) for p in selected.values())
    accepted = []
    for key, prop in selected.items():
        if uses[prop.concept, prop.column.casefold()] != 1:
            sources[key] = "review"
        else:
            accepted.append(prop)
    return Selection(base.model_copy(update={"properties": tuple(accepted)}), sources)


def verify(
    result: DiscoveryResult,
    source: JoinProfiler,
    tables: dict[TableRef, CatalogTable],
    profiles: dict[TableRef, TableProfile],
    now: datetime,
) -> DiscoveryResult:
    """Check proposed identifiers against live metadata before any join query."""

    # Inferred references can use unbound columns on any profiled table.
    # Check the whole inventory before consulting even a previously measured pair.
    inventory.require_profiles(tables, profiles)

    def require(ref: TableRef, columns: tuple[str, ...]) -> None:
        if ref not in profiles or any(not profiles[ref].column(name) for name in columns):
            raise ValueError("recorded binding outside the current inventory")

    labels: dict[str, str] = {}
    for concept in result.concepts:
        label = concept.concept.strip().casefold()
        if (
            not label
            or labels.setdefault(label, concept.concept) != concept.concept
            or len(set(concept.key)) != len(concept.key)
        ):
            raise ValueError("ambiguous concept or key in the recorded inventory")
        require(concept.table, concept.key)
    for prop in result.properties:
        require(prop.table, (prop.column,))
    for join in result.joins:
        if join.relationship is not None and not join.relationship.strip():
            raise ValueError("blank relationship in the recorded inventory")
        require(join.from_table, (join.from_column,))
        require(join.to_table, (join.to_column,))

    parents = DiscoveryParents(result.concepts, tables)
    findings = []
    joins = []
    for join in result.joins:
        # A saved named relationship lacks the concept IDs needed to resolve
        # a disputed endpoint. Independent physical links remain checkable.
        if join.relationship is not None and (
            join.from_table in parents.disputed or join.to_table in parents.disputed
        ):
            continue
        check = inventory.read_join(
            source, profiles[join.from_table], join.from_column, profiles[join.to_table], join.to_column
        )
        findings.extend(
            defects.join_defects(join.from_table, join.from_column, join.to_table, join.to_column, check)
        )
        if check.rows > check.unmatched:
            joins.append(join.model_copy(update={"confirmed_by_data": True}))
    findings.extend(references.mismatched_references(source, profiles, parents.keys, joins))
    findings.extend(parents.findings(profiles, result.properties))
    findings.extend(defects.stale_tables(list(profiles.values()), now))
    return result.model_copy(update={"joins": tuple(joins), "defects": tuple(findings)})


def read_draft(row: dict[str, Any], engine: str) -> Draft:
    """Discard the original score and figure. A failed call cannot turn into a refusal."""
    executed = row.get("executed_by_engine")
    attempts = recorded_attempts(row)
    if usable_sql(row):
        return DraftedQuery(
            engine=engine,
            sql=row["sql"],
            dialect="trino",
            tables=(),
            columns=(),
            confidence=None,
            executed_by_engine=row["executed_by_engine"],
            attempts=attempts,
        )
    if confirmed_refusal(row):
        return DraftRefused(
            engine=engine, reason=row["refused"], missing=tuple(row["missing"]), attempts=attempts
        )
    return DraftRefused(
        engine=engine,
        reason="unusable recorded draft",
        attempts=attempts,
        executed_by_engine=executed if isinstance(executed, bool) else None,
        failed=True,
    )


def _single_select(sql: str) -> exp.Expr | None:
    """Compare single-table expressions, predicates and literals after resolving the physical table."""
    tree = sqlglot.parse_one(sql, read="trino")
    tables = list(tree.find_all(exp.Table))
    if not isinstance(tree, exp.Select) or len(tables) != 1 or len(tree.expressions) != 1:
        return None
    if tree.find(exp.Subquery, exp.CTE, exp.Join) or not tree.find(exp.AggFunc):
        return None
    tree.set("expressions", [tree.expressions[0].unalias()])
    tables[0].replace(exp.to_table("source_table"))
    for column in tree.find_all(exp.Column):
        column.set("table", None)
    return tree


def choose(native: Draft, vendor: Draft, catalog: Catalog) -> Draft:
    """A native gap vetoes execution. Prefer NVIDIA only on matching single-table lineage."""
    if isinstance(native, DraftRefused) or isinstance(vendor, DraftRefused):
        return native
    first = validate_drafted_sql(native.sql, catalog)
    second = validate_drafted_sql(vendor.sql, catalog)
    if (
        first.ok
        and second.ok
        and len(first.tables) == 1
        and first.columns
        and (first.tables, first.columns) == (second.tables, second.columns)
    ):
        normalized = _single_select(native.sql)
        if normalized is not None and normalized == _single_select(vendor.sql):
            return vendor
    return native


@dataclass(frozen=True)
class Event:
    """An extra interpretation to test separately. It never changes the primary choice."""

    concept: str
    event: str
    verb: str
    definition: str


def event_review(question: str, gap: Draft, other: Draft, catalog: Catalog, event: Event | None) -> bool:
    """Identify a missing-property count for review if each record represents the event.

    Only a named event on the same concept can explain a single missing status. The
    alternative must count records missing the property asked for. Never generalise
    this to missing dates, numeric comparisons, other filters, joins or a second gap.
    """
    if not event or not isinstance(gap, DraftRefused) or gap.failed or len(gap.missing) != 1:
        return False
    if gap.executed_by_engine is not False or not isinstance(other, DraftedQuery):
        return False
    if not all(value.strip() for value in (event.concept, event.event, event.verb)):
        return False
    concept = re.escape(event.concept)
    noun = re.escape(event.concept.split()[-1])
    verb = re.escape(event.verb)
    status = rf"{concept} {re.escape(event.event)} status"
    qualifier = rf" or other property identifying {verb} (?:{concept}|{noun})s?"
    if not re.fullmatch(rf"{status}(?:{qualifier})?", gap.missing[0], re.I):
        return False
    if not re.match(rf"^An? {concept} is (?:a|an|the) {re.escape(event.event)}\b", event.definition, re.I):
        return False
    match = re.fullmatch(rf"How many {concept}s? (?:were )?{verb} without (?:an? )?(.+?)\?", question, re.I)
    names = [c for c in catalog.concepts if c.concept.casefold() == event.concept.casefold()]
    if not match or len(names) != 1 or names[0].concept != event.concept:
        return False
    table = names[0].table
    check = validate_drafted_sql(other.sql, catalog)
    if not check.ok or check.tables != (table.qualified,):
        return False
    query = sqlglot.parse_one(other.sql, read="trino")
    if not isinstance(query, exp.Select) or len(query.expressions) != 1:
        return False
    # Match the entire query after removing the output alias, including every predicate.
    query.set("expressions", [query.expressions[0].unalias()])
    physical = next(query.find_all(exp.Table))
    physical.set("catalog", exp.to_identifier(table.source))
    physical.set("db", exp.to_identifier(table.schema_name))
    # The event describes the record. It does not declare how to treat blank strings.
    matches = [
        prop
        for prop in catalog.properties
        if prop.concept == event.concept
        and match[1].casefold() in {prop.property.casefold(), f"{prop.property} number".casefold()}
    ]
    if len(matches) != 1 or not re.fullmatch(r"[a-zA-Z_]\w*", matches[0].column):
        return False
    expected = f"SELECT COUNT(*) FROM {table.qualified} WHERE {matches[0].column} IS NULL"
    return query == sqlglot.parse_one(expected, read="trino")
