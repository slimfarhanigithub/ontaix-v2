"""Only closed, authorized rate plans may opt in to the wider comparison."""

import pytest

from ontaix_engine.analytics.group_ranking import compile_rank
from ontaix_engine.analytics.wide_ranking import compile_wide_rank, draft_ratio_report
from ontaix_engine.analytics.wide_sums import draft_sum_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.concise_requests import own
from trial.integer_policy import screen
from trial.integer_requests import binding
from trial.meter_reader import Replay
from trial.meter_requests import Source
from trial.rank_controls import AREA, PARENTS, controls
from trial.rank_preflight import Guard


def packet(spec):
    return dict(answerable=True, sql=None, missing=[], window=spec)


def request(d, proposal, *, previous=False, deny=False):
    class Record(Source):
        def __init__(self):
            self.plans: list[str] = []

        def tables(self, refs):
            return Guard(d).tables(refs)

        def plan(self, sql):
            self.plans.append(sql)
            return "veto" if deny else None

    gate = Record()
    question = "Total the report measure for the winning group."
    body = own(dict(question=question, domain=d), weekly=True)
    model = Replay(body, proposal)
    fn = draft_sum_report if previous else draft_ratio_report
    result = fn(question, binding(d), model, gate)
    assert model.used and result.attempts == 1
    return result, gate.plans


@pytest.mark.parametrize("d", [38, 39, 40])
def test_one_exact_plan_per_authorized_input_and_no_loss_of_parent_paths(d):
    r = binding(d)
    for p in controls(d).values():
        old = compile_rank(p, r)
        expected = old
        if p["kind"] == "area_rate":
            expected = compile_wide_rank(p, r)
            assert "CAST(total_n AS BIGINT)" in old
            assert "BIGINT" not in expected and "DOUBLE" not in expected
            assert "total_d>0" in expected and len(expected.encode()) < 12000
            assert screen(expected, d) is None
        result, plans = request(d, packet(p))
        assert isinstance(result, DraftedQuery) and not result.executed_by_engine
        assert plans == [expected] == [result.sql]
        original, plans = request(d, packet(p), previous=True)
        assert isinstance(original, DraftedQuery) and plans == [old] == [original.sql]


@pytest.mark.parametrize(
    "changes",
    [
        dict(score_codes=["H", "H"]),
        dict(score_codes=["X"]),
        dict(score_flag=False),
        dict(numerator_codes=["H", "S"]),
        dict(value_codes=["R'--)"]),
        dict(kind="parent_winners"),
        dict(tie="none"),
        dict(value="secret"),
        dict(best="last"),
        dict(denominator="cents"),
        dict(table="other"),
    ],
)
def test_no_free_filters_or_invalid_subsets(changes):
    plan = dict(AREA, **changes)
    with pytest.raises(ValueError):
        compile_wide_rank(plan, binding(40))
    result, plans = request(40, packet(plan))
    assert isinstance(result, DraftRefused) and result.failed and not plans


@pytest.mark.parametrize(
    "bad",
    [
        dict(sql="SELECT 0"),
        dict(missing=["measure"]),
        dict(answerable=False),
        dict(confidence=True),
        dict(extra=1),
    ],
)
def test_no_ambiguous_envelopes(bad):
    result, plans = request(40, {**packet(AREA), **bad})
    assert isinstance(result, DraftRefused) and result.failed and not plans


def test_precheck_and_planner_veto():
    model = Replay({}, packet(AREA))
    gate = Guard(40)
    result = draft_ratio_report("Net balance at the Museum station", binding(40), model, gate)
    assert isinstance(result, DraftRefused) and result.attempts == 0 and not model.used and not gate.plans
    result, plans = request(40, packet(AREA), deny=True)
    assert (
        isinstance(result, DraftRefused) and result.failed and plans == [compile_wide_rank(AREA, binding(40))]
    )


def test_numerical_sql_refusal_and_parent_inputs_passthrough():
    sql = "SELECT COALESCE(SUM(duration_minutes),0) FROM memory.ops.rental_sessions"
    for d, proposal in [
        (40, dict(answerable=True, missing=[], sql=sql)),
        (40, dict(answerable=False, missing=["fee"], sql=None)),
        (39, packet(PARENTS)),
    ]:
        assert request(d, proposal) == request(d, proposal, previous=True)


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex"])
def test_wide_rank_adapter_retains_sql_and_terminator_veto(arm):
    from trial.candidate_adapter import assess
    from trial.suggestion_catalog import compact

    job = dict(arm=arm, domain=40, question="Report the total at the winning station", skip=None)
    sql = "SELECT COUNT(*) FROM memory.ops.rental_sessions;;"
    for plan in [packet(AREA), dict(answerable=True, sql=sql, missing=[])]:
        text = compact(plan) if arm == "native" or plan["sql"] is None else sql
        peer = None if arm == "native" else dict(sql=text.rstrip(";"))
        payload = dict(choices=[dict(message=dict(role="assistant", content=text), finish_reason="stop")])
        verdict = assess(job, payload, peer, wide_ranks=True)
        if plan["sql"]:
            assert verdict.kind in {"invalid", "blocked"} and not verdict.sql
        else:
            assert verdict.kind == "sql" and verdict.sql == compile_wide_rank(AREA, binding(40))
