"""Independent SQLite reference queries for the print-line questions."""

import sqlite3
from contextlib import closing


def _per_ten_thousand(numerator, denominator):
    if denominator == 0:
        return 0
    return (10_000 * numerator + denominator // 2) // denominator


_QUERIES = {
    "A01": """
        SELECT COALESCE(SUM(sheets), 0)
        FROM (
            SELECT sheets, outcome,
                   ROW_NUMBER() OVER (
                       PARTITION BY run_id ORDER BY printed_on ASC, line_id DESC
                   ) AS position
            FROM print_lines
        )
        WHERE position = 1 AND outcome = 'E'
    """,
    "A02": """
        SELECT COUNT(*)
        FROM (
            SELECT outcome,
                   ROW_NUMBER() OVER (
                       PARTITION BY run_id ORDER BY printed_on DESC, line_id ASC
                   ) AS position
            FROM print_lines
        )
        WHERE position = 1 AND outcome = 'P'
    """,
    "A03": """
        SELECT COALESCE(SUM(cost_cents), 0)
        FROM (
            SELECT cost_cents,
                   ROW_NUMBER() OVER (
                       PARTITION BY run_id ORDER BY printed_on ASC, line_id ASC
                   ) AS position
            FROM print_lines
            WHERE outcome = 'P'
        )
        WHERE position = 1
    """,
    "A04": """
        SELECT COALESCE(SUM(sheets), 0)
        FROM (
            SELECT sheets,
                   ROW_NUMBER() OVER (
                       PARTITION BY run_id ORDER BY printed_on DESC, line_id DESC
                   ) AS position
            FROM print_lines
            WHERE outcome = 'E'
        )
        WHERE position = 1
    """,
    "A05": """
        SELECT COALESCE(SUM(cost_cents), 0)
        FROM (
            SELECT cost_cents, outcome,
                   ROW_NUMBER() OVER (
                       PARTITION BY run_id ORDER BY printed_on DESC, line_id DESC
                   ) AS position
            FROM print_lines
        )
        WHERE position <= 2 AND outcome = 'P'
    """,
    "A06": """
        SELECT COALESCE(SUM(sheets), 0)
        FROM (
            SELECT sheets,
                   COUNT(*) OVER (PARTITION BY run_id) AS run_size,
                   ROW_NUMBER() OVER (
                       PARTITION BY run_id ORDER BY printed_on ASC, line_id ASC
                   ) AS position
            FROM print_lines
        )
        WHERE run_size >= 2 AND position <= 2
    """,
    "A07": """
        SELECT COALESCE(SUM(cost_cents), 0)
        FROM print_lines
        WHERE (run_id, printed_on) IN (
            SELECT run_id, MIN(printed_on) FROM print_lines GROUP BY run_id
        )
    """,
    "A08": """
        SELECT COALESCE(SUM(sheets), 0)
        FROM print_lines
        WHERE outcome = 'E' AND (run_id, printed_on) IN (
            SELECT run_id, MAX(printed_on) FROM print_lines GROUP BY run_id
        )
    """,
    "A09": """
        SELECT COALESCE(SUM(cost_cents), 0)
        FROM print_lines
        WHERE run_id IN (
            SELECT run_id FROM print_lines WHERE outcome = 'P'
            GROUP BY run_id HAVING COUNT(*) >= 2
        )
    """,
    "A10": """
        SELECT COALESCE(SUM(sheets), 0)
        FROM print_lines
        WHERE run_id IN (
            SELECT run_id FROM print_lines WHERE outcome = 'E'
            GROUP BY run_id HAVING COUNT(*) = 1
        )
    """,
    "A11": """
        SELECT COUNT(*)
        FROM print_lines
        WHERE run_id IN (
            SELECT run_id FROM print_lines WHERE outcome = 'V'
            GROUP BY run_id HAVING COUNT(DISTINCT printed_on) >= 2
        )
    """,
    "A12": """
        SELECT COALESCE(SUM(cost_cents), 0)
        FROM print_lines
        WHERE run_id IN (
            SELECT run_id FROM print_lines
            WHERE outcome IN ('P', 'E', 'V')
            GROUP BY run_id, printed_on HAVING COUNT(DISTINCT outcome) = 3
        )
    """,
    "A13": """
        SELECT COUNT(*) FROM print_lines
        WHERE outcome = 'E' AND sheets >= 10 AND cost_cents < 5000
    """,
    "A14": """
        SELECT COALESCE(SUM(cost_cents), 0) FROM print_lines
        WHERE outcome IN ('P', 'V') AND sheets BETWEEN 5 AND 50
    """,
    "A15": """
        SELECT per_ten_thousand(COUNT(CASE WHEN outcome = 'E' THEN 1 END), COUNT(*))
        FROM print_lines WHERE outcome IN ('P', 'E')
    """,
    "A16": """
        SELECT per_ten_thousand(COUNT(CASE WHEN has_void = 1 THEN 1 END), COUNT(*))
        FROM (
            SELECT run_id, MAX(outcome = 'V') AS has_void
            FROM print_lines GROUP BY run_id HAVING MAX(outcome = 'P') = 1
        )
    """,
}


def sqlite_answers(rows) -> dict[str, int]:
    answers = {}
    with closing(sqlite3.connect(":memory:")) as db:
        db.create_function("per_ten_thousand", 2, _per_ten_thousand)
        db.execute("PRAGMA temp_store = MEMORY")
        db.execute("""
            CREATE TABLE print_lines (
                line_id INTEGER PRIMARY KEY,
                run_id INTEGER NOT NULL,
                printed_on TEXT NOT NULL,
                outcome TEXT NOT NULL CHECK (outcome IN ('P', 'E', 'V')),
                sheets INTEGER NOT NULL,
                cost_cents INTEGER NOT NULL
            )
        """)
        db.executemany(
            "INSERT INTO print_lines VALUES (?, ?, ?, ?, ?, ?)",
            (
                (line_id, run_id, day.isoformat(), outcome[0], sheets, cents)
                for line_id, run_id, day, outcome, sheets, cents in rows
            ),
        )
        for question, sql in _QUERIES.items():
            db.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
            (value,) = db.execute(sql).fetchone()
            answers[question] = int(value)
    return answers
