"""Compilation and scope tests for compositional group comparisons."""

import pytest

from ontaix_engine.analytics.coverage import missing_dependency
from ontaix_engine.analytics.event_program import compile_program
from trial.portable_fixtures import binding
from trial.relation_groups import build
from trial.relation_terms import link
from trial.semantic_terms import terms


def _plan(question: str, report: str = "entities", *, domain: int = 52) -> dict:
    release = binding(domain)
    text = link(question, release)
    plan = build(text, release, report)
    assert plan is not None, text
    compile_program(plan, release)
    assert missing_dependency(question, plan, release) is None
    return plan


def _state(code: str) -> list:
    return ["eq", "status", ["state", code]]


def _place(name: str) -> list:
    return ["eq", "area", ["place", name]]


def _column(group: dict, expr: list) -> str:
    return next(key for key, value in group.items() if value == expr)


@pytest.mark.parametrize(
    "question",
    [
        "For how many work orders did completed operations outnumber paused operations?",
        "How many orders were there where the number of completed operations exceeded "
        "the number of paused operations?",
        "Count the orders for which more operations were completed than paused.",
        "How many distinct orders had more operations marked completed than marked paused?",
        "How many orders had more operations completed than were paused?",
        "For how many orders were paused operations outnumbered by completed ones?",
        "How many orders had a higher count of completed operations than of paused operations?",
        "For how many orders was the number of completed operations greater than that of paused ones?",
    ],
)
def test_patient_and_agent_of_outnumber_do_not_swap(question: str) -> None:
    plan = _plan(question)
    group, keep = plan["steps"]
    assert group[:2] == ["group", ["entity"]]
    left = _column(group[2], ["count_if", _state("C")])
    right = _column(group[2], ["count_if", _state("P")])
    assert keep == ["filter", ["gt", left, right]]
    assert plan["result"] == ["distinct", "entity"]


@pytest.mark.parametrize(
    "condition",
    [
        "had fewer distinct calendar days with completed operations than with paused operations",
        "recorded completed operations on fewer dates than paused ones",
        "had completed operations on fewer different days than paused operations occurred on",
        "had completed operations recorded on fewer dates than paused ones",
        "had fewer days on which an operation was completed than on which one was paused",
        "had fewer days with at least one completed operation than days with any paused operation",
        "had fewer completed operation days than paused operation days",
        "had fewer dates when a completed operation was recorded than when a paused one was recorded",
    ],
)
def test_omitted_repeated_day_still_counts_distinct_dates(condition: str) -> None:
    plan = _plan(f"How many work orders {condition}? Treat missing counts as zero. Ignore ties.")
    group, keep = plan["steps"]
    op, left, right = keep[1]
    assert op == "lt"
    assert group[2][left] == ["distinct", ["if", _state("C"), "day"]]
    assert group[2][right] == ["distinct", ["if", _state("P"), "day"]]


def test_scope_and_two_independent_presence_conditions_for_filtered_sums() -> None:
    plan = _plan(
        "Among work orders in Heath or Basin, how many had both completed and paused operations "
        "but no cancelled operations, and more total labour minutes on completed operations "
        "than on paused ones? Exclude ties. Count each work order just once."
    )
    scope, derive, group, keep = plan["steps"]
    regions = [["eq", "region", ["zone", name]] for name in ("Heath", "Basin")]
    assert scope == ["filter", ["or", *regions]]
    assert keep[1][0] == "and" and len(keep[1]) == 5
    for code, op in (("C", "gt"), ("P", "gt"), ("K", "eq")):
        assert [op, _column(group[2], ["count_if", _state(code)]), 0] in keep[1][1:]
    sums = []
    for code in ("C", "P"):
        col = _column(derive[1], ["if", _state(code), "units", 0])
        sums.append(_column(group[2], ["sum", col]))
    assert ["gt", *sums] in keep[1][1:]


def test_area_scope_precedes_distinct_and_day_filters() -> None:
    plan = _plan(
        "Considering only operations at Pulley or Spindle, how many calendar days "
        "had more distinct orders with completed operations than with cancelled ones?",
        "days",
    )
    scope, group, keep = plan["steps"]
    assert scope == ["filter", ["or", _place("Pulley"), _place("Spindle")]]
    assert group[1] == ["day"] and plan["result"] == ["distinct", "day"]
    op, left, right = keep[1]
    assert op == "gt"
    assert group[2][left] == ["distinct", ["if", _state("C"), "entity"]]
    assert group[2][right] == ["distinct", ["if", _state("K"), "entity"]]


def test_multiple_regions_and_areas_have_separate_roles() -> None:
    plan = _plan(
        "Across Pulley and Spindle combined, how many orders in Basin, Orchard, or Heath "
        "had more cancelled than paused operations?"
    )
    regions, places, group, keep = plan["steps"]
    zones = [["eq", "region", ["zone", name]] for name in ("Basin", "Orchard", "Heath")]
    assert regions == ["filter", ["or", *zones]]
    assert places == ["filter", ["or", _place("Pulley"), _place("Spindle")]]
    assert group[2][keep[1][1]] == ["count_if", _state("K")]
    assert group[2][keep[1][2]] == ["count_if", _state("P")]


def test_signed_totals_and_an_absence_guard_are_evaluated_independently() -> None:
    plan = _plan(
        "For how many orders was the total charge for completed operations lower than "
        "that for paused ones? Only include orders with no cancelled operations."
    )
    derive, group, keep = plan["steps"]
    cancel = _column(group[2], ["count_if", _state("K")])
    assert ["eq", cancel, 0] in keep[1][1:]
    cols = [_column(derive[1], ["if", _state(code), "cents", 0]) for code in ("C", "P")]
    assert ["lt", *[_column(group[2], ["sum", c]) for c in cols]] in keep[1][1:]


def test_filtered_distinct_days_can_have_both_a_bound_and_a_comparison() -> None:
    plan = _plan(
        "How many orders had at least one paused operation on 2 or more distinct dates "
        "and more days with completed operations than with paused operations? "
        "Count each day only once per status per order."
    )
    group, keep = plan["steps"]
    done, paused = (_column(group[2], ["distinct", ["if", _state(code), "day"]]) for code in ("C", "P"))
    assert ["ge", paused, 2] in keep[1][1:]
    assert ["gt", done, paused] in keep[1][1:]


def test_side_scopes_are_bound_without_weakening_both_guard() -> None:
    plan = _plan(
        "How many work orders had at least one completed operation at each of Pulley and Piston "
        "and more completed operations at Pulley than at Piston? Return zero when none qualify."
    )
    group, keep = plan["steps"]
    left, right = (
        _column(group[2], ["count_if", ["and", _state("C"), _place(name)]]) for name in ("Pulley", "Piston")
    )
    assert keep[1][0] == "and"
    for test in (["gt", left, 0], ["gt", right, 0], ["gt", left, right]):
        assert test in keep[1][1:]


def test_implicit_noun_uses_both_guards_at_the_named_locations() -> None:
    plan = _plan(
        "How many orders had cancelled operations at each of Spindle and Pulley, "
        "with fewer at Pulley than at Spindle?"
    )
    group, keep = plan["steps"]
    left, right = [
        _column(group[2], ["count_if", ["and", _state("K"), _place(place)]])
        for place in ("Pulley", "Spindle")
    ]
    assert ["lt", left, right] in keep[1][1:]


@pytest.mark.parametrize(
    "ending",
    [
        "? Both outcomes must be present.",
        "? Require at least one of each.",
        " and at least 1 of each?",
        "? Require both statuses to occur.",
    ],
)
def test_each_side_must_exist_even_when_comparing_distinct_workshops(ending: str) -> None:
    plan = _plan(
        "How many orders had more workshops that recorded a completed operation "
        "than recorded a paused one" + ending
    )
    group, keep = plan["steps"]
    for code in ("P", "C"):
        assert ["gt", _column(group[2], ["count_if", _state(code)]), 0] in keep[1][1:]
    first, second = (_column(group[2], ["distinct", ["if", _state(code), "area"]]) for code in ("C", "P"))
    assert ["gt", first, second] in keep[1][1:]


def test_infix_comparison_can_follow_explicit_guards() -> None:
    plan = _plan(
        "How many orders had at least one completed operation and at least one paused operation "
        "and completed operations outnumbered paused ones? Treat an absent status as zero."
    )
    group, keep = plan["steps"]
    first, second = (_column(group[2], ["count_if", _state(code)]) for code in ("C", "P"))
    assert ["gt", first, second] in keep[1][1:]
    for name in (first, second):
        assert ["gt", name, 0] in keep[1][1:]


def test_combined_locations_on_one_side_do_not_filter_the_other_side() -> None:
    plan = _plan(
        "How many orders had more completed operations at Pulley and Piston combined than at Spindle? "
        "Only include orders with both paused and started operations."
    )
    group, keep = plan["steps"]
    both = ["or", _place("Pulley"), _place("Piston")]
    first = _column(group[2], ["count_if", ["and", _state("C"), both]])
    second = _column(group[2], ["count_if", ["and", _state("C"), _place("Spindle")]])
    assert ["gt", first, second] in keep[1][1:]
    for code in ("P", "A"):
        assert ["gt", _column(group[2], ["count_if", _state(code)]), 0] in keep[1][1:]


def test_missing_area_counts_are_zero_but_absence_elsewhere_is_still_global() -> None:
    plan = _plan(
        "How many orders had more cancelled operations at Pulley than at Spindle "
        "but never had a completed operation? Treat missing counts as 0, and exclude ties."
    )
    group, keep = plan["steps"]
    assert ["eq", _column(group[2], ["count_if", _state("C")]), 0] in keep[1][1:]
    left, right = [
        _column(group[2], ["count_if", ["and", _state("K"), _place(place)]])
        for place in ("Pulley", "Spindle")
    ]
    assert ["gt", left, right] in keep[1][1:]


def test_bound_on_an_aggregate_and_event_guard_use_same_population() -> None:
    plan = _plan(
        "Count the orders in Basin that had a net charge on completed operations below -50 cents "
        "and at least one completed operation."
    )
    _, derive, group, keep = plan["steps"]
    amount = _column(derive[1], ["if", _state("C"), "cents", 0])
    assert ["lt", _column(group[2], ["sum", amount]), -50] in keep[1][1:]
    assert ["gt", _column(group[2], ["count_if", _state("C")]), 0] in keep[1][1:]


def test_zeroable_guard_is_checked_after_restricted_parent_rollup() -> None:
    plan = _plan(
        "Considering only operations at Pulley or Spindle, how many orders from Heath "
        "had neither completed nor cancelled operations?"
    )
    assert plan["grain"] == "parent"
    assert plan["before"] == [["filter", ["or", _place("Pulley"), _place("Spindle")]]]
    assert plan["steps"][0] == ["filter", ["eq", "region", ["zone", "Heath"]]]
    for code in ("C", "K"):
        assert ["eq", _column(plan["rollup"], ["count_if", _state(code)]), 0] in plan["steps"][1][1][1:]


def test_bare_positive_guard_does_not_cancel_negative_guard() -> None:
    plan = _plan("How many orders had completed operations but no paused operations?")
    group, keep = plan["steps"]
    assert ["gt", _column(group[2], ["count_if", _state("C")]), 0] in keep[1][1:]
    assert ["eq", _column(group[2], ["count_if", _state("P")]), 0] in keep[1][1:]


def test_separate_conditional_area_counts_with_required_presence() -> None:
    plan = _plan(
        "How many stations had leak checks in more distinct networks than drift checks? "
        "Require both statuses to be present.",
        domain=53,
    )
    group, keep = plan["steps"]
    left, right = (_column(group[2], ["distinct", ["if", _state(code), "area"]]) for code in ("W", "D"))
    assert ["gt", left, right] in keep[1][1:]
    for code in ("W", "D"):
        assert ["gt", _column(group[2], ["count_if", _state(code)]), 0] in keep[1][1:]


def test_distinct_area_threshold_is_joint_by_date_only() -> None:
    plan = _plan(
        "Count orders that had completed operations across at least two different workshops "
        "on a single calendar day. Count each order at most once."
    )
    group, keep = plan["steps"]
    assert group[1] == ["entity", "day"]
    assert keep[1][0::2] == ["ge", 2]
    assert group[2][keep[1][1]] == ["distinct", ["if", _state("C"), "area"]]
    assert plan["result"] == ["distinct", "entity"]


def test_no_events_on_either_side_includes_parents_without_detail() -> None:
    plan = _plan("How many orders in Basin had neither a paused operation nor a cancelled operation?")
    assert plan["grain"] == "parent"
    scope, keep = plan["steps"]
    assert scope == ["filter", ["eq", "region", ["zone", "Basin"]]]
    assert keep[1][0] == "and"
    for code in ("P", "K"):
        assert ["eq", _column(plan["rollup"], ["count_if", _state(code)]), 0] in keep[1][1:]


def test_parent_amount_uses_one_record_per_qualifying_order() -> None:
    plan = _plan(
        "What was the total authorised amount for orders where the total charges "
        "on completed operations exceeded the authorised amount?",
        "parent",
    )
    assert plan["grain"] == "parent" and plan["result"] == ["sum", "budget"]
    col = _column(plan["before"][0][1], ["if", _state("C"), "cents", 0])
    total = _column(plan["rollup"], ["sum", col])
    assert plan["steps"] == [["filter", ["gt", total, "budget"]]]


def test_sum_detail_after_counting_days_counts_all_events() -> None:
    plan = _plan(
        "What is the total charge for orders that had completed operations on at least 3 distinct dates "
        "and did not have any cancelled operations?",
        "cents",
    )
    group, keep = plan["steps"]
    days = _column(group[2], ["distinct", ["if", _state("C"), "day"]])
    cancelled = _column(group[2], ["count_if", _state("K")])
    assert ["ge", days, 3] in keep[1][1:] and ["eq", cancelled, 0] in keep[1][1:]
    assert plan["result"] == ["sum", _column(group[2], ["sum", "cents"])]


@pytest.mark.parametrize(
    ("quantity", "report", "aggregate"),
    [
        ("How many operations", "rows", ["count"]),
        ("How many labour minutes", "units", ["sum", "units"]),
    ],
)
def test_group_membership_does_not_narrow_the_final_total(
    quantity: str, report: str, aggregate: list
) -> None:
    plan = _plan(f"{quantity} for orders where completed operations outnumbered paused ones?", report)
    group, keep = plan["steps"]
    assert group[2][keep[1][1]] == ["count_if", _state("C")]
    assert group[2][keep[1][2]] == ["count_if", _state("P")]
    assert plan["result"] == ["sum", _column(group[2], aggregate)]


def test_rebinding_changes_the_labels_on_both_sides() -> None:
    source = binding(51)
    release = source.model_copy(update={"states": (("Filed", "Z"), ("Loaded", "J"))})
    question = "For how many batches did filed treatments outnumber loaded ones?"
    plan = build(terms(question, release), release, "entities")
    assert plan is not None
    compile_program(plan, release)
    assert missing_dependency(question, plan, release) is None
    group, keep = plan["steps"]
    assert group[2][keep[1][1]] == ["count_if", _state("Z")]
    assert group[2][keep[1][2]] == ["count_if", _state("J")]


@pytest.mark.parametrize("tail", ["", " Count each workshop only once."])
def test_area_as_result_and_multiple_locations_are_not_confused(tail: str) -> None:
    plan = _plan("At how many workshops did completed operations outnumber cancelled ones?" + tail, "areas")
    group, keep = plan["steps"]
    assert plan["result"] == ["distinct", "area"] and group[1] == ["area"]
    assert group[2][keep[1][1]] == ["count_if", _state("C")]
    assert group[2][keep[1][2]] == ["count_if", _state("K")]


@pytest.mark.parametrize(
    "bad",
    [
        "more completed than paused operations at Pulley",
        "more completed operations at Pulley than paused operations",
        "more completed operations than paused operations and a cancelled operation",
        "more days with completed operations than distinct workshops with paused operations",
        "more days with completed operations than paused operations",
        "more minutes on completed operations than paused operations",
        "completed operations on more days than paused operations in a row",
        "completed operations on more days than paused operations per workshop",
        "more completed operations than paused ones except in Basin",
        "more completed operations than paused ones? Include ties",
        "more completed operations than paused ones? Count only signed operations",
        "more completed operations than paused ones? Count each day only once",
        "more completed operations than paused ones? Count each day only once per status per order",
        "more completed operations than paused operations with a negative charge",
        "neither a cancelled operation nor a paused operation with a negative charge",
        "more completed operations at Pulley than paused ones at Spindle? "
        "Require both workshops to be present",
        "more completed operations at Pulley than paused ones at Spindle? Require both statuses to occur",
        "more days with paused operations at Pulley than at Spindle? "
        "Count each day once per status per order",
        "more at Pulley than at Spindle",
        "at least 1 completed operation and more at Pulley than at Spindle",
        "completed operations at each of Pulley and Piston, with more at Pulley than at Spindle",
        "more days with exactly one completed operation than with paused operations",
        "completed operations at exactly zero different workshops",
        "fewer paused operations than completed operations? Only include orders with no unpaid operations",
        "both a completed operation and a paused operation on consecutive days",
        "more completed operations than completed operations",
        "at least two completed operations at both Pulley and Spindle",
        "more completed operations at Pulley and Piston than at Spindle",
        "more completed operations at Pulley and Pulley combined than at Spindle",
        "more completed operations at Pulley and Piston combined than at Piston and Pulley combined",
        "completed operations on fewer than 1 distinct day",
        "no paused operations? Include ties",
        "a net charge on completed operations above 20 minutes",
        "more authorised amount than with cancelled operations",
        "a positive charge",
    ],
)
def test_ambiguous_units_scopes_or_unconsumed_qualifiers_refuse(bad: str) -> None:
    release = binding(52)
    text = terms(f"How many work orders had {bad}?", release)
    assert build(text, release, "entities") is None


@pytest.mark.parametrize(
    "question",
    [
        "How many workshops had more completed operations at Pulley than at Spindle?",
        "Across Piston and Pulley, how many orders had more completed than paused operations?",
        "How many work orders in Heath or Heath had more completed than paused operations?",
        "What was the total charge for orders where the authorised amount exceeded a charge?",
        "How many orders had more completed than paused operations? Only include workshops with no starts.",
    ],
)
def test_wrong_grain_and_unsupported_filters_never_become_global_filters(question: str) -> None:
    release = binding(52)
    if "total charge" in question:
        report = "cents"
    else:
        report = "areas" if question.startswith("How many workshops") else "entities"
    assert build(terms(question, release), release, report) is None


@pytest.mark.parametrize(
    "question",
    [
        "How many batches were tinted at fewer distinct dye houses than they were rinsed at? "
        "Count a batch that was never tinted as having zero tinting houses.",
        "How many batches had tinted treatments at fewer houses than they had rinsing treatments at? "
        "Treat a batch with no rinsing treatments as having zero houses with rinsing treatments.",
        "How many batches were tinted at fewer dye houses than they were rinsed? "
        "Count a batch that was never rinsed as having 0 rinsing houses. Ignore ties.",
        "How many batches were tinted by fewer dye houses than were rinsed by? "
        "A batch with no rinsing treatments has zero rinsing houses.",
    ],
)
def test_zero_for_absent_status_does_not_require_presence_or_reverse_comparison(question: str) -> None:
    plan = _plan(question, domain=51)
    group, keep = plan["steps"]
    op, left, right = keep[1]
    assert group[1] == ["entity"] and op == "lt"
    assert group[2][left] == ["distinct", ["if", _state("T"), "area"]]
    assert group[2][right] == ["distinct", ["if", _state("R"), "area"]]


@pytest.mark.parametrize(
    "instruction",
    [
        "Use each order's full history and count a workshop in both tallies if it recorded both outcomes.",
        "Count a workshop with both outcomes toward both totals. Use the full history of each order.",
        "Include each workshop in both counts if it had both statuses.",
        "A workshop with both outcomes counts toward both totals. Count each order once.",
        "Count each workshop at most once per outcome for each order. Ignore ties.",
        "Count a workshop once in each tally if it recorded both outcomes. Use each order's entire history.",
    ],
)
def test_shared_locations_belong_to_independent_status_sets(instruction: str) -> None:
    plan = _plan(
        "How many Basin or Heath work orders had cancellations at more distinct workshops "
        "than they had completions at? " + instruction
    )
    zones, group, keep = plan["steps"]
    regions = [["eq", "region", ["zone", name]] for name in ("Basin", "Heath")]
    assert zones == ["filter", ["or", *regions]]
    op, left, right = keep[1]
    assert op == "gt" and group[1] == ["entity"]
    assert group[2][left] == ["distinct", ["if", _state("K"), "area"]]
    assert group[2][right] == ["distinct", ["if", _state("C"), "area"]]


@pytest.mark.parametrize(
    "question",
    [
        "Among stations that recorded at least one leak, how many had more distinct days with drift "
        "than distinct days with leak? Count a day with both diagnoses toward both totals.",
        "Of the stations with a leak check, how many saw drift checks on more dates than they saw "
        "leak checks on? Include any date in both counts if it had both diagnoses.",
        "For stations that had at least one leak check, how many had drift on more days than they "
        "had leak on? Count each day with both statuses in both tallies.",
        "Among stations with at least one leak, how many recorded drift on more dates than they "
        "recorded leak on? A day with both diagnoses counts for both tallies. Ignore ties.",
        "Of stations with a leak check, how many saw drift occur on more dates than leak? "
        "Count each day at most once per diagnosis for each station.",
    ],
)
def test_antecedent_filters_groups_while_overlap_does_not_require_a_shared_day(question: str) -> None:
    plan = _plan(question, domain=53)
    group, keep = plan["steps"]
    assert group[1] == ["entity"] and plan["result"] == ["distinct", "entity"]
    assert keep[1][0] == "and" and len(keep[1]) == 3
    assert ["gt", _column(group[2], ["count_if", _state("W")]), 0] in keep[1][1:]
    first, second = (_column(group[2], ["distinct", ["if", _state(c), "day"]]) for c in ("D", "W"))
    assert ["gt", first, second] in keep[1][1:]


def test_independent_guards_survive_a_fronted_population_and_a_second_restriction() -> None:
    plan = _plan(
        "Among orders in Heath that had at least two started operations, how many had no paused operations "
        "and more days with completions than with cancellations? Count each order once."
    )
    zones, group, keep = plan["steps"]
    assert zones == ["filter", ["eq", "region", ["zone", "Heath"]]]
    assert ["ge", _column(group[2], ["count_if", _state("A")]), 2] in keep[1][1:]
    assert ["eq", _column(group[2], ["count_if", _state("P")]), 0] in keep[1][1:]
    left, right = (_column(group[2], ["distinct", ["if", _state(c), "day"]]) for c in ("C", "K"))
    assert ["gt", left, right] in keep[1][1:]


def test_guarded_antecedent_can_require_both_counts_before_comparing() -> None:
    plan = _plan(
        "Among orders that had both completions and cancellations, how many recorded "
        "completions at more workshops than they did cancellations at? "
        "Count each workshop once per status per order. Exclude ties."
    )
    group, keep = plan["steps"]
    assert len(keep[1]) == 4
    for code in ("C", "K"):
        assert ["gt", _column(group[2], ["count_if", _state(code)]), 0] in keep[1][1:]
    first, second = (_column(group[2], ["distinct", ["if", _state(c), "area"]]) for c in ("C", "K"))
    assert ["gt", first, second] in keep[1][1:]


@pytest.mark.parametrize(
    "question",
    [
        "How many orders were cancelled?",
        "Among orders that were cancelled, how many had more completions than starts?",
        "Among orders with a completion, how many had both starts and cancellations on the same day?",
        "At Pulley, among orders with a cancellation at Spindle, how many had more starts than pauses?",
        "At Pulley, how many orders had more starts than pauses? Use each order's full history.",
        "At Pulley, how many orders had more starts at Spindle than at Pulley?",
        "How many orders had more starts than pauses on the same day? Require both outcomes to occur.",
        "How many orders had more days with starts than with pauses on the same day?",
        "Among orders with a paid invoice, how many had more completions than starts?",
        "How many orders had completions at more workshops than they had cancellations on?",
        "How many orders had completions at more workshops than they had cancellations at? "
        "Count a day with both outcomes toward both totals.",
        "How many orders had completions at more workshops than they had cancellations at? "
        "Count a workshop in both tallies if it recorded either outcome.",
        "How many orders had more completions than cancellations? "
        "Count a workshop with both outcomes toward both totals.",
        "How many orders had completions on more days than they had cancellations on? "
        "Count a day with both technicians toward both totals.",
        "How many orders had completions on more days than they had cancellations on? "
        "Count an order that was never cancelled as having zero completed days.",
        "How many orders had completions on more days than they had cancellations on? "
        "Count an order that was never cancelled as having zero cancelled workshops.",
        "How many orders had completions on more days than they had cancellations on? "
        "Count an order that was never paused as having zero paused days.",
        "How many orders had completions on more days than they had cancellations on? "
        "Count an order that was never cancelled as having one cancelled day.",
        "How many orders had more completions than cancellations? Use each workshop's full history.",
        "How many orders had more completions than cancellations? Use each order's recent history.",
        "How many orders had cancellations on more days than completions? "
        "A day with both outcomes counts toward only the first total.",
        "How many orders had cancellations on more days than completions? "
        "Count each day once per outcome for each workshop.",
    ],
)
def test_population_and_supplements_must_match_their_actual_scope(question: str) -> None:
    release = binding(52)
    assert build(link(question, release), release, "entities") is None
