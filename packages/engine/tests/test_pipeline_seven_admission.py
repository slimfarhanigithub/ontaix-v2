"""The admission of the hosted comparison: the set operation that compares a column with itself."""

from pathlib import Path

import pytest

import ontaix_engine
from trial import pipeline_seven_admission as admission
from trial import pipeline_seven_score as score
from trial import portable_admission, span_draft_admission
from trial.pipeline_seven import confirmed, peer_decision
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
