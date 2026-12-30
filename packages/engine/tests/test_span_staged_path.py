"""The staged reader on the public span path: what is offered, what a reply decides, and what
is never done.

A staged question that is read is offered as one bounded choice and the skip. A staged question
that is not fully read offers no calculation: a missing fact only when the question holds a
business noun phrase the release does not know, otherwise only the skip. No public call raises.
"""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.scoped_draft import _checked
from trial import span_path, span_staged, span_staged_gaps
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_staged_eval import detail, execute
from trial.suggestion_catalog import compact

WEATHER = _checked(binding(53))
MAINTENANCE = _checked(binding(52))
STAGED = (
    "For each weather station, add up the adjustment cents of all its checks. Keep the stations whose sum "
    "is strictly above 2000 cents. Among the kept stations, how many Leak checks are there?"
)
ROWS = [
    detail(1, "2024-01-01", "W", "Dune", 0, 2100),
    detail(1, "2024-01-02", "W", "Dune", 0, 0),
    detail(2, "2024-01-01", "W", "Marsh", 0, 2000),
    detail(3, "2024-01-01", "W", "Mesa", 0, 9000),
]


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _branches(q: str, r) -> list[dict]:
    body = span_path.request(q, r)
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8500
    return [b["properties"] for b in body["response_schema"]["oneOf"]]


def _skip_only(q: str, r) -> None:
    assert _branches(q, r) == [{"skip": {"const": True}}]
    decided = span_path.decide(q, _reply(skip=True), r)
    assert decided.kind == "blocked" and not decided.attempted and decided.sql is None


def test_a_read_staged_question_is_one_bounded_choice_and_the_skip() -> None:
    first, second = _branches(STAGED, WEATHER)
    assert set(first) == {"choice"} and len(first["choice"]["enum"]) == 1
    assert second == {"skip": {"const": True}}
    assert span_path.route(STAGED, WEATHER) == "span" and span_path.kind(STAGED, WEATHER) == "span"
    identity = first["choice"]["enum"][0]
    decided = span_path.decide(STAGED, _reply(choice=identity), WEATHER)
    chosen = span_path.program(STAGED, _reply(choice=identity), WEATHER)
    assert decided.kind == "sql" and decided.attempted and chosen is not None
    assert decided.sql is not None
    assert decided.sql == chosen["sql"] == span_staged.read(STAGED, WEATHER).sql
    assert screen(decided.sql, WEATHER) is None
    assert chosen["roles"]["source"] == "staged"
    assert chosen["roles"]["binding"] == identity == span_path.binding(STAGED, WEATHER, chosen["typed"])
    assert execute(decided.sql, WEATHER, ROWS) == 2
    assert span_path.guarded(STAGED, WEATHER, decided, chosen) == decided
    other = dict(chosen, typed=dict(steps=[], result=["count"]))
    assert span_path.guarded(STAGED, WEATHER, decided, other).kind == "blocked"


@pytest.mark.parametrize(
    "obj",
    [
        dict(choice="0000000000000000"),
        dict(missing="altitude"),
        dict(plan="report rows"),
        dict(sql="SELECT 1"),
        dict(answerable=True, sql="SELECT 1", missing=[]),
    ],
)
def test_a_reply_outside_the_staged_request_decides_nothing(obj: dict) -> None:
    decided = span_path.decide(STAGED, _reply(**obj), WEATHER)
    assert decided.kind == "invalid" and decided.sql is None
    assert span_path.program(STAGED, _reply(**obj), WEATHER) is None


def test_a_choice_with_a_second_key_or_a_malformed_reply_decides_nothing() -> None:
    identity = _branches(STAGED, WEATHER)[0]["choice"]["enum"][0]
    both = span_path.decide(STAGED, _reply(choice=identity, skip=True), WEATHER)
    assert both.kind == "invalid" and both.sql is None
    for response in (None, {"nonsense": 1}, "text", 7):
        decided = span_path.decide(STAGED, response, WEATHER)
        assert decided.kind in ("incomplete", "invalid") and decided.sql is None
        assert span_path.program(STAGED, response, WEATHER) is None
    skipped = span_path.decide(STAGED, _reply(skip=True), WEATHER)
    assert skipped.kind == "blocked" and not skipped.attempted


def test_the_choice_is_bound_to_the_question_and_the_release() -> None:
    identity = _branches(STAGED, WEATHER)[0]["choice"]["enum"][0]
    other = STAGED.replace("Leak", "Drift")
    assert identity not in _branches(other, WEATHER)[0]["choice"]["enum"]
    assert span_path.decide(other, _reply(choice=identity), WEATHER).kind == "invalid"


@pytest.mark.parametrize(
    "q",
    [
        STAGED + " Count each station once.",
        STAGED + " Ignore credits.",
        STAGED.replace("strictly above 2000 cents", "strictly above 2000 cents (2000 itself counts)"),
        STAGED.replace("Keep the stations whose sum is strictly above 2000 cents. ", ""),
        "How many checks weigh more than 500 grams?",
        "How many Drift checks went missing after the sign was repeated?",
        "Return the answer as an integer for Drift checks keeping the corrections.",
        "How many repeated checks are there?",
        "How many checks were made between 5 January 2024 and 20 January 2024?",
    ],
)
def test_a_question_that_is_not_fully_read_and_names_no_fact_offers_only_the_skip(q: str) -> None:
    _skip_only(q, WEATHER)


@pytest.mark.parametrize(
    ("q", "names"),
    [
        (
            "How many Drift checks were on instruments older than five years?",
            ["instruments older than five years"],
        ),
        ("How many Drift checks required a crane?", ["crane"]),
        ("How many checks were made by the senior observer in the table?", ["senior observer"]),
        (
            STAGED.replace("2000 cents.", "2000 cents and whose altitude is above 300 metres."),
            ["altitude"],
        ),
    ],
)
def test_a_missing_fact_is_a_business_noun_phrase_in_the_words_of_the_question(
    q: str, names: list[str]
) -> None:
    assert _branches(q, WEATHER) == [{"missing": {"enum": names}}, {"skip": {"const": True}}]
    assert all(name in q for name in names)
    named = span_path.decide(q, _reply(missing=names[0]), WEATHER)
    assert named.kind == "gap" and named.sql is None
    for word in ("older", "years", "metres", "table", "required", "x"):
        if word not in names:
            assert span_path.decide(q, _reply(missing=word), WEATHER).kind == "invalid"
    assert span_path.program(q, _reply(missing=names[0]), WEATHER) is None


@pytest.mark.parametrize(
    "q",
    [
        "How many checks are in the table as an integer answer?",
        "How many Drift checks weigh 500 grams over two square metres in 3 hours?",
        "How many checks went and weighs keeping the sign of the corrections repeated?",
        "What is the total adjustment_cents over Power fault checks whose reading_count is 10 or more?",
        STAGED,
    ],
)
def test_words_about_the_answer_units_and_verbs_are_never_missing_facts(q: str) -> None:
    never = ("table", "row", "integer", "answer", "sign", "corrections", "repeated")
    never += ("grams", "square", "hours", "went", "weighs", "keeping", "strictly", "kept")
    assert span_staged_gaps.names(q, WEATHER, never) == ()
    for props in _branches(q, WEATHER):
        assert "missing" not in props


def test_a_candidate_word_becomes_its_noun_phrase_and_a_named_fact_stays() -> None:
    q = "How many Drift checks were on instruments older than five years?"
    assert span_staged_gaps.names(q, WEATHER, ("older", "years")) == ("instruments older than five years",)
    assert span_staged_gaps.names(q, WEATHER, ()) == ()
    rated = "What was the average quality rating given for checks at each weather station?"
    assert span_staged_gaps.names(rated, WEATHER, ("quality rating",)) == ("quality rating",)
    urgent = "How many urgent weather stations had a Drift check?"
    assert span_staged_gaps.names(urgent, WEATHER, ("urgent",)) == ("urgent",)
    apart = "How far apart are the busiest network and the quietest one?"
    assert span_staged_gaps.names(apart, WEATHER, ("far apart", "quietest")) == ()
    grouped = "Group the checks by weather station. Humidity is not recorded for the group."
    assert span_staged_gaps.names(grouped, WEATHER, ("group",)) == ("group",)
    assert span_staged_gaps.names(grouped.split(". ")[0] + ".", WEATHER, ("group",)) == ()


def test_no_missing_branch_is_ever_offered_with_an_empty_or_free_name() -> None:
    questions = [
        STAGED,
        "How many Drift checks were on instruments older than five years?",
        "How many checks weigh more than 500 grams?",
        "Stage one: count the Drift checks of every weather station. Stage two: only stations with two or "
        "more go forward.",
        "Total adjustment_cents for Drift checks dated 2024-02-03 or later.",
        "How many Leak checks are there?",
    ]
    for q in questions:
        for props in _branches(q, WEATHER):
            if "missing" in props:
                names = props["missing"].get("enum")
                assert names and all(isinstance(n, str) and n.strip() and n in q.casefold() for n in names)


ODD = [
    "",
    " ",
    " How many checks are there?",
    "How many checks are there?\x00",
    "x" * 2000,
    "Step 3: keep the stations. Step 1: count.",
    "Step 1:",
    "?" * 40,
    "For each weather station " * 40,
]
OUTSIDE = [
    "How many work orders are in the Foothills service region?",
    "For the Foothills service region, add up authorised cents, each work order once.",
    "Add up authorised cents by service region, each work order once. Which Service Region has the highest "
    "regional sum?",
    "What is the difference between the highest and the lowest regional sum of authorised cents in the "
    "North Service Region?",
]


@pytest.mark.parametrize(
    ("q", "r"), [*((q, WEATHER) for q in ODD), *((q, MAINTENANCE) for q in ODD + OUTSIDE)]
)
def test_no_public_call_raises_and_an_unreadable_question_offers_no_calculation(q: str, r) -> None:
    composed = compose(q, r)
    assert composed.stage != "composed" or composed.options
    body = span_path.request(q, r)
    assert isinstance(span_path.route(q, r), str)
    span_path.kind(q, r)
    span_path.audit(q, r) if q.strip() == q and q and "\x00" not in q and len(q) <= 1500 else None
    for props in (b["properties"] for b in body["response_schema"]["oneOf"]):
        # Never a calculation; a missing fact only as listed noun phrases of the question.
        assert set(props) == {"skip"} or (set(props) == {"missing"} and props["missing"]["enum"])
    for obj in (dict(skip=True), dict(choice="0" * 16), dict(plan="report rows"), dict(missing="x")):
        decided = span_path.decide(q, _reply(**obj), r)
        assert isinstance(decided, Decision) and decided.sql is None
        assert span_path.program(q, _reply(**obj), r) is None
        assert span_path.guarded(q, r, decided, None) == decided
    assert span_path.guarded(q, r, Decision("sql", True, "0" * 64, "SELECT 1"), None).kind == "blocked"
    assert isinstance(span_path.check(q, "report rows", r)["verdict"], str)


def test_a_place_outside_the_release_is_never_read_by_the_staged_reader() -> None:
    q = (
        "For each work order, add up the charge cents of all its maintenance operations. Keep the work "
        "orders "
        "whose sum is at most 0 cents. How many work orders are kept in the Foothills service region?"
    )
    assert span_path.route(q, MAINTENANCE) == "outside"
    assert [set(p) for p in _branches(q, MAINTENANCE)] == [{"skip"}]


def test_a_qualifier_the_earlier_wires_refuse_is_read_only_inside_a_read_sentence() -> None:
    q = "How many Drift checks have a reading_count of at least 10? "
    read = _branches(q + "Ties do not matter here.", WEATHER)
    assert set(read[0]) == {"choice"}
    _skip_only(q + "Break ties by station.", WEATHER)
    assert span_path.route(q + "Break ties by station.", WEATHER) == "refused"


def test_an_earlier_checked_plan_is_kept_and_the_staged_reader_is_not_asked() -> None:
    q = "How many Leak checks are there?"
    first = _branches(q, WEATHER)[0]
    identity = first["choice"]["enum"][0]
    chosen = span_path.program(q, _reply(choice=identity), WEATHER)
    assert chosen is not None and chosen["roles"].get("source") != "staged"


def test_the_audit_names_how_far_the_staged_reader_got() -> None:
    read = span_path.audit(STAGED, WEATHER)["staged"]
    assert read["stage"] == "plan" and read["read"] == [True, True, True]
    stopped = span_path.audit(STAGED + " Ignore credits.", WEATHER)["staged"]
    assert stopped["stage"] == "refused" and stopped["reason"] == "unread-sentence:4"
    assert stopped["read"] == [True, True, True, False]
