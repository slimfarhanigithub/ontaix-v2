"""Audit only new reads and reconstruct grades with the exact unchanged prior observations."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from trial import integer_supplement as supplement
from trial import integer_transfer as stress
from trial.holdout_requests import verified
from trial.integer_requests import ARMS, DOMAINS
from trial.integer_transfer_replay import summarize
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_stats import _timings
from trial.wide_sum_study import fingerprint, plans, populations, targets

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/wide-sums"
PIN = "6819de6c78be9d31b4ba0db71d36fdd4359e3048ebd3aad293583857918155f4"
ARCHIVE = "d747b5eddccaeed76d077ed14c237167791319e8e4c8aaef56aea79590853edd"
PREVIOUS = {
    "integer-transfer": "9b44784061246315f469de3d33b71be1f54f644de49d3afdbdec44eac67f65ca",
    "integer-supplement": "159541e26d4d22ea4936057241d70026a85676fd939230a737437769db02180b",
}


def replay() -> dict:
    _check(fingerprint() == PIN and (ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    stream = iter(map(json.loads, verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()))
    seen: set[str] = set()
    setup = next(stream)
    _check(setup["schema"] == "memory")
    (evt,) = setup["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    cases: dict[str, list] = {}
    times = []
    for d, s, fn in populations():
        snapshot(next(stream), d, s, seen, True, fixture=fn)
        answer = targets(d, s)
        for key, (sql, index) in plans(d).items():
            row = next(stream)
            _check((row["domain"], row["seed"], row["key"]) == (d, s, key) and not row.get("interrupted"))
            expected = answer[index]
            point = inspect(row, sql, seen, expected)
            cases.setdefault(key, []).append(dict(point, seed=s, expected=expected))
            if point["read_ms"] is not None:
                times.append(point["read_ms"])
    _check(next(stream, None) is None)
    comparison = {}
    pairs = Counter()
    for folder, pin in PREVIOUS.items():
        historical = json.loads(verified("results.json", pin, folder=ROOT.parent / folder))
        if folder == "integer-transfer":
            seeds = {d: stress.COMMON + stress.WIDE if d == 40 else stress.COMMON for d in DOMAINS}
            name = "full"
        else:
            seeds = {d: supplement.SEEDS for d in DOMAINS}
            name = "supplement"
        baseline = historical["comparison"][name]["candidate"]
        # The prior compiler used separate keys only for changed SQL.
        # Replace its selected observation only for a newly changed draft.
        controls = historical["cases"]
        for a in stress.attempts():
            if a.key not in cases:
                continue
            k = a.key + ("-candidate" if a.proposed != a.revised else "-archived")
            points = [p for p in cases[a.key] if p["seed"] in seeds[a.domain]]
            for old, new in zip(controls[k], points, strict=True):
                _check((old["seed"], old["expected"]) == (new["seed"], new["expected"]))
                pairs[old["verdict"] + "_to_" + new["verdict"]] += 1
            controls[k] = points
        current = {
            arm: summarize(arm, "candidate", controls, by_domain=seeds, reference=targets) for arm in ARMS
        }
        comparison[name] = dict(previous=baseline, combined=current)
    _check(sum(pairs.values()) == sum(map(len, cases.values())))
    return dict(events=len(seen), read_ms=_timings(times), cases=cases, comparison=comparison, pairs=pairs)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
