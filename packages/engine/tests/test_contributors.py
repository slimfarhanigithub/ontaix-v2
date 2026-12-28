"""Exact fractions of positive signed balances, per approved grain."""

import pytest

from ontaix_engine.analytics.contributors import compile_contributors, draft_contributor_report
from ontaix_engine.analytics.scoped_labels import checked_labels
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial import holdout_requests as old
from trial import integer_requests as current
from trial.holdout_policy import screen as previous
from trial.integer_policy import screen

PLAN = dict(kind="contributors", by="area", period="month", measure="cents", codes=[], flag="any", n=4, d=5)


@pytest.mark.parametrize("d", range(34, 41))
@pytest.mark.parametrize(
    "by,period",
    [
        ("all", "all"),
        ("area", "week"),
        ("code", "year"),
        ("area", "quarter"),
        ("code", "day"),
        ("area", "month"),
    ],
)
def test_valid_release_and_scalar_gates(d, by, period):
    bank = old if d < 38 else current
    guard = previous if d < 38 else screen
    r = bank.binding(d)
    sql = compile_contributors(dict(PLAN, by=by, period=period), r)
    assert guard(sql, d) is None and checked_labels(sql, r) == sql
    assert " / " not in sql and "DOUBLE" not in sql


@pytest.mark.parametrize(
    "changes",
    [
        dict(kind="other"),
        dict(n=0),
        dict(n=True),
        dict(n=1.0),
        dict(n=6),
        dict(d=0),
        dict(d=1_000_001),
        dict(d="5"),
        dict(n=-1),
        dict(period="hour"),
        dict(by="zone"),
        dict(by="area; SELECT 1"),
        dict(codes=["R", "R"]),
        dict(codes=["?"]),
        dict(codes="R"),
        dict(flag=True),
        dict(extra="x"),
        dict(table="memory.ops.secret"),
        dict(measure="amount"),
    ],
)
def test_closed_inputs(changes):
    with pytest.raises(ValueError):
        compile_contributors(dict(PLAN, **changes), current.binding(40))


@pytest.mark.parametrize("missing", PLAN)
def test_no_guessed_defaults(missing):
    data = dict(PLAN)
    del data[missing]
    with pytest.raises(ValueError):
        compile_contributors(data, current.binding(40))


class Model:
    def __init__(self, p):
        self.payload = p
        self.calls = 0

    def complete_json(self, system, user):
        self.calls += 1
        assert system.count('"kind":"contributors"') == 1
        return self.payload


class Plane:
    def __init__(self, error=None):
        self.plans = []
        self.error = error

    def tables(self, refs):
        return list(current.catalog(40).tables)

    def plan(self, sql):
        self.plans.append(sql)
        return self.error

    def profile(self, table):
        pytest.fail("No row profile")

    def join_profile(self, from_table, from_column, to_table, to_column):
        pytest.fail("No join profile")


GOOD = dict(answerable=True, sql=None, window=PLAN, missing=[])


@pytest.mark.parametrize(
    "packet",
    [
        dict(GOOD, window=dict(PLAN, n=0)),
        dict(GOOD, window=dict(PLAN, flag="yes")),
        dict(GOOD, confidence=2),
        dict(GOOD, sql="SELECT 0"),
        dict(GOOD, answerable=False),
        dict(GOOD, missing=["fee"]),
        dict(GOOD, figure=0),
        {k: v for k, v in GOOD.items() if k != "sql"},
    ],
)
def test_mixed_or_invalid_never_plan(packet):
    model = Model(packet)
    source = Plane()
    result = draft_contributor_report("Count enough riders", current.binding(40), model, source)
    assert isinstance(result, DraftRefused) and result.failed and not source.plans and model.calls == 1


@pytest.mark.parametrize("error", [None, "Cannot plan"])
def test_one_plan_with_normal_authorization(error):
    model = Model(GOOD)
    source = Plane(error)
    r = current.binding(40)
    result = draft_contributor_report("How many riders?", r, model, source)
    assert model.calls == result.attempts == 1 and source.plans == [compile_contributors(PLAN, r)]
    if error:
        assert isinstance(result, DraftRefused) and result.failed
    else:
        assert isinstance(result, DraftedQuery) and not result.executed_by_engine


def test_precheck_and_preservation():
    from ontaix_engine.analytics.group_ranking import compile_rank
    from trial.rank_controls import controls

    r = current.binding(40)
    plane = Plane()
    model = Model(GOOD)
    skipped = draft_contributor_report("Count at the Museum station", r, model, plane)
    assert skipped.attempts == 0 and not model.calls and not plane.plans
    q = "SELECT COUNT(*) FROM memory.ops.rental_sessions"
    for payload, want in [
        (dict(answerable=True, sql=q, missing=[]), q),
        (dict(GOOD, window=controls(40)["40-03"]), compile_rank(controls(40)["40-03"], r)),
    ]:
        outcome = draft_contributor_report("Count riders", r, Model(payload), plane)
        assert isinstance(outcome, DraftedQuery) and outcome.sql == want
    assert len(plane.plans) == 2


def test_exact_reach_and_discard_nonpositive_after_totals():
    from trial.contributor_reference import python, sqlite

    rows = [
        (i, m, "2030-12-01", "R", 1, v, None, "A", False)
        for i, (m, v) in enumerate([(1, 80), (2, 30), (2, -10), (3, 4), (3, -4), (4, -200)], start=1)
    ]
    for reference in (python, sqlite):
        assert reference(PLAN, rows) == 1
        assert reference(dict(PLAN, n=800001, d=1000000), rows) == 2
        assert reference(dict(PLAN, n=5, d=5), rows) == 2
        assert reference(PLAN, []) == 0
        assert reference(PLAN, rows[-1:]) == 0


def test_reference_agreement_across_filter_and_group_choices():
    from random import Random

    from trial.contributor_reference import python, sqlite
    from trial.contributor_study import bank, populations

    rng = Random(170014)
    for d, seed, fixture in populations():
        rows = fixture(d, seed)[0][-1]
        codes = [c for _, c in bank(d).release(d).states]
        for _ in range(24):
            p = dict(
                PLAN,
                by=rng.choice(["area", "code", "all"]),
                period=rng.choice(["day", "week", "month", "quarter", "year", "all"]),
                measure=rng.choice(["count", "quantity", "cents"]),
                flag=rng.choice(["set", "clear", "any"]),
                codes=rng.sample(codes, rng.randint(0, len(codes))),
                n=rng.randint(1, 100),
                d=100,
            )
            assert python(p, rows) == sqlite(p, rows)


def test_original_independent_references():
    from trial.contributor_study import targets
    from trial.holdout_truth import answers

    assert [targets(36, s)["monthly"] for s in range(5)] == answers({"domain": 36, "id": "36-11"})
