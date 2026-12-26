"""Independent integrity checks for a rewording trial with known references."""

from collections import Counter

import pytest

from trial import role_five, role_inputs, semantic_inputs, semantic_study
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def test_registration_has_exact_question_coverage_without_reusing_previous_requests():
    old, _ = semantic_study.locked()
    jobs, pins = role_inputs.registered()
    assert len(jobs) == len(pins["order"]) == 90
    assert {j["question"] for j in jobs}.isdisjoint({j["question"] for j in old})
    assert len({j["question"] for j in jobs}) == 15
    assert Counter(j["arm"] for j in jobs) == {a: 18 for a in role_five.ARMS}
    assert [tuple(j[k] for k in ("arm", "domain", "index", "repeat")) for j in jobs] == [
        tuple(j[k] for k in ("arm", "domain", "index", "repeat")) for j in old
    ]
    for j, p in zip(jobs, pins["order"], strict=True):
        if j["arm"] == "native":
            assert _sha(compact(role_five.native(j))) == p
    targets, witnesses = semantic_inputs.targets()
    assert len(targets) == 96 and len(witnesses) == 12


def test_pinned_order(monkeypatch):
    monkeypatch.setattr(role_inputs, "ORDER", "a" * 64)
    with pytest.raises(ValueError):
        role_inputs.registered()
