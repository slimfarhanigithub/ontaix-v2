"""A value of the release written in another form is read as that value or nothing is offered.

The lexer links a state, a place or a parent region of one word by its capital. Written as a verb,
as a noun or in lower case ("the bleaching at Flax", "did Amber tint", "found a leak") the word is
plain, and it is a word of the release, so the qualifier rule lets it pass. A plan that leaves the
word unread then computes over every state: a figure for a wider question than the one asked.

`span_evidence_guard.named` gives the values such unread words name, and the candidate reader
lists only plans that use every one of them. `span_evidence_operators` reads a one-word state from
such a form where the form can only name the rows of that state; the plan must then restrict its
rows to it. Everywhere else nothing is offered.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES
from trial import span_evidence_choice_path, span_evidence_guard
from trial.framework_compare import payload
from trial.suggestion_catalog import compact

# (release, code of the state the question names, the question, whether a plan is listed)
NAMED: tuple[tuple[str, str, str, bool], ...] = (
    ("textile", "B", "What did the bleaching at Flax cost in total in 2025?", True),
    ("textile", "T", "How many metres did Amber tint in 2025?", True),
    (
        "weather",
        "W",
        "What is the total of adjustment cents for the checks at Marsh that found a leak in 2025?",
        True,
    ),
    ("clinic", "X", "How many tests did Riverside cancel in 2025?", True),
    ("freight", "H", "How many pallets were held at Quay in 2025?", False),
    ("parcel", "S", "How many grams went through sorting at Corby in 2025?", False),
    ("maintenance", "C", "How many operations at Spindle completed in 2025?", False),
)


def _statements(release: str, question: str) -> list[str]:
    """The statement behind every calculation the candidate path offers for a question."""
    r = RELEASES[release]
    body = span_evidence_choice_path.request(question, r)
    out: list[str] = []
    for form in body["response_schema"]["oneOf"]:
        assert "plan" not in form.get("properties", {})
        for identity in form.get("properties", {}).get("choice", {}).get("enum", ()):
            decided = span_evidence_choice_path.decide(question, payload(compact(dict(choice=identity))), r)
            assert decided.kind == "sql" and decided.sql
            out.append(decided.sql)
    return out


@pytest.mark.parametrize("case", NAMED, ids=[f"{c[0]}-{c[1]}" for c in NAMED])
def test_a_state_named_in_another_form_is_in_every_offered_plan_or_nothing_is_offered(
    case: tuple[str, str, str, bool],
) -> None:
    release, code, question, listed = case
    statements = _statements(release, question)
    assert bool(statements) is listed
    assert all(f"'{code}'" in sql for sql in statements)


@pytest.mark.parametrize(
    ("release", "word", "state"),
    [
        ("textile", "bleaching", "Bleached"),
        ("textile", "tint", "Tinted"),
        ("weather", "leak", "Leak"),
        ("hotel", "deferring", "Deferred"),
        ("parcel", "sorting", "Sorted"),
    ],
)
def test_a_form_of_a_one_word_state_names_that_state(release: str, word: str, state: str) -> None:
    found = span_evidence_guard.state_named(word, RELEASES[release])
    assert found is not None and found[0] == state


@pytest.mark.parametrize(
    ("release", "word"),
    [
        ("textile", "treatment"),  # a word of the item noun
        ("textile", "cost"),  # a word of a field name
        ("weather", "signal"),  # a word of a state written in two words
        ("textile", "weekly"),  # a word of no value
        ("weather", "hold"),  # a word of the marker
    ],
)
def test_a_word_of_a_noun_of_a_field_or_of_no_one_word_state_names_no_state(release: str, word: str) -> None:
    assert span_evidence_guard.state_named(word, RELEASES[release]) is None


def test_two_states_named_in_another_form_are_both_in_every_offered_plan() -> None:
    question = "How many checks at Marsh found a leak or a drift in 2025?"
    for sql in _statements("weather", question):
        assert "'W'" in sql and "'D'" in sql


def test_a_state_form_that_qualifies_a_noun_the_release_does_not_hold_lists_nothing() -> None:
    question = "What is the total dye cost of treatments with a fixed fee at Amber in 2025?"
    assert _statements("textile", question) == []
