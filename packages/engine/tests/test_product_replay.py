"""Preserve original arithmetic failures and every withheld attempt."""

import json

from trial.product_replay import ROOT, replay


def test_reconcile_and_report_all_product_observations():
    data = replay()
    assert data == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert data["read_ms"]["count"] == 455
    cases = data["cases"]
    assert len(cases) == 14
    assert all(len(group) == 35 for group in cases.values())
    assert data["summary"]["36-11-native-first"] == {"blocked": 35}
    for key in ("34-19-llamaindex-first", "36-11-llamaindex-first"):
        archived = cases[key + "-before"]
        assert any(p["error"] == "NUMERIC_VALUE_OUT_OF_RANGE" and p["seed"] == 54 for p in archived)
        for before, after in zip(archived, cases[key], strict=True):
            assert (after["seed"], after["expected"]) == (before["seed"], before["expected"])
            assert after["verdict"] == "correct"
            if before["verdict"] == "correct":
                assert before["rows"] == after["rows"]
    for key, counts in data["summary"].items():
        if "-" in key and key.split("-")[-1] in ("negative", "positive", "zero"):
            assert counts == {"correct": 35}


def test_calendar_results_are_preserved_before_correction():
    from trial.calendar_replay import ROOT as older
    from trial.calendar_study import SEEDS

    original = json.loads((older / "results.json").read_text(encoding="utf-8"))["cases"]
    current = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["cases"]
    for key in ("34-19", "36-11"):
        for arm in ("native", "langchain", "llamaindex"):
            name = f"{key}-{arm}-first"
            points = current.get(name + "-before", current[name])
            prior = original[name]["candidate"]
            common = [point for point in points if point["seed"] in SEEDS]
            assert tuple(point["seed"] for point in common) == SEEDS
            assert [point["expected"] for point in common] == prior["expected"]
            assert [point["verdict"] for point in common] == prior["checks"]
            if prior["values"]:
                assert [point["rows"] for point in common] == prior["values"]
                assert [point["error"] for point in common] == prior["errors"]
            else:
                assert name == "36-11-native-first" and all(point["rows"] is None for point in common)
