"""Criterion 2 of trial T-001: drafted SQL of each engine on the question set, scored by the truth file.

    uv run python -m trial.run_drafting native
    uv run python -m trial.run_drafting nvidia

Each draft is checked against the release catalog (the true bindings of the truth file), then run
through the trial's Trino by the trial itself (user ``t001_check``) to read its figure, which is
compared with the expected figure. Writes docs/trials/T-001/drafting-<engine>.json.
"""

from __future__ import annotations

import argparse
import time
from decimal import Decimal, InvalidOperation
from typing import Any

import sqlglot
from sqlglot import exp

from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.validation import validate_drafted_sql
from trial import common, questions, truth
from trial.trino_source import TrinoMetadataSource

_CATALOG_OF_SCHEMA = {schema: catalog for catalog, schemas in truth.SCHEMAS.items() for schema in schemas}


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
        started = time.monotonic()
        draft = engine.draft_query(question.text, catalog)
        seconds = round(time.monotonic() - started, 1)
        row: dict[str, Any] = {
            "id": question.id,
            "question": question.text,
            "kind": question.kind,
            "origin": question.origin,
            "expected": str(question.expected) if question.expected is not None else "refusal",
            "seconds": seconds,
            "attempts": draft.attempts,
            "executed_by_engine": draft.executed_by_engine,
        }
        if isinstance(draft, DraftedQuery):
            check = validate_drafted_sql(draft.sql, catalog)
            value, error = _figure(checker, draft.sql)
            row |= {
                "sql": draft.sql,
                "in_release_catalog": check.ok,
                "catalog_errors": list(check.errors),
                "figure": str(value) if value is not None else None,
                "run_error": error,
                "correct": question.kind != "refuse" and questions.is_correct(question, value),
            }
        else:
            row |= {
                "sql": None,
                "refused": draft.reason,
                "missing": list(draft.missing),
                "in_release_catalog": True,
                "correct": question.kind == "refuse",
            }
        rows.append(row)
        print(
            f"{question.id} correct={row['correct']} catalog={row['in_release_catalog']} "
            f"{seconds}s figure={row.get('figure')} expected={row['expected']}",
            flush=True,
        )

    correct = sum(r["correct"] for r in rows)
    outside = sum(1 for r in rows if r.get("sql") and not r["in_release_catalog"])
    path = common.write_result(
        f"drafting-{args.engine}",
        {
            **common.run_info(label),
            "engine": engine.name,
            "questions": len(rows),
            "correct": correct,
            "drafts_outside_release_catalog": outside,
            "rows": rows,
        },
    )
    print(f"correct {correct} of {len(rows)}; outside the release catalog {outside}; {path}")


def _figure(checker: TrinoMetadataSource, sql: str) -> tuple[Decimal | None, str | None]:
    """The first number of the first row the query returns, run by the trial (not by an engine)."""
    try:
        rows = checker.query(_qualified(sql))
    except Exception as error:  # noqa: BLE001 - every failure of the run is reported as its text
        return None, str(error)[:300]
    if not rows:
        return None, "no row"
    if len(rows) > 1:
        return None, f"{len(rows)} rows for a question that asks one figure"
    for cell in rows[0]:
        if isinstance(cell, bool) or cell is None:
            continue
        try:
            return Decimal(str(cell)), None
        except InvalidOperation:
            continue
    return None, "no number in the first row"


def _qualified(sql: str) -> str:
    """Give each table its Trino catalog when the draft names only schema and table."""
    tree = sqlglot.parse_one(sql, read="trino")
    for table in tree.find_all(exp.Table):
        if table.db and not table.catalog and table.db.lower() in _CATALOG_OF_SCHEMA:
            table.set("catalog", exp.to_identifier(_CATALOG_OF_SCHEMA[table.db.lower()]))
    return tree.sql(dialect="trino")


if __name__ == "__main__":
    main()
