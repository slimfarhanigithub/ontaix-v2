"""Wider exact sums through checked projections and restricted signed quantities."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import Scope, traverse_scope
from sqlglot.tokenizer_core import TokenType

from ontaix_engine.analytics.filtered_windows import compile_window_filters
from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.analytics.wide_ranking import draft_ratio_report
from ontaix_engine.analytics.wide_sums import _direct, _grammar, _measure, _replace
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource


def _tokens(sql: str, tree: exp.Select) -> bool:
    """The renderer can add AS before a subquery alias. Accept no other change."""
    aliases = {q.args["alias"].this.meta.get("start") for q in tree.find_all(exp.Subquery) if q.alias}
    source = sqlglot.tokenize(sql, read="trino")
    original = []
    for i, token in enumerate(source):
        if i and token.start in aliases and source[i - 1].token_type == TokenType.R_PAREN:
            original.append((TokenType.ALIAS, "as"))
        original.append((token.token_type, token.text.lower()))
    rendered = tree.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
    return original == [(t.token_type, t.text.lower()) for t in sqlglot.tokenize(rendered, read="trino")]


def _physical(table: object, name: str) -> bool:
    return type(table) is exp.Table and ".".join((table.catalog, table.db, table.name)) == name


def _left_detail(scope: Scope, release: Release) -> str | None:
    """Allow one direct parent-to-detail link on its registered keys."""
    if not isinstance(release, RelatedRelease):
        return None
    joins = scope.expression.args.get("joins") or []
    if len(joins) != 1 or len(scope.selected_sources) != 2:
        return None
    join = joins[0]
    if join.side != "LEFT" or join.kind or join.method or join.args.get("using"):
        return None
    parent = scope.expression.args["from_"].this
    detail = join.this
    if not _physical(parent, release.parent_table) or not _physical(detail, release.detail.table):
        return None
    p, d = parent.alias_or_name, detail.alias_or_name
    if not p or not d or p.lower() == d.lower():
        return None
    cond = join.args.get("on")
    if type(cond) is not exp.EQ:
        return None
    pair = (exp.column(release.parent_fields[0], table=p), exp.column(release.detail.fields[1], table=d))
    if (cond.this, cond.expression) not in (pair, pair[::-1]):
        return None
    return d


def _signed(item: exp.Case, label: str, fields: dict[str, str], codes: set[str], joined: bool) -> bool:
    if item.args.get("default") != exp.Literal.number(0):
        return False

    def column(x, role):
        return _direct(x, label, fields) == role and (not joined or x.unnest().table == label)

    if not column(item.this, "status"):
        return False
    seen = set()
    for arm in item.args["ifs"]:
        code, quantity = arm.this, arm.args["true"].unnest()
        if type(code) is not exp.Literal or not code.is_string or code.this not in codes - seen:
            return False
        seen.add(code.this)
        if not column(quantity.this if type(quantity) is exp.Neg else quantity, "units"):
            return False
    return bool(seen)


def _targets(tree: exp.Select, release: Release) -> list[exp.Sum]:
    r = release.detail if isinstance(release, RelatedRelease) else release
    origin = {r.fields[3]: "status", r.fields[4]: "units", r.fields[5]: "cents"}
    codes = {code for _, code in r.states}
    prior: dict[int, dict[str, str]] = {}
    selected = []
    for scope in traverse_scope(tree):
        query = scope.expression
        if type(query) is not exp.Select or scope.outer_columns:
            return []
        joined = bool(query.args.get("joins"))
        inherited = False
        if joined:
            registered = _left_detail(scope, release)
            if not registered:
                return []
            label, fields = registered, origin
        else:
            if len(scope.selected_sources) != 1:
                return []
            ((label, (_, source)),) = scope.selected_sources.items()
            if isinstance(source, Scope) and id(source) in prior:
                fields = prior[id(source)]
                inherited = True
            elif _physical(source, r.table):
                fields = origin
            else:
                return []
        names: set[str] = set()
        outputs: dict[str, str] = {}
        for v in query.expressions:
            if v.is_star:
                if not inherited or query is tree or type(v) not in (exp.Column, exp.Star):
                    return []
                if type(v) is exp.Column and (v.db or v.catalog or v.table != label):
                    return []
                expanded = fields
            else:
                if not v.output_name and query is not tree:
                    return []
                # A calculated alias occupies its name but carries no proof.
                kind = None if joined else _direct(v.unalias(), label, fields)
                expanded = {v.output_name: kind or ""}
            for name, role in expanded.items():
                if name.lower() in names:
                    return []
                names.add(name.lower())
                outputs[name] = role
        prior[id(scope)] = outputs
        measures = {k: t for k, t in fields.items() if t in ("units", "cents")}
        for agg in scope.find_all(exp.Sum):
            item = agg.this.unnest()
            if type(item) is exp.Case and item.this is not None:
                if not _signed(item, label, fields, codes, joined):
                    return []
                selected.append(agg)
            elif joined:
                return []
            elif _measure(item, label, measures):
                selected.append(agg)
    return selected


def widen_derived(sql: str, release: Release) -> str:
    """Keep unknown shapes unchanged. All normal binding and planning checks still apply."""
    if len(sql) > 12000 or "sum" not in sql.lower() or not sql.isascii():
        return sql
    try:
        approved = _checked(release)
        if not _safe(sql, approved):
            return sql
        raw = sql.rstrip().removesuffix(";")
        (original,) = sqlglot.parse(raw, read="trino")
        if type(original) is not exp.Select or not _tokens(raw, original):
            return sql
        base = compile_window_filters(raw, approved)
        (tree,) = sqlglot.parse(base, read="trino")
        if type(tree) is not exp.Select or not _grammar(tree, False, derived=True) or not _tokens(base, tree):
            return sql
        chosen = _targets(tree, approved)
        fixed = _replace(base, tree, chosen) if chosen else None
        if fixed and _safe(fixed, approved):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _Derived:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        p = self.model.complete_json(system, user)
        if (
            type(p) is dict
            and p.get("answerable") is True
            and isinstance(p.get("sql"), str)
            and p.get("missing") == []
            and not set(p) - {"answerable", "missing", "sql", "confidence"}
        ):
            return dict(p, sql=widen_derived(p["sql"], self.release))
        return p


def draft_derived_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Opt in to verified derived measures, leaving ordinary Ask untouched."""
    r = _checked(release)
    return draft_ratio_report(question, r, _Derived(model, r), source)
