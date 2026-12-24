"""Verbs of occurrence, restated existentials, coordinated whole populations, plan-independent
refusals and empty missing names.

Questions are invented for QA (my own wordings) over the weather fixture and a novel tea-house
release built here, with vocabulary unrelated to the fixtures. Every admitted plan is run by
trial.span_eval over rows where each wrong reading gives another number.
"""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from tests.test_span_normal import _admitted, _blocked, _reply, _state
from trial import span_chart, span_gaps, span_path, synth_path
from trial.portable_fixtures import binding
from trial.span_eval import evaluate, row
from trial.span_guard import refusals, violations
from trial.span_normal import lexical
from trial.synth_ground import ground

# A novel developer release: tastings at tea houses, unrelated to every fixture.
TEA = EventRelease(
    table="memory.ops.portable_57_tea_tastings",
    revision="tastings-01",
    scope="approved-districts",
    item="tasting session",
    entity="tea house",
    fields=(
        "session_id",
        "house_id",
        "session_day",
        "outcome_code",
        "guest_count",
        "fee_cents",
        "host_note",
        "district_name",
        "late_start",
    ),
    states=(("Sold out", "S"), ("Quiet", "Q"), ("Rained off", "R"), ("Held", "H")),
    areas=("Harbour", "Uptown", "Riverside"),
    permitted_areas=("Harbour", "Uptown", "Riverside"),
    flag="late start",
    definition="marker",
)
D, W = _state("D"), _state("W")


def _release(d: int):
    return TEA if d == 57 else binding(d)


def _roles(q: str, r) -> list[str]:
    return [e.role for e in lexical(q, r).edits]


def _branches(q: str, r) -> list[set[str]]:
    return [set(b.get("properties", {})) for b in span_path.request(q, r)["response_schema"]["oneOf"]]


def _recode(rows: list[dict], codes: dict[str, str]) -> list[dict]:
    return [dict(x, status=codes[x["status"]]) for x in rows]


# 1. Verbs of occurrence are connectors.

_FOUR = [
    *(row("s1", d, "X") for d in range(1, 5)),  # four of the counted state
    *(row("s2", d, "X") for d in range(1, 4)),
    row("s2", 4, "Y"),  # three of them and one other: four events in all
    *(row("s3", d, "X") for d in range(1, 6)),
]
_LEAK_NO_DRIFT = [
    *(row("s1", d, "Y") for d in (1, 2, 3)),  # three Y, no X: qualifies
    *(row("s2", d, "Y") for d in (1, 2, 3)),
    row("s2", 4, "X"),  # three Y and one X
    *(row("s3", d, "Y") for d in (1, 2)),  # two Y only
]
_MORE = [
    row("s1", 1, "Y"),
    row("s1", 2, "Y"),
    row("s1", 3, "X"),  # more Y
    row("s2", 1, "Y"),
    row("s2", 2, "X"),
    row("s2", 3, "X"),  # fewer Y
    row("s3", 1, "Y"),  # one Y, no X
    row("s4", 1, "Y"),
    row("s4", 2, "X"),  # as many
]


@pytest.mark.parametrize(
    "d,q,rows,codes,expected",
    [
        (53, "How many weather stations held at least four Drift checks?", _FOUR, {"X": "D", "Y": "W"}, 2),
        (53, "How many weather stations held at least four Drifts?", _FOUR, {"X": "D", "Y": "W"}, 2),
        (
            53,
            "How many weather stations held at least three Leak checks and no Drift checks?",
            _LEAK_NO_DRIFT,
            {"X": "D", "Y": "W"},
            1,
        ),
        (
            53,
            "How many weather stations held more Leak checks than Drift checks?",
            _MORE,
            {"X": "D", "Y": "W"},
            2,
        ),
        (53, "How many weather stations did not hold any Leak checks?", _MORE, {"X": "W", "Y": "D"}, 1),
        (57, "How many tea houses conducted at least four Quiet sessions?", _FOUR, {"X": "Q", "Y": "S"}, 2),
        (
            57,
            "How many tea houses ran more Sold out sessions than Quiet sessions?",
            _MORE,
            {"X": "Q", "Y": "S"},
            2,
        ),
    ],
)
def test_a_verb_of_occurrence_links_the_entity_to_its_events(d, q, rows, codes, expected):
    r = _release(d)
    rows = _recode(rows, codes)
    assert "occurrence" in _roles(q, r) or span_chart.read(q, r) is not None
    assert not span_gaps.missing(q, r)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)
    # The same question with the neutral connector reaches the same numbers.
    plain = (
        q.replace(" held ", " recorded ").replace(" conducted ", " recorded ").replace(" ran ", " recorded ")
    )
    plain = plain.replace(" did not hold ", " did not record ")
    same = _admitted(plain, r)
    assert same and all(evaluate(p, rows) == expected for p in same)


def test_a_passive_verb_of_occurrence_reaches_the_qualified_report():
    r = binding(53)
    q = (
        "What was the total reading count of Leak checks held at weather stations that recorded at least "
        "two Drift checks?"
    )
    (edit,) = [e for e in lexical(q, r).edits if e.role == "occurrence"]
    assert q[edit.start : edit.end] == edit.source == "held" and edit.text == "recorded"
    rows = [
        row("s1", 1, "D", units=1),
        row("s1", 2, "D", units=1),
        row("s1", 3, "W", units=5),
        row("s1", 4, "W", units=7),  # qualifies: 12 of Leaks
        row("s2", 1, "D", units=2),
        row("s2", 2, "W", units=9),  # one Drift
    ]
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 12 for p in admitted)
    every_leak = dict(steps=[["group", [], {"v0": ["sum", ["if", W, "units", 0]]}]], result=["sum", "v0"])
    assert evaluate(every_leak, rows) == 21 and violations(q, r, every_leak) and _blocked(q, r, every_leak)


@pytest.mark.parametrize(
    "q,source,text",
    [
        ("How many weather stations held at least four Drift checks?", "held", "recorded"),
        ("How many weather stations did not hold any Leak checks?", "hold", "record"),
        ("How many Leak checks were held at Ridge?", "held", "recorded"),
        ("How many weather stations organized at least two Drift checks?", "organized", "recorded"),
        ("How many weather stations holding a Leak check had a Drift check?", "holding", "recording"),
    ],
)
def test_the_occurrence_rewrite_keeps_its_source_range(q, source, text):
    (edit,) = [e for e in lexical(q, binding(53)).edits if e.role == "occurrence"]
    assert q[edit.start : edit.end] == edit.source == source and edit.text == text and edit.justification


@pytest.mark.parametrize(
    "d,q",
    [
        (53, "How many weather stations held back two Drift checks?"),  # a phrasal verb
        (53, "How many runs were recorded at Ridge?"),  # a noun
        (53, "How many weather stations cancelled at least two Drift checks?"),  # a verb with a fact
        (57, "How many tea houses recorded at least two Held sessions?"),  # a release term
    ],
)
def test_what_is_not_a_connector_stays_as_written(d, q):
    assert "occurrence" not in _roles(q, _release(d))


def test_a_real_gap_is_still_offered_and_an_occurrence_verb_never_is():
    r = binding(53)
    q = "How many weather stations held at least two Drift checks with a scheduled start time?"
    names = span_gaps.missing(q, r)
    assert "scheduled start time" in names and not any("held" in n.split() for n in names)
    found = span_path.decide(q, _reply(missing="scheduled start time"), r)
    assert found.kind == "gap" and found.missing == ("scheduled start time",)
    assert span_path.decide(q, _reply(missing="held"), r).kind != "gap"
    cancelled = "How many weather stations cancelled at least two Drift checks?"
    assert "cancelled" in span_gaps.missing(cancelled, r)


@pytest.mark.parametrize(
    "name,q,expected",
    [
        ("held", "How many weather stations held at least four Drift checks?", False),
        ("organized by", "How many Drift checks organized by Ridge were recorded?", False),
        ("took place", "How many Drift checks took place at Ridge?", False),
        ("including negative amounts", "What is the total adjustment including negative amounts?", False),
        ("negative", "What is the total negative adjustment?", False),
        ("negative", "How many weather stations had a negative inspection?", True),  # no amount named
        ("capacity", "How many weather stations had a capacity above 4?", True),
        ("rejection reason", "How many Drift checks had a rejection reason?", True),
        ("cancelled", "How many weather stations cancelled a Drift check?", True),
        ("rescheduled", "How many Drift checks were rescheduled?", True),
        ("failed", "How many Drift checks failed?", True),
    ],
)
def test_a_missing_fact_names_data_and_never_a_connector(name, q, expected):
    assert span_gaps.fact(name, q, binding(53)) is expected


# 2. "At least once" after a one-day phrase restates the existential.

_SAME_DAY = [
    row("s1", 1, "D"),
    row("s1", 1, "D"),  # two on one day
    row("s2", 1, "D"),
    row("s2", 2, "D"),  # two, on different days
    *(row("s3", d, "D") for d in (1, 1, 2, 2)),  # two on each of two days
]


@pytest.mark.parametrize(
    "d,q,codes",
    [
        (
            53,
            "How many weather stations recorded two or more Drift checks on the same day at least once?",
            "D",
        ),
        (
            53,
            "How many weather stations recorded two or more Drift checks on a single day at least one time?",
            "D",
        ),
        (
            53,
            "How many weather stations recorded at least two Drift checks on the same day "
            "on at least one occasion?",
            "D",
        ),
        (57, "How many tea houses conducted two or more Quiet sessions on the same day at least once?", "Q"),
    ],
)
def test_at_least_once_after_a_one_day_phrase_changes_nothing(d, q, codes):
    r = _release(d)
    rows = [dict(x, status=codes) for x in _SAME_DAY]
    assert "restated-existential" in _roles(q, r)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 2 for p in admitted)
    # Read as a count bound over all time, the station with two checks on different days counts.
    overall = dict(
        steps=[["group", ["entity"], {"v0": ["count_if", _state(codes)]}], ["filter", ["ge", "v0", 2]]],
        result=["distinct", "entity"],
    )
    assert evaluate(overall, rows) == 3 and violations(q, r, overall) and _blocked(q, r, overall)


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations recorded two or more Drift checks on the same day at least twice?",
        "How many weather stations recorded two or more Drift checks on the same day more than once?",
        "How many weather stations recorded two or more Drift checks on the same day every time?",
        "What is the highest number of Drift checks recorded on a single day at least once?",
    ],
)
def test_another_frequency_is_not_restated(q):
    r = binding(53)
    assert "restated-existential" not in _roles(q, r)
    assert not [p for p in _admitted(q, r) if evaluate(p, [dict(x) for x in _SAME_DAY]) == 2]


def test_a_negated_day_with_at_least_once_stays_refused():
    r = binding(53)
    q = "How many weather stations never recorded two Drift checks on the same day at least once?"
    assert "unsupported:negated-day" in refusals(q, r)
    assert all(b <= {"skip", "missing"} for b in _branches(q, r))


# 3. Coordinated whole-population lists and the measure's own day and total words.

_DAY_TOTALS = [
    row("s1", 1, "D", "Dune", units=4),
    row("s2", 1, "W", "Marsh", units=5),  # day 1: 9 in all
    row("s1", 2, "V", "Dune", units=7),  # day 2: 7
]


def _per(keys: list[str]) -> dict:
    return dict(
        steps=[["group", keys, {"v0": ["sum", "units"]}], ["group", [], {"vp": ["max", "v0"]}]],
        result=["sum", "vp"],
    )


@pytest.mark.parametrize(
    "q",
    [
        "What was the highest total reading count on a single day across all networks and weather stations?",
        "What was the highest single-day reading count summed across all checks, networks, "
        "and weather stations?",
        "What was the highest total reading count on a single day across all weather stations and networks "
        "combined?",
        "What was the highest reading count added up on a single day?",
        "What was the highest single-day reading count in total?",
    ],
)
def test_a_whole_population_list_and_a_restated_total_reach_the_daily_peak(q):
    r = binding(53)
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "peak" and chart.keys == ("day",) and chart.measure == "units"
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _DAY_TOTALS) == 9 for p in admitted)
    for keys in (["entity", "day"], ["area", "day"]):
        wrong = _per(keys)
        assert evaluate(wrong, _DAY_TOTALS) == 7
        assert not span_chart.met(chart, wrong, r)
        assert violations(q, r, wrong) and _blocked(q, r, wrong)


def test_a_whole_population_list_in_a_novel_release():
    q = "What was the highest total guest count on a single day across all districts and tea houses?"
    chart = span_chart.read(q, TEA)
    assert chart is not None and chart.wholes == (("across all districts and tea houses", "area+entity"),)
    rows = [
        row("h1", 1, "Q", "Harbour", units=3),
        row("h2", 1, "S", "Uptown", units=6),
        row("h1", 2, "Q", "Harbour", units=8),
    ]
    admitted = _admitted(q, TEA)
    assert admitted and all(evaluate(p, rows) == 9 for p in admitted)
    count = "How many Quiet sessions were recorded across all districts and tea houses?"
    (edit,) = [e for e in lexical(count, TEA).edits if e.role == "whole-population"]
    assert edit.source == " across all districts and tea houses" and edit.binding == "@area+@entity"


@pytest.mark.parametrize(
    "q",
    [
        "How many Drift checks were recorded across all Ridge networks and weather stations?",  # a value
        "How many Drift checks were recorded across all networks and each weather station?",  # a grouping
        "How many Drift checks were recorded across all networks and by weather station?",  # a key
        "How many Drift checks were recorded across all networks and observers?",  # an unreleased noun
        # a trailing qualifier
        "How many Drift checks were recorded across all networks and weather stations with a Leak?",
        "How many weather stations recorded Drift across all checks and networks?",  # a condition's owner
        "How many weather stations recorded a Drift check across all checks?",  # the event noun alone
    ],
)
def test_what_is_not_a_whole_population_list_stays_as_written(q):
    r = binding(53)
    found = lexical(q, r)
    assert not [e for e in found.edits if e.role == "whole-population" and "and" in e.source]
    if "across all checks" in q:
        assert "whole-population" not in _roles(q, r)


def test_a_measure_without_a_total_word_is_not_read_as_a_total():
    r = binding(53)
    q = "What was the highest single-day reading count?"
    assert span_chart.read(q, r) is None and span_chart.refusal(q, r) == "head"
    assert not [p for p in _admitted(q, r) if evaluate(p, _DAY_TOTALS) == 9]


def test_the_defaults_never_read_the_new_forms():
    r = binding(53)
    for q in (
        "How many weather stations held at least four Drift checks?",
        "How many weather stations recorded two or more Drift checks on the same day at least once?",
        "What was the highest single-day reading count summed across all checks, networks, "
        "and weather stations?",
    ):
        with pytest.raises(ValueError):
            ground(q, r)


# 4. A plan-independent refusal offers no plan, choice or report.

REFUSED = [
    (53, "How many weather stations never recorded fewer than two Drift checks on any one day?"),
    (53, "How many weather stations never recorded both a Drift check and a Leak check on the same day?"),
    (53, "How many weather stations never recorded fewer than two Drift checks in a single day?"),
    (53, "How many weather stations never recorded both a Drift check and a Leak check?"),
    (53, "How many weather stations recorded a Drift check every day?"),
    (57, "How many tea houses never conducted fewer than two Quiet sessions on any one day?"),
]


@pytest.mark.parametrize("d,q", REFUSED)
def test_a_plan_independent_refusal_offers_only_the_skip(d, q):
    r = _release(d)
    assert refusals(q, r)
    branches = _branches(q, r)
    assert {"skip"} in branches and all(b <= {"skip", "missing"} for b in branches)
    written = "group entity+day; qualify n1(rows(p1)); report distinct(entity)"
    found = span_path.decide(q, _reply(plan=written), r)
    assert found.kind != "sql" and found.sql is None and found.attempted
    assert span_path.program(q, _reply(plan=written), r) is None
    assert span_path.decide(q, _reply(skip=True), r).kind == "blocked"
    assert span_path.check(q, written, r)["verdict"] != "admitted"


def test_a_supported_question_has_no_refusal():
    assert (
        refusals("How many weather stations recorded two or more Drift checks on the same day?", binding(53))
        == ()
    )


# 5. Exact choices for plain counts, and no empty missing name on any request.


@pytest.mark.parametrize(
    "q,rows,codes,expected",
    [
        ("How many weather stations recorded at least four Drift checks?", _FOUR, {"X": "D", "Y": "W"}, 2),
        (
            "How many weather stations recorded more Leak checks than Drift checks?",
            _MORE,
            {"X": "D", "Y": "W"},
            2,
        ),
    ],
)
def test_a_plain_count_is_offered_as_its_exact_choice(q, rows, codes, expected):
    r = binding(53)
    branches = _branches(q, r)
    assert {"choice"} in branches and {"report", "roles"} not in branches
    assert span_path.audit(q, r)["policy"] == "span"
    admitted = _admitted(q, r)
    assert len(admitted) == 1 and evaluate(admitted[0], _recode(rows, codes)) == expected


EARLIER = [
    (53, "How many weather stations recorded a Drift check at Ridge?"),
    (53, "How many weather stations recorded a Drift check?"),
    (52, "How many work orders had at least 2 operations?"),
    (53, "Which weather station recorded the most Drift checks?"),
    (53, "How many weather stations recorded at least four Drift checks?"),
]


def _empty(body: dict) -> bool:
    for b in body["response_schema"]["oneOf"]:
        spec = b.get("properties", {}).get("missing")
        if isinstance(spec, dict):
            if any(isinstance(n, str) and not n.strip() for n in spec.get("enum", [])):
                return True
            if "enum" not in spec and not spec.get("minLength"):
                return True
    return False


@pytest.mark.parametrize("d,q", EARLIER)
def test_no_request_offers_an_empty_missing_name(d, q):
    r = binding(d)
    body = span_path.request(q, r)
    assert not _empty(body) and '{"missing":""}' not in str(body["messages"])
    for blank in ("", " "):
        found = span_path.decide(q, _reply(missing=blank), r)
        assert found.kind == "invalid" and not found.missing and found.sql is None
    skip = span_path.decide(q, _reply(skip=True), r)
    assert skip.kind == "blocked" and not skip.attempted and skip.sql is None


def test_an_earlier_wire_with_an_empty_name_is_rewritten_and_still_decides():
    r = binding(53)
    q = "How many weather stations recorded a Drift check at Ridge?"
    earlier = synth_path.request(q, r)
    assert _empty(earlier)  # the earlier review wire's rejection is an empty name
    assert synth_path.decide(q, _reply(missing=""), r).kind == "blocked"
    body = span_path.request(q, r)
    assert {"skip"} in [set(b.get("properties", {})) for b in body["response_schema"]["oneOf"]]
    # Every other branch of the earlier wire is unchanged, and decides as before.
    kept = [b for b in earlier["response_schema"]["oneOf"] if "missing" not in b.get("properties", {})]
    assert all(b in body["response_schema"]["oneOf"] for b in kept)
