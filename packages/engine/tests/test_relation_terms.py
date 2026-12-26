"""An inferred grammatical role never creates a new business fact."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial.portable_fixtures import binding
from trial.relation_terms import link, requested


@pytest.mark.parametrize(
    ("question", "expected", "report"),
    [
        (
            "How many completions were there on the request date?",
            "how many @s3 were there on the @opened ?",
            "rows",
        ),
        (
            "How many distinct request days had a cancellation?",
            "how many distinct @opened had a @s4 ?",
            "days",
        ),
        (
            "Among work orders with a cancellation, how many had no completions?",
            "among @entity with a @s4 , how many had no @s3 ?",
            "entities",
        ),
        (
            "How many distinct workshops logged a completed operation?",
            "how many distinct @area logged a @s3 @event ?",
            "areas",
        ),
        ("How many positive charges?", "how many positive @cents ?", None),
        ("How many cents in total were charged?", "how many @cents in total were charged ?", "cents"),
        ("How many Spindle and Pulley operations?", "how many @a0 and @a1 @event ?", "rows"),
        ("What is the net charge in cents from cancellations?", "what is the net @cents from @s4 ?", "cents"),
        ("How many approvals on the opening day?", "how many approvals on the opening day ?", None),
    ],
)
def test_role_links(question, expected, report):
    text = link(question, binding(52))
    assert text == expected
    assert requested(question, text) == report


def test_links_remain_relative_to_the_approved_vocabulary():
    r = binding(51)
    assert isinstance(r, EventRelease)
    custom = EventRelease.model_validate(
        dict(r.model_dump(), states=(("Dispatched", "A"), ("Rejected", "B"), ("Validated", "C")))
    )
    q = "How many rejections after a validation?"
    assert link(q, custom) == "how many @s1 after a @s2 ?"
    assert link(q, r) == "how many rejections after a validation ?"
    assert link("How many completed treatments?", custom) == "how many completed @event ?"


@pytest.mark.parametrize(
    "q",
    [
        "How many days and orders?",
        "How many cancellations and who approved them?",
        "How many people with an order?",
        "What was the payment to contractors in cents?",
        "How much tax was charged on each completed operation?",
        "How many distinct technicians?",
    ],
)
def test_unresolved_or_multiple_subjects(q):
    assert requested(q, link(q, binding(52))) is None


def test_supplementary_counting_instruction_is_not_a_second_measure():
    q = "Count the completed operations. Count each operation only once."
    assert requested(q, link(q, binding(52))) == "rows"
    q = "Count completed operations. Count operations at Piston."
    assert requested(q, link(q, binding(52))) is None


@pytest.mark.parametrize(
    ("q", "head"),
    [
        ("Count orders with any operations. Count each order at most once.", "entities"),
        ("Among work orders, how many had an operation at Piston?", "entities"),
        ("Count only operations at Spindle.", "rows"),
    ],
)
def test_unqualified_antecedents_and_imperatives(q, head):
    assert requested(q, link(q, binding(52))) == head
