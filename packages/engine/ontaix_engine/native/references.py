"""Check likely references outside the named relationships using aggregate reads only."""

from __future__ import annotations

import logging
import re
from collections import defaultdict

from ontaix_engine.models.candidates import ConceptCandidate, DefectFinding, JoinCandidate
from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.native.metadata_source import MetadataSource

logger = logging.getLogger(__name__)

# A Trino join profile costs two metadata lookups and one aggregate. Named joins run first.
MAX_EXTRA_PROBES = 8
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_REFERENCE = re.compile(r"(.+)_(ref|reference)", re.IGNORECASE)
_TEXT = {"char", "character", "character varying", "varchar", "nvarchar", "text", "string"}
_INTEGERS = {"tinyint", "smallint", "integer", "int", "bigint"}


def _type_pair(left: str, right: str) -> bool:
    return left.partition("(")[0].strip().lower() in _TEXT and right.strip().lower() in _INTEGERS


def _simple_names(ref: TableRef, column: str) -> bool:
    return all(_IDENTIFIER.fullmatch(n) for n in (ref.source, ref.schema_name, ref.table, column))


def _keys(
    tables: dict[TableRef, CatalogTable], concepts: list[ConceptCandidate]
) -> dict[tuple[str, str], list[tuple[TableRef, str]]]:
    """Index single-column keys by source and name. A declared key takes precedence."""
    proposed: dict[TableRef, set[tuple[str, ...]]] = defaultdict(set)
    for candidate in concepts:
        if candidate.key:
            proposed[candidate.table].add(candidate.key)
    keys: dict[tuple[str, str], list[tuple[TableRef, str]]] = defaultdict(list)
    for ref, table in tables.items():
        key = table.key
        if not key and len(proposed[ref]) == 1:
            (key,) = proposed[ref]
        if len(key) == 1:
            keys[ref.source, key[0].lower()].append((ref, key[0]))
    return keys


def mismatched_references(
    source: MetadataSource,
    tables: dict[TableRef, CatalogTable],
    profiles: dict[TableRef, TableProfile],
    concepts: list[ConceptCandidate],
    joins: list[JoinCandidate],
) -> list[DefectFinding]:
    """Report a type mismatch only when every filled reference matches a unique key."""
    keys = _keys(tables, concepts)
    checked = {(j.from_table, j.from_column) for j in joins} | {(j.to_table, j.to_column) for j in joins}
    candidates: list[tuple[TableRef, ColumnProfile, TableRef, str]] = []
    for ref, profile in profiles.items():
        for column in profile.columns:
            name = column.column.name
            match = _REFERENCE.fullmatch(name)
            if not match or (ref, name) in checked or not _simple_names(ref, name):
                continue
            targets = keys.get((ref.source, match[1].lower() + "_id"), [])
            if len(targets) != 1:
                continue
            target, key = targets[0]
            if target == ref or not _simple_names(target, key):
                continue
            other = profiles[target]
            identifier = other.column(key)
            if (
                identifier
                and 0 < column.distinct <= column.filled <= profile.rows
                and column.distinct <= other.rows == identifier.filled == identifier.distinct
                and _type_pair(column.column.type, identifier.column.type)
            ):
                candidates.append((ref, column, target, key))

    candidates.sort(key=lambda c: (c[0].qualified, c[1].column.name))
    if len(candidates) > MAX_EXTRA_PROBES:
        logger.warning(
            "%d reference checks omitted by the discovery limit", len(candidates) - MAX_EXTRA_PROBES
        )
    findings = []
    for ref, column, target, key in candidates[:MAX_EXTRA_PROBES]:
        name = column.column.name
        probe = source.join_profile(ref, name, target, key)
        if (
            probe.rows == column.filled
            and probe.unmatched == probe.missing_targets == 0
            and _type_pair(probe.from_type, probe.to_type)
        ):
            findings.append(
                DefectFinding(
                    kind="mismatched_join_types",
                    table=ref,
                    column=name,
                    count=probe.rows,
                    detail=f"All {probe.rows} filled {probe.from_type} values match "
                    f"{target.qualified}.{key} ({probe.to_type}) after conversion to text",
                )
            )
    return findings
