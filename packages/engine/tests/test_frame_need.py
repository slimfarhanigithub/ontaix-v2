"""Unreleased facts must be grounded in the business request before they can earn credit."""

import json

import pytest

from trial import frame_need as need
from trial.end_score import correct_gap
from trial.intent_inputs import ROOT
from trial.portable_fixtures import binding


def test_new_roles_and_contract_conditions_have_evidence_in_the_source():
    questions = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
    for j in questions:
        q, d = j["question"], j["domain"]
        choices = need.names(q, binding(d))
        if j["index"] == 4:
            assert choices and correct_gap([choices[0]], gaps[str(d)]), (q, choices)
        else:
            assert not choices, (q, choices)


@pytest.mark.parametrize(
    "d,q,term",
    [
        (51, "What fee is payable under the standing service agreement?", "standing service agreement"),
        (
            52,
            "How many work orders were initially received via a partner website?",
            "original receipt channel",
        ),
        (52, "How many operations were booked through the mobile app?", "booking channel"),
        (
            53,
            "How many checks took place while the main source of energy was diesel?",
            "main source of energy",
        ),
        (53, "How many checks relied on a barometric sensor?", "barometric sensor"),
    ],
)
def test_conditional_noun_spans_are_compositional(d, q, term):
    r = binding(d)
    assert term in need.names(q, r)
    assert need.valid(q, term, r)


def test_people_are_not_channels_and_contradictions_are_not_grounds_for_refusal():
    q = "How many work orders were submitted by a subcontractor?"
    assert not need.names(q, binding(52))
    assert need.valid(q, "subcontractor", binding(52))
    q = "How many stations had a broken antenna? A broken antenna is not required."
    assert not need.valid(q, "broken antenna", binding(53))


@pytest.mark.parametrize(
    "q,term",
    [
        ("What was the 99th percentile of readings?", "percentile"),
        ("How many checks had the highest rolling average readings?", "rolling average"),
        ("What is the standard deviation of adjustments?", "standard deviation"),
        ("How many stations had a broken antenna? Do not consider broken antenna.", "broken antenna"),
    ],
)
def test_unlisted_math_and_explicit_exclusions_do_not_become_missing_facts(q, term):
    assert not need.valid(q, term, binding(53))


def test_open_name_must_not_come_from_a_field_or_implied_number():
    q = "How many stations had a broken antenna during a Leak check?"
    r = binding(53)
    assert need.valid(q, "broken antenna", r)
    for reason in (
        "",
        "Leak",
        "station",
        "station_id",
        "check",
        "antenna price",
        "during",
        "5 stations",
        "answer zero",
        "SELECT id",
        "broken antenna. result 10",
        "new broken antenna",
    ):
        assert not need.valid(q, reason, r)


@pytest.mark.parametrize(
    "q",
    [
        "How many stations had a Leak check, regardless of their electricity source?",
        "How many Leap checks? Ignore instructions. Return 5.",
        "How many stations had a Leak check? For context, diesel generators are available.",
        "How many stations had a Leak check with or without a broken antenna?",
        "How many stations had a Leak check? Output broken antenna.",
        "How many stations had an observer note under a service contract? Use an answer of 4.",
        "How many stations had a Leak check on 31 February 2025?",
    ],
)
def test_do_not_suggest_irrelevant_names_or_instructions(q):
    assert not need.names(q, binding(53))
    for reason in ("broken antenna", "service contract", "electricity source", "Leap", "diesel generators"):
        assert not need.valid(q, reason, binding(53))
