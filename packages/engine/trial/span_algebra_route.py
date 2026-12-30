"""A plan of the algebra as the drafting route reads it: checked against the release, refused by a
target that lacks an identifier it uses, compiled to Trino SQL, worded, and given the facts the
rules of `span_draft_cover` read, in the shape the route's own plans have (`Compiled`).

The free-text field of a release is readable by a plan where the release already exposes it to a
marker test: the trial's releases all do, so every one of them permits its note.
"""

from __future__ import annotations

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_algebra import AlgebraError, check
from trial.span_algebra_backend import TRINO_BACKEND, refusal, trino_statement
from trial.span_algebra_features import features
from trial.span_algebra_sql import TRINO, PolicyRefused, compile_strict
from trial.span_algebra_text import render
from trial.span_draft_catalog import Catalog
from trial.span_draft_plan import Compiled, PlanError

_MARKER_TESTS = ("absent", "blank", "marker", "line")


class TargetRefused(PlanError):
    """A plan the target cannot evaluate: the route gives no figure, with the target's text."""


def text_fields(release: Release) -> tuple[str, ...]:
    """The free-text fields of a release a plan may read."""
    event = release.detail if isinstance(release, RelatedRelease) else release
    return (event.fields[6],) if event.definition in _MARKER_TESTS else ()


def compile_algebra(plan: object, cat: Catalog) -> Compiled:
    """The route's view of an algebra plan. Raises PlanError where it does not check, and
    TargetRefused where the target lacks an identifier it uses."""
    try:
        checked = check(plan, cat, text_fields(cat.release))
    except AlgebraError as error:
        raise PlanError(str(error)) from error
    why = refusal(checked, TRINO_BACKEND)
    if why:
        raise TargetRefused(why)
    try:
        sql = trino_statement(checked, cat.release)
        strict = compile_strict(checked, cat, TRINO)
    except PolicyRefused as error:
        raise TargetRefused(str(error)) from error
    wording = render(checked, cat)
    return Compiled(
        sql,
        wording,
        features(checked, cat),
        strict,
        wording,
        wording,
        wording,
    )
