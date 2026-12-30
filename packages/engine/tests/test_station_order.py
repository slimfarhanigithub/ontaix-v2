"""An unseen event-order trial, keeping both releases and the unchanged prompt separate."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from ontaix_engine.native import prompts
from trial import station_order as trial


def test_separate_candidate_and_identical_release_without_labels(monkeypatch: pytest.MonkeyPatch) -> None:
    read = Path.read_text

    def guard(path: Path, *args, **kwargs) -> str:
        assert path.name in {"questions.json", "protocol.md"}
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guard)
    jobs = trial.schedule()
    assert len(jobs) == 96
    assert Counter(j["arm"] for j in jobs) == dict.fromkeys(trial.ARMS, 24)
    for i, job in enumerate(jobs[:48]):
        assert jobs[95 - i] == dict(job, order="reverse")
        assert job["arm"] == trial.ARMS[(i // 4 + i % 4) % 4]
    first = {j["arm"]: j for j in jobs[:4]}
    old = trial.native_body(first["native"])
    new = trial.native_body(first["ranked"])
    assert old["messages"][0]["content"] == prompts.DRAFT_QUERY
    assert new["messages"][0]["content"] == prompts.DRAFT_QUERY + "\n\n" + trial.HINT
    assert old["messages"][1] == new["messages"][1]
    for arm in ("langchain", "llamaindex"):
        peer = trial.peer_job(first[arm])
        assert peer["context"] in old["messages"][1]["content"]
        assert "memory.ops.stops" in peer["context"]
        assert "readings" not in peer["context"]


@pytest.mark.parametrize("seed", [61417, 67211, 70459])
def test_stop_data(seed: int) -> None:
    data = trial.rows(seed)
    assert len(data) == len({r[0] for r in data})
    assert {r[5] for r in data} == {"East", "West"}
    assert any(r[4] == 0 for r in data)
    assert any(r[4] > 0 and r[3] == "C" for r in data)
    assert set(r[3] for r in data) == set("TCL")
    assert len({r[1] for r in data}) == 79
    assert 1 in Counter(r[1] for r in data).values()
    assert all(r[0] > 0 and r[4] >= 0 for r in data)
    assert not trial.allowed("SELECT count(*) FROM memory.ops.readings")
    assert trial.allowed("SELECT count(*) FROM memory.ops.stops")


def test_stop_counts_dates_and_filter_placement() -> None:
    from datetime import date

    from trial.station_score import python_answers, sqlite_answers

    a = date(2026, 1, 1)
    b = date(2026, 2, 1)
    data = [
        (101, 1, b, "C", 12, "West"),
        (55, 1, a, "T", 3, "West"),
        (16, 1, a, "L", 5, "East"),
        (18, 1, b, "T", 9, "East"),
        (42, 2, a, "C", 17, "East"),
        (19, 2, a, "C", 11, "West"),
        (24, 3, b, "L", 23, "East"),
        (1, 3, b, "L", 6, "East"),
    ]
    reference = dict(zip([f"A{i:02}" for i in range(1, 11)], [2, 2, 11, 4, 11, 1, 23, 9, 1, 29], strict=True))
    assert python_answers(data) == reference
    assert sqlite_answers(data) == reference


def test_native_ranked_variant_cannot_reach_an_unreleased_binding() -> None:
    for job in trial.schedule():

        def forbidden(sql):
            pytest.fail("unexpected plan")

        sql = "SELECT COUNT(*) FROM memory.ops.readings"
        if job["id"].startswith("U"):
            sql = "SELECT COUNT(*) FROM memory.ops.stops"
        reply = {"sql": sql}
        if job["arm"] in ("ranked", "native"):
            reply = dict(proposal=dict(sql=sql, answerable=True, missing=[]))
        assert "failed" in trial.proposal(job, reply, forbidden)


def test_all_reference_instructions_match_the_seal_and_independent_answers() -> None:
    from trial.station_score import python_answers, sqlite_answers, verify_rules

    verify_rules()
    for seed in trial.SEEDS:
        data = trial.rows(seed)
        assert python_answers(data) == sqlite_answers(data[::-1])
        assert all(type(v) is int and v > 0 for v in python_answers(data).values())


def test_stop_study_replays_all_96_calls_and_no_unsupported_read() -> None:
    from trial.station_score import replay

    scores = replay()
    assert len(scores) == 96
    for s in scores:
        if s["id"].startswith("U"):
            assert s["verdict"] == "correct_gap" and s["answers"] == [None] * 3


def test_unrelated_explanation_is_not_a_valid_refusal() -> None:
    from trial.meter_score import verdict
    from trial.station_score import TERMS

    assert verdict("U02", dict(gap=["Stop.Driver"]), [None] * 3, [], terms=TERMS) == "correct_gap"
    assert verdict("U02", dict(gap=["Stop.Depot"]), [None] * 3, [], terms=TERMS) == "wrong_gap"
    assert verdict("U01", dict(gap=["Stop.Depot"]), [None] * 3, [], terms=TERMS) == "wrong_gap"


def test_sort_sensitivity_and_paired_decision() -> None:
    from trial.station_score import AFTER, BEFORE, CONTROLS, compare, replay, sensitivity

    assert sensitivity() == {"date": [], "id": [(67211, "A01"), (67211, "A06")]}
    scores = replay()
    counts = {}
    for arm in trial.ARMS:
        correct = [s["id"] for s in scores if s["arm"] == arm and s["verdict"] == "correct"]
        counts[arm] = [sum(k in group for k in correct) for group in (AFTER, BEFORE, CONTROLS)]
    assert counts == dict(native=[3, 0, 3], ranked=[8, 2, 3], langchain=[6, 3, 6], llamaindex=[7, 3, 6])
    changes = compare(scores, "native", "ranked")
    assert changes["lost"] == []
    assert Counter(change.split()[0] for change in changes["gained"]) == {"forward": 3, "reverse": 4}
