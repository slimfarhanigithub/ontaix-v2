"""Scores of a discovery result against the truth file: bindings found, joins found, defects reported."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ontaix_engine.models.candidates import DefectFinding, DiscoveryResult
from ontaix_engine.models.catalog import TableRef
from trial import truth


def score(result: DiscoveryResult, truth_doc: dict[str, Any]) -> dict[str, Any]:
    """Share of planted concept, property and relationship bindings the result proposes, and precision."""
    concept_rows, property_rows, relationship_rows = [], [], []
    proposed_concepts: dict[str, set[TableRef]] = defaultdict(set)
    proposed_properties: dict[tuple[str, str], set[tuple[TableRef, str]]] = defaultdict(set)
    for concept in result.concepts:
        proposed_concepts[concept.concept].add(concept.table)
    for prop in result.properties:
        proposed_properties[prop.concept, prop.property].add((prop.table, prop.column))
    for c in truth.concepts(truth_doc):
        expected = truth.table_ref(c["source"], c["table"])
        tables = proposed_concepts[c["concept"]]
        concept_rows.append(
            {
                "concept": c["concept"],
                "expected": expected.qualified,
                **_proposals([t.qualified for t in tables]),
                "found": expected in tables,
            }
        )
        for p in c["properties"]:
            columns = proposed_properties[c["concept"], p["property"]]
            property_rows.append(
                {
                    "concept": c["concept"],
                    "property": p["property"],
                    "expected": f"{expected.qualified}.{p['column']}",
                    **_proposals([f"{t.qualified}.{name}" for t, name in columns]),
                    "found": (expected, p["column"]) in columns,
                }
            )
    joins = {frozenset({(j.from_table, j.from_column), (j.to_table, j.to_column)}) for j in result.joins}
    for rel in truth_doc["reference_model"]["relationships"]:
        left, right = truth.column_ref(rel["column"]), truth.column_ref(rel["refers_to"])
        relationship_rows.append(
            {
                "relationship": rel["relationship"],
                "expected": f"{left[0].qualified}.{left[1]} = {right[0].qualified}.{right[1]}",
                "cross_source": left[0].source != right[0].source,
                "found": frozenset({left, right}) in joins,
            }
        )
    return {
        "concepts": _share(concept_rows),
        "properties": _share(property_rows),
        "relationships": _share(relationship_rows),
        "precision": {
            "concepts": _precision(concept_rows),
            "properties": _precision(property_rows),
        },
        "rows": {
            "concepts": concept_rows,
            "properties": property_rows,
            "relationships": relationship_rows,
        },
    }


def score_defects(result: DiscoveryResult, truth_doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Each planted defect, with the finding of the result that matches its table, column and count."""
    planted = truth_doc["defects"]

    def find(kinds: set[str], table: str, column: str) -> list[DefectFinding]:
        location = truth.column_ref(f"{table}.{column}")
        return [f for f in result.defects if f.kind in kinds and (f.table, f.column) == location]

    missing = planted["missing_promised_dates"]
    dup = planted["duplicate_suppliers"]
    orphans = planted["orphan_invoice_lines"]
    stale = planted["stale_table"]
    key = planted["non_unique_key"]
    types = planted["mismatched_join_types"]
    left = types["join"].split(" = ")[0].rsplit(".", 1)
    rows = [
        (
            "missing_promised_dates",
            missing["missing"],
            find({"missing_values"}, missing["table"], missing["column"]),
        ),
        (
            "duplicate_suppliers",
            dup["extra_rows"],
            find({"near_unique_repeats", "non_unique_key"}, dup["table"], "vat_no"),
        ),
        (
            "orphan_invoice_lines",
            orphans["orphan_lines"],
            find({"orphans"}, orphans["table"], "invoice_id"),
        ),
        ("stale_table", stale["days_before_as_of"], find({"stale_table"}, stale["table"], stale["column"])),
        (
            "non_unique_key",
            key["duplicated_values"],
            find(
                {"non_unique_key", "near_unique_repeats"},
                key["table"],
                key["column"],
            ),
        ),
        ("mismatched_join_types", types["rows"], find({"mismatched_join_types"}, left[0], left[1])),
    ]
    return [
        {
            "defect": name,
            "planted_count": expected,
            "reported": [f.count for f in found],
            "reported_with_exact_count": any(f.count == expected for f in found),
            "detail": [f.detail for f in found],
        }
        for name, expected, found in rows
    ]


def _share(rows: list[dict[str, Any]]) -> dict[str, Any]:
    found = sum(1 for r in rows if r["found"])
    return {
        "found": found,
        "planted": len(rows),
        "share": round(found / len(rows), 4) if rows else None,
    }


def _proposals(locations: list[str]) -> dict[str, Any]:
    """Keep the original single-binding format. Never choose a winner among alternatives."""
    if len(locations) > 1:
        return {"proposed": None, "proposals": sorted(locations)}
    return {"proposed": locations[0] if locations else None}


def _precision(rows: list[dict[str, Any]]) -> dict[str, Any]:
    # Each named binding has one true location. Every distinct alternative counts in the denominator.
    proposed = sum(
        len(row["proposals"]) if "proposals" in row else int(row["proposed"] is not None) for row in rows
    )
    correct = sum(row["found"] for row in rows)
    return {
        "proposed": proposed,
        "correct": correct,
        "share": round(correct / proposed, 4) if proposed else None,
    }
