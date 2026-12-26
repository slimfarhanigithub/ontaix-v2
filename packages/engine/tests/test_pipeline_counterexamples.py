"""Structural controls for the raw hand-built populations."""

from datetime import date

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_counterexamples
from trial.portable_fixtures import binding
from trial.related_data import validate_rows
from trial.related_fixture import project
from trial.typed_reference import is_flag


@pytest.mark.parametrize("domain", [50, 54, 51.0, "52", True])
def test_unknown_domain(domain):
    with pytest.raises(ValueError):
        pipeline_counterexamples.population(domain)


@pytest.mark.parametrize(("domain", "excluded"), [(51, "Woad"), (52, "Gasket"), (53, "Mesa")])
def test_raw_snapshot(domain, excluded):
    parents, details = pipeline_counterexamples.population(domain)
    source = binding(domain)
    event = source.detail if isinstance(source, RelatedRelease) else source
    assert 0 < len(details) <= 80
    assert len({row[0] for row in details}) == len(details)
    assert {row[7] for row in details} == {*event.permitted_areas, excluded}
    for identifier, key, day, status, units, cents, note, _, flag in details:
        assert all(type(value) is int for value in (identifier, key, units, cents))
        assert date.fromisoformat(day).isoformat() == day
        assert status in dict(event.states).values()
        assert flag is is_flag(note, event.definition)
    visible = [row for row in details if row[7] in event.permitted_areas]
    assert len({row[1:] for row in visible}) < len(visible)
    assert {row[8] for row in visible} == {True, False}
    assert {"2024-02-29", "2024-03-01"} <= {row[2] for row in visible}
    if domain != 52:
        assert parents == []
    other_parents, other_details = pipeline_counterexamples.population(domain)
    assert (parents, details) == (other_parents, other_details)
    assert parents is not other_parents and details is not other_details


def test_work_order_restrictions_and_empty_orders():
    source = binding(52)
    assert isinstance(source, RelatedRelease)
    parents, details = pipeline_counterexamples.population(52)
    ids = {row[0] for row in parents}
    assert 0 < len(ids) == len(parents) <= 80
    assert {row[3] for row in parents} == {*source.permitted_zones, "Foothills"}
    assert all(row[1] in ids for row in details)
    orders, operations = project(source, parents, details)
    validate_rows(source, orders, operations)
    allowed = {row[0] for row in orders}
    workshops = source.detail.permitted_areas
    assert any(row[1] not in allowed and row[7] in workshops for row in details)
    assert any(row[1] in allowed and row[7] not in workshops for row in details)
    assert operations == sorted(r for r in details if r[1] in allowed and r[7] in workshops)
    raw_keys = {row[1] for row in details}
    active = {row[1] for row in operations}
    assert allowed - raw_keys
    assert (allowed & raw_keys) - active
    empty_regions = {row[3] for row in orders if row[0] not in active}
    assert empty_regions < set(source.permitted_zones)
