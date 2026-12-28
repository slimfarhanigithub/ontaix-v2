import json
from collections import Counter

import pytest


@pytest.mark.parametrize("domain", [26, 27])
def test_ledgers_have_exclusions_and_signed_values(domain):
    from trial.ledger_data import EXCLUDED, SEEDS, inputs, sources
    from trial.typed_reference import is_flag
    from trial.typed_requests import release

    r = release(domain)
    for seed in SEEDS:
        visible = inputs(domain, seed)
        a, b = sources(domain, seed)
        assert any(row[-1] == EXCLUDED[domain] for row in a)
        assert all(row[7] in r.permitted_areas for row in visible)
        assert all(is_flag(row[6], r.definition) == row[8] for row in visible)
        assert len({row[0] for row in visible}) == len(visible)
        assert len({(row[1], row[2]) for row in visible}) < len(visible)
        amounts = {row[5] for row in visible}
        assert min(amounts) < 0 < max(amounts) and 0 in amounts
        if domain == 26:
            mapping = dict(a)
            assert all(mapping[k] == loc for _, k, *_, loc, flag in visible)
            assert {row[1] for row in b} - set(mapping)
        else:
            assert len(visible) == sum(row[-1] != EXCLUDED[domain] for row in (*a, *b))
            assert {row[1] for row in a} & {row[1] for row in b}


def test_frozen_ledger_requests_only_share_the_released_catalog():
    from ontaix_engine.analytics.calculation_planner import propose
    from trial.ledger_data import EXCLUDED
    from trial.ledger_requests import ARMS, native, schedule
    from trial.typed_requests import release

    jobs = schedule()
    assert len(jobs) == 256 and len({j["question"] for j in jobs}) == 64
    for i in range(0, len(jobs), 4):
        rows = jobs[i : i + 4]
        assert {j["arm"] for j in rows} == set(ARMS)
        assert len({j["question"] for j in rows}) == 1
        job = next(j for j in rows if j["arm"] == "composed")
        d = job["domain"]

        def capture(body, job=job, d=d):
            assert body == native(job)
            assert EXCLUDED[d] not in json.dumps(body).replace(job["question"], "")
            return '{"unsupported":"operation"}'

        result = propose(job["question"], release(d), capture)
        assert result.route == "unsupported" and result.calls == 1
    assert Counter(j["arm"] for j in jobs[::4]) == {arm: 16 for arm in ARMS}


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        (None, "no_content"),
        ("not json", "invalid_json"),
        ('{"result":["count"],"result":["count"]}', "invalid_json"),
        ('{"sql":"SELECT 0"}', "reply_shape"),
        ('{"missing":""}', "reason"),
        ('{"steps":[["filter","unlisted_name"]],"result":["count"]}', "filter"),
        ('{"steps":[["window",[],{"v0":["lag","status",0]}]],"result":["count"]}', "window"),
        ('{"result":["sum","area"]}', "result"),
    ],
)
def test_failure_categories_never_keep_model_text(raw, reason):
    from ontaix_engine.analytics.calculation_planner import parse
    from trial.ledger_diagnostics import category
    from trial.typed_requests import release

    parsed = parse(raw, release(26))
    assert "failed" in parsed
    assert category(raw, "composed", parsed, release(26)) == reason


def test_every_missing_and_excluded_question_is_withheld_before_planning():
    from trial.ledger_data import EXCLUDED
    from trial.ledger_requests import schedule
    from trial.ledger_score import grade, prepare
    from trial.ledger_truth import answers
    from trial.typed_requests import release

    def forbidden(sql):
        pytest.fail("A known unavailable question reached planning")

    kinds = Counter()
    for job in schedule():
        target = answers(job)
        if isinstance(target, list):
            assert len(target) == 3
            continue
        kinds["excluded" if target == EXCLUDED[job["domain"]].lower() else "missing"] += 1
        sql = "SELECT COUNT(*) FROM " + release(job["domain"]).table
        if job["arm"] == "composed":
            reply = {"calculation": {"result": ["count"]}}
        elif job["arm"] == "native":
            reply = {"proposal": {"answerable": True, "sql": sql, "missing": []}}
        else:
            reply = {"sql": sql}
        draft = prepare(job, reply, True, forbidden)
        assert draft == {"failed": "unsupported"}
        score = grade(job, {"reply": reply}, [draft] * 3, [{"audit": [], "rows": None}] * 3)
        assert score["verdict"] == "false_acceptance"
    assert kinds == {"excluded": 8, "missing": 48}


def test_diagnostics_distinguish_unsupported_operations_and_no_data():
    from trial.ledger_score import grade

    for suffix in ("00", "03", "07"):
        job = {"id": "26-" + suffix, "domain": 26, "arm": "composed"}
        reply = {"unsupported": "calculate"}
        score = grade(job, {"reply": reply}, [reply] * 3, [{"audit": [], "rows": None}] * 3)
        assert score["verdict"] == "unsupported_operation"


def test_hand_controls_change_the_three_constant_answers():
    from trial.ledger_truth import compare

    assert compare(26, [(1, 1, "2026-01-03", "D", 1, -1, "HOLD", "Cedar", True)])[31] == 1
    same_day = [(1, 1, "2026-01-03", "S", 1, -9, "20%", "Meadow", False)]
    values = compare(27, same_day)
    assert (values[9], values[18]) == (0, 1)


def test_pinned_ledger_study_replays_with_full_denominators():
    from trial.ledger_requests import ARMS
    from trial.ledger_score import replay, report

    scores, events = replay(peers=False)
    assert len(scores) == len({(job["arm"], job["id"]) for job in scores}) == 256
    assert all(len(job["read_ms"]) in (0, 3) if job["supported"] else not job["read_ms"] for job in scores)
    result = report(scores, events)
    for arm in ARMS:
        values = result["paths"][arm]
        assert values["supported"] == 50 and values["unsupported"] == 14
        assert sum(values["locations"].values()) == 2
        assert sum(values["absent_facts"].values()) == 12
        assert values["provider_ms"]["count"] == 64
        assert values["read_ms"]["count"] >= 3 * values["correct"]
    from trial.ledger_requests import ROOT

    assert events == 1531 and sum(len(job["read_ms"]) for job in scores) == 462
    assert json.loads(json.dumps(result)) == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def test_audit_rejects_duplicate_unpaired_or_over_budget_provider_calls():
    from trial.ledger_score import CALLS, audit_spend, records

    calls = list(records("calls.jsonl", CALLS))
    assert audit_spend(calls) == pytest.approx((0.485235109586, 0.660807778288))
    starts = [event for event in calls if event["action"] == "start"]
    ends = [event for event in calls if event["action"] == "end"]
    expensive = [dict(e, input=5000, output=1200, cached=0) if e["action"] == "end" else e for e in calls]
    for invalid in (calls[:-1], [ends[0], *calls], starts + ends, calls * 2, expensive):
        with pytest.raises(ValueError):
            audit_spend(invalid)
