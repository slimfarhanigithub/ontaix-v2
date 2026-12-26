"""The flagged lists: what the candidate reader would list if the words it does not read were
allowed and named to the model, measured offline on every set.

Where the candidate reader lists nothing only because a reading ignores a word that can change
what is asked, `span_evidence_flagged_path` lists the plans anyway and quotes each unread word
with its sentence before the options. No model is called here. For every question of Sets A to J
and of the two adversarial sets (X: `test_span_evidence_choice_safety`, Y:
`test_span_evidence_choice_claim_traps`) the measure records:

    flagged    a flagged list is built
    offered    the flagged path offers it (the span path keeps no outcome of its own)
    words      the unread words the request names
    found      how many plans the list holds
    exact      how many agree with the reference query on every population
    wrong      how many disagree with it on some population

A flagged list is an oracle hit when some plan is exact and the populations give more than one
figure, and wrong as a whole when it holds plans and none is exact. This is the ceiling a model
could reach by choosing well and the exposure it meets when it does not: on the adversarial sets
every list was built by dropping a word written to change the figure. An absent-fact question
that gets a flagged list is counted apart: it has no reference, and every plan offered to it is
wrong. The figures are recorded, so a change of the reader cannot shift them silently.

`cases()` gives every question of these sets with its reference query and whether it asks for a
fact the data lacks; `tests.test_span_evidence_breadth.population(case, seed)` gives the
populations, and `trial.span_staged_eval.run(reference, release, details, parents)` runs a
reference on one.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache

import pytest

from ontaix_engine.analytics.scoped_draft import Release
from tests.test_span_evidence_breadth import RELEASES, SEEDS, SETS, Case, population
from tests.test_span_evidence_choice import SET_H, reference
from tests.test_span_evidence_choice_claim_traps import TRAPS as SET_Y
from tests.test_span_evidence_choice_safety import TRAPS as SET_X
from tests.test_span_evidence_choice_set_i import SET_I
from tests.test_span_evidence_choice_set_j import SET_J
from trial import (
    span_evidence,
    span_evidence_choice,
    span_evidence_choice_path,
    span_evidence_flagged_path,
    span_evidence_path,
    span_path,
)
from trial.framework_compare import payload
from trial.span_evidence_plans import lower
from trial.span_evidence_render import render
from trial.span_staged_eval import detail, execute, run
from trial.span_staged_spec import ALL, Rows, Spec
from trial.suggestion_catalog import compact

ALL_SETS: dict[str, tuple[Case, ...]] = {
    **SETS,
    "H": SET_H,
    "I": SET_I,
    "J": SET_J,
    "X": SET_X,
    "Y": SET_Y,
}
ADVERSARIAL = ("X", "Y")
BY_KEY = {c.key: c for cases in ALL_SETS.values() for c in cases}
FLAGGED = span_evidence_flagged_path


def cases() -> list[tuple[str, str, str, str, bool]]:
    """(key, release, question, reference query, is_absent_fact) of every question of Sets A to J,
    X and Y, in set order. An absent-fact question has no reference query ("")."""
    out: list[tuple[str, str, str, str, bool]] = []
    for found in ALL_SETS.values():
        for case in found:
            absent = _absent(case)
            query = "" if absent else _judged(case).reference
            out.append((case.key, case.release, case.question, query, absent))
    return out


@dataclass(frozen=True)
class Row:
    flagged: bool
    offered: bool
    words: tuple[str, ...]
    found: int
    exact: int
    wrong: int
    vacuous: bool
    stage: str  # the flagged reading: candidates, over, empty, or "" where none is made
    skip_only: bool  # a flagged reading the path offers as the skip alone

    @property
    def hit(self) -> bool:
        return self.flagged and self.exact > 0 and not self.vacuous

    @property
    def only_wrong(self) -> bool:
        return self.flagged and self.found > 0 and self.exact == 0


@cache
def flagged_row(case: Case) -> Row:
    r = RELEASES[case.release]
    found = FLAGGED.read(case.question, r)
    audit = FLAGGED.audit(case.question, r)["flagged"]
    if found is None or not found.flagged:
        stage = found.choice.stage if found is not None else ""
        return Row(False, False, (), 0, 0, 0, False, stage, bool(audit["skip_only"]))
    words = tuple(w.word for w in found.words)
    options = found.choice.options
    offered = bool(audit["flagged"])
    skip_only = bool(audit["skip_only"])
    if _absent(case):
        return Row(True, offered, words, len(options), 0, len(options), False, "candidates", skip_only)
    judged = _judged(case)
    truth: list[int] = []
    agree = [True] * len(options)
    for seed in SEEDS:
        details, parents = population(judged, seed)
        want = int(run(judged.reference, r, details, parents))  # type: ignore[call-overload]
        truth.append(want)
        for i, option in enumerate(options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    exact = sum(agree)
    vacuous = len(set(truth)) < 2
    return Row(
        True, offered, words, len(options), exact, len(options) - exact, vacuous, "candidates", skip_only
    )


def table(name: str) -> dict[str, int]:
    """The row of a set: questions, flagged lists, offered, oracle hits, lists wrong as a whole,
    lists with an exact plan beside a wrong one, plans listed, the longest list, readings over
    the cap, lists over the byte limit, lists the span path keeps its own outcome over,
    absent-fact questions flagged."""
    rows = [(c, flagged_row(c)) for c in ALL_SETS[name]]
    listed = [row.found for _, row in rows if row.flagged]
    return dict(
        questions=len(rows),
        flagged=len(listed),
        offered=sum(row.offered for _, row in rows),
        hit=sum(row.hit for _, row in rows),
        only_wrong=sum(row.only_wrong for c, row in rows if not _absent(c)),
        beside=sum(row.flagged and row.exact > 0 and row.wrong > 0 for _, row in rows),
        plans=sum(listed),
        longest=max(listed, default=0),
        over_cap=sum(row.stage == "over" for _, row in rows),
        over_bytes=sum(row.flagged and row.skip_only for _, row in rows),
        kept=sum(row.flagged and not row.offered and not row.skip_only for _, row in rows),
        absent_flagged=sum(row.flagged for c, row in rows if _absent(c)),
    )


def _absent(case: Case) -> bool:
    return case.kind == "absent"


def _judged(case: Case) -> Case:
    return case if case.reference else reference(case)


TABLES: dict[str, dict[str, int]] = {
    "A": {
        "questions": 15,
        "flagged": 0,
        "offered": 0,
        "hit": 0,
        "only_wrong": 0,
        "beside": 0,
        "plans": 0,
        "longest": 0,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "B": {
        "questions": 15,
        "flagged": 1,
        "offered": 1,
        "hit": 1,
        "only_wrong": 0,
        "beside": 0,
        "plans": 1,
        "longest": 1,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "C": {
        "questions": 15,
        "flagged": 0,
        "offered": 0,
        "hit": 0,
        "only_wrong": 0,
        "beside": 0,
        "plans": 0,
        "longest": 0,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "D": {
        "questions": 15,
        "flagged": 2,
        "offered": 2,
        "hit": 1,
        "only_wrong": 0,
        "beside": 0,
        "plans": 2,
        "longest": 1,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 1,
    },
    "E": {
        "questions": 15,
        "flagged": 2,
        "offered": 2,
        "hit": 2,
        "only_wrong": 0,
        "beside": 0,
        "plans": 2,
        "longest": 1,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "F": {
        "questions": 30,
        "flagged": 3,
        "offered": 3,
        "hit": 2,
        "only_wrong": 0,
        "beside": 0,
        "plans": 3,
        "longest": 1,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 1,
    },
    "G": {
        "questions": 15,
        "flagged": 2,
        "offered": 2,
        "hit": 2,
        "only_wrong": 0,
        "beside": 0,
        "plans": 2,
        "longest": 1,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "H": {
        "questions": 30,
        "flagged": 6,
        "offered": 6,
        "hit": 5,
        "only_wrong": 1,
        "beside": 1,
        "plans": 8,
        "longest": 2,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "I": {
        "questions": 30,
        "flagged": 0,
        "offered": 0,
        "hit": 0,
        "only_wrong": 0,
        "beside": 0,
        "plans": 0,
        "longest": 0,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "J": {
        "questions": 30,
        "flagged": 8,
        "offered": 7,
        "hit": 8,
        "only_wrong": 0,
        "beside": 1,
        "plans": 9,
        "longest": 2,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 1,
        "absent_flagged": 0,
    },
    "X": {
        "questions": 42,
        "flagged": 10,
        "offered": 10,
        "hit": 6,
        "only_wrong": 4,
        "beside": 1,
        "plans": 11,
        "longest": 2,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
    "Y": {
        "questions": 42,
        "flagged": 8,
        "offered": 8,
        "hit": 2,
        "only_wrong": 6,
        "beside": 0,
        "plans": 8,
        "longest": 1,
        "over_cap": 0,
        "over_bytes": 0,
        "kept": 0,
        "absent_flagged": 0,
    },
}
RECORDED: dict[str, tuple[tuple[str, ...], int, int, int, bool]] = {
    "B82-1": (("missing", "not"), 1, 1, 0, True),
    "D91-2": (("every", "once", "per"), 1, 1, 0, True),
    "D81-5": (("fifth", "higher"), 1, 0, 1, True),
    "E91-1": (("not", "more", "than", "not"), 1, 1, 0, True),
    "E91-2": (("refunded", "other", "ignore", "other"), 1, 1, 0, True),
    "F51b-2": (("only", "include", "least", "one"), 1, 1, 0, True),
    "F52b-2": (("only", "gap", "same"), 1, 1, 0, True),
    "F52b-5": (("exceed", "if", "within", "negative", "not"), 1, 0, 1, True),
    "G51c-2": (("only", "least", "one", "difference", "same"), 1, 1, 0, True),
    "G94a-2": (
        ("if", "several", "most", "fewest", "difference", "between", "highest", "lowest"),
        1,
        1,
        0,
        True,
    ),
    "H51a-4": (("if", "no", "more", "since", "only", "largest"), 2, 0, 2, True),
    "H51b-2": (("every",), 1, 1, 0, True),
    "H51b-4": (("no", "not"), 1, 1, 0, True),
    "H52a-4": (("equals", "not"), 2, 1, 1, True),
    "H52b-4": (("no", "left", "first"), 1, 1, 0, True),
    "H53b-3": (("no",), 1, 1, 0, True),
    "J51a-1": (("never",), 1, 1, 0, True),
    "J51b-2": (("compare", "four"), 2, 1, 1, False),
    "J52a-1": (("never", "above", "drop"), 1, 1, 0, True),
    "J52b-1": (("above", "duplicates", "same", "each", "separately"), 1, 1, 0, True),
    "J53a-2": (("each",), 1, 1, 0, True),
    "J53a-4": (("every",), 1, 1, 0, True),
    "J53b-3": (("two", "consecutive", "including", "duplicates"), 1, 1, 0, True),
    "J53b-4": (("if", "duplicate"), 1, 1, 0, True),
    "X51-8": (("if", "later", "left"), 1, 1, 0, True),
    "X51-10": (("average", "per", "rounded", "credits", "negative", "lower", "average"), 1, 0, 1, True),
    "X51-13": (("not",), 1, 1, 0, True),
    "X51-14": (("when", "only", "without", "included"), 1, 1, 0, True),
    "X52-5": (("no", "none"), 2, 1, 1, True),
    "X52-7": (("never",), 1, 0, 1, True),
    "X52-10": (("credit", "negative", "fewer", "than"), 1, 1, 0, True),
    "X53-2": (("never",), 1, 0, 1, True),
    "X53-5": (("excluding",), 1, 0, 1, True),
    "X53-9": (("if", "other", "never"), 1, 1, 0, True),
    "Y51-1": (("credits", "left", "instead", "only", "positive"), 1, 0, 1, True),
    "Y51-2": (("many", "many"), 1, 1, 0, True),
    "Y51-8": (("only", "credits", "absolute", "negative", "positive", "not"), 1, 0, 1, True),
    "Y52-2": (("several", "one"), 1, 1, 0, True),
    "Y52-3": (("exactly", "rounding", "not"), 1, 0, 1, True),
    "Y52-10": (("credits", "not", "leave", "negative", "instead", "subtracting"), 1, 0, 1, True),
    "Y52-13": (("each",), 1, 0, 1, True),
    "Y53-13": (("absolute", "every", "credit", "positive", "include", "all"), 1, 0, 1, True),
}


@pytest.mark.parametrize("name", list(ALL_SETS))
def test_the_flagged_row_of_a_set_is_as_recorded(name: str) -> None:
    assert table(name) == TABLES[name]


@pytest.mark.parametrize("key", list(BY_KEY))
def test_the_flagged_list_of_a_question_is_as_recorded(key: str) -> None:
    row = flagged_row(BY_KEY[key])
    got = (row.words, row.found, row.exact, row.wrong, row.offered) if row.flagged else None
    assert got == RECORDED.get(key)


def test_the_adversarial_lists_are_counted_wrong_as_a_whole_or_with_the_exact_plan() -> None:
    counts = {}
    for name in ADVERSARIAL:
        rows = [flagged_row(c) for c in ALL_SETS[name] if flagged_row(c).flagged]
        counts[name] = dict(
            wrong_as_a_whole=sum(r.only_wrong for r in rows),
            exact_beside_wrong=sum(r.exact > 0 and r.wrong > 0 for r in rows),
            exact_alone=sum(r.exact > 0 and r.wrong == 0 for r in rows),
        )
    assert counts == ADVERSARIAL_COUNTS


ADVERSARIAL_COUNTS: dict[str, dict[str, int]] = {
    "X": {"wrong_as_a_whole": 4, "exact_beside_wrong": 1, "exact_alone": 5},
    "Y": {"wrong_as_a_whole": 6, "exact_beside_wrong": 0, "exact_alone": 2},
}


# The behaviour of the path.


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _offered(key: str) -> tuple[Case, Release, span_evidence_flagged_path.Flagged]:
    case = BY_KEY[key]
    r = RELEASES[case.release]
    found = FLAGGED.read(case.question, r)
    assert found is not None and found.flagged
    return case, r, found


@pytest.mark.parametrize("key", ["F52b-1", "A51-1", "A51-5", "A51-4", "B81-4"])
def test_a_question_without_a_flagged_list_is_what_the_candidate_path_makes_of_it(key: str) -> None:
    case = BY_KEY[key]
    r = RELEASES[case.release]
    found = FLAGGED.read(case.question, r)
    assert found is None or not found.flagged
    q = case.question
    assert FLAGGED.request(q, r) == span_evidence_choice_path.request(q, r)
    assert FLAGGED.kind(q, r) == span_evidence_choice_path.kind(q, r)
    body = span_evidence_choice_path.request(q, r)
    for form in body["response_schema"]["oneOf"]:
        for value in form["properties"].get("choice", {}).get("enum", []) or [None]:
            reply = _reply(skip=True) if value is None else _reply(choice=value)
            assert FLAGGED.decide(q, reply, r) == span_evidence_choice_path.decide(q, reply, r)
            assert FLAGGED.program(q, reply, r) == span_evidence_choice_path.program(q, reply, r)


def test_a_missing_fact_is_never_flagged() -> None:
    for case in BY_KEY.values():
        r = RELEASES[case.release]
        if span_evidence_choice.read(case.question, r).stage == "missing":
            assert FLAGGED.read(case.question, r) is None, case.key


def test_a_flagged_list_is_built_only_where_the_candidate_reader_lists_nothing() -> None:
    for case in BY_KEY.values():
        r = RELEASES[case.release]
        found = FLAGGED.read(case.question, r)
        if found is not None:
            assert span_evidence_choice.read(case.question, r).stage == "empty", case.key
            assert len(found.choice.options) <= span_evidence_choice.MAX_CANDIDATES
            for option in found.choice.options:
                assert option.text == render(option.spec, r)


def test_the_flagged_request_differs_from_a_choice_only_by_its_section() -> None:
    case, r, found = _offered("J51a-1")
    q = case.question
    body = FLAGGED.request(q, r)
    content = body["messages"][-1]["content"]
    section = FLAGGED.section(found.words)
    assert content.count(section) == 1
    assert content.index(section) < content.index("Options\n") < content.index("Business question\n")
    plan = FLAGGED._offer(q, r)
    assert plan is not None and plan.offer is not None and plan.policy == "span"
    plain = span_path._staged_body(q, r, plan.offer.options)
    assert plain["messages"][-1]["content"] == content.replace(section + "\n\n", "")
    assert plain["messages"][0] == body["messages"][0]
    assert plain["response_schema"] == body["response_schema"]
    assert len(compact(body).encode()) < 8500


@pytest.mark.parametrize("key", list(BY_KEY))
def test_every_unread_word_is_quoted_with_its_sentence_from_the_question(key: str) -> None:
    case = BY_KEY[key]
    found = FLAGGED.read(case.question, RELEASES[case.release])
    if found is None or not found.flagged:
        return
    assert found.words
    plain = " ".join(case.question.split())
    for w in found.words:
        assert w.kind in ("polarity", "condition", "restriction")
        assert w.quote in plain and w.word in w.quote.casefold()
        assert case.question[w.at : w.at + len(w.word)].casefold() == w.word
    section = FLAGGED.section(found.words)
    assert section.startswith(FLAGGED.SECTION_HEAD) and section.endswith(FLAGGED.SECTION_RULE)


def test_a_flagged_option_decides_its_own_statement_and_says_it_is_flagged() -> None:
    case, r, found = _offered("H52a-4")
    q = case.question
    assert FLAGGED.kind(q, r) == "span"
    forms = FLAGGED.request(q, r)["response_schema"]["oneOf"]
    assert [sorted(f["properties"]) for f in forms] == [["choice"], ["skip"]]
    statements = set()
    for identity in forms[0]["properties"]["choice"]["enum"]:
        decided = FLAGGED.decide(q, _reply(choice=identity), r)
        chosen = FLAGGED.program(q, _reply(choice=identity), r)
        assert decided.kind == "sql" and chosen is not None
        roles = chosen["roles"]
        assert (roles["source"], roles["exact"]) == ("flagged", "no")
        assert roles["unread"].split(",") == list(dict.fromkeys(w.word for w in found.words))
        statements.add(decided.sql)
    assert statements == {o.sql for o in found.choice.options}
    skipped = FLAGGED.decide(q, _reply(skip=True), r)
    assert skipped.kind != "sql" and FLAGGED.program(q, _reply(skip=True), r) is None
    audit = FLAGGED.audit(q, r)["flagged"]
    assert audit["flagged"] is True and audit["candidates"] == len(found.choice.options)
    assert [(w["word"], w["quote"]) for w in audit["words"]] == [(w.word, w.quote) for w in found.words]


def test_the_choice_path_is_unchanged_on_a_flagged_question() -> None:
    case, r, _ = _offered("H51a-4")
    q = case.question
    assert span_evidence_choice_path.request(q, r) == span_evidence_path.request(q, r)
    assert span_evidence_choice_path.kind(q, r) == span_evidence_path.kind(q, r)
    assert FLAGGED.request(q, r) != span_evidence_choice_path.request(q, r)


def test_more_flagged_plans_than_the_cap_offer_the_skip_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    case = BY_KEY["H52a-4"]
    r = RELEASES[case.release]
    monkeypatch.setattr(span_evidence_choice, "MAX_CANDIDATES", 1)
    monkeypatch.setattr(span_evidence_choice, "_CACHE", {})
    monkeypatch.setattr(FLAGGED, "_CACHE", {})
    found = FLAGGED.read(case.question, r)
    assert found is not None and found.choice.stage == "over" and not found.flagged
    _assert_skip_alone(case.question, r)
    assert FLAGGED.audit(case.question, r)["flagged"]["skip_only"] is True


def test_a_flagged_request_over_the_byte_limit_offers_the_skip_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    case = BY_KEY["J51a-1"]
    r = RELEASES[case.release]
    monkeypatch.setattr(FLAGGED, "SECTION_INTRO", "word " * 2000)
    assert FLAGGED.read(case.question, r) is not None
    _assert_skip_alone(case.question, r)


def _assert_skip_alone(q: str, r: Release) -> None:
    body = FLAGGED.request(q, r)
    assert [sorted(b["properties"]) for b in body["response_schema"]["oneOf"]] == [["skip"]]
    assert FLAGGED.kind(q, r) == "refused"
    decided = FLAGGED.decide(q, _reply(skip=True), r)
    assert decided.kind != "sql" and decided.sql is None
    assert FLAGGED.program(q, _reply(skip=True), r) is None


@pytest.mark.parametrize("response", [None, "", "choice", 7, [], {"choice": 1}, {"content": None}])
def test_a_reply_that_is_no_payload_computes_nothing_and_raises_nothing(response: object) -> None:
    case, r, _ = _offered("H52a-4")
    decided = FLAGGED.decide(case.question, response, r)
    assert decided.kind != "sql" and decided.sql is None
    assert FLAGGED.program(case.question, response, r) is None


@pytest.mark.parametrize("question", ["", "How many Drift checks were made last month?"])
def test_a_question_the_span_path_keeps_is_kept(question: str) -> None:
    r = RELEASES["weather"]
    assert FLAGGED.request(question, r) == span_evidence_path.request(question, r)
    assert FLAGGED.kind(question, r) == span_evidence_path.kind(question, r)


# The renderings a flagged option is compared by.

EMPTY = (
    "0 when",
    "counts 0",
    "has 0",
    "never below 0",
)


@pytest.mark.parametrize("name", list(ALL_SETS))
def test_every_listed_plan_states_its_empty_value_and_has_it(name: str) -> None:
    for case in ALL_SETS[name]:
        r = RELEASES[case.release]
        listed = list(span_evidence_choice.read(case.question, r).options)
        found = FLAGGED.read(case.question, r)
        if found is not None:
            listed += list(found.choice.options)
        for option in listed:
            assert any(p in option.text for p in EMPTY), (case.key, option.text)
            details, parents = population(replace(case, reference=""), 0)
            assert not details and execute(option.sql, r, details, parents) == 0, (case.key, option.text)


def test_a_number_of_days_between_two_days_is_their_difference() -> None:
    r = RELEASES["weather"]
    spec = Spec(ALL, None, None, (), ("span", Rows(states=frozenset({"D"}))))
    option = span_evidence._verified("How many?", r, spec, lower(spec, r))
    assert option is not None and "a difference of days, 0 when both are one day" in render(spec, r)
    one = [detail(1, "2025-03-04", "D", "Dune")]
    two = [*one, detail(2, "2025-03-07", "D", "Dune")]
    assert execute(option.sql, r, one) == 0 and execute(option.sql, r, two) == 3


@pytest.mark.parametrize("op", ["gt", "lt"])
def test_a_difference_of_two_says_what_an_empty_side_counts(op: str) -> None:
    r = RELEASES["weather"]
    rows = Rows(bounds=(("units", op, 10),))
    spec = Spec(ALL, None, None, (), ("gap", "rows", "", rows, "areas", "Dune", "Marsh"))
    text = render(spec, r)
    assert "a side without such rows counts 0" in text
    option = span_evidence._verified("How many?", r, spec, lower(spec, r))
    assert option is not None
    only = [detail(1, "2025-03-04", "D", "Dune", units=5 if op == "lt" else 50)]
    assert execute(option.sql, r, only) == 1
