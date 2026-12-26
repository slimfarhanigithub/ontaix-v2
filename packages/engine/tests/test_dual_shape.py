"""Blind comparison safeguards without a provider or execution of proposed SQL."""

import json

import pytest


def test_two_shapes_keep_their_approved_visibility_and_prompt_facts():
    from trial.shape_data import SEEDS, fixture
    from trial.shape_requests import DOMAINS, freeze, hints, own, validate

    freeze()
    for d in DOMAINS:
        for seed in SEEDS:
            visible, steps = fixture(d, seed)
            assert all(visible) and len(visible) == len(steps) == d - 29
            details = visible[-1]
            if d == 31:
                parents = visible[0]
                assert {r[1] for r in details} < {p[0] for p in parents}
                assert not any(p[3] == "Coast" for p in parents)
            assert all(row[7] not in ("Quartz", "Onyx", "Tin") for row in details)
        for arm in ("composed", "native"):
            job = dict(arm=arm, domain=d, question="Count all entries.")
            for j in [job, *[dict(job, hint=h) for h in hints(job)]]:
                body = own(j)
                validate(j, body)
                assert all(
                    x not in json.dumps(body) for x in ("Quartz", "Onyx", "Coast", "Tin", "scoped-detail")
                )


@pytest.mark.parametrize("arm", ["langchain", "llamaindex", "native"])
def test_only_scoped_resolved_non_scalar_sql_gets_one_hint(arm):
    from trial.meter_requests import parsed
    from trial.shape_policy import capture
    from trial.shape_requests import catalog

    def send(sql, **extra):
        obj = {"answerable": True, "sql": sql, "missing": []}
        raw = json.dumps(obj) if arm == "native" else sql
        reply = parsed(raw, catalog(31)) if arm == "native" else {"sql": sql}
        return capture(dict(domain=31, arm=arm, **extra), reply, raw)

    sql = "SELECT repair_id FROM memory.ops.restorations"
    assert send(sql)["hint"] == "result"
    assert send(sql, parent=0, hint="result")["hint"] is None
    for bad in [
        "SELECT SUM(charge_cents) FROM memory.ops.input_620",
        "SELECT sum(a.allowance_cents) FROM memory.ops.restorations a JOIN memory.ops.tasks b "
        "ON a.repair_id=b.task_id",
        "SELECT repair_id FROM restorations",
        "DELETE FROM memory.ops.restorations",
    ]:
        result = send(bad)
        assert result["hint"] is None and "rejected" in result["reply"]
        assert bad not in json.dumps(result) and len(result["rejected_sha256"]) == 64


def test_candidate_rejections_are_hashed_and_only_structure_can_trigger_revisions():
    from hashlib import sha256

    from trial.shape_policy import capture, parse
    from trial.shape_requests import release

    job = dict(arm="composed", domain=31)
    for result, hint in [
        (["sum", "unrecognized"], "structure"),
        (["count_if", ["eq", "region", ["zone", "Coast"]]], None),
    ]:
        raw = json.dumps(dict(grain="parent", result=result))
        saved = capture(job, parse(raw, release(31)), raw)
        assert saved["hint"] == hint and saved["rejected_sha256"] == sha256(raw.encode()).hexdigest()
        assert raw not in json.dumps(saved) and saved["attempted"]
        assert capture(dict(job, parent=4), parse(raw, release(31)), raw)["hint"] is None


def test_hidden_cases_cannot_reach_the_planner_even_with_a_proposal():
    from trial.shape_policy import prepare

    for arm, reply in (
        ("composed", {"calculation": {"grain": "parent", "result": ["count"]}}),
        ("langchain", {"sql": "SELECT COUNT(*) FROM memory.ops.restorations"}),
        ("llamaindex", {"sql": "SELECT COUNT(*) FROM memory.ops.restorations"}),
        (
            "native",
            {
                "proposal": {
                    "answerable": True,
                    "sql": "SELECT COUNT(*) FROM memory.ops.restorations",
                    "missing": [],
                }
            },
        ),
    ):
        result = prepare(
            dict(arm=arm, domain=31, question="Count all parents."),
            dict(reply=reply),
            True,
            lambda _: pytest.fail("Unexpected plan"),
        )
        assert result == {"failed": "unsupported"}


def test_contradictory_native_attempts_get_no_correction_or_raw_text():
    from trial.meter_requests import parsed
    from trial.shape_policy import capture
    from trial.shape_requests import catalog

    raw = json.dumps(dict(answerable=False, sql="SELECT repair_id FROM memory.ops.tasks", missing=["value"]))
    rec = capture(dict(arm="native", domain=31), parsed(raw, catalog(31)), raw)
    assert rec["attempted"] and rec["hint"] is None and "SELECT" not in json.dumps(rec)


@pytest.mark.parametrize("arm", ["langchain", "llamaindex", "native"])
def test_empty_drafts_and_missing_sql_are_hashed_without_a_revision(arm):
    from trial.shape_policy import capture

    for sql in ("", "  ", None):
        reply = (
            {"proposal": {"answerable": True, "sql": sql, "missing": []}} if arm == "native" else {"sql": sql}
        )
        rec = capture(dict(arm=arm, domain=31), reply, json.dumps(reply))
        assert "failed" in rec["reply"] and rec["hint"] is None and len(rec["rejected_sha256"]) == 64
        assert not rec["attempted"]
        from trial.shape_rounds import checked

        with pytest.raises(ValueError):
            checked(
                dict(arm=arm, domain=31), dict(reply=reply, hint=None, attempted=bool(sql), no_content=False)
            )
    if arm == "native":
        reply = {"proposal": {"answerable": False, "sql": None, "missing": ["color"]}}
        rec = capture(dict(arm=arm, domain=31), reply, json.dumps(reply))
        assert rec["reply"] == reply and "rejected_sha256" not in rec


def test_setup_chunks_stay_small_enough_to_audit_without_changing_visible_rows():
    from trial.shape_data import SEEDS, fixture

    for d in (30, 31):
        for seed in SEEDS:
            _, commands = fixture(d, seed)
            assert all(len(q.encode()) < 90000 for parts in commands for q, _ in parts)


def test_all_references_match_without_dropping_constant_questions():
    from trial.shape_requests import schedule
    from trial.shape_truth import answers

    jobs = schedule()[::4]
    assert len(jobs) == 80
    numeric = {job["id"]: answers(job) for job in jobs if type(answers(job)[0]) is int}
    assert len(numeric) == 64 and all(len(values) == 4 for values in numeric.values())
    assert {k for k, v in numeric.items() if len(set(v)) == 1} == {"31-11", "31-12"}


def test_wrong_fourth_population_and_partial_results_are_never_correct():
    from trial.meter_score import verdict

    actual = [[[i]] for i in range(4)]
    expected = [0, 1, 2, 3]
    assert verdict("30-00", {"sql": "x"}, actual, expected, populations=4) == "correct"
    actual[-1] = [[4]]
    assert verdict("30-00", {"sql": "x"}, actual, expected, populations=4) == "wrong_number"
    with pytest.raises(ValueError):
        verdict("30-00", {"sql": "x"}, actual[:3], expected, populations=4)


def test_decision_is_strict_and_rejects_an_initial_false_acceptance():
    from trial.shape_score import qualifies

    clean = dict(correct=58, misses={}, false_acceptance=0)
    first = {"composed": clean}
    final = dict(first, langchain={"correct": 57}, llamaindex={"correct": 57})
    assert qualifies(first, final)
    assert not qualifies(
        first,
        dict(final, composed=dict(clean, correct=57), langchain={"correct": 54}, llamaindex={"correct": 52}),
    )
    assert not qualifies(first, dict(final, llamaindex={"correct": 58}))
    assert not qualifies(first, dict(final, composed=dict(clean, misses={"30-01": 1})))
    assert not qualifies({"composed": dict(clean, false_acceptance=1)}, final)


def test_closed_study_preserves_first_attempts_all_observations_and_audit_cost():
    from trial.shape_requests import ROOT
    from trial.shape_score import replay, report

    initial, final, meters = replay(peers=False)
    assert len(initial) == len(final) == 320
    assert meters["requests"] == 338 and meters["events"] == 2325
    assert all(not r["observed"] for r in final if not r["supported"])
    assert sum(len(r["observed"]) for r in final) == 676
    output = report(initial, final, meters)
    assert output["passed"] is False
    assert json.loads(json.dumps(output, allow_nan=False)) == json.loads(
        (ROOT / "results.json").read_text(encoding="utf-8")
    )
