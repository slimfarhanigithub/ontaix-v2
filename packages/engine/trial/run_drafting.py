"""Criterion 2 of trial T-001: drafted SQL of each engine on the question set, scored by the truth file.

    uv run python -m trial.run_drafting native
    uv run python -m trial.run_drafting nvidia

The trial runs only drafts that pass the release catalog check. It reads each figure through
Trino as ``t001_check`` and compares it with the truth file. The result is written to
docs/trials/T-001/drafting-<engine>.json.
"""

from __future__ import annotations

import argparse
from typing import Any

from trial import common, questions, truth
from trial.score_drafting import score_question
from trial.trino_source import TrinoMetadataSource


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["native", "nvidia"])
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args()

    label = f"drafting-{args.engine}"
    common.set_run_label(label)
    truth_doc = truth.load()
    catalog = truth.release_catalog(truth_doc)
    source = TrinoMetadataSource()
    checker = TrinoMetadataSource(user="t001_check")
    engine = common.native_engine(source) if args.engine == "native" else common.nvidia_engine()

    rows: list[dict[str, Any]] = []
    for question in questions.build(truth_doc):
        if args.only and question.id not in args.only:
            continue
        row = score_question(engine, question, catalog, checker.query)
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
    )
    print(f"correct {correct} of {len(rows)}; outside the release catalog {outside}; {path}")


if __name__ == "__main__":
    main()
