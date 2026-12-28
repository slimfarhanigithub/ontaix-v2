"""Compositional proposals for requests without a recognized plan.

No model, database, case index or benchmark file. The questions below are
written for these tests over the synthetic release bindings only. The prior
readers are switched off where a test exercises composition itself, so the
assertions do not depend on whether an older reader also recognizes a wording.
"""

from pathlib import Path

import pytest

from trial import compose_mentions, compose_path, compose_program, frame_need, frame_path, intent_legacy
from trial.framework_compare import payload
from trial.grounded_five import _locked
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact

GROUP = "How many work orders had at least 3 Completed operations at Spindle?"
ROWS = "How many Tinted treatments at Lichen had more than 12 fabric metres?"
EXCLUDED = "What is the total dye cost of treatments excluding Rinsed treatments?"
WEEKEND = "How many weather stations had at least 2 Drift checks on weekends at Ridge?"
SIGNED = "What is the total dye cost of Tinted treatments with negative dye cost?"
MONTHS = "How many months had at least 4 Paused operations?"
LAST = "What is the total fabric metres of the last Tinted treatment of each fabric batch?"

COMPLETED = ["eq", "status", ["state", "C"]]
SPINDLE = ["eq", "area", ["place", "Spindle"]]
TINTED = ["eq", "status", ["state", "T"]]


@pytest.fixture
def fresh(monkeypatch):
    """Simulate a new request that no earlier reader recognizes."""
    monkeypatch.setattr(frame_path, "candidate", lambda q, r: None)
    monkeypatch.setattr(intent_legacy, "recognized", lambda q, r: False)
    monkeypatch.setattr(frame_need, "names", lambda q, r: ())


def _label(r, unit: str) -> str:
    return next(k for k, v in frame_path.labels(r).items() if v == unit)


def _reply(r, unit: str, per="none", total="none", pick="none", **mentions) -> dict:
    compose: dict[str, object] = dict(result=_label(r, unit), per=per, total=total, pick=pick)
    if mentions:
        compose["mentions"] = mentions
    return payload(compact(dict(compose=compose)))


def _group_reply(r, **roles):
    mentions = dict(dict(m1="group threshold", m2="group test", m3="group test"), **roles)
    return _reply(r, "entities", "entity", "events", **mentions)


def _admitted(q, reply, r) -> dict:
    found = compose_path.decide(q, reply, r)
    assert found.kind == "sql" and found.attempted and found.sql, found
    chosen = compose_path.program(q, reply, r)
    assert chosen is not None and chosen["mode"] == "compose" and chosen["explanation"]
    return chosen


def _blocked(found):
    assert found.kind == "blocked" and found.attempted and found.sql is None, found


# Grounding


def test_mentions_are_grounded_in_the_release_and_the_question():
    r = binding(52)
    g = compose_mentions.ground(GROUP, r)
    assert [(m.key, m.kind, m.value, m.op, m.hint) for m in g.mentions] == [
        ("m1", "number", 3, "ge", "events"),
        ("m2", "state", "C", "", ""),
        ("m3", "area", "Spindle", "", ""),
    ]
    assert {"@entity", "@event"} <= g.nouns and "@area" not in g.nouns
    assert not any(m.negated for m in g.mentions)


def test_negation_is_read_from_the_wording_not_chosen_by_the_model():
    r = binding(51)
    g = compose_mentions.ground(EXCLUDED, r)
    (m,) = g.mentions
    assert (m.kind, m.value, m.negated) == ("state", "R", "excluding")
    assert compose_program.menu(g, r)["mentions"] == {"m1": ["exclude"]}


@pytest.mark.parametrize(
    "d,q",
    [
        (51, "What is the average dye cost of Tinted treatments?"),
        (51, "How many Tinted treatments were recorded in 2024?"),
        (52, "How many work orders had no Cancelled operations?"),
        (53, "How many Drift checks happened before the first Leak check?"),
        (51, "How many treatments mention a colour note?"),
        (52, "What is the total authorised cents of work orders in Basin?"),
        (51, "How many treatments were not Tinted or not Fixed?"),
        (53, "How many checks at Ridge had more than 5 readings per weather station?"),
        (52, "How many Completed operations were there last month?"),
        (51, "How many treatments had at least 3 or more fabric metres?"),
        (51, "How many Tinted treatments had the highest dye cost?"),
    ],
)
def test_unsupported_wording_fails_closed_to_the_previous_reader(fresh, d, q):
    r = binding(d)
    assert compose_path.route(q, r) == "frame"
    assert compose_path.request(q, r) == frame_path.request(q, r)


# Request wire


def test_request_offers_only_grounded_constrained_slots(fresh):
    r = binding(52)
    assert compose_path.route(GROUP, r) == "compose"
    body = compose_path.request(GROUP, r)
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8400
    assert len(compact(_locked(body)).encode()) <= 8500
    assert body["messages"][-1]["content"].endswith("Business question\n" + GROUP)
    assert "SELECT " not in compact(body)
    # Exactly two discriminated forms: a full composition or one explicit abstention.
    compose, skip = body["response_schema"]["oneOf"]
    assert compose["required"] == ["compose"] and set(compose["properties"]) == {"compose"}
    assert skip == dict(
        type="object", required=["skip"], properties={"skip": {"const": True}}, additionalProperties=False
    )
    assert "missing" not in compact(body["response_schema"])
    # The prompt lists the actual options of every slot and the shape of both forms.
    text = body["messages"][0]["content"] + body["messages"][-1]["content"]
    assert '{"skip":true}' in text and '{"compose":' in text
    assert 'm1 (at least 3 (events)): "group threshold"' in text
    assert 'per: "none" | "entity"' in text
    slots = compose["properties"]["compose"]["properties"]
    assert set(slots) == {"result", "per", "total", "pick", "mentions"}
    assert slots["per"]["enum"] == ["none", "entity"]
    assert slots["total"]["enum"] == ["none", "events"]
    assert slots["pick"]["enum"] == ["none"]
    assert slots["mentions"]["properties"]["m1"]["enum"] == ["group threshold"]
    assert slots["mentions"]["properties"]["m2"]["enum"] == ["keep only", "group test"]
    # Unmentioned statuses, places and measures are never offered.
    for absent in ("Queued", "Paused", "Pulley", "labour minutes"):
        assert absent not in compact(body["response_schema"])
    # "How many work orders" fixes the measure. No other result can be chosen.
    assert slots["result"]["enum"] == [_label(r, "entities")]


def test_largest_reply_stays_far_below_the_completion_budget():
    r = binding(53)
    menu = compose_program.menu(compose_mentions.ground(WEEKEND, r), r)
    longest = {k: max(v, key=len) for k, v in menu.items() if k != "mentions"}
    longest["mentions"] = {k: max(v, key=len) for k, v in menu["mentions"].items()}
    # Even the longest option in every slot is a few hundred bytes, far below 512 tokens.
    assert len(compact(dict(compose=longest)).encode()) < 600
    # The cap on grounded mentions bounds the worst case for any question.
    assert compose_mentions.MAX_MENTIONS == 8


# Decisions and the exact typed program


def test_group_threshold_composes_and_is_admitted(fresh):
    r = binding(52)
    chosen = _admitted(GROUP, _group_reply(r), r)
    assert chosen["report"] == "entities"
    assert chosen["typed"] == dict(
        steps=[
            ["group", ["entity"], {"v1": ["count_if", ["and", COMPLETED, SPINDLE]]}],
            ["filter", ["ge", "v1", 3]],
        ],
        result=["distinct", "entity"],
        grain="detail",
    )
    assert chosen["roles"]["m1"] == "group threshold ge 3"


def test_a_different_role_changes_the_program_visibly(fresh):
    r = binding(52)
    chosen = _admitted(GROUP, _group_reply(r, m3="keep only"), r)
    assert chosen["typed"]["steps"] == [
        ["filter", SPINDLE],
        ["group", ["entity"], {"v1": ["count_if", COMPLETED]}],
        ["filter", ["ge", "v1", 3]],
    ]


def test_event_filters_compose_without_a_group(fresh):
    r = binding(51)
    reply = _reply(r, "rows", m1="keep only", m2="keep only", m3="event units")
    chosen = _admitted(ROWS, reply, r)
    lichen = ["eq", "area", ["place", "Lichen"]]
    assert chosen["typed"] == dict(
        steps=[["filter", ["and", TINTED, lichen, ["gt", "units", 12]]]],
        result=["count"],
    )


def test_exclusion_composes(fresh):
    r = binding(51)
    chosen = _admitted(EXCLUDED, _reply(r, "cents", m1="exclude"), r)
    rinsed = ["eq", "status", ["state", "R"]]
    assert chosen["typed"] == dict(steps=[["filter", ["not", rinsed]]], result=["sum", "cents"])


def test_weekend_and_place_in_a_group_test(fresh):
    r = binding(53)
    roles = dict(m1="group threshold", m2="group test", m3="group test", m4="group test")
    chosen = _admitted(WEEKEND, _reply(r, "entities", "entity", "events", **roles), r)
    drift = ["eq", "status", ["state", "D"]]
    ridge = ["eq", "area", ["place", "Ridge"]]
    weekend = ["gt", ["weekday", "day"], 5]
    total = {"v1": ["count_if", ["and", drift, weekend, ridge]]}
    assert chosen["typed"]["steps"][0] == ["group", ["entity"], total]


def test_signed_quantity(fresh):
    r = binding(51)
    menu = compose_program.menu(compose_mentions.ground(SIGNED, r), r)
    assert menu["mentions"]["m2"] == ["event cents"]
    chosen = _admitted(SIGNED, _reply(r, "cents", m1="keep only", m2="event cents"), r)
    assert chosen["typed"]["steps"] == [["filter", ["and", TINTED, ["lt", "cents", 0]]]]


def test_calendar_month_groups(fresh):
    r = binding(52)
    reply = _reply(r, "months", "month", "events", m1="group threshold", m2="group test")
    chosen = _admitted(MONTHS, reply, r)
    paused = ["eq", "status", ["state", "P"]]
    assert chosen["typed"] == dict(
        steps=[
            ["derive", {"v0": ["month", "day"]}],
            ["group", ["v0"], {"v1": ["count_if", paused]}],
            ["filter", ["ge", "v1", 4]],
        ],
        result=["distinct", "v0"],
        grain="detail",
    )


def test_ordering_within_each_entity(fresh):
    r = binding(51)
    chosen = _admitted(LAST, _reply(r, "units", pick="last day", m1="keep only"), r)
    # A value inside the ranked noun phrase selects before ranking. All ties on the day are kept.
    assert chosen["typed"] == dict(
        steps=[
            ["filter", TINTED],
            ["window", ["entity"], {"v0": ["max", "day"]}],
            ["filter", ["eq", "day", "v0"]],
        ],
        result=["sum", "units"],
    )


# Fail closed on semantic conflict


def test_threshold_without_a_group_is_a_conflict(fresh):
    r = binding(52)
    reply = _reply(r, "entities", m1="group threshold", m2="keep only", m3="keep only")
    _blocked(compose_path.decide(GROUP, reply, r))
    assert compose_path.program(GROUP, reply, r) is None


def test_requested_unit_conflict(fresh):
    r = binding(51)
    reply = _reply(r, "units", m1="keep only", m2="keep only", m3="event units")
    # The requested measure is locked in the offered options, so a swap is off-menu.
    found = compose_path.decide(ROWS, reply, r)
    assert found.kind == "invalid" and found.sql is None


def test_group_threshold_that_admits_empty_groups(fresh):
    r = binding(52)
    q = "How many work orders had fewer than 2 Paused operations?"
    reply = _reply(r, "entities", "entity", "events", m1="group threshold", m2="group test")
    _blocked(compose_path.decide(q, reply, r))


def test_ordering_cue_cannot_be_dropped_or_broken_by_id(fresh):
    r = binding(52)
    q = "How many work orders had their first operation at Spindle?"
    assert compose_program.menu(compose_mentions.ground(q, r), r)["pick"] == ["first day"]
    for pick in ("none", "first event"):
        found = compose_path.decide(q, _reply(r, "entities", pick=pick, m1="keep only"), r)
        assert found.kind == "invalid" and found.sql is None


def test_off_menu_choice_and_raw_sql_never_reach_planning(fresh):
    r = binding(51)
    found = compose_path.decide(EXCLUDED, _reply(r, "cents", m1="keep only"), r)
    assert found.kind == "invalid" and found.sql is None
    sql = compose_path.decide(EXCLUDED, payload(compact(dict(sql="SELECT 1"))), r)
    assert sql.kind == "invalid" and sql.sql is None and sql.attempted
    extra = _reply(r, "cents", m1="exclude")
    extra["choices"][0]["message"]["reasoning_content"] = "sum them"
    assert compose_path.decide(EXCLUDED, extra, r).kind == "incomplete"


def test_explicit_skip_is_the_only_abstention(fresh):
    r = binding(51)
    found = compose_path.decide(EXCLUDED, payload(compact(dict(skip=True))), r)
    assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing
    # A free-form missing name is not on this wire. It is never credited as a gap.
    for reply in (dict(missing=""), dict(missing="none"), dict(missing="dye house")):
        found = compose_path.decide(EXCLUDED, payload(compact(reply)), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
    # No defaults for a malformed abstention or two forms at once.
    choice = dict(
        result=_label(r, "cents"), per="none", total="none", pick="none", mentions=dict(m1="exclude")
    )
    for reply in (dict(skip=False), dict(skip="true"), dict(skip=True, compose=choice)):
        found = compose_path.decide(EXCLUDED, payload(compact(reply)), r)
        assert found.kind == "invalid" and found.sql is None, reply
    # A numerical attempt under the abstention key is counted as an attempt.
    found = compose_path.decide(EXCLUDED, payload(compact(dict(skip=True, answer=1250))), r)
    assert found.kind == "invalid" and found.attempted and found.sql is None


# Known plans and missing facts are preserved


def test_known_plan_keeps_the_previous_request_and_decision(monkeypatch):
    r = binding(51)
    q = "How many treatments are there?"
    known = dict(typed=dict(steps=[], result=["count"]), report="rows", roles=dict(scope="all events"))
    monkeypatch.setattr(frame_path, "candidate", lambda question, release: known)
    assert compose_path.route(q, r) == "frame"
    assert compose_path.request(q, r) == frame_path.request(q, r)
    reply = payload(compact(dict(report=_label(r, "rows"), roles=dict(scope="all events"))))
    assert compose_path.decide(q, reply, r) == frame_path.decide(q, reply, r)


def test_named_missing_fact_keeps_the_previous_request(monkeypatch):
    r = binding(53)
    q = "How many Drift checks were caused by corroded sensors?"
    monkeypatch.setattr(frame_path, "candidate", lambda question, release: None)
    monkeypatch.setattr(frame_need, "names", lambda question, release: ("corroded sensors",))
    assert compose_path.route(q, r) == "frame"
    assert compose_path.request(q, r) == frame_path.request(q, r)


def test_no_runtime_access_to_cases_or_answers():
    root = Path(compose_path.__file__).parent
    sources = sorted(root.glob("compose_*.py"))
    names = {p.name for p in sources}
    assert names == {
        "compose_mentions.py",
        "compose_path.py",
        "compose_program.py",
        "compose_review.py",
        "compose_scope.py",
    }
    for path in sources:
        source = path.read_text(encoding="utf-8")
        for forbidden in (
            "questions.json",
            "gaps.json",
            "targets.json",
            "frame_inputs",
            "intent_inputs",
            "read_text",
            "open(",
            "domain",
        ):
            assert forbidden not in source, (path.name, forbidden)
