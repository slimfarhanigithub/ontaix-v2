"""Scores of a discovery result against the truth file: bindings found, joins found, defects reported."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from ontaix_engine.models.candidates import DefectFinding, DiscoveryResult
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.release import table_identity
from trial import truth


def _label(name: str) -> str:
    return name.strip().casefold()


type _Edge = frozenset[tuple[TableRef, str]]


def _identity(edge: _Edge) -> frozenset[tuple[str, str, str, str]]:
    return frozenset((*table_identity(ref), _label(column)) for ref, column in edge)


def _supported(result: DiscoveryResult, truth_doc: dict[str, Any]) -> dict[str, Any]:
    """Count unambiguous exact locations. A spelling variant may contest but never supply one."""
    parents: dict[str, set[tuple[str, TableRef]]] = defaultdict(set)
    fields: dict[tuple[str, str], set[tuple[str, str, TableRef, str]]] = defaultdict(set)
    for c in result.concepts:
        parents[_label(c.concept)].add((c.concept, c.table))
    for p in result.properties:
        fields[_label(p.concept), _label(p.property)].add((p.concept, p.property, p.table, p.column))

    locations: Counter[TableRef] = Counter()
    supported: set[TableRef] = set()
    concepts, properties, relationships = [], [], []
    for spec in truth.concepts(truth_doc):
        name = spec["concept"]
        table = truth.table_ref(spec["source"], spec["table"])
        locations[table] += 1
        exact = parents[_label(name)] == {(name, table)}
        concepts.append(exact)
        if exact:
            supported.add(table)
        for prop in spec["properties"]:
            field = prop["property"]
            options = fields[_label(name), _label(field)]
            properties.append(exact and options == {(name, field, table, prop["column"])})

    # These are physical joins. Neither a direction nor a relationship name is inferred.
    confirmed: set[_Edge] = set()
    denied = set()
    for link in result.joins:
        edge = frozenset(((link.from_table, link.from_column), (link.to_table, link.to_column)))
        if link.confirmed_by_data is True:
            confirmed.add(edge)
        else:
            denied.add(_identity(edge))
    for rel in truth_doc["reference_model"]["relationships"]:
        edge = frozenset((truth.column_ref(rel["column"]), truth.column_ref(rel["refers_to"])))
        relationships.append(
            edge in confirmed
            and _identity(edge) not in denied
            and all(table in supported and locations[table] == 1 for table, _ in edge)
        )
    return {
        "concepts": _coverage(concepts),
        "properties": _coverage(properties),
        "relationships": _coverage(relationships),
    }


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
        "supported": _supported(result, truth_doc),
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


def _endpoint(value: object) -> tuple[TableRef, str]:
    # The reference file uses exactly schema.table.column, including the contracts and wms sources.
    if (
        not isinstance(value, str)
        or len(value.split(".")) != 3
        or not all(part.isidentifier() for part in value.split("."))
    ):
        raise ValueError("invalid reference join target")
    return truth.column_ref(value)


def score_defects(result: DiscoveryResult, truth_doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Each planted defect, with the finding of the result that matches its table, column and count."""
    planted = truth_doc["defects"]

    def find(
        kinds: set[str], table: str, column: str, *, target: tuple[TableRef, str] | None = None
    ) -> list[DefectFinding]:
        location = truth.column_ref(f"{table}.{column}")
        found = [f for f in result.defects if f.kind in kinds and (f.table, f.column) == location]
        if target is None:
            return found
        return [f for f in found if f.target and (f.target.table, f.target.column) == target]

    missing = planted["missing_promised_dates"]
    dup = planted["duplicate_suppliers"]
    orphans = planted["orphan_invoice_lines"]
    stale = planted["stale_table"]
    key = planted["non_unique_key"]
    types = planted["mismatched_join_types"]
    left, right = types["join"].split(" = ")
    _endpoint(left)
    source, column = left.rsplit(".", 1)
    # The trial's invoice line fixture requires a non-null invoice reference on every line.
    line, _ = _endpoint(f"{orphans['table']}.invoice_id")
    (population,) = [
        item["by_table"][line.table] for item in truth_doc["data_sources"] if item["name"] == line.source
    ]

    def exact(name: str, expected: int, found: list[DefectFinding]) -> bool:
        # Multiple observations must agree. A lone correct guess amid contradictory counts is insufficient.
        if type(expected) is not int or not found or any(f.count != expected for f in found):
            return False
        if name not in {"orphan_invoice_lines", "mismatched_join_types"}:
            return True
        target = found[0].target
        if target is None or any(f.target != target for f in found):
            return False
        if name == "orphan_invoice_lines":
            missing_keys = orphans["missing_invoices"]
            return (
                type(population) is int
                and type(missing_keys) is int
                and 0 < missing_keys <= expected
                and target.matched + expected == population
                and target.missing_targets == missing_keys
            )
        overlap = types["matching_after_cast"]
        if type(overlap) is not int or not 0 < overlap <= expected or target.matched != overlap:
            return False
        unmatched = expected - overlap
        return 1 <= target.missing_targets <= unmatched if unmatched else target.missing_targets == 0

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
            find({"orphans"}, orphans["table"], "invoice_id", target=_endpoint(orphans["refers_to"])),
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
        (
            "mismatched_join_types",
            types["rows"],
            find({"mismatched_join_types"}, source, column, target=_endpoint(right)),
        ),
    ]
    return [
        {
            "defect": name,
            "planted_count": expected,
            "reported": [f.count for f in found],
            "reported_with_exact_count": exact(name, expected, found),
            "detail": [f.detail for f in found],
            "targets": [f.target.model_dump(mode="json") for f in found if f.target is not None],
        }
        for name, expected, found in rows
    ]


def _share(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return _coverage([row["found"] for row in rows])


def _coverage(rows: list[bool]) -> dict[str, Any]:
    found = sum(rows)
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
