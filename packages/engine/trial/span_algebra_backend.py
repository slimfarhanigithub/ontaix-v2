"""The targets that evaluate a checked plan of the algebra, each with the identifiers it declares.

A backend is a name, the set of algebra identifiers it evaluates (`span_algebra.CAPABILITIES`
names every one), and a run over the rows of a release. Before a plan reaches a target, the route
asks `refusal`: a plan that uses an identifier the target does not declare gives no figure, with
the target's own text, and no other target stands in for it.

Three targets: Trino SQL, the target that is graded, run here through the mechanical adaptation to
SQLite that every Trino statement of the trial goes through; SQLite's own dialect; and the row
evaluator, the meaning of the algebra itself, not a query language.

The Trino target includes the read policy of the comparison it is graded in: its statement passes
the admission screen of the drafting route (`trial.span_draft_admission.screen`: the shared screen,
which also admits a match with a step grouped on the matched columns) or the target refuses the
plan (`PolicyRefused`), so no statement the screen refuses leaves the target.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ontaix_engine.analytics.scoped_draft import Release
from trial.span_algebra import CAPABILITIES, Checked
from trial.span_algebra import refusal as _refusal
from trial.span_algebra_eval import evaluate
from trial.span_algebra_sql import (
    SQLITE,
    TRINO,
    PolicyRefused,
    Rewritten,
    compile_rewritten,
    compile_sql,
    compile_strict,
)
from trial.span_draft_admission import screen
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


def trino_statement(plan: Checked, r: Release) -> str:
    """The Trino statement of a plan, admitted by the read policy; raises PolicyRefused where the
    target refuses the plan."""
    return trino_forms(plan, r).sql


def trino_forms(plan: Checked, r: Release) -> Rewritten:
    """The Trino statement of a plan and its strict companion, admitted by the read policy: the
    plain forms, else the forms that rewrite a cross of steps of the data where the screen admits
    those; raises PolicyRefused where the target refuses the plan."""
    try:
        plain = compile_sql(plan, catalog(r), TRINO)
    except PolicyRefused as error:
        plain, refused = None, error
    else:
        refused = None
        if _screened(plain, r) is None:
            return Rewritten(plain, compile_strict(plan, catalog(r), TRINO))
    try:
        other = compile_rewritten(plan, catalog(r), TRINO)
    except PolicyRefused:
        other = None
    if other is not None and _screened(other.sql, r) is None:
        return other
    if refused is not None:
        raise refused
    assert plain is not None
    why = _screened(plain, r)
    if why is not None:
        # The screen ties a comparison of two columns of the release's tables, wherever it stands,
        # to an approved relationship or to a step grouped on them; what it refuses is named by the
        # joins the plan holds.
        joins = sorted(u for u in plan.uses if u.startswith(("op:join.", "src:cross"))) or ["the read policy"]
        raise PolicyRefused(
            ", ".join(joins),
            f"the admission screen refuses the statement ({why}): it compares two columns of the "
            "release's tables that neither an approved relationship nor a grouping on them ties",
        )
    raise AssertionError("a screened statement is either admitted or refused")


def _screened(sql: str, r: Release) -> str | None:
    """The verdict of the screen on a statement, kept by statement and release."""
    key = (sql, id(r))
    if key not in _SCREENED:
        _SCREENED[key] = (r, screen(sql, r))
    return _SCREENED[key][1]


# The verdicts of the screen by statement and release, each kept with its release.
_SCREENED: dict[tuple[str, int], tuple[Release, str | None]] = {}


def _trino_shapes(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> int:
    return execute(trino_statement(plan, r), r, details, parents)


def _sqlite_statement(plan: Checked, r: Release) -> str:
    return compile_sql(plan, catalog(r), SQLITE)


def _trino(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> int:
    return execute(trino_statement(plan, r), r, details, parents)


def _sqlite(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> int:
    return int(run(_sqlite_statement(plan, r), r, details, parents))  # type: ignore[call-overload]


def _evaluator(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> int:
    return evaluate(plan, catalog(r), tables(r, details, parents))


TRINO_BACKEND = Backend("trino", CAPABILITIES, _trino, trino_statement)
SQLITE_BACKEND = Backend("sqlite", CAPABILITIES, _sqlite, _sqlite_statement)
EVALUATOR = Backend("evaluator", CAPABILITIES, _evaluator)
BACKENDS = (TRINO_BACKEND, SQLITE_BACKEND, EVALUATOR)
# The Trino statement the target gives, admitted by its read policy: its meaning is that of the plan
# wherever the target gives one (it raises PolicyRefused where the policy admits no form of the
# plan).
TRINO_SHAPES = Backend("trino", CAPABILITIES, _trino_shapes)
MEANINGS = (TRINO_SHAPES, SQLITE_BACKEND, EVALUATOR)


def meanings(plan: Checked, r: Release, details: list[dict], parents: list[dict] | None) -> dict[str, int]:
    """The figure of every target that writes the plan, by name: the Trino statement as written for
    the read policy (left out where the policy admits no form of the plan), SQLite and the
    evaluator."""
    out = {}
    for backend in MEANINGS:
        try:
            out[backend.name] = figure(plan, backend, r, details, parents)
        except PolicyRefused:
            continue
    return out
