"""Audit every statement, including the ten previously withheld numerical answers."""

import json

from trial.entity_replay import ROOT, replay
from trial.holdout_truth import answers


def test_replay_with_historical_answers():
    result = replay()
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert result["summary"] == dict(correct=531)
    assert len(result["cases"]) == 7
    for d, index, key in [(34, 17, "any_code"), (36, 5, "other_group")]:
        rows = result["cases"][str(d)][key]
        assert [x["actual"][0][0] for x in rows if x["seed"] < 5] == answers(
            dict(id=f"{d}-{index:02}", domain=d)
        )
    for group in result["cases"].values():
        assert len(group) == 9
        ties = [
            next(r["actual"][0][0] for r in group[t] if r["seed"] == 6)
            for t in ("exact_slots", "other_group", "distinct_scores")
        ]
        assert ties == [3, 4, 5]
