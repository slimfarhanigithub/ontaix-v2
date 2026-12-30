"""Unsafe extensions must leave the entire proposal untouched."""

import pytest

from ontaix_engine.analytics.derived_sums import widen_derived
from ontaix_engine.analytics.wide_sums import widen_sums
from trial.holdout_requests import binding

R = binding(37)
PARENT = "memory.ops.agreements AS p"
DETAIL = "memory.ops.tool_movements AS m"
LINK = "ON m.agreement_id = p.agreement_id"
NET = "CASE m.movement_code WHEN 'C' THEN m.tools WHEN 'R' THEN -m.tools ELSE 0 END"


def _unchanged(sql):
    assert widen_sums(sql, R) == sql
    assert widen_derived(sql, R) == sql


@pytest.mark.parametrize(
    "source",
    [
        f"{PARENT} INNER JOIN {DETAIL} {LINK}",
        f"{DETAIL} LEFT JOIN {PARENT} {LINK}",
        f"{PARENT} LEFT JOIN {DETAIL} USING (agreement_id)",
        f"{PARENT} LEFT JOIN {DETAIL} ON m.movement_id = p.agreement_id",
        f"{PARENT} LEFT JOIN {DETAIL} {LINK} AND m.tools > 0",
    ],
)
def test_only_the_direct_registered_left_join(source):
    _unchanged(f"SELECT SUM({NET}) FROM {source}")


@pytest.mark.parametrize(
    "change",
    [
        ("m.movement_code", "m.branch"),
        ("m.movement_code", "COALESCE(m.movement_code, 'C')"),
        ("'C'", "'c'"),
        ("'R'", "'C'"),
        ("'R'", "m.branch"),
        ("THEN m.tools", "THEN m.fee_cents"),
        ("m.tools WHEN 'R' THEN -m.tools", "m.fee_cents"),
        ("m.tools", "m.fee_cents"),
        ("ELSE 0", "ELSE 1"),
        ("ELSE 0", ""),
    ],
)
def test_simple_case_requires_known_unique_codes_and_signed_quantities(change):
    _unchanged(f"SELECT SUM({NET.replace(*change)}) FROM {DETAIL}")


def test_alias_cannot_turn_a_location_into_a_status():
    sql = f"WITH src AS (SELECT branch AS movement_code, tools FROM {DETAIL})"
    _unchanged(f"{sql} SELECT SUM({NET}) FROM src AS m")


@pytest.mark.parametrize(
    "fields, projection",
    [
        ("movement_id AS tools", "s.*"),
        ("tools + 0 AS tools", "*"),
        ("tools, movement_id", "s.*, tools AS MOVEMENT_ID"),
        ("tools, movement_id", "*, movement_id AS tools"),
        ("tools", "m.*"),
        ("tools", "s.*, s.*"),
    ],
)
def test_star_requires_unambiguous_names_and_proven_lineage(fields, projection):
    _unchanged(
        f"WITH src AS (SELECT {fields} FROM {DETAIL}), "
        f"items AS (SELECT {projection} FROM src AS s) SELECT SUM(tools) FROM items"
    )


@pytest.mark.parametrize(
    "value",
    [
        "FIRST_VALUE(n)",
        "LAST_VALUE(n, 1) OVER (ORDER BY k)",
        "FIRST_VALUE(n) OVER (ORDER BY k ROWS BETWEEN n PRECEDING AND CURRENT ROW)",
        "LAG(n) OVER (ORDER BY k)",
        "LAST_VALUE(n) OVER (ORDER BY k) / 2",
        "FIRST_VALUE(n) OVER (ORDER BY k) + 0.1",
    ],
)
def test_unproven_window_or_arithmetic_blocks_even_the_inner_sum(value):
    _unchanged(
        f"SELECT SUM(v) FROM (SELECT {value} AS v FROM ("
        f"SELECT movement_day AS k, SUM(tools) AS n FROM {DETAIL} GROUP BY movement_day"
        ") daily) report"
    )


@pytest.mark.parametrize("field", ["SUM(tools) AS n,", "SUM(tools) /* tag */ AS n", 'SUM("tools") AS n'])
def test_implicit_subquery_alias_does_not_excuse_unsafe_tokens(field):
    _unchanged(f"SELECT SUM(n) FROM (SELECT {field} FROM {DETAIL}) daily")
