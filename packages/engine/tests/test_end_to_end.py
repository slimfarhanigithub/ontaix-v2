"""Check balanced order, archive bindings and complete numerical grading before any unseen inputs."""

import pytest

from trial.end_to_end import ARMS, decide, schedule, templates


def sample() -> list[dict]:
    return [
        dict(domain=d, index=i, question=f"Count recorded items at the reference point {d} in group {i}.")
        for d in (38, 39, 40)
        for i in range(5)
    ]


def test_each_request_is_complete_and_the_first_handler_rotates():
    jobs = schedule(sample())
    assert len(ARMS) == 5 and len(jobs) == 90
    assert [j["arm"] for j in jobs[:75:5]] == list(ARMS) * 3
    for arm in ARMS:
        own = [j for j in jobs if j["arm"] == arm]
        assert len({j["question"] for j in own}) == 15
        assert sum(j["repeat"] for j in own) == 3
    bank = sample()
    for changed in (
        bank[:-1],
        bank + [bank[0]],
        bank[:-1] + [dict(bank[-1], question=bank[0]["question"].upper())],
    ):
        with pytest.raises(ValueError):
            schedule(changed)


def test_tampered_capture_never_reaches_a_handler():
    jobs = schedule(sample())
    with pytest.raises(ValueError):
        decide(jobs, [dict(job="bad", error="failed") for _ in jobs], {})
    with pytest.raises(ValueError):
        templates(jobs[:-1], {})


def test_interrupted_dispatch_cannot_be_retried_or_reassigned(tmp_path):
    from trial.end_to_end import capture, dispatch

    job, body = {"job": "first"}, {"messages": []}

    def interrupted(messages):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        dispatch(tmp_path, 0, job, body, interrupted)
    result = dispatch(tmp_path, 0, job, body, lambda messages: pytest.fail())
    assert result["error"] == "lost_in_flight"
    assert capture(tmp_path, 0, job, body) == result
    with pytest.raises(ValueError):
        dispatch(tmp_path, 0, {"job": "second"}, body, lambda messages: pytest.fail())
    with pytest.raises(ValueError):
        dispatch(tmp_path, 0, job, {"messages": ["new"]}, lambda messages: pytest.fail())


def test_failed_validation_preserves_original_response(tmp_path):
    from trial.end_to_end import capture, dispatch

    job, body = {"job": "first"}, {"messages": []}
    received = {"usage": {}, "choices": []}
    result = dispatch(tmp_path, 0, job, body, lambda messages: (received, 17))
    assert result["error"] == "KeyError" and result["reply"] == received and result["elapsed_ns"] == 17
    assert capture(tmp_path, 0, job, body) == result
    assert dispatch(tmp_path, 0, job, body, lambda messages: pytest.fail()) == result
