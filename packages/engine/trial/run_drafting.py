"""Criterion 2 of trial T-001: drafted SQL of each engine on the question set, scored by the truth file.

    uv run python -m trial.run_drafting native
    uv run python -m trial.run_drafting nvidia

The trial checks the release catalog and validates the final plan before a read. It queries
Trino as ``t001_check`` and compares it with the truth file. The result is written to
docs/trials/T-001/ once, then to separate folders in .engine/runs/. Runs with --only or
--metric-context go to .engine/partial/.
"""

from __future__ import annotations

import argparse
import json
import os
from decimal import DecimalException
from typing import Any

from trial import common, metric_context, questions, truth
from trial.score_drafting import score_question


def prepare_run() -> tuple[argparse.Namespace, str, dict[str, Any], list[questions.Question]]:
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["native", "nvidia"])
    parser.add_argument("--only", nargs="+", default=None)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview-metric-context", action="store_true", help="print the shared input and exit")
    mode.add_argument("--metric-context", metavar="SHA256", help="require the previewed input fingerprint")
    args = parser.parse_args()

    try:
        truth_doc = truth.load()
        planned = questions.build(truth_doc)
    except OSError:
        parser.error("Provide the matching synthetic trial file at .engine/refdata-out/truth.json.")
    except (AttributeError, DecimalException, KeyError, TypeError, ValueError):
        parser.error("The trial requires a complete reference file with all measures and questions.")
    try:
        truth.release_catalog(truth_doc)
    except ValueError:
        parser.error("Provide an unambiguous release catalog within the trial schemas.")
    label = f"drafting-{args.engine}"
    if args.only:
        if set(args.only) - {q.id for q in planned}:
            parser.error("--only must name questions in the trial")
        planned = [q for q in planned if q.id in args.only]
    if args.preview_metric_context or args.metric_context is not None:
        try:
            planned, digest = metric_context.prepare(truth_doc, planned)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            parser.error(
                "Check the metric definitions, reference answers, data fingerprint and release catalog."
            )
        if args.preview_metric_context:
            print(json.dumps(metric_context.preview(planned, digest), indent=2))
            parser.exit()
        if args.metric_context != digest:
            parser.error(
                "The inputs changed. Preview the same questions, reference and release for both engines."
            )
        label += f"-metrics-{digest[:12]}"
    elif args.only:
        label += "-partial"
    if (args.only or args.metric_context) and os.environ.get("T001_KEEP_LABEL"):
        parser.error("This trial requires a separate log label. Unset T001_KEEP_LABEL first.")
    common.set_run_label(label)
    return args, label, truth_doc, planned


def main() -> None:
    args, label, truth_doc, planned = prepare_run()

    from trial.draft_profiles import TrinoDraftSource
    from trial.trino_source import TrinoMetadataSource

    catalog = truth.release_catalog(truth_doc)
    source = TrinoDraftSource()
    checker = TrinoMetadataSource(user="t001_check")
    engine = (
        common.native_engine(source, single_aggregate=True)
        if args.engine == "native"
        else common.nvidia_engine()
    )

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
    path = common.write_provider_run(
        label if args.metric_context else f"drafting-{args.engine}",
        {
            **common.run_info(label),
            **({"input_sha256": args.metric_context} if args.metric_context else {}),
            "truth_data_sha256": truth_doc["generator"]["data_sha256"],
            "engine": engine.name,
            "questions": len(rows),
            "correct": correct,
            "drafts_outside_release_catalog": outside,
            "rows": rows,
        },
        partial=bool(args.only or args.metric_context),
    )
    print(f"correct {correct} of {len(rows)}; outside the release catalog {outside}; {path}")


if __name__ == "__main__":
    main()
