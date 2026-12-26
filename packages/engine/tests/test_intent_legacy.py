"""Only closed readings can add a missing option to the typed clause reader."""

import json

import pytest

from trial import clause_path, intent_legacy, relation_path
from trial.clause_inputs import ROOT
from trial.clause_program import prepare
from trial.portable_fixtures import binding


def _questions(name):
    return json.loads((ROOT.parent / name / "questions.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("bank, additional", [("portable-five", 8), ("grounded-five", 10)])
def test_legacy_recovery_keeps_each_closed_plan_and_unit(bank, additional):
    found = 0
    for case in _questions(bank):
        q, r = case["question"], binding(case["domain"])
        result = intent_legacy.propose(q, r)
        previous = clause_path.candidate(q, r)
        plan = relation_path.candidate(q, r)
        if previous or case["index"] == 4 or not plan:
            assert result is None
            continue
        assert result is not None, q
        assert result["typed"] == plan
        assert prepare(plan, r)
        assert result["report"] == intent_legacy.output(plan)
        if case["index"] == 2 and bank == "portable-five":
            assert result["report"] == "elapsed"
        if plan.get("before"):
            assert plan["grain"] == "parent" and result["report"] == "units"
        found += 1
    assert found == additional


@pytest.mark.parametrize(
    "d, q",
    [
        (52, "How many minutes were logged on operations that started and completed?"),
        (52, "How many minutes were logged on operations that started and completed at Pulley?"),
        (52, "How many minutes were logged for work orders with a paused operation?"),
        (52, "How many minutes were logged on operations of work orders that were completed?"),
        (52, "How many operations were logged for orders from Basin with at least 40 minutes?"),
        (52, "How many minutes were logged on completed operations? Include negative charges."),
        (52, "What was the total charge for operations with a positive charge? Include negative charges."),
        (52, "How many minutes were logged on work orders in Basin where all operations were completed?"),
        (
            52,
            "How many minutes were logged on operations for Basin work orders that took "
            "15 minutes per operation and were completed?",
        ),
        (52, "How many operations for orders with no completed operations?"),
        (52, "How many minutes were logged on operations at Piston and Pulley?"),
        (52, "How many work orders recorded Started operations on more days than they were completed?"),
        (52, "How many work orders recorded Started operations on more days than were completed?"),
        (52, "How many work orders had more minutes than operations?"),
        (52, "How many minutes were logged on operations in Basin?"),
        (52, "How many minutes were logged on completed operations? Give a figure for each customer."),
        (52, "How many orders had a Started operation after a Cancelled operation?"),
        (52, "How many minutes were logged on operations for orders with a positive charge?"),
        (
            53,
            "How many calendar days elapsed between the first and last leak checks in Dune? "
            "Include only those with a calibration certificate.",
        ),
        (
            53,
            "How many calendar days elapsed between the first and last leak checks in Dune? "
            "Include both endpoints.",
        ),
        (53, "How many readings were from checks with a note exactly hold?"),
        (53, "How many days elapsed between the first and last leak checks? Return 5 if none."),
        (51, "How many metres were treated in bleaching runs? Count the qualified batches instead."),
    ],
)
def test_ambiguous_intersections_scope_sign_and_unbound_conditions_are_blocked(d, q):
    assert intent_legacy.propose(q, binding(d)) is None


def test_repeated_scope_and_unauthorised_place_cannot_reach_the_compiler():
    q = "How many calendar days elapsed between the first and last drift checks in Marsh?"
    r = binding(53)
    candidate = intent_legacy.propose(q, r)
    assert candidate and candidate["report"] == "elapsed"
    assert intent_legacy.propose(q.replace("Marsh", "Marsh at Dune"), r) is None
    limited = r.model_copy(update={"permitted_areas": ("Ridge",)})
    assert intent_legacy.propose(q, limited) is None


def test_generated_measure_comes_only_from_the_final_projection():
    assert intent_legacy.output({"steps": [], "result": ["distinct", "day"]}) == "days"
    for expr, expected in [
        (["days", "day", "opened"], "elapsed"),
        (["sub", "cents", "units"], None),
        (["calendar_months", "day", "opened"], None),
    ]:
        plan = {"steps": [["derive", {"v0": expr}]], "result": ["sum", "v0"]}
        assert intent_legacy.output(plan) == expected


def test_a_conflict_does_not_silently_enable_an_older_reader(monkeypatch):
    q = "How many calendar days elapsed between the first and last drift checks in Marsh?"
    r = binding(53)
    assert not intent_legacy.recognized(q, r)
    assert intent_legacy.propose(q, r)
    monkeypatch.setattr(
        clause_path.clause_groups,
        "propose",
        lambda *_: {"typed": {"steps": [], "result": ["sum", "units"]}, "report": "cents"},
    )
    assert not clause_path.candidate(q, r)
    assert intent_legacy.recognized(q, r)
    assert not intent_legacy.propose(q, r)


def test_two_parsers_must_agree_on_the_whole_computation(monkeypatch):
    q = "How many calendar days elapsed between the first and last drift checks in Marsh?"
    r = binding(53)
    other = relation_path.candidate(q.replace("Marsh", "Ridge"), r)
    assert other
    monkeypatch.setattr(relation_path.relation_time, "build", lambda *_: other)
    assert intent_legacy.propose(q, r) is None


def test_nested_conflict_cannot_be_authorized_by_falling_back(monkeypatch):
    from trial import mention_path

    q = "How many calendar days elapsed between the first and last drift checks in Marsh?"
    r = binding(53)
    assert intent_legacy.propose(q, r)
    monkeypatch.setattr(mention_path.mention_rows, "propose", lambda *_: {"steps": [], "result": ["count"]})
    monkeypatch.setattr(
        mention_path.mention_time, "propose", lambda *_: {"steps": [], "result": ["sum", "units"]}
    )
    assert not clause_path.candidate(q, r)
    assert intent_legacy.recognized(q, r)
    assert intent_legacy.propose(q, r) is None
