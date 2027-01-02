"""Audit one-attempt parcel results and matched native corrections without running SQL."""

from __future__ import annotations

import hashlib
import json

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial import event_comparison, paired_benchmark, parcel_holdout
from trial.evidence_json import read_object

FILE = paired_benchmark.ROOT / "parcels.json"
DIGEST = "259964fb08a91dd7b935a88d06b521f08105122d67bc6a29db3174eca4700510"
SEEDS = (12227, 13591, 14939)
BOUNDARY = (15017, 15036, 15016)
FIRST = ("final", "langchain", "llamaindex")
RETRY = ("control", "events")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    if hashlib.sha256(raw.encode()).hexdigest() != DIGEST:
        raise ValueError("Parcel study changed.")
    return read_object(FILE.name, raw)


def combine(first: list[dict], second: list[dict]) -> list[dict]:
    """Use one final outcome per question. Charge the original request in both paths."""
    pending = {r["id"]: r for r in second}
    if len(pending) != len(second) or set(pending) != {r["id"] for r in first if r.get("retryable")}:
        raise ValueError("Mismatched retries.")
    result = []
    for row in first:
        retry = pending.get(row["id"])
        if retry is None:
            result.append(row)
        else:
            totals = {k: row[k] + retry[k] for k in ("ms", "input", "output", "cached")}
            result.append({**retry, **totals})
    return result


def boundary(data: dict) -> tuple[int, int]:
    """Compare the recorded rates and the separate integer experiment with the same references."""
    rates = {"A05", "A19", "A20"}
    needed = {(seed, arm, key) for seed in BOUNDARY for arm in FIRST for key in rates}
    wanted = {seed: parcel_holdout.expected(seed) for seed in BOUNDARY}
    before = after = 0
    for row in data["boundary"]:
        seed, arm, key = row["seed"], row["arm"], row["id"]
        if (seed, arm, key) not in needed or any(type(row[k]) is not int for k in ("observed", "integer")):
            raise ValueError("Invalid rate observation.")
        needed.remove((seed, arm, key))
        before += row["observed"] == wanted[seed][key]
        after += row["integer"] == wanted[seed][key]
    if needed:
        raise ValueError("Incomplete rate observations.")
    return before, after


def audit(data: dict) -> dict[str, event_comparison.Result]:
    """Regenerate independent references and check each proposal and retry exactly once."""
    if json.dumps(data, sort_keys=True) != json.dumps(load(), sort_keys=True):
        raise ValueError("Changed parcel observation.")
    if (
        data["questions"] != parcel_holdout.QUESTIONS
        or data["gaps"] != parcel_holdout.GAPS
        or data["seeds"] != list(SEEDS)
    ):
        raise ValueError("Changed experiment.")
    release = Catalog.model_validate(data["release"])
    wanted = [parcel_holdout.expected(seed) for seed in SEEDS]
    initial = [r for r in data["first"] if r["arm"] == "final"]
    triggers = {r["id"] for r in initial if r.get("retryable")}
    pending = {(a, k) for a in FIRST for k in parcel_holdout.QUESTIONS}
    pending.update((a, k) for a in RETRY for k in triggers)
    feedback = {}
    for row in data["first"] + data["retry"]:
        arm, key = row["arm"], row["id"]
        if (arm, key) not in pending:
            raise ValueError("Unexpected parcel proposal.")
        pending.remove((arm, key))
        gap = parcel_holdout.GAPS.get(key)
        expected = [] if gap else [gold[key] for gold in wanted]
        normalized = row.copy()
        if arm in RETRY:
            digest = normalized.pop("feedback_sha256")
            if digest != feedback.setdefault(key, digest):
                raise ValueError("Different correction input.")
        if arm == "final" and normalized.pop("retryable", False):
            if gap or row.get("failed") != "rejected" or not normalized.pop("feedback_source")["sql"]:
                raise ValueError("Unexpected correction trigger.")
        if row["verdict"] != paired_benchmark._verdict(normalized, release, gap, expected):
            raise ValueError("Inconsistent parcel label.")
        if "sql" in row and (arm == "final" or arm in RETRY):
            check, tree = resolve_drafted_sql(row["sql"], release)
            if not check.ok or not single_aggregate(tree):
                raise ValueError("Unexpected native draft.")
    if pending:
        raise ValueError("Missing parcel proposal.")
    scores = {}
    for arm in FIRST:
        rows = [r for r in data["first"] if r["arm"] == arm]
        scores[arm] = event_comparison.summarize(rows, parcel_holdout.GAPS)
    for arm in RETRY:
        rows = combine(initial, [r for r in data["retry"] if r["arm"] == arm])
        scores[arm] = event_comparison.summarize(rows, parcel_holdout.GAPS)
    boundary(data)
    return scores


if __name__ == "__main__":
    data = load()
    for arm, result in audit(data).items():
        print(
            f"{arm:11} exact {result.exact}/20 named declines {result.terms}/4 "
            f"wrong {result.wrong} unavailable {result.unavailable} false refusals {result.false_refusals} "
            f"median {result.median_ms:.1f} ms EUR {result.estimated_eur:.5f}"
        )
    before, after = boundary(data)
    print(f"Rate boundary checks out of 27, original {before}, integer diagnostic {after}")
