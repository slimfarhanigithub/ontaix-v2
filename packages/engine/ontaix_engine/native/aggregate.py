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
_ROW_TEST = (
    exp.Column,
    exp.Identifier,
    exp.Star,
    exp.Literal,
    exp.Null,
    exp.Paren,
    exp.EQ,
    exp.NEQ,
    exp.GT,
    exp.GTE,
    exp.LT,
    exp.LTE,
    exp.Is,
    exp.Not,
    exp.And,
    exp.Or,
)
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


def _guarded_rate(expr: exp.If | exp.Case) -> bool:
    """Allow one NULL branch for the exact count used as the rate divisor."""
    if isinstance(expr, exp.Case):
        branches = expr.args.get("ifs") or []
        if expr.this is not None or len(branches) != 1 or not isinstance(branches[0], exp.If):
            return False
        branch, rate = branches[0], expr.args.get("default")
    else:
        branch, rate = expr, expr.args.get("false")

    test = branch.this
    if not isinstance(test, exp.EQ) or not isinstance(branch.args.get("true"), exp.Null):
        return False
    count, zero = test.this, test.expression
    if not isinstance(count, (exp.Count, exp.CountIf)) or zero != exp.Literal.number(0):
        return False
    # Only ordinary row predicates can repeat here. Identical calls to a
    # volatile function may disagree even with identical SQL text.
    if not isinstance(count.this, exp.Star) and count.find(exp.Column) is None:
        return False
    if any(not isinstance(node, _ROW_TEST) for child in count.iter_expressions() for node in child.walk()):
        return False
    if not isinstance(rate, exp.Expr) or expr.find(exp.Query) is not None:
        return False

    division = rate
    while isinstance(division, (exp.Cast, exp.Floor, exp.Ceil, exp.Paren)):
        division = division.this
    return (
        isinstance(division, exp.Div)
        and division.expression == count
        and division.this.find(exp.Div, exp.Mod, exp.Interval) is None
        and _numeric_formula(division.this)
        and _numeric_formula(rate)
    )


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
    expression = query.expressions[0].unalias()
    if isinstance(expression, (exp.If, exp.Case)):
        return _guarded_rate(expression)
    return _numeric_formula(expression)
