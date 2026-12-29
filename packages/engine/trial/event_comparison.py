"""Audit paired event trials from frozen observations. No services or model credentials."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from statistics import median

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial import aggregate_holdout, paired_benchmark, visit_holdout
from trial.evidence_json import read_object

BASE = ("final", "events")
ALL = (*BASE, "langchain", "llamaindex")
SPLITS = {
    "machines": (aggregate_holdout, (6413, 7237, 8501), BASE),
    "visits": (visit_holdout, (9043, 10067, 11731), ALL),
    "repeat": (visit_holdout, (9043, 10067, 11731), ALL),
}
FILE = paired_benchmark.ROOT / "events.json"
DIGEST = "7513b894708b124cf07319c37472aa4e767dff849c6481ae4b617e72c70551ce"


@dataclass(frozen=True)
class Result:
    total: int
    exact: int
    wrong: int
    unavailable: int
    false_refusals: int
    declined: int
    terms: int
    median_ms: float
    estimated_eur: float


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    if hashlib.sha256(raw.encode()).hexdigest() != DIGEST:
        raise ValueError("Event trial archive changed.")
    return read_object(FILE.name, raw)


def summarize(rows: list[dict], gaps: dict[str, str]) -> Result:
    exact, declined, named = paired_benchmark.metrics(rows, gaps)
    eligible = [r for r in rows if r["id"] not in gaps]
    wrong = sum(r["verdict"] == "wrong_value" for r in eligible)
    false = sum(r["verdict"] == "false_refusal" for r in eligible)
    cost = (
        sum(
            (r["input"] - r["cached"]) * 2.187685 + r["cached"] * 0.218769 + r["output"] * 10.938426
            for r in rows
        )
        / 1_000_000
    )
    return Result(
        len(rows),
        exact,
        wrong,
        len(eligible) - exact - wrong - false,
        false,
        declined,
        named,
        median(r["ms"] for r in rows),
        cost,
    )


def audit(data: dict) -> dict[tuple[str, str], Result]:
    """Recompute scores with the original questions, releases and seeds.

    Check the release and native shape contract offline. Live planning, model
    output and observed results are fixed evidence and cannot be re-run here.
    """
    frozen = load()
    if data.keys() != frozen.keys() or any(
        data[k] != frozen[k] for k in ("control", "candidate", "suffix", "framework_suffix")
    ):
        raise ValueError("Different prompt or experiment.")
    scores = {}
    for split, (fixture, seeds, arms) in SPLITS.items():
        branch = data[split]
        if not isinstance(branch, dict) or set(branch) != {"release", "rows", "seeds", "questions", "gaps"}:
            raise ValueError("Unexpected event study fields.")
        if branch["release"] != frozen[split]["release"] or branch["seeds"] != list(seeds):
            raise ValueError("Unexpected release or population.")
        if branch["questions"] != fixture.QUESTIONS or branch["gaps"] != fixture.GAPS:
            raise ValueError("Question set changed.")
        release = Catalog.model_validate(branch["release"])
        wanted = [fixture.expected(seed) for seed in seeds]
        pending = {(arm, q) for arm in arms for q in fixture.QUESTIONS}
        records = branch["rows"]
        if not isinstance(records, list):
            raise ValueError("Missing trials.")
        for row in records:
            if (
                not isinstance(row, dict)
                or not isinstance(row.get("arm"), str)
                or not isinstance(row.get("id"), str)
            ):
                raise ValueError("Malformed event response.")
            arm, key = row["arm"], row["id"]
            if (arm, key) not in pending:
                raise ValueError("Unknown or repeated proposal.")
            pending.remove((arm, key))
            gap = fixture.GAPS.get(key)
            values = [] if gap else [gold[key] for gold in wanted]
            if row.get("verdict") != paired_benchmark._verdict(row, release, gap, values):
                raise ValueError("Recorded label disagrees with regenerated values.")
            if "sql" in row and arm in BASE:
                check, tree = resolve_drafted_sql(row["sql"], release)
                if not check.ok or not single_aggregate(tree):
                    raise ValueError("Native proposal did not meet the trial contract.")
        if pending:
            raise ValueError("Incomplete set of questions.")
        for arm in arms:
            scores[split, arm] = summarize([r for r in records if r["arm"] == arm], fixture.GAPS)
    # Exact JSON types matter. Python equality alone equates True, 1 and 1.0.
    if json.dumps(data, sort_keys=True) != json.dumps(frozen, sort_keys=True):
        raise ValueError("Changed observation.")
    return scores


def stress(data: dict) -> list[str]:
    """Compare eligible, previously correct proposals on the unmatched-visit replay."""
    observed = data["stress"]
    needed = set()
    changed = []
    for split in ("visits", "repeat"):
        seeds = SPLITS[split][1]
        truth = [visit_holdout.expected(seed) for seed in seeds]
        for row in data[split]["rows"]:
            key = row["id"]
            if key not in {"A11", "A13", "A14"} or not row["answers"] or None in row["answers"]:
                continue
            name = f"{split}/{row['arm']}/{key}"
            needed.add(name)
            answers = observed.get(name)
            if (
                not isinstance(answers, list)
                or len(answers) != len(seeds)
                or not all(type(a) is int for a in answers)
            ):
                raise ValueError("Incomplete unmatched-visit replay.")
            if row["verdict"] == "correct" and answers != [gold[key] for gold in truth]:
                changed.append(name)
    if set(observed) != needed:
        raise ValueError("Unexpected unmatched-visit replay.")
    return changed


if __name__ == "__main__":
    data = load()
    for (split, arm), r in audit(data).items():
        print(
            f"{split:10} {arm:11} exact {r.exact}/16 declined {r.declined}/4 named {r.terms}/4 "
            f"wrong {r.wrong} unavailable {r.unavailable} false refusals {r.false_refusals} "
            f"median {r.median_ms:.1f} ms EUR {r.estimated_eur:.5f}"
        )
    print("New errors on unmatched visits", stress(data))
