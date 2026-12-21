"""Run or audit only the registered comparison. All model calls are offline."""

import json
import re
from pathlib import Path

from trial import portable_score as score
from trial import relation_path as review
from trial import role_five as five
from trial import role_path
from trial.end_to_end import require
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_replay import order, positions
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha
from trial.relation_program import widened
from trial.role_inputs import ROOT, manifest, registered
from trial.semantic_inputs import ROOT as PRIOR
from trial.semantic_inputs import population, targets
from trial.semantic_study import _primary
from trial.shape_score import snapshot
from trial.transfer_replay import inspect

MANIFEST = "8b07eff326f30794f008e5474f34f904ade90a9c3e9c7cff57de2fa955750a93"


def locked():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == MANIFEST and json.loads(raw) == manifest())
    return registered()


def generate(cpu: Path, out: Path, interpreters: dict[str, Path]):
    jobs, pins = locked()
    five.generate(cpu, out, jobs, pins, interpreters)


def collect(out: Path, interpreters: dict[str, Path]):
    jobs, pins = locked()
    rows = five.collect(out, jobs, pins, interpreters)
    confirmed(jobs, rows)
    return rows


def locked_inputs(raw, digest):
    jobs, pins = locked()
    rows = score.locked(jobs, pins["order"], raw, digest)
    confirmed(jobs, rows)
    gaps = json.loads((PRIOR / "gaps.json").read_text(encoding="utf-8"))
    return jobs, rows, gaps, *targets()


def replay_extra(jobs, rows, extra, primary, diagnostic):
    positions(rows, diagnostic, True)
    seen = {a["id"] for r in primary for a in r["audit"]}
    original = len(seen)
    active = set()
    stream = iter(diagnostic)
    reads = []

    def take() -> dict:
        row = next(stream, None)
        if not isinstance(row, dict):
            raise ValueError("Missing or malformed event")
        return row

    def read(d, seed, sql):
        require(seed == COUNTER)
        if d not in active:
            snapshot(take(), d, seed, seen, True, fixture=population)
            active.add(d)
        cell = take()
        require((cell["domain"], cell["seed"]) == (d, seed))
        verdict = inspect(cell, sql, seen, 0)["verdict"]
        error = {"planner": "plan", "read_error": "read"}.get(verdict)
        if error != "plan":
            reads.append(cell["audit"][-1]["id"])
        return cell["rows"] or [], sum(t["ns"] for t in cell["audit"]), error

    cells = additional(jobs, rows, extra, read)
    end = object()
    require(next(stream, end) is end)
    require(len(reads) == sum(c["status"] not in {"plan", "timeout", "blocked"} for c in cells))
    return dict(cells=cells, events=len(seen) - original, populations=len(active), actual_reads=len(reads))


def reproduce(raw, digest, observations, split):
    jobs, rows, gaps, primary, extra = locked_inputs(raw, digest)
    require(type(split) is int and 0 <= split <= len(observations))
    for event in observations:
        require(type(event) is dict)
        audit = event.get("audit")
        require(type(audit) is list and bool(audit) and all(type(a) is dict for a in audit))
    original = observations[:split]
    positions(rows, original, False)
    result = _primary(jobs, rows, gaps, primary, original)
    supplement = replay_extra(jobs, rows, extra, original, observations[split:])
    require(result["events"] + supplement["events"] == sum(len(r["audit"]) for r in observations))
    return result, supplement


def confirmed(jobs, rows):
    score.verify_records(jobs, rows)
    for job, r in zip(jobs, rows, strict=True):
        if r["kind"] == "sql":
            require(re.fullmatch(r"[a-f0-9]{64}", r["draft_sha"]) is not None)
            require(r["rewritten"] is (r["draft_sha"] != _sha(r["sql"])))
        else:
            require("draft_sha" not in r and "rewritten" not in r)
        if r["arm"] == "native" and r["kind"] == "sql":
            release = binding(r["domain"])
            question = role_path._normalized(job["question"])
            plan = r["typed"]
            operation = r["operation"]
            require(operation in ("rows", "groups", "interval", "accept"))
            require(operation == role_path._contract(question, release)[0])
            require(review._consistent(question, plan, release))
            if operation == "accept":
                require(plan == review.candidate(question, release))
            require(widened(plan, release) == r["sql"])
        else:
            require("operation" not in r and "typed" not in r)
        if "malformed_reply_sha" in r:
            require(
                r["kind"] in {"error", "incomplete"}
                and re.fullmatch(r"[a-f0-9]{64}", r["malformed_reply_sha"])
            )


def additional(jobs, rows, extra, execute):
    confirmed(jobs, rows)
    require(set(extra) == {(d, i, COUNTER) for d in DOMAINS for i in range(4)})
    require(all(type(a) is type(b) is int and a == b != 0 for a, b in extra.values()))
    cells = []
    for d, seed, i, r in order(rows, True):
        cell = dict(
            domain=d,
            index=r["index"],
            arm=r["arm"],
            position=i,
            seed=seed,
            expected=extra[d, r["index"], seed][0],
            observed=None,
            elapsed_ns=None,
            error=None,
        )
        score._observe(cell, d, r["sql"], execute)
        cells.append(cell)
    return cells
