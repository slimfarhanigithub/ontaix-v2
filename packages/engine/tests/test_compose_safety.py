"""Safety regressions from the archive preflight and an independent semantic review.

No monkeypatch, model, database, case index or holdout text. Questions are
invented for QA over the synthetic release bindings.
"""

import pytest

from trial import compose_path, compose_scope, frame_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def _label(r, unit: str) -> str:
    return next(k for k, v in frame_path.labels(r).items() if v == unit)


def _reply(r, unit: str, per="none", total="none", **mentions) -> dict:
    choice: dict[str, object] = dict(result=_label(r, unit), per=per, total=total, pick="none")
    if mentions:
        choice["mentions"] = mentions
    return payload(compact(dict(compose=choice)))


def _blocked(found):
    assert found.kind == "blocked" and found.attempted and found.sql is None, found


# A coordinated grouping or a question quantifier is never a place name


@pytest.mark.parametrize(
    "d,q",
    [
        (51, "How many Tinted treatments were recorded separately for each batch and dye house?"),
        (51, "How many Tinted treatments were there for every fabric batch and dye house?"),
        (
            52,
            "At how many workshops did more distinct work orders have a Started operation "
            "than a Cancelled operation?",
        ),
        (53, "In how many networks did Drift checks occur?"),
        (53, "In what network did the most Drift checks occur?"),
    ],
)
def test_grouping_and_quantifiers_are_not_places(d, q):
    r = binding(d)
    assert compose_scope.foreign_place(q, r) is None
    assert compose_path.route(q, r) != "outside"


@pytest.mark.parametrize(
    "d,q,name",
    [
        (51, "How many Tinted treatments happened at woad dye house?", "woad"),
        (52, "How many Started operations happened at gasket workshop?", "gasket"),
        (
            52,
            "How many operations at Spindle workshop were for work orders in foothills service region?",
            "foothills",
        ),
        (53, "How many Passed checks were recorded in the mesa network?", "mesa"),
        (51, "How many Tinted treatments were recorded for each batch and woad dye house?", "woad"),
    ],
)
def test_lowercase_unreleased_places_stay_outside(d, q, name):
    r = binding(d)
    assert compose_scope.foreign_place(q, r) == name
    assert compose_path.route(q, r) == "outside"


# Qualifiers after the counted noun never filter an all-event total


@pytest.mark.parametrize(
    "q,value",
    [
        (
            "For fabric batches that logged at least 2 treatments that were Tinted, "
            "sum the dye cost across all their treatments.",
            ["eq", "status", ["state", "T"]],
        ),
        (
            "For fabric batches that logged at least 2 treatments at Lichen, "
            "sum the dye cost across all their treatments.",
            ["eq", "area", ["place", "Lichen"]],
        ),
    ],
)
def test_after_noun_qualifier_qualifies_the_group_only(q, value):
    r = binding(51)
    roles = dict(m1="group threshold")
    _blocked(compose_path.decide(q, _reply(r, "cents", "entity", "events", **roles, m2="keep only"), r))
    reply = _reply(r, "cents", "entity", "events", **roles, m2="group test")
    found = compose_path.decide(q, reply, r)
    assert found.kind == "sql" and found.sql, found
    chosen = compose_path.program(q, reply, r)
    assert chosen is not None
    assert chosen["typed"] == dict(
        steps=[
            ["group", ["entity"], {"v1": ["count_if", value], "v2": ["sum", "cents"]}],
            ["filter", ["ge", "v1", 2]],
        ],
        result=["sum", "v2"],
    )


# "only" over a history is a universal test, which a filter cannot express


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations have only ever recorded Drift checks?",
        "How many weather stations recorded checks only at Ridge?",
    ],
)
def test_only_over_a_history_is_refused(q):
    r = binding(53)
    _blocked(compose_path.decide(q, _reply(r, "entities", m1="keep only"), r))
