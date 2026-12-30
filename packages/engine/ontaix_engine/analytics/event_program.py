"""An opt-in extension of the released event calculation language.

The original compilers and prompts remain independently replayable. Each
program still produces one prepared, scoped statement and never executes it.
"""

from __future__ import annotations

import hashlib
import json
import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.calculation import _check_size, _Pipeline, checked_release
from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.expressions import NUMERIC, Term, require, unpack
from ontaix_engine.analytics.related import RelatedRelease, _Related, checked_related
from ontaix_engine.native.aggregate import single_aggregate

MAX_ROWS = 10_000
MAX_GROUP = 200
MAX_PAIRS = 50_000


def pair_value(rows: list) -> int:
    """NULL means the bounded operation could not answer. Never report a partial count."""
    require(
        isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], (tuple, list)) and len(rows[0]) == 1
    )
    n = rows[0][0]
    require(type(n) is int and 0 <= n <= MAX_PAIRS)
    return n


def _pairs(source: _Pipeline, plan: dict) -> Prepared:
    operation, args = unpack(plan["result"])
    require(
        operation == "shared_days" and len(args) == 1 and type(args[0]) is int and 1 <= args[0] <= MAX_ROWS
    )
    minimum = source.bind(args[0])
    # Cap before collecting IDs, keeping one extra row to distinguish overflow.
    # The window guards are global. Never expand even a single partial group.
    groups = f"""SELECT _day, COUNT(*) AS _rows, ARRAY_AGG(DISTINCT _entity) AS _ids,
        COUNT(DISTINCT _entity) AS _n, COUNT(_entity) AS _nonnull
        FROM (SELECT _day,_area,_entity FROM ({source.sql}) AS _events LIMIT {MAX_ROWS + 1}) AS _sample
        GROUP BY _day,_area"""
    bounded = f"""SELECT _day,_ids,
        SUM(_rows) OVER () <= {MAX_ROWS}
        AND MAX(_n) OVER () <= {MAX_GROUP}
        AND SUM(_n * (_n - 1) / 2) OVER () <= {MAX_PAIRS}
        AND SUM(_nonnull) OVER () = SUM(_rows) OVER ()
        AND COUNT(_day) OVER () = COUNT(*) OVER () AS _ok
        FROM ({groups}) AS _groups"""
    # Subset order is unspecified. Canonicalize both IDs in every pair.
    pairs = f"""SELECT _day, _ok, TRANSFORM(
        COMBINATIONS(IF(_ok,_ids,SLICE(_ids,1,0)),2), p_pair -> ARRAY_SORT(p_pair)) AS _matches
        FROM ({bounded}) AS _bounded"""
    days = f"""SELECT _day, _ok, ARRAY_DISTINCT(FLATTEN(ARRAY_AGG(_matches))) AS _today
        FROM ({pairs}) AS _pairs GROUP BY _day,_ok"""
    summary = f"""SELECT IF(COUNT_IF(NOT _ok) > 0, NULL,
        COALESCE(CARDINALITY(FILTER(MAP_VALUES(ARRAY_HISTOGRAM(FLATTEN(ARRAY_AGG(_today)))),
        p_days -> p_days >= {minimum})),0)) AS _answer FROM ({days}) AS _days"""
    statement = f"SELECT SUM(_answer) FROM ({summary}) AS _summary"
    params: list[str | int] = []

    def bind(match: re.Match[str]) -> str:
        params.append(source.values[int(match[1])])
        return "?"

    sql = re.sub(r":arg(\d+)", bind, statement)
    require(len(params) == len(source.values) == sql.count("?"))
    try:
        tree = sqlglot.parse_one(sql, read="trino")
    except SqlglotError as exc:
        raise ValueError("Invalid pair calculation") from exc
    if not isinstance(tree, exp.Select) or not single_aggregate(tree):
        raise ValueError("Expected one aggregate")
    payload = json.dumps([source.source_material(tree), plan, sql, params], ensure_ascii=True)
    source.notes.append(
        f"Count unordered pairs of different {source.release.entity} IDs sharing a "
        f"location on at least {args[0]} distinct dates. A pair counts at most once per date. "
        "No answer if the pair calculation exceeds its limits."
    )
    return Prepared(sql, tuple(params), hashlib.sha256(payload.encode()).hexdigest(), " ".join(source.notes))


class _Events(_Pipeline):
    def window(self, spec: object, partition: str, keys: list[str]) -> Term:
        op, args = unpack(spec)
        if op == "at_event":
            require(len(args) == 3 and args[0] in ("first", "last"))
            require(self.identity == {"id"})
            self.field("day")
            self.field("id")
            pred = self.expr(args[1]).expect("bool")
            value = self.field(args[2])
            require(value.kind != "run")
            fn = "MIN_BY" if args[0] == "first" else "MAX_BY"
            # NULL ordering keys exclude non-matches, not null return values.
            return Term(
                f"{fn}({value.sql}, IF({pred.sql}, ROW(_day, _id))) OVER ({partition})",
                value.kind,
                f"{value.label} of the {args[0]} event by day and ID where {pred.label}",
            )
        if op in ("lag", "lead") and "id" not in self.fields:
            # At raw grain ties always need the event ID. After grouping,
            # day alone is sufficient only if it completes the group key.
            require("day" in self.identity and "day" not in keys and self.identity <= set(keys) | {"day"})
            require(len(args) == 2 and type(args[1]) is int and 1 <= args[1] <= 365)
            value = self.expr(args[0])
            return Term(
                f"{op.upper()}({value.sql}, {args[1]}) OVER ({partition} ORDER BY _day ASC)",
                value.kind,
                f"{op} {value.label} by {args[1]} active dates",
            )
        return super().window(spec, partition, keys)

    def row_by(self, args: list, partition: str, keys: list[str]) -> Term:
        if not any(isinstance(p, list) and p and p[0] in ("area", "region") for p in args):
            return super().row_by(args, partition, keys)
        require(1 <= len(args) <= 6)
        used = set(keys)
        order, labels = [], []
        for pair in args:
            require(isinstance(pair, list) and len(pair) == 2)
            name, direction = pair
            col = self.field(name)
            if name in ("area", "region"):
                col.expect("place", "zone")
            else:
                col.expect(*NUMERIC, "date", "id", "entity")
            require(name not in used and direction in ("asc", "desc"))
            used.add(name)
            order.append(f"{col.sql} {direction.upper()} NULLS LAST")
            labels.append(f"{col.label} {direction}")
        require(self.identity <= used)
        clause = f"{partition} ORDER BY {', '.join(order)}".strip()
        return Term(f"ROW_NUMBER() OVER ({clause})", "count", "position by " + ", ".join(labels))


class _LinkedEvents(_Related, _Events):
    def __init__(self, r: RelatedRelease, top: list | None):
        super().__init__(r)
        self.top = top

    def attach(self, grain: str, summary: dict) -> None:
        super().attach(grain, summary)
        if self.top is None:
            return
        require(grain == "detail" and len(self.top) == 4)
        grouping, when, tie, n = self.top
        require(grouping in ("region", "all") and when in ("asc", "desc") and tie in ("asc", "desc"))
        require(type(n) is int and 1 <= n <= 10000)
        # Reuse the exact authorized parent subquery constructed by the
        # original compiler. Wrap it before attaching any visible detail.
        # Fail closed if its trusted template ever changes.
        columns, sep, both = self.sql.partition(" FROM (")
        parent, join, detail = both.partition(") AS p INNER JOIN (")
        require(
            bool(
                sep
                and join
                and parent.startswith("SELECT ")
                and detail.endswith(") AS d ON p._entity = d._entity")
            )
        )
        by = "PARTITION BY _region " if grouping == "region" else ""
        order = f"{by}ORDER BY _opened {when.upper()}, _entity {tie.upper()}"
        ranked = (
            f"SELECT _entity,_opened,_region,ROW_NUMBER() OVER ({order}) AS _rank FROM ({parent}) AS _parents"
        )
        selected = f"SELECT _entity,_opened,_region FROM ({ranked}) AS _ranked WHERE _rank <= {self.bind(n)}"
        self.sql = columns + sep + selected + join + detail
        self.notes.insert(
            0,
            f"Keep the first {n} permitted parents ({grouping}), opening date {when}, "
            f"ID {tie}. Rank even parents without detail.",
        )

    def result(self, plan: dict) -> Prepared:
        return super().result(plan if self.top is None else dict(plan, parent_top=self.top))


def compile_program(plan: dict, release: EventRelease | RelatedRelease) -> Prepared:
    _check_size(plan)
    require(isinstance(plan, dict) and "result" in plan)
    operation, _ = unpack(plan["result"])
    if operation == "shared_days":
        allowed = {"steps", "result"}
        pipeline: _Pipeline
        if isinstance(release, RelatedRelease):
            allowed.add("grain")
            require(plan.get("grain") == "detail")
            rel = _Related(checked_related(release))
            rel.attach("detail", {})
            pipeline = rel
        else:
            pipeline = _Pipeline(checked_release(release))
        require(set(plan) <= allowed)
        steps = plan.get("steps", [])
        require(isinstance(steps, list) and len(steps) <= 6)
        for i, step in enumerate(steps):
            require(unpack(step)[0] == "filter")
            pipeline.step(step, i)
        return _pairs(pipeline, plan)
    if isinstance(release, RelatedRelease):
        top = plan.get("parent_top")
        require("parent_top" not in plan or isinstance(top, list))
        body = {k: v for k, v in plan.items() if k != "parent_top"}
        return _LinkedEvents(checked_related(release), top).build(body)
    require(set(plan) <= {"steps", "result"})
    steps = plan.get("steps", [])
    require(isinstance(steps, list) and len(steps) <= 6)
    events = _Events(checked_release(release))
    for i, step in enumerate(steps):
        events.step(step, i)
    return events.result(plan)
