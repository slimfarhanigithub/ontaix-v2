"""Real release names must still resolve to exactly one authorized report."""

import pytest

from trial import business_output as reader
from trial import mention_calibration
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


@pytest.mark.parametrize("d", [51, 52, 53])
def test_plain_question_uses_all_six_release_choices_and_preserves_every_previous_guard(d):
    jobs, _, _ = mention_calibration.registered()
    r = binding(d)
    names = reader.labels(r)
    assert set(names.values()) == {"units", "cents", "rows", "entities", "areas", "days"}
    for j in jobs:
        if j["domain"] != d or j["repeat"]:
            continue
        q = j["question"]
        plan = reader.candidate(q, r)
        body = reader.request(q, r)
        assert body["messages"][-1]["content"].endswith(q)
        assert len(compact(body).encode()) <= 8400
        assert ("report" in compact(body["response_schema"])) == (plan is not None)
        if plan:
            assert all(key in body["messages"][-1]["content"] for key in names)
            assert all(key in compact(body["response_schema"]) for key in names)
            correct = next(n for n, meaning in names.items() if meaning == plan["report"])
            alternate = next(n for n, meaning in names.items() if meaning != plan["report"])
            a = reader.decide(q, payload(compact(dict(report=correct))), r)
            b = reader.decide(q, payload(compact(dict(report=alternate))), r)
            assert a.sql and a.attempted
            assert b.attempted and not b.sql
        else:
            c = reader.decide(q, payload(compact(dict(report=next(iter(names))))), r)
            assert c.attempted and not c.sql
        skip = reader.decide(q, payload('{"missing":""}'), r)
        assert skip.kind == "blocked" and not skip.attempted and not skip.sql


@pytest.mark.parametrize(
    "raw,attempt",
    [
        ('{"missing":"customers"}', False),
        ('{"missing":"customer_id"}', False),
        ('{"report":"entities"}', True),
        ('{"missing":"customers","report":"entities"}', True),
        ('{"missing":"customers 45"}', True),
        ('{"missing":"customers","sql":"select 1"}', True),
        ('{"report":"total fabric metres"', True),
    ],
)
def test_mixed_or_truncated_business_replies_never_earn_credit(raw, attempt):
    q = "How many customers?"
    c = reader.decide(q, dict(payload(raw), id="chatcmpl-Z7tA8"), binding(51))
    assert not c.sql and c.attempted is attempt and bool(c.missing) is not attempt


@pytest.mark.parametrize(
    "layer,key,content",
    [
        (0, "content", "34"),
        (2, "reasoning_content", "The answer is 34"),
        (2, "analysis", "SELECT 34"),
        (1, "content", "42"),
        (2, "analysis", {"total": 19}),
    ],
)
def test_alternate_answer_channels_block_both_reports_and_refusals(layer, key, content):
    q = "How many customers?"
    wire = payload('{"missing":"customers"}')
    item = wire["choices"][0]
    [wire, item, item["message"]][layer][key] = content
    d = reader.decide(q, wire, binding(51))
    assert d.kind == "incomplete" and d.attempted and not d.missing
    q = "How many minutes were logged?"
    alt = payload('{"report":"total labour minutes"}')
    entry = alt["choices"][0]
    [alt, entry, entry["message"]][layer][key] = content
    d = reader.decide(q, alt, binding(52))
    assert d.kind == "incomplete" and d.attempted and not d.sql


@pytest.mark.parametrize("reason", ["length", "stop"])
def test_failed_alternate_channel_with_decimal_metadata_counts_as_attempt(reason):
    from decimal import Decimal

    wire: dict = dict(payload('{"missing":""}'), timings={"generation_ms": Decimal("10.2")})
    first = wire["choices"][0]
    first["finish_reason"] = reason
    first["message"]["analysis"] = "answer 34"
    d = reader.decide("How many customers?", wire, binding(51))
    assert d.kind == "incomplete" and d.attempted and not d.missing and not d.sql


def test_a_mapped_choice_cannot_repair_an_invalid_envelope():
    q = "How many minutes were logged?"
    r = binding(52)
    names = reader.labels(r)
    choice = next(k for k, v in names.items() if v == "units")
    x = payload(compact(dict(report=choice)))
    x["choices"][0]["finish_reason"] = "length"
    d = reader.decide(q, x, r)
    assert not d.sql and d.kind == "incomplete" and d.attempted
    x["choices"][0]["finish_reason"] = "stop"
    x["choices"][0]["message"]["meta"] = {"value": 3}
    d = reader.decide(q, x, r)
    assert not d.sql and d.kind == "incomplete" and d.attempted
