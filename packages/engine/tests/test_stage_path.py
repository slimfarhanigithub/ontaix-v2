"""The opt-in stage review wire. No model, database or holdout text.

Questions are invented for QA over the synthetic release bindings. Recognition
is never patched: every option comes from the real grounding, graph, compiler,
screen and admission of the binding under test.
"""

import pytest

from trial import compose_review, stage_compiler, stage_ground, stage_path
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.grounded_five import _locked
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact

STAGED = (
    "For fabric batches whose Tinted treatments cost more than 5000 cents in total, "
    "how many treatments were Rinsed?"
)
PAIR = "What is the total dye cost of Tinted treatments minus Rinsed treatments at Lichen?"
KNOWN = "For Tinted treatments at Lichen, what is the total dye cost?"
COMPOSED = (
    "For fabric batches that logged at least 2 Tinted treatments, "
    "sum the dye cost across all their treatments."
)
OUTSIDE = "How many Tinted treatments happened at woad dye house?"


def _options(body: dict) -> list[str]:
    choice, skip = body["response_schema"]["oneOf"]
    assert skip["properties"] == {"skip": {"const": True}}
    return choice["properties"]["choice"]["enum"]


def _choose(digest: str) -> dict:
    return payload(compact(dict(choice=digest)))


def _same(call, *args):
    try:
        return ("ok", call(*args))
    except ValueError:
        return ("raised", None)


def test_request_offers_only_verified_stage_plans():
    r = binding(51)
    assert stage_path.route(STAGED, r) == "stage"
    body = stage_path.request(STAGED, r)
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8400
    assert len(compact(_locked(body)).encode()) <= 8500
    (digest,) = _options(body)
    assert len(digest) == 16
    (reading,) = stage_compiler.readings(STAGED, r)
    text = body["messages"][0]["content"] + body["messages"][-1]["content"]
    assert prepare(reading["typed"], r).explanation in text and digest in text
    assert text.endswith("Business question\n" + STAGED)
    assert "SELECT " not in compact(body)


def test_choice_is_admitted_with_the_exact_typed_plan():
    r = binding(51)
    (digest,) = _options(stage_path.request(STAGED, r))
    found = stage_path.decide(STAGED, _choose(digest), r)
    assert found.kind == "sql" and found.attempted and found.sql
    chosen = stage_path.program(STAGED, _choose(digest), r)
    (reading,) = stage_compiler.readings(STAGED, r)
    assert chosen is not None and chosen["mode"] == "stage"
    assert chosen["typed"] == reading["typed"]
    assert chosen["sql"] == widened(reading["typed"], r)
    assert chosen["explanation"] == prepare(reading["typed"], r).explanation
    assert digest == compose_review._identity(STAGED, r, reading["typed"])


def test_each_offered_reading_binds_its_own_plan():
    r = binding(51)
    ids = _options(stage_path.request(PAIR, r))
    assert len(ids) == 2 and ids == sorted(ids)
    chosen = []
    for i in ids:
        found = stage_path.program(PAIR, _choose(i), r)
        assert found is not None
        chosen.append(found["typed"])
    expected = [x["typed"] for x in stage_compiler.readings(PAIR, r)]
    assert len({compact(p) for p in chosen}) == 2
    assert sorted(map(compact, chosen)) == sorted(map(compact, expected))


def test_skip_is_the_neutral_abstention():
    r = binding(51)
    found = stage_path.decide(STAGED, payload(compact(dict(skip=True))), r)
    assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing
    assert stage_path.program(STAGED, payload(compact(dict(skip=True))), r) is None


def test_invalid_choices_never_reach_planning():
    r = binding(51)
    (digest,) = _options(stage_path.request(STAGED, r))
    for reply in (
        dict(choice="0" * 16),
        dict(choice=digest.upper()),
        dict(choice=digest, skip=True),
        dict(skip=False),
        dict(compose=dict(result="rows")),
        dict(missing="none"),
        dict(sql="SELECT 1"),
    ):
        found = stage_path.decide(STAGED, payload(compact(reply)), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
        assert stage_path.program(STAGED, payload(compact(reply)), r) is None
    assert stage_path.decide(STAGED, payload(compact(dict(answer=229645))), r).attempted


def test_stale_choice_cannot_bind_a_changed_request():
    r = binding(51)
    (old,) = _options(stage_path.request(STAGED, r))
    assert old not in _options(stage_path.request(PAIR, r))
    found = stage_path.decide(PAIR, _choose(old), r)
    assert found.kind == "invalid" and found.sql is None


def test_untrusted_metadata_and_side_channels_are_incomplete():
    r = binding(51)
    (digest,) = _options(stage_path.request(STAGED, r))
    outside = _choose(digest)
    outside["choice"] = digest
    reasoning = _choose(digest)
    reasoning["choices"][0]["message"]["reasoning_content"] = "the first one"
    nested = _choose(digest)
    nested["choices"][0]["choice"] = digest
    for reply in (outside, reasoning, nested):
        found = stage_path.decide(STAGED, reply, r)
        assert found.kind == "incomplete" and found.sql is None, reply


@pytest.mark.parametrize("q", [KNOWN, COMPOSED])
def test_prior_reviewed_paths_are_preserved(q):
    r = binding(51)
    assert stage_path.route(q, r) == "prior"
    assert stage_path.request(q, r) == compose_review.request(q, r)
    for reply in (
        payload(compact(dict(skip=True))),
        payload(compact(dict(report="total dye cost cents", roles=dict(scope="as described")))),
    ):
        assert stage_path.decide(q, reply, r) == compose_review.decide(q, reply, r)
        assert stage_path.program(q, reply, r) == compose_review.program(q, reply, r)


def test_outside_the_release_keeps_the_previous_refusal():
    r = binding(51)
    assert stage_path.route(OUTSIDE, r) == "outside"
    with pytest.raises(ValueError):
        stage_path.request(OUTSIDE, r)
    reply = payload(compact(dict(skip=True)))
    assert stage_path.decide(OUTSIDE, reply, r) == compose_review.decide(OUTSIDE, reply, r)


def test_unsupported_wording_keeps_the_previous_wire():
    r = binding(52)
    q = "How many urgent work orders had a Cancelled operation?"
    assert stage_path.route(q, r) == "prior"
    assert _same(stage_path.request, q, r) == _same(compose_review.request, q, r)


COMPARE = "how many fabric batches had more Tinted treatments than Rinsed treatments?"


@pytest.mark.parametrize(
    "prefix",
    [
        "For this quarter, ",
        "During this week, ",
        "For our priority customers, ",
        "For my department only, ",
        "In our factories with ISO certification, ",
    ],
)
def test_unprovable_qualifiers_are_refused_before_every_path(prefix):
    r = binding(51)
    q = prefix + COMPARE
    assert stage_path.route(q, r) == "refused"
    body = stage_path.request(q, r)
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8400
    (skip,) = body["response_schema"]["oneOf"]
    assert skip["properties"] == {"skip": {"const": True}}
    text = body["messages"][0]["content"] + body["messages"][-1]["content"]
    assert text.endswith("Business question\n" + q) and "Options" not in text and "SELECT " not in text
    assert stage_path.request(q, r) == body
    found = stage_path.decide(q, payload(compact(dict(skip=True))), r)
    assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing
    report = dict(report="number of distinct batch id values", roles=dict(scope="as described"))
    for reply in (dict(choice="0" * 16), dict(skip=False), report, dict(sql="SELECT 1"), dict(answer=229645)):
        found = stage_path.decide(q, payload(compact(reply)), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
        assert stage_path.program(q, payload(compact(reply)), r) is None
    assert stage_path.decide(q, payload(compact(dict(answer=229645))), r).attempted
    nested = payload(compact(dict(skip=True)))
    nested["choices"][0]["skip"] = True
    found = stage_path.decide(q, nested, r)
    assert found.kind == "incomplete" and found.sql is None
    assert stage_path.program(q, payload(compact(dict(skip=True))), r) is None


def test_ties_as_a_condition_are_refused_and_kept_ties_are_not():
    r = binding(51)
    tied = "How many fabric batches had treatments with ties on their earliest day?"
    kept = "What is the total dye cost of each batch's last treatment, keeping ties?"
    assert stage_path.route(tied, r) == "refused"
    assert stage_path.route(kept, r) != "refused"


def test_a_purpose_clause_does_not_refuse():
    assert stage_path.route("For our audit, " + COMPARE, binding(51)) != "refused"


def test_global_ranking_may_not_rank_within_entities():
    r = binding(53)
    q = "How many checks occurred on the first day overall, keeping ties?"
    first = ["filter", ["eq", "day", "v0"]]
    per_entity = dict(steps=[["window", ["entity"], {"v0": ["min", "day"]}], first], result=["count"])
    overall = dict(steps=[["window", [], {"v0": ["min", "day"]}], first], result=["count"])
    assert stage_path._violates(q, per_entity, r)
    assert not stage_path._violates(q, overall, r)
    owned = "What is the total adjustment of each station's last check, keeping ties?"
    assert not stage_path._violates(owned, dict(per_entity, result=["sum", "cents"]), r)


def test_a_calendar_date_predicate_is_not_a_ranking():
    r = binding(53)
    plan = dict(
        steps=[
            ["filter", ["eq", "day", ["month_end", "day"]]],
            ["group", ["entity"], {"v0": ["count"]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["distinct", "entity"],
    )
    dated = "How many stations had at least 2 checks on the last day of a month?"
    assert not stage_path._violates(dated, plan, r)
    assert stage_path._violates("How many stations had at least 2 checks on the last day?", plan, r)


def test_a_relative_calendar_month_is_still_a_date_predicate():
    r = binding(53)
    plan = dict(
        steps=[
            ["filter", ["eq", "day", ["month_end", "day"]]],
            ["group", ["entity"], {"v0": ["count"]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["distinct", "entity"],
    )
    dated = "How many stations had at least 2 checks on the first calendar day of the following month?"
    assert not stage_path._violates(dated, plan, r)
    assert stage_path._violates("How many stations had at least 2 checks on the first calendar day?", plan, r)


def test_a_global_parent_opening_day_anchor_coexists_with_a_per_entity_ranking():
    r = binding(52)
    q = "How many work orders had their first operation on the earliest request day overall?"
    ranked = [
        ["window", ["entity"], {"v0": ["min", "day"]}],
        ["filter", ["and", ["eq", "day", "v0"], ["eq", "day", "v1"]]],
    ]
    anchored = dict(
        grain="detail",
        steps=[["window", [], {"v1": ["min", "opened"]}], *ranked],
        result=["distinct", "entity"],
    )
    only_entity = dict(grain="detail", steps=ranked, result=["distinct", "entity"])
    assert not stage_path._violates(q, anchored, r)
    assert stage_path._violates(q, only_entity, r)


def test_a_sentence_owner_ranks_within_each_entity():
    r = binding(53)
    steps = [["window", ["entity"], {"v0": ["min", "day"]}], ["filter", ["gt", "day", "v0"]]]
    plan = dict(steps=steps, result=["count"])
    owned = "For each station, how many checks fell on the first day after a Drift check?"
    assert not stage_path._violates(owned, plan, r)
    assert stage_path._violates("For each station, how many checks fell on the first day overall?", plan, r)


def test_a_global_day_anchor_may_coexist_with_a_per_entity_ranking():
    r = binding(53)
    q = "How many stations had their first check on the earliest day overall?"
    both = dict(
        steps=[
            ["window", [], {"v0": ["min", "day"]}],
            ["window", ["entity"], {"v1": ["min", "day"]}],
            ["filter", ["and", ["eq", "day", "v1"], ["eq", "v1", "v0"]]],
        ],
        result=["distinct", "entity"],
    )
    only_entity = dict(
        steps=[["window", ["entity"], {"v0": ["min", "day"]}], ["filter", ["eq", "day", "v0"]]],
        result=["distinct", "entity"],
    )
    assert not stage_path._violates(q, both, r)
    assert stage_path._violates(q, only_entity, r)


def test_leaving_out_ties_in_a_strict_comparison_is_not_a_tie_condition():
    strict = "How many stations had more Drift checks than Passed checks on their first day? Leave out ties."
    assert stage_ground.context_hazard(strict) is None
    plain = "How many stations had a Drift check on their first day? Leave out ties."
    assert stage_ground.context_hazard(plain) == "tie"
    tied = "How many stations had more checks with ties on their earliest day?"
    assert stage_ground.context_hazard(tied) == "tie"


def test_an_amount_of_one_described_event_never_bounds_an_entity_total():
    q = "How many fabric batches had a treatment totalling more than 5000 cents?"
    r = binding(51)
    total = dict(
        steps=[["group", ["entity"], {"v0": ["sum", "cents"]}], ["filter", ["gt", "v0", 5000]]],
        result=["distinct", "entity"],
    )
    assert stage_path._violates(q, total, r)
    readings = stage_compiler.readings(q, r)
    assert readings and not any(stage_path._violates(q, x["typed"], r) for x in readings)
    parent = binding(52)
    q = "How many work orders had an operation totalling more than 100 cents?"
    rolled = dict(
        grain="parent",
        rollup={"v0": ["sum", "cents"]},
        steps=[["filter", ["gt", "v0", 100]]],
        result=["count"],
    )
    single = dict(
        grain="parent",
        rollup={"v0": ["count_if", ["gt", "cents", 100]]},
        steps=[["filter", ["ge", "v0", 1]]],
        result=["count"],
    )
    assert stage_path._violates(q, rolled, parent)
    assert not stage_path._violates(q, single, parent)
    collective = "How many fabric batches had treatments totalling more than 5000 cents?"
    assert not stage_path._violates(collective, total, r)


def test_whole_parent_exclusion_may_not_be_a_row_filter():
    r = binding(52)
    q = "How many operations did work orders without any operations at Pulley have?"
    pulley = ["eq", "area", ["place", "Pulley"]]
    row = dict(grain="detail", steps=[["filter", ["not", pulley]]], result=["count"])
    assert stage_path._violates(q, row, r)
    for reading in stage_compiler.readings(q, r):
        assert not stage_path._violates(q, reading["typed"], r)


def test_different_places_require_a_distinct_count():
    r = binding(51)
    q = "How many fabric batches had at least 2 treatments in different dye houses?"
    steps = [["group", ["entity"], {"v0": ["count"]}], ["filter", ["ge", "v0", 2]]]
    counted = dict(steps=steps, result=["distinct", "entity"])
    assert stage_path._violates(q, counted, r)
    readings = stage_compiler.readings(q, r)
    assert readings and not any(stage_path._violates(q, x["typed"], r) for x in readings)


def test_audit_is_deterministic_and_names_the_route():
    r = binding(51)
    first = stage_path.audit(STAGED, r)
    assert first == stage_path.audit(STAGED, r)
    assert first["route"] == "stage"
    offered = [x for x in first["readings"] if x["verdict"] == "offered"]
    assert [x["typed"] for x in offered] == [x["typed"] for x in stage_compiler.readings(STAGED, r)]
    assert stage_path.audit(KNOWN, r)["route"] == "prior"
