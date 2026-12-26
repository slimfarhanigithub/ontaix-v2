"""Rebuild synthetic T-001 checks from source rows without reading engine output or connecting to a source."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

from refdata import config, contracts, erp, fin, reference_model, wms, writer
from refdata.model import Column, Table

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "docs/trials/T-001/native-repeat/object-checks.json"
REBUILT = "6084e53a925ddedb26a6a3d85535bc40b446a315d897bcf4cc8463e09e1cae0e"
DECODED = "9a38981d6f4faeb2f43d8b906f869bbe03ead2255264a71eeeeb23fc6e4f6516"
VOLUME = "65b02ca7cfd52fda7e090f3ceddd421ae30b9622f83d43778e9a43a71438c9d8"


def index(tables: list[Table]) -> dict[str, Table]:
    inventory = {f"{t.source}.{t.qualified}": t for t in tables}
    if len(inventory) != len(tables):
        raise ValueError("Duplicate scoped table.")
    return inventory


def dates(table: Table, cutoff: datetime) -> dict:
    """Compare excluding future column maxima with excluding future entries before aggregation."""
    selections: dict[str, tuple[datetime, str]] = {}
    mixed = []
    for i, c in enumerate(table.columns):
        if c.type not in ("date", "timestamp"):
            continue
        moments = [datetime.fromisoformat(str(row[i])) for row in table.rows if row[i] is not None]
        if not moments:
            continue
        greatest = max(moments)
        eligible = max((x for x in moments if x <= cutoff), default=None)
        if eligible and greatest > cutoff:
            mixed.append(c.name)
        for k, m in (("latest", greatest), ("past", eligible)):
            if m and m <= cutoff and (k not in selections or m > selections[k][0]):
                selections[k] = (m, c.name)
    result = {"latest": None, "past": None, "mixed": mixed}
    for k, (time, name) in selections.items():
        result[k] = [name, str(time)]
    return result


def columns(table: Table, bound: set[str]) -> dict:
    if not bound <= set(table.column_names()):
        raise ValueError("Unknown bound column.")
    result = {}
    for i, c in enumerate(table.columns):
        filled = [r[i] for r in table.rows if r[i] is not None]
        result[c.name] = dict(
            filled=len(filled),
            distinct=len(set(filled)),
            type=c.type,
            key=table.primary_key == [c.name],
            bound=c.name in bound,
        )
    return result


def link(left: Table, col: str, right: Table, key: str) -> dict:
    """Independent membership check with textual equality. No row multiplication."""
    i, j = left.column_names().index(col), right.column_names().index(key)
    counts = Counter(str(r[i]) for r in left.rows if r[i] is not None)
    lookup = {str(r[j]) for r in right.rows if r[j] is not None}
    return dict(
        rows=sum(counts.values()),
        matched=sum(n for x, n in counts.items() if x in lookup),
        missing_targets=len(counts.keys() - lookup),
        types=[left.columns[i].type, right.columns[j].type],
    )


def _view(files: list[Table]) -> list[Table]:
    (contract,) = (t for t in files if t.name == "supplier_contracts")
    monthly = [t for t in files if t.name.startswith("price_list_")]
    if len(monthly) + 1 != len(files) or not monthly or any(t.columns != monthly[0].columns for t in monthly):
        raise ValueError("Unexpected contracts files.")
    # Mirror trial/trino/declare_contracts.sql. The staging object and view share records.
    rows = [r for t in monthly for r in t.rows]
    return [
        Table("contracts", "files", contract.name, contract.columns, contract.primary_key, contract.rows),
        Table("contracts", "files", "price_lists", monthly[0].columns, ["vendor_id", "mat_no", "valid_month"], rows),
        Table(
            "contracts", "files", "price_lists_raw", [Column(c.name, "varchar") for c in monthly[0].columns], rows=rows
        ),
    ]


def _path(source: str, name: str) -> str:
    if source == "contracts":
        return "contracts.files." + ("price_lists" if name == "price_list" else name)
    return ("wms.wms." if source == "wms" else source + ".") + name


def _endpoint(value: str) -> tuple[str, str]:
    schema, table, column = value.split(".")
    if schema in ("wms", "contracts"):
        return _path(schema, table), column
    return _path("fin" if schema == "dbo" else "erp", f"{schema}.{table}"), column


def _context(items: dict[str, Table]) -> dict:
    def values(path: str, *fields: str):
        table = items[path]
        indexes = [table.column_names().index(x) for x in fields]
        for r in table.rows:
            yield tuple(r[i] for i in indexes)

    vendors = list(values("erp.masterdata.vendor", "act_flg", "blk_flg", "cert_exp_dt"))
    orders = dict(values("erp.purchasing.po_header", "po_id", "promised_date"))
    delivery = list(values("erp.logistics.inbound_delivery", "status", "shipped_ts", "received_date"))
    quantities = [x for (x,) in values("wms.wms.wareneingang_position", "menge_geliefert")]
    notes = [x for (x,) in values("wms.wms.wareneingang", "lieferschein_nr")]
    return dict(
        null_block_flag=sum(b is None for _, b, _ in vendors),
        active_without_expiry=sum(a == "Y" and e is None for a, _, e in vendors),
        confirmation_null_disagreement=sum(
            (v is None) != (orders[k] is None)
            for k, v in values("erp.purchasing.po_confirmation", "po_id", "conf_dlv_dt")
        ),
        missing_ship_by_state=dict(Counter(state for state, ship, _ in delivery if ship is None)),
        missing_receipt_by_state=dict(Counter(state for state, _, rec in delivery if rec is None)),
        arrived_incomplete=sum(state == "AR" and (ship is None or rec is None) for state, ship, rec in delivery),
        missing_quantities=quantities.count(None),
        zero_quantities=quantities.count(0),
        missing_notes=notes.count(None),
        blank_notes=sum(x is not None and not x.strip() for x in notes),
    )


def fingerprints(folder: Path, manifest: dict) -> tuple[str, str]:
    """Record both the file fingerprint and the same inventory with decoded Parquet contents."""
    raw = writer.data_digest(folder, manifest)
    entries = []
    parquet = 0
    for entry in manifest["tables"]:
        path = folder / entry["file"]
        if writer.sha256(path) != entry["sha256"]:
            raise ValueError("File differs from manifest.")
        if path.suffix == ".parquet":
            parquet += 1
            if entry["file"] != "contracts/supplier_contracts.parquet":
                raise ValueError("Unexpected Parquet source.")
            t = pq.read_table(path)
            schema = [(field.name, str(field.type), field.nullable) for field in t.schema]
            values = json.dumps(dict(schema=schema, rows=t.to_pylist()), default=str, sort_keys=True)
            entry = dict(entry, sha256=hashlib.sha256(values.encode()).hexdigest())
        entries.append(entry)
    if parquet != 1 or len(entries) != 168:
        raise ValueError("Incomplete source inventory.")
    return raw, writer.data_digest(folder, {"tables": entries})


def verify(rebuilt: str, decoded: str) -> None:
    if rebuilt != REBUILT or decoded != DECODED:
        raise ValueError("Reference data changed.")


def rebuild() -> dict:
    seed = config.DEFAULT_SEED
    world = erp.build(seed)
    db = world.tables + fin.build(seed, world) + wms.build(seed, world)
    files = contracts.build(seed, world)
    with TemporaryDirectory(prefix="ontaix-synthetic-") as directory:
        folder = Path(directory)
        manifest = writer.write_all(folder, db + files)
        digest, decoded = fingerprints(folder, manifest)
    verify(digest, decoded)
    items = index(db + _view(files))
    named = {
        _path(c["source"], c["table"]): set(c["properties"].values()) | set(c["key"]) for c in reference_model.CONCEPTS
    }
    if not named.keys() <= items.keys() or len(items) != 147:
        raise ValueError("Unexpected discovery inventory.")
    objects = {}
    for path, t in sorted(items.items()):
        role = "other"
        if path in named:
            role = "named"
        elif t.source == "erp" and t.primary_key == ["rec_id"]:
            # Only refdata/filler.py uses this key in the pinned generator.
            role = "filler"
        elif path == "contracts.files.price_lists_raw":
            role = "staging"
        objects[path] = dict(role=role, rows=len(t.rows), **dates(t, config.CUTOFF))
        if path in named:
            objects[path]["columns"] = columns(t, named[path])
    checks = [(r[-2], r[-1]) for r in reference_model.RELATIONSHIPS]
    checks.append(("logistics.goods_receipt.po_ref", "purchasing.po_header.po_id"))
    joins = []
    for src, dst in checks:
        left, col = _endpoint(src)
        right, key = _endpoint(dst)
        joins.append(dict(source=left, column=col, target=right, key=key, **link(items[left], col, items[right], key)))
    ddl = ROOT / "packages/engine/trial/trino/declare_contracts.sql"
    return dict(
        seed=seed,
        volume_sha256=VOLUME,
        regenerated_sha256=digest,
        decoded_sha256=decoded,
        as_of=str(config.CUTOFF),
        files_sha256=hashlib.sha256(ddl.read_text(encoding="utf-8").encode()).hexdigest(),
        objects=objects,
        links=joins,
        controls=_context(items),
    )


if __name__ == "__main__":
    computed = json.dumps(rebuild(), indent=2, sort_keys=True) + "\n"
    if REPORT.read_text(encoding="utf-8") != computed:
        raise SystemExit("Discovery measurements differ.")
    print("All discovery measurements match.")
