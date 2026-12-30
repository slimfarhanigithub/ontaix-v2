"""The route's plan written in the algebra gives the route's figure, on every target.

Each construct of the route's plan that the algebra says in other words is written once here and
compared with the route's own statement on hand-built rows; then every plan of the frozen wrong-plan
set, right and wrong, is compared on the populations of its question. Nothing here calls a model.
"""

from __future__ import annotations

from tests.span_draft_sets import truth
from tests.test_span_draft_plan import TEXTILE, TREATMENTS, one
from tests.test_span_draft_wrong import cases, wrong_plans
from tests.test_span_evidence_breadth import RELEASES
from trial.span_algebra import check
from trial.span_algebra_backend import meanings
from trial.span_algebra_lower import lower
from trial.span_draft_catalog import catalog
from trial.span_draft_plan import compile_plan
from trial.span_staged_eval import detail, execute, parent

SERVICE = RELEASES["service"]
VISITS = [
    detail(1, "2024-01-10", "R", "Kestrel", 2, 500),
    detail(1, "2024-03-10", "U", "Osprey", 1, 300),
    detail(2, "2025-02-01", "R", "Heron", 4, 700),
    detail(4, "2025-02-28", "N", "Heron", 9, -900),
]
CONTRACTS = [
    parent(1, "2023-02-28", 1000, "Coast"),
    parent(2, "2024-02-29", 2000, "Islands"),
    parent(3, "2024-05-01", 3000, "Lowlands"),
    parent(4, "2024-06-01", 4000, "Coast"),
]


def same(plan: dict, release=TEXTILE, rows=TREATMENTS, parents=None) -> int:
    """The route's figure, required of the lowered plan on every target."""
    cat = catalog(release)
    route = execute(compile_plan(plan, cat).sql, release, rows, parents)
    checked = check(lower(plan, cat), cat)
    found = meanings(checked, release, rows, parents)
    assert {"sqlite", "evaluator"} <= set(found) and set(found.values()) == {route}, (route, found)
    return route


def test_listed_places_years_and_pairs() -> None:
    by_house = {"calc": {"k": ["rows", ["count", ["eq", "process_code", "Bleached"]]]}}
    assert same(one([by_house], ["from", "s", ["sum", "k"]], source="places")) == 3
    assert same(one([by_house], ["from", "s", ["count", ["eq", "k", 0]]], source="places")) == 2
    years = {
        "steps": [{"name": "y", "from": {"years": [2024, 2026]}, "do": []}],
        "answer": ["from", "y", ["count"]],
    }
    assert same(years) == 3
    grouped = {
        "name": "g",
        "from": "rows",
        "do": [{"group": ["batch_id"], "agg": {"m": ["sum", "fabric_metres"]}}],
    }
    # Batch 1 has 75 metres and batch 2 has 102: the one pair has the smaller first.
    pairs = {"name": "p", "from": {"pairs": "g"}, "do": [{"filter": ["lt", "m_a", "m_b"]}]}
    assert same({"steps": [grouped, pairs], "answer": ["from", "p", ["count"]]}) == 1


def test_values_of_steps_rows_of_a_parent_and_exists() -> None:
    average = ["from", "rows", ["avg", "fabric_metres"]]
    # The average is 177 over 5, 35.4: the rows of 40 and 90 metres lie above it.
    assert same(one([{"filter": ["gt", "fabric_metres", average]}], ["from", "s", ["count"]])) == 2
    first = [
        "from",
        "rows",
        ["first", "dye_cost_cents", [["fabric_metres", "desc"], ["treatment_id", "asc"]]],
    ]
    assert same(one([], first)) == 26000
    marked = {"name": "m", "from": "rows", "do": [{"filter": ["eq", "process_code", "Fixed"]}]}
    near = ["exists", "m", ["batch_id"], ["treatment_day", 0, 1]]
    plan = {
        "steps": [marked, {"name": "s", "from": "rows", "do": [{"filter": near}]}],
        "answer": ["from", "s", ["count"]],
    }
    # The Fixed row of 4 May, and the row of 3 May with that Fixed row on the next day.
    assert same(plan) == 2
    spent = {"calc": {"v": ["rows", ["sum", "invoice_cents"]], "n": ["parents", ["count"]]}}
    plan = one([spent], ["add", ["from", "s", ["sum", "v"]], ["from", "s", ["sum", "n"]]], source="regions")
    assert same(plan, SERVICE, VISITS, CONTRACTS) == 600 + 4


def test_days_months_shifts_and_rounding() -> None:
    calc = {
        "calc": {
            "g": ["days", "treatment_day", "2025-06-01", "gap"],
            "b": ["days", "treatment_day", "2025-06-01", "both"],
            "w": ["calendar_days", "treatment_day", "2025-05-31", [6, 7]],
            "m": ["months", "treatment_day", "2025-08-03", "clamped"],
            "e": ["day", ["month_end", "treatment_day"]],
            "y": ["year", ["shift", "treatment_day", -1, "years", "next"]],
            "n": ["daynum", "treatment_day"],
        }
    }
    # The route's own statement is the figure each lowered value must give.
    for column in ("g", "b", "w", "m", "e", "y", "n"):
        same(one([calc], ["from", "s", ["sum", column]]))
    rounded = ["div", ["from", "rows", ["sum", "dye_cost_cents"]], 7, "nearest"]
    assert same(one([], rounded)) == 5279


def test_every_plan_of_the_wrong_plan_set_lowers_to_the_same_figures() -> None:
    compared = 0
    for plan in wrong_plans():
        case = cases()[plan["key"]]
        r = RELEASES[case.release]
        cat = catalog(r)
        for side in ("right", "wrong"):
            sql = compile_plan(plan[side], cat).sql
            checked = check(lower(plan[side], cat), cat)
            for details, parents in [rows for rows, _ in truth(case)]:
                route = execute(sql, r, details, parents)
                found = meanings(checked, r, details, parents)
                assert {"sqlite", "evaluator"} <= set(found), (plan["key"], side)
                assert set(found.values()) == {route}, (plan["key"], side, found)
                compared += 1
    assert compared == 103 * 2 * 12  # every plan on the 12 populations of its question
