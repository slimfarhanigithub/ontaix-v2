"""Scoped parent amounts and repeated detail rows. These are development controls."""

import json
import sqlite3
from contextlib import closing

import pytest


def company():
    from trial.related_data import example

    return example()


def compiled(plan, r=None):
    from ontaix_engine.analytics.related import compile_related

    return compile_related(plan, company() if r is None else r)


def amounts(plan, *, extra=()):
    r = company()
    q = compiled(plan, r)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("ATTACH DATABASE ':memory:' AS ops")
        db.execute("CREATE TABLE ops.lots (lot_id,opened_day,grant_cents,zone)")
        db.execute("CREATE TABLE ops.nursery_movements (" + ",".join(r.detail.fields) + ")")
        db.executemany(
            "INSERT INTO ops.lots VALUES (?,?,?,?)",
            [
                (1, "2024-01-03", 800, "East"),
                (2, "2024-01-04", 800, "East"),
                (3, "2024-01-05", -50, "North"),
                (4, "2024-01-05", 888888, "Secret"),
                (5, "2024-01-06", 23, "East"),
            ],
        )
        rows = [
            (1, 1, "2024-01-04", "T", 2, 3, None, "Rose", True),
            (2, 1, "2024-01-06", "T", 2, -3, "ok", "Rose", False),
            (3, 1, "2024-01-05", "T", 42, 800000, "ok", "Palm", False),
            (4, 3, "2024-01-05", "R", 7, 0, "", "Ivy", True),
            (5, 4, "2024-01-06", "R", 1, 100000, "", "Ivy", True),
            (6, 99, "2024-01-06", "R", 1, 900000, "", "Ivy", True),
            (7, 2, "2024-01-05", "T", 42, 800000, "ok", "Palm", False),
            (8, None, "2024-01-06", "R", 1, 900000, "", "Ivy", True),
        ]
        db.executemany("INSERT INTO ops.nursery_movements VALUES (?,?,?,?,?,?,?,?,?)", [*rows, *extra])
        db.execute("PRAGMA query_only=ON")
        sql = q.sql.replace("memory.ops.", "ops.")
        db.execute("EXPLAIN QUERY PLAN " + sql, q.parameters).fetchall()
        return db.execute(sql, q.parameters).fetchone()[0]


def parent(result, **parts):
    return dict(grain="parent", result=result, **parts)


def test_parent_amounts_include_missing_details_once_and_keep_equal_values():
    plan = parent(["sum", "budget"], rollup={"v0": ["count"]})
    assert amounts(plan) == 1573
    assert amounts(plan, extra=[(9, 1, "2024-02-01", "D", 3, 7, None, "Rose", True)]) == 1573
    assert amounts(parent(["sum", "budget"])) == 1573
    assert "nursery_movements" not in compiled(parent(["count"])).sql
    assert "LEFT JOIN" in compiled(plan).sql


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        (["sum", "v0"], 3),
        (["count_if", ["eq", "v0", 0]], 2),
        (["count_if", ["eq", "v1", 0]], 4),
        (["count_if", ["null", "v2"]], 2),
        (["sum", "v3"], 1),
        (["sum", "v4"], 2),
        (["sum", "v5"], 2),
        (["count_if", ["and", ["eq", "v0", 0], ["eq", "region", ["zone", "East"]]]], 2),
    ],
)
def test_no_detail_zero_and_cancellation_differ(spec, expected):
    plan = parent(
        spec,
        rollup={
            "v0": ["count"],
            "v1": ["sum", "cents"],
            "v2": ["min", "day"],
            "v3": ["count_if", ["null", "note"]],
            "v4": ["distinct", "area"],
            "v5": ["count_if", "flag"],
        },
    )
    assert amounts(plan) == expected


def test_before_filters_change_only_the_summary_after_filters_change_the_parent_set():
    plan = parent(
        ["sum", "budget"],
        before=[["filter", ["eq", "status", ["state", "T"]]]],
        rollup={"v0": ["count"]},
        steps=[["filter", ["eq", "v0", 0]]],
    )
    assert amounts(plan) == 773
    assert amounts(parent(["sum", "budget"], before=plan["before"], rollup=plan["rollup"])) == 1573
    assert (
        amounts(
            parent(
                ["sum", "v2"],
                before=[["window", ["entity"], {"v0": ["row", "desc"]}], ["filter", ["eq", "v0", 1]]],
                rollup={"v2": ["sum", "cents"]},
            )
        )
        == -3
    )


def test_only_scoped_details_with_visible_parents_can_contribute():
    assert amounts(dict(grain="detail", result=["count"])) == 3
    assert amounts(dict(grain="detail", result=["count_if", ["gt", "day", "opened"]])) == 2
    assert amounts(dict(grain="detail", result=["count_if", ["eq", "region", ["zone", "North"]]])) == 1
    assert amounts(dict(grain="detail", result=["sum", "units"])) == 11


@pytest.mark.parametrize(
    "plan",
    [
        dict(result=["count"]),
        dict(grain="guess", result=["count"]),
        dict(grain="detail", result=["sum", "budget"]),
        dict(grain="detail", rollup={"v0": ["count"]}, result=["count"]),
        parent(["sum", "units"]),
        parent(["count"], rollup={}),
        parent(["count"], before=[["filter", True]]),
        parent(["count"], rollup={"v0": ["sum", "budget"]}),
        parent(["count"], rollup={"v0": ["count"]}, before=[["group", ["area"], {"v1": ["sum", "units"]}]]),
        parent(["count_if", ["eq", "region", ["zone", "Secret"]]]),
        parent(["count_if", ["eq", "region", ["place", "Rose"]]]),
        parent(["count"], rollup={"v0": ["count"]}, steps=[["derive", {"v0": 1}]]),
        parent(["count"], rollup={"v0": ["count"]}, steps=[["filter", True]] * 6, before=[["filter", True]]),
        parent(["count"], table="memory.ops.other"),
        parent(["count"], sql="SELECT 0"),
    ],
)
def test_mixed_grains_ambiguous_names_and_hidden_locations_are_invalid(plan):
    with pytest.raises(ValueError):
        compiled(plan)


def test_revalidate_both_sides_and_exact_relationship_even_on_internal_copies():
    r = company()
    plan = parent(["sum", "budget"], rollup={"v0": ["count"]})
    cat = r.catalog
    relation = cat.relationships[0]

    def modified(**fields):
        return r.model_copy(update={"catalog": cat.model_copy(update=fields)})

    source = next(t for t in cat.tables if t.ref == relation.from_table)
    wrong = source.model_copy(
        update={
            "columns": tuple(
                c.model_copy(update={"type": "varchar"}) if c.name == relation.from_column else c
                for c in source.columns
            )
        }
    )
    for unsafe in (
        r.model_copy(update={"permitted_zones": ()}),
        r.model_copy(update={"parent_table": "memory.ops.fake"}),
        r.model_copy(update={"scope": ""}),
        r.model_copy(update={"parent_fields": ("x", "y", "z", "a;drop")}),
        r.model_copy(update={"detail": r.detail.model_copy(update={"permitted_areas": ()})}),
        modified(relationships=()),
        modified(properties=cat.properties[:-1]),
        modified(relationships=(relation.model_copy(update={"from_column": "movement_id"}),)),
        modified(tables=tuple(wrong if t == source else t for t in cat.tables)),
    ):
        with pytest.raises(ValueError):
            compiled(plan, unsafe)
    initial = compiled(plan, r)
    for changed in (
        r.model_copy(update={"scope": "other"}),
        r.model_copy(update={"permitted_zones": ("East",)}),
        r.model_copy(update={"detail": r.detail.model_copy(update={"scope": "narrow"})}),
    ):
        assert compiled(plan, changed).fingerprint != initial.fingerprint
    assert "Secret" not in json.dumps(initial.parameters)


@pytest.mark.parametrize(
    "operation",
    [
        ["window", [], {"v0": ["row", "asc"]}],
        ["window", ["area"], {"v0": ["row_by", ["id", "desc"]]}],
        ["group", ["area"], {"v0": ["count"]}],
    ],
)
def test_preaggregation_must_keep_hidden_and_visible_parents_separate(operation):
    with pytest.raises(ValueError):
        compiled(parent(["sum", "budget"], before=[operation], rollup={"v1": ["count"]}))


def test_planner_sends_only_authorized_facts_and_one_structural_hint():
    from ontaix_engine.analytics.related_planner import propose, request

    r = company()
    calls = []

    def complete(body):
        calls.append(body)
        if len(calls) == 1:
            return json.dumps(parent(["sum", "unknown_value"]))
        return json.dumps(parent(["sum", "budget"]))

    question = "Total parent amounts"
    answer = propose(question, r, complete)
    assert answer.route == "compiled" and answer.calls == 2
    assert calls == [request(question, r), request(question, r, "structure")]
    assert "unknown_value" not in json.dumps(calls)
    for body in calls:
        text = body["messages"][1]["content"]
        for fact in ("East", "Rose", "opened_day", "movement_id", "grant_cents", question):
            assert fact in text
        assert "Palm" not in text and "Secret" not in text and r.scope not in text
    with pytest.raises(ValueError):
        request(question, r, "structure\nmore")


@pytest.mark.parametrize(
    "reply",
    [
        {"missing": "tax"},
        {"unsupported": "median"},
        {"sql": "SELECT 0"},
        parent(["count_if", ["eq", "region", ["zone", "Secret"]]]),
        parent(["count"], steps=[["custom", 1]]),
        parent(["count"], rollup={"v0": ["count_if", ["eq", "area", ["place", "Palm"]]]}),
        parent(["count"], before=[["filter", ["eq", "status", ["state", "Z"]]]], rollup={"v0": ["count"]}),
    ],
)
def test_no_retry_for_scope_malformed_contract_or_refusal(reply):
    from ontaix_engine.analytics.related_planner import propose

    calls = []
    answer = propose("Count lots", company(), lambda b: calls.append(b) or json.dumps(reply))
    assert answer.calls == len(calls) == 1 and answer.query is None


def test_duplicate_keys_or_incomplete_scoped_views_are_never_accepted():
    from trial.related_data import validate_rows

    parents = [(1, "2027-01-04", 10, "East")]
    details = [(4, 1, "2027-01-04", "T", 2, 3, "", "Rose", True)]
    validate_rows(company(), parents, details)
    for lhs, rhs in [
        (parents * 2, details),
        (parents, details * 2),
        ([], details),
        ([(None, *parents[0][1:])], []),
        ([(1, "2027-01-04", 11, "Secret")], []),
        (parents, [(4, None, *details[0][2:])]),
        (parents, [(4, 1, *details[0][2:7], "Palm", True)]),
        (parents, [(4, 1, *details[0][2:8], False)]),
    ]:
        with pytest.raises(ValueError):
            validate_rows(company(), lhs, rhs)


@pytest.mark.parametrize("column", ["zone", "nursery"])
def test_unapproved_values_in_metadata_cannot_reach_a_completion(column):
    from ontaix_engine.analytics.related_planner import propose, request

    r = company()
    props = tuple(
        p.model_copy(update={"states": (("hidden", "Secret"),)}) if p.column == column else p
        for p in r.catalog.properties
    )
    corrupt = r.model_copy(update={"catalog": r.catalog.model_copy(update={"properties": props})})
    with pytest.raises(ValueError):
        request("Count", corrupt)
    assert propose("Count", corrupt, lambda _: pytest.fail("Unexpected call")).calls == 0


def test_catalog_field_order_is_always_explicit():
    from ontaix_engine.analytics.related_planner import request

    r = company()
    reversed_fields = r.model_copy(
        update={"catalog": r.catalog.model_copy(update={"properties": r.catalog.properties[::-1]})}
    )
    assert request("Count", r) == request("Count", reversed_fields)
    instruction = request("Count", r)["messages"][0]["content"]
    assert "entity at parent grain" in instruction


@pytest.mark.parametrize(
    "plan",
    [
        parent(["count"], rollup=[]),
        parent(["count"], rollup={}),
        parent(["count"], rollup="not a map"),
        parent(
            ["count"], rollup={"v0": ["count"]}, before=[["filter", True]] * 3, steps=[["filter", True]] * 4
        ),
        parent(["count"], before=[["filter", True]]),
        parent(["count"], rollup={"v0": ["count"]}, before=[["window", [], {"v2": ["row", "asc"]}]]),
        parent(["count"], rollup={"v0": ["count"]}, before=[["group", ["area"], {"v2": ["count"]}]]),
        dict(grain="detail", result=["count"], rollup={"v0": ["count"]}),
    ],
)
def test_bad_structure_or_partition_budget_does_not_get_a_retry(plan):
    from ontaix_engine.analytics.related_planner import parse

    assert parse(json.dumps(plan), company()) == ({"failed": "unusable"}, None)


def test_parent_subtractions_and_negative_extrema_keep_missing_facts_distinct():
    assert amounts(parent(["sum", ["sub", "budget", "v0"]], rollup={"v0": ["sum", "cents"]})) == 1573
    assert (
        amounts(
            parent(["sum", "v0"], before=[["filter", ["lt", "cents", 0]]], rollup={"v0": ["max", "cents"]})
        )
        == -3
    )
    assert (
        amounts(
            parent(
                ["count_if", ["null", "v0"]],
                before=[["filter", ["lt", "cents", 0]]],
                rollup={"v0": ["max", "cents"]},
            )
        )
        == 3
    )


def test_scoped_trino_observations_and_mutations():
    from trial.related_replay import observations, replay

    rows = list(observations())
    out = replay(iter(rows))
    assert out["correct"] == out["read_ms"]["count"] == 70 and out["events"] == 379
    assert all(len(set(values)) >= 2 and values[3] == 0 for values in out["outcomes"].values())
    rows[2]["rows"][0][0] += 1
    assert replay(iter(rows))["correct"] == 69
    rows[2]["audit"][-1]["id"] = rows[0]["audit"][0]["id"]
    with pytest.raises(ValueError):
        replay(iter(rows))


def test_untrusted_duplicate_source_ids_fail_before_projecting_hidden_rows():
    from trial.related_fixture import project

    parents = [(1, "2027-01-03", 10, "East"), (1, "2027-01-03", 10, "Secret")]
    with pytest.raises(ValueError):
        project(company(), parents, [])
