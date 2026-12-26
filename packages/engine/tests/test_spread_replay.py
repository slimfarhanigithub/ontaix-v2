"""Preserve every result including invalid cells, mistakes and earlier observations."""

import json

from trial.calendar_replay import ROOT as older
from trial.calendar_study import SEEDS
from trial.spread_replay import ROOT, replay


def test_audit_all_observations_and_match_the_calendar_archive():
    current = replay()
    assert current == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    previous = json.loads((older / "results.json").read_text(encoding="utf-8"))["cases"]
    assert current["summary"]["control"] == {"correct": 43}
    assert len(current["cases"]) == 4
    for name, rows in current["cases"].items():
        assert len({point["seed"] for point in rows}) == len(rows) == 43
        if name == "control":
            continue
        overlap = [point for point in rows if point["seed"] in SEEDS]
        prior = previous[name]["candidate"]
        assert tuple(p["seed"] for p in overlap) == SEEDS
        assert [p["expected"] for p in overlap] == prior["expected"]
        assert [p["verdict"] for p in overlap] == prior["checks"]
        assert [p["rows"] for p in overlap] == prior["values"]
        assert [p["error"] for p in overlap] == prior["errors"]

    assert current["summary"]["36-19-native-first"] == {"correct": 36, "wrong_number": 6, "shape": 1}
    assert current["summary"]["36-19-langchain-first"] == {"correct": 41, "wrong_number": 2}
    assert current["summary"]["36-19-llamaindex-first"] == {"correct": 36, "wrong_number": 6, "read_error": 1}
    for path in ("native", "langchain", "llamaindex"):
        points = {p["seed"]: p for p in current["cases"][f"36-19-{path}-first"]}
        assert points[92]["expected"] == 92 and points[92]["rows"] == [[93]]
        assert points[103]["expected"] == 0 and points[103]["rows"] == [[1]]
        assert points[104]["expected"] == 1 and points[104]["rows"] == [[1]]
