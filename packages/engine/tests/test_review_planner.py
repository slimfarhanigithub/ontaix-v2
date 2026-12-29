"""Question coverage is a conservative veto, independent of answers or database access."""

import json

import pytest

from ontaix_engine.analytics import review_planner
from ontaix_engine.analytics.contracts import EventRelease
from trial.shape_requests import linked


def release():
    return EventRelease(
        table="memory.ops.inspections",
        scope="local",
        revision="r1",
        item="inspection",
        entity="lot",
        fields=(
            "inspection_id",
            "lot_id",
            "inspection_day",
            "stage",
            "cartons",
            "rebate_cents",
            "comment",
            "depot",
            "under_review",
        ),
        states=(("Received", "A"), ("Graded", "B"), ("Packed", "C")),
        areas=("North", "South", "East"),
        permitted_areas=("North", "South"),
        flag="under review",
        definition="absent",
    )


def evaluate(question, plan, r=None):
    seen = []

    def complete(body):
        seen.append(body)
        return json.dumps(plan)

    answer = review_planner.propose(question, r or release(), complete)
    assert len(seen) == answer.calls
    return answer, seen


def accepted(q, plan, r=None):
    answer, _ = evaluate(q, plan, r)
    assert answer.route == "compiled" and answer.query is not None and answer.calls == 1


def refused(q, plan, r=None):
    answer, seen = evaluate(q, plan, r)
    assert answer.route == "invalid" and answer.query is None and answer.calls == 2
    assert seen[0]["messages"][0] != seen[1]["messages"][0]


def test_dead_fields_do_not_cover_a_missing_condition():
    q = "Total cartons Graded at North?"
    state = ["eq", "status", ["state", "B"]]
    area = ["eq", "area", ["place", "North"]]
    refused(q, dict(steps=[["derive", {"v0": state}], ["filter", area]], result=["sum", "units"]))
    refused(
        q,
        dict(
            steps=[["filter", state], ["filter", ["eq", ["place", "North"], ["place", "North"]]]],
            result=["sum", "units"],
        ),
    )
    accepted(
        q, dict(steps=[["filter", area], ["derive", {"v0": state}]], result=["sum", ["if", "v0", "units", 0]])
    )


def test_quoted_text_is_neither_a_predicate_request_nor_a_typed_field():
    q = 'How many comments equal "Graded at North"?'
    accepted(q, dict(result=["count_if", ["exact", "note", "Graded at North"]]))
    refused(q, dict(result=["count"]))
    refused(
        "How many inspections at the same depot have a comment equal to 'area'?",
        dict(result=["count_if", ["exact", "note", "area"]]),
    )


def test_keep_id_order_and_daily_partition():
    q = "Total cartons for the first inspection of each lot by day then inspection ID."
    accepted(
        q,
        dict(
            steps=[["window", ["entity"], {"v0": ["row", "asc"]}], ["filter", ["eq", "v0", 1]]],
            result=["sum", "units"],
        ),
    )
    refused(
        q,
        dict(
            steps=[["group", ["entity"], {"v0": ["min", "day"], "v1": ["max", "units"]}]],
            result=["sum", "v1"],
        ),
    )
    q = "For each day and depot, take the largest rebate, tie by inspection ID. Sum the cartons."
    order = ["row_by", ["cents", "desc"], ["id", "asc"]]

    def plan(keys, rank):
        return dict(
            steps=[["window", keys, {"v0": rank}], ["filter", ["eq", "v0", 1]]], result=["sum", "units"]
        )

    accepted(q, plan(["area", "day"], order))
    refused(q, plan(["area"], ["row_by", ["day", "asc"], *order[1:]]))


def test_detail_filters_only_matter_if_rollup_used():
    r = linked()
    q = "How many restorations with a Testing task were in Central?"
    region = ["eq", "region", ["zone", "Central"]]
    p = dict(
        grain="parent",
        before=[["filter", ["eq", "status", ["state", "T"]]]],
        rollup={"v0": ["count"]},
        steps=[["filter", region]],
        result=["count"],
    )
    refused(q, p, r)
    accepted(q, dict(p, result=["count_if", ["gt", "v0", 0]]), r)
    accepted(
        "Count restorations in Central. Return 0 for none.",
        dict(grain="parent", steps=[["filter", region]], result=["count"]),
        r,
    )


def test_one_fixed_retry_never_sees_response_and_never_uses_an_extra_call():
    q = "How many inspections were Packed?"
    good = dict(result=["count_if", ["eq", "status", ["state", "C"]]])
    wrong = dict(result=["count_if", ["exact", "note", "arbitrary marker"]])
    seen = []

    def complete(body):
        seen.append(body)
        return json.dumps(good if len(seen) == 2 else wrong)

    answer = review_planner.propose(q, release(), complete)
    assert answer.route == "compiled" and answer.calls == len(seen) == 2
    assert "arbitrary marker" not in json.dumps(seen[1])
    for response, route in (
        ({"missing": "driver"}, "missing"),
        ({"unsupported": "median"}, "unsupported"),
        (dict(result=["count_if", ["eq", "area", ["place", "East"]]]), "invalid"),
        ({"sql": "SELECT 1"}, "invalid"),
    ):
        result, _ = evaluate(q, response)
        assert result.route == route and result.calls == 1


def test_structural_then_semantic_rejection_does_not_open_a_third_call():
    replies = iter([dict(result=["median", "units"]), dict(result=["count"])])
    result = review_planner.propose(
        "How many inspections were Received?", release(), lambda _: json.dumps(next(replies))
    )
    assert result.route == "invalid" and result.calls == 2 and result.query is None


def test_invalid_question_and_provider_failure_do_not_trigger_a_retry():
    answer = review_planner.propose("", release(), lambda _: pytest.fail("Invalid question"))
    assert answer.route == "invalid" and not answer.calls

    def unavailable(_):
        raise TimeoutError

    answer = review_planner.propose("Count cartons", release(), unavailable)
    assert answer.route == "unavailable" and answer.calls == 1


@pytest.mark.parametrize(
    "scope", ["across all depots", "combining all depots", "at any depot", "across depots"]
)
def test_location_as_context_is_not_a_grouping_requirement(scope):
    accepted("Total cartons " + scope + "?", dict(result=["sum", "units"]))


def test_dead_windows_and_aliases_do_not_hide_missing_references():
    p: dict = dict(
        steps=[
            ["window", ["area", "day"], {"v0": ["row", "asc"]}],
            ["filter", ["gt", "units", 10]],
            ["derive", {"v1": "units"}],
        ],
        result=["sum", "v1"],
    )
    refused("Total rebates on inspections with cartons above 10?", p)
    refused("How many inspections in the same depot have above ten cartons?", p)
    p["steps"][-1][1]["v1"] = "cents"
    accepted("Total rebates on inspections with cartons above 10?", p)


def test_location_labels_do_not_match_substrings_and_typed_notes_are_not_literals():
    accepted(
        "Count comments containing Northern.", dict(result=["count_if", ["contains", "note", "Northern"]])
    )
    accepted("How many inspections are under review?", dict(result=["count_if", "flag"]))
    refused("How many inspections are under review?", dict(result=["count"]))


def test_single_response_is_never_used_for_budgeted_retries_on_invalid_stage():
    with pytest.raises(ValueError):
        review_planner.request("Total cartons?", release(), "read additional tables")


def test_a_joint_key_cannot_prove_two_independent_differences():
    q = "How many lots had inspections on different days in different depots?"
    # Two distinct tuples can share a day, or share a depot.
    refused(
        q,
        dict(
            steps=[
                ["group", ["entity", "day", "area"], {"v0": ["count"]}],
                ["group", ["entity"], {"v1": ["count"]}],
            ],
            result=["count_if", ["gt", "v1", 1]],
        ),
    )
    accepted(
        q,
        dict(
            steps=[["group", ["entity"], {"v0": ["distinct", "day"], "v1": ["distinct", "area"]}]],
            result=["count_if", ["and", ["gt", "v0", 1], ["gt", "v1", 1]]],
        ),
    )
    accepted(
        "How many distinct day and depot combinations occurred?",
        dict(steps=[["group", ["day", "area"], {"v0": ["count"]}]], result=["count"]),
    )


def test_only_the_rank_partition_can_cover_the_daily_selection():
    q = "For each day and depot, take the largest rebate, tie by inspection ID. Sum the cartons."
    order = ["row_by", ["cents", "desc"], ["id", "asc"]]
    accepted(
        q,
        dict(
            steps=[
                ["derive", {"v0": "day"}],
                ["window", ["area", "v0"], {"v1": order}],
                ["filter", ["eq", "v1", 1]],
            ],
            result=["sum", "units"],
        ),
    )
    for keys in (["day"], ["area"]):
        refused(
            q,
            dict(
                steps=[
                    ["window", keys, {"v1": order}],
                    ["filter", ["eq", "v1", 1]],
                    ["group", ["area", "day"], {"v2": ["sum", "units"]}],
                ],
                result=["sum", "v2"],
            ),
        )
    accepted(
        "For each day of intake select the highest allowance, ties by repair ID. Sum allowances.",
        dict(
            grain="parent",
            steps=[
                ["window", ["opened"], {"v0": ["row_by", ["budget", "desc"], ["entity", "asc"]]}],
                ["filter", ["eq", "v0", 1]],
            ],
            result=["sum", "budget"],
        ),
        linked(),
    )


def test_overlapping_names_imperatives_and_quoted_places():
    accepted("Return only the count of restorations.", dict(grain="parent", result=["count"]), linked())
    r = release().model_copy(
        update=dict(areas=("North", "North Park"), permitted_areas=("North", "North Park"))
    )
    accepted(
        "Total cartons in North Park?",
        dict(result=["sum", ["if", ["eq", "area", ["place", "North Park"]], "units", 0]]),
        r,
    )
    refused("How many inspections in 'North'?", dict(result=["count"]))
    result, seen = evaluate("How many inspections at East?", dict(result=["count"]))
    assert result.route == "invalid" and not seen


def test_constant_comparisons_and_joint_keys_are_not_independent_predicates():
    refused(
        "How many inspections were Packed?",
        dict(
            result=[
                "count_if",
                ["and", ["eq", "status", ["state", "A"]], ["eq", ["state", "C"], ["state", "C"]]],
            ]
        ),
    )
    refused(
        "How many lots had inspections on different days in different depots?",
        dict(
            steps=[
                ["group", ["entity", "day", "area"], {"v0": ["count"]}],
                ["group", ["entity"], {"v1": ["count"], "v2": ["distinct", "day"]}],
            ],
            result=["count_if", ["and", ["gt", "v1", 1], ["gt", "v2", 1]]],
        ),
    )


def test_independent_text_and_verified_condition_both_needed():
    from trial.shape_requests import release as single

    q = "How many annotations contain HOLD but have no quality hold?"
    literal = ["contains", "note", "HOLD"]
    for expression in (["not", "flag"], literal):
        refused(q, dict(result=["count_if", expression]), single(30))
    accepted(q, dict(result=["count_if", ["and", literal, ["not", "flag"]]]), single(30))


def test_all_authored_replacements_match_old_and_new_inputs():
    from trial.coverage_replay import audit

    data = audit()
    assert data["events"] == 445 and data["ms"]["count"] == 40
    assert len(data["values"]) == 5
    assert data["values"]["31-11"] == [0, 0, 0, 0, 2, 6, 10, 13]


def test_five_wrong_plans_flagged_and_all_correct_returned_plans_preserved():
    from trial.coverage_replay import measure
    from trial.shape_requests import ROOT
    from trial.shape_score import CALLS, records, rounds
    from trial.shape_truth import answers

    _, final, _ = rounds(list(records("calls.jsonl", CALLS)), peers=False)
    outcomes = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["final"]["composed"][
        "outcomes"
    ]
    rows = [
        dict(j, metrics=e, verdict=outcomes[j["id"]], supported=type(answers(j)[0]) is int)
        for j, e in final
        if j["arm"] == "composed"
    ]
    impact = measure(rows)
    assert impact["total"] == 64 and impact["executed"] == 41 and impact["correct"] == 36
    assert not impact["lost_correct"] and not impact["missed"]
    assert {v["hint"] for v in impact["flagged"].values()} == {
        "order",
        "partition",
        "comparison",
        "field",
        "condition",
    }


@pytest.mark.parametrize(
    "text", ["in the 'East' depot", "from depot 'East'", "at “East”", "in the East depot"]
)
def test_known_exclusions_stop_before_provider_even_with_articles_and_quotes(text):
    result, seen = evaluate("How many inspections " + text + "?", dict(result=["count"]))
    assert result.route == "invalid" and not seen


def test_chronological_positions_are_not_amount_ranks_and_ties_are_directional():
    q = "Sum rebates for the three largest inspections by cartons. Prefer smaller inspection IDs for ties."

    def plan(order):
        return dict(
            steps=[["window", [], {"v0": order}], ["filter", ["le", "v0", 3]]], result=["sum", "cents"]
        )

    refused(q, plan(["row", "desc"]))
    refused(q, plan(["row_by", ["units", "desc"], ["id", "desc"]]))
    accepted(q, plan(["row_by", ["units", "desc"], ["id", "asc"]]))
    accepted("Sum the rebates for the latest three inspections.", plan(["row", "desc"]))


def test_quoted_lists_and_parent_zone_preserve_every_request():
    for text in ("in 'North' or 'East'", "at 'North', 'South' and 'East'"):
        result, seen = evaluate("How many inspections " + text + "?", dict(result=["count"]))
        assert not seen and result.route == "invalid"
    refused(
        "How many inspections at 'North' or 'South'?",
        dict(result=["count_if", ["eq", "area", ["place", "North"]]]),
    )
    accepted(
        "How many comments equal 'North' or 'East'?",
        dict(result=["count_if", ["or", ["exact", "note", "North"], ["exact", "note", "East"]]]),
    )
    refused("How many restorations in district 'Central'?", dict(grain="parent", result=["count"]), linked())


def test_independent_comparison_is_still_required_for_aliases_of_joint_keys():
    refused(
        "How many lots had inspections on different days in different depots?",
        dict(
            steps=[
                ["derive", {"v2": "day", "v3": "area"}],
                ["group", ["entity", "v2", "v3"], {"v0": ["count"]}],
                ["group", ["entity"], {"v1": ["count"]}],
            ],
            result=["count_if", ["gt", "v1", 1]],
        ),
    )


def test_six_additional_authored_plans_on_common_misses():
    from trial.coverage_replay import audit

    data = audit(additional=True)
    assert data["events"] == 469 and data["ms"]["count"] == 48
    assert len(data["values"]) == 6
    assert data["values"]["30-35"][:4] == [2, 5, 6, 9]
    assert data["values"]["30-22"][:4] == [1, 0, 4, 9]
    assert data["values"]["31-09"][:4] == [90, 366, 595, 1016]
