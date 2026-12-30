"""An archived run must have distinct correctly ordered responses and scoped audits."""

import pytest

from trial.local_generation import schedule
from trial.local_replay import audit


def test_incomplete_or_extra_replies_cannot_be_scored():
    jobs = schedule()
    for partial in ([], jobs[:59], jobs + jobs[:1]):
        with pytest.raises(ValueError):
            audit(partial, [])


def test_lost_attempt_does_not_count_as_an_answer():
    rows = [
        dict(
            arm=j["arm"],
            domain=j["domain"],
            index=j["index"],
            repeat=j["repeat"],
            request="a" * 64,
            kind="error",
            attempted=None,
            error="capture_failure",
            digest=None,
            tokens=None,
            elapsed_ns=None,
            sql=None,
            missing=[],
        )
        for j in schedule()
    ]
    with pytest.raises(ValueError):
        audit(rows, [])


def test_first_local_study_keeps_all_failures_without_a_data_read():
    import json

    from trial.local_replay import ROOT, replay

    report = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    actual = replay(
        "2069c10ab155d0641adc6227365f0a1d321074446d90baaf940b3092f696340b",
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    )
    assert actual == report["score"]
    assert len(actual["cases"]) == 60 and actual["answer_reads"] == 0
    assert all(arm["denominator"] == 9 and arm["correct"] == 0 for arm in actual["arms"].values())
    assert sum(arm["measured_usage"] for arm in actual["arms"].values()) == 59
