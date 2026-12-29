"""Preserve all original outcomes, witness failures and constraints of the registered trial."""

import pytest

from trial import pipeline_replay as replay
from trial.paired_screen import evaluate
from trial.postgres_load import _sha


@pytest.fixture(scope="module")
def result():
    assert (
        _sha((replay.ROOT / "pins.json").read_text(encoding="utf-8"))
        == "4cc180434a578cdcf58b07283669bc608addf4d0ee50d02e6e4287fc89dbee66"
    )
    return replay.audit()


def test_evidence_keeps_every_scheduled_position_and_both_phases(result):
    main, extra = result
    assert len(main["cases"]) == 90 and len(extra["cells"]) == 17
    assert (main["events"], extra["events"]) == (761, 91)
    assert (main["populations"], extra["populations"]) == (24, 3)
    assert (main["actual_reads"], extra["actual_reads"]) == (104, 13)
    assert sum(c["status"] == "plan" for c in extra["cells"]) == 4
    assert sum(cell["status"] == "plan" for c in main["cases"] for cell in c["populations"]) == 64
    score = evaluate(main, extra)
    assert not score["qualifies"]
    assert {k for k, v in score["criteria"].items() if not v} == {"accuracy", "strict_wins"}


def test_peer_advantage_is_limited_to_filtered_calculations(result):
    main, extra = result
    score = evaluate(main, extra)
    keys = (
        "correct",
        "including_witness",
        "false_acceptances",
        "wrong_primary",
        "wrong_repeat",
        "wrong_witness",
    )
    for arm, expected in {
        "native": (0, 0, 0, 0, 0, 0),
        "langchain": (1, 1, 3, 21, 0, 3),
        "llamaindex": (1, 1, 3, 10, 0, 2),
        "haystack": (2, 2, 2, 8, 0, 0),
        "pydantic_ai": (2, 2, 2, 8, 0, 0),
    }.items():
        assert tuple(score["arms"][arm][k] for k in keys) == expected
        row = main["arms"][arm]
        assert row["repeat_text"] == row["repeat_status_and_values"] == 3
        assert row["correct_twice"] == row["refusals"] == 0
        if arm != "native":
            assert main["pairs"][arm] == dict(
                native_only=0, peer_only=expected[0], both=0, neither=15 - expected[0]
            )
    assert {(c["domain"], c["index"]) for c in main["cases"] if c["status"] == "correct"} == {
        (51, 0),
        (52, 0),
    }
    assert main["arms"]["native"]["first_status"] == dict(invalid=13, blocked=2)
    assert main["arms"]["native"]["actual_reads"] == 0


def test_no_wrong_number_is_not_a_pass_without_a_query(result):
    main, extra = result
    assert not any(c["arm"] == "native" for c in extra["cells"])
    native = [c for c in main["cases"] if c["arm"] == "native"]
    assert len(native) == 18 and all(c["kind"] in {"invalid", "blocked"} for c in native)
    assert all(p["observed"] is None for c in native for p in c["populations"])
    gaps = [c for c in main["cases"] if c["index"] == 4]
    assert len(gaps) == 15 and sum(c["kind"] == "sql" for c in gaps) == 4
    assert all(not c["populations"] for c in gaps)
    assert sum(c["attempted"] is True for c in gaps) == 10


def test_decision_substitution_is_rejected_by_replay(monkeypatch):
    pins = replay.load("pins.json")
    pins["files"]["decisions.jsonl"] = "f" * 64
    load = replay.load
    monkeypatch.setattr(replay, "load", lambda name: pins if name == "pins.json" else load(name))
    with pytest.raises(ValueError):
        replay.audit()
