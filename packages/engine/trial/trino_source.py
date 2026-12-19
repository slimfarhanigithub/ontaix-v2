"""The data plane of trial T-001 for the native engine: catalog and aggregate queries through Trino.

In the product the data plane answers these requests through its query pipeline. In the trial they
go to the trial's own Trino under one user, so that every query the native engine causes appears in
the Trino query log with that user.
"""

from __future__ import annotations

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, JoinProfile, TableProfile

#: Columns with at most this many distinct values get their frequent values.
MAX_VALUES = 12
_DATE_TYPES = ("date", "timestamp")


class TrinoMetadataSource:
    def __init__(
        self,
        host: str = "localhost",
        port: int = 18081,
        user: str = "native",
        *,
        frequent_values: bool = True,
    ) -> None:
        self._host, self._port, self._user = host, port, user
        self._frequent_values = frequent_values

    def query(self, sql: str) -> list[tuple]:
        import trino.dbapi

        connection = trino.dbapi.connect(
            host=self._host, port=self._port, user=self._user, source="t001-native"
        )
        try:
            cursor = connection.cursor()
            cursor.execute(sql)
            return [tuple(row) for row in cursor.fetchall()]
        finally:
            connection.close()

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        by_source: dict[str, list[TableRef]] = {}
        for ref in refs:
            by_source.setdefault(ref.source, []).append(ref)
        result: list[CatalogTable] = []
        for source, source_refs in by_source.items():
            wanted = {(r.schema_name, r.table) for r in source_refs}
            schemas = ", ".join(sorted({f"'{r.schema_name}'" for r in source_refs}))
            rows = self.query(
                f"SELECT table_schema, table_name, column_name, data_type "
                f"FROM {source}.information_schema.columns WHERE table_schema IN ({schemas}) "
                f"ORDER BY table_schema, table_name, ordinal_position"
            )
            columns: dict[tuple[str, str], list[CatalogColumn]] = {}
            for schema, table, column, data_type in rows:
                if (schema, table) in wanted:
                    columns.setdefault((schema, table), []).append(CatalogColumn(name=column, type=data_type))
            for ref in source_refs:
                if (ref.schema_name, ref.table) in columns:
                    result.append(CatalogTable(ref=ref, columns=tuple(columns[(ref.schema_name, ref.table)])))
        return result

    def profile(self, table: CatalogTable) -> TableProfile:
        name = _qualified(table.ref)
        parts = ["count(*)"]
        for column in table.columns:
            quoted = _quote(column.name)
            parts += [f"count({quoted})", f"count(DISTINCT {quoted})"]
            if column.type.lower().startswith(_DATE_TYPES):
                parts.append(f"CAST(max({quoted}) AS varchar)")
        row = self.query(f"SELECT {', '.join(parts)} FROM {name}")[0]
        rows, position, counts = int(row[0]), 1, []
        for column in table.columns:
            filled, distinct = int(row[position]), int(row[position + 1])
            position += 2
            latest = None
            if column.type.lower().startswith(_DATE_TYPES):
                latest = row[position]
                position += 1
            counts.append((column, filled, distinct, latest))

        few = [c for c, _, distinct, _ in counts if 0 < distinct <= MAX_VALUES]
        values: dict[str, list[str]] = {}
        if self._frequent_values and few:
            union = " UNION ALL ".join(
                f"SELECT '{c.name}' AS col, CAST({_quote(c.name)} AS varchar) AS val, count(*) AS n "
                f"FROM {name} WHERE {_quote(c.name)} IS NOT NULL GROUP BY 2"
                for c in few
            )
            for col, val, _ in sorted(self.query(union), key=lambda r: (r[0], -r[2])):
                values.setdefault(col, []).append(str(val))
        return TableProfile(
            table=table.ref,
            rows=rows,
            columns=tuple(
                ColumnProfile(
                    column=column,
                    filled=filled,
                    distinct=distinct,
                    values=tuple(values.get(column.name, ())),
                    latest=latest,
                )
                for column, filled, distinct, latest in counts
            ),
        )

    def join_profile(
        self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
    ) -> JoinProfile:
        # Trino resolves typeof from the plan even for empty inputs. Group on the converted
        # key so duplicate targets cannot multiply the counts. No key value leaves Trino.
        f, t = _quote(from_column), _quote(to_column)
        row = self.query(
            f"SELECT count(*), coalesce(count_if(r.k IS NULL), 0), "
            f"count(DISTINCT CASE WHEN r.k IS NULL THEN CAST(s.{f} AS varchar) END), "
            f"typeof(arbitrary(s.{f})), typeof(arbitrary(r.typed_key)) "
            f"FROM {_qualified(from_table)} s LEFT JOIN "
            f"(SELECT CAST({t} AS varchar) AS k, arbitrary({t}) AS typed_key "
            f"FROM {_qualified(to_table)} GROUP BY 1) r "
            f"ON CAST(s.{f} AS varchar) = r.k WHERE s.{f} IS NOT NULL"
        )[0]
        return JoinProfile(
            rows=int(row[0]),
            unmatched=int(row[1]),
            missing_targets=int(row[2]),
            from_type=row[3],
            to_type=row[4],
        )

    def plan(self, sql: str) -> str | None:
        from trino.exceptions import TrinoQueryError

        try:
            self.query(f"EXPLAIN (TYPE VALIDATE) {sql}")
        except TrinoQueryError as error:
            return error.message
        return None


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _qualified(ref: TableRef) -> str:
    return ".".join(_quote(p) for p in (ref.source, ref.schema_name, ref.table))
