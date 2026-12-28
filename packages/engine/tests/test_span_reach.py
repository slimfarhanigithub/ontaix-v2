"""Public reach of the lexical front end, universal days and separate peak grains.

Questions are invented for QA (my own wordings) over the synthetic release bindings and over the
novel lending release of test_span_normal. Grounding, the reader, the frame, the parser, the
checker, lowering and the guards are the real modules; nothing is patched. Each admitted plan is
run by trial.span_eval over rows built so that each wrong reading gives another number.
"""

import pytest

from tests.test_span_normal import _SUBSETS, LOANS, _admitted, _blocked, _counted, _peak, _state
from trial import stage_path
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_eval import evaluate, row
from trial.span_examples import ACROSS_DAYS, DAILY_PLAN
from trial.span_guard import violations
from trial.span_invariants import report_keys, separate_grain, universal_days
from trial.span_normal import lexical, normalize, wording
from trial.synth_ground import ground


def _release(d: int):
    return LOANS if d == 54 else binding(d)


# Several natural phrasings of one count, in two domains (one a novel release). Each must be
# rewritten by the front end into one form and reach exact public choices.

_DRIFT_ROWS = [
    row("s1", 1, "D"),
    row("s1", 2, "D"),
    row("s2", 1, "D"),
    row("s2", 2, "V"),
    *(row("s3", d, "D") for d in (1, 2, 3)),
]
_RENEWED_ROWS = [row("m1", 1, "N"), row("m1", 5, "N"), row("m2", 1, "N"), row("m2", 2, "O")]

PHRASINGS = (
    (53, "How many weather stations recorded Drift checks at least twice?", _DRIFT_ROWS, 2),
    (53, "How many weather stations recorded Drift at least twice?", _DRIFT_ROWS, 2),
    (53, "How many weather stations recorded a Drift check on at least two occasions?", _DRIFT_ROWS, 2),
    (53, "How many weather stations recorded a Drift check two or more times?", _DRIFT_ROWS, 2),
    (53, "How many weather stations recorded multiple Drift checks?", _DRIFT_ROWS, 2),
    (53, "How many weather stations recorded not fewer than 2 Drift checks?", _DRIFT_ROWS, 2),
    (54, "How many library members had Renewed loans at least twice?", _RENEWED_ROWS, 1),
    (54, "How many library members had a Renewed loan on two or more occasions?", _RENEWED_ROWS, 1),
    (54, "How many library members had multiple Renewed loans?", _RENEWED_ROWS, 1),
    (54, "How many library members had a Renewed loan more than once?", _RENEWED_ROWS, 1),
)
_RIGHT = {53: _counted("D", "ge", 2), 54: _counted("N", "ge", 2)}


@pytest.mark.parametrize("d,q,rows,expected", PHRASINGS)
def test_each_phrasing_of_a_count_reaches_exact_public_choices(d, q, rows, expected):
    r = _release(d)
    found = normalize(q, r)
    assert found.edits and found.text != q, "the construction must be read by the front end"
    assert all(q[e.start : e.end] == e.source and e.justification for e in found.edits)
    right = _RIGHT[d]
    assert evaluate(right, rows) == expected
    assert violations(q, r, right) == ()
    admitted = _admitted(q, r)
    assert admitted, "a supported count must reach a public option"
    assert all(evaluate(p, rows) == expected for p in admitted)


@pytest.mark.parametrize("d,q,rows,expected", PHRASINGS)
def test_a_wrong_bound_for_each_phrasing_is_blocked(d, q, rows, expected):
    r = _release(d)
    code = "D" if d == 53 else "N"
    for wrong in (_counted(code, "ge", 3), _counted(code, "eq", 2), _counted(code, "ge", 1)):
        if evaluate(wrong, rows) == expected:
            continue  # a mutation these rows cannot tell apart is not evidence either way
        assert violations(q, r, wrong) != () and _blocked(q, r, wrong)


@pytest.mark.parametrize(
    "q,text",
    [
        (
            "How many weather stations recorded Drift checks at least twice?",
            "How many weather stations recorded at least 2 Drift checks?",
        ),
        (
            "How many weather stations recorded Drift at least twice?",
            "How many weather stations recorded at least 2 Drift check?",
        ),
        (
            "How many weather stations recorded a Signal loss check on more than one occasion?",
            "How many weather stations recorded more than 1 Signal loss check?",
        ),
        (
            "How many weather stations recorded a Drift check at Ridge two or more times?",
            "How many weather stations recorded at least 2 Drift check at Ridge?",
        ),
        (
            "How many weather stations recorded not more than 3 Leak checks?",
            "How many weather stations recorded at most 3 Leak checks?",
        ),
        (
            "How many weather stations recorded at least 2 Drift checks on the same check date?",
            "How many weather stations recorded at least 2 Drift checks on the same date?",
        ),
        (
            "Which weather stations' checks were Drift checks?",
            "Which weather stations checks were Drift checks?",
        ),
    ],
)
def test_release_derived_normal_forms_are_exact_per_occurrence(q, text):
    # The lexical layer itself; `normalize` may hand a question over to the typed chart.
    found = lexical(q, binding(53))
    assert found.text == text
    for e in found.edits:
        assert q[e.start : e.end] == e.source and e.role and e.justification


def test_a_multiword_status_is_counted_as_one_value():
    found = lexical("How many weather stations recorded Signal loss checks at least twice?", binding(53))
    (edit,) = found.edits
    assert edit.source == "Signal loss checks at least twice"
    assert edit.binding == "ge 2 over 'Signal loss checks'"


# Negative controls: what the front end does not prove stays exactly as written.


@pytest.mark.parametrize(
    "q,reason",
    [
        ("How many weather stations recorded no Drift checks more than once?", "phrase-led-by-operator"),
        ("How many weather stations recorded Drift or Leak checks at least twice?", "phrase-led-by-operator"),
        (
            "How many weather stations recorded a Leak check and Drift checks at least twice?",
            "phrase-led-by-operator",
        ),
        ("How many weather stations recorded a Drift at least twice?", "phrase-led-by-operator"),
        ("How many weather stations recorded a Drift check on two occasions?", "bare-multiplier"),
        (
            "How many weather stations recorded a Drift check on two separate occasions?",
            "occasions-qualified",
        ),
        ("How many weather stations recorded multiple stations?", "quantifier-without-event"),
        ("Which stations recorded a check on the Drift check date?", "field-label-qualified"),
        (
            "How many weather stations recorded a Drift check by a technician at least twice?",
            "phrase-not-one-event",
        ),
    ],
)
def test_an_unproven_form_is_left_as_written_with_its_reason(q, reason):
    found = lexical(q, binding(53))
    assert found.text == q and found.edits == () and reason in found.refused


def test_an_unknown_noun_is_never_erased():
    r = binding(53)
    q = "How many weather stations recorded a Drift check by a technician at least twice?"
    assert "technician" in wording(q, r)
    assert not compose(q, r).options and _admitted(q, r) == []


def test_the_defaults_never_read_the_new_forms():
    r = binding(53)
    for q in (
        "How many weather stations recorded multiple Drift checks?",
        "How many weather stations recorded a Drift check on at least two occasions?",
        "How many weather stations recorded Drift at least twice?",
    ):
        with pytest.raises(ValueError):
            ground(q, r)  # the established grounding still refuses the word it cannot read


# A day field written with its other day word, in two domains.

_DAILY_ROWS = [
    row("s1", 1, "D"),
    row("s1", 1, "D"),  # two on one day
    row("s2", 1, "D"),
    row("s2", 2, "D"),  # two across days
]


@pytest.mark.parametrize(
    "d,q,code",
    [
        (53, "How many weather stations recorded at least 2 Drift checks on the same check date?", "D"),
        (51, "How many fabric batches had at least 2 Tinted treatments on the same treatment date?", "T"),
        (54, "How many library members had at least 2 Overdue loans on the same loan date?", "O"),
    ],
)
def test_a_day_field_label_reaches_the_daily_choices(d, q, code):
    r = _release(d)
    (edit,) = normalize(q, r).edits
    assert edit.role == "field-label"
    rows = [dict(x, status=code) for x in _DAILY_ROWS]
    counted = {"v0": ["count_if", _state(code)]}
    daily = dict(DAILY_PLAN, steps=[["group", ["entity", "day"], counted], DAILY_PLAN["steps"][1]])
    across = dict(ACROSS_DAYS, steps=[["group", ["entity"], counted], ACROSS_DAYS["steps"][1]])
    assert evaluate(daily, rows) == 1 and evaluate(across, rows) == 2
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 1 for p in admitted)
    assert violations(q, r, across) != () and _blocked(q, r, across)


# Universal days: every calendar day of a station, never one of them.

_TWO_DAYS = [
    *(row("s1", d, "D") for d in (1, 1, 2, 2)),  # two Drift checks on each day
    *(row("s2", d, "D") for d in (1, 1, 2)),
    row("s2", 2, "V"),  # two on day 1, one on day 2
    row("s3", 1, "D"),
    row("s3", 1, "V"),
    row("s3", 2, "D"),
    row("s3", 2, "V"),  # one on each day
]


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations recorded a Drift check at least twice every day?",
        "How many weather stations recorded at least two Drift checks each day?",
        "How many weather stations recorded at least 2 Drift checks per day?",
        "How many weather stations recorded at least 2 Drift checks on every calendar day?",
        "How many weather stations recorded a Drift check every day?",
    ],
)
def test_a_universal_day_condition_is_refused_on_every_wire(q):
    r = binding(53)
    # Every station is observed on both days: the existential and the total readings both
    # differ from the universal one (only s1 has two Drift checks on every day).
    assert evaluate(DAILY_PLAN, _TWO_DAYS) == 2 and evaluate(ACROSS_DAYS, _TWO_DAYS) == 3
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in (DAILY_PLAN, ACROSS_DAYS, _counted("D", "ge", 1)):
        broken = violations(q, r, plan)
        assert "unsupported:universal-days" in broken and _blocked(q, r, plan)


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations recorded at least 2 Drift checks on the same day?",
        "How many weather stations recorded a Drift check at least twice on the same day?",
    ],
)
def test_the_existential_day_reading_is_kept(q):
    r = binding(53)
    assert "unsupported:universal-days" not in violations(q, r, DAILY_PLAN)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _TWO_DAYS) == 2 for p in admitted)


@pytest.mark.parametrize(
    "tokens,universal",
    [
        ("how many @entity recorded at least 2 @s2 @event each day ?", True),
        ("how many @entity recorded a @s2 @event on all days ?", True),
        ("how many @entity recorded at least 2 @s2 @event daily ?", True),
        ("for each day , how many @entity recorded a @s2 @event ?", False),
        ("how many @event were recorded each day ?", False),
        ("how many @entity recorded at least 2 @s2 @event on the same day ?", False),
        ("how many @entity recorded a @s2 @event each day after their first @s4 @event ?", False),
    ],
)
def test_count_positions_tell_a_universal_day_from_a_daily_grouping(tokens, universal):
    assert universal_days(tokens.split()) is universal


# Separate peak grain: a qualified population reported per another unit.

_LEAK = _state("W")
_NETWORK_ROWS = [
    row("s1", 1, "D", "Ridge"),
    row("s1", 2, "W", "Ridge"),
    row("s2", 1, "D", "Ridge"),
    row("s2", 2, "W", "Ridge"),
    row("s3", 1, "W", "Ridge"),  # not qualifying: no Drift check
]
_PER_STATION = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", _state("D")], "v1": ["count_if", _LEAK]}],
        ["filter", ["ge", "v0", 1]],
        ["group", [], {"v2": ["max", "v1"]}],
    ],
    result=["sum", "v2"],
)
_PER_NETWORK_ALL = _peak(["area"], _LEAK)


_STATIONS = "For weather stations with a Drift check, what is the highest number of Leak checks"


@pytest.mark.parametrize(
    "d,q",
    [
        (53, f"{_STATIONS} recorded by a network?"),
        (
            53,
            "What is the highest number of Leak checks recorded by a network among weather stations "
            "with a Drift check?",
        ),
        (53, f"{_STATIONS} on the same day?"),
        (
            51,
            "For fabric batches with a Tinted treatment, what is the highest number of Rinsed "
            "treatments recorded by a dye house?",
        ),
    ],
)
def test_a_separate_peak_grain_is_refused_on_every_wire(d, q):
    r = binding(d)
    # The right answer is 2 (two qualifying stations with one Leak check each in Ridge); the
    # per-station peak gives 1 and the per-network peak over every station gives 3.
    assert evaluate(_PER_STATION, _NETWORK_ROWS) == 1 and evaluate(_PER_NETWORK_ALL, _NETWORK_ROWS) == 3
    t = _tokens(q, r)
    assert separate_grain(t), t
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in (_PER_STATION, _PER_NETWORK_ALL, _peak(["entity"], _LEAK), _peak(["entity", "area"], _LEAK)):
        assert "unsupported:separate-grain" in violations(q, r, plan) and _blocked(q, r, plan)


def test_the_per_station_control_keeps_its_grain():
    r = binding(53)
    q = f"{_STATIONS} recorded by a single weather station?"
    t = _tokens(q, r)
    assert report_keys(t) == {"entity"} and not separate_grain(t)
    broken = violations(q, r, _PER_STATION)
    assert "unsupported:separate-grain" not in broken and "peak-rows" not in broken
    assert "peak-rows" in violations(q, r, _PER_NETWORK_ALL)


def test_a_qualifier_day_is_no_report_key():
    t = "among @entity with 2 @s2 @event on the same day , what is the highest total @cents ?".split()
    assert report_keys(t) == set() and not separate_grain(t)


@pytest.mark.parametrize(
    "d,q,code",
    [
        (53, "What is the highest number of Leak checks recorded by a network?", "W"),
        (51, "What is the highest number of Rinsed treatments recorded by a dye house?", "R"),
    ],
)
def test_a_peak_by_a_named_unit_binds_its_key_and_sign_on_every_configuration(d, q, code):
    r = binding(d)
    pred = _state(code)
    for keys in _SUBSETS:
        for signed in (pred, ["not", pred]):
            broken = "peak-rows" in violations(q, r, _peak(keys, signed))
            right = keys == ["area"] and signed == pred
            assert broken != right, (keys, signed)


def _tokens(q: str, r) -> list[str]:
    return stage_path._tokens(wording(q, r), r)
