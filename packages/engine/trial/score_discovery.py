"""Scores of a discovery result against the truth file: bindings found, joins found, defects reported."""

from __future__ import annotations

from typing import Any

from ontaix_engine.models.candidates import DiscoveryResult
from trial import truth


def score(result: DiscoveryResult, truth_doc: dict[str, Any]) -> dict[str, Any]:
    """Share of planted concept, property and relationship bindings the result proposes, and precision."""
    concept_rows, property_rows, relationship_rows = [], [], []
    proposed_concepts = {c.concept: c for c in result.concepts}
    proposed_properties = {(p.concept, p.property): p for p in result.properties}
    for c in truth.concepts(truth_doc):
        expected = truth.table_ref(c["source"], c["table"])
        got = proposed_concepts.get(c["concept"])
        concept_rows.append(
            {
                "concept": c["concept"],
                "expected": expected.qualified,
                "proposed": got.table.qualified if got else None,
                "found": bool(got and got.table == expected),
            }
        )
        for p in c["properties"]:
            prop = proposed_properties.get((c["concept"], p["property"]))
            property_rows.append(
                {
                    "concept": c["concept"],
                    "property": p["property"],
                    "expected": f"{expected.qualified}.{p['column']}",
                    "proposed": f"{prop.table.qualified}.{prop.column}" if prop else None,
                    "found": bool(prop and prop.table == expected and prop.column == p["column"]),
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
    findings = [d.model_dump(mode="json") for d in result.defects]

    def find(kind: set[str], table: str, column: str | None) -> list[dict[str, Any]]:
        return [
            f
            for f in findings
            if f["kind"] in kind
            and f"{f['table']['schema_name']}.{f['table']['table']}".endswith(table)
            and (column is None or f["column"] == column)
        ]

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
            find({"orphans"}, orphans["table"].split(".")[-1], "invoice_id"),
        ),
        ("stale_table", stale["days_before_as_of"], find({"stale_table"}, stale["table"], None)),
        (
            "non_unique_key",
            key["duplicated_values"],
            find(
                {"non_unique_key", "near_unique_repeats"},
                key["table"].split(".")[-1],
                key["column"],
            ),
        ),
        ("mismatched_join_types", types["rows"], find({"mismatched_join_types"}, left[0], left[1])),
    ]
    return [
        {
            "defect": name,
            "planted_count": expected,
            "reported": [f["count"] for f in found],
            "reported_with_exact_count": any(f["count"] == expected for f in found),
            "detail": [f["detail"] for f in found],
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


def _precision(rows: list[dict[str, Any]]) -> dict[str, Any]:
    proposed = [r for r in rows if r["proposed"]]
    correct = sum(1 for r in proposed if r["found"])
    return {
        "proposed": len(proposed),
        "correct": correct,
        "share": round(correct / len(proposed), 4) if proposed else None,
    }
