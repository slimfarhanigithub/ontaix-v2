"""No silent omission of old errors or unexpected changes to unrelated drafts."""

import json

from trial.empty_replay import ROOT, replay


def test_reproduction_and_live_checks():
    result = replay()
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    counts = result["summary"]
    assert counts["34-04-langchain-repeat"]["wrong_number"] > 0
    assert counts["34-04-langchain-repeat-new"] == {"correct": 31}
    assert counts["basis-revised"] == {"correct": 31}
    assert counts["typed-window"] == {"correct": 31}
    assert all(sum(outcome.values()) == 31 for outcome in counts.values())
