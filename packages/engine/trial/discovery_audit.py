"""Cross-check T-001 proposals against regenerated facts, without assigning business labels."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ontaix_engine.models.candidates import DiscoveryResult
from trial import native_repeat, rescore, truth
from trial.evidence_json import read_object

ROOT = native_repeat.ROOT
RUNS = {
    "native": (
        ROOT.parent / "discovery-native.json",
        "a36278492cdf56aaa3d92d9ec715e03e4d4d26db07030fbb0e4efcc287bb41c7",
    ),
    "nvidia": (
        ROOT.parent / "discovery-nvidia.json",
        "f9ae2b57c23d841fdb1e2704d3f6dee4d5dab4bb88bdfabb8173798272791b7f",
    ),
    "repeat": (ROOT / "discovery.json", native_repeat.DIGESTS["discovery"]),
}
CHECKS = ROOT / "object-checks.json"
DIGEST = "e3d0ebf60e769b8b736da6d1d4a87be25da1a96d4ffb8b48fe2497cee6fee793"
Key = tuple[str, str, str]
Target = tuple[str, str, int, int]
Finding = tuple[int, Target | None]


@dataclass(frozen=True)
class Review:
    suggestions: Counter[str]
    names: int
    checked: int
    flagged_filler: int


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent discovery measurements.")


def _read(path: Path, digest: str) -> dict:
    text = path.read_text(encoding="utf-8")
    _check(hashlib.sha256(text.encode()).hexdigest() == digest)
    return read_object(path.name, text)


def load() -> dict:
    data = {name: _read(path, digest) for name, (path, digest) in RUNS.items()}
    data["checks"] = _read(CHECKS, DIGEST)
    return data


def age_flags(objects: dict, field: str) -> dict[Key, Finding]:
    dated = {k: (r[field][0], datetime.fromisoformat(r[field][1])) for k, r in objects.items() if r[field]}
    newest = max(time for _, time in dated.values())
    return {
        ("stale_table", path, col): ((newest - time).days, None)
        for path, (col, time) in dated.items()
        if (newest - time).days >= 365
    }


def _facts(snapshot: dict, reference: dict) -> dict[Key, Finding]:
    stamp = reference["generator"]
    _check(stamp["seed"] == snapshot["seed"] and stamp["as_of"] == snapshot["as_of"])
    _check(snapshot["volume_sha256"] == stamp["data_sha256"] == native_repeat.TRUTH)
    ddl = Path(__file__).parent / "trino" / "declare_contracts.sql"
    _check(snapshot["files_sha256"] == hashlib.sha256(ddl.read_text(encoding="utf-8").encode()).hexdigest())
    objects = snapshot["objects"]
    _check(len(objects) == 147)
    named = {
        truth.table_ref(c["source"], c["table"]).qualified: c
        for c in reference["reference_model"]["concepts"]
    }
    _check({p for p, t in objects.items() if t["role"] == "named"} == named.keys())
    wanted = age_flags(objects, "latest")
    for path, c in named.items():
        table = objects[path]
        _check(table["rows"] == c["rows"])
        for prop in c["properties"]:
            col = table["columns"][prop["column"]]
            _check(col["bound"] and col["filled"] == prop["filled"])
        for name, f in table["columns"].items():
            filled, distinct = f["filled"], f["distinct"]
            _check(type(filled) is int and type(distinct) is int and 0 <= distinct <= filled <= table["rows"])
            if f["bound"] and 0 < filled < table["rows"]:
                wanted["missing_values", path, name] = (table["rows"] - filled, None)
            if distinct < filled and (f["key"] or 100 * distinct >= 98 * filled):
                kind = "non_unique_key" if f["key"] else "near_unique_repeats"
                wanted[kind, path, name] = (filled - distinct, None)
    relationships = reference["reference_model"]["relationships"]
    _check(len(snapshot["links"]) == len(relationships) + 1)
    for n, r in enumerate(snapshot["links"]):
        missing = r["rows"] - r["matched"]
        _check(0 <= r["missing_targets"] <= missing and bool(missing) == bool(r["missing_targets"]))
        different = r["types"][0] != r["types"][1]
        if n < len(relationships):
            edge = relationships[n]
            origin, field = truth.column_ref(edge["column"])
            dest, key = truth.column_ref(edge["refers_to"])
            _check(
                (r["source"], r["column"], r["target"], r["key"])
                == (origin.qualified, field, dest.qualified, key)
            )
            _check(
                edge["rows"] == r["rows"]
                and edge["unmatched"] == missing
                and edge["types_differ"] == different
            )
        target = (r["target"], r["key"], r["matched"], r["missing_targets"])
        if missing:
            wanted["orphans", r["source"], r["column"]] = (missing, target)
        if different and r["matched"]:
            # The only distinct type pairs here are text to integer.
            _check(r["types"] == ["varchar(10)", "bigint"])
            wanted["mismatched_join_types", r["source"], r["column"]] = (r["rows"], target)
    return wanted


def _findings(name: str, result: DiscoveryResult, wanted: dict[Key, Finding]) -> set[Key]:
    if name == "nvidia":
        _check(not result.defects)
        return set()
    seen = set()
    for r in result.defects:
        _check(r.column is not None)
        key = (r.kind, r.table.qualified, r.column or "")
        _check(key in wanted and key not in seen)
        count, target = wanted[key]
        _check(r.count == count)
        if target is not None and name == "native":
            # The original archive predates structured target counts. Only verify the
            # original column, count and the uniquely identified directed join.
            endpoints = [
                (j.to_table.qualified, j.to_column)
                for j in result.joins
                if j.from_table == r.table and j.from_column == r.column
            ]
            _check(endpoints == [target[:2]] and r.target is None)
        else:
            t = r.target
            _check(
                (None if t is None else (t.table.qualified, t.column, t.matched, t.missing_targets)) == target
            )
        seen.add(key)
    absent = (
        {("mismatched_join_types", "erp.logistics.goods_receipt", "po_ref")} if name == "native" else set()
    )
    _check(wanted.keys() - seen == absent)
    return seen


def review(name: str, report: dict, objects: dict, wanted: dict[Key, Finding]) -> Review:
    _check(report["truth_data_sha256"] == native_repeat.TRUTH and report["scope_tables"] == len(objects))
    result = rescore._read_discovery(name, report)
    seen = _findings(name, result, wanted)
    bound = {c.table.qualified for c in result.concepts}
    new = {c.table.qualified for c in result.new_concepts}
    _check(len(new) == len(result.new_concepts) and not new & bound)
    _check(bound <= objects.keys())
    expected = {p for p, v in objects.items() if v["rows"] or name == "nvidia"} - bound
    _check(new == expected)
    counts = Counter(("empty " if not objects[p]["rows"] else "") + objects[p]["role"] for p in new)
    names = len({c.name for c in result.new_concepts})
    return Review(counts, names, len(seen), sum(objects[path]["role"] == "filler" for _, path, _ in seen))


def audit(data: dict) -> dict[str, Review]:
    reference = _read(ROOT / "reference.json", native_repeat.DIGESTS["reference"])
    wanted = _facts(data["checks"], reference)
    reviews = {name: review(name, data[name], data["checks"]["objects"], wanted) for name in RUNS}
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return reviews


if __name__ == "__main__":
    evidence = load()
    for label, check in audit(evidence).items():
        print(label, check)
    inventory = evidence["checks"]["objects"]
    for field in ("latest", "past"):
        print(
            field,
            sum(bool(x[field]) for x in inventory.values()),
            "dated",
            len(age_flags(inventory, field)),
            "warnings",
        )
    print("Other controls", evidence["checks"]["controls"])
