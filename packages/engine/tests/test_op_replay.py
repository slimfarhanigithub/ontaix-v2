"""Preserve the blind result, failed parser events, and witness counterexamples."""

import copy
import json

import pytest

from trial import op_plan_audit as audit
from trial import op_replay as replay
from trial.paired_screen import evaluate
from trial.transfer_replay import inspect as original


@pytest.fixture(scope="module")
def result():
    return replay.audit()


def test_preserve_all_positions_including_missing_calculations(result):
    main, extra = result
    summary = evaluate(main, extra)
    assert not summary["qualifies"]
    assert {k for k, v in summary["criteria"].items() if not v} == {"accuracy", "strict_wins"}
    assert len(main["cases"]) == 90 and len(extra["cells"]) == 25
    assert (main["events"], extra["events"]) == (1025, 115)
    assert (main["actual_reads"], extra["actual_reads"]) == (192, 21)
    assert (main["populations"], extra["populations"]) == (24, 3)
    for arm, expected in {
        "native": (1, 1, 0, 0, 0),
        "langchain": (1, 0, 3, 0, 34),
        "llamaindex": (2, 1, 3, 6, 39),
        "haystack": (2, 2, 3, 6, 25),
        "pydantic_ai": (2, 2, 3, 6, 25),
    }.items():
        record = summary["arms"][arm]
        keys = ("correct", "including_witness", "false_acceptances", "wrong_repeat", "wrong_figures")
        assert tuple(record[k] for k in keys) == expected
        assert main["arms"][arm]["repeat_text"] == main["arms"][arm]["repeat_status_and_values"] == 3
        assert main["arms"][arm]["correct_twice"] == 0
    assert main["arms"]["native"]["numbers"] == main["arms"]["native"]["actual_reads"] == 0
    assert main["arms"]["native"]["first_status"] == {"correct_gap": 1, "invalid": 14}


def test_missing_facts_never_run_and_accidental_matches_do_not_pass_witness(result):
    main, extra = result
    gaps = [c for c in main["cases"] if c["index"] == 4]
    assert len(gaps) == 15 and sum(c["kind"] == "sql" for c in gaps) == 3
    assert all(not c["populations"] for c in gaps)
    assert all(c["index"] != 4 for c in extra["cells"])
    assert sum(c["status"] == "plan" for c in extra["cells"]) == 4
    for arm in ("langchain", "llamaindex"):

        def match(c, arm=arm):
            return (c["arm"], c["domain"], c["index"]) == (arm, 52, 0)

        (first,) = filter(match, main["cases"])
        (again,) = filter(match, extra["cells"])
        assert first["status"] == "correct"
        assert (again["observed"], again["expected"]) == (133, 30)


@pytest.fixture(scope="module")
def rejection():
    events = list(
        map(json.loads, (replay.ROOT / "observations.jsonl").read_text(encoding="utf-8").splitlines())
    )
    decisions = list(
        map(json.loads, (replay.ROOT / "decisions.jsonl").read_text(encoding="utf-8").splitlines())
    )
    early = [r for r in events if any(a["group"] is None for a in r["audit"])]
    assert len(early) == 51
    for r in early:
        sql = decisions[r["position"]]["sql"]
        assert audit.inspect(r, sql, set(), 0)["verdict"] == "planner"
        assert r["rows"] is None and len(r["audit"]) == 1
        with pytest.raises(ValueError):
            original(r, sql, set(), 0)
    return early[0], decisions[early[0]["position"]]["sql"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("client", "wrong"),
        ("user", "t001_setup"),
        ("state", "FINISHED"),
        ("inputs", ["memory"]),
        ("error", "TYPE_MISMATCH"),
        ("error", None),
        ("ns", True),
        ("group", []),
        ("group", ["trial"]),
        ("decimal", ["decimal(4,0)", "1"]),
        ("parser_error_type", "EXTERNAL"),
    ],
)
def test_only_correlated_failed_syntax_validation_can_lack_a_group(rejection, field, value):
    item, sql = rejection
    row = copy.deepcopy(item)
    row["audit"][0][field] = value
    with pytest.raises(ValueError):
        audit.inspect(row, sql, set(), 0)


def test_no_extra_query_or_result_can_hide_behind_parser_failure(rejection):
    row, sql = rejection
    previous = {row["audit"][0]["id"]}
    for tampered in (dict(row, audit=row["audit"] * 2), dict(row, rows=[]), dict(row, rows=[[0]])):
        with pytest.raises(ValueError):
            audit.inspect(tampered, sql, set(), 0)
    with pytest.raises(ValueError):
        audit.inspect(row, sql, previous, 0)
    with pytest.raises(ValueError):
        audit.inspect(row, sql + " ", set(), 0)
