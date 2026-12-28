"""Audit authored calendar policies and compare them with the retained results."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial import wide_transfer_replay as prior
from trial.holdout_requests import verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.rolling_policy_study import SEEDS, controls, fingerprint, goals, plans, populations
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/calendar-eligibility"
PIN = "f691db6db71bdc94e57cb49f59cc67d3471a3a5e2842fb718048efcd22d7aefc"
ARCHIVE = "57a5e719b422b95ea6aab13f033bcc3f0a9093a538fa52d2cf9eee49e60f5c99"


def _earlier() -> dict:
    raw = verified("controls.jsonl", prior.ARCHIVE, folder=prior.ROOT)
    answers = {}
    for line in raw.splitlines():
        item = json.loads(line)
        if item.get("key", "").startswith("34-05-"):
            arm = item["key"].split("-")[2]
            _check(item["key"] == f"34-05-{arm}-first-archived")
            _check(len(item["audit"]) == 3 and not item["audit"][-1]["error"])
            answers[item["seed"], arm] = item["rows"]
    _check(len(answers) == 81)
    return answers


def replay() -> dict:
    _check(fingerprint() == PIN and (ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    earlier = _earlier()
    checks = {}
    times = []
    errors: Counter[str] = Counter()
    contrasts: Counter[str] = Counter()
    for d, s, fn in populations():
        snapshot(next(stream), d, s, seen, True, fixture=fn)
        answer = goals(d, s)
        for key, (sql, index) in plans(d, s).items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, s, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, answer[index])
            checks[f"{d}-{s}-{key}"] = dict(point, expected=answer[index])
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
        if s in SEEDS:
            for name in controls(d):
                for policy in ("events", "positive"):
                    contrasts[policy] += int(answer[name, policy] != answer[name, "observed"])
                contrasts["events_vs_positive"] += int(answer[name, "events"] != answer[name, "positive"])
        else:
            for arm, rule in (("native", "events"), ("llamaindex", "events"), ("langchain", "positive")):
                reported = earlier[s, arm]
                _check(reported == [[answer["volume", rule]]])
                errors[arm] += int(reported != [[answer["volume", "observed"]]])
    _check(next(stream, None) is None)
    return dict(
        events=len(seen),
        read_ms=_timings(times),
        checks=checks,
        observed=Counter(p["verdict"] for p in checks.values()),
        contrasts=contrasts,
        prior_misses=errors,
        earlier_figures=len(earlier),
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
