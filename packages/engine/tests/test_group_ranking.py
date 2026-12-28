"""Only closed ranking contracts may produce one unexecuted, checked draft."""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.group_ranking import compile_rank, draft_rank_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.integer_policy import screen
from trial.integer_requests import binding, catalog, linked, release
from trial.rank_controls import AREA, PARENTS, controls


class Model:
    def __init__(self, packet):
        self.packet = packet
        self.calls = []

    def complete_json(self, system, user):
        self.calls.append((system, user))
        return self.packet


class Plane:
    def __init__(self, d, denied=False):
        self.d = d
        self.calls = []
        self.denied = denied

    def tables(self, refs):
        return list(catalog(self.d).tables)

    def plan(self, sql):
        self.calls.append(sql)
        return "denied" if self.denied else None

    def profile(self, table):
        pytest.fail("No row profiles")

    def join_profile(self, from_table, from_column, to_table, to_column):
        pytest.fail("No join profiles")


def packet(spec):
    return dict(answerable=True, sql=None, window=spec, missing=[])


@pytest.mark.parametrize("d", [38, 39, 40])
def test_one_complete_proposal(d):
    r = binding(d)
    for spec in controls(d).values():
        sql = compile_rank(spec, r)
        assert not screen(sql, d)
        model = Model(packet(spec))
        plane = Plane(d)
        result = draft_rank_report("Give the whole result for the best eligible group.", r, model, plane)
        assert isinstance(result, DraftedQuery) and result.sql == sql and not result.executed_by_engine
        assert result.attempts == len(model.calls) == 1 and plane.calls == [sql]
        instructions = model.calls[0][0]
        assert "area_rate" in instructions and ("parent_winners" in instructions) == (d == 39)


@pytest.mark.parametrize(
    "changes",
    [
        dict(score_codes=["H", "H"]),
        dict(score_codes="H"),
        dict(numerator_codes=["H", "R"]),
        dict(numerator_codes=["X"]),
        dict(score_codes=["R') OR TRUE --"]),
        dict(score_flag=True),
        dict(best="average"),
        dict(kind="other"),
        dict(value_codes=["X"]),
        dict(value_codes=["H", "H"]),
        dict(denominator="cents"),
        dict(tie="arbitrary"),
        dict(value="secret"),
        dict(table="not_authorized"),
        dict(extra="SELECT 0"),
        dict(numerator=True),
        dict(score_flag=None),
    ],
)
def test_no_free_identifiers_expressions_or_ambiguous_subsets(changes):
    plan = dict(AREA, **changes)
    with pytest.raises(ValueError):
        compile_rank(plan, binding(40))
    plane = Plane(40)
    result = draft_rank_report("Report the top group", binding(40), Model(packet(plan)), plane)
    assert isinstance(result, DraftRefused) and result.failed and not plane.calls


@pytest.mark.parametrize(
    "spec",
    [
        dict(PARENTS, value="cents"),
        dict(PARENTS, tie="first"),
        dict(PARENTS, score="parent_cents"),
        dict(PARENTS, score_codes=["X"]),
        dict(PARENTS, score_codes=["I", "I"]),
        dict(PARENTS, where="all"),
    ],
)
def test_parent_contract(spec):
    with pytest.raises(ValueError):
        compile_rank(spec, linked(39))


def test_revalidate_both_bindings():
    with pytest.raises(ValueError):
        compile_rank(PARENTS, release(40))
    with pytest.raises(ValueError):
        compile_rank(AREA, release(40).model_copy(update={"table": "memory.ops.bad table"}))
    with pytest.raises(ValueError):
        compile_rank(PARENTS, linked(39).model_copy(update={"parent_table": "memory.ops.other"}))
    with pytest.raises(ValueError):
        compile_rank(PARENTS, linked(39).model_copy(update={"catalog": catalog(40)}))


@pytest.mark.parametrize(
    "bad",
    [
        dict(sql="SELECT 0"),
        dict(sql=""),
        dict(answerable=False),
        dict(missing=["amount"]),
        dict(confidence=True),
        dict(confidence=-0.1),
        dict(confidence=2),
        dict(error="no"),
        dict(figure=0),
        dict(answer=1),
        dict(SQL_CODE="SELECT 5"),
        dict(rank=AREA),
        dict(window={}),
        dict(window=True),
        dict(window=None),
        dict(Window=AREA),
        dict(executed_by_engine=True),
    ],
)
def test_competing_or_invalid_responses_are_not_planned(bad):
    model = Model(dict(packet(AREA), **bad))
    plane = Plane(40)
    result = draft_rank_report("Select one group", binding(40), model, plane)
    assert isinstance(result, DraftRefused) and result.failed and not plane.calls
    assert len(model.calls) == 1


@pytest.mark.parametrize("missing", ["sql", "answerable", "missing", "window"])
def test_rank_requires_the_complete_response(missing):
    data = packet(AREA)
    del data[missing]
    plane = Plane(40)
    result = draft_rank_report("Select one group", binding(40), Model(data), plane)
    assert isinstance(result, DraftRefused) and result.failed and not plane.calls


def test_precheck_and_planner_veto():
    plane = Plane(40, denied=True)
    model = Model(packet(AREA))
    result = draft_rank_report("Net balance at the Museum station", binding(40), model, plane)
    assert isinstance(result, DraftRefused) and result.attempts == 0 and not model.calls and not plane.calls
    result = draft_rank_report("Total at the top station", binding(40), model, plane)
    assert isinstance(result, DraftRefused) and result.failed and len(model.calls) == len(plane.calls) == 1


@pytest.mark.parametrize(
    "data",
    [
        dict(answerable=True, sql="SELECT COUNT(*) FROM memory.ops.rental_sessions"),
        dict(answerable=False, missing=["fee"]),
        dict(answerable=False, missing=["fee"], sql=""),
        dict(answerable=False, missing=["fee"], sql="SELECT 0"),
    ],
)
def test_sql_and_refusal_require_explicit_fields(data):
    plane = Plane(40)
    result = draft_rank_report("Give the total", binding(40), Model(data), plane)
    assert isinstance(result, DraftRefused) and result.failed and not plane.calls


def test_other_paths_still_available():
    from ontaix_engine.analytics.ranked_window import compile_window

    r = release(40)
    plane = Plane(40)
    plan = dict(
        group="area",
        days=4,
        score="cents",
        score_codes=[],
        value="quantity",
        value_codes=["R"],
        best="min",
        tie="latest",
    )
    sql = "SELECT COUNT(*) FROM memory.ops.rental_sessions"
    for prop, want in [
        (packet(plan), compile_window(plan, r)),
        (dict(answerable=True, sql=sql, missing=[]), sql),
    ]:
        result = draft_rank_report("Give the total", r, Model(prop), plane)
        assert isinstance(result, DraftedQuery) and result.sql == want == plane.calls[-1]
    result = draft_rank_report(
        "Find the fee", r, Model(dict(answerable=False, sql=None, missing=["fee"])), plane
    )
    assert isinstance(result, DraftRefused) and result.missing == ("fee",) and len(plane.calls) == 2
