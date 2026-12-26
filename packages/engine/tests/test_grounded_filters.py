"""Cross-release regressions for extra conditions that still produce executable SQL."""

import pytest

from trial import bound_path
from trial import grounded_filters as plan
from trial.framework_compare import payload
from trial.integer_requests import binding as old
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def form(q, r, name="rows"):
    schema = plan.request(q, r)["response_schema"]
    return next(s["properties"][name]["properties"] for s in schema["oneOf"] if name in s["properties"])


def test_late_event_sum_does_not_authorize_zero_filters_or_event_count():
    r = old(40)
    q = "What is the total balance in cents on each bike's last day, including all ties?"
    fields = form(q, r)
    assert set(fields) == {"report", "pick"}
    assert fields["report"]["enum"] == ["cents"]
    for raw in [
        {"report": "rows", "pick": "last_day", "cents": ["eq", 0]},
        {"report": "cents", "units": ["eq", 0], "pick": "last_day"},
        {"report": "cents", "flag": False, "pick": "last_day"},
    ]:
        packet = payload(compact({"rows": raw}))
        assert bound_path.decide(q, packet, r).sql
        result = plan.decide(q, packet, r)
        assert result.attempted and result.kind == "blocked" and result.sql is None and not result.proposed
    good = payload('{"rows":{"report":"cents","pick":"last_day"}}')
    assert plan.decide(q, good, r).sql


@pytest.mark.parametrize("side", ["left", "right"])
def test_unrequested_member_on_either_side_fails_closed(side):
    q = "How many lots had more fired steps than glazed steps across all kilns?"
    r = old(38)
    spec: dict = dict(
        grain="entity", left=dict(status="F"), right=dict(status="G"), relation="gt", report="groups"
    )
    assert "area" not in form(q, r, "compare")["left"]["properties"]
    assert plan.decide(q, payload(compact(dict(compare=spec))), r).sql
    spec[side]["area"] = "Alto"
    packet = payload(compact(dict(compare=spec)))
    assert bound_path.decide(q, packet, r).sql
    assert plan.decide(q, packet, r).kind == "blocked"


def test_filters_require_the_correct_released_label_and_column():
    q = "Sum the labour minutes of completed operations at Pulley in Iron Valley with a negative charge."
    r = binding(52)
    fields = form(q, r)
    assert fields["area"]["items"]["enum"] == ["Pulley"]
    assert fields["status"]["items"]["enum"] == ["C"]
    assert fields["region"]["items"]["enum"] == ["Iron Valley"]
    assert fields["report"]["enum"] == ["units"]
    assert "cents" in fields and "flag" not in fields
    spec = dict(report="units", status=["C"], area=["Pulley"], region=["Iron Valley"], cents=["lt", 0])
    assert plan.decide(q, payload(compact(dict(rows=spec))), r).sql
    for extra in [
        dict(area=["Pulley", "Piston"]),
        dict(status=["C", "Q"]),
        dict(region=["Iron Valley", "Heath"]),
    ]:
        result = plan.decide(q, payload(compact(dict(rows=spec | extra))), r)
        assert result.kind == "blocked"


def test_grounding_is_derived_from_the_live_release():
    r = old(39)
    q = "Total retainer in cents across Canal and North Shore, even without manifest entries."
    f = form(q, r)
    assert f["report"]["enum"] == ["parent"]
    assert set(f["region"]["items"]["enum"]) == {"Canal", "North Shore"}
    assert set(f) == {"report", "region"}
    assert plan.decide(q, payload('{"rows":{"report":"parent","region":["Canal","North Shore"]}}'), r).sql


@pytest.mark.parametrize(
    "q,d,expected",
    [
        ("What is the total reading count for drift or signal loss in Ridge?", 53, "units"),
        ("How many fabric metres had a hold instruction and at least 3 fabric metres?", 51, "units"),
        ("Total authorised amount in cents in Heath", 52, "parent"),
        ("Sum the signed adjustment cents in Dune.", 53, "cents"),
    ],
)
def test_unambiguous_named_output(q, d, expected):
    assert form(q, binding(d))["report"]["enum"] == [expected]


def test_an_inner_measure_does_not_force_the_wrong_kind_of_answer():
    q = "How many distinct batches had a total dye cost above 300 cents?"
    r = binding(51)
    assert "entities" in form(q, r)["report"]["enum"]
    c = form(q, r, "compare")
    assert "area" not in c["left"]["properties"]
    good = dict(grain="entity", report="entities", left={"metric": "cents"}, relation="gt", right=300)
    assert plan.decide(q, payload(compact(dict(compare=good))), r).sql
    bad = good | dict(left={"metric": "cents", "status": "B", "area": "Flax", "flag": False})
    assert plan.decide(q, payload(compact(dict(compare=bad))), r).kind == "blocked"


def test_positive_negative_and_literal_evidence_allow_meaningful_optional_conditions():
    q = "Total tile count on firing or glazing steps at Snow or Alto with a blank log and negative variance."
    r = old(38)
    f = form(q, r)
    assert set(f["status"]["items"]["enum"]) == {"F", "G"}
    assert set(f["area"]["items"]["enum"]) == {"Alto", "Snow"}
    assert {"flag", "cents"} <= set(f)


def test_named_refusal_transport_errors_and_malformed_replies_are_preserved():
    q = "What was the total length of every trip?"
    r = old(40)
    for packet in [payload('{"missing":"trip length"}'), payload('{"skip":true}'), payload("not-json"), None]:
        assert plan.decide(q, packet, r) == bound_path.decide(q, packet, r)


def test_witnessed_errors_cannot_reappear_as_an_executable_result():
    from trial.bound_check import registered

    jobs = registered()
    wrong = [
        (2, dict(rows=dict(report="rows", units=["eq", 0], cents=["eq", 0], pick="last_day"))),
        (
            8,
            dict(
                compare=dict(
                    grain="entity",
                    left=dict(metric="cents", status="D", area="Dune", flag=False),
                    relation="gt",
                    right=5000,
                    report="entities",
                )
            ),
        ),
    ]
    for n, spec in wrong:
        q = jobs[n]["question"]
        r = binding(jobs[n]["domain"])
        packet = payload(compact(spec))
        assert bound_path.decide(q, packet, r).sql
        blocked = plan.decide(q, packet, r)
        assert blocked.kind == "blocked" and blocked.attempted and not blocked.sql


def test_a_status_label_named_loss_is_not_a_signed_cents_condition():
    q = "Sum the reading count for signal loss checks in Ridge."
    r = binding(53)
    assert "sign" not in form(q, r, "compare")["left"]["properties"]
    assert "cents" not in form(q, r)


def test_no_numeric_predicate_from_the_empty_sum_convention():
    q = "What is the total balance on each bike's last day? Return zero if no events qualify."
    r = old(40)
    assert "cents" not in form(q, r)
    assert "units" not in form(q, r)


def test_countable_charges_are_not_forced_to_be_an_amount():
    q = "How many charges were negative?"
    r = binding(52)
    assert "rows" in form(q, r)["report"]["enum"]
    choice = plan.decide(q, payload('{"rows":{"report":"rows","cents":["lt",0]}}'), r)
    assert choice.sql


@pytest.mark.parametrize("marks", ["''", "‘’", '""'])
def test_quoted_released_status_is_required_even_when_not_in_portable_coverage(marks):
    q = f"Sum labour minutes for {marks[0]}Completed{marks[1]} operations."
    r = binding(52)
    assert form(q, r)["status"]["items"]["enum"] == ["C"]
    assert plan.decide(q, payload('{"rows":{"report":"units","status":["C"]}}'), r).sql
    assert not plan.decide(q, payload('{"rows":{"report":"units"}}'), r).sql


def test_a_condition_on_note_text_is_not_a_state_label():
    q = "Sum labour minutes where the technician note contains 'Completed'."
    r = binding(52)
    assert "status" not in form(q, r)
    assert not plan.decide(q, payload('{"rows":{"report":"units","status":["C"]}}'), r).sql


def test_written_numbers_enable_threshold_predicates():
    q = "Sum tile count for kiln steps with at least twelve tiles."
    assert "units" in form(q, old(38))


def test_explicit_code_must_be_used_and_prose_is_not_a_code():
    r = binding(52)
    q = "Sum labour minutes for operations with status C."
    assert form(q, r)["status"]["items"]["enum"] == ["C"]
    assert plan.decide(q, payload('{"rows":{"report":"units","status":["C"]}}'), r).sql
    assert not plan.decide(q, payload('{"rows":{"report":"units"}}'), r).sql


@pytest.mark.parametrize("threshold", [["ge", 40], ["le", 45], None])
def test_named_integer_threshold_cannot_change_or_disappear(threshold):
    r = binding(52)
    q = "Count operations lasting at least 45 labour minutes."
    spec: dict = {"report": "rows"}
    if threshold is not None:
        spec["units"] = threshold
    assert not plan.decide(q, payload(compact({"rows": spec})), r).sql
    spec["units"] = ["ge", 45]
    assert plan.decide(q, payload(compact({"rows": spec})), r).sql


@pytest.mark.parametrize(
    "altered",
    [
        dict(cents=["gt", 0]),
        dict(units=["gt", 42]),
        dict(cents=["lt", -7]),
    ],
)
def test_evidence_for_one_sign_does_not_authorize_another_sign_or_an_extra_cutoff(altered):
    r = old(40)
    q = "Sum duration minutes on sessions with negative balance."
    correct = dict(report="units", cents=["lt", 0])
    assert plan.decide(q, payload(compact(dict(rows=correct))), r).sql
    assert not plan.decide(q, payload(compact(dict(rows=correct | altered))), r).sql


def test_comparison_threshold_must_preserve_explicit_amount():
    q = "How many lots had total variance above 3,500 cents?"
    r = old(38)
    spec = dict(grain="entity", left=dict(metric="cents"), relation="gt", right=3500, report="entities")
    assert plan.decide(q, payload(compact(dict(compare=spec))), r).sql
    assert not plan.decide(q, payload(compact(dict(compare=spec | dict(right=500)))), r).sql
