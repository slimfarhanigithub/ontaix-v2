"""Writes the generated tables as files: CSV for the databases and the price lists, Parquet for the
contracts, the DDL of each engine, and a manifest with the SHA-256 of every file."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from refdata.model import Table, create_table_sql, format_value

ENGINE_DIALECT = {"erp": "postgres", "fin": "sqlserver", "wms": "mysql"}


def table_path(root: Path, table: Table) -> Path:
    if table.source == "contracts":
        if table.name == "supplier_contracts":
            return root / "contracts" / "supplier_contracts.parquet"
        return root / "contracts" / "price_lists" / f"{table.name}.csv"
    return root / table.source / f"{table.file_stem}.csv"


def write_all(root: Path, tables: list[Table]) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    entries = []
    for table in tables:
        path = table_path(root, table)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".parquet":
            _write_parquet(path, table)
        else:
            _write_csv(path, table)
        entries.append(
            {
                "source": table.source,
                "schema": table.schema,
                "table": table.name,
                "file": path.relative_to(root).as_posix(),
                "rows": len(table.rows),
                "columns": [{"name": c.name, "type": c.type, "nullable": c.nullable} for c in table.columns],
                "primary_key": table.primary_key,
                "sha256": sha256(path),
            }
        )
    for source, dialect in ENGINE_DIALECT.items():
        ddl = [create_table_sql(t, dialect) + ";" for t in tables if t.source == source]
        path = root / "ddl" / f"{source}.sql"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(("\n\n".join(ddl) + "\n").encode("utf-8"))
    manifest = {"tables": entries}
    return manifest


def data_digest(root: Path, tables_manifest: dict) -> str:
    digest = hashlib.sha256()
    for entry in sorted(tables_manifest["tables"], key=lambda e: e["file"]):
        digest.update(f"{entry['file']}:{entry['sha256']}\n".encode())
    for ddl in sorted((root / "ddl").glob("*.sql")):
        digest.update(f"ddl/{ddl.name}:{sha256(ddl)}\n".encode())
    return digest.hexdigest()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _write_csv(path: Path, table: Table) -> None:
    with path.open("wb") as handle:
        handle.write((",".join(table.column_names()) + "\n").encode("utf-8"))
        buffer = []
        for row in table.rows:
            buffer.append(",".join(format_value(v) for v in row))
            if len(buffer) >= 20000:
                handle.write(("\n".join(buffer) + "\n").encode("utf-8"))
                buffer = []
        if buffer:
            handle.write(("\n".join(buffer) + "\n").encode("utf-8"))


def _arrow_type(logical: str) -> pa.DataType:
    base = logical.split("(")[0]
    if base in ("int", "smallint"):
        return pa.int32()
    if base == "bigint":
        return pa.int64()
    if base == "numeric":
        p, s = (int(x) for x in logical.split("(")[1].rstrip(")").split(","))
        return pa.decimal128(p, s)
    if base == "date":
        return pa.date32()
    if base == "timestamp":
        return pa.timestamp("s")
    return pa.string()


def _write_parquet(path: Path, table: Table) -> None:
    columns = list(zip(*table.rows, strict=True)) if table.rows else [[] for _ in table.columns]
    arrays = [
        pa.array(list(values), type=_arrow_type(c.type)) for c, values in zip(table.columns, columns, strict=True)
    ]
    schema = pa.schema([pa.field(c.name, _arrow_type(c.type), c.nullable) for c in table.columns])
    pq.write_table(pa.Table.from_arrays(arrays, schema=schema), path, compression="zstd")
