"""Compile a bounded pipeline against one trusted release. No storage, I/O or model calls."""

from __future__ import annotations

import hashlib
import json
import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.expressions import NUMERIC, Expressions, Term, require, unpack
from ontaix_engine.native.aggregate import single_aggregate


def _check_size(plan: dict) -> None:
    stack: list[tuple[object, int]] = [(plan, 0)]
    visited = 0
    while stack:
        item, level = stack.pop()
        visited += 1
        require(level <= 16 and visited <= 240)
        if isinstance(item, dict):
            require(len(item) <= 10 and all(isinstance(k, str) and len(k) <= 12 for k in item))
            stack.extend((v, level + 1) for v in item.values())
        elif isinstance(item, list):
            require(len(item) <= 10)
            stack.extend((v, level + 1) for v in item)
        elif isinstance(item, str):
            require(len(item) <= 128 and "\x00" not in item)
            item.encode("utf-8")
        else:
            require(type(item) in (bool, int))


def _boundary(n: int) -> str:
    if n == 0:
        return "CURRENT ROW"
    return f"{abs(n)} " + ("PRECEDING" if n < 0 else "FOLLOWING")


class _Pipeline(Expressions):
    def __init__(self, release: EventRelease) -> None:
        super().__init__(release)
        self.used: set[str] = set()
        self.identity = {"id"}
        self.run_keys: dict[str, set[str]] = {}
        self.notes: list[str] = ["Use records in the permitted areas."]
        roles = {
            "id": ("id", f"{release.item} ID"),
            "entity": ("entity", f"{release.entity} ID"),
            "day": ("date", "event day"),
            "status": ("state", "status"),
            "units": ("number", "units"),
            "cents": ("number", "amount in cents"),
            "note": ("note", "note"),
            "area": ("place", "area"),
            "flag": ("bool", release.flag),
        }
        projection = []
        for name, (key, (kind, label)) in zip(release.fields, roles.items(), strict=True):
            self.fields[key] = Term("_" + key, kind, label)
            projection.append(f"{name} AS _{key}")
        permitted = ", ".join(self.bind(a) for a in release.permitted_areas)
        self.sql = (
            f"SELECT {', '.join(projection)} FROM {release.table} WHERE {release.fields[7]} IN ({permitted})"
        )

    def expr(self, item: object) -> Term:
        # A run ID is a local grouping key. It is not a value or a portable identifier.
        if isinstance(item, str):
            require(item not in self.run_keys)
        return super().expr(item)

    def row_by(self, args: list, partition: str, keys: list[str]) -> Term:
        # A tie must never be settled by physical scan order.
        require(1 <= len(args) <= 6)
        covered = set(keys)
        order, labels = [], []
        for pair in args:
            require(isinstance(pair, list) and len(pair) == 2)
            name, direction = pair
            field = self.field(name).expect(*NUMERIC, "date", "id", "entity")
            require(name not in covered and direction in ("asc", "desc"))
            covered.add(name)
            order.append(f"{field.sql} {direction.upper()} NULLS LAST")
            labels.append(f"{field.label} " + ("ascending" if direction == "asc" else "descending"))
        require(self.identity <= covered)
        clause = f"{partition} ORDER BY {', '.join(order)}".strip()
        label = "row number by " + " then ".join(labels) + ", nulls last"
        return Term(f"ROW_NUMBER() OVER ({clause})", "count", label)

    def window(self, spec: object, partition: str, keys: list[str]) -> Term:
        op, args = unpack(spec)
        if op == "row_by":
            return self.row_by(args, partition, keys)
        if op == "day_run":
            require(not args)
            day = self.field("day").expect("date")
            # Duplicates share a rank. The difference stays constant until a day is skipped.
            clause = f"{partition} ORDER BY {day.sql} ASC NULLS LAST".strip()
            days = f"DATE_DIFF('day', DATE '1970-01-01', {day.sql})"
            return Term(
                f"({days} - DENSE_RANK() OVER ({clause}))",
                "run",
                "the group identifier for consecutive calendar days within this partition",
            )
        frame = ""
        if op in ("row", "lag", "lead", "running"):
            self.field("day")
            self.field("id")
            order = "ASC"
            if op == "row":
                require(len(args) == 1 and args[0] in ("asc", "desc"))
                order = args[0].upper()
                term = Term("ROW_NUMBER()", "count", "row number")
            elif op == "running":
                require(len(args) == 1)
                term = self.aggregate(args[0], window=True)
                frame = " ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW"
            else:
                require(len(args) == 2 and type(args[1]) is int and 1 <= args[1] <= 365)
                value = self.expr(args[0])
                direction = "earlier" if op == "lag" else "later"
                unit = "position" if args[1] == 1 else "positions"
                term = Term(
                    f"{op.upper()}({value.sql}, {args[1]})",
                    value.kind,
                    f"{value.label} {args[1]} {unit} {direction}",
                )
            frame = f" ORDER BY _day {order}, _id {order}" + frame
            detail = "from the start through this record, " if op == "running" else ""
            detail += "by day then ID " + ("ascending" if order == "ASC" else "descending")
        elif op == "range":
            require(len(args) == 3)
            start, end, agg = args
            require(type(start) is int and type(end) is int and -3660 <= start <= end <= 3660)
            self.field("day")
            term = self.aggregate(agg, window=True)
            frame = (
                " ORDER BY DATE_DIFF('day', DATE '1970-01-01', _day)"
                f" RANGE BETWEEN {_boundary(start)} AND {_boundary(end)}"
            )
            detail = f"for calendar day offsets {start} through {end} inclusive"
        else:
            term = self.aggregate(spec, window=True)
            detail = "over the full group"
        return Term(
            f"{term.sql} OVER ({partition}{frame})", term.kind, f"{term.label} {detail}", term.empty_zero
        )

    def step(self, action: object, index: int) -> None:
        op, args = unpack(action)
        source = f"({self.sql}) AS _step{index}"
        if op == "filter":
            require(len(args) == 1)
            pred = self.expr(args[0]).expect("bool")
            self.sql = f"SELECT * FROM {source} WHERE {pred.sql}"
            self.notes.append(f"Keep rows where {pred.label}.")
            return
        require(op in ("derive", "group", "window"))
        require(len(args) == (1 if op == "derive" else 2))
        keys = [] if op == "derive" else args[0]
        require(isinstance(keys, list) and all(isinstance(k, str) for k in keys))
        require(len(set(keys)) == len(keys) <= 6)
        for key in keys:
            if key in self.run_keys:
                require(self.run_keys[key].issubset(keys))
        grouped = {k: self.field(k) for k in keys}
        by = ", ".join(v.sql for v in grouped.values())
        names = ", ".join(v.label for v in grouped.values()) or "all records together"
        outputs = args[-1]
        require(isinstance(outputs, dict) and 1 <= len(outputs) <= 8)
        new = {}
        fields = [v.sql for v in grouped.values()] if op == "group" else ["*"]
        if op == "group":
            self.notes.append(f"Group by {names}.")
        elif op == "window":
            self.notes.append(f"Keep each row and calculate within {names}.")
        for key, spec in outputs.items():
            require(re.fullmatch("v[0-9]", key) is not None and key not in self.used)
            self.used.add(key)
            if op == "derive":
                value = self.expr(spec)
            elif op == "group":
                value = self.aggregate(spec)
            else:
                value = self.window(spec, "PARTITION BY " + by if by else "", keys)
            if value.kind == "run":
                self.run_keys[key] = set(keys)
            name = f"value {int(key[1]) + 1}"
            expression = f"COALESCE({value.sql}, 0)" if value.empty_zero else value.sql
            fields.append(f"{expression} AS _{key}")
            new[key] = Term("_" + key, value.kind, name)
            self.notes.append(f"Set {name} to {value.label}.")
        if op == "group":
            self.identity = set(keys)
        self.fields = (grouped if op == "group" else self.fields) | new
        group = f" GROUP BY {by}" if op == "group" and by else ""
        self.sql = f"SELECT {', '.join(fields)} FROM {source}{group}"

    def source_material(self, tree: exp.Select) -> dict:
        tables = list(tree.find_all(exp.Table))
        require(len(tables) == 1 and tables[0].sql(dialect="trino") == self.release.table)
        return self.release.model_dump()

    def result(self, plan: dict) -> Prepared:
        final = self.aggregate(plan["result"], final=True).expect(*NUMERIC)
        self.notes.append(f"Return the {final.label}.")
        stmt = f"SELECT COALESCE({final.sql}, 0) FROM ({self.sql}) AS _answer"
        params: list[str | int] = []

        def bind(match: re.Match[str]) -> str:
            params.append(self.values[int(match[1])])
            return "?"

        sql = re.sub(r":arg(\d+)", bind, stmt)
        require(len(params) == len(self.values) == sql.count("?"))
        try:
            tree = sqlglot.parse_one(sql, read="trino")
        except SqlglotError as exc:
            raise ValueError("Invalid compiled query") from exc
        if not isinstance(tree, exp.Select) or not single_aggregate(tree):
            raise ValueError("Expected a single aggregate")
        material = json.dumps([self.source_material(tree), plan, sql, params], ensure_ascii=True)
        return Prepared(
            sql, tuple(params), hashlib.sha256(material.encode()).hexdigest(), " ".join(self.notes)
        )


def checked_release(release: EventRelease) -> EventRelease:
    r = EventRelease.model_validate(release.model_dump())
    require(len(r.permitted_areas) <= 100)
    for value in (r.item, r.entity, r.flag, *r.permitted_areas, *(name for name, _ in r.states)):
        require(bool(value.strip()) and "\x00" not in value)
        value.encode("utf-8")
    return r


def compile_calculation(plan: dict, release: EventRelease) -> Prepared:
    """Prepare a query. Authorization, release checking and planning are still required before a read."""
    _check_size(plan)
    require(isinstance(plan, dict) and set(plan) in ({"steps", "result"}, {"result"}))
    steps = plan.get("steps", [])
    require(isinstance(steps, list) and len(steps) <= 6)
    pipeline = _Pipeline(checked_release(release))
    for i, step in enumerate(steps):
        pipeline.step(step, i)
    return pipeline.result(plan)
