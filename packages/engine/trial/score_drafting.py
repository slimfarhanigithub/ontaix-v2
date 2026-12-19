"""Score a T-001 draft against its question and release catalog."""

from __future__ import annotations

import json
import re
import time
from decimal import Decimal, DecimalException
from typing import Any, Protocol, TypeGuard

import httpx
import sqlglot
from sqlglot import exp

from ontaix_engine.engine import Engine, EngineUnavailableError
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.validation import validate_drafted_sql
from trial import questions, truth

_CATALOG_OF_SCHEMA = {schema: catalog for catalog, schemas in truth.SCHEMAS.items() for schema in schemas}


class Checker(Protocol):
    """Plan and read under the trial checker's own identity."""

    def plan(self, sql: str) -> str | None:
        """Return None only after the statement has passed validation."""
        ...

    def query(self, sql: str) -> list[tuple]: ...


def score_question(
    engine: Engine, question: questions.Question, catalog: Catalog, checker: Checker
) -> dict[str, Any]:
    """Record each attempt independently, even when the engine cannot serve the request."""
    row: dict[str, Any] = {
        "id": question.id,
        "question": question.text,
        "kind": question.kind,
        "origin": question.origin,
        "expected": str(question.expected) if question.expected is not None else "refusal",
    }
    started = time.monotonic()
    try:
        draft = engine.draft_query(question.text, catalog)
    except (EngineUnavailableError, httpx.HTTPError, json.JSONDecodeError):
        # The response may contain provider data. Execution status is unknown after a lost reply.
        return {
            **row,
            "seconds": round(time.monotonic() - started, 1),
            "attempts": None,
            "executed_by_engine": None,
            "in_release_catalog": None,
            "sql": None,
            "run_error": "The engine did not return a usable response.",
            "correct": False,
        }
    row["seconds"] = round(time.monotonic() - started, 1)
    return {**row, **score_draft(question, draft, catalog, checker)}


def _has_gap(missing: object) -> TypeGuard[list[str] | tuple[str, ...]]:
    return (
        isinstance(missing, (list, tuple))
        and bool(missing)
        and all(isinstance(item, str) and item.strip() for item in missing)
    )


def _names_expected_gap(question: questions.Question, missing: object) -> bool:
    """Require the reference concept in a named gap, never just in the free-text reason."""
    if not _has_gap(missing):
        return False
    # T-001 origins use "gaps.<concept>" with an optional explanation following a colon.
    label = question.origin.partition(":")[0]
    if not label.startswith("gaps."):
        return False
    words = re.findall(r"[^\W_]+", label.removeprefix("gaps.").casefold())
    if not words:
        return False
    # Match the entire phrase across separators such as spaces and underscores.
    label = " ".join(words)
    for item in missing:
        tokens = re.findall(r"[^\W_]+", item.casefold())
        text = " " + " ".join(tokens) + " "
        if f" {label} " in text or f" {label}s " in text:
            return True
    return False


def correct_answer(question: questions.Question, row: dict[str, Any]) -> bool:
    """Compare a stored answer or a fresh result with the expected figure or refusal."""
    if row.get("in_release_catalog") is not True or row.get("catalog_errors") or row.get("run_error"):
        return False
    if question.kind == "refuse":
        reason = row.get("refused")
        return (
            "sql" in row
            and row["sql"] is None
            and row.get("figure") is None
            and row.get("executed_by_engine") is False
            and row.get("plan_validated") is None
            and isinstance(reason, str)
            and bool(reason.strip())
            and _names_expected_gap(question, row.get("missing"))
        )
    # Historical rows predate the separate checker plan field.
    if "plan_validated" in row and row["plan_validated"] is not True:
        return False
    sql = row.get("sql")
    if not isinstance(sql, str) or not sql.strip() or row.get("figure") is None:
        return False
    # Trial reports serialize decimals as strings. Decimal would silently remove underscores.
    raw = str(row["figure"])
    if not re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?(?:[eE][+-]?[0-9]+)?", raw):
        return False
    try:
        figure = Decimal(raw)
        return figure.is_finite() and questions.is_correct(question, figure)
    except DecimalException:
        return False


def score_draft(
    question: questions.Question, draft: DraftedQuery | DraftRefused, catalog: Catalog, checker: Checker
) -> dict[str, Any]:
    """Collect the catalog check, observed value or refusal and score for one draft."""
    row: dict[str, Any] = {"attempts": draft.attempts, "executed_by_engine": draft.executed_by_engine}
    if isinstance(draft, DraftedQuery):
        check = validate_drafted_sql(draft.sql, catalog)
        # The vendor may already have executed its draft. The trial controls its own read.
        sql = _qualified(draft.sql) if check.ok else draft.sql
        if sql != draft.sql:
            check = validate_drafted_sql(sql, catalog)
        validated = None
        value = None
        if check.ok:
            error = _plan_error(checker, sql)
            validated = error is None
            if validated:
                value, error = _figure(checker, sql)
        else:
            error = "The release catalog check failed. The trial did not run the draft."
        row |= {
            "sql": draft.sql,
            "plan_validated": validated,
            "in_release_catalog": check.ok,
            "catalog_errors": list(check.errors),
            "figure": str(value) if value is not None else None,
            "run_error": error,
        }
    else:
        # Without a named gap, free text is not enough to distinguish a refusal from an answer.
        error = None
        if draft.failed:
            error = "The engine failed to draft a query."
        elif not draft.reason.strip() or not _has_gap(draft.missing):
            error = "No SQL or confirmed catalog gap was returned."
        row |= {
            "sql": None,
            "refused": None if error else draft.reason,
            "run_error": error,
            "missing": list(draft.missing),
            "in_release_catalog": None if error else True,
        }
    row["correct"] = correct_answer(question, row)
    return row


def _plan_error(checker: Checker, sql: str) -> str | None:
    try:
        if checker.plan(sql) is None:
            return None
    except Exception:  # Provider errors can contain source details.
        return "The trial could not validate the plan. It did not run the draft."
    return "The planner rejected the draft. The trial did not run it."


def _figure(checker: Checker, sql: str) -> tuple[Decimal | None, str | None]:
    """A one-figure question needs exactly one finite numeric result."""
    try:
        rows = checker.query(sql)
    except Exception:
        return None, "The trial could not read the figure."
    if not rows:
        return None, "no row"
    if len(rows) > 1:
        return None, f"{len(rows)} rows for a question that asks one figure"
    if len(rows[0]) != 1:
        return None, "expected exactly one column for a question that asks one figure"
    cell = rows[0][0]
    if isinstance(cell, (int, float, Decimal)) and not isinstance(cell, bool):
        try:
            number = Decimal(str(cell))
            if number.is_finite():
                return number, None
        except DecimalException:
            pass
    return None, "expected a finite number"


def _qualified(sql: str) -> str:
    """Give each table its Trino catalog when the draft names only schema and table."""
    tree = sqlglot.parse_one(sql, read="trino")
    for table in tree.find_all(exp.Table):
        if table.db and not table.catalog and table.db.lower() in _CATALOG_OF_SCHEMA:
            table.set("catalog", exp.to_identifier(_CATALOG_OF_SCHEMA[table.db.lower()]))
    return tree.sql(dialect="trino")
