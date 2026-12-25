"""The opt-in span wire with guarded inheritance. No model, database or holdout text.

Questions are invented for QA over the synthetic release bindings. Routing,
grounding, the frame, the guards, checking, lowering, compiling, screening and
admission are never patched: every outcome comes from the real modules for the
binding under test. Reachability is asserted at the public entrypoint, whatever
wire offers the plan.
"""

from dataclasses import replace

import pytest

from trial import compose_review, span_gaps, span_path, stage_path, synth_path
from trial.candidate_adapter import Decision
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.grounded_five import _locked
from trial.portable_fixtures import binding
from trial.postgres_load import _sha
from trial.span_examples import (
    ABSENT,
    ACROSS_DAYS,
    ACROSS_STATIONS,
    CANON_REFUSED,
    CONTRADICTION,
    COOCCURRENCE,
    COUNTS,
    COUNTS_FILTERED,
    COUNTS_FILTERED_PLAN,
    COUNTS_LOWER,
    COUNTS_LOWER_PLAN,
    COUNTS_PLAN,
    DAILY,
    DAILY_ARTICLE,
    DAILY_ARTICLE_WRONG,
    DAILY_PLAN,
    DIFFERENCE,
    DIFFERENCE_BUILT,
    FAMILIES,
    FORCED_ZERO,
    GAPS,
    PEAK,
    PEAK_PLAN,
    REFUSED,
    SIGNED,
    SIGNED_PLAN,
    SIGNED_WRONG,
    TWO_READINGS,
)
from trial.span_guard import violations
from trial.suggestion_catalog import compact
from trial.synth_examples import ABSTAINED, ADMITTED, BUILT

STAGED = (
    "For fabric batches whose Tinted treatments cost more than 5000 cents in total, "
    "how many treatments were Rinsed?"
)
KNOWN = "For Tinted treatments at Lichen, what is the total dye cost?"
OUTSIDE = "How many Tinted treatments happened at woad dye house?"
URGENT = (
    "How many urgent work orders in Basin had no Cancelled operation, at least 2 Completed operations "
    "and a Paused operation at Pulley?"
)
# More clauses than the builder places, with a daily threshold the frame does not read:
# the written-program wire is reused and its decisions are guarded.
DAILY_WRITTEN = (
    53,
    "How many weather stations recorded at least 2 Drift checks on the same day, "
    "a Leak check at Ridge and a Passed check at Marsh?",
)
REACHED = (
    *FAMILIES,
    *((d, q, text, COUNTS_PLAN) for d, q, text in COUNTS),
    (*COUNTS_LOWER, COUNTS_LOWER_PLAN),
    (*COUNTS_FILTERED, COUNTS_FILTERED_PLAN),
)


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _same(call, *args):
    try:
        return ("ok", call(*args))
    except ValueError:
        return ("raised", None)


def _bounded(body: dict) -> None:
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8400
    assert len(compact(_locked(body)).encode()) <= 8500
    assert "SELECT " not in compact(body)


def _choice_ids(body: dict) -> list[str]:
    """The option identities one request offers; empty when it offers no choice."""
    branches = body["response_schema"]["oneOf"]
    choices = [b for b in branches if "choice" in b.get("properties", {})]
    return list(choices[0]["properties"]["choice"]["enum"]) if choices else []


def _skips(body: dict) -> bool:
    """Whether one request offers the explicit skip branch."""
    return any(b.get("properties") == {"skip": {"const": True}} for b in body["response_schema"]["oneOf"])


def _offered(q: str, r) -> list[str]:
    return _choice_ids(span_path.request(q, r))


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


def _reachable(q: str, r) -> list[dict]:
    """Every exact plan the public program() admits for the replies the public request allows."""
    out: list[dict] = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            chosen = span_path.program(q, _reply(**obj), r)
            if chosen is not None:
                out.append(chosen["typed"])
    return out


def _normal(plan: object) -> object:
    """A plan with its computed measure names renamed in order of definition.

    Two wires may name the same aggregates differently (v0 or v1); predicates,
    grouping keys, references to named aggregates and the result stay compared
    exactly.
    """
    names: list[str] = []
    if isinstance(plan, dict):
        rollup = plan.get("rollup")
        if isinstance(rollup, dict):
            names += list(rollup)
        for step in [*plan.get("before", []), *plan.get("steps", [])]:
            if isinstance(step, list) and step and step[0] in ("group", "window", "derive"):
                if isinstance(step[-1], dict):
                    names += [k for k in step[-1] if k not in names]
    rename = {k: f"m{i}" for i, k in enumerate(dict.fromkeys(names))}

    def sub(node: object) -> object:
        if isinstance(node, dict):
            return {rename.get(k, k): sub(v) for k, v in node.items()}
        if isinstance(node, list):
            return [sub(x) for x in node]
        if isinstance(node, str):
            return rename.get(node, node)
        return node

    return sub(plan)


def _offered_plans(q: str, r) -> list[dict]:
    out = []
    for identity in _offered(q, r):
        chosen = span_path.program(q, _reply(choice=identity), r)
        if chosen is not None:
            out.append(chosen["typed"])
    return out


def _admissions(q: str, r) -> list[tuple[dict, Decision, dict | None]]:
    """(reply object, decision, program) for every reply the public request allows that is admitted.

    Every branch whose fields are enums or consts is enumerated: a choice, a report with roles,
    an accept. Skip and missing branches never admit a calculation and are left out.
    """
    out = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            reply = _reply(**obj)
            found = span_path.decide(q, reply, r)
            if found.kind == "sql":
                out.append((obj, found, span_path.program(q, reply, r)))
    return out


@pytest.mark.parametrize("d,q,text,plan", REACHED)
def test_each_wording_reaches_its_plan_at_the_public_entrypoint(d, q, text, plan):
    r = binding(d)
    body = span_path.request(q, r)
    _bounded(body)
    admitted = _admissions(q, r)
    # Not vacuous: at least one real reply of the offered form admits exactly this plan.
    hits = [x for x in admitted if x[2] is not None and _normal(x[2]["typed"]) == _normal(plan)]
    assert hits, [x[0] for x in admitted]
    for obj, found, chosen in hits:
        assert chosen is not None
        assert found.attempted and found.sql and not found.missing
        assert {"typed", "sql"} <= set(chosen) and chosen["sql"]
        if "choice" in obj:
            assert chosen["sql"] == widened(chosen["typed"], r)
            # On a choice wire the option identity binds question, release and the exact plan,
            # and the decision digest is that of the one reply content.
            assert obj["choice"] == compose_review._identity(q, r, chosen["typed"])
            assert found.digest == _sha(_reply(**obj)["choices"][0]["message"]["content"])
            assert chosen["explanation"] == prepare(chosen["typed"], r).explanation
    # Every admission of every reply form meets every obligation.
    assert all(x[2] is not None and violations(q, r, x[2]["typed"]) == () for x in admitted)


@pytest.mark.parametrize("d,q,text,plan", REACHED)
def test_every_option_offered_for_a_wording_meets_every_obligation(d, q, text, plan):
    r = binding(d)
    plans = [x[2]["typed"] for x in _admissions(q, r) if x[2] is not None]
    assert any(_normal(p) == _normal(plan) for p in plans)
    assert all(violations(q, r, p) == () for p in plans)
    found = span_path.audit(q, r)
    assert found["policy"] in ("span", "earlier", "guarded")
    # A reused earlier choice is kept only when every one of its plans is guard-clean.
    if found["policy"] == "earlier":
        assert found["inherited"] and all(not x["guard"] for x in found["inherited"])
    # An unsafe earlier option is never offered.
    unsafe = {x["identity"] for x in found["inherited"] if x["guard"]}
    assert not unsafe & set(_offered(q, r))


def test_a_written_program_wire_becomes_a_bounded_choice():
    d, q, text = PEAK[0]
    r = binding(d)
    assert synth_path.kind(q, r) == "program"
    assert span_path.kind(q, r) == "span" and span_path.route(q, r) == "span"
    assert span_path.audit(q, r)["options"] == {compose_review._identity(q, r, PEAK_PLAN): text}
    chosen = span_path.program(q, _reply(choice=compose_review._identity(q, r, PEAK_PLAN)), r)
    assert chosen is not None and chosen["mode"] == "span" and chosen["roles"]["source"] == "span"
    assert span_path.check(q, chosen["roles"]["program"], r)["typed"] == PEAK_PLAN


@pytest.mark.parametrize("d,q", DAILY)
def test_an_unsafe_daily_option_is_never_offered_or_admitted(d, q):
    r = binding(d)
    reachable = _reachable(q, r)
    normals = [_normal(p) for p in reachable]
    # The emitted plan may name its aggregate differently; predicate, keys, references and the
    # distinct-entity result must be exactly those of the daily threshold.
    assert _normal(DAILY_PLAN) in normals
    assert _normal(ACROSS_STATIONS) not in normals and _normal(ACROSS_DAYS) not in normals
    assert all(violations(q, r, p) == () for p in reachable)
    for wrong in (ACROSS_STATIONS, ACROSS_DAYS):
        unsafe = compose_review._identity(q, r, wrong)
        assert unsafe not in _offered(q, r)
        assert span_path.decide(q, _reply(choice=unsafe), r).kind != "sql"


def test_a_count_comparison_is_never_read_on_rows_that_force_one_count_to_zero():
    d, q, _ = COUNTS[2]
    r = binding(d)
    reachable = _reachable(q, r)
    assert COUNTS_PLAN in reachable
    assert _normal(FORCED_ZERO) not in [_normal(p) for p in reachable]
    assert all(violations(q, r, p) == () for p in reachable)
    found = span_path.audit(q, r)
    unsafe = {x["identity"] for x in found["inherited"] if x["guard"]}
    assert not unsafe & set(_offered(q, r))
    for identity in unsafe:
        assert span_path.decide(q, _reply(choice=identity), r).kind != "sql"
        assert span_path.program(q, _reply(choice=identity), r) is None


def test_a_signed_magnitude_is_reachable_and_an_impossible_bound_never_is():
    d, q = SIGNED
    r = binding(d)
    reachable = _reachable(q, r)
    assert _normal(SIGNED_PLAN) in [_normal(p) for p in reachable]
    assert _normal(SIGNED_WRONG) not in [_normal(p) for p in reachable]
    assert all(violations(q, r, p) == () for p in reachable)
    wrong = compose_review._identity(q, r, SIGNED_WRONG)
    assert wrong not in _offered(q, r)
    assert span_path.decide(q, _reply(choice=wrong), r).kind != "sql"


@pytest.mark.parametrize("d,q,text", COUNTS[1:])
def test_a_count_comparison_is_never_a_co_occurrence_or_a_contradiction(d, q, text):
    r = binding(d)
    for wrong in (COOCCURRENCE, CONTRADICTION):
        identity = compose_review._identity(q, r, wrong)
        assert identity not in _offered(q, r)
        assert span_path.decide(q, _reply(choice=identity), r).kind != "sql"


def test_a_daily_threshold_on_an_article_day_is_denied_without_the_day_key():
    d, q = DAILY_ARTICLE
    r = binding(d)
    wrong = compose_review._identity(q, r, DAILY_ARTICLE_WRONG)
    assert wrong not in _offered(q, r)
    for reply in (_reply(choice=wrong), _reply(plan="group entity; qualify n1(rows(p1)); report groups")):
        found = span_path.decide(q, reply, r)
        assert found.kind != "sql" and found.sql is None
        assert span_path.program(q, reply, r) is None
    assert all(violations(q, r, p) == () for p in _offered_plans(q, r))


def test_a_written_unsafe_program_is_never_admitted_on_whatever_wire_owns_the_question():
    # The wire that owns this question is not assumed. A written day-only program is an attempt,
    # and it is never admitted nor described.
    d, q = DAILY_WRITTEN
    r = binding(d)
    wrong = "group day; qualify n1(rows(p1)) and any(p2 and p3) and any(p4 and p5); report distinct(entity)"
    found = span_path.decide(q, _reply(plan=wrong), r)
    assert found.kind != "sql" and found.sql is None and found.attempted
    assert span_path.program(q, _reply(plan=wrong), r) is None


def test_the_decision_guard_blocks_an_admitted_unsafe_plan_and_keeps_a_safe_one():
    # The guard every reused earlier wire passes through, on real admitted decisions and plans.
    d, q = DAILY[0]
    r = binding(d)
    admitted = Decision("sql", True, "0" * 64, sql="SELECT 1")
    for unsafe in (ACROSS_STATIONS, ACROSS_DAYS, FORCED_ZERO, SIGNED_WRONG):
        found = span_path.guarded(q, r, admitted, dict(typed=unsafe))
        assert found.kind == "blocked" and found.attempted and found.sql is None
    assert span_path.guarded(q, r, admitted, None).kind == "blocked"
    assert span_path.guarded(q, r, admitted, dict(typed=DAILY_PLAN)) == admitted
    for other in (Decision("invalid", True, "1" * 64), Decision("blocked", False, "2" * 64)):
        assert span_path.guarded(q, r, other, dict(typed=ACROSS_STATIONS)) == other


def test_a_day_only_program_the_chain_admits_is_refused_by_the_guard_on_every_wire():
    # The synthesis chain admits this day-only program for the daily wording (it only asks for "day"
    # in the grouping); the guard refuses it, and no public reply of any wire admits it.
    d, q = DAILY[0]
    r = binding(d)
    wrong = "group day; qualify n1(rows(p1)); report distinct(entity)"
    assert synth_path.check(q, wrong, r)["verdict"] == "admitted"
    assert span_path.check(q, wrong, r)["verdict"] == "rejected at guard"
    found = span_path.decide(q, _reply(plan=wrong), r)
    assert found.kind != "sql" and found.attempted
    assert span_path.program(q, _reply(plan=wrong), r) is None


def test_skip_is_the_neutral_abstention():
    d, q, _, _ = FAMILIES[0]
    r = binding(d)
    found = span_path.decide(q, _reply(skip=True), r)
    assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing
    assert span_path.program(q, _reply(skip=True), r) is None


def test_replies_outside_the_offered_grammar_never_reach_planning():
    d, q, text, plan = FAMILIES[0]
    r = binding(d)
    digest = compose_review._identity(q, r, plan)
    for reply in (
        dict(choice="0" * 16),
        dict(choice=digest.upper()),
        dict(choice=digest, skip=True),
        dict(skip=False),
        dict(plan=text),
        dict(compose=dict(result="rows")),
        dict(missing="urgent"),
        dict(sql="SELECT 1"),
    ):
        found = span_path.decide(q, _reply(**reply), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
        assert span_path.program(q, _reply(**reply), r) is None
    assert span_path.decide(q, _reply(plan=text), r).attempted
    assert span_path.decide(q, _reply(answer=229645), r).attempted


def test_an_option_cannot_bind_another_question():
    (d, q, _, plan), (_, other, _, _) = FAMILIES[0], FAMILIES[1]
    r = binding(d)
    stale = compose_review._identity(q, r, plan)
    assert span_path.decide(other, _reply(choice=stale), r).kind == "invalid"
    assert stale not in _offered(other, r)


def test_side_channels_are_incomplete():
    d, q, _, plan = FAMILIES[0]
    r = binding(d)
    digest = compose_review._identity(q, r, plan)
    outside = _reply(choice=digest)
    outside["choice"] = digest
    reasoning = _reply(choice=digest)
    reasoning["choices"][0]["message"]["reasoning_content"] = "the peak"
    nested = _reply(choice=digest)
    nested["choices"][0]["choice"] = digest
    for reply in (outside, reasoning, nested):
        found = span_path.decide(q, reply, r)
        assert found.kind == "incomplete" and found.sql is None, reply
        assert span_path.program(q, reply, r) is None


def test_two_readings_are_two_options_and_each_is_its_own_plan():
    d, q = TWO_READINGS
    r = binding(d)
    ids = _offered(q, r)
    assert len(ids) == 2
    plans = _offered_plans(q, r)
    assert len(plans) == 2 and plans[0] != plans[1]
    # Neither reading is claimed as the one locked interpretation.
    for identity in ids:
        chosen = span_path.program(q, _reply(choice=identity), r)
        assert chosen is not None and chosen["roles"]["exact"] == "no" and chosen["roles"]["readings"] == "2"


@pytest.mark.parametrize("d,q,plan", BUILT)
def test_every_safe_built_option_stays_offered_and_decides_as_before(d, q, plan):
    r = binding(d)
    # The built plan is reachable through the reply the public request really supports:
    # a choice, or the report and roles of the compose wire.
    reachable = _reachable(q, r)
    assert _normal(plan) in [_normal(p) for p in reachable]
    assert all(violations(q, r, p) == () for p in reachable)
    # An unsafe earlier option is never kept; every safe one stays and decides exactly as before.
    unsafe = {x["identity"] for x in span_path.audit(q, r)["inherited"] if x["guard"]}
    assert not unsafe & set(_offered(q, r))
    for identity in _choice_ids(synth_path.request(q, r)):
        reply = _reply(choice=identity)
        if identity in unsafe:
            assert span_path.decide(q, reply, r).kind != "sql"
            assert span_path.program(q, reply, r) is None
            continue
        assert identity in _offered(q, r)
        assert span_path.decide(q, reply, r) == synth_path.decide(q, reply, r)
        assert span_path.program(q, reply, r) == synth_path.program(q, reply, r)
    skip = _reply(skip=True)
    found, earlier = span_path.decide(q, skip, r), synth_path.decide(q, skip, r)
    if _skips(synth_path.request(q, r)) or not _skips(span_path.request(q, r)):
        # The earlier wire offered the skip, or the same skip-less wire is still used:
        # the skip decides exactly as before.
        assert found == earlier
    else:
        # The earlier wire (report and roles) offered no skip, so it was invalid there. On the
        # wire that now offers a choice and a skip, the skip is the neutral abstention.
        assert earlier.kind == "invalid" and earlier.sql is None and not earlier.attempted
        assert found.kind == "blocked" and found.sql is None and not found.attempted
    assert span_path.program(q, skip, r) is None


@pytest.mark.parametrize(
    "d,q",
    [
        (51, DIFFERENCE_BUILT),
        (51, STAGED),
        (51, KNOWN),
        *((x[0], x[1]) for x in ABSTAINED),
        (52, URGENT),
    ],
)
def test_safe_earlier_wires_are_preserved(d, q):
    r = binding(d)
    assert span_path.audit(q, r)["policy"] == "earlier"
    assert span_path.route(q, r) == synth_path.route(q, r)
    assert span_path.kind(q, r) == synth_path.kind(q, r)
    # The earlier request, except that an empty missing name is never offered: the skip replaces it.
    assert _same(span_path.request, q, r) == _same(_named_only_request, q, r)
    for reply in (
        _reply(skip=True),
        _reply(missing="urgent"),
        _reply(plan="report rows"),
        _reply(report="total dye cost cents", roles=dict(scope="as described")),
    ):
        expected = _earlier_decision(q, reply, r)
        if expected.kind not in ("sql", "gap") and '"plan"' in reply["choices"][0]["message"]["content"]:
            # A written program is an attempt on every wire; nothing else of the decision changes.
            expected = replace(expected, attempted=True)
        assert span_path.decide(q, reply, r) == expected
        assert span_path.program(q, reply, r) == synth_path.program(q, reply, r)


# A reused earlier wire, a skip-only refusal, and a compose wire, none of which reads "plan".
ATTEMPT_WIRES = [
    DAILY_WRITTEN,
    (51, STAGED),
    (51, KNOWN),
    (51, "For this quarter, " + FAMILIES[3][1][0].lower() + FAMILIES[3][1][1:]),
]


@pytest.mark.parametrize("d,q", ATTEMPT_WIRES)
def test_a_decision_key_outside_the_offered_grammar_is_an_attempt_on_every_wire(d, q):
    r = binding(d)
    written = "group day; qualify n1(rows(p1)); report distinct(entity)"
    for reply in (
        _reply(plan=written),
        _reply(plan=written, skip=True),
        _reply(choice="0" * 16),
        _reply(choice="0" * 16, plan=written),
    ):
        found = span_path.decide(q, reply, r)
        earlier = synth_path.decide(q, reply, r)
        assert found.kind == earlier.kind != "sql" and found.sql is None and found.attempted
        assert found.digest == earlier.digest
        assert span_path.program(q, reply, r) is None
    # Smuggled outside the content: decided exactly as the earlier wire decides it, never admitted.
    smuggled = _reply(skip=True)
    smuggled["plan"] = written
    found = span_path.decide(q, smuggled, r)
    assert found == synth_path.decide(q, smuggled, r) and found.kind != "sql" and found.sql is None
    # A pure skip, or a reply without any decision key, is not an attempt and is unchanged.
    for reply in (_reply(skip=True), _reply(note="none")):
        assert span_path.decide(q, reply, r) == _earlier_decision(q, reply, r)


def _named_only_request(q: str, r) -> dict:
    return span_path._named_only(synth_path.request(q, r))[0]


def _earlier_decision(q: str, reply: dict, r) -> Decision:
    """The earlier wire's decision. Where that wire offered an empty missing name, the skip that
    replaces it is the neutral abstention the empty name was: blocked, not an attempt."""
    earlier = synth_path.decide(q, reply, r)
    skip = reply["choices"][0]["message"]["content"] == compact(dict(skip=True))
    if skip and span_path._named_only(synth_path.request(q, r))[1] and earlier.kind == "invalid":
        assert not earlier.attempted and earlier.sql is None
        return Decision("blocked", False, earlier.digest)
    return earlier


@pytest.mark.parametrize("d,q", [*REFUSED, *CANON_REFUSED])
def test_wording_the_frame_refuses_never_takes_the_span_route_and_offers_only_safe_plans(d, q):
    r = binding(d)
    assert span_path.kind(q, r) != "span"
    assert all(violations(q, r, p) == () for p in _offered_plans(q, r))


@pytest.mark.parametrize("d,q,fact,never", GAPS)
def test_missing_facts_are_listed_and_calculations_never_are(d, q, fact, never):
    r = binding(d)
    names = span_gaps.missing(q, r)
    if fact is not None:
        assert fact in names
        assert span_path.kind(q, r) == "abstain"
        found = span_path.decide(q, _reply(missing=fact), r)
        assert found.kind == "gap" and found.missing == (fact,) and found.sql is None
        assert span_path.decide(q, _reply(skip=True), r).kind == "blocked"
    if never is not None:
        assert not any(never in name.split() for name in names)
        found = span_path.decide(q, _reply(missing=never), r)
        assert found.kind != "gap" and not found.missing and found.sql is None


def test_earlier_missing_names_are_always_kept():
    for d, q, names in ABSTAINED:
        assert set(names) <= set(span_gaps.missing(q, binding(d)))


def test_outside_the_release_keeps_the_previous_refusal():
    r = binding(51)
    assert span_path.route(OUTSIDE, r) == "outside"
    offered = span_path.request(OUTSIDE, r)["response_schema"]["oneOf"]
    assert [set(b["properties"]) for b in offered] == [{"skip"}]
    reply = _reply(skip=True)
    assert span_path.decide(OUTSIDE, reply, r) == stage_path.decide(OUTSIDE, reply, r)


@pytest.mark.parametrize("prefix", ["For this quarter, ", "For our priority customers, "])
def test_unprovable_qualifiers_keep_the_skip_only_request(prefix):
    d, q, _, plan = FAMILIES[3]
    r = binding(d)
    q = prefix + q[0].lower() + q[1:]
    assert span_path.route(q, r) == "refused"
    assert span_path.request(q, r) == stage_path.request(q, r)
    wire = _reply(choice=compose_review._identity(q, r, plan))
    assert span_path.decide(q, wire, r) == stage_path.decide(q, wire, r)
    assert span_path.program(q, wire, r) is None


def test_audit_is_deterministic_and_names_every_role():
    d, q, _, _ = FAMILIES[9]
    r = binding(d)
    first = span_path.audit(q, r)
    assert first == span_path.audit(q, r)
    assert first["route"] == "span" and first["kind"] == "span" and first["policy"] == "span"
    assert first["stage"] == "composed" and 0 < first["bytes"] <= 8400
    roles = [s["role"] for s in first["spans"]]
    assert roles[0] == "head" and "population" in roles and "scope" in roles and roles[-1] == "punct"
    assert first["canonical"]["rule"] == "" and first["frame"]
    assert any(c["verdict"] == "admitted" for c in first["candidates"])
    later = span_path.audit(DIFFERENCE[1][1], binding(51))
    assert later["canonical"]["rule"] == "comparative" and later["canonical"]["reverse"]


def test_an_earlier_admitted_example_still_decides_as_before():
    d, q, _, plan, _ = ADMITTED[6]
    r = binding(d)
    reply = _reply(choice=compose_review._identity(q, r, plan))
    assert span_path.decide(q, reply, r) == synth_path.decide(q, reply, r)
    assert span_path.program(q, reply, r) == synth_path.program(q, reply, r)


def test_related_absence_is_lowered_at_parent_grain():
    d, q, _ = ABSENT[0]
    r = binding(d)
    assert any(p.get("grain") == "parent" for p in _offered_plans(q, r))
