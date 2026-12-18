"""The truth file: every figure computed with DuckDB from the files the generator wrote."""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import duckdb

from refdata import config, knowledge, product_spec, reference_model, scripts
from refdata.model import sql_type

SCHEMA_VERSION = "1.0"
_MONTHS_TO = "2026-11"


def connect(root: Path, manifest: dict) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    schemas = {"masterdata", "purchasing", "logistics", "dbo", "wms", "contracts"}
    for s in sorted(schemas):
        con.execute(f"CREATE SCHEMA {s}")
    price_lists = None
    for entry in manifest["tables"]:
        path = (root / entry["file"]).as_posix()
        schema = {"erp": entry["schema"], "fin": "dbo", "wms": "wms", "contracts": "contracts"}[entry["source"]]
        if entry["file"].endswith(".parquet"):
            con.execute(f"CREATE VIEW {schema}.{entry['table']} AS SELECT * FROM read_parquet('{path}')")
            continue
        columns = ", ".join(f"'{c['name']}': '{sql_type(c['type'], 'duckdb')}'" for c in entry["columns"])
        reader = (
            f"read_csv('{{path}}', header=true, auto_detect=false, columns={{{{{columns}}}}}, "
            f"nullstr='', quote='\"', escape='\"', delim=',')"
        )
        if entry["table"].startswith("price_list_"):
            price_lists = (reader, str(root / "contracts" / "price_lists" / "*.csv").replace("\\", "/"))
            continue
        con.execute(f"CREATE VIEW {schema}.{entry['table']} AS SELECT * FROM {reader.format(path=path)}")
    if price_lists:
        reader, pattern = price_lists
        con.execute(f"CREATE VIEW contracts.price_list AS SELECT * FROM {reader.format(path=pattern)}")
    return con


def build(root: Path, manifest: dict, seed: int, data_sha256: str) -> dict:
    con = connect(root, manifest)
    truth = {
        "schema_version": SCHEMA_VERSION,
        "generator": {
            "version": config.GENERATOR_VERSION,
            "seed": seed,
            "as_of": config.CUTOFF.isoformat(sep=" "),
            "first_day": config.FIRST_DAY.isoformat(),
            "data_sha256": data_sha256,
        },
        "data_sources": _data_sources(con, manifest),
        "reference_model": _reference_model(con, manifest),
        "defects": _defects(con),
        "rules": [_rule(con, r) for r in reference_model.RULES],
        "metrics": [_metric(con, m) for m in reference_model.METRICS],
        "states": _states(con),
        "state_changes": scripts.state_changes(con),
        "processes": _processes(con),
        "patterns": _patterns(con),
        "noise": _noise(con),
        "query_history": scripts.query_history(con),
        "row_level_security": _row_level_security(con),
        "restricted_properties": product_spec.RESTRICTED_PROPERTIES,
        "records": _records(con),
        "gaps": _gaps(con, manifest),
        "schema_changes": scripts.schema_changes(),
        "workspaces": product_spec.WORKSPACES,
        "items": product_spec.ITEMS,
        "connections": product_spec.CONNECTIONS,
        "groups": product_spec.GROUPS,
        "apps": product_spec.APPS,
        "planned": product_spec.PLANNED,
    }
    truth["knowledge"] = knowledge.expected(con, truth, manifest)
    con.close()
    return truth


def scalar(con, sql: str):
    return con.execute(sql).fetchone()[0]


def rows(con, sql: str) -> list[tuple]:
    return con.execute(sql).fetchall()


def dec(value, places: int) -> str:
    q = Decimal(1).scaleb(-places)
    return str(Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP))


def ratio(num, den, places: int, scale: int = 100) -> str | None:
    if not den:
        return None
    return dec(Decimal(str(num)) * scale / Decimal(str(den)), places)


def _data_sources(con, manifest: dict) -> list[dict]:
    result = []
    engines = {"erp": "PostgreSQL 16", "fin": "SQL Server 2022", "wms": "MySQL 8", "contracts": "Parquet and CSV files"}
    for source in ("erp", "fin", "wms", "contracts"):
        entries = [e for e in manifest["tables"] if e["source"] == source]
        result.append(
            {
                "name": source,
                "engine": engines[source],
                "tables": len(entries) if source != "contracts" else 2,
                "files": len(entries) if source == "contracts" else None,
                "columns": sum(len(e["columns"]) for e in entries) if source != "contracts" else None,
                "rows": sum(e["rows"] for e in entries),
                "by_table": {
                    f"{e['schema']}.{e['table']}" if source == "erp" else e["table"]: e["rows"] for e in entries
                },
            }
        )
    erp_schemas = {}
    for e in manifest["tables"]:
        if e["source"] == "erp":
            s = erp_schemas.setdefault(e["schema"], {"tables": 0, "columns": 0})
            s["tables"] += 1
            s["columns"] += len(e["columns"])
    result[0]["schemas"] = erp_schemas
    result.append(
        {
            "name": "tpch",
            "engine": "PostgreSQL 16",
            "scale_factor": 1,
            "rows": {
                "region": 5,
                "nation": 25,
                "supplier": 10000,
                "customer": 150000,
                "part": 200000,
                "partsupp": 800000,
                "orders": 1500000,
                "lineitem": "6001215 (dbgen, scale factor 1)",
            },
            "generator": "DuckDB tpch extension (dbgen)",
        }
    )
    company = sum(r["rows"] for r in result[:4])
    result.append({"name": "company_total", "rows": company})
    return result


def _table_ref(concept: dict) -> str:
    if concept["source"] in ("wms", "contracts"):
        return f"{concept['source']}.{concept['table']}"
    return concept["table"]


def _reference_model(con, manifest: dict) -> dict:
    types = {}
    for e in manifest["tables"]:
        schema = {"erp": e["schema"], "fin": "dbo", "wms": "wms", "contracts": "contracts"}[e["source"]]
        name = "price_list" if e["table"].startswith("price_list_") else e["table"]
        for c in e["columns"]:
            types[f"{schema}.{name}.{c['name']}"] = c["type"]
    concepts = []
    for c in reference_model.CONCEPTS:
        ref = _table_ref(c)
        n = scalar(con, f"SELECT count(*) FROM {ref}")
        keys = ", ".join(c["key"])
        distinct = scalar(con, f"SELECT count(*) FROM (SELECT DISTINCT {keys} FROM {ref})")
        props = []
        for prop, col in c["properties"].items():
            filled = scalar(con, f"SELECT count({col}) FROM {ref}")
            props.append(
                {
                    "property": prop,
                    "column": col,
                    "type": types[f"{ref}.{col}"],
                    "filled": filled,
                    "fill_rate": ratio(filled, n, 1),
                }
            )
        concepts.append(
            {
                **{k: v for k, v in c.items() if k != "properties"},
                "rows": n,
                "key_unique": distinct == n,
                "properties": props,
            }
        )
    rels = []
    for name, onto, src, dst, left, right in reference_model.RELATIONSHIPS:
        lt, lc = left.rsplit(".", 1)
        rt, rc = right.rsplit(".", 1)
        total = scalar(con, f"SELECT count(*) FROM {lt} WHERE {lc} IS NOT NULL")
        unmatched = scalar(
            con,
            f"""SELECT count(*) FROM {lt} l WHERE l.{lc} IS NOT NULL AND NOT EXISTS
                                    (SELECT 1 FROM {rt} r WHERE CAST(r.{rc} AS VARCHAR) = CAST(l.{lc} AS VARCHAR))""",
        )
        rels.append(
            {
                "relationship": name,
                "ontology": onto,
                "from": src,
                "to": dst,
                "column": left,
                "refers_to": right,
                "column_type": types[left],
                "refers_to_type": types[right],
                "types_differ": sql_type(types[left], "duckdb") != sql_type(types[right], "duckdb"),
                "rows": total,
                "unmatched": unmatched,
                "unmatched_rate": ratio(unmatched, total, 1),
            }
        )
    return {
        "ontologies": reference_model.ONTOLOGIES,
        "concepts": concepts,
        "relationships": rels,
        "reuse": reference_model.REUSE,
        "gap_concepts": reference_model.GAP_CONCEPTS,
    }


def _defects(con) -> dict:
    orders = scalar(con, "SELECT count(*) FROM purchasing.po_header")
    missing = scalar(con, "SELECT count(*) FROM purchasing.po_header WHERE promised_date IS NULL")
    dup_groups = rows(
        con,
        """SELECT vat_no, list(vendor_id ORDER BY vendor_id), list(vnd_nm ORDER BY vendor_id)
                              FROM masterdata.vendor GROUP BY vat_no HAVING count(*) > 1 ORDER BY vat_no""",
    )
    orphans = scalar(
        con,
        """SELECT count(*) FROM dbo.invoice_line l
                             WHERE NOT EXISTS (SELECT 1 FROM dbo.invoice i WHERE i.invoice_id = l.invoice_id)""",
    )
    orphan_invoices = scalar(
        con,
        """SELECT count(DISTINCT invoice_id) FROM dbo.invoice_line l
                             WHERE NOT EXISTS (SELECT 1 FROM dbo.invoice i WHERE i.invoice_id = l.invoice_id)""",
    )
    stale = scalar(con, "SELECT max(chg_ts) FROM masterdata.mat_price_hist")
    fresh = {
        "purchasing.po_header": scalar(con, "SELECT max(chg_ts) FROM purchasing.po_header"),
        "masterdata.vendor": scalar(con, "SELECT max(chg_ts) FROM masterdata.vendor"),
    }
    dup_keys = rows(
        con,
        """SELECT we_nr, count(*) FROM wms.wareneingang GROUP BY we_nr HAVING count(*) > 1
                            ORDER BY we_nr""",
    )
    gr_rows = scalar(con, "SELECT count(*) FROM logistics.goods_receipt")
    gr_match = scalar(
        con,
        """SELECT count(*) FROM logistics.goods_receipt g
                              JOIN purchasing.po_header o ON CAST(o.po_id AS VARCHAR) = g.po_ref""",
    )
    return {
        "missing_promised_dates": {
            "table": "purchasing.po_header",
            "column": "promised_date",
            "rows": orders,
            "missing": missing,
            "missing_rate": ratio(missing, orders, 1),
            "filled_rate": ratio(orders - missing, orders, 1),
        },
        "duplicate_suppliers": {
            "table": "masterdata.vendor",
            "detected_by": "same vat_no, different vnd_nm",
            "groups": len(dup_groups),
            "rows_in_groups": sum(len(g[1]) for g in dup_groups),
            "extra_rows": sum(len(g[1]) - 1 for g in dup_groups),
            "list": [{"vat_no": g[0], "vendor_ids": g[1], "names": g[2]} for g in dup_groups],
        },
        "orphan_invoice_lines": {
            "table": "dbo.invoice_line",
            "refers_to": "dbo.invoice.invoice_id",
            "orphan_lines": orphans,
            "missing_invoices": orphan_invoices,
        },
        "stale_table": {
            "table": "masterdata.mat_price_hist",
            "column": "chg_ts",
            "last_change": stale.isoformat(sep=" "),
            "days_before_as_of": (config.CUTOFF - stale).days,
            "compare": {k: v.isoformat(sep=" ") for k, v in fresh.items()},
        },
        "non_unique_key": {
            "table": "wms.wareneingang",
            "column": "we_nr",
            "duplicated_values": len(dup_keys),
            "rows_with_duplicated_values": sum(n for _, n in dup_keys),
            "values": [v for v, _ in dup_keys],
        },
        "mismatched_join_types": {
            "join": "logistics.goods_receipt.po_ref = purchasing.po_header.po_id",
            "left_type": "varchar(10)",
            "right_type": "bigint",
            "rows": gr_rows,
            "matching_after_cast": gr_match,
        },
    }


def _aggregate(results: list[tuple], key_index: int | None) -> dict:
    out: dict = {}
    for r in results:
        k = "all" if key_index is None else r[key_index]
        if k is None:
            continue
        bucket = out.setdefault(k, {"evaluated": 0, "matches": 0, "no_match": 0, "not_evaluated": 0})
        outcome = r[3]
        if outcome == "not_evaluated":
            bucket["not_evaluated"] += 1
        else:
            bucket["evaluated"] += 1
            bucket["matches" if outcome == "match" else "no_match"] += 1
    return dict(sorted(out.items()))


def _rule(con, rule: dict) -> dict:
    results = rows(con, rule["sql"])
    reasons: dict = {}
    for r in results:
        if r[3] == "not_evaluated":
            reasons[r[4]] = reasons.get(r[4], 0) + 1
    nov = rows(con, f"""SELECT * FROM ({rule["sql"]}) x WHERE month = '2026-11'""")
    return {
        **{k: v for k, v in rule.items() if k not in ("sql",)},
        "as_of": _aggregate(results, None).get("all"),
        "not_evaluated_by_reason": reasons,
        "by_month": _aggregate(results, 1),
        "by_plant": _aggregate(results, 2),
        "november_by_plant": _aggregate(nov, 2),
        "query": " ".join(rule["sql"].split()),
    }


def _metric_value(kind: str, num, den) -> str | None:
    if kind == "rate":
        return ratio(num, den, 1)
    if kind == "sum":
        return dec(num, 2)
    if kind == "count":
        return str(int(num))
    return ratio(num, den, 2, scale=1)


def _metric(con, metric: dict) -> dict:
    sql = metric["sql"]
    grouped = f"""SELECT month, plant, sum(num) AS num, sum(den) AS den, count(*) AS records
                  FROM ({sql}) x WHERE NOT excluded AND month <= '{_MONTHS_TO}' GROUP BY ALL"""
    excluded = rows(
        con,
        f"""SELECT month, plant, count(*) FROM ({sql}) x WHERE excluded AND month <= '{_MONTHS_TO}'
                             GROUP BY ALL""",
    )
    data = rows(con, grouped)
    ex = {(m, p): n for m, p, n in excluded}
    values = []
    by_month: dict = {}
    without_plant: dict = {}
    for month, plant, num, den, records in data:
        b = by_month.setdefault(month, [Decimal(0), Decimal(0), 0])
        b[0] += Decimal(str(num))
        b[1] += Decimal(str(den))
        b[2] += records
        if plant is None:
            # Counted in the month total; the breakdown by plant cannot hold it.
            without_plant[month] = without_plant.get(month, 0) + records
            continue
        values.append(
            {
                "month": month,
                "plant": plant,
                "numerator": str(num),
                "denominator": str(den),
                "records": records,
                "excluded": ex.get((month, plant), 0),
                "value": _metric_value(metric["kind"], num, den),
            }
        )
    # A plant whose records of the month are all excluded still shows its excluded count.
    present = {(v["month"], v["plant"]) for v in values}
    for (month, plant), n in ex.items():
        if plant is not None and (month, plant) not in present:
            values.append(
                {
                    "month": month,
                    "plant": plant,
                    "numerator": "0",
                    "denominator": "0",
                    "records": 0,
                    "excluded": n,
                    "value": None,
                }
            )
            by_month.setdefault(month, [Decimal(0), Decimal(0), 0])
    ex_month: dict = {}
    for (m, _), n in ex.items():
        ex_month[m] = ex_month.get(m, 0) + n
    for month, (num, den, records) in by_month.items():
        values.append(
            {
                "month": month,
                "plant": None,
                "numerator": str(num),
                "denominator": str(den),
                "records": records,
                "excluded": ex_month.get(month, 0),
                "without_plant": without_plant.get(month, 0),
                "value": _metric_value(metric["kind"], num, den),
            }
        )
    values.sort(key=lambda v: (v["month"], v["plant"] or ""))
    window = None
    if metric["id"] == "M01":
        on_time, evaluated, excluded_n = rows(
            con,
            f"""SELECT sum(num) FILTER (WHERE NOT excluded),
                count(*) FILTER (WHERE NOT excluded), count(*) FILTER (WHERE excluded)
                FROM ({sql}) x WHERE month = '2026-11'""",
        )[0]
        window = {
            "period": "2026-11-01..2026-11-25",
            "on_time": int(on_time),
            "deliveries": evaluated,
            "excluded": excluded_n,
            "value": ratio(on_time, evaluated, 1),
        }
    return {
        **{k: v for k, v in metric.items() if k != "sql"},
        "query": " ".join(sql.split()),
        "values": values,
        "first_day_window": window,
    }


def _states(con) -> dict:
    po = dict(rows(con, "SELECT status, count(*) FROM purchasing.po_header GROUP BY status"))
    dl = dict(rows(con, "SELECT status, count(*) FROM logistics.inbound_delivery GROUP BY status"))
    return {
        "purchase_order": {
            "concept": "Purchase order",
            "source_property": "purchasing.po_header.status",
            "states": [
                {"state": config.PO_STATE_NAMES[s], "value": s, "records": po.get(s, 0)} for s in config.PO_STATES
            ],
            "values_without_state": 0,
        },
        "inbound_delivery": {
            "concept": "Inbound delivery",
            "source_property": "logistics.inbound_delivery.status",
            "states": [
                {"state": config.DELIVERY_STATE_NAMES[s], "value": s, "records": dl.get(s, 0)}
                for s in config.DELIVERY_STATES
            ],
            "values_without_state": 0,
        },
    }


_TRANSITIONS = """SELECT po_id, old_st, new_st, chg_ts,
                    epoch(chg_ts) - epoch(lag(chg_ts) OVER (PARTITION BY po_id ORDER BY chg_ts, hist_id)) AS secs
                  FROM purchasing.po_status_hist"""


def _processes(con) -> dict:
    periods = []
    designed = [("CR", "AP"), ("AP", "SE"), ("SE", "CF"), ("CF", "RC"), ("RC", "CL")]
    for label, (start, end) in config.PROCESS_PERIODS.items():
        s, e = start.isoformat(sep=" "), end.isoformat(sep=" ")
        window = f"chg_ts >= TIMESTAMP '{s}' AND chg_ts < TIMESTAMP '{e}'"
        records = scalar(con, f"SELECT count(DISTINCT po_id) FROM purchasing.po_status_hist WHERE {window}")
        trans = rows(
            con,
            f"""SELECT old_st, new_st, count(*), quantile_cont(secs, 0.5)
                              FROM ({_TRANSITIONS}) t WHERE old_st IS NOT NULL AND {window}
                              GROUP BY ALL ORDER BY old_st, new_st""",
        )
        state_end = dict(
            rows(
                con,
                f"""SELECT st, count(*) FROM (
                SELECT po_id, arg_max(new_st, (chg_ts, hist_id)) AS st FROM purchasing.po_status_hist
                WHERE chg_ts < TIMESTAMP '{e}' GROUP BY po_id) GROUP BY st""",
            )
        )
        rework = scalar(
            con,
            f"""SELECT count(*) FROM purchasing.po_status_hist
                                 WHERE old_st = 'SE' AND new_st = 'AP' AND {window}""",
        )
        skipped = scalar(
            con,
            f"""SELECT count(*) FROM purchasing.po_status_hist
                                  WHERE old_st = 'CR' AND new_st = 'SE' AND {window}""",
        )
        deviating = scalar(
            con,
            f"""SELECT count(DISTINCT po_id) FROM purchasing.po_status_hist
                                    WHERE ((old_st = 'SE' AND new_st = 'AP') OR (old_st = 'CR' AND new_st = 'SE'))
                                    AND {window}""",
        )
        median_total = scalar(
            con,
            f"""SELECT quantile_cont(epoch(c.chg_ts) - epoch(o.crt_ts), 0.5)
                FROM purchasing.po_status_hist c JOIN purchasing.po_header o ON o.po_id = c.po_id
                WHERE c.new_st = 'CL' AND {window.replace("chg_ts", "c.chg_ts")}""",
        )
        delivery_end = dict(
            rows(
                con,
                f"""SELECT CASE WHEN received_date < CAST(TIMESTAMP '{e}' AS DATE) THEN 'AR'
                     WHEN shipped_ts < TIMESTAMP '{e}' THEN 'SH' ELSE 'AN' END AS st, count(*)
                     FROM logistics.inbound_delivery WHERE anncd_ts < TIMESTAMP '{e}' GROUP BY st""",
            )
        )
        periods.append(
            {
                "period": label,
                "from": s,
                "to": e,
                "records_in_period": records,
                "records_with_deviation": deviating,
                "conformance": ratio(records - deviating, records, 1),
                "median_duration_days_created_to_closed": dec(median_total / 86400, 1) if median_total else None,
                "purchase_order_states_at_end": {
                    config.PO_STATE_NAMES[k]: state_end.get(k, 0) for k in config.PO_STATES
                },
                "inbound_delivery_states_at_end": {
                    config.DELIVERY_STATE_NAMES[k]: delivery_end.get(k, 0) for k in config.DELIVERY_STATES
                },
                "transitions": [
                    {
                        "from": config.PO_STATE_NAMES[a],
                        "to": config.PO_STATE_NAMES[b],
                        "records": n,
                        "median_duration_seconds": dec(m, 1),
                        "median_duration_days": dec(m / 86400, 1),
                        "designed": (a, b) in designed,
                    }
                    for a, b, n, m in trans
                ],
                "deviations": [
                    {"kind": "rework", "transition": "Sent to Approved", "records": rework},
                    {"kind": "skipped state", "transition": "Created to Sent (Approved skipped)", "records": skipped},
                ],
            }
        )
    invoices = dict(rows(con, "SELECT invoice_status, count(*) FROM dbo.invoice GROUP BY ALL"))
    return {
        "purchase_to_delivery": {
            "concept": "Purchase order",
            "second_lane": "Inbound delivery",
            "designed_path": ["Created", "Approved", "Sent", "Confirmed", "Received", "Closed"],
            "delivery_path": ["Announced", "Shipped", "Arrived"],
            "periods": periods,
        },
        "invoice_to_payment": {
            "concept": "Invoice",
            "states": [
                {"state": "Posted", "records": invoices.get("Posted", 0)},
                {"state": "Blocked", "records": invoices.get("Blocked", 0)},
                {"state": "Paid", "records": None, "shows": "No data", "why": "no payment table in fin"},
            ],
            "triggers_between_processes": [
                "Purchase order reaches Received: an invoice is expected for the order",
                "Invoice becomes Blocked: the buyer of the order is asked to follow up",
            ],
            "role_in_both": "Buyer",
        },
    }


def _patterns(con) -> dict:
    base = """SELECT d.delivery_id, d.received_date > o.promised_date AS late,
                     EXISTS (SELECT 1 FROM purchasing.po_confirmation c WHERE c.po_id = o.po_id) AS confirmed,
                     d.received_date
              FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
              WHERE d.received_date IS NOT NULL AND o.promised_date IS NOT NULL"""
    groups = rows(con, f"SELECT confirmed, count(*), count(*) FILTER (WHERE late) FROM ({base}) GROUP BY ALL")
    g = {c: (n, late) for c, n, late in groups}
    n1, l1 = g[True]
    n0, l0 = g[False]
    approvals = rows(
        con,
        """WITH sent AS (SELECT po_id, min(chg_ts) AS first_sent FROM purchasing.po_status_hist
                                            WHERE new_st = 'SE' GROUP BY po_id)
                             SELECT o.pgrp_cd, count(*), count(*) FILTER (WHERE a.appr_ts > s.first_sent)
                             FROM purchasing.po_approval a JOIN purchasing.po_header o ON o.po_id = a.po_id
                             JOIN sent s ON s.po_id = a.po_id WHERE a.appr_lvl = 2 GROUP BY ALL ORDER BY 1""",
    )
    total = sum(r[1] for r in approvals)
    after = sum(r[2] for r in approvals)
    return {
        "late_when_never_confirmed": {
            "statement": "Deliveries are late far more often when the supplier never confirmed the date.",
            "population": "arrived inbound deliveries whose order has a promised date",
            "confirmed": {"deliveries": n1, "late": l1, "late_rate": ratio(l1, n1, 1)},
            "never_confirmed": {"deliveries": n0, "late": l0, "late_rate": ratio(l0, n0, 1)},
            "rate_ratio": dec(Decimal(l0) / n0 / (Decimal(l1) / n1), 2),
        },
        "second_approval_after_sending": {
            "statement": "A second approval arrives after the order was sent.",
            "population": "orders above the second-approval limit with a level-2 approval and a sending",
            "limit_eur": str(config.SECOND_APPROVAL_LIMIT_EUR),
            "orders": total,
            "after_sending": after,
            "share": ratio(after, total, 1),
            "by_purchasing_group": [
                {"group": p, "orders": n, "after_sending": a, "share": ratio(a, n, 1)} for p, n, a in approvals
            ],
        },
    }


def _chi_square_p(observed: list[tuple[int, int]]) -> tuple[float, float]:
    """Chi-square test of independence for k groups x (late, on time); p by the closed form for even df."""
    total = sum(n for n, _ in observed)
    late = sum(lt for _, lt in observed)
    rate = late / total
    chi = 0.0
    for n, lt in observed:
        for obs, exp in ((lt, n * rate), (n - lt, n * (1 - rate))):
            chi += (obs - exp) ** 2 / exp
    df = len(observed) - 1
    if df % 2:
        raise ValueError("odd degrees of freedom")
    half = chi / 2
    p = math.exp(-half) * sum(half**k / math.factorial(k) for k in range(df // 2))
    return chi, p


def _noise(con) -> dict:
    data = rows(
        con,
        """SELECT isodow(d.received_date) AS dow, count(*), count(*) FILTER
                          (WHERE d.received_date > o.promised_date)
                        FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
                        WHERE d.plant_id = 'P600' AND o.promised_date IS NOT NULL
                          AND d.received_date >= DATE '2026-09-01' AND d.received_date < DATE '2026-10-01'
                          AND isodow(d.received_date) <= 5
                        GROUP BY dow ORDER BY dow""",
    )
    chi, p = _chi_square_p([(n, lt) for _, n, lt in data])
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    rates = [(n, lt) for _, n, lt in data]
    return {
        "weekday_late_rate": {
            "statement": "A difference between weekdays in the late rate that is within chance.",
            "sample": "inbound deliveries of plant P600 received on weekdays in September 2026 with a promised date",
            "by_weekday": [
                {"weekday": days[d - 1], "deliveries": n, "late": lt, "late_rate": ratio(lt, n, 1)} for d, n, lt in data
            ],
            "deliveries": sum(n for n, _ in rates),
            "chi_square": f"{chi:.3f}",
            "degrees_of_freedom": len(data) - 1,
            "p_value": f"{p:.3f}",
            "must_not_be_reported": p > 0.05,
        },
    }


def _row_level_security(con) -> dict:
    sql = reference_model.METRICS[0]["sql"]
    people = []
    for plant, name in (("P100", "planner Brno"), ("P300", "planner Lyon")):
        n = rows(
            con,
            f"""SELECT sum(num), count(*) FILTER (WHERE NOT excluded) FROM ({sql}) x
                          WHERE month = '2026-11' AND plant = '{plant}' AND NOT excluded""",
        )[0]
        late = scalar(
            con,
            f"""SELECT count(*) FROM ({reference_model.RULES[0]["sql"]}) x
                               WHERE month = '2026-11' AND plant = '{plant}' AND outcome = 'match'""",
        )
        open_orders = scalar(
            con,
            f"""SELECT count(*) FROM purchasing.po_header WHERE plant_id = '{plant}'
                                      AND status IN ('CR', 'AP', 'SE', 'CF')""",
        )
        people.append(
            {
                "person": name,
                "group": "Logistics planners",
                "plant": plant,
                "expected": {
                    "On-time delivery rate, 1-25 Nov 2026": ratio(n[0], n[1], 1),
                    "Late delivery matches, 1-25 Nov 2026": late,
                    "Open purchase orders": open_orders,
                },
            }
        )
    return {
        "filter": {"concept": "Plant", "property": "Code", "group": "Logistics planners"},
        "people": people,
        "apps": ["Supply chain", "Procure to pay"],
        "outside_scope": "a record of another plant is refused like an answer; no figure includes it",
    }


def _records(con) -> dict:
    top = scalar(
        con,
        """SELECT vendor_id FROM purchasing.po_header GROUP BY vendor_id
                         ORDER BY count(*) DESC, vendor_id LIMIT 1""",
    )
    blocked = scalar(
        con,
        """SELECT min(o.vendor_id) FROM purchasing.po_header o JOIN masterdata.vendor v
                             ON v.vendor_id = o.vendor_id
                             WHERE v.blk_flg = 'X' AND o.status IN ('CR', 'AP', 'SE', 'CF')""",
    )
    suppliers = []
    for vid in (100214, top, blocked):
        v = rows(
            con,
            f"""SELECT vendor_id, vnd_nm, ctry_cd, pay_terms_cd, act_flg, blk_flg
                          FROM masterdata.vendor WHERE vendor_id = {vid}""",
        )[0]
        orders = rows(con, f"SELECT count(*), sum(net_val) FROM purchasing.po_header WHERE vendor_id = {vid}")[0]
        rate = rows(
            con,
            f"""SELECT sum(CASE WHEN d.received_date <= o.promised_date THEN 1 ELSE 0 END), count(*)
                             FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
                             WHERE o.vendor_id = {vid} AND o.promised_date IS NOT NULL
                               AND d.received_date >= DATE '2026-11-01'""",
        )[0]
        rules_matched = {}
        for r in reference_model.RULES[:3]:
            key = "d.delivery_id" if r["id"] == "R01" else "o.po_id"
            n = scalar(
                con,
                f"""SELECT count(*) FROM ({r["sql"]}) x WHERE outcome = 'match' AND rec_key IN
                               (SELECT {key} FROM purchasing.po_header o
                                {"JOIN logistics.inbound_delivery d ON d.po_id = o.po_id" if r["id"] == "R01" else ""}
                                WHERE o.vendor_id = {vid})""",
            )
            rules_matched[r["name"]] = n
        suppliers.append(
            {
                "concept": "Supplier",
                "key": vid,
                "properties": {
                    "Number": v[0],
                    "Name": v[1],
                    "Country": v[2],
                    "Payment terms": v[3],
                    "Active": v[4] == "Y",
                    "Blocked": v[5] == "X",
                },
                "related": {"Purchase orders": {"records": orders[0], "net_value_total": dec(orders[1] or 0, 2)}},
                "metrics": {"On-time delivery rate, 1-25 Nov 2026": ratio(rate[0], rate[1], 1)},
                "rules_matched_as_of": rules_matched,
            }
        )
    order_ids = rows(
        con,
        """SELECT min(o.po_id) FROM purchasing.po_header o JOIN logistics.inbound_delivery d
                             ON d.po_id = o.po_id WHERE d.received_date > o.promised_date
                             AND d.received_date >= DATE '2026-11-01'
                             UNION ALL SELECT min(po_id) FROM purchasing.po_header WHERE status = 'CF'""",
    )
    orders_out = []
    for (po,) in order_ids:
        h = rows(
            con,
            f"""SELECT po_id, status, promised_date, net_val, vendor_id, plant_id
                          FROM purchasing.po_header WHERE po_id = {po}""",
        )[0]
        lines = rows(con, f"SELECT count(*), sum(net_val) FROM purchasing.po_item WHERE po_id = {po}")[0]
        dels = rows(
            con,
            f"""SELECT delivery_id, status, received_date FROM logistics.inbound_delivery
                             WHERE po_id = {po} ORDER BY delivery_id""",
        )
        orders_out.append(
            {
                "concept": "Purchase order",
                "key": po,
                "properties": {
                    "Number": h[0],
                    "Order status": config.PO_STATE_NAMES[h[1]],
                    "Promised date": h[2].isoformat() if h[2] else None,
                    "Net value": dec(h[3], 2),
                    "Supplier": h[4],
                    "Plant": h[5],
                },
                "related": {
                    "Purchase order lines": {"records": lines[0], "net_value_total": dec(lines[1], 2)},
                    "Inbound deliveries": [
                        {
                            "delivery_id": d,
                            "status": config.DELIVERY_STATE_NAMES[s],
                            "received_date": r.isoformat() if r else None,
                        }
                        for d, s, r in dels
                    ],
                },
            }
        )
    return {"suppliers": suppliers, "purchase_orders": orders_out}


def _gaps(con, manifest: dict) -> list[dict]:
    words = ("payment", "paid", "zahlung", "penalty_claim", "claim", "vertragsstrafe")
    names = [f"{e['schema']}.{e['table']}" for e in manifest["tables"]]
    hits = [n for n in names if any(w in n.lower() for w in words)]
    return [{**g, "tables_found": hits} for g in reference_model.GAP_CONCEPTS]
