"""Account for every archived and corrected statement on the supplemental data."""

import json
from collections import Counter

from trial.integer_requests import ARMS
from trial.integer_supplement import SEEDS
from trial.integer_supplement_replay import ROOT, replay


def test_supplement_replays_every_attempt():
    report = replay()
    assert report == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert len(report["cases"]) == 98
    for rows in report["cases"].values():
        assert tuple(r["seed"] for r in rows) == SEEDS
    for phase in ("archived", "candidate"):
        for arm in ARMS:
            summary = report["comparison"]["supplement"][phase][arm]
            assert Counter(summary["gaps"].values()) == {"correct_gap": 6}
            for section, count in (("first", 27), ("repeats", 3)):
                block = summary[section]
                assert len(block["attempts"]) == sum(block["verdicts"].values()) == count
                assert sum(block["cells"].values()) == 12 * count
                assert block["verdicts"].get("blocked", 0) == (2 if section == "first" else 0)
