"""The admission of the hosted comparison: a column compared with itself, as a set operation
that is refused and as a row test against a grouped query that is admitted."""

from pathlib import Path

import pytest

import ontaix_engine
from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_seven_admission as admission
from trial import pipeline_seven_score as score
from trial import pipeline_six_inputs as spent
from trial import portable_admission, span_draft_admission
from trial.pipeline_seven import confirmed, peer_decision
from trial.pipeline_seven_local import Local
from trial.pipeline_seven_model import identity
from trial.portable_fixtures import binding

T = "memory.ops.portable_51_dye_treatments"
W = "memory.ops.portable_52_work_orders"
OPS = "memory.ops.portable_52_maintenance_operations"
S = f"SELECT batch_id FROM {T} WHERE process_code = 'S'"
B = f"SELECT batch_id FROM {T} WHERE process_code = 'B'"
INTERSECT = f"SELECT count(*) FROM ({S} INTERSECT {B}) x"
GROUPED = (
    f"WITH g AS (SELECT batch_id, max(treatment_day) AS d FROM {T} GROUP BY batch_id) "
    f"SELECT count(*) FROM {T} t JOIN g ON t.batch_id = g.batch_id WHERE t.treatment_day = g.d"
)
COMPARED = {
    "intersect": INTERSECT,
    "intersect all": f"SELECT count(*) FROM ({S} INTERSECT ALL {B}) x",
    "except": f"SELECT count(*) FROM ({S} EXCEPT {B}) x",
    "except all": f"SELECT count(*) FROM ({S} EXCEPT ALL {B}) x",
    "through common table expressions": (
        f"WITH a AS ({S}), b AS ({B}) "
        "SELECT count(*) FROM (SELECT batch_id FROM a INTERSECT SELECT batch_id FROM b) x"
    ),
    "through subqueries": (
        f"SELECT count(*) FROM (SELECT p.batch_id FROM ({S}) p INTERSECT SELECT q.batch_id FROM ({B}) q) x"
    ),
    "under another name": (
        f"SELECT count(*) FROM (SELECT batch_id AS k FROM {T} WHERE process_code = 'S' "
        f"INTERSECT SELECT batch_id AS other FROM {T} WHERE process_code = 'B') x"
    ),
    "inside an expression": (
        f"SELECT count(*) FROM (SELECT batch_id + 0 FROM {T} WHERE process_code = 'S' "
        f"INTERSECT SELECT batch_id * 1 FROM {T} WHERE process_code = 'B') x"
    ),
    "a side that is a union": f"SELECT count(*) FROM (({S} UNION {B}) INTERSECT {B}) x",
    "the second of two columns": (
        f"SELECT count(*) FROM (SELECT treatment_day, batch_id FROM {T} WHERE process_code = 'S' "
        f"INTERSECT SELECT treatment_day, batch_id FROM {T} WHERE process_code = 'B') x"
    ),
}
LEFT_ALONE = {
    "no set operation": f"SELECT count(*) FROM {T} WHERE process_code = 'S'",
    "union": f"SELECT count(*) FROM ({S} UNION {B}) x",
    "union all": f"SELECT count(*) FROM ({S} UNION ALL {B}) x",
    "a match with a grouped step": GROUPED,
}


def test_this_checkout_is_the_one_under_test():
    engine = Path(__file__).resolve().parents[1]
    assert Path(str(ontaix_engine.__file__)).resolve().is_relative_to(engine)
    assert Path(str(admission.__file__)).resolve().is_relative_to(engine)


def test_the_screens_of_the_earlier_comparisons_admit_the_intersection_of_a_column_with_itself():
    release = binding(51)
    assert portable_admission.screen(INTERSECT, release) is None
    assert span_draft_admission.screen(INTERSECT, release) is None
    # The same comparison is refused by both when it is written as a join or as an IN test.
    joined = f"SELECT count(*) FROM {T} a JOIN {T} b ON a.batch_id = b.batch_id"
    tested = f"SELECT count(*) FROM {T} WHERE process_code = 'S' AND batch_id IN ({B})"
    for statement in (joined, tested):
        assert portable_admission.screen(statement, release) == "join"
        assert span_draft_admission.screen(statement, release) == "join"


@pytest.mark.parametrize("name", sorted(COMPARED))
def test_a_set_operation_that_compares_a_column_with_itself_is_refused_as_a_join(name):
    release = binding(51)
    why, reason = admission.explain(COMPARED[name], release)
    assert why == "join" and admission.screen(COMPARED[name], release) == "join"
    assert "batch_id" in reason or "treatment_day" in reason
    assert "with itself" in reason


@pytest.mark.parametrize("name", sorted(LEFT_ALONE))
def test_every_other_statement_keeps_the_verdict_of_the_drafting_admission(name):
    release = binding(51)
    statement = LEFT_ALONE[name]
    assert span_draft_admission.screen(statement, release) is None
    assert admission.explain(statement, release) == span_draft_admission.explain(statement, release)


def test_a_refusal_of_the_drafting_admission_keeps_its_label_and_reason():
    release = binding(51)
    for statement in (
        f"SELECT count(*) FROM {T} a JOIN {T} b ON a.batch_id = b.batch_id",
        f"SELECT * FROM {T}",
        f"SELECT count(*) FROM {T} WHERE process_code = 'Z'",
        f"SELECT max(fabric_metres) FROM {T}",
        "SELECT count(*) FROM memory.ops.another_table",
        "not a statement",
    ):
        found = span_draft_admission.explain(statement, release)
        assert found[0] is not None and admission.explain(statement, release) == found


def test_a_set_operation_between_two_tables_is_left_to_the_shared_validator():
    release = binding(52)
    related = (
        f"SELECT count(*) FROM (SELECT work_order_id FROM {W} INTERSECT SELECT work_order_id FROM {OPS}) x"
    )
    unrelated = (
        f"SELECT count(*) FROM (SELECT work_order_id FROM {W} INTERSECT SELECT operation_id FROM {OPS}) x"
    )
    assert admission.screen(related, release) is None
    assert admission.screen(unrelated, release) == "join"


def test_a_set_operation_whose_columns_cannot_be_traced_is_refused():
    assert admission.compared(f"SELECT * FROM {T} INTERSECT SELECT * FROM {T}") != ""
    assert admission.compared(f"SELECT t.* FROM {T} t EXCEPT SELECT batch_id FROM {T}") != ""
    assert admission.compared(f"SELECT batch_id, 1 FROM {T} INTERSECT SELECT treatment_id FROM {T}") != ""
    assert admission.compared("SELECT 1 INTERSECT SELECT 1") == ""
    assert admission.compared(f"SELECT treatment_id FROM {T} INTERSECT SELECT batch_id FROM {T}") == ""


@pytest.mark.parametrize("arm", ["langchain", "llamaindex", "haystack", "pydantic_ai"])
def test_the_refusal_reaches_every_framework(arm):
    job = dict(arm=arm, domain=51, question="How many fabric batches were Scoured and Bleached?", skip=None)
    decision = peer_decision(job, INTERSECT)
    assert (decision.kind, decision.attempted, decision.sql) == ("blocked", True, None)
    plain = peer_decision(job, f"SELECT count(*) FROM {T} WHERE process_code = 'S'")
    assert plain.kind == "sql"


def test_the_refusal_reaches_the_native_configuration_and_the_read():
    job = dict(arm="native", domain=51, index=0, repeat=False, question="How many?", skip=None)
    row = dict(job=identity(job), arm="native", domain=51, index=0, repeat=False, kind="sql", attempted=True)
    with pytest.raises(ValueError):
        confirmed(dict(row, sql=INTERSECT, typed={}), job)
    cell = dict(seed=0, expected=1)

    def never(d, seed, sql):
        raise AssertionError("A refused statement reached the read path")

    score.observe(cell, 51, INTERSECT, never)
    assert cell["status"] == "blocked" and cell["error"] == "join"


def test_a_match_with_a_grouped_step_is_admitted_for_a_framework_as_for_the_native_route():
    release = binding(51)
    job = dict(arm="haystack", domain=51, question="How many treatments fell on the last day?", skip=None)
    assert portable_admission.screen(GROUPED, release) == "join"
    decision = peer_decision(job, GROUPED)
    assert (decision.kind, decision.sql) == ("sql", GROUPED)


def test_a_finding_is_empty_for_an_admitted_statement_and_words_a_refusal():
    release = binding(51)
    assert admission.finding(f"SELECT count(*) FROM {T}", release) == ""
    assert admission.finding(GROUPED, release) == ""
    extreme = admission.finding(f"SELECT max(fabric_metres) FROM {T}", release)
    assert "COUNT, COUNT_IF, SUM or AVG" in extreme
    compared = admission.finding(INTERSECT, release)
    assert "with itself" in compared
    unknown = admission.finding(f"SELECT count(*) FROM {T} WHERE process_code = 'Z'", release)
    assert unknown.startswith("The statement is not admitted")
    long = admission.finding("SELECT " + ", ".join(f"c{n}" for n in range(400)) + f" FROM {T}", release)
    assert 0 < len(long) <= admission.MAX_FINDING


C = "memory.ops.portable_53_instrument_checks"
TOP = f"SELECT batch_id FROM {T} GROUP BY batch_id ORDER BY sum(dye_cost_cents) DESC, batch_id LIMIT 1"
ROW_TESTS = {
    "in": f"SELECT count(*) FROM {T} WHERE batch_id IN ({TOP})",
    "not in": (
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN "
        f"(SELECT batch_id FROM {T} WHERE process_code = 'B' GROUP BY batch_id)"
    ),
    "not in, written with not in front": (
        f"SELECT count(*) FROM {T} WHERE NOT batch_id IN "
        f"(SELECT batch_id FROM {T} WHERE process_code = 'B' GROUP BY batch_id)"
    ),
    "not in of a grouped common table expression": (
        f"WITH g AS (SELECT batch_id FROM {T} WHERE process_code = 'B' GROUP BY batch_id) "
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN (SELECT batch_id FROM g)"
    ),
    "a scalar subquery": f"SELECT count(*) FROM {T} WHERE batch_id = ({TOP})",
    "a scalar subquery on the left": f"SELECT count(*) FROM {T} WHERE ({TOP}) = batch_id",
    "a correlated exists": (
        f"SELECT count(*) FROM {T} o WHERE EXISTS (SELECT 1 FROM {T} u WHERE u.batch_id = o.batch_id "
        "AND u.process_code = 'B' GROUP BY u.batch_id HAVING count(*) > 1)"
    ),
    "through a grouped common table expression": (
        f"WITH g AS (SELECT batch_id, sum(dye_cost_cents) AS total FROM {T} GROUP BY batch_id), "
        "top AS (SELECT batch_id FROM g ORDER BY total DESC, batch_id LIMIT 1) "
        f"SELECT count(*) FROM {T} WHERE batch_id = (SELECT batch_id FROM top)"
    ),
    "in of a grouped common table expression": (
        f"WITH g AS ({TOP}) SELECT count(*) FROM {T} WHERE batch_id IN (SELECT batch_id FROM g)"
    ),
    "inside an aggregate filter": (
        f"SELECT coalesce(sum(adjustment_cents) FILTER (WHERE check_day = (SELECT check_day FROM {C} "
        f"GROUP BY check_day ORDER BY count(*) DESC, check_day LIMIT 1)), 0) FROM {C}"
    ),
    "beside an approved relationship": (
        f"SELECT count(*) FROM {OPS} mo JOIN {W} wo ON mo.work_order_id = wo.work_order_id "
        f"WHERE wo.service_region IN (SELECT service_region FROM {W} GROUP BY service_region "
        "ORDER BY sum(authorised_cents) DESC, service_region LIMIT 1)"
    ),
}
DOMAIN = {"inside an aggregate filter": 53, "beside an approved relationship": 52}
STILL_REFUSED = {
    "not in of an ungrouped query": (
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN (SELECT batch_id FROM {T} WHERE process_code = 'B')"
    ),
    "not in with distinct in place of group by": (
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN (SELECT DISTINCT batch_id FROM {T})"
    ),
    "not in on a tested side that is an expression": (
        f"SELECT count(*) FROM {T} WHERE batch_id + 0 NOT IN (SELECT batch_id FROM {T} GROUP BY batch_id)"
    ),
    "not in of a projection that is an expression": (
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN (SELECT batch_id + 1 FROM {T} GROUP BY batch_id)"
    ),
    "not in of another column": (
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN (SELECT treatment_id FROM {T} GROUP BY treatment_id)"
    ),
    "not in of a query grouped on another column": (
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN "
        f"(SELECT max(treatment_id) FROM {T} GROUP BY treatment_day)"
    ),
    "not in between two tables": (
        f"SELECT count(*) FROM {OPS} mo WHERE mo.operation_id NOT IN "
        f"(SELECT work_order_id FROM {W} GROUP BY work_order_id)"
    ),
    "not in of an intersection": (
        f"SELECT count(*) FROM {T} WHERE batch_id NOT IN (SELECT batch_id FROM {T} GROUP BY batch_id "
        f"INTERSECT SELECT batch_id FROM {T} GROUP BY batch_id)"
    ),
    "not in beside a plain self-join": (
        f"SELECT count(*) FROM {T} a JOIN {T} b ON a.batch_id = b.batch_id "
        f"WHERE a.batch_id NOT IN (SELECT batch_id FROM {T} GROUP BY batch_id)"
    ),
    "in of an ungrouped query": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT batch_id FROM {T} WHERE process_code = 'B')"
    ),
    "a scalar subquery that is not grouped": (
        f"SELECT count(*) FROM {T} WHERE batch_id = "
        f"(SELECT batch_id FROM {T} ORDER BY dye_cost_cents LIMIT 1)"
    ),
    "distinct in place of group by": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT DISTINCT batch_id FROM {T})"
    ),
    "an exists that is not grouped": (
        f"SELECT count(*) FROM {T} o WHERE EXISTS "
        f"(SELECT 1 FROM {T} u WHERE u.batch_id = o.batch_id AND u.process_code = 'B')"
    ),
    "an exists grouped on another column": (
        f"SELECT count(*) FROM {T} o WHERE EXISTS (SELECT 1 FROM {T} u WHERE u.batch_id = o.batch_id "
        "GROUP BY u.treatment_day)"
    ),
    "a plain join of the table with itself": (
        f"SELECT count(*) FROM {T} a JOIN {T} b ON a.batch_id = b.batch_id"
    ),
    "a row test beside a plain self-join": (
        f"SELECT count(*) FROM {T} a JOIN {T} b ON a.batch_id = b.batch_id "
        f"WHERE a.batch_id IN (SELECT batch_id FROM {T} GROUP BY batch_id)"
    ),
    "in of another column": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT treatment_id FROM {T} GROUP BY treatment_id)"
    ),
    "a tested side that is an expression": (
        f"SELECT count(*) FROM {T} WHERE batch_id + 0 IN (SELECT batch_id FROM {T} GROUP BY batch_id)"
    ),
    "a projection that is an expression": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT batch_id + 1 FROM {T} GROUP BY batch_id)"
    ),
    "a subquery that is an intersection": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT batch_id FROM {T} GROUP BY batch_id "
        f"INTERSECT SELECT batch_id FROM {T} GROUP BY batch_id)"
    ),
    "a subquery that is an exception": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT batch_id FROM {T} GROUP BY batch_id "
        f"EXCEPT SELECT batch_id FROM {T} WHERE process_code = 'B' GROUP BY batch_id)"
    ),
    "a subquery that is a union with an ungrouped side": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT batch_id FROM {T} GROUP BY batch_id "
        f"UNION SELECT batch_id FROM {T})"
    ),
    "a grouped query that looks back at the outer row": (
        f"SELECT count(*) FROM {T} o WHERE batch_id IN (SELECT batch_id FROM {T} u GROUP BY batch_id "
        "HAVING max(u.batch_id) > o.batch_id)"
    ),
    "a grouped query over a self-join": (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT a.batch_id FROM {T} a JOIN {T} b "
        "ON a.treatment_id = b.treatment_id GROUP BY a.batch_id)"
    ),
    "a join on a row test of two tables": (
        f"SELECT count(*) FROM {OPS} mo WHERE mo.operation_id IN "
        f"(SELECT work_order_id FROM {W} GROUP BY work_order_id)"
    ),
}


@pytest.mark.parametrize("name", sorted(ROW_TESTS))
def test_a_row_test_against_a_query_grouped_on_the_tested_column_is_admitted(name):
    release = binding(DOMAIN.get(name, 51))
    sql = ROW_TESTS[name]
    # The screens of the drafting route read it as a join of the table with itself.
    assert span_draft_admission.screen(sql, release) == "join"
    assert admission.screen(sql, release) is None and admission.finding(sql, release) == ""


@pytest.mark.parametrize("name", sorted(STILL_REFUSED))
def test_every_other_comparison_of_a_column_with_itself_stays_refused(name):
    release = binding(52 if "two tables" in name else 51)
    sql = STILL_REFUSED[name]
    assert "another column" not in name or span_draft_admission.screen(sql, release) is not None
    assert admission.screen(sql, release) == "join"
    assert admission.finding(sql, release).startswith("The statement is not admitted")


@pytest.mark.parametrize("name", sorted(COMPARED))
def test_a_set_operation_stays_refused_beside_an_admitted_row_test(name):
    inner = COMPARED[name].removeprefix("SELECT count(*) FROM (").removesuffix(") x")
    both = f"SELECT count(*) FROM {T} WHERE batch_id IN ({TOP}) AND batch_id IN (SELECT * FROM ({inner}) s)"
    assert admission.screen(COMPARED[name], binding(51)) == "join"
    assert admission.screen(both, binding(51)) is not None


def test_an_admitted_row_test_still_passes_every_other_check():
    release = binding(51)
    row = f"batch_id IN ({TOP})"
    assert admission.screen(f"SELECT batch_id FROM {T} WHERE {row}", release) == "result"
    assert admission.screen(f"SELECT max(fabric_metres) FROM {T} WHERE {row}", release) == "result"
    assert admission.screen(f"SELECT * FROM {T} WHERE {row}", release) == "wildcard"
    unlisted = f"SELECT count(*) FROM {T} WHERE process_code = 'Z' AND {row}"
    assert admission.screen(unlisted, release) == "closed_value"
    outside = f"SELECT count(*) FROM {T} WHERE {row} AND batch_id IN (SELECT batch_id FROM memory.ops.other)"
    assert admission.screen(outside, release) is not None


@pytest.mark.parametrize("arm", ["langchain", "llamaindex", "haystack", "pydantic_ai"])
def test_the_row_test_is_decided_the_same_for_every_configuration(arm):
    job = dict(arm=arm, domain=51, question="How many treatments has the costliest batch?", skip=None)
    for name in ("in", "a scalar subquery", "a correlated exists"):
        decision = peer_decision(job, ROW_TESTS[name])
        assert (decision.kind, decision.attempted, decision.sql) == ("sql", True, ROW_TESTS[name])
    refused = peer_decision(job, STILL_REFUSED["in of an ungrouped query"])
    assert (refused.kind, refused.attempted, refused.sql) == ("blocked", True, None)
    cell = dict(seed=0, expected=1)
    score.observe(cell, 51, STILL_REFUSED["in of an ungrouped query"], lambda d, seed, sql: ([], 0, "plan"))
    assert cell["status"] == "blocked" and cell["error"] == "join"


def test_a_row_test_gives_the_figure_of_the_match_with_the_grouped_step():
    joined = f"WITH g AS ({TOP}) SELECT count(*) FROM {T} t JOIN g ON t.batch_id = g.batch_id"
    assert admission.screen(joined, binding(51)) is None
    reader = Local(spent.population)
    try:
        for seed in range(3):
            wanted, _, error = reader.execute(51, seed, joined)
            assert error is None and wanted[0][0] > 0
            for name in ("in", "a scalar subquery", "in of a grouped common table expression"):
                assert reader.execute(51, seed, ROW_TESTS[name])[0] == wanted
    finally:
        reader.close()


def test_the_join_finding_names_the_admitted_shapes_and_nothing_of_the_schema():
    label = admission._LABELS["join"]
    for word in ("IN", "scalar subquery", "EXISTS", "grouped", "self-join", "INTERSECT", "EXCEPT"):
        assert word in label
    for release in (binding(51), binding(52), binding(53)):
        event = release.detail if isinstance(release, RelatedRelease) else release
        assert not any(field in label for field in event.fields) and "memory." not in label
    found = admission.finding(STILL_REFUSED["in of an ungrouped query"], binding(51))
    assert label in found and len(found) <= admission.MAX_FINDING
    # As specific as the finding for a refused result: both say what to write instead.
    assert len(label) >= len(admission._LABELS["result"]) // 2


def test_a_row_test_against_an_aggregate_keeps_the_verdict_of_the_shared_screen():
    # The shared validator follows a column through no aggregate, so it reads no comparison of
    # a column with itself here. This module adds nothing to that verdict and takes nothing away.
    release = binding(51)
    for sql in (
        f"SELECT count(*) FROM {T} WHERE batch_id IN (SELECT max(batch_id) FROM {T})",
        f"SELECT count(*) FROM {T} WHERE batch_id = (SELECT min(batch_id) FROM {T} WHERE process_code = 'B')",
    ):
        assert admission.screen(sql, release) == portable_admission.screen(sql, release)
        assert admission.explain(sql, release) == span_draft_admission.explain(sql, release)


def test_a_negated_membership_is_admitted_where_the_negated_existence_is():
    release = binding(51)
    grouped = f"SELECT batch_id FROM {T} WHERE process_code = 'B' GROUP BY batch_id"
    absent = (
        f"WITH g AS ({grouped}) SELECT count(*) FROM {T} o "
        "WHERE NOT EXISTS (SELECT 1 FROM g WHERE g.batch_id = o.batch_id)"
    )
    member = f"SELECT count(*) FROM {T} WHERE batch_id NOT IN ({grouped})"
    # The drafting admission admits the negated existence against a grouped step.
    assert span_draft_admission.screen(absent, release) is None
    assert admission.screen(absent, release) is None and admission.screen(member, release) is None
    for arm in ("langchain", "llamaindex", "haystack", "pydantic_ai"):
        job = dict(
            arm=arm, domain=51, question="How many treatments are of batches never Bleached?", skip=None
        )
        decision = peer_decision(job, member)
        assert (decision.kind, decision.sql) == ("sql", member)
    # Admitted as written and read on its own figure: here no batch is null, so both forms agree.
    reader = Local(spent.population)
    try:
        for seed in range(3):
            wanted, _, error = reader.execute(51, seed, absent)
            assert error is None and reader.execute(51, seed, member)[0] == wanted
    finally:
        reader.close()
