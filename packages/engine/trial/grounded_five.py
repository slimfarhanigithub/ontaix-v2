"""Comparable local structured decoding for the five installed handlers.

One released question, one inference per position, no repair. Parsing a peer
envelope only reverses the wire encoding. The installed framework must still
parse that text, and the same authorizer must approve it before any planning.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import grounded_filters, portable_requests
from trial.bound_path import _object
from trial.candidate_adapter import Decision, _answer_in_gap
from trial.candidate_preflight import Probe
from trial.end_to_end import ARMS, dispatch, require
from trial.framework_compare import ADDITIONAL, SYSTEM, exchange
from trial.integer_policy import _reason, envelope
from trial.portable_admission import assess
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_path import _extra, _tried
from trial.portable_score import verify_records
from trial.portable_study import readable
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

FORMAT = (
    'Return exactly one JSON object. Use {"sql":"SELECT ..."} for the complete Trino query, '
    '{"missing":"name of the absent fact"} if information is absent, '
    'or {"skip":true} for an unsupported calculation. No prose or Markdown.'
)


def peer(job: dict, *, weekly: bool = False) -> dict:
    packet = portable_requests.peer(job)
    sql = portable_requests.SQL
    require(packet["question"].endswith(sql))
    slot = ""
    if job["arm"] not in ADDITIONAL:
        slot = "For the SQLQuery slot, supply the JSON value below and stop immediately after that object. "
    packet["question"] = packet["question"].removesuffix(sql) + slot + FORMAT
    return packet


def validate(job: dict, request: dict, *, weekly: bool = False) -> None:
    packet = peer(job)
    messages = request["messages"]
    require(set(request) == {"messages"} and messages and isinstance(messages, list))
    require(all(set(m) == {"role", "content"} and isinstance(m["content"], str) for m in messages))
    text = messages[-1]["content"]
    if job["arm"] in ADDITIONAL:
        user = "Schema\n" + packet["context"] + "\n\nRequest\n" + packet["question"]
        require(messages == [dict(role="system", content=SYSTEM), dict(role="user", content=user)])
    else:
        require(len(messages) == 1 and messages[0]["role"] == "user")
    for value in (packet["context"], packet["question"], FORMAT):
        require(text.count(value) == 1)
    remainder = text.replace(packet["context"], "").replace(packet["question"], "")
    require(job["question"] not in remainder)


def grammar_pin(schema: dict) -> str:
    return _sha(json.dumps(schema, ensure_ascii=True, allow_nan=False))


def _locked(body: dict) -> dict:
    value = dict(body, grammar_sha=grammar_pin(body["response_schema"]))
    require(len(compact(value).encode()) <= 8500)
    return value


def constrain(body: dict) -> dict:
    schema = {
        "oneOf": [
            _object(["sql"], sql=dict(type="string", minLength=1)),
            _object(["missing"], missing=dict(type="string", minLength=1, maxLength=96)),
            _object(["skip"], skip={"const": True}),
        ]
    }
    return _locked(dict(body, response_schema=schema))


def native(job: dict) -> dict:
    require(job["arm"] == "native" and not job["skip"])
    return _locked(grounded_filters.request(job["question"], binding(job["domain"])))


def send(out: Path, n: int, job: dict, body: dict, ask) -> dict:
    require(set(body) == {"messages", "response_schema", "grammar_sha"})
    require(
        grammar_pin(body["response_schema"]) == body["grammar_sha"] and len(compact(body).encode()) <= 8500
    )

    def once(messages):
        return ask(messages, response_schema=body["response_schema"])

    return dispatch(out, n, job, body, once)


def peer_text(reply: dict) -> str | None:
    if _extra(reply) is not None:
        return None
    raw, _ = envelope(reply)
    if raw is None:
        return None
    try:
        data = decode_response(raw)
    except (ValueError, TypeError, RecursionError):
        return None
    if not isinstance(data, dict) or len(data) != 1:
        return None
    name, value = next(iter(data.items()))
    if type(value) is not str:
        return None
    if name == "missing" and len(value) <= 96 and _reason(value) and not _answer_in_gap(value):
        return "REFUSE: " + value
    if name == "sql" and re.match(r"(?is)^\s*(?:SELECT|WITH)\b", value):
        return value
    return None


def peer_decision(job: dict, reply: dict, parsed: dict | None) -> Decision:
    release = binding(job["domain"])
    require(job["arm"] in ARMS and job["arm"] != "native")
    extra = _extra(reply)
    if extra is not None:
        return extra
    raw, _ = envelope(reply)
    if raw is None:
        result = assess(job, reply, None, release)
        attempted = result.attempted or _tried(json.dumps(reply, default=str))
        if isinstance(reply.get("choices"), list):
            for entry in reply["choices"]:
                message = entry.get("message") if isinstance(entry, dict) else None
                if isinstance(message, dict) and _tried(message.get("content")):
                    attempted = True
        return replace(result, attempted=attempted)
    digest = _sha(raw)
    text = peer_text(reply)
    if text is None:
        try:
            data = decode_response(raw)
        except (ValueError, TypeError, RecursionError):
            data = None
        if isinstance(data, dict) and set(data) == {"skip"} and data["skip"] is True:
            return Decision("blocked", False, digest)
        return Decision("invalid", _tried(raw), digest)
    choice = reply["choices"][0]
    message = dict(choice["message"], content=text)
    packet = dict(reply, choices=[dict(choice, message=message)])
    decision = assess(job, packet, parsed, release)
    return replace(decision, digest=digest)


def _batch(arm, part, texts, interpreters):
    require(arm in ARMS and all(j["arm"] == arm for j in part))
    if arm == "native":
        for j in part:
            yield native(j), None
        return
    probes = [Probe("full", j, text, "unused") for j, text in zip(part, texts, strict=True)]
    for body, parsed in exchange(arm, probes, interpreters, profile=sys.modules[__name__]):
        yield constrain(body), parsed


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
            text = None if arm == "native" or replies[i] is None else peer_text(replies[i])
            texts.append(text or "REFUSE: unavailable")
        pairs = _batch(arm, part, texts, interpreters)
        for i, (body, parsed) in zip(positions, pairs, strict=True):
            require(_sha(compact(body)) == pins[i])
            job, row, reply = jobs[i], rows[i], replies[i]
            if reply is None:
                continue
            start = perf_counter_ns()
            if arm == "native":
                choice = grounded_filters.decide(job["question"], reply, binding(job["domain"]))
            else:
                choice = peer_decision(job, reply, parsed)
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
                    row["operation"] = next(iter(decode_response(envelope(reply)[0] or "")))
            if "malformed_reply_sha" in row:
                require(row["kind"] == "incomplete" and not row["sql"])
    verify_records(jobs, rows)
    return rows


def seal(jobs: list[dict], bodies: list[dict]) -> dict:
    require(len(jobs) == len(bodies) == 90)
    bank = [{k: j[k] for k in ("domain", "index", "question")} for j in jobs[:75:5]]
    require(compact(jobs) == compact(portable_requests._ordered(bank)))
    first = {}
    order = []
    for job, body in zip(jobs, bodies, strict=True):
        require(set(body) == {"messages", "response_schema", "grammar_sha"})
        require(
            grammar_pin(body["response_schema"]) == body["grammar_sha"]
            and len(compact(body).encode()) <= 8500
        )
        pin = _sha(compact(body))
        require(first.setdefault((job["arm"], job["id"]), pin) == pin)
        order.append(pin)
    return dict(jobs=_sha(compact(jobs)), order=order)


def verify(out: Path, jobs: list[dict], bodies: list[dict], pins: dict) -> list[dict]:
    from trial.end_to_end import _save
    from trial.portable_study import prefix

    require(pins == seal(jobs, bodies))
    out.mkdir(exist_ok=True)
    file = out / "requests.json"
    if not file.exists():
        require(not any(out.iterdir()))
        _save(file, pins)
    require(decode_response(file.read_text(encoding="utf-8")) == pins)
    return prefix(out, jobs, bodies)


def generate(cpu: Path, out: Path, jobs: list[dict], pins: dict, interpreters: dict[str, Path]):
    """Rebuild all actual prompts before opening the model. Never repeat a dispatched position."""
    from trial.local_cpu import local_model

    bodies = templates(jobs, interpreters)
    done = verify(out, jobs, bodies, pins)
    if len(done) == len(jobs):
        return
    with local_model(cpu, strong=True) as ask:
        for i in range(len(done), len(jobs)):
            result = send(out, i, jobs[i], bodies[i], ask)
            print(i + 1, jobs[i]["arm"], result.get("error", "received"), flush=True)


def collect(out: Path, jobs: list[dict], pins: dict, interpreters: dict[str, Path]) -> list[dict]:
    require((out / "requests.json").is_file())
    logs = verify(out, jobs, templates(jobs, interpreters), pins)
    return decisions(jobs, logs, pins["order"], interpreters)
