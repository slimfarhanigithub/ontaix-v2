"""Check both original T-001 drafting reports against one reference, without writing."""

from __future__ import annotations

import argparse
import sys
from decimal import DecimalException
from typing import Any

from trial import questions, rescore, truth
from trial.evidence_json import read_object
from trial.score_drafting import correct_answer


def _check_record(row: dict[str, Any]) -> bool:
    """A wrong answer still contributes to the catalog and execution evidence."""
    sql = row.get("sql")
    catalog = row.get("in_release_catalog")
    executed = row.get("executed_by_engine")
    errors = row.get("catalog_errors", [])
    if not isinstance(errors, list) or (errors and catalog is not False):
        return False
    if sql is None:
        return (catalog is None or catalog is True) and (executed is None or isinstance(executed, bool))
    return (
        isinstance(sql, str)
        and bool(sql.strip())
        and isinstance(catalog, bool)
        and isinstance(executed, bool)
    )


def check(name: str, doc: dict[str, Any]) -> str:
    payload = rescore.read_run(name, doc)
    rescore.validate_questions(name, payload, doc)
    planned = {q.id: q for q in questions.build(doc)}
    correct = outside = 0
    disagreements = []
    for row in payload["rows"]:
        question = planned[row["id"]]
        expected = str(question.expected) if question.expected is not None else "refusal"
        verdict = correct_answer(question, row)
        if not _check_record(row) or row.get("expected") != expected or row.get("correct") is not verdict:
            disagreements.append(question.id)
        correct += verdict
        outside += row.get("in_release_catalog") is False
    if disagreements:
        raise ValueError(f"{name} disagrees with the reference on {', '.join(disagreements)}.")
    for key, count in (("correct", correct), ("drafts_outside_release_catalog", outside)):
        if type(payload.get(key)) is not int or payload[key] != count:
            raise ValueError(f"{name} has a different total for {key}.")
    return f"{name} verified {len(planned)} judgments, {correct}/{len(planned)} correct, {outside} outside"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stdin", action="store_true", help="read the matching truth JSON from standard input"
    )
    args = parser.parse_args()
    try:
        doc = read_object("reference", sys.stdin.read()) if args.stdin else truth.load()
        results = [check(f"drafting-{engine}", doc) for engine in ("native", "nvidia")]
    except ValueError as error:
        parser.error(str(error))
    except (AttributeError, DecimalException, KeyError, OSError, TypeError):
        parser.error("Provide the complete reference and both original drafting reports.")
    for line in results:
        print(line)


if __name__ == "__main__":
    main()
