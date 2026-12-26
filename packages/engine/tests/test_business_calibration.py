"""Changing the business labels cannot drop a hard case or inherit an old answer."""

import pytest

from trial import business_calibration as study
from trial import mention_calibration
from trial.suggestion_catalog import compact


def test_new_prompts_keep_exactly_the_old_order_and_repeats():
    old, _, prior = mention_calibration.registered()
    jobs, bodies, pins = study.registered()
    assert jobs == old and pins["jobs"] == prior["jobs"]
    assert len(bodies) == len(jobs) == 39
    assert len(set(pins["order"])) == 36
    assert set(pins["order"]).isdisjoint(prior["order"])
    for j, b in zip(jobs, bodies, strict=True):
        assert len(compact(b).encode()) <= 8500
        assert b["messages"][-1]["content"].endswith(j["question"])
        if j["index"] == 4:
            assert len(b["response_schema"]["oneOf"]) == 1
    assert sum(len(b["response_schema"]["oneOf"]) == 2 for b in bodies) == 29


def test_stale_marker_set_is_never_reused(tmp_path):
    _, _, pins = study.registered()
    with pytest.raises(ValueError):
        study.prepare(tmp_path, dict(pins, jobs="0" * 64))
