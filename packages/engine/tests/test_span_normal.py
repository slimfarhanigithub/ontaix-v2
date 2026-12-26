"""The span path's lexical front end, its public reach, peak keys and day-set ownership.

Questions are invented for QA (my own wordings) over the synthetic release bindings and over a
novel event release built here, with vocabulary unrelated to the fixtures. Grounding, the
reader, the frame, the parser, the checker, lowering and the guards are the real modules;
nothing is patched. Each admitted plan is run by trial.span_eval over rows built so that each
wrong count gives another number: a supported question must reach a public option, and every
option it reaches must give the right number.
"""

from itertools import combinations

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial import span_path
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_eval import evaluate, row
from trial.span_guard import violations
from trial.span_normal import normalize, wording
from trial.suggestion_catalog import compact
from trial.synth_ground import ground

_CAP = 48
_ADMITTED = Decision("sql", True, "0" * 64, sql="SELECT 1")

# A novel event release: lending at a library, unrelated to every fixture.
LOANS = EventRelease(
    table="memory.ops.portable_54_book_loans",
    revision="loans-01",
    scope="approved-branches",
    item="book loan",
    entity="library member",
    fields=(
        "loan_id",
        "member_id",
        "loan_day",
        "loan_code",
        "page_count",
        "fee_cents",
        "staff_note",
        "branch_name",
        "renewal_hold",
    ),
    states=(("Returned", "R"), ("Overdue", "O"), ("Renewed", "N"), ("Lost", "L")),
    areas=("Northside", "Harbour", "Elmwood"),
    permitted_areas=("Northside", "Harbour", "Elmwood"),
    flag="renewal hold",
    definition="marker",
)


def _release(d: int):
    return LOANS if d == 54 else binding(d)


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _values(props: dict) -> list[dict]:
    keys = sorted(props)
    lists: list[list] = []
    for k in keys:
        spec = props[k]
        if "enum" in spec:
            lists.append(list(spec["enum"]))
        elif "const" in spec:
            lists.append([spec["const"]])
        elif spec.get("type") == "object" and isinstance(spec.get("properties"), dict):
            lists.append(_values(spec["properties"]))
        else:
            return []
    out: list[dict] = [{}]
    for k, options in zip(keys, lists, strict=True):
        out = [dict(x, **{k: v}) for x in out for v in options][:_CAP]
    return out


def _admitted(q: str, r) -> list[dict]:
    out = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            reply = _reply(**obj)
            decided = span_path.decide(q, reply, r)
            chosen = span_path.program(q, reply, r)
            assert (decided.kind == "sql") == (chosen is not None)
            if chosen is not None:
                out.append(chosen["typed"])
    return out


def _blocked(q: str, r, plan: dict) -> bool:
    decided = span_path.guarded(q, r, _ADMITTED, dict(typed=plan))
    return decided.kind == "blocked" and decided.attempted and decided.sql is None


def _state(code: str) -> list:
    return ["eq", "status", ["state", code]]


def _counted(code: str, op: str, n: int) -> dict:
    return dict(
        steps=[["group", ["entity"], {"v0": ["count_if", _state(code)]}], ["filter", [op, "v0", n]]],
        result=["distinct", "entity"],
    )


# The normal forms themselves: source range, role, binding, justification, and refusals.


def test_a_count_construction_is_rewritten_with_its_source_range_and_binding():
    r = binding(53)
    q = "How many weather stations recorded a Drift check at least twice?"
    found = normalize(q, r)
    (edit,) = found.edits
    assert q[edit.start : edit.end] == edit.source == "a Drift check at least twice"
    assert edit.text == "at least 2 Drift check" and edit.role == "count"
    assert edit.binding == "ge 2 over 'Drift check'" and edit.justification
    assert found.text == "How many weather stations recorded at least 2 Drift check?"


@pytest.mark.parametrize(
    "tail,written",
    [
        ("exactly three times", "exactly 3"),
        ("more than once", "more than 1"),
        ("at most twice", "at most 2"),
        ("2 times or more", "at least 2"),
        ("no fewer than 4 times", "at least 4"),
    ],
)
def test_each_comparator_keeps_its_own_bound(tail, written):
    r = binding(53)
    found = normalize(f"How many weather stations recorded a Leak check at Ridge {tail}?", r)
    assert [e.text for e in found.edits] == [f"{written} Leak check at Ridge"]


@pytest.mark.parametrize(
    "q,reason",
    [
        ("How many weather stations recorded a Drift check twice?", "bare-multiplier"),
        (
            "Which weather stations recorded twice the adjustment of another station?",
            "multiplier-of-amount",
        ),
        ("How many weather stations recorded a Drift check at least twice or more?", "two-comparators"),
        ("How many weather stations recorded a station at least twice?", "phrase-not-one-event"),
    ],
)
def test_an_unproven_construction_is_left_as_written_with_its_reason(q, reason):
    found = normalize(q, binding(53))
    assert found.text == q and found.edits == () and reason in found.refused


def test_questions_without_a_construction_are_untouched():
    r = binding(53)
    for q in (
        "How many weather stations recorded at least 2 Drift checks?",
        "Count each weather station once.",
        "How many Leak checks were recorded after each weather station's first Drift check?",
    ):
        assert wording(q, r) == q


# Public acceptance: every supported count reaches matching numerical public choices.

COUNTS = (
    (
        53,
        "How many weather stations recorded a Drift check at least twice?",
        [row("s1", 1, "D"), row("s1", 2, "D"), row("s2", 1, "D"), *(row("s3", d, "D") for d in (1, 2, 3))],
        2,
        _counted("D", "ge", 2),
    ),
    (
        51,
        "How many fabric batches had a Rinsed treatment exactly three times?",
        [
            *(row("b1", d, "R") for d in (1, 2, 3)),
            *(row("b2", d, "R") for d in (1, 2, 3, 4)),  # four is not exactly three
            row("b3", 1, "R"),
        ],
        1,
        _counted("R", "eq", 3),
    ),
    (
        53,
        "How many weather stations recorded a Leak check at Ridge more than once?",
        [
            row("s1", 1, "W", "Ridge"),
            row("s1", 2, "W", "Ridge"),
            row("s2", 1, "W", "Ridge"),
            row("s2", 2, "W", "Dune"),  # only one at Ridge
        ],
        1,
        dict(
            steps=[
                [
                    "group",
                    ["entity"],
                    {"v0": ["count_if", ["and", _state("W"), ["eq", "area", ["place", "Ridge"]]]]},
                ],
                ["filter", ["gt", "v0", 1]],
            ],
            result=["distinct", "entity"],
        ),
    ),
    (
        54,
        "How many library members had a Renewed loan at least twice?",
        [row("m1", 1, "N"), row("m1", 5, "N"), row("m2", 1, "N"), row("m2", 2, "O")],
        1,
        _counted("N", "ge", 2),
    ),
)


@pytest.mark.parametrize("d,q,rows,expected,right", COUNTS)
def test_a_normalized_count_reaches_exact_public_choices(d, q, rows, expected, right):
    r = _release(d)
    assert normalize(q, r).edits, "the construction must be read by the front end"
    assert evaluate(right, rows) == expected
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    assert all(evaluate(x["typed"], rows) == expected for x in found.options.values())
    admitted = _admitted(q, r)
    assert admitted, "a supported count must reach a public option"
    assert all(evaluate(p, rows) == expected for p in admitted)
    assert violations(q, r, right) == ()


@pytest.mark.parametrize("d,q,rows,expected,right", COUNTS)
def test_a_wrong_bound_for_a_normalized_count_is_blocked(d, q, rows, expected, right):
    r = _release(d)
    (step, (_, cond)) = right["steps"]
    op, name, n = cond
    for wrong_cond in ([op, name, n + 1], [{"ge": "eq", "eq": "ge", "gt": "ge"}[op], name, n]):
        wrong = dict(right, steps=[step, ["filter", wrong_cond]])
        if evaluate(wrong, rows) == expected:
            continue  # a mutation these rows cannot tell apart is not evidence either way
        assert violations(q, r, wrong) != () and _blocked(q, r, wrong)


def test_the_parent_grain_count_keeps_childless_parents_where_zero_qualifies():
    d = 52
    q = "How many work orders had a Paused operation at most once?"
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    parents = {"o1": 0, "o2": 0, "o3": 0}
    rows = [row("o1", 1, "P"), row("o1", 2, "P"), row("o2", 1, "P")]  # o3 has none
    assert all(evaluate(x["typed"], rows, parents) == 2 for x in found.options.values())


def test_the_defaults_never_read_a_count_construction():
    r = binding(53)
    q = "How many weather stations recorded a Drift check at least twice?"
    with pytest.raises(ValueError):
        ground(q, r)  # the established grounding still refuses the word it cannot read
    assert not compose("How many weather stations recorded a Drift check twice?", r).options


# Peak keys: exactly the grouping units the wording states, on every configuration.

_TINTED = _state("T")


def _peak(keys: list[str], pred: list) -> dict:
    return dict(
        steps=[["group", keys, {"v0": ["count_if", pred]}], ["group", [], {"v1": ["max", "v0"]}]],
        result=["sum", "v1"],
    )


_KEYS: tuple[str, ...] = ("entity", "day", "area")
_SUBSETS: list[list[str]] = [[str(k) for k in c] for n in (1, 2, 3) for c in combinations(_KEYS, n)]


@pytest.mark.parametrize(
    "q,wanted",
    [
        ("What is the highest number of Tinted treatments recorded on the same day?", {"day"}),
        ("What is the highest number of Tinted treatments recorded by one fabric batch?", {"entity"}),
        (
            "What is the highest number of Tinted treatments recorded by one fabric batch on the same day?",
            {"entity", "day"},
        ),
    ],
)
def test_a_peak_binds_its_exact_keys_and_signed_rows_on_every_configuration(q, wanted):
    r = binding(51)
    for keys in _SUBSETS:
        for pred in (_TINTED, ["not", _TINTED]):
            broken = "peak-rows" in violations(q, r, _peak(keys, pred))
            right = set(keys) == wanted and pred == _TINTED
            assert broken != right, (keys, pred)


# Day-set ownership of every qualifying clause.

_DAYS = [
    *(row("s1", 1, "V") for _ in range(3)),
    row("s1", 2, "W"),  # three Passed on day 1, a Leak check on day 2
    *(row("s2", 1, "V") for _ in range(3)),
    row("s2", 1, "W"),  # both on day 1
]


@pytest.mark.parametrize(
    "tail",
    [
        "and a Leak check on other days",
        "and a Leak check on a different day",
        "and a Leak check after that day",
    ],
)
def test_a_clause_on_another_day_set_is_refused_on_every_wire(tail):
    d = 53
    q = f"How many weather stations recorded at least 3 Passed checks on the same day {tail}?"
    r = binding(d)
    same_day = dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", _state("V")], "v1": ["count_if", _state("W")]}],
            ["filter", ["and", ["ge", "v0", 3], ["ge", "v1", 1]]],
        ],
        result=["distinct", "entity"],
    )
    assert evaluate(same_day, _DAYS) == 1  # it counts s2, never s1
    assert not compose(q, r).options and _admitted(q, r) == []
    broken = violations(q, r, same_day)
    assert any(x.startswith("unsupported:") for x in broken) and _blocked(q, r, same_day)


def test_a_clause_on_the_same_day_shares_the_grouping():
    d = 53
    q = "How many weather stations recorded at least 3 Passed checks and a Leak check on the same day?"
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _DAYS) == 1 for p in admitted)
