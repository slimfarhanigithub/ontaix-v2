"""The targets that evaluate a checked plan of the algebra, each with the identifiers it declares.

A backend is a name, the set of algebra identifiers it evaluates (`span_algebra.CAPABILITIES`
names every one), and a run over the rows of a release. Before a plan reaches a target, the route
asks `refusal`: a plan that uses an identifier the target does not declare gives no figure, with
the target's own text, and no other target stands in for it.

Three targets: Trino SQL, the target that is graded, run here through the mechanical adaptation to
SQLite that every Trino statement of the trial goes through; SQLite's own dialect; and the row
evaluator, the meaning of the algebra itself, not a query language.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ontaix_engine.analytics.scoped_draft import Release
from trial.span_algebra import CAPABILITIES, Checked
from trial.span_algebra import refusal as _refusal
from trial.span_algebra_eval import evaluate
from trial.span_algebra_sql import SQLITE, TRINO, compile_sql
from trial.span_draft_catalog import catalog
from trial.span_staged_eval import execute, run, tables

Run = Callable[[Checked, Release, list[dict], "list[dict] | None"], int]


@dataclass(frozen=True)
class Backend:
    name: str
    capabilities: frozenset[str]
    run: Run
    statement: Callable[[Checked, Release], str] | None = None


def refusal(plan: Checked, backend: Backend) -> str:
    """Why a target gives no figure for a plan; "" where it evaluates every identifier the plan uses."""
    return _refusal(plan, backend.name, backend.capabilities)


def figure(
    plan: Checked, backend: Backend, r: Release, details: list[dict], parents: list[dict] | None
) -> int:
    """The answer of a plan on one target over these rows. Raises ValueError where the target
    refuses the plan."""
    why = refusal(plan, backend)
    if why:
        raise ValueError(why)
    return backend.run(plan, r, details, parents)


def _trino_statement(plan: Checked, r: Release) -> str:
    return compile_sql(plan, catalog(r), TRINO)


def _sqlite_statement(plan: Checked, r: Release) -> str:
    return compile_sql(plan, catalog(r), SQLITE)


def _trino(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> int:
    return execute(_trino_statement(plan, r), r, details, parents)


def _sqlite(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> int:
    return int(run(_sqlite_statement(plan, r), r, details, parents))  # type: ignore[call-overload]


def _evaluator(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> int:
    return evaluate(plan, catalog(r), tables(r, details, parents))


TRINO_BACKEND = Backend("trino", CAPABILITIES, _trino, _trino_statement)
SQLITE_BACKEND = Backend("sqlite", CAPABILITIES, _sqlite, _sqlite_statement)
EVALUATOR = Backend("evaluator", CAPABILITIES, _evaluator)
BACKENDS = (TRINO_BACKEND, SQLITE_BACKEND, EVALUATOR)
