"""Optional vocabulary checks over qualified scalar SQL on already scoped views."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import Scope, find_all_in_scope, traverse_scope

from ontaix_engine.analytics.group_ranking import draft_rank_report
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _catalog, _checked, direct_checks
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource
from ontaix_engine.validation import resolve_drafted_sql

# Empty means a known free-text field. Missing means no proof of origin.
type Labels = tuple[str, ...]
type Domains = dict[tuple[str, str], Labels]


def _domains(r: Release) -> Domains:
    events = r.detail if isinstance(r, RelatedRelease) else r
    fields = events.fields
    result = {
        (events.table, fields[3]): tuple(code for _, code in events.states),
        (events.table, fields[7]): events.permitted_areas,
        (events.table, fields[6]): (),
    }
    if isinstance(r, RelatedRelease):
        result[r.parent_table, r.parent_fields[3]] = r.permitted_zones
    return result


class _Lineage:
    def __init__(self, r: Release):
        self.fields = _domains(r)
        self.memo: dict[tuple[Scope, int], Labels | None] = {}

    def output(self, scope: Scope, i: int) -> Labels | None:
        key = scope, i
        if key in self.memo:
            return self.memo[key]
        query = scope.expression
        result = None
        if isinstance(query, exp.Select):
            result = self.values(query.selects[i].unalias(), scope)
        elif isinstance(query, exp.SetOperation) and len(scope.set_operation_scopes) == 2:
            left, right = scope.set_operation_scopes
            a = self.output(left, i)
            b = self.output(right, i)
            if isinstance(query, exp.Union):
                if a and b:
                    result = tuple(dict.fromkeys((*a, *b)))
                elif a == () or b == ():
                    result = ()
            else:
                # A difference or intersection cannot introduce new labels
                # outside its left operand.
                result = a
        self.memo[key] = result
        return result

    def values(self, node: exp.Expr, scope: Scope, *, literal: bool = False) -> Labels | None:
        node = node.unnest()
        if isinstance(node, (exp.Lower, exp.Upper)):
            choices = self.values(node.this, scope, literal=literal)
            if choices is None:
                return None
            if not all(s.isascii() for s in choices):
                raise ValueError("Unverified case conversion")
            convert = str.lower if isinstance(node, exp.Lower) else str.upper
            return tuple(convert(c) for c in choices)
        if literal:
            if isinstance(node, exp.Literal) and node.is_string:
                return (node.this,)
            return None
        if not isinstance(node, exp.Column):
            return None
        current: Scope | None = scope
        while current is not None:
            entry = current.selected_sources.get(node.table)
            if entry is not None:
                source = entry[1]
                if isinstance(source, exp.Table):
                    name = ".".join((source.catalog, source.db, source.name))
                    return self.fields.get((name.casefold(), node.name.casefold()))
                if isinstance(source, Scope) and isinstance(source.expression, exp.Selectable):
                    matches = [
                        i
                        for i, e in enumerate(source.expression.selects)
                        if e.alias_or_name.casefold() == node.name.casefold()
                    ]
                    if len(matches) == 1:
                        return self.output(source, matches[0])
                return None
            if not current.can_be_correlated:
                break
            current = current.parent
        return None


def _allowed(scope: Scope, lineage: _Lineage) -> bool:
    def valid(left: exp.Expr, right: exp.Expr) -> bool:
        choices = lineage.values(left, scope)
        if not choices:
            return True
        value = lineage.values(right, scope, literal=True)
        return value is None or value[0] in choices

    def compatible(left: exp.Expr, right: exp.Expr) -> bool:
        return valid(left, right) and valid(right, left)

    for cond in find_all_in_scope(
        scope.expression, exp.EQ, exp.NEQ, exp.NullSafeEQ, exp.NullSafeNEQ, exp.In, exp.Case
    ):
        if isinstance(cond, exp.In):
            if not all(valid(cond.this, item) for item in cond.expressions):
                return False
            # A literal on the left need only belong to one candidate
            # domain. An open note can also supply a match.
            if cond.expressions and not any(valid(item, cond.this) for item in cond.expressions):
                return False
        elif isinstance(cond, exp.Case):
            if cond.this is not None and not all(
                compatible(cond.this, branch.this) for branch in cond.args["ifs"]
            ):
                return False
        elif not compatible(cond.this, cond.expression):
            return False
    return True


def _rename(sql: str, scopes: list[Scope], r: Release, lineage: _Lineage) -> str | None:
    """Rescue only a single explicit derived label with a conflicting spelling."""
    if len(scopes) != 2:
        return None
    inner, outer = scopes
    tree = outer.expression
    if (
        len(inner.selected_sources) != 1
        or len(outer.selected_sources) != 1
        or next(iter(outer.selected_sources.values()))[1] is not inner
        or len(inner.expression.expressions) != 1
        or not outer.columns
        or tree.find(exp.Order, exp.Group, exp.Limit, exp.Offset, exp.Join) is not None
        or any(alias.columns for alias in tree.find_all(exp.TableAlias))
    ):
        return None
    projection = inner.expression.expressions[0]
    if not isinstance(projection, exp.Alias) or lineage.values(projection.this, inner) is None:
        return None
    name = projection.alias.casefold()
    if not any(field == name and labels for (_, field), labels in lineage.fields.items()):
        return None
    where = tree.args.get("where")
    if where is None or any(
        c.name.casefold() != name or c.find_ancestor(exp.Where) is not where for c in outer.columns
    ):
        return None
    fresh = "ontaix_scoped_label"
    if fresh in sql.casefold():
        return None
    # Change original identifier spans only. Require exact agreement with a
    # second binding after the rename, including all physical references.
    spans = set()
    for token in [projection.args.get("alias"), *(c.this for c in outer.columns)]:
        if not isinstance(token, exp.Identifier) or token.quoted:
            return None
        start, end = token.meta.get("start"), token.meta.get("end")
        if not isinstance(start, int) or not isinstance(end, int) or sql[start : end + 1].casefold() != name:
            return None
        spans.add((start, end + 1))
        token.set("this", fresh)
    for start, stop in sorted(spans, reverse=True):
        sql = sql[:start] + fresh + sql[stop:]
    result, after = resolve_drafted_sql(sql, _catalog(r))
    if not result.ok or after != tree or not direct_checks(sql, r):
        return None
    return sql


def checked_labels(sql: str, release: Release) -> str | None:
    """Supplement normal gates for direct labels, projections and ASCII case calls.

    This cannot authorize SQL. Other expressions and nonliteral comparisons
    remain subject to normal checks. Always plan against the scoped source.
    """
    r = _checked(release)
    if type(sql) is not str:
        return None
    try:
        (original,) = sqlglot.parse(sql, read="trino")
        if not isinstance(original, exp.Select):
            return None
        check, tree = resolve_drafted_sql(sql, _catalog(r))
        if not check.ok or not isinstance(tree, exp.Select) or not single_aggregate(tree):
            return None
        lineage = _Lineage(r)
        scopes = traverse_scope(tree)
        if not scopes or not all(_allowed(scope, lineage) for scope in scopes):
            return None
        if direct_checks(sql, r):
            return sql
        return _rename(sql, scopes, r, lineage)
    except (SqlglotError, ValueError, RecursionError):
        return None


class _LabelModel:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system, user)
        if (
            type(proposal) is dict
            and "window" not in proposal
            and proposal.get("answerable") is True
            and isinstance(proposal.get("sql"), str)
        ):
            sql = checked_labels(proposal["sql"], self.release)
            return {} if sql is None else dict(proposal, sql=sql)
        return proposal


def draft_label_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """One optional draft. Keep scoped planning, metering and integer read gates."""
    r = _checked(release)
    return draft_rank_report(question, r, _LabelModel(model, r), source)
