"""Calendar questions bind the named endpoints, direction and actual release."""

import pytest

from trial import clause_calendar as reader
from trial.clause_program import widened
from trial.framework_compare import payload
from trial.portable_admission import assess
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def approved(question, d):
    r = binding(d)
    selected = reader.propose(question, r)
    assert selected is not None
    sql = widened(selected["typed"], r)
    reply = payload(compact(dict(answerable=True, sql=sql, missing=[])))
    decision = assess(dict(question=question, arm="native", skip=None), reply, None, r)
    assert decision.kind == "sql" and decision.sql == sql
    return selected


@pytest.mark.parametrize(
    "d,question,states,bounds",
    [
        (
            51,
            "How many fabric batches were last bleached two to five days before they were first tinted?",
            ("B", "T"),
            (2, 5),
        ),
        (
            52,
            "How many orders had their first completed operation 1 to 5 days "
            "after their first started operation?",
            ("C", "A"),
            (1, 5),
        ),
        (
            53,
            "How many stations had a first Drift check between 2 and 4 days after their first Passed check?",
            ("D", "V"),
            (2, 4),
        ),
        (
            51,
            "How many batches were first fixed one to three calendar days after they were "
            "first tinted, inclusive? Use the earliest date for each step across all dye "
            "houses and exclude batches missing either step.",
            ("X", "T"),
            (1, 3),
        ),
    ],
)
def test_first_or_last_milestones_use_two_independent_dates(d, question, states, bounds):
    result = approved(question, d)
    assert result["report"] == "entities"
    steps = result["typed"]["steps"]
    group = steps[0][2]
    assert group["v0"] == [
        "max" if "last" in question else "min",
        ["if", ["eq", "status", ["state", states[0]]], "day"],
    ]
    assert group["v1"] == ["min", ["if", ["eq", "status", ["state", states[1]]], "day"]]
    pair = ["v0", "v1"] if "before" in question else ["v1", "v0"]
    assert steps[1] == ["derive", {"v2": ["days", *pair]}]
    assert steps[2][1] == ["and", ["ge", "v2", bounds[0]], ["le", "v2", bounds[1]]]


@pytest.mark.parametrize(
    "question,offset",
    [
        (
            "How many work orders had their first completed operation in the calendar "
            "month immediately after the request month? Use the earliest completion date "
            "on each order, count January as the month after December, and skip orders "
            "with no completed operations.",
            1,
        ),
        ("Count work orders whose first cancelled operation was in the month before the request month.", -1),
        (
            "How many orders had their earliest queued operation in the next calendar "
            "month after the request date?",
            1,
        ),
    ],
)
def test_parent_calendar_uses_month_deltas_across_years(question, offset):
    result = approved(question, 52)
    assert result["report"] == "entities"
    assert result["typed"]["steps"][-1] == ["filter", ["eq", ["calendar_months", "opened", "v0"], offset]]


@pytest.mark.parametrize(
    "d,question,area",
    [
        (
            53,
            "In how many calendar months did Prairie checks record more readings in the "
            "last seven days of the month than in the first seven? Compare totals "
            "separately for each year and month, use the actual month end, and count a "
            "seven-day period with no checks as zero.",
            "Prairie",
        ),
        (
            51,
            "How many months did Amber treatments record more metres in the first 5 days "
            "than in the last 5 days?",
            "Amber",
        ),
        (
            53,
            "In how many months did Marsh checks record fewer readings in the last 3 days "
            "than in the first 3 days?",
            "Marsh",
        ),
    ],
)
def test_comparison_preserves_month_grain_and_location(d, question, area):
    result = approved(question, d)
    assert result["report"] == "months"
    steps = result["typed"]["steps"]
    assert steps[0] == ["filter", ["eq", "area", ["place", area]]]
    assert steps[1][1]["v0"] == ["month", "day"]
    assert steps[-1] == ["filter", ["lt" if "fewer" in question else "gt", "v3", "v4"]]


@pytest.mark.parametrize(
    "d,question",
    [
        (51, "How many batches were first bleached five to two days before they were first tinted?"),
        (
            51,
            "How many batches were first bleached two to five days before they were first tinted, exclusive?",
        ),
        (51, "How many batches were first bleached two to five working days before they were first tinted?"),
        (
            51,
            "How many batches were first bleached two to five days before they were first "
            "tinted? Only use Amber.",
        ),
        (
            52,
            "Count work orders whose first cancelled operation was in the quarter before the request month.",
        ),
        (
            52,
            "Count work orders whose first cancelled operation was in the month before "
            "the request month. Only include refunds.",
        ),
        (
            52,
            "Count work orders whose first cancelled operation was in the month before "
            "the request month. Count January as the month after December.",
        ),
        (
            53,
            "In how many months did Mesa checks record more readings in the first 3 days "
            "than in the last 3 days?",
        ),
        (
            53,
            "In how many months did Ridge checks record more readings in the last 50 days "
            "than in the first 50 days?",
        ),
        (
            53,
            "In how many months did Marsh checks record more readings in the first 3 days "
            "than in the first 6 days?",
        ),
        (53, "How many stations were first passed one to three days after they were first passed?"),
        (53, "How many stations had their first power fault within three days after the first leak?"),
    ],
)
def test_refuse_unsupported_semantics_instead_of_changing_the_question(d, question):
    assert reader.propose(question, binding(d)) is None


def test_a_cancelled_operation_does_not_assert_parent_cancellation():
    q = "How many orders were first cancelled one to two days after they were first paused?"
    assert reader.propose(q, binding(52)) is None
    explicit = (
        "How many orders had their first cancelled operation one to two days "
        "after their first paused operation?"
    )
    assert approved(explicit, 52)["report"] == "entities"
