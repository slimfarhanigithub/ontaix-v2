"""Reproduce the full ordered new question bank and both independently authored controls."""

import json

import pytest

from trial import grounded_inputs as study
from trial import grounded_python, grounded_sqlite
from trial.end_score import correct_gap
from trial.end_to_end import ARMS
from trial.grounded_five import native
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def test_new_questions_across_all_five_and_sealed_native_grammars():
    jobs, pins = study.registered()
    assert len(jobs) == len(pins["order"]) == 90
    assert {j["arm"] for j in jobs} == set(ARMS)
    assert len({j["question"] for j in jobs}) == 15
    for j, digest in zip(jobs, pins["order"], strict=True):
        if j["arm"] == "native":
            assert _sha(compact(native(j))) == digest


def test_independent_references_and_visible_populations_match_the_original_locks():
    primary, extra = study.targets()
    assert len(primary) == 96 and len(extra) == 12
    assert all(a == b and type(a) is int for a, b in primary.values())
    assert all(a == b != 0 for a, b in extra.values())
    assert all(a == b == 0 for (_, _, seed), (a, b) in primary.items() if seed == 0)


@pytest.mark.parametrize("d", study.DOMAINS)
def test_witness_results_are_independent_of_physical_order(d):
    visible, _ = study.population(d, study.COUNTER)
    reversed_rows = tuple(list(reversed(rows)) for rows in visible)
    for i in range(4):
        value = grounded_python.answer(d, i, visible)
        assert (
            value
            == grounded_sqlite.answer(d, i, reversed_rows)
            == grounded_python.answer(d, i, reversed_rows)
        )
    for answers in (grounded_python, grounded_sqlite):
        with pytest.raises(ValueError):
            answers.answer(d, 4, visible)


def test_registered_refusals_are_specific():
    gaps = json.loads((study.ROOT / "gaps.json").read_text(encoding="utf-8"))
    assert set(gaps) == {"51", "52", "53"}
    for names in gaps.values():
        assert names and all(correct_gap([name], names) for name in names)
        assert not correct_gap(["information"], names)


def test_hashed_sources_and_targets_cannot_drift():
    assert study.manifest() == json.loads((study.ROOT / "inputs.json").read_text(encoding="utf-8"))


def test_locked_experiment_rejects_modified_and_missing_decisions():
    from trial import grounded_study as run

    jobs, pins = run.locked()
    assert len(jobs) == len(pins["order"]) == 90
    with pytest.raises(ValueError):
        run.locked_inputs("", "0" * 64)
    with pytest.raises(ValueError):
        run.locked_inputs("", _sha(""))


def test_registration_cannot_be_substituted(tmp_path, monkeypatch):
    from trial import grounded_study as run

    (tmp_path / "inputs.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(run, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        run.locked()
