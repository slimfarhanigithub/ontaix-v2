"""Five complete request paths. The generation phase has no answer keys or database access."""

from __future__ import annotations

import json
import os
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.analytics.scoped_draft import location_gap
from trial import answer_prompts
from trial import integer_requests as study
from trial.candidate_adapter import assess
from trial.candidate_preflight import Probe
from trial.framework_compare import ARMS, exchange
from trial.integer_policy import envelope
from trial.local_cpu import local_model
from trial.local_generation import encode, validate
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def require(condition):
    if not condition:
        raise ValueError("Incomplete or inconsistent trial input")


def schedule(bank: list[dict]) -> list[dict]:
    require(len(bank) == 15 and all(set(q) == {"domain", "index", "question"} for q in bank))
    require(
        sorted((q["domain"], q["index"]) for q in bank) == [(d, i) for d in study.DOMAINS for i in range(5)]
    )
    require(
        all(
            type(q["domain"]) is int
            and type(q["index"]) is int
            and type(q["question"]) is str
            and q["question"].strip() == q["question"]
            and 0 < len(q["question"]) <= 1500
            for q in bank
        )
    )

    def normalized(q):
        return " ".join(q["question"].casefold().split())

    older = study.opportunities() + json.loads(
        (study.ROOT.parent / "local-frameworks/questions.json").read_text(encoding="utf-8")
    )
    require(len(set(map(normalized, bank)) - set(map(normalized, older))) == 15)
    jobs = []
    for repeat in (False, True):
        for q in bank:
            if repeat and q["index"] != 2:
                continue
            d = q["domain"]
            require(not location_gap(q["question"], study.binding(d)))
            start = len(jobs) // len(ARMS) % len(ARMS)
            for arm in ARMS[start:] + ARMS[:start]:
                jobs.append(
                    dict(q, arm=arm, id=f"full-{d}-{q['index']}", skip=None, repeat=repeat, effort="low")
                )
    require(len(jobs) == 90)
    return jobs


def _check_jobs(jobs):
    keys = ("domain", "index", "question")
    require(len(jobs) == 90)
    require(jobs == schedule([{k: j[k] for k in keys} for j in jobs[:75:5]]))


def _batch(arm, jobs, raw, interpreters, *, native=None):
    if arm == "native" and native is not None:
        require(len(jobs) == len(raw))
        return ((native.own(j), None) for j in jobs)
    probes = [Probe("full", j, text, "unused") for j, text in zip(jobs, raw, strict=True)]
    return exchange(arm, probes, interpreters, profile=answer_prompts)


def templates(jobs: list[dict], interpreters: dict[str, Path], *, native=None) -> list[dict]:
    _check_jobs(jobs)
    if native is not None:
        native.preflight(jobs)
    requests = {}
    for arm in ARMS:
        part = [j for j in jobs if j["arm"] == arm]
        replies = ["REFUSE: unavailable"] * len(part)
        for j, (body, _) in zip(part, _batch(arm, part, replies, interpreters, native=native), strict=True):
            (native if arm == "native" and native is not None else answer_prompts).validate(j, body)
            require(requests.setdefault((arm, j["id"]), body) == body)
    return [requests[j["arm"], j["id"]] for j in jobs]


def _save(path: Path, record: dict):
    data = encode(record)
    with path.open("x", encoding="utf-8", newline="\n") as log:
        log.write(data + "\n")
        log.flush()
        os.fsync(log.fileno())


def _identity(job: dict, body: dict) -> dict:
    return dict(job=_sha(compact(job)), request=_sha(compact(body)))


def capture(out: Path, index: int, job: dict, body: dict) -> dict:
    marker = out / f"{index:03d}.sent"
    final = out / f"{index:03d}.json"
    key = _identity(job, body)
    require(json.loads(marker.read_text(encoding="utf-8")) == key)
    if not final.exists():
        return dict(key, error="lost_in_flight", reply=None, elapsed_ns=None)
    row = json.loads(final.read_text(encoding="utf-8"))
    require(all(row[k] == v for k, v in key.items()))
    return row


def dispatch(out: Path, index: int, job: dict, body: dict, ask) -> dict:
    marker = out / f"{index:03d}.sent"
    final = out / f"{index:03d}.json"
    if marker.exists():
        return capture(out, index, job, body)
    require(not final.exists())
    record = _identity(job, body)
    _save(marker, record)
    start = perf_counter_ns()
    try:
        reply, elapsed = ask(body["messages"])
        record.update(reply=reply, elapsed_ns=elapsed)
        validate(reply)
    except Exception as exc:
        record.update(error=type(exc).__name__)
        record.setdefault("elapsed_ns", perf_counter_ns() - start)
        record.setdefault("reply", None)
    _save(final, record)
    return capture(out, index, job, body)


def generate(bank: list[dict], home: Path, interpreters: dict[str, Path], out: Path, *, native=None):
    jobs = schedule(bank)
    bodies = templates(jobs, interpreters, native=native)
    print("Preflight passed", len(jobs), max(len(compact(body).encode()) for body in bodies), flush=True)
    out.mkdir(exist_ok=True)
    identity = dict(jobs=_sha(compact(jobs)), bodies=_sha(compact(bodies)))
    frozen = out / "requests.json"
    if not frozen.exists():
        _save(frozen, identity)
    require(json.loads(frozen.read_text(encoding="utf-8")) == identity)
    with local_model(home, strong=True) as ask:
        for i, (job, body) in enumerate(zip(jobs, bodies, strict=True)):
            record = dispatch(out, i, job, body, ask)
            print(i + 1, job["arm"], record.get("error", "received"), flush=True)


def decide(
    jobs: list[dict], captures: list[dict], interpreters: dict[str, Path], *, native=None
) -> list[dict]:
    _check_jobs(jobs)
    require(len(jobs) == len(captures))
    if native is not None:
        native.preflight(jobs)
    results = []
    outputs = []
    for j, c in zip(jobs, captures, strict=True):
        require(c["job"] == _sha(compact(j)))
        row = {key: j[key] for key in ("arm", "domain", "repeat", "index")}
        row.update(
            request=c["request"],
            job=c["job"],
            elapsed_ns=c["elapsed_ns"],
            error=c.get("error"),
            kind="error",
            attempted=None,
            tokens=None,
            sql=None,
            missing=[],
            digest=None,
            text_sha=None,
            finish=None,
        )
        if c.get("error") is not None:
            outputs.append(None)
        else:
            reply = c["reply"]
            validate(reply)
            outputs.append(answer_prompts.transport(reply, j["arm"]))
            item = reply["choices"][0]
            text = item["message"].get("content")
            usage = reply["usage"]
            row.update(
                text_sha=_sha(text) if isinstance(text, str) else None,
                finish=item["finish_reason"],
                tokens=[usage["prompt_tokens"], usage["completion_tokens"]],
            )
        results.append(row)
    for arm in ARMS:
        indices = [i for i, j in enumerate(jobs) if j["arm"] == arm]
        prompts = [jobs[i] for i in indices]
        raw = [envelope(outputs[i])[0] if outputs[i] is not None else None for i in indices]
        # An incomplete reply is never parsed or scored as a refusal.
        bodies = _batch(arm, prompts, [t or "REFUSE: unavailable" for t in raw], interpreters, native=native)
        for i, (body, peer) in zip(indices, bodies, strict=True):
            (native if arm == "native" and native is not None else answer_prompts).validate(jobs[i], body)
            require(_sha(compact(body)) == results[i]["request"])
            if arm == "native" and native is not None:
                results[i]["route"] = native.route(jobs[i])
            if outputs[i] is None:
                continue
            start = perf_counter_ns()
            if arm == "native" and native is not None:
                decision = native.assess_native(jobs[i], outputs[i])
                if results[i]["route"] == "typed" and decision.kind == "sql":
                    results[i]["choice"] = json.loads(envelope(outputs[i])[0] or "")["choice"]
            else:
                decision = assess(jobs[i], outputs[i], peer, derived=True, additional_peers=True)
            if decision.sql is not None and decision.proposed:
                proposal = json.loads(decision.proposed)
                original = proposal.get("sql")
                require(isinstance(original, str))
                results[i].update(draft_sha=_sha(original), rewritten=original != decision.sql)
            results[i].update(
                guard_ns=perf_counter_ns() - start,
                kind=decision.kind,
                attempted=decision.attempted,
                digest=decision.digest,
                sql=decision.sql,
                missing=list(decision.missing),
            )
            if arm == "native" and native is not None:
                native.verify(jobs[i], results[i])
    return results
