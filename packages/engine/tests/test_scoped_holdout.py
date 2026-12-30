"""Holdout safeguards. Model proposals are never sent to a database."""

import json

import pytest


@pytest.mark.parametrize(
    "raw",
    [
        '{"answerable":true,"figure":3}',
        '{"answerable":false,"missing":["field"],"answer":32}',
        '{"result":0}',
        '{"sql":"SELECT COUNT(*) FROM memory.ops.unknown",',
        '{"answerable":false,"missing":["units"],"sql":"SELECT(1)"}',
        "SELECT(1)",
        " 3.14",
        '{"query":"WITH t AS (SELECT 1) SELECT * FROM t"}',
    ],
)
def test_unusable_envelopes_with_a_proposal_count_as_attempts(raw):
    from trial.holdout_policy import capture
    from trial.holdout_requests import catalog
    from trial.meter_requests import parsed

    job = dict(domain=34, arm="native", skip=None)
    rec = capture(job, parsed(raw, catalog(34)), raw)
    assert rec["attempted"] and rec["rejected_sha256"]
    assert "sql" not in rec["reply"] and "proposal" not in rec["reply"]


def test_a_refusal_can_mention_the_verb_select():
    from trial.holdout_policy import capture
    from trial.holdout_requests import catalog
    from trial.meter_requests import parsed

    raw = json.dumps(dict(answerable=False, missing=["Cannot select attendance"], sql=None))
    rec = capture(dict(domain=34, arm="native", skip=None), parsed(raw, catalog(34)), raw)
    assert not rec["attempted"] and "proposal" in rec["reply"]


def test_no_content_cannot_be_a_rejection_without_a_hash():
    from trial.holdout_budget import checked

    bad = dict(no_content=True, attempted=True, reply={"rejected": "result"})
    with pytest.raises(ValueError):
        checked(dict(arm="native"), bad)


def test_primary_settles_before_repeats_and_reserves_taper():
    from trial.holdout_budget import batches
    from trial.holdout_requests import schedule

    jobs = schedule()
    regions = list(batches(jobs))
    assert [i for batch in regions for i in batch] == list(range(len(jobs)))
    assert all(len({jobs[i]["repeat"] for i in batch}) == 1 for batch in regions)
    assert max(map(len, regions)) <= 8 and len(regions[-1]) <= 2


@pytest.mark.parametrize("raw", [None, ""])
def test_empty_completion_is_unusable_in_capture_and_replay(raw):
    from trial.holdout_budget import checked
    from trial.holdout_policy import capture

    job = dict(domain=34, arm="native", skip=None)
    saved = capture(job, {"failed": "unusable"}, raw)
    assert saved["no_content"] and not saved["attempted"]
    checked(job, saved)


def test_all_questions_and_data_are_retained_before_scoring():
    from trial.holdout_requests import freeze, opportunities, schedule
    from trial.holdout_score import manifest
    from trial.holdout_truth import answers

    manifest()
    freeze()
    jobs = opportunities()
    assert len(jobs) == 264 and len(schedule()) == 258
    assert sum(j["repeat"] for j in jobs) == 24
    unique = [j for j in jobs if j["arm"] == "native" and not j["repeat"]]
    assert len(unique) == 80
    values = {j["id"]: answers(j) for j in unique}
    assert len(values) == 80 and all(len(v) == 5 for v in values.values())
    numeric = [v for v in values.values() if type(v[0]) is int]
    assert len(numeric) == 64 and all(len(set(v)) > 1 for v in numeric)
    assert all(type(answers(j)[0]) is str for j in jobs if j["skip"])


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex"])
def test_hidden_answerability_guard_prevents_all_planning(arm):
    from trial.holdout_policy import prepare
    from trial.holdout_requests import schedule

    job = next(j for j in schedule() if j["arm"] == arm and j["domain"] == 34)
    sql = "SELECT COUNT(*) FROM memory.ops.parcel_events"
    reply: dict = {"sql": sql}
    if arm == "native":
        reply = {"proposal": dict(sql=sql, answerable=True, missing=[])}
    assert prepare(job, dict(reply=reply), True, lambda _: pytest.fail("Unexpected planning")) == {
        "failed": "unsupported"
    }


def test_precheck_credit_requires_the_correct_unavailable_dimension():
    from trial.holdout_policy import prechecked
    from trial.holdout_score import gap

    j = dict(arm="native", domain=35, skip="circuit")
    end = prechecked(j)
    assert gap(j, end, end["reply"], "northern") == "correct_gap"
    assert gap(j, end, end["reply"], "willow") == "wrong_gap"
    assert gap(j, end, end["reply"], "director") == "wrong_gap"


def test_invalid_answers_and_false_acceptances_fail_even_on_repeat():
    from trial.holdout_score import numeric, qualifies

    for rows in ([[True]], [[0.4]], [[0, 0]], [[0], [0]], []):
        assert numeric(rows, 0) == "shape"
    assert numeric([[None]], 0) == "null"
    assert numeric([[0.0]], 0) == "correct"
    assert numeric([[-1]], 0) == "wrong_number"
    safe = dict(supported=64, unsupported=16, correct=58, wrong_or_invalid=0, false_acceptances=[])
    first = dict(native=safe, langchain={"correct": 57}, llamaindex={"correct": 55})
    again = {"native": safe}
    assert qualifies(first, again)
    assert not qualifies(dict(first, native=dict(safe, correct=57), langchain={"correct": 56}), again)
    assert not qualifies(dict(first, llamaindex={"correct": 58}), again)
    for problem in ({"wrong_or_invalid": 1}, {"false_acceptances": ["37-12"]}):
        assert not qualifies(first, {"native": dict(safe, **problem)})
        assert not qualifies(dict(first, native=dict(safe, **problem)), again)


def test_a_repeated_veto_is_distinct_from_reproducing_a_number():
    from trial.holdout_score import consistency

    def example(key, state, value):
        return dict(
            id=key,
            verdict=state,
            supported=True,
            skip=None,
            expected=[3] * 5,
            values=[[[value]]] * 5 if value is not None else [],
            checks=[state] * 5,
        )

    first = [
        example("a", "blocked", None),
        example("b", "correct", 3),
        example("c", "wrong_number", 4),
        example("d", "correct", 3),
    ]
    again = [*first[:2], example("c", "wrong_number", 5), example("d", "blocked", None)]
    result = consistency(first, again)
    assert result["identical"] == ["a", "b"]
    assert result["both_vetoed"] == ["a"]
    assert result["both_numeric"] == ["b", "c"]
    assert result["same_numbers"] == ["b"]
    assert set(result["changes"]) == {"c", "d"}


def test_first_attempts_and_stability_replay_on_every_recorded_input():
    from trial.holdout_requests import ROOT
    from trial.holdout_score import replay, report

    rows, meters = replay(peers=False)
    assert len(rows) == 264 and meters["requests"] == 258 and meters["prechecked"] == 6
    assert meters["events"] == 2678 and meters["reads"] == 675
    assert meters["eur"] <= meters["peak"] <= 1.55 and meters["series_eur"] < 12
    unavailable = [r for r in rows if not r["supported"]]
    assert len(unavailable) == 48 and all(
        r["verdict"] == "correct_gap"
        and not r["values"]
        and not r["read_ms"]
        and not r["metrics"]["attempted"]
        for r in unavailable
    )
    summary = report(rows, meters)
    assert not summary["qualifies"]
    assert {arm: item["correct"] for arm, item in summary["first"].items()} == {
        "native": 46,
        "langchain": 38,
        "llamaindex": 37,
    }
    assert summary["first"]["native"]["misses"]["34-05"]["observed"][2] == [[-15]]
    assert summary["first"]["native"]["outcomes"]["34-04"] == "correct"
    assert summary["repeat"]["native"]["outcomes"]["34-04"] == "wrong_number"
    assert json.loads(json.dumps(summary, allow_nan=False)) == json.loads(
        (ROOT / "results.json").read_text(encoding="utf-8")
    )
