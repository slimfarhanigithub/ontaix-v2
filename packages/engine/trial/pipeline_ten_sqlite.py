"""SQLite reference answers to the twelve numeric questions of the sixth multistage study.

Each call loads the visible rows into one in-memory SQLite database and answers the question with
one SQL statement. All arithmetic is on integers; days are ISO strings compared as text, and day
windows are built with the SQLite ``date`` function, so no floating point takes part.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing

_DETAIL_TABLE = (
    "CREATE TABLE d (id INTEGER, entity INTEGER, day TEXT, code TEXT, qty INTEGER, cents INTEGER, "
    "note TEXT, place TEXT, cond INTEGER)"
)
_PARENT_TABLE = "CREATE TABLE p (stay_id INTEGER, stay_day TEXT, prepaid INTEGER, suburb TEXT)"

_QUERIES: dict[tuple[int, int], str] = {
    # Underbaked bakes at Barley or Millet with at least 10 loaves: sum of flour cents floored to euros.
    (60, 0): """
        SELECT COALESCE(SUM(cents / 100 - CASE WHEN cents % 100 < 0 THEN 1 ELSE 0 END), 0)
        FROM d
        WHERE code = 'U' AND place IN ('Barley', 'Millet') AND qty >= 10
    """,
    # Ovens at both Millet and Spelt whose smallest Millet loaf count exceeds their largest Spelt one.
    (60, 1): """
        SELECT COUNT(*)
        FROM (
            SELECT
                MIN(CASE WHEN place = 'Millet' THEN qty END) AS millet_min,
                MAX(CASE WHEN place = 'Spelt' THEN qty END) AS spelt_max
            FROM d
            GROUP BY entity
        )
        WHERE millet_min IS NOT NULL AND spelt_max IS NOT NULL AND millet_min > spelt_max
    """,
    # Discarded bakes with a Scorched bake of the same oven one to three days earlier.
    (60, 2): """
        SELECT COUNT(*)
        FROM d AS r
        WHERE r.code = 'D'
          AND EXISTS (
              SELECT 1 FROM d AS s
              WHERE s.entity = r.entity
                AND s.code = 'S'
                AND s.day >= date(r.day, '-3 days')
                AND s.day <= date(r.day, '-1 day')
          )
    """,
    # Loaves of Underbaked bakes outside Barley on the days Barley had a Scorched bake.
    (60, 3): """
        SELECT COALESCE(SUM(qty), 0)
        FROM d
        WHERE place IN ('Spelt', 'Millet', 'Emmer')
          AND code = 'U'
          AND day IN (SELECT day FROM d WHERE place = 'Barley' AND code = 'S')
    """,
    # Walked or Groomed visits at Birch or Hazel whose charge is at least a quarter of the prepaid amount.
    (61, 0): """
        SELECT COALESCE(SUM(d.cents), 0)
        FROM d JOIN p ON p.stay_id = d.entity
        WHERE d.code IN ('W', 'G')
          AND d.place IN ('Birch', 'Hazel')
          AND 4 * d.cents >= p.prepaid
    """,
    # Sum over the four suburbs of the largest of the three kennel totals of Walked minutes.
    (61, 1): """
        WITH
            s(suburb) AS (VALUES ('Ashgrove'), ('Kingsmead'), ('Redhill'), ('Thornbury')),
            k(kennel) AS (VALUES ('Birch'), ('Hazel'), ('Rowan')),
            cell AS (
                SELECT
                    s.suburb,
                    COALESCE((
                        SELECT SUM(d.qty)
                        FROM d JOIN p ON p.stay_id = d.entity
                        WHERE d.code = 'W' AND d.place = k.kennel AND p.suburb = s.suburb
                    ), 0) AS total
                FROM s CROSS JOIN k
            ),
            best AS (SELECT suburb, MAX(total) AS top FROM cell GROUP BY suburb)
        SELECT COALESCE(SUM(top), 0) FROM best
    """,
    # Stays whose visits fall in at least three distinct calendar months.
    (61, 2): """
        SELECT COUNT(*)
        FROM (
            SELECT entity
            FROM d
            GROUP BY entity
            HAVING COUNT(DISTINCT substr(day, 1, 7)) >= 3
        )
    """,
    # Stays whose first visit is at Rowan and that have another visit outside Rowan.
    (61, 3): """
        WITH first_visit AS (
            SELECT entity, place
            FROM (
                SELECT entity, place, ROW_NUMBER() OVER (PARTITION BY entity ORDER BY day, id) AS rn
                FROM d
            )
            WHERE rn = 1
        )
        SELECT COUNT(*)
        FROM first_visit AS f
        WHERE f.place = 'Rowan'
          AND EXISTS (SELECT 1 FROM d WHERE d.entity = f.entity AND d.place <> 'Rowan')
    """,
    # Panes of unflagged Cleaned rounds in Tannery or Chapel, each round capped at 60.
    (62, 0): """
        SELECT COALESCE(SUM(min(qty, 60)), 0)
        FROM d
        WHERE code = 'C' AND place IN ('Tannery', 'Chapel') AND cond = 0
    """,
    # Pairs of districts where strictly more Cleaned rounds go with a strictly higher Cleaned charge.
    (62, 1): """
        WITH
            dist(name) AS (
                VALUES ('Tannery'), ('Chapel'), ('Market'), ('Foundry'), ('Mill')
            ),
            stat AS (
                SELECT
                    dist.name,
                    (SELECT COUNT(*) FROM d WHERE d.code = 'C' AND d.place = dist.name) AS n,
                    (SELECT COALESCE(SUM(d.cents), 0) FROM d WHERE d.code = 'C' AND d.place = dist.name)
                        AS s
                FROM dist
            )
        SELECT COUNT(*)
        FROM stat AS a JOIN stat AS b ON a.name < b.name
        WHERE a.n <> b.n AND a.s <> b.s AND (a.n > b.n) = (a.s > b.s)
    """,
    # Cleaned rounds with a Rained off round of the same building one to seven days earlier.
    (62, 2): """
        SELECT COUNT(*)
        FROM d AS c
        WHERE c.code = 'C'
          AND EXISTS (
              SELECT 1 FROM d AS r
              WHERE r.entity = c.entity
                AND r.code = 'R'
                AND r.day >= date(c.day, '-7 days')
                AND r.day <= date(c.day, '-1 day')
          )
    """,
    # Panes of later Cleaned rounds of the buildings Rained off on the day with the most Rained off rounds.
    (62, 3): """
        WITH top_day AS (
            SELECT day
            FROM d
            WHERE code = 'R'
            GROUP BY day
            ORDER BY COUNT(*) DESC, day ASC
            LIMIT 1
        )
        SELECT COALESCE(SUM(qty), 0)
        FROM d
        WHERE code = 'C'
          AND day > (SELECT day FROM top_day)
          AND entity IN (SELECT entity FROM d WHERE code = 'R' AND day = (SELECT day FROM top_day))
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the answer to question ``index`` of business ``domain`` on the visible rows."""
    query = _QUERIES.get((domain, index))
    if query is None:
        raise ValueError(f"unknown question: domain {domain!r}, index {index!r}")
    if domain == 61:
        parents, details = visible
    else:
        parents, details = [], visible[0]
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute(_DETAIL_TABLE)
        connection.execute(_PARENT_TABLE)
        connection.executemany(
            "INSERT INTO d VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [_detail(r) for r in details]
        )
        connection.executemany("INSERT INTO p VALUES (?, ?, ?, ?)", [tuple(r) for r in parents])
        (value,) = connection.execute(query).fetchone()
    if type(value) is not int:
        raise ValueError(f"non-integer result {value!r} for domain {domain}, index {index}")
    return value


def _detail(row: tuple) -> tuple:
    """Return a detail row with its condition stored as the integer 0 or 1."""
    return (*row[:8], 1 if row[8] else 0)
