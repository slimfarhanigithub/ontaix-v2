"""Replay the frozen study offline, including checks beyond the file digest."""

import json

import pytest

from trial import framework_replay as replay


@pytest.fixture(scope="module")
def evidence():
    return replay._records(), replay._reference()


def test_complete_five_way_comparison(evidence):
    results = replay._audit(*evidence)
    assert results["batches"] == 10 and results["observations"] == 3820
    assert results["matching_groups"] == 382 and results["matching_repeats"] == 1910
    assert results["wrongful_admissions"] == 0
    per_path = results["per_path"]
    assert per_path["all"] == dict(
        cases=382, attempted=367, kinds=dict(sql=234, gap=15, blocked=97, invalid=36)
    )
    assert per_path["scripted"] == dict(
        cases=286, attempted=283, kinds=dict(sql=150, gap=3, blocked=97, invalid=36)
    )
    assert per_path["retained"] == dict(cases=96, attempted=84, kinds=dict(sql=84, gap=12))
    expected_sizes = dict(native=8402, langchain=7842, llamaindex=7795, haystack=7074, pydantic_ai=7074)
    assert {a: stats["max_request_bytes"] for a, stats in results["arms"].items()} == expected_sizes
    for stats in results["arms"].values():
        for direction in ("forward", "reverse"):
            batch = stats[direction]
            times = batch["assessment_ns"]
            assert batch["exchange_ns"] > 0 and times["count"] == 382
            assert 0 < times["median"] <= times["p95"] <= times["total"]
    assert json.loads(json.dumps(results, allow_nan=False)) == results


@pytest.mark.parametrize(
    ("index", "changes"),
    [
        (0, {"arm": "llamaindex"}),
        (0, {"reverse": 0}),
        (0, {"bank": "0" * 64}),
        (0, {"exchange_ns": 0}),
        (1, {"raw": "0" * 64}),
        (1, {"request": "0" * 64}),
        (1, {"attempted": 1}),
        (1, {"kind": "blocked"}),
        (1, {"decision": "0" * 64}),
        (1, {"size": 8501}),
        (1, {"assessment_ns": True}),
        (1, {"unexpected": True}),
    ],
)
def test_reject_modified_observation(evidence, index, changes):
    records, decisions = evidence
    altered = records.copy()
    altered[index] = {**records[index], **changes}
    with pytest.raises(ValueError):
        replay._audit(altered, decisions)


def test_missing_reordered_or_corrupted_repeat(evidence):
    records, decisions = evidence
    reordered = records.copy()
    reordered[1], reordered[2] = reordered[2], reordered[1]
    changed = records.copy()
    changed[-1] = dict(records[-1], decision="0" * 64)
    for altered in (records[:-1], records + records[-1:], reordered, changed):
        with pytest.raises(ValueError):
            replay._audit(altered, decisions)
