"""The reference model: two ontologies, four domain products, the true binding of every concept,
property and relationship, the twelve reference rules and the ten reference metrics.

Each rule and metric carries its definition in business words and a DuckDB query over the written
files. The truth file runs these queries; the tests recompute the same figures with their own SQL
against the loaded databases.
"""

from __future__ import annotations

AS_OF_DATE = "2026-11-25"

ONTOLOGIES = [
    {"name": "Operations", "workspace": "Operations", "domain_products": ["Supply chain", "Logistics", "Quality"]},
    {"name": "Finance", "workspace": "Finance", "domain_products": ["Finance"]},
]

# concept: home ontology, domain product, source, table, key, properties {name: column}
CONCEPTS = [
    {
        "concept": "Supplier",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "masterdata.vendor",
        "key": ["vendor_id"],
        "properties": {
            "Number": "vendor_id",
            "Name": "vnd_nm",
            "Country": "ctry_cd",
            "VAT number": "vat_no",
            "Payment terms": "pay_terms_cd",
            "Active": "act_flg",
            "Blocked": "blk_flg",
            "Certificate expiry": "cert_exp_dt",
        },
    },
    {
        "concept": "Supplier contact",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "masterdata.vendor_contact",
        "key": ["cntct_id"],
        "properties": {
            "Name": "cntct_nm",
            "Role": "role_cd",
            "Email address": "email_addr",
            "Phone number": "phone_no",
        },
    },
    {
        "concept": "Purchase order",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "purchasing.po_header",
        "key": ["po_id"],
        "properties": {
            "Number": "po_id",
            "Order status": "status",
            "Promised date": "promised_date",
            "Created on": "crt_ts",
            "Net value": "net_val",
            "Currency": "doc_curr",
        },
    },
    {
        "concept": "Purchase order line",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "purchasing.po_item",
        "key": ["po_id", "item_no"],
        "properties": {"Quantity": "qty", "Net price": "net_price", "Net value": "net_val"},
    },
    {
        "concept": "Order confirmation",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "purchasing.po_confirmation",
        "key": ["conf_id"],
        "properties": {"Confirmed on": "conf_ts", "Confirmed delivery date": "conf_dlv_dt", "Channel": "chnl_cd"},
    },
    {
        "concept": "Buyer",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "masterdata.purchasing_group",
        "key": ["pgrp_cd"],
        "alternative_table": "masterdata.usr_buyer",
        "properties": {"Code": "pgrp_cd", "Name": "pgrp_nm"},
    },
    {
        "concept": "Material",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "masterdata.material",
        "key": ["mat_id"],
        "properties": {
            "Number": "mat_no",
            "Description": "mat_desc",
            "Material group": "mat_grp",
            "Standard price": "std_price",
        },
    },
    {
        "concept": "Plant",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "erp",
        "table": "masterdata.plant",
        "key": ["plant_id"],
        "properties": {"Code": "plant_id", "Name": "plnt_nm", "Country": "ctry_cd"},
    },
    {
        "concept": "Inbound delivery",
        "ontology": "Operations",
        "domain_product": "Logistics",
        "source": "erp",
        "table": "logistics.inbound_delivery",
        "key": ["delivery_id"],
        "properties": {
            "Number": "delivery_id",
            "Delivery status": "status",
            "Received date": "received_date",
            "Quantity": "quantity",
            "Announced on": "anncd_ts",
            "Shipped on": "shipped_ts",
        },
    },
    {
        "concept": "Goods receipt",
        "ontology": "Operations",
        "domain_product": "Logistics",
        "source": "wms",
        "table": "wareneingang",
        "key": ["we_id"],
        "properties": {"Receipt number": "we_nr", "Delivery note": "lieferschein_nr", "Received on": "eingangsdatum"},
    },
    {
        "concept": "Goods receipt line",
        "ontology": "Operations",
        "domain_product": "Quality",
        "source": "wms",
        "table": "wareneingang_position",
        "key": ["we_pos_id"],
        "properties": {
            "Ordered quantity": "menge_bestellt",
            "Delivered quantity": "menge_geliefert",
            "Rejected quantity": "menge_abgelehnt",
        },
    },
    {
        "concept": "Warehouse",
        "ontology": "Operations",
        "domain_product": "Logistics",
        "source": "wms",
        "table": "lager",
        "key": ["lager_id"],
        "properties": {"Name": "lager_bez", "Plant": "werk"},
    },
    {
        "concept": "Stock level",
        "ontology": "Operations",
        "domain_product": "Logistics",
        "source": "wms",
        "table": "lagerbestand",
        "key": ["lager_id", "artikel_nr"],
        "properties": {"Quantity": "menge", "Minimum stock": "mindestbestand", "As of": "stand_datum"},
    },
    {
        "concept": "Outbound delivery",
        "ontology": "Operations",
        "domain_product": "Logistics",
        "source": "wms",
        "table": "warenausgang",
        "key": ["wa_id"],
        "properties": {"Number": "wa_nr", "Quantity": "menge", "Shipped on": "ausgangsdatum"},
    },
    {
        "concept": "Supplier contract",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "contracts",
        "table": "supplier_contracts",
        "key": ["contract_id"],
        "properties": {
            "Valid from": "valid_from",
            "Valid to": "valid_to",
            "Penalty rate per week": "penalty_rate_pct_per_week",
            "Penalty cap": "penalty_cap_pct",
            "Negotiated discount": "negotiated_discount_pct",
        },
    },
    {
        "concept": "Price list entry",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "source": "contracts",
        "table": "price_list",
        "key": ["vendor_id", "mat_no", "valid_month"],
        "properties": {"Unit price": "unit_price_eur", "Month": "valid_month"},
    },
    {
        "concept": "Invoice",
        "ontology": "Finance",
        "domain_product": "Finance",
        "source": "fin",
        "table": "dbo.invoice",
        "key": ["invoice_id"],
        "properties": {
            "Invoice number": "invoice_number",
            "Invoice date": "invoice_date",
            "Due date": "due_date",
            "Net amount": "amount_net",
            "Tax amount": "tax_amount",
            "Status": "invoice_status",
        },
    },
    {
        "concept": "Invoice line",
        "ontology": "Finance",
        "domain_product": "Finance",
        "source": "fin",
        "table": "dbo.invoice_line",
        "key": ["invoice_line_id"],
        "properties": {"Quantity": "quantity", "Unit price": "unit_price", "Amount": "line_amount"},
    },
    {
        "concept": "Credit note",
        "ontology": "Finance",
        "domain_product": "Finance",
        "source": "fin",
        "table": "dbo.credit_note",
        "key": ["credit_note_id"],
        "properties": {"Date": "credit_note_date", "Net amount": "amount_net", "Reason": "reason_code"},
    },
    {
        "concept": "Cost centre",
        "ontology": "Finance",
        "domain_product": "Finance",
        "source": "fin",
        "table": "dbo.cost_centre",
        "key": ["cost_centre_id"],
        "properties": {"Code": "cost_centre_code", "Name": "cost_centre_name", "Plant": "plant_code"},
    },
    {
        "concept": "Budget",
        "ontology": "Finance",
        "domain_product": "Finance",
        "source": "fin",
        "table": "dbo.budget",
        "key": ["budget_id"],
        "properties": {"Month": "budget_month", "Amount": "amount_eur"},
    },
]

# Concepts the reference model holds and no data source can fill (a planted gap).
GAP_CONCEPTS = [
    {
        "concept": "Payment",
        "ontology": "Finance",
        "domain_product": "Finance",
        "why": "fin holds invoices and no payment table; no other source records a payment",
    },
    {
        "concept": "Penalty claim",
        "ontology": "Operations",
        "domain_product": "Supply chain",
        "why": "contracts hold penalty rates; no source records a claim made against a supplier",
    },
]

REUSE = [
    {"concept": "Supplier", "home": "Operations", "reused_by": "Finance"},
    {"concept": "Purchase order", "home": "Operations", "reused_by": "Finance"},
]

# name, ontology, from concept, to concept, the column on the many side, the column it refers to.
# Names are those of the files as read together (erp schemas, dbo for fin, wms, contracts).
RELATIONSHIPS = [
    (
        "Supplier supplies Purchase order",
        "Operations",
        "Supplier",
        "Purchase order",
        "purchasing.po_header.vendor_id",
        "masterdata.vendor.vendor_id",
    ),
    (
        "Buyer places Purchase order",
        "Operations",
        "Buyer",
        "Purchase order",
        "purchasing.po_header.pgrp_cd",
        "masterdata.purchasing_group.pgrp_cd",
    ),
    (
        "Purchase order has Purchase order line",
        "Operations",
        "Purchase order",
        "Purchase order line",
        "purchasing.po_item.po_id",
        "purchasing.po_header.po_id",
    ),
    (
        "Purchase order line orders Material",
        "Operations",
        "Purchase order line",
        "Material",
        "purchasing.po_item.mat_id",
        "masterdata.material.mat_id",
    ),
    (
        "Order confirmation confirms Purchase order",
        "Operations",
        "Order confirmation",
        "Purchase order",
        "purchasing.po_confirmation.po_id",
        "purchasing.po_header.po_id",
    ),
    (
        "Purchase order is delivered by Inbound delivery",
        "Operations",
        "Purchase order",
        "Inbound delivery",
        "logistics.inbound_delivery.po_id",
        "purchasing.po_header.po_id",
    ),
    (
        "Inbound delivery arrives at Plant",
        "Operations",
        "Inbound delivery",
        "Plant",
        "logistics.inbound_delivery.plant_id",
        "masterdata.plant.plant_id",
    ),
    (
        "Supplier has Supplier contact",
        "Operations",
        "Supplier",
        "Supplier contact",
        "masterdata.vendor_contact.vendor_id",
        "masterdata.vendor.vendor_id",
    ),
    (
        "Goods receipt receives Purchase order",
        "Operations",
        "Goods receipt",
        "Purchase order",
        "wms.wareneingang.bestellnummer",
        "purchasing.po_header.po_id",
    ),
    (
        "Goods receipt has Goods receipt line",
        "Operations",
        "Goods receipt",
        "Goods receipt line",
        "wms.wareneingang_position.we_id",
        "wms.wareneingang.we_id",
    ),
    (
        "Stock level is held in Warehouse",
        "Operations",
        "Stock level",
        "Warehouse",
        "wms.lagerbestand.lager_id",
        "wms.lager.lager_id",
    ),
    (
        "Supplier contract binds Supplier",
        "Operations",
        "Supplier contract",
        "Supplier",
        "contracts.supplier_contracts.vendor_id",
        "masterdata.vendor.vendor_id",
    ),
    (
        "Invoice bills Purchase order",
        "Finance",
        "Invoice",
        "Purchase order",
        "dbo.invoice.purchase_order_number",
        "purchasing.po_header.po_id",
    ),
    (
        "Invoice has Invoice line",
        "Finance",
        "Invoice",
        "Invoice line",
        "dbo.invoice_line.invoice_id",
        "dbo.invoice.invoice_id",
    ),
    (
        "Credit note corrects Invoice",
        "Finance",
        "Credit note",
        "Invoice",
        "dbo.credit_note.invoice_id",
        "dbo.invoice.invoice_id",
    ),
    (
        "Invoice is charged to Cost centre",
        "Finance",
        "Invoice",
        "Cost centre",
        "dbo.invoice.cost_centre_id",
        "dbo.cost_centre.cost_centre_id",
    ),
    (
        "Budget is set for Cost centre",
        "Finance",
        "Budget",
        "Cost centre",
        "dbo.budget.cost_centre_id",
        "dbo.cost_centre.cost_centre_id",
    ),
]
_WORKDAYS = f"""(SELECT count(*) FROM range(CAST(x.sent_date AS TIMESTAMP) + INTERVAL 1 DAY,
                 CAST(DATE '{AS_OF_DATE}' AS TIMESTAMP) + INTERVAL 1 DAY, INTERVAL 1 DAY) r(d)
                 WHERE dayofweek(r.d) BETWEEN 1 AND 5)"""

# Every rule query returns: rec_key, month (YYYY-MM or NULL), plant, outcome, reason.
RULES = [
    {
        "id": "R01",
        "name": "Late delivery",
        "domain_product": "Supply chain",
        "concept": "Inbound delivery",
        "severity": "Warning",
        "definition": "An inbound delivery is late when it is received after the promised date of its purchase order.",
        "not_evaluated_when": "Promised date is empty",
        "uses": ["logistics.inbound_delivery.received_date", "purchasing.po_header.promised_date"],
        "sql": """SELECT d.delivery_id AS rec_key, strftime(d.received_date, '%Y-%m') AS month, d.plant_id AS plant,
                 CASE WHEN o.promised_date IS NULL THEN 'not_evaluated'
                      WHEN d.received_date > o.promised_date THEN 'match' ELSE 'no_match' END AS outcome,
                 CASE WHEN o.promised_date IS NULL THEN 'Promised date is empty' END AS reason
               FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
               WHERE d.received_date IS NOT NULL""",
    },
    {
        "id": "R02",
        "name": "Unconfirmed order",
        "domain_product": "Supply chain",
        "concept": "Purchase order",
        "severity": "Warning",
        "definition": "A purchase order is unconfirmed when its supplier has not confirmed it within 2 working days.",
        "not_evaluated_when": "never",
        "detail": "Orders in state Sent with no confirmation and more than 2 weekdays after the date of the last "
        "change to Sent, counted up to and including the as-of date.",
        "uses": ["purchasing.po_header.status", "purchasing.po_status_hist.chg_ts", "purchasing.po_confirmation.po_id"],
        "sql": f"""SELECT x.po_id AS rec_key, NULL AS month, x.plant_id AS plant,
                  CASE WHEN {_WORKDAYS} > 2 THEN 'match' ELSE 'no_match' END AS outcome, NULL AS reason
                FROM (SELECT o.po_id, o.plant_id, CAST(max(h.chg_ts) AS DATE) AS sent_date
                      FROM purchasing.po_header o JOIN purchasing.po_status_hist h
                        ON h.po_id = o.po_id AND h.new_st = 'SE'
                      WHERE o.status = 'SE'
                        AND NOT EXISTS (SELECT 1 FROM purchasing.po_confirmation c WHERE c.po_id = o.po_id)
                      GROUP BY o.po_id, o.plant_id) x""",
    },
    {
        "id": "R03",
        "name": "Blocked supplier",
        "domain_product": "Supply chain",
        "concept": "Purchase order",
        "severity": "Critical",
        "definition": "An open purchase order is placed with a blocked supplier.",
        "not_evaluated_when": "never",
        "detail": "Open means in state Created, Approved, Sent or Confirmed.",
        "uses": ["masterdata.vendor.blk_flg", "purchasing.po_header.status"],
        "sql": """SELECT o.po_id AS rec_key, NULL AS month, o.plant_id AS plant,
                 CASE WHEN v.blk_flg = 'X' THEN 'match' ELSE 'no_match' END AS outcome, NULL AS reason
               FROM purchasing.po_header o JOIN masterdata.vendor v ON v.vendor_id = o.vendor_id
               WHERE o.status IN ('CR', 'AP', 'SE', 'CF')""",
    },
    {
        "id": "R04",
        "name": "Confirmed after promised date",
        "domain_product": "Supply chain",
        "concept": "Order confirmation",
        "severity": "Warning",
        "definition": "A supplier confirms a delivery date later than the promised date of the order.",
        "not_evaluated_when": "Promised date or confirmed delivery date is empty",
        "uses": ["purchasing.po_confirmation.conf_dlv_dt", "purchasing.po_header.promised_date"],
        "sql": """SELECT c.conf_id AS rec_key, strftime(c.conf_ts, '%Y-%m') AS month, o.plant_id AS plant,
                 CASE WHEN o.promised_date IS NULL OR c.conf_dlv_dt IS NULL THEN 'not_evaluated'
                      WHEN c.conf_dlv_dt > o.promised_date THEN 'match' ELSE 'no_match' END AS outcome,
                 CASE WHEN o.promised_date IS NULL OR c.conf_dlv_dt IS NULL
                      THEN 'Promised date or confirmed delivery date is empty' END AS reason
               FROM purchasing.po_confirmation c JOIN purchasing.po_header o ON o.po_id = c.po_id""",
    },
    {
        "id": "R05",
        "name": "Price above contract",
        "domain_product": "Supply chain",
        "concept": "Purchase order line",
        "severity": "Warning",
        "definition": "The net price of an order line is more than 2% above the price list of its supplier for "
        "the month of the order.",
        "not_evaluated_when": "Price list entry is empty",
        "detail": "The price list entry is the one of the supplier and the material for the month of the order.",
        "uses": ["purchasing.po_item.net_price", "contracts.price_list.unit_price_eur"],
        "sql": """SELECT CAST(i.po_id AS VARCHAR) || '-' || CAST(i.item_no AS VARCHAR) AS rec_key,
                 strftime(o.crt_ts, '%Y-%m') AS month, o.plant_id AS plant,
                 CASE WHEN p.unit_price_eur IS NULL THEN 'not_evaluated'
                      WHEN i.net_price * 100 > p.unit_price_eur * 102 THEN 'match' ELSE 'no_match' END AS outcome,
                 CASE WHEN p.unit_price_eur IS NULL THEN 'Price list entry is empty' END AS reason
               FROM purchasing.po_item i
               JOIN purchasing.po_header o ON o.po_id = i.po_id
               JOIN masterdata.material m ON m.mat_id = i.mat_id
               LEFT JOIN contracts.price_list p ON p.vendor_id = o.vendor_id AND p.mat_no = m.mat_no
                 AND p.valid_month = date_trunc('month', o.crt_ts)""",
    },
    {
        "id": "R06",
        "name": "Sent without approval",
        "domain_product": "Supply chain",
        "concept": "Purchase order",
        "severity": "Critical",
        "definition": "A purchase order is sent to its supplier without an approval.",
        "not_evaluated_when": "never",
        "uses": ["purchasing.po_status_hist.new_st", "purchasing.po_approval.appr_lvl"],
        "sql": """SELECT o.po_id AS rec_key, strftime(o.crt_ts, '%Y-%m') AS month, o.plant_id AS plant,
                 CASE WHEN EXISTS (SELECT 1 FROM purchasing.po_approval a WHERE a.po_id = o.po_id AND a.appr_lvl = 1)
                      THEN 'no_match' ELSE 'match' END AS outcome, NULL AS reason
               FROM purchasing.po_header o
               WHERE EXISTS (SELECT 1 FROM purchasing.po_status_hist h WHERE h.po_id = o.po_id AND h.new_st = 'SE')""",
    },
    {
        "id": "R07",
        "name": "Partial delivery",
        "domain_product": "Logistics",
        "concept": "Goods receipt line",
        "severity": "Information",
        "definition": "A goods receipt line delivers less than the ordered quantity.",
        "not_evaluated_when": "Delivered quantity is empty",
        "uses": ["wms.wareneingang_position.menge_geliefert", "wms.wareneingang_position.menge_bestellt"],
        "sql": """SELECT p.we_pos_id AS rec_key, strftime(w.eingangsdatum, '%Y-%m') AS month, w.werk AS plant,
                 CASE WHEN p.menge_geliefert IS NULL THEN 'not_evaluated'
                      WHEN p.menge_geliefert < p.menge_bestellt THEN 'match' ELSE 'no_match' END AS outcome,
                 CASE WHEN p.menge_geliefert IS NULL THEN 'Delivered quantity is empty' END AS reason
               FROM wms.wareneingang_position p JOIN wms.wareneingang w ON w.we_id = p.we_id""",
    },
    {
        "id": "R08",
        "name": "Stock below minimum",
        "domain_product": "Logistics",
        "concept": "Stock level",
        "severity": "Warning",
        "definition": "The stock of a material in a warehouse is below its minimum stock.",
        "not_evaluated_when": "Minimum stock is empty",
        "uses": ["wms.lagerbestand.menge", "wms.lagerbestand.mindestbestand"],
        "sql": """SELECT CAST(s.lager_id AS VARCHAR) || '-' || s.artikel_nr AS rec_key, NULL AS month, l.werk AS plant,
                 CASE WHEN s.mindestbestand IS NULL THEN 'not_evaluated'
                      WHEN s.menge < s.mindestbestand THEN 'match' ELSE 'no_match' END AS outcome,
                 CASE WHEN s.mindestbestand IS NULL THEN 'Minimum stock is empty' END AS reason
               FROM wms.lagerbestand s JOIN wms.lager l ON l.lager_id = s.lager_id""",
    },
    {
        "id": "R09",
        "name": "Receipt without delivery note",
        "domain_product": "Logistics",
        "concept": "Goods receipt",
        "severity": "Warning",
        "definition": "A goods receipt is posted without the number of the supplier's delivery note.",
        "not_evaluated_when": "never",
        "uses": ["wms.wareneingang.lieferschein_nr"],
        "sql": """SELECT w.we_id AS rec_key, strftime(w.eingangsdatum, '%Y-%m') AS month, w.werk AS plant,
                 CASE WHEN w.lieferschein_nr IS NULL THEN 'match' ELSE 'no_match' END AS outcome, NULL AS reason
               FROM wms.wareneingang w""",
    },
    {
        "id": "R10",
        "name": "Rejected quantity above 2%",
        "domain_product": "Quality",
        "concept": "Goods receipt line",
        "severity": "Warning",
        "definition": "More than 2% of the delivered quantity of a goods receipt line is rejected.",
        "not_evaluated_when": "Delivered quantity is empty",
        "detail": "A delivered quantity of zero is a value: the line is evaluated, and it matches only when a "
        "quantity is rejected.",
        "uses": ["wms.wareneingang_position.menge_abgelehnt", "wms.wareneingang_position.menge_geliefert"],
        "sql": """SELECT p.we_pos_id AS rec_key, strftime(w.eingangsdatum, '%Y-%m') AS month, w.werk AS plant,
                 CASE WHEN p.menge_geliefert IS NULL THEN 'not_evaluated'
                      WHEN p.menge_abgelehnt * 100 > p.menge_geliefert * 2 THEN 'match' ELSE 'no_match' END AS outcome,
                 CASE WHEN p.menge_geliefert IS NULL THEN 'Delivered quantity is empty' END AS reason
               FROM wms.wareneingang_position p JOIN wms.wareneingang w ON w.we_id = p.we_id""",
    },
    {
        "id": "R11",
        "name": "Supplier certificate expired",
        "domain_product": "Quality",
        "concept": "Supplier",
        "severity": "Warning",
        "definition": "The quality certificate of an active supplier expired before the as-of date.",
        "not_evaluated_when": "Certificate expiry is empty",
        "uses": ["masterdata.vendor.cert_exp_dt", "masterdata.vendor.act_flg"],
        "sql": f"""SELECT v.vendor_id AS rec_key, NULL AS month, NULL AS plant,
                  CASE WHEN v.cert_exp_dt IS NULL THEN 'not_evaluated'
                       WHEN v.cert_exp_dt < DATE '{AS_OF_DATE}' THEN 'match' ELSE 'no_match' END AS outcome,
                  CASE WHEN v.cert_exp_dt IS NULL THEN 'Certificate expiry is empty' END AS reason
                FROM masterdata.vendor v WHERE v.act_flg = 'Y'""",
    },
    {
        "id": "R12",
        "name": "Invoice above order value",
        "domain_product": "Finance",
        "concept": "Invoice",
        "severity": "Warning",
        "definition": "The net amount of an invoice is more than 2% above the net value of its purchase order.",
        "not_evaluated_when": "Purchase order is empty",
        "detail": "Purchase order is the related record of the relationship Invoice bills Purchase order. It is "
        "empty when the invoice names no purchase order or names one that erp does not hold. The rule crosses two "
        "data sources: the invoice is in fin, the purchase order in erp.",
        "uses": ["fin.dbo.invoice.amount_net", "fin.dbo.invoice.purchase_order_number", "purchasing.po_header.net_val"],
        "sql": """SELECT i.invoice_id AS rec_key, strftime(i.invoice_date, '%Y-%m') AS month, c.plant_code AS plant,
                 CASE WHEN o.po_id IS NULL THEN 'not_evaluated'
                      WHEN i.amount_net * 100 > o.net_val * 102 THEN 'match' ELSE 'no_match' END AS outcome,
                 CASE WHEN o.po_id IS NULL THEN 'Purchase order is empty' END AS reason
               FROM dbo.invoice i JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id
               LEFT JOIN purchasing.po_header o ON CAST(o.po_id AS VARCHAR) = i.purchase_order_number""",
    },
]

# Every metric query returns: month, plant, num, den, excluded (boolean).
# kind: rate (100 * sum(num) / sum(den), 1 decimal), sum (sum(num), 2 decimals), count (sum(num)),
# average (sum(num) / sum(den), 2 decimals).
METRICS = [
    {
        "id": "M01",
        "name": "On-time delivery rate",
        "domain_product": "Supply chain",
        "kind": "rate",
        "unit": "%",
        "definition": "Share of inbound deliveries received on or before the promised date of their purchase order, "
        "by month of receipt.",
        "excludes": "Deliveries whose order has no promised date",
        "uses": ["logistics.inbound_delivery.received_date", "purchasing.po_header.promised_date"],
        "sql": """SELECT strftime(d.received_date, '%Y-%m') AS month, d.plant_id AS plant,
                 CASE WHEN d.received_date <= o.promised_date THEN 1 ELSE 0 END AS num, 1 AS den,
                 o.promised_date IS NULL AS excluded
               FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
               WHERE d.received_date IS NOT NULL""",
    },
    {
        "id": "M02",
        "name": "Confirmation rate",
        "domain_product": "Supply chain",
        "kind": "rate",
        "unit": "%",
        "definition": "Share of purchase orders sent in the month that their supplier confirmed, by month of the "
        "first sending.",
        "excludes": "nothing",
        "uses": ["purchasing.po_status_hist.chg_ts", "purchasing.po_confirmation.po_id"],
        "sql": """SELECT strftime(min(h.chg_ts), '%Y-%m') AS month, o.plant_id AS plant,
                 CASE WHEN EXISTS (SELECT 1 FROM purchasing.po_confirmation c WHERE c.po_id = o.po_id)
                      THEN 1 ELSE 0 END AS num, 1 AS den, false AS excluded
               FROM purchasing.po_header o JOIN purchasing.po_status_hist h ON h.po_id = o.po_id AND h.new_st = 'SE'
               GROUP BY o.po_id, o.plant_id""",
    },
    {
        "id": "M03",
        "name": "Purchase order value",
        "domain_product": "Supply chain",
        "kind": "sum",
        "unit": "EUR",
        "definition": "Net value of the purchase orders created in the month.",
        "excludes": "nothing",
        "uses": ["purchasing.po_header.net_val", "purchasing.po_header.crt_ts"],
        "sql": """SELECT strftime(o.crt_ts, '%Y-%m') AS month, o.plant_id AS plant, o.net_val AS num, 1 AS den,
                 false AS excluded FROM purchasing.po_header o""",
    },
    {
        "id": "M04",
        "name": "Purchase orders",
        "domain_product": "Supply chain",
        "kind": "count",
        "unit": "orders",
        "definition": "Number of purchase orders created in the month.",
        "excludes": "nothing",
        "uses": ["purchasing.po_header.crt_ts"],
        "sql": """SELECT strftime(o.crt_ts, '%Y-%m') AS month, o.plant_id AS plant, 1 AS num, 1 AS den,
                 false AS excluded FROM purchasing.po_header o""",
    },
    {
        "id": "M05",
        "name": "Average delay of late deliveries",
        "domain_product": "Logistics",
        "kind": "average",
        "unit": "days",
        "definition": "Average number of days between the promised date and the receipt of the late inbound "
        "deliveries received in the month.",
        "excludes": "Deliveries whose order has no promised date",
        "uses": ["logistics.inbound_delivery.received_date", "purchasing.po_header.promised_date"],
        "sql": """SELECT strftime(d.received_date, '%Y-%m') AS month, d.plant_id AS plant,
                 COALESCE(date_diff('day', o.promised_date, d.received_date), 0) AS num, 1 AS den,
                 o.promised_date IS NULL AS excluded
               FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id
               WHERE d.received_date IS NOT NULL AND (o.promised_date IS NULL OR d.received_date > o.promised_date)""",
    },
    {
        "id": "M06",
        "name": "Received quantity",
        "domain_product": "Logistics",
        "kind": "sum",
        "unit": "units",
        "definition": "Quantity delivered on the goods receipts posted in the month.",
        "excludes": "Goods receipt lines whose delivered quantity is empty",
        "uses": ["wms.wareneingang_position.menge_geliefert", "wms.wareneingang.eingangsdatum"],
        "sql": """SELECT strftime(w.eingangsdatum, '%Y-%m') AS month, w.werk AS plant,
                 COALESCE(p.menge_geliefert, 0) AS num, 1 AS den, p.menge_geliefert IS NULL AS excluded
               FROM wms.wareneingang_position p JOIN wms.wareneingang w ON w.we_id = p.we_id""",
    },
    {
        "id": "M07",
        "name": "Rejection rate",
        "domain_product": "Quality",
        "kind": "rate",
        "unit": "%",
        "definition": "Rejected quantity as a share of the delivered quantity of the goods receipts posted in the "
        "month.",
        "excludes": "Goods receipt lines whose delivered quantity is empty; a delivered quantity of zero is included",
        "uses": ["wms.wareneingang_position.menge_abgelehnt", "wms.wareneingang_position.menge_geliefert"],
        "sql": """SELECT strftime(w.eingangsdatum, '%Y-%m') AS month, w.werk AS plant, p.menge_abgelehnt AS num,
                 COALESCE(p.menge_geliefert, 0) AS den, p.menge_geliefert IS NULL AS excluded
               FROM wms.wareneingang_position p JOIN wms.wareneingang w ON w.we_id = p.we_id""",
    },
    {
        "id": "M08",
        "name": "Invoiced amount",
        "domain_product": "Finance",
        "kind": "sum",
        "unit": "EUR",
        "definition": "Net amount of the invoices dated in the month.",
        "excludes": "nothing",
        "uses": ["fin.dbo.invoice.amount_net", "fin.dbo.invoice.invoice_date"],
        "sql": """SELECT strftime(i.invoice_date, '%Y-%m') AS month, c.plant_code AS plant, i.amount_net AS num,
                 1 AS den, false AS excluded
               FROM dbo.invoice i JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id""",
    },
    {
        "id": "M09",
        "name": "Credit note amount",
        "domain_product": "Finance",
        "kind": "sum",
        "unit": "EUR",
        "definition": "Net amount of the credit notes dated in the month.",
        "excludes": "nothing",
        "detail": "A credit note whose invoice no longer exists keeps its amount and its date: it counts in the "
        "month total and is missing only from the breakdown by plant (values.without_plant).",
        "uses": ["fin.dbo.credit_note.amount_net", "fin.dbo.credit_note.credit_note_date"],
        "sql": """SELECT strftime(n.credit_note_date, '%Y-%m') AS month, c.plant_code AS plant, n.amount_net AS num,
                 1 AS den, false AS excluded
               FROM dbo.credit_note n LEFT JOIN dbo.invoice i ON i.invoice_id = n.invoice_id
               LEFT JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id""",
    },
    {
        "id": "M10",
        "name": "Budget consumption",
        "domain_product": "Finance",
        "kind": "rate",
        "unit": "%",
        "definition": "Invoiced net amount as a share of the budget of the cost centres, by month.",
        "excludes": "nothing",
        "uses": ["fin.dbo.invoice.amount_net", "fin.dbo.budget.amount_eur"],
        "sql": """SELECT month, plant, sum(num) AS num, sum(den) AS den, false AS excluded FROM (
                 SELECT strftime(i.invoice_date, '%Y-%m') AS month, c.plant_code AS plant, i.amount_net AS num,
                        0 AS den
                 FROM dbo.invoice i JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id
                 UNION ALL
                 SELECT strftime(b.budget_month, '%Y-%m'), c.plant_code, 0, b.amount_eur
                 FROM dbo.budget b JOIN dbo.cost_centre c ON c.cost_centre_id = b.cost_centre_id
                 WHERE b.budget_month <= DATE '2026-11-01') u GROUP BY month, plant""",
    },
]


# How each rule and metric is written in the grammar of a selection (FR-RUL-01, FR-MET-01, log L-019), the data
# sources it reads, and whether the grammar expresses it as defined here.
GRAMMAR = {
    "R01": (
        ["erp"],
        "Inbound delivery: Received date > Promised date of the related Purchase order (property "
        "against a property of a concept reached by a relationship)",
        True,
    ),
    "R02": (
        ["erp"],
        "Purchase order in state Sent; time in state > 2 working days; related Order confirmation does not exist",
        True,
    ),
    "R03": (
        ["erp"],
        "Purchase order: Order status in (Created, Approved, Sent, Confirmed); Blocked of the related Supplier = X",
        True,
    ),
    "R04": (["erp"], "Order confirmation: Confirmed delivery date > Promised date of the related Purchase order", True),
    "R05": (
        ["erp", "contracts"],
        "Purchase order line: Net price > Unit price of the Price list entry scaled by "
        "102%. Gap: the Price list entry is found by supplier, material and the month of the order date; no "
        "relationship of the model joins on a month derived from a date",
        False,
    ),
    "R06": (
        ["erp"],
        "Purchase order: has been Sent; no related approval of level 1 exists. Gap: 'has been Sent' "
        "reads the state log, not the current state, and approvals (purchasing.po_approval) have no concept in "
        "the reference model",
        False,
    ),
    "R07": (["wms"], "Goods receipt line: Delivered quantity < Ordered quantity", True),
    "R08": (["wms"], "Stock level: Quantity < Minimum stock", True),
    "R09": (["wms"], "Goods receipt: Delivery note is empty", True),
    "R10": (["wms"], "Goods receipt line: Rejected quantity > Delivered quantity scaled by 2%", True),
    "R11": (["erp"], "Supplier: Active = Y; Certificate expiry < the as-of date", True),
    "R12": (
        ["fin", "erp"],
        "Invoice: Net amount > Net value of the related Purchase order (Invoice bills Purchase "
        "order) scaled by 102%; the rule crosses fin and erp",
        True,
    ),
    "M01": (
        ["erp"],
        "Share of Inbound delivery with Received date <= Promised date of the related Purchase order; "
        "filter Received date not empty; grain month of Received date; dimension Plant",
        True,
    ),
    "M02": (
        ["erp"],
        "Share of Purchase order with a related Order confirmation. Gap: the time grain is the month of "
        "the first change to Sent, a time of the state log, not a property",
        False,
    ),
    "M03": (["erp"], "Sum of Net value of Purchase order; grain month of Created on; dimension Plant", True),
    "M04": (["erp"], "Count of Purchase order; grain month of Created on; dimension Plant", True),
    "M05": (
        ["erp"],
        "Average of the difference in days from Promised date of the related Purchase order to Received "
        "date of Inbound delivery; filter Received date > Promised date; dimension Plant",
        True,
    ),
    "M06": (
        ["wms"],
        "Sum of Delivered quantity of Goods receipt line; grain month of Received on of the related "
        "Goods receipt; dimension Plant",
        True,
    ),
    "M07": (
        ["wms"],
        "Ratio of the sum of Rejected quantity to the sum of Delivered quantity of Goods receipt line; "
        "grain month of Received on of the related Goods receipt; dimension Plant",
        True,
    ),
    "M08": (
        ["fin"],
        "Sum of Net amount of Invoice; grain month of Invoice date; dimension Plant of the related Cost centre",
        True,
    ),
    "M09": (
        ["fin"],
        "Sum of Net amount of Credit note; grain month of Date; dimension Plant of the Cost centre of the "
        "related Invoice",
        True,
    ),
    "M10": (
        ["fin"],
        "Ratio of the sum of Net amount of Invoice to the sum of Amount of Budget; grain month; dimension "
        "Plant of the related Cost centre",
        True,
    ),
}

for _item in RULES + METRICS:
    _sources, _structure, _fits = GRAMMAR[_item["id"]]
    _item.update({"sources": _sources, "structure": _structure, "fits_grammar": _fits})
