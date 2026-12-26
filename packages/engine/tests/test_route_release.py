"""Check the frozen transit prompts, scope and materialized fare populations."""

import hashlib

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.native import prompts
from trial import mark_release, route_holdout, route_release


def test_candidate_changes_only_the_native_scalar_instruction() -> None:
    original = prompts.DRAFT_QUERY
    assert hashlib.sha256(original.encode()).hexdigest().startswith("df7d096ab26b536e")
    assert route_release.system("native", original) == original
    assert route_release.system("native_candidate", original) == original + "\n" + mark_release.HINT
    with pytest.raises(ValueError):
        route_release.system("unknown", original)


def test_one_fare_scope_and_two_state_codes() -> None:
    release = route_release.catalog()
    assert len(release.properties) == 6
    assert release.properties[-1].states == (("Paid", "P"), ("Voided", "V"))
    assert route_release.allowed("SELECT COUNT(*) FROM memory.ops.fares", release)
    for sql in (
        "SELECT COUNT(*) FROM fares",
        "SELECT COUNT(*) FROM memory.ops.marks",
        "SELECT SUM(note) FROM memory.ops.other",
        "SELECT COUNT(driver) FROM memory.ops.fares",
    ):
        assert not route_release.allowed(sql, release)
    with pytest.raises(ValueError):
        route_release.view_body(42)


@pytest.mark.parametrize("seed", route_holdout.SEEDS + route_holdout.BOUNDARY_SEEDS)
def test_projection_and_source_rows_agree(seed: int) -> None:
    view = sqlglot.parse_one(route_release.view_body(seed), read="trino")
    assert isinstance(view, exp.Select) and not list(view.find_all(exp.Table))
    (values,) = view.find_all(exp.Values)
    rows = route_holdout.rows(seed)
    assert len(values.expressions) == len(rows)
    route_release.verify(seed, list(rows))
    altered: list[object] = list(rows[0])
    altered[4] = float(rows[0][4])
    with pytest.raises(ValueError):
        route_release.verify(seed, [tuple(altered), *rows[1:]])
    with pytest.raises(ValueError):
        route_release.verify(seed, rows[1:])


def test_hand_counted_diagnostic_is_separate_and_catches_deep_line_matches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fares = list(route_release.DIAGNOSTIC)
    assert len(fares) == 16
    assert {q for q in route_holdout.QUESTIONS if q not in route_holdout.GAPS} == set(
        route_release.diagnostic_expected()
    )
    assert all(r[3] != "" for r in fares if r[5] == "P")
    assert any(r[5] == "P" and r[3] is None for r in fares)
    monkeypatch.setattr(route_holdout, "rows", lambda _: fares)
    assert route_holdout.expected(0) == route_release.diagnostic_expected()
    assert route_holdout.expected(0)["A09"] == 4
    del fares[:2]
    assert route_holdout.expected(0)["A09"] == 2
