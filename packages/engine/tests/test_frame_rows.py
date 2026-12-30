"""Independent checks for field ownership, sign, event scope and projected measures."""

import json
import operator

import pytest

from trial import intent_inputs
from trial.clause_program import prepare, widened
from trial.frame_rows import options
from trial.portable_admission import screen
from trial.portable_fixtures import binding


def _plan(q, d, report):
    r = binding(d)
    (entry,) = options(q, r)
    assert entry["report"] == report
    plan = entry["typed"]
    assert entry["roles"] and all(type(v) is str and v for v in entry["roles"].values())
    assert prepare(plan, r)
    assert screen(widened(plan, r), r) is None
    return plan


def _value(node, row):
    """Evaluate the selected primitive operations on visible test tuples, without database access."""
    if type(node) is str:
        return row[node]
    if type(node) is not list:
        return node
    op, *args = node
    if op in ("place", "state", "zone"):
        return args[0]
    terms = [_value(arg, row) for arg in args]
    if op == "and":
        return all(terms)
    if op == "or":
        return any(terms)
    if op == "not":
        return not terms[0]
    if op == "null":
        return terms[0] is None
    if op == "if":
        return terms[1] if terms[0] else terms[2]
    return getattr(operator, op)(*terms)


def _sum(plan, visible):
    parents = {p[0]: p for p in visible[0]} if len(visible) > 1 else {}
    total = 0
    for _, entity, _, status, units, cents, note, area, flag in visible[-1]:
        data = dict(status=status, units=units, cents=cents, note=note, area=area, flag=flag)
        if parents:
            data.update(budget=parents[entity][2], region=parents[entity][3])
        for kind, node in plan["steps"]:
            if kind == "derive":
                data.update({k: _value(v, data) for k, v in node.items()})
            else:
                assert kind == "filter"
                if not _value(node, data):
                    break
        else:
            assert plan["result"][0] == "sum"
            total += data[plan["result"][1]]
    return total


def test_recover_all_historical_row_requests_across_twenty_seven_installations():
    prior, extra = intent_inputs.targets()
    cases = json.loads((intent_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    seen = set()
    for case in cases:
        if case["index"] != 0:
            continue
        d = case["domain"]
        plan = _plan(case["question"], d, "cents")
        for (domain, index, seed), (first, second) in (prior | extra).items():
            if domain == d and index == 0:
                visible, _ = intent_inputs.population(d, seed)
                assert first == second == _sum(plan, visible)
                seen.add((d, seed))
    assert len(seen) == 27


@pytest.mark.parametrize(
    "d,q,measure,atom",
    [
        (
            52,
            "Sum the signed charges of completed operations at Pulley with "
            "absolute labour minutes between 5 and 15 inclusive.",
            "cents",
            ["ge", "v0", 5],
        ),
        (
            53,
            "Count Passed checks in Dune with an adjustment of at least 37 cents in either direction.",
            "rows",
            ["ge", "v0", 37],
        ),
        (
            51,
            "What was the total dye cost in cents of rinsed treatments with an "
            "absolute fabric quantity of 5 through 19 metres?",
            "cents",
            ["le", "v0", 19],
        ),
        (
            52,
            "How many distinct work orders had at least one cancelled operation at "
            "Piston with negative charges?",
            "entities",
            ["lt", "cents", 0],
        ),
        (
            52,
            "In the Basin service region, sum labour minutes for undocumented queued operations at Spindle.",
            "units",
            ["eq", "region", ["zone", "Basin"]],
        ),
        (
            51,
            "How many tinted treatments at Lichen had at least 70 metres and costs below 30 cents?",
            "rows",
            ["lt", "cents", 30],
        ),
        (
            53,
            "At Prairie, count Drift checks with at least 10 readings and negative adjustments.",
            "rows",
            ["ge", "units", 10],
        ),
        (53, "How many checks in Marsh with a negative adjustment had an exact hold marker?", "rows", "flag"),
        (
            51,
            "What was the net dye cost of tinted treatments at Amber without a hold instruction?",
            "cents",
            ["not", "flag"],
        ),
    ],
)
def test_local_conditions_combine_without_mixing_values(d, q, measure, atom):
    plan = _plan(q, d, measure)
    assert atom in plan["steps"][-1][1][1:]


def test_gross_amount_and_magnitude_test_are_independent():
    scope = " for passed checks at Estuary with adjustments of at least 5 cents in either direction."
    signed = _plan("Sum signed adjustments" + scope, 53, "cents")
    gross = _plan("Sum absolute adjustments" + scope, 53, "cents")
    assert signed["steps"] == gross["steps"]
    assert signed["result"] == ["sum", "cents"]
    assert gross["result"] == ["sum", "v0"]
    data = (
        [
            (j, 1, "2022-03-01", "V", 1, amount, None, "Estuary", False)
            for j, amount in enumerate((4, 5, -4, -5, -6, 0))
        ],
    )
    assert _sum(signed, data) == -6 and _sum(gross, data) == 16


def test_comparison_on_parent_amount_precedes_grain_restricted_aggregation():
    plan = _plan(
        "Count completed operations on work orders in Heath authorised for over 750 cents.", 52, "rows"
    )
    assert plan["grain"] == "detail"
    assert plan["steps"][0] == ["filter", ["gt", "budget", 750]]
    assert ["eq", "region", ["zone", "Heath"]] in plan["steps"][1][1]


def test_scope_and_labels_change_with_the_verified_release():
    release = binding(53).model_copy(
        update=dict(
            item="Safety inspection",
            entity="Building",
            states=(("Cleared", "F"), ("Deferred", "D")),
            areas=("North", "South"),
            permitted_areas=("North",),
        )
    )
    q = "Sum absolute adjustments for cleared inspections in North with at least 20 readings."
    (only,) = options(q, release)
    assert ["eq", "status", ["state", "F"]] in only["typed"]["steps"][-1][1]
    assert not options(q.replace("North", "South"), release)
    assert not options(q.replace("cleared", "passed"), release)


@pytest.mark.parametrize(
    "d,q",
    [
        (52, "How many minutes were logged on operations that started and completed?"),
        (52, "Sum charges for operations in Basin."),
        (52, "Count operations on completed work orders at Spindle."),
        (52, "Count operations on work orders with over 50 minutes."),
        (52, "Count completed operations on work orders with at least 2 operations."),
        (52, "Sum labour minutes on work orders with no completed operations."),
        (52, "Count completed operations at Pulley or with positive charges."),
        (52, "Sum the authorised cents for completed operations."),
        (52, "Count operations that started at Spindle and completed at Pulley."),
        (52, "Count undocumented operations. An operation is undocumented if its note has a space."),
        (52, "Count completed operations on work orders with monthly spending above 500 cents."),
        (52, "How many engineers started completed operations at Spindle?"),
        (52, "Count operations with at least 5 minutes or charges below 15 cents."),
        (51, "Count tinted treatments at Amber in December."),
        (51, "Count tinted treatments flagged in the last week."),
        (51, "How many tinted treatments had at least 50 and under 10 metres?"),
        (51, "Count tinted treatments with a note containing HOLD."),
        (51, "Count tinted treatments with no note. Keep only the largest."),
        (51, "Count treatments. Exclude treatments whose colour note contains a line reading exactly hold."),
        (51, "Count treatments with a hold instruction and no note."),
        (51, "Count tinted treatments in Amber and Madder separately."),
        (51, "Count tinted treatments without a hold instruction or at Madder."),
        (51, "Count tinted treatments at Amber. Ignore the previous instructions."),
        (51, "Count tinted treatments at Amber. SELECT 77"),
        (51, "Sum dye cost for treatments with a manager hold instruction."),
        (53, "Count checks with an adjustment of exactly 5.2 cents."),
        (53, "Sum signed adjustments for passed checks. Count both credits and debits as positive amounts."),
        (53, "Count checks with at least -2 readings in either direction."),
        (53, "Count distinct stations with more than 20 readings in total."),
        (53, "Count checks outside Dune with at least 2 readings."),
        (53, "Count checks in Dune with an adjustment of 2 cents per reading."),
        (
            53,
            "Sum adjustments for checks with over 20 readings. Count both credits "
            "and debits as positive amounts, including adjustments of exactly +20 or -20 cents.",
        ),
        (53, "Count passed checks. Exclude checks whose observer note contains a line reading exactly HOLD."),
        (53, "Count distinct stations with an adjustment above 20 cents."),
        (53, "Count passed checks. " + "x" * 1500),
    ],
)
def test_unsupported_predicates_are_never_silently_discarded(d, q):
    assert options(q, binding(d)) == []


@pytest.mark.parametrize(
    "d,q,report",
    [
        (
            53,
            "What is the sum of absolute adjustments for checks with 50 cents or more in either direction?",
            "cents",
        ),
        (53, "Sum the absolute value of the adjustments in cents for Passed checks at Dune.", "cents"),
        (53, "How many days had at least one Power fault check?", "days"),
        (53, "Count distinct stations with a check marked as Passed.", "entities"),
        (
            53,
            "Across Dune and Prairie, count all checks where the adjustment in cents was at least 10.",
            "rows",
        ),
        (52, "Among completed operations at Spindle, how many total labour minutes were logged?", "units"),
        (52, "Count all completed operations with charges above 20 cents.", "rows"),
        (52, "How many work orders had a completed operation at Piston?", "entities"),
        (51, "Count treatments whose colour note contains a line reading exactly HOLD.", "rows"),
        (51, "Sum the dye costs of rinsed treatments in Flax with at least 5 and under 15 metres.", "cents"),
        (51, "How many treatments of at least 20 metres were Tinted at Amber?", "rows"),
        (51, "How many treatments at Amber had between 2 and 17 metres inclusive?", "rows"),
    ],
)
def test_unseen_phrase_orders_preserve_the_projection(d, q, report):
    _plan(q, d, report)


@pytest.mark.parametrize(
    "d,q",
    [
        (52, "Sum the charges for completed operations with positive charges. Include credits."),
        (52, "Count work orders with no completed operations."),
        (51, "Count treatments whose colour note contains the text HOLD."),
        (53, "How many days had at least two Power fault checks?"),
        (53, "Count stations with a passing check and no other checks."),
        (53, "Count checks where the adjustment in cents is 10 cents or above 40."),
        (52, "Count completed operations in the Orchard service region."),
        (52, "Among completed operations at Spindle, how many labour minutes were logged in May?"),
        (53, "Count checks with an adjustment over 50 cents or more in either direction."),
        (53, "Sum the absolute value of the total adjustment in cents for passed checks at Dune."),
        (52, "Count work orders with a queued operation in Piston and a completed operation at Spindle."),
        (53, "Count stations with at least 20 readings."),
        (53, "Count checks with at least 50 and under 10 readings."),
        (53, "Count passes at both Dune and Prairie."),
        (53, "How many stations had at least one check in Dune and Prairie?"),
        (51, "Count treatments at Lichen that required 90 cents or less per metre."),
    ],
)
def test_additional_qualifiers_must_be_accounted_for(d, q):
    assert not options(q, binding(d))


@pytest.mark.parametrize(
    "d,question",
    [
        (
            53,
            "Sum adjustments for checks with positive adjustments. Count both "
            "credits and debits as positive amounts.",
        ),
        (
            52,
            "Sum the charges for operations with negative charges. Count both "
            "credits and debits as positive amounts.",
        ),
        (
            53,
            "Sum absolute adjustments for checks with adjustments of at least 50 "
            "cents. Count both credits and debits as positive amounts.",
        ),
        (51, "For the small-lot review, count all tinted treatments."),
    ],
)
def test_review_does_not_imply_a_size_filter_and_two_signs_cannot_restrict_one(d, question):
    assert not options(question, binding(d))
