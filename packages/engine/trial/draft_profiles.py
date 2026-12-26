"""Aggregate example values for the native T-001 drafting run."""

from __future__ import annotations

from ontaix_engine.models.catalog import CatalogTable
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from trial.trino_source import MAX_VALUES, TrinoMetadataSource, _frequencies, _qualified, quote_identifier

# Multiple branches increased file input and slowed the ERP holdout.
# Keep the measured strategy local to these two trial catalogs.
_BOUNDED_CATALOGS = frozenset({"fin", "wms"})
_MAX_FIELDS = 8
_LIMIT = 64


class TrinoDraftSource(TrinoMetadataSource):
    def draft_profile(self, table: CatalogTable) -> TableProfile | None:
        """Read only the fields with complete examples. Do not use this for discovery."""
        if not self._frequent_values or not table.columns:
            return None
        if table.ref.source not in _BOUNDED_CATALOGS or len(table.columns) > _MAX_FIELDS:
            return self.profile(table)
        if len({c.name.casefold() for c in table.columns}) != len(table.columns):
            return None
        if len(table.columns) == 1:
            return self._groups(table)

        # A subset can prove that a field has too many values. Only a full
        # grouping can supply a value, including when the subset was all NULL.
        fields = [quote_identifier(c.name) for c in table.columns]
        counts = ["count(*)"]
        for field in fields:
            counts.extend((f"count({field})", f"count(DISTINCT {field})"))
        sample = self.query(
            f"SELECT {', '.join(counts)} FROM (SELECT {', '.join(fields)} "
            f"FROM {_qualified(table.ref)} LIMIT {_LIMIT}) sample_rows"
        )
        if len(sample) != 1 or len(sample[0]) != len(counts):
            return None
        row = sample[0]
        if any(type(n) is not int for n in row) or not 0 < row[0] <= _LIMIT:
            return None
        keep = {}
        for i, column in enumerate(table.columns):
            filled, distinct = row[2 * i + 1 : 2 * i + 3]
            if not 0 <= distinct <= filled <= row[0] or bool(distinct) != bool(filled):
                return None
            if distinct <= MAX_VALUES:
                keep[column] = (filled, distinct)
        if not keep:
            return None
        selected = CatalogTable(ref=table.ref, columns=tuple(keep))
        profile = self._groups(selected, tuple(keep.values()))
        if not profile or profile.rows < row[0]:
            return None
        # No previously counted row or value may disappear. A short sample
        # covered the entire table, so its counts must agree exactly.
        extra = profile.rows - row[0]
        if row[0] < _LIMIT and extra:
            return None
        for column, (filled, distinct) in keep.items():
            field = profile.column(column.name)
            if field is None:
                if filled and distinct + extra <= MAX_VALUES:
                    return None
                continue
            if not 0 <= field.distinct - distinct <= field.filled - filled <= extra:
                return None
        return profile

    def _groups(self, table: CatalogTable, sample: tuple[tuple[int, int], ...] = ()) -> TableProfile | None:
        name = _qualified(table.ref)
        branches = []
        for slot, column in enumerate(table.columns):
            key = quote_identifier(column.name)
            # Group typed values first. Allow one null group and a thirteenth
            # non-null group, so even a truncated set cannot look eligible.
            branches.append(
                f"SELECT {slot} AS k, CAST(val AS varchar) AS val, n, d, f, r FROM ("
                f"SELECT val, n, count(val) OVER () AS d, "
                f"sum(CASE WHEN val IS NOT NULL THEN n ELSE 0 END) OVER () AS f, "
                f"sum(n) OVER () AS r FROM ("
                f"SELECT {key} AS val, count(*) AS n FROM {name} "
                f"GROUP BY {key} LIMIT {MAX_VALUES + 2}) x"
                f") y WHERE d <= {MAX_VALUES} AND val IS NOT NULL"
            )
        rows = self.query(" UNION ALL ".join(branches))
        result = _examples(table, rows)
        if result is None:
            return None
        # The sample's distinct values must have enough occurrences in the
        # complete groups. Even the most frequent alternatives may fall short.
        for slot, (filled, distinct) in enumerate(sample):
            frequencies = sorted((r[2] for r in rows if r[0] == slot), reverse=True)
            if frequencies and sum(frequencies[:distinct]) < filled:
                return None
        return result


def _examples(table: CatalogTable, rows: list[tuple]) -> TableProfile | None:
    """Reconcile the group evidence, including the total row count across branches."""
    population: int | None = None
    counts: dict[str, tuple[int, int]] = {}
    groups: list[tuple] = []
    for row in rows:
        if len(row) != 6:
            return None
        slot, label, frequency, distinct, filled, total = row
        if (
            type(slot) is not int
            or not 0 <= slot < len(table.columns)
            or any(type(n) is not int for n in (distinct, filled, total))
            or not 0 < distinct <= MAX_VALUES
            or not distinct <= filled <= total
            or (population is not None and population != total)
        ):
            return None
        population = total
        name = table.columns[slot].name
        if counts.setdefault(name, (filled, distinct)) != (filled, distinct):
            return None
        groups.append((name, label, frequency))

    values = _frequencies(groups, counts)
    if population is None or values.keys() != counts.keys():
        return None
    return TableProfile(
        table=table.ref,
        rows=population,
        columns=tuple(
            ColumnProfile(
                column=c, filled=counts[c.name][0], distinct=counts[c.name][1], values=tuple(values[c.name])
            )
            for c in table.columns
            if c.name in values
        ),
    )
