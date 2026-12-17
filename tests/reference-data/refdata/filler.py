"""The other tables of a real ERP: configuration, texts, archives. Small, cryptic, mostly unused.

They bring the schemas of `erp` to the size the first-day screens show (132 tables, 1,947 columns),
so that discovery works among tables that do not matter, as it does on a client's system.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from decimal import Decimal

from refdata.model import Column, Table

# schema: (tables, columns) of the whole schema, core tables included.
SCHEMA_SIZE = {"purchasing": (64, 982), "logistics": (41, 603), "masterdata": (27, 362)}

_STEMS = {
    "purchasing": ["po", "pr", "rfq", "ctr", "inf", "src", "rel", "cond", "acct", "msg", "txt", "doc"],
    "logistics": ["dlv", "shp", "rcpt", "route", "carr", "pack", "hu", "stk", "bin", "trf", "insp", "ret"],
    "masterdata": ["mat", "vnd", "plnt", "uom", "curr", "tax", "addr", "cls", "char", "org", "cal", "txt"],
}
_SUFFIXES = ["hdr", "itm", "log", "cfg", "arch", "ext", "map", "tmp", "stat", "ref", "x01", "x02"]
_FIELDS = [
    ("mandt", "char(3)"),
    ("bukrs", "varchar(4)"),
    ("ekorg", "varchar(4)"),
    ("werks", "varchar(4)"),
    ("lgort", "varchar(4)"),
    ("matnr", "varchar(18)"),
    ("lifnr", "varchar(10)"),
    ("ebeln", "varchar(10)"),
    ("ebelp", "smallint"),
    ("erdat", "date"),
    ("ernam", "varchar(12)"),
    ("aedat", "date"),
    ("loekz", "char(1)"),
    ("statu", "char(1)"),
    ("waers", "char(3)"),
    ("netpr", "numeric(11,2)"),
    ("menge", "numeric(13,3)"),
    ("meins", "varchar(3)"),
    ("txt_ln", "varchar(132)"),
    ("cfg_key", "varchar(20)"),
    ("cfg_val", "varchar(40)"),
    ("seq_no", "int"),
    ("usr_crt", "varchar(12)"),
    ("ts_crt", "timestamp"),
    ("usr_chg", "varchar(12)"),
    ("ts_chg", "timestamp"),
    ("flg_01", "char(1)"),
    ("flg_02", "char(1)"),
    ("ref_doc", "varchar(10)"),
    ("ref_itm", "smallint"),
    ("cond_typ", "varchar(4)"),
    ("cond_val", "numeric(11,2)"),
    ("pct_val", "numeric(5,2)"),
    ("dsc_txt", "varchar(60)"),
    ("lang_cd", "char(2)"),
    ("cntr_cd", "char(2)"),
    ("rgn_cd", "varchar(3)"),
    ("valid_fr", "date"),
    ("valid_to", "date"),
    ("sort_key", "varchar(10)"),
    ("grp_cd", "varchar(4)"),
    ("cls_cd", "varchar(6)"),
    ("ver_no", "smallint"),
    ("obj_key", "varchar(22)"),
]


def tables(rng: random.Random, source: str, core: list[Table]) -> list[Table]:
    result = []
    taken = {t.name for t in core}
    for schema, (n_tables, n_columns) in SCHEMA_SIZE.items():
        own = [t for t in core if t.schema == schema]
        fill_tables = n_tables - len(own)
        fill_columns = n_columns - sum(len(t.columns) for t in own)
        widths = [fill_columns // fill_tables] * fill_tables
        for i in range(fill_columns - sum(widths)):
            widths[i] += 1
        rng.shuffle(widths)
        candidates = [f"{s}_{x}" for s in _STEMS[schema] for x in _SUFFIXES]
        candidates = [c for c in candidates if c not in taken]
        chosen = sorted(rng.sample(candidates, fill_tables))
        for name, width in zip(chosen, widths, strict=True):
            fields = [("rec_id", "bigint")] + rng.sample(_FIELDS, width - 1)
            columns = [Column(f, t, f != "rec_id") for f, t in fields]
            table = Table(source, schema, name, columns, ["rec_id"])
            n_rows = rng.choice([0, 0, 3, 12, 40, 90, 150, 300])
            table.rows = [_row(rng, i + 1, fields) for i in range(n_rows)]
            result.append(table)
    return result


def _row(rng: random.Random, rec_id: int, fields: list[tuple[str, str]]) -> tuple:
    values = [rec_id]
    for _, kind in fields[1:]:
        if rng.random() < 0.15:
            values.append(None)
            continue
        base = kind.split("(")[0]
        if base in ("char", "varchar"):
            size = int(kind.split("(")[1].rstrip(")"))
            text = "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ0123456789") for _ in range(min(size, rng.randint(1, 8))))
            values.append(text)
        elif base in ("int", "smallint", "bigint"):
            values.append(rng.randint(1, 9999))
        elif base == "numeric":
            precision, scale = (int(x) for x in kind.split("(")[1].rstrip(")").split(","))
            top = min(10 ** (precision - scale) - 1, 9999)
            values.append((Decimal(rng.randint(0, top * 100)) / Decimal(100)).quantize(Decimal(1).scaleb(-scale)))
        elif base == "date":
            values.append(date(2016, 1, 1) + timedelta(days=rng.randint(0, 3600)))
        else:
            values.append(datetime(2016, 1, 1) + timedelta(seconds=rng.randint(0, 3600 * 24 * 3600)))
    return tuple(values)
