"""Multistage trial on the span candidate path. Keep the four installed transports and the one-attempt rule.

Only a question and the release can influence the native proposal. The audit
binds accepted choices back to their typed program and statement. No framework
has access to questions other than the one in its current request.
"""

from __future__ import annotations

import json
import re
from itertools import product
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import compose_scope, op_five, paired_five, synth_path
from trial import grounded_five as peers
from trial import span_evidence_choice_path as path
from trial.end_to_end import ARMS, require
from trial.framework_compare import payload
from trial.integer_policy import envelope
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_score import verify_records
from trial.portable_study import readable
from trial.postgres_load import _sha
from trial.span_staged_plan import widened
from trial.suggestion_catalog import compact

_PLAN = ("typed", "roles", "report", "mode")
_MOST = 512
_UNBOUND = (ValueError, TypeError, KeyError, IndexError, RecursionError, AttributeError)


def native(job: dict) -> dict:
    require(job["arm"] == "native" and not job["skip"])
    q, release = job["question"], binding(job["domain"])
    body = path.request(q, release)
    require(type(body) is dict and set(body) == {"messages", "response_schema"})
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
    if outside(q, release):
        # Only a skip is possible and earns zero: the request binds no calculation and no name.
        verdict = synth_path._answer(q, reply, release, synth_path.Offer("options", path.request(q, release)))
    else:
        verdict = path.decide(q, reply, release)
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
        plan = path.program(q, reply, release)
        if plan is None:
            raise ValueError("No matching typed program")
        require(plan["sql"] == draft == verdict.sql)
        require(all(plan.get(name) is not None for name in _PLAN))
        row.update(draft_sha=_sha(draft), rewritten=False)
        row.update({name: plan[name] for name in _PLAN})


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
    keys = {*_PLAN, "draft_sha", "rewritten"}
    if kind != "sql":
        require(not keys.intersection(row))
    if kind not in {"sql", "gap"}:
        require(not {"selected", "selection_sha"}.intersection(row))
        return
    q, release = job["question"], binding(job["domain"])
    # A place outside the release admits neither a calculation nor a named gap.
    require(not outside(q, release))
    selected = row["selected"]
    require(
        type(selected) is dict and "sql" not in selected and row["selection_sha"] == _sha(compact(selected))
    )
    response = payload(compact(selected))
    verdict = path.decide(q, response, release)
    require(verdict.kind == kind and verdict.attempted is row["attempted"])
    require(verdict.sql == row["sql"] and list(verdict.missing) == row["missing"])
    if kind == "gap":
        require(row["attempted"] is False and len(row["missing"]) == 1)
        return
    plan = path.program(q, response, release)
    if plan is None:
        raise ValueError("Unbound proposal")
    require(row["attempted"] is True and row["rewritten"] is False)
    require(all(row[k] is not None and compact(row[k]) == compact(plan[k]) for k in _PLAN))
    require(plan["sql"] == row["sql"] == widened(row["typed"], release))
    require(row["draft_sha"] == _sha(row["sql"]))


def confirm_all(jobs: list[dict], rows: list[dict]):
    verify_records(jobs, rows)
    for job, row in zip(jobs, rows, strict=True):
        confirmed(row, job)


def outside(question: str, release) -> bool:
    """Whether a question names a place outside the release.

    A word in the position of a place counts only when the native request then offers the skip
    alone. A sentence about the whole of the released places is offered its calculation and is
    read as any other question.
    """
    if compose_scope.foreign_place(question, release) is None:
        return False
    return _skip_only(path.request(question, release))


def preflight(jobs: list[dict]) -> dict:
    """Decide and confirm every reply the native grammar of each question lists by value.

    No model is involved. The totals name no question and no decision: positions checked,
    replies enumerated, branches left open because they hold free text, and branches whose
    listed replies exceed the bound. A reply that the parser or the audit cannot bind raises
    with the indices of its positions, before any request leaves.
    """
    totals = dict(positions=0, replies=0, open=0, oversized=0, failures=0)
    failed = []
    for n, job in enumerate(jobs):
        if job["arm"] != "native" or job["repeat"]:
            continue
        totals["positions"] += 1
        body = native(job)
        replies, unbounded, oversized = _bounded(body)
        totals["replies"] += len(replies)
        totals["open"] += unbounded
        totals["oversized"] += oversized
        for message in replies:
            raw = compact(message)
            row = dict(
                job=_sha(compact(job)),
                request=_sha(compact(body)),
                text_sha=_sha(raw),
                arm="native",
                domain=job["domain"],
            )
            try:
                _parse(job, row, payload(raw), None)
                confirmed(row, job)
            except _UNBOUND:
                totals["failures"] += 1
                if n not in failed:
                    failed.append(n)
    if failed:
        raise ValueError(f"Unbound native replies {compact(totals)} at positions {failed}")
    return totals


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


def _skip_only(body: dict) -> bool:
    branches = body["response_schema"].get("oneOf")
    return type(branches) is list and [set(b.get("properties", {})) for b in branches] == [{"skip"}]


def _bounded(body: dict) -> tuple[list[dict], int, int]:
    """Every reply a grammar lists by value, its open branches and its branches over the bound."""
    replies: list[dict] = []
    unbounded = oversized = 0
    for branch in body["response_schema"]["oneOf"]:
        size = _size(branch)
        if size is None:
            unbounded += 1
        elif size > _MOST:
            oversized += 1
        else:
            replies.extend(_values(branch))
    return replies, unbounded, oversized


def _size(spec: object) -> int | None:
    """How many values a schema node lists: a constant, an enumeration, or an object whose every
    property is required and listed. None for a node that admits free text."""
    if type(spec) is not dict:
        return None
    if "const" in spec:
        return 1
    if type(spec.get("enum")) is list:
        return len(spec["enum"])
    properties = spec.get("properties")
    if spec.get("type") != "object" or type(properties) is not dict or not properties:
        return None
    if spec.get("additionalProperties") is not False or set(spec.get("required", ())) != set(properties):
        return None
    total = 1
    for inner in properties.values():
        size = _size(inner)
        if size is None:
            return None
        total *= size
    return total


def _values(spec: dict) -> list:
    """The values of a node that `_size` counts."""
    if "const" in spec:
        return [spec["const"]]
    if type(spec.get("enum")) is list:
        return list(spec["enum"])
    names = list(spec["properties"])
    parts = [_values(spec["properties"][name]) for name in names]
    return [dict(zip(names, combo, strict=True)) for combo in product(*parts)]
