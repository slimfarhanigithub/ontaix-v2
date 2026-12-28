"""An entity can place on several lists, yet contribute only once."""

import pytest

from ontaix_engine.analytics.concise_draft import draft_concise_report
from ontaix_engine.analytics.entity_ranking import compile_entity_ranking
from ontaix_engine.analytics.scoped_labels import checked_labels
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.candidate_adapter import assess
from trial.contributor_study import bank, old, prior_screen, screen
from trial.integer_requests import ARMS
from trial.rank_preflight import Guard
from trial.suggestion_catalog import compact

PLAN = dict(
    kind="entity_rank",
    by="area",
    score="quantity",
    codes=[],
    flag="clear",
    best="max",
    tie="competition",
    k=3,
    places="one",
    elsewhere="set",
    value="entities",
)


def packet(p):
    return dict(answerable=True, sql=None, window=p, missing=[])


@pytest.mark.parametrize("d", range(34, 41))
@pytest.mark.parametrize(
    "tie,best,value",
    [
        ("id", "min", "quantity"),
        ("competition", "max", "entities"),
        ("dense", "min", "cents"),
        ("id", "max", "count"),
    ],
)
def test_one_pass_on_approved_views(d, tie, best, value):
    r = bank(d).binding(d)
    source = bank(d).release(d).table
    sql = compile_entity_ranking(dict(PLAN, tie=tie, best=best, value=value), r)
    assert sql.count(source) == 1 and "JOIN" not in sql
    assert checked_labels(sql, r) == sql
    gate = prior_screen if d in old.DOMAINS else screen
    assert gate(sql, d) is None


@pytest.mark.parametrize(
    "bad",
    [
        dict(kind="other"),
        dict(by="zone"),
        dict(score="cost"),
        dict(codes="A"),
        dict(codes=["H", "H"]),
        dict(codes=["Z"]),
        dict(codes=["R'); SELECT 0"]),
        dict(k=0),
        dict(k=-1),
        dict(k=True),
        dict(k=1.5),
        dict(k="3"),
        dict(k=2**63),
        dict(places=1),
        dict(elsewhere=True),
        dict(tie="auto"),
        dict(best="any"),
        dict(value="parent_cents"),
        dict(table="public.other"),
        dict(flag=None),
    ],
)
def test_never_coerce_or_add_options(bad):
    with pytest.raises(ValueError):
        compile_entity_ranking(dict(PLAN, **bad), bank(40).binding(40))


@pytest.mark.parametrize("field", PLAN)
def test_no_guessed_defaults(field):
    p = dict(PLAN)
    del p[field]
    with pytest.raises(ValueError):
        compile_entity_ranking(p, bank(40).binding(40))


class Model:
    def __init__(self, body):
        self.body = body
        self.calls = 0

    def complete_json(self, system, user):
        self.calls += 1
        assert system.count('"kind":"entity_rank"') == 1
        return self.body


@pytest.mark.parametrize(
    "bad",
    [
        dict(packet(PLAN), sql="SELECT 0"),
        dict(packet(PLAN), answerable=False),
        dict(packet(PLAN), figure=1),
        dict(packet(PLAN), confidence=1.01),
        dict(packet(PLAN), missing=["fee"]),
        packet(dict(PLAN, k=0)),
        {k: v for k, v in packet(PLAN).items() if k != "sql"},
    ],
)
def test_reject_bad_response_before_planning(bad):
    source = Guard(39)
    model = Model(bad)
    result = draft_concise_report(
        "Count consignments", bank(39).binding(39), model, source, entity_ranks=True
    )
    assert isinstance(result, DraftRefused) and result.failed and not source.plans and model.calls == 1


def test_location_precheck_and_one_plan():
    r = bank(39).binding(39)
    source = Guard(39)
    model = Model(packet(PLAN))
    skip = draft_concise_report("Count at Calder quay", r, model, source, entity_ranks=True)
    assert skip.attempts == 0 and not model.calls and not source.plans
    result = draft_concise_report("Count consignments", r, model, source, entity_ranks=True)
    assert isinstance(result, DraftedQuery) and not result.executed_by_engine
    assert result.attempts == model.calls == 1 and source.plans == [result.sql] == [
        compile_entity_ranking(PLAN, r)
    ]


@pytest.mark.parametrize("arm", ARMS)
def test_common_format_exposes_plan_only_when_enabled(arm):
    job = dict(question="Count all entries", arm=arm, domain=39, skip=None)
    raw = compact(packet(PLAN))
    body = {"choices": [dict(finish_reason="stop", message=dict(role="assistant", content=raw))]}
    parsed = None if arm == "native" else dict(sql=raw)
    assert assess(job, body, parsed, concise=True).kind == "blocked"
    new = assess(job, body, parsed, concise=True, entity_ranks=True)
    assert new.kind == "sql" and new.attempted and new.proposed == raw
    assert new.sql == compile_entity_ranking(PLAN, bank(39).binding(39))


def test_distinct_tie_semantics_and_score_eligibility():
    from trial.entity_reference import python, sqlite

    rows = [(i, i, "2032-01-01", "H", x, 11, "check", "A", False) for i, x in enumerate((10, 10, 8, 8, 7, 0))]
    rows.append((99, 99, "2032-01-01", "H", 100, 11, "HOLD", "A", True))
    for compute in (python, sqlite):
        p = dict(PLAN, places="any", elsewhere="none")
        assert [compute(dict(p, tie=t), rows) for t in ("id", "competition", "dense")] == [3, 4, 5]
        assert compute(dict(p, k=9999), rows) == 6
        assert compute(dict(p, k=1, best="min"), rows) == 1


def test_reporting_counts_all_rows_once_and_disjoint_activity():
    from trial.entity_reference import python, sqlite

    rows = [
        (1, 9, "2032-01-01", "H", 5, 40, "ok", "A", False),
        (2, 9, "2032-01-01", "H", 6, -1, "ok", "B", False),
        (3, 9, "2032-01-01", "S", 7, -2, "HOLD", "A", True),
        (4, 8, "2032-01-01", "H", 0, 15, "ok", "B", False),
    ]
    p = dict(PLAN, k=1, places="multiple", value="cents")
    for compute in (python, sqlite):
        assert compute(p, rows) == 0
        assert compute(dict(p, elsewhere="none"), rows) == 37
        extra = [(5, 9, "2032-01-01", "H", 5, 12, "HOLD", "C", True)]
        assert compute(p, rows + extra) == 49


def test_reconcile_original_answers():
    from trial.entity_study import targets
    from trial.holdout_truth import answers

    for d, q, name in [(34, 17, "any_code"), (36, 5, "other_group")]:
        expected = answers(dict(id=f"{d}-{q:02}", domain=d))
        assert [targets(d, s)[name] for s in range(5)] == expected


def test_boundary_views_and_reference_agreement():
    from random import Random

    from trial.entity_reference import python, sqlite
    from trial.entity_study import populations

    rng = Random(170501)
    for d, seed, fn in populations():
        data, _ = fn(d, seed)
        detail = data[-1]
        r = bank(d).release(d)
        assert all(row[7] in r.permitted_areas for row in detail)
        if seed >= 6:
            assert all(row[1] not in (801, 999) and row[4] < 2**60 for row in detail)
        codes = [c for _, c in r.states]
        for _ in range(18):
            p = dict(
                PLAN,
                by=rng.choice(["area", "code"]),
                score=rng.choice(["quantity", "cents", "count"]),
                codes=rng.sample(codes, rng.randint(0, len(codes))),
                flag=rng.choice(["set", "clear", "any"]),
                best=rng.choice(["min", "max"]),
                tie=rng.choice(["id", "dense", "competition"]),
                k=rng.randint(1, 6),
                places=rng.choice(["any", "one", "multiple"]),
                elsewhere=rng.choice(["none", "any", "set", "clear"]),
                value=rng.choice(["count", "entities", "quantity", "cents"]),
            )
            assert python(p, detail) == sqlite(p, detail)


@pytest.mark.parametrize("d,name,key", [(34, "34-17", "any_code"), (36, "36-05", "other_group")])
def test_old_question_reaches_exactly_one_checked_plan(d, name, key):
    from trial.entity_study import controls, plans

    job = next(j for j in old.schedule() if j["arm"] == "native" and j["id"] == name)
    seen = []

    class Plane(old.Scoped):
        def plan(self, sql):
            seen.append(sql)
            return None

    r = old.binding(d)
    model = Model(packet(controls(d)[key]))
    result = draft_concise_report(job["question"], r, model, Plane(d), entity_ranks=True)
    assert isinstance(result, DraftedQuery) and not result.executed_by_engine
    assert model.calls == result.attempts == 1 and seen == [plans(d)[key]] == [result.sql]


def test_an_unexpected_system_instruction_is_never_replaced():
    from ontaix_engine.analytics.concise_draft import _Concise
    from ontaix_engine.native.chat_model import ChatModelError

    model = Model(packet(PLAN))
    wrapped = _Concise(model, old.binding(36), entity_ranks=True)
    with pytest.raises(ChatModelError):
        wrapped.complete_json("Unrecognized instructions", "Rank entities")
    assert model.calls == 0
