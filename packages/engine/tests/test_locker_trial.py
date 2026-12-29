"""Audit definitions without leaking hidden labels or changing native defaults."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from ontaix_engine.native import prompts
from trial import locker_trial as trial
from trial.station_order import HINT


def test_release_assignment_and_held_out_instructions(monkeypatch: pytest.MonkeyPatch) -> None:
    read = Path.read_text

    def guard(path: Path, *args, **kwargs) -> str:
        assert path.name in {"questions.json", "protocol.md"}
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guard)
    jobs = trial.schedule()
    assert len(jobs) == 224
    assert Counter((j["arm"], j["defined"]) for j in jobs) == {
        (arm, defined): 28 for arm in trial.ARMS for defined in (True, False)
    }
    for i, job in enumerate(jobs[:112]):
        assert jobs[223 - i] == dict(job, order="reverse")
        assert job["arm"] == trial.ARMS[(i // 8 + i % 4) % 4]
        assert job["defined"] == bool((i // 4) % 2 ^ (i // 8) % 2)
        assert set(job) == {"arm", "defined", "id", "question", "order"}
    for i in range(0, 112, 4):
        group = {j["arm"]: j for j in jobs[i : i + 4]}
        control = trial.native_body(group["native"])["messages"]
        candidate = trial.native_body(group["ranked"])["messages"]
        assert control[0]["content"] == prompts.DRAFT_QUERY
        assert candidate[0]["content"] == prompts.DRAFT_QUERY + "\n\n" + HINT
        assert control[1] == candidate[1]
        for arm in ("langchain", "llamaindex"):
            peer = trial.peer_job(group[arm])
            assert peer["context"] in control[1]["content"]
            assert ("definition=" in peer["context"]) == group[arm]["defined"]
            assert "memory.ops.scans" in peer["context"] and "stops" not in peer["context"]


@pytest.mark.parametrize("seed", [18047, 27259, 90631])
def test_three_kinds_of_lockers_and_six_released_columns(seed: int) -> None:
    data = trial.rows(seed)
    assert len(data) == len({r[0] for r in data})
    assert {r[5] for r in data} == {"Oak", "Elm"}
    assert {r[3] for r in data} == {"W", "F", "K"}
    days = [Counter(r[2] for r in data if r[1] == k) for k in {r[1] for r in data}]
    assert len(days) == 101
    assert any(g.total() == 1 for g in days)
    assert any(len(g) == 1 and g.total() > 1 for g in days)
    assert sum(len(g) > 1 and g[min(g)] >= 2 and g[max(g)] >= 2 for g in days) > 70
    assert all(r[0] > 0 and r[4] >= 0 for r in data)
    assert not trial.allowed("SELECT count(*) FROM memory.ops.stops")
    assert not trial.allowed("SELECT sum(duration) FROM memory.ops.scans")
    assert trial.allowed("SELECT count(*) FROM memory.ops.scans")


def test_exact_hand_scored_example_and_sealed_reference() -> None:
    from datetime import date

    from trial.locker_score import select, sqlite_all, verify_packet

    verify_packet()
    a, b = date(2026, 1, 1), date(2026, 3, 7)
    scans = [
        (77, 1, b, "W", 14, "Oak"),
        (22, 1, a, "W", 7, "Elm"),
        (10, 1, a, "F", 4, "Elm"),
        (50, 1, b, "K", 8, "Oak"),
        (91, 2, a, "K", 11, "Oak"),
        (13, 2, a, "W", 3, "Elm"),
        (45, 3, b, "F", 2, "Elm"),
    ]
    expected = {f"A{i:02}": v for i, v in enumerate([9, 13, 1, 1, 10, 19, 1, 1, 2, 2, 19, 19], 1)}
    assert select(scans) == sqlite_all(scans[::-1]) == expected
    for seed in trial.SEEDS:
        data = trial.rows(seed)
        assert select(data) == sqlite_all(data[::-1])


def test_unsupported_and_unreleased_never_require_a_plan() -> None:
    def forbidden(sql):
        pytest.fail("unexpected plan")

    for job in trial.schedule():
        sql = "SELECT COUNT(*) FROM memory.ops.stops"
        if job["id"].startswith("U"):
            sql = "SELECT COUNT(*) FROM memory.ops.scans"
        reply = {"sql": sql}
        if job["arm"] in ("ranked", "native"):
            reply = dict(proposal=dict(sql=sql, answerable=True, missing=[]))
        assert "failed" in trial.proposal(job, reply, forbidden)


def test_distinct_date_count_must_vary_outside_primary_populations() -> None:
    from trial.locker_score import select, sensitivity, sqlite_all

    assert sensitivity() == {"date": [(18047, "A03")], "id": []}
    assert [select(trial.rows(s))["A07"] for s in trial.SEEDS] == [84] * 3
    for s, lockers, different in zip(trial.EXTRA, (11, 57), (4, 43), strict=True):
        data = trial.rows(s)
        assert len({r[1] for r in data}) == lockers
        assert len({r[4] for r in data}) < len(data)
        expected = select(data)
        assert expected == sqlite_all(data)
        assert expected["A07"] == expected["A08"] == different
        assert all(expected[k] > 0 for k in ("A01", "A02", "A05", "A06", "A11", "A12"))


def test_all_arms_meet_the_evidence_requirements_on_both_releases() -> None:
    from trial.locker_score import replay

    scores = replay()
    assert len(scores) == 224
    for s in scores:
        if s["id"].startswith("U"):
            assert s["verdict"] == "correct_gap" and s["answers"] == [None] * 5
    assert len({(s["id"], s["order"], s["arm"], s["defined"]) for s in scores}) == 224


def test_a_diagnostic_miss_is_not_a_change_to_the_primary_score() -> None:
    from trial.locker_score import grade

    expected = [10, 20, 30, 40, 50]
    draft = {"sql": "SELECT"}
    answers = [[[x]] for x in expected]
    assert grade("A01", draft, answers, expected) == ("correct", "correct")
    assert grade("A01", draft, answers[:3] + [[[50]], [[50]]], expected) == ("correct", "wrong_number")
    assert grade("A01", draft, [[[True]]] + answers[1:], expected) == ("shape", "correct")
    assert grade("U02", dict(gap=["Scan.Duration"]), [None] * 5, []) == ("correct_gap", None)
    assert grade("U02", dict(gap=["Scan.Area"]), [None] * 5, []) == ("wrong_gap", None)
    with pytest.raises(ValueError):
        grade("U02", dict(gap=["Scan.Duration"]), [None] * 4 + [[[0]]], [])


def test_paired_results_preserve_both_ranking_gains_and_glossary_losses() -> None:
    from trial.locker_score import compare, replay

    scores = replay()
    for defined, native, langchain in [(False, 19, 23), (True, 14, 22)]:
        actual = {
            arm: sum(
                s["arm"] == arm and s["defined"] == defined and s["verdict"] == "correct" for s in scores
            )
            for arm in trial.ARMS
        }
        assert actual == dict(native=native, langchain=langchain, ranked=24, llamaindex=23)
        paired = compare(scores, ("native", defined), ("ranked", defined))
        assert not paired["lost"] and len(paired["gained"]) == 24 - native
    assert compare(scores, ("langchain", False), ("langchain", True)) == {
        "gained": [],
        "lost": ["forward A03"],
    }
    assert len(compare(scores, ("native", False), ("native", True))["lost"]) == 5
