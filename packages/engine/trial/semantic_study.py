"""Run or audit only the registered comparison. All model calls are offline."""

import json
import re
from pathlib import Path

from trial import portable_score as score
from trial import semantic_five as five
from trial.end_to_end import require
from trial.framework_compare import payload
from trial.meter_score import verify_event
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_replay import order, positions
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha
from trial.semantic_inputs import ROOT, manifest, population, registered, targets
from trial.semantic_path import decide
from trial.shape_score import snapshot
from trial.transfer_replay import inspect

MANIFEST = "937c3c5b14de74b576baeecb4492bc26a36b12347e63ac6f4baa80ea28865f09"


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
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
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
    original = observations[:split]
    positions(rows, original, False)
    result = _primary(jobs, rows, gaps, primary, original)
    supplement = replay_extra(jobs, rows, extra, original, observations[split:])
    require(result["events"] + supplement["events"] == sum(len(r["audit"]) for r in observations))
    return result, supplement


def _primary(jobs, records, gaps, answers, observations) -> dict:
    # The frozen portable replay binds old populations. Use this trial's pinned generator instead.
    events = iter(observations)
    seen, active, reads = set(), [], []

    def take() -> dict:
        row = next(events, None)
        if not isinstance(row, dict):
            raise ValueError("Missing audit record")
        return row

    if observations:
        setup = take()
        require(setup["schema"] == "memory")
        (event,) = setup["audit"]
        verify_event(event, seen, "CREATE SCHEMA memory.ops", "t001_setup")

    def execute(domain, seed, sql):
        if not active or active[-1] != (domain, seed):
            require((domain, seed) not in active)
            snapshot(take(), domain, seed, seen, True, fixture=population)
            active.append((domain, seed))
        item = take()
        require(item["domain"] == domain and item["seed"] == seed)
        checked = inspect(item, sql, seen, 0)
        error = {"planner": "plan", "read_error": "read"}.get(checked["verdict"])
        if error != "plan":
            reads.append(item["audit"][-1]["ns"])
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error

    cases = score.measure(jobs, records, gaps, answers, execute)
    require(not list(events) and bool(observations) == bool(active))
    arms = score.scores(cases, records)
    require(len(reads) == sum(a["actual_reads"] for a in arms.values()))
    counts = dict(actual_reads=len(reads), events=len(seen), populations=len(active))
    return dict(counts, arms=arms, pairs=score.pairs(cases), cases=cases)


def confirmed(jobs, rows):
    score.verify_records(jobs, rows)
    for job, r in zip(jobs, rows, strict=True):
        if r["kind"] == "sql":
            require(re.fullmatch(r"[a-f0-9]{64}", r["draft_sha"]) is not None)
            require(r["rewritten"] is (r["draft_sha"] != _sha(r["sql"])))
        else:
            require("draft_sha" not in r and "rewritten" not in r)
        if r["arm"] == "native" and r["kind"] == "sql":
            require(r["operation"] == "accept")
            # Verify authorized SQL again from the frozen English and the selected branch.
            choice = decide(job["question"], payload('{"accept":true}'), binding(r["domain"]))
            require(choice.sql == r["sql"])
        else:
            require("operation" not in r)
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
