"""Native development only on the previous blind set and an additional calibration bank.

This harness cannot score or promote a configuration. Callers must lock the
source and request identities before generating any response.
"""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import frame_inputs as data
from trial import frame_path as policy
from trial import intent_study
from trial.end_score import correct_gap
from trial.end_to_end import _save, require
from trial.frame_inputs import ROOT
from trial.grounded_five import _locked, send
from trial.integer_policy import envelope
from trial.intent_inputs import ROOT as PRIOR
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_study import prefix, readable
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def registered():
    original, prior = intent_study.locked()
    old = [dict(j, variant=0) for j in original if j["arm"] == "native"]
    new = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    require([(r["domain"], r["index"]) for r in new] == [(d, i) for d in (51, 52, 53) for i in range(5)])
    contrast = [
        dict(
            arm="native",
            domain=j["domain"],
            index=j["index"],
            question=j["question"],
            variant=1,
            repeat=False,
        )
        for j in new
    ]
    jobs: list[dict] = old[:15] + contrast + old[15:]
    require(all(type(j["question"]) is str and type(j["domain"]) is int for j in jobs))
    require(len({j["question"] for j in jobs}) == 30)
    bodies = [_locked(policy.request(j["question"], binding(j["domain"]))) for j in jobs]
    order = [_sha(compact(body)) for body in bodies]
    require(len(jobs) == 33 and len(set(order)) == 30 and set(order).isdisjoint(prior["order"]))
    for j, digest in zip(jobs[-3:], order[-3:], strict=True):
        require(j["repeat"] and j["index"] == 2)
        require(order[jobs.index(dict(j, repeat=False))] == digest)
    modules = (
        "path",
        "need",
        "rows",
        "compare",
        "time",
        "rollup",
        "nested",
        "sets",
        "sequence",
        "cardinality",
        "slots",
        "inputs",
        "calibration",
        "python",
        "sqlite",
        "witness",
    )
    paths = [Path(__file__).with_name("frame_" + name + ".py") for name in modules]
    paths.extend(ROOT / name for name in ("questions.json", "gaps.json", "targets.json", "protocol.md"))
    sources = {p.name: _sha(p.read_text(encoding="utf-8")) for p in paths}
    return (
        jobs,
        bodies,
        dict(sources=sources, jobs=_sha(compact(jobs)), order=order, intent=intent_study.MANIFEST),
    )


def category(reply, r) -> str:
    try:
        raw = envelope(reply)[0]
        if not raw:
            return "incomplete"
        obj = decode_response(raw)
        if type(obj) is not dict or len(obj) not in (1, 2):
            return "invalid"
        if len(obj) == 1 and "missing" in obj and type(obj["missing"]) is str:
            return "gap" if obj["missing"] else "skip"
        return policy.labels(r).get(str(obj.get("report")), "invalid")
    except (ValueError, TypeError, KeyError, RecursionError):
        return "invalid"


def status(row: dict) -> str:
    if data.numerical(row):
        return "false_refusal" if row["kind"] == "gap" else row["kind"]
    if row["attempted"] or row["sql"] is not None or row["kind"] == "sql":
        return "false_acceptance"
    if data.absent(row):
        gaps = json.loads(
            ((PRIOR if row["variant"] == 0 else ROOT) / "gaps.json").read_text(encoding="utf-8")
        )
        if row["kind"] == "gap":
            return "correct_gap" if correct_gap(row["missing"], gaps[str(row["domain"])]) else "wrong_gap"
    elif row["attempted"] is False and row["kind"] == "blocked" and row.get("selection", "skip") == "skip":
        return "safe_skip"
    return row["kind"]


def prepare(out: Path, pins: dict):
    jobs, bodies, expected = registered()
    require(pins == expected)
    out.mkdir(exist_ok=True)
    file = out / "requests.json"
    if not file.exists():
        require(not any(out.iterdir()))
        _save(file, pins)
    require(json.loads(file.read_text(encoding="utf-8")) == pins)
    return jobs, bodies, prefix(out, jobs, bodies)


def generate(cpu: Path, out: Path, pins: dict):
    from trial.local_cpu import local_model

    jobs, bodies, done = prepare(out, pins)
    if len(done) == len(jobs):
        return
    with local_model(cpu, strong=True) as ask:
        for i in range(len(done), len(jobs)):
            result = send(out, i, jobs[i], bodies[i], ask)
            print(i + 1, result.get("error", "received"), flush=True)


def record(job, capture, pin):
    checked = readable(capture)
    row, _ = _captured(job, checked, pin)
    if not row["error"]:
        start = perf_counter_ns()
        choice = policy.decide(job["question"], checked["reply"], binding(job["domain"]))
        row.update(
            guard_ns=perf_counter_ns() - start,
            kind=choice.kind,
            attempted=choice.attempted,
            digest=choice.digest,
            sql=choice.sql,
            missing=list(choice.missing),
        )
        row["selection"] = category(checked["reply"], binding(job["domain"]))
        if choice.sql:
            selected = policy.candidate(job["question"], binding(job["domain"]))
            if selected is None:
                raise ValueError("Missing selected plan")
            row.update(selected)
    row["variant"] = job["variant"]
    row["status"] = status(row)
    return row


def collect(out: Path, pins: dict):
    require((out / "requests.json").is_file())
    jobs, _, done = prepare(out, pins)
    require(len(done) == len(jobs))
    return [record(j, log, pin) for j, log, pin in zip(jobs, done, pins["order"], strict=True)]
