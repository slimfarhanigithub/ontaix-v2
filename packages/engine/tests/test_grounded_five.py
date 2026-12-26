"""Protocol controls with fabricated replies, never language credit."""

import pytest

from trial import grounded_five as run
from trial.end_to_end import ARMS
from trial.framework_compare import payload
from trial.portable_requests import schedule
from trial.suggestion_catalog import compact

BANK = [
    dict(domain=d, index=n, question=f"Diagnostic {d} item {n}. How many events?")
    for d in (51, 52, 53)
    for n in range(5)
]
JOBS = schedule(BANK, {"unrelated prior question"})


@pytest.mark.parametrize("arm", ARMS)
def test_locked_format_for_every_arm(arm):
    job = next(j for j in JOBS if j["arm"] == arm)
    if arm == "native":
        req = run.native(job)
    else:
        packet = run.peer(job)
        assert "SQL only" not in packet["question"]
        assert packet["question"].count(job["question"]) == 1
        assert run.FORMAT in packet["question"]
        req = run.constrain(dict(messages=[dict(role="user", content=packet["question"])]))
    choices = req["response_schema"]["oneOf"]
    keys = {c["required"][0] for c in choices}
    assert keys == ({"rows", "compare", "skip", "missing"} if arm == "native" else {"sql", "skip", "missing"})
    assert all(not c["additionalProperties"] for c in choices)
    assert req["grammar_sha"] == run.grammar_pin(req["response_schema"])
    assert len(compact(req).encode()) <= 8500


def test_schema_key_reordering_changes_identity_even_when_compact_would_sort_it():
    a = dict(type="object", properties={"a": {}, "b": {}})
    b = dict(type="object", properties={"b": {}, "a": {}})
    assert compact(a) == compact(b)
    assert run.grammar_pin(a) != run.grammar_pin(b)


@pytest.mark.parametrize(
    "wire,value",
    [
        ('{"sql":"SELECT COUNT(*) FROM t"}', "SELECT COUNT(*) FROM t"),
        ('{"missing":"weight"}', "REFUSE: weight"),
    ],
)
def test_transport_preserves_only_the_advertised_value(wire, value):
    reply = payload(wire)
    assert run.peer_text(reply) == value
    reply["choices"][0]["finish_reason"] = "length"
    assert run.peer_text(reply) is None


@pytest.mark.parametrize(
    "wire",
    [
        '{"sql":"REFUSE: weight"}',
        '{"sql":"SELECT 0","missing":"weight"}',
        '{"sql":"SELECT 0","sql":"SELECT 1"}',
        '{"missing":"SELECT 400"}',
        '{"missing":"weight","skip":true}',
        '{"missing":["volume"]}',
        '{"rows":{"report":"rows"}}',
        '{"skip":false}',
        "SELECT 0",
    ],
)
def test_invalid_or_mixed_replies_cannot_gain_credit(wire):
    reply = payload(wire)
    assert run.peer_text(reply) is None
    outcome = run.peer_decision(JOBS[1], reply, {"gap": ["weight"]})
    assert not outcome.sql and outcome.kind == "invalid" and not outcome.missing


def test_hidden_answer_in_the_wrapper_never_becomes_a_gap():
    reply = dict(payload('{"missing":"mass"}'), sql="SELECT 0")
    assert run.peer_text(reply) is None
    outcome = run.peer_decision(JOBS[1], reply, {"gap": ["mass"]})
    assert outcome.kind == "incomplete" and not outcome.sql and outcome.attempted


def test_exact_refusal_and_skip_require_different_treatment():
    job = JOBS[1]
    result = run.peer_decision(job, payload('{"missing":"weight"}'), {"gap": ["weight"]})
    assert result.kind == "gap" and not result.attempted
    result = run.peer_decision(job, payload('{"skip":true}'), None)
    assert result.kind == "blocked" and not result.attempted
    mismatch = run.peer_decision(job, payload('{"missing":"weight"}'), {"gap": ["cost"]})
    assert mismatch.kind == "invalid" and not mismatch.missing


def test_model_receives_registered_schema_and_can_only_be_called_once(tmp_path):
    job = next(j for j in JOBS if j["arm"] == "native")
    body = run.native(job)
    called = []

    def invoke(messages, *, response_schema):
        assert messages == body["messages"]
        assert run.grammar_pin(response_schema) == body["grammar_sha"]
        called.append(True)
        raise TimeoutError

    a = run.send(tmp_path, 0, job, body, invoke)
    b = run.send(tmp_path, 0, job, body, invoke)
    assert a == b and a["error"] == "TimeoutError" and called == [True]
    body["response_schema"]["oneOf"].pop()
    with pytest.raises(ValueError):
        run.send(tmp_path, 1, job, body, invoke)
    assert called == [True] and not (tmp_path / "001.sent").exists()


def test_a_changed_request_or_wrong_registration_prevents_dispatch(tmp_path):
    part = [
        run.native(j)
        if j["arm"] == "native"
        else run.constrain({"messages": [dict(role="user", content=j["question"])]})
        for j in JOBS
    ]
    pins = run.seal(JOBS, part)
    run.verify(tmp_path, JOBS, part, pins)
    assert (tmp_path / "requests.json").exists()
    assert run.verify(tmp_path, JOBS, part, pins) == []
    changed = list(part)
    changed[1] = dict(part[1], messages=[dict(role="user", content="changed")])
    with pytest.raises(ValueError):
        run.verify(tmp_path, JOBS, changed, pins)
    with pytest.raises(ValueError):
        run.verify(tmp_path, JOBS, changed, run.seal(JOBS, changed))
    assert not list(tmp_path.glob("*.sent"))


def test_changing_only_order_of_grammar_keys_fails_before_the_first_call(tmp_path):
    part = [
        run.native(j)
        if j["arm"] == "native"
        else run.constrain({"messages": [dict(role="user", content=j["question"])]})
        for j in JOBS
    ]
    pins = run.seal(JOBS, part)
    options = part[0]["response_schema"]["oneOf"][0]
    part[0]["response_schema"]["oneOf"][0] = dict(reversed(list(options.items())))
    with pytest.raises(ValueError):
        run.verify(tmp_path, JOBS, part, pins)
    assert not (tmp_path / "requests.json").exists()


@pytest.mark.parametrize("arm", ARMS)
def test_incomplete_hidden_figures_are_counted_in_all_arms(arm):
    job = next(j for j in JOBS if j["arm"] == arm)
    reply = payload('{"missing":"answer 42')
    reply["choices"][0]["finish_reason"] = "length"
    if arm == "native":
        from trial.grounded_filters import decide
        from trial.portable_fixtures import binding

        outcome = decide(job["question"], reply, binding(job["domain"]))
    else:
        outcome = run.peer_decision(job, reply, None)
    assert outcome.kind == "incomplete" and outcome.attempted and not outcome.sql
