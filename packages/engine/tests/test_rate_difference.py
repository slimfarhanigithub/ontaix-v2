"""An exact final difference of two count rates. Both empty groups must specify zero."""

import pytest

from ontaix_engine.analytics.rate_difference import exact_rate_difference
from trial.integer_requests import binding

LEFT = (
    "COALESCE(CAST(COUNT_IF(blank_log AND stage_code = 'D') AS DOUBLE) "
    "/ NULLIF(COUNT_IF(stage_code = 'D'),0),0.0)"
)
RIGHT = (
    "COALESCE(CAST(COUNT_IF(blank_log AND stage_code <> 'D') AS DOUBLE) "
    "/ NULLIF(COUNT_IF(stage_code <> 'D'),0),0.0)"
)
DIRECT = (
    f"SELECT COALESCE(SUM(bp),0) FROM (SELECT ROUND(10000.0 * ({LEFT} - {RIGHT}), 0) AS bp "
    "FROM memory.ops.kiln_steps) AS rates"
)
PAIRS = """WITH sets AS (
    SELECT COUNT_IF(blank_log) AS a, COUNT_IF(stage_code = 'D') AS b,
           COUNT_IF(stage_code = 'F') AS c, COUNT_IF(blank_log) AS d
    FROM memory.ops.kiln_steps
), rates AS (
    SELECT ROUND(100.0 * (COALESCE(CAST(a AS DOUBLE) / NULLIF(b,0),0.0) -
        COALESCE(CAST(c AS DOUBLE) / NULLIF(d,0),0.0)),0) AS pct
    FROM sets
)
SELECT SUM(pct) FROM rates"""


@pytest.mark.parametrize("sql", [DIRECT, PAIRS])
def test_exact_count_difference(sql):
    from ontaix_engine.analytics.precise_draft import _safe

    release = binding(38)
    assert _safe(sql, release)
    fixed = exact_rate_difference(sql, release)
    assert fixed != sql and "DOUBLE" not in fixed and "%" in fixed
    assert _safe(fixed, release) and exact_rate_difference(fixed, release) == fixed


@pytest.mark.parametrize(
    "sql",
    [
        DIRECT.replace("10000.0", "9999.0"),
        DIRECT.replace(" AS DOUBLE", " AS REAL"),
        DIRECT.replace(",0.0)", ",1.0)"),
        DIRECT.replace(" - ", " + "),
        DIRECT.replace(", 0) AS bp", ", 2) AS bp"),
        DIRECT.replace(", 0) AS bp", ", 0,) AS bp"),
        DIRECT.replace("COUNT_IF(blank_log AND", "COUNT_IF(random()<0.5 AND"),
        DIRECT.replace("blank_log", "kiln='Cobalt'"),
        DIRECT.replace("FROM memory.ops.kiln_steps", "FROM memory.ops.other_steps"),
        DIRECT.replace("SUM(bp)", "SUM(bp + 2)"),
        DIRECT.replace(") AS rates", ") AS rates WHERE bp>0"),
        DIRECT.replace("kiln_steps)", "kiln_steps GROUP BY kiln)"),
        PAIRS.replace("COUNT_IF(blank_log) AS a", "AVG(tile_count) AS a"),
        PAIRS.replace("AS a,", "AS b,"),
        PAIRS.replace("FROM sets", "FROM sets WHERE a>0"),
        PAIRS.replace("NULLIF(b,0)", "NULLIF(b,1)"),
        PAIRS.replace("rates AS (", "rates(pct) AS ("),
        DIRECT.replace(
            "memory.ops.kiln_steps",
            "(SELECT left_num > 0 AS blank_log, 'D' AS stage_code FROM "
            "(SELECT blank_log, stage_code, step_id AS left_num FROM memory.ops.kiln_steps) AS src1) AS src",
        ),
        DIRECT.replace(
            "memory.ops.kiln_steps",
            "(SELECT RAND() < 0.3 AS blank_log, stage_code FROM memory.ops.kiln_steps) AS q",
        ),
        DIRECT.replace("kiln_steps)", "kiln_steps TABLESAMPLE BERNOULLI (12))"),
        PAIRS.replace("kiln_steps", "kiln_steps TABLESAMPLE BERNOULLI (12)"),
        PAIRS.replace("rates AS", "sets AS").replace("FROM rates", "FROM sets"),
        DIRECT + " TABLESAMPLE BERNOULLI (10)",
        DIRECT + "; SELECT 1",
        "",
    ],
)
def test_no_implicit_assumptions(sql):
    assert exact_rate_difference(sql, binding(38)) == sql


@pytest.mark.parametrize("scale", [100, 10000])
def test_difference_expression_against_exact_rationals(scale):
    # Exercise the actual arithmetic template locally with small exact operands.
    # This complements the independent Trino reads on whole populations.
    import sqlite3
    from contextlib import closing
    from fractions import Fraction

    import sqlglot

    from ontaix_engine.analytics.rate_difference import _DIFFERENCE

    rendered = sqlglot.transpile(_DIFFERENCE.format(scale=scale), read="trino", write="sqlite")[0]
    stmt = "WITH rate_input(left_num,left_den,right_num,right_den) AS (VALUES(?,?,?,?)) " + rendered
    pairs = [(a, b) for b in range(16) for a in range(b + 1)] + [
        (1, 32),
        (7, 32),
        (31, 32),
        (1, 997),
        (0, 1000),
        (999, 1000),
    ]
    with closing(sqlite3.connect(":memory:")) as conn:
        for a, b in pairs:
            for c, d in pairs:
                value = (Fraction(a, b or 1) - Fraction(c, d or 1)) * scale
                rounded = (abs(value) + Fraction(1, 2)) // 1
                want = rounded if value >= 0 else -rounded
                assert conn.execute(stmt, (a, b, c, d)).fetchone() == (want,), (a, b, c, d)
