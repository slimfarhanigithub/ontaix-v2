"""Opt-in accumulation of integral release measures with an explicit decimal result."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import Scope, traverse_scope
from sqlglot.tokenizer_core import TokenType

from ontaix_engine.analytics.exact_spreads import draft_spread_report
from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.analytics.weighted_rates import _plain_cast, exact_weighted_rate
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource

# All supported numeric expressions are integral. Ordinary integer division,
# fractional literals and unverified functions could change under coercion.
_ALLOWED = {
    exp.Select,
    exp.CTE,
    exp.With,
    exp.Subquery,
    exp.From,
    exp.Where,
    exp.Group,
    exp.Having,
    exp.Table,
    exp.TableAlias,
    exp.Alias,
    exp.Identifier,
    exp.Column,
    exp.Literal,
    exp.Star,
    exp.In,
    exp.And,
    exp.Or,
    exp.Not,
    exp.EQ,
    exp.NEQ,
    exp.GT,
    exp.GTE,
    exp.LT,
    exp.LTE,
    exp.Between,
    exp.DateAdd,
    exp.Var,
    exp.Case,
    exp.If,
    exp.Paren,
    exp.Coalesce,
    exp.Nullif,
    exp.Max,
    exp.Min,
    exp.Greatest,
    exp.Sum,
    exp.Count,
    exp.CountIf,
    exp.Neg,
    exp.Add,
    exp.Sub,
    exp.Order,
    exp.Ordered,
    exp.Window,
    exp.WindowSpec,
    exp.RowNumber,
}
_WEIGHTED = {exp.Mul, exp.Mod, exp.Div, exp.Cast, exp.DataType, exp.DataTypeParam}


def _grammar(tree: exp.Select, weighted: bool, *, derived: bool = False) -> bool:
    # Trino resolves unquoted CTE names without regard to case. A nested
    # name shadow must never transfer the outer measure's type.
    names = [q.alias.lower() for q in tree.find_all(exp.CTE)]
    if len(set(names)) != len(names):
        return False
    allowed = _ALLOWED
    if derived:
        allowed = allowed | {exp.FirstValue, exp.LastValue, exp.Join, exp.NullSafeNEQ}
    for node in tree.walk():
        if node.comments or (type(node) not in allowed and not (weighted and type(node) in _WEIGHTED)):
            return False
        # Rebinding names at the consuming table can swap quantities and
        # signed amounts without changing the producing projection.
        if type(node) is exp.TableAlias and node.args.get("columns"):
            return False
        if type(node) is exp.Identifier and node.quoted:
            return False
        if type(node) is exp.Literal and not (node.is_string or node.is_int):
            return False
        if type(node) is exp.Cast and not (_plain_cast(node, "DECIMAL(38,0)") or _plain_cast(node, "BIGINT")):
            return False
        if type(node) is exp.Star and type(node.parent) is not exp.Count:
            parent = node.parent
            owner = parent.parent if type(parent) is exp.Column else parent
            if not derived or type(owner) is not exp.Select or any(node.args.values()):
                return False
        if type(node) in (exp.FirstValue, exp.LastValue):
            if (
                type(node.parent) is not exp.Window
                or type(node.this) is not exp.Column
                or set(node.args) - {"this"}
            ):
                return False
        if type(node) is exp.With and node.args.get("recursive"):
            return False
        if type(node) in (exp.Max, exp.Min) and node.expressions:
            return False
        if type(node) is exp.WindowSpec:
            for field in ("start", "end"):
                offset = node.args.get(field)
                if isinstance(offset, exp.Expr) and not (type(offset) is exp.Literal and offset.is_int):
                    return False
        if type(node) is exp.DateAdd:
            step = node.expression.unnest()
            count = step.this if type(step) is exp.Neg else step
            if type(count) is not exp.Literal or not count.is_int:
                return False
    return True


def _direct(x: exp.Expr, label: str, source: dict[str, str]) -> str | None:
    c = x.unnest()
    if type(c) is not exp.Column or c.db or c.catalog or (c.table and c.table != label):
        return None
    return source.get(c.name)


def _measure(node: exp.Expr, label: str, source: dict[str, str]) -> bool:
    item = node.unnest()
    zero = exp.Literal.number(0)
    if type(item) is exp.Case and not item.this and item.args.get("default") == zero:
        choices = [branch.args["true"] for branch in item.args["ifs"]]
    elif type(item) is exp.If and item.args.get("false") == zero:
        choices = [item.args["true"]]
    else:
        choices = [item]
    selected = set()
    for x in choices:
        x = x.unnest()
        negative = type(x) is exp.Neg
        value = _direct(x.this if negative else x, label, source)
        # Quantity is nonnegative in this event contract. Negating the
        # minimum signed amount would overflow before the cast.
        if not value or (negative and value != "units"):
            return False
        selected.add(value)
    return len(selected) == 1


def _targets(tree: exp.Select, release: Release) -> list[exp.Sum]:
    detail = release.detail if isinstance(release, RelatedRelease) else release
    origin = {detail.fields[4]: "units", detail.fields[5]: "cents"}
    prior: dict[int, dict[str, str]] = {}
    selected = []
    for scope in traverse_scope(tree):
        statement = scope.expression
        if type(statement) is not exp.Select or scope.outer_columns or len(scope.selected_sources) != 1:
            return []
        ((label, (_, source)),) = scope.selected_sources.items()
        if isinstance(source, Scope) and id(source) in prior:
            fields = prior[id(source)]
        elif type(source) is exp.Table and ".".join((source.catalog, source.db, source.name)) == detail.table:
            fields = origin
        else:
            return []
        # A computed expression never acquires the type of its alias.
        names = set()
        outputs = {}
        for value in statement.expressions:
            name = value.output_name
            if (not name and statement is not tree) or name.lower() in names:
                return []
            names.add(name.lower())
            field = _direct(value.unalias(), label, fields)
            if field:
                outputs[name] = field
        prior[id(scope)] = outputs
        for agg in scope.find_all(exp.Sum):
            if _measure(agg.this, label, fields):
                selected.append(agg)
    return selected


def _replace(sql: str, tree: exp.Select, selected: list[exp.Sum]) -> str | None:
    # The same expression may appear many times in an exact percentage.
    # Preserve the source text outside its operands, including literal case.
    tokens = sqlglot.tokenize(sql, read="trino")
    stack = []
    spans = {}
    for i, token in enumerate(tokens):
        if token.token_type == TokenType.L_PAREN:
            stack.append(i)
        elif token.token_type == TokenType.R_PAREN:
            if not stack:
                return None
            left = stack.pop()
            if left and tokens[left - 1].text.upper() == "SUM":
                spans[tokens[left - 1].start] = (tokens[left].end + 1, token.start)
    if stack:
        return None
    replacements = []
    for agg in selected:
        span = spans.get(agg.meta.get("start"))
        if not span:
            return None
        a, b = span
        replacements.append((a, b))
        agg.set(
            "this", exp.Cast(this=agg.this.copy(), to=exp.DataType.build("DECIMAL(38,0)", dialect="trino"))
        )
    boundary = len(sql)
    for a, b in sorted(replacements, reverse=True):
        if not a < b <= boundary:
            return None
        sql = sql[:a] + "CAST(" + sql[a:b] + " AS DECIMAL(38,0))" + sql[b:]
        boundary = a
    return sql if len(sql) <= 12000 and sqlglot.parse(sql, read="trino") == [tree] else None


def widen_sums(sql: str, release: Release) -> str:
    """For exact integral reports only. Require a release check and plan after drafting."""
    if len(sql) > 12000 or "sum" not in sql.lower() or not sql.isascii():
        return sql
    try:
        approved = _checked(release)
        if not _safe(sql, approved):
            return sql
        base = sql.rstrip().removesuffix(";")
        original = sqlglot.parse_one(base, read="trino")
        if type(original) is not exp.Select:
            return sql
        # First prove the one final whole rate. Never transform a free
        # division, even one that only consumes an aggregate through an alias.
        weighted = False
        if original.find(exp.Div):
            if len(list(original.find_all(exp.Div))) != 1 or original.find(exp.Mod):
                return sql
            exact = exact_weighted_rate(base, approved)
            if exact == base:
                return sql
            weighted = True
            base = exact
        (tree,) = sqlglot.parse(base, read="trino")
        if type(tree) is not exp.Select or not _grammar(tree, weighted):
            return sql

        def tokens(s):
            return [(t.token_type, t.text.lower()) for t in sqlglot.tokenize(s, read="trino")]

        if tokens(base) != tokens(tree.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)):
            return sql
        selected = _targets(tree, approved)
        if not selected:
            return sql
        fixed = _replace(base, tree, selected)
        if fixed and _safe(fixed, approved):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _Sums:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system, user)
        if (
            type(proposal) is dict
            and proposal.get("answerable") is True
            and isinstance(proposal.get("sql"), str)
            and proposal.get("missing") == []
            and not set(proposal) - {"answerable", "missing", "sql", "confidence"}
        ):
            return dict(proposal, sql=widen_sums(proposal["sql"], self.release))
        return proposal


def draft_sum_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Opt into wider integer sums. Ordinary approval and execution checks still apply."""
    r = _checked(release)
    return draft_spread_report(question, r, _Sums(model, r), source)
