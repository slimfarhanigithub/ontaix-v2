"""Do not promote isolated labels to a complete row filter."""

import pytest

from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.role_path import decide, request
from trial.suggestion_catalog import compact


@pytest.mark.parametrize(
    "q",
    [
        "Count operations not in Pulley",
        "Count operations for orders in Basin that had a paused operation",
        "How many minutes per completed operation?",
        "What was the charge for each paused operation?",
        "Count operations excluding negative charges",
        "How many operations were completed in Pulley or paused in Piston?",
        "How many operations were completed after a paused operation?",
        "How many orders had zero completed operations?",
        "How many orders had a total of at least 8 minutes?",
        "How many operations with positive charges happened in Pulley or were completed?",
        "Count orders with completed and cancelled operations.",
        "Find the total charge for completed operations, excluding operations at Pulley.",
        "Count operations with positive charges but without a positive authorised amount.",
        "How many operations happened on more than one day?",
        "Count only operations in Piston for orders with any completed operation.",
        "Count the operations that had just one minute.",
        "How many labour minutes in total per order?",
        "How many operations were performed for orders with exactly one cancelled operation?",
        "What was the total charge in cents for each work order?",
        "How many operations were recorded for orders with a paused operation?",
        "How many minutes were recorded for orders that had a completed operation?",
        "How many operations for orders with no completed operations?",
        "How many operations were completed at Pulley and paused at Piston?",
    ],
)
def test_unconsumed_scope_cannot_authorize_a_row_filter(q):
    r = binding(52)
    body = request(q, r)
    choices = {next(iter(it["properties"])) for it in body["response_schema"]["oneOf"]}
    assert "rows" not in choices
    decision = decide(q, payload('{"rows":""}'), r)
    assert decision.attempted and not decision.sql


def test_unambiguous_group_count_after_multiple_sentences():
    q = (
        "For each work order, compare the number of different workshops that completed it with "
        "the number of different workshops that paused it, treating an absent outcome as zero workshops. "
        "Count each order once if the paused count is strictly higher."
    )
    spec = dict(left="P", right="C", relation="gt", measure="area", required="none")
    r = binding(52)
    assert decide(q, payload(compact(dict(groups=spec))), r).sql
    assert not decide(q, payload(compact(dict(groups=dict(spec, relation="lt")))), r).sql


def test_negative_threshold_does_not_invert_the_next_boolean():
    q = "How many checks had no more than 8 readings with an observer note that was exactly HOLD?"
    assert decide(q, payload(compact(dict(rows="units<=8 AND flag"))), binding(53)).sql
    assert not decide(q, payload(compact(dict(rows="units<=8 AND NOT flag"))), binding(53)).sql


def test_exclude_nonpositive_with_signed_amount():
    q = (
        "Start with Basin and Heath orders authorised for more than zero. Sum the labour minutes "
        "for operations that Piston or Pulley recorded as Paused on or after the request day, "
        "excluding operations with zero or negative charges."
    )
    where = (
        "region in ('Heath','Basin') and area in ('Pulley','Piston') and status='P' and "
        "charge_cents > 0 and authorised_cents > 0 and day >= opened"
    )
    assert decide(q, payload(compact(dict(rows=where))), binding(52)).sql
    assert not decide(
        q, payload(compact(dict(rows=where.replace("charge_cents >", "charge_cents <")))), binding(52)
    ).sql


def test_line_marker_and_missing_notes_are_not_negated_by_a_threshold():
    q = (
        "Add up the signed dye costs in cents for Bleached treatments. Apply the 28-metre minimum to "
        "each treatment individually and exclude any treatment with HOLD on a line by itself. "
        "Keep negative costs and rows without a colour note."
    )
    where = "status='B' AND units>=28 AND NOT flag"
    assert decide(q, payload(compact(dict(rows=where))), binding(51)).sql
    assert not decide(q, payload(compact(dict(rows=where.replace("NOT ", "")))), binding(51)).sql
