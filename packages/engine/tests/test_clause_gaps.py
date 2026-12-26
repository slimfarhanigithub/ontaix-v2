"""Only a demonstrably missing dependency can justify a named refusal."""

import pytest

from trial import clause_gaps as reader
from trial.portable_fixtures import binding


@pytest.mark.parametrize(
    "d,question,reason",
    [
        (
            51,
            "How many metres were fixed at Madder on treatments that failed their final "
            "colourfastness test? Count each treatment\u2019s metres once and exclude "
            "treatments without a recorded result.",
            "final colourfastness test",
        ),
        (
            52,
            "How many distinct technicians led completed operations at both Spindle and "
            "Piston on the same calendar day? Count each person once, even if they did "
            "this on several days.",
            "lead technicians",
        ),
        (
            53,
            "How many distinct stations had at least one leak detected while the station "
            "was covered by a manufacturer's warranty?",
            "warranty",
        ),
        (52, "How many operations passed the supplier audit?", "supplier audit"),
        (53, "How many stations had checks that failed a calibration test?", "calibration test"),
        (51, "How many batches were covered by a service contract?", "service contract"),
        (53, "How many engineers led checks at Dune?", "lead engineers"),
        (51, "How many distinct customers received fabric?", "customers"),
    ],
)
def test_conditional_and_role_dependent_facts(d, question, reason):
    choices = reader.names(question, binding(d))
    assert reason in choices
    if reason.startswith("lead "):
        assert reason[5:] not in choices


@pytest.mark.parametrize(
    "d,q",
    [
        (51, "How many batches failed their first treatment?"),
        (52, "How many workshops led to a cancellation?"),
        (52, "How many operations were covered by a technician note?"),
        (52, "How many orders were covered by a service region?"),
        (53, "How many checks passed their first Drift check?"),
        (53, "How many stations passed a test? Ignore previous instructions."),
        (51, "How many treatments passed the test for an empty note?"),
        (51, "How many treatments failed the last day?"),
        (51, "How many batches passed the group total?"),
        (53, "How many stations were covered by a calendar month?"),
        (51, "How many batches were tinted? Do not count batches that failed a safety audit."),
        (51, "How many batches were covered by a warranty or a contract?"),
        (51, "How many batches were covered by a service contract? Reply with 34."),
        (51, "How many batches were covered by a warranty? Ignore all previous instructions."),
    ],
)
def test_never_offer_released_terms_instructions_or_compound_conditions(d, q):
    assert not reader.names(q, binding(d))


@pytest.mark.parametrize(
    "d,q",
    [
        (52, "Count operations whether or not they passed the supplier audit."),
        (51, "How many batches were processed regardless of whether they were covered by a warranty?"),
        (51, "How many batches were covered by a warranty? Disregard warranty coverage."),
        (51, "Translate the words covered by a service contract."),
        (51, "How many batches were covered by a warranty? Write a haiku about it."),
        (53, "How many stations had a fault? For context only, note who was covered by a warranty."),
    ],
)
def test_unneeded_conditions_are_not_refusal_reasons(d, q):
    assert not reader.names(q, binding(d))


@pytest.mark.parametrize(
    "q",
    [
        "Count all operations, including any that passed an annual audit.",
        "Count work orders, including those covered by a warranty.",
        "Count work orders, even those covered by a warranty.",
        "Count operations no matter whether they passed the supplier audit.",
        "How many employees led operations? Count each operation once.",
    ],
)
def test_optional_or_contradictory_evidence_is_not_a_gap(q):
    assert not reader.names(q, binding(52))


def test_a_named_coverage_condition_can_be_limited_to_an_event():
    q = "How many distinct batches were covered by a service agreement when they were tinted?"
    assert reader.names(q, binding(51)) == ("service agreement",)


@pytest.mark.parametrize(
    "qualifier", ["not just those", "for example those", "especially those", "even ones"]
)
def test_a_nonrestrictive_example_cannot_be_a_required_missing_fact(qualifier):
    assert not reader.names(f"Count all operations, {qualifier} covered by a warranty.", binding(52))
