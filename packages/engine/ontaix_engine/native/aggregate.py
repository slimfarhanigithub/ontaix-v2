"""A narrow preflight for callers that explicitly ask for one numeric aggregate.

Only the outer expression is constrained. Nested relations can group freely.
The planner still checks types and the caller must verify the returned cell.
"""

from __future__ import annotations

from sqlglot import exp
from sqlglot.optimizer.scope import find_all_in_scope

FEEDBACK = (
    "Return one numeric outer aggregate, without outer GROUP BY, HAVING, or a window. "
    "When counting or summing groups, form one row per requested entity in an inner "
    "query before the outer total. Do not select an arbitrary group with LIMIT."
)
# The one-figure trial asks for counts, amounts and rates. Top-level extrema
# can return text or arrays. They remain available inside per-entity groups.
_AGGREGATES = (exp.Count, exp.CountIf, exp.Sum, exp.Avg)
_ARITHMETIC = (exp.Add, exp.Sub, exp.Mul, exp.Div, exp.Mod, exp.Neg, exp.Paren)


def _numeric_formula(expr: exp.Expr) -> bool:
    """Recognize common count, amount and rate formulas, including guarded division."""
    pending = [expr]
    aggregate = False
    while pending:
        node = pending.pop()
        if isinstance(node, _AGGREGATES):
            aggregate = True
        elif isinstance(node, exp.Filter) and isinstance(node.this, _AGGREGATES):
            aggregate = True
        elif isinstance(node, exp.Literal) and node.is_number:
            continue
        elif isinstance(node, (exp.Floor, exp.Ceil)):
            # Trino's numeric rounding takes one argument. Some dialects also
            # accept precision or a date unit. Keep those shapes unsupported.
            if node.args.get("decimals") is not None or node.args.get("to") is not None:
                return False
            pending.append(node.this)
        elif isinstance(node, exp.Cast):
            target = node.args.get("to")
            if not isinstance(target, exp.DataType) or target.this not in exp.DataType.NUMERIC_TYPES:
                return False
            pending.append(node.this)
        elif isinstance(node, (*_ARITHMETIC, exp.Round, exp.Coalesce, exp.Nullif, exp.Abs)):
            pending.extend(node.iter_expressions())
        else:
            return False
    return aggregate


def single_aggregate(query: exp.Query | None) -> bool:
    """Inspect only a resolved, release-validated statement. Never infer intent from user text."""
    if not isinstance(query, exp.Select) or len(query.expressions) != 1:
        return False
    if any(query.args.get(k) is not None for k in ("group", "having", "qualify", "offset")):
        return False
    limit = query.args.get("limit")
    if limit is not None:
        count = limit.expression if isinstance(limit, exp.Limit) else None
        if not isinstance(count, exp.Literal) or not count.is_int or not count.this.lstrip("0"):
            return False
    if any(find_all_in_scope(query, exp.Window)):
        return False
    return _numeric_formula(query.expressions[0].unalias())
