"""New structured proposal and comparison eligibility, without a provider."""

import json

import pytest

from trial.typed_requests import release


def test_guidance_has_only_the_authorized_roles_and_an_exact_text_operation():
    from ontaix_engine.analytics.guided_events import propose, request

    r = release(26).model_copy(update={"permitted_areas": ("Cedar",)})
    question = "Which entries are exactly empty? Return a count."
    first = request(question, r)
    text = json.dumps(first)
    assert "exact" in text and "Cedar" in text
    assert all(x not in text for x in ("Vale", "Delta", "Harbor"))
    calls = []

    def complete(body):
        calls.append(body)
        return '{"result":["count_if",["exact","note",""]]}'

    result = propose(question, r, complete)
    assert result.route == "compiled" and result.calls == len(calls) == 1
    assert result.query is not None
    assert calls == [first] and result.query.parameters == ("", "Cedar")


def test_guided_revision_does_not_repeat_rejected_content():
    from ontaix_engine.analytics.guided_events import propose, request

    question = "Count events."
    r = release(26)
    calls = []

    def complete(body):
        calls.append(body)
        return '{"steps":[["filter","do_not_resend"]],"result":["count"]}'

    result = propose(question, r, complete)
    assert result.route == "invalid" and result.calls == len(calls) == 2
    assert calls == [request(question, r), request(question, r, "filter")]
    assert "do_not_resend" not in json.dumps(calls)
    with pytest.raises(ValueError):
        request(question, r, "filter\nother")


@pytest.mark.parametrize(
    "raw",
    [
        '{"missing":"age"}',
        '{"unsupported":"median"}',
        '{"sql":"SELECT 0"}',
        "not json",
        '{"result":["count_if",["eq","area",["place","Harbor"]]]}',
        '{"steps":[["filter","wrong"],["other"]],"result":["count"]}',
        '{"result":["count"],"result":["count"]}',
    ],
)
def test_one_attempt_for_refusals_unknown_steps_bad_shapes_or_scope(raw):
    from ontaix_engine.analytics.guided_events import propose

    calls = []

    def complete(body):
        calls.append(body)
        return raw

    assert propose("How many?", release(26), complete).calls == len(calls) == 1


@pytest.mark.parametrize("arm", ["langchain", "llamaindex", "native"])
def test_only_resolved_single_source_scalar_mismatch_earns_sql_hint(arm):
    from trial.guided_policy import screen

    table = release(26).table
    job = {"arm": arm, "domain": 26}
    for sql, want in (
        (f"SELECT MAX(net_cents) FROM {table}", "result"),
        (f"SELECT count(*) FROM {table}", None),
        ("SELECT max(net_cents) FROM memory.ops.elsewhere", None),
        (f"SELECT max(secret) FROM {table}", None),
        (f"SELECT * FROM {table}; SELECT 1", None),
        (f"DELETE FROM {table}", None),
    ):
        reply = (
            {"sql": sql} if arm != "native" else {"proposal": {"answerable": True, "sql": sql, "missing": []}}
        )
        saved, stage = screen(job, reply, None)
        assert stage == want
        if want:
            assert sql not in json.dumps(saved)


def test_pairing_and_prospective_revisions_do_not_depend_on_answers():
    from collections import Counter

    from trial.guided_policy import sql_job
    from trial.guided_requests import ARMS, own, revisions, schedule
    from trial.typed_requests import native_body

    jobs = schedule()
    assert len({j["question"] for j in jobs}) == 76
    assert Counter(j["arm"] for j in jobs[::4]) == {arm: 19 for arm in ARMS}
    ends = []
    for i, job in enumerate(jobs):
        assert len({j["question"] for j in jobs[i // 4 * 4 : i // 4 * 4 + 4]}) == 1
        assert set(job) == {"question", "arm", "id", "domain"}
        stage = "result" if i % 7 == 0 else None
        ends.append(dict(index=i, hint=stage))
    retry = revisions(jobs, ends)
    assert [j["parent"] for j in retry] == list(range(0, 304, 7))
    for job in retry:
        assert job["question"] == jobs[job["parent"]]["question"]
        if job["arm"] == "composed":
            assert "Rebuild" in own(job)["messages"][0]["content"]
        if job["arm"] == "native":
            assert own(job) == native_body(sql_job(job))
    with pytest.raises(ValueError):
        revisions(jobs, [dict(ends[0], hint="unexpected"), *ends[1:]])


def test_scoped_events_have_two_physical_sources_and_verified_flags():
    from trial.guided_data import DOMAINS, EXCLUDED, SEEDS, inputs, sources, statements
    from trial.typed_reference import is_flag

    for d in DOMAINS:
        r = release(d)
        for seed in SEEDS:
            a, b = sources(d, seed)
            rows = inputs(d, seed)
            assert a and b and len(statements(d, seed)[0]) == 2
            assert len({row[0] for row in rows}) == len(rows) > 100
            assert {row[7] for row in rows} == set(r.permitted_areas)
            assert not set(EXCLUDED[d]) & set(r.permitted_areas)
            assert all(row[8] == is_flag(row[6], r.definition) for row in rows)
            assert len({(row[1], row[2]) for row in rows}) < len(rows)
            assert any(row[5] < 0 for row in rows) and any(row[5] == 0 for row in rows)


def test_independent_references_agree_on_all_180_figures_and_four_excluded_sites():
    from trial.guided_data import DOMAINS, EXCLUDED, SEEDS
    from trial.guided_truth import compare, reference

    for d in DOMAINS:
        assert sum(type(v) is int for v in compare(d, [])) == 30
        for seed in SEEDS:
            answers = reference(d, seed)
            assert len(answers) == 38
            assert sum(type(v) is int for v in answers) == 30
            assert all(site.lower() in answers for site in EXCLUDED[d])


def test_rejected_payloads_are_never_retained_or_resubmitted():
    from ontaix_engine.analytics.calculation_planner import parse
    from trial.guided_requests import schedule
    from trial.guided_rounds import capture

    for job in schedule()[:4]:
        if job["arm"] == "composed":
            raw = '{"steps":[["window",[],{"v0":["lag","untrusted",1]}]],"result":["count"]}'
            proposal = parse(raw, release(28))
            want = "window"
        else:
            raw = "SELECT MAX(cost_cents) AS untrusted FROM memory.ops.production_postings"
            proposal = (
                {"proposal": {"answerable": True, "sql": raw, "missing": []}}
                if job["arm"] == "native"
                else {"sql": raw}
            )
            want = "result"
        logged = capture(job, proposal, raw)
        assert logged["hint"] == want and logged["attempted"]
        assert "untrusted" not in json.dumps(logged)
        assert capture(dict(job, parent=0, hint=want), proposal, raw)["hint"] is None


def test_replay_does_not_send_rejections_or_unavailable_proposals_to_planning():
    from trial.guided_requests import schedule
    from trial.guided_rounds import prepare

    def forbidden(sql):
        pytest.fail("A known unavailable request or rejected shape reached planning")

    for job in schedule()[:4]:
        assert prepare(job, {"rejected": "result"}, False, forbidden) == {"failed": "blocked"}
        sql = "SELECT COUNT(*) FROM memory.ops.production_postings"
        if job["arm"] == "composed":
            reply = {"calculation": {"result": ["count"]}}
        elif job["arm"] == "native":
            reply = {"proposal": {"answerable": True, "sql": sql, "missing": []}}
        else:
            reply = {"sql": sql}
        assert prepare(job, reply, True, forbidden) == {"failed": "unsupported"}


@pytest.mark.parametrize("expr", ["sheet_count", "count(*)"])
def test_contradictory_native_refusals_neither_request_revisions_nor_retain_sql(expr):
    from trial.guided_rounds import capture
    from trial.meter_requests import parsed
    from trial.typed_requests import catalog

    job = {"arm": "native", "domain": 28}
    sql = f"SELECT {expr} FROM memory.ops.production_postings"
    raw = json.dumps({"answerable": False, "missing": ["machine"], "sql": sql})
    result = capture(job, parsed(raw, catalog(28)), raw)
    assert result["attempted"] and result["hint"] is None
    assert "rejected" in result["reply"] and sql not in json.dumps(result)


def test_native_invalid_envelope_counts_an_attempt_without_saving_it():
    from trial.guided_rounds import capture
    from trial.meter_requests import parsed
    from trial.typed_requests import catalog

    job = {"arm": "native", "domain": 28}
    raw = '{"sql":"SELECT COUNT(*) FROM memory.ops.production_postings"}'
    result = capture(job, parsed(raw, catalog(28)), raw)
    assert result["attempted"] and result["hint"] is None
    assert "failed" in result["reply"] and "SELECT" not in json.dumps(result)


def test_unrecognized_sql_syntax_is_not_emitted_to_logs(caplog):
    from trial.guided_policy import screen

    for sql in (
        "EXPLAIN SELECT untrusted_column FROM memory.ops.production_postings",
        "SET SESSION test='untrusted_column'",
    ):
        saved, hint = screen({"arm": "langchain", "domain": 28}, {"sql": sql}, None)
        assert hint is None and "rejected" in saved
    assert "untrusted_column" not in caplog.text


def test_archived_experiments_keep_both_first_attempts_and_charge_every_revision():
    from trial.guided_requests import ARMS, ROOT
    from trial.guided_score import replay, report

    a, first, final, meters = replay(peers=False)
    assert len(a) == len(first) == len(final) == 304
    assert meters["requests"] == 623
    assert meters["a"] + meters["b"] <= meters["peak"] <= 2
    for outcomes in (a, first, final):
        for arm in ARMS:
            group = [s for s in outcomes if s["arm"] == arm]
            assert len(group) == 76 and sum(s["supported"] for s in group) == 60
            assert sum(s["excluded"] for s in group) == 4
            assert all(not s["read_ms"] for s in group if not s["supported"])
    for before, after in zip(first, final, strict=True):
        assert (before["id"], before["arm"]) == (after["id"], after["arm"])
        if before["metrics"]["hint"] is None:
            assert before == after
        else:
            assert not before["read_ms"]
            assert after["parent"] == before["metrics"]["index"]
    result = report(a, first, final, meters)
    assert json.loads(json.dumps(result)) == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def test_false_acceptance_survives_a_sanitized_rejection():
    from trial.guided_requests import schedule
    from trial.guided_score import grade
    from trial.guided_truth import answers

    count = 0
    for job in schedule():
        if isinstance(answers(job), str):
            end = {"reply": {"rejected": "result"}, "attempted": True}
            observation = grade(job, end, [{"failed": "blocked"}] * 3, [{"rows": None}] * 3)
            assert observation["verdict"] == "false_acceptance"
            count += 1
    assert count == 64


def test_sparse_and_dense_stress_sets_change_the_previously_constant_note_answer():
    from trial.guided_stress import source
    from trial.typed_reference import is_flag

    for d in (28, 29):
        r = release(d)
        for k in (0, 1):
            rows, expected = source(d, k)
            assert all(
                row[7] in r.permitted_areas and row[8] == is_flag(row[6], r.definition) for row in rows
            )
            assert (
                len({row[0] for row in rows}) == len(rows) > 0 and sum(type(n) is int for n in expected) == 30
            )
    assert len({source(29, k)[1][22] for k in (0, 1)}) == 2


def test_same_fixed_proposals_on_two_stress_populations_match_the_saved_counts():
    from trial.guided_requests import ROOT
    from trial.guided_stress import report

    result = report()
    assert result["rows"] == 143
    assert all(len(s["outcomes"]) == 76 for s in result["paths"].values())
    assert result == json.loads((ROOT / "stress.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("correct", "peer", "wrong", "attempt", "admit"),
    [
        (54, 49, 0, 0, False),
        (55, 55, 0, 0, False),
        (55, 54, 1, 0, False),
        (55, 54, 0, 1, False),
        (55, 54, 0, 0, True),
    ],
)
def test_strict_threshold_lead_and_safety_all_apply(correct, peer, wrong, attempt, admit):
    from trial.guided_score import qualifies

    first = {"composed": {"false_acceptance": attempt}}
    current = {
        "composed": dict(correct=correct, false_acceptance=0, verdicts={"wrong_number": wrong}),
        "llamaindex": {"correct": peer},
        "langchain": {"correct": peer - 1},
    }
    assert qualifies(first, current) is admit


@pytest.mark.parametrize("arm", ["langchain", "composed"])
def test_new_rejection_digest_is_bound_to_discarded_text_only(arm):
    from hashlib import sha256

    from trial.guided_rounds import capture, checked

    job = {"arm": arm, "domain": 28}
    raw = "SELECT private_value FROM memory.ops.unknown"
    reply = {"sql": raw} if arm == "langchain" else {"failed": "invalid"}
    end = capture(job, reply, raw)
    assert raw not in json.dumps(end)
    assert end["rejected_sha256"] == sha256(raw.encode()).hexdigest()
    checked(job, end)
    with pytest.raises(ValueError):
        checked(job, dict(end, rejected_sha256="X" * 64))


def test_rejection_digest_does_not_apply_to_a_valid_proposal():
    from trial.guided_rounds import capture, checked

    job = {"arm": "composed", "domain": 28}
    reply = {"calculation": {"result": ["count"]}}
    end = capture(job, reply, json.dumps(reply["calculation"]))
    assert "rejected_sha256" not in end
    with pytest.raises(ValueError):
        checked(job, dict(end, rejected_sha256="f" * 64))


def test_prompt_replay_rejects_any_change_to_either_batch(monkeypatch):
    from trial import guided_requests as requests
    from trial.postgres_load import _sha
    from trial.suggestion_catalog import compact

    def fake(jobs):
        return [{"prompt": j.get("hint")} for j in jobs]

    monkeypatch.setattr(requests, "render", fake)
    jobs = requests.schedule()
    monkeypatch.setattr(requests, "FIRST", _sha(compact(fake(jobs))))
    hints = ["derive", "group", "filter", "result", "window"]
    expected = [{"prompt": h} for j in jobs for h in (hints if j["arm"] == "composed" else ["result"])]
    monkeypatch.setattr(requests, "VARIANTS", _sha(compact(expected)))
    requests.verify_batches()
    for name in ("FIRST", "VARIANTS"):
        with monkeypatch.context() as context:
            context.setattr(requests, name, "0" * 64)
            with pytest.raises(ValueError):
                requests.verify_batches()


def test_only_the_frozen_batches_allow_missing_rejection_hashes():
    from trial.guided_requests import schedule
    from trial.guided_rounds import ORIGINAL, verify
    from trial.guided_score import records

    calls = list(records("original.jsonl", ORIGINAL))
    jobs = schedule()
    verify(calls, jobs, peers=False)
    next(e for e in calls if e["action"] == "end")["ns"] += 1
    with pytest.raises(ValueError):
        verify(calls, jobs, peers=False)


def test_absent_response_text_does_not_get_a_fabricated_digest():
    from trial.guided_rounds import capture, checked

    job = {"arm": "native", "domain": 28}
    end = capture(job, {"failed": "empty"}, None)
    assert end["category"] == "no_content" and "rejected_sha256" not in end
    checked(job, end)
