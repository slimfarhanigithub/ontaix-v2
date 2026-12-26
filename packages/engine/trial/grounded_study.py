"""Run or audit only the registered comparison. All model calls are offline."""

import json
from pathlib import Path

from trial import grounded_five as five
from trial import portable_score as score
from trial.end_to_end import require
from trial.grounded_inputs import ROOT, manifest, population, registered, targets
from trial.portable_replay import additional, confirmed, positions
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.transfer_replay import inspect

MANIFEST = "f6abd2057a4d3271e19aedaad139a31849b3b600a02f09e744fc199712c87911"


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
    result = score.replay(jobs, rows, gaps, primary, original)
    supplement = replay_extra(jobs, rows, extra, original, observations[split:])
    require(result["events"] + supplement["events"] == sum(len(r["audit"]) for r in observations))
    return result, supplement
