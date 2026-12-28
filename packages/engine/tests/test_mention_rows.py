"""Each filter belongs to exactly one scope, sign and released field."""

import json

import pytest

from trial import mention_rows
from trial.portable_fixtures import binding
from trial.relation_program import widened
from trial.relation_terms import link
from trial.role_inputs import ROOT
from trial.role_path import _normalized


def attempt(q, domain=52):
    r = binding(domain)
    q = _normalized(q)
    return mention_rows.propose(q, link(q, r), r)


@pytest.mark.parametrize(
    "filename",
    [
        "role-five/questions.json",
        "semantic-five/questions.json",
        "relational-clauses/language-questions.json",
    ],
)
def test_known_row_variants_keep_all_scopes_and_the_requested_sum(filename):
    seen = set()
    for j in json.loads((ROOT.parent / filename).read_text(encoding="utf-8")):
        if j["index"] != 0:
            continue
        d = j["domain"]
        seen.add(d)
        p = attempt(j["question"], d)
        assert p is not None, j["question"]
        assert p["result"] == ["sum", "cents" if d == 51 else "units"]
        assert widened(p, binding(d))
        required = {51: ["not", "flag"], 52: ["ge", "day", "opened"], 53: ["not", ["exact", "note", "HOLD"]]}
        assert required[d] in list(predicates(p))
        if d == 52:
            assert p["steps"][0] == ["filter", ["gt", "budget", 0]]
            assert ["gt", "cents", 0] in list(predicates(p))
        else:
            assert (["ge", "units", 40] if d == 51 else ["lt", "cents", 0]) in list(predicates(p))
    assert seen == {51, 52, 53}


def predicates(plan):
    def descend(node):
        if type(node) is list:
            yield node
            for n in node:
                yield from descend(n)

    return descend(plan["steps"])


@pytest.mark.parametrize(
    "question",
    [
        "How many minutes were logged on orders with total charges over 40 cents?",
        "How many operations were logged for orders where all operations were completed?",
        "How many operations were logged for orders with only completed operations?",
        "How many operations were logged by region?",
        "How many minutes were recorded by work order?",
        "What was the total charge for completed operations? Include negative charges and positive charges.",
        "How many minutes were logged for orders where operations were cancelled?",
        "How many minutes were logged by workshop?",
        "How many minutes were logged for orders with operations in Pulley?",
        "How many minutes were recorded on orders with at least 5 minutes?",
        "How many minutes were logged for orders that had positive charges?",
        "How many labour minutes were logged for orders with a charge above 40 cents?",
        "How many minutes were logged for orders that had 0 operations?",
        "How many operations were logged in Pulley or at least 15 minutes long?",
        "How many operations were recorded in total for orders with only completed operations?",
        "How many labour minutes for each order?",
        "How many labour minutes were logged for work orders with a paused operation?",
        "How many operations were completed or took place in Pulley?",
        "How many minutes were logged on completed operations at Pulley or paused operations at Piston?",
        "How many operations were completed by a supervisor?",
        "How many operations had a charge other than 12 cents?",
        "How many operations were not completed?",
        "How many labour minutes for partially paid operations?",
        "How many labour minutes were logged on orders with a total of at least 40 minutes?",
        "How many labour minutes were logged on operations with negative charges and positive charges?",
        "How many operations occurred on or after the request day or in Pulley?",
        "How many minutes were logged before a completed operation?",
        "How many minutes were logged for orders without a positive authorised amount?",
        "How many minutes were logged on all but completed operations?",
        "How many minutes were recorded for all orders in the Basin region except those cancelled?",
        "How many operations had charges less than 10 cents and also under 8 cents?",
        "How many minutes were logged on completed operations with charges equal to zero or negative?",
        "How many operations were made by every workshop?",
        "How many operations had a negative or missing charge?",
        "How many minutes were logged on completed operations with a negative "
        "authorised amount in Pulley or a positive charge?",
        "How many minutes were logged in Pulley with positive credits?",
        "How many operations were completed in Basin?",
        "What was the total charge in cents and the total minutes?",
        "How many minutes were logged on operations for orders where the workshops were all in Basin?",
        "How many operations had charges between 4 and 10 cents?",
        "How many labour minutes were logged on operations with both Completed and Cancelled status?",
    ],
)
def test_incomplete_or_conflicting_conditions_are_refused(question):
    assert attempt(question) is None


@pytest.mark.parametrize(
    "q",
    [
        "What is the net dye cost in cents for treatments with a note containing HOLD?",
        "What is the net dye cost in cents for treatments that had no note?",
        "How many treatments had a note with a full line reading exactly HOLD and a second line?",
        "What is the net dye cost in cents for treatments at Amber and no treatments at Flax?",
        "How many treatments had the entire note exactly HOLD?",
    ],
)
def test_line_and_whole_note_are_not_interchangeable(q):
    assert attempt(q, 51) is None


@pytest.mark.parametrize(
    "d,q",
    [
        (
            53,
            "How many checks were logged, excluding checks whose entire observer note was exactly HOLD "
            "and whose adjustment was negative?",
        ),
        (52, "How many minutes were logged, excluding operations with zero or negative charges at Pulley?"),
        (51, "How many metres were recorded for batches without a treatment with a hold instruction?"),
        (51, "What is the net dye cost in cents of treatments that include negative dye costs?"),
        (52, "How many minutes were logged for completed orders?"),
        (52, "How many operations were logged for orders that each had over 40 minutes?"),
        (52, "How many minutes were recorded for orders that only had completed and cancelled operations?"),
        (52, "How many operations were logged by outcome?"),
        (52, "How many minutes were logged in Pulley and Piston individually?"),
        (52, "How many operations were completed in the Pulley region?"),
        (
            53,
            "How many readings were recorded on checks? Include missing notes and notes containing HOLD "
            "as part of a longer entry. Skip only notes equal to hold in full.",
        ),
        (
            52,
            "How many minutes were logged on orders with a positive authorised amount "
            "and a completed operation?",
        ),
        (
            52,
            "How many minutes were logged for orders with a positive authorised amount "
            "and no cancelled operations?",
        ),
        (
            52,
            "How many operations were logged at Pulley? Exclude operations with zero or negative "
            "charges and a positive authorised amount.",
        ),
    ],
)
def test_negation_groups_and_parent_scope(d, q):
    assert attempt(q, d) is None


def test_a_signed_guard_binds_to_the_input_not_the_output():
    q = "How many minutes were recorded for operations where the charge was below -17 cents?"
    p = attempt(q)
    assert p == {"grain": "detail", "steps": [["filter", ["lt", "cents", -17]]], "result": ["sum", "units"]}
    rev = attempt(q.replace("below -17", "at least 17"))
    assert rev and rev["steps"] == [["filter", ["ge", "cents", 17]]]
