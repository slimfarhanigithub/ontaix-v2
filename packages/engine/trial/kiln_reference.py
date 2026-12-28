"""Two independent integer references and checks for coincidental matches."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from contextlib import closing

from trial.kiln_data import SEEDS, Firing, rows
from trial.kiln_holdout import AUTHOR, QUESTIONS, RULES, verified
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact


def terms() -> dict[str, str]:
    questions = json.loads(verified("questions.json", QUESTIONS))
    rules = json.loads(verified("rules.json", RULES))
    packet = []
    for (key, question), (other, rule) in zip(questions, rules, strict=True):
        _check(key == other)
        packet.append([key, question, rule])
    _check(_sha(compact(packet)) == AUTHOR)
    return {key: rule for key, rule in rules if key.startswith("U")}


def sqlite_answers(rows: list[Firing]) -> dict[str, int]:
    sql = """
        WITH ranked AS (
            SELECT *,
                ROW_NUMBER() OVER (k ORDER BY day DESC, id DESC) AS last_hi,
                ROW_NUMBER() OVER (k ORDER BY day, id) AS first_lo,
                ROW_NUMBER() OVER (k ORDER BY day, id DESC) AS first_hi,
                ROW_NUMBER() OVER (k ORDER BY day DESC, id) AS last_lo,
                ROW_NUMBER() OVER (ko ORDER BY day DESC, id DESC) AS last_outcome,
                ROW_NUMBER() OVER (ko ORDER BY day, id) AS first_outcome,
                MAX(day) OVER k AS last_day,
                MIN(day) OVER k AS first_day,
                MIN(outcome) OVER k AS min_outcome,
                MAX(outcome) OVER k AS max_outcome,
                COUNT(*) FILTER (WHERE outcome = 'P') OVER k AS passes
            FROM firings
            WINDOW k AS (PARTITION BY kiln),
                   ko AS (PARTITION BY kiln, outcome)
        )
        SELECT
            COUNT(*) FILTER (WHERE last_hi = 1 AND outcome = 'C') AS A01,
            COALESCE(SUM(pieces) FILTER (WHERE first_lo = 1 AND outcome = 'P'), 0) AS A02,
            COALESCE(SUM(cents) FILTER (WHERE first_hi = 1 AND outcome = 'R'), 0) AS A03,
            COALESCE(SUM(pieces) FILTER (WHERE last_lo = 1 AND outcome = 'C'), 0) AS A04,
            COALESCE(SUM(cents) FILTER (WHERE last_outcome = 1 AND outcome = 'P'), 0) AS A05,
            COALESCE(SUM(pieces) FILTER (WHERE first_outcome = 1 AND outcome = 'C'), 0) AS A06,
            COALESCE(SUM(pieces) FILTER (WHERE last_hi <= 2), 0) AS A07,
            COUNT(*) FILTER (WHERE first_lo <= 2 AND outcome = 'R') AS A08,
            COUNT(*) FILTER (WHERE day = last_day) AS A09,
            COALESCE(SUM(cents) FILTER (WHERE day = first_day), 0) AS A10,
            COUNT(*) FILTER (WHERE outcome = 'P' AND pieces >= 10) AS A11,
            COALESCE(SUM(cents) FILTER (WHERE outcome IN ('C', 'R')), 0) AS A12,
            COUNT(*) FILTER (WHERE first_lo = 1 AND min_outcome <> max_outcome) AS A13,
            COALESCE(SUM(pieces) FILTER (WHERE passes >= 2), 0) AS A14
        FROM ranked
    """
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("""
            CREATE TABLE firings (
                id INTEGER PRIMARY KEY, kiln INTEGER, day TEXT,
                outcome TEXT, pieces INTEGER, cents INTEGER
            )
        """)
        db.executemany(
            "INSERT INTO firings VALUES (?, ?, ?, ?, ?, ?)",
            ((i, k, d.isoformat(), o, p, c) for i, k, d, o, p, c in rows),
        )
        db.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
        return dict(db.execute(sql).fetchone())


def python_answers(data: list[Firing], *, collapse: bool = False) -> dict[str, int]:
    groups: dict[int, list[Firing]] = defaultdict(list)
    for r in data:
        groups[r[1]].append(r)
    totals = {f"A{i:02}": 0 for i in range(1, 15)}
    for group in groups.values():
        ordered = sorted(group, key=lambda r: (r[2], r[0]))
        first, last = ordered[0], ordered[-1]
        early = [r for r in ordered if r[2] == first[2]]
        late = [r for r in ordered if r[2] == last[2]]
        passed = [r for r in ordered if r[3] == "P"]
        cracked = [r for r in ordered if r[3] == "C"]
        totals["A01"] += last[3] == "C"
        totals["A02"] += first[4] if first[3] == "P" else 0
        totals["A03"] += early[-1][5] if early[-1][3] == "R" else 0
        totals["A04"] += late[0][4] if late[0][3] == "C" else 0
        totals["A05"] += passed[-1][5] if passed else 0
        totals["A06"] += cracked[0][4] if cracked else 0
        limit = 1 if collapse else 2
        totals["A07"] += sum(r[4] for r in ordered[-limit:])
        totals["A08"] += sum(r[3] == "R" for r in ordered[:limit])
        totals["A09"] += 1 if collapse else len(late)
        totals["A10"] += first[5] if collapse else sum(r[5] for r in early)
        totals["A11"] += sum(r[4] >= 10 for r in passed)
        totals["A12"] += sum(r[5] for r in ordered if r[3] != "P")
        totals["A13"] += len({r[3] for r in group}) >= 2
        if len(passed) >= 2:
            totals["A14"] += sum(r[4] for r in group)
    return totals


def reference() -> dict[str, list[int]]:
    answers: dict[str, list[int]] = defaultdict(list)
    for seed in SEEDS:
        data = rows(seed)
        expected = sqlite_answers(data)
        _check(expected == python_answers(data))
        for key, v in expected.items():
            _check(type(v) is int)
            answers[key].append(v)
    return dict(answers)


def coincidences() -> dict[str, list[tuple[int, str]]]:
    same: dict[str, list[tuple[int, str]]] = {"id": [], "collapse": []}
    for seed in SEEDS:
        data = rows(seed)
        true = sqlite_answers(data)
        swapped = python_answers([(-i, k, d, o, p, c) for i, k, d, o, p, c in data])
        collapsed = python_answers(data, collapse=True)
        for key, v in true.items():
            if key <= "A08" and swapped[key] == v:
                same["id"].append((seed, key))
            if "A07" <= key <= "A10" and collapsed[key] == v:
                same["collapse"].append((seed, key))
    return same
