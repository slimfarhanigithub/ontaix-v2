"""Discovery scores follow the reference bindings and fully qualified defect locations."""

from __future__ import annotations

from copy import deepcopy

import pytest
from pydantic import ValidationError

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
    "data_sources": [{"name": "fin", "by_table": {"invoice_line": 10}}],
    "defects": {
        "missing_promised_dates": {"table": "purchasing.orders", "column": "promised", "missing": 7},
        "duplicate_suppliers": {"table": "masterdata.supplier", "extra_rows": 7},
        "orphan_invoice_lines": {
            "table": "dbo.invoice_line",
            "refers_to": "dbo.invoice.invoice_id",
            "orphan_lines": 7,
            "missing_invoices": 4,
        },
        "stale_table": {"table": "masterdata.prices", "column": "as_of", "days_before_as_of": 7},
        "non_unique_key": {"table": "wms.receipt", "column": "receipt_no", "duplicated_values": 7},
        "mismatched_join_types": {
            "join": "logistics.delivery.order_ref = purchasing.orders.order_id",
            "matching_after_cast": 7,
            "rows": 7,
        },
    },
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
    targets = {
        "mismatched_join_types": {"table": TABLE, "column": "order_id", "matched": 7, "missing_targets": 0},
        "orphans": {
            "table": TableRef(source="fin", schema_name="dbo", table="invoice"),
            "column": "invoice_id",
            "matched": 3,
            "missing_targets": 4,
        },
    }
    return tuple(
        DefectFinding.model_validate(
            {
                "kind": kind,
                "table": TableRef(source=source, schema_name=schema, table=table),
                "column": column,
                "count": 7,
                "target": targets.get(kind),
            }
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


@pytest.mark.parametrize("defect", ["mismatched_join_types", "orphan_invoice_lines"])
@pytest.mark.parametrize("change", ["no-target", "source", "schema_name", "table", "column"])
def test_correct_left_column_and_count_cannot_substitute_for_the_right_endpoint(
    defect: str, change: str
) -> None:
    finding = _findings()[5 if defect == "mismatched_join_types" else 2]
    fields = finding.model_dump()
    target = fields.get("target")
    if change == "no-target":
        fields.pop("target", None)
    elif target is not None:
        if change == "column":
            target["column"] = "other_id"
        else:
            target["table"][change] = "different"
    # Even an explanation naming the right target does not establish a match.
    fields["detail"] = "purchasing.orders.order_id and dbo.invoice.invoice_id"
    result = DiscoveryResult(engine="trial", defects=(DefectFinding.model_validate(fields),))
    row = next(r for r in score_defects(result, DEFECTS) if r["defect"] == defect)
    assert not row["reported_with_exact_count"] and not row["reported"]


@pytest.mark.parametrize("matches", [0, 1, 6, 8])
def test_mismatched_join_must_reproduce_the_reference_overlap(matches: int) -> None:
    fields = _findings()[5].model_dump()
    fields["target"] = {"table": TABLE, "column": "order_id", "matched": matches, "missing_targets": 0}
    result = DiscoveryResult(engine="trial", defects=(DefectFinding.model_validate(fields),))
    row = next(r for r in score_defects(result, DEFECTS) if r["defect"] == "mismatched_join_types")
    assert not row["reported_with_exact_count"]


def test_conflicting_reports_cannot_earn_credit_with_one_lucky_count() -> None:
    records = _findings()
    result = DiscoveryResult(
        engine="trial", defects=records + tuple(f.model_copy(update={"count": 1}) for f in records)
    )
    assert not any(row["reported_with_exact_count"] for row in score_defects(result, DEFECTS))


@pytest.mark.parametrize("value", [False, True, 7.0, "7", -1])
def test_counts_must_be_nonnegative_integers(value: object) -> None:
    fields = _findings()[5].model_dump()
    with pytest.raises(ValidationError):
        DefectFinding.model_validate({**fields, "count": value})
    fields["target"]["matched"] = value
    with pytest.raises(ValidationError):
        DefectFinding.model_validate(fields)


def test_an_unspecified_reference_destination_never_falls_back_to_matching_only_the_left() -> None:
    doc = deepcopy(DEFECTS)
    doc["defects"]["orphan_invoice_lines"]["refers_to"] = None
    with pytest.raises(ValueError, match="target"):
        score_defects(DiscoveryResult(engine="trial", defects=_findings()), doc)


def test_report_preserves_the_observed_destinations_and_overlap_for_review() -> None:
    result = DiscoveryResult(engine="trial", defects=_findings())
    report = {r["defect"]: r for r in score_defects(result, DEFECTS)}
    for index, name in ((2, "orphan_invoice_lines"), (5, "mismatched_join_types")):
        finding = result.defects[index]
        assert finding.target is not None
        assert report[name]["targets"] == [finding.target.model_dump(mode="json")]


@pytest.mark.parametrize(
    "field,value", [("matched", 999999), ("matched", 0), ("missing_targets", 3), ("missing_targets", 7)]
)
def test_orphan_evidence_must_match_the_total_population_and_distinct_missing_keys(
    field: str, value: int
) -> None:
    base = _findings()[2]
    fields = base.model_dump()
    fields["target"][field] = value
    changed = DefectFinding.model_validate(fields)
    for findings in [(changed,), (changed, base)]:
        row = next(
            r
            for r in score_defects(DiscoveryResult(engine="trial", defects=findings), DEFECTS)
            if r["defect"] == "orphan_invoice_lines"
        )
        assert not row["reported_with_exact_count"]


@pytest.mark.parametrize("bad", ["dbo.invoice.invoice_id.ignored", "dbo..invoice_id", "dbo.invoice.", ""])
def test_malformed_reference_target_cannot_be_truncated_to_a_match(bad: str) -> None:
    doc = deepcopy(DEFECTS)
    doc["defects"]["orphan_invoice_lines"]["refers_to"] = bad
    with pytest.raises(ValueError, match="target"):
        score_defects(DiscoveryResult(engine="trial", defects=_findings()), doc)
    doc = deepcopy(DEFECTS)
    doc["defects"]["mismatched_join_types"]["join"] += ".unexpected"
    with pytest.raises(ValueError, match="target"):
        score_defects(DiscoveryResult(engine="trial", defects=_findings()), doc)


@pytest.mark.parametrize(("keys", "eligible"), [(0, False), (1, True), (2, True), (3, False)])
def test_partial_overlap_requires_a_possible_distinct_missing_count(keys: int, eligible: bool) -> None:
    doc = deepcopy(DEFECTS)
    doc["defects"]["mismatched_join_types"]["matching_after_cast"] = 5
    fields = _findings()[5].model_dump()
    fields["target"].update(matched=5, missing_targets=keys)
    scored = score_defects(
        DiscoveryResult(engine="trial", defects=(DefectFinding.model_validate(fields),)), doc
    )
    row = next(r for r in scored if r["defect"] == "mismatched_join_types")
    assert row["reported_with_exact_count"] is eligible
