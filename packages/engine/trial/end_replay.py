"""Verify locked references and audit additional populations without changing the registered scores."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from trial import five_python_ref, five_sqlite_ref
from trial.end_score import _observe, require, verify_records
from trial.end_to_end import schedule
from trial.five_extra import population as extra
from trial.integer_requests import DOMAINS, PAIRED, linked, release
from trial.integer_truth import SEEDS, fixture
from trial.postgres_load import _sha
from trial.related_fixture import commands, install, project, scoped
from trial.shape_score import snapshot
from trial.transfer_replay import inspect
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

BASE = Path(__file__).resolve().parents[3]
ROOT = BASE / "docs/trials/T-001/end-to-end-five"
SUPPLEMENT = (6, 7)


def requests() -> list[str]:
    """Cross-check the per-call order regenerated from the frozen set of framework messages."""
    raw = (ROOT / "requests.json").read_text(encoding="utf-8")
    require(_sha(raw) == "4674789bd8158863c6ce2779fc1b2aabab547fd838c11cf527e1c63a3553be24")
    proof = json.loads(raw)
    pins = json.loads((ROOT / "inputs.json").read_text(encoding="utf-8"))
    require(proof["schema"] == pins["jobs"] and proof["messages"] == pins["requests"])
    require(len(proof["order"]) == 90)
    return proof["order"]


def verify_requests(records):
    require([r["request"] for r in records] == requests())


def inputs():
    pins = json.loads((ROOT / "inputs.json").read_text(encoding="utf-8"))
    require(pins["candidate"] == "54761de")
    for path, pin in pins["inputs"].items():
        require(_sha((BASE / path).read_text(encoding="utf-8")) == pin)
    bank = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
    from trial.suggestion_catalog import compact

    require(_sha(compact(schedule(bank))) == pins["jobs"])
    return bank, gaps


@lru_cache
def population(d: int, seed: int) -> tuple[tuple, list]:
    if seed in SEEDS:
        return fixture(d, seed)
    require(seed in SUPPLEMENT and d in DOMAINS)
    parents, details = extra(d, seed)
    r = release(d)
    require(len({c[0] for c in details}) == len(details) and 0 < len(details) <= 420)
    require(all(c[8] is is_flag(c[6], r.definition) and c[3] in dict(r.states).values() for c in details))
    require(any(c[7] not in r.permitted_areas for c in details))
    number = 10 * d + seed
    if d in PAIRED:
        b = linked(d)
        require(any(row[3] not in b.permitted_zones for row in parents))
        visible = project(b, parents, details)
        return visible, commands(b, parents, details, number)
    require(not parents)
    view = sorted(c for c in details if c[7] in r.permitted_areas)
    parts = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
    return (view,), [parts]


def targets(supplement: bool):
    values = {}
    for d in DOMAINS:
        for seed in SUPPLEMENT if supplement else SEEDS:
            visible, _ = population(d, seed)
            for i in range(4):
                a = five_python_ref.answer(d, i, visible)
                b = five_sqlite_ref.answer(d, i, visible)
                require(type(a) is type(b) is int and a == b)
                values[d, i, seed] = (a, b)
    return values


def additional(bank, records, execute):
    verify_requests(records)
    verify_records(schedule(bank), records)
    values = targets(True)
    rows = []
    for d in DOMAINS:
        for seed in SUPPLEMENT:
            for r in records:
                if r["domain"] != d or r["repeat"] or r["index"] == 4 or r["kind"] != "sql":
                    continue
                cell = dict(
                    domain=d,
                    index=r["index"],
                    arm=r["arm"],
                    seed=seed,
                    expected=values[d, r["index"], seed][0],
                    observed=None,
                    elapsed_ns=None,
                    error=None,
                )
                _observe(cell, d, r["sql"], execute)
                rows.append(cell)
    return rows


def extra_audit(bank, records, primary, additional_events):
    seen = {a["id"] for r in primary for a in r["audit"]}
    original = len(seen)
    active = []
    events = iter(additional_events)

    def read(d, seed, sql):
        if not active or active[-1] != (d, seed):
            require((d, seed) not in active)
            snapshot(next(events), d, seed, seen, True, fixture=population)
            active.append((d, seed))
        item = next(events)
        require(item["domain"] == d and item["seed"] == seed)
        checked = inspect(item, sql, seen, 0)
        error = {"planner": "plan", "read_error": "read"}.get(checked["verdict"])
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error

    results = additional(bank, records, read)
    require(next(events, None) is None)
    return dict(cells=results, events=len(seen) - original, populations=len(active))


PINS = {
    "decisions.jsonl": "14c3afdfcb1e895167ade3916ca2fdb3e235643cb8e35d2be87ccb05122ba579",
    "controls.jsonl": "6934714b4d2ee7784ace766f3d61d3e17628c88f50e47c5f6b8cfbbee8e9c27e",
    "results.json": "4859d672c99a71867d7f8e8dbaba3a95337fb89d7efc3f779f512db9739db58c",
    "stress.json": "3091c196d5de22296bbfa4991185b81483d23660533cba0c36b9ba70eb2b3076",
}
PRIMARY_END = 229


def audit() -> tuple[dict, dict]:
    """Recompute all statuses and totals from the original decisions and ordered event stream."""
    from trial.end_score import replay

    data = {}
    for name, pin in PINS.items():
        raw = (ROOT / name).read_text(encoding="utf-8")
        require(_sha(raw) == pin)
        data[name] = list(map(json.loads, raw.splitlines())) if name.endswith(".jsonl") else json.loads(raw)
    bank, gaps = inputs()
    records = data["decisions.jsonl"]
    verify_requests(records)
    events = data["controls.jsonl"]
    primary = events[:PRIMARY_END]
    result = replay(bank, records, gaps, targets(False), primary)
    supplement = extra_audit(bank, records, primary, events[PRIMARY_END:])
    require(result == data["results.json"] and supplement == data["stress.json"])
    return result, supplement


if __name__ == "__main__":
    result, extra_results = audit()
    print({k: v["correct"] for k, v in result["arms"].items()})
    print("Verified", result["events"] + extra_results["events"], "audit events")
