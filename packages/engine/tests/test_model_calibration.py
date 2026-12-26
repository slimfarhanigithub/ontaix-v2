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


def fixture_records() -> dict[str, list[dict]]:
    from trial.combined_path import own
    from trial.postgres_load import _sha
    from trial.suggestion_catalog import compact

    def make(j, name):
        return dict(
            model=name,
            job=_sha(compact(dict(j, model=name))),
            request=_sha(compact(own(j))),
            kind="error",
            error="lost_in_flight",
            sql=None,
            missing=[],
            digest=None,
            tokens=None,
            elapsed_ns=None,
            attempted=None,
        )

    return {name: [make(j, name) for j in study.jobs()] for name in study.MODELS}


def test_an_attempt_on_the_gap_never_reaches_a_read_even_when_the_quantity_is_zero():
    def no_reads(*args):
        raise AssertionError("Ineligible study input reached planning")

    records = fixture_records()
    for r in records.values():
        r[3].update(
            kind="sql",
            error=None,
            attempted=True,
            sql="SELECT COUNT(step_id) FROM memory.ops.kiln_steps",
            tokens=[250, 30],
            digest="a" * 64,
            elapsed_ns=1000,
        )
    observed = study.measure(records, no_reads)
    for result in observed.values():
        assert [x["status"] for x in result] == ["error", "error", "error", "false_acceptance"]


@pytest.mark.parametrize(
    "change",
    [
        dict(kind="correct_gap"),
        dict(kind="correct"),
        dict(kind="gap", attempted=None),
        dict(missing=[]),
        dict(attempted=True),
        dict(digest="bad"),
        dict(tokens=None),
        dict(elapsed_ns=0),
        dict(sql="SELECT 0"),
        dict(model="4B"),
    ],
)
def test_untrusted_result_cannot_supply_a_score(change):
    rows = fixture_records()
    r = rows["9B"][3]
    r.update(
        kind="gap",
        error=None,
        attempted=False,
        missing=["fuel"],
        tokens=[60, 10],
        elapsed_ns=1,
        digest="b" * 64,
    )
    study.verify(rows)
    r.update(change)
    with pytest.raises(ValueError):
        study.measure(rows, lambda *args: pytest.fail())


def test_eight_first_outcomes_and_actual_plan_events_are_pinned():
    result = study.audit()
    assert set(result["results"]) == set(study.MODELS)
    for cases in result["results"].values():
        assert len(cases) == 4 and all(len(c["cells"]) in (0, 11) for c in cases)
        assert not cases[-1]["cells"]
        assert all(len(c["cells"]) == 11 for c in cases if c["status"] == "correct")
    assert result["events"] > 0
