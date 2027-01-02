"""Archive checks for a rejected development configuration."""

from collections import Counter

import pytest

from trial import field_replay as replay


def test_private_inference_decisions_cover_the_complete_order():
    rows = replay.decisions()
    assert len(rows) == 21
    assert Counter(row["status"] for row in rows) == {"correct_gap": 2, "sql": 1, "invalid": 6, "blocked": 12}
    assert sum(row["attempted"] for row in rows if row["index"] == 4) == 0
    assert all(row["finish"] == "stop" for row in rows)


def test_one_correct_calculation_including_the_separate_witness():
    result = replay.verify()
    assert result["events"] == 136
    assert result["populations"] == len(result["cells"]) == 9
    assert result["correct"] == [14]
    assert all(row["actual"] == [[row["expected"]]] for row in result["cells"])


def test_mismatched_pin_fails_before_interpretation():
    with pytest.raises(ValueError):
        replay.read(replay.ROOT / "observations.jsonl", replay.DECISIONS)
