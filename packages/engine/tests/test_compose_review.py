"""Review among precomputed, compiler-checked compositions. No model, database or holdout text.

Questions are invented for QA over the synthetic release bindings. The first two
are known to take the compose route; the fallback cases take the frame route or
lie outside the release.
"""

import pytest

from trial import compose_path, compose_review, frame_path
from trial.frame_cardinality import prepare
from trial.framework_compare import payload
from trial.grounded_five import _locked
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact

BEFORE = (
    "For fabric batches that logged at least 2 Tinted treatments, "
    "sum the dye cost across all their treatments."
)
AFTER = (
    "For fabric batches that logged at least 2 treatments that were Tinted, "
    "sum the dye cost across all their treatments."
)
EARLIEST = "How many work orders had their earliest maintenance operation at Pulley?"
TINTED = ["eq", "status", ["state", "T"]]
QUALIFIED = dict(
    steps=[
        ["group", ["entity"], {"v1": ["count_if", TINTED], "v2": ["sum", "cents"]}],
        ["filter", ["ge", "v1", 2]],
    ],
    result=["sum", "v2"],
)


def _options(body: dict) -> list[str]:
    choice, skip = body["response_schema"]["oneOf"]
    assert skip["properties"] == {"skip": {"const": True}}
    return choice["properties"]["choice"]["enum"]


def _choose(digest: str) -> dict:
    return payload(compact(dict(choice=digest)))


def test_request_offers_only_checked_compositions_by_identity():
    r = binding(51)
    body = compose_review.request(BEFORE, r)
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8400
    assert len(compact(_locked(body)).encode()) <= 8500
    (digest,) = _options(body)
    assert len(digest) == 16
    text = body["messages"][0]["content"] + body["messages"][-1]["content"]
    assert prepare(QUALIFIED, r).explanation in text and digest in text
    assert text.endswith("Business question\n" + BEFORE)
    assert "SELECT " not in compact(body)
    # The wrapper's own text shows neither slots, roles, code nor answer values.
    own = body["messages"][0]["content"] + text.split("Options\n", 1)[1]
    for forbidden in ("SELECT", "keep only", "group threshold", "group test", '"compose"', "229645"):
        assert forbidden not in own


def test_valid_choice_is_admitted_with_the_exact_program():
    r = binding(51)
    (digest,) = _options(compose_review.request(BEFORE, r))
    found = compose_review.decide(BEFORE, _choose(digest), r)
    assert found.kind == "sql" and found.attempted and found.sql, found
    chosen = compose_review.program(BEFORE, _choose(digest), r)
    assert chosen is not None and chosen["mode"] == "compose" and chosen["typed"] == QUALIFIED


def test_ordering_has_one_checked_reading():
    r = binding(52)
    (digest,) = _options(compose_review.request(EARLIEST, r))
    chosen = compose_review.program(EARLIEST, _choose(digest), r)
    assert chosen is not None
    pulley = ["eq", "area", ["place", "Pulley"]]
    assert chosen["typed"]["steps"] == [
        ["window", ["entity"], {"v0": ["min", "day"]}],
        ["filter", ["and", ["eq", "day", "v0"], pulley]],
    ]


def test_skip_is_the_neutral_abstention():
    r = binding(51)
    found = compose_review.decide(BEFORE, payload(compact(dict(skip=True))), r)
    assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing
    assert compose_review.program(BEFORE, payload(compact(dict(skip=True))), r) is None


def test_invalid_choices_never_reach_planning():
    r = binding(51)
    (digest,) = _options(compose_review.request(BEFORE, r))
    compose = dict(result="x", per="entity", total="events", pick="none")
    for reply in (
        dict(choice="0" * 16),
        dict(choice=digest.upper()),
        dict(choice=digest, skip=True),
        dict(skip=False),
        dict(compose=compose),
        dict(missing="none"),
        dict(sql="SELECT 1"),
    ):
        found = compose_review.decide(BEFORE, payload(compact(reply)), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
    assert compose_review.decide(BEFORE, payload(compact(dict(answer=229645))), r).attempted


def test_stale_choice_cannot_bind_a_changed_request():
    r = binding(51)
    (old,) = _options(compose_review.request(BEFORE, r))
    (new,) = _options(compose_review.request(AFTER, r))
    # The same typed plan under different wording has a different identity.
    assert old != new
    found = compose_review.decide(AFTER, _choose(old), r)
    assert found.kind == "invalid" and found.sql is None
    assert compose_review.decide(AFTER, _choose(new), r).kind == "sql"


def test_untrusted_metadata_and_side_channels_are_incomplete():
    r = binding(51)
    (digest,) = _options(compose_review.request(BEFORE, r))
    outside = _choose(digest)
    outside["choice"] = digest
    reasoning = _choose(digest)
    reasoning["choices"][0]["message"]["reasoning_content"] = "the first one"
    nested = _choose(digest)
    nested["choices"][0]["choice"] = digest
    for reply in (outside, reasoning, nested):
        found = compose_review.decide(BEFORE, reply, r)
        assert found.kind == "incomplete" and found.sql is None, reply


def test_known_plan_and_outside_scope_keep_the_previous_path():
    r = binding(51)
    q = "For Tinted treatments at Lichen, what is the total dye cost?"
    assert frame_path.candidate(q, r) is not None
    assert compose_review.request(q, r) == compose_path.request(q, r)
    reply = payload(compact(dict(report="total dye cost cents", roles=dict(scope="as described"))))
    assert compose_review.decide(q, reply, r) == compose_path.decide(q, reply, r)
    outside = "How many Tinted treatments happened at woad dye house?"
    with pytest.raises(ValueError):
        compose_review.request(outside, r)
    found = compose_review.decide(outside, payload(compact(dict(skip=True))), r)
    assert found == compose_path.decide(outside, payload(compact(dict(skip=True))), r)


def test_too_many_combinations_keep_the_compose_wire(monkeypatch):
    r = binding(51)
    monkeypatch.setattr(compose_review, "MAX_COMBINATIONS", 4)
    assert compose_review.request(BEFORE, r) == compose_path.request(BEFORE, r)
    reply = payload(compact(dict(skip=True)))
    assert compose_review.decide(BEFORE, reply, r) == compose_path.decide(BEFORE, reply, r)
