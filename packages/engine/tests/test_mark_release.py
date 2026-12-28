"""Verify the text boundary and line rules before evaluating any draft."""

from datetime import date

import pytest
import sqlglot
from sqlglot import exp

from trial import mark_holdout as fixture
from trial import mark_release as study


@pytest.mark.parametrize(
    "value, expected",
    [
        (None, (True, False, False, False)),
        ("", (True, False, False, False)),
        ("_ _ ", (True, False, False, False)),
        ("_\n", (False, False, False, False)),
        (" _\t", (False, False, False, False)),
        ("AB123", (False, True, True, False)),
        ("AB123\n", (False, False, True, False)),
        ("AB123\r\n", (False, False, False, False)),
        ("HOLD\nAB123", (False, False, True, True)),
        ("a\nHOLD\nb\nCD809\nc", (False, False, True, True)),
        ("HOLD\r\n", (False, False, False, False)),
        ("AO١٢٣", (False, False, False, False)),
        ("ßT987", (False, False, False, False)),
        ("AB123\u2028HOLD", (False, False, False, False)),
    ],
)
def test_whole_value_and_complete_line_are_distinct(value: str | None, expected: tuple[bool, ...]) -> None:
    assert study.facts((1, "West", date(2026, 1, 1), value, 1)) == expected


def test_all_treatments_change_only_the_documented_inputs() -> None:
    base, bound = study.catalogs()
    assert len(base.properties) == 5 and len(bound.properties) == 9
    assert bound.properties[:5] == base.properties
    assert len(set(study.ARMS)) == 12
    assert study.HINT.count(r"\z") == 1
    for i, arm in enumerate(study.ARMS):
        assert study.release_index(arm) == int(i >= 6)
        assert study.instruction(arm) == (" " + study.HINT if (i // 3) % 2 else "")
        assert study.gaps(arm) == fixture.GAPS
    for prop in bound.properties[5:]:
        assert prop.description
        sql = f"SELECT COUNT_IF(m.{prop.column}) FROM memory.ops.marks m"
        assert not study.allowed(sql, base)
        assert study.allowed(sql, bound)
    for release in (base, bound):
        assert study.allowed("SELECT SUM(pieces) FROM memory.ops.marks", release)
        assert not study.allowed("SELECT COUNT(*) FROM marks", release)
        assert not study.allowed("SELECT COUNT(*) FROM memory.ops.other", release)
    with pytest.raises(ValueError):
        study.instruction("unknown")
    with pytest.raises(ValueError):
        study.view_body(42)


@pytest.mark.parametrize("seed", fixture.SEEDS + fixture.BOUNDARY_SEEDS)
def test_verified_view_preserves_every_original_value_and_boolean(seed: int) -> None:
    view = sqlglot.parse_one(study.view_body(seed), read="trino")
    assert isinstance(view, exp.Select) and not list(view.find_all(exp.Table))
    (values,) = view.find_all(exp.Values)
    rows = fixture.rows(seed)
    assert len(values.expressions) == len(rows)
    expected = [(*r, *study.facts(r)) for r in rows]
    study.verify(seed, expected)
    for index in range(5, 9):
        cell = list(expected[0])
        value = cell[index]
        assert type(value) is bool
        for replacement in (int(value), not value):
            cell[index] = replacement
            with pytest.raises(ValueError):
                study.verify(seed, [tuple(cell), *expected[1:]])
    with pytest.raises(ValueError):
        study.verify(seed, expected[1:])


def test_calendar_extension_separates_year_and_both_endpoints() -> None:
    records = study.population(study.CALENDAR)
    original = fixture.rows(fixture.SEEDS[0])
    assert records[: len(original)] == original
    extra = records[len(original) :]
    assert len(extra) == 3 * 8 * 5 and len({row[0] for row in records}) == len(records)
    assert {row[2].year for row in extra} == {2024, 2025, 2026}
    july = [row for row in extra if row[2].month == 7 and study.facts(row)[0]]
    assert len(july) == 6 and sum(row[2].year == 2025 for row in july) == 2
    assert len([r for r in extra if r[2] == date(2025, 7, 31) and study.facts(r)[0]]) == 1
    assert len([r for r in extra if r[2] == date(2025, 10, 1) and study.facts(r)[1]]) == 1
    expected = [(*r, *study.facts(r)) for r in records]
    study.verify(study.CALENDAR, expected)
    sql = study.view_body(study.CALENDAR)
    values = sqlglot.parse_one(sql, read="trino").find(exp.Values)
    assert values is not None and len(values.expressions) == len(records)
