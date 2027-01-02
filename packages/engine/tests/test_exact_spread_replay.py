"""Audit overlap, output bounds, and every dismissed integer result."""

import json

from trial.exact_spread_replay import ROOT, replay
from trial.spread_replay import ROOT as previous


def test_reconcile_spreads():
    data = replay()
    assert data == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    old = json.loads((previous / "results.json").read_text(encoding="utf-8"))
    assert sum(map(len, data["cases"].values())) == 498
    assert len(data["cases"]) == 42
    for name in ("36-19-native-first", "36-19-langchain-first", "36-19-llamaindex-first"):
        archived = data["cases"][name + "-before"]
        current = data["cases"][name]
        prior = old["cases"][name]
        assert len(prior) == len(archived) == len(current) == 43
        for p, a, c in zip(prior, archived, current, strict=True):
            for field in ("seed", "expected", "verdict", "error", "rows"):
                assert p[field] == a[field]
            assert a["seed"] == c["seed"] and a["expected"] == c["expected"]
            assert c["verdict"] == "correct" and c["rows"] == [[c["expected"]]]


def test_true_integer_overflow_is_visible():
    data = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    controls = {k: v for k, v in data["cases"].items() if not k.startswith("36-")}
    assert sum(map(len, controls.values())) == 240
    errors = 0
    for key, rows in controls.items():
        for r in rows:
            if "-integer-" in key and r["expected"] >= 2**63:
                assert r["verdict"] == "read_error"
                assert r["error"] in ("NUMERIC_VALUE_OUT_OF_RANGE", "INVALID_CAST_ARGUMENT")
                assert not r["rows"]
                errors += 1
            else:
                assert r["verdict"] == "correct" and r["rows"] == [[r["expected"]]]
    assert errors > 0
