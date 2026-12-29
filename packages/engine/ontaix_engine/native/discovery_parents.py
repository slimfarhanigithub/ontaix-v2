"""Separate candidate evidence from the table and key used by later discovery checks."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from ontaix_engine.models.candidates import ConceptCandidate, DefectFinding, PropertyCandidate
from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.profile import TableProfile
from ontaix_engine.native import defects


class DiscoveryParents:
    """Resolve tables per concept and identifiers per physical table, without picking a winner."""

    def __init__(self, concepts: Sequence[ConceptCandidate], tables: dict[TableRef, CatalogTable]) -> None:
        locations: dict[str, set[TableRef]] = defaultdict(set)
        for candidate in concepts:
            locations[candidate.concept].add(candidate.table)
        self.bound = {name: next(iter(refs)) for name, refs in locations.items() if len(refs) == 1}
        self.disputed = {ref for refs in locations.values() if len(refs) > 1 for ref in refs}

        proposed: dict[TableRef, set[tuple[str, ...]]] = defaultdict(set)
        for candidate in concepts:
            if candidate.concept in self.bound:
                # A missing or malformed key is also a disagreement with a supplied key.
                proposed[candidate.table].add(candidate.key)
        # A declared key is independent evidence, even on an unbound table.
        self.keys: dict[TableRef, tuple[str, ...]] = {}
        for ref, table in tables.items():
            key = table.key
            if not key and len(proposed[ref]) == 1:
                (key,) = proposed[ref]
            self.keys[ref] = key

    def findings(
        self, profiles: dict[TableRef, TableProfile], properties: Sequence[PropertyCandidate]
    ) -> list[DefectFinding]:
        """Run the field checks once per bound table, even when concepts share it."""
        findings: list[DefectFinding] = []
        for ref in dict.fromkeys(self.bound.values()):
            columns = {p.column for p in properties if p.table == ref and self.bound.get(p.concept) == ref}
            profile = profiles[ref]
            findings.extend(defects.missing_values(profile, columns | set(self.keys[ref])))
            findings.extend(defects.repeated_identifiers(profile, self.keys[ref]))
        return findings
