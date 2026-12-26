"""Opt-in typed parent qualification before attaching any visible events.

The released join, region and area predicates stay unchanged. Deciding which
parents qualify must never expose an additive parent amount at detail grain.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.event_program import _LinkedEvents, compile_program
from ontaix_engine.analytics.expressions import COMPARISONS, require, unpack
from ontaix_engine.analytics.related import RelatedRelease, checked_related
from ontaix_engine.analytics.scoped_draft import Release
from trial.typed_literal import materialize


class _Qualified(_LinkedEvents):
    def step(self, action: object, index: int) -> None:
        if index != 1:
            return super().step(action, index)
        name, args = unpack(action)
        require(name == "filter" and len(args) == 1)
        op, operands = unpack(args[0])
        require(op in COMPARISONS and len(operands) == 2 and operands[0] == "budget")
        value = operands[1]
        require(type(value) is int)
        bound = self.expr(value).expect("number")
        # As in the original parent_top extension, only refine the recognized
        # parent subquery shape. All inputs here are checked release identifiers,
        # compiler operators and bound parameters.
        columns, sep, both = self.sql.partition(" FROM (")
        parent, join, detail = both.partition(") AS p INNER JOIN (")
        _, _, amount, region = self.related.parent_fields
        require(
            bool(
                sep
                and join
                and parent.startswith("SELECT ")
                and f" WHERE {region} IN (" in parent
                and parent.endswith(")")
                and detail.endswith(") AS d ON p._entity = d._entity")
            )
        )
        symbol = COMPARISONS[op]
        self.sql = columns + sep + parent + f" AND {amount} {symbol} {bound.sql}" + join + detail
        self.notes.append(f"Keep permitted parents whose amount in cents is {symbol} {value}.")


def compile_bound(plan: dict, r: Release) -> Prepared:
    if isinstance(r, RelatedRelease) and plan.get("grain") == "detail":
        steps = plan.get("steps")
        if isinstance(steps, list) and steps:
            op, args = unpack(steps[0])
            if (
                op == "filter"
                and len(args) == 1
                and isinstance(args[0], list)
                and len(args[0]) >= 2
                and args[0][1] == "budget"
            ):
                require(set(plan) == {"grain", "steps", "result"})
                return _Qualified(checked_related(r), None).build(plan)
    return compile_program(plan, r)


def widened(plan: dict, r: Release) -> str:
    tree = sqlglot.parse_one(materialize(compile_bound(plan, r)), read="trino")
    for total in tree.find_all(exp.Sum):
        require(type(total.this) is exp.Column)
        total.set("this", exp.cast(total.this.copy(), "DECIMAL(38,0)"))
    return tree.sql(dialect="trino")
