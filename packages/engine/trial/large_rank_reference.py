"""Independent SQLite oracle for typed area rates on already visible release rows."""

import sqlite3
from contextlib import closing
from typing import Any, cast

_TERM = {"count": "1", "quantity": "units", "cents": "cents"}
_FLAG = {"any": None, "set": 1, "clear": 0}


class _Total:
    """Keep SQL inputs integral and pass unbounded sums back to SQLite as text."""

    def __init__(self) -> None:
        self.total = 0

    def step(self, value: int) -> None:
        self.total += value

    def finalize(self) -> str:
        return str(self.total)


def _compare(left: str, right: str) -> int:
    ln, ld = map(int, left.split("/"))
    rn, rd = map(int, right.split("/"))
    a, b = ln * rd, rn * ld
    return (a > b) - (a < b)


def expected(plan: dict, rows: tuple) -> int:
    """Choose one eligible area, then report independently across its visible details."""
    if plan.get("kind") != "area_rate":
        raise ValueError("Expected an area_rate plan")
    if plan["score_codes"] and not set(plan["numerator_codes"]) <= set(plan["score_codes"]):
        raise ValueError("Numerator codes must narrow the score filter")
    if plan["denominator"] not in ("quantity", "count"):
        raise ValueError("Unsupported denominator")
    best = {"max": "DESC", "min": "ASC"}[plan["best"]]
    tie = {"first": "ASC", "last": "DESC"}[plan["tie"]]
    # Status codes are single uppercase letters in these releases.
    params = {
        "score": "".join(plan["score_codes"]),
        "subset": "".join(plan["numerator_codes"]),
        "report": "".join(plan["value_codes"]),
        "score_flag": _FLAG[plan["score_flag"]],
        "value_flag": _FLAG[plan["value_flag"]],
    }
    # Nonnegative quantities and counts make '0' the only ineligible total.
    # No numeric affinity or division is applied to either aggregate.
    query = f"""
        WITH totals AS (
            SELECT area,
                   exact_total(CASE WHEN :subset = '' OR instr(:subset, code)
                                    THEN {_TERM[plan["numerator"]]} ELSE 0 END) AS n,
                   exact_total({_TERM[plan["denominator"]]}) AS d
              FROM details
             WHERE (:score = '' OR instr(:score, code))
               AND (:score_flag IS NULL OR marked = :score_flag)
             GROUP BY area
        ), winner AS (
            SELECT area FROM totals WHERE d <> '0'
             ORDER BY (n || '/' || d) COLLATE rational {best}, area COLLATE BINARY {tie}
             LIMIT 1
        )
        SELECT exact_total({_TERM[plan["value"]]})
          FROM details JOIN winner USING (area)
         WHERE (:report = '' OR instr(:report, code))
           AND (:value_flag IS NULL OR marked = :value_flag)
    """
    with closing(sqlite3.connect(":memory:")) as db:
        # sqlite3 accepts text aggregate results. Its local stub assumes int.
        db.create_aggregate("exact_total", 1, cast(Any, _Total))
        db.create_collation("rational", _compare)
        db.execute(
            "CREATE TABLE details (code TEXT, units INTEGER, cents INTEGER, area TEXT, marked INTEGER)"
        )
        db.executemany(
            "INSERT INTO details VALUES (?, ?, ?, ?, ?)",
            ((r[3], r[4], r[5], r[7], r[8]) for r in rows[-1]),
        )
        (value,) = db.execute(query, params).fetchone()
        return 0 if value is None else int(value)
