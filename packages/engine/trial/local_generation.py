"""Generate and capture one independent local reply per registered opportunity."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.analytics.scoped_draft import location_gap
from trial import integer_requests as study
from trial.candidate_preflight import Probe
from trial.framework_compare import ARMS, exchange
from trial.local_cpu import local_model
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact

ROOT = study.ROOT.parent / "local-frameworks"
QUESTIONS = "6f342aa5f1ad4aa74a8570fa83985ade69b08939e1c7970d684030e46cecb019"


def schedule() -> list[dict]:
    raw = (ROOT / "questions.json").read_text(encoding="utf-8")
    _check(_sha(raw) == QUESTIONS)
    old = {job["question"] for job in study.opportunities()}
    questions = json.loads(raw)
    _check(
        sorted((q["domain"], q["index"]) for q in questions)
        == [(d, i) for d in study.DOMAINS for i in range(3)]
    )
    _check(len({q["question"] for q in questions} - old) == 9)
    jobs = []
    for repeat in (False, True):
        for item in questions:
            d, i = item["domain"], item["index"]
            if repeat and i != 1:
                continue
            _check(not location_gap(item["question"], study.binding(d)))
            start = len(jobs) // len(ARMS) % len(ARMS)
            for arm in ARMS[start:] + ARMS[:start]:
                jobs.append(dict(item, id=f"local-{d}-{i}", repeat=repeat, arm=arm, skip=None, effort="low"))
    return jobs


def templates(jobs: list[dict], interpreters: dict[str, Path]) -> list[dict]:
    _check(jobs == schedule())
    bodies = {}
    for arm in ARMS:
        probes = [Probe("template", j, "REFUSE: unavailable", "gap") for j in jobs if j["arm"] == arm]
        for p, (body, _) in zip(probes, exchange(arm, probes, interpreters), strict=True):
            _check(len(compact(body).encode()) <= 8500)
            _check(bodies.setdefault((arm, p.job["id"]), body) == body)
    return [bodies[j["arm"], j["id"]] for j in jobs]


def validate(result: dict):
    usage = result["usage"]
    inputs, outputs = usage["prompt_tokens"], usage["completion_tokens"]
    _check(0 < inputs <= 8192 - 512 and 0 <= outputs <= 512 and usage["total_tokens"] == inputs + outputs)
    _check(usage["prompt_tokens_details"]["cached_tokens"] == 0)
    _check(len(result["choices"]) == 1)


def encode(data: dict) -> str:
    def decimal_text(value):
        if not isinstance(value, Decimal):
            raise TypeError("Unexpected value in the local record")
        return str(value)

    return json.dumps(data, allow_nan=False, default=decimal_text)


def generate_all(home: Path, interpreters: dict[str, Path], out: Path, *, lost_first: bool = False):
    jobs = schedule()
    bodies = templates(jobs, interpreters)
    print("Validated", len(jobs), "requests", max(len(compact(b).encode()) for b in bodies), flush=True)
    with out.open("x", encoding="utf-8", newline="\n") as log, local_model(home) as ask:
        for i, (job, body) in enumerate(zip(jobs, bodies, strict=True)):
            record: dict = dict(job=_sha(compact(job)), request=_sha(compact(body["messages"])))
            if not i and lost_first:
                # The original first response could not be serialized.
                # Preserve the opportunity as a failure without redispatch.
                log.write(encode(dict(record, error="capture_failure")) + "\n")
                log.flush()
                continue
            start = perf_counter_ns()
            try:
                reply, elapsed = ask(body["messages"])
                record.update(reply=reply, elapsed_ns=elapsed)
                validate(reply)
            except Exception as exc:
                record["error"] = type(exc).__name__
                record.setdefault("elapsed_ns", perf_counter_ns() - start)
            log.write(encode(record) + "\n")
            log.flush()
            print(i + 1, record.get("error", "received"), flush=True)
