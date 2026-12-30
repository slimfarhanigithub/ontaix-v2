"""Verify the frozen hardware-independent inputs. No model or live data."""

import json

import pytest

from trial import portable_study as study
from trial.portable_truth import ROOT, targets
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def test_the_frozen_jobs_reference_pairs_and_populations_remain_unchanged():
    bank, history, pins, jobs = study.registered()
    assert len(history) == 87 and len(bank) == 15 and len(jobs) == 90
    assert len(pins["order"]) == 90 and _sha(compact(jobs)) == pins["jobs"]
    original, extra = study.verified_targets()
    assert original == targets() and extra == targets(True)
    assert len(original) == 96 and len(extra) == 12
    assert all(x == y != 0 for x, y in extra.values())
    assert {
        k
        for k in {(d, i) for d, i, _ in original}
        if len({v for (d, i, s), v in original.items() if (d, i) == k}) == 1
    } == {(52, 0)}
    assert all(x == 0 for (d, i, _), (x, y) in original.items() if (d, i) == (52, 0))


def test_a_changed_identity_cannot_resume_a_different_study(tmp_path):
    _, _, pins, _ = study.registered()
    study.identity(tmp_path, pins)
    study.identity(tmp_path, pins)
    with pytest.raises(ValueError):
        study.identity(tmp_path, dict(pins, requests="a" * 64))
    original = json.loads((tmp_path / "requests.json").read_text(encoding="utf-8"))
    assert original["requests"] == pins["requests"]
    assert original["manifest"] == study.MANIFEST


def test_a_changed_population_or_answer_breaks_the_frozen_manifest():
    data = json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))
    target = data["targets"][0]
    target["value"] += 1
    with pytest.raises(ValueError):
        study.verify_truth(data)
    data = json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))
    data["populations"][0]["source"] = "0" * 64
    with pytest.raises(ValueError):
        study.verify_truth(data)


def test_resume_verifies_every_marker_and_orphan_before_starting_any_model(tmp_path):
    from trial.end_to_end import _identity

    jobs = [{"position": i} for i in range(3)]
    bodies = [{"request": i} for i in range(3)]

    def mark(i, **extra):
        value = dict(_identity(jobs[i], bodies[i]), **extra)
        (tmp_path / f"{i:03d}.sent").write_text(json.dumps(value), encoding="utf-8")

    mark(0)
    (first,) = study.prefix(tmp_path, jobs, bodies)
    assert first["error"] == "lost_in_flight"
    mark(2)
    with pytest.raises(ValueError):
        study.prefix(tmp_path, jobs, bodies)
    mark(1)
    assert len(study.prefix(tmp_path, jobs, bodies)) == 3
    mark(2, request="b" * 64)
    with pytest.raises(ValueError):
        study.prefix(tmp_path, jobs, bodies)
    mark(2)
    (tmp_path / "003.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        study.prefix(tmp_path, jobs, bodies)


@pytest.mark.parametrize(
    "choice",
    [
        dict(finish_reason="stop", message=None),
        dict(message=dict(role="assistant", content='{"rows":{"report":"units"}}')),
        None,
    ],
)
def test_incomplete_choice_metadata_can_never_be_promoted_or_abort_the_batch(choice):
    from trial.integer_policy import envelope
    from trial.portable_capture import _captured

    job = dict(arm="native", domain=51, index=0, repeat=False)
    reply = dict(
        choices=[choice],
        usage=dict(
            prompt_tokens=30,
            completion_tokens=10,
            total_tokens=40,
            prompt_tokens_details=dict(cached_tokens=0),
        ),
    )
    item = dict(request="pin", job=_sha(compact(job)), elapsed_ns=1, reply=reply)
    original = compact(item)
    row, output = _captured(job, study.readable(item), "pin")
    assert output and envelope(output)[0] is None
    assert row["tokens"] == [30, 10] and row["finish"] is None
    assert compact(item) == original
