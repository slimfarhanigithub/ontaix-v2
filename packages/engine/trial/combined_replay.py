"""Audit the combined study without calling a model or accessing a live database."""

from __future__ import annotations

import json
from functools import lru_cache

from trial import combined_edges, combined_path, combined_python_ref, combined_sqlite_ref
from trial.end_replay import BASE
from trial.end_score import _observe, require, verify_records
from trial.end_to_end import schedule
from trial.entity_trial import fixture
from trial.integer_requests import DOMAINS, PAIRED, linked, release
from trial.integer_truth import SEEDS
from trial.postgres_load import _sha
from trial.related_fixture import commands, install, project, scoped
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

ROOT = BASE / "docs/trials/T-001/combined-five"
SUPPLEMENT = (6, 7, 8, 9, 10)


def manifest():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == "b92decee7448577f7bd4dd82d7b018b17335949c85e149ea6971da81d3aab572")
    pins = json.loads(raw)
    require(pins["candidate"] == "01f51ee" and len(pins["order"]) == 90)
    for path, pin in pins["inputs"].items():
        require(_sha((BASE / path).read_text(encoding="utf-8")) == pin)
    return pins


def inputs():
    pins = manifest()
    bank = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
    jobs = schedule(bank)
    combined_path.preflight(jobs)
    require(_sha(compact(jobs)) == pins["jobs"])
    return bank, gaps


def verify_requests(bank, records):
    jobs = schedule(bank)
    pins = manifest()
    require(_sha(compact(jobs)) == pins["jobs"])
    require([r["request"] for r in records] == pins["order"])
    verify_records(jobs, records)
    for job, record in zip(jobs, records, strict=True):
        if job["arm"] == "native":
            require(_sha(compact(combined_path.own(job))) == record["request"])
            combined_path.verify(job, record)


@lru_cache
def population(d: int, seed: int) -> tuple[tuple, list]:
    if seed in range(10):
        return fixture(d, seed)
    require(seed == 10 and d in DOMAINS)
    parents, details = combined_edges.population(d)
    r = release(d)
    require(len({c[0] for c in details}) == len(details) and 0 < len(details) <= 420)
    require(all(c[8] is is_flag(c[6], r.definition) and c[3] in dict(r.states).values() for c in details))
    require(any(c[7] not in r.permitted_areas for c in details))
    number = 1000 + d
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
                a = combined_python_ref.answer(d, i, visible)
                b = combined_sqlite_ref.answer(d, i, visible)
                require(type(a) is type(b) is int and a == b)
                values[d, i, seed] = (a, b)
    return values


def additional(bank, records, execute):
    verify_requests(bank, records)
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


def pairs(cases: list[dict]) -> dict:
    """Compare one outcome per original question. Never treat populations or repeats as extra wins."""
    from trial.end_to_end import ARMS

    groups = {arm: set() for arm in ARMS}
    seen = set()
    for c in cases:
        key = c["domain"], c["index"]
        item = c["arm"], key, c["repeat"]
        require(item not in seen and c["arm"] in groups and type(c["repeat"]) is bool)
        seen.add(item)
        if not c["repeat"] and c["status"] in ("correct", "correct_gap"):
            groups[c["arm"]].add(key)
    require(
        seen
        == {
            (a, (d, i), rep)
            for a in ARMS
            for d in DOMAINS
            for rep in (True, False)
            for i in ((2,) if rep else range(5))
        }
    )
    native = groups.pop("native")
    return {
        a: dict(
            native_only=len(native - peer),
            peer_only=len(peer - native),
            both=len(native & peer),
            neither=15 - len(native | peer),
        )
        for a, peer in groups.items()
    }
