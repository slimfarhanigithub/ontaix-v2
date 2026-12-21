"""A larger model must not silently change the original studies or gain another attempt."""

import pytest

from trial import local_cpu as cpu
from trial import model_calibration as study


def test_distinct_profiles_and_wrong_artifact_rejected(tmp_path):
    assert cpu.weights() == (cpu.MODEL, cpu.MODEL_SHA)
    assert cpu.weights(strong=True) == (cpu.STRONG, cpu.STRONG_SHA)
    assert cpu.weights(challenger=True) == (cpu.CHALLENGER, cpu.CHALLENGER_SHA)
    with pytest.raises(ValueError):
        cpu.weights(strong=True, challenger=True)
    (tmp_path / cpu.CHALLENGER).write_bytes(b"wrong file")
    with pytest.raises(ValueError):
        cpu.verify(tmp_path, challenger=True)


def test_calibration_has_no_targets_in_model_jobs():
    jobs = study.jobs()
    assert [j["domain"] for j in jobs] == [38, 39, 40, 38]
    assert all(set(j) == {"domain", "question", "arm", "skip"} for j in jobs)
    assert len(study.answers()) == 33
    assert all(study.answers()[i, 0] == 0 for i in range(3))


def test_an_attempt_on_the_gap_never_reaches_a_read_even_when_the_quantity_is_zero():
    def no_reads(*args):
        raise AssertionError("Ineligible study input reached planning")

    blocked = [dict(kind="error", attempted=None, sql=None, missing=[]) for _ in range(3)]
    bad = dict(kind="sql", attempted=True, sql="SELECT COUNT(step_id) FROM memory.ops.kiln_steps", missing=[])
    observed = study.measure({name: blocked + [bad] for name in study.MODELS}, no_reads)
    for result in observed.values():
        assert [x["status"] for x in result] == ["error", "error", "error", "false_acceptance"]
