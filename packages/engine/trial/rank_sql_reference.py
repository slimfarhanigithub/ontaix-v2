"""Independent SQLite reference for ranking already-visible rows."""

import sqlite3
from contextlib import closing

_SCHEMA = """
PRAGMA temp_store = MEMORY;
CREATE TABLE detail (
    entity INTEGER, code TEXT, quantity INTEGER, cents INTEGER,
    area TEXT COLLATE BINARY, verified INTEGER
);
CREATE TABLE parent (id INTEGER PRIMARY KEY, cents INTEGER);
CREATE TABLE codes (role TEXT, code TEXT, PRIMARY KEY (role, code));
"""

_SCORING = """
CREATE TEMP TABLE scoring AS
SELECT * FROM detail
WHERE (:flag IS NULL OR verified = :flag)
  AND (NOT EXISTS (SELECT 1 FROM codes WHERE role = 'score')
       OR code IN (SELECT code FROM codes WHERE role = 'score'))
"""

_AREA_RATE = """
WITH totals AS (
    SELECT area,
           SUM(CASE WHEN NOT EXISTS (SELECT 1 FROM codes WHERE role = 'numerator')
                      OR code IN (SELECT code FROM codes WHERE role = 'numerator')
                    THEN CASE :numerator WHEN 'quantity' THEN quantity
                                         WHEN 'cents' THEN cents ELSE 1 END
                    ELSE 0 END) AS n,
           SUM(CASE :denominator WHEN 'quantity' THEN quantity ELSE 1 END) AS d
    FROM scoring
    GROUP BY area
), eligible AS (
    SELECT * FROM totals WHERE d > 0
), winner AS (
    SELECT a.area
    FROM eligible AS a
    WHERE NOT EXISTS (
        SELECT 1 FROM eligible AS b
        WHERE compare_rates(b.n, b.d, a.n, a.d) = :direction
    )
    ORDER BY CASE WHEN :tie = 'first' THEN a.area END ASC, a.area DESC
    LIMIT 1
)
SELECT COALESCE(SUM(CASE :value WHEN 'quantity' THEN quantity
                                WHEN 'cents' THEN cents ELSE 1 END), 0)
FROM detail JOIN winner USING (area)
WHERE (:value_flag IS NULL OR verified = :value_flag)
  AND (NOT EXISTS (SELECT 1 FROM codes WHERE role = 'value')
       OR code IN (SELECT code FROM codes WHERE role = 'value'))
"""

_PARENT_WINNERS = """
WITH scores AS (
    SELECT s.area, s.entity,
           SUM(CASE :score WHEN 'quantity' THEN s.quantity
                           WHEN 'cents' THEN s.cents ELSE 1 END) AS total
    FROM scoring AS s JOIN parent AS p ON p.id = s.entity
    GROUP BY s.area, s.entity
), targets AS (
    SELECT area, CASE :direction WHEN 1 THEN MAX(total) ELSE MIN(total) END AS total
    FROM scores
    GROUP BY area
)
SELECT COALESCE(SUM(CASE :value WHEN 'parent_cents' THEN cents ELSE 1 END), 0)
FROM parent
WHERE id IN (SELECT entity FROM scores JOIN targets USING (area, total))
"""


def _compare_rates(an, ad, bn, bd):
    # SQLite would promote overflowing 64-bit products to floating point.
    left, right = an * bd, bn * ad
    return (left > right) - (left < right)


def expected(spec: dict, rows: tuple) -> int:
    """Evaluate an area rate or tied parent winners using a fresh memory database."""
    kind = spec["kind"]
    if kind not in ("area_rate", "parent_winners"):
        raise ValueError(f"Unknown ranking kind {kind!r}")
    if len(rows) not in (1, 2) or (kind == "parent_winners" and len(rows) != 2):
        raise ValueError("Expected (details,) or (parents, details) with parents for parent_winners")

    flags = {"any": None, "set": 1, "clear": 0}
    params = {"direction": {"max": 1, "min": -1}[spec["best"]], "value": spec["value"]}
    metrics = ("count", "quantity", "cents")
    if kind == "area_rate":
        if (
            spec["numerator"] not in metrics
            or spec["value"] not in metrics
            or spec["denominator"] not in ("count", "quantity")
            or spec["tie"] not in ("first", "last")
        ):
            raise ValueError("Invalid area rate metric or tie order")
        params.update(
            numerator=spec["numerator"],
            denominator=spec["denominator"],
            tie=spec["tie"],
            value_flag=flags[spec["value_flag"]],
        )
        roles = ("score", "numerator", "value")
        query = _AREA_RATE
    else:
        if spec["score"] not in metrics or spec["value"] not in ("count", "parent_cents"):
            raise ValueError("Invalid parent ranking metric")
        params["score"] = spec["score"]
        roles = ("score",)
        query = _PARENT_WINNERS

    with closing(sqlite3.connect(":memory:")) as db:
        db.create_function("compare_rates", 4, _compare_rates, deterministic=True)
        db.executescript(_SCHEMA)
        db.executemany(
            "INSERT INTO detail VALUES (?, ?, ?, ?, ?, ?)",
            (
                (entity, code, qty, cents, area, verified)
                for _, entity, _, code, qty, cents, _, area, verified in rows[-1]
            ),
        )
        if kind == "parent_winners":
            db.executemany("INSERT INTO parent VALUES (?, ?)", ((pid, cents) for pid, _, cents, _ in rows[0]))
        db.executemany(
            "INSERT OR IGNORE INTO codes VALUES (?, ?)",
            ((role, code) for role in roles for code in spec[role + "_codes"]),
        )
        db.execute(_SCORING, {"flag": flags[spec["score_flag"]]})
        return db.execute(query, params).fetchone()[0]
