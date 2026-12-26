"""Native development only on two complete previously tested question banks.

This harness cannot score or promote a configuration. Callers must lock the
source and request identities before generating any response.
"""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter_ns

from trial import field_calibration, mention_path, role_inputs, role_study
from trial.end_score import classify
from trial.end_to_end import _save, require
from trial.grounded_five import _locked, send
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_study import prefix, readable
from trial.postgres_load import _sha
from trial.semantic_inputs import ROOT
from trial.suggestion_catalog import compact


def registered():
    role_study.locked()
    first, _, past = field_calibration.registered()
    second, old = role_inputs.registered()
    jobs = first + [
        dict(
            arm="native",
            repeat=j["repeat"],
            variant=2,
            question=j["question"],
            domain=j["domain"],
            index=j["index"],
        )
        for j in second
        if j["arm"] == "native"
    ]
    bodies = [_locked(mention_path.request(j["question"], binding(j["domain"]))) for j in jobs]
    order = [_sha(compact(body)) for body in bodies]
    require(len(jobs) == 39 and len(set(order)) == 36)
    require(set(order).isdisjoint(past["order"] + old["order"]))
    for j, digest in zip(jobs[-3:], order[-3:], strict=True):
        require(j["repeat"] and j["index"] == 2)
        require(order[jobs.index(dict(j, repeat=False))] == digest)
    modules = [
        "mention_path",
        "mention_rows",
        "mention_compare",
        "mention_time",
        "mention_calibration",
        "role_study",
        "role_inputs",
        "field_replay",
    ]
    paths = [Path(__file__).with_name(k + ".py") for k in modules]
    sources = {p.name: _sha(p.read_text(encoding="utf-8")) for p in paths}
    return jobs, bodies, dict(sources=sources, jobs=_sha(compact(jobs)), order=order)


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
        choice = mention_path.decide(job["question"], checked["reply"], binding(job["domain"]))
        row.update(
            guard_ns=perf_counter_ns() - start,
            kind=choice.kind,
            attempted=choice.attempted,
            digest=choice.digest,
            sql=choice.sql,
            missing=list(choice.missing),
        )
        if choice.sql:
            selected = mention_path.candidate(job["question"], binding(job["domain"]))
            if selected is None:
                raise ValueError("Missing selected plan")
            row.update(selected)
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
    row.update(status=classify(row, gaps[str(job["domain"])])["status"], variant=job["variant"])
    return row


def collect(out: Path, pins: dict):
    require((out / "requests.json").is_file())
    jobs, _, done = prepare(out, pins)
    require(len(done) == len(jobs))
    return [record(j, log, pin) for j, log, pin in zip(jobs, done, pins["order"], strict=True)]
