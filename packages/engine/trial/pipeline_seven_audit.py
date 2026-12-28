"""Replay the read evidence of the hosted comparison with the registered rule for a statement
that fails validation before it reaches a resource group.

`reproduce` takes the verified inputs of a study, its audit events in order and the place where
the witness pass begins, and gives the two scoring passes. It executes nothing: every figure is
the one an event holds, and every event is checked and used once.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from trial import pipeline_seven_score as score
from trial.end_to_end import require
from trial.op_plan_audit import _entries
from trial.op_plan_audit import inspect as inspect
from trial.paired_study import _Replay as _Audit
from trial.portable_fixtures import DOMAINS
from trial.portable_replay import positions
from trial.shape_score import snapshot

Population = Callable[[int, int], tuple]


class _Replay(_Audit):
    """The verified event sequence of the paired study, with the installer of a given bank."""

    def __init__(self, entries: list[dict], seen: set[str], population: Population, *, counter: bool):
        super().__init__(entries, seen, counter=counter)
        self.population = population

    def execute(self, domain: int, seed: int, sql: str):
        require(domain in DOMAINS and seed in self.allowed)
        key = (domain, seed)
        try:
            if not self.active or self.active[-1] != key:
                require(key not in self.active)
                snapshot(self._take(key), domain, seed, self.seen, True, fixture=self.population)
                self.active.append(key)
            item = self._take(key)
            verdict = inspect(item, sql, self.seen, 0)["verdict"]
        except StopIteration as exc:
            raise ValueError("Truncated audit evidence") from exc
        error = {"planner": "plan", "read_error": "read"}.get(verdict)
        if error != "plan":
            self.reads += 1
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error


def reproduce(inputs: tuple, observations: list[dict], split: int, population: Population):
    jobs, rows, gaps, primary, extra = inputs
    require(type(split) is int and 0 <= split <= len(observations))
    for event in observations:
        require(type(event) is dict)
        audit = _entries(event.get("audit"))
        if "rows" not in event:
            require(all("parser_error_type" not in a and a.get("group") == ["trial"] for a in audit))
    original = observations[:split]
    positions(rows, original, False)
    first = _Replay(original, set(), population, counter=False)
    if original:
        first.setup()
    cases = score.measure(jobs, rows, gaps, primary, first.execute)
    arms = score.scores(cases, rows)
    counts = first.finish(sum(a["actual_reads"] for a in arms.values()))
    require(bool(original) == bool(counts["populations"]))
    result: dict[str, Any] = dict(counts, arms=arms, pairs=score.pairs(cases), cases=cases)
    rest = observations[split:]
    positions(rows, rest, True)
    seen = {a["id"] for r in original for a in r["audit"]}
    second = _Replay(rest, seen, population, counter=True)
    cells = score.additional(rows, extra, second.execute)
    counts = second.finish(sum(c["status"] not in {"plan", "timeout", "blocked"} for c in cells))
    supplement: dict[str, Any] = dict(counts, cells=cells)
    require(result["events"] + supplement["events"] == sum(len(r["audit"]) for r in observations))
    return result, supplement
