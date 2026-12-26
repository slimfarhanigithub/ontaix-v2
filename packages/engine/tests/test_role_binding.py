"""Offline tests of the exact-name adapter around the existing strict readers."""

import copy

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial.field_groups import grouped
from trial.field_interval import interval
from trial.field_predicates import predicate
from trial.related_data import bind
from trial.role_binding import resolve, validate_filters

EVENTS = EventRelease(
    table="memory.ops.actions",
    revision="1",
    scope="local",
    item="action",
    entity="case",
    fields=(
        "action_key",
        "case_key",
        "logged_on",
        "action_code",
        "box_count",
        "fee_total",
        "agent_note",
        "depot",
        "marked",
    ),
    states=(("New", "N"), ("Unpacked", "U")),
    areas=("North", "South", "fee_total", "Bob's depot", "Outside"),
    permitted_areas=("North", "South", "fee_total", "Bob's depot"),
    flag="marked",
    definition="marker",
)
LINK = bind(
    EVENTS,
    "cases",
    ("case_key", "created_on", "approved_fee", "territory"),
    ("High", "Low"),
    "1",
)


def test_replace_only_complete_identifiers_and_keep_literals_and_source_syntax():
    source = "depot IN ('fee_total', 'Bob''s depot') AND\n (fee_total != +23 AND NOT marked)"
    expected = "area IN ('fee_total', 'Bob''s depot') AND\n (cents != +23 AND NOT flag)"
    assert resolve("", EVENTS) == ""
    assert resolve(source, EVENTS) == expected
    assert resolve(expected, EVENTS) == expected
    assert predicate(resolve(source, EVENTS), EVENTS) == predicate(expected, EVENTS)
    assert resolve("created_on", LINK) == "opened"
    assert resolve("approved_fee > 1 AND logged_on = created_on", LINK) == "budget > 1 AND day = opened"


@pytest.mark.parametrize(
    "text",
    [
        "depot_extra",
        "DEPOT",
        "city.depot",
        '"depot"',
        "fee_total AS money",
        "fee_total AS",
        "fee_total /* ignored */",
        "--comment\nmarked",
        "marked;",
        "marked OR",
        "fee_total > + +2",
        "COUNT(DISTINCT , depot) > 2",
        "SUM(fee_total,) > 0",
        "marked AND (SELECT marked)",
        "depot IN (SELECT depot FROM actions)",
        "marked\x00",
        "(" * 25 + "marked" + ")" * 25,
        "marked " * 700,
        "created_on",
        "budget",
        " ",
        None,
        1,
    ],
)
def test_decline_unknown_qualified_quoted_or_malformed_input(text):
    with pytest.raises(ValueError):
        resolve(text, EVENTS)


def test_refuse_shared_names_and_collisions_with_logical_fields():
    with pytest.raises(ValueError):
        resolve("case_key", LINK)
    fields = (*EVENTS.fields[:4], "cents", *EVENTS.fields[5:])
    ambiguous = EVENTS.model_copy(update={"fields": fields})
    for text in ("cents", "CENTS"):
        with pytest.raises(ValueError):
            resolve(text, ambiguous)
    assert resolve("case_key", EVENTS) == "entity"
    assert resolve("entity", LINK) == "entity"


@pytest.mark.parametrize(
    "source",
    [
        "depot='Outside'",
        "action_code='X'",
        "approved_fee>0 OR marked",
        "NOT approved_fee > 2",
        "logged_on=logged_on",
        "created_on<1",
        "marked AND box_count=fee_total",
    ],
)
def test_strict_predicate_contract_survives_resolution(source):
    with pytest.raises(ValueError):
        predicate(resolve(source, LINK), LINK)


def rows(text):
    return {"grain": "detail", "steps": predicate(resolve(text, LINK), LINK), "result": ["count"]}


@pytest.mark.parametrize(
    "source",
    [
        "(depot='North' OR depot='South') AND fee_total>0",
        "territory IN ('High','Low') AND action_code NOT IN ('N','U')",
        "approved_fee>0 AND (action_code='N' OR action_code='U') AND logged_on>=created_on",
        "box_count=7 OR units=8",
        "agent_note IS NOT NULL AND NOT marked",
    ],
)
def test_disjunction_is_local_to_one_dimension(source):
    plan = rows(source)
    original = copy.deepcopy(plan)
    assert validate_filters(plan, LINK) is None
    assert plan == original


@pytest.mark.parametrize(
    "source",
    [
        "depot='North' OR depot='South' AND fee_total>0",
        "marked AND (depot='North' OR territory='High')",
        "action_code='N' OR (logged_on=created_on AND action_code='U')",
        "logged_on>=created_on OR logged_on<=created_on",
        "NOT (depot='North' AND fee_total<=0)",
        "depot<>'North' OR depot<>'South'",
        "box_count>0 OR marked",
    ],
)
def test_global_or_cannot_weaken_an_independent_filter(source):
    plan = rows(source)
    with pytest.raises(ValueError):
        validate_filters(plan, LINK)


def test_budget_must_not_appear_as_an_alternative_even_in_prebuilt_ir():
    plan = {"steps": [["filter", ["or", ["gt", "budget", 10], ["lt", "budget", 20]]]]}
    with pytest.raises(ValueError):
        validate_filters(plan, LINK)


@pytest.mark.parametrize("name", ["opened", "budget", "v0"])
def test_unrelated_window_does_not_authorize_an_or_branch(name):
    steps = [
        ["window", ["entity"], {name: ["min", "day"]}],
        ["filter", ["or", ["null", name], ["le", "day", name]]],
    ]
    with pytest.raises(ValueError):
        validate_filters({"steps": steps}, LINK)


def test_conditions_nested_in_having_and_parent_rollup_are_checked():
    having = "COUNT(DISTINCT IF(action_code='N' OR action_code='U', depot, NULL)) > 1"
    plan = grouped(LINK, "entity", resolve(having, LINK), [])
    validate_filters(plan, LINK)
    escape = "depot='North' OR depot='South' AND fee_total>0"
    for having in (f"COUNT_IF({escape}) = 0", f"SUM(IF({escape}, box_count, 0)) > 0"):
        plan = grouped(LINK, "entity", resolve(having, LINK), [])
        with pytest.raises(ValueError):
            validate_filters(plan, LINK)


def test_validate_interval_predicates_but_keep_compiler_generated_exclusion_windows():
    spec = dict(
        report="rows",
        which="first",
        lower="-2",
        upper="3",
        scope=resolve("approved_fee>1 AND territory='High'", LINK),
        anchor=resolve("created_on", LINK),
        target=resolve("action_code='N' OR action_code='U'", LINK),
        exclude=resolve("marked", LINK),
    )
    validate_filters(interval(LINK, spec), LINK)
    validate_filters(interval(LINK, spec | {"anchor": "status='N'"}), LINK)
    escape = resolve("depot='North' OR depot='South' AND fee_total>0", LINK)
    for field in ("scope", "target", "anchor", "exclude"):
        plan = interval(LINK, spec | {field: escape})
        with pytest.raises(ValueError):
            validate_filters(plan, LINK)
