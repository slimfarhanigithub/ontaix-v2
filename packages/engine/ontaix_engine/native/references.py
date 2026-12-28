"""Check likely references outside the named relationships using aggregate reads only."""

from __future__ import annotations

import logging
import re
from collections import defaultdict

from ontaix_engine.discovery_scope import InventoryError
from ontaix_engine.key_types import text_to_integer
from ontaix_engine.models.candidates import DefectFinding, JoinCandidate, JoinTarget
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.native.inventory import read_join
from ontaix_engine.native.metadata_source import JoinProfiler

logger = logging.getLogger(__name__)

# The trial submits one aggregate per join profile. Named joins run first.
MAX_EXTRA_PROBES = 8
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_REFERENCE = re.compile(r"(.+)_(ref|reference)", re.IGNORECASE)


def _simple_names(ref: TableRef, column: str) -> bool:
    return all(_IDENTIFIER.fullmatch(n) for n in (ref.source, ref.schema_name, ref.table, column))


def mismatched_references(
    source: JoinProfiler,
    profiles: dict[TableRef, TableProfile],
    identifiers: dict[TableRef, tuple[str, ...]],
    joins: list[JoinCandidate],
) -> list[DefectFinding]:
    """Report a type mismatch only when every filled reference matches a unique key."""
    keys: dict[tuple[str, str], list[tuple[TableRef, str]]] = defaultdict(list)
    for ref, key in identifiers.items():
        if len(key) == 1:
            keys[ref.source, key[0].lower()].append((ref, key[0]))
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
                and text_to_integer(column.column.type, identifier.column.type)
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
        try:
            probe = read_join(source, profiles[ref], name, profiles[target], key)
        except InventoryError:
            logger.warning("Skipped an inconclusive optional reference check.")
            continue
        if probe.unmatched == probe.missing_targets == 0 and text_to_integer(probe.from_type, probe.to_type):
            findings.append(
                DefectFinding(
                    kind="mismatched_join_types",
                    table=ref,
                    column=name,
                    count=probe.rows,
                    target=JoinTarget(
                        table=target, column=key, matched=probe.rows, missing_targets=probe.missing_targets
                    ),
                    detail=f"All {probe.rows} filled {probe.from_type} values match "
                    f"{target.qualified}.{key} ({probe.to_type}) after conversion to text",
                )
            )
    return findings
