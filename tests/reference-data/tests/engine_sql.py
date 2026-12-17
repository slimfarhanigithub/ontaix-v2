"""Independent recomputation of the truth figures with each engine's own SQL (US-140).

The truth file is computed with DuckDB over the generated files. These queries are written again for
PostgreSQL (erp), MySQL (wms) and SQL Server (fin) and run on the loaded databases. A query that
spans two sources fetches from each and joins in Python.
"""

from __future__ import annotations

import csv
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

AS_OF = date(2026, 11, 25)
OPEN = "('CR', 'AP', 'SE', 'CF')"


def pg_rows(con, sql: str) -> list[list]:
    return con.run(sql)


def tds_rows(con, sql: str) -> list[tuple]:
    with con.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def my_rows(con, sql: str) -> list[tuple]:
    with con.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


# Rule outcomes as (month, plant, outcome, count).
RULES_PG = {
    "R01": """SELECT to_char(d.received_date, 'YYYY-MM'), d.plant_id,
                CASE WHEN o.promised_date IS NULL THEN 'not_evaluated'
                     WHEN d.received_date > o.promised_date THEN 'match' ELSE 'no_match' END, count(*)
              FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
              WHERE d.received_date IS NOT NULL GROUP BY 1, 2, 3""",
    "R03": f"""SELECT NULL::text, o.plant_id, CASE WHEN v.blk_flg = 'X' THEN 'match' ELSE 'no_match' END, count(*)
               FROM purchasing.po_header o JOIN masterdata.vendor v ON v.vendor_id = o.vendor_id
               WHERE o.status IN {OPEN} GROUP BY 1, 2, 3""",
    "R04": """SELECT to_char(c.conf_ts, 'YYYY-MM'), o.plant_id,
                CASE WHEN o.promised_date IS NULL OR c.conf_dlv_dt IS NULL THEN 'not_evaluated'
                     WHEN c.conf_dlv_dt > o.promised_date THEN 'match' ELSE 'no_match' END, count(*)
              FROM purchasing.po_confirmation c JOIN purchasing.po_header o ON o.po_id = c.po_id GROUP BY 1, 2, 3""",
    "R06": """SELECT to_char(o.crt_ts, 'YYYY-MM'), o.plant_id,
                CASE WHEN a.po_id IS NULL THEN 'match' ELSE 'no_match' END, count(*)
              FROM purchasing.po_header o
              LEFT JOIN (SELECT DISTINCT po_id FROM purchasing.po_approval WHERE appr_lvl = 1) a ON a.po_id = o.po_id
              WHERE o.po_id IN (SELECT po_id FROM purchasing.po_status_hist WHERE new_st = 'SE')
              GROUP BY 1, 2, 3""",
    "R11": """SELECT NULL::text, NULL::text,
                CASE WHEN cert_exp_dt IS NULL THEN 'not_evaluated'
                     WHEN cert_exp_dt < DATE '2026-11-25' THEN 'match' ELSE 'no_match' END, count(*)
              FROM masterdata.vendor WHERE act_flg = 'Y' GROUP BY 1, 2, 3""",
}
RULES_MYSQL = {
    "R07": """SELECT DATE_FORMAT(w.eingangsdatum, '%Y-%m'), w.werk,
                CASE WHEN p.menge_geliefert < p.menge_bestellt THEN 'match' ELSE 'no_match' END, COUNT(*)
              FROM wareneingang_position p JOIN wareneingang w ON w.we_id = p.we_id GROUP BY 1, 2, 3""",
    "R08": """SELECT NULL, l.werk,
                CASE WHEN s.mindestbestand IS NULL THEN 'not_evaluated'
                     WHEN s.menge < s.mindestbestand THEN 'match' ELSE 'no_match' END, COUNT(*)
              FROM lagerbestand s JOIN lager l ON l.lager_id = s.lager_id GROUP BY 1, 2, 3""",
    "R09": """SELECT DATE_FORMAT(eingangsdatum, '%Y-%m'), werk,
                CASE WHEN lieferschein_nr IS NULL THEN 'match' ELSE 'no_match' END, COUNT(*)
              FROM wareneingang GROUP BY 1, 2, 3""",
    "R10": """SELECT DATE_FORMAT(w.eingangsdatum, '%Y-%m'), w.werk,
                CASE WHEN p.menge_geliefert = 0 THEN 'not_evaluated'
                     WHEN p.menge_abgelehnt * 100 > p.menge_geliefert * 2 THEN 'match' ELSE 'no_match' END, COUNT(*)
              FROM wareneingang_position p JOIN wareneingang w ON w.we_id = p.we_id GROUP BY 1, 2, 3""",
}


def rule_outcomes(rule_id: str, erp, fin, wms, files: Path) -> list[tuple]:
    if rule_id in RULES_PG:
        return [tuple(r) for r in pg_rows(erp, RULES_PG[rule_id])]
    if rule_id in RULES_MYSQL:
        return [tuple(r) for r in my_rows(wms, RULES_MYSQL[rule_id])]
    if rule_id == "R02":
        return _unconfirmed(erp)
    if rule_id == "R05":
        return _price_above_contract(erp, files)
    if rule_id == "R12":
        return _invoice_above_order(erp, fin)
    raise KeyError(rule_id)


def _weekdays_after(start: date, end: date) -> int:
    return sum(1 for k in range(1, (end - start).days + 1) if (start + timedelta(days=k)).weekday() < 5)


def _unconfirmed(erp) -> list[tuple]:
    rows = pg_rows(
        erp,
        """SELECT o.plant_id, max(h.chg_ts)::date FROM purchasing.po_header o
                           JOIN purchasing.po_status_hist h ON h.po_id = o.po_id AND h.new_st = 'SE'
                           LEFT JOIN purchasing.po_confirmation c ON c.po_id = o.po_id
                           WHERE o.status = 'SE' AND c.po_id IS NULL GROUP BY o.po_id, o.plant_id""",
    )
    counts = Counter((None, plant, "match" if _weekdays_after(sent, AS_OF) > 2 else "no_match") for plant, sent in rows)
    return [(*k, n) for k, n in counts.items()]


def _price_above_contract(erp, files: Path) -> list[tuple]:
    prices: dict[tuple, Decimal] = {}
    for path in sorted((files / "contracts" / "price_lists").glob("*.csv")):
        with path.open(newline="", encoding="utf-8") as handle:
            for r in csv.DictReader(handle):
                prices[(int(r["vendor_id"]), r["mat_no"], r["valid_month"])] = Decimal(r["unit_price_eur"])
    rows = pg_rows(
        erp,
        """SELECT o.vendor_id, m.mat_no, to_char(date_trunc('month', o.crt_ts), 'YYYY-MM-DD'),
                                  to_char(o.crt_ts, 'YYYY-MM'), o.plant_id, i.net_price
                           FROM purchasing.po_item i JOIN purchasing.po_header o ON o.po_id = i.po_id
                           JOIN masterdata.material m ON m.mat_id = i.mat_id""",
    )
    counts: Counter = Counter()
    for vendor, mat_no, first_day, month, plant, price in rows:
        listed = prices.get((vendor, mat_no, first_day))
        if listed is None:
            counts[(month, plant, "not_evaluated")] += 1
            continue
        counts[(month, plant, "match" if Decimal(price) * 100 > listed * 102 else "no_match")] += 1
    return [(*k, n) for k, n in counts.items()]


def _invoice_above_order(erp, fin) -> list[tuple]:
    orders = {str(po): Decimal(v) for po, v in pg_rows(erp, "SELECT po_id, net_val FROM purchasing.po_header")}
    rows = tds_rows(
        fin,
        """SELECT CONVERT(char(7), i.invoice_date, 126), c.plant_code, i.purchase_order_number,
                                   i.amount_net
                            FROM dbo.invoice i JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id""",
    )
    counts: Counter = Counter()
    for month, plant, po, amount in rows:
        if po is None or po not in orders:
            outcome = "not_evaluated"
        else:
            outcome = "match" if Decimal(amount) * 100 > orders[po] * 102 else "no_match"
        counts[(month, plant, outcome)] += 1
    return [(*k, n) for k, n in counts.items()]


# Metrics as (month, plant, numerator, denominator, excluded records).
METRICS_PG = {
    "M01": """SELECT to_char(d.received_date, 'YYYY-MM'), d.plant_id,
                count(*) FILTER (WHERE o.promised_date IS NOT NULL AND d.received_date <= o.promised_date),
                count(*) FILTER (WHERE o.promised_date IS NOT NULL), count(*) FILTER (WHERE o.promised_date IS NULL)
              FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
              WHERE d.received_date IS NOT NULL GROUP BY 1, 2""",
    "M02": """WITH s AS (SELECT po_id, min(chg_ts) AS first_sent FROM purchasing.po_status_hist
                         WHERE new_st = 'SE' GROUP BY po_id)
              SELECT to_char(s.first_sent, 'YYYY-MM'), o.plant_id, count(c.po_id), count(*), 0
              FROM s JOIN purchasing.po_header o ON o.po_id = s.po_id
              LEFT JOIN (SELECT DISTINCT po_id FROM purchasing.po_confirmation) c ON c.po_id = s.po_id
              GROUP BY 1, 2""",
    "M03": """SELECT to_char(crt_ts, 'YYYY-MM'), plant_id, sum(net_val), count(*), 0
              FROM purchasing.po_header GROUP BY 1, 2""",
    "M04": """SELECT to_char(crt_ts, 'YYYY-MM'), plant_id, count(*), count(*), 0
              FROM purchasing.po_header GROUP BY 1, 2""",
    "M05": """SELECT to_char(d.received_date, 'YYYY-MM'), d.plant_id,
                COALESCE(sum(d.received_date - o.promised_date) FILTER (WHERE o.promised_date IS NOT NULL), 0),
                count(*) FILTER (WHERE o.promised_date IS NOT NULL), count(*) FILTER (WHERE o.promised_date IS NULL)
              FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
              WHERE d.received_date IS NOT NULL AND (o.promised_date IS NULL OR d.received_date > o.promised_date)
              GROUP BY 1, 2""",
}
METRICS_MYSQL = {
    "M06": """SELECT DATE_FORMAT(w.eingangsdatum, '%Y-%m'), w.werk, SUM(p.menge_geliefert), COUNT(*), 0
              FROM wareneingang_position p JOIN wareneingang w ON w.we_id = p.we_id GROUP BY 1, 2""",
    "M07": """SELECT DATE_FORMAT(w.eingangsdatum, '%Y-%m'), w.werk,
                COALESCE(SUM(CASE WHEN p.menge_geliefert > 0 THEN p.menge_abgelehnt END), 0),
                COALESCE(SUM(CASE WHEN p.menge_geliefert > 0 THEN p.menge_geliefert END), 0),
                SUM(CASE WHEN p.menge_geliefert = 0 THEN 1 ELSE 0 END)
              FROM wareneingang_position p JOIN wareneingang w ON w.we_id = p.we_id GROUP BY 1, 2""",
}
METRICS_TDS = {
    "M08": """SELECT CONVERT(char(7), i.invoice_date, 126), c.plant_code, SUM(i.amount_net), COUNT(*), 0
              FROM dbo.invoice i JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id
              GROUP BY CONVERT(char(7), i.invoice_date, 126), c.plant_code""",
    "M09": """SELECT CONVERT(char(7), n.credit_note_date, 126), c.plant_code,
                COALESCE(SUM(CASE WHEN i.invoice_id IS NOT NULL THEN n.amount_net END), 0),
                SUM(CASE WHEN i.invoice_id IS NOT NULL THEN 1 ELSE 0 END),
                SUM(CASE WHEN i.invoice_id IS NULL THEN 1 ELSE 0 END)
              FROM dbo.credit_note n LEFT JOIN dbo.invoice i ON i.invoice_id = n.invoice_id
              LEFT JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id
              GROUP BY CONVERT(char(7), n.credit_note_date, 126), c.plant_code""",
    "M10": """SELECT m, plant, SUM(num), SUM(den), 0 FROM (
                SELECT CONVERT(char(7), i.invoice_date, 126) AS m, c.plant_code AS plant, i.amount_net AS num,
                       CAST(0 AS numeric(14,2)) AS den
                FROM dbo.invoice i JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id
                UNION ALL
                SELECT CONVERT(char(7), b.budget_month, 126), c.plant_code, 0, b.amount_eur
                FROM dbo.budget b JOIN dbo.cost_centre c ON c.cost_centre_id = b.cost_centre_id
                WHERE b.budget_month <= '2026-11-01') u GROUP BY m, plant""",
}


def metric_values(metric_id: str, erp, fin, wms) -> list[tuple]:
    if metric_id in METRICS_PG:
        rows = pg_rows(erp, METRICS_PG[metric_id])
    elif metric_id in METRICS_MYSQL:
        rows = my_rows(wms, METRICS_MYSQL[metric_id])
    else:
        rows = tds_rows(fin, METRICS_TDS[metric_id])
    return [tuple(r) for r in rows if r[0] is not None and r[0] <= "2026-11"]
