"""Score a T-001 draft against its question and release catalog."""

from __future__ import annotations

import json
import re
import time
from decimal import Decimal, DecimalException
from typing import Any, Protocol

import httpx
import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.engine import Engine, EngineUnavailableError
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.release import names_visible_binding
from ontaix_engine.validation import ValidationResult, resolve_drafted_sql
from trial import questions, truth
from trial.draft_evidence import confirmed_refusal, has_gap, usable_sql
from trial.source_evidence import contributing_sources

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


# Trial-only descriptions reviewed for the two reference gaps. Do not send these
# to a provider, use them to select a draft, or search for substrings in free text.
_GAP_DESCRIPTIONS = {
    "payment": {
        "invoice payment date",
        "invoice payment date or payment record indicating when an invoice was paid",
    },
    "penalty claim": {
        "penalty claims by supplier",
        "penalty claim concept with a claim amount and claim date",
    },
}


def _label(text: str) -> str:
    """Keep the complete label. Reject punctuation that could alter its meaning."""
    text = text.strip().casefold()
    if not re.fullmatch(r"[^\W_]+(?:[ _-]+[^\W_]+)*", text):
        return ""
    return re.sub(r"[ _-]+", " ", text)


def _plural(label: str) -> str:
    if re.search(r"[^aeiou]y$", label):
        return label[:-1] + "ies"
    if label.endswith(("s", "x", "z", "ch", "sh")):
        return label + "es"
    return label + "s"


def _names_expected_gap(question: questions.Question, missing: object) -> bool:
    """Each T-001 refusal question refers to exactly one absent concept."""
    if not has_gap(missing) or len(missing) != 1:
        return False
    origin = question.origin.partition(":")[0]
    if not origin.startswith("gaps."):
        return False
    label = _label(origin.removeprefix("gaps."))
    if not label:
        return False
    # Accept the reviewed parent and property only. Do not ignore punctuation in general.
    if label == "payment" and missing[0].strip().casefold() == "invoice.payment date":
        return True
    value = _label(missing[0])
    return value in {label, _plural(label), f"{label} id", f"{label} key"} or value in _GAP_DESCRIPTIONS.get(
        label, set()
    )


def conflicting_gap(
    question: questions.Question, catalog: Catalog, missing: list[str] | tuple[str, ...]
) -> bool:
    """A trial alias for the expected gap cannot hide a concept that is now present."""
    if names_visible_binding(catalog, missing):
        return True
    if question.kind != "refuse" or not _names_expected_gap(question, missing):
        return False
    expected = _label(question.origin.partition(":")[0].removeprefix("gaps."))
    if any(_label(binding.concept) == expected for binding in catalog.concepts):
        return True
    if expected == "payment":
        qualified = missing[0].strip().casefold() == "invoice.payment date"
        if qualified and not any(c.concept.strip().casefold() == "invoice" for c in catalog.concepts):
            return True
        if qualified or _label(missing[0]) in _GAP_DESCRIPTIONS["payment"]:
            return names_visible_binding(catalog, ["Invoice.Payment date"])
    return False


def correct_answer(question: questions.Question, row: dict[str, Any]) -> bool:
    """Compare only the observed figure or refusal. Use verified_answer for the trial score."""
    if question.kind == "refuse":
        return confirmed_refusal(row) and _names_expected_gap(question, row.get("missing"))
    if not usable_sql(row) or row.get("figure") is None:
        return False
    try:
        return questions.is_correct(question, questions.number(row["figure"]))
    except (ValueError, DecimalException):
        return False


def verified_answer(question: questions.Question, row: dict[str, Any], query: exp.Query | None) -> bool:
    """A matching figure needs evidence from each required source. A refusal needs a named gap."""
    if not correct_answer(question, row):
        return False
    if question.kind == "refuse":
        return True
    return query is not None and set(question.sources) <= contributing_sources(query)


def checked_sql(sql: str, catalog: Catalog) -> tuple[str, ValidationResult, exp.Query | None]:
    """Check the submitted text and the exact statement the trial would send to Trino."""
    result, query = resolve_drafted_sql(sql, catalog)
    if not result.ok:
        return sql, result, None
    try:
        qualified = _qualified(sql)
    except SqlglotError:
        qualified = None
    if qualified is None:
        return sql, ValidationResult(ok=False, errors=("cannot locate a catalog prefix safely",)), None
    if qualified != sql:
        result, query = resolve_drafted_sql(qualified, catalog)
    # A supplied binding cannot add a source or schema to this four-catalog trial.
    # Restrict resolved physical tables so an unqualified name gets the same check.
    if result.ok and any(
        b.table.qualified in result.tables and not truth.in_scope(b.table) for b in catalog.concepts
    ):
        result = ValidationResult(ok=False, errors=("table outside the trial schemas",))
    return qualified, result, query if result.ok else None


def score_draft(
    question: questions.Question, draft: DraftedQuery | DraftRefused, catalog: Catalog, checker: Checker
) -> dict[str, Any]:
    """Collect the catalog check, observed value or refusal and score for one draft."""
    row: dict[str, Any] = {"attempts": draft.attempts, "executed_by_engine": draft.executed_by_engine}
    query = None
    if isinstance(draft, DraftedQuery):
        # The vendor may already have executed its draft. The trial controls its own read.
        sql, check, query = checked_sql(draft.sql, catalog)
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
        elif (
            not draft.reason.strip()
            or not has_gap(draft.missing)
            or conflicting_gap(question, catalog, draft.missing)
        ):
            error = "No SQL or confirmed catalog gap was returned."
        row |= {
            "sql": None,
            "refused": None if error else draft.reason,
            "run_error": error,
            "missing": list(draft.missing),
            "in_release_catalog": None if error else True,
        }
    row["correct"] = verified_answer(question, row, query)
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


def _qualified(sql: str) -> str | None:
    """Insert only catalog prefixes. Re-rendering a typed decimal can change its scale."""
    tree = sqlglot.parse_one(sql, read="trino")
    prefixes: dict[int, str] = {}
    for table in tree.find_all(exp.Table):
        if table.catalog or not table.db:
            continue
        catalog = _CATALOG_OF_SCHEMA.get(table.db.lower())
        if not catalog:
            continue
        schema = table.args.get("db")
        if not isinstance(schema, exp.Identifier):
            return None
        start, end = schema.meta.get("start"), schema.meta.get("end")
        if type(start) is not int or type(end) is not int or not 0 <= start <= end < len(sql):
            return None
        token = f'"{table.db}"' if schema.quoted else table.db
        if sql[start : end + 1] != token or start in prefixes:
            return None
        prefixes[start] = catalog
        table.set("catalog", exp.to_identifier(catalog))
    if not prefixes:
        return sql
    for start in sorted(prefixes, reverse=True):
        sql = sql[:start] + prefixes[start] + "." + sql[start:]
    # A matching word can also appear inside a string, comment or another identifier.
    # Require exactly the expected table change before the final release check.
    return sql if sqlglot.parse_one(sql, read="trino") == tree else None
