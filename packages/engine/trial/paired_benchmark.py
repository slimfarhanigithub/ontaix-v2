"""Recompute the paired synthetic trial score offline. Never execute archived SQL."""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from pathlib import Path
from statistics import median

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.validation import validate_drafted_sql
from trial import market_confirm, market_fixture, market_holdout, market_library, market_stress
from trial.evidence_json import read_object

ROOT = Path(__file__).resolve().parents[3] / "docs" / "trials" / "T-001" / "paired"
SETS = {
    "development": (market_fixture, (71, 229, 811), "booking"),
    "validation": (market_holdout, (503, 919, 1433), "booking"),
    "confirmation": (market_confirm, (937, 1553, 2249), "booking"),
    "library": (market_library, (1061, 1789, 3023), "library"),
    "repeat_booking": (market_confirm, (937, 1553, 2249), "booking"),
    "repeat_library": (market_library, (1061, 1789, 3023), "library"),
}
ARMS = ("native", "langchain", "llamaindex", "revised")
FIELDS = {"id", "arm", "input", "output", "cached", "ms", "model", "status", "answers", "verdict"}
MODEL = "gpt-6-sol-2026-09-22"
EVIDENCE = "afb7cf6117f3232f2528760b93a3aa0d0773fd7f38447cb080bc4c0a4152a71f"
STRESS = "37618ca91824c8dcd0379c6f5aa005fbf34c25c46a1384d37dc33cb4fc439971"


def _require(ok: bool, problem: str) -> None:
    if not ok:
        raise ValueError(problem)


SUPPORT = {
    "booking-catalog.json": "f9f97d1824f38fc291b586d77d3752eced7292e699ebb9300767c722a0c2b51e",
    "library-catalog.json": "18246379b271f6f19610955d3c2229277aee866f6d0eaa42a63acf2b68549586",
    "prompts.json": "bb3d73d8b4a16e8b02bee22b1e7c40f8a4c2106d7d99d9140aca9249e815c7c0",
}


def load() -> dict[str, list[dict]]:
    for name, digest in SUPPORT.items():
        content = (ROOT / name).read_text(encoding="utf-8")
        _require(hashlib.sha256(content.encode()).hexdigest() == digest, "Trial input changed")
    raw = (ROOT / "runs.json").read_text(encoding="utf-8")
    _require(hashlib.sha256(raw.encode()).hexdigest() == EVIDENCE, "Archive digest changed")
    return read_object("runs", raw)


def catalog(name: str) -> Catalog:
    path = ROOT / f"{name}-catalog.json"
    return Catalog.model_validate(read_object(path.name, path.read_text(encoding="utf-8")))


def _verdict(row: dict, release: Catalog, gap: str | None, wanted: list[int]) -> str:
    status = proposal_status(row, release, gap)
    if status is not None:
        return status
    values = row["answers"]
    _require(isinstance(values, list) and len(values) == 3, "Missing a population")
    _require(all(type(v) is int or v is None for v in values), "Non-integer result")
    return "correct" if values == wanted else "wrong_value"


def proposal_status(row: dict, release: Catalog, gap: str | None) -> str | None:
    """Return the terminal label for refusals and rejections, or None for a draft to score."""
    fields = set(row) - FIELDS
    _require(FIELDS <= set(row) and fields in ({"sql"}, {"gap"}, {"failed"}), "Ambiguous proposal")
    _require(row["model"] == MODEL and type(row["status"]) is int and row["status"] == 200, "Bad response")
    for field in ("input", "cached", "output", "ms"):
        _require(type(row[field]) is int and row[field] >= 0, "Invalid measurements")
    _require(0 < row["output"] <= 1200 and row["input"] > 0 and row["cached"] <= row["input"], "Bad usage")
    answers = row["answers"]
    if "sql" in row:
        sql = row["sql"]
        _require(isinstance(sql, str) and bool(sql.strip()), "Blank query")
        if gap:
            _require(answers == [], "Executed an unanswerable question")
            return "wrong_gap"
        if not validate_drafted_sql(sql, release).ok:
            _require(answers == [], "Executed a rejected proposal")
            return "out_of_scope"
        return None
    _require(answers == [], "Result without SQL")
    if "failed" in row:
        _require(row["failed"] == "rejected", "Unknown failure")
        return "wrong_gap" if gap else "unavailable"
    reasons = row["gap"]
    _require(isinstance(reasons, list) and bool(reasons), "No explanation")
    _require(all(isinstance(g, str) and g.strip() for g in reasons), "Malformed explanation")
    if not gap:
        return "false_refusal"
    # Reproduce the original case-sensitive tokenization bug in the historical label only.
    words = re.findall("[a-z]+", gap)
    reason = " ".join(reasons).lower()
    present = all(re.search(rf"\b{word}s?\b", reason) for word in words)
    return "correct" if present else "wrong_gap"


def audit(run: dict[str, list[dict]]) -> dict[tuple[str, str], Counter[str]]:
    """Check all arm/question pairs and recompute labels from the recorded observations."""
    _require(set(run) == set(SETS), "Incomplete experiment")
    result: dict[tuple[str, str], Counter[str]] = {}
    for split, (fixture, seeds, name) in SETS.items():
        release = catalog(name)
        gold = [fixture.expected(seed) for seed in seeds]
        arms = (*ARMS, "candidate") if split in ("development", "validation") else ARMS
        remaining = {(arm, q) for arm in arms for q in fixture.QUESTIONS}
        _require(isinstance(run[split], list), "Expected an array of observations")
        for row in run[split]:
            _require(isinstance(row, dict), "Expected a record")
            arm, key = row.get("arm"), row.get("id")
            if not isinstance(arm, str) or not isinstance(key, str):
                raise ValueError("Missing identifiers")
            _require((arm, key) in remaining, "Unknown or repeated pair")
            remaining.remove((arm, key))
            gap = fixture.GAPS.get(key)
            wanted = [] if gap else [answers[key] for answers in gold]
            verdict = _verdict(row, release, gap, wanted)
            _require(row["verdict"] == verdict, f"Label mismatch for {split} {arm} {key} ({verdict})")
            result.setdefault((split, arm), Counter())[verdict] += 1
        _require(not remaining, "Missing pairs")
    return result


def metrics(rows: list[dict], gaps: dict[str, str]) -> tuple[int, int, int]:
    """Report scalar accuracy, actual refusals and case-corrected required terms separately."""
    exact = declined = named = 0
    for row in rows:
        key = row["id"]
        if key not in gaps:
            exact += int(row["verdict"] == "correct")
        elif "gap" in row:
            declined += 1
            terms = re.findall("[a-z]+", gaps[key].lower())
            text = " ".join(row["gap"]).lower()
            named += int(bool(terms) and all(re.search(rf"\b{word}s?\b", text) for word in terms))
    return exact, declined, named


def stress(run: dict[str, list[dict]]) -> list[str]:
    """Cross-check a separate counterexample replay against the injected record populations."""
    raw = (ROOT / "stress.json").read_text(encoding="utf-8")
    _require(hashlib.sha256(raw.encode()).hexdigest() == STRESS, "Stress digest changed")
    observed = read_object("stress", raw)
    deviations: list[str] = []
    for split, (fixture, _, name) in SETS.items():
        if name != "booking":
            continue
        targets = [fixture.expected(seed, population=market_stress.rows) for seed in market_stress.SEEDS]
        for r in run[split]:
            if not r["answers"]:
                continue
            key = f"{split}/{r['arm']}/{r['id']}"
            values = observed.pop(key, None)
            _require(isinstance(values, list) and len(values) == 3, "Missing stress observations")
            _require(all(type(v) is int or v is None for v in values), "Malformed stress value")
            if values != [target[r["id"]] for target in targets]:
                deviations.append(key)
    _require(not observed, "Extra stress observations")
    return deviations


def main() -> None:
    run = load()
    for (split, arm), counts in audit(run).items():
        rows = [r for r in run[split] if r["arm"] == arm]
        times = [r["ms"] for r in rows]
        exact, declined, named = metrics(rows, SETS[split][0].GAPS)
        print(
            f"{split:14} {arm:11} raw {counts['correct']:2}/{len(times)} {median(times):6.1f} ms "
            f"scalar {exact}/18, declined {declined}/6, named {named}/6"
        )
    print("Stress deviations", stress(run))


if __name__ == "__main__":
    main()
