"""Preserve original answers and separate all three authored treatments."""

import json

from trial.rolling_policy_replay import ROOT, replay


def test_all_eligible_calendar_rows_match_and_explain_archived_figures():
    data = replay()
    assert data == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert data["read_ms"]["count"] == len(data["checks"]) == 513
    assert data["observed"] == {"correct": 513}
    assert data["earlier_figures"] == 81
    assert data["prior_misses"] == {"native": 2, "langchain": 3, "llamaindex": 2}
    assert data["contrasts"] == {"events": 53, "positive": 69, "events_vs_positive": 36}
