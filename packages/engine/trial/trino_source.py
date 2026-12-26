"""The data plane of trial T-001 for the native engine: catalog and aggregate queries through Trino.

In the product the data plane answers these requests through its query pipeline. In the trial they
go to the trial's own Trino under one user, so that every query the native engine causes appears in
the Trino query log with that user.
"""

from __future__ import annotations

import re
from collections.abc import Callable

import sqlglot
from sqlglot.errors import SqlglotError

from ontaix_engine.discovery_scope import InventoryError
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, JoinProfile, TableProfile
from ontaix_engine.native.inventory import valid_counts, valid_join_counts
from ontaix_engine.provider_json import decode_response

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
            per_schema: dict[str, set[str]] = {}
            for schema, table in wanted:
                per_schema.setdefault(schema, set()).add(table)
            # Pair schemas with their own table names. Separate IN lists would include
            # unintended combinations when two schemas have similarly named tables.
            conditions = []
            for schema, names in sorted(per_schema.items()):
                selected = ", ".join(quote_literal(t) for t in sorted(names))
                conditions.append(f"(table_schema = {quote_literal(schema)} AND table_name IN ({selected}))")
            rows = self.query(
                f"SELECT table_schema, table_name, column_name, data_type "
                f"FROM {quote_identifier(source)}.information_schema.columns WHERE {' OR '.join(conditions)} "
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
            quoted = quote_identifier(column.name)
            parts += [f"count({quoted})", f"count(DISTINCT {quoted})"]
            if column.type.lower().startswith(_DATE_TYPES):
                maximum = f"max({quoted})"
                # A repeated local hour can identify two instants. Preserve the instant in UTC.
                if column.type.lower().strip().endswith(" with time zone"):
                    maximum = f"at_timezone({maximum}, 'UTC')"
                parts.append(f"CAST({maximum} AS varchar)")
        aggregate = self.query(f"SELECT {', '.join(parts)} FROM {name}")
        if len(aggregate) != 1 or len(aggregate[0]) != len(parts):
            raise InventoryError("Incomplete profile inventory.")
        row = aggregate[0]
        rows, position, counts = row[0], 1, []
        if type(rows) is not int or rows < 0:
            raise InventoryError("Invalid counts in the profile inventory.")
        for column in table.columns:
            filled, distinct = row[position], row[position + 1]
            if not valid_counts(rows, filled, distinct):
                raise InventoryError("Invalid counts in the profile inventory.")
            position += 2
            latest = None
            if column.type.lower().startswith(_DATE_TYPES):
                latest = row[position]
                position += 1
            counts.append((column, filled, distinct, latest))

        values: dict[str, list[str]] = {}
        if self._frequent_values:
            # Counts can change between the profile and this second statement.
            # Withhold the complete group if either observed count no longer matches.
            probes = []
            eligible = {}
            for c, filled, distinct, _ in counts:
                if 0 < distinct <= MAX_VALUES and distinct <= filled <= rows:
                    eligible[c.name] = (filled, distinct)
                    identifier = quote_identifier(c.name)
                    probes.append(
                        f"SELECT {quote_literal(c.name)} AS col, val, n FROM ("
                        f"SELECT CAST({identifier} AS varchar) AS val, count(*) AS n, "
                        f"count(*) OVER () AS cardinality_seen, sum(count(*)) OVER () AS filled_seen "
                        f"FROM {name} WHERE {identifier} IS NOT NULL GROUP BY {identifier}"
                        f") v WHERE cardinality_seen = {distinct} AND filled_seen = {filled}"
                    )
            if probes:
                values = _frequencies(self.query(" UNION ALL ".join(probes)), eligible)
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
        f, t = quote_identifier(from_column), quote_identifier(to_column)
        records = self.query(
            f"SELECT count(*), coalesce(count_if(r.k IS NULL), 0), "
            f"count(DISTINCT CASE WHEN r.k IS NULL THEN CAST(s.{f} AS varchar) END), "
            f"typeof(arbitrary(s.{f})), typeof(arbitrary(r.typed_key)) "
            f"FROM {_qualified(from_table)} s LEFT JOIN "
            f"(SELECT CAST({t} AS varchar) AS k, arbitrary({t}) AS typed_key "
            f"FROM {_qualified(to_table)} GROUP BY 1) r "
            f"ON CAST(s.{f} AS varchar) = r.k WHERE s.{f} IS NOT NULL"
        )
        if (
            not isinstance(records, list)
            or len(records) != 1
            or not isinstance(records[0], tuple)
            or len(records[0]) != 5
            or not valid_join_counts(*records[0])
        ):
            raise InventoryError("Invalid join measurement.")
        rows, unmatched, missing, source_type, target_type = records[0]
        return JoinProfile(
            rows=rows,
            unmatched=unmatched,
            missing_targets=missing,
            from_type=source_type,
            to_type=target_type,
        )

    def plan(self, sql: str) -> str | None:
        error = validate_plan(self.query, sql)
        if error is not None:
            return error
        # TYPE VALIDATE accepts some correlated subqueries the optimizer cannot plan.
        # Inspect the actual plan for nested SELECTs without running the statement.
        try:
            nested = sum(t.token_type.name == "SELECT" for t in sqlglot.tokenize(sql, read="trino")) > 1
        except SqlglotError:
            raise EngineUnavailableError("The trial could not inspect the statement.") from None
        return _distributed_plan(self.query, sql) if nested else None


def _unsupported_correlation(error: Exception) -> bool:
    try:
        from trino.exceptions import TrinoUserError

        return (
            isinstance(error, TrinoUserError)
            and error.error_type == "USER_ERROR"
            and error.error_name == "NOT_SUPPORTED"
            and isinstance(error.message, str)
            and re.fullmatch(r"line [0-9]+:[0-9]+: Given correlated subquery is not supported", error.message)
            is not None
        )
    except (ImportError, AttributeError, TypeError):
        return False


def _distributed_plan(query: Callable[[str], list[tuple]], sql: str) -> str | None:
    """Require the Trino 484 output fragment. Keep diagnostics and the plan local."""
    try:
        rows = query(f"EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON) {sql}")
    except Exception as error:
        if _unsupported_correlation(error):
            return "The planner rejected the SQL statement."
    else:
        if (
            isinstance(rows, list)
            and len(rows) == 1
            and isinstance(rows[0], tuple)
            and len(rows[0]) == 1
            and isinstance(rows[0][0], str)
        ):
            try:
                payload = decode_response(rows[0][0])
            except ValueError:
                payload = None
            root = payload.get("0") if isinstance(payload, dict) else None
            if (
                isinstance(payload, dict)
                and all(
                    k.isascii() and k.isdecimal() and isinstance(fragment, dict) and fragment
                    for k, fragment in payload.items()
                )
                and isinstance(root, dict)
                and root.get("name") == "Output"
                and isinstance(root.get("id"), str)
                and root["id"].isascii()
                and root["id"].isdecimal()
                and isinstance(root.get("outputs"), list)
                and bool(root["outputs"])
                and all(
                    isinstance(field, dict)
                    and all(
                        isinstance(field.get(key), str) and field[key].strip() for key in ("name", "type")
                    )
                    for field in root["outputs"]
                )
                and isinstance(root.get("children"), list)
                and all(isinstance(child, dict) and bool(child) for child in root["children"])
            ):
                return None
    raise EngineUnavailableError("The trial could not validate the distributed plan.")


# USER_ERROR also covers denied access, time limits and cancellations. Only these
# statement errors are suitable for a new proposal against the same release.
_CORRECTABLE = frozenset(
    {
        "SYNTAX_ERROR",
        "TYPE_MISMATCH",
        "EXPRESSION_NOT_AGGREGATE",
        "FUNCTION_NOT_FOUND",
        "COLUMN_NOT_FOUND",
        "AMBIGUOUS_NAME",
    }
)


def _correctable(error: Exception) -> bool:
    try:
        from trino.exceptions import TrinoUserError

        return (
            isinstance(error, TrinoUserError)
            and error.error_type == "USER_ERROR"
            and isinstance(error.error_name, str)
            and error.error_name in _CORRECTABLE
            and isinstance(error.message, str)
            and bool(error.message.strip())
            # The driver supplies a nonempty placeholder for an absent message.
            and error.message != TrinoUserError({}).message
        )
    except (ImportError, AttributeError, TypeError):
        return False


def validate_plan(query: Callable[[str], list[tuple]], sql: str) -> str | None:
    """Trino returns exactly one boolean true for successful TYPE VALIDATE."""
    try:
        rows = query(f"EXPLAIN (TYPE VALIDATE) {sql}")
    except Exception as error:
        if _correctable(error):
            return "The planner rejected the SQL statement."
    else:
        if (
            isinstance(rows, list)
            and len(rows) == 1
            and isinstance(rows[0], tuple)
            and len(rows[0]) == 1
            and rows[0][0] is True
        ):
            return None
    # Keep driver messages, provider identifiers and connection details private.
    raise EngineUnavailableError("The trial could not validate the plan.")


def _frequencies(rows: list[tuple], eligible: dict[str, tuple[int, int]]) -> dict[str, list[str]]:
    """Withhold incomplete, changed or malformed groups even if a source returned them."""
    groups: dict[str, list[tuple[str, int]]] = {}
    for row in rows:
        if len(row) != 3 or not isinstance(row[0], str):
            return {}
        name, value, count = row
        if name in eligible:
            groups.setdefault(name, []).append((value, count))
    values = {}
    for name, entries in groups.items():
        filled, distinct = eligible[name]
        if (
            len(entries) == distinct
            and all(isinstance(v, str) and type(n) is int and n > 0 for v, n in entries)
            and len({v for v, _ in entries}) == distinct
            and sum(n for _, n in entries) == filled
        ):
            values[name] = [v for v, _ in sorted(entries, key=lambda pair: (-pair[1], pair[0]))]
    return values


def quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def quote_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _qualified(ref: TableRef) -> str:
    return ".".join(quote_identifier(p) for p in (ref.source, ref.schema_name, ref.table))
