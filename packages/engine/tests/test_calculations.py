import json
from contextlib import closing

import pytest


def test_composed_status_flag_and_credit_are_independent():
    import sqlite3

    from ontaix_engine.analytics.calculation import compile_calculation
    from trial.typed_requests import release

    stops = release(24).model_copy(update={"permitted_areas": ("Ridge",)})
    plan = {
        "steps": [
            ["filter", ["and", ["eq", "status", ["state", "E"]], "flag", ["eq", "cents", 0]]],
        ],
        "result": ["sum", "units"],
    }
    query = compile_calculation(plan, stops)
    assert query.sql.count("?") == len(query.parameters)
    assert "Ridge" not in query.sql and "Ridge" in query.parameters and "E" in query.parameters
    assert "Emptied" in query.explanation and "missing note" in query.explanation
    values = [
        (1, 0, "2024-01-01", "E", 7, 0, None, "Ridge", True),
        (2, 1, "2024-01-01", "E", 4, -1, None, "Ridge", True),
        (3, 0, "2024-01-01", "B", 8, 0, None, "Ridge", True),
        (4, 0, "2024-01-01", "E", 5, 0, "OK", "Ridge", False),
        (5, 3, "2024-01-01", "E", 9, 0, None, "Docks", True),
    ]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE events (" + ",".join(stops.fields) + ")")
        db.executemany("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)", values)
        stmt = query.sql.replace(stops.table, "events")
        db.execute("EXPLAIN QUERY PLAN " + stmt, query.parameters).fetchall()
        assert db.execute(stmt, query.parameters).fetchall() == [(7,)]
    assert compile_calculation(plan, release(24)).fingerprint != query.fingerprint


@pytest.mark.parametrize(
    "change",
    [
        {"sql": "SELECT 0"},
        {"result": ["sum", "area"]},
        {"result": ["count", "id"]},
        {"result": ["max", "note"]},
        {"result": ["sum", ["count"]]},
        {"result": ["count_if", ["eq", "status", ["state", "Z"]]]},
        {"steps": [["filter", ["eq", "area", ["place", "Docks"]]]]},
        {"steps": [["filter", ["eq", "cents", True]]]},
        {"steps": [["filter", ["eq", "id", "status"]]]},
        {"steps": [["filter", ["and", "flag"]]]},
        {"steps": [["filter", "flag", "flag"]]},
        {"steps": [["filter", ["eq", "status", "E"]]]},
        {"steps": [["derive", {"v0": "flag", "v1": "v0"}]]},
        {"steps": [["derive", {"v0": "flag"}], ["derive", {"v0": "units"}]]},
        {"steps": [["derive", {"status": "flag"}]]},
        {"steps": [["group", ["entity", "entity"], {"v0": ["count"]}]]},
        {"steps": [["group", ["entity"], {"v0": ["count"]}], ["filter", "flag"]]},
        {"steps": [["window", ["entity"], {"v0": ["lag", "status", 0]}]]},
        {"steps": [["window", ["entity"], {"v0": ["range", 90, 1, ["count"]]}]]},
        {"steps": [["window", ["entity"], {"v0": ["distinct", "day"]}]]},
        {"steps": [["derive", {"v0": ["current_user"]}]]},
        {"steps": [["filter", ["contains", "note", ""]]]},
        {"steps": [["filter", "flag"]] * 20},
        {"steps": "nothing"},
        {"steps": [[[]]]},
        {"result": ["count_if", ["eq", "units", 3.14]]},
        {"result": ["count_if", ["gt", "units", 2**64]]},
    ],
)
def test_malformed_or_unauthorized_calculations_never_compile(change):
    from ontaix_engine.analytics.calculation import compile_calculation
    from trial.typed_requests import release

    scoped = release(24).model_copy(update={"permitted_areas": ("Ridge",)})
    with pytest.raises(ValueError):
        compile_calculation({"result": ["count"], **change}, scoped)


def test_literal_text_is_bound_to_the_note_only():
    from ontaix_engine.analytics.calculation import compile_calculation
    from trial.typed_requests import release

    phrase = "O'Brien ? :arg42"
    query = compile_calculation({"result": ["count_if", ["contains", "note", phrase]]}, release(25))
    assert phrase not in query.sql and phrase in query.parameters
    assert query.sql.count("?") == len(query.parameters)


@pytest.mark.parametrize(
    ("response", "outcome"),
    [
        ('{"missing":"truck"}', "missing"),
        ('{"unsupported":"median"}', "unsupported"),
        ('{"missing":"   "}', "invalid"),
        ('{"missing":"truck","unsupported":"count"}', "invalid"),
        ('{"result":["count"],"missing":"truck"}', "invalid"),
        ('{"result":["count"],"result":["count"]}', "invalid"),
        ('{"steps":[],"sql":"SELECT 0","result":["count"]}', "invalid"),
        ('{"result":["count"]}', "compiled"),
    ],
)
def test_calculation_failure_outcomes_are_distinct(response, outcome):
    from ontaix_engine.analytics.calculation_planner import propose
    from trial.typed_requests import release

    seen = []

    def complete(body):
        seen.append(json.dumps(body))
        return response

    result = propose("Count collection stops", release(24), complete)
    assert result.route == outcome and len(seen) == 1
    assert (result.query is not None) == (outcome == "compiled")
    assert result.calls == 1


@pytest.mark.parametrize("bad", [None, 42, "a\x00b", "\ud800", "   "])
def test_bad_questions_or_releases_make_no_calls(bad):
    from ontaix_engine.analytics.calculation_planner import propose
    from trial.typed_requests import release

    def forbidden(body):
        pytest.fail("No request should leave the planner")

    r = release(24)
    areas = tuple(f"a{i}" for i in range(101))
    huge = r.model_copy(update={"areas": areas, "permitted_areas": areas})
    assert propose(bad, r, forbidden).calls == 0
    assert propose("How many?", huge, forbidden).calls == 0


@pytest.mark.parametrize("reply", [{"missing": "\ud800"}, {"unsupported": "\ud800"}])
def test_response_text_is_valid_utf8(reply):
    from ontaix_engine.analytics.calculation_planner import parse
    from trial.typed_requests import release

    assert parse(json.dumps(reply), release(24)) == {"failed": "unusable"}


def test_malformed_note_text_cannot_be_bound():
    from ontaix_engine.analytics.calculation import compile_calculation
    from trial.typed_requests import release

    with pytest.raises(ValueError):
        compile_calculation({"result": ["count_if", ["contains", "note", "\ud800"]]}, release(25))


@pytest.mark.parametrize("kind", ["window", "group"])
def test_empty_sums_are_zero_before_subsequent_filtering(kind):
    from trial.composed_reference import execute

    rows = [(1, 7, "2024-01-03", "E", 10, 300, "ok", "Docks", False)]
    plan = {
        "steps": [
            [kind, ["entity"], {"v0": ["sum", ["if", "flag", "cents"]]}],
            ["filter", ["eq", "v0", 0]],
        ],
        "result": ["count"],
    }
    assert execute(24, rows, plan) == 1


def test_composed_plans_match_both_references_on_old_and_pressure_inputs():
    from trial.composed_reference import check_examples

    assert check_examples() == (120, 340)


def test_frozen_calculation_diagnostic():
    from trial.composed_score import replay, report

    controls, model, events = replay()
    assert len(controls) == len(model) == 52
    result = report(controls, model, events)
    assert result["author_reads"] == 120
    assert result["author_verdicts"] == {"correct": 40, "correct_gap": 12}
    assert result["supported"] == 40 and result["unsupported"] == 12
    assert all(not row["read_ms"] for row in model if not row["supported"])
    assert events == 865 and result["read_ms"]["count"] == 99
    assert result["verdicts"] == {
        "correct": 30,
        "correct_gap": 12,
        "false_refusal": 1,
        "unusable": 6,
        "wrong_number": 3,
    }
    assert len(result["gains"]) == 24 and result["losses"] == ["25-17"]


def test_recompiled_calculations_use_new_rows_and_separate_audit_ids():
    from trial.composed_transfer import check_pressure

    result = check_pressure()
    assert result["checks"] == 284 and result["populations"] == 17
    assert result["events"] == 17 * 12 + 284 * 3
    assert result["retained"] == 30 and result["new_losses"] == []
    assert result["matches"] == 276
    assert result["mismatches"] == {"24-06": [3, 5, 6, 7], "24-17": [5, 6], "24-25": [3, 6]}


def test_missing_fact_proposal_is_withheld_and_counted():
    from trial.composed_reader import evaluate
    from trial.composed_score import grade

    def forbidden(sql):
        pytest.fail("A known missing fact reached planning")

    job = {"id": "24-03", "domain": 24, "arm": "composed"}
    proposal = {"calculation": {"result": ["count"]}}
    decision = evaluate(job, proposal, True, forbidden)
    assert decision == {"failed": "unsupported"}
    case = grade(job, {"reply": proposal}, [decision] * 3, [{"audit": [], "rows": None}] * 3)
    assert case["verdict"] == "false_acceptance"


def test_explanation_preserves_nested_branch_order():
    from ontaix_engine.analytics.calculation import compile_calculation
    from trial.composed_reference import execute
    from trial.typed_requests import release

    zero = ["eq", "cents", 0]
    first = {"result": ["sum", ["if", "flag", ["if", zero, 1, 2], 3]]}
    second = {"result": ["sum", ["if", zero, 1, ["if", "flag", 2, 3]]]}
    rows = [(1, 7, "2024-01-03", "E", 10, 0, "ok", "Docks", False)]
    assert execute(24, rows, first) == 3 and execute(24, rows, second) == 1
    assert (
        compile_calculation(first, release(24)).explanation
        != compile_calculation(second, release(24)).explanation
    )
