"""A pick of the members with the most matching records, in a question that does not say whether
a member without one takes part: the rule `groups` stops refusing only where the answer is proven
the same in both readings, and each proof is checked on generated populations against the plan of
the other reading, written out with every listed member made 0. Every neighbour the proof does not
cover is still refused, and has a population on which the two readings differ. Nothing here calls
a model.
"""

from __future__ import annotations

import random

import pytest

from tests.test_span_draft_plan import TEXTILE
from trial.span_algebra import check
from trial.span_algebra_backend import BACKENDS, figure
from trial.span_algebra_route import compile_algebra, text_fields
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import uncovered

BLEACHED = ["eq", "process_code", "B"]
QUESTION = (
    "Take the dye house with the most Bleached treatments. What is the total dye cost of its "
    "Bleached treatments?"
)
HOUSES = ("Amber", "Madder", "Lichen", "Flax")
EVALUATOR = next(b for b in BACKENDS if b.name == "evaluator")


def plan_of(steps: list, column: str = "n", empty: int = 0) -> dict:
    return {"steps": steps, "answer": {"step": steps[-1]["name"], "column": column}, "empty": empty}


def step(name: str, source: object, *ops: dict) -> dict:
    return {"name": name, "from": source, "do": list(ops)}


def counts(lead: list | None = None) -> dict:
    """Bleached treatments per house that has one."""
    return step("g", "rows", {"filter": BLEACHED}, {"group": ["dye_house"], "agg": {"c": lead or ["count"]}})


def every(lead: list | None = None) -> list[dict]:
    """The same values for every listed house, 0 for one without a Bleached treatment."""
    return [
        step("g0", "rows", {"filter": BLEACHED}, {"group": ["dye_house"], "agg": {"c0": lead or ["count"]}}),
        step(
            "g",
            {"list": "places"},
            {"join": {"step": "g0", "kind": "left", "on": [["dye_house", "dye_house"]]}},
            {"derive": {"c": ["coalesce", "c0", 0]}},
        ),
    ]


def largest(base: list[dict], tail: list[dict]) -> dict:
    return plan_of(
        [
            *base,
            step("m", "g", {"group": [], "agg": {"top": ["max", "c"]}}),
            step(
                "t", "g", {"join": {"step": "m", "kind": "inner", "on": []}}, {"filter": ["eq", "c", "top"]}
            ),
            *tail,
        ]
    )


def first(base: list[dict], tail: list[dict], take: int = 1) -> dict:
    order = {"order": [["c", "desc"], ["dye_house", "asc"]], "take": take}
    return plan_of([*base, step("t", "g", order), *tail])


def cost(*ops: dict) -> list[dict]:
    """The dye cost of the picked houses' treatments the ops keep."""
    return [
        step(
            "a",
            "rows",
            *ops,
            {"join": {"step": "t", "kind": "semi", "on": [["dye_house", "dye_house"]]}},
            {"group": [], "agg": {"n": ["sum", "dye_cost_cents"]}},
        )
    ]


KEPT = cost({"filter": BLEACHED})
EVERY_ROW = cost()

# (the plan, the plan of the other reading): each proven the same in both readings.
PROVEN = {
    "the houses with the largest count, then the cost of their counted rows": (
        largest([counts()], KEPT),
        largest(every(), KEPT),
    ),
    "the first house by its count, then the cost of its counted rows": (
        first([counts()], KEPT),
        first(every(), KEPT),
    ),
    "the first house by its count, then the cost of its counted rows of one year": (
        first([counts()], cost({"filter": ["and", BLEACHED, ["eq", ["year", "treatment_day"], 2025]]})),
        first(every(), cost({"filter": ["and", BLEACHED, ["eq", ["year", "treatment_day"], 2025]]})),
    ),
}

# Neighbours the proof does not cover: each still refused.
REFUSED = {
    # With no Bleached treatment, the other reading picks a listed house and costs all its rows.
    "the cost of every row of the picked house": (first([counts()], EVERY_ROW), first(every(), EVERY_ROW)),
    "the cost of every row of the houses with the largest count": (
        largest([counts()], EVERY_ROW),
        largest(every(), EVERY_ROW),
    ),
    # A sum can be 0 or below for a house that has rows, and tie with or fall below a house without.
    "a pick by a sum": (
        first([counts(["sum", "dye_cost_cents"])], KEPT),
        first(every(["sum", "dye_cost_cents"]), KEPT),
    ),
    # Two picked houses: where only one has a row, the other reading adds a house without one.
    "the first two houses": (first([counts()], EVERY_ROW, take=2), first(every(), EVERY_ROW, take=2)),
}


def _treatment(n: int, house: str, code: str, cents: int, day: str = "2025-03-04") -> dict:
    return dict(entity=n % 5, day=day, status=code, units=10, cents=cents, note=None, area=house, flag=False)


def populations() -> list[list[dict]]:
    """No row at all; rows none of which is Bleached; Bleached rows at one house only; ties at the
    top; and generated rows over the listed houses, with costs at, below and above 0."""
    found: list[list[dict]] = [
        [],
        [_treatment(1, "Amber", "T", 400), _treatment(2, "Madder", "T", 900)],
        [_treatment(1, "Amber", "B", 400), _treatment(2, "Amber", "B", 0), _treatment(3, "Madder", "T", 700)],
        [_treatment(1, "Amber", "B", 400), _treatment(2, "Madder", "B", 300), _treatment(3, "Flax", "T", 5)],
        [_treatment(1, "Lichen", "B", -200), _treatment(2, "Lichen", "T", 650)],
    ]
    for seed in range(60):
        rng = random.Random(seed)
        found.append(
            [
                _treatment(
                    n,
                    rng.choice(HOUSES[: rng.randint(1, 4)]),
                    rng.choice("BBTR"),
                    rng.randint(-300, 900),
                    rng.choice(("2024-11-30", "2025-03-04", "2025-12-31")),
                )
                for n in range(rng.randint(0, 9))
            ]
        )
    return found


def _figures(plan: dict) -> list[object]:
    checked = check(plan, catalog(TEXTILE), text_fields(TEXTILE))
    return [figure(checked, EVALUATOR, TEXTILE, details, None) for details in populations()]


def _groups(plan: dict) -> list[str]:
    compiled = compile_algebra(plan, catalog(TEXTILE))
    return [w for w in uncovered(QUESTION, TEXTILE, compiled.features) if w.startswith("groups")]


@pytest.mark.parametrize("name", list(PROVEN))
def test_a_pick_proven_the_same_in_both_readings_is_not_refused_and_is_the_same(name: str) -> None:
    plan, other = PROVEN[name]
    assert _groups(plan) == []
    assert _figures(plan) == _figures(other)


@pytest.mark.parametrize("name", list(REFUSED))
def test_a_pick_the_proof_does_not_cover_is_refused_and_the_readings_differ(name: str) -> None:
    plan, other = REFUSED[name]
    assert _groups(plan) != []
    assert _figures(plan) != _figures(other)
