"""Supplementary offline audit for failed validation before resource-group assignment.

This preserves the original event, including a null group. Only the first
EXPLAIN may take this path. All successful events, installations, distributed
plans and reads still require the original verifier. Inputs, schedules, the
two reference implementations and all scoring rules remain frozen.
"""

import re

from trial import portable_score as score
from trial.end_to_end import require
from trial.meter_score import VALIDATE
from trial.op_inputs import population
from trial.op_study import additional, locked_inputs
from trial.paired_study import _Replay as _Audit
from trial.portable_fixtures import DOMAINS
from trial.portable_replay import positions
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.transfer_replay import inspect as reviewed


def _entries(value: object) -> list[dict]:
    if type(value) is not list or not value or not all(type(item) is dict for item in value):
        raise ValueError("Incomplete audit events")
    return value


def inspect(row: dict, sql: str, seen: set[str], expected: int) -> dict:
    entries = _entries(row["audit"])
    if all(e.get("group") == ["trial"] for e in entries):
        require(not any("parser_error_type" in e for e in entries))
        return reviewed(row, sql, seen, expected)
    require(len(entries) == 1 and row["rows"] is None and type(row["position"]) is int)
    event = entries[0]
    uid = event["id"]
    require(type(uid) is str and re.fullmatch("[a-f0-9]{64}", uid) is not None and uid not in seen)
    require(event["user"] == "native" and event["client"] == "t001-native")
    require(event["group"] is None and event["sql"] == _sha(VALIDATE + sql))
    require(event["state"] == "FAILED" and event["parser_error_type"] == "USER_ERROR")
    require(event["error"] == "SYNTAX_ERROR" and event["inputs"] == [] and event["decimal"] is None)
    require(type(event["ns"]) is int and event["ns"] > 0)
    seen.add(uid)
    return dict(verdict="planner", error="SYNTAX_ERROR", rows=None, read_ms=None)


class _Replay(_Audit):
    """Use the verified paired event sequence with the new cohort installer."""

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
        audit = _entries(event.get("audit"))
        if "rows" not in event:
            require(all("parser_error_type" not in a and a.get("group") == ["trial"] for a in audit))
    original = observations[:split]
    positions(rows, original, False)
    result = _primary(jobs, rows, gaps, primary, original)
    supplement = replay_extra(jobs, rows, extra, original, observations[split:])
    require(result["events"] + supplement["events"] == sum(len(r["audit"]) for r in observations))
    return result, supplement
