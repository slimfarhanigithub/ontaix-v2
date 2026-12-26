"""Verify the frozen group comparison from decisions and audited reads only."""

from __future__ import annotations

import json

from trial import group_path
from trial.combined_replay import pairs
from trial.end_replay import BASE
from trial.end_score import _observe, replay, require, verify_records
from trial.end_to_end import schedule
from trial.group_five_inputs import DIAGNOSTIC, SUPPLEMENT, population, targets
from trial.integer_requests import DOMAINS
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = BASE / "docs/trials/T-001/group-five"


def manifest():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == "178f02237934e955fb5e0f7b436085e6aa9c5477a0f78c697b99187f6cf547bf")
    pins = json.loads(raw)
    require(pins["candidate"] == "762bffc" and len(pins["order"]) == 90)
    for path, pin in pins["inputs"].items():
        require(_sha((BASE / path).read_text(encoding="utf-8")) == pin)
    return pins


def inputs():
    pins = manifest()
    bank = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
    jobs = schedule(bank)
    group_path.preflight(jobs)
    require(_sha(compact(jobs)) == pins["jobs"])
    return bank, gaps


def verify_requests(bank, records):
    jobs = schedule(bank)
    pins = manifest()
    require(_sha(compact(jobs)) == pins["jobs"])
    require([r["request"] for r in records] == pins["order"])
    # Recreate the original serialization even for direct callers of reproduce().
    # The complete decision hash covers timings, every draft and both text digests.
    require(_sha("".join(compact(record) + "\n" for record in records)) == PINS["decisions.jsonl"])
    verify_records(jobs, records)
    for job, record in zip(jobs, records, strict=True):
        if job["arm"] == "native":
            require(_sha(compact(group_path.own(job))) == record["request"])
            group_path.verify(job, record)
        else:
            require("route" not in record and "choice" not in record)
        if record["kind"] == "error":
            ns = record["elapsed_ns"]
            require((ns is None and record["error"] == "lost_in_flight") or (type(ns) is int and ns > 0))
        else:
            require(type(record["guard_ns"]) is int and record["guard_ns"] > 0)


def additional(bank, records, execute):
    verify_requests(bank, records)
    values = targets(True)
    rows = []
    for d in DOMAINS:
        for seed in (*SUPPLEMENT, DIAGNOSTIC):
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


def extra_audit(bank, records, primary, additional_events) -> dict:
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


def reproduce(records, events, primary_end):
    bank, gaps = inputs()
    verify_requests(bank, records)
    primary = events[:primary_end]
    result: dict = replay(bank, records, gaps, targets(), primary)
    supplement = extra_audit(bank, records, primary, events[primary_end:])
    pairs(result["cases"])
    return result, supplement


PINS = {
    "decisions.jsonl": "afcb96958789867ca11610eb52968bfa363abf0df40424c5b1ba2c7a6e9b6426",
    "controls.jsonl": "959b70407272135ebcaed4012124b784599cef65fc7437cf6732f74586da4d0c",
    "results.json": "ad9bddb1440c3a91a2393643ad86d9062cc84a8ce65a0ee116fcef40e00d31e2",
    "stress.json": "ac9eb907e6a34e4c6758e91d18aa3db74320393974275811a7158e2e503430fd",
}
PRIMARY_END = 79


def audit():
    """Reconstruct every mark from the frozen decisions, independent references and ordered audit."""
    data = {}
    for name, pin in PINS.items():
        raw = (ROOT / name).read_text(encoding="utf-8")
        require(_sha(raw) == pin)
        data[name] = list(map(json.loads, raw.splitlines())) if name.endswith(".jsonl") else json.loads(raw)
    result, extras = reproduce(data["decisions.jsonl"], data["controls.jsonl"], PRIMARY_END)
    require(result == data["results.json"] and extras == data["stress.json"])
    return result, extras


if __name__ == "__main__":
    result, extras = audit()
    print({k: v["correct"] for k, v in result["arms"].items()})
    print("Verified", result["events"] + extras["events"], "audit events")
