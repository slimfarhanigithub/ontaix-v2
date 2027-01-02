"""Opt-in compilation of one exact whole percentage over proven integral weights."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import Scope, traverse_scope

from ontaix_engine.analytics.precise_draft import _literal, _safe, _span
from ontaix_engine.analytics.scoped_draft import Release, _catalog

# Do not duplicate volatile tests. Even a seemingly simple derived flag could
# reference a random expression in a previous projection.
_ALLOWED = (
    exp.Add,
    exp.Alias,
    exp.And,
    exp.Boolean,
    exp.Case,
    exp.Cast,
    exp.Coalesce,
    exp.Column,
    exp.Count,
    exp.CTE,
    exp.DataType,
    exp.DataTypeParam,
    exp.DateAdd,
    exp.Div,
    exp.EQ,
    exp.Floor,
    exp.From,
    exp.Group,
    exp.GT,
    exp.GTE,
    exp.Identifier,
    exp.If,
    exp.In,
    exp.Interval,
    exp.Is,
    exp.Join,
    exp.LT,
    exp.LTE,
    exp.Literal,
    exp.Mul,
    exp.NEQ,
    exp.Not,
    exp.Null,
    exp.Nullif,
    exp.Or,
    exp.Paren,
    exp.Round,
    exp.Select,
    exp.Star,
    exp.Subquery,
    exp.Sum,
    exp.Table,
    exp.TableAlias,
    exp.Var,
    exp.Where,
    exp.Window,
    exp.With,
)
type Fields = dict[str, bool]
type Sources = dict[str, Fields]


def _integer(node: exp.Expr, sources: Sources) -> bool:
    """Prove a BIGINT or zero using the scoped release and plain projections."""
    node = node.unnest()
    if isinstance(node, exp.Column):
        if node.db or node.catalog:
            return False
        candidates = [
            fields[node.name]
            for name, fields in sources.items()
            if (not node.table or node.table == name) and node.name in fields
        ]
        return candidates == [True]
    if node == exp.Literal.number(0):
        return True
    if isinstance(node, exp.Sum):
        return _integer(node.this, sources)
    if isinstance(node, exp.Coalesce):
        return node.expressions == [exp.Literal.number(0)] and _integer(node.this, sources)
    if isinstance(node, exp.Nullif):
        return node.expression == exp.Literal.number(0) and _integer(node.this, sources)
    if isinstance(node, exp.If):
        return node.args.get("false") == exp.Literal.number(0) and _integer(node.args["true"], sources)
    if isinstance(node, exp.Case):
        return (
            node.this is None
            and node.args.get("default") == exp.Literal.number(0)
            and all(_integer(branch.args["true"], sources) for branch in node.args["ifs"])
        )
    return False


def _sources(tree: exp.Select, target: exp.Expr, release: Release, *, prove=_integer) -> Sources | None:
    base = {
        (t.ref.source, t.ref.schema_name, t.ref.table): {c.name: c.type == "bigint" for c in t.columns}
        for t in _catalog(release).tables
    }
    projected: dict[int, Fields] = {}
    owner = target.find_ancestor(exp.Select)
    for scope in traverse_scope(tree):
        if not isinstance(scope.expression, exp.Select) or scope.outer_columns:
            return None
        sources: Sources = {}
        for label, (_, source) in scope.selected_sources.items():
            if isinstance(source, Scope):
                fields = projected.get(id(source))
            elif isinstance(source, exp.Table):
                fields = base.get((source.catalog, source.db, source.name))
            else:
                return None
            if fields is None:
                return None
            sources[label] = fields
        if scope.expression is owner:
            return sources
        outputs: Fields = {}
        for item in scope.expression.expressions:
            name = item.output_name
            if not name or name in outputs:
                return None
            outputs[name] = prove(item.unalias(), sources)
        projected[id(scope)] = outputs
    return None


def _plain_cast(node: exp.Cast, kind: str) -> bool:
    return node == exp.Cast(this=node.this.copy(), to=exp.DataType.build(kind, dialect="trino"))


def _strip(node: exp.Expr) -> exp.Expr:
    node = node.unalias().unnest()
    while (type(node) is exp.Coalesce and node.expressions == [exp.Literal.number(0)]) or (
        type(node) is exp.Cast and _plain_cast(node, "BIGINT")
    ):
        node = node.this.unnest()
    return node


def _reported(tree: exp.Select, target: exp.Expr) -> bool:
    """Only final reporting. Never round a predicate, ranking key or dead projection."""
    owner = target.find_ancestor(exp.Select)
    if owner is None or len(owner.expressions) != 1 or owner.args.get("group"):
        return False
    result = _strip(tree.expressions[0])
    if not isinstance(result, exp.Sum):
        return False
    measure = _strip(result.this)
    if owner is tree:
        if isinstance(measure, exp.Case):
            if measure.this is not None or len(measure.args["ifs"]) != 1:
                return False
            branch = measure.args["ifs"][0]
            default = measure.args.get("default")
            if isinstance(default, exp.Cast) and _plain_cast(default, "BIGINT"):
                default = default.this
            if (
                default is not target
                or branch.args["true"] != exp.Literal.number(0)
                or not isinstance(branch.this, exp.EQ)
                or branch.this.expression != exp.Literal.number(0)
                or not isinstance(target.this, exp.Div)
                or branch.this.this != target.this.expression
            ):
                return False
            return True
        return measure is target
    source = tree.args.get("from_")
    projection = owner.expressions[0]
    return (
        isinstance(source, exp.From)
        and isinstance(source.this, exp.Subquery)
        and source.this.this is owner
        and not tree.args.get("joins")
        and not tree.args.get("where")
        and not tree.args.get("with_")
        and isinstance(measure, exp.Column)
        and bool(projection.alias)
        and measure.name == projection.alias
        and _strip(projection) is target
    )


def _tokens(sql: str):
    # A parser may silently normalize an invalid function or an empty argument.
    return [(t.token_type, t.text) for t in sqlglot.tokenize(sql, read="trino")]


def _formula(target: exp.Expr, sources: Sources) -> exp.Expr | None:
    if isinstance(target, exp.Round):
        if set(target.args) - {"this", "decimals"} or target.args.get("decimals") not in (
            None,
            exp.Literal.number(0),
        ):
            return None
    elif any(v is not None for k, v in target.args.items() if k != "this"):
        return None
    division = target.this.unnest()
    if not isinstance(division, exp.Div):
        return None
    scaled = division.this.unnest()
    if not isinstance(scaled, exp.Mul):
        return None
    factor = next((k for k in ("100", "10000") if _literal(scaled.this, k)), None)
    top, bottom = scaled.expression, division.expression
    # In exact-rate mode only, discard paired floating conversions performed
    # immediately before division. Never infer an integral source from a cast.
    if (
        type(top) is exp.Cast
        and _plain_cast(top, "DOUBLE")
        and isinstance(top.this, exp.Column)
        and type(bottom) is exp.Nullif
        and bottom.expression == exp.Literal.number("0.0")
        and type(bottom.this) is exp.Cast
        and _plain_cast(bottom.this, "DOUBLE")
        and isinstance(bottom.this.this, exp.Column)
    ):
        top = top.this
        bottom = exp.Nullif(this=bottom.this.this.copy(), expression=exp.Literal.number(0))
    if (
        not factor
        or scaled.this.this != factor + ".0"
        or not _integer(top, sources)
        or not _integer(bottom, sources)
    ):
        return None
    # The input measures fit BIGINT. A 10,000-fold scale and a doubled
    # remainder both fit DECIMAL(38,0). Divide only a multiple of d.
    # Trino's remainder follows the dividend, so truncation is towards zero.
    n = f"(CAST(weight_num AS DECIMAL(38,0))*{factor})"
    d = "CAST(weight_den AS DECIMAL(38,0))"
    rem = f"({n}%{d})"
    base = f"(({n}-{rem})/{d})"
    negative = f"(({n}<0) <> ({d}<0))"
    if isinstance(target, exp.Round):
        offset = f"CASE WHEN ABS({rem})*2 >= ABS({d}) THEN IF({negative},-1,1) ELSE 0 END"
    else:
        offset = f"IF({negative} AND {rem}<>0,-1,0)"
    formula = sqlglot.parse_one(f"({base}+{offset})", read="trino")
    for col in list(formula.find_all(exp.Column)):
        col.replace((top if col.name == "weight_num" else bottom).copy())
    return formula


def exact_weighted_rate(sql: str, release: Release) -> str:
    """Preserve both the original and compiled checks. Planning remains mandatory."""
    try:
        if len(sql) > 12000 or not _safe(sql, release):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if not isinstance(tree, exp.Select) or any(
            type(n) not in _ALLOWED or n.comments or (isinstance(n, exp.TableAlias) and n.args.get("columns"))
            for n in tree.walk()
        ):
            return sql
        (target,) = tree.find_all(exp.Floor, exp.Round)
        if not _reported(tree, target):
            return sql
        sources = _sources(tree, target, release)
        if sources is None:
            return sql
        replacement = _formula(target, sources)
        bounds = _span(sql, target)
        if replacement is None or bounds is None:
            return sql
        start, end = bounds
        if _tokens(sql[start:end]) != _tokens(
            target.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
        ):
            return sql
        target.replace(replacement)
        formula = replacement.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
        fixed = sql[:start] + formula + sql[end:]
        if len(fixed) <= 12000 and sqlglot.parse(fixed, read="trino") == [tree] and _safe(fixed, release):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql
