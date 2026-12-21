"""Verify the stored event stream, earlier wrong figures and missed first attempt."""

import json

from trial.mean_replay import ROOT, replay
from trial.mean_study import controls, populations


def test_reconcile():
    result = replay()
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    counts = result["summary"]
    assert sum(sum(c.values()) for c in counts.values()) == 594
    assert counts["36-14-native-first"] == {"false_refusal": 27}
    assert counts["36-14-langchain-first-before"]["wrong_number"] >= 2
    assert counts["36-14-langchain-first"] == {"correct": 27}
    for d in range(34, 41):
        n = sum(1 for domain, _, _ in populations() if domain == d)
        for key in controls():
            assert counts[f"{d}-{key}"] == {"correct": n}
    previous = json.loads((ROOT.parent / "active-weeks" / "results.json").read_text(encoding="utf-8"))
    for name, rows in previous["cases"].items():
        if not name.startswith("36-14-"):
            continue
        key = name + "-before" if name == "36-14-langchain-first" else name
        points = result["cases"][key][: len(rows)]
        for field in ("seed", "expected", "verdict", "rows"):
            assert [v[field] for v in rows] == [v[field] for v in points]
