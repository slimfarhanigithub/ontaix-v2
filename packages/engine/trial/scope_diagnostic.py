"""Separate, synthetic-only stage diagnostics after the comparison was sealed."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from statistics import median

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftRefused
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial import paired_benchmark, placement_edges, scope_comparison, scope_release
from trial.evidence_json import read_object

PROTOCOL = "929d6fc6d94c00793d75179d3be349f4aa11e49ef76a8643cf0ac7a2b0708045"
STAGES = ("response", "release", "shape", "physical", "plan", "plan failure")
QUESTIONS = {"repairs": ("A01", "A02", "A03"), "fares": ("A07", "A09"), "depot": ("A08",)}
PATHS = ("native", "native_candidate")


def order(name: str) -> list[tuple[int, str, str]]:
    pairs = [(q, PATHS[(i + j) % 2]) for i, q in enumerate(QUESTIONS[name]) for j in range(2)]
    return [(turn, q, a) for turn in (1, 2, 3) for q, a in (pairs if turn != 2 else pairs[::-1])]


def classify(refused: DraftRefused, sql: str | None, release: Catalog, planned: bool) -> str:
    """Identify a failed first attempt with a closed vocabulary. Do not retain diagnostic text."""
    if not refused.failed or refused.attempts != 1:
        raise ValueError("Expected a single technical rejection.")
    if refused.reason == "the query plan could not be validated":
        return "plan failure"
    # Earlier one-attempt runs used the plural. Preserve their stage classification.
    exhausted = refused.reason in ("no valid query after 1 attempt", "no valid query after 1 attempts")
    if not exhausted or not isinstance(sql, str) or not sql.strip():
        return "response"
    sql = sql.strip().rstrip(";")
    checked, tree = resolve_drafted_sql(sql, release)
    if not checked.ok:
        return "release"
    if not single_aggregate(tree):
        return "shape"
    if not scope_release.allowed(sql, release):
        return "physical"
    if not planned:
        raise ValueError("Missing validation evidence.")
    return "plan"


FILE = paired_benchmark.ROOT / "scalar-diagnosis.json"
DIGEST = "6b401517e1181d59f2a5676162b78543da4e4450e5439e7231401cd3a47bb9bf"
FIELDS = {
    "domain",
    "id",
    "pass",
    "arm",
    "model",
    "prompt_sha256",
    "status",
    "ms",
    "input",
    "output",
    "cached",
    "answers",
    "times",
    "extra",
    "extra_times",
}


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent diagnostic observations.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(hashlib.sha256(raw.encode()).hexdigest() == DIGEST)
    return read_object(FILE.name, raw)


def _matches(values: list, times: list, expected: list[int | None]) -> bool:
    _check(len(values) == len(times) == len(expected))
    for value, pair in zip(values, times, strict=True):
        _check(value is None or type(value) is int)
        _check(len(pair) == 2 and all(type(t) is int and t > 0 for t in pair))
    return values == expected


def _result(row: dict, name: str, q: str) -> str:
    fields = set(row) - FIELDS
    if fields != {"sql"}:
        _check(row["answers"] == row["times"] == row["extra"] == row["extra_times"] == [])
        if fields == {"refused"}:
            _check(row["refused"] is True)
            return "false refusal"
        _check(fields == {"stage"} and row["stage"] in STAGES)
        return row["stage"]
    (catalog,) = scope_release.catalogs(name)
    valid, tree = resolve_drafted_sql(row["sql"], catalog)
    _check(valid.ok and single_aggregate(tree) and scope_release.allowed(row["sql"], catalog))
    fixture = scope_release.FIXTURES[name]
    gold = [fixture.expected(seed)[q] for seed in scope_release.seeds(name)]
    extra = [] if name == "depot" else [g[q] for _, g in placement_edges.extra(name)]
    primary_ok = _matches(row["answers"], row["times"], gold)
    extra_ok = _matches(row["extra"], row["extra_times"], extra)
    return "correct" if primary_ok and extra_ok else "wrong"


def audit(data: dict) -> dict[str, Counter[str]]:
    """Compare recorded answers against all six populations and every applicable extra."""
    _check(set(data) == {"protocol", "observations"})
    _check(hashlib.sha256("\n".join(data["protocol"]).encode()).hexdigest() == PROTOCOL)
    cases = scope_comparison.load()["sets"]
    selected = {
        (n, r["id"])
        for n, c in cases.items()
        for r in c["observations"]
        if r["arm"] in PATHS and r.get("failed") == "rejected"
    }
    _check(selected == {(n, q) for n, ids in QUESTIONS.items() for q in ids})
    expected = [(n, *item) for n in QUESTIONS for item in order(n)]
    rows = data["observations"]
    _check(len(expected) == len(rows) == 36)
    totals: dict[str, Counter[str]] = {arm: Counter() for arm in PATHS}
    for row, (name, turn, q, arm) in zip(rows, expected, strict=True):
        _check(FIELDS <= set(row))
        _check((row["domain"], row["pass"], row["id"], row["arm"]) == (name, turn, q, arm))
        pins = [r["prompt_sha256"] for r in cases[name]["observations"] if r["arm"] == arm and r["id"] == q]
        _check(pins == [row["prompt_sha256"]] * 2)
        _check(row["model"] == "gpt-6-sol-2026-09-22" and row["status"] == 200)
        _check(all(type(row[k]) is int for k in ("pass", "input", "output", "cached", "ms", "status")))
        _check(0 <= row["cached"] <= row["input"] < 5000 and row["input"] > 0)
        _check(0 < row["output"] <= 1200 and row["ms"] > 0)
        totals[arm][_result(row, name, q)] += 1
    _check(len(rows) * (5000 * 2.187685 + 1200 * 10.938426) / 1_000_000 < 1)
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return totals


if __name__ == "__main__":
    archive = load()
    for arm, counts in audit(archive).items():
        group = [r for r in archive["observations"] if r["arm"] == arm]
        cost = (
            sum(
                (r["input"] - r["cached"]) * 2.187685 + r["cached"] * 0.218769 + r["output"] * 10.938426
                for r in group
            )
            / 1_000_000
        )
        ms = median(r["ms"] for r in group)
        print(f"{arm} {dict(counts)} median {ms:.1f} ms EUR {cost:.6f}")
