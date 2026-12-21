"""Audit every old and new plan without dropping any prior failure."""

import json
from collections import Counter

from trial.wide_rank_replay import ROOT, replay
from trial.wide_rank_study import controls, populations


def test_paired_rank_archive():
    results = replay()
    assert results == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert results["controls"] == 1570
    assert len(results["cases"]) == 785
    seen = Counter()
    for bank, d, s, _ in populations():
        for key in controls(d):
            pair = results["cases"][f"{bank}-{d}-{s}-{key}"]
            assert set(pair) == {"archived", "candidate", "expected"}
            new, old = pair["candidate"], pair["archived"]
            seen.update([new["verdict"], old["verdict"]])
            assert new["verdict"] == "correct" and new["rows"] == [[pair["expected"]]]
            if old["verdict"] == "correct":
                assert old["rows"] == new["rows"]
            else:
                assert old["verdict"] == "read_error" and old["error"] and old["rows"] == []
    assert seen == results["observed"] and seen["read_error"] > 0
    assert results["read_ms"]["count"] + seen["planner"] == 1570
