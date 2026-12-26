"""Audit every changed and unchanged approach over the independent boundary data."""

import json
from collections import Counter

from trial.holdout_requests import ARMS
from trial.sum_boundary_replay import ROOT, replay
from trial.sum_boundary_study import attempts


def test_no_omissions_on_all_five_questions():
    data = replay()
    assert data == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert data["controls"] == sum(data["observed"].values()) == 228
    assert len(data["cases"]) == 15
    for a in attempts():
        before, after = (data["cases"][a.key][k] for k in ("archived", "candidate"))
        assert before["expected"] == after["expected"] and len(after["checks"]) == 12
        if not a.proposed:
            assert before == after and after["verdict"] == "blocked"
        elif a.proposed == a.revised:
            assert before == after
        else:
            for i, status in enumerate(after["checks"]):
                if status != "correct":
                    for field in ("checks", "values", "errors"):
                        assert after[field][i] == before[field][i]
    assert set(data["summary"]) == {"archived", "candidate"}
    assert all(set(groups) == set(ARMS) for groups in data["summary"].values())
    for phase, groups in data["summary"].items():
        assert phase in ("archived", "candidate")
        assert sum(group["verdicts"].get("blocked", 0) for group in groups.values()) == 3
        for arm, result in groups.items():
            assert sum(result["verdicts"].values()) == 5
            assert sum(result["cells"].values()) == 60
            assert (
                Counter(a[phase]["verdict"] for a in data["cases"].values() if a[phase]["arm"] == arm)
                == result["verdicts"]
            )
