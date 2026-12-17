"""Tables of the reference data: columns with a logical type, rows, and the DDL of each engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

Dialect = Literal["postgres", "sqlserver", "mysql", "duckdb"]


@dataclass(frozen=True)
class Column:
    name: str
    type: str  # int | bigint | smallint | numeric(p,s) | varchar(n) | char(n) | date | timestamp | text
    nullable: bool = True


@dataclass
class Table:
    source: str  # erp | fin | wms
    schema: str  # erp: masterdata | purchasing | logistics; fin: dbo; wms: wms
    name: str
    columns: list[Column]
    primary_key: list[str] = field(default_factory=list)
    rows: list[tuple] = field(default_factory=list)

    @property
    def qualified(self) -> str:
        return f"{self.schema}.{self.name}"

    @property
    def file_stem(self) -> str:
        return f"{self.schema}.{self.name}" if self.source != "wms" else self.name

    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]


def sql_type(logical: str, dialect: Dialect) -> str:
    base = logical.split("(")[0]
    args = logical[len(base) :]
    if base in ("int", "bigint", "smallint"):
        if dialect == "duckdb" and base == "int":
            return "INTEGER"
        return base.upper()
    if base == "numeric":
        return f"DECIMAL{args}" if dialect in ("mysql", "duckdb") else f"NUMERIC{args}"
    if base == "varchar":
        if dialect == "sqlserver":
            return f"NVARCHAR{args}"
        return "VARCHAR" if dialect == "duckdb" else f"VARCHAR{args}"
    if base == "char":
        if dialect == "sqlserver":
            return f"NCHAR{args}"
        return "VARCHAR" if dialect == "duckdb" else f"CHAR{args}"
    if base == "text":
        return {"postgres": "TEXT", "sqlserver": "NVARCHAR(MAX)", "mysql": "TEXT", "duckdb": "VARCHAR"}[dialect]
    if base == "date":
        return "DATE"
    if base == "timestamp":
        return {"postgres": "TIMESTAMP", "sqlserver": "DATETIME2(0)", "mysql": "DATETIME", "duckdb": "TIMESTAMP"}[
            dialect
        ]
    raise ValueError(f"unknown logical type {logical}")


def create_table_sql(table: Table, dialect: Dialect) -> str:
    quote = {"postgres": '"{}"', "sqlserver": "[{}]", "mysql": "`{}`", "duckdb": '"{}"'}[dialect]
    lines = []
    for col in table.columns:
        null = "" if col.nullable else " NOT NULL"
        lines.append(f"  {quote.format(col.name)} {sql_type(col.type, dialect)}{null}")
    if table.primary_key:
        keys = ", ".join(quote.format(k) for k in table.primary_key)
        lines.append(f"  PRIMARY KEY ({keys})")
    name = table.name if dialect == "mysql" else f"{table.schema}.{table.name}"
    return f"CREATE TABLE {name} (\n" + ",\n".join(lines) + "\n)"


def format_value(value: object) -> str:
    """One CSV field. NULL is an empty unquoted field; the data never holds an empty string."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, float):
        raise TypeError("floats are not written: use Decimal for exact values")
    text = str(value)
    if text == "":
        raise ValueError("the reference data never holds an empty string")
    if any(ch in text for ch in ',"\n\r'):
        return '"' + text.replace('"', '""') + '"'
    return text
