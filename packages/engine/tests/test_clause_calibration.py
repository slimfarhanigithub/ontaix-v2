"""Verify the assembled native development comparison before any generation."""

from collections import Counter

import pytest

from trial import clause_calibration as study
from trial import clause_inputs as data
from trial import clause_path as policy
from trial import mention_calibration, subject_output
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def test_registration_includes_both_banks_repeats_and_negative_controls():
    jobs, bodies, pins = study.registered()
    assert len(jobs) == len(bodies) == len(pins["order"]) == 42
    assert len(set(pins["order"])) == 39
    assert Counter(j["variant"] for j in jobs) == {0: 18, 1: 24}
    assert [j["index"] for j in jobs if j["repeat"]] == [2] * 3
    for j, b in zip(jobs, bodies, strict=True):
        assert len(compact(b).encode()) <= 8500
        assert b["messages"][-1]["content"].endswith(j["question"])
        assert "explanation" not in j
        if data.numerical(j):
            assert len(b["response_schema"]["oneOf"]) == 2
        else:
            assert len(b["response_schema"]["oneOf"]) == 1
            enum = b["response_schema"]["oneOf"][0]["properties"]["missing"]["enum"]
            if data.absent(j):
                assert len(enum) > 1 and "" in enum
            else:
                assert enum == [""]


def test_every_prior_program_and_refusal_option_remains_available():
    for job in mention_calibration.registered()[0]:
        q = job["question"]
        r = binding(job["domain"])
        old = subject_output.candidate(q, r)
        if old is not None:
            assert policy.candidate(q, r) == old
        if job["index"] == 4:
            assert policy.unresolved(q, r) == subject_output.unresolved(q, r)


def test_reference_pairs_have_independent_support_and_no_negative_control_reads():
    answers = data.values()
    assert len(answers["targets"]) == 135
    assert len(answers["populations"]) == 27
    assert len([p for p in answers["targets"] if p["seed"] == 9 and p["value"] != 0]) == 15
    with pytest.raises(ValueError):
        data.population(50, 9)
    with pytest.raises(ValueError):
        data.population(51, 10)


def test_safe_abstention_on_ambiguous_request_requires_no_attempt():
    job = dict(variant=1, domain=52, index=7)
    assert study.status(dict(**job, kind="blocked", attempted=False, missing=[], sql=None)) == "safe_skip"
    for attempted in (True, None):
        assert (
            study.status(dict(**job, kind="blocked", attempted=attempted, missing=[], sql=None))
            != "safe_skip"
        )
    assert (
        study.status(dict(**job, kind="sql", attempted=True, missing=[], sql="anything"))
        == "false_acceptance"
    )
