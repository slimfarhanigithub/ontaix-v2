"""Integrity of the two preserved development banks and timing repeats."""

from collections import Counter

import pytest

from trial import mention_calibration as study
from trial import role_inputs
from trial.field_calibration import registered as earlier
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def test_registration_includes_both_whole_banks_and_all_timing_repeats():
    jobs, bodies, pins = study.registered()
    first, _, original = earlier()
    second, old = role_inputs.registered()
    native = [j for j in second if j["arm"] == "native"]
    assert jobs[:21] == first
    assert [j["question"] for j in jobs[21:]] == [j["question"] for j in native]
    assert len(jobs) == len(bodies) == len(pins["order"]) == 39
    assert len(set(pins["order"])) == 36
    assert set(pins["order"]).isdisjoint(original["order"] + old["order"])
    assert Counter(j["domain"] for j in jobs) == {51: 13, 52: 13, 53: 13}
    assert [j["index"] for j in jobs if j["repeat"]] == [2, 2, 2]
    assert all(len(compact(body).encode()) <= 8500 for body in bodies)
    assert all(
        j["index"] != 4 or study.mention_path.candidate(j["question"], binding(j["domain"])) is None
        for j in jobs
    )


def test_wrong_hash_or_orphan_is_rejected_without_dispatch(tmp_path):
    _, _, pins = study.registered()
    with pytest.raises(ValueError):
        study.prepare(tmp_path, dict(pins, jobs="0" * 64))
    (tmp_path / "001.sent").touch()
    with pytest.raises(ValueError):
        study.prepare(tmp_path, pins)
