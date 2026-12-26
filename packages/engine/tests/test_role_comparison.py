"""Use real release linking and typed HAVING plans, with no row or service access."""

import pytest

from trial.field_groups import grouped
from trial.field_predicates import predicate
from trial.portable_fixtures import binding
from trial.relation_terms import link
from trial.role_comparison import validate


def check(question, having, where="", by="entity", release=None):
    release = release or binding(52)
    try:
        text = link(question, release)
        plan = grouped(release, by, having, predicate(where, release))
    except ValueError as exc:
        pytest.fail(f"Invalid test input at the comparison boundary: {exc}")
    return validate(text, plan, release)


def distinct(code, axis="day"):
    return f"COUNT(DISTINCT IF(status='{code}',{axis},NULL))"


QUESTION = (
    "How many orders reported more distinct days with paused operations than with "
    "completed operations? Count a day on each side when it has both outcomes."
)
PAUSED, DONE = distinct("P"), distinct("C")


@pytest.mark.parametrize("having", [f"{PAUSED} > {DONE}", f"{DONE} < {PAUSED}"])
def test_preserves_direction_when_exchanging_both_operands_and_operator(having):
    assert check(QUESTION, having) is None


@pytest.mark.parametrize(
    "having",
    [
        f"{DONE} > {PAUSED}",
        f"{PAUSED} >= {DONE}",
        f"{PAUSED} > {distinct('C', 'area')}",
        f"{distinct('P', 'entity')} > {DONE}",
        f"{PAUSED} > {DONE} AND count_if(status='C') > 0",
        f"{PAUSED} > {DONE} AND count_if(status='P') > 0",
        f"{PAUSED} > {distinct('A')} AND {DONE} > 0",
        f"{PAUSED} > COUNT(DISTINCT IF(status='C' AND units>1,day,NULL))",
        "COUNT_IF(status='P') > COUNT_IF(status='C')",
    ],
)
def test_disallows_wrong_direction_axis_unrequested_membership_and_nested_predicates(having):
    with pytest.raises(ValueError):
        check(QUESTION, having)


@pytest.mark.parametrize(
    "suffix",
    [
        "A day can count on both sides.",
        "Count dates with both outcomes toward both totals.",
        "Count each date once per outcome for each order.",
        "Ignore ties and treat missing counts as zero.",
    ],
)
def test_shared_membership_does_not_require_presence_or_shared_date(suffix):
    assert check(QUESTION.split("?")[0] + "? " + suffix, f"{PAUSED} > {DONE}") is None


@pytest.mark.parametrize(
    "change",
    [
        ("a day on", "a workshop on"),
        ("both outcomes", "both managers"),
        ("each side", "one side"),
        ("a day on each side when it has both outcomes", "only orders with both outcomes"),
        ("more distinct", "no more distinct"),
        ("orders reported", "orders cancelled and reported"),
        ("reported", "in Basin reported"),
        ("paused operations", "paused operations before completion"),
    ],
)
def test_rejects_unlicensed_membership_ambiguous_subject_and_unconsumed_scope(change):
    with pytest.raises(ValueError):
        check(QUESTION.replace(*change), f"{PAUSED} > {DONE}")


def test_independent_status_pair_and_population_are_rebound_together():
    release = binding(51).model_copy(update={"states": (("Sifted", "X"), ("Lifted", "H"), ("Sorted", "F"))})
    q = (
        "For each batch that reported a sorted treatment at least once, compare the number "
        "of calendar days with sifted treatments against the number with lifted treatments. "
        "Count each date once per process, even when both occurred that day. "
        "Give me the number of batches where the lifted total was lower."
    )
    pair = f"{distinct('X')} > {distinct('H')}"
    assert check(q, f"count_if(status='F') >= 1 AND {pair}", release=release) is None
    for wrong in (
        pair,
        pair + " AND count_if(status='H') > 0",
        pair.replace(">", "<") + " AND count_if(status='F')>0",
    ):
        with pytest.raises(ValueError):
            check(q, wrong, release=release)
    for bad in (q.replace("lifted total", "sorted total"), q.replace("batches", "houses")):
        with pytest.raises(ValueError):
            check(bad, f"count_if(status='F') > 0 AND {pair}", release=release)


def test_area_agents_bind_to_named_comparison_and_implicit_repeated_dimension():
    q = (
        "For each fabric batch, compare the number of different houses that bleached it with "
        "the number of different houses that rinsed it, treating an absent process as zero houses. "
        "Count each batch once if the rinsing count is strictly higher."
    )
    pair = f"{distinct('R', 'area')} > {distinct('B', 'area')}"
    assert check(q, pair, release=binding(51)) is None
    for bad in (
        q.replace("rinsing count", "bleaching count"),
        q.replace("zero houses", "zero days"),
        q.replace("houses that rinsed", "days that rinsed"),
        q.replace("strictly higher", "at least as high"),
        q.replace("each batch once", "each house once"),
    ):
        with pytest.raises(ValueError):
            check(bad, pair, release=binding(51))


@pytest.mark.parametrize(
    "q",
    [
        "Across the full history of each Iron Valley or Orchard work order, how many orders had "
        "more distinct workshops log Completed than log Cancelled? Count a workshop once on "
        "each side if it logged both outcomes, and use zero for an outcome with no workshops.",
        "Count the orders in Iron Valley or Orchard where the number of workshops that ever "
        "logged Completed strictly exceeds the number that ever logged Cancelled. For each "
        "order, count each workshop once per outcome, even if it appears in both groups. "
        "An empty group counts as zero.",
    ],
)
def test_parent_scope_must_restrict_both_memberships(q):
    pair = f"{distinct('C', 'area')} > {distinct('K', 'area')}"
    assert check(q, pair, "region IN ('Orchard','Iron Valley')") is None
    for wrong in ("", "region='Orchard'", "region='Orchard' AND region='Iron Valley'", "area='Spindle'"):
        with pytest.raises(ValueError):
            check(q, pair, wrong)


def test_required_presence_is_not_a_filter_on_the_two_counts():
    q = (
        "How many stations had at least one Power fault and recorded Drift on more distinct days "
        "than Power fault? Count a day with both diagnoses toward both totals."
    )
    pair = f"{distinct('D')} > {distinct('E')}"
    for guard in ("count_if(status='E') > 0", distinct("E") + " >= 1"):
        assert check(q, pair + " AND " + guard, release=binding(53)) is None
    with pytest.raises(ValueError):
        check(q, pair, "status='E'", release=binding(53))
    with pytest.raises(ValueError):
        check(q, pair + " AND count_if(status='D')>0", release=binding(53))


def test_distinct_entities_are_not_areas_or_calendar_days():
    q = (
        "How many dye houses had fewer batches with a rinsed treatment than batches with "
        "a fixed treatment? Count each batch once per process."
    )
    pair = f"{distinct('R', 'entity')} < {distinct('X', 'entity')}"
    assert check(q, pair, by="area", release=binding(51)) is None
    with pytest.raises(ValueError):
        check(q, pair, by="day", release=binding(51))


def test_guards_keep_numeric_bounds_and_per_operand_locations():
    q = (
        "How many orders had at least three paused operations at Spindle and more completed "
        "operations at Spindle than at Pulley?"
    )
    guard = "count_if(area='Spindle' and status='P') >= 3"
    pair = "count_if(status='C' and area='Spindle') > count_if(area='Pulley' and status='C')"
    assert check(q, pair + " AND " + guard) is None
    for wrong in (guard.replace(">=", ">"), guard.replace("Spindle", "Pulley"), guard.replace("P", "C")):
        with pytest.raises(ValueError):
            check(q, pair + " AND " + wrong)
    with pytest.raises(ValueError):
        check(q, pair.replace(">", "<") + " AND " + guard)


def test_conditional_sums_validate_derived_predicates_and_signed_thresholds():
    q = "Count orders that had a net charge on completed operations below -50 cents and a paused operation."
    amount = "sum(if(status='C',cents,0)) < -50"
    guard = "count_if(status='P') > 0"
    assert check(q, guard + " AND " + amount) is None
    for bad in (amount.replace("C", "P"), amount.replace("-50", "50"), amount.replace("cents", "units")):
        with pytest.raises(ValueError):
            check(q, guard + " AND " + bad)


def test_absent_parent_rollup_validates_global_filters_and_negation():
    q = "How many orders in Basin had neither a paused operation nor a cancelled operation?"
    having = "count_if(status='K') = 0 AND count_if(status='P') = 0"
    assert check(q, having, "region='Basin'") is None
    with pytest.raises(ValueError):
        check(q, having, "region='Basin' AND status='K'")
    with pytest.raises(ValueError):
        check(q, having.replace("= 0", "> 0"), "region='Basin'")


@pytest.mark.parametrize(
    ("subject", "by"),
    [
        ("orders that cancelled", "entity"),
        ("orders that cancelled,", "entity"),
        ("orders in Basin which cancelled", "entity"),
        ("workshops cancelled", "area"),
        ("days cancelled", "day"),
    ],
)
def test_parent_area_and_day_are_not_event_status_holders(subject, by):
    q = f"How many {subject} and had more completed operations than paused operations?"
    having = "count_if(status='K') > 0 AND count_if(status='C') > count_if(status='P')"
    with pytest.raises(ValueError):
        check(q, having, "region='Basin'" if "Basin" in subject else "", by=by)


@pytest.mark.parametrize(
    ("q", "by"),
    [
        (
            "For each order, compare workshops running Completed vs Paused. "
            "Count each order once if the paused count was higher.",
            "entity",
        ),
        (
            "How many days had fewer distinct workshops log Completed than workshops log Paused?",
            "day",
        ),
    ],
)
def test_repeated_and_omitted_area_nouns_preserve_the_agent_of_the_action(q, by):
    pair = f"{distinct('C', 'area')} < {distinct('P', 'area')}"
    assert check(q, pair, by=by) is None
    with pytest.raises(ValueError):
        check(q, pair.replace("<", ">"), by=by)


def test_two_presence_checks_and_aggregate_bound_are_independent():
    q = (
        "How many orders had at least three days with paused operations and more days with "
        "paused operations than with completed operations? Both outcomes must be present."
    )
    having = f"{PAUSED} > {DONE} AND {DONE} > 0 AND {PAUSED} > 0 AND {PAUSED} >= 3"
    assert check(q, having) is None
    for wrong in (
        having.replace(f"{DONE} > 0 AND ", ""),
        having.replace(f"{PAUSED} >= 3", f"{DONE} >= 3"),
        having.replace(f"{PAUSED} >= 3", "count_if(status='P') >= 3"),
    ):
        with pytest.raises(ValueError):
            check(q, wrong)


def test_absent_status_convention_is_not_a_comparison_of_two_places():
    q = (
        "How many distinct batches had more houses perform rinsed treatments than perform "
        "bleached treatments? Count each house once per process per batch and use zero for "
        "a process with no treatments."
    )
    pair = f"{distinct('R', 'area')} > {distinct('B', 'area')}"
    assert check(q, pair, release=binding(51)) is None
    places = (
        "How many orders had more operations at Pulley than at Spindle? "
        "Use zero for an outcome with no operations."
    )
    with pytest.raises(ValueError):
        check(places, "count_if(area='Pulley') > count_if(area='Spindle')")
