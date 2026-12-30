"""An authored plan cannot change a previous refusal or replace the original output."""

import json

from trial.week_replay import ROOT, replay
from trial.week_study import controls, populations


def test_reconcile():
    result = replay()
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    counts = result["summary"]
    assert sum(sum(c.values()) for c in counts.values()) == 738
    assert counts["36-14-native-first"] == {"false_refusal": 15}
    for d in range(34, 41):
        n = sum(1 for domain, _, _ in populations() if domain == d)
        for key in controls():
            assert counts[f"{d}-{key}"] == {"correct": n}
    assert len([k for k in counts if k.startswith("36-14-")]) == 6
