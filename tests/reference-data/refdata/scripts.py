"""Scripts a test runs against `erp` after the load: the scripted changes of state, the two competing
definitions of late delivery in the query history, and the schema changes of proof P3."""

from __future__ import annotations

from datetime import timedelta

from refdata import config, reference_model

# (from, to, how many) for purchase orders, then for inbound deliveries.
_ORDER_STEPS = [("CR", "AP", 5), ("AP", "SE", 5), ("SE", "CF", 4), ("CF", "RC", 3), ("RC", "CL", 3)]
_DELIVERY_STEPS = [("AN", "SH", 3), ("SH", "AR", 2)]

LATE_BY_PROMISED = (
    "SELECT d.delivery_id FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id "
    "WHERE d.received_date > o.promised_date AND d.received_date >= DATE '2026-11-01' "
    "AND d.received_date < DATE '2026-11-26'"
)
LATE_BY_CONFIRMED = (
    "SELECT d.delivery_id FROM logistics.inbound_delivery d JOIN purchasing.po_confirmation c ON c.po_id = d.po_id "
    "WHERE d.received_date > c.conf_dlv_dt AND d.received_date >= DATE '2026-11-01' "
    "AND d.received_date < DATE '2026-11-26'"
)
CALLS_BY_PROMISED = 37
CALLS_BY_CONFIRMED = 12
HISTORY_USER = "bi_report"


def state_changes(con) -> dict:
    when = config.CUTOFF + timedelta(minutes=10)
    next_hist = con.execute("SELECT max(hist_id) FROM purchasing.po_status_hist").fetchone()[0] + 1
    steps, sql = [], []
    used: set[int] = set()
    for old, new, n in _ORDER_STEPS:
        ids = [
            r[0]
            for r in con.execute(
                f"SELECT po_id FROM purchasing.po_header WHERE status = '{old}' ORDER BY po_id LIMIT {n + len(used)}"
            ).fetchall()
            if r[0] not in used
        ][:n]
        for po in ids:
            used.add(po)
            ts = when.isoformat(sep=" ")
            steps.append(
                {
                    "seq": len(steps) + 1,
                    "concept": "Purchase order",
                    "key": po,
                    "from": config.PO_STATE_NAMES[old],
                    "to": config.PO_STATE_NAMES[new],
                    "at": ts,
                }
            )
            sql.append(
                f"UPDATE purchasing.po_header SET status = '{new}', chg_ts = TIMESTAMP '{ts}' "
                f"WHERE po_id = {po} AND status = '{old}';"
            )
            sql.append(
                f"INSERT INTO purchasing.po_status_hist (hist_id, po_id, old_st, new_st, chg_ts, chg_usr) "
                f"VALUES ({next_hist}, {po}, '{old}', '{new}', TIMESTAMP '{ts}', 'TEST');"
            )
            next_hist += 1
            when += timedelta(minutes=10)
    for old, new, n in _DELIVERY_STEPS:
        ids = [
            r[0]
            for r in con.execute(
                f"SELECT delivery_id FROM logistics.inbound_delivery WHERE status = '{old}' "
                f"ORDER BY delivery_id LIMIT {n}"
            ).fetchall()
        ]
        for d in ids:
            ts = when.isoformat(sep=" ")
            steps.append(
                {
                    "seq": len(steps) + 1,
                    "concept": "Inbound delivery",
                    "key": d,
                    "from": config.DELIVERY_STATE_NAMES[old],
                    "to": config.DELIVERY_STATE_NAMES[new],
                    "at": ts,
                }
            )
            column = "shipped_ts = TIMESTAMP '{ts}'" if new == "SH" else "received_date = DATE '{day}'"
            sql.append(
                f"UPDATE logistics.inbound_delivery SET status = '{new}', "
                f"{column.format(ts=ts, day=when.date().isoformat())} "
                f"WHERE delivery_id = {d} AND status = '{old}';"
            )
            when += timedelta(minutes=10)
    po = dict(con.execute("SELECT status, count(*) FROM purchasing.po_header GROUP BY status").fetchall())
    dl = dict(con.execute("SELECT status, count(*) FROM logistics.inbound_delivery GROUP BY status").fetchall())
    for s in steps:
        names = config.PO_STATE_NAMES if s["concept"] == "Purchase order" else config.DELIVERY_STATE_NAMES
        code = {v: k for k, v in names.items()}
        target = po if s["concept"] == "Purchase order" else dl
        target[code[s["from"]]] -= 1
        target[code[s["to"]]] = target.get(code[s["to"]], 0) + 1
    return {
        "file": "scripts/state_changes.sql",
        "applies_to": "erp",
        "sequence": steps,
        "statements": sql,
        "purchase_order_states_after": {config.PO_STATE_NAMES[k]: po.get(k, 0) for k in config.PO_STATES},
        "inbound_delivery_states_after": {config.DELIVERY_STATE_NAMES[k]: dl.get(k, 0) for k in config.DELIVERY_STATES},
        "state_log_entries_expected": len(steps),
    }


def query_history(con) -> dict:
    by_promised = con.execute(f"SELECT count(*) FROM ({LATE_BY_PROMISED})").fetchone()[0]
    by_confirmed = con.execute(f"SELECT count(*) FROM ({LATE_BY_CONFIRMED})").fetchone()[0]
    return {
        "source": "erp",
        "where": "pg_stat_statements of the erp database",
        "user": HISTORY_USER,
        "definitions": [
            {
                "name": "late by promised date",
                "query": LATE_BY_PROMISED,
                "calls": CALLS_BY_PROMISED,
                "rows_returned_each_call": by_promised,
            },
            {
                "name": "late by confirmed delivery date",
                "query": LATE_BY_CONFIRMED,
                "calls": CALLS_BY_CONFIRMED,
                "rows_returned_each_call": by_confirmed,
            },
        ],
    }


SCHEMA_CHANGE_SQL = [
    "ALTER TABLE masterdata.vendor DROP COLUMN cert_exp_dt;",
    "ALTER TABLE logistics.inbound_delivery ALTER COLUMN quantity TYPE varchar(20);",
    "ALTER TABLE purchasing.po_confirmation RENAME TO po_conf;",
]


def schema_changes() -> dict:
    changes = [
        ("drop column", "masterdata.vendor.cert_exp_dt", "masterdata.vendor.cert_exp_dt"),
        ("change type", "logistics.inbound_delivery.quantity", "logistics.inbound_delivery.quantity"),
        ("rename table", "purchasing.po_confirmation", "purchasing.po_confirmation."),
    ]
    out = []
    for (kind, element, prefix), statement in zip(changes, SCHEMA_CHANGE_SQL, strict=True):

        def touches(uses: list[str], prefix: str = prefix, element: str = element) -> bool:
            return any(u.startswith(prefix) or u == element for u in uses)

        rules = [r["name"] for r in reference_model.RULES if touches(r["uses"])]
        metrics = [m["name"] for m in reference_model.METRICS if touches(m["uses"])]
        concepts = sorted(
            {
                c["concept"]
                for c in reference_model.CONCEPTS
                if (
                    c["source"] == "erp"
                    and (
                        c["table"] == element.rsplit(".", 1)[0]
                        and element.rsplit(".", 1)[1] in c["properties"].values()
                        or c["table"] == element
                    )
                )
            }
        )
        out.append(
            {
                "kind": kind,
                "element": element,
                "statement": statement,
                "impact": {"concepts": concepts, "rules": rules, "metrics": metrics},
            }
        )
    return {
        "file": "scripts/schema_change.sql",
        "applies_to": "erp",
        "changes": out,
        "revert": "reload erp: refdata load --source erp --force",
    }
