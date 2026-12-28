"""Verify the stored Q10 count and its contributing IDs against R09 on generated receipts."""

from __future__ import annotations

import json
import sqlite3
import sys
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import Catalog, ConceptBinding, PropertyBinding, TableRef
from trial import common, hybrid, run_hybrid

NOTES = (None, "", " ", "   ", "\t", "\n", "\u2003", "0", " 0 ", "NULL", "A-12", "D'9")
COPIES = 1_000
DIAGNOSTIC = "SELECT COUNT(*) FROM wms.wareneingang WHERE lieferschein_nr IS NULL"
TABLE = TableRef(source="wms", schema_name="wms", table="wareneingang")
CATALOG = Catalog(
    concepts=(ConceptBinding(concept="Goods receipt", table=TABLE, key=("we_id",)),),
    properties=(
        PropertyBinding(concept="Goods receipt", property="Delivery note", column="lieferschein_nr"),
    ),
)


def _recorded(engine: str) -> tuple[dict[str, Any], str]:
    name = f"drafting-{engine}"
    doc = json.loads((common.RESULTS / f"{name}.json").read_text(encoding="utf-8"))
    (row,) = [row for row in doc["rows"] if row["id"] == "Q10"]
    assert doc["run"] == name
    assert doc["engine"] == ("native" if engine == "native" else "nvidia-auto-ontology")
    assert row["kind"] == "count" and row["origin"] == "rules.R09"
    assert doc["truth_data_sha256"]
    return row, doc["truth_data_sha256"]


def test_the_event_definition_does_not_make_blank_notes_equivalent_to_missing_notes() -> None:
    native, digest = _recorded("native")
    vendor, other = _recorded("nvidia")
    assert digest == other and native["question"] == vendor["question"]
    event = hybrid.Event(
        "Goods receipt",
        "posting",
        "posted",
        "A goods receipt is the posting in the warehouse system when the goods are counted in at the dock.",
    )
    gap = hybrid.read_draft(native, "native")
    proposal = hybrid.read_draft(vendor, "nvidia-auto-ontology")
    assert hybrid.choose(gap, proposal, CATALOG) is gap
    assert not hybrid.event_review(native["question"], gap, proposal, CATALOG, event)
    narrow = hybrid.read_draft(
        {"sql": DIAGNOSTIC, "executed_by_engine": False, "in_release_catalog": True}, "diagnostic"
    )
    assert hybrid.event_review(native["question"], gap, narrow, CATALOG, event)


def _fixture() -> str:
    def literal(value: str | None) -> str:
        return "NULL" if value is None else "'" + value.replace("'", "''") + "'"

    numbers = ",".join(f"({i})" for i in range(COPIES))
    notes = ",".join(f"({i},{literal(note)})" for i, note in enumerate(NOTES, 1))
    return (
        f"WITH copies(n) AS (VALUES {numbers}), notes(k, value_text) AS (VALUES {notes}), "
        f"wareneingang(we_id, lieferschein_nr) AS "
        f"(SELECT n * {len(NOTES)} + k, value_text FROM copies CROSS JOIN notes) "
    )


def measure(read: Callable[[str], list[tuple]]) -> dict[str, dict[str, int]]:
    row, _ = _recorded("nvidia")
    (query,) = sqlglot.parse(row["sql"], read="trino")
    if not isinstance(query, exp.Select) or len(query.expressions) != 1:
        raise ValueError("unexpected receipt aggregate")
    query.set("expressions", [query.expressions[0].unalias()])
    if query != sqlglot.parse_one(DIAGNOSTIC + " OR TRIM(lieferschein_nr) = ''", read="trino"):
        raise ValueError("the archived receipt query changed")
    inputs = _fixture()
    observations = {}
    for key, statement in (("nvidia", query), ("diagnostic", sqlglot.parse_one(DIAGNOSTIC, read="trino"))):
        # Keep the entire predicate and redirect only the table to the in-memory fixture.
        (table,) = statement.find_all(exp.Table)
        table.set("db", None)
        [(count,)] = read(inputs + statement.sql(dialect="trino"))
        statement.set("expressions", [exp.column("we_id")])
        rows = read(inputs + statement.sql(dialect="trino"))
        observed = {identifier for (identifier,) in rows}
        assert len(rows) == len(observed) == count
        assert all(type(i) is int and 1 <= i <= len(NOTES) * COPIES for i in observed)
        observations[key] = observed

    expected = {i for i, note in enumerate(NOTES * COPIES, 1) if note is None}
    assert observations["diagnostic"] == expected
    assert expected < observations["nvidia"]
    # Audit membership by value to expose differences between SQL dialects.
    summary = {}
    for name, ids in observations.items():
        selected = [
            len(ids.intersection(range(k, len(NOTES) * COPIES + 1, len(NOTES))))
            for k in range(1, len(NOTES) + 1)
        ]
        assert all(size in (0, COPIES) for size in selected)
        summary[name] = {
            "count": len(ids),
            "correct": len(ids & expected),
            "extra": len(ids - expected),
            "missed": len(expected - ids),
            **{repr(note): size for note, size in zip(NOTES, selected, strict=True)},
        }
    return summary


def test_the_recorded_count_includes_present_but_blank_notes() -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA query_only = ON")

        def read(sql: str) -> list[tuple]:
            db.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
            return db.execute(sql).fetchall()

        results = measure(read)
    for note in NOTES:
        recorded = note is None or note.strip(" ") == ""
        assert results["nvidia"][repr(note)] == (COPIES if recorded else 0)
        assert results["diagnostic"][repr(note)] == (COPIES if note is None else 0)


@pytest.mark.parametrize("frozen", [False, True])
def test_new_replay_output_cannot_replace_the_archived_event_probe(
    frozen: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Only exercise CLI output placement, with the original replay as the serialization input.
    payload = json.loads((common.RESULTS / "hybrid" / "replay.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(common, "REPO", tmp_path)
    monkeypatch.setattr(common, "RESULTS", tmp_path / "archive")
    monkeypatch.setattr(run_hybrid.truth, "load", lambda: {})
    label = "hybrid-replay-frozen" if frozen else "hybrid-replay"
    payload["run"] = label

    def replay(doc: dict, port: int, event: object, *, frozen_joins: bool) -> dict[str, Any]:
        assert frozen_joins is frozen
        return payload

    monkeypatch.setattr(run_hybrid, "run", replay)
    monkeypatch.setattr(sys, "argv", ["trial.run_hybrid"] + (["--frozen-joins"] if frozen else []))
    archive = common.RESULTS / "hybrid" / "replay.json"
    archive.parent.mkdir(parents=True)
    archive.write_text("unchanged", encoding="utf-8")
    run_hybrid.main()
    assert archive.read_text(encoding="utf-8") == "unchanged"
    repeat = tmp_path / ".engine" / "partial" / f"{label}.json"
    assert json.loads(repeat.read_text(encoding="utf-8")) == payload
