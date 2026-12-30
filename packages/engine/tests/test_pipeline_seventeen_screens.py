"""The two screens a native statement of the thirteenth comparison meets: the screen of the drafting
route (`trial.span_draft_admission.screen`), which gates what the Trino target of the plan algebra
gives, and the admission screen of the comparison (`trial.pipeline_seven_admission.screen`), which
reads every statement of every configuration. Neither is changed here; every statement the target
gives must pass both.

The statements are those of the saved replies under "algebra" of the developer's question sets,
on their releases, and those of plans of the algebra on the three businesses of this study, written
by the native route of the harness."""

import json
from functools import cache

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from tests.test_span_algebra_screen import _drafted
from trial import pipeline_seven_admission, span_draft_admission
from trial.framework_compare import payload
from trial.pipeline_seventeen_fixtures import DOMAINS, binding
from trial.span_algebra import check
from trial.span_algebra_backend import trino_statement
from trial.span_algebra_route import text_fields
from trial.span_algebra_sql import PolicyRefused
from trial.span_draft_catalog import catalog
from trial.span_draft_path import CHOSEN
from trial.span_draft_path import Path as Route


@cache
def _saved() -> tuple[list[str], list[str], int]:
    """The keys of the saved plans whose statement the harness screen refuses, of those the route
    screen refuses, and the number of statements the target gives."""
    harness, route, given = [], [], 0
    for key, release, plan in _drafted():
        try:
            sql = trino_statement(check(plan, catalog(release), text_fields(release)), release)
        except PolicyRefused:
            continue
        given += 1
        if span_draft_admission.screen(sql, release) is not None:
            route.append(key)
        if pipeline_seven_admission.screen(sql, release) is not None:
            harness.append(key)
    return harness, route, given


def test_the_target_gives_statements_of_most_saved_plans():
    _, _, given = _saved()
    assert given >= 50


def test_every_statement_the_target_gives_passes_the_screen_of_the_route():
    _, route, _ = _saved()
    assert route == []


def test_every_statement_the_target_gives_passes_the_screen_of_the_comparison():
    harness, _, _ = _saved()
    assert harness == []


def _steps(*steps: dict, column: str = "n") -> dict:
    return {
        "plan": {"steps": list(steps), "answer": {"step": steps[-1]["name"], "column": column}, "empty": 0}
    }


def _shapes(domain: int) -> list[tuple[str, dict]]:
    """Questions of one business and plans of the algebra of several shapes that settle them."""
    release = binding(domain)
    event = release.detail if isinstance(release, RelatedRelease) else release
    code, quantity, amount, place = event.fields[3], event.fields[4], event.fields[5], event.fields[7]
    entity, day = event.fields[1], event.fields[2]
    state, other = event.states[0][0], event.states[1][0]
    first = event.permitted_areas[0]
    one = {"group": [], "agg": {"n": ["count"]}}
    return [
        (
            f"What is the total {quantity.replace('_', ' ')} of the rows with the status {state}?",
            _steps(
                {
                    "name": "s",
                    "from": "rows",
                    "do": [{"filter": ["eq", code, state]}, {"group": [], "agg": {"n": ["sum", quantity]}}],
                }
            ),
        ),
        (
            f"How many different {entity.replace('_id', '')}s have a row with the status {other} at {first}?",
            _steps(
                {
                    "name": "s",
                    "from": "rows",
                    "do": [
                        {"filter": ["and", ["eq", code, other], ["eq", place, first]]},
                        {"group": [], "agg": {"n": ["count_distinct", entity]}},
                    ],
                }
            ),
        ),
        (
            f"How many rows of 2024 with the status {state} have an amount in cents above the average amount "
            f"of all rows of 2024 with that status?",
            _steps(
                {
                    "name": "a",
                    "from": "rows",
                    "do": [
                        {"filter": ["and", ["eq", code, state], ["eq", ["year", day], 2024]]},
                        {"group": [], "agg": {"m": ["avg", amount]}},
                    ],
                },
                {
                    "name": "s",
                    "from": "rows",
                    "do": [
                        {"filter": ["and", ["eq", code, state], ["eq", ["year", day], 2024]]},
                        {"join": {"step": "a", "kind": "inner", "on": []}},
                        {"filter": ["gt", amount, "m"]},
                        one,
                    ],
                },
            ),
        ),
        (
            f"How many rows with the status {state} come within 7 days after an earlier row of the same "
            f"{entity.replace('_id', '')}?",
            _steps(
                {
                    "name": "s",
                    "from": "rows",
                    "do": [
                        {
                            "window": {
                                "before": {
                                    "fn": "lag",
                                    "of": day,
                                    "per": [entity],
                                    "order": [[day, "asc"], [event.fields[0], "asc"]],
                                }
                            }
                        },
                        {"filter": ["and", ["eq", code, state], ["not", ["is_undefined", "before"]]]},
                        {"filter": ["le", ["days_between", "before", day], 7]},
                        one,
                    ],
                }
            ),
        ),
    ]


@pytest.mark.parametrize("domain", DOMAINS)
def test_every_statement_of_the_native_route_on_this_bank_passes_the_screen_of_the_comparison(domain):
    route = Route(lambda request: payload('{"same": true}'), CHOSEN, repair=True)
    written = 0
    for question, plan in _shapes(domain):
        found = route.outcome(question, payload(json.dumps(plan)), binding(domain))
        assert found.kind in ("sql", "cannot", "refused"), (question, found.kind, found.reasons)
        if found.kind != "sql":
            continue
        written += 1
        assert found.compiled is not None
        assert span_draft_admission.screen(found.compiled.sql, binding(domain)) is None, question
        assert pipeline_seven_admission.screen(found.compiled.sql, binding(domain)) is None, question
    assert written >= 2
