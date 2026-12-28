"""One native-only development pass over known meanings with independent wording.

This harness cannot score or promote a configuration. Callers must lock the
source and request identities before generating any response.
"""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter_ns

from trial import field_path
from trial.end_score import classify
from trial.end_to_end import _save, require
from trial.grounded_five import _locked, send
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_study import prefix, readable
from trial.portable_truth import BASE
from trial.postgres_load import _sha
from trial.semantic_inputs import ROOT
from trial.suggestion_catalog import compact


def registered() -> tuple[list[dict], list[dict], dict]:
    bank = BASE / "docs/trials/T-001/relational-clauses/language-questions.json"
    raw = bank.read_text(encoding="utf-8")
    require(_sha(raw) == "e956c5ec65b43a3814a1a46bc8bd2b9410ae632626643994b33477c7c356b135")
    jobs = [dict(item, arm="native", repeat=False) for item in json.loads(raw)]
    bodies = [_locked(field_path.request(j["question"], binding(j["domain"]))) for j in jobs]
    order = [_sha(compact(body)) for body in bodies]
    require(len(jobs) == len(set(order)) == 21)
    modules = ["field_path", "field_groups", "field_interval", "field_predicates", "field_calibration"]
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
        choice = field_path.decide(job["question"], checked["reply"], binding(job["domain"]))
        row.update(
            guard_ns=perf_counter_ns() - start,
            kind=choice.kind,
            attempted=choice.attempted,
            digest=choice.digest,
            sql=choice.sql,
            missing=list(choice.missing),
        )
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
    row.update(status=classify(row, gaps[str(job["domain"])])["status"], variant=job["variant"])
    return row


def collect(out: Path, pins: dict):
    require((out / "requests.json").is_file())
    jobs, _, done = prepare(out, pins)
    require(len(done) == len(jobs))
    return [record(j, log, pin) for j, log, pin in zip(jobs, done, pins["order"], strict=True)]
