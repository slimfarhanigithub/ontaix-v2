"""A small exact distinct count can rule out examples. It can never supply an example."""

from __future__ import annotations

import sqlite3
from collections import Counter
from contextlib import closing

import pytest

from ontaix_engine.models.catalog import CatalogTable
from tests.test_bounded_profiles import COLUMNS, REF, Local
from trial.draft_profiles import TrinoDraftSource

TABLE = CatalogTable(ref=REF, columns=(COLUMNS[0], COLUMNS[2], COLUMNS[8]))


@pytest.mark.parametrize("size", [0, 1, 12, 13, 63, 64, 65, 76, 77, 4097])
@pytest.mark.parametrize("reverse", [False, True])
def test_late_values_and_nulls_match_independent_counts(size: int, reverse: bool) -> None:
    data = [(i, None if i < 64 else (i - 64) % 13, str(i % 12)) for i in range(size)]
    if reverse:
        data.reverse()
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE records(lot INTEGER,dock INTEGER,label TEXT)")
        db.executemany("INSERT INTO records VALUES (?,?,?)", data)
        reader = Local(db, REF, ())
        result = reader.draft_profile(TABLE)
        assert len(reader.reads) == (2 if size else 1)
        expected = [min(64, size)]
        for index, col in enumerate(TABLE.columns):
            sample = [row[index] for row in data[:64] if row[index] is not None]
            expected.extend([len(sample), len(set(sample))])
            counts = Counter(str(r[index]) for r in data if r[index] is not None)
            found = result.column(col.name) if result else None
            if 0 < len(counts) <= 12:
                assert result and result.rows == size and found and found.column == col
                assert (found.distinct, found.filled) == (len(counts), sum(counts.values()))
                assert found.values == tuple(sorted(counts, key=lambda x: (-counts[x], x)))
            else:
                assert found is None
        assert reader.reads[0] == [tuple(expected)]


def test_a_wide_domain_avoids_all_group_reads_and_does_not_cache_the_decision() -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE records(lot INTEGER,dock INTEGER,label TEXT)")
        db.executemany("INSERT INTO records VALUES (?,?,?)", [(i, i, str(i)) for i in range(999)])
        reader = Local(db, REF, ())
        assert reader.draft_profile(TABLE) is None
        assert reader.reads == [[(64, 64, 64, 64, 64, 64, 64)]]
        db.execute("UPDATE records SET dock = NULL WHERE lot < 64")
        db.execute("UPDATE records SET dock = 1 WHERE lot >= 64")
        result = reader.draft_profile(TABLE)
        assert result and [c.column.name for c in result.columns] == ["dock"]
        assert result.columns[0].filled == 935 and result.columns[0].values == ("1",)
        assert len(reader.reads) == 3 and reader.reads[1] == [(64, 64, 64, 0, 0, 64, 64)]


class Scripted(TrinoDraftSource):
    def __init__(self, sample: list[tuple], groups: list[tuple]) -> None:
        super().__init__()
        self.answers = [sample, groups]
        self.sql: list[str] = []

    def query(self, sql: str) -> list[tuple]:
        self.sql.append(sql)
        return self.answers.pop(0)


@pytest.mark.parametrize(
    "sample",
    [
        [],
        [(0,)],
        [(1, 1, 1, 1, 1, 1, 1)] * 2,
        [(65, 1, 1, 1, 1, 1, 1)],
        [(1, 2, 1, 1, 1, 1, 1)],
        [(1, 1, 2, 1, 1, 1, 1)],
        [(1, 1, 0, 1, 1, 1, 1)],
        [(1, 0, 1, 1, 1, 1, 1)],
        [(1, 1, -1, 1, 1, 1, 1)],
        [(1, True, 1, 1, 1, 1, 1)],
        [(1, 1, 1.0, 1, 1, 1, 1)],
        [(None, 1, 1, 1, 1, 1, 1)],
    ],
)
def test_invalid_counts_cannot_trigger_group_queries(sample: list[tuple]) -> None:
    source = Scripted(sample, [])
    assert source.draft_profile(TABLE) is None
    assert len(source.sql) == 1 and "LIMIT 64" in source.sql[0]


@pytest.mark.parametrize(
    ("sample", "groups"),
    [
        ((64, 64, 64, 60, 2, 64, 64), [(0, "1", 60, 1, 60, 64)]),
        ((64, 64, 64, 60, 1, 64, 64), [(0, "1", 60, 1, 60, 63)]),
        ((64, 64, 64, 60, 1, 64, 64), [(0, "1", 59, 1, 59, 64)]),
        ((64, 64, 64, 60, 1, 64, 64), [(0, "1", 61, 1, 61, 64)]),
        ((64, 64, 64, 60, 1, 64, 64), [(1, "1", 60, 1, 60, 64)]),
        ((63, 63, 63, 60, 1, 63, 63), [(0, "1", 60, 1, 60, 64)]),
        ((63, 63, 63, 60, 1, 63, 63), [(0, "1", 59, 2, 60, 63), (0, "2", 1, 2, 60, 63)]),
        ((63, 63, 63, 60, 1, 61, 2), [(0, "1", 60, 1, 60, 63)]),
    ],
)
def test_full_groups_must_be_consistent_with_the_counted_rows(sample: tuple, groups: list[tuple]) -> None:
    reader = Scripted([sample], groups)
    assert reader.draft_profile(TABLE) is None
    assert len(reader.sql) == 2 and '"lot"' not in reader.sql[1]


def test_only_the_remaining_column_is_grouped_and_returns_the_exact_count() -> None:
    reader = Scripted([(64, 64, 64, 60, 1, 64, 64)], [(0, "2", 1, 2, 61, 65), (0, "1", 60, 2, 61, 65)])
    result = reader.draft_profile(TABLE)
    assert result and result.rows == 65 and len(result.columns) == 1
    assert result.columns[0].column == COLUMNS[2] and result.columns[0].values == ("1", "2")
    assert '"lot"' not in reader.sql[1] and '"label"' not in reader.sql[1]
    assert '"dock"' in reader.sql[1] and "LIMIT 14" in reader.sql[1]


@pytest.mark.parametrize(
    ("distinct", "frequencies", "valid"),
    [
        (1, (33, 32), False),
        (1, (64, 1), True),
        (2, (21, 22, 23), False),
        (2, (2, 33, 31), True),
        (3, (20, 4, 20, 23), False),
        (3, (20, 3, 20, 24), True),
    ],
)
def test_complete_frequencies_must_be_able_to_contain_the_counted_rows(
    distinct: int, frequencies: tuple[int, ...], valid: bool
) -> None:
    total = sum(frequencies)
    groups = [(0, str(i), n, len(frequencies), total, total) for i, n in enumerate(frequencies)]
    reader = Scripted([(64, 64, 64, 64, distinct, 64, 64)], groups)
    result = reader.draft_profile(TABLE)
    assert (result is not None) == valid
