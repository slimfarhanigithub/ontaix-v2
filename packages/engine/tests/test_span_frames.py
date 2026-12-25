"""Fronted and existential question frames, detached population clauses, restatements, missing
facts as noun phrases, whole-population words, and a value inside a whole-population list.

Questions are invented for QA (my own wordings) over the weather fixture and over novel releases
built here or in the breadth module. Grounding, the readers, the checker, lowering and the guards
are the real modules; nothing is patched. Every admitted plan is run over directed rows where each
wrong reading gives another number.
"""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from tests.test_span_breadth import _run, _window
from tests.test_span_normal import _admitted, _blocked, _reply, _state
from tests.test_span_occurrence import TEA
from trial import span_gaps, span_path, span_restate
from trial.portable_fixtures import binding
from trial.span_eval import row
from trial.span_guard import refusals, violations
from trial.span_normal import lexical, normalize
from trial.span_path import _plain, _same_plans
from trial.synth_ground import ground

D, W = _state("D"), _state("W")
RIDGE = ["eq", "area", ["place", "Ridge"]]

# A novel ledger release whose states include words of the closed restatement and collective
# classes, so those words are release terms here.
LEDGER = EventRelease(
    table="memory.ops.portable_63_ledger_entries",
    revision="ledger-01",
    scope="approved-branches",
    item="ledger entry",
    entity="account",
    fields=(
        "entry_id",
        "account_id",
        "entry_day",
        "entry_code",
        "line_count",
        "amount_cents",
        "clerk_note",
        "branch_name",
        "audit_hold",
    ),
    states=(("Credit", "C"), ("Debit", "B"), ("Group", "G"), ("Hold", "H"), ("Cleared", "L")),
    areas=("Quay", "Market", "Mill"),
    permitted_areas=("Quay", "Market", "Mill"),
    flag="audit hold",
    definition="marker",
)


def _roles(q: str, r) -> list[str]:
    return [role for e in lexical(q, r).edits for role in e.role.split("+")]


def _branches(q: str, r) -> list[set[str]]:
    return [set(b.get("properties", {})) for b in span_path.request(q, r)["response_schema"]["oneOf"]]


def _exact(q: str, r, rows: list[dict], expected: int) -> list[dict]:
    plans = _admitted(q, r)
    assert plans, q
    assert all(_run(p, rows) == expected for p in plans), [(_run(p, rows), p) for p in plans]
    return plans


def _edits_are_source_ranges(q: str, r) -> None:
    found = normalize(q, r)
    if found.chart:
        return
    out = q
    for e in sorted(found.edits, key=lambda e: e.start, reverse=True):
        assert q[e.start : e.end] == e.source and e.justification
        out = out[: e.start] + e.text + out[e.end :]
    assert out == found.text


# 1. Fronted and existential question frames.

_DAY = [
    row("s1", 1, "D"),
    row("s1", 1, "D"),  # two on one day: qualifies
    row("s2", 1, "D"),
    row("s2", 2, "D"),  # two on two days: does not
    *(row("s3", 3, "D") for _ in range(3)),  # three on one day
    row("s4", 1, "D"),
    row("s4", 1, "W"),  # one Drift and one Leak on one day
]
_ALL_TIME = dict(
    steps=[["group", ["entity"], {"v0": ["count_if", D]}], ["filter", ["ge", "v0", 2]]],
    result=["distinct", "entity"],
)

FRONTED = (
    "On how many weather stations did the Drift check happen more than once on a single calendar day?",
    "On how many weather stations did a Drift check happen more than once on a single day?",
    "At how many weather stations were there two or more Drift checks on a single day?",
    "At how many weather stations was a Drift check recorded on a single day more than once?",
    "In how many weather stations did a Drift check take place at least twice on the same day?",
)


@pytest.mark.parametrize("q", FRONTED)
def test_a_fronted_frame_is_the_population_question(q):
    r = binding(53)
    assert "question-frame" in _roles(q, r)
    _edits_are_source_ranges(q, r)
    _exact(q, r, _DAY, 2)
    assert _run(_ALL_TIME, _DAY) == 3 and violations(q, r, _ALL_TIME) and _blocked(q, r, _ALL_TIME)
    if " there " not in q:
        # The established grounding still refuses the do-support and passive frames ("were there"
        # is closed vocabulary of the grounding already).
        with pytest.raises(ValueError):
            ground(q, r)


def test_a_fronted_frame_on_a_novel_release():
    q = "At how many tea houses did a Quiet session take place more than once on the same day?"
    assert "question-frame" in _roles(q, TEA)
    _exact(q, TEA, [dict(x, status="Q" if x["status"] == "D" else "S") for x in _DAY], 2)


@pytest.mark.parametrize(
    "q",
    [
        "On how many weather stations did a Drift check not happen on a single day?",  # a negation
        "On how many weather stations did two Drift checks happen on a single day?",  # exact or at least?
        "On how many weather stations did a Drift check and a Leak check happen on the same day?",
        "On how many weather stations did a calibration check happen more than once on a single day?",
    ],
)
def test_a_frame_that_is_not_one_event_phrase_stays_as_written(q):
    assert "question-frame" not in _roles(q, binding(53))


def test_a_count_after_the_day_phrase_bounds_that_day():
    r = binding(53)
    q = "How many weather stations recorded a Drift check on a single day more than once?"
    (edit,) = [e for e in lexical(q, r).edits if e.role == "count"]
    assert edit.text == "more than 1 Drift check on a single day" and q[edit.start : edit.end] == edit.source
    _exact(q, r, _DAY, 2)


@pytest.mark.parametrize(
    "q",
    [
        # Two event phrases share the day phrase: which one the count bounds is not written.
        "How many weather stations recorded a Leak check and a Drift check on the same day more than once?",
        # A negation over the day phrase.
        "How many weather stations never recorded a Drift check on a single day more than once?",
        # A count bound already written before the phrase.
        "How many weather stations recorded two or more Drift checks on the same day more than once?",
    ],
)
def test_a_count_after_a_day_phrase_with_an_unclear_scope_is_refused(q):
    r = binding(53)
    found = lexical(q, r)
    assert not any(e.role == "count" and "per day" in e.binding for e in found.edits)
    assert "day-count-scope" in found.refused
    assert not [p for p in _admitted(q, r) if _run(p, _DAY) == 2]


# 2. Detached qualifying clauses and total phrases.

_UNITS = [
    *(row("s1", d, "D") for d in range(1, 16)),  # 15 Drift checks: qualifies
    row("s1", 20, "W", units=5),
    row("s1", 21, "W", units=7),
    *(row("s2", d, "D") for d in range(1, 15)),  # 14: does not
    row("s2", 20, "W", units=9),
    row("s3", 20, "W", units=4),
]
_EVERY_LEAK = dict(steps=[["group", [], {"v0": ["sum", ["if", W, "units", 0]]}]], result=["sum", "v0"])

DETACHED = (
    "What is the total reading count of Leak checks, counting only weather stations that have at least 15 "
    "Drift checks?",
    "Counting only weather stations that have at least 15 Drift checks, what is the total reading count of "
    "Leak checks?",
    "What is the total reading count of Leak checks, limited to weather stations with at least 15 Drift "
    "checks?",
    "What is the total reading count of Leak checks, considering only weather stations that recorded at "
    "least "
    "15 Drift checks?",
    "What is the total number of readings of Leak checks, restricted to weather stations that have at least "
    "15 "
    "Drift checks?",
)


@pytest.mark.parametrize("q", DETACHED)
def test_a_detached_clause_restricts_the_entities(q):
    r = binding(53)
    assert "detached-population" in _roles(q, r)
    _edits_are_source_ranges(q, r)
    _exact(q, r, _UNITS, 12)
    assert _run(_EVERY_LEAK, _UNITS) == 25 and violations(q, r, _EVERY_LEAK) and _blocked(q, r, _EVERY_LEAK)


_CENTS = [
    *(row("s1", d, "W") for d in range(1, 6)),  # five Leak checks: qualifies
    row("s1", 10, "D", "Ridge", cents=-300),
    row("s1", 11, "D", "Ridge", cents=100),
    row("s1", 12, "D", "Marsh", cents=50),
    *(row("s2", d, "W") for d in range(1, 5)),  # four: does not
    row("s2", 10, "D", "Ridge", cents=999),
]
_ANY_PLACE = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", W], "v1": ["sum", ["if", D, "cents", 0]]}],
        ["filter", ["ge", "v0", 5]],
    ],
    result=["sum", "v1"],
)

SIGNED = (
    "What is the net total of adjustments in cents for Drift checks at Ridge, counting only weather stations "
    "that have at least 5 Leak checks?",
    "What is the net total of adjustments, in cents and with refunds subtracting, for Drift checks at Ridge, "
    "counting only weather stations that have at least 5 Leak checks?",
    "What is the total adjustment of Drift checks at Ridge at weather stations that have at least 5 Leak "
    "checks, with refunds counted as negative?",
)


@pytest.mark.parametrize("q", SIGNED)
def test_a_signed_total_with_a_detached_clause_and_restatements(q):
    r = binding(53)
    _edits_are_source_ranges(q, r)
    assert not span_gaps.missing(q, r)
    _exact(q, r, _CENTS, -200)
    assert _run(_ANY_PLACE, _CENTS) == -150 and _blocked(q, r, _ANY_PLACE)


@pytest.mark.parametrize(
    "q,rows,expected",
    [
        (
            "What is the total reading count of Leak checks at weather stations that have at least 15 Drift "
            "checks?",
            _UNITS,
            12,
        ),
        (
            "What is the total adjustment of Drift checks at Ridge at weather stations that have at least 5 "
            "Leak checks?",
            _CENTS,
            -200,
        ),
    ],
)
def test_a_qualified_total_review_is_offered_as_the_bounded_choice(q, rows, expected):
    r = binding(53)
    assert _branches(q, r) == [{"choice"}, {"skip"}]
    _exact(q, r, rows, expected)


def test_plans_are_the_same_only_up_to_written_row_definitions_and_names():
    inline = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", D], "v1": ["sum", ["if", W, "units", 0]]}],
            ["filter", ["ge", "v0", 15]],
        ],
        result=["sum", "v1"],
    )
    derived = dict(
        steps=[
            ["derive", {"v1": ["if", W, "units", 0]}],
            ["group", ["entity"], {"v0": ["count_if", D], "v2": ["sum", "v1"]}],
            ["filter", ["ge", "v0", 15]],
        ],
        result=["sum", "v2"],
    )
    other = dict(inline, steps=[inline["steps"][0], ["filter", ["ge", "v0", 14]]])
    assert _plain(inline) == _plain(derived) and _plain(inline) != _plain(other)
    assert _same_plans({"a": dict(typed=inline)}, {"b": dict(typed=derived)})
    assert not _same_plans({"a": dict(typed=other)}, {"b": dict(typed=derived)})
    # A row definition used outside an aggregate is not written in place: no claim of equality.
    used = dict(derived, steps=[derived["steps"][0], ["filter", ["gt", "v1", 0]], *derived["steps"][1:]])
    assert _plain(used) is None and not _same_plans({"a": dict(typed=inline)}, {"b": dict(typed=used)})


# 3. Restatements: removed when they agree, refused when they contradict.

_WINDOWS = _window("W", "D", "Dune", "Marsh")
WINDOW = (
    "At how many weather stations did a Leak check take place between 1 and 14 calendar days after that "
    "station's first Drift check"
)
AGREEING = (
    WINDOW + ", counting both the 1st and the 14th day as inside the window?",
    "How many weather stations recorded a Leak check between 1 and 14 days after their first Drift check, "
    "counting both the 1st and the 14th day?",
)


@pytest.mark.parametrize("q", AGREEING)
def test_an_inclusive_endpoint_restatement_with_the_same_bounds_changes_nothing(q):
    r = binding(53)
    assert "restatement" in _roles(q, r)
    assert not span_gaps.missing(q, r)
    _exact(q, r, _WINDOWS, 2)


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations recorded a Leak check between 1 and 14 days after their first Drift "
        "check, counting both the first and the fourteenth day?",
        "How many weather stations recorded a Leak check between 1 and 14 days after their first Drift check "
        "(counting both the 1st and the 14th day)?",
    ],
)
def test_an_option_the_question_s_own_wording_rejects_is_never_offered(q):
    # Ordinal words and a parenthesis agree with the window, but the stage obligations of the
    # question's own wording, which decide every choice, reject the plan. A choice that could never
    # be admitted is not offered: the question is refused, and no word of it is a missing fact.
    r = binding(53)
    assert "restatement" in _roles(q, r)
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        for choice in branch.get("properties", {}).get("choice", {}).get("enum", []):
            assert span_path.decide(q, _reply(choice=choice), r).kind == "sql"
    assert not [p for p in _admitted(q, r) if _run(p, _WINDOWS) != 2]
    assert not span_gaps.missing(q, r)


CONTRADICTING = (
    (WINDOW + ", counting both the 2nd and the 14th day as inside the window?", AGREEING[0], _WINDOWS),
    (WINDOW + ", excluding the 14th day?", AGREEING[0], _WINDOWS),
    (WINDOW + ", exclusive?", AGREEING[0], _WINDOWS),
    (
        "What is the net total of adjustments, excluding refunds, for Drift checks at Ridge, counting only "
        "weather stations that have at least 5 Leak checks?",
        SIGNED[0],
        _CENTS,
    ),
    (
        "What is the net total of adjustments, ignoring negative amounts, for Drift checks at Ridge, "
        "counting "
        "only weather stations that have at least 5 Leak checks?",
        SIGNED[0],
        _CENTS,
    ),
    (
        "What is the net total of adjustments, in dollars, for Drift checks at Ridge, counting only weather "
        "stations that have at least 5 Leak checks?",
        SIGNED[0],
        _CENTS,
    ),
    (
        "What is the total adjustment of Drift checks at Ridge at weather stations that have at least 5 Leak "
        "checks, with refunds counted as positive?",
        SIGNED[0],
        _CENTS,
    ),
)


@pytest.mark.parametrize("q,agreeing,rows", CONTRADICTING)
def test_a_contradicting_restatement_is_refused_on_every_wire(q, agreeing, rows):
    r = binding(53)
    assert span_restate.REFUSED in lexical(q, r).refused
    assert "unsupported:restatement" in refusals(q, r)
    # Only the skip: no plan, no choice, and no word of the restatement as a missing fact.
    assert _branches(q, r) == [{"skip"}]
    assert not span_gaps.missing(q, r)
    right = _admitted(agreeing, r)[0]
    assert "unsupported:restatement" in violations(q, r, right) and _blocked(q, r, right)
    assert span_path.decide(q, _reply(skip=True), r).kind == "blocked"


def test_a_released_term_is_never_a_sign_word():
    q = "What is the total amount of Debit entries, excluding credits?"
    assert span_restate.REFUSED not in lexical(q, LEDGER).refused
    assert "unsupported:restatement" not in refusals(q, LEDGER)


_ABSENT = [row("s1", 1, "W"), row("s2", 1, "D"), row("s3", 1, "D"), row("s3", 2, "V")]


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations recorded no Leak checks at all?",
        "How many weather stations recorded no Leak checks whatsoever?",
    ],
)
def test_an_emphatic_after_an_absence_changes_nothing(q):
    r = binding(53)
    assert "restatement" in _roles(q, r)
    _exact(q, r, _ABSENT, 2)


def test_a_parent_coverage_clause_keeps_its_own_words():
    q = (
        "How many work orders had no Completed operations at Pulley, including orders with no operations "
        "at all?"
    )
    assert "restatement" not in _roles(q, binding(52))


# 4. Missing facts are noun phrases naming absent data.


def test_the_operand_of_an_unsupported_average_is_offered_as_the_missing_fact():
    r = binding(53)
    q = "What was the average quality rating given for checks at each weather station?"
    assert span_gaps.missing(q, r) == ("quality rating",)
    assert _branches(q, r) == [{"missing"}, {"skip"}]
    found = span_path.decide(q, _reply(missing="quality rating"), r)
    assert found.kind == "gap" and found.missing == ("quality rating",) and found.sql is None
    assert span_path.decide(q, _reply(skip=True), r).kind == "blocked"
    # The operation itself, an operand the release holds, and a generic measure are never facts.
    assert not span_gaps.missing("What is the average dye cost of Tinted treatments?", binding(51))
    assert not span_gaps.missing("What is the average wait time of Drift checks?", r)


def test_fragments_are_never_offered():
    r = binding(53)
    q = WINDOW + ", counting both the 2nd and the 14th day as inside the window?"
    for name in ("as inside", "st", "th", "nd", "window", "inside the window"):
        assert not span_gaps.fact(name, q, r)
    assert span_gaps._trimmed(["dogs", "rather"]) == ["dogs"]
    assert span_gaps._trimmed(["as", "inside"]) == []
    assert span_gaps._trimmed(["th"]) == [] and span_gaps._trimmed(["window", "st"]) == ["window"]
    # A real gap is still offered.
    q = "How many weather stations recorded at least two Drift checks with a scheduled start time?"
    assert "scheduled start time" in span_gaps.missing(q, r)


# 5. Whole-population words.

_PEAKS = [
    row("s1", 1, "D", "Ridge"),
    row("s1", 1, "W", "Ridge"),
    row("s2", 1, "D", "Marsh"),
    row("s2", 1, "D", "Marsh"),  # day 1: four checks, two per station and per network
    *(row("s1", 2, "W", "Ridge") for _ in range(3)),  # day 2: three, all at one station
]
_PER_STATION_DAY = dict(
    steps=[["group", ["entity", "day"], {"v0": ["count"]}], ["group", [], {"v1": ["max", "v0"]}]],
    result=["sum", "v1"],
)

WHOLE = (
    "What is the highest number of checks recorded on any one calendar day across the whole network?",
    "What is the highest number of checks recorded on any one calendar day network-wide?",
    "What is the highest number of checks recorded on a single day across the entire network?",
    "What is the highest number of checks recorded on any one calendar day overall?",
    "What is the peak number of checks on a single calendar day, network-wide?",
)


@pytest.mark.parametrize("q", WHOLE)
def test_a_whole_population_word_restricts_nothing_and_never_raises(q):
    r = binding(53)
    assert "whole-population" in _roles(q, r)
    for call in (span_path.request, span_path.route, span_path.kind, span_path.audit):
        call(q, r)  # no public call raises
    _exact(q, r, _PEAKS, 4)
    assert _run(_PER_STATION_DAY, _PEAKS) == 3 and _blocked(q, r, _PER_STATION_DAY)


def test_a_real_place_outside_the_release_keeps_its_hazard():
    r = binding(53)
    q = "What is the highest number of checks recorded on any one calendar day across the whole Mesa network?"
    assert span_path.route(q, r) == "outside"
    with pytest.raises(ValueError):
        span_path.request(q, r)


def test_a_closed_collective_is_the_whole_population_on_a_release_without_that_noun():
    q = "What is the highest number of tasting sessions recorded on any one day across the whole network?"
    assert "whole-population" in _roles(q, TEA)
    rows = [dict(x, status="Q", area="Harbour" if x["area"] == "Ridge" else "Uptown") for x in _PEAKS]
    _exact(q, TEA, rows, 4)


def test_a_collective_that_is_a_release_term_keeps_its_meaning():
    q = "What is the highest number of ledger entries recorded on any one day across the whole group?"
    assert "whole-population" not in _roles(q, LEDGER)


# 6. A value inside a whole-population list.

_RIDGE_UNITS = [
    row("s1", 1, "D", "Ridge", units=5),
    row("s2", 1, "W", "Ridge", units=6),  # day 1 at Ridge: 11, at most 6 per station
    row("s3", 1, "D", "Marsh", units=20),  # day 1 in all networks: 31
    row("s1", 2, "D", "Ridge", units=8),  # day 2 at Ridge: 8, one station
]


def _peak(keys: list[str], spec: list, before: list | None = None) -> dict:
    return dict(
        steps=[*(before or []), ["group", keys, {"v0": spec}], ["group", [], {"v1": ["max", "v0"]}]],
        result=["sum", "v1"],
    )


def test_a_value_inside_a_whole_population_list_never_reaches_a_regrouped_peak():
    r = binding(53)
    q = (
        "What was the highest total reading count on a single day across all Ridge networks and weather "
        "stations?"
    )
    earlier = (
        _peak(["entity", "day"], ["sum", ["if", RIDGE, "units", 0]]),  # the earlier wire's two options
        _peak(["entity", "day"], ["sum", "units"], [["filter", RIDGE]]),
    )
    ignoring = (_peak(["day"], ["sum", "units"]), _peak(["entity", "day"], ["sum", "units"]))
    assert [_run(p, _RIDGE_UNITS) for p in (*earlier, *ignoring)] == [8, 8, 31, 20]
    for plan in (*earlier, *ignoring):
        assert violations(q, r, plan) and _blocked(q, r, plan)
    for text in (
        "group entity+day; report max(sum(units,p1))",
        "keep p1; group entity+day; report max(sum(units))",
        "group day; report max(sum(units))",
    ):
        assert span_path.check(q, text, r)["verdict"] != "admitted"
    assert not [p for p in _admitted(q, r) if _run(p, _RIDGE_UNITS) != 11]
