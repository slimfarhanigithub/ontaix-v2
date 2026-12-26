"""Verify every planning outcome, count, event and input of the label study."""

import json

from trial.label_replay import ROOT, replay


def test_controls():
    results = replay()
    assert results == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert results["summary"] == dict(
        valid_blocked_to_correct=308,
        valid_accepted_to_correct=308,
        invalid_accepted_to_blocked=484,
        invalid_blocked_to_blocked=132,
    )
    assert all((t["final"] is None) == (t["group"] == "invalid") for t in results["templates"].values())
    assert all(
        t["original"] == t["final"]
        for t in results["templates"].values()
        if t["group"] == "valid" and t["before"] == "accepted"
    )
