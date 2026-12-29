"""Keep the archived planning failures in the denominator."""

import json

from trial.filter_replay import ROOT, replay


def test_audit_and_decisions():
    report = replay()
    assert report == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    counts = report["summary"]
    assert counts["34-langchain-before"] == {"planner": 47}
    assert counts["34-langchain"] == {"correct": 47}
    assert counts["36-langchain"] == {"planner": 16}
    assert counts["36-llamaindex"] == {"blocked": 16}
    assert sum(sum(c.values()) for c in counts.values()) == 614
    assert report["read_ms"]["count"] == 535
    for d, n in ((34, 47), (36, 16)):
        for name in ("lo", "hi", "total", "selected", "nonnull", "average"):
            assert counts[f"{d}-{name}"] == {"correct": n}
    for key in ("34-langchain-before", "36-langchain"):
        assert all(r["error"] == "NOT_SUPPORTED" and r["rows"] is None for r in report["cases"][key])
