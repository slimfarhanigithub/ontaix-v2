"""Source pressure and count consistency on the independent PostgreSQL trial."""

from __future__ import annotations

from copy import deepcopy

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import TableRef
from trial import postgres_load as study
from trial.profile_groups import grouped_frequencies

REF = TableRef(source="erp", schema_name="dispatch", table='order "lines"')


def test_grouping_reads_the_declared_source_once_with_quoted_names() -> None:
    sql = grouped_frequencies(REF, {"value": (100, 6), 'label "a"': (59, 12), "day's end": (15, 9)})
    (statement,) = sqlglot.parse(sql, read="trino")
    assert isinstance(statement, exp.Select)
    (source,) = statement.find_all(exp.Table)
    assert (source.catalog, source.db, source.name) == (REF.source, REF.schema_name, REF.table)
    assert "GROUPING SETS" in sql and "UNION" not in sql
    assert {node.name for node in statement.find_all(exp.Column)} >= {"value", 'label "a"', "day's end"}
    assert "'day''s end'" in sql


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"d": (None, 1)},
        {"d": (False, 1)},
        {"d": (1, True)},
        {"d": (1.0, 1)},
        {"d": (1, 2)},
        {"d": (1, 0)},
        {"d": (14, 13)},
        {"day": (23, 1), "DAY": (23, 1)},
        {" ": (4, 2)},
        {f"c{i}": (3, 2) for i in range(9)},
    ],
)
def test_ineligible_frequency_groups_are_rejected_before_rendering(fields: dict) -> None:
    with pytest.raises(ValueError):
        grouped_frequencies(REF, fields)


def test_source_and_coordinator_are_separate_measurements() -> None:
    data = study.load()
    summary = study.audit(data)
    assert summary["amounts"]["split"]["view_calls"] == 32
    assert summary["amounts"]["grouped"]["view_calls"] == 8
    for run in ("frequencies", "repeat"):
        assert summary[run]["baseline"]["view_calls"] == 32
        assert summary[run]["candidate"]["view_calls"] == 8
    assert summary["frequencies"]["baseline"]["source_peak"] is None
    assert summary["repeat"]["baseline"]["source_peak"] > 2
    assert summary["repeat"]["candidate"]["source_peak"] <= 2


@pytest.mark.parametrize(
    "damage",
    [
        "missing",
        "extra",
        "invalid_plan",
        "wrong_rows",
        "timestamp",
        "sample",
        "timeout",
        "tag",
        "aggregate",
        "stale",
        "source",
        "counter",
        "duplicate",
        "labels",
        "drift",
        "faked_peak",
    ],
)
def test_one_missing_or_changed_measurement_cannot_improve_the_result(damage: str) -> None:
    data = deepcopy(study.load())
    amounts = data["amounts"]
    batch = amounts["batches"][0]
    plan, read = batch["events"]
    if damage == "missing":
        batch["events"].pop()
    if damage == "extra":
        amounts["batches"].append(batch)
    if damage == "invalid_plan":
        plan["rows"] = [[1]]
    if damage == "wrong_rows":
        read["rows"][0][1] += 1
    if damage == "timestamp":
        read["start"] = read["end"]
    if damage == "sample":
        amounts["samples"][2][0] = amounts["samples"][1][0]
    if damage == "timeout":
        amounts["batches"][-2]["events"][1]["state"] = "FINISHED"
    if damage == "tag":
        read["sql_sha256"] = "f" * 64
    if damage == "aggregate":
        data["counts"]["batches"][0]["events"][1]["rows"][0][4] = 5
    if damage == "stale":
        data["frequencies"]["batches"][-1]["events"][1]["rows"].append(["tier", "", 1])
    if damage == "source":
        amounts["source"]["branches"].pop()
    if damage == "counter":
        data["repeat"]["source"]["counts"]["execute"] += 1
    if damage == "duplicate":
        read["id_sha256"] = plan["id_sha256"]
    if damage == "labels":
        read["identity"] = "checker"
    if damage == "drift":
        data["repeat"]["batches"][0]["events"][1]["rows"][0][2] = True
    if damage == "faked_peak":
        amounts["samples"][2][1]["1"] = 5
    with pytest.raises(ValueError):
        study.audit(data)


@pytest.mark.parametrize("filename", ["protocol.txt", "frequency-protocol.txt"])
def test_locked_source_protocols_cannot_be_substituted(
    filename: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pathlib import Path

    read = Path.read_text

    def changed(self: Path, *args, **kwargs) -> str:
        return "changed" if self.name == filename else read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", changed)
    with pytest.raises(ValueError):
        study.load()


@pytest.mark.parametrize("damage", ["early", "sample_time", "branch_time", "rows_bool"])
def test_semantic_checks_hold_independently_of_the_archive_hash(
    damage: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = study.load()
    record = data["amounts"]
    batch = record["batches"][0]
    plan, read = batch["events"]
    if damage == "early":
        read["start"] = plan["start"]
    if damage == "sample_time":
        for sample in record["samples"]:
            sample[0] += 30000
    if damage == "branch_time":
        record["source"]["branches"][0][2] += 30000
    if damage == "rows_bool":
        read["physical_rows"] = True
    monkeypatch.setattr(study, "load", lambda: data)
    with pytest.raises(ValueError):
        study.audit(data)
