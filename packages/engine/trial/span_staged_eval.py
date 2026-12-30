"""Two independent values of a staged calculation on hand-built rows, for developer tests only.

`reference` computes what a specification means, directly from its definition, in plain Python
over the rows the release permits. It never sees the typed plan or the statement.

`execute` runs the admitted statement itself in an in-memory SQLite database that holds the same
rows under the release's own table and column names, including rows the release does not permit
(another area, another parent region), so the statement's own scope is what removes them. The
statement is adapted mechanically for SQLite and nothing else: table names lose their catalog and
schema, a day difference becomes a Julian day difference, a DATE cast of a text literal becomes
that literal (days are stored as ISO text, which sorts by calendar order), and decimal casts are
dropped.

A test compares both with a number worked out by hand for the question.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import date

import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_staged_spec import Rows, Spec

# The most entries a Trino sequence holds.
SEQUENCE_LIMIT = 10000

_CMP = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
}


def detail(
    entity: int,
    day: str,
    status: str,
    area: str,
    units: int = 0,
    cents: int = 0,
    flag: bool = False,
) -> dict:
    """One detail row. Row identifiers are assigned when the rows are loaded."""
    return dict(entity=entity, day=day, status=status, area=area, units=units, cents=cents, flag=flag)


def parent(entity: int, opened: str, budget: int, region: str) -> dict:
    return dict(entity=entity, opened=opened, budget=budget, region=region)


def reference(spec: Spec, r: Release, details: list[dict], parents: list[dict] | None = None) -> int:
    """The number the specification means on these rows."""
    event = _event(r)
    visible = [x for x in details if x["area"] in event.permitted_areas]
    regions: dict[int, str] = {}
    owners: dict[int, dict] = {}
    if isinstance(r, RelatedRelease):
        assert parents is not None
        owners = {p["entity"]: p for p in parents if p["region"] in r.permitted_zones}
        regions = {k: p["region"] for k, p in owners.items()}

    def rows_of(cond: Rows, pool: list[dict]) -> list[dict]:
        both = spec.scope.merge(cond)
        assert both is not None
        return [x for x in pool if _match(both, x, regions.get(x["entity"]))]

    def measure(m: tuple, pool: list[dict], entity: int | None = None) -> int | None:
        kind = m[0]
        if kind == "budget":
            assert entity is not None
            return owners[entity]["budget"]
        found = rows_of(m[-1], pool)
        if kind == "rows":
            return len(found)
        if kind == "sum":
            return sum(x[m[1]] for x in found)
        if kind == "entities":
            return len({x["entity"] for x in found})
        if kind == "days":
            return len({x["day"] for x in found})
        if kind == "span":
            return _days(min(x["day"] for x in found), max(x["day"] for x in found)) if found else None
        assert kind == "wait" and entity is not None
        return _days(owners[entity]["opened"], min(x["day"] for x in found)) if found else None

    res = spec.result
    if spec.group is None:
        pool = [x for x in visible if not isinstance(r, RelatedRelease) or x["entity"] in owners]
        return measure(res, pool) or 0
    if spec.group == "entity":
        if isinstance(r, RelatedRelease):
            entities = [
                k for k, p in owners.items() if spec.scope.zones is None or p["region"] in spec.scope.zones
            ]
        else:
            entities = sorted({x["entity"] for x in visible})
        own = {k: [x for x in visible if x["entity"] == k] for k in entities}
        kept = []
        for k in entities:
            values = [measure(m, own[k], k) for m, _, _ in spec.keeps]
            if all(
                v is not None and _CMP[op](v, n) for v, (_, op, n) in zip(values, spec.keeps, strict=True)
            ):
                kept.append(k)
        if res[0] in ("rows", "sum"):
            return sum(measure(res, own[k], k) or 0 for k in kept)
        if res[0] == "groups":
            return len(kept)
        if res[0] == "groups_with":
            return sum(1 for k in kept if (measure(("rows", res[1]), own[k], k) or 0) >= 1)
        if res[0] == "budget":
            return sum(owners[k]["budget"] for k in kept)
        assert res[0] == "peak" and spec.measure is not None
        values = [v for k in kept if (v := measure(spec.measure, own[k], k)) is not None]
        if not values:
            return 0
        return max(values) if res[1] == "max" else min(values)
    assert res == ("spread",) and spec.measure is not None
    m = spec.measure
    per: list[int] = []
    if spec.group == "area":
        pool = [x for x in visible if not isinstance(r, RelatedRelease) or x["entity"] in owners]
        for area in event.permitted_areas:
            per.append(measure(m, [x for x in pool if x["area"] == area]) or 0)
    else:
        assert isinstance(r, RelatedRelease)
        for zone in r.permitted_zones:
            members = [k for k, p in owners.items() if p["region"] == zone]
            if m[0] == "budget":
                per.append(sum(owners[k]["budget"] for k in members))
            elif m[0] == "parents":
                per.append(len(members))
            elif m[0] == "entities":
                per.append(sum(1 for k in members if rows_of(m[1], [x for x in visible if x["entity"] == k])))
            else:
                per.append(measure(m, [x for x in visible if x["entity"] in members]) or 0)
    return max(per) - min(per)


def execute(sql: str, r: Release, details: list[dict], parents: list[dict] | None = None) -> int:
    """The number the admitted statement returns over these rows in SQLite."""
    return int(run(_adapt(sql), r, details, parents))  # type: ignore[call-overload]


def run(statement: str, r: Release, details: list[dict], parents: list[dict] | None = None) -> object:
    """The one value a SQLite statement returns over these rows, loaded under the release's own
    table and column names. A reference query written for a question is run this way."""
    with closing(sqlite3.connect(":memory:")) as db:
        _load(db, r, details, parents)
        (value,) = db.execute(statement).fetchone()
        return value


def tables(r: Release, details: list[dict], parents: list[dict] | None = None) -> dict[str, list[dict]]:
    """The rows as `run` loads them, by table: "detail" and, on a release with a parent table,
    "parent", each row a mapping of column name to stored value."""
    event = _event(r)
    with closing(sqlite3.connect(":memory:")) as db:
        _load(db, r, details, parents)
        out = {"detail": _read(db, event.table.split(".")[-1])}
        if isinstance(r, RelatedRelease):
            out["parent"] = _read(db, r.parent_table.split(".")[-1])
        return out


def _read(db: sqlite3.Connection, table: str) -> list[dict]:
    cursor = db.execute(f"SELECT * FROM {table}")
    names = [c[0] for c in cursor.description]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def _load(db: sqlite3.Connection, r: Release, details: list[dict], parents: list[dict] | None) -> None:
    event = _event(r)
    name = event.table.split(".")[-1]
    i, k, d, status, units, cents, note, area, flag = event.fields
    db.execute(
        f"CREATE TABLE {name} ({i} INTEGER PRIMARY KEY, {k} INTEGER, {d} TEXT, {status} TEXT, "
        f"{units} INTEGER, {cents} INTEGER, {note} TEXT, {area} TEXT, {flag} INTEGER)"
    )
    db.executemany(
        f"INSERT INTO {name} VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                n,
                x["entity"],
                x["day"],
                x["status"],
                x["units"],
                x["cents"],
                x.get("note"),
                x["area"],
                int(x["flag"]),
            )
            for n, x in enumerate(details, 1)
        ],
    )
    if isinstance(r, RelatedRelease):
        assert parents is not None
        parent_name = r.parent_table.split(".")[-1]
        pk, opened, budget, region = r.parent_fields
        db.execute(
            f"CREATE TABLE {parent_name} ({pk} INTEGER PRIMARY KEY, {opened} TEXT, {budget} INTEGER, "
            f"{region} TEXT)"
        )
        db.executemany(
            f"INSERT INTO {parent_name} VALUES (?, ?, ?, ?)",
            [(p["entity"], p["opened"], p["budget"], p["region"]) for p in parents],
        )


def _event(r: Release):
    return r.detail if isinstance(r, RelatedRelease) else r


def _match(rows: Rows, x: dict, region: str | None) -> bool:
    if rows.states is not None and x["status"] not in rows.states:
        return False
    if x["status"] in rows.no_states:
        return False
    if rows.flag is not None and bool(x["flag"]) != rows.flag:
        return False
    if rows.areas is not None and x["area"] not in rows.areas:
        return False
    if rows.zones is not None and region not in rows.zones:
        return False
    if rows.weekdays is not None and date.fromisoformat(x["day"]).isoweekday() not in rows.weekdays:
        return False
    if not all(_CMP[op](x["day"], day) for op, day in rows.days):
        return False
    return all(_CMP[op](x[field], n) for field, op, n in rows.bounds)


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _adapt(sql: str) -> str:
    """The statement in SQLite's dialect, changed only as the module text says."""
    tree = sqlglot.parse_one(sql, read="trino")
    # A day difference or a weekday inside another is copied when the outer one is replaced, so
    # the copies are replaced on the next pass, until none is left.
    while any(isinstance(n, (exp.DateDiff, exp.DayOfWeekIso)) for n in tree.walk()):
        _replace_days(tree)
    for node in list(tree.walk()):
        if isinstance(node, exp.Table):
            node.set("catalog", None)
            node.set("db", None)
    for node in list(tree.walk()):
        if isinstance(node, exp.Cast):
            kind = node.to.this
            if kind == exp.DataType.Type.DATE and isinstance(node.this, exp.Literal):
                node.replace(node.this.copy())
            elif kind == exp.DataType.Type.DECIMAL:
                node.replace(node.this.copy())
    sequences = _sequences(tree)
    out = tree.sql(dialect="sqlite")
    for placeholder, written in sequences.items():
        out = out.replace(placeholder, written)
    return out


def _sequences(tree: exp.Expr) -> dict[str, str]:
    """A sequence of days unnested in a FROM, `UNNEST(SEQUENCE(start, stop, INTERVAL 'n' UNIT))
    AS z(column)`, as SQLite's recursive list of the same days, as Trino gives them: no day where
    either end is undefined, an error where the stop comes before the start or the sequence would
    hold more than 10,000 days, and otherwise the start and each next day while it is at most the
    stop. Each is replaced by a placeholder table, written back into the text."""
    found: dict[str, str] = {}
    for node in list(tree.walk()):
        if not isinstance(node, exp.Unnest) or len(node.expressions) != 1:
            continue
        series = node.expressions[0]
        if not isinstance(series, exp.GenerateSeries) or not isinstance(
            series.args.get("step"), exp.Interval
        ):
            continue
        step = series.args["step"]
        count, unit = step.this.name, step.args["unit"].name.lower()
        alias = node.args["alias"]
        column = alias.columns[0].name
        start = series.args["start"].sql(dialect="sqlite")
        stop = series.args["end"].sql(dialect="sqlite")
        following = f"DATE(q.v, '+{count} {unit}')"
        # JSON('') fails: the statement raises where Trino's sequence does.
        backwards = f"(CASE WHEN DATE({start}) > DATE({stop}) THEN JSON('') ELSE 1 END)"
        within = f"(CASE WHEN q.k >= {SEQUENCE_LIMIT} THEN JSON('') ELSE 1 END)"
        further = f"CASE WHEN {following} <= DATE({stop}) THEN {within} ELSE 0 END"
        written = (
            f"(WITH RECURSIVE q(v, k) AS (SELECT DATE({start}), 1 WHERE {start} IS NOT NULL "
            f"AND {stop} IS NOT NULL AND {backwards} UNION ALL SELECT {following}, q.k + 1 FROM q "
            f"WHERE {further}) "
            f"SELECT q.v AS {column} FROM q) AS {alias.name}"
        )
        placeholder = f"zsequence{len(found)}"
        node.replace(exp.Table(this=exp.to_identifier(placeholder)))
        found[placeholder] = written
    return found


def _replace_days(tree: exp.Expr) -> None:
    for node in list(tree.walk()):
        if isinstance(node, exp.DateDiff):
            later, earlier = node.this.copy(), node.expression.copy()
            gap = exp.Sub(this=exp.func("JULIANDAY", later), expression=exp.func("JULIANDAY", earlier))
            node.replace(exp.Cast(this=exp.paren(gap), to=exp.DataType.build("INTEGER")))
        elif isinstance(node, exp.DayOfWeekIso):
            # Sunday is 0 in SQLite and 7 in the statement; every other day has the same number.
            day = node.this.sql(dialect="sqlite")
            weekday = f"((CAST(STRFTIME('%w', {day}) AS INTEGER) + 6) % 7 + 1)"
            node.replace(sqlglot.parse_one(weekday, read="sqlite"))
