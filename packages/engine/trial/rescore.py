"""Score matching T-001 result files without running an engine.

    uv run python -m trial.rescore drafting-native drafting-nvidia

Use a disposable checkout. Legacy join findings need a fresh probe to identify their target.

The trial preserves the data fingerprint recorded with each run. Prepare every score
before writing so that an incompatible result leaves the entire selection untouched.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlglot import exp

from ontaix_engine.models.candidates import DiscoveryResult
from ontaix_engine.provider_json import without_draft
from ontaix_engine.release import table_identity
from trial import common, questions, truth
from trial.draft_evidence import confirmed_refusal
from trial.evidence_json import read_object
from trial.score_discovery import score, score_defects
from trial.score_drafting import checked_sql, conflicting_gap, verified_answer

_ENGINES = {"native": "native", "nvidia": "nvidia-auto-ontology"}


def _check_record(row: dict[str, Any]) -> bool:
    """A wrong answer still contributes to the catalog and execution evidence."""
    sql = row.get("sql")
    catalog = row.get("in_release_catalog")
    executed = row.get("executed_by_engine")
    errors = row.get("catalog_errors", [])
    if not isinstance(errors, list) or (errors and catalog is not False):
        return False
    if (sql is None or catalog is False) and (
        row.get("plan_validated") is not None or row.get("figure") is not None
    ):
        return False
    # Historical reports have no plan marker. An explicit failed or unknown plan
    # cannot produce a checker figure, even when the answer earns no credit.
    plan = row.get("plan_validated")
    if plan is not None and not isinstance(plan, bool):
        return False
    if row.get("figure") is not None and row.get("plan_validated", True) is not True:
        return False
    if sql is None:
        return (catalog is None or catalog is True) and (executed is None or isinstance(executed, bool))
    return isinstance(sql, str) and bool(sql.strip()) and isinstance(executed, bool)


def validate_questions(
    name: str, payload: dict[str, Any], truth_doc: dict[str, Any]
) -> dict[str, exp.Query | None]:
    """Rebuild the release and resolve each recorded statement once, keyed by question ID."""
    planned = questions.build(truth_doc)
    by_id = {q.id: q for q in planned}
    remaining = by_id.copy()
    rows = payload.get("rows")
    if (
        not isinstance(rows, list)
        or type(payload.get("questions")) is not int
        or payload["questions"] != len(rows)
        or len(rows) != len(planned)
        or len(remaining) != len(planned)
    ):
        raise ValueError(f"{name}: expected the complete set of distinct questions.")
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        question = remaining.pop(key, None) if isinstance(key, str) else None
        if question is None:
            raise ValueError(f"{name}: duplicate or unknown question.")
        if (row.get("question"), row.get("kind"), row.get("origin")) != (
            question.text,
            question.kind,
            question.origin,
        ):
            raise ValueError(f"{name}: question {key} has changed.")

    # Check every draft, even if it earned no credit or another proposal would win.
    release = truth.release_catalog(truth_doc)
    outside = 0
    resolved: dict[str, exp.Query | None] = {}
    for row in rows:
        key = row["id"]
        invalid = f"{name}: inconsistent release or execution record on {key}."
        if not _check_record(row) or (
            confirmed_refusal(row) and conflicting_gap(by_id[key], release, row["missing"])
        ):
            raise ValueError(invalid)
        query = None
        if row.get("sql") is not None:
            _, check, query = checked_sql(row["sql"], release)
            if check.ok is not row.get("in_release_catalog"):
                raise ValueError(invalid)
        resolved[key] = query
        outside += row.get("in_release_catalog") is False
    # Some earlier reports did not store this total.
    recorded = payload.get("drafts_outside_release_catalog", outside)
    if type(recorded) is not int or recorded != outside:
        raise ValueError(f"{name}: inconsistent total for drafts_outside_release_catalog.")
    return resolved


def _drafting(name: str, payload: dict[str, Any], truth_doc: dict[str, Any]) -> None:
    resolved = validate_questions(name, payload, truth_doc)
    planned = {q.id: q for q in questions.build(truth_doc)}
    rows = payload["rows"]
    for row in rows:
        question = planned[row["id"]]
        row["expected"] = str(question.expected) if question.expected is not None else "refusal"
        row["correct"] = verified_answer(question, row, resolved[question.id])
    payload["correct"] = sum(row["correct"] for row in rows)


def _read_discovery(name: str, payload: dict[str, Any]) -> DiscoveryResult:
    """Check all nested evidence before the trial can drop unknown fields or coerce flags."""
    envelope = payload.copy()
    raw = envelope.pop("result", None)
    try:
        if not without_draft(envelope) or not isinstance(raw, dict):
            raise ValueError
        result = DiscoveryResult.model_validate_json(json.dumps(raw), strict=True)
        # Preserve missing defaults while detecting ignored fields on older Pydantic versions.
        if result.model_dump(mode="json", exclude_unset=True) != raw:
            raise ValueError
        for key, actual in (
            ("joins_proposed", len(result.joins)),
            ("new_concepts_proposed", len(result.new_concepts)),
        ):
            recorded = envelope.get(key, actual)
            if type(recorded) is not int or recorded != actual:
                raise ValueError
        if "scope_tables" in envelope:
            count = envelope["scope_tables"]
            refs = {
                c.table for c in (*result.concepts, *result.properties, *result.new_concepts, *result.defects)
            }
            refs.update(f.target.table for f in result.defects if f.target is not None)
            for link in result.joins:
                refs.update((link.from_table, link.to_table))
            if type(count) is not int or count < len({table_identity(ref) for ref in refs}):
                raise ValueError
    except (ValueError, RecursionError, TypeError):
        raise ValueError(f"{name}: invalid discovery evidence.") from None
    return result


def read_run(name: str, truth_doc: dict[str, Any], *, path: Path | None = None) -> dict[str, Any]:
    kind, _, engine = name.partition("-")
    if kind not in {"discovery", "drafting"} or engine not in _ENGINES:
        raise ValueError(f"{name}: expected a discovery or drafting run for native or nvidia.")
    if path is None:
        path = common.RESULTS / f"{name}.json"
    payload = read_object(name, path.read_text(encoding="utf-8"))
    if payload.get("run") != name or payload.get("engine") != _ENGINES[engine]:
        raise ValueError(f"{name}: recorded run or engine does not match the file.")
    digest = payload.get("truth_data_sha256")
    if (
        not isinstance(digest, str)
        or not re.fullmatch(r"[a-f0-9]{64}", digest)
        or digest != truth_doc.get("generator", {}).get("data_sha256")
    ):
        raise ValueError(f"{name}: reference data fingerprint is missing, invalid or different.")
    if kind == "discovery":
        result = _read_discovery(name, payload)
        if result.engine != payload["engine"]:
            raise ValueError(f"{name}: discovery result belongs to a different engine.")
    return payload


def _prepare(name: str, truth_doc: dict[str, Any]) -> dict[str, Any]:
    payload = read_run(name, truth_doc)
    if name.startswith("discovery-"):
        result = DiscoveryResult.model_validate(payload["result"])
        if any(f.kind in {"orphans", "mismatched_join_types"} and f.target is None for f in result.defects):
            raise ValueError(f"{name}: missing join target. Retain the archive and repeat verification.")
        payload["scores"] = score(result, truth_doc)
        payload["defects"] = score_defects(result, truth_doc)
    else:
        _drafting(name, payload, truth_doc)
    return payload


def main() -> None:
    truth_doc = truth.load()
    prepared = {name: _prepare(name, truth_doc) for name in sys.argv[1:]}
    timestamp = datetime.now(UTC).isoformat(timespec="seconds")
    for name, payload in prepared.items():
        payload["rescored"] = timestamp
        common.write_result(name, payload)
        print(name, payload.get("correct", payload.get("scores", {}).get("concepts")))


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
