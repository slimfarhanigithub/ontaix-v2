"""An exact final difference may only replace a proven same-entity rate spread."""

import pytest
import sqlglot

from ontaix_engine.analytics.exact_spreads import draft_spread_report, exact_rate_spread
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.holdout_policy import screen
from trial.holdout_requests import Scoped, binding, release
from trial.spread_study import plans

SOURCE = """WITH price_list AS (
 SELECT parcel_id, hub, CAST(SUM(adjustment_cents) AS DOUBLE)/SUM(pieces) AS amount
 FROM memory.ops.parcel_events WHERE pieces > 0 GROUP BY parcel_id, hub
), by_parcel AS (
 SELECT parcel_id, MAX(amount)-MIN(amount) AS width FROM price_list
 GROUP BY parcel_id HAVING COUNT(*) >= 2
)
SELECT COALESCE(SUM(ROUND(width * 100,0)),0) AS max_cents
FROM (SELECT width FROM by_parcel ORDER BY width DESC LIMIT 1)"""


@pytest.mark.parametrize("scale", [1, 100, 10000])
@pytest.mark.parametrize("size", [2, 3, 4, 5, 6])
def test_each_possible_offset_and_result_name(scale, size):
    raw = SOURCE.replace("* 100", f"* {scale}")
    areas = tuple(f"zone{i}" for i in range(size))
    r = release(34).model_copy(update={"areas": areas, "permitted_areas": areas})
    fixed = exact_rate_spread(raw, r)
    assert fixed != raw and fixed.count("LEAD(") == 3 * (size - 1)
    assert "DECIMAL(38,0)" in fixed and "DOUBLE" not in fixed
    assert f"* {scale} AS numerator" in fixed
    assert "GREATEST(" not in fixed  # No documented DECIMAL overload in Trino 484.
    assert sqlglot.parse_one(fixed, read="trino").expressions[0].alias == "max_cents"
    assert screen(fixed, 34) is None and exact_rate_spread(fixed, r) == fixed


def test_all_preserved_meter_shapes_retain_result_contracts():
    cases = plans(36)
    assert len(cases) == 4
    for name, q in cases.items():
        fixed = exact_rate_spread(q, binding(36))
        if name == "control":
            assert q == fixed
            continue
        assert q != fixed and screen(fixed, 36) is None
        assert "DOUBLE" not in fixed and "DECIMAL(38, 12)" not in fixed
        assert ("AS BIGINT" in fixed) == ("AS BIGINT" in q.upper())
        assert (
            sqlglot.parse_one(fixed, read="trino").expressions[0].alias
            == sqlglot.parse_one(q, read="trino").expressions[0].alias
        )


@pytest.mark.parametrize(
    "a,b",
    [
        ("pieces > 0", "pieces >= 0"),
        ("pieces > 0", "pieces > 1"),
        ("pieces > 0", "pieces > 0 AND 1=1"),
        ("SUM(adjustment_cents)", "SUM(DISTINCT adjustment_cents)"),
        ("SUM(pieces)", "SUM(parcel_id)"),
        ("SUM(adjustment_cents)", "AVG(adjustment_cents)"),
        ("AS DOUBLE", "AS DECIMAL(20,1)"),
        (" AS amount", " AS parcel_id"),
        ("MIN(amount)", "MAX(amount)"),
        ("MAX(amount)", "MAX(parcel_id)"),
        ("MAX(amount)-MIN(amount)", "MIN(amount)-MAX(amount)"),
        ("amount) AS width", "amount) AS parcel_id"),
        ("COUNT(*)", "COUNT(parcel_id)"),
        (" >= 2", " > 2"),
        ("DESC", "ASC"),
        ("LIMIT 1", "LIMIT 2"),
        ("LIMIT 1", "OFFSET 1 LIMIT 1"),
        ("width * 100", "width * 2"),
        ("* 100", "* 100.0"),
        ("width * 100", "ROUND(width,0) * 100"),
        ("100,0", "100,1"),
        ("0)),0)", "0)),1)"),
        ("COALESCE(", "NVL("),
        ("COALESCE(", "COALESCE(,"),
        ("COALESCE(", '"coalesce"('),
        ("SUM(pieces)", "SUM(pieces,)"),
        ("SUM(pieces)", "\u017fum(pieces)"),
        ("FROM price_list", "FROM price_list AS x(a,b,c)"),
        ("memory.ops", "unreleased.ops"),
        ("pieces > 0", "pieces > 0 /* extra */"),
        ("max_cents", '"max_cents"'),
        ("FROM by_parcel", "FROM by_parcel x WHERE width > 0"),
        ("MIN(amount)", "MIN(wrong.amount)"),
        ("AS amount", "AS amount, hub AS another"),
    ],
)
def test_do_not_simplify_unproven_sql(a, b):
    sql = SOURCE.replace(a, b)
    assert sql != SOURCE
    assert exact_rate_spread(sql, binding(34)) == sql


@pytest.mark.parametrize(
    "a,b",
    [
        ("PARTITION BY meter_id", "PARTITION BY depot"),
        ("ROW_NUMBER()", "RANK()"),
        ("depot_row = 1", "depot_row = 2"),
        ("depot_count >= 2", "depot_count >= 3"),
        ("gap_row = 1", "gap_row >= 1"),
        ("gap DESC", "gap ASC"),
        ("0.5", "0.1"),
        ("AS bigint", "AS double"),
    ],
)
def test_preserve_window_eligibility_and_ranking(a, b):
    q = plans(36)["36-19-llamaindex-first"]
    sql = q.replace(a, b, 1)
    assert sql != q
    assert exact_rate_spread(sql, binding(36)) == sql


@pytest.mark.parametrize("areas", [("a",), ("a", "a"), tuple("abcdefg")])
def test_unsupported_area_count(areas):
    r = release(34).model_copy(update={"areas": tuple(sorted(set(areas))), "permitted_areas": areas})
    assert exact_rate_spread(SOURCE, r) == SOURCE


@pytest.mark.parametrize("mode", ["accept", "deny", "metadata", "scope"])
def test_one_attempt_and_authorization(mode):
    plans_seen = []
    calls = []

    class Model:
        def complete_json(self, system, user):
            calls.append(user)
            return dict(
                answerable=True,
                sql=SOURCE.replace("memory.ops", "other.ops") if mode == "scope" else SOURCE,
                missing=[],
            )

    class Gate(Scoped):
        def tables(self, refs):
            current = super().tables(refs)
            return [] if mode == "metadata" else current

        def plan(self, sql):
            plans_seen.append(sql)
            return "Rejected" if mode == "deny" else None

    r = binding(34)

    def draft():
        return draft_spread_report("What is the largest unrounded rate gap?", r, Model(), Gate(34))

    if mode == "metadata":
        with pytest.raises(EngineUnavailableError):
            draft()
        assert not calls and not plans_seen
        return
    result = draft()
    assert result.attempts == len(calls) == 1
    assert plans_seen == ([] if mode == "scope" else [exact_rate_spread(SOURCE, r)])
    if mode == "accept":
        assert (
            isinstance(result, DraftedQuery) and result.sql == plans_seen[0] and not result.executed_by_engine
        )
    else:
        assert isinstance(result, DraftRefused) and result.failed


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex"])
def test_one_final_terminator_has_the_same_meaning_for_every_handler(arm):
    from trial import integer_requests as current
    from trial.candidate_adapter import assess
    from trial.exact_spread_study import examples
    from trial.suggestion_catalog import compact

    query = examples(40)["max-100"][0]
    sql = query + ";"
    native = arm == "native"
    text = compact(dict(answerable=True, sql=sql, missing=[])) if native else sql
    payload = dict(choices=[dict(message=dict(role="assistant", content=text), finish_reason="stop")])
    job = dict(arm=arm, domain=40, question="Largest difference in unrounded rates", skip=None)
    reply = assess(job, payload, None if native else dict(sql=query), spreads=True)
    assert reply.kind == "sql" and reply.sql == exact_rate_spread(query, current.binding(40)) != query


@pytest.mark.parametrize("extra", [";;", "; SELECT 1", "; -- comment", " /* comment */;"])
def test_terminator_is_not_a_license_to_strip_extra_content(extra):
    text = SOURCE + extra
    assert exact_rate_spread(text, binding(34)) == text
