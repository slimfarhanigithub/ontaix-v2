"""Report ordering and calendar stretches without external data or model calls."""

import json
import sqlite3
from contextlib import closing

import pytest

from ontaix_engine.analytics.calculation import compile_calculation
from trial.typed_requests import release


def measured(rows, steps, result):
    r = release(29)
    q = compile_calculation({"steps": steps, "result": result}, r)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("ATTACH DATABASE ':memory:' AS ops")
        db.execute("CREATE TABLE ops.nursery_movements (" + ",".join(r.fields) + ")")
        db.executemany("INSERT INTO ops.nursery_movements VALUES (?,?,?,?,?,?,?,?,?)", rows)
        db.execute("PRAGMA query_only=ON")
        sql = q.sql.replace(r.table, "ops.nursery_movements")
        db.execute("EXPLAIN QUERY PLAN " + sql, q.parameters).fetchall()
        return db.execute(sql, q.parameters).fetchone()[0]


def event(i, day, units, cents, area="Rose", entity=1, code="D"):
    return (i, entity, day, code, units, cents, "note", area, False)


def test_sort_by_value_then_id_is_deterministic_with_signed_amounts_and_hidden_rows():
    rows = [
        event(3, "2026-03-01", 9, -11),
        event(2, "2026-03-15", 9, -7),
        event(7, "2026-03-02", 10, 8),
        event(8, "2026-03-03", 2, 4),
        event(1, "2026-03-04", 99, 300, "Palm"),
    ]
    steps = [
        ["window", [], {"v0": ["row_by", ["units", "desc"], ["id", "asc"]]}],
        ["filter", ["le", "v0", 2]],
    ]
    for data in (rows, rows[::-1]):
        assert measured(data, steps, ["sum", "cents"]) == 1
        assert measured(data, steps, ["sum", "units"]) == 19
    assert measured(rows[:1], steps, ["sum", "cents"]) == -11
    assert measured([], steps, ["sum", "cents"]) == 0
    q = compile_calculation({"steps": steps, "result": ["sum", "cents"]}, release(29))
    assert "units descending" in q.explanation and "ID ascending" in q.explanation
    assert "Palm" not in q.parameters and "Rose" in q.parameters


def test_rank_group_totals_by_count_then_earliest_day():
    rows = [
        event(1, "2026-03-01", 200, 9, code="R"),
        event(2, "2026-03-03", 5, 0, code="R"),
        event(3, "2026-03-02", 2, 1, code="R"),
        event(4, "2026-03-02", 70, 2),
        event(5, "2026-03-03", 30, 3, area="Ivy"),
        event(6, "2026-03-03", 12, 4, area="Palm", code="R"),
    ]
    steps = [
        [
            "group",
            ["day"],
            {"v0": ["count"], "v1": ["sum", ["if", ["eq", "status", ["state", "R"]], "units", 0]]},
        ],
        ["window", [], {"v2": ["row_by", ["v0", "desc"], ["day", "asc"]]}],
        ["filter", ["eq", "v2", 1]],
    ]
    assert measured(rows, steps, ["sum", "v1"]) == 2
    assert measured(rows[::-1], steps, ["sum", "v1"]) == 2
    assert measured([], steps, ["sum", "v1"]) == 0


def test_partition_and_tie_breaker_together_cover_the_composite_key():
    rows = [
        event(1, "2026-03-01", 7, -13),
        event(2, "2026-03-02", 11, -8),
        event(3, "2026-03-02", 23, 4, entity=2),
        event(4, "2026-03-03", 36, -9, entity=2),
    ]
    group = ["group", ["entity", "day"], {"v0": ["sum", "cents"], "v1": ["sum", "units"]}]
    order = ["row_by", ["v0", "asc"], ["day", "desc"]]
    steps = [group, ["window", ["entity"], {"v2": order}], ["filter", ["eq", "v2", 1]]]
    assert measured(rows, steps, ["sum", "v1"]) == 43
    with pytest.raises(ValueError):
        measured(rows, [group, ["window", [], {"v2": order}]], ["sum", "v1"])


@pytest.mark.parametrize(
    "spec",
    [
        ["row_by"],
        ["row_by", ["units", "desc"]],
        ["row_by", ["note", "asc"], ["id", "asc"]],
        ["row_by", ["id", "asc"], ["id", "desc"]],
        ["row_by", ["units", "desc nulls first"], ["id", "asc"]],
        ["row_by", ["id", 1]],
        ["row_by", [["sum", "units"], "asc"], ["id", "asc"]],
        ["row_by", ["id;select 1", "asc"]],
        ["row_by", ["v0", "asc"], ["id", "asc"]],
        ["row_by", "id"],
        ["row_by", ["id"]],
        ["day_run", "day"],
    ],
)
def test_bad_ordering_and_streak_specs_fail_closed(spec):
    with pytest.raises(ValueError):
        compile_calculation({"steps": [["window", [], {"v0": spec}]], "result": ["count"]}, release(29))


def test_calendar_run_key_is_only_a_group_identifier():
    window = ["window", ["entity"], {"v0": ["day_run"]}]
    q = compile_calculation(
        {"steps": [window, ["group", ["entity", "v0"], {"v1": ["distinct", "day"]}]], "result": ["count"]},
        release(29),
    )
    assert "DENSE_RANK()" in q.sql and "PARTITION BY _entity" in q.sql
    assert "consecutive" in q.explanation
    with pytest.raises(ValueError):
        compile_calculation({"steps": [window], "result": ["sum", "v0"]}, release(29))
    for op in (["day_run"], ["row_by", ["units", "desc"], ["id", "asc"]]):
        with pytest.raises(ValueError):
            compile_calculation(
                {
                    "steps": [["group", ["entity"], {"v0": ["count"]}], ["window", [], {"v1": op}]],
                    "result": ["count"],
                },
                release(29),
            )


def test_new_prompt_stays_opt_in_and_does_not_send_the_invalid_plan_back():
    from ontaix_engine.analytics import guided_events, ordered_events

    history = []
    invalid = {"steps": [["window", [], {"v0": ["row_by", ["unused_name", "desc"]]}]], "result": ["count"]}
    corrected = {
        "steps": [["window", [], {"v0": ["row_by", ["units", "desc"], ["id", "asc"]]}]],
        "result": ["sum", "v0"],
    }

    def complete(body):
        history.append(body)
        return json.dumps(invalid if len(history) == 1 else corrected)

    r = release(29)
    question = "Sum the positions when sorted by quantity, then ID."
    answer = ordered_events.propose(question, r, complete)
    assert answer.route == "compiled" and answer.calls == 2
    assert history == [ordered_events.request(question, r), ordered_events.request(question, r, "window")]
    assert "unused_name" not in json.dumps(history)
    for body in history:
        system = body["messages"][0]["content"]
        assert all(op in system for op in ("row_by", "day_run"))
        assert "Keep date and id available for ordered functions." not in system
        assert "after grouping" in system
    assert "row_by" not in json.dumps(guided_events.request(question, r))


@pytest.mark.parametrize(
    "plan",
    [
        {"steps": [["group", ["v0"], {"v1": ["distinct", "day"]}]], "result": ["count"]},
        {"steps": [["window", ["v0"], {"v1": ["count"]}]], "result": ["count"]},
        {"steps": [], "result": ["distinct", "v0"]},
        {"steps": [["derive", {"v1": "v0"}]], "result": ["distinct", "v1"]},
        {
            "steps": [["group", ["entity", "v0"], {"v1": ["count"]}], ["group", ["v0"], {"v2": ["count"]}]],
            "result": ["count"],
        },
    ],
)
def test_local_run_keys_never_collapse_across_partitions(plan):
    steps = [["window", ["entity"], {"v0": ["day_run"]}], *plan["steps"]]
    with pytest.raises(ValueError):
        compile_calculation(dict(plan, steps=steps), release(29))


def test_null_sort_keys_are_last_even_when_their_id_is_first():
    rows = [event(1, "2027-01-01", 22, -5), event(2, "2027-01-01", 0, 6)]
    for direction in ("asc", "desc"):
        steps = [
            ["derive", {"v0": ["if", ["ge", "cents", 0], "units"]}],
            ["window", [], {"v1": ["row_by", ["v0", direction], ["id", "asc"]]}],
            ["filter", ["eq", "v1", 1]],
        ]
        assert measured(rows, steps, ["sum", "cents"]) == 6


def test_all_eight_authored_regressions_match_trino_and_both_references():
    from trial.order_replay import observations, replay

    report = replay(observations())
    assert report["correct"] == report["read_ms"]["count"] == 96
    assert report["events"] == 505
    assert report["visible"] == 4201 and report["new_rows"] == 1218
    for series in report["answers"].values():
        assert len(series) == 12 and len(set(series)) > 1
        assert series[5] == 0


def test_observation_replay_detects_wrong_values_and_rejects_repeated_audit_ids():
    from trial.order_replay import observations, replay

    rows = list(observations())
    rows[2]["rows"][0][0] += 1
    assert replay(iter(rows))["correct"] == 95
    rows[2]["audit"][-1]["id"] = rows[0]["audit"][0]["id"]
    with pytest.raises(ValueError):
        replay(iter(rows))


def test_calendar_stretch_grouping_keeps_every_partition_field():
    steps = [
        ["window", ["entity", "area"], {"v0": ["day_run"]}],
        ["group", ["area", "entity", "v0"], {"v1": ["distinct", "day"]}],
        ["group", ["entity"], {"v2": ["max", "v1"]}],
    ]
    assert "DENSE_RANK" in compile_calculation({"steps": steps, "result": ["sum", "v2"]}, release(29)).sql
    steps[1][1] = ["entity", "v0"]
    with pytest.raises(ValueError):
        compile_calculation({"steps": steps, "result": ["sum", "v2"]}, release(29))


def test_orders_match_the_reference_for_large_and_irregular_populations():
    from trial.order_replay import large

    regular = large()
    assert regular["events"] == 55
    assert [v["visible"] for v in regular["populations"].values()] == [858, 8572, 85715]
    extra = large(irregular=True)
    assert extra["events"] == 127
    assert len(extra["populations"]) == 7
    for report in (regular, extra):
        for result in report["populations"].values():
            assert len(result["answers"]) == 3
            assert all(item["correct"] for item in result["answers"].values())


def test_each_timeline_uses_its_own_run_even_with_duplicates_and_gaps():
    from trial.order_scale import reference

    rows = [
        event(1, "2027-01-01", 4, -11),
        event(2, "2027-01-01", 5, -9),
        event(3, "2027-01-02", 1, 14),
        event(4, "2027-01-03", 1, 10, area="Ivy"),
        event(5, "2027-01-04", 1, -6),
        event(6, "2027-01-05", 2, 3, area="Elm", entity=2),
        event(7, "2027-01-06", 3, 6, area="Elm", entity=2),
        event(8, "2027-01-07", 4, 6, area="Elm", entity=2),
    ]
    assert reference(rows) == {"signed": 9, "stretches": 6, "grouped": -17}
