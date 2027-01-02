"""The algebra's Trino target under the read policy of the comparison: the admission screen of the
drafting route (`trial.span_draft_admission.screen`: the shared screen of `trial.shape_policy`,
which also admits a match with a step grouped on the matched columns). Every statement the target
gives ends in one aggregate and passes the screen, or the target refuses the plan by name
(`PolicyRefused`).

The target writes a join along the release's approved relationship, or to a step grouped on the
columns it matches, as a join or a test that a matching row exists; a join to a grouping of the
same rows as the values of each row's group over a window; a left join from a list or periods as
a lookup per column; a join to a step of one row on no columns as one value per column; a cross
of written lists and periods as their written pairs; distinct rows as a grouping. It refuses by
name what the screen admits in no form: a match with a step that is not grouped on the matched
columns, a cross with a step of the data, a list of periods whose bound is read from a step, the
rows two steps share or do not share, and a plan that reads no table of the release. Nothing here
calls a model.
"""

from __future__ import annotations

import importlib
import json
import random
import sqlite3
from contextlib import closing
from functools import cache

import pytest

from ontaix_engine.analytics.scoped_draft import Release
from tests.span_draft_sets import RELEASES, sets, truth
from tests.test_span_draft_plan import TEXTILE
from trial import span_draft_prompt
from trial.span_algebra import AlgebraError, check
from trial.span_algebra_backend import BACKENDS, figure, trino_statement
from trial.span_algebra_route import text_fields
from trial.span_algebra_sql import SQLITE, TRINO, PolicyRefused, compile_sql
from trial.span_draft_admission import screen
from trial.span_draft_catalog import catalog
from trial.span_draft_model import Saved, text
from trial.span_staged_eval import _adapt

D = "treatment_day"
N = "dye_cost_cents"


def plan_of(steps: list, column: str = "n", empty: int = 0) -> dict:
    return {"steps": steps, "answer": {"step": steps[-1]["name"], "column": column}, "empty": empty}


def rows(*ops: dict) -> dict:
    return {"name": "s", "from": "rows", "do": list(ops)}


def one(e: list) -> dict:
    return {"group": [], "agg": {"n": e}}


def window(w: dict) -> dict:
    return {"window": {"w": w}}


BY_HOUSE = rows({"group": ["dye_house"], "agg": {"a": ["count"]}})
ORDERED = [[D, "asc"], ["treatment_id", "asc"]]
ADMITTED = {
    "count": plan_of([rows(one(["count"]))]),
    "all": plan_of(
        [rows({"group": [], "agg": {"b": ["all", ["gt", N, 0]]}}, {"derive": {"n": ["if", "b", 1, 0]}})]
    ),
    "last": plan_of([rows(one(["last", N, ORDERED]))]),
    "exact division": plan_of(
        [
            rows(
                {"group": [], "agg": {"a": ["sum", N], "c": ["count"]}},
                {"derive": {"n": ["round", ["div", "a", "c", "exact"], "floor"]}},
            )
        ]
    ),
    "percent": plan_of(
        [
            rows(
                {"group": [], "agg": {"a": ["sum", N], "c": ["count"]}},
                {"derive": {"n": ["percent", "a", "c", "trunc"]}},
            )
        ]
    ),
    "start of a year": plan_of(
        [rows({"derive": {"p": ["period_start", D, "year"]}}, one(["count", ["eq", "p", "2025-01-01"]]))]
    ),
    "end of a quarter": plan_of(
        [rows({"derive": {"p": ["period_end", D, "quarter"]}}, one(["count_distinct", "p"]))]
    ),
    "text": plan_of(
        [
            rows(
                one(
                    [
                        "count",
                        [
                            "and",
                            ["contains", "colour_note", ["text", "x"]],
                            ["gt", ["length", ["trim", "colour_note"]], 3],
                        ],
                    ]
                )
            )
        ]
    ),
    "average of a window": plan_of(
        [rows(window({"fn": "avg", "of": N, "per": ["dye_house"]}), one(["count", ["gt", N, "w"]]))]
    ),
    "first of a window": plan_of(
        [
            rows(
                window({"fn": "first", "of": N, "per": ["dye_house"], "order": ORDERED}),
                one(["count", ["eq", N, "w"]]),
            )
        ]
    ),
    "rank": plan_of(
        [
            rows(
                window({"fn": "dense_rank", "per": [], "order": [[N, "desc"]]}),
                one(["count", ["eq", "w", 1]]),
            )
        ]
    ),
    "rows of a frame": plan_of(
        [
            rows(
                window({"fn": "sum", "of": N, "per": ["dye_house"], "order": ORDERED, "frame": 3}),
                one(["max", "w"]),
            )
        ]
    ),
    "first row": plan_of(
        [
            rows(
                {"group": ["dye_house"], "agg": {"n": ["count"]}},
                {"order": [["n", "desc"], ["dye_house", "asc"]], "take": 1},
            )
        ]
    ),
    "distinct": plan_of([rows({"distinct": ["dye_house"]}, one(["count"]))]),
    "union": plan_of(
        [
            rows({"filter": ["eq", "dye_house", "Amber"]}, {"distinct": ["batch_id"]}),
            {
                "name": "t",
                "from": "rows",
                "do": [
                    {"filter": ["eq", "dye_house", "Madder"]},
                    {"distinct": ["batch_id"]},
                    {"union": "s"},
                    one(["count"]),
                ],
            },
        ]
    ),
}


def _grouped(kind: str, before: list, aggs: dict, after: list, mine: list, last: dict) -> dict:
    """A step of the rows joined to a grouping of the same rows by dye house."""
    join: dict = {"step": "s", "kind": kind, "on": [["dye_house", "dye_house"]]}
    if kind == "mark":
        join["as"] = "hit"
    return plan_of(
        [
            rows(*before, {"group": ["dye_house"], "agg": aggs}, *after),
            {"name": "t", "from": "rows", "do": [*mine, {"join": join}, last]},
        ]
    )


BLEACHED = ["eq", "process_code", "B"]
GROUPED = {
    "rows of the groups kept by a count": _grouped(
        "semi", [], {"a": ["count"]}, [{"filter": ["gt", "a", 1]}], [], one(["count"])
    ),
    "rows outside them, a group of filtered rows": _grouped(
        "anti",
        [{"filter": BLEACHED}],
        {"a": ["sum", N]},
        [{"filter": ["ge", "a", 800]}],
        [{"filter": ["gt", N, 100]}],
        one(["count"]),
    ),
    "each row with its group's values": _grouped(
        "left",
        [{"filter": ["ne", "batch_id", 9]}, {"derive": {"m": ["mul", N, 2]}}],
        {
            "total": ["sum", "m"],
            "most": ["max", N],
            "mean": ["avg", N],
            "every": ["all", ["gt", N, 100]],
            "some": ["any", BLEACHED],
        },
        [{"derive": {"share": ["if", "every", "total", 0]}}],
        [{"derive": {"own": ["mul", N, 3]}}],
        one(["sum", ["coalesce", ["add", ["add", "share", "most"], ["if", "some", 1, 0]], 0]]),
    ),
    "only rows with a group": _grouped(
        "inner", [{"filter": BLEACHED}], {"k": ["count", ["gt", N, 400]]}, [], [], one(["sum", "k"])
    ),
    "a mark of the group": _grouped(
        "mark", [], {"low": ["min", N]}, [{"filter": ["lt", "low", 400]}], [], one(["count", "hit"])
    ),
}
GROUPED["rows of the top group"] = _grouped(
    "semi",
    [{"filter": BLEACHED}],
    {"a": ["sum", N]},
    [{"order": [["a", "desc"], ["dye_house", "asc"]], "take": 1}],
    [],
    one(["sum", N]),
)
GROUPED["rows of the second and third groups, read through a step"] = plan_of(
    [
        rows({"group": ["dye_house"], "agg": {"a": ["count", ["gt", N, 200]]}}, {"filter": ["gt", "a", 0]}),
        {
            "name": "top",
            "from": "s",
            "do": [{"order": [["a", "desc"], ["dye_house", "desc"]], "take": 2, "skip": 1}],
        },
        {
            "name": "t",
            "from": "rows",
            "do": [
                {"join": {"step": "top", "kind": "inner", "on": [["dye_house", "dye_house"]]}},
                one(["sum", "a"]),
            ],
        },
    ]
)
WRITTEN = {
    "join on nothing": plan_of(
        [
            rows(one(["count"])),
            {
                "name": "t",
                "from": "rows",
                "do": [
                    {"group": [], "agg": {"m": ["sum", N]}},
                    {"join": {"step": "s", "kind": "inner", "on": []}},
                    {"derive": {"x": ["sub", "m", "n"]}},
                ],
            },
        ],
        "x",
    ),
    "list joined to data": plan_of(
        [
            BY_HOUSE,
            {
                "name": "t",
                "from": {"list": "places"},
                "do": [
                    {"join": {"step": "s", "kind": "left", "on": [["dye_house", "dye_house"]]}},
                    {"derive": {"k": ["coalesce", "a", 0]}},
                    one(["max", "k"]),
                ],
            },
        ]
    ),
    "list kept by data": plan_of(
        [
            BY_HOUSE,
            {
                "name": "t",
                "from": {"list": "places"},
                "do": [
                    {"join": {"step": "s", "kind": "anti", "on": [["dye_house", "dye_house"]]}},
                    one(["count"]),
                ],
            },
        ]
    ),
    "cross of two lists with data": plan_of(
        [
            BY_HOUSE,
            {
                "name": "p",
                "from": {"cross": [{"list": "places"}, {"source": {"list": "places"}, "suffix": "_b"}]},
                "do": [
                    {"filter": ["lt", "dye_house", "dye_house_b"]},
                    {"join": {"step": "s", "kind": "left", "on": [["dye_house", "dye_house"]]}},
                    one(["count", ["is_undefined", "a"]]),
                ],
            },
        ]
    ),
    "periods with data": plan_of(
        [
            rows({"derive": {"m": ["period_start", D, "month"]}}, {"group": ["m"], "agg": {"a": ["count"]}}),
            {
                "name": "t",
                "from": {"periods": "month", "from": "2025-01-01", "to": "2025-12-31"},
                "do": [
                    {"join": {"step": "s", "kind": "left", "on": [["period", "m"]]}},
                    one(["count", ["is_undefined", "a"]]),
                ],
            },
        ]
    ),
}
# Joins to a step grouped on the columns they match: a join or a test that a matching row exists.
GROUPED_MATCH = {
    "a left join of a grouping to a grouping": plan_of(
        [
            BY_HOUSE,
            {
                "name": "t",
                "from": "rows",
                "do": [
                    {"group": ["dye_house"], "agg": {"b": ["sum", N]}},
                    {"join": {"step": "s", "kind": "left", "on": [["dye_house", "dye_house"]]}},
                    one(["count", ["gt", "b", "a"]]),
                ],
            },
        ]
    ),
    "rows of a grouping kept by another grouping": plan_of(
        [
            rows({"group": ["dye_house"], "agg": {"a": ["count"]}}, {"filter": ["gt", "a", 1]}),
            {
                "name": "t",
                "from": "rows",
                "do": [
                    {"group": ["dye_house", "batch_id"], "agg": {"k": ["count"]}},
                    {"join": {"step": "s", "kind": "semi", "on": [["dye_house", "dye_house"]]}},
                    one(["count"]),
                ],
            },
        ]
    ),
    "rows outside the groups of a distinct count": plan_of(
        [
            rows(
                {"group": ["dye_house"], "agg": {"a": ["count_distinct", "batch_id"]}},
                {"filter": ["gt", "a", 1]},
            ),
            {
                "name": "t",
                "from": "rows",
                "do": [
                    {"join": {"step": "s", "kind": "anti", "on": [["dye_house", "dye_house"]]}},
                    one(["count"]),
                ],
            },
        ]
    ),
}
REFUSED = {
    # A match of a column of the rows with a step that is not grouped on it.
    "op:join.semi": plan_of(
        [
            rows({"filter": BLEACHED}),
            {
                "name": "t",
                "from": "rows",
                "do": [
                    {"join": {"step": "s", "kind": "semi", "on": [["batch_id", "batch_id"]]}},
                    one(["count"]),
                ],
            },
        ]
    ),
    "op:set.intersect": plan_of(
        [
            rows({"filter": ["eq", "dye_house", "Amber"]}, {"distinct": ["batch_id"]}),
            {
                "name": "t",
                "from": "rows",
                "do": [
                    {"filter": ["eq", "dye_house", "Madder"]},
                    {"distinct": ["batch_id"]},
                    {"intersect": "s"},
                    one(["count"]),
                ],
            },
        ]
    ),
    "src:cross": plan_of(
        [
            rows({"distinct": ["batch_id", "dye_house"]}),
            {"name": "p", "from": {"cross": ["s", {"source": "s", "suffix": "_b"}]}, "do": [one(["count"])]},
        ]
    ),
    "a plan without a table": plan_of([{"name": "s", "from": {"list": "places"}, "do": [one(["count"])]}]),
}


def _row(batch: int, day: str, code: str, cents: int, area: str) -> dict:
    return dict(entity=batch, day=day, status=code, units=10, cents=cents, note=None, area=area, flag=False)


# No row at all; one group of one row; groups of several rows, one of them with no row a filter
# keeps, and a listed house with no row; many rows of three houses with credits.
POPULATIONS = (
    [],
    [_row(7, "2025-01-03", "B", 500, "Amber")],
    [
        _row(7, "2025-01-03", "B", 500, "Amber"),
        _row(7, "2025-03-04", "D", 300, "Amber"),
        _row(8, "2025-03-04", "B", 900, "Madder"),
        _row(9, "2025-04-01", "B", 50, "Madder"),
        _row(9, "2025-04-02", "D", 450, "Lichen"),
    ],
    [
        _row(
            n % 4,
            f"2025-0{1 + n % 9}-1{n % 9}",
            "BD"[n % 2],
            (n * 137) % 1000 - 100,
            ("Amber", "Madder", "Lichen")[n % 3],
        )
        for n in range(1, 40)
    ],
)


def _trino(plan: dict, release=TEXTILE) -> str:
    cat = catalog(release)
    return compile_sql(check(plan, cat, text_fields(release)), cat, TRINO)


@pytest.mark.parametrize("name", list(ADMITTED))
def test_a_statement_without_a_join_passes_the_shared_screen(name: str) -> None:
    assert screen(_trino(ADMITTED[name]), TEXTILE) is None


@pytest.mark.parametrize("name", list(GROUPED))
def test_a_join_to_a_grouping_of_the_same_rows_is_written_as_the_values_of_each_rows_group(name: str) -> None:
    sql = _trino(GROUPED[name])
    assert screen(sql, TEXTILE) is None and " JOIN " not in sql
    assert "OVER (PARTITION BY t.c_dye_house)" in sql
    cat = catalog(TEXTILE)
    checked = check(GROUPED[name], cat, text_fields(TEXTILE))
    for details in POPULATIONS:
        found = {b.name: figure(checked, b, TEXTILE, details, None) for b in BACKENDS}
        assert len(set(found.values())) == 1, (name, found)


@pytest.mark.parametrize("name", list(GROUPED_MATCH))
def test_a_join_to_a_step_grouped_on_its_columns_stays_a_join_the_screen_admits(name: str) -> None:
    cat = catalog(TEXTILE)
    checked = check(GROUPED_MATCH[name], cat, text_fields(TEXTILE))
    sql = trino_statement(checked, TEXTILE)
    assert screen(sql, TEXTILE) is None and (" JOIN " in sql or "EXISTS (" in sql)
    for details in POPULATIONS:
        found = {b.name: figure(checked, b, TEXTILE, details, None) for b in BACKENDS}
        assert len(set(found.values())) == 1, (name, found)


@pytest.mark.parametrize("name", list(WRITTEN))
def test_a_join_without_an_approved_relationship_is_written_in_a_form_the_screen_admits(name: str) -> None:
    sql = _trino(WRITTEN[name])
    assert screen(sql, TEXTILE) is None
    assert " JOIN " not in sql and "CROSS" not in sql


@pytest.mark.parametrize("name", list(REFUSED))
def test_a_plan_the_policy_admits_in_no_form_is_refused_by_name(name: str) -> None:
    cat = catalog(TEXTILE)
    with pytest.raises(PolicyRefused) as refused:
        trino_statement(check(REFUSED[name], cat, text_fields(TEXTILE)), TEXTILE)
    assert refused.value.capability == name
    # The dialect without the policy still writes it.
    compile_sql(check(REFUSED[name], cat, text_fields(TEXTILE)), cat, SQLITE)


def test_the_written_forms_have_the_figure_of_the_plan_on_every_target() -> None:
    def row(entity: int, day: str, cents: int, area: str) -> dict:
        return dict(
            entity=entity, day=day, status="B", units=10, cents=cents, note=None, area=area, flag=False
        )

    details = [
        row(7, "2025-01-03", 500, "Amber"),
        row(7, "2025-03-04", 300, "Amber"),
        row(8, "2025-03-04", 900, "Madder"),
    ]
    cat = catalog(TEXTILE)
    for name, plan in WRITTEN.items():
        checked = check(plan, cat, text_fields(TEXTILE))
        found = {b.name: figure(checked, b, TEXTILE, details, None) for b in BACKENDS}
        assert len(set(found.values())) == 1, (name, found)


def test_a_join_on_the_approved_relationship_stays_a_join_and_passes() -> None:
    release = RELEASES["maintenance"]
    joined = {
        "steps": [
            {"name": "ops", "from": "rows", "do": [{"group": ["work_order_id"], "agg": {"k": ["count"]}}]},
            {
                "name": "t",
                "from": "parents",
                "do": [
                    {"join": {"step": "ops", "kind": "left", "on": [["work_order_id", "work_order_id"]]}},
                    {"group": [], "agg": {"n": ["count", ["is_undefined", "k"]]}},
                ],
            },
        ],
        "answer": {"step": "t", "column": "n"},
        "empty": 0,
    }
    sql = _trino(joined, release)
    assert screen(sql, release) is None and " LEFT JOIN " in sql


def test_the_final_statement_is_one_aggregate_with_the_figure_of_the_answer_step() -> None:
    sql = _trino(ADMITTED["first row"])
    assert sql.endswith("SELECT COALESCE(SUM(t.c_n), 0) AS answer FROM s_s AS t")
    cat = catalog(TEXTILE)

    def row(entity: int, day: str, cents: int, area: str) -> dict:
        return dict(
            entity=entity, day=day, status="B", units=10, cents=cents, note=None, area=area, flag=False
        )

    details = [
        row(7, "2025-01-03", 500, "Amber"),
        row(7, "2025-01-04", 300, "Amber"),
        row(8, "2025-01-04", 900, "Madder"),
    ]
    cases = (
        # The value of the answer step's one row; an undefined value; no row at all.
        (ADMITTED["first row"], details, 2),
        (plan_of([rows(one(["max", N]))], "n", 5), [], 5),
        (
            plan_of(
                [
                    rows(
                        {"filter": ["eq", "dye_house", "Flax"]},
                        {"order": [[N, "desc"], ["treatment_id", "asc"]], "take": 1},
                    )
                ],
                N,
                7,
            ),
            details,
            7,
        ),
    )
    for plan, found, want in cases:
        checked = check(plan, cat, text_fields(TEXTILE))
        assert {b.name: figure(checked, b, TEXTILE, found, None) for b in BACKENDS} == dict.fromkeys(
            (b.name for b in BACKENDS), want
        )


CASES: dict = {}


@cache
def _drafted() -> list[tuple[str, Release, dict]]:
    """The plan of the first saved reply under "algebra" of every question of the developer sets
    and of sets G2 to G11 that checks against its release."""
    saved, out = Saved(), []
    cases = [c for found in sets().values() for c in found]
    for g in range(2, 12):
        cases += getattr(importlib.import_module(f"tests.test_span_draft_set_g{g}"), f"SET_G{g}")
    for case in cases:
        release = RELEASES[case.release]
        reply = saved(span_draft_prompt.draft(case.question, release, naming="algebra"))
        try:
            plan = json.loads(text(reply) or "")["plan"] if reply is not None else None
            check(plan, catalog(release), text_fields(release))
        except (ValueError, KeyError, TypeError):
            continue
        out.append((case.key, release, plan))
        CASES[case.key] = case
    return out


def test_every_saved_algebra_plan_is_admitted_by_the_screen_or_refused_by_name() -> None:
    drafted = _drafted()
    assert len(drafted) >= 100
    verdicts: dict[str, int] = {}
    for key, release, plan in drafted:
        cat = catalog(release)
        checked = check(plan, cat, text_fields(release))
        try:
            sql = trino_statement(checked, release)
        except PolicyRefused as refused:
            verdicts[refused.capability] = verdicts.get(refused.capability, 0) + 1
            continue
        # No statement the screen refuses leaves the target.
        assert screen(sql, release) is None, key
        verdicts["admitted"] = verdicts.get("admitted", 0) + 1
    assert verdicts["admitted"] > len(drafted) // 2, verdicts


def test_every_saved_algebra_plan_the_target_writes_has_the_figure_of_the_plan() -> None:
    # The Trino statement, through the trial's adaptation to SQLite, against the row evaluator on
    # every population of the plan's question.
    compared = 0
    for key, release, plan in _drafted():
        checked = check(plan, catalog(release), text_fields(release))
        try:
            trino_statement(checked, release)
        except PolicyRefused:
            continue
        if not CASES[key].reference:
            continue
        for details, parents in [found for found, _ in truth(CASES[key])]:
            figures = {
                b.name: figure(checked, b, release, details, parents) for b in (BACKENDS[0], BACKENDS[2])
            }
            assert len(set(figures.values())) == 1, (key, figures)
        compared += 1
    assert compared > 100


def _step(name: str, source: object, *ops: dict) -> dict:
    return {"name": name, "from": source, "do": list(ops)}


BY_BATCH = _step(
    "b", "rows", {"group": ["batch_id"], "agg": {"t": ["sum", N], "m": ["sum", "fabric_metres"]}}
)
DAILY = _step("d", "rows", {"filter": BLEACHED}, {"group": [D], "agg": {"k": ["sum", N]}})
SPANS = {
    # The rows two orders of one step both put first: each row's place in each order.
    "the first rows of two orders of one step": plan_of(
        [
            BY_BATCH,
            _step("x", "b", {"order": [["t", "desc"], ["batch_id", "asc"]], "take": 2}),
            _step("y", "b", {"order": [["m", "desc"], ["batch_id", "asc"]], "take": 2}),
            _step(
                "z",
                "x",
                {"join": {"step": "y", "kind": "semi", "on": [["batch_id", "batch_id"]]}},
                one(["sum", "t"]),
            ),
        ]
    ),
    # The last row of each batch, found by a grouping kept by another grouping of the same rows.
    "a grouping kept by a grouping of the same rows": plan_of(
        [
            _step("l", "rows", {"group": ["batch_id"], "agg": {"last_day": ["max", D]}}),
            _step(
                "o",
                "rows",
                {"join": {"step": "l", "kind": "semi", "on": [["batch_id", "batch_id"], [D, "last_day"]]}},
                {"group": ["batch_id"], "agg": {"last_id": ["max", "treatment_id"]}},
            ),
            _step(
                "k",
                "rows",
                {
                    "join": {
                        "step": "o",
                        "kind": "semi",
                        "on": [["batch_id", "batch_id"], ["treatment_id", "last_id"]],
                    }
                },
                {"filter": BLEACHED},
                {"distinct": ["batch_id"]},
            ),
            _step(
                "t",
                "rows",
                {"join": {"step": "k", "kind": "semi", "on": [["batch_id", "batch_id"]]}},
                one(["sum", N]),
            ),
        ]
    ),
    # Days of a span of days, each with the rows of the data that fall within it.
    "a cross of written days with the data, kept by a test and grouped on the day": plan_of(
        [
            DAILY,
            _step(
                "w",
                {"periods": "day", "from": "2025-01-01", "to": "2025-04-30"},
                {"derive": {"last": ["add", "period", 9]}},
            ),
            _step(
                "c",
                {"cross": ["w", "d"]},
                {"filter": ["between", D, "period", "last"]},
                {"group": ["period"], "agg": {"total": ["sum", "k"], "rows": ["count"]}},
            ),
            _step(
                "v",
                "w",
                {"join": {"step": "c", "kind": "left", "on": [["period", "period"]]}},
                {"derive": {"v": ["coalesce", "total", 0]}},
                one(["max", "v"]),
            ),
        ]
    ),
    # A step of the data once for each written pair of houses, each pair named by both its values.
    "a cross of the data with a step of written pairs": plan_of(
        [
            BY_HOUSE,
            _step(
                "pairs",
                {
                    "cross": [
                        {"source": {"list": "places"}, "suffix": "_a"},
                        {"source": {"list": "places"}, "suffix": "_b"},
                    ]
                },
                {"filter": ["lt", "dye_house_a", "dye_house_b"]},
            ),
            _step("bb", "rows", {"distinct": ["batch_id", "dye_house"]}),
            _step(
                "c",
                {"cross": ["bb", "pairs"]},
                {"filter": ["or", ["eq", "dye_house", "dye_house_a"], ["eq", "dye_house", "dye_house_b"]]},
                one(["count"]),
            ),
        ]
    ),
    # A step of the data once for each listed house.
    "a cross of the data with a list": plan_of(
        [
            _step("bb", "rows", {"distinct": ["batch_id"]}),
            _step("c", {"cross": ["bb", {"list": "places"}]}, one(["count"])),
        ]
    ),
    # Pairs of listed houses, each with its own values.
    "a cross of two steps of a list": plan_of(
        [
            BY_HOUSE,
            _step(
                "h",
                {"list": "places"},
                {"join": {"step": "s", "kind": "left", "on": [["dye_house", "dye_house"]]}},
                {"derive": {"n": ["coalesce", "a", 0]}},
            ),
            _step(
                "p",
                {"cross": [{"source": "h", "suffix": "_a"}, {"source": "h", "suffix": "_b"}]},
                {"filter": ["and", ["lt", "dye_house_a", "dye_house_b"], ["gt", "n_a", "n_b"]]},
                one(["count"]),
            ),
        ]
    ),
    # Days between two days of the data, and a span longer than a written list holds.
    "periods between two days of a step": plan_of(
        [
            rows({"group": [], "agg": {"first": ["min", D], "last_seen": ["max", D]}}),
            _step(
                "p",
                {
                    "periods": "day",
                    "from": {"step": "s", "column": "first"},
                    "to": {"step": "s", "column": "last_seen"},
                },
                one(["count"]),
            ),
        ]
    ),
    "a long list of written days": plan_of(
        [
            DAILY,
            _step(
                "w",
                {"periods": "day", "from": "2024-01-01", "to": "2026-06-30"},
                {"join": {"step": "d", "kind": "left", "on": [["period", D]]}},
                one(["count", ["is_undefined", "k"]]),
            ),
        ]
    ),
}


@pytest.mark.parametrize("name", list(SPANS))
def test_a_form_the_screen_admits_has_the_figure_of_the_plan(name: str) -> None:
    cat = catalog(TEXTILE)
    checked = check(SPANS[name], cat, text_fields(TEXTILE))
    sql = trino_statement(checked, TEXTILE)
    assert screen(sql, TEXTILE) is None and " CROSS JOIN " not in sql
    for details in POPULATIONS:
        found = {b.name: figure(checked, b, TEXTILE, details, None) for b in BACKENDS}
        assert len(set(found.values())) == 1, (name, found)


def _span(lo: str, hi: str, unit: str, kept: list | None = None) -> dict:
    bounds = rows(*(kept or []), {"group": [], "agg": {"first": [lo, D], "last_seen": [hi, D]}})
    span = {
        "periods": unit,
        "from": {"step": "s", "column": "first"},
        "to": {"step": "s", "column": "last_seen"},
    }
    return plan_of([bounds, _step("p", span, one(["count"]))])


def test_a_sequence_of_days_never_runs_backwards_nor_beyond_its_cap_on_any_target() -> None:
    # Trino raises for a sequence whose stop comes before its start, or that holds more than
    # 10,000 days. The statement's last day is never before its first; more than 10,000 periods
    # is an error in the plan's meaning too; the adaptation to SQLite raises where Trino would.
    details = [_row(7, "1990-01-01", "B", 500, "Amber"), _row(8, "2025-12-31", "B", 300, "Madder")]
    cases = {
        "reversed bounds": (_span("max", "min", "day"), details, 0),
        "undefined bounds": (_span("min", "max", "day", [{"filter": False}]), details, 0),
        "years, reversed": (_span("max", "min", "year"), details, 0),
        "years": (_span("min", "max", "year"), details, 36),
    }
    cat = catalog(TEXTILE)
    for name, (plan, found, want) in cases.items():
        checked = check(plan, cat, text_fields(TEXTILE))
        sql = trino_statement(checked, TEXTILE)
        assert "UNNEST(SEQUENCE(" in sql and screen(sql, TEXTILE) is None, name
        figures = {b.name: figure(checked, b, TEXTILE, found, None) for b in BACKENDS}
        assert figures == dict.fromkeys(figures, want), (name, figures)
    # More than 10,000 periods is no figure on any target, as in the plan's meaning.
    checked = check(_span("min", "max", "day"), cat, text_fields(TEXTILE))
    for backend in BACKENDS:
        with pytest.raises((sqlite3.Error, AlgebraError)):
            figure(checked, backend, TEXTILE, details, None)


def test_the_adaptation_of_a_sequence_raises_where_trino_raises() -> None:
    def run(text: str) -> object:
        with closing(sqlite3.connect(":memory:")) as db:
            return db.execute(_adapt(text)).fetchone()[0]

    days = "SELECT COUNT(*) AS n FROM UNNEST(SEQUENCE(DATE '{}', DATE '{}', INTERVAL '1' DAY)) AS z(c_period)"
    assert run(days.format("2019-01-01", "2019-01-05")) == 5
    with pytest.raises(sqlite3.Error):
        run(days.format("2019-01-05", "2019-01-01"))
    with pytest.raises(sqlite3.Error):
        run(days.format("1980-01-01", "2019-01-01"))
    undefined = (
        "SELECT COUNT(*) AS n FROM UNNEST(SEQUENCE(NULL, DATE '2019-01-01', INTERVAL '1' DAY)) AS z(c_period)"
    )
    assert run(undefined) == 0


BLEACH = _step("b", "rows", {"filter": BLEACHED}, {"derive": {"end_day": ["add", D, 3]}})
TINTED = ["eq", "process_code", "T"]
# Matches among the rows of the same batch whose day lies within a span of days of this row's day.
DAY_SPANS = {
    "after a row of the other step, up to a derived last day": plan_of(
        [
            BLEACH,
            _step(
                "c",
                "rows",
                {"filter": TINTED},
                {
                    "join": {
                        "step": "b",
                        "kind": "semi",
                        "on": [["batch_id", "batch_id"]],
                        "where": ["and", ["gt", D, ["their", D]], ["le", D, ["their", "end_day"]]],
                    }
                },
                one(["count"]),
            ),
        ]
    ),
    "another row of the same step within a gap of days": plan_of(
        [
            _step("b", "rows", {"filter": BLEACHED}),
            _step(
                "c",
                "b",
                {
                    "join": {
                        "step": "b",
                        "kind": "semi",
                        "on": [["batch_id", "batch_id"]],
                        "where": [
                            "and",
                            ["ne", "treatment_id", ["their", "treatment_id"]],
                            ["between", ["days_between", D, ["their", D]], 1, 30],
                        ],
                    }
                },
                {"distinct": ["batch_id"]},
                one(["count"]),
            ),
        ]
    ),
    "another row on either side, the same day included": plan_of(
        [
            _step("a", "rows", {"filter": ["not", "hold_instruction"]}),
            _step(
                "c",
                "rows",
                {
                    "join": {
                        "step": "a",
                        "kind": "semi",
                        "on": [["batch_id", "batch_id"]],
                        "where": [
                            "and",
                            ["ne", "treatment_id", ["their", "treatment_id"]],
                            ["between", ["days_between", ["their", D], D], -5, 5],
                        ],
                    }
                },
                one(["count"]),
            ),
        ]
    ),
    "no row of the other step in the days before, read on the other row": plan_of(
        [
            _step(
                "b",
                "rows",
                {"derive": {"first_day": ["add", D, 1], "last_day": ["add", D, 4]}},
            ),
            _step(
                "c",
                "rows",
                {"filter": TINTED},
                {
                    "join": {
                        "step": "b",
                        "kind": "anti",
                        "on": [["batch_id", "batch_id"]],
                        "where": [
                            "and",
                            ["between", D, ["their", "first_day"], ["their", "last_day"]],
                            ["eq", ["their", "process_code"], "B"],
                        ],
                    }
                },
                one(["sum", N]),
            ),
        ]
    ),
    "an empty span of days": plan_of(
        [
            BLEACH,
            _step(
                "c",
                "rows",
                {
                    "join": {
                        "step": "b",
                        "kind": "semi",
                        "on": [["batch_id", "batch_id"]],
                        "where": ["and", ["gt", D, ["their", "end_day"]], ["lt", D, ["their", D]]],
                    }
                },
                one(["count"]),
            ),
        ]
    ),
    "a match on values both steps derive alike, to distinct rows": plan_of(
        [
            _step(
                "y",
                "rows",
                {"filter": BLEACHED},
                {"derive": {"m": ["month", D], "dd": ["day_of_month", D]}},
                {"distinct": ["m", "dd"]},
            ),
            _step(
                "c",
                "rows",
                {"filter": TINTED},
                {"derive": {"m": ["month", D], "dd": ["day_of_month", D]}},
                {"join": {"step": "y", "kind": "semi", "on": [["m", "m"], ["dd", "dd"]]}},
                one(["count"]),
            ),
        ]
    ),
}


def _day_populations() -> list[list[dict]]:
    """Generated rows of a few batches over a few weeks: ties on a day, rows on the bounds of every
    span, undefined days and batches, and the empty population."""
    found: list[list[dict]] = [[]]
    for seed in range(40):
        rng = random.Random(seed)
        found.append(
            [
                dict(
                    entity=rng.choice([1, 2, 3, None]) if rng.random() < 0.95 else None,
                    day=None if rng.random() < 0.08 else f"2025-03-{rng.randint(1, 28):02d}",
                    status=rng.choice("BT"),
                    units=10,
                    cents=rng.randint(-50, 900),
                    note=None,
                    area=rng.choice(("Amber", "Madder")),
                    flag=False,
                )
                for _ in range(rng.randint(1, 14))
            ]
        )
    return found


@pytest.mark.parametrize("name", list(DAY_SPANS))
def test_a_match_within_a_span_of_days_is_a_frame_of_days_with_the_figure_of_the_plan(name: str) -> None:
    cat = catalog(TEXTILE)
    checked = check(DAY_SPANS[name], cat, text_fields(TEXTILE))
    sql = trino_statement(checked, TEXTILE)
    assert screen(sql, TEXTILE) is None and " CROSS JOIN " not in sql and "EXISTS" not in sql
    if "where" in json.dumps(DAY_SPANS[name]) and name != "an empty span of days":
        assert " RANGE BETWEEN " in sql
    for details in _day_populations():
        found = {b.name: figure(checked, b, TEXTILE, details, None) for b in BACKENDS}
        assert len(set(found.values())) == 1, (name, details, found)


def test_a_condition_on_two_days_the_frame_cannot_bound_is_refused_by_name() -> None:
    # A span between two different day columns is no frame over one order of days.
    plan = plan_of(
        [
            BLEACH,
            _step(
                "c",
                "rows",
                {
                    "join": {
                        "step": "b",
                        "kind": "semi",
                        "on": [["batch_id", "batch_id"]],
                        "where": ["gt", ["days_between", D, ["their", D]], ["their", N]],
                    }
                },
                one(["count"]),
            ),
        ]
    )
    cat = catalog(TEXTILE)
    checked = check(plan, cat, text_fields(TEXTILE))
    with pytest.raises(PolicyRefused):
        trino_statement(checked, TEXTILE)


def _span_join(cond: list, *before: dict) -> dict:
    return plan_of(
        [
            _step("b", "rows", {"filter": BLEACHED}, *before),
            _step(
                "c",
                "rows",
                {"join": {"step": "b", "kind": "semi", "on": [["dye_house", "dye_house"]], "where": cond}},
                one(["count"]),
            ),
        ]
    )


WITHIN = ["between", ["days_between", D, ["their", D]], -3, 3]
# Conditions the frame of days does not write as they are: a test that two rows differ on a column
# that does not name a row, and a part on the other row alone that reads a value it derives.
SPAN_EDGES = {
    "other rows of another batch": _span_join(["and", ["ne", "batch_id", ["their", "batch_id"]], WITHIN]),
    "a part on the other row alone that reads its derived value": _span_join(
        ["and", ["gt", ["their", "cost"], 400], WITHIN], {"derive": {"cost": ["add", N, 0]}}
    ),
}
MAINTENANCE = RELEASES["maintenance"]
# On rows of a release with parent records, the column of the thing a row belongs to names no row.
OTHER_ORDER = plan_of(
    [
        _step("b", "rows", {"filter": ["eq", "outcome_code", "Completed"]}),
        _step(
            "c",
            "rows",
            {
                "join": {
                    "step": "b",
                    "kind": "semi",
                    "on": [["workshop", "workshop"]],
                    "where": [
                        "and",
                        ["ne", "work_order_id", ["their", "work_order_id"]],
                        ["between", ["days_between", "operation_day", ["their", "operation_day"]], -3, 3],
                    ],
                }
            },
            one(["count"]),
        ),
    ]
)


def _maintenance_populations() -> list[list[dict]]:
    """Operations of three work orders at two workshops over twelve days."""
    found: list[list[dict]] = [[]]
    for seed in range(40):
        rng = random.Random(seed)
        found.append(
            [
                dict(
                    entity=rng.choice([1, 2, 3]),
                    day=f"2025-03-{rng.randint(1, 12):02d}",
                    status=rng.choice("CA"),
                    units=1,
                    cents=100,
                    note=None,
                    area=rng.choice(("Spindle", "Pulley")),
                    flag=False,
                )
                for _ in range(rng.randint(1, 12))
            ]
        )
    return found


@pytest.mark.parametrize("name", [*SPAN_EDGES, "other rows of another work order"])
def test_a_condition_on_other_rows_is_written_with_its_meaning_or_refused(name: str) -> None:
    release, plan, found_rows = (
        (MAINTENANCE, OTHER_ORDER, _maintenance_populations())
        if name == "other rows of another work order"
        else (TEXTILE, SPAN_EDGES[name], _day_populations())
    )
    checked = check(plan, catalog(release), text_fields(release))
    try:
        sql = trino_statement(checked, release)
    except PolicyRefused:
        return
    assert screen(sql, release) is None
    for details in found_rows:
        parents = [dict(entity=n, opened="2025-01-01", budget=0, region="Basin") for n in (1, 2, 3)]
        on = parents if release is MAINTENANCE else None
        found = {b.name: figure(checked, b, release, details, on) for b in BACKENDS}
        assert len(set(found.values())) == 1, (name, details, found)


def _counted(name: str) -> dict:
    return _step(name, "rows", {"filter": BLEACHED}, {"group": ["dye_house"], "agg": {"n": ["count"]}})


BATCH_DAYS = _step(
    "bd", "rows", {"group": ["batch_id"], "agg": {"first": ["min", D], "last_seen": ["max", D]}}
)
HOUSE_PAIRS = _step(
    "hp",
    {
        "cross": [
            {"source": {"list": "places"}, "suffix": "_a"},
            {"source": {"list": "places"}, "suffix": "_b"},
        ]
    },
    {"filter": ["lt", "dye_house_a", "dye_house_b"]},
)
SHARED = _step(
    "sp",
    {"cross": ["bh", {"source": "bh", "suffix": "_b"}]},
    {"filter": ["and", ["eq", "batch_id", "batch_id_b"], ["lt", "dye_house", "dye_house_b"]]},
    {"group": ["dye_house", "dye_house_b"], "agg": {"common": ["count"]}},
)
# Crosses of steps of the data that the target writes without a join of their rows.
CROSSES = {
    "pairs of groups of one step, counted": plan_of(
        [
            _counted("c"),
            _step(
                "p",
                {"cross": ["c", {"source": "c", "suffix": "_b"}]},
                {
                    "filter": [
                        "and",
                        ["lt", "dye_house", "dye_house_b"],
                        ["gt", ["abs", ["sub", "n", "n_b"]], 1],
                    ]
                },
                one(["count"]),
            ),
        ]
    ),
    "pairs of groups of one step, a sum and a largest value": plan_of(
        [
            _counted("c"),
            _step(
                "p",
                {"cross": ["c", {"source": "c", "suffix": "_b"}]},
                {"filter": ["ne", "dye_house", "dye_house_b"]},
                {"group": [], "agg": {"s": ["sum", "n_b"], "m": ["max", "n_b"]}},
                {"derive": {"n": ["add", ["coalesce", "s", 0], ["coalesce", "m", 0]]}},
            ),
        ]
    ),
    "days of a span crossed with a step, kept in a step and grouped in the next": plan_of(
        [
            BATCH_DAYS,
            _step("lim", "bd", {"group": [], "agg": {"lo": ["min", "first"], "hi": ["max", "last_seen"]}}),
            _step(
                "ap",
                {
                    "cross": [
                        {
                            "periods": "day",
                            "from": {"step": "lim", "column": "lo"},
                            "to": {"step": "lim", "column": "hi"},
                        },
                        {"source": "bd", "suffix": "_b"},
                    ]
                },
                {"filter": ["and", ["le", "first_b", "period"], ["ge", "last_seen_b", "period"]]},
            ),
            _step("daily", "ap", {"group": ["period"], "agg": {"k": ["count"]}}),
            _step("r", "daily", one(["max", "k"])),
        ]
    ),
    "a step of the data crossed with a list, then matched on both columns": plan_of(
        [
            _step("bb", "rows", {"distinct": ["batch_id"]}),
            _step("bw", {"cross": ["bb", {"list": "places"}]}),
            _step("tot", "rows", {"group": ["batch_id", "dye_house"], "agg": {"t": ["sum", N]}}),
            _step(
                "rk",
                "bw",
                {
                    "join": {
                        "step": "tot",
                        "kind": "left",
                        "on": [["batch_id", "batch_id"], ["dye_house", "dye_house"]],
                    }
                },
                {"derive": {"total": ["coalesce", "t", 0]}},
                window(
                    {
                        "fn": "row_number",
                        "per": ["batch_id"],
                        "order": [["total", "desc"], ["dye_house", "asc"]],
                    }
                ),
                {"filter": ["and", ["eq", "w", 1], ["eq", "dye_house", "Amber"]]},
                one(["count"]),
            ),
        ]
    ),
    "a step of the data crossed with a list, then a mark on both columns": plan_of(
        [
            _step(
                "g",
                "rows",
                {"filter": BLEACHED},
                {"group": ["dye_house", "batch_id"], "agg": {"r": ["count"]}},
            ),
            _step("bb", "rows", {"distinct": ["batch_id"]}),
            _step(
                "c",
                {"cross": ["bb", {"list": "places"}]},
                {
                    "join": {
                        "step": "g",
                        "kind": "mark",
                        "on": [["batch_id", "batch_id"], ["dye_house", "dye_house"]],
                        "as": "seen",
                    }
                },
                one(["count", ["not", "seen"]]),
            ),
        ]
    ),
    "pairs of places that share a batch, looked up for every listed pair": plan_of(
        [
            _step("bh", "rows", {"distinct": ["batch_id", "dye_house"]}),
            SHARED,
            HOUSE_PAIRS,
            _step(
                "r",
                "hp",
                {
                    "join": {
                        "step": "sp",
                        "kind": "left",
                        "on": [["dye_house_a", "dye_house"], ["dye_house_b", "dye_house_b"]],
                    }
                },
                {"derive": {"k": ["coalesce", "common", 0]}},
                one(["max", "k"]),
            ),
        ]
    ),
    "pairs of places that share a batch, counted as groups": plan_of(
        [
            _step("bh", "rows", {"distinct": ["batch_id", "dye_house"]}),
            SHARED,
            _step("r", "sp", one(["count"])),
        ]
    ),
}


@pytest.mark.parametrize("name", list(CROSSES))
def test_a_cross_of_steps_of_the_data_is_written_with_the_figure_of_the_plan(name: str) -> None:
    cat = catalog(TEXTILE)
    checked = check(CROSSES[name], cat, text_fields(TEXTILE))
    sql = trino_statement(checked, TEXTILE)
    assert screen(sql, TEXTILE) is None and " CROSS JOIN " not in sql
    for details in [*POPULATIONS, *_day_populations()]:
        found = {b.name: figure(checked, b, TEXTILE, details, None) for b in BACKENDS}
        assert len(set(found.values())) == 1, (name, details, found)
