"""The plan algebra: its typing, the meaning of each operation on hand-built rows, the two
compilers against the row evaluator, and the refusal of a target that lacks an identifier.

Every figure is worked out by hand from the rows below and then required of all three targets:
Trino SQL (through the adaptation to SQLite every Trino statement of the trial goes through),
SQLite's own dialect, and the row evaluator. Nothing here calls a model.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES
from trial.span_algebra import CAPABILITIES, AlgebraError, check
from trial.span_algebra_backend import BACKENDS, Backend, figure, meanings, refusal
from trial.span_algebra_sql import SQLITE, TRINO, compile_sql
from trial.span_draft_admission import screen
from trial.span_draft_catalog import catalog
from trial.span_staged_eval import detail, parent

TEXTILE = RELEASES["textile"]
SERVICE = RELEASES["service"]
NOTE = "colour_note"


def _row(
    entity: int, day: str, status: str, area: str, units: int, cents: int, note: str | None = None
) -> dict:
    found = detail(entity, day, status, area, units, cents, entity == 3)
    found["note"] = note
    return found


# Days: 31 January 2024; 29 February 2024; 1 March 2024; 6 January 2025, a Monday; 29 December 2025, in
# ISO week 1 of 2026; 1 January 2026. The fifth row stands at a place the release does not permit.
ROWS = [
    _row(1, "2024-01-31", "B", "Amber", 10, 100, "red"),
    _row(1, "2024-02-29", "T", "Amber", -3, 250, " blue "),
    _row(2, "2024-03-01", "B", "Madder", 5, -40, ""),
    _row(2, "2025-01-06", "B", "Lichen", 7, 0),
    _row(3, "2025-12-29", "S", "Elsewhere", 4, 999, "x"),
    _row(3, "2026-01-01", "X", "Flax", 0, 10, "HOLD it"),
]
VISITS = [
    detail(1, "2024-01-10", "R", "Kestrel", 2, 500),
    detail(1, "2024-03-10", "U", "Osprey", 1, 300),
    detail(2, "2025-02-01", "R", "Heron", 4, 700),
    detail(3, "2025-02-01", "R", "Heron", 9, 900),
]
CONTRACTS = [
    parent(1, "2023-02-28", 1000, "Coast"),
    parent(2, "2024-02-29", 2000, "Islands"),
    parent(3, "2024-05-01", 3000, "Elsewhere"),
    parent(4, "2024-06-01", 4000, "Coast"),
]


# The one row left: an order that keeps one row makes a step of at most one row.
ONLY = {"order": [["treatment_id", "asc"]], "take": 1}


def counted(steps: list, column: str = "n", empty: int = 0) -> dict:
    return {"steps": steps, "answer": {"step": steps[-1]["name"], "column": column}, "empty": empty}


def total(source: object, do: list, agg: list) -> dict:
    return counted([{"name": "s", "from": source, "do": [*do, {"group": [], "agg": {"n": agg}}]}])


def three(plan: dict, release=TEXTILE, rows=ROWS, parents=None, texts: tuple[str, ...] = ()) -> int:
    """The figure every target that writes the plan gives; fails where they disagree. The Trino
    target leaves out only a plan its read policy admits in no form."""
    checked = check(plan, catalog(release), texts)
    found = meanings(checked, release, rows, parents)
    assert {"sqlite", "evaluator"} <= set(found) and len(set(found.values())) == 1, found
    return found["evaluator"]


def test_sources_take_only_what_the_release_permits() -> None:
    assert three(total("rows", [], ["count"])) == 5
    assert three(total({"list": "places"}, [], ["count"])) == 4
    assert three(total({"list": "states"}, [], ["count"])) == 5
    assert three(total("rows", [], ["count"]), SERVICE, VISITS, CONTRACTS) == 3
    assert three(total("parents", [], ["count"]), SERVICE, VISITS, CONTRACTS) == 3
    assert three(total("rows", [], ["sum", "annual_fee_cents"]), SERVICE, VISITS, CONTRACTS) == 4000


def test_periods_list_every_period_also_one_without_any_row() -> None:
    months = {"periods": "month", "from": "2024-01-15", "to": "2024-04-02"}
    per_month = {"group": ["year", "month"], "agg": {"k": ["count"]}}
    rows_by_month = {"derive": {"year": ["year", "treatment_day"], "month": ["month", "treatment_day"]}}
    plan = counted(
        [
            {"name": "m", "from": "rows", "do": [rows_by_month, per_month]},
            {
                "name": "s",
                "from": months,
                "do": [
                    {"join": {"step": "m", "kind": "left", "on": [["year", "year"], ["month", "month"]]}},
                    {"group": [], "agg": {"n": ["count", ["is_undefined", "k"]]}},
                ],
            },
        ]
    )
    assert three(plan) == 1  # April 2024
    for unit, expected in (("day", 10), ("week", 2), ("quarter", 1), ("year", 1)):
        span = {"periods": unit, "from": "2024-01-31", "to": "2024-02-09"}
        assert three(total(span, [], ["count"])) == expected, unit


def test_periods_between_two_days_of_a_step() -> None:
    bounds = {
        "name": "b",
        "from": "rows",
        "do": [{"group": [], "agg": {"lo": ["min", "treatment_day"], "hi": ["max", "treatment_day"]}}],
    }
    for unit, expected in (("month", 25), ("year", 3), ("quarter", 9), ("week", 101), ("day", 702)):
        span = {"periods": unit, "from": {"step": "b", "column": "lo"}, "to": {"step": "b", "column": "hi"}}
        plan = counted([bounds, {"name": "s", "from": span, "do": [{"group": [], "agg": {"n": ["count"]}}]}])
        assert three(plan) == expected, unit
    empty = {"name": "b", "from": "rows", "do": [{"filter": False}, *bounds["do"]]}
    span = {"periods": "month", "from": {"step": "b", "column": "lo"}, "to": {"step": "b", "column": "hi"}}
    assert (
        three(counted([empty, {"name": "s", "from": span, "do": [{"group": [], "agg": {"n": ["count"]}}]}]))
        == 0
    )


def test_a_cross_pairs_every_row_of_one_member_with_every_row_of_the_other() -> None:
    cross = {"cross": [{"list": "places"}, {"list": "states"}]}
    assert three(total(cross, [], ["count"])) == 20
    pairs = {"cross": [{"source": "rows", "suffix": "_a"}, {"source": "rows", "suffix": "_b"}]}
    kept = {"filter": ["lt", "treatment_id_a", "treatment_id_b"]}
    assert three(total(pairs, [kept], ["count"])) == 10
    with pytest.raises(AlgebraError):
        check(total({"cross": ["rows", "rows"]}, [], ["count"]), catalog(TEXTILE))


def test_joins_inner_left_semi_anti_and_mark() -> None:
    bleached = {
        "name": "b",
        "from": "rows",
        "do": [
            {"filter": ["eq", "process_code", "Bleached"]},
            {"group": ["batch_id"], "agg": {"k": ["count"]}},
        ],
    }

    def joined(kind: str, extra: dict | None = None, agg: list | None = None) -> dict:
        join = {"step": "b", "kind": kind, "on": [["batch_id", "batch_id"]], **(extra or {})}
        do = [{"join": join}, {"group": [], "agg": {"n": agg or ["count"]}}]
        return counted([bleached, {"name": "s", "from": "rows", "do": do}])

    assert three(joined("inner")) == 4  # the rows of batches 1 and 2
    assert three(joined("left", agg=["count", ["is_undefined", "k"]])) == 1  # batch 3
    assert three(joined("semi")) == 4
    assert three(joined("anti")) == 1
    assert three(joined("mark", {"as": "hit"}, ["count", "hit"])) == 4
    # Only batch 2 has two Bleached rows.
    assert three(joined("semi", {"where": ["gt", ["their", "k"], 1]})) == 2
    # An inner or left join on a step that is not unique on its columns is refused.
    rows = {"name": "a", "from": "rows", "do": []}
    for kind in ("inner", "left"):
        twice = {
            "name": "s",
            "from": "rows",
            "do": [{"join": {"step": "a", "kind": kind, "on": [["batch_id", "batch_id"]]}}],
        }
        with pytest.raises(AlgebraError):
            check(counted([rows, twice]), catalog(TEXTILE))


def test_order_take_and_windows() -> None:
    top = {"order": [["fabric_metres", "desc"], ["treatment_id", "asc"]], "take": 2, "skip": 1}
    # In the order 10, 7, 5, 0, -3: the second and third.
    assert three(total("rows", [top], ["sum", "fabric_metres"])) == 12
    running = {
        "window": {
            "run": {
                "fn": "sum",
                "of": "fabric_metres",
                "order": [["treatment_day", "asc"], ["treatment_id", "asc"]],
            },
            "before": {
                "fn": "sum",
                "of": "fabric_metres",
                "order": [["treatment_day", "asc"], ["treatment_id", "asc"]],
                "frame": "before",
            },
            "pair": {
                "fn": "sum",
                "of": "fabric_metres",
                "order": [["treatment_day", "asc"], ["treatment_id", "asc"]],
                "frame": 2,
            },
            "prev": {
                "fn": "lag",
                "of": "fabric_metres",
                "per": ["batch_id"],
                "order": [["treatment_day", "asc"], ["treatment_id", "asc"]],
            },
            "place": {"fn": "dense_rank", "order": [["batch_id", "asc"]]},
            "last": {
                "fn": "last",
                "of": "fabric_metres",
                "per": ["batch_id"],
                "order": [["treatment_id", "asc"]],
            },
        }
    }
    # Runs 10, 7, 12, 19, 19; before -, 10, 7, 12, 19; pairs 10, 7, 2, 12, 7.
    assert three(total("rows", [running], ["sum", "run"])) == 67
    assert three(total("rows", [running], ["sum", "before"])) == 48
    assert three(total("rows", [running], ["count", ["is_undefined", "before"]])) == 1
    assert three(total("rows", [running], ["sum", "pair"])) == 38
    assert three(total("rows", [running], ["sum", "prev"])) == 15  # 10 and 5
    assert three(total("rows", [running], ["sum", "place"])) == 9  # 1, 1, 2, 2, 3
    assert three(total("rows", [running], ["sum", "last"])) == 8  # -3, -3, 7, 7, 0


def test_arithmetic_rounding_and_the_remainder() -> None:
    def value(expr: object, kind_of_answer: str = "n") -> int:
        plan = counted(
            [
                {"name": "u", "from": "rows", "do": [{"group": [], "agg": {"k": ["count"]}}]},
                {"name": "s", "from": "u", "do": [{"derive": {kind_of_answer: expr}}]},
            ],
            kind_of_answer,
        )
        return three(plan)

    assert value(["div", -5, 2, "nearest"]) == -3
    assert value(["div", 5, 2, "nearest"]) == 3
    assert value(["div", -5, 2, "floor"]) == -3
    assert value(["div", -5, 2, "trunc"]) == -2
    assert value(["div", -5, 2, "ceil"]) == -2
    assert value(["percent", 1, 3, "floor"]) == 33
    assert value(["coalesce", ["div", 1, 0, "floor"], 7]) == 7
    assert value(["mod", -7, 3]) == -1
    assert value(["mod", 7, -3]) == 1
    assert value(["coalesce", ["mod", 7, 0], 9]) == 9
    assert value(["abs", -4]) == 4
    assert value(["greatest", 2, ["least", 5, 3]]) == 3
    assert value(["round", ["div", 7, 2, "exact"], "nearest"]) == 4


def test_calendar_functions() -> None:
    def day_value(expr: object) -> int:
        plan = counted(
            [
                {
                    "name": "s",
                    "from": "rows",
                    "do": [{"filter": ["eq", "treatment_id", 1]}, ONLY, {"derive": {"n": expr}}],
                }
            ]
        )
        return three(plan)

    # Row 1: 31 January 2024.
    assert day_value(["day_of_month", ["add_months", "treatment_day", 1, "end"]]) == 29
    assert day_value(["month", ["add_months", "treatment_day", 1, "next"]]) == 3
    assert day_value(["day_of_month", ["add_months", "treatment_day", 1, "next"]]) == 1
    assert day_value(["year", ["add_months", "treatment_day", -13, "end"]]) == 2022
    assert day_value(["months_between", "treatment_day", "2024-02-29", "end"]) == 1
    assert day_value(["months_between", "treatment_day", "2024-02-29", "day"]) == 0
    assert day_value(["months_between", "treatment_day", "2024-02-29", "calendar"]) == 1
    assert day_value(["coalesce", ["months_between", "treatment_day", "2023-02-28", "end"], -1]) == -1
    assert day_value(["days_between", "treatment_day", "2024-03-01"]) == 30
    assert day_value(["count_days", "treatment_day", "2024-02-11", [6, 7]]) == 4  # 3, 4, 10, 11 February
    assert day_value(["count_days", "treatment_day", "2024-01-30"]) == 0
    assert day_value(["quarter", "2024-08-31"]) == 3
    assert day_value(["day_of_month", ["period_end", "treatment_day", "quarter"]]) == 31
    assert day_value(["month", ["period_start", "2024-08-31", "quarter"]]) == 7
    assert day_value(["day_of_month", ["period_start", "2025-01-04", "week"]]) == 30
    assert day_value(["iso_week", "2025-12-29"]) == 1
    assert day_value(["iso_year", "2025-12-29"]) == 2026
    assert day_value(["iso_week", "2021-01-03"]) == 53
    assert day_value(["iso_year", "2021-01-03"]) == 2020
    assert day_value(["weekday", "2025-01-06"]) == 1
    assert day_value(["day_number", "2000-01-02"]) == 1


def test_text_functions_read_only_permitted_fields() -> None:
    def count(cond: object) -> int:
        return three(total("rows", [{"filter": cond}], ["count"]), texts=(NOTE,))

    assert count(["le", ["length", NOTE], 3]) == 2  # "red", ""
    assert count(["eq", ["trim", NOTE], ["text", "blue"]]) == 1
    assert count(["contains", NOTE, ["text", "OL"]]) == 1
    assert count(["starts_with", NOTE, ["text", "HOLD"]]) == 1
    assert count(["ends_with", NOTE, ["text", "d"]]) == 1
    assert count(["is_undefined", NOTE]) == 1
    with pytest.raises(AlgebraError):
        check(total("rows", [{"filter": ["le", ["length", NOTE], 3]}], ["count"]), catalog(TEXTILE))


def test_aggregates_and_set_operations() -> None:
    first = [
        "first",
        "fabric_metres",
        [["treatment_day", "desc"], ["treatment_id", "asc"]],
        ["eq", "process_code", "Bleached"],
    ]
    assert three(total("rows", [], first)) == 7
    assert three(total("rows", [], ["count_distinct", "batch_id"])) == 3
    any_b = {
        "group": ["batch_id"],
        "agg": {"b": ["any", ["eq", "process_code", "Bleached"]], "all": ["all", ["gt", "fabric_metres", 0]]},
    }
    assert three(total("rows", [any_b], ["count", "b"])) == 2
    assert three(total("rows", [any_b], ["count", "all"])) == 1  # batch 2
    averaged = counted(
        [
            {"name": "a", "from": "rows", "do": [{"group": [], "agg": {"m": ["avg", "fabric_metres"]}}]},
            {"name": "s", "from": "a", "do": [{"derive": {"n": ["round", "m", "floor"]}}]},
        ]
    )
    assert three(averaged) == 3  # 19 over 5
    batches = {"name": "a", "from": "rows", "do": [{"distinct": ["batch_id"]}]}
    bleached = {
        "name": "b",
        "from": "rows",
        "do": [{"filter": ["eq", "process_code", "Bleached"]}, {"distinct": ["batch_id"]}],
    }
    for op, expected in (("except", 1), ("intersect", 2), ("union", 3)):
        plan = counted(
            [
                batches,
                bleached,
                {"name": "s", "from": "a", "do": [{op: "b"}, {"group": [], "agg": {"n": ["count"]}}]},
            ]
        )
        assert three(plan) == expected, op


def test_a_target_without_an_identifier_refuses_with_its_own_text() -> None:
    marked = counted(
        [
            {"name": "b", "from": "rows", "do": [{"group": [], "agg": {"k": ["count"]}}]},
            {
                "name": "s",
                "from": "rows",
                "do": [
                    {"join": {"step": "b", "kind": "mark", "on": [], "as": "x"}},
                    {"group": [], "agg": {"n": ["count", "x"]}},
                ],
            },
        ]
    )
    checked = check(marked, catalog(TEXTILE))
    assert "op:join.mark" in checked.uses and checked.uses <= CAPABILITIES
    narrow = Backend("narrow", CAPABILITIES - {"op:join.mark"}, BACKENDS[0].run)
    assert refusal(checked, narrow) == "the target narrow cannot evaluate op:join.mark"
    with pytest.raises(ValueError, match="cannot evaluate op:join.mark"):
        figure(checked, narrow, TEXTILE, ROWS, None)
    assert all(refusal(checked, b) == "" for b in BACKENDS)


def test_the_statements_name_no_other_dialect() -> None:
    checked = check(
        total("rows", [{"filter": ["gt", ["add", "treatment_day", 3], "2025-01-01"]}], ["count"]),
        catalog(TEXTILE),
    )
    trino, sqlite = (
        compile_sql(checked, catalog(TEXTILE), TRINO),
        compile_sql(checked, catalog(TEXTILE), SQLITE),
    )
    assert "DATE_ADD('day'" in trino and "memory.ops." in trino and "JULIANDAY" not in trino
    assert "DATE_ADD" not in sqlite and "days')" in sqlite and "memory.ops." not in sqlite


@pytest.mark.parametrize(
    "plan",
    [
        {"steps": [], "answer": {"step": "s", "column": "n"}},
        total("rows", [{"filter": ["eq", "process_code", "Nowhere"]}], ["count"]),
        total("rows", [{"order": [["fabric_metres", "desc"]], "take": 1}], ["count"]),
        total("rows", [{"derive": {"x": ["add", "treatment_day", "treatment_day"]}}], ["count"]),
        total("rows", [{"group": ["fabric_metres"], "agg": {"k": ["avg", "process_code"]}}], ["count"]),
        counted([{"name": "s", "from": "rows", "do": []}], "fabric_metres"),
        total({"periods": "month", "from": "2024-01-01", "to": "3024-01-01"}, [], ["count"]),
        total("rows", [{"derive": {"x": ["mod", "fabric_metres", ["div", 1, 2, "exact"]]}}], ["count"]),
    ],
)
def test_a_plan_that_does_not_type_is_refused(plan: dict) -> None:
    with pytest.raises(AlgebraError):
        check(plan, catalog(TEXTILE))


def test_every_identifier_a_plan_uses_is_one_the_algebra_lists() -> None:
    assert len(CAPABILITIES) > 100
    assert all(b.capabilities == CAPABILITIES for b in BACKENDS)
    plan = check(
        total("rows", [{"filter": ["between", "fabric_metres", 1, 9]}], ["sum", "fabric_metres"]),
        catalog(TEXTILE),
    )
    assert plan.uses == {"src:table", "op:filter", "fn:between", "op:group", "agg:sum"}


def test_keeping_the_first_position_per_group_leaves_one_row_per_group() -> None:
    # A home place per batch: the place with the most rows, ties to the smallest place. After the
    # first position per batch one row per batch remains, so a pick per batch needs no other
    # column in its order.
    counts = {"group": ["batch_id", "dye_house"], "agg": {"k": ["count"]}}
    order = [["k", "desc"], ["dye_house", "asc"], ["batch_id", "asc"]]
    ranked = {"window": {"p": {"fn": "row_number", "per": ["batch_id"], "order": order}}}
    pick = {"group": ["batch_id"], "agg": {"home": ["first", "dye_house", [["batch_id", "asc"]]]}}
    away = [
        {"join": {"step": "homes", "kind": "inner", "on": [["batch_id", "batch_id"]]}},
        {"filter": ["ne", "dye_house", "home"]},
        {"group": [], "agg": {"n": ["count"]}},
    ]

    def plan(kept: list) -> dict:
        return counted(
            [
                {"name": "h", "from": "rows", "do": [counts, ranked, *kept]},
                {"name": "homes", "from": "h", "do": [pick]},
                {"name": "s", "from": "rows", "do": away},
            ]
        )

    # Batch 1: Amber twice; batch 2: Madder and Lichen once each, home Lichen; batch 3: Flax.
    assert three(plan([{"filter": ["eq", "p", 1]}])) == 1
    assert three(plan([{"filter": ["le", "p", 1]}])) == 1
    with pytest.raises(AlgebraError):
        check(plan([]), catalog(TEXTILE))
    # The positions of one step are kept at 1 in the step that reads it, as a route plan of set G4
    # does.
    split = counted(
        [
            {"name": "h", "from": "rows", "do": [counts, ranked]},
            {"name": "homes", "from": "h", "do": [{"filter": ["eq", "p", 1]}, pick]},
            {"name": "s", "from": "rows", "do": away},
        ]
    )
    assert three(split) == 1


def test_listed_values_order_by_code_point() -> None:
    pairs = {
        "cross": [
            {"source": {"list": "places"}, "suffix": "_a"},
            {"source": {"list": "places"}, "suffix": "_b"},
        ]
    }
    assert three(total(pairs, [{"filter": ["lt", "dye_house_a", "dye_house_b"]}], ["count"])) == 6
    with pytest.raises(AlgebraError):
        check(total("rows", [{"filter": ["lt", "hold_instruction", True]}], ["count"]), catalog(TEXTILE))


BOUNDS = {
    "name": "b",
    "from": "rows",
    "do": [{"group": [], "agg": {"lo": ["min", "treatment_day"], "hi": ["max", "treatment_day"]}}],
}


def test_the_trino_target_writes_periods_between_two_days_of_a_step_as_a_sequence_of_days() -> None:
    # Under the read policy the list of periods is a sequence of days between the first days of
    # the periods of the two bounds, at most MAX_PERIODS of them, kept up to the later bound. SQLite
    # writes the list with a recursive expression.
    span = {"periods": "month", "from": {"step": "b", "column": "lo"}, "to": {"step": "b", "column": "hi"}}
    plan = counted([BOUNDS, {"name": "s", "from": span, "do": [{"group": [], "agg": {"n": ["count"]}}]}])
    checked = check(plan, catalog(TEXTILE))
    trino = compile_sql(checked, catalog(TEXTILE), TRINO)
    assert "FROM UNNEST(SEQUENCE(" in trino and "INTERVAL '1' MONTH)) AS z(c_period)" in trino
    assert screen(trino, TEXTILE) is None
    assert compile_sql(checked, catalog(TEXTILE), SQLITE).startswith("WITH RECURSIVE")


def test_the_trino_statement_of_the_text_functions() -> None:
    cond = [
        "and",
        ["le", ["length", NOTE], 15],
        ["contains", ["trim", NOTE], ["text", "HOLD"]],
        ["starts_with", NOTE, ["text", "a"]],
        ["ends_with", NOTE, ["text", "z"]],
    ]
    plan = check(total("rows", [{"filter": cond}], ["count"]), catalog(TEXTILE), (NOTE,))
    sql = compile_sql(plan, catalog(TEXTILE), TRINO)
    n = "t.c_colour_note"
    expected = (
        f"WHERE ((LENGTH({n}) <= 15) AND (STRPOS(TRIM(BOTH ' ' FROM {n}), 'HOLD') > 0) AND "
        f"(SUBSTR({n}, 1, LENGTH('a')) = 'a') AND (CASE WHEN LENGTH('z') > LENGTH({n}) THEN FALSE "
        f"ELSE SUBSTR({n}, LENGTH({n}) - LENGTH('z') + 1) = 'z' END))"
    )
    assert expected in sql


def test_a_join_names_its_columns_in_pairs_only() -> None:
    bare = {"join": {"step": "b", "kind": "semi", "on": ["batch_id"]}}
    grouped = {"name": "b", "from": "rows", "do": [{"group": ["batch_id"], "agg": {"k": ["count"]}}]}
    with pytest.raises(AlgebraError, match="pairs"):
        check(
            counted(
                [grouped, {"name": "s", "from": "rows", "do": [bare, {"group": [], "agg": {"n": ["count"]}}]}]
            ),
            catalog(TEXTILE),
        )


def test_a_name_of_a_period_column_cannot_be_given_again() -> None:
    months = {"periods": "month", "from": "2024-01-01", "to": "2024-03-31"}
    for again in ({"derive": {"year": 1}}, {"derive": {"period": "2024-01-01"}}):
        with pytest.raises(AlgebraError, match="a column of the periods this step reads"):
            check(total(months, [again], ["count"]), catalog(TEXTILE))
    later = {"name": "m", "from": months, "do": []}
    with pytest.raises(AlgebraError, match="a column of the periods this step reads"):
        check(
            counted(
                [
                    later,
                    {
                        "name": "s",
                        "from": "m",
                        "do": [{"derive": {"month": 2}}, {"group": [], "agg": {"n": ["count"]}}],
                    },
                ]
            ),
            catalog(TEXTILE),
        )
    # After a group the period columns are gone and the names are free.
    regrouped = [{"group": ["year"], "agg": {"k": ["count"]}}, {"derive": {"month": 1}}]
    assert three(total(months, regrouped, ["count"])) == 1


def test_one_is_never_added_to_a_number_of_days_between_two_days() -> None:
    gap = ["days_between", "treatment_day", "2025-06-01"]
    for wrong in (["add", gap, 1], ["add", 1, gap], ["sub", gap, -1]):
        with pytest.raises(AlgebraError, match="count_days is the number of days with both end days counted"):
            check(total("rows", [{"derive": {"x": wrong}}], ["count"]), catalog(TEXTILE))
    # The gap less 1 is the number of days strictly between.
    check(total("rows", [{"derive": {"x": ["sub", gap, 1]}}], ["count"]), catalog(TEXTILE))


def test_a_bad_or_missing_column_is_named_with_where_it_is() -> None:
    upper = counted([{"name": "s", "from": "rows", "do": [{"group": [], "agg": {"G": ["count"]}}]}], "G")
    with pytest.raises(AlgebraError, match='"G" is no column name: a new column is named in lower case'):
        check(upper, catalog(TEXTILE))
    # A column of the rows, read in a step of the listed places.
    listed = total({"list": "places"}, [], ["sum", "dye_cost_cents"])
    with pytest.raises(AlgebraError, match="dye_cost_cents is a column of rows, not of this step"):
        check(listed, catalog(TEXTILE))
    # A column of an earlier step.
    later = counted(
        [
            {"name": "s", "from": "rows", "do": [{"group": ["dye_house"], "agg": {"k": ["count"]}}]},
            {"name": "t", "from": "rows", "do": [{"group": [], "agg": {"n": ["max", "k"]}}]},
        ]
    )
    with pytest.raises(AlgebraError, match="k is a column of s, not of this step"):
        check(later, catalog(TEXTILE))


def test_a_plan_that_answers_from_many_rows_or_joins_a_later_step_is_told_what_to_do() -> None:
    cat = catalog(TEXTILE)
    many = {
        "steps": [
            {"name": "per_house", "from": "rows", "do": [{"group": ["dye_house"], "agg": {"n": ["count"]}}]}
        ],
        "answer": {"step": "per_house", "column": "n"},
    }
    with pytest.raises(AlgebraError) as found:
        check(many, cat)
    assert str(found.value) == (
        "the answer must read a step of at most one row; step per_house holds one row per dye_house: "
        'end it with {"group": [], "agg": {...}}'
    )
    later = {
        "steps": [
            {
                "name": "c",
                "from": "rows",
                "do": [{"join": {"step": "d", "kind": "semi", "on": [["batch_id", "batch_id"]]}}],
            },
            {"name": "d", "from": "rows", "do": [{"distinct": ["batch_id"]}]},
        ],
        "answer": {"step": "d", "column": "batch_id"},
    }
    with pytest.raises(AlgebraError) as found:
        check(later, cat)
    assert str(found.value) == "step d is written after this step: a join reads a step written before it"
    unknown = dict(later, steps=later["steps"][:1])
    with pytest.raises(AlgebraError) as found:
        check(unknown, cat)
    assert str(found.value) == "d is no step: a join reads a step written before it"
