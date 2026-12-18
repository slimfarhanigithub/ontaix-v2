"""US-140: every figure of the truth file equals what the loaded databases return (test plan section 3).

Needs the stack: docker compose -f deploy/compose/reference-data.yaml run --rm --build refdata-load
"""

from __future__ import annotations

import math
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal

import pytest
from conftest import pg_admin
from engine_sql import metric_values, my_rows, pg_rows, rule_outcomes, tds_rows

from refdata import config

pytestmark = pytest.mark.stack

RULE_IDS = [f"R{i:02d}" for i in range(1, 13)]
METRIC_IDS = [f"M{i:02d}" for i in range(1, 11)]


def _bucket() -> dict:
    return {"evaluated": 0, "matches": 0, "no_match": 0, "not_evaluated": 0}


def _add(bucket: dict, outcome: str, n: int) -> None:
    if outcome == "not_evaluated":
        bucket["not_evaluated"] += n
    else:
        bucket["evaluated"] += n
        bucket["matches" if outcome == "match" else "no_match"] += n


def _dec(value) -> Decimal:
    return Decimal(str(value))


def _round(value: Decimal, places: int) -> str:
    return str(value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


# proves: US-140/C1
def test_us140_row_counts_of_every_table_equal_the_manifest(manifest, erp, fin, wms):
    for e in manifest["tables"]:
        if e["source"] == "erp":
            n = pg_rows(erp, f"SELECT count(*) FROM {e['schema']}.{e['table']}")[0][0]
        elif e["source"] == "fin":
            n = tds_rows(fin, f"SELECT COUNT(*) FROM dbo.{e['table']}")[0][0]
        elif e["source"] == "wms":
            n = my_rows(wms, f"SELECT COUNT(*) FROM `{e['table']}`")[0][0]
        else:
            continue
        assert n == e["rows"], e["file"]


def test_us140_erp_schemas_have_the_size_of_the_first_day_screens(truth, erp):
    rows = pg_rows(
        erp,
        """SELECT table_schema, count(DISTINCT table_name), count(*) FROM information_schema.columns
                           WHERE table_schema IN ('masterdata', 'purchasing', 'logistics') GROUP BY 1""",
    )
    found = {s: {"tables": t, "columns": c} for s, t, c in rows}
    assert found == truth["data_sources"][0]["schemas"]
    assert sum(v["tables"] for v in found.values()) == 132
    assert sum(v["columns"] for v in found.values()) == 1947


@pytest.mark.tpch
def test_us140_tpch_holds_scale_factor_one(tpch_loaded):
    con = pg_admin("tpch")
    counts = {
        t: con.run(f"SELECT count(*) FROM {t}")[0][0]
        for t in ("region", "nation", "supplier", "customer", "part", "partsupp", "orders", "lineitem")
    }
    con.close()
    assert counts == {
        "region": 5,
        "nation": 25,
        "supplier": 10000,
        "customer": 150000,
        "part": 200000,
        "partsupp": 800000,
        "orders": 1500000,
        "lineitem": 6001215,
    }


def test_us140_states_equal_the_truth_file(truth, erp):
    po = dict(pg_rows(erp, "SELECT status, count(*) FROM purchasing.po_header GROUP BY 1"))
    dl = dict(pg_rows(erp, "SELECT status, count(*) FROM logistics.inbound_delivery GROUP BY 1"))
    assert {s["value"]: s["records"] for s in truth["states"]["purchase_order"]["states"]} == po
    assert {s["value"]: s["records"] for s in truth["states"]["inbound_delivery"]["states"]} == dl
    # The counts of the first-day screens.
    assert po == config.PO_STATE_TARGETS
    assert dl == config.DELIVERY_STATE_TARGETS


@pytest.mark.parametrize("rule_id", RULE_IDS)
def test_us140_reference_rule_counts_equal_the_truth_file(rule_id, truth, erp, fin, wms, generated):
    expected = next(r for r in truth["rules"] if r["id"] == rule_id)
    outcomes = rule_outcomes(rule_id, erp, fin, wms, generated)
    as_of, by_month, by_plant, nov = _bucket(), {}, {}, {}
    reasons = Counter()
    for month, plant, outcome, n in outcomes:
        _add(as_of, outcome, n)
        if month is not None:
            _add(by_month.setdefault(month, _bucket()), outcome, n)
        if plant is not None:
            _add(by_plant.setdefault(plant, _bucket()), outcome, n)
        if month == "2026-11" and plant is not None:
            _add(nov.setdefault(plant, _bucket()), outcome, n)
        if outcome == "not_evaluated":
            reasons["any"] += n
    assert as_of == expected["as_of"]
    assert by_month == expected["by_month"]
    assert by_plant == expected["by_plant"]
    assert nov == expected["november_by_plant"]
    assert reasons["any"] == sum(expected["not_evaluated_by_reason"].values())


def test_us140_not_evaluated_names_the_missing_property_and_zero_is_a_value(truth, wms):
    for rule in truth["rules"]:
        reasons = rule["not_evaluated_by_reason"]
        if rule["as_of"]["not_evaluated"]:
            assert list(reasons) == [rule["not_evaluated_when"]], rule["name"]
            assert rule["not_evaluated_when"].endswith(" is empty"), rule["name"]
        else:
            assert reasons == {}, rule["name"]
    invoice = next(r for r in truth["rules"] if r["id"] == "R12")
    assert invoice["sources"] == ["fin", "erp"]
    zero, empty, lines = my_rows(
        wms,
        "SELECT SUM(menge_geliefert = 0), SUM(menge_geliefert IS NULL), COUNT(*) FROM wareneingang_position",
    )[0]
    assert zero > 0 and empty > 0
    rejected = next(r for r in truth["rules"] if r["id"] == "R10")
    assert rejected["as_of"]["not_evaluated"] == empty
    assert rejected["as_of"]["evaluated"] == lines - empty
    rate = next(m for m in truth["metrics"] if m["id"] == "M07")
    assert sum(v["excluded"] for v in rate["values"] if v["plant"] is None) == empty


def test_us140_first_day_rule_and_metric_figures(truth):
    rule = next(r for r in truth["rules"] if r["name"] == "Late delivery")
    assert rule["by_month"]["2026-11"] == {"evaluated": 2406, "matches": 130, "no_match": 2276, "not_evaluated": 74}
    metric = next(m for m in truth["metrics"] if m["name"] == "On-time delivery rate")
    assert metric["first_day_window"] == {
        "period": "2026-11-01..2026-11-25",
        "on_time": 2276,
        "deliveries": 2406,
        "excluded": 74,
        "value": "94.6",
    }
    october = next(v for v in metric["values"] if v["month"] == "2026-10" and v["plant"] is None)
    assert october["value"] == "93.9"
    blocked = next(r for r in truth["rules"] if r["name"] == "Blocked supplier")
    assert blocked["as_of"]["matches"] == 14


@pytest.mark.parametrize("metric_id", METRIC_IDS)
def test_us140_reference_metric_values_equal_the_truth_file(metric_id, truth, erp, fin, wms):
    expected = next(m for m in truth["metrics"] if m["id"] == metric_id)
    rows = metric_values(metric_id, erp, fin, wms)
    plant_rows: dict = {}
    months: dict = {}
    without_plant: dict = {}
    for month, plant, num, den, excluded in rows:
        num, den = _dec(num), _dec(den)
        m = months.setdefault(month, [Decimal(0), Decimal(0), 0])
        m[0] += num
        m[1] += den
        m[2] += int(excluded)
        if plant is None:
            # Counted in the month total, absent from the breakdown by plant.
            without_plant[month] = den
            continue
        plant_rows[(month, plant)] = (num, den, int(excluded))
    for v in expected["values"]:
        if v["plant"] is None:
            num, den, excluded = months[v["month"]]
        else:
            num, den, excluded = plant_rows[(v["month"], v["plant"])]
        assert (_dec(v["numerator"]), _dec(v["denominator"])) == (num, den), (v["month"], v["plant"])
        assert v["excluded"] == excluded, (v["month"], v["plant"])
    assert {v["month"] for v in expected["values"]} == set(months)
    assert {(v["month"], v["plant"]) for v in expected["values"] if v["plant"]} == set(plant_rows)
    totals = {v["month"]: v["without_plant"] for v in expected["values"] if v["plant"] is None}
    if metric_id == "M09":
        # The denominator of a credit-note row is its count of credit notes.
        assert totals == {m: int(without_plant.get(m, 0)) for m in totals}
        assert sum(totals.values()) > 0, "credit notes of deleted invoices are planted"
    else:
        assert set(totals.values()) == {0} and without_plant == {}


# proves: US-140/C1
def test_us140_defects_equal_the_truth_file(truth, erp, fin, wms):
    d = truth["defects"]
    missing, total = pg_rows(
        erp, "SELECT count(*) FILTER (WHERE promised_date IS NULL), count(*) FROM purchasing.po_header"
    )[0]
    assert (missing, total) == (d["missing_promised_dates"]["missing"], d["missing_promised_dates"]["rows"])
    assert d["missing_promised_dates"]["missing_rate"] == "3.0"
    groups = pg_rows(
        erp,
        "SELECT vat_no, count(*), count(DISTINCT vnd_nm) FROM masterdata.vendor GROUP BY vat_no HAVING count(*) > 1",
    )
    assert len(groups) == d["duplicate_suppliers"]["groups"]
    assert sum(n for _, n, _ in groups) == d["duplicate_suppliers"]["rows_in_groups"]
    assert all(n == names for _, n, names in groups), "a duplicate shares its name: it is no name variant"
    orphans = tds_rows(
        fin,
        "SELECT COUNT(*) FROM dbo.invoice_line l WHERE NOT EXISTS "
        "(SELECT 1 FROM dbo.invoice i WHERE i.invoice_id = l.invoice_id)",
    )[0][0]
    assert orphans == d["orphan_invoice_lines"]["orphan_lines"]
    stale = pg_rows(erp, "SELECT to_char(max(chg_ts), 'YYYY-MM-DD HH24:MI:SS') FROM masterdata.mat_price_hist")[0][0]
    assert stale == d["stale_table"]["last_change"]
    assert d["stale_table"]["days_before_as_of"] > 365
    dups = my_rows(wms, "SELECT we_nr, COUNT(*) FROM wareneingang GROUP BY we_nr HAVING COUNT(*) > 1")
    assert len(dups) == d["non_unique_key"]["duplicated_values"]
    assert sum(n for _, n in dups) == d["non_unique_key"]["rows_with_duplicated_values"]
    types = dict(
        pg_rows(
            erp,
            """SELECT table_name || '.' || column_name, data_type FROM information_schema.columns
                                 WHERE (table_name, column_name) IN
                                   (('goods_receipt', 'po_ref'), ('po_header', 'po_id'))""",
        )
    )
    assert types == {"goods_receipt.po_ref": "character varying", "po_header.po_id": "bigint"}
    matched = pg_rows(
        erp, "SELECT count(*) FROM logistics.goods_receipt g JOIN purchasing.po_header o ON o.po_id::text = g.po_ref"
    )[0][0]
    assert matched == d["mismatched_join_types"]["matching_after_cast"]


def test_us140_process_figures_equal_the_truth_file(truth, erp):
    for period in truth["processes"]["purchase_to_delivery"]["periods"]:
        lo, hi = period["from"], period["to"]
        window = f"chg_ts >= TIMESTAMP '{lo}' AND chg_ts < TIMESTAMP '{hi}'"
        records = pg_rows(erp, f"SELECT count(DISTINCT po_id) FROM purchasing.po_status_hist WHERE {window}")[0][0]
        assert records == period["records_in_period"]
        trans = pg_rows(
            erp,
            f"""SELECT old_st, new_st, count(*),
                  percentile_cont(0.5) WITHIN GROUP (ORDER BY secs)
                FROM (SELECT old_st, new_st, chg_ts, extract(epoch FROM chg_ts - lag(chg_ts) OVER
                        (PARTITION BY po_id ORDER BY chg_ts, hist_id)) AS secs FROM purchasing.po_status_hist) t
                WHERE old_st IS NOT NULL AND {window} GROUP BY 1, 2""",
        )
        names = config.PO_STATE_NAMES
        got = {(names[a], names[b]): (n, _round(_dec(m), 1)) for a, b, n, m in trans}
        want = {(t["from"], t["to"]): (t["records"], t["median_duration_seconds"]) for t in period["transitions"]}
        assert got == want, period["period"]
        deviating = pg_rows(
            erp,
            f"""SELECT count(DISTINCT po_id) FROM purchasing.po_status_hist WHERE
                   ((old_st = 'SE' AND new_st = 'AP') OR (old_st = 'CR' AND new_st = 'SE')) AND {window}""",
        )[0][0]
        assert deviating == period["records_with_deviation"]
        conformance = _round(_dec(records - deviating) * 100 / records, 1)
        assert conformance == period["conformance"]
        states = dict(
            pg_rows(
                erp,
                f"""SELECT st, count(*) FROM (SELECT DISTINCT ON (po_id) po_id, new_st AS st
                  FROM purchasing.po_status_hist WHERE chg_ts < TIMESTAMP '{hi}'
                  ORDER BY po_id, chg_ts DESC, hist_id DESC) x GROUP BY st""",
            )
        )
        assert {names[k]: states.get(k, 0) for k in config.PO_STATES} == period["purchase_order_states_at_end"]
    november = truth["processes"]["purchase_to_delivery"]["periods"][-1]
    assert [d["records"] for d in november["deviations"]] == [config.NOV_REWORK, config.NOV_SKIPPED]


def test_us140_planted_patterns_equal_the_truth_file(truth, erp):
    rows = pg_rows(
        erp,
        """SELECT c.po_id IS NOT NULL, count(*),
                             count(*) FILTER (WHERE d.received_date > o.promised_date)
                           FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
                           LEFT JOIN (SELECT DISTINCT po_id FROM purchasing.po_confirmation) c ON c.po_id = o.po_id
                           WHERE d.received_date IS NOT NULL AND o.promised_date IS NOT NULL GROUP BY 1""",
    )
    got = {confirmed: (n, late) for confirmed, n, late in rows}
    p = truth["patterns"]["late_when_never_confirmed"]
    assert got[True] == (p["confirmed"]["deliveries"], p["confirmed"]["late"])
    assert got[False] == (p["never_confirmed"]["deliveries"], p["never_confirmed"]["late"])
    assert Decimal(p["rate_ratio"]) > 3, "the planted pattern is strong"
    groups = pg_rows(
        erp,
        """WITH s AS (SELECT po_id, min(chg_ts) AS t FROM purchasing.po_status_hist
                                        WHERE new_st = 'SE' GROUP BY po_id)
                             SELECT o.pgrp_cd, count(*), count(*) FILTER (WHERE a.appr_ts > s.t)
                             FROM purchasing.po_approval a JOIN purchasing.po_header o ON o.po_id = a.po_id
                             JOIN s ON s.po_id = a.po_id WHERE a.appr_lvl = 2 GROUP BY 1""",
    )
    want = {
        g["group"]: (g["orders"], g["after_sending"])
        for g in truth["patterns"]["second_approval_after_sending"]["by_purchasing_group"]
    }
    assert {g: (n, a) for g, n, a in groups} == want


def test_us140_noise_is_within_chance(truth, erp):
    rows = pg_rows(
        erp,
        """SELECT extract(isodow FROM d.received_date)::int, count(*),
                             count(*) FILTER (WHERE d.received_date > o.promised_date)
                           FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
                           WHERE d.plant_id = 'P600' AND o.promised_date IS NOT NULL
                             AND d.received_date >= DATE '2026-09-01' AND d.received_date < DATE '2026-10-01'
                             AND extract(isodow FROM d.received_date) <= 5 GROUP BY 1 ORDER BY 1""",
    )
    noise = truth["noise"]["weekday_late_rate"]
    assert [(n, late) for _, n, late in rows] == [(w["deliveries"], w["late"]) for w in noise["by_weekday"]]
    total = sum(n for _, n, _ in rows)
    rate = sum(lt for _, _, lt in rows) / total
    chi = sum((obs - exp) ** 2 / exp for _, n, lt in rows for obs, exp in ((lt, n * rate), (n - lt, n * (1 - rate))))
    p = math.exp(-chi / 2) * (1 + chi / 2)
    assert f"{p:.3f}" == noise["p_value"]
    assert p > 0.05


def test_us140_query_history_holds_two_definitions_of_late_delivery(truth, erp):
    rows = pg_rows(
        erp,
        """SELECT s.query, s.calls, s.rows FROM pg_stat_statements s
                           JOIN pg_roles r ON r.oid = s.userid WHERE r.rolname = 'bi_report'
                             AND s.query ILIKE '%inbound_delivery%'""",
    )
    found = {("po_confirmation" in q): (calls, n) for q, calls, n in rows}
    by_promised, by_confirmed = truth["query_history"]["definitions"]
    assert found[False] == (by_promised["calls"], by_promised["calls"] * by_promised["rows_returned_each_call"])
    assert found[True] == (by_confirmed["calls"], by_confirmed["calls"] * by_confirmed["rows_returned_each_call"])
    assert by_promised["rows_returned_each_call"] != by_confirmed["rows_returned_each_call"]


def test_us140_row_level_security_figures_equal_the_truth_file(truth, erp):
    for person in truth["row_level_security"]["people"]:
        plant = person["plant"]
        on_time, evaluated, late = pg_rows(
            erp,
            f"""SELECT
              count(*) FILTER (WHERE d.received_date <= o.promised_date), count(*),
              count(*) FILTER (WHERE d.received_date > o.promised_date)
            FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
            WHERE d.plant_id = '{plant}' AND o.promised_date IS NOT NULL
              AND d.received_date >= DATE '2026-11-01' AND d.received_date < DATE '2026-12-01'""",
        )[0]
        open_orders = pg_rows(
            erp,
            f"""SELECT count(*) FROM purchasing.po_header WHERE plant_id = '{plant}'
                                       AND status IN ('CR', 'AP', 'SE', 'CF')""",
        )[0][0]
        expected = person["expected"]
        assert expected["On-time delivery rate, 1-25 Nov 2026"] == _round(_dec(on_time) * 100 / evaluated, 1)
        assert expected["Late delivery matches, 1-25 Nov 2026"] == late
        assert expected["Open purchase orders"] == open_orders


def test_us140_record_pages_equal_the_truth_file(truth, erp):
    for page in truth["records"]["suppliers"]:
        vid = page["key"]
        name, country = pg_rows(erp, f"SELECT vnd_nm, ctry_cd FROM masterdata.vendor WHERE vendor_id = {vid}")[0]
        assert (name, country) == (page["properties"]["Name"], page["properties"]["Country"])
        n, total = pg_rows(erp, f"SELECT count(*), sum(net_val) FROM purchasing.po_header WHERE vendor_id = {vid}")[0]
        assert (n, _round(_dec(total), 2)) == (
            page["related"]["Purchase orders"]["records"],
            page["related"]["Purchase orders"]["net_value_total"],
        )
    for page in truth["records"]["purchase_orders"]:
        po = page["key"]
        status, net = pg_rows(erp, f"SELECT status, net_val FROM purchasing.po_header WHERE po_id = {po}")[0]
        assert config.PO_STATE_NAMES[status] == page["properties"]["Order status"]
        assert _round(_dec(net), 2) == page["properties"]["Net value"]
        deliveries = pg_rows(
            erp, f"SELECT delivery_id FROM logistics.inbound_delivery WHERE po_id = {po} ORDER BY delivery_id"
        )
        assert [d[0] for d in deliveries] == [d["delivery_id"] for d in page["related"]["Inbound deliveries"]]


def test_us140_gaps_have_no_data_in_any_source(erp, fin, wms):
    pattern = ("payment", "paid", "zahlung", "claim", "vertragsstrafe")

    def hits(names):
        return [n for n in names if any(p in n.lower() for p in pattern)]

    pg_tables = [
        f"{s}.{t}"
        for s, t in pg_rows(
            erp,
            "SELECT table_schema, table_name FROM information_schema.tables "
            "WHERE table_schema NOT IN ('pg_catalog', 'information_schema')",
        )
    ]
    fin_tables = [r[0] for r in tds_rows(fin, "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES")]
    wms_tables = [
        r[0] for r in my_rows(wms, "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA = 'wms'")
    ]
    assert len(pg_tables) >= 132 and len(fin_tables) == 6 and len(wms_tables) == 6
    assert hits(pg_tables) == [] and hits(fin_tables) == [] and hits(wms_tables) == []


def test_us140_scripted_state_changes_give_the_counts_of_the_truth_file(truth, generated, loaded):
    con = pg_admin("erp")
    try:
        con.run("START TRANSACTION")
        for statement in (generated / "scripts" / "state_changes.sql").read_text("utf-8").splitlines():
            if statement.strip():
                con.run(statement)
                assert con.row_count == 1, statement
        po = dict(con.run("SELECT status, count(*) FROM purchasing.po_header GROUP BY 1"))
        dl = dict(con.run("SELECT status, count(*) FROM logistics.inbound_delivery GROUP BY 1"))
    finally:
        con.run("ROLLBACK")
        con.close()
    sc = truth["state_changes"]
    assert {config.PO_STATE_NAMES[k]: v for k, v in po.items()} == sc["purchase_order_states_after"]
    assert {config.DELIVERY_STATE_NAMES[k]: v for k, v in dl.items()} == sc["inbound_delivery_states_after"]


def test_us140_schema_change_script_applies_and_names_its_impact(truth, generated, loaded):
    con = pg_admin("erp")
    try:
        con.run("START TRANSACTION")
        for statement in (generated / "scripts" / "schema_change.sql").read_text("utf-8").splitlines():
            if statement.strip():
                con.run(statement)
        dropped = con.run(
            "SELECT count(*) FROM information_schema.columns WHERE table_name = 'vendor' "
            "AND column_name = 'cert_exp_dt'"
        )[0][0]
        retyped = con.run(
            "SELECT data_type FROM information_schema.columns WHERE table_name = 'inbound_delivery' "
            "AND column_name = 'quantity'"
        )[0][0]
        renamed = con.run("SELECT count(*) FROM information_schema.tables WHERE table_name = 'po_conf'")[0][0]
    finally:
        con.run("ROLLBACK")
        con.close()
    assert (dropped, retyped, renamed) == (0, "character varying", 1)
    impacts = {c["kind"]: c["impact"] for c in truth["schema_changes"]["changes"]}
    assert "Supplier certificate expired" in impacts["drop column"]["rules"]
    assert impacts["rename table"]["metrics"] == ["Confirmation rate"]
