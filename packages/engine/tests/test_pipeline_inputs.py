"""Cross-check the registered questions, references, releases and source lock."""

import json
from collections import Counter

import pytest

from trial import pipeline_inputs as inputs
from trial import pipeline_python, pipeline_sqlite, pipeline_study
from trial.end_to_end import ARMS
from trial.postgres_load import _sha


def test_history_includes_last_comparison_and_development_probes():
    known = inputs.history()
    previous = inputs.ROOT.parent / "operation-five"
    old = json.loads((previous / "questions.json").read_text(encoding="utf-8"))
    targeted = json.loads((previous / "diagnostic.json").read_text(encoding="utf-8"))
    assert {q["question"] for q in old} | {q for _, q in targeted["probes"]} <= known
    assert not {j["question"] for j in inputs.load("questions.json")} & known


def test_all_questions_and_calendar_repeats_are_present_and_ordered():
    jobs, pins = pipeline_study.locked()
    assert len(jobs) == len(pins["order"]) == 90
    assert Counter(j["arm"] for j in jobs) == {arm: 18 for arm in ARMS}
    original = {}
    for job, digest in zip(jobs, pins["order"], strict=True):
        assert job["skip"] is None
        key = (job["arm"], job["domain"], job["index"])
        if job["repeat"]:
            assert job["index"] == 2
            assert original[key] == digest
        else:
            assert key not in original
            original[key] = digest
    assert len(original) == 75


def test_manifest_covers_existing_engine_and_new_answer_keys():
    manifest = inputs.manifest()
    assert _sha((inputs.ROOT / "inputs.json").read_text(encoding="utf-8")) == pipeline_study.MANIFEST
    assert manifest == inputs.load("inputs.json")
    files = set(manifest["inputs"])
    assert set(inputs.load("sources.json")) <= files
    for part in (
        "stage_path",
        "pipeline_python",
        "pipeline_sqlite",
        "pipeline_counterexamples",
        "pipeline_five",
        "pipeline_study",
        "pipeline_audit",
        "pipeline_replay",
        "paired_screen",
    ):
        assert "packages/engine/trial/" + part + ".py" in files
    assert "packages/engine/ontaix_engine/analytics/compiler.py" in files


def test_references_agree_on_all_primary_and_witness_installations():
    values = inputs.values()
    assert len(values["targets"]) == 108
    assert len({r["source"] for r in values["populations"]}) == 27
    assert len({r["install"] for r in values["populations"]}) == 27
    main, extra = inputs.targets()
    assert len(main) == 96 and len(extra) == 12
    assert all(a == b and a != 0 for a, b in extra.values())
    hand = {51: (12, 2, 3, 42), 52: (7, 2, 4, 3), 53: (401, 4, 2, 8)}
    for domain, expected in hand.items():
        assert tuple(extra[domain, i, 8][0] for i in range(4)) == expected
    constants = {}
    for domain in hand:
        for i in range(4):
            values_for_item = {main[domain, i, seed][0] for seed in range(8)}
            if len(values_for_item) == 1:
                constants[domain, i] = values_for_item.pop()
                assert extra[domain, i, 8][0] != constants[domain, i]
    assert constants == {(52, 1): 1, (53, 2): 0}


def test_answers_are_invariant_to_row_order():
    for domain in (51, 52, 53):
        for seed in range(9):
            visible, _ = inputs.population(domain, seed)
            reverse = tuple(t[::-1] for t in visible)
            for i in range(4):
                expected = pipeline_python.answer(domain, i, visible)
                assert expected == pipeline_python.answer(domain, i, reverse)
                assert expected == pipeline_sqlite.answer(domain, i, reverse)


def test_false_agreement_or_missing_witness_cannot_register(monkeypatch):
    monkeypatch.setattr(pipeline_python, "answer", lambda *_: 0)
    with pytest.raises(ValueError):
        inputs.values()
    monkeypatch.setattr(pipeline_sqlite, "answer", lambda *_: 0)
    with pytest.raises(ValueError):
        inputs.values()


@pytest.mark.parametrize("names", [[], [""], [" "], ["..."], [False], ["4"], ["officer", "officer"]])
def test_bad_names_rejected_before_model_use(names, monkeypatch):
    data = inputs.refusals()
    data["51"] = names
    monkeypatch.setattr(inputs, "load", lambda _: data)
    with pytest.raises(ValueError):
        inputs.refusals()
