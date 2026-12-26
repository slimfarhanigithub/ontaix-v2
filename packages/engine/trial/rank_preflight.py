"""Exercise the three installed request paths offline. Never send provider or source traffic."""

from __future__ import annotations

import subprocess

from ontaix_engine.analytics.group_ranking import compile_rank, draft_rank_report, rank_guidance
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native import prompts
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.provider_json import decode_response
from trial import integer_requests as study
from trial.integer_policy import _parsed, screen
from trial.meter_reader import Replay
from trial.meter_requests import Source, command, templates
from trial.postgres_load import _check, _sha
from trial.rank_controls import controls
from trial.suggestion_catalog import compact
from trial.suggestion_protocol import ENGINE, peer_environment


class Capture:
    body: dict | None = None

    def complete_json(self, system, user):
        _check(self.body is None)
        self.body = dict(
            messages=[dict(role="system", content=system), dict(role="user", content=user)],
            response_format=dict(type="json_object"),
        )
        raise ChatModelError("Offline template capture")


def own(job: dict) -> dict:
    d = job["domain"]
    capture = Capture()
    result = draft_rank_report(job["question"], study.binding(d), capture, study.Scoped(d))
    _check(isinstance(result, DraftRefused) and result.failed and result.attempts == 1)
    if capture.body is None:
        raise ValueError("Missing request")
    _check(
        capture.body["messages"][0]["content"] == prompts.DRAFT_QUERY + "\n" + rank_guidance(study.binding(d))
    )
    return capture.body


def peer(job: dict) -> dict:
    d = job["domain"]
    question = study.question(job) + " " + rank_guidance(study.binding(d))
    suffix = " For SQL and refusals omit the JSON envelope. " + study.PEER_FORMAT + study.PEER_WINDOW
    return dict(arm=job["arm"], context=study.context(d), question=question + suffix)


def validate(job: dict, body: dict):
    d = job["domain"]
    text = "\n".join(m["content"] for m in body["messages"])
    _check(
        all(
            text.count(term) == 1
            for term in (study.question(job), study.context(d), rank_guidance(study.binding(d)))
        )
    )
    _check(not {"tools", "functions"} & body.keys() and len(compact(body).encode()) <= 8500)


class Guard(Source):
    def __init__(self, d):
        self.domain = d
        self.plans: list[str] = []

    def tables(self, refs):
        return study.Scoped(self.domain).tables(refs)

    def plan(self, sql):
        self.plans.append(sql)


def proposal(job: dict, text: str, parsed: dict | None, body: dict) -> str | None:
    d = job["domain"]
    try:
        payload = _parsed(job, parsed, text)["proposal"]
        if "window" not in payload:
            return None
        sql = compile_rank(payload["window"], study.binding(d))
    except (ValueError, KeyError):
        return None
    _check(screen(sql, d) is None)
    if job["arm"] == "native":
        model = Replay(body, payload)
        gate = Guard(d)
        result = draft_rank_report(job["question"], study.binding(d), model, gate)
        _check(isinstance(result, DraftedQuery) and result.sql == sql and not result.executed_by_engine)
        _check(gate.plans == [sql] and model.used)
    return sql


def probe():
    jobs = study.schedule()
    bodies = templates(jobs, "SELECT count(*) FROM memory.ops.synthetic", own, peer, validate)
    first = {
        (job["arm"], job["id"]): body for job, body in zip(jobs, bodies, strict=True) if not job["repeat"]
    }
    _check(all(body == first[job["arm"], job["id"]] for job, body in zip(jobs, bodies, strict=True)))
    blocks = []
    checks = []
    for job, body in zip(jobs, bodies, strict=True):
        if job["repeat"] or not job["id"].endswith("-03"):
            continue
        d = job["domain"]
        plan = controls(d)[job["id"]]
        good = dict(answerable=True, sql=None, window=plan, missing=[])
        raw = compact(good)
        for text, ok in (
            (raw, True),
            (compact(dict(good, sql="SELECT 0")), False),
            (compact(dict(good, window=dict(plan, score_codes=["X"]))), False),
            (compact(dict(good, missing=["amount"])), False),
            (raw + "\nSQLResult: 1", False),
            (raw[:-1], False),
        ):
            if job["arm"] != "native":
                blocks.extend([compact(peer(job)), compact(dict(text=text))])
            checks.append((job, body, text, ok))
    run = subprocess.run(
        command(),
        cwd=ENGINE,
        env=peer_environment(),
        encoding="utf-8",
        timeout=90,
        check=True,
        input="\n".join(blocks) + "\n",
        capture_output=True,
    )
    stream = iter(decode_response(line) for line in run.stdout.splitlines())
    for job, body, text, ok in checks:
        parsed = None
        if job["arm"] != "native":
            _check(next(stream) == {"request": body})
            parsed = next(stream)
        d = job["domain"]
        want = compile_rank(controls(d)[job["id"]], study.binding(d)) if ok else None
        _check(proposal(job, text, parsed, body) == want)
    _check(next(stream, None) is None and len(checks) == 54)
    return dict(
        templates=len(bodies),
        digest=_sha(compact(bodies)),
        checks=len(checks),
        max_bytes=max(len(compact(b).encode()) for b in bodies),
    )


if __name__ == "__main__":
    print(probe())
