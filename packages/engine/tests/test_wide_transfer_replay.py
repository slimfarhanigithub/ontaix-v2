"""Preserve original outcomes while verifying all entries and common comparisons."""

import json
from collections import Counter

from trial.holdout_requests import ARMS
from trial.wide_transfer_replay import ROOT, replay
from trial.wide_transfer_study import SEEDS, attempts


def test_all_registered_controls():
    data = replay()
    assert data == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert len(data["cases"]) == 264 and data["controls"] == 3888
    assert sum(data["observed"].values()) == 3888
    assert data["observed"].get("planner", 0) + data["read_ms"]["count"] == 3888
    for a in attempts():
        both = data["cases"][a.key]
        previous, current = both["archived"], both["candidate"]
        assert previous["expected"] == current["expected"]
        assert len(current["checks"]) == len(SEEDS)
        if a.proposed == a.revised:
            assert previous == current
        else:
            assert a.proposed and a.revised
            for i, status in enumerate(current["checks"]):
                if status != "correct":
                    for field in ("checks", "values", "errors"):
                        assert current[field][i] == previous[field][i]
        if not a.proposed:
            assert current["verdict"] == a.status and not current["values"]
    assert set(data["summary"]) == {"archived", "candidate"}
    assert all(set(groups) == set(ARMS) for groups in data["summary"].values())
    for phase in ("archived", "candidate"):
        for arm in ARMS:
            stats = data["summary"][phase][arm]
            assert sum(stats["first"].values()) == 64 and sum(stats["repeat"].values()) == 8
            assert stats["unsupported"] == {"correct_gap": 16}
            assert sum(stats["first_cells"].values()) == 64 * 27
            assert sum(stats["repeat_cells"].values()) == 8 * 27
            assert (
                Counter(
                    row[phase]["verdict"]
                    for row in data["cases"].values()
                    if row[phase]["arm"] == arm and row[phase]["supported"] and not row[phase]["repeat"]
                )
                == stats["first"]
            )
