"""Audit the complete archive and the separation between questions and repeated inputs."""

import json

import pytest

from trial import calendar_replay as audit
from trial import calendar_study as study
from trial.transfer_replay import evaluate
from trial.transfer_study import Attempt


def test_a_failure_after_the_third_population_still_counts():
    attempt = Attempt(36, 14, "langchain", False, "sql", "original", "fixed")
    points = [dict(verdict="correct", rows=[[0]], read_ms=2, error=None) for _ in study.SEEDS]
    points[-1] = dict(verdict="planner", rows=None, read_ms=None, error="NOT_SUPPORTED")
    controls = {attempt.key + "-candidate": points}
    options = dict(seeds=study.SEEDS, reference=lambda d, s: (0,) * 20)
    row = evaluate(attempt, controls, "candidate", **options)
    assert row["verdict"] == "planner"
    assert row["checks"] == ["correct"] * 18 + ["planner"]
    assert row["read_ms"] == [2] * 18
    points.pop()
    with pytest.raises(ValueError):
        evaluate(attempt, controls, "candidate", **options)


def test_all_versions_replay_with_the_same_frozen_inputs():
    result = audit.replay()
    assert result == json.loads((audit.ROOT / "results.json").read_text(encoding="utf-8"))
    assert result["controls"] == sum(result["observed"].values()) == 144 * 19
    assert len(result["cases"]) == 264
    for phases in result["cases"].values():
        assert phases["candidate"]["expected"] == phases["archived"]["expected"]
        for row in phases.values():
            assert len(row["expected"]) == len(row["checks"]) == 19
    for phase in ("archived", "candidate"):
        scores = result["summary"][phase]
        assert set(scores) == {"native", "langchain", "llamaindex"}
        for arm, path in scores.items():
            assert sum(path["first"].values()) == 64
            assert sum(path["repeat"].values()) == 8
            assert path["unsupported"] == {"correct_gap": 16}
            assert sum(path["first_cells"].values()) == 64 * 19
            assert sum(path["repeat_cells"].values()) == 8 * 19
            stability = path["stability"]
            assert len(stability["identical"]) + len(stability["changes"]) == 8
            numeric = {}
            for versions in result["cases"].values():
                row = versions[phase]
                if row["arm"] == arm and set(row["checks"]) <= {"correct", "wrong_number"}:
                    numeric.setdefault(row["id"], {})[row["repeat"]] = row["values"]
            pairs = {key: pair for key, pair in numeric.items() if len(pair) == 2}
            assert pairs and set(stability["both_numeric"]) == set(pairs)
            assert set(stability["same_numbers"]) == {
                key for key, pair in pairs.items() if pair[False] == pair[True]
            }


def test_integer_comparison_correction_is_observable_without_crediting_a_refusal():
    cases = audit.replay()["cases"]
    assert cases["36-14-native-first"]["candidate"]["checks"] == ["false_refusal"] * 19
    pair = cases["36-14-langchain-first"]
    i = study.SEEDS.index(54)
    assert pair["archived"]["expected"][i] == 13
    assert pair["archived"]["values"][i] == [[0]]
    assert pair["candidate"]["values"][i] == [[13]]
