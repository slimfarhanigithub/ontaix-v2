"""Cross-check every registered synthetic observation before any local inference."""

import json
from random import Random

import pytest

from trial import semantic_inputs as truth
from trial import semantic_python, semantic_sqlite, semantic_study
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_truth import COUNTER


def test_frozen_sources_questions_and_balanced_orders():
    jobs, pins = semantic_study.locked()
    assert len(jobs) == len(pins["order"]) == 90
    assert len(set(pins["order"])) == 60
    assert len({j["question"] for j in jobs}) == 15
    names = json.loads((truth.ROOT / "gaps.json").read_text(encoding="utf-8"))
    assert set(names) == set(map(str, DOMAINS))
    for accepted in names.values():
        assert len(accepted) > 1 and len(accepted) == len(set(accepted))
        assert all(name.strip() == name and name for name in accepted)


def test_reference_agreement_survives_shuffling_every_population():
    rng = Random(471)
    primary, extra = truth.targets()
    assert len(primary) == 96 and len(extra) == 12
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER):
            visible, _ = truth.population(d, seed)
            for table in visible:
                rng.shuffle(table)
            for i in range(4):
                first = semantic_python.answer(d, i, visible)
                second = semantic_sqlite.answer(d, i, visible)
                assert first == second == (extra if seed == COUNTER else primary)[d, i, seed][0]
                assert type(first) is type(second) is int
                if seed == COUNTER:
                    assert first != 0


@pytest.mark.parametrize("reference", [semantic_python, semantic_sqlite])
def test_no_proxy_reference_for_missing_facts(reference):
    for d in DOMAINS:
        visible, _ = truth.population(d, 1)
        with pytest.raises(ValueError):
            reference.answer(d, 4, visible)


def test_independent_computations_on_uneven_subsets():
    """Resample visible synthetic details. These are validity checks only."""
    rng = Random(1701)
    for d in DOMAINS:
        for seed in SEEDS:
            visible, _ = truth.population(d, seed)
            details = visible[-1]
            for fraction in (0.03, 0.2, 0.4, 0.7, 0.95):
                sample = (*visible[:-1], [r for r in details if rng.random() < fraction])
                for i in range(4):
                    assert semantic_python.answer(d, i, sample) == semantic_sqlite.answer(d, i, sample)
