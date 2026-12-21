"""Known typed bindings only. Preserve every plan, answer and query hash."""

import pytest

from trial.query_target_study import population
from trial.query_target_trino import queries, read, setup, statement


def test_registered_parameter_order_and_receiver():
    controls = list(queries())
    assert len(controls) == 120
    ranked = next(plan for selection, _, plan in controls if selection.top)
    command = statement(ranked)
    assert command.startswith("EXECUTE IMMEDIATE 'SELECT ") and command.endswith(" USING 'EAST', 2")
    assert "LIMIT ?" in command
    assert "EAST" not in ranked.statement
    assert statement(ranked, 0) == "EXPLAIN (TYPE VALIDATE) " + command
    assert statement(ranked, 1) == "EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON) " + command
    assert len(setup(0)) == 1 and len(setup(31)) == 2
    assert len(population(31)) == 125
    assert read([["A", "200"]], ["varchar", "decimal(38,0)"]) == [("A", 200)]
    for invalid in ("1.5", "2e4", 1.3, False):
        with pytest.raises(ValueError):
            read([[invalid]], ["decimal(38,0)"])
    with pytest.raises(ValueError):
        read([["12"]], ["varchar"])


@pytest.mark.parametrize("kind", ["decimal(38, 0)", "decimal(38,0)"])
def test_accept_trino_integer_decimals_only(kind):
    assert read([["-20"]], [kind]) == [(-20,)]
    for invalid in ("decimal(38, 1)", "decimal(30, 0)", "varchar", "double", ""):
        with pytest.raises(ValueError):
            read([["20"]], [invalid])


def test_all_registered_queries_replay_with_their_own_audit():
    import json
    from pathlib import Path

    from trial.holdout_requests import verified
    from trial.query_target_trino import replay

    folder = Path(__file__).resolve().parents[3] / "docs/trials/T-001/query-targets"
    stream = verified(
        "trino.jsonl", "87a01d1611e4196e416cc36f5ece52c0c668060ff3e827e3ca335ecf70d3fde8", folder=folder
    )
    actual = replay([json.loads(line) for line in stream.splitlines()])
    assert actual["mismatches"] == [] and actual["events"] == 1088
    assert actual == json.loads((folder / "trino.json").read_text(encoding="utf-8"))
