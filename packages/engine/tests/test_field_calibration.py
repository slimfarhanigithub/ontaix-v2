"""No model or data connection in these checks."""

import json
from pathlib import Path

import pytest

from trial import field_calibration as study
from trial.framework_compare import payload
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def test_registration_keeps_every_development_request():
    jobs, bodies, pins = study.registered()
    assert len(jobs) == len(bodies) == len(pins["order"]) == 21
    assert len(set(pins["order"])) == 21
    assert pins["jobs"] == _sha(compact(jobs))
    for j, b, p in zip(jobs, bodies, pins["order"], strict=True):
        assert json.loads(b["messages"][-1]["content"].splitlines()[-1])["question"] == j["question"]
        assert p == _sha(compact(b))
        assert set(b) == {"messages", "response_schema", "grammar_sha"}
        assert not any(w in compact(b) for w in ("witness", "expected", "variant", "answer_key"))


def test_no_retry_of_dispatched_or_interrupted_positions(tmp_path: Path):
    jobs, bodies, pins = study.registered()
    with pytest.raises(ValueError):
        study.prepare(tmp_path, dict(pins, jobs="1" * 64))
    assert not list(tmp_path.iterdir())
    assert len(study.prepare(tmp_path, pins)[-1]) == 0
    (tmp_path / "000.sent").write_text(json.dumps(dict(job=_sha(compact(jobs[0])), request=pins["order"][0])))
    done = study.prepare(tmp_path, pins)[-1]
    assert len(done) == 1 and done[0]["error"] == "lost_in_flight"
    with pytest.raises(ValueError):
        study.collect(tmp_path, pins)
    (tmp_path / "002.sent").write_text("{}")
    with pytest.raises(ValueError):
        study.prepare(tmp_path, pins)


def test_absent_fact_attempt_flagged_even_if_blocked():
    jobs, bodies, pins = study.registered()
    j = jobs[6]
    assert j["index"] == 4
    reply = payload('{"groups":{}}')
    reply["usage"] = dict(
        prompt_tokens=30, completion_tokens=8, total_tokens=38, prompt_tokens_details=dict(cached_tokens=0)
    )
    capture = dict(job=_sha(compact(j)), request=pins["order"][6], elapsed_ns=45, reply=reply)
    row = study.record(j, capture, pins["order"][6])
    assert not row["sql"] and row["attempted"]
    assert row["status"] == "false_acceptance"
