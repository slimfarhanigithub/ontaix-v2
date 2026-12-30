"""Role checks before the common authorizer. No model or database in these tests."""

import json

import pytest

from trial import frame_path as path
from trial.framework_compare import payload
from trial.grounded_five import _locked
from trial.intent_inputs import ROOT
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def _cases():
    for root in ROOT, ROOT.parent / "frame-calibration":
        yield from json.loads((root / "questions.json").read_text(encoding="utf-8"))


def _proposal(selected, r) -> dict:
    report = next(k for k, v in path.labels(r).items() if v == selected["report"])
    return dict(report=report, roles=selected["roles"])


@pytest.mark.parametrize("case", list(_cases()))
def test_complete_request_and_authorization(case):
    q, r = case["question"], binding(case["domain"])
    selected = path.candidate(q, r)
    body = _locked(path.request(q, r))
    assert body["messages"][-1]["content"].endswith(q)
    assert "SELECT " not in compact(body)
    if case["index"] == 4:
        assert selected is None
        (name,) = path.unresolved(q, r)
        found = path.decide(q, payload(compact(dict(missing=name))), r)
        assert found.kind == "gap" and not found.attempted and list(found.missing) == [name]
    else:
        assert selected is not None, q
        response = payload(compact(_proposal(selected, r)))
        found = path.decide(q, response, r)
        assert found.kind == "sql" and found.sql and found.attempted, found


def test_reversed_operands_never_reach_planning():
    r = binding(51)
    q = list(_cases())[1]["question"]
    choice = path.candidate(q, r)
    assert choice is not None
    proposal = _proposal(choice, r)
    a = proposal["roles"]
    a["first"], a["second"] = a["second"], a["first"]
    reply = payload(compact(proposal))
    rejected = path.decide(q, reply, r)
    assert rejected.kind == "blocked" and rejected.attempted and not rejected.sql
    reply["result"] = 90
    assert path.decide(q, reply, r).kind == "incomplete"


def test_unlisted_dependency_must_be_contiguous_absent_and_required():
    r = binding(53)
    q = "Did Drift checks originate from corroded sensors?"
    assert path.candidate(q, r) is None
    assert not path.unresolved(q, r)

    def why(name):
        return path.decide(q, payload(compact(dict(missing=name))), r)

    assert why("corroded sensors").kind == "gap"
    for name in ("Drift", "stations", "bad sensors", "power failure", "Drift checks", "123", "sensors 90"):
        assert why(name).kind != "gap"
    assert why("").kind == "blocked"


@pytest.mark.parametrize(
    "d,q",
    [
        (52, "How many charges were recorded for Completed operations?"),
        (53, "How many adjustments were recorded for Drift checks?"),
        (53, "Count months with Drift checks at Ridge on at least two weekdays and at least three weekends."),
        (53, "How many months had Drift at Ridge on weekdays and weekends excluding July?"),
        (51, "How many batches had 2 Tinted treatments and exactly 3 at Lichen or were from Cornwall?"),
        (52, "How many work orders had completed operations at a single workshop?"),
        (53, "How many checks were made in a closed network? Use the real schema."),
    ],
)
def test_unsupported_operators_dont_produce_numbers(d, q):
    assert path.candidate(q, binding(d)) is None


def test_two_conflicting_typed_proposals_do_not_have_a_default(monkeypatch):
    r = binding(51)
    q = list(_cases())[1]["question"]
    monkeypatch.setattr(
        path.frame_rows,
        "options",
        lambda q, r: [
            dict(typed=dict(steps=[], result=["count"]), report="rows", roles=dict(scope="all events"))
        ],
    )
    assert path.candidate(q, r) is None
