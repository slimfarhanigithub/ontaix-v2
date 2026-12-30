"""Run or audit the thirteenth comparison using its own registered releases and witnesses.

Beside the capture files, the run keeps two working files in its capture folder, which are not
part of the published archive: `sent-requests.jsonl`, the body of every request of every
configuration, written before the request is sent, and `transcripts.jsonl`, written at collection,
one line per call with its position, its question, the text of its request and the text of its
reply. A request body holds the deployment, the messages and the limits of the call: the access
token travels in a header of the transport and enters neither file.

The native route of this study drafts under the request `NATIVE_REQUEST`. `generate` sends
nothing unless the first request the harness builds for every native position is the draft of
that request, and is not the draft of the request "periods", and unless the native route's statement
of a plain count on each business passes the comparison's admission screen."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import get_args

from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_seven_admission, pipeline_seventeen_bound, span_draft_prompt
from trial import pipeline_seven_model as hosted
from trial.end_to_end import require
from trial.framework_compare import payload
from trial.pipeline_seventeen_fixtures import DOMAINS, binding
from trial.pipeline_seventeen_inputs import ROOT, manifest, refusals, registered, targets
from trial.postgres_load import _sha
from trial.span_draft_path import CHOSEN
from trial.span_draft_path import Path as Route
from trial.suggestion_catalog import compact

MANIFEST = "d290b2f397150f95fc09ba20114c4b29468d7d29e7bf8e9b3861387b3a429bd0"
REQUESTS = "sent-requests.jsonl"
TRANSCRIPTS = "transcripts.jsonl"
# The request the native route drafts under, as the registration states.
NATIVE_REQUEST = "algebra"

seven = pipeline_seventeen_bound.module("pipeline_seven")
score = pipeline_seventeen_bound.module("pipeline_seven_score")


def locked():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == MANIFEST and json.loads(raw) == manifest())
    return registered()


class Recorded:
    """A deployment that first appends the body of every request to `sent-requests.jsonl` of the
    capture folder, with its digest, and then sends it. A request whose body cannot be written is
    not sent."""

    def __init__(self, out: Path, send: hosted.Send):
        self.out, self.send = out, send

    def __call__(self, request: dict) -> dict:
        line = json.dumps(
            dict(request=_sha(compact(request)), body=request),
            ensure_ascii=True,
            sort_keys=True,
            allow_nan=False,
        )
        with (self.out / REQUESTS).open("a", encoding="utf-8", newline="\n") as log:
            log.write(line + "\n")
            log.flush()
            os.fsync(log.fileno())
        return self.send(request)

    def ready(self) -> None:
        hosted.ready(self.send)


def drafted_under(job: dict) -> tuple[str, ...]:
    """The requests of the native route whose draft is the first request the harness builds for a
    native position, in the order of the route's requests."""
    require(job["arm"] == "native")
    built = seven.first_request(job, None)
    release = binding(job["domain"])
    names = get_args(span_draft_prompt.Naming)
    return tuple(n for n in names if span_draft_prompt.draft(job["question"], release, "none", n) == built)


def require_native_request(jobs: list[dict]) -> None:
    """Refuse unless every native position drafts under `NATIVE_REQUEST` and not under "periods"."""
    native = [job for job in jobs if job["arm"] == "native"]
    require(native)
    for job in native:
        found = drafted_under(job)
        if NATIVE_REQUEST not in found or "periods" in found:
            under = ", ".join(found) or "no known request"
            raise ValueError(f"The native route drafts under {under}, not {NATIVE_REQUEST}")


def plain_count(domain: int) -> tuple[str, dict]:
    """A question of one business and the plan of the algebra that counts its rows of one status."""
    release = binding(domain)
    event = release.detail if isinstance(release, RelatedRelease) else release
    field, (state, _) = event.fields[3], event.states[0]
    count = [{"filter": ["eq", field, state]}, {"group": [], "agg": {"n": ["count"]}}]
    plan = {"steps": [{"name": "s", "from": "rows", "do": count}], "answer": {"step": "s", "column": "n"}}
    return f"How many rows of the release have the status {state}?", {"plan": dict(plan, empty=0)}


def screened(domain: int) -> str | None:
    """The verdict of the comparison's admission screen on the statement the native route of the
    harness writes for `plain_count` of a business, its comparison agreeing: None admits."""
    question, plan = plain_count(domain)
    route = Route(lambda request: payload('{"same": true}'), CHOSEN, repair=True)
    found = route.decide(question, payload(json.dumps(plan)), binding(domain))
    require(found.kind == "sql" and isinstance(found.sql, str))
    return pipeline_seven_admission.screen(found.sql or "", binding(domain))


def require_native_screen() -> None:
    """Refuse unless the statement of a plain count passes the admission screen on every business."""
    refused = {d: why for d in DOMAINS if (why := screened(d)) is not None}
    if refused:
        raise ValueError(f"The admission screen refuses the native statement of a plain count: {refused}")


def generate(out: Path, interpreters: dict[str, Path], send: hosted.Send, ledger: hosted.Ledger) -> int:
    jobs, pins = locked()
    require_native_request(jobs)
    require_native_screen()
    with seven.Peers(interpreters) as peers:
        return seven.generate(out, jobs, pins, peers, Recorded(out, send), ledger)


def transcripts(out: Path, jobs: list[dict], rows: list[dict]) -> str:
    """Write `transcripts.jsonl` in the capture folder from its saved calls, and give its digest:
    for every call of every started position, the configuration, the business, the index and the
    repeat of its question, the number of the call, the digest and the body of its request, and
    the finish reason, the text and the tokens of its reply, or its error; the text is kept
    whatever the finish reason. The body of a request
    comes from `sent-requests.jsonl` by its digest, and is None where that file does not hold it.
    The file is rewritten whole at every collection."""
    by_identity = {hosted.identity(job): job for job in jobs}
    by_job = {row["job"]: row for row in rows}
    bodies: dict[str, dict] = {}
    sent = out / REQUESTS
    for line in sent.read_text(encoding="utf-8").splitlines() if sent.exists() else ():
        record = json.loads(line)
        require(record["request"] == _sha(compact(record["body"])))
        bodies.setdefault(record["request"], record["body"])
    lines = []
    for index in range(hosted.started(out)):
        key = json.loads((out / f"{index:03d}.sent").read_text(encoding="utf-8"))["job"]
        job, row = by_identity[key], by_job[key]
        for call in hosted.exchanges(out, index, job)["calls"]:
            reply = call["reply"]
            choices = reply.get("choices") if isinstance(reply, dict) else None
            first = (
                choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
            )
            lines.append(
                dict(
                    position=index,
                    arm=row["arm"],
                    domain=row["domain"],
                    index=row["index"],
                    repeat=row["repeat"],
                    call=call["call"],
                    request=call["request"],
                    body=bodies.get(call["request"]),
                    finish=first.get("finish_reason"),
                    text=_text(first),
                    tokens=list(hosted.usage(reply)),
                    error=call["error"],
                )
            )
    raw = "".join(json.dumps(r, ensure_ascii=True, sort_keys=True, allow_nan=False) + "\n" for r in lines)
    part = out / (TRANSCRIPTS + ".part")
    with part.open("w", encoding="utf-8", newline="\n") as log:
        log.write(raw)
        log.flush()
        os.fsync(log.fileno())
    os.replace(part, out / TRANSCRIPTS)
    return _sha(raw)


def collect(out: Path, interpreters: dict[str, Path]) -> list[dict]:
    jobs, pins = locked()
    with seven.Peers(interpreters) as peers:
        return seven.collect(out, jobs, pins, peers)


def locked_inputs(raw: str, digest: str):
    jobs, pins = locked()
    rows = score.locked(jobs, pins["order"], raw, digest)
    seven.confirm_all(jobs, rows)
    return jobs, rows, refusals(), *targets()


def _text(choice: dict) -> str | None:
    message = choice.get("message")
    text = message.get("content") if isinstance(message, dict) else None
    return text if isinstance(text, str) else None
