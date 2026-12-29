"""An opt-in exact sum can only widen a proven integral measure."""

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.wide_sums import draft_sum_report, widen_sums
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.integer_policy import screen
from trial.integer_requests import Scoped, binding

R = binding(40)
T = "memory.ops.rental_sessions"
FIELD = "duration_minutes"
MONEY = "balance_cents"
SIMPLE = f"SELECT COALESCE(SUM({FIELD}),0) AS minutes FROM {T}"


@pytest.mark.parametrize(
    "expr",
    [
        FIELD,
        MONEY,
        "CASE WHEN category_code = 'H' THEN duration_minutes ELSE 0 END",
        "IF(category_code='H',balance_cents,0)",
        "CASE WHEN category_code='S' THEN duration_minutes WHEN category_code='R' THEN "
        "-duration_minutes ELSE 0 END",
    ],
)
def test_widens_before_accumulation(expr):
    original = SIMPLE.replace(FIELD, expr)
    fixed = widen_sums(original, R)
    assert fixed != original and "DECIMAL(38" in fixed
    assert widen_sums(fixed, R) == fixed
    assert screen(fixed, 40) is None
    t = sqlglot.parse_one(fixed, read="trino")
    agg = t.find(exp.Sum)
    assert agg is not None and type(agg.this) is exp.Cast and t.expressions[0].alias == "minutes"


def test_repeated_sums_keep_qualifiers_and_outer_arithmetic():
    sql = f"""SELECT COUNT(*) FROM (
      SELECT bike_id FROM {T} AS s GROUP BY bike_id
      HAVING SUM(s.balance_cents)>0 AND SUM(s.balance_cents)>SUM(s.duration_minutes)
    ) AS bikes"""
    fixed = widen_sums(sql, R)
    assert fixed.count("DECIMAL(38") == 3 and fixed.count("s.balance_cents") == 2
    assert widen_sums(fixed, R) == fixed
    assert screen(fixed, 40) is None


@pytest.mark.parametrize(
    "template",
    [
        "SELECT COUNT(*) FROM (SELECT MAX(n,n) AS top_records FROM (SELECT "
        "SUM(duration_minutes) AS n FROM {}) AS x GROUP BY n) AS z",
        "SELECT MAX(rolling) FROM (SELECT SUM(n) OVER (ORDER BY n ROWS BETWEEN n "
        "PRECEDING AND CURRENT ROW) AS rolling FROM (SELECT "
        "SUM(duration_minutes) AS n FROM {}) AS x) AS totals",
        "SELECT COUNT(*) FROM (SELECT SUM(duration_minutes) AS n, MAX(session_day) AS d "
        "FROM {}) AS x WHERE date_add('day',-n,d)<d",
        "SELECT SUM(duration_minutes)/2 FROM {}",
        "SELECT SUM(-balance_cents)/2 FROM {}",
        "SELECT SUM(duration_minutes/2) FROM {}",
        "SELECT SUM(duration_minutes)*10 FROM {}",
        "SELECT SUM(duration_minutes)%10 FROM {}",
        "SELECT SUM(duration_minutes) + AVG(balance_cents) FROM {}",
        "SELECT CAST(SUM(duration_minutes)/2 AS DECIMAL(38,0)) FROM {}",
        "SELECT CAST(SUM(duration_minutes) AS INTEGER) FROM {}",
        "SELECT SUM(DISTINCT duration_minutes) FROM {}",
        "SELECT SUM(duration_minutes) + 0.1 FROM {}",
        "SELECT SUM(CASE WHEN duration_minutes>0 THEN duration_minutes ELSE 0.5 END) FROM {}",
        "SELECT SUM(balance_cents) + CAST(SUM(duration_minutes) AS DOUBLE) FROM {}",
        "SELECT SUM(CASE WHEN duration_minutes=0 THEN -balance_cents ELSE 0 END) FROM {}",
        "SELECT SUM(duration_minutes) FROM (SELECT session_id AS duration_minutes FROM {}) AS s",
        "SELECT SUM(duration_minutes) FROM (SELECT duration_minutes+0 AS duration_minutes FROM {}) AS s",
        "SELECT SUM(duration_minutes) FROM (SELECT balance_cents AS n FROM {}) AS s(duration_minutes)",
        "SELECT SUM(session_id) FROM {}",
        "SELECT SUM(other.duration_minutes) FROM {} AS s",
        "SELECT SUM(duration_minutes,) FROM {}",
        "SELECT SUM(,duration_minutes) FROM {}",
        "SELECT SUM(duration_minutes /* tag */) FROM {}",
        "SELECT n/2 FROM (SELECT SUM(duration_minutes) AS n FROM {}) AS s",
        "SELECT SUM(n)/2 FROM (SELECT SUM(duration_minutes) AS n FROM {}) AS s",
        "SELECT SUM(duration_minutes) FROM {}; SELECT 1",
        "SELECT SUM(duration_minutes) FROM {};;",
        "SELECT SUM(duration_minutes) FROM {} AS s JOIN memory.ops.rental_sessions AS t "
        "ON s.bike_id=t.bike_id",
    ],
)
def test_no_lossy_or_ambiguous_path(template):
    sql = template.format(T)
    assert widen_sums(sql, R) == sql


@pytest.mark.parametrize("mode", ["ok", "veto", "refusal", "scope"])
def test_one_scoped_proposal_and_one_plan(mode):
    plans = []
    messages = []

    class Model:
        def complete_json(self, system, user):
            messages.append(user)
            if mode == "refusal":
                return dict(answerable=False, sql=None, missing=["distance"])
            sql = SIMPLE.replace("memory.ops", "other.ops") if mode == "scope" else SIMPLE
            return dict(answerable=True, sql=sql, missing=[])

    from trial.meter_requests import Source

    class Gate(Source):
        def tables(self, refs):
            return Scoped(40).tables(refs)

        def plan(self, sql):
            plans.append(sql)
            return "Rejected" if mode == "veto" else None

    result = draft_sum_report("Total recorded minutes", R, Model(), Gate())
    assert len(messages) == result.attempts == 1
    assert plans == ([] if mode in ("scope", "refusal") else [widen_sums(SIMPLE, R)])
    if mode == "ok":
        assert isinstance(result, DraftedQuery) and result.sql == plans[0] and not result.executed_by_engine
    else:
        assert isinstance(result, DraftRefused)


@pytest.mark.parametrize(
    "conditional",
    [
        "IF(category_code='H',duration_minutes,0)",
        "CASE WHEN category_code='H' THEN duration_minutes ELSE 0 END",
    ],
)
def test_weighted_rate_uses_the_exact_compiler_before_widening(conditional):
    sql = f"""SELECT COALESCE(SUM(pct),0) AS result FROM (
        SELECT FLOOR(100.0 * COALESCE(SUM({conditional}),0)
            / NULLIF(COALESCE(SUM(duration_minutes),0),0)) AS pct FROM {T}) AS counts"""
    fixed = widen_sums(sql, R)
    assert fixed != sql and "100.0" not in fixed and "%" in fixed and "NULLIF" in fixed
    assert widen_sums(fixed, R) == fixed and screen(fixed, 40) is None
    inner = [a for a in sqlglot.parse_one(fixed, read="trino").find_all(exp.Sum) if a.this.name != "pct"]
    assert len(inner) > 2 and all(type(a.this) is exp.Cast for a in inner)


def test_running_sum_keeps_tie_order_and_opening_frame():
    frame = "ORDER BY session_day, session_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW"
    sql = f"""SELECT MAX(balance) FROM (SELECT SUM(balance_cents) OVER ({frame}) AS balance
            FROM {T} WHERE category_code <> 'T') AS events"""
    # A standalone MAX is outside the trial's scalar result grammar.
    assert screen(sql, 40) == "result" and widen_sums(sql, R) == sql
    scalar = sql.replace("MAX(balance)", "MAX(balance) AS highest")
    sql = f"SELECT COALESCE(SUM(highest),0) FROM ({scalar}) AS peaks"
    fixed = widen_sums(sql, R)
    assert fixed != sql and frame in fixed and "category_code <> 'T'" in fixed


def test_repeated_application_preserves_derived_aliases_and_denominator_guard():
    sql = f"""SELECT SUM(CASE WHEN t.total=0 THEN 0 ELSE FLOOR(100.0 * t.hired/t.total) END) AS pct
    FROM (SELECT COALESCE(SUM(CASE WHEN category_code='H' THEN duration_minutes ELSE 0 END),0) AS hired,
                 COALESCE(SUM(duration_minutes),0) AS total FROM {T}) AS t"""
    fixed = widen_sums(sql, R)
    assert fixed != sql and fixed.count("SUM(CAST(") == 2
    assert "t.total=0" in fixed and "%" in fixed and widen_sums(fixed, R) == fixed


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex"])
@pytest.mark.parametrize("ending", ["", ";", ";;", "; ;"])
def test_adapter_uses_one_statement_and_equal_terminator_rules(arm, ending):
    from trial.candidate_adapter import assess
    from trial.suggestion_catalog import compact

    text = SIMPLE + ending
    wire = compact(dict(answerable=True, sql=text, missing=[])) if arm == "native" else text
    peer = None if arm == "native" else dict(sql=text.rstrip(";"))
    job = dict(arm=arm, domain=40, question="Total session minutes", skip=None)
    payload = dict(choices=[dict(message=dict(role="assistant", content=wire), finish_reason="stop")])
    result = assess(job, payload, peer, wide_sums=True)
    if ending.count(";") > 1:
        assert result.kind in ("blocked", "invalid") and not result.sql and result.attempted
        previous = assess(job, payload, peer, spreads=True)
        assert previous.kind in ("blocked", "invalid") and not previous.sql
    else:
        assert result.kind == "sql" and result.sql == widen_sums(SIMPLE, R)
