"""Direct tests of the opt-in proposal types. No provider, planner or data source."""

import json

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial.framework_compare import payload
from trial.integer_requests import binding as original
from trial.portable_admission import context, screen
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_path import decide, request
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

QUESTION = "How many matching records are there?"


def emit(value, d=51, question=QUESTION):
    release = binding(d) if d in DOMAINS else original(d)
    raw = value if isinstance(value, str) else compact(value)
    result = decide(question, payload(raw), release)
    assert result.digest == _sha(raw)
    if result.kind == "sql":
        assert result.attempted and result.sql and result.proposed
        assert screen(result.sql, release) is None
        assert json.loads(result.proposed)["sql"]
    else:
        assert result.sql is None and result.proposed is None
    return result


@pytest.mark.parametrize("d", (38, 39, 40, *DOMAINS))
def test_release_only_request_and_all_supported_paths(d):
    r = binding(d) if d in DOMAINS else original(d)
    ev = r.detail if isinstance(r, RelatedRelease) else r
    a, b = ev.states[0][1], ev.states[1][1]
    packet = request(QUESTION, r)
    text = packet["messages"][1]["content"]
    assert text.count(context(r)) == text.count(QUESTION) == 1
    assert len(compact(packet).encode()) <= 8500
    assert "input_" not in text and "expected" not in text
    assert all(v in text for _, v in ev.states)
    for proposal in [
        {
            "rows": {
                "report": "entities",
                "status": [a, b],
                "area": [ev.permitted_areas[0]],
                "flag": False,
            }
        },
        {
            "compare": {
                "grain": "entity_day",
                "left": {"status": a},
                "relation": "both",
                "right": {"status": b},
                "report": "entities",
            }
        },
        {
            "program": {
                "steps": [["filter", ["gt", "units", 0]]],
                "result": ["sum", "cents"],
            }
        },
    ]:
        result = emit(proposal, d)
        assert result.kind == "sql" and result.sql and ev.table in result.sql


def test_release_values_are_not_replaced_or_interpolated():
    answer = emit(
        {
            "rows": {
                "status": ["S", "T"],
                "area": ["Madder", "Amber"],
                "units": ["ge", 19],
                "flag": False,
                "cents": ["lt", 0],
                "report": "units",
            }
        }
    )
    assert answer.kind == "sql" and answer.sql
    for part in [
        "'S'",
        "'T'",
        "'Madder'",
        "'Amber'",
        ">= 19",
        "< 0",
        "NOT _flag",
        "SUM(",
        "OR",
    ]:
        assert part in answer.sql


@pytest.mark.parametrize(
    "pick,op",
    [
        ("first", "ROW_NUMBER"),
        ("last", "DESC"),
        ("first_day", "MIN("),
        ("last_day", "MAX("),
    ],
)
def test_pick_is_applied_to_the_filtered_history(pick, op):
    result = emit({"rows": {"pick": pick, "report": "rows", "status": ["V"]}}, 53)
    assert result.kind == "sql"
    assert result.sql and op in result.sql and "PARTITION BY _entity" in result.sql and "'V'" in result.sql


def test_parent_and_detail_measures_are_bound_at_distinct_grains():
    parent = emit({"rows": {"report": "parent", "region": ["Iron Valley"]}}, 52)
    detail = emit({"rows": {"report": "cents", "status": ["A"], "region": ["Iron Valley"]}}, 52)
    assert parent.kind == detail.kind == "sql"
    assert parent.sql and detail.sql
    assert "JOIN" not in parent.sql and "authorised_cents" in parent.sql
    assert "JOIN" in detail.sql and "_status = 'A'" in detail.sql and "charge_cents" in detail.sql
    assert all(t.sql and "'Iron Valley'" in t.sql for t in (parent, detail))


def test_extra_join_condition_cannot_extend_the_released_relationship():
    plan = {"steps": [["filter", ["eq", "day", "opened"]]], "result": ["count"]}
    result = emit({"program": plan}, 52)
    assert result.kind == "invalid" and result.attempted


@pytest.mark.parametrize(
    "proposal",
    [
        {"rows": {"report": "parent"}},
        {"rows": {"report": "rows", "status": []}},
        {"rows": {"report": "units", "units": ["eq", True]}},
        {"rows": {"report": "units", "units": ["ge", 1, 2]}},
        {"rows": {"report": "days", "status": ["inactive"]}},
        {"rows": {"report": "entities", "area": ["Woad"]}},
        {"rows": {"report": "cents", "area": ["Amber' OR true"]}},
        {"rows": {"report": "units", "pick": "first_or_last"}},
        {"rows": {"report": "entities", "flag": 0}},
        {"rows": {"report": "entities", "flag": None}},
        {
            "compare": {
                "grain": "area",
                "left": {"metric": "cents"},
                "relation": "gt",
                "right": {"metric": "units"},
            }
        },
        {
            "compare": {
                "grain": "day",
                "left": {"status": "D"},
                "relation": "gt",
                "right": 0,
            }
        },
        {"program": {"steps": [], "result": ["sum", "unseen"]}},
        {"program": {"steps": [], "result": ["sum", "units"], "grain": "parent"}},
        {"program": {"result": ["shared_days", 2]}},
        {"rows": {"report": "units"}, "missing": "teacher"},
        {"rows": {"report": "rows"}, "failed": True},
        {"sql": "SELECT COUNT(*) FROM memory.ops.portable_51_dye_treatments"},
        '{"rows":{"report":"units","report":"entities"}}',
        '{"\\u0072ows":{"report":',
    ],
)
def test_bad_proposals_never_get_a_statement_or_a_refusal(proposal):
    result = emit(proposal)
    assert result.kind in {"invalid", "blocked"} and result.attempted


def test_parent_only_must_not_silently_discard_a_detail_filter():
    for other in (
        {"status": ["A"]},
        {"pick": "first"},
        {"flag": False},
        {"on_opening": True},
    ):
        result = emit({"rows": dict(report="parent", **other)}, 52)
        assert result.kind == "invalid" and result.attempted


def test_dependency_check_catches_a_dropped_state():
    result = emit({"rows": {"report": "rows"}}, 51, "How many Tinted treatments?")
    assert result.kind == "blocked" and result.attempted


def test_refusals_are_specific_and_separate_from_abstentions():
    gap = emit({"missing": "operator name"})
    assert gap.kind == "gap" and gap.missing == ("operator name",) and not gap.attempted
    skip = emit({"skip": True})
    assert skip.kind == "blocked" and not skip.attempted
    for item in (
        {"missing": "answer 95"},
        {"missing": "SELECT x"},
        {"missing": "95", "skip": True},
    ):
        result = emit(item)
        assert result.kind == "invalid" and result.attempted


def test_incomplete_and_duplicate_choices_never_enter_a_compiler():
    response = payload('{"compare":{"grain":"entity"')
    response["choices"][0]["finish_reason"] = "length"
    result = decide(QUESTION, response, binding(51))
    assert result.kind == "incomplete" and result.attempted
    response["choices"].append(payload('{"missing":"unknown"}')["choices"][0])
    result = decide(QUESTION, response, binding(51))
    assert result.kind == "incomplete" and result.attempted


def test_release_and_caps_checked_before_rendering():
    for bad in ("", " " * 10, "a" * 1501):
        with pytest.raises(ValueError):
            request(bad, binding(51))
    with pytest.raises(ValueError):
        request(QUESTION, binding(51).model_copy(update={"permitted_areas": ("Woad",)}))


@pytest.mark.parametrize("bad", [None, [], False, 42])
def test_non_mapping_responses_are_incomplete(bad):
    assert decide(QUESTION, bad, binding(51)).kind == "incomplete"


@pytest.mark.parametrize("layer", [0, 1, 2])
@pytest.mark.parametrize("key", ["rows", "compare", "program", "skip"])
def test_wrapped_drafts_cannot_disguise_a_refusal(layer, key):
    response = payload('{"missing":"operator name"}')
    choice = response["choices"][0]
    [response, choice, choice["message"]][layer][key] = True if key == "skip" else {"report": "units"}
    result = decide(QUESTION, response, binding(51))
    assert result.kind == "incomplete" and result.attempted == (key != "skip")


@pytest.mark.parametrize(
    "bad",
    [
        '{"missing":"95"',
        '{"missing":"95","missing":"fee"}',
        '{"missing":"\\u0039\\u0035"',
        '{"missing":"SELECT x',
    ],
)
def test_partial_and_duplicate_answer_strings_count_as_attempts(bad):
    result = emit(bad)
    assert result.kind == "invalid" and result.attempted


@pytest.mark.parametrize(
    "question",
    [
        "How many fabric batches had a hold instruction?",
        "How many fabric batches had positive dye cost cents?",
        "How many fabric batches had Tinted treatments?",
        "How many fabric batches had treatments at Lichen?",
    ],
)
def test_an_unfiltered_comparison_does_not_cover_a_required_condition(question):
    result = emit(
        {"compare": {"grain": "entity", "left": {}, "relation": "gt", "right": 0, "report": "entities"}},
        question=question,
    )
    assert result.kind == "blocked" and result.attempted


def test_a_filter_and_comparison_may_jointly_reference_required_fields():
    result = emit(
        {
            "compare": {
                "grain": "entity",
                "left": {"status": "T", "flag": True, "sign": "positive", "area": "Lichen"},
                "relation": "gt",
                "right": 0,
                "report": "entities",
            }
        },
        question=(
            "How many fabric batches had Tinted treatments at Lichen "
            "with positive dye cost cents and a hold instruction?"
        ),
    )
    assert result.kind == "sql"


@pytest.mark.parametrize(
    "spec",
    [
        {"result": ["sum", 95]},
        {"result": ["sum", ["add", "units", "cents"]]},
        {"result": ["sum", ["if", True, 95, 0]]},
        {"steps": [["filter", ["eq", 42, 42]]], "result": ["count"]},
        {"steps": [["derive", {"v0": 95}]], "result": ["sum", "v0"]},
        {"steps": [["group", ["entity"], {"v0": ["sum", 42]}]], "result": ["sum", "v0"]},
        {"steps": [["window", ["entity"], {"v0": ["lag", "cents", 1]}]], "result": ["sum", "v0"]},
    ],
)
def test_only_the_supplied_aggregate_language_is_admissible(spec):
    result = emit({"program": spec})
    assert result.kind == "invalid" and result.attempted


def test_a_second_level_can_count_places_with_both_states():
    result = emit(
        {
            "program": {
                "steps": [
                    [
                        "group",
                        ["entity", "area"],
                        {
                            "v0": ["count_if", ["eq", "status", ["state", "T"]]],
                            "v1": ["count_if", ["eq", "status", ["state", "B"]]],
                        },
                    ],
                    ["filter", ["and", ["gt", "v0", 0], ["gt", "v1", 0]]],
                    ["group", ["entity"], {"v2": ["count"]}],
                    ["filter", ["gt", "v2", 1]],
                ],
                "result": ["count"],
            }
        }
    )
    assert result.kind == "sql"


def test_excluded_label_without_location_type_stops_all_candidate_paths():
    from trial.framework_compare import ARMS
    from trial.portable_admission import assess

    r = binding(51).model_copy(update={"permitted_areas": ("Madder",)})
    question = "How many treatments at Amber?"
    with pytest.raises(ValueError):
        request(question, r)
    for arm in ARMS:
        with pytest.raises(ValueError):
            assess(dict(question=question, arm=arm, skip=None), payload("REFUSE: unknown"), None, r)


def test_an_attempt_in_a_non_text_response_remains_an_attempt():
    draft = {"rows": {"report": "units"}}
    for bad in ([draft], {"choices": [{"message": {"content": draft}}]}):
        result = decide(QUESTION, bad, binding(51))
        assert result.kind == "incomplete" and result.attempted


def test_comparison_cannot_ignore_free_text():
    plan = {"grain": "entity", "left": {}, "relation": "gt", "right": 0, "report": "entities"}
    result = emit({"compare": plan}, question="How many fabric batches had a colour note containing blue?")
    assert result.kind == "blocked" and result.attempted


def test_distinct_parent_and_child_key_names_survive_rendering():
    from trial.related_data import bind

    r = binding(51)
    assert not isinstance(r, RelatedRelease)
    b = bind(r, "rolls", ("roll_key", "opened_day", "budget_cents", "region_name"), ("Zone",), "r2")
    data = json.loads(request(QUESTION, b)["messages"][1]["content"].splitlines()[-1])
    assert data["fields"]["entity"] == "batch_id"
    assert data["parent_fields"]["entity"] == "roll_key"


@pytest.mark.parametrize("d,report", [(51, "units"), (52, "cents"), (52, "parent"), (53, "cents")])
def test_sums_are_widened_before_the_first_addition(d, report):
    row = emit({"rows": {"report": report}}, d)
    assert row.kind == "sql" and row.sql
    sql = "".join(row.sql.split()).upper()
    assert "SUM(CAST(" in sql and "ASDECIMAL(38,0)" in sql


def test_nested_sums_are_exact_at_each_input_grain():
    plan = {"steps": [["group", ["entity"], {"v0": ["sum", "units"]}]], "result": ["sum", "v0"]}
    row = emit({"program": plan}, 52)
    assert row.kind == "sql" and row.sql
    sql = "".join(row.sql.split()).upper()
    assert sql.count("SUM(CAST(") == sql.count("ASDECIMAL(38,0)") == 2
