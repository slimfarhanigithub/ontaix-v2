import pytest

from trial import frame_compare, frame_path, frame_rollup, frame_rows, frame_slots, frame_time
from trial.portable_fixtures import binding


@pytest.mark.parametrize(
    "d,q",
    [
        (52, "How many charges were recorded for Completed operations?"),
        (53, "How many adjustments were recorded for Drift checks?"),
    ],
)
def test_monetary_amount_needs_an_explicit_unit_for_many(d, q):
    assert not frame_rows.options(q, binding(d))


def test_multiple_weekdays_are_not_multiple_events():
    assert not frame_time.options(
        "Count months with Drift checks at Ridge on at least two weekdays and at least three weekends.",
        binding(53),
    )


@pytest.mark.parametrize("qualifier", ["for all stations", "across all networks", "for all networks"])
def test_mean_needs_a_matching_denominator(qualifier):
    q = "How many checks took place on days when their station handled more checks "
    q += f"than the daily average {qualifier} over active days?"
    assert not frame_rollup.options(q, binding(53))


def test_second_subject_cannot_be_converted_into_an_event_condition():
    q = "How many work orders had a Completed operation at Piston and have over 500 minutes?"
    assert not frame_rows.options(q, binding(52))


@pytest.mark.parametrize(
    "d,q",
    [
        (52, "How many charges were recorded for work orders with at least two Completed operations?"),
        (53, "On days with at least three Drift checks, how many adjustments were recorded?"),
    ],
)
def test_money_cannot_answer_a_count_with_group_thresholds(d, q):
    assert not frame_slots.options(q, binding(d))
    assert not frame_path.candidate(q, binding(d))


def test_local_status_does_not_limit_a_second_generic_test():
    q = "On how many work orders did Spindle log more completed operations than Pulley? "
    assert not frame_compare.options(q + "Require at least one operation at each workshop.", binding(52))
    assert frame_compare.options(
        q + "Require at least one completed operation at each workshop.", binding(52)
    )
    assert frame_compare.options(
        q + "Compare only Completed operations. Require an operation at each workshop.", binding(52)
    )
