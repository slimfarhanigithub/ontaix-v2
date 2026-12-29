"""Preserve every draft and check the new boundaries before live execution."""

from collections import Counter

import pytest

from trial import calendar_study as study
from trial.holdout_truth import REFS
from trial.transfer_reference import exact_answers
from trial.transfer_study import attempts as archived


@pytest.mark.parametrize("d", range(34, 38))
@pytest.mark.parametrize("s", (*range(50, 57), *range(60, 72)))
def test_independent_references_for_each_calendar_population(d, s):
    inputs, _ = study.fixture(d, s)
    target = study.targets(d, s)
    assert target == tuple(REFS[d](*inputs))
    assert len(target) == 20
    assert sum(type(v) is int for v in target) == 16


def test_the_older_integer_product_loses_the_last_two_units():
    inputs, _ = study.fixture(36, 54)
    assert exact_answers(36, inputs)[14] == 0
    assert study.targets(36, 54)[14] == 13


@pytest.mark.parametrize("d, s", [(33, 54), (38, 71), (36, 57), (34, 49), (37, 72)])
def test_refuse_unregistered_populations(d, s):
    with pytest.raises(ValueError):
        study.fixture(d, s)


def test_no_loss_or_reconstruction():
    assert study.SEEDS == (*range(50, 57), *range(60, 72))
    attempts = study.attempts()
    assert len(attempts) == 264
    assert Counter(a.status for a in attempts) == dict(sql=137, blocked=78, false_refusal=1, correct_gap=48)
    for old, new in zip(archived(), attempts, strict=True):
        assert old[:-1] == new[:-1]
        assert bool(new.revised) == bool(old.proposed)
    runs = study.entries()
    assert len({r.key for r in runs}) == len(runs)
    assert [r.attempt for r in runs if r.before] == [a for a in attempts if a.proposed]
    assert [r.attempt for r in runs if not r.before] == [a for a in attempts if a.revised != a.proposed]
    assert all(r.sql == (r.attempt.proposed if r.before else r.attempt.revised) for r in runs)
