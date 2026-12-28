"""Audit new reads and reuse only exact observations from earlier verified trials."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial import derived_sum_study as study
from trial import sum_boundary_replay, wide_transfer_replay
from trial.holdout_requests import ARMS, verified
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_replay import evaluate, inspect, summarize
from trial.typed_stats import _timings

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/derived-sums"
PIN = "788971ee99d4a14c8b09c6bbbd7d7d6d7b09374eba35e058c129c3639d59e996"
ARCHIVE = "f05e1ba7db287d30362d87983c8b6991692c45223173eadff3e68d886fe5eebe"


def _bank(bank, old: dict, controls: dict) -> dict:
    cases = {}
    for a in study.attempts():
        if a.key not in old["cases"]:
            continue
        previous = old["cases"][a.key]["candidate"]
        if a.proposed == a.revised:
            cases[a.key] = dict(archived=previous, candidate=previous)
            continue
        current = {
            phase: evaluate(a, controls, phase, seeds=bank.SEEDS, reference=bank.targets)
            for phase in ("archived", "candidate")
        }
        _check(all(current["archived"][k] == v for k, v in previous.items() if k != "read_ms"))
        cases[a.key] = current
    _check(set(cases) == set(old["cases"]))
    summary = {}
    for arm in ARMS:
        results = [c["candidate"] for c in cases.values() if c["candidate"]["arm"] == arm]
        if bank is study.transfer:
            summary[arm] = summarize(results, seeds=bank.SEEDS)
        else:
            _check(len(results) == 5 and all(x["supported"] and not x["repeat"] for x in results))
            summary[arm] = dict(
                verdicts=Counter(x["verdict"] for x in results),
                cells=Counter(c for x in results for c in x["checks"]),
            )
    return dict(cases=cases, summary=summary)


def replay() -> dict:
    _check(study.fingerprint() == PIN and (ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    groups: dict[str, dict[str, list]] = {"transfer": {}, "boundaries": {}}
    times = []
    observed: Counter[str] = Counter()
    for d, s, fn in study.populations():
        snapshot(next(stream), d, s, seen, True, fixture=fn)
        answer = study.targets(d, s)
        cohort = "boundaries" if s in study.boundaries.SEEDS else "transfer"
        for key, (sql, index) in study.plans(d).items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, s, key) and not row.get("interrupted"))
            point = inspect(row, sql, seen, answer[index])
            observed[point["verdict"]] += 1
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
            groups[cohort].setdefault(key, []).append(point)
    _check(next(stream, None) is None)
    banks = dict(
        transfer=_bank(study.transfer, wide_transfer_replay.replay(), groups["transfer"]),
        boundaries=_bank(study.boundaries, sum_boundary_replay.replay(), groups["boundaries"]),
    )
    return dict(
        events=len(seen),
        controls=sum(observed.values()),
        read_ms=_timings(times),
        observed=observed,
        banks=banks,
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
