"""Compile typed event programs under both release types without executing SQL."""

import pytest

from ontaix_engine.analytics.event_program import (
    MAX_GROUP,
    MAX_PAIRS,
    MAX_ROWS,
    compile_program,
    pair_value,
)
from trial.shape_policy import screen
from trial.shape_requests import linked, release
from trial.typed_literal import materialize


def program(d, k=2):
    return dict(result=["shared_days", k], **({"grain": "detail"} if d == 31 else {}))


@pytest.mark.parametrize("d", [30, 31])
def test_pair_scan_is_bounded_parameterized_and_does_not_add_a_join(d):
    r = release(d) if d == 30 else linked()
    q = compile_program(program(d), r)
    assert q.parameters[0] == 2 and q.sql.count("?") == len(q.parameters)
    assert set(release(d).permitted_areas) <= set(q.parameters)
    assert q.sql.count(" JOIN ") == int(d == 31)
    assert q.sql.count(release(d).table) == 1
    assert "UNNEST" not in q.sql and "CROSS JOIN" not in q.sql
    assert "LIMIT " + str(MAX_ROWS + 1) in q.sql
    assert str(MAX_GROUP) in q.sql and str(MAX_PAIRS) in q.sql
    assert screen(materialize(q), d) is None
    assert q == compile_program(program(d), r)
    assert q.fingerprint != compile_program(program(d, 3), r).fingerprint


@pytest.mark.parametrize("k", [True, False, 0, -1, "1", 2.0, None, 10001, [], ["count"]])
def test_invalid_day_thresholds_are_never_planned(k):
    with pytest.raises(ValueError):
        compile_program(program(30, k), release(30))


@pytest.mark.parametrize(
    "extra",
    [
        dict(grain="parent"),
        dict(rollup={"v0": ["count"]}),
        dict(steps=[["window", ["entity"], {"v0": ["row", "asc"]}]]),
        dict(steps=[["group", ["area"], {"v1": ["count"]}]]),
        dict(steps=[["filter", ["eq", "area", ["place", "Tin"]]]]),
        dict(steps=[["filter", ["eq", "region", ["zone", "Coast"]]]]),
        dict(limit=500000),
        dict(before=[]),
    ],
)
def test_only_caller_authorized_detail_filters_can_precede_shared_days(extra):
    with pytest.raises(ValueError):
        compile_program(dict(program(31), **extra), linked())


def test_overflow_is_never_zero_or_a_partial_answer():
    assert pair_value([[0]]) == 0 and pair_value([[MAX_PAIRS]]) == MAX_PAIRS
    for invalid in ([[None]], [], [[False]], [[-1]], [[1, 2]], [[1.0]], [[1], [2]], [[MAX_PAIRS + 1]]):
        with pytest.raises(ValueError):
            pair_value(invalid)


def test_parameter_order_follows_sql_even_for_derived_predicates():
    p = dict(
        program(31, 3),
        steps=[
            [
                "filter",
                [
                    "and",
                    ["eq", "region", ["zone", "Central"]],
                    ["eq", "status", ["state", "T"]],
                    ["gt", "units", 12],
                ],
            ]
        ],
    )
    q = compile_program(p, linked())
    assert q.parameters == (3, *linked().permitted_zones, *release(31).permitted_areas, "Central", "T", 12)
    assert screen(materialize(q), 31) is None


def test_first_matching_event_keeps_all_detail_rows_and_id_order():
    p = dict(
        steps=[
            ["window", ["entity"], {"v0": ["at_event", "first", ["eq", "status", ["state", "K"]], "area"]}]
        ],
        result=["count_if", ["eq", "area", "v0"]],
    )
    q = compile_program(p, release(30))
    assert "MIN_BY(" in q.sql and "ROW(_day, _id)" in q.sql and " OVER " in q.sql
    assert screen(materialize(q), 30) is None
    for bad in (
        ["at_event", "last", "units", "area"],
        ["at_event", "middle", True, "id"],
        ["at_event", "first", True, "private"],
    ):
        with pytest.raises(ValueError):
            compile_program(dict(steps=[["window", [], {"v0": bad}]], result=["count"]), release(30))


def test_grouped_predecessor_requires_one_row_per_partition_and_day():
    def previous(keys):
        return dict(
            steps=[["group", keys, {"v0": ["sum", "units"]}], ["window", ["area"], {"v1": ["lag", "v0", 1]}]],
            result=["count_if", ["gt", "v0", "v1"]],
        )

    q = compile_program(previous(["area", "day"]), release(30))
    assert "ORDER BY _day ASC)" in q.sql and screen(materialize(q), 30) is None
    for keys in (["area", "entity", "day"], ["area"]):
        with pytest.raises(ValueError):
            compile_program(previous(keys), release(30))


def test_lexical_ties_require_all_group_keys_and_no_raw_note_sort():
    def ranked(last):
        return dict(
            steps=[
                ["group", ["area", "day"], {"v0": ["count"]}],
                ["window", ["day"], {"v1": ["row_by", ["v0", "desc"], [last, "asc"]]}],
            ],
            result=["count_if", ["eq", "v1", 1]],
        )

    assert screen(materialize(compile_program(ranked("area"), release(30))), 30) is None
    for key in ("note", "day", "v0", "private"):
        with pytest.raises(ValueError):
            compile_program(ranked(key), release(30))


def test_rank_parents_after_scope_before_detail_join():
    plan = dict(
        grain="detail",
        parent_top=["region", "asc", "asc", 3],
        result=["sum", ["if", ["gt", "day", "opened"], "units", 0]],
    )
    q = compile_program(plan, linked())
    assert q.sql.count("JOIN") == 1 and "ROW_NUMBER()" in q.sql
    assert "PARTITION BY _region ORDER BY _opened ASC, _entity ASC" in q.sql
    assert q.sql.index("ROW_NUMBER") < q.sql.index("INNER JOIN")
    assert q.parameters == (0, *linked().permitted_zones, 3, *linked().detail.permitted_areas)
    assert screen(materialize(q), 31) is None
    for p in (
        dict(plan, grain="parent"),
        dict(plan, parent_top=["zone", "asc", "asc", 1]),
        dict(plan, parent_top=["region", "asc", "asc", 0]),
        dict(plan, parent_top=["region", "asc", "asc", True]),
        dict(plan, parent_top=["region", "drop", "asc", 1]),
        dict(plan, parent_top=None),
    ):
        with pytest.raises(ValueError):
            compile_program(p, linked())


def test_only_correctable_blocks_get_a_single_fixed_hint():
    import json

    from ontaix_engine.analytics import program_planner

    calls = []

    def chat(body):
        calls.append(body)
        return json.dumps(
            dict(result=["count_if", ["exact", "note", "UNTRUSTED"]]) if len(calls) == 1 else program(30)
        )

    reply = program_planner.propose(
        "How many pairs shared the same room on two or more dates?", release(30), chat
    )
    assert reply.calls == len(calls) == 2 and reply.route == "compiled" and reply.query
    assert "UNTRUSTED" not in json.dumps(calls[-1])
    for body in calls:
        assert all(term in body["messages"][0]["content"] for term in ("shared_days", "at_event", "lag"))
    for data, route in [
        ({"sql": "SELECT 0"}, "invalid"),
        (dict(program(31), steps=[["filter", ["eq", "area", ["place", "Tin"]]]]), "invalid"),
        ({"missing": "driver"}, "missing"),
        ({"unsupported": "median"}, "unsupported"),
    ]:
        result = program_planner.propose("How many?", linked(), lambda _, data=data: json.dumps(data))
        assert result.route == route and result.calls == 1 and not result.query


def test_repeated_omission_cannot_open_an_extra_attempt():
    from ontaix_engine.analytics.program_planner import propose

    result = propose("How many scans in Juniper?", release(30), lambda _: '{"result":["count"]}')
    assert result.route == "invalid" and result.calls == 2 and not result.query


def test_parent_top_and_anchors_are_active_dependencies():
    from ontaix_engine.analytics.coverage import missing_dependency

    p = dict(program(31), steps=[])
    assert missing_dependency("Repairs in the same bay on two different days", p, linked()) is None
    p = dict(grain="detail", parent_top=["region", "asc", "asc", 3], result=["sum", "units"])
    assert (
        missing_dependency("Total pieces for the three earliest repairs per district?", p, linked()) is None
    )
    p = dict(
        steps=[["window", ["entity"], {"v0": ["at_event", "first", True, "units"]}]], result=["sum", "v0"]
    )
    assert missing_dependency("First by day then scan ID, total pages?", p, release(30)) is None


def test_grouped_date_navigation_never_substitutes_for_an_explicit_event_id():
    from ontaix_engine.analytics.coverage import missing_dependency

    plan = dict(
        steps=[
            ["group", ["area", "day"], {"v0": ["sum", "units"]}],
            ["window", ["area"], {"v1": ["lag", "v0", 1]}],
        ],
        result=["count_if", ["gt", "v0", "v1"]],
    )
    assert (
        missing_dependency("Count increases vs previous scan by day then scan ID.", plan, release(30))
        == "order"
    )


def test_anchor_tie_direction_cannot_be_reversed_in_coverage():
    from ontaix_engine.analytics.coverage import missing_dependency

    plan = dict(
        steps=[["window", ["entity"], {"v0": ["at_event", "last", True, "units"]}]], result=["sum", "v0"]
    )
    for adjective in ("smallest", "lowest", "smaller"):
        assert (
            missing_dependency(f"Last scan by day, ties by {adjective} scan ID.", plan, release(30))
            == "order"
        )
    assert missing_dependency("Last scan by day, ties by largest scan ID.", plan, release(30)) is None


def test_all_pair_caps_held_and_authored_controls_match_both_references():
    import json

    from trial.program_replay import ROOT, report

    measured = report()
    assert measured["events"] == 2204
    assert measured["controls"]["exact"] == {"authored": 308, "carried": 108}
    assert not measured["controls"]["misses"]
    values = measured["pairs"]["values"]
    assert values["9"] == values["11"] == values["13"] == [None]
    assert values["8"] == [19900] and values["10"] == [50000] and values["12"] == [1]
    assert json.loads((ROOT / "results.json").read_text(encoding="utf-8")) == measured


def test_repeated_pair_count_obeys_date_deduplication_across_locations():
    from trial.pair_events import CASES, brute, oracle

    for events, k, expected in CASES:
        assert brute(events, k) == oracle(list(reversed(events)), k) == expected
        assert brute(events * 2, k) == oracle(events * 2, k) == expected
