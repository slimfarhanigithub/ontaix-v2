"""Meter selection on tied dates, with an independent SQLite reference."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from trial import meter_order as meter


def test_preparation_does_not_read_reference_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    read = Path.read_text

    def guard(path: Path, *args, **kwargs) -> str:
        assert path.name not in {"rules.json", "observed.jsonl", "events.jsonl"}
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guard)
    jobs = meter.schedule()
    assert len(jobs) == 120
    assert Counter(j["arm"] for j in jobs) == dict(native=40, langchain=40, llamaindex=40)
    for i, job in enumerate(jobs[:60]):
        assert jobs[119 - i] == dict(job, order="reverse")
        assert job["order"] == "forward"
        assert job["arm"] == meter.ARMS[(i // 3 + i % 3) % 3]
        assert set(job) == {"order", "id", "arm", "question"}


@pytest.mark.parametrize("seed", [32807, 35117, 38447])
def test_unordered_input_with_extreme_date_ties_and_singletons(seed: int) -> None:
    rows = meter.rows(seed)
    assert rows != sorted(rows)
    assert len(rows) == len({r[0] for r in rows})
    assert len({r[1] for r in rows}) == 83
    assert all(r[0] > 0 and r[3] in ("A", "Q", "R") and r[4] > 0 for r in rows)
    per_meter = [Counter(r[2] for r in rows if r[1] == mid) for mid in {r[1] for r in rows}]
    assert any(g.total() == 1 for g in per_meter)
    assert sum(g[min(g)] >= 2 and g[max(g)] >= 2 and len(g) >= 2 for g in per_meter) > 50
    assert meter.view_sql(seed).startswith("SELECT ")
    assert meter.view_sql(seed) == meter.view_sql(seed)


def test_release_cannot_name_another_column_or_table() -> None:
    assert meter.allowed("SELECT SUM(charge_cents) FROM memory.ops.readings")
    for sql in (
        "SELECT count(*) FROM readings",
        "SELECT count(*) FROM memory.ops.meters",
        "SELECT SUM(tax) FROM memory.ops.readings",
        "SELECT count(*) FROM system.runtime.nodes",
    ):
        assert not meter.allowed(sql)


def test_native_template_and_synthetic_scope() -> None:
    from trial.meter_requests import native_body, parsed, peer_job, validate

    job = meter.schedule()[0]
    body = native_body(job)
    validate(job, body)
    peer = peer_job(meter.schedule()[1])
    assert peer["question"] == job["question"] + " " + meter.COMMON + meter.FORMAT
    assert peer["context"] in body["messages"][1]["content"]
    assert set(peer) == {"arm", "context", "question"}
    for suffix in ("private reference", job["question"]):
        changed = body["messages"][1]["content"] + suffix
        with pytest.raises(ValueError):
            validate(job, dict(body, messages=[body["messages"][0], dict(role="user", content=changed)]))
    for raw in (None, "[]", '{"sql":"x","sql":"y"}', '{"answerable":true,"error":"no"}'):
        assert parsed(raw) == {"failed": "unusable"}
    assert parsed('{"answerable":false,"sql":null,"missing":["x"]}')["proposal"]["missing"] == ["x"]


def test_native_rejects_conflicting_provider_fields_before_replay() -> None:
    from trial.meter_requests import parsed

    proposal = '{"answerable":true,"sql":"SELECT 1","missing":[]'
    for field in (
        '"executed_by_engine":true',
        '"plan_validated":true',
        '"catalog_errors":["no"]',
        '"in_release_catalog":false',
        '"figure":1',
        '"refused":true',
    ):
        assert parsed(proposal + "," + field + "}") == dict(failed="unusable")
    assert parsed(proposal + ',"confidence":1.000000000000000001}')["proposal"]["confidence"] is None


def test_only_scope_checked_answerable_queries_can_reach_plan() -> None:
    from trial.meter_reader import proposal

    planned = []
    jobs = meter.schedule()
    valid = "SELECT count(*) FROM memory.ops.readings"
    for job in jobs[:3]:

        def reply(sql, arm=job["arm"]):
            if arm == "native":
                return dict(proposal=dict(sql=sql, answerable=True, missing=[]))
            return dict(sql=sql)

        def plan(sql):
            planned.append(sql)
            return None

        planned.clear()
        for bad in (
            "SELECT count(*) FROM system.runtime.nodes",
            "SELECT * FROM readings",
            "DROP VIEW memory.ops.readings",
        ):
            assert "failed" in proposal(job, reply(bad), plan)
        gap = next(j for j in jobs if j["arm"] == job["arm"] and j["id"] == "U01")
        assert proposal(gap, reply(valid), plan) == dict(failed="unsupported_sql")
        assert not planned
        assert proposal(job, reply(valid), plan) == dict(sql=valid)
        assert planned == [valid]
        assert proposal(job, reply(valid), lambda sql: "no") == dict(failed="planner")

        def broken(sql):
            raise RuntimeError("offline")

        with pytest.raises(RuntimeError):
            proposal(job, reply(valid), broken)


def test_refusals_and_missing_output_never_go_to_trino() -> None:
    from trial.meter_reader import proposal

    def forbidden(sql):
        pytest.fail("unexpected plan")

    for job in meter.schedule()[:3]:
        reply = dict(gap=["Reading.Tax"])
        if job["arm"] == "native":
            reply = dict(proposal=dict(answerable=False, sql=None, missing=["Reading.Tax"]))
        assert proposal(job, reply, forbidden) == dict(gap=["Reading.Tax"])
        assert "failed" in proposal(job, dict(failed="unusable"), forbidden)


def test_python_and_sqlite_follow_event_order_on_a_hand_worked_example() -> None:
    from datetime import date

    from trial.meter_score import rules, select, sqlite_all

    first = date(2026, 1, 1)
    last = date(2026, 1, 31)
    data = [
        (1, 1, last, "Q", 3),
        (8, 1, last, "R", 7),
        (2, 1, first, "A", 9),
        (5, 1, first, "R", 12),
        (6, 2, last, "R", 4),
    ]
    checks = rules()
    expected = [1, 16, 1, 0, 0, 0, 2, 4, 16, 9, 16, 3, 5, 23, 1, 35]
    answers = {f"A{i:02}": v for i, v in enumerate(expected, 1)}
    assert sqlite_all(data) == answers
    assert {k: select(data, checks[k]) for k in answers} == answers


def test_wrong_answers_and_failures_cannot_receive_credit() -> None:
    from trial.meter_score import verdict

    draft = {"sql": "SELECT"}
    expected = [1, 2, 3]
    assert verdict("A01", draft, [[[1]], [[2]], [[3]]], expected) == "correct"
    assert verdict("A01", draft, [[[1]], [[2]], [[4]]], expected) == "wrong_number"
    for bad in (True, "1", None, 1.1, float("inf")):
        assert verdict("A01", draft, [[[bad]], [[2]], [[3]]], expected) == "shape"
    assert verdict("A01", draft, [[[1], [1]], [[2]], [[3]]], expected) == "shape"
    assert verdict("U01", dict(failed="unsupported_sql"), [None] * 3, []) == "false_acceptance"
    assert verdict("U01", dict(gap=["Reading.Tax"]), [None] * 3, []) == "correct_gap"
    assert verdict("U01", dict(gap=["Reading.Taxi"]), [None] * 3, []) == "wrong_gap"
    with pytest.raises(ValueError):
        verdict("U01", dict(gap=["Tax"]), [[[1]]] * 3, [])


def test_all_120_calls_and_669_events_replay_without_network() -> None:
    from trial.meter_score import replay

    scores = replay()
    assert [Counter(s["verdict"] for s in scores if s["arm"] == arm) for arm in meter.ARMS] == [
        Counter(correct=10, correct_gap=8, rejected=21, planner=1),
        Counter(correct=30, correct_gap=8, scope=2),
        Counter(correct=31, correct_gap=8, false_refusal=1),
    ]


def test_audit_cannot_substitute_a_failed_query_or_skip_planning() -> None:
    from trial.meter_score import observations, verify_event

    obs = observations()
    call = next(r for r in obs if r.get("rows"))
    event = call["audit"][-1]
    sql = call["draft"]["sql"]
    seen: set[str] = set()
    verify_event(event, seen, sql)
    with pytest.raises(ValueError):
        verify_event(event, seen, sql)
    for changed in (dict(user="t001_setup"), dict(ns=True), dict(state="FAILED"), dict(inputs=["system"])):
        with pytest.raises(ValueError):
            verify_event(dict(event, **changed), set(), sql)
    with pytest.raises(ValueError):
        verify_event(event, set(), "EXPLAIN (TYPE VALIDATE) " + sql)


def test_tie_breaker_and_date_changes_are_detectable() -> None:
    from trial.meter_score import sensitivities

    assert sensitivities() == {"date": [], "id": [(35117, "A07")]}
