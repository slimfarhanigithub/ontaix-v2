"""Grouped scalar proposals must preserve units, grouping keys and empty parent groups."""

import pytest
from pydantic import ValidationError

from ontaix_engine.analytics.group_comparison import Comparison, Operand, compile_comparison
from trial.candidate_adapter import assess
from trial.framework_compare import payload
from trial.integer_policy import screen
from trial.integer_requests import binding, linked, release
from trial.suggestion_catalog import compact


def paired(**changes):
    return Comparison.model_validate(
        dict(
            grain="entity_day",
            left=dict(status="S"),
            relation="both",
            right=dict(status="T"),
            report="entities",
        )
        | changes
    )


def test_paired_conditions_have_one_count_per_qualifying_entity():
    sql = compile_comparison(paired(), binding(40))
    assert "COUNT(DISTINCT" in sql and "GROUP BY" in sql and "session_day" in sql
    assert "'S'" in sql and "'T'" in sql
    assert screen(sql, 40) is None


def test_recheck_the_release_and_structured_plan_after_validation():
    r = release(40)
    p = paired()
    for broken in [
        p.model_copy(update={"left": Operand(status="X")}),
        p.model_copy(update={"right": Operand(area="Museum")}),
        p.model_copy(update={"left": Operand(status="S' OR 1=1 --")}),
        p.model_copy(update={"grain": "day;select 1"}),
        p.model_copy(update={"relation": "lt) OR TRUE"}),
        p.model_copy(update={"report": "zones"}),
    ]:
        with pytest.raises(ValueError):
            compile_comparison(broken, r)
    with pytest.raises(ValueError):
        compile_comparison(p, r.model_copy(update={"table": "unknown"}))


@pytest.mark.parametrize(
    "changes",
    [
        dict(grain="day", report="entities"),
        dict(grain="entity", report="days"),
        dict(grain="entity_day", report="parent"),
        dict(left=dict(metric="units")),
        dict(left=dict(metric="units"), relation="gt", right=dict(metric="cents")),
        dict(left=dict(metric="parent", status="S"), relation="gt", right=dict(metric="cents")),
        dict(relation="both", right=0),
        dict(relation="only", right=dict(status="S")),
        dict(relation="gt", right=True),
        dict(relation="gt", right=1.5),
        dict(relation="gt", right=10**30),
        dict(left=dict(sql="x")),
        dict(require=dict(metric="units")),
        dict(require=dict()),
    ],
)
def test_mixed_units_unavailable_axes_and_invalid_comparisons_fail_closed(changes):
    with pytest.raises((ValueError, ValidationError)):
        compile_comparison(paired(**changes), binding(40))


def test_parent_values_must_be_accounted_for_once_at_parent_grain():
    p = paired(grain="entity", left=dict(area="Sable"), right=dict(area="Thistle"), report="parent")
    sql = compile_comparison(p, binding(39))
    assert "SUM(DISTINCT" not in sql and "retainer_cents" in sql and "GROUP BY" in sql
    assert screen(sql, 39) is None
    with pytest.raises(ValueError):
        compile_comparison(p.model_copy(update={"grain": "entity_area"}), binding(39))
    with pytest.raises(ValueError):
        compile_comparison(p, binding(40))


def test_area_literals_come_from_only_the_current_scope_and_are_escaped():
    r = release(40)
    area = "O'Neal"
    custom = r.model_copy(update=dict(areas=(*r.areas, area), permitted_areas=(area, "Park")))
    p = paired(grain="day", left=dict(area=area), right=dict(area="Park"), report="groups")
    sql = compile_comparison(p, custom)
    assert "O''Neal" in sql and "'Park'" in sql and " IN (" in sql and "Forum" not in sql
    with pytest.raises(ValueError):
        compile_comparison(p, custom.model_copy(update=dict(permitted_areas=("Park",))))


def test_conditional_sums_use_the_same_common_guard_as_direct_proposals():
    b = binding(40)
    p = paired(
        grain="day",
        left=dict(metric="units", status="H", area="Forum"),
        relation="gt",
        right=dict(metric="units", status="H", area="Park"),
        report="groups",
    )
    sql = compile_comparison(p, b)
    job = dict(
        question="How many dates have more Hired minutes at Forum than Park?",
        domain=40,
        arm="native",
        skip=None,
        effort="low",
        repeat=False,
        index=0,
        id="group-control",
    )
    proposal = payload(compact(dict(answerable=True, sql=sql, missing=[])))
    result = assess(job, proposal, None, derived=True, additional_peers=True)
    assert result.kind == "sql" and result.sql == sql


def test_wide_sums_preserve_comparisons_and_output_outside_signed_bigint():
    from trial.group_controls import plans

    for d, index, source in [
        (38, 1, "e.variance_cents"),
        (40, 1, "e.duration_minutes"),
        (39, 0, "p.retainer_cents"),
    ]:
        sql = compile_comparison(plans()[d][index], binding(d))
        assert f"CAST({source} AS DECIMAL(38, 0))" in sql


def test_a_repeated_display_label_does_not_remove_a_valid_code():
    r = release(40).model_copy(update={"states": (("Checked", "T"), ("Checked", "S"))})
    sql = compile_comparison(paired(), r)
    assert "'S'" in sql and "'T'" in sql


@pytest.mark.parametrize("grain", ["day", "area", "area_day", "entity_day", "entity_area"])
def test_scoped_relationship_is_reapplied_before_every_detail_group(grain):
    b = linked(39)
    restricted = b.detail.model_copy(update={"permitted_areas": ("Thistle",)})
    limited = b.model_copy(update={"permitted_zones": ("Canal",), "detail": restricted})
    p = paired(grain=grain, left=dict(status="I"), right=dict(status="L"), report="groups")
    sql = compile_comparison(p, limited)
    assert "INNER JOIN" in sql and "'Canal'" in sql and "'Thistle'" in sql
    assert "'Delta'" not in sql and "'Spruce'" not in sql
    assert screen(sql, 39) is None


def test_all_group_proposals_conform_to_two_plans_and_independent_values():
    from trial import group_controls as controls

    checked = controls.audit()
    rows = checked["cells"]
    assert isinstance(rows, list) and checked["events"] == 1093
    assert len(rows) == 156
    assert {(c["domain"], c["seed"], c["index"]) for c in rows} == {
        (d, seed, i) for d in (38, 39, 40) for seed in range(13) for i in range(4)
    }
    assert all(c["verdict"] == "correct" and c["observed"] == [[c["expected"]]] for c in rows)
    assert sum(c["expected"] > 2**63 - 1 for c in rows) >= 2
    for d in (38, 39, 40):
        for seed in range(13):
            visible, _ = controls.population(d, seed)
            reverse = tuple(list(reversed(table)) for table in visible)
            for i in range(4):
                assert controls.group_oracle.answer(d, i, visible) == controls.group_oracle.answer(
                    d, i, reverse
                )


def test_reference_checks_duplicate_parents_and_missing_detail_explicitly():
    from trial.group_oracle import answer

    parents = [(1, "2024-09-01", 42, "Delta"), (2, "2024-09-01", 42, "Delta"), (3, "2024-09-01", -1, "Canal")]
    children = [
        (3 * k + n, k, "2024-09-01", "L", 0, 0, None, area, False)
        for k in (1, 2)
        for n, area in enumerate(["Sable", "Sable", "Thistle"])
    ]
    visible = parents, children
    assert answer(39, 0, visible) == 84
    assert answer(39, 1, visible) == 1
    assert answer(39, 3, visible) == 1
