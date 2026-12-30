"""Opt-in native scalar drafting over a previously authorized event release."""

from __future__ import annotations

import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.calculation import checked_release
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease, checked_related
from ontaix_engine.analytics.related_planner import glossary
from ontaix_engine.draft_sources import logical_tables
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource
from ontaix_engine.native.native_engine import ENGINE_NAME, NativeEngine

type Release = EventRelease | RelatedRelease

_KINDS = ("bigint", "bigint", "date", "varchar", "bigint", "bigint", "varchar", "varchar", "boolean")
_LABELS = ("ID", "Parent ID", "Day", "Status", "Quantity", "Cents", "Note", "Area", "Verified")
_RULES = """
Only the named locations and regions are available. Decline requests for other
locations or missing facts. Do not substitute a related measure for the one
requested. Identify the unit, filters and order at each stage. Keep all ties
unless a tie breaker is specified. Include zero in balances starting at zero.
Return one numeric outer aggregate using COUNT, COUNT_IF, SUM or AVG.
For a total defined as zero on empty input, use COALESCE(SUM(...),0)
even when the inner query groups rows. Preserve unknown or undefined
values, including rates with a zero denominator.
For same-source comparisons use partitions and windows before assuming a
join is needed. A calendar RANGE frame includes all same-day peers. Count
each unordered pair only once. To exclude same-group partners, subtract
their partition count. For short fixed horizons, a small CUBE of constant keys
with GROUPING as a day offset can carry contributions forward. Retain the
unique event ID and filter offsets and endpoints to the requested range.
Use only the listed release, three-part physical table
names and exact approved joins. If unable, identify what is missing."""


def _checked(release: Release) -> Release:
    if isinstance(release, RelatedRelease):
        return checked_related(release)
    if not isinstance(release, EventRelease):
        raise ValueError("An approved release is required")
    return checked_release(release)


def _catalog(r: Release) -> Catalog:
    if isinstance(r, RelatedRelease):
        return r.catalog
    source, schema, name = r.table.split(".")
    ref = TableRef(source=source, schema_name=schema, table=name)
    fields = tuple(CatalogColumn(name=n, type=t) for n, t in zip(r.fields, _KINDS, strict=True))
    return Catalog(
        concepts=(ConceptBinding(concept="Event", table=ref, key=(r.fields[0],)),),
        properties=tuple(
            PropertyBinding(concept="Event", property=label, column=column, states=r.states if i == 3 else ())
            for i, (column, label) in enumerate(zip(r.fields, _LABELS, strict=True))
        ),
        tables=(CatalogTable(ref=ref, columns=fields),),
    )


def _locations(r: Release) -> list[tuple[str, tuple[str, ...]]]:
    detail = r.detail if isinstance(r, RelatedRelease) else r
    fields = [(detail.fields[7], detail.permitted_areas)]
    if isinstance(r, RelatedRelease):
        fields.append((r.parent_fields[3], r.permitted_zones))
    return fields


def _key(value: str) -> str:
    return " ".join(value.casefold().replace("_", " ").split())


def location_gap(question: str, r: Release) -> str | None:
    """Veto clear named-location requests using only the allowed vocabulary.

    This narrow English check cannot authorize anything. A name in a note,
    a generic geography word, or an unrecognized phrase needs separate review.
    """
    prefix = r"(?i:\b(?:at|to|in|on|for|of|from|within|across)\s+(?:the\s+)?)"
    proper = r"[A-Z][\w-]*(?:\s+[A-Z][\w-]*){0,3}"
    quoted = r"""(?:"([^"\n]{1,128})"|'([^'\n]{1,128})'|‘([^’\n]{1,128})’|“([^”\n]{1,128})”)"""
    # A location phrase inside a quoted note does not request that location.
    spans = [m.span() for m in re.finditer(r"""(?<!\w)(?:"[^"]*"|'[^']*'|‘[^’]*’|“[^”]*”)""", question)]
    for name, allowed in _locations(r):
        key = r"(?i:" + re.escape(_key(name)).replace(r"\ ", r"[\s_]+") + r")\b"
        names = {_key(v) for v in allowed}
        for pattern in (
            prefix + r"(" + proper + r")\s+" + key,
            prefix + quoted + r"\s+" + key,
            prefix + key + r"\s+" + quoted,
            prefix + key + r"\s+(" + proper + r")\b",
        ):
            for m in re.finditer(pattern, question):
                if any(start < m.start() < stop for start, stop in spans):
                    continue
                if _key(m.group(m.lastindex or 1)) not in names:
                    return name
    return None


def _literal_ok(column: exp.Expr, value: exp.Expr, domains: dict[str, set[str]]) -> bool:
    column = column.unnest()
    value = value.unnest()
    literal_convert = str
    if isinstance(value, (exp.Lower, exp.Upper)):
        literal_convert = str.lower if isinstance(value, exp.Lower) else str.upper
        value = value.this.unnest()
    if not isinstance(value, exp.Literal) or not value.is_string:
        return True
    convert = str
    if isinstance(column, (exp.Lower, exp.Upper)):
        convert = str.lower if isinstance(column, exp.Lower) else str.upper
        column = column.this.unnest()
    if not isinstance(column, exp.Column):
        return True
    choices = domains.get(column.name.casefold())
    return choices is None or literal_convert(value.this) in {convert(v) for v in choices}


def direct_checks(sql: str, r: Release) -> bool:
    """Additional proposal vetoes. Always require normal binding and planning too."""
    try:
        (tree,) = sqlglot.parse(sql, read="trino")
        if not isinstance(tree, exp.Select):
            return False
        logical = logical_tables(tree)
        physical = {(t.catalog, t.db, t.name) for t in tree.find_all(exp.Table) if id(t) not in logical}
        permitted = {(t.ref.source, t.ref.schema_name, t.ref.table) for t in _catalog(r).tables}
        if not physical or not physical <= permitted:
            return False
        detail = r.detail if isinstance(r, RelatedRelease) else r
        domains: dict[str, set[str]] = {}
        for name, choices in _locations(r) + [(detail.fields[3], tuple(v for _, v in detail.states))]:
            domains.setdefault(name, set()).update(choices)
        for cond in tree.find_all(exp.EQ, exp.NEQ, exp.NullSafeEQ, exp.NullSafeNEQ):
            left, right = cond.this, cond.expression
            if not _literal_ok(left, right, domains) or not _literal_ok(right, left, domains):
                return False
        for cond in tree.find_all(exp.In):
            if not all(_literal_ok(cond.this, v, domains) for v in cond.expressions):
                return False
        return True
    except (SqlglotError, ValueError, RecursionError):
        return False


class _ScopedSource:
    """Expose the exact approved metadata and a single guarded planning call."""

    def __init__(self, source: MetadataSource, r: Release, catalog: Catalog):
        self._source = source
        self._release = r
        self._tables = catalog.tables
        self._keys = {c.table: c.key for c in catalog.concepts}

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        if set(refs) != {t.ref for t in self._tables}:
            raise EngineUnavailableError("The authorized tables do not match.")
        current = tuple(self._source.tables(refs))
        if any(t.key and t.key != self._keys.get(t.ref) for t in current):
            raise EngineUnavailableError("The authorized release key has changed.")
        by_ref = {t.ref: t.columns for t in current}
        if len(current) != len(self._tables) or any(by_ref.get(t.ref) != t.columns for t in self._tables):
            raise EngineUnavailableError("The authorized release metadata has changed.")
        return list(self._tables)

    def draft_profile(self, table):
        return None

    def profile(self, table):
        raise EngineUnavailableError("This operation cannot profile tables.")

    def join_profile(self, from_table, from_column, to_table, to_column):
        raise EngineUnavailableError("This operation cannot profile joins.")

    def plan(self, sql: str) -> str | None:
        if not direct_checks(sql, self._release):
            return "Outside the supplied release."
        return self._source.plan(sql)


def draft_scalar(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Draft once. Callers must bind an authorized source, meter the model and gate execution."""
    if type(question) is not str or not question.strip() or len(question) > 4000 or "\x00" in question:
        raise ValueError("Invalid question")
    question.encode("utf-8")
    r = _checked(release)
    missing = location_gap(question, r)
    if missing:
        return DraftRefused(
            engine=ENGINE_NAME, reason="Location outside the supplied list", missing=(missing,), attempts=0
        )
    catalog = _catalog(r)
    context = glossary(r) if isinstance(r, RelatedRelease) else r.glossary()
    scoped = _ScopedSource(source, r, catalog)
    engine = NativeEngine(model, scoped, max_attempts=1, single_aggregate=True)
    return engine.draft_query(question + " " + context + _RULES, catalog)
