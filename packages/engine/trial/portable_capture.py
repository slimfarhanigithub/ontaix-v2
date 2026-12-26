"""Join one frozen schedule to five installed handlers and the common proposal guard.

No references, source data or inference in this phase. Dispatch and capture
use the same exclusive markers as the first full-process comparison.
"""

from __future__ import annotations

import json
from collections.abc import Set
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial.answer_prompts import transport
from trial.end_to_end import ARMS, require
from trial.integer_policy import envelope
from trial.local_generation import validate as validate_usage
from trial.portable_admission import assess
from trial.portable_fixtures import binding
from trial.portable_path import decide as native_decision
from trial.portable_requests import batch, schedule, validate
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def verify_jobs(jobs: list[dict], bodies: list[dict], order: list[str]) -> None:
    require(len(jobs) == len(order) == len(bodies) == 90)
    for job, body, pin in zip(jobs, bodies, order, strict=True):
        validate(job, body)
        require(_sha(compact(body)) == pin)


def _captured(job: dict, capture: dict, pin: str) -> tuple[dict, dict | None]:
    require(capture["job"] == _sha(compact(job)) and capture["request"] == pin)
    row = {k: job[k] for k in ("arm", "domain", "repeat", "index")}
    ns = capture["elapsed_ns"]
    error = capture.get("error")
    row.update(
        job=capture["job"],
        request=pin,
        elapsed_ns=ns,
        error=error,
        kind="error",
        attempted=None,
        tokens=None,
        sql=None,
        missing=[],
        digest=None,
        text_sha=None,
        finish=None,
    )
    require((type(ns) is int and ns > 0) or (ns is None and error == "lost_in_flight"))
    if error is not None:
        require(type(error) is str and bool(error))
        return row, None
    reply = capture["reply"]
    validate_usage(reply)
    choice = reply["choices"][0]
    content = choice["message"].get("content")
    usage = reply["usage"]
    row.update(
        text_sha=_sha(content) if isinstance(content, str) else None,
        finish=choice["finish_reason"],
        tokens=[usage["prompt_tokens"], usage["completion_tokens"]],
    )
    return row, transport(reply, job["arm"])


def _parse(job: dict, reply: dict, peer: dict | None, row: dict) -> None:
    start = perf_counter_ns()
    release = binding(job["domain"])
    if job["arm"] == "native":
        require(peer is None)
        decision = native_decision(job["question"], reply, release)
    else:
        decision = assess(job, reply, peer, release)
    # This stage measures decision processing. Handler parsing and report
    # extraction have independent overhead and are outside this interval.
    elapsed = perf_counter_ns() - start
    if job["arm"] == "native" and decision.sql is not None:
        data = decode_response(envelope(reply)[0] or "")
        (operation,) = data
        require(operation in {"rows", "compare", "program"})
        row["operation"] = operation
    if decision.sql is not None:
        proposal = json.loads(decision.proposed or "")["sql"]
        require(type(proposal) is str)
        row.update(draft_sha=_sha(proposal), rewritten=proposal != decision.sql)
    row.update(
        guard_ns=elapsed,
        kind=decision.kind,
        attempted=decision.attempted,
        digest=decision.digest,
        sql=decision.sql,
        missing=list(decision.missing),
    )


def decide(
    bank: list[dict],
    previous: Set[str],
    captures: list[dict],
    interpreters: dict[str, Path],
    order: list[str],
) -> list[dict]:
    jobs = schedule(bank, previous)
    require(len(jobs) == len(captures) == len(order))
    records = []
    responses = []
    for job, capture, pin in zip(jobs, captures, order, strict=True):
        row, response = _captured(job, capture, pin)
        records.append(row)
        responses.append(response)
    for arm in ARMS:
        positions = [i for i, j in enumerate(jobs) if j["arm"] == arm]
        tasks = [jobs[i] for i in positions]
        messages = []
        for i in positions:
            response = responses[i]
            raw = envelope(response)[0] if response is not None else None
            # Mandatory transport slot. The original missing/incomplete envelope
            # takes precedence over this filler and earns no refusal credit.
            messages.append(raw or "REFUSE: unavailable")
        pairs = batch(arm, tasks, messages, interpreters)
        for i, (body, peer) in zip(positions, pairs, strict=True):
            validate(jobs[i], body)
            require(_sha(compact(body)) == order[i])
            response = responses[i]
            if response is not None:
                _parse(jobs[i], response, peer, records[i])
    return records
