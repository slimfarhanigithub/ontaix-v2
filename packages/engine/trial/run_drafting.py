"""Criterion 2 of trial T-001: drafted SQL of each engine on the question set, scored by the truth file.

    uv run python -m trial.run_drafting native
    uv run python -m trial.run_drafting nvidia

The trial checks the release catalog and validates the final plan before a read. It reads each figure through
Trino as ``t001_check`` and compares it with the truth file. The result is written to
docs/trials/T-001/drafting-<engine>.json. Runs with --only go to .engine/partial/.
"""

from __future__ import annotations

import argparse
import os
from typing import Any

from trial import common, questions, truth
from trial.score_drafting import score_question


def prepare_run() -> tuple[argparse.Namespace, str, dict[str, Any], list[questions.Question]]:
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["native", "nvidia"])
    parser.add_argument("--only", nargs="+", default=None)
    args = parser.parse_args()

    truth_doc = truth.load()
    planned = questions.build(truth_doc)
    label = f"drafting-{args.engine}"
    if args.only:
        if set(args.only) - {q.id for q in planned}:
            parser.error("--only must name questions in the trial")
        if os.environ.get("T001_KEEP_LABEL"):
            parser.error("--only requires a separate log label. Unset T001_KEEP_LABEL first.")
        planned = [q for q in planned if q.id in args.only]
        label += "-partial"
    common.set_run_label(label)
    return args, label, truth_doc, planned


def main() -> None:
    from trial.trino_source import TrinoMetadataSource

    args, label, truth_doc, planned = prepare_run()
    catalog = truth.release_catalog(truth_doc)
    source = TrinoMetadataSource()
    checker = TrinoMetadataSource(user="t001_check")
    engine = common.native_engine(source) if args.engine == "native" else common.nvidia_engine()

    rows: list[dict[str, Any]] = []
    for question in planned:
        row = score_question(engine, question, catalog, checker)
        rows.append(row)
        print(
            f"{question.id} correct={row['correct']} catalog={row['in_release_catalog']} "
            f"{row['seconds']}s figure={row.get('figure')} expected={row['expected']}",
            flush=True,
        )

    correct = sum(r["correct"] for r in rows)
    outside = sum(r["in_release_catalog"] is False for r in rows)
    path = common.write_result(
        f"drafting-{args.engine}",
        {
            **common.run_info(label),
            "truth_data_sha256": truth_doc["generator"]["data_sha256"],
            "engine": engine.name,
            "questions": len(rows),
            "correct": correct,
            "drafts_outside_release_catalog": outside,
            "rows": rows,
        },
        partial=bool(args.only),
    )
    print(f"correct {correct} of {len(rows)}; outside the release catalog {outside}; {path}")


if __name__ == "__main__":
    main()
