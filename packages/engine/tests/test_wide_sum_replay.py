"""Keep every previous failure and every supported veto in the comparison."""

import json
from collections import Counter

from trial.wide_sum_replay import ROOT, replay


def test_wide_sums_replay_and_prior_failures():
    data = replay()
    assert data == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert len(data["cases"]) == 28
    assert sum(map(len, data["cases"].values())) == 1120
    assert sum(n for k, n in data["pairs"].items() if k.startswith("read_error_to_")) == 60
    assert sum(data["pairs"].values()) == 1120
    assert data["pairs"] == {"correct_to_correct": 1060, "read_error_to_correct": 60}
    for rows in data["cases"].values():
        assert all(r["rows"] == [[r["expected"]]] and type(r["rows"][0][0]) is int for r in rows)
    assert set(data["comparison"]) == {"full", "supplement"}
    for group, study in data["comparison"].items():
        assert set(study["combined"]) == set(study["previous"]) == {"native", "langchain", "llamaindex"}
        for arm, result in study["combined"].items():
            for section, affected in (
                ("first", {"40-01", "40-02", "40-05", "40-08"}),
                ("repeats", {"40-01"}),
            ):
                old = study["previous"][arm][section]["attempts"]
                current = result[section]["attempts"]
                assert old.keys() == current.keys()
                changed = {k: (old[k], current[k]) for k in old if old[k] != current[k]}
                expected = affected if group == "full" else set()
                assert changed == {k: ("read_error", "correct") for k in expected}
            assert result["gaps"] == study["previous"][arm]["gaps"]
            assert Counter(result["gaps"].values()) == {"correct_gap": 6}
            assert result["first"]["verdicts"]["blocked"] == 2
            assert len(result["first"]["attempts"]) == 27
            assert len(result["repeats"]["attempts"]) == 3
    for key, rows in data["cases"].items():
        assert len(rows) == (45 if key.startswith("40-") else 31)
        assert len(set(r["seed"] for r in rows)) == len(rows)
