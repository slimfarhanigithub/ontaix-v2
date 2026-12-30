"""Audit both passes on both additional engines without losing failures."""

import json

from trial.calendar_engine_replay import ROOT, replay


def test_replay():
    report = replay()
    assert report == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert report["cases"] == 513 and report["statements"] == 36 and report["rows"] == 4722
    for engine in ("postgres", "duckdb"):
        summary = report[engine]
        for phase in ("first", "reverse"):
            data = summary[phase]
            assert sum(data["verdicts"].values()) == 513
            assert data["read_ms"]["count"] == 513
        assert summary["stable_correct"] + len(summary["incomplete"]) == 513
