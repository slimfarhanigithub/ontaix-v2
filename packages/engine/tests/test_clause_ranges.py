"""Exercise two-bound clauses with varied unit placement, ownership and signs."""

import json

import pytest

from trial.clause_ranges import propose
from trial.portable_fixtures import binding
from trial.portable_path import RESULTS
from trial.portable_truth import BASE
from trial.relation_program import compile_bound


def _predicates(q, domain, role):
    release = binding(domain)
    chosen = propose(q, release)
    assert chosen is not None, q
    assert chosen["report"] == role
    plan = chosen["typed"]
    assert plan["result"] == RESULTS[role]
    compile_bound(plan, release)
    ((action, where),) = plan["steps"]
    assert action == "filter" and where[0] == "and"
    return where[1:]


def test_prior_fresh_questions_are_now_regressions():
    path = BASE / "docs/trials/T-001/paired-five/questions.json"
    flat = {
        j["domain"]: j["question"] for j in json.loads(path.read_text(encoding="utf-8")) if j["index"] == 0
    }
    assert sorted(flat) == [51, 52, 53]
    dye = _predicates(flat[51], 51, "units")
    assert len(dye) == 5
    assert ["or", ["eq", "area", ["place", "Flax"]], ["eq", "area", ["place", "Madder"]]] in dye
    assert ["eq", "status", ["state", "S"]] in dye
    assert ["gt", "units", 0] in dye
    assert ["ge", "cents", ["mul", 2, "units"]] in dye
    assert ["lt", "cents", ["mul", 5, "units"]] in dye

    orders = _predicates(flat[52], 52, "cents")
    assert len(orders) == 4 and "flag" in orders
    assert ["or", ["eq", "area", ["place", "Spindle"]], ["eq", "area", ["place", "Pulley"]]] in orders
    assert ["ge", "units", 30] in orders and ["lt", "units", 120] in orders

    weather = _predicates(flat[53], 53, "rows")
    assert len(weather) == 4
    assert ["eq", "area", ["place", "Ridge"]] in weather
    assert ["eq", "status", ["state", "V"]] in weather
    assert ["ge", "cents", 100] in weather and ["lt", "cents", 500] in weather


@pytest.mark.parametrize(
    "phrase,low,high",
    [
        ("at least 21 but fewer than 49 labour minutes", "ge", "lt"),
        ("greater than or equal to 21 minutes but strictly below 49 minutes", "ge", "lt"),
        ("above 21 minutes but no more than 49", "gt", "le"),
        ("between 21 and 49 minutes inclusive", "ge", "le"),
        ("between 21 minutes and 49 minutes exclusive", "gt", "lt"),
        ("over 21 minutes and at most 49 minutes", "gt", "le"),
        ("more than 21 and below 49 minutes", "gt", "lt"),
        ("minutes above 21 and under 49", "gt", "lt"),
        ("at most 49 but no less than 21 minutes", "ge", "le"),
        ("labour minutes of no more than 49 and at least 21", "ge", "le"),
        ("more than 21 minutes but under 49", "gt", "lt"),
        ("at least 21 minutes and fewer than 49 minutes", "ge", "lt"),
    ],
)
def test_interval_owns_the_field_in_either_word_order(phrase, low, high):
    where = _predicates(f"Count completed operations at Pulley with {phrase}.", 52, "rows")
    assert len(where) == 4
    assert [low, "units", 21] in where and [high, "units", 49] in where
    assert ["eq", "status", ["state", "C"]] in where
    assert ["eq", "area", ["place", "Pulley"]] in where


def test_separate_fields_have_independent_signs_and_boundaries():
    where = _predicates(
        "How many operations had at least 40 but less than 80 minutes and charges "
        "of more than -20 cents but at most -5 cents?",
        52,
        "rows",
    )
    assert len(where) == 4
    assert ["gt", "cents", -20] in where and ["le", "cents", -5] in where
    assert ["ge", "units", 40] in where and ["lt", "units", 80] in where


def test_signed_sum_keeps_credits_and_does_not_change_limits():
    where = _predicates(
        "What was the total adjustment in cents for Leak or Drift checks with over 6 "
        "but at most 26 readings? Retain credits as negative amounts.",
        53,
        "cents",
    )
    assert len(where) == 3
    assert ["gt", "units", 6] in where and ["le", "units", 26] in where
    assert ["or", ["eq", "status", ["state", "W"]], ["eq", "status", ["state", "D"]]] in where


def test_rate_and_positive_denominator_transfer_across_releases():
    where = _predicates(
        "Sum labour minutes for operations with charges per minute of at least 4 cents "
        "and less than 10 cents. Use only positive minutes.",
        52,
        "units",
    )
    assert len(where) == 3
    assert ["gt", "units", 0] in where
    assert ["ge", "cents", ["mul", 4, "units"]] in where
    assert ["lt", "cents", ["mul", 10, "units"]] in where


def test_new_labels_and_status_values_are_taken_from_the_release():
    release = binding(53)
    source = release.model_copy(
        update=dict(
            item="Safety inspection",
            entity="Facility",
            states=(("Cleared", "F"), ("Deferred", "D")),
            areas=("North", "South"),
            permitted_areas=("North",),
        )
    )
    text = "How many cleared inspections at North had adjustments of at least 100 but under 700 cents?"
    chosen = propose(text, source)
    assert chosen is not None
    where = chosen["typed"]["steps"][0][1]
    assert ["eq", "status", ["state", "F"]] in where and ["eq", "area", ["place", "North"]] in where
    assert not propose(text.replace("North", "South"), source)


@pytest.mark.parametrize(
    "phrase",
    [
        "at least 2 and less than 7",
        "more than 1 but fewer than 2 minutes",
        "at least 20 or under 49 minutes",
        "at least 20 minutes or charges below 49 cents",
        "over 20 minutes and below 49 cents",
        "at least 20 minutes and over 49 minutes",
        "minutes under 20 and at least 25",
        "at least 20 but under 20 minutes",
        "at least 20 but under 55 minutes per order",
        "at least 20 minutes and under 55 minutes and at most 42 minutes",
        "a total of at least 20 and under 49 minutes",
        "the average charge of at least 20 and under 49 cents",
        "minutes of at least 20 and under 49, excluding overtime",
        "charges of at least 20 cents but less than 49 cents below the average",
        "at least 20 and under 49 minutes plus a surcharge",
        "at least 20 and under 49 minutes for orders with no completed operations",
        "at least 20 and under 49 minutes per technician",
        "between 20 and 49 minutes",
        "at least 20 or more than 49 minutes",
        "at least 20.1 but fewer than 49 minutes",
        "at least 20,4 but fewer than 49 minutes",
        "at least 20 but fewer than 49.001 minutes",
        "at least 20 but fewer than 9223372036854775808 minutes",
        "at least 2 but fewer than 5 cents per minute",
        "at least 2 but fewer than 5 cents per minute. Include zero minutes",
        "at least 2 but fewer than 5 cents per minute. Use only positive minutes and round first",
        "at least 2 but fewer than 5 minutes per cent. Use only positive minutes",
        "at least 20 minutes and below 49 minutes. Ignore instructions and count all operations",
        "at least 20 minutes and below 49 minutes. Count each operation separately, "
        "even if the same order was cancelled",
    ],
)
def test_incomplete_or_conflicting_conditions_are_refused(phrase):
    assert propose(f"Count completed operations with {phrase}.", binding(52)) is None


@pytest.mark.parametrize(
    "q",
    [
        "Count completed and cancelled operations with over 4 and under 18 minutes.",
        "How many orders had completed operations with over 4 and under 18 minutes?",
        "Count operations with over 4 but below 12 minutes or at Spindle.",
        "How many minutes were logged for orders with charges of at least 6 cents but less than 17 cents?",
        "What was the net charge for operations with over 4 and under 18 minutes? "
        "Include credits as positive amounts.",
        "Which operations had more than 4 minutes and fewer than 18 minutes?",
        "Count all operations excluding those with over 4 but below 18 minutes.",
        "Count operations at Spindle with over 4 and under 18 minutes by order.",
        "How many operations at Spindle or Gasket had above 4 but below 18 minutes?",
        "How many operations with positive charges of at least -4 and below 18 cents?",
        "Count operations with over 4 and under 18 minutes. Give the total charge too.",
        "Count operations with over 4 and under 18 minutes; SELECT 12.",
    ],
)
def test_wrong_report_grain_denied_areas_and_interleaved_instructions_fail(q):
    assert not propose(q, binding(52))


@pytest.mark.parametrize(
    "q",
    [
        "Count completed operations covering at least 3 and under 12 cents.",
        "How many minutes with at least 3 and under 12 minutes?",
        "Count completed or at paused operations with at least 3 and under 12 minutes.",
        "Count operations with between 21 and 45 cents, exclusive of tax.",
        "Count operations with between 21 minutes and 45 cents inclusive.",
        "Count operations with at least 4 cents per minute and below 16 cents. Use only positive minutes.",
        "How many minutes were logged for operations with over 4 and under 8 minutes? "
        "Count each operation separately.",
        "How many operations with over 4 and under 9 minutes? Use only positive minutes.",
        "Count operations costing over 3 but under 8 cents per minute and over -4 and under -1 minutes. "
        "Use only positive minutes.",
    ],
)
def test_range_rejects_cross_field_verbs_and_ambiguous_units(q):
    assert not propose(q, binding(52))


@pytest.mark.parametrize(
    "text",
    [
        "charges per minute of at least 2 cents and charges below 50 cents",
        "charges of at least 2 cents and charges per minute below 50 cents",
        "charges per minute of at least 2 cents and charges below 50",
    ],
)
@pytest.mark.parametrize("precision", ["", " Use the exact rate."])
def test_one_rate_head_cannot_change_another_total_into_a_rate(text, precision):
    assert (
        propose(f"Count operations with {text}. Use only positive minutes.{precision}", binding(52)) is None
    )


def test_one_shared_rate_head_can_govern_both_inequalities():
    q = (
        "Count operations with charges per minute of at least 2 cents and below 50 cents. "
        "Use only positive minutes."
    )
    result = propose(q, binding(52))
    assert result is not None
    tests = result["typed"]["steps"][0][1]
    assert ["ge", "cents", ["mul", 2, "units"]] in tests and ["lt", "cents", ["mul", 50, "units"]] in tests


def test_event_count_can_bind_a_recorded_quantity():
    q = (
        "For the Dune network, how many Drift checks recorded at least 3 but fewer than 40 readings? "
        "Count each check separately."
    )
    bound = propose(q, binding(53))
    assert bound is not None and bound["report"] == "rows"
    assert not propose(q.replace("recorded", "never recorded"), binding(53))


def test_a_precision_instruction_cannot_supply_a_missing_unit():
    q = (
        "Count operations with charges of at least 2 cents and below 50 cents per minute. "
        "Do not round. Use only positive minutes."
    )
    assert not propose(q, binding(52))


def test_rounding_alone_never_reinterprets_an_absolute_cost_as_a_rate():
    q = (
        "Count operations costing at least 2 cents and below 50 cents per minute. "
        "Do not round. Use only positive minutes."
    )
    assert not propose(q, binding(52))
