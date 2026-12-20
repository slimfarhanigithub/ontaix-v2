"""Compile a release-relative selection without model access or database access."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.contracts import EventRelease, Selection


@dataclass(frozen=True)
class Prepared:
    sql: str
    parameters: tuple[str | int, ...]
    fingerprint: str
    explanation: str


def compile_query(selection: Selection, release: EventRelease) -> Prepared:
    # Validate again at the trust boundary, including objects supplied by internal adapters.
    s = Selection.model_validate(selection.model_dump())
    r = EventRelease.model_validate(release.model_dump())
    s.authorize(r)
    values: list[str | int] = []

    def bind(v: str | int) -> str:
        values.append(v)
        return f":arg{len(values) - 1}"

    i, k, d, status, units, cents, _, area, flag = r.fields

    # Reserved local aliases always start with an underscore. Physical names cannot.
    def condition(v: str) -> str:
        if v == "any":
            return "TRUE"
        if v == "flag":
            return flag
        if v == "unflagged":
            return "NOT " + flag
        return f"{status} = {bind(v)}"

    scope = f"{area} IN (" + ", ".join(bind(a) for a in r.permitted_areas) + ")"
    if s.area != "all":
        scope += f" AND {area} = {bind(s.area)}"
    match = condition(s.condition)
    if s.filter_first:
        scope += f" AND {match}"
        match = "TRUE"
    columns = ", ".join([i, k, d, units, cents])
    marker = f"CASE WHEN {match} THEN 1 ELSE 0 END AS _hit"
    if s.other:
        marker += f", CASE WHEN {condition(s.other)} THEN 1 ELSE 0 END AS _second"
    base = f"SELECT {columns}, {marker} FROM {r.table} WHERE {scope}"
    measure = {
        "events": "COUNT(*)",
        "entities": f"COUNT(DISTINCT {k})",
        "units": f"COALESCE(SUM({units}), 0)",
        "cents": f"COALESCE(SUM({cents}), 0)",
    }[s.measure]
    window = f"PARTITION BY {k}"
    source = base
    keep = "_hit = 1"
    if s.mode in {"first", "last"}:
        order = "ASC" if s.mode == "first" else "DESC"
        rank = f"ROW_NUMBER() OVER ({window} ORDER BY {d} {order}, {i} {order})"
        source = f"SELECT *, {rank} AS _ordinal FROM ({base}) AS _events"
        keep += " AND _ordinal = 1"
    elif s.mode in {"first_day", "last_day"}:
        extreme = "MIN" if s.mode == "first_day" else "MAX"
        source = f"SELECT *, {extreme}({d}) OVER ({window}) AS _boundary FROM ({base}) AS _events"
        keep += f" AND {d} = _boundary"
    elif s.mode == "groups":
        if s.qualify == "two_days":
            metrics = (
                f"MIN(CASE WHEN _hit = 1 THEN {d} END) OVER ({window}) AS _low,"
                f" MAX(CASE WHEN _hit = 1 THEN {d} END) OVER ({window}) AS _high"
            )
            keep = "_low <> _high"
        elif s.qualify in {"same_day", "both"}:
            part = window + (f", {d}" if s.qualify == "same_day" else "")
            base = (
                f"SELECT *, MAX(_hit) OVER ({part}) AS _a, MAX(_second) OVER ({part}) AS _b "
                f"FROM ({base}) AS _marked"
            )
            metrics = f"MAX(_a * _b) OVER ({window}) AS _qualifies"
            keep = "_qualifies = 1"
        else:
            func = "MIN" if s.qualify == "all" else "SUM"
            metrics = f"{func}(_hit) OVER ({window}) AS _matches"
            keep = "_matches >= 2" if s.qualify == "twice" else "_matches = 1"
        source = f"SELECT *, {metrics} FROM ({base}) AS _events"
    elif s.mode == "rate":
        if s.measure == "entities":
            source = f"SELECT {k}, MAX(_hit) AS _hit FROM ({base}) AS _events GROUP BY {k}"
        assert s.scale is not None
        # Exact nonnegative integer round-half-up. Zero denominator yields NULL.
        measure = f"(SUM(_hit) * {bind(s.scale)} + COUNT(*) / 2) / NULLIF(COUNT(*), 0)"
        keep = "TRUE"
    else:
        if s.min_units is not None:
            keep += f" AND {units} >= {bind(s.min_units)}"
        if s.below_cents is not None:
            keep += f" AND {cents} < {bind(s.below_cents)}"
    tree = sqlglot.parse_one(f"SELECT {measure} FROM ({source}) AS _result WHERE {keep}", read="trino")
    if not isinstance(tree, exp.Select) or len(list(tree.find_all(exp.Table))) != 1:
        raise ValueError("Invalid compiled tree")
    params: list[str | int] = []

    def positional(match: re.Match[str]) -> str:
        params.append(values[int(match[1])])
        return "?"

    sql = re.sub(r":arg(\d+)", positional, tree.sql(dialect="trino"))
    if len(params) != len(values) or sql.count("?") != len(params):
        raise ValueError("Binding mismatch")
    digest = hashlib.sha256(
        (r.model_dump_json() + "\n" + s.model_dump_json() + "\n" + sql).encode()
    ).hexdigest()
    explanation = explain(s, r)
    return Prepared(sql, tuple(params), digest, explanation)


def explain(s: Selection, r: EventRelease) -> str:
    tests = {code: name for name, code in r.states}
    tests.update(any="any status", flag=r.flag, unflagged="without " + r.flag)
    label = tests[s.condition]
    scope = "within the permitted areas" if s.area == "all" else f"in {s.area}"
    if s.mode == "rate":
        if s.measure == "entities":
            rate = f"share of distinct {r.entity} IDs with at least one {r.item} matching {label}"
        else:
            rate = f"share of {r.item} records matching {label}"
        return f"Calculate the {rate} {scope} per {s.scale}, rounded half up."
    measure = {
        "entities": f"Count distinct {r.entity} IDs",
        "events": "Count events",
        "units": "Sum units",
        "cents": "Sum cents",
    }[s.measure]
    words = [f"{measure} for {r.item} records {scope}"]
    if s.mode == "groups":
        if s.other:
            rule = f"both {label} and {tests[s.other]}"
            if s.qualify == "same_day":
                rule += " on the same day"
        else:
            rule = {
                "once": f"exactly one match for {label}",
                "twice": f"at least two matches for {label}",
                "two_days": f"matches for {label} on at least two distinct days",
                "all": f"every event matching {label}",
            }[s.qualify]
        words.append(f"keep all rows of each {r.entity} with {rule}")
    else:
        if s.filter_first:
            words.append(f"filter to {label} first")
        if s.mode != "rows":
            tie = "all same-day ties"
            if s.mode in {"first", "last"}:
                extreme = "lowest" if s.mode == "first" else "highest"
                tie = f"break ties by {extreme} {r.item} ID"
            words.append(f"{s.mode.replace('_', ' ')} per {r.entity} ({tie})")
        if not s.filter_first:
            words.append(f"retain {label}")
        if s.min_units is not None:
            words.append(f"at least {s.min_units} units")
        if s.below_cents is not None:
            words.append(f"below {s.below_cents} cents")
    return ", ".join(words) + "."
