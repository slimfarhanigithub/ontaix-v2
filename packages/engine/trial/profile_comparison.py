"""Audit the recorded synthetic profile study without Trino, credentials or model calls."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from statistics import median

from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial import definition_comparison, event_comparison, frozen_profiles, paired_benchmark
from trial.evidence_json import read_object

FILE = paired_benchmark.ROOT / "profiles.json"
SHA = "c4a57f04c56775f2893c1d25e5c87bd3f7ccd95cab612e6c6de5bae619f5a568"
ARMS = ("native", "langchain", "batch", "llamaindex")


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent profile experiment.")


def _ns(value: int) -> int:
    _check(type(value) is int and value > 0)
    return value


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == SHA)
    return read_object(FILE.name, raw)


@dataclass(frozen=True)
class Timing:
    reads: int
    guard_ns: int
    profile_ns: int
    elapsed_ns: int


def timing(runs: list[dict]) -> dict[tuple[str, int, bool, bool], Timing]:
    pending = {
        (name, seed, reverse, reuse)
        for name, (fixture, *_) in definition_comparison.STUDIES.items()
        for seed in fixture.SEEDS[:2]
        for reverse in (False, True)
        for reuse in (False, True)
    }
    result = {}
    for run in runs:
        name, seed, reverse, reuse = key = run["name"], run["seed"], run["reverse"], run["reuse"]
        _check(type(seed) is int and type(reverse) is bool and type(reuse) is bool and key in pending)
        pending.remove(key)
        questions = list(definition_comparison.STUDIES[name][0].QUESTIONS)
        if reverse:
            questions.reverse()
        records = run["records"]
        _check([record["id"] for record in records] == questions)
        reads = 1  # closing snapshot verification
        guard = _ns(run["final_guard_ns"])
        profiles = 0
        for i, row in enumerate(records):
            _check(row["context"] == frozen_profiles.PINS[seed][1])
            _check(type(row["reads"]) is int and row["reads"] == (0 if reuse and i else 3))
            reads += 1 + row["reads"]
            guard += _ns(row["guard_ns"])
            profiles += _ns(row["profile_ns"])
        elapsed = _ns(run["elapsed_ns"])
        _check(reads == run["source_reads"] and elapsed >= _ns(run["init_ns"]) + guard + profiles)
        result[key] = Timing(reads, guard, profiles, elapsed)
    _check(not pending)
    return result


def _native_request(row: dict, context: str, system: str, question: str) -> None:
    expected = f"{system}\nCatalog:\n{context}\n\nQuestion: {question}"
    _check(row["prompt_sha256"] == _hash(expected))
    reads = row["reads"]
    plans = row["plans"]
    _check(type(reads) is int and reads == (0 if row["arm"] == "batch" and row["id"] != "A01" else 3))
    _check(type(plans) is int and plans in (0, 1))
    if "sql" in row:
        _check(plans == 1)
    if "gap" in row:
        _check(plans == 0)
    _check(_ns(row["guard_ns"]) + _ns(row["profile_ns"]) <= row["elapsed_ns"])


def linebreaks(data: dict) -> dict[str, tuple[int, int]]:
    """Replay labels only, using the earlier two-state ticket substitutions."""
    eligible = {
        (r["arm"], r["id"])
        for r in data["responses"]
        if r["name"] == "repairs"
        and r["id"] in {"A08", "A09", "A11"}
        and r["verdict"] == "correct"
        and "sql" in r
    }
    expected = {
        seed: definition_comparison.repair_holdout.expected(seed) for seed in definition_comparison.CONTROLS
    }
    pending = {(arm, key, seed) for arm, key in eligible for seed in expected}
    counts: dict[str, tuple[int, int]] = {}
    for record in data["linebreaks"]:
        arm, key, seed = pair = record["arm"], record["id"], record["seed"]
        _check(pair in pending and type(record["observed"]) is int)
        pending.remove(pair)
        hits, total = counts.get(arm, (0, 0))
        counts[arm] = (hits + int(record["observed"] == expected[seed][key]), total + 1)
    _check(not pending)
    return counts


def audit(data: dict) -> dict[tuple[str, str, str], event_comparison.Result]:
    """Rebuild the exact native messages and all labels, checking historical records last."""
    timing(data["timings"])
    linebreaks(data)
    scores = {}
    _check(len(data["responses"]) == 160)
    for name, (fixture, *_) in definition_comparison.STUDIES.items():
        doc = definition_comparison.load(name)
        catalog = frozen_profiles.release(name)
        context = data["contexts"][name]
        _check(_hash(context) == frozen_profiles.PINS[fixture.SEEDS[0]][1])
        block = doc["glossary_prefix"] + json.dumps(doc["glossary"], separators=(",", ":"))
        rows = [r for r in data["responses"] if r["name"] == name]
        expected_order = [(q, ARMS[(i + j) % 4]) for i, q in enumerate(fixture.QUESTIONS) for j in range(4)]
        _check([(r["id"], r["arm"]) for r in rows] == expected_order)
        wanted = [fixture.expected(seed) for seed in fixture.SEEDS + fixture.BOUNDARY_SEEDS]
        for record in rows:
            key, arm = record["id"], record["arm"]
            native = arm in ("native", "batch")
            _check(_ns(record["elapsed_ns"]) + 500_000 >= record["ms"] * 1_000_000)
            if native:
                question = f"{fixture.QUESTIONS[key]}\n\n{block} {data['suffix']}"
                _native_request(record, context, data["system"], question)
            extras = {"name", "elapsed_ns", "prompt_sha256", "boundary", "boundary_verdict"}
            if native:
                extras.update(("guard_ns", "profile_ns", "reads", "plans"))
            row = {k: v for k, v in record.items() if k not in extras}
            status = paired_benchmark.proposal_status(row, catalog, fixture.GAPS.get(key))
            if native and "sql" in row:
                valid, tree = resolve_drafted_sql(row["sql"], catalog)
                _check(valid.ok and single_aggregate(tree))
            for values, label, targets in (
                (row["answers"], row["verdict"], wanted[:3]),
                (record["boundary"], record["boundary_verdict"], wanted[3:]),
            ):
                if status is None:
                    _check(label == definition_comparison._label(values, [gold[key] for gold in targets]))
                else:
                    _check(values == [] and label == status)
        for part, field in (("standard", "verdict"), ("boundary", "boundary_verdict")):
            for arm in ARMS:
                group = [{**r, "verdict": r[field]} for r in rows if r["arm"] == arm]
                scores[name, part, arm] = event_comparison.summarize(group, fixture.GAPS)
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return scores


if __name__ == "__main__":
    data = load()
    samples = timing(data["timings"])
    print("Line break checks", linebreaks(data))
    for reuse in (False, True):
        group = [sample for key, sample in samples.items() if key[-1] == reuse]
        seconds = [sample.elapsed_ns / 1e9 for sample in group]
        print(
            f"reuse {reuse} median {median(seconds):.3f}s range {min(seconds):.3f} to {max(seconds):.3f}s "
            f"reads per series {group[0].reads}"
        )
    for (name, part, arm), score in audit(data).items():
        print(
            f"{name} {part} {arm} exact {score.exact}/16 wrong {score.wrong} "
            f"declined {score.false_refusals} blocked {score.unavailable} named gaps {score.terms}/4 "
            f"median HTTP {score.median_ms:.1f} ms EUR {score.estimated_eur:.6f}"
        )
