"""Changing the promise dates must change eligibility, independently of the SQL proposal."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from trial import common
from trial.check_delivery_rates import candidates, evaluate, sqlite_read
from trial.delivery_data import Rate, cases, reference


def test_the_same_late_and_on_time_deliveries_define_both_rates() -> None:
    fixtures = {case.name: case for case in cases()}
    assert fixtures == {case.name: case for case in cases()}
    assert len(fixtures) >= 7
    for plant in ("P300", None):
        control = reference(fixtures["control"], plant)
        missing = reference(fixtures["missing"], plant)
        assert control == Rate(on_time=1, eligible=2, excluded=0)
        assert missing == Rate(on_time=1, eligible=2, excluded=1)
        assert control.percent == missing.percent == Decimal("50.0")
        empty = reference(fixtures["all_missing"], plant)
        assert empty.excluded and not empty.eligible and empty.percent is None
    edge = fixtures["boundaries"]
    assert reference(edge, "P300").percent == Decimal("66.7")
    assert reference(edge, None).percent == Decimal("50.0")
    assert all(d.po_id in c.orders for c in fixtures.values() for d in c.deliveries)


@pytest.mark.parametrize("question", ["Q04", "Q05"])
def test_the_archive_loses_the_exclusion_on_independent_data(question: str) -> None:
    rows = evaluate(sqlite_read, question)
    assert len(rows) == len(cases())
    for row in rows:
        result = row["observed"]
        assert result["diagnostic"] == row["expected"]
        if row["case"] in {"control", "boundaries"}:
            assert result["native"] == result["nvidia"] == row["expected"]
        elif row["case"] == "missing":
            assert result["native"] == result["nvidia"] == "33.3"
            assert row["expected"] == "50.0"
        elif row["case"] == "all_missing":
            assert result["native"] == result["nvidia"] == "0.0"
            assert row["expected"] is None
        else:
            assert row["excluded"] > 0 and row["eligible"] > 0
            assert Decimal(result["native"]) < Decimal(row["expected"])
            assert Decimal(result["nvidia"]) < Decimal(row["expected"])


def test_the_queries_only_read_generated_relations() -> None:
    for question in ("Q04", "Q05"):
        proposals = candidates(question)
        assert set(proposals) == {"native", "nvidia", "diagnostic"}
        for sql in proposals.values():
            assert "erp." not in sql and "logistics." not in sql
            assert "inbound_delivery" in sql and "po_header" in sql
    with pytest.raises(ValueError):
        candidates("Q01")


@pytest.mark.parametrize(
    ("target", "field", "value"),
    [
        ("file", "engine", "unrelated"),
        ("file", "truth_data_sha256", "0" * 64),
        ("row", "origin", "metrics.M01 2026-10 P300"),
        ("row", "question", "A different question"),
        ("row", "sql", "SELECT 100.0"),
        ("row", "sql", "SELECT count(*) FROM masterdata.vendor"),
        ("row", "sql", "SELECT count(*) FROM logistics.inbound_delivery"),
    ],
)
def test_mismatched_archives_stop_before_any_plan(
    target: str, field: str, value: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for engine in ("native", "nvidia"):
        source = common.RESULTS / f"drafting-{engine}.json"
        data = json.loads(source.read_text(encoding="utf-8"))
        if engine == "native":
            row = next(item for item in data["rows"] if item["id"] == "Q04")
            (data if target == "file" else row)[field] = value
        (tmp_path / source.name).write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(common, "RESULTS", tmp_path)

    def unexpected_read(*args: object) -> list[tuple]:
        pytest.fail("incompatible evidence reached a reader")

    with pytest.raises(ValueError):
        evaluate(unexpected_read, "Q04")


def test_each_local_rate_result_with_its_exclusions_reproduces_the_trino_report() -> None:
    report = common.RESULTS / "hybrid" / "delivery-rates.json"
    archived = json.loads(report.read_text(encoding="utf-8"))
    assert archived["database"] == "trino" and archived["run"] == "delivery-rates"
    assert set(archived["questions"]) == {"Q04", "Q05"}
    assert archived["questions"] == {q: evaluate(sqlite_read, q) for q in ("Q04", "Q05")}
