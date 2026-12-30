"""Synthetic response controls for the offline participant parser."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial import portable_capture as parser
from trial import portable_requests as source
from trial.framework_compare import ADDITIONAL, body, payload, read_peer
from trial.portable_admission import context
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_path import request
from trial.portable_requests import _terms, schedule
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def _render(job):
    release = binding(job["domain"])
    arm = job["arm"]
    if arm == "native":
        return request(job["question"], release)
    if arm in ADDITIONAL:
        return body(job, profile=source)
    packet = source.peer(job)
    assert packet["context"] == context(release)
    assert _terms(release) in packet["question"]
    return dict(messages=[dict(role="user", content=packet["context"] + "\n" + packet["question"])])


def _batch(arm, jobs, raw, interpreters):
    for job, text in zip(jobs, raw, strict=True):
        yield _render(job), None if arm == "native" else read_peer(text)


def _sample():
    bank = [
        dict(domain=d, index=i, question=f"Validation token {d} / {i}?") for d in DOMAINS for i in range(5)
    ]
    previous = {"old"}
    captures = []
    order = []
    for j in schedule(bank, previous):
        fingerprint = _sha(compact(_render(j)))
        order.append(fingerprint)
        content = '{"missing":"absent fact"}' if j["arm"] == "native" else "REFUSE: absent fact"
        if j["index"] == 0 and j["domain"] == 51:
            if j["arm"] == "native":
                content = '{"rows":{"report":"rows"}}'
            else:
                release = binding(51)
                assert isinstance(release, EventRelease)
                content = "SELECT COUNT(*) FROM " + release.table
        reply = payload(content)
        reply["usage"] = dict(
            total_tokens=30,
            prompt_tokens=20,
            completion_tokens=10,
            prompt_tokens_details=dict(cached_tokens=0),
        )
        captures.append(dict(request=fingerprint, job=_sha(compact(j)), reply=reply, elapsed_ns=420))
    return bank, previous, captures, order


def test_a_full_offline_capture_preserves_every_miss_and_exact_request(monkeypatch):
    monkeypatch.setattr(parser, "batch", _batch)
    bank, previous, captures, order = _sample()
    captures[5].update(error="lost_in_flight", reply=None, elapsed_ns=None)
    captures[6]["reply"]["choices"][0]["finish_reason"] = "length"
    rows = parser.decide(bank, previous, captures, {}, order)
    assert len(rows) == 90 and sum(r["repeat"] for r in rows) == 15
    assert [r["request"] for r in rows] == order
    assert rows[5]["kind"] == "error" and rows[5]["attempted"] is None
    assert rows[6]["kind"] == "incomplete" and not rows[6]["missing"]
    assert all(r["kind"] == "sql" and r["attempted"] for r in rows[:5])
    assert all(r["kind"] == "gap" and not r["attempted"] for r in rows[7:])
    assert all(bool(r.get("operation")) == (r["arm"] == "native" and r["kind"] == "sql") for r in rows)
    assert not any("reply" in r or "content" in r for r in rows)


def test_lost_or_changed_inputs_cannot_drop_or_move_a_turn(monkeypatch):
    monkeypatch.setattr(parser, "batch", _batch)
    bank, previous, captures, order = _sample()
    for changed in (captures[:-1], captures[::-1], [dict(captures[0], job="bad"), *captures[1:]]):
        with pytest.raises(ValueError):
            parser.decide(bank, previous, changed, {}, order)
    with pytest.raises(ValueError):
        parser.decide(bank, previous, captures, {}, order[::-1])
    captures[0]["request"] = order[0] = "a" * 64
    with pytest.raises(ValueError):
        parser.decide(bank, previous, captures, {}, order)


def test_template_fingerprint_checks_before_dispatch():
    bank, previous, captures, order = _sample()
    jobs = schedule(bank, previous)
    bodies = list(map(_render, jobs))
    parser.verify_jobs(jobs, bodies, order)
    bodies[0]["messages"][0]["content"] += " Extra instruction."
    with pytest.raises(ValueError):
        parser.verify_jobs(jobs, bodies, order)
