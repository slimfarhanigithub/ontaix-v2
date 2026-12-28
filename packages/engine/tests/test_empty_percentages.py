"""An empty population and a present but false condition are different inputs."""

import pytest

from ontaix_engine.analytics.concise_draft import draft_concise_report
from ontaix_engine.analytics.empty_percentages import exact_empty_percentage
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.holdout_requests import Scoped, binding

AVG = "AVG(CASE WHEN p.hold_line THEN 1.0 ELSE 0.0 END)"
SOURCE = "memory.ops.parcel_events"
SQL = f"SELECT CAST(FLOOR(COALESCE(100.0*{AVG},0.0)+0.5) AS bigint) AS pct FROM {SOURCE} AS p"


@pytest.mark.parametrize("scale", ["100", "10000.0"])
@pytest.mark.parametrize(
    "expression",
    [
        "ROUND(COALESCE({s}*{avg},0),0)",
        "ROUND(COALESCE({avg}*{s},0.00))",
        "FLOOR(COALESCE({s}*{avg},0)+0.5)",
        "FLOOR({s}*COALESCE({avg},0)+0.5)",
        "ROUND(COALESCE({avg},0.0)*{s})",
        "CAST(FLOOR(COALESCE({s} * COUNT_IF(p.hold_line)/NULLIF(COUNT(*),0),0)+0.5) AS bigint)",
    ],
)
def test_one_final_round(expression, scale):
    sql = f"SELECT {expression.format(s=scale, avg=AVG)} AS pct FROM {SOURCE} AS p"
    corrected = exact_empty_percentage(sql, binding(34))
    assert corrected != sql and "AVG(" not in corrected
    assert "COUNT_IF(p.hold_line)" in corrected and "DECIMAL(38, 0)" in corrected
    assert "NULLIF(COUNT(*), 0)" in corrected and "COALESCE(" in corrected
    assert " % " in corrected and corrected.endswith(" AS pct FROM memory.ops.parcel_events AS p")
    assert corrected == exact_empty_percentage(corrected, binding(34))


@pytest.mark.parametrize(
    "piece,replacement",
    [
        ("0.0)+", "1.0)+"),
        ("0.0)+", "NULL)+"),
        ("0.0)+", "0,0)+"),
        ("0.0)+", "'0')+"),
        ("100.0", "10.0"),
        ("100.0", "100.5"),
        ("0.5", "0.49"),
        ("0.5)", "0.5,1)"),
        ("THEN 1.0", "THEN 0.5"),
        (" ELSE 0.0", ""),
        ("ELSE 0.0", "ELSE 1.0"),
        ("AVG(", "AVG(DISTINCT "),
        ("AVG(", "SUM("),
        ("p.hold_line", "p.unknown"),
        ("p.hold_line", "RANDOM()>0.5"),
        ("p.hold_line", "p.hub='Unauthorized'"),
        (AVG, AVG + " OVER ()"),
        (AVG, AVG + " FILTER (WHERE p.pieces>0)"),
        (AVG, "AVG(p.pieces)"),
        (AVG, "COUNT_IF(p.hold_line)/COUNT(*)"),
        (AVG, "COUNT_IF(p.hold_line)/NULLIF(COUNT(p.annotation),0)"),
        (SOURCE, "other.ops.parcel_events"),
        ("AS pct", "AS pct /* unchanged */"),
        ("AS pct", "AS pct, COUNT(*) AS n"),
        (" AS bigint)", " AS bigint)+1"),
        ("SELECT", "SELECT ABS(1); SELECT"),
        ("0.0)+", "0.0)+0+"),
    ],
)
def test_no_guessing(piece, replacement):
    sql = SQL.replace(piece, replacement)
    assert sql != SQL
    assert exact_empty_percentage(sql, binding(34)) == sql


class Recorder(Scoped):
    def __init__(self):
        super().__init__(34)
        self.plans = []

    def plan(self, sql):
        self.plans.append(sql)


class Response:
    def __init__(self, sql):
        self.calls = 0
        self.payload = dict(answerable=True, sql=sql, missing=[])

    def complete_json(self, system, user):
        self.calls += 1
        return self.payload


@pytest.mark.parametrize("enabled", [False, True])
def test_explicit_option_retains_original_approval(enabled):
    source, model = Recorder(), Response(SQL)
    result = draft_concise_report(
        "What percentage had a flag?", binding(34), model, source, exact_fallbacks=enabled
    )
    assert isinstance(result, DraftedQuery) and result.attempts == 1 and not result.executed_by_engine
    assert source.plans == [result.sql] and (result.sql != SQL) == enabled
    assert model.calls == 1 and model.payload["sql"] == SQL


def test_rejected_source_never_reaches_planning():
    source, model = Recorder(), Response(SQL.replace(SOURCE, "outside.ops.private_events"))
    result = draft_concise_report(
        "What percentage had a flag?", binding(34), model, source, exact_fallbacks=True
    )
    assert isinstance(result, DraftRefused) and result.failed
    assert model.calls == 1 and not source.plans


@pytest.mark.parametrize("d", [38, 39, 40])
def test_three_paths_apply_the_same_rule(d):
    from trial.candidate_adapter import assess
    from trial.integer_requests import ARMS, release
    from trial.suggestion_catalog import compact

    r = release(d)
    sql = SQL.replace(SOURCE, r.table).replace("hold_line", r.fields[8])
    results = []
    for arm in ARMS:
        item = dict(arm=arm, domain=d, question="Percentage with the verified mark", skip=None)
        raw = compact(dict(answerable=True, sql=sql, missing=[])) if arm == "native" else sql
        payload = dict(choices=[dict(message=dict(role="assistant", content=raw), finish_reason="stop")])
        parsed = None if arm == "native" else dict(sql=sql)
        result = assess(item, payload, parsed, concise=True, entity_ranks=True, exact_fallbacks=True)
        assert result.kind == "sql" and result.sql and " % " in result.sql
        results.append(result.sql)
    assert len(set(results)) == 1
