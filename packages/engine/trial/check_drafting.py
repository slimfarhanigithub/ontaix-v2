"""Check two full T-001 drafting reports against one reference without writing. Defaults to both archives."""

from __future__ import annotations

import argparse
import sys
from decimal import DecimalException
from pathlib import Path
from typing import Any

from trial import questions, rescore, truth
from trial.evidence_json import read_object
from trial.score_drafting import verified_answer


def check(name: str, doc: dict[str, Any], *, path: Path | None = None) -> str:
    payload = rescore.read_run(name, doc, path=path)
    resolved = rescore.validate_questions(name, payload, doc)
    planned = {q.id: q for q in questions.build(doc)}
    correct = outside = 0
    disagreements = []
    for row in payload["rows"]:
        question = planned[row["id"]]
        expected = str(question.expected) if question.expected is not None else "refusal"
        verdict = verified_answer(question, row, resolved[question.id])
        if row.get("expected") != expected or row.get("correct") is not verdict:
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
    parser.add_argument(
        "--native-report",
        action="append",
        default=[],
        type=Path,
        help="read this full native report instead of the archive",
    )
    parser.add_argument(
        "--nvidia-report",
        action="append",
        default=[],
        type=Path,
        help="read this full NVIDIA report instead of the archive",
    )
    args = parser.parse_args()
    if len(args.native_report) > 1 or len(args.nvidia_report) > 1:
        parser.error("Select at most one complete report per engine.")
    try:
        doc = read_object("reference", sys.stdin.read()) if args.stdin else truth.load()
        results = [
            check("drafting-native", doc, path=args.native_report[0] if args.native_report else None),
            check("drafting-nvidia", doc, path=args.nvidia_report[0] if args.nvidia_report else None),
        ]
    except ValueError as error:
        parser.error(str(error))
    except (AttributeError, DecimalException, KeyError, OSError, TypeError):
        parser.error("Provide a complete reference and a readable full report for each engine.")
    for line, selection in zip(results, (args.native_report, args.nvidia_report), strict=True):
        print(line + " (selected report)" if selection else line)


if __name__ == "__main__":
    main()
