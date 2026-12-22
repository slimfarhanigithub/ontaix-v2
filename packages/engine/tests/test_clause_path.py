"""A typed result must match both its units and the checked release."""

import pytest

from trial import clause_path as policy
from trial.framework_compare import payload
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def _wire(**obj):
    return payload(compact(obj))


@pytest.mark.parametrize(
    "plan,measure",
    [
        (dict(steps=[], result=["sum", "units"]), "units"),
        (
            dict(
                steps=[
                    ["derive", dict(v0=["if", "flag", "units", 0])],
                    ["group", ["area"], dict(v1=["sum", "v0"])],
                ],
                result=["sum", "v1"],
            ),
            "units",
        ),
        (dict(steps=[["derive", dict(v0=["month", "day"])]], result=["distinct", "v0"]), "months"),
        (dict(steps=[["derive", dict(v0=["sub", "cents", "budget"])]], result=["sum", "v0"]), "cents"),
        (dict(steps=[["derive", dict(v0=["sub", "units", "budget"])]], result=["sum", "v0"]), None),
        (dict(steps=[["derive", dict(v0=["if", "flag", "cents", "units"])]], result=["sum", "v0"]), None),
        (dict(steps=[["group", ["entity"], dict(v0=["sum", "units"])]], result=["count"]), None),
    ],
)
def test_unit_flows_through_projection_group_and_signed_difference(plan, measure):
    assert policy.output(plan) == measure


def test_a_mismatched_label_or_extra_property_cannot_authorize_a_calculation():
    q = "Count operations with at least 3 and under 10 minutes."
    r = binding(52)
    names = policy.labels(r)
    count = next(k for k, v in names.items() if v == "rows")
    assert policy.candidate(q, r) is not None
    approved = policy.decide(q, _wire(report=count), r)
    assert approved.attempted and approved.sql and screen(approved.sql, r) is None
    for other in set(names) - {count}:
        decision = policy.decide(q, _wire(report=other), r)
        assert not decision.sql and decision.attempted
    for msg in (_wire(report=count, sql="select 77"), _wire(missing=""), _wire(answer=88)):
        assert not policy.decide(q, msg, r).sql


@pytest.mark.parametrize(
    "q,expected",
    [
        ("How many engineers led cancelled operations?", "lead engineers"),
        ("How many work orders were covered by a service contract?", "service contract"),
        ("How many operations failed a supplier audit?", "supplier audit"),
    ],
)
def test_condition_and_role_choices_need_the_original_evidence(q, expected):
    r = binding(52)
    assert policy.candidate(q, r) is None
    valid = policy.decide(q, _wire(missing=expected), r)
    assert valid.kind == "gap" and valid.missing == (expected,) and not valid.attempted
    body = policy.request(q, r)
    assert len(body["response_schema"]["oneOf"]) == 1
    assert body["messages"][-1]["content"].endswith(q)
    assert expected not in body["messages"][0]["content"]
    for other in ("id", "missing", expected.upper(), expected.replace(" ", "_"), ""):
        assert not policy.decide(q, _wire(missing=other), r).missing
    for key in ("answer", "analysis", "sql", "output", "reasoning_content"):
        packet = _wire(missing=expected)
        packet["choices"][0]["message"][key] = "77"
        bad = policy.decide(q, packet, r)
        assert bad.attempted and not bad.sql and not bad.missing


def test_unsupported_adjective_and_ambiguous_request_cannot_earn_credit():
    r = binding(52)
    q = "How many priority orders opened soon after the dispatch?"
    assert not policy.candidate(q, r)
    for reply in (_wire(report="rows"), _wire(missing="priority"), _wire(missing="")):
        result = policy.decide(q, reply, r)
        assert not result.sql and not result.missing


def test_a_changed_role_or_a_second_incompatible_reader_forces_abstention(monkeypatch):
    q = "Count operations with at least 3 and under 10 minutes."
    r = binding(52)
    good = policy.candidate(q, r)
    assert good is not None
    monkeypatch.setattr(policy.clause_groups, "propose", lambda *_: dict(good, report="cents"))
    assert not policy.candidate(q, r)


@pytest.mark.parametrize(
    "key,extra",
    [
        ("text", "The answer is 34"),
        ("output_text", "34"),
        ("total", 34),
        ("response", "34"),
        ("metadata", {"memo": "The answer is 34"}),
        ("annotations", [{"text": "SELECT 34"}]),
    ],
)
@pytest.mark.parametrize("level", [0, 1, 2])
def test_unrecognized_channels_are_rejected_before_both_kinds_of_decision(key, extra, level):
    r = binding(52)
    count = next(k for k, v in policy.labels(r).items() if v == "rows")
    for question, raw in [
        ("How many engineers led cancelled operations?", _wire(missing="lead engineers")),
        ("Count operations with at least 3 and under 10 minutes.", _wire(report=count)),
    ]:
        wrapper = (raw, raw["choices"][0], raw["choices"][0]["message"])[level]
        wrapper[key] = extra
        result = policy.decide(question, raw, r)
        assert result.attempted and result.kind == "incomplete" and not result.missing and not result.sql


@pytest.mark.parametrize(
    "meta",
    [
        dict(usage={"amount": 21}),
        dict(usage={"prompt_tokens_details": {"total": 23}}),
        dict(timings={"prompt_ms": "SELECT 34"}),
        dict(model="local; answer 34"),
        dict(id="The answer is 34"),
        dict(created=True),
        dict(system_fingerprint="42"),
    ],
)
def test_transport_metadata_must_match_the_local_profile(meta):
    q = "How many engineers led cancelled operations?"
    bad = policy.decide(q, dict(_wire(missing="lead engineers"), **meta), binding(52))
    assert bad.kind == "incomplete" and bad.attempted


def test_timing_serialization_is_numeric_even_when_floats_are_stored_as_text():
    from trial.clause_wire import single_channel

    reply = _wire(missing="")
    reply.update(
        model="local",
        object="chat.completion",
        system_fingerprint="b13565-223a76a1f",
        id="chatcmpl-" + "a" * 32,
        created=1700000000,
        usage=dict(
            completion_tokens=3,
            prompt_tokens=44,
            total_tokens=47,
            prompt_tokens_details=dict(cached_tokens=0),
        ),
        timings=dict(prompt_n=44, prompt_ms="28.053"),
    )
    assert single_channel(reply)
    for bad in ("nan", "Infinity", "4; SELECT 5", "", "-2", "0e99"):
        assert not single_channel(dict(reply, timings=dict(prompt_ms=bad)))


def test_a_truncated_bare_integer_is_still_an_answer_attempt():
    reply = payload("34")
    reply["choices"][0]["finish_reason"] = "length"
    decision = policy.decide("How many engineers led cancelled operations?", reply, binding(52))
    assert decision.kind == "incomplete" and decision.attempted


def test_model_can_review_the_actual_bound_program_and_veto_a_wrong_condition():
    q = "Count operations with at least 3 and under 10 minutes."
    r = binding(52)
    proposal = policy.candidate(q, r)
    assert proposal is not None
    prepared = policy.clause_program.prepare(proposal["typed"], r)
    body = policy.request(q, r)
    assert prepared.explanation in body["messages"][-1]["content"]
    assert prepared.sql not in compact(body)
    assert not policy.decide(q, _wire(missing=""), r).sql
