"""The fixed system text is the only candidate change on the same release."""

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.native import prompts
from trial import placement_release
from trial import scope_release as study


def test_candidate_does_not_change_permissions_or_add_definitions() -> None:
    for name in study.FIXTURES:
        if name != "depot":
            assert study.catalogs(name) == (placement_release.catalogs(name)[1],)
            assert study.extra(name, "native") == placement_release.extra(name, "native_linked")
        for arm in study.arms(name):
            assert study.index(arm) == 0
            assert study.extra(name, arm) == study.extra(name, "native")
            if arm != "native_candidate":
                assert study.system(arm, prompts.DRAFT_QUERY) == prompts.DRAFT_QUERY
            else:
                assert study.system(arm, prompts.DRAFT_QUERY) == prompts.DRAFT_QUERY + "\n" + study.HINT
    with pytest.raises(ValueError):
        study.system("third_attempt", "x")
    assert len(study.arms("depot")) == 4
    assert "zero" in study.extra("depot", "native")
    assert not study.extra("repairs", "native")


@pytest.mark.parametrize("name", ["repairs", "inspections", "fares", "claims", "depot"])
def test_scoped_projection_and_frozen_source(name: str) -> None:
    (c,) = study.catalogs(name)
    assert c.concepts[0].table == study.ref(name)
    assert study.allowed("SELECT COUNT(*) FROM " + study.ref(name).qualified, c)
    assert not study.allowed("SELECT COUNT(*) FROM memory.ops.unknown", c)
    for seed in study.seeds(name):
        view = study.view_body(name, seed)
        if name != "depot":
            assert view == placement_release.view_body(name, seed)
        else:
            assert isinstance(sqlglot.parse_one(view, read="trino"), exp.Select)
            rows = study.records(name, seed)
            study.verify(name, seed, rows)
            with pytest.raises(ValueError):
                study.verify(name, seed, list(reversed(rows)))
    with pytest.raises(ValueError):
        study.records(name, 0)


def test_seven_sums_have_two_zero_controls_each() -> None:
    fixture = study.FIXTURES["depot"]
    for seeds in (fixture.SEEDS, fixture.BOUNDARY_SEEDS):
        for key in ("A03", "A06", "A09", "A10", "A11", "A12", "A13"):
            values = [fixture.expected(s)[key] for s in seeds]
            assert values.count(0) == 1 and min(v for v in values if v) > 0
