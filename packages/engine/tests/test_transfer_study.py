"""Audit old commitments, the new boundary and every retained attempt."""

from collections import Counter

import pytest

from trial.entity_inputs import fixture
from trial.holdout_data import SEEDS
from trial.holdout_data import fixture as older
from trial.holdout_truth import REFS, reference
from trial.transfer_reference import exact_answers, rounded_gap, targets
from trial.transfer_study import attempts, entries


@pytest.mark.parametrize("d", REFS)
@pytest.mark.parametrize("s", SEEDS)
def test_preserve_archived_answers(d, s):
    assert exact_answers(d, older(d, s)[0]) == reference(d, s)


@pytest.mark.parametrize("d", REFS)
@pytest.mark.parametrize("s", (6, 7, 8))
def test_visible_inputs_have_two_matching_references(d, s):
    data, _ = fixture(d, s)
    expected = targets(d, s)
    assert expected == tuple(REFS[d](*data))
    assert len(expected) == 20
    assert sum(type(n) is int for n in expected) == 16


def test_overflow_diagnostic():
    assert targets(36, 8)[19] == 200
    assert type(targets(36, 8)[19]) is int
    assert rounded_gap(2**53 + 1, 2**53 + 1, -(2**53), 2**53) == 200
    assert rounded_gap(1, 200, 0, 1) == 1
    assert rounded_gap(0, 1, -1, 201) == 0
    assert rounded_gap(-51, 200, -50, 200) == 1


def test_all_opportunities_are_accounted_for():
    jobs = attempts()
    assert len(jobs) == len({t.key for t in jobs}) == 264
    assert Counter(t.arm for t in jobs) == dict(native=88, langchain=88, llamaindex=88)
    assert Counter(t.status for t in jobs) == dict(sql=137, blocked=78, false_refusal=1, correct_gap=48)
    assert sum(t.repeat for t in jobs) == 24
    runs = entries()
    assert len(runs) == len({r.key for r in runs})
    assert sum(r.before for r in runs) == 137
    assert all(r.sql and r.attempt.status == "sql" for r in runs)
    assert all(a.status == "sql" or (a.proposed is None and a.revised is None) for a in jobs)
