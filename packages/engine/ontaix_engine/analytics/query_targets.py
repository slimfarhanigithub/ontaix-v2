"""Compile typed selections for authorized SQL and DAX connectors. No database or provider I/O."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Protocol

import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.business_query import (
    Access,
    Binding,
    Selection,
    _draft_selection,
    authorize,
    checked,
)
from ontaix_engine.analytics.explicit_query import Wording, confirm, resolve
from ontaix_engine.analytics.query_capacity import Busy, QueryCapacity
from ontaix_engine.analytics.question_grounding import English, Suggestion, suggest
from ontaix_engine.native.chat_model import ChatModel


class Unsupported(ValueError):
    """The target cannot represent this request with the required guarantees."""


@dataclass(frozen=True)
class Shape:
    """Only template metadata. No user identity, row keys, bounds or parameter values."""

    tenant: str
    revision: str
    source: str
    target: str
    table: str
    field: str
    operation: str
    groups: tuple[str, ...]
    restrictions: tuple[tuple[str, int], ...]
    period: str | None
    ranked: bool


@dataclass(frozen=True)
class Prepared:
    target: str
    statement: str
    arguments: tuple[str | int, ...] = field(repr=False)
    selection_hash: str
    statement_hash: str
    context_hash: str
    binding_hash: str = field(repr=False)

    def xmla_parameters(self) -> dict[str, str]:
        if self.target != "xmla":
            raise Unsupported("Named parameters require XMLA")
        # Catch stale argument substitution. A digest is never a permission grant.
        if self.binding_hash != _digest((self.context_hash, self.arguments)):
            raise Unsupported("Bound argument mismatch")
        return {f"p{i}": str(value) for i, value in enumerate(self.arguments)}


@dataclass(frozen=True)
class Capabilities:
    operations: frozenset[str]
    max_groups: int
    periods: bool
    ranked: bool

    def require(self, shape: Shape):
        if (
            shape.operation not in self.operations
            or len(shape.groups) > self.max_groups
            or (shape.period and not self.periods)
            or (shape.ranked and not self.ranked)
        ):
            raise Unsupported("Operation unavailable on this target")


def verify_equivalence(left: Binding, right: Binding) -> None:
    """Check declared meanings. An approved release must also pass live equivalence tests."""

    def signature(b: Binding):
        b = Binding.model_validate(b)
        return (
            b.tenant,
            b.source,
            b.revision,
            {m.key: m.operation for m in b.metrics},
            {a.key: a.kind for a in b.dimensions},
        )

    if signature(left) != signature(right) or left.target == right.target:
        raise ValueError("Incompatible logical catalogs")


class Target(Protocol):
    @property
    def capabilities(self) -> Capabilities: ...
    @property
    def key(self) -> str: ...
    def authorize(self, binding: Binding, access: Access) -> None: ...
    def render(self, shape: Shape) -> str: ...
    def bind(self, statement: str, values: tuple[str | int, ...]) -> tuple[str | int, ...]: ...


def _sql_name(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


class Trino:
    key = "trino"
    capabilities = Capabilities(frozenset({"sum", "count"}), 4, True, True)

    def authorize(self, binding: Binding, access: Access) -> None:
        if not access.read_only:
            raise Unsupported("Read-only access required")

    def bind(self, statement: str, values: tuple[str | int, ...]) -> tuple[str | int, ...]:
        if statement.count("?") != len(values):
            raise Unsupported("Unbound SQL parameter")
        return values

    def render(self, shape: Shape) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*){2}", shape.table):
            raise Unsupported("Expected a qualified approved table")
        source = ".".join(map(_sql_name, shape.table.split(".")))
        fields = list(map(_sql_name, shape.groups))
        column = _sql_name(shape.field)
        metric = (
            f"SUM(CAST({column} AS DECIMAL(38, 0)))"
            if shape.operation == "sum"
            else f"NULLIF(COUNT({column}), 0)"
        )
        projections = ", ".join([*fields, metric + ' AS "__value"'])
        filters = [
            _sql_name(name) + " IN (" + ", ".join(["?"] * count) + ")" for name, count in shape.restrictions
        ]
        if shape.period:
            filters.append(f"{_sql_name(shape.period)} BETWEEN CAST(? AS DATE) AND CAST(? AS DATE)")
        sql = f"SELECT {projections} FROM {source} WHERE " + " AND ".join(filters)
        if fields:
            sql += " GROUP BY " + ", ".join(fields) + f" HAVING COUNT({column}) > 0"
        if shape.ranked:
            sql += ' ORDER BY "__value" DESC, ' + ", ".join(f + " ASC" for f in fields) + " LIMIT ?"
        (tree,) = sqlglot.parse(sql, read="trino")
        if not isinstance(tree, exp.Select) or len(list(tree.find_all(exp.Table))) != 1:
            raise Unsupported("Expected one read")
        return sql


class XMLA:
    """Parameter names match the XMLA Execute method. Values are always text."""

    @classmethod
    def execute_element(cls, plan: Prepared) -> bytes:
        """Serialize for an already scoped catalog session. This grants no read access."""
        from xml.etree import ElementTree as ET

        if (
            plan.target != cls.key
            or hashlib.sha256(plan.statement.encode()).hexdigest() != plan.statement_hash
        ):
            raise Unsupported("Expected an intact DAX statement")
        if cls().bind(plan.statement, plan.arguments) != plan.arguments:
            raise Unsupported("XMLA parameters must be text")
        root = ET.Element("Execute", xmlns="urn:schemas-microsoft-com:xml-analysis")
        ET.SubElement(ET.SubElement(root, "Command"), "Statement").text = plan.statement
        properties = ET.SubElement(ET.SubElement(root, "Properties"), "PropertyList")
        ET.SubElement(properties, "Format").text = "Tabular"
        params = ET.SubElement(root, "Parameters")
        for key, value in plan.xmla_parameters().items():
            pair = ET.SubElement(params, "Parameter")
            ET.SubElement(pair, "Name").text = key
            ET.SubElement(pair, "Value").text = value
        return ET.tostring(root, encoding="utf-8")

    key = "xmla"
    capabilities = Capabilities(frozenset({"sum", "count"}), 4, True, True)

    def authorize(self, binding: Binding, access: Access) -> None:
        if not access.delegated or not access.read_only:
            raise Unsupported("A delegated read is required")
        if not (binding.verified_filters and binding.delegated_scope):
            raise Unsupported("Measure filter behavior and delegated row scope require verification")

    def bind(self, statement: str, values: tuple[str | int, ...]) -> tuple[str, ...]:
        if set(re.findall(r"@p\d+", statement)) != {f"@p{i}" for i in range(len(values))}:
            raise Unsupported("Unbound XMLA parameter")
        return tuple(map(str, values))

    def render(self, shape: Shape) -> str:
        if "." in shape.table:
            raise Unsupported("Expected a single model table")

        def column(name: str) -> str:
            return f"'{shape.table}'[{name}]"

        def day(i: int) -> str:
            p = f"@p{i}"
            return f"DATE(VALUE(LEFT({p}, 4)), VALUE(MID({p}, 6, 2)), VALUE(RIGHT({p}, 2)))"

        i = 0
        filters = []
        for name, count in shape.restrictions:
            params = ", ".join(f"@p{j}" for j in range(i, i + count))
            filters.append("KEEPFILTERS(TREATAS({" + params + "}, " + column(name) + "))")
            i += count
        if shape.period:
            ref = column(shape.period)
            filters.append(f"KEEPFILTERS(FILTER(VALUES({ref}), {ref} >= {day(i)} && {ref} <= {day(i + 1)}))")
            i += 2
        fields = [column(name) for name in shape.groups]
        metric = f'"__value", [{shape.field}]'
        data = "SUMMARIZECOLUMNS(" + ", ".join([*fields, metric]) + ")" if fields else "ROW(" + metric + ")"
        data = "CALCULATETABLE(" + ", ".join([data, *filters]) + ")"
        if shape.ranked:
            ties = ", ".join(f + ", ASC" for f in fields)
            data = f"TOPN(VALUE(@p{i}), {data}, [__value], DESC, {ties})"
            data += " ORDER BY [__value] DESC, " + ", ".join(f + " ASC" for f in fields)
        return "EVALUATE " + data


def _digest(obj: object) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


_DIRECT = object()


class QueryPlanner:
    """Register trusted compiler implementations once per worker."""

    def __init__(self, targets: tuple[Target, ...], capacity: QueryCapacity):
        self._targets = {t.key: t for t in targets}
        if not targets or len(self._targets) != len(targets):
            raise ValueError("Invalid target registry")
        self._capacity = capacity
        self._render = lru_cache(maxsize=256)(self._template)

    def _template(self, shape: Shape) -> str:
        return self._targets[shape.target].render(shape)

    def cache_info(self):
        return self._render.cache_info()

    def _preflight(self, b: Binding, a: Access) -> Target:
        authorize(b, a)
        target = self._targets.get(b.target)
        if target is None:
            raise Unsupported("Target unavailable")
        target.authorize(b, a)
        return target

    def suggest(self, question: str, binding: Binding, access: Access, english: English) -> Suggestion:
        """Propose an interpretation for review. No statement execution or approval."""
        b, a = Binding.model_validate(binding), Access.model_validate(access)
        self._preflight(b, a)
        result = suggest(question, b, a, english)
        self.compile(result.selection, b, a)
        return result

    def explicit(
        self,
        question: str,
        binding: Binding,
        access: Access,
        wording: Wording,
        *,
        proposal: object = _DIRECT,
    ) -> Selection:
        """Resolve an explicit selection or check a supplied proposal before either compiler sees it."""
        b, a = Binding.model_validate(binding), Access.model_validate(access)
        self._preflight(b, a)
        if proposal is _DIRECT:
            selection = resolve(question, b, a, wording)
        elif isinstance(proposal, Selection):
            selection = confirm(question, proposal, b, a, wording)
        else:
            raise ValueError("A supplied proposal must be a complete selection")
        self.compile(selection, b, a)
        return selection

    def draft(self, question: str, binding: Binding, access: Access, model: ChatModel) -> Selection:
        b, a = Binding.model_validate(binding), Access.model_validate(access)
        self._preflight(b, a)
        result = _draft_selection(question, b, a, model)
        self.compile(result, b, a)
        return result

    def compile(self, selection: Selection, binding: Binding, access: Access) -> Prepared:
        s, b, a = (
            Selection.model_validate(selection),
            Binding.model_validate(binding),
            Access.model_validate(access),
        )
        scope = checked(s, b, a)
        target = self._preflight(b, a)
        columns = {d.key: d.column for d in b.dimensions}
        measure = next(m for m in b.metrics if m.key == s.metric)
        shape = Shape(
            b.tenant,
            b.revision,
            b.source,
            b.target,
            b.table,
            measure.field,
            measure.operation,
            tuple(columns[key] for key in s.group_by),
            tuple((columns[f.key], len(f.members)) for f in scope),
            columns[s.period.key] if s.period else None,
            s.top is not None,
        )
        target.capabilities.require(shape)
        args: tuple[str | int, ...] = tuple(v for f in scope for v in f.members)
        if s.period:
            args += (s.period.start, s.period.end)
        if s.top is not None:
            args += (s.top,)
        stmt = self._render(shape)
        args = target.bind(stmt, args)
        s_hash = _digest(s.model_dump())
        statement_hash = hashlib.sha256(stmt.encode()).hexdigest()
        context_hash = _digest((a.model_dump(), b.model_dump(), s_hash, statement_hash))
        return Prepared(
            b.target, stmt, args, s_hash, statement_hash, context_hash, _digest((context_hash, args))
        )

    @contextmanager
    def admit(
        self, selection: Selection, binding: Binding, access: Access, audit: Callable[[dict], None]
    ) -> Iterator[Prepared]:
        """Call inside the data plane. Hold capacity through consumption and require the audit sink."""
        a = Access.model_validate(access)
        info = dict(tenant=a.tenant, principal=a.principal, revision=a.revision, source=a.source)
        try:
            slot = self._capacity.admit(a.tenant)
            with slot:
                try:
                    query = self.compile(selection, binding, a)
                except ValueError:
                    audit(dict(info, status="denied"))
                    raise
                info.update(
                    target=query.target,
                    context=query.context_hash,
                    selection=query.selection_hash,
                    statement=query.statement_hash,
                )
                audit(dict(info, status="admitted"))
                try:
                    yield query
                except BaseException:
                    audit(dict(info, status="failed"))
                    raise
                else:
                    audit(dict(info, status="finished"))
        except Busy:
            if "context" not in info:
                audit(dict(info, status="busy"))
            raise
