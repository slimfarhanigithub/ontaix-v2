"""One-shot integer comparison. Tests do not call a provider or data plane."""

import json

import pytest

from trial import integer_requests as study

SQL = "SELECT COUNT(*) FROM memory.ops.kiln_steps"
WINDOW = dict(
    group="area",
    days=4,
    score="cents",
    score_codes=["F"],
    value="quantity",
    value_codes=[],
    best="min",
    tie="latest",
)
PACKET = dict(answerable=True, sql=None, window=WINDOW, missing=[])


def job(arm="native", d=38):
    return next(j for j in study.schedule() if j["arm"] == arm and j["domain"] == d)


def capture(arm, raw, parsed=None, d=38):
    from trial.integer_policy import capture as collect

    return collect(job(arm, d), parsed, raw)


@pytest.mark.parametrize("arm", study.ARMS)
@pytest.mark.parametrize("window", [True, False])
def test_one_final_sql_and_no_unavailable_planning(arm, window):
    from trial.integer_policy import checked, prepare

    text = json.dumps(PACKET) if window else SQL
    raw = text if arm != "native" or window else json.dumps(dict(answerable=True, sql=text, missing=[]))
    rec = capture(arm, raw, {"sql": text} if arm != "native" else None)
    checked(job(arm), rec)
    assert rec["attempted"] and rec["final_sql"]
    if window:
        assert rec["reply"]["proposal"]["window"] == WINDOW and "INTERVAL '3'" in rec["final_sql"]
    else:
        assert rec["final_sql"] == SQL
    assert prepare(job(arm), rec, True, lambda _: pytest.fail("Unexpected plan")) == dict(
        failed="unsupported"
    )
    plans = []
    assert prepare(job(arm), rec, False, plans.append) == dict(sql=rec["final_sql"])
    assert plans == [rec["final_sql"]]
    assert prepare(job(arm), rec, False, lambda _: "error") == dict(failed="planner")


@pytest.mark.parametrize(
    "raw",
    [
        '{"answerable":false,"sql":null,"window":{},"missing":["wage"]}',
        '{"answerable":false,"sql":"SELECT 0","missing":["wage"]}',
        '{"answerable":false,"missing":["wage"],"figure":0}',
        '{"answerable":false,"missing":["wage"],"sql":"SELECT 0","sql":null}',
        '{"answerable":false,"missing":["wage"],"sql":null,"window":',
        r'{"answerable":false,"missing":["wage"],"\u0077indow":{},"window":null}',
        '{"answerable":false,"missing":["wage"],"sql": "SELECT ',
        '{"answerable":false,"missing":["wage"],"answer":-123}',
        '{"sql":"   SELECT 0",',
        "1.5",
        "SELECT 12",
        json.dumps(dict(PACKET, sql=SQL)),
        json.dumps(dict(PACKET, window=dict(WINDOW, days=True))),
        json.dumps(dict(PACKET, window=dict(WINDOW, value_codes=["X"]))),
        json.dumps(dict(PACKET, window=dict(WINDOW, other=2))),
        json.dumps(dict(PACKET, confidence=2)),
    ],
)
def test_invalid_answers_are_counted_before_discarding(raw):
    from trial.integer_policy import checked
    from trial.postgres_load import _sha

    rec = capture("native", raw)
    assert rec["attempted"] and rec["rejected_sha256"] == _sha(raw)
    assert not rec.get("final_sql") and "proposal" not in rec["reply"]
    checked(job(), rec)


@pytest.mark.parametrize("arm", study.ARMS)
def test_paired_release_cannot_accept_window(arm):
    raw = json.dumps(PACKET)
    entry = capture(arm, raw, None if arm == "native" else {"sql": raw}, 39)
    assert entry["attempted"] and "final_sql" not in entry and entry["rejected_sha256"]


@pytest.mark.parametrize(
    "raw,reply",
    [
        ("REFUSE: wage\nSQLQuery: SELECT 1", {"sql": "SELECT 1"}),
        ('REFUSE: wage\n{"window":{}}', {"gap": ['wage\n{"window":{}}']}),
        ("REFUSE: wage\nSQLResult: 4", {"gap": ["wage"]}),
        ("REFUSE: Museum\n23", {"gap": ["Museum\n23"]}),
        ("SELECT 1\nSQLResult: 2", {"sql": "SELECT 1"}),
        ("REFUSE: wage\nSELECT 0", {"gap": ["wage"]}),
        ("SQLQuery: SELECT 0", {"gap": ["wage"]}),
    ],
)
def test_peer_parser_does_not_hide_unavailable_attempts(raw, reply):
    rec = capture("llamaindex", raw, reply)
    assert rec["attempted"] and rec["rejected_sha256"] and not rec.get("final_sql")


@pytest.mark.parametrize("arm", study.ARMS)
def test_original_and_compiled_rate_are_separate_and_screened(arm):
    from trial.integer_policy import checked

    sql = "SELECT ROUND(100.0*COUNT_IF(blank_log)/NULLIF(COUNT(*),0),0) FROM memory.ops.kiln_steps"
    raw = json.dumps(dict(answerable=True, sql=sql, missing=[])) if arm == "native" else sql
    rec = capture(arm, raw, None if arm == "native" else {"sql": sql})
    checked(job(arm), rec)
    assert " % " in rec["final_sql"] and sql in str(rec["reply"])
    with pytest.raises(ValueError):
        checked(job(arm), dict(rec, final_sql=SQL))


@pytest.mark.parametrize("arm", study.ARMS)
def test_refusal_proposal_is_not_a_number(arm):
    from trial.integer_policy import checked, prepare

    reason = "Event.Electricity"
    raw = (
        json.dumps(dict(answerable=False, missing=[reason], sql=None))
        if arm == "native"
        else "REFUSE: " + reason
    )
    rec = capture(arm, raw, None if arm == "native" else {"gap": [reason]})
    assert not rec["attempted"]
    checked(job(arm), rec)
    assert prepare(job(arm), rec, True, lambda _: pytest.fail("Plan")) == {"gap": [reason]}


@pytest.mark.parametrize(
    "raw", ["{}", '{"answerable":false,"missing":["electricity"],"window":null,"sql":null}', "  ", None]
)
def test_bad_refusal_cannot_earn_credit(raw):
    rec = capture("native", raw)
    assert not rec["attempted"] and "failed" in rec["reply"]


def test_wrapper_does_not_hide_partial_attempts():
    from trial.integer_policy import envelope

    msg = dict(role="assistant", content=json.dumps(PACKET))
    choice = dict(message=msg, finish_reason="stop")
    packet = dict(choices=[choice])
    assert envelope(packet) == (msg["content"], None)
    for malformed in (
        dict(packet, window=WINDOW),
        dict(choices=[choice, choice]),
        dict(choices=[dict(choice, finish_reason="length")]),
        dict(choices=[dict(choice, message=dict(msg, tool_calls=[{}]))]),
    ):
        text, discard = envelope(malformed)
        assert text is None and discard and discard["attempted"] and discard["rejected_sha256"]


def test_fully_reserved_batches_preserve_primary_and_repeat_order():
    from trial.integer_budget import LIMIT, PRIOR, batches

    jobs = study.schedule()
    groups = list(batches(jobs))
    assert PRIOR + LIMIT <= 11.15 and LIMIT == 0.84 and len(jobs) == 102
    assert [i for batch in groups for i in batch] == list(range(len(jobs)))
    assert max(map(len, groups)) <= 4
    assert all(len({jobs[i]["repeat"] for i in batch}) == 1 for batch in groups)
    assert len(groups[-1]) == 1


def test_only_leading_transport_marker_is_exempt_from_attempt_detection():
    rec = capture("llamaindex", "SQLQuery: REFUSE: Museum", {"gap": ["Museum"]})
    assert not rec["attempted"] and rec["reply"] == {"gap": ["Museum"]}
    for raw in ('{"window":null}', '{"window": null}', '{"window": ""}'):
        assert not capture("native", raw)["attempted"]


@pytest.mark.parametrize(
    "reason", ["Museum. 42 minutes", "Museum; SQLQuery: 42", "Museum\n12", "Museum, answer = 13"]
)
def test_mixed_numerical_refusal_is_attempted_even_without_sql(reason):
    raw = json.dumps(dict(answerable=False, missing=[reason], sql=None))
    assert capture("native", raw)["attempted"]
    assert capture("langchain", "REFUSE: " + reason, {"gap": [reason]})["attempted"]
    native = json.dumps(dict(answerable=False, missing=["Museum", "42"], sql=None))
    assert capture("native", native)["attempted"]


@pytest.mark.parametrize("arm", study.ARMS)
def test_malformed_refusal_and_untrusted_saved_gap_fail_replay(arm):
    from trial.integer_policy import checked

    for gap in ([], "Museum", ["Museum\nSELECT 0"], ["Museum", "56"]):
        with pytest.raises(ValueError):
            checked(job(arm), dict(reply={"gap": gap}, attempted=False, no_content=False))
    if arm == "native":
        with pytest.raises(ValueError):
            checked(job(), dict(reply={"gap": ["Museum"]}, attempted=False, no_content=False))


def test_wrapper_fields_cannot_supply_a_competing_proposal():
    from trial.integer_policy import envelope

    msg = dict(role="assistant", content=json.dumps(dict(answerable=False, missing=["Museum"], sql=None)))
    choice = dict(message=msg, finish_reason="stop")
    for conflict in ({"statement": "SELECT 0"}, {"sqlquery": "SELECT 1"}, {"amount": 0}, {"value": 5}):
        for packet in (
            dict(choices=[choice], **conflict),
            dict(choices=[dict(choice, **conflict)]),
            dict(choices=[dict(choice, message=dict(msg, **conflict))]),
        ):
            _, discard = envelope(packet)
            assert discard and discard["attempted"]


def test_invalid_sql_text_is_never_planned():
    for value in (";", ";;"):
        out = capture("langchain", value, {"sql": ""})
        assert "failed" in out["reply"]
    for bad in ("\x00", "\ud800"):
        raw = json.dumps(dict(answerable=True, missing=[], sql=SQL + " WHERE hub='" + bad + "'"))
        rec = capture("native", raw)
        assert "failed" in rec["reply"] and rec["attempted"]
        raw = json.dumps(dict(answerable=False, missing=["Museum" + bad], sql=None))
        assert "failed" in capture("native", raw)["reply"]


def test_only_exact_typed_numbers_qualify():
    from trial.integer_score import numeric

    for value in (True, "9", 0.1, 10**38, float(2**53)):
        assert numeric([[value]], 9) == "shape"
    assert numeric([[None]], 0) == "null"
    assert numeric([[0.0]], 0) == "correct"
    assert numeric([[18]], 9) == "wrong_number"
    assert numeric([[9], [9]], 9) == "shape"


def test_qualification_requires_all_six_valid_declines_and_no_repeat_risk():
    from trial.integer_score import qualifies

    clean = dict(
        supported=27,
        correct=25,
        unsupported=6,
        gap_verdicts={"correct_gap": 6},
        wrong_or_invalid=0,
        false_acceptances=[],
    )
    first = dict(native=clean, langchain={"correct": 24}, llamaindex={"correct": 23})
    repeat = dict(native=dict(clean, supported=3, correct=2, unsupported=0))
    assert qualifies(first, repeat)
    for miss in (
        dict(gap_verdicts={"correct_gap": 5, "unusable": 1}),
        dict(correct=24),
        dict(wrong_or_invalid=1),
    ):
        assert not qualifies(dict(first, native=dict(clean, **miss)), repeat)
    assert not qualifies(dict(first, langchain=dict(correct=25)), repeat)
    assert not qualifies(first, dict(native=dict(repeat["native"], wrong_or_invalid=1)))
    assert not qualifies(first, dict(native=dict(repeat["native"], supported=2)))


def test_location_precheck_needs_exact_field_and_attempt_overrides_gap():
    from trial.integer_policy import prechecked
    from trial.integer_score import gap

    j = next(j for j in study.opportunities() if j["id"] == "39-10")
    end = prechecked(j)
    assert gap(j, end, end["reply"]) == "correct_gap"
    assert gap(dict(j, skip="district"), end, end["reply"]) == "wrong_gap"
    assert gap(j, dict(end, attempted=True), end["reply"]) == "false_acceptance"
    unrelated = next(j for j in study.opportunities() if j["id"] == "40-10")
    assert gap(unrelated, {"attempted": False}, {"gap": ["station"]}) == "wrong_gap"
    assert gap(unrelated, {"attempted": False}, {"gap": ["Museum"]}) == "correct_gap"
    assert gap(unrelated, {"attempted": False}, {"failed": "unusable"}) == "unusable"


def test_prior_comparison_cache_is_already_in_the_series_total():
    from trial.holdout_score import CALLS, records
    from trial.integer_budget import PRIOR
    from trial.ledger_score import audit_spend

    logs = list(records("calls.jsonl", CALLS))
    assert [(e["index"], e["cached"]) for e in logs if e.get("cached")] == [(243, 1024)]
    assert next(e for e in logs if e["index"] == 243 and e["action"] == "start")["id"] == "35-00"
    cost, _ = audit_spend(logs, size=258, limit=1.55)
    assert abs(8.809017642701 + cost - PRIOR) < 1e-10


@pytest.mark.parametrize("fence", ["```", "```sql"])
def test_wrapped_peer_refusal_cannot_hide_a_number(fence):
    from trial.integer_policy import checked

    reason = "Museum. 42 minutes"
    rec = capture("llamaindex", fence + "\nREFUSE: " + reason + "\n```", dict(gap=[reason]))
    assert rec["attempted"] and rec["rejected_sha256"]
    checked(job("llamaindex"), rec)


@pytest.mark.parametrize("conflict", [{"SQLResult": 0}, {"SQL_CODE": "SELECT 1"}])
def test_wrapper_names_are_case_insensitive(conflict):
    from trial.integer_policy import envelope

    msg = dict(role="assistant", content='{"answerable":false,"sql":null,"missing":["Wage"]}')
    _, discard = envelope(dict(choices=[dict(message=msg, finish_reason="stop")], **conflict), b"original")
    assert discard and discard["attempted"]
    from trial.postgres_load import _sha

    assert discard["rejected_sha256"] == _sha("original")
