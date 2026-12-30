"""Preserve frame semantics while removing only supported aggregate window filters."""

import pytest

from ontaix_engine.analytics.filtered_windows import compile_window_filters, draft_filtered_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.holdout_requests import Scoped, release

R = release(34)
PRED = "p.hold_line AND p.handling_kind = 'I'"
FRAME = (
    "OVER (PARTITION BY p.parcel_id ORDER BY p.event_day, p.event_id "
    "ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)"
)
TABLE = "memory.ops.parcel_events"


def query(expr):
    return f"SELECT COALESCE(SUM(t.v), 0) FROM (SELECT {expr} AS v FROM {TABLE} AS p) AS t"


def filtered(expr):
    return query(f"{expr} FILTER (WHERE {PRED}) {FRAME}")


@pytest.mark.parametrize("agg", ("SUM", "MIN", "MAX", "COUNT", "AVG"))
@pytest.mark.parametrize(
    "pred", [PRED, "p.annotation IS NULL", "NOT p.hold_line", "p.pieces > 0 OR p.adjustment_cents = 0"]
)
def test_frame_unchanged(agg, pred):
    raw = filtered(f"{agg}(p.pieces)").replace(PRED, pred)
    fixed = compile_window_filters(raw, R)
    assert fixed == query(f"{agg}(CASE WHEN {pred} THEN p.pieces END) {FRAME}")
    assert compile_window_filters(fixed, R) == fixed


def test_count_star_must_not_depend_on_nullability():
    assert compile_window_filters(filtered("COUNT(*)"), R) == query(
        f"COUNT(CASE WHEN {PRED} THEN 1 END) {FRAME}"
    )


def test_same_expression_twice_different_frames():
    spec = f"MAX(p.pieces) FILTER (WHERE {PRED})"
    source = query(f"{spec} {FRAME} - {spec} OVER (PARTITION BY p.parcel_id)")
    expected = source.replace(spec, f"MAX(CASE WHEN {PRED} THEN p.pieces END)")
    assert compile_window_filters(source, R) == expected


@pytest.mark.parametrize(
    "expr",
    [
        "max_by(p.pieces,p.event_id)",
        "min_by(p.pieces,p.event_id)",
        "MIN(p.pieces,2)",
        "COUNT(DISTINCT p.pieces)",
        "SUM(p.pieces+1)",
        "SUM(1/p.pieces)",
        "SUM(p.pieces ORDER BY p.event_day)",
        "COUNT_IF(p.hold_line)",
        "ARRAY_AGG(p.pieces)",
        "SUM(p.unlisted)",
        "SUM(p.*)",
    ],
)
def test_unrecognized_forms_unchanged(expr):
    sql = filtered(expr)
    assert compile_window_filters(sql, R) == sql


@pytest.mark.parametrize(
    "old,new",
    [
        (PRED, "RANDOM()>0.5"),
        (PRED, "p.hub='Unknown'"),
        (PRED, "p.handling_kind='Q'"),
        (PRED, "p.unknown IS NULL"),
        (PRED, "p.pieces/0 > 0"),
        (TABLE, "secret.ops.parcel_events"),
        (" AS v", " AS v /* retain */"),
        (FRAME, ""),
        ("SELECT COALESCE", "SELECT COUNT(*) AS n, COALESCE"),
        ("SELECT COALESCE", "SELECT 1; SELECT COALESCE"),
    ],
)
def test_unapproved_or_ambiguous_sql(old, new):
    raw = filtered("SUM(p.pieces)").replace(old, new)
    assert compile_window_filters(raw, R) == raw


def test_mixed_unsupported_window_declines_whole_rewrite():
    sql = query(
        f"MIN(p.pieces) FILTER (WHERE {PRED}) {FRAME} + "
        f"MAX_BY(p.pieces,p.event_id) FILTER (WHERE {PRED}) {FRAME}"
    )
    assert compile_window_filters(sql, R) == sql


class Reply:
    def __init__(self, sql):
        self.payload = dict(answerable=True, sql=sql, missing=[])
        self.used = 0

    def complete_json(self, system, user):
        self.used += 1
        return self.payload


class Capture(Scoped):
    def __init__(self):
        super().__init__(34)
        self.plans = []

    def plan(self, sql):
        self.plans.append(sql)


@pytest.mark.parametrize("permitted", [True, False])
def test_only_validated_final_sql_reaches_the_planner(permitted):
    raw = filtered("SUM(p.pieces)")
    if not permitted:
        raw = raw.replace(TABLE, "other.ops.private_events")
    model, gate = Reply(raw), Capture()
    result = draft_filtered_report("Sum recent pieces.", R, model, gate)
    assert model.used == result.attempts == 1 and model.payload["sql"] == raw
    if permitted:
        assert isinstance(result, DraftedQuery) and not result.executed_by_engine
        assert gate.plans == [result.sql] and "CASE WHEN" in result.sql and "FILTER" not in result.sql
    else:
        assert isinstance(result, DraftRefused) and result.failed and not gate.plans


@pytest.mark.parametrize("d", [38, 39, 40])
def test_three_handlers_match_for_new_frames(d):
    from trial.candidate_adapter import assess
    from trial.filter_preflight import examples
    from trial.integer_requests import ARMS

    by_name = {}
    for arm in ARMS:
        item = dict(arm=arm, domain=d, question="How many recent items were flagged?", skip=None)
        for p in examples(item):
            payload = dict(
                choices=[dict(message=dict(role="assistant", content=p.raw), finish_reason="stop")]
            )
            parsed = None if arm == "native" else dict(sql=p.raw)
            result = assess(item, payload, parsed, filtered=True)
            assert result.kind == "sql" and result.sql == p.expected
            by_name.setdefault(p.name, []).append(result.sql)
    assert len(by_name) == 6 and all(len(r) == 3 and len(set(r)) == 1 for r in by_name.values())
