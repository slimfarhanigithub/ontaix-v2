"""Audit supplement membership and ensure unavailable facts are always withheld."""

import pytest

from trial.portable_replay import additional, confirmed, positions, replay_extra
from trial.portable_study import registered, verified_targets
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def _records():
    _, _, pins, jobs = registered()
    records = []
    for j, pin in zip(jobs, pins["order"], strict=True):
        base = {k: j[k] for k in ("arm", "domain", "repeat", "index")}
        records.append(
            dict(
                base,
                job=_sha(compact(j)),
                request=pin,
                elapsed_ns=1,
                kind="blocked",
                attempted=False,
                sql=None,
                missing=[],
                digest=pin,
                text_sha=pin,
                error=None,
                guard_ns=1,
                finish="stop",
                tokens=[3, 7],
            )
        )
    return jobs, records


def test_identical_sql_cannot_swap_positions_between_arms():
    _, rows = _records()
    for r in rows[:2]:
        r.update(kind="sql", sql="SELECT COUNT(*) FROM memory.ops.portable_51_dye_treatments")
    trace = [
        dict(rows=[[0]], domain=51, seed=COUNTER, job=r["job"], position=i) for i, r in enumerate(rows[:2])
    ]
    positions(rows, trace, True)
    with pytest.raises(ValueError):
        positions(rows, trace[::-1], True)


def test_all_eligible_first_numerical_answers_are_challenged_once():
    from ontaix_engine.analytics.related import RelatedRelease
    from trial.portable_fixtures import binding

    jobs, rows = _records()
    for r in rows:
        binding_item = binding(r["domain"])
        event = binding_item.detail if isinstance(binding_item, RelatedRelease) else binding_item
        if r["index"] not in (0, 2, 4):
            continue
        sql = f"SELECT COUNT(*) FROM {event.table}"
        r.update(kind="sql", sql=sql, attempted=True, draft_sha=_sha(sql), rewritten=False)
        if r["arm"] == "native":
            r["operation"] = "rows"
    calls = []

    def execute(domain, seed, sql):
        calls.append((domain, seed))
        return [[0]], 10, None

    _, extra = verified_targets()
    result = additional(jobs, rows, extra, execute)
    assert len(result) == len(calls) == 30
    assert {row["index"] for row in result} == {0, 2}
    assert all(row["status"] == "wrong_number" and row["seed"] == COUNTER for row in result)
    assert len({(row["domain"], row["index"], row["arm"]) for row in result}) == 30
    assert all(s == COUNTER for _, s in calls)
    with pytest.raises(ValueError):
        additional(jobs, rows, extra | {(51, 0, COUNTER): (3, 4)}, execute)
    assert len(calls) == 30


def test_a_complete_decision_lock_catches_an_edited_rewrite_flag():
    jobs, rows = _records()
    r = rows[0]
    sql = "SELECT COUNT(*) FROM memory.ops.portable_51_dye_treatments"
    r.update(kind="sql", sql=sql, attempted=True, operation="rows", draft_sha=_sha(sql), rewritten=False)
    confirmed(jobs, rows)
    for field in [dict(rewritten=True), dict(draft_sha=""), dict(operation="unknown")]:
        with pytest.raises(ValueError):
            confirmed(jobs, [dict(r, **field), *rows[1:]])


def test_extra_audit_rejects_an_orphan_event_when_no_answer_was_eligible():
    jobs, rows = _records()
    _, extra = verified_targets()
    result = replay_extra(jobs, rows, extra, [], [])
    assert result == dict(cells=[], events=0, populations=0, actual_reads=0)
    with pytest.raises(ValueError):
        replay_extra(jobs, rows, extra, [], [{}])


def test_the_complete_chain_preserves_zero_credit_and_all_false_acceptances():
    from trial.portable_replay import audit

    primary, extra = audit()
    assert len(primary["cases"]) == 90
    assert (primary["events"], extra["events"]) == (737, 88)
    assert (primary["actual_reads"], extra["actual_reads"]) == (96, 12)
    assert (primary["populations"], extra["populations"]) == (24, 3)
    expected = dict(native=0, langchain=3, llamaindex=4, haystack=4, pydantic_ai=4)
    for arm, values in primary["arms"].items():
        assert values["correct"] == expected[arm]
        assert values["repeat_text"] == values["repeat_status_and_values"] == 3
        assert values["correct_twice"] == values["unresolved_timeouts"] == 0
        assert values["first_status"]["false_acceptance"] == (1 if arm == "langchain" else 2)
        assert values["wrong_cells"] == (4 if arm in {"haystack", "pydantic_ai"} else 0)
        if arm != "native":
            assert primary["pairs"][arm] == dict(
                native_only=0, peer_only=expected[arm], both=0, neither=15 - expected[arm]
            )
    assert primary["arms"]["native"]["actual_reads"] == 0
    assert all(not c["populations"] for c in primary["cases"] if c["index"] == 4)
    assert (
        sum(c["kind"] == "invalid" for c in primary["cases"] if c["arm"] == "native" and not c["repeat"])
        == 14
    )
    assert sum(v["admitted_on_missing"] for v in primary["arms"].values()) == 5
    first = {
        i
        for i, c in enumerate(primary["cases"])
        if not c["repeat"] and c["index"] != 4 and c["kind"] == "sql"
    }
    assert len(first) == len(extra["cells"]) == 16
    assert {c["position"] for c in extra["cells"]} == first
    assert sum(c["status"] == "correct" for c in extra["cells"]) == 6
    assert sum(c["status"] == "plan" for c in extra["cells"]) == 4
    failed = [c for c in extra["cells"] if c["status"] == "wrong_number"]
    assert sorted((c["expected"], c["observed"]) for c in failed) == [(2, 0)] * 2 + [(550, 631)] * 4
