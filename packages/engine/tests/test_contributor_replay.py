"""Preserve all control results and the five values on the original withheld question."""

import json

from trial.contributor_replay import ROOT, replay
from trial.holdout_truth import answers


def test_replay_inputs_and_every_event():
    actual = replay()
    assert actual == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert actual["summary"] == dict(correct=228)
    assert len(actual["cases"]) == 7
    rows = actual["cases"]["36"]["monthly"]
    assert [r["actual"][0][0] for r in rows] == answers({"domain": 36, "id": "36-11"})
