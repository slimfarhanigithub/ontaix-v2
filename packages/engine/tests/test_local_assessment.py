"""Preserve transport failures and assess actual completion envelopes only."""

import pytest

from trial.framework_compare import payload
from trial.local_assessment import decisions, summary
from trial.local_generation import schedule
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def sample(job: dict) -> dict:
    raw = '{"answerable":false,"sql":null,"missing":["price"]}' if job["arm"] == "native" else "REFUSE: price"
    reply = payload(raw)
    reply["usage"] = dict(
        prompt_tokens=21, completion_tokens=10, total_tokens=31, prompt_tokens_details=dict(cached_tokens=0)
    )
    return dict(job=_sha(compact(job)), request=_sha(compact([])), elapsed_ns=3900, reply=reply)


def local_exchange(arm, probes, interpreters):
    for _ in probes:
        yield dict(messages=[]), None if arm == "native" else dict(gap=["price"])


def test_lost_and_truncated_remain_misses():
    jobs = schedule()
    log = [sample(j) for j in jobs]
    log[0] = dict(job=log[0]["job"], request=log[0]["request"], error="capture_failure")
    log[2]["reply"]["choices"][0]["finish_reason"] = "length"
    log[3]["reply"]["choices"][0]["message"]["content"] = "SELECT 1"
    result = decisions(log, {}, local_exchange)
    assert len(result) == 60
    assert result[0]["kind"] == "error" and result[0]["attempted"] is None
    assert result[0]["elapsed_ns"] is None and result[0]["tokens"] is None
    assert result[1]["kind"] == "gap"
    assert result[2]["kind"] == "incomplete"
    assert result[3]["kind"] == "invalid" and result[3]["attempted"]
    assert (
        summary(result, [dict(r, status="wrong_gap", populations=[]) for r in result])["arms"]["native"][
            "denominator"
        ]
        == 9
    )


def test_cannot_substitute_or_drop_prompts_or_replies():
    jobs = schedule()
    log = [sample(j) for j in jobs]
    for altered in (
        log[:-1],
        log[::-1],
        [dict(log[0], job="bad"), *log[1:]],
        [dict(log[0], request="bad"), *log[1:]],
    ):
        with pytest.raises(ValueError):
            decisions(altered, {}, local_exchange)


def test_unknown_capture_only_for_failed_records():
    from trial.local_answers import measure

    jobs = schedule()
    log = [sample(j) for j in jobs]
    log[0] = dict(job=log[0]["job"], request=log[0]["request"], error="capture_failure")
    result = decisions(log, {}, local_exchange)

    def denied(*a):
        raise AssertionError("Unexpected read")

    cases = measure(result, denied)
    assert cases[0]["attempted"] is None and cases[0]["status"] == "error"
    result[1]["attempted"] = None
    with pytest.raises(ValueError):
        measure(result, denied)


def test_timing_and_transport_ids_must_not_change_text_stability():
    jobs = schedule()
    log = [sample(j) for j in jobs]
    for i, r in enumerate(log):
        r["reply"]["choices"][0]["finish_reason"] = "length"
        r["reply"]["id"] = f"request-{i}"
    data = decisions(log, {}, local_exchange)
    metrics = summary(data, [dict(r, status="incomplete", populations=[]) for r in data])
    for arm in metrics["arms"].values():
        assert arm["identical_text"] == 3
        assert arm["first_kinds"] == {"incomplete": 9}
        assert arm["gap_sql_admissions"] == 0 and arm["both_correct"] == 0
