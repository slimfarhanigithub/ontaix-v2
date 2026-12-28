"""An explicitly requested integral figure under the existing scoped checks."""

from __future__ import annotations

import pytest

from ontaix_engine.models.draft import DraftedQuery, DraftRefused

_TABLE = "memory.ops.parcel_events"
_AVG = "AVG(CASE WHEN p.hold_line THEN 1.0 ELSE 0.0 END)"
_SQL = f"SELECT COALESCE(CAST(FLOOR(100 * {_AVG} + 0.5) AS BIGINT), 0) AS pct FROM {_TABLE} p"


class Chat:
    def __init__(self, sql):
        self.calls = []
        self.packet = {"answerable": True, "sql": sql, "missing": []}

    def complete_json(self, system, user):
        self.calls.append((system, user))
        return self.packet


class Plane:
    def __init__(self, d=34):
        from trial.holdout_requests import catalog

        self.listing = list(catalog(d).tables)
        self.plans = []

    def tables(self, refs):
        return self.listing

    def profile(self, table):
        pytest.fail("No row profiling")

    def join_profile(self, from_table, from_column, to_table, to_column):
        pytest.fail("No join profiling")

    def plan(self, sql):
        self.plans.append(sql)


@pytest.mark.parametrize("scale", [100, 10000])
@pytest.mark.parametrize(
    "expr",
    [
        f"FLOOR({{}} * {_AVG} + 0.5)",
        f"ROUND({_AVG} * {{}}.0,0)",
        "ROUND({}.0 * COUNT_IF(p.hold_line) / NULLIF(COUNT(*),0),0)",
        "FLOOR(COUNT_IF(p.hold_line) * {} / NULLIF(COUNT(*),0) + 0.5)",
    ],
)
def test_one_final_round_after_scaling_a_whole_count(expr, scale):
    from ontaix_engine.analytics.precise_draft import precise_ratio
    from trial.holdout_requests import binding

    sql = f"SELECT COALESCE({expr.format(scale)},0) AS rate FROM {_TABLE} AS p"
    corrected = precise_ratio(sql, binding(34))
    assert "AVG(" not in corrected and "DECIMAL(38, 0)" in corrected
    assert "COUNT_IF(p.hold_line)" in corrected and "NULLIF(COUNT(*), 0)" in corrected
    assert str(scale) in corrected and "COALESCE" in corrected and "AS rate" in corrected
    assert corrected == precise_ratio(corrected, binding(34))


@pytest.mark.parametrize(
    "expr",
    [
        f"ROUND({_AVG},1)",
        f"ROUND(100*{_AVG},1)",
        f"FLOOR(100*{_AVG})",
        f"FLOOR(100*{_AVG} + 0.05)",
        "ROUND(100*AVG(CASE WHEN p.hold_line THEN 1 END))",
        "ROUND(100*AVG(CASE WHEN p.hold_line THEN 1 ELSE -1 END))",
        "ROUND(100*AVG(DISTINCT CASE WHEN p.hold_line THEN 1 ELSE 0 END))",
        "ROUND(100*COUNT_IF(p.hold_line)/COUNT(*))",
        "ROUND(100*COUNT_IF(p.hold_line)/NULLIF(COUNT(p.note),0))",
        "ROUND(100*AVG(p.pieces))",
        f"ROUND(100*{_AVG} OVER ())",
        f"ROUND(100*{_AVG} FILTER(WHERE p.pieces>0))",
        f"ROUND(100*{_AVG}) + 1",
        f"ROUND(100*{_AVG}, 0, SUM(p.pieces))",
        "ROUND(100 * COUNT_IF(p.hold_line,p.hold_line) / NULLIF(COUNT(*),0))",
        "ROUND(100 * COUNT_IF(DISTINCT p.hold_line) / NULLIF(COUNT(*),0))",
        "ROUND(100 * COUNT_IF(p.hold_line ORDER BY p.hub) / NULLIF(COUNT(*),0))",
        f"ROUND(100*{_AVG}) /* leave unchanged */",
    ],
)
def test_unrecognized_math_never_becomes_a_different_formula(expr):
    from ontaix_engine.analytics.precise_draft import precise_ratio
    from trial.holdout_requests import binding

    sql = f"SELECT {expr} FROM {_TABLE} p"
    assert precise_ratio(sql, binding(34)) == sql


def test_proposal_retained_and_only_validated_final_sql_reaches_the_planner():
    from ontaix_engine.analytics.precise_draft import draft_integer
    from trial.holdout_requests import binding

    model, plane = Chat(_SQL), Plane()
    draft = draft_integer("Whole percent with a hold line?", binding(34), model, plane)
    assert isinstance(draft, DraftedQuery) and draft.attempts == 1 and not draft.executed_by_engine
    assert model.packet["sql"] == _SQL and draft.sql != _SQL and plane.plans == [draft.sql]
    assert len(model.calls) == 1
    prompt = " ".join(model.calls[0])
    assert "DECIMAL(38,0)" in prompt and "signed" in prompt and "zero" in prompt
    assert "Summit" not in prompt and prompt.count("Whole percent with a hold line?") == 1


@pytest.mark.parametrize(
    "unsafe",
    [
        _SQL.replace("hold_line", "secret_field"),
        _SQL.replace(_TABLE, "memory.ops.hidden"),
        _SQL + " JOIN memory.ops.parcel_events q ON q.parcel_id=p.parcel_id",
        _SQL + " WHERE p.hub='Nowhere'",
        _SQL + "; SELECT 1",
        _SQL + " GROUP BY p.hub",
    ],
)
def test_rewrite_never_repairs_authorization(unsafe):
    from ontaix_engine.analytics.precise_draft import draft_integer, precise_ratio
    from trial.holdout_requests import binding

    model, plane = Chat(unsafe), Plane()
    assert precise_ratio(unsafe, binding(34)) == unsafe
    draft = draft_integer("How many?", binding(34), model, plane)
    assert isinstance(draft, DraftRefused) and draft.failed and len(model.calls) == 1 and not plane.plans


def test_scoped_question_and_missing_fact_guards_still_apply():
    from ontaix_engine.analytics.precise_draft import draft_integer
    from trial.holdout_requests import binding

    model, plane = Chat(_SQL), Plane()
    declined = draft_integer("How many at Summit hub?", binding(34), model, plane)
    assert (
        isinstance(declined, DraftRefused) and declined.attempts == 0 and not model.calls and not plane.plans
    )
    model.packet = {"answerable": False, "missing": ["Event.Distance"], "sql": None}
    skipped = draft_integer("Total distance?", binding(34), model, plane)
    assert isinstance(skipped, DraftRefused) and skipped.missing == ("Event.Distance",) and not plane.plans


def test_general_aggregation_and_paired_release_passthrough():
    from ontaix_engine.analytics.precise_draft import draft_integer
    from trial.holdout_requests import binding

    sql = "SELECT COUNT(*) FROM memory.ops.productions"
    model, plane = Chat(sql), Plane(35)
    draft = draft_integer("How many productions?", binding(35), model, plane)
    assert isinstance(draft, DraftedQuery) and draft.sql == sql and plane.plans == [sql]


@pytest.mark.parametrize(
    "extra",
    [
        " WHERE p.pieces = IFNULL(p.pieces,0)",
        " WHERE p.pieces > ROUND(2.3)",
        " WHERE p.annotation <> 'FLOOR(3)'",
    ],
)
def test_unrelated_sql_text_is_never_translated(extra):
    from ontaix_engine.analytics.precise_draft import precise_ratio
    from trial.holdout_requests import binding

    result = precise_ratio(_SQL + extra, binding(34))
    assert result.endswith(extra) and "DECIMAL(38, 0)" in result


def _ranking():
    return dict(
        group="area",
        days=3,
        score="quantity",
        score_codes=["L", "C"],
        value="cents",
        value_codes=["I", "R"],
        best="max",
        tie="earliest",
    )


def test_rank_observed_dates_independently_of_the_two_measures():
    from ontaix_engine.analytics.precise_draft import draft_integer
    from trial.holdout_requests import binding

    model, plane = Chat(None), Plane()
    model.packet = {"answerable": True, "sql": None, "missing": [], "window": _ranking()}
    draft = draft_integer(
        "Pick each area's best three-day period ending on an event day", binding(34), model, plane
    )
    assert isinstance(draft, DraftedQuery) and draft.attempts == 1 and not draft.executed_by_engine
    assert len(model.calls) == 1 and "score_codes" in model.calls[0][0]
    assert plane.plans == [draft.sql]
    assert draft.sql.count("WHERE") == 1 and "HAVING" not in draft.sql
    assert draft.sql.count("INTERVAL '2' DAY PRECEDING") == 2
    assert "DESC" in draft.sql and "ASC" in draft.sql
    assert model.packet["sql"] is None


@pytest.mark.parametrize(
    "change",
    [
        dict(score_codes=["X"]),
        dict(value_codes=["R", "R"]),
        dict(days=0),
        dict(days=True),
        dict(days=367),
        dict(days="3"),
        dict(best="any"),
        dict(group="outside"),
        dict(score="annotation"),
        dict(value_codes=["' OR 1 = 1"]),
        dict(tie="none"),
        dict(other=True),
    ],
)
def test_bad_windows_never_reach_the_data_plane(change):
    from ontaix_engine.analytics.precise_draft import draft_integer
    from trial.holdout_requests import binding

    model, plane = Chat(None), Plane()
    model.packet = {"answerable": True, "sql": None, "missing": [], "window": dict(_ranking(), **change)}
    draft = draft_integer("Best period?", binding(34), model, plane)
    assert isinstance(draft, DraftRefused) and draft.failed and not plane.plans


@pytest.mark.parametrize(
    "extra",
    [
        {"answerable": False, "missing": ["Event.Distance"]},
        {"sql": _SQL},
        {"figure": 15},
        {"plan_validated": True},
        {"window": None},
        {"query": "SELECT 0"},
        {"confidence": 2},
    ],
)
def test_contradictory_rankings_fail_closed(extra):
    from ontaix_engine.analytics.precise_draft import draft_integer
    from trial.holdout_requests import binding

    model, plane = Chat(None), Plane()
    model.packet = {"answerable": True, "sql": None, "missing": [], "window": _ranking(), **extra}
    draft = draft_integer("Best period?", binding(34), model, plane)
    assert isinstance(draft, DraftRefused) and draft.failed and not plane.plans


def test_the_window_path_respects_the_declared_release_shape():
    from ontaix_engine.analytics.precise_draft import draft_integer
    from trial.holdout_requests import binding

    model, plane = Chat(None), Plane(35)
    model.packet = {"answerable": True, "sql": None, "missing": [], "window": _ranking()}
    draft = draft_integer("Highest turnout?", binding(35), model, plane)
    assert isinstance(draft, DraftRefused) and draft.failed and not plane.plans
    assert "score_codes" not in model.calls[0][0]


@pytest.mark.parametrize(
    "outer", [{"window": _ranking()}, {"window": {}}, {"sql": _SQL, "window": _ranking()}]
)
def test_wrapper_fields_cannot_carry_a_second_draft(outer):
    from ontaix_engine.provider_json import without_draft

    assert not without_draft(outer)


def test_native_response_allows_only_one_proposal_kind():
    from ontaix_engine.provider_json import complete_proposal

    packet = dict(answerable=True, sql=None, window=_ranking(), missing=[])
    assert complete_proposal(packet)
    assert not complete_proposal(dict(packet, sql=_SQL))


def test_integral_driver_results_require_one_exact_cell():
    from decimal import Decimal

    from ontaix_engine.analytics.precise_draft import integer_cell

    for value, expected in [
        (0, 0),
        (-8, -8),
        (3.0, 3),
        (Decimal("-12.00"), -12),
        (Decimal("9" * 38), 10**38 - 1),
    ]:
        answer = integer_cell([(value,)])
        assert type(answer) is int and answer == expected
    for rows in (
        [],
        [[None]],
        [[True]],
        [["3"]],
        [[3.1]],
        [[3.0, 0]],
        [[1], [1]],
        [[Decimal("1.2")]],
        [[Decimal("NaN")]],
        [[Decimal("1e1000000")]],
        [[float("inf")]],
        [[float(2**53)]],
        [[10**38]],
        "17",
        [[object()]],
    ):
        with pytest.raises(ValueError):
            integer_cell(rows)


def test_precision_changes_only_two_frozen_percentages():
    from ontaix_engine.analytics.precise_draft import precise_ratio
    from trial.holdout_requests import binding
    from trial.holdout_score import CALLS, records

    ledger = list(records("calls.jsonl", CALLS))
    ends = {e["index"]: e for e in ledger if e["action"] == "end"}
    accepted = 0
    changes = []
    for job in ledger:
        if job["action"] != "start":
            continue
        reply = ends[job["index"]]["reply"]
        sql = reply.get("proposal", reply).get("sql")
        if not sql:
            continue
        accepted += 1
        if precise_ratio(sql, binding(int(job["id"][:2]))) != sql:
            changes.append((job["arm"], job["id"], job["repeat"]))
    assert accepted == 137
    assert changes == [("native", "34-04", False), ("native", "34-04", True)]


def test_rounding_does_not_depend_on_the_decimal_division_scale():
    from ontaix_engine.analytics.precise_draft import precise_ratio
    from trial.holdout_requests import binding

    sql = f"SELECT ROUND(100.0*COUNT_IF(p.hold_line)/NULLIF(COUNT(*),0),0) FROM {_TABLE} p"
    corrected = precise_ratio(sql, binding(34))
    assert " % " in corrected and " AS BIGINT)" in corrected
    assert "ROUND(" not in corrected and corrected.count("COUNT_IF(p.hold_line)") == 2


def test_all_precision_control_runs_remain_separate():
    import json

    from trial.precision_replay import ROOT, replay

    result = replay()
    original, rechecked, rates = result["interrupted"], result["followup"], result["rates"]
    assert original["events"] == 541 and original["timings_ms"]["count"] == 89
    assert original["stopped"] == dict(domain=37, key="37-17", seed=0, interrupted=True, audit=[])
    assert rechecked["summary"] == dict(correct=169, shape=12, wrong_number=22)
    assert rechecked["events"] == 1114 and rechecked["timings_ms"]["count"] == 203
    group = rechecked["items"]
    assert group["34-04/compiled"]["correct"] == 4
    assert group["34-04-repeat/raw"]["correct"] == group["34-05/raw"]["correct"] == 5
    assert group["34-05/window"]["correct"] == 16
    assert group["daily"]["correct"] == group["entity"]["correct"] == 11
    examples = [r for k, r in group.items() if len(k) == 5 and k[2] == "-"]
    assert len(examples) == 17 and all(r["correct"] == 5 for r in examples)
    assert rates["summary"] == dict(correct=48)
    assert rates["timings_ms"]["count"] == 48
    assert result == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "extra",
    [
        dict(answerable=False, missing=["Event Distance"]),
        dict(answerable=1),
        dict(missing=["Event Distance"]),
        dict(window=[]),
        dict(window={}),
    ],
)
def test_window_in_a_refusal_or_incomplete_packet_is_never_an_answer(extra):
    from ontaix_engine.provider_json import complete_proposal

    packet = dict(answerable=True, sql=None, window=_ranking(), missing=[])
    assert not complete_proposal(dict(packet, **extra))
    packet.pop("sql")
    assert not complete_proposal(packet)
