"""Opt-in native verifier paired with four unchanged installed peer handlers.

Keep the historical handlers frozen. Store only a validated typed program for
native SQL so the audited execution can be rebuilt without raw model output.
"""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import grounded_five as peers
from trial import role_path
from trial.end_to_end import ARMS, require
from trial.integer_policy import envelope
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_score import verify_records
from trial.portable_study import readable
from trial.postgres_load import _sha
from trial.relation_program import widened
from trial.suggestion_catalog import compact


def native(job: dict) -> dict:
    require(job["arm"] == "native" and not job["skip"])
    return peers._locked(role_path.request(job["question"], binding(job["domain"])))


def typed(job: dict, reply: dict, sql: str) -> dict:
    raw, _ = envelope(reply)
    obj = decode_response(raw or "")
    require(type(obj) is dict and len(obj) == 1)
    operation, spec = next(iter(obj.items()))
    r = binding(job["domain"])
    plan = role_path._build(role_path._normalized(job["question"]), r, operation, spec)
    require(widened(plan, r) == sql)
    return dict(operation=operation, typed=plan)


def _batch(arm, part, texts, interpreters):
    if arm == "native":
        for job in part:
            yield native(job), None
    else:
        yield from peers._batch(arm, part, texts, interpreters)


def templates(jobs: list[dict], interpreters: dict[str, Path]) -> list[dict]:
    require(len(jobs) == 90)
    bodies = {}
    for arm in ARMS:
        part = [j for j in jobs if j["arm"] == arm]
        require(len(part) == 18)
        pairs = _batch(arm, part, ["REFUSE: unavailable"] * len(part), interpreters)
        for job, (body, _) in zip(part, pairs, strict=True):
            require(bodies.setdefault((arm, job["id"]), body) == body)
    return [bodies[j["arm"], j["id"]] for j in jobs]


def decisions(
    jobs: list[dict], captures: list[dict], pins: list[str], interpreters: dict[str, Path]
) -> list[dict]:
    require(len(jobs) == len(captures) == len(pins) == 90)
    rows = []
    replies = []
    for job, capture, pin in zip(jobs, captures, pins, strict=True):
        prepared = readable(capture)
        row, _ = _captured(job, prepared, pin)
        if prepared is not capture:
            row["malformed_reply_sha"] = _sha(compact(capture["reply"]))
        rows.append(row)
        # Compare exactly what arrived on the wire, without code fence repair.
        replies.append(None if row["error"] else prepared["reply"])
    for arm in ARMS:
        positions = [i for i, j in enumerate(jobs) if j["arm"] == arm]
        part = [jobs[i] for i in positions]
        texts = []
        for i in positions:
            text = None if arm == "native" or replies[i] is None else peers.peer_text(replies[i])
            texts.append(text or "REFUSE: unavailable")
        pairs = _batch(arm, part, texts, interpreters)
        for i, (body, parsed) in zip(positions, pairs, strict=True):
            require(_sha(compact(body)) == pins[i])
            job, row, reply = jobs[i], rows[i], replies[i]
            if reply is None:
                continue
            start = perf_counter_ns()
            if arm == "native":
                choice = role_path.decide(job["question"], reply, binding(job["domain"]))
            else:
                choice = peers.peer_decision(job, reply, parsed)
            row.update(
                guard_ns=perf_counter_ns() - start,
                kind=choice.kind,
                attempted=choice.attempted,
                digest=choice.digest,
                sql=choice.sql,
                missing=list(choice.missing),
            )
            if choice.sql is not None:
                draft = json.loads(choice.proposed or "")["sql"]
                row.update(draft_sha=_sha(draft), rewritten=draft != choice.sql)
                if arm == "native":
                    row.update(typed(job, reply, choice.sql))
            if "malformed_reply_sha" in row:
                require(row["kind"] == "incomplete" and not row["sql"])
    verify_records(jobs, rows)
    return rows


def generate(cpu: Path, out: Path, jobs: list[dict], pins: dict, interpreters: dict[str, Path]):
    """Rebuild all actual prompts before opening the model. Never repeat a dispatched position."""
    from trial.local_cpu import local_model

    bodies = templates(jobs, interpreters)
    done = peers.verify(out, jobs, bodies, pins)
    if len(done) == len(jobs):
        return
    with local_model(cpu, strong=True) as ask:
        for i in range(len(done), len(jobs)):
            result = peers.send(out, i, jobs[i], bodies[i], ask)
            print(i + 1, jobs[i]["arm"], result.get("error", "received"), flush=True)


def collect(out: Path, jobs: list[dict], pins: dict, interpreters: dict[str, Path]) -> list[dict]:
    require((out / "requests.json").is_file())
    logs = peers.verify(out, jobs, templates(jobs, interpreters), pins)
    return decisions(jobs, logs, pins["order"], interpreters)
