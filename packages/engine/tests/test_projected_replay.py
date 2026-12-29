"""Count every observed success and failure, preserving prior wrong numbers."""

import json

from trial.projected_replay import ROOT, replay


def test_every_response_and_projection():
    result = replay()
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    counts = result["summary"]
    assert len(counts) == 12
    for key, outcomes in counts.items():
        assert sum(outcomes.values()) == 39
        if key.endswith(("-first", "-repeat")):
            assert outcomes == {"correct": 39}
    assert counts["34-04-langchain-first-before"]["wrong_number"] >= 4
    assert counts["34-04-llamaindex-repeat-before"]["wrong_number"] >= 1

    previous = json.loads((ROOT.parent / "empty-percentages" / "results.json").read_text(encoding="utf-8"))
    for name, rows in result["cases"].items():
        if not name.startswith("34-") or name.endswith("-before"):
            continue
        old = previous["cases"][name]
        assert len(old) == 31
        assert [r["expected"] for r in rows[:31]] == [r["expected"] for r in old]
        if name + "-before" in result["cases"]:
            original = result["cases"][name + "-before"]
            assert [r["rows"] for r in original[:31]] == [r["rows"] for r in old]
