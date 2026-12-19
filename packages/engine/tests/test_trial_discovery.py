"""Discovery scores follow the reference bindings and fully qualified defect locations."""

from __future__ import annotations

import pytest

from ontaix_engine.models.candidates import (
    ConceptCandidate,
    DefectFinding,
    DiscoveryResult,
    PropertyCandidate,
)
from ontaix_engine.models.catalog import TableRef
from trial.score_discovery import score, score_defects

TABLE = TableRef(source="erp", schema_name="purchasing", table="orders")
OTHER = TABLE.model_copy(update={"schema_name": "history"})
MODEL = {
    "reference_model": {
        "concepts": [
            {
                "concept": "Order",
                "source": "erp",
                "table": "purchasing.orders",
                "properties": [{"property": "Amount", "column": "total"}],
            }
        ],
        "relationships": [],
    }
}


@pytest.mark.parametrize("reverse", [False, True])
def test_distinct_bindings_count_once_regardless_of_order(reverse: bool) -> None:
    correct = ConceptCandidate(concept="Order", table=TABLE)
    prop = PropertyCandidate(concept="Order", property="Amount", table=TABLE, column="total")
    concepts = (
        correct,
        correct.model_copy(update={"evidence": "second observation"}),
        ConceptCandidate(concept="Order", table=OTHER),
    )
    properties = (
        prop,
        prop,
        prop.model_copy(update={"table": OTHER}),
        prop.model_copy(update={"column": "net"}),
    )
    result = DiscoveryResult(
        engine="trial",
        concepts=concepts[::-1] if reverse else concepts,
        properties=properties[::-1] if reverse else properties,
    )
    report = score(result, MODEL)
    assert report["concepts"]["found"] == report["properties"]["found"] == 1
    assert report["precision"]["concepts"] == {"proposed": 2, "correct": 1, "share": 0.5}
    assert report["precision"]["properties"] == {"proposed": 3, "correct": 1, "share": 0.3333}
    assert report["rows"]["concepts"][0]["proposals"] == sorted([TABLE.qualified, OTHER.qualified])
    assert report["rows"]["properties"][0]["proposals"] == sorted(
        [f"{TABLE.qualified}.total", f"{TABLE.qualified}.net", f"{OTHER.qualified}.total"]
    )


def test_a_set_of_incorrect_proposals_does_not_find_a_binding() -> None:
    wrong = ConceptCandidate(concept="Order", table=OTHER)
    other = wrong.model_copy(update={"table": TABLE.model_copy(update={"source": "archive"})})
    result = DiscoveryResult(engine="trial", concepts=(wrong, other))
    report = score(result, MODEL)
    assert report["concepts"]["found"] == 0
    assert report["precision"]["concepts"] == {"proposed": 2, "correct": 0, "share": 0.0}
    assert report["precision"]["properties"] == {"proposed": 0, "correct": 0, "share": None}


def test_the_original_single_binding_result_format_is_preserved() -> None:
    correct = ConceptCandidate(concept="Order", table=TABLE)
    result = DiscoveryResult(engine="trial", concepts=(correct,))
    report = score(result, MODEL)
    assert report["rows"]["concepts"] == [
        {"concept": "Order", "expected": TABLE.qualified, "proposed": TABLE.qualified, "found": True}
    ]
    assert report["rows"]["properties"][0]["proposed"] is None


DEFECTS = {
    "defects": {
        "missing_promised_dates": {"table": "purchasing.orders", "column": "promised", "missing": 7},
        "duplicate_suppliers": {"table": "masterdata.supplier", "extra_rows": 7},
        "orphan_invoice_lines": {"table": "dbo.invoice_line", "orphan_lines": 7},
        "stale_table": {"table": "masterdata.prices", "column": "as_of", "days_before_as_of": 7},
        "non_unique_key": {"table": "wms.receipt", "column": "receipt_no", "duplicated_values": 7},
        "mismatched_join_types": {
            "join": "logistics.delivery.order_ref = purchasing.orders.order_id",
            "rows": 7,
        },
    }
}
LOCATIONS = (
    ("missing_values", "erp", "purchasing", "orders", "promised"),
    ("near_unique_repeats", "erp", "masterdata", "supplier", "vat_no"),
    ("orphans", "fin", "dbo", "invoice_line", "invoice_id"),
    ("stale_table", "erp", "masterdata", "prices", "as_of"),
    ("non_unique_key", "wms", "wms", "receipt", "receipt_no"),
    ("mismatched_join_types", "erp", "logistics", "delivery", "order_ref"),
)


def _findings() -> tuple[DefectFinding, ...]:
    return tuple(
        DefectFinding(
            kind=kind, table=TableRef(source=source, schema_name=schema, table=table), column=column, count=7
        )
        for kind, source, schema, table, column in LOCATIONS
    )


def test_all_six_exact_counts_require_the_correct_defect_locations() -> None:
    rows = score_defects(DiscoveryResult(engine="trial", defects=_findings()), DEFECTS)
    assert len(rows) == 6 and all(row["reported_with_exact_count"] for row in rows)


@pytest.mark.parametrize("field", ["source", "schema_name", "table", "column", "kind", "count"])
def test_a_similar_name_or_count_at_another_location_does_not_earn_credit(field: str) -> None:
    altered = []
    for finding in _findings():
        if field in {"source", "schema_name", "table"}:
            table = finding.table.model_copy(update={field: "old_" + getattr(finding.table, field)})
            change = {"table": table}
        else:
            change = {field: 6 if field == "count" else "other"}
        altered.append(finding.model_copy(update=change))
    rows = score_defects(DiscoveryResult(engine="trial", defects=tuple(altered)), DEFECTS)
    assert not any(row["reported_with_exact_count"] for row in rows)
    if field != "count":
        assert not any(row["reported"] for row in rows)
