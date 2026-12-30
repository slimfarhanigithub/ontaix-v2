"""The route's default request, and three readings of algebra plans: a year written as its first or
last day, a shift of a day that no month-end rule can change, and the feedback for a join that
matches many rows on both sides.

Each reading that admits a plan comes with the neighbouring wrong plan it still refuses. Nothing
here calls a model.
"""

from __future__ import annotations

import json

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial import span_draft_prompt
from trial.related_data import bind
from trial.span_algebra_route import compile_algebra
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import uncovered
from trial.span_draft_path import CHOSEN, Path, read
from trial.span_draft_plan import PlanError

KILNS = ("Ember", "Flint", "Slate")
LOCKS = ("Anchor", "Beacon", "Capstan", "Davit")
FIRINGS = bind(
    EventRelease(
        table="memory.ops.portable_76_kiln_firings",
        revision="pottery-01",
        scope="approved-kilns",
        item="kiln firing",
        entity="studio lease",
        fields=(
            "firing_id",
            "studio_id",
            "firing_day",
            "firing_code",
            "piece_count",
            "glaze_cents",
            "potter_note",
            "kiln",
            "held_firing",
        ),
        states=(("Loaded", "L"), ("Fired", "F"), ("Cracked", "K"), ("Glazed", "G"), ("Unloaded", "U")),
        areas=KILNS,
        permitted_areas=KILNS,
        flag="held firing",
        definition="line",
    ),
    "portable_76_studio_leases",
    ("studio_id", "lease_day", "lease_cents", "district"),
    ("Alderton", "Beckford", "Calloway", "Dunsfold"),
    "leases-01",
)
PASSAGES = EventRelease(
    table="memory.ops.portable_75_lock_passages",
    revision="canal-01",
    scope="approved-locks",
    item="lock passage",
    entity="narrowboat",
    fields=(
        "passage_id",
        "narrowboat_id",
        "passage_day",
        "passage_code",
        "boater_count",
        "toll_cents",
        "lockkeeper_note",
        "canal_lock",
        "held_passage",
    ),
    states=(("Waiting", "W"), ("Entered", "E"), ("Cleared", "C"), ("Stranded", "S"), ("Turned back", "T")),
    areas=LOCKS,
    permitted_areas=LOCKS,
    flag="held passage",
    definition="marker",
)


def rules(plan: dict, question: str, release=FIRINGS) -> list[str]:
    compiled = compile_algebra(plan, catalog(release))
    return [w.split(":")[0] for w in uncovered(question, release, compiled.features)]


def test_a_route_built_without_a_request_drafts_under_the_algebra() -> None:
    route = Path(lambda body: None, CHOSEN, repair=True)
    assert route.naming == "algebra" and route.compiler is compile_algebra
    question = "How many Fired firings were there?"
    assert route.request(question, FIRINGS) == span_draft_prompt.draft(question, FIRINGS, naming="algebra")
    # The route's own plan language stays chosen by name.
    assert Path(lambda body: None, CHOSEN, naming="periods").request(question, FIRINGS) == (
        span_draft_prompt.draft(question, FIRINGS, naming="periods")
    )


LEADING = (
    "For each year from 2019 to 2026, the leading kiln is the kiln with the largest total number of pieces "
    "in Fired firings that year, negative piece counts counted as written. A kiln with no Fired firing in a "
    "year takes part with a total of 0, and when two or more kilns tie for the largest total, the one that "
    "comes first in the order Ember, Flint, Slate leads. Comparing each year from 2020 to 2026 with the year "
    "before it, in how many of those years is the leading kiln different from the leading kiln of the year "
    "before? The answer is a whole number from 0 to 7."
)


def _leading(first: str, last: str) -> dict:
    return {
        "steps": [
            {
                "name": "fired_totals",
                "from": "rows",
                "do": [
                    {
                        "filter": [
                            "and",
                            ["eq", "firing_code", "Fired"],
                            ["between", "firing_day", first, last],
                        ]
                    },
                    {"derive": {"year": ["year", "firing_day"]}},
                    {"group": ["year", "kiln"], "agg": {"pieces": ["sum", "piece_count"]}},
                ],
            },
            {
                "name": "year_kilns",
                "from": {"cross": [{"periods": "year", "from": first, "to": last}, {"list": "places"}]},
                "do": [
                    {
                        "join": {
                            "step": "fired_totals",
                            "kind": "left",
                            "on": [["year", "year"], ["kiln", "kiln"]],
                        }
                    },
                    {
                        "derive": {
                            "total": ["coalesce", "pieces", 0],
                            "tie_order": [
                                "if",
                                ["eq", "kiln", "Ember"],
                                0,
                                ["if", ["eq", "kiln", "Flint"], 1, 2],
                            ],
                        }
                    },
                    {
                        "window": {
                            "position": {
                                "fn": "row_number",
                                "per": ["year"],
                                "order": [["total", "desc"], ["tie_order", "asc"], ["kiln", "asc"]],
                            }
                        }
                    },
                    {"filter": ["eq", "position", 1]},
                ],
            },
            {
                "name": "changes",
                "from": "year_kilns",
                "do": [
                    {
                        "window": {
                            "previous_kiln": {
                                "fn": "lag",
                                "of": "kiln",
                                "per": [],
                                "order": [["year", "asc"], ["period", "asc"]],
                            }
                        }
                    },
                    {"filter": ["and", ["ge", "year", 2020], ["ne", "kiln", "previous_kiln"]]},
                    {"group": [], "agg": {"count": ["count"]}},
                ],
            },
        ],
        "answer": {"step": "changes", "column": "count"},
        "empty": 0,
    }


def test_the_first_and_last_day_of_a_named_year_are_that_year() -> None:
    assert "dated" not in rules(_leading("2019-01-01", "2026-12-31"), LEADING)
    # A day inside the year is a day the question does not give.
    assert "dated" in rules(_leading("2019-06-01", "2026-06-01"), LEADING)
    # The first day of a year the question does not name is no year of it.
    later = LEADING.replace("from 2019 to 2026", "from 2021 to 2026").replace(
        "from 2020 to 2026", "from 2022 to 2026"
    )
    assert "dated" in rules(_leading("2018-01-01", "2026-12-31"), later)


APRILS = (
    "For every Glazed firing at the Flint kiln, count how many 1 April dates fall strictly after the day its "
    "studio lease began and on or before the day of the firing, and add these counts up over all those "
    "firings. A firing on or before the day its lease began contributes 0, and if there is no Glazed firing "
    "at Flint the answer is 0."
)


def _aprils(first_april: list) -> dict:
    april = ["add_months", ["period_start", "firing_day", "year"], 3, "end"]
    return {
        "steps": [
            {
                "name": "glazed_flint",
                "from": "rows",
                "do": [
                    {"filter": ["and", ["eq", "firing_code", "Glazed"], ["eq", "kiln", "Flint"]]},
                    {"derive": {"first_april": first_april}},
                    {
                        "derive": {
                            "april_count": [
                                "if",
                                ["lt", "firing_day", "first_april"],
                                0,
                                [
                                    "add",
                                    ["sub", ["year", "firing_day"], ["year", "first_april"]],
                                    ["if", ["ge", "firing_day", april], 1, 0],
                                ],
                            ]
                        }
                    },
                ],
            },
            {
                "name": "total",
                "from": "glazed_flint",
                "do": [{"group": [], "agg": {"answer": ["sum", "april_count"]}}],
            },
        ],
        "answer": {"step": "total", "column": "answer"},
        "empty": 0,
    }


def test_a_shift_that_no_month_end_rule_changes_is_no_shift_the_question_must_settle() -> None:
    this_year = ["add_months", ["period_start", "lease_day", "year"], 3, "end"]
    next_year = ["add_months", ["period_start", ["add_months", "lease_day", 12, "end"], "year"], 3, "end"]
    right = _aprils(["if", ["lt", "lease_day", this_year], this_year, next_year])
    # The first day of a year moved by months is a first day of a month, and the lease day moved by
    # twelve months is read only through its year.
    assert "shifted" not in rules(right, APRILS)
    # A day of the lease moved by one month reaches a day the month may lack.
    wrong = _aprils(["if", ["lt", "lease_day", this_year], this_year, ["add_months", "lease_day", 1, "end"]])
    assert "shifted" in rules(wrong, APRILS)
    # Twelve months read as a day, not only through its year, may reach a day the month lacks.
    as_day = _aprils(["add_months", "lease_day", 12, "end"])
    assert "shifted" in rules(as_day, APRILS)


SHARED = {
    "steps": [
        {"name": "boat_locks", "from": "rows", "do": [{"distinct": ["narrowboat_id", "canal_lock"]}]},
        {
            "name": "shared",
            "from": "boat_locks",
            "do": [
                {
                    "join": {
                        "step": "boat_locks",
                        "kind": "inner",
                        "on": [["narrowboat_id", "narrowboat_id"]],
                        "where": ["lt", "canal_lock", ["their", "canal_lock"]],
                    }
                },
                {"group": [], "agg": {"common": ["count"]}},
            ],
        },
    ],
    "answer": {"step": "shared", "column": "common"},
    "empty": 0,
}


def test_a_join_that_matches_many_rows_on_both_sides_names_the_cross_of_a_step_with_itself() -> None:
    with pytest.raises(PlanError) as refused:
        compile_algebra(SHARED, catalog(PASSAGES))
    hint = '{"cross": [S, {"source": S, "suffix": "_b"}]}'
    assert "an inner or left join needs a step unique on its columns" in str(refused.value)
    assert hint in str(refused.value)
    found = read(json.dumps({"plan": SHARED}), PASSAGES, compiler=compile_algebra)
    assert found.kind == "invalid" and hint in found.reasons[0]
    # The words go to the repair turn only: the first request does not hold them.
    body = span_draft_prompt.draft("How many narrowboats passed two locks?", PASSAGES, naming="algebra")
    assert "keep the pairs that share it" not in json.dumps(body)
