"""Regression checks for one bounded revision. No provider or remote database."""

import json

import pytest

from trial.typed_requests import release


@pytest.mark.parametrize(
    "phrase", ["", " ", "\t", "O'Brien ? :arg9", "a%b_", "cafe\u0301", "\n", "' OR 1=1 --"]
)
def test_whole_note_uses_one_parameter_and_false_for_null(phrase):
    from ontaix_engine.analytics.calculation import compile_calculation

    r = release(26)
    q = compile_calculation({"result": ["count_if", ["exact", "note", phrase]]}, r)
    assert q.parameters == (phrase, *r.permitted_areas)
    assert "COALESCE(_note = ?, FALSE)" in q.sql
    assert q.sql.count("?") == len(q.parameters)
    assert repr(phrase) in q.explanation


@pytest.mark.parametrize(
    "term",
    [
        ["exact", "area", "Harbor"],
        ["exact", "status", "R"],
        ["exact", "note", None],
        ["exact", "note", "\0"],
        ["exact", "note", "a" * 129],
        ["exact", "note", ["state", "D"]],
        ["exact", "note"],
        ["exact", "note", "", "more"],
        ["contains", "note", ""],
    ],
)
def test_exact_operator_does_not_authorize_other_text_bindings(term):
    from ontaix_engine.analytics.calculation import compile_calculation

    with pytest.raises(ValueError):
        compile_calculation({"result": ["count_if", term]}, release(26))


@pytest.mark.parametrize(
    ("initial", "stage"),
    [
        ({"steps": [["filter", "untrusted_injection"]], "result": ["count"]}, "filter"),
        ({"steps": [["group", ["unknown"], {"v0": ["count"]}]], "result": ["count"]}, "group"),
        ({"steps": [["derive", {"v0": "garbage"}]], "result": ["count"]}, "derive"),
        ({"steps": [["window", [], {"v0": ["lag", "cents", 0]}]], "result": ["count"]}, "window"),
        ({"result": ["max", "note"]}, "result"),
    ],
)
def test_only_stage_and_authorized_context_can_reach_a_single_revision(initial, stage):
    from ontaix_engine.analytics.calculation_planner import request
    from ontaix_engine.analytics.feedback import propose_with_feedback, revision

    q = "Count records with empty notes."
    r = release(26).model_copy(update={"permitted_areas": ("Cedar",)})
    calls = []

    def complete(body):
        calls.append(body)
        if len(calls) == 1:
            return json.dumps(initial)
        return '{"result":["count_if",["exact","note",""]]}'

    answer = propose_with_feedback(q, r, complete)
    assert answer.route == "compiled" and answer.query is not None and answer.calls == 2
    assert answer.query.parameters == ("", "Cedar")
    assert calls == [request(q, r), revision(q, r, stage)]
    for word in ("untrusted_injection", "garbage", "unknown", "Vale", "Harbor", "Delta"):
        assert word not in json.dumps(calls[-1])
    assert calls[0]["messages"][1] == calls[1]["messages"][1]


@pytest.mark.parametrize(
    ("first", "route"),
    [
        ('{"result":["count"]}', "compiled"),
        ('{"unsupported":"unavailable operation"}', "unsupported"),
        ('{"missing":"reason"}', "missing"),
        ('{"missing":" "}', "invalid"),
        ('{"sql":"SELECT 0"}', "invalid"),
        ('{"result":[],"result":[]}', "invalid"),
        ('{"steps":[["filter","bogus"],["unknown"]],"result":["count"]}', "invalid"),
        ('{"steps":[["filter","bogus"],[]],"result":["count"]}', "invalid"),
        ('{"steps":[["filter","bogus"],["filter",["place","Harbor"]]],"result":["count"]}', "invalid"),
        ("not json", "invalid"),
        (None, "invalid"),
        ('{"result":["count"],"steps":' + json.dumps([["filter", "flag"]] * 7) + "}", "invalid"),
        ('{"result":["count_if",["eq","area",["place","Harbor"]]]}', "invalid"),
    ],
)
def test_ineligible_replies_do_not_start_a_second_call(first, route):
    from ontaix_engine.analytics.feedback import propose_with_feedback

    calls = []

    def complete(body):
        calls.append(body)
        return first

    answer = propose_with_feedback("Count events", release(26), complete)
    assert answer.route == route and answer.calls == len(calls) == 1


def test_repeated_bad_result_and_outage_never_fall_back():
    from ontaix_engine.analytics.feedback import propose_with_feedback, revision

    for stage in ("missing", "location", "filter\nother", "no_content", "bounds"):
        with pytest.raises(ValueError):
            revision("Count events", release(26), stage)
    for outage in (1, 2, 3):
        calls = []

        def complete(body, calls=calls, outage=outage):
            calls.append(body)
            if len(calls) == outage:
                raise TimeoutError
            return '{"result":["max","note"]}'

        outcome = propose_with_feedback("Count events", release(26), complete)
        assert outcome.route == ("unavailable" if outage < 3 else "invalid")
        assert outcome.query is None and outcome.calls == len(calls) == min(outage, 2)
    assert propose_with_feedback(" ", release(26), complete).calls == 0


def test_original_calculation_rejections_are_selected_without_model_replay():
    from trial.feedback_requests import render, schedule
    from trial.ledger_requests import schedule as original
    from trial.ledger_score import CALLS, records

    jobs = original()
    failed = sorted(j["index"] for j in records("calls.jsonl", CALLS) if j.get("category"))
    retry = schedule()
    assert len(retry) == len(failed) == 15
    assert [j["id"] for j in retry] == [jobs[i]["id"] for i in failed]
    for job, body in zip(retry, render(), strict=True):
        assert job["arm"] == "composed" and job["question"] in body["messages"][1]["content"]
        assert set(body) == {"messages", "response_format"} and len(body["messages"]) == 2


def test_feedback_audit_rechecks_the_text_and_business_reference_answers():
    from trial.feedback_requests import ROOT
    from trial.feedback_score import report

    result = report()
    assert result["controls"] == 40 and result["attempts"] == 15
    assert result["initial_correct"] == 35 and result["supported"] == 50
    assert result["unavailable"] == 14 and result["false_acceptance"] == 0
    assert result["correct"] == result["initial_correct"] + result["verdicts"].get("correct", 0)
    assert sum(result["verdicts"].values()) == 15
    assert 0 < result["eur"] <= result["peak"] <= 0.4
    assert json.loads(json.dumps(result)) == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def test_bound_dates_on_the_isolated_text_populations():
    from trial.feedback_score import check_dates

    assert check_dates() == (15, 76)


def test_retained_calculations_transfer_to_new_populations_including_prior_constants():
    from collections import Counter

    from trial.feedback_transfer import schedule, source
    from trial.ledger_data import DOMAINS
    from trial.typed_reference import is_flag
    from trial.typed_requests import release

    jobs = schedule()
    assert len({job["id"] for job, reply in jobs}) == len(jobs) == 64
    assert Counter(next(iter(reply)) for _, reply in jobs) == {"gap": 14, "calculation": 45, "failed": 5}
    for domain in DOMAINS:
        r = release(domain)
        answers = []
        for k in range(4):
            rows, expected = source(domain, k)
            assert all(
                row[7] in r.permitted_areas and row[8] == is_flag(row[6], r.definition) for row in rows
            )
            assert len({row[0] for row in rows}) == len(rows)
            assert sum(type(n) is int for n in expected) == 25
            answers.append(expected)
        for pos in (31,) if domain == 26 else (9, 18):
            assert len({a[pos] for a in answers}) > 1
        assert sum(len(set(col)) > 1 for col in zip(*answers, strict=True)) == 25


def test_transfer_archive_reproduces_every_previously_fixed_outcome():
    from trial.feedback_requests import ROOT
    from trial.feedback_transfer import report

    observed = report()
    assert sum(observed["counts"].values()) == 256
    assert observed["counts"]["unavailable"] == 56
    assert observed["rows"] == 403
    assert observed == json.loads((ROOT / "transfer.json").read_text(encoding="utf-8"))


def test_independent_controls_only_cover_the_unusable_questions():
    from ontaix_engine.analytics.calculation import compile_calculation
    from trial.feedback_transfer import schedule, source
    from trial.typed_requests import release

    cases = schedule(controls=True)
    assert len(cases) == 5
    assert {j["id"] for j, _ in cases} == {j["id"] for j, r in schedule() if "failed" in r}
    for job, reply in cases:
        d = job["domain"]
        assert compile_calculation(reply["calculation"], release(d)).parameters
        assert all(type(source(d, k)[1][int(job["id"].split("-")[1])]) is int for k in range(7))


def test_unscored_author_controls_match_both_references_on_all_ledgers():
    from trial.feedback_transfer import report

    observed = report(controls=True)
    assert observed["counts"] == {"exact": 35} and observed["misses"] == []
    assert observed["events"] == 232 and observed["rows"] == 3238


def test_parameter_order_follows_the_original_sql_even_if_the_ast_reverses_date_arguments():
    from ontaix_engine.analytics.calculation import compile_calculation
    from trial.typed_literal import materialize

    plan = {
        "steps": [["window", ["entity"], {"v0": ["lag", "day", 1]}]],
        "result": [
            "sum",
            [
                "days",
                ["if", ["exact", "note", "first"], "day", "v0"],
                ["if", ["exact", "note", "second"], "day", "v0"],
            ],
        ],
    }
    query = compile_calculation(plan, release(26))
    assert query.parameters[:2] == ("first", "second")
    sql = materialize(query)
    assert sql.index("'first'") < sql.index("'second'")


@pytest.mark.parametrize(
    ("statement", "params"),
    [
        ("SELECT ? + ?", (1,)),
        ("SELECT ?", (1, 2)),
        ("SELECT :p0, ?", (1,)),
        ("SELECT '?' || ?", ("a", "b")),
        ("SELECT :p0", (1,)),
        ("SELECT ?", (False,)),
    ],
)
def test_bad_parameter_identity_fails_closed(statement, params):
    from ontaix_engine.analytics import Prepared
    from trial.typed_literal import materialize

    with pytest.raises(ValueError):
        materialize(Prepared(statement, params, "", ""))


def test_existing_question_mark_literal_and_marker_text_remain_untouched():
    from ontaix_engine.analytics import Prepared
    from trial.typed_literal import materialize

    stmt = "SELECT CONCAT('?', ?, ':p1', ?)"
    assert (
        materialize(Prepared(stmt, (":p1", "O'Brien ?"), "", ""))
        == "SELECT CONCAT('?', ':p1', ':p1', 'O''Brien ?')"
    )
