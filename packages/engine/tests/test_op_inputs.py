"""Hand-calculated witnesses and independent references for the sealed business questions."""

import json

import pytest

from trial import op_inputs as inputs
from trial import op_python, op_sqlite


def test_history_includes_both_development_sets_and_nothing_in_the_new_bank():
    known = inputs.history()
    questions = json.loads((inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    assert not {j["question"] for j in questions} & known
    for folder in ("intent-five", "frame-calibration"):
        rows = json.loads((inputs.ROOT.parent / folder / "questions.json").read_text(encoding="utf-8"))
        assert {j["question"] for j in rows} <= known


def test_references_agree_on_all_primary_and_diagnostic_installations():
    values = inputs.values()
    assert len(values["targets"]) == 108
    assert len({r["source"] for r in values["populations"]}) == 27


def test_false_agreement_or_missing_witness_cannot_register(monkeypatch):
    monkeypatch.setattr(op_python, "answer", lambda *_: 0)
    with pytest.raises(ValueError):
        inputs.values()
    monkeypatch.setattr(op_sqlite, "answer", lambda *_: 0)
    with pytest.raises(ValueError):
        inputs.values()
