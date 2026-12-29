"""Multistage trial. Keep the four installed transports and the one-attempt rule.

Only a question and the release can influence the native proposal. The audit
binds accepted choices back to their typed program and statement. No framework
has access to questions other than the one in its current request.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import compose_scope, op_five, paired_five, stage_path
from trial import grounded_five as peers
from trial.end_to_end import ARMS, require
from trial.frame_cardinality import widened
from trial.framework_compare import payload
from trial.integer_policy import envelope
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_score import verify_records
from trial.portable_study import readable
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def native(job: dict) -> dict:
    require(job["arm"] == "native" and not job["skip"])
    q, release = job["question"], binding(job["domain"])
    try:
        body = stage_path.request(q, release)
    except ValueError:
        # Preserve a common-eligible position even if the native place check is stricter.
        # The base renderer rechecks eligibility. Only a skip is possible and earns zero.
        require(stage_path.route(q, release) == "outside")
        body = stage_path._skip_body(q, release)
    require(job["question"] in body["messages"][-1]["content"])
    require(len(compact(body).encode()) <= 8400)
    return peers._locked(body)


def _parse(job: dict, row: dict, reply: dict, parsed: dict | None):
    if job["arm"] != "native":
        return op_five._parse(job, row, reply, parsed)
    require(parsed is None)
    if op_five._secondary(reply):
        op_five._parse(job, row, reply, None)
        require(row["kind"] == "incomplete" and row["sql"] is None)
        row.pop("selection", None)
        return
    q, release = job["question"], binding(job["domain"])
    start = perf_counter_ns()
    if compose_scope.foreign_place(q, release) is not None:
        verdict = stage_path._answer(q, reply, release, stage_path._skip_body(q, release), {})
    else:
        verdict = stage_path.decide(q, reply, release)
    row.update(
        guard_ns=perf_counter_ns() - start,
        kind=verdict.kind,
        attempted=verdict.attempted,
        digest=verdict.digest,
        sql=verdict.sql,
        missing=list(verdict.missing),
    )
    if verdict.kind in {"sql", "gap"}:
        # Only the validated semantic choice is retained, never transport metadata.
        selected = decode_response(envelope(reply)[0] or "")
        require(type(selected) is dict and "sql" not in selected)
        row.update(selected=selected, selection_sha=_sha(compact(selected)))
    if verdict.kind == "sql":
        draft = json.loads(verdict.proposed or "")["sql"]
        plan = stage_path.program(q, reply, release)
        if plan is None:
            raise ValueError("No matching typed program")
        require(plan["sql"] == draft == verdict.sql)
        row.update(draft_sha=_sha(draft), rewritten=False)
        row.update({name: plan[name] for name in ("typed", "roles", "report", "mode")})


def confirmed(row: dict, job: dict):
    """Check all ordinary identities, then bind accepted decisions to their stored choices."""
    if job["arm"] != "native":
        require(not {"selected", "selection_sha", "roles", "mode"}.intersection(row))
        return paired_five.confirmed(row, job)
    require(row["job"] == _sha(compact(job)) and row["request"] == _sha(compact(native(job))))
    require(row["arm"] == job["arm"] and row["domain"] == job["domain"])
    require("operation" not in row and "selection" not in row)
    kind = row["kind"]
    if "malformed_reply_sha" in row:
        require(kind in {"error", "incomplete"} and re.fullmatch(r"[a-f0-9]{64}", row["malformed_reply_sha"]))
    if kind not in {"error", "incomplete"}:
        require(row["text_sha"] == row["digest"])
    keys = {"typed", "roles", "report", "mode", "draft_sha", "rewritten"}
    if kind != "sql":
        require(not keys.intersection(row))
    if kind not in {"sql", "gap"}:
        require(not {"selected", "selection_sha"}.intersection(row))
        return
    q, release = job["question"], binding(job["domain"])
    selected = row["selected"]
    require(
        type(selected) is dict and "sql" not in selected and row["selection_sha"] == _sha(compact(selected))
    )
    response = payload(compact(selected))
    verdict = stage_path.decide(q, response, release)
    require(verdict.kind == kind and verdict.attempted is row["attempted"])
    require(verdict.sql == row["sql"] and list(verdict.missing) == row["missing"])
    if kind == "gap":
        require(row["attempted"] is False and len(row["missing"]) == 1)
        return
    plan = stage_path.program(q, response, release)
    if plan is None:
        raise ValueError("Unbound proposal")
    require(row["attempted"] is True and row["rewritten"] is False)
    require(all(compact(row[k]) == compact(plan[k]) for k in ("typed", "roles", "report", "mode")))
    require(plan["sql"] == row["sql"] == widened(row["typed"], release))
    require(row["draft_sha"] == _sha(row["sql"]))


def confirm_all(jobs: list[dict], rows: list[dict]):
    verify_records(jobs, rows)
    for job, row in zip(jobs, rows, strict=True):
        confirmed(row, job)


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
            text = None if arm == "native" else op_five._peer_text(replies[i])
            texts.append(text or "REFUSE: unavailable")
        pairs = _batch(arm, part, texts, interpreters)
        for i, (body, parsed) in zip(positions, pairs, strict=True):
            require(_sha(compact(body)) == pins[i])
            job, row, reply = jobs[i], rows[i], replies[i]
            if reply is None:
                continue
            _parse(job, row, reply, parsed)
    confirm_all(jobs, rows)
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
