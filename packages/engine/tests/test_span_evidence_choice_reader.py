"""The candidate reader and its path: the canonical sentence of a plan, the hard evidence, the
offer and its order, the cap, and what stays as the evidence path decides it.

The candidate reader lists the plans of the evidence family that fit the hard evidence of a
question the strict reader refuses. Each plan carries one sentence built from the plan alone, and
two different plans never read the same. One to eight candidates are one bounded choice and the
skip; more than eight are the skip alone.
"""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import _checked
from tests.test_span_evidence_breadth import RELEASES, SETS
from trial import span_evidence, span_evidence_choice, span_evidence_choice_path, span_evidence_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_evidence_choice import Hard
from trial.span_evidence_plans import lower, view
from trial.span_evidence_render import render
from trial.span_staged_eval import detail, execute
from trial.span_staged_spec import ALL, Rows, Spec
from trial.suggestion_catalog import compact

WEATHER = _checked(binding(53))
MAINTENANCE = _checked(binding(52))
assert isinstance(WEATHER, EventRelease) and isinstance(MAINTENANCE, RelatedRelease)
CASES = {c.key: c for cases in SETS.values() for c in cases}

D = Rows(states=frozenset({"D"}))
LEAK = Rows(states=frozenset({"W"}))
DONE = Rows(states=frozenset({"C"}))


def _bounded(op: str) -> Rows:
    return Rows(states=frozenset({"D"}), bounds=(("units", op, 10),))


def _dated(first: str, last: str) -> Rows:
    return Rows(states=frozenset({"D"}), days=((first, "2024-01-01"), (last, "2024-03-31")))


WEATHER_PLANS = [
    Spec(ALL, None, None, (), ("rows", D)),
    *(Spec(ALL, None, None, (), ("rows", _bounded(op))) for op in ("ge", "gt", "le", "lt", "eq", "ne")),
    Spec(ALL, None, None, (), ("sum", "cents", D)),
    Spec(ALL, None, None, (), ("sum", "units", D)),
    Spec(ALL, None, None, (), ("entities", D)),
    Spec(ALL, None, None, (), ("days", D)),
    Spec(ALL, None, None, (), ("span", D)),
    Spec(ALL, None, None, (), ("rows", _dated("ge", "le"))),
    Spec(ALL, None, None, (), ("rows", _dated("gt", "lt"))),
    Spec(ALL, None, None, (), ("rows", _dated("ge", "lt"))),
    Spec(ALL, None, None, (), ("rows", Rows(weekdays=frozenset({6, 7})))),
    Spec(ALL, None, None, (), ("rows", Rows(weekdays=frozenset({6})))),
    Spec(ALL, None, None, (), ("rows", Rows(flag=True))),
    Spec(ALL, None, None, (), ("rows", Rows(flag=False))),
    Spec(ALL, None, None, (), ("rows", Rows(no_states=frozenset({"D"})))),
    Spec(ALL, None, None, (), ("rows", Rows(states=frozenset({"D", "W"})))),
    Spec(ALL, None, None, (), ("rows", Rows(areas=frozenset({"Dune"})))),
    Spec(ALL, None, None, (), ("rows", Rows(areas=frozenset({"Dune", "Marsh"})))),
    Spec(ALL, "entity", None, ((("rows", D), "ge", 2),), ("groups",)),
    Spec(ALL, "entity", None, ((("rows", D), "gt", 2),), ("groups",)),
    Spec(ALL, "entity", None, ((("rows", D), "eq", 0),), ("groups",)),
    Spec(ALL, "entity", None, ((("rows", D), "ge", 2),), ("rows", ALL)),
    Spec(ALL, "entity", None, ((("rows", D), "ge", 2),), ("sum", "cents", ALL)),
    Spec(ALL, "entity", None, ((("sum", "cents", ALL), "gt", 0),), ("groups",)),
    Spec(ALL, "entity", None, ((("versus", ("rows", D), ("rows", LEAK)), "gt", 0),), ("groups",)),
    Spec(ALL, "entity", None, ((("versus", ("rows", D), ("rows", LEAK)), "ge", 0),), ("groups",)),
    Spec(ALL, "entity", ("rows", D), (), ("peak", "max")),
    Spec(ALL, "entity", ("rows", D), (), ("peak", "min")),
    Spec(ALL, "entity", ("rows", D), ((("rows", D), "ge", 1),), ("peak", "min")),
    Spec(ALL, "entity", ("span", D), (), ("peak", "max")),
    Spec(ALL, "entity", ("rows", D), (), ("spread",)),
    Spec(ALL, "entity", ("rows", D), (), ("spread", "present")),
    Spec(ALL, "area", ("rows", D), (), ("spread",)),
    Spec(ALL, "area", ("rows", D), (), ("spread", "present")),
    Spec(ALL, "area", ("sum", "cents", D), (), ("spread",)),
    Spec(ALL, "area", ("rows", D), (), ("peak", "max")),
    Spec(ALL, "area", ("rows", D), (), ("peak", "min")),
    Spec(ALL, "area", ("rows", D), (), ("peak", "min", "present")),
    Spec(ALL, "area", ("entities", D), (), ("spread",)),
    Spec(ALL, "area", None, ((("rows", D), "ge", 3),), ("groups",)),
    Spec(ALL, "area", None, ((("rows", D), "gt", 3),), ("groups",)),
    Spec(ALL, "area", None, ((("sum", "cents", ALL), "gt", 0),), ("rows", D)),
    Spec(ALL, None, None, (), ("gap", "rows", None, D, "areas", "Dune", "Marsh")),
    Spec(ALL, None, None, (), ("gap", "rows", None, D, "areas", "Marsh", "Dune")),
    Spec(ALL, None, None, (), ("gap", "rows", None, ALL, "states", "D", "W")),
    Spec(ALL, None, None, (), ("gap", "sum", "cents", ALL, "areas", "Dune", "Marsh")),
    Spec(ALL, "day", ("rows", D), (), ("peak", "max")),
    Spec(ALL, "day", ("entities", D), (), ("peak", "max")),
    Spec(ALL, None, ("pause", D), (), ("peak", "max")),
    Spec(ALL, "entity", ("pause", D), (), ("peak", "max")),
    Spec(ALL, "area", ("rows", D), (), ("top", "asc", ("rows", ALL))),
    Spec(ALL, "area", ("rows", D), (), ("top", "desc", ("rows", ALL))),
    Spec(ALL, "area", ("rows", D), (), ("top", "asc", ("sum", "cents", ALL))),
    Spec(ALL, "entity", ("rows", D), (), ("top", "asc", ("rows", ALL))),
    Spec(ALL, "entity", ("rows", D), (), ("top", "desc", ("rows", ALL))),
    Spec(ALL, "area", ("sum", "cents", ALL), (), ("top", "asc", ("rows", ALL), "max")),
    Spec(ALL, "area", ("sum", "cents", ALL), (), ("top", "asc", ("rows", ALL), "min")),
]
MAINTENANCE_PLANS = [
    Spec(ALL, "region", ("budget",), (), ("spread",)),
    Spec(ALL, "region", ("parents",), (), ("spread",)),
    Spec(ALL, "region", ("rows", DONE), (), ("spread",)),
    Spec(ALL, "region", ("entities", DONE), (), ("spread",)),
    Spec(ALL, None, None, (), ("pspan",)),
    Spec(Rows(zones=frozenset({"Basin"})), None, None, (), ("pspan",)),
    Spec(ALL, "entity", None, ((("budget",), "gt", 0),), ("groups",)),
    Spec(ALL, "entity", None, ((("rows", DONE), "ge", 2),), ("budget",)),
    Spec(ALL, "entity", None, ((("rows", DONE), "ge", 2),), ("groups",)),
    Spec(Rows(zones=frozenset({"Basin"})), "entity", None, ((("rows", DONE), "ge", 2),), ("groups",)),
    Spec(ALL, "entity", None, ((("versus", ("sum", "cents", ALL), ("budget",)), "gt", 0),), ("groups",)),
    Spec(ALL, "entity", ("budget",), (), ("peak", "max")),
    Spec(ALL, None, None, (), ("rows", Rows(states=frozenset({"C"}), zones=frozenset({"Basin"})))),
    Spec(ALL, None, None, (), ("gap", "rows", None, ALL, "zones", "Basin", "Heath")),
]


def _verified(spec: Spec, r) -> span_evidence.Option:
    typed = lower(spec, r)
    option = span_evidence._verified("How many?", r, spec, typed)
    assert option is not None, spec
    return option


@pytest.mark.parametrize("r, plans", [(WEATHER, WEATHER_PLANS), (MAINTENANCE, MAINTENANCE_PLANS)])
def test_different_plans_render_differently(r, plans: list[Spec]) -> None:
    options = [_verified(spec, r) for spec in plans]
    assert len({compact(o.typed) for o in options}) == len(plans)
    texts = [render(spec, r) for spec in plans]
    assert len(set(texts)) == len(texts), [t for t in texts if texts.count(t) > 1]


def test_a_condition_of_the_scope_and_the_same_condition_on_each_quantity_are_one_plan() -> None:
    scoped = Spec(D, "entity", None, ((("rows", ALL), "eq", 0),), ("groups",))
    inside = Spec(ALL, "entity", None, ((("rows", D), "eq", 0),), ("groups",))
    assert compact(lower(scoped, WEATHER)) == compact(lower(inside, WEATHER))
    assert render(scoped, WEATHER) == render(inside, WEATHER)


def test_the_sentence_states_each_edge_in_words() -> None:
    words = {
        "ge": "at least 10",
        "gt": "more than 10",
        "le": "at most 10",
        "lt": "less than 10",
        "eq": "exactly 10",
        "ne": "other than 10",
    }
    for op, text in words.items():
        assert text in render(Spec(ALL, None, None, (), ("rows", _bounded(op))), WEATHER)
    closed = render(Spec(ALL, None, None, (), ("rows", _dated("ge", "le"))), WEATHER)
    open_ = render(Spec(ALL, None, None, (), ("rows", _dated("gt", "lt"))), WEATHER)
    assert "on or after 2024-01-01" in closed and "on or before 2024-03-31" in closed
    assert "after 2024-01-01" in open_ and "before 2024-03-31" in open_ and "on or" not in open_


def test_the_sentence_states_sign_distinct_zero_fill_and_ties() -> None:
    assert "signed sum (negative values lower it)" in render(
        Spec(ALL, None, None, (), ("sum", "cents", D)), WEATHER
    )
    assert "distinct weather station" in render(Spec(ALL, None, None, (), ("entities", D)), WEATHER)
    assert "each row counted" in render(Spec(ALL, None, None, (), ("rows", D)), WEATHER)
    filled = render(Spec(ALL, "area", ("rows", D), (), ("spread",)), WEATHER)
    present = render(Spec(ALL, "area", ("rows", D), (), ("spread", "present")), WEATHER)
    assert "without such rows counts 0" in filled and "only a network_name with at least one" in present
    first = render(Spec(ALL, "area", ("rows", D), (), ("top", "asc", ("rows", ALL))), WEATHER)
    last = render(Spec(ALL, "area", ("rows", D), (), ("top", "desc", ("rows", ALL))), WEATHER)
    assert "the first network_name in alphabetical order" in first and "the last" in last


def test_the_sentence_is_built_from_the_plan_and_not_from_the_question() -> None:
    spec = Spec(ALL, None, None, (), ("rows", _bounded("ge")))
    one = span_evidence._verified("How many Drift checks?", WEATHER, spec, lower(spec, WEATHER))
    two = span_evidence._verified("Count Drift rows of 10 or more.", WEATHER, spec, lower(spec, WEATHER))
    assert one is not None and two is not None
    assert render(one.spec, WEATHER) == render(two.spec, WEATHER)
    assert "Drift checks" not in render(spec, WEATHER)


def test_a_plan_uses_the_hard_evidence_only_when_it_holds_every_value() -> None:
    spec = Spec(ALL, None, None, (), ("rows", _bounded("ge")))
    seen = view(spec, WEATHER)
    assert span_evidence_choice.uses(seen, Hard(states=frozenset({"D"}), numbers=frozenset({10})), WEATHER)
    assert not span_evidence_choice.uses(seen, Hard(numbers=frozenset({3})), WEATHER)
    assert not span_evidence_choice.uses(seen, Hard(states=frozenset({"W"})), WEATHER)
    assert not span_evidence_choice.uses(seen, Hard(areas=frozenset({"Dune"})), WEATHER)
    assert not span_evidence_choice.uses(seen, Hard(fields=frozenset({"cents"})), WEATHER)
    grouped = view(Spec(ALL, "area", ("rows", D), (), ("spread",)), WEATHER)
    assert span_evidence_choice.uses(grouped, Hard(areas=frozenset({"Dune", "Marsh"})), WEATHER)


def test_a_number_of_a_clarification_is_not_required_and_one_of_the_main_content_is() -> None:
    question = "How many Drift checks have a reading count of at least 10 (10 counts, 9 does not)?"
    clauses, _ = span_evidence_choice.parts(question, WEATHER)
    need = span_evidence_choice.hard(clauses)
    assert 10 in need.numbers and 9 not in need.numbers
    found = span_evidence_choice.read(question, WEATHER)
    assert span_evidence.read(question, WEATHER).stage == "refused"
    assert found.stage == "candidates" and found.found >= 1
    rows = [detail(1, "2024-01-01", "D", "Dune", n) for n in (9, 10, 11)]
    assert any(execute(o.sql, WEATHER, rows) == 2 for o in found.options)


def test_a_worked_example_is_not_read_and_its_values_are_not_required() -> None:
    question = (
        "What is the longest gap in days between two consecutive Drift check days? For example, checks "
        "on 3 and 10 March make a gap of 7."
    )
    clauses, _ = span_evidence_choice.parts(question, WEATHER)
    assert any(c.example for c in clauses)
    need = span_evidence_choice.hard(clauses)
    assert 7 not in need.numbers and not need.days
    assert span_evidence_choice._example(next(c for c in clauses if c.example).tokens)


def test_candidates_are_ordered_by_a_stable_key_of_the_plan() -> None:
    case = CASES["F52b-1"]
    r = RELEASES[case.release]
    found = span_evidence_choice.read(case.question, r)
    assert found.stage == "candidates" and len(found.options) == 5
    again = span_evidence_choice._ordered(case.question, r, list(reversed(found.options)))
    assert again == found.options
    body = span_evidence_choice_path.request(case.question, r)
    (choice,) = [b for b in body["response_schema"]["oneOf"] if "choice" in b.get("properties", {})]
    enum = choice["properties"]["choice"]["enum"]
    assert enum == sorted(enum) and len(enum) == 5
    lines = body["messages"][-1]["content"].split("Options\n", 1)[1].split("\n\n", 1)[0].split("\n")
    assert [line.split(": ", 1)[1] for line in lines] == [o.text for o in found.options]


def _reply(**obj) -> dict:
    return payload(compact(obj))


def test_each_candidate_decides_its_own_statement_and_the_skip_computes_nothing() -> None:
    case = CASES["F52b-1"]
    r = RELEASES[case.release]
    found = span_evidence_choice.read(case.question, r)
    assert span_evidence_choice_path.kind(case.question, r) == "span"
    body = span_evidence_choice_path.request(case.question, r)
    forms = body["response_schema"]["oneOf"]
    assert [sorted(f["properties"]) for f in forms] == [["choice"], ["skip"]]
    statements = set()
    for identity in forms[0]["properties"]["choice"]["enum"]:
        decided = span_evidence_choice_path.decide(case.question, _reply(choice=identity), r)
        chosen = span_evidence_choice_path.program(case.question, _reply(choice=identity), r)
        assert decided.kind == "sql" and chosen is not None
        assert chosen["roles"]["source"] == "candidates" and chosen["roles"]["exact"] == "no"
        statements.add(decided.sql)
    assert statements == {o.sql for o in found.options}
    skipped = span_evidence_choice_path.decide(case.question, _reply(skip=True), r)
    assert (
        skipped.kind != "sql"
        and span_evidence_choice_path.program(case.question, _reply(skip=True), r) is None
    )
    assert span_evidence_choice_path.audit(case.question, r)["choice"]["found"] == 5


def test_more_candidates_than_the_cap_offer_the_skip_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    case = CASES["F52b-1"]
    r = RELEASES[case.release]
    monkeypatch.setattr(span_evidence_choice, "MAX_CANDIDATES", 4)
    monkeypatch.setattr(span_evidence_choice, "_CACHE", {})
    found = span_evidence_choice.read(case.question, r)
    assert found.stage == "over" and found.found == 5 and not found.options
    body = span_evidence_choice_path.request(case.question, r)
    assert [sorted(b["properties"]) for b in body["response_schema"]["oneOf"]] == [["skip"]]
    assert span_evidence_choice_path.kind(case.question, r) == "refused"
    decided = span_evidence_choice_path.decide(case.question, _reply(skip=True), r)
    assert decided.kind != "sql" and decided.sql is None
    assert span_evidence_choice_path.program(case.question, _reply(skip=True), r) is None
    assert span_evidence_choice_path.audit(case.question, r)["choice"]["over"] is True


def test_a_question_the_strict_reader_settles_is_offered_the_same_plans() -> None:
    case = CASES["A51-1"]
    r = RELEASES[case.release]
    strict = span_evidence.read(case.question, r)
    found = span_evidence_choice.read(case.question, r)
    assert strict.stage == "single" and found.stage == "strict"
    assert [o.sql for o in found.options] == [o.sql for o in strict.options]
    ours = span_evidence_choice_path.request(case.question, r)["response_schema"]
    theirs = span_evidence_path.request(case.question, r)["response_schema"]
    assert ours == theirs
    identity = ours["oneOf"][0]["properties"]["choice"]["enum"][0]
    decided = span_evidence_choice_path.decide(case.question, _reply(choice=identity), r)
    assert decided == span_evidence_path.decide(case.question, _reply(choice=identity), r)
    chosen = span_evidence_choice_path.program(case.question, _reply(choice=identity), r)
    assert chosen is not None and chosen["roles"]["source"] == "evidence"


@pytest.mark.parametrize("key", ["A51-5", "A51-4", "B81-4"])
def test_a_question_without_candidates_is_what_the_evidence_path_makes_of_it(key: str) -> None:
    case = CASES[key]
    r = RELEASES[case.release]
    assert span_evidence_choice.read(case.question, r).stage in ("missing", "empty")
    assert span_evidence_choice_path.request(case.question, r) == span_evidence_path.request(case.question, r)
    assert span_evidence_choice_path.kind(case.question, r) == span_evidence_path.kind(case.question, r)
    reply = _reply(skip=True)
    assert span_evidence_choice_path.decide(case.question, reply, r) == span_evidence_path.decide(
        case.question, reply, r
    )


@pytest.mark.parametrize(
    "question",
    [
        "How many Drift checks were made in the Foothills network?",
        "How many Drift checks were made last month?",
        "",
    ],
)
def test_a_question_the_span_path_keeps_is_kept(question: str) -> None:
    assert span_evidence_choice_path.request(question, WEATHER) == span_evidence_path.request(
        question, WEATHER
    )
    assert span_evidence_choice_path.kind(question, WEATHER) == span_evidence_path.kind(question, WEATHER)


@pytest.mark.parametrize("response", [None, "", "choice", 7, [], {"choice": 1}, {"content": None}])
def test_a_reply_that_is_no_payload_computes_nothing_and_raises_nothing(response: object) -> None:
    case = CASES["F52b-1"]
    r = RELEASES[case.release]
    decided = span_evidence_choice_path.decide(case.question, response, r)
    assert decided.kind != "sql" and decided.sql is None
    assert span_evidence_choice_path.program(case.question, response, r) is None
