"""Retain every unsupported, blocked or incorrect attempt in the two regressions."""

import json

from trial.derived_sum_replay import ROOT, replay


def test_all_paired_and_unchanged_results():
    data = replay()
    assert data == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert data["observed"] == {"correct": 367, "read_error": 23}
    assert data["read_ms"]["count"] == 390
    complete = data["banks"]["transfer"]
    assert len(complete["cases"]) == 264
    for both in complete["cases"].values():
        for field in ("checks", "expected", "values", "errors", "verdict"):
            assert both["archived"][field] == both["candidate"][field]
    extremes = data["banks"]["boundaries"]
    assert len(extremes["cases"]) == 15
    for both in extremes["cases"].values():
        assert both["candidate"]["verdict"] in ("correct", "blocked")
        if both["archived"]["verdict"] == "blocked":
            assert both["candidate"] == both["archived"]
    for arm, correct in [("native", 5), ("langchain", 3), ("llamaindex", 4)]:
        assert extremes["summary"][arm]["verdicts"].get("correct") == correct
