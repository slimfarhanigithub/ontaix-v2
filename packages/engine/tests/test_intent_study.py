"""Reject any change of the sealed five-way inputs, even when diagnostics agree."""

import json

import pytest

from trial import intent_inputs as inputs
from trial import intent_path
from trial import intent_study as study
from trial.portable_fixtures import binding


def test_each_question_keeps_every_arm_and_the_schedule_identity():
    jobs, pins = study.locked()
    assert len(jobs) == len(pins["order"]) == 90
    assert len(set(pins["order"])) == 60
    assert len({j["question"] for j in jobs}) == 15
    assert sum(j["repeat"] for j in jobs) == 15
    primary, extra = study.targets()
    assert (len(primary), len(extra)) == (96, 12)
    assert all(a == b and a != 0 for a, b in extra.values())


def test_ceiling_keeps_the_unsupported_questions():
    cases = json.loads((inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    for job in cases:
        r = binding(job["domain"])
        assert intent_path.candidate(job["question"], r) is None
        assert not intent_path.unresolved(job["question"], r)


def test_tampered_manifest_stops_all_dispatch(tmp_path, monkeypatch):
    (tmp_path / "inputs.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(study, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        study.locked()
