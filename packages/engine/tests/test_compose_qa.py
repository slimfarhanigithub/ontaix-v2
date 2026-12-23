"""QA regressions for the compose path on the actual route.

No monkeypatch, model, database, case index or holdout text. The questions
are invented for QA over the synthetic release bindings. Decision tests call
the public decide(). Coverage tests call the assembler directly so that they
do not depend on whether an older reader also recognizes the wording.
"""

import pytest

from trial import compose_mentions, compose_path, compose_program, compose_scope, frame_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact

DRIFT = ["eq", "status", ["state", "D"]]
LEAK = ["eq", "status", ["state", "W"]]
RIDGE = ["eq", "area", ["place", "Ridge"]]
TINTED = ["eq", "status", ["state", "T"]]


def _label(r, unit: str) -> str:
    return next(k for k, v in frame_path.labels(r).items() if v == unit)


def _choice(r, unit: str, per="none", total="none", pick="none", **mentions) -> dict[str, object]:
    choice: dict[str, object] = dict(result=_label(r, unit), per=per, total=total, pick=pick)
    if mentions:
        choice["mentions"] = mentions
    return choice


def _reply(r, unit: str, per="none", total="none", pick="none", **mentions) -> dict:
    return payload(compact(dict(compose=_choice(r, unit, per, total, pick, **mentions))))


def _missing(name: str) -> dict:
    return payload(compact(dict(missing=name)))


def _refused(found):
    assert found.kind == "blocked" and not found.attempted, found
    assert found.sql is None and not found.missing


def _blocked(found):
    assert found.kind == "blocked" and found.attempted and found.sql is None, found


# Missing facts and scope


def test_purpose_clause_is_not_a_missing_fact():
    r = binding(53)
    q = "For our corrosion survey, how many distinct weather stations recorded Drift at Ridge?"
    for name in ("corrosion", "corrosion survey"):
        assert compose_scope.framing(q, name)
        _refused(compose_path.decide(q, _missing(name), r))


def test_genuine_unlisted_dependency_remains_a_gap():
    r = binding(53)
    q = "How many Drift checks at Ridge were caused by sensor corrosion?"
    assert not compose_scope.framing(q, "sensor corrosion")
    found = compose_path.decide(q, _missing("sensor corrosion"), r)
    assert found.kind == "gap" and found.missing == ("sensor corrosion",) and found.sql is None


@pytest.mark.parametrize(
    "d,q,name",
    [
        (53, "How many Passed checks were recorded in the Mesa network?", "Mesa"),
        (53, "How many Passed checks were recorded in network Mesa?", "Mesa"),
        (53, "How many Passed checks were recorded in the Mesa network name?", "Mesa"),
        (53, "How many Passed checks were recorded at the North Ridge network?", "North Ridge"),
        (52, "How many Completed operations were for work orders in the Foothills region?", "Foothills"),
        (52, "How many Completed operations took place at the Gasket workshop?", "Gasket"),
    ],
)
def test_unreleased_place_is_outside_without_a_gap_or_a_fallback(d, q, name):
    r = binding(d)
    assert compose_scope.foreign_place(q, r) == name
    assert compose_path.route(q, r) == "outside"
    with pytest.raises(ValueError):
        compose_path.request(q, r)
    for reply in (_missing(name), _missing(""), _reply(r, "rows")):
        _refused(compose_path.decide(q, reply, r))
    assert compose_path.program(q, _missing(name), r) is None


@pytest.mark.parametrize(
    "d,q,places",
    [
        (
            52,
            "How many Completed operations were for work orders in the Iron Valley region?",
            {"Iron Valley"},
        ),
        (53, "How many Passed checks were recorded in the Ridge network?", {"Ridge"}),
        (51, "How many Tinted treatments were made at the Lichen dye house?", {"Lichen"}),
    ],
)
def test_released_places_including_multiword_remain_available(d, q, places):
    r = binding(d)
    assert compose_scope.foreign_place(q, r) is None
    assert compose_path.route(q, r) != "outside"
    g = compose_mentions.ground(q, r)
    assert {m.value for m in g.mentions if m.kind in ("area", "region")} == places


# Ordering


def test_earliest_event_cannot_be_dropped_and_tests_after_ranking():
    r = binding(52)
    q = "How many work orders had their earliest maintenance operation at Pulley?"
    assert compose_path.route(q, r) == "compose"
    for pick in ("none", "first event"):
        found = compose_path.decide(q, _reply(r, "entities", pick=pick, m1="keep only"), r)
        assert found.kind == "invalid" and found.sql is None
    reply = _reply(r, "entities", pick="first day", m1="keep only")
    found = compose_path.decide(q, reply, r)
    assert found.kind == "sql" and found.sql, found
    chosen = compose_path.program(q, reply, r)
    assert chosen is not None
    pulley = ["eq", "area", ["place", "Pulley"]]
    assert chosen["typed"] == dict(
        steps=[
            ["window", ["entity"], {"v0": ["min", "day"]}],
            ["filter", ["and", ["eq", "day", "v0"], pulley]],
        ],
        result=["distinct", "entity"],
        grain="detail",
    )


# Boolean structure


@pytest.mark.parametrize(
    "d,q,unit,n",
    [
        (53, "How many instrument checks were Drift at Ridge or Leak at Dune?", "rows", 4),
        (53, "How many checks had Drift or occurred at Ridge?", "rows", 2),
        (53, "How many weather stations had a Drift check and a Leak check?", "entities", 2),
    ],
)
def test_boolean_structure_is_never_rewritten(d, q, unit, n):
    r = binding(d)
    reply = _reply(r, unit, **{f"m{i}": "keep only" for i in range(1, n + 1)})
    _blocked(compose_path.decide(q, reply, r))


def test_alternatives_of_one_kind_stay_alternatives():
    r = binding(53)
    g = compose_mentions.ground("How many checks had Drift or Leak at Ridge?", r)
    choice = _choice(r, "rows", m1="keep only", m2="keep only", m3="keep only")
    chosen = compose_program.assemble(g, choice, r)
    assert chosen["typed"] == dict(steps=[["filter", ["and", ["or", DRIFT, LEAK], RIDGE]]], result=["count"])


# Qualification versus reported events


def test_qualifying_values_do_not_filter_the_reported_total():
    r = binding(51)
    q = (
        "For fabric batches that logged at least 2 Tinted treatments, "
        "sum the dye cost across all their treatments."
    )
    narrowed = _reply(r, "cents", "entity", "events", m1="group threshold", m2="keep only")
    _blocked(compose_path.decide(q, narrowed, r))
    reply = _reply(r, "cents", "entity", "events", m1="group threshold", m2="group test")
    found = compose_path.decide(q, reply, r)
    assert found.kind == "sql" and found.sql, found
    chosen = compose_path.program(q, reply, r)
    assert chosen is not None
    assert chosen["typed"] == dict(
        steps=[
            ["group", ["entity"], {"v1": ["count_if", TINTED], "v2": ["sum", "cents"]}],
            ["filter", ["ge", "v1", 2]],
        ],
        result=["sum", "v2"],
    )


# Coverage


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations had at least 3 Drift checks on one calendar day?",
        "How many weather stations had at least three Drift checks on the same day?",
    ],
)
def test_threshold_within_one_calendar_day(q):
    r = binding(53)
    g = compose_mentions.ground(q, r)
    assert g.daily
    assert "entity day" in compose_program.menu(g, r)["per"]
    roles = dict(m1="group threshold", m2="group test")
    chosen = compose_program.assemble(g, _choice(r, "entities", "entity day", "events", **roles), r)
    assert chosen["typed"] == dict(
        steps=[["group", ["entity", "day"], {"v1": ["count_if", DRIFT]}], ["filter", ["ge", "v1", 3]]],
        result=["distinct", "entity"],
    )
    # The per-day scope cannot be dropped.
    with pytest.raises(ValueError):
        compose_program.assemble(g, _choice(r, "entities", "entity", "events", **roles), r)


def test_natural_modifiers_of_a_released_total():
    r = binding(51)
    g = compose_mentions.ground("What is the grand total dye cost of Tinted treatments?", r)
    chosen = compose_program.assemble(g, _choice(r, "cents", m1="keep only"), r)
    assert chosen["typed"] == dict(steps=[["filter", TINTED]], result=["sum", "cents"])
