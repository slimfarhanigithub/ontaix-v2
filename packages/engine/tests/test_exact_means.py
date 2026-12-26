"""An exact comparison may consume two filtered integer averages only."""

import pytest

from ontaix_engine.analytics.exact_means import compare_exact_means, draft_mean_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.contributor_study import bank
from trial.holdout_requests import Scoped
from trial.mean_study import controls, query, screen

SQL = query(36, controls()["lower"])
R = bank(36).binding(36)


@pytest.mark.parametrize("d", range(34, 41))
@pytest.mark.parametrize("op", ["<", "<=", ">", ">=", "=", "<>"])
def test_scoped_exact_quotients(d, op):
    raw = query(d, controls()["lower"]).replace("x < y", f"x {op} y")
    r = bank(d).binding(d)
    fixed = compare_exact_means(raw, r)
    assert raw != fixed and "AVG(" not in fixed and "DECIMAL(38, 0)" in fixed
    assert fixed.count("COUNT(amount) FILTER") == 2
    assert f"x * _mean_n2 {op} y * _mean_n1" in fixed
    assert fixed == compare_exact_means(fixed, r)
    assert screen(fixed, d) is None


@pytest.mark.parametrize(
    "old,new",
    [
        ("SUM(charge_cents)", "SUM(charge_cents / 2)"),
        ("SUM(charge_cents)", "AVG(charge_cents)"),
        ("SUM(charge_cents)", "SUM(job_day)"),
        ("AVG(amount)", "AVG(DISTINCT amount)"),
        ("AVG(amount)", "AVG(CAST(amount AS DOUBLE))"),
        ("AVG(amount)", "AVG(amount+1)"),
        ("AVG(amount)", "MAX(amount)"),
        ("AVG(amount)", "AVG(unlisted)"),
        ("AVG(amount)", "AVG(job_day)"),
        ("amount,", "amount, SUM(minutes_spent) AS amount,"),
        ("SUM(result_units)", "SUM(x)"),
        ("SUM(result_units)", "SUM(result_units + y)"),
        (" AS units", " AS _mean_n1"),
        ("FROM periods", "FROM periods AS a(m,stamp,wk,amount,units)"),
        ("FROM averages", "FROM averages AS b(m,wk,result_units,x,y)"),
        ("x < y", "x < y AND x > 0"),
        ("x < y", "x < x"),
        ("x < y", "x < 0"),
        ("x < y", "x / 4 < y / 3"),
        ("x < y", "ROUND(x) < ROUND(y)"),
        ("x < y", "x < y ORDER BY y"),
        ("x < y", "x < y /* unchanged */"),
        ("x < y", "x < y; SELECT 1"),
        ("WHERE DAY_OF_WEEK(stamp)<6", "WHERE RANDOM()>0.5"),
        ("AS x", "AS y"),
        ("memory.ops", "hidden.ops"),
        ("GROUP BY m,wk", "GROUP BY m,wk HAVING SUM(amount)>0"),
        ("SELECT m,wk", "SELECT DISTINCT m,wk"),
    ],
)
def test_no_guessing(old, new):
    raw = SQL.replace(old, new)
    assert raw != SQL
    assert compare_exact_means(raw, R) == raw


class Model:
    def __init__(self, sql):
        self.payload = dict(answerable=True, sql=sql, missing=[])
        self.used = 0

    def complete_json(self, system, user):
        self.used += 1
        return self.payload


class Capture(Scoped):
    def __init__(self):
        super().__init__(36)
        self.plans = []

    def plan(self, sql):
        self.plans.append(sql)


@pytest.mark.parametrize("approved", [True, False])
def test_same_authority_and_one_draft(approved):
    sql = SQL if approved else SQL.replace("memory.ops", "private.ops")
    model, gate = Model(sql), Capture()
    result = draft_mean_report("Compare exact average charges.", R, model, gate)
    assert result.attempts == model.used == 1 and model.payload["sql"] == sql
    if approved:
        assert isinstance(result, DraftedQuery) and not result.executed_by_engine
        assert gate.plans == [result.sql] == [compare_exact_means(sql, R)]
    else:
        assert isinstance(result, DraftRefused) and result.failed and gate.plans == []
