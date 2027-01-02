"""The evidence reader behind the span path: where it is asked, what a reply decides, and what
stays as the span path alone decides it.

The reader is asked only where the span path offers no checked plan. Its plans are one bounded
choice and the skip; a reply outside that choice computes nothing. No public call raises.
"""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.scoped_draft import _checked
from trial import span_evidence, span_evidence_path, span_path
from trial.framework_compare import payload
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.span_staged_eval import detail, execute
from trial.suggestion_catalog import compact

WEATHER = _checked(binding(53))
assert isinstance(WEATHER, EventRelease)
BASE = "How many Drift checks have a reading count of at least 10?"
READ = BASE + " Repeated checks each count separately."
SPREAD = (
    "What is the difference between the highest and the lowest number of Drift checks across the networks?"
)
STAGED = (
    "For each weather station, add up the adjustment cents of all its checks. Keep the stations whose sum "
    "is strictly above 2000 cents. Among the kept stations, how many Leak checks are there?"
)
DRIFT = next(code for name, code in WEATHER.states if name == "Drift")
ROWS = [
    detail(1, "2024-01-01", DRIFT, "Dune", 9, 0),
    detail(1, "2024-01-02", DRIFT, "Dune", 10, 0),
    detail(2, "2024-01-03", DRIFT, "Marsh", 11, 0),
]


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _branches(question: str) -> list[dict]:
    body = span_evidence_path.request(question, WEATHER)
    assert set(body) == {"messages", "response_schema"}
    return [b["properties"] for b in body["response_schema"]["oneOf"]]


def test_a_question_only_the_evidence_reader_reads_is_one_bounded_choice_and_the_skip() -> None:
    assert span_path.kind(READ, WEATHER) != "span"
    first, second = _branches(READ)
    assert set(first) == {"choice"} and len(first["choice"]["enum"]) == 1
    assert second == {"skip": {"const": True}}
    assert span_evidence_path.kind(READ, WEATHER) == "span"
    identity = first["choice"]["enum"][0]
    (option,) = span_evidence.read(READ, WEATHER).options
    decided = span_evidence_path.decide(READ, _reply(choice=identity), WEATHER)
    chosen = span_evidence_path.program(READ, _reply(choice=identity), WEATHER)
    assert decided.kind == "sql" and decided.attempted and chosen is not None
    assert decided.sql == chosen["sql"] == option.sql
    assert decided.sql is not None and screen(decided.sql, WEATHER) is None
    assert chosen["roles"]["source"] == "evidence" and chosen["roles"]["binding"] == identity
    assert chosen["roles"]["readings"] == "1" and chosen["roles"]["exact"] == "yes"
    assert execute(decided.sql, WEATHER, ROWS) == sum(1 for x in ROWS if x["units"] >= 10)


@pytest.mark.parametrize(
    "obj",
    [
        dict(skip=True),
        dict(choice="0" * 16),
        dict(choice=""),
        dict(sql="SELECT 1"),
        dict(choice="0" * 16, skip=True),
        dict(),
    ],
)
def test_a_reply_outside_the_choice_computes_nothing(obj: dict) -> None:
    decided = span_evidence_path.decide(READ, _reply(**obj), WEATHER)
    assert decided.kind != "sql" and decided.sql is None
    assert span_evidence_path.program(READ, _reply(**obj), WEATHER) is None


@pytest.mark.parametrize("response", [None, "", "choice", 7, [], {"choice": 1}, {"content": None}])
def test_a_reply_that_is_no_payload_computes_nothing_and_raises_nothing(response: object) -> None:
    decided = span_evidence_path.decide(READ, response, WEATHER)
    assert decided.kind != "sql" and decided.sql is None
    assert span_evidence_path.program(READ, response, WEATHER) is None


@pytest.mark.parametrize("question", [BASE, STAGED, "How many Leak checks are there?"])
def test_a_checked_plan_of_the_span_path_is_kept_and_the_reader_is_not_offered(question: str) -> None:
    assert span_path.kind(question, WEATHER) == "span"
    assert span_evidence_path.request(question, WEATHER) == span_path.request(question, WEATHER)
    assert span_evidence_path.kind(question, WEATHER) == "span"
    assert span_evidence_path.audit(question, WEATHER)["evidence"]["offered"] is False
    identity = _branches(question)[0]["choice"]["enum"][0]
    reply = _reply(choice=identity)
    assert span_evidence_path.decide(question, reply, WEATHER) == span_path.decide(question, reply, WEATHER)
    assert span_evidence_path.program(question, reply, WEATHER) == span_path.program(question, reply, WEATHER)


@pytest.mark.parametrize(
    "question",
    [
        "How many consecutive Drift checks have a reading count of at least 10?",
        "What is the median reading count of Drift checks?",
        BASE + " A reading count of exactly 10 does not count.",
        "How many Drift checks were made in the Foothills network?",
        "How many Drift checks were made last month?",
        "",
    ],
)
def test_a_question_the_reader_refuses_is_what_the_span_path_alone_makes_of_it(question: str) -> None:
    assert span_evidence_path.request(question, WEATHER) == span_path.request(question, WEATHER)
    assert span_evidence_path.kind(question, WEATHER) == span_path.kind(question, WEATHER)
    assert span_evidence_path.kind(question, WEATHER) != "span"
    reply = _reply(skip=True)
    assert span_evidence_path.decide(question, reply, WEATHER) == span_path.decide(question, reply, WEATHER)
    assert span_evidence_path.audit(question, WEATHER)["evidence"]["offered"] is False


def test_several_plans_are_offered_as_that_many_choices_and_each_decides_its_own_statement() -> None:
    question = SPREAD
    found = span_evidence.read(question, WEATHER)
    assert span_path.kind(question, WEATHER) != "span"
    assert span_evidence_path.audit(question, WEATHER)["evidence"]["offered"] is True
    first, _ = _branches(question)
    identities = first["choice"]["enum"]
    assert found.stage == "several" and len(identities) == len(found.options) == 2
    statements = set()
    for identity in identities:
        decided = span_evidence_path.decide(question, _reply(choice=identity), WEATHER)
        chosen = span_evidence_path.program(question, _reply(choice=identity), WEATHER)
        assert decided.kind == "sql" and chosen is not None and chosen["roles"]["exact"] == "no"
        statements.add(decided.sql)
    assert statements == {o.sql for o in found.options}


def test_the_audit_names_how_far_the_reader_got() -> None:
    read = span_evidence_path.audit(READ, WEATHER)["evidence"]
    assert read["stage"] == "single" and read["offered"] is True and read["notes"] == ["repeat"]
    refused = span_evidence_path.audit("What is the median reading count of Drift checks?", WEATHER)[
        "evidence"
    ]
    assert refused["stage"] == "refused" and refused["residual"] == ["median"] and refused["offered"] is False
