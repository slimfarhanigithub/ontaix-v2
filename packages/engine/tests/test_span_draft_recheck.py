"""The second look of the comparison: a plan the comparison call refuses is shown the difference it
named once more, in the same conversation, where the position has a model call left.

A position has at most three model calls: the draft, the repair turn where one is taken, the
comparison, and the second look only with the call that is left. Only a reply of "the same" to
the second look admits the plan, and it is given on the rendering of exactly that statement; a
missing, malformed or other reply keeps the refusal. No redraft is ever admitted without its own
comparison. Nothing here calls a model.
"""

from __future__ import annotations

from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_prompt
from trial.framework_compare import payload
from trial.span_draft_model import text
from trial.span_draft_path import CHOSEN, MAX_CALLS, ONE_CALL, Checks, Path

TEXTILE = RELEASES["textile"]
QUESTION = "How many treatments are there, counted for this test only?"
VALID = '{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}'
NESTED = '{"plan": {"steps": []}, "answer": ["from", "rows", ["count"]], "empty": 0}'
DIFFERS = '{"same": false, "difference": "it counts rows of every process"}'
SAME = '{"same": true}'
RECHECKED = Checks(same=True, recheck=True)


class Calls:
    """A model that answers the comparison and the second look from two lists, and a repair turn
    with a valid plan; it keeps every request."""

    def __init__(self, first: str | None, again: str | None):
        self.first, self.again = first, again
        self.bodies: list[dict] = []

    def __call__(self, body: dict) -> dict | None:
        self.bodies.append(body)
        if body["max_completion_tokens"] != span_draft_prompt.SAME_TOKENS:
            return payload(VALID)
        reply = self.first if len(body["messages"]) == 2 else self.again
        return payload(reply) if reply is not None else None


def test_a_difference_is_looked_at_once_more_in_the_same_conversation() -> None:
    model = Calls(DIFFERS, SAME)
    found = Path(model, RECHECKED, naming="spans").decide(QUESTION, payload(VALID), TEXTILE)
    assert found.kind == "sql" and len(model.bodies) == 2
    first, again = model.bodies
    assert again["messages"][:2] == first["messages"]
    assert again["messages"][2] == dict(role="assistant", content=text(payload(DIFFERS)))
    assert again["messages"][3]["role"] == "user" and len(again["messages"]) == 4
    assert again == span_draft_prompt.recheck(first, DIFFERS)
    assert {k: v for k, v in again.items() if k != "messages"} == {
        k: v for k, v in first.items() if k != "messages"
    }


def test_only_the_same_on_the_second_look_admits_the_plan() -> None:
    for again in (
        '{"same": false, "difference": "still every process"}',
        None,
        "yes",
        '{"same": true, "x": 1}',
    ):
        model = Calls(DIFFERS, again)
        held = Path(model, RECHECKED, naming="periods").decide(QUESTION, payload(VALID), TEXTILE)
        assert held.kind == "blocked" and held.sql is None and len(model.bodies) == 2, again
    outcome = Path(
        Calls(DIFFERS, '{"same": false, "difference": "still"}'), RECHECKED, naming="periods"
    ).outcome(QUESTION, payload(VALID), TEXTILE)
    assert outcome.reasons == ("same: it counts rows of every process", "same again: still")
    # A first verdict of the same, or no verdict at all, has no second look.
    for first in (SAME, None, "yes"):
        model = Calls(first, SAME)
        Path(model, RECHECKED, naming="periods").decide(QUESTION, payload(VALID), TEXTILE)
        assert len(model.bodies) == 1, first


def test_no_second_look_without_a_call_left() -> None:
    assert MAX_CALLS == 3
    # Draft, repair turn and comparison: three calls.
    model = Calls(DIFFERS, SAME)
    held = Path(model, RECHECKED, repair=True, naming="periods").decide(QUESTION, payload(NESTED), TEXTILE)
    assert held.kind == "blocked" and len(model.bodies) == 2
    # Draft, comparison and the second draft: three calls.
    model = Calls(DIFFERS, SAME)
    both = Checks(same=True, second=True, recheck=True)
    assert Path(model, both, naming="periods").decide(QUESTION, payload(VALID), TEXTILE).kind == "blocked"
    assert sum(len(b["messages"]) == 4 for b in model.bodies) == 0
    # With the repair turn chosen but not taken, the call is left.
    model = Calls(DIFFERS, SAME)
    assert (
        Path(model, RECHECKED, repair=True, naming="periods").decide(QUESTION, payload(VALID), TEXTILE).kind
        == "sql"
    )


def test_the_second_look_is_part_of_the_chosen_checks_only() -> None:
    assert CHOSEN.recheck and CHOSEN.same and not ONE_CALL.recheck
    model = Calls(DIFFERS, SAME)
    assert (
        Path(model, Checks(same=True), naming="periods").decide(QUESTION, payload(VALID), TEXTILE).kind
        == "blocked"
    )
    assert len(model.bodies) == 1
    # Without the comparison there is nothing to look at again.
    model = Calls(DIFFERS, SAME)
    assert (
        Path(model, Checks(recheck=True), naming="periods").decide(QUESTION, payload(VALID), TEXTILE).kind
        == "sql"
    )
    assert not model.bodies
