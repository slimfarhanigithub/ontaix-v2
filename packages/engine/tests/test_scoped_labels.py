"""An alias must not change the vocabulary of a scoped release."""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.scoped_draft import direct_checks
from ontaix_engine.analytics.scoped_labels import checked_labels, draft_label_report
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial.integer_policy import screen
from trial.integer_requests import binding, catalog

ENTRY = "memory.ops.consignment_entries"
PARENT = "memory.ops.consignments"


def single(expression, condition):
    return f"WITH t AS (SELECT {expression} FROM {ENTRY} e) SELECT COUNT(*) FROM t WHERE {condition}"


def joined(left, right):
    return f"""WITH k AS (SELECT e.consignment_id AS k_id, e.quay AS place FROM {ENTRY} e),
    r AS (SELECT p.consignment_id AS r_id, p.district AS place FROM {PARENT} p)
    SELECT COUNT(*) FROM k JOIN r ON k.k_id=r.r_id WHERE k.place='{left}' AND r.place='{right}'"""


@pytest.mark.parametrize(
    "sql",
    [
        single("e.quay AS place", "t.place='Calder'"),
        single("e.quay AS place", "'Calder'<>place"),
        single("e.quay AS place", "t.place NOT IN ('Sable','Calder')"),
        single("e.quay AS place", "place IS DISTINCT FROM 'Calder'"),
        single("e.quay AS place", "place IS NOT DISTINCT FROM 'Calder'"),
        single("e.quay AS place", "UPPER(t.place)=UPPER('Calder')"),
        single("LOWER(e.quay) AS quay", "quay='Sable'"),
        single("LOWER(e.quay) AS place", "place='Sable'"),
        single("e.action_code AS status", "LOWER(status) IN ('l','x')"),
        single("e.quay AS seal_note", "t.seal_note='North Shore'"),
        single('e.quay AS "Place"', """t."Place"='Calder'"""),
        f"WITH t(place) AS (SELECT e.quay FROM {ENTRY} e) SELECT COUNT(*) FROM t WHERE place='Calder'",
        f"SELECT COUNT(*) FROM (SELECT e.quay place FROM {ENTRY} e) t WHERE UPPER(place)='CALDER'",
        f"WITH t AS (SELECT e.quay place FROM {ENTRY} e), "
        "u AS (SELECT LOWER(t.place) loc FROM t) SELECT COUNT(*) FROM u WHERE 'calder'=loc",
        joined("Canal", "Sable"),
        joined("Sable", "Western"),
        joined("Sable", "Canal").replace("k.place=", "place="),
        single("e.quay AS place", "t.place='Sable'").replace(ENTRY, "memory.ops.hidden"),
        single("e.quay AS place", "t.place='Sable'") + "; SELECT 1",
        single("e.unknown AS place", "t.place='Sable'"),
    ],
)
def test_invalid_or_mismatched_labels_never_get_a_plan(sql):
    assert checked_labels(sql, binding(39)) is None


@pytest.mark.parametrize(
    "sql",
    [
        single("e.quay AS place", "t.place='Sable'"),
        single("e.quay AS place", "UPPER(t.place)=UPPER('Sable')"),
        single("e.action_code AS status", "LOWER(status) IN ('l','i')"),
        single("LOWER(e.quay) AS place", "place='sable'"),
        single("e.seal_note AS note", "t.note='Calder'"),
        single("e.quay AS place", "t.place IS NULL"),
        joined("Sable", "Canal"),
    ],
)
def test_unaffected_sql_is_byte_stable(sql):
    assert checked_labels(sql, binding(39)) == sql


@pytest.mark.parametrize(
    "d,sql",
    [
        (39, single("LOWER(e.quay) AS quay", "t.quay='sable'")),
        (39, single("UPPER(e.quay) AS quay", "t.quay IN ('SPRUCE','SABLE')")),
        (39, single("e.seal_note AS quay", "t.quay='Calder'")),
        (
            39,
            f"SELECT COUNT(*) FROM (SELECT p.district AS quay FROM {PARENT} p) t WHERE t.quay='North Shore'",
        ),
        (
            38,
            "SELECT COUNT(*) FROM (SELECT e.log_text AS stage_code "
            "FROM memory.ops.kiln_steps e) t WHERE t.stage_code='Cobalt'",
        ),
        (
            40,
            "SELECT COUNT(*) FROM (SELECT e.rider_note AS station "
            "FROM memory.ops.rental_sessions e) t WHERE t.station='HOLD'",
        ),
    ],
)
def test_relabel_only_an_unambiguous_name_collision(d, sql):
    r = binding(d)
    assert not direct_checks(sql, r)
    revised = checked_labels(sql, r)
    assert revised is not None and revised != sql and direct_checks(revised, r)
    assert screen(revised, d) is None and checked_labels(revised, r) == revised


class Model:
    def __init__(self, sql):
        self.sql = sql
        self.calls = 0

    def complete_json(self, system, user):
        self.calls += 1
        return dict(answerable=True, sql=self.sql, missing=[])


class Plane:
    def __init__(self):
        self.plans = []

    def tables(self, refs):
        return list(catalog(39).tables)

    def plan(self, sql):
        self.plans.append(sql)

    def profile(self, table):
        pytest.fail("No row profiles")

    def join_profile(self, from_table, from_column, to_table, to_column):
        pytest.fail("No join profiles")


def test_optional_draft_preserves_visibility_and_one_plan_limit():
    plane = Plane()
    r = binding(39)
    model = Model(single("e.quay AS place", "t.place='Calder'"))
    result = draft_label_report("Count entries at the Calder quay", r, model, plane)
    assert isinstance(result, DraftRefused) and not result.attempts and not model.calls and not plane.plans
    result = draft_label_report("Count entries by quay", r, model, plane)
    assert isinstance(result, DraftRefused) and result.failed and model.calls == 1 and not plane.plans
    model = Model(single("LOWER(e.quay) AS quay", "quay='sable'"))
    result = draft_label_report("Count entries at Sable", r, model, plane)
    assert isinstance(result, DraftedQuery) and model.calls == result.attempts == 1
    assert not result.executed_by_engine and plane.plans == [result.sql]


@pytest.mark.parametrize(
    "sql",
    [
        single("e.quay AS place", "EXISTS(SELECT 1 WHERE t.place='Calder')"),
        single("e.quay AS place", f"EXISTS(SELECT 1 FROM {ENTRY} q WHERE t.place='Calder')"),
        f"SELECT COUNT(*) FROM (SELECT e.quay AS place FROM {ENTRY} e "
        f"UNION ALL SELECT q.quay AS wharf FROM {ENTRY} q) u WHERE u.place='Calder'",
        f"SELECT COUNT(*) FROM (SELECT e.quay AS place FROM {ENTRY} e "
        f"EXCEPT SELECT UPPER(q.quay) AS wharf FROM {ENTRY} q) u WHERE u.place='CALDER'",
        single("e.quay AS place", "UPPER(t.place)=UPPER('\u00df')"),
    ],
)
def test_correlated_or_set_projection(sql):
    assert checked_labels(sql, binding(39)) is None


@pytest.mark.parametrize(
    "sql",
    [
        single("e.quay AS place", f"EXISTS(SELECT 1 FROM {ENTRY} t WHERE t.seal_note='Calder')"),
        single("e.quay AS place", "EXISTS(SELECT 1 WHERE t.place='Sable')"),
        f"SELECT COUNT(*) FROM (SELECT e.quay AS place FROM {ENTRY} e "
        f"UNION ALL SELECT q.quay AS wharf FROM {ENTRY} q) u WHERE u.place='Sable'",
        f"SELECT COUNT(*) FROM (SELECT e.quay AS place FROM {ENTRY} e "
        f"UNION ALL SELECT q.seal_note AS wharf FROM {ENTRY} q) u WHERE u.place='Calder'",
    ],
)
def test_column_shadowing_and_free_text_unions(sql):
    assert checked_labels(sql, binding(39)) == sql


@pytest.mark.parametrize(
    "condition",
    [
        "'Calder' IN (t.place)",
        "UPPER('Calder') NOT IN (UPPER(t.place))",
        "CASE t.place WHEN 'Calder' THEN TRUE ELSE FALSE END",
        "CASE 'Calder' WHEN t.place THEN TRUE ELSE FALSE END",
    ],
)
def test_equality_shorthand_preserves_labels(condition):
    sql = single("e.quay AS place", condition)
    assert checked_labels(sql, binding(39)) is None
    valid = sql.replace("Calder", "Sable")
    assert checked_labels(valid, binding(39)) == valid


def test_any_match_across_distinct_domains_or_open_text():
    closed = single("e.quay AS place,e.action_code AS status", "'Sable' IN (t.place,t.status)")
    mixed = single("e.quay AS place,e.seal_note AS memo", "'Calder' IN (t.place,t.memo)")
    assert checked_labels(closed, binding(39)) == closed
    assert checked_labels(closed.replace("Sable", "Calder"), binding(39)) is None
    assert checked_labels(mixed, binding(39)) == mixed
