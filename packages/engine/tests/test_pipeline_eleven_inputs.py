"""Cross-check the registered questions, references, witnesses and source lock of the seventh study."""

import json
from collections import Counter

import pytest

from trial import pipeline_eleven_inputs as inputs
from trial import pipeline_eleven_study, pipeline_ten_inputs
from trial.end_to_end import ARMS
from trial.postgres_load import _sha

HAND = {
    (63, 0): 12,
    (63, 1): 2,
    (63, 2): 42,
    (63, 3): 40000,
    (64, 0): 6000,
    (64, 1): 2,
    (64, 2): 3,
    (64, 3): 1550,
    (65, 0): 220,
    (65, 1): 4,
    (65, 2): 2,
    (65, 3): 2,
}
CONSTANT: dict[tuple[int, int], int] = {}
WITNESS = 8


@pytest.fixture(scope="module")
def targets() -> dict[tuple[int, int, int], int]:
    return {(t["domain"], t["seed"], t["index"]): t["value"] for t in inputs.values()["targets"]}


def test_no_question_repeats_an_earlier_bank():
    known = inputs.history()
    sixth = json.loads((pipeline_ten_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    assert len(known) == 367 and {q["question"] for q in sixth} <= known
    bank = inputs.load("questions.json")
    assert not {j["question"] for j in bank} & known
    assert inputs.ineligible(bank, known) == []


def test_all_questions_and_calendar_repeats_are_present_and_ordered():
    jobs, pins = pipeline_eleven_study.locked()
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
    assert _sha((inputs.ROOT / "inputs.json").read_text(encoding="utf-8")) == pipeline_eleven_study.MANIFEST
    assert manifest == inputs.load("inputs.json") and manifest["candidate"] == "238656f"
    files = set(manifest["inputs"])
    assert set(inputs.load("sources.json")) <= files
    for part in (
        "span_draft_path",
        "pipeline_seven",
        "pipeline_seven_admission",
        "pipeline_eight_score",
        "pipeline_nine_names",
        "pipeline_ten_score",
        "pipeline_eleven_bound",
        "pipeline_eleven_population",
        "pipeline_eleven_score",
        "pipeline_eleven_python",
        "pipeline_eleven_sqlite",
        "pipeline_eleven_witnesses",
    ):
        assert "packages/engine/trial/" + part + ".py" in files


def test_registered_targets_are_the_agreed_values(targets):
    assert inputs.values() == inputs.load("targets.json")
    assert len(targets) == 108


def test_each_witness_value_equals_the_hand_calculation(targets):
    assert {(d, i): targets[d, WITNESS, i] for d, i in HAND} == HAND
    assert all(HAND.values())


def test_both_references_ignore_the_order_of_the_rows(targets):
    for name in (inputs.PYTHON, inputs.SQLITE):
        answer = inputs.authored(name).answer
        for d, seed, i in targets:
            visible, _ = inputs.population(d, seed)
            turned = tuple(list(reversed(rows)) for rows in visible)
            assert answer(d, i, turned) == targets[d, seed, i], (name, d, seed, i)


def test_constant_questions_are_the_reported_ones_and_their_witness_differs(targets):
    constant = {}
    for d, i in HAND:
        primary = {targets[d, seed, i] for seed in range(WITNESS)}
        if len(primary) == 1:
            constant[d, i] = primary.pop()
    assert constant == CONSTANT
    assert all(targets[d, WITNESS, i] != value for (d, i), value in constant.items())
