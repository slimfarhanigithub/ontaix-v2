"""Read a single proposed expression. Only typed release operations leave the row reader."""

from __future__ import annotations

import sqlglot
from sqlglot import TokenType as T
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.expressions.dml import DML

from ontaix_engine.analytics.calculation import _check_size
from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked

_COMPARISONS = {exp.EQ: "eq", exp.NEQ: "ne", exp.LT: "lt", exp.LTE: "le", exp.GT: "gt", exp.GTE: "ge"}
_STATEMENT = (exp.Selectable, DML, exp.Command, exp.Block, exp.Alias, exp.TableAlias, exp.Tuple)
_SIGN_AFTER = (None, T.EQ, T.NEQ, T.LT, T.GT, T.LTE, T.GTE, T.L_PAREN, T.COMMA)


def _bounded(node: exp.Expr) -> None:
    require(isinstance(node, exp.Expr))
    for i, part in enumerate(node.walk()):
        require(i < 200 and not part.comments and not isinstance(part, _STATEMENT))


def parse_scalar(text: str) -> exp.Expr:
    """Parse exactly one expression without statement or output-alias syntax.

    The aggregate reader must still validate its own operators and arguments.
    """
    require(type(text) is str and 0 < len(text) <= 4096 and "\x00" not in text)
    text.encode("utf-8")
    try:
        dialect = sqlglot.Dialect.get_or_raise("trino")
        tokens = dialect.tokenize(text)
        require(0 < len(tokens) <= 256)
        depth = additions = 0
        previous = None
        for i, token in enumerate(tokens):
            kind = token.token_type
            require(not token.comments and kind not in (T.SEMICOLON, T.BEGIN, T.COMMIT, T.ROLLBACK))
            depth += (kind == T.L_PAREN) - (kind == T.R_PAREN)
            require(0 <= depth <= 24)
            # SQLGlot can silently discard empty list items and incomplete aliases.
            if kind in (T.COMMA, T.R_PAREN):
                require(previous not in (T.COMMA, T.ALIAS))
            if kind == T.COMMA:
                require(previous not in (T.L_PAREN, T.DISTINCT, T.ALL))
            if kind == T.FILTER:
                require(
                    i + 2 < len(tokens)
                    and tokens[i + 1].token_type == T.L_PAREN
                    and tokens[i + 2].token_type == T.WHERE
                )
            if kind == T.NOT:
                require(token.text.upper() == "NOT")
            if kind == T.EQ:
                require(token.text == "=")
            if kind == T.PLUS:
                # The parser drops unary '+'. Only permit it on a numeric literal.
                if previous in _SIGN_AFTER:
                    require(i + 1 < len(tokens) and tokens[i + 1].token_type == T.NUMBER)
                else:
                    additions += 1
            previous = kind
        require(depth == 0)
        (node,) = dialect.parser().parse_into(exp.Condition, tokens, text)
        if node is None:
            raise ValueError("Missing expression")
        _bounded(node)
        require(sum(1 for _ in node.find_all(exp.Add)) == additions)
        return node
    except (SqlglotError, RecursionError, IndexError, TypeError, OverflowError) as exc:
        raise ValueError("Invalid scalar expression") from exc


def _row_tree(node: exp.Expr) -> exp.Expr:
    """Check all arguments before de-parenthesizing or separating conjunctions."""
    _bounded(node)
    shapes = {
        exp.Column: {"this"},
        exp.Identifier: {"this", "quoted"},
        exp.Literal: {"this", "is_string"},
        exp.Boolean: {"this"},
        exp.Null: set(),
        exp.In: {"this", "expressions"},
        exp.Not: {"this"},
        exp.Neg: {"this"},
        exp.Paren: {"this"},
    }
    for part in node.walk():
        if type(part) in (*_COMPARISONS, exp.Is, exp.And, exp.Or):
            keys = {"this", "expression"}
        else:
            keys = shapes.get(type(part))
        require(keys is not None and keys == {k for k, v in part.args.items() if v is not None})
        if type(part) is exp.Identifier:
            require(not part.quoted and type(part.this) is str and part.this.isascii())
        elif type(part) is exp.Literal:
            require(type(part.this) is str and type(part.is_string) is bool)
        elif type(part) not in (exp.Null, exp.Boolean):
            require(isinstance(part.this, exp.Expr))
            if keys and "expression" in keys:
                require(isinstance(part.expression, exp.Expr))
    return node.unnest()


def _field(node: exp.Expr) -> str:
    node = node.unnest()
    require(type(node) is exp.Column and type(node.this) is exp.Identifier)
    return node.name.lower()


def _label(field: str, node: exp.Expr, release: Release) -> list:
    event = release.detail if isinstance(release, RelatedRelease) else release
    require(type(node) is exp.Literal and node.is_string)
    value = node.this
    if field == "status":
        require(any(value == code for _, code in event.states))
        return ["state", value]
    if field == "area":
        require(value in event.permitted_areas)
        return ["place", value]
    require(field == "region" and isinstance(release, RelatedRelease) and value in release.permitted_zones)
    return ["zone", value]


def _integer(node: exp.Expr) -> int:
    negative = type(node) is exp.Neg
    literal = node.this if negative else node
    require(type(literal) is exp.Literal and not literal.is_string)
    digits = literal.this
    require(type(digits) is str and digits.isascii() and digits.isdecimal() and len(digits) <= 19)
    number = int(digits)
    require(number <= 2**63 - 1)
    return -number if negative else number


def _combine(op: str, parts: list) -> list | str:
    require(1 <= len(parts) <= 8)
    return parts[0] if len(parts) == 1 else [op, *parts]


def _condition(node: exp.Expr, release: Release) -> list | str:
    node = node.unnest()
    if type(node) in (exp.And, exp.Or):
        op = "and" if type(node) is exp.And else "or"
        return _combine(op, [_condition(term, release) for term in node.flatten()])
    if type(node) is exp.Not:
        return ["not", _condition(node.this, release)]
    if type(node) is exp.Column:
        require(_field(node) == "flag")
        return "flag"
    if type(node) is exp.In:
        field = _field(node.this)
        return _combine("or", [["eq", field, _label(field, item, release)] for item in node.expressions])
    require(type(node) in (*_COMPARISONS, exp.Is))
    field, right = _field(node.this), node.expression.unnest()
    if type(node) is exp.Is:
        if field == "note" and type(right) is exp.Null:
            return ["null", "note"]
        require(field == "flag")
        op = "eq"
    else:
        op = _COMPARISONS[type(node)]
    if field in ("units", "cents"):
        return [op, field, _integer(right)]
    if field in ("day", "opened"):
        other = _field(right)
        require(isinstance(release, RelatedRelease) and {field, other} == {"day", "opened"})
        # Direct cross-table equality is reserved for the approved join key.
        if op == "eq":
            return ["eq", ["days", "opened", "day"], 0]
        return [op, field, other]
    require(op in ("eq", "ne"))
    if field == "flag":
        require(type(right) is exp.Boolean and type(right.this) is bool)
        return [op, field, right.this]
    return [op, field, _label(field, right, release)]


def condition(node: exp.Expr, release: Release) -> list | str:
    """A row condition can never refer to a parent amount."""
    result = _condition(_row_tree(node), _checked(release))
    _check_size({"steps": [["filter", result]]})
    return result


def _conjuncts(node: exp.Expr):
    node = node.unnest()
    if type(node) is exp.And:
        yield from _conjuncts(node.this)
        yield from _conjuncts(node.expression)
    else:
        yield node


def predicate(text: str, release: Release) -> list:
    """Move one conjunctive parent amount test to the authorized parent scan."""
    release = _checked(release)
    if text == "":
        return []
    root = _row_tree(parse_scalar(text))
    steps, rows = [], []
    for term in _conjuncts(root):
        if type(term) in _COMPARISONS and _field(term.this) == "budget":
            require(isinstance(release, RelatedRelease) and not steps)
            steps.append(["filter", [_COMPARISONS[type(term)], "budget", _integer(term.expression.unnest())]])
        else:
            rows.append(_condition(term, release))
    if rows:
        steps.append(["filter", _combine("and", rows)])
    _check_size({"steps": steps})
    return steps
