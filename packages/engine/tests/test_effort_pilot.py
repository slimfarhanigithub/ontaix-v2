"""Audit the paired study without a provider, external connection or replaying SQL."""

import json
from itertools import product

import pytest


def test_settings_are_paired_on_every_question_and_reference():
    from trial.effort_requests import ARMS, EFFORT, freeze, own, schedule
    from trial.effort_truth import answers

    freeze()
    jobs = schedule()
    assert len(jobs) == 176
    for i in range(0, len(jobs), 8):
        group = jobs[i : i + 8]
        assert len({(j["domain"], j["question"], j["id"]) for j in group}) == 1
        assert {(j["arm"], j["effort"]) for j in group} == set(product(ARMS, EFFORT))
        for arm in ("native", "composed"):
            a, b = (own(j) for j in group if j["arm"] == arm)
            assert a == b
    keys = {j["id"]: answers(j) for j in jobs[::8]}
    numeric = [v for v in keys.values() if type(v[0]) is int]
    assert len(keys) == 22 and len(numeric) == 16
    assert all(len(v) == 4 and len(set(v)) > 1 for v in numeric)


def test_pilot_visibility_is_scoped_before_drafting():
    from trial.effort_data import DOMAINS, SEEDS, fixture
    from trial.effort_policy import screen

    for d, seed in product(DOMAINS, SEEDS):
        inputs, _ = fixture(d, seed)
        assert not {r[7] for r in inputs[-1]} & {"Fig", "Datefield", "Oak"}
        if d == 33:
            parents, children = inputs
            assert not any(p[3] == "West" for p in parents)
            assert {r[1] for r in children} < {p[0] for p in parents}
    for table, d in [("courses", 32), ("input_660", 33), ("field_visits", 33), ("restorations", 33)]:
        assert screen("SELECT COUNT(*) FROM memory.ops." + table, d) == "scope_or_binding"


def test_rejected_or_unknown_questions_cannot_trigger_source_access():
    from trial.effort_policy import capture, prepare

    raw = "SELECT COUNT(*) FROM memory.ops.input_660"
    bad = dict(domain=33, arm="langchain", question="All sessions?")
    record = capture(bad, {"sql": raw}, raw)
    assert record["attempted"] and record["hint"] is None and raw not in json.dumps(record)
    for arm, reply in [
        (
            "native",
            {
                "proposal": {
                    "answerable": True,
                    "sql": "SELECT COUNT(*) FROM memory.ops.courses",
                    "missing": [],
                }
            },
        ),
        ("composed", {"calculation": {"grain": "parent", "result": ["count"]}}),
        ("langchain", {"sql": "SELECT COUNT(*) FROM memory.ops.courses"}),
        ("llamaindex", {"sql": "SELECT COUNT(*) FROM memory.ops.courses"}),
    ]:
        answer = prepare(
            dict(bad, arm=arm), dict(reply=reply), True, lambda _: pytest.fail("Unexpected plan")
        )
        assert answer == {"failed": "unsupported"}


def test_effort_and_output_limits_are_bound_to_each_call():
    from trial.effort_rounds import check_efforts
    from trial.postgres_load import _sha
    from trial.suggestion_catalog import compact

    job = {"effort": "low"}
    sha = _sha("prompt")
    start = dict(
        index=0,
        effort="low",
        action="start",
        prompt_sha256=sha,
        setting_sha256=_sha(compact([sha, "low", 1200])),
    )
    end = dict(index=0, effort="low", action="end", reasoning=41, output=60)
    check_efforts([start, end], [job])
    for row in [
        dict(start, effort="none"),
        dict(start, prompt_sha256=_sha("new")),
        dict(end, reasoning=61),
        dict(end, reasoning=True),
        dict(end, effort="none"),
    ]:
        with pytest.raises(ValueError):
            check_efforts([row], [job])


def test_only_two_or_more_gains_without_greater_risk_pass_the_pilot_rule():
    from trial.effort_score import prefer_low

    def stage(n, wrong=0, false=0):
        base = dict(correct=4, misses={}, false_acceptance=0)
        low = dict(correct=n, misses=dict.fromkeys(range(wrong)), false_acceptance=false)
        return {"none": {"composed": base}, "low": {"composed": low}}

    assert prefer_low(stage(4), stage(6))
    assert not prefer_low(stage(6), stage(5))
    assert not prefer_low(stage(6, wrong=1), stage(6))
    assert not prefer_low(stage(4), stage(7, false=1))


def test_entire_paired_ledger_and_each_read_reproduce():
    from trial.effort_requests import ROOT
    from trial.effort_score import replay, report

    a, b, meters = replay(peers=False)
    assert len(a) == len(b) == 176 and meters["requests"] == 187
    assert meters["eur"] <= meters["peak"] <= 1.50
    assert all(not r["observed"] for r in b if not r["supported"])
    assert all(len(r["observed"]) in (0, 4) for r in b)
    actual = report(a, b, meters)
    assert actual["series_eur"] < 12
    assert json.loads(json.dumps(actual, allow_nan=False)) == json.loads(
        (ROOT / "results.json").read_text(encoding="utf-8")
    )
