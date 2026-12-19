"""Retrospective T-001 selectors. No expected bindings, counts, question labels or scores."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import sqlglot
from sqlglot import exp

from ontaix_engine.models.candidates import DiscoveryResult
from ontaix_engine.models.catalog import Catalog, CatalogTable, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.profile import TableProfile
from ontaix_engine.native import defects, references
from ontaix_engine.native.metadata_source import MetadataSource
from ontaix_engine.validation import validate_drafted_sql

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
    """Use scoped concepts on the NVIDIA inventory and prefer unambiguous NVIDIA properties.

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
    tables = {c.table for c in bound.values()}
    return DiscoveryResult(
        engine="hybrid-replay",
        concepts=tuple(bound.values()),
        properties=tuple(properties),
        joins=tuple(
            j.model_copy(update={"confirmed_by_data": False})
            for j in native.joins
            if j.relationship and j.from_table in tables and j.to_table in tables
        ),
    )


def verify(
    result: DiscoveryResult,
    source: MetadataSource,
    tables: dict[TableRef, CatalogTable],
    profiles: dict[TableRef, TableProfile],
    now: datetime,
) -> DiscoveryResult:
    """Check proposed identifiers against live metadata before any join query."""

    def require(ref: TableRef, columns: tuple[str, ...]) -> None:
        if (
            ref not in tables
            or ref not in profiles
            or any(not profiles[ref].column(name) for name in columns)
        ):
            raise ValueError("recorded binding outside the current inventory")

    for concept in result.concepts:
        require(concept.table, concept.key)
    for prop in result.properties:
        require(prop.table, (prop.column,))
    for join in result.joins:
        require(join.from_table, (join.from_column,))
        require(join.to_table, (join.to_column,))

    findings = []
    joins = []
    for join in result.joins:
        check = source.join_profile(join.from_table, join.from_column, join.to_table, join.to_column)
        findings.extend(defects.join_defects(join.from_table, join.from_column, join.to_table, check))
        if check.rows > check.unmatched:
            joins.append(join.model_copy(update={"confirmed_by_data": True}))
    findings.extend(references.mismatched_references(source, tables, profiles, list(result.concepts), joins))
    for concept in result.concepts:
        profile = profiles[concept.table]
        columns = {p.column for p in result.properties if p.table == concept.table}
        findings.extend(defects.missing_values(profile, columns | set(concept.key)))
        findings.extend(defects.repeated_identifiers(profile, concept.key))
    findings.extend(defects.stale_tables(list(profiles.values()), now))
    return result.model_copy(update={"joins": tuple(joins), "defects": tuple(findings)})


def read_draft(row: dict[str, Any], engine: str) -> Draft:
    """Discard the original score and figure. A failed call cannot turn into a refusal."""
    sql = row.get("sql")
    executed = row.get("executed_by_engine") is True
    if isinstance(sql, str) and sql.strip():
        return DraftedQuery(
            engine=engine,
            sql=sql,
            dialect="trino",
            tables=(),
            columns=(),
            confidence=None,
            executed_by_engine=executed,
        )
    reason, missing = row.get("refused"), row.get("missing")
    if (
        "sql" in row
        and sql is None
        and row.get("executed_by_engine") is False
        and row.get("in_release_catalog") is True
        and row.get("figure") is None
        and not row.get("catalog_errors")
        and not row.get("run_error")
        and isinstance(reason, str)
        and reason.strip()
        and isinstance(missing, list)
        and missing
        and all(isinstance(item, str) and item.strip() for item in missing)
    ):
        return DraftRefused(engine=engine, reason=reason, missing=tuple(missing))
    return DraftRefused(engine=engine, reason="unusable recorded draft", failed=True)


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
