"""The local property comparison reads scoped metadata and never executes unvalidated SQL."""

from __future__ import annotations

import pytest

from ontaix_engine.engine import EngineUnavailableError
from trial import check_property_evidence as replay
from trial.trino_source import TrinoMetadataSource


@pytest.mark.parametrize("plan", [[], [(False,)], [(1,)], [(True,), (True,)], [(True,)]])
def test_read_only_after_explicit_validation(monkeypatch: pytest.MonkeyPatch, plan: list[tuple]) -> None:
    sql = "SELECT table_schema, table_name FROM catalog.information_schema.tables"
    calls = []

    def query(self: TrinoMetadataSource, statement: str) -> list[tuple]:
        calls.append(statement)
        return plan if statement.startswith("EXPLAIN") else [("logistics", "events")]

    monkeypatch.setattr(TrinoMetadataSource, "query", query)
    reader = replay.Metadata("127.0.0.1", 18087, "trial")
    validate = f"EXPLAIN (TYPE VALIDATE) {sql}"
    if len(plan) == 1 and plan[0][0] is True:
        assert reader.query(sql) == [("logistics", "events")]
        assert calls == [validate, sql] and reader.reads == 1
    else:
        with pytest.raises(EngineUnavailableError):
            reader.query(sql)
        assert calls == [validate] and reader.reads == 0


def test_freeze_assumptions_as_property_names_only() -> None:
    assert len(replay.ASSUMPTIONS) == 52
    assert {family for family in replay.ASSUMPTIONS.values()} == {"numeric", "temporal", "text"}
    assert all(len(key) == 2 and all(label.strip() for label in key) for key in replay.ASSUMPTIONS)
    assert replay.ASSUMPTIONS["Credit note", "Reason"] == "text"
    assert replay.ASSUMPTIONS["Supplier contract", "Penalty rate per week"] == "numeric"


def test_expected_locations_cannot_change_the_selected_proposals(monkeypatch: pytest.MonkeyPatch) -> None:
    from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, PropertyCandidate
    from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef

    ref = TableRef(source="erp", schema_name="logistics", table="dispatch")
    table = CatalogTable(
        ref=ref,
        columns=(
            CatalogColumn(name="reason_code", type="varchar(8)"),
            CatalogColumn(name="id", type="integer"),
        ),
    )
    parent = ConceptCandidate(concept="Return", table=ref)

    def proposals(provider: str, doc: object) -> tuple[DiscoveryResult, int]:
        prop = PropertyCandidate(
            concept="Return",
            property="Reason",
            table=ref,
            column="reason_code" if provider == "native" else "id",
        )
        return DiscoveryResult(engine=provider, concepts=(parent,), properties=(prop,)), 1

    monkeypatch.setattr(replay.run_hybrid, "_discovery", proposals)
    monkeypatch.setattr(replay.common, "scope_tables", lambda reader: (ref,))
    monkeypatch.setattr(replay, "read_tables", lambda reader, tables: {ref: table})
    monkeypatch.setattr(replay, "ASSUMPTIONS", {("Return", "Reason"): "text"})
    monkeypatch.setattr(
        replay.truth,
        "relationship_specs",
        lambda doc: pytest.fail("Property selection cannot use expected join addresses."),
    )
    for target in ("reason_code", "id"):
        planted = {
            "concept": "Return",
            "source": "erp",
            "table": "logistics.dispatch",
            "properties": [{"property": "Reason", "column": target}],
        }
        report = replay.run({"reference_model": {"concepts": [planted], "relationships": []}}, 18081)
        checks = report["comparisons"]
        for key in ("baseline", "parents", "veto"):
            assert checks[key]["sources"] == {"review": 1}
            assert checks[key]["properties"]["found"] == 0
        for key in ("typed", "corroborated"):
            assert checks[key]["sources"] == {"native": 1}
            assert checks[key]["supported"]["found"] == int(target == "reason_code")
        assert report["validated_reads"] == report["validation_statements"] == 0


def test_invalid_scope_is_rejected_before_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected(*args: object) -> None:
        pytest.fail("No archive or metadata is needed for duplicate labels.")

    monkeypatch.setattr(replay.run_hybrid, "_discovery", unexpected)
    monkeypatch.setattr(replay.common, "scope_tables", unexpected)
    spec = {"concept": "Return", "properties": [{"property": "Reason"}, {"property": " REASON "}]}
    with pytest.raises(EngineUnavailableError, match="Property comparison unavailable"):
        replay.run({"reference_model": {"concepts": [spec]}}, 18081)


@pytest.mark.parametrize("stage", ["read", "archive", "scope", "reference"])
def test_failed_comparison_does_not_quote_input(monkeypatch: pytest.MonkeyPatch, stage: str) -> None:
    import sys
    import traceback

    from ontaix_engine.models.candidates import DiscoveryResult

    def fail(*args: object) -> None:
        raise ValueError("private marker")

    monkeypatch.setattr(sys, "argv", ["trial.check_property_evidence"])
    doc = {"reference_model": {"concepts": [{"concept": "Return", "properties": [{"property": "Reason"}]}]}}
    monkeypatch.setattr(replay, "ASSUMPTIONS", {("Return", "Reason"): "text"})
    monkeypatch.setattr(replay.truth, "load", fail if stage == "reference" else lambda: doc)
    monkeypatch.setattr(
        replay.run_hybrid,
        "_discovery",
        fail if stage == "archive" else lambda key, data: (DiscoveryResult(engine=key), 1),
    )
    if stage == "scope":
        monkeypatch.setattr(replay.truth, "concept_specs", fail)
    monkeypatch.setattr(replay.common, "scope_tables", fail)
    with pytest.raises(SystemExit) as caught:
        replay.main()
    assert "private marker" not in "".join(traceback.format_exception(caught.value))
    assert "Property comparison unavailable" in str(caught.value)
