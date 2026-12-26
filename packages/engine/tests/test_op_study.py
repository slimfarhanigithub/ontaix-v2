"""Reject any change of the sealed five-way inputs, even when diagnostics agree."""

import json

import pytest

from trial import op_inputs as inputs
from trial import op_study as study
from trial.framework_inputs import ARMS


def test_each_question_keeps_every_arm_and_the_schedule_identity():
    jobs, pins = study.locked()
    assert len(jobs) == len(pins["order"]) == 90
    assert len(set(pins["order"])) == 60
    assert len({j["question"] for j in jobs}) == 15
    assert sum(j["repeat"] for j in jobs) == 15
    primary, extra = study.targets()
    assert (len(primary), len(extra)) == (96, 12)
    assert all(a == b and a != 0 for a, b in extra.values())


def test_registration_includes_every_application_even_without_an_offered_option():
    jobs, _ = study.locked()
    cases = json.loads((inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    for job in cases:
        for repeat in (False, True):
            positions = [j for j in jobs if j["question"] == job["question"] and j["repeat"] is repeat]
            if repeat and job["index"] != 2:
                assert not positions
                continue
            assert len(positions) == 5 and {j["arm"] for j in positions} == set(ARMS)
            assert all(j["skip"] is None for j in positions)


def test_tampered_manifest_stops_all_dispatch(tmp_path, monkeypatch):
    (tmp_path / "inputs.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(study, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        study.locked()
