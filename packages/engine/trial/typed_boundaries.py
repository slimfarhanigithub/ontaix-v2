"""Offline compiler stress. Use fresh rows, no saved SQL, model calls or live services."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics import compile_query
from trial.postgres_load import _check
from trial.typed_data import NOTES
from trial.typed_reference import Row, direct, is_flag, sqlite_value
from trial.typed_requests import release
from trial.typed_truth import intended, labels_for


def population(domain: int, index: int) -> list[Row]:
    """Exercise ties, first matching vs first overall, sparse areas and integer precision."""
    rng = Random(831710 + domain * 100 + index)
    data: list[Row] = []
    size = (0, 1, 32, 63, 96)[index % 5]
    ids = rng.sample(range(2**53, 2**53 + 100_000), size)
    for j, serial in enumerate(ids):
        parent = j if size == 32 else rng.randrange(1 + size // 6)
        day = date(2028, 2, 29) + timedelta(days=rng.randrange(1 + index % 4))
        status = str(int(j == 0)) if size == 32 else str(rng.randrange(3))
        area = str(index // 5 % 3) if size == 32 else str(rng.randrange(3))
        note = rng.choice(NOTES)
        flag = is_flag(note, release(domain).definition)
        units = rng.choice([0, 9, 10, 11, 2**31 + j])
        cost = rng.choice([0, 4999, 5000, 5001, 2**53 + j])
        data.append((serial, parent, day, status, units, cost, note, area, flag))
    rng.shuffle(data)
    return data


def check(domain: int, totals: Counter[str]) -> None:
    original = release(domain)
    scoped = original.model_copy(update={"permitted_areas": original.areas[:2]})
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("ATTACH ':memory:' AS ops")
        table = original.table.removeprefix("memory.")
        db.execute(f"CREATE TABLE {table} (" + ",".join(original.fields) + ")")
        for index in range(20):
            rows = population(domain, index)
            db.execute(f"DELETE FROM {table}")
            db.executemany(
                f"INSERT INTO {table} VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    (i, k, d.isoformat(), original.states[int(s)][1], u, c, n, original.areas[int(a)], b)
                    for i, k, d, s, u, c, n, a, b in rows
                ),
            )
            totals["populations"] += 1
            totals["rows"] += len(rows)
            for scope in (original, scoped):
                visible = [r for r in rows if int(r[7]) < len(scope.permitted_areas)]
                for pos, truth in enumerate(labels_for(domain)):
                    if isinstance(truth, str):
                        continue
                    plan = intended(domain, truth)
                    if scope is scoped and truth[3] == "2":
                        try:
                            compile_query(plan, scope)
                        except ValueError as exc:
                            _check(str(exc) == "Unknown area")
                            totals["denied"] += 1
                            continue
                        raise AssertionError((domain, index, pos, "forbidden area"))
                    q = compile_query(plan, scope)
                    stmt = q.sql.replace("memory.ops.", "ops.")
                    db.execute("EXPLAIN QUERY PLAN " + stmt, q.parameters).fetchall()
                    result = db.execute(stmt, q.parameters).fetchall()
                    expected = direct(visible, truth)
                    alternative = sqlite_value(visible, truth)
                    if result != [(expected,)] or expected != alternative:
                        raise AssertionError((domain, index, pos, result, expected, alternative))
                    totals["matched"] += 1
                    if expected is None:
                        totals["empty_rate"] += 1
                    elif abs(expected) > 2**53:
                        totals["large"] += 1


def run() -> dict[str, int]:
    totals: Counter[str] = Counter()
    for d in range(24):
        check(d, totals)
    _check(totals["matched"] + totals["denied"] == 24 * 20 * 25 * 2)
    _check(min(totals[k] for k in ("empty_rate", "large", "denied")) > 0)
    return dict(totals)


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
