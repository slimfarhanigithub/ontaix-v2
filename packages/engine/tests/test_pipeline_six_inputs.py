"""Cross-check the registered questions, references, witnesses and source lock of the second study."""

import json
from collections import Counter

from trial import pipeline_six_inputs as inputs
from trial import pipeline_six_study
from trial.end_to_end import ARMS
from trial.postgres_load import _sha

HAND = {
    (51, 0): 450,
    (51, 1): 750,
    (51, 2): 3,
    (51, 3): 2,
    (52, 0): 2,
    (52, 1): -2,
    (52, 2): 7,
    (52, 3): 2,
    (53, 0): 3,
    (53, 1): 2,
    (53, 2): 4,
    (53, 3): 1600,
}
CONSTANT = {(51, 2): 0, (52, 0): 0}
WITNESS = 8


def _targets() -> dict[tuple[int, int, int], int]:
    return {(t["domain"], t["seed"], t["index"]): t["value"] for t in inputs.values()["targets"]}


def test_no_question_repeats_an_earlier_bank():
    known = inputs.history()
    first = json.loads((inputs.ROOT.parent / "pipeline-five" / "questions.json").read_text(encoding="utf-8"))
    assert {q["question"] for q in first} <= known
    assert not {j["question"] for j in inputs.load("questions.json")} & known


def test_all_questions_and_calendar_repeats_are_present_and_ordered():
    jobs, pins = pipeline_six_study.locked()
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


def test_manifest_matches_the_registered_inputs_and_covers_the_answer_keys():
    manifest = inputs.manifest()
    assert _sha((inputs.ROOT / "inputs.json").read_text(encoding="utf-8")) == pipeline_six_study.MANIFEST
    assert manifest == inputs.load("inputs.json")
    files = set(manifest["inputs"])
    assert set(inputs.load("sources.json")) <= files
    for part in (
        "span_evidence_choice_path",
        "pipeline_six",
        "pipeline_six_population",
        "pipeline_six_python",
        "pipeline_six_sqlite",
        "pipeline_six_witnesses",
        "paired_screen",
    ):
        assert "packages/engine/trial/" + part + ".py" in files


def test_registered_targets_are_the_agreed_values():
    assert inputs.values() == inputs.load("targets.json")
    assert len(_targets()) == 108


def test_each_witness_value_equals_the_hand_calculation():
    targets = _targets()
    assert {(d, i): targets[d, WITNESS, i] for d, i in HAND} == HAND
    assert all(HAND.values())


def test_both_references_ignore_the_order_of_the_rows():
    targets = _targets()
    for name in (inputs.PYTHON, inputs.SQLITE):
        answer = inputs.authored(name).answer
        for d, seed, i in targets:
            visible, _ = inputs.population(d, seed)
            turned = tuple(list(reversed(rows)) for rows in visible)
            assert answer(d, i, turned) == targets[d, seed, i], (name, d, seed, i)


def test_constant_questions_are_the_reported_ones_and_their_witness_differs():
    targets = _targets()
    constant = {}
    for d, i in HAND:
        primary = {targets[d, seed, i] for seed in range(WITNESS)}
        if len(primary) == 1:
            constant[d, i] = primary.pop()
    assert constant == CONSTANT
    assert all(targets[d, WITNESS, i] != value for (d, i), value in constant.items())
