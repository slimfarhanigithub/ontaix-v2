"""Isolate the five transports from question registration and grading.

Keep the peer prompts and guards intact. Derive native choices from the
released vocabulary and original question, never a case index or answer.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import frame_need, frame_path, paired_five
from trial import grounded_five as peers
from trial.business_output import _extra_content
from trial.candidate_adapter import Decision
from trial.clause_wire import single_channel
from trial.end_to_end import ARMS, require
from trial.frame_cardinality import widened
from trial.integer_policy import envelope
from trial.mention_path import _embedded, _metadata
from trial.portable_capture import _captured
from trial.portable_fixtures import binding
from trial.portable_score import verify_records
from trial.portable_study import readable
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def native(job: dict) -> dict:
    require(job["arm"] == "native" and not job["skip"])
    return peers._locked(frame_path.request(job["question"], binding(job["domain"])))


def _selection(reply, release) -> str:
    """Retain closed categories for analysis, including mismatches and invalid replies."""
    if not single_channel(reply):
        return "incomplete"
    try:
        raw = envelope(reply)[0]
        if not raw:
            return "incomplete"
        obj = decode_response(raw)
        if type(obj) is not dict or len(obj) not in (1, 2):
            return "invalid"
        if len(obj) == 1 and "missing" in obj and type(obj["missing"]) is str:
            return "gap" if obj["missing"] else "skip"
        return frame_path.labels(release).get(str(obj.get("report")), "invalid")
    except (ValueError, TypeError, KeyError, RecursionError):
        return "invalid"


def _secondary(reply: dict) -> bool:
    """Apply one pre-parse channel check to every application."""
    if not single_channel(reply) or _extra_content(reply):
        return True
    raw, _ = envelope(reply)
    return bool(raw) and any(_embedded(part) for part in _metadata(reply))


def _peer_text(reply: dict | None) -> str | None:
    if reply is None or _secondary(reply):
        return None
    return peers.peer_text(reply)


def _parse(job: dict, row: dict, reply: dict, parsed: dict | None):
    if job["arm"] != "native" and not _secondary(reply):
        return paired_five._parse(job, row, reply, parsed)
    start = perf_counter_ns()
    if _secondary(reply):
        wire = json.dumps(reply, ensure_ascii=True, sort_keys=True, default=str)
        choice = Decision("incomplete", True, _sha(wire))
    else:
        require(parsed is None)
        choice = frame_path.decide(job["question"], reply, binding(job["domain"]))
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
    if job["arm"] == "native":
        release = binding(job["domain"])
        row["selection"] = _selection(reply, release)
        if choice.kind in {"sql", "gap"}:
            raw = envelope(reply)[0]
            if not raw:
                raise ValueError("Missing selected answer")
            row["selection_sha"] = _sha(compact(decode_response(raw)))
        if choice.sql is not None:
            bound = frame_path.candidate(job["question"], release)
            if bound is None:
                raise ValueError("Missing selected plan")
            row.update(bound)


def confirmed(row: dict, job: dict):
    """Check handler-specific metadata in addition to the portable record contract."""
    if job["arm"] != "native":
        return paired_five.confirmed(row, job)
    require(row["job"] == _sha(compact(job)) and row["arm"] == job["arm"] and row["domain"] == job["domain"])
    kind = row["kind"]
    if kind == "sql":
        require(re.fullmatch(r"[a-f0-9]{64}", row["draft_sha"]) is not None)
        require(row["rewritten"] is (row["draft_sha"] != _sha(row["sql"])))
    else:
        require("draft_sha" not in row and "rewritten" not in row)
    if "malformed_reply_sha" in row:
        require(kind in {"error", "incomplete"} and re.fullmatch(r"[a-f0-9]{64}", row["malformed_reply_sha"]))
    require("operation" not in row)
    if kind != "sql":
        require("typed" not in row and "report" not in row and "roles" not in row)
    require(row["request"] == _sha(compact(native(job))))
    if kind == "error":
        require("selection" not in row)
        return
    release = binding(job["domain"])
    require(
        row["selection"] in {*frame_path.labels(release).values(), "gap", "skip", "invalid", "incomplete"}
    )
    if kind != "incomplete":
        require(row["text_sha"] == row["digest"])
    if kind == "sql":
        require(row["attempted"] is True and row["selection"] == row["report"])
        selected = dict(report=row["report"], typed=row["typed"], roles=row["roles"])
        require(compact(selected) == compact(frame_path.candidate(job["question"], release)))
        require(not row["rewritten"] and widened(row["typed"], release) == row["sql"])
        (label,) = (name for name, role in frame_path.labels(release).items() if role == row["report"])
        require(row["selection_sha"] == _sha(compact(dict(report=label, roles=row["roles"]))))
    elif kind == "gap":
        require(row["attempted"] is False and row["selection"] == "gap" and len(row["missing"]) == 1)
        require(frame_path.candidate(job["question"], release) is None)
        require(frame_need.valid(job["question"], row["missing"][0], release))
        require(row["selection_sha"] == _sha(compact(dict(missing=row["missing"][0]))))
    else:
        require("selection_sha" not in row)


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
            text = None if arm == "native" else _peer_text(replies[i])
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
