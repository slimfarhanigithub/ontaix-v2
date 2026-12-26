"""Reproduce the registered request bank and keep grading outside model dispatch."""

from __future__ import annotations

import json
from pathlib import Path

from trial.end_to_end import _save, capture, dispatch, require
from trial.local_cpu import local_model
from trial.portable_capture import decide, verify_jobs
from trial.portable_requests import schedule, templates
from trial.portable_truth import BASE, ROOT, inputs
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

MANIFEST = "a3da2df27473424999cf85f0e6cba14faede15654a42df753966febaa2cb01f1"


def _manifest():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == MANIFEST)
    data = json.loads(raw)
    require(data["candidate"] == "21d96a2")
    for path, pin in data["inputs"].items():
        require(_sha((BASE / path).read_text(encoding="utf-8")) == pin)
    return data


def registered():
    _manifest()
    bank, _, history, pins = inputs()
    return bank, history, pins, schedule(bank, history)


def identity(out: Path, pins: dict):
    value = dict(manifest=MANIFEST, jobs=pins["jobs"], requests=pins["requests"])
    out.mkdir(exist_ok=True)
    file = out / "requests.json"
    if not file.exists():
        require(not any(out.iterdir()))
        _save(file, value)
    require(json.loads(file.read_text(encoding="utf-8")) == value)


def _prepare(interpreters: dict[str, Path]):
    bank, history, pins, jobs = registered()
    bodies = templates(jobs, interpreters, previous=history)
    verify_jobs(jobs, bodies, pins["order"])
    require(_sha(compact(bodies)) == pins["requests"])
    return bank, history, pins, jobs, bodies


def prefix(out: Path, jobs: list[dict], bodies: list[dict]) -> list[dict]:
    """Fail before opening the model on a gap, orphan, extra capture or stale identity."""
    require(len(jobs) == len(bodies))
    markers = {p.name for p in out.glob("*.sent")}
    require(len(markers) <= len(jobs))
    require(markers == {f"{i:03d}.sent" for i in range(len(markers))})
    response_names = {p.name for p in out.glob("*.json")} - {"requests.json"}
    require(response_names <= {f"{i:03d}.json" for i in range(len(markers))})
    return [capture(out, i, jobs[i], bodies[i]) for i in range(len(markers))]


def readable(record: dict) -> dict:
    """Preserve raw captures. Missing message metadata can only become an incomplete reply."""
    if record.get("error") is not None:
        return record
    reply = record["reply"]
    choices = reply["choices"]
    if not isinstance(choices, list) or len(choices) != 1:
        return dict(record, error="InvalidChoices")
    choice = choices[0]
    if not isinstance(choice, dict):
        choice = {}
    elif isinstance(choice.get("message"), dict) and "finish_reason" in choice:
        return record
    msg = choice.get("message")
    fixed = dict(choice, message=msg if isinstance(msg, dict) else {}, finish_reason=None)
    return dict(record, reply=dict(reply, choices=[fixed]))


def generate(home: Path, interpreters: dict[str, Path], out: Path):
    """Use only the original local CPU configuration and exclusive per-position dispatch."""
    _, _, pins, jobs, bodies = _prepare(interpreters)
    identity(out, pins)
    if len(prefix(out, jobs, bodies)) == len(jobs):
        return
    with local_model(home, strong=True) as ask:
        for i, (job, body) in enumerate(zip(jobs, bodies, strict=True)):
            record = dispatch(out, i, job, body, ask)
            print(i + 1, job["arm"], record.get("error", "received"), flush=True)


def decisions(interpreters: dict[str, Path], out: Path) -> list[dict]:
    """Reconstruct each actual handler request. Missing captured responses stay in the study."""
    from trial.portable_score import verify_records

    bank, history, pins, jobs, bodies = _prepare(interpreters)
    require((out / "requests.json").is_file())
    identity(out, pins)
    logs = prefix(out, jobs, bodies)
    require(len(logs) == len(jobs))
    prepared = [readable(log) for log in logs]
    records = decide(bank, history, prepared, interpreters, pins["order"])
    for raw, formatted, record in zip(logs, prepared, records, strict=True):
        if raw is not formatted:
            require(record["kind"] in {"error", "incomplete"} and record["sql"] is None)
            record["malformed_reply_sha"] = _sha(compact(raw["reply"]))
    verify_records(jobs, records)
    return records


def verify_truth(data: dict):
    from trial.portable_truth import COUNTER, DOMAINS, SEEDS, population, targets
    from trial.postgres_load import _strict

    sources = []
    for d in DOMAINS:
        for s in (*SEEDS, COUNTER):
            rows, commands = population(d, s)
            sources.append(
                dict(domain=d, seed=s, source=_sha(_strict(rows)), install=_sha(compact(commands)))
            )
    require(compact(data["populations"]) == compact(sources))
    original, additional = targets(), targets(True)
    points = [
        dict(domain=d, index=i, seed=s, value=a)
        for (d, i, s), (a, _) in sorted((original | additional).items())
    ]
    require(compact(data["targets"]) == compact(points))
    require(
        len(original) == 96 and len(additional) == 12 and all(a == b != 0 for a, b in additional.values())
    )
    return original, additional


def verified_targets():
    raw = (ROOT / "targets.json").read_text(encoding="utf-8")
    require(_sha(raw) == _manifest()["reference"])
    return verify_truth(json.loads(raw))
