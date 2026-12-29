"""Audit the recorded run without a network or any model credentials."""

import copy

import pytest

from trial import paired_benchmark as benchmark


def test_complete_experiment() -> None:
    report = benchmark.audit(benchmark.load())
    assert len(report) == 26
    assert sum(counts.total() for counts in report.values()) == 624
    assert report["development", "native"] == {"correct": 21, "false_refusal": 2, "wrong_value": 1}
    assert report["validation", "llamaindex"]["out_of_scope"] == 2
    assert report["validation", "native"]["unavailable"] == 1
    assert ("confirmation", "candidate") not in report


@pytest.mark.parametrize("change", ["duplicate", "omitted", "unknown", "wrong_arm"])
def test_require_every_arm_question_pair_once(change: str) -> None:
    run = benchmark.load()
    rows = run["confirmation"]
    if change == "duplicate":
        rows[-1] = copy.deepcopy(rows[0])
    elif change == "omitted":
        rows.pop()
    elif change == "unknown":
        rows[0]["id"] = "A98"
    else:
        rows[0]["arm"] = "candidate"
    with pytest.raises(ValueError):
        benchmark.audit(run)


@pytest.mark.parametrize(
    "change",
    [
        "null",
        "boolean",
        "one_match",
        "wrong_answer",
        "extra_gap",
        "verdict",
        "status",
        "model",
        "cached",
        "unsolicited",
        "bad_sql",
        "empty_sql",
        "bool_latency",
    ],
)
def test_bad_answer_cannot_pass(change: str) -> None:
    run = benchmark.load()
    row = next(r for r in run["development"] if r["id"] == "A01" and r["arm"] == "native")
    edits = {
        "null": {"answers": [271, 247, None]},
        "boolean": {"answers": [271, True, 283]},
        "one_match": {"answers": [271]},
        "wrong_answer": {"answers": [271, 247, 0]},
        "extra_gap": {"gap": ["Unknown"]},
        "verdict": {"verdict": "wrong_value"},
        "status": {"status": 429},
        "model": {"model": "other"},
        "cached": {"cached": 10000000},
        "unsolicited": {"endpoint": "dummy"},
        "bad_sql": {"sql": "SELECT * FROM other.ops.bookings"},
        "empty_sql": {"sql": " "},
        "bool_latency": {"ms": True},
    }
    row.update(edits[change])
    with pytest.raises(ValueError):
        benchmark.audit(run)


@pytest.mark.parametrize(
    "edit",
    [
        {"gap": ["repayment methods"]},
        {"gap": ["payment"]},
        {"gap": []},
        {"gap": ["payment method"], "failed": "rejected"},
        {"gap": ["payment method"], "answers": [1, 2, 3]},
        {"gap": ["payment method"], "sql": "SELECT 1"},
    ],
)
def test_required_gap_must_be_named_in_a_clean_refusal(edit: dict) -> None:
    run = benchmark.load()
    row = next(r for r in run["development"] if r["id"] == "R01" and r["arm"] == "native")
    row.update(edit)
    with pytest.raises(ValueError):
        benchmark.audit(run)


def test_separate_term_matching_from_the_refusal_decision() -> None:
    rows = benchmark.load()["library"]
    selected = [r for r in rows if r["arm"] == "revised"]
    assert benchmark.metrics(selected, benchmark.market_library.GAPS) == (16, 6, 6)
    assert sum(r["verdict"] == "wrong_gap" for r in selected) == 2


def test_held_cases_count_more_than_a_return() -> None:
    for seed, total in zip(benchmark.market_stress.SEEDS, (38, 32, 46), strict=True):
        expected = benchmark.market_holdout.expected(seed, population=benchmark.market_stress.rows)
        assert expected["A14"] == total
        bookings, scans = benchmark.market_stress.rows(seed)
        returned = {s[1] for s in scans if s[3] == "R"}
        assert sum(str(b[0]) in returned for b in bookings) > total


def test_stress_replay_records_the_original_aggregation_mistake() -> None:
    assert benchmark.stress(benchmark.load()) == ["development/native/A14"]
