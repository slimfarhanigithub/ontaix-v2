"""Verify the definition trials offline. No model calls or execution of saved drafts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial import event_comparison, inspection_holdout, paired_benchmark, repair_holdout
from trial.evidence_json import read_object

ARMS = ("native", "langchain", "llamaindex")
STUDIES = {
    "repairs": (
        repair_holdout,
        "_glossary",
        "61d17a6b9d549a0dab71aea98b8b61088f609e641ab2d4feae8b7aaac7d6a3e1",
    ),
    "inspections": (
        inspection_holdout,
        "_linked",
        "b9369c3c2c5827abdc15fce19f4b43c79b2fac854f05e0bb13fdc61fa99746fc",
    ),
}
CONTROLS: dict[int, str] = dict(
    zip(
        repair_holdout.SEEDS + repair_holdout.BOUNDARY_SEEDS,
        ("\n", "\r\n", " \t\n", "\u00a0", "\u2003", "\r"),
        strict=True,
    )
)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def load(name: str) -> dict:
    fixture, _, digest = STUDIES[name]
    path = paired_benchmark.ROOT / f"{name}.json"
    raw = path.read_text(encoding="utf-8")
    if hashlib.sha256(raw.encode()).hexdigest() != digest:
        raise ValueError("Definition trial archive changed.")
    data = read_object(path.name, raw)
    location = fixture.__file__
    if location is None or data["fixture_sha256"] != _digest(Path(location)):
        raise ValueError("Definition trial fixture changed.")
    return data


def extra_rows(seed: int) -> list[repair_holdout.Repair]:
    """Substitute one stored ticket per state without changing the correct figures."""
    records = repair_holdout.rows(seed)
    for state in ("F", "X"):
        i = next(i for i, row in enumerate(records) if row[5] == state and row[6] and row[6].strip(" \t"))
        records[i] = (*records[i][:6], CONTROLS[seed], records[i][7])
    return records


def whitespace(data: dict) -> tuple[int, int]:
    """Count agreements on later whitespace probes separately from the six original populations."""
    arms = ("langchain_glossary", "llamaindex_glossary")
    keys = ("A08", "A09", "A11")
    pending = {(seed, arm, key) for seed in CONTROLS for arm in arms for key in keys}
    before = after = 0
    references = {seed: repair_holdout.expected(seed) for seed in CONTROLS}
    for record in data["whitespace"]:
        seed, arm, key = record["seed"], record["arm"], record["id"]
        if (seed, arm, key) not in pending or any(type(record[k]) is not int for k in ("original", "exact")):
            raise ValueError("Invalid whitespace probe.")
        pending.remove((seed, arm, key))
        before += record["original"] == references[seed][key]
        after += record["exact"] == references[seed][key]
    if pending:
        raise ValueError("Missing whitespace probe.")
    return before, after


def exact_characters(data: dict) -> int:
    """Check all eighteen follow-up observations against the independent inspection counts."""
    seeds = inspection_holdout.SEEDS + inspection_holdout.BOUNDARY_SEEDS
    pending = {(seed, key) for seed in seeds for key in ("A07", "A09", "A11")}
    release = Catalog.model_validate(data["catalogs"][1])
    references = {seed: inspection_holdout.expected(seed) for seed in seeds}
    matched = 0
    for row in data["diagnostic"]:
        pair = row["seed"], row["id"]
        check, tree = resolve_drafted_sql(row["sql"], release)
        if (
            pair not in pending
            or type(row["observed"]) is not int
            or not check.ok
            or not single_aggregate(tree)
        ):
            raise ValueError("Invalid character diagnostic.")
        pending.remove(pair)
        matched += row["observed"] == references[pair[0]][pair[1]]
    if pending:
        raise ValueError("Missing character diagnostic.")
    return matched


def _label(values: list, wanted: list[int | None]) -> str:
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError("Missing observations.")
    # Only a single SQL NULL was recorded as None. Wrong shape is a separate outcome.
    for value in values:
        if (
            value is not None
            and type(value) is not int
            and value not in ("shape", "noninteger", "rejected_plan")
        ):
            raise ValueError("Invalid observation.")
    if "rejected_plan" in values:
        return "unavailable"
    return "correct" if values == wanted else "wrong_value"


def audit(name: str, data: dict) -> dict[tuple[str, str], event_comparison.Result]:
    fixture, suffix, _ = STUDIES[name]
    frozen = load(name)
    if data.keys() != frozen.keys() or any(
        data[key] != frozen[key] for key in frozen if key not in {"rows", "whitespace", "diagnostic"}
    ):
        raise ValueError("Changed inputs.")
    if name == "repairs":
        whitespace(data)
    else:
        exact_characters(data)
    catalogs = [Catalog.model_validate(c) for c in data["catalogs"]]
    groups = (*ARMS, *(arm + suffix for arm in ARMS))
    pending = {(arm, q) for arm in groups for q in fixture.QUESTIONS}
    parts = {"standard": fixture.SEEDS, "boundary": fixture.BOUNDARY_SEEDS}
    targets = {part: [fixture.expected(seed) for seed in seeds] for part, seeds in parts.items()}
    for record in data["rows"]:
        row = record.copy()
        arm, key = row["arm"], row["id"]
        if (arm, key) not in pending:
            raise ValueError("Unknown or repeated proposal.")
        pending.remove((arm, key))
        release = catalogs[int(arm.endswith(suffix))]
        boundary = row.pop("boundary")
        second = row.pop("boundary_verdict")
        status = paired_benchmark.proposal_status(row, release, fixture.GAPS.get(key))
        if status is None and arm.startswith("native"):
            check, tree = resolve_drafted_sql(row["sql"], release)
            if not check.ok or not single_aggregate(tree):
                raise ValueError("Unexpected native draft.")
        for part, values, label in (
            ("standard", row["answers"], row["verdict"]),
            ("boundary", boundary, second),
        ):
            if status is None:
                verdict = _label(values, [gold[key] for gold in targets[part]])
            else:
                if values != []:
                    raise ValueError("Unexpected read.")
                verdict = status
            if label != verdict:
                raise ValueError(f"Inconsistent label for {arm} {key} {part}.")
    if pending:
        raise ValueError("Missing proposal.")
    if json.dumps(data, sort_keys=True) != json.dumps(frozen, sort_keys=True):
        raise ValueError("Recorded observations changed.")
    scores = {}
    for part in parts:
        field = "verdict" if part == "standard" else "boundary_verdict"
        for arm in groups:
            rows = [{**r, "verdict": r[field]} for r in data["rows"] if r["arm"] == arm]
            scores[part, arm] = event_comparison.summarize(rows, fixture.GAPS)
    return scores


if __name__ == "__main__":
    for name in STUDIES:
        data = load(name)
        for (part, arm), score in audit(name, data).items():
            print(
                f"{name} {part} {arm} exact {score.exact}/16 wrong {score.wrong} "
                f"declined {score.false_refusals} unavailable {score.unavailable} named gaps {score.terms}/4 "
                f"median {score.median_ms:.1f} ms EUR {score.estimated_eur:.6f}"
            )
        if name == "repairs":
            original, exact = whitespace(data)
            print(f"Whitespace probes original {original}/36 exact characters {exact}/36")
        else:
            print(f"Inspection character diagnostic {exact_characters(data)}/18")
