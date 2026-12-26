"""Extra typed calendar operators and exact intermediates for the isolated trial.

Every identifier still comes from a checked release. No raw expression is
accepted. Admission and both physical plan checks remain separate and required.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.calculation import checked_release
from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.event_program import _Events, _LinkedEvents
from ontaix_engine.analytics.expressions import Expressions, Term, require
from ontaix_engine.analytics.related import RelatedRelease, checked_related
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.relation_program import compile_bound
from trial.role_binding import validate_filters
from trial.typed_literal import materialize


class _Calendar(Expressions):
    def expr(self, item: object) -> Term:
        match item:
            case ["calendar_months", first, last]:
                a = self.expr(["month", first]).expect("date")
                b = self.expr(["month", last]).expect("date")
                return Term(
                    f"DATE_DIFF('month', {a.sql}, {b.sql})", "number", f"months from {a.label} to {b.label}"
                )
            case ["month_end", day]:
                value = self.expr(day).expect("date")
                return Term(
                    f"LAST_DAY_OF_MONTH({value.sql})",
                    "date",
                    f"last calendar day in the month of {value.label}",
                )
        return super().expr(item)


class _CalendarEvents(_Calendar, _Events):
    pass


class _CalendarRelated(_Calendar, _LinkedEvents):
    pass


def _extended(node: object) -> bool:
    if isinstance(node, dict):
        return any(_extended(v) for v in node.values())
    if isinstance(node, list):
        return bool(node and node[0] in ("month_end", "calendar_months")) or any(_extended(v) for v in node)
    return False


def prepare(plan: dict, release: Release) -> Prepared:
    r = _checked(release)
    validate_filters(plan, r)
    if not _extended(plan):
        return compile_bound(plan, r)
    require("result" in plan)
    if isinstance(r, RelatedRelease):
        require("parent_top" not in plan)
        return _CalendarRelated(checked_related(r), None).build(plan)
    require(set(plan) == {"steps", "result"} and len(plan["steps"]) <= 6)
    events = _CalendarEvents(checked_release(r))
    for i, step in enumerate(plan["steps"]):
        events.step(step, i)
    return events.result(plan)


def widened(plan: dict, release: Release) -> str:
    """Promote each operand before arithmetic. Overflow is a failed read, never a float."""
    tree = sqlglot.parse_one(materialize(prepare(plan, release)), read="trino")
    for node in list(tree.walk())[::-1]:
        if isinstance(node, (exp.Mul, exp.Sub, exp.Add)):
            node.set("this", exp.cast(node.left.copy(), "DECIMAL(38,0)"))
            node.set("expression", exp.cast(node.right.copy(), "DECIMAL(38,0)"))
        elif isinstance(node, exp.Sum):
            node.set("this", exp.cast(node.this.copy(), "DECIMAL(38,0)"))
    return tree.sql(dialect="trino")
