"""Time-ordered relations, qualified parent totals, and recorded reasons for what is not read.

Questions are invented for QA over the synthetic release bindings. Grounding,
the frame, checking, lowering, compiling, screening, admission and the guards
are the real modules; nothing is patched. Plans are written from the lowering
rules and compared at the public entrypoint, whatever wire offers them.
"""

import pytest

from trial import frame_time, relation_path, span_path, synth_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_canon import canonical
from trial.span_compose import compose
from trial.span_examples import (
    ABSENT_ORDER,
    ANCHORED_CUES,
    ANY_NOT_AFTER,
    CANCELLED,
    COOCCUR,
    COOCCUR_PLAN,
    DEVELOPER,
    DRIFT,
    FANNED_OUT,
    LEAK,
    ORDERED,
    ORDERED_VARIANTS,
    PARENT_DAY,
    PARENT_DAY_PUBLIC,
    PARENT_DAY_RIGHT,
    PARENT_DAY_WRONG,
    PARENT_TOTAL,
    PARENT_VARIANTS,
    PAUSED,
    PRESENT_ORDER,
    SCOPE_FILTERED,
    SCOPE_MERGED,
    SCOPE_PLAN,
    SCOPE_QUESTION,
    SEQUENCE,
    SEQUENCE_TEXT,
    TEMPORAL_REFUSED,
    UNORDERED,
    parent_day,
)
from trial.span_frame import read
from trial.span_guard import compared, cues, relations, violations
from trial.suggestion_catalog import compact
from trial.synth_ground import ground

READ = (*ORDERED, *ORDERED_VARIANTS, *PARENT_TOTAL, *PARENT_VARIANTS)


def _reply(**obj) -> dict:
    return payload(compact(obj))


_CAP = 48


def _values(props: dict) -> list[dict]:
    """Every reply object one schema branch allows when each field is an enum, const or such object."""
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


def _reachable(q: str, r, wire=span_path) -> list[dict]:
    """Every exact plan program() admits for any reply the public request allows.

    Choices, report and roles, or an accept: every branch whose fields are enums or consts.
    """
    out = []
    for branch in wire.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            chosen = wire.program(q, _reply(**obj), r)
            if chosen is not None:
                out.append(chosen["typed"])
    return out


def _names(plan: object) -> list[str]:
    out: list[str] = []
    if isinstance(plan, dict):
        out += list(plan.get("rollup") or {})
        for s in [*plan.get("before", []), *plan.get("steps", [])]:
            keyed = isinstance(s, list) and s and s[0] in ("group", "window", "derive")
            if keyed and isinstance(s[-1], dict):
                out += [k for k in s[-1] if k not in out]
    return out


def _norm(plan: object) -> object:
    """A plan with its computed measure names renamed in order of definition."""
    rename = {k: f"m{i}" for i, k in enumerate(dict.fromkeys(_names(plan)))}

    def sub(node: object) -> object:
        if isinstance(node, dict):
            return {rename.get(k, k): sub(v) for k, v in node.items()}
        if isinstance(node, list):
            return [sub(x) for x in node]
        return rename.get(node, node) if isinstance(node, str) else node

    return sub(plan)


def _same_shape(a: object, b: object) -> bool:
    """Structural equality up to the names of computed measures (two wires may name them differently)."""
    return _norm(a) == _norm(b)


@pytest.mark.parametrize("d,q,text,plan", READ)
def test_the_frame_derives_the_written_program(d, q, text, plan):
    r = binding(d)
    canon = canonical(q)
    frame = read(ground(canon.question, r), canon)
    found = span_path.check(q, text, r)
    assert found["verdict"] == "admitted" and found["typed"] == plan and found["exact"]
    assert frame.spans and frame.spans[-1].role == "punct"


@pytest.mark.parametrize("d,q,text,plan", READ)
def test_each_wording_composes_its_plan_and_meets_every_obligation(d, q, text, plan):
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed" and found.reason == ""
    assert plan in [x["typed"] for x in found.options.values()]
    assert all(violations(q, r, x["typed"]) == () for x in found.options.values())


@pytest.mark.parametrize("d,q,text,plan", READ)
def test_each_plan_is_reachable_at_the_public_entrypoint(d, q, text, plan):
    r = binding(d)
    reachable = _reachable(q, r)
    assert plan in reachable or any(_same_shape(plan, p) for p in reachable)
    assert all(violations(q, r, p) == () for p in reachable)


def test_strict_and_inclusive_anchors_are_different_plans():
    (d, q1, _, strict), (_, q2, _, inclusive) = ORDERED[0], ORDERED[1]
    assert strict != inclusive
    r = binding(d)
    assert strict not in _reachable(q2, r) and inclusive not in _reachable(q1, r)


def test_event_day_phrases_and_ownership_endings_keep_anchor_and_report_filters_apart():
    for d, q, text, plan in ORDERED_VARIANTS:
        r = binding(d)
        canon = canonical(q)
        frame = read(ground(canon.question, r), canon)
        # The reported rows keep their own value; the anchor keeps its own value.
        assert frame.report == "measure" and len(frame.left) == 2
        assert frame.left[1].startswith("day") and frame.left[1].endswith("(p2)")
        assert span_path.check(q, text, r)["typed"] == plan


def test_a_composed_anchored_condition_turns_a_written_program_wire_into_a_choice():
    # The synthesis path can only ask the model to write this program; the span path offers it.
    d, q, text, plan = ORDERED[5]
    r = binding(d)
    assert synth_path.kind(q, r) == "program"
    assert span_path.kind(q, r) == "span"
    chosen = span_path.program(q, _reply(choice=span_path.binding(q, r, plan)), r)
    assert chosen is not None and chosen["typed"] == plan and chosen["roles"]["source"] == "span"


def test_an_ordering_without_its_day_comparison_and_a_fanned_out_parent_amount_are_refused():
    d, q, _, plan = ORDERED[0]
    r = binding(d)
    assert violations(q, r, plan) == ()
    assert "order" in violations(q, r, UNORDERED)
    d, q, _, plan = PARENT_TOTAL[0]
    r = binding(d)
    assert violations(q, r, plan) == ()
    assert "parent-once" in violations(q, r, FANNED_OUT)


_MEANS = {
    "after": lambda d: d > 0,
    "on or after": lambda d: d >= 0,
    "before": lambda d: d < 0,
}
_OPS = {
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
    "eq": lambda a, b: a == b,
}


def _value(node: object, d: int, anchor: str = "opened") -> int | None:
    """The integer an operand takes when the event day is d days after the anchor day (day 0).

    ["days", start, end] is end minus start; "day" is d and the anchor is 0. Anything else
    (a count, a status) is not a date operand.
    """
    if node == "day":
        return d
    if node == anchor:
        return 0
    if node == ["days", anchor, "day"]:
        return d
    if node == ["days", "day", anchor]:
        return -d
    if type(node) is int:
        return node
    return None


def _direct_tests(plan: object, anchor: str = "opened") -> list[list]:
    """Every comparison of the plan whose two operands are both date terms of day and anchor."""
    found: list[list] = []

    def walk(node: object) -> None:
        if isinstance(node, list):
            dated = any(isinstance(x, (str, list)) and _value(x, 0, anchor) is not None for x in node[1:])
            if len(node) == 3 and node[0] in _OPS and dated:
                if all(_value(x, 0, anchor) is not None for x in node[1:]):
                    found.append(node)
            for x in node:
                walk(x)
        elif isinstance(node, dict):
            for x in node.values():
                walk(x)

    walk(plan)
    return found


def _holds(tests: list[list], d: int, anchor: str = "opened") -> bool:
    out = True
    for op, a, b in tests:
        x, y = _value(a, d, anchor), _value(b, d, anchor)
        assert x is not None and y is not None
        out = out and _OPS[op](x, y)
    return out


@pytest.mark.parametrize("d,q,cue", PARENT_DAY)
def test_a_direct_child_to_parent_day_difference_keeps_its_direction_and_strictness(d, q, cue):
    # A released difference ["days", start, end] is end minus start; a route may compute the
    # order with it directly, without a window. Its direction and strictness must be the cue's.
    r = binding(d)
    for test in PARENT_DAY_RIGHT[cue]:
        # The example itself is confirmed numerically before the guard reads it.
        assert all(_holds([test], x) == _MEANS[cue](x) for x in range(-5, 6)), test
        assert "order" not in violations(q, r, parent_day(test)), test
    for test in PARENT_DAY_WRONG[cue]:
        assert "order" in violations(q, r, parent_day(test)), test


@pytest.mark.parametrize("d,q,cue", PARENT_DAY)
def test_no_public_reply_admits_a_wrongly_ordered_parent_day_plan(d, q, cue):
    r = binding(d)
    # The span frame reads the parent's own day as an anchor (opt-in grounding): each option it
    # composes states exactly the cue's relation; otherwise it composes nothing.
    found = compose(q, r)
    assert found.stage == "composed" or not found.options
    for selected in found.options.values():
        assert violations(q, r, selected["typed"]) == ()
        assert _parent_days(selected["typed"]) == {x for x in range(-5, 6) if _MEANS[cue](x)}
    for plan in _reachable(q, r):
        assert violations(q, r, plan) == ()
        # Any direct day condition a public reply admits means exactly what the cue says.
        tests = _direct_tests(plan)
        if tests:
            assert all(_holds(tests, x) == _MEANS[cue](x) for x in range(-5, 6))


def _parent_days(plan: dict) -> set[int]:
    """The days d = event day - parent opening day the plan's single date relation admits."""
    (rel,) = relations(plan)
    a, b, low, high = rel
    assert {a, b} == {"day", "opened"}
    out = set()
    for x in range(-5, 6):
        diff = x if b == "day" else -x  # the relation bounds b - a
        if (low is None or diff >= low) and (high is None or diff <= high):
            out.add(x)
    return out


def test_an_older_route_reaches_a_correctly_ordered_parent_day_plan():
    # Not vacuous: across these wordings, some public reply must admit a plan with a day relation,
    # and every such relation must mean exactly what its cue says.
    seen = 0
    for d, q, cue in PARENT_DAY_PUBLIC:
        r = binding(d)
        for plan in _reachable(q, r):
            assert violations(q, r, plan) == ()
            tests = _direct_tests(plan)
            if tests:
                seen += 1
                assert all(_holds(tests, x) == _MEANS[cue](x) for x in _SCAN), (q, plan)
    assert seen > 0


@pytest.mark.parametrize("d,q,module", DEVELOPER)
def test_an_exact_plan_of_an_earlier_developer_route_stays_reachable(d, q, module):
    r = binding(d)
    if module == "relation":
        plan = relation_path.candidate(q, r)
    else:
        (selected,) = frame_time.options(q, r)
        plan = selected["typed"]
    assert isinstance(plan, dict)
    # The guard accepts the earlier route's exact relation (a bounded window, an exact offset,
    # a separate cohort window) and does not widen or refuse it.
    assert violations(q, r, plan) == ()
    span = _reachable(q, r)
    earlier = _reachable(q, r, synth_path)
    # Whatever the earlier public wire reached is still reached, exactly, through the span wire.
    for p in earlier:
        if violations(q, r, p) == ():
            assert any(_same_shape(p, x) for x in span), p
    assert span and all(violations(q, r, p) == () for p in span)


_SCAN = [*range(-6, 7), -1000, 1000]
_ALLOWED = {
    "after": [{x for x in _SCAN if x > 0}],
    "on or after": [{x for x in _SCAN if x >= 0}],
    "before": [{x for x in _SCAN if x < 0}],
}


def _admitted(atoms: list[list], anchor: str) -> set[int]:
    return {x for x in _SCAN if _holds(atoms, x, anchor)}


def _mutations(anchor: str) -> list[list[list]]:
    """One- and two-sided conditions on the event day against an anchor, every op and offset."""
    ops = ("gt", "ge", "lt", "le", "eq")
    singles: list[list] = []
    for op in ops:
        singles.append([op, "day", anchor])
        singles.append([op, anchor, "day"])
        for n in range(-3, 4):
            singles.append([op, ["days", anchor, "day"], n])
            singles.append([op, ["days", "day", anchor], n])
    out = [[s] for s in singles]
    # Two-ended windows in both orientations: days(anchor, day) is d, days(day, anchor) is -d.
    for gap in (["days", anchor, "day"], ["days", "day", anchor]):
        lows = [[op, gap, n] for op in ("ge", "gt") for n in (0, 1, 2)]
        highs = [[op, gap, n] for op in ("le", "lt") for n in (1, 2, 3, 4)]
        out += [[a, b] for a in lows for b in highs]
    return out


@pytest.mark.parametrize("d,q,spec,allowed", ANCHORED_CUES)
def test_the_order_guard_admits_exactly_the_stated_interval_on_an_anchor(d, q, spec, allowed):
    # Every mutation of op, offset, orientation and window is decided by its integer meaning:
    # admitted only when its days are exactly what the wording states.
    r = binding(d)
    sets = [_ALLOWED[x][0] if isinstance(x, str) else {y for y in _SCAN if y in x} for x in allowed]
    for atoms in _mutations("v0"):
        plan = dict(
            steps=[
                ["window", ["entity"], {"v0": [spec, ["if", DRIFT, "day"]]}],
                ["filter", ["and", LEAK, *atoms]],
            ],
            result=["count"],
        )
        admitted = _admitted(atoms, "v0") in sets
        assert ("order" not in violations(q, r, plan)) == admitted, atoms


@pytest.mark.parametrize("d,q,cue", PARENT_DAY)
def test_the_order_guard_admits_exactly_the_stated_interval_on_the_opening_day(d, q, cue):
    r = binding(d)
    for atoms in _mutations("opened"):
        admitted = _admitted(atoms, "opened") in _ALLOWED[cue]
        assert ("order" not in violations(q, r, parent_day_all(atoms))) == admitted, atoms


def parent_day_all(atoms: list[list]) -> dict:
    return dict(grain="detail", steps=[["filter", ["and", CANCELLED, *atoms]]], result=["count"])


def test_an_exact_adjacent_day_is_never_widened_to_every_later_day():
    d, q, spec, _ = ANCHORED_CUES[0]
    r = binding(d)
    window = ["window", ["entity"], {"v0": [spec, ["if", DRIFT, "day"]]}]
    exact = dict(
        steps=[window, ["filter", ["and", LEAK, ["eq", ["days", "v0", "day"], 1]]]],
        result=["count"],
    )
    later = dict(steps=[window, ["filter", ["and", LEAK, ["gt", "day", "v0"]]]], result=["count"])
    assert violations(q, r, exact) == ()
    assert "order" in violations(q, r, later)
    # And no public reply for this wording admits the widened plan.
    assert all(not _same_shape(later, p) for p in _reachable(q, r))


def test_bounds_of_unrelated_predicates_never_combine_into_an_exact_day():
    d, q, spec, _ = ANCHORED_CUES[0]
    r = binding(d)
    window = ["window", ["entity"], {"v0": [spec, ["if", DRIFT, "day"]]}]
    # A lower bound in the row filter and an upper bound inside a later count are two predicates.
    split = dict(
        steps=[
            window,
            ["filter", ["ge", ["days", "v0", "day"], 1]],
            ["group", ["entity"], {"v1": ["count_if", ["and", LEAK, ["le", ["days", "v0", "day"], 1]]]}],
        ],
        result=["sum", "v1"],
    )
    assert "order" in violations(q, r, split)


def test_two_different_relations_for_one_cue_are_ambiguous():
    d, q, _, _ = ANCHORED_CUES[2]
    r = binding(d)
    plan = dict(
        steps=[
            ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]], "v1": ["min", ["if", LEAK, "day"]]}],
            ["filter", ["and", LEAK, ["gt", "day", "v0"], ["gt", "day", "v1"]]],
        ],
        result=["count"],
    )
    assert "order" in violations(q, r, plan)


def test_the_anchor_kind_of_the_wording_is_kept():
    # "after each station's first Drift check" needs a first (min) anchor, never a last one.
    d, q, _, _ = ANCHORED_CUES[2]
    r = binding(d)
    last = dict(
        steps=[
            ["window", ["entity"], {"v0": ["max", ["if", DRIFT, "day"]]}],
            ["filter", ["and", LEAK, ["gt", "day", "v0"]]],
        ],
        result=["count"],
    )
    assert "order" in violations(q, r, last)


def test_a_count_before_the_cue_is_not_a_day_offset_and_later_than_is_no_measure_comparison():
    count = cues("how many @entity had at least 2 @s4 @event after their first @s2 @event ?".split())
    assert [(c.form, c.direction, c.anchor) for c in count] == [("plain", 1, "first")]
    later = "how many @s4 @event were recorded later than their first @s2 @event ?".split()
    assert not compared(later)
    assert [(c.form, c.direction) for c in cues(later)] == [("plain", 1)]
    no_later = cues("how many @s4 @event were recorded no later than their last @s2 @event ?".split())
    assert [(c.direction, c.inclusive, c.anchor) for c in no_later] == [(-1, True, "last")]
    # A genuine comparison of two measures is still one.
    assert compared("how many @entity had more @s4 @event than @s2 @event ?".split())


def test_a_parent_cohort_window_is_not_the_event_relation():
    d, q, _ = DEVELOPER[1]
    r = binding(d)
    cohort_only = dict(
        grain="parent",
        rollup={"v0": ["max", ["if", PAUSED, "day"]]},
        steps=[["window", [], {"v1": ["min", "opened"]}], ["filter", ["lt", ["days", "v1", "opened"], 8]]],
        result=["count"],
    )
    # The cohort bound does not stand in for "exactly 2 days after opening".
    assert "order" in violations(q, r, cohort_only)
    both = dict(
        cohort_only,
        steps=[
            ["window", [], {"v1": ["min", "opened"]}],
            ["filter", ["and", ["lt", ["days", "v1", "opened"], 8], ["eq", ["days", "opened", "v0"], 2]]],
        ],
    )
    assert "order" not in violations(q, r, both)
    widened = dict(
        cohort_only,
        steps=[
            ["window", [], {"v1": ["min", "opened"]}],
            ["filter", ["and", ["lt", ["days", "v1", "opened"], 8], ["ge", ["days", "opened", "v0"], 2]]],
        ],
    )
    assert "order" in violations(q, r, widened)


def test_interval_cues_are_read_with_both_endpoints_and_their_strictness():
    def read_cue(text: str):
        (cue,) = cues(text.split())
        return cue.direction, cue.form, cue.low, cue.high

    after = "how many @s4 @event were recorded {} after their first @s2 @event ?"
    assert read_cue(after.format("between 2 and 4 days")) == (1, "range", 2, 4)
    assert read_cue(after.format("from 1 through 3 calendar days")) == (1, "range", 1, 3)
    assert read_cue(after.format("less than 3 days")) == (1, "range", 1, 2)
    assert read_cue(after.format("on the next day")) == (1, "range", 1, 1)
    assert read_cue(after.format("2 or more days")) == (1, "at-least", 2, None)
    assert read_cue(after.format("more than 2 days")) == (1, "at-least", 3, None)
    before = "how many @s4 @event were recorded {} before their last @s2 @event ?"
    assert read_cue(before.format("on the previous day")) == (-1, "range", 1, 1)
    assert read_cue(before.format("within 3 days")) == (-1, "range", 1, 3)
    # Adjacent days stay distinct from every later or earlier day.
    assert read_cue(after.format("")) == (1, "plain", None, None)
    assert read_cue(after.format("about 2 days"))[1] == "vague"


@pytest.mark.parametrize("d,q", ABSENT_ORDER)
def test_no_over_an_ordered_relation_is_declined_on_every_route(d, q):
    r = binding(d)
    # Neither the existence of the negation nor any other plan is admitted for this wording.
    assert "absence-order" in violations(q, r, ANY_NOT_AFTER)
    assert compose(q, r).options == {}
    assert _reachable(q, r) == []
    for reply in (
        _reply(plan="group entity; qualify any(not p1 and day>first(p2)); report groups"),
        _reply(plan="group entity; qualify none(p1 and day>first(p2)); report groups"),
    ):
        found = span_path.decide(q, reply, r)
        assert found.kind != "sql" and found.sql is None
        assert span_path.program(q, reply, r) is None


def test_an_ordinary_ordered_existence_stays_reachable():
    d, q = PRESENT_ORDER
    r = binding(d)
    plan = dict(
        steps=[
            ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}],
            ["group", ["entity"], {"v1": ["count_if", ["and", LEAK, ["gt", "day", "v0"]]]}],
            ["filter", ["ge", "v1", 1]],
        ],
        result=["distinct", "entity"],
    )
    assert violations(q, r, plan) == ()
    assert any(_same_shape(plan, p) for p in _reachable(q, r))


def test_a_qualifying_ordered_pair_never_filters_the_separate_report():
    d, q = SCOPE_QUESTION
    r = binding(d)
    assert violations(q, r, SCOPE_PLAN) == ()
    assert "scope" in violations(q, r, SCOPE_MERGED)
    assert "scope" in violations(q, r, SCOPE_FILTERED)
    reachable = _reachable(q, r)
    # The frame's separate qualification and report stays offered; the merged readings never are.
    assert any(_same_shape(SCOPE_PLAN, p) for p in reachable)
    assert not any(_same_shape(SCOPE_MERGED, p) or _same_shape(SCOPE_FILTERED, p) for p in reachable)
    assert all(violations(q, r, p) == () for p in reachable)


@pytest.mark.parametrize("d,q", SEQUENCE)
def test_a_sequence_of_conditions_is_never_reduced_to_co_occurrence(d, q):
    r = binding(d)
    assert compose(q, r).reason == "frame:sequence-of-conditions"
    assert "order" in violations(q, r, COOCCUR_PLAN)
    # No public reply of any wire admits a plan, a written co-occurrence program included.
    assert _reachable(q, r) == []
    reply = _reply(plan=SEQUENCE_TEXT)
    found = span_path.decide(q, reply, r)
    assert found.kind != "sql" and found.sql is None
    assert span_path.program(q, reply, r) is None


def test_co_occurrence_without_a_sequence_stays_reachable():
    d, q = COOCCUR
    r = binding(d)
    assert violations(q, r, COOCCUR_PLAN) == ()
    assert any(_same_shape(COOCCUR_PLAN, p) for p in _reachable(q, r))


@pytest.mark.parametrize("d,q,reason", TEMPORAL_REFUSED)
def test_near_misses_are_not_composed_and_record_their_reason(d, q, reason):
    r = binding(d)
    found = compose(q, r)
    assert not found.options and found.reason == reason
    assert span_path.audit(q, r)["reason"] == reason
    assert span_path.kind(q, r) != "span"
    assert all(violations(q, r, p) == () for p in _reachable(q, r))
