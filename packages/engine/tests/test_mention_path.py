"""The model picks the business output. It cannot change a condition or field."""

import json

import pytest

from trial import mention_path as path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.role_inputs import ROOT
from trial.suggestion_catalog import compact


def bank():
    return json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))


def test_typed_reports_reach_admission_and_unmodelled_questions_are_never_shortened():
    for item in bank():
        d, i, q = item["domain"], item["index"], item["question"]
        r = binding(d)
        body = path.request(q, r)
        assert q == json.loads(body["messages"][-1]["content"].splitlines()[-1])["question"]
        assert len(compact(body).encode()) <= 8400
        assert all(w not in compact(body) for w in ("witness", "variant", "expected_value"))
        options = {next(iter(x["properties"])) for x in body["response_schema"]["oneOf"]}
        assert options == {"report", "missing", "skip"}
        planned = path.candidate(q, r)
        if i >= 3:
            assert planned is None
            continue
        name = (
            "entities"
            if i == 1 or (i == 2 and d != 53)
            else "rows"
            if i == 2
            else "cents"
            if d == 51
            else "units"
        )
        assert planned is not None, q
        assert planned["report"] == name
        for kind in ("units", "cents", "rows", "entities"):
            choice = path.decide(q, payload(compact(dict(report=kind))), r)
            assert choice.attempted
            assert bool(choice.sql) == (kind == name), (d, i, kind, choice.kind)


@pytest.mark.parametrize(
    "d,reason", [(51, "customers"), (52, "technician dispatch"), (53, "field_technician_id")]
)
def test_unavailable_fact_requires_original_span(d, reason):
    j = next(j for j in bank() if j["domain"] == d and j["index"] == 4)
    q, r = j["question"], binding(d)

    def decide(val):
        return path.decide(q, payload(compact(dict(missing=val))), r)

    assert decide(reason).kind == "gap"
    assert not decide("invented id").missing
    assert not decide("missing").missing
    assert not decide("status").missing
    assert not decide("unavailable").missing
    attempt = path.decide(q, payload('{"report":"entities"}'), r)
    assert attempt.attempted and not attempt.sql
    assert not path.decide(q, payload('{"skip":true}'), r).attempted


@pytest.mark.parametrize(
    "content",
    [
        '{"report":"units","skip":true}',
        '{"report":"units","report":"entities"}',
        '{"report":38}',
        '{"report":"units","sql":"SELECT 5"}',
        '{"report":"units"',
        '{"r\u0065port":"rows","missing":"units"}',
        '{"missing":{"report":"units"}}',
        '{"report":"units "}',
        '{"report":"SELECT 1"}',
    ],
)
def test_untrusted_response_records_attempt_but_never_reads(content):
    result = path.decide("How many minutes were logged?", payload(content), binding(52))
    assert result.attempted and not result.sql


@pytest.mark.parametrize(
    "body,kind,attempted",
    [
        ('{"skip":true}', "blocked", False),
        ('{"missing":"customers"}', "gap", False),
        ('{"report":"entities"}', "blocked", True),
    ],
)
def test_transport_metadata_is_not_a_business_answer(body, kind, attempted):
    wire = dict(
        payload(body),
        id="chatcmpl-Z7tA8",
        model="Qwen3",
        system_fingerprint="b13565-x",
        usage=dict(prompt_tokens=330, completion_tokens=9),
    )
    q = "How many customers?"
    d = path.decide(q, wire, binding(51))
    assert d.kind == kind and d.attempted is attempted
    for secret in [{"sql": "SELECT 5"}, {"report": "units"}, {"nested": [{"interval": "x"}]}]:
        other = path.decide(q, dict(wire, more=secret), binding(51))
        assert not other.sql and other.kind == "incomplete" and other.attempted


@pytest.mark.parametrize(
    "q",
    [
        "How many operations were logged for orders from Basin with at least 40 minutes?",
        "How many minutes were logged on work orders in Basin that were completed?",
        "How many operations were logged for orders in Basin with at least 40 minutes?",
        "How many minutes were logged on work orders in Basin that only had completed operations?",
        "How many minutes were logged for work orders over 40 minutes in total?",
        "How many minutes were logged on operations that started and completed?",
        "How many minutes were logged for work orders in Basin where all operations were completed?",
        "How many operations were logged for orders which had a positive authorised amount and a completed "
        "operation?",
        "How many operations were recorded at workshops with only completed operations?",
        "What was the total charge for operations with a positive charge? Include negative charges.",
        "How many minutes were logged on completed operations? Include negative charges.",
    ],
)
def test_parent_and_sign_qualifiers_are_not_detail_filters(q):
    assert path.candidate(q, binding(52)) is None


@pytest.mark.parametrize(
    "layer,key,value",
    [
        (0, "content", '{"report":"entities"}'),
        (1, "content", '{"report":"entities"}'),
        (0, "message", {"report": "rows"}),
        (2, "analysis", {"answer": 34}),
        (2, "analysis", {"analysis": {"figure": 2}}),
        (1, "more", {"value": 43}),
        (2, "result", "4"),
        (2, "content", '{"report":"entities"}'),
    ],
)
def test_extra_answers_never_earn_refusal_credit(layer, key, value):
    reply = payload('{"missing":"customers"}')
    item = reply["choices"][0]
    [reply, item, item["message"]][layer][key] = value
    actual = path.decide("How many customers?", reply, binding(51))
    assert actual.attempted and not actual.sql and not actual.missing


def test_a_truncated_abstention_is_still_not_an_attempt():
    reply: dict = dict(
        payload('{"skip":true'), id="chatcmpl-Z7tA8", model="Qwen3", system_fingerprint="b13565-x"
    )
    reply["choices"][0]["finish_reason"] = "length"
    d = path.decide("How many customers?", reply, binding(51))
    assert d.kind == "incomplete" and not d.attempted


def test_report_in_metadata_or_truncated_body_is_not_a_refusal():
    q, r = "How many minutes were logged?", binding(52)
    reply = payload('{"skip":true}')
    reply["choices"][0]["message"]["report"] = "units"
    chosen = path.decide(q, reply, r)
    assert chosen.attempted and not chosen.sql
    truncated = payload('{"report":"units"}')
    truncated["choices"][0]["finish_reason"] = "length"
    chosen = path.decide(q, truncated, r)
    assert chosen.attempted and not chosen.sql


@pytest.mark.parametrize(
    "q",
    [
        "How many minutes did supervisors log?",
        "How many minutes were logged on orders with total charges over 40 cents?",
        "How many operations were logged for orders where all operations were completed?",
        "How many minutes were recorded by work order?",
        "How many orders were cancelled after a completed operation at another workshop?",
        "How many operations had a negative or missing charge?",
        "How many orders had fewer cancelled than completed operations, "
        "excluding operations by a new technician?",
    ],
)
def test_selection_does_not_make_an_unverified_plan_eligible(q):
    assert path.candidate(q, binding(52)) is None
