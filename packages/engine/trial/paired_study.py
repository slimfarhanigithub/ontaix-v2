"""Run or audit the paired comparison using its own registered releases and witnesses."""

from __future__ import annotations

import json
from pathlib import Path

from trial import paired_five as five
from trial import portable_score as score
from trial.end_to_end import require
from trial.meter_score import verify_event
from trial.paired_inputs import ROOT, manifest, population, registered, targets
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_replay import order, positions
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.transfer_replay import inspect

MANIFEST = "0df1a7401f91d53b2ea57b700f5ca3e785e797ae757793fca5194462de930dd2"


def locked():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == MANIFEST and json.loads(raw) == manifest())
    return registered()


def generate(cpu: Path, out: Path, interpreters: dict[str, Path]):
    jobs, pins = locked()
    five.generate(cpu, out, jobs, pins, interpreters)


def confirmed(jobs, rows):
    five.confirm_all(jobs, rows)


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


def additional(jobs, rows, extra, execute):
    """Challenge each admitted original calculation once, never a repeated or missing-fact question."""
    confirmed(jobs, rows)
    require(set(extra) == {(d, i, COUNTER) for d in DOMAINS for i in range(4)})
    require(all(type(a) is type(b) is int and a == b != 0 for a, b in extra.values()))
    cells = []
    for d, seed, i, row in order(rows, True):
        cell = dict(
            domain=d,
            index=row["index"],
            arm=row["arm"],
            position=i,
            seed=seed,
            expected=extra[d, row["index"], seed][0],
            observed=None,
            elapsed_ns=None,
            error=None,
        )
        score._observe(cell, d, row["sql"], execute)
        cells.append(cell)
    return cells


class _Replay:
    """Consume installation and read evidence once, sharing event identity across both passes."""

    def __init__(self, entries: list[dict], seen: set[str], *, counter: bool):
        self.stream = iter(entries)
        self.seen = seen
        self.original = len(seen)
        self.allowed = (COUNTER,) if counter else SEEDS
        self.active: list[tuple[int, int]] = []
        self.reads = 0

    def _take(self, key: tuple[int, int] | None = None) -> dict:
        item = next(self.stream, None)
        if not isinstance(item, dict):
            raise ValueError("Missing or malformed event")
        if key is not None:
            require(type(item.get("domain")) is type(item.get("seed")) is int)
            require((item["domain"], item["seed"]) == key)
        return item

    def setup(self):
        item = self._take()
        require(item["schema"] == "memory")
        (event,) = item["audit"]
        verify_event(event, self.seen, "CREATE SCHEMA memory.ops", "t001_setup")

    def execute(self, domain: int, seed: int, sql: str):
        require(domain in DOMAINS and seed in self.allowed)
        key = (domain, seed)
        try:
            if not self.active or self.active[-1] != key:
                require(key not in self.active)
                snapshot(self._take(key), domain, seed, self.seen, True, fixture=population)
                self.active.append(key)
            item = self._take(key)
            verdict = inspect(item, sql, self.seen, 0)["verdict"]
        except StopIteration as exc:
            raise ValueError("Truncated audit evidence") from exc
        error = {"planner": "plan", "read_error": "read"}.get(verdict)
        if error != "plan":
            self.reads += 1
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error

    def finish(self, expected: int) -> dict:
        end = object()
        require(next(self.stream, end) is end and self.reads == expected)
        return dict(
            actual_reads=self.reads, events=len(self.seen) - self.original, populations=len(self.active)
        )


def _primary(jobs, rows, gaps, answers, observations) -> dict:
    replay = _Replay(observations, set(), counter=False)
    if observations:
        replay.setup()
    cases = score.measure(jobs, rows, gaps, answers, replay.execute)
    arms = score.scores(cases, rows)
    counts = replay.finish(sum(a["actual_reads"] for a in arms.values()))
    require(bool(observations) == bool(counts["populations"]))
    return dict(counts, arms=arms, pairs=score.pairs(cases), cases=cases)


def replay_extra(jobs, rows, extra, primary, diagnostic) -> dict:
    positions(rows, diagnostic, True)
    seen = {a["id"] for r in primary for a in r["audit"]}
    replay = _Replay(diagnostic, seen, counter=True)
    cells = additional(jobs, rows, extra, replay.execute)
    counts = replay.finish(sum(c["status"] not in {"plan", "timeout", "blocked"} for c in cells))
    return dict(counts, cells=cells)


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
