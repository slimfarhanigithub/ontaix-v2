"""Audit the entire semantic run from sealed decisions, synthetic events and dual references."""

import json

import pytest

from trial import semantic_replay as run


def test_results_include_all_questions_and_verified_counterexamples():
    primary, extra = run.audit()
    assert len(primary["cases"]) == 90
    assert primary["actual_reads"] == 144 and extra["actual_reads"] == 16
    assert all(arm["repeat_text"] == arm["repeat_status_and_values"] == 3 for arm in primary["arms"].values())
    assert sum(arm["admitted_on_missing"] for arm in primary["arms"].values()) == 6
    assert len(extra["cells"]) == 21
    assert primary["events"] + extra["events"] == 974
    assert {name: r["correct"] for name, r in primary["arms"].items()} == {
        "native": 0,
        "langchain": 2,
        "llamaindex": 4,
        "haystack": 1,
        "pydantic_ai": 1,
    }
    for case in primary["cases"]:
        if case["index"] == 4:
            assert not case["populations"]
            assert case["status"] == ("invalid" if case["arm"] == "native" else "false_acceptance")
        else:
            assert len(case["populations"]) == 8
    assert all(c["index"] != 4 for c in extra["cells"])


@pytest.mark.parametrize("filename", ["results.json", "stress.json", "observations.jsonl", "decisions.jsonl"])
def test_locked_audit_rejects_an_altered_record(tmp_path, monkeypatch, filename):
    for name in run.PINS:
        data = (run.ROOT / name).read_text(encoding="utf-8")
        (tmp_path / name).write_text(data + (" " if filename == name else ""), encoding="utf-8")
    monkeypatch.setattr(run, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        run.audit()


def test_rebinding_a_valid_witness_read_to_another_position_fails():
    raw = (run.ROOT / "decisions.jsonl").read_text(encoding="utf-8")
    log = list(map(json.loads, (run.ROOT / "observations.jsonl").read_text(encoding="utf-8").splitlines()))
    first = next(item for item in log[run.SPLIT :] if "position" in item)
    first["position"] += 1
    with pytest.raises(ValueError):
        run.reproduce(raw, run.PINS["decisions.jsonl"], log, run.SPLIT)
