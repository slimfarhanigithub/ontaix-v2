"""Calendar role validation uses only the linked event vocabulary."""

from itertools import permutations

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.field_interval import interval
from trial.portable_fixtures import binding
from trial.relation_terms import link
from trial.role_interval import validate

PAIRED = binding(52)
assert isinstance(PAIRED, RelatedRelease)
EVENTS = PAIRED.detail
CODES = [code for _, code in EVENTS.states]
A, B, C, D, E = [f"status = '{code}'" for code in CODES]
CHOICE = f"status IN ('{CODES[3]}', '{CODES[1]}')"
SPEC = dict(report="entities", scope="", target=B, anchor=A, which="first", lower="1", upper="5", exclude="")
QUESTION = "how many @entity had a @s1 @event within 5 days after their first @s0 @event"
WINDOW = QUESTION + " , with no @s2 @event strictly between those dates ?"
SHARED = (
    "use only @event on or after each @entity @opened . how many @entity had @s1 or @s3 @event "
    "within 5 days before their last @s0 @event , without a @s2 @event on an intervening day ?"
)
BACK = dict(SPEC, scope="day >= opened", target=CHOICE, which="last", lower="-5", upper="-1", exclude=C)


def accepted(text, spec, release: Release = PAIRED):
    before = spec.copy()
    assert validate(text, spec, release) is None
    assert before == spec
    interval(release, spec)


def refused(text, spec, release: Release = PAIRED):
    with pytest.raises(ValueError):
        validate(text, spec, release)


def test_linked_antecedent_is_local_and_controls_the_extreme():
    event, entity = EVENTS.item, EVENTS.entity
    anchor, target = (label for label, _ in EVENTS.states[:2])
    q = (
        f"Find each {entity}'s earliest {anchor} {event}. "
        f"Count {entity}s with at least one {target} {event} between 2 and 6 days after that day."
    )
    text = link(q, PAIRED)
    spec = dict(SPEC, lower="2", upper="6")
    accepted(text, spec)
    refused(text, dict(spec, which="last"))
    refused(text, dict(spec, lower="-6", upper="-2"))
    refused(text.replace("each @entity", "the"), spec)


@pytest.mark.parametrize(
    ("phrase", "lo", "hi"),
    [
        ("after", "1", ""),
        ("strictly before", "", "-1"),
        ("on or after", "0", ""),
        ("on or before", "", "0"),
        ("on the same calendar date as", "0", "0"),
        ("within 5 days after", "1", "5"),
        ("at most 5 days before", "-5", "-1"),
        ("more than 5 days before", "", "-6"),
        ("at least 5 days before", "", "-5"),
        ("less than 5 days after", "1", "4"),
        ("fewer than 5 days before", "-4", "-1"),
        ("exactly 5 days before", "-5", "-5"),
        ("between 2 and 6 calendar days before", "-6", "-2"),
        ("2 through 6 days inclusive after", "2", "6"),
        ("strictly between 2 and 6 days after", "3", "5"),
        ("at least 2 days but no more than 6 days after", "2", "6"),
        ("within the first 6 days after", "1", "6"),
    ],
)
def test_signed_endpoint_order_and_strictness(phrase, lo, hi):
    text = f"count @s1 @event {phrase} each @entity latest @s0 @event ?"
    spec = dict(SPEC, report="rows", which="last", lower=lo, upper=hi)
    accepted(text, spec, EVENTS)
    for key in ("lower", "upper"):
        refused(text, spec | {key: str(int(spec[key] or 0) + 1)}, EVENTS)
    refused(text.replace("each @entity", "the"), spec, EVENTS)


def test_all_three_statuses_are_bound_by_role():
    for anchor, target, exclude in permutations([A, B, C]):
        spec = dict(SPEC, anchor=anchor, target=target, exclude=exclude)
        if (anchor, target, exclude) == (A, B, C):
            accepted(WINDOW, spec)
        else:
            refused(WINDOW, spec)
    for role, value in (("exclude", ""), ("target", CHOICE), ("anchor", A + " OR " + B)):
        refused(WINDOW, dict(SPEC, exclude=C) | {role: value})
    refused(QUESTION, dict(SPEC, exclude=C))
    refused(WINDOW, dict(SPEC, exclude=C.replace("=", "<>")))


def test_cutoff_applies_before_both_extremum_and_exclusion():
    accepted(SHARED, BACK)
    accepted(SHARED, dict(BACK, target=f"({B} OR {D})", scope="opened <= day"))
    for change in (
        dict(scope=""),
        dict(scope="day > opened"),
        dict(scope="opened >= day"),
        dict(scope="", anchor=A + " AND day >= opened"),
        dict(scope="", target=f"({B} OR {D}) AND day >= opened"),
        dict(target=B),
        dict(target=B + " AND " + D),
        dict(target=B + " OR " + C, exclude=D),
        dict(target=B + " OR " + A, anchor=D),
        dict(exclude=C + " OR " + D),
        dict(exclude=C + " AND units > 0"),
        dict(which="first"),
    ):
        refused(SHARED, BACK | change)


def test_opening_cutoff_cannot_move_across_the_anchor_selection():
    ask = (
        "how many @entity had @s1 or @s3 @event on or after their @opened "
        "but strictly before their first @s0 @event day ?"
    )
    tail = " ignore @event before the @opened when finding that earliest @s0 @event ."
    spec = dict(SPEC, lower="", upper="-1", target=CHOICE, scope="day >= opened")
    target_only = dict(spec, scope="", target=f"({B} OR {D}) AND day >= opened")
    accepted(ask + tail, spec)
    accepted(ask, target_only)
    refused(ask, spec)
    refused(ask + tail, target_only)
    refused(ask + tail.replace("@s0", "@s1"), spec)
    refused(ask + tail.replace("earliest", "last"), spec)
    refused(ask + tail.replace("before", "on or before"), spec)


def test_anchor_only_opening_precondition_must_not_remove_earlier_targets():
    q = "find each @entity first @s0 @event on or after its @opened . count @s1 @event within 5 days"
    first = dict(SPEC, report="rows", anchor=A + " AND day >= opened")
    accepted(q + " after that date .", first)
    accepted(q + " before that date .", dict(first, lower="-5", upper="-1"))
    refused(q + " after that date .", dict(first, anchor=A))
    refused(q + " before that date .", dict(first, anchor=A, scope="day >= opened", lower="-5", upper="-1"))


def test_parent_anchor_is_distinct_from_shared_opening_cutoff():
    text = "sum @units from @s1 @event within 5 days after each @entity @opened ."
    spec = dict(SPEC, report="units", anchor="opened")
    accepted(text, spec)
    refused(text, spec, EVENTS)
    refused(text, dict(spec, anchor=A))
    refused(text, dict(spec, lower="0"))


def test_fronted_constraint_keeps_the_same_owner_and_endpoints():
    text = (
        "between 2 and 6 days before each @entity latest @s0 @event , "
        "how many @s1 @event occurred , with no @s2 @event strictly between those dates ?"
    )
    spec = dict(SPEC, report="rows", lower="-6", upper="-2", which="last", exclude=C)
    accepted(text, spec)
    refused(text, dict(spec, lower="2", upper="6"))
    refused(text.replace("each @entity", "the"), spec)
    refused(text.replace("occurred", "occurred within 5 days after each @entity first @s0 @event"), spec)


@pytest.mark.parametrize(
    ("reference", "lo", "hi"),
    [
        ("5 days later", "5", "5"),
        ("2 to 5 days earlier", "-5", "-2"),
        ("within 5 days after that day", "1", "5"),
        ("on a later day than that date", "1", ""),
        ("on an earlier calendar date than that day", "", "-1"),
        ("between 2 and 6 days exclusive before that day", "-5", "-3"),
    ],
)
def test_same_antecedent_accepts_day_references_without_changing_direction(reference, lo, hi):
    head = "for each @entity , find the first @s0 @event . count @entity that recorded @s1 @event "
    spec = dict(SPEC, lower=lo, upper=hi)
    accepted(head + reference, spec)
    refused(head.removeprefix("for each @entity , ") + reference, spec)
    refused(head + reference + " or on the same day", spec)


def test_alternative_event_phrasing_keeps_each_status_in_its_own_role():
    text = (
        "how many @entity had either a @s1 @event or a @s3 @event within 5 days after their "
        "first @s0 @event ? there was no @s2 @event on any intervening day ."
    )
    spec = dict(SPEC, target=CHOICE, exclude=C)
    accepted(text, spec)
    refused(text, dict(spec, target=B))
    refused(text, dict(spec, target=B + " OR " + C, exclude=D))
    refused(text.replace("any intervening day", "either endpoint"), spec)
    refused(text.replace("there was no", "there was a"), spec)


def test_region_scope_and_conditional_anchor_require_independent_bindings():
    text = (
        "find each @entity earliest @s0 @event on or after its @opened . "
        "count @entity in @r0 with @s1 @event within 5 days after that date ."
    )
    assert isinstance(PAIRED, RelatedRelease)
    region = f"region = '{PAIRED.permitted_zones[0]}'"
    accepted(text, dict(SPEC, scope=region, anchor=A + " AND day >= opened"))
    accepted(text, dict(SPEC, scope=region + " AND day >= opened"))
    refused(text, dict(SPEC, scope=region))
    refused(text, dict(SPEC, scope="day >= opened"))


def test_final_cutoff_is_shared_unless_limited_to_a_milestone():
    text = QUESTION + " ? ignore all @event before the @opened ."
    accepted(text, dict(SPEC, scope="day >= opened"))
    refused(text, dict(SPEC, anchor=A + " AND day >= opened"))
    refused(text, SPEC)
    refused(text.replace("before", "after"), dict(SPEC, scope="day >= opened"))
    refused(text.replace("@opened", "@opened only for @s0"), dict(SPEC, scope="day >= opened"))


def test_unfinished_fronted_day_condition_and_dangling_quantifier_decline():
    text = "within 5 days after each @entity first @s0 @event , how many @entity had @s1 @event"
    accepted(text, SPEC)
    refused(text + " on or after their @opened and", dict(SPEC, target=B + " AND day >= opened"))
    refused(text.replace("first @s0", "first any @s0"), SPEC)
    refused(text.replace("first @s0", "first a @s0"), SPEC)


def test_universal_locations_are_distinct_from_restrictions_on_the_anchor_or_interruption():
    text = (
        "how many @entity had a @s1 @event within 5 days after their first @s0 date across all @area "
        ", with no @s2 @event at any @area on a day strictly between those 2 dates ?"
    )
    spec = dict(SPEC, exclude=C)
    accepted(text, spec, EVENTS)
    place = f"area = '{EVENTS.permitted_areas[0]}'"
    for role in ("anchor", "exclude", "target"):
        refused(text, spec | {role: spec[role] + " AND " + place}, EVENTS)
    refused(text.replace("strictly between", "on or between"), spec, EVENTS)


@pytest.mark.parametrize(("direction", "lo", "hi"), [("next", "1", "5"), ("previous", "-5", "-1")])
def test_endpoint_permission_and_repeated_status_references_bind_the_same_roles(direction, lo, hi):
    text = (
        "find each @entity latest @s0 day across all @area . count the @entity once if it was "
        f"@s1 at any @area on any of the {direction} 5 days and there was no @s2 anywhere "
        "on the dates strictly between that last @s0 and the qualifying @s1 . "
        "a @s2 on either endpoint is allowed ."
    )
    spec = dict(SPEC, exclude=C, lower=lo, upper=hi, which="last")
    accepted(text, spec, EVENTS)
    for old, new in (
        ("last @s0", "first @s0"),
        ("last @s0", "last @s2"),
        ("qualifying @s1", "qualifying @s2"),
        ("a @s2 on", "a @s1 on"),
        ("is allowed", "is not allowed"),
        ("there was no", "there was a"),
    ):
        refused(text.replace(old, new), spec, EVENTS)


def test_first_or_last_day_qualified_by_same_parent_opening():
    text = (
        "how many @entity had a @s1 or @s3 @event on or after the @opened but before "
        "the last day a @s0 @event was recorded on or after that @opened ? "
        "exclude @entity without a qualifying @s0 ."
    )
    spec = dict(BACK, lower="", exclude="")
    accepted(text, spec)
    refused(text, dict(spec, scope=""))
    refused(text, dict(spec, which="first"))
    refused(text.replace("qualifying @s0", "qualifying @s1"), spec)
    refused(text.replace("on or after that", "after that"), spec)


def test_precondition_for_scoped_milestone_must_refer_to_that_same_status():
    prefix = "ignore @event dated before the @entity @opened . "
    text = (
        "for each @entity with at least 1 remaining @s0 @event , find the latest @s0 date . "
        "count the @entity once if any remaining @s1 or @s3 @event occurred on a later day ."
    )
    spec = dict(BACK, lower="1", upper="", exclude="")
    accepted(prefix + text, spec)
    refused(text, dict(spec, scope=""))
    refused(prefix + text, dict(spec, scope=""))
    refused(prefix + text.replace("1 remaining @s0", "1 remaining @s2"), spec)
    refused(prefix + text.replace("1 remaining", "2 remaining"), spec)
    refused(prefix + text.replace("later", "earlier"), spec)


@pytest.mark.parametrize(
    "text",
    [
        QUESTION.replace("their first", "any"),
        QUESTION.replace("their first", "the global first"),
        QUESTION.replace("their first", "the first"),
        QUESTION.replace("within", "not within"),
        QUESTION.replace("@s1", "no @s1"),
        QUESTION.replace("after", "of"),
        QUESTION.replace("after", "before or after"),
        QUESTION.replace("@s0", "@s123"),
        QUESTION.replace("within 5", "between 7 and 2"),
        QUESTION + " but after their last @s2 @event",
        QUESTION + " ? ignore @entity with any @s2 @event .",
        QUESTION + " and only @event with positive @cents",
        QUESTION + " ? count each @entity twice .",
    ],
)
def test_ambiguous_and_unsupported_clauses_fail_closed(text):
    refused(text, SPEC)
